"""Locate (BUILD-PLAN §2.2, LEDGER-AND-MENTAL-MAP.md §2.1): where a claim says a thing is, in the frames of the record.

A relative position (ahead_m, left_m, up_m) is resolved against the body pose of the look the claim cites, in the level body
frame (turned by the yaw alone); a look whose facing is unknown, or that has no pose, keeps it in its own view frame (the viewer
at its origin facing +x), where nothing from another look is compared with it. A re-annotation therefore resolves against the old
look's pose, never against the run that wrote it. A lat/lon becomes a map position through the join of the two frames when the
looks fix one, else it stays in `wgs84`, in a local east-north plane about the first lat/lon the record holds."""
from __future__ import annotations

import math

from . import wgs84
from .claims import MAP, WGS84, Claim, forms_in, view_frame
from .looks import Looks, faces
from .placement import DEFAULT_SIGMA_M, DEFAULT_SIGMA_SHARE, Est, Pose

_REFERENCES = frozenset(("loci.pose", "loci.position", "loci.looked"))


def reference(ordered: list[Claim]) -> tuple[float, float, float] | None:
    """The origin of the plane `wgs84` positions use: the earliest recorded lat/lon among poses, positions and looks over an area."""
    best: tuple[tuple[str, str], tuple[float, float, float]] | None = None
    for claim in ordered:
        if claim.attribute in _REFERENCES and isinstance(claim.value, dict):
            value = claim.value.get("near") if claim.attribute == "loci.looked" else claim.value
            if isinstance(value, dict) and "lat" in value and "lon" in value:
                key = (claim.recorded_at, claim.id)
                if best is None or key < best[0]:
                    best = key, (float(value["lat"]), float(value["lon"]), float(value.get("alt") or 0.0))
    return best[1] if best else None


class Geo:
    """The frames of one record: the looks with their bodies, and the plane lat/lon use without a join. Turns position claims
    into `Est`s and `track` is the body of every look that has one, in world-time order."""

    def __init__(self, looks: Looks, origin: tuple[float, float, float] | None):
        self.looks, self.origin = looks, origin
        self.track = [pose for look in looks.all() if (pose := self._pose(look.id, look.t, look.body)) is not None]

    @staticmethod
    def _pose(look: str, t: float, body) -> Pose | None:
        """A look's body as a track point: its height only when it is not the ground (z 0), its heading only when it is known."""
        if body is None:
            return None
        known = faces(body)
        return Pose(t, look, body.frame, body.x, body.y, body.z or None, body.yaw_deg if known else None, body.sigma_m,
                    body.yaw_sigma_deg if known else 0.0)

    # --- lat/lon ----------------------------------------------------------------------------------------------------------------

    def point(self, lat: float, lon: float, alt: float | None) -> tuple[str, float, float, float | None]:
        """A lat/lon as (frame, x, y, z): on the map through the join, else in the `wgs84` plane about the origin."""
        join = self.looks.join
        if join is not None:
            x, y, z = join.to_map(lat, lon, alt)
            return MAP, x, y, None if alt is None else z
        lat0, lon0, alt0 = self.origin or (lat, lon, 0.0)
        east, north, up = wgs84.enu(lat, lon, alt, lat0, lon0, alt0)
        return WGS84, east, north, None if alt is None else up

    def lat_lon(self, frame: str, x: float, y: float, z: float | None) -> dict[str, float] | None:
        """The {lat, lon, alt?} of a place in `wgs84` (about the origin) or on the map (through the join); None for any other frame."""
        if frame == MAP and self.looks.join is not None:
            return self.looks.join.to_geo(x, y, z)
        if frame == WGS84 and self.origin is not None:
            return wgs84.geodetic(x, y, z, *self.origin)
        return None

    # --- claims -----------------------------------------------------------------------------------------------------------------

    def locate(self, claim: Claim, value: object = None, doubt: object = None) -> Est | None:
        """The absolute estimate a position claim (or a `near` value of a look, with its own doubt) stands for; None when a claim
        holds no position."""
        value = claim.value if value is None else value
        doubt = (claim.uncertainty if doubt is None else doubt) or {}
        if not isinstance(value, dict):
            return None
        said = doubt.get("sigma_m")
        forms = forms_in(value)
        if "relative" in forms:
            return self._relative(claim, value, said)
        sigma = float(said) if said is not None else DEFAULT_SIGMA_M
        if "lat/lon" in forms:
            frame, x, y, z = self.point(value["lat"], value["lon"], value.get("alt"))
            return Est(claim.t, claim.run, frame, x, y, z, sigma)
        if "x/y" in forms:
            z = value.get("z")
            return Est(claim.t, claim.run, value.get("frame") or MAP, float(value["x"]), float(value["y"]),
                       None if z is None else float(z), sigma)
        return None

    def _relative(self, claim: Claim, value: dict, said: object) -> Est:
        look = self.looks.look(claim.look)
        body = look.body if look is not None else None
        ahead, left, up = float(value.get("ahead_m") or 0.0), float(value.get("left_m") or 0.0), value.get("up_m")
        dist = math.hypot(ahead, left)
        sigma_said = float(said) if said is not None else DEFAULT_SIGMA_M + DEFAULT_SIGMA_SHARE * dist
        if not faces(body):                                              # no facing to turn by: the look's own view frame
            return Est(claim.t, claim.run, view_frame(claim.look or claim.run), ahead, left, None if up is None else float(up), sigma_said)
        heading = math.radians(body.yaw_deg)
        sigma = math.hypot(sigma_said, body.sigma_m, dist * math.sin(math.radians(body.yaw_sigma_deg)))
        z = body.z + float(up) if up is not None else None
        return Est(claim.t, claim.run, body.frame, body.x + ahead * math.cos(heading) - left * math.sin(heading),
                   body.y + ahead * math.sin(heading) + left * math.cos(heading), z, sigma)

    def orient(self, claim: Claim) -> tuple[str, float, float | None] | None:
        """The (frame, yaw, doubt) a `loci.yaw` claim stands for: the yaw anticlockwise from the robot's facing at its look, resolved
        through the look's yaw like a relative position; in the look's view frame when its facing is unknown. The doubt is the
        stated one joined with the look's yaw doubt, None when the claim stated none."""
        if isinstance(claim.value, bool) or not isinstance(claim.value, (int, float)):
            return None
        stated = (claim.uncertainty or {}).get("yaw_sigma_deg")
        look = self.looks.look(claim.look)
        body = look.body if look is not None else None
        if not faces(body):
            return view_frame(claim.look or claim.run), float(claim.value) % 360.0, None if stated is None else float(stated)
        return (body.frame, (body.yaw_deg + float(claim.value)) % 360.0,
                None if stated is None else math.hypot(float(stated), body.yaw_sigma_deg))
