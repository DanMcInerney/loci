"""The write path of a look (LEDGER-AND-MENTAL-MAP §3.1) at its strongest boundary, `Memory.remember` over a real ledger: a call is one
look with the run's id and its claims cite it; a setup alone is a declaration; a refused call leaves nothing, not a look and not a copied
file; an earlier look annotated again cites that look, resolves against its pose and is one estimate with what it replaces."""
from __future__ import annotations

import json
import sqlite3
from pathlib import Path

import pytest

import loci
from loci import claims
from loci.errors import LociError

T0 = 1_767_600_000.0
SETUP = {"body": {"r": 0.18}, "sensors": {"front": {"hfov_deg": 90}, "rear": {"hfov_deg": 90}}}


def sql(place: Path, query: str, *args):
    connection = sqlite3.connect(f"{(place / 'ledger.sqlite').as_uri()}?mode=ro", uri=True)
    try:
        return connection.execute(query, args).fetchall()
    finally:
        connection.close()


def refused(call, *args, **kwargs) -> LociError:
    with pytest.raises(LociError) as error:
        call(*args, **kwargs)
    return error.value


def place_state(memory) -> tuple:
    """Everything a write could leave: the rows of every table and the files copied into the place."""
    tables = [sql(memory.root, f"SELECT count(*) FROM {table}")[0][0] for table in ("runs", "looks", "claims", "evidence")]
    return (*tables, sorted(path.name for path in (memory.root / "evidence").rglob("*") if path.is_file()) if (memory.root / "evidence").exists() else [])


def position(memory, handle: str, **question) -> dict:
    return memory.recall({"id": handle, **question}).data["items"][0]["position"]


# --- a call is a look ------------------------------------------------------------------------------------------------------------

def test_a_call_makes_one_look_with_its_runs_id_and_world_time_and_every_claim_cites_it_but_the_setup(tmp_path, files):
    with loci.open(tmp_path / "home", files=files) as mem:
        reply = mem.remember({"time": "2026-12-14T09:40:05Z", "files": ["k1.jpg", "k2.jpg"], "sensor": {"front": ["k1.jpg"], "rear": ["k2.jpg"]},
                              "setup": SETUP, "pose": {"x": 1, "y": 2, "yaw_deg": 90}, "free": [{"ahead_m": 1, "width_m": 1}],
                              "seen": [{"id": "new", "kind": "mug"}], "note": "n"}, detail=True)
        run = reply.data["observation"]
        ((look_id, t, files_json, recorded_at),) = sql(mem.root, "SELECT id, t, files, recorded_at FROM looks")
        assert look_id == run == reply.data["look"] and t == "2026-12-14T09:40:05.000000Z" and recorded_at <= reply.data["recorded_at"]
        rows = json.loads(files_json)
        assert [(row["name"], row["sensor"]) for row in rows] == [("k1.jpg", "front"), ("k2.jpg", "rear")]
        assert [row["evidence"] for row in rows] == [row[0] for row in sql(mem.root, "SELECT id FROM evidence ORDER BY name")]
        cited = {attribute: look for attribute, look in sql(mem.root, "SELECT attribute, look FROM claims")}
        assert cited["loci.setup"] is None and {look for attribute, look in cited.items() if attribute != "loci.setup"} == {run}
        assert {claim.look for claim in mem.claims if claim.attribute != "loci.setup"} == {run}


def test_a_call_with_nothing_but_a_note_is_still_a_look_with_no_files(memory):
    run = memory.remember({"time": T0, "note": "n"}).data["observation"]
    assert sql(memory.root, "SELECT id, files FROM looks") == [(run, "[]")]
    assert [look.id for look in memory.beliefs().looks.all()] == [run]


def test_a_setup_alone_is_a_declaration_it_makes_no_look_cites_none_and_is_never_the_origin(memory):
    declared = memory.remember({"setup": SETUP}, detail=True)
    assert declared.data["files"] == [] and sql(memory.root, "SELECT count(*) FROM looks") == [(0,)]
    assert sql(memory.root, "SELECT attribute, look FROM claims") == [("loci.setup", None)]
    first = memory.remember({"time": T0, "note": "first look"}).data["observation"]
    assert memory.beliefs().looks.look(first).origin, "the first look after a declaration is still the origin"
    assert sorted(memory.beliefs().looks.setup.sensors) == ["front", "rear"]


def test_a_setup_given_with_a_look_cites_no_look_and_the_look_may_use_it_at_once(memory, files):
    memory.files = files.resolve()
    reply = memory.remember({"time": T0, "files": ["k1.jpg"], "sensor": "front", "setup": SETUP})
    (view,) = memory.beliefs().looks.look(reply.data["observation"]).views
    assert view.sensor == "front"
    assert sql(memory.root, "SELECT look FROM claims WHERE attribute = 'loci.setup'") == [(None,)]


def test_a_files_media_type_comes_from_its_name_and_a_gif_is_an_image(memory, files):
    memory.files = files.resolve()
    for name in ("clip.gif", "scan.bin"):
        (files / name).write_bytes(b"GIF89a" + name.encode())
    look = memory.remember({"files": ["clip.gif", "scan.bin", "k1.jpg"]}).data["observation"]
    assert [(file.name, file.media_type) for file in memory.beliefs().looks.look(look).files] == [
        ("clip.gif", "image/gif"), ("scan.bin", "application/octet-stream"), ("k1.jpg", "image/jpeg")]


# --- a refused call leaves nothing -------------------------------------------------------------------------------------------------------

def test_a_refused_call_leaves_no_look_no_claim_and_no_copied_file(memory, files):
    memory.files = files.resolve()
    memory.remember({"time": T0, "note": "first"})
    before = place_state(memory)
    for bad in ({"files": ["k1.jpg"], "pose": {"x": 1}},                                         # a good file, then a bad pose
                {"files": ["k1.jpg", "nothing.jpg"], "note": "x"},
                {"files": ["k1.jpg"], "sensor": "front", "note": "x"},                           # no setup names a sensor
                {"files": ["k1.jpg"], "setup": {"body": {"r": 1, "w": 1}}},
                {"files": ["k1.jpg"], "seen": [{"id": "mug-ffff"}]},                             # an unknown handle, after the file was read
                {"pose": {"from": "r-nothing", "ahead_m": 1}}, {"look": "r-nothing", "note": "x"},
                {"look": "k1.jpg", "note": "x"}):                                                # no look holds k1.jpg yet
        with pytest.raises(LociError):
            memory.remember({"time": T0 + 10, **bad})
        assert place_state(memory) == before, bad


def test_unknown_look_and_unknown_sensor_name_what_is_allowed(memory, files):
    memory.files = files.resolve()
    memory.remember({"time": T0, "files": ["k1.jpg"], "setup": {"sensors": {"cam": {"hfov_deg": 80}}}})
    first = memory.remember({"time": T0 + 5, "files": ["k2.jpg"]}).data["observation"]
    error = refused(memory.remember, {"look": "k9.jpg", "note": "x"})
    assert (error.code, error.where) == ("unknown_look", "look") and error.allowed[-1] == f"{first} (k2.jpg)" and len(error.allowed) == 2
    error = refused(memory.remember, {"files": ["k1.jpg"], "sensor": "front"})
    assert (error.code, error.where, error.allowed) == ("unknown_sensor", "sensor", ["cam"])
    error = refused(memory.remember, {"look": first, "mounts": {"front": {"x": 1}}})
    assert (error.code, error.where, error.allowed) == ("unknown_sensor", "mounts.front", ["cam"])
    assert memory.remember({"look": first, "mounts": {"cam": {"x": 1}}}).data["look"] == first


# --- one estimate per (look, thing) -------------------------------------------------------------------------------------------------------

def mug_at(x: float) -> dict:
    return {"id": "new", "kind": "mug", "at": {"x": x, "y": 0, "sigma_m": 0.1}}


def test_annotating_a_look_again_replaces_its_estimate_instead_of_fusing_a_second_one_and_known_at_keeps_the_history(memory):
    first = memory.remember({"time": T0, "seen": [mug_at(1.0)]}).data
    mug = first["handles"][0]
    again = memory.remember({"look": first["observation"], "seen": [{"id": mug, "at": {"x": 1.4, "y": 0, "sigma_m": 0.1}}]}).data
    now = position(memory, mug)
    assert (now["x"], now["estimates"], now["sigma_m"]) == (pytest.approx(1.4), 1, pytest.approx(0.1)), "one estimate, not a fusion of two"
    then = position(memory, mug, known_at=first["recorded_at"])
    assert (then["x"], then["estimates"]) == (pytest.approx(1.0), 1)
    third = memory.remember({"time": T0 + 60, "seen": [{"id": mug, "at": {"x": 1.4, "y": 0, "sigma_m": 0.1}}]}).data
    assert position(memory, mug)["estimates"] == 2, "a different look is another estimate, and does fuse"
    assert again["observation"] != first["observation"] != third["observation"]
    assert len([claim for claim in memory.claims if claim.attribute == "loci.position"]) == 3, "the record keeps every claim"


def test_the_estimate_of_a_look_is_kept_when_its_replacement_is_forgotten(memory):
    first = memory.remember({"time": T0, "seen": [mug_at(1.0)]}).data
    mug = first["handles"][0]
    again = memory.remember({"look": first["observation"], "seen": [{"id": mug, "at": {"x": 5.0, "y": 0, "sigma_m": 0.1}}]}).data
    assert position(memory, mug)["x"] == pytest.approx(5.0)
    memory.forget({"observation": again["observation"], "reason": "the second look was wrong"})
    assert position(memory, mug)["x"] == pytest.approx(1.0)


def test_a_re_annotation_resolves_a_relative_position_against_the_old_looks_pose_never_the_runs(memory):
    """The old look faced left (yaw 90) at (0, 0): 2 m ahead is (0, 2). The re-annotation has no pose of its own and cannot: it is
    written in a place whose latest look faces another way."""
    old = memory.remember({"time": T0, "pose": {"x": 0, "y": 0, "yaw_deg": 90}, "seen": [{"id": "new", "kind": "mug"}]}).data
    memory.remember({"time": T0 + 100, "pose": {"x": 50, "y": 50, "yaw_deg": 0}, "note": "elsewhere"})
    mug = old["handles"][0]
    memory.remember({"look": old["observation"], "seen": [{"id": mug, "at": {"ahead_m": 2, "sigma_m": 0.1}}]})
    assert (position(memory, mug)["x"], position(memory, mug)["y"]) == pytest.approx((0.0, 2.0), abs=1e-9)


def test_a_re_annotation_of_a_look_with_no_pose_stays_in_that_looks_view_frame_and_the_reply_names_it(memory):
    memory.remember({"time": T0 - 10, "note": "start"})                               # the origin
    old = memory.remember({"time": T0, "seen": [{"id": "new", "kind": "mug", "at": {"ahead_m": 1, "sigma_m": 0.1}}]}).data
    again = memory.remember({"look": old["observation"], "seen": [{"id": old["handles"][0], "at": {"ahead_m": 3, "sigma_m": 0.1}}]})
    assert again.data["view_frame"] == f"view-{old['observation']}" == position(memory, old["handles"][0])["frame"]
    assert position(memory, old["handles"][0])["x"] == pytest.approx(3.0) and again.data["view_frame"] in again.text


def test_a_second_pose_for_a_look_replaces_the_first_and_notes_and_absences_are_kept_by_what_they_say(memory):
    first = memory.remember({"time": T0, "pose": {"x": 0, "y": 0, "yaw_deg": 0}, "note": "one", "not_seen": [{"near": {"x": 0, "y": 0}, "radius_m": 1}]}).data
    memory.remember({"look": first["observation"], "pose": {"x": 3, "y": 0, "yaw_deg": 0}, "note": "two",
                     "not_seen": [{"near": {"x": 0, "y": 0}, "radius_m": 1}, {"near": {"x": 9, "y": 9}, "radius_m": 1}]})
    memory.remember({"look": first["observation"], "note": "two"})
    assert memory.beliefs().looks.look(first["observation"]).body.position == (3.0, 0.0, 0.0)
    kept = [(claim.attribute, json.dumps(claim.value, sort_keys=True)) for claim in claims.standing(memory.beliefs().core.claims)
            if claim.look == first["observation"]]
    assert sorted(value for attribute, value in kept if attribute == "loci.note") == ['"one"', '"two"'], "a note stays; the same note twice is one"
    assert len([1 for attribute, _ in kept if attribute == "loci.looked"]) == 2, "an area looked over stays; the same area twice is one"
    assert len([1 for attribute, _ in kept if attribute == "loci.pose"]) == 1


def test_a_correction_through_the_canonical_handle_replaces_the_estimate_made_through_an_alias(memory):
    """Regression (review M12): one estimate per (look, thing) was keyed by the handle as written, so after a `same` a re-annotation
    through the canonical handle left both estimates standing at that look."""
    memory.remember({"time": T0 - 10, "note": "start"})
    first = memory.remember({"time": T0, "seen": [mug_at(1.0)]}).data
    a = first["handles"][0]
    look = memory.remember({"time": T0 + 10, "seen": [mug_at(5.0)]}).data
    b = look["handles"][0]
    memory.remember({"same": [[a, b]]})
    canonical = memory.beliefs().resolve(b)
    assert canonical == memory.beliefs().resolve(a) and {a, b} <= memory.beliefs().group(canonical)
    memory.remember({"look": look["observation"], "seen": [{"id": canonical, "at": {"x": 7, "y": 0, "sigma_m": 0.1}}]})
    here = [claim for claim in memory.beliefs().core.claims if claim.look == look["observation"] and claim.attribute == "loci.position"]
    assert [claim.value["x"] for claim in here] == [7], "the correction replaced what the alias said at that look"
    other = [claim.value["x"] for claim in memory.beliefs().core.claims if claim.look == first["observation"] and claim.attribute == "loci.position"]
    assert other == [1.0], "the other look's estimate stands"


def test_two_things_seen_at_one_look_and_then_joined_stay_two_estimates_of_one(memory):
    """A call's own claims never replace each other: the agent saw two items at one look and said they were one thing."""
    memory.remember({"time": T0 - 10, "note": "start"})
    seen = memory.remember({"time": T0, "seen": [mug_at(1.0), mug_at(1.4)]}).data
    a, b = seen["handles"]
    memory.remember({"same": [[a, b]]})
    here = [claim.value["x"] for claim in memory.beliefs().core.claims if claim.look == seen["observation"] and claim.attribute == "loci.position"]
    assert sorted(here) == [1.0, 1.4]


# --- forgetting a look -------------------------------------------------------------------------------------------------------------------

def test_forgetting_a_run_withdraws_what_it_said_never_its_look_or_its_files_and_forgetting_the_forget_restores_it(memory, files):
    memory.files = files.resolve()
    run = memory.remember({"time": T0, "files": ["k1.jpg"], "pose": {"x": 1, "y": 2, "yaw_deg": 0}, "seen": [mug_at(1.0)]}).data["observation"]
    undo = memory.forget({"observation": run, "reason": "r"}).data["observation"]
    looks = memory.beliefs().looks
    assert memory.claims == [] and [look.id for look in looks.all()] == [run] and looks.look(run).files[0].name == "k1.jpg"
    assert looks.look(run).origin and looks.look(run).body.position == (0.0, 0.0, 0.0), "with its pose forgotten the look is the origin"
    assert sql(memory.root, "SELECT count(*) FROM looks") == [(1,)] and sql(memory.root, "SELECT count(*) FROM evidence") == [(1,)]
    memory.forget({"observation": undo, "reason": "restore"})
    assert memory.beliefs().looks.look(run).body.position == (1.0, 2.0, 0.0) and not memory.beliefs().looks.look(run).origin
