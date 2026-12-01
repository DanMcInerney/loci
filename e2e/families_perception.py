"""One shared perception per world and seed (AFTER-THE-KILL-RULE §10.3).

`perceive(world)` stands at every stop of a world and records what the e2e scripted agent perceives there: the same stops, the
same misses (10%), the same measurement noise (`world_agent.Agent.measure`, seeded per world and seed) and the same four forced
identity slips (a thing written as "new" a second time). It talks to nothing: both families agents (`families_tape`,
`families_loci`) are given exactly these perceptions, look by look (a `Feed`), and nothing else about the world.

What the agent judges is part of the perception, in its own names: an `ident` per thing (its truth name; a forced duplicate gets
`<name>#2` and the agent declares the pair `same` at its next look, as the e2e agent does after a loci hint), the kind, whether
it took the thing for a place (a room, an aisle) or an object, its `dynamics`, `state` and `in`. The truth stays on the other side,
in `Log.truth`: agents are handed `Log.feed()`, whose perceptions have no truth field (`Perception.dump()` is the sensor file), and
the grader reads `Log.truth`.

A look is a file, `k<n>.json`: the dump, the robot's "sensor frame" in this synthetic world. loci keeps it as a look's file and
the tape agent's viewer gives it back by label."""
from __future__ import annotations

import json
import math
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Any

import world_agent as wa
from worlds import Stop, World

DUP_SUFFIX = "#2"


@dataclass(frozen=True)
class Sight:
    """One thing in one look as the agent perceived it."""
    ident: str
    kind: str
    space: bool                              # the agent took it for a place (room, aisle, waypoint, junction, segment)
    new: bool                                # written as a new thing in this look
    dynamics: str | None                     # fixed | movable | mobile | transient: what the agent took the thing for
    at: dict                                 # the relative position it wrote: ahead_m, left_m, up_m?, sigma_m
    xyz: tuple[float, float, float]          # its own estimate in the world frame (metres): pose plus offset, arithmetic on its numbers
    sigma: float                             # the total doubt it states for xyz (range, bearing, pose and heading together)
    state: str | None
    inside: str | None                       # the space it wrote as `in`
    size: dict | None
    connects: tuple[str, ...]

    def public(self) -> dict:
        out: dict[str, Any] = {"ident": self.ident, "kind": self.kind, "at": self.at}
        for key, value in (("space", self.space or None), ("new", self.new or None), ("dynamics", self.dynamics),
                           ("state", self.state), ("in", self.inside), ("size_m", self.size), ("connects", list(self.connects) or None)):
            if value is not None:
                out[key] = value
        return out


@dataclass(frozen=True)
class Perception:
    """One look: what the agent perceived and wrote."""
    n: int
    label: str                               # k<n>
    t: float
    time: str                                # ISO, UTC
    round: int                               # the pass it belongs to (the agent's own bookkeeping)
    region: str                              # the space it stood in
    pose: dict                               # the pose it reports, with its doubts
    seen: tuple[Sight, ...]
    not_seen: tuple[dict, ...]
    same: tuple[tuple[str, str], ...]        # identity pairs it declares in this look
    observation: dict                        # the same look as a loci `remember` (without files)

    @property
    def file(self) -> str:
        return f"{self.label}.json"

    def dump(self) -> dict:
        """The sensor file: everything the agent perceived in this look and nothing of the world's truth."""
        out = {"label": self.label, "time": self.time, "round": self.round, "region": self.region, "pose": self.pose,
               "seen": [s.public() for s in self.seen], "not_seen": list(self.not_seen)}
        if self.same:
            out["same"] = [list(pair) for pair in self.same]
        return out


@dataclass(frozen=True)
class Truth:
    """What the world held for one sight: kept for the grader, never given to an agent."""
    name: str
    position: tuple[float, float, float] | None
    stay: int


@dataclass(frozen=True)
class Feed:
    """All an agent is given of the world: the looks in order, and the mission's own frame (its origin and its days: a world with no
    spaces, things or stops). The truth is not in it."""
    perceptions: tuple[Perception, ...]
    frame: World

    def write_dumps(self, folder: Path) -> None:
        """The sensor files `k<n>.json` of every look, in `folder`."""
        folder.mkdir(parents=True, exist_ok=True)
        for p in self.perceptions:
            (folder / p.file).write_text(json.dumps(p.dump(), separators=(",", ":")), encoding="utf-8")


@dataclass
class Log:
    """The perceptions of one world and seed, with the truth beside them."""
    world: World
    perceptions: list[Perception]
    stops: list[Stop]                                           # the stop of each look
    truth: dict[tuple[int, str], Truth]                         # (look, ident) -> truth
    name_of: dict[str, str]                                     # ident -> the truth name (a duplicate's ident names its original)
    duplicates: list[dict]                                      # {"ident", "original", "look", "declared"}
    _at: dict = field(default_factory=dict, repr=False)
    _sightings: dict = field(default_factory=dict, repr=False)

    @property
    def t_end(self) -> float:
        return self.perceptions[-1].t

    def feed(self) -> Feed:
        """What the agents get: the perceptions and the mission's frame."""
        frame = replace(self.world, spaces={}, things={}, stops=[], never_visited="", route=("", ""))
        return Feed(tuple(self.perceptions), frame)

    def at(self, t: float) -> dict:
        """`World.at`, remembered."""
        if t not in self._at:
            self._at[t] = self.world.at(t)
        return self._at[t]

    def sightings(self, name: str) -> list[tuple[Perception, Sight, Truth]]:
        """Every sight of the truth thing `name` (a duplicate's included), in look order."""
        if not self._sightings:
            for p in self.perceptions:
                for s in p.seen:
                    self._sightings.setdefault(self.name_of.get(s.ident, s.ident), []).append((p, s, self.truth[(p.n, s.ident)]))
        return self._sightings.get(name, [])


def sight_xyz(world: World, pose: dict, at: dict) -> tuple[float, float, float]:
    """A thing's place in the world frame from the pose the agent reports and the offset it measured (plain trigonometry on the
    numbers it holds; a geo pose is turned into metres from the mission's origin)."""
    if "lat" in pose:
        x, y = world.from_wgs84(pose["lat"], pose["lon"])
        yaw, z0 = math.radians(90.0 - pose["compass_deg"]), pose.get("alt", 0.0)
    else:
        x, y, yaw, z0 = pose["x"], pose["y"], math.radians(pose["yaw_deg"]), pose.get("z", 0.0)
    ahead, left = at["ahead_m"], at["left_m"]
    return (x + ahead * math.cos(yaw) - left * math.sin(yaw), y + ahead * math.sin(yaw) + left * math.cos(yaw), z0 + at.get("up_m", 0.0))


def total_sigma(pose: dict, at: dict) -> float:
    """The doubt the agent states for a thing's place in the world frame: its range and bearing doubt, its pose doubt and its
    heading doubt over the range, together."""
    reach = math.hypot(at["ahead_m"], at["left_m"])
    return math.sqrt(at["sigma_m"] ** 2 + pose.get("sigma_m", 0.0) ** 2 + (reach * math.sin(math.radians(pose.get("yaw_sigma_deg", 0.0)))) ** 2)


class Perceiver(wa.Agent):
    """The e2e world agent with no loci behind it: it records what `Agent.build` makes, look by look, and judges identity itself."""

    def __init__(self, world: World):
        super().__init__(world)
        self.kinds: dict[str, str] = {}
        self.dynamics: dict[str, str] = {}
        self.out: list[Perception] = []
        self.stops: list[Stop] = []
        self.truth: dict[tuple[int, str], Truth] = {}
        self.name_of: dict[str, str] = {}
        self.duplicates: list[dict] = []

    def perceive(self, stop: Stop, k: int) -> Perception:
        world, t, n = self.world, stop.t + 20.0 * k, self.look_no
        if n in self.dup_at:
            self.owed += 1
        snap = world.at(t)
        observation, notes = self.build(stop, k, t, snap)
        declared = tuple((a, b) for a, b in observation.get("same", ()))
        self.pending.clear()
        seen, items = [], []
        for item, note in zip(observation["seen"], notes, strict=True):
            name = note["name"]
            ident = name + DUP_SUFFIX if note["dup"] else name
            is_space = name in world.spaces
            source = world.spaces[name] if is_space else world.things[name]
            new = item["id"] == "new" or (is_space and note["first"])
            if new:
                self.kinds.setdefault(ident, source.kind)
                self.dynamics.setdefault(ident, item.get("dynamics", "fixed"))
            if item["id"] == "new":
                item["id"], item["name"] = "new", ident
            sight = Sight(ident, self.kinds[ident], is_space, new, self.dynamics[ident], dict(item["at"]),
                          sight_xyz(world, observation["pose"], item["at"]), total_sigma(observation["pose"], item["at"]),
                          item.get("state"), item.get("in"),
                          dict(item["size_m"]) if "size_m" in item else None, tuple(item.get("connects", ())))
            seen.append(sight)
            items.append(item)
            self.truth[(n, ident)] = Truth(name, note["position"], world.stay_index(name, t) if name in world.things else 0)
            self.name_of[ident] = name
            if note["dup"]:
                self.duplicated.add(name)
                self.pending.append(("same", (name, ident)))
                self.duplicates.append({"ident": ident, "original": name, "look": n, "declared": n + 1})
            elif name not in self.written:
                self.run.handles[name] = name
            self.written.add(name)
            if not note["dup"]:
                self.stay_count[(name, self.truth[(n, ident)].stay)] += 1
                self.last_seen[name] = (n, t)
        look = Perception(n, f"k{n}", t, wa.iso(t), stop.round, stop.space, observation["pose"], tuple(seen),
                          tuple(observation.get("not_seen", ())), declared, observation)
        self.out.append(look)
        self.stops.append(stop)
        self.look_no += 1
        return look


def perceive(world: World) -> Log:
    """Every look of `world`, in order."""
    agent = Perceiver(world)
    for stop in world.stops:
        for k in range(stop.looks):
            agent.perceive(stop, k)
    return Log(world, agent.out, agent.stops, agent.truth, agent.name_of, agent.duplicates)
