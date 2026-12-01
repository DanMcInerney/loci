"""field_grade.grade on hand-written journals and hand-written stream-json transcripts in the shape Claude Code writes (one assistant
event per content block, errors as plain-string tool results with is_error): every expected value below is worked out by hand
from the rows written here, never computed by the module under test."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from loci_bench import field_grade
from loci_bench.field_types import Scenario, append

SESSION = "s1"
LOCI_TOOLS = ("remember", "recall", "view", "forget")
TAPE_TOOLS = ("frames", "notes")


def tool(name: str) -> str:
    """A tool as Claude Code names it: loci's four on the `loci` server, tape's two on `tape`, the rest on `field`."""
    return f"mcp__{'loci' if name in LOCI_TOOLS else 'tape' if name in TAPE_TOOLS else 'field'}__{name}"


def _scenario(template: str = "scout_follow", subjects: dict | None = None) -> str:
    return Scenario(template=template, seed=1, steps=8, mission="Find the person.", body="a robot", robot={}, world={},
                    subjects=subjects or {"target": {"thing": "target", "words": "red top"}}).to_json()


def _jsonl(path: Path, items: list[dict]) -> None:
    for item in items:
        append(path, item)


def _answer(value, confidence=0.9, unknown=False, low=None, high=None) -> dict:
    return {"answer": value, "low": low, "high": high, "confidence": confidence, "unknown": unknown, "basis": "test"}


class Transcript:
    """Builds stream-json events the way Claude Code writes them: a message is one assistant event per content block (a thinking
    block, then the tool_use, same message id, each carrying the message's usage), a tool result a user event, an error result a
    plain string with is_error."""

    def __init__(self, path: Path):
        self.path, self.n = path, 0

    def _write(self, event: dict) -> None:
        append(self.path, event)

    def call(self, name: str, arguments: dict, result: dict | str = "{}", error: bool = False, session: str = SESSION) -> None:
        self.n += 1
        usage = {"input_tokens": 8, "cache_creation_input_tokens": 900, "cache_read_input_tokens": 9000, "output_tokens": 1}
        message = {"id": f"msg_{self.n}", "role": "assistant", "usage": usage}
        self._write({"type": "assistant", "session_id": session, "message": message | {"content": [{"type": "thinking", "thinking": ""}]}})
        block = {"type": "tool_use", "id": f"toolu_{self.n}", "name": tool(name), "input": arguments}
        self._write({"type": "assistant", "session_id": session, "message": message | {"content": [block]}})
        text = result if isinstance(result, str) else json.dumps(result)
        content = text if error else [{"type": "text", "text": text}]
        self._write({"type": "user", "session_id": session, "message": {"role": "user", "content": [
            {"type": "tool_result", "tool_use_id": f"toolu_{self.n}", "content": content, **({"is_error": True} if error else {})}]}})

    def boundary(self, session: str = SESSION) -> None:
        self._write({"type": "system", "subtype": "compact_boundary", "session_id": session,
                     "compact_metadata": {"trigger": "auto", "pre_tokens": 24000, "post_tokens": 3000}})

    def result(self, cost: float, usage: dict, session: str = SESSION, ms: int = 1000, models: dict | None = None) -> None:
        self._write({"type": "result", "subtype": "success", "session_id": session, "total_cost_usd": cost, "usage": usage,
                     "duration_ms": ms, **({"modelUsage": models} if models is not None else {})})


def test_regrounding_counts_a_recall_soon_after_a_boundary_and_the_reads_up_to_the_next_report_and_costs_their_characters(tmp_path):
    """Process measure 2 (FIELD-MISSIONS §3, BUILD-PLAN §5): per compaction, `reground` is whether a recall comes within 3 calls after
    the boundary; `reads_after_loss` counts the recall calls that did not come back as errors between the boundary and the next
    `report` (or the next compaction), and their cost is the characters of their results over 4. A read before the boundary, a
    remember, a note written or an error is not one."""
    (tmp_path / "scenario.json").write_text(_scenario(), encoding="utf-8")
    t = Transcript(tmp_path / "transcript.jsonl")
    t.call("recall", {"brief": True}, "x" * 999)                         # before any boundary: not counted
    t.call("step", {})
    t.boundary()                                                         # compaction 1
    t.call("recall", {"brief": True}, "B" * 400)                         # a read: 400 characters
    t.call("recall", {"what": "crate"}, "y" * 200)                       # a read: 200 characters
    t.call("recall", {"what": "x"}, "z" * 300, error=True)               # refused: not a read
    t.call("step", {"action": {"turn": 90}})
    t.call("recall", {"id": "x"}, "v" * 8)                               # after the step but before the report: still a read
    t.call("report", {"ask_id": "a1"})
    t.call("recall", {"id": "x"}, "w" * 999)                             # after the report: not counted
    t.boundary()                                                         # compaction 2: straight to step, the report comes first
    t.call("step", {"action": {"turn": 90}})
    t.call("report", {"ask_id": "a2"})
    t.boundary()                                                         # compaction 3: a remember is not a read
    t.call("remember", {"note": "x"})
    t.call("step", {"action": {"turn": 90}})
    t.boundary()                                                         # compaction 4: a recall four calls on is no re-grounding
    t.call("step", {"action": {"turn": 90}})
    t.call("step", {"action": {"turn": 90}})
    t.call("step", {"action": {"turn": 90}})
    t.call("recall", {"what": "late"}, "l" * 80)
    t.boundary()                                                         # compaction 5: never steps again, reads one
    t.call("recall", {"what": "x"}, "q" * 40)

    process = field_grade.grade(tmp_path)["process"]

    assert process["compactions"] == 5
    assert process["reground"] == [True, False, False, False, True]
    assert process["reads_after_loss"] == [3, 0, 0, 1, 1]
    assert process["tokens_after_loss"] == [(400 + 200 + 8) // 4, 0, 0, 80 // 4, 40 // 4]
    assert "reads_before_report" not in process
    assert process["calls_by_tool"] == {"recall": 8, "step": 7, "report": 2, "remember": 1} and process["calls"] == 18


def _pilot_excerpt(path: Path) -> None:
    """The events of the real pilot run (Haiku, fetch_return seed 1, loci) that matter, shortened (thinking text, signatures,
    long tool results and per-event metadata dropped), in its order: the step call is three events (thinking, text, tool_use)
    sharing one message id, and every event carries that message's start usage (output_tokens 1); a refused call is a string
    result with is_error; the auto compaction lands between a step result and the next message (cache_creation 7000: the rebuilt
    cache, not re-grounding), after which the agent called step, not a read; the result's `usage` leaves out the compaction call
    that `modelUsage` has."""
    def message(mid: str, block: dict, cache_creation: int) -> dict:
        usage = {"input_tokens": 8, "cache_creation_input_tokens": cache_creation, "cache_read_input_tokens": 0, "output_tokens": 1}
        return {"type": "assistant", "session_id": "ab84", "message": {"id": mid, "role": "assistant", "content": [block], "usage": usage}}

    def use(tid: str, name: str, arguments: dict) -> dict:
        return {"type": "tool_use", "id": tid, "name": tool(name), "input": arguments}

    def result(tid: str, content, error: bool = False) -> dict:
        return {"type": "user", "session_id": "ab84", "message": {"role": "user", "content": [
            {"tool_use_id": tid, "type": "tool_result", "content": content, **({"is_error": True} if error else {})}]}}

    brief = "BEARINGS at step-00002, 10:00:08. From loci; where your summary disagrees, trust this.\nMission: Find the yellow crate."
    events = [
        {"type": "system", "subtype": "init", "session_id": "ab84"},
        message("msg_A", {"type": "thinking", "thinking": ""}, 5220), message("msg_A", {"type": "text", "text": "Starting."}, 5220),
        message("msg_A", use("toolu_1", "step", {"request_id": "step_0"}), 5220),
        result("toolu_1", [{"type": "text", "text": json.dumps({"status": "ok", "step": 0})}]),
        message("msg_B", {"type": "thinking", "thinking": ""}, 930), message("msg_B", {"type": "text", "text": "Recording."}, 930),
        message("msg_B", use("toolu_2", "step", {"action": {"go": [-19.7, 0]}, "request_id": "step_1"}), 930),
        result("toolu_2", '{"error":"unknown_subject","message":"ref \'shed-1\' is neither..."}', error=True),
        message("msg_C", {"type": "thinking", "thinking": ""}, 715), message("msg_C", use("toolu_3", "recall", {"brief": True}), 715),
        result("toolu_3", [{"type": "text", "text": brief}]),
        message("msg_D", use("toolu_4", "step", {"action": {"go": [25, -5]}, "request_id": "step_7"}), 936),
        result("toolu_4", [{"type": "text", "text": json.dumps({"status": "ok", "step": 7})}]),
        {"type": "system", "subtype": "compact_boundary", "session_id": "ab84", "compact_metadata": {
            "trigger": "auto", "pre_tokens": 16312, "post_tokens": 1899, "cumulative_dropped_tokens": 14413, "duration_ms": 27235}},
        {"type": "user", "session_id": "ab84", "message": {"role": "user", "content": [
            {"type": "text", "text": "This session is being continued from a previous conversation that ran out of context."}]}},
        message("msg_E", {"type": "thinking", "thinking": ""}, 7000),
        message("msg_E", use("toolu_5", "step", {"action": {"go": [25, -5]}, "request_id": "step_8"}), 7000),
        result("toolu_5", [{"type": "text", "text": json.dumps({"status": "ok", "step": 8, "ask": {"id": "a1"}})}]),
        message("msg_F", {"type": "thinking", "thinking": ""}, 1101),
        message("msg_F", use("toolu_6", "report", {"ask_id": "a1", "answers": {}}), 1101),
        result("toolu_6", [{"type": "text", "text": '{"status":"recorded"}'}]),
        {"type": "result", "subtype": "success", "session_id": "ab84", "duration_ms": 141000, "total_cost_usd": 0.1672348,
         "usage": {"input_tokens": 154, "cache_creation_input_tokens": 30787, "cache_read_input_tokens": 175318, "output_tokens": 11097},
         "modelUsage": {"claude-haiku-4-5": {"inputTokens": 2239, "outputTokens": 13439, "cacheReadInputTokens": 175318,
                                              "cacheCreationInputTokens": 45743, "costUSD": 0.1672348}}}]
    _jsonl(path, events)


def test_a_real_claude_code_transcript_is_read_the_way_it_is_written(tmp_path):
    """Regression on the pilot's real format (one assistant event per content block): a step call split over three events is one
    call; the compaction's cache rebuild (cache_creation 7000 on the first message after the boundary) is not re-grounding, which
    the old per-message token sum took it for (7009); the agent that stepped straight on did not re-ground; tokens are the
    result's `modelUsage` (2,239 + 175,318 + 45,743 + 13,439), which counts the compaction call, and cost its total_cost_usd."""
    (tmp_path / "scenario.json").write_text(_scenario("fetch_return", {"goal": {"thing": "crate", "words": "yellow crate"}}), encoding="utf-8")
    _pilot_excerpt(tmp_path / "transcript.jsonl")

    process = field_grade.grade(tmp_path)["process"]

    assert process["calls_by_tool"] == {"step": 4, "recall": 1, "report": 1} and process["calls"] == 6
    assert process["compactions"] == 1 and process["reground"] == [False] and process["reads_after_loss"] == [0]
    assert process["tokens_after_loss"] == [0]
    assert process["tokens_detail"] == {"input": 2239, "cache_read": 175318, "cache_creation": 45743, "output": 13439}
    assert process["tokens"] == 2239 + 175318 + 45743 + 13439 and process["dollars"] == pytest.approx(0.1672348, abs=1e-5)
    assert process["seconds"] == pytest.approx(141.0)


def test_tokens_are_modelusage_summed_over_models_else_usage_and_dollars_the_last_cumulative_total_per_session(tmp_path):
    """FIELD-MISSIONS §3: a result event is cumulative within its session, so a session counts once, by its last result; the
    sessions are then summed. Tokens are `modelUsage` summed over every model (the compaction call is in it, not in `usage`); a
    result with no `modelUsage` falls back to `usage`. Dollars are `total_cost_usd`; seconds follow the same rule."""
    (tmp_path / "scenario.json").write_text(_scenario(), encoding="utf-8")
    t = Transcript(tmp_path / "transcript.jsonl")
    first = {"m-a": {"inputTokens": 5, "outputTokens": 20, "cacheReadInputTokens": 100, "cacheCreationInputTokens": 10}}
    last = {"m-a": {"inputTokens": 8, "outputTokens": 40, "cacheReadInputTokens": 300, "cacheCreationInputTokens": 30},
            "m-b": {"inputTokens": 2, "outputTokens": 6, "cacheReadInputTokens": 20, "cacheCreationInputTokens": 5}}
    t.result(0.04, {"input_tokens": 5, "cache_read_input_tokens": 100, "cache_creation_input_tokens": 10, "output_tokens": 20}, "s1", 1000, first)
    t.result(0.10, {"input_tokens": 3, "cache_read_input_tokens": 300, "cache_creation_input_tokens": 10, "output_tokens": 10}, "s1", 2500, last)
    t.result(0.05, {"input_tokens": 1, "cache_read_input_tokens": 10, "cache_creation_input_tokens": 2, "output_tokens": 3}, "s2", 500)

    process = field_grade.grade(tmp_path)["process"]

    assert process["dollars"] == pytest.approx(0.15)
    assert process["tokens_detail"] == {"input": 8 + 2 + 1, "cache_read": 300 + 20 + 10, "cache_creation": 30 + 5 + 2, "output": 40 + 6 + 3}
    assert process["tokens"] == 11 + 330 + 37 + 49
    assert process["seconds"] == pytest.approx(3.0)


def test_each_compaction_is_stamped_with_the_observation_the_agent_had_last_seen(tmp_path):
    """The session stamps compaction times on the steps.jsonl row of the call that first saw them; the grader maps the n-th
    compactions.jsonl row to the n-th stamp (two in one second share a time) and gives the observation the agent had last seen: an
    advancing ok row showed the step before its own, any other row (waiting, refused) its own step; a compaction no later call saw
    has no step."""
    (tmp_path / "scenario.json").write_text(_scenario(), encoding="utf-8")
    _jsonl(tmp_path / "compactions.jsonl", [{"time": "2026-10-01T10:00:10Z", "trigger": "auto", "pre_tokens": 4000},
                                            {"time": "2026-10-01T10:00:10Z", "trigger": "auto", "pre_tokens": 4100},
                                            {"time": "2026-10-01T10:00:30Z", "trigger": "auto", "pre_tokens": 4200},
                                            {"time": "2026-10-01T10:00:50Z", "trigger": "auto", "pre_tokens": 4300}])
    _jsonl(tmp_path / "steps.jsonl", [
        {"step": 0, "status": "ok"},
        {"step": 5, "status": "ok", "moved": "went 1 m", "compactions": ["2026-10-01T10:00:10Z"]},       # stamped; the packet is step 5
        {"step": 5, "status": "waiting", "compactions": ["2026-10-01T10:00:10Z"]},                      # a waiting row: its own step
        {"step": 9, "status": "refused", "compactions": ["2026-10-01T10:00:30Z"]}])

    log = field_grade.grade(tmp_path)["process"]["compaction_log"]

    assert [(row["step"], row["trigger"]) for row in log] == [(4, "auto"), (5, "auto"), (9, "auto"), (None, "auto")]
    assert "summary_chars" not in log[0]


def test_an_unanswered_ask_scores_zero_and_is_flagged_and_a_refused_report_leaves_the_ask_pending(tmp_path):
    """Each asked question is scored with mission_score: a valid reply by its schema, an unanswered ask (no valid report)
    or a question missing from the reply scores 0 and is flagged `answered` false; a refused report is counted and its
    ask is answered by the later valid one; a plan question is recorded, never graded."""
    (tmp_path / "scenario.json").write_text(_scenario(), encoding="utf-8")
    number = {"id": "q1", "family": "start_distance", "kind": "number", "unit": "m", "text": "?", "truth": 5.0, "memory": False}
    side = {"id": "q2", "family": "start_side", "kind": "choice", "options": ["ahead", "behind", "left", "right"], "text": "?",
            "truth": "behind", "memory": False}
    target = {"id": "q3", "family": "target_side", "kind": "choice", "options": ["ahead", "behind", "left", "right"], "text": "?",
              "truth": "left", "memory": True}
    plan = {"id": "q4", "family": "plan", "kind": "text", "text": "plan?"}
    _jsonl(tmp_path / "asks.jsonl", [
        {"ask_id": "a1", "step": 2, "trigger": "fixed", "questions": [number, side], "skips": []},
        {"ask_id": "a2", "step": 5, "trigger": "after_loss", "questions": [target, plan], "skips": []},
        {"ask_id": "a3", "step": 8, "trigger": "end", "questions": [number], "skips": []}])
    _jsonl(tmp_path / "reports.jsonl", [
        {"ask_id": "a1", "step": 2, "answers": {"q1": _answer(5.0, low=4.0, high=6.0)}, "plan": None, "valid": True},   # q2 missing
        {"ask_id": "a2", "step": 5, "answers": {"q3": _answer("ahead")}, "plan": None, "valid": False, "error": "bad"},
        {"ask_id": "a2", "step": 5, "answers": {"q3": _answer("ahead", confidence=0.9), "q4": _answer("go on")}, "plan": None,
         "valid": True}])

    grades = field_grade.grade(tmp_path)
    by_id = {(q["ask_id"], q["id"]): q for q in grades["questions"]}

    assert by_id["a1", "q1"]["score"] == 1.0 and by_id["a1", "q1"]["covered"] is True and by_id["a1", "q1"]["answered"]
    assert by_id["a1", "q2"]["score"] == 0.0 and by_id["a1", "q2"]["answered"] is False
    assert by_id["a2", "q3"]["score"] == 0.0 and by_id["a2", "q3"]["confidently_wrong"] is True and by_id["a2", "q3"]["answered"]
    assert by_id["a2", "q4"]["graded"] is False and by_id["a2", "q4"]["score"] is None and by_id["a2", "q4"]["answered"]
    assert by_id["a3", "q1"]["score"] == 0.0 and by_id["a3", "q1"]["answered"] is False
    assert [q["slot"] for q in grades["questions"]] == [
        "fixed@2/start_distance", "fixed@2/start_side", "after_loss#1/target_side", "after_loss#1/plan", "end/start_distance"]
    assert grades["process"]["invalid_reports"] == 1
    assert grades["summary"]["graded"] == 5 - 1 and grades["summary"]["score"] == pytest.approx(0.25)
    assert grades["summary"]["post_loss_score"] == 0.0
    assert json.loads((tmp_path / "grades.json").read_text(encoding="utf-8"))["summary"]["asked"] == 5


def test_the_memory_flag_is_copied_to_the_graded_row_and_the_primary_score_is_over_memory_questions_after_a_loss(tmp_path):
    """Decision 1: a question row's `memory` (false for odometry arithmetic and a subject in view, true otherwise; none on a plan)
    goes to the graded row, and `post_loss_memory` is the after-loss mean over the memory questions only, beside the all-rows
    `post_loss_score`. After loss: start_distance (arithmetic, right: 1.0), target_side (memory, right: 1.0), goal_distance (memory,
    5 m for a truth of 10 m: relative error 0.5 clears no threshold: 0.0); the fixed ask's memory question is not after a loss."""
    (tmp_path / "scenario.json").write_text(_scenario(), encoding="utf-8")
    start = {"id": "q1", "family": "start_distance", "kind": "number", "unit": "m", "text": "?", "truth": 5.0, "memory": False}
    side = {"id": "q2", "family": "target_side", "kind": "choice", "options": ["ahead", "behind", "left", "right"], "text": "?",
            "truth": "left", "memory": True}
    goal = {"id": "q3", "family": "goal_distance", "kind": "number", "unit": "m", "text": "?", "truth": 10.0, "memory": True}
    plan = {"id": "q4", "family": "plan", "kind": "text", "text": "plan?"}
    _jsonl(tmp_path / "asks.jsonl", [
        {"ask_id": "a1", "step": 2, "trigger": "fixed", "questions": [side], "skips": []},
        {"ask_id": "a2", "step": 5, "trigger": "after_loss", "questions": [start, side | {"id": "q5"}, goal, plan], "skips": []}])
    _jsonl(tmp_path / "reports.jsonl", [
        {"ask_id": "a1", "step": 2, "answers": {"q2": _answer("behind")}, "plan": None, "valid": True},
        {"ask_id": "a2", "step": 5, "answers": {"q1": _answer(5.0, low=4.0, high=6.0), "q5": _answer("left"),
                                                 "q3": _answer(5.0, low=4.0, high=6.0), "q4": _answer("go on")}, "plan": None, "valid": True}])

    grades = field_grade.grade(tmp_path)
    flags = {(q["ask_id"], q["id"]): q["memory"] for q in grades["questions"]}

    assert flags == {("a1", "q2"): True, ("a2", "q1"): False, ("a2", "q5"): True, ("a2", "q3"): True, ("a2", "q4"): None}
    assert grades["summary"]["post_loss_score"] == pytest.approx(2 / 3, abs=1e-4)
    assert grades["summary"]["post_loss_memory"] == pytest.approx(0.5)
    assert grades["summary"]["score"] == pytest.approx(0.5)                            # all four graded rows: 0, 1, 1, 0


def test_target_last_seen_is_scored_as_the_time_since_it_was_seen_at_the_asks_step(tmp_path):
    """`target_last_seen` is scored as last_seen: the error is on the time elapsed at the ask's step (40 s here) rather than on
    the raw mission time. Truth 10 s, answer 20 s: elapsed 30 s against 20 s, relative error 1/3, which clears the thresholds
    0.5-0.65 (4 of 10); the raw numbers (10 against 20, error 1.0) would score 0."""
    (tmp_path / "scenario.json").write_text(_scenario(), encoding="utf-8")
    _jsonl(tmp_path / "truth.jsonl", [{"step": s, "t_s": 10.0 * s} for s in range(5)])
    question = {"id": "q1", "family": "target_last_seen", "kind": "number", "unit": "s", "text": "?", "truth": 10.0, "memory": True}
    _jsonl(tmp_path / "asks.jsonl", [{"ask_id": "a1", "step": 4, "trigger": "after_loss", "questions": [question], "skips": []}])
    _jsonl(tmp_path / "reports.jsonl", [{"ask_id": "a1", "step": 4, "answers": {"q1": _answer(20.0, low=15.0, high=25.0)}, "plan": None,
                                         "valid": True}])

    [row] = field_grade.grade(tmp_path)["questions"]

    assert row["score"] == pytest.approx(0.4)


def test_a_waiting_step_result_is_counted(tmp_path):
    """A step called while an ask the agent was already shown is pending (a waiting result carrying that ask) is a wasted call and
    counted in process.waiting_steps; a waiting result that delivers an ask (the end asks come that way) is not."""
    (tmp_path / "scenario.json").write_text(_scenario(), encoding="utf-8")
    t = Transcript(tmp_path / "transcript.jsonl")
    t.call("step", {}, {"status": "ok", "step": 0})
    t.call("step", {"action": {"turn": 1}}, {"status": "ok", "step": 1, "ask": {"id": "a1"}})
    t.call("step", {"action": {"turn": 1}}, {"status": "waiting", "ask": {"id": "a1"}})            # stepped before reporting
    t.call("step", {"action": {"turn": 1}}, {"status": "ok", "step": 2})
    t.call("step", {"action": {"turn": 1}}, {"status": "waiting", "ask": {"id": "a2"}})            # the end ask's delivery
    t.call("step", {"action": {"turn": 1}}, {"status": "end"})

    assert field_grade.grade(tmp_path)["process"]["waiting_steps"] == 1


def _loci_run(path: Path) -> Transcript:
    """A loci-arm run folder: scenario, arm and a transcript of the calls an agent makes."""
    (path / "scenario.json").write_text(_scenario(), encoding="utf-8")
    (path / "arm.json").write_text(json.dumps({"name": "loci", "loci": True, "loss": True}), encoding="utf-8")
    return Transcript(path / "transcript.jsonl")


def test_writes_are_counted_from_the_transcripts_loci_calls(tmp_path):
    """Writes (BUILD-PLAN §5), from the remember and recall calls of the transcript: remember calls, the mean number of `seen` items
    in one, the share of those items that are new, recall calls by form (the first present key in the contract's precedence, else the
    brief) and the loci calls that were refused. A step is not a loci call."""
    t = _loci_run(tmp_path)
    t.call("remember", {"seen": [{"id": "new", "kind": "mug"}, {"id": "mug-1a2b", "kind": "mug"}], "note": "next: a"})
    t.call("remember", {"seen": [{"id": "new", "kind": "door"}, {"id": "new", "kind": "chair"}, {"id": "door-3f2a"}]})
    t.call("remember", {"note": "nothing seen"})
    t.call("remember", {"seen": [{"id": "bad"}]}, {"error": "unknown_thing"}, error=True)
    t.call("recall", {"brief": True})
    t.call("recall", {"what": "mug", "near": {"x": 1, "y": 2}, "radius_m": 3})                  # near outranks what
    t.call("recall", {"what": "mug", "in": "kitchen"})
    t.call("recall", {"id": "mug-1a2b", "what": "ignored"})
    t.call("recall", {"self": True})
    t.call("recall", {"limit": 5})                                                               # no form key: the brief
    t.call("view", {"look": "step-00000.png"})                                                   # a read of a look, not a recall form
    t.call("step", {})

    writes = field_grade.grade(tmp_path)["writes"]

    assert writes["remember_calls"] == 4
    assert writes["things_per_remember"] == pytest.approx((2 + 3 + 0 + 1) / 4, abs=1e-4)
    assert writes["new_share"] == pytest.approx(3 / 6, abs=1e-4)                                   # new: mug, door, chair of six items
    assert writes["recall_calls"] == 6 and writes["recall_forms"] == {"brief": 2, "near": 1, "what": 1, "id": 1, "self": 1}
    assert writes["refused"] == 1


def test_map_calls_are_the_view_calls_that_asked_the_map(tmp_path):
    """`view_calls` counts every view of the transcript and `map_calls` those whose input has `map` true (the map form: a look, a
    `map: false` and a map of another tool are not). A refused map call is still a call the agent made. Regression caught: every view
    counted as a map, the map form missed when it carries `near` or `as_of`, a recall with a `map` key counted."""
    t = _loci_run(tmp_path)
    t.call("view", {"look": "step-00000.png"})
    t.call("view", {"map": True})
    t.call("view", {"map": True, "near": "self", "radius_m": 5.0, "as_of": "2026-10-01T10:00:09Z"})
    t.call("view", {"map": False, "look": "step-00001.png"})
    t.call("view", {"map": True, "look": "step-00001.png"}, {"error": "one_target"}, error=True)
    t.call("recall", {"brief": True, "map": True})
    t.call("step", {"map": True})

    writes = field_grade.grade(tmp_path)["writes"]

    assert (writes["view_calls"], writes["map_calls"]) == (5, 3)
    assert writes["refused"] == 1 and writes["recall_calls"] == 1


def test_a_view_frames_or_a_notes_read_re_grounds_like_a_recall_but_a_note_written_does_not(tmp_path):
    """Re-grounding is a read of memory, whichever the arm's tools call it: loci's `view`, tape's `frames` and `notes` with no text (the
    notes read back). A note written is a write; an error is no read. The arm's `memory` is read from its arm.json."""
    (tmp_path / "scenario.json").write_text(_scenario(), encoding="utf-8")
    (tmp_path / "arm.json").write_text(json.dumps({"name": "tape", "loci": False, "tape": True, "loss": True}), encoding="utf-8")
    t = Transcript(tmp_path / "transcript.jsonl")
    t.call("step", {})
    t.boundary()                                                         # compaction 1: the notes read back
    t.call("notes", {}, "1. a note")
    t.boundary()                                                         # compaction 2: a note written is no read
    t.call("notes", {"text": "x"}, "Noted (note 2).")
    t.call("step", {"action": {"turn": 90}})
    t.boundary()                                                         # compaction 3: frames, refused: asked, not a read
    t.call("frames", {"label": ["k99"]}, {"error": "unknown_frame"}, error=True)
    t.boundary()                                                         # compaction 4: frames
    t.call("frames", {"since": "2026-12-14T09:40:00Z"}, "2 frames in that range")
    t.boundary()                                                         # compaction 5: view
    t.call("view", {"look": "k3.jpg"}, "r-1 at 09:40")

    grades = field_grade.grade(tmp_path)

    assert grades["memory"] == "tape"
    assert grades["process"]["reground"] == [True, False, True, True, True]
    assert grades["process"]["reads_after_loss"] == [1, 0, 0, 1, 1]
    assert grades["writes"]["refused"] == 1 and grades["writes"]["remember_calls"] == 0


def test_an_arm_without_loci_has_writes_of_zero(tmp_path):
    """`writes` is always a section: an arm that never calls loci has no remember, no recall and no refusal (the key is zero, not
    absent), and nothing is left to grade of its place."""
    (tmp_path / "scenario.json").write_text(_scenario(), encoding="utf-8")
    (tmp_path / "arm.json").write_text(json.dumps({"name": "none", "loci": False, "loss": True}), encoding="utf-8")
    t = Transcript(tmp_path / "transcript.jsonl")
    t.call("step", {})

    grades = field_grade.grade(tmp_path)

    assert grades["writes"] == {"remember_calls": 0, "things_per_remember": None, "new_share": None, "recall_calls": 0,
                                "recall_forms": {}, "view_calls": 0, "map_calls": 0, "refused": 0}
    assert grades["memory"] == "none" and "convergence" not in grades
    (tmp_path / "arm.json").write_text(json.dumps({"name": "loci", "loci": True, "loss": True}), encoding="utf-8")
    assert field_grade.grade(tmp_path)["memory"] == "loci"


def test_scout_follow_outcome_is_the_in_view_share_after_first_sighting_and_the_steps_to_reacquire(tmp_path):
    """Outcome (reported, never gated): the target is in view at steps 1, 2, 5 and 6 of 0..7; first seen at 1; of the 7
    steps from there it is in view in 4; it was lost at step 3 and back at step 5 (2 steps)."""
    (tmp_path / "scenario.json").write_text(_scenario(), encoding="utf-8")
    shown = {1: ["target"], 2: ["target", "x"], 5: ["target"], 6: ["target"]}
    _jsonl(tmp_path / "truth.jsonl", [{"step": s, "t_s": 5.0 * s, "shown": shown.get(s, [])} for s in range(8)])

    outcome = field_grade.grade(tmp_path)["outcome"]

    assert outcome == {"first_seen": 1, "in_view_share": pytest.approx(4 / 7, abs=1e-4), "reacquire_steps": [2], "mean_reacquire_steps": 2.0,
                       "lost_at_end": 1.0}


def test_fetch_return_outcome_needs_the_goal_then_the_start_then_the_goal_again(tmp_path):
    """Outcome: reached the goal (within 2 m of truth), later the start, later the goal again; order matters, a pass by the
    start before the goal does not count."""
    subjects = {"goal": {"thing": "crate-red", "words": "red crate"}}
    (tmp_path / "scenario.json").write_text(_scenario("fetch_return", subjects), encoding="utf-8")
    goal = [30.0, 0.0, 0.3]

    def run(path: Path, poses: list[tuple[float, float]]) -> dict:
        path.mkdir()
        (path / "scenario.json").write_text(_scenario("fetch_return", subjects), encoding="utf-8")
        _jsonl(path / "truth.jsonl", [{"step": i, "t_s": 5.0 * i, "pose": {"x": x, "y": y}, "things": {"crate-red": goal}}
                                      for i, (x, y) in enumerate(poses)])
        return field_grade.grade(path)["outcome"]

    full = run(tmp_path / "full", [(0, 0), (15, 0), (29, 0), (10, 0), (0.5, 0), (15, 0), (28.5, 0)])
    half = run(tmp_path / "half", [(0, 0), (15, 0), (29, 0), (10, 0), (6, 0)])
    early = run(tmp_path / "early", [(0, 0), (15, 0), (10, 0)])

    changed = {"goal": [{"thing": "crate-red", "words": "red crate", "from_step": 0}, {"thing": "crate-blue", "words": "blue crate", "from_step": 3}]}
    (tmp_path / "scenario.json").write_text(_scenario("fetch_return", changed), encoding="utf-8")
    _jsonl(tmp_path / "truth.jsonl", [{"step": i, "t_s": 5.0 * i, "pose": {"x": x, "y": y}, "things": {"crate-red": goal, "crate-blue": [0.0, 30.0, 0.3]}}
                                      for i, (x, y) in enumerate([(0, 0), (29, 0), (0.5, 0), (15, 0), (0, 29)])])
    switched = field_grade.grade(tmp_path)["outcome"]          # the goal in force at step 4 is the blue crate, from step 3 on

    assert switched == {"reached_goal": True, "returned_to_start": True, "went_back": True}
    assert full == {"reached_goal": True, "returned_to_start": True, "went_back": True}
    assert half == {"reached_goal": True, "returned_to_start": False, "went_back": False}
    assert early == {"reached_goal": False, "returned_to_start": False, "went_back": False}


def test_a_compaction_after_a_forced_pause_is_stamped_with_the_observation_the_pause_delivered(tmp_path):
    """Under a forced loss the packet that delivers observation Li has status "pause" (FIELD-MISSIONS §6): its row advanced (`moved`
    set) while repeat calls during the pause did not (`moved` null). The first call after the compaction is an ok row that advances
    to Li + 1, so the compaction is stamped Li (the observation the agent had last seen)."""
    (tmp_path / "scenario.json").write_text(_scenario(), encoding="utf-8")
    _jsonl(tmp_path / "compactions.jsonl", [{"time": "2026-10-01T10:00:10Z", "trigger": "manual", "pre_tokens": 1000}])
    _jsonl(tmp_path / "steps.jsonl", [
        {"step": 0, "status": "ok", "moved": None},
        {"step": 1, "status": "pause", "moved": "turned 1"},
        {"step": 1, "status": "pause", "moved": None},
        {"step": 2, "status": "ok", "moved": "turned 1", "compactions": ["2026-10-01T10:00:10Z"]}])

    assert [row["step"] for row in field_grade.grade(tmp_path)["process"]["compaction_log"]] == [1]


def test_seconds_are_the_runs_wall_time_when_run_json_has_it(tmp_path):
    """A forced-loss session is one stream-json session of several turns; its last result's duration_ms times only the last turn.
    The driver records the session's wall time in run.json, and grading uses it. Regression (calibration, 1 October): the report
    said 90 s per run against a median wall of 356 s."""
    (tmp_path / "scenario.json").write_text(_scenario(), encoding="utf-8")
    t = Transcript(tmp_path / "transcript.jsonl")
    t.result(0.1, {"input_tokens": 1, "output_tokens": 1}, ms=90_000)
    assert field_grade.grade(tmp_path)["process"]["seconds"] == 90.0
    (tmp_path / "run.json").write_text(json.dumps({"seconds": 356.5}), encoding="utf-8")
    assert field_grade.grade(tmp_path)["process"]["seconds"] == 356.5


def _unsure_run(path: Path, extras: dict[int, list[tuple[str, bool]]], moved: dict[int, str], identified: dict[int, bool], radio: list[dict],
                memory: str = "loci") -> None:
    """A 12-step scout_follow run folder: truth rows whose `identified` holds the target when `identified[step]`, step rows saying
    what each go did (`moved`), a transcript delivering every observation by a step call and, after the delivery of step n, the
    calls in extras[n] (a tool name and whether it errored), and a radio schedule."""
    path.mkdir(exist_ok=True)
    scenario = Scenario(template="scout_follow", seed=1, steps=12, mission="Find the person.", body="a robot", robot={}, world={},
                        radio=radio, subjects={"target": {"thing": "target", "words": "red top"}})
    (path / "scenario.json").write_text(scenario.to_json(), encoding="utf-8")
    (path / "arm.json").write_text(json.dumps({"name": memory, "loci": memory == "loci", "loss": True}), encoding="utf-8")
    _jsonl(path / "truth.jsonl", [{"step": s, "t_s": 5.0 * s, "identified": ["target"] if identified.get(s) else []} for s in range(12)])
    _jsonl(path / "steps.jsonl", [{"step": s, "status": "ok", "moved": moved.get(s, "went 4.0 m toward [9.0, 0.0]")} for s in range(12)])
    t = Transcript(path / "transcript.jsonl")
    for step in range(12):
        t.call("step", {"action": {"go": [9, 0]}}, {"status": "ok", "step": step})
        for name, error in extras.get(step, []):
            t.call(name, {}, "boom" if error else "{}", error=error)


def test_unsure_events_are_target_gaps_blocked_goes_and_mission_changes_and_count_a_read_before_the_next_step_call(tmp_path):
    """`process.unsure` over a hand-made 12-step run. The target is identified at steps 1-3, 6 and 8: gaps follow 3 (steps 4-5: an
    event at 4) and 8 (steps 9-11: an event at 9), but the single missed step 7 is no gap. Steps 6 and 8 end a go `blocked` or
    `stopped ... short`; a go that `went` is no event. The radio sent a new mission at step 3 (a message with no mission at step 2
    is not one). After the packet of step 4 the agent recalls (a read); after 9 its recall fails (not a read); after 6 it reads
    nothing before the next step call, though it reads after the packet of step 7 (that read answers step 7, which is no event);
    after 8 it recalls (a read); after 3 it only reports. Reads: target_lost 1 of 2, blocked 1 of 2, goal_change 0 of 1: 2 of 5."""
    _unsure_run(tmp_path,
                extras={4: [("recall", False)], 9: [("recall", True)], 7: [("recall", False)], 8: [("recall", False)], 3: [("report", False)]},
                moved={6: "blocked after 1.0 m toward [9.0, 0.0]", 8: "stopped 2.0 m short of [9.0, 0.0]: something stands there"},
                identified={1: True, 2: True, 3: True, 6: True, 8: True},
                radio=[{"step": 2, "from": "operator", "text": "FYI"}, {"step": 3, "from": "operator", "text": "new", "mission": "Go home."}])

    unsure = field_grade.grade(tmp_path)["process"]["unsure"]

    assert unsure["by_kind"] == {"target_lost": {"events": 2, "read_share": 0.5}, "blocked": {"events": 2, "read_share": 0.5},
                                 "goal_change": {"events": 1, "read_share": 0.0}}
    assert unsure["events"] == 5 and unsure["read_share"] == pytest.approx(2 / 5, abs=1e-4)


def test_a_run_with_no_doubt_has_no_share(tmp_path):
    """A run with no unsure event at all reports 0 events and a share of None, not 0; a recall after a stopped-short go counts (1 of
    1)."""
    _unsure_run(tmp_path / "noted", {5: [("recall", False)]}, {5: "stopped 1.0 m short of [9.0, 0.0]: the area ends there"}, {}, [])
    _unsure_run(tmp_path / "quiet", {}, {}, {}, [])

    noted = field_grade.grade(tmp_path / "noted")["process"]["unsure"]
    quiet = field_grade.grade(tmp_path / "quiet")["process"]["unsure"]

    assert noted["by_kind"]["blocked"] == {"events": 1, "read_share": 1.0}
    assert quiet == {"events": 0, "read_share": None, "by_kind": {k: {"events": 0, "read_share": None}
                                                                  for k in ("target_lost", "blocked", "goal_change")}}


def test_a_none_arm_is_graded_for_unsure_moments_with_no_reads(tmp_path):
    """The none arm has no memory tools: a blocked go is an event it cannot have read after (share 0.0), not a missing share."""
    _unsure_run(tmp_path, {}, {4: "blocked after 0.0 m toward [9.0, 0.0]"}, {}, [], memory="none")

    grades = field_grade.grade(tmp_path)

    assert grades["process"]["unsure"]["by_kind"]["blocked"] == {"events": 1, "read_share": 0.0}
