"""What the two families agents share (AFTER-THE-KILL-RULE §10.3): the budget, the runner and the reasoning both do on what they hold.

**The budget**, the same for both: at most `MAX_CALLS` = 4 tool calls to answer a question, and at most `MAX_LOOKS` = 2 looks viewed in
a call (loci's `view` shows one look, tape's `frames` two). A `Toolbox` is the only way an agent reaches a tool while it answers: it
counts every call and refuses a fifth, or a call that asks for a third look, with `BudgetError`, and the runner records that question as
"over budget". Writing what an agent perceived is not part of a question's budget (an agent writes as it goes, not when asked).

**The cost of an answer** is counted beside its calls: the characters its tool results returned to the agent (`Toolbox.chars`: each
result's text and, where the server sends one, its second block of JSON, compact; `text_chars` is the text alone). This is what an agent's
context takes in to answer, and what a compaction is made of; `tape-file` ties by returning the whole notes in one call.

**The reasoning** is plain arithmetic any agent may do on numbers it holds: a place in metres from what a tool printed, and the
difference between two snapshots of a space (`diff_beliefs`: appeared, gone, moved past the larger of `MOVE_MIN_M` and three combined
doubts, state changed). An agent reads no truth: it holds `Question.args`, what its tools return and what it wrote itself."""
from __future__ import annotations

import json
import math
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any, Protocol

from families import MOVE_MIN_M, Question, grade
from families_perception import Log
from loci_stdio import Result
from worlds import World

MAX_CALLS, MAX_LOOKS = 4, 2

Tool = Callable[[dict], Awaitable[Result]]


class BudgetError(Exception):
    """An agent asked for more than the budget allows."""


class Toolbox:
    """The tools of one question, with its budget. `looks(tool, args)` says how many looks a call would show."""

    def __init__(self, tools: dict[str, Tool], looks: Callable[[str, dict], int] = lambda tool, args: 0):
        self.tools, self._looks, self.calls = tools, looks, 0
        self.chars = self.text_chars = 0                  # characters the results returned: all of them, and their text blocks alone
        self.trace: list[tuple[str, dict]] = []

    @property
    def left(self) -> int:
        return MAX_CALLS - self.calls

    async def call(self, tool: str, args: dict) -> Result:
        if self.calls >= MAX_CALLS:
            raise BudgetError(f"call {self.calls + 1}: a question gets at most {MAX_CALLS} tool calls")
        if self._looks(tool, args) > MAX_LOOKS:
            raise BudgetError(f"{tool} would show {self._looks(tool, args)} looks: at most {MAX_LOOKS} a call")
        if tool not in self.tools:
            raise KeyError(f"no tool {tool!r}: {sorted(self.tools)}")
        self.calls += 1
        self.trace.append((tool, args))
        result = await self.tools[tool](args)
        self.text_chars += len(result.text)
        self.chars += len(result.text) + (len(json.dumps(result.data, separators=(",", ":"), ensure_ascii=False)) if result.data else 0)
        return result


class Agent(Protocol):
    name: str

    def toolbox(self) -> Toolbox: ...

    async def answer(self, q: Question, tb: Toolbox) -> Any: ...


@dataclass(frozen=True)
class Outcome:
    question: Question
    answer: Any
    calls: int
    status: str                                 # answered | no_answer | over_budget
    correct: bool
    chars: int = 0                              # characters the tool results returned (see the module's text)
    text_chars: int = 0


async def run_questions(agent: Agent, log: Log, questions: list[Question]) -> list[Outcome]:
    """Ask every question with a fresh toolbox; an agent that runs over its budget has not answered."""
    out = []
    for q in questions:
        tb = agent.toolbox()
        try:
            answer = await agent.answer(q, tb)
            status = "answered" if answer is not None else "no_answer"
        except BudgetError:
            answer, status = None, "over_budget"
        out.append(Outcome(q, answer, tb.calls, status, grade(log, q, answer), tb.chars, tb.text_chars))
    return out


# --- arithmetic on numbers an agent holds -------------------------------------------------------------------------------------
def moment(text: str) -> float:
    """Seconds since the epoch of an ISO 8601 time as the headers show it (a time with no zone is UTC)."""
    stamp = datetime.fromisoformat(text.strip())
    return (stamp if stamp.tzinfo else stamp.replace(tzinfo=UTC)).timestamp()


def to_metres(world: World, position: dict) -> tuple[float, float]:
    """A position a tool printed (x, y in the map frame, or lat and lon) as metres in the world frame."""
    if "lat" in position:
        return world.from_wgs84(position["lat"], position["lon"])
    return position["x"], position["y"]


@dataclass(frozen=True)
class Belief:
    """What an agent holds about one thing in a space at a time: where (x, y), its doubt, its state, whether it is there and whether it
    took the thing for fixed (a wall, a rack, a door: such a thing is never "gone" or "moved", only missed or in another state)."""
    xy: tuple[float, float] | None
    sigma: float
    state: str | None
    present: bool = True
    fixed: bool = False


def diff_beliefs(before: dict[str, Belief], after: dict[str, Belief]) -> list[tuple[str, str]]:
    """The net difference of two snapshots of one space: (thing, kind) pairs, sorted."""
    out: list[tuple[str, str]] = []
    for ident in sorted({*before, *after}):
        a, b = before.get(ident), after.get(ident)
        was, now = a is not None and a.present, b is not None and b.present
        fixed = bool((a and a.fixed) or (b and b.fixed))
        if now and not was and not fixed:
            out.append((ident, "appeared"))
        elif was and not now and not fixed:
            out.append((ident, "gone"))
        elif was and now:
            if not fixed and a.xy and b.xy and math.dist(a.xy, b.xy) >= max(MOVE_MIN_M, 3 * math.hypot(a.sigma, b.sigma)):
                out.append((ident, "moved"))
            if a.state is not None and b.state is not None and a.state != b.state:
                out.append((ident, "state_changed"))
    return out
