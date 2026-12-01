"""Model-free: the field simulator (FIELD-MISSIONS.md §6) keeps its contracts on tiny inline scenarios: the pose frame, the
planner's clearances, occlusion, words that fade with range, honest odometry, movers on routes, deterministic seeds.

    uv run --group e2e --group dev pytest e2e/test_field_sim.py -q"""
from __future__ import annotations

import math
from dataclasses import asdict
from datetime import UTC, datetime
from itertools import pairwise

import numpy as np
import pytest

pytest.importorskip("mujoco")

from loci_bench import stamps
from loci_bench.errors import BenchError
from loci_bench.field_kinds import Thing
from loci_bench.field_nav import Planner
from loci_bench.field_perception import CLEAN, Flaws, _detect, looks
from loci_bench.field_sim import FieldSim
from loci_bench.field_types import Scenario
from loci_bench.field_world import CAMERA, Shot, World

BOUNDS = [-10, -30, 60, 30]
RADIUS = 0.35
ANCHOR = "2026-10-18T09:30:00Z"       # a fixed anchor keeps `time` reproducible


def scenario(things=(), routes=(), walls=(), start=(0.0, 0.0), heading=0.0, bounds=BOUNDS, **robot) -> Scenario:
    body = {"start": list(start), "heading_deg": heading, "camera_height_m": 1.0, "speed_mps": 1.0, "stride_m": 4.0, "drone": False,
            "radius_m": RADIUS, "pitch_deg": -5.0} | robot
    world = {"bounds": bounds, "ground": "grass", "things": list(things), "routes": list(routes), "walls": list(walls)}
    return Scenario("tiny", 1, 20, "find it", "a wheeled robot", body, world)


def thing(name, kind, at, **more) -> dict:
    return {"name": name, "kind": kind, "at": list(at), **more}


def play(sc: Scenario, actions=(), **options) -> list:
    """The observations of a run, one world at a time (two live worlds in a process can disturb each other's renders)."""
    sim = FieldSim(sc, **options)
    try:
        return [sim.start(), *[sim.act(a) for a in actions]]
    finally:
        sim.close()


def edge_distance(p, a, b) -> float:
    a, b, p = (np.asarray(v, float) for v in (a, b, p))
    u = np.clip(np.dot(p - a, b - a) / np.dot(b - a, b - a), 0.0, 1.0)
    return float(np.linalg.norm(p - (a + u * (b - a))))


def clearance(p, corners) -> float:
    """How far a point is from a convex polygon given by its corners in order (0 inside)."""
    sides = [(b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0]) for a, b in zip(corners, np.roll(corners, -1, axis=0), strict=True)]
    if all(s >= 0 for s in sides) or all(s <= 0 for s in sides):
        return 0.0
    return min(edge_distance(p, a, b) for a, b in zip(corners, np.roll(corners, -1, axis=0), strict=True))


def test_the_pose_frame_starts_at_the_robot_and_faces_its_heading():
    """Pose frame: a go to [4, 0] from a start facing north moves 4 m north, the true pose reads x=4, y=0, heading 0, and a
    thing 20 m north and 3 m west of the start is at [20, 3] (y is to the robot's left)."""
    sc = scenario([thing("mark", "crate", (7, 25))], start=(10, 5), heading=90.0)
    first, then = play(sc, [{"go": [4, 0]}])
    assert first.truth["pose"] == {"x": 0.0, "y": 0.0, "z": 1.0, "heading_deg": 0.0}
    assert then.truth["pose"]["x"] == pytest.approx(4.0, abs=0.01) and then.truth["pose"]["y"] == pytest.approx(0.0, abs=0.01)
    assert then.truth["pose"]["heading_deg"] == pytest.approx(0.0, abs=0.01)
    assert then.truth["things"]["mark"][:2] == pytest.approx([20.0, 3.0], abs=0.01)
    assert first.truth["things"]["mark"][:2] == pytest.approx([20.0, 3.0], abs=0.01)
    assert then.moved == "went 4.0 m toward [4.0, 0.0]"


def test_the_camera_looks_along_the_heading_tilted_by_the_pitch_and_the_pose_says_so():
    """position_m is the camera centre and rotation maps camera axes (x right, y down, z forward) into the pose frame: after a
    turn of 90 degrees the optical axis points left (+y) and 5 degrees down, and the image's right is the robot's +x."""
    _, turned = play(scenario(), [{"turn": 90}])
    r = np.array(turned.rotation)
    assert r @ [0, 0, 1] == pytest.approx([0.0, math.cos(math.radians(5)), -math.sin(math.radians(5))], abs=1e-4)
    assert r @ [1, 0, 0] == pytest.approx([1.0, 0.0, 0.0], abs=1e-4)
    assert turned.position_m == [0.0, 0.0, 1.0]
    assert turned.camera == {"width": 512.0, "height": 384.0, "fx": 384.0, "fy": 384.0, "cx": 256.0, "cy": 192.0}


def test_the_default_world_stays_800_by_600():
    """Existing scenes are unchanged: a World with no size renders at 800 x 600 with the module's camera."""
    world = World([Thing("c", "crate", (4.0, 0.0))])
    try:
        shot = world.shoot((0.0, 0.0, 1.0), (4.0, 0.0, 0.3))
    finally:
        world.close()
    assert shot.rgb.shape == (600, 800, 3) and world.camera == CAMERA


def test_a_go_never_crosses_an_inflated_footprint_or_a_wall():
    """Walking round a building and a wall to a goal behind them keeps every step's chord clear of the building's footprint
    and the wall (within the grid's slack), and arrives."""
    building = thing("hall", "building", (15, 0))
    wall = {"from": [30, -12], "to": [30, 6], "height_m": 2.5, "thick_m": 0.15}
    sc = scenario([building], walls=[wall], stride_m=1.0)
    corners = Thing.from_spec(building).footprint()[0]
    sim = FieldSim(sc)
    try:
        previous = sim.start().truth["pose"]
        for _ in range(80):
            now = sim.act({"go": [45, 0]}).truth["pose"]
            for u in np.linspace(0, 1, 21):
                p = (previous["x"] + u * (now["x"] - previous["x"]), previous["y"] + u * (now["y"] - previous["y"]))
                assert clearance(p, corners) >= RADIUS - 0.06
                assert edge_distance(p, wall["from"], wall["to"]) >= 0.075 + RADIUS - 0.06
            previous = now
            if math.dist((now["x"], now["y"]), (45, 0)) < 0.5:
                break
    finally:
        sim.close()
    assert math.dist((previous["x"], previous["y"]), (45, 0)) < 0.5


def test_a_planned_path_keeps_the_robots_radius_from_everything():
    """The planner's polyline round a building and through a gap in a wall stays at least the radius (less the grid's 0.05 m
    slack) from the footprint and the wall; a drone flies straight over them."""
    building = thing("hall", "building", (15, 0))
    walls = [{"from": [30, -20], "to": [30, -2], "thick_m": 0.15}, {"from": [30, 2], "to": [30, 20], "thick_m": 0.15}]
    spec = scenario([building], walls=walls).world
    path = Planner(spec, 0.0, radius_m=RADIUS).path((0, 0), (45, 0.5))
    corners = Thing.from_spec(building).footprint()[0]
    assert path[0] == [0, 0] and path[-1] == [45, 0.5] and len(path) > 2
    for p, q in pairwise(path):
        for u in np.linspace(0, 1, 60):
            point = (p[0] + u * (q[0] - p[0]), p[1] + u * (q[1] - p[1]))
            assert clearance(point, corners) >= RADIUS - 0.05
            assert all(edge_distance(point, w["from"], w["to"]) >= 0.075 + RADIUS - 0.05 for w in walls)
    assert Planner(spec, 0.0, drone=True).path((0, 0), (45, 0.5)) == [[0, 0], [45, 0.5]]


def test_the_planner_sees_things_where_they_stand_at_the_time():
    """A van that parks across the way at t=100 turns a straight path into a detour; a doorway closed by a wall piece is
    unreachable beyond it (raises, or with `partial` goes as far as it can)."""
    van = thing("van", "van", (50, 50), moves={"100.0": [20, 0]})
    open_field = scenario([van]).world
    assert Planner(open_field, 0.0).path((0, 0), (40, 0)) == [[0, 0], [40, 0]]
    detour = Planner(open_field, 100.0).path((0, 0), (40, 0))
    assert len(detour) > 2 and max(abs(p[1]) for p in detour) > 1.0
    shut = Planner(scenario(walls=[{"from": [10, -30], "to": [10, 30]}]).world, 0.0)
    with pytest.raises(BenchError) as raised:
        shut.path((0, 0), (20, 0))
    assert raised.value.code == "unreachable"
    near = shut.path((0, 0), (20, 0), partial=True)
    assert 0 < near[-1][0] < 10


def test_a_thing_on_a_route_blocks_the_planner_while_it_is_there_but_a_person_does_not():
    """A log that falls at t=100 and a van that parks from t=20 to t=60 are obstacles exactly while they are there, where
    their waypoints put them; a person standing on the straight line is walked through (people move on)."""
    log = {"thing": thing("log", "log", (20, 0), yaw_deg=90.0), "waypoints": [[100, 20, 0]], "before": "absent", "after": "last"}
    van = {"thing": thing("van", "van", (20, 0), yaw_deg=90.0), "waypoints": [[20, 20, 0], [60, 20, 0]], "before": "absent", "after": "absent"}
    walker = {"thing": thing("walker", "person", (20, 0), colour="red/black/"), "waypoints": [[0, 20, 0], [200, 20, 0]],
              "before": "first", "after": "last"}
    straight = [[0, 0], [40, 0]]
    only = lambda route, t: Planner(scenario(routes=[route]).world, t).path((0, 0), (40, 0))
    assert only(log, 99.0) == straight and only(log, 100.0) != straight and only(log, 500.0) != straight
    assert only(van, 19.0) == straight and only(van, 20.0) != straight and only(van, 60.0) != straight and only(van, 61.0) == straight
    assert only(walker, 50.0) == straight
    assert max(abs(p[1]) for p in only(log, 100.0)) > 2.5, "the log is 5 m long across the path: a detour round its end"


def test_a_thing_hidden_behind_a_building_or_a_wall_is_not_detected():
    """Occlusion is the renderer's: a crate straight behind a building (or behind a free-standing wall) is not in the detector's
    list or `shown`, while a crate beside it, in the open, is; and a wall is never a detection."""
    open_crate = thing("open", "crate", (16, 9), colour="blue")
    behind_building = {"things": [thing("hall", "building", (20, 0)), thing("hidden", "crate", (32, 0), colour="red"), open_crate]}
    behind_wall = {"walls": [{"from": [6, -2], "to": [6, 2]}], "things": [thing("hidden", "crate", (14, 0), colour="red"), open_crate]}
    for world in (behind_building, behind_wall):
        first = play(scenario(**world), flaws=CLEAN)[0]
        assert "open" in first.truth["shown"] and "hidden" not in first.truth["shown"]
        assert "hidden" not in first.truth["det"].values()
        assert {d["kind"] for d in first.seen} <= {"crate", "building"}


def test_words_fade_with_range_and_a_few_are_wrong_by_a_near_colour():
    """Appendix A: a person's top, trousers and cap show within 8 m, the top alone to 20 m, nothing beyond; other kinds' colour
    and kind to 20 m; a colour beyond 8 m is wrong about 5% of the time and never within 8 m, and wrong means the colour a
    detector mistakes it for (red reads orange), so a lookalike colour is a credible slip."""
    rng = np.random.default_rng(5)
    assert all(looks("person", "red/black/white", 5.0, rng) == "red top, black trousers, white cap" for _ in range(100))
    assert looks("person", "red/black/", 5.0, rng) == "red top, black trousers, no cap"
    mid = [looks("person", "red/black/white", 12.0, rng) for _ in range(2000)]
    assert 0.9 < mid.count("red top") / len(mid) < 0.99 and set(mid) == {"red top", "orange top"}
    assert looks("person", "red/black/white", 25.0, rng) == ""
    assert looks("crate", "blue", 6.0, rng) == "blue crate" and looks("crate", "blue", 25.0, rng) == ""
    assert looks("tree", None, 6.0, rng) == ""
    crates = {looks("crate", "red", 12.0, rng) for _ in range(2000)}
    assert crates == {"red crate", "orange crate"}


def test_a_person_shows_its_outfit_near_and_only_its_kind_far():
    """Through the sim: a person 5 m away is reported with the full outfit, one 25 m away with the kind and no words, and both
    carry the stated range noise sigma (5% plus 0.2 m) and a left-positive bearing."""
    near, far = thing("near", "person", (5, 1.5), colour="red/black/white"), thing("far", "person", (25, -4), colour="green/black/")
    [obs] = play(scenario([near, far]), flaws=CLEAN)[:1]
    by = {obs.truth["det"][d["id"]]: d for d in obs.seen}
    assert by["near"]["kind"] == "person" and by["near"]["looks"] == "red top, black trousers, white cap"
    assert by["far"]["kind"] == "person" and by["far"]["looks"] == ""
    assert by["near"]["bearing_deg"] > 0 > by["far"]["bearing_deg"]
    assert by["near"]["range_sigma_m"] == pytest.approx(0.05 * 5.2 + 0.2, abs=0.1)
    assert abs(by["near"]["range_m"] - math.hypot(5, 1.5)) < 5 * by["near"]["range_sigma_m"]
    assert all(len(d["box"]) == 4 and all(isinstance(v, int) for v in d["box"]) for d in obs.seen)


def test_a_sighting_identifies_with_the_right_words_and_knows_with_the_full_close_range_ones():
    """Shown is not identified, identified is not known: a person at 5 m (full outfit) is identified and known; the same kind of
    person at 12 m ("red top" only, right for that range) is identified but not known, the cap that tells the target from its
    lookalike is missing; at 25 m (no words) shown only; a crate with its colour is identified and known; a thing with no colour
    (a shed) has no words to give, so any sighting identifies and knows it."""
    things = [thing("near", "person", (5, 2.0), colour="red/black/white"), thing("mid", "person", (12, -2.0), colour="red/black/white"),
              thing("far", "person", (25, 4.0), colour="red/black/white"), thing("crate", "crate", (8, -2.5), colour="blue"),
              thing("shed", "shed", (12, 5.0))]
    [obs] = play(scenario(things), flaws=CLEAN)[:1]
    assert set(obs.truth["shown"]) == {"near", "mid", "far", "crate", "shed"}
    assert set(obs.truth["identified"]) == {"near", "mid", "crate", "shed"}
    assert set(obs.truth["known"]) == {"near", "crate", "shed"}


def test_a_wrong_colour_word_identifies_nothing():
    """Twelve people 12 m out each say "red top"; the detector gets the colour wrong for some (5%, seeded: one here): exactly those whose
    words say "red top" are identified (a wrong colour is not an identification), none is known (the cap is out of range)."""
    people = [thing(f"p{i}", "person", (12, -6 + i), colour="red/black/white") for i in range(12)]
    [obs] = play(scenario(people, bounds=[-10, -30, 60, 30]), flaws=CLEAN)[:1]
    said = {obs.truth["det"][d["id"]]: d["looks"] for d in obs.seen}
    assert {"red top", "orange top"} <= set(said.values())          # the seed gives both right and wrong words
    assert set(obs.truth["identified"]) == {name for name, looks in said.items() if looks == "red top"}
    assert obs.truth["known"] == []


def test_a_drone_judges_words_by_ground_distance_and_reports_slant_range_and_the_true_azimuth():
    """A drone 8 m up, camera pitched 35 degrees down, sees a person 5 m ahead and 2 m left: the words use the 5.4 m ground
    distance (full outfit; by the 9.4 m slant they would be the top alone), range_m is the 9.4 m slant, and bearing_deg is the
    ray's true azimuth, atan(2 / 5) = 21.8 degrees left (ignoring the pitch it would read about 13.8)."""
    sc = scenario([thing("walker", "person", (5, 2), colour="red/black/white")], drone=True, camera_height_m=8.0, pitch_deg=-35.0)
    [obs] = play(sc, flaws=CLEAN)[:1]
    [seen] = obs.seen
    assert seen["looks"] == "red top, black trousers, white cap" and obs.truth["identified"] == obs.truth["known"] == ["walker"]
    assert seen["bearing_deg"] == pytest.approx(21.8, abs=1.5)
    assert seen["range_m"] == pytest.approx(math.sqrt(5**2 + 2**2 + 7.1**2), abs=5 * seen["range_sigma_m"])


def test_the_detector_misses_what_its_flaws_say_and_nothing_with_none():
    """The simulator's detector is the scripted agent's eyes (the session writes its output to truth.jsonl; a packet has no
    detections). With the default flaws it misses 5% (22 crates in view: it misses at least one with this seed); with CLEAN, none."""
    crates = [thing(f"c{i}", "crate", (8 + 3 * (i // 11), -4 + 0.8 * (i % 11) + 0.4 * (i // 11)), colour="blue") for i in range(22)]
    flawed, clean = (play(scenario(crates, bounds=BOUNDS), **options)[0].truth["shown"] for options in ({}, {"flaws": CLEAN}))
    assert len(clean) == 22 and set(flawed) < set(clean)


def test_a_go_to_the_middle_of_a_thing_stops_short_and_says_something_stands_there():
    """Going to a building's centre (or to a crate's own coordinates) cannot be done: the robot goes as near as it can, stays out
    of the footprint and the last move says how far short it stopped and why, not 'blocked'."""
    hall = thing("hall", "building", (15, 0))
    sim = FieldSim(scenario([hall], stride_m=6.0))
    try:
        sim.start()
        moves = [sim.act({"go": [15, 0]}) for _ in range(5)]
        assert moves[0].moved.startswith("went") and moves[-1].moved.endswith("short of [15.0, 0.0]: something stands there")
        pose = moves[-1].truth["pose"]
        assert RADIUS - 0.05 <= clearance((pose["x"], pose["y"]), Thing.from_spec(hall).footprint()[0]) < 1.0
    finally:
        sim.close()
    [crate] = play(scenario([thing("c", "crate", (8, 0), colour="red")], stride_m=12.0), [{"go": [8, 0]}])[1:]
    gap = float(crate.moved.split()[1])
    assert crate.moved.startswith("stopped ") and 0.5 <= gap <= 1.0 and crate.moved.endswith("short of [8.0, 0.0]: something stands there")


def test_a_goal_walled_off_says_blocked_and_one_outside_the_area_says_so():
    """A goal inside a closed ring of walls is reached as far as the robot can and the move reads 'blocked after ...'; a goal
    beyond the bounds, with the rest of the way walked, reads 'the area ends there'."""
    ring = [{"from": [28, -4], "to": [28, 4]}, {"from": [28, 4], "to": [36, 4]}, {"from": [36, 4], "to": [36, -4]}, {"from": [36, -4], "to": [28, -4]}]
    sim = FieldSim(scenario(walls=ring, stride_m=8.0))
    try:
        sim.start()
        moves = [sim.act({"go": [32, 0]}) for _ in range(6)]
        pose = moves[-1].truth["pose"]
        assert moves[-1].moved.startswith("blocked after") and not (28 < pose["x"] < 36 and -4 < pose["y"] < 4)
    finally:
        sim.close()
    edge = play(scenario(start=(58.0, 0.0)), [{"go": [100, 0]}])[1]
    assert edge.moved == "stopped 98.0 m short of [100.0, 0.0]: the area ends there"      # 58 + 100 east, the bounds end at 60


def test_walked_m_is_the_distance_along_the_path_not_the_chord():
    """A wall to go round makes the first 16 m stride bend at the wall's end: the truth row's walked_m is 16.0 (what `moved`
    reports) while the pose moved less than 15 m in a straight line; a turn walks nothing."""
    wall = {"from": [10, -30], "to": [10, 5], "thick_m": 0.15}
    start, bent, turned = play(scenario(walls=[wall], stride_m=16.0), [{"go": [20, 0]}, {"turn": 30}])
    assert start.truth["walked_m"] == 0.0 and bent.truth["walked_m"] == 16.0 and turned.truth["walked_m"] == 0.0
    assert math.hypot(bent.truth["pose"]["x"], bent.truth["pose"]["y"]) < 15.0 and bent.moved == "went 16.0 m toward [20.0, 0.0]"


def test_a_robot_put_down_inside_a_margin_steps_out_without_crossing_the_thing():
    """A crate that appears 0.2 m from the robot leaves it inside the planner's margin: its path to a goal on the far side steps
    out first and goes round, never through the crate's box (an old rule freed a disc round the robot, through the crate)."""
    crate = thing("c", "crate", (5, 0))
    path = Planner(scenario([crate], start=(5.5, 0.0)).world, 0.0, radius_m=RADIUS).path((5.5, 0), (0, 0))
    corners = Thing.from_spec(crate).footprint()[0]
    assert path[-1] == [0, 0] and len(path) > 2
    for p, q in pairwise(path):
        assert all(clearance((p[0] + u * (q[0] - p[0]), p[1] + u * (q[1] - p[1])), corners) > 0 for u in np.linspace(0, 1, 40))


def test_a_go_takes_distance_over_speed_plus_a_second_and_other_actions_their_time():
    """Time: go 4 m at 2 m/s is 3 s; turn and look are 1 s; wait is what it says; the clock and the ISO time agree (the time is the
    anchor plus the mission seconds)."""
    obs = play(scenario(speed_mps=2.0), [{"go": [4, 0]}, {"turn": 45}, {"look": [8, 4]}, {"wait": 10}], anchor=ANCHOR)
    assert [o.t_s for o in obs] == [0.0, 3.0, 4.0, 5.0, 15.0]
    assert [o.time for o in obs] == ["2026-10-18T09:30:00Z", "2026-10-18T09:30:03Z", "2026-10-18T09:30:04Z", "2026-10-18T09:30:05Z",
                                     "2026-10-18T09:30:15Z"]
    assert obs[2].moved == "turned 45.0 degrees" and obs[3].moved.startswith("turned 0.0 degrees")


def test_without_an_anchor_the_world_is_happening_now_not_in_the_past():
    """A live agent copies the packet time into `remember` and recalls without `as_of`, which loci reads at the wall clock: a world
    that started days ago would look days old. So with no anchor, mission second 0 is the wall clock to the second, and time moves
    with the mission seconds."""
    before = datetime.now(UTC).replace(microsecond=0)
    obs = play(scenario(speed_mps=2.0), [{"wait": 30}])
    after = datetime.now(UTC)
    first, last = (stamps.moment(o.time, "time") for o in obs)
    assert before <= first <= after and (last - first).total_seconds() == 30.0


def test_a_bad_action_raises_with_the_examples_and_does_not_advance():
    """Bad actions raise BenchError(where='action') listing valid ones, and leave the mission where it was."""
    sim = FieldSim(scenario())
    try:
        sim.start()
        for bad in ({}, "go", {"go": [1]}, {"go": ["a", 2]}, {"fly": 1}, {"wait": 0}, {"wait": 61}, {"turn": True}, {"go": [1, 2], "turn": 3}):
            with pytest.raises(BenchError) as raised:
                sim.act(bad)
            assert raised.value.where == "action" and raised.value.code == "bad_action" and len(raised.value.allowed) == 4
        assert sim.act({"wait": 1}).step == 1
    finally:
        sim.close()


def test_a_mover_on_a_route_is_at_its_waypoint_at_the_waypoint_time():
    """Routes: at each waypoint's time the truth row is at the waypoint (in the pose frame), between them on the line, and a
    mover absent before its first waypoint is None until then (and, absent after its last, again once it has left)."""
    walker = {"thing": thing("walker", "person", (30, 8), colour="red/black/white"), "waypoints": [[0, 30, 8], [60, 12, 8], [120, 12, -8]],
              "before": "first", "after": "last"}
    late = {"thing": thing("late", "person", (40, 0), colour="blue/black/"), "waypoints": [[50, 40, 0], [100, 40, 5]], "before": "absent", "after": "absent"}
    appears = {"thing": thing("fallen", "log", (40, -5), yaw_deg=90.0), "waypoints": [[45, 40, -5]], "before": "absent", "after": "last"}
    obs = play(scenario(routes=[walker, late, appears], start=(2, 1), bounds=[-10, -30, 60, 30]), [{"wait": 30}, {"wait": 30}, {"wait": 60}], flaws=CLEAN)
    rows = [o.truth["things"] for o in obs]
    assert [o.t_s for o in obs] == [0.0, 30.0, 60.0, 120.0]
    assert rows[0]["walker"][:2] == pytest.approx([28.0, 7.0], abs=0.01)
    assert rows[1]["walker"][:2] == pytest.approx([19.0, 7.0], abs=0.01)
    assert rows[2]["walker"][:2] == pytest.approx([10.0, 7.0], abs=0.01)
    assert rows[3]["walker"][:2] == pytest.approx([10.0, -9.0], abs=0.01)
    assert rows[0]["late"] is None and rows[1]["late"] is None and rows[2]["late"][:2] == pytest.approx([38.0, 0.0], abs=0.01)
    assert rows[3]["late"] is None
    assert rows[0]["fallen"] is None and rows[1]["fallen"] is None      # a single waypoint, absent before: it appears and stays
    assert rows[2]["fallen"][:2] == pytest.approx([38.0, -6.0], abs=0.01) and rows[3]["fallen"][:2] == pytest.approx([38.0, -6.0], abs=0.01)


def test_the_same_seed_and_actions_give_identical_observations():
    """Pairing across arms depends on it: the same scenario, seed and actions give byte-identical observations (photos
    included, drift and detector noise too); another seed gives different readings."""
    sc = scenario([thing("hall", "building", (22, 5)), thing("crate", "crate", (10, -3), colour="red"),
                   thing("walker", "person", (14, 3), colour="red/black/white")])
    actions = [{"go": [12, 0]}, {"turn": 40}, {"go": [20, 6]}, {"wait": 3}]
    a, b, other = (play(sc, actions, drift=0.05, seed=s, anchor=ANCHOR) for s in (3, 3, 4))
    assert [asdict(o) for o in a] == [asdict(o) for o in b]
    assert [o.pose for o in a] != [o.pose for o in other] or [o.seen for o in a] != [o.seen for o in other]
    assert len({o.png for o in a}) == len(a)


def test_odometry_is_exact_without_drift_and_honest_with_it():
    """drift 0: the pose is the truth. drift 0.1 m per m: the pose is off the truth after walking, by less than 5 sigma, and
    sigma_m (at least 0.05) says it."""
    walk = [{"go": [4, 0]}] * 4
    exact = play(scenario(), walk, drift=0.0)[-1]
    assert {k: exact.pose[k] for k in ("x", "y")} == pytest.approx({k: exact.truth["pose"][k] for k in ("x", "y")}, abs=0.01) and exact.pose["sigma_m"] == 0.05
    off = play(scenario(), walk, drift=0.1)[-1]
    error = math.hypot(off.pose["x"] - off.truth["pose"]["x"], off.pose["y"] - off.truth["pose"]["y"])
    assert 0 < error < 5 * math.sqrt(2) * off.pose["sigma_m"] and off.pose["sigma_m"] > 0.05
    assert off.position_m[:2] == [off.pose["x"], off.pose["y"]]


def test_the_detector_minimum_scales_with_the_image_area():
    """A 100-pixel thing is too small to report at 800 x 600 (the minimum there is 150) and reported at 512 x 384, where the
    same share of the picture is 61 pixels' worth."""
    def shot(height, width):
        owner = np.full((height, width), -1)
        owner[10:20, 10:20] = 0
        return Shot(np.zeros((height, width, 3), np.uint8), np.ones((height, width), np.float32), owner, np.zeros(3), np.eye(3), ["tree"], ["t"])
    found = lambda s: _detect(s, np.random.default_rng(1), Flaws())
    assert found(shot(600, 800)) == [] and [name for _, name in found(shot(384, 512))] == ["t"]


def test_a_sliver_detection_still_gives_a_box_a_record_accepts():
    """A detector box narrower than a pixel must not round its two edges together: the observation record refuses
    u0 == u1 (the oracle gate's inspect_rounds seed 1 was refused at a step for exactly that), and it must stay inside
    the image. Regression: rounding each edge gave [10, 5, 10, 9]."""
    from loci_bench.field_perception import _pixels

    camera = {"width": 512, "height": 384}
    assert _pixels([10.2, 5.0, 10.4, 9.0], camera) == (10, 5, 11, 9)
    assert _pixels([511.6, 0.2, 512.0, 0.3], camera) == (511, 0, 512, 1)
