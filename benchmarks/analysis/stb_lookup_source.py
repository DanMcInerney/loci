"""Where the agent got the frame labels it looked at again (finished Codex runs only, read-only).

    uv run python -I benchmarks/analysis/stb_lookup_source.py RUN_DIR [ARM ...]       RUN_DIR holds ARM/cases/<id>/codex.calls.jsonl

For every `view` (loci) or `frames` (tape) call: how it named frames (by label, a range or time, the latest), and for each `k` label
where the agent could have had it: named earlier by its own memory (a `notes` read, a `recall`, `remember` or `view` reply), one of the
last dozen frames served (still in context), or none of these. Codex encrypts its compaction summary (the `compaction` item of a
`compacted` record holds only `encrypted_content`), so a label carried there falls in "none of these", with labels worked out from time
or order."""
from __future__ import annotations

import collections
import json
import re
import sys
from pathlib import Path

LABEL = re.compile(r"\bk(\d+)\b")
RECENT = 12


def classify(cases: Path) -> tuple[collections.Counter, collections.Counter]:
    forms, sources = collections.Counter(), collections.Counter()
    for case in sorted(cases.iterdir()):
        carried, last_k = set(), -1
        for line in (case / "codex.calls.jsonl").open(encoding="utf-8"):
            e = json.loads(line)
            if e.get("event") == "served" and e.get("kind") == "frame":
                last_k = e.get("k")
            elif e.get("event") == "memory_call":
                args, tool = e.get("arguments") or {}, e.get("tool")
                if tool in ("view", "frames"):
                    want = args.get("look") or args.get("label")
                    want = want if isinstance(want, list) else ([want] if want else [])
                    forms["by label" if want else ("a range or time" if any(args.get(k) for k in ("since", "until", "from", "to"))
                                                   else "the latest")] += 1
                    for w in want:
                        m = LABEL.search(str(w))
                        if not m:
                            sources["not a k label (an r- id or a file)"] += 1
                        elif m.group(1) in carried:
                            sources["named earlier by its own memory"] += 1
                        elif int(m.group(1)) >= last_k - RECENT:
                            sources[f"one of the last {RECENT} frames (still in context)"] += 1
                        else:
                            sources["none of these (the encrypted compaction summary, or time and order)"] += 1
                carried |= set(LABEL.findall(str(e.get("result"))))
    return forms, sources


def main() -> None:
    run = Path(sys.argv[1])
    for arm in sys.argv[2:] or ("tape", "loci"):
        forms, sources = classify(run / arm / "cases")
        total = sum(sources.values())
        print(f"== {arm}: how it asked: {dict(forms)}")
        for s, n in sources.most_common():
            print(f"   {n:4d} ({n / total:.0%})  {s}")


main()
