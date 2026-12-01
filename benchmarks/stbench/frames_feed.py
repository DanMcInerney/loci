"""SpatiotemporalBench's frames feed: a `sense` process that keeps the frames the agent has been served in a folder, under the labels its
headers show (LEDGER-AND-MENTAL-MAP §7; TROUBLESHOOT-ROUND-2 §2 E), and with `--record` records each one in loci as a look
(AFTER-THE-KILL-RULE.md §10.2). An arm whose tools open the folder (the tape arm's `frames`) lets the agent look at an old frame again;
the `loci` arm's agent finds the same frames in the place the feed fed.

    python frames_feed.py FRAMES_DIR                  (the tape SPEC's `sense`: [python, this file, "{store}-frames"])
    python frames_feed.py FRAMES_DIR --record PLACE   (the loci SPEC's: [python, this file, "{store}-frames", "--record", "{store}"])

The benchmark writes one JSON line to its stdin for each message of the robot's stream and reads exactly one JSON line back
(codex_memory.py's `Sense`):

    {"start": {"camera", "robot"}}     the folder is made (it must not hold anything: a case starts with no frames)
    {"task": ...}      nothing
    {"observe": {"camera", "steps": [STEP]}}     exactly one step: its image is copied to FRAMES_DIR/k<k>.<ext> and its line, {label, file,
                       time}, is appended to the folder's index (loci_bench.frame_log), in that order

and every reply is `{}`. Nothing it says reaches the model (the SPEC has no `carry`). The benchmark writes `observe` as the frame is
served, never before, so the folder holds exactly the frames the model has been shown. `<k>` is the number in the header
`[k12 2026-12-14T09:41:05.3]` and `<ext>` the image's own. Anything else it is sent, or an image it cannot copy, ends it with a message on
stderr and a non-zero exit: the benchmark journals that as the transport failure `memory` and ends the case, so a frame that is missing is
never a silent hole in an arm's folder.

With `--record PLACE` the feed is the loop of §10: at `start` it starts its own `loci serve PLACE --files FRAMES_DIR --producer loop` (the
place is made there, before Codex or Claude starts the agent's server on it) and states `setup` once from the start message, and at each
`observe`, after the copy, calls `remember {files: ["k<k>.<ext>"], time: <the header's clock>, pose: {x, y, z, yaw_deg}}` and answers `{}`
only when the call has returned: the look exists when the model has its frame and never before. The camera's own mount is a look's `mounts`
when the frame's pitch is not the one the setup states (a gimbal). A call loci refuses ends the feed like any failure, with loci's message.
All of it is arithmetic on the metadata the benchmark gives the feed, never on pixels. Standard library and `loci_bench` (`mcp` with
`--record`)."""
from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path

from loci_bench import frame_log, loop_record
from loci_bench.errors import BenchError

PITCH_TOLERANCE_DEG = 1e-6


def label(step: dict) -> str:
    """The label a step's header shows for its frame (`[k12 ...]`)."""
    return f"k{step['k']}"


def setup_of(start: dict) -> dict:
    """What the loop states of the robot once, from the `start` message: the body's footprint (robot.json's `body`: a disc's radius or a
    rectangle's size), and the camera as a sensor, its fields of view from the intrinsics of camera.json and its mount on the base
    (robot.json's `camera.mount_m`, [forward, left, up] in metres, and the pitch it points at, up positive). {} when the message says none."""
    camera, robot = start.get("camera") or {}, start.get("robot") or {}
    out: dict = {}
    body = robot.get("body") or {}
    if body.get("shape") == "disc" and body.get("length_m"):
        out["body"] = {"r": body["length_m"] / 2, **({"h": body["height_m"]} if body.get("height_m") else {})}
    elif body.get("length_m") and body.get("width_m"):
        out["body"] = {"w": body["length_m"], "d": body["width_m"], **({"h": body["height_m"]} if body.get("height_m") else {})}      # loci's w runs along the heading
    if sensor := loop_record.fov(camera):
        mount = robot.get("camera") or {}
        if len(mount.get("mount_m") or []) == 3:
            x, y, z = mount["mount_m"]
            sensor["mount"] = {"x": x, "y": y, "z": z, **({"pitch_deg": mount["pitch_deg"]} if "pitch_deg" in mount else {})}
        out["sensors"] = {loop_record.SENSOR: sensor}
    return out


class Feed:
    """The folder, and with a PLACE the loop's record of what goes into it."""

    def __init__(self, frames: Path, place: Path | None = None):
        self.frames, self.place = frames, place
        self.loop: loop_record.Recorder | None = None
        self.sensor = False                            # whether the setup stated the camera: only then may a look override its mount
        self.pitch: float | None = None                # the pitch the setup's mount states, which a look's own pitch is held against

    def start(self, message: dict) -> None:
        self.frames.mkdir(parents=True, exist_ok=True)
        if any(self.frames.iterdir()) or frame_log.index_path(self.frames).exists():
            raise SystemExit(f"frames_feed: {self.frames} is not empty: a case starts with no frames")
        if self.place is None:
            return
        self.loop = loop_record.Recorder(loop_record.serve_argv(self.place, self.frames)).open()
        if setup := setup_of(message):
            self.loop.remember({"setup": setup})
            camera = (setup.get("sensors") or {}).get(loop_record.SENSOR)
            self.sensor, self.pitch = camera is not None, ((camera or {}).get("mount") or {}).get("pitch_deg")

    def observe(self, body: dict) -> None:
        (step,) = body["steps"]
        source = Path(step["rgb"])
        name = label(step) + source.suffix
        shutil.copyfile(source, self.frames / name)    # the frame first, its line after: the index never names a missing file
        frame_log.record(self.frames, label(step), name, step["clock"])
        if self.loop is not None:
            self.loop.remember(self.look(step, name))

    def look(self, step: dict, name: str) -> dict:
        """The loop's record of one frame: its file, the header's clock and the base's pose (its position and heading as the header shows
        them), and the camera's pitch when that is not the setup's."""
        x, y, z = step["pose"]["pos"]
        call: dict = {"files": [name], "time": step["clock"], "pose": {"x": x, "y": y, "z": z, "yaw_deg": step["pose"]["yaw_deg"]}}
        pitch = (step.get("camera") or {}).get("pitch_deg")
        if self.sensor and pitch is not None and (self.pitch is None or abs(pitch - self.pitch) > PITCH_TOLERANCE_DEG):
            call["mounts"] = {loop_record.SENSOR: {"pitch_deg": pitch}}
        return call

    def handle(self, message: dict) -> None:
        kind = next(iter(message), None)
        if kind == "start":
            self.start(message["start"])
        elif kind == "observe":
            self.observe(message["observe"])
        elif kind != "task":
            raise SystemExit(f"frames_feed: no message {kind!r}: this feed takes start, task and observe (and the SPEC has no carry)")

    def close(self) -> None:
        if self.loop is not None:
            self.loop.close()


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(prog="frames_feed.py", description=__doc__.splitlines()[0])
    parser.add_argument("frames", type=Path, help="the folder the frames are kept in")
    parser.add_argument("--record", type=Path, metavar="PLACE", help="record each frame in this loci place as a look (the loop's own loci serve)")
    args = parser.parse_args(argv)
    feed = Feed(args.frames, args.record)
    try:
        for line in sys.stdin:
            if line.strip():
                feed.handle(json.loads(line))
                print("{}", flush=True)
    except BenchError as error:
        print(f"frames_feed: {error}", file=sys.stderr)
        return 1
    finally:
        feed.close()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
