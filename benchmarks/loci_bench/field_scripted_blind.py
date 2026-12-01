"""The scripted agent for a pose-free recorded task (vsi-smoke; field_replay's `poseless` world): plumbing, not a player. It looks at
no pixels and reads no truth. At every keyframe it waits (the route is fixed). In the loci arm it keeps each keyframe the way an agent with a
files folder would: a pose-free source keeps stage 1's agent-written looks (AFTER-THE-KILL-RULE.md §4, field_arms.loci_role `writes`), so it
makes one `remember` that holds the frame (`files`) and a note, at the time the packet gives and with no pose; the loop records nothing. In the tape arm it writes a note naming the keyframe and, after each loss, reads its notes and looks at the latest frame (which
must come back as an image: the frame the field server saved is one tape can show). The none arm writes nothing. It forgets at each
forced loss as field_scripted's agent does (the Tape's `compact_boundary` event and compactions.jsonl row), and answers every question
of an ask, chunks included, with a fixed blind answer that depends only on the question's kind and family: a choice's first option, and
for a number BLIND's constant for the family. So the free run exercises decode, packages, pose-free replay, declared losses, chunked
asks, the memory servers, the grader and the report.

    Blind(run_dir, scenario, arm, field, loci, tape, losses, notes=None).play() -> {"steps", "calls", "forgets", "completed"}

`field`, `loci` and `notes` are `mcp.Client` sessions (`loci` is the agent's server in its default role over the frames folder, None for an arm
without loci; `notes` is None for one without the tape baseline), `tape` is field_scripted's Tape (the transcript), which names a tool as Claude Code does (`mcp__field__step`,
`mcp__loci__remember`, `mcp__tape__notes`), and `losses` the steps the agent forgets after if the server did not pause for them.
field_scripted calls it, lazily, for a `poseless` world."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .errors import BenchError
from .field_types import END, PAUSE, WAITING

BLIND = {"vsi:object_counting": 2.0, "vsi:object_abs_distance": 3.0, "vsi:object_size_estimation": 80.0, "vsi:room_size_estimation": 25.0}
FALLBACK = 1.0
MAX_WAITING = 5


def blind(question: dict) -> dict:
    """The fixed answer to one question (module docstring)."""
    if question.get("kind") == "choice" and question.get("options"):
        return {"answer": question["options"][0], "low": None, "high": None, "confidence": 0.25, "unknown": False, "basis": "a blind guess"}
    value = BLIND.get(question.get("family", ""), FALLBACK)
    return {"answer": value, "low": value / 2, "high": value * 2, "confidence": 0.25, "unknown": False, "basis": "a blind guess"}


class Blind:
    def __init__(self, run_dir: Path, scenario: Any, arm: dict, field: Any, loci: Any, tape: Any, losses: list[int], notes: Any = None):
        self.run_dir, self.scenario, self.arm, self.field, self.loci, self.tape, self.notes = run_dir, scenario, arm, field, loci, tape, notes
        self.losses = set(losses)
        self.forgot: set[int] = set()                # the observations a loss already followed
        self.calls = self.forgets = self.steps = 0

    async def raw(self, server: str, name: str, arguments: dict) -> tuple[Any, str, bool]:
        """One tool call on the `field`, `loci` or `tape` session, put on the tape; (the result, its text, whether it was refused)."""
        client = {"field": self.field, "loci": self.loci, "tape": self.notes}[server]
        result = await client.call_tool(name, arguments)
        text = "".join(b.text for b in result.content if getattr(b, "type", "") == "text")
        error = bool(result.is_error)
        self.tape.call(server, name, arguments, text, error)
        self.calls += 1
        return result, text, error

    async def call(self, server: str, name: str, arguments: dict) -> tuple[Any, bool]:
        """One tool call, put on the tape; (the reply's JSON or text, whether it was refused)."""
        _, text, error = await self.raw(server, name, arguments)
        try:
            return json.loads(text), error
        except ValueError:
            return text, error

    async def step(self, action: dict | None = None) -> dict:
        """One `step` call, its ask answered first when the server says waiting."""
        waiting = 0
        while True:
            value, error = await self.call("field", "step", {} if action is None else {"action": action})
            if error:
                raise BenchError("scripted_step_refused", f"the server refused step: {value}", where="step", allowed=["a valid action"])
            if isinstance(value, dict) and value.get("status") == WAITING:
                waiting += 1
                if waiting > MAX_WAITING:
                    raise BenchError("scripted_waiting", "the server kept waiting after the reports", where="step",
                                    allowed=["a report that answers the pending ask"])
                await self.report(value.get("ask") or {})
                continue
            return value if isinstance(value, dict) else {}

    async def report(self, ask: dict) -> None:
        while ask:
            plan = {"next": "wait", "facts": ["a blind guess"]}
            value, error = await self.call("field", "report", {"ask_id": ask.get("id"), "answers": {q["id"]: blind(q) for q in ask.get("questions") or []},
                                                               "plan": plan})
            if error:
                raise BenchError("scripted_report_refused", f"the server refused the report: {value}", where="report",
                                allowed=["answers keyed by question id, each in ANSWER_SCHEMA"])
            ask = value.get("ask") if isinstance(value, dict) else None          # the rest of a chunked ask

    async def keep(self, packet: dict) -> None:
        """The memory arm's write for one keyframe. loci: one remember that holds the frame and a note, at the time the packet gives.
        tape: a note that names the keyframe, its time and its frame."""
        frame = packet.get("frame")
        if self.loci is not None:
            await self.write("loci", "remember", {**({"time": packet["time"]} if packet.get("time") else {}), "note": f"keyframe {packet['step']}",
                                                  **({"files": [frame]} if frame else {})})
        if self.notes is not None:
            await self.write("tape", "notes", {"text": f"keyframe {packet['step']} at {packet.get('time')}: frame {frame}"})

    async def write(self, server: str, name: str, arguments: dict) -> None:
        value, error = await self.call(server, name, arguments)
        if error:
            raise BenchError(f"scripted_{server}_refused", f"{server} refused {name}: {value}", where=name,
                             allowed=[f"a call the {server} contract accepts"])

    async def reground(self) -> None:
        """The tape arm after a loss, as its instructions ask: read the notes, and look at the latest frame, which must come back as an
        image."""
        await self.write("tape", "notes", {})
        result, text, error = await self.raw("tape", "frames", {})
        if error or not any(getattr(b, "type", "") == "image" for b in result.content):
            raise BenchError("scripted_tape_no_frame", f"tape showed no image of the latest frame after a loss: {text}", where="frames",
                             allowed=["a frames folder the field server fills and tape reads"])

    def forget(self, step: int) -> None:
        """A simulated compaction after observation `step`: the Tape's boundary event. A blind agent holds nothing to clear."""
        self.forgets += 1
        self.forgot.add(step)
        self.tape.boundary()

    async def lose(self, step: int) -> None:
        """A loss after observation `step`: forgotten, and in the tape arm re-grounded from its notes and frames."""
        self.forget(step)
        if self.notes is not None:
            await self.reground()

    async def play(self) -> dict:
        packet = await self.step()
        completed = False
        while True:
            if packet.get("status") == END:
                completed = True
                break
            if self.calls > 40 * (self.scenario.steps + 5):
                raise BenchError("scripted_runaway", "the mission did not end", where="field_scripted_blind", allowed=["a shorter run"])
            if packet.get("status") == PAUSE:
                await self.lose(packet["step"])
                packet = await self.step()                                       # the loss is over: the same observation again
            self.steps += 1
            if packet.get("ask"):
                await self.report(packet["ask"])
            if self.loci is not None or self.notes is not None:
                await self.keep(packet)
            if packet["step"] in self.losses and packet["step"] not in self.forgot:        # a server that does not pause
                await self.lose(packet["step"])
            packet = await self.step({"wait": 1})
        return {"steps": self.steps, "calls": self.calls, "forgets": self.forgets, "completed": completed}
