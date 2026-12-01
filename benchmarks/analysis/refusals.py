"""Every remember loci refused in finished Claude Code transcripts (the field and VSI runs): by error code and field, and what the
agent did next: fixed it with a successful remember before its next sensor step, or abandoned it (a `step` came first, so that
observation was never written). Read-only.

    python refusals.py RUNS_ROOT [RUNS_ROOT ...]      (transcripts under RUNS_ROOT/**/loci/transcript.jsonl)"""
from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path


def calls_of(transcript: Path) -> list[list]:
    """[tool, input, ok, result text] for every tool call of a transcript, in order."""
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
                index = pending.pop(block["tool_use_id"])
                raw = block.get("content")
                calls[index][2] = not block.get("is_error")
                calls[index][3] = raw if isinstance(raw, str) else " ".join(x.get("text", "") for x in raw if isinstance(x, dict))
    return calls


def kind_of(text: str) -> tuple[str, str]:
    try:
        error = json.loads(text)
    except ValueError:
        return "?", "?"
    return error.get("error") or "?", str(error.get("where") or "").split(".")[-1].split("[")[0]


def main(roots: list[str]) -> None:
    for root in map(Path, roots):
        remembers = refused = 0
        outcomes, by_kind = Counter(), Counter()
        for transcript in sorted(root.rglob("transcript.jsonl")):
            if transcript.parent.name != "loci":
                continue
            calls = calls_of(transcript)
            for index, (tool, _, ok, text) in enumerate(calls):
                if tool != "remember":
                    continue
                remembers += 1
                if ok:
                    continue
                refused += 1
                outcome = "never retried"
                for later in calls[index + 1:]:
                    if later[0] == "step":
                        outcome = "abandoned"
                        break
                    if later[0] == "remember" and later[2]:
                        outcome = "fixed"
                        break
                outcomes[outcome] += 1
                by_kind[(*kind_of(text), outcome)] += 1
        print(f"{root}: {remembers} remembers, {refused} refused ({refused / max(remembers, 1):.1%}): {dict(outcomes)}")
        for (code, where, outcome), n in by_kind.most_common(20):
            print(f"  {n:4d}  {code} at {where}: {outcome}")


if __name__ == "__main__":
    main(sys.argv[1:])
