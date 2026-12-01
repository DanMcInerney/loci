"""Per arm: context growth between consecutive requests, attributed to the tool call the earlier request emitted (its call plus
reasoning plus the tool's output), summed over the 19 dev cases and divided by frames served. Read-only."""
import collections
import json
import re
from pathlib import Path

S = Path(__file__).resolve().parents[1] / "results/stbench/20261019-s1-codex"
R1 = Path(__file__).resolve().parents[1] / "results/stbench/20261019-r1-codex"
SESS = Path.home() / ".codex" / "sessions"
CASES = [c.strip() for c in (S / "dev19.txt").read_text().splitlines() if c.strip() and not c.startswith("#")]


def complete(d: Path) -> bool:
    s = d / "codex.summary.json"
    return s.is_file() and json.loads(s.read_text()).get("status") == "complete"


def case_dir(runs, case):
    for run in runs:
        d = run / "cases" / case
        if complete(d):
            return d
    return None


def session(d: Path):
    thread = None
    for line in (d / "codex.calls.jsonl").read_text(encoding="utf-8").splitlines():
        m = re.search(r'"thread": "([0-9a-f-]{36})"', line)
        if m:
            thread = m.group(1)
    return next(iter(SESS.glob(f"*/*/*/*{thread}*.jsonl")), None) if thread else None


def scan(path: Path):
    names = {}
    last_call = None          # the tool the latest response emitted
    prev = None
    pending = "start"        # the tool whose output the next request's growth belongs to
    growth = collections.Counter()
    count = collections.Counter()
    frames = 0
    first_input = None
    reqs = 0
    inputs = []
    with path.open(encoding="utf-8") as f:
        for line in f:
            head = line[:400]
            if '"type":"compacted"' in head:
                prev = None
                continue
            if '"type":"function_call"' in head:
                p = json.loads(line).get("payload") or {}
                names[p.get("call_id")] = p.get("name")
                last_call = p.get("name")
            elif '"type":"function_call_output"' in head and '"type":"input_image"' in line:
                p = json.loads(line).get("payload") or {}
                if names.get(p.get("call_id")) == "next_frame":
                    frames += sum(isinstance(i, dict) and i.get("type") == "input_image" for i in p.get("output") or [])
            elif '"type":"token_usage_record"' in head:
                u = (json.loads(line).get("payload") or {}).get("usage") or {}
                size = u.get("input_tokens")
                if not isinstance(size, int):
                    continue
                reqs += 1
                inputs.append(size)
                if first_input is None:
                    first_input = size
                if prev is not None:
                    growth[pending] += max(size - prev, 0)
                    count[pending] += 1
                prev = size
                pending = last_call or "start"
                last_call = None
    return growth, count, frames, first_input, reqs, sum(inputs)


ARMS = {
    "none": [R1 / "sol25k" / "none"],
    "v0": [R1 / "sol25k" / "loci"],
    "loci": [S / "dev" / "loci", S / "dev-retry" / "loci"],
    "tape": [S / "dev" / "tape", S / "dev-retry" / "tape"],
}
for arm, runs in ARMS.items():
    G, C = collections.Counter(), collections.Counter()
    F = 0
    firsts, reqs, tot = [], 0, 0
    missing = 0
    for case in CASES:
        d = case_dir(runs, case)
        if d is None:
            missing += 1
            continue
        p = session(d)
        if p is None:
            missing += 1
            continue
        g, c, fr, fi, rq, sm = scan(p)
        G.update(g)
        C.update(c)
        F += fr
        firsts.append(fi)
        reqs += rq
        tot += sm
    print(f"=== {arm}: frames {F}, missing {missing}, requests {reqs} ({reqs / 19:.0f} a case), sum of input {tot / 19 / 1e6:.2f}M a case, "
          f"first request median {sorted(firsts)[len(firsts) // 2]}")
    total = sum(G.values())
    print(f"  total growth a frame {total / F:.0f}")
    for tool, g in G.most_common():
        print(f"  {tool:14s} {g / F:7.1f} tokens a frame; {C[tool]} calls; {g / max(C[tool], 1):7.1f} a call")
