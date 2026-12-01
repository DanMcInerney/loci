"""The frozen VSI-Bench subset (benchmarks/vsi/subset.json), which is only loaded now, and the wide sweep derived from it
(benchmarks/missions/vsi-tier-plan.md §1, §6).

    uv run python -m loci_bench.vsi_subset wide [--subset benchmarks/vsi/subset.json] [--min-core 1] [--out benchmarks/vsi/subset-wide.json]
    uv run python -m loci_bench.vsi_subset show [--subset benchmarks/vsi/subset.json]

subset.json was frozen on 17 October 2026 from the T0 evidence (benchmarks/vsi/t0.json: which question types an ideal writer's
store carried, with a pose and without one) by code that is no longer here (it needed the deleted T0 oracle; it is in git history
before the plug-and-play rebuild). The rule it applied, in order:
1. Debiased questions only (test.jsonl minus pruned_ids.txt): on the full set a constant answers counting and easy relative direction.
2. A question is asked after the last loss about the whole video, so only memory can carry it. It is in the CORE when its type was
   carried (T0 score of 0.8 or more) by an ideal writer at the rung its video has: at the floor (`bridge`: the home packages with
   pose and camera removed) counting and first-appearance order; on a posed home (`posed`) the same two. Route planning has no
   oracle query by design (the agent plans, loci remembers: VISION §2) and is never core. A type no constant answers
   (leave-one-scene-out below `constant_below`, 0.4) is the other condition.
3. Floor videos are the ScanNet and ScanNet++ videos with at least 8 core questions, in the order of a hash of the scene name
   (seed `seed`); each dataset gives 2 dev videos (hash mod 3 not 0) and 1 held-out one (hash mod 3 is 0). Each keeps at most
   PER_VIDEO core questions, a seeded sample (counting first, up to 3, then appearance order).
4. The 8 ARKitScenes homes that carry VSI rows are posed tasks and always dev (they were tuned on in September, whatever their
   hash). They keep every debiased question: the core ones (counting) and the rest as `extended`, asked and graded, reported
   beside the core.
A floor video with no core question is no task (a home may have none: its questions are then all `extended`). ARKitScenes' videos
are not floor tasks: the homes stand for them, and their own pixels differ."""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

from . import vsi_data, vsi_package
from .errors import BenchError

PER_VIDEO = 8                    # core questions a floor video keeps
HERE = Path(__file__).resolve().parents[1] / "vsi"
FLOOR_DATASETS = ("scannet", "scannetpp")
CARRIED_KEYS = ("version", "seed", "debiased_only", "evidence", "carried", "constant_below", "constant_scores", "floor_excluded_types")


def _hash(seed: str, scene: str) -> int:
    return int(hashlib.sha256(f"{seed}/{scene}".encode()).hexdigest()[:12], 16)


def load(path: str | Path | None = None) -> dict:
    return json.loads(Path(path or HERE / "subset.json").read_text(encoding="utf-8"))


def wide(subset: dict, data: str | Path | None = None, min_core: int = 1) -> dict:
    """The wide sweep (benchmarks/vsi/subset-wide.json) of the frozen SUBSET: every debiased core question (the types carried without
    a pose) on every video of the three datasets with at least MIN_CORE of them, played at the floor, richest video first, so a run
    cut short keeps the most questions. It measures loci's and the baseline's core score to about +-0.05; the 8 posed homes stay in
    the frozen subset."""
    homes = {t["scene"] for t in subset["tasks"] if t["rung"] == "posed"}
    floor = subset["carried"]["floor"]
    rows, pruned = vsi_data.questions(data), vsi_data.pruned(data)
    by_video: dict[tuple[str, str], list[int]] = {}
    for r in rows:
        if str(r["id"]) not in pruned and r["question_type"] in floor and r["scene_name"] not in homes:
            by_video.setdefault((r["dataset"], r["scene_name"]), []).append(r["id"])
    seed = subset["seed"]
    picks = sorted((k for k, v in by_video.items() if len(v) >= min_core), key=lambda k: (-len(by_video[k]), _hash(seed, k[1])))
    tasks = [{"id": vsi_package.package_id("floor", scene), "rung": "floor", "split": "dev" if _hash(seed, scene) % 3 else "held-out",
              "dataset": dataset, "scene": scene, "question_ids": sorted(by_video[(dataset, scene)]), "core": sorted(by_video[(dataset, scene)])}
             for dataset, scene in picks]
    kind_of = {r["id"]: r["question_type"] for r in rows}
    return {**{k: subset[k] for k in CARRIED_KEYS},
            "kind": "wide", "min_core": min_core, "videos": len(tasks), "questions": sum(len(t["core"]) for t in tasks),
            "core_questions": sum(len(t["core"]) for t in tasks),
            "by_split": {s: {"videos": sum(t["split"] == s for t in tasks), "questions": sum(len(t["core"]) for t in tasks if t["split"] == s)}
                         for s in ("dev", "held-out")},
            "by_type": {"core": dict(sorted(Counter(kind_of[i] for t in tasks for i in t["core"]).items()))},
            "by_dataset": {d: sum(len(t["core"]) for t in tasks if t["dataset"] == d) for d in ("arkitscenes", *FLOOR_DATASETS)},
            "tasks": tasks}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    w = commands.add_parser("wide")
    w.add_argument("--subset", type=Path, default=HERE / "subset.json")
    w.add_argument("--out", type=Path, default=HERE / "subset-wide.json")
    w.add_argument("--data", type=Path)
    w.add_argument("--min-core", type=int, default=1)
    s = commands.add_parser("show")
    s.add_argument("--subset", type=Path, default=HERE / "subset.json")
    args = parser.parse_args(argv)
    try:
        if args.command == "wide":
            value = wide(load(args.subset), args.data, args.min_core)
            args.out.parent.mkdir(parents=True, exist_ok=True)
            args.out.write_text(json.dumps(value, indent=1) + "\n", encoding="utf-8")
        else:
            value = load(args.subset)
    except BenchError as error:
        print(json.dumps(error.as_dict()), file=sys.stderr)
        return 2
    print(json.dumps({k: v for k, v in value.items() if k != "tasks"}, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
