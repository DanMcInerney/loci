"""SpatiotemporalBench Claude runs: the compactions buried in each case's journal (system/compact_boundary inside an event's
raw stream), in order with the frames served and the agent's calls. Per arm: compactions per case, tokens before and after, and in
the loci arm what the agent did next: a loci read (recall) within the next 3 calls, and records per frame before and after the
first compaction. Read-only.

    python stb_compactions.py RUN_DIR [RUN_DIR ...]"""
import json
import statistics as st
import sys
from collections import Counter
from pathlib import Path


def boundaries(obj, found):
    """Every compact_boundary object nested anywhere in `obj`, in order."""
    if isinstance(obj, dict):
        if obj.get("type") == "system" and obj.get("subtype") == "compact_boundary":
            found.append(obj.get("compact_metadata") or {})
        for value in obj.values():
            boundaries(value, found)
    elif isinstance(obj, list):
        for value in obj:
            boundaries(value, found)


def timeline(case: Path) -> list[tuple]:
    """The order of frames pulled, tool calls and compactions, rebuilt from each session's own stream (an exec record's `events`)."""
    seq, pending = [], {}
    for line in (case / "claude.calls.jsonl").read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        e = json.loads(line)
        if not isinstance(e.get("events"), list):
            continue
        for ev in e["events"]:
            if ev.get("type") == "system" and ev.get("subtype") == "compact_boundary":
                meta = ev.get("compact_metadata") or {}
                seq.append(("COMPACT", meta.get("pre_tokens"), meta.get("post_tokens")))
                continue
            content = (ev.get("message") or {}).get("content")
            if not isinstance(content, list):
                continue
            for b in content:
                if b.get("type") == "tool_use":
                    name = b.get("name", "")
                    tool = name.split("__")[-1]
                    pending[b.get("id")] = len(seq)
                    if tool == "next_frame":
                        seq.append(("FRAME",))
                    elif "__loci__" in name:
                        seq.append(["LOCI", tool, True])
                    else:
                        seq.append(("CALL", tool))
                elif b.get("type") == "tool_result" and b.get("tool_use_id") in pending:
                    i = pending.pop(b.get("tool_use_id"))
                    if seq[i][0] == "LOCI" and b.get("is_error"):
                        seq[i][2] = False
    return seq


for run in map(Path, sys.argv[1:]):
    per_case, pre, post, reground, losses, ok_cases = [], [], [], 0, 0, 0
    rec_pre = frames_pre = rec_post = frames_post = reads_post = reads_pre = 0
    thrash = 0
    for case in sorted((run / "cases").iterdir()):
        summary = json.loads((case / "claude.summary.json").read_text(encoding="utf-8"))
        complete = summary.get("status") == "complete"
        ok_cases += complete
        thrash += "context" in str(summary.get("status"))
        seq = timeline(case)
        comps = [i for i, s in enumerate(seq) if s[0] == "COMPACT"]
        per_case.append(len(comps))
        pre += [seq[i][1] for i in comps if seq[i][1]]
        post += [seq[i][2] for i in comps if seq[i][2]]
        for i in comps:
            losses += 1
            nxt = [s for s in seq[i + 1:] if s[0] in ("LOCI", "CALL")][:3]
            reground += any(s[0] == "LOCI" and s[1] == "recall" for s in nxt)
        first = comps[0] if comps else len(seq)
        for i, s in enumerate(seq):
            before = i < first
            if s[0] == "FRAME":
                frames_pre += before
                frames_post += not before
            elif s[0] == "LOCI" and s[1] == "remember" and s[2]:
                rec_pre += before
                rec_post += not before
            elif s[0] == "LOCI" and s[1] == "recall":
                reads_pre += before
                reads_post += not before
    print(f"== {run.name}: {len(per_case)} cases ({ok_cases} complete, {thrash} ended by compaction thrash)")
    print(f"  compactions a case: median {st.median(per_case)}, {dict(sorted(Counter(per_case).items()))}")
    if pre:
        print(f"  tokens before a compaction median {st.median(pre) / 1000:.1f}k, after {st.median(post) / 1000:.1f}k")
    if rec_pre + rec_post + reads_pre + reads_post:
        print(f"  records a frame: before the first compaction {rec_pre / max(frames_pre, 1):.2f} ({frames_pre} frames), after {rec_post / max(frames_post, 1):.2f} ({frames_post})")
        print(f"  reads a frame: before {reads_pre / max(frames_pre, 1):.2f}, after {reads_post / max(frames_post, 1):.2f}; "
              f"a recall within 3 calls after a compaction: {reground} of {losses} ({reground / max(losses, 1):.0%})")
