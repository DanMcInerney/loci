"""`loci view` and the brief's map line, through the real processes (a few seconds): the CLI's `view` writes the images of a look and of the map
as the MCP server sends them (byte for byte) and prints the same text; without `--out` it says nothing was written; an error is JSON on stderr
with exit 2; and the brief over MCP names the map when something is placed in `map` at its time and only then.

Each test reads one scenario played once per worker (`@cache`). Nothing here skips or calls a model."""
from __future__ import annotations

import atexit
import base64
import json
import shutil
import subprocess
import sys
import tempfile
from functools import cache
from pathlib import Path

import pytest
from loci_stdio import connect, run, serve_argv

pytestmark = pytest.mark.xdist_group("view-cli")

AS_OF = "2026-12-14T09:10:00Z"
BEFORE = "2026-12-14T08:00:00Z"
MAP_LINE = "Map: view map=true draws it from above and two sides."
PNG = base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNkYPhfDwAChwGA60e6kgAAAABJRU5ErkJggg==")
_ROOTS: list[Path] = []
atexit.register(lambda: [shutil.rmtree(root, ignore_errors=True) for root in _ROOTS])


def at(ahead: float, left: float = 0.0) -> dict:
    return {"ahead_m": ahead, "left_m": left, "sigma_m": 0.1}


def loci_cli(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, "-m", "loci.cli", *args], capture_output=True, text=True, encoding="utf-8", check=False,
                          stdin=subprocess.DEVNULL, timeout=120)


def error_of(done: subprocess.CompletedProcess) -> dict:
    return json.loads(done.stderr.strip().splitlines()[-1])


@cache
def scenario() -> dict:
    root = Path(tempfile.mkdtemp(prefix="loci-view-cli-"))
    _ROOTS.append(root)
    place, files, out = root / "place", root / "files", root / "out"
    files.mkdir()
    (files / "k0.png").write_bytes(PNG)
    t: dict = {"place": place, "out": out}

    async def play() -> None:
        async with connect(serve_argv(place, files)) as s:
            look = await s.call("remember", {
                "files": ["k0.png"], "time": "2026-12-14T09:00:00Z", "pose": {"x": 0.0, "y": 0.0, "yaw_deg": 0.0, "sigma_m": 0.05},
                "setup": {"sensors": {"front": {"hfov_deg": 90, "vfov_deg": 60, "range_m": 8}}},
                "seen": [{"id": "new", "kind": "mug", "at": at(1.0)}, {"id": "new", "kind": "lamp", "at": at(2.0, 1.0)}], "detail": True})
            assert look.error is None, look.error
            t["look"] = look.data["look"]
            t["mcp_look"] = await s.call("view", {"look": "k0.png", "detail": True})
            t["mcp_map"] = await s.call("view", {"map": True, "as_of": AS_OF})
            t["brief"] = await s.call("recall", {"brief": True, "as_of": AS_OF, "detail": True})
            t["brief_before"] = await s.call("recall", {"brief": True, "as_of": BEFORE, "detail": True})
        # a place with nothing in it; a place holding only a note (its look is the origin, at map (0, 0)); and a place whose only look stands in
        # another frame ("site", as a loop's odometry frame would), so what it saw lies there: the picture draws that frame
        async with connect(serve_argv(root / "empty")) as s:
            t["brief_empty"] = await s.call("recall", {"brief": True, "detail": True})
        async with connect(serve_argv(root / "note")) as s:
            await s.call("remember", {"note": "the door is open"})
            t["brief_note"] = await s.call("recall", {"brief": True, "detail": True})
        async with connect(serve_argv(root / "site")) as s:
            site = await s.call("remember", {"time": "2026-12-14T09:00:00Z", "pose": {"x": 1.0, "y": 2.0, "yaw_deg": 0.0, "frame": "site"},
                                             "seen": [{"id": "new", "kind": "mug", "at": at(1.0)}]})
            assert site.error is None, site.error
            t["brief_other_frame"] = await s.call("recall", {"brief": True, "detail": True})
            t["map_other_frame"] = await s.call("view", {"map": True, "detail": True})
            await s.call("remember", {"time": "2026-12-14T09:05:00Z", "seen": [{"id": "new", "kind": "door", "at": {"x": 4.0, "y": 1.0, "sigma_m": 0.1}}]})
            t["brief_thing_in_map"] = await s.call("recall", {"brief": True, "detail": True})

    run(play())
    p = str(place)
    t["look_cli"] = loci_cli("view", p, '{"look": "k0.png"}', "--out", str(out / "look"))
    t["look_json"] = loci_cli("view", p, '{"look": "k0.png"}', "--out", str(out / "json"), "--json")
    t["bare"] = loci_cli("view", p, json.dumps({"look": t["look"]}))
    t["map_cli"] = loci_cli("view", p, json.dumps({"map": True, "as_of": AS_OF}), "--out", str(out / "map"))
    t["empty"] = loci_cli("view", p, "{}")
    t["both"] = loci_cli("view", p, json.dumps({"look": t["look"], "map": True}), "--out", str(out / "both"))
    return t


def test_view_writes_the_look_file_as_stored_and_prints_what_mcp_prints():
    # Contract (LMM-PLAN §2.6): `loci view PLACE '{"look": ...}' --out DIR` writes the look's image under its file name, byte for byte what
    # was stored and what MCP sends, prints the reply's text and says `Wrote DIR/NAME (N bytes).`.
    t = scenario()
    done, mcp = t["look_cli"], t["mcp_look"]
    assert done.returncode == 0, done.stderr
    written = t["out"] / "look" / "k0.png"
    assert written.read_bytes() == PNG == mcp.images[0][1] and mcp.images[0][0] == "image/png"
    assert done.stdout == f"{mcp.text}\nWrote {written.as_posix()} ({len(PNG)} bytes).\n"
    assert sorted(path.name for path in (t["out"] / "look").iterdir()) == ["k0.png"], "only the look's image is written"


def test_view_json_prints_the_replys_data_alone_on_stdout_and_the_written_line_on_stderr():
    # Contract (LMM-PLAN §2.6): `--json` prints the reply's data; a program reading stdout must find only that, so the written line is stderr's.
    t = scenario()
    done = t["look_json"]
    assert done.returncode == 0, done.stderr
    assert json.loads(done.stdout) == t["mcp_look"].data
    assert done.stderr == f"Wrote {(t['out'] / 'json' / 'k0.png').as_posix()} ({len(PNG)} bytes).\n"
    assert (t["out"] / "json" / "k0.png").read_bytes() == PNG


def test_view_without_out_says_the_images_were_not_written_and_writes_nothing():
    # Contract (LMM-PLAN §2.6): with images and no `--out`, `N image(s) not written: give --out DIR.`
    t = scenario()
    done = t["bare"]
    assert done.returncode == 0, done.stderr
    assert done.stdout == f"{t['mcp_look'].text}\n1 image(s) not written: give --out DIR.\n"
    assert not (t["out"] / "k0.png").exists()


def test_view_errors_print_as_json_on_stderr_with_exit_2():
    # Contract (LMM-PLAN §2.1, §2.6): errors as every command. No form and two forms are `one_target` at `view`, and nothing is written.
    t = scenario()
    for name in ("empty", "both"):
        done = t[name]
        assert (done.returncode, done.stdout) == (2, ""), (name, done)
        error = error_of(done)
        assert error["error"] == "one_target" and error["where"] == "view" and error["allowed"], error
    assert not (t["out"] / "both").exists()


def test_view_map_writes_the_picture_mcp_sends_and_prints_its_text():
    # Contract (LMM-PLAN §2.6): `map.png` is byte-equal to MCP's image for the same place and arguments, and the text equals MCP's.
    t = scenario()
    mcp, done = t["mcp_map"], t["map_cli"]
    assert mcp.error is None, mcp.error
    assert done.returncode == 0, done.stderr
    assert len(mcp.images) == 1 and mcp.images[0][0] == "image/png" and mcp.images[0][1][:8] == b"\x89PNG\r\n\x1a\n"
    written = t["out"] / "map" / "map.png"
    assert written.read_bytes() == mcp.images[0][1]
    assert done.stdout == f"{mcp.text}\nWrote {written.as_posix()} ({len(written.read_bytes())} bytes).\n"


def test_the_brief_names_the_map_when_something_is_placed_in_it_at_its_time():
    # Contract (LMM-PLAN §2.5; FINDINGS 8 November): the brief's last line is `Map: ...` and `data.map` is true when a look has a body in a
    # world frame (`map`, or a frame its pose names) or a thing is placed in `map` at the brief's time; not for an empty place, not before the
    # first look. A note-only place has its origin look at map (0, 0), so it has the line.
    t = scenario()
    for name in ("brief", "brief_note", "brief_other_frame", "brief_thing_in_map"):
        reply = t[name]
        assert reply.error is None, reply.error
        assert reply.text.splitlines()[-1] == MAP_LINE and reply.data["map"] is True, (name, reply.text)
    for name in ("brief_before", "brief_empty"):
        reply = t[name]
        assert reply.error is None, reply.error
        assert "Map:" not in reply.text and "map" not in reply.data, (name, reply.text)


def test_a_robot_posed_in_a_frame_not_called_map_gets_its_map_drawn_in_that_frame():
    # Contract (docs/agents.md, view map; FINDINGS 8 November: field_bench's loop poses in `pose`, and every map call answered "Nothing is
    # placed in map"): the picture draws the world frame of its centre, here the frame the robot's only pose names, and the text names it.
    t = scenario()
    reply = t["map_other_frame"]
    assert reply.error is None, reply.error
    assert len(reply.images) == 1 and reply.data["frame"] == "site" and reply.data["image"]["media_type"] == "image/png"
    assert reply.text.startswith("Map in frame site as of "), reply.text
    assert [item["id"].split("-")[0] for item in reply.data["drawn"]] == ["mug"] and reply.data["unplaced"] == []
