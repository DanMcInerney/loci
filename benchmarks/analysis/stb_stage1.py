"""Stage 1's decisive SpatiotemporalBench experiment, scored against its rules (LEDGER-AND-MENTAL-MAP.md §7; read after the runs,
never while one is live; writes nothing but the optional JSON).

    uv run --group e2e python -I benchmarks/analysis/stb_stage1.py --data RELEASE --cases CASES.txt --reference none \
        NAME=RUN[,RUN] ... [--v0 NAME] [--rule stage1|1b] [--json OUT]

Every arm is a finished SpatiotemporalBench run folder (several runs for one arm: each case is read from the run that holds it,
as `context` lives in two round 1 folders). Only cases every arm finished are scored; the others are listed with each arm's status
or error for them (round 2 4.4: no case is dropped without its reason).

For each answerable memory question (compaction.MEMORY's families, with evidence frames) of those cases:
- whether the arm's own compactions removed its evidence (a compaction after its last evidence frame and at or before the frame it was
  asked at; a frame is the image of a `next_frame` output, so a re-look image is not one);
- each arm's score;
- for an arm with a second-look tool (loci's `view`, tape's `frames`), whether it took a second look in the question's ask window
  before answering it: a call counts only if it showed a frame at or before the question's last evidence frame (for `view`, the files
  its legend says it showed; for `frames`, the labels its reply names as shown, `tape.shown_labels`). Tape's `frames` with no
  arguments shows the latest two frames, which the model already holds, and counts only when they reach back that far.

Printed:
- **the primary**: the fixed lost-evidence set (questions the reference's own compactions removed), each arm's mean per case, and
  the paired per-case differences with 95% t intervals;
- **the guard**: all answerable memory questions, the same way;
- **process and cost** per arm: compactions a case against the reference, input tokens and wall minutes a case, the context added a
  frame (round 2's 1.2: the prompt's growth between requests over the frames served), input tokens billed a frame served, writes and
  their refusals, second looks before the answers whose evidence the arm itself lost;
- **the verdicts**, one line per rule of 7, each PASS, FAIL (KILL) or n/a with its numbers:
  - the kill rule (`--rule stage1`, the default): `loci` minus `tape` on the fixed set above 0 (point estimate over cases) at no more cost
    (input tokens a case and compactions a case not above tape's), naming the part that fails;
  - or, with `--rule 1b`, stage 1b's non-inferiority rule in its place (AFTER-THE-KILL-RULE.md §5.5, fixed before the run): PASS when, as
    point estimates over cases, `loci` minus `tape` is at least -0.05 on the fixed lost-evidence set AND on all memory questions, AND loci's
    compactions a case are at most 1.1x tape's, AND its input tokens a case at most 1.2x tape's. Every part is printed with its numbers (the
    paired intervals of the two differences are for information: at 19 cases they are about +-0.10), and the failing parts are named;
  - compactions a case <= 1.5x the reference (kill above 1.6x), each arm;
  - a second look before at least 30% of the answers whose evidence the arm lost, each arm with a second-look tool;
  - refused writes within 2 points of V0's rate (`--v0`, default the arm named v0);
  - the context added a frame <= 1.35x the reference's (a diagnostic).
The process lines also give each arm's compactions and input tokens a case as a multiple of `tape`'s, when `tape` is one of the arms.
"""
from __future__ import annotations

import argparse
import json
import math
import re
import statistics
import sys
from pathlib import Path

from scipy import stats

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "stbench"))
sys.path.insert(0, str(HERE))
import stb_round as R
from compaction import MEMORY, compactions, context_growth, scores

from loci_bench.tape import shown_labels

RELOOK = {"view", "frames"}                  # the tools that show a stored frame again (loci, tape)
WRITES = {"remember", "notes"}               # a tape notes call writes only with text; loci's `remember` is the agent's write in both stages: its
                                             # look in stage 1, its annotation in 1b (the loop's recording is no call of the model's, and no journal event)
SHOWN_FILE = re.compile(r"([^\s,()]+) \([^)]*, shown\)")     # a `view` legend's "Files: k12.jpg (camera, image/jpeg, 41 kB, shown), ..."
FRAME_LABEL = re.compile(r"^k(\d+)")         # the header's label of a frame: k12, or the file name k12.jpg
COMPACTION_TARGET, COMPACTION_KILL = 1.5, 1.6
NONINF_MARGIN, NONINF_COMPACTIONS, NONINF_TOKENS = -0.05, 1.1, 1.2     # stage 1b's rule: score margin against tape, and the most cost against tape
RULES = ("stage1", "1b")
SECOND_LOOK_TARGET = 0.30
REFUSED_POINTS = 2.0
CONTEXT_TARGET = 1.35


def jl(path: Path) -> list[dict]:
    return [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines() if x.strip()] if path.is_file() else []


def finished(case: Path) -> bool:
    path = R.summary_path(case)
    if not (case / "rows.jsonl").is_file() or not path.is_file():
        return False
    return json.loads(path.read_text(encoding="utf-8")).get("status") == "complete"


def case_dir(runs: list[Path], case: str) -> Path | None:
    return next((run / "cases" / case for run in runs if finished(run / "cases" / case)), None)


def case_status(runs: list[Path], case: str) -> str:
    """How an arm's runs have the case: `complete`, else the summary's status and its failure message, or what is missing."""
    found = []
    for run in runs:
        folder = run / "cases" / case
        if not folder.is_dir():
            continue
        path = R.summary_path(folder)
        if not path.is_file():
            found.append("no summary")
            continue
        info = json.loads(path.read_text(encoding="utf-8"))
        found.append(str(info.get("status")) + (f" ({info['exec_failure_message']})" if info.get("exec_failure_message") else "")
                     + ("" if (folder / "rows.jsonl").is_file() else ", no rows.jsonl"))
    return "; ".join(found) or "no case folder"


def interval(values: list[float]) -> tuple[float, float, float] | None:
    if len(values) < 2:
        return None
    m, s = statistics.mean(values), statistics.stdev(values)
    h = stats.t.ppf(0.975, len(values) - 1) * s / math.sqrt(len(values))
    return m, m - h, m + h


def show(iv: tuple | None) -> str:
    return "n/a" if iv is None else f"{iv[0]:+.3f} [{iv[1]:+.3f}, {iv[2]:+.3f}]"


def second_look_tool(memory: dict | None) -> bool:
    """Whether a run's memory offers a way to see a stored frame again: tape, loci served over a files folder (stage 1), or the agent's
    recorded loci (1b: the loop put every frame in the place, so `view` shows them with no files folder)."""
    serve = (memory or {}).get("serve") or []
    return bool(memory) and (memory.get("name") == "tape" or "--files" in serve or "--recorded" in serve)


def shown_frames(call: dict) -> list[int]:
    """The frame numbers (case numbering) a `view` or `frames` call showed, read from its reply's text."""
    if call["tool"] == "view":
        names = SHOWN_FILE.findall(call["result"])
    else:
        names = shown_labels(call["result"])
    return [int(m.group(1)) for name in names if (m := FRAME_LABEL.match(name))]


def looked_back(call: dict, last: int) -> bool:
    """Whether a call showed a frame at or before a question's last evidence frame (a refused call showed nothing)."""
    return call["tool"] in RELOOK and not R.refused(call) and any(k <= last for k in shown_frames(call))


def ask_windows(case: Path) -> tuple[dict[str, list[dict]], list[dict], int, dict | None]:
    """Each answered label's memory calls in its ask window, every memory call, the frames served and the run's memory."""
    events = [e for e in jl(R.calls_path(case)) if e.get("event")]
    facts = R.journal(events)
    windows: dict[str, list[dict]] = {}
    for ask in facts["asks"]:
        for qid in ask["labels"].values():
            windows[qid] = ask["calls"]
    memory = next((e.get("memory") for e in events if e.get("event") == "run"), None)
    return windows, facts["calls"], facts["frames"], memory


def summary(case: Path) -> dict:
    return json.loads(R.summary_path(case).read_text(encoding="utf-8"))


def tokens_of(case: Path) -> tuple[float | None, float | None]:
    """(input tokens, wall minutes) of a case, from its summary."""
    s = summary(case)
    return (s.get("tokens") or {}).get("in"), (s["run_s"] / 60.0 if s.get("run_s") is not None else None)


def analyse(data: Path, cases: list[str], arms: dict[str, list[Path]], reference: str) -> dict:
    kept, dropped = [], {}
    for case in cases:
        if any(case_dir(runs, case) is None for runs in arms.values()):
            dropped[case] = {name: case_status(runs, case) for name, runs in arms.items()}
        else:
            kept.append(case)
    questions, per_case, tools = [], {name: {} for name in arms}, dict.fromkeys(arms, False)
    for case in kept:
        dirs = {name: case_dir(runs, case) for name, runs in arms.items()}
        meta = json.loads((data / "private" / case / "case.json").read_text(encoding="utf-8"))
        k0, n = meta["k0"], meta["k1"] - meta["k0"]
        asked = {q["qid"]: q for q in jl(data / "private" / case / "questions.jsonl")}
        comps = {name: compactions(d) for name, d in dirs.items()}
        sc = {name: scores(d) for name, d in dirs.items()}
        win = {name: ask_windows(d) for name, d in dirs.items()}
        for name, d in dirs.items():
            tokens, wall = tokens_of(d)
            calls = win[name][1]
            growth = context_growth(d)
            tools[name] = tools[name] or second_look_tool(win[name][3])
            writes = [c for c in calls if c["tool"] in WRITES and (c["tool"] != "notes" or c["args"].get("text"))]
            per_case[name][case] = {"compactions": len(comps[name]), "tokens": tokens, "wall_min": wall, "frames": win[name][2],
                                    "context_a_frame": growth[0] / growth[1] if growth and growth[1] else None,
                                    "writes": len(writes), "refused": sum(R.refused(c) for c in writes),
                                    "relooks": sum(c["tool"] in RELOOK for c in calls)}
        for g in jl(data / "private" / case / "gold.jsonl"):
            if g["family"] not in MEMORY or g.get("slice") == "unknown" or not g.get("evidence_k"):
                continue
            if not all(g["qid"] in sc[name] for name in arms):
                continue
            q = asked.get(g["qid"], {})
            at = q["decision_k"] - k0 if q.get("when") == "during" and q.get("decision_k") is not None else n
            last = max(g["evidence_k"]) - k0
            rec = {"case": case, "qid": g["qid"], "family": g["family"]}
            for name in arms:
                window = win[name][0].get(g["qid"], [])
                rec[name] = {"lost": any(last < c <= at for c in comps[name]), "score": sc[name][g["qid"]],
                             "relook": any(looked_back(c, last) for c in window)}
            questions.append(rec)
    return {"kept": kept, "dropped": dropped, "questions": questions, "per_case": per_case, "reference": reference, "tools": tools}


def case_means(questions: list[dict], name: str, chosen) -> dict[str, float]:
    by: dict[str, list[float]] = {}
    for q in questions:
        if chosen(q):
            by.setdefault(q["case"], []).append(q[name]["score"])
    return {case: statistics.mean(v) for case, v in by.items()}


def paired(a: dict[str, float], b: dict[str, float]) -> tuple | None:
    common = sorted(set(a) & set(b))
    return interval([a[c] - b[c] for c in common])


def arm_rows(result: dict, names: list[str]) -> dict[str, dict]:
    """Each arm's process and cost, over the scored cases."""
    q, ref, per = result["questions"], result["reference"], result["per_case"]
    mean = lambda rows, key: (statistics.mean(v) if (v := [r[key] for r in rows.values() if r[key] is not None]) else None)
    base_comp, base_ctx = mean(per[ref], "compactions"), mean(per[ref], "context_a_frame")
    out = {}
    for name in names:
        rows = per[name]
        comp, ctx = mean(rows, "compactions"), mean(rows, "context_a_frame")
        toks = [r["tokens"] for r in rows.values() if r["tokens"]]
        frames = sum(r["frames"] for r in rows.values())
        writes, refused = sum(r["writes"] for r in rows.values()), sum(r["refused"] for r in rows.values())
        own_lost = [r for r in q if r[name]["lost"]]
        out[name] = {"compactions": comp, "compaction_ratio": comp / base_comp if base_comp else None,
                     "tokens": statistics.mean(toks) if toks else None, "wall_min": mean(rows, "wall_min"),
                     "context_a_frame": ctx, "context_ratio": ctx / base_ctx if ctx and base_ctx else None,
                     "billed_a_frame": sum(toks) / frames if frames and toks else None, "writes": writes, "refused": refused,
                     "refused_rate": 100 * refused / writes if writes else None, "own_lost": len(own_lost),
                     "relooked": sum(r[name]["relook"] for r in own_lost), "second_look_tool": result["tools"][name]}
    if "tape" in out:                                                   # each arm against tape's cost
        for name, row in out.items():
            row["tape_compaction_ratio"] = ratio_to(row["compactions"], out["tape"]["compactions"])
            row["tape_token_ratio"] = ratio_to(row["tokens"], out["tape"]["tokens"])
    return out


def ratio_to(value: float | None, base: float | None) -> float | None:
    """VALUE as a multiple of BASE: None when either is unknown; a base of nothing makes a value of nothing 1.0 and anything else infinite."""
    if value is None or base is None:
        return None
    return value / base if base else (1.0 if not value else math.inf)


def noninferiority(result: dict, rows: dict[str, dict]) -> tuple[str, str]:
    """Stage 1b's rule (the module docstring): (PASS, FAIL or n/a, the four parts with their numbers, failing parts named first). n/a when
    no part fails and one cannot be measured."""
    ref, questions = result["reference"], result["questions"]
    parts: list[tuple[str, bool | None]] = []
    for title, chosen in (("fixed lost-evidence set", lambda r: r[ref]["lost"]), ("all memory questions", lambda r: True)):
        means = {name: case_means(questions, name, chosen) for name in ("loci", "tape")}
        common = sorted(set(means["loci"]) & set(means["tape"]))
        point = statistics.mean(means["loci"][c] - means["tape"][c] for c in common) if common else None
        gap = paired(means["loci"], means["tape"])
        text = f"{title}: loci - tape " + ("n/a" if point is None else f"{point:+.3f}" + (f" [{gap[1]:+.3f}, {gap[2]:+.3f}]" if gap else ""))
        parts.append((f"{text} per case (at least {NONINF_MARGIN:+.2f})", None if point is None else point >= NONINF_MARGIN - 1e-9))
    a, b = rows["loci"], rows["tape"]
    for title, ratio, limit, a_text, b_text in (
            ("compactions a case", a["tape_compaction_ratio"], NONINF_COMPACTIONS, f"{a['compactions']:.2f}", f"{b['compactions']:.2f}"),
            ("input tokens a case", a["tape_token_ratio"], NONINF_TOKENS, *(f"{x['tokens'] / 1e6:.2f}M" if x["tokens"] else "n/a" for x in (a, b)))):
        said = "n/a" if ratio is None else "unbounded" if math.isinf(ratio) else f"{ratio:.2f}x"
        parts.append((f"{title}: {a_text} against tape's {b_text}, {said} (at most {limit:.2f}x)", None if ratio is None else ratio <= limit + 1e-9))
    failing = [text.split(":")[0] for text, ok in parts if ok is False]
    unknown = [text.split(":")[0] for text, ok in parts if ok is None]
    verdict = "FAIL" if failing else "n/a" if unknown else "PASS"
    named = f"fails: {', '.join(failing)}" if failing else f"cannot be measured: {', '.join(unknown)}" if unknown else ""
    return verdict, (named + " | " if named else "") + "; ".join(f"{text} [{'n/a' if ok is None else 'ok' if ok else 'FAILS'}]" for text, ok in parts)


def verdicts(result: dict, names: list[str], v0: str, rule: str = "stage1") -> list[dict]:
    """The rules of 7, each as {"rule", "arm", "verdict", "detail"}: PASS, FAIL, KILL, OVER TARGET or n/a. With RULE `1b`, stage 1b's
    non-inferiority rule stands where the kill rule did."""
    ref, rows = result["reference"], arm_rows(result, names)
    fixed = lambda r: r[ref]["lost"]
    out = []

    def say(rule: str, arm: str, verdict: str, detail: str) -> None:
        out.append({"rule": rule, "arm": arm, "verdict": verdict, "detail": detail})

    if rule == "1b" and "loci" in names and "tape" in names:
        say("stage 1b non-inferiority (loci within 0.05 of tape's scores at most 1.1x its compactions and 1.2x its input tokens)", "loci",
            *noninferiority(result, rows))
    elif "loci" in names and "tape" in names:
        means = {name: case_means(result["questions"], name, fixed) for name in ("loci", "tape")}
        gain = paired(means["loci"], means["tape"])
        common = sorted(set(means["loci"]) & set(means["tape"]))
        point = statistics.mean(means["loci"][c] - means["tape"][c] for c in common) if common else None
        a, b = rows["loci"], rows["tape"]
        fails = []
        if point is None or point <= 0:
            fails.append(f"loci does not beat tape on the fixed set ({'n/a' if point is None else f'{point:+.3f}'} per case)")
        if a["tokens"] is not None and b["tokens"] is not None and a["tokens"] > b["tokens"]:
            fails.append(f"loci costs more input tokens a case ({a['tokens'] / 1e6:.2f}M against {b['tokens'] / 1e6:.2f}M)")
        if a["compactions"] > b["compactions"]:
            fails.append(f"loci compacts more a case ({a['compactions']:.2f} against {b['compactions']:.2f})")
        cost = f"; input tokens a case {a['tokens'] / 1e6:.2f}M against {b['tokens'] / 1e6:.2f}M" if a["tokens"] and b["tokens"] else ""
        said = "n/a" if point is None else f"{point:+.3f}" + (f" [{gain[1]:+.3f}, {gain[2]:+.3f}]" if gain else "")
        detail = f"loci - tape on the fixed set {said} per case{cost}; compactions a case {a['compactions']:.2f} against {b['compactions']:.2f}"
        say("kill rule (loci beats tape at no more cost)", "loci", "FAIL" if fails else "PASS", ("; ".join(fails) + " | " if fails else "") + detail)
    else:
        say("stage 1b non-inferiority" if rule == "1b" else "kill rule (loci beats tape at no more cost)", "-", "n/a", "needs arms named loci and tape")
    for name in names:
        r = rows[name]
        if name == ref or r["compaction_ratio"] is None:
            say(f"compactions a case <= {COMPACTION_TARGET}x {ref} (kill above {COMPACTION_KILL}x)", name, "n/a",
                "the reference" if name == ref else f"{ref} has no compactions")
            continue
        ratio = r["compaction_ratio"]
        verdict = "PASS" if ratio <= COMPACTION_TARGET else "OVER TARGET" if ratio <= COMPACTION_KILL else "KILL"
        say(f"compactions a case <= {COMPACTION_TARGET}x {ref} (kill above {COMPACTION_KILL}x)", name, verdict,
            f"{r['compactions']:.2f} a case, {ratio:.2f}x {ref}")
    for name in names:
        r = rows[name]
        rule = f"a second look before >= {SECOND_LOOK_TARGET:.0%} of the answers whose evidence the arm lost"
        if not r["second_look_tool"]:
            say(rule, name, "n/a", "no second-look tool")
        elif not r["own_lost"]:
            say(rule, name, "n/a", "no answer lost its evidence")
        else:
            share = r["relooked"] / r["own_lost"]
            say(rule, name, "PASS" if share >= SECOND_LOOK_TARGET else "FAIL", f"{r['relooked']}/{r['own_lost']} ({share:.0%})")
    base = rows.get(v0)
    for name in names:
        r, rule = rows[name], f"refused writes within {REFUSED_POINTS:g} points of {v0}'s"
        if name == v0 or r["refused_rate"] is None:
            say(rule, name, "n/a", "the baseline" if name == v0 else "no writes")
        elif base is None or base["refused_rate"] is None:
            say(rule, name, "n/a", f"no arm named {v0} with writes")
        else:
            gap = r["refused_rate"] - base["refused_rate"]
            say(rule, name, "PASS" if gap <= REFUSED_POINTS else "FAIL",
                f"{r['refused']}/{r['writes']} ({r['refused_rate']:.1f}%) against {base['refused_rate']:.1f}% ({gap:+.1f} points)")
    for name in names:
        r = rows[name]
        rule = f"context added a frame <= {CONTEXT_TARGET}x {ref} (diagnostic)"
        if name == ref or r["context_ratio"] is None:
            say(rule, name, "n/a", "the reference" if name == ref else "no session log")
        else:
            say(rule, name, "PASS" if r["context_ratio"] <= CONTEXT_TARGET else "FAIL",
                f"{r['context_a_frame']:.0f} tokens a frame, {r['context_ratio']:.3f}x {ref}")
    return out


def report(result: dict, names: list[str], pairs: list[tuple[str, str]], v0: str = "v0", rule: str = "stage1") -> list[str]:
    q, ref = result["questions"], result["reference"]
    fixed = lambda r: r[ref]["lost"]
    lines = [f"{len(result['kept'])} cases scored; dropped: {len(result['dropped']) or 'none'}"]
    for case, status in result["dropped"].items():
        lines.append(f"  dropped {case}: " + "; ".join(f"{name} {why}" for name, why in status.items()))
    lines += [f"{len(q)} answerable memory questions; fixed set (lost in {ref}): {sum(fixed(r) for r in q)}", ""]
    for title, chosen in (("PRIMARY: the fixed lost-evidence set", fixed), ("GUARD: all memory questions", lambda r: True)):
        lines.append(title)
        means = {name: case_means(q, name, chosen) for name in names}
        for name in names:
            v = list(means[name].values())
            lines.append(f"  {name:8s} mean per case {statistics.mean(v):+.3f} over {len(v)} cases" if v else f"  {name:8s} n/a")
        for x, y in pairs:
            lines.append(f"  {x} - {y}: {show(paired(means[x], means[y]))} (per case, paired)")
        lines.append("")
    lines.append("PROCESS AND COST (per case means)")
    for name, r in arm_rows(result, names).items():
        lines.append(f"  {name:8s} compactions {r['compactions']:.2f}"
                     + (f" ({r['compaction_ratio']:.2f}x {ref})" if r["compaction_ratio"] is not None else "")
                     + (f" ({r['tape_compaction_ratio']:.2f}x tape)" if r.get("tape_compaction_ratio") is not None and name != "tape" else "")
                     + (f"; input tokens {r['tokens'] / 1e6:.2f}M" if r["tokens"] else "")
                     + (f" ({r['tape_token_ratio']:.2f}x tape)" if r.get("tape_token_ratio") is not None and name != "tape" else "")
                     + (f"; wall {r['wall_min']:.1f} min" if r["wall_min"] else "")
                     + (f"; context added a frame {r['context_a_frame']:.0f}" if r["context_a_frame"] else "")
                     + (f" ({r['context_ratio']:.2f}x)" if r["context_ratio"] is not None else "")
                     + (f"; input tokens billed a frame served {r['billed_a_frame']:.0f}" if r["billed_a_frame"] else "")
                     + (f"; writes {r['writes']} (refused {r['refused']}, {r['refused_rate']:.1f}%)" if r["writes"] else "")
                     + f"; second looks before own-lost answers {r['relooked']}/{r['own_lost']}"
                     + (f" ({100 * r['relooked'] / r['own_lost']:.0f}%)" if r["own_lost"] else ""))
    lines += ["", "VERDICTS (LEDGER-AND-MENTAL-MAP.md section 7)"]
    result["verdicts"] = verdicts(result, names, v0, rule)
    lines += [f"  [{v['verdict']}] {v['rule']}" + (f" - {v['arm']}" if v["arm"] != "-" else "") + f": {v['detail']}" for v in result["verdicts"]]
    return lines


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--data", type=Path, required=True)
    parser.add_argument("--cases", type=Path, required=True)
    parser.add_argument("--reference", default="none")
    parser.add_argument("--v0", default="v0", help="the arm whose refused-write rate the others are held to (default v0)")
    parser.add_argument("--pairs", default="loci:tape,loci:none,tape:none,loci:v0,tape:v0,context:none")
    parser.add_argument("--rule", choices=RULES, default="stage1", help="the verdict on loci against tape: stage 1's kill rule (default) or stage 1b's non-inferiority")
    parser.add_argument("--json", type=Path)
    parser.add_argument("arms", nargs="+", help="NAME=RUN[,RUN...]")
    args = parser.parse_args(argv)
    arms = {spec.split("=", 1)[0]: [Path(p) for p in spec.split("=", 1)[1].split(",")] for spec in args.arms}
    cases = [line.strip() for line in args.cases.read_text(encoding="utf-8").splitlines() if line.strip() and not line.startswith("#")]
    result = analyse(args.data, cases, arms, args.reference)
    names = list(arms)
    pairs = [tuple(p.split(":")) for p in args.pairs.split(",") if all(x in arms for x in p.split(":"))]
    print("\n".join(report(result, names, pairs, args.v0, args.rule)))
    if args.json:
        args.json.write_text(json.dumps(result, indent=1), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
