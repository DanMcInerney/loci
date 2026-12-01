"""Plug-and-play contract of the real `loci serve` (BUILD-PLAN §7.4, `test_plug`; LEDGER-AND-MENTAL-MAP §3.1): a server started on a missing
path creates the place, offers the same four tools with or without a files folder (`remember`, `recall`, `view`, `forget`; `attach` is gone),
serves the core text, answers every recall form after one remember, refuses what the contract refuses without writing (a file that is
missing or outside the folder keeps nothing of the call), keeps a look's files by content and inside the files folder, returns a look's files
byte for byte through `view` (two images a call, no structured content), takes a later annotation on an earlier look, rewrites the old shapes
and says so, forgets and restores, and refuses a place made before 19 October 2026.

One server session plays the whole scenario once (`transcript`), so the group costs a few seconds; each test then reads
what it needs. Nothing here skips: a missing or broken `loci serve` fails the group."""
from __future__ import annotations

import atexit
import io
import json
import math
import os
import shutil
import subprocess
import sys
import tempfile
from functools import cache
from pathlib import Path

import pytest
import world_agent as wa
from loci_stdio import connect, run, serve_argv
from PIL import Image

from loci import contract

pytestmark = pytest.mark.xdist_group("plug")

AS_OF = "2026-12-14T10:00:00Z"
FIRST_AT = "2026-12-14T09:00:00Z"


def png(colour: tuple[int, int, int]) -> bytes:
    buffer = io.BytesIO()
    Image.new("RGB", (4, 4), colour).save(buffer, "PNG")
    return buffer.getvalue()


# the files folder: three distinct images, a copy of the first (one content, two names) and a text file
FILES = {"k1.png": png((200, 0, 0)), "k1-copy.png": png((200, 0, 0)), "k2.png": png((0, 0, 200)), "k3.png": png((0, 200, 0)),
         "report.txt": b"a report that is not an image"}
FIRST = {
    "time": FIRST_AT,
    "files": ["k1.png"],
    "setup": {"body": {"r": 0.2}, "sensors": {"front": {"hfov_deg": 90, "vfov_deg": 60}}},
    "pose": {"x": 1.0, "y": 2.0, "yaw_deg": 90.0, "sigma_m": 0.1},
    "region": "kitchen",
    "seen": [{"id": "new", "kind": "mug", "dynamics": "movable", "at": {"ahead_m": 1.0, "left_m": 0.5, "sigma_m": 0.2}, "in": "kitchen",
              "state": "clean"},
             {"id": "new", "kind": "door", "dynamics": "fixed", "at": {"x": 3.0, "y": 1.0, "sigma_m": 0.1}, "connects": ["kitchen", "hall"],
              "state": "open"}],
    "not_seen": [{"in": "kitchen"}],
    "note": "plug test",
}
# the mug stands at 1.0 ahead and 0.5 left of a body at (1, 2) facing 90 degrees (left): (1 - 0.5, 2 + 1.0) = (0.5, 3.0); the door at (3, 1)
MUG_DOOR_M = math.hypot(3.0 - 0.5, 1.0 - 3.0)
# every recall form, with the key `data["form"]` must equal
FORMS = {
    "id": {"id": "{mug}"}, "brief": {"brief": True}, "route": {"route": {"from": "kitchen", "to": "hall"}}, "self": {"self": True},
    "distance": {"distance": ["{mug}", "{door}"]}, "looks": {"looks": {"near": "{mug}"}},
    "changes_since": {"changes_since": "2026-12-14T08:00:00Z"}, "stale": {"stale": "2h"}, "coverage": {"coverage": True},
    "near": {"near": {"x": 1.0, "y": 2.0}, "radius_m": 10}, "what": {"what": "mug"}, "in": {"in": "kitchen"},
}
_ROOTS: list[Path] = []
atexit.register(lambda: [shutil.rmtree(root, ignore_errors=True) for root in _ROOTS])


def make_link(link: Path, target: Path) -> bool:
    """A directory symlink, or on Windows a junction; False where neither can be made."""
    try:
        os.symlink(target, link, target_is_directory=True)
        return True
    except (OSError, NotImplementedError):
        pass
    if sys.platform == "win32":
        subprocess.run(["cmd", "/c", "mklink", "/J", str(link), str(target)], capture_output=True, check=False)
    return link.exists()


async def scenario(root: Path, place: Path, files: Path) -> dict:
    out: dict = {"place": place}
    outside = root / "outside"
    outside.mkdir()
    (outside / "secret.txt").write_text("secret")
    (root / "x.txt").write_text("x")
    for name, data in FILES.items():
        (files / name).write_bytes(data)
    out["link"] = make_link(files / "link", outside)
    async with connect(serve_argv(place, files)) as s:
        out["tools"], out["instructions"] = [t["name"] for t in s.tools], s.instructions
        out["descriptions"] = {t["name"]: t["description"] for t in s.tools}
        out["meta"] = {t["name"]: t["meta"] for t in s.tools}
        out["place_json"] = json.loads((place / "place.json").read_text(encoding="utf-8"))
        first = await s.call("remember", {**FIRST, "detail": True})
        out["first"] = first
        mug, door = first.data["handles"]
        look = first.data["look"]
        out["mug"], out["door"], out["look"], out["recorded_at"] = mug, door, look, first.data["recorded_at"]
        out["recalls"] = {}
        for form, args in FORMS.items():
            args = json.loads(json.dumps(args).replace("{mug}", mug).replace("{door}", door))
            out["recalls"][form] = await s.call("recall", {**args, "as_of": AS_OF, "detail": True})
        out["recalls"]["none"] = await s.call("recall", {"as_of": AS_OF, "detail": True})
        out["recalls"]["known_at"] = await s.call("recall", {"brief": True, "as_of": AS_OF, "known_at": out["recorded_at"], "detail": True})
        out["recalls"]["looks_by_time"] = await s.call("recall", {"looks": {"since": "2026-12-14T08:59:00Z", "until": "2026-12-14T09:01:00Z"},
                                                                  "as_of": AS_OF, "detail": True})
        # what a refused call leaves: nothing (claims, evidence, looks)
        before = (wa.claim_count(place)[0], wa.evidence_count(place))
        out["unknown_field"] = await s.call("remember", {"seen": [{"id": "new", "kind": "mug", "dynamic": "fixed"}]})      # a typo of dynamics
        out["bad_recall"] = await s.call("recall", {"coverage": True, "what": "mug"})
        out["outside"] = {
            "dotdot": await s.call("remember", {"files": ["../x.txt"]}),
            "absolute": await s.call("remember", {"files": [str(root / "x.txt")]}),
            "link": await s.call("remember", {"files": ["link/secret.txt"]}) if out["link"] else None}
        out["not_found"] = await s.call("remember", {"files": ["k3.png", "nope.png"]})              # one good file, one missing: nothing is kept
        out["unknown_evidence"] = await s.call("remember", {"files": ["e-0000000000000000"]})
        out["attach"] = await s.call("attach", {"paths": ["k1.png"]})
        out["claims"] = (before[0], wa.claim_count(place)[0])
        out["evidence_rows"] = (before[1], wa.evidence_count(place))
        # a look with four files: two images shown by default, the rest listed; one content under two names
        many = await s.call("remember", {"time": "2026-12-14T09:05:00Z", "files": ["k2.png", "k3.png", "k1-copy.png", "report.txt"], "detail": True})
        out["many"] = many
        out["many_evidence_rows"] = wa.evidence_count(place)
        out["view"] = await s.call("view", {"look": look, "detail": True})
        out["view_by_name"] = await s.call("view", {"look": "k1.png"})
        out["view_many"] = await s.call("view", {"look": many.data["look"], "detail": True})
        out["view_chosen"] = await s.call("view", {"look": many.data["look"], "files": ["k1-copy.png"]})
        out["view_unknown"] = await s.call("view", {"look": "r-nothing"})
        # a file of the place by its evidence id, and a later annotation on an earlier look (by id, by a file name, a refused one)
        evidence_id = first.data["files"][0]["evidence"]
        out["reannotated"] = await s.call("remember", {"look": look, "seen": [{"id": mug, "state": "dirty"}], "detail": True})
        out["reannotated_by_file"] = await s.call("remember", {"look": "k1.png", "note": "a second look at k1", "detail": True})   # the latest look holding it
        out["by_evidence_id"] = await s.call("remember", {"time": "2026-12-14T09:06:00Z", "files": [evidence_id], "note": "the same file again",
                                                          "detail": True})
        out["look_and_files"] = await s.call("remember", {"look": look, "files": ["k2.png"], "note": "x"})
        out["unknown_look"] = await s.call("remember", {"look": "r-nothing", "note": "x"})
        out["after_reannotation"] = await s.call("recall", {"id": mug, "as_of": AS_OF, "detail": True})
        lamp = await s.call("remember", {"time": "2026-12-14T09:10:00Z", "seen": [{"id": "new", "kind": "lamp", "at": {"x": 5.0, "y": 5.0}}],
                                         "detail": True})
        handle, run_id = lamp.data["handles"][0], lamp.data["observation"]
        forgot = await s.call("forget", {"observation": run_id, "reason": "plug test", "detail": True})
        hidden = await s.call("recall", {"id": handle, "as_of": AS_OF})
        restored = await s.call("forget", {"observation": forgot.data["observation"], "reason": "undo", "detail": True})
        out["forget"] = {"forgot": forgot, "hidden": hidden, "restored": restored,
                         "back": await s.call("recall", {"id": handle, "as_of": AS_OF, "detail": True}), "handle": handle}
        # what a live agent sends: another server's request_id, a sigma_m beside at, a relative position with no pose to give
        out["normalized"] = await s.call("remember", {"request_id": "req-1", "time": "2026-12-14T09:20:00Z", "detail": True,
                                                      "seen": [{"id": "new", "kind": "chair", "at": {"x": 4.0, "y": 4.0}, "sigma_m": 0.2}]})
        out["old_shapes"] = await s.call("remember", {"time": "2026-12-14T09:25:00Z", "detail": True, "evidence": ["k2.png"],
                                                      "self": {"x": 4.0, "y": 4.0, "heading_deg": 0.0, "heading_sigma_deg": 2.0},
                                                      "seen": [{"id": "new", "kind": "stool", "at": {"ahead_m": 1.0, "left_m": 0.0}}]})
        out["pose_free"] = await s.call("remember", {"time": "2026-12-14T09:30:00Z", "detail": True,
                                                     "seen": [{"id": "new", "kind": "cup", "at": {"ahead_m": 2.0, "left_m": 1.0}}]})
        out["pose_free_recall"] = await s.call("recall", {"id": out["pose_free"].data["handles"][0], "as_of": AS_OF, "detail": True})
    async with connect(serve_argv(root / "no-files-place")) as s:
        out["bare"] = {"tools": [t["name"] for t in s.tools], "instructions": s.instructions,
                       "descriptions": {t["name"]: t["description"] for t in s.tools},
                       "files": await s.call("remember", {"files": ["k1.png"]}),
                       "no_files_note": await s.call("remember", {"note": "no frames here"})}
    return out


@cache
def transcript() -> dict:
    root = Path(tempfile.mkdtemp(prefix="loci-plug-"))
    _ROOTS.append(root)
    files = root / "files"
    files.mkdir()
    return run(scenario(root, root / "place", files))


def test_serve_creates_the_place():
    assert transcript()["place_json"] == {"format": "loci-place", "schema": 3}
    assert (transcript()["place"] / "ledger.sqlite").exists()


def test_the_four_tools_are_the_same_with_or_without_a_files_folder_and_attach_is_gone():
    # Contract (§3.1): remember, recall, view, forget whether or not serve has --files; `attach` is unknown. Regression caught: a tool list
    # that changed with the flag (an agent told to `view` what a server never offered), or an `attach` alias left behind.
    t = transcript()
    assert t["tools"] == ["remember", "recall", "view", "forget"] and t["bare"]["tools"] == t["tools"]
    assert all(meta == contract.META for meta in t["meta"].values())
    assert t["attach"].error["error"] == "unknown_tool" and t["attach"].error["allowed"] == t["tools"]


def test_instructions_are_the_core_text():
    t = transcript()
    assert t["instructions"] == contract.core() and len(t["instructions"]) <= contract.CORE_CAP
    assert t["bare"]["instructions"] == contract.core()
    for described in (t["descriptions"], t["bare"]["descriptions"]):
        assert all(len(text) <= contract.MAX_DESCRIPTION for text in described.values())


def test_remember_then_every_recall_form_answers():
    t = transcript()
    first = t["first"]
    assert first.error is None and first.text and len(first.text) <= contract.TEXT_MAX
    assert len(first.data["handles"]) == 2 and first.data["observation"].startswith("r-") and first.data["recorded_at"].endswith("Z")
    assert first.data["look"] == first.data["observation"] and [f["name"] for f in first.data["files"]] == ["k1.png"]
    for form, reply in t["recalls"].items():
        assert reply.error is None, (form, reply.error)
        assert reply.text, f"{form}: empty text"
        assert len(reply.text) <= contract.TEXT_MAX
        assert reply.data["form"] == {"none": "brief", "known_at": "brief", "looks_by_time": "looks"}.get(form, form), (form, reply.data.get("form"))
    route = t["recalls"]["route"].data
    assert isinstance(route["open"], bool) and route["path"]
    mug = (t["recalls"]["id"].data.get("items") or [t["recalls"]["id"].data])[0]
    assert mug["id"] == t["mug"]


def test_the_distance_between_two_things_is_worked_from_where_the_pose_and_the_relative_positions_put_them():
    # Contract (§3.1): `distance` answers centre to centre with its doubt. The expected value is worked by hand from the call (a mug 1.0
    # ahead and 0.5 left of a body at (1, 2) facing 90 degrees stands at (0.5, 3.0); the door at (3, 1)), not read from the server.
    data = transcript()["recalls"]["distance"].data
    assert data["centre_m"] == pytest.approx(MUG_DOOR_M, abs=0.01) and data["centre_sigma_m"] > 0
    assert data["horizontal"] is True and {"a", "b", "frame", "last_seen"} <= set(data)


def test_the_looks_index_finds_the_look_by_its_time_and_by_the_thing_it_annotated():
    t = transcript()
    for form in ("looks", "looks_by_time"):
        found = t["recalls"][form].data["looks"]
        assert [row["id"] for row in found] == [t["look"]], form
        assert "k1.png" in json.dumps(found[0]) and found[0]["time"].startswith("2026-12-14T09:00:00"), form


def test_a_refused_remember_writes_nothing():
    t = transcript()
    error = t["unknown_field"].error
    assert error["error"] == "unknown_field" and error["where"] and error["allowed"] and error["message"]
    assert t["claims"][0] == t["claims"][1] > 0, "a refused remember changed the claim count"
    assert t["bad_recall"].error["error"] == "invalid_recall" and t["bad_recall"].error["allowed"]
    assert t["evidence_rows"][0] == t["evidence_rows"][1] == 1, "a refused remember kept a file"            # k3.png was good, nope.png was not


def test_files_stay_inside_the_files_folder_and_each_is_checked_where_it_is_named():
    t = transcript()
    for name in ("dotdot", "absolute"):
        assert t["outside"][name].error["error"] == "outside_files" and t["outside"][name].error["where"] == "files[0]", name
    if t["outside"]["link"] is not None:
        assert t["outside"]["link"].error["error"] == "outside_files", "a link out of the folder was followed"
    assert t["not_found"].error["error"] == "not_found" and t["not_found"].error["where"] == "files[1]"
    assert t["unknown_evidence"].error["error"] == "unknown_evidence" and t["unknown_evidence"].error["where"] == "files[0]"
    assert t["bare"]["files"].error["error"] == "no_files_folder" and t["bare"]["no_files_note"].error is None


def test_a_looks_files_are_kept_once_by_content_and_a_stored_file_is_cited_by_its_id():
    t = transcript()
    many = t["many"]
    assert many.error is None and [f["name"] for f in many.data["files"]] == ["k2.png", "k3.png", "k1-copy.png", "report.txt"]
    ids = [f["evidence"] for f in many.data["files"]]
    assert ids[2] == t["first"].data["files"][0]["evidence"], "one content, two evidence ids"
    assert len(set(ids)) == 4 and t["many_evidence_rows"] == 4, f"{t['many_evidence_rows']} evidence rows for four contents (k1, k2, k3, the report)"
    again = t["by_evidence_id"]
    assert again.error is None and again.data["files"][0]["evidence"] == ids[2]


def test_view_returns_a_looks_files_byte_for_byte_as_images_with_no_structured_content():
    # Contract (§3.1): `view` is a text legend then the images as stored; no structuredContent (hosts pass image blocks only then).
    # Regression caught: images re-encoded, a structured reply that hides them from a host, or a look found by its id and not by a file name.
    t = transcript()
    shown = t["view"]
    assert shown.error is None and shown.structured is None and shown.text
    assert shown.images == (("image/png", FILES["k1.png"]),)
    assert t["view_by_name"].images == shown.images
    files = shown.data["files"]
    assert [(f["name"], f["media_type"], f["bytes"], f["shown"]) for f in files] == [("k1.png", "image/png", len(FILES["k1.png"]), True)]


def test_view_shows_at_most_two_images_lists_the_rest_and_a_chosen_file_is_shown():
    t = transcript()
    many = t["view_many"]
    assert many.images == (("image/png", FILES["k2.png"]), ("image/png", FILES["k3.png"]))
    assert [(f["name"], f["shown"]) for f in many.data["files"]] == [("k2.png", True), ("k3.png", True), ("k1-copy.png", False), ("report.txt", False)]
    assert [f["media_type"] for f in many.data["files"]][3] == "text/plain" and many.data["files"][3]["bytes"] == len(FILES["report.txt"])
    assert t["view_chosen"].images == (("image/png", FILES["k1-copy.png"]),)
    assert t["view_unknown"].error["error"] == "unknown_look" and t["view_unknown"].error["allowed"]


def test_a_later_annotation_cites_an_earlier_look_and_carries_its_time():
    # Contract (§3.1): `look` takes an earlier look by id or by a file name a reply printed; its claims carry that look's world time, and it
    # excludes `files`. Regression caught: a re-annotation stamped with the time of the call, which would override a later sighting.
    t = transcript()
    for reply in (t["reannotated"], t["reannotated_by_file"]):
        assert reply.error is None and reply.data["look"] == t["look"] and reply.data["time"].startswith("2026-12-14T09:00:00")
    assert t["reannotated"].data["handles"] == [t["mug"]]
    assert t["look_and_files"].error["error"] == "invalid_field" and t["look_and_files"].error["where"] in ("files", "look")
    assert t["unknown_look"].error["error"] == "unknown_look" and t["unknown_look"].error["allowed"]
    assert t["after_reannotation"].data["items"][0]["state"]["value"] == "dirty"


def test_forget_hides_a_thing_and_forgetting_the_forget_restores_it():
    f = transcript()["forget"]
    assert f["forgot"].error is None and f["forgot"].data["forgot"] > 0 and f["forgot"].data["observation"].startswith("r-")
    assert f["hidden"].error and f["hidden"].error["error"] == "unknown_thing"
    assert f["restored"].error is None
    assert f["back"].error is None, "the forgotten thing did not come back"


def test_a_remember_with_a_sigma_beside_at_and_a_request_id_is_accepted_and_the_reply_names_both():
    reply = transcript()["normalized"]
    assert reply.error is None, reply.error
    assert "Normalized:" in reply.text
    assert reply.data["normalized"] == ["seen[0].sigma_m moved into seen[0].at", "request_id dropped"]
    assert len(reply.data["handles"]) == 1 and "view_frame" not in reply.data


def test_the_old_shapes_self_and_evidence_are_rewritten_to_pose_and_files_and_the_reply_says_so():
    # Contract (§3.1, `canonical`): `self` becomes `pose` (heading_deg to yaw_deg, heading_sigma_deg to yaw_sigma_deg) and `evidence`
    # becomes `files`; the claims hold the new form and the reply names each rewrite.
    reply = transcript()["old_shapes"]
    assert reply.error is None, reply.error
    said = reply.data["normalized"]
    assert any("self" in line and "pose" in line for line in said) and any("evidence" in line and "files" in line for line in said), said
    assert [f["name"] for f in reply.data["files"]] == ["k2.png"] and "view_frame" not in reply.data


def test_a_relative_position_with_no_pose_is_accepted_and_recall_reports_the_view_frame():
    reply, recalled = transcript()["pose_free"], transcript()["pose_free_recall"]
    assert reply.error is None, reply.error
    frame = reply.data["view_frame"]
    assert frame and "normalized" not in reply.data
    assert recalled.error is None, recalled.error
    position = recalled.data["items"][0]["position"]
    assert (position["frame"], position["x"], position["y"]) == (frame, 2.0, 1.0)
    assert f"{frame} (2.00, 1.00)" in recalled.text


def test_a_schema_2_place_is_refused_and_names_the_commit_that_opens_it():
    root = Path(tempfile.mkdtemp(prefix="loci-old-"))
    _ROOTS.append(root)
    (root / "place.json").write_text(json.dumps({"format": "loci-place", "schema": 2}), encoding="utf-8")
    (root / "ledger.sqlite").write_bytes(b"")
    done = subprocess.run([sys.executable, "-m", "loci.cli", "recall", str(root)], capture_output=True, text=True, check=False, stdin=subprocess.DEVNULL)
    assert done.returncode == 2, done
    error = json.loads(done.stderr.strip().splitlines()[-1])
    assert error["error"] == "old_place" and "6832db6" in error["message"] + " ".join(error["allowed"])
