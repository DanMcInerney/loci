"""The looks of a place (LEDGER-AND-MENTAL-MAP §2.1-2.2, §3.1), read through `Memory`: the origin, a pose stated, copied or relative to
another look, a correction moving everything chained to it, mounts over the setup, free space, and the join of the map with latitude
and longitude. Numbers are worked by hand from the conventions (yaw anticlockwise, level body axes, compass clockwise from north)."""
from __future__ import annotations

import math

import pytest

import loci
from loci import looks as looks_module

T0 = 1_767_600_000.0
LAT, LON = 48.0, 11.0
M_PER_DEG_LAT = 6_371_008.8 * math.pi / 180.0                 # 111,195.08 m: the metres of a degree of latitude


def note(memory, t: float, **fields) -> str:
    """One call at world time `t` with a note; returns the look's id."""
    return memory.remember({"time": t, "note": "n", **fields}).data["observation"]


def body(memory, look: str):
    return memory.beliefs().looks.look(look).body


def at(memory, handle: str) -> dict:
    return memory.recall({"id": handle}).data["items"][0]["position"]


# --- the origin -----------------------------------------------------------------------------------------------------------------

def test_the_first_look_with_no_pose_is_the_origin_and_a_later_look_with_none_has_no_body(memory):
    first, second = note(memory, T0), note(memory, T0 + 10)
    looks = memory.beliefs().looks
    assert [(look.id, look.origin) for look in looks.all()] == [(first, True), (second, False)]
    origin = looks.look(first).body
    assert (origin.frame, origin.position, origin.yaw_deg, origin.sigma_m, origin.yaw_sigma_deg) == ("map", (0.0, 0.0, 0.0), 0.0, 0.0, 0.0)
    assert looks.look(second).body is None and looks.look(second).frame == f"view-{second}" and looks.look(first).frame == "map"


def test_only_the_first_look_can_be_the_origin_a_first_look_with_a_pose_leaves_later_ones_unplaced(memory):
    first = note(memory, T0, pose={"x": 5, "y": 6, "yaw_deg": 0})
    second = note(memory, T0 + 10)
    looks = memory.beliefs().looks
    assert not any(look.origin for look in looks.all()) and looks.look(first).body.position == (5.0, 6.0, 0.0)
    assert looks.look(second).body is None


def test_the_origin_is_the_first_look_by_world_time_not_by_when_it_was_written(memory):
    later = note(memory, T0 + 100)
    earlier = note(memory, T0)                                    # written second, happened first: it is the origin
    looks = memory.beliefs().looks
    assert [look.id for look in looks.all()] == [earlier, later] and looks.look(earlier).origin and looks.look(later).body is None


def test_same_is_the_previous_looks_pose_and_on_a_first_look_it_is_the_origin(memory):
    first = note(memory, T0, pose="same")
    second = note(memory, T0 + 10, pose={"x": 2, "y": 3, "yaw_deg": 90, "sigma_m": 0.2, "yaw_sigma_deg": 4})
    third = note(memory, T0 + 20, pose="same")
    looks = memory.beliefs().looks
    assert looks.look(first).origin and looks.look(first).body.position == (0.0, 0.0, 0.0)
    assert looks.look(third).body == looks.look(second).body and looks.look(third).body.sigma_m == 0.2
    assert not looks.look(third).origin


# --- relative poses and corrections --------------------------------------------------------------------------------------------

def test_a_pose_from_a_look_is_ahead_left_and_up_of_its_body_turned_by_its_yaw_and_its_doubts_add_in_quadrature(memory):
    """A at (1, 2, 0) facing 90 (left of +x). 2 m ahead and 1 m left of it is (1 - 1, 2 + 2) = (0, 4); up 0.5 gives z 0.5; the step turns it
    90 degrees, so B faces 180. sigma_B^2 = 0.1^2 (A) + 0.2^2 (the step) + (sqrt(5) sin 3 deg)^2 (A's yaw doubt over the step) = 0.063695."""
    a = note(memory, T0, pose={"x": 1, "y": 2, "yaw_deg": 90, "sigma_m": 0.1, "yaw_sigma_deg": 3})
    b = note(memory, T0 + 10, pose={"from": a, "ahead_m": 2, "left_m": 1, "up_m": 0.5, "turn_deg": 90, "sigma_m": 0.2, "yaw_sigma_deg": 4})
    pose = body(memory, b)
    assert pose.position == pytest.approx((0.0, 4.0, 0.5), abs=1e-9) and pose.yaw_deg == pytest.approx(180.0)
    assert pose.sigma_m == pytest.approx(math.sqrt(0.063695), abs=1e-4) and pose.yaw_sigma_deg == pytest.approx(5.0)
    c = note(memory, T0 + 20, pose={"from": b, "ahead_m": 1})                          # 1 m ahead of a body facing 180: back along -x
    assert body(memory, c).position == pytest.approx((-1.0, 4.0, 0.5), abs=1e-9)
    assert body(memory, c).sigma_m > pose.sigma_m, "the doubt grows along a chain"


def test_a_pose_from_a_file_name_is_the_latest_look_that_holds_it_and_is_kept_as_that_look(memory, files):
    memory.files = files.resolve()
    a = memory.remember({"time": T0, "files": ["k1.jpg"], "pose": {"x": 0, "y": 0, "yaw_deg": 0}}).data["observation"]
    b = memory.remember({"time": T0 + 10, "pose": {"from": "k1.jpg", "ahead_m": 3}}).data["observation"]
    assert body(memory, b).position == (3.0, 0.0, 0.0)
    memory.remember({"time": T0 + 20, "files": ["copy.jpg", "k1.jpg"], "pose": {"x": 50, "y": 0, "yaw_deg": 0}})
    assert body(memory, b).position == (3.0, 0.0, 0.0), "a later look holding the name does not move a pose already written"
    assert (a, b) == tuple(look.id for look in memory.beliefs().looks.all()[:2])


def test_correcting_a_pose_moves_every_look_and_position_chained_to_it_and_the_record_keeps_what_was_said(memory):
    a = note(memory, T0, pose={"x": 0, "y": 0, "yaw_deg": 0})
    b = note(memory, T0 + 10, pose={"from": a, "ahead_m": 2})
    said = memory.remember({"time": T0 + 20, "pose": {"from": b, "ahead_m": 1}, "seen": [{"id": "new", "kind": "mug", "at": {"ahead_m": 1, "sigma_m": 0.1}}]})
    mug = said.data["handles"][0]
    assert at(memory, mug)["x"] == pytest.approx(4.0)                               # 0 + 2 + 1 + 1
    memory.remember({"look": a, "pose": {"x": 10, "y": 0, "yaw_deg": 0}})
    assert at(memory, mug)["x"] == pytest.approx(14.0) and body(memory, b).position[0] == pytest.approx(12.0)
    assert [claim.value for claim in memory.claims if claim.attribute == "loci.pose" and claim.look == a][-1]["x"] == 10
    old = memory.recall({"id": mug, "known_at": said.data["recorded_at"]}).data["items"][0]["position"]
    assert old["x"] == pytest.approx(4.0), "known_at still answers from the pose as it was said then"


def test_a_chain_to_a_look_with_no_pose_leaves_those_looks_without_one(memory):
    note(memory, T0, pose={"x": 0, "y": 0, "yaw_deg": 0})
    unplaced = note(memory, T0 + 20)
    c = note(memory, T0 + 30, pose={"from": unplaced, "ahead_m": 1})
    assert body(memory, unplaced) is None and body(memory, c) is None


def test_a_pose_worked_out_from_the_pose_it_is_for_is_refused_and_nothing_is_written(memory):
    """A correction that made a cycle of poses (a from b, b from a) left every look on it unposed, silently: it is refused where it is
    made (`pose.from`), saying why, and the looks that would not be on the chain are offered."""
    a = note(memory, T0, pose={"x": 0, "y": 0, "yaw_deg": 0})
    b = note(memory, T0 + 10, pose={"from": a, "ahead_m": 1})
    c = note(memory, T0 + 20, pose="same")                                         # c copies b, which is placed from a
    tip = memory.ledger.tip()
    for call in ({"look": a, "pose": {"from": b, "ahead_m": 1}}, {"look": a, "pose": {"from": c, "ahead_m": 1}},
                 {"look": a, "pose": {"from": a, "ahead_m": 1}}, {"look": b, "pose": {"from": c, "ahead_m": 1}}):
        with pytest.raises(loci.LociError) as error:
            memory.remember(call)
        assert (error.value.code, error.value.where) == ("invalid_field", "pose.from") and "cycle" in error.value.message, call
    assert memory.ledger.tip() == tip and body(memory, a).position == (0.0, 0.0, 0.0) and body(memory, b).position == (1.0, 0.0, 0.0)
    d = note(memory, T0 + 30, pose={"x": 9, "y": 9, "yaw_deg": 0})
    memory.remember({"look": a, "pose": {"from": d, "ahead_m": 1}})              # a from an absolute look later in time is no cycle
    with pytest.raises(loci.LociError) as error:
        memory.remember({"look": d, "pose": "same"})                              # d would copy c, which is worked out from d
    assert (error.value.code, error.value.where) == ("invalid_field", "pose") and "cycle" in error.value.message
    assert body(memory, d).position == (9.0, 9.0, 0.0) and body(memory, b).position == (11.0, 9.0, 0.0)


def test_a_correction_that_leaves_looks_without_a_usable_pose_names_them_in_the_reply(memory):
    a = note(memory, T0, pose={"x": 0, "y": 0, "yaw_deg": 0})
    b = note(memory, T0 + 10, pose={"from": a, "ahead_m": 1})
    reply = memory.remember({"look": a, "pose": {"x": 0, "y": 0}})                 # a position and no yaw: no facing to work b out from
    assert body(memory, b) is None and not looks_module.faces(body(memory, a))
    assert f"Left without a usable pose: {a}, {b}." in reply.text
    assert "Left without" not in memory.remember({"time": T0 + 20, "note": "n"}).text


def test_a_pose_from_a_look_whose_yaw_is_unknown_cannot_be_turned_and_has_none(memory):
    unfaced = note(memory, T0, pose={"x": 1, "y": 1})
    assert body(memory, unfaced).position == (1.0, 1.0, 0.0)
    assert body(memory, note(memory, T0 + 10, pose={"from": unfaced, "ahead_m": 1})) is None


def test_a_pose_with_a_position_but_no_yaw_keeps_the_look_in_its_view_frame_with_its_body_known(memory):
    look = note(memory, T0, pose={"x": 4, "y": 5, "sigma_m": 0.3})
    found = memory.beliefs().looks.look(look)
    assert found.body.position == (4.0, 5.0, 0.0) and found.body.yaw_sigma_deg >= looks_module.YAW_UNKNOWN_DEG
    assert not looks_module.faces(found.body) and found.frame == f"view-{look}"


def test_a_yaw_doubt_past_180_degrees_is_still_a_facing_and_only_a_pose_with_no_yaw_is_not(memory):
    """Regression (review M11): `YAW_UNKNOWN_DEG` both marked "facing unknown" and capped the doubt, so a chain whose yaw doubt grew
    to 180 flipped to a look in its view frame, as did a stated doubt of 200."""
    a = note(memory, T0, pose={"x": 0, "y": 0, "yaw_deg": 0, "yaw_sigma_deg": 120})
    b = note(memory, T0 + 10, pose={"from": a, "ahead_m": 1, "yaw_sigma_deg": 120})
    c = note(memory, T0 + 20, pose={"from": b, "ahead_m": 1, "yaw_sigma_deg": 120})
    found = memory.beliefs().looks.look(c)
    assert found.body.yaw_sigma_deg == pytest.approx(math.hypot(math.hypot(120, 120), 120)) and found.body.yaw_sigma_deg > 180
    assert looks_module.faces(found.body) and found.frame == "map" and found.body.position == (2.0, 0.0, 0.0)
    wide_look = note(memory, T0 + 30, pose={"x": 5, "y": 0, "yaw_deg": 90, "yaw_sigma_deg": 200})
    wide = memory.beliefs().looks.look(wide_look)
    assert looks_module.faces(wide.body) and wide.frame == "map" and wide.body.yaw_sigma_deg == 200
    none_look = note(memory, T0 + 40, pose={"x": 6, "y": 0})
    none = memory.beliefs().looks.look(none_look)
    assert not looks_module.faces(none.body) and none.frame == f"view-{none.id}" and none.body.yaw_sigma_deg == looks_module.YAW_UNKNOWN_DEG


# --- setup, mounts and views ---------------------------------------------------------------------------------------------------------

SETUP = {"body": {"r": 0.18}, "sensors": {"front": {"hfov_deg": 90, "vfov_deg": 67, "range_m": 6, "mount": {"x": 0.15, "z": 0.08, "pitch_deg": -10}},
                                           "rear": {"hfov_deg": 120}}}


def test_a_views_apex_and_attitude_are_the_bodys_pose_then_the_sensors_mount(memory, files):
    """A body at (1, 2) facing left; a front camera 0.15 m ahead of its base and 0.08 up, pitched down 10: at (1, 2.15, 0.08), yaw 90."""
    memory.files = files.resolve()
    memory.remember({"setup": SETUP})
    look = memory.remember({"time": T0, "files": ["k1.jpg"], "sensor": "front", "pose": {"x": 1, "y": 2, "yaw_deg": 90}}).data["observation"]
    (view,) = memory.beliefs().looks.look(look).views
    assert (view.sensor, view.hfov_deg, view.vfov_deg, view.range_m) == ("front", 90.0, 67.0, 6.0)
    assert view.apex == pytest.approx((1.0, 2.15, 0.08)) and (view.yaw_deg, view.pitch_deg, view.roll_deg) == pytest.approx((90.0, -10.0, 0.0))
    assert view.cone().contains((1.0, 4.0, 0.0)) and not view.cone().contains((1.0, 8.5, 0.0))    # ahead of it, then past its range


def test_a_look_overrides_a_mount_key_by_key_and_only_for_itself(memory, files):
    memory.files = files.resolve()
    memory.remember({"setup": SETUP})
    base = {"files": ["k1.jpg"], "sensor": "front", "pose": {"x": 0, "y": 0, "yaw_deg": 0}}
    tilted = memory.remember({"time": T0, **base, "mounts": {"front": {"pitch_deg": -60}}}).data["observation"]
    plain = memory.remember({"time": T0 + 10, **base}).data["observation"]
    looks = memory.beliefs().looks
    (view,) = looks.look(tilted).views
    assert view.pitch_deg == pytest.approx(-60.0) and view.apex == pytest.approx((0.15, 0.0, 0.08)), "x and z stay the setup's"
    assert looks.look(plain).views[0].pitch_deg == pytest.approx(-10.0)
    memory.remember({"look": plain, "mounts": {"front": {"yaw_deg": 30}}})                       # a gimbal reported late corrects that look
    assert memory.beliefs().looks.look(plain).views[0].yaw_deg == pytest.approx(30.0)


def test_one_view_is_made_for_each_sensor_with_a_file_and_none_for_a_file_with_no_sensor(memory, files):
    memory.files = files.resolve()
    memory.remember({"setup": SETUP})
    both = memory.remember({"time": T0, "files": ["k1.jpg", "k2.jpg"], "sensor": {"front": ["k1.jpg"], "rear": ["k2.jpg"]}}).data["observation"]
    assert [view.sensor for view in memory.beliefs().looks.look(both).views] == ["front", "rear"]
    bare = memory.remember({"time": T0 + 10, "note": "no files"}).data["observation"]
    assert memory.beliefs().looks.look(bare).views == ()


def test_the_file_of_a_look_with_no_sensor_makes_no_cone(tmp_path, files):
    with loci.open(tmp_path / "bare", files=files) as mem:
        look = mem.remember({"files": ["k1.jpg"]}).data["observation"]                        # no setup names a sensor
        assert mem.beliefs().looks.look(look).views == () and mem.beliefs().looks.look(look).files[0].sensor is None


def test_a_later_setup_replaces_the_body_and_the_sensors_it_names_and_keeps_the_others(memory):
    memory.remember({"setup": SETUP})
    memory.remember({"setup": {"body": {"w": 4.5, "d": 1.8, "h": 1.5}, "sensors": {"front": {"hfov_deg": 70}}}})
    setup = memory.beliefs().looks.setup
    assert setup.body == {"w": 4.5, "d": 1.8, "h": 1.5} and sorted(setup.sensors) == ["front", "rear"]
    assert setup.sensors["front"].hfov_deg == 70.0 and setup.sensors["front"].mount == looks_module.Mount() and setup.sensors["front"].range_m is None
    assert setup.sensors["rear"].hfov_deg == 120.0
    memory.remember({"setup": {"sensors": {"rear": {"hfov_deg": 100}}}})
    assert memory.beliefs().looks.setup.body == {"w": 4.5, "d": 1.8, "h": 1.5}, "a setup without a body keeps the body"


def test_the_setup_counts_at_any_as_of_and_known_at_shows_the_setup_as_it_was_then(memory, files):
    memory.files = files.resolve()
    first = memory.remember({"setup": SETUP}).data
    memory.remember({"setup": {"sensors": {"front": {"hfov_deg": 70}}}})
    memory.remember({"time": T0, "files": ["k1.jpg"], "sensor": "front", "pose": {"x": 0, "y": 0, "yaw_deg": 0}})
    assert memory.beliefs(as_of=T0 - 1000).looks.setup.sensors["front"].hfov_deg == 70.0, "a setup has no world time to be cut at"
    assert memory.beliefs(known_at=first["recorded_at"]).looks.setup.sensors["front"].hfov_deg == 90.0


# --- free space ---------------------------------------------------------------------------------------------------------------------

def test_a_free_corridor_runs_from_the_bodys_base_along_a_bearing_left_of_its_yaw(memory):
    look = note(memory, T0, pose={"x": 1, "y": 2, "yaw_deg": 90, "sigma_m": 0.1}, free=[{"ahead_m": 2.5, "width_m": 0.8}, {"ahead_m": 1, "width_m": 0.5, "bearing_deg": 20}])
    straight, left = memory.beliefs().looks.look(look).free
    assert (straight.start, straight.yaw_deg, straight.length_m, straight.width_m, straight.sigma_m) == ((1.0, 2.0, 0.0), 90.0, 2.5, 0.8, 0.1)
    assert (left.yaw_deg, left.look, left.t) == (pytest.approx(110.0), look, T0)
    again = memory.remember({"look": look, "free": [{"ahead_m": 4, "width_m": 1}]})
    assert [corridor.length_m for corridor in memory.beliefs().looks.look(look).free] == [4.0], "the latest free of a look replaces the earlier"
    assert again.data["look"] == look


def test_a_look_with_no_pose_has_its_views_and_corridors_in_its_view_frame_at_its_origin(memory, files):
    memory.files = files.resolve()
    memory.remember({"setup": SETUP})
    note(memory, T0)
    look = memory.remember({"time": T0 + 10, "files": ["k1.jpg"], "sensor": "front", "free": [{"ahead_m": 1, "width_m": 1}]}).data["observation"]
    found = memory.beliefs().looks.look(look)
    assert found.body is None and found.frame == f"view-{look}"
    assert found.free[0].start == (0.0, 0.0, 0.0) and found.free[0].yaw_deg == 0.0 and found.views[0].apex == pytest.approx((0.15, 0.0, 0.08))


# --- the reader ----------------------------------------------------------------------------------------------------------------------

def test_looks_are_in_world_time_order_and_get_finds_an_id_or_the_latest_look_holding_a_file_name(memory, files):
    memory.files = files.resolve()
    second = memory.remember({"time": T0 + 20, "files": ["k1.jpg"]}).data["observation"]
    first = memory.remember({"time": T0, "files": ["k2.jpg"]}).data["observation"]
    third = memory.remember({"time": T0 + 40, "files": ["copy.jpg", "k1.jpg"]}).data["observation"]
    looks = memory.beliefs().looks
    assert [look.id for look in looks.all()] == [first, second, third]
    assert looks.get(second).id == second and looks.get("k2.jpg").id == first
    assert looks.get("k1.jpg").id == third, "the latest look holding the name"
    assert looks.get("nothing.jpg") is None and looks.get("r-nothing") is None
    assert looks.look("k2.jpg") is None, "`look` is an id only"
    assert (looks.latest().id, looks.latest(T0 + 25).id, looks.latest(T0 - 1)) == (third, second, None)
    assert looks.recent(2) == [f"{second} (k1.jpg)", f"{third} (copy.jpg, k1.jpg)"]
    files_of = looks.look(third).files
    assert [(f.name, f.media_type, f.size, f.path.startswith("evidence/")) for f in files_of] == [("copy.jpg", "image/jpeg", 123, True), ("k1.jpg", "image/jpeg", 123, True)]
    assert files_of[0].sha256 == files_of[1].sha256 and len(files_of[0].sha256) == 64


def test_citing_names_the_looks_whose_annotations_in_force_name_a_thing_and_a_forgotten_one_no_longer_does(memory):
    first = memory.remember({"time": T0, "seen": [{"id": "new", "kind": "mug", "at": {"x": 1, "y": 1}}]}).data
    mug = first["handles"][0]
    other = note(memory, T0 + 10)
    again = memory.remember({"time": T0 + 20, "seen": [{"id": mug, "state": "full"}]}).data
    looks = memory.beliefs().looks
    assert [look.id for look in looks.citing([mug])] == [first["observation"], again["observation"]]
    assert looks.citing(["nothing-1a2b"]) == [] and other not in [look.id for look in looks.citing([mug])]
    memory.forget({"observation": again["observation"], "reason": "wrong"})
    assert [look.id for look in memory.beliefs().looks.citing([mug])] == [first["observation"]]


def test_an_as_of_question_has_only_the_looks_at_or_before_it_and_a_known_at_question_only_those_recorded_by_then(memory):
    first = memory.remember({"time": T0, "note": "a"}).data
    second = memory.remember({"time": T0 + 100, "note": "b"}).data
    assert [look.id for look in memory.beliefs(as_of=T0 + 50).looks.all()] == [first["observation"]]
    assert [look.id for look in memory.beliefs(as_of=T0 + 100).looks.all()] == [first["observation"], second["observation"]]
    assert [look.id for look in memory.beliefs(known_at=first["recorded_at"]).looks.all()] == [first["observation"]]
    assert memory.beliefs(as_of=T0 - 1).looks.all() == []


# --- the join of the map with latitude and longitude -------------------------------------------------------------------------------------

def test_a_geo_first_look_with_a_compass_joins_the_frames_and_a_later_geo_look_is_on_the_map(memory):
    """The first look faces compass 90 (east), so map +x is east. 0.0001 degrees north is 11.1195 m north: map (0, 11.1195). A later
    look facing compass 0 (north) has map yaw 90 (left of +x), and the other direction round for 180."""
    first = note(memory, T0, pose={"lat": LAT, "lon": LON, "alt": 500, "compass_deg": 90, "sigma_m": 2, "yaw_sigma_deg": 3})
    later = note(memory, T0 + 10, pose={"lat": LAT + 0.0001, "lon": LON, "alt": 510, "compass_deg": 0, "sigma_m": 1.5, "yaw_sigma_deg": 4})
    south = note(memory, T0 + 20, pose={"lat": LAT, "lon": LON, "compass_deg": 180})
    join = memory.beliefs().looks.join
    assert join is not None and join.links == 1 and join.rotation_deg == pytest.approx(0.0, abs=1e-9) and join.sigma_deg == pytest.approx(3.0)
    assert (join.lat0, join.lon0, join.alt0) == (LAT, LON, 500.0)
    moved = body(memory, later)
    assert moved.frame == "map" and moved.position == pytest.approx((0.0, 0.0001 * M_PER_DEG_LAT, 10.0), abs=1e-6)
    assert moved.yaw_deg == pytest.approx(90.0) and body(memory, south).yaw_deg == pytest.approx(270.0)
    assert body(memory, first).yaw_deg == 0.0 and body(memory, first).sigma_m == 0.0, "the origin is exact on the map"
    assert moved.sigma_m == pytest.approx(math.hypot(1.5, 2.0)), "measured against the origin: its own doubt and the origin fix's"
    assert moved.yaw_sigma_deg == pytest.approx(math.hypot(4.0, 3.0)), "and its compass doubt with the rotation's"


def test_the_first_facing_is_plus_x_whatever_the_compass_says_and_north_is_fitted_from_it(memory):
    """Facing north (compass 0) at the first look: +x is north, so the rotation is compass - 90 = -90. A look 0.001 degrees north of the
    origin (111.195 m) is at map (111.195, 0); one east of it (0.001 degrees of longitude is 74.4 m at 48N) is at map (0, -74.4)."""
    note(memory, T0, pose={"lat": LAT, "lon": LON, "compass_deg": 0})
    north = note(memory, T0 + 10, pose={"lat": LAT + 0.001, "lon": LON, "compass_deg": 0})
    east = note(memory, T0 + 20, pose={"lat": LAT, "lon": LON + 0.001, "compass_deg": 0})
    assert memory.beliefs().looks.join.rotation_deg == pytest.approx(-90.0)
    assert body(memory, north).position == pytest.approx((0.001 * M_PER_DEG_LAT, 0.0, 0.0), abs=1e-6) and body(memory, north).yaw_deg == pytest.approx(0.0)
    east_m = math.radians(0.001) * 6_371_008.8 * math.cos(math.radians(LAT))
    assert body(memory, east).position == pytest.approx((0.0, -east_m, 0.0), abs=1e-6) and body(memory, east).yaw_deg == pytest.approx(0.0)


def test_a_position_given_as_lat_lon_goes_onto_the_map_through_the_join_and_answers_print_both(memory):
    note(memory, T0, pose={"lat": LAT, "lon": LON, "compass_deg": 90})
    door = memory.remember({"time": T0 + 10, "seen": [{"id": "new", "kind": "door", "at": {"lat": LAT + 0.0001, "lon": LON, "sigma_m": 1.0}}]}).data["handles"][0]
    position = at(memory, door)
    assert position["frame"] == "map" and (position["x"], position["y"]) == pytest.approx((0.0, 11.1195), abs=1e-3)
    assert (position["lat"], position["lon"]) == pytest.approx((LAT + 0.0001, LON), abs=1e-9)
    assert "= 48.000100, 11.000000" in memory.recall({"id": door}).text
    found = memory.recall({"near": {"lat": LAT + 0.0001, "lon": LON}, "radius_m": 1}).data["items"]
    assert [item["id"] for item in found] == [door], "a lat/lon question is answered on the map too"


def test_without_a_join_lat_lon_stays_in_wgs84_and_is_compared_with_nothing_on_the_map(memory):
    note(memory, T0)                                              # the origin, with no lat/lon
    door = memory.remember({"time": T0 + 10, "seen": [{"id": "new", "kind": "door", "at": {"lat": LAT, "lon": LON, "sigma_m": 1.0}}]}).data["handles"][0]
    position = at(memory, door)
    assert position["frame"] == "wgs84" and (position["lat"], position["lon"]) == (LAT, LON) and "x" not in position
    assert memory.beliefs().looks.join is None
    assert memory.recall({"near": {"x": 0, "y": 0}, "radius_m": 1000}).data["items"] == []


def test_a_geo_look_with_no_compass_is_placed_but_faces_nowhere_so_its_relative_positions_stay_in_its_view_frame(memory):
    note(memory, T0, pose={"lat": LAT, "lon": LON, "compass_deg": 90})
    look = memory.remember({"time": T0 + 10, "pose": {"lat": LAT, "lon": LON + 0.0001}, "seen": [{"id": "new", "kind": "mug", "at": {"ahead_m": 1}}]})
    assert not looks_module.faces(body(memory, look.data["observation"])) and look.data["view_frame"].startswith("view-r-")


def test_poses_in_both_frames_with_a_compass_fit_the_rotation_by_circular_mean_and_the_offset_by_the_mean_residual(memory):
    """Two odometry poses (frame map) with GPS fixes and compasses. The first faces map yaw 0 at compass 350 (east-anticlockwise heading
    100), the second yaw 90 at compass 260: rotations are 0 - 100 = -100 and 90 - (90 - 260) = 260 = -100 again; the mean is -100
    (260, which is -100). Positions then agree on the offset to the metre: the join is exact."""
    first = note(memory, T0, pose={"x": 10, "y": 20, "yaw_deg": 0, "lat": LAT, "lon": LON, "compass_deg": 350})
    note(memory, T0 + 10, pose={"x": 10, "y": 20, "yaw_deg": 90, "lat": LAT, "lon": LON, "compass_deg": 260})
    join = memory.beliefs().looks.join
    assert join.links == 2 and join.rotation_deg == pytest.approx(-100.0) and join.sigma_deg == pytest.approx(0.0, abs=1e-6)
    assert join.offset == pytest.approx((10.0, 20.0)) and body(memory, first).frame == "map"
    assert join.to_map(LAT, LON) == pytest.approx((10.0, 20.0, 0.0)) and join.to_geo(10.0, 20.0) == pytest.approx({"lat": LAT, "lon": LON})


def test_links_without_a_compass_fit_a_rotation_from_their_displacements_only_when_spread_wider_than_their_doubt(memory):
    """Two odometry poses 100 m apart along map +x, whose GPS fixes are 100 m apart northward: map +x is north, so the rotation is -90
    (-90, or 270)."""
    note(memory, T0, pose={"x": 0, "y": 0, "yaw_deg": 0, "lat": LAT, "lon": LON})
    note(memory, T0 + 10, pose={"x": 100, "y": 0, "yaw_deg": 0, "lat": LAT + 100 / M_PER_DEG_LAT, "lon": LON})
    join = memory.beliefs().looks.join
    assert join.rotation_deg == pytest.approx(-90.0, abs=1e-6) and join.links == 2 and join.sigma_deg == pytest.approx(0.0, abs=1e-6)
    assert join.to_map(LAT + 50 / M_PER_DEG_LAT, LON)[:2] == pytest.approx((50.0, 0.0), abs=1e-6)


def test_a_few_gps_fixes_inside_their_own_doubt_fix_no_direction(memory):
    """100 m is not more than three times a doubt of 40 m (120 m): the two fixes could be anywhere about each other."""
    note(memory, T0, pose={"x": 0, "y": 0, "yaw_deg": 0, "lat": LAT, "lon": LON, "sigma_m": 40})
    note(memory, T0 + 10, pose={"x": 100, "y": 0, "yaw_deg": 0, "lat": LAT + 100 / M_PER_DEG_LAT, "lon": LON, "sigma_m": 40})
    assert memory.beliefs().looks.join is None


def test_a_single_odometry_pose_with_gps_and_no_compass_fixes_no_rotation(memory):
    note(memory, T0, pose={"x": 0, "y": 0, "yaw_deg": 0, "lat": LAT, "lon": LON})
    assert memory.beliefs().looks.join is None
