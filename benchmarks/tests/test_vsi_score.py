"""VSI-Bench's official scoring rule (vsi_score), pinned to hand-worked cases of lmms_eval/tasks/vsibench/utils.py."""
from __future__ import annotations

import pytest

from loci_bench import mission_score, vsi_score


def reply(answer, unknown: bool = False) -> dict:
    return {"answer": answer, "low": None, "high": None, "confidence": 0.5, "unknown": unknown, "basis": "test"}


def test_vsi_benchmarks_own_mra_is_the_official_inclusive_rule_and_loci_keeps_its_strict_one():
    """vsi_score.mra is VSI-Bench's. Truth 2, answer 3: relative error 0.5 meets only the first threshold (0.5 <= 1 - 0.5): 0.10.
    Truth 4, answer 3: 0.25 meets thresholds up to 0.75: 6 of 10. Truth 10, answer 9: 0.1 <= 1 - 0.9 holds only against the
    unrounded linspace (0.8999999999999999), so 0.9, not 0.8. loci's own missions keep mission_score's strict rule
    (SpatiotemporalBench's): an error exactly on a bound is not met."""
    assert vsi_score.mra(3, 2) == pytest.approx(0.1)
    assert vsi_score.mra(3, 4) == pytest.approx(0.6)
    assert vsi_score.mra(9, 10) == pytest.approx(0.9)
    assert vsi_score.mra(2, 2) == 1.0
    assert vsi_score.mra(10, 2) == 0.0
    assert (mission_score.mra(3, 2), mission_score.mra(9, 10)) == (0.0, pytest.approx(0.8))


def test_a_choice_is_the_replys_first_word_against_the_truths_letter_as_officially():
    """fuzzy_matching then exact_match: the first word, trailing period removed, case-folded; an option's text alone is 0."""
    question = {"kind": "choice", "truth": "B", "options": ["A. bed", "B. sofa", "C. tv"]}
    for named in ("B", "b", "B.", "B. sofa"):
        assert vsi_score.score(question, reply(named)) == 1.0, named
    for wrong in ("sofa", "A. bed", "not an option"):
        assert vsi_score.score(question, reply(wrong)) == 0.0, wrong


def test_unknown_invalid_and_missing_replies_score_zero_the_official_worst_case():
    question = {"kind": "number", "truth": 3.0}
    assert vsi_score.score(question, reply(3.0, unknown=True)) == 0.0
    assert vsi_score.score(question, None) == 0.0
    assert vsi_score.score(question, {"answer": 3.0}) == 0.0
    assert vsi_score.score(question, reply("about three")) == 0.0
    assert vsi_score.score(question, reply("3")) == 1.0


def test_the_question_type_decides_the_kind_when_the_row_has_none():
    row = {"question_type": "object_counting", "truth": 2.0}
    assert vsi_score.score(row, reply(3)) == pytest.approx(0.1)
    order = {"question_type": "obj_appearance_order", "truth": "A", "options": ["A. cup, door", "B. door, cup"]}
    assert vsi_score.score(order, reply("A")) == 1.0


def test_relative_direction_is_averaged_into_one_type_and_overall_is_the_mean_of_the_types():
    rows = [{"type": "object_counting", "score": 1.0, "video": "a"}, {"type": "object_counting", "score": 0.0, "video": "a"},
            {"type": "object_rel_direction_easy", "score": 1.0, "video": "a"},
            {"type": "object_rel_direction_medium", "score": 0.0, "video": "b"},
            {"type": "object_rel_direction_hard", "score": 0.0, "video": "b"}]
    done = vsi_score.aggregate(rows)
    assert done["by_type"]["object_counting"] == {"n": 2, "score": 0.5}
    assert done["by_type"]["object_rel_direction"]["score"] == pytest.approx(1 / 3)
    assert done["macro"] == pytest.approx((0.5 + 1 / 3) / 2)
    assert done["micro"] == pytest.approx(2 / 5)
    assert vsi_score.aggregate([])["macro"] is None


def test_the_bootstrap_resamples_videos_and_needs_two():
    rows = [{"type": "object_counting", "score": float(i % 2), "video": f"v{i}"} for i in range(8)]
    low, high = vsi_score.bootstrap(rows, draws=200)
    assert 0.0 <= low <= 0.5 <= high <= 1.0
    assert vsi_score.bootstrap(rows[:1]) is None


def test_the_constant_reference_never_sees_the_scene_it_answers():
    def row(scene, truth, kind="object_counting", options=None, gt=None):
        return {"id": 1, "dataset": "d", "scene_name": scene, "question_type": kind, "ground_truth": str(truth if gt is None else gt),
                "options": options}

    numbers = [row("a", 2), row("b", 2), row("c", 2), row("d", 9)]
    assert vsi_score.constant_scores(numbers)[:3] == [vsi_score.mra(2, 2)] * 3
    assert vsi_score.constant_scores(numbers)[3] == vsi_score.mra(2, 9)
    options = ["A. left", "B. right"]
    choices = [row("a", 0, "object_rel_direction_easy", options, "A"), row("b", 0, "object_rel_direction_easy", options, "A"),
               row("c", 0, "object_rel_direction_easy", ["A. right", "B. left"], "A")]
    # a: the others say left once and right once (a tie goes to the first by name: left, option A) - right; b the same;
    # c: the others say left twice - option B, which is wrong for c, whose option A is 'right'
    assert vsi_score.constant_scores(choices) == [1.0, 1.0, 0.0]
