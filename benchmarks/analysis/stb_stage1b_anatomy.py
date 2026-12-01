"""Stage 1b's paid check, read for what it cost and where it lost (finished runs only, read-only; AFTER-THE-KILL-RULE.md §5.5).

    uv run python -I benchmarks/analysis/stb_stage1b_anatomy.py CASES_FILE NAME=RUN[,RUN] ...

Per arm over the cases (each case from the first attempt that completed it): requests and input tokens a case (the Codex session's
token records), context growth a frame served attributed to the tool call that caused it (as stb_stage1_growth.py), the memory calls by
tool, the agent's annotation rate (its `remember` calls over frames served), every refused memory call by its error code, and the mean
score by family of every answerable question of memory scope (all eleven families: wider than stb_stage1.py's guard, which keeps
compaction.MEMORY's). Then, for the arms named `loci` and `tape`, the memory questions where they differ most."""
from __future__ import annotations

import collections
import json
import re
import sys
from pathlib import Path

SESS = Path.home() / ".codex" / "sessions"


def complete(d: Path) -> bool:
    s = d / "codex.summary.json"
    return s.is_file() and json.loads(s.read_text(encoding="utf-8")).get("status") == "complete"


def case_dir(runs: list[Path], case: str) -> Path | None:
    return next((run / "cases" / case for run in runs if complete(run / "cases" / case)), None)


def session(d: Path) -> Path | None:
    thread = None
    for line in (d / "codex.calls.jsonl").read_text(encoding="utf-8").splitlines():
        m = re.search(r'"thread": "([0-9a-f-]{36})"', line)
        if m:
            thread = m.group(1)
    return next(iter(SESS.glob(f"*/*/*/*{thread}*.jsonl")), None) if thread else None


def growth(path: Path) -> tuple[collections.Counter, int, int]:
    """Context growth between consecutive requests by the tool the earlier response called; requests; summed input tokens."""
    names, grown = {}, collections.Counter()
    last_call, prev, pending, reqs, total = None, None, "start", 0, 0
    with path.open(encoding="utf-8") as f:
        for line in f:
            head = line[:400]
            if '"type":"compacted"' in head:
                prev = None
            elif '"type":"function_call"' in head:
                p = json.loads(line).get("payload") or {}
                names[p.get("call_id")] = last_call = p.get("name")
            elif '"type":"token_usage_record"' in head:
                size = ((json.loads(line).get("payload") or {}).get("usage") or {}).get("input_tokens")
                if not isinstance(size, int):
                    continue
                reqs += 1
                total += size
                if prev is not None:
                    grown[pending] += max(size - prev, 0)
                prev, pending, last_call = size, last_call or "start", None
    return grown, reqs, total


def calls(d: Path) -> tuple[int, collections.Counter, list[tuple[str, str]]]:
    """Frames served, memory calls by tool, refused memory calls as (tool, the reply's first line)."""
    frames, tools, refused = 0, collections.Counter(), []
    for line in (d / "codex.calls.jsonl").open(encoding="utf-8"):
        e = json.loads(line)
        if e.get("event") == "served" and e.get("kind") == "frame" and e.get("images"):
            frames += 1
        elif e.get("event") == "memory_call":
            tools[e.get("tool")] += 1
            if e.get("error") in (True, "True", "true"):
                refused.append((e.get("tool"), str(e.get("result")).strip().splitlines()[0]))
    return frames, tools, refused


def code(reply: str) -> str:
    """A refused call's error code: the JSON reply's `error`, else its first word."""
    try:
        return json.loads(reply).get("error") or "?"
    except ValueError:
        return reply.split(" ", 1)[0]


def rows(d: Path) -> dict[str, dict]:
    out = {}
    for line in (d / "rows.jsonl").open(encoding="utf-8"):
        r = json.loads(line)
        if r.get("scope") == "memory" and r.get("slice") == "answerable":
            out[f"{d.name}:{r['qid']}"] = r
    return out


def main() -> None:
    cases = [c.strip() for c in Path(sys.argv[1]).read_text(encoding="utf-8").splitlines() if c.strip() and not c.startswith("#")]
    arms = {a.split("=", 1)[0]: [Path(p) for p in a.split("=", 1)[1].split(",")] for a in sys.argv[2:]}
    scored = {}
    for arm, runs in arms.items():
        grown, tools, refused, fams = collections.Counter(), collections.Counter(), [], collections.defaultdict(list)
        frames = reqs = total = missing = 0
        scored[arm] = {}
        for case in cases:
            d = case_dir(runs, case)
            if d is None:
                missing += 1
                continue
            fr, tl, rf = calls(d)
            frames, tools, refused = frames + fr, tools + tl, refused + rf
            p = session(d)
            if p is not None:
                g, rq, tt = growth(p)
                grown.update(g)
                reqs, total = reqs + rq, total + tt
            for key, r in rows(d).items():
                scored[arm][key] = r
                fams[r["family"]].append(r["score"])
        n = len(cases) - missing
        print(f"=== {arm}: {n} cases ({missing} missing); frames {frames / n:.0f} a case; requests {reqs / n:.0f} a case; "
              f"input {total / n / 1e6:.2f}M a case; growth a frame {sum(grown.values()) / max(frames, 1):.0f}")
        for tool, g in grown.most_common(8):
            print(f"  growth after {tool:14s} {g / max(frames, 1):7.1f} tokens a frame")
        if tools:
            print("  memory calls a case: " + ", ".join(f"{t} {c / n:.1f}" for t, c in tools.most_common())
                  + f"; remember over frames served {tools['remember'] / max(frames, 1):.3f}")
        codes = collections.Counter(code(msg) for _, msg in refused)
        if refused:
            print(f"  refused {len(refused)}: " + ", ".join(f"{c} {k}" for c, k in codes.most_common()))
            for tool, msg in refused[:12]:
                print(f"    {tool}: {msg[:140]}")
        print("  memory score by family (answerable): " + ", ".join(
            f"{f} {sum(v) / len(v):+.2f} ({len(v)})" for f, v in sorted(fams.items())))
    if "loci" in scored and "tape" in scored:
        both = sorted(set(scored["loci"]) & set(scored["tape"]))
        diff = collections.defaultdict(list)
        for k in both:
            diff[scored["loci"][k]["family"]].append(scored["loci"][k]["score"] - scored["tape"][k]["score"])
        print(f"=== loci - tape on {len(both)} answerable memory questions, by family (sum, n): " + ", ".join(
            f"{f} {sum(v):+.2f} ({len(v)})" for f, v in sorted(diff.items(), key=lambda kv: sum(kv[1]))))
        worst = sorted(both, key=lambda k: scored["loci"][k]["score"] - scored["tape"][k]["score"])
        for k in worst[:8] + worst[-4:]:
            a, b = scored["loci"][k], scored["tape"][k]
            print(f"  {k} {a['family']:14s} {a.get('age_band')!s:8s} loci {a['score']:+.2f} ({a['outcome']}) tape {b['score']:+.2f} ({b['outcome']})")


main()
