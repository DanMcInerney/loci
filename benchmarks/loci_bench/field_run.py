"""T3 field missions' runner: plan, run (scripted or claude-code), grade (FIELD-MISSIONS.md §6, CLI).

    uv run --group e2e python -m loci_bench.field_run plan --templates scout_follow,fetch_return --seeds 1-5 \\
        --arms none,loci --harness scripted|claude-code --model claude-haiku-4-5 --steps 40 \\
        [--loss forced --loss-after 7,14,21 | --loss auto --compact-tokens 25000 | --loss off] [--source sim|recorded] \\
        [--drift 0.02] [--writer ideal|noisy] --out OUT
    uv run --group e2e python -m loci_bench.field_run run --out OUT [--allow-paid --budget-usd 20 --org ID --workers 4] [--ids ID,ID] [--dry-run]
    uv run --group e2e python -m loci_bench.field_run grade --out OUT

`plan` writes OUT/plan.json (templates x seeds x arms, one value per dial; arm fingerprints and sources; `code_identity()`) and
refuses an existing OUT or more than 100 steps without --long. An arm is a name (benchmarks/arms/NAME.toml: loci, loci-notes, tape, none, context)
or a path to a TOML file; its run folder is named by the arm's `name` (unique in a plan), never by what was typed. `run` prepares
each run folder (OUT/runs/<template>-s<seed>/<name>) and plays it: `--harness scripted` is free (field_scripted); `claude-code`
is paid (field_driver) and needs --allow-paid, --budget-usd and a `claude auth status` (under the session's own environment)
matching the org named by --org or LOCI_BENCH_ORG. Both play the same servers: `field` (the simulator) and, for an arm with a memory, `loci serve`
(field_driver.loci_argv) or tape (field_driver.tape_argv) on the neutral place and frames folders; when the session is over those two
folders and the frames' index move into the run folder.
A paid run also refuses when the code changed since the plan, as it refuses a changed arm, and checks the code again before every
launch (`code_changed`, which frees its reservation). A paid session lives in a neutral folder (field_driver.neutral_dir), so no
path it sees names its arm. Each paid run carries --max-budget-usd (--run-usd); a global ledger reserves that ceiling before a
launch and stops launching when the next would exceed the budget. A paid session is never retried: a folder whose run.json says it
started is skipped (a run that failed before its session started is `prepare_failed`, spent nothing and may be run again). A run is
`complete` only when its journal reached `end`. When a run's error says the account hit its usage limit, no further run is
launched (why "usage limit"). All paths are resolved to absolute ones. `run --ids` plays a subset. `grade` calls field_grade on
every run that has a journal.

Context loss is a plan dial, `loss`, copied into each run's run.json (where the server reads it): `forced` pauses the session
after the listed steps and the driver sends /compact (the scripted agent forgets at the same steps), `auto` lets Claude Code
compact at about --compact-tokens (its window is 100,000 and the percentage ceil(N / 800)), `off` never compacts. Left out, it is
`auto` for claude-code and `off` for scripted (a scripted agent loses context only when forced). An arm whose `loss` is false (the
`context` arm) plays `off` whatever the plan says.
A recorded plan (`--source recorded --packages DIR`) takes package ids as --templates and `--seeds 0`; each run's steps are its
package's keyframes and its forced-loss steps (one before each checkpoint) are the run's own (`runs[].loss`). `drift` (metres of odometry error per metre travelled, 0 is exact; simulated tasks)
and `writer` (the scripted agent's write noise, "ideal" or "noisy": field_scripted_writer; live agents ignore it) are plan dials
copied into each run.json, where the server (drift) and the scripted harness (writer) read them.
The simulator (field_entry, field_scenes) is imported lazily: it needs MuJoCo, an optional extra.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import math
import os
import re
import shutil
import subprocess
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from pathlib import Path

from . import field_arms
from .errors import BenchError
from .field_budget import Budget
from .field_code import code_identity
from .field_driver import NotLaunched, collect, compaction_env, invocation, loci_argv, neutral_dir, run_session, server_argv, tape_argv
from .field_scripted_writer import WRITERS
from .field_types import LOSS_MODES, PROFILES, RUN, SCENARIO, SOURCES, STEPS, TRANSCRIPT, Scenario
from .harness import _isolated_env, check_effort

ORG_HELP = "billing orgId from `claude auth status` (required for paid runs; defaults to LOCI_BENCH_ORG)"
LONG_STEPS = 100                                          # over this, a run is a long test: --long, by hand only
MAX_WORKERS = 12
# run.json's status: (none) -> running -> complete | incomplete | failed, or (none) -> prepare_failed, which spent nothing and is tried again.
# `skipped` and `code_changed` are what one attempt returns and are never stored.
STARTED = ("running", "complete", "incomplete", "failed")   # a session started: never run again, and it may have spent (a killed one stays `running`)
USAGE_LIMIT = ("hit your session limit", "usage limit")      # in a run's error (lowercase): the account is out, launch nothing more
HARNESSES = ("scripted", "claude-code")
CHATTER = ("off", "light", "heavy")
OFF = {"mode": "off", "after": [], "compact_tokens": 0}      # the loss of an arm that keeps its context
ARM_NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9._+-]*")                                    # a run folder's name
DEFAULT_MODEL = {"scripted": "scripted", "claude-code": "claude-haiku-4-5"}


def _error(code: str, message: str, where: str, allowed: list[str] | None = None) -> BenchError:
    return BenchError(code, message, where=where, allowed=allowed or [])


def _e2e(name: str):
    """A simulator module of this package (field_entry, field_scenes), imported when first needed."""
    return importlib.import_module(f"{__package__}.{name}")


def session_env() -> dict[str, str]:
    """The environment a paid session runs under before the compaction knobs: this process's, without API-key billing
    (subscription usage, never credits), isolated as the harness isolates it. The org check runs under the same one."""
    return _isolated_env({k: v for k, v in os.environ.items() if k != "ANTHROPIC_API_KEY"})


def auth_org(env: dict[str, str] | None = None) -> str | None:
    """The orgId `claude auth status` reports under ENV (default: the session's environment), or None when unreadable."""
    claude = shutil.which("claude")
    if claude is None:
        return None
    env = session_env() if env is None else env
    try:
        done = subprocess.run([claude, "auth", "status"], capture_output=True, text=True, timeout=60, env=env, check=False)
        value = json.loads(done.stdout)
    except (OSError, ValueError, subprocess.SubprocessError):
        return None
    return value.get("orgId") if isinstance(value, dict) else None


def preflight(allow_paid: bool, budget_usd: float | None, expected_org: str | None) -> None:
    """The gates of a paid run, in order: opt-in, a positive budget, the subscription org."""
    if not allow_paid:
        raise _error("paid_disabled", "a claude-code run costs money", "allow_paid", ["--allow-paid", "--dry-run"])
    if budget_usd is None or not math.isfinite(budget_usd) or budget_usd <= 0:
        raise _error("budget_required", "a paid run needs a positive dollar budget", "budget_usd", ["--budget-usd N"])
    expected_org = expected_org or os.environ.get("LOCI_BENCH_ORG")
    if not expected_org:
        raise _error("org_required", "set the subscription orgId for this paid run", "expected_org", ["--org ID", "LOCI_BENCH_ORG"])
    org = auth_org()
    if org != expected_org:
        raise _error("wrong_org", f"claude auth status reports {org!r}, expected {expected_org!r}", "claude auth status",
                     [expected_org])


def _seeds(text: str) -> list[int]:
    out: list[int] = []
    for part in text.split(","):
        low, _, high = part.strip().partition("-")
        try:
            out += range(int(low), int(high or low) + 1)
        except ValueError:
            raise _error("invalid_config", f"{part!r} is not a seed or a range", "seeds", ["1-5", "1,3,7"]) from None
    return sorted(set(out))


def loss_plan(mode: str, after: list[int] | None, compact_tokens: int, steps: int) -> dict:
    """The plan's `loss` {mode, after, compact_tokens}: forced needs the steps (each 1..steps-1) the session pauses after;
    auto needs the threshold; off and forced compact only on the driver's /compact."""
    after = sorted(set(after or []))
    if mode not in LOSS_MODES:
        raise _error("invalid_config", f"{mode!r} is not a loss mode", "loss", list(LOSS_MODES))
    if mode == "forced" and not after:
        raise _error("invalid_config", "a forced loss needs the steps to pause after", "loss_after", ["--loss-after 7,14,21"])
    if mode != "forced" and after:
        raise _error("invalid_config", "loss steps need --loss forced", "loss_after", ["--loss forced"])
    if any(type(step) is not int or not 1 <= step < steps for step in after):
        raise _error("invalid_config", f"loss steps must be whole numbers from 1 to {steps - 1}", "loss_after", [f"1..{steps - 1}"])
    tokens = compact_tokens if mode == "auto" else 0
    compaction_env(tokens)                               # validates
    return {"mode": mode, "after": after, "compact_tokens": tokens}


def _steps(text: str) -> list[int]:
    try:
        return [int(part) for part in text.split(",") if part.strip()]
    except ValueError:
        raise _error("invalid_config", f"{text!r} is not a list of steps", "loss_after", ["7,14,21"]) from None


def _recorded_tasks(ids: list[str], packages: str | Path | None, long: bool, loss: str, compact_tokens: int) -> tuple[str, dict]:
    """(the packages folder, {package id: (steps, loss)}) of a recorded plan: a task's steps are its package's keyframes and a
    forced loss pauses one step before each question's checkpoint (field_replay), so both are per package."""
    from . import field_replay, mission_package
    found, base = {}, None
    for name in ids:
        folder = field_replay.find(name, packages)
        base, package = folder.parent, mission_package.load(folder)
        field_replay.scenario(package, long=long)                 # a long package is refused here, not at launch
        steps = len(package.frames)
        found[name] = (steps, loss_plan(loss, field_replay.loss_steps(package) if loss == "forced" else None, compact_tokens, steps))
    return base.as_posix(), found


def _arm_source(spec: str | Path) -> str:
    """How a plan finds an arm again: its bare name, or the absolute path of its TOML file (a relative one means this directory)."""
    given = str(spec)
    return Path(given).resolve().as_posix() if given.endswith(".toml") or "/" in given or "\\" in given else given


def _arms(specs: list[str]) -> tuple[dict[str, dict], dict[str, str]]:
    """({name: arm}, {name: source}) of the arm SPECS (names or paths), keyed by each arm's own `name`: a run folder is named by
    it, so it must be a plain folder name and unique in the plan."""
    arms, sources = {}, {}
    for spec in specs:
        arm = field_arms.load(spec)
        name = arm["name"]
        if not ARM_NAME.fullmatch(name):
            raise _error("invalid_arm", f"arm name {name!r} cannot name a run folder", f"{spec}.name", ["letters, digits and . _ + -"])
        if name in arms:
            raise _error("duplicate_arm", f"two arms are named {name!r} ({sources[name]} and {spec})", "arms", ["one arm per name"])
        arms[name], sources[name] = arm, _arm_source(spec)
    return arms, sources


def plan(out: str | Path, templates: list[str], seeds: list[int], arms: list[str], *, harness_name: str,
         model: str | None = None, effort: str = "default", steps: int = 40,
         chatter: str = "off", compact_tokens: int = 25_000, long: bool = False, source: str = "sim", loss: str | None = None,
         loss_after: list[int] | None = None, profile: str | None = None, packages: str | Path | None = None,
         drift: float = 0.0, writer: str = "ideal") -> dict:
    """Write OUT/plan.json: one run per template x seed x arm, one value per dial. Nothing is built or started. ARMS are names
    or TOML paths; runs are keyed by each arm's `name`. LOSS left out is `auto` for claude-code and `off` for scripted. For a
    recorded SOURCE the "templates" are package ids (in PACKAGES, else $LOCI_PACKAGES), the seed is 0, `steps` does not apply
    (a task has its package's keyframes) and a forced loss takes its steps from each package (per run, `runs[].loss`). DRIFT and
    WRITER are the module docstring's."""
    out = Path(out).resolve()                            # every path handed to a session is absolute
    if harness_name not in HARNESSES:
        raise _error("invalid_config", f"{harness_name!r} is not a field harness", "harness", list(HARNESSES))
    if type(steps) is not int or steps <= 0:
        raise _error("invalid_config", "steps must be a positive integer", "steps")
    if steps > LONG_STEPS and not long:
        raise _error("long_test", f"{steps} steps is a long test, run only by hand", "steps",
                     [f"at most {LONG_STEPS}", "--long"])
    if chatter not in CHATTER:
        raise _error("invalid_config", "unknown chatter", "chatter", list(CHATTER))
    if source not in SOURCES or (profile is not None and profile not in PROFILES):
        raise _error("invalid_config", "unknown source or profile", "source" if source not in SOURCES else "profile",
                     list(SOURCES) if source not in SOURCES else list(PROFILES))
    if type(drift) not in (int, float) or not math.isfinite(drift) or drift < 0 or writer not in WRITERS:
        raise _error("invalid_config", "drift must be a number of metres per metre, 0 or more, and the writer a known preset",
                     "drift" if writer in WRITERS else "writer", ["0.02"] if writer in WRITERS else list(WRITERS))
    if not (templates and seeds and arms):
        raise _error("invalid_config", "give templates, seeds and arms", "plan")
    if source == "recorded" and (loss_after or list(seeds) != [0]):
        raise _error("invalid_config", "a recorded task has seed 0 and takes its loss steps from its package", "seeds",
                     ["--seeds 0", "no --loss-after"])
    known = _e2e("field_scenes").TEMPLATES if source == "sim" else templates
    unknown = [t for t in templates if t not in known]
    if unknown:
        raise _error("unknown_template", f"no template {unknown[0]!r}", "templates", list(known))
    if (out / "plan.json").exists() or (out / "runs").exists():          # a folder holding only a bench.json is not a result
        raise _error("already_exists", "field results are never overwritten", str(out), ["a new output directory"])
    model = model or DEFAULT_MODEL[harness_name]
    check_effort(model, effort)
    loss = loss or ("auto" if harness_name == "claude-code" else "off")
    loaded, sources = _arms(arms)
    extra: dict = {}
    if source == "recorded":
        base, tasks = _recorded_tasks(templates, packages, long, loss, compact_tokens)
        loss_value, steps, extra = {"mode": loss, "after": [], "compact_tokens": compact_tokens if loss == "auto" else 0}, None, {"packages": base}
        per = {t: {"steps": tasks[t][0], "loss": tasks[t][1]} for t in templates}
    else:
        loss_value, per = loss_plan(loss, loss_after, compact_tokens, steps), {t: {} for t in templates}
    runs = [{"id": f"{t}-s{s}/{a}", "template": t, "seed": s, "arm": a, "dir": f"runs/{t}-s{s}/{a}", **per[t]}
            for t in templates for s in seeds for a in loaded]
    value = {**extra, "schema_version": 1, "harness": harness_name, "model": model, "effort": effort,
             "steps": steps, "chatter": chatter, "long": long, "source": source, "loss": loss_value, "profile": profile,
             "drift": drift, "writer": writer,
             "code": code_identity(), "arms": {name: field_arms.fingerprint(arm) for name, arm in loaded.items()},
             "arm_sources": sources, "runs": runs}
    out.mkdir(parents=True, exist_ok=True)
    (out / "plan.json").write_text(json.dumps(value, indent=1) + "\n", encoding="utf-8")
    return value


def _run_json(run_dir: Path) -> dict:
    path = run_dir / RUN
    return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}


def _merge(run_dir: Path, **fields) -> dict:
    """run.json is written by this runner only: read, update, write."""
    value = {**_run_json(run_dir), **fields}
    (run_dir / RUN).write_text(json.dumps(value, indent=1) + "\n", encoding="utf-8")
    return value


def _scripted(run_dir: Path, arm: dict, loss: dict, writer: str = "ideal") -> dict:
    """The scripted agent plays the servers a live agent would get (field, and loci or tape for an arm with that memory). It forgets at the
    plan's forced-loss steps (the schedule a live run is paused at) and writes as WRITER."""
    from . import field_scripted
    started = time.monotonic()
    losses = loss["after"] if loss["mode"] == "forced" else []
    role = field_arms.loci_role(arm, Scenario.load(run_dir / SCENARIO))
    value = field_scripted.run(run_dir, server_argv(run_dir), loci_argv(run_dir, "scripted", role) if role else None, arm, losses, writer,
                               tape_argv=tape_argv(run_dir) if arm.get("tape") else None)
    return {"status": "complete", "seconds": time.monotonic() - started, "scripted": value, "usage": {"tokens": None, "dollars": 0.0}}


def _load_arm(plan_value: dict, name: str) -> dict:
    arm = field_arms.load(plan_value.get("arm_sources", {}).get(name, name))
    if field_arms.fingerprint(arm) != plan_value["arms"][name]:
        raise _error("arm_changed", f"arm {name!r} changed since the plan", f"arms/{name}", ["a new plan"])
    return arm


def _loss(plan_value: dict, item: dict, arm: dict) -> dict:
    """The loss a run plays: its own (a recorded task's steps come from its package), else the plan's; an arm that keeps its
    context (`loss` false) plays none."""
    return (item.get("loss") or plan_value["loss"]) if arm["loss"] else OFF


def _scenario(plan_value: dict, item: dict, arm: dict) -> Scenario:
    """The scenario of one planned run, built in memory."""
    if plan_value["source"] == "recorded":
        from . import field_replay, mission_package
        package = mission_package.load(field_replay.find(item["template"], plan_value["packages"]))
        loss = _loss(plan_value, item, arm)
        after = loss["after"] if loss["mode"] == "forced" else [] if loss["mode"] == "off" else None      # off: every row is asked at the end
        return field_replay.scenario(package, after, plan_value["long"])
    return _e2e("field_scenes").build(item["template"], item["seed"], steps=plan_value["steps"], chatter=plan_value["chatter"])


def _execute(out: Path, plan_value: dict, item: dict, budget: Budget | None, opts: dict) -> dict:
    """Prepare (when new) and play one planned run; failures are recorded in its run.json, never raised. A failure before
    the session started (`prepare_failed`) spent nothing: it frees its reservation and the run may be tried again."""
    run_dir = out / item["dir"]
    status = _run_json(run_dir).get("status")
    if status in STARTED:
        return {"id": item["id"], "status": "skipped", "why": f"already started ({status}): delete its folder to run it again"}
    limit = opts.setdefault("usage_limit", threading.Event())
    if limit.is_set():                                   # an earlier run hit the account's limit: every launch would die the same way
        return {"id": item["id"], "status": "skipped", "why": "usage limit"}
    paid = plan_value["harness"] == "claude-code"
    reserved = opts["run_usd"] if paid else 0.0
    if budget is not None and not budget.reserve(reserved):
        return {"id": item["id"], "status": "skipped", "why": "budget"}
    started = datetime.now(UTC).isoformat()
    arm = opts["arms"][item["arm"]]
    launched, loss = False, _loss(plan_value, item, arm)
    dollars = 0.0                                        # what the reservation settles at: nothing has started
    try:
        if paid and plan_value.get("code") != code_identity():       # the launch may have waited for the budget: look again
            return {"id": item["id"], "status": "code_changed", "why": "the code changed since the plan: not started, a new plan"}
        try:
            if status == "prepare_failed":
                shutil.rmtree(run_dir)                   # a retry starts from nothing
            if not (run_dir / SCENARIO).is_file():
                _e2e("field_entry").prepare(run_dir, _scenario(plan_value, item, arm), arm, plan_value.get("packages"))
            scenario = Scenario.load(run_dir / SCENARIO)
            session = invocation(run_dir, scenario, arm, model=plan_value["model"], effort=plan_value["effort"], loss=loss,
                                 run_usd=opts["run_usd"], env=session_env()) if paid else None
            _merge(run_dir, harness=plan_value["harness"], model=plan_value["model"], effort=plan_value["effort"],
                   loss=loss, source=plan_value["source"], fingerprint=plan_value["arms"][item["arm"]],
                   drift=plan_value.get("drift", 0.0), writer=plan_value.get("writer", "ideal"),
                   **({"neutral": neutral_dir(run_dir).as_posix()} if paid else {}), status="running", started_at=started)
            launched, dollars = True, None               # from here a cost is unknown until the record says
            record = (run_session(run_dir, session, run_seconds=opts["run_seconds"], loss=loss)
                      if paid else _scripted(run_dir, arm, loss, plan_value.get("writer", "ideal")))
        except Exception as failure:  # noqa: BLE001 - one failed run must not stop the rest; it is recorded
            launched = launched and not isinstance(failure, NotLaunched)
            record = ({"status": "failed", "usage": {"tokens": None, "dollars": None}} if launched
                      else {"status": "prepare_failed", "usage": {"tokens": None, "dollars": 0.0}})
            record["error"] = f"{type(failure).__name__}: {failure}"
            run_dir.mkdir(parents=True, exist_ok=True)
        moved = collect(run_dir)
        if moved:
            record["collect_error"] = moved
        dollars = record.get("usage", {}).get("dollars")
        if any(phrase in str(record.get("error")).lower() for phrase in USAGE_LIMIT):
            limit.set()
        record["ended_at"] = datetime.now(UTC).isoformat()
        _merge(run_dir, **record)
    finally:                                             # whatever happened, the ledger never keeps a run that is over
        if budget is not None:
            budget.settle(reserved, dollars)
    return {"id": item["id"], "status": record["status"], "dollars": dollars, "error": record.get("error")}


def _spent(meta: dict, run_usd: float) -> float:
    """What an earlier invocation's run cost: its recorded dollars, or the ceiling when a session ran with no cost known
    (killed, or no result event): such a run may have spent up to its ceiling."""
    dollars = (meta.get("usage") or {}).get("dollars")
    if type(dollars) in (int, float):
        return dollars
    return run_usd if meta.get("status") in STARTED else 0.0


def _dry(out: Path, plan_value: dict, item: dict, opts: dict) -> dict:
    """What would run, built in memory: nothing is written or started."""
    arm = opts["arms"][item["arm"]]
    scenario = _scenario(plan_value, item, arm)
    run_dir = out / item["dir"]
    if plan_value["harness"] == "scripted":
        role = field_arms.loci_role(arm, scenario)
        return {"id": item["id"], "server_argv": server_argv(run_dir), "loci_argv": loci_argv(run_dir, "scripted", role) if role else None,
                "tape_argv": tape_argv(run_dir) if arm.get("tape") else None}
    _, built, _, _ = invocation(run_dir, scenario, arm, model=plan_value["model"], effort=plan_value["effort"],
                                loss=_loss(plan_value, item, arm), run_usd=opts["run_usd"], env={})
    return {"id": item["id"], "argv": built.argv, "env": {k: v for k, v in built.env.items() if k.startswith(("CLAUDE", "DISABLE"))},
            "files": {str(path.name): text[:300] for path, text in built.files.items()}}


def run_all(out: str | Path, *, allow_paid: bool = False, budget_usd: float | None = None, run_usd: float = 1.5,
            run_seconds: float = 1800.0, workers: int = 2, expected_org: str | None = None, dry_run: bool = False,
            ids: list[str] | None = None) -> dict:
    """Play the planned runs of OUT (those named in IDS, when given). A claude-code plan needs the paid gates (preflight)
    and the code it was planned on, unless it is a dry run; each launch checks the code again (`code_changed`)."""
    out = Path(out).resolve()
    plan_path = out / "plan.json"
    if not plan_path.is_file():
        raise _error("no_plan", "this folder has no plan.json", str(out), ["field_run plan --out OUT"])
    plan_value = json.loads(plan_path.read_text(encoding="utf-8"))
    if not 1 <= workers <= MAX_WORKERS:
        raise _error("invalid_config", "workers out of range", "workers", [f"1..{MAX_WORKERS}"])
    if not math.isfinite(run_seconds) or run_seconds <= 0:
        raise _error("invalid_config", "the per-run wall time must be positive", "run_seconds", ["a positive number of seconds"])
    chosen = plan_value["runs"]
    if ids is not None:
        known = [item["id"] for item in chosen]
        missing = [name for name in ids if name not in known]
        if missing:
            raise _error("unknown_run", f"the plan has no run {missing[0]!r}", "ids", known)
        chosen = [item for item in chosen if item["id"] in ids]
    budget = None
    if plan_value["harness"] == "claude-code" and not dry_run:      # the gates come before anything is built
        preflight(allow_paid, budget_usd, expected_org)
        if plan_value.get("code") != code_identity():
            raise _error("code_changed", "the code changed since the plan", "plan.json code", ["a new plan"])
        if not math.isfinite(run_usd) or not 0 < run_usd <= budget_usd:
            raise _error("invalid_config", "the per-run ceiling must be positive and within the budget", "run_usd",
                         [f"0 < run_usd <= {budget_usd}"])
        budget = Budget(budget_usd, sum(_spent(_run_json(out / i["dir"]), run_usd) for i in plan_value["runs"]))
    opts = {"run_usd": run_usd, "run_seconds": run_seconds,
            "arms": {name: _load_arm(plan_value, name) for name in plan_value["arms"]}}
    if dry_run:
        return {"dry_run": True, "runs": [_dry(out, plan_value, item, opts) for item in chosen]}
    with ThreadPoolExecutor(max_workers=workers, thread_name_prefix="field") as pool:
        results = list(pool.map(lambda item: _execute(out, plan_value, item, budget, opts), chosen))
    return {"dry_run": False, "spent_usd": None if budget is None else round(budget.spent, 6), "runs": results}


def grade_all(out: str | Path) -> dict:
    """field_grade.grade on every run folder with a journal; a failing grade is reported, the rest still run."""
    from .field_grade import grade
    graded, failed = [], {}
    for run_dir in sorted(Path(out).resolve().glob("runs/*/*")):
        if (run_dir / TRANSCRIPT).is_file() or (run_dir / STEPS).is_file():
            try:
                grade(run_dir)
                graded.append(run_dir.as_posix())
            except Exception as failure:  # noqa: BLE001
                failed[run_dir.as_posix()] = f"{type(failure).__name__}: {failure}"
    return {"graded": len(graded), "failed": failed}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    p = commands.add_parser("plan")
    p.add_argument("--templates", required=True, help="comma separated")
    p.add_argument("--seeds", required=True, help="1-5 or 1,3,7")
    p.add_argument("--arms", required=True, help="comma separated arms: names (benchmarks/arms/NAME.toml) or paths to a TOML file; "
                   "each run folder is named by the arm's `name`")
    p.add_argument("--harness", choices=HARNESSES, default="scripted")
    p.add_argument("--model")
    p.add_argument("--effort", default="default")
    p.add_argument("--steps", type=int, default=40)
    p.add_argument("--chatter", choices=CHATTER, default="off")
    p.add_argument("--compact-tokens", type=int, default=25_000, help="--loss auto: compact at about N tokens; 0 disables it")
    p.add_argument("--loss", choices=LOSS_MODES, help="forced: pause and /compact after --loss-after; auto: Claude Code's own; "
                   "off: never. Default: auto for claude-code, off for scripted (it loses context only when forced)")
    p.add_argument("--loss-after", default="", help="--loss forced: the steps to pause after, e.g. 7,14,21")
    p.add_argument("--source", choices=SOURCES, default="sim", help="recorded: --templates are package ids, --seeds 0")
    p.add_argument("--packages", type=Path, help="recorded: the folder of packages (default $LOCI_PACKAGES)")
    p.add_argument("--profile", choices=PROFILES)
    p.add_argument("--drift", type=float, default=0.0, help="odometry error, metres per metre travelled (0 is exact)")
    p.add_argument("--writer", choices=tuple(WRITERS), default="ideal", help="the scripted agent's write noise; live agents ignore it")
    p.add_argument("--long", action="store_true", help="allow over 100 steps (a long test, run by hand only)")
    p.add_argument("--out", type=Path, required=True)
    r = commands.add_parser("run")
    r.add_argument("--out", type=Path, required=True)
    r.add_argument("--allow-paid", action="store_true")
    r.add_argument("--budget-usd", type=float)
    r.add_argument("--run-usd", type=float, default=1.5, help="each paid run's ceiling (--max-budget-usd), reserved while it runs")
    r.add_argument("--run-seconds", type=float, default=1800.0)
    r.add_argument("--workers", type=int, default=2, help=f"1..{MAX_WORKERS}")
    r.add_argument("--expected-org", "--org", help=ORG_HELP)
    r.add_argument("--ids", help="comma separated run ids (template-sSEED/arm) to play; default all")
    r.add_argument("--dry-run", action="store_true", help="print each run's invocation; write and start nothing")
    g = commands.add_parser("grade")
    g.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        if args.command == "plan":
            value = plan(args.out, args.templates.split(","), _seeds(args.seeds), args.arms.split(","),
                         harness_name=args.harness, model=args.model, effort=args.effort,
                         steps=args.steps, chatter=args.chatter, compact_tokens=args.compact_tokens, long=args.long,
                         source=args.source, loss=args.loss, loss_after=_steps(args.loss_after), profile=args.profile, packages=args.packages,
                         drift=args.drift, writer=args.writer)
        elif args.command == "run":
            value = run_all(args.out, allow_paid=args.allow_paid, budget_usd=args.budget_usd, run_usd=args.run_usd,
                            run_seconds=args.run_seconds, workers=args.workers, expected_org=args.expected_org,
                            dry_run=args.dry_run, ids=args.ids.split(",") if args.ids else None)
        else:
            value = grade_all(args.out)
    except BenchError as error:
        print(json.dumps(error.as_dict()), file=sys.stderr)
        return 2
    print(json.dumps(value, indent=1))
    if args.command == "run" and not value["dry_run"]:
        return int(any(r["status"] in ("failed", "prepare_failed", "code_changed") for r in value["runs"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
