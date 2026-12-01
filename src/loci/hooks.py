"""What loci answers a host's lifecycle hooks, and the settings that ask it (STORE §12, 9 November 2026).

A host cuts an agent's context and keeps a summary of what it cut. Two hooks make that cheap: before the cut the summary is told to hold
only what memory cannot, and after it the brief goes in. Claude Code and Codex both run a hook of type `mcp_tool`, which calls a tool on a
named MCP server, so these two act only in a session with loci attached, whatever the session is for. What they say is loci's own: no
benchmark, robot or harness writes any of it.

`TOOL` is listed to no client, so the agent is not offered it and pays nothing for it. Standard library only at module level."""
from __future__ import annotations

import json
from collections.abc import Callable
from typing import Any

from . import contract
from .errors import LociError
from .memory import Memory

TOOL = "hook"
BRIEF_HEAD = "Memory brief from loci, your long-term memory, as of now:"
SUMMARY = ("This agent has a long-term memory (loci) that keeps every look, everything it wrote down and where things are. A brief from that "
           "memory is shown to the agent right after this summary. So this summary should hold only what the memory cannot: first, word for "
           "word and with any label or answer format it came with, every request or question the agent was given and has not finished; then "
           "the task as given, the current goal and plan, open questions, and anything noticed that was not yet written to memory. Apart from "
           "the word-for-word requests, use at most 200 words. Do not use the usual section headings. Do not list frames, things seen, "
           "coordinates, handles, tool calls or their arguments.")


def _summary(memory: Memory) -> str:
    """Before a compaction: the instructions Claude Code adds to its summary's. Codex reads the call and cannot use the text."""
    return SUMMARY


def _brief(memory: Memory) -> str:
    """After a compaction: the brief, as the JSON both hosts add to the context. Claude Code drops an `mcp_tool` hook's plain text here."""
    context = f"{BRIEF_HEAD}\n{memory.recall({'brief': True}).text}"
    return json.dumps({"hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": context}}, ensure_ascii=False)


ANSWERS: dict[str, Callable[[Memory], str]] = {"PreCompact": _summary, "SessionStart": _brief}


def answer(memory: Memory, arguments: dict[str, Any] | None) -> str:
    """The reply to one `hook` call: its text, for the host to read."""
    event = (arguments or {}).get("event")
    if not isinstance(event, str) or event not in ANSWERS:
        raise LociError("invalid_field", f"no hook event {event!r}", where="event", allowed=list(ANSWERS))
    return ANSWERS[event](memory)


def settings(server: str = contract.SERVER) -> dict[str, Any]:
    """The hooks a host needs: one JSON that Claude Code's settings and Codex's `hooks.json` both read. `server` is what the host calls loci."""
    def asks(event: str) -> list[dict[str, Any]]:
        return [{"type": "mcp_tool", "server": server, "tool": TOOL, "input": {"event": event}}]
    return {"hooks": {"PreCompact": [{"hooks": asks("PreCompact")}], "SessionStart": [{"matcher": "compact", "hooks": asks("SessionStart")}]}}
