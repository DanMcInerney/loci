"""Poses: the looks of a record, built from its look rows and the pose, mount, free and setup claims that stand.

A body pose is resolved on demand and remembered: the origin, a stated absolute pose, lat/lon through the join of `map` and `wgs84`
(else in the `wgs84` plane), "same" as the look before, or a pose relative to another look, chained with its doubts. A look with no
pose, or whose chain leads to one with none, has none and keeps its positions in its own view frame. The first look whose pose is
omitted or only lat/lon is the origin: its body is at (0, 0, 0), yaw 0, exact. Nothing resolved is ever written into the record."""
from __future__ import annotations

import math
from dataclasses import replace
from typing import Any

from . import claims as record
from . import stamps, wgs84
from .claims import MAP, WGS84, view_frame
from .geometry import attitude, compose, level, rotation
from .looks import YAW_UNKNOWN_DEG, BodyPose, Corridor, Join, Look, LookFile, Looks, Mount, Sensor, Setup, View, faces


def build(rows: list[dict[str, Any]], claims: list[record.Claim], evidence: dict[str, dict[str, Any]],
          reference: tuple[float, float, float] | None = None) -> Looks:
    """The looks of the record. `rows` are the ledger's look rows (`id`, `t`, `recorded_at`, `files`), `claims` the claims that
    stand (`claims.standing`), `evidence` the ledger's evidence rows by id, `reference` the origin of the plane lat/lon positions use
    when there is no join. A row may say `stamped` (the call gave no time). The pose, mounts and free space of a look are its latest
    such claims; the setup in force is every setup claim in record order, the later replacing what it names."""
    ordered = sorted(({**row, "seconds": stamps.seconds(row["t"])} for row in rows),
                     key=lambda row: (row["seconds"], row["recorded_at"], row["id"]))
    stated: dict[str, dict[str, record.Claim]] = {}
    cited: dict[str, set[str]] = {}
    setups: list[record.Claim] = []
    for claim in claims:
        if claim.attribute == "loci.setup":
            setups.append(claim)
        elif claim.look is not None and claim.attribute in _STATED:
            stated.setdefault(claim.look, {})[claim.attribute] = claim
        elif claim.look is not None and record.is_handle(claim.subject):
            cited.setdefault(claim.look, set()).add(claim.subject)
    setup = _setup(sorted(setups, key=lambda claim: (claim.recorded_at, claim.id)))
    ids = [row["id"] for row in ordered]
    origin = ids[0] if ids and _starts(stated.get(ids[0], {}).get("loci.pose")) else None
    links = [link for look_id in ids if (link := _link(stated.get(look_id, {}).get("loci.pose"), look_id == origin)) is not None]
    found = wgs84.fit(links)
    join = None if found is None else Join(found.lat0, found.lon0, found.alt0, found.rotation_deg, found.sigma_deg, found.offset, found.links)
    poses = Poses(ids, {look_id: claims_of.get("loci.pose") for look_id, claims_of in stated.items()}, origin, join,
                   0.0 if found is None else found.offset_sigma_m, reference)
    looks = [_look(row, poses, stated.get(row["id"], {}), setup, evidence, origin) for row in ordered]
    return Looks(looks, setup, join, {look_id: frozenset(subjects) for look_id, subjects in cited.items()}, _chain(ids, stated, origin))


def _chain(ids: list[str], stated: dict[str, dict[str, record.Claim]], origin: str | None) -> dict[str, str]:
    """The look each look's pose is worked out from: the one a relative pose names, or the one before for "same"."""
    chain: dict[str, str] = {}
    for index, look_id in enumerate(ids):
        pose = stated.get(look_id, {}).get("loci.pose")
        value = pose.value if pose is not None else None
        if look_id == origin:
            continue
        if isinstance(value, dict) and isinstance(value.get("from"), str):
            chain[look_id] = value["from"]
        elif value == "same" and index > 0:
            chain[look_id] = ids[index - 1]
    return chain


_STATED = ("loci.pose", "loci.mounts", "loci.free")


def _number(value: Any, default: float = 0.0) -> float:
    return float(value) if isinstance(value, (int, float)) and not isinstance(value, bool) else default


def _starts(pose: record.Claim | None) -> bool:
    """Whether a first look's pose makes it the origin: it gave none, or "same" (nothing to copy), or only lat/lon."""
    value = pose.value if pose is not None else None
    return pose is None or value == "same" or (isinstance(value, dict) and "lat" in value and "x" not in value and "from" not in value)


def _link(pose: record.Claim | None, origin: bool) -> wgs84.Link | None:
    """The look as a link between the frames: the origin when it gave lat/lon, or a map pose that also gave lat/lon."""
    value = pose.value if pose is not None else None
    if not isinstance(value, dict) or "lat" not in value or "lon" not in value or pose is None:
        return None
    doubt = pose.uncertainty or {}
    sigma, yaw_sigma = _number(doubt.get("sigma_m")), _number(doubt.get("yaw_sigma_deg"))
    if origin:
        return wgs84.Link(value["lat"], value["lon"], value.get("alt"), 0.0, 0.0, 0.0, 0.0, value.get("compass_deg"), sigma, yaw_sigma)
    if "x" in value and (value.get("frame") or MAP) == MAP:
        return wgs84.Link(value["lat"], value["lon"], value.get("alt"), _number(value["x"]), _number(value["y"]), _number(value.get("z")),
                          value.get("yaw_deg"), value.get("compass_deg"), sigma, yaw_sigma)
    return None


def _setup(claims: list[record.Claim]) -> Setup:
    body: dict[str, float] | None = None
    sensors: dict[str, Sensor] = {}
    for claim in claims:
        value = claim.value if isinstance(claim.value, dict) else {}
        if isinstance(value.get("body"), dict):
            body = {key: float(number) for key, number in value["body"].items()}
        for name, spec in (value.get("sensors") or {}).items():
            mount = {key: _number(number) for key, number in (spec.get("mount") or {}).items() if key in Mount.__slots__}
            sensors[name] = Sensor(name, float(spec["hfov_deg"]), None if spec.get("vfov_deg") is None else float(spec["vfov_deg"]),
                                   None if spec.get("range_m") is None else float(spec["range_m"]), Mount(**mount))
    return Setup(body, sensors)


class Poses:
    """The body pose of each look, resolved on demand and remembered: the origin, a stated absolute pose, lat/lon through the join
    (else in the `wgs84` plane about `reference`), "same" as the look before, a pose relative to another look. A look that gave no
    pose, or whose chain leads to one that has none, has none; a cycle of relative poses has none."""

    def __init__(self, order: list[str], stated: dict[str, record.Claim | None], origin: str | None, join: Join | None,
                 offset_sigma: float, reference: tuple[float, float, float] | None):
        self.order, self.stated, self.origin, self.join, self.offset_sigma, self.reference = order, stated, origin, join, offset_sigma, reference
        self.index = {look_id: index for index, look_id in enumerate(order)}
        self._memo: dict[str, BodyPose | None] = {}
        self._active: set[str] = set()

    def body(self, look_id: str) -> BodyPose | None:
        if look_id not in self.index:
            return None
        if look_id not in self._memo:
            if look_id in self._active:
                return None
            self._active.add(look_id)
            try:
                self._memo[look_id] = self._resolve(look_id)
            finally:
                self._active.discard(look_id)
        return self._memo[look_id]

    def _resolve(self, look_id: str) -> BodyPose | None:
        claim = self.stated.get(look_id)
        value = claim.value if claim is not None else None
        if look_id == self.origin:
            return self._origin(claim)
        if claim is None:
            return None
        if value == "same":
            return self.body(self.order[self.index[look_id] - 1])
        if not isinstance(value, dict):
            return None
        if "from" in value:
            return self._relative(claim)
        if "x" in value:
            return self._absolute(claim)
        return self._geo(claim) if "lat" in value else None

    @staticmethod
    def _attitude(claim: record.Claim | None) -> tuple[float, float, float, float]:
        """The pitch and roll a pose gave, with their doubts (level and exact when it gave none)."""
        value = claim.value if claim is not None and isinstance(claim.value, dict) else {}
        doubt = claim.uncertainty or {} if claim is not None else {}
        return (_number(value.get("pitch_deg")), _number(value.get("roll_deg")),
                _number(doubt.get("pitch_sigma_deg")), _number(doubt.get("roll_sigma_deg")))

    def _origin(self, claim: record.Claim | None) -> BodyPose:
        pitch, roll, pitch_sigma, roll_sigma = self._attitude(claim)
        return BodyPose(MAP, 0.0, 0.0, 0.0, 0.0, pitch, roll, 0.0, 0.0, pitch_sigma, roll_sigma)

    def _absolute(self, claim: record.Claim) -> BodyPose:
        value, doubt = claim.value, claim.uncertainty or {}
        pitch, roll, pitch_sigma, roll_sigma = self._attitude(claim)
        known = value.get("yaw_deg") is not None
        return BodyPose(value.get("frame") or MAP, _number(value["x"]), _number(value["y"]), _number(value.get("z")),
                        _number(value.get("yaw_deg")) % 360.0, pitch, roll, _number(doubt.get("sigma_m")),
                        _number(doubt.get("yaw_sigma_deg")) if known else YAW_UNKNOWN_DEG, pitch_sigma, roll_sigma, known)

    def _geo(self, claim: record.Claim) -> BodyPose:
        """A lat/lon pose: on the map through the join, its position doubt joined by the common doubt of the offset and its yaw
        doubt by the rotation's (the origin look is exact on the map, so a look measured against it differs by both); else in the
        `wgs84` plane, heading `90 - compass_deg` anticlockwise from east."""
        value, doubt = claim.value, claim.uncertainty or {}
        pitch, roll, pitch_sigma, roll_sigma = self._attitude(claim)
        compass = value.get("compass_deg")
        sigma, yaw_sigma = _number(doubt.get("sigma_m")), _number(doubt.get("yaw_sigma_deg"))
        if self.join is not None:
            x, y, z = self.join.to_map(value["lat"], value["lon"], value.get("alt"))
            yaw = (90.0 - compass + self.join.rotation_deg) % 360.0 if compass is not None else 0.0
            return BodyPose(MAP, x, y, z, yaw, pitch, roll, math.hypot(sigma, self.offset_sigma),
                            math.hypot(yaw_sigma, self.join.sigma_deg) if compass is not None else YAW_UNKNOWN_DEG, pitch_sigma, roll_sigma,
                            compass is not None)
        lat0, lon0, alt0 = self.reference or (value["lat"], value["lon"], _number(value.get("alt")))
        east, north, up = wgs84.enu(value["lat"], value["lon"], value.get("alt"), lat0, lon0, alt0)
        return BodyPose(WGS84, east, north, up, (90.0 - compass) % 360.0 if compass is not None else 0.0, pitch, roll, sigma,
                        yaw_sigma if compass is not None else YAW_UNKNOWN_DEG, pitch_sigma, roll_sigma, compass is not None)

    def _relative(self, claim: record.Claim) -> BodyPose | None:
        """The body ahead, left and up of another look's body, turned by `turn_deg`. The step's doubt adds in quadrature to the
        base's, with the base's yaw doubt over the distance."""
        value, doubt = claim.value, claim.uncertainty or {}
        base = self.body(value["from"]) if isinstance(value["from"], str) else None
        if not faces(base):
            return None
        ahead, left, up = _number(value.get("ahead_m")), _number(value.get("left_m")), _number(value.get("up_m"))
        dx, dy, dz = level(base.yaw_deg, ahead, left, up)
        pitch, roll, pitch_sigma, roll_sigma = self._attitude(claim)
        sigma = math.sqrt(base.sigma_m ** 2 + _number(doubt.get("sigma_m")) ** 2
                          + (math.hypot(ahead, left) * math.sin(math.radians(base.yaw_sigma_deg))) ** 2)
        return BodyPose(base.frame, base.x + dx, base.y + dy, base.z + dz, (base.yaw_deg + _number(value.get("turn_deg"))) % 360.0,
                        pitch, roll, sigma, math.hypot(base.yaw_sigma_deg, _number(doubt.get("yaw_sigma_deg"))), pitch_sigma, roll_sigma)


def _look(row: dict[str, Any], poses: Poses, stated: dict[str, record.Claim], setup: Setup, evidence: dict[str, dict[str, Any]],
          origin: str | None) -> Look:
    """One look resolved: its files, its body, and in its frame the views of the sensors that have a file in it and the corridors
    the agent stated clear. A look whose facing is unknown has its views and corridors in its view frame, as its relative
    positions are."""
    look_id = row["id"]
    body = poses.body(look_id)
    frame = body.frame if faces(body) else view_frame(look_id)
    here = body if faces(body) else BodyPose(frame, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0)
    files = tuple(_file(file, evidence.get(file["evidence"]) or {}) for file in row["files"])
    mounts = stated["loci.mounts"].value if "loci.mounts" in stated and isinstance(stated["loci.mounts"].value, dict) else {}
    views = []
    for name in dict.fromkeys(file.sensor for file in files if file.sensor):
        sensor = setup.sensors.get(name)
        if sensor is not None:
            views.append(_view(sensor, here, mounts.get(name) or {}))
    free = stated["loci.free"].value if "loci.free" in stated and isinstance(stated["loci.free"].value, list) else []
    corridors = tuple(Corridor(look_id, row["seconds"], here.position, (here.yaw_deg + _number(item.get("bearing_deg"))) % 360.0,
                               float(item["ahead_m"]), float(item["width_m"]), here.sigma_m) for item in free)
    return Look(look_id, row["seconds"], row["recorded_at"], files, body, frame, tuple(views), corridors, look_id == origin,
                bool(row.get("stamped")))


def _file(file: dict[str, Any], held: dict[str, Any]) -> LookFile:
    """A file of a look's row with what the place keeps of its evidence."""
    return LookFile(file["name"], file["evidence"], file.get("sensor"), held.get("media_type", "application/octet-stream"),
                    held.get("size", 0), held.get("sha256", ""), held.get("path", ""))


def _view(sensor: Sensor, body: BodyPose, override: dict[str, Any]) -> View:
    """The sensor's view from a body: the setup's mount, key by key over by the look's, carried by the body's pose."""
    mount = replace(sensor.mount, **{key: _number(number) for key, number in override.items() if key in Mount.__slots__})
    apex, rot = compose(body.position, rotation(body.yaw_deg, body.pitch_deg, body.roll_deg), (mount.x, mount.y, mount.z),
                        rotation(mount.yaw_deg, mount.pitch_deg, mount.roll_deg))
    yaw, pitch, roll = attitude(rot)
    return View(sensor.name, apex, yaw, pitch, roll, sensor.hfov_deg, sensor.vfov_deg, sensor.range_m)
