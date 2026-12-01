"""Free plumbing check for the loci (stage 1b), stage 1 and tape arms on SpatiotemporalBench (BUILD-PLAN §6, §7.4; LEDGER-AND-MENTAL-MAP §7;
AFTER-THE-KILL-RULE.md §10.2): the benchmark's own fake Claude command (`tests/claude_cli_fake.py`, plan keys `memory` and `memory_ask`)
drives a real `loci serve --recorded` (the 1b arm: the feed records each frame as the loop, the agent annotates), a real `loci serve` that
the agent writes every look into (`loci-s1`), or the real tape server, with the frames feed as `sense`, through the benchmark's runner
(`stbench eval claude:sonnet --memory SPEC`) on two short cases. No model, nothing paid.

    uv run --group e2e --group dev pytest e2e/test_stbench_plug.py -q

Skipped only when external data is missing: both of these must exist, and `uv` must be on PATH:
- `LOCI_STBENCH`: a SpatiotemporalBench checkout whose `--memory` SPEC takes no `prompt` (branch
  `claude/memory-prompt-optional`); default `~/.loci/benchmarks/SpatiotemporalBench`;
- `LOCI_STBENCH_DATA`: a release root compatible with that checkout (`private/<case>/case.json` and `scripts/`); default
  `~/.loci/benchmarks/release-060` (0.11.0).
Run it only when the checkout is not being edited. The run takes about 20 s (the four evals play at once)."""
from __future__ import annotations

import hashlib
import importlib.util
import json
import math
import os
import shutil
import sqlite3
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from pathlib import Path
from types import SimpleNamespace

import loci_stdio
import pytest
import stb_replay

from loci import contract
from loci_bench import data_paths, tape

CHECKOUT = data_paths.directory("SpatiotemporalBench", env="LOCI_STBENCH")
DATA = stb_replay.DATA
STBENCH = Path(__file__).resolve().parents[1] / "benchmarks" / "stbench"
CASES = 2
BOX = {"id": "plumbing box", "kind": "box", "at": {"x": 1, "y": 2, "frame": "map", "sigma_m": 0.5}}
# the 1b loci arm's agent: after each frame it annotates the look the loop recorded (one box, a note: it can only name the look by the file the
# header's label gives) and looks at it again; at each ask it reads memory
LOCI_PLAN = {"memory": [{"server": "loci", "tool": "remember", "arguments": {"look": "k{k}.jpg", "seen": [BOX], "note": "frame {k}"}},
                        {"server": "loci", "tool": "view", "arguments": {"look": "k{k}.jpg"}}],
             "memory_ask": [{"server": "loci", "tool": "recall", "arguments": {"brief": True}},
                            {"server": "loci", "tool": "recall", "arguments": {"what": "box"}}]}
# stage 1's agent (`loci-s1`): after each frame it remembers it itself (its file, a pose, one box) and looks at it again
S1_PLAN = {"memory": [{"server": "loci", "tool": "remember", "arguments": {
    "files": ["k{k}.jpg"], "pose": {"x": 1.0, "y": 2.0, "yaw_deg": 0.0}, "seen": [BOX], "note": "frame {k}"}},
    {"server": "loci", "tool": "view", "arguments": {"look": "k{k}.jpg"}}], "memory_ask": LOCI_PLAN["memory_ask"]}
# the tape arm's agent: a note a frame, that frame by its label, then what tape holds at that moment; at each ask it reads its notes
TAPE_PLAN = {"memory": [{"server": "tape", "tool": "notes", "arguments": {"text": "frame {k}"}},
                        {"server": "tape", "tool": "frames", "arguments": {"label": ["k{k}"]}},
                        {"server": "tape", "tool": "frames", "arguments": {}}],
             "memory_ask": [{"server": "tape", "tool": "notes", "arguments": {}}]}


def _missing() -> str | None:
    if not (CHECKOUT / "tests" / "claude_cli_fake.py").is_file():
        return f"no SpatiotemporalBench checkout at {CHECKOUT} (set LOCI_STBENCH)"
    if not (DATA / "private").is_dir():
        return f"no release data at {DATA} (set LOCI_STBENCH_DATA)"
    if shutil.which("uv") is None:
        return "uv is not on PATH"
    return None


pytestmark = [pytest.mark.xdist_group("stbench"), pytest.mark.skipif(_missing() is not None, reason=_missing() or "")]


def _short_cases() -> list[tuple[str, int]]:
    """The two short cases that ask a question and have the fewest frames, as (case id, frames)."""
    found = []
    for case in sorted((DATA / "private").iterdir()):
        info = case / "case.json"
        if info.is_file() and (case / "questions.jsonl").read_text(encoding="utf-8").strip():
            meta = json.loads(info.read_text(encoding="utf-8"))
            if meta["length"] == "short":
                found.append((meta["k1"] - meta["k0"], case.name))
    return [(case, frames) for frames, case in sorted(found)[:CASES]]


def _stbench(folder: Path, cases: list[str], memory: Path | None = None, calls: dict | None = None) -> SimpleNamespace:
    """`stbench eval claude:sonnet` on `cases` in the checkout over the fake command; what the fake recorded and the run left."""
    home = folder / "fake"
    home.mkdir(parents=True)
    plan = folder / "plan.json"
    plan.write_text(json.dumps({str(turn): calls for turn in range(CASES * 3)} if memory else {}), encoding="utf-8")   # a case is one turn
    out = folder / "out"
    env = {k: v for k, v in os.environ.items() if k != "VIRTUAL_ENV"}      # the checkout has its own environment
    argv = ["uv", "run", "python", str(STBENCH / "fake_claude_eval.py"), str(CHECKOUT / "tests" / "claude_cli_fake.py"),
            str(home), str(plan), "claude:sonnet", "--data", str(DATA), "--cases", ",".join(cases), "--workers", "1",
            "--out", str(out), *(["--memory", str(memory)] if memory else [])]
    done = subprocess.run(argv, cwd=CHECKOUT, env=env, capture_output=True, text=True, encoding="utf-8", timeout=300, check=False)
    assert done.returncode == 0, done.stdout[-2000:] + done.stderr[-2000:]
    path = home / "processes.jsonl"
    processes = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
    for record in processes:
        log = home / f"calls-{record['n']}.jsonl"
        record["calls"] = [json.loads(line) for line in log.read_text(encoding="utf-8").splitlines()] if log.exists() else []
    return SimpleNamespace(out=out, processes=processes)


@pytest.fixture(scope="module")
def played(tmp_path_factory):
    folder = tmp_path_factory.mktemp("stbench")
    spec_py = importlib.util.spec_from_file_location("stbench_spec", STBENCH / "spec.py")
    module = importlib.util.module_from_spec(spec_py)
    spec_py.loader.exec_module(module)
    specs = {}
    for arm in ("loci", "loci-s1", "tape"):
        specs[arm] = folder / f"{arm}.json"
        specs[arm].write_text(json.dumps(module.spec(Path(sys.executable), arm)), encoding="utf-8")
    cases = _short_cases()
    assert len(cases) == CASES, f"{DATA} has fewer than {CASES} short cases that ask a question"
    names = [case for case, _ in cases]
    with ThreadPoolExecutor(max_workers=4) as pool:         # four independent evals: each has its own folder, plan, fake home and out
        runs = {"loci": pool.submit(_stbench, folder / "loci", names, specs["loci"], LOCI_PLAN),
                "s1": pool.submit(_stbench, folder / "loci-s1", names, specs["loci-s1"], S1_PLAN),
                "tape": pool.submit(_stbench, folder / "tape", names, specs["tape"], TAPE_PLAN),
                "reference": pool.submit(_stbench, folder / "reference", names)}
    return SimpleNamespace(cases=dict(cases), spec={arm: json.loads(path.read_text(encoding="utf-8")) for arm, path in specs.items()},
                           **{name: run.result() for name, run in runs.items()})


def _shown(process: dict) -> int:
    """How many frames the fake was shown in a process."""
    return sum(1 for c in process["calls"] if c["tool"] == "next_frame" and c["text"].startswith("[k"))


def _served(played, process: dict) -> list[str]:
    """The first 16 hex digits of the sha256 of each frame the benchmark served in a process (the fake's image hash), in order: the case is
    the one with that many frames, and its frames are the release's own files."""
    [case] = [case for case, frames in played.cases.items() if frames == _shown(process)]
    return [hashlib.sha256(step["jpg"].read_bytes()).hexdigest()[:16] for step in stb_replay.load(case).steps]


def test_the_loci_arm_records_every_served_frame_as_a_look_before_the_models_next_call_and_the_agent_annotates_and_looks_again(played):
    # Contract (AFTER-THE-KILL-RULE §10.2): the frames feed, started with `--record {store}`, records each served frame as a look through its
    # own `loci serve` before it answers, so when the model's next call comes the look is there: the agent's `remember` that names the look
    # by the frame's file (`k<k>.jpg`; refused as `unknown_look` if the loop had not recorded it) and its `view` (the very bytes the benchmark
    # served) both succeed, one of each a frame, and a recall pair is answered at each ask; the agent's server, `loci serve {store}
    # --recorded`, says the recorded core. Regression caught: a feed that records after it answers or not at all, a look recorded under
    # another name, a `view` that returns another image, instructions other than the recorded core.
    assert set(played.spec["loci"]) == {"name", "serve", "sense"} and played.spec["loci"]["name"] == "loci"
    processes = played.loci.processes
    assert len(processes) == CASES and sorted(_shown(p) for p in processes) == sorted(played.cases.values())
    for process in processes:
        mine = [c for c in process["calls"] if c["server"] == "loci"]
        remembers, views = [c for c in mine if c["tool"] == "remember"], [c for c in mine if c["tool"] == "view"]
        assert len(remembers) == len(views) == _shown(process)
        assert [c["tool"] for c in mine if c["tool"] == "recall"], "the case asked nothing"
        assert not [c for c in mine if c["error"] or c["text"].startswith('{"error"')], [c["text"] for c in mine if c["error"]][:3]
        assert [c["images"] for c in views] == [[digest] for digest in _served(played, process)]
        assert process["server_instructions"]["loci"] == contract.core(recorded=True)
        assert process["server_instructions"]["stbench"] is None
        assert "mcp__loci" in process["argv"]                                       # the whole server is allowed


def test_the_agents_server_of_the_loci_spec_offers_the_recorded_tools_and_core_and_refuses_what_the_loop_records(played, tmp_path):
    # Contract: the SPEC's `serve` argv, filled as the benchmark fills it, starts the agent's role: `remember` without the recording fields
    # (and `look` required), the other three tools as they are, the recorded core. A recording field is refused by name, so an agent cannot
    # write a look of its own. Regression caught: a SPEC that serves the full stage 1 tools (the agent would record every look again).
    argv = [part.replace("{store}", str(tmp_path / "store")).replace("{model}", "m") for part in played.spec["loci"]["serve"]]
    assert "--recorded" in argv and "--files" not in argv

    async def ask():
        async with loci_stdio.connect(argv) as session:
            return session.instructions, session.tools, await session.call("remember", {"files": ["k0.jpg"], "look": "k0.jpg"})
    instructions, tools, refused = loci_stdio.run(ask())
    assert instructions == contract.core(recorded=True)
    assert [(t["name"], t["description"], t["input_schema"]) for t in tools] == [
        (t["name"], t["description"], t["input_schema"]) for t in contract.tools(recorded=True)]
    assert refused.error and refused.error["error"] == "unknown_field" and "files" in refused.error["where"]


def test_the_stage_1_arm_still_serves_loci_over_the_served_frames_for_an_agent_that_writes_every_look(played):
    # Contract: `--arm loci-s1` is stage 1's SPEC, kept to rerun it: `loci serve {store} --files {store}-frames`, the plain feed, and the full
    # stage 1 tools and core. After each frame the agent's remember of its file, pose and a box is accepted, and its `view` returns the very
    # bytes served. Regression caught: the 1b change leaking into the old arm (a loop's record the agent then repeats), a refused remember.
    assert set(played.spec["loci-s1"]) == {"name", "serve", "sense"} and played.spec["loci-s1"]["sense"][-1] == "{store}-frames"
    processes = played.s1.processes
    assert len(processes) == CASES and sorted(_shown(p) for p in processes) == sorted(played.cases.values())
    for process in processes:
        mine = [c for c in process["calls"] if c["server"] == "loci"]
        assert len([c for c in mine if c["tool"] == "remember"]) == len([c for c in mine if c["tool"] == "view"]) == _shown(process)
        assert not [c for c in mine if c["error"] or c["text"].startswith('{"error"')], [c["text"] for c in mine if c["error"]][:3]
        assert [c["images"] for c in mine if c["tool"] == "view"] == [[digest] for digest in _served(played, process)]
        assert process["server_instructions"]["loci"] == contract.core()


def test_the_tape_arm_serves_tape_over_exactly_the_frames_served_so_far(played):
    # Contract: tape beside the benchmark's tools over the folder the feed fills. At every memory call the folder holds the frames served so
    # far and no more (tape's own count of the frames kept equals the frames the model has been shown, and the latest is the one just
    # shown); each frame asked by its label comes back as the benchmark served it. Regression caught: a feed that ran ahead of the stream (the
    # runner reads one message ahead), a missing frame, a tape that opened another folder than the feed filled.
    assert set(played.spec["tape"]) == {"name", "serve", "sense"} and played.spec["tape"]["name"] == "tape"
    processes = played.tape.processes
    assert len(processes) == CASES and sorted(_shown(p) for p in processes) == sorted(played.cases.values())
    for process in processes:
        mine = [c for c in process["calls"] if c["server"] == "tape"]
        assert not [c for c in mine if c["error"] or c["text"].startswith('{"error"')], [c["text"] for c in mine if c["error"]][:3]
        shown = [c for c in mine if c["tool"] == "frames" and c["arguments"].get("label")]
        latest = [c for c in mine if c["tool"] == "frames" and not c["arguments"]]
        assert [c["images"] for c in shown] == [[digest] for digest in _served(played, process)]
        assert len(latest) == _shown(process)
        for k, call in enumerate(latest):
            assert call["text"].startswith(f"{k + 1} frames kept, k0 at") and f"k{k} at" in call["text"].split("The latest:")[1], call["text"]
        assert process["server_instructions"]["tape"] == tape.INSTRUCTIONS and process["server_instructions"]["stbench"] is None
        assert "mcp__tape" in process["argv"]


def test_the_system_prompt_is_the_reference_agents_with_nothing_appended(played):
    # Contract: no prompt in the SPEC means no guide, and the feed adds nothing the model reads: every arm's system prompt is the reference
    # run's, byte for byte, and the only server added is the memory's.
    reference = [p["system"] for p in played.reference.processes]
    assert all(reference) and all(p["servers"] == ["stbench"] for p in played.reference.processes)
    for arm, name in (("loci", "loci"), ("s1", "loci"), ("tape", "tape")):
        processes = getattr(played, arm).processes
        assert [p["system"] for p in processes] == reference
        assert all(sorted(p["servers"]) == sorted(["stbench", name]) for p in processes)


def _ledger(store: Path, query: str) -> list[tuple]:
    """A read-only query of a kept place's ledger."""
    db = sqlite3.connect(f"file:{(store / 'ledger.sqlite').as_posix()}?mode=ro", uri=True)
    try:
        return db.execute(query).fetchall()
    finally:
        db.close()


def test_each_case_keeps_one_place_where_the_loop_recorded_every_look_with_its_pose_and_the_agent_annotated_each_and_a_tape_place_with_a_note_a_frame(played):
    # Contract (AFTER-THE-KILL-RULE §10.1, §10.2): the case's one place holds, from the loop (`producer` loop), one look a frame in the order
    # served, named `k<k>.jpg`, each with the base's pose as the header shows it, and the camera stated once from the case's own camera
    # and robot (fields of view from the intrinsics, the mount of robot.json); and from the agent (`producer` agent) one annotation a frame,
    # so the box it named in every frame is one thing seen as many times as the case served frames (`recall what=box` through the CLI, on the
    # store the benchmark kept); tape kept its notes, one a frame. Regression caught: a look the loop did not write or wrote under the
    # agent's name, a pose that is not the header's, a setup that is not the robot's, a second recording by the agent.
    for case, frames in played.cases.items():
        store = played.loci.out / "cases" / case / "loci-store"
        assert (store / "place.json").is_file() and (store / "ledger.sqlite").is_file(), case
        steps = stb_replay.load(case).steps
        looks = _ledger(store, "SELECT looks.t, looks.files, runs.producer FROM looks JOIN runs ON runs.id = looks.id ORDER BY looks.rowid")
        assert [producer for _, _, producer in looks] == ["loop"] * frames, case
        assert [[f["name"] for f in json.loads(files)] for _, files, _ in looks] == [[f"k{k}.jpg"] for k in range(frames)]
        assert [datetime.fromisoformat(t) for t, _, _ in looks] == [datetime.fromisoformat(s["clock"]).replace(tzinfo=UTC) for s in steps]   # the header's clock, read as UTC
        by_tool = dict(_ledger(store, "SELECT producer, count(*) FROM runs WHERE json_extract(params, '$.tool') = 'remember' GROUP BY producer"))
        assert by_tool == {"loop": frames + 1, "agent": frames}, (case, by_tool)               # the loop's frames and its one setup; the agent's annotations
        poses = [json.loads(value) for (value,) in _ledger(store, "SELECT value FROM claims WHERE attribute = 'loci.pose' ORDER BY rowid")]
        for pose, step in zip(poses, steps, strict=True):
            x, y, z = step["pose"]["pos"]
            assert (pose["x"], pose["y"], pose["z"]) == pytest.approx((x, y, z), abs=1e-3) and pose["yaw_deg"] == pytest.approx(step["pose"]["yaw_deg"], abs=1e-3)
        [(setup,)] = _ledger(store, "SELECT value FROM claims WHERE attribute = 'loci.setup'")
        camera, robot = json.loads(setup)["sensors"]["camera"], load_robot(case)
        wide, high = robot["camera"]["hfov_deg"], robot["camera"]["height"] / robot["camera"]["width"]
        assert camera["hfov_deg"] == pytest.approx(wide, abs=0.01)
        assert camera["vfov_deg"] == pytest.approx(2 * math.degrees(math.atan(math.tan(math.radians(wide / 2)) * high)), abs=0.01)
        assert [camera["mount"][axis] for axis in "xyz"] == list(robot["camera"]["mount_m"]) and camera["mount"]["pitch_deg"] == robot["camera"]["pitch_deg"]
        done = subprocess.run([sys.executable, "-m", "loci.cli", "recall", str(store), '{"what": "box"}', "--json"],
                              capture_output=True, text=True, encoding="utf-8", timeout=120, check=False)
        assert done.returncode == 0, done.stderr
        items = json.loads(done.stdout)["items"]
        assert len(items) == 1 and items[0]["seen"] == frames, (case, items)
        notes = (played.tape.out / "cases" / case / "tape-store" / "notes.txt").read_text(encoding="utf-8")
        assert notes.count("\n\n") == frames and notes.startswith("frame 0\n\nframe 1\n\n"), case


def load_robot(case: str) -> dict:
    """The robot.json of a case's script, from the release."""
    script = json.loads((DATA / "private" / case / "case.json").read_text(encoding="utf-8"))["script"]
    return json.loads((DATA / "scripts" / script / "robot.json").read_text(encoding="utf-8"))
