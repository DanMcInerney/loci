"""The `tape` arm's memory: frames on disk plus notes, the fair baseline against loci (LEDGER-AND-MENTAL-MAP §7; VISION §8).

    python -m loci_bench.tape serve PLACE --frames DIR

One MCP server, two tools, nothing else:

    frames   the sensor frames the robot delivered, as stored: by label, by time range, or the latest; at most VIEW_IMAGES images a call,
             each with its label and time in the text
    notes    one text file in PLACE: `text` appends a note, no `text` reads the notes back, newest last, bounded

DIR is the frames folder the benchmark's glue fills (SpatiotemporalBench's frames feed, the field session) and `frame_log` indexes. The
server only reads it, so it holds exactly the frames the agent has been served. An arm that has tape differs from `none` in nothing but
these two tools: a place to look again and a place to write. It does not read a frame, find a thing in one, or answer a question: the
agent does. The server's instructions say what the tools are and the two moments to reach for them, and name no benchmark or question.
This module imports `mcp` inside `serve` only and nothing from loci."""
from __future__ import annotations

import argparse
import base64
import json
import re
import sys
from pathlib import Path
from typing import Any

from . import frame_log
from .errors import BenchError

NAME = "tape"
META = {"anthropic/alwaysLoad": True}          # as loci's tools carry it: no host defers one arm's tools and not the other's
VIEW_IMAGES = 2                                # images a `frames` call returns (loci's `view` returns the same)
IMAGE_BYTES = 5 * 1024 * 1024                  # a larger file is listed, not shown (as loci's `view`)
LISTED = 40                                    # frames a range lists
NOTE_MAX = 2_000                               # characters in one note
NOTES_READ = 6_000                             # characters of notes one read returns: the newest that fit
SUGGESTED = 5                                  # labels an unknown label's error lists
IMAGE_TYPES = {".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png", ".webp": "image/webp", ".gif": "image/gif"}

INSTRUCTIONS = (
    "tape keeps what your robot's sensors gave you, and your own notes, outside this conversation, which may be summarized or cut at "
    "any time. When something matters for later, call notes with text to write it down. When your context begins with a summary, or "
    "before you answer about anything out of view, call notes with no text to read your notes, and frames to look at the stored "
    "frames, first.\n\n"
    "frames: every sensor frame delivered to you is kept as it came. label (one or two, as a frame's header or packet names it) shows "
    "those frames; since and until (times as the headers show them) list the frames in that range and show the first two; with "
    "nothing it shows the latest two. At most two images a call, each with its label and time.\n\n"
    "notes: text adds a note; with no text it reads your notes back, newest last (the oldest are cut when there are many). Write what "
    "you will need later: what you saw and where, what changed, what you plan, and the label of the frame that shows it.")
FRAMES_TEXT = ("Look at sensor frames kept as they were delivered. label: one or two frame labels, as a header or packet names them. "
               f"since, until: ISO times; lists the frames in that range (up to {LISTED}) and shows the first two. No arguments: shows "
               f"the latest two. At most {VIEW_IMAGES} images a call, each with its label and time.")
NOTES_TEXT = (f"Your notes, kept outside this conversation. text: add a note (at most {NOTE_MAX} characters). No text: read your "
              "notes back, newest last.")
FRAMES_SCHEMA = {"type": "object", "additionalProperties": False, "properties": {
    "label": {"type": "array", "items": {"type": "string"}, "minItems": 1, "maxItems": VIEW_IMAGES,
              "description": "frame labels as a header or packet names them (k12, step-00012.png)"},
    "since": {"type": "string", "description": "ISO 8601 time: frames from here on"},
    "until": {"type": "string", "description": "ISO 8601 time: frames up to here"}}}
NOTES_SCHEMA = {"type": "object", "additionalProperties": False, "properties": {
    "text": {"type": "string", "maxLength": NOTE_MAX, "description": "a note to add; omit it to read the notes"}}}
TOOLS = (("frames", FRAMES_TEXT, FRAMES_SCHEMA), ("notes", NOTES_TEXT, NOTES_SCHEMA))

Images = list[tuple[bytes, str]]


def _fail(code: str, message: str, where: str, allowed: list[str]) -> BenchError:
    return BenchError(code, message, where=where, allowed=allowed)


class Tape:
    """The two tools over one frames folder and one place."""

    def __init__(self, place: str | Path, frames: str | Path):
        self.place, self.frames = Path(place), Path(frames)
        self.notes_file = self.place / "notes.txt"

    # frames -------------------------------------------------------------------------------------------------------------

    def _kept(self) -> list[dict[str, Any]]:
        """The frames served so far, in order, each with its time in seconds (`t`)."""
        kept = []
        for row in frame_log.read(self.frames):
            try:
                kept.append({**row, "t": frame_log.moment(row["time"])})
            except ValueError:
                continue                                   # a time no one can compare: the frame is still found by its label
        return kept

    def _time(self, arguments: dict, key: str) -> float | None:
        if key not in arguments:
            return None
        try:
            return frame_log.moment(str(arguments[key]))
        except ValueError:
            raise _fail("invalid_time", f"{arguments[key]!r} is not an ISO 8601 time", key,
                        ["a time as the headers show it, like 2026-12-14T09:41:05.3"]) from None

    def _one(self, kept: list[dict], label: Any, where: str) -> dict:
        if not isinstance(label, str):
            raise _fail("invalid_field", "a label is text", where, ["a frame label as a header or packet names it"])
        wanted = label.strip().casefold()
        for frame in reversed(kept):
            if wanted in (frame["label"].casefold(), frame["file"].casefold(), Path(frame["file"]).stem.casefold()):
                return frame
        raise _fail("unknown_frame", f"no frame {label!r} has been delivered", where,
                    [frame["label"] for frame in kept[-SUGGESTED:]] or ["no frame has been delivered yet"])

    def frames_call(self, arguments: dict[str, Any]) -> tuple[str, Images]:
        """(text, images) of one `frames` call: by label, else by range, else the latest."""
        extra = sorted(set(arguments) - {"label", "since", "until"})
        if extra:
            raise _fail("unknown_field", f"{extra[0]!r} is not a field of frames", extra[0], ["label", "since", "until"])
        kept = self._kept()
        if "label" in arguments:
            labels = arguments["label"] if isinstance(arguments["label"], list) else [arguments["label"]]
            if not 1 <= len(labels) <= VIEW_IMAGES:
                raise _fail("invalid_field", f"label holds one or two labels, not {len(labels)}", "label", ["one or two labels"])
            return self._show([self._one(kept, label, f"label[{i}]") for i, label in enumerate(labels)], "")
        since, until = self._time(arguments, "since"), self._time(arguments, "until")
        if since is None and until is None:
            if not kept:
                return "No frames have been delivered yet.", []
            return self._show(kept[-VIEW_IMAGES:], f"{len(kept)} frames kept, {_say(kept[0])} to {_say(kept[-1])}. The latest: ")
        inside = [f for f in kept if (since is None or f["t"] >= since) and (until is None or f["t"] <= until)]
        if not inside:
            span = f" (the frames run from {kept[0]['time']} to {kept[-1]['time']})" if kept else ""
            return f"No frames in that range{span}.", []
        listed = "\n".join(f"- {_say(f)}" for f in inside[:LISTED])
        more = f"\n(+{len(inside) - LISTED} more: narrow since and until)" if len(inside) > LISTED else ""
        text, images = self._show(inside[:VIEW_IMAGES], f"{len(inside)} frames in that range:\n{listed}{more}\nShown: ")
        return text + ("" if len(inside) <= VIEW_IMAGES else " Ask by label for the others."), images

    def _show(self, frames: list[dict], lead: str) -> tuple[str, Images]:
        """The frames' images as stored, and the text that names them; a file that is no image a host can show, or is over the cap,
        is named with its type and size and not shown."""
        images: Images = []
        parts = []
        for frame in frames:
            path = self.frames / frame["file"]
            size = path.stat().st_size
            kind = IMAGE_TYPES.get(path.suffix.lower())
            if kind and size <= IMAGE_BYTES:
                images.append((path.read_bytes(), kind))
                parts.append(_say(frame))
            else:
                parts.append(f"{_say(frame)} not shown: {kind or 'not an image a host can show'}, {size} bytes")
        return lead + "; ".join(parts) + ("." if lead else ""), images

    # notes --------------------------------------------------------------------------------------------------------------

    def _notes(self) -> list[str]:
        if not self.notes_file.is_file():
            return []
        return [block for block in self.notes_file.read_text(encoding="utf-8").split("\n\n") if block.strip()]

    def notes_call(self, arguments: dict[str, Any]) -> str:
        extra = sorted(set(arguments) - {"text"})
        if extra:
            raise _fail("unknown_field", f"{extra[0]!r} is not a field of notes", extra[0], ["text"])
        text = arguments.get("text")
        if text is not None:
            if not isinstance(text, str) or not text.strip():
                raise _fail("invalid_field", "text is a note, not empty", "text", [f"a note of at most {NOTE_MAX} characters"])
            if len(text) > NOTE_MAX:
                raise _fail("too_long", f"a note is at most {NOTE_MAX} characters, this one {len(text)}", "text",
                            [f"at most {NOTE_MAX} characters"])
            note = "\n".join(line.rstrip() for line in text.strip().splitlines() if line.strip())      # no blank line inside: it separates notes
            self.place.mkdir(parents=True, exist_ok=True)
            with self.notes_file.open("a", encoding="utf-8") as stream:
                stream.write(note + "\n\n")
            return f"Noted (note {len(self._notes())})."
        notes = self._notes()
        if not notes:
            return "No notes yet."
        shown, used = [], 0
        for number in range(len(notes), 0, -1):
            line = f"{number}. {notes[number - 1]}"
            if shown and used + len(line) > NOTES_READ:
                break
            shown.append(line)
            used += len(line) + 2
        cut = len(notes) - len(shown)
        return (f"({cut} older notes not shown)\n\n" if cut else "") + "\n\n".join(reversed(shown))

    def call(self, name: str, arguments: dict[str, Any]) -> tuple[str, Images]:
        """Run one tool: its text and any images. A BenchError propagates."""
        if name not in [tool[0] for tool in TOOLS]:
            raise BenchError("unknown_tool", f"no tool {name!r}", where="tool", allowed=[tool[0] for tool in TOOLS])
        arguments = dict(arguments or {})
        if name == "frames":
            return self.frames_call(arguments)
        return self.notes_call(arguments), []


def _say(frame: dict) -> str:
    """A frame as the text names it: its label and time, and its file when that is neither the label nor the label and an extension."""
    named = "" if frame["label"] in (frame["file"], Path(frame["file"]).stem) else frame["file"]
    return f"{frame['label']} at {frame['time']}" + (f" ({named})" if named else "")


def shown_labels(text: str) -> list[str]:
    """The labels of the frames a `frames` reply showed (its images), read from its text: all it names for a label query, those after
    "Shown: " for a range, those after "The latest: " for no arguments (the lead lists the first and last frame kept, which it did not
    show). A frame named "not shown" is left out. For the readers of a run's journal, which keeps the reply's text and not its images."""
    for lead in ("Shown: ", "The latest: "):
        if lead in text:
            text = text.split(lead, 1)[1]
            break
    entries = (entry.strip() for entry in text.split("; "))
    return [entry.split(" ", 1)[0] for entry in entries if re.match(r"^\S+ at \S", entry) and " not shown" not in entry]


def build_server(tape: Tape) -> Any:
    """The SDK's low-level server for one tape, not yet running."""
    import anyio
    from mcp import types
    from mcp.server import Server

    lock = anyio.Lock()

    async def list_tools(ctx: Any, params: Any) -> Any:
        return types.ListToolsResult(tools=[types.Tool(name=name, description=text, input_schema=schema, meta=dict(META))
                                            for name, text, schema in TOOLS])

    async def call_tool(ctx: Any, params: Any) -> Any:
        async with lock:
            try:
                text, images = tape.call(params.name, params.arguments or {})
            except BenchError as error:
                return types.CallToolResult(content=[types.TextContent(text=_dumps(error.as_dict()))], is_error=True)
            except Exception as error:  # noqa: BLE001  every failure reaches the agent as an instruction, never a crash
                sys.stderr.write(f"tape: {params.name} failed: {type(error).__name__}: {error}\n")
                failure = _fail("tool_failed", "the tool failed unexpectedly", f"tool {params.name}", ["retry the call"])
                return types.CallToolResult(content=[types.TextContent(text=_dumps(failure.as_dict()))], is_error=True)
        blocks = [types.ImageContent(data=base64.b64encode(data).decode(), mime_type=kind) for data, kind in images]
        return types.CallToolResult(content=[types.TextContent(text=text), *blocks])

    return Server(NAME, version="0.1", instructions=INSTRUCTIONS, on_list_tools=list_tools, on_call_tool=call_tool)


def _dumps(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"), allow_nan=False)


def serve(place: str | Path, frames: str | Path) -> None:
    """Serve the tape over stdio until the client closes the connection; PLACE is made when missing."""
    import anyio
    from mcp.server.stdio import stdio_server

    tape = Tape(place, frames)
    tape.place.mkdir(parents=True, exist_ok=True)
    server = build_server(tape)

    async def main() -> None:
        async with stdio_server() as (reader, writer):
            await server.run(reader, writer, server.create_initialization_options())

    anyio.run(main)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    s = commands.add_parser("serve")
    s.add_argument("place", type=Path, help="the folder that holds the notes (made when missing)")
    s.add_argument("--frames", type=Path, required=True, help="the frames folder (indexed by loci_bench.frame_log)")
    args = parser.parse_args(argv)
    serve(args.place, args.frames)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
