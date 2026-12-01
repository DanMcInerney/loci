"""The index of a frames folder: which frame is which, and when it came (LEDGER-AND-MENTAL-MAP §7; the one owner of the format).

A frames folder holds the sensor frames a benchmark served to the agent, each file named as the agent's own header or packet names it
(`k12.jpg` for a header `[k12 ...]`; `step-00012.png` for a packet's `frame`). The agent's tools that open the folder (loci's `--files`,
the tape arm's `frames`) find a frame by that name. The tape arm also asks by time, so beside the folder sits its index:

    <folder>.index.jsonl     one line per frame, in the order it was served: {"label", "file", "time"}

`label` is what the agent was shown (`k12`), `file` the name in the folder, `time` the string the agent was shown for the moment (a
header's clock, a packet's time), kept as it was said. The index is a sibling and not a file in the folder so that the folder holds
exactly the frames and nothing else, whatever lists it. A writer copies the frame first and appends its line after, so a line never
names a frame that is not there. Standard library only: the SpatiotemporalBench feed runs this as a script of its own."""
from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path


def index_path(frames: str | Path) -> Path:
    """The index that goes with the frames folder FRAMES."""
    frames = Path(frames)
    return frames.with_name(frames.name + ".index.jsonl")


def record(frames: str | Path, label: str, file: str, time: str) -> None:
    """Append a frame's line to the index of FRAMES (the frame's file is already in the folder)."""
    with index_path(frames).open("a", encoding="utf-8") as stream:
        stream.write(json.dumps({"label": label, "file": file, "time": time}, ensure_ascii=False) + "\n")
        stream.flush()


def read(frames: str | Path) -> list[dict[str, str]]:
    """The frames of FRAMES in the order they were served: those whose file is in the folder. A missing index is no frames, and a
    torn last line (a writer between its write and its flush) is skipped."""
    frames, path = Path(frames), index_path(frames)
    if not path.is_file():
        return []
    found = []
    for line in path.read_text(encoding="utf-8").splitlines():
        try:
            row = json.loads(line)
        except ValueError:
            continue
        if isinstance(row, dict) and {"label", "file", "time"} <= set(row) and (frames / str(row["file"])).is_file():
            found.append({key: str(row[key]) for key in ("label", "file", "time")})
    return found


def moment(text: str) -> float:
    """Seconds since the epoch of an ISO 8601 time as a header or packet shows it. A time with no zone is read as UTC, so the two
    sides of a comparison, both said the way the agent was shown them, agree. ValueError for anything else."""
    stamp = datetime.fromisoformat(text.strip())
    return (stamp if stamp.tzinfo else stamp.replace(tzinfo=UTC)).timestamp()
