"""The VSI tier's report reads graded runs (vsi_report.collect): a run that did not complete is a warning and adds no row, never a
zero. Synthetic output folders, no dataset and no model."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from loci_bench import vsi_report
from loci_bench.errors import BenchError


def _question(i: int, score: float | None, answered: bool = True) -> dict:
    return {"id": f"vsi-{i}", "family": "vsi:object_counting", "graded": True, "score": score, "trigger": "after_loss", "covered": True,
            "confidently_wrong": False, "unknown": False, "answered": answered}


def _run(out: Path, video: str, arm: str, status: str | None, scores: list[float | None], error: str | None = None) -> None:
    """OUT/loop/runs/<video>-s0/<arm> with its run.json (`status`; none when STATUS is None) and a grades.json for the questions."""
    folder = out / "loop" / "runs" / f"{video}-s0" / arm
    folder.mkdir(parents=True)
    if status is not None:
        (folder / "run.json").write_text(json.dumps({"status": status, **({"error": error} if error else {})}), encoding="utf-8")
    questions = [_question(i, s, answered=s is not None) for i, s in enumerate(scores)]
    for q in questions:
        q["score"] = q["score"] if q["score"] is not None else 0.0          # an unanswered question grades 0.0
    (folder / "grades.json").write_text(json.dumps({"arm": arm, "questions": questions, "process": {"dollars": 1.5, "calls": 4}}), encoding="utf-8")
    asked = {"ask_id": "a1", "questions": [{"id": q["id"], "core": True} for q in questions]}       # the run's own record of what it asked
    (folder / "asks.jsonl").write_text(json.dumps(asked) + "\n", encoding="utf-8")


def _out(tmp_path: Path, videos: list[str], questions: int = 3) -> Path:
    packages, out = tmp_path / "packages", tmp_path / "out"
    for video in videos:
        (packages / video).mkdir(parents=True)
        rows = [{"id": f"vsi-{i}", "core": True} for i in range(questions)]
        (packages / video / "questions.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
    (out / "loop").mkdir(parents=True)
    (out / "loop" / "plan.json").write_text(json.dumps({"packages": str(packages)}), encoding="utf-8")
    return out


def test_a_run_that_did_not_complete_is_a_warning_and_none_of_its_questions_are_scored(tmp_path):
    # Contract: only complete runs are scored; an incomplete one warns with its status and error and adds no row. Regression: its
    # unanswered questions entered as zeros (Opus medium's `loci-rule` hit the $1.50 ceiling and looked 0.46 worse).
    out = _out(tmp_path, ["vsi-a", "vsi-b", "vsi-c"])
    _run(out, "vsi-a", "loci", "complete", [1.0, 0.5, 1.0])
    _run(out, "vsi-b", "loci", "incomplete", [None, None, None], error="Budget exceeded")
    _run(out, "vsi-c", "loci", "failed", [1.0, 1.0, 1.0])
    rows, warnings = vsi_report.collect(out)
    assert {r["video"] for r in rows} == {"vsi-a"} and len(rows) == 3
    assert warnings == ["vsi-b/loci: incomplete: Budget exceeded", "vsi-c/loci: failed"]
    report = vsi_report.build(out)
    assert report["arms"]["loci"]["all"]["n"] == 3 and report["arms"]["loci"]["all"]["micro"] == 0.8333
    assert report["warnings"] == warnings


def test_a_run_with_no_status_or_a_complete_one_is_scored_and_a_run_with_no_grades_only_warns(tmp_path):
    # Contract: no run.json (a run graded by hand) is scored; a run never graded warns and adds nothing.
    out = _out(tmp_path, ["vsi-a", "vsi-b", "vsi-c"])
    _run(out, "vsi-a", "none", None, [1.0, 1.0, 1.0])
    _run(out, "vsi-b", "none", "complete", [0.0, 0.0, 1.0])
    (out / "loop" / "runs" / "vsi-c-s0" / "none").mkdir(parents=True)
    rows, warnings = vsi_report.collect(out)
    assert sorted({r["video"] for r in rows}) == ["vsi-a", "vsi-b"] and len(rows) == 6
    assert warnings == ["vsi-c/none: not run"]


def test_an_empty_output_reports_nothing_instead_of_failing(tmp_path):
    (tmp_path / "loop").mkdir()
    report = vsi_report.build(tmp_path)
    assert report["arms"] == {} and report["known_order"] == {}


def test_a_baseline_with_no_rows_is_refused_with_the_arms_there_are_and_another_baseline_reports_the_known_order(tmp_path):
    """An output that has no `loci` arm refuses the default baseline (unknown_arm, the arms present in `allowed`) rather than reporting
    it inconclusive, and `--baseline context` reports. Three videos, one core question each: context scores 1.0, 0.9, 0.8 and none
    0.0 on all (differences -1.0, -0.9, -0.8: worse), so `none` ranks below the baseline."""
    out = _out(tmp_path, ["v1", "v2", "v3"], questions=1)
    for video, score in (("v1", 1.0), ("v2", 0.9), ("v3", 0.8)):
        _run(out, video, "context", "complete", [score])
        _run(out, video, "none", "complete", [0.0])
    nothing = tmp_path / "no-data"                                                         # no dataset: no constant reference
    with pytest.raises(BenchError) as raised:
        vsi_report.build(out, data=nothing, subset={})
    assert raised.value.code == "unknown_arm" and raised.value.where == "baseline" and raised.value.allowed == ["context", "none"]
    assert not (out / "report.json").exists()
    report = vsi_report.build(out, "context", data=nothing, subset={})
    assert report["known_order"] == {"none": "ok"} and list(report["arms"]) == ["context", "none"]


def test_the_loop_arms_pair_with_context_and_none_by_video_and_question(tmp_path):
    """`loci` against `none` is what memory brings back; `context` (nothing lost) against `loci` is what is still lost."""
    out = _out(tmp_path, ["v1", "v2", "v3"], questions=1)
    for video, loci in (("v1", 0.8), ("v2", 0.6), ("v3", 0.7)):
        _run(out, video, "loci", "complete", [loci])
        _run(out, video, "none", "complete", [0.2])
        folder = out / "context" / "runs" / f"{video}-s0" / "context"
        folder.mkdir(parents=True)
        (folder / "asks.jsonl").write_text(json.dumps({"ask_id": "a1", "questions": [{"id": "vsi-0", "core": True}]}) + "\n", encoding="utf-8")
        (folder / "grades.json").write_text(json.dumps({"arm": "context", "questions": [{**_question(0, 1.0), "trigger": "end"}]}), encoding="utf-8")
    (out / "context" / "plan.json").write_text(json.dumps({"packages": str(tmp_path / "packages")}), encoding="utf-8")
    report = vsi_report.build(out, data=tmp_path / "no-data", subset={})
    assert sorted(report["arms"]) == ["context", "loci", "none"] and next(iter(report["arms"])) == "loci"
    assert report["paired"]["loci"]["minus_none"]["core"]["mean"] == pytest.approx(0.5)
    assert report["paired"]["loci"]["context_minus_arm"]["core"]["mean"] == pytest.approx(0.3)
    assert report["paired"]["none"]["vs_baseline"]["core"]["decision"] == "worse" and report["known_order"] == {"none": "ok"}


def test_a_question_is_core_as_its_run_asked_it_not_as_the_package_now_says(tmp_path):
    """The package folder is shared and rebuilt when a later run plays another question set (on 17 October a smoke rebuilt one wide
    video's package with 8 of its 16 questions, and a rebuilt report dropped the other 8). The core flag comes from the run's own
    asks.jsonl, so the package can change, or go, without changing a recorded score."""
    folder = tmp_path / "out" / "loop" / "runs" / "v1-s0" / "none"
    folder.mkdir(parents=True)
    (tmp_path / "out" / "loop" / "plan.json").write_text(json.dumps({"packages": str(tmp_path / "gone")}), encoding="utf-8")
    asks = [{"ask_id": "a1", "questions": []}, {"ask_id": "a2", "questions": [{"id": "q1", "core": True}, {"id": "q2", "core": False}]}]
    (folder / "asks.jsonl").write_text("".join(json.dumps(a) + "\n" for a in asks), encoding="utf-8")
    row = {"graded": True, "family": "vsi:object_counting", "score": 0.5, "trigger": "end", "covered": True, "confidently_wrong": False,
           "unknown": False, "answered": True}
    (folder / "grades.json").write_text(json.dumps({"arm": "none", "questions": [{**row, "id": "q1"}, {**row, "id": "q2"}]}), encoding="utf-8")
    rows, warnings = vsi_report.collect(tmp_path / "out")
    assert [(r["id"], r["core"]) for r in rows] == [("q1", True), ("q2", False)] and warnings == []
    (folder / "asks.jsonl").unlink()
    rows, warnings = vsi_report.collect(tmp_path / "out")
    assert rows == [] and warnings == ["v1/none: no asks.jsonl, so no question's core flag is known: not scored"]
