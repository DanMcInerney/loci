"""T3 field missions' paid-session driver (field_driver.py; field-bench-plan.md §4; BUILD-PLAN §5): the command a session starts with,
and the messages the driver sends it. A fake `claude` on PATH speaks stream-json: it reads user messages from stdin, plays the field
server's side by appending steps.jsonl rows (a "pause" row at the forced-loss steps, an "end" row at the last step), emits a
compact_boundary when it is sent `/compact` (the driver writes compactions.jsonl from it: there are no hooks), and records every
message it received in received.jsonl. Never starts the real claude."""
from __future__ import annotations

import json
import os
import shutil
import stat
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import pytest

from loci_bench import field_arms, field_driver, field_run
from loci_bench.errors import BenchError
from loci_bench.field_types import COMPACTIONS, CONTINUE_TEXT, STEPS, Scenario, rows

ARM = {"name": "loci", "loci": True, "loss": True}
NONE = {"name": "none", "loci": False, "loss": True}
TAPE = {"name": "tape", "loci": False, "tape": True, "loss": True}
PROMPT = "Begin the mission: call step for your first observation, then keep stepping until the status is \"end\" (40 steps)."
FORCED = {"mode": "forced", "after": [3, 6], "compact_tokens": 0}
AUTO = {"mode": "auto", "after": [], "compact_tokens": 25_000}
OFF = {"mode": "off", "after": [], "compact_tokens": 0}
COMPACT = "/compact"                                                  # what a forced pause sends

# The fake claude. params.json (beside it): "steps" (the last step: its row is `end`), "pauses" (steps whose row is `pause`),
# "quit_after" (the first turn writes this many rows, then stops early), "ignore_continues" (CONTINUE messages that make no
# progress), "no_boundary", "error_on_prompt", "hang" (spawn a child, then never answer), "memory_fails_at" (the row of this step is the
# field server's `memory_failed`: the loop's record was refused, and nothing after it is written), "mcp_status" ({server: status}: how the
# init event reports a server that did not connect) and "no_tools" (servers whose tools the init event does not list). The first turn opens
# with the init event Claude Code prints, naming every server of --mcp-config, connected and with a tool each, unless these say otherwise.
FAKE = r'''
import json, os, subprocess, sys, time
from pathlib import Path

P = json.loads(Path(__file__).with_name("params.json").read_text(encoding="utf-8"))
RUN = Path(P["run"])                          # the session's cwd is a neutral folder: the run folder comes through params.json


def init_event():
    servers = json.loads(Path(sys.argv[sys.argv.index("--mcp-config") + 1]).read_text(encoding="utf-8"))["mcpServers"]
    status = {**dict.fromkeys(servers, "connected"), **P.get("mcp_status", {})}
    return {"type": "system", "subtype": "init", "session_id": "s1", "mcp_servers": [{"name": name, "status": status[name]} for name in servers],
            "tools": [f"mcp__{name}__tool" for name in servers if name not in P.get("no_tools", [])]}


def lines(name):
    path = RUN / name
    return path.read_text(encoding="utf-8").splitlines() if path.is_file() else []


def append(name, row):
    with (RUN / name).open("a", encoding="utf-8") as stream:
        stream.write(json.dumps(row) + "\n")


def emit(event):
    data = (json.dumps(event) + "\n").encode()
    sys.stdout.buffer.write(data)
    sys.stdout.buffer.flush()
    with (RUN / "emitted.jsonl").open("ab") as stream:
        stream.write(data)


json.dump({k: v for k, v in os.environ.items() if k.startswith(("CLAUDE", "DISABLE", "ANTHROPIC"))}, open(RUN / "env.json", "w"))
json.dump({"cwd": str(Path.cwd()), "argv": sys.argv}, open(RUN / "launch.json", "w"))
n, paused, consumed, ignored, turns = 0, None, 0, 0, 0


def work(limit=None):
    global n, paused, consumed
    if paused is not None:
        if len(lines("compactions.jsonl")) <= consumed:          # still paused: the same pause packet, nothing advances
            append("steps.jsonl", {"step": paused, "status": "pause"})
            return
        consumed, paused = len(lines("compactions.jsonl")), None
    while n <= P["steps"] and (limit is None or n < limit):
        if n == P.get("memory_fails_at"):
            append("steps.jsonl", {"step": n, "status": "memory_failed", "error": "memory_refused", "message": "loci refused the loop's record: x"})
            return
        status = "end" if n == P["steps"] else "pause" if n in P.get("pauses", []) else "ok"
        append("steps.jsonl", {"step": n, "status": status})
        n += 1
        if status == "pause":
            paused = n - 1
            return
        if status == "end":
            return


for raw in sys.stdin.buffer:
    text = json.loads(raw)["message"]["content"]
    first = turns == 0
    turns += 1
    append("received.jsonl", {"text": text})
    if first:
        emit(init_event())
        if P.get("mcp_status") or P.get("no_tools"):
            time.sleep(60)                        # a model takes a while over its first turn: the driver is to end the session before it is over
    if first and P.get("hang"):
        child = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(120)"])
        (RUN / "child.pid").write_text(str(child.pid))
        time.sleep(120)
    if text.startswith("/compact"):
        if not P.get("no_boundary"):
            emit({"type": "system", "subtype": "compact_boundary", "compact_metadata": {"trigger": "manual", "pre_tokens": 1234}})
    elif first:
        work(P.get("quit_after"))
    elif ignored < P.get("ignore_continues", 0):
        ignored += 1
    else:
        work()
    if first and P.get("error_on_prompt"):
        emit({"type": "result", "subtype": "error_max_budget_usd", "is_error": True, "session_id": "s1", "num_turns": turns})
    else:
        emit({"type": "result", "subtype": "success", "session_id": "s1", "num_turns": turns, "total_cost_usd": 0.01 * turns,
              "usage": {"input_tokens": 100 * turns, "output_tokens": 20 * turns}, "result": "stopped"})
'''


def scenario(steps: int = 40) -> Scenario:
    return Scenario(template="scout_follow", seed=1, steps=steps, mission="Find the person in a red top",
                    body="a wheeled robot", robot={}, world={})


def option(argv, flag):
    return argv[argv.index(flag) + 1]


def install_fake(tmp_path: Path, monkeypatch, params: dict | None = None) -> None:
    """A `claude` on PATH (a .cmd shim on Windows) that runs FAKE with PARAMS (and the run folder, `run`)."""
    script = tmp_path / "bin" / "fake_claude.py"
    script.parent.mkdir()
    script.write_text(FAKE, encoding="utf-8")
    (script.parent / "params.json").write_text(json.dumps({"run": str(tmp_path / "run"), **(params or {})}), encoding="utf-8")
    if sys.platform == "win32":
        launcher = script.parent / "claude.cmd"
        launcher.write_text(f'@"{sys.executable}" "{script}" %*\r\n', encoding="utf-8")
    else:
        launcher = script.parent / "claude"
        launcher.write_text(f'#!/bin/sh\nexec "{sys.executable}" "{script}" "$@"\n', encoding="utf-8")
        launcher.chmod(launcher.stat().st_mode | stat.S_IEXEC)
    monkeypatch.setenv("PATH", str(script.parent) + os.pathsep + os.environ["PATH"])


@pytest.fixture(autouse=True)
def private_temp(tmp_path, monkeypatch):
    """The neutral folders are made under the temp directory: this test's own, so tests never share or litter the real one."""
    monkeypatch.setattr(tempfile, "tempdir", str(tmp_path / "temp"))


def build(run_dir: Path, loss: dict = AUTO, steps: int = 40, arm: dict = ARM, env: dict | None = None):
    return field_driver.invocation(run_dir, scenario(steps), arm, model="claude-haiku-4-5", effort="default",
                                   loss=loss, run_usd=1.5, env=env or {"PATH": "/bin"})


def play(tmp_path: Path, monkeypatch, params: dict, loss: dict, run_seconds: float = 60, arm: dict = ARM) -> tuple[Path, dict]:
    """One session of the fake claude: (the run folder, what run_session records)."""
    install_fake(tmp_path, monkeypatch, params)
    run_dir = tmp_path / "run"
    run_dir.mkdir()
    session = build(run_dir, loss, env=field_run.session_env(), arm=arm)
    return run_dir, field_driver.run_session(run_dir, session, run_seconds=run_seconds, loss=loss)


def received(run_dir: Path) -> list[str]:
    return [json.loads(line)["text"] for line in (run_dir / "received.jsonl").read_text(encoding="utf-8").splitlines()]


def alive(pid: int) -> bool:
    if sys.platform == "win32":
        out = subprocess.run(["tasklist", "/FI", f"PID eq {pid}", "/NH"], capture_output=True, text=True, check=False).stdout
        return str(pid) in out
    try:
        os.kill(pid, 0)
    except OSError:
        return False
    return True


# --- the session's invocation -------------------------------------------------------------------------------------------

@pytest.mark.parametrize(("loss", "env"), [
    (FORCED, {"DISABLE_AUTO_COMPACT": "1"}),
    (OFF, {"DISABLE_AUTO_COMPACT": "1"}),
    (AUTO, {"CLAUDE_CODE_AUTO_COMPACT_WINDOW": "100000", "CLAUDE_AUTOCOMPACT_PCT_OVERRIDE": "32"}),
])
def test_the_loss_mode_sets_the_compaction_knobs_and_they_survive_the_environment_isolation(tmp_path, loss, env):
    """Forced and off turn auto-compaction off (the driver's /compact is the only compaction); auto compacts at the planned
    size: window 100000 and pct = ceil(25000 / 800). The knobs are added after _isolated_env, which strips every CLAUDE*
    variable (a stale override included), and no auto memory in any mode."""
    stale = {"PATH": "/bin", "CLAUDE_AUTOCOMPACT_PCT_OVERRIDE": "99", "CLAUDE_SESSION_ID": "old", "DISABLE_AUTO_COMPACT": "1"}
    _, built, _, _ = build(tmp_path, loss, env=stale if loss is AUTO else None)
    assert built.env["CLAUDE_CODE_DISABLE_AUTO_MEMORY"] == "1" and "CLAUDE_SESSION_ID" not in built.env
    for key in ("DISABLE_AUTO_COMPACT", "CLAUDE_AUTOCOMPACT_PCT_OVERRIDE", "CLAUDE_CODE_AUTO_COMPACT_WINDOW"):
        assert built.env.get(key) == env.get(key), key


def test_a_session_reads_stream_json_input_and_a_threshold_that_cannot_fire_is_refused(tmp_path):
    """The driver feeds user messages over stdin, so the command asks for stream-json input; thresholds above window - 33000
    never fire and are refused."""
    _, built, _, _ = build(tmp_path)
    assert option(built.argv, "--input-format") == "stream-json" and option(built.argv, "--output-format") == "stream-json"
    with pytest.raises(BenchError) as raised:
        field_driver.compaction_env(70_000)
    assert raised.value.code == "invalid_config"


def test_the_session_has_the_robot_prompt_no_builtin_tools_slash_commands_and_the_field_server(tmp_path):
    """The field session replaces the coding prompt (the same text in every arm), drops built-ins, keeps /compact working and allows
    only mcp__field for an arm without loci."""
    _, built, prompt, _ = build(tmp_path, arm=NONE)
    argv = built.argv
    assert "--disable-slash-commands" not in argv
    assert option(argv, "--tools") == ""
    system_file = Path(option(argv, "--system-prompt-file"))
    assert built.files[system_file] == field_arms.SYSTEM.replace("{body}", "a wheeled robot").replace(
        "{mission}", "Find the person in a red top").replace("{steps}", "40")
    assert prompt == PROMPT
    assert argv[argv.index("--allowedTools") + 1:argv.index("--allowedTools") + 2] == ["mcp__field"]
    assert option(argv, "--max-budget-usd") == "1.5" and option(argv, "--max-turns") == "200"
    config = json.loads(next(text for path, text in built.files.items() if path.name == "mcp.json"))
    assert list(config["mcpServers"]) == ["field"]
    server = config["mcpServers"]["field"]
    assert server["alwaysLoad"] is True and server["args"][2:4] == ["serve", tmp_path.as_posix()] and "--perception" not in server["args"]
    assert server["args"][:2] == ["-m", "loci_bench.field_entry"]


def test_an_arm_with_loci_gets_the_agents_recorded_loci_serve_as_a_second_server_on_the_neutral_place(tmp_path):
    """BUILD-PLAN §5, AFTER-THE-KILL-RULE.md §10: for the loci arm `mcp.json` also holds `loci`: `[python, -m, loci.cli, serve,
    <neutral>/place, --recorded, --model, MODEL]` (no files folder: the loop's own server, which the field server starts, reads the frames
    and the place keeps them) with no `alwaysLoad` (a user's `claude mcp add loci ...` writes none: loci's tools load through the `_meta`
    each carries; only the field server is marked), and both servers are allowed. loci's own text is its instructions; the field side adds none."""
    run_dir = tmp_path / "runs" / "t-s1" / "loci"
    _, built, _, _ = build(run_dir, arm=ARM)
    neutral = field_driver.neutral_dir(run_dir)
    config = json.loads(next(text for path, text in built.files.items() if path.name == "mcp.json"))
    assert list(config["mcpServers"]) == ["field", "loci"]
    loci = config["mcpServers"]["loci"]
    assert "alwaysLoad" not in loci and config["mcpServers"]["field"]["alwaysLoad"] is True and loci["command"] == sys.executable
    assert loci["args"] == ["-m", "loci.cli", "serve", (neutral / "place").as_posix(), "--recorded", "--model", "claude-haiku-4-5"]
    allowed = built.argv[built.argv.index("--allowedTools") + 1:built.argv.index("--allowedTools") + 3]
    assert allowed == ["mcp__field", "mcp__loci"]
    assert field_driver.loci_argv(run_dir, "m", field_arms.RECORDED) == [sys.executable, "-m", "loci.cli", "serve", (neutral / "place").as_posix(),
                                                                         "--recorded", "--model", "m"]


def test_a_pose_free_source_keeps_stage_1s_agent_written_looks_so_loci_is_served_in_its_default_role_over_the_frames(tmp_path):
    """AFTER-THE-KILL-RULE §4, §5: a loop that reports no pose keeps stage 1's agent-written looks (the recorded role cannot state a pose). For
    a pose-free scenario (`world.poseless`) the loci arm's second server is `loci serve <neutral>/place --files <neutral>/frames --model M`, the
    default role, and mcp.json holds exactly that. Regression caught: the recorded role on a video, whose agent could then never say where a
    frame was taken from, and whose looks nobody would record."""
    run_dir = tmp_path / "runs" / "vsi" / "loci"
    video = scenario()
    video.world["poseless"] = True
    _, built, _, _ = field_driver.invocation(run_dir, video, ARM, model="claude-haiku-4-5", effort="default", loss=AUTO, run_usd=1.5, env={"PATH": "/bin"})
    neutral = field_driver.neutral_dir(run_dir)
    config = json.loads(next(text for path, text in built.files.items() if path.name == "mcp.json"))
    assert config["mcpServers"]["loci"]["args"] == ["-m", "loci.cli", "serve", (neutral / "place").as_posix(), "--files", (neutral / "frames").as_posix(),
                                                    "--model", "claude-haiku-4-5"]
    with pytest.raises(BenchError) as raised:
        field_driver.loci_argv(run_dir, "m", "annotates")
    assert raised.value.code == "invalid_config" and raised.value.allowed == [field_arms.RECORDED, field_arms.WRITES]


def test_the_tape_arm_gets_tape_as_a_second_server_on_the_same_neutral_place_and_frames(tmp_path):
    """LEDGER-AND-MENTAL-MAP §7: for the tape arm `mcp.json` holds `field` and `tape`: `[python, -m, loci_bench.tape, serve,
    <neutral>/place, --frames, <neutral>/frames]`, the folders loci's arm would use (so the two arms differ in the memory and nothing
    else), no `alwaysLoad` on it (the tools carry `_meta`), and both servers are allowed."""
    run_dir = tmp_path / "runs" / "t-s1" / "tape"
    _, built, _, _ = build(run_dir, arm=TAPE)
    neutral = field_driver.neutral_dir(run_dir)
    config = json.loads(next(text for path, text in built.files.items() if path.name == "mcp.json"))
    assert list(config["mcpServers"]) == ["field", "tape"]
    memory = config["mcpServers"]["tape"]
    assert "alwaysLoad" not in memory and memory["command"] == sys.executable
    assert memory["args"] == ["-m", "loci_bench.tape", "serve", (neutral / "place").as_posix(), "--frames", (neutral / "frames").as_posix()]
    assert built.argv[built.argv.index("--allowedTools") + 1:built.argv.index("--allowedTools") + 3] == ["mcp__field", "mcp__tape"]
    assert field_driver.tape_argv(run_dir) == [sys.executable, *memory["args"]]


def test_collect_moves_the_place_the_frames_and_the_frames_index_into_the_run_folder(tmp_path):
    """After the session the neutral place, frames and the index beside the frames are the run folder's, and the index still pairs with
    its folder there (tape's `frames` and a reader of the run find the frames by it). Regression caught: the index left behind in the
    temp folder, or moved under a name its folder no longer finds."""
    from loci_bench import frame_log

    run_dir = tmp_path / "run"
    run_dir.mkdir()
    neutral = field_driver.neutral_dir(run_dir)
    try:
        (neutral / "place").mkdir(parents=True)
        (neutral / "place" / "notes.txt").write_text("a note\n\n", encoding="utf-8")
        (neutral / "frames").mkdir()
        (neutral / "frames" / "step-00000.png").write_bytes(b"png")
        frame_log.record(neutral / "frames", "step-00000.png", "step-00000.png", "2026-01-01T00:00:00Z")
        assert field_driver.collect(run_dir) is None
        assert (run_dir / "place" / "notes.txt").is_file() and (run_dir / "frames" / "step-00000.png").read_bytes() == b"png"
        assert frame_log.read(run_dir / "frames") == [{"label": "step-00000.png", "file": "step-00000.png", "time": "2026-01-01T00:00:00Z"}]
        assert not neutral.joinpath("frames").exists() and not frame_log.index_path(neutral / "frames").exists()
    finally:
        shutil.rmtree(neutral, ignore_errors=True)


def test_there_are_no_hooks_and_nothing_to_launch_them(tmp_path):
    """The settings are `{"disableAllHooks": true}`: no SessionStart, PostCompact or Stop hook, no launcher script in the neutral
    folder and no run folder in the environment (the driver writes compactions.jsonl and nudges an early stop itself)."""
    for arm in (ARM, NONE):
        run_dir = tmp_path / "a folder with spaces" / arm["name"]
        _, built, _, settings = build(run_dir, arm=arm)
        assert settings == {"disableAllHooks": True} and json.loads(option(built.argv, "--settings"))["disableAllHooks"] is True
        assert "hooks" not in json.loads(option(built.argv, "--settings"))
        assert not [p for p in built.files if p.name == "hook.py"] and "LOCI_FIELD_RUN" not in built.env
        assert not hasattr(field_driver, "hooks") and not hasattr(field_driver, "launcher")


@pytest.mark.parametrize("loss", [FORCED, OFF, AUTO])
def test_no_claude_md_is_written_in_any_loss_mode(tmp_path, loss):
    """No arm has compact instructions now: no CLAUDE.md, no added directory, whatever the loss mode."""
    _, built, _, _ = build(tmp_path, loss)
    assert not [p for p in built.files if p.name == "CLAUDE.md"] and "--add-dir" not in built.argv
    assert "CLAUDE_CODE_ADDITIONAL_DIRECTORIES_CLAUDE_MD" not in built.env


def test_a_forced_pause_sends_a_plain_compact():
    """The message at a forced pause is exactly `/compact`, for every arm."""
    assert field_driver.COMPACT == "/compact"


def test_nothing_the_session_is_handed_names_its_arm_template_seed_or_results_folder(tmp_path, monkeypatch):
    """Regression (calibration-1): after a compaction Claude Code's summary said "read the full transcript at ...<the cwd,
    encoded>", and the cwd was RUN_DIR/agent, the agent's own arm, template and seed. The session's cwd and every file it reads or
    may echo (mcp.json, the system prompt) are in a neutral folder named by a hash, and so are loci's place and files folders;
    only the field server's args (inside mcp.json) carry the run folder."""
    run_dir = tmp_path / "zq-results-9" / "runs" / "wombat_run-s77" / "kestrel-arm"
    _, built, _, settings = build(run_dir, AUTO, arm={**ARM, "name": "kestrel-arm"})
    names = ("zq-results-9", "wombat_run", "s77", "kestrel-arm", "wombat", "kestrel")
    neutral = field_driver.neutral_dir(run_dir)
    for path in (built.cwd, *built.files):
        assert neutral in (path, *path.parents), path
    handed = [str(built.cwd), *built.argv, json.dumps(settings), *map(str, built.files)]
    for text in handed:
        for name in names:
            assert name not in text, (name, text)
    assert names[0] not in str(neutral) and neutral.parent.name == "robot-sessions" and len(neutral.name) == 12
    mcp = json.loads(next(t for p, t in built.files.items() if p.name == "mcp.json"))
    assert run_dir.resolve().as_posix() in mcp["mcpServers"]["field"]["args"]            # the field server still gets the real folder
    for name in names:
        assert name not in json.dumps(mcp["mcpServers"]["loci"])                          # loci's does not
    assert field_driver.neutral_dir(run_dir) == neutral != field_driver.neutral_dir(run_dir.parent / "other-arm")


@pytest.mark.skipif(sys.platform != "win32", reason="the extended-length prefix is Windows'")
def test_a_run_folder_has_one_neutral_folder_whether_or_not_resolve_keeps_the_extended_length_prefix(tmp_path):
    """Regression (18 October): Python 3.13's `Path.resolve()` sometimes keeps Windows' extended-length prefix on a folder that
    exists, while a sibling folder is being made. `prepare` and `loci_argv` then hashed two spellings of one folder: the field server saved its frames in
    one neutral folder and `loci serve --files` read another, and a file the agent named was `not_found` (about 1 run in 4 of the VSI smoke)."""
    run_dir = tmp_path / "out" / "runs" / "t-s1" / "loci"
    run_dir.mkdir(parents=True)
    extended = Path("\\\\?\\" + str(run_dir))                      # the same folder, spelled \\?\C:\...
    assert field_driver.neutral_dir(extended) == field_driver.neutral_dir(run_dir)


def test_a_field_session_asks_for_no_structured_answer_and_waits_for_a_cold_mcp_start(tmp_path):
    """The mission ends by reaching `end`, so no --json-schema (its structured-output turn and retries would end a run early);
    the field server (imports, MuJoCo) gets 30 s to connect, not the 5 s default of an always-loaded server."""
    _, built, _, _ = build(tmp_path)
    assert "--json-schema" not in built.argv
    assert built.env["MCP_TIMEOUT"] == "30000" and built.env["MCP_CONNECT_TIMEOUT_MS"] == "30000"


def test_every_path_a_session_is_handed_is_absolute_even_from_a_relative_run_folder(tmp_path, monkeypatch):
    """The session starts in RUN_DIR/agent, so a relative path (from `--out benchmarks/field/p0`) would point at
    RUN_DIR/agent/RUN_DIR/...: claude finds no mcp.json, every run is recorded incomplete and never retried."""
    monkeypatch.chdir(tmp_path)
    _, built, _, _ = build(Path("out/runs/t-s1/loci"))
    config = json.loads(next(t for p, t in built.files.items() if p.name == "mcp.json"))
    server = config["mcpServers"]["field"]["args"]
    paths = {"--mcp-config": option(built.argv, "--mcp-config"), "--system-prompt-file": option(built.argv, "--system-prompt-file"),
             "server run": server[3]}
    loci = config["mcpServers"]["loci"]["args"]
    paths |= {"loci place": loci[3]}
    assert all(Path(value).is_absolute() for value in paths.values()), paths
    assert Path(paths["server run"]) == tmp_path / "out" / "runs" / "t-s1" / "loci"
    assert all(path.is_absolute() for path in built.files) and built.cwd.is_absolute()


# --- the messages the driver sends --------------------------------------------------------------------------------------

def test_a_forced_loss_is_one_compact_and_one_continue_at_each_pause_and_nothing_else(tmp_path, monkeypatch):
    """The session pauses after steps 3 and 6 of 8. The driver sends the arm's prompt, then at each pause `/compact` and, once
    that turn is over, the one CONTINUE_TEXT: exactly this sequence, and nothing at the end (it closes stdin instead). The
    record carries the schedule, the compact_boundary count and the compactions.jsonl rows the driver wrote from them, with no mismatch
    flag; the compact
    environment leaves auto-compaction off; transcript.jsonl is every line the session printed."""
    run_dir, record = play(tmp_path, monkeypatch, {"steps": 8, "pauses": [3, 6]}, FORCED)
    assert received(run_dir) == [PROMPT, COMPACT, CONTINUE_TEXT, COMPACT, CONTINUE_TEXT]
    assert record["status"] == "complete" and record["error"] is None and record["steps_done"] == 8
    assert (record["loss_schedule"], record["pauses"], record["compactions"], record["compaction_rows"]) == ([3, 6], 2, 2, 2)
    assert record["compaction_triggers"] == ["manual", "manual"]
    assert "loss_mismatch" not in record and "compaction_hook_mismatch" not in record and "post_compact_rows" not in record
    assert [json.loads(line)["status"] for line in (run_dir / STEPS).read_text(encoding="utf-8").splitlines()].count("pause") == 2
    seen = json.loads((run_dir / "env.json").read_text(encoding="utf-8"))
    launch = json.loads((run_dir / "launch.json").read_text(encoding="utf-8"))          # the session ran in the neutral folder
    assert Path(launch["cwd"]).resolve() == (field_driver.neutral_dir(run_dir) / "agent").resolve()
    assert seen["DISABLE_AUTO_COMPACT"] == "1" and "CLAUDE_AUTOCOMPACT_PCT_OVERRIDE" not in seen
    logged = rows(run_dir / COMPACTIONS)                                              # the driver is that journal's one writer
    assert [(row["trigger"], row["pre_tokens"]) for row in logged] == [("manual", 1234)] * 2 and all(row["time"].endswith("Z") for row in logged)
    emitted = (run_dir / "emitted.jsonl").read_text(encoding="utf-8").splitlines()
    assert (run_dir / "transcript.jsonl").read_text(encoding="utf-8").splitlines() == emitted
    assert json.loads(emitted[-1])["type"] == "result" and len(emitted) == 8        # the init event, 2 boundaries, 5 results
    assert record["usage"]["dollars"] == pytest.approx(0.05) and record["session_id"] == "s1"
    assert (run_dir / "prompt.txt").is_file() and (run_dir / "settings.json").is_file()


def test_a_forced_loss_the_session_did_not_meet_is_flagged(tmp_path, monkeypatch):
    """The plan said pauses after 3, 6 and 7, but the session paused only twice: two compact_boundary events against a
    schedule of three. The run is still recorded, with `loss_mismatch` naming the schedule and both counts, so the report
    leaves it out of the primary."""
    _, record = play(tmp_path, monkeypatch, {"steps": 8, "pauses": [3, 6]}, {**FORCED, "after": [3, 6, 7]})
    assert record["loss_mismatch"] == {"schedule": [3, 6, 7], "compact_boundary": 2}
    assert record["status"] == "complete"


def test_an_agent_that_stops_early_is_told_to_continue_and_three_nudges_are_allowed(tmp_path, monkeypatch):
    """The agent stops after two rows and ignores two CONTINUE_TEXT messages: the third works, so nothing is lost. With no loss
    planned (mode off) the driver never sends /compact, and a run that ends is complete."""
    run_dir, record = play(tmp_path, monkeypatch, {"steps": 5, "quit_after": 2, "ignore_continues": 2}, OFF)
    assert received(run_dir) == [PROMPT, CONTINUE_TEXT, CONTINUE_TEXT, CONTINUE_TEXT]
    assert record["status"] == "complete" and record["steps_done"] == 5 and record["pauses"] == 0
    assert record["loss_schedule"] == [] and "loss_mismatch" not in record


def test_the_early_stop_nudge_is_capped_at_three_and_the_run_is_incomplete(tmp_path, monkeypatch):
    """An agent that never makes progress again gets the prompt and exactly three CONTINUE_TEXT messages; the fourth silence
    ends the run `incomplete` with the reason, its stdin closed so the process exits."""
    run_dir, record = play(tmp_path, monkeypatch, {"steps": 5, "quit_after": 1, "ignore_continues": 99}, OFF)
    assert received(run_dir) == [PROMPT, CONTINUE_TEXT, CONTINUE_TEXT, CONTINUE_TEXT]
    assert record["status"] == "incomplete" and "3 times" in record["error"] and record["steps_done"] == 0


def test_a_pause_that_is_not_lifted_is_nudged_not_compacted_again(tmp_path, monkeypatch):
    """After /compact and CONTINUE_TEXT the agent stops again without a step (the pause row is still the last): the driver
    nudges instead of compacting a second time for the same pause, so one scheduled loss is one compaction."""
    run_dir, record = play(tmp_path, monkeypatch, {"steps": 6, "pauses": [2], "ignore_continues": 1}, {**FORCED, "after": [2]})
    assert received(run_dir) == [PROMPT, COMPACT, CONTINUE_TEXT, CONTINUE_TEXT]
    assert record["status"] == "complete" and record["compactions"] == 1 and "loss_mismatch" not in record


@pytest.mark.parametrize("arm, server, params, why", [
    (ARM, "loci", {"mcp_status": {"loci": "failed"}}, "the loci server did not connect (status failed)"),
    (ARM, "loci", {"mcp_status": {"loci": "pending"}}, "the loci server did not connect (status pending)"),
    (ARM, "loci", {"no_tools": ["loci"]}, "the loci server connected but lists no tool"),
    (TAPE, "tape", {"mcp_status": {"tape": "failed"}}, "the tape server did not connect (status failed)"),
])
def test_a_memory_server_that_did_not_connect_ends_the_run_at_the_init_event_with_that_error(tmp_path, monkeypatch, arm, server, params, why):
    """A run whose memory server never connected would play as `none` and be scored as the arm. The session's init event names each server's
    status and tools: one that is not connected, or connected with no tool listed, ends the session at once (it is killed, the agent has done
    nothing) and is the run's error, said plainly. Regression caught: a loci run that silently turns into a `none` run."""
    run_dir, record = play(tmp_path, monkeypatch, {"steps": 8, **params}, OFF, arm=arm)
    assert record["status"] == "incomplete" and record["error"].startswith(f"{field_driver.MCP_FAILED}: {why}") and server in record["error"]
    assert record["steps_done"] == 0 and not rows(run_dir / STEPS)


def test_every_server_connected_with_its_tools_listed_is_no_error(tmp_path, monkeypatch):
    """The init event of a healthy session (the field server and loci, each connected and listing a tool) changes nothing: the mission is
    played to its end."""
    _, record = play(tmp_path, monkeypatch, {"steps": 5}, OFF)
    assert record["status"] == "complete" and record["error"] is None


def test_a_refused_record_of_the_loop_ends_the_run_at_once_and_is_its_error(tmp_path, monkeypatch):
    """The field server journals `memory_failed` when loci refuses the loop's record of a look (field_session): the driver does not nudge the
    agent three times to go on (its tools all fail now); it ends the session, and the run's error is that cause, not the agent's silence.
    Regression caught: a run that reports `stopped 3 times in a row without a step`, hiding why."""
    run_dir, record = play(tmp_path, monkeypatch, {"steps": 8, "memory_fails_at": 4}, OFF)
    assert received(run_dir) == [PROMPT]
    assert record["status"] == "incomplete" and record["error"] == "memory_failed: memory_refused: loci refused the loop's record: x"
    assert record["steps_done"] == 3


def test_a_failed_result_ends_the_session_and_is_recorded_as_its_error(tmp_path, monkeypatch):
    """A result that is an error (here the budget ceiling) is the session's end: nothing more is sent, the error is the
    result's, and the run is incomplete."""
    run_dir, record = play(tmp_path, monkeypatch, {"steps": 5, "error_on_prompt": True}, AUTO)
    assert received(run_dir) == [PROMPT]
    assert record["status"] == "incomplete" and "error_max_budget_usd" in record["error"]


def test_the_wall_limit_kills_the_session_and_everything_it_started(tmp_path, monkeypatch):
    """A session that never answers is killed at the wall limit, with the process it spawned: the record says why, and no
    child outlives the run."""
    started = time.monotonic()
    run_dir, record = play(tmp_path, monkeypatch, {"steps": 5, "hang": True}, AUTO, run_seconds=8)
    assert time.monotonic() - started < 60
    assert record["status"] == "incomplete" and record["error"] == field_driver.WALL_ERROR
    child = int((run_dir / "child.pid").read_text(encoding="utf-8"))
    for _ in range(50):
        if not alive(child):
            break
        time.sleep(0.1)
    assert not alive(child)


def test_a_session_that_cannot_be_spawned_is_not_launched(tmp_path):
    """A missing claude binary spent nothing: the driver says so (the run may be tried again) instead of recording a session."""
    run_dir = tmp_path / "run"
    run_dir.mkdir()
    adapter, built, prompt, settings = build(run_dir, env=dict(os.environ))
    session = (adapter, type(built)([str(tmp_path / "no-such-claude")], built.cwd, built.env), prompt, settings)
    with pytest.raises(field_driver.NotLaunched):
        field_driver.run_session(run_dir, session, run_seconds=30, loss=AUTO)
