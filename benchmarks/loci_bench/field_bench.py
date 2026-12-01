"""T3 field benchmark: admission, the profiles and quick's two looks (benchmarks/field/README.md).

    uv run --group e2e python -m loci_bench.field_bench admit [--out OUT --templates a,b]
    uv run --group e2e python -m loci_bench.field_bench run PROFILE --arms A[,B] [--out OUT] [--model M --effort E --writer ideal|noisy
        --decide primary|reground_share|unsure_read_share --allow-paid --budget-usd X --org ID]
    uv run --group e2e python -m loci_bench.field_bench report OUT [--against BASE_OUT --baseline ARM]

`admit` is free: every dev task (templates x seeds 1-10) and held-out task (seeds 11-15) gets four scripted runs (24 steps, an ideal
writer, odometry drift DRIFT; loci without a loss, and loci, none and context with forced losses after steps 7, 14 and 21: the `context`
arm keeps its whole context whatever the plan says, so it is the reference) and a constant answer
scored offline (the dev tasks' leave-one-out constants; held-out tasks never tune them); a task joins `tasks.json` only when it is
solvable, unearned by inaction and discriminating (`judge`); every rejection is logged in `rejections.jsonl`. `run` plays a profile
on the admitted tasks through field_run (plan, run_all, grade_all) and writes OUT/bench.json (profile, key, code, baseline); the
first arm is the baseline and is always played beside the variants, never reused from an earlier output. quick plays 12 tasks,
reports, and extends (12 more) only the arms whose stop rule says `extend`: an arm's decision freezes at its first stop. One arm
alone plays every task of every look and decides nothing (a baseline for `report --against`). Every profile plays odometry drift
DRIFT; `scripted` writes through the noisy scripted writer unless `--writer ideal`. `report` is field_report. Paid profiles need
--allow-paid, --budget-usd and the billing orgId (--org or LOCI_BENCH_ORG)."""
from __future__ import annotations

import argparse
import json
import statistics
import sys
from collections import Counter
from datetime import UTC, datetime
from itertools import pairwise
from pathlib import Path

from . import field_arms, field_report, field_run, question_score
from .errors import BenchError
from .field_grade import _scored
from .field_types import ASKS, PROFILES, TRUTH, rows

ROOT = Path(__file__).resolve().parents[2]
BENCH = field_report.BENCH
RESULTS = ROOT / "benchmarks" / "results" / "bench"
TASKS, REJECTIONS, BENCH_JSON, FAMILIES = "tasks.json", "rejections.jsonl", "bench.json", field_report.FAMILIES
DEV_SEEDS, HELD_SEEDS = range(1, 11), range(11, 16)           # dev: seeds 1-10; full: held-out seeds 11-15 (5 per template), admitted too
QUICK, EXTENSION = 3, 3                                       # admitted dev tasks per template at quick's first look and added at its second
ADMISSION = {"solvable": 0.8, "none": 0.5, "constant": 0.4, "gap": 0.3, "questions": 6,     # plan §3, admission 1-3
             "family_questions": 2,        # a family gates solvability only with this many graded questions in the no-loss run
             "predictable": 0.5}           # a family whose constant answer scores this over the dev tasks needs no memory: dropped
PROFILE_SPECS = {                                             # plan §3: steps, losses after, workers, each paid run's ceiling
    "smoke": {"harness": "scripted", "steps": 10, "after": [4, 7], "workers": 4, "run_usd": 0.5},
    "scripted": {"harness": "scripted", "steps": 24, "after": [7, 14, 21], "workers": 4, "run_usd": 0.0},
    "quick": {"harness": "claude-code", "steps": 24, "after": [7, 14, 21], "workers": 12, "run_usd": 1.0},
    "full": {"harness": "claude-code", "steps": 40, "after": [10, 21, 30], "workers": 12, "run_usd": 1.5}}   # never a loss on a fixed ask (step 20)
BY_HAND = ["auto compaction (loss.mode auto)", "Sonnet 5.5 high", "image sim on 2 templates", "the 21 recorded packages"]   # plan §3, full
DEFAULT_BASELINE = "loci"
DECIDE = field_report.DECIDE                                  # the measures whose stop rule decides an arm (field_report's paired blocks)
DRIFT = 0.02                                                  # odometry error, metres per metre travelled, in every profile and in admission
WRITERS = ("ideal", "noisy")                                  # the scripted agent's write noise (field_run.plan `writer`)
OFF = {"mode": "off", "after": [], "compact_tokens": 0}


def _error(code: str, message: str, where: str, allowed: list[str] | None = None) -> BenchError:
    return BenchError(code, message, where=where, allowed=allowed or [])


def _templates() -> list[str]:
    return list(field_run._e2e("field_scenes").TEMPLATES)


def _stamp() -> str:
    return datetime.now(UTC).strftime("%Y%m%d-%H%M%S")


def _play(out: Path, *, templates: list[str], seeds: list[int], arms: list[str], harness: str, loss: dict, profile: str, steps: int,
          model: str | None = None, effort: str = "default", ids: list[str] | None = None,
          workers: int = 4, run_usd: float = 1.0, allow_paid: bool = False, budget_usd: float | None = None,
          drift: float = 0.0, writer: str = "ideal", org: str | None = None) -> dict:
    """Plan OUT when new, play its runs (IDS: only those) and grade them: the one place this module calls field_run. LOSS is
    {"mode", "after", "compact_tokens"}; field_run.plan takes them as `loss`, `loss_after` and `compact_tokens`; DRIFT and
    WRITER are its dials of the same names (a live harness ignores the writer)."""
    if not (out / "plan.json").is_file():
        field_run.plan(out, templates, seeds, arms, harness_name=harness, model=model, effort=effort,
                       steps=steps, source="sim", loss=loss["mode"], loss_after=loss.get("after"),
                       compact_tokens=loss.get("compact_tokens", 25_000), profile=profile, drift=drift, writer=writer)
    else:
        _same_plan(out, templates=templates, seeds=seeds, arms=arms, harness=harness, loss=loss, steps=steps, drift=drift, writer=writer)
    played = field_run.run_all(out, ids=ids, workers=workers, run_usd=run_usd, allow_paid=allow_paid, budget_usd=budget_usd,
                               expected_org=org)
    field_run.grade_all(out)
    return played


def _same_plan(out: Path, *, templates: list[str], seeds: list[int], arms: list[str], harness: str, loss: dict, steps: int,
               drift: float, writer: str) -> None:
    """An OUT planned before is played again only for the plan asked for (quick's second look): a folder planned with other arms,
    tasks, losses or dials, or by an older admission, is refused rather than silently graded as if it were this one."""
    plan = _json(out / "plan.json") or {}
    sources = plan.get("arm_sources") or {}
    planned = {(r.get("template"), r.get("seed")) for r in plan.get("runs") or []}
    differs = [key for key, ok in (
        ("arms", all(a in sources.values() or a in sources for a in arms)),
        ("tasks", all((t, s) in planned for t in templates for s in seeds)),
        ("harness", plan.get("harness") == harness),
        ("loss", (plan.get("loss") or {}).get("mode") == loss["mode"] and (plan.get("loss") or {}).get("after", []) == (loss.get("after") or [])),
        ("steps", plan.get("steps") == steps),
        ("drift", plan.get("drift", 0.0) == drift),
        ("writer", plan.get("writer", "ideal") == writer)) if not ok]
    if differs:
        raise _error("plan_mismatch", f"{out} was planned with other {', '.join(differs)}", str(out / "plan.json"),
                     ["a new output directory"])


def _json(path: Path) -> dict | list | None:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


# --- admission ---------------------------------------------------------------------------------------------------------

def _graded(grades: dict | None) -> list[dict]:
    found = (grades or {}).get("questions")
    return [q for q in found if isinstance(q, dict) and q.get("graded") and isinstance(q.get("score"), (int, float))] if isinstance(found, list) else []


def weakest_family(grades: dict | None, families: set[str] | None = None) -> float | None:
    """The weakest family's mean score among FAMILIES (all, when None) in one run's GRADES. Only families with
    ADMISSION["family_questions"] graded questions gate: one question is the scripted reference's judgement, not the family's
    (`thin_families` lists the others). Families outside the primary (asked only at fixed steps) are reported, never gating."""
    return best_reference([grades], families)


def best_reference(references: list[dict | None], families: set[str] | None = None) -> float | None:
    """The weakest family's mean, each family scored by the best of REFERENCES (the no-loss runs' grades): solvable means every
    family the primary counts is answered at 0.8 or above by some scripted agent, with its whole context or through loci. No one
    reference gates: the store-free agent counts by a 3 m rule that splits a walker into several (trail and scout counts 0.0-0.3
    where loci's fusion scores 0.6-1.0), and loci's misses are loci findings, not the task's."""
    means: dict[str, float] = {}
    for grades in references:
        for family, scores in _by_family(grades, families).items():
            if len(scores) >= ADMISSION["family_questions"]:
                means[family] = max(means.get(family, 0.0), sum(scores) / len(scores))
    return min(means.values()) if means else None


def _by_family(grades: dict | None, families: set[str] | None) -> dict[str, list[float]]:
    by_family: dict[str, list[float]] = {}
    for q in _graded(grades):
        if families is None or q.get("family") in families:
            by_family.setdefault(q.get("family"), []).append(q["score"])
    return by_family


def thin_families(grades: dict | None, families: set[str] | None = None) -> list[str]:
    """The FAMILIES with fewer graded questions than `weakest_family` needs to gate: reported in the task's evidence, never judged."""
    return sorted(f for f, v in _by_family(grades, families).items() if len(v) < ADMISSION["family_questions"])


def post_loss_memory(grades: dict | None, drop: set[str] | frozenset = frozenset()) -> tuple[float | None, int]:
    """(mean score, count) of the graded post-loss questions that need memory, outside the DROP families."""
    scores = [q["score"] for q in _graded(grades)
              if q.get("trigger") == "after_loss" and q.get("memory") is True and q.get("family") not in drop]
    return (sum(scores) / len(scores) if scores else None), len(scores)


def primary_families(grades: dict | None, drop: set[str] | frozenset = frozenset()) -> set[str]:
    """The families a run's post-loss memory questions came from, outside DROP: what the primary score counts for this task."""
    return {q.get("family") for q in _graded(grades)
            if q.get("trigger") == "after_loss" and q.get("memory") is True and q.get("family") not in drop}


def _memory_questions(run: Path) -> list[tuple[dict, dict]]:
    """(ask, question) for every graded post-loss memory question the run asked (asks.jsonl carries the truth)."""
    return [(ask, q) for ask in rows(run / ASKS) if ask.get("trigger") == "after_loss" for q in ask.get("questions") or []
            if q.get("memory") is True and q.get("family") != "plan" and "truth" in q]


def constants(runs: list[Path]) -> dict[str, float | str]:
    """Each family's constant answer: the median truth of its post-loss memory questions over RUNS (the most common truth for
    a choice, ties to the first in sorted order): what an agent that never looked would say."""
    truths: dict[str, list] = {}
    for run in runs:
        for _, q in _memory_questions(run):
            truths.setdefault(q["family"], []).append(q["truth"])
    return {family: (statistics.median(v) if all(isinstance(x, (int, float)) and not isinstance(x, bool) for x in v)
                     else min(Counter(map(str, v)).items(), key=lambda kv: (-kv[1], kv[0]))[0]) for family, v in truths.items()}


def constant_scores(run: Path, answers: dict[str, float | str]) -> list[tuple[str, float]]:
    """(family, score) of the constant answer on each of the run's post-loss memory questions, graded as field_grade grades."""
    truth = rows(run / TRUTH)
    times = {r["step"]: float(r["t_s"]) for r in truth if "step" in r and "t_s" in r}
    gaps = [b - a for a, b in pairwise(sorted(times.values())) if b > a]
    interval = statistics.median(gaps) if gaps else None
    out = []
    for ask, q in _memory_questions(run):
        if q["family"] not in answers:                  # no other run asked it: a constant has nothing to guess from
            out.append((q["family"], 0.0))
            continue
        answer = {"answer": answers[q["family"]], "low": None, "high": None, "confidence": 0.5, "unknown": False, "basis": "constant"}
        out.append((q["family"], question_score.score(_scored(q, ask, times, interval), answer)["score"]))
    return out


def constant_score(run: Path, answers: dict[str, float | str], drop: set[str] | frozenset = frozenset()) -> float | None:
    """The mean score of the constant answer on the run's post-loss memory questions outside the DROP families."""
    scores = [score for family, score in constant_scores(run, answers) if family not in drop]
    return sum(scores) / len(scores) if scores else None


def predictable(runs: list[Path]) -> tuple[dict[str, float], list[dict[str, float | str]]]:
    """Families a constant answer predicts, and each run's constant. A run's constant is the median (or most common) truth of
    the OTHER runs (leave one out, every template): what an agent that never looked could guess, never fitted to the run it
    answers. A family whose constant scores at least ADMISSION["predictable"] over RUNS tests no memory (path length is about
    steps times stride) and leaves the primary score. Returns ({family: the constant's mean}, the per-run constants)."""
    answers = [constants(runs[:i] + runs[i + 1:]) for i in range(len(runs))]
    by_family: dict[str, list[float]] = {}
    for run, answer in zip(runs, answers):
        for family, score in constant_scores(run, answer):
            by_family.setdefault(family, []).append(score)
    found = {family: round(sum(v) / len(v), 3) for family, v in sorted(by_family.items()) if sum(v) / len(v) >= ADMISSION["predictable"]}
    return found, answers


def judge(evidence: dict) -> list[str]:
    """Why a task is not admitted (empty: admitted), by plan §3's admission 1-3 on the scripted runs' evidence."""
    a, reasons = ADMISSION, []
    best, loci, none, constant = (evidence[k] for k in ("reference", "loci_forced", "none_forced", "constant"))
    if best is None:
        reasons.append(f"solvable: no scripted reference without a loss answered {a['family_questions']} questions in any primary family")
    elif best < a["solvable"]:
        reasons.append(f"solvable: the best scripted reference without a loss (whole context, or loci) scores {best:.2f} on the weakest "
                       f"primary family, below {a['solvable']}")
    if none is None or loci is None:
        reasons.append("discriminates: no post-loss memory score in a forced-loss run to compare")
    else:
        if none > a["none"]:
            reasons.append(f"unearned by inaction: the scripted none agent scores {none:.2f} after a loss, above {a['none']}")
        if loci - none < a["gap"]:
            reasons.append(f"discriminates: loci minus none is {loci - none:.2f}, below {a['gap']}")
    if constant is not None and constant > a["constant"]:
        reasons.append(f"unearned by inaction: a constant answer scores {constant:.2f}, above {a['constant']}")
    if evidence["memory_questions"] < a["questions"]:
        reasons.append(f"discriminates: {evidence['memory_questions']} post-loss memory questions, fewer than {a['questions']}")
    return reasons


def _run_dir(out: Path, template: str, seed: int, arm: str) -> Path:
    return out / "runs" / f"{template}-s{seed}" / arm


def admit(out: str | Path | None = None, *, templates: list[str] | None = None, bench: Path = BENCH) -> list[dict]:
    """Play the dev and held-out tasks (free, scripted), judge each by the same rules (solvability on the best no-loss reference per
    family, `best_reference`; each reference's own score is reported as `context` and `loci_no_loss`), and write BENCH/tasks.json and append the
    rejections to rejections.jsonl. The constant answers and the predictable families come from the dev tasks alone: a held-out
    task is judged against a constant it never shaped, and never changes what the primary counts."""
    templates = templates or _templates()
    out = Path(out) if out else RESULTS / f"{_stamp()}-admit"
    spec = PROFILE_SPECS["scripted"]
    forced = {"mode": "forced", "after": spec["after"], "compact_tokens": 0}
    common = {"templates": templates, "seeds": [*DEV_SEEDS, *HELD_SEEDS], "harness": "scripted", "profile": "scripted", "steps": spec["steps"],
              "drift": DRIFT, "writer": "ideal"}                   # admission judges tasks, not writers: the ideal one
    _play(out / "no-loss", arms=[DEFAULT_BASELINE], loss=OFF, **common)           # loci without a loss
    _play(out / "forced", arms=[DEFAULT_BASELINE, "none", "context"], loss=forced, **common)   # context keeps its context: the reference
    dev = [(t, s) for t in templates for s in DEV_SEEDS]
    forced_runs = [_run_dir(out / "forced", t, s, DEFAULT_BASELINE) for t, s in dev]
    keys, answers = predictable(forced_runs)
    answer_of, held_answer = dict(zip(dev, answers)), constants(forced_runs)
    drop = set(keys)
    found, now, rev = [], datetime.now(UTC).isoformat(), field_run.code_identity()["rev"]
    for split, seeds in (("dev", DEV_SEEDS), ("held-out", HELD_SEEDS)):
        for template, seed in ((t, s) for t in templates for s in seeds):
            grades = {name: _json(_run_dir(out / folder, template, seed, arm) / "grades.json")
                      for name, folder, arm in (("context", "forced", "context"), ("loci_no_loss", "no-loss", DEFAULT_BASELINE),
                                                ("loci", "forced", DEFAULT_BASELINE), ("none", "forced", "none"))}
            loci, count = post_loss_memory(grades["loci"], drop)
            primary = primary_families(grades["loci"], drop)
            evidence = {"reference": best_reference([grades["context"], grades["loci_no_loss"]], primary),
                        "context": weakest_family(grades["context"], primary), "loci_no_loss": weakest_family(grades["loci_no_loss"], primary),
                        "thin_families": thin_families(grades["context"], primary), "loci_forced": loci,
                        "none_forced": post_loss_memory(grades["none"], drop)[0],
                        "constant": constant_score(_run_dir(out / "forced", template, seed, DEFAULT_BASELINE),
                                                   answer_of.get((template, seed), held_answer), drop),
                        "memory_questions": count}
            reasons = judge(evidence)
            found.append({"id": f"{template}-s{seed}", "source": "sim", "template": template, "seed": seed, "split": split,
                          "admitted": not reasons, "evidence": evidence, "reasons": reasons})
    bench.mkdir(parents=True, exist_ok=True)
    (bench / TASKS).write_text(json.dumps(found, indent=1) + "\n", encoding="utf-8")
    (bench / FAMILIES).write_text(json.dumps({"predictable": keys, "rule": f"a constant answer (the other dev tasks' median "
                                              f"or most common truth) scores {ADMISSION['predictable']} or more: left out of the "
                                              "primary score", "rev": rev},
                                             indent=1) + "\n", encoding="utf-8")
    with (bench / REJECTIONS).open("a", encoding="utf-8") as log:
        for row in (r for r in found if not r["admitted"]):
            log.write(json.dumps({"id": row["id"], "reasons": row["reasons"], "evidence": row["evidence"], "rev": rev, "at": now}) + "\n")
    return found


# --- profiles ----------------------------------------------------------------------------------------------------------

def look_sizes(profile: str) -> tuple[int, ...] | None:
    """The pairs at each look of a profile's stop rule, cumulative, and the one source of them: quick plays QUICK tasks per
    template, then EXTENSION more (12 and 24 with four templates); every other profile has a single look (None)."""
    n = len(_templates())
    return (QUICK * n, (QUICK + EXTENSION) * n) if profile == "quick" else None


def looks(profile: str, tasks: list[dict]) -> list[list[tuple[str, int]]]:
    """The (template, seed) tasks a profile plays, one list per look: smoke is seed 1 of every template, scripted every admitted
    dev task, quick the first look's pairs admitted dev tasks taken round robin across templates in seed order (a template with
    too few admitted tasks lends its slots to the others) and then up to the next block, full the admitted held-out tasks."""
    admitted = sorted((r["template"], r["seed"]) for r in tasks if r.get("admitted") and r.get("split") == "dev" and r.get("source") == "sim")
    if profile == "smoke":
        return [[(t, 1) for t in _templates()]]
    if profile == "full":
        return [sorted((r["template"], r["seed"]) for r in tasks if r.get("admitted") and r.get("split") == "held-out" and r.get("source") == "sim")]
    if profile == "scripted":
        return [admitted]
    per = {t: [s for u, s in admitted if u == t] for t, _ in admitted}
    order = [(t, seeds[i]) for i in range(max(map(len, per.values()), default=0)) for t, seeds in per.items() if i < len(seeds)]
    first, both = look_sizes("quick")
    return [order[:first], order[first:both]]


def ask_clashes(steps: int, after: list[int], tasks: list[tuple[str, int]]) -> list[str]:
    """The tasks whose scenario asks a fixed question on a step the session is paused after: the ask would open and the pause
    would close the turn in one packet, and arms would split on it. The loss steps are the profile's, so `run` refuses."""
    build = field_run._e2e("field_scenes").build
    return [f"{t}-s{s}: a fixed ask at step {ask['step']} falls on a loss step" for t, s in tasks
            for ask in build(t, s, steps=steps).asks["fixed"] if ask["step"] in after]


def _write_meta(out: Path, meta: dict) -> None:
    (out / BENCH_JSON).write_text(json.dumps(meta, indent=1) + "\n", encoding="utf-8")


def run(profile: str, arms: list[str], *, out: str | Path | None = None, model: str | None = None, effort: str = "default",
        allow_paid: bool = False, budget_usd: float | None = None, tasks_path: Path | None = None, decide: str = "primary",
        writer: str | None = None, org: str | None = None) -> dict:
    """Play PROFILE with ARMS: the first is the baseline, played here beside the variants (all arms, then only the arms still
    undecided plus the baseline). One arm alone plays every task of every look in one batch and decides nothing. An arm's decision
    on DECIDE (`primary`; `reground_share` or `unsure_read_share` for a prompt or doc arm) freezes at its first stop. Every
    profile plays odometry drift DRIFT; WRITER is the scripted agent's noise (default: `noisy` for the scripted profile, else
    `ideal`; a live harness ignores it)."""
    if profile not in PROFILE_SPECS:
        raise _error("unknown_profile", f"no profile {profile!r}", "profile", list(PROFILES))
    if decide not in DECIDE:
        raise _error("invalid_config", f"{decide!r} is not a deciding measure", "decide", list(DECIDE))
    writer = writer or ("noisy" if profile == "scripted" else "ideal")
    if writer not in WRITERS:
        raise _error("invalid_config", f"{writer!r} is not a writer", "writer", list(WRITERS))
    spec = PROFILE_SPECS[profile]
    paid = spec["harness"] == "claude-code"
    if paid and not allow_paid:
        raise _error("paid_disabled", f"profile {profile} runs a model and costs money", "allow_paid", ["--allow-paid --budget-usd N"])
    tasks = _json(Path(tasks_path or BENCH / TASKS))
    if profile != "smoke" and not tasks:
        raise _error("no_tasks", "no admitted tasks: run `field_bench admit` first", str(tasks_path or BENCH / TASKS))
    plan_looks = [x for x in looks(profile, tasks or []) if x]
    if not plan_looks:
        raise _error("no_tasks", f"no admitted task for profile {profile}", "tasks", ["field_bench admit"])
    clashes = ask_clashes(spec["steps"], spec["after"], sorted({task for one in plan_looks for task in one}))
    if clashes:
        raise _error("ask_on_loss", f"profile {profile} pauses on a fixed ask: {clashes[0]}", "profile", clashes)
    if profile == "full":
        arms = list(dict.fromkeys([*arms, *field_report.KNOWN_BELOW]))       # the known order is checked in every full
    specs = list(arms)                                    # as typed (a name or a TOML path): what field_run.plan loads
    name_of = {a: field_arms.load(a)["name"] for a in specs}
    arms = [name_of[a] for a in specs]                    # runs, ids, decisions and reports are keyed by the arm's name
    requested, model = model, model or ("claude-haiku-4-5" if paid else "scripted")
    loss = {"mode": "forced", "after": spec["after"], "compact_tokens": 0}
    key = {"profile": profile, "steps": spec["steps"], "loss_after": spec["after"], "model": model, "effort": effort,
           "drift": DRIFT, "writer": writer}
    baseline, variants = arms[0], arms[1:]
    if not variants:
        plan_looks = [[task for one in plan_looks for task in one]]               # a baseline alone: every look's tasks in one batch
    out = Path(out) if out else RESULTS / f"{_stamp()}-{profile}-{'+'.join(arms)}"
    meta = {"profile": profile, "decide": decide, "key": {**key, "arms": {name_of[a]: field_arms.fingerprint(field_arms.load(a)) for a in specs}},
            "code": field_run.code_identity(), "created": datetime.now(UTC).isoformat(), "baseline": {"arm": baseline},
            "looks": [[f"{t}-s{s}" for t, s in one] for one in plan_looks], "decisions": []}
    templates = sorted({t for one in plan_looks for t, _ in one})
    seeds = sorted({s for one in plan_looks for _, s in one})
    out.mkdir(parents=True, exist_ok=True)
    _write_meta(out, meta)
    common = {"templates": templates, "seeds": seeds, "arms": specs, "harness": spec["harness"], "loss": loss, "profile": profile,
              "steps": spec["steps"], "model": model, "effort": effort, "workers": spec["workers"], "run_usd": spec["run_usd"],
              "allow_paid": allow_paid, "budget_usd": budget_usd, "drift": DRIFT, "writer": writer, "org": org}
    result, frozen, pending = {"out": str(out), "looks": []}, {}, variants
    for one in plan_looks:
        players = [baseline, *pending]                                                  # the baseline is played in every look
        result["looks"].append(_play(out, ids=[f"{t}-s{s}/{a}" for t, s in one for a in players], **common))
        if not variants:
            break
        value = report(out, baseline=baseline, decide=decide)                          # report.md and report.json, after every look
        now = {}
        for arm in variants:
            block = value["paired"].get(arm)
            now[arm] = frozen.get(arm) or (block[decide]["decision"] if block else None)
            if arm not in frozen and now[arm] not in (None, "extend"):
                frozen[arm] = now[arm]                                                  # the first stop is the decision
        meta["decisions"].append(now)
        _write_meta(out, meta)
        pending = [a for a in variants if a not in frozen]
        if not pending:
            break
    if profile == "smoke" and allow_paid:                  # the live part of smoke: one task, one paid run per arm
        result["live"] = _play(out / "live", templates=["fetch_return"], seeds=[1], arms=specs[:1], harness="claude-code", loss=loss,
                               profile=profile, steps=spec["steps"], model=requested or "claude-haiku-4-5", effort=effort, workers=1,
                               run_usd=spec["run_usd"], allow_paid=True, budget_usd=budget_usd, drift=DRIFT, writer=writer, org=org)
    if profile == "full":
        result["by_hand"] = BY_HAND
    result["decisions"] = meta["decisions"][-1] if meta["decisions"] else None
    return result


def report(out: str | Path, *, against: str | Path | None = None, baseline: str | None = None, decide: str | None = None) -> dict:
    """field_report for OUT, against the baseline arm its bench.json records unless BASELINE says otherwise (and, with AGAINST, that
    arm's runs in another output); writes report.md/json. DECIDE is the measure the report leads with (default: the one bench.json
    records). A baseline read from another output is graded again first, so a change to the grader applies to both sides."""
    out = Path(out)
    meta = _json(out / BENCH_JSON) or {}
    arm = baseline or (meta.get("baseline") or {}).get("arm")
    if not arm:
        raise _error("no_baseline", "this output records no baseline arm", str(out), ["--baseline ARM"])
    if against:
        failed = field_run.grade_all(against)["failed"]
        if failed:
            raise _error("regrade_failed", f"{len(failed)} runs of {against} could not be graded again", str(against), sorted(failed.values()))
    value = field_report.report(out, arm, against=against, predictable=field_report.dropped_families(), looks=look_sizes(meta.get("profile", "")),
                                decide=decide or meta.get("decide") or "primary")
    (out / "report.json").write_text(json.dumps(value, indent=1) + "\n", encoding="utf-8")
    (out / "report.md").write_text(field_report.markdown(value), encoding="utf-8")
    return value


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    a = commands.add_parser("admit")
    a.add_argument("--out", type=Path)
    a.add_argument("--templates", help="comma separated; default every template")
    r = commands.add_parser("run")
    r.add_argument("profile", choices=PROFILES)
    r.add_argument("--arms", required=True, help="comma separated; the first is the baseline, played beside the variants")
    r.add_argument("--out", type=Path)
    r.add_argument("--model")
    r.add_argument("--effort", default="default")
    r.add_argument("--decide", choices=DECIDE, default="primary", help="the measure that decides an arm: reground_share or unsure_read_share "
                   "for a prompt or doc arm")
    r.add_argument("--writer", choices=WRITERS, help="the scripted agent's write noise (default: noisy for scripted, else ideal)")
    r.add_argument("--allow-paid", action="store_true")
    r.add_argument("--budget-usd", type=float)
    r.add_argument("--org", help=field_run.ORG_HELP)
    p = commands.add_parser("report")
    p.add_argument("out", type=Path)
    p.add_argument("--against", type=Path)
    p.add_argument("--baseline")
    p.add_argument("--decide", choices=DECIDE, help="the measure the report leads with (default: the run's)")
    args = parser.parse_args(argv)
    try:
        if args.command == "admit":
            rows_ = admit(args.out, templates=args.templates.split(",") if args.templates else None)
            value = {"admitted": sum(r_["admitted"] for r_ in rows_), "rejected": sum(not r_["admitted"] for r_ in rows_), "tasks": str(BENCH / TASKS)}
        elif args.command == "run":
            value = run(args.profile, args.arms.split(","), out=args.out, model=args.model, effort=args.effort,
                        allow_paid=args.allow_paid, budget_usd=args.budget_usd, decide=args.decide, writer=args.writer, org=args.org)
        else:
            value = report(args.out, against=args.against, baseline=args.baseline, decide=args.decide)
            value = {"decisions": {arm: {m: b[m] for m in DECIDE} for arm, b in value["paired"].items()}, "known_order": value["known_order"],
                     "type_i_error": value["type_i_error"], "report": str(args.out / "report.md")}
    except BenchError as error:
        print(json.dumps(error.as_dict()), file=sys.stderr)
        return 2
    print(json.dumps(value, indent=1, default=str))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
