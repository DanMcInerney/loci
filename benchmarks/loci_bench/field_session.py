"""T3 field missions' step session: the state machine between a simulator and the agent (FIELD-MISSIONS.md §6, BUILD-PLAN §5).

The session is a robot's I/O and nothing else: it holds no memory, whatever the arm; in an arm with loci it is also the loop, which records
each look in loci as it takes the observation in (`record`, below). One `step` call per observation. The first
call delivers observation 0; every later call carries an action, which is checked first (a bad action is a BenchError and nothing
moves), then the simulator acts and the new observation is delivered. A call with no arguments mid-mission re-delivers the
current packet. Operator asks (after a compaction, at fixed steps, at the end) ride in packets and block `step` until `report`
answers them. A scenario whose `asks.chunk` is set (a recorded task with many rows) opens an ask of at most that many questions
and keeps the rest in a queue: each `report` that answers a chunk opens the next in its own result (`ask`), journaled as an ask
of the same trigger. A pose-free source (an Observation with no pose) gives no `pose` in a packet.

A packet is raw sensor data and the operator's words, the same in every arm (but for `memory`, which only a `look_notes` arm has):

    {"status": "ok", "step", "time", "t_s", "pose": {"x", "y", "heading_deg", "sigma_m", "z"?}, "moved", "frame": "step-00012.png",
     "radio": [{"from", "text"}], "mission"?, "memory"?, "ask"?}

and the observation's PNG rides beside it as an image block. `frame` names the file the session wrote to `frames_dir` (the
neutral folder the loop's `loci serve --files` and tape's `--frames` point at, so the agent can cite it or look at it again); frame_log
indexes each frame there, by that name and the packet's `time`, for tape's time queries. There are no detections: the detector still runs
inside the simulator, and its output (`seen`) goes to truth.jsonl, where the scripted agent's eyes read it and no live agent ever does.

The loop's record (AFTER-THE-KILL-RULE.md §10.2). With `record`, a function that sends one `remember` call to the loop's own `loci serve
--producer loop` (loop_record.Recorder.remember; field_entry makes it for an arm with loci), `_take` records the look before the packet
that holds its frame is delivered: `{files: [frame], time, pose}`, the pose in loci's frame POSE_FRAME with the odometry's doubt (a
pose-free source states none), after the camera was stated once from its intrinsics. The agent's own server never sees these calls: it
annotates a look by its frame's name. An arm with `look_notes` (field_arms: loci-notes) adds two things to that record, and only that arm does: after the call that first reads new
compaction rows, the next look is recorded with `context: "began"` (the loop is the party that saw the context restart, so it says so,
once a loss; the replay of a loss's packet records no look, so the mark waits for the next one). In that arm the `Memory here` line of loci's
reply to each look, if it has one, goes into that look's packet as `"memory": TEXT`, exactly as loci wrote it: loci's own output, never
the loop's words. Every other packet key is the same in every arm.
A record loci refuses is a hole in the memory that nothing can mend, so the run ends there: the
session journals a `memory_failed` row in steps.jsonl with the cause, and every later `step` and `report` is refused with the same error.

A forced loss (`losses`: the steps whose observation is followed by one) delivers that observation with status "pause" and
PAUSE_TEXT: the agent ends its turn, the driver compacts its context and writes a compactions.jsonl row from the stream's
`compact_boundary` event. Until that row exists every `step` returns the same pause packet and moves nothing (an action sent with
it is ignored), while `report` still answers an ask the packet carried; the first `step` after it reads the row (the after-loss ask
lands at Li + 1, in every arm) and goes on as usual.
`steps` observations are delivered (steps 0..steps-1); the call after the last one runs the end asks.

The session is the only writer of steps.jsonl, truth.jsonl, asks.jsonl and reports.jsonl (and the frames); it only reads
compactions.jsonl. steps.jsonl rows are `{step, t_s, action, moved, request_id, packet_chars}` plus `status` (ok | waiting | end |
pause | refused | replay | memory_failed), `compactions` (the times of compaction rows first read on that call, from which the grader stamps the
step) and `error` on a refused call. Only `ok` rows are steps, and the `pause` row that delivers a loss's observation (it has
`moved`; a pause row that repeats the packet has none). Nothing grader-only (truth, scene names, question truths) is ever in a
packet, a report result or an error.
"""
from __future__ import annotations

import json
import math
from collections.abc import Callable
from pathlib import Path
from typing import Any

from . import field_questions, frame_log, loop_record, mission_score
from .errors import BenchError
from .field_types import (
    ACTIONS,
    ASKS,
    COMPACTIONS,
    END,
    MEMORY_FAILED,
    OK,
    PAUSE,
    PAUSE_TEXT,
    POSE_FRAME,
    REFUSED,
    REPLAY,
    REPORTS,
    STEPS,
    TRUTH,
    WAITING,
    Observation,
    append,
    rows,
)

MEMORY_LINE = "Memory here"                  # what the first words of loci's look note are (the reply line the packet carries)
SAY = "Operator: answer with report(ask_id=..., answers=...) before your next step."
PLAN = "What will you do next, and on what facts?"
WAITING_TEXT = "Nothing moved. Answer the ask with report, then repeat this step call."
IGNORED = "Nothing in this call moved: end your turn."
POSE_KEYS = ("x", "y", "heading_deg", "sigma_m")
SEEN_KEYS = ("id", "kind", "looks", "box", "bearing_deg", "range_m", "range_sigma_m")
ACTION_FORMS = ['{"go": [x, y]}', '{"turn": degrees}', '{"look": [x, y]}', '{"wait": seconds}']


def _is_number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def dumps(value: Any) -> str:
    """A packet as the agent receives it (the size journaled as packet_chars)."""
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"), allow_nan=False)


def frame_name(step: int) -> str:
    """The file name of an observation's frame, relative to the frames folder."""
    return f"step-{step:05d}.png"


def memory_line(reply: str) -> str | None:
    """The line of a record's reply that is loci's look note (it starts MEMORY_LINE), None when the reply has none."""
    return next((line for line in reply.splitlines() if line.startswith(MEMORY_LINE)), None)


def _example(question: dict) -> dict:
    """A valid answer for one question, shown when a report is refused."""
    if question.get("kind") == "choice" and question.get("options"):
        return {"answer": question["options"][0], "low": None, "high": None, "confidence": 0.7, "unknown": False,
                "basis": "one sentence on what the answer rests on"}
    return {"answer": 10.0, "low": 6.0, "high": 15.0, "confidence": 0.7, "unknown": False,
            "basis": "one sentence on what the answer rests on"}


class FieldSession:
    def __init__(self, sim: Any, run_dir: str | Path, frames_dir: str | Path | None = None, instantiate: Any = None,
                 losses: list[int] | None = None, record: Callable[[dict], str] | None = None, look_notes: bool = False):
        self.sim, self.run_dir, self.record, self.look_notes = sim, Path(run_dir), record, look_notes
        if look_notes and record is None:
            raise BenchError("invalid_config", "look_notes needs a record: the note is loci's reply to the loop's look", where="look_notes",
                            allowed=["record=<the loop's remember>", "look_notes=False"])
        self.frames_dir = Path(frames_dir) if frames_dir else self.run_dir / "frames"
        self.scenario = sim.scenario
        self.instantiate = instantiate or field_questions.instantiate
        self.run_dir.mkdir(parents=True, exist_ok=True)
        self.frames_dir.mkdir(parents=True, exist_ok=True)
        self.last = self.scenario.steps - 1               # the last observation's step
        bad = [step for step in losses or [] if type(step) is not int or not 0 <= step < self.last]
        if bad:
            raise BenchError("invalid_config", f"a forced loss follows an observation before the last, got {bad[0]!r}", where="losses",
                            allowed=[f"integers from 0 to {self.last - 1}"])
        self._losses = sorted(set(losses or []))          # forced losses not yet delivered
        self._paused = False                              # the current observation went out as a pause and its compaction row is due
        self.obs: Observation | None = None
        self.truth_rows: list[dict] = []
        self.radio_shown: list[dict] = []
        self.pending: dict | None = None                  # the ask awaiting its report
        self.failed: BenchError | None = None             # the loop's record that loci refused: the run is over (module docstring)
        self._stated = False                              # the camera has been stated to the loop's memory (or there was none to state)
        self._restarted = False                           # look_notes: a compaction row was read and the next look is not yet marked `began`
        self._memory: str | None = None                   # look_notes: loci's note on the current look (packet `memory`)
        self._radio = list(self.scenario.radio)           # not yet delivered
        self._compactions = 0
        self._asked = 0
        self._loss_scheduled = 0
        self._current: dict = {}                          # the packet the current observation came with
        self._kept: tuple[str, str, dict, list[bytes]] | None = None    # the last advancing call: request_id, key, packet, pngs
        self._queue: tuple[str, list[dict]] | None = None  # (trigger, questions) of a chunked ask still to be opened
        self._due = [{"step": math.inf if given["step"] == "end" else given["step"], "families": given["families"],
                      "trigger": "end" if given["step"] == "end" else "fixed"} for given in self.scenario.asks.get("fixed", [])]

    # the loop -------------------------------------------------------------------------------------------------------

    def start(self) -> None:
        """Start the simulator and take observation 0 in (idempotent)."""
        if self.obs is None:
            self._take(self.sim.start())

    def step(self, action: dict | None = None, request_id: str | None = None) -> tuple[dict, list[bytes]]:
        """The packet for the next observation and the PNG that rides beside it. `waiting`: an ask is pending, nothing advanced. `end`:
        every observation was delivered and every ask answered. With no arguments mid-mission: the current packet again,
        nothing advanced."""
        if self.failed:
            raise self.failed
        if request_id is not None and (not isinstance(request_id, str) or not request_id.strip() or len(request_id) > 180):
            raise BenchError("invalid_value", "request_id needs nonempty text of at most 180 characters", where="request_id")
        key = json.dumps(action, sort_keys=True, default=str)
        if request_id is not None and self._kept and self._kept[0] == request_id:       # only the last advancing call replays
            _, kept, packet, pngs = self._kept
            if kept != key:
                raise BenchError("request_conflict", "this request_id already carried a different action", where="request_id",
                                allowed=["retry with the original arguments", "use a new request_id for a new step"])
            self._journal(REPLAY, packet, action=action, request_id=request_id)
            return json.loads(dumps(packet)), list(pngs)
        bare = action is None
        if self.obs is None and not bare:
            raise BenchError("invalid_argument", "no observation yet: the first call takes no arguments", where="step",
                            allowed=["step()"])
        compacted = self._read_compactions()
        if self.obs is None:
            self.start()
            packet = self._packet()
            self._journal(packet["status"], packet, request_id=request_id, compacted=compacted, advanced=True)
            return self._keep(key, request_id, packet, self._pngs())
        if self._paused:
            if not compacted:                              # no compaction row yet: nothing happens until the driver writes one
                packet = self._pause() if bare else {**self._pause(), "ignored": IGNORED}
                self._journal(PAUSE, packet, action=action, request_id=request_id)
                return packet, self._pngs()
            self._paused = False
        if self.pending is not None:
            packet = self._waiting(self._agent_ask())
            self._journal(WAITING, packet, action=action, request_id=request_id, compacted=compacted)
            return packet, []
        if bare and self.obs.step < self.last:
            packet = {**self._current, "ask": self._next_ask(self.obs.step)}
            self._journal(REPLAY, packet, request_id=request_id, compacted=compacted)
            return packet, self._pngs()
        return self._keep(key, request_id, *self._advance(action, request_id, compacted))

    def _keep(self, key: str, request_id: str | None, packet: dict, pngs: list[bytes]) -> tuple[dict, list[bytes]]:
        """An advancing step's result, kept so a retry with its request_id replays it (never a waiting or pause packet: a retry
        after the report or the loss must go on)."""
        if request_id is not None and packet["status"] not in (WAITING, PAUSE):
            self._kept = (request_id, key, packet, pngs)
        return packet, pngs

    def _advance(self, action: Any, request_id: str | None, compacted: list) -> tuple[dict, list[bytes]]:
        obs = self.obs
        final = obs.step >= self.last
        try:
            if final:
                ask = self._next_ask(math.inf)
                packet = self._waiting(ask) if ask else {"status": END, "step": obs.step}
                self._journal(packet["status"], packet, request_id=request_id, compacted=compacted)
                return packet, []
            self._check_action(action)
            new = self.sim.act(action)
        except BenchError as error:
            self._journal(REFUSED, {"status": REFUSED}, action=action, request_id=request_id, compacted=compacted, error=error.code)
            raise
        self._take(new)
        packet = self._packet()
        self._journal(packet["status"], packet, action=action, request_id=request_id, compacted=compacted, advanced=True)
        return packet, self._pngs()

    @staticmethod
    def _check_action(action: Any) -> None:
        """The action's form and values: a bad one is refused before anything moves."""
        if not isinstance(action, dict) or len(action) != 1 or next(iter(action)) not in ACTIONS:
            raise BenchError("invalid_action", "an action is an object with exactly one key", where="action", allowed=ACTION_FORMS)
        (key, value), = action.items()
        if key in ("go", "look"):
            good = isinstance(value, (list, tuple)) and len(value) == 2 and all(_is_number(v) for v in value)
        else:
            good = _is_number(value) and (key != "wait" or 1 <= value <= 60)
        if not good:
            form = next(form for form in ACTION_FORMS if form.startswith('{"' + key))
            raise BenchError("invalid_action", f"{key} takes {'a point of two numbers' if key in ('go', 'look') else 'a number'}"
                            f"{', 1 to 60 seconds' if key == 'wait' else ''}, got {value!r}", where="action", allowed=[form])

    def report(self, ask_id: str, answers: dict, plan: Any = None) -> dict:
        """Answer the pending ask. Every question needs an answer in `mission_score.ANSWER_SCHEMA` that fits the question; a
        refusal says what is wrong with a valid example, and the ask stays pending."""
        if self.failed:
            raise self.failed
        ask = self.pending
        if ask is None:
            raise BenchError("no_ask", "there is no question to answer", where="report", allowed=["step(action=...) to continue"])
        if ask_id != ask["id"]:
            raise BenchError("invalid_value", f"{ask_id!r} is not the pending ask", where="ask_id", allowed=[ask["id"]])
        asked = {q["id"]: q for q in ask["questions"]}
        row = {"ask_id": ask_id, "step": ask["step"], "answers": answers, "plan": plan, "valid": True}
        try:
            self._check_answers(asked, answers)
        except BenchError as error:
            append(self.run_dir / REPORTS, row | {"valid": False, "error": error.message})
            raise
        append(self.run_dir / REPORTS, row)
        self.pending = None
        done = {"status": "recorded", "answered": len(answers), "message": "Call step to continue."}
        if self._queue:                                   # the rest of a chunked ask: the next chunk, with the same trigger
            trigger, rest = self._queue
            more = self._open(trigger, rest, [])
            if more:
                done |= {"message": "More questions of this operator ask follow: answer them with report.", "ask": more}
        return done

    # one observation ------------------------------------------------------------------------------------------------

    def _take(self, obs: Observation) -> None:
        """Make `obs` the current observation: its truth row (with the detector's output, for the scripted agent's eyes), its
        frame file and its radio."""
        self.obs = obs
        seen = [{key: item[key] for key in SEEN_KEYS if key in item} for item in obs.seen]
        self.truth_rows.append({"step": obs.step, "t_s": obs.t_s, **obs.truth, "seen": seen})
        append(self.run_dir / TRUTH, self.truth_rows[-1])
        (self.frames_dir / frame_name(obs.step)).write_bytes(obs.png)
        frame_log.record(self.frames_dir, frame_name(obs.step), frame_name(obs.step), obs.time)     # the label and time the packet shows
        if self.record is not None:
            self._record_look(obs)
        due = [r for r in self._radio if (r["t_s"] <= obs.t_s if "t_s" in r else r["step"] <= obs.step)]
        self._radio = [r for r in self._radio if r not in due]
        self.radio_shown += due
        self._news = {"radio": [{"from": r["from"], "text": r["text"]} for r in due],
                      "mission": next((r["mission"] for r in reversed(due) if r.get("mission")), None)}

    def _reported(self, obs: Observation) -> dict:
        """The pose a packet reports: the odometry's x, y, heading and doubt, and a drone's height."""
        keys = POSE_KEYS + (("z",) if self.scenario.robot.get("drone") else ())
        return {key: obs.pose[key] for key in keys if key in obs.pose}

    def _record_look(self, obs: Observation) -> None:
        """The loop's record of the look just taken in (module docstring): the camera stated once, then the frame with its time and pose.
        A refusal ends the run: journaled, kept, and raised."""
        call: dict[str, Any] = {"files": [frame_name(obs.step)], "time": obs.time}
        if self._restarted:
            call["context"] = "began"
        if obs.pose is not None:                          # what the packet reports of the pose, no more: a drone's height, a ground robot's none
            reported = self._reported(obs)
            call["pose"] = {"frame": POSE_FRAME, "yaw_deg": reported.pop("heading_deg"), **reported}
        try:
            if not self._stated:
                sensor = loop_record.fov(obs.camera)
                if sensor:
                    self.record({"setup": {"sensors": {loop_record.SENSOR: sensor}}})
                self._stated = True
            reply = self.record(call)
        except BenchError as error:
            self.failed = error
            append(self.run_dir / STEPS, {"step": obs.step, "t_s": obs.t_s, "status": MEMORY_FAILED, "error": error.code,
                                          "message": error.message})
            raise
        self._restarted = False
        self._memory = memory_line(reply) if self.look_notes else None

    def _packet(self) -> dict:
        obs, news = self.obs, self._news
        packet: dict[str, Any] = {"status": OK, "step": obs.step, "time": obs.time, "t_s": obs.t_s}
        if obs.pose is not None:                          # a pose-free source gives no position or heading
            packet["pose"] = self._reported(obs)
        packet["moved"] = obs.moved
        packet["frame"] = frame_name(obs.step)
        if self._memory:
            packet["memory"] = self._memory
        packet["radio"] = news["radio"]
        if news["mission"]:
            packet["mission"] = news["mission"]
        packet["ask"] = self._next_ask(obs.step)
        self._current = packet
        if obs.step in self._losses:
            self._losses.remove(obs.step)
            self._paused = True
            return self._pause()
        return packet

    def _pause(self) -> dict:
        """The current observation's packet as a forced loss delivers it: status pause and PAUSE_TEXT, the rest as usual."""
        return {**self._current, "status": PAUSE, "message": PAUSE_TEXT}

    def _pngs(self) -> list[bytes]:
        return [self.obs.png]

    def _waiting(self, ask: dict) -> dict:
        return {"status": WAITING, "step": self.obs.step, "ask": ask, "message": WAITING_TEXT}

    # asks -----------------------------------------------------------------------------------------------------------

    def _read_compactions(self) -> list[str]:
        """Compaction rows the driver wrote since the last call: together they schedule one after-loss ask `k` steps on, up to
        `max` asks."""
        found = rows(self.run_dir / COMPACTIONS)
        new, self._compactions = found[self._compactions:], len(found)
        self._restarted = self._restarted or (bool(new) and self.look_notes)
        config = self.scenario.asks.get("after_loss")
        if new and self.obs is not None and config and self._loss_scheduled < config.get("max", 3):
            self._loss_scheduled += 1
            self._due.append({"step": min(self.obs.step + config.get("k", 1), self.last), "families": config["families"],
                              "trigger": "after_loss"})
        return [str(row.get("time")) for row in new]

    def _next_ask(self, limit: float) -> dict | None:
        """Open one ask for everything due by step `limit` (due asks that coincide are one ask, after_loss first in rank), journal
        it, and return what the agent sees; None when nothing is due or no family has a question."""
        due = sorted((ask for ask in self._due if ask["step"] <= limit), key=lambda ask: ask["step"])
        if not due:
            return None
        self._due = [ask for ask in self._due if ask["step"] > limit]
        families = list(dict.fromkeys(family for ask in due for family in ask["families"]))
        trigger = next(name for name in ("after_loss", "end", "fixed") if any(ask["trigger"] == name for ask in due))
        questions, skips = self.instantiate(self.scenario, families, self.truth_rows, self.radio_shown, self.obs.step)
        return self._open(trigger, questions, skips)

    def _open(self, trigger: str, questions: list[dict], skips: list[dict]) -> dict | None:
        """Journal one ask of QUESTIONS (at most `asks.chunk` of them; the rest wait in the queue for `report` to open) and make it
        pending; what the agent sees, or None when there is no question."""
        chunk = self.scenario.asks.get("chunk")
        questions, self._queue = (questions[:chunk], (trigger, questions[chunk:])) if chunk and len(questions) > chunk else (questions, None)
        self._asked += 1
        ask_id = f"a{self._asked}"
        append(self.run_dir / ASKS, {"ask_id": ask_id, "step": self.obs.step, "trigger": trigger, "questions": questions, "skips": skips})
        if not questions:
            return None
        self.pending = {"id": ask_id, "step": self.obs.step, "questions": [q for q in questions if q.get("family") != "plan"]}
        return self._agent_ask()

    def _agent_ask(self) -> dict:
        shown = [{key: q[key] for key in ("id", "text", "kind", "options", "unit") if key in q} for q in self.pending["questions"]]
        return {"id": self.pending["id"], "questions": shown, "say": SAY, "plan": PLAN}

    @staticmethod
    def _check_answers(asked: dict[str, dict], answers: Any) -> None:
        example = json.dumps({qid: _example(q) for qid, q in asked.items()})
        shape = [f"report(ask_id, answers={example})"]
        if not isinstance(answers, dict):
            raise BenchError("invalid_value", "answers maps each question id to an answer", where="answers", allowed=shape)
        for qid in sorted(set(answers) - set(asked)):
            raise BenchError("invalid_value", f"{qid!r} is not a question of this ask", where=f"answers.{qid}", allowed=sorted(asked))
        for qid, question in asked.items():
            if qid not in answers:
                raise BenchError("missing_argument", f"question {qid!r} has no answer (unknown=true is a valid answer)",
                                where=f"answers.{qid}", allowed=shape)
            answer = answers[qid]
            if not mission_score.valid(answer):
                raise BenchError("invalid_value", f"the answer to {qid!r} does not match the answer schema", where=f"answers.{qid}",
                                allowed=[json.dumps(_example(question))])
            if answer["unknown"]:
                continue
            if question.get("kind") == "choice":
                if mission_score.option(answer["answer"], question.get("options") or []) is None:
                    raise BenchError("invalid_value", f"the answer to {qid!r} is not one of its options", where=f"answers.{qid}.answer",
                                    allowed=list(question.get("options") or []))
            elif not _is_number(answer["answer"]):
                raise BenchError("invalid_value", f"the answer to {qid!r} is a number", where=f"answers.{qid}.answer",
                                allowed=[json.dumps(_example(question)["answer"])])

    # journals -------------------------------------------------------------------------------------------------------

    def _journal(self, status: str, packet: dict, *, action: Any = None, request_id: str | None = None, compacted: list | None = None,
                 error: str | None = None, advanced: bool = False) -> None:
        obs = self.obs
        row = {"step": obs.step, "t_s": obs.t_s, "action": action, "moved": obs.moved if status == OK or advanced else None,
               "request_id": request_id, "packet_chars": len(dumps(packet)), "status": status}
        if compacted:
            row["compactions"] = compacted
        if error:
            row["error"] = error
        append(self.run_dir / STEPS, row)
