"""Replay every remember loci refused in finished paid runs through the loci on sys.path: would it land now?

Each run's final place is copied once (run folders stay read-only), opened with the run's frames as its files folder, and each
refused remember is tried against it in transcript order. The final place holds every handle the agent ever used, so a refusal
that depended on the moment (a handle made later) can pass here: the old code's replay shows how close that approximation is.
Also counts, of the refused remembers the agent abandoned (a `step` came before any successful remember), how many land now.

    python replay_refused.py RUNS_ROOT [RUNS_ROOT ...]"""
import json
import shutil
import sys
import tempfile
from collections import Counter
from pathlib import Path

import loci
from loci.errors import LociError


def calls_of(transcript: Path) -> list[list]:
    calls, pending = [], {}
    for line in transcript.read_text(encoding="utf-8").splitlines():
        try:
            event = json.loads(line)
        except ValueError:
            continue
        content = (event.get("message") or {}).get("content")
        if not isinstance(content, list):
            continue
        for block in content:
            if block.get("type") == "tool_use":
                pending[block["id"]] = len(calls)
                calls.append([block["name"].split("__")[-1], block.get("input") or {}, None, ""])
            elif block.get("type") == "tool_result" and block.get("tool_use_id") in pending:
                i = pending.pop(block["tool_use_id"])
                raw = block.get("content")
                calls[i][2] = bool(block.get("is_error"))
                calls[i][3] = raw if isinstance(raw, str) else " ".join(x.get("text", "") for x in raw if isinstance(x, dict))
    return calls


def code_of(text: str) -> str:
    try:
        return json.loads(text).get("error") or "?"
    except ValueError:
        return "?"


for root in map(Path, sys.argv[1:]):
    now, was, abandoned_landed, abandoned, still = Counter(), Counter(), 0, 0, Counter()
    normalized, runs = Counter(), 0
    for transcript in sorted(root.rglob("transcript.jsonl")):
        run = transcript.parent
        if run.name != "loci" or not (run / "place" / "ledger.sqlite").is_file():
            continue
        runs += 1
        calls = calls_of(transcript)
        refused = [i for i, c in enumerate(calls) if c[0] == "remember" and c[2]]
        if not refused:
            continue
        place = Path(tempfile.mkdtemp()) / "place"
        shutil.copytree(run / "place", place)
        frames = run / "frames"
        with loci.open(place, files=frames if frames.is_dir() else None) as mem:
            for i in refused:
                name, given, _, text = calls[i]
                was[code_of(text)] += 1
                lost = next((c[0] == "step" for c in calls[i + 1:] if c[0] in ("step",) or (c[0] == "remember" and not c[2])), True)
                abandoned += lost
                try:
                    reply = mem.remember(dict(given))
                    now["lands"] += 1
                    abandoned_landed += lost
                    for note in (reply.data or {}).get("normalized") or []:
                        normalized[note.split(" ", 1)[-1][:48]] += 1
                except LociError as error:
                    now["refused"] += 1
                    still[(error.code, str(error.where).split(".")[-1].split("[")[0])] += 1
    total = sum(was.values())
    print(f"{root.name}: {runs} loci runs, {total} refused remembers replayed")
    print(f"  now: {dict(now)}; of the {abandoned} the agent abandoned, {abandoned_landed} land now")
    print(f"  still refused: {dict(still.most_common(12))}")
    if normalized:
        print(f"  normalizations: {dict(normalized.most_common(12))}")
