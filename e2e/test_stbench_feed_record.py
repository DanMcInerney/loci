"""The frames feed's record mode against a real `loci serve` (AFTER-THE-KILL-RULE.md §10.2; benchmarks/stbench/frames_feed.py): started with
`--record PLACE` it is the loop that records each look, in a place of its own making, before it answers. Driven as the benchmark drives a
`sense` process (one JSON line in, one back), on the metadata a case's messages hold, with no benchmark checkout and no model.

    uv run --group e2e --group dev pytest e2e/test_stbench_feed_record.py -q -n 4        # a few seconds a test: each starts loci serve
"""
from __future__ import annotations

import json
import sqlite3
import subprocess
import sys
from datetime import UTC, datetime
from pathlib import Path

import pytest

FEED = Path(__file__).resolve().parents[1] / "benchmarks" / "stbench" / "frames_feed.py"
# a 640 x 480 camera with a 90 degree horizontal field of view (fx = 320), so its vertical one is 2 atan(240 / 320) = 73.74 degrees
CAMERA = {"width": 640, "height": 480, "fx": 320.0, "fy": 320.0, "cx": 320.0, "cy": 240.0, "hfov_deg": 90.0}
ROBOT = {"body": {"shape": "disc", "length_m": 1.0, "width_m": 1.0, "height_m": 0.3},
         "camera": {"width": 640, "height": 480, "hfov_deg": 90.0, "mount_m": [0.1, 0.0, 0.5], "pitch_deg": -10.0}}
CLOCKS = ["2026-12-14T09:40:00.0", "2026-12-14T09:40:01.5", "2026-12-14T09:40:03.0"]
POSES = [([1.0, 2.0, 0.5], 10.0), ([1.5, 2.0, 0.5], 20.0), ([2.0, 2.5, 0.75], 30.0)]
PITCHES = [-10.0, -35.0, -10.0]            # the second frame's camera points elsewhere than the setup says


def feed(frames: Path, place: Path) -> subprocess.Popen:
    return subprocess.Popen([sys.executable, str(FEED), str(frames), "--record", str(place)], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                            stderr=subprocess.PIPE)


def send(proc: subprocess.Popen, message: dict) -> dict | None:
    """The reply line parsed, None when the feed ended without one."""
    proc.stdin.write(json.dumps(message).encode("ascii") + b"\n")
    proc.stdin.flush()
    line = proc.stdout.readline()
    return json.loads(line) if line.strip() else None


def observe(tmp_path: Path, k: int, clock: str | None = None) -> dict:
    """The `observe` message of frame K as the benchmark writes it: the image is a file of its own for the length of one message."""
    image = tmp_path / "inbox" / f"{k:06d}.jpg"
    image.parent.mkdir(exist_ok=True)
    image.write_bytes(bytes([k + 1]) * 64)
    (x, y, z), yaw = POSES[k]
    return {"observe": {"camera": CAMERA, "steps": [{"k": k, "clock": clock or CLOCKS[k], "rgb": str(image), "pose": {"pos": [x, y, z], "yaw_deg": yaw},
                                                     "camera": {"pos": [x, y, z + 0.5], "rot": [0, 0, 0, 1], "pitch_deg": PITCHES[k]}}]}}


def ledger(place: Path, query: str) -> list[tuple]:
    db = sqlite3.connect(f"file:{(place / 'ledger.sqlite').as_posix()}?mode=ro", uri=True)
    try:
        return db.execute(query).fetchall()
    finally:
        db.close()


def test_the_feed_makes_the_place_states_the_robot_once_and_has_recorded_each_look_by_the_time_it_answers(tmp_path):
    # Contract: `start` makes the place and states `setup` once from the start message (the body's footprint, the camera's fields of view from
    # its intrinsics, its mount on the base), answering `{}`; each `observe` is answered only after its look is in the place, written by the
    # loop (`producer` loop), with the frame's file, the header's clock (read as UTC) and the base's pose; a frame whose pitch is not the
    # setup's carries a mount override of that pitch, the others none. Regression caught: a record made after the reply (the model would
    # hold a frame loci does not yet), a setup stated again or not at all, a look under the agent's name, a pose or clock that is not the header's.
    place, frames = tmp_path / "state" / "loci", tmp_path / "state" / "loci-frames"
    proc = feed(frames, place)
    try:
        assert send(proc, {"start": {"camera": CAMERA, "robot": ROBOT}}) == {}
        assert (place / "place.json").is_file()
        [(setup,)] = ledger(place, "SELECT value FROM claims WHERE attribute = 'loci.setup'")
        assert json.loads(setup) == {"body": {"r": 0.5, "h": 0.3}, "sensors": {"camera": {
            "hfov_deg": 90.0, "vfov_deg": 73.74, "mount": {"x": 0.1, "y": 0.0, "z": 0.5, "pitch_deg": -10.0}}}}
        assert send(proc, {"task": {"index": 0, "clock": CLOCKS[0], "gap_s": 0.0, "brief": "go"}}) == {}
        for k in range(3):
            assert send(proc, observe(tmp_path, k)) == {}
            looks = ledger(place, "SELECT looks.t, looks.files, runs.producer FROM looks JOIN runs ON runs.id = looks.id ORDER BY looks.rowid")
            assert len(looks) == k + 1, "the reply came before the look was in the place"
            t, files, producer = looks[-1]
            assert producer == "loop" and [f["name"] for f in json.loads(files)] == [f"k{k}.jpg"]
            assert datetime.fromisoformat(t) == datetime.fromisoformat(CLOCKS[k]).replace(tzinfo=UTC)
    finally:
        proc.stdin.close()
        assert proc.wait(timeout=60) == 0, proc.stderr.read().decode("utf-8")
        proc.stdout.close()
        proc.stderr.close()
    poses = [json.loads(value) for (value,) in ledger(place, "SELECT value FROM claims WHERE attribute = 'loci.pose' ORDER BY rowid")]
    assert [(p["x"], p["y"], p["z"], p["yaw_deg"]) for p in poses] == [(*pos, yaw) for pos, yaw in POSES]
    assert len(ledger(place, "SELECT 1 FROM claims WHERE attribute = 'loci.setup'")) == 1
    assert [json.loads(v) for (v,) in ledger(place, "SELECT value FROM claims WHERE attribute = 'loci.mounts'")] == [{"camera": {"pitch_deg": -35.0}}]
    assert {producer for (producer,) in ledger(place, "SELECT producer FROM runs")} == {"loop"}
    assert sorted(p.name for p in frames.iterdir()) == ["k0.jpg", "k1.jpg", "k2.jpg"]       # the frames are still kept where tape would read them


def test_a_record_loci_refuses_ends_the_feed_with_locis_own_message_and_no_reply(tmp_path):
    # Contract: a look loci refuses (here a clock it cannot read) is a hole in the memory the benchmark must not paper over: the feed answers
    # nothing, exits non-zero and names loci's own error on stderr, which the benchmark journals as the transport failure `memory`.
    # Regression caught: a feed that swallowed the refusal and answered `{}`.
    proc = feed(tmp_path / "frames", tmp_path / "loci")
    try:
        assert send(proc, {"start": {"camera": CAMERA, "robot": ROBOT}}) == {}
        assert send(proc, observe(tmp_path, 0, clock="not a time")) is None
    finally:
        proc.stdin.close()
        code = proc.wait(timeout=60)
        error = proc.stderr.read().decode("utf-8")
        proc.stdout.close()
        proc.stderr.close()
    assert code != 0 and "memory_refused" in error and "invalid_time" in error


@pytest.mark.parametrize("start", [{}, {"camera": CAMERA}])
def test_a_start_without_a_robot_states_what_it_can_and_a_look_never_overrides_a_camera_nobody_stated(tmp_path, start):
    # Contract: the setup is arithmetic on what the start message holds. With no camera there is no sensor to name, so no frame carries a
    # mount override (loci would refuse the unknown sensor and end the case); with a camera and no robot description the sensor has fields of
    # view and no mount, and every frame's own pitch is its override. Regression caught: a mount override naming a sensor that was never stated.
    place = tmp_path / "loci"
    proc = feed(tmp_path / "frames", place)
    try:
        assert send(proc, {"start": start}) == {}
        assert send(proc, observe(tmp_path, 0)) == {}
    finally:
        proc.stdin.close()
        assert proc.wait(timeout=60) == 0, proc.stderr.read().decode("utf-8")
        proc.stdout.close()
        proc.stderr.close()
    setups = [json.loads(v) for (v,) in ledger(place, "SELECT value FROM claims WHERE attribute = 'loci.setup'")]
    mounts = [json.loads(v) for (v,) in ledger(place, "SELECT value FROM claims WHERE attribute = 'loci.mounts'")]
    if "camera" in start:
        assert setups == [{"sensors": {"camera": {"hfov_deg": 90.0, "vfov_deg": 73.74}}}] and mounts == [{"camera": {"pitch_deg": PITCHES[0]}}]
    else:
        assert setups == [] and mounts == []


def test_a_rectangular_body_is_stated_with_its_length_along_the_heading_and_its_width_across(tmp_path):
    # Contract: loci's footprint `w` runs along the body's heading and `d` across it (the setup's body is {w, d, h}); robot.json's `length_m` is
    # the extent along the heading and `width_m` across. A 2.0 m long, 0.8 m wide, 0.5 m tall robot is {w: 2.0, d: 0.8, h: 0.5}. Regression
    # caught: the two swapped, which draws a long robot across its own heading in every cone and the explorer.
    place = tmp_path / "loci"
    robot = {**ROBOT, "body": {"shape": "rect", "length_m": 2.0, "width_m": 0.8, "height_m": 0.5}}
    proc = feed(tmp_path / "frames", place)
    try:
        assert send(proc, {"start": {"camera": CAMERA, "robot": robot}}) == {}
    finally:
        proc.stdin.close()
        assert proc.wait(timeout=60) == 0, proc.stderr.read().decode("utf-8")
        proc.stdout.close()
        proc.stderr.close()
    [(setup,)] = ledger(place, "SELECT value FROM claims WHERE attribute = 'loci.setup'")
    assert json.loads(setup)["body"] == {"w": 2.0, "d": 0.8, "h": 0.5}
