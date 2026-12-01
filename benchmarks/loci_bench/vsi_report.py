"""The VSI tier's report (benchmarks/missions/vsi-tier-plan.md §4, §5, §7), from the graded runs of a vsi_bench output.

    report(out) -> dict      reads OUT/{loop,context}/runs/<package>-s0/<arm>/grades.json and asks.jsonl (the run's own record of
                             what it asked, with each question's core flag; never the shared package, which a later run may rebuild);
                             writes OUT/report.json and OUT/report.md

The score of a question is field_grade's, which for a VSI-Bench row is the official VSI-Bench rule (question_score picks vsi_score);
nothing is scored again here. Runs pair by (video, question id): field_report keys a slot by (trigger, slot), and the `context` arm's
end ask is not the loop arms' after-loss ask, so this report pairs on the id alone, as a recorded row's slot already is. Per arm:
- three sets of questions: the CORE (the primary: counting and first-appearance order, subset.json), the EXTENDED rest and ALL,
  each with micro and macro scores (the mean of the types present, printed with them: ARKitScenes has no appearance order), the 95%
  bootstrap over videos, the types and the datasets;
- calibration (coverage, confidently wrong, unknown) and cost (dollars, calls, tokens per question).
Paired, per arm against the baseline (the first arm, `loci`): the mean over videos of the per-video mean difference on the
questions both answered, with a 95% Student-t interval (the video is the unit; a per-question interval would overstate what a dozen
videos show). `known_order`: `none` must rank below the baseline with the interval below 0, else "inconclusive" (at
a dozen videos the resolution is coarse: the next step is to extend to 24 videos, not a failure of the tier). `context` (every
keyframe in context, no loss) gives two more differences: (arm - none), what memory brings back, and (context - arm), what is still
lost. Anchors stay in the statistics; the report counts how many videos field_report's rule (both arms at or below 0.05 or at or above
0.95) would have dropped. The leave-one-scene-out constant is the reference every report carries."""
from __future__ import annotations

import json
import statistics
from pathlib import Path

from . import field_stats, vsi_data, vsi_score
from .errors import BenchError

BASELINE = "loci"
CONTEXT = "context"
KNOWN_BELOW = ("none",)
PLANS = ("loop", CONTEXT)


def _json(path: Path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def asked(folder: Path) -> dict[str, bool]:
    """Question id -> core, for every question the run in FOLDER asked (its asks.jsonl)."""
    path = folder / "asks.jsonl"
    if not path.is_file():
        return {}
    asks = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    return {q["id"]: bool(q.get("core")) for ask in asks for q in ask.get("questions") or []}


def collect(out: Path) -> tuple[list[dict], list[str]]:
    """(rows, warnings): one row per asked graded question of every run, {arm, video, id, type, score, core, trigger, covered,
    confidently_wrong, unknown, dollars...}; a run that did not complete is a warning, never a zero. A question's core flag is the
    one the run asked it with (asks.jsonl): a package rebuilt later for another question set must not change a recorded score."""
    rows, warnings = [], []
    for plan in PLANS:
        if not _json(out / plan / "plan.json"):
            continue
        for folder in sorted((out / plan).glob("runs/*/*")):
            video, _, _ = folder.parent.name.rpartition("-s")
            grades, meta = _json(folder / "grades.json"), _json(folder / "run.json") or {}
            if meta.get("status") not in (None, "complete") or grades is None:
                warnings.append(f"{video}/{folder.name}: {meta.get('status') or 'not run'}{': ' + meta['error'] if meta.get('error') else ''}")
            if grades is None or meta.get("status") not in (None, "complete"):
                continue                                 # unanswered questions of an unfinished run would count as zeros
            core = asked(folder)
            if not core:
                warnings.append(f"{video}/{folder.name}: no asks.jsonl, so no question's core flag is known: not scored")
            per = max(len(grades["questions"]), 1)
            cost = {k: (grades.get("process") or {}).get(k) for k in ("dollars", "calls", "tokens", "seconds")}
            for q in grades["questions"]:
                if q.get("graded") and q["id"] in core:
                    rows.append({"arm": grades["arm"], "plan": plan, "video": video, "id": q["id"], "type": str(q["family"]).removeprefix("vsi:"),
                                 "score": q["score"], "core": core[q["id"]], "trigger": q["trigger"], "covered": q["covered"],
                                 "confidently_wrong": q["confidently_wrong"], "unknown": q["unknown"], "answered": q["answered"],
                                 "cost": {k: (v / per if isinstance(v, (int, float)) else None) for k, v in cost.items()}})
    return rows, warnings


def _share(values: list) -> float | None:
    values = [v for v in values if v is not None]
    return round(sum(map(float, values)) / len(values), 4) if values else None


def _score(rows: list[dict]) -> dict:
    done = vsi_score.aggregate(rows)
    low_high = vsi_score.bootstrap(rows)
    return {"n": done["n"], "videos": len({r["video"] for r in rows}), "micro": _round(done["micro"]), "macro": _round(done["macro"]),
            "macro_ci95": [_round(low_high[0]), _round(low_high[1])] if low_high else None,
            "types": {t: {"n": c["n"], "score": _round(c["score"])} for t, c in done["by_type"].items()}}


def _round(value: float | None) -> float | None:
    return None if value is None else round(value, 4)


def arm_block(rows: list[dict]) -> dict:
    sets = {"core": [r for r in rows if r["core"]], "extended": [r for r in rows if not r["core"]], "all": rows}
    block = {name: _score(chosen) for name, chosen in sets.items()}
    block["by_dataset"] = {d: _score([r for r in rows if r["dataset"] == d]) for d in sorted({r["dataset"] for r in rows})}
    block["calibration"] = {"covered": _share([r["covered"] for r in rows]), "confidently_wrong": _share([r["confidently_wrong"] for r in rows]),
                            "unknown": _share([r["unknown"] for r in rows]), "answered": _share([r["answered"] for r in rows])}
    block["per_question"] = {k: _share([r["cost"][k] for r in rows]) for k in ("dollars", "calls", "tokens", "seconds")}
    return block


def per_video(rows: list[dict], arm: str, only_core: bool) -> dict[str, dict[str, float]]:
    """video -> {question id: score} of ARM's rows (the core ones, or all)."""
    found: dict[str, dict[str, float]] = {}
    for r in rows:
        if r["arm"] == arm and (r["core"] or not only_core):
            found.setdefault(r["video"], {})[r["id"]] = r["score"]
    return found


def difference(rows: list[dict], left: str, right: str, only_core: bool = True) -> dict:
    """LEFT minus RIGHT: per video the mean over the questions both answered, then the mean over videos with a 95% t interval."""
    a, b = per_video(rows, left, only_core), per_video(rows, right, only_core)
    diffs, anchors = [], 0
    for video in sorted(set(a) & set(b)):
        shared = sorted(set(a[video]) & set(b[video]))
        if not shared:
            continue
        x, y = statistics.fmean(a[video][i] for i in shared), statistics.fmean(b[video][i] for i in shared)
        diffs.append(x - y)
        anchors += (x >= field_stats.SATURATED and y >= field_stats.SATURATED) or (x <= 1 - field_stats.SATURATED and y <= 1 - field_stats.SATURATED)
    interval = field_stats.t_interval(diffs)
    return {"videos": len(diffs), "mean": _round(interval[0]) if interval else (_round(diffs[0]) if diffs else None),
            "ci95": [_round(interval[1]), _round(interval[2])] if interval else None, "anchors_field_report_would_drop": anchors,
            "decision": ("n/a" if interval is None else "better" if interval[1] > 0 else "worse" if interval[2] < 0 else "inconclusive"),
            "sd": _round(statistics.stdev(diffs)) if len(diffs) > 1 else None}


def constant_reference(rows: list[dict], data: str | Path | None = None) -> dict | None:
    """The leave-one-scene-out constant's official score on the same question ids (core and all), or None without the dataset."""
    if not rows or not vsi_data.available(data):
        return None
    ids = {r["id"] for r in rows}
    debiased = [r for r in vsi_data.questions(data) if str(r["id"]) not in vsi_data.pruned(data)]
    scored = [{"type": r["question_type"], "score": s, "video": r["scene_name"], "core": f"vsi-{r['id']}" in {i for i in ids}}
              for r, s in zip(debiased, vsi_score.constant_scores(debiased), strict=True) if f"vsi-{r['id']}" in ids]
    return {"core": _score([r for r in scored if r["core"]]), "all": _score(scored)}


def build(out: str | Path, baseline: str = BASELINE, data: str | Path | None = None, subset: dict | None = None) -> dict:
    """The report of OUT (module docstring), written to OUT/report.json and report.md. SUBSET (subset.json) names each video's dataset."""
    out = Path(out)
    rows, warnings = collect(out)
    datasets = {t["id"]: t["dataset"] for t in (subset or {}).get("tasks", [])}
    for r in rows:
        r["dataset"] = datasets.get(r["video"], "unknown")
    arms = sorted({r["arm"] for r in rows}, key=lambda a: (a != baseline, a))
    if rows and baseline not in arms:                          # an output with no rows reports nothing; one with other arms is not compared to a ghost
        raise BenchError("unknown_arm", f"no rows of the baseline arm {baseline!r} in {out}", where="baseline", allowed=arms)
    pair = lambda x, y: {"core": difference(rows, x, y), "all": difference(rows, x, y, False)}
    value: dict = {"baseline": baseline, "arms": {arm: arm_block([r for r in rows if r["arm"] == arm]) for arm in arms},
                   "warnings": warnings, "paired": {}, "reference": {"constant": constant_reference(rows, data)}}
    for arm in arms:
        entry: dict = {}
        if arm != baseline:
            entry["vs_baseline"] = pair(arm, baseline)
        if arm not in ("none", CONTEXT) and "none" in arms:
            entry["minus_none"] = pair(arm, "none")                    # what memory brings back after the loss
        if arm != CONTEXT and CONTEXT in arms:
            entry["context_minus_arm"] = pair(CONTEXT, arm)            # what is still lost against keeping every keyframe
        value["paired"][arm] = entry
    value["known_order"] = {}
    for arm in KNOWN_BELOW:
        d = value["paired"].get(arm, {}).get("vs_baseline", {}).get("core")
        if d:
            value["known_order"][arm] = ("ok" if d["decision"] == "worse" else "inconclusive: extend to 24 videos" if d["decision"] in ("inconclusive", "n/a")
                                         else "VIOLATED: " + d["decision"])
    (out / "report.json").write_text(json.dumps(value, indent=1) + "\n", encoding="utf-8")
    (out / "report.md").write_text(markdown(value), encoding="utf-8")
    return value


def markdown(value: dict) -> str:
    cell = lambda x: "-" if x is None else f"{x:.3f}"
    lines = ["# VSI tier report", "", f"Baseline: `{value['baseline']}`. Core = the primary (counting and first-appearance order).", "",
             "| arm | core n | core micro | core macro (95% over videos) | extended macro | all macro | calibration: confidently wrong / unknown |",
             "| --- | --- | --- | --- | --- | --- | --- |"]
    for arm, b in value["arms"].items():
        ci = b["core"]["macro_ci95"]
        lines.append(f"| {arm} | {b['core']['n']} ({b['core']['videos']} videos) | {cell(b['core']['micro'])} | {cell(b['core']['macro'])}"
                     f"{f' [{cell(ci[0])}, {cell(ci[1])}]' if ci else ''} | {cell(b['extended']['macro'])} | {cell(b['all']['macro'])} | "
                     f"{cell(b['calibration']['confidently_wrong'])} / {cell(b['calibration']['unknown'])} |")
    lines += ["", "## Paired, per video (mean, 95% t interval; the video is the unit)", ""]
    for arm, blocks in value["paired"].items():
        for name, pair in blocks.items():
            for scope, d in pair.items():
                lines.append(f"- {arm} {name} ({scope}): {cell(d['mean'])} {d['ci95'] if d['ci95'] else ''} over {d['videos']} videos, "
                             f"{d['decision']}; field_report's anchor rule would drop {d['anchors_field_report_would_drop']}")
    lines += ["", "## Known order", ""] + [f"- {arm}: {state}" for arm, state in value["known_order"].items()]
    if value["reference"]["constant"]:
        c = value["reference"]["constant"]
        lines += ["", f"Leave-one-scene-out constant: core {cell(c['core']['micro'])} micro, all {cell(c['all']['micro'])} micro."]
    lines += ["", "## Warnings", ""] + [f"- {w}" for w in value["warnings"]]
    return "\n".join(lines) + "\n"
