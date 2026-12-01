"""Per arm: the prompt right after each compaction (the floor), the prompt just before it (the trigger), the room, requests a case."""
import json
import statistics as st
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from stb_stage1_growth import ARMS, CASES, case_dir, session

for arm, runs in ARMS.items():
    floors, tops, firsts, comps, reqs = [], [], [], 0, 0
    for case in CASES:
        p = session(case_dir(runs, case))
        after = False
        last = None
        first = True
        for line in p.open(encoding="utf-8"):
            head = line[:400]
            if '"type":"compacted"' in head:
                after = True; comps += 1
                if last is not None: tops.append(last)
            elif '"type":"token_usage_record"' in head:
                size = ((json.loads(line).get("payload") or {}).get("usage") or {}).get("input_tokens")
                if not isinstance(size, int): continue
                reqs += 1
                if first: firsts.append(size); first = False
                if after: floors.append(size); after = False
                last = size
    print(f"{arm:5s} compactions {comps/19:.2f} a case; first prompt median {st.median(firsts):.0f}; floor after a compaction median {st.median(floors):.0f} mean {st.mean(floors):.0f}; "
          f"prompt before a compaction median {st.median(tops):.0f}; room (median top - median floor) {st.median(tops)-st.median(floors):.0f}; requests {reqs/19:.0f} a case")
