"""Placement (BUILD-PLAN §2.2): fusing the agent's position estimates by precision, telling a move from noise, and the box a
thing is believed to fill.

The estimates themselves come from `locate` (a relative position resolved against its look's pose, lat/lon through the join).
Estimates in different frames are never fused or compared, and a thing's first estimate in a view frame is no arrival. Per thing
and frame, in time order, a movable thing's estimate that disagrees with its segment by more than `MOVE_K` combined doubts starts a
new segment (a move); a fixed or transient thing fuses everything and flags the outlier; a mobile thing is never fused, only
tracked. A thing's box adds its size (fused by inverse variance where doubts are stated, else the latest) and its yaw (fused
modulo 180)."""
from __future__ import annotations

import math
from bisect import bisect_left
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import TYPE_CHECKING

from .claims import Claim, is_view
from .geometry import Box

if TYPE_CHECKING:
    from .identities import Thing
    from .locate import Geo

R95 = 2.4477                    # sqrt(-2 ln 0.05): the 95% radius of a 2-D Gaussian, in sigma. Gives `within_m` and the duplicate gate
MOVE_K = 3.0                    # a 2-D disagreement past 3 combined sigma happens by chance about 1% of the time (e^-4.5): a move
DEFAULT_SIGMA_M = 1.0           # doubt of a position given without `sigma_m`
DEFAULT_SIGMA_SHARE = 0.1       # plus this share of the distance from `self`, for relative positions without `sigma_m`
MOBILE_DRIFT_MPS = 1.0          # the least rate at which a mobile thing's place doubt grows when unseen (walking pace)
VELOCITY_POINTS = 5             # a mobile thing's velocity comes from at most its last 5 estimates in one track
_VARIANCE_FLOOR = 1e-12         # a sigma of 0 is exact; this only keeps the fusion arithmetic finite
_VARIANCE_CEILING = 1e30        # a doubt past 1e15 m says no more than this one (the schemas stop at 1e7 m); keeps 1/variance finite


@dataclass(slots=True)
class Pose:
    """The agent's body at one look, in the frame's metres (lat/lon already in the map or the local plane): `run` is the look's id."""
    t: float
    run: str
    frame: str
    x: float
    y: float
    z: float | None
    heading: float | None          # degrees anticlockwise from +x; None when the facing is unknown
    sigma: float
    heading_sigma: float


@dataclass(slots=True)
class Est:
    """One position estimate in absolute metres."""
    t: float
    run: str
    frame: str
    x: float
    y: float
    z: float | None
    sigma: float


@dataclass(slots=True)
class Segment:
    """A stay: the estimates fused since the last move. `v` is the variance of the mean."""
    frame: str
    t0: float
    t1: float
    x: float
    y: float
    v: float
    n: int
    run: str                       # the run of the first estimate
    z: float | None = None
    vz: float = 0.0
    moved: bool = False            # opened by a move rather than the first estimate


@dataclass(slots=True)
class Place:
    """Where a thing is believed to be at a time: a segment's mean, or a mobile thing's latest point with doubt grown since."""
    frame: str
    x: float
    y: float
    z: float | None
    sigma: float
    since: float
    estimates: int


@dataclass(slots=True)
class Conflict:
    thing: str
    t: float
    run: str
    why: str
    open: bool


@dataclass
class Track:
    """Everything placed about one thing."""
    dynamics: str
    frame: str                                                      # the frame of the latest estimate
    segments: dict[str, list[Segment]] = field(default_factory=dict)   # per frame; empty for a mobile thing
    points: dict[str, list[Est]] = field(default_factory=dict)         # per frame; mobile things only
    conflicts: list[Conflict] = field(default_factory=list)
    starts: list[float] = field(default_factory=list)               # when it arrived somewhere new, the first sighting left out
    gap_s: float = 0.0                                              # a mobile track breaks where the gap passes this
    _t0s: dict[str, list[float]] = field(default_factory=dict)

    @property
    def mobile(self) -> bool:
        return self.dynamics == "mobile"

    def current(self) -> Segment | Est:
        return self.points[self.frame][-1] if self.mobile else self.segments[self.frame][-1]

    def first_t(self) -> float:
        if self.mobile:
            return min(points[0].t for points in self.points.values())
        return min(segments[0].t0 for segments in self.segments.values())

    def _speed(self, frame: str) -> float:
        velocity = self.velocity_of(frame)
        return velocity[2] if velocity else 0.0

    def place(self, now: float, frame: str | None = None) -> Place | None:
        """The current place in `frame` (default: the latest estimate's frame) at `now`."""
        frame = frame or self.frame
        if self.mobile:
            if frame not in self.points:
                return None
            point = self.points[frame][-1]
            return Place(frame, point.x, point.y, point.z, self._sigma_at(frame, point, now), point.t, 1)
        if frame not in self.segments:
            return None
        seg = self.segments[frame][-1]
        return Place(frame, seg.x, seg.y, seg.z, math.sqrt(seg.v), seg.t0, seg.n)

    def _sigma_at(self, frame: str, point: Est, now: float) -> float:
        growth = max(self._speed(frame), MOBILE_DRIFT_MPS) * max(0.0, now - point.t)
        return math.hypot(point.sigma, growth)

    def place_before(self, when: float) -> Place | None:
        """The place believed just before `when`: the latest segment (or point) that started before it, in any frame."""
        best: tuple[float, Place] | None = None
        for frame in (self.points if self.mobile else self.segments):
            if self.mobile:
                items = self.points[frame]
                index = bisect_left([p.t for p in items], when) - 1
                if index >= 0 and (best is None or items[index].t > best[0]):
                    p = items[index]
                    best = (p.t, Place(frame, p.x, p.y, p.z, p.sigma, p.t, 1))
            else:
                t0s = self._t0s.get(frame)
                if t0s is None:
                    t0s = self._t0s[frame] = [seg.t0 for seg in self.segments[frame]]
                index = bisect_left(t0s, when) - 1
                if index >= 0 and (best is None or t0s[index] > best[0]):
                    seg = self.segments[frame][index]
                    best = (seg.t0, Place(frame, seg.x, seg.y, seg.z, math.sqrt(seg.v), seg.t0, seg.n))
        return best[1] if best else None

    def start_before(self, when: float | None) -> float | None:
        """The time of the latest arrival before `when` (the latest arrival at all when None); None when it never moved."""
        if not self.starts:
            return None
        if when is None:
            return self.starts[-1]
        index = bisect_left(self.starts, when) - 1
        return self.starts[index] if index >= 0 else None

    def velocity_of(self, frame: str) -> tuple[float, float, float, float] | None:
        """(vx, vy, speed, heading) of a mobile thing from the last `VELOCITY_POINTS` points of its current track."""
        points = self.points.get(frame) if self.mobile else None
        if not points or len(points) < 2:
            return None
        start = len(points) - 1
        while start > 0 and points[start].t - points[start - 1].t <= self.gap_s:
            start -= 1
        chosen = points[max(start, len(points) - VELOCITY_POINTS):]
        if len(chosen) < 2 or chosen[-1].t <= chosen[0].t:
            return None
        span = chosen[-1].t - chosen[0].t
        vx, vy = (chosen[-1].x - chosen[0].x) / span, (chosen[-1].y - chosen[0].y) / span
        return vx, vy, math.hypot(vx, vy), math.degrees(math.atan2(vy, vx)) % 360.0

    def velocity(self, now: float) -> dict[str, float | None] | None:
        """A mobile thing's velocity, and its place doubt now: `{vx, vy, speed_mps, heading_deg}` once two points of one track
        allow it, always `sigma_now_m`."""
        if not self.mobile:
            return None
        place = self.place(now)
        moving = self.velocity_of(self.frame)
        found: dict[str, float | None] = {"sigma_now_m": place.sigma if place else None}
        if moving:
            found.update(vx=moving[0], vy=moving[1], speed_mps=moving[2], heading_deg=moving[3])
        return found


def _variance(sigma: float) -> float:
    return min(max(sigma * sigma, _VARIANCE_FLOOR), _VARIANCE_CEILING)


def _fuse(seg: Segment, est: Est) -> None:
    """Inverse-variance fusion of one more estimate into a segment (z only over the estimates that have one)."""
    ve = _variance(est.sigma)
    v = 1.0 / (1.0 / seg.v + 1.0 / ve)
    seg.x = v * (seg.x / seg.v + est.x / ve)
    seg.y = v * (seg.y / seg.v + est.y / ve)
    seg.v, seg.n, seg.t1 = v, seg.n + 1, est.t
    if est.z is not None:
        if seg.z is None:
            seg.z, seg.vz = est.z, ve
        else:
            vz = 1.0 / (1.0 / seg.vz + 1.0 / ve)
            seg.z, seg.vz = vz * (seg.z / seg.vz + est.z / ve), vz


def _open(est: Est, moved: bool = False) -> Segment:
    return Segment(est.frame, est.t, est.t, est.x, est.y, _variance(est.sigma), 1, est.run, est.z, _variance(est.sigma), moved)


def _why(d: float, c: float) -> str:
    return f"an estimate {d:.2f} m from the believed place, past {MOVE_K:g} times the combined doubt ({c:.2f} m)"


def _fixed_frame(handle: str, ests: list[Est], conflicts: list[Conflict]) -> list[Segment]:
    """Fixed and transient things: one segment, everything fuses; an outlier is flagged and stays open until a later estimate
    agrees with the segment."""
    seg, flagged = _open(ests[0]), []
    for est in ests[1:]:
        d, c = math.hypot(est.x - seg.x, est.y - seg.y), math.sqrt(seg.v + _variance(est.sigma))
        if d > MOVE_K * c:
            flagged.append(Conflict(handle, est.t, est.run, _why(d, c), True))
        else:
            for conflict in flagged:
                conflict.open = False
        _fuse(seg, est)
    conflicts.extend(flagged)
    return [seg]


def _movable_frame(handle: str, ests: list[Est], conflicts: list[Conflict]) -> list[Segment]:
    """A movable thing: past `MOVE_K` combined doubts the thing moved; one look back withdraws a move seen only once if the next
    estimate is back at the old place."""
    segments = [_open(ests[0])]
    for est in ests[1:]:
        cur = segments[-1]
        if len(segments) >= 2 and cur.n == 1 and cur.moved:
            prev = segments[-2]
            d, c = math.hypot(est.x - prev.x, est.y - prev.y), math.sqrt(prev.v + _variance(est.sigma))
            if d <= MOVE_K * c:
                lone = math.hypot(cur.x - prev.x, cur.y - prev.y)
                conflicts.append(Conflict(handle, cur.t0, cur.run, _why(lone, c) + "; the next estimate was back at the old place", False))
                segments.pop()
                _fuse(prev, est)
                continue
        d, c = math.hypot(est.x - cur.x, est.y - cur.y), math.sqrt(cur.v + _variance(est.sigma))
        if d > MOVE_K * c:
            segments.append(_open(est, moved=True))
        else:
            _fuse(cur, est)
    return segments


def build_track(handle: str, dynamics: str, ests: list[Est], mobile_gap_s: float) -> Track | None:
    """The track of one thing from its estimates in time order; None when it has none."""
    if not ests:
        return None
    track = Track(dynamics=dynamics, frame=ests[-1].frame, gap_s=mobile_gap_s)
    by_frame: dict[str, list[Est]] = {}
    for est in ests:
        by_frame.setdefault(est.frame, []).append(est)
    if dynamics == "mobile":
        track.points = by_frame
        track.starts = sorted(est.t for est in ests)[1:]
    else:
        make = _movable_frame if dynamics == "movable" else _fixed_frame
        track.segments = {frame: make(handle, found, track.conflicts) for frame, found in by_frame.items()}
        # A view frame belongs to one observation: the first estimate in it says nothing about the thing having moved.
        every = sorted((seg.t0, index == 0 and is_view(frame)) for frame, segments in track.segments.items()
                       for index, seg in enumerate(segments))
        track.starts = [t for t, in_view in every[1:] if not in_view]
    return track


def estimates(geo: Geo, claims: list[Claim] | None) -> list[Est]:
    """The placeable estimates among a thing's position claims, in claim order."""
    found = (geo.locate(claim) for claim in claims or ())
    return [est for est in found if est is not None]


# --- the box ---------------------------------------------------------------------------------------------------------------------

def fuse_size(claims: list[Claim]) -> tuple[dict[str, float] | None, float | None]:
    """The size a thing is believed to have and the doubt of it. The latest stated size says which dimensions there are ({r} or
    {w, d, h}); each is the inverse-variance fusion of the estimates that state it with a `sigma_m`, else the latest stated one.
    The doubt is the largest of the fused dimensions' (None when no estimate stated one)."""
    sizes = [(claim.value, (claim.uncertainty or {}).get("sigma_m")) for claim in claims if isinstance(claim.value, dict) and claim.value]
    if not sizes:
        return None, None
    size: dict[str, float] = {}
    doubts: list[float] = []
    for key in sizes[-1][0]:
        found = [(value[key], doubt) for value, doubt in sizes if key in value]
        stated = [(number, doubt) for number, doubt in found if doubt is not None]
        if stated:
            weights = [1.0 / _variance(float(doubt)) for _, doubt in stated]
            size[key] = sum(w * number for w, (number, _) in zip(weights, stated, strict=True)) / sum(weights)
            doubts.append(1.0 / math.sqrt(sum(weights)))
        else:
            size[key] = float(found[-1][0])
    return size, max(doubts) if doubts else None


def fuse_yaw(found: list[tuple[float, float | None]]) -> tuple[float, float | None] | None:
    """The yaw a box is believed to have, modulo 180 (a box looks the same turned half a circle), from (yaw, doubt) estimates in
    degrees: the circular mean of twice the angles, weighted by one over the doubt squared. An estimate that states no doubt takes
    the largest stated one; when none states a doubt the estimates weigh the same and the fused doubt is None."""
    if not found:
        return None
    stated = [doubt for _, doubt in found if doubt is not None]
    worst = max(stated) if stated else None
    weights = [1.0 if worst is None else 1.0 / _variance(worst if doubt is None else doubt) for _, doubt in found]
    sine = sum(w * math.sin(math.radians(2.0 * yaw)) for w, (yaw, _) in zip(weights, found, strict=True))
    cosine = sum(w * math.cos(math.radians(2.0 * yaw)) for w, (yaw, _) in zip(weights, found, strict=True))
    return (math.degrees(math.atan2(sine, cosine)) / 2.0) % 180.0, None if worst is None else 1.0 / math.sqrt(sum(weights))


def box(place: Place, thing: Thing, orient: Callable[[Claim], tuple[str, float, float | None] | None]) -> Box:
    """What a thing is believed to fill, around its believed place. The size is fused over every estimate of it. The yaw is fused
    over the estimates in the place's frame since the place began (a thing that moved turned with it); a mobile thing's is its
    latest. Each yaw is resolved through its look's yaw, like a relative position."""
    size, size_sigma = fuse_size(thing.attrs.get("loci.size", []))
    turns = [found for found in (orient(claim) for claim in thing.attrs.get("loci.yaw", ()) if claim.t >= place.since)
             if found is not None and found[0] == place.frame]
    fused = fuse_yaw([(yaw, doubt) for _, yaw, doubt in (turns[-1:] if thing.dynamics == "mobile" else turns)])
    return Box(place.frame, (place.x, place.y, place.z or 0.0), place.z is not None, size, None if fused is None else fused[0],
               place.sigma, None if fused is None else fused[1], size_sigma)


def distance(a: Place, b: Place) -> float | None:
    """The horizontal distance between two places in one frame; None across frames."""
    return math.hypot(a.x - b.x, a.y - b.y) if a.frame == b.frame else None


def travelled(poses: list[Pose]) -> dict[str, float]:
    """The total horizontal distance of the agent's track, per frame."""
    total: dict[str, float] = {}
    last: dict[str, Pose] = {}
    for pose in poses:
        before = last.get(pose.frame)
        if before is not None:
            total[pose.frame] = total.get(pose.frame, 0.0) + math.hypot(pose.x - before.x, pose.y - before.y)
        else:
            total.setdefault(pose.frame, 0.0)
        last[pose.frame] = pose
    return total
