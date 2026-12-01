"""The frame of the map picture (LMM-PLAN §2.2): what it is centred on and in whose axes, where its three panels lie, where a point of the
centre's axes lands in each, and the things and spaces as shapes in those axes.

The axes of the centre: the robot's (and a look's whose body states a yaw) are `ahead`, `left`, `up` of the level body at the look, so the
picture reads in the frame the agent writes `at` in; a thing's, and a look with no yaw, are the map's `x`, `y`, `z`. Both are one triple
e = (e1, e2, e3) of metres from the centre, and the three panels differ only in which two of them they show (`PANELS`). They lie one under
the other at one scale: the top panel is a square, each side panel as tall as what it draws needs."""
from __future__ import annotations

import math
from dataclasses import dataclass

from .claims import MAP, SELF, is_world
from .derive import Beliefs
from .errors import LociError
from .geometry import Box, Vec, body, corners, level
from .identities import unknown_thing
from .looks import BodyPose, Look, faces

P, T = 480, 16                  # a panel is P pixels wide under a title strip of T pixels; the top one is P tall, the image P wide
PAD_PX, MIN_STRIP_PX = 20, 64   # room above and below what a side panel draws, and the least it is tall (its ticks and axis labels)
Colour = tuple[int, int, int]


@dataclass(frozen=True, slots=True)
class Centre:
    """What the picture is centred on: `of` is "self", a thing's handle, a look's id or None (the middle of the map); `look` the look
    it stands at; `position` in `frame`, the world frame the picture draws (`map`, or the frame the robot's poses name); `yaw_deg` the
    turn of its axes, None for the frame's own."""
    of: str | None
    look: Look | None
    position: Vec
    yaw_deg: float | None
    frame: str = MAP

    @property
    def axes(self) -> str:
        return "map" if self.yaw_deg is None else "self"

    @property
    def offset(self) -> Vec:
        """What turns an e into the value a named axis reads: nothing for the robot's axes (relative to its base), the centre for the
        map's (coordinates in map)."""
        return (0.0, 0.0, 0.0) if self.yaw_deg is not None else self.position

    def turn(self, e1: float, e2: float) -> tuple[float, float]:
        """An offset of the centre's axes as an offset in map."""
        return level(self.yaw_deg or 0.0, e1, e2)[:2]

    def local(self, point: Vec) -> Vec:
        """A map point in the centre's axes."""
        return level(-(self.yaw_deg or 0.0), point[0] - self.position[0], point[1] - self.position[1], point[2] - self.position[2])


# --- the three panels ----------------------------------------------------------------------------------------------------------
# Per axes, per panel: its title, the (index into e, sign) of its horizontal and its vertical, and the names of both for the data.
PANELS: dict[str, tuple[tuple[str, str, tuple[int, int], tuple[int, int], str, str], ...]] = {
    "self": (("z", "from above (z)", (1, -1), (0, 1), "-left", "ahead"),
             ("x", "from behind (x)", (1, -1), (2, 1), "-left", "up"),
             ("y", "from the right (y)", (0, 1), (2, 1), "ahead", "up")),
    "map": (("z", "from above (z)", (0, 1), (1, 1), "+x", "+y"),
            ("x", "from behind (x)", (1, -1), (2, 1), "-y", "+z"),
            ("y", "from the right (y)", (0, 1), (2, 1), "+x", "+z"))}
AXES_TEXT = {"self": "from above ahead is up and left is left; from behind left is left; from the right ahead is right",
             "map": "from above +x is right and +y is up; along x +y is left; along y +x is right"}


@dataclass(frozen=True, slots=True)
class Panel:
    axis: str
    title: str
    x0: int
    y0: int
    h: int
    horizontal: tuple[int, int]
    vertical: tuple[int, int]
    right: str
    up: str

    @property
    def box(self) -> tuple[int, int, int, int]:
        return (self.x0, self.y0, self.x0 + P, self.y0 + self.h)


class Layout:
    """Where things land: `radius` metres either side of the centre, one scale in every panel. The top panel is P tall; the side panels
    are as tall as the heights `low` to `high` (metres of e3: what they draw) and `PAD_PX` above and below take, between `MIN_STRIP_PX`
    and P, centred on the middle of them."""

    def __init__(self, centre: Centre, radius: float, low: float, high: float):
        self.centre, self.radius, self.zmid = centre, radius, (low + high) / 2.0
        self.mpp = 2.0 * radius / P
        strip = min(P, max(MIN_STRIP_PX, math.ceil((high - low) / self.mpp) + 2 * PAD_PX))
        tops, heights = [T, 2 * T + P, 3 * T + P + strip], [P, strip, strip]
        self.panels = [Panel(axis, title, 0, top, height, horizontal, vertical, right, up)
                       for top, height, (axis, title, horizontal, vertical, right, up) in zip(tops, heights, PANELS[centre.axes], strict=True)]
        self.size = (P, 3 * T + P + 2 * strip)                # the image's width and height
        self.mid = (0.0, 0.0, self.zmid)                      # the e that lies at a panel's middle, per index

    def px(self, panel: Panel, e: Vec) -> tuple[float, float]:
        """Where a point of the centre's axes lands in a panel, in image pixels (x right, y down)."""
        (kh, sh), (kv, sv) = panel.horizontal, panel.vertical
        return (panel.x0 + P / 2 + sh * (e[kh] - self.mid[kh]) / self.mpp, panel.y0 + panel.h / 2 - sv * (e[kv] - self.mid[kv]) / self.mpp)


# --- the centre ----------------------------------------------------------------------------------------------------------------

def _unplaced(why: str) -> LociError:
    return LociError("unplaced", why, where="near", allowed=["a thing or look placed in a world frame (map, or the frame your poses name)",
                                                             "no near: you, else the whole map"])


def _at(of: str, look: Look, body: BodyPose) -> Centre:
    return Centre(of, look, body.position, body.yaw_deg if faces(body) else None, body.frame)


def posed_in(b: Beliefs, frame: str) -> list[Look]:
    """The looks with a body in `frame` at or before `b.now`, oldest first: the track the picture draws."""
    return [look for look in b.looks.all() if look.t <= b.now and look.body is not None and look.body.frame == frame]


def resolve(b: Beliefs, near: str | None) -> Centre | None:
    """The centre `near` names (LMM-PLAN §2.2: a thing first, then a look; none, or `self`, is the robot at its latest look posed in a
    world frame), with the frame it is placed in, which the picture draws; None when there is no `near` and no posed look, so the middle
    of everything in map is the caller's to find."""
    if near is None or near == SELF:
        latest = next((look for look in reversed(b.looks.all()) if look.t <= b.now and look.body is not None and is_world(look.body.frame)), None)
        if latest is None:
            if near is None:
                return None
            raise _unplaced("you have no look with a pose in a world frame to centre on")
        return _at(SELF, latest, latest.body)                                      # type: ignore[arg-type]
    handle = b.resolve(near)
    if handle is not None:
        box = b.box(handle)
        if box is None or not is_world(box.frame):
            raise _unplaced(f"{handle} has no place in a world frame")
        return Centre(handle, None, box.centre, None, box.frame)
    look = b.looks.get(near)
    if look is None:
        raise unknown_thing(near, "near", b.things, b.latest_things)
    if look.body is None or not is_world(look.body.frame):
        raise _unplaced(f"{look.id} has no pose in a world frame")
    return _at(look.id, look, look.body)


# --- things and spaces as shapes -------------------------------------------------------------------------------------------------

@dataclass(frozen=True, slots=True)
class Shape:
    """A thing or space as the picture draws it, in the centre's axes: its centre `e`, the footprint corners (e1, e2) or the radius, its
    height range in e3 (None: unknown, drawn on the floor, whose e3 is `floor`) and the doubt of its place."""
    handle: str
    e: Vec
    corners: tuple[tuple[float, float], ...]
    radius: float | None
    z: tuple[float, float] | None
    z_known: bool
    floor: float
    sigma_m: float
    colour: Colour
    space: bool = False

    @property
    def distance(self) -> float:
        return math.hypot(self.e[0], self.e[1])

    def across(self, k: int) -> tuple[float, float]:
        """The footprint's extent along e1 (k = 0) or e2 (k = 1), low to high: a turned box's corners reach |a cos t| + |b sin t| each
        side of its centre, a disc its radius, a body with no size nothing."""
        if self.corners:
            values = [c[k] for c in self.corners]
            return min(values), max(values)
        return self.e[k] - (self.radius or 0.0), self.e[k] + (self.radius or 0.0)

    @property
    def reach(self) -> float:
        """How far the footprint reaches from its centre along e1 or e2, the larger of the two."""
        return max((high - low) / 2.0 for low, high in (self.across(0), self.across(1)))


def shape(centre: Centre, handle: str, box: Box, colour: Colour, space: bool = False) -> Shape:
    """`box` in the centre's axes. Its footprint is the box's `geometry.body` (a body with no size is a point), its height range its
    centre's height over its height; an unknown height is None, and a space with no known height stands on the floor."""
    e = centre.local(box.centre)
    height = (box.size or {}).get("h") or 0.0
    found = body(box, False)
    turned = tuple(centre.local((x, y, box.centre[2]))[:2] for x, y in corners(found)) if found is not None and found.kind == "rect" else ()
    radius = found.a if found is not None and found.kind == "round" else None
    z = (e[2] - height / 2.0, e[2] + height / 2.0) if box.z_known else (e[2], e[2] + height) if space else None
    return Shape(handle, e, turned, radius, z, box.z_known, -centre.position[2], box.sigma_m, colour, space)
