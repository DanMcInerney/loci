"""SpatiotemporalBench's frame stream replayed into an arm's real servers, and each question's evidence frames found again through them
(LEDGER-AND-MENTAL-MAP §7, free checks: "every SpatiotemporalBench question family answerable through `looks` and `view`"). No model,
nothing paid, and no benchmark checkout: the release's own files (`LOCI_STBENCH_DATA`, default below) are the stream.

    uv run --group e2e python e2e/stb_replay.py [CASE ...]        prints, per family, how many questions' evidence frames were found

For a case the scripted agent does what the benchmark and an agent would, a frame at a time: the frames feed (benchmarks/stbench/frames_feed.py,
as the benchmark runs it with the loci arm's SPEC, `--record`: a `start` message with the robot's camera and description, then one `observe`
message a frame, the file removed after) puts the frame in `<state>/loci-frames` as `k<n>.jpg` and, as the loop, records it as a look in the
place `<state>/loci` (its file, the header's clock, the step's pose; the camera once at `start`). The loci arm's agent makes no call to
record anything: its own server (`--recorded`) is opened on that place after `start`, as the benchmark starts the agent's server after the feed.
When a question is asked (at its `decision_k`, else after the last frame) the agent looks up each frame the question rests on (`evidence_k`)
by the time the header showed it: through `recall looks` and `view` in the loci arm, through `frames` in the tape arm (frames_check). The cases are dev cases of round 2 (TROUBLESHOOT-ROUND-2 §4.2) that between them hold all eleven
families. No question's text names a point, so every question is found by time."""
from __future__ import annotations

import json
import math
import subprocess
import sys
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path

from frames_check import Need, table, tally, through_loci, through_tape
from loci_stdio import connect, run, serve_argv

from loci_bench import data_paths

DATA = data_paths.directory("release-060", env="LOCI_STBENCH_DATA")
FEED = Path(__file__).resolve().parents[1] / "benchmarks" / "stbench" / "frames_feed.py"
# each adds a family the others lack: way_to (71 frames), closest_person (83), approach_mem, closest_approach and open_heading (159), tangle_ahead (212)
CASES = ("0b29b8dc4f4d5002", "4d322db64105f4ce", "0b3d7a25f6b0bcc8", "34f752fc933344cb")
FAMILIES = ("approach_mem", "clear_path", "closest_approach", "closest_person", "ego_mem", "ego_now", "object_where", "open_heading",
            "tangle_ahead", "task_things", "way_to")


def available() -> bool:
    return all((DATA / "private" / case / "case.json").is_file() for case in CASES)


def _rows(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


@dataclass
class Question:
    qid: str
    family: str
    at: int                    # the case frame after which it is asked
    frames: list[int]          # the case frames it rests on


@dataclass
class Case:
    id: str
    steps: list[dict]          # one a frame, in order, as the benchmark gives the feed one: k, clock (as its header shows it), pose and camera
                               # (the step's own), and jpg (the release's file)
    camera: dict               # public/camera.json, which the `start` message carries
    robot: dict                # robot.json, which it carries too
    questions: list[Question]


def clock(start: str, t: float, t0: float) -> str:
    """The case's clock at script time T as the benchmark delivers it: the case's start plus the time since the window's first frame,
    to the tenth, half up (`YYYY-MM-DDTHH:MM:SS.s`)."""
    tenths = math.floor((t - t0) * 10 + 0.5)
    at = datetime.fromisoformat(start) + timedelta(milliseconds=100 * tenths)
    return f"{at:%Y-%m-%dT%H:%M:%S}.{at.microsecond // 100_000}"


def load(case_id: str, data: Path = DATA) -> Case:
    private = data / "private" / case_id
    meta = json.loads((private / "case.json").read_text(encoding="utf-8"))
    k0, k1, script = meta["k0"], meta["k1"], meta["script"]
    sensors = data / "scripts" / script / "sensors"
    keyframes = json.loads((data / "private" / script / "timeline.json").read_text(encoding="utf-8"))["ego"]["keyframes"]
    steps = []
    for row in _rows(sensors / "pose.jsonl"):
        if k0 <= row["k"] < k1:
            steps.append({"k": row["k"] - k0, "clock": clock(meta["start_clock"], keyframes[row["k"]]["t"], meta["t0"]),
                          "jpg": sensors / "rgb" / f"{row['k']:06d}.jpg", "pose": {key: row["pose"][key] for key in ("pos", "yaw_deg")},
                          "camera": row["camera"]})
    if [s["k"] for s in steps] != list(range(k1 - k0)):
        raise ValueError(f"{case_id}: the pose rows do not hold the window's frames {k0}..{k1 - 1}")
    asked = {q["qid"]: q for q in _rows(private / "questions.jsonl")}
    questions = []
    for gold in _rows(private / "gold.jsonl"):
        if not gold.get("evidence_k") or gold.get("slice") == "unknown":
            continue
        ask = asked[gold["qid"]]
        frames = sorted({k - k0 for k in gold["evidence_k"]})
        if frames[0] < 0 or frames[-1] >= len(steps):
            raise ValueError(f"{case_id} {gold['qid']}: evidence outside the case's frames {frames}")
        at = ask["decision_k"] - k0 if ask.get("when") == "during" and ask.get("decision_k") is not None else len(steps) - 1
        questions.append(Question(gold["qid"], gold["family"], max(at, frames[-1]), frames))
    return Case(case_id, steps, json.loads((sensors / "camera.json").read_text(encoding="utf-8")),
                json.loads((data / "scripts" / script / "robot.json").read_text(encoding="utf-8")), questions)


class Feed:
    """The frames feed as the benchmark runs it with the loci arm's SPEC (codex_memory.py's `Sense`): a process, a JSON line in and one back."""

    def __init__(self, frames: Path, place: Path):
        self.proc = subprocess.Popen([sys.executable, str(FEED), str(frames), "--record", str(place)], stdin=subprocess.PIPE, stdout=subprocess.PIPE)

    def send(self, message: dict) -> None:
        self.proc.stdin.write(json.dumps(message).encode("ascii") + b"\n")
        self.proc.stdin.flush()
        if json.loads(self.proc.stdout.readline()) != {}:
            raise RuntimeError("the feed answered something other than {}")

    def close(self) -> None:
        self.proc.stdin.close()
        self.proc.wait(timeout=30)
        self.proc.stdout.close()


async def replay(case: Case, state: Path) -> tuple[list[Need], list[Need]]:
    """Play CASE's frames through the feed into the loci arm's place (recorded by the loop) and the folder the real tape server reads (the tape
    arm), answering each question's lookups when it is asked through the agent's real `loci serve --recorded` and the real tape server.
    Returns the loci arm's needs and the tape arm's."""
    frames = state / "loci-frames"
    tape_argv = [sys.executable, "-m", "loci_bench.tape", "serve", str(state / "tape"), "--frames", str(frames)]
    served: dict[str, bytes] = {}
    needs = {arm: [Need(q.qid, q.family, [(f"k{k}.jpg", case.steps[k]["clock"]) for k in q.frames]) for q in case.questions] for arm in ("loci", "tape")}
    due: dict[int, list[int]] = {}
    for index, question in enumerate(case.questions):
        due.setdefault(question.at, []).append(index)
    feed, caches = Feed(frames, state / "loci"), {"loci": {}, "tape": {}}
    try:
        feed.send({"start": {"camera": case.camera, "robot": case.robot}})              # the feed's loop makes the place; the agent's server opens it after
        async with connect(serve_argv(state / "loci", recorded=True)) as loci, connect(tape_argv) as tape:
            inbox = state / "inbox"
            inbox.mkdir()
            for step in case.steps:
                k, name = step["k"], f"k{step['k']}.jpg"
                served[name] = step["jpg"].read_bytes()
                shown = inbox / f"{k:06d}.jpg"                       # the benchmark's own file for the length of one message
                shown.write_bytes(served[name])
                feed.send({"observe": {"camera": case.camera, "steps": [{"k": k, "clock": step["clock"], "rgb": str(shown), "pose": step["pose"],
                                                                         "camera": step["camera"]}]}})
                shown.unlink()
                for index in due.get(k, []):
                    for label, time in needs["loci"][index].frames:
                        needs["loci"][index].found[label] = await through_loci(loci, label, time, served, caches["loci"])
                        needs["tape"][index].found[label] = await through_tape(tape, label, time, served, caches["tape"])
    finally:
        feed.close()
    return needs["loci"], needs["tape"]


def check(case_id: str, state: Path) -> tuple[list[Need], list[Need]]:
    state.mkdir(parents=True, exist_ok=True)
    return run(replay(load(case_id), state))


def main(argv: list[str]) -> int:
    import tempfile
    cases, together = argv or list(CASES), {"loci": [], "tape": []}
    for case in cases:
        with tempfile.TemporaryDirectory(prefix="stb-families-") as folder:
            loci, tape = check(case, Path(folder))
        together["loci"] += loci
        together["tape"] += tape
        print(table(f"{case}: loci (recall looks, then view)", tally(loci)))
        print(table(f"{case}: tape (frames)", tally(tape)))
    print(table("all cases: loci (recall looks, then view)", tally(together["loci"])))
    print(table("all cases: tape (frames)", tally(together["tape"])))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
