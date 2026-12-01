"""The field loop's pipeline contract, free (BUILD-PLAN §5, §7.4): a template played with the scripted harness through the real runner, the
real field server and simulator and, for the loci arm, the real `loci serve --recorded` as a second MCP server (the field server records each
look through a `loci serve --producer loop` of its own, AFTER-THE-KILL-RULE.md §10.2) and, for the tape arm, the real
tape server; 24 steps, odometry drift 0.02, forced losses after steps 7, 14 and 21 in every arm but `context`, which has no loss. This is the one owner of the pipeline
contract: the unit tests of each module keep their own. Whether a task is solvable is admission's check (field_bench admit).

    uv run --group e2e --group dev pytest e2e/test_field_loop.py -q -n 4      # a group per template, about 25 s each (its four arms play at once)
"""
from __future__ import annotations

import atexit
import json
import math
import re
import shutil
import sqlite3
import sys
import tempfile
from datetime import datetime, timedelta
from functools import cache
from pathlib import Path

import anyio
import pytest

pytest.importorskip("mujoco")

import loci_stdio

from loci import contract
from loci_bench import field_arms, field_driver, field_grade, field_run, frame_log, stamps, tape
from loci_bench.field_types import ASKS, COMPACTIONS, TRANSCRIPT, TRUTH, rows

TEMPLATES = ("scout_follow", "fetch_return", "inspect_rounds", "trail_patrol")
STEPS, LOSSES, DRIFT = 24, [7, 14, 21], 0.02
ARMS = ("loci", "none", "context", "tape")
NOTES, NOTES_TEMPLATE = "loci-notes", "fetch_return"     # the arm with the look note plays in this template's group only; the tests of ARMS leave it out
AROUND_M = 3.5                      # "Around you" reaches 5 m from the pose: a thing this near the robot is in it whatever its estimate's wander
OPEN_COUNTRY = ("scout_follow", "trail_patrol")      # nothing stands within AROUND_M of the robot after the last step of these two (seed 1)
ROOT = Path(tempfile.mkdtemp(prefix="field-loop-"))
atexit.register(shutil.rmtree, ROOT, True)


def per_template(test):
    """The test once per template, each template's runs in one xdist group (the runs are built once per worker)."""
    return pytest.mark.parametrize("template", [pytest.param(t, marks=pytest.mark.xdist_group(f"field-{t}")) for t in TEMPLATES])(test)


@cache
def played(templates: tuple[str, ...]) -> Path:
    """Plan, play and grade seed 1 of TEMPLATES with every arm, scripted, once per worker: the runs, which share nothing, play at once
    (as the benchmark plays them), and `loci-notes` too when NOTES_TEMPLATE is one of them."""
    out = ROOT / "-".join(templates)
    arms = [*ARMS, *([NOTES] if NOTES_TEMPLATE in templates else [])]
    field_run.plan(out, list(templates), [1], arms, harness_name="scripted", steps=STEPS, loss="forced", loss_after=LOSSES, drift=DRIFT)
    ran = field_run.run_all(out, workers=len(templates) * len(arms))
    assert [r["status"] for r in ran["runs"]] == ["complete"] * len(templates) * len(arms), ran
    graded = field_run.grade_all(out)
    assert graded["graded"] == len(ran["runs"]) and not graded["failed"], graded
    return out


def run_dir(template: str, arm: str) -> Path:
    return played((template,)) / "runs" / f"{template}-s1" / arm


def packets(run: Path) -> list[dict]:
    """Every step result the agent was sent (the transcript's tool results that are packets)."""
    found = []
    for result in field_grade.transcript(run / TRANSCRIPT)["results"].values():
        try:
            value = json.loads(result["text"])
        except ValueError:
            continue
        if isinstance(value, dict) and "status" in value and "step" in value:
            found.append(value)
    return found


@per_template
def test_the_field_server_lists_step_and_report_with_one_instruction_text_in_every_arm_and_never_names_loci(template):
    """The field server lists exactly [step, report] with FIELD_INSTRUCTIONS, whatever the arm was (it knows none), and no field
    tool description, instruction or packet contains "loci"."""
    async def ask(run: Path) -> tuple[str, list[dict]]:
        try:
            async with loci_stdio.connect(field_driver.server_argv(run)) as session:
                return session.instructions, session.tools
        finally:
            shutil.rmtree(field_driver.neutral_dir(run), ignore_errors=True)           # the server re-made its (empty) frames folder

    async def ask_every_arm() -> dict[str, tuple[str, list[dict]]]:
        """One server per arm's run folder, started together."""
        answers = {}

        async def one(arm: str) -> None:
            answers[arm] = await ask(run_dir(template, arm))
        async with anyio.create_task_group() as group:
            for arm in ARMS:
                group.start_soon(one, arm)
        return answers
    answers = loci_stdio.run(ask_every_arm())
    for arm in ARMS:
        run = run_dir(template, arm)
        instructions, tools = answers[arm]
        assert [t["name"] for t in tools] == ["step", "report"] and instructions == field_arms.FIELD_INSTRUCTIONS, arm
        assert not [t for t in tools if "loci" in t["description"].lower()] and "loci" not in instructions.lower()
        sent = packets(run)
        assert sent and not [p for p in sent if "loci" in json.dumps(p).lower()], arm


def test_the_loci_arms_second_server_is_the_agents_recorded_role_with_loci_s_own_tools_and_instructions(tmp_path):
    """The loci arm's second server is `loci serve --recorded` on the neutral place, the argv the runner builds, with no files folder (the
    loop's server, the field server's child, reads the frames): it lists remember (without the recording fields), recall, view and forget
    and its instructions equal `contract.core(recorded=True)`; the field side added none."""
    run = tmp_path / "run"
    argv = field_driver.loci_argv(run, "scripted", field_arms.RECORDED)
    neutral = field_driver.neutral_dir(run)
    assert argv == [sys.executable, "-m", "loci.cli", "serve", (neutral / "place").as_posix(), "--recorded", "--model", "scripted"]

    async def ask():
        async with loci_stdio.connect(argv) as session:
            return session.instructions, session.tools
    try:
        instructions, tools = loci_stdio.run(ask())
    finally:
        shutil.rmtree(neutral, ignore_errors=True)                                      # the server made its place
    assert [t["name"] for t in tools] == ["remember", "recall", "view", "forget"] and instructions == contract.core(recorded=True)
    assert "files" not in next(t for t in tools if t["name"] == "remember")["input_schema"]["properties"]


def test_the_tape_arms_second_server_offers_frames_and_notes_with_tapes_own_instructions(tmp_path):
    """The tape arm's second server is `loci_bench.tape` on the neutral place and frames folders (the loci arm's own): it lists frames
    and notes, each flagged like loci's tools, and its instructions are tape's; the field side added none."""
    argv = field_driver.tape_argv(tmp_path / "run")
    assert argv[:4] == [sys.executable, "-m", "loci_bench.tape", "serve"] and argv[-2] == "--frames"
    assert argv[4].endswith("/place") and argv[-1].endswith("/frames") and argv[4].removesuffix("/place") == argv[-1].removesuffix("/frames")
    tmp_path.joinpath("frames").mkdir()

    async def ask():
        async with loci_stdio.connect([sys.executable, "-m", "loci_bench.tape", "serve", str(tmp_path / "place"), "--frames",
                                       str(tmp_path / "frames")]) as session:
            return session.instructions, [t["name"] for t in session.tools], [t["meta"] for t in session.tools]
    instructions, names, meta = loci_stdio.run(ask())
    assert names == ["frames", "notes"] and instructions == tape.INSTRUCTIONS and meta == [contract.META] * 2


def test_no_arm_has_hooks_and_a_memory_arm_has_two_servers(tmp_path):
    """The settings of a paid session are `{"disableAllHooks": true}` in every arm (the command the driver would start is built, not
    run), and the loci arm's mcp.json holds the field server and `loci serve`, the tape arm's the field server and tape, the others the
    field server only. Only the field server is `alwaysLoad`: a memory's entry is what a user's `claude mcp add` writes."""
    scenario = field_run._e2e("field_scenes").build("scout_follow", 1, steps=STEPS)
    loss = {"mode": "forced", "after": LOSSES, "compact_tokens": 0}
    for name in ("loci", "none", "context", "tape"):
        arm = field_arms.load(name)
        _, built, _, settings = field_driver.invocation(tmp_path / name, scenario, arm, model="claude-haiku-4-5", effort="default",
                                                        loss=loss, run_usd=1.0, env={})
        assert settings == {"disableAllHooks": True} and json.loads(built.argv[built.argv.index("--settings") + 1]).get("hooks") is None
        config = json.loads(next(text for path, text in built.files.items() if path.name == "mcp.json"))
        assert list(config["mcpServers"]) == {"loci": ["field", "loci"], "tape": ["field", "tape"]}.get(name, ["field"]), name
        assert config["mcpServers"]["field"]["alwaysLoad"] is True, name
        assert not [server for key, server in config["mcpServers"].items() if key != "field" and "alwaysLoad" in server], name
        assert not [path for path in built.files if path.name == "hook.py"]


@per_template
def test_a_packet_is_raw_sensor_data_and_its_frame_is_in_the_run_folder_after_the_run(template):
    """No packet has `seen`, `written`, `digest` or `header`, none holds a truth name, and every packet's `frame` exists in
    run_dir/frames after the run (the neutral frames folder was moved there)."""
    for arm in ARMS:
        run = run_dir(template, arm)
        names = {name for row in rows(run / TRUTH) for name in (row.get("things") or {}) if re.search(r"[-\d]", name)}
        sent = packets(run)
        assert names and sent
        for packet in sent:
            assert not {"seen", "written", "digest", "header"} & set(packet), packet
            text = json.dumps(packet)
            for name in names:
                assert not re.search(rf"(?<![\w-]){re.escape(name)}(?![\w-])", text), f"{name} reached the agent: {text[:200]}"
            for question in (packet.get("ask") or {}).get("questions") or []:
                assert not {"truth", "family", "floor"} & set(question), question
            if packet["status"] in ("ok", "pause"):
                assert (run / "frames" / packet["frame"]).is_file(), (arm, packet["frame"])
        assert not (field_driver.neutral_dir(run) / "frames").exists() and not (field_driver.neutral_dir(run) / "place").exists()


@per_template
def test_packet_times_are_the_runs_anchor_plus_mission_seconds_and_the_anchor_is_the_wall_clock_at_preparation(template):
    """Every packet's `time` is run.json's `anchor` plus its `t_s` (cut to the second), and the anchor was the wall clock when the run was
    prepared: inside the run's own window, so the world an agent sees is happening now, in every arm."""
    for arm in ARMS:
        run = run_dir(template, arm)
        meta = json.loads((run / "run.json").read_text(encoding="utf-8"))
        anchor = stamps.moment(meta["anchor"], "anchor")
        assert datetime.fromisoformat(meta["started_at"]) - timedelta(seconds=1) <= anchor <= datetime.fromisoformat(meta["ended_at"]), arm
        timed = [p for p in packets(run) if p["status"] in ("ok", "pause")]
        assert timed and all(0 <= p["t_s"] - (stamps.moment(p["time"], "time") - anchor).total_seconds() <= 1 for p in timed), arm


@per_template
def test_losses_pause_at_7_14_and_21_the_after_loss_slots_pair_across_arms_and_context_never_pauses(template):
    """loci and none pause exactly after observations 7, 14 and 21 (two compactions rows from the driver... here the scripted Tape's),
    the mission still completes, and the after-loss asks land one step later with the same steps in both arms; `context` never pauses,
    never compacts and is asked no after-loss question."""
    slots = {}
    for arm in ARMS:
        run = run_dir(template, arm)
        meta = json.loads((run / "run.json").read_text(encoding="utf-8"))
        assert meta["status"] == "complete" and meta["scripted"]["completed"] and meta["scripted"]["steps"] == STEPS
        pauses = [row["step"] for row in rows(run / "steps.jsonl") if row["status"] == "pause" and row["moved"]]
        asked = [(a["step"], a["trigger"]) for a in rows(run / ASKS) if a["trigger"] == "after_loss"]
        if arm == "context":
            assert not pauses and not rows(run / COMPACTIONS) and not asked and meta["loss"]["mode"] == "off"
            assert "compact_boundary" not in (run / TRANSCRIPT).read_text(encoding="utf-8")
        else:
            assert pauses == LOSSES and len(rows(run / COMPACTIONS)) == 3 and meta["scripted"]["forgets"] == 3, arm
            assert [step for step, _ in asked] == [L + 1 for L in LOSSES]
            slots[arm] = asked
    assert slots["loci"] == slots["none"]


def ledger_rows(run: Path, query: str) -> list[tuple]:
    """A query of the loci arm's kept place, read-only."""
    ledger = sqlite3.connect(f"file:{(run / 'place' / 'ledger.sqlite').as_posix()}?mode=ro", uri=True)
    try:
        return ledger.execute(query).fetchall()
    finally:
        ledger.close()


def annotated_at(run: Path) -> dict[str, int]:
    """Each handle the agent's `remember` calls gave a `seen` item, with the step of the first look it annotated it on (the call's
    `look` is the packet's frame; the reply's data block, its last line, lists the handles in the order of the items)."""
    parsed = field_grade.transcript(run / TRANSCRIPT)
    first: dict[str, int] = {}
    for call in (c for c in parsed["calls"] if c["name"] == "remember"):
        step = int(re.fullmatch(r"step-(\d+)\.png", call["input"]["look"]).group(1))
        for handle in json.loads(parsed["results"][call["id"]]["text"].splitlines()[-1])["handles"]:
            first.setdefault(handle, step)
    return first


@pytest.mark.xdist_group(f"field-{NOTES_TEMPLATE}")
def test_the_loci_notes_arm_marks_each_forced_loss_and_its_packets_after_it_carry_loci_s_line():
    """In the `loci-notes` arm the loop records one `loci.context` claim on `self` for each forced loss (3), each by producer `loop` and
    at the time of the first look after it (observations 8, 15 and 22); no packet before the first loss carries `memory`, every
    packet that does carries loci's own line (it starts `Memory here`), and at least one packet after a loss names a handle the agent
    annotated before that loss. The `loci` arm, which says nothing of context, holds no marker and no packet of it carries `memory`.
    Regression caught: a marker per look or per run, a marker by the agent's name, the line in the baseline arm, a note about things the
    memory never held."""
    run, baseline = run_dir(NOTES_TEMPLATE, NOTES), run_dir(NOTES_TEMPLATE, "loci")
    sent = {p["step"]: p for p in packets(run) if p["status"] in ("ok", "pause")}
    markers = ledger_rows(run, "SELECT runs.producer, claims.subject, claims.value, claims.valid_from FROM claims JOIN runs ON runs.id = claims.run "
                               "WHERE claims.attribute = 'loci.context' ORDER BY claims.rowid")
    assert [(producer, subject, json.loads(value)) for producer, subject, value, _ in markers] == [("loop", "self", "began")] * len(LOSSES)
    assert [datetime.fromisoformat(t) for *_, t in markers] == [stamps.moment(sent[loss + 1]["time"], "time") for loss in LOSSES]
    noted = {step: p["memory"] for step, p in sent.items() if "memory" in p}
    assert all(step > LOSSES[0] and line.startswith("Memory here") and "\n" not in line for step, line in noted.items()), noted
    handles = annotated_at(run)
    named = [(step, handle) for step, line in noted.items() for handle, seen in handles.items()
             if handle in line and seen <= max(loss for loss in LOSSES if loss < step)]
    assert named, ("no packet after a loss names a handle annotated before it", noted, handles)
    assert not ledger_rows(baseline, "SELECT id FROM claims WHERE attribute = 'loci.context'")
    assert packets(baseline) and not [p for p in packets(baseline) if "memory" in p]


@per_template
def test_the_loci_arm_keeps_one_place_whose_ledger_counts_the_loops_looks_and_the_remembers_the_transcript_shows(template):
    """run_dir/place exists after the run. Its runs with params.tool == remember are the loop's (`producer` loop: one a distinct observation
    the field server delivered, and one setup) and the agent's (`producer` agent), and the agent's number equals the `remember` calls
    in the transcript: the loop's recording is no call of the agent's. Regression caught: the agent recording looks again, a look the loop
    skipped (a pause's re-delivery counted twice), the loop writing under the agent's name."""
    run = run_dir(template, "loci")
    assert (run / "place" / "place.json").is_file() and (run / "place" / "ledger.sqlite").is_file()
    calls = [c for c in field_grade.transcript(run / TRANSCRIPT)["calls"] if c["name"] == "remember"]
    delivered = {p["step"] for p in packets(run) if p["status"] in ("ok", "pause")}
    by_producer = dict(ledger_rows(run, "SELECT producer, count(*) FROM runs WHERE json_extract(params, '$.tool') = 'remember' GROUP BY producer"))
    assert by_producer == {"loop": len(delivered) + 1, "agent": len(calls)} and len(delivered) == STEPS and calls


@per_template
def test_the_loop_recorded_every_observation_as_a_look_with_its_time_and_pose_before_the_agent_annotated_it_by_its_frame(template):
    """Each distinct observation the agent was sent is a look in the place, in step order, named by the packet's frame, at the packet's time,
    with the packet's pose (in loci's frame `pose`, `yaw_deg` the heading), and the camera was stated once with fields of view only. The
    agent's remembers name that look (`look` the packet's frame) and carry none of the recording fields, one for each step. Regression
    caught: a look recorded after the packet, with another time or another pose, an annotation that records again, one that names
    another frame."""
    run = run_dir(template, "loci")
    sent = {p["step"]: p for p in packets(run) if p["status"] in ("ok", "pause")}
    looks = ledger_rows(run, "SELECT looks.t, looks.files FROM looks JOIN runs ON runs.id = looks.id WHERE runs.producer = 'loop' ORDER BY looks.rowid")
    assert [[f["name"] for f in json.loads(files)] for _, files in looks] == [[sent[step]["frame"]] for step in sorted(sent)]
    assert [datetime.fromisoformat(t) for t, _ in looks] == [stamps.moment(sent[step]["time"], "time") for step in sorted(sent)]
    poses = ledger_rows(run, "SELECT value, uncertainty FROM claims WHERE attribute = 'loci.pose' ORDER BY rowid")
    for (value, doubt), step in zip(poses, sorted(sent), strict=True):
        told, pose = sent[step]["pose"], json.loads(value)
        assert (pose["frame"], pose["x"], pose["y"], pose["yaw_deg"]) == ("pose", told["x"], told["y"], told["heading_deg"])
        assert json.loads(doubt) == {"sigma_m": told["sigma_m"]}                        # the odometry's own doubt, as the packet said it
    [(setup,)] = ledger_rows(run, "SELECT value FROM claims WHERE attribute = 'loci.setup'")
    assert set(json.loads(setup)["sensors"]["camera"]) == {"hfov_deg", "vfov_deg"}
    annotations = [c["input"] for c in field_grade.transcript(run / TRANSCRIPT)["calls"] if c["name"] == "remember"]
    assert [a["look"] for a in annotations] == [sent[step]["frame"] for step in sorted(sent)]
    assert not [a for a in annotations if {"files", "time", "pose", "setup", "sensor", "mounts"} & set(a)]


def last_remember(run: Path) -> tuple[dict, list[str]]:
    """The input of the loci arm's last `remember` and the handles loci gave its `seen` items (the reply's data block, the result's last line)."""
    parsed = field_grade.transcript(run / TRANSCRIPT)
    call = [c for c in parsed["calls"] if c["name"] == "remember"][-1]
    return call["input"], json.loads(parsed["results"][call["id"]]["text"].splitlines()[-1])["handles"]


@per_template
def test_the_tape_arm_keeps_its_notes_and_every_frame_with_its_time_where_the_run_folder_can_read_them(template):
    """run_dir/place holds the tape arm's notes (one per observation), run_dir/frames the frames the packets named and the index beside it
    (`frames.index.jsonl`) a line for each, by the name and `time` of its packet; the tape server over those folders shows the latest
    frame as stored. Nothing of loci is in the run."""
    run = run_dir(template, "tape")
    sent = [p for p in packets(run) if p["status"] in ("ok", "pause")]
    served = sorted({p["frame"]: p for p in sent}.values(), key=lambda p: p["step"])
    assert len(served) == STEPS and not (run / "place" / "ledger.sqlite").exists()
    assert (run / "place" / "notes.txt").read_text(encoding="utf-8").count("\n\n") == STEPS
    assert frame_log.read(run / "frames") == [{"label": p["frame"], "file": p["frame"], "time": p["time"]} for p in served]
    text, images = tape.Tape(run / "place", run / "frames").call("frames", {})
    assert [data for data, _ in images] == [(run / "frames" / p["frame"]).read_bytes() for p in served[-2:]] and f"{STEPS} frames kept" in text


@per_template
def test_a_recall_without_as_of_after_the_last_step_finds_what_was_last_seen_present_and_around_you(template, tmp_path):
    """A live agent copies the packet time into `remember` and then recalls without `as_of`, so loci reads the wall clock. The packet
    times are a world happening now (the run's anchor plus t_s), so right after the last step what the loci arm saw last is present:
    the brief lists the things within reach under "Around you", each one present, and `what=` finds the same things present. (Times
    in the past made the whole memory days old: nothing around, "present 0.00; seen 17 d ago".)"""
    run = run_dir(template, "loci")
    final, handles = last_remember(run)
    sighted = dict(zip(handles, final["seen"], strict=True))
    static = [h for h, item in sighted.items() if item["dynamics"] != "mobile"]
    near = [h for h, item in sighted.items() if math.hypot(item["at"]["ahead_m"], item["at"]["left_m"]) <= AROUND_M]
    assert static and (near or template in OPEN_COUNTRY), (template, sighted)
    shutil.copytree(run / "place", tmp_path / "place")

    async def ask():
        async with loci_stdio.connect(loci_stdio.serve_argv(tmp_path / "place", recorded=True)) as session:
            brief = await session.call("recall", {"brief": True, "detail": True})
            rows = {h: (await session.call("recall", {"id": h, "detail": True})).data["items"][0] for h in static}
            by_words = await session.call("recall", {"what": sighted[static[0]]["kind"], "detail": True, "limit": 10})
            return brief, rows, {row["id"]: row for row in by_words.data["items"] if "id" in row}
    brief, rows, by_words = loci_stdio.run(ask())
    around = {thing["id"]: thing for thing in brief.data["around"]}
    assert set(near) <= set(around), (brief.text, near)
    assert ("Around you:" in brief.text) is bool(around) and all(thing["p_present"] >= 0.5 for thing in around.values()), brief.text
    assert all(row["p_present"] >= 0.5 and row["age_s"] < 3600 for row in rows.values()), rows
    assert by_words[static[0]]["p_present"] >= 0.5, by_words


@per_template
def test_grades_json_is_complete_and_only_the_loci_arm_has_writes(template):
    """grades.json holds the questions, the summary, the process, the writes and the outcome, every ask answered; `writes.remember_calls`
    is above zero for loci and zero otherwise; the loci and tape arms re-grounded after every loss (a recall; the notes and the latest
    frame), the others never."""
    for arm in ARMS:
        grades = json.loads((run_dir(template, arm) / "grades.json").read_text(encoding="utf-8"))
        assert {"questions", "summary", "process", "writes", "outcome", "template", "seed", "arm", "memory"} <= set(grades)
        assert grades["template"] == template and grades["arm"] == arm and grades["questions"]
        assert grades["summary"]["asked"] > 0 and grades["summary"]["answered"] == 1.0
        assert grades["process"]["dollars"] == 0.0 and grades["process"]["invalid_reports"] == 0
        assert all(q["memory"] in (True, False) for q in grades["questions"] if q["graded"])
        assert (grades["writes"]["remember_calls"] > 0) is (arm == "loci") and grades["memory"] == {"loci": "loci", "tape": "tape"}.get(arm, "none")
        assert grades["process"]["compactions"] == (0 if arm == "context" else 3)
        if arm in ("loci", "tape"):
            assert grades["process"]["reground"] == [True, True, True] and grades["writes"]["refused"] == 0
        else:
            assert grades["process"]["reground"] in ([], [False, False, False])


@per_template
def test_scripted_loci_beats_scripted_none_on_post_loss_memory_in_every_template(template):
    """The plumbing check, not the known-order claim: scripted loci scores strictly above scripted none on `score_post_loss_memory` in
    every template (the claim "on at least 3 of 4 and on the mean" holds whenever this does). Scripted `none` can only say unknown after
    a loss, so only broken plumbing fails it."""
    score = {arm: json.loads((run_dir(template, arm) / "grades.json").read_text(encoding="utf-8"))["summary"]["post_loss_memory"]
             for arm in ("loci", "none")}
    assert all(s is not None for s in score.values()), score
    assert score["loci"] > score["none"], score
