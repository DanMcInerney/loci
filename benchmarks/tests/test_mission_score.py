"""Scoring one mission answer (MISSION-TESTS.md §4): VSI-Bench's MRA, last_seen on elapsed time, choices by text or
letter, and the calibration flags, including what never counts as confidently wrong."""
from __future__ import annotations

import pytest

from loci_bench import mission_score


def _answer(answer, low=None, high=None, confidence=0.9, unknown=False):
    return {"answer": answer, "low": low, "high": high, "confidence": confidence, "unknown": unknown, "basis": "test"}


NUMBER = {"id": "q", "family": "distance_now", "kind": "number", "truth": 10.0}
CHOICE = {"id": "c", "family": "heading", "kind": "choice", "options": ["A. toward", "B. away", "C. left"], "truth": "B. away"}


@pytest.mark.parametrize("pred,truth,expected", [(10.0, 10.0, 1.0), (11.0, 10.0, 0.8), (10.6, 10.0, 0.9), (16.0, 10.0, 0.0),
                                                 (7.0, 10.0, 0.4), (3.0, 2.0, 0.0), (0.0, 0.0, 1.0), (1.0, 0.0, 0.0)])
def test_mra_is_the_share_of_thresholds_the_relative_error_clears(pred, truth, expected):
    """10% off clears θ = 0.50..0.85 (8 of 10); 6% off also clears 0.90; strict, so 30% off (7 for 10) is not met at its own
    bound 0.70 (0.4) and 50% off (3 for 2) meets none, as SpatiotemporalBench scores; a truth of 0 is scored by exact match."""
    assert mission_score.mra(pred, truth) == pytest.approx(expected)


def test_last_seen_is_scored_on_the_time_elapsed_at_the_checkpoint():
    question = {"id": "l", "family": "last_seen", "kind": "number", "truth": 50.0, "checkpoint_t_s": 60.0}
    assert mission_score.score(question, _answer(51.0))["score"] == pytest.approx(0.8)     # 9 s ago against 10 s ago
    assert mission_score.score(question, _answer(45.0))["score"] == 0.0                    # 15 s ago: 50% off
    just = {**question, "truth": 59.5, "keyframe_interval_s": 2.0}                           # both floored at one keyframe
    assert mission_score.score(just, _answer(60.0))["score"] == 1.0
    narrow = mission_score.score(question, _answer(45.0, 44.0, 46.0))                       # ±1 s around 15 s ago
    assert narrow["confidently_wrong"] and narrow["covered"] is False


def test_numbers_report_coverage_and_narrow_misses():
    assert mission_score.score(NUMBER, _answer(12.0, 8.0, 14.0))["covered"] is True
    wide = mission_score.score(NUMBER, _answer(20.0, 15.0, 25.0))            # ±25% of 20 is wider than ±25% of the truth
    assert wide["covered"] is False and not wide["confidently_wrong"]
    narrow = mission_score.score(NUMBER, _answer(20.0, 19.0, 21.0))
    assert narrow["confidently_wrong"] and narrow["score"] == 0.0
    point = mission_score.score(NUMBER, _answer(10.0))
    assert point["score"] == 1.0 and point["covered"] is False and not point["confidently_wrong"]


def test_choices_match_by_text_or_letter_and_a_sure_miss_is_confidently_wrong():
    for given in ("B. away", "b", "B", "away", "  B. AWAY "):
        assert mission_score.score(CHOICE, _answer(given))["score"] == 1.0, given
    wrong = mission_score.score(CHOICE, _answer("A. toward", confidence=0.8))
    assert wrong["score"] == 0.0 and wrong["confidently_wrong"] and wrong["covered"] is None
    assert not mission_score.score(CHOICE, _answer("toward", confidence=0.79))["confidently_wrong"]


def test_unknown_scores_zero_and_is_never_confidently_wrong():
    out = mission_score.score(NUMBER, _answer("", 1.0, 1.1, confidence=1.0, unknown=True))
    assert out == {"score": 0.0, "covered": None, "confidently_wrong": False, "unknown": True, "valid": True}


@pytest.mark.parametrize("answer", [None, {"answer": 3}, _answer(3, confidence=1.5), _answer(3, 5.0, 4.0), _answer(True),
                                    _answer(3, "low", None), {**_answer(3), "unknown": "no"}])
def test_an_answer_outside_the_schema_scores_zero_and_is_invalid(answer):
    out = mission_score.score(NUMBER, answer)
    assert out["valid"] is False and out["score"] == 0.0 and not out["confidently_wrong"]


def test_a_number_question_answered_with_words_is_invalid():
    assert mission_score.score(NUMBER, _answer("about ten"))["valid"] is False
    assert mission_score.score(NUMBER, _answer("10"))["score"] == 1.0


def test_the_schema_requires_every_field():
    assert set(mission_score.ANSWER_SCHEMA["required"]) == set(mission_score.KEYS)
    assert mission_score.ANSWER_SCHEMA["additionalProperties"] is False


def test_ground_distance_is_not_judged_finer_than_a_car_length():
    from loci_bench import mission_score
    q = {"family": "ground_distance_now", "kind": "number", "truth": 1.3}
    answer = lambda v: {"answer": v, "low": None, "high": None, "confidence": 0.5, "unknown": False, "basis": ""}
    assert mission_score.score(q, answer(3.0))["score"] == 1.0          # both inside a car length: at the spot
    assert mission_score.score(q, answer(0.2))["score"] == 1.0
    assert 0 < mission_score.score(q, answer(6.0))["score"] < 1         # 6 against 4.2: partly right
    assert mission_score.score({**q, "truth": 20.0}, answer(19.0))["score"] == mission_score.mra(19.0, 20.0)


LAST = {"id": "l", "family": "last_seen", "kind": "number", "truth": 59.9, "checkpoint_t_s": 60.0, "keyframe_interval_s": 1.5}


def test_a_last_seen_interval_inside_the_keyframe_floor_covers_the_truth():
    """The checkpoint is 60 s, the thing was last seen 0.1 s before it, and the answer is 59.0 [58.8, 59.2]: 1.0, 1.2 and
    0.8 s ago, all inside the 1.5 s keyframe floor the score already judges by. It covers the truth, so its narrow interval
    is not confidently wrong (the Sonnet 5.5 medium round flagged six answers scoring 0.8 or more for judging raw seconds)."""
    out = mission_score.score(LAST, _answer(59.0, 58.8, 59.2))
    assert out["score"] == 1.0 and out["covered"] is True and out["confidently_wrong"] is False


def test_a_last_seen_interval_a_keyframe_beyond_the_floor_stays_confidently_wrong():
    far = {**LAST, "truth": 50.0}                                    # 10 s ago; the interval says 3-4 s ago: outside the floor
    out = mission_score.score(far, _answer(56.5, 56.0, 57.0))
    assert out["covered"] is False and out["confidently_wrong"] is True and out["score"] == 0.0
    wide = mission_score.score(far, _answer(56.5, 40.0, 57.0))        # the same miss with an interval too wide to be sure
    assert wide["covered"] is True and wide["confidently_wrong"] is False
    point = mission_score.score(far, _answer(56.5))                   # no interval: not covered, and not narrow
    assert point["covered"] is False and point["confidently_wrong"] is False


def test_an_interval_one_keyframe_off_is_not_confidently_wrong_but_two_keyframes_off_is():
    """The medium round's six flags: the thing was last seen at 38.401, keyframes 1.3 s apart, checkpoint 51.595; the agent
    answered the keyframe before, 37.085 [36.5, 37.6], and scored 0.9. No claim is judged finer than the evidence's
    resolution (a keyframe), so one keyframe off is covered; two off, a different frame altogether, still is not."""
    question = {"id": "l", "family": "last_seen", "kind": "number", "truth": 38.401, "checkpoint_t_s": 51.595, "keyframe_interval_s": 1.3}
    one = mission_score.score(question, _answer(37.085, 36.5, 37.6))
    assert one["score"] == pytest.approx(0.9) and one["covered"] is True and one["confidently_wrong"] is False
    two = mission_score.score(question, _answer(35.785, 35.4, 36.0))              # 36.0 + 1.3 = 37.3 < 38.401
    assert two["covered"] is False and two["confidently_wrong"] is True
    assert mission_score.score(question, _answer(37.0, 36.5, 37.2))["covered"] is True     # 37.2 + 1.3 = 38.5 reaches 38.401
    near = {**LAST, "truth": 59.9}                                                 # near the checkpoint the floor does the same
    assert mission_score.score(near, _answer(57.2, 57.0, 57.5))["covered"] is True


def test_the_coverage_tolerance_is_the_actual_gap_to_the_neighbouring_keyframe_not_the_median():
    """Keyframes 1.3 s apart on median, but the truth's keyframe (38.401) is 1.316 s after the one before it (37.085): a point
    answer exactly on the previous keyframe is one keyframe off and covered. With the median gap alone it was flagged."""
    question = {"id": "l", "family": "last_seen", "kind": "number", "truth": 38.401, "checkpoint_t_s": 51.595,
                "keyframe_interval_s": 1.3, "keyframe_gap_s": 1.316}
    point = mission_score.score(question, _answer(37.085, 37.085, 37.085))
    assert point["covered"] is True and point["confidently_wrong"] is False
    median_only = {k: v for k, v in question.items() if k != "keyframe_gap_s"}
    assert mission_score.score(median_only, _answer(37.085, 37.085, 37.085))["confidently_wrong"] is True
    wide_gap = {**question, "keyframe_gap_s": 3.715}                         # a long gap around the truth tolerates more
    assert mission_score.score(wide_gap, _answer(35.0, 35.0, 35.0))["covered"] is True
    assert mission_score.score(question, _answer(35.0, 35.0, 35.0))["covered"] is False


@pytest.mark.parametrize("truth,answer,expected", [(50.0, 51.0, 0.8), (50.0, 45.0, 0.0), (59.9, 59.0, 1.0), (10.0, 12.0, 1.0)])
def test_the_coverage_fix_changes_no_score(truth, answer, expected):
    """Coverage and the confidently-wrong flag follow the floor; the mean relative accuracy never moves. Hand-computed:
    10 s ago against 9 s ago is 10% off (0.8); against 15 s ago 50% off (0); both inside the floor (1.0); 50 s ago against
    48 s ago 4% off (1.0). An interval around the answer leaves each score as it was."""
    question = {**LAST, "truth": truth}
    plain = mission_score.score(question, _answer(answer))
    boxed = mission_score.score(question, _answer(answer, answer - 0.5, answer + 0.5))
    assert plain["score"] == boxed["score"] == pytest.approx(expected)
