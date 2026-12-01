"""report.md for the T3 field benchmark: the text of a `field_report.report` value (the numbers are field_report's, the words here)."""
from __future__ import annotations

from .field_stats import PRIMARY, SATURATED


def cell(value, digits: int = 3) -> str:
    return "n/a" if value is None else f"{value:.{digits}f}"


def _verdict(p: dict) -> str:
    """The stop rule's verdict on one measure, worded by what the profile has: quick's two looks, or a single look."""
    if p["look"]:
        return (f"Quick's stop rule, look {p['look']} of {len(p['looks'])} ({p['planned']} pairs): **{p['decision']}**; two looks at 5% "
                f"give an overall type I error of about {p['type_i_error']:.0%}.")
    if p["looks"]:
        return f"Beyond quick's looks ({p['planned']} pairs): {p['decision']}."
    return f"Difference over {p['planned']} pairs (one look, the 95% interval alone decides): **{p['decision']}**."


def _process_line(name: str, what: str, p: dict) -> str:
    return (f"{name} ({what}, {p['n']} tasks): mean {cell(p['mean'])}, 95% t-interval [{cell(p['lo'])}, {cell(p['hi'])}]. "
            + _verdict(p))


def _primary_lines(block: dict) -> list[str]:
    """The primary measure's headline: tasks, mean, 95% t-interval, the stop rule's verdict, the confident-error guardrail,
    templates, anchors, and beside it the re-ground share and the unsure-read share judged the same way."""
    p = block["primary"]
    g = p["guardrail"]
    lines = [(f"Primary `{PRIMARY}`, {p['n']} tasks (anchors left out): mean {cell(p['mean'])}, 95% t-interval "
              f"[{cell(p['lo'])}, {cell(p['hi'])}], one-sided 90% upper bound {cell(p['upper90'])}."), _verdict(p),
             (f"Confident-error guardrail: paired `confidently_wrong` {cell(g['confidently_wrong'])} (limit +{g['limit']}): "
              + ("FAILS, so a `better` is not a win." if g["fails"] else "holds.")),
             _process_line("Re-ground share after a loss", "every loss of a task, arm minus baseline", block["reground_share"]),
             _process_line("Unsure-read share", "after a target lost, a blocked move or a goal change, arm minus baseline",
                           block["unsure_read_share"])]
    if p["by_template"]:
        lines.append("By template: " + "; ".join(f"{t} {cell(m['diff'])} (n {m['n']})" for t, m in p["by_template"].items()))
    if p["anchors"]:
        lines.append("Anchors (both arms at the ceiling or the floor; labelled, not in the statistics): " + "; ".join(
            f"{a['template']} s{a['seed']} ({cell(a['arm'], 2)} vs {cell(a['baseline'], 2)})" for a in p["anchors"]))
    return lines + [""]


def _table(head: list[str], rows: list[list[str]]) -> list[str]:
    return ["| " + " | ".join(head) + " |", "|" + " --- |" * len(head), *("| " + " | ".join(r) + " |" for r in rows)]


def markdown(value: dict) -> str:
    """report.md: what decided, per-arm measures, coverage by family, paired differences with their 90% intervals,
    McNemar, and what is missing."""
    arms = value["arms"]
    columns = ["runs", "graded", "completion", "score_post_loss_memory", "memory_share", "score_post_loss", "score_fixed",
               "coverage", "confidently_wrong", "unknown_share", "reground_rate", "reads_after_loss", "reground_cost",
               "unsure_events", "unsure_read_share", "compactions", "calls", "tokens", "dollars", "seconds", "remember_calls",
               "things_per_remember", "new_share", "recall_calls", "map_calls", "refused"]
    lines = [f"# Field missions report (baseline `{value['baseline']}`)", ""]
    for arm, block in value["paired"].items():
        d = block["decided"]
        lines.append(f"- `{arm}`: decided on {d['n']} tasks, families {', '.join(d['families']) or 'none'} "
                     f"(deciding measure `{d['measure']}`): **{block[d['measure']]['decision']}**")
    lines += ["", "## Per arm", ""]
    lines += _table(["arm", *columns], [[arm, *(cell(row.get(c), 0 if c in ("runs", "graded", "tokens", "seconds", "reground_cost") else 3)
                                                for c in columns)] for arm, row in arms.items()])
    outcome = sorted({k for row in arms.values() for k in row if k.startswith("outcome.")})
    if outcome:
        lines += ["", "Outcome (reported, never gated):", ""]
        lines += _table(["arm", *outcome], [[arm, *(cell(row.get(k)) for k in outcome)] for arm, row in arms.items()])
    families = sorted({f for row in arms.values() for f in row["availability"]})
    if families:
        lines += ["", "Availability (share of graded runs that were asked the family):", ""]
        lines += _table(["arm", *families], [[arm, *(cell(row["availability"].get(f), 2) for f in families)] for arm, row in arms.items()])
        lines += ["", "Coverage by family (share of answers whose 95% interval held the truth):", ""]
        lines += _table(["arm", *families], [[arm, *(cell(row["coverage_by_family"].get(f), 2) for f in families)] for arm, row in arms.items()])
    if value["inert_families"]:
        lines += ["", f"Inert families, dropped from the primary (every arm at {SATURATED} or above, or predictable by a constant "
                      f"answer: {', '.join(value.get('predictable_families') or []) or 'none'}): "
                      + ", ".join(value["inert_families"])]
    where = f"`{value['baseline']}` of {value['against']}" if value["against"] else f"`{value['baseline']}`"
    lines += ["", (f"## Paired against {where} (arm minus baseline, mean over (template, seed) pairs, "
                   "90% bootstrap interval; the primary's 95% t-interval below)"), ""]
    for arm, block in value["paired"].items():
        slots = block["unpaired_slots"]
        lines += [(f"### {arm}: {block['pairs']} pairs; unpaired slots: {slots['only_arm']} only in the arm, "
                   f"{slots['only_baseline']} only in the baseline"), ""]
        lines += _table(["measure", "n", "diff", "90% interval"],
                        [[k, str(m["n"]), cell(m["diff"]), f"[{cell(m['lo'])}, {cell(m['hi'])}]"]
                         for k, m in sorted(block.items()) if isinstance(m, dict) and "diff" in m])
        lines += ["", *_primary_lines(block)]
        test = value["mcnemar_reground"].get(arm)
        if test:
            lines += [(f"Re-ground after the first loss: {test['arm_only']} pairs only the arm, "
                       f"{test['baseline_only']} only the baseline, of {test['pairs']}; exact McNemar p = {test['p']:.3f}"), ""]
    order = value["known_order"]
    if order:
        lines += [f"## Known order: `none` ranks below `{order['target']}`: "
                  + ("holds" if order["holds"] else "FAILS, so no claim stands"), ""]
        lines += [f"- {arm}: {cell(r['mean'])}, 95% interval [{cell(r['lo'])}, {cell(r['hi'])}]: "
                  + ("below" if r["below"] else "not below") for arm, r in order["arms"].items()] + [""]
    lines += ["## Missing (never counted as 0)", ""]
    lines += [f"- {m['template']} seed {m['seed']} {m['arm']}: {m['reason']}" for m in value["missing"]] or ["- none"]
    if value["warnings"]:
        lines += ["", "## Warnings: runs that did not go as planned", ""]
        lines += [f"- {w['template']} seed {w['seed']} {w['arm']}: " + "; ".join(f"{k} {v}" for k, v in w.items()
                                                                                if k not in ("template", "seed", "arm"))
                  for w in value["warnings"]]
    return "\n".join(lines) + "\n"
