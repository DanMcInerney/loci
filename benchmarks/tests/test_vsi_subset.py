"""The frozen VSI subset (benchmarks/vsi/subset.json) keeps its own rules, checked from the file alone (no dataset); e2e/test_vsi_loop.py
checks it against the local copy of VSI-Bench. The wide sweep is derived from the frozen subset, on a small synthetic dataset here."""
from __future__ import annotations

import json

from loci_bench import vsi_subset

SUBSET = vsi_subset.load()


def test_every_task_is_in_one_split_with_core_questions_among_its_own():
    ids = [t["id"] for t in SUBSET["tasks"]]
    assert len(ids) == len(set(ids)) == SUBSET["videos"]
    assert {t["split"] for t in SUBSET["tasks"]} == {"dev", "held-out"}
    for task in SUBSET["tasks"]:
        assert (task["core"] or task["rung"] == "posed") and set(task["core"]) <= set(task["question_ids"]) and len(set(task["question_ids"])) == len(task["question_ids"])
        assert task["rung"] in ("posed", "floor")
        assert task["split"] == "dev" or task["rung"] == "floor", "the posed homes are dev whatever their hash"
    assert sum(len(t["question_ids"]) for t in SUBSET["tasks"]) == SUBSET["questions"]


def test_the_floor_core_is_what_the_t0_oracle_carried_without_a_pose_and_never_route_planning():
    assert SUBSET["carried"]["floor"] == ["obj_appearance_order", "object_counting"]
    assert set(SUBSET["by_type"]["core"]) == {"obj_appearance_order", "object_counting"}
    assert "route_planning" not in SUBSET["carried"]["posed"] and "route_planning" in SUBSET["floor_excluded_types"]
    assert set(SUBSET["floor_excluded_types"]) == set(vsi_subset.vsi_data.TYPES) - set(SUBSET["carried"]["floor"])
    assert all(reason for reason in SUBSET["floor_excluded_types"].values())
    assert all(score < SUBSET["constant_below"] for kind, score in SUBSET["constant_scores"].items() if kind in SUBSET["carried"]["floor"])


def test_a_floor_video_keeps_at_most_the_cap_and_a_posed_home_keeps_every_debiased_question():
    for task in SUBSET["tasks"]:
        if task["rung"] == "floor":
            assert len(task["question_ids"]) <= vsi_subset.PER_VIDEO and task["dataset"] in vsi_subset.FLOOR_DATASETS
            assert task["question_ids"] == task["core"]
        else:
            assert task["dataset"] == "arkitscenes" and len(task["question_ids"]) >= len(task["core"])


def test_the_checked_in_wide_sweep_is_every_debiased_core_question_at_the_floor_richest_video_first():
    wide = vsi_subset.load(vsi_subset.HERE / "subset-wide.json")
    homes = {t["scene"] for t in SUBSET["tasks"] if t["rung"] == "posed"}
    assert wide["kind"] == "wide" and wide["videos"] == len(wide["tasks"]) and wide["carried"] == SUBSET["carried"]
    sizes = [len(t["core"]) for t in wide["tasks"]]
    assert sizes == sorted(sizes, reverse=True) and min(sizes) >= wide["min_core"]
    assert sum(sizes) == wide["questions"] == sum(wide["by_type"]["core"].values())
    assert set(wide["by_type"]["core"]) <= set(SUBSET["carried"]["floor"])
    for task in wide["tasks"]:
        assert task["rung"] == "floor" and task["question_ids"] == task["core"] and task["scene"] not in homes


def test_the_wide_sweep_of_a_subset_drops_homes_pruned_rows_and_uncarried_types_and_sorts_richest_first(tmp_path):
    """Built from the subset alone: its carried floor types, its homes and its seed; the dataset is only the rows."""
    def row(i, scene, kind="object_counting", dataset="scannet"):
        return {"id": i, "dataset": dataset, "scene_name": scene, "question_type": kind, "question": "?", "ground_truth": "1", "options": None}

    rows = [row(1, "poor"), row(2, "rich"), row(3, "rich"), row(4, "rich"), row(5, "rich", "route_planning"), row(6, "pruned-away"),
            row(7, "home", dataset="arkitscenes"), row(8, "mid", "obj_appearance_order", "scannetpp"), row(9, "mid", "object_counting", "scannetpp")]
    (tmp_path / "test.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
    (tmp_path / "pruned_ids.txt").write_text("6\n", encoding="utf-8")
    subset = {**{k: SUBSET[k] for k in vsi_subset.CARRIED_KEYS}, "tasks": [{"rung": "posed", "scene": "home"}]}
    wide = vsi_subset.wide(subset, tmp_path, min_core=1)
    assert [(t["scene"], t["question_ids"]) for t in wide["tasks"]] == [("rich", [2, 3, 4]), ("mid", [8, 9]), ("poor", [1])]
    assert [t["id"] for t in wide["tasks"]] == ["vsi-floor-rich", "vsi-floor-mid", "vsi-floor-poor"] and wide["questions"] == 6
    assert vsi_subset.wide(subset, tmp_path, min_core=2)["questions"] == 5
    assert wide["by_type"]["core"] == {"obj_appearance_order": 1, "object_counting": 5}
