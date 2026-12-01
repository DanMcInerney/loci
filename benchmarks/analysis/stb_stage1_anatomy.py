"""Stage 1's decisive run, read for the next design (finished runs only, read-only): what each arm's memory calls cost and how each found old
frames. Per arm over the 19 dev cases (each case from the attempt that completed it):
- writes: calls a frame, argument characters a call, reply characters a call; for loci, seen items a remember, remembers with only files and
  pose (nothing annotated), re-annotations (`look`), setups;
- reads: recall forms, `view` calls and how they named the look (r- id, file name, stem/label), tape `frames` calls by mode (label, time
  range, none), notes reads;
- the order before a second look: did a `recall looks` come first (the index), or did the agent name the frame itself?
"""
import collections
import json
import re
import statistics as st
from pathlib import Path

S = Path(__file__).resolve().parents[1] / "results/stbench/20261019-s1-codex"
CASES = [c.strip() for c in (S / "dev19.txt").read_text().splitlines() if c.strip() and not c.startswith("#")]


def case_dir(arm: str, case: str) -> Path:
    for run in (S / "dev" / arm, S / "dev-retry" / arm):
        d = run / "cases" / case
        s = d / "codex.summary.json"
        if s.is_file() and json.loads(s.read_text()).get("status") == "complete":
            return d
    raise SystemExit(f"no complete {arm} {case}")


def events(d: Path) -> list[dict]:
    return [json.loads(x) for x in (d / "codex.calls.jsonl").read_text(encoding="utf-8").splitlines() if x.strip() and '"event"' in x]


def size(v) -> int:
    return len(json.dumps(v, ensure_ascii=False, separators=(",", ":")))


def look_ref(ref: str) -> str:
    if re.fullmatch(r"r-[0-9a-z]+", ref or ""):
        return "r- id"
    if re.fullmatch(r"k\d+\.(jpg|png)", ref or ""):
        return "file name"
    if re.fullmatch(r"k\d+", ref or ""):
        return "label"
    return "other"


for arm in ("loci", "tape"):
    frames = 0
    calls = collections.Counter()
    arg_chars = collections.defaultdict(list)
    reply_chars = collections.defaultdict(list)
    seen_items, bare, reann, setups, pose_kinds = [], 0, 0, 0, collections.Counter()
    recall_forms, view_refs, frame_modes = collections.Counter(), collections.Counter(), collections.Counter()
    before_view = collections.Counter()
    notes_written = []
    for case in CASES:
        evs = events(case_dir(arm, case))
        last_calls: list[str] = []
        for e in evs:
            if e["event"] == "served" and e.get("kind") == "frame":
                frames += 1
            if e["event"] != "memory_call":
                continue
            tool, args, result = e.get("tool"), e.get("arguments") or {}, str(e.get("result") or "")
            calls[tool] += 1
            arg_chars[tool].append(size(args))
            reply_chars[tool].append(len(result))
            if tool == "remember":
                seen_items.append(len(args.get("seen") or []))
                annotated = any(args.get(k) for k in ("seen", "free", "not_seen", "same", "different", "note", "region"))
                bare += not annotated and "look" not in args
                reann += "look" in args
                setups += "setup" in args
                p = args.get("pose")
                pose_kinds["none" if p is None else "same" if p == "same" else "relative" if isinstance(p, dict) and "from" in p else "absolute"] += 1
            elif tool == "recall":
                form = next((k for k in ("id", "brief", "route", "self", "distance", "looks", "changes_since", "stale", "coverage", "near", "what", "in")
                             if args.get(k) not in (None, False)), "brief")
                recall_forms[form] += 1
            elif tool == "view":
                view_refs[look_ref(str(args.get("look")))] += 1
                before_view["recall looks just before" if last_calls[-1:] == ["recall:looks"] else
                            "recall (other) just before" if last_calls[-1:] and last_calls[-1].startswith("recall") else "named directly"] += 1
            elif tool == "frames":
                mode = "label" if args.get("label") else "time range" if args.get("since") or args.get("until") else "latest two"
                frame_modes[mode] += 1
            elif tool == "notes" and args.get("text"):
                notes_written.append(len(args["text"]))
            last_calls.append(tool if tool != "recall" else "recall:" + next(
                (k for k in ("looks", "distance", "what", "id", "near", "brief", "self", "in", "changes_since", "stale", "coverage", "route")
                 if args.get(k) not in (None, False)), "brief"))
    print(f"=== {arm}: {len(CASES)} cases, {frames} frames served")
    for tool, n in calls.most_common():
        print(f"  {tool:9s} {n:5d} calls ({n / frames:.2f} a frame); arguments {st.mean(arg_chars[tool]):.0f} chars (median {st.median(arg_chars[tool]):.0f}); "
              f"replies {st.mean(reply_chars[tool]):.0f} chars (median {st.median(reply_chars[tool]):.0f})")
    if arm == "loci":
        print(f"  seen items a remember: mean {st.mean(seen_items):.2f}, median {st.median(seen_items)}; remembers with nothing annotated (files and pose only): "
              f"{bare} of {calls['remember']} ({100 * bare / calls['remember']:.0f}%); re-annotations {reann}; setups {setups}; poses {dict(pose_kinds)}")
        print(f"  recall forms {dict(recall_forms)}; view named the look by {dict(view_refs)}; before a view: {dict(before_view)}")
    else:
        print(f"  frames by {dict(frame_modes)}; notes written {len(notes_written)} (mean {st.mean(notes_written):.0f} chars)" if notes_written else f"  frames by {dict(frame_modes)}")
