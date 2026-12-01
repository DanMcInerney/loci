"""SpatiotemporalBench's frames feed (benchmarks/stbench/frames_feed.py), driven as the benchmark drives a `sense` process: one JSON line in,
one JSON line out for each message of the stream (codex_memory.py's `Sense`). Its contract is the one the arms stand on: after every
message the frames folder holds exactly the frames the model has been served so far, each under its header's label."""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

from loci_bench import frame_log

FEED = Path(__file__).resolve().parents[1] / "stbench" / "frames_feed.py"
CLOCKS = ["2026-12-14T09:40:00.0", "2026-12-14T09:40:01.5", "2026-12-14T09:40:03.0"]
CAMERA = {"hfov_deg": 80.0}


class Feed:
    """The feed as the benchmark runs it: a process, a line out and a line back."""

    def __init__(self, frames: Path):
        self.proc = subprocess.Popen([sys.executable, str(FEED), str(frames)], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                     stderr=subprocess.PIPE)

    def send(self, message: dict) -> dict:
        self.proc.stdin.write(json.dumps(message).encode("ascii") + b"\n")
        self.proc.stdin.flush()
        return json.loads(self.proc.stdout.readline())

    def finish(self) -> tuple[int, str]:
        """Close its input and return (exit code, stderr)."""
        self.proc.stdin.close()
        code = self.proc.wait(timeout=30)
        error = self.proc.stderr.read().decode("utf-8")
        self.proc.stdout.close()
        self.proc.stderr.close()
        return code, error


def image(tmp_path: Path, k: int, suffix: str = ".jpg") -> tuple[Path, bytes]:
    """The frame as the benchmark puts it in its own file for the length of one message: a name of its own, not the label."""
    data = bytes([k, 255 - k]) * 40 + suffix.encode()
    path = tmp_path / "inbox" / f"{k:06d}{suffix}"
    path.parent.mkdir(exist_ok=True)
    path.write_bytes(data)
    return path, data


def observe(k: int, rgb: Path) -> dict:
    return {"observe": {"camera": CAMERA, "steps": [{"k": k, "clock": CLOCKS[k], "rgb": str(rgb), "pose": {"pos": [0, 0, 0], "yaw_deg": 0.0}}]}}


def test_the_folder_holds_exactly_the_frames_served_so_far_under_their_headers_labels(tmp_path):
    # Contract: each `observe` is answered `{}` once its frame is in the folder as k<k>.<ext> with the header's clock in the index; the
    # next frame is not there before its own message; `start` and `task` answer `{}` and add nothing. Regression caught: a feed that
    # copied ahead (the runner reads one message ahead), named a file by the inbox's number, or answered before the copy.
    frames = tmp_path / "state" / "loci-frames"
    feed = Feed(frames)
    try:
        assert feed.send({"start": {"camera": CAMERA, "robot": {}}}) == {} and frames.is_dir() and not list(frames.iterdir())
        assert feed.send({"task": {"index": 0, "clock": CLOCKS[0], "gap_s": 0.0, "brief": "go"}}) == {} and not list(frames.iterdir())
        served = []
        for k in range(3):
            path, data = image(tmp_path, k)
            assert feed.send(observe(k, path)) == {}
            path.unlink()                                                  # the benchmark deletes its file when the message is handled
            served.append((f"k{k}.jpg", data))
            assert sorted(p.name for p in frames.iterdir()) == sorted(name for name, _ in served)
            assert all((frames / name).read_bytes() == data for name, data in served)
    finally:
        assert feed.finish()[0] == 0
    assert frame_log.read(frames) == [{"label": f"k{k}", "file": f"k{k}.jpg", "time": CLOCKS[k]} for k in range(3)]


def test_a_frame_keeps_its_own_extension(tmp_path):
    frames = tmp_path / "frames"
    feed = Feed(frames)
    path, data = image(tmp_path, 1, ".png")
    feed.send({"start": {}})
    assert feed.send(observe(1, path)) == {} and (frames / "k1.png").read_bytes() == data
    assert feed.finish()[0] == 0
    assert frame_log.read(frames)[0]["file"] == "k1.png"


@pytest.mark.parametrize("message, why", [
    ({"record": {"seen": []}}, "no message 'record'"),
    ({"observe": {"camera": CAMERA, "steps": [{"k": 0, "clock": CLOCKS[0], "rgb": "no-such-file.jpg"}]}}, "no-such-file"),
])
def test_what_it_cannot_do_ends_it_loudly_so_a_missing_frame_is_never_a_silent_hole(tmp_path, message, why):
    # Contract: a message it does not know (a SPEC with `carry`) or an image it cannot copy ends the process with the cause on stderr,
    # which the benchmark journals as the transport failure `memory` and ends the case with. Regression caught: a feed that answered `{}`
    # and went on, leaving an arm to look for a frame that was never kept.
    feed = Feed(tmp_path / "frames")
    feed.send({"start": {}})
    feed.proc.stdin.write(json.dumps(message).encode("ascii") + b"\n")
    feed.proc.stdin.flush()
    assert feed.proc.stdout.readline() == b""                              # no reply: it ended
    code, error = feed.finish()
    assert code != 0 and why in error


def test_a_case_starts_with_no_frames(tmp_path):
    # Contract: `start` finds the folder empty or absent. Regression caught: an earlier case's frames left in the folder, which a later
    # case's arm would then open as its own past.
    frames = tmp_path / "frames"
    frames.mkdir()
    (frames / "k0.jpg").write_bytes(b"left over")
    feed = Feed(frames)
    feed.proc.stdin.write(json.dumps({"start": {}}).encode("ascii") + b"\n")
    feed.proc.stdin.flush()
    assert feed.proc.stdout.readline() == b""
    code, error = feed.finish()
    assert code != 0 and "not empty" in error
