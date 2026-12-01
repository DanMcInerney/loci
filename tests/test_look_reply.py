"""The reply to a `remember` through `Memory` (LEDGER-AND-MENTAL-MAP §3.1, §4; TROUBLESHOOT-ROUND-2 §1.2): a look costs the agent a
short line however much is known, whatever it prints to name something is accepted back, and the places made here are real
stage 1 places. The wording rules (order, caps, each optional line) are pinned in test_remembered.py over hand-worked beliefs."""
from __future__ import annotations

import re
from pathlib import Path

import pytest

import loci

SETUP = {"body": {"r": 0.18, "h": 0.1}, "sensors": {"front": {"hfov_deg": 90, "vfov_deg": 67, "range_m": 6}}}
HANDLE = re.compile(r"\b[a-z]+(?:-[a-z0-9]+)*-[0-9a-f]{4,6}\b")


@pytest.fixture
def frames(tmp_path: Path) -> Path:
    folder = tmp_path / "frames"
    folder.mkdir()
    for number in range(30):
        (folder / f"k{number}.jpg").write_bytes(b"\xff\xd8\xff" + f"frame {number}".encode())
    return folder


@pytest.fixture
def place(tmp_path: Path, frames: Path):
    with loci.open(tmp_path / "home", files=frames) as opened:
        yield opened


def box(distance: float, kind: str = "box") -> dict:
    return {"id": "new", "kind": kind, "at": {"ahead_m": distance, "left_m": 0.0, "sigma_m": 0.1}}


def handles_in(text: str) -> list[str]:
    return [found for found in HANDLE.findall(text) if not found.startswith("r-")]


def test_a_look_with_nothing_to_add_is_one_short_line_however_many_things_are_known(place):
    """Round 1's reply echoed every handle, 181 tokens a frame; now it names the look and at most three things."""
    first = place.remember({"files": ["k0.jpg"], "setup": SETUP, "seen": [box(1.0 + index * 0.4) for index in range(12)], "detail": True})
    known = first.data["handles"]
    assert len(known) == 12 and first.text.count("\n") == 0
    plain = place.remember({"files": ["k1.jpg"], "pose": "same", "detail": True})
    assert plain.text.count("\n") == 0 and len(plain.text) < 250
    assert plain.text.startswith("k1.jpg.") and plain.data["observation"].startswith("r-")
    named = handles_in(plain.text)
    assert len(named) == 3 and plain.data["handles"] == []
    assert named == [item["id"] for item in plain.data["in_cone"]] == known[:3], "the nearest first: the order they were placed ahead"


def test_a_new_thing_is_named_with_its_seen_index_and_what_a_reply_prints_is_accepted_back(place):
    first = place.remember({"files": ["k0.jpg"], "setup": SETUP, "seen": [box(2.0, "sofa")], "detail": True})
    sofa = first.data["handles"][0]
    second = place.remember({"files": ["k1.jpg"], "pose": "same", "seen": [{"id": sofa}, box(1.0, "sock")], "detail": True})
    sock = second.data["handles"][1]
    assert f"New: seen[1] {sock}." in second.text and "seen[0]" not in second.text
    assert sofa not in second.text, "a thing the agent already named is not echoed back"
    assert sock in place.recall({"id": sock}).text
    run, look = second.data["observation"], second.data["look"]
    assert run == look and place.view({"look": look}).images and place.view({"look": "k1.jpg"}).images
    assert place.forget({"observation": run, "reason": "test"}).data["forgot"] > 0
    assert place.view({"look": "k1.jpg"}).images, "forgetting what a look said never takes its files"


def test_a_move_is_named_in_the_line_and_a_state_restated_is_not(place):
    first = place.remember({"files": ["k0.jpg"], "setup": SETUP, "detail": True,
                            "seen": [{"id": "new", "kind": "chair", "at": {"ahead_m": 2.0, "left_m": 0.0, "sigma_m": 0.1}},
                                     {"id": "new", "kind": "door", "dynamics": "fixed", "state": "open"}]})
    chair, door = first.data["handles"]
    moved = place.remember({"files": ["k1.jpg"], "pose": "same", "detail": True,
                            "seen": [{"id": chair, "at": {"ahead_m": 2.9, "left_m": 0.0, "sigma_m": 0.1}}, {"id": door, "state": " OPEN "}]})
    assert f"{chair} moved 0.9 m." in moved.text and "->" not in moved.text and door not in moved.text
    assert [(change["thing"], change["event"]) for change in moved.data["changes"]] == [(chair, "moved")]
    closed = place.remember({"files": ["k2.jpg"], "pose": "same", "seen": [{"id": door, "state": "closed"}]})
    assert f"{door} open -> closed." in closed.text


def test_a_duplicate_hint_comes_once_with_the_call_that_made_the_second_thing_and_not_again(place):
    place.remember({"files": ["k0.jpg"], "setup": SETUP, "seen": [{"id": "new", "kind": "mug", "at": {"ahead_m": 3.0, "left_m": 2.0, "sigma_m": 0.1}}]})
    twin = place.remember({"files": ["k1.jpg"], "pose": "same", "detail": True,
                           "seen": [{"id": "new", "kind": "mug", "at": {"ahead_m": 3.0, "left_m": 2.1, "sigma_m": 0.1}}]})
    assert "Hints: " in twin.text and len(twin.data["hints"]) == 1 and twin.text.count("\n") == 1
    again = place.remember({"files": ["k2.jpg"], "pose": "same", "detail": True,
                            "seen": [{"id": twin.data["handles"][0], "at": {"ahead_m": 3.0, "left_m": 2.1, "sigma_m": 0.1}}]})
    assert "Hints" not in again.text and again.data["hints"] == []
    assert place.recall({"id": twin.data["handles"][0]}).text.count("possible same as") == 1, "recall(id=) still offers it"


def test_what_loci_rewrote_and_the_things_it_made_from_names_each_get_their_own_line(place):
    reply = place.remember({"files": ["k0.jpg"], "setup": SETUP, "request_id": "abc", "detail": True,
                            "seen": [{"id": "new", "kind": "mug", "in": "kitchen", "at": {"ahead_m": 2.0, "left_m": 0.0, "sigma_m": 0.1}}]})
    lines = reply.text.splitlines()
    assert len(lines) == 3 and lines[0].startswith("k0.jpg.") and lines[1].startswith("Made from names: kitchen-")
    assert lines[2] == "Normalized: request_id dropped." and reply.data["normalized"] == ["request_id dropped"]
    assert [made["name"] for made in reply.data["created"]] == ["kitchen"]


def test_the_view_frame_note_says_no_pose_or_no_yaw_by_what_the_call_gave(place):
    place.remember({"files": ["k0.jpg"], "setup": SETUP, "seen": [box(2.0, "sofa")]})
    no_pose = place.remember({"files": ["k1.jpg"], "seen": [box(1.0, "sock")], "detail": True})
    no_yaw = place.remember({"files": ["k2.jpg"], "pose": {"x": 3, "y": 1}, "seen": [box(1.0, "cup")], "detail": True})
    assert no_pose.text.splitlines()[1] == f"No pose: positions kept in view frame view-{no_pose.data['look']}, compared with nothing else."
    assert no_yaw.text.splitlines()[1].startswith("No yaw in pose: ") and no_yaw.data["view_frame"] == f"view-{no_yaw.data['look']}"


def test_a_reannotation_says_which_look_it_annotates(place):
    first = place.remember({"files": ["k0.jpg"], "setup": SETUP, "seen": [box(2.0, "sofa")], "detail": True})
    sofa = first.data["handles"][0]
    again = place.remember({"look": "k0.jpg", "seen": [{"id": sofa, "state": "worn"}], "detail": True})
    assert again.text.startswith("Re-annotates k0.jpg.")
    assert again.data["look"] == first.data["look"] and again.data["observation"] != again.data["look"]


def test_a_look_is_called_by_its_files_only_when_they_name_it_alone(place):
    """A file name costs a few tokens where an id costs 16 (STORE §12, 8 November 2026), but it must name one look: every name a reply
    prints is accepted back."""
    alone = place.remember({"files": ["k0.jpg"], "setup": SETUP, "detail": True})
    assert alone.text.split(" Time stamped")[0] == "k0.jpg." and alone.data["look"] not in alone.text
    assert place.view({"look": "k0.jpg"}).data["look"] == alone.data["look"], "what the reply called it finds it"
    no_file = place.remember({"pose": "same", "detail": True})
    assert no_file.text.startswith(f"{no_file.data['look']}."), "a look with no file has only its id to go by"
    reused = place.remember({"files": ["k0.jpg"], "pose": "same", "detail": True})
    assert reused.text.startswith(f"{reused.data['look']} (k0.jpg)."), "the name now stands for two looks"


def test_several_files_are_all_named_and_any_shared_name_brings_the_id_back(place):
    both = place.remember({"files": ["k0.jpg", "k1.jpg"], "setup": SETUP, "detail": True})
    assert both.text.startswith("k0.jpg, k1.jpg.")
    shared = place.remember({"files": ["k1.jpg", "k2.jpg"], "pose": "same", "detail": True})
    assert shared.text.startswith(f"{shared.data['look']} (k1.jpg, k2.jpg).")


def test_recall_lists_a_look_with_its_id_only_when_its_files_do_not_name_it_alone(place):
    place.remember({"files": ["k0.jpg"], "setup": SETUP, "time": "2026-12-14T09:00:00Z"})
    bare = place.remember({"pose": "same", "time": "2026-12-14T09:01:00Z", "detail": True})
    reply = place.recall({"looks": {"since": "2026-12-14T08:00:00Z"}})
    assert [line.split(": ")[0] for line in reply.text.splitlines()[1:]] == [f"{bare.data['look']} 09:01:00", "09:00:00"]
    assert {look["id"] for look in reply.data["looks"]} >= {bare.data["look"]}, "the data keeps every id"


def test_the_runs_id_for_a_forget_is_in_the_detail_of_remember_and_of_view(place):
    place.remember({"files": ["k0.jpg"], "setup": SETUP})
    annotated = place.remember({"look": "k0.jpg", "seen": [box(2.0, "sofa")], "detail": True})
    assert annotated.data["observation"] not in annotated.text
    runs = {item["run"] for item in place.view({"look": "k0.jpg", "detail": True}).data["annotations"]}
    assert annotated.data["observation"] in runs
    assert place.forget({"observation": annotated.data["observation"], "reason": "test"}).data["forgot"] > 0


def test_the_detail_holds_exactly_the_documented_keys_and_the_optional_ones_only_when_they_apply(place):
    plain = place.remember({"files": ["k0.jpg"], "setup": SETUP, "seen": [box(2.0)], "detail": True}).data
    assert set(plain) == {"observation", "look", "time", "recorded_at", "files", "handles", "created", "changes", "hints", "conflicts", "in_cone"}
    assert plain["files"][0]["name"] == "k0.jpg" and plain["files"][0]["evidence"].startswith("e-")
    noted = place.remember({"files": ["k1.jpg"], "request_id": "x", "detail": True}).data
    assert noted["normalized"] == ["request_id dropped"]
