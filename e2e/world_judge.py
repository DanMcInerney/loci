"""How the tests read a scripted run (BUILD-PLAN §7.4): loci's answers as plain values, and the expected values that come from
applying the §2 rule text to the agent's own observation log. Nothing here re-implements fusion or reads loci's code."""
from __future__ import annotations

import math
import statistics
from collections import defaultdict
from datetime import datetime
from itertools import pairwise

import world_agent as wa
from worlds import World

MOVE_K, P_GONE, P_SEEN, P_MISS, K_GONE = 3.0, 0.2, 0.95, 0.2, 3            # the §2.0 constants the tests name
TAU_S = {"fixed": math.inf, "movable": 86_400.0, "mobile": 600.0, "transient": 3_600.0}      # §2.0: the prior persistence time


# --- reading loci's answers ----------------------------------------------------------------------------------------------
def parse_time(text: str) -> float:
    return datetime.fromisoformat(text).timestamp()


def detail(answer) -> dict:
    """THING_DETAIL of a recall(id) (a `Query` or its `Result`): `data["items"][0]` or `data` (lane 0's decision)."""
    data = getattr(answer, "result", answer).data or {}
    items = data.get("items")
    return items[0] if items else data


def items_of(query: wa.Query) -> list[dict]:
    return (query.result.data or {}).get("items", [])


def data_of(query: wa.Query) -> dict:
    return query.result.data or {}


def item_id(item: dict) -> str | None:
    return next((item[key] for key in ("id", "space", "handle", "thing") if isinstance(item.get(key), str)), None)


def name_of(run: wa.Run, item: dict) -> str | None:
    handle = item_id(item)
    return run.names.get(handle) if handle else None


def metres(run: wa.Run, position: dict | None) -> tuple[float, float] | None:
    """A reply's POS as local metres of the world (lat/lon through the world's own projection)."""
    if not position:
        return None
    if "lat" in position:
        return run.world.from_wgs84(position["lat"], position["lon"])
    return (position["x"], position["y"])


def truth_xy(world: World, name: str, stay: int) -> tuple[float, float]:
    if name in world.spaces:
        return world.spaces[name].centre
    return world.things[name].schedule[stay].position[:2]


def primary(run: wa.Run, name: str) -> list[wa.Sighting]:
    return [s for s in run.sightings[name] if not s.dup]


def merged_duplicates(run: wa.Run) -> set[str]:
    """Handles of forced duplicates the agent later declared `same` as their originals."""
    same = {frozenset(d["pair"]) for d in run.declared if d["kind"] == "same"}
    return {d["duplicate"] for d in run.dups if frozenset((d["original"], d["duplicate"])) in same}


def sigma_of(thing: dict) -> float | None:
    position = thing.get("position") or {}
    return position.get("sigma_m")


def states_of(run: wa.Run, name: str) -> list[tuple[float, str, int]]:
    """The agent's state reports of `name` (t, value, look); a forced duplicate's count once it was declared `same`."""
    merged, out = merged_duplicates(run), []
    for t, value, index in run.states.get(name, []):
        seen = next(s for s in run.looks[index].seen if s.name == name)
        if not seen.dup or seen.handle in merged:
            out.append((t, value, index))
    return out


def fidelity(run: wa.Run) -> dict:
    """Checkpoints of fixed and movable things after their 1st, 4th and 8th sighting in a stay: errors, sigmas and coverage."""
    world = run.world
    groups: dict[tuple[str, int], dict[int, tuple[float, float]]] = defaultdict(dict)
    pairs = []
    for c in run.checkpoints:
        thing = world.things.get(c["name"])
        if thing is not None and thing.dynamics in ("mobile", "transient"):
            continue
        position = detail(c["result"]).get("position")
        here = metres(run, position)
        if here is None or c["n"] not in wa.CHECKPOINTS:
            continue
        error = math.dist(here, truth_xy(world, c["name"], c["stay"]))
        groups[(c["name"], c["stay"])][c["n"]] = (error, position["sigma_m"])
        pairs.append(error <= position["within_m"])
    complete = [g for g in groups.values() if {1, 4, 8} <= set(g)]
    return {"groups": len(complete),
            "error_ratio": statistics.median(g[8][0] for g in complete) / statistics.median(g[1][0] for g in complete) if complete else None,
            "sigma_ratio": statistics.median(g[8][1] for g in complete) / statistics.median(g[1][1] for g in complete) if complete else None,
            "inside": sum(pairs) / len(pairs) if pairs else None, "pairs": len(pairs)}


def stated_move(a: wa.Sighting, b: wa.Sighting) -> bool:
    """A truth move between two sightings that the 3-sigma filter of §2.2 should flag: a different stay, at least 1 m and at
    least MOVE_K combined stated sigmas apart."""
    distance = math.dist(a.truth[:2], b.truth[:2])
    return a.stay != b.stay and distance >= 1.0 and distance >= MOVE_K * math.hypot(a.sigma_m, b.sigma_m)


def lone_excursions(sightings: list[wa.Sighting]) -> set[int]:
    """Indexes of sightings that §2.2's one look back withdraws: a move seen once (the new place has one estimate) whose next
    estimate is back within MOVE_K combined sigmas of the previous place. loci reads such an estimate as a `position_outlier`,
    so neither the move out nor the move back is flagged ("a real move and return seen only once in between is lost")."""
    lone = set()
    for i in range(1, len(sightings) - 1):
        a, b, c = sightings[i - 1], sightings[i], sightings[i + 1]
        back = math.dist(c.truth[:2], a.truth[:2]) < MOVE_K * math.hypot(a.sigma_m, c.sigma_m)
        if b.stay != a.stay and c.stay != b.stay and back:
            lone.add(i)
    return lone


def flaggable(sightings: list[wa.Sighting]) -> list[bool]:
    """For each consecutive pair of sightings: a truth move that §2.2 says loci flags (past the 3-sigma filter, and not withdrawn)."""
    lone = lone_excursions(sightings)
    return [stated_move(a, b) and i + 1 not in lone and i not in lone for i, (a, b) in enumerate(pairwise(sightings))]


def events_of(run: wa.Run, name: str, kind: str) -> list[float]:
    final = run.final.get(name)
    return [parse_time(e["time"]) for e in detail(final).get("events", []) if e.get("event") == kind] if final else []


def absence_episodes(run: wa.Run, name: str) -> list[dict]:
    """§2.3 applied to the agent's log: after each sighting of `name`, the looks that covered its space (or, in the airspace, its
    place) and did not show it, until the next sighting. A forced duplicate counts as a sighting only once declared `same`."""
    world, merged = run.world, merged_duplicates(run)
    fov = world.fov_m
    episodes, last, absences = [], None, []
    for look in run.looks:
        shown = {s.name for s in look.seen if not s.dup or s.handle in merged}
        if name in shown:
            if last is not None:
                episodes.append({"sighting": last, "absences": absences, "next": (look.t, look.index)})
            last = next(s for s in reversed(run.sightings[name]) if s.look == look.index)
            absences = []
        elif last is not None:
            if world.name == "airspace":
                covered = math.dist(look.pose, last.truth[:2]) <= fov          # a `near` circle around the stop
            else:
                covered = last.declared_in is not None and look.space == last.declared_in    # a look over the thing's space
            if covered:
                absences.append((look.index, look.t, world.at(look.t)[name][0] is None))
    if last is not None:
        episodes.append({"sighting": last, "absences": absences, "next": None})
    return episodes


def observed(run: wa.Run, name: str) -> list[wa.Sighting]:
    """The agent's sightings of `name` that loci reads as sightings of it, by time: its own, and a forced duplicate's once the
    agent declared the pair `same`."""
    merged = merged_duplicates(run)
    return sorted((s for s in run.sightings[name] if not s.dup or s.handle in merged), key=lambda s: s.t)


def gone_times(events: list[tuple[float, bool]], tau: float) -> list[float]:
    """§2.3's presence story over `(time, is_absence)` events: a sighting sets p to P_SEEN, p decays by exp(-dt / tau) between
    events, an absence multiplies the odds by P_MISS. The first absence after a sighting that leaves p under P_GONE is a `gone`."""
    p = t_prev = None
    fired, gone = False, []
    for t, absence in events:
        if p is not None and t > t_prev:
            p *= math.exp(-(t - t_prev) / tau)
        if not absence:
            p, fired = P_SEEN, False
        elif p is not None:
            odds = p / (1.0 - p) * P_MISS
            p = odds / (1.0 + odds)
            if not fired and p < P_GONE:
                gone.append(t)
                fired = True
        t_prev = t
    return gone


def rule_tau(run: wa.Run, name: str) -> float:
    """§2.3 applied to the agent's own log: the persistence time of `name` (inf for a fixed thing) as
    (TAU_S[class] + the stays) / (1 + the ends), the TAU_S prior alone for a mobile thing.
    - A movable thing's segments start at its first sighting and at each truth move that §2.2 says loci flags (`flaggable`); a
      transient thing keeps one segment.
    - A stay runs from a segment's start to its end (the next segment's start, or a `gone`), or to the last sighting while open.
      The ends are the closed segments and the gone events.
    - The gone events come from the agent's absences (`absence_episodes`) and from tau itself (decay can take p under P_GONE
      at the first miss), so tau is the fixed point of the rule, found by repeating it from "no gone" until the gone events stop
      changing (within 3 passes for every thing of the eight runs; a cap of 8 ends a cycle)."""
    thing = run.world.things[name]
    prior, sights = TAU_S[thing.dynamics], observed(run, name)
    if thing.dynamics in ("fixed", "mobile") or not sights:
        return prior
    starts = [sights[0].t]
    if thing.dynamics == "movable":
        starts += [b.t for (_, b), real in zip(pairwise(sights), flaggable(sights), strict=True) if real]
    episodes = absence_episodes(run, name)
    events = sorted([(e["sighting"].t, False) for e in episodes] + [(a[1], True) for e in episodes for a in e["absences"]])
    spans = list(zip(starts, [*starts[1:], sights[-1].t], strict=True))
    gone: list[float] = []
    for _ in range(8):
        stays = sum(min([g for g in gone if start < g < end], default=end) - start for start, end in spans)
        tau = (prior + stays) / (1 + (len(starts) - 1) + len(gone))              # 1 + closed segments + gone events
        again = gone_times(events, tau)
        if again == gone:
            break
        gone = again
    return tau


def expected_coverage(run: wa.Run) -> dict[str, float | None]:
    """§2.8 on the agent's log: spaces are region, `in` and `not_seen.in` targets; a look at S covers S and every space whose
    `in` chain reaches S. Value: the latest look covering it, or None."""
    spaces = {look.space for look in run.looks} | {s.declared_in for sights in run.sightings.values() for s in sights if s.declared_in}
    parent = {s.name: s.declared_in for name in spaces for s in run.sightings.get(name, []) if s.declared_in}
    last: dict[str, float | None] = {}
    for space in spaces:
        chain, here = [space], space
        while here in parent and parent[here] not in chain:
            here = parent[here]
            chain.append(here)
        covering = [look.t for look in run.looks if look.space in chain]
        last[space] = max(covering) if covering else None
    return last


def node_ids(run: wa.Run, nodes: list) -> list[str | None]:
    """Truth names of a route's nodes (or its blocked list): strings, or dicts with an id."""
    return [run.names.get(n if isinstance(n, str) else item_id(n)) for n in nodes]


def known_graph(run: wa.Run, until: float) -> dict[str, set[str]]:
    """Edges the agent wrote with `connects` by time `until`, in truth names."""
    edges: dict[str, set[str]] = defaultdict(set)
    for look in run.looks:
        if look.t > until:
            break
        for seen, item in zip(look.seen, look.request["seen"], strict=True):
            for other in item.get("connects", ()):
                target = run.names.get(other) or next((n for n in run.world.spaces if n.casefold() == other.casefold()), None)
                if target:
                    edges[seen.name].add(target)
                    edges[target].add(seen.name)
    return edges


def shortest(edges: dict[str, set[str]], start: str, goal: str, banned: set[str]) -> int | None:
    seen, frontier = {start}, [(start, 1)]
    while frontier:
        node, hops = frontier.pop(0)
        if node == goal:
            return hops
        for nxt in sorted(edges[node] - seen - banned):
            seen.add(nxt)
            frontier.append((nxt, hops + 1))
    return None


def latest_state(run: wa.Run, name: str, t: float) -> str | None:
    reports = [value for when, value, _ in states_of(run, name) if when <= t]
    return reports[-1] if reports else None


def track_before(run: wa.Run, sighting: wa.Sighting) -> list[wa.Sighting]:
    """The sightings of the current track ending at `sighting` (a gap past `TRACK_GAP_S` breaks it), at most the last 5."""
    track = [sighting]
    for earlier in reversed([s for s in run.sightings[sighting.name] if s.t < sighting.t]):
        if track[0].t - earlier.t > wa.TRACK_GAP_S:
            break
        track.insert(0, earlier)
    return track[-5:]


def angle_between(a: float, b: float) -> float:
    return abs((a - b + 180.0) % 360.0 - 180.0)


def observable_changes(run: wa.Run, first: float, last: float) -> list[dict]:
    """The changes the agent could see in [first, last]: its consecutive differing state reports, movable moves past the
    3-sigma filter between its sightings, and first sightings. Each: thing (truth name), event, time, space (as declared)."""
    out = []
    for name in run.sightings:
        if name in run.world.spaces:
            continue
        sights = observed(run, name)
        if sights and first <= sights[0].t <= last:
            out.append({"thing": name, "event": "appeared", "time": sights[0].t, "space": sights[0].declared_in})
        reports = states_of(run, name)
        out += [{"thing": name, "event": "state_changed", "time": b[0], "space": next(
            (s.declared_in for s in sights if s.look == b[2]), None)} for a, b in pairwise(reports)
            if a[1] != b[1] and first <= b[0] <= last]
        if run.world.things[name].dynamics == "movable":
            out += [{"thing": name, "event": "moved", "time": b.t, "space": b.declared_in}
                    for (a, b), real in zip(pairwise(sights), flaggable(sights), strict=True) if real and first <= b.t <= last]
    return out


def usual_shares(run: wa.Run, name: str) -> dict[str, float]:
    """§2.4 (as settled, BUILD-PLAN §7.4 M): each observed stay counts once for the space it was declared in, and a share is that
    count over the stays that have a space. A thing seen in one stay has one space at share 1 ("1 of 1 stays")."""
    stays = {}
    for s in primary(run, name):
        stays.setdefault(s.stay, s.declared_in)
    spaces = [space for space in stays.values() if space]
    return {space: spaces.count(space) / len(spaces) for space in set(spaces)}
