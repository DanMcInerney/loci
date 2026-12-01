"""The loop's connection to its own `loci serve` (loop_record.py; AFTER-THE-KILL-RULE.md §10.2): a synchronous client that sends one `remember`
at a time and never lets a refusal pass quietly, and the arithmetic on a camera's intrinsics that states its fields of view. The recorder runs
here against the fake loci's loop role over stdio (benchmarks/tests/fake_loci.py); against the real server it is e2e/test_stbench_feed_record.py's
and the field and VSI loops'."""
from __future__ import annotations

import json
import sqlite3
from pathlib import Path

import fake_loci
import pytest

from loci_bench import loop_record
from loci_bench.errors import BenchError


def loop(tmp_path: Path) -> tuple[loop_record.Recorder, Path]:
    """A recorder on the fake loci's loop role over a place and a files folder holding one frame, and the place."""
    frames = tmp_path / "frames"
    frames.mkdir()
    (frames / "k0.jpg").write_bytes(b"\xff\xd8 a frame")
    return loop_record.Recorder(fake_loci.argv(tmp_path / "place", frames, producer="loop")), tmp_path / "place"


def told(place: Path) -> list[dict]:
    return [json.loads(line) for line in (place / "calls.jsonl").read_text(encoding="utf-8").splitlines()]


def test_a_call_reaches_the_server_exactly_as_it_was_said_and_the_reply_comes_back(tmp_path):
    # Contract: `remember` sends the call it is given, whole and unchanged, over the one connection, waits for the server's reply and
    # returns its text; the server is the loop's (`--producer loop`). Regression caught: a call reshaped on the way (a field dropped or
    # renamed), a reply read before it came, a connection per call.
    recorder, place = loop(tmp_path)
    call = {"files": ["k0.jpg"], "time": "2026-12-14T09:41:05.3", "pose": {"x": 1.0, "y": 2.0, "z": 0.5, "yaw_deg": 90.0}}
    with recorder:
        setup = recorder.remember({"setup": {"sensors": {"camera": {"hfov_deg": 90.0}}}})
        text = recorder.remember(call)
    assert setup == "Setup kept." and text.startswith("r-loop-") and "k0.jpg" in text
    assert [(c["producer"], c["arguments"], c["refused"]) for c in told(place)] == [
        ("loop", {"setup": {"sensors": {"camera": {"hfov_deg": 90.0}}}}, False), ("loop", call, False)]


def test_a_call_the_server_refuses_is_an_error_that_says_what_it_refused(tmp_path):
    # Contract: a refusal is a BenchError `memory_refused` whose message holds loci's own error, so the feed and the session can end the
    # run saying why. Regression caught: a refusal returned as if it were a reply (a look silently missing from the memory).
    recorder, _ = loop(tmp_path)
    with recorder, pytest.raises(BenchError) as raised:
        recorder.remember({"files": ["k9.jpg"], "time": "2026-12-14T09:41:05.3"})
    assert raised.value.code == "memory_refused" and "not_found" in raised.value.message and "k9.jpg" in raised.value.message


def test_a_server_that_cannot_start_is_unreachable_and_a_closed_recorder_records_nothing(tmp_path):
    # Contract: a loop whose server does not start fails at `open` with `memory_unreachable` naming the command; after `close` (which may
    # be called twice) a `remember` is the same error, not a hang. Regression caught: a recorder that blocks forever on a dead server.
    dead = loop_record.Recorder([str(tmp_path / "no-such-loci"), "serve"])
    with pytest.raises(BenchError) as raised:
        dead.open()
    assert raised.value.code == "memory_unreachable" and "no-such-loci" in raised.value.where
    recorder, _ = loop(tmp_path)
    recorder.open()
    recorder.close()
    recorder.close()
    with pytest.raises(BenchError) as closed:
        recorder.remember({"note": "late"})
    assert closed.value.code == "memory_unreachable"


def test_the_loops_server_is_loci_in_the_loop_role_over_the_place_and_the_files_folder(tmp_path):
    # Contract (AFTER-THE-KILL-RULE §10.1): the server `serve_argv` names is the real `loci serve` in the loop's role: it makes the place when
    # missing, reads the looks' files from the files folder and keeps each by content, and everything written through it is attributed to the
    # producer `loop` (the agent's server on the same place says `agent`). Regression caught: a loop that writes as the agent, one that cannot read
    # its folder, one that does not make the place.
    frames = tmp_path / "frames"
    frames.mkdir()
    (frames / "k0.jpg").write_bytes(b"\xff\xd8 a frame")
    with loop_record.Recorder(loop_record.serve_argv(tmp_path / "place", frames)) as loop:
        loop.remember({"files": ["k0.jpg"], "time": "2026-12-14T09:41:05.3Z"})
    db = sqlite3.connect(f"file:{(tmp_path / 'place' / 'ledger.sqlite').as_posix()}?mode=ro", uri=True)
    try:
        assert db.execute("SELECT DISTINCT producer FROM runs").fetchall() == [("loop",)]
        assert db.execute("SELECT name, size FROM evidence").fetchall() == [("k0.jpg", 10)]
        assert [json.loads(files)[0]["name"] for (files,) in db.execute("SELECT files FROM looks")] == ["k0.jpg"]
    finally:
        db.close()


@pytest.mark.parametrize("camera, expected", [
    ({"width": 640, "height": 480, "fx": 320.0, "fy": 320.0}, {"hfov_deg": 90.0, "vfov_deg": 73.74}),       # 2 atan(1), 2 atan(240 / 320)
    ({"width": 1920, "height": 1080, "fx": 960.0, "fy": 960.0}, {"hfov_deg": 90.0, "vfov_deg": 58.72}),     # 2 atan(540 / 960)
    ({"width": 640, "height": 480, "fx": 640.0, "fy": 240.0}, {"hfov_deg": 53.13, "vfov_deg": 90.0}),       # fx and fy differ: each axis its own
    ({"width": 640, "height": 480, "fx": 320.0, "fy": 320.0, "cx": 320.0, "hfov_deg": 70.0}, {"hfov_deg": 90.0, "vfov_deg": 73.74}),   # intrinsics rule
])
def test_the_fields_of_view_are_arithmetic_on_the_intrinsics(camera, expected):
    # Contract: hfov = 2 atan(width / 2fx), vfov = 2 atan(height / 2fy), to the hundredth of a degree: what the loop states of its camera
    # (never pixels). Regression caught: a field of view taken from the width alone, or fx used for the vertical axis.
    assert loop_record.fov(camera) == expected


@pytest.mark.parametrize("camera", [None, {}, {"width": 640, "height": 480}, {"width": 640, "height": 480, "fx": 0.0, "fy": 320.0},
                                    {"width": 640, "height": 480, "fx": True, "fy": 320.0}, {"width": -1, "height": 480, "fx": 1.0, "fy": 1.0}])
def test_a_camera_without_usable_intrinsics_states_no_field_of_view(camera):
    # Contract: nothing is guessed. A pose-free source's camera ({}), or intrinsics that are missing, zero, negative or not numbers, give {}
    # and the loop states no sensor. Regression caught: a made-up field of view, or a division by zero.
    assert loop_record.fov(camera) == {}
