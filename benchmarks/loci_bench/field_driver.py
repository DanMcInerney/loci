"""T3 field missions' paid session driver (FIELD-MISSIONS.md §6; benchmarks/missions/field-bench-plan.md §4; BUILD-PLAN §5).

`invocation` builds the Claude Code command (robot system prompt, no built-in tools, the `field` MCP server and, for an arm with
loci, `loci serve --recorded` as a second one (the agent's: the loop's own `loci serve` is the field server's child, field_entry; a pose-free
source keeps stage 1's `loci serve --files`, field_arms.loci_role), or for the tape arm `loci_bench.tape`, no hooks, the loss mode's compaction knobs); `run_session` owns the process. The session
runs `claude -p --input-format stream-json --output-format stream-json`: the arm's first prompt goes in as a stdin user
message, stdout is copied to transcript.jsonl as it arrives, and on every `result` event the driver reads the last steps.jsonl
row:

    pause   a forced loss: send `/compact`, wait for its `compact_boundary` and the following `result`, send CONTINUE_TEXT
    end     the mission is over: close stdin and wait for the process
    other   the agent stopped early: send CONTINUE_TEXT, at most MAX_NUDGES times with no new steps.jsonl row, then give up
    memory_failed   the loop's record of a look was refused (field_session): the run is over, and that is its error
    mcp_failed      the session's init event says a server it was given did not connect, or lists none of its tools: a run whose loci never
                    connected would play as `none` and be scored as loci. The session is killed at once and that is its error.

A message is only sent after a `result` (messages sent together merge into one turn). The wall limit kills the process tree. A
session is never retried; `run_session` returns what to record in run.json.

There are no hooks. The driver is the one writer of compactions.jsonl: every `system`/`compact_boundary` event it reads in the
stream appends {"time", "trigger", "pre_tokens"}, which the field session reads to schedule the after-loss ask. An agent that
stops before the mission ends is nudged (CONTINUE_TEXT), which is all the Stop hook did.

The agent must not learn which arm, template or seed it is in, and Claude Code echoes paths to the model (the session's
transcript path in a compaction summary, which is built from the cwd). So the session's cwd and every file it reads or may echo
(mcp.json, the system prompt) live in `neutral_dir(run_dir)`, outside the results tree under a hash for a name, beside the two
folders the session shares with its memory: `place/` (where `loci serve` keeps the place, or the tape arm its notes) and `frames/`
(where the field server saves each frame, indexed beside it by frame_log, and where the loop's `loci serve --files` and tape's `--frames` point).
field_run moves them into the run folder when the session is over.
"""
from __future__ import annotations

import contextlib
import dataclasses
import hashlib
import json
import math
import os
import queue
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
import time
from datetime import UTC, datetime
from pathlib import Path

from . import field_arms, frame_log
from .errors import BenchError
from .field_arms import FIRST_PROMPT, SYSTEM
from .field_types import COMPACTIONS, CONTINUE_TEXT, END, MEMORY_FAILED, PAUSE, STEPS, TRANSCRIPT, Scenario, append, rows
from .harness import ClaudeCode, McpServer, check_effort

WINDOW, WINDOW_RESERVE = 100_000, 20_000                  # auto-compaction: threshold = (window - reserve) x pct / 100
MAX_NUDGES = 3                                            # early stops answered with CONTINUE_TEXT before a new steps.jsonl row
COMPACT = "/compact"                                      # what the driver sends at a forced pause
EXIT_GRACE_S = 60.0                                       # a session whose input is closed gets this long to exit
MCP_STARTUP_MS = "30000"                                  # a cold start of the field server (imports, MuJoCo) may pass the 5 s default
WALL_ERROR = "harness exceeded its remaining wall time"
MCP_FAILED = "mcp_failed"                                 # the start of the error of a session one of whose MCP servers did not connect


class NotLaunched(Exception):
    """The session never started (the process could not be spawned): nothing was spent, the run may be tried again."""


def posix(path) -> str:
    return Path(path).as_posix()        # forward slashes: no backslash escaping in JSON, argv or the server's path


def compaction_env(tokens: int) -> dict[str, str]:
    """The Claude Code environment knobs for a compaction at about TOKENS of context (0: never), plus no auto memory."""
    env = {"CLAUDE_CODE_DISABLE_AUTO_MEMORY": "1"}
    if type(tokens) is not int or tokens < 0:
        raise BenchError("invalid_config", "compact tokens must be a non-negative integer", where="compact_tokens")
    if tokens == 0:
        return {**env, "DISABLE_AUTO_COMPACT": "1"}
    pct = math.ceil(tokens / ((WINDOW - WINDOW_RESERVE) / 100))
    if not 1 <= pct <= 100 or (WINDOW - WINDOW_RESERVE) * pct / 100 > WINDOW - 33_000:
        raise BenchError("invalid_config", "compact tokens must be between 800 and 67,000", where="compact_tokens",
                        allowed=["0 (no compaction)", "800..67000"])
    return {**env, "CLAUDE_CODE_AUTO_COMPACT_WINDOW": str(WINDOW), "CLAUDE_AUTOCOMPACT_PCT_OVERRIDE": str(pct)}


def loss_env(loss: dict) -> dict[str, str]:
    """A forced loss and no loss both turn auto-compaction off (the driver's /compact is the only compaction); `auto` keeps
    the planned threshold."""
    return compaction_env(loss["compact_tokens"] if loss["mode"] == "auto" else 0)


def _fill(text: str, scenario: Scenario) -> str:
    """The arm's {body} {mission} {steps}, replaced literally: the texts may carry other braces."""
    return (text.replace("{body}", scenario.body).replace("{mission}", scenario.mission)
            .replace("{steps}", str(scenario.steps)))


def neutral_dir(run_dir: Path) -> Path:
    """The folder a run's session lives in: <temp>/robot-sessions/<first 12 hex of sha256 of the run folder's absolute path>. Its
    name carries no arm, template, seed, results folder or checkout, and not "loci". Inside: `agent/` (the session's cwd:
    mcp.json, system.txt), `frames/` (the field server's frame files, loci's `--files`, tape's `--frames`; their index sits beside it) and
    `place/` (loci's place, made by `loci serve`, or tape's notes)."""
    where = posix(Path(run_dir).resolve()).removeprefix("//?/")      # Windows: resolve() sometimes keeps the extended-length prefix while a sibling folder is made
    key = hashlib.sha256(where.encode("utf-8")).hexdigest()[:12]
    return Path(tempfile.gettempdir()).resolve() / "robot-sessions" / key


def collect(run_dir: Path) -> str | None:
    """Move the neutral place and frames folders, and the frames' index, into the run folder, whatever the session did (an arm with no
    memory has no place; a folder that is not there is skipped). The error of a move that failed, else None: the run's record says so."""
    neutral = neutral_dir(run_dir)
    for source in (neutral / "place", neutral / "frames", frame_log.index_path(neutral / "frames")):
        target = run_dir / source.name
        if source.exists() and not target.exists():
            try:
                shutil.move(str(source), str(target))
            except OSError as failure:
                return f"could not move {source.name} into the run folder: {failure}"
    return None


def server_argv(run_dir: Path) -> list[str]:
    """The field server: the simulator and its two tools over stdio."""
    return [sys.executable, "-m", "loci_bench.field_entry", "serve", posix(run_dir)]


def loci_argv(run_dir: Path, model: str, role: str) -> list[str]:
    """The agent's loci as a second MCP server (BUILD-PLAN §1.5; AFTER-THE-KILL-RULE.md §10), in the ROLE `field_arms.loci_role` says. `recorded`:
    `loci serve PLACE --recorded`, which annotates the looks the loop records (the field server starts that server itself,
    loop_record.serve_argv, on the same place and frames folders) and has no files folder: the place holds every frame. `writes` (a
    pose-free source, stage 1): `loci serve PLACE --files FRAMES`, the default role, whose agent writes every look itself. The place is the
    neutral one, so no path it prints names the run. With `loop_record.serve_argv` this is the only way a run starts loci."""
    neutral = neutral_dir(run_dir)
    if role == field_arms.RECORDED:
        return [sys.executable, "-m", "loci.cli", "serve", posix(neutral / "place"), "--recorded", "--model", model]
    if role == field_arms.WRITES:
        return [sys.executable, "-m", "loci.cli", "serve", posix(neutral / "place"), "--files", posix(neutral / "frames"), "--model", model]
    raise BenchError("invalid_config", f"no loci role {role!r}", where="role", allowed=[field_arms.RECORDED, field_arms.WRITES])


def tape_argv(run_dir: Path) -> list[str]:
    """The tape arm's memory as a second MCP server (LEDGER-AND-MENTAL-MAP §7): its notes in the neutral `place`, its frames the neutral
    `frames` the field server fills, so no path it prints names the run. The only way a run starts tape."""
    neutral = neutral_dir(run_dir)
    return [sys.executable, "-m", "loci_bench.tape", "serve", posix(neutral / "place"), "--frames", posix(neutral / "frames")]


def invocation(run_dir: Path, scenario: Scenario, arm: dict, *, model: str, effort: str, loss: dict, run_usd: float,
               env: dict[str, str]):
    """(adapter, Invocation, prompt, settings) for one paid session: the robot system prompt, no built-in tools, the `field` MCP
    server (and `loci` for an arm with loci), no hooks, stream-json input, the loss mode's compaction knobs, no structured answer
    (the session ends by reaching `end`). Every path is absolute: the session starts in neutral_dir(RUN_DIR)/agent."""
    run_dir = run_dir.resolve()
    adapter = ClaudeCode(structured=False)
    check_effort(model, effort)
    role = field_arms.loci_role(arm, scenario)
    argvs = [("field", server_argv(run_dir)), *([("loci", loci_argv(run_dir, model, role))] if role else []),
             *([("tape", tape_argv(run_dir))] if arm.get("tape") else [])]
    servers = [McpServer(name, argv[0], tuple(argv[1:])) for name, argv in argvs]
    settings = {"disableAllHooks": True}
    prompt = _fill(FIRST_PROMPT, scenario)
    extra_env = {**loss_env(loss), "MCP_TIMEOUT": MCP_STARTUP_MS, "MCP_CONNECT_TIMEOUT_MS": MCP_STARTUP_MS}
    built = adapter.build(prompt, None, neutral_dir(run_dir) / "agent", servers, model, effort, env, allowed_tools=(),
                          remaining_dollars=run_usd, max_turns=5 * scenario.steps, system_prompt=_fill(SYSTEM, scenario),
                          settings=settings, extra_env=extra_env, slash_commands=True, always_load=("field",))
    env = {k: v for k, v in built.env.items() if k != "DISABLE_AUTO_COMPACT" or k in extra_env}     # a host's own is not inherited
    built = dataclasses.replace(built, argv=[*built.argv, "--input-format", "stream-json"], env=env)
    return adapter, built, prompt, settings


def compactions(transcript: str) -> list[dict]:
    """The `compact_metadata` of every compact_boundary event in a stream-json transcript."""
    found = []
    for line in transcript.splitlines():
        try:
            event = json.loads(line)
        except ValueError:
            continue
        if isinstance(event, dict) and event.get("type") == "system" and event.get("subtype") == "compact_boundary":
            meta = event.get("compact_metadata")
            found.append(meta if isinstance(meta, dict) else {})
    return found


def _kill(process: subprocess.Popen) -> None:
    """End the session and everything it started (the MCP servers)."""
    if os.name == "nt":
        subprocess.run(["taskkill", "/PID", str(process.pid), "/T", "/F"], capture_output=True, check=False)
    else:
        with contextlib.suppress(OSError):
            os.killpg(process.pid, signal.SIGKILL)
    with contextlib.suppress(OSError, subprocess.SubprocessError):
        process.kill()


def _read(stream, path: Path, events: queue.Queue, journal: Path) -> None:
    """Copy stdout to the transcript line by line as it arrives; queue every JSON object; None at the end of the stream. Each
    compact_boundary event also appends its row to the compactions journal (this driver is its one writer)."""
    try:
        with path.open("wb") as tape:
            for raw in stream:
                tape.write(raw)
                tape.flush()
                try:
                    event = json.loads(raw)
                except ValueError:
                    continue
                if isinstance(event, dict):
                    if event.get("type") == "system" and event.get("subtype") == "compact_boundary":
                        meta = event.get("compact_metadata") if isinstance(event.get("compact_metadata"), dict) else {}
                        append(journal, {"time": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"), "trigger": meta.get("trigger"),
                                         "pre_tokens": meta.get("pre_tokens")})
                    events.put(event)
    finally:
        events.put(None)


def _send(process: subprocess.Popen, text: str) -> bool:
    """One stream-json user message; False when the session no longer reads its input."""
    message = {"type": "user", "message": {"role": "user", "content": text}}
    try:
        process.stdin.write((json.dumps(message, ensure_ascii=False) + "\n").encode("utf-8"))
        process.stdin.flush()
    except OSError:
        return False
    return True


def unconnected(init: dict, servers: list[str]) -> str | None:
    """The error for the first of SERVERS that the session's `init` event shows did not connect (its status in `mcp_servers` is not `connected`),
    or connected and listed no tool of its (`mcp__<server>__...` in `tools`); None when every one is there."""
    status = {s.get("name"): s.get("status") for s in init.get("mcp_servers") or [] if isinstance(s, dict)}
    for name in servers:
        listed = [tool for tool in init.get("tools") or [] if str(tool).startswith(f"mcp__{name}__")]
        if status.get(name) != "connected":
            return f"{MCP_FAILED}: the {name} server did not connect (status {status.get(name, 'not reported')}): the run would play without it"
        if not listed:
            return f"{MCP_FAILED}: the {name} server connected but lists no tool: the run would play without it"
    return None


def servers_of(built) -> list[str]:
    """The names of the MCP servers a built session is given, from its mcp.json."""
    config = next(text for path, text in built.files.items() if path.name == "mcp.json")
    return list(json.loads(config)["mcpServers"])


def _drive(process: subprocess.Popen, events: queue.Queue, run_dir: Path, prompt: str, deadline: float,
           servers: list[str] = ()) -> tuple[str | None, int]:
    """Send the messages the journal calls for until the mission ends, the agent stops answering, the session fails (a SERVER that did not connect
    included, at the init event, before the agent does anything) or the wall time runs out. Returns (error or None, /compact messages sent)."""
    pauses = nudges = 0
    known = -1                                  # steps.jsonl rows at the last result
    compacting = False
    if not _send(process, prompt):
        return None, pauses
    while True:
        try:
            event = events.get(timeout=max(deadline - time.monotonic(), 0.0))
        except queue.Empty:
            return WALL_ERROR, pauses
        if event is None:                       # the process ended
            return None, pauses
        if event.get("type") == "system" and event.get("subtype") == "init" and (problem := unconnected(event, list(servers))):
            return problem, pauses
        if event.get("type") != "result":
            continue
        if event.get("is_error") or event.get("subtype") != "success":
            return None, pauses                 # the result event is the error: parse() reports it
        if compacting:                          # the /compact turn is over: the agent resumes from its summary
            compacting = False
            if not _send(process, CONTINUE_TEXT):
                return None, pauses
            continue
        steps = rows(run_dir / STEPS)
        status = steps[-1].get("status") if steps else None
        if status in (END, MEMORY_FAILED):
            return None, pauses
        fresh = len(steps) != known             # the agent stepped since the last result
        if fresh:
            known, nudges = len(steps), 0
        if status == PAUSE and fresh:         # a pause the agent did not lift is nudged, not compacted twice
            pauses, compacting = pauses + 1, True
            sent = _send(process, COMPACT)
        elif nudges >= MAX_NUDGES:
            return f"the agent stopped {MAX_NUDGES} times in a row without a step", pauses
        else:
            nudges += 1
            sent = _send(process, CONTINUE_TEXT)
        if not sent:
            return None, pauses


def run_session(run_dir: Path, session: tuple, *, run_seconds: float, loss: dict) -> dict:
    """One claude-code session (SESSION is `invocation`'s result) journaling into RUN_DIR; returns what to record in run.json.
    Complete means the journal reached `end`; a session is never retried once started."""
    adapter, built, prompt, settings = session
    (run_dir / "prompt.txt").write_text(prompt + "\n", encoding="utf-8")
    (run_dir / "settings.json").write_text(json.dumps(settings, indent=1) + "\n", encoding="utf-8")
    transcript_path = run_dir / TRANSCRIPT
    try:
        built.cwd.mkdir(parents=True, exist_ok=True)
        for path, text in built.files.items():
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")
        with (run_dir / "stderr.txt").open("w", encoding="utf-8") as stderr:
            process = subprocess.Popen(built.argv, cwd=built.cwd, env=built.env, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                       stderr=stderr, start_new_session=os.name != "nt")
    except OSError as failure:
        raise NotLaunched(f"{type(failure).__name__}: {failure}") from failure
    started = time.monotonic()
    events: queue.Queue = queue.Queue()
    reader = threading.Thread(target=_read, args=(process.stdout, transcript_path, events, run_dir / COMPACTIONS), daemon=True)
    reader.start()
    try:
        error, pauses = _drive(process, events, run_dir, prompt, started + run_seconds, servers_of(built))
    finally:
        with contextlib.suppress(OSError):
            process.stdin.close()
    if error == WALL_ERROR or (error or "").startswith(MCP_FAILED):
        _kill(process)
    try:
        process.wait(timeout=EXIT_GRACE_S)
    except subprocess.TimeoutExpired:
        _kill(process)
        error = error or "claude did not exit after its input was closed"
    process.wait()
    reader.join(timeout=10)
    transcript = transcript_path.read_text(encoding="utf-8", errors="replace") if transcript_path.is_file() else ""
    result = adapter.parse(transcript)
    result.seconds = time.monotonic() - started
    steps = rows(run_dir / STEPS)
    lost = next((row for row in reversed(steps) if row.get("status") == MEMORY_FAILED), None)     # the cause, of which the rest is the effect
    error = (f"memory_failed: {lost['error']}: {lost['message']}" if lost else None) or error or result.error or (
        f"harness exit code {process.returncode}" if process.returncode else None)
    boundaries = compactions(transcript)
    done = max((row.get("step", 0) for row in steps if isinstance(row.get("step"), int) and row is not lost), default=0)      # a look never delivered is no step done
    complete = error is None and any(row.get("status") == END for row in steps)
    known = "dollars" not in result.missing_features
    schedule = list(loss["after"]) if loss["mode"] == "forced" else []
    record = {"status": "complete" if complete else "incomplete", "error": error, "steps_done": done,
              "session_id": result.session_id, "turns": result.num_turns, "seconds": result.seconds,
              "usage": {"tokens": result.tokens, "dollars": result.dollars if known else None},
              "tool_calls": result.tool_calls, "compactions": len(boundaries),
              "compaction_triggers": [b.get("trigger") for b in boundaries],
              "loss_schedule": schedule, "pauses": pauses, "compaction_rows": len(rows(run_dir / COMPACTIONS))}
    if loss["mode"] == "forced" and len(boundaries) != len(schedule):
        record["loss_mismatch"] = {"schedule": schedule, "compact_boundary": len(boundaries)}
    return record
