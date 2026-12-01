"""E2E-SPEC section 3: the Harness interface builds a command line, working folder and config without starting a
process, and parses a canned transcript into tool calls, tokens, dollars and seconds. Never launches claude or codex
(HANDOFF.md)."""
from __future__ import annotations

import json
import tomllib

import pytest

from loci_bench.errors import BenchError
from loci_bench.harness import ClaudeCode, Codex, McpServer, harness

SCHEMA = {"type": "object", "properties": {"known": {"type": "boolean"}}}
SERVERS = [McpServer("loci", "python", ("-m", "loci.cli", "serve", "place"), {"PYTHONIOENCODING": "utf-8"})]


def test_claude_code_build_carries_model_effort_and_mcp_servers_and_writes_no_process(tmp_path):
    invocation = ClaudeCode().build("map the room", SCHEMA, tmp_path, SERVERS, "claude-sonnet-5", "xhigh", {"PATH": "/bin"})
    assert "--model" in invocation.argv and "claude-sonnet-5" in invocation.argv
    assert "--effort" in invocation.argv and "xhigh" in invocation.argv
    assert "--strict-mcp-config" in invocation.argv
    mcp_path = next(p for p in invocation.files if p.name == "mcp.json")
    written = json.loads(invocation.files[mcp_path])
    assert written["mcpServers"]["loci"]["command"] == "python"
    assert "mcp__loci" in invocation.argv


def test_always_load_marks_only_the_servers_it_names_and_loci_is_never_one_of_them(tmp_path):
    """`alwaysLoad` is written for the servers named in `always_load` and for no other: a user's `claude mcp add loci ...` writes none,
    so loci's entry carries none (it loads its tools through the `_meta` each carries); with no names nothing is marked."""
    servers = [McpServer("field", "python", ("-m", "field")), *SERVERS]
    config = {}
    for names in ((), ("field",)):
        built = ClaudeCode().build("x", SCHEMA, tmp_path, servers, "m", "low", {"PATH": "/bin"}, always_load=names)
        config[names] = json.loads(next(text for path, text in built.files.items() if path.name == "mcp.json"))["mcpServers"]
    assert not any("alwaysLoad" in entry for entry in config[()].values())
    assert config[("field",)]["field"]["alwaysLoad"] is True and "alwaysLoad" not in config[("field",)]["loci"]


def test_claude_code_build_strips_claude_session_env_vars(tmp_path):
    invocation = ClaudeCode().build("x", SCHEMA, tmp_path, [], "m", "low", {"CLAUDE_SESSION_ID": "abc", "PATH": "/bin"})
    assert "CLAUDE_SESSION_ID" not in invocation.env


def test_claude_code_build_without_a_schema_passes_no_json_schema_flag(tmp_path):
    """`schema` None is a session with no structured-output turn (a field mission ends by stopping); a schema is passed as before."""
    plain = ClaudeCode(structured=False).build("x", None, tmp_path, [], "m", "low", {"PATH": "/bin"})
    assert "--json-schema" not in plain.argv
    with_schema = ClaudeCode().build("x", SCHEMA, tmp_path, [], "m", "low", {"PATH": "/bin"})
    assert json.loads(with_schema.argv[with_schema.argv.index("--json-schema") + 1]) == SCHEMA


def test_claude_code_parse_of_an_unstructured_session_is_not_an_error_for_a_missing_answer():
    """A session built with no schema ends with a plain text result: no structured answer is not a failure there (and
    still is one by default, above), while a real error subtype is."""
    ended = json.dumps({"type": "result", "is_error": False, "subtype": "success", "result": "done", "total_cost_usd": 0.01})
    result = ClaudeCode(structured=False).parse(ended)
    assert result.error is None and result.answer is None and result.dollars == pytest.approx(0.01)
    assert ClaudeCode().parse(ended).error == "no structured final answer in transcript"
    failed = json.dumps({"type": "result", "is_error": True, "subtype": "error_max_turns", "result": "gave up"})
    assert "error_max_turns" in ClaudeCode(structured=False).parse(failed).error


def test_claude_md_is_an_added_folders_file_and_every_memory_file_above_the_cwd_is_excluded(tmp_path):
    """Only the arm's CLAUDE.md may reach the model: it is written to a folder beside the cwd (loaded through --add-dir), and
    the CLAUDE.md, CLAUDE.local.md, AGENTS.md and .claude memory of the cwd and every folder above it are excluded by absolute
    path, none of them matching the added file. A folder that is the cwd or above it is refused."""
    work, added = tmp_path / "out" / "run" / "agent", tmp_path / "out" / "run" / "compact"
    built = ClaudeCode().build("x", SCHEMA, work, [], "m", "low", {"PATH": "/bin"}, claude_md=(added, "# Compact Instructions\nkeep it\n"))
    assert built.files[added / "CLAUDE.md"] == "# Compact Instructions\nkeep it\n"
    assert built.argv[built.argv.index("--add-dir") + 1] == str(added)
    assert built.env["CLAUDE_CODE_ADDITIONAL_DIRECTORIES_CLAUDE_MD"] == "1"
    excludes = json.loads(built.argv[built.argv.index("--settings") + 1])["claudeMdExcludes"]
    for folder in (work, work.parent, tmp_path):
        for name in ("CLAUDE.md", "CLAUDE.local.md", "AGENTS.md"):
            assert f"{folder.as_posix()}/{name}" in excludes
    assert f"{tmp_path.as_posix()}/.claude/rules/**" in excludes
    assert "**" not in excludes and (added / "CLAUDE.md").as_posix() not in excludes
    for bad in (work, work.parent):
        with pytest.raises(BenchError) as raised:
            ClaudeCode().build("x", SCHEMA, work, [], "m", "low", {}, claude_md=(bad, "x"))
        assert raised.value.code == "invalid_config"
    plain = ClaudeCode().build("x", SCHEMA, work, [], "m", "low", {})
    assert json.loads(plain.argv[plain.argv.index("--settings") + 1])["claudeMdExcludes"] == ["**"]


def test_claude_code_parse_reads_the_result_event():
    transcript = "\n".join([
        json.dumps({"type": "assistant", "message": {"content": [{"type": "tool_use", "name": "Read"}]}}),
        json.dumps({"type": "result", "is_error": False, "subtype": "success", "total_cost_usd": 0.12,
                    "duration_ms": 4200, "structured_output": {"known": True},
                    "usage": {"input_tokens": 100, "output_tokens": 20}}),
    ])
    result = ClaudeCode().parse(transcript)
    assert result.answer == {"known": True}
    assert result.dollars == pytest.approx(0.12)
    assert result.seconds == pytest.approx(4.2)
    assert result.tool_calls == {"Read": 1}
    assert result.error is None


def test_claude_code_parse_reports_an_error_subtype():
    transcript = json.dumps({"type": "result", "is_error": True, "subtype": "error_max_turns", "result": "gave up"})
    result = ClaudeCode().parse(transcript)
    assert result.error is not None and "error_max_turns" in result.error


def test_claude_code_parse_with_no_result_event_is_an_error_not_a_crash():
    """A regression guard: on the pre-fix code, an empty or truncated transcript (a crashed or killed run) would
    raise on `next(...)` with no default, instead of reporting the failure in the result."""
    result = ClaudeCode().parse("")
    assert result.answer is None and result.error is not None


def test_codex_build_retains_auth_home_and_overrides_mcp_without_saved_secrets(tmp_path):
    auth_home = str(tmp_path / "operator-home")
    invocation = Codex().build("map the room", SCHEMA, tmp_path, SERVERS, "gpt-6-luna", "xhigh",
                               {"PATH": "/bin", "CODEX_HOME": auth_home, "CODEX_THREAD_ID": "old"}, allowed_tools=())
    assert invocation.env["CODEX_HOME"] == auth_home
    assert "CODEX_THREAD_ID" not in invocation.env
    assert "--ignore-user-config" in invocation.argv and "--ignore-rules" in invocation.argv
    assert "--ephemeral" in invocation.argv and "--strict-config" in invocation.argv
    options = _options(invocation)
    assert options["mcp_servers"]["loci"]["command"] == "python"
    assert options["mcp_servers"]["loci"]["default_tools_approval_mode"] == "approve"
    assert options["sandbox_mode"] == "read-only" and options["approval_policy"] == "never"
    assert options["model_reasoning_effort"] == "xhigh"
    assert invocation.argv[invocation.argv.index("-m") + 1] == "gpt-6-luna"
    assert {p.name for p in invocation.files} == {"schema.json"}
    assert invocation.argv[-1] == "-" and "map the room" not in invocation.argv


def test_codex_build_mcp_overrides_are_cli_config_not_hidden_user_config(tmp_path):
    invocation = Codex().build("x", SCHEMA, tmp_path, SERVERS, "m", "low", {"PATH": "/bin"})
    assert "--ignore-user-config" in invocation.argv
    assert "loci" in _options(invocation)["mcp_servers"]
    assert "fine_grained_tool_allowlist" in invocation.missing_features


def test_codex_parse_reads_task_complete_and_tool_calls():
    transcript = "\n".join([
        json.dumps({"msg": {"type": "exec_command_begin", "command": "python"}}),
        json.dumps({"msg": {"type": "token_count", "info": {"input_tokens": 50, "output_tokens": 10}}}),
        json.dumps({"msg": {"type": "task_complete", "last_agent_message": json.dumps({"known": False})}}),
    ])
    result = Codex().parse(transcript)
    assert result.answer == {"known": False}
    assert result.tokens == {"input_tokens": 50, "output_tokens": 10}
    assert result.tool_calls == {"python": 1}
    assert result.missing_features == ["dollars"]


def test_codex_parse_reports_missing_structured_output_when_the_final_message_is_not_json():
    transcript = json.dumps({"msg": {"type": "task_complete", "last_agent_message": "I mapped the room."}})
    result = Codex().parse(transcript)
    assert result.answer is None
    assert "structured_output" in result.missing_features


def test_harness_lookup_refuses_an_unknown_name():
    with pytest.raises(BenchError) as excinfo:
        harness("gpt-cli")
    assert excinfo.value.code == "invalid_config"
    assert set(excinfo.value.allowed) == {"claude-code", "codex"}


def test_harness_lookup_returns_the_right_type():
    assert isinstance(harness("claude-code"), ClaudeCode)
    assert isinstance(harness("codex"), Codex)


def _options(invocation):
    return {key: tomllib.loads(f"value={value}")["value"]
            for index, arg in enumerate(invocation.argv) if arg == "-c"
            for key, value in [invocation.argv[index + 1].split("=", 1)]}


def test_claude_empty_allowlist_removes_all_builtin_tools_and_owns_native_limits(tmp_path):
    invocation = ClaudeCode().build("prompt", SCHEMA, tmp_path, SERVERS, "claude-sonnet-5", "xhigh", {},
                                    allowed_tools=(), remaining_dollars=1.2, max_turns=9)
    argv = invocation.argv
    assert argv[argv.index("--tools") + 1] == ""
    assert argv[argv.index("--setting-sources") + 1] == ""
    assert argv[argv.index("--max-budget-usd") + 1] == "1.2"
    assert argv[argv.index("--max-turns") + 1] == "9"
    assert "--bare" not in argv and "--no-session-persistence" in argv
    assert "--disable-slash-commands" in argv
    settings = json.loads(argv[argv.index("--settings") + 1])
    assert settings == {"autoMemoryEnabled": False, "claudeMdExcludes": ["**"], "disableAllHooks": True}
    assert "prompt" not in argv


def test_claude_haiku_default_omits_unsupported_effort(tmp_path):
    invocation = ClaudeCode().build("p", SCHEMA, tmp_path, [], "claude-haiku-4-5", "default", {})
    assert "--effort" not in invocation.argv
    with pytest.raises(BenchError, match="does not support reasoning effort"):
        ClaudeCode().build("p", SCHEMA, tmp_path, [], "claude-haiku-4-5", "xhigh", {})


@pytest.mark.parametrize("runner", [ClaudeCode(), Codex()])
def test_native_resume_and_fresh_session_options(tmp_path, runner):
    resumed = runner.build("p", SCHEMA, tmp_path, [], "model", "high", {}, session_id="session-123",
                           resume=True, ephemeral=False)
    assert "session-123" in resumed.argv
    assert "--no-session-persistence" not in resumed.argv and "--ephemeral" not in resumed.argv
    assert ("--resume" if runner.name == "claude-code" else "resume") in resumed.argv
    with pytest.raises(BenchError, match="resume requires"):
        runner.build("p", SCHEMA, tmp_path, [], "model", "high", {}, resume=True)


def test_codex_replay_disables_escape_features_and_local_skills(tmp_path):
    home = tmp_path / "home"
    skill = home / ".codex" / "skills" / "contaminating"
    skill.mkdir(parents=True)
    (skill / "SKILL.md").write_text("user-specific benchmark answers")
    invocation = Codex().build("p", SCHEMA, tmp_path, SERVERS, "gpt-6-sol", "xhigh", {"HOME": str(home)},
                               allowed_tools=(), max_turns=3)
    options = _options(invocation)
    assert options["web_search"] == "disabled"
    for name in ("shell_tool", "unified_exec", "view_image", "apps", "plugins", "multi_agent", "multi_agent_v2",
                 "browser_use", "computer_use", "image_generation", "hooks", "memories", "workspace_dependencies"):
        assert options[f"features.{name}"] is False
    assert {"path": str(skill / "SKILL.md"), "enabled": False} in options["skills.config"]
    assert options["project_doc_max_bytes"] == 0
    assert invocation.missing_features == ["builtin_patch_tool_absence", "model_turn_limit"]
    with pytest.raises(BenchError, match="cannot enforce a dollar ceiling"):
        Codex().build("p", SCHEMA, tmp_path, [], "gpt-6-sol", "xhigh", {}, remaining_dollars=1)


def test_codex_cli_toml_roundtrips_server_names_paths_env_and_unicode(tmp_path):
    servers = [McpServer('loci.test', 'C:\\a b\\python.exe', ('x "quoted"', '日本語'), {'PATH': 'C:\\a;b'})]
    invocation = Codex().build("p", SCHEMA, tmp_path, servers, "m", "high", {}, allowed_tools=())
    server = _options(invocation)["mcp_servers"]["loci.test"]
    assert server["command"] == servers[0].command
    assert server["args"] == list(servers[0].args)
    assert server["env"] == servers[0].env


def test_codex_cumulative_usage_and_tool_lifecycle_are_not_double_counted():
    tool = {"id": "mcp1", "type": "mcp_tool_call", "server": "loci", "tool": "query"}
    transcript = "\n".join(json.dumps(e) for e in [
        {"type": "thread.started", "thread_id": "native-session"},
        {"type": "item.started", "item": tool}, {"type": "item.completed", "item": tool},
        {"type": "token_count", "info": {"total_token_usage": {"input_tokens": 100, "output_tokens": 10},
                                           "last_token_usage": {"input_tokens": 60, "output_tokens": 5}}},
        {"type": "token_count", "info": {"total_token_usage": {"input_tokens": 150, "output_tokens": 15}}},
        {"type": "item.completed", "item": {"type": "agent_message", "text": '{"known":true}'}},
        {"type": "turn.completed", "usage": {"input_tokens": 150, "cached_input_tokens": 50, "output_tokens": 15}},
    ])
    result = Codex().parse(transcript)
    assert result.tokens == {"input_tokens": 150, "output_tokens": 15}
    assert result.tool_calls == {"mcp__loci__query": 1}
    assert result.session_id == "native-session" and result.num_turns is None
    assert result.answer == {"known": True} and result.error is None
    assert result.missing_features == ["dollars"]


@pytest.mark.parametrize("text", ["", "not-json", "null", "[]", '{"type":"item.completed","item":null}'])
def test_codex_incomplete_or_malformed_transcript_cannot_use_stale_output(text):
    result = Codex().parse(text, final_output='{"known":true}')
    assert result.answer is None and result.error is not None
    assert "dollars" in result.missing_features


def test_codex_final_output_fallback_only_after_successful_completion():
    result = Codex().parse('{"type":"turn.completed","usage":{}}', final_output='{"known":false}')
    assert result.answer == {"known": False} and result.error is None
    failed = Codex().parse('{"type":"turn.failed","error":{"message":"refused"}}',
                            final_output='{"known":true}')
    assert failed.answer is None and failed.error == "refused"


def test_claude_carries_session_native_turn_count_and_deduplicates_tools():
    event = {"type": "assistant", "message": {"content": [{"type": "tool_use", "id": "tool1", "name": "Read"}]}}
    result_event = {"type": "result", "subtype": "success", "session_id": "claude-session", "num_turns": 3,
                    "structured_output": {"known": True}, "total_cost_usd": 0.2, "usage": {"output_tokens": 4}}
    result = ClaudeCode().parse("\n".join(json.dumps(e) for e in [event, event, result_event]))
    assert result.session_id == "claude-session" and result.num_turns == 3
    assert result.tool_calls == {"Read": 1}


@pytest.mark.parametrize("cost", [None, True, -1, float("nan"), "0.2"])
def test_claude_unavailable_cost_is_explicit(cost):
    result = ClaudeCode().parse(json.dumps({"type": "result", "subtype": "success", "structured_output": {},
                                           "total_cost_usd": cost}))
    assert result.dollars == 0 and "dollars" in result.missing_features


def test_claude_session_environment_preserves_auth_without_saving_it(tmp_path):
    invocation = ClaudeCode().build("p", SCHEMA, tmp_path, [], "m", "high",
                                    {"CLAUDE_CODE_OAUTH_TOKEN": "secret", "CLAUDE_SESSION_ID": "old"})
    assert invocation.env["CLAUDE_CODE_OAUTH_TOKEN"] == "secret"
    assert "CLAUDE_SESSION_ID" not in invocation.env
    assert all("secret" not in content for content in invocation.files.values())
