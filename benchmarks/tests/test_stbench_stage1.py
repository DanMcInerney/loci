"""The decisive run's scorer (benchmarks/analysis/stb_stage1.py) and the compaction reader it stands on (benchmarks/stbench/compaction.py), on
small fixtures written here: a fake Codex session log (the record shapes Codex 0.159 writes: `function_call`, `function_call_output` with
`input_image`, `token_usage_record`, `compacted`), a journal in the harness's shape, a summary, rows and a release's private files. Every
expected value is worked out by hand from the fixture, not read from the module under test."""
from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

import pytest

ANALYSIS = Path(__file__).resolve().parents[1] / "analysis" / "stb_stage1.py"
spec = importlib.util.spec_from_file_location("stb_stage1_under_test", ANALYSIS)
stage1 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(stage1)
compaction = sys.modules["compaction"]                 # the one stb_stage1 imported: its SESSIONS is what the fixtures redirect

T = "2026-12-14T09:40:00.0"
FILES_LEGEND = "r-1m5aaaaaaaaaaaaaaa at 2026-12-14T09:40:00Z.\nFiles: {name} (camera, image/jpeg, 4 B, shown).\nNo pose."
FILES = "Files: {name} (camera, image/jpeg, 4 B, shown), {other} (camera, image/jpeg, 4 B, only 2 images a call)."


# --- a fake Codex session log -----------------------------------------------------------------------------------------------------

class Session:
    """Writes the records of one Codex thread in the order Codex does: a request's usage, its tool call, the call's output."""

    def __init__(self):
        self.lines, self.n = [], 0

    def _add(self, kind: str, payload: dict) -> None:
        self.lines.append(json.dumps({"timestamp": "2026-10-19T07:56:09.331Z", "ordinal": len(self.lines), "type": kind, "payload": payload},
                                     separators=(",", ":")))     # compact, as Codex writes it

    def request(self, input_tokens: int) -> None:
        self._add("token_usage_record", {"usage": {"input_tokens": input_tokens, "output_tokens": 10}})

    def call(self, name: str, namespace: str, images: int = 1) -> None:
        self.n += 1
        self._add("response_item", {"type": "function_call", "name": name, "namespace": namespace, "arguments": "{}", "call_id": f"call_{self.n}"})
        output = [{"type": "input_text", "text": "Output:"}, *({"type": "input_image", "image_url": "data:image/jpeg;base64,AAAA"} for _ in range(images))]
        self._add("response_item", {"type": "function_call_output", "call_id": f"call_{self.n}", "output": output})

    def frame(self) -> None:
        self.call("next_frame", "mcp__stbench")

    def view(self) -> None:                                  # a memory tool's image: a second look, not a frame
        self.call("view", "mcp__loci")

    def compact(self) -> None:
        self._add("compacted", {"message": "", "replacement_history": []})

    def write(self, root: Path, thread: str) -> None:
        folder = root / "2026" / "10" / "19"
        folder.mkdir(parents=True, exist_ok=True)
        (folder / f"rollout-2026-10-19T03-56-05-{thread}.jsonl").write_text("\n".join(self.lines) + "\n", encoding="utf-8")


def session(compact_after: list[int], step: int, start: int = 1000, views_before: int = 0, restart: int = 300) -> Session:
    """Ten frames, a request before each, the prompt growing by STEP a request; the thread is compacted after each frame count in
    COMPACT_AFTER (its prompt then restarts at RESTART); VIEWS_BEFORE image outputs of a memory's `view` come before the first compaction."""
    s, size = Session(), start
    for k in range(10):
        s.request(size)
        s.frame()
        if k == 0:
            for _ in range(views_before):
                s.view()
        size += step
        if k + 1 in compact_after:
            s.compact()
            size = restart
    return s


# --- a run folder: journal, summary, rows -----------------------------------------------------------------------------------------

def call(tool: str, arguments: dict, result: str, error: bool = False) -> dict:
    return {"event": "memory_call", "server": "m", "tool": tool, "arguments": arguments, "error": error, "result": result}


def journal(thread: str, memory: dict | None, asks: dict[int, tuple[str, str, list[dict]]]) -> list[dict]:
    """Ten served frames; at frame k of ASKS an ask of one question (label, qid) followed by its memory calls and the answer."""
    events: list[dict] = [{"event": "run", "thread": thread, "memory": memory}]
    for k in range(10):
        served = {"event": "served", "kind": "frame", "k": k}
        if k in asks:
            served["ask"] = {"labels": {asks[k][0]: asks[k][1]}, "now_k": k}
        events.append(served)
        if k in asks:
            events += asks[k][2]
            events.append({"event": "call", "tool": "submit_answer", "arguments": {"label": asks[k][0]}, "error": False})
    return events


def write_run(root: Path, case: str, thread: str, events: list[dict], scores: dict[str, float], tokens: int, status: str = "complete",
              extra: dict | None = None) -> None:
    folder = root / "cases" / case
    folder.mkdir(parents=True)
    (folder / "codex.calls.jsonl").write_text("".join(json.dumps(e) + "\n" for e in events), encoding="utf-8")
    (folder / "codex.summary.json").write_text(json.dumps({"status": status, "tokens": {"in": tokens}, "run_s": 600.0, **(extra or {})}), encoding="utf-8")
    (folder / "rows.jsonl").write_text("".join(json.dumps({"qid": q, "family": "ego_mem", "scope": "memory", "score": s}) + "\n" for q, s in scores.items()),
                                       encoding="utf-8")


def release(root: Path, case: str) -> None:
    """One case of ten frames (k0 = 0) with two ego_mem questions whose evidence is frame 2, asked at frames 6 and 8."""
    private = root / "private" / case
    private.mkdir(parents=True)
    (private / "case.json").write_text(json.dumps({"k0": 0, "k1": 10}), encoding="utf-8")
    (private / "questions.jsonl").write_text("".join(json.dumps({"qid": q, "when": "during", "decision_k": k}) + "\n" for q, k in (("q1", 6), ("q2", 8))),
                                             encoding="utf-8")
    (private / "gold.jsonl").write_text("".join(json.dumps({"qid": q, "family": "ego_mem", "slice": "answerable", "evidence_k": [2]}) + "\n" for q in ("q1", "q2")),
                                        encoding="utf-8")


# --- the compaction reader ---------------------------------------------------------------------------------------------------------

@pytest.fixture
def sessions(tmp_path, monkeypatch):
    monkeypatch.setattr(compaction, "SESSIONS", tmp_path / "codex")
    return tmp_path / "codex"


def case_of(root: Path, thread: str) -> Path:
    folder = root / "case"
    folder.mkdir()
    (folder / "codex.calls.jsonl").write_text(json.dumps({"event": "run", "thread": thread}) + "\n", encoding="utf-8")
    return folder


def test_a_compaction_is_placed_by_the_frames_sent_and_not_by_the_images_a_memory_tool_returned(tmp_path, sessions):
    # Contract: a frame is the image of a `next_frame` output. Five frames, two `view` images, then a compaction: it is at 5. Regression
    # caught (review B2): counting every `input_image`, which put it at 7 and made a question the arm really lost look kept.
    thread = "01a15329-1a23-71f1-a7c9-87bddffe5332"
    session([5], step=100, views_before=2).write(sessions, thread)
    assert compaction.compactions(case_of(tmp_path, thread)) == [5]


def test_the_compactions_of_a_run_with_no_second_look_are_where_every_image_would_put_them(tmp_path, sessions):
    thread = "01a15329-1a23-71f1-a7c9-87bddffe5333"
    session([3, 7], step=100).write(sessions, thread)
    assert compaction.compactions(case_of(tmp_path, thread)) == [3, 7]


def test_the_context_added_a_frame_is_the_prompts_growth_inside_its_stretches_over_the_frames_served(tmp_path, sessions):
    # Contract (round 2's 1.2): sizes 1000, 1100, ..., 1400 before the compaction (growth 400), then 300, ..., 700 (growth 400): 800 over
    # the ten frames served. The restart is not growth.
    thread = "01a15329-1a23-71f1-a7c9-87bddffe5334"
    session([5], step=100).write(sessions, thread)
    assert compaction.context_growth(case_of(tmp_path, thread)) == (800, 10)


def test_a_case_with_no_session_log_has_no_compactions_and_no_growth(tmp_path, sessions):
    folder = case_of(tmp_path, "01a15329-1a23-71f1-a7c9-87bddffe5335")
    assert compaction.compactions(folder) == [] and compaction.context_growth(folder) is None


def claude_case(root: Path) -> Path:
    """A Claude Code case: one exec record whose stream-json events are, in order, a frame (prompt 1000), a frame (1100), a `view` of
    loci with an image (1200, its assistant message streamed twice), a `compact_boundary`, a frame (400), and a last request (600)."""
    def ask(mid, size, tool, tid):
        return {"type": "assistant", "message": {"id": mid, "usage": {"input_tokens": size - 100, "cache_read_input_tokens": 100,
                                                                      "cache_creation_input_tokens": 0},
                                                 "content": [{"type": "tool_use", "id": tid, "name": tool}]}}

    def shown(tid):
        return {"type": "user", "message": {"content": [{"type": "tool_result", "tool_use_id": tid,
                                                         "content": [{"type": "text", "text": "k"}, {"type": "image", "source": {}}]}]}}
    frame, view = "mcp__stbench__next_frame", "mcp__loci__view"
    events = [ask("m1", 1000, frame, "t1"), shown("t1"), ask("m2", 1100, frame, "t2"), shown("t2"),
              ask("m3", 1200, view, "v1"), ask("m3", 1200, view, "v1"), shown("v1"),
              {"type": "system", "subtype": "compact_boundary"},
              ask("m4", 400, frame, "t3"), shown("t3"), {"type": "assistant", "message": {"id": "m5", "usage": {"input_tokens": 600}}}]
    folder = root / "claude-case"
    folder.mkdir()
    (folder / "claude.calls.jsonl").write_text(json.dumps({"event": "run", "provider": "claude"}) + "\n"
                                               + json.dumps({"i": 0, "kind": "start", "events": events}) + "\n", encoding="utf-8")
    return folder


def test_a_claude_code_case_is_compacted_where_its_stream_shows_a_compact_boundary_counted_in_frames_not_memory_images(tmp_path, sessions):
    # Contract: for Claude Code the compactions are the exec streams' `compact_boundary` events, placed by the `next_frame` images before
    # them. Two frames and a `view` image, then the boundary: it is at 2. Regression caught: reading only Codex's session logs gave a
    # Claude run no compactions, so no question of it ever counted as lost.
    assert compaction.compactions(claude_case(tmp_path)) == [2]


def test_a_claude_code_cases_context_growth_is_its_prompts_growth_inside_its_stretches_each_message_once(tmp_path, sessions):
    # Prompts 1000, 1100, 1200 (the twice-streamed message once) before the boundary: growth 200; then 400, 600: growth 200. 400 over
    # the three frames served.
    assert compaction.context_growth(claude_case(tmp_path)) == (400, 3)


# --- the scorer --------------------------------------------------------------------------------------------------------------------

LOCI = {"name": "loci", "serve": ["py", "-m", "loci.cli", "serve", "{store}", "--files", "{store}-frames"], "sense": ["py", "feed", "{store}-frames"]}
OLD_LOCI = {"name": "loci", "serve": ["py", "-m", "loci.cli", "serve", "{store}"], "sense": None}
TAPE = {"name": "tape", "serve": ["py", "-m", "loci_bench.tape", "serve", "{store}"], "sense": ["py", "feed", "{store}-frames"]}
LATEST = "10 frames kept, k0 at 2026-12-14T09:40:00.0 to k9 at 2026-12-14T09:41:00.0. The latest: k8 at 2026-12-14T09:40:50.0; k9 at 2026-12-14T09:41:00.0."
SHOWN_OLD = "2 frames in that range:\n- k1 at 2026-12-14T09:40:10.0\n- k2 at 2026-12-14T09:40:20.0\nShown: k1 at 2026-12-14T09:40:10.0; k2 at 2026-12-14T09:40:20.0."
REFUSED = json.dumps({"error": "unknown_field", "message": "x", "where": "seen[0]", "allowed": []})


def remembers(count: int, refused: int, tool: str = "remember", arguments: dict | None = None) -> list[dict]:
    return [call(tool, arguments or {"note": "x"}, REFUSED if n < refused else "ok", error=False) for n in range(count)]


@pytest.fixture
def experiment(tmp_path, sessions):
    """Two cases and four arms. Case c1 is finished by every arm; c2 by none only (v0 ended, loci and tape have no folder), so it is dropped.

    none (the reference) is compacted after 5 frames, so both questions (evidence frame 2, asked at 6 and 8) are lost to it; so are they
    to loci (5, with two `view` images before it that an every-image count would place at 7) and to tape (5 and 8). loci looks again at
    k1 for q1 and at k7 for q2, only the first of which is at or before the evidence; tape asks only for its latest frames, which are
    k8 and k9. Scores: none 0.2, 0.4; v0 0.1, 0.3; loci 0.7, 0.5; tape 0.4, 0.4.
    """
    data = tmp_path / "release"
    release(data, "c1")
    release(data, "c2")
    arms = {}
    plan = {  # arm: (compact after, step, views before, memory, asks, scores, input tokens, writes, tool)
        "none": ([5], 100, 0, None, {6: ("Q1", "q1", []), 8: ("Q2", "q2", [])}, {"q1": 0.2, "q2": 0.4}, 1_000_000, []),
        "v0": ([5], 100, 0, OLD_LOCI, {6: ("Q1", "q1", []), 8: ("Q2", "q2", [])}, {"q1": 0.1, "q2": 0.3}, 1_500_000, remembers(10, 1)),
        "loci": ([5], 150, 2, LOCI, {6: ("Q1", "q1", [call("view", {"look": "k1.jpg"}, FILES_LEGEND.format(name="k1.jpg"))]),
                                     8: ("Q2", "q2", [call("view", {"look": "r-x"}, FILES_LEGEND.format(name="k7.jpg"))])},
                 {"q1": 0.7, "q2": 0.5}, 1_200_000, remembers(10, 0)),
        "tape": ([5, 8], 100, 0, TAPE, {6: ("Q1", "q1", [call("frames", {}, LATEST)]), 8: ("Q2", "q2", [call("frames", {}, LATEST)])},
                 {"q1": 0.4, "q2": 0.4}, 1_800_000, remembers(10, 2, "notes", {"text": "a note"})),
    }
    for number, (arm, (compact_after, step, views, memory, asks, scores, tokens, writes)) in enumerate(plan.items()):
        thread = f"01a15329-1a23-71f1-a7c9-87bddffe53{number:02d}"
        session(compact_after, step, views_before=views).write(sessions, thread)
        run = tmp_path / "runs" / arm
        events = journal(thread, memory, asks)
        write_run(run, "c1", thread, events + writes, scores, tokens)
        arms[arm] = [run]
    write_run(arms["none"][0], "c2", "01a15329-1a23-71f1-a7c9-87bddffe5399", journal("01a15329-1a23-71f1-a7c9-87bddffe5399", None, {}), {"q1": 0.0}, 1)
    write_run(arms["v0"][0], "c2", "01a15329-1a23-71f1-a7c9-87bddffe5398", [], {}, 1, status="ended: transport", extra={"exec_failure_message": "usage limit"})
    return data, arms


def analysed(experiment):
    data, arms = experiment
    return stage1.analyse(data, ["c1", "c2"], arms, "none")


def test_a_dropped_case_is_listed_with_each_arms_status_or_error(experiment):
    # Contract (round 2 4.4): no case is dropped without its reason. Regression caught: a list of names only.
    result = analysed(experiment)
    assert result["kept"] == ["c1"]
    assert result["dropped"] == {"c2": {"none": "complete", "v0": "ended: transport (usage limit)", "loci": "no case folder", "tape": "no case folder"}}
    lines = stage1.report(result, list(experiment[1]), [])
    assert "  dropped c2: none complete; v0 ended: transport (usage limit); loci no case folder; tape no case folder" in lines


def test_each_arms_own_compactions_decide_which_answers_lost_their_evidence(experiment):
    # q1 (evidence 2, asked at 6) and q2 (asked at 8): none compacted at 5, so both are in the fixed set. loci's compaction is at 5 although
    # two view images came before it; tape's are 5 and 8; all of them lie in (2, asked].
    questions = analysed(experiment)["questions"]
    assert [(q["qid"], q["none"]["lost"], q["loci"]["lost"], q["tape"]["lost"]) for q in questions] == [("q1", True, True, True), ("q2", True, True, True)]
    assert [q["loci"]["score"] for q in questions] == [0.7, 0.5]


def test_a_second_look_counts_only_if_it_showed_a_frame_at_or_before_the_questions_last_evidence_frame(experiment):
    # loci: q1's view showed k1 (before the evidence, frame 2): counts; q2's showed k7: does not. tape's `frames` with no arguments showed
    # k8 and k9 (its lead names k0, which it did not show): neither question counts. Regression caught (review S7): any view or frames call.
    questions = analysed(experiment)["questions"]
    assert [q["loci"]["relook"] for q in questions] == [True, False]
    assert [q["tape"]["relook"] for q in questions] == [False, False]
    assert not any(q["none"]["relook"] or q["v0"]["relook"] for q in questions)


def test_the_context_added_a_frame_is_worked_per_arm_from_the_session_log(experiment):
    # none: sizes 1000..1400 then 300..700, steps of 100: growth 400 + 400 over 10 frames = 80 a frame. loci grows 150 a request: 600 + 600
    # = 120 a frame, 1.5x none. (`views_before` adds image outputs, not requests.)
    per = analysed(experiment)["per_case"]
    assert per["none"]["c1"]["context_a_frame"] == 80 and per["loci"]["c1"]["context_a_frame"] == 120
    assert stage1.arm_rows(analysed(experiment), ["none", "loci"])["loci"]["context_ratio"] == pytest.approx(1.5)


def test_the_verdicts_say_each_rule_with_its_numbers(experiment):
    # Hand-worked: fixed set per case none 0.3, v0 0.2, loci 0.6, tape 0.4 (loci - tape +0.2); compactions a case none 1, v0 1, loci 1,
    # tape 2 (tape 2.0x: a kill); loci's input tokens 1.2M against tape's 1.8M and compactions 1 against 2: the kill rule passes. Second
    # looks before the answers an arm lost: loci 1/2 (50%), tape 0/2. Refusals: v0 1/10 = 10%, loci 0%, tape 2/10 = 20% (+10 points).
    result = analysed(experiment)
    found = stage1.verdicts(result, list(experiment[1]), "v0")
    by = lambda start, arm: next(v for v in found if v["rule"].startswith(start) and v["arm"] == arm)
    assert by("kill rule", "loci")["verdict"] == "PASS" and "+0.200" in by("kill rule", "loci")["detail"]
    assert by("compactions", "tape")["verdict"] == "KILL" and "2.00x none" in by("compactions", "tape")["detail"]
    assert by("compactions", "loci")["verdict"] == "PASS" and by("compactions", "none")["verdict"] == "n/a"
    assert by("a second look", "loci")["verdict"] == "PASS" and by("a second look", "loci")["detail"] == "1/2 (50%)"
    assert by("a second look", "tape")["verdict"] == "FAIL" and by("a second look", "tape")["detail"] == "0/2 (0%)"
    assert by("a second look", "v0")["detail"] == "no second-look tool" and by("a second look", "none")["verdict"] == "n/a"
    assert by("refused writes", "loci")["verdict"] == "PASS" and by("refused writes", "tape")["verdict"] == "FAIL"
    assert "20.0%" in by("refused writes", "tape")["detail"] and "+10.0 points" in by("refused writes", "tape")["detail"]
    assert by("refused writes", "v0")["detail"] == "the baseline"
    assert by("context added", "loci")["verdict"] == "FAIL" and "1.500x none" in by("context added", "loci")["detail"]


def test_the_kill_rule_names_every_part_that_fails(experiment, tmp_path):
    # loci wins on the fixed set but costs more input tokens and compacts more than tape: both parts are named, and the gain is not what fails.
    data, arms = experiment
    summary = arms["loci"][0] / "cases" / "c1" / "codex.summary.json"
    info = json.loads(summary.read_text(encoding="utf-8"))
    summary.write_text(json.dumps({**info, "tokens": {"in": 2_500_000}}), encoding="utf-8")
    (arms["tape"][0] / "cases" / "c1" / "codex.summary.json").write_text(json.dumps({**info, "tokens": {"in": 1_800_000}}), encoding="utf-8")
    result = stage1.analyse(data, ["c1"], arms, "none")
    rule = next(v for v in stage1.verdicts(result, list(arms), "v0") if v["rule"].startswith("kill rule"))
    assert rule["verdict"] == "FAIL" and "costs more input tokens a case (2.50M against 1.80M)" in rule["detail"]
    assert "does not beat tape" not in rule["detail"] and "compacts more" not in rule["detail"]


def test_the_report_prints_the_verdict_lines_after_the_process_lines(experiment):
    result = analysed(experiment)
    lines = stage1.report(result, list(experiment[1]), [("loci", "tape")])
    at = lines.index("VERDICTS (LEDGER-AND-MENTAL-MAP.md section 7)")
    assert any(line.startswith("  none ") and "context added a frame 80" in line for line in lines[:at])
    assert any("[PASS] kill rule" in line for line in lines[at:]) and any("[KILL] compactions a case <= 1.5x none (kill above 1.6x) - tape" in line for line in lines[at:])
    assert len(result["verdicts"]) == len(lines) - at - 1


def synthetic(fixed: float = 0.0, free: float = 0.0, compactions: tuple[float, float] = (4.0, 4.0), tokens: tuple[float, float] = (2.0e6, 2.0e6)) -> dict:
    """A scored experiment of two cases and arms none, loci and tape, built straight from the numbers a rule reads. Each case has a question the
    reference lost (the fixed set) and one it did not (a memory question outside it); tape scores 0.5 on both and loci scores FIXED and FREE
    away from that, so loci minus tape is exactly FIXED on the fixed set and (FIXED + FREE) / 2 over all memory questions. `compactions` and
    `tokens` are (loci, tape) a case; the reference compacts 2."""
    def kept(lost: bool, score: dict[str, float]) -> dict:
        return {name: {"lost": lost if name == "none" else False, "score": score[name], "relook": False} for name in ("none", "loci", "tape")}

    questions = [{"case": case, "qid": f"{case}-{kind}", "family": "ego_mem", **kept(kind == "fixed", {"none": 0.4, "tape": 0.5, "loci": 0.5 + delta})}
                 for case in ("c1", "c2") for kind, delta in (("fixed", fixed), ("free", free))]
    cost = {"none": (2.0, 1.0e6), "loci": (compactions[0], tokens[0]), "tape": (compactions[1], tokens[1])}
    per_case = {name: {case: {"compactions": c, "tokens": t, "wall_min": 1.0, "frames": 10, "context_a_frame": 100.0, "writes": 0, "refused": 0, "relooks": 0}
                       for case in ("c1", "c2")} for name, (c, t) in cost.items()}
    return {"kept": ["c1", "c2"], "dropped": {}, "questions": questions, "per_case": per_case, "reference": "none",
            "tools": {"none": False, "loci": True, "tape": True}}


def rule_1b(result: dict) -> dict:
    return next(v for v in stage1.verdicts(result, ["none", "loci", "tape"], "v0", rule="1b") if v["rule"].startswith("stage 1b"))


@pytest.mark.parametrize("numbers, verdict, failing", [
    ({}, "PASS", []),
    ({"fixed": -0.04, "free": -0.04, "compactions": (4.4, 4.0), "tokens": (2.4e6, 2.0e6)}, "PASS", []),               # inside every limit, at the cost limits
    ({"fixed": -0.08, "free": 0.10}, "FAIL", ["fixed lost-evidence set"]),                                         # the fixed set is below -0.05, all questions +0.01
    ({"fixed": 0.0, "free": -0.14}, "FAIL", ["all memory questions"]),                                              # the fixed set is level, all questions -0.07
    ({"compactions": (4.5, 4.0)}, "FAIL", ["compactions a case"]),                                                   # 1.125x
    ({"tokens": (2.5e6, 2.0e6)}, "FAIL", ["input tokens a case"]),                                                   # 1.25x
    ({"fixed": -0.10, "free": -0.10, "compactions": (4.5, 4.0), "tokens": (2.5e6, 2.0e6)}, "FAIL",
     ["fixed lost-evidence set", "all memory questions", "compactions a case", "input tokens a case"]),
])
def test_the_1b_rule_passes_only_when_every_part_holds_and_names_each_part_that_fails(numbers, verdict, failing):
    # Contract (AFTER-THE-KILL-RULE §5.5, fixed before the run): PASS when loci minus tape is at least -0.05 on the fixed lost-evidence set AND
    # on all memory questions, AND loci's compactions a case are at most 1.1x tape's AND its input tokens a case at most 1.2x tape's; the
    # verdict names every failing part and prints all four with their numbers. Hand-worked: loci minus tape is the FIXED given on the fixed
    # set and (FIXED + FREE) / 2 on all; the cost ratios are loci's over tape's. Regression caught: a part left out (so one failure passes), a
    # point estimate read from the wrong set, a cost compared with the reference's instead of tape's.
    found = rule_1b(synthetic(**numbers))
    assert found["verdict"] == verdict and found["arm"] == "loci"
    assert found["detail"].startswith("fails: " + ", ".join(failing)) if failing else not found["detail"].startswith("fails")
    assert found["detail"].count("[ok]") + found["detail"].count("[FAILS]") == 4 and found["detail"].count("[FAILS]") == len(failing)


def test_the_1b_rule_prints_each_part_with_its_numbers_and_the_intervals_for_information():
    # Contract: the detail holds each difference with its paired interval (for information only), the compaction and token ratios against tape and
    # their limits. Worked: tape 0.5 everywhere, loci 0.46 on the fixed set and 0.50 on the others, so +-0 spread: -0.040 and -0.020 per case.
    detail = rule_1b(synthetic(fixed=-0.04, free=0.0, compactions=(4.4, 4.0), tokens=(2.4e6, 2.0e6)))["detail"]
    assert "fixed lost-evidence set: loci - tape -0.040 [-0.040, -0.040] per case (at least -0.05) [ok]" in detail
    assert "all memory questions: loci - tape -0.020 [-0.020, -0.020] per case (at least -0.05) [ok]" in detail
    assert "compactions a case: 4.40 against tape's 4.00, 1.10x (at most 1.10x) [ok]" in detail
    assert "input tokens a case: 2.40M against tape's 2.00M, 1.20x (at most 1.20x) [ok]" in detail


def test_the_default_rule_is_stage_1s_kill_rule_and_the_1b_rule_replaces_it_when_asked():
    # Contract: `--rule` defaults to stage 1, whose kill rule needs loci to BEAT tape; with `1b` the verdict list holds the non-inferiority rule
    # instead. Regression caught: the 1b verdict added beside a kill rule the run was not set up to meet, or the default changed under old runs.
    result, names = synthetic(), ["none", "loci", "tape"]
    assert [v["rule"] for v in stage1.verdicts(result, names, "v0") if "loci" in v["rule"] and v["arm"] == "loci"][:1] == [
        "kill rule (loci beats tape at no more cost)"]
    rules = [v["rule"] for v in stage1.verdicts(result, names, "v0", rule="1b")]
    assert not [rule for rule in rules if rule.startswith("kill rule")] and len([rule for rule in rules if rule.startswith("stage 1b")]) == 1
    assert rule_1b(synthetic())["verdict"] == "PASS" and next(v for v in stage1.verdicts(result, names, "v0") if v["rule"].startswith("kill rule"))["verdict"] == "FAIL"


def test_the_process_lines_give_compactions_and_input_tokens_as_multiples_of_tapes():
    # Contract: with tape among the arms every other arm's process line says its compactions and input tokens a case against tape's (4.4 / 4.0 is
    # 1.10x, 2.4M / 2.0M is 1.20x); tape's own line has none. Regression caught: the ratios the rule is decided on left for the reader to work out.
    lines = stage1.report(synthetic(compactions=(4.4, 4.0), tokens=(2.4e6, 2.0e6)), ["none", "loci", "tape"], [], rule="1b")
    loci = next(line for line in lines if line.startswith("  loci ") and "compactions" in line)
    assert "compactions 4.40" in loci and "(1.10x tape)" in loci.split("input tokens")[0] and "input tokens 2.40M (1.20x tape)" in loci
    assert "x tape" not in next(line for line in lines if line.startswith("  tape ") and "compactions" in line)


@pytest.mark.parametrize("memory, has", [
    (TAPE, True),
    (LOCI, True),                                                                                   # stage 1: served over a files folder
    ({"name": "loci", "serve": ["py", "-m", "loci.cli", "serve", "{store}", "--recorded", "--model", "{model}"],
      "sense": ["py", "feed", "{store}-frames", "--record", "{store}"]}, True),                      # 1b: the loop put every frame in the place
    (OLD_LOCI, False), (None, False)])
def test_every_arm_that_can_show_a_stored_frame_again_has_a_second_look_tool(memory, has):
    # Contract: `second_look_tool` says whether a run's memory could show a frame again: tape, loci over a files folder (stage 1) and the
    # agent's recorded loci (1b, which has no files folder but whose place holds every frame). Regression caught: the 1b arm read as having no
    # second-look tool, which turns the rule "a second look before 30% of the answers whose evidence it lost" into n/a for the arm under test.
    assert stage1.second_look_tool(memory) is has


def test_the_scorer_reads_the_files_a_real_view_legend_says_it_showed(tmp_path):
    # Contract: the scorer recovers which frames a `view` showed from loci's own legend ("Files: k1.png (... shown), k3.png (... only 2
    # images a call)"). Regression caught: a legend whose wording moved, which would read every second look as showing nothing.
    from loci import Memory

    files = tmp_path / "frames"
    files.mkdir()
    for k in (1, 2, 3):
        (files / f"k{k}.png").write_bytes(bytes([k]) * 20)
    with Memory.open(tmp_path / "place", create=True, files=files) as memory:
        made = memory.remember({"files": ["k1.png", "k2.png", "k3.png"], "time": "2026-12-14T09:40:00Z", "note": "three frames", "detail": True})
        shown = memory.view({"look": made.data["look"], "detail": True})
    assert [f["shown"] for f in shown.data["files"]] == [True, True, False]
    assert stage1.shown_frames({"tool": "view", "result": shown.text}) == [1, 2]
