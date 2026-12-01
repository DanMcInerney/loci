"""A question is scored by its own benchmark's rule: a VSI-Bench row by VSI-Bench's (inclusive), loci's missions by
mission_score's strict rule (SpatiotemporalBench's)."""
from __future__ import annotations

import pytest

from loci_bench import question_score


def _answer(value):
    return {"answer": value, "low": None, "high": None, "confidence": 0.5, "unknown": False, "basis": "test"}


def test_a_vsi_row_gets_vsi_benchmarks_score_and_a_mission_row_keeps_loci_strict_one():
    vsi = {"id": "vsi-1", "family": "vsi:object_counting", "kind": "number", "truth": 2.0}
    mission = {"id": "m-1", "family": "count", "kind": "number", "truth": 2.0}
    assert question_score.score(vsi, _answer(3))["score"] == pytest.approx(0.1)        # 50% off meets the 0.5 bound (<=)
    assert question_score.score(mission, _answer(3))["score"] == 0.0                    # strict: on the bound is not met
    assert question_score.score(vsi, _answer(3))["valid"] is question_score.score(mission, _answer(3))["valid"] is True
