"""T3 field missions' report: pairing against a baseline arm, bootstrap intervals, McNemar (FIELD-MISSIONS.md §3, §6).

    uv run python -m loci_bench.field_report --out OUT --baseline loci [--against BASE_OUT --decide primary --resamples 2000 --seed 0]

Reads every OUT/runs/<template>-s<seed>/<arm>/ run.json (status), scenario.json (hashed) and grades.json (field_grade's output)
and writes OUT/report.md (words: field_render) and OUT/report.json. Runs pair on (template, seed) only when both scenario.json files are byte-identical
(the same world and questions); questions pair on their slot (ask trigger, index, question id), so an arm that never saw a
thing is missing on that slot, never 0. Every row left unpaired is listed under `missing`, a unit that drops out of the pairing
(a scenario mismatch included), of the primary or of the McNemar test too.

The primary measure is `score_post_loss_memory`: the after-loss questions that need memory (`memory` true: not arithmetic
on the odometry, not a thing in view in the ask's own observation). The all-rows `score_post_loss` and the fixed-step
`score_fixed` are secondary; `memory_share` is the share of an arm's graded after-loss questions that needed memory.

grades.json keys this module relies on (all read defensively; an absent key is missing data, not zero):
- `questions`: [{trigger: "after_loss"|"fixed"|"end", slot, family, graded, memory, score (0..1 or null), covered,
  confidently_wrong, unknown}]; the pairing slot is (trigger, slot). Ungraded rows (plan questions) are left out of every share. A
  post-loss memory slot pairs only when both arms flagged it `memory`: the flag depends on what each agent had in view.
- `process`: {reground: [bool per compaction], reads_after_loss: [n per compaction], tokens_after_loss: [n per compaction],
  calls, tokens, dollars, seconds, compactions, unsure: {events, read_share}}; `reads_after_loss` and `reground_cost`
  (tokens_after_loss) are the per-run means over compactions; `unsure` counts the moments of doubt (a target lost, a blocked move,
  a goal change) and the share followed by a memory read (null share without events).
- `writes`: {remember_calls, things_per_remember, new_share, recall_calls, map_calls, refused} (zeros and nulls for an arm without loci).
- `outcome`: {<name>: number}; every numeric entry is reported and paired as `outcome.<name>`.
run.json's `status` ("complete" or not) is the completion; `grades.json`'s `complete` stands in when run.json is absent. A run
that is not complete, one with a `loss_mismatch` (the session was not cut at the planned steps) and one with a
`compaction_hook_mismatch` (an older run: the transcript's compactions and the hook's rows disagree) are listed under `warnings`.

Paired difference: per (template, seed) unit, the mean over the slots both arms answered of (arm - baseline) (run-level
measures: the two runs' difference); the report gives the mean over units with a 90% bootstrap interval resampling units
(seeded). The re-ground rate pairs the first compaction of each run's loss (the one the first post-loss question cannot yet
have cued) with an exact McNemar test; the per-arm re-ground rate pools every compaction.

The primary (field_stats; benchmarks/field/README.md) is judged on tasks: the mean paired difference with a 95% Student-t interval
and the stop rule (`sequential`: quick's two looks when the caller names their sizes, else the interval alone). The re-ground
share (`reground_share`) is judged the same way beside it: per task, the share of the run's losses after which the agent read
its memory before its next step, arm minus baseline, and so is the unsure-read share (`unsure_read_share`, over the tasks where
both arms met a moment of doubt). The confident-error guardrail rides every verdict: a `better` whose paired `confidently_wrong`
(point estimate) rose by more than 0.05 is "better (fails the confident-error guardrail)", not a win. `decided` names the tasks
and families of the deciding measure (`--decide`). An inert family (every arm at 0.95 or above) is dropped from the primary
and listed, as the families admission found predictable are (`dropped_families`: BENCH/families.json, one owner); an anchor
(both arms at 0.95 or above, or at 0.05 or below, on a task) is labelled and left out; per-template means sit beside the
interval. `--against BASE_OUT` reads the baseline arm's runs from another output (a code change) and
compares every arm of OUT with them. With the target `loci` as the baseline, `none` must rank below it
(the known-order check).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
from pathlib import Path

from .errors import BenchError
from .field_render import markdown
from .field_stats import PRIMARY, SATURATED, TYPE_I, bootstrap, mcnemar, sequential
from .field_types import SCENARIO

BENCH = Path(__file__).resolve().parents[1] / "field"
FAMILIES = "families.json"
POST, FIXED = ("after_loss",), ("fixed", "end")
RUN_MEASURES = ("compactions", "calls", "tokens", "dollars", "seconds")
WRITE_MEASURES = ("remember_calls", "things_per_remember", "new_share", "recall_calls", "map_calls", "refused")
DECIDE = ("primary", "reground_share", "unsure_read_share")   # the measures whose stop rule can decide an arm (`_compare`'s blocks)
KNOWN_BELOW = ("none",)   # arms that must rank below the target (the known-order check)


def _number(value) -> bool:
    return type(value) in (int, float) and math.isfinite(value)


def _mean(values) -> float | None:
    values = [v for v in values if _number(v)]
    return sum(values) / len(values) if values else None


def _json(path: Path):
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return value if isinstance(value, dict) else None


def dropped_families(bench: Path | None = None) -> list[str]:
    """The families admission found predictable by a constant answer (BENCH/families.json, plain family names): the primary
    leaves them out. The one reader of that file: field_bench and this module's CLI both call it."""
    try:
        found = json.loads(((bench or BENCH) / FAMILIES).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    return sorted(found.get("predictable", {})) if isinstance(found, dict) else []


def _scenario_hash(folder: Path) -> str | None:
    try:
        return hashlib.sha256((folder / SCENARIO).read_bytes()).hexdigest()
    except OSError:
        return None


def load(out: Path) -> list[dict]:
    """Every run folder: {template, seed, arm, memory, fingerprint, status, grades, scenario}; grades is None when grades.json is
    absent, scenario is the hash of scenario.json (None when absent), memory the arm's (from grades.json) and fingerprint the
    arm's (from run.json), each None when its file lacks it."""
    runs = []
    for folder in sorted(Path(out).glob("runs/*/*")):
        template, _, seed = folder.parent.name.rpartition("-s")
        if not folder.is_dir() or not seed.isdigit():
            continue
        meta, grades = _json(folder / "run.json") or {}, _json(folder / "grades.json")
        runs.append({"template": template, "seed": int(seed), "arm": folder.name, "grades": grades, "scenario": _scenario_hash(folder),
                     "memory": (grades or {}).get("memory"), "fingerprint": meta.get("fingerprint"),
                     "complete": (meta.get("status") == "complete") if meta else (grades or {}).get("complete"),
                     "status": meta.get("status") if meta else None, "loss_mismatch": meta.get("loss_mismatch"),
                     "hook_mismatch": meta.get("compaction_hook_mismatch")})
    return runs


def _slot(row: dict) -> tuple:
    return (row.get("trigger"), row.get("slot"))


def _questions(run: dict) -> list[dict]:
    """The graded question rows (a plan question is recorded, never graded: it is in no share)."""
    rows = (run["grades"] or {}).get("questions")
    return [r for r in rows if isinstance(r, dict) and r.get("graded") is not False] if isinstance(rows, list) else []


def _fraction(rows: list[dict], key: str) -> float | None:
    return _mean([float(bool(r[key])) for r in rows if key in r and r[key] is not None])


def _is_memory(row: dict, inert: tuple | list = ()) -> bool:
    """A post-loss question that needs memory, in a family the primary still counts (INERT families are dropped)."""
    return row.get("trigger") in POST and row.get("memory") is True and row.get("family") not in inert


def _slot_measures(rows: list[dict], inert: tuple | list = ()) -> dict:
    """The question measures of one set of question rows."""
    return {PRIMARY: _mean([r.get("score") for r in rows if _is_memory(r, inert)]),
            "score_post_loss": _mean([r.get("score") for r in rows if r.get("trigger") in POST]),
            "score_fixed": _mean([r.get("score") for r in rows if r.get("trigger") in FIXED]),
            "coverage": _fraction(rows, "covered"), "confidently_wrong": _fraction(rows, "confidently_wrong"),
            "unknown_share": _fraction(rows, "unknown")}


def _run_measures(run: dict) -> dict:
    """One run's scalar measures, absent ones left out."""
    grades = run["grades"] or {}
    process, writes, outcome = (grades.get(k) if isinstance(grades.get(k), dict) else {} for k in ("process", "writes", "outcome"))
    values = {"completion": None if run["complete"] is None else float(bool(run["complete"]))}
    values.update({k: process.get(k) for k in RUN_MEASURES})
    values.update({k: writes.get(k) for k in WRITE_MEASURES})
    values.update({name: _mean(process.get(key) if isinstance(process.get(key), list) else [])
                   for name, key in (("reads_after_loss", "reads_after_loss"), ("reground_cost", "tokens_after_loss"))})
    values.update({f"outcome.{k}": v for k, v in outcome.items()})
    return {k: v for k, v in values.items() if _number(v)}


def _reground(run: dict) -> list[bool]:
    value = ((run["grades"] or {}).get("process") or {}).get("reground")
    return [bool(x) for x in value] if isinstance(value, list) else []


def _unsure(run: dict) -> tuple[int, float | None]:
    """(moments of doubt, the share followed by a memory read) of one run: the share is None without a moment of doubt."""
    found = ((run["grades"] or {}).get("process") or {}).get("unsure")
    found = found if isinstance(found, dict) else {}
    events = found.get("events") if _number(found.get("events")) else 0
    return events, found.get("read_share") if events and _number(found.get("read_share")) else None


def inert_families(groups: dict[str, list[dict]]) -> list[str]:
    """Families every arm answers at SATURATED or above on the post-loss memory questions (two arms at least have them): no arm
    can lose there, so the primary leaves them out and the report lists them."""
    scores: dict[str, dict[str, list[float]]] = {}
    for arm, items in groups.items():
        for run in items:
            for q in _questions(run):
                if _is_memory(q) and _number(q.get("score")) and q.get("family"):
                    scores.setdefault(q["family"], {}).setdefault(arm, []).append(q["score"])
    return sorted(f for f, arms in scores.items() if len(arms) >= 2 and all(_mean(v) >= SATURATED for v in arms.values()))


def _arm_summary(runs: list[dict], inert: tuple | list = ()) -> dict:
    graded = [r for r in runs if r["grades"] is not None]
    rows = [q for r in graded for q in _questions(r)]
    per_run = [_run_measures(r) for r in runs]
    keys = sorted({k for m in per_run for k in m})
    regrounds = [x for r in graded for x in _reground(r)]
    families = sorted({q.get("family") for q in rows if q.get("family")})
    doubts = [_unsure(r) for r in graded]
    asked = [(n, share) for n, share in doubts if share is not None]
    return {"runs": len(runs), "graded": len(graded),
            **_slot_measures(rows, inert),
            "coverage_by_family": {f: _fraction([q for q in rows if q.get("family") == f], "covered") for f in families},
            "unsure_events": _mean([n for n, _ in doubts]),
            "unsure_read_share": sum(n * share for n, share in asked) / sum(n for n, _ in asked) if asked else None,
            "memory_share": _mean([float(q["memory"]) for q in rows if q.get("trigger") in POST and isinstance(q.get("memory"), bool)]),
            "reground_rate": _mean([float(x) for x in regrounds]), "reground_n": len(regrounds),
            "availability": {f: sum(any(q.get("family") == f for q in _questions(r)) for r in graded) / len(graded)
                             for f in families},
            **{k: _mean([m.get(k) for m in per_run]) for k in keys}}


def _pair(arm_run: dict, base_run: dict, inert: tuple | list = ()) -> tuple[dict, dict, tuple | None, set]:
    """(measure -> unit difference, slot counts, the two arms' primary means, the primary's families) for one (template, seed):
    slots both arms answered, run measures both have. The primary pairs the post-loss slots both arms flagged `memory`, in no inert
    family; its two means (None without a pair) tell an anchor."""
    arm_q, base_q = ({_slot(q): q for q in _questions(r)} for r in (arm_run, base_run))
    shared = sorted(arm_q.keys() & base_q.keys(), key=str)
    diffs, means = {}, None
    left = _slot_measures([arm_q[s] for s in shared], inert)
    right = _slot_measures([base_q[s] for s in shared], inert)
    both_scored = [s for s in shared if _number(arm_q[s].get("score")) and _number(base_q[s].get("score"))]
    for name, trigger in (("score_post_loss", POST), ("score_fixed", FIXED)):
        pairs = [(arm_q[s]["score"], base_q[s]["score"]) for s in both_scored if arm_q[s].get("trigger") in trigger]
        if pairs:
            diffs[name] = _mean([a - b for a, b in pairs])
    shared_memory = [s for s in both_scored if _is_memory(arm_q[s], inert) and _is_memory(base_q[s], inert)]
    memory = [(arm_q[s]["score"], base_q[s]["score"]) for s in shared_memory]
    if memory:
        diffs[PRIMARY] = _mean([a - b for a, b in memory])
        means = (_mean([a for a, _ in memory]), _mean([b for _, b in memory]))
    for name in ("coverage", "confidently_wrong", "unknown_share"):
        if left[name] is not None and right[name] is not None:
            diffs[name] = left[name] - right[name]
    a, b = _run_measures(arm_run), _run_measures(base_run)
    diffs.update({k: a[k] - b[k] for k in a.keys() & b.keys()})
    return diffs, {"only_arm": len(arm_q.keys() - base_q.keys()), "only_baseline": len(base_q.keys() - arm_q.keys())}, means, {arm_q[s].get("family") for s in shared_memory}


def _anchor(means: tuple | None) -> bool:
    """Both arms at the ceiling or both at the floor on the task: it tells nothing about the difference."""
    return means is not None and (all(m >= SATURATED for m in means) or all(m <= 1 - SATURATED for m in means))


def _unit(run: dict) -> tuple:
    return run["template"], run["seed"]


def _compare(arm: str, arm_runs: list[dict], base_runs: list[dict], baseline: str, inert: list[str], *, resamples: int, seed: int,
             against: bool, looks: tuple[int, ...] | None = None, decide: str = "primary") -> tuple[dict, dict, list[dict]]:
    """One arm paired with the baseline on (template, seed): (paired block, re-ground test, missing rows). Two runs pair only
    when their scenario.json are byte-identical: a task whose world or questions changed between the runs is not the same task,
    and is a missing row. Anchors (an arm pair both at the ceiling or both at the floor on a task) are labelled and left out of
    the primary's statistics. With AGAINST the baseline is another output's runs, so units only it has are not missing, they are
    not in this comparison. The three measures that can decide (primary, re-ground share, unsure-read share) share the stop rule
    and the confident-error guardrail; `decided` names the tasks and families of the one DECIDE names."""
    graded = {_unit(r): r for r in arm_runs if r["grades"] is not None}
    base = {_unit(r): r for r in base_runs if r["grades"] is not None}
    units = sorted(u for u in graded.keys() & base.keys() if graded[u]["scenario"] is not None and graded[u]["scenario"] == base[u]["scenario"])
    missing = [{"template": t, "seed": s, "arm": arm, "reason": f"no graded baseline run ({baseline})"}
               for t, s in sorted(graded.keys() - base.keys())]
    missing += [{"template": t, "seed": s, "arm": arm, "reason": f"scenario.json differs between {arm} and {baseline}: not the same task, not paired"}
                for t, s in sorted((graded.keys() & base.keys()) - set(units))]
    if not against:
        missing += [{"template": t, "seed": s, "arm": baseline, "reason": f"no graded run of {arm}"}
                    for t, s in sorted(base.keys() - graded.keys())]
    results = {u: _pair(graded[u], base[u], inert) for u in units}
    anchors = [u for u in units if _anchor(results[u][2])]
    slots = {"only_arm": sum(c["only_arm"] for _, c, *_ in results.values()),
             "only_baseline": sum(c["only_baseline"] for _, c, *_ in results.values())}
    block: dict = {"pairs": len(units), "unpaired_slots": slots}
    for name in sorted({k for d, *_ in results.values() for k in d}):
        values = [results[u][0][name] for u in units if name in results[u][0] and not (name == PRIMARY and u in anchors)]
        interval = bootstrap(values, resamples, seed)
        block[name] = {"n": len(values), "diff": _mean(values), "lo": interval[1] if interval else None,
                       "hi": interval[2] if interval else None}
    counted = [u for u in units if PRIMARY in results[u][0] and u not in anchors]
    values = [results[u][0][PRIMARY] for u in counted]
    planned = len({_unit(r) for r in arm_runs})
    guard = (block.get("confidently_wrong") or {}).get("diff")
    block["primary"] = {**sequential(values, planned, looks, guard),
                        "by_template": {t: {"n": sum(u[0] == t for u in counted),
                                            "diff": _mean([results[u][0][PRIMARY] for u in counted if u[0] == t])}
                                        for t in sorted({u[0] for u in counted})},
                        "anchors": [{"template": u[0], "seed": u[1], "arm": results[u][2][0], "baseline": results[u][2][1]}
                                    for u in anchors]}
    missing += [{"template": u[0], "seed": u[1], "arm": arm, "reason": (
        f"no post-loss memory question both {arm} and {baseline} answered: dropped from the primary pairing")}
        for u in units if PRIMARY not in results[u][0]]
    first, shares, doubts = [], [], []
    for u in units:
        a, b = _reground(graded[u]), _reground(base[u])
        if a and b:
            first.append((a[0], b[0]))
            shares.append((u, sum(a) / len(a) - sum(b) / len(b)))
        else:
            missing += [{"template": u[0], "seed": u[1], "arm": who, "reason": "no compaction: dropped from the re-ground test"}
                        for who, found in ((arm, a), (baseline, b)) if not found]
        x, y = _unsure(graded[u])[1], _unsure(base[u])[1]
        if x is not None and y is not None:             # a task where an arm met no doubt is not in this share (its n says how many are)
            doubts.append((u, x - y))
    block["reground_share"] = sequential([v for _, v in shares], planned, looks, guard)
    block["unsure_read_share"] = sequential([v for _, v in doubts], planned, looks, guard)
    on = {"primary": counted, "reground_share": [u for u, _ in shares], "unsure_read_share": [u for u, _ in doubts]}[decide]
    block["decided"] = {"measure": decide, "n": len(on), "families": sorted({f for u in on for f in results[u][3] if f})}
    arm_only, baseline_only = sum(a and not b for a, b in first), sum(b and not a for a, b in first)
    return block, {"pairs": len(first), "arm_only": arm_only, "baseline_only": baseline_only,
                   "p": mcnemar(arm_only, baseline_only)}, missing


def known_order(paired: dict, baseline: str, base_runs: list[dict]) -> dict | None:
    """The known-order check (quality card): with a loci arm as the baseline (its runs' `memory` is "loci", whatever it is
    called: an output recorded before the arms were cut to one has `loci-rule`), `none` must rank below it, the 95% interval
    below 0. None when the baseline is not a loci arm or `none` is not in the comparison; a check that ranks against expectation
    means no claim stands."""
    arms = {arm: paired[arm]["primary"] for arm in KNOWN_BELOW if arm in paired}
    if {r["memory"] for r in base_runs if r["memory"]} != {"loci"} or not arms:
        return None
    ranked = {arm: {"mean": p["mean"], "lo": p["lo"], "hi": p["hi"], "below": p["hi"] is not None and p["hi"] < 0}
              for arm, p in arms.items()}
    return {"target": baseline, "arms": ranked, "holds": all(r["below"] for r in ranked.values())}


def report(out: str | Path, baseline: str, *, resamples: int = 2000, seed: int = 0, against: str | Path | None = None,
           predictable: list[str] | None = None, looks: tuple[int, ...] | None = None, decide: str = "primary") -> dict:
    """The comparison of every arm in OUT against BASELINE, as a dict (report.json's content). With AGAINST (another output)
    the baseline arm's runs are read from there and every arm of OUT, one named BASELINE too, is compared with them: a code
    change, or a baseline reused from a cache. PREDICTABLE are the families the primary leaves out (`dropped_families`), LOOKS
    the pairs at each look of the stop rule (None: a single look, the interval alone decides). DECIDE is the measure the report
    leads with (`decided on N tasks, families F`; one of DECIDE)."""
    if decide not in DECIDE:
        raise BenchError("invalid_config", f"{decide!r} is not a deciding measure", where="decide", allowed=list(DECIDE))
    runs = load(Path(out))
    source = load(Path(against)) if against else runs
    by_arm: dict[str, list[dict]] = {}
    for run in runs:
        by_arm.setdefault(run["arm"], []).append(run)
    base_runs = [r for r in source if r["arm"] == baseline]
    if not base_runs:
        raise BenchError("unknown_arm", f"no runs of the baseline arm {baseline!r}" + (f" in {against}" if against else ""),
                        where="baseline", allowed=sorted({r["arm"] for r in source}))
    label = f"{baseline}@base" if against else baseline
    groups = {**by_arm, label: base_runs} if against else by_arm
    inert = inert_families({arm: [r for r in items if r["grades"] is not None] for arm, items in groups.items()})
    inert = sorted(set(inert) | set(predictable or ()))
    every = runs + base_runs if against else runs
    missing = [{"template": r["template"], "seed": r["seed"], "arm": r["arm"], "reason": "no grades.json"}
               for r in every if r["grades"] is None]
    paired, tests = {}, {}
    for arm, items in sorted(by_arm.items()):
        if arm == baseline and not against:
            continue
        paired[arm], tests[arm], found = _compare(arm, items, base_runs, baseline, inert, resamples=resamples, seed=seed,
                                                  against=bool(against), looks=looks, decide=decide)
        missing += found
    warnings = []
    for r in every:
        who = {"template": r["template"], "seed": r["seed"], "arm": r["arm"]}
        warnings += [{**who, key: r[field]} for key, field in (("compaction_hook_mismatch", "hook_mismatch"), ("loss_mismatch", "loss_mismatch"))
                     if r[field]]
        if r["status"] not in (None, "complete"):
            warnings.append({**who, "status": r["status"]})
    if against:             # one name is not one arm across two outputs: the fingerprints say whether it is
        base_print = {_unit(r): r["fingerprint"] for r in base_runs}
        warnings += [{"template": r["template"], "seed": r["seed"], "arm": r["arm"],
                      "arm_differs_from_against": f"fingerprint {r['fingerprint'][:12]} here, {base_print[_unit(r)][:12]} in {against}"}
                     for r in by_arm.get(baseline, []) if r["fingerprint"] and base_print.get(_unit(r)) not in (None, r["fingerprint"])]
    return {"baseline": baseline, "decide": decide, "against": str(against) if against else None, "resamples": resamples, "seed": seed,
            "arms": {arm: _arm_summary(items, inert) for arm, items in sorted(groups.items())},
            "inert_families": inert, "predictable_families": sorted(predictable or ()), "paired": paired, "mcnemar_reground": tests,
            "known_order": known_order(paired, baseline, base_runs), "type_i_error": TYPE_I if looks else 0.05,
            "missing": list({json.dumps(m, sort_keys=True): m for m in missing}.values()), "warnings": warnings}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--baseline", required=True, help="the arm every other arm is paired against")
    parser.add_argument("--against", type=Path, help="another output: the baseline arm's runs are read from there")
    parser.add_argument("--decide", choices=DECIDE, default="primary", help="the measure the report leads with")
    parser.add_argument("--resamples", type=int, default=2000)
    parser.add_argument("--seed", type=int, default=0)
    args = parser.parse_args(argv)
    try:
        value = report(args.out, args.baseline, resamples=args.resamples, seed=args.seed, against=args.against,
                       predictable=dropped_families(), decide=args.decide)
    except BenchError as error:
        print(json.dumps(error.as_dict()), file=sys.stderr)
        return 2
    (args.out / "report.json").write_text(json.dumps(value, indent=1) + "\n", encoding="utf-8")
    (args.out / "report.md").write_text(markdown(value), encoding="utf-8")
    print(f"wrote {args.out / 'report.md'} and report.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
