"""Probe the VSI stores as the live agent left them: answer each core question the best way the store allows, and compare with the
agent's own score. Counting: the remembered things whose kind holds the category's words. Order: categories by the earliest
`appeared` event among their things. Each place is copied first (finished run folders stay read-only).

    python vsi_store_probe.py LOOP_DIR [ARM]

Cells (a score of 0.5 or more is right): memory worked (store right, agent right), use failure (store right, agent wrong), context
or luck (store wrong, agent right), capture failure (both wrong)."""
import json
import re
import shutil
import sys
import tempfile
from collections import Counter
from pathlib import Path

import loci
from loci import identities
from loci_bench import vsi_score

loop, arm = Path(sys.argv[1]), (sys.argv[2] if len(sys.argv) > 2 else "loci")


def words(text: str) -> set[str]:
    return set(identities.tokens(text))


def matches(mem, category: str) -> list[dict]:
    wanted = words(category)
    reply = mem.recall({"what": category, "limit": 50, "detail": True})
    items = (reply.data or {}).get("items") or []
    return [item for item in items if item.get("id") and wanted <= words(item.get("kind") or "")]


def first_seen(mem, handle: str) -> str | None:
    data = mem.recall({"id": handle, "detail": True}).data
    item = data["items"][0] if data.get("items") else data
    times = [e["time"] for e in item.get("events") or [] if e.get("event") == "appeared"]
    return min(times) if times else None


def oracle(mem, question: dict) -> tuple[dict | None, str]:
    text = question["text"]
    if question["family"] == "vsi:object_counting":
        found = re.search(r"How many (.+?)\(s\)", text)
        if not found:
            return None, "unparsed"
        n = len(matches(mem, found.group(1)))
        return {"answer": n, "low": n, "high": n, "confidence": 0.5, "unknown": False, "basis": "store"}, "matched" if n else "matched nothing"
    if question["family"] == "vsi:obj_appearance_order":
        cats = [c.strip() for c in text.split("video:")[-1].rstrip("?").split(",")]
        firsts = {}
        for cat in cats:
            times = [t for t in (first_seen(mem, item["id"]) for item in matches(mem, cat)) if t]
            if not times:
                return None, "matched nothing"
            firsts[cat] = min(times)
        order = sorted(cats, key=lambda c: firsts[c])
        for option in question.get("options") or []:
            listed = [c.strip() for c in option.split(".", 1)[-1].split(",")]
            if [c.casefold() for c in listed] == [c.casefold() for c in order]:
                return {"answer": option, "low": None, "high": None, "confidence": 0.5, "unknown": False, "basis": "store"}, "matched"
        return None, "no option fits"
    return None, "not core"


cells, lookups, rows = Counter(), Counter(), []
for run in sorted(loop.glob(f"runs/*/{arm}")):
    if not (run / "place" / "ledger.sqlite").is_file():
        continue
    graded = {q["id"]: q for q in json.loads((run / "grades.json").read_text(encoding="utf-8"))["questions"] if q.get("graded")}
    questions = [q for line in (run / "asks.jsonl").read_text(encoding="utf-8").splitlines() if line.strip()
                 for q in json.loads(line)["questions"] if q.get("core")]
    place = Path(tempfile.mkdtemp()) / "place"
    shutil.copytree(run / "place", place)
    with loci.open(place) as mem:
        for q in questions:
            if q["id"] not in graded:
                continue
            answer, how = oracle(mem, q)
            lookups[how] += 1
            store = vsi_score.score(q, answer)
            agent = graded[q["id"]]["score"]
            rows.append((q["family"], store, agent))
            cells[("store right" if store >= 0.5 else "store wrong", "agent right" if agent >= 0.5 else "agent wrong")] += 1
n = len(rows)
print(f"{loop.parent.name} [{arm}]: {n} core questions over {len({r for r in loop.glob(f'runs/*/{arm}')})} runs")
print(f"  store answers right: {sum(s >= 0.5 for _, s, _ in rows) / n:.0%}  (mean store score {sum(s for _, s, _ in rows) / n:.3f}; "
      f"agent {sum(a for _, _, a in rows) / n:.3f})")
names = {("store right", "agent right"): "memory worked", ("store right", "agent wrong"): "use failure",
         ("store wrong", "agent right"): "context or luck", ("store wrong", "agent wrong"): "capture failure"}
for key, label in names.items():
    print(f"  {label}: {cells[key] / n:.0%}")
print("  lookups:", dict(lookups))
for family in sorted({f for f, _, _ in rows}):
    sub = [(s, a) for f, s, a in rows if f == family]
    print(f"  {family}: n {len(sub)}, store {sum(s for s, _ in sub) / len(sub):.3f}, agent {sum(a for _, a in sub) / len(sub):.3f}")
