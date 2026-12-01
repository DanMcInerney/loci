"""Arms against each other on one fixed set of memory questions (MEMORY-INTERFACE §8; read after the runs; writes nothing).

    uv run python benchmarks/stbench/arms.py REFERENCE_RUN --data DATA NAME=RUN[,RUN...] [NAME=RUN ...] [--pairs X:Y,...]

An arm given several runs (replicates, or slices of different cases) scores each question by its mean over the runs
that have its case, and its tokens a case by their mean; with replicates its fixed-set mean is also printed run by run,
the spread a single run hides. Several references (one a slice) are given the same way: a case's fixed set comes from
the reference run that has it.

The fixed set is the memory questions (compaction.MEMORY's families, answerable, with evidence frames) whose evidence the
REFERENCE run's own compactions removed before they were asked: the same questions for every arm, whatever each arm's own
compactions did, so two arms are compared on one set, paired per question. Only cases every run finished are read.
Printed, per arm:
- compactions a case;
- input tokens and their ratio to the reference;
- loci calls and records (`remember` calls) a frame;
- loci's refusals.

Then:
- the fixed set's mean per arm;
- each pair's paired difference with a 95% t interval over questions, and over cases (each case's mean difference, so a
  case with many questions does not count many times);
- every memory question by family;
- each pair's input tokens, paired by case.
"""
from __future__ import annotations

import argparse
import collections
import json
import statistics
import sys
from pathlib import Path

from scipy import stats

from loci_bench.stbench_journal import calls_path, is_record, summary_path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from compaction import MEMORY, compactions, scores


def interval(values: list[float]) -> str:
    """The mean with its 95% Student-t interval, or the mean alone when there are fewer than two values."""
    if len(values) < 2:
        return f"{statistics.mean(values):+.3f}" if values else "n/a"
    m, s = statistics.mean(values), statistics.stdev(values)
    h = stats.t.ppf(0.975, len(values) - 1) * s / len(values) ** 0.5
    return f"{m:+.3f} [{m - h:+.3f}, {m + h:+.3f}]"


def use(case: Path) -> collections.Counter:
    """Frames served, loci calls, records (`remember` calls) and loci's refusals in one case's journal."""
    out = collections.Counter()
    for line in calls_path(case).read_text(encoding="utf-8").splitlines():
        e = json.loads(line)
        if e.get("event") == "served" and e.get("kind") == "frame":
            out["frames"] += 1
        elif e.get("event") == "memory_call":
            out["calls"] += 1
            out["records"] += is_record(e)
            text = str(e.get("result") or "")
            out["refusals"] += '"error"' in text and '"where"' in text
    return out


def memory_questions(data: Path, case: str) -> list[tuple[str, str, int, int]]:
    """(qid, family, last evidence frame, frame asked), case numbering, for the case's answerable memory questions."""
    private = data / "private" / case
    meta = json.loads((private / "case.json").read_text(encoding="utf-8"))
    k0, n = meta["k0"], meta["k1"] - meta["k0"]
    asked = {json.loads(line)["qid"]: json.loads(line) for line in (private / "questions.jsonl").read_text(encoding="utf-8").splitlines()}
    out = []
    for line in (private / "gold.jsonl").read_text(encoding="utf-8").splitlines():
        g = json.loads(line)
        if g["family"] not in MEMORY or g.get("slice") == "unknown" or not g.get("evidence_k"):
            continue
        q = asked.get(g["qid"], {})
        at = q["decision_k"] - k0 if q.get("when") == "during" and q.get("decision_k") is not None else n
        out.append((g["qid"], g["family"], max(g["evidence_k"]) - k0, at))
    return out


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="arms.py", description=__doc__.splitlines()[0])
    p.add_argument("reference", help="RUN, or RUN,RUN,... for several slices: a case's reference is the run that has it")
    p.add_argument("--data", type=Path, required=True)
    p.add_argument("arms", nargs="+", help="NAME=RUN or NAME=RUN,RUN,... (replicates or slices: a question's score is its "
                                           "mean over the arm's runs that have its case)")
    p.add_argument("--pairs", default="", help="X:Y,... : X minus Y")
    a = p.parse_args(argv)
    arms = {name: [Path(run) for run in runs.split(",")] for name, runs in (item.split("=", 1) for item in a.arms)}
    runs = {"ref": [Path(run) for run in a.reference.split(",")], **arms}
    finished = lambda run, case: (run / "cases" / case / "rows.jsonl").exists()
    named = sorted({c.name for ref in runs["ref"] for c in (ref / "cases").iterdir()})
    cases = [c for c in named if all(any(finished(r, c) for r in group) for group in runs.values())]
    print(f"{len(cases)} cases with a finished run in every arm; runs " + ", ".join(f"{name} {len(group)}" for name, group in runs.items()))
    fixed = collections.defaultdict(dict)          # arm -> {(case, qid): mean score over its runs}
    each = collections.defaultdict(lambda: collections.defaultdict(dict))   # arm -> run index -> {(case, qid): score}
    family = collections.defaultdict(lambda: collections.defaultdict(list))
    tokens = collections.defaultdict(dict)         # arm -> {case: mean input tokens over its runs}
    totals = collections.defaultdict(collections.Counter)
    for case in cases:
        ref_compactions = compactions(next(r for r in runs["ref"] if finished(r, case)) / "cases" / case)
        questions = memory_questions(a.data, case)
        for name, group in runs.items():
            got, ins = [], []
            present = [(i, run) for i, run in enumerate(group) if finished(run, case)]
            for i, run in present:
                d = run / "cases" / case
                got.append(scores(d))
                ins.append(json.loads(summary_path(d).read_text(encoding="utf-8"))["tokens"]["in"])
                totals[name]["runs"] += 1
                totals[name]["compactions"] += len(compactions(d))
                totals[name].update(use(d) if name != "ref" else {})
                for qid, _, last, at in questions:
                    if qid in got[-1] and any(last < c <= at for c in ref_compactions):
                        each[name][i][(case, qid)] = got[-1][qid]
            tokens[name][case] = statistics.mean(ins)
            for qid, fam, last, at in questions:
                answered = [g[qid] for g in got if qid in g]
                if len(answered) != len(present):
                    continue
                family[name][fam].append(statistics.mean(answered))
                if any(last < c <= at for c in ref_compactions):
                    fixed[name][(case, qid)] = statistics.mean(answered)
    ref_tokens = sum(tokens["ref"].values())
    print("\nper arm (summed over its runs; tokens a case are the mean over the runs that have it):")
    for name in runs:
        t, n = totals[name], max(1, totals[name]["runs"])
        frames = max(1, t["frames"])
        line = (f"  {name:8s} compactions a case {t['compactions'] / n:.1f}; input tokens {sum(tokens[name].values()) / 1e6:.1f}M "
                f"({sum(tokens[name].values()) / ref_tokens:.2f}x the reference)")
        if name != "ref":
            line += f"; loci calls a frame {t['calls'] / frames:.3f}, records a frame {t['records'] / frames:.3f}, refusals {t['refusals']}"
        print(line)
    keys = sorted(set.intersection(*(set(fixed[name]) for name in runs)))
    print(f"\nthe fixed set: {len(keys)} memory questions whose evidence the reference's compactions removed")
    for name, group in runs.items():
        if not keys:
            print(f"  {name}: none")
            continue
        spread = [statistics.mean(each[name][i][k] for k in keys) for i in range(len(group)) if all(k in each[name][i] for k in keys)]
        print(f"  {name:8s} mean {statistics.mean(fixed[name][k] for k in keys):+.3f}"
              + (f"   each run: {', '.join(f'{s:+.3f}' for s in spread)}" if len(group) > 1 else ""))
    pairs = [tuple(pair.split(":")) for pair in a.pairs.split(",") if pair] or [(name, "ref") for name in arms]
    for x, y in pairs:
        diffs = [fixed[x][k] - fixed[y][k] for k in keys]
        by_case = collections.defaultdict(list)
        for (case, _), d in zip(keys, diffs):
            by_case[case].append(d)
        print(f"  {x} minus {y}: over questions {interval(diffs)}; over cases {interval([statistics.mean(v) for v in by_case.values()])}")
    print("\nevery memory question, by family (mean over replicates):")
    for fam in MEMORY:
        n = len(family["ref"][fam])
        if n:
            print(f"  {fam:15s} n {n:3d}  " + "  ".join(f"{name} {statistics.mean(family[name][fam]):+.3f}" for name in runs))
    print("\ninput tokens, paired by case (millions, the mean over replicates):")
    for x, y in pairs:
        print(f"  {x} minus {y}: {interval([(tokens[x][c] - tokens[y][c]) / 1e6 for c in cases])}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
