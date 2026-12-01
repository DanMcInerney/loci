"""For each category a VSI core question asks about that matched no thing by kind: is it anywhere in the store (a word in a kind,
name, description or note: what= without the kind filter), and what kinds does the store hold? Samples the misses."""
import json
import re
import shutil
import sys
import tempfile
from collections import Counter
from pathlib import Path

import loci
from loci import identities

loop = Path(sys.argv[1])
outcome, samples = Counter(), []
for run in sorted(loop.glob("runs/*/loci")):
    if not (run / "place" / "ledger.sqlite").is_file():
        continue
    cats = set()
    for line in (run / "asks.jsonl").read_text(encoding="utf-8").splitlines():
        for q in json.loads(line)["questions"] if line.strip() else []:
            if not q.get("core"):
                continue
            if q["family"] == "vsi:object_counting":
                found = re.search(r"How many (.+?)\(s\)", q["text"])
                cats |= {found.group(1)} if found else set()
            else:
                cats |= {c.strip() for c in q["text"].split("video:")[-1].rstrip("?").split(",")}
    place = Path(tempfile.mkdtemp()) / "place"
    shutil.copytree(run / "place", place)
    with loci.open(place) as mem:
        brief = mem.recall({"what": "", "limit": 50, "detail": True}) if False else None
        kinds = Counter()
        for word in ("a", ):
            pass
        kinds = Counter(str(c.value) for c in mem.claims if c.attribute == "loci.kind")
        for cat in sorted(cats):
            wanted = set(identities.tokens(cat))
            items = (mem.recall({"what": cat, "limit": 50, "detail": True}).data or {}).get("items") or []
            by_kind = [i for i in items if i.get("id") and wanted <= set(identities.tokens(i.get("kind") or ""))]
            if by_kind:
                outcome["matched by kind"] += 1
            elif any(i.get("id") for i in items):
                outcome["only in another thing's words"] += 1
                if len(samples) < 12:
                    samples.append((cat, "words of: " + ", ".join(sorted({i.get("kind") or "?" for i in items if i.get("id")}))[:120]))
            else:
                outcome["nowhere in the store"] += 1
                if len(samples) < 24:
                    samples.append((cat, "store kinds: " + ", ".join(k for k, _ in kinds.most_common(14))))
total = sum(outcome.values())
print(f"{total} (run, category) lookups:", {k: f"{v} ({v / total:.0%})" for k, v in outcome.most_common()})
for cat, note in samples:
    print(f"  {cat!r}: {note}")
