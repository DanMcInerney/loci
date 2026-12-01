"""One way to talk to `loci serve` over stdio, for every test and script that spawns the server (BUILD-PLAN §7.1).

    async with connect(serve_argv(place)) as session:
        reply = await session.call("remember", {"note": "the door is open"})

`run(coro)` drives such a coroutine from a synchronous test."""
from __future__ import annotations

import base64
import json
import os
import sys
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import Any


def serve_argv(place: Path, files: Path | None = None, model: str | None = None, recorded: bool = False, producer: str | None = None) -> list[str]:
    """The command that serves `place` over stdio, from the interpreter running the tests: with `recorded`, as the agent's server of stage 1b
    (it annotates the looks the loop records); `producer="loop"` is the loop's own server beside it."""
    argv = [sys.executable, "-m", "loci.cli", "serve", str(place)]
    if producer is not None:
        argv += ["--producer", producer]
    if files is not None:
        argv += ["--files", str(files)]
    if recorded:
        argv += ["--recorded"]
    if model is not None:
        argv += ["--model", model]
    return argv


def _refuse(constant: str) -> Any:
    raise ValueError(f"{constant} in a reply: a reply never holds Infinity or NaN")


@dataclass(frozen=True)
class Result:
    text: str                        # the first text block
    data: dict | None                # the JSON of the second text block, when present (strict: no Infinity or NaN)
    error: dict | None               # the parsed error dict ({"error", "message", "where", "allowed"}) when is_error
    images: tuple[tuple[str, bytes], ...] = ()   # the image blocks in order, as (media type, the bytes the server sent)
    structured: Any = None           # the reply's structuredContent (a `view` reply sets none: hosts pass its images only then)


class Session:
    instructions: str | None
    tools: list[dict]                # {"name", "description", "input_schema"}

    def __init__(self, client: Any):
        self._client = client
        self.instructions = client.instructions
        self.tools: list[dict] = []

    async def _list(self) -> None:
        listed = await self._client.list_tools()
        self.tools = [{"name": tool.name, "description": tool.description, "input_schema": tool.input_schema,
                       "meta": tool.meta} for tool in listed.tools]

    async def call(self, name: str, arguments: dict) -> Result:
        reply = await self._client.call_tool(name, arguments)
        blocks = [block.text for block in reply.content if getattr(block, "type", None) == "text"]
        text = blocks[0] if blocks else ""
        if reply.is_error:
            try:
                error = json.loads(text)
            except ValueError:
                error = {"error": "unparsed", "message": text, "where": None, "allowed": []}
            return Result(text, None, error if isinstance(error, dict) else {"error": "unparsed", "message": text})
        data = json.loads(blocks[1], parse_constant=_refuse) if len(blocks) > 1 else None
        images = tuple((block.mime_type, base64.b64decode(block.data)) for block in reply.content if getattr(block, "type", None) == "image")
        return Result(text, data, None, images, getattr(reply, "structured_content", None))


@asynccontextmanager
async def connect(argv: list[str], env: dict | None = None) -> AsyncIterator[Session]:
    """Spawn the server `argv` and connect to it; `env` is added to this process's environment."""
    from mcp import Client, StdioServerParameters
    params = StdioServerParameters(command=argv[0], args=list(argv[1:]), env={**os.environ, **(env or {})})
    async with Client(params) as client:
        session = Session(client)
        await session._list()
        yield session


def run(coro: Any) -> Any:
    """Run a coroutine to its end, for a synchronous test. An error the client's task group wrapped is raised as itself."""
    import anyio

    async def drive() -> Any:
        return await coro
    try:
        return anyio.run(drive)
    except BaseExceptionGroup as group:
        error: BaseException = group
        while isinstance(error, BaseExceptionGroup) and len(error.exceptions) == 1:
            error = error.exceptions[0]
        raise error from None
