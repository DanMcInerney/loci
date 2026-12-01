"""Placement (BUILD-PLAN §2.2): resolving offsets and GPS, fusing by precision, telling a move from noise, tracking mobile things.

Expected numbers are worked by hand from the rule text, not read back from the code. The first look of a world with no pose is the
origin of the map, so a test of a look kept in its own view frame starts with one."""
from __future__ import annotations

import math

import pytest
from beliefs_kit import T0, World, ask, beliefs, detail

from loci import claims, placement

MUG, DOOR, PERSON, SPILL = "mug-1a2b", "door-3f2a", "person-0aaa", "spill-5e6f"


def started() -> World:
    """A world whose first look (no pose) is already the origin: the looks that follow it with no pose have none."""
    world = World()
    world.run(T0 - 60, note="start")
    return world


def where(world: World, ref: str = MUG, now: float | None = None, **options) -> dict:
    return detail(beliefs(world, now if now is not None else T0 + 10_000, **options), ref)["position"]


# --- absurd numbers in an old record -------------------------------------------------------------------------------------------------

def test_a_doubt_past_any_limit_fuses_to_a_finite_ceiling_and_never_divides_by_zero_or_overflows():
    """The schemas bound sigma_m and the offsets now, but a record written before can hold sigma_m 1e160 (its variance is infinite) or
    ahead_m 2e155 (squaring its doubt overflows). Both fuse: equal absurd doubts weigh equally, and the doubt reported is finite."""
    world = World()
    world.see(T0, MUG, "mug", 1.0, sigma=1e160)
    world.see(T0 + 60, MUG, None, 1.5, sigma=1e160)
    position = where(world)
    assert position["x"] == pytest.approx(1.25) and position["estimates"] == 2
    assert position["sigma_m"] == pytest.approx(math.sqrt(1e30 / 2), rel=1e-6) and math.isfinite(position["within_m"])
    far = World()
    for index in range(2):
        far.run(T0 + index, pose={"x": 0, "y": 0, "yaw_deg": 0}, seen=[{"id": MUG, "kind": "mug", "at": {"ahead_m": 2e155}}])
    assert where(far)["estimates"] == 2 and math.isfinite(where(far)["sigma_m"])


# --- offsets ---------------------------------------------------------------------------------------------------------------------

def test_a_relative_position_is_rotated_by_the_heading_with_left_positive():
    """Heading 90 turns `ahead` into +y and `left` into -x: a mug 2 m ahead and 1 m left of a pose at (10, 20) is at (9, 22).
    Fails if left were taken as +y, or the heading as clockwise."""
    world = World()
    world.run(T0, pose={"x": 10, "y": 20, "yaw_deg": 90, "sigma_m": 0}, seen=[{"id": MUG, "kind": "mug", "at": {"ahead_m": 2, "left_m": 1, "sigma_m": 0.1}}])
    position = where(world)
    assert (position["x"], position["y"]) == pytest.approx((9.0, 22.0), abs=1e-3)


def test_a_relative_position_with_only_up_stays_at_the_pose_and_takes_its_height():
    world = World()
    world.run(T0, pose={"x": 1, "y": 2, "z": 1.0, "yaw_deg": 0}, seen=[{"id": MUG, "kind": "mug", "at": {"up_m": 0.5, "sigma_m": 0.1}}])
    position = where(world)
    assert (position["x"], position["y"], position["z"]) == pytest.approx((1.0, 2.0, 1.5), abs=1e-3)
    world = World()
    world.run(T0, pose={"x": 1, "y": 2, "yaw_deg": 0}, seen=[{"id": MUG, "kind": "mug", "at": {"ahead_m": 1, "sigma_m": 0.1}}])
    assert "z" not in where(world)                               # no up_m: the height is unknown, not 0


def test_the_doubt_of_a_relative_position_adds_the_said_pose_and_heading_doubts_in_quadrature():
    """sigma^2 = said^2 + pose^2 + (dist sin(heading sigma))^2 = 0.3^2 + 0.4^2 + (10 sin 10 deg)^2 = 3.2654; sigma = 1.8071."""
    world = World()
    world.run(T0, pose={"x": 0, "y": 0, "yaw_deg": 0, "sigma_m": 0.4, "yaw_sigma_deg": 10},
              seen=[{"id": MUG, "kind": "mug", "at": {"ahead_m": 10, "sigma_m": 0.3}}])
    assert where(world)["sigma_m"] == pytest.approx(1.8071, abs=1e-3)


def test_a_missing_sigma_defaults_to_one_metre_plus_a_tenth_of_the_distance():
    """Absolute: 1 m. Relative at 3 m ahead and 4 m left (5 m away): 1 + 0.5 = 1.5 m."""
    world = World()
    world.run(T0, pose={"x": 0, "y": 0, "yaw_deg": 0}, seen=[{"id": MUG, "kind": "mug", "at": {"ahead_m": 3, "left_m": 4}},
                                                               {"id": DOOR, "kind": "door", "at": {"x": 7, "y": 7}}])
    assert where(world)["sigma_m"] == pytest.approx(1.5, abs=1e-3)
    assert where(world, DOOR)["sigma_m"] == pytest.approx(1.0, abs=1e-3)
    assert where(world)["within_m"] == pytest.approx(placement.R95 * 1.5, abs=1e-3)


def test_a_relative_position_with_no_heading_is_placed_in_the_view_frame_of_its_run():
    """No heading to turn by (a pose without one, or no pose at all): the offset stays in the run's own view frame, the viewer at its
    origin facing +x, so x is ahead_m, y is left_m and z is up_m. The doubt is the said one, else 1 m plus a tenth of the distance;
    the pose's own doubt does not enter, as the pose is not used."""
    world = World()
    run = world.run(T0, pose={"x": 5, "y": 5, "sigma_m": 3.0},
                    seen=[{"id": MUG, "kind": "mug", "at": {"ahead_m": 2, "left_m": 1, "up_m": 0.5, "sigma_m": 0.1}},
                          {"id": DOOR, "kind": "door", "at": {"ahead_m": 3, "left_m": 4}}])
    mug, door = where(world), where(world, DOOR)
    assert mug["frame"] == door["frame"] == claims.view_frame(run) == f"view-{run}"
    assert (mug["x"], mug["y"], mug["z"], mug["sigma_m"]) == pytest.approx((2.0, 1.0, 0.5, 0.1), abs=1e-3)
    assert (door["x"], door["y"], door["sigma_m"]) == pytest.approx((3.0, 4.0, 1.5), abs=1e-3) and "z" not in door
    bare = started()
    run = bare.run(T0, seen=[{"id": MUG, "kind": "mug", "at": {"left_m": -2}}])
    assert (where(bare)["frame"], where(bare)["x"], where(bare)["y"]) == (f"view-{run}", 0.0, -2.0)


def test_a_view_frame_is_one_observations_own_so_two_looks_are_never_fused_or_compared():
    """The same mug 2 m ahead in two runs with no pose: two places in two frames, one estimate each, none fused (a fusion would say
    one place with two estimates and a smaller doubt), and the later frame is the current one."""
    world = started()
    first = world.run(T0, seen=[{"id": MUG, "kind": "mug", "at": {"ahead_m": 2, "sigma_m": 0.3}}])
    second = world.run(T0 + 60, seen=[{"id": MUG, "at": {"ahead_m": 5, "left_m": 1, "sigma_m": 0.3}}])
    data = detail(beliefs(world, T0 + 120), MUG)
    assert data["position"]["frame"] == f"view-{second}" and data["position"]["estimates"] == 1
    assert (data["position"]["x"], data["position"]["sigma_m"]) == pytest.approx((5.0, 0.3), abs=1e-3)
    assert sorted(s["position"]["frame"] for s in data["segments"]) == sorted([f"view-{first}", f"view-{second}"])
    assert [event["event"] for event in data["events"]] == ["appeared"]          # a new view is not a move


def test_a_view_frame_name_passes_the_frame_rules_and_is_unique_to_its_run():
    from loci import ids
    runs = [ids.new("r") for _ in range(50)]
    frames = {claims.view_frame(run) for run in runs}
    assert len(frames) == 50 and all(claims.NAME.match(frame) for frame in frames)
    assert all(claims.is_view(frame) for frame in frames) and not claims.is_view("map")


def test_a_look_over_a_relative_area_with_no_heading_is_placed_in_its_view_frame_and_finds_nothing_in_another_frame():
    """A relative `near` with no pose is kept in its run's view frame; a thing placed in the map is not inside it, so the look is
    no absence of it (the same look at a map point is)."""
    def present(near: dict | None) -> float:
        world = World()
        world.see(T0, MUG, "mug", 0.0, 0.0)               # the first look, with no pose: the origin
        if near is not None:
            world.run(T0 + 60, not_seen=[{"near": near, "radius_m": 5}])
        return detail(beliefs(world, T0 + 120), MUG)["p_present"]
    assert present({"ahead_m": 0, "left_m": 0}) == present(None) > present({"x": 0, "y": 0})
    world = started()
    world.run(T0, not_seen=[{"near": {"ahead_m": 1, "left_m": 2, "sigma_m": 0.5}, "radius_m": 5}])
    look = world.claims[-1]
    found = beliefs(world, T0 + 1).core.geo.locate(look, look.value["near"], look.uncertainty)
    assert found.frame == claims.view_frame(look.run) and (found.x, found.y, found.sigma) == (1.0, 2.0, 0.5)


def test_gps_poses_and_positions_with_no_compass_stay_in_wgs84_and_come_back_as_degrees():
    """A first look with lat/lon and no compass is the origin of the map but fixes no rotation, so nothing joins the frames: a
    mug ahead of it is on the map, and a position in lat/lon is in the `wgs84` plane about the first lat/lon the record holds (a mug at 48.0001 N, 11 E is 11.119 m
    north: R * radians(0.0001)) and comes back as degrees, compared with nothing in the map."""
    world = World()
    world.run(T0, pose={"lat": 48.0, "lon": 11.0, "alt": 500.0, "sigma_m": 2.0},
              seen=[{"id": MUG, "kind": "mug", "at": {"ahead_m": 10, "up_m": 3, "sigma_m": 0.5}},
                    {"id": DOOR, "kind": "door", "at": {"lat": 48.0001, "lon": 11.0, "alt": 510.0, "sigma_m": 1.0}}])
    mug, door = where(world), where(world, DOOR)
    assert mug["frame"] == "map" and (mug["x"], mug["y"]) == (10.0, 0.0) and "lat" not in mug     # the origin faces +x, compass or none
    assert door["frame"] == "wgs84" and "x" not in door
    assert door["lat"] == pytest.approx(48.0001, abs=1e-8) and door["alt"] == pytest.approx(510.0, abs=1e-3)


def test_a_first_look_with_lat_lon_and_a_compass_puts_the_map_on_the_globe_and_answers_in_both():
    """The first look is the origin of the map, facing +x, and its compass fixes north: facing compass 90 (east) means +x is east.
    A mug 10 m ahead is at map (10, 0) and 10 m east of 48N 11E: delta lon = 10 / (R cos 48 deg) = 0.0001344 degrees. A door given by
    lat/lon is converted into the map through the join: 11.119 m north of the origin is map (0, 11.119)."""
    world = World()
    world.run(T0, pose={"lat": 48.0, "lon": 11.0, "alt": 500.0, "compass_deg": 90.0, "sigma_m": 2.0},
              seen=[{"id": MUG, "kind": "mug", "at": {"ahead_m": 10, "up_m": 3, "sigma_m": 0.5}},
                    {"id": DOOR, "kind": "door", "at": {"lat": 48.0001, "lon": 11.0, "alt": 510.0, "sigma_m": 1.0}}])
    mug, door = where(world), where(world, DOOR)
    assert mug["frame"] == door["frame"] == "map"
    assert (mug["x"], mug["y"]) == pytest.approx((10.0, 0.0), abs=1e-6) and mug["z"] == pytest.approx(3.0)
    assert (mug["lat"], mug["lon"]) == pytest.approx((48.0, 11.0001344), abs=2e-8) and mug["alt"] == pytest.approx(503.0)
    assert (door["x"], door["y"]) == pytest.approx((0.0, 11.1195), abs=1e-3) and door["z"] == pytest.approx(10.0)
    assert (door["lat"], door["lon"]) == pytest.approx((48.0001, 11.0), abs=1e-8)
    assert mug["sigma_m"] == pytest.approx(0.5, abs=1e-3)                                       # the origin is exact in the map


# --- fusion --------------------------------------------------------------------------------------------------------------------

def test_estimates_fuse_by_inverse_variance():
    """x=0 with sigma 1 and x=1 with sigma 0.5: variance 1/(1 + 4) = 0.2, mean 0.2 * (0 + 1/0.25) = 0.8, sigma 0.4472."""
    world = World()
    world.see(T0, MUG, "mug", 0.0, sigma=1.0)
    world.see(T0 + 60, MUG, None, 1.0, sigma=0.5)
    position = where(world)
    assert (position["x"], position["sigma_m"], position["estimates"]) == pytest.approx((0.8, 0.4472, 2), abs=1e-3)


def test_sigma_shrinks_with_the_square_root_of_consistent_estimates():
    world = World()
    for step in range(8):
        world.see(T0 + step * 60, MUG, "mug" if step == 0 else None, 2.0, sigma=0.4)
    assert where(world)["sigma_m"] == pytest.approx(0.4 / math.sqrt(8), abs=1e-3)


def test_a_sigma_of_zero_is_exact_and_dominates_the_fusion():
    world = World()
    world.see(T0, MUG, "mug", 1.0, sigma=0.0)
    world.see(T0 + 60, MUG, None, 1.2, sigma=0.1)
    assert where(world)["x"] == pytest.approx(1.0, abs=1e-6)


def test_estimates_in_different_frames_are_never_fused_and_the_latest_frame_is_current():
    world = World()
    world.run(T0, seen=[{"id": MUG, "kind": "mug", "at": {"x": 0, "y": 0, "frame": "map", "sigma_m": 0.1}}])
    world.run(T0 + 60, seen=[{"id": MUG, "at": {"x": 100, "y": 100, "frame": "floor2", "sigma_m": 0.1}}])
    data = detail(beliefs(world, T0 + 120), MUG)
    assert data["position"]["frame"] == "floor2" and data["position"]["x"] == 100.0
    assert sorted(segment["position"]["frame"] for segment in data["segments"]) == ["floor2", "map"]
    assert [event["event"] for event in data["events"]] == ["appeared"]          # a frame change is not a move


# --- moves ---------------------------------------------------------------------------------------------------------------------

def moves(world: World, now: float = T0 + 100_000) -> list[dict]:
    return [event for event in detail(beliefs(world, now), MUG)["events"] if event["event"] == "moved"]


def test_a_movable_thing_moves_when_two_estimates_disagree_by_more_than_three_combined_sigma():
    """Sigma 0.1 each: combined 0.1414, threshold 0.4243. 0.40 away fuses; 0.45 away is a move of 0.45 m."""
    near, far = World(), World()
    for world, shift in ((near, 0.40), (far, 0.45)):
        world.see(T0, MUG, "mug", 0.0, sigma=0.1)
        world.see(T0 + 60, MUG, None, shift, sigma=0.1)
    assert moves(near) == []
    (event,) = moves(far)
    assert event["distance_m"] == pytest.approx(0.45, abs=1e-3) and event["observation"] == "r-002"
    assert detail(beliefs(far, T0 + 100), MUG)["position"]["x"] == pytest.approx(0.45, abs=1e-3)


def test_a_move_seen_only_once_and_undone_by_the_next_estimate_is_an_outlier_not_a_move():
    """Lone estimate at 5 m between estimates at 0: one look back withdraws the move and flags the outlier (resolved)."""
    world = World()
    for step, x in enumerate((0.0, 0.0, 5.0, 0.0)):
        world.see(T0 + step * 60, MUG, "mug" if step == 0 else None, x, sigma=0.1)
    data = detail(beliefs(world, T0 + 1000), MUG)
    assert moves(world) == [] and len(data["segments"]) == 1 and data["segments"][0]["estimates"] == 3
    (conflict,) = data["conflicts"]
    assert conflict["conflict"] == "position_outlier" and conflict["time"] == "2026-03-02T08:02:00Z" and conflict["open"] is False


def test_a_move_followed_by_a_second_agreeing_estimate_stands_and_a_later_move_is_a_second_event():
    world = World()
    for step, x in enumerate((0.0, 5.0, 5.0, 9.0, 9.0)):
        world.see(T0 + step * 60, MUG, "mug" if step == 0 else None, x, sigma=0.1)
    assert [round(event["distance_m"], 3) for event in moves(world)] == [5.0, 4.0]
    assert [event["from"] for event in moves(world)] == ["2026-03-02T08:00:00Z", "2026-03-02T08:02:00Z"]


def test_fixed_things_fuse_every_estimate_and_are_never_moved():
    world = World()
    for step, x in enumerate((0.0, 0.0, 4.0, 4.0)):
        world.see(T0 + step * 60, DOOR, "door" if step == 0 else None, x, sigma=0.1, dynamics="fixed")
    data = detail(beliefs(world, T0 + 1000), DOOR)
    assert len(data["segments"]) == 1 and data["segments"][0]["estimates"] == 4
    assert data["position"]["x"] == pytest.approx(2.0, abs=1e-3)
    assert [event["event"] for event in data["events"]] == ["appeared"]


def test_a_fixed_outlier_is_flagged_open_until_a_later_estimate_agrees_with_the_segment():
    """Ten estimates at 0 (sigma 0.1) then 0.5: combined 0.1049, threshold 0.3146, flagged. Fusing leaves the mean at 0.045, so the
    next estimate at 0 agrees (0.045 < 0.313) and the conflict closes."""
    world = World()
    for step in range(10):
        world.see(T0 + step * 60, DOOR, "door" if step == 0 else None, 0.0, sigma=0.1, dynamics="fixed")
    world.see(T0 + 600, DOOR, None, 0.5, sigma=0.1)
    (conflict,) = detail(beliefs(world, T0 + 700), DOOR)["conflicts"]
    assert conflict["open"] is True
    world.see(T0 + 660, DOOR, None, 0.0, sigma=0.1)
    (conflict,) = detail(beliefs(world, T0 + 700), DOOR)["conflicts"]
    assert conflict["open"] is False


def test_a_transient_thing_fuses_like_a_fixed_one():
    world = World()
    for step, x in enumerate((0.0, 3.0)):
        world.see(T0 + step * 60, SPILL, "spill" if step == 0 else None, x, sigma=0.1, dynamics="transient")
    assert len(detail(beliefs(world, T0 + 100), SPILL)["segments"]) == 1


# --- mobile things ---------------------------------------------------------------------------------------------------------------

def walk(points: list[tuple[float, float]], step: float = 10.0, sigma: float = 0.1) -> World:
    world = World()
    for index, (x, y) in enumerate(points):
        world.see(T0 + index * step, PERSON, "person" if index == 0 else None, x, y, sigma=sigma, dynamics="mobile")
    return world


def test_a_mobile_thing_stays_where_it_was_last_seen_and_its_doubt_grows_by_at_least_a_metre_a_second():
    """Not fused: the place is the latest point. Walking 0.05 m/s, drift is max(0.05, 1) = 1 m/s: after 600 s sigma = 600.0."""
    world = walk([(0, 0), (3, 0)], step=60.0)
    last = T0 + 60
    at_last = detail(beliefs(world, last), PERSON)
    later = detail(beliefs(world, last + 600), PERSON)
    assert (later["position"]["x"], later["position"]["y"]) == (3.0, 0.0)
    assert at_last["position"]["sigma_m"] == pytest.approx(0.1, abs=1e-3)
    assert later["velocity"]["sigma_now_m"] == pytest.approx(600.0, abs=0.01) == later["position"]["sigma_m"]


def test_a_fast_mobile_thing_grows_its_doubt_at_its_own_speed():
    """5 m/s: sigma after 60 s = sqrt(0.1^2 + (5 * 60)^2) = 300.0."""
    world = walk([(0, 0), (50, 0)], step=10.0)
    assert detail(beliefs(world, T0 + 70), PERSON)["velocity"]["sigma_now_m"] == pytest.approx(300.0, abs=0.01)


def test_velocity_comes_from_the_last_five_points_of_the_track():
    """x = 0, 100, 200, 300, 301, 302, 303 every 10 s: all seven would give 5.05 m/s; the last five (200..303 over 40 s) give 2.575."""
    world = walk([(0, 0), (100, 0), (200, 0), (300, 0), (301, 0), (302, 0), (303, 0)])
    velocity = detail(beliefs(world, T0 + 61), PERSON)["velocity"]
    assert velocity["speed_mps"] == pytest.approx(2.575, abs=1e-3) and velocity["heading_deg"] == pytest.approx(0.0, abs=1e-6)


def test_heading_is_degrees_anticlockwise_from_plus_x():
    assert detail(beliefs(walk([(0, 0), (0, 4)]), T0 + 10), PERSON)["velocity"]["heading_deg"] == pytest.approx(90.0, abs=1e-6)
    assert detail(beliefs(walk([(0, 0), (-4, 0)]), T0 + 10), PERSON)["velocity"]["heading_deg"] == pytest.approx(180.0, abs=1e-6)
    assert detail(beliefs(walk([(0, 0), (0, -4)]), T0 + 10), PERSON)["velocity"]["heading_deg"] == pytest.approx(270.0, abs=1e-6)


def test_a_track_breaks_where_the_gap_passes_the_mobile_persistence_time():
    """A 690 s gap (over 600) starts a new track: the velocity uses only the new track's two points, 1 m/s, not the 90 m jump."""
    world = World()
    for t, x in ((0, 0.0), (10, 5.0), (700, 100.0), (710, 101.0)):
        world.see(T0 + t, PERSON, "person" if t == 0 else None, x, sigma=0.1, dynamics="mobile")
    data = detail(beliefs(world, T0 + 711), PERSON)
    assert data["velocity"]["speed_mps"] == pytest.approx(0.1, abs=1e-6)
    assert [segment["estimates"] for segment in data["segments"]] == [2, 2]


def test_a_mobile_thing_seen_once_has_a_growing_doubt_but_no_speed():
    velocity = detail(beliefs(walk([(0, 0)]), T0 + 100), PERSON)["velocity"]
    assert "speed_mps" not in velocity and velocity["sigma_now_m"] == pytest.approx(100.0, abs=0.01)


def test_a_mobile_thing_is_never_moved():
    world = walk([(0, 0), (50, 0), (100, 0)])
    assert [event["event"] for event in detail(beliefs(world, T0 + 30), PERSON)["events"]] == ["appeared"]


# --- the agent's track ------------------------------------------------------------------------------------------------------------


def test_the_distance_travelled_is_summed_per_frame():
    world = World()
    for t, x, y, frame in ((0, 0, 0, "map"), (60, 3, 4, "map"), (120, 3, 10, "map"), (180, 50, 50, "floor2"), (240, 50, 52, "floor2")):
        world.pose(T0 + t, x, y, frame=frame)
    travelled = placement.travelled(beliefs(world, T0 + 300).core.geo.track)
    assert travelled == pytest.approx({"map": 11.0, "floor2": 2.0})


def test_asking_for_a_past_time_places_things_as_they_were_then():
    """Fusion is the same code on fewer claims: at T0+90 the mug is still at 0, after the move it is at 6."""
    world = World()
    world.see(T0, MUG, "mug", 0.0, sigma=0.1)
    world.see(T0 + 60, MUG, None, 0.0, sigma=0.1)
    world.see(T0 + 120, MUG, None, 6.0, sigma=0.1)
    world.see(T0 + 180, MUG, None, 6.0, sigma=0.1)
    text, data = ask(beliefs(world, T0 + 90, cut=True), id=MUG)
    assert data["items"][0]["position"]["x"] == 0.0 and "moved" not in text
    assert ask(beliefs(world, T0 + 200, cut=True), id=MUG)[1]["items"][0]["position"]["x"] == 6.0
