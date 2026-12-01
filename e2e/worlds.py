"""Four synthetic worlds for the plug-and-play acceptance suite (BUILD-PLAN §7.2): a house, a warehouse, an airspace and a
road network. Each is pure Python and deterministic per `(world, seed)`; time starts at `T0` = 2026-12-14T06:00:00Z.

A world is the truth: where every thing is and what state it is in at any time (`World.at`), where the scripted agent
stands (`stops`) and what changes (`changes`). The agent in `world_agent.py` reads only `World.at` for what is in view now.

All truth is in local metres (x east, y north, z up). A world with frame "wgs84" (the airspace) has an `origin` (lat, lon),
and `to_wgs84` / `from_wgs84` convert; the BUILD-PLAN's `(lat, lon)` centres and poses are metres here. Choices where the
plan was silent are marked "decision" below and listed in the lane report."""
from __future__ import annotations

import math
import random
from bisect import bisect_right
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime

HOUR, DAY = 3600.0, 86400.0
MIDNIGHT = datetime(2026, 12, 14, tzinfo=UTC).timestamp()            # day 1, 00:00
T0 = MIDNIGHT + 6 * HOUR                                             # 2026-12-14T06:00:00Z
WORLDS = ("house", "warehouse", "airspace", "roads")
EARTH_RADIUS_M = 6_371_008.8

Position = tuple[float, float, float]


def hour(day: int, h: int, m: int = 0, s: int = 0) -> float:
    """Day `day` (1-based) at h:m:s UTC."""
    return MIDNIGHT + (day - 1) * DAY + h * HOUR + m * 60 + s


@dataclass(frozen=True)
class Space:
    """A room, aisle, waypoint, junction or segment. `size` is {"r"} or {"w", "d"} (empty: no known extent). `connects` names
    the spaces and things it joins (a route node). `states` is `((t, value), ...)`, ascending."""
    name: str
    kind: str
    centre: tuple[float, float]
    size: dict
    connects: tuple[str, ...] = ()
    states: tuple[tuple[float, str], ...] = ()


@dataclass(frozen=True)
class Stay:
    """A thing is at `position` (None: absent) in `space` from `t_from` to `t_to` (None: open). For a mobile thing the stays
    are waypoints: its position at `t_from`, and it moves in a straight line to the next waypoint."""
    t_from: float
    t_to: float | None
    space: str | None
    position: Position | None


@dataclass(frozen=True)
class Thing:
    name: str
    kind: str
    dynamics: str
    size: dict
    schedule: tuple[Stay, ...]
    states: tuple[tuple[float, str], ...] = ()
    connects: tuple[str, ...] = ()


@dataclass(frozen=True)
class Stop:
    """Where the agent stands for `looks` looks 20 s apart. `pose` is (x, y, heading_deg anticlockwise from +x); `z` is the
    altitude; `round` numbers the pass (a round, a loop, a drive) the stop belongs to."""
    t: float
    pose: tuple[float, float, float]
    space: str
    looks: int = 1
    z: float = 0.0
    round: int = 0


@dataclass(frozen=True)
class TruthEvent:
    t: float
    thing: str
    event: str                      # moved | gone | reappeared | appeared | state_changed
    detail: dict


@dataclass
class World:
    name: str
    seed: int
    frame: str                      # "map" | "wgs84"
    spaces: dict[str, Space]
    things: dict[str, Thing]
    stops: list[Stop]
    fov_m: float
    never_visited: str
    visibility: str                 # "space": things inside the stop's space; "range": any thing within fov_m
    days: tuple[float, ...]         # the start of each day (the airspace's "days" are 6 h)
    end: float
    route: tuple[str, str]          # the route question asked at the end of each round
    origin: tuple[float, float] | None = None
    contain_mobile: bool = False    # a mobile thing is `in` the space its position lies in
    _starts: dict = field(default_factory=dict, compare=False, repr=False)

    # --- the truth at a time ---------------------------------------------------------------------------------------
    def at(self, t: float) -> dict[str, tuple[Position | None, str | None, str | None]]:
        """Every space and thing: (position, space it is in, state). A mobile thing's position is interpolated."""
        out: dict[str, tuple[Position | None, str | None, str | None]] = {}
        for space in self.spaces.values():
            out[space.name] = ((space.centre[0], space.centre[1], 0.0), None, _state(space.states, t))
        for thing in self.things.values():
            out[thing.name] = (*self._place(thing, t), _state(thing.states, t))
        return out

    def _place(self, thing: Thing, t: float) -> tuple[Position | None, str | None]:
        i = self.stay_index(thing.name, t)
        if i < 0:
            return None, None
        stay = thing.schedule[i]
        if thing.dynamics != "mobile":
            return stay.position, stay.space
        nxt = thing.schedule[i + 1] if i + 1 < len(thing.schedule) else None
        if nxt is None or stay.position is None or nxt.position is None:
            position = stay.position
        else:
            f = (t - stay.t_from) / (nxt.t_from - stay.t_from)
            position = tuple(a + f * (b - a) for a, b in zip(stay.position, nxt.position, strict=True))
        return position, (self.space_of(position) if self.contain_mobile and position else None)

    def stay_index(self, name: str, t: float) -> int:
        """The index of the stay (a non-mobile thing) or leg (a mobile thing) that holds `t`; -1 before the first."""
        thing = self.things[name]
        starts = self._starts.get(name)
        if starts is None:
            starts = self._starts[name] = [stay.t_from for stay in thing.schedule]
        return bisect_right(starts, t) - 1

    def space_of(self, position: Position | None) -> str | None:
        """The first space with an extent that holds the position horizontally (boundaries included)."""
        if position is None:
            return None
        for space in self.spaces.values():
            if inside(position, space):
                return space.name
        return None

    def adjacent(self, space: str) -> frozenset[str]:
        """The route nodes the stop's space sees whatever their distance: what it connects, and what connects it."""
        names = set(self.spaces[space].connects)
        names |= {n for n, th in self.things.items() if space in th.connects}
        names |= {n for n, sp in self.spaces.items() if space in sp.connects}
        return frozenset(names)

    def to_wgs84(self, x: float, y: float) -> tuple[float, float]:
        lat0, lon0 = self.origin
        return (lat0 + math.degrees(y / EARTH_RADIUS_M),
                lon0 + math.degrees(x / (EARTH_RADIUS_M * math.cos(math.radians(lat0)))))

    def from_wgs84(self, lat: float, lon: float) -> tuple[float, float]:
        lat0, lon0 = self.origin
        return (math.radians(lon - lon0) * EARTH_RADIUS_M * math.cos(math.radians(lat0)),
                math.radians(lat - lat0) * EARTH_RADIUS_M)

    def day_of(self, t: float) -> int:
        """The 1-based day holding `t`."""
        return max(1, bisect_right(self.days, t))

    # --- what changes ------------------------------------------------------------------------------------------------
    def changes(self) -> list[TruthEvent]:
        """Every truth change of a non-mobile thing or a space, by time. Presence at T0 is no event."""
        events: list[TruthEvent] = []
        for thing in self.things.values():
            if thing.dynamics != "mobile":
                events += _presence_events(thing)
        for item in (*self.things.values(), *self.spaces.values()):
            events += [TruthEvent(t, item.name, "state_changed", {"from": a, "to": b})
                       for (_, a), (t, b) in zip(item.states, item.states[1:], strict=False) if a != b]
        return sorted(events, key=lambda e: (e.t, e.thing, e.event))


def inside(position: Position, space: Space) -> bool:
    size = space.size
    if "r" in size:
        return math.dist(position[:2], space.centre) <= size["r"]
    if "w" in size and "d" in size:
        return abs(position[0] - space.centre[0]) <= size["w"] / 2 and abs(position[1] - space.centre[1]) <= size["d"] / 2
    return False


def _state(states: tuple[tuple[float, str], ...], t: float) -> str | None:
    i = bisect_right([when for when, _ in states], t) - 1
    return states[i][1] if i >= 0 else None


def _presence_events(thing: Thing) -> list[TruthEvent]:
    events, previous, existed = [], None, False
    for stay in thing.schedule:
        here = stay.position
        if previous is None and stay is thing.schedule[0]:
            pass
        elif previous is None and here is not None:
            events.append(TruthEvent(stay.t_from, thing.name, "reappeared" if existed else "appeared", {"space": stay.space}))
        elif previous is not None and here is None:
            events.append(TruthEvent(stay.t_from, thing.name, "gone", {}))
        elif previous is not None and here is not None and math.dist(previous, here) > 0.01:
            events.append(TruthEvent(stay.t_from, thing.name, "moved", {"from": previous, "to": here, "distance_m": math.dist(previous, here)}))
        existed = existed or here is not None
        previous = here
    return events


def _stays(points: list[tuple[float, str | None, Position | None]]) -> tuple[Stay, ...]:
    points = sorted(points, key=lambda p: p[0])
    return tuple(Stay(t, points[i + 1][0] if i + 1 < len(points) else None, space, position)
                 for i, (t, space, position) in enumerate(points))


def _fixed(name: str, kind: str, space: str | None, position: Position, size: dict, *, dynamics: str = "fixed",
           states: tuple = (), connects: tuple[str, ...] = ()) -> Thing:
    return Thing(name, kind, dynamics, size, _stays([(T0, space, position)]), states, connects)


def _path(start: Position, end: float, steps: Callable[[Position], list[tuple]]) -> tuple[Stay, ...]:
    """Waypoints of a mobile thing from `start` at T0 until `end`: `steps(position)` gives the next targets
    `(x, y, z, speed_mps, dwell_s)`; the thing walks to each in a straight line and waits `dwell_s` there."""
    t, position, points = T0, start, [(T0, None, start)]
    while t < end:
        for x, y, z, speed, dwell in steps(position):
            target = (x, y, z)
            t += math.dist(position, target) / speed
            position = target
            points.append((t, None, position))
            if dwell:
                t += dwell
                points.append((t, None, position))
    return _stays(points)


def _alternating(rng: random.Random, space_choices: list[str], positions: dict, first: float, last: float, hold: tuple[float, float],
                 gap: tuple[float, float]) -> list[tuple[float, str | None, Position | None]]:
    """A movable thing that parks somewhere for a while, leaves for a while, and parks elsewhere, over [first, last]."""
    points, t, previous = [], first, None
    while t < last:
        space = rng.choice([s for s in space_choices if s != previous])
        points.append((t, space, positions[space](rng)))
        t += rng.uniform(*hold) * HOUR
        points.append((t, None, None))
        t += rng.uniform(*gap) * HOUR
        previous = space
    return [point for point in points if point[0] <= last]


# --- the house ---------------------------------------------------------------------------------------------------------
def _house(seed: int) -> World:
    rng = random.Random(f"house:{seed}")
    rooms = {"hall": (6.0, 4.5, 4.0, 9.0), "kitchen": (2.0, 6.75, 4.0, 4.5), "living": (2.0, 2.25, 4.0, 4.5),
             "bedroom": (10.0, 6.75, 4.0, 4.5), "bath": (10.0, 2.25, 4.0, 4.5)}
    spaces = {n: Space(n, "room", (x, y), {"w": w, "d": d}) for n, (x, y, w, d) in rooms.items()}
    spaces["attic"] = Space("attic", "attic", (6.0, 4.5), {})            # never visited: a box is seen through the hatch
    end = hour(3, 23)
    flips = [(T0, "open")] + [(hour(d, h), v) for d in (1, 2, 3) for h, v in ((8, "closed"), (12, "open"), (17, "closed"), (20, "open"))]
    doors = {"kitchen": ((4.0, 6.75), ((T0, "open"),)), "living": ((4.0, 2.25), ((T0, "open"),)),
             "bedroom": ((8.0, 6.75), ((T0, "open"), (hour(3, 0), "closed"))), "bath": ((8.0, 2.25), tuple(flips))}
    things = {f"door-{room}": _fixed(f"door-{room}", "door", None, (x, y, 1.0), {"w": 0.9, "h": 2.0}, states=states,
                                      connects=("hall", room)) for room, ((x, y), states) in doors.items()}
    fixed = [("counter", "counter", "kitchen", (3.2, 7.2, 0.9), {"w": 1.8, "d": 0.6, "h": 0.9}),
             ("fridge", "fridge", "kitchen", (0.6, 8.6, 0.9), {"w": 0.7, "d": 0.7, "h": 1.8}),
             ("sofa", "sofa", "living", (1.0, 1.5, 0.4), {"w": 2.0, "d": 0.9, "h": 0.8}),
             ("table", "table", "living", (2.8, 3.3, 0.4), {"w": 1.4, "d": 0.8, "h": 0.75})]
    things |= {n: _fixed(n, k, sp, pos, size) for n, k, sp, pos, size in fixed}
    counter, table, sink = (3.2, 7.4, 0.95), (2.7, 3.5, 0.8), (0.8, 7.8, 0.9)
    mug = [(T0, "kitchen", counter)]
    for d in (1, 2, 3):
        mug += ([(hour(d, 7), "kitchen", counter)] if d > 1 else []) + [(hour(d, 9), "living", table), (hour(d, 19), "kitchen", sink)]
    movable = {"mug": ("mug", mug, {"r": 0.05}),
               "keys": ("keys", [(T0, "hall", (5.2, 8.0, 0.9)), (hour(2, 12), None, None), (hour(3, 10), "bedroom", (10.6, 8.0, 0.7))],
                        {"w": 0.1, "d": 0.05}),
               "chair-1": ("chair", [(T0, "living", (2.2, 3.9, 0.0)), (hour(2, 13, 30), "kitchen", (1.8, 5.6, 0.0))], {"r": 0.3}),
               "chair-2": ("chair", [(T0, "living", (3.4, 3.9, 0.0))], {"r": 0.3}),
               "chair-3": ("chair", [(T0, "living", (2.8, 2.5, 0.0))], {"r": 0.3}),
               "laptop": ("laptop", [(T0, None, None), (hour(2, 8, 30), "living", (3.0, 3.2, 0.8))], {"w": 0.33, "d": 0.23}),
               "box": ("box", [(T0, "attic", (6.0, 7.6, 2.7))], {"w": 0.5, "d": 0.4, "h": 0.4}),
               "spill": ("spill", [(T0, None, None), (hour(1, 10), "kitchen", (1.5, 6.5, 0.0)), (hour(1, 13), None, None)], {"r": 0.4})}
    for name, (kind, points, size) in movable.items():
        dynamics = "transient" if name == "spill" else "movable"
        things[name] = Thing(name, kind, dynamics, size, _stays(points))
    centres = {n: (x, y) for n, (x, y, _, _) in rooms.items()}
    door_at = {n: v[0] for n, v in doors.items()}

    def cat_steps(position: Position) -> list[tuple]:
        here = next((n for n in rooms if inside(position, spaces[n])), "hall")
        there = rng.choice([n for n in rooms if n != here])
        hops = ([door_at[here]] if here != "hall" else []) + [centres["hall"]] + ([door_at[there]] if there != "hall" else []) + [centres[there]]
        return [(x, y, 0.2, 0.5, rng.uniform(1, 3) * HOUR if (x, y) == centres[there] else 0.0) for x, y in hops]

    things["cat"] = Thing("cat", "cat", "mobile", {"r": 0.25}, _path((6.0, 4.5, 0.2), end, cat_steps))
    stops = []
    for d in (1, 2, 3):
        for k, h in enumerate((7, 9, 12, 15, 18, 21)):
            for j, room in enumerate(("hall", "kitchen", "living", "bedroom", "bath")):
                stops.append(Stop(hour(d, h, 10 * j), (*centres[room], round(rng.uniform(0, 360), 1)), room, 1, 0.0, (d - 1) * 6 + k))
    return World("house", seed, "map", spaces, things, stops, 8.0, "attic", "space", (T0, hour(2, 0), hour(3, 0)), end,
                 ("hall", "bedroom"), contain_mobile=True)


# --- the warehouse -----------------------------------------------------------------------------------------------------
def _warehouse(seed: int) -> World:
    rng = random.Random(f"warehouse:{seed}")
    ax = {k: 18.0 + 8.0 * (k - 1) for k in range(1, 7)}
    aisles = [f"aisle-{k}" for k in ax]
    blockage = ((T0, "clear"), (hour(2, 8), "blocked"), (hour(2, 16), "clear"))
    spaces = {"dock": Space("dock", "dock", (6.0, 20.0), {"w": 12.0, "d": 20.0}, ("main",)),
              "main": Space("main", "cross aisle", (37.0, 18.0), {"w": 50.0, "d": 8.0}, ("dock", *aisles))}
    for k, x in ax.items():
        spaces[f"aisle-{k}"] = Space(f"aisle-{k}", "aisle", (x, 31.0), {"w": 4.0, "d": 18.0}, ("main",), blockage if k == 4 else ())
    spaces["mezzanine"] = Space("mezzanine", "mezzanine", (37.0, 18.0), {})     # never visited: a pallet is seen from main
    end = hour(3, 0)
    things = {f"rack-{k}": _fixed(f"rack-{k}", "rack", f"aisle-{k}", (x + 1.3, 31.0, 1.5), {"w": 0.8, "d": 10.0, "h": 3.0})
              for k, x in ax.items()}
    door = ((T0, "open"), (hour(1, 18), "closed"), (hour(2, 6), "open"), (hour(2, 18), "closed"))
    things["dock-door"] = _fixed("dock-door", "dock door", None, (0.3, 20.0, 1.2), {"w": 3.0, "h": 2.5}, states=door)
    dock_slots = [(x, y, 0.1) for x in (3.0, 6.0, 9.0) for y in (13.0, 16.0, 19.0, 22.0, 25.0, 28.0)]
    aisle_slots = [(k, (ax[k] - 0.8, y, 0.1)) for k in ax for y in (25.0, 28.0, 31.0, 34.0, 37.0)]
    rng.shuffle(dock_slots)
    rng.shuffle(aisle_slots)
    leaving = set(rng.sample(range(11), 3))
    # decision: two of the pallets that stay are re-slotted into another aisle on day 2, between 11:00 and 14:00: a change inside
    # the aisles that the agent sees before and after (test K's per-space part needs one on day 2). Drawn from its own generator
    # so that nothing else in the world moves.
    reslot = random.Random(f"warehouse-reslot:{seed}")
    spare = aisle_slots[11:]
    reslotted = {}
    for i in reslot.sample([i for i in range(11) if i not in leaving], 2):
        k2, slot2 = reslot.choice([s for s in spare if s[0] != aisle_slots[i][0]])
        spare.remove((k2, slot2))
        reslotted[i] = (hour(2, 11) + reslot.uniform(0, 3) * HOUR, f"aisle-{k2}", slot2)
    for i in range(11):
        arrive = T0 + (20 + 45 * i) * 60
        move = arrive + rng.uniform(1.5, 3.5) * HOUR
        k, slot = aisle_slots[i]
        points = [(T0, None, None), (arrive, "dock", dock_slots[i]), (move, f"aisle-{k}", slot)]
        if i in reslotted:
            points.append(reslotted[i])
        if i in leaving:
            points.append((hour(2, 8) + rng.uniform(0, 10) * HOUR, None, None))
        things[f"pallet-{i + 1}"] = Thing(f"pallet-{i + 1}", "pallet", "movable", {"w": 1.2, "d": 1.0, "h": 1.2}, _stays(points))
    things["pallet-12"] = Thing("pallet-12", "pallet", "movable", {"w": 1.2, "d": 1.0, "h": 1.2},
                                _stays([(T0, "mezzanine", (30.0, 18.0, 4.5))]))
    things["spill"] = Thing("spill", "spill", "transient", {"r": 0.5},
                            _stays([(T0, None, None), (hour(1, 10), "aisle-2", (26.0, 28.0, 0.0)), (hour(1, 15), None, None)]))

    def lift_steps(position: Position) -> list[tuple]:
        """A trip: along the cross aisle to a target, down its aisle (or into the dock) and back, waiting in the cross aisle
        between trips, so that a forklift is in view of the main stop often (decision: the plan's 2 forklifts, 1.5 m/s)."""
        x, y = position[:2]
        target = rng.choice([*ax, 0])
        out = [(x, 18.0, 0.0)] if y > 22 else []
        if target:
            out += [(ax[target], 18.0, rng.uniform(120, 600)), (ax[target], 30.0, rng.uniform(60, 240)), (ax[target], 18.0, rng.uniform(300, 900))]
        else:
            out += [(12.0, 18.0, 0.0), (6.0, 20.0, rng.uniform(60, 240)), (12.0, 18.0, rng.uniform(300, 900))]
        return [(hx, hy, 0.0, 1.5, wait) for hx, hy, wait in out]

    for n, start in ((1, (6.0, 20.0, 0.0)), (2, (30.0, 18.0, 0.0))):
        things[f"forklift-{n}"] = Thing(f"forklift-{n}", "forklift", "mobile", {"w": 1.2, "d": 2.5}, _path(start, end, lift_steps))
    poses = {"dock": (6.0, 20.0), "main": (37.0, 18.0), **{f"aisle-{k}": (x, 24.0) for k, x in ax.items()}}
    stops = []
    for d in (1, 2):
        for r in range(8):
            for j, (space, (x, y)) in enumerate(poses.items()):
                stops.append(Stop(hour(d, 6 + 2 * r, j), (x, y, round(rng.uniform(0, 360), 1)), space, 2 if space == "main" else 1, 0.0,
                                  (d - 1) * 8 + r))        # two looks at main: a forklift there is seen twice, 20 s apart
    return World("warehouse", seed, "map", spaces, things, stops, 30.0, "mezzanine", "space", (T0, hour(2, 0)), end,
                 ("dock", "aisle-4"), contain_mobile=True)


# --- the airspace ------------------------------------------------------------------------------------------------------
def _airspace(seed: int) -> World:
    rng = random.Random(f"airspace:{seed}")
    ring = 3000.0
    wp = {f"W{i + 1}": (ring * math.cos(math.radians(60 * i)), ring * math.sin(math.radians(60 * i))) for i in range(6)}
    names = list(wp)
    spaces = {n: Space(n, "waypoint", xy, {"r": 300.0}) for n, xy in wp.items()}
    spaces["range-b"] = Space("range-b", "range", (wp["W6"][0] * 1.5, wp["W6"][1] * 1.5), {})     # never visited: a mast
    fog = ((T0, "closed"), (hour(1, 9), "open"))
    things = {}
    for i, n in enumerate(names):
        a, b = wp[n], wp[names[(i + 1) % 6]]
        things[f"C{i + 1}"] = _fixed(f"C{i + 1}", "corridor", None, ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, 120.0), {"w": 400.0, "d": ring},
                                     states=fog if i == 2 else (), connects=(n, names[(i + 1) % 6]))
    pad = ((T0, "clear"), (hour(1, 7, 20), "occupied"), (hour(1, 8, 50), "clear"), (hour(1, 13), "occupied"), (hour(1, 15, 30), "clear"))
    out = lambda n, f: (wp[n][0] * f, wp[n][1] * f)     # a point on the ray from the origin through a waypoint
    # decision: the pad (224 m from W1, which is 300 m wide) and the balloon (inside W5 before and after its move, on day 2) are
    # inside waypoints, so the agent writes `in` for them: test K's per-space part needs changes on day 2 that are in a space
    things["landing-pad"] = _fixed("landing-pad", "landing pad", "W1", (wp["W1"][0] + 200, wp["W1"][1] + 100, 0.0), {"r": 20.0}, states=pad)
    things["mast-1"] = _fixed("mast-1", "mast", None, (*out("W2", 1.27), 0.0), {"w": 5.0, "d": 5.0, "h": 60.0})
    things["mast-2"] = _fixed("mast-2", "mast", "range-b", (*out("W6", 1.5), 0.0), {"w": 5.0, "d": 5.0, "h": 60.0})
    things["no-fly-zone"] = _fixed("no-fly-zone", "no-fly zone", None, (*out("W4", 1.33), 0.0), {"r": 500.0})
    balloon_at, moved_to = (wp["W5"][0] + 130.0, wp["W5"][1] + 90.0, 80.0), (wp["W5"][0] - 140.0, wp["W5"][1] - 110.0, 80.0)
    things["balloon"] = Thing("balloon", "balloon", "movable", {"r": 3.0}, _stays([(T0, "W5", balloon_at), (hour(1, 14, 20), "W5", moved_to)]))
    c3 = things["C3"].schedule[0].position
    fog_at = ((wp["W3"][0] + c3[0]) / 2, (wp["W3"][1] + c3[1]) / 2, 150.0)
    things["fog"] = Thing("fog", "fog cell", "transient", {"r": 1200.0}, _stays([(T0, None, fog_at), (hour(1, 9), None, None)]))
    end = T0 + 12 * HOUR
    for n, home in (("drone-1", "W1"), ("drone-2", "W3"), ("drone-3", "W5")):
        hx, hy = wp[home]

        def steps(position: Position, hx: float = hx, hy: float = hy) -> list[tuple]:
            angle, radius = rng.uniform(0, 2 * math.pi), 800.0 * math.sqrt(rng.random())
            return [(hx + radius * math.cos(angle), hy + radius * math.sin(angle), rng.uniform(60, 100), rng.uniform(10, 15), 0.0)]

        things[n] = Thing(n, "drone", "mobile", {"w": 0.6, "d": 0.6}, _path((hx + 100.0, hy, 80.0), end + HOUR, steps))
    stops = []
    for loop in range(12):
        for j, n in enumerate(names):
            x, y = wp[n]
            nx, ny = wp[names[(j + 1) % 6]]
            heading = round(math.degrees(math.atan2(ny - y, nx - x)), 1)
            stops.append(Stop(T0 + loop * HOUR + j * 8 * 60, (x, y, heading), n, 2, 100.0, loop))
    return World("airspace", seed, "wgs84", spaces, things, stops, 2000.0, "range-b", "range", (T0, T0 + 6 * HOUR), end,
                 ("W2", "W4"), origin=(47.0, 8.0))


# --- the roads ---------------------------------------------------------------------------------------------------------
def _roads(seed: int) -> World:
    rng = random.Random(f"roads:{seed}")
    j = {"J1": (0.0, 0.0), "J2": (400.0, 0.0), "J3": (800.0, 0.0), "J4": (800.0, 400.0), "J5": (400.0, 400.0), "J6": (0.0, 400.0)}
    segs = {"S1": ("J1", "J2"), "S2": ("J2", "J3"), "S3": ("J3", "J4"), "S4": ("J4", "J5"), "S5": ("J5", "J6"), "S6": ("J6", "J1"), "S7": ("J3", "J5")}
    closed_from, closed_to = hour(1, 8), hour(2, 18)
    works = ((T0, "open"), (closed_from, "closed"), (closed_to, "open"))
    spaces = {n: Space(n, "junction", xy, {"r": 20.0}) for n, xy in j.items()}
    centre = {}
    for n, (a, b) in segs.items():
        mid = ((j[a][0] + j[b][0]) / 2, (j[a][1] + j[b][1]) / 2)
        centre[n] = mid
        size = {"r": 60.0} if n == "S7" else ({"w": 400.0, "d": 12.0} if j[a][1] == j[b][1] else {"w": 12.0, "d": 400.0})
        spaces[n] = Space(n, "road segment", mid, size, (a, b), works if n == "S3" else ())
    spaces["depot"] = Space("depot", "depot", (380.0, 520.0), {})                # never visited: a truck is seen from J5
    end = hour(3, 0)
    light = tuple((T0 + 600.0 * i, "red" if i % 2 == 0 else "green") for i in range(int((end - T0) / 600) + 1))
    things = {"traffic-light": _fixed("traffic-light", "traffic light", None, (410.0, 12.0, 4.0), {"h": 4.0}, states=light),
              "roadworks": Thing("roadworks", "roadworks", "transient", {"w": 10.0, "d": 40.0},
                                 _stays([(T0, None, None), (closed_from, "S3", (800.0, 60.0, 0.0)), (closed_to, None, None)])),
              "debris": Thing("debris", "debris", "transient", {"r": 0.5},
                              _stays([(T0, None, None), (hour(1, 7), "S1", (210.0, 2.0, 0.0)), (hour(1, 14), None, None)])),
              "truck": _fixed("truck", "truck", "depot", (380.0, 500.0, 0.0), {"w": 2.5, "d": 8.0}, dynamics="movable")}
    parkable = ["S1", "S2", "S3", "S4", "S7"]

    def spot(seg: str) -> Callable[[random.Random], Position]:
        (ax, ay), (bx, by) = j[segs[seg][0]], j[segs[seg][1]]
        norm = math.dist((ax, ay), (bx, by))
        ux, uy = (bx - ax) / norm, (by - ay) / norm
        reach = 40.0 if seg == "S7" else 60.0
        return lambda r: (centre[seg][0] + r.uniform(-reach, reach) * ux - r.uniform(-3, 3) * uy,
                          centre[seg][1] + r.uniform(-reach, reach) * uy + r.uniform(-3, 3) * ux, 0.0)

    spots = {s: spot(s) for s in parkable}
    for n in range(1, 9):
        points = [(T0, None, None), *_alternating(rng, parkable, spots, T0 + rng.uniform(0, 4) * HOUR, hour(2, 20), (3, 14), (0.5, 2))]
        things[f"car-{n}"] = Thing(f"car-{n}", "car", "movable", {"w": 1.8, "d": 4.5}, _stays(points))
    loop = [j[n] for n in j]
    for n in range(1, 5):
        direction, index = rng.choice([1, -1]), rng.randrange(6)
        cursor = [index]

        def steps(position: Position, direction: int = direction, cursor: list = cursor) -> list[tuple]:
            cursor[0] = (cursor[0] + direction) % 6
            return [(*loop[cursor[0]], 0.0, 10.0, 0.0)]

        things[f"mover-{n}"] = Thing(f"mover-{n}", "car", "mobile", {"w": 1.8, "d": 4.5}, _path((*loop[index], 0.0), end, steps))
    stops = []
    for d in (1, 2):
        for r in range(8):
            t0 = hour(d, 6 + 2 * r)
            shut = closed_from <= t0 + 80 < closed_to              # the driver sees S3's roadworks when reaching J3
            route = ["J1", "S1", "J2", "S2", "J3"] + (["S7", "J5", "S4", "J4"] if shut else ["S3", "J4"])
            xy = [j[n] if n in j else centre[n] for n in route]
            t = t0
            for i, name in enumerate(route):
                if i:
                    t += math.dist(xy[i - 1], xy[i]) / 10.0
                a, b = (xy[i], xy[i + 1]) if i + 1 < len(xy) else (xy[i - 1], xy[i])
                heading = round(math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])), 1)
                stops.append(Stop(float(round(t)), (*xy[i], heading), name, 1, 0.0, (d - 1) * 8 + r))
    return World("roads", seed, "map", spaces, things, stops, 120.0, "depot", "range", (T0, hour(2, 0)), end, ("J1", "J4"))


_BUILDERS = {"house": _house, "warehouse": _warehouse, "airspace": _airspace, "roads": _roads}


def build(world: str, seed: int) -> World:
    """The world `world` for `seed`: the same arguments always give an equal world."""
    if world not in _BUILDERS:
        raise ValueError(f"unknown world {world!r}; one of {WORLDS}")
    return _BUILDERS[world](seed)
