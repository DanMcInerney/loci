"""The scripted noisy agent that plays a world through a real `loci serve` (BUILD-PLAN §7.3).

`play(world, place)` stands at each stop of the world, takes what is in view from `World.at` (never looking ahead), misses
10% of it, measures the rest with the stated noise, and writes one `remember` per look. It asks loci questions at fixed
moments and keeps every reply, the truth it compared against and its own observation log in a `Run`, which
`test_worlds.py` judges. It judges identity itself: it forces 4 duplicates, and answers loci's `possible_same` hints with
`same` or `different` from its own truth names. Standard library only. The questions it asks are in `world_questions`,
what a run keeps in `world_run`, the schema checker in `world_schema`, and the stand-in server in `world_stub`.

The noise is stated honestly (§7.3): range sigma 0.05 r + 0.1 m, bearing 2 degrees, heading 1 degree, a pose sigma by world;
the agent writes `sigma_m` (the larger of the radial and lateral sigma, since loci reads one isotropic number) and
`yaw_sigma_deg` with the values it drew from, in the `pose` of each look (the body's x, y and `yaw_deg`; the airspace world's a geo pose
with `compass_deg`)."""
from __future__ import annotations

import math
import random
import time
from collections import defaultdict
from contextlib import AbstractAsyncContextManager
from pathlib import Path
from typing import Any

from loci_stdio import connect, run, serve_argv
from world_questions import Questions

# the tests reach the agent's parts through this module
from world_run import (  # noqa: F401
    BEARING_DEG,
    CHECKPOINTS,
    FORCED_DUPLICATES,
    HEADING_DEG,
    MISS,
    POSE_SIGMA_M,
    RANGE_ABS,
    RANGE_REL,
    STALE,
    TRACK_GAP_S,
    AgentError,
    EndOfDay,
    Look,
    Query,
    Run,
    Seen,
    Sighting,
    claim_count,
    evidence_count,
    iso,
)
from world_schema import (
    check,  # noqa: F401
    check_remember,
)
from world_stub import SessionFactory, StubSession, stub_factory  # noqa: F401
from worlds import Position, World, inside


# --- the agent ---------------------------------------------------------------------------------------------------------
class Agent(Questions):
    def __init__(self, world: World):
        self.world = world
        self.noise = random.Random(f"noise:{world.name}:{world.seed}")      # one draw sequence, independent of the replies
        self.pick = random.Random(f"pick:{world.name}:{world.seed}")
        self.run = Run(world)
        self.sigma_pose = POSE_SIGMA_M[world.name]
        self.written: set[str] = set()                                       # truth names already written as seen
        self.stay_count: dict[tuple[str, int], int] = defaultdict(int)
        self.mobile_count: dict[str, int] = defaultdict(int)
        self.last_seen: dict[str, tuple[int, float]] = {}                    # name -> (look, t) of its latest sighting
        self.pending: list[tuple[str, tuple[str, str]]] = []                 # ("same" | "different", pair) for the next look
        self.settled: set[frozenset] = set()
        self.duplicated: set[str] = set()
        self.keys = {name.casefold(): name for name in world.spaces}
        self.owed = 0
        looks = sum(stop.looks for stop in world.stops)
        self.dup_at = set(self.pick.sample(range(looks // 4, looks - 12), FORCED_DUPLICATES))
        self.look_no = 0

    # -- helpers ----------------------------------------------------------------------------------------------------
    def ref(self, name: str) -> str:
        """A handle when loci gave one; else the name (spaces: loci makes a thing of an unknown name)."""
        return self.run.handles.get(name, name)

    def _gauss(self, sigma: float) -> float:
        return self.noise.gauss(0.0, sigma)

    def _use_space(self, name: str) -> None:
        if name not in self.run.spaces_used:
            self.run.spaces_used.append(name)

    # -- what is in view ----------------------------------------------------------------------------------------------
    def visible(self, stop: Any, snap: dict) -> list[str]:
        """Names in view at the stop, before misses: the nodes next to the stop's space, and the things inside it (or, in a
        range world, anywhere) within `fov_m`. The stop's own space is handled by the caller."""
        world, here = self.world, self.world.spaces[stop.space]
        adjacent, out = world.adjacent(stop.space), []
        for name, (position, _, _) in snap.items():
            if position is None or name == stop.space:
                continue
            in_view = name in world.things and math.dist(position[:2], stop.pose[:2]) <= world.fov_m and (
                world.visibility == "range" or inside(position, here))
            if name in adjacent or in_view:
                out.append(name)
        return out

    def measure(self, position: Position, stop: Any) -> dict:
        """The relative position the agent writes for a thing at `position`, from noisy range and bearing, with the doubt
        it states, and the total doubt loci will carry (sigma, pose and heading together)."""
        tx, ty, heading = stop.pose
        dx, dy = position[0] - tx, position[1] - ty
        r, bearing = math.hypot(dx, dy), math.atan2(dy, dx) - math.radians(heading)
        rm = max(0.0, r + self._gauss(RANGE_REL * r + RANGE_ABS))
        bm = bearing + self._gauss(math.radians(BEARING_DEG))
        radial = RANGE_REL * rm + RANGE_ABS
        lateral = rm * math.radians(BEARING_DEG)
        sigma = max(0.01, radial, lateral)       # one number covers both axes (isotropic): the larger, so 2.4477 sigma holds 95% of the real error
        at = {"ahead_m": round(rm * math.cos(bm), 3), "left_m": round(rm * math.sin(bm), 3), "sigma_m": round(sigma, 4)}
        dz = position[2] - stop.z
        if abs(dz) > 0.05:
            at["up_m"] = round(dz + self._gauss(RANGE_REL * abs(dz) + RANGE_ABS), 3)
        total = math.sqrt(sigma**2 + self.sigma_pose**2 + (rm * math.sin(math.radians(HEADING_DEG))) ** 2)
        return {"at": at, "total": total}

    # -- one look -----------------------------------------------------------------------------------------------------
    def build(self, stop: Any, k: int, t: float, snap: dict) -> tuple[dict, list[dict]]:
        """The observation for look `k` of `stop`, and its per-item notes (name, first, dup, sighting inputs)."""
        world, tx, ty, heading = self.world, *stop.pose
        sp = self.sigma_pose
        rx, ry, rh = tx + self._gauss(sp), ty + self._gauss(sp), heading + self._gauss(HEADING_DEG)
        if world.frame == "wgs84":
            lat, lon = world.to_wgs84(rx, ry)
            pose = {"lat": round(lat, 8), "lon": round(lon, 8), "alt": stop.z, "compass_deg": round((90.0 - rh) % 360.0, 3),
                    "sigma_m": sp, "yaw_sigma_deg": HEADING_DEG}
        else:
            pose = {"x": round(rx, 3), "y": round(ry, 3), "yaw_deg": round(rh, 3), "frame": "map", "sigma_m": sp,
                    "yaw_sigma_deg": HEADING_DEG}
        own = world.spaces[stop.space]
        order = ([stop.space] if stop.space not in self.written or own.states else []) + self.visible(stop, snap)
        notes, items = [], []
        for name in order:
            position, declared_in, state = snap[name]
            if name != stop.space and self.noise.random() < MISS:
                continue
            is_space = name in world.spaces
            source = world.spaces[name] if is_space else world.things[name]
            dup = False
            if self.owed and not is_space and self.eligible(name, stop, t):
                dup, self.owed = True, self.owed - 1
            first = name not in self.written or dup
            measured = self.measure(position, stop)
            item: dict[str, Any] = {"id": ("new" if first and not is_space else self.ref(name))}
            if first:
                item.update(kind=source.kind, dynamics="fixed" if is_space else source.dynamics)
                if source.size:
                    item["size_m"] = dict(source.size)
                if source.connects:
                    item["connects"] = [self.ref(n) for n in source.connects]
            item["at"] = measured["at"]
            if state is not None:
                item["state"] = state
            if declared_in is not None and not is_space:
                item["in"] = self.ref(declared_in)
                self._use_space(declared_in)
            items.append(item)
            notes.append({"name": name, "first": first, "dup": dup, "position": position, "total": measured["total"],
                          "state": state, "in": declared_in})
        observation: dict[str, Any] = {"time": iso(t), "pose": pose, "region": self.ref(stop.space), "seen": items}
        self._use_space(stop.space)
        if world.visibility == "space" or world.name == "roads":
            observation["not_seen"] = [{"in": self.ref(stop.space)}]
        else:
            observation["not_seen"] = [{"near": {"lat": pose["lat"], "lon": pose["lon"]}, "radius_m": world.fov_m}]
        observation["note"] = f"round {stop.round} stop {stop.space} look {k}"
        if self.pending:
            for key in ("same", "different"):
                pairs = [list(pair) for kind, pair in self.pending if kind == key][:20]
                if pairs:
                    observation[key] = pairs
        return observation, notes

    def eligible(self, name: str, stop: Any, t: float) -> bool:
        """A thing the agent may write twice, as a forced duplicate: one it keeps a handle for, not a node, not mobile, seen
        twice in its current stay and not long ago."""
        thing = self.world.things[name]
        if thing.dynamics == "mobile" or thing.connects or name not in self.run.handles or name in self.duplicated:
            return False
        stay = self.world.stay_index(name, t)
        recent = self.last_seen.get(name)
        return self.stay_count[(name, stay)] >= 2 and recent is not None and self.look_no - recent[0] <= 12 and (
            self.world.stay_index(name, recent[1]) == stay)

    async def look(self, session: Any, stop: Any, k: int) -> Look:
        world, t = self.world, stop.t + 20.0 * k
        if self.look_no in self.dup_at:
            self.owed += 1
        snap = world.at(t)
        observation, notes = self.build(stop, k, t, snap)
        errors = check_remember(observation)
        if errors:
            raise AgentError(f"invalid observation at look {self.look_no}: {errors[:5]}")
        self.pending.clear()
        result = await self._call(session, "remember", {**observation, "detail": True})
        data = result.data or {}
        handles = data.get("handles", [])
        if len(handles) != len(notes):
            raise AgentError(f"remember returned {len(handles)} handles for {len(notes)} seen items")
        look = Look(self.look_no, t, world.day_of(t), stop.round, stop.space, observation, data.get("observation", ""),
                    data.get("recorded_at", ""), hints=list(data.get("hints", [])), pose=stop.pose[:2])
        self.run.looks.append(look)
        for created in data.get("created", []):
            space = self.keys.get(str(created.get("name", "")).strip().casefold())
            if space is not None:
                self.run.handles.setdefault(space, created["handle"])
                self.run.names[created["handle"]] = space
        for note, handle in zip(notes, handles, strict=True):
            name = note["name"]
            look.seen.append(Seen(name, handle, note["dup"]))
            self.run.names[handle] = name
            if note["dup"]:
                self.duplicated.add(name)
                self.run.dups.append({"name": name, "original": self.run.handles[name], "duplicate": handle, "look": look.index,
                                      "hinted": False})
            elif name not in self.written:
                self.run.handles[name] = handle
            self.written.add(name)
            stay = world.stay_index(name, t) if name in world.things else 0
            sighting = Sighting(name, handle, t, look.index, note["position"], note["total"], stay, note["in"], note["state"], note["dup"])
            self.run.sightings[name].append(sighting)
            if note["state"] is not None:
                self.run.states[name].append((t, note["state"], look.index))
            if not note["dup"]:
                self.stay_count[(name, stay)] += 1
                self.last_seen[name] = (look.index, t)
        for kind in ("same", "different"):
            self.run.declared += [{"kind": kind, "pair": tuple(pair), "look": look.index} for pair in observation.get(kind, ())]
        self.read_hints(look)
        await self.checkpoint(session, look, t)
        self.look_no += 1
        return look

    def read_hints(self, look: Look) -> None:
        """Answer loci's `possible_same` hints in the next look: `same` when both handles are one truth name, else `different`."""
        for hint in look.hints:
            if hint.get("hint") != "possible_same":
                continue
            a, b = hint.get("a"), hint.get("b")
            pair = frozenset((a, b))
            for dup in self.run.dups:
                if {dup["original"], dup["duplicate"]} == pair and dup["look"] == look.index:
                    dup["hinted"] = True
            if pair in self.settled or a not in self.run.names or b not in self.run.names:
                continue
            self.settled.add(pair)
            self.pending.append(("same" if self.run.names[a] == self.run.names[b] else "different", (a, b)))




async def _drive(world: World, factory: SessionFactory, restart_at_day: int | None) -> Run:
    agent = Agent(world)
    started = time.perf_counter()
    stops = world.stops
    last_of_day = max((i for i, s in enumerate(stops) if world.day_of(s.t) == restart_at_day), default=len(stops) - 1)
    cut = min(len(stops), last_of_day + 1) if restart_at_day else len(stops)
    watch: list[str] = []
    async with factory() as session:
        await _stops(agent, session, 0, cut)
        if cut == len(stops):
            await agent.finish(session)
        else:
            known = sorted(n for n in agent.run.handles if n in world.things and not any(d["name"] == n for d in agent.run.dups))
            watch = agent.pick.sample(known, min(5, len(known)))
            await agent.probe(session, "before", agent.run.looks[-1].t, watch)
    if cut < len(stops):
        async with factory() as session:                     # the server restarts on the same place
            await agent.probe(session, "after", agent.run.looks[-1].t, watch)
            await _stops(agent, session, cut, len(stops))
            await agent.finish(session)
    agent.run.seconds = time.perf_counter() - started
    agent.run.remember_count = sum(1 for tool, _ in agent.run.calls if tool == "remember")
    return agent.run


async def _stops(agent: Agent, session: Any, first: int, last: int) -> None:
    world, stops = agent.world, agent.world.stops
    for i in range(first, last):
        stop = stops[i]
        for k in range(stop.looks):
            await agent.look(session, stop, k)
        after = stops[i + 1] if i + 1 < len(stops) else None
        t = agent.run.looks[-1].t
        if after is None or after.round != stop.round:
            await agent.end_of_round(session, stop.round, t)
        if after is None or world.day_of(after.t) != world.day_of(stop.t):
            await agent.end_of_day(session, world.day_of(stop.t), t)


def play(world: World, place: Path, *, restart_at_day: int | None = 1, factory: SessionFactory | None = None) -> Run:
    """Drive `world` through a real `loci serve` on `place` (a fresh folder), restarting the server at the end of day
    `restart_at_day`. Returns everything the tests judge. `factory` swaps the server for a stand-in (the truth tests)."""
    if factory is None:
        def factory() -> AbstractAsyncContextManager:
            return connect(serve_argv(place))
    result = run(_drive(world, factory, restart_at_day))
    result.claim_count, runs = claim_count(place)
    if runs and runs != result.remember_count:
        raise AgentError(f"{result.remember_count} remember calls but {runs} remember runs in the ledger")
    return result
