"""A host's lifecycle hooks: what loci answers each event, that no client is listed the tool they call, and the settings that ask it."""
from __future__ import annotations

import json

import pytest

from loci import contract, hooks, server
from loci.errors import LociError

MUG = {"id": "new", "kind": "mug", "at": {"x": 1, "y": 2}}


def test_before_a_compaction_the_host_is_told_what_the_summary_should_hold(memory):
    assert server.call(memory, "hook", {"event": "PreCompact"}).texts == [hooks.SUMMARY]
    assert "only what the memory cannot" in hooks.SUMMARY and "word for word" in hooks.SUMMARY


def test_after_a_compaction_the_brief_comes_in_the_json_both_hosts_add_to_the_context(memory):
    memory.remember({"seen": [MUG]})
    answer = server.call(memory, "hook", {"event": "SessionStart"})
    said = json.loads(answer.texts[0])["hookSpecificOutput"]
    head, brief = said["additionalContext"].split("\n", 1)
    assert said["hookEventName"] == "SessionStart" and head == hooks.BRIEF_HEAD and len(answer.texts) == 1
    assert brief.startswith("Now ") and "Memory: 1 thing (mug 1)" in brief


@pytest.mark.parametrize("arguments", [None, {}, {"event": "Stop"}, {"event": ["PreCompact"]}])
def test_an_event_loci_does_not_answer_is_refused_and_the_refusal_names_the_ones_it_does(memory, arguments):
    with pytest.raises(LociError) as error:
        server.call(memory, "hook", arguments)
    assert (error.value.code, error.value.where, error.value.allowed) == ("invalid_field", "event", ["PreCompact", "SessionStart"])


@pytest.mark.parametrize("recorded", [False, True])
def test_no_role_lists_the_tool_the_hooks_call_so_the_agent_pays_nothing_for_it(recorded):
    assert hooks.TOOL not in [tool["name"] for tool in contract.tools(recorded)]


def test_the_settings_ask_the_named_server_before_every_compaction_and_put_the_brief_back_only_after_one():
    asked = hooks.settings("my-loci")["hooks"]
    assert set(asked) == set(hooks.ANSWERS), "every event asked is one loci answers"
    assert "matcher" not in asked["PreCompact"][0] and asked["SessionStart"][0]["matcher"] == "compact"
    for event, groups in asked.items():
        assert groups[0]["hooks"] == [{"type": "mcp_tool", "server": "my-loci", "tool": hooks.TOOL, "input": {"event": event}}]
    assert hooks.settings()["hooks"]["PreCompact"][0]["hooks"][0]["server"] == contract.SERVER == server.NAME
