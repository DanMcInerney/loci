"""Looks: the sensor dumps an agent gave, as data. A `Look` has its world time, its files kept by content, the robot's body pose
(`BodyPose`) in a frame and, for each sensor that has a file in it, a `View`; `Looks` indexes them by id and file name, with the
setup in force and the `Join` of `map` and `wgs84`. `poses.build` makes them from the record.

- A look's id is the id of the run that made it (`r-...`). A remember with `look` annotates that earlier look; its claims carry
  the look's id (`Claim.look`) and the look's world time.
- The world frame is `map`. A later look with no pose has none (`body` None) and its positions stay in its own view frame,
  `view-<id>`.
- A look whose time loci stamped itself (the call gave no `time`) is `stamped`: `worldtime` does not take its time for the world's.
- Without a join a lat/lon pose or position stays in `wgs84` and is compared with nothing in `map`."""
from __future__ import annotations

from collections import Counter
from collections.abc import Collection
from dataclasses import dataclass
from pathlib import PurePosixPath

from . import wgs84
from .geometry import Cone, Vec, rotation

YAW_UNKNOWN_DEG = 180.0         # the doubt a pose that stated no yaw is given (anything is possible); `BodyPose.facing` says it was none


@dataclass(frozen=True, slots=True)
class BodyPose:
    """The robot's body at one look, resolved: its base's position in `frame`, its attitude, and the doubt of each. `sigma_m`
    grows along a chain of relative poses; a stated absolute pose has the doubt the agent stated (0 when it stated none).
    `facing` is False when no yaw was stated (the yaw is then 0 with a doubt of `YAW_UNKNOWN_DEG`); a yaw stated or reached with a
    large doubt is still a facing."""
    frame: str
    x: float
    y: float
    z: float
    yaw_deg: float
    pitch_deg: float
    roll_deg: float
    sigma_m: float
    yaw_sigma_deg: float
    pitch_sigma_deg: float = 0.0
    roll_sigma_deg: float = 0.0
    facing: bool = True

    @property
    def position(self) -> Vec:
        return (self.x, self.y, self.z)


@dataclass(frozen=True, slots=True)
class Mount:
    """Where a sensor sits on the body: an offset (x ahead, y left, z up from the body's base) and an attitude relative to the
    body. All zero by default: at the base, facing ahead, level."""
    x: float = 0.0
    y: float = 0.0
    z: float = 0.0
    yaw_deg: float = 0.0
    pitch_deg: float = 0.0
    roll_deg: float = 0.0


@dataclass(frozen=True, slots=True)
class Sensor:
    """A sensor as `setup` stated it: its field of view, the range the agent judges it sees to (None: unbounded), its mount."""
    name: str
    hfov_deg: float
    vfov_deg: float | None
    range_m: float | None
    mount: Mount


@dataclass(frozen=True, slots=True)
class Setup:
    """The body's footprint ({r, h?} or {w, d, h?}; None when never stated) and the sensors, as the latest setup in force says."""
    body: dict[str, float] | None
    sensors: dict[str, Sensor]


@dataclass(frozen=True, slots=True)
class View:
    """One sensor's view at one look, in the look's frame: the sensor's world position and attitude (body pose, then its mount,
    or the look's mount override), its fields of view and range."""
    sensor: str
    apex: Vec
    yaw_deg: float
    pitch_deg: float
    roll_deg: float
    hfov_deg: float
    vfov_deg: float | None
    range_m: float | None

    def cone(self) -> Cone:
        return Cone(self.apex, rotation(self.yaw_deg, self.pitch_deg, self.roll_deg), self.hfov_deg, self.vfov_deg, self.range_m)


@dataclass(frozen=True, slots=True)
class Corridor:
    """A level corridor the agent stated clear (`free`) at one look, in that look's frame: from `start` (the body's base) along
    `yaw_deg`, `length_m` long and `width_m` wide; `sigma_m` is the body pose's doubt."""
    look: str
    t: float
    start: Vec
    yaw_deg: float
    length_m: float
    width_m: float
    sigma_m: float


@dataclass(frozen=True, slots=True)
class LookFile:
    """One file of a look: the name it was given under (posix, relative to the files folder: `k12.jpg`), its evidence id,
    its sensor (None when none was stated), and what the place keeps (`path` relative to the place)."""
    name: str
    evidence: str
    sensor: str | None
    media_type: str
    size: int
    sha256: str
    path: str


@dataclass(frozen=True, slots=True)
class Look:
    """One sensor dump, resolved. `t` is its world time (Unix seconds), `recorded_at` its record time. `frame` is its body's
    frame, or `view-<id>` when it has no pose. `stamped` says loci took `t` itself (the call gave no time)."""
    id: str
    t: float
    recorded_at: str
    files: tuple[LookFile, ...]
    body: BodyPose | None
    frame: str
    views: tuple[View, ...]
    free: tuple[Corridor, ...]
    origin: bool
    stamped: bool = False

    @property
    def label(self) -> str:
        """The look as replies name it: `r-... (k12.jpg)`, its id and the names of its files."""
        return self.id + (f" ({', '.join(file.name for file in self.files)})" if self.files else "")


@dataclass(frozen=True, slots=True)
class Join:
    """The fit between `map` and `wgs84`: a local east-north-up plane about (`lat0`, `lon0`, `alt0`), turned by `rotation_deg`
    (map yaw minus east-anticlockwise heading) and shifted by `offset`, with the rotation's doubt, from `links` looks."""
    lat0: float
    lon0: float
    alt0: float
    rotation_deg: float
    sigma_deg: float
    offset: tuple[float, float]
    links: int

    def to_map(self, lat: float, lon: float, alt: float | None = None) -> Vec:
        """A latitude, longitude and altitude as a map position (z 0 when there is no altitude)."""
        east, north, up = wgs84.enu(lat, lon, alt, self.lat0, self.lon0, self.alt0)
        x, y = wgs84.rotate(east, north, self.rotation_deg)
        return (x + self.offset[0], y + self.offset[1], up)

    def to_geo(self, x: float, y: float, z: float | None = None) -> dict[str, float]:
        """A map position as {lat, lon} and, when `z` is given, alt."""
        east, north = wgs84.rotate(x - self.offset[0], y - self.offset[1], -self.rotation_deg)
        return wgs84.geodetic(east, north, z, self.lat0, self.lon0, self.alt0)


def faces(body: BodyPose | None) -> bool:
    """Whether a body's facing is known: relative positions of a look turn by it. A pose that gave a position but no yaw has none."""
    return body is not None and body.facing


class Looks:
    """Every look of the beliefs (only those with t <= now in an as_of question), with the setup in force and the join."""

    setup: Setup
    join: Join | None

    def __init__(self, looks: list[Look], setup: Setup, join: Join | None, cited: dict[str, frozenset[str]],
                 chain: dict[str, str] | None = None):
        self._all, self.setup, self.join, self._cited, self._chain = looks, setup, join, cited, chain or {}
        self._by_id = {look.id: look for look in looks}
        self._holders = Counter(name for look in looks for name in {file.name for file in look.files})

    def named_alone(self, look: Look) -> bool:
        """Whether the names of `look`'s files name it and no other look, so a reply can call it by them: `k12.jpg` costs a model 3
        tokens and an id 16. False for a look with no file, and for a name another look holds too (a loop that reuses `frame.jpg`)."""
        return bool(look.files) and all(self._holders[file.name] == 1 for file in look.files)

    def called(self, look: Look) -> str:
        """What a reply calls `look`: the names of its files when they name it alone, else `Look.label`, its id and those names."""
        return ", ".join(file.name for file in look.files) if self.named_alone(look) else look.label

    def all(self) -> list[Look]:
        """Every look, in world-time order (t, then record time)."""
        return list(self._all)

    def between(self, first: Look, last: Look) -> list[Look]:
        """The looks from `first` through `last`, in world-time order; none when `first` is the later."""
        return [look for look in self._all if first.t <= look.t <= last.t]

    def named(self, ref: str) -> list[Look]:
        """The looks `ref` names, in world-time order: the one with that id, or every look holding a file of that name as a reply
        printed it (a loop that reuses `frame.jpg` has several), or of that name without its extension when one name only has it
        (`stem`). None when it names none."""
        found = self._by_id.get(ref)
        if found is not None:
            return [found]
        name = ref if any(file.name == ref for look in self._all for file in look.files) else self.stem(ref)
        return [look for look in self._all if any(file.name == name for file in look.files)] if name else []

    def get(self, ref: str) -> Look | None:
        """A look by its id, or by a file name it holds as a reply printed it (the latest look holding that name), or by that name
        without its extension when one name only has it (`stem`)."""
        return next(iter(reversed(self.named(ref))), None)

    def stem(self, ref: str) -> str | None:
        """The one file name, among every look's files, that `ref` names without its extension (`k12` or `frames/k12` for
        `frames/k12.jpg`); None when no name or several have that stem."""
        names = {file.name for look in self._all for file in look.files
                 if ref in (PurePosixPath(file.name).with_suffix("").as_posix(), PurePosixPath(file.name).stem)}
        return next(iter(names)) if len(names) == 1 else None

    def chain_reaches(self, start: str, target: str) -> bool:
        """Whether the pose of look `start` is worked out from the pose of look `target`, directly or down a chain of relative poses
        and "same" (a look that is `target` itself counts)."""
        seen: set[str] = set()
        cursor: str | None = start
        while cursor is not None and cursor not in seen:
            if cursor == target:
                return True
            seen.add(cursor)
            cursor = self._chain.get(cursor)
        return False

    def previous(self, look_id: str) -> str | None:
        """The id of the look before `look_id` in world-time order (the one a pose "same" copies); None for the first look."""
        ids = [look.id for look in self._all]
        return ids[ids.index(look_id) - 1] if look_id in ids and ids.index(look_id) > 0 else None

    def look(self, look_id: str | None) -> Look | None:
        """A look by its id alone (a claim's `look`), never by a file name."""
        return self._by_id.get(look_id) if look_id else None

    def latest(self, at: float | None = None) -> Look | None:
        """The latest look at or before `at` (the latest of all when None)."""
        return next((look for look in reversed(self._all) if at is None or look.t <= at), None)

    def citing(self, handles: Collection[str]) -> list[Look]:
        """The looks whose in-force annotations name any of `handles` as their subject, in world-time order."""
        wanted = set(handles)
        return [look for look in self._all if not wanted.isdisjoint(self._cited.get(look.id, ()))]

    def recent(self, count: int = 5) -> list[str]:
        """The latest looks as `r-... (k12.jpg)`, newest last: what an `unknown_look` error offers."""
        return [look.label for look in self._all[-count:]]
