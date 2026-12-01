"""Build isolated CLI invocations and parse transcripts without starting a paid process.

Runtime flags belong here; both replay runners share the subprocess owner in ``live``.
``missing_features=['dollars']`` means unknown cost, never a claim of free usage.
"""
from __future__ import annotations

import json
import math
import shutil
import sys
from dataclasses import dataclass, field
from pathlib import Path

from .codex_config import codex_options
from .errors import BenchError

ALLOWED_TOOLS = ("Read", "Glob", "Grep", "Bash(python:*)", "Bash(python3:*)", "Bash(ls:*)", "Bash(cat:*)")


@dataclass(frozen=True)
class McpServer:
    """One explicitly provided stdio MCP server."""
    name: str
    command: str
    args: tuple[str, ...]
    env: dict[str, str] = field(default_factory=dict)


@dataclass(frozen=True)
class Invocation:
    """Command, environment and files to materialize. The prompt arrives on stdin."""
    argv: list[str]
    cwd: Path
    env: dict[str, str]
    files: dict[Path, str] = field(default_factory=dict)
    missing_features: list[str] = field(default_factory=list)
    final_output: Path | None = None


@dataclass
class HarnessResult:
    answer: dict | None
    tool_calls: dict[str, int]
    tokens: dict[str, int]
    dollars: float
    seconds: float
    transcript: str
    error: str | None = None
    missing_features: list[str] = field(default_factory=list)
    session_id: str | None = None
    num_turns: int | None = None


def _isolated_env(base: dict[str, str], scripts: Path | None = None) -> dict[str, str]:
    """Remove inherited agent/session behavior while retaining explicit authentication."""
    auth = {"CLAUDE_CODE_OAUTH_TOKEN", "ANTHROPIC_API_KEY", "OPENAI_API_KEY"}
    env = {k: v for k, v in base.items() if k in auth or not k.startswith(
        ("CLAUDE", "ANTHROPIC_BASE_URL", "VIRTUAL_ENV", "UV_", "LOCI_", "PYTHONPATH", "CODEX_"))}
    env["PYTHONIOENCODING"] = "utf-8"
    if scripts is not None:
        env["PATH"] = str(scripts) + (";" if sys.platform == "win32" else ":") + env.get("PATH", "")
    return env


def _memory_excludes(work: Path) -> list[str]:
    """claudeMdExcludes for a session whose one CLAUDE.md is an added directory's: every memory file Claude Code could
    read in the folders above WORK (the cwd's own ancestors) and in the user's ~/.claude, named absolutely so the added
    directory's file (a sibling, possibly itself under some .claude folder) never matches."""
    excludes = []
    for folder in [work, *work.parents]:
        base = folder.as_posix().rstrip("/")
        excludes += [f"{base}/CLAUDE.md", f"{base}/CLAUDE.local.md", f"{base}/AGENTS.md",
                     f"{base}/.claude/CLAUDE.md", f"{base}/.claude/rules/**"]
    home = (Path.home() / ".claude").as_posix()
    return excludes + [f"{home}/CLAUDE.md", f"{home}/rules/**"]


def check_effort(model: str, effort: str) -> None:
    """The one rule for which models take a reasoning effort: Claude Haiku 4.5 does not (only "default")."""
    if model.startswith("claude-haiku-4-5") and effort != "default":
        raise BenchError("unsupported_effort", "Haiku 4.5 does not support reasoning effort",
                        where="run.effort", allowed=["default"])


def _validate(remaining_dollars, max_turns, session_id, resume, ephemeral):
    if remaining_dollars is not None and (not _number(remaining_dollars) or remaining_dollars <= 0):
        raise BenchError("invalid_config", "remaining dollars must be positive and finite", where="budget.dollars")
    if max_turns is not None and (type(max_turns) is not int or max_turns <= 0):
        raise BenchError("invalid_config", "model turns must be a positive integer", where="budget.model_turns")
    if resume and (not isinstance(session_id, str) or not session_id.strip() or ephemeral):
        raise BenchError("invalid_config", "resume requires a session id and persistent execution",
                        where="harness.session_id", allowed=["session_id with ephemeral=False"])


class Harness:
    name: str

    def build(self, prompt: str, schema: dict, work: Path, servers: list[McpServer], model: str, effort: str,
              env: dict[str, str], *, allowed_tools: tuple[str, ...] = ALLOWED_TOOLS,
              remaining_dollars: float | None = None, max_turns: int | None = None,
              session_id: str | None = None, resume: bool = False, ephemeral: bool = True) -> Invocation:
        raise NotImplementedError

    def parse(self, transcript: str, *, final_output: str | None = None) -> HarnessResult:
        raise NotImplementedError


class ClaudeCode(Harness):
    """Claude Code: restricted built-ins, isolated settings, explicit MCP and native caps.

    A field mission (FIELD-MISSIONS.md) adds, all off by default: `system_prompt` (replaces the coding prompt, passed as
    --system-prompt-file), `settings` (merged over the isolated settings: its hooks and `disableAllHooks: false`),
    `extra_env` (applied after the isolation, for the compaction knobs), `slash_commands` (compaction needs them),
    `always_load` (the names of the MCP servers whose tools are in context from the start, as `alwaysLoad` in mcp.json: the
    field's robot I/O server, never loci, which keeps the configuration a user's `claude mcp add` gives it and loads its own
    tools through the `_meta` each carries) and `claude_md` ((directory, text): the text is written as
    directory/CLAUDE.md, where its "Compact Instructions" section reaches the summary). `schema` None passes no
    `--json-schema`, and `ClaudeCode(structured=False)` then does not call a missing structured answer an error: a
    field session ends by stopping. `--setting-sources ""` stops Claude Code reading any CLAUDE.md, so that one is
    loaded as an added directory's (--add-dir with CLAUDE_CODE_ADDITIONAL_DIRECTORIES_CLAUDE_MD=1), and the CLAUDE.md,
    AGENTS.md and .claude memory of every folder above `work` and of the user are excluded by name besides: only that
    file loads. `directory` must not be `work` or a parent of it. Claude Code names a loaded CLAUDE.md's path to the model, so a
    caller whose runs must not be told apart (the field driver) puts `work` and `directory` in a neutral folder.
    """
    name = "claude-code"

    def __init__(self, structured: bool = True):
        self.structured = structured

    def build(self, prompt: str, schema: dict | None, work: Path, servers: list[McpServer], model: str, effort: str,
              env: dict[str, str], *, allowed_tools: tuple[str, ...] = ALLOWED_TOOLS,
              remaining_dollars: float | None = None, max_turns: int | None = None,
              session_id: str | None = None, resume: bool = False, ephemeral: bool = True,
              system_prompt: str | None = None, settings: dict | None = None, extra_env: dict[str, str] | None = None,
              slash_commands: bool = False, always_load: tuple[str, ...] = (),
              claude_md: tuple[Path, str] | None = None) -> Invocation:
        _validate(remaining_dollars, max_turns, session_id, resume, ephemeral)
        check_effort(model, effort)
        mcp = work / "mcp.json"
        config = {"mcpServers": {s.name: {"type": "stdio", "command": s.command, "args": list(s.args), "env": s.env,
                                          **({"alwaysLoad": True} if s.name in always_load else {})} for s in servers}}
        allowed = list(allowed_tools) + [f"mcp__{s.name}" for s in servers]
        builtins = sorted({name.split("(", 1)[0] for name in allowed_tools})
        merged = {"autoMemoryEnabled": False, "claudeMdExcludes": _memory_excludes(work) if claude_md is not None else ["**"],
                  "disableAllHooks": True, **(settings or {})}
        argv = [shutil.which("claude") or "claude", "-p", "--model", model, "--restricted"]
        if not slash_commands:
            argv.append("--disable-slash-commands")
        argv += ["--settings", json.dumps(merged),
                 "--setting-sources", "", "--permission-mode", "dontAsk", "--strict-mcp-config",
                 "--mcp-config", str(mcp), "--tools", ",".join(builtins), "--output-format", "stream-json",
                 "--verbose"]
        if schema is not None:
            argv += ["--json-schema", json.dumps(schema)]
        files = {mcp: json.dumps(config, indent=2)}
        run_env = _isolated_env(env)
        if system_prompt is not None:
            files[work / "system.txt"] = system_prompt
            argv.extend(["--system-prompt-file", str(work / "system.txt")])
        if claude_md is not None:
            directory, text = claude_md
            if directory == work or directory in work.parents:
                raise BenchError("invalid_config", "the CLAUDE.md directory must not be the cwd or above it",
                                where="claude_md", allowed=["a sibling folder of the cwd"])
            files[directory / "CLAUDE.md"] = text
            argv.extend(["--add-dir", str(directory)])
            run_env["CLAUDE_CODE_ADDITIONAL_DIRECTORIES_CLAUDE_MD"] = "1"
        if allowed:
            argv.extend(["--allowedTools", *allowed])
        if effort != "default":
            argv.extend(["--effort", effort])
        if ephemeral:
            argv.append("--no-session-persistence")
        if session_id:
            argv.extend(["--resume" if resume else "--session-id", session_id])
        if remaining_dollars is not None:
            argv.extend(["--max-budget-usd", str(remaining_dollars)])
        if max_turns is not None:
            argv.extend(["--max-turns", str(max_turns)])
        run_env.update(extra_env or {})
        return Invocation(argv, work, run_env, files)

    def parse(self, transcript: str, *, final_output: str | None = None) -> HarnessResult:
        events = _events(transcript)
        result = next((e for e in reversed(events) if e.get("type") == "result"), {})
        tools, seen = {}, set()
        session = None
        for event in events:
            session = event.get("session_id") or session
            message = _dict(event.get("message"))
            if event.get("type") == "assistant" and isinstance(message.get("content"), list):
                for block in message["content"]:
                    if isinstance(block, dict) and block.get("type") == "tool_use":
                        _count(tools, seen, block.get("name"), block.get("id"))
        tokens = _usage(result.get("usage"), ("input_tokens", "cache_creation_input_tokens",
                                              "cache_read_input_tokens", "output_tokens"))
        error = None
        if not result:
            error = "no result event in transcript"
        elif result.get("is_error") or result.get("subtype") != "success":
            error = f"{result.get('subtype')}: {str(result.get('result', result.get('errors', '')))[:300]}"
        answer = _answer(result.get("structured_output"))
        if answer is None and error is None:
            answer = _answer(result.get("result"))
        missing = []
        if answer is None and self.structured:
            missing.append("structured_output")
            error = error or "no structured final answer in transcript"
        cost = result.get("total_cost_usd")
        if not _number(cost):
            cost = 0.0
            missing.append("dollars")
        seconds, turns = result.get("duration_ms"), result.get("num_turns")
        return HarnessResult(answer, tools, tokens, float(cost), seconds / 1000 if _number(seconds) else 0.0,
                             transcript, error, missing, session, turns if type(turns) is int and turns >= 0 else None)


class Codex(Harness):
    """Keep native auth, ignore user config, and supply explicit CLI overrides.

    Empty allowed_tools disables shell, image, web, apps and agent capabilities. Native apply_patch remains
    advertised but read-only plus approval_policy=never rejects it. Nonempty lists use Codex's workspace sandbox;
    Claude's per-command permission syntax has no equivalent and that limitation is recorded.
    """
    name = "codex"
    EFFORT_KEY = "model_reasoning_effort"

    def build(self, prompt: str, schema: dict, work: Path, servers: list[McpServer], model: str, effort: str,
              env: dict[str, str], *, allowed_tools: tuple[str, ...] = ALLOWED_TOOLS,
              remaining_dollars: float | None = None, max_turns: int | None = None,
              session_id: str | None = None, resume: bool = False, ephemeral: bool = True) -> Invocation:
        _validate(remaining_dollars, max_turns, session_id, resume, ephemeral)
        if remaining_dollars is not None:
            raise BenchError("unsupported_budget", "Codex CLI cannot enforce a dollar ceiling",
                            where="budget.dollars", allowed=["usage budget with remaining_dollars=None"])
        if session_id and not resume:
            raise BenchError("invalid_config", "Codex assigns its own new session id", where="harness.session_id")
        schema_path, output_path = work / "schema.json", work / "last-message.txt"
        run_env = _isolated_env(env)
        if env.get("CODEX_HOME"):
            run_env["CODEX_HOME"] = env["CODEX_HOME"]
        argv = [shutil.which("codex") or "codex", "exec"]
        if resume:
            argv.append("resume")
        argv.extend(["--ignore-user-config", "--ignore-rules", "--strict-config", "--skip-git-repo-check",
                     "-m", model, "--json", "--output-schema", str(schema_path), "--output-last-message", str(output_path)])
        if ephemeral:
            argv.append("--ephemeral")
        options = codex_options(work, servers, effort, env, bool(allowed_tools))
        for key, value in options.items():
            argv.extend(["-c", f"{key}={_toml(value)}"])
        if resume:
            argv.append(session_id)
        argv.append("-")
        missing = ["fine_grained_tool_allowlist" if allowed_tools else "builtin_patch_tool_absence"]
        if max_turns is not None:
            missing.append("model_turn_limit")
        return Invocation(argv, work, run_env, {schema_path: json.dumps(schema)}, missing, output_path)

    def parse(self, transcript: str, *, final_output: str | None = None) -> HarnessResult:
        tools, seen = {}, set()
        tokens = {"input_tokens": 0, "output_tokens": 0}
        answer = error = session = None
        completed = False
        for event in _events(transcript):
            msg = _dict(event.get("msg", event))
            kind = msg.get("type")
            if kind == "thread.started":
                session = msg.get("thread_id") or session
            elif kind == "session_meta":
                session = msg.get("id") or session
            elif kind in ("item.started", "item.completed"):
                item = _dict(msg.get("item"))
                item_type = item.get("type")
                if item_type == "agent_message" and kind == "item.completed":
                    answer = _answer(item.get("text"))
                elif item_type in ("mcp_tool_call", "command_execution", "web_search", "file_change"):
                    _count(tools, seen, _tool_name(item), item.get("id"))
                # item.error includes nonfatal CLI startup warnings; turn.failed is authoritative.
            elif kind in ("turn.completed", "token_count"):
                usage = msg.get("usage") if kind == "turn.completed" else _dict(msg.get("info"))
                usage = _dict(usage)
                usage = _dict(usage.get("total_token_usage", usage))
                tokens.update({key: value for key, value in _usage(usage, ()).items() if key in tokens})
                completed = completed or kind == "turn.completed"
            elif kind in ("exec_command_begin", "mcp_tool_call_begin"):
                call = _dict(msg.get("invocation", msg))
                _count(tools, seen, _tool_name(call), msg.get("call_id"))
            elif kind == "task_complete":
                answer = _answer(msg.get("last_agent_message"))
                completed = True
            elif kind in ("turn.failed", "error"):
                detail = msg.get("error", msg.get("message", "codex turn failed"))
                error = str(detail.get("message", detail) if isinstance(detail, dict) else detail)
        if completed and error is None and answer is None:
            answer = _answer(final_output)
        missing = ["dollars"]  # exec reports tokens, not actual billed/subscription dollars.
        if answer is None:
            missing.append("structured_output")
        if not completed:
            error = error or "no completed turn in transcript"
        elif answer is None:
            error = error or "no structured final answer in transcript"
        return HarnessResult(answer, tools, tokens, 0.0, 0.0, transcript, error, missing, session)


def _dict(value) -> dict:
    return value if isinstance(value, dict) else {}


def _number(value) -> bool:
    return type(value) in (int, float) and math.isfinite(value) and value >= 0


def _answer(value) -> dict | None:
    if isinstance(value, str):
        try:
            value = json.loads(value)
        except (ValueError, TypeError):
            return None
    return value if isinstance(value, dict) else None


def _usage(value, defaults) -> dict[str, int]:
    return {**dict.fromkeys(defaults, 0), **{key: count for key, count in _dict(value).items()
                                         if key.endswith("tokens") and type(count) is int and count >= 0}}


def _tool_name(item) -> str:
    tool = item.get("tool")
    if isinstance(tool, str):
        return f"mcp__{item['server']}__{tool}" if item.get("server") else tool
    command = item.get("command")
    return command if isinstance(command, str) else item.get("type", "tool")


def _count(tools, seen, name, identity):
    if not isinstance(name, str):
        return
    if identity is not None:
        key = (name, str(identity))
        if key in seen:
            return
        seen.add(key)
    tools[name] = tools.get(name, 0) + 1


def _toml(value) -> str:
    if isinstance(value, dict):
        return "{" + ", ".join(f"{json.dumps(k)} = {_toml(v)}" for k, v in value.items()) + "}"
    if isinstance(value, list):
        return "[" + ", ".join(_toml(v) for v in value) + "]"
    return json.dumps(value, ensure_ascii=False)


def _events(transcript: str) -> list[dict]:
    events = []
    for line in transcript.splitlines():
        try:
            item = json.loads(line)
        except ValueError:
            continue
        if isinstance(item, dict):
            events.append(item)
    return events


HARNESSES: dict[str, type[Harness]] = {"claude-code": ClaudeCode, "codex": Codex}


def harness(name: str, where: str = "run.harness") -> Harness:
    if name not in HARNESSES:
        raise BenchError("invalid_config", f"{name!r} is not a harness", where=where, allowed=sorted(HARNESSES))
    return HARNESSES[name]()
