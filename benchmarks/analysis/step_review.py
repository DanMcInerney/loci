"""Review finished runs step by step. For each run of an arm: the sensor steps (successful `step` calls), whether a successful
remember follows each step before the next one (stored), remembers per step, the longest gap of steps without a remember, recall
calls before the first compaction and after, a re-ground (a recall within 3 calls after a compaction), reads before the first
answer, and the context size reached (input + cache tokens of each assistant turn) and at each compaction.

    python log_review.py LABEL=RUNS_ROOT [...]      (an arm folder is RUNS_ROOT/**/<arm>/transcript.jsonl)"""
import json
import statistics as st
import sys
from collections import defaultdict
from pathlib import Path


def events_of(path: Path) -> list[dict]:
    out = []
    for line in path.read_text(encoding="utf-8").splitlines():
        try:
            out.append(json.loads(line))
        except ValueError:
            pass
    return out


def review(transcript: Path) -> dict:
    seq, pending, ctx, compact_at = [], {}, [], []
    for e in events_of(transcript):
        if e.get("type") == "system" and e.get("subtype") == "compact_boundary":
            seq.append(["LOSS", None])
            meta = e.get("compact_metadata") or {}
            compact_at.append(meta.get("pre_tokens"))
            continue
        msg = e.get("message") or {}
        if e.get("type") == "assistant":
            u = msg.get("usage") or {}
            size = sum(u.get(k) or 0 for k in ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens"))
            if size:
                ctx.append(size)
        content = msg.get("content")
        if not isinstance(content, list):
            continue
        for b in content:
            if b.get("type") == "tool_use":
                pending[b["id"]] = len(seq)
                seq.append([b["name"].split("__")[-1], None])
            elif b.get("type") == "tool_result" and b.get("tool_use_id") in pending:
                seq[pending.pop(b["tool_use_id"])][1] = not b.get("is_error")
    steps = [i for i, (name, ok) in enumerate(seq) if name == "step" and ok]
    stored, per_step, gap, longest = 0, [], 0, 0
    for a, b in zip(steps, steps[1:] + [len(seq)]):
        n = sum(1 for name, ok in seq[a + 1:b] if name == "remember" and ok)
        per_step.append(n)
        stored += n > 0
        gap = 0 if n else gap + 1
        longest = max(longest, gap)
    first_loss = next((i for i, (name, _) in enumerate(seq) if name == "LOSS"), len(seq))
    steps_pre = sum(1 for i in steps if i < first_loss)
    reads_pre = sum(1 for i, (name, _) in enumerate(seq) if name == "recall" and i < first_loss)
    reads_post = sum(1 for i, (name, _) in enumerate(seq) if name == "recall" and i > first_loss)
    steps_post = sum(1 for i in steps if i > first_loss)
    losses = [i for i, (name, _) in enumerate(seq) if name == "LOSS"]
    reground = sum(any(name == "recall" for name, _ in seq[i + 1:i + 4]) for i in losses)
    first_report = next((i for i, (name, _) in enumerate(seq) if name == "report"), len(seq))
    last_step = max((i for i in steps if i < first_report), default=-1)
    reads_before_answer = sum(1 for name, _ in seq[last_step + 1:first_report] if name == "recall")
    return {"steps": len(steps), "stored": stored, "remembers": sum(per_step), "longest_gap": longest,
            "steps_pre": steps_pre, "reads_pre": reads_pre, "steps_post": steps_post, "reads_post": reads_post,
            "losses": len(losses), "reground": reground, "reads_before_answer": reads_before_answer,
            "ctx_max": max(ctx, default=0), "compact_at": [c for c in compact_at if c]}


def pct(a: float, b: float) -> str:
    return f"{a / b:.0%}" if b else "n/a"


for spec in sys.argv[1:]:
    label, root = spec.split("=", 1)
    by_arm = defaultdict(list)
    for transcript in sorted(Path(root).rglob("transcript.jsonl")):
        by_arm[transcript.parent.name].append(review(transcript))
    print(f"== {label}")
    for arm, runs in sorted(by_arm.items()):
        def total(key: str, runs: list = runs) -> int:
            return sum(r[key] for r in runs)

        ctx = sorted(r["ctx_max"] for r in runs)
        at = sorted(c for r in runs for c in r["compact_at"])
        line = (f"  {arm:8s} runs {len(runs):3d} | steps/run {total('steps') / len(runs):.1f}")
        if arm == "loci" or total("remembers"):
            line += (f" | stored after {pct(total('stored'), total('steps'))} of steps, {total('remembers') / max(total('steps'), 1):.2f} remembers/step, "
                     f"longest gap median {st.median(r['longest_gap'] for r in runs):.0f} steps (max {max(r['longest_gap'] for r in runs)})"
                     f" | reads/step before 1st loss {total('reads_pre') / max(total('steps_pre'), 1):.2f}, after {total('reads_post') / max(total('steps_post'), 1):.2f}"
                     f" | re-ground {pct(total('reground'), total('losses'))} of {total('losses')} losses | runs reading before answering {pct(sum(r['reads_before_answer'] > 0 for r in runs), len(runs))}")
        line += f" | context max median {st.median(ctx) / 1000:.1f}k (max {ctx[-1] / 1000:.1f}k)"
        if at:
            line += f" | compacted at median {st.median(at) / 1000:.1f}k"
        print(line)
