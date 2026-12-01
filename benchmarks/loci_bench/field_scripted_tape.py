"""The scripted field agent's tape memory (field_scripted_memory): the tape arm's plumbing player, not a baseline to beat.

    writing     one `notes` call per observation: its step and frame, the pose it stands at, what the detector's words saw (kind, range,
                bearing) and the plan, as an agent writing for later would put it (a note is at most tape.NOTE_MAX characters)
    forgetting  the picture goes; the agent reads its notes (`notes` with no text) and looks at the latest frame (`frames`), as tape's
                instructions ask when a context begins with a summary, and requires an image to come back: a frame the field server
                saved is one tape can show
    answers     from the picture alone, as `none` does (field_scripted_memory.Bare): the scripted agent reads no pixels and does not parse
                its notes back into answers, so this arm checks the pipeline (the server beside the field server, the shared frames
                folder, the transcript names, the grades), not what a model would do with the notes

The tape arm's reading by a model is the paid experiment's; this module keeps its two tools exercised in every free run."""
from __future__ import annotations

from collections.abc import Awaitable, Callable
from typing import Any

from .errors import BenchError
from .field_scripted_memory import Bare, Call
from .tape import NOTE_MAX

Looked = Callable[[str, dict], Awaitable[int]]      # one tool call on tape's server: how many image blocks came back (a refusal raises)



class Noted(Bare):
    """`call` makes one call on tape's server and gives (its text, whether it was refused); `images` makes one and counts its images."""

    def __init__(self, scenario: Any, call: Call, images: Looked):
        super().__init__(scenario)
        self.call, self.images = call, images

    async def tool(self, name: str, arguments: dict) -> str:
        value, error = await self.call(name, arguments)
        if error:
            raise BenchError("scripted_tape_refused", f"tape refused {name}: {value}", where=name, allowed=["a call the tape contract accepts"])
        return str(value)

    async def record(self, packet: dict, plan: str) -> list[tuple[dict, list[float]]]:
        pose = packet.get("pose") or {}
        seen = "; ".join(f"{d['kind']} {d['range_m']:.0f} m at {d['bearing_deg']:.0f} deg" for d in packet.get("seen") or [])
        where = f"at ({pose['x']:.1f}, {pose['y']:.1f}) facing {pose['heading_deg']:.0f} deg" if pose else "pose unknown"
        text = f"step {packet['step']} ({packet.get('frame', 'no frame')}) {where}" + (f"; saw {seen}" if seen else "") + f"; next: {plan}"
        await self.tool("notes", {"text": text[:NOTE_MAX]})
        return []

    async def forget(self) -> None:
        await super().forget()
        await self.tool("notes", {})
        if not await self.images("frames", {}):
            raise BenchError("scripted_tape_no_frame", "tape showed no image of the latest frame after a loss", where="frames",
                            allowed=["a frames folder the field server fills and tape reads"])
