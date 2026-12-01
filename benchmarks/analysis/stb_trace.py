"""SpatiotemporalBench loci run: for each memory question of the finished cases, the loci reads the agent made in that question's
ask window, its answer, and the uncompacted reference's answer and score. Totals: memory questions with a read, scores with and
without one, unknown shares; then examples where the reference was right and loci was not. Read-only.

    python stb_trace.py LOCI_RUN NONE_RUN REFERENCE_RUN [N_EXAMPLES]"""
import json
import statistics as st
import sys
from pathlib import Path

loci_run, none_run, ref_run = map(Path, sys.argv[1:4])
n_examples = int(sys.argv[4]) if len(sys.argv) > 4 else 10


def jsonl(path: Path) -> list[dict]:
    return [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines() if l.strip()] if path.is_file() else []


def by_qid(run: Path, case: str, name: str) -> dict:
    return {r["qid"]: r for r in jsonl(run / "cases" / case / name)}


def windows(case_dir: Path) -> dict[str, dict]:
    """qid -> {text, reads: [(tool, args, result)], answer}: a served item (a frame, which may carry questions) opens a window;
    its loci calls and submit_answer calls fall inside it; each submit's answer_outcome names its qid."""
    out, reads, text, pending = {}, [], "", {}
    for e in jsonl(case_dir / "claude.calls.jsonl"):
        ev = e.get("event")
        if ev == "served":
            reads, text = [], e.get("text", "")
        elif ev == "memory_call":
            reads.append((e.get("tool"), json.dumps(e.get("arguments"))[:140], str(e.get("result") or "")[:260]))
        elif ev == "call" and e.get("tool") == "submit_answer":
            args = e.get("arguments") or {}
            pending[args.get("label")] = {"text": text, "reads": list(reads), "answer": args.get("answer")}
        elif ev == "answer_outcome" and e.get("label") in pending:
            out[e["qid"]] = pending.pop(e["label"])
    return out


rows_total, with_read, scores_read, scores_noread, unk_loci, unk_none, examples = 0, 0, [], [], 0, 0, []
cases = [c.name for c in sorted((loci_run / "cases").iterdir())
         if json.loads((c / "claude.summary.json").read_text(encoding="utf-8")).get("status") == "complete"]
for case in cases:
    lr, nr, rr = by_qid(loci_run, case, "rows.jsonl"), by_qid(none_run, case, "rows.jsonl"), by_qid(ref_run, case, "rows.jsonl")
    ra = by_qid(ref_run, case, "answers.jsonl")
    win = windows(loci_run / "cases" / case)
    for qid, row in lr.items():
        if row.get("scope") != "memory" or qid not in nr:
            continue
        rows_total += 1
        w = win.get(qid, {"reads": [], "text": "", "answer": None})
        reads = [r for r in w["reads"] if r[0] == "recall"]
        with_read += bool(reads)
        (scores_read if reads else scores_noread).append(row["score"])
        unk_loci += row.get("outcome") == "unknown" or (w.get("answer") or {}).get("type") == "unknown"
        unk_none += nr[qid].get("outcome") == "unknown"
        if qid in rr and rr[qid]["score"] >= 0.5 and row["score"] < 0.5:
            examples.append((case, row["family"], row["score"], rr[qid]["score"], nr[qid]["score"], w, (ra.get(qid) or {}).get("answer")))
print(f"{rows_total} memory questions in {len(cases)} finished cases; mapped to an ask window: "
      f"{sum(1 for c in cases for _ in windows(loci_run / 'cases' / c))} answers")
print(f"  a recall in the question's ask window: {with_read} ({with_read / max(rows_total, 1):.0%}); mean score with one "
      f"{st.mean(scores_read) if scores_read else float('nan'):+.3f} (n {len(scores_read)}), without {st.mean(scores_noread) if scores_noread else float('nan'):+.3f} (n {len(scores_noread)})")
print(f"  answered unknown: loci {unk_loci}, none {unk_none}")
print(f"  reference right (>=0.5) and loci not: {len(examples)}")
for case, fam, ls, rs, ns, w, ref_answer in examples[:n_examples]:
    q = w["text"].split("Q1:", 1)[-1] if "Q1:" in w["text"] else w["text"]
    print(f"\n- {case} {fam}: loci {ls:+.2f}, none {ns:+.2f}, uncompacted {rs:+.2f}")
    print(f"    asked: {q[:230].strip()}")
    print(f"    loci answered {json.dumps(w.get('answer'))[:160]}; the uncompacted run {json.dumps(ref_answer)[:160]}")
    for tool, args, result in w["reads"][:4]:
        print(f"    read {tool} {args} -> {result[:200]!r}")
    if not w["reads"]:
        print("    no loci read in this ask window")
