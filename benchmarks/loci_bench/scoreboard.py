"""The scoreboard: every registered benchmark run's scores, token use and speed, read from its own output folder. The registry is
benchmarks/runs.toml; the result is benchmarks/scoreboard.md. A reader only: nothing is written into a run.

    uv run python -m loci_bench.scoreboard            # print the markdown
    uv run python -m loci_bench.scoreboard --write    # write benchmarks/scoreboard.md

A VSI-Bench row is one arm of a vsi_bench output, scored on its complete runs only (vsi_report's rows; a run cut off is counted,
never scored): the core questions' micro score and the per-video macro with its bootstrap interval. A SpatiotemporalBench row is one
`stbench eval` results.json: each map's headline with its interval. Tokens are per unit (one video's run, or one case): input with
cache reads and writes included, the share of it read from cache, and output. Time is a unit's median wall time; cost is the dollars
the solver reported.

The page opens with the latest run of each model (FAMILIES) and effort, without loci and with it, per benchmark: the newest by date
among the registered runs that are not a `variant` (another protocol: more keyframes, forced compaction, a different video set)."""
from __future__ import annotations

import argparse
import json
import statistics
import sys
import tomllib
from pathlib import Path

from . import vsi_report, vsi_score

ROOT = Path(__file__).resolve().parents[2]
REGISTRY = ROOT / "benchmarks" / "runs.toml"
MAPS = ("apartment_a", "downtown_a", "warehouse_a")
FAMILIES = ("haiku", "sonnet", "opus", "luna", "sol", "astra")
EFFORTS = ("low", "medium", "high", "xhigh", "max", "-")
CODEX = ("luna", "sol", "astra")


def _json(path: Path) -> dict | None:
    return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else None


def _usage(tokens_in: list[float], cached: list[float], out: list[float], seconds: list[float], dollars: list[float]) -> dict:
    mean = lambda xs: statistics.fmean(xs) if xs else None
    total_in = sum(tokens_in)
    return {"tokens_in": mean(tokens_in), "cached": (sum(cached) / total_in) if total_in else None, "tokens_out": mean(out),
            "seconds": statistics.median(seconds) if seconds else None, "dollars": mean(dollars), "dollars_total": sum(dollars) if dollars else None}


def vsi_rows(entry: dict, base: Path = Path()) -> list[dict]:
    """One row per arm of the vsi_bench output ENTRY["out"] (its loop and context plans)."""
    out = base / entry["out"]
    runs: dict[str, list[tuple[str, dict, dict]]] = {}
    planned: dict[str, int] = {}
    meta: dict = {}
    for plan in vsi_report.PLANS:
        plan_value = _json(out / plan / "plan.json")
        if not plan_value:
            continue
        meta = {"model": plan_value["model"], "effort": plan_value["effort"]}
        for item in plan_value.get("runs") or []:                       # a run the budget skipped has no folder, but was planned
            planned[item["arm"]] = planned.get(item["arm"], 0) + 1
        for folder in sorted((out / plan).glob("runs/*/*")):
            runs.setdefault(folder.name, []).append((folder.parent.name.rpartition("-s")[0], _json(folder / "run.json") or {},
                                                     _json(folder / "grades.json") or {}))
    if not runs:
        return [{"benchmark": "vsi", **entry, "missing": True}]
    started = sorted(run["started_at"] for played in runs.values() for _, run, _ in played if run.get("started_at"))
    scored, _ = vsi_report.collect(out)
    rows = []
    for arm, played in sorted(runs.items()):
        complete = [(video, run, grades) for video, run, grades in played if run.get("status") == "complete" and grades]
        videos = {video for video, _, _ in complete}
        core = [r for r in scored if r["arm"] == arm and r["core"] and r["video"] in videos]
        done = vsi_score.aggregate(core) if core else None
        low_high = vsi_score.bootstrap(core) if core else None
        process = [g.get("process") or {} for _, _, g in complete]
        detail = [p.get("tokens_detail") or {} for p in process]
        rows.append({"benchmark": "vsi", "subset": entry.get("subset", ""), "variant": entry.get("variant", ""),
                     "date": started[0][:16].replace("T", " ") if started else "", "model": meta["model"], "effort": meta["effort"] or "-",
                     "arm": arm,
                     "units": len(complete), "planned": planned.get(arm, len(played)), "questions": len(core),
                     "micro": done and done["micro"], "macro": done and done["macro"], "ci": low_high, "out": str(out),
                     **_usage([d.get("input", 0) + d.get("cache_read", 0) + d.get("cache_creation", 0) for d in detail],
                              [d.get("cache_read", 0) for d in detail], [d.get("output", 0) for d in detail],
                              [p["seconds"] for p in process if p.get("seconds")], [p["dollars"] for p in process if p.get("dollars")])})
    return rows


def stbench_rows(entry: dict, base: Path = Path()) -> list[dict]:
    """The row of one `stbench eval` output: ENTRY["results"] is its folder (results.json inside)."""
    folder = base / entry["results"]
    value = _json(folder / "results.json")
    if not value:
        return [{"benchmark": "stbench", **entry, "missing": True}]
    cases = value.get("cases") or []
    complete = [c for c in cases if c.get("status") == "complete"]
    models = [m for c in complete for m in ((c.get("usage") or {}).get("models") or {}).values()]
    layouts = value.get("layouts") or {}
    head = {name: (layouts.get(name) or {}).get("headline") or {} for name in MAPS}
    arm = value.get("memory") or "none"
    return [{"benchmark": "stbench", "data": entry.get("data", ""), "variant": entry.get("variant", ""), "date": entry.get("date", ""),
             "model": value["system"], "effort": value.get("reasoning") or "-", "arm": f"{arm} ({entry['arm']})" if entry.get("arm") else arm,
             "units": len(complete), "planned": len(cases), "maps": head, "out": str(folder),
             **_usage([m.get("tokens_in", 0) for m in models], [m.get("tokens_cached_in", 0) for m in models],
                      [m.get("tokens_out", 0) for m in models], [sum(v for v in (c.get("wall_s") or {}).values() if isinstance(v, (int, float)))
                                                                 for c in complete],
                      [c["cost_usd"] for c in complete if isinstance(c.get("cost_usd"), (int, float))])}]


def collect(registry: Path = REGISTRY) -> list[dict]:
    listed = tomllib.loads(registry.read_text(encoding="utf-8"))
    return [row for entry in listed.get("vsi", []) for row in vsi_rows(entry, registry.parent)] + \
           [row for entry in listed.get("stbench", []) for row in stbench_rows(entry, registry.parent)]


def family(model: str) -> str | None:
    name = str(model).lower().split(":")[-1]
    return next((f for f in FAMILIES if f in name), None)


def _kind(arm: str) -> str | None:
    return "loci" if str(arm).startswith("loci") else "none" if arm == "none" else None


def latest(rows: list[dict], benchmark: str) -> dict[tuple[str, str, str], dict]:
    """(family, effort, "none" | "loci") -> the newest registered row of BENCHMARK that played it, variants left out."""
    best: dict[tuple[str, str, str], dict] = {}
    for r in rows:
        if r["benchmark"] != benchmark or r.get("missing") or r.get("variant") or not r.get("units"):
            continue
        fam, kind = family(r["model"]), _kind(r["arm"])
        if fam and kind:
            key = (fam, r["effort"], kind)
            if key not in best or (r["date"], r["units"]) > (best[key]["date"], best[key]["units"]):
                best[key] = r
    return best


def _where(r: dict) -> str:
    return f"{r.get('subset') or r.get('data')}, {r['date'][:10]}, {r['units']}/{r['planned']}"


def _score(r: dict) -> str:
    if r["benchmark"] == "vsi":
        return _num(r["micro"])
    return " / ".join("-" if r["maps"][m].get("mean") is None else f"{r['maps'][m]['mean']:+.2f}" for m in MAPS)


def reference(rows: list[dict], loci: dict) -> dict | None:
    """The newest run without loci of the same model and effort on the same videos or cases as LOCI: the run it pairs with."""
    same = [r for r in rows if r["benchmark"] == loci["benchmark"] and not r.get("missing") and r.get("units") and r["arm"] == "none"
            and family(r["model"]) == family(loci["model"]) and r["effort"] == loci["effort"]
            and (r.get("subset"), r.get("data")) == (loci.get("subset"), loci.get("data"))]
    return max(same, key=lambda r: (r["date"], r["units"]), default=None)


def _summary_cell(r: dict | None, ref: dict | None = None, shown: dict | None = None) -> str:
    """A run's score and where it ran, marked partial when under half its planned units finished; a loci cell whose pair is not
    the run already shown beside it names that pair's score."""
    if r is None:
        return "-"
    arm = f"{r['arm']}: " if _kind(r["arm"]) == "loci" else ""
    partial = " (partial)" if 2 * r["units"] < r["planned"] else ""
    pair = f"; its reference on these cases **{_score(ref)}**" if ref is not None and ref is not shown else ""
    return f"{arm}**{_score(r)}**{partial} · {_where(r)}{pair}"


def summary(rows: list[dict]) -> list[str]:
    """The page's top: per benchmark, a row per model and effort with its latest run without loci and with it."""
    lines = ["## Latest, by model", "",
             "The newest run of each model and effort, without loci and with it (protocol variants left out; they are in the tables",
             "below). Two cells compare only where their data and date match: pairs with intervals are in FINDINGS.md.", ""]
    for benchmark, title, score in (("vsi", "VSI-Bench", "core micro"),
                                    ("stbench", "SpatiotemporalBench", "headline apartment / downtown / warehouse")):
        best = latest(rows, benchmark)
        lines += [f"### {title} ({score})", "", "| model | effort | without loci | with loci |", "| --- | --- | --- | --- |"]
        for fam in FAMILIES:
            efforts = sorted({e for f, e, _ in best if f == fam}, key=lambda e: EFFORTS.index(e) if e in EFFORTS else len(EFFORTS))
            if not efforts:
                why = "not run: vsi_bench drives Claude Code only" if benchmark == "vsi" and fam in CODEX else "not run"
                lines.append(f"| {fam} | - | {why} | {why} |")
            for effort in efforts:
                none, loci = best.get((fam, effort, "none")), best.get((fam, effort, "loci"))
                lines.append(f"| {fam} | {effort} | {_summary_cell(none)} | "
                             f"{_summary_cell(loci, reference(rows, loci) if loci else None, none)} |")
        lines.append("")
    lines += ["A loci cell on other cases than the cell beside it names its own reference, the run without loci on those cases.",
              "Every loci run on SpatiotemporalBench before 17 October (benchmark PR #10) had a one-frame lookahead, so the Codex loci",
              "cells (0.10.0) are not directly comparable with later runs. The VSI loci cells ran `loci-rule`, retired on 17 October",
              "(docs/arms-tested.md). A cell is partial when under half its planned units finished.", ""]
    return lines


def _m(tokens: float | None) -> str:
    return "-" if tokens is None else f"{tokens / 1e6:.2f}M" if tokens >= 1e5 else f"{tokens / 1e3:.0f}k"


def _num(value: float | None, digits: int = 3) -> str:
    return "-" if value is None else f"{value:.{digits}f}"


def _ci(mean: float | None, ci: list | tuple | None) -> str:
    return "-" if mean is None else f"{mean:+.3f}" + (f" [{ci[0]:+.3f}, {ci[1]:+.3f}]" if ci else "")


def _usage_cells(r: dict) -> str:
    minutes = "-" if r["seconds"] is None else f"{r['seconds'] / 60:.1f}"
    cached = "-" if r["cached"] is None else f"{100 * r['cached']:.0f}%"
    return (f"{_m(r['tokens_in'])} | {cached} | {_m(r['tokens_out'])} | {minutes} | "
            f"{_num(r['dollars'])} | {_num(r['dollars_total'], 2)}")


def markdown(rows: list[dict]) -> str:
    lines = ["# Benchmark scoreboard", "",
             "Generated by `uv run python -m loci_bench.scoreboard --write` from the runs listed in `benchmarks/runs.toml`; do not edit",
             "by hand. Add each new benchmark run to the registry and regenerate. Tokens, time and dollars are per unit (a VSI video's",
             "run, a SpatiotemporalBench case): input counts cache reads and writes, cached is the share read from cache, time is the",
             "median wall time. Only complete units are scored; `done` is complete units of those planned. Differences between rows",
             "with their intervals are in FINDINGS.md.", "", *summary(rows),
             "## VSI-Bench (loci's replay: 32 keyframes, 4 forced losses unless the subset says otherwise)", "",
             "| subset | date | model | effort | arm | done | core questions | micro | macro [95%] | input/unit | cached | output/unit | min/unit | $/unit | $ total |",
             "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
    order = lambda r: (r.get("subset", ""), r.get("data", ""), str(r.get("model")), str(r.get("effort")), r.get("date", ""),
                       str(r.get("arm")))
    for r in sorted((r for r in rows if r["benchmark"] == "vsi"), key=order):
        if r.get("missing"):
            lines.append(f"| {r.get('subset', '')} | | missing: `{r['out']}` | | | | | | | | | | | | |")
            continue
        lines.append(f"| {r['subset']} | {r['date'][:10]} | {r['model']} | {r['effort']} | {r['arm']} | {r['units']}/{r['planned']} | {r['questions']} | "
                     f"{_num(r['micro'])} | {_ci(r['macro'], r['ci'])} | {_usage_cells(r)} |")
    lines += ["", "## SpatiotemporalBench (headline per map, 95% interval)", "",
              "| data | date | model | effort | memory | done | apartment | downtown | warehouse | input/unit | cached | output/unit | min/unit | $/unit | $ total |",
              "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
    for r in sorted((r for r in rows if r["benchmark"] == "stbench"), key=order):
        if r.get("missing"):
            lines.append(f"| {r.get('data', '')} | | missing: `{r['results']}` | | | | | | | | | | | | |")
            continue
        maps = " | ".join(_ci(r["maps"][m].get("mean"), r["maps"][m].get("ci")) for m in MAPS)
        lines.append(f"| {r['data']} | {r['date'][:10]} | {r['model']} | {r['effort']} | {r['arm']} | {r['units']}/{r['planned']} | {maps} | {_usage_cells(r)} |")
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--registry", type=Path, default=REGISTRY)
    parser.add_argument("--write", action="store_true", help="write scoreboard.md beside the registry when every registered output is available")
    args = parser.parse_args(argv)
    rows = collect(args.registry)
    if args.write:
        if not rows or any(row.get("missing") for row in rows):
            print("Cannot write scoreboard.md: supply all registered run outputs. Omit --write to preview missing rows.", file=sys.stderr)
            return 1
        output = args.registry.with_name("scoreboard.md")
        output.write_text(markdown(rows), encoding="utf-8")
        print(output)
    else:
        sys.stdout.write(markdown(rows))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
