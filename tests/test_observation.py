"""observation.compile (LEDGER-AND-MENTAL-MAP §3.1): every validation rule of a `remember` with its where and allowed, the look it makes
or annotates again, its files, sensors, pose, mounts and setup, names made into things, and an example compiled to its exact claim list.
The beliefs a call is checked against are real ones, built from a small known world."""
from __future__ import annotations

import json
import os
from pathlib import Path

import pytest
from beliefs_kit import T0, World, beliefs

from loci import claims, contract, observation, stamps
from loci.errors import LociError

T = "2026-12-14T09:40:05Z"
EVIDENCE = "e-0123456789abcdef"
LOOK = "r-001"                                               # the known world's first look: holds k12.jpg from its `front` sensor


def known() -> World:
    """Mugs, a door, keys and a counter (handles as an earlier look gave them); a kitchen made from a name; `alias-1a1a` joined to
    `mug-1a2b`; and a setup of two sensors, `front` and `rear`, stated with the first look."""
    world = World()
    world.evidence[EVIDENCE] = {"id": EVIDENCE, "name": "k12.jpg", "sha256": "0" * 64, "media_type": "image/jpeg", "size": 4, "path": "evidence/k12.jpg"}
    world.run(T0, files=[{"evidence": EVIDENCE, "name": "k12.jpg", "sensor": "front"}],
              setup={"body": {"r": 0.18}, "sensors": {"front": {"hfov_deg": 90}, "rear": {"hfov_deg": 90}}},
              seen=[{"id": "mug-1a2b", "kind": "mug"}, {"id": "mug-9f00", "kind": "mug"}, {"id": "door-3f2a", "kind": "door"},
                    {"id": "keys-0b2c", "kind": "keys"}, {"id": "counter-7c1e", "kind": "counter"}])
    world.name("kitchen-4c1d", "kitchen")
    world.run(T0 + 1, seen=[{"id": "alias-1a1a", "kind": "mug"}], same=[("mug-1a2b", "alias-1a1a")])
    return world


def compile_(observed: dict, files: Path | None = None, world: World | None = None):
    world = world or known()
    return observation.compile(observed, beliefs=beliefs(world, T0 + 60), files=files, evidence=world.evidence.get,
                               latest=lambda: ["door-3f2a", "mug-1a2b"], latest_evidence=lambda: [EVIDENCE])


def refused(observed: dict, **kwargs) -> LociError:
    with pytest.raises(LociError) as error:
        compile_(observed, **kwargs)
    return error.value


def where(error: LociError) -> tuple[str, str | None]:
    return error.code, error.where


# --- the schema ---------------------------------------------------------------------------------------------------------

def test_a_key_that_is_not_in_the_schema_is_refused_with_the_keys_allowed_there():
    error = refused({"seen": [{"id": "new", "kind": "mug", "colour": "red"}]})
    assert where(error) == ("unknown_field", "seen[0].colour")
    assert "kind" in error.allowed and "colour" not in error.allowed
    assert refused({"colour": 1}).where == "colour"
    assert where(refused({"attach": 1})) == ("unknown_field", "attach")


def test_a_wrong_type_range_enum_or_length_is_invalid_field_with_its_place():
    for bad, place in (({"seen": [{"id": "new", "kind": "mug", "at": {"x": 1, "y": 2, "sigma_m": -1}}]}, "seen[0].at.sigma_m"),
                       ({"seen": [{"id": "new", "kind": "mug", "dynamics": "flying"}]}, "seen[0].dynamics"),
                       ({"seen": [{"id": "new", "kind": "m" * 81}]}, "seen[0].kind"),
                       ({"seen": [{"id": "new", "kind": "mug", "confidence": 1.5}]}, "seen[0].confidence"),
                       ({"seen": [{"id": "new", "kind": "mug", "size_m": {"w": 0}}]}, "seen[0].size_m.w"),
                       ({"seen": [{"id": "new", "kind": "mug", "attributes": {"k": [1]}}]}, "seen[0].attributes.k"),
                       ({"note": 5}, "note"), ({"time": True}, "time"), ({"same": [["a"]]}, "same[0]"),
                       ({"files": ["a"] * 9}, "files"), ({"note": float("nan")}, "note"),
                       ({"pose": {"x": float("inf"), "y": 1}}, "pose.x"), ({"pose": 5}, "pose"), ({"free": [{"ahead_m": 0, "width_m": 1}]}, "free[0].ahead_m"),
                       ({"setup": {"sensors": {"s": {"hfov_deg": 361}}}}, "setup.sensors.s.hfov_deg"),
                       ({"mounts": {"front": {"yaw_deg": "left"}}, "look": LOOK}, "mounts.front.yaw_deg")):
        assert where(refused(bad)) == ("invalid_field", place), bad
    assert refused({"seen": [{"id": "new", "kind": "mug", "at": {"x": 1, "y": 2, "sigma_m": -1}}]}).allowed == \
        ["a number of at least 0, at most 10000000"]


def test_a_number_beyond_the_limits_is_refused_in_the_field_it_is_in_and_the_limits_themselves_are_taken():
    """A doubt of 1e160 m once made the fusion divide by zero after the write had landed: every length, coordinate and degree has
    a ceiling in the schema, so the call is refused before anything is written."""
    limit, huge = contract.MAX_M, 10 ** 400
    pose = {"pose": {"x": 0, "y": 0, "yaw_deg": 0}}
    at = lambda **position: {**pose, "seen": [{"id": "new", "kind": "mug", "at": position}]}
    for bad, place in ((at(x=1, y=1, sigma_m=1e160), "seen[0].at.sigma_m"), (at(x=1, y=1, sigma_m=limit + 1), "seen[0].at.sigma_m"),
                       (at(x=1, y=1, sigma_m=huge), "seen[0].at.sigma_m"), (at(x=huge, y=1), "seen[0].at.x"),
                       (at(x=1, y=-limit - 1), "seen[0].at.y"), (at(x=1, y=1, z=1e160), "seen[0].at.z"),
                       (at(ahead_m=1e155), "seen[0].at.ahead_m"), (at(left_m=-1e155), "seen[0].at.left_m"), (at(up_m=limit + 1), "seen[0].at.up_m"),
                       (at(lat=1, lon=2, alt=1e160), "seen[0].at.alt"),
                       ({"seen": [{"id": "new", "kind": "mug", "size_m": {"w": 1e160}}]}, "seen[0].size_m.w"),
                       ({"seen": [{"id": "new", "kind": "mug", "size_m": {"r": limit + 1}}]}, "seen[0].size_m.r"),
                       ({"seen": [{"id": "new", "kind": "mug", "size_m": {"r": 1, "sigma_m": limit + 1}}]}, "seen[0].size_m.sigma_m"),
                       ({"seen": [{"id": "new", "kind": "mug", "yaw_deg": contract.MAX_TURN_DEG + 1}]}, "seen[0].yaw_deg"),
                       ({"seen": [{"id": "new", "kind": "mug", "yaw_deg": 1, "yaw_sigma_deg": 361}]}, "seen[0].yaw_sigma_deg"),
                       ({"not_seen": [{"near": {"x": 1, "y": 1}, "radius_m": 1e160}]}, "not_seen[0].radius_m"),
                       ({"not_seen": [{"near": {"x": 1e160, "y": 1}, "radius_m": 1}]}, "not_seen[0].near.x"),
                       ({"free": [{"ahead_m": 1e160, "width_m": 1}]}, "free[0].ahead_m"),
                       ({"pose": {"x": 1e160, "y": 1}}, "pose.x"), ({"pose": {"x": 1, "y": 1, "sigma_m": 1e160}}, "pose.sigma_m"),
                       ({"pose": {"x": 1, "y": 1, "yaw_sigma_deg": 361}}, "pose.yaw_sigma_deg"),
                       ({"pose": {"x": 1, "y": 1, "yaw_deg": contract.MAX_TURN_DEG + 1}}, "pose.yaw_deg"),
                       ({"pose": {"x": 1, "y": 1, "yaw_deg": -1e160}}, "pose.yaw_deg"),
                       ({"pose": {"lat": 1, "lon": 2, "compass_deg": -contract.MAX_TURN_DEG - 1}}, "pose.compass_deg"),
                       ({"setup": {"sensors": {"s": {"hfov_deg": 90, "mount": {"x": 1e160}}}}}, "setup.sensors.s.mount.x")):
        error = refused(bad)
        assert (error.code, error.where) == ("invalid_field", place), bad
        assert "at most" in error.allowed[0] or "at least" in error.allowed[0] or "above" in error.allowed[0]
    taken = compile_({"pose": {"x": limit, "y": -limit, "z": limit, "yaw_deg": -360, "sigma_m": limit, "yaw_sigma_deg": 360},
                      "seen": [{"id": "new", "kind": "mug", "at": {"ahead_m": limit, "left_m": -limit, "up_m": limit, "sigma_m": limit},
                                "size_m": {"r": limit, "sigma_m": limit}, "yaw_deg": contract.MAX_TURN_DEG, "yaw_sigma_deg": 360}],
                      "not_seen": [{"near": {"x": limit, "y": limit, "sigma_m": 0}, "radius_m": limit}]})
    assert len(taken.rows) == 7


def test_a_missing_required_key_is_missing_field():
    error = refused({"seen": [{"kind": "mug"}]})
    assert where(error) == ("missing_field", "seen[0].id")
    assert refused({"not_seen": [{"near": {"x": 1, "y": 1}}]}).code == "missing_field"
    assert where(refused({"setup": {"sensors": {"s": {"vfov_deg": 30}}}})) == ("missing_field", "setup.sensors.s.hfov_deg")
    assert where(refused({"free": [{"width_m": 1}]})) == ("missing_field", "free[0].ahead_m")


def test_a_call_holding_nothing_is_empty_and_a_call_with_look_needs_one_of_its_own_fields():
    for nothing in ({}, {"time": T}, {"seen": []}, {"note": ""}, {"mounts": {"front": {"x": 1}}}):
        error = refused(nothing)
        assert where(error) == ("empty_observation", "observation") and error.allowed == list(contract.NEW_LOOK)
    for nothing in ({"look": LOOK}, {"look": LOOK, "seen": []}, {"look": LOOK, "setup": {"body": {"r": 1}}}):
        error = refused(nothing)
        assert where(error) == ("empty_observation", "observation") and error.allowed == list(contract.AGAIN), nothing
    assert "setup" in contract.NEW_LOOK and "files" in contract.NEW_LOOK and "setup" not in contract.AGAIN


def test_an_unreadable_time_is_invalid_time():
    assert where(refused({"note": "x", "time": "yesterday"})) == ("invalid_time", "time")
    assert where(refused({"note": "x", "time": "2026-12-14T25:40:05"})) == ("invalid_time", "time")
    assert compile_({"note": "x", "time": 1_765_000_000}).time == stamps.parse(1_765_000_000, "time")


# --- the look and its pose -----------------------------------------------------------------------------------------------------

def test_a_call_without_look_makes_a_look_and_a_call_with_only_a_setup_makes_none():
    assert compile_({"note": "x"}).makes_look and compile_({"files": [EVIDENCE], "sensor": "rear"}).makes_look and compile_({"pose": "same"}).makes_look
    declared = compile_({"setup": {"body": {"r": 0.2}}, "time": T})
    assert (declared.makes_look, declared.look, declared.files) == (False, None, []) and declared.time == "2026-12-14T09:40:05.000000Z"
    (row,) = declared.rows
    assert (row["subject"], row["attribute"], row["value"], row["look"]) == ("self", "loci.setup", {"body": {"r": 0.2}}, None)
    with_note = compile_({"setup": {"body": {"r": 0.2}}, "note": "x"})
    assert with_note.makes_look and [r["attribute"] for r in with_note.rows] == ["loci.setup", "loci.note"]
    assert [r.get("look", "own") for r in with_note.rows] == [None, "own"], "the setup cites no look; the note cites the call's own"


def test_a_pose_is_exactly_one_of_absolute_geo_relative_or_same_and_keeps_what_the_agent_said():
    pose = lambda observed: next(r for r in compile_({"pose": observed}).rows if r["attribute"] == "loci.pose")
    absolute = pose({"x": 1, "y": 2, "yaw_deg": 90, "sigma_m": 0.1, "yaw_sigma_deg": 3, "pitch_deg": -5, "pitch_sigma_deg": 1})
    assert absolute["value"] == {"x": 1, "y": 2, "yaw_deg": 90, "pitch_deg": -5, "frame": "map"}
    assert absolute["uncertainty"] == {"sigma_m": 0.1, "yaw_sigma_deg": 3, "pitch_sigma_deg": 1}
    assert pose({"x": 1, "y": 2, "z": 3, "frame": "floor2"})["value"] == {"x": 1, "y": 2, "z": 3, "frame": "floor2"}
    assert pose({"x": 1, "y": 2, "lat": 51.5, "lon": -0.1, "compass_deg": 10})["value"] == \
        {"x": 1, "y": 2, "lat": 51.5, "lon": -0.1, "compass_deg": 10, "frame": "map"}, "a pose in both frames"
    geo = pose({"lat": 51.5, "lon": -0.1, "alt": 3, "compass_deg": 90, "sigma_m": 2, "yaw_sigma_deg": 4})
    assert geo["value"] == {"lat": 51.5, "lon": -0.1, "alt": 3, "compass_deg": 90} and geo["uncertainty"] == {"sigma_m": 2, "yaw_sigma_deg": 4}
    assert pose("same")["value"] == "same" and pose("same")["uncertainty"] is None
    relative = pose({"from": "k12.jpg", "ahead_m": 2, "left_m": 0.5, "up_m": 0, "turn_deg": 90, "sigma_m": 0.2})
    assert relative["value"] == {"from": LOOK, "ahead_m": 2, "left_m": 0.5, "up_m": 0, "turn_deg": 90}, "from names its look by id"
    assert relative["uncertainty"] == {"sigma_m": 0.2}
    assert pose({"x": 1, "y": 2})["uncertainty"] is None


def test_a_pose_in_the_wrong_form_is_refused_where_it_goes_wrong():
    for bad, code, place in (({"x": 1}, "missing_field", "pose.y"), ({"y": 1}, "missing_field", "pose.x"),
                             ({"x": 1, "y": 2, "frame": "wgs84"}, "invalid_field", "pose.frame"), ({"x": 1, "y": 2, "frame": "a b"}, "invalid_field", "pose.frame"),
                             ({"x": 1, "y": 2, "compass_deg": 3}, "invalid_field", "pose.compass_deg"), ({"x": 1, "y": 2, "alt": 3}, "invalid_field", "pose.alt"),
                             ({"x": 1, "y": 2, "lat": 3}, "missing_field", "pose.lon"),
                             ({"lat": 1}, "missing_field", "pose.lon"), ({"lon": 1}, "missing_field", "pose.lat"),
                             ({"lat": 1, "lon": 2, "yaw_deg": 3}, "invalid_field", "pose.yaw_deg"), ({"lat": 1, "lon": 2, "frame": "map"}, "invalid_field", "pose.frame"),
                             ({"lat": 1, "lon": 2, "z": 3}, "invalid_field", "pose.z"),
                             ({"ahead_m": 2}, "missing_field", "pose.from"), ({"turn_deg": 90}, "missing_field", "pose.from"),
                             ({"from": LOOK, "x": 1, "y": 2}, "invalid_field", "pose.x"), ({"from": LOOK, "yaw_deg": 3}, "invalid_field", "pose.yaw_deg"),
                             ({"from": LOOK, "lat": 1, "lon": 2}, "invalid_field", "pose.lat"), ({"from": LOOK, "compass_deg": 3}, "invalid_field", "pose.compass_deg"),
                             ({"yaw_deg": 90}, "invalid_field", "pose"), ({"sigma_m": 1}, "invalid_field", "pose"), ({"pitch_deg": 3}, "invalid_field", "pose"),
                             ("stay", "invalid_field", "pose")):
        error = refused({"pose": bad})
        assert (error.code, error.where) == (code, place), bad
        assert error.allowed, bad
    assert refused({"pose": "stay"}).allowed[-1] == '"same"'


def test_a_pose_from_a_look_that_is_not_known_names_the_five_latest_looks():
    error = refused({"pose": {"from": "r-nothing", "ahead_m": 1}})
    assert where(error) == ("unknown_look", "pose.from") and error.allowed == [f"{LOOK} (k12.jpg)", "r-002", "r-003"]
    assert where(refused({"pose": {"from": "k99.jpg"}}, world=World())) == ("unknown_look", "pose.from")
    assert refused({"pose": {"from": "k99.jpg"}}, world=World()).allowed == ["no look has been remembered yet"]


def test_the_origin_look_is_a_look_with_no_pose_in_a_new_place_and_nothing_special_to_compile():
    out = compile_({"seen": [{"id": "new", "kind": "mug", "at": {"ahead_m": 1}}]}, world=World())
    assert [r["attribute"] for r in out.rows] == ["loci.seen", "loci.kind", "loci.position"] and out.makes_look and out.relative


# --- a look annotated again ------------------------------------------------------------------------------------------------------

def test_a_call_with_look_cites_that_look_by_id_or_by_a_file_name_and_carries_its_world_time():
    for ref in (LOOK, "k12.jpg"):
        out = compile_({"look": ref, "seen": [{"id": "mug-1a2b", "state": "full"}], "note": "again"})
        assert (out.look, out.makes_look, out.files) == (LOOK, False, []) and out.time == stamps.parse(T0, "time")
        assert {row["valid_from"] for row in out.rows} == {out.time}
    corrected = compile_({"look": LOOK, "pose": {"x": 1, "y": 2, "yaw_deg": 0}, "mounts": {"front": {"pitch_deg": -60}}})
    assert [r["attribute"] for r in corrected.rows] == ["loci.pose", "loci.mounts"]


def test_a_look_that_is_not_known_is_unknown_look_naming_the_latest_five_and_files_sensor_and_time_cannot_go_with_it():
    error = refused({"look": "r-nothing", "note": "x"})
    assert where(error) == ("unknown_look", "look") and error.allowed == [f"{LOOK} (k12.jpg)", "r-002", "r-003"]
    for key, value in (("files", [EVIDENCE]), ("sensor", "front"), ("time", T)):
        error = refused({"look": LOOK, "note": "x", key: value})
        assert where(error) == ("invalid_field", key), key


# --- files and sensors ------------------------------------------------------------------------------------------------------------

def test_an_evidence_id_must_exist_and_a_path_needs_a_files_folder():
    (filing,) = compile_({"files": [EVIDENCE], "sensor": "front"}).files
    assert (filing.name, filing.path, filing.evidence, filing.sensor) == ("k12.jpg", None, EVIDENCE, "front")
    error = refused({"files": ["e-ffffffffffffffff"]})
    assert where(error) == ("unknown_evidence", "files[0]") and error.allowed == [EVIDENCE]
    error = refused({"files": ["k1.jpg"]})
    assert where(error) == ("no_files_folder", "files[0]") and "serve with --files DIR" in error.allowed


def test_a_cited_path_is_resolved_inside_the_files_folder(tmp_path):
    folder = (tmp_path / "files").resolve()
    (folder / "sub").mkdir(parents=True)
    (folder / "k1.jpg").write_bytes(b"one")
    (folder / "sub" / "k2.jpg").write_bytes(b"two")
    (tmp_path / "secret.txt").write_bytes(b"no")
    out = compile_({"files": ["k1.jpg", str(folder / "sub" / "k2.jpg"), "sub/../k1.jpg"], "sensor": "front"}, files=folder)
    assert [(f.name, f.sensor) for f in out.files] == [("k1.jpg", "front"), ("sub/k2.jpg", "front")]      # posix names; one file once
    assert where(refused({"files": ["../secret.txt"]}, files=folder)) == ("outside_files", "files[0]")
    assert refused({"files": [str(tmp_path / "secret.txt")]}, files=folder).code == "outside_files"
    assert refused({"files": ["nothing.jpg"]}, files=folder).code == "not_found"
    assert refused({"files": ["sub"]}, files=folder).code == "not_found"                              # a folder is not a file
    assert refused({"files": ["../nothing-either.jpg"]}, files=folder).code == "outside_files"
    assert where(refused({"files": ["k1.jpg", "nothing.jpg"]}, files=folder)) == ("not_found", "files[1]")


def test_a_file_over_the_limit_is_too_large(tmp_path, monkeypatch):
    folder = tmp_path.resolve()
    (folder / "big.bin").write_bytes(b"x" * 20)
    monkeypatch.setattr(contract, "FILE_MAX_BYTES", 10)
    assert where(refused({"files": ["big.bin"]}, files=folder)) == ("too_large", "files[0]")


def test_a_symlink_out_of_the_files_folder_is_outside(tmp_path):
    folder = (tmp_path / "files").resolve()
    folder.mkdir()
    (tmp_path / "secret.txt").write_bytes(b"no")
    try:
        os.symlink(tmp_path / "secret.txt", folder / "link.txt")
    except (OSError, NotImplementedError):
        pytest.skip("this machine cannot make symlinks")
    assert refused({"files": ["link.txt"]}, files=folder).code == "outside_files"


def test_the_sensor_of_a_file_is_named_or_the_one_sensor_the_setup_names_and_several_need_saying(tmp_path):
    folder = tmp_path.resolve()
    for name in ("a.jpg", "b.jpg"):
        (folder / name).write_bytes(b"x")
    sensors = lambda out: [f.sensor for f in out.files]
    error = refused({"files": ["a.jpg"]}, files=folder)                      # the known world states two sensors
    assert where(error) == ("missing_field", "sensor") and error.allowed[:2] == ["front", "rear"]
    assert sensors(compile_({"files": ["a.jpg", "b.jpg"], "sensor": "rear"}, files=folder)) == ["rear", "rear"]
    assert sensors(compile_({"files": ["a.jpg", "b.jpg"], "sensor": {"front": ["a.jpg"], "rear": ["b.jpg"]}}, files=folder)) == ["front", "rear"]
    assert sensors(compile_({"files": ["a.jpg", "b.jpg"], "sensor": {"rear": ["b.jpg", "a.jpg"]}}, files=folder)) == ["rear", "rear"]
    bare = World()
    assert sensors(compile_({"files": ["a.jpg"]}, files=folder, world=bare)) == [None], "no sensor stated: the file has none, so no cone"
    single = {"sensors": {"cam": {"hfov_deg": 70}}}
    assert sensors(compile_({"files": ["a.jpg"], "setup": single}, files=folder, world=bare)) == ["cam"], "this call's setup counts"
    assert sensors(compile_({"files": ["a.jpg"], "sensor": "cam", "setup": single}, files=folder, world=bare)) == ["cam"]


def test_a_sensor_that_no_setup_names_is_unknown_sensor_and_a_sensor_map_must_list_every_file_once(tmp_path):
    folder = tmp_path.resolve()
    for name in ("a.jpg", "b.jpg"):
        (folder / name).write_bytes(b"x")
    error = refused({"files": ["a.jpg"], "sensor": "side"}, files=folder)
    assert where(error) == ("unknown_sensor", "sensor") and error.allowed == ["front", "rear"]
    assert where(refused({"files": ["a.jpg"], "sensor": {"side": ["a.jpg"]}}, files=folder)) == ("unknown_sensor", "sensor.side")
    error = refused({"files": ["a.jpg"], "sensor": "front"}, files=folder, world=World())
    assert where(error) == ("unknown_sensor", "sensor") and "setup" in error.allowed[0]
    for sensor, place in (({"front": ["a.jpg"]}, "sensor"), ({"front": ["a.jpg", "b.jpg"], "rear": ["b.jpg"]}, "sensor.rear[0]"),
                          ({"front": ["a.jpg", "b.jpg", "c.jpg"]}, "sensor.front[2]")):
        assert where(refused({"files": ["a.jpg", "b.jpg"], "sensor": sensor}, files=folder)) == ("invalid_field", place), sensor
    assert where(refused({"sensor": "front", "note": "x"})) == ("invalid_field", "sensor")                # a sensor needs files


# --- mounts and setup -------------------------------------------------------------------------------------------------------------

def test_a_mount_override_names_a_sensor_the_setup_names_and_belongs_to_a_look():
    out = compile_({"files": [EVIDENCE], "sensor": "front", "mounts": {"front": {"pitch_deg": -60, "x": 0.1}}})
    (row,) = [r for r in out.rows if r["attribute"] == "loci.mounts"]
    assert row["value"] == {"front": {"pitch_deg": -60, "x": 0.1}} and row["subject"] == "self"
    error = refused({"files": [EVIDENCE], "sensor": "front", "mounts": {"gimbal": {"pitch_deg": -60}}})
    assert where(error) == ("unknown_sensor", "mounts.gimbal") and error.allowed == ["front", "rear"]
    via = compile_({"files": [EVIDENCE], "sensor": "gimbal", "setup": {"sensors": {"gimbal": {"hfov_deg": 60}}}, "mounts": {"gimbal": {"pitch_deg": -60}}})
    assert [r["attribute"] for r in via.rows] == ["loci.setup", "loci.mounts"]
    assert where(refused({"setup": {"body": {"r": 1}}, "mounts": {"front": {"x": 1}}})) == ("invalid_field", "mounts")


def test_a_setup_keeps_the_body_and_the_sensors_as_said_and_checks_what_a_schema_cannot():
    setup = {"body": {"w": 4.5, "d": 1.8, "h": 1.5}, "sensors": {"front-left": {"hfov_deg": 90, "vfov_deg": 67, "range_m": 6, "mount": {"x": 0.15, "pitch_deg": -10}}}}
    (row,) = compile_({"setup": setup}).rows
    assert row["value"] == setup and row["uncertainty"] is None and row["look"] is None
    for bad, place in (({"body": {"r": 1, "w": 2}}, "setup.body"), ({"body": {"r": 1, "d": 2}}, "setup.body"), ({"body": {"h": 2}}, "setup.body"),
                       ({"sensors": {"has space": {"hfov_deg": 90}}}, "setup.sensors"), ({"sensors": {"x" * 41: {"hfov_deg": 90}}}, "setup.sensors"),
                       ({"sensors": {"": {"hfov_deg": 90}}}, "setup.sensors")):
        assert where(refused({"setup": bad})) == ("invalid_field", place), bad
    assert compile_({"setup": {"body": {"w": 1}}}).rows[0]["value"] == {"body": {"w": 1}}                   # any of w and d
    assert compile_({"setup": {"body": {"r": 1, "h": 2}}}).rows[0]["value"] == {"body": {"r": 1, "h": 2}}


# --- positions ----------------------------------------------------------------------------------------------------------------------

def test_a_position_has_exactly_one_form_and_a_metric_one_names_its_frame():
    pose = {"x": 0, "y": 0, "yaw_deg": 0}
    row = compile_({"pose": pose, "seen": [{"id": "new", "kind": "mug", "at": {"x": 1, "y": 2, "z": 3, "sigma_m": 0.5}}]}).rows
    position = next(r for r in row if r["attribute"] == "loci.position")
    assert position["value"] == {"x": 1, "y": 2, "z": 3, "frame": "map"} and position["uncertainty"] == {"sigma_m": 0.5}
    for bad in ({"x": 1, "y": 2, "lat": 3, "lon": 4}, {"x": 1, "lat": 2}, {}, {"sigma_m": 1}, {"ahead_m": 1, "x": 1, "y": 1}):
        error = refused({"pose": pose, "seen": [{"id": "new", "kind": "mug", "at": bad}]})
        assert error.where == "seen[0].at" and error.code in ("invalid_field", "missing_field"), bad
    assert refused({"seen": [{"id": "new", "kind": "mug", "at": {"x": 1, "y": 2, "frame": "wgs84"}}]}).where == "seen[0].at.frame"
    # `frame` is no form's key: it qualifies x/y, so alone it asks for x and y, and beside another form it makes two forms.
    assert where(refused({"seen": [{"id": "new", "kind": "mug", "at": {"frame": "map"}}]})) == ("missing_field", "seen[0].at.x")
    assert where(refused({"seen": [{"id": "new", "kind": "mug", "at": {"frame": "map", "lat": 1, "lon": 2}}]})) == ("invalid_field", "seen[0].at")


def test_a_relative_position_needs_ahead_or_left_and_the_call_says_whether_it_holds_one():
    """The offset is stored as said; whether it is ahead of a pose with a yaw or kept in its look's own view frame is worked out
    when beliefs are derived (the reply names the view frame)."""
    relative = {"id": "new", "kind": "mug", "at": {"ahead_m": 2, "left_m": 0.5, "up_m": 1}}
    for observed in ({"seen": [relative]}, {"pose": {"x": 1, "y": 2}, "seen": [relative]}, {"pose": {"x": 1, "y": 2, "yaw_deg": 90}, "seen": [relative]}):
        out = compile_(observed)
        assert next(r for r in out.rows if r["attribute"] == "loci.position")["value"] == {"ahead_m": 2, "left_m": 0.5, "up_m": 1}
        assert out.relative is True
    assert compile_({"seen": [{"id": "new", "kind": "mug", "at": {"x": 1, "y": 2}}]}).relative is False
    assert compile_({"seen": [{"id": "new", "kind": "mug"}]}).relative is False
    looked = compile_({"not_seen": [{"near": {"ahead_m": 1}, "radius_m": 2}, {"in": "kitchen"}]})
    assert looked.relative is True and looked.rows[0]["value"]["near"] == {"ahead_m": 1}
    assert compile_({"not_seen": [{"near": {"x": 1, "y": 2}, "radius_m": 2}]}).relative is False
    for bad, place in (({"seen": [{"id": "new", "kind": "mug", "at": {"up_m": 1}}]}, "seen[0].at"),
                       ({"seen": [{"id": "new", "kind": "mug", "at": {"up_m": 1, "sigma_m": 0.1}}]}, "seen[0].at"),
                       ({"not_seen": [{"near": {"up_m": 1}, "radius_m": 2}]}, "not_seen[0].near")):
        error = refused(bad)
        assert where(error) == ("missing_field", place) and error.allowed == ["ahead_m", "left_m"], bad


# --- seen -----------------------------------------------------------------------------------------------------------------

def test_new_needs_a_kind_and_a_handle_shaped_unknown_id_is_refused_with_its_neighbours():
    error = refused({"seen": [{"id": "new"}]})
    assert where(error) == ("missing_field", "seen[0].kind") and error.allowed == ['{"id": "new", "kind": "mug"}']
    error = refused({"seen": [{"id": "mug-ffff"}]})
    assert where(error) == ("unknown_thing", "seen[0].id")
    assert error.allowed == ["mug-1a2b", "mug-9f00", "mug ffff"]         # the known handles sharing its kind slug, then the name
    assert refused({"seen": [{"id": "pen-ffff"}]}).allowed == ["door-3f2a", "mug-1a2b", "pen ffff"]    # else the latest
    assert refused({"not_seen": [{"id": "mug-ffff"}]}).where == "not_seen[0].id"


def test_ids_are_casefolded_aliases_resolve_and_a_digit_only_label_is_a_name():
    assert compile_({"seen": [{"id": "MUG-1A2B"}, {"id": "door-3f2a"}]}).handles == ["mug-1a2b", "door-3f2a"]
    assert compile_({"seen": [{"id": "alias-1a1a"}]}).handles == ["mug-1a2b"]
    made = compile_({"seen": [{"id": "Bay-0012", "kind": "bay"}]})
    assert made.created == [{"handle": made.handles[0], "name": "Bay-0012", "from": "seen"}]
    assert claims.is_handle(made.handles[0]) and made.handles[0].split("-")[0] == "bay" and made.handles[0].count("-") == 1


def test_a_thing_the_agent_names_gets_its_handle_from_its_kind_and_keeps_the_whole_name():
    made = compile_({"seen": [{"id": "packing table right ahead", "kind": "Packing Table"}]})
    assert made.handles[0].rsplit("-", 1)[0] == "packing-table" and made.created[0]["name"] == "packing table right ahead"
    unkinded = compile_({"seen": [{"id": "packing table right ahead"}]}).handles[0]
    assert unkinded.rsplit("-", 1)[0] == "packing-table-right-ahea", "with no kind the name is its kind (edge rule E6)"


def test_an_unknown_name_makes_one_thing_with_a_name_claim_and_no_kind_claim():
    out = compile_({"region": "Kitchen", "seen": [{"id": "new", "kind": "mug", "in": "garage", "on": " Garage"}]})
    garage = next(c["handle"] for c in out.created if c["name"] == "garage")
    assert [c["from"] for c in out.created] == ["in"]                           # the kitchen is known; one garage, made once
    assert [(r["attribute"], r["value"]) for r in out.rows if r["subject"] == garage] == [("loci.name", "garage")]
    assert {"in": garage} in [r["value"] for r in out.rows if r["attribute"] == "loci.in"]
    only_name = compile_({"seen": [{"id": "pantry", "state": "tidy"}]})
    pantry = only_name.handles[0]
    assert [r["attribute"] for r in only_name.rows if r["subject"] == pantry] == ["loci.name", "loci.seen", "loci.state"]
    kinded = compile_({"seen": [{"id": "pantry", "kind": "room"}]})
    assert [r["attribute"] for r in kinded.rows if r["subject"] == kinded.handles[0]] == ["loci.name", "loci.seen", "loci.kind"]


def test_one_name_used_twice_in_one_call_is_one_thing():
    out = compile_({"region": "porch", "seen": [{"id": "new", "kind": "mug", "in": "Porch"}, {"id": "new", "kind": "pen", "on": "porch"}]})
    assert len(out.created) == 1 and out.created[0]["from"] == "region"
    assert len({r["value"]["in"] for r in out.rows if r["attribute"] == "loci.in"}) == 1


def test_an_unknown_handle_shaped_reference_in_a_relation_is_refused():
    assert where(refused({"seen": [{"id": "new", "kind": "mug", "in": "room-ffff"}]})) == ("unknown_thing", "seen[0].in")
    assert where(refused({"seen": [{"id": "new", "kind": "mug", "connects": ["door-3f2a", "room-ffff"]}]})) == \
        ("unknown_thing", "seen[0].connects[1]")
    assert where(refused({"region": "room-ffff"})) == ("unknown_thing", "region")


@pytest.mark.parametrize("name, spaced", [("north-face", "north face"), ("food-court-cafe", "food court cafe"), ("aisle-00a1", "aisle 00a1"),
                                          ("Dead-Beef", "Dead Beef")])
def test_a_name_shaped_like_a_handle_is_refused_with_the_reason_and_the_spaced_name_is_accepted(name, spaced):
    """`north-face` is hex after its dash (f, a, c, e), so it is read as a handle that names nothing: the error says so and offers
    the same words with spaces, which are a name (edge rule E5)."""
    for observed, place in (({"region": name}, "region"), ({"seen": [{"id": name, "kind": "area"}]}, "seen[0].id"),
                            ({"seen": [{"id": "new", "kind": "mug", "in": name}]}, "seen[0].in"),
                            ({"seen": [{"id": "new", "kind": "mug", "on": name}]}, "seen[0].on"),
                            ({"not_seen": [{"in": name}]}, "not_seen[0].in")):
        error = refused(observed)
        assert where(error) == ("unknown_thing", place)
        assert "shape of a handle" in error.message and "with spaces" in error.message and error.allowed[-1] == spaced
        assert not claims.is_handle(spaced)
        made = compile_(json.loads(json.dumps(observed).replace(name, spaced))).created
        assert [made_["name"] for made_ in made if made_["name"] == spaced] == [spaced]
    assert refused({"region": "north-face"}).allowed[:-1] == ["door-3f2a", "mug-1a2b"]     # the neighbours stay in front of it


def test_a_thing_may_appear_once_in_seen():
    for items in ([{"id": "mug-1a2b"}, {"id": "MUG-1A2B"}], [{"id": "mug-1a2b"}, {"id": "alias-1a1a"}],
                  [{"id": "attic"}, {"id": " Attic"}], [{"id": "mug-1a2b"}, {"id": "mug-1a2b", "state": "full"}]):
        error = refused({"seen": items})
        assert where(error) == ("duplicate_in_seen", "seen[1].id") and error.allowed == ["one item per thing"]
    twins = compile_({"seen": [{"id": "new", "kind": "mug"}, {"id": "new", "kind": "mug"}]}).handles
    assert twins[0] != twins[1]                                                   # two "new" are two things


def test_a_size_is_a_radius_or_a_box_never_both_and_its_doubt_needs_a_size():
    assert where(refused({"seen": [{"id": "new", "kind": "mug", "size_m": {"r": 1, "w": 1}}]})) == ("invalid_field", "seen[0].size_m")
    assert where(refused({"seen": [{"id": "new", "kind": "mug", "size_m": {"sigma_m": 0.1}}]})) == ("invalid_field", "seen[0].size_m.sigma_m")
    rows = compile_({"seen": [{"id": "new", "kind": "mug", "size_m": {"r": 0.05, "sigma_m": 0.01}}]}).rows
    size = next(r for r in rows if r["attribute"] == "loci.size")
    assert (size["value"], size["uncertainty"]) == ({"r": 0.05}, {"sigma_m": 0.01})


def test_a_yaw_is_kept_as_said_with_its_doubt_and_a_doubt_alone_is_refused():
    rows = compile_({"seen": [{"id": "new", "kind": "box", "yaw_deg": 30, "yaw_sigma_deg": 5}, {"id": "new", "kind": "box", "yaw_deg": -90}]}).rows
    yaws = [(r["value"], r["uncertainty"]) for r in rows if r["attribute"] == "loci.yaw"]
    assert yaws == [(30, {"yaw_sigma_deg": 5}), (-90, None)]
    assert where(refused({"seen": [{"id": "new", "kind": "box", "yaw_sigma_deg": 5}]})) == ("invalid_field", "seen[0].yaw_sigma_deg")


def test_free_corridors_are_one_claim_of_the_robot_as_said():
    free = [{"ahead_m": 2.5, "width_m": 0.8}, {"ahead_m": 1, "width_m": 0.5, "bearing_deg": 90}]
    (row,) = compile_({"free": free}).rows
    assert (row["subject"], row["attribute"], row["value"]) == ("self", "loci.free", free)


def test_confidence_becomes_the_probability_of_the_sighting_and_the_kind():
    rows = compile_({"seen": [{"id": "new", "kind": "mug", "confidence": 0.8}]}).rows
    assert [(r["attribute"], r["uncertainty"]) for r in rows] == [("loci.seen", {"p": 0.8}), ("loci.kind", {"p": 0.8})]


# --- not_seen, same, different --------------------------------------------------------------------------------------------

def test_not_seen_is_exactly_one_of_id_in_or_near_and_near_needs_a_radius():
    for bad, place in (({}, "not_seen[0]"), ({"id": "mug-1a2b", "in": "kitchen"}, "not_seen[0]"),
                       ({"near": {"x": 1, "y": 1}}, "not_seen[0].radius_m"), ({"in": "kitchen", "radius_m": 1}, "not_seen[0].radius_m"),
                       ({"id": "mug-1a2b", "kinds": ["cat"]}, "not_seen[0].kinds")):
        assert refused({"not_seen": [bad]}).where == place, bad
    rows = compile_({"not_seen": [{"id": "mug-1a2b"}, {"in": "kitchen", "kinds": ["cat"]}, {"in": "kitchen"},
                                  {"near": {"x": 1, "y": 2, "sigma_m": 0.3}, "radius_m": 4, "kinds": ["mug"]}]}).rows
    assert [(r["subject"], r["attribute"], r["value"], r["uncertainty"]) for r in rows] == [
        ("mug-1a2b", "loci.absent", {}, None), ("kitchen-4c1d", "loci.looked", {"kinds": ["cat"]}, None),
        ("kitchen-4c1d", "loci.looked", {}, None),
        ("place", "loci.looked", {"near": {"x": 1, "y": 2, "frame": "map"}, "radius_m": 4, "kinds": ["mug"]}, {"sigma_m": 0.3})]


def test_an_absence_by_an_unknown_name_is_refused_but_a_space_by_name_is_made():
    assert where(refused({"not_seen": [{"id": "the cat"}]})) == ("unknown_thing", "not_seen[0].id")
    made = compile_({"not_seen": [{"in": "attic"}]})
    assert made.created[0]["from"] == "not_seen" and made.rows[0]["attribute"] == "loci.name"


def test_same_and_different_name_two_things_that_exist():
    out = compile_({"same": [["mug-1a2b", "mug-9f00"]], "different": [["door-3f2a", "alias-1a1a"]]})
    assert [(r["subject"], r["attribute"], r["value"]) for r in out.rows] == [
        ("mug-9f00", "loci.same_as", {"other": "mug-1a2b"}), ("alias-1a1a", "loci.different", {"other": "door-3f2a"})]   # as named
    assert where(refused({"same": [["mug-1a2b", "mug-ffff"]]})) == ("unknown_thing", "same[0][1]")
    assert where(refused({"different": [["nobody", "mug-1a2b"]]})) == ("unknown_thing", "different[0][0]")


def test_a_same_that_names_one_thing_twice_writes_nothing_and_says_so():
    """Already joined (an alias and its canonical handle, or a name of it), or the same handle twice: it is true already. The pair
    writes no row, the note names it, and a call holding only such pairs is accepted with no rows."""
    for pair in (["mug-1a2b", "MUG-1A2B"], ["alias-1a1a", "mug-1a2b"], ["mug-1a2b", "alias-1a1a"], ["kitchen", "kitchen-4c1d"]):
        out = compile_({"same": [pair]})
        assert out.rows == [] and out.notes == ["same[0]: already one thing"] and out.touched == [], pair
    out = compile_({"same": [["mug-1a2b", "mug-9f00"], ["door-3f2a", "DOOR-3F2A"], ["mug-9f00", "keys-0b2c"]], "note": "x"})
    assert out.notes == ["same[1]: already one thing"]
    assert [(r["subject"], r["value"]["other"]) for r in out.rows if r["attribute"] == "loci.same_as"] == \
        [("mug-9f00", "mug-1a2b"), ("keys-0b2c", "mug-9f00")]
    assert out.touched == ["mug-1a2b", "mug-9f00", "keys-0b2c"]
    assert compile_({"seen": [{"id": "mug-1a2b"}]}).notes == []


def test_a_different_takes_a_known_handle_as_itself_so_it_can_undo_a_join():
    """`alias-1a1a` is joined to `mug-1a2b`: `same` resolves to the canonical thing, `different` writes the pair as named. A name
    still means the thing it names, so naming a joined pair by one handle and the name of the other is the same thing twice."""
    out = compile_({"different": [["mug-1a2b", "alias-1a1a"]]})
    assert [(r["subject"], r["attribute"], r["value"]) for r in out.rows] == [("alias-1a1a", "loci.different", {"other": "mug-1a2b"})]
    assert out.notes == [] and out.touched == ["mug-1a2b", "alias-1a1a"]
    upper = compile_({"different": [["ALIAS-1A1A ", " Mug-1a2b"]]})
    assert [(r["subject"], r["value"]["other"]) for r in upper.rows] == [("mug-1a2b", "alias-1a1a")]
    for pair, place in ((["mug-1a2b", "MUG-1A2B"], "different[0]"), (["kitchen", "kitchen-4c1d"], "different[0]")):
        error = refused({"different": [pair]})
        assert where(error) == ("same_thing", place) and error.allowed == ["two different handles"], pair
    assert compile_({"same": [["alias-1a1a", "mug-9f00"]]}).rows[0]["value"] == {"other": "mug-1a2b"}          # same joins the canonical thing


# --- the golden example ---------------------------------------------------------------------------------------------------------

def test_a_vacuum_robots_first_and_later_look_compile_to_these_exact_claim_lists(tmp_path):
    """LEDGER-AND-MENTAL-MAP §3: a first look (the files, a setup, a sofa) and a later one (a pose, a sock, a known chair, free space,
    a thing looked for and not found). Handles are made at random, so they are named by what the call made."""
    root = tmp_path.resolve()
    for name in ("k0.jpg", "k12.jpg"):
        (root / name).write_bytes(name.encode())
    bare = World()
    first = compile_({"files": ["k0.jpg"], "time": T,
                      "setup": {"body": {"r": 0.18, "h": 0.1},
                                "sensors": {"front": {"hfov_deg": 90, "vfov_deg": 67, "range_m": 6, "mount": {"x": 0.15, "z": 0.08, "pitch_deg": -10}}}},
                      "seen": [{"id": "new", "kind": "sofa", "at": {"ahead_m": 3.0, "left_m": 0.5, "sigma_m": 0.3}, "size_m": {"w": 2, "d": 0.9, "h": 0.8}}]},
                     files=root, world=bare)
    (sofa,) = first.handles
    assert first.makes_look and first.look is None and first.time == "2026-12-14T09:40:05.000000Z" and first.relative
    assert [(f.name, f.sensor, f.evidence) for f in first.files] == [("k0.jpg", "front", None)] and first.files[0].path == root / "k0.jpg"
    assert [(r["subject"] if r["subject"] != sofa else "sofa", r["attribute"], r["value"], r["uncertainty"], r.get("look", "own")) for r in first.rows] == [
        ("self", "loci.setup", {"body": {"r": 0.18, "h": 0.1}, "sensors": {"front": {"hfov_deg": 90, "vfov_deg": 67, "range_m": 6,
                                                                                    "mount": {"x": 0.15, "z": 0.08, "pitch_deg": -10}}}}, None, None),
        ("sofa", "loci.seen", {}, None, "own"), ("sofa", "loci.kind", "sofa", None, "own"),
        ("sofa", "loci.position", {"ahead_m": 3.0, "left_m": 0.5}, {"sigma_m": 0.3}, "own"),
        ("sofa", "loci.size", {"w": 2, "d": 0.9, "h": 0.8}, None, "own")]
    # the later look: a world that has the sofa, the chair and the cat's handle, and the same setup
    world = World()
    world.run(T0, files=[], setup={"sensors": {"front": {"hfov_deg": 90}}},
              seen=[{"id": "chair-1a2b", "kind": "chair"}, {"id": "cat-3c4d", "kind": "cat"}])
    later = compile_({"files": ["k12.jpg"], "time": "2026-12-14T09:50:05Z",
                      "pose": {"x": 1.2, "y": 0.4, "yaw_deg": 90, "sigma_m": 0.1, "yaw_sigma_deg": 5},
                      "seen": [{"id": "new", "kind": "sock", "attributes": {"colour": "blue"}, "at": {"ahead_m": 0.8, "left_m": -0.2, "sigma_m": 0.1}},
                               {"id": "chair-1a2b", "at": {"ahead_m": 1.5, "left_m": 0.6, "sigma_m": 0.15}}],
                      "free": [{"ahead_m": 0.7, "width_m": 0.5}], "not_seen": [{"id": "cat-3c4d"}]}, files=root, world=world)
    sock, chair = later.handles
    assert later.fresh == {sock} and later.touched == [sock, chair, "cat-3c4d"] and later.files[0].sensor == "front"
    named = {sock: "sock", chair: "chair"}
    assert [(named.get(r["subject"], r["subject"]), r["attribute"], r["value"], r["uncertainty"]) for r in later.rows] == [
        ("self", "loci.pose", {"x": 1.2, "y": 0.4, "yaw_deg": 90, "frame": "map"}, {"sigma_m": 0.1, "yaw_sigma_deg": 5}),
        ("sock", "loci.seen", {}, None), ("sock", "loci.kind", "sock", None), ("sock", "loci.attributes", {"colour": "blue"}, None),
        ("sock", "loci.position", {"ahead_m": 0.8, "left_m": -0.2}, {"sigma_m": 0.1}),
        ("chair", "loci.seen", {}, None), ("chair", "loci.position", {"ahead_m": 1.5, "left_m": 0.6}, {"sigma_m": 0.15}),
        ("self", "loci.free", [{"ahead_m": 0.7, "width_m": 0.5}], None), ("cat-3c4d", "loci.absent", {}, None)]
    assert {r["valid_from"] for r in later.rows} == {later.time} and later.time == "2026-12-14T09:50:05.000000Z"
    assert {r["kind"] for r in later.rows} == {"observation"} and {r["kind"] for r in first.rows if r["attribute"] == "loci.setup"} == {"declaration"}
