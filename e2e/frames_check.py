"""The scripted check that a question's frames can be found again through an arm's tools (LEDGER-AND-MENTAL-MAP §7; Start here, free checks):
every frame a question rests on is reached through the arm's index, by the time the agent was shown it, and comes back as the frame
that was served, byte for byte.

    loci   `recall looks` over that time finds the look that holds the frame, and `view` of the look returns it
    tape   `frames` over that time lists the frame (and shows it when it is among the first two the call shows, else by its label)

The scripted agent stands in for the part no pixel-free script can do, which frames a question is about: it is told (SpatiotemporalBench's
`evidence_k`, VSI's visibility rows). What it checks is that, told, the arm gives the frame back. A `Need` is one question: its id, its
family and the frames it rests on, each as (the label the agent was shown, its time as shown). `served` maps a label to the bytes the
benchmark served under it. Tools are reached through `loci_stdio` sessions over the real servers."""
from __future__ import annotations

import collections
import json
from dataclasses import dataclass, field

Frame = tuple[str, str]                                  # (label, time as the agent was shown it)


@dataclass
class Need:
    qid: str
    family: str
    frames: list[Frame]
    found: dict[str, bool] = field(default_factory=dict)  # label -> found, set by a finder


def zoned(time: str) -> str:
    """A time as a header or packet shows it, in the form `remember` and `recall` take: with a zone (a zone-less time is read as UTC)."""
    return time if time.endswith("Z") or "+" in time[10:] else time + "Z"


async def through_loci(session, label: str, time: str, served: dict[str, bytes], cache: dict[str, bool]) -> bool:
    """Whether `recall looks` over exactly TIME finds a look whose files name LABEL and `view` of it returns the bytes served under LABEL."""
    if label not in cache:
        moment = zoned(time)
        found = await session.call("recall", {"looks": {"since": moment, "until": moment}, "limit": 50, "detail": True})
        rows = [row for row in (found.data or {}).get("looks", []) if f'"{label}"' in json.dumps(row)]
        cache[label] = False
        if found.error is None and rows:
            shown = await session.call("view", {"look": rows[0]["id"]})
            cache[label] = shown.error is None and bool(shown.images) and shown.images[0][1] == served[label]
    return cache[label]


async def through_tape(session, label: str, time: str, served: dict[str, bytes], cache: dict[str, bool]) -> bool:
    """Whether `frames` over exactly TIME lists LABEL and the image shown for it (in the call, else asked by its label) is the bytes served."""
    if label not in cache:
        found = await session.call("frames", {"since": time, "until": time})
        listed = [line.removeprefix("- ").split(" ")[0] for line in found.text.splitlines() if line.startswith("- ")]
        names = (label, label.rsplit(".", 1)[0])                 # tape names a frame by its header's label (k12) or its file name
        position = next((i for i, name in enumerate(listed) if name in names), None)
        cache[label] = False
        if found.error is None and position is not None:
            if position < len(found.images):
                image = found.images[position][1]
            else:
                shown = (await session.call("frames", {"label": [listed[position]]})).images
                image = shown[0][1] if shown else None
            cache[label] = image == served[label]
    return cache[label]


def tally(needs: list[Need]) -> dict[str, dict[str, int]]:
    """Per family: questions, questions whose every frame was found, frames asked and frames found (a frame counts once for each
    question that needs it)."""
    out: dict[str, collections.Counter] = collections.defaultdict(collections.Counter)
    for need in needs:
        row = out[need.family]
        row["questions"] += 1
        row["questions_found"] += bool(need.found) and all(need.found.values())
        row["frames"] += len(need.frames)
        row["frames_found"] += sum(need.found.get(label, False) for label, _ in need.frames)
    return {family: dict(row) for family, row in sorted(out.items())}


def table(title: str, found: dict[str, dict[str, int]]) -> str:
    """The per-family result as a small text table, with a total row."""
    width = max([len(family) for family in found] + [len("family")])
    lines = [title, f"  {'family':{width}s} {'questions found':>16s} {'frames found':>14s}"]
    total = collections.Counter()
    for family, row in [*found.items(), ("all", None)]:
        row = row or dict(total)
        lines.append(f"  {family:{width}s} {row['questions_found']:>7d} of {row['questions']:<5d} {row['frames_found']:>6d} of {row['frames']:<5d}")
        if family != "all":
            total.update(row)
    return "\n".join(lines)
