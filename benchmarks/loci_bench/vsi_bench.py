"""The VSI tier's runner: the frozen subset (benchmarks/vsi/subset.json) played through field_run's recorded source, then reported
(vsi_report). A sibling of field_bench (which stays on its simulated tasks); benchmarks/missions/vsi-tier-plan.md §2, §4, §7.

    uv run --group e2e --group vsi python -m loci_bench.vsi_bench build  [--split dev|held-out|all] [--core-only] [--packages DIR]
    uv run --group e2e --group vsi python -m loci_bench.vsi_bench run vsi-smoke --arms loci,none,context
    uv run --group e2e --group vsi python -m loci_bench.vsi_bench run vsi-run --arms loci,none,context \\
        --model claude-haiku-5-5 --effort high --allow-paid --budget-usd 30 --org ID [--split dev] [--core-only] [--dry-run]
    uv run --group e2e --group vsi python -m loci_bench.vsi_bench report OUT

The loop is the field loop: a robot I/O server (`step`, `report`) over a recorded route, and for the arm `loci` loci beside it as its
own MCP server, which the agent reaches like any other (its `--recorded` server annotates; the field server records each keyframe through its own `loci serve`). A VSI video is pose-free: a packet holds the frame and the time, never a
pose, and the agent sees raw frames only (a posed ARKitScenes home, the dev split's 8 tasks, also carries its telemetry pose).

Profiles. `vsi-smoke` is free and scripted (field_scripted_blind: a blind agent that waits, remembers each keyframe with its
frame in the loci arm, notes it in the tape arm, and answers every row with a fixed guess): one posed home and one floor video of each dataset, a minute or so.
`vsi-run` is the paid one: Claude Code with the given model and effort, the subset's tasks (default the 12 dev videos: 8 posed
homes and 4 floor videos), 12 workers, a ceiling of RUN_USD a run. `--core-only` keeps only the core questions (counting and
first-appearance order), and then only the videos that have one. Packages are built on demand from the local VSI-Bench and the
posed home packages (vsi_package) into `--packages` (default ~/.loci/benchmarks/loci-packages/vsi-v1), outside the repo; a package built
for another question set or keyframe count is rebuilt.

Arms are field_arms': `loci`, `tape` (frames and notes), `none` and `context`; the first is the baseline (`loci`). The loop arms (`loci`, `tape`, `none`) play with
forced losses after keyframes 7, 15, 23 and 30 (the package declares them) and the VSI rows asked after the last; `context`
(its arm file has no loss: all 32 keyframes stay in context) is planned in its own folder with loss off, and its rows are asked at
the end. Paid runs need `--allow-paid` and `--budget-usd`, `claude auth status` showing the org named by `--org`
or `LOCI_BENCH_ORG`, and code that has not changed since the plan. OUT is OUT/loop and OUT/context (field_run plans) plus
report.json and report.md."""
from __future__ import annotations

import argparse
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from pathlib import Path

from . import field_arms, field_run, vsi_data, vsi_package, vsi_report, vsi_subset
from .errors import BenchError

ROOT = Path(__file__).resolve().parents[2]
RESULTS = ROOT / "benchmarks" / "results" / "vsi"
DEFAULT_MODEL, DEFAULT_EFFORT = "claude-haiku-5-5", "high"
PROFILES = {"vsi-smoke": {"harness": "scripted", "workers": 4, "run_usd": 0.0},
            "vsi-run": {"harness": "claude-code", "workers": 12, "run_usd": 1.5}}
SMOKE = ({"rung": "posed", "n": 1}, {"rung": "floor", "dataset": "scannet", "n": 1}, {"rung": "floor", "dataset": "scannetpp", "n": 1})
KEY = "subset.key"


def _stamp() -> str:
    return datetime.now(UTC).strftime("%Y%m%d-%H%M%S")


def choose(subset: dict, profile: str, split: str = "dev", core_only: bool = False) -> list[dict]:
    """The subset's tasks a profile plays, each with the `question_ids` it asks: SPLIT ("dev", "held-out" or "all") for vsi-run; the smoke's
    three (one posed home, one floor video of each dataset, from the dev split) for vsi-smoke. CORE_ONLY drops the extended questions and
    the tasks left with none."""
    tasks = [t for t in subset["tasks"] if split == "all" or t["split"] == split]
    if profile == "vsi-smoke":
        tasks = [next(t for t in subset["tasks"] if t["split"] == "dev" and all(t.get(k) == v for k, v in want.items() if k != "n")) for want in SMOKE]
    if core_only:
        tasks = [{**t, "question_ids": t["core"]} for t in tasks if t["core"]]
    return tasks


def package_key(task: dict, keyframes: int) -> str:
    return json.dumps({"ids": task["question_ids"], "core": task["core"], "n": keyframes})


def ensure(tasks: list[dict], packages: Path, *, data: str | Path | None, homes: str | Path | None, keyframes: int) -> list[str]:
    """Build the packages of TASKS that are missing, or were built for other questions or keyframes (a marker file says which), all
    at once; the task ids. The dataset is read only when something is built."""
    stale = [t for t in tasks if not (packages / t["id"] / KEY).is_file()
             or (packages / t["id"] / KEY).read_text(encoding="utf-8") != package_key(t, keyframes)]
    rows = {r["id"]: r for r in vsi_data.questions(data)} if stale else {}

    def build(task: dict) -> None:
        vsi_package.build_task(task, rows, packages, data=data, homes=homes, n=keyframes)
        (packages / task["id"] / KEY).write_text(package_key(task, keyframes), encoding="utf-8")
    if stale:
        with ThreadPoolExecutor(max_workers=len(stale)) as pool:        # each task builds its own folder
            list(pool.map(build, stale))
    return [t["id"] for t in tasks]


def run(profile: str, arms: list[str], *, out: str | Path | None = None, split: str = "dev", core_only: bool = False,
        packages: str | Path | None = None, model: str | None = None, effort: str | None = None, allow_paid: bool = False,
        budget_usd: float | None = None, dry_run: bool = False, data: str | Path | None = None, homes: str | Path | None = None,
        subset: dict | None = None, keyframes: int = vsi_package.KEYFRAMES, workers: int | None = None,
        org: str | None = None, run_usd: float | None = None) -> dict:
    """Plan, play and report PROFILE with ARMS (the module docstring); with DRY_RUN a paid profile only prints the invocations. RUN_USD
    is each paid run's ceiling (default the profile's)."""
    if profile not in PROFILES:
        raise BenchError("unknown_profile", f"no profile {profile!r}", where="profile", allowed=list(PROFILES))
    spec = PROFILES[profile]
    paid = spec["harness"] == "claude-code"
    if paid and not (allow_paid or dry_run):
        raise BenchError("paid_disabled", f"profile {profile} runs a model and costs money", where="allow_paid", allowed=["--allow-paid --budget-usd N", "--dry-run"])
    subset = subset or vsi_subset.load()
    tasks = choose(subset, profile, split, core_only)
    if not tasks:
        raise BenchError("no_tasks", "no task in this split", where="split", allowed=["dev", "held-out", "all"])
    packages = vsi_package.packages_root(packages)
    ids = ensure(tasks, packages, data=data, homes=homes, keyframes=keyframes)
    loop = [a for a in arms if a != vsi_report.CONTEXT]
    for arm in arms:
        field_arms.load(arm)                                                    # an unknown arm fails here, before anything is planned
    out = Path(out) if out else RESULTS / f"{_stamp()}-{profile}"
    model = model or (DEFAULT_MODEL if paid else None)
    effort = effort or (DEFAULT_EFFORT if paid else "default")
    common = {"harness_name": spec["harness"], "model": model, "effort": effort, "source": "recorded", "packages": packages}
    plans = ({"loop": (loop, "forced")} if loop else {}) | ({vsi_report.CONTEXT: ([vsi_report.CONTEXT], "off")} if vsi_report.CONTEXT in arms else {})
    result: dict = {"out": str(out), "tasks": ids, "plans": {}}
    spent = 0.0
    for name, (names, loss) in plans.items():
        folder = out / name
        if not (folder / "plan.json").is_file():
            field_run.plan(folder, ids, [0], names, loss=loss, **common)
        remaining = None if budget_usd is None else budget_usd - spent
        played = field_run.run_all(folder, allow_paid=allow_paid, budget_usd=remaining, run_usd=run_usd or spec["run_usd"] or 1.0, workers=workers or spec["workers"],
                                   dry_run=dry_run, expected_org=org)
        result["plans"][name] = played
        spent += played.get("spent_usd") or 0.0
        if not dry_run:
            field_run.grade_all(folder)
    result["spent_usd"] = round(spent, 4) if paid else 0.0
    if not dry_run:
        result["report"] = {"path": str(out / "report.md"), "known_order": report(out, arms[0], subset, data)["known_order"]}
    return result


def report(out: str | Path, baseline: str | None = None, subset: dict | None = None, data: str | Path | None = None) -> dict:
    return vsi_report.build(out, baseline or vsi_report.BASELINE, data, subset or vsi_subset.load())


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--split", choices=("dev", "held-out", "all"), default="dev")
    common.add_argument("--core-only", action="store_true", help="only the core questions (counting and first-appearance order)")
    common.add_argument("--packages", type=Path, help="where the packages are built (default ~/.loci/benchmarks/loci-packages/vsi-v1)")
    common.add_argument("--data", type=Path, help="the VSI-Bench folder ($LOCI_VSI_DATA)")
    common.add_argument("--homes", type=Path, help="the posed home packages ($LOCI_PACKAGES)")
    common.add_argument("--subset", type=Path, help="the subset file (default benchmarks/vsi/subset.json; subset-wide.json is the wide sweep)")
    b = commands.add_parser("build", parents=[common])
    b.add_argument("--keyframes", type=int, default=vsi_package.KEYFRAMES)
    r = commands.add_parser("run", parents=[common])
    r.add_argument("profile", choices=list(PROFILES))
    r.add_argument("--arms", required=True, help="comma separated; the first is the baseline (loci); `context` plays with no loss")
    r.add_argument("--out", type=Path)
    r.add_argument("--model", help=f"default {DEFAULT_MODEL} for vsi-run")
    r.add_argument("--effort", help=f"default {DEFAULT_EFFORT} for vsi-run")
    r.add_argument("--allow-paid", action="store_true")
    r.add_argument("--budget-usd", type=float)
    r.add_argument("--dry-run", action="store_true", help="print each paid run's invocation; start nothing")
    r.add_argument("--keyframes", type=int, default=vsi_package.KEYFRAMES, help="keyframes a video plays (losses every 8); over 100 is a long test")
    r.add_argument("--workers", type=int, help="runs at once (default the profile's); the budget must cover their ceilings")
    r.add_argument("--org", help=field_run.ORG_HELP)
    r.add_argument("--run-usd", type=float, help=f"each paid run's ceiling (--max-budget-usd; default {PROFILES['vsi-run']['run_usd']}); "
                   "Opus at medium effort and Sonnet at xhigh passed the default")
    p = commands.add_parser("report")
    p.add_argument("out", type=Path)
    p.add_argument("--baseline")
    p.add_argument("--subset", type=Path)
    p.add_argument("--data", type=Path, help="the VSI-Bench folder ($LOCI_VSI_DATA)")
    args = parser.parse_args(argv)
    subset = vsi_subset.load(args.subset) if getattr(args, "subset", None) else None
    try:
        if args.command == "build":
            tasks = choose(subset or vsi_subset.load(), "vsi-run", args.split, args.core_only)
            value = {"built": ensure(tasks, vsi_package.packages_root(args.packages), data=args.data, homes=args.homes, keyframes=args.keyframes)}
        elif args.command == "run":
            value = run(args.profile, args.arms.split(","), out=args.out, split=args.split, core_only=args.core_only, packages=args.packages,
                        model=args.model, effort=args.effort, allow_paid=args.allow_paid, budget_usd=args.budget_usd, dry_run=args.dry_run,
                        data=args.data, homes=args.homes, subset=subset, workers=args.workers, keyframes=args.keyframes, org=args.org,
                        run_usd=args.run_usd)
        else:
            value = {k: v for k, v in report(args.out, args.baseline, subset, args.data).items() if k in ("known_order", "warnings")} | {"report": str(args.out / "report.md")}
    except BenchError as error:
        print(json.dumps(error.as_dict()), file=sys.stderr)
        return 2
    print(json.dumps(value, indent=1, default=str))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
