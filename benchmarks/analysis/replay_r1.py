"""Replay every `remember` sol made in round 1 through the write path on sys.path (the ledger of looks): would each land, and where
the old path refused one, does this one?

Each case's `remember` calls are read from its Codex journal (`cases/<id>/codex.calls.jsonl`: the `memory_call` events, with the
reply the old path gave) and replayed in order into a fresh place with no files folder (as the runs were served), the first look of
the case being the first call. The old calls name things by the handles the old replies gave, which a fresh place cannot give
again, so each handle is rewritten to the one the replay's own reply gave the same seen item or made name (by position). A call the
old path accepted and this one refused leaves its handles unmapped; a later call naming one of them is counted as a cascade, not
as a refusal of its own. A `forget` is replayed with the run or handle it names mapped the same way (the agent forgot a look to write
it again); a forget of one claim, and every `recall`, is not. The run folders are read, never written.

    uv run python benchmarks/analysis/replay_r1.py [RUN_ROOT] [--arms loci,loci-v1,loci-v4] [--json OUT.json] [--show N]

Prints, per arm: the calls; those refused then and now by error and field; the refusals that differ; every call this path refuses
that the old one accepted (each must be a deliberate removal, or a fix); and the cascades."""
from __future__ import annotations

import argparse
import json
import re
import sys
import tempfile
import time
from collections import Counter
from pathlib import Path

import loci
from loci.errors import LociError

ROOT = Path(__file__).resolve().parents[1] / "results/stbench/20261019-r1-codex/sol25k"
ARMS = ("loci", "loci-v1", "loci-v4")
HANDLE = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*-[0-9a-f]{4,6}")
SEEN_AT = re.compile(r"seen\[(\d+)\] (" + HANDLE.pattern + ")")
MADE = re.compile(r"(" + HANDLE.pattern + r') for "([^"]*)"')
RENAMED = {"self": "pose", "heading_deg": "yaw_deg", "heading_sigma_deg": "yaw_sigma_deg", "evidence": "files"}   # the old names of a field


def field_of(where: str | None) -> str:
    """The field a refusal names: the last name of its `where`, indices dropped, the old names of a field as the new ones."""
    name = (where or "").split(".")[-1].split("[")[0] or "-"
    return RENAMED.get(name, name)


def calls_of(case: Path) -> list[dict]:
    """The `remember` and `forget` calls of a case's journal, in order: the tool, its arguments, the old reply's text and, when it
    refused, its error."""
    path = next(case.glob("*calls.jsonl"), None)
    found = []
    for line in path.read_text(encoding="utf-8").splitlines() if path else ():
        event = json.loads(line)
        if event.get("event") != "memory_call" or event.get("tool") not in ("remember", "forget"):
            continue
        text, refused = str(event.get("result") or ""), bool(event.get("error"))
        error = None
        if refused:
            try:
                error = json.loads(text)
            except ValueError:
                error = {"error": "?", "where": None, "message": text[:80]}
        found.append({"tool": event["tool"], "arguments": event.get("arguments") or {}, "text": text, "error": error})
    return found


RUN = re.compile(r"(?<![\w-])(r-[0-9a-z]{17})(?![\w-])")


def old_handles(text: str) -> tuple[dict[int, str], list[tuple[str, str]]]:
    """What an old reply gave: the handle of each seen item by index, and the handles it made from names with the names, in order."""
    made_at = text.find("; created ")
    head, tail = (text[:made_at], text[made_at:]) if made_at >= 0 else (text, "")
    return {int(i): handle for i, handle in SEEN_AT.findall(head)}, MADE.findall(tail)


def rewrite(value, mapping: dict[str, str], missing: set[str], known: set[str]):
    """`value` with every string that is an old handle replaced by the new one; an old handle with none is added to `missing`."""
    if isinstance(value, str):
        folded = value.casefold().strip()
        if folded in mapping:
            return mapping[folded]
        if folded in known:
            missing.add(folded)
        return value
    if isinstance(value, list):
        return [rewrite(item, mapping, missing, known) for item in value]
    if isinstance(value, dict):
        return {key: rewrite(item, mapping, missing, known) for key, item in value.items()}
    return value


def tally(stats: dict, where: str, old: dict | None, new: dict | None, missing: set[str]) -> None:
    """Count one replayed call by what the old path did and what this one did."""
    stats["calls"] += 1
    if old:
        stats["old_refused"][(old["error"], field_of(old["where"]))] += 1
    if new:
        stats["new_refused"][(new["error"], field_of(new["where"]))] += 1
    if old and new:
        same = (old["error"], field_of(old["where"])) == (new["error"], field_of(new["where"]))
        stats["both_same" if same else "both_different"].append((where, old, new))
    elif old:
        stats["freed"].append((where, old))
    elif new:
        stats["cascades" if missing else "added"].append((where, new, sorted(missing)))


def learn(call: dict, fresh: dict, mapping: dict[str, str], known: set[str], stats: dict, resolve) -> None:
    """Map what an old reply named to what the replay's own reply named: the run, the seen items by index, the made names (the
    thing the replay made from the name, else the thing the name already stands for: a call the old path refused and this one
    accepted may have made it first)."""
    seen_at, made = old_handles(call["text"])
    known.update(seen_at.values())
    known.update(handle for handle, _ in made)
    runs = RUN.findall(call["text"])
    if call["tool"] == "forget":
        mapping.update({run.casefold(): fresh["observation"] for run in runs})
        return
    if runs:
        mapping[runs[0].casefold()] = fresh["observation"]
    mapping.update({handle.casefold(): fresh["handles"][index] for index, handle in seen_at.items() if index < len(fresh["handles"])})
    for old, name in made:
        created = next((item for item in fresh["created"] if item["name"].casefold() == name.casefold()), None)
        found = created["handle"] if created else resolve(name)
        if found:
            mapping[old.casefold()] = found
    stats["notes"].update(note.split(" ")[0] for note in fresh.get("normalized", ()))


def replay_case(case: Path, work: Path, stats: dict) -> None:
    mapping: dict[str, str] = {}
    known: set[str] = set()
    with loci.open(work / case.name, create=True) as memory:
        for number, call in enumerate(calls_of(case)):
            missing: set[str] = set()
            arguments = rewrite(call["arguments"], mapping, missing, known)
            where, fresh, new = f"{case.name}#{number}", None, None
            if call["tool"] == "forget":
                stats["forgets"] += 1
                withdrawn = str(call["arguments"].get("observation", "")).casefold()
                if "claim" in arguments or ("observation" in arguments and withdrawn not in mapping and not call["error"]):
                    continue                    # one claim cannot be named again; a run the replay never made has nothing to withdraw
            try:
                fresh = (memory.remember if call["tool"] == "remember" else memory.forget)(arguments).data
            except LociError as error:
                new = {"error": error.code, "where": error.where, "message": error.message}
            except Exception as error:  # noqa: BLE001  a crash is a finding, never swallowed silently
                stats["crashes"].append(f"{where}: {type(error).__name__}: {error}")
                continue
            tally(stats, where, call["error"], new, missing)
            if not call["error"] and fresh is not None:
                learn(call, fresh, mapping, known, stats, memory.beliefs().resolve)


def replay_arm(arm: Path, work: Path) -> dict:
    stats: dict = {"calls": 0, "old_refused": Counter(), "new_refused": Counter(), "both_same": [], "both_different": [], "freed": [],
                   "added": [], "cascades": [], "crashes": [], "notes": Counter(), "cases": 0, "forgets": 0}
    for case in sorted((arm / "cases").iterdir()):
        if case.is_dir() and next(case.glob("*calls.jsonl"), None):
            stats["cases"] += 1
            replay_case(case, work / arm.name, stats)
    stats["old_refused"] = Counter({key: n for key, n in stats["old_refused"].items() if n})
    return stats


def by_kind(counter: Counter) -> str:
    return ", ".join(f"{code} {field} x{n}" for (code, field), n in counter.most_common()) or "none"


def example(label: str, row) -> str:
    """One example line: the call, what the old path said and what this one says."""
    if label == "crash":
        return f"   [crash] {row}"
    where, first, second = row if len(row) == 3 else (row[0], row[1], None)
    said = f"{first['error']} at {first['where']}"
    if label == "different":
        said += f" -> {second['error']} at {second['where']}: {second['message'][:100]}"
    elif label in ("accepted then, refused now", "cascade"):
        said += f": {first['message'][:100]}" + (f" (unmapped {second[:3]})" if second else "")
    else:
        said += f": {first['message'][:100]}"
    return f"   [{label}] {where}: {said}"


def report(name: str, stats: dict, show: int) -> list[str]:
    old, new = sum(stats["old_refused"].values()), sum(stats["new_refused"].values())
    lines = [f"== {name}: {stats['cases']} cases, {stats['calls']} remember and forget calls replayed in order ({stats['forgets']} forgets)",
             f"   refused by the old path {old}; by this one {new}",
             f"   refused both times, same error and field: {len(stats['both_same'])}; a different error or field: {len(stats['both_different'])}",
             (f"   refused then, accepted now: {len(stats['freed'])}; accepted then, refused now: {len(stats['added'])}; cascades (a refusal "
              f"only because an earlier divergence left a handle unmapped): {len(stats['cascades'])}"),
             f"   crashes: {len(stats['crashes'])}",
             f"   old refusals by error and field: {by_kind(stats['old_refused'])}",
             f"   new refusals by error and field: {by_kind(stats['new_refused'])}",
             "   rewrites the replay's replies named: " + (", ".join(f"{word} x{n}" for word, n in stats["notes"].most_common()) or "none")]
    for label, rows in (("different", stats["both_different"]), ("refused then, accepted now", stats["freed"]),
                        ("accepted then, refused now", stats["added"]), ("cascade", stats["cascades"]), ("crash", stats["crashes"])):
        lines += [example(label, row) for row in rows[:show]]
    return lines


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("root", nargs="?", type=Path, default=ROOT, help="a folder holding the arms' folders (each with cases/)")
    parser.add_argument("--arms", default=",".join(ARMS), help="comma-separated arm folders under root")
    parser.add_argument("--json", type=Path, help="write the numbers here")
    parser.add_argument("--show", type=int, default=12, help="how many examples of each kind to print")
    args = parser.parse_args(argv)
    started, out, summary = time.perf_counter(), [], {}
    with tempfile.TemporaryDirectory(prefix="replay-r1-") as folder:
        for arm in args.arms.split(","):
            stats = replay_arm(args.root / arm, Path(folder))
            out += report(arm, stats, args.show)
            summary[arm] = {"cases": stats["cases"], "calls": stats["calls"], "old_refused": {f"{c} {f}": n for (c, f), n in stats["old_refused"].items()},
                            "new_refused": {f"{c} {f}": n for (c, f), n in stats["new_refused"].items()}, "both_same": len(stats["both_same"]),
                            "both_different": len(stats["both_different"]), "freed": len(stats["freed"]), "added": len(stats["added"]),
                            "cascades": len(stats["cascades"]), "crashes": len(stats["crashes"])}
    print("\n".join(out))
    print(f"replayed in {time.perf_counter() - started:.0f} s")
    if args.json:
        args.json.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return 1 if any(row["crashes"] for row in summary.values()) else 0


if __name__ == "__main__":
    sys.exit(main())
