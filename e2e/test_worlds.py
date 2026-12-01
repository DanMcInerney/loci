"""The acceptance bar of the plug-and-play build (BUILD-PLAN §7.4): a scripted noisy agent plays four synthetic worlds through
a real `loci serve`, twice each (seeds 1 and 2), and loci's answers are judged against the truth and against the rules of §2.

Two kinds of test:
- `truth` tests are pure: they check the worlds and the agent (determinism, consistent schedules, observations that fit the
  contract) with no server;
- the rest play a real `loci serve` and judge its answers. Nothing here skips: a missing or broken server fails them.

Each run is played once per worker (`run_of`, cached) and every test of a run shares the worker (`xdist_group`). Expected
values come from the rule text: where a test compares loci with its own rules, the expected answer is computed by applying
the §2 rule to the agent's own observation log. Nothing here re-implements fusion or reads loci's code. Thresholds are
frozen after the calibration on seed 1 (§7.4); a miss afterwards is a finding."""
from __future__ import annotations

import atexit
import json
import math
import shutil
import tempfile
from functools import cache
from itertools import pairwise
from pathlib import Path

import pytest
import world_agent as wa
from world_judge import (
    K_GONE,
    P_GONE,
    P_SEEN,
    absence_episodes,
    angle_between,
    data_of,
    detail,
    events_of,
    expected_coverage,
    fidelity,
    flaggable,
    items_of,
    known_graph,
    latest_state,
    merged_duplicates,
    metres,
    name_of,
    node_ids,
    observable_changes,
    observed,
    parse_time,
    primary,
    rule_tau,
    shortest,
    sigma_of,
    states_of,
    track_before,
    usual_shares,
)
from worlds import T0, WORLDS, build, inside

from loci import claims, contract

RUNS = [(w, s) for w in WORLDS for s in (1, 2)]
LOOKS = {"house": 90, "warehouse": 144, "airspace": 144, "roads": 138}      # remembers a run (BUILD-PLAN §7.2)
BUDGET_S = 20.0                                                             # a run, with all its tests (§7.4)
P_TOL = 0.03                                                                # test C's bar on p_present; derived in that test


RUN_PARAMS = [pytest.param(w, s, id=f"{w}-{s}", marks=pytest.mark.xdist_group(f"worlds-{w}-{s}")) for w, s in RUNS]
by_run = pytest.mark.parametrize("world,seed", RUN_PARAMS)

_FOLDERS: list[Path] = []


@cache
def run_of(world: str, seed: int) -> wa.Run:
    """The run of `(world, seed)`: played once per worker against a fresh place."""
    folder = Path(tempfile.mkdtemp(prefix=f"loci-{world}-{seed}-"))
    _FOLDERS.append(folder)
    return wa.play(build(world, seed), folder / "place")


atexit.register(lambda: [shutil.rmtree(folder, ignore_errors=True) for folder in _FOLDERS])


# --- truth tests: no server -----------------------------------------------------------------------------------------------
@pytest.mark.truth
@pytest.mark.parametrize("world", WORLDS)
def test_worlds_are_deterministic(world):
    a, b, c = build(world, 1), build(world, 1), build(world, 2)
    assert a == b and a != c
    probes = [T0 + k * 1777.0 for k in range(40)]
    assert [a.at(t) for t in probes] == [b.at(t) for t in probes]
    assert [a.changes()] == [b.changes()]
    assert LOOKS[world] == sum(stop.looks for stop in a.stops)
    assert a.frame == ("wgs84" if world == "airspace" else "map")


@pytest.mark.truth
@pytest.mark.parametrize("seed", (1, 2))
@pytest.mark.parametrize("world", WORLDS)
def test_schedules_are_consistent(world, seed):
    w = build(world, seed)
    names = [*w.spaces, *w.things]
    assert len(names) == len(set(names)), "a name is both a space and a thing, or twice a thing"
    assert not [n for n in names if claims.is_handle(n)], "a truth name has the shape of a handle: the agent could not tell it from one"
    assert w.never_visited in w.spaces and w.never_visited not in {stop.space for stop in w.stops}
    for thing in w.things.values():
        stays = thing.schedule
        assert stays and stays[0].t_from <= T0 and stays[-1].t_to is None
        for a, b in pairwise(stays):
            assert a.t_to == b.t_from and a.t_from <= b.t_from, f"{thing.name}: stays overlap or leave a gap"
        for stay in stays:
            assert stay.position is None or all(math.isfinite(v) for v in stay.position)
            assert stay.position is not None or stay.space is None, f"{thing.name}: a space but no place"
            if thing.dynamics != "mobile" and stay.position is not None and stay.space in w.spaces and w.spaces[stay.space].size:
                assert inside(stay.position, w.spaces[stay.space]), f"{thing.name} is not inside {stay.space}"
        assert thing.dynamics in claims.DYNAMICS
        assert [t for t, _ in thing.states] == sorted(t for t, _ in thing.states)
        if thing.dynamics == "mobile":
            times = [stay.t_from for stay in stays]
            assert times == sorted(times) and all(s.position is not None for s in stays)
            for a, b in pairwise(stays):
                if b.t_from > a.t_from:
                    assert math.dist(a.position, b.position) / (b.t_from - a.t_from) <= 15.01, f"{thing.name} moves too fast"
    for stop in w.stops:
        assert stop.space in w.spaces and all(math.isfinite(v) for v in stop.pose) and stop.looks in (1, 2)
        assert T0 <= stop.t <= w.end
    assert [s.t for s in w.stops] == sorted(s.t for s in w.stops)
    # every truth change has a stop before and after it, so the agent can see both sides
    first, last = w.stops[0].t, w.stops[-1].t
    for event in w.changes():
        inside_span = first < event.t <= last
        assert inside_span or event.event == "state_changed", f"{event} cannot be seen from any stop"   # a light may flip after the last stop
        assert not inside_span or (any(s.t < event.t for s in w.stops) and any(s.t >= event.t for s in w.stops)), event
    # the never-visited space is learned only by containment: a thing inside it is in view from some stop
    agent = wa.Agent(w)
    inside_it = {n for n, t in w.things.items() if any(stay.space == w.never_visited for stay in t.schedule)}
    assert inside_it
    seen_from = {name for stop in w.stops for name in agent.visible(stop, w.at(stop.t)) if name in inside_it}
    assert seen_from == inside_it, f"things in {w.never_visited} never in view: {inside_it - seen_from}"


@pytest.mark.truth
@pytest.mark.parametrize("seed", (1, 2))
@pytest.mark.parametrize("world", WORLDS)
def test_observations_fit_the_contract(world, seed):
    """Every observation the agent writes validates against `contract.TOOLS["remember"]` (the agent refuses to send one that
    does not) and a stand-in server accepts every reference, so the agent never names a handle loci did not give."""
    w = build(world, seed)
    stub, factory = wa.stub_factory()
    run = wa.play(w, Path("unused"), factory=factory)
    assert len(stub.requests) == LOOKS[world] == run.remember_count
    for request in stub.requests:
        sent = {key: value for key, value in request.items() if key != "detail"}
        assert not wa.check(sent, contract.TOOLS["remember"]["input_schema"]), request
        assert len(request["seen"]) <= 50 and request["time"].endswith("Z")
    times = [parse_time(r["time"]) for r in stub.requests]
    assert times == sorted(times)
    assert len(run.dups) == wa.FORCED_DUPLICATES and all(d["name"] in w.things for d in run.dups)
    declared_in = {s.declared_in for sights in run.sightings.values() for s in sights}
    assert w.never_visited in declared_in, "the agent never wrote a thing inside the never-visited space"
    assert wa.check_remember({"time": "2026-12-14T06:00:00Z"})                      # empty_observation is caught
    again, other = wa.stub_factory()
    wa.play(w, Path("unused"), factory=other)
    shape = lambda reqs: [[(i.get("kind"), i["at"], i.get("state")) for i in r["seen"]] for r in reqs]       # handles are random
    assert shape(again.requests) == shape(stub.requests), "the agent is not deterministic"


@pytest.mark.truth
def test_the_checker_refuses_what_the_contract_refuses():
    schema = contract.TOOLS["remember"]["input_schema"]
    assert wa.check({"seen": [{"id": "new", "colour": "red"}]}, schema)                      # unknown_field
    assert wa.check({"seen": [{"kind": "mug"}]}, schema)                                     # missing_field
    assert wa.check({"seen": [{"id": "new", "kind": "mug", "dynamics": "sleeping"}]}, schema)  # enum
    assert wa.check({"pose": {"x": 1, "y": 2, "sigma_m": -1}}, schema)                       # minimum
    assert wa.check({"note": 5}, schema)                                                     # type
    assert not wa.check({"seen": [{"id": "new", "kind": "mug", "at": {"ahead_m": 1.0, "sigma_m": 0.1}}]}, schema)
    assert not wa.check_remember({"seen": [{"id": "new", "kind": "mug", "at": {"ahead_m": 1.0}}]})   # no pose needed: a view frame
    assert wa.check_remember({"seen": [{"id": "new", "kind": "mug", "at": {"up_m": 1.0}}]})          # ahead_m or left_m
    assert wa.check_remember({"seen": [{"id": "new"}], "note": "x"})                          # new needs a kind
    assert wa.check_remember({"pose": {"lat": 1.0, "lon": 2.0, "yaw_deg": 3.0}})              # with lat/lon give compass_deg
    assert wa.check_remember({"pose": {"x": 1.0}})                                            # an absolute pose needs x and y
    assert not wa.check_remember({"pose": {"lat": 1.0, "lon": 2.0, "compass_deg": 3.0}})


# --- the tests of §7.4 ------------------------------------------------------------------------------------------------------
@by_run
def test_fidelity_rises(world, seed):
    f = fidelity(run_of(world, seed))
    assert f["groups"] >= 3, f
    assert f["error_ratio"] <= 0.6, f
    assert f["sigma_ratio"] <= 0.5, f
    assert f["inside"] >= 0.85, f


@by_run
def test_moves_are_flagged(world, seed):
    run = run_of(world, seed)
    expected = found = pairs = false = 0
    for name, thing in run.world.things.items():
        if thing.dynamics != "movable" or name not in run.final:
            continue
        sightings = primary(run, name)
        moved = events_of(run, name, "moved")
        for (a, b), real in zip(pairwise(sightings), flaggable(sightings), strict=True):
            pairs += 1
            hit = any(a.t < t <= b.t for t in moved)
            expected += real
            found += real and hit
            false += hit and not real and a.stay == b.stay
    assert expected == 0 or found / expected >= 0.9, f"flagged {found} of {expected} truth moves"
    assert pairs and false / pairs <= 0.05, f"{false} false moves in {pairs} consecutive sightings"


@by_run
def test_persistence_follows_absences(world, seed):
    run = run_of(world, seed)
    checked = present = 0
    for name, thing in run.world.things.items():
        if thing.dynamics == "mobile" or name not in run.final:
            continue
        gone = events_of(run, name, "gone")
        reappeared = events_of(run, name, "reappeared")
        for episode in absence_episodes(run, name):
            absences, after = episode["absences"], episode["sighting"]
            if len(absences) < K_GONE or not all(a[2] for a in absences):
                continue
            until = episode["next"][0] if episode["next"] else math.inf
            fired = [t for t in gone if after.t < t <= until]
            third = absences[K_GONE - 1][1]
            assert len(fired) == 1, f"{name}: {len(fired)} gone events after the sighting at {wa.iso(after.t)}"
            assert fired[0] in {a[1] for a in absences} and fired[0] <= third, f"{name}: gone at {wa.iso(fired[0])}, 3rd absence {wa.iso(third)}"
            if episode["next"] is None:
                assert detail(run.final[name])["p_present"] < P_GONE, f"{name} still believed present"
            else:
                assert any(abs(t - episode["next"][0]) <= 1 for t in reappeared), f"{name} reappeared without an event"
            checked += 1
    # A thing seen at the latest visit to its space has had no absence since: §2.3 gives p = P_SEEN * exp(-dt / tau) from that
    # sighting, dt being the time from the agent's own last sighting to the last look. tau is the rule's own, worked out from the
    # agent's log (`rule_tau`), never the persistence_s loci reports: a wrong tau cannot match its own p. The plan's flat bar of 0.6
    # is this value for dt up to 0.46 tau; a car last visited hours before the end (roads-1 car-4: 0.59 after 4 h at tau 8.3 h) is
    # below it by the rule. A fixed thing has tau inf: p = P_SEEN and a null persistence_s.
    # P_TOL = 0.03, from seed 1. The agent's stays and ends are not loci's fused segments, so tau differs where loci splits or
    # merges one: house-1 chair-1 (a 3-sigma false move: tau 103,000 s against 154,500 s, p off by 0.005) and roads-1 car-7 (loci
    # takes one step of the rule's fixed point: 48,016 s against 45,616 s, p off by 0.0106, the largest of the 31 things checked);
    # every other thing is within 0.001. 0.03 is 2.8 times that. A loci whose tau is 15% too long moves p by 0.035-0.041 in five of
    # the eight runs (a mobile thing's 600 s is the most sensitive: dt up to 3 tau) and one twice too long by 0.16-0.22 in six: both
    # fail (the airspace runs check only a balloon and a pad, dt under 0.01 tau). Seed 2 confirms: largest residual 0.0006, 33 things.
    for name, thing in run.world.things.items():
        sights = observed(run, name)
        if not sights or sights[-1].declared_in is None or name not in run.final:
            continue
        last, visits = sights[-1], [look for look in run.looks if look.space == sights[-1].declared_in]
        if visits and visits[-1].index == last.look:
            item, tau = detail(run.final[name]), rule_tau(run, name)
            rule = P_SEEN * math.exp(-(run.looks[-1].t - last.t) / tau)
            assert (item.get("persistence_s") is None) == math.isinf(tau), f"{name}: persistence_s {item.get('persistence_s')}, tau {tau}"
            assert abs(item["p_present"] - rule) <= P_TOL, f"{name}: p_present {item['p_present']}, the rule gives {rule:.3f} (tau {tau:.0f} s)"
            present += 1
    assert checked >= 1, "no truly gone thing with three absences: the world does not test persistence"
    assert present >= 1, "no thing seen at the latest visit to its space: the world does not test p_present"
    if world == "house":
        mug, chair = detail(run.final["mug"])["persistence_s"], detail(run.final["chair-2"])["persistence_s"]
        assert mug <= chair / 3, f"mug {mug} s, chair-2 {chair} s"
        assert detail(run.final["counter"])["persistence_s"] is None


@by_run
def test_coverage_and_staleness(world, seed):
    run = run_of(world, seed)
    last_day = run.eod[max(run.eod)]
    expected = expected_coverage(run)
    assert run.world.never_visited in expected and expected[run.world.never_visited] is None
    got = {name_of(run, item): item.get("last_looked") for item in items_of(last_day.coverage)}
    assert None not in got, "a coverage row names no space the agent knows"
    assert set(got) == set(expected), f"coverage spaces differ: extra {set(got) - set(expected)}, missing {set(expected) - set(got)}"
    for space, t in expected.items():
        assert (got[space] is None) == (t is None), f"{space}: last looked {got[space]}, expected {t}"
        assert t is None or abs(parse_time(got[space]) - t) <= 1, f"{space}: last looked {got[space]}, expected {wa.iso(t)}"
    now, six_hours = last_day.t, 6 * 3600
    stale = {space for space, t in expected.items() if t is None or t < now - six_hours}
    for name, thing in run.world.things.items():
        sights = [s for s in run.sightings.get(name, []) if not s.dup or s.handle in merged_duplicates(run)]
        if thing.dynamics != "fixed" and sights and max(s.t for s in sights) < now - six_hours:
            stale.add(name)
    rows = items_of(last_day.stale)
    named = {name_of(run, item) for item in rows}
    assert None not in named, "a stale row names nothing the agent knows"
    if data_of(last_day.stale).get("more"):
        assert named <= stale and len(rows) == 50
    else:
        assert named == stale, f"stale {wa.STALE}: extra {named - stale}, missing {stale - named}"


@by_run
def test_as_of_and_known_at(world, seed):
    run = run_of(world, seed)
    inside_count = total = hit = want = 0
    assert run.past, "no past questions were asked"
    for t, asked in run.past.items():
        truth = run.world.at(t)
        for name, query in asked["things"].items():
            position = detail(query).get("position")
            here = metres(run, position)
            total += 1
            inside_count += here is not None and math.dist(here, truth[name][0][:2]) <= position["within_m"]
        for space, query in asked["contents"].items():
            listed = {name_of(run, item) for item in items_of(query)}
            for name, thing in run.world.things.items():
                before = [s for s in primary(run, name) if s.t <= t]
                if thing.dynamics == "movable" and before and before[-1].declared_in == space:
                    want += 1
                    hit += name in listed
    assert total and inside_count / total >= 0.85, f"truth within within_m for {inside_count} of {total}"
    assert want == 0 or hit / want >= 0.8, f"recall(in=) found {hit} of {want} movable things"
    now, then = run.brief_known_at.result, run.eod[1].brief.result
    echo = {key: value for key, value in (now.data or {}).items() if key != "known_at"}      # the recall data echoes known_at (§1.2)
    assert (now.data or {}).get("known_at") == run.brief_known_at.args["known_at"]
    assert now.text == then.text and json.dumps(echo, sort_keys=True) == json.dumps(then.data, sort_keys=True), (
        "the brief at day 1's end with known_at differs from the brief captured then")


@by_run
def test_routes_respect_closures(world, seed):
    run = run_of(world, seed)
    start, goal = run.world.route
    assert run.routes, "no route question was asked"
    checked = 0
    for query in run.routes:
        data, t = query.result.data, query.t
        path = node_ids(run, data["path"])
        if world == "house":
            closed = [when for when, value, _ in states_of(run, "door-bedroom") if value == "closed"]
            day = run.world.day_of(t)
            if closed and t >= closed[0]:
                assert "door-bedroom" in path, f"the bedroom door is not on the route: {path}"
                assert data["open"] is False and "door-bedroom" in node_ids(run, data["blocked"]), (day, data)
                door = data["path"][path.index("door-bedroom")]
                since = (door.get("state") or {}).get("since") if isinstance(door, dict) else None
                assert since and abs(parse_time(since) - closed[0]) <= 1, f"since {since}, first closed report {wa.iso(closed[0])}"
                checked += 1
            elif day == 2:
                assert data["open"] is True, data
                checked += 1
        elif world == "warehouse":
            state = latest_state(run, "aisle-4", t)
            if state == "blocked":
                assert data["open"] is False and "aisle-4" in node_ids(run, data["blocked"]), data
                checked += 1
            elif state == "clear":
                assert data["open"] is True, data
                checked += 1
        elif world in ("roads", "airspace"):
            node = "S3" if world == "roads" else "C3"
            if latest_state(run, node, t) == "closed":
                assert node not in path, f"the route still passes {node}: {path}"
                if world == "roads":
                    edges = known_graph(run, t)
                    assert len(path) == shortest(edges, start, goal, {"S3"}), f"{path} is not the shortest without S3"
                checked += 1
    assert checked >= 1, "the route question was never asked while a closure was known"


@by_run
def test_duplicate_hints_fire(world, seed):
    run = run_of(world, seed)
    assert len(run.dups) >= 3, run.dups
    assert sum(d["hinted"] for d in run.dups) >= min(3, len(run.dups)), f"hinted {[d['hinted'] for d in run.dups]}"
    wrong = {frozenset((h["a"], h["b"])) for look in run.looks for h in look.hints
             if h.get("hint") == "possible_same" and run.names.get(h["a"]) != run.names.get(h["b"])}
    assert len(wrong) <= 3, f"{len(wrong)} hints about distinct things"
    same = {frozenset(d["pair"]) for d in run.declared if d["kind"] == "same"}
    for dup in run.dups:
        if frozenset((dup["original"], dup["duplicate"])) not in same:
            continue
        item = detail(run.duplicate_recalls[dup["name"]])
        looks = sum(1 for look in run.looks if {s.handle for s in look.seen} & {dup["original"], dup["duplicate"]})
        assert item["id"] == dup["original"], f"{dup['name']}: the duplicate resolves to {item['id']}"
        assert item["seen"] == looks, f"{dup['name']}: seen {item['seen']}, expected {looks}"
    for declared in (d for d in run.declared if d["kind"] == "different"):
        later = [h for look in run.looks if look.index > declared["look"] for h in look.hints
                 if frozenset((h.get("a"), h.get("b"))) == frozenset(declared["pair"])]
        assert not later, f"a pair declared different was hinted again: {later}"


@by_run
def test_restart_keeps_memory(world, seed):
    run = run_of(world, seed)
    before, after = run.restart["before"], run.restart["after"]
    assert before["as_of"] == after["as_of"] and before["things"].keys() == after["things"].keys() and len(before["things"]) >= 3
    pairs = [(before["brief"], after["brief"]), *((before["things"][n], after["things"][n]) for n in before["things"])]
    for a, b in pairs:
        assert a.result.text == b.result.text and json.dumps(a.result.data, sort_keys=True) == json.dumps(b.result.data, sort_keys=True), (
            f"{a.label} changed over the restart")


def map_turn(run: wa.Run) -> float:
    """Degrees the map's +x is turned anticlockwise from the world's east. The airspace's first look is the origin of the map and faces
    its compass bearing, so a world heading is that much further round on the map (the join's rotation, compass - 90); the other worlds
    give their poses in the world's own metres."""
    pose = run.looks[0].request.get("pose", {})
    return pose["compass_deg"] - 90.0 if "compass_deg" in pose else 0.0


@by_run
def test_mobile_velocity_and_growing_doubt(world, seed):
    run = run_of(world, seed)
    cases = ok = 0
    for c in run.checkpoints:
        thing = run.world.things.get(c["name"])
        if thing is None or thing.dynamics != "mobile":
            continue
        sighting = next(s for s in run.sightings[c["name"]] if s.look == c["look"])
        points = track_before(run, sighting)
        velocity = detail(c["result"]).get("velocity")
        if len(points) < 2 or not velocity:
            continue
        a, b = points[0], points[-1]
        dx, dy, dt = b.truth[0] - a.truth[0], b.truth[1] - a.truth[1], b.t - a.t
        speed, heading = math.hypot(dx, dy) / dt, math.degrees(math.atan2(dy, dx)) + map_turn(run)       # a velocity's heading is on the map
        cases += 1
        good = abs(velocity["speed_mps"] - speed) <= max(0.3 * speed, 0.5)
        if math.hypot(dx, dy) >= 10 * math.hypot(a.sigma_m, b.sigma_m):
            good = good and angle_between(velocity["heading_deg"], heading) <= 25.0
        ok += good
    if world in ("warehouse", "airspace"):
        assert cases >= 20, f"only {cases} velocity cases"
    if cases >= 20:
        assert ok / cases >= 0.8, f"velocity right for {ok} of {cases}"
    assert run.mobile, "no mobile thing was seen"
    for name, asked in run.mobile.items():
        early, late = detail(asked["early"]), detail(asked["late"])
        sigmas = [(item.get("velocity") or {}).get("sigma_now_m", sigma_of(item)) for item in (early, late)]
        assert None not in sigmas and sigmas[1] > sigmas[0], f"{name}: doubt {sigmas[0]} at +60 s, {sigmas[1]} at +600 s"


@by_run
def test_state_since(world, seed):
    run = run_of(world, seed)
    checked = 0
    for name in run.world.things.keys() | run.world.spaces.keys():
        reports = states_of(run, name)
        if not reports or name not in run.final:
            continue
        start = len(reports) - 1
        while start > 0 and reports[start - 1][1] == reports[-1][1]:
            start -= 1
        state = detail(run.final[name]).get("state")
        assert state and state["value"] == reports[-1][1], f"{name}: state {state}, last report {reports[-1][1]}"
        assert abs(parse_time(state["since"]) - reports[start][0]) <= 1, f"{name}: since {state['since']}, expected {wa.iso(reports[start][0])}"
        checked += 1
    assert checked >= 1


@by_run
def test_changes_since(world, seed):
    run = run_of(world, seed)
    day = run.eod[2]
    first, last = run.world.days[1], day.t
    expected = observable_changes(run, first, last)
    in_space = [c for c in expected if c["space"]]
    # every world has changes on day 2 that the agent saw inside a space, each with a query for its space: nothing is vacuous
    assert in_space and {c["space"] for c in in_space} <= set(day.changes), (
        f"day 2 has {len(in_space)} observable changes in a space, in {sorted({c['space'] for c in in_space})}; queried {sorted(day.changes)}")

    def listed(change: dict, events: list[dict]) -> bool:
        return any(name_of(run, {"id": e.get("thing")}) == change["thing"] and e.get("event") == change["event"]
                   and abs(parse_time(e["time"]) - change["time"]) <= 1 for e in events)

    found = sum(listed(c, items_of(day.changes[c["space"]])) for c in in_space)
    assert found / len(in_space) >= 0.9, f"changes_since found {found} of {len(in_space)} observable changes on day 2"
    assert not data_of(day.changes_all).get("more"), "day 2 has more changes than the question's limit"
    loose = [c for c in expected if c["space"] is None]
    got = sum(listed(c, items_of(day.changes_all)) for c in loose)
    assert not loose or got / len(loose) >= 0.9, f"changes_since (no space) found {got} of {len(loose)} changes of things with no space"


@pytest.mark.parametrize("seed", [pytest.param(s, id=f"airspace-{s}", marks=pytest.mark.xdist_group(f"worlds-airspace-{s}")) for s in (1, 2)])
def test_gps_answers_in_metres_on_the_map_with_degrees_beside(seed):
    """The airspace's first look is the origin of the map and links it to lat/lon: positions come back in `map` metres with lat/lon beside."""
    run = run_of("airspace", seed)
    positions = [detail(c["result"]).get("position") for c in run.checkpoints]
    positions = [p for p in positions if p]
    assert positions and all(p["frame"] == "map" and {"x", "y", "lat", "lon"} <= set(p) for p in positions), "airspace positions are not on the map with degrees"
    f = fidelity(run)
    assert f["groups"] >= 3 and f["error_ratio"] <= 0.6 and f["sigma_ratio"] <= 0.5 and f["inside"] >= 0.85, f


@pytest.mark.parametrize("seed", [pytest.param(s, id=f"house-{s}", marks=pytest.mark.xdist_group(f"worlds-house-{s}")) for s in (1, 2)])
def test_usual_places(seed):
    run = run_of("house", seed)
    expected = usual_shares(run, "mug")
    assert set(expected) == {"kitchen", "living"} and abs(expected["kitchen"] - 2 / 3) < 0.15, expected
    got = {run.names.get(u["space"]): u["share"] for u in detail(run.final["mug"]).get("usual", [])}
    assert set(got) == set(expected), f"usual spaces {got}, expected {expected}"
    assert all(abs(got[space] - share) <= 0.1 for space, share in expected.items()), f"usual {got}, expected {expected}"
    # chair-2 never moves: one stay, in the living room. §2.4 as settled (§7.4 M): one space with share 1, "1 of 1 stays"
    chair = {run.names.get(u["space"]): u["share"] for u in detail(run.final["chair-2"]).get("usual", [])}
    assert chair == usual_shares(run, "chair-2") == {"living": 1.0}, chair


@by_run
def test_run_fits_its_budget(world, seed):
    run = run_of(world, seed)
    assert run.remember_count == LOOKS[world]
    assert run.claim_count > 0
    assert run.seconds <= BUDGET_S, f"the run took {run.seconds:.1f} s of {BUDGET_S} s: remembers/recalls {sorted(run.calls, key=lambda c: -c[1])[:3]}"
