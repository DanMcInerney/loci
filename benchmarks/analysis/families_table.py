"""The stage 2 family admission, as a table (AFTER-THE-KILL-RULE §10.3, §6): free, no model.

    uv run --group e2e --group dev python benchmarks/analysis/families_table.py [--seeds 1 2] [--worlds house ...] [--jobs 4] [--dense K] [--json OUT]

In each synthetic world (e2e/worlds.py) and seed, scripted agents get one shared perception (the e2e world agent's noisy measurements, look by
look) and answer the same questions of five families within the same budget (at most 4 tool calls a question, at most 2 looks viewed a call):
the `loci` agent writes the perceptions into a real `loci serve` and reads `recall`; the `tape` agents write notes into a real `tape` server and
read them back (its `notes` return the newest 6,000 characters) and view looks by label. There is no single `tape`: how much a tape agent
writes against that window decides what it can read back, so the verdict is given against each one, side by side, and none is the comparator:
`tape` writes a digest every pass (about 24k characters a world, four windows), `tape-daily` a digest a day (about 6k, one window),
`tape-daily-3k` is that agent reading half the window (a mission whose record is twice as large), `tape-file` reads its whole notes file, which
`tape` does not offer (it shows how much of an answer is the window). The families, tolerances and policies are in e2e/families*.py.

How to read it:
- The unit is a question; the denominator is the questions the perceptions allow the right answer to at all ("answerable"; the rest are counted
  apart and in no accuracy). Accuracy is the share of answerable questions answered within the stated tolerance and the budget; a question
  not answered in budget is wrong. A cell is `correct/answerable [mean calls, mean characters the tool results returned]`.
- A family is ADMITTED against an agent when the loci agent reaches at least 0.8 and that agent is at least 0.2 lower, EQUAL when the two are
  within 0.1 (pooled over worlds and seeds; the per-world cells use the same rule, as A and E). The interval on a pooled difference is a
  bootstrap that resamples the world-seeds (misses cluster by world and seed: the window is a property of a world's record), so with 8
  of them it is wide; the rule itself is on the point estimates.
- The loci agent writes every perception of every look. 1b's live agent annotates rarely (w about 0.02 to 0.1), so loci's accuracy here is an
  upper bound for 1b live. The tape agents are idealised scribes (their arithmetic and parsing never slip, and their notes hold what a
  mission like this asks), an upper bound for notes.
- `stood_in` (places the robot stood in) and `identity` (how many distinct things, the `same` pairs being part of the perception) are ties by
  construction: any notes file holds them. They are not tests of areas in view or of identity the agent must work out.
- Cost: `tape-file` ties by returning the whole notes in one call (the characters in its cells); that is what a compaction is made of."""
from __future__ import annotations

import argparse
import json
import math
import random
import shutil
import sys
import tempfile
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "e2e"))

from families import BY_CONSTRUCTION, FAMILIES
from families_agents import MAX_CALLS, MAX_LOOKS
from families_dense import dense
from families_run import AGENTS, play
from worlds import WORLDS, build

from loci_bench.tape import NOTES_READ

ADMIT_LOCI, ADMIT_GAP, EQUAL_GAP = Fraction(4, 5), Fraction(1, 5), Fraction(1, 10)      # exact: 1.0 - 0.8 is not 0.2 in floating point
BOOTSTRAP = 2_000
TAPES = tuple(a for a in AGENTS if a != "loci")
NAMES = {"tape": "the per-pass-digest tape", "tape-daily": "the daily-digest tape", "tape-daily-3k": "the daily-digest tape through half the window",
         "tape-file": "whole notes"}


def job(world: str, seed: int, agents: tuple[str, ...], keep: bool, factor: int = 1) -> dict:
    """Play one world and seed (with `factor` times its objects) with every agent: its rows (one per agent and question) and what each
    agent wrote."""
    folder = Path(tempfile.mkdtemp(prefix=f"families-{world}-{seed}-"))
    try:
        played = play(dense(build(world, seed), factor), folder, agents)
    finally:
        if not keep:
            shutil.rmtree(folder, ignore_errors=True)
    rows = [{"agent": name, "world": world, "seed": seed, "family": o.question.family, "qid": o.question.qid, "answerable": o.question.answerable,
             "status": o.status, "correct": o.correct, "calls": o.calls, "chars": o.chars, "text_chars": o.text_chars,
             "gold_kinds": sorted({kind for _, kind in o.question.gold}) if o.question.family == "changes" else []}
            for name, outcomes in played.outcomes.items() for o in outcomes]
    return {"world": world, "seed": seed, "rows": rows, "wrote": played.wrote}


# --- reading the rows ---------------------------------------------------------------------------------------------------------
def cell(rows: list[dict]) -> dict:
    """Correct, answerable and asked among `rows` (one agent), and the means over the answerable ones: calls and characters returned."""
    answerable = [r for r in rows if r["answerable"]]

    def mean(key: str) -> float:
        return sum(r[key] for r in answerable) / len(answerable) if answerable else math.nan

    return {"correct": sum(r["correct"] for r in answerable), "answerable": len(answerable), "asked": len(rows), "calls": mean("calls"),
            "chars": mean("chars"), "text_chars": mean("text_chars"),
            "no_answer": sum(r["status"] == "no_answer" for r in answerable), "over_budget": sum(r["status"] == "over_budget" for r in answerable)}


def accuracy(c: dict) -> float:
    return c["correct"] / c["answerable"] if c["answerable"] else math.nan


def verdict(loci: dict, other: dict) -> str:
    """The admission rule on two agents' cells: ADMITTED, EQUAL or neither (and which part failed)."""
    if not loci["answerable"] or not other["answerable"]:
        return "n/a"
    a, b = Fraction(loci["correct"], loci["answerable"]), Fraction(other["correct"], other["answerable"])
    if a >= ADMIT_LOCI and a - b >= ADMIT_GAP:
        return "ADMITTED"
    if abs(a - b) <= EQUAL_GAP:
        return "EQUAL"
    return "neither" + (" (loci under 0.8)" if a < ADMIT_LOCI else " (gap under 0.2)")


def cluster_gap(rows: dict[str, list[dict]], other: str) -> tuple[float, float, float]:
    """loci minus `other` over the answerable questions, pooled, and a 95% interval that resamples the world-seeds (clusters)."""
    theirs = {(r["world"], r["seed"], r["qid"]): r for r in rows[other] if r["answerable"]}
    clusters: dict[tuple, list[int]] = {}
    for r in rows["loci"]:
        if r["answerable"] and (r["world"], r["seed"], r["qid"]) in theirs:
            c = clusters.setdefault((r["world"], r["seed"]), [0, 0])
            c[0] += 1
            c[1] += int(r["correct"]) - int(theirs[(r["world"], r["seed"], r["qid"])]["correct"])
    if not clusters:
        return math.nan, math.nan, math.nan
    cells = list(clusters.values())
    rng = random.Random(0)
    diffs = sorted(sum(c[1] for c in drawn) / sum(c[0] for c in drawn) for drawn in ([rng.choice(cells) for _ in cells] for _ in range(BOOTSTRAP)))
    return sum(c[1] for c in cells) / sum(c[0] for c in cells), diffs[int(0.025 * len(diffs))], diffs[int(0.975 * len(diffs)) - 1]


def short(x: float) -> str:
    return "-" if math.isnan(x) else f"{x / 1000:.1f}k" if x >= 1000 else f"{x:.0f}"


def fmt(c: dict) -> str:
    return f"{c['correct']}/{c['answerable']} [{c['calls']:.1f}, {short(c['chars'])}]" if c["answerable"] else "-"


def letter(text: str) -> str:
    return {"ADMITTED": "A", "EQUAL": "E", "n/a": "-"}.get(text, "n")


def word(text: str) -> str:
    return "admitted" if text == "ADMITTED" else "equal" if text == "EQUAL" else "neither"


def sentence(family: str, verdicts: dict[str, str], windows: dict[str, float] | None = None) -> str:
    """One line of what a family shows: the tape agents it is admitted, equal or neither against (with each one's record in windows, when
    given), the half-window agent apart."""
    windows = windows or {}
    groups: dict[str, list[str]] = defaultdict(list)
    for variant, text in verdicts.items():
        if variant != "tape-daily-3k":
            groups[word(text)].append(NAMES[variant] + (f" (record {windows[variant]:.1f} windows)" if variant in windows and variant != "tape-file" else ""))
    line = f"{family}: " + "; ".join(f"{kind} against {', '.join(names)}" for kind, names in groups.items())
    if "tape-daily-3k" in verdicts:
        line += f" [{NAMES['tape-daily-3k']}: {word(verdicts['tape-daily-3k'])}]"
    return line + (" (a tie by construction)" if family in BY_CONSTRUCTION else "")


def report(results: list[dict], agents: tuple[str, ...]) -> tuple[str, dict]:
    rows = [r for result in results for r in result["rows"]]
    tapes = tuple(a for a in agents if a != "loci")
    worlds = sorted({r["world"] for r in rows}, key=WORLDS.index)
    seeds = sorted({r["seed"] for r in rows})
    lines = [(f"Budget: at most {MAX_CALLS} tool calls a question, at most {MAX_LOOKS} looks viewed a call. Cells: correct/answerable [mean calls, mean "
              "characters returned by the tool results]. No tape agent is the comparator: the verdict is against each (A admitted, E equal, n neither)."),
             ("The loci agent writes every perception every look: its accuracy is an upper bound for 1b live (w about 0.02 to 0.1). The tape agents are "
              "idealised scribes. `stood_in` and `identity` are ties by construction."), ""]
    head = f"{'family':<11} {'world':<10} {'seed':>4} {'answerable':>10}  " + "  ".join(f"{a:<20}" for a in agents) + "  vs " + "/".join(t.removeprefix("tape-") for t in tapes)
    lines += [head, "-" * len(head)]
    for family in FAMILIES:
        for world in worlds:
            for seed in seeds:
                sel = [r for r in rows if r["family"] == family and r["world"] == world and r["seed"] == seed]
                cells = {a: cell([r for r in sel if r["agent"] == a]) for a in agents}
                first = cells[agents[0]]
                lines.append(f"{family:<11} {world:<10} {seed:>4} {first['answerable']:>4}/{first['asked']:<5}  " + "  ".join(f"{fmt(cells[a]):<20}" for a in agents)
                             + "  " + " ".join(letter(verdict(cells["loci"], cells[t])) for t in tapes))
    pooled: dict[str, dict] = {}
    lines += ["", "Pooled over worlds and seeds: accuracy and cost.", ""]
    head = f"{'family':<11} {'answerable':>10}  " + "  ".join(f"{a:<20}" for a in agents)
    lines += [head, "-" * len(head)]
    for family in FAMILIES:
        by_agent = {a: [r for r in rows if r["family"] == family and r["agent"] == a] for a in agents}
        cells = {a: cell(by_agent[a]) for a in agents}
        first = cells[agents[0]]
        versus = {}
        for t in tapes:
            gap, low, high = cluster_gap(by_agent, t)
            versus[t] = {"gap": gap, "interval": [low, high], "verdict": verdict(cells["loci"], cells[t])}
        pooled[family] = {"cells": cells, "versus": versus}
        lines.append(f"{family:<11} {first['answerable']:>4}/{first['asked']:<5}  " + "  ".join(f"{fmt(cells[a]):<20}" for a in agents))
    lines += ["", "Pooled, side by side: loci minus each tape agent [95% interval over world-seeds] and the rule's verdict.", ""]
    head = f"{'family':<11} " + "  ".join(f"{t:<36}" for t in tapes)
    lines += [head, "-" * len(head)]
    for family in FAMILIES:
        cells = []
        for t in tapes:
            v = pooled[family]["versus"][t]
            shown = v["verdict"] if v["verdict"] in ("ADMITTED", "EQUAL") else "neither"
            cells.append(f"{v['gap']:+.2f} [{v['interval'][0]:+.2f}, {v['interval'][1]:+.2f}] {shown}".ljust(36))
        lines.append(f"{family:<11} " + "  ".join(cells) + ("   (a tie by construction)" if family in BY_CONSTRUCTION else ""))
    lines += ["", "Why an agent missed (answerable questions, pooled):", ""]
    for family in FAMILIES:
        parts = []
        for a in agents:
            c = pooled[family]["cells"][a]
            wrong = c["answerable"] - c["correct"] - c["no_answer"] - c["over_budget"]
            parts.append(f"{a} {accuracy(c):.2f} (no answer {c['no_answer']}, over budget {c['over_budget']}, wrong {wrong})")
        lines.append(f"  {family:<11} " + "; ".join(parts))
    lines += ["", "`changes` by what the truth holds (answerable questions: correct/asked): an absence (a thing gone), nothing changed, or neither:", ""]
    split = {}
    for a in agents:
        mine = [r for r in rows if r["family"] == "changes" and r["agent"] == a and r["answerable"]]
        groups = {"has a gone": [r for r in mine if "gone" in r["gold_kinds"]], "nothing changed": [r for r in mine if not r["gold_kinds"]],
                  "other changes": [r for r in mine if r["gold_kinds"] and "gone" not in r["gold_kinds"]]}
        split[a] = {name: [sum(r["correct"] for r in group), len(group)] for name, group in groups.items()}
        lines.append(f"  {a:<14} " + "; ".join(f"{name} {k}/{n}" for name, (k, n) in split[a].items()))
    n_runs = len(results)
    wrote: dict[str, dict] = defaultdict(lambda: {"writes": 0, "chars": 0, "reply_chars": 0, "looks": 0})
    for result in results:
        for a, w in result["wrote"].items():
            for key in ("writes", "chars", "reply_chars", "looks"):
                wrote[a][key] += w[key]
    record = {a: w["chars"] / n_runs for a, w in wrote.items()}
    windows = {a: record[a] / NOTES_READ for a in tapes}
    lines += ["", f"What each agent wrote while it perceived, a world-seed on average ({n_runs} of them; `notes` reads back {NOTES_READ:,} characters):", ""]
    for a in agents:
        w = wrote[a]
        lines.append(f"  {a:<14} {w['writes'] / n_runs:.0f} writes, {record[a]:,.0f} characters" + (f" = {windows[a]:.1f} windows" if a != "loci" else
                     f" (remember arguments; the replies were {w['reply_chars'] / n_runs:,.0f} more)"))
    answered = {a: [r for r in rows if r["agent"] == a and r["answerable"]] for a in agents}
    read = {a: sum(r["chars"] for r in answered[a]) / len(answered[a]) for a in agents}
    text_read = {a: sum(r["text_chars"] for r in answered[a]) / len(answered[a]) for a in agents}
    taken_in = {a: record[a] + wrote[a]["reply_chars"] / n_runs for a in agents}
    lines += ["", "Reading, a question on average over every family (characters the tool results returned; the text blocks alone beside it):", ""]
    lines += [f"  {a:<14} {read[a]:>8,.0f} ({text_read[a]:,.0f} text)" for a in agents]
    lines += ["", ("A rough line (characters are not tokens, and 1b's agent writes a fraction of what this one does): what loci's extra writing and "
                   "reply reading costs a world-seed against each tape agent, and the questions after which its shorter reads repay it:"), ""]
    repaid = {}
    for t in tapes:
        extra, saved = taken_in["loci"] - taken_in[t], read[t] - read["loci"]
        repaid[t] = extra / saved if saved > 0 and extra > 0 else (0.0 if extra <= 0 else math.inf)
        lines.append(f"  vs {t:<14} loci takes in {extra:+,.0f} characters more writing, {saved:+,.0f} fewer reading a question: "
                     + (f"repaid after about {repaid[t]:.0f} questions" if 0 < repaid[t] < math.inf else "never repaid" if repaid[t] == math.inf else "no extra cost"))
    lines += ["", "Summary:"]
    for family in FAMILIES:
        lines.append("  " + sentence(family, {t: pooled[family]["versus"][t]["verdict"] for t in tapes}, windows))
    lines.append("  Record against the window: " + "; ".join(
        f"{NAMES[t]} {windows[t]:.1f} windows ({'reads back whole' if windows[t] <= 1.25 else 'does not'})" for t in tapes if t not in ("tape-file", "tape-daily-3k")) + ".")
    return "\n".join(lines), {"pooled": pooled, "wrote": dict(wrote), "changes_split": split, "record_chars": record, "read_chars": read,
                              "text_read_chars": text_read, "repaid_after_questions": repaid}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--seeds", type=int, nargs="+", default=[1, 2])
    parser.add_argument("--worlds", nargs="+", default=list(WORLDS), choices=WORLDS)
    parser.add_argument("--agents", nargs="+", default=list(AGENTS), choices=AGENTS)
    parser.add_argument("--jobs", type=int, default=4, help="worlds played at once (each is its own process and servers)")
    parser.add_argument("--json", type=Path, help="write the rows and the pooled numbers here")
    parser.add_argument("--keep", action="store_true", help="keep the places (to open them with `loci explore`)")
    parser.add_argument("--dense", type=int, default=1, metavar="K", help="the sensitivity run: every world with K times as many objects (default 1: the worlds as they are)")
    args = parser.parse_args(argv)
    agents = tuple(a for a in AGENTS if a == "loci" or a in args.agents)
    todo = [(w, s) for w in args.worlds for s in args.seeds]
    with ProcessPoolExecutor(max_workers=args.jobs) as pool:
        results = [f.result() for f in [pool.submit(job, w, s, agents, args.keep, args.dense) for w, s in todo]]
    text, summary = report(results, agents)
    print((f"Every world with {args.dense} times its objects.\n\n" if args.dense > 1 else "") + text)
    if args.json:
        args.json.write_text(json.dumps({"results": results, **summary}, indent=1, default=str), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
