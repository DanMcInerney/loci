"""VSI-Bench's official scoring rule, reimplemented from the source below, its
aggregation and the constant reference (benchmarks/missions/vsi-tier-plan.md §5).

Source: lmms_eval/tasks/vsibench/utils.py of github.com/vision-x-nyu/thinking-in-space at 51e089c3.

    choice   the reply's first word, trailing period removed, case-folded, equals the truth's letter (`fuzzy_matching` and
             `exact_match`), exactly: a reply naming an option's text without its letter scores 0, as officially.
    number   MRA over np.linspace(0.5, 0.95, 10), unrounded: the share of thresholds t with |pred - truth| / truth <= 1 - t
             (`mra`; inclusive, so truth 2, answer 3 scores 0.10 and truth 10, answer 9 scores 0.9). This rule is VSI-Bench's and
             lives here only: loci's own missions keep mission_score's strict rule (`question_score` picks by the question).
    other    unknown, invalid, missing or unparsable scores 0, the official worst case.

`aggregate` follows the official aggregation: the mean score per question type, the three relative-direction types averaged into
one, and `overall` the mean of those 8 types (macro); `micro` is the mean over questions. `constant_scores` is the leave-one-scene-out
constant reference: a number question gets the median truth of the other scenes' questions of its type, a choice the commonest true
option text among them that it offers."""
from __future__ import annotations

import random
import statistics
from collections import Counter
from typing import Any

import numpy as np

from . import mission_score
from .vsi_data import NUMBER_TYPES, kind

DIRECTION = ("object_rel_direction_easy", "object_rel_direction_medium", "object_rel_direction_hard")
MERGED = "object_rel_direction"
BOOTSTRAP = 1000
THRESHOLDS = np.linspace(0.5, 0.95, 10)         # the official rule's, unrounded (linspace's 0.9 is 0.8999999999999999)


def mra(pred: float, truth: float) -> float:
    """VSI-Bench's official mean relative accuracy of one number (a truth of 0 is matched exactly)."""
    if truth == 0:
        return float(pred == 0)
    return float((abs(pred - truth) / abs(truth) <= 1 - THRESHOLDS).mean())


def letter(text: str) -> str:
    return str(text).strip()[:1].lower()


def score(question: dict, answer: Any) -> float:
    """The official score of one reply. QUESTION: {kind or question_type, truth, options?}; ANSWER: an ANSWER_SCHEMA reply or None."""
    if answer is None or not mission_score.valid(answer) or answer["unknown"]:
        return 0.0
    if (question.get("kind") or kind(question)) == "choice":
        first = lambda text: str(text).strip().split(" ")[0].rstrip(".").strip().lower()      # the official fuzzy_matching
        return float(first(answer["answer"]) == first(question["truth"]))                  # a truth may be "B" or "B. sofa"
    predicted = mission_score._number(answer["answer"])
    return 0.0 if predicted is None else mra(predicted, float(question["truth"]))


def report_type(question_type: str) -> str:
    return MERGED if question_type in DIRECTION else question_type


def aggregate(rows: list[dict]) -> dict[str, Any]:
    """{n, micro, macro, by_type} of ROWS ({type, score}): by_type merges relative direction, macro averages the by_type means."""
    if not rows:
        return {"n": 0, "micro": None, "macro": None, "by_type": {}}
    by_raw: dict[str, list[float]] = {}
    for row in rows:
        by_raw.setdefault(row["type"], []).append(row["score"])
    means = {t: statistics.fmean(v) for t, v in by_raw.items()}
    merged = {t: m for t, m in means.items() if t not in DIRECTION}
    if any(t in means for t in DIRECTION):
        merged[MERGED] = statistics.fmean(means[t] for t in DIRECTION if t in means)
    return {"n": len(rows), "micro": statistics.fmean(r["score"] for r in rows), "macro": statistics.fmean(merged.values()),
            "by_type": {t: {"n": sum(len(by_raw[r]) for r in by_raw if report_type(r) == t), "score": merged[t]} for t in sorted(merged)}}


def bootstrap(rows: list[dict], measure: str = "macro", seed: int = 0, draws: int = BOOTSTRAP) -> tuple[float, float] | None:
    """A 95% interval of `aggregate(...)[measure]`, resampling videos (rows carry `video`); None under two videos."""
    videos: dict[str, list[dict]] = {}
    for row in rows:
        videos.setdefault(row["video"], []).append(row)
    if len(videos) < 2:
        return None
    rng, names, values = random.Random(seed), sorted(videos), []
    for _ in range(draws):
        picked = [row for name in (rng.choice(names) for _ in names) for row in videos[name]]
        values.append(aggregate(picked)[measure])
    values.sort()
    return values[int(0.025 * draws)], values[int(0.975 * draws) - 1]


def _text(option: str) -> str:
    return option[2:].strip() if len(option) > 2 and option[1] in ".)" else option.strip()


def _true_text(row: dict) -> str | None:
    named = mission_score.option(row["ground_truth"], row.get("options") or [])
    return None if named is None else _text(named)


def constant_scores(rows: list[dict]) -> list[float]:
    """The leave-one-scene-out constant's official score on each of ROWS (VSI-Bench rows), in order. A choice with no usable
    constant (no other scene's question offers a text) scores 0."""
    by_type: dict[str, list[dict]] = {}
    for row in rows:
        by_type.setdefault(row["question_type"], []).append(row)
    medians: dict[tuple, float] = {}
    commons: dict[tuple, Counter] = {}
    out = []
    for row in rows:
        scene = (row["question_type"], row["dataset"], row["scene_name"])
        others = [r for r in by_type[row["question_type"]] if (r["dataset"], r["scene_name"]) != scene[1:]]
        if row["question_type"] in NUMBER_TYPES:
            if scene not in medians:
                medians[scene] = statistics.median(float(r["ground_truth"]) for r in others)
            out.append(mra(medians[scene], float(row["ground_truth"])))
            continue
        if scene not in commons:
            commons[scene] = Counter(t for r in others if (t := _true_text(r)) is not None)
        offered = {_text(o): o for o in row["options"]}
        pick = next((t for t, _ in sorted(commons[scene].items(), key=lambda kv: (-kv[1], kv[0])) if t in offered), None)
        out.append(0.0 if pick is None else float(letter(offered[pick]) == letter(row["ground_truth"])))
    return out
