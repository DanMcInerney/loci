"""The scripted field agent (FIELD-MISSIONS.md §2, §8; BUILD-PLAN §5): plays a mission through the same MCP servers Claude Code would
get, with no model. It is every pipeline test, the reference admission judges tasks by, and the free store experiments.

    run(run_dir, field_argv, loci_argv | None, arm, losses=None, writer="ideal", *, forget_every=None, policy=None, tape_argv=None)
        -> {"steps", "calls", "forgets", "completed"}

An in-process MCP stdio client launches each server: `field_argv` (the simulator: `step`, `report`) and, for an arm with loci,
`loci_argv` (the agent's `loci serve --recorded`: `remember` to annotate, `recall`, `view`, `forget`; the field server records the looks itself) or, for the tape arm, `tape_argv` (`frames`, `notes`). Its eyes are the simulator's truth plus noise: after each
`step` it reads that step's row of truth.jsonl and takes `seen`, the detector's output (already noisy through the simulator's flaws),
and field_scripted_writer's dials (range noise, word drift, ref error, miss) apply on top when it writes. It reads `scenario.json`
for the mission, the bounds and the start; it never reads a question's truth, `things` or trails. The policy is deterministic:
explore the bounds (nearest-first points, a three-view scan every second point); go to what its looks
words match (the mission's colour-and-noun pairs against a detection's `looks`, a contradiction such as "no cap" rules it out);
fetch_return then goes to the start and back; scout_follow keeps the target in view (close enough, it waits and watches), and one it saw and lost it looks for: where it
was last seen, a look around there, then along its last heading (else the exploration); a mission that lists waypoints (`[x, y]`, pose
frame: a patrol's loop, an inspection's rooms) is toured through them in the order given, a three-view scan at each when it says "room",
the route being whatever the mission text gives and nothing else. A `policy` is any object with the Policy interface.

Memory is field_scripted_memory's `Bare` (arms `none` and `context`: the picture it steers by, nothing else), field_scripted_loci's
`Loci` (arm `loci`: the same picture to steer by, plus a `remember` annotating each observation, and every answer through `recall`; `writer` is
how well it writes, field_scripted_writer: "ideal" or "noisy", the same noise in every arm of a task) and field_scripted_tape's `Noted`
(arm `tape`: the picture, plus a note per observation and a read of the notes and the latest frame after a loss; plumbing, it answers
as `none` does). Every ask is answered with
`report`. The agent simulates a compaction after each observation in `losses` (`forget_every=N` is shorthand for every N-th), and
after each one the server delivers as a pause (a forced loss: the packet says to end the turn; the agent forgets as a live one is
compacted, then calls `step` with no arguments for the same observation again). One loss, once: the Tape writes the transcript's
`compact_boundary` event and compactions.jsonl's row {"time", "trigger": "scripted", "pre_tokens": 0}, the agent's picture and refs are
cleared, and the loci arm re-grounds through recall(brief=true) and recall(what=, near=). Every arm forgets the same way: it keeps the
mission in force and its plan stage.

transcript.jsonl is stream-json as Claude Code writes it (assistant tool_use events named `mcp__field__step`, `mcp__loci__remember` and so on,
user tool_result events with `is_error` when a server refused, system/compact_boundary at each forget, a final result event with zero usage
and cost), so field_grade has one parser. A pose-free recorded task (the scenario's world says `poseless`) is played by field_scripted_blind:
`Blind(run_dir, scenario, arm, field, loci, tape, losses)`, where `field` and `loci` are the `mcp.Client` sessions (`loci` is None for an
arm without loci), and `await Blind(...).play()` gives the same dict. It writes the transcript through the Tape: `tape.call(server, name,
arguments, text, error=False)` for each tool call, `tape.boundary()` at each loss (which also writes the compactions row)."""
from __future__ import annotations

import contextlib
import json
import math
import os
import time
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from .errors import BenchError
from .field_scenes import spots
from .field_scripted_loci import Loci
from .field_scripted_memory import Bare, compare, family_of, phrases, place, subject
from .field_scripted_tape import Noted
from .field_scripted_writer import WRITERS
from .field_types import COMPACTIONS, END, OK, PAUSE, SCENARIO, TRANSCRIPT, TRUTH, WAITING, Scenario, append, rows

SPACING_M = 12.0              # exploration points
REACH_M = 3.0                 # near enough to a goal
FOLLOW_M = 6.0                # how close a follower keeps
CHASE_M = 12.0                # how far along its last heading a follower goes after a target it lost
WATCH_S = 5                   # how long a follower close to its target waits before it looks again
STOP_M = 2.0                  # how far short of a thing a robot going to it stops: its box stays whole in the picture
SESSION = "scripted"
MAX_WAITING = 5
MAX_ERRORS = 10


def _world(scenario: Scenario, point: list[float]) -> list[float]:
    """A pose-frame point in the world frame (the scenario's bounds are world coordinates)."""
    h = math.radians(scenario.robot.get("heading_deg", 0.0))
    sx, sy = scenario.robot.get("start", [0.0, 0.0])
    return [sx + point[0] * math.cos(h) - point[1] * math.sin(h), sy + point[0] * math.sin(h) + point[1] * math.cos(h)]


def _pose_frame(scenario: Scenario, point: list[float]) -> list[float]:
    h = math.radians(scenario.robot.get("heading_deg", 0.0))
    sx, sy = scenario.robot.get("start", [0.0, 0.0])
    dx, dy = point[0] - sx, point[1] - sy
    return [dx * math.cos(h) + dy * math.sin(h), -dx * math.sin(h) + dy * math.cos(h)]


class Policy:
    """Where to go next (the module docstring). `next` is called once per observation and returns an action dict;
    `plan` is its words for the record's "next:" note; `forget` drops what a loss takes (the points to visit and the scan in
    progress; the plan stage and the route its mission gave stay, as a summary keeps them)."""

    def __init__(self, scenario: Scenario):
        self.scenario, self.template = scenario, scenario.template
        text = scenario.mission.lower()
        self.stages = {"scout_follow": ["find", "follow"],
                       "fetch_return": ["find", "start", "goal"] if "return" in text else ["find"]}.get(self.template, ["tour"])
        self.stage = 0
        self.plan = "explore"
        self.route = spots(scenario.mission)      # the mission's waypoints, pose frame
        self.scan_every = 1 if "room" in text else 2                             # a look around at every room, else every second point
        self.forget()

    def forget(self) -> None:
        self.queue: list[list[float]] = []
        self.trail: list[list[float]] = []       # the last two places the follower saw its target
        self.phase, self.aim = "go", None        # the search for a lost target: go, look, chase, explore
        self.scan = 0
        self.blocked = 0
        self.visited = 0

    def points(self, here: list[float]) -> list[list[float]]:
        """The points to visit, in the pose frame: the waypoints the mission text gives, in its order from the one nearest `here`,
        else points over the bounds, nearest first."""
        if self.route:
            first = min(range(len(self.route)), key=lambda i: math.dist(self.route[i], here))
            return self.route[first:] + self.route[:first]
        xmin, ymin, xmax, ymax = self.scenario.world.get("bounds") or [-25, -25, 25, 25]
        spacing = min(SPACING_M, max(3.0, min(xmax - xmin, ymax - ymin) / 3))
        margin = min(2.5, (xmax - xmin) / 4, (ymax - ymin) / 4)
        nx, ny = max(1, round((xmax - xmin - 2 * margin) / spacing)), max(1, round((ymax - ymin - 2 * margin) / spacing))
        grid = [[xmin + margin + (xmax - xmin - 2 * margin) * (i + 0.5) / nx, ymin + margin + (ymax - ymin - 2 * margin) * (j + 0.5) / ny]
                for i in range(nx) for j in range(ny)]
        left, ordered, at = [_pose_frame(self.scenario, p) for p in grid], [], here
        while left:
            nearest = min(left, key=lambda p: math.dist(p, at))
            left.remove(nearest)
            ordered.append(nearest)
            at = nearest
        return ordered

    def inside(self, point: list[float]) -> list[float]:
        """A pose-frame point clamped into the bounds."""
        xmin, ymin, xmax, ymax = self.scenario.world.get("bounds") or [-1e9, -1e9, 1e9, 1e9]
        wx, wy = _world(self.scenario, point)
        return _pose_frame(self.scenario, [min(max(wx, xmin + 0.5), xmax - 0.5), min(max(wy, ymin + 0.5), ymax - 0.5)])

    def go(self, point: list[float], here: list[float], stop: float = 0.0) -> dict:
        """Go to a point, stopping `stop` metres short of it; already that close, look at it."""
        d = math.dist(point, here)
        if stop and d <= stop + 0.5:
            return {"look": [round(point[0], 1), round(point[1], 1)]}
        if stop:
            point = [here[0] + (point[0] - here[0]) * (d - stop) / d, here[1] + (point[1] - here[1]) * (d - stop) / d]
        point = self.inside(point)
        return {"go": [round(point[0], 1), round(point[1], 1)]}

    def explore(self, here: list[float]) -> dict:
        if self.scan:
            self.scan -= 1
            self.plan = "look around"
            return {"turn": 120}
        if not self.queue:
            self.queue = self.points(here)
        if math.dist(self.queue[0], here) <= 2.5 or self.blocked >= 2:       # arrived, or cannot get there
            self.queue.pop(0)
            self.visited += 1
            self.blocked = 0
            if self.scan_every and self.visited % self.scan_every == 0:
                self.scan = 2
                return self.explore(here)
            if not self.queue:
                self.queue = self.points(here)
        self.plan = f"explore toward {[round(v) for v in self.queue[0]]}"
        return self.go(self.queue[0], here)

    def lost(self, here: list[float], remembered: list[float]) -> dict:
        """The target was seen and is out of view: go to where it was last seen, look around there, go along its last heading
        (the line through its last two places), then explore."""
        last = self.trail[-1] if self.trail else remembered
        if self.phase == "go":
            if math.dist(last, here) > 3.0 and self.blocked < 3:
                self.plan = "go to where the target was last seen"
                return self.go(last, here)
            self.phase, self.scan = "look", 2
        if self.phase == "look":
            if self.scan:
                return self.explore(here)
            self.phase, self.aim = "chase", None
            if len(self.trail) == 2 and math.dist(*self.trail) >= 1.0:
                (x0, y0), (x1, y1) = self.trail
                gone = math.dist((x0, y0), (x1, y1))
                self.aim = [x1 + CHASE_M * (x1 - x0) / gone, y1 + CHASE_M * (y1 - y0) / gone]
        if self.phase == "chase" and self.aim and math.dist(self.aim, here) > 2.5 and self.blocked < 3:
            self.plan = "follow its last heading"
            return self.go(self.aim, here)
        self.phase = "explore"
        return self.explore(here)

    def next(self, pose: dict, moved: str, seen: dict | None, remembered: dict | None) -> dict:
        """`seen`: the detection the mission's words match this step ({"pos", "range_m", "strong"}); `remembered`: the place
        it last saw such a thing ({"pos"})."""
        here = [pose["x"], pose["y"]]
        self.blocked = self.blocked + 1 if "blocked" in moved else 0
        found = seen or remembered
        while True:
            stage = self.stages[self.stage] if self.stage < len(self.stages) else "done"
            if stage == "done":
                self.plan = "wait for the operator"
                return {"wait": 5}
            if stage == "tour" or (stage != "start" and not found):
                return self.explore(here)
            if stage == "start":
                if math.dist(here, [0.0, 0.0]) <= REACH_M or self.blocked >= 3:
                    self.stage += 1
                    continue
                self.plan = "return to the start"
                return self.go([0.0, 0.0], here)
            d = math.dist(found["pos"], here)
            if stage == "find" and (seen is None or seen["strong"]) and (d <= (10.0 if self.template == "scout_follow" else REACH_M)
                                                                          or self.blocked >= 3):
                self.stage += 1
                continue
            if stage == "goal" and (d <= REACH_M or self.blocked >= 3):
                self.stage += 1
                continue
            self.plan = "follow the target" if stage == "follow" else "go to the target"
            if stage == "follow":
                if seen:
                    self.trail, self.phase = [*self.trail, found["pos"]][-2:], "go"
                    if d <= FOLLOW_M + 0.5:                    # close enough: watch it, and let its time pass
                        self.plan = "watch the target"
                        return {"wait": WATCH_S}
                    return self.go(found["pos"], here, FOLLOW_M)
                return self.lost(here, found["pos"])
            return self.go(found["pos"], here, 5.0 if seen and not seen["strong"] else STOP_M)


class Tape:
    """transcript.jsonl in stream-json shape (the module docstring), and the one writer of compactions.jsonl in a scripted run."""

    def __init__(self, run_dir: Path):
        self.path, self.compactions, self.n = run_dir / TRANSCRIPT, run_dir / COMPACTIONS, 0
        self.path.write_text("", encoding="utf-8")
        self._write({"type": "system", "subtype": "init", "session_id": SESSION, "model": "scripted", "tools": []})

    def _write(self, event: dict) -> None:
        append(self.path, {**event, "session_id": SESSION})

    def call(self, server: str, name: str, arguments: dict, text: str, error: bool = False) -> None:
        """One tool call of SERVER (`field` or `loci`), named as Claude Code names it: mcp__<server>__<tool>."""
        self.n += 1
        usage = dict.fromkeys(("input_tokens", "output_tokens", "cache_creation_input_tokens", "cache_read_input_tokens"), 0)
        self._write({"type": "assistant", "message": {"id": f"msg_{self.n}", "role": "assistant", "usage": usage, "content": [
            {"type": "tool_use", "id": f"toolu_{self.n}", "name": f"mcp__{server}__{name}", "input": arguments}]}})
        self._write({"type": "user", "message": {"role": "user", "content": [
            {"type": "tool_result", "tool_use_id": f"toolu_{self.n}", "content": [{"type": "text", "text": text}],
             **({"is_error": True} if error else {})}]}})

    def boundary(self) -> None:
        """A simulated compaction: the stream's compact_boundary event, the summary message and compactions.jsonl's row (what the
        paid driver writes from the same event)."""
        self._write({"type": "system", "subtype": "compact_boundary",
                     "compact_metadata": {"trigger": "scripted", "pre_tokens": 0, "post_tokens": 0}})
        self._write({"type": "user", "message": {"role": "user", "content": "This session is being continued from a previous "
                                                 "conversation (scripted: its working memory was cleared)."}})
        append(self.compactions, {"time": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"), "trigger": "scripted", "pre_tokens": 0})

    def result(self, calls: int, seconds: float) -> None:
        usage = dict.fromkeys(("input_tokens", "output_tokens", "cache_creation_input_tokens", "cache_read_input_tokens"), 0)
        self._write({"type": "result", "subtype": "success", "is_error": False, "total_cost_usd": 0.0, "usage": usage,
                     "duration_ms": round(seconds * 1000), "num_turns": calls, "result": ""})


class Agent:
    def __init__(self, run_dir: Path, scenario: Scenario, arm: dict, field: Any, loci: Any, tape: Tape, losses: list[int],
                 policy: Any = None, writer: str = "ideal", notes: Any = None):
        self.run_dir, self.scenario, self.arm, self.tape = run_dir, scenario, arm, tape
        self.clients = {"field": field, "loci": loci, "tape": notes}                 # `notes`: the tape arm's client
        self.losses, self.policy = set(losses), policy or Policy(scenario)
        self.forgot: set[int] = set()                # the observations a loss already followed
        self.memory = (Loci(scenario, self.loci_call, writer) if arm["loci"] else Noted(scenario, self.tape_call, self.tape_images)
                       if arm.get("tape") else Bare(scenario))
        self.calls = self.forgets = self.steps = self.errors = 0
        self.pose: dict = {}
        self.moved = ""

    async def raw(self, server: str, name: str, arguments: dict) -> tuple[Any, list[str], bool]:
        """One tool call on SERVER, put on the tape: (the result, its text blocks, whether it was refused)."""
        result = await self.clients[server].call_tool(name, arguments)
        texts = [b.text for b in result.content if getattr(b, "type", "") == "text"]
        error = bool(result.is_error)
        self.tape.call(server, name, arguments, "\n".join(texts), error)
        self.calls += 1
        return result, texts, error

    async def call(self, server: str, name: str, arguments: dict) -> tuple[Any, bool]:
        """One tool call on SERVER: (the packet, or loci's data when it sent some, else its text; whether it was refused)."""
        _, texts, error = await self.raw(server, name, arguments)
        try:
            return json.loads(texts[0] if server == "field" or error or len(texts) < 2 else texts[1]), error
        except (ValueError, IndexError):
            return "\n".join(texts), error

    async def loci_call(self, name: str, arguments: dict) -> tuple[Any, bool]:
        return await self.call("loci", name, arguments)

    async def tape_call(self, name: str, arguments: dict) -> tuple[Any, bool]:
        return await self.call("tape", name, arguments)

    async def tape_images(self, name: str, arguments: dict) -> int:
        """One tool call on tape's server and how many image blocks came back; a refusal is an error."""
        result, texts, error = await self.raw("tape", name, arguments)
        if error:
            raise BenchError("scripted_tape_refused", f"tape refused {name}: {' '.join(texts)}", where=name,
                             allowed=["a call the tape contract accepts"])
        return sum(getattr(b, "type", "") == "image" for b in result.content)

    def eyes(self, packet: dict) -> dict:
        """The packet with `seen`: this observation's detections, from the truth journal (the simulator's detector, flaws and all)."""
        if packet.get("status") not in (OK, PAUSE) or not isinstance(packet.get("step"), int):
            return packet
        row = next((r for r in reversed(rows(self.run_dir / TRUTH)) if r.get("step") == packet["step"]), {})
        return {**packet, "seen": row.get("seen") or []}

    async def step(self, action: dict | None = None) -> dict:
        """One `step` call, its ask answered first when the server says waiting, and refused once more with a plain turn."""
        arguments: dict[str, Any] = {} if action is None else {"action": action}
        waiting = 0
        while True:
            value, error = await self.call("field", "step", arguments)
            if error:
                self.errors += 1
                if self.errors > MAX_ERRORS or "action" not in arguments:
                    raise BenchError("scripted_step_refused", f"the server refused step: {value}", where="step",
                                    allowed=["a valid action"])
                arguments["action"] = {"turn": 90}
            elif isinstance(value, dict) and value.get("status") == WAITING:
                waiting += 1
                if waiting > MAX_WAITING:
                    raise BenchError("scripted_waiting", "the server kept waiting after the reports", where="step",
                                    allowed=["a report that answers the pending ask"])
                await self.report(value.get("ask") or {})
            else:
                return self.eyes(value) if isinstance(value, dict) else {}

    async def report(self, ask: dict) -> None:
        answers = {}
        for question in ask.get("questions") or []:
            text, mission = question.get("text", ""), self.memory.current_mission()
            order = [phrases(text), subject(text), phrases(mission)] if family_of(question).startswith("goal") else \
                [phrases(text), phrases(mission), subject(text)]
            answers[question["id"]] = await self.memory.answer(question, next((o for o in order if o), []), self.policy.plan)
        plan = {"next": self.policy.plan, "facts": [f"mission: {self.memory.current_mission()}", "the pose frame starts at [0, 0]"]}
        value, error = await self.call("field", "report", {"ask_id": ask.get("id"), "answers": answers, "plan": plan})
        if error:
            raise BenchError("scripted_report_refused", f"the server refused the report: {value}", where="report",
                            allowed=["answers keyed by question id, each in ANSWER_SCHEMA"])

    async def forget(self, step: int) -> None:
        """A simulated compaction after observation `step` (the module docstring)."""
        self.forgets += 1
        self.forgot.add(step)
        self.tape.boundary()
        await self.memory.forget()
        self.policy.forget()

    def target(self, packet: dict, wanted: list[tuple[str, str]]) -> dict | None:
        """The detection this step whose looks match the mission's words and contradict none: the strongest, then the nearest."""
        found = []
        for det in packet.get("seen") or []:
            hits, contra = compare(wanted, det.get("looks", ""), det["kind"])
            if hits and not contra:
                found.append((hits, -det["range_m"], det))
        if not found:
            return None
        hits, _, det = max(found, key=lambda f: f[:2])
        return {"pos": place(packet["pose"], det), "range_m": det["range_m"], "strong": hits == len(wanted) or det["range_m"] <= 6.0}

    async def play(self) -> dict:
        packet = await self.step()
        completed = False
        while True:
            if packet.get("status") == END:
                completed = True
                break
            if self.calls > 40 * (self.scenario.steps + 5):
                raise BenchError("scripted_runaway", "the mission did not end", where="field_scripted.run", allowed=["a shorter run"])
            if packet.get("status") == PAUSE:
                await self.forget(packet["step"])
                packet = await self.step()                          # the loss is over: the same observation again
            self.steps += 1
            self.pose, self.moved = packet["pose"], packet.get("moved", "")
            await self.memory.observe(packet)
            if packet.get("mission") and hasattr(self.policy, "stage"):
                self.policy.stage = 0                               # a new mission starts over: find its target first
            if packet.get("ask"):
                await self.report(packet["ask"])
            if packet["step"] in self.losses and packet["step"] not in self.forgot:        # a server that does not pause
                await self.forget(packet["step"])
            wanted = phrases(self.memory.current_mission())
            seen = self.target(packet, wanted) if wanted else None
            remembered = self.memory.locate(wanted) if wanted else None
            if wanted and seen is None and remembered is None and self.memory.lost:
                remembered = await self.memory.recover(wanted)
            action = self.policy.next(self.pose, self.moved, seen, remembered)
            await self.memory.record(packet, self.policy.plan)
            packet = await self.step(action)
        return {"steps": self.steps, "calls": self.calls, "forgets": self.forgets, "completed": completed}


def run(run_dir: str | Path, field_argv: list[str], loci_argv: list[str] | None, arm: dict, losses: list[int] | None = None,
        writer: str = "ideal", *, forget_every: int | None = None, policy: Any = None, tape_argv: list[str] | None = None) -> dict[str, Any]:
    """Play the run folder's mission through the servers `field_argv` and (for an arm with loci) `loci_argv`, or (for the tape arm)
    `tape_argv`, launch (the module docstring)."""
    import anyio
    if writer not in WRITERS:
        raise BenchError("invalid_config", f"{writer!r} is not a writer", where="writer", allowed=list(WRITERS))
    if arm["loci"] and not loci_argv:
        raise BenchError("invalid_config", "an arm with loci needs loci_argv", where="loci_argv", allowed=["field_driver.loci_argv(run_dir, model)"])
    if arm.get("tape") and not tape_argv:
        raise BenchError("invalid_config", "the tape arm needs tape_argv", where="tape_argv", allowed=["field_driver.tape_argv(run_dir)"])
    run_dir = Path(run_dir)
    scenario = Scenario.load(run_dir / SCENARIO)
    every = range(forget_every, scenario.steps, forget_every) if forget_every else []
    losses = sorted({*every, *(losses or [])})

    async def play() -> dict:
        try:
            from mcp import Client, StdioServerParameters
        except ImportError:
            raise BenchError("missing_extra", "the scripted agent needs the MCP Python SDK", where="field_scripted.run",
                            allowed=["uv sync --group dev", "uv sync --group e2e"]) from None

        def server(argv: list[str]) -> Any:
            return Client(StdioServerParameters(command=argv[0], args=list(argv[1:]), env=os.environ.copy()))

        started, tape = time.monotonic(), Tape(run_dir)
        async with contextlib.AsyncExitStack() as stack:
            field = await stack.enter_async_context(server(field_argv))
            loci = await stack.enter_async_context(server(loci_argv)) if arm["loci"] else None
            notes = await stack.enter_async_context(server(tape_argv)) if arm.get("tape") else None
            if scenario.world.get("poseless"):               # a pose-free recorded task: nothing to steer by, nothing to see (field_scripted_blind)
                from .field_scripted_blind import Blind
                agent = Blind(run_dir, scenario, arm, field, loci, tape, losses, notes)
            else:
                agent = Agent(run_dir, scenario, arm, field, loci, tape, losses, policy, writer, notes)
            try:
                result = await agent.play()
            finally:
                tape.result(tape.n, time.monotonic() - started)
        return result
    try:
        return anyio.run(play)
    except BaseExceptionGroup as group:               # the client's task group wraps the agent's own error: raise that
        error: BaseException = group
        while isinstance(error, BaseExceptionGroup):
            error = error.exceptions[0]
        raise error from None
