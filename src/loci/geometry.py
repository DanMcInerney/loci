"""Geometry over the agent's own numbers (LEDGER-AND-MENTAL-MAP.md §2.1). Nothing here reads a sensor file.

The world frame is right-handed: x is the body's first facing, y is left, z is up, in metres. Angles are degrees:
- yaw: anticlockwise from +x seen from above (90 is left, 270 right);
- pitch: above the horizontal, looking up positive (the negative of ROS REP 103's pitch);
- roll: right side down positive;
- an attitude applies yaw, then pitch, then roll (Z-Y-X): body to world is Rz(yaw) . Ry(-pitch) . Rx(roll).

A sensor's axis is its own +x. A cone is that axis with a horizontal and an optional vertical field of view and an optional
range: it says a point was inside a sensor's view, never that the point was seen (walls and occlusion are unknown to loci). A view
narrower than 180 degrees is a camera's pinhole frame, and the cone is its pyramid.
Plain tuples; standard library only.

A `Box` is a thing's body: a box turned by its yaw, or a disc, upright cylinder or ball when it has `r`; `body` says which shape it draws and
`corners` where a turned box's corners lie, the one owner of a box's footprint (the map picture draws from it). `box_gap`, `box_gap_doubt`
and `point_gap` measure the gap between bodies (0 when they touch or overlap), `in_corridor` says whether a place lies in a stated free
corridor and `cone_reaches` whether it lies in a sensor's cone. Distances are horizontal unless the caller asks for 3D: a thing's
height is often unstated (`Box.z_known`)."""
from __future__ import annotations

import itertools
import math
import random
from dataclasses import dataclass, replace

Vec = tuple[float, float, float]
Mat = tuple[Vec, Vec, Vec]


def rotation(yaw_deg: float, pitch_deg: float = 0.0, roll_deg: float = 0.0) -> Mat:
    """The body-to-world rotation of an attitude: Rz(yaw) . Ry(-pitch) . Rx(roll)."""
    y, p, r = (math.radians(a) for a in (yaw_deg, pitch_deg, roll_deg))
    cy, sy, cp, sp, cr, sr = math.cos(y), math.sin(y), math.cos(p), math.sin(p), math.cos(r), math.sin(r)
    yaw = ((cy, -sy, 0.0), (sy, cy, 0.0), (0.0, 0.0, 1.0))
    pitch = ((cp, 0.0, -sp), (0.0, 1.0, 0.0), (sp, 0.0, cp))            # Ry(-p): the nose goes up for a positive pitch
    roll = ((1.0, 0.0, 0.0), (0.0, cr, -sr), (0.0, sr, cr))              # Rx(r): the left side goes up, the right side down
    return multiply(multiply(yaw, pitch), roll)


def multiply(a: Mat, b: Mat) -> Mat:
    return tuple(tuple(sum(a[i][k] * b[k][j] for k in range(3)) for j in range(3)) for i in range(3))  # type: ignore[return-value]


def transpose(m: Mat) -> Mat:
    return tuple(tuple(m[j][i] for j in range(3)) for i in range(3))  # type: ignore[return-value]


def apply(m: Mat, v: Vec) -> Vec:
    return (m[0][0] * v[0] + m[0][1] * v[1] + m[0][2] * v[2],
            m[1][0] * v[0] + m[1][1] * v[1] + m[1][2] * v[2],
            m[2][0] * v[0] + m[2][1] * v[1] + m[2][2] * v[2])


def add(a: Vec, b: Vec) -> Vec:
    return (a[0] + b[0], a[1] + b[1], a[2] + b[2])


def sub(a: Vec, b: Vec) -> Vec:
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def norm(v: Vec) -> float:
    return math.sqrt(v[0] * v[0] + v[1] * v[1] + v[2] * v[2])


def attitude(m: Mat) -> tuple[float, float, float]:
    """(yaw, pitch, roll) in degrees of a rotation, by this module's convention; yaw in [0, 360). At pitch +-90 the yaw and
    roll are not separable, and the roll is reported as 0."""
    pitch = math.degrees(math.asin(max(-1.0, min(1.0, m[2][0]))))
    if abs(m[2][0]) > 1.0 - 1e-12:
        return math.degrees(math.atan2(-m[0][1], m[1][1])) % 360.0, pitch, 0.0
    return (math.degrees(math.atan2(m[1][0], m[0][0])) % 360.0, pitch, math.degrees(math.atan2(m[2][1], m[2][2])))


def level(yaw_deg: float, ahead: float = 0.0, left: float = 0.0, up: float = 0.0) -> Vec:
    """An offset in the level body frame (ahead, left, up of a body facing `yaw_deg`) as a world offset: turned by the yaw
    only, never by pitch or roll, so a drone's camera looking down still writes "3 m ahead, 15 m down"."""
    y = math.radians(yaw_deg)
    return (ahead * math.cos(y) - left * math.sin(y), ahead * math.sin(y) + left * math.cos(y), up)


def compose(position: Vec, rot: Mat, offset: Vec, mount: Mat) -> tuple[Vec, Mat]:
    """A mounted part's world position and rotation: a sensor at `offset` with rotation `mount` on a body at `position`
    with rotation `rot`."""
    return add(position, apply(rot, offset)), multiply(rot, mount)


@dataclass(frozen=True, slots=True)
class Cone:
    """A sensor's view: its apex, its body-to-world rotation (axis +x), its fields of view in degrees and its range in metres.
    No vertical field of view: every height counts. No range: the view reaches as far as the agent's numbers do. A view narrower than
    180 degrees is a camera's frame, a pinhole pyramid: a point is inside when its offsets across and up, over its distance ahead of
    the apex, are within the tangent of half each field. A view of 180 or more is not a frame and is read as angles (azimuth and elevation)."""
    apex: Vec
    rot: Mat
    hfov_deg: float
    vfov_deg: float | None = None
    range_m: float | None = None

    def within(self, metres: float) -> Cone:
        """The same view, reaching no further than `metres`."""
        return replace(self, range_m=metres if self.range_m is None else min(self.range_m, metres))

    def contains(self, point: Vec) -> bool:
        """Whether `point` lies inside the cone: within the range and inside the fields of view (see the class). The apex itself counts."""
        local = apply(transpose(self.rot), sub(point, self.apex))
        distance = norm(local)
        if self.range_m is not None and distance > self.range_m:
            return False
        if distance == 0.0:
            return True
        if self.hfov_deg >= 180.0:
            if abs(math.degrees(math.atan2(local[1], local[0]))) > self.hfov_deg / 2.0:
                return False
            return self.vfov_deg is None or abs(math.degrees(math.atan2(local[2], math.hypot(local[0], local[1])))) <= self.vfov_deg / 2.0
        ahead = local[0]
        if ahead <= 0.0 or abs(local[1]) > ahead * math.tan(math.radians(self.hfov_deg / 2.0)):
            return False
        return self.vfov_deg is None or self.vfov_deg >= 180.0 or abs(local[2]) <= ahead * math.tan(math.radians(self.vfov_deg / 2.0))


@dataclass(frozen=True, slots=True)
class Box:
    """What loci believes of a thing's body at a time: its centre in `frame` (z 0 when no estimate gave a height: `z_known`
    says), its size as stated ({w, d, h} or {r, h?}; None when never stated), its yaw (the direction of its w side,
    anticlockwise; fused modulo 180, None when never stated) and the doubts of each."""
    frame: str
    centre: Vec
    z_known: bool
    size: dict[str, float] | None
    yaw_deg: float | None
    sigma_m: float
    yaw_sigma_deg: float | None = None
    size_sigma_m: float | None = None


# --- bodies: boxes, discs and balls ----------------------------------------------------------------------------------------------

SAMPLES = 400                   # draws behind the doubt of a gap: a standard deviation from n draws is off by about 1/sqrt(2n), 3.5% at 400,
                                # which is 0.01 m of a typical 0.3 m doubt, under the digits a reply prints; one gap costs about 10 ms
SEED = 7                        # fixed, so the same places give the same doubt every time they are asked about


@dataclass(frozen=True, slots=True)
class Body:
    """A shape to measure: "rect" (half-extents `a` by `b`, turned by `yaw_deg`), "round" (a disc or upright cylinder of radius `a`)
    or "ball" (radius `a`). `hh` is half the height (the radius for a ball; 0 when height does not count)."""
    kind: str
    centre: Vec
    a: float
    b: float
    hh: float
    yaw_deg: float = 0.0


def body(box: Box, three_d: bool) -> Body | None:
    """The box's body, or None when its size is not enough: a box needs w and d (and h in 3D); `r` alone is a disc, a ball in 3D;
    `r` with `h` is an upright cylinder in 3D and a disc otherwise. An unstated yaw is 0: w along x."""
    size = box.size or {}
    r, w, d, h = (size.get(key) for key in ("r", "w", "d", "h"))
    if r is not None:
        if three_d and h is None:
            return Body("ball", box.centre, r, r, r)
        return Body("round", box.centre, r, r, h / 2.0 if three_d else 0.0)
    if w is None or d is None or (three_d and h is None):
        return None
    return Body("rect", box.centre, w / 2.0, d / 2.0, h / 2.0 if three_d else 0.0, box.yaw_deg or 0.0)


def has_body(box: Box, three_d: bool = False) -> bool:
    """Whether the box's size is enough to draw a body: w and d (and h in 3D), or r."""
    return body(box, three_d) is not None


def _point(centre: Vec, three_d: bool) -> Body:
    return Body("ball" if three_d else "round", centre, 0.0, 0.0, 0.0)


def corners(body: Body) -> tuple[tuple[float, float], ...]:
    """The four horizontal corners of a "rect" body, counter-clockwise from its (+w, +d) corner."""
    c, s = math.cos(math.radians(body.yaw_deg)), math.sin(math.radians(body.yaw_deg))
    u, v = (c * body.a, s * body.a), (-s * body.b, c * body.b)
    return tuple((body.centre[0] + i * u[0] + j * v[0], body.centre[1] + i * u[1] + j * v[1]) for i, j in ((1, 1), (-1, 1), (-1, -1), (1, -1)))


def contains(box: Box, x: float, y: float) -> bool:
    """Whether the horizontal point (x, y), in the box's frame, lies in its body: a rect turned by its yaw, a disc by its radius.
    False when the box's size draws no body."""
    found = body(box, False)
    if found is None:
        return False
    dx, dy = x - found.centre[0], y - found.centre[1]
    if found.kind == "round":
        return math.hypot(dx, dy) <= found.a
    c, s = math.cos(math.radians(found.yaw_deg)), math.sin(math.radians(found.yaw_deg))
    return abs(c * dx + s * dy) <= found.a and abs(c * dy - s * dx) <= found.b


def distance(a: Vec, b: Vec, three_d: bool = True) -> float:
    """The distance between two points: in 3D, or between their projections on the ground."""
    return norm(sub(a, b)) if three_d else math.hypot(a[0] - b[0], a[1] - b[1])


def _to_rect(point: Vec, rect: Body) -> float:
    """The horizontal distance from a point to a "rect" body (0 inside)."""
    c, s = math.cos(math.radians(rect.yaw_deg)), math.sin(math.radians(rect.yaw_deg))
    dx, dy = point[0] - rect.centre[0], point[1] - rect.centre[1]
    return math.hypot(max(abs(dx * c + dy * s) - rect.a, 0.0), max(abs(-dx * s + dy * c) - rect.b, 0.0))


def _to_side(p: tuple[float, float], start: tuple[float, float], end: tuple[float, float]) -> float:
    dx, dy = end[0] - start[0], end[1] - start[1]
    t = 0.0 if dx == dy == 0.0 else max(0.0, min(1.0, ((p[0] - start[0]) * dx + (p[1] - start[1]) * dy) / (dx * dx + dy * dy)))
    return math.hypot(p[0] - start[0] - t * dx, p[1] - start[1] - t * dy)


def _separated(a: Body, b: Body, pa: tuple, pb: tuple) -> bool:
    """Whether a side of either "rect" body separates the two (the separating-axis test: the corners, projected on the side's
    direction, fall in intervals that do not meet)."""
    for body in (a, b):
        c, s = math.cos(math.radians(body.yaw_deg)), math.sin(math.radians(body.yaw_deg))
        for axis in ((c, s), (-s, c)):
            on_a, on_b = [x * axis[0] + y * axis[1] for x, y in pa], [x * axis[0] + y * axis[1] for x, y in pb]
            if min(on_a) > max(on_b) or min(on_b) > max(on_a):
                return True
    return False


def _rect_gap(a: Body, b: Body) -> float:
    """The horizontal gap between two "rect" bodies: 0 unless a side separates them, else the least distance from a corner of
    one to a side of the other (the nearest points of two convex shapes that do not meet are of that kind)."""
    pa, pb = corners(a), corners(b)
    if not _separated(a, b, pa, pb):
        return 0.0
    return min(_to_side(p, other[i], other[(i + 1) % 4]) for mine, other in ((pa, pb), (pb, pa)) for p in mine for i in range(4))


def _flat_gap(a: Body, b: Body) -> float:
    """The horizontal gap between two bodies that are not balls."""
    if a.kind == b.kind == "rect":
        return _rect_gap(a, b)
    if "rect" in (a.kind, b.kind):
        rect, disc = (a, b) if a.kind == "rect" else (b, a)
        return max(0.0, _to_rect(disc.centre, rect) - disc.a)
    return max(0.0, distance(a.centre, b.centre, False) - a.a - b.a)


def _gap(a: Body, b: Body, three_d: bool) -> float:
    """The gap between two bodies, 0 when they touch or overlap. Two upright prisms are as far apart as their footprints' gap and
    their heights' gap say together (Pythagoras: exact); a ball is as far as its centre is from the other body, less its radius."""
    if "ball" in (a.kind, b.kind):
        ball, other = (a, b) if a.kind == "ball" else (b, a)
        if other.kind == "ball":
            return max(0.0, distance(a.centre, b.centre) - a.a - b.a)
        flat = _flat_gap(_point(ball.centre, False), other)
        return max(0.0, math.hypot(flat, max(0.0, abs(ball.centre[2] - other.centre[2]) - other.hh)) - ball.a)
    flat = _flat_gap(a, b)
    return math.hypot(flat, max(0.0, abs(a.centre[2] - b.centre[2]) - a.hh - b.hh)) if three_d else flat


def box_gap(a: Box, b: Box, three_d: bool = False) -> float | None:
    """The gap between two boxes' bodies, 0 when they touch or overlap; None when a size is not enough to draw a body (see `body`).
    Both boxes are in one frame; the caller checks."""
    body_a, body_b = body(a, three_d), body(b, three_d)
    return None if body_a is None or body_b is None else _gap(body_a, body_b, three_d)


def _jittered(box: Box, rng: random.Random) -> Box:
    """One draw of what the box may really be: its centre, yaw and dimensions moved by their stated doubts."""
    x, y, z = box.centre
    size = None if box.size is None else {key: max(0.0, v + rng.gauss(0.0, box.size_sigma_m or 0.0)) for key, v in box.size.items()}
    yaw = None if box.yaw_deg is None else box.yaw_deg + rng.gauss(0.0, box.yaw_sigma_deg or 0.0)
    return replace(box, centre=(x + rng.gauss(0.0, box.sigma_m), y + rng.gauss(0.0, box.sigma_m),
                                z + rng.gauss(0.0, box.sigma_m) if box.z_known else z), size=size, yaw_deg=yaw)


def box_gap_doubt(a: Box, b: Box, three_d: bool = False) -> tuple[float, float] | None:
    """`box_gap` at the best estimates, and the standard deviation of the gap over `SAMPLES` draws of both boxes' doubts (each centre
    by `sigma_m` on every axis, each yaw by `yaw_sigma_deg`, each dimension by `size_sigma_m`; a fixed seed). None when `box_gap` is."""
    best = box_gap(a, b, three_d)
    if best is None:
        return None
    rng = random.Random(SEED)
    drawn = [box_gap(_jittered(a, rng), _jittered(b, rng), three_d) for _ in range(SAMPLES)]
    mean = sum(drawn) / SAMPLES                                                    # type: ignore[arg-type]
    return best, math.sqrt(sum((g - mean) ** 2 for g in drawn) / (SAMPLES - 1))   # type: ignore[operator]


def point_gap(box: Box, point: Vec, point_z_known: bool = True) -> float:
    """The distance from a point to a box's body (0 inside), or to its centre when it has no size. In 3D when the point and the box
    both have a height and the box has a vertical size (or no footprint to be horizontal about); else horizontal."""
    three_d = point_z_known and box.z_known and (body(box, True) is not None or body(box, False) is None)
    return _gap(_point(point, three_d), body(box, three_d) or _point(box.centre, three_d), three_d)


# --- places in corridors and cones -----------------------------------------------------------------------------------------------

def in_corridor(start: Vec, yaw_deg: float, length_m: float, width_m: float, point: Vec) -> bool:
    """Whether the point lies in a level corridor: from `start` along `yaw_deg`, `length_m` long and `width_m` wide. Horizontal only:
    a corridor states no height."""
    c, s = math.cos(math.radians(yaw_deg)), math.sin(math.radians(yaw_deg))
    dx, dy = point[0] - start[0], point[1] - start[1]
    return 0.0 <= dx * c + dy * s <= length_m and abs(-dx * s + dy * c) <= width_m / 2.0


def _unit(v: Vec) -> Vec:
    n = norm(v)
    return (v[0] / n, v[1] / n, v[2] / n)


_BALL = tuple(_unit(v) for v in itertools.product((-1.0, 0.0, 1.0), repeat=3) if any(v))   # 26 directions: cube faces, edges, corners


def cone_reaches(cone: Cone, point: Vec, radius_m: float = 0.0) -> bool:
    """Whether the cone holds `point`, or, with `radius_m`, any point within that radius of it. The ball is tested at its centre, at
    the apex (inside the ball it counts) and at 26 points spread over its surface (the cube's faces, edges and corners): a cone that
    only grazes the ball between those points is missed, a sliver at most."""
    if radius_m <= 0.0:
        return cone.contains(point)
    reach = norm(sub(point, cone.apex))
    if reach <= radius_m:
        return True
    if cone.range_m is not None and reach > cone.range_m + radius_m:
        return False
    return cone.contains(point) or any(cone.contains(add(point, (d[0] * radius_m, d[1] * radius_m, d[2] * radius_m))) for d in _BALL)


def reaches(cone: Cone, point: Vec, z_known: bool, radius_m: float = 0.0) -> bool:
    """Whether the cone holds the point, or with `radius_m` any point within that radius of it. A point whose height is not known
    (`z_known` False: its z is the floor, 0) is tried at the floor and at the cone's apex height."""
    return cone_reaches(cone, point, radius_m) or (not z_known and cone_reaches(cone, (point[0], point[1], cone.apex[2]), radius_m))
