"""The field's things, MuJoCo-free: every kind a scene can hold (its detector word, geoms, centre height), its footprint seen
from above, `Thing` (a body that can be moved or taken away at times) and `wall_box`. world.py renders them; field_nav plans
round them and the field scenes lay them out, so what "how big a thing is" means has one owner. Worlds are east-north-up metres:
a kind's own frame has x along its length, y its depth (back at +y), z up."""
from __future__ import annotations

import itertools
import math
from dataclasses import dataclass, field
from functools import cache

import numpy as np

from .errors import BenchError

BROWN, GREEN, DARK_GREEN, GREY, WHITE, BLACK = ".42 .28 .16", ".25 .55 .2", ".1 .35 .15", ".55 .55 .55", ".92 .92 .9", ".08 .08 .08"
WOOD = ".6 .42 .25"
SKIN = ".85 .65 .5"
COLOURS = {"red": ".8 .1 .1", "blue": ".15 .3 .85", "yellow": ".95 .8 .15", "green": ".2 .6 .25", "white": WHITE, "grey": GREY,
           "brown": BROWN, "black": BLACK, "orange": ".95 .5 .1"}
NEAR_COLOUR = {"red": "orange", "orange": "red", "blue": "grey", "grey": "blue", "yellow": "orange", "green": "grey", "white": "grey",
               "brown": "black", "black": "brown"}      # the colour a detector mistakes a colour for


def _box(half, z, rgba, x=0.0, y=0.0):
    return ("box", half, (x, y, z), rgba)


def _cylinder(radius, half_height, z, rgba, x=0.0, y=0.0):
    return ("cylinder", (radius, half_height), (x, y, z), rgba)


def _sphere(radius, z, rgba, x=0.0, y=0.0):
    return ("sphere", (radius,), (x, y, z), rgba)


def _ellipsoid(radii, z, rgba):
    return ("ellipsoid", radii, (0.0, 0.0, z), rgba)


def _log(radius, half_length, z, rgba):
    return ("xcylinder", (radius, half_length), (0.0, 0.0, z), rgba)


def _person(c):
    """`c` is "top/trousers/cap" colour names; an empty cap part means no cap."""
    top, trousers, cap = ([*(c or "").split("/"), "", "", ""][:3])
    return [*[_cylinder(0.09, 0.45, 0.45, trousers or "blue", y=y) for y in (-0.11, 0.11)], _box((0.12, 0.2, 0.3), 1.15, top or "grey"),
            _sphere(0.11, 1.6, SKIN), *([_cylinder(0.12, 0.04, 1.72, cap)] if cap else [])]


def _wheels(half_length, half_width, radius):
    return [("wheel", (radius, 0.12), (x, y, radius), BLACK) for x in (-half_length, half_length) for y in (-half_width, half_width)]


# kind -> (detector label, geoms given a colour, centre height, footprint radius): the centre is what "where the thing is" means
KINDS = {
    "round tree": ("tree", lambda c: [_cylinder(0.18, 1.2, 1.2, BROWN), _sphere(1.3, 3.1, c or GREEN)], 2.2, 1.3),
    "pine": ("tree", lambda c: [_cylinder(0.16, 0.8, 0.8, BROWN), _ellipsoid((1.1, 1.1, 1.3), 2.1, c or DARK_GREEN),
                                _ellipsoid((0.8, 0.8, 1.0), 3.3, c or DARK_GREEN), _ellipsoid((0.45, 0.45, 0.8), 4.3, c or DARK_GREEN)],
             2.4, 1.1),
    "bench": ("bench", lambda c: [_box((1.0, 0.25, 0.04), 0.45, c), _box((1.0, 0.03, 0.18), 0.78, c, y=0.24),
                                  *[_box((0.04, 0.22, 0.2), 0.2, BLACK, x=x) for x in (-0.85, 0.85)]], 0.5, 1.0),
    "shed": ("shed", lambda c: [_box((1.3, 1.0, 1.1), 1.1, c or BROWN), _box((1.45, 1.15, 0.08), 2.28, GREY),
                                _box((0.4, 0.02, 0.8), 0.8, WHITE, y=-1.01)], 1.2, 1.3),
    "car": ("car", lambda c: [_box((2.1, 0.88, 0.33), 0.68, c), _box((1.15, 0.8, 0.3), 1.3, c, x=-0.2),
                              _box((0.02, 0.72, 0.22), 1.3, ".2 .25 .3", x=0.96), *_wheels(1.35, 0.85, 0.35)], 0.8, 2.1),
    "van": ("van", lambda c: [_box((2.5, 1.0, 1.05), 1.35, c or WHITE), _box((0.02, 0.9, 0.3), 1.9, ".2 .25 .3", x=2.51),
                              *_wheels(1.7, 0.95, 0.38)], 1.3, 2.5),
    "bin": ("bin", lambda c: [_cylinder(0.3, 0.45, 0.45, c or GREEN), _cylinder(0.33, 0.04, 0.93, BLACK)], 0.5, 0.33),
    "plant": ("potted plant", lambda c: [_cylinder(0.25, 0.2, 0.2, ".7 .35 .2"), _sphere(0.5, 0.85, c or GREEN)], 0.6, 0.5),
    "lamp post": ("lamp post", lambda c: [_cylinder(0.07, 1.8, 1.8, c or BLACK), _sphere(0.22, 3.7, WHITE)], 1.9, 0.22),
    "birdhouse": ("birdhouse", lambda c: [_cylinder(0.05, 0.75, 0.75, BROWN), _box((0.18, 0.18, 0.2), 1.7, c),
                                          _box((0.24, 0.24, 0.03), 1.93, BROWN)], 1.7, 0.24),
    "well": ("well", lambda c: [_cylinder(0.9, 0.4, 0.4, c or GREY), _cylinder(0.7, 0.02, 0.81, ".15 .2 .3"),
                                _box((0.05, 0.05, 0.6), 1.2, BROWN, x=-0.8), _box((0.05, 0.05, 0.6), 1.2, BROWN, x=0.8),
                                _box((0.9, 0.06, 0.06), 1.82, BROWN)], 0.5, 0.9),
    # indoors: x is a thing's length, y its depth (its back at +y), z up
    "chair": ("chair", lambda c: [_box((0.22, 0.22, 0.03), 0.46, c or WOOD), _box((0.22, 0.02, 0.22), 0.71, c or WOOD, y=0.2),
                                  *[_box((0.02, 0.02, 0.22), 0.22, c or WOOD, x=x, y=y) for x in (-0.19, 0.19) for y in (-0.19, 0.19)]],
              0.5, 0.3),
    "sofa": ("sofa", lambda c: [_box((1.0, 0.45, 0.22), 0.22, c or ".35 .45 .6"), _box((0.9, 0.38, 0.06), 0.5, c or ".4 .5 .65", y=-0.04),
                                _box((1.0, 0.12, 0.25), 0.65, c or ".35 .45 .6", y=0.33),
                                *[_box((0.1, 0.45, 0.15), 0.55, c or ".35 .45 .6", x=x) for x in (-0.9, 0.9)]], 0.45, 1.0),
    "table": ("table", lambda c: [_box((0.7, 0.45, 0.03), 0.74, c or WOOD),
                                  *[_box((0.03, 0.03, 0.36), 0.36, c or WOOD, x=x, y=y) for x in (-0.62, 0.62) for y in (-0.38, 0.38)]],
              0.6, 0.8),
    "tv": ("tv", lambda c: [_box((0.6, 0.03, 0.36), 1.05, c or BLACK), _box((0.56, 0.005, 0.32), 1.05, ".12 .16 .22", y=-0.031),
                            _cylinder(0.03, 0.34, 0.36, GREY), _box((0.25, 0.15, 0.02), 0.02, GREY)], 0.9, 0.6),
    "bed": ("bed", lambda c: [_box((1.0, 0.8, 0.2), 0.2, c or WOOD), _box((0.97, 0.77, 0.1), 0.5, WHITE),
                              _box((0.35, 0.25, 0.06), 0.66, ".85 .85 .95", x=0.55, y=0.4),
                              _box((0.35, 0.25, 0.06), 0.66, ".85 .85 .95", x=0.55, y=-0.4), _box((0.05, 0.8, 0.45), 0.45, c or WOOD, x=1.0)],
            0.45, 1.1),
    "floor lamp": ("lamp", lambda c: [_cylinder(0.15, 0.01, 0.01, GREY), _cylinder(0.02, 0.7, 0.72, GREY),
                                      _cylinder(0.2, 0.15, 1.5, c or ".95 .9 .75")], 1.0, 0.2),
    "cabinet": ("cabinet", lambda c: [_box((0.45, 0.25, 0.45), 0.45, c or ".7 .6 .45"), _box((0.02, 0.01, 0.35), 0.5, BLACK, y=-0.26)],
                0.45, 0.5),
    "refrigerator": ("refrigerator", lambda c: [_box((0.35, 0.33, 0.9), 0.9, c or ".88 .9 .92"),
                                                _box((0.02, 0.02, 0.25), 1.2, GREY, x=0.25, y=-0.35)], 0.9, 0.5),
    "bookshelf": ("bookshelf", lambda c: [_box((0.45, 0.17, 0.9), 0.9, c or ".45 .3 .18"),
                                          *[_box((0.4, 0.01, 0.12), z, color, y=-0.17) for z, color in
                                            ((0.4, ".6 .2 .2"), (0.85, ".2 .35 .6"), (1.3, ".25 .5 .3"))]], 0.9, 0.5),
    "door": ("door", lambda c: [_box((0.5, 0.03, 1.05), 1.05, c or ".93 .92 .88"), _cylinder(0.03, 0.02, 1.0, GREY, x=0.4)], 1.05, 0.5),
    # the field: people and the things of yards, streets and trails (a person's colour is "top/trousers/cap")
    "person": ("person", _person, 0.9, 0.3),
    "building": ("building", lambda c: [_box((4.0, 3.0, 2.95), 2.95, c or ".72 .66 .58"), _box((4.2, 3.2, 0.05), 5.95, GREY)], 3.0, 5.0),
    "log": ("log", lambda c: [_log(0.3, 2.5, 0.3, c or BROWN)], 0.3, 2.5),
    "crate": ("crate", lambda c: [_box((0.3, 0.3, 0.3), 0.3, c or WOOD)], 0.3, 0.4),
    "fence": ("fence", lambda c: [_box((2.0, 0.04, 0.5), 0.7, c or WOOD), *[_box((0.06, 0.06, 0.6), 0.6, c or WOOD, x=x) for x in (-1.95, 1.95)]],
              0.6, 2.0),
}


def extent(kind: str) -> tuple[np.ndarray, np.ndarray]:
    """A kind's bounding box in its own frame (x length, y depth, z up): (low corner, high corner), metres."""
    lows, highs = [], []
    for shape, size, pos, _ in KINDS[kind][1](None):
        half = {"box": lambda s: s, "sphere": lambda s: (s[0],) * 3, "ellipsoid": lambda s: s,
                "cylinder": lambda s: (s[0], s[0], s[1]), "wheel": lambda s: (s[0], s[1], s[0]),
                "xcylinder": lambda s: (s[1], s[0], s[0])}[shape](size)
        lows.append(np.subtract(pos, half))
        highs.append(np.add(pos, half))
    return np.min(lows, axis=0), np.max(highs, axis=0)


@cache
def radius(kind: str) -> float:
    """How far a kind reaches from the place it stands at, whatever way it faces: its footprint's farthest corner, metres."""
    low, high = extent(kind)
    return float(max(math.hypot(x, y) for x in (low[0], high[0]) for y in (low[1], high[1])))


@dataclass
class Thing:
    name: str                                   # unique in the scene, e.g. "oak"
    kind: str                                   # a key of KINDS
    at: tuple[float, float]                     # where it stands (east, north), metres
    yaw_deg: float = 0.0                        # which way its length runs, anticlockwise from east
    colour: str | None = None
    moves: dict[float, tuple[float, float] | None] = field(default_factory=dict)   # time -> new place, or None: taken away

    @classmethod
    def from_spec(cls, spec: dict) -> Thing:
        """A thing from its JSON form: {"name","kind","at","yaw_deg"?,"colour"?,"moves"?: {"120.0": [x, y] | null}}."""
        if spec["kind"] not in KINDS:
            raise BenchError("unknown_kind", f"no kind {spec['kind']!r} (thing {spec['name']!r})", where="world.things",
                            allowed=sorted(KINDS))
        return cls(spec["name"], spec["kind"], tuple(spec["at"]), float(spec.get("yaw_deg", 0.0)), spec.get("colour"),
                   {float(t): None if place is None else tuple(place) for t, place in spec.get("moves", {}).items()})

    @property
    def label(self) -> str:
        return KINDS[self.kind][0]

    def where(self, time: float) -> tuple[float, float] | None:
        """Where it stands at a time (seconds from the scene's start), or None when it has been taken away."""
        place: tuple[float, float] | None = self.at
        for when in sorted(self.moves):
            if when <= time:
                place = self.moves[when]
        return place

    def centre(self, time: float) -> np.ndarray | None:
        where = self.where(time)
        return None if where is None else np.array([where[0], where[1], KINDS[self.kind][2]])

    def footprint(self, time: float = 0.0) -> tuple[np.ndarray, float, float] | None:
        """Where it stands: the four corners of its box seen from above (east, north), and its bottom and top heights."""
        where = self.where(time)
        if where is None:
            return None
        low, high = extent(self.kind)
        a = math.radians(self.yaw_deg)
        turn = np.array([[math.cos(a), -math.sin(a)], [math.sin(a), math.cos(a)]])
        corners = np.array([[low[0], low[1]], [high[0], low[1]], [high[0], high[1]], [low[0], high[1]]])
        return corners @ turn.T + np.asarray(where), float(low[2]), float(high[2])


def wall_box(wall: dict) -> tuple[float, float, float, float, float]:
    """A wall piece {"from","to","height_m"?,"thick_m"?} as a box seen from above: (east, north, half length, half
    thickness, yaw in degrees); its length runs from one end to the other, with its ends squared off."""
    thick = float(wall.get("thick_m", 0.15))
    (x0, y0), (x1, y1) = wall["from"], wall["to"]
    return ((x0 + x1) / 2, (y0 + y1) / 2, math.dist((x0, y0), (x1, y1)) / 2 + thick / 2, thick / 2,
            math.degrees(math.atan2(y1 - y0, x1 - x0)))


@dataclass
class Route:
    """A thing on a timed route: straight lines between (time, (east, north)) keys, facing the way it goes; away (under the
    ground) before the first key or after the last when told so."""
    thing: Thing
    keys: list[tuple[float, tuple[float, float]]]
    away_before: bool = False
    away_after: bool = False

    def where(self, time: float) -> tuple[float, float] | None:
        if time < self.keys[0][0]:
            return None if self.away_before else self.keys[0][1]
        if time > self.keys[-1][0]:
            return None if self.away_after else self.keys[-1][1]
        for (t0, a), (t1, b) in itertools.pairwise(self.keys):
            if t0 <= time <= t1:
                u = 0.0 if t1 == t0 else (time - t0) / (t1 - t0)
                return (a[0] + u * (b[0] - a[0]), a[1] + u * (b[1] - a[1]))
        return self.keys[-1][1]

    def yaw(self, time: float) -> float:
        yaw = self.thing.yaw_deg
        for (t0, a), (_, b) in itertools.pairwise(self.keys):
            if t0 <= time and math.dist(a, b) > 0.1:
                yaw = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
        return yaw
