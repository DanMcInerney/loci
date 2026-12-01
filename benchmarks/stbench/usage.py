"""How the agent used loci in finished SpatiotemporalBench runs (read after the run, never while it is live).

    uv run python benchmarks/stbench/usage.py RUN [REFERENCE_RUN] [--detail]

RUN is a `stbench eval ... --memory` folder (results.json, cases/<id>/{codex,claude}.calls.jsonl, rows.jsonl, {codex,claude}.summary.json);
REFERENCE_RUN the same model's rows without loci, for the token and score ratios. Per case and in total:
- records: `remember` calls a frame, by third of the case (does writing fade?), things seen a record, kinds of the new
  ones, handles reused against new, things given a place and a doubt, records with `not_seen`;
- reads: the `recall` calls by form, and per question the loci calls made before its answer, by family;
- refusals: loci's own (`{"error", "where"}` in the reply's text), by code and tool;
- tokens and wall time against the reference, and the score per family against it.
"""
from __future__ import annotations

import argparse
import collections
import json
import statistics
import sys
from pathlib import Path

from loci_bench.stbench_journal import call_name, calls_path, summary_path

MEMORY_FAMILIES = ("ego_mem", "object_where", "task_things", "closest_person")


def refused(call: dict) -> dict | None:
    try:
        reply = json.loads(call.get("result") or "null")
    except ValueError:
        return None
    if isinstance(reply, dict) and {"error", "where"} <= set(reply):
        return reply
    return {"error": "transport", "message": str(call.get("result"))[:200]} if call.get("error") else None


def read_case(case: Path) -> dict:
    events = [json.loads(line) for line in calls_path(case).read_text(encoding="utf-8").splitlines()]
    rows = {}
    if (case / "rows.jsonl").exists():
        for line in (case / "rows.jsonl").read_text(encoding="utf-8").splitlines():
            r = json.loads(line)
            rows[r["qid"]] = r
    summary = json.loads(summary_path(case).read_text(encoding="utf-8"))
    frames, last_k = [], None
    claims, reads, refusals = [], [], []
    asks = []          # per ask: [{label, calls: [...]}] in submit order
    pending = None     # the open ask: {"labels": set, "since": [calls], "done": []}
    for e in events:
        ev = e.get("event")
        if ev == "served":
            if e.get("kind") == "frame":
                frames.append(e["k"])
                last_k = e["k"]
            if e.get("ask"):  # a frame with its questions, or an ask item: labels -> qids
                pending = {"labels": dict(e["ask"]["labels"]), "since": [], "done": [], "k": e["ask"].get("now_k")}
                asks.append(pending)
        elif ev == "memory_call":
            call = {"what": call_name(e), "args": e.get("arguments") or {}, "result": e.get("result") or "", "k_now": last_k, "time": e.get("time"),
                    "refused": refused(e), "in_ask": pending is not None and bool(set(pending["labels"]) - {d["label"] for d in pending["done"]})}
            if call["refused"]:
                refusals.append(call)
            if e["tool"] == "remember":
                claims.append(call)
            else:
                reads.append(call)
            if call["in_ask"]:
                pending["since"].append(call)
        elif ev == "call" and e.get("tool") == "submit_answer" and pending is not None and not e.get("error"):
            label = (e.get("arguments") or {}).get("label")
            if label in pending["labels"] and label not in {d["label"] for d in pending["done"]}:
                pending["done"].append({"label": label, "calls": pending["since"], "answer": (e.get("arguments") or {}).get("answer")})
                pending["since"] = []
    per_question = []
    for ask in asks:
        for d in ask["done"]:
            qid = ask["labels"].get(d["label"])
            row = rows.get(qid, {})
            per_question.append({"family": row.get("family"), "scope": row.get("scope"), "score": row.get("score"),
                                 "calls": [c["what"] for c in d["calls"]], "raw": d["calls"], "answer": d["answer"], "qid": qid,
                                 "k": ask["k"]})
    return {"case": case.name, "frames": frames, "claims": claims, "reads": reads, "refusals": refusals,
            "questions": per_question, "summary": summary, "rows": rows}


def claim_stats(c: dict) -> dict:
    n = len(c["frames"]) or 1
    thirds = [0, 0, 0]
    order = {k: i for i, k in enumerate(c["frames"])}
    things, kinds, placed, doubted, reused, absent = 0, collections.Counter(), 0, 0, 0, 0
    for call in c["claims"]:
        if call["k_now"] in order:
            thirds[min(2, 3 * order[call["k_now"]] // n)] += 1
        for t in call["args"].get("seen") or []:
            things += 1
            new = str(t.get("id", "new")) == "new"
            reused += not new
            kinds[str(t.get("kind"))] += new
            at = t.get("at") or {}
            placed += bool(at)
            doubted += at.get("sigma_m") is not None
        absent += bool(call["args"].get("not_seen"))
    third = max(1, n // 3)
    return {"claims": len(c["claims"]), "per_frame": round(len(c["claims"]) / n, 3),
            "by_third": [round(x / third, 2) for x in thirds], "things": things,
            "things_per_claim": round(things / max(1, len(c["claims"])), 2), "placed": placed, "doubted": doubted,
            "reused": reused, "absent": absent, "kinds": kinds}


def main(argv: list[str]) -> int:
    p = argparse.ArgumentParser()
    p.add_argument("run", type=Path)
    p.add_argument("reference", type=Path, nargs="?")
    p.add_argument("--detail", action="store_true")
    a = p.parse_args(argv)
    cases = [read_case(c) for c in sorted((a.run / "cases").iterdir()) if (c / "rows.jsonl").exists()]   # finished cases only
    tot = collections.Counter()
    fam = collections.defaultdict(lambda: collections.Counter())
    fam_scores = collections.defaultdict(list)
    ref_scores = collections.defaultdict(list)
    codes = collections.Counter()
    reads_by = collections.Counter()
    kinds = collections.Counter()
    for c in cases:
        s = claim_stats(c)
        kinds.update(s["kinds"])
        tin = c["summary"].get("tokens", {}).get("in", 0)
        ref = None
        if a.reference and summary_path(a.reference / "cases" / c["case"]).exists():
            ref = json.loads(summary_path(a.reference / "cases" / c["case"]).read_text(encoding="utf-8"))
            for line in (a.reference / "cases" / c["case"] / "rows.jsonl").read_text(encoding="utf-8").splitlines():
                r = json.loads(line)
                ref_scores[r["family"]].append(r["score"])
        ratio = f"{tin / ref['tokens']['in']:.2f}x" if ref and ref.get("tokens", {}).get("in") else "-"
        wall = f"{c['summary'].get('run_s')}s" + (f" vs {ref.get('run_s')}s" if ref else "")
        print(f"\n== {c['case']} {c['summary'].get('status')}: {len(c['frames'])} frames, {len(c['questions'])} questions, "
              f"tokens in {tin / 1e6:.1f}M ({ratio} the reference), wall {wall}, resumes {c['summary'].get('resumes')}")
        print(f"   records: {s['claims']} ({s['per_frame']} a frame; by third {s['by_third']}), {s['things']} things seen "
              f"({s['things_per_claim']} a record), placed {s['placed']}, with a doubt {s['doubted']}, handles reused "
              f"{s['reused']}, with not_seen {s['absent']}")
        rc = collections.Counter(r["what"] for r in c["reads"])
        reads_by.update(rc)
        print(f"   reads: {dict(rc)}")
        if c["refusals"]:
            cc = collections.Counter(f"{r['what']}:{r['refused'].get('error')}" for r in c["refusals"])
            codes.update(cc)
            print(f"   REFUSED: {dict(cc)}")
            for r in c["refusals"][:3]:
                print(f"     {r['what']} {json.dumps(r['args'])[:200]} -> {r['refused'].get('message', '')[:200]}")
        for q in c["questions"]:
            f = q["family"] or "?"
            fam[f]["n"] += 1
            fam[f]["with_loci"] += bool(q["calls"])
            fam_scores[f].append(q["score"] if q["score"] is not None else 0.0)
            if a.detail:
                print(f"   k{q['k']} {f:15s} {q['scope']!s:7s} score {q['score']!s:>6.6} loci {q['calls']} answer {json.dumps(q['answer'])[:90]}")
        tot["frames"] += len(c["frames"]); tot["claims"] += s["claims"]; tot["things"] += s["things"]
        tot["tokens"] += tin; tot["ref_tokens"] += (ref or {}).get("tokens", {}).get("in", 0)
    print("\n== all cases")
    print(f"   {len(cases)} cases, {tot['frames']} frames, {tot['claims']} records ({tot['claims'] / max(1, tot['frames']):.2f} a frame), "
          f"{tot['things']} things; tokens in {tot['tokens'] / 1e6:.1f}M" +
          (f" = {tot['tokens'] / tot['ref_tokens']:.2f}x the reference's {tot['ref_tokens'] / 1e6:.1f}M" if tot["ref_tokens"] else ""))
    print(f"   reads: {dict(reads_by)}")
    print(f"   refusals: {dict(codes) or 'none'}")
    print(f"   kinds written (top 25): {kinds.most_common(25)}")
    print("   per family: questions, answered after a loci call, mean score (reference mean):")
    for f in sorted(fam):
        m = statistics.mean(fam_scores[f]) if fam_scores[f] else float("nan")
        r = f" ({statistics.mean(ref_scores[f]):+.3f})" if ref_scores.get(f) else ""
        print(f"     {f:16s} {fam[f]['n']:3d}  {fam[f]['with_loci']:3d}  {m:+.3f}{r}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
