"""Scoring one mission answer (MISSION-TESTS.md §4): the answer schema every arm replies in, mean relative accuracy for
numbers, accuracy for choices, and the calibration flags. A benchmark's own question is scored by that benchmark's rule, not
this one (`question_score`): a VSI-Bench row by `vsi_score`.

    number   MRA: the mean over θ = 0.50, 0.55, ..., 0.95 of 1[|ŷ − y| / y < 1 − θ], strict, compared in hundredths
             (|ŷ − y| · 100 < (100 − 100θ) · |y|) so an error exactly on a bound is not met: SpatiotemporalBench's rule
             (stbench.score._mra and _relative_credit), the benchmark loci is measured by. Until 17 October 2026 the
             comparison was in floats, which met 80 of 80,601 integer pairs exactly on a bound (truth 10, answer 7). For `last_seen` (an answer in seconds
             since the start) y and ŷ are the elapsed times at the checkpoint, checkpoint_t_s − truth and
             checkpoint_t_s − answer, each floored at one keyframe interval (the row's `keyframe_interval_s`, which
             mission_package.load sets to the package's median keyframe gap; else 1.5 s), so "just now" and "a minute
             ago" are both scored relatively. A distance family with a floor (FLOORS: ground_distance_now at a car's
             length, 4.2 m) floors y and ŷ there too, so "at the spot" is not judged finer than the thing it is about.
             A truth of 0 (a count of none) scores by exact match.
             covered: low ≤ truth ≤ high; for last_seen the interval is widened by dt on each side, the larger of the
             actual gaps from the truth's keyframe to its neighbours (the row's `keyframe_gap_s`, which
             mission_package.load sets; else the median interval, else 1.5 s), and the test made in floored elapsed
             time, as the score is judged:
             max(cp − (high + dt), floor) ≤ max(cp − truth, floor) ≤ max(cp − (low − dt), floor). The truth is a
             keyframe's time and the evidence is known only to a keyframe, so no claim is judged finer than that: an
             answer one keyframe off is not "confidently wrong" (the Sonnet 5.5 medium round flagged six of them at
             score 0.9), and near the checkpoint the floor keeps two times inside one keyframe apart from being told
             apart. Confidently wrong: an interval narrower than ±25% of the truth (of the elapsed time, for last_seen)
             that is not covered.
    choice   accuracy; an answer matches an option by its text or its letter ("B", "B. sofa"). Confidently wrong: wrong
             with confidence ≥ 0.8.
    unknown  scores 0 and is never confidently wrong; an invalid answer (not the schema's shape) scores 0 and is invalid."""
from __future__ import annotations

import math
import re
from typing import Any

PERCENT = tuple(range(50, 100, 5))   # θ in hundredths: 0.50, 0.55, ..., 0.95
FLOOR_S = 1.5                       # last_seen's floor when the row gives no keyframe interval
FLOORS = {"ground_distance_now": 4.2}  # metres: a car's length; a row's own "floor" overrides
SURE = 0.8                          # a choice this confident and wrong is confidently wrong
NARROW = 0.25                       # an interval narrower than ±25% of the truth that misses it is confidently wrong
KEYS = ("answer", "low", "high", "confidence", "unknown", "basis")
ANSWER_SCHEMA = {
    "type": "object", "additionalProperties": False, "required": list(KEYS),
    "properties": {
        "answer": {"type": ["number", "string"], "description": "the number (in the question's unit), or one of the options"},
        "low": {"type": ["number", "null"], "description": "for a number: the low end of your 95% interval; null for a choice"},
        "high": {"type": ["number", "null"], "description": "for a number: the high end of your 95% interval; null for a choice"},
        "confidence": {"type": "number", "description": "0 to 1: the probability that your answer is right"},
        "unknown": {"type": "boolean", "description": "true when what you have cannot support an answer"},
        "basis": {"type": "string", "description": "one sentence: what the answer rests on"}}}


def mra(pred: float, truth: float) -> float:
    """The mean relative accuracy of one numeric answer, strict and in hundredths (SpatiotemporalBench's rule); a truth of 0
    is matched exactly."""
    if truth == 0:
        return float(pred == 0)
    error = abs(pred - truth) * 100
    return sum(error < (100 - p) * abs(truth) for p in PERCENT) / len(PERCENT)


def _finite(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def _number(value: Any) -> float | None:
    if _finite(value):
        return float(value)
    if isinstance(value, str):
        try:
            number = float(value.strip())
        except ValueError:
            return None
        return number if math.isfinite(number) else None
    return None


def valid(answer: Any) -> bool:
    """Whether a reply has the schema's shape: every key, the right types, confidence in 0..1, low ≤ high."""
    if not isinstance(answer, dict) or set(KEYS) - set(answer):
        return False
    low, high = answer["low"], answer["high"]
    return (isinstance(answer["answer"], (int, float, str)) and not isinstance(answer["answer"], bool)
            and all(v is None or _finite(v) for v in (low, high)) and not (_finite(low) and _finite(high) and low > high)
            and _finite(answer["confidence"]) and 0 <= answer["confidence"] <= 1
            and isinstance(answer["unknown"], bool) and isinstance(answer["basis"], str))


def _norm(text: str) -> str:
    return " ".join(re.sub(r"[^\w\s,-]", " ", str(text).lower()).split())


def option(value: Any, options: list[str]) -> str | None:
    """The option an answer names: its exact text, or its letter ("B", "B.", "B. sofa"), or its text after a letter."""
    if not isinstance(value, str):
        return None
    given = _norm(value)
    for item in options:
        if _norm(item) == given:
            return item
    letters = {_norm(item)[:1]: item for item in options if re.match(r"^[A-Za-z][.)]\s", str(item))}
    head = re.match(r"^([a-z])(?:[.)]|\s*$)", given)
    if head and head.group(1) in letters:
        return letters[head.group(1)]
    for item in options:
        if re.match(r"^[A-Za-z][.)]\s", str(item)) and _norm(str(item)[2:]) == given:
            return item
    return None


def _elapsed(question: dict, value: float) -> float:
    floor = question.get("keyframe_interval_s") or FLOOR_S
    return max(float(question["checkpoint_t_s"]) - value, floor)


def score(question: dict, answer: Any) -> dict[str, Any]:
    """{score, covered, confidently_wrong, unknown, valid} of one reply (None: no reply). covered is None for choices
    and for unknown answers; a numeric answer without an interval is not covered."""
    out = {"score": 0.0, "covered": None, "confidently_wrong": False, "unknown": False, "valid": False}
    if answer is None or not valid(answer):
        return out
    out["valid"] = True
    if answer["unknown"]:
        out["unknown"] = True
        return out
    if question["kind"] == "choice":
        options = list(question.get("options") or [])
        right = option(question["truth"], options) or question["truth"]
        correct = option(answer["answer"], options) == right
        out["score"] = float(correct)
        out["confidently_wrong"] = not correct and answer["confidence"] >= SURE
        return out
    predicted, truth = _number(answer["answer"]), float(question["truth"])
    if predicted is None:
        out["valid"] = False
        return out
    low, high = answer["low"], answer["high"]
    covered = None
    if question.get("family") == "last_seen":
        y, y_hat = _elapsed(question, truth), _elapsed(question, predicted)
        out["score"] = mra(y_hat, y)
        scale = y
        dt = (question.get("keyframe_gap_s") or question.get("keyframe_interval_s") or FLOOR_S) + 1e-6   # + rounding of t_s
        covered = _finite(low) and _finite(high) and _elapsed(question, high + dt) <= y <= _elapsed(question, low - dt)
    elif (floor := question.get("floor", FLOORS.get(question.get("family")))) is not None:
        y, y_hat = max(truth, floor), max(predicted, floor)
        out["score"] = mra(y_hat, y)
        scale = y
    else:
        out["score"] = mra(predicted, truth)
        scale = abs(truth)
    if covered is None:
        covered = _finite(low) and _finite(high) and low <= truth <= high
    out["covered"] = bool(covered)
    narrow = _finite(low) and _finite(high) and (high - low) < 2 * NARROW * scale
    out["confidently_wrong"] = bool(narrow and not out["covered"])
    return out
