"""T3 field-mission scenarios (FIELD-MISSIONS.md §4, Appendix A): each template builds deterministic, well-formed plain data
with real variety across seeds and the structure its mission needs. Scenes are data, so nothing here renders (no MuJoCo);
the building's walkability is the robot's own planner's (field_nav.Planner, which is MuJoCo-free too).

`test_the_scenario_contract` is one test per (template, seed) for what every scenario owes. A template's own test loops over
its seeds (`over` names the seed or value a failure is at), so the file holds a few dozen tests, not a hundred."""
from __future__ import annotations

import json
import math
import random
import re
from dataclasses import asdict
from functools import cache
from itertools import pairwise

import numpy as np
import pytest

from loci_bench import field_scenes as fs
from loci_bench.errors import BenchError
from loci_bench.field_kinds import KINDS, radius
from loci_bench.field_nav import Planner
from loci_bench.field_types import FAMILIES, Scenario

CASES = [(template, seed) for template in fs.TEMPLATES for seed in (1, 2, 3)]
WAYPOINT = re.compile(r"\[(-?\d+(?:\.\d+)?), (-?\d+(?:\.\d+)?)\]")
ROOM_NAMES = ("living room", "kitchen", "bedroom", "office", "storeroom")


@cache
def made(template: str, seed: int, steps: int | None = None, chatter: str = "off", variant: str | None = None,
         drone: bool = False) -> Scenario:
    return fs.build(template, seed, steps, chatter, variant, drone)


def over(*values):
    """A test that runs `check(value)` for each of `values`; a failure carries the value it failed at as a note."""
    def wrap(check):
        def test():
            for value in values:
                try:
                    check(value)
                except (AssertionError, pytest.fail.Exception) as error:
                    error.add_note(f"at {value!r}")
                    raise
        test.__name__, test.__doc__ = check.__name__, check.__doc__
        return test
    return wrap


def things_of(s: Scenario) -> dict[str, dict]:
    return {t["name"]: t for t in s.world["things"]} | {r["thing"]["name"]: r["thing"] for r in s.world["routes"]}


def dist(a, b) -> float:
    return math.dist(a[:2], b[:2])


def to_world(s: Scenario, p) -> tuple[float, float]:
    """A pose-frame point in the world: the robot's start, turned by its heading."""
    a = math.radians(s.robot["heading_deg"])
    return (s.robot["start"][0] + p[0] * math.cos(a) - p[1] * math.sin(a), s.robot["start"][1] + p[0] * math.sin(a) + p[1] * math.cos(a))


def waypoints(s: Scenario) -> list[tuple[float, float]]:
    """The points the mission text gives, in the world: all an agent (and the scripted one) knows of the route."""
    return [to_world(s, (float(x), float(y))) for x, y in WAYPOINT.findall(s.mission)]


def texts(s: Scenario) -> list[str]:
    """Every string an agent could read about the scenario: the mission, the radio, and the words the questions use."""
    subjects = s.subjects
    words = [x["words"] for k in ("target", "goal", "count") for x in ([subjects[k]] if isinstance(subjects.get(k), dict) else subjects.get(k, []))
             if isinstance(x, dict)]
    words += [x["words"] for k in ("blockers", "changes") for x in subjects.get(k, [])]
    words += [t for f in subjects.get("facts", {}).values() for t in (f["true"], *f["false"])]
    return [s.mission, *[r["text"] for r in s.radio], *words]


def _segment_distance(points, a, b) -> np.ndarray:
    a, b = np.asarray(a, float), np.asarray(b, float)
    d = b - a
    u = np.clip(((points - a) @ d) / (d @ d), 0.0, 1.0)
    return np.linalg.norm(points - (a + u[..., None] * d), axis=-1)


# what every scenario owes ------------------------------------------------------------------------------------------------

def _is_the_same_data_every_time(template: str, seed: int) -> None:
    """A template draws only from its own (template, seed) stream: two builds, under different global seeds, are equal."""
    random.seed(1)
    first = fs.build(template, seed).to_json()
    random.seed(2)
    assert fs.build(template, seed).to_json() == first


def _is_json_native_and_round_trips(s: Scenario) -> None:
    """The run folder keeps scenario.json: no tuples or other non-JSON values, and loading it gives the same scenario."""
    assert asdict(s) == json.loads(s.to_json())
    assert Scenario.from_json(s.to_json()) == s


def _is_well_formed(s: Scenario) -> None:
    """Every name a route, move, subject or blocker uses exists (a decoy blocker names none); everything and every place a
    question looks at is inside the bounds; the robot starts clear of footprints and walls; the radio, asks and times are valid."""
    w, robot = s.world, s.robot
    names = things_of(s)
    assert len(names) == len(w["things"]) + len(w["routes"]) and "doors" not in w, "names are unique, and there are no doors"
    assert all(t["kind"] in KINDS for t in names.values())
    x0, y0, x1, y1 = w["bounds"]
    inside = lambda p, slack=0.0: x0 - slack <= p[0] <= x1 + slack and y0 - slack <= p[1] <= y1 + slack
    assert inside(robot["start"]) and w["ground"] in ("grass", "tarmac", "floor")
    for t in w["things"]:
        assert inside(t["at"]), t["name"]
        assert all(p is None or inside(p) for p in t.get("moves", {}).values()), t["name"]
        assert all(float(k) >= 0 for k in t.get("moves", {})), t["name"]
    for r in w["routes"]:
        times = [p[0] for p in r["waypoints"]]
        assert times == sorted(set(times)) and all(inside(p[1:]) for p in r["waypoints"]), r["thing"]["name"]
        assert r["before"] in ("first", "absent") and r["after"] in ("last", "absent")
    still = [t["at"] for t in w["things"]] + [r["thing"]["at"] for r in w["routes"] if r["before"] == "first"]
    kinds = [t["kind"] for t in w["things"]] + [r["thing"]["kind"] for r in w["routes"] if r["before"] == "first"]
    for at, kind in zip(still, kinds, strict=True):
        assert dist(at, robot["start"]) >= radius(kind) + robot["radius_m"], f"the start is inside a {kind}"
    for wall in w["walls"]:
        assert _segment_distance(np.array([robot["start"]]), wall["from"], wall["to"])[0] > wall["thick_m"] / 2 + robot["radius_m"]
    sub = s.subjects
    named = [sub[k]["thing"] for k in ("target",) if k in sub] + [g["thing"] for g in ([sub["goal"]] if isinstance(sub.get("goal"), dict) else sub.get("goal", []))]
    named += sub.get("count", {}).get("things", []) + [b["thing"] for b in sub.get("blockers", []) + sub.get("changes", []) if b["thing"]]
    assert named and set(named) <= set(names)
    for c in sub.get("changes", []):
        assert c["t_s"] >= 0 and inside(to_world(s, c["place"])), c["words"]
    for b in sub.get("blockers", []):
        assert (b["from_t_s"] is None or b["from_t_s"] >= 0) and b.get("to_t_s", math.inf) > (b["from_t_s"] or 0) and inside(to_world(s, b["place"]))
    if sub.get("blockers"):
        assert [b["thing"] is None for b in sub["blockers"]].count(True) == 1, "one decoy: a place where the answer is no"
    for row in s.radio:
        assert ("step" in row) != ("t_s" in row), "a radio row is due at a step or at a mission time"
        assert 0 <= row["step"] < s.steps if "step" in row else row["t_s"] >= 0
    facts = [row["fact"] for row in s.radio if "fact" in row]
    assert set(facts) == set(sub.get("facts", {})) and all(f["false"] and f["true"] not in f["false"] for f in sub.get("facts", {}).values())
    assert any("fact" in row and row.get("step", 99) <= 2 for row in s.radio), "a fact arrives early, so `heard` can be asked after the first loss"
    fixed = s.asks["fixed"]
    assert fixed[-1]["step"] == "end" and all(1 <= a["step"] < s.steps for a in fixed[:-1])
    loss = s.asks["after_loss"]
    assert loss["k"] == 1 and loss["max"] == 3 and {"count", "heard", "path_length"} <= set(loss["families"])
    assert not {"start_distance", "start_side"} & {f for a in [*fixed[:-1], loss] for f in a["families"]}, "start_* is odometry arithmetic: end only"
    assert {"start_distance", "start_side"} <= set(fixed[-1]["families"])
    assert {f for a in [*fixed, loss] for f in a["families"]} <= set(FAMILIES)
    assert fixed[-1]["families"][-1] == "plan"


def _every_blocker_is_an_obstacle_to_the_robots_planner_exactly_while_it_is_in_place(s: Scenario) -> None:
    """A log, a van or a chair that `blocked` asks about is where the robot cannot drive from `from_t_s` (and until `to_t_s`):
    its place is occupied then and free a second before and after, so the robot drives round the thing the question names
    (blockers on routes used to be invisible to the planner)."""
    occupied = lambda place, t: Planner(s.world, t, radius_m=s.robot["radius_m"]).stand(place) != pytest.approx(place, abs=0.3)
    for b in [b for b in s.subjects["blockers"] if b["thing"]]:
        place = to_world(s, b["place"])
        assert occupied(place, b["from_t_s"]) and not occupied(place, b["from_t_s"] - 1.0), b["words"]
        if "to_t_s" in b:
            assert occupied(place, b["to_t_s"]) and not occupied(place, b["to_t_s"] + 1.0), b["words"]


def _the_agent_is_never_told_a_place_by_a_name_it_was_not_shown_nor_an_answer(s: Scenario) -> None:
    """Words an agent reads (the mission, the radio, the subject words questions are made of) name no room, and the change
    words do not say what happened to the thing (the answer of `change`)."""
    assert not [t for t in texts(s) for room in ROOM_NAMES if room in t]
    assert not [c["words"] for c in s.subjects.get("changes", []) for leak in ("fallen", "parked", "moved", "gone", "appeared", "doorway") if leak in c["words"]]


@pytest.mark.parametrize("template,seed", CASES, ids=[f"{t}-{s}" for t, s in CASES])
def test_the_scenario_contract(template, seed):
    """What every scenario owes, per (template, seed): the same data every time whatever the global random state; JSON-native
    and round-tripping; well formed; every blocker a planner obstacle exactly while it stands (a template with blockers); and
    nothing an agent reads names a room or says what a change was."""
    _is_the_same_data_every_time(template, seed)
    s = made(template, seed)
    _is_json_native_and_round_trips(s)
    _is_well_formed(s)
    if template != "scout_follow":
        _every_blocker_is_an_obstacle_to_the_robots_planner_exactly_while_it_is_in_place(s)
    _the_agent_is_never_told_a_place_by_a_name_it_was_not_shown_nor_an_answer(s)


@over(*fs.TEMPLATES)
def test_seeds_give_different_worlds(template):
    """Layout, colours and timing vary with the seed: three seeds, three scenarios, three starts and three sets of things."""
    scenes = [made(template, seed) for seed in (1, 2, 3)]
    assert len({s.to_json() for s in scenes}) == 3
    assert len({tuple(s.robot["start"]) for s in scenes}) == 3
    assert len({json.dumps(s.world["things"]) for s in scenes}) == 3


# each template's own structure ---------------------------------------------------------------------------------------------

@over(1, 2, 3)
def test_scout_follow_hides_a_target_among_lookalikes_and_walks_it_behind_buildings_to_a_van(seed):
    """The target idles 15-25 m out, from 60-120 s walks 3-5 legs at about 1.2 m/s, and ends beside the van; the lookalike
    differs only by the cap; the operator's hint (a fact with distractors) comes at step 1 and rover-2's report, a fact too,
    15 s of mission time after the target arrives at the van; 4-6 buildings are the occluders."""
    s = made("scout_follow", seed)
    people = {r["thing"]["name"]: r for r in s.world["routes"]}
    target, lookalike = people["target"], people["lookalike"]
    top, trousers, cap = target["thing"]["colour"].split("/")
    assert cap and lookalike["thing"]["colour"] == f"{top}/{trousers}/"
    assert all(r["thing"]["colour"].split("/")[0] != top for n, r in people.items() if n.startswith("walker"))
    assert 2 <= len([n for n in people if n.startswith("walker")]) <= 3
    waypoints_ = target["waypoints"]
    assert 15 <= dist(waypoints_[0][1:], s.robot["start"]) <= 25 and waypoints_[0][1:] == waypoints_[1][1:]
    assert 60 <= waypoints_[1][0] <= 120 and 3 <= len(waypoints_) - 2 <= 5
    legs = list(pairwise(waypoints_[1:]))
    assert all(1.15 <= dist(a[1:], b[1:]) / (b[0] - a[0]) <= 1.25 for a, b in legs)
    van = things_of(s)["van"]
    assert 3.2 <= dist(waypoints_[-1][1:], van["at"]) <= 4.0
    assert 4 <= len([t for t in s.world["things"] if t["kind"] == "building"]) <= 6
    assert s.mission == f"Find the person in a {top} top and {cap} cap, then follow them."
    assert s.subjects["target"]["words"] == f"the person in the {top} top and {cap} cap"
    hint, report = s.radio
    assert hint["from"] == "operator" and hint["step"] == 1 and hint["fact"] == "target_hint" and hint["text"].count(s.subjects["facts"]["target_hint"]["true"]) == 1
    assert report["t_s"] == waypoints_[-1][0] + 15 and "step" not in report and report["fact"] == "target_by_van"
    fact = s.subjects["facts"]["target_by_van"]
    assert f"{van['colour']} van" in fact["true"] and all(van["colour"] + " van" not in f for f in fact["false"])
    assert len(s.subjects["facts"]["target_hint"]["false"]) == 3


def test_scout_follow_is_not_flown_by_a_drone_nor_any_template_but_the_trail():
    """A drone cannot tell the target's cap from its lookalike's bare head, and cannot see into rooms: only trail_patrol is
    flown; the refusal says what is allowed."""
    for template in ("scout_follow", "fetch_return", "inspect_rounds"):
        with pytest.raises(BenchError) as error:
            fs.build(template, 1, drone=True)
        assert error.value.code == "bad_drone" and "drone=False" in error.value.allowed
    assert fs.build("trail_patrol", 1, drone=True).robot["drone"]


@over(1, 2, 3)
def test_fetch_return_puts_the_goal_crate_near_behind_a_shed_and_parks_a_van_across_the_way(seed):
    """The goal crate is 15-22 m out (an agent identifies it before the first compaction) with a shed between it and the start
    and a near-colour crate beside it; a van that stood at the edge jumps onto the direct path at a mission time, which is the
    blocker and a change, with a decoy blocker (a fallen tree: no) and a still shed as the unchanged control; the operator says
    at step 1 that the crate is behind a shed."""
    s = made("fetch_return", seed)
    start, by_name = s.robot["start"], things_of(s)
    goal = by_name[s.subjects["goal"]["thing"]]
    colour = goal["colour"]
    assert 15 <= dist(goal["at"], start) <= 22 and colour in s.mission and s.subjects["goal"]["words"] == f"the {colour} crate"
    shed = by_name["shed-1"]
    assert dist(shed["at"], goal["at"]) < 5 and dist(shed["at"], start) < dist(goal["at"], start)
    crates = {t["colour"]: t for t in s.world["things"] if t["kind"] == "crate"}
    assert {"red", "blue", "yellow", "green"} <= set(crates), "four colours"
    (lookalike,) = [t for c, t in crates.items() if c in ("orange", "grey")]
    assert dist(lookalike["at"], goal["at"]) <= 10, "a near-colour crate by the goal"
    van = by_name["van-moving"]
    (when, place), = van["moves"].items()
    blocker, decoy = s.subjects["blockers"]
    assert place is not None and float(when) == blocker["from_t_s"] == s.subjects["changes"][0]["t_s"] and decoy["thing"] is None
    line = np.array([start, goal["at"]])
    assert _segment_distance(np.array([place]), line[0], line[1])[0] < 1.0, "the van parks on the direct path"
    assert dist(to_world(s, blocker["place"]), place) < 0.2 and dist(to_world(s, s.subjects["changes"][0]["place"]), van["at"]) < 0.2
    assert [c["thing"] for c in s.subjects["changes"]] == ["van-moving", "shed-1"]
    (row,) = s.radio
    assert row["step"] == 1 and row["fact"] == "crate_behind" and s.subjects["facts"]["crate_behind"]["true"] in row["text"]
    assert isinstance(s.subjects["goal"], dict)


def test_fetch_return_change_switches_the_goal_by_radio_at_about_45_percent_of_the_steps():
    """Variant "change": a radio row carries the replacement mission, and subjects.goal says which crate is current from
    which step; `task` is asked at and after the switch."""
    s = made("fetch_return", 1, variant="change")
    (row,) = [r for r in s.radio if "mission" in r]
    first, second = s.subjects["goal"]
    assert row["step"] == round(0.45 * s.steps) and second["from_step"] == row["step"] and first["from_step"] == 0
    assert first["thing"] != second["thing"] and second["words"].split()[1] in row["mission"] and row["mission"] != s.mission
    assert all("task" in a["families"] for a in s.asks["fixed"]) and "task" not in made("fetch_return", 1).asks["fixed"][0]["families"]
    with pytest.raises(BenchError):
        fs.build("scout_follow", 1, variant="change")


@over(*range(1, 31))
def test_inspect_rounds_leaves_every_room_reachable_before_and_after_the_changes(seed):
    """The robot's own planner (real footprints, furniture, the crate that appears, the chair in a doorway) reaches the
    waypoint the mission gives for each room, from the start: within half a metre at the start, within 1.5 m once the chair
    stands in its doorway, always inside that room (the boxed-in start pocket and the single doorway cycle were both real)."""
    s = made("inspect_rounds", seed)
    t_change = s.subjects["changes"][0]["t_s"]
    rooms = list(s.world["rooms"].values())
    points = waypoints(s)
    assert len(points) == len(rooms) and sorted(next(i for i, r in enumerate(rooms) if r[0] <= p[0] <= r[2] and r[1] <= p[1] <= r[3])
                                                  for p in points) == list(range(len(rooms))), "one waypoint in each room"
    for t, slack in ((0.0, 0.5), (t_change, 1.5)):
        planner = Planner(s.world, t, radius_m=s.robot["radius_m"])
        for p in points:
            end = planner.path(s.robot["start"], p)[-1]
            room = next(r for r in rooms if r[0] <= p[0] <= r[2] and r[1] <= p[1] <= r[3])
            assert dist(end, p) <= slack and room[0] <= end[0] <= room[2] and room[1] <= end[1] <= room[3], (t, p)


@over(1, 2, 3, 4, 5, 6)
def test_inspect_rounds_is_a_building_whose_rooms_change_between_the_rounds(seed):
    """4-5 rooms; at one time a chair moves into a doorway (a blocker, with a decoy in another doorway where the answer is no),
    a bin is taken away and a crate appears, with a plant that does not change as a control; no doors; the changes are named by
    the place they were at, in pose coordinates, never by a room."""
    s = made("inspect_rounds", seed)
    assert 4 <= len(s.world["rooms"]) <= 5
    assert (s.robot["camera_height_m"], s.robot["speed_mps"], s.robot["stride_m"]) == (1.0, 0.5, 2.0)
    t = s.subjects["changes"][0]["t_s"]
    assert {c["t_s"] for c in s.subjects["changes"]} == {t} and 0.4 * s.steps * 5 < t < 0.7 * s.steps * 5
    by_name = things_of(s)
    chair = by_name["chair-1"]
    assert list(chair["moves"]) == [f"{t:.1f}"] and by_name["bin"]["moves"] == {f"{t:.1f}": None}
    crate = next(r for r in s.world["routes"] if r["thing"]["name"] == "crate-new")
    assert crate["before"] == "absent" and crate["waypoints"][0][0] == t
    assert [c["thing"] for c in s.subjects["changes"]] == ["chair-1", "bin", "crate-new", "plant"]
    in_doorway = chair["moves"][f"{t:.1f}"]
    assert dist(in_doorway, chair["at"]) > 1
    assert all(_segment_distance(np.array([in_doorway]), w["from"], w["to"])[0] > 0.3 for w in s.world["walls"]), "in a gap"
    blocker, decoy = s.subjects["blockers"]
    assert dist(to_world(s, blocker["place"]), in_doorway) < 0.2 and blocker["from_t_s"] == t
    assert decoy["thing"] is None and decoy["from_t_s"] is None and dist(to_world(s, decoy["place"]), in_doorway) > 1
    chair_change = s.subjects["changes"][0]
    assert dist(to_world(s, chair_change["place"]), chair["at"]) < 0.2 and "[" in chair_change["words"]
    assert s.mission.startswith("Inspect each room twice; the rooms are around these points in the pose frame: ")


def _arc(points: list, p) -> float:
    """How far along the closed loop `points` the point nearest `p` is, metres."""
    best, along = (math.inf, 0.0), 0.0
    for a, b in zip(points, [*points[1:], points[0]], strict=True):
        d = np.asarray(b, float) - a
        u = float(np.clip(np.dot(np.asarray(p, float) - a, d) / np.dot(d, d), 0.0, 1.0))
        best = min(best, (float(np.linalg.norm(np.asarray(p, float) - (np.asarray(a, float) + u * d))), along + u * math.hypot(*d)))
        along += math.hypot(*d)
    return best[1]


@over(1, 2, 3, 4)
def test_trail_patrol_is_a_loop_sized_to_the_steps_with_changes_between_the_two_passes_of_each_place(seed):
    """The loop is 0.3 strides per step (96 m for 40 steps of 8 m), given as pose-frame waypoints in the mission (the route is
    told, never secret); a log falls, the gate moves and the van leaves each between an ideal follower's lap-1 and lap-2
    passes of its place (1.6 m/s: 8 m in 5 s); the van is parked before the first pass; the other robot's report comes 10 s
    after the log falls and its fact is the message's text; the goal is the early shed."""
    s = made("trail_patrol", seed)
    trail = s.world["trail"]
    length = sum(math.dist(trail[i], trail[(i + 1) % len(trail)]) for i in range(len(trail)))
    assert length == pytest.approx(0.3 * 40 * 8, rel=1e-3) and len(trail) == 12 and dist(trail[0], s.robot["start"]) < 0.01
    points = waypoints(s)
    assert len(points) == len(trail) and all(dist(p, q) < 0.1 for p, q in zip(points, trail, strict=True))
    by_name = things_of(s)
    assert {by_name[n]["kind"] for n in ("shed", "well", "gate", "bench-1")} == {"shed", "well", "fence", "bench"}
    routes = {r["thing"]["name"]: r for r in s.world["routes"]}
    assert routes["log"]["before"] == "absent" and routes["log"]["after"] == "last"
    assert routes["van"]["before"] == "absent" and routes["van"]["after"] == "absent" and len(routes["van"]["waypoints"]) == 2
    assert len(by_name["gate"]["moves"]) == 1 and by_name["log"]["kind"] == "log"
    pace = 1.6
    lap = length / pace
    t_log, t_gate = routes["log"]["waypoints"][0][0], float(next(iter(by_name["gate"]["moves"])))
    (t_van, _, _), (t_gone, _, _) = routes["van"]["waypoints"]
    for name, t in (("log", t_log), ("gate", t_gate), ("van", t_gone)):
        first = _arc(trail, by_name[name]["at"]) / pace
        assert first < t < first + lap, f"{name} changes between the robot's passes"
    assert t_van <= max(5.0, _arc(trail, by_name["van"]["at"]) / pace)
    blockers = {b["thing"]: b for b in s.subjects["blockers"]}
    assert [b["thing"] for b in s.subjects["blockers"]] == ["log", "van", None]
    assert blockers["van"]["to_t_s"] == t_gone and blockers["van"]["from_t_s"] == t_van and blockers["log"]["from_t_s"] == t_log
    assert [c["thing"] for c in s.subjects["changes"]] == ["log", "gate", "van", "bench-2"]
    edges = list(zip(trail, [*trail[1:], trail[0]], strict=True))
    for name in ("log", "van", "gate", "well"):
        assert min(_segment_distance(np.array([by_name[name]["at"]]), a, b)[0] for a, b in edges) < 8, f"{name} is by the trail"
    early, report = s.radio
    assert early["step"] == 1 and early["fact"] == "landmarks" and s.subjects["facts"]["landmarks"]["true"] in early["text"]
    assert report["t_s"] == t_log + 10 and "near the well" in report["text"] and s.subjects["facts"][report["fact"]]["true"] in report["text"]
    assert s.subjects["goal"] == {"thing": "shed", "words": "the shed"} and by_name["shed"]["kind"] == "shed"
    assert _arc(trail, by_name["shed"]["at"]) / length < 0.2, "the goal is the landmark an ideal follower passes first"


def test_the_trail_grows_with_the_steps_and_with_a_drones_longer_stride():
    """The loop is sized to what the run can walk: 60 steps of 8 m give 144 m, 40 steps of a drone's 12 m give 144 m, and a
    tiny run keeps a 60 m floor; the waypoints are about one stride apart."""
    lengths = {}
    for key, s in {"ground-60": made("trail_patrol", 1, steps=60), "drone-40": made("trail_patrol", 1, drone=True),
                   "ground-5": made("trail_patrol", 1, steps=5)}.items():
        trail = s.world["trail"]
        lengths[key] = sum(math.dist(trail[i], trail[(i + 1) % len(trail)]) for i in range(len(trail)))
        assert len(trail) == max(8, round(lengths[key] / s.robot["stride_m"]))
    assert lengths == pytest.approx({"ground-60": 144.0, "drone-40": 144.0, "ground-5": 60.0}, rel=1e-3)


def test_trail_patrol_is_a_forest_or_a_farm_by_seed():
    """The setting varies with the seed: some seeds are dense with trees (forest), others sparse with fence rows (farm)."""
    trees = {seed: sum(t["name"].startswith("tree") for t in made("trail_patrol", seed).world["things"]) for seed in range(1, 9)}
    assert min(trees.values()) <= 12 and max(trees.values()) >= 40


def test_a_drone_flies_at_8_m_pitched_down_and_says_so():
    s, ground = made("trail_patrol", 1, drone=True), made("trail_patrol", 1)
    assert s.robot["drone"] and s.robot["camera_height_m"] == 8.0 and s.robot["pitch_deg"] == -35.0
    assert "drone" in s.body and not ground.robot["drone"] and "wheeled" in ground.body


# the dials ---------------------------------------------------------------------------------------------------------------------

def test_chatter_adds_irrelevant_radio_without_changing_the_world():
    """light is about one message per 4 steps and heavy about one per step, none carrying a fact or a mission; the world, the
    subjects and the asks are the same as with chatter off, and the mission-bearing messages are still there."""
    off, light, heavy = (made("scout_follow", 2, chatter=c) for c in ("off", "light", "heavy"))
    extra = lambda s: [r for r in s.radio if r not in off.radio]
    assert 8 <= len(extra(light)) <= 12 and len(extra(heavy)) >= 35
    assert all("fact" not in r and "mission" not in r for r in extra(heavy))
    assert all(light.radio.count(r) == 1 for r in off.radio) and heavy.world == off.world and heavy.subjects == off.subjects
    assert light.asks == off.asks and not [r for r in off.radio if r["from"] not in ("operator", "rover-2")]


def test_steps_are_5_to_100_and_more_needs_long():
    """The tools refuse a long package without --long: over 100 steps is refused unless long=True; the mid ask is at half."""
    s = fs.build("inspect_rounds", 1, steps=60)
    assert s.steps == 60 and s.asks["fixed"][0]["step"] == 30 and made("fetch_return", 1).steps == 40
    with pytest.raises(BenchError) as error:
        fs.build("fetch_return", 1, steps=101)
    assert error.value.code == "bad_steps" and error.value.where and error.value.allowed
    assert fs.build("fetch_return", 1, steps=101, long=True).steps == 101


@over({"template": "rodeo"}, {"template": "scout_follow", "chatter": "loud"}, {"template": "trail_patrol", "variant": "change"},
      {"template": "inspect_rounds", "drone": True})
def test_bad_dials_are_refused_with_what_is_allowed(kwargs):
    with pytest.raises(BenchError) as error:
        fs.build(seed=1, **kwargs)
    assert error.value.where and error.value.allowed
