"""VSI-Bench's local dataset: the question rows, the debiased set and the video paths.

    root()                       $LOCI_VSI_DATA, else ~/.loci/benchmarks/VSI-Bench
    questions(root)              every row of test.jsonl: {id, dataset, scene_name, question_type, question, options, ground_truth}
    pruned(root)                 the ids pruned_ids.txt removes; the debiased set is the rest (arXiv:2511.04655)
    video(row, root)             <root>/<dataset>/<scene_name>.mp4

Rows are read as they are (an id is an int in the file, a string in pruned_ids.txt). Nothing here decodes a video (vsi_video)."""
from __future__ import annotations

import json
from pathlib import Path

from . import data_paths
from .errors import BenchError

ENV = "LOCI_VSI_DATA"
NUMBER_TYPES = ("object_counting", "object_abs_distance", "object_size_estimation", "room_size_estimation")
CHOICE_TYPES = ("object_rel_distance", "object_rel_direction_easy", "object_rel_direction_medium", "object_rel_direction_hard",
                "route_planning", "obj_appearance_order")
TYPES = NUMBER_TYPES + CHOICE_TYPES


def root(given: str | Path | None = None) -> Path:
    return data_paths.directory("VSI-Bench", env=ENV, given=given)


def available(data: str | Path | None = None) -> bool:
    """Whether the local copy is there (a free e2e check skips when it is not)."""
    return (root(data) / "test.jsonl").is_file()


def questions(data: str | Path | None = None) -> list[dict]:
    path = root(data) / "test.jsonl"
    if not path.is_file():
        raise BenchError("dataset_unreadable", "VSI-Bench's test.jsonl is missing", where=str(path),
                        allowed=[f"the dataset folder (--data or ${ENV})"])
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def pruned(data: str | Path | None = None) -> set[str]:
    path = root(data) / "pruned_ids.txt"
    if not path.is_file():
        raise BenchError("dataset_unreadable", "VSI-Bench's pruned_ids.txt is missing", where=str(path),
                        allowed=[f"the dataset folder (--data or ${ENV})"])
    return set(path.read_text(encoding="utf-8").split())


def video(row: dict, data: str | Path | None = None) -> Path:
    return root(data) / row["dataset"] / f"{row['scene_name']}.mp4"


def kind(row: dict) -> str:
    """How an answer is scored: `number` (MRA) or `choice` (the letter)."""
    return "number" if row["question_type"] in NUMBER_TYPES else "choice"
