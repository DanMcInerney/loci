"""The loop's own record of each look: a client of its own `loci serve --producer loop` (AFTER-THE-KILL-RULE.md §10; the one owner).

Stage 1b splits what stage 1 asked of the agent in two. The loop, which receives each sensor dump and reports the robot's pose,
records it: `remember {files: [name], time, pose}` for each look, and `setup` once. The agent, through its own server
(`loci serve PLACE --recorded`), annotates what it judges worth remembering about a look it names. Both are servers of one place.

    with Recorder(serve_argv(place, frames)) as loop:
        loop.remember({"setup": {"sensors": {"camera": fov(camera)}}})
        loop.remember({"files": ["k12.jpg"], "time": "2026-12-14T09:41:05.3", "pose": {"x": 1.0, "y": 2.0, "yaw_deg": 90.0}})

`Recorder` is the transport and nothing else: a call is sent as the caller said it, and a call loci refuses (or a server that is gone)
is a `BenchError` that says why, so a hole in the record is never silent: the benchmark's feed ends its case on it and the field session
ends its run (field_session). The callers decide what a look holds from what their robot reports (frames_feed.py for SpatiotemporalBench,
field_session.py for the field and VSI loops). The camera's fields of view are arithmetic on its intrinsics (`fov`), never pixels.
Benchmarks reach loci only through `loci serve`: this module starts it as a process and speaks MCP to it. `mcp` is imported when a
`Recorder` opens, so importing this module costs nothing."""
from __future__ import annotations

import math
import os
import sys
from contextlib import ExitStack, suppress
from pathlib import Path
from typing import Any, Self

from .errors import BenchError

PRODUCER = "loop"
SENSOR = "camera"                   # the name of the one sensor the loop states


def serve_argv(place: str | Path, files: str | Path) -> list[str]:
    """The loop's server: `loci serve PLACE --files FILES --producer loop` from this interpreter. FILES is the folder the looks' files
    are read from; the place keeps its own copy of each by content."""
    return [sys.executable, "-m", "loci.cli", "serve", Path(place).as_posix(), "--files", Path(files).as_posix(), "--producer", PRODUCER]


def fov(camera: dict | None) -> dict[str, float]:
    """A pinhole camera's fields of view in degrees from its intrinsics: `hfov_deg` = 2 atan(width / 2 fx), `vfov_deg` = 2 atan(height / 2 fy).
    {} for a camera without them (a pose-free source, an empty description): the loop then states none."""
    camera = camera or {}
    values = {key: camera.get(key) for key in ("width", "height", "fx", "fy")}
    if not all(isinstance(v, (int, float)) and not isinstance(v, bool) and v > 0 for v in values.values()):
        return {}
    return {"hfov_deg": round(2 * math.degrees(math.atan(values["width"] / (2 * values["fx"]))), 2),
            "vfov_deg": round(2 * math.degrees(math.atan(values["height"] / (2 * values["fy"]))), 2)}


class Recorder:
    """An open connection to the loop's `loci serve`, driven from plain synchronous code (the feed reads its stdin a line at a time; the
    field session answers a tool call): the MCP client runs in a thread of its own, and `remember` waits for its reply."""

    def __init__(self, argv: list[str]):
        self.argv = list(argv)
        self._stack = ExitStack()
        self._portal: Any = None
        self._client: Any = None

    def __enter__(self) -> Self:
        self.open()
        return self

    def __exit__(self, *_: object) -> None:
        self.close()

    def open(self) -> Recorder:
        """Start the server, which makes the place when it is missing. BenchError `memory_unreachable` when it cannot be started."""
        from anyio.from_thread import start_blocking_portal
        from mcp import Client, StdioServerParameters

        try:
            self._portal = self._stack.enter_context(start_blocking_portal())
            params = StdioServerParameters(command=self.argv[0], args=self.argv[1:], env=dict(os.environ))
            self._client = self._stack.enter_context(self._portal.wrap_async_context_manager(Client(params)))
        except Exception as error:  # noqa: BLE001  whatever stopped it, the cause is the message
            self.close()
            raise BenchError("memory_unreachable", f"the loop's loci serve did not start: {_cause(error)}", where=" ".join(self.argv[:5]),
                             allowed=["a place and a files folder loci serve can open"]) from None
        return self

    def remember(self, call: dict[str, Any]) -> str:
        """Send one `remember` call as it is and return the reply's text. BenchError `memory_refused` when loci refused it (the message holds
        loci's own error), `memory_unreachable` when the server did not answer."""
        if self._client is None:
            raise BenchError("memory_unreachable", "the loop's loci serve is not open", where="remember", allowed=["Recorder.open()"])
        try:
            reply = self._portal.call(self._client.call_tool, "remember", call)
        except Exception as error:  # noqa: BLE001
            raise BenchError("memory_unreachable", f"the loop's loci serve did not answer: {_cause(error)}", where="remember") from None
        text = "".join(block.text for block in reply.content if getattr(block, "type", "") == "text")
        if reply.is_error:
            raise BenchError("memory_refused", f"loci refused the loop's record: {text}", where="remember",
                             allowed=["a look loci accepts: files, time and pose, or setup"])
        return text

    def close(self) -> None:
        """End the server (its connection closes, and it exits). Idempotent; a failure while closing is not the record's."""
        with suppress(Exception):
            self._stack.close()
        self._client = None


def _cause(error: BaseException) -> str:
    """What an error (a client's task group wraps the real one) says, down to its first leaf."""
    while isinstance(error, BaseExceptionGroup) and error.exceptions:
        error = error.exceptions[0]
    return f"{type(error).__name__}: {error}"
