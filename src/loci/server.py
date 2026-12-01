"""The MCP server: one place, the four tools of `contract`, over stdio, for Claude Code, Codex or any MCP client (BUILD-PLAN §1.2).

    loci serve ~/.loci/home [--files ~/frames] [--recorded]

The server is named `loci`; its instructions are `contract.core`. The tools are the same four with or without a files folder
(`remember` says `no_files_folder` when it is given files it cannot read). With `--recorded` it is the agent's server of a loop that
records the looks (AFTER-THE-KILL-RULE §10.1): the lean tools and core of `contract.TOOLS_RECORDED`. Every reply is one short text
block; with `detail: true` a second block holds the reply's data as compact JSON; a `view` adds its image blocks after the text,
each the file as stored (base64, with its media type). A reply never carries `structuredContent`. An error is a tool result with
`is_error` whose text is the error as JSON; any other exception becomes `tool_failed`, never a crash. A host's hook calls `hooks.TOOL`,
which no client is listed (`hooks`). `mcp` is imported inside functions: it is an optional extra."""
from __future__ import annotations

import base64
import json
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from . import contract, hooks
from .errors import LociError
from .memory import Memory

NAME = contract.SERVER
KEPT = "handles"                                                              # the one list a cut never shortens: an agent's refs
LATEST_LAST = frozenset(("segments", "events", "claims", "track"))              # oldest first: a cut keeps the latest entries


def dumps(value: Any) -> str:
    """Compact JSON; Infinity and NaN are refused, so a reply a client parses strictly always parses."""
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"), allow_nan=False)


def _lists(node: Any, path: str = "") -> Iterator[tuple[str, dict, str]]:
    """Every list in `node` that a cut may shorten, as (its path, the dict that holds it, its key)."""
    if isinstance(node, dict):
        for key, value in node.items():
            here = f"{path}.{key}" if path else key
            if isinstance(value, list) and key != KEPT:
                yield here, node, key
            if isinstance(value, (dict, list)):
                yield from _lists(value, here)
    elif isinstance(node, list):
        for index, value in enumerate(node):
            yield from _lists(value, f"{path}[{index}]")


def fit(data: dict[str, Any]) -> str:
    """The reply's data as compact JSON of at most `JSON_MAX` characters. A longer reply loses entries first: the longest list
    of two or more entries is halved, again and again, and `trimmed` says how many entries each list lost. Only lists are
    shortened, never `handles`: `observation`, `recorded_at`, `handles` and a recall's `form` and `now` stay, so an agent still
    learns its refs. A reply no list can shorten becomes a note."""
    text = dumps(data)
    if len(text) <= contract.JSON_MAX:
        return text
    data, trimmed = json.loads(text), {}
    while len(text) > contract.JSON_MAX:
        found = [(len(dumps(holder[key])), path, holder, key) for path, holder, key in _lists(data) if len(holder[key]) > 1]
        if not found:
            return dumps({"cut": True, "chars": len(text), "hint": "narrow with limit, in= or id="})
        _, path, holder, key = max(found, key=lambda item: item[0])
        keep = len(holder[key]) // 2
        trimmed[path] = trimmed.get(path, 0) + len(holder[key]) - keep
        holder[key] = holder[key][len(holder[key]) - keep:] if key in LATEST_LAST else holder[key][:keep]
        data["trimmed"] = trimmed
        text = dumps(data)
    return text


@dataclass(frozen=True)
class Answer:
    """What one tool call sends back: its text blocks, then its images as (media type, bytes). Nothing else."""
    texts: list[str]
    images: tuple[tuple[str, bytes], ...] = ()


def offered() -> list[str]:
    return [tool["name"] for tool in contract.tools()]


def call(memory: Memory, name: str, arguments: dict[str, Any] | None) -> Answer:
    """Run one tool. `detail` is the server's, so it is taken out before Memory is called."""
    if name == hooks.TOOL:
        return Answer([hooks.answer(memory, arguments)])
    if name not in offered():
        raise LociError("unknown_tool", f"no tool {name!r}", where="tool", allowed=offered())
    arguments = dict(arguments or {})
    detail = arguments.pop("detail", False)
    if not isinstance(detail, bool):
        raise LociError("invalid_field", "detail is true or false", where="detail", allowed=["true or false"])
    reply = getattr(memory, name)(arguments)
    return Answer([reply.text, *([fit(reply.data)] if detail else [])], reply.images)


def build_server(memory: Memory) -> Any:
    """The SDK's low-level server for one open place, not yet running."""
    try:
        from mcp import types
        from mcp.server import Server
    except ImportError:
        raise LociError("missing_extra", "the MCP server needs the MCP Python SDK", where="tool",
                        allowed=[contract.ERRORS["missing_extra"]["allowed"]]) from None
    from . import __version__

    async def list_tools(ctx: Any, params: Any) -> Any:
        return types.ListToolsResult(tools=[types.Tool(name=tool["name"], description=tool["description"],
                                                       input_schema=tool["input_schema"], meta=tool["meta"])
                                            for tool in contract.tools(memory.recorded)])

    async def call_tool(ctx: Any, params: Any) -> Any:
        try:
            answer = call(memory, params.name, params.arguments)
        except LociError as error:
            return _failure(types, error)
        except Exception as error:  # noqa: BLE001  every failure reaches the agent as an instruction, never a crash
            return _failure(types, LociError("tool_failed", f"{type(error).__name__}: {error}", where=f"tool {params.name}",
                                             allowed=["report it"]))
        return types.CallToolResult(content=[
            *(types.TextContent(text=text) for text in answer.texts),
            *(types.ImageContent(data=base64.b64encode(data).decode("ascii"), mime_type=media_type) for media_type, data in answer.images)])

    return Server(NAME, version=__version__, instructions=contract.core(memory.recorded), on_list_tools=list_tools, on_call_tool=call_tool)


def _failure(types: Any, error: LociError) -> Any:
    return types.CallToolResult(content=[types.TextContent(text=dumps(error.as_dict()))], is_error=True)


def serve(path: str | Path, files: str | Path | None = None, producer: str = "agent", model: str | None = None,
          recorded: bool = False) -> None:
    """Serve the place at `path` (made when missing) over stdio until the client closes the connection."""
    try:
        import anyio
        from mcp.server.stdio import stdio_server
    except ImportError:
        raise LociError("missing_extra", "the MCP server needs the MCP Python SDK", where="tool",
                        allowed=[contract.ERRORS["missing_extra"]["allowed"]]) from None
    memory = Memory.open(path, create=True, files=files, producer=producer, model=model, recorded=recorded)

    async def main() -> None:
        async with stdio_server() as (read_stream, write_stream):
            await server.run(read_stream, write_stream, server.create_initialization_options())

    try:
        server = build_server(memory)
        anyio.run(main)
    finally:
        memory.close()
