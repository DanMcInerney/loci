"""Who scores a question: the benchmark it comes from. A VSI-Bench row (family `vsi:...`) gets VSI-Bench's official score
(`vsi_score`); every other row, loci's own missions included, gets mission_score's (SpatiotemporalBench's strict MRA).
The calibration flags (covered, confidently wrong, unknown, valid) are mission_score's for every row."""
from __future__ import annotations

from typing import Any

from . import mission_score, vsi_score


def score(question: dict, answer: Any) -> dict[str, Any]:
    """mission_score.score's row, its `score` replaced by the question's own benchmark's when it has one."""
    row = mission_score.score(question, answer)
    if str(question.get("family", "")).startswith("vsi:"):
        row["score"] = vsi_score.score(question, answer)
    return row
