"""The VSI tier's free contract on the local data (BUILD-PLAN §5 and §7.4; benchmarks/missions/vsi-tier-plan.md §7, `vsi-smoke`): the frozen
subset against the local VSI-Bench, a floor package decoded from a real video and a posed one from a home package, and the scripted
smoke through the field loop: the field server (which records each keyframe's look through a `loci serve --producer loop` of its own in the
loci arm, AFTER-THE-KILL-RULE.md §10.2), the agent's real `loci serve --recorded` beside it in the loci arm, the real tape server in the tape
arm, the grader and the report. Skipped when
VSI-Bench, PyAV or the posed home packages are absent.

    uv run --group e2e --group vsi --group dev pytest e2e/test_vsi_loop.py -q -n 0            # about a minute
"""
from __future__ import annotations

import hashlib
import json
import sqlite3
from pathlib import Path
from types import SimpleNamespace

import pytest

pytest.importorskip("av")
pytestmark = pytest.mark.xdist_group("vsi")

import vsi_played

from loci_bench import field_replay, frame_log, mission_package, stamps, vsi_bench, vsi_data, vsi_package, vsi_subset

DATA = vsi_data.available()
HOMES = (field_replay.packages_root() / "home-47333457" / "scenario.json").is_file()
needs_data = pytest.mark.skipif(not DATA, reason=f"no VSI-Bench dataset at {vsi_data.root()} (set LOCI_VSI_DATA)")
needs_homes = pytest.mark.skipif(not (DATA and HOMES), reason="the posed home packages are not at $LOCI_PACKAGES")
SUBSET = vsi_subset.load()


@needs_data
def test_every_subset_question_is_a_debiased_row_of_its_own_video_and_the_core_is_what_t0_carried():
    rows, pruned = {r["id"]: r for r in vsi_data.questions()}, vsi_data.pruned()
    carried = {"floor": set(SUBSET["carried"]["floor"]), "posed": set(SUBSET["carried"]["posed"])}
    for task in SUBSET["tasks"]:
        for qid in task["question_ids"]:
            row = rows[qid]
            assert str(qid) not in pruned and (row["dataset"], row["scene_name"]) == (task["dataset"], task["scene"])
            assert (qid in task["core"]) == (row["question_type"] in carried[task["rung"]]), (task["id"], qid)
        assert vsi_data.video({"dataset": task["dataset"], "scene_name": task["scene"]}).is_file()
    assert SUBSET["questions"] == sum(len(t["question_ids"]) for t in SUBSET["tasks"])


@needs_data
def test_the_wide_sweep_is_the_frozen_subset_widened_to_every_video_with_a_core_question():
    assert vsi_subset.wide(SUBSET) == vsi_subset.load(vsi_subset.HERE / "subset-wide.json")


@needs_data
def test_a_real_floor_video_becomes_a_valid_pose_free_package_of_32_distinct_keyframes(tmp_path):
    task = next(t for t in SUBSET["tasks"] if t["rung"] == "floor")
    rows = {r["id"]: r for r in vsi_data.questions()}
    folder = vsi_package.build_task(task, rows, tmp_path)
    assert mission_package.validate(folder) == []
    package = mission_package.load(folder)
    assert len(package.frames) == vsi_package.KEYFRAMES and package.losses == [7, 15, 23, 30]
    assert all(f["pose"] is None and f["camera"] is None for f in package.frames) and package.camera == {}
    assert len({(folder / f["image"]).read_bytes() for f in package.frames}) == 32          # no repeated frame
    assert [q["id"] for q in package.questions] == [f"vsi-{i}" for i in task["question_ids"]]
    assert all(q["core"] for q in package.questions) and all(q["after_frame"] == 31 for q in package.questions)


@needs_homes
def test_a_posed_home_keeps_its_poses_and_asks_the_subsets_rows(tmp_path):
    task = next(t for t in SUBSET["tasks"] if t["rung"] == "posed")
    folder = vsi_package.build_task(task, {r["id"]: r for r in vsi_data.questions()}, tmp_path)
    package = mission_package.load(folder)
    assert mission_package.validate(folder) == [] and len(package.frames) == 32 and package.up == "+z"
    assert all(f["pose"] and f["camera"] for f in package.frames)
    assert sorted(q["id"] for q in package.questions) == sorted(f"vsi-{i}" for i in task["question_ids"])


def transcript_calls(folder: Path, tool: str) -> list[dict]:
    """The inputs of every call to TOOL (`mcp__loci__remember`) in a run's transcript."""
    events = [json.loads(line) for line in (folder / "transcript.jsonl").read_text(encoding="utf-8").splitlines()]
    return [block["input"] for e in events if e.get("type") == "assistant" for block in e["message"]["content"]
            if block.get("type") == "tool_use" and block["name"] == tool]


def ledger(folder: Path) -> SimpleNamespace:
    """What a loci run's place holds, read-only: the `remember` runs by producer, the number of evidence rows, the looks' times and file names in
    order, and the number of poses the loop stated."""
    db = sqlite3.connect(f"file:{(folder / 'place' / 'ledger.sqlite').as_posix()}?mode=ro", uri=True)
    try:
        runs = [(producer, json.loads(params)) for producer, params in db.execute("SELECT producer, params FROM runs")]
        looks = db.execute("SELECT t, files FROM looks ORDER BY rowid").fetchall()
        return SimpleNamespace(
            remembers={who: sum(p == who and params.get("tool") == "remember" for p, params in runs) for who in ("loop", "agent")},
            evidence=db.execute("SELECT count(*) FROM evidence").fetchone()[0], times=[t for t, _ in looks],
            names=[[f["name"] for f in json.loads(files)] for _, files in looks],
            poses=db.execute("SELECT count(*) FROM claims WHERE attribute = 'loci.pose'").fetchone()[0])
    finally:
        db.close()


@needs_homes
def test_the_vsi_smoke_plays_through_the_field_server_and_each_memory_and_every_arm_answers_every_row_once():
    played = vsi_played.smoke()
    out, packages = played.out, played.packages
    assert all(r["status"] == "complete" for plan in played.done["plans"].values() for r in plan["runs"]), played.done
    report = json.loads((out / "report.json").read_text(encoding="utf-8"))
    assert sorted(report["arms"]) == ["context", "loci", "none", "tape"] and report["warnings"] == []
    smoke = vsi_bench.choose(SUBSET, "vsi-smoke")
    asked = sum(len(t["question_ids"]) for t in smoke)
    assert {b["all"]["n"] for b in report["arms"].values()} == {asked}
    assert report["reference"]["constant"] is not None
    for task in smoke:                          # the loci arm, one evidence row per distinct frame; the role follows the source's pose (AFTER-THE-KILL-RULE §4)
        package = mission_package.load(packages / task["id"])
        keyframes = len(package.frames)
        folder = out / "loop" / "runs" / f"{task['id']}-s0" / "loci"
        remembered = transcript_calls(folder, "mcp__loci__remember")
        assert len(remembered) == keyframes, task["id"]
        names = [f"step-{n:05d}.png" for n in range(keyframes)]
        held = ledger(folder)
        if package.frames[0]["pose"] is None:           # a floor video reports no pose: stage 1's agent-written looks, and the loop records nothing
            assert [c["files"] for c in remembered] == [[name] for name in names] and all("look" not in c for c in remembered), task["id"]
            assert held.remembers == {"loop": 0, "agent": keyframes} and held.poses == 0, task["id"]
        else:                                           # a posed home: the loop's look (and its camera once, and every pose), the agent's annotation of it
            assert [c["look"] for c in remembered] == names, task["id"]                                   # the agent names the look by the packet's frame
            assert not any({"files", "time", "pose", "setup", "sensor", "mounts"} & set(c) for c in remembered), task["id"]       # and records nothing
            assert held.remembers == {"loop": keyframes + 1, "agent": keyframes} and held.poses == keyframes, task["id"]
        assert held.names == [[name] for name in names], task["id"]
        # the video is shown as happening now: the first keyframe at the run's anchor, the rest at their recorded offsets (the looks' times)
        anchor = stamps.moment(json.loads((folder / "run.json").read_text(encoding="utf-8"))["anchor"], "anchor")
        offsets = [(stamps.moment(t, "time") - anchor).total_seconds() for t in held.times]
        assert offsets == pytest.approx([f["t_s"] - package.frames[0]["t_s"] for f in package.frames]), task["id"]
        frames = {hashlib.sha256(p.read_bytes()).hexdigest() for p in (folder / "frames").glob("*.png")}
        assert held.evidence == len(frames), task["id"]                 # one evidence row per distinct frame
        tape = out / "loop" / "runs" / f"{task['id']}-s0" / "tape"      # the tape arm: a note a keyframe, and the notes and the latest frame read after each loss
        assert transcript_calls(tape, "mcp__loci__remember") == []
        assert len(transcript_calls(tape, "mcp__tape__notes")) == keyframes + len(package.losses), task["id"]
        assert len(transcript_calls(tape, "mcp__tape__frames")) == len(package.losses), task["id"]
        assert (tape / "place" / "notes.txt").read_text(encoding="utf-8").count("\n\n") == keyframes
        assert len(frame_log.read(tape / "frames")) == keyframes, task["id"]
        for arm in ("none", "context"):
            plan = "loop" if arm == "none" else "context"
            assert transcript_calls(out / plan / "runs" / f"{task['id']}-s0" / arm, "mcp__loci__remember") == []
            assert transcript_calls(out / plan / "runs" / f"{task['id']}-s0" / arm, "mcp__tape__notes") == []
