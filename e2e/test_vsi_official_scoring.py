"""loci scores VSI-Bench rows exactly as VSI-Bench does: `vsi_score.score` against the official scoring functions (`fuzzy_matching`,
`exact_match`, `abs_dist_norm`, `mean_relative_accuracy`, `to_float`), taken verbatim from the official code's
lmms_eval/tasks/vsibench/utils.py and run alone with numpy (the clone is never installed or imported). Skipped when the clone is
absent ($LOCI_VSI_EVAL, default ~/.loci/benchmarks/VSI-Bench-eval).

    uv run --group e2e --group dev pytest e2e/test_vsi_official_scoring.py -q
"""
from __future__ import annotations

import ast
import itertools

import numpy as np
import pytest

from loci_bench import data_paths, vsi_score

UTILS = data_paths.directory("VSI-Bench-eval", env="LOCI_VSI_EVAL") / "lmms_eval" / "tasks" / "vsibench" / "utils.py"
OFFICIAL = ("fuzzy_matching", "exact_match", "abs_dist_norm", "mean_relative_accuracy", "to_float")
pytestmark = pytest.mark.skipif(not UTILS.is_file(), reason=f"the official VSI-Bench code is not at {UTILS}")


@pytest.fixture(scope="module")
def official() -> dict:
    tree = ast.parse(UTILS.read_text(encoding="utf-8"))
    found = [node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name in OFFICIAL]
    assert {node.name for node in found} == set(OFFICIAL), "the official scoring functions moved"
    namespace = {"np": np}
    exec(compile(ast.Module(body=found, type_ignores=[]), str(UTILS), "exec"), namespace)   # noqa: S102 - pure scoring functions
    return namespace


def _reply(text: str) -> dict:
    return {"answer": text, "low": None, "high": None, "confidence": 0.5, "unknown": False, "basis": "contract"}


def test_numbers_score_as_the_official_mean_relative_accuracy(official):
    truths = [1, 2, 3, 4, 5, 7, 10, 12, 20, 0.5, 1.7, 2.35, 12.8, 25.4]
    preds = [0, 1, 2, 3, 4, 5, 6, 7, 9, 10, 11, 13, 15, 18, 21, 0.45, 1.5, 1.9, 2.2, 2.6, 3.3, 11.4, 30.0]
    for truth, pred in itertools.product(truths, preds):
        expected = float(official["mean_relative_accuracy"](official["to_float"](official["fuzzy_matching"](str(pred))),
                                                            float(truth), .5, .95, .05))
        assert vsi_score.score({"kind": "number", "truth": float(truth)}, _reply(str(pred))) == pytest.approx(expected), (truth, pred)


def test_choices_score_as_the_official_first_word_exact_match(official):
    options = ["A. chair, table", "B. sofa, bed", "C. lamp, tv", "D. bed, sofa"]
    for truth, text in itertools.product("ABCD", ["A", "B", "c", "D.", "B. sofa, bed", "sofa, bed", "D. bed, sofa", "unknown"]):
        expected = official["exact_match"](official["fuzzy_matching"](text), truth)
        assert vsi_score.score({"kind": "choice", "truth": truth, "options": options}, _reply(text)) == expected, (truth, text)
