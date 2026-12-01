"""`loci explore` (LEDGER-AND-MENTAL-MAP.md §5): the read-only web server and its JSON API, over real places written through `Memory.remember`.

Every test builds its own place under tmp_path and serves it on a free port (port 0), so the tests run in parallel. The place is a small flat
(a sofa that never moves, a chair that moves between the second look and the third) written in the new schema: a setup, files, poses and
free space. Expected places, times and bytes are written out by hand from what the test said to the agent."""
from __future__ import annotations

import base64
import hashlib
import http.client
import json
import os
import re
import subprocess
import sys
import threading
import zlib
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path

import pytest

import loci
from loci import explore
from loci.errors import LociError

SETUP = {"body": {"r": 0.2, "h": 0.3}, "sensors": {"front": {"hfov_deg": 90, "vfov_deg": 60, "range_m": 6, "mount": {"z": 0.3}}}}
SOFA_AT = {"x": 3.0, "y": 0.5, "z": 0.4, "sigma_m": 0.1}
CHAIR_BEFORE, CHAIR_AFTER = {"x": 1.5, "y": 2.0, "sigma_m": 0.1}, {"x": 4.0, "y": 2.5, "sigma_m": 0.1}


def at(minute: int, second: int = 0) -> str:
    return f"2026-12-14T09:{minute:02d}:{second:02d}Z"


def png(colour: tuple[int, int, int]) -> bytes:
    """A 4 x 4 PNG of one colour, made by hand so the bytes the test expects are not the store's."""
    def chunk(kind: bytes, data: bytes) -> bytes:
        body = kind + data
        return len(data).to_bytes(4, "big") + body + (zlib.crc32(body) & 0xFFFFFFFF).to_bytes(4, "big")
    rows = b"".join(b"\x00" + bytes(colour) * 4 for _ in range(4))
    header = (4).to_bytes(4, "big") * 2 + bytes([8, 2, 0, 0, 0])
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header) + chunk(b"IDAT", zlib.compress(rows)) + chunk(b"IEND", b"")


FRAMES = {"k0.png": png((200, 40, 40)), "k1.png": png((40, 200, 40)), "k2.png": png((40, 40, 200))}


@dataclass
class Flat:
    place: Path
    files: Path
    sofa: str
    chair: str
    looks: list[str]                 # the three looks' ids, oldest first
    recorded: list[str]              # the record time each remember reported


@pytest.fixture
def flat(tmp_path: Path) -> Flat:
    """Three looks: the first states the setup and sees the sofa and the chair; the second moves the robot and states 2 m free; the
    third sees the chair 2.5 m from where it was."""
    files = tmp_path / "frames"
    files.mkdir()
    for name, data in FRAMES.items():
        (files / name).write_bytes(data)
    place = tmp_path / "flat"
    with loci.open(place, create=True, files=files) as memory:
        first = memory.remember({"files": ["k0.png"], "time": at(0), "setup": SETUP, "seen": [
            {"id": "new", "kind": "sofa", "dynamics": "fixed", "at": SOFA_AT, "size_m": {"w": 2.0, "d": 0.9, "h": 0.8}},
            {"id": "new", "kind": "chair", "dynamics": "movable", "at": CHAIR_BEFORE, "size_m": {"w": 0.5, "d": 0.5, "h": 0.9}}]})
        sofa, chair = first.data["handles"]
        second = memory.remember({"files": ["k1.png"], "time": at(1), "pose": {"x": 1.0, "y": 0.0, "yaw_deg": 20, "sigma_m": 0.05},
                                  "seen": [{"id": sofa, "at": SOFA_AT}], "free": [{"ahead_m": 2.0, "width_m": 0.6}]})
        third = memory.remember({"files": ["k2.png"], "time": at(2), "pose": {"x": 2.0, "y": 1.0, "yaw_deg": 90, "sigma_m": 0.05},
                                 "seen": [{"id": chair, "at": CHAIR_AFTER}], "note": "the chair was moved"})
    looks = [reply.data["look"] for reply in (first, second, third)]
    return Flat(place, files, sofa, chair, looks, [reply.data["recorded_at"] for reply in (first, second, third)])


class Client:
    def __init__(self, port: int):
        self.port = port

    def request(self, path: str, method: str = "GET", headers: dict | None = None) -> tuple[int, http.client.HTTPMessage, bytes]:
        connection = http.client.HTTPConnection("127.0.0.1", self.port, timeout=30)
        try:
            connection.request(method, path, headers=headers or {})
            response = connection.getresponse()
            return response.status, response.msg, response.read()
        finally:
            connection.close()

    def json(self, path: str, status: int = 200) -> dict:
        code, headers, body = self.request(path)
        assert code == status, f"{path} answered {code}: {body[:300]!r}"
        assert headers["Content-Type"].startswith("application/json")
        return json.loads(body)


@contextmanager
def serving(place: Path):
    server = explore.Explorer(explore.Place(place), 0)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield server, Client(server.server_address[1])
    finally:
        server.shutdown()
        thread.join(timeout=10)
        server.server_close()


@pytest.fixture
def api(flat: Flat):
    with serving(flat.place) as (_, client):
        yield client


def thing(scene: dict, handle: str) -> dict:
    return next(t for t in scene["things"] if t["handle"] == handle)


def snapshot(root: Path) -> dict[str, tuple[int, str]]:
    return {path.relative_to(root).as_posix(): (path.stat().st_size, hashlib.sha256(path.read_bytes()).hexdigest())
            for path in sorted(root.rglob("*")) if path.is_file()}


# --- the map at a time -------------------------------------------------------------------------------------------------------------

def test_the_scene_puts_a_thing_at_each_place_it_was_believed_to_be(flat, api):
    """§5: `as_of` shows the beliefs as of that world time. Regression: a scene that ignored `as_of` would show the chair at its new place
    in the first minute, and a person could never see a move."""
    before = thing(api.json(f"/api/scene?as_of={at(1, 30)}"), flat.chair)
    after = thing(api.json(f"/api/scene?as_of={at(2, 30)}"), flat.chair)
    assert before["centre"][:2] == pytest.approx([1.5, 2.0], abs=0.01) and before["frame"] == "map"
    assert after["centre"][:2] == pytest.approx([4.0, 2.5], abs=0.01)
    assert before["size"] == {"w": 0.5, "d": 0.5, "h": 0.9} and before["dynamics"] == "movable"


def test_a_thing_carries_its_doubt_as_the_agent_stated_and_fused_it(flat, api):
    """Two estimates of the sofa, each 0.1 m, fuse to 0.1 / sqrt(2) = 0.0707 m; the 95% radius is 2.4477 times that (0.173 m). Regression:
    showing the doubt of the last estimate, or the standard deviation as the radius, would draw shells the agent never said."""
    scene = api.json("/api/scene")
    sofa = thing(scene, flat.sofa)
    assert sofa["centre"] == pytest.approx([3.0, 0.5, 0.4], abs=0.01) and sofa["z_known"] is True
    assert sofa["sigma_m"] == pytest.approx(0.0707, abs=0.005) and sofa["within_m"] == pytest.approx(0.173, abs=0.01)
    assert sofa["estimates"] == 2 and sofa["p_present"] > 0.9 and sofa["last_seen"] == "2026-12-14T09:01:00.000Z"
    assert sofa["size"] == {"w": 2.0, "d": 0.9, "h": 0.8}


def test_the_scene_holds_the_track_the_looks_with_their_sensors_and_the_latest_looks_free_corridor(flat, api):
    scene = api.json("/api/scene")
    assert scene["frame"] == "map" and scene["as_of"] == "2026-12-14T09:02:00.000Z" and scene["known_at"] is None
    assert [p["look"] for p in scene["track"]] == flat.looks and scene["track_total"] == 3
    assert (scene["track"][0]["x"], scene["track"][0]["y"], scene["track"][0]["yaw_deg"]) == (0.0, 0.0, 0.0)
    assert (scene["track"][1]["x"], scene["track"][1]["yaw_deg"]) == (1.0, 20.0)
    assert [look["files"] for look in scene["looks"]] == [["k0.png"], ["k1.png"], ["k2.png"]] and scene["looks_total"] == 3
    view = scene["looks"][1]["views"][0]
    assert view["sensor"] == "front" and view["hfov_deg"] == 90 and view["vfov_deg"] == 60 and view["range_m"] == 6
    assert view["apex"][:2] == pytest.approx([1.0, 0.0], abs=0.01) and view["apex"][2] == pytest.approx(0.3, abs=0.01)
    assert scene["free"] == []                                # the free corridor belongs to the second look; the third is the latest
    at_second = api.json(f"/api/scene?as_of={at(1, 30)}")
    corridor = at_second["free"][0]
    assert corridor["look"] == flat.looks[1] and corridor["length_m"] == 2.0 and corridor["width_m"] == 0.6
    assert corridor["yaw_deg"] == pytest.approx(20.0) and corridor["start"][:2] == pytest.approx([1.0, 0.0], abs=0.01)
    assert at_second["track_total"] == 2


def test_a_look_that_gave_a_position_and_no_yaw_is_on_the_track_with_an_unknown_facing(flat):
    """§2.1: a pose with a position and no yaw leaves the facing unknown, so what the look saw by ahead and left stays in the look's own
    view frame, where the page does not draw it. Regression: reporting yaw 0 would draw the body facing +x and the mug beside it."""
    with loci.open(flat.place, files=flat.files) as memory:
        reply = memory.remember({"time": at(3), "pose": {"x": 2.0, "y": 1.0, "sigma_m": 0.05},
                                 "seen": [{"id": "new", "kind": "mug", "at": {"ahead_m": 1.0, "left_m": 0.0, "sigma_m": 0.1}}]})
    look, mug = reply.data["look"], reply.data["handles"][0]
    with serving(flat.place) as (_, api):
        scene = api.json("/api/scene")
        pose = next(p for p in scene["track"] if p["look"] == look)
        assert (pose["x"], pose["y"], pose["yaw_deg"]) == (2.0, 1.0, None)
        assert next(item for item in scene["looks"] if item["id"] == look)["frame"] == f"view-{look}"
        assert thing(scene, mug)["frame"] == f"view-{look}"
        assert api.json("/api/summary")["frames"] == ["map", f"view-{look}"]


def test_the_scene_bounds_hold_what_is_drawn_and_the_grid_matches_their_size(flat, api):
    scene = api.json("/api/scene")
    low, high = scene["bounds"]["min"], scene["bounds"]["max"]
    assert low[0] <= 0.0 and high[0] >= 4.25 and low[1] <= 0.0 and high[1] >= 2.75       # the origin, the chair's far corner
    assert high[0] - low[0] <= 10.0 and scene["grid_m"] == 0.1                           # a room: 0.1 m lines, at most a hundred across


def test_coverage_marks_the_ground_a_look_held_in_its_cone_and_leaves_the_rest_unknown(flat, api):
    """The first look is at the origin facing +x with a 90 degree field of view to 6 m: the cell 2 m ahead is covered, the cell 2 m behind
    never was. Regression: inferring coverage from things, or from the whole map, would shade the wrong ground."""
    scene = api.json("/api/scene")
    grid = scene["coverage"]
    bits = base64.b64decode(grid["covered"])

    def covered(x: float, y: float) -> bool:
        n = int((y - grid["origin"][1]) // grid["cell_m"]) * grid["cols"] + int((x - grid["origin"][0]) // grid["cell_m"])
        return bool(bits[n >> 3] >> (n & 7) & 1)

    assert grid["cols"] <= 256 and grid["rows"] <= 256 and len(bits) == (grid["cols"] * grid["rows"] + 7) // 8
    assert covered(2.0, 0.0) and not covered(-1.0, 0.0)


def test_a_timeline_asked_for_a_time_before_everything_is_an_empty_map(api):
    scene = api.json("/api/scene?as_of=2026-12-14T08:00:00Z")
    assert scene["things"] == [] and scene["looks"] == [] and scene["track"] == [] and scene["looks_total"] == 0


# --- as believed at a time ------------------------------------------------------------------------------------------------------------

def test_known_at_hides_what_the_agent_wrote_later(flat, api):
    """§5's second clock: cut at the record time of the first remember, the third look is not yet known, so the chair is where the first
    look put it and the third look does not exist. Regression: `known_at` ignored would show the later move in an earlier belief."""
    known = flat.recorded[0]
    scene = api.json(f"/api/scene?known_at={known}")
    assert scene["known_at"] == known and thing(scene, flat.chair)["centre"][:2] == pytest.approx([1.5, 2.0], abs=0.01)
    assert scene["looks_total"] == 1 and scene["as_of"] == "2026-12-14T09:00:00.000Z"
    assert api.json(f"/api/look/{flat.looks[2]}?known_at={known}", status=404)["error"] == "unknown_look"
    assert api.json(f"/api/look/{flat.looks[2]}")["id"] == flat.looks[2]
    now = thing(api.json("/api/scene"), flat.chair)
    assert now["centre"][:2] == pytest.approx([4.0, 2.5], abs=0.01)


def test_a_forgotten_annotation_shows_as_forgotten_and_leaves_the_map(flat):
    """`forget` withdraws a look's annotations; the explorer keeps them on the look's page, marked, and the believed chair goes back to the
    first look's place. Cut before the forget, the same claims are in force. Regression: dropping forgotten claims hides what the agent
    once believed, which is the point of the explorer."""
    with loci.open(flat.place) as memory:
        forgot = memory.forget({"observation": flat.looks[2], "reason": "the chair was not moved"})
    with serving(flat.place) as (_, api):
        look = api.json(f"/api/look/{flat.looks[2]}")
        states = {a["attribute"]: a["state"] for a in look["annotations"]}
        assert states and set(states.values()) == {"forgotten"}
        assert thing(api.json("/api/scene"), flat.chair)["centre"][:2] == pytest.approx([1.5, 2.0], abs=0.01)
        earlier = api.json(f"/api/look/{flat.looks[2]}?known_at={flat.recorded[2]}")
        assert {a["state"] for a in earlier["annotations"]} == {"in force"}
        assert forgot.data["forgot"] >= 1


def test_a_second_look_at_a_look_supersedes_the_first_annotation_and_marks_it(flat):
    """One estimate per (look, thing): a re-annotation of the first look replaces the earlier position, which the look's page lists as
    superseded, never merged as a second sighting. Regression: showing both as in force would double the chair."""
    with loci.open(flat.place, files=flat.files) as memory:
        memory.remember({"look": flat.looks[0], "seen": [{"id": flat.chair, "at": {"x": 1.5, "y": 2.2, "sigma_m": 0.1}}]})
    with serving(flat.place) as (_, api):
        positions = [a for a in api.json(f"/api/look/{flat.looks[0]}")["annotations"] if a["subject"] == flat.chair and "position" in a["attribute"]]
        assert [a["state"] for a in positions] == ["superseded", "in force"]
        assert positions[1]["value"]["y"] == 2.2 and positions[0]["value"]["y"] == 2.0
        chair = api.json(f"/api/thing/{flat.chair}?as_of={at(1, 30)}")
        assert [s["estimate"][1] for s in chair["sightings"]] == pytest.approx([2.2], abs=0.01)


# --- looks, things, files, search ----------------------------------------------------------------------------------------------------

def test_the_timeline_pages_through_every_look_in_world_time_order(flat, api):
    first = api.json("/api/looks?limit=2")
    assert [look["id"] for look in first["looks"]] == flat.looks[:2] and first["next"] == flat.looks[1]
    assert first["looks"][0] == {"id": flat.looks[0], "t": "2026-12-14T09:00:00.000Z", "files": ["k0.png"], "annotations": first["looks"][0]["annotations"]}
    rest = api.json(f"/api/looks?limit=2&after={first['next']}")
    assert [look["id"] for look in rest["looks"]] == flat.looks[2:] and rest["next"] is None
    windowed = api.json(f"/api/looks?since={at(1)}&until={at(1)}")
    assert [look["id"] for look in windowed["looks"]] == flat.looks[1:2]


def test_a_look_lists_its_files_pose_views_and_every_annotation_citing_it(flat, api):
    look = api.json(f"/api/look/{flat.looks[1]}")
    assert look["id"] == flat.looks[1] and look["t"] == "2026-12-14T09:01:00.000Z" and look["frame"] == "map"
    (stored,) = look["files"]
    assert stored["name"] == "k1.png" and stored["media_type"] == "image/png" and stored["bytes"] == len(FRAMES["k1.png"])
    assert stored["sha256"] == hashlib.sha256(FRAMES["k1.png"]).hexdigest() and stored["url"] == f"/api/file/{stored['sha256']}"
    assert look["pose"]["resolved"]["x"] == 1.0 and look["pose"]["stated"]["value"]["yaw_deg"] == 20
    assert look["views"][0]["sensor"] == "front"
    assert {a["subject"] for a in look["annotations"]} >= {flat.sofa} and all(a["state"] == "in force" for a in look["annotations"])
    assert look["recorded_at"] < look["written"] == flat.recorded[1]                  # the claims of a call come after its look's row
    by_name = api.json("/api/look/k1.png")
    assert by_name["id"] == flat.looks[1]                                           # a file name as a reply printed it names the look


def test_a_thing_page_holds_its_history_sightings_and_annotations(flat, api):
    chair = api.json(f"/api/thing/{flat.chair}")
    assert chair["handle"] == flat.chair and chair["kind"] == "chair" and chair["dynamics"] == "movable"
    assert [s["look"] for s in chair["sightings"]] == [flat.looks[0], flat.looks[2]]
    assert [s["estimate"][:2] for s in chair["sightings"]] == [[1.5, 2.0], [4.0, 2.5]]
    assert [s["sigma_m"] for s in chair["sightings"]] == pytest.approx([0.1, 0.1], abs=0.01)
    assert chair["believed"]["centre"][:2] == pytest.approx([4.0, 2.5], abs=0.01)
    assert chair["identity"] == {"aliases": [], "same": [], "different": [], "hints": []}
    assert {a["state"] for a in chair["annotations"]} == {"in force"} and len(chair["annotations"]) >= 2


def test_a_file_comes_back_byte_for_byte_with_its_media_type(flat, api):
    """§5: `/api/file/<sha256>` serves the stored bytes unaltered. Regression: re-encoding or truncating an image would change what a person
    judges the agent saw."""
    for data in FRAMES.values():
        status, headers, body = api.request(f"/api/file/{hashlib.sha256(data).hexdigest()}")
        assert status == 200 and body == data and headers["Content-Type"] == "image/png"
        assert headers["Content-Length"] == str(len(data)) and headers["X-Content-Type-Options"] == "nosniff"


def test_search_answers_as_recall_what_does(flat, api):
    found = api.json("/api/search?what=sofa")
    assert [item["id"] for item in found["data"]["items"]] == [flat.sofa] and flat.sofa in found["text"]
    missed = api.json("/api/search?what=couch")
    assert missed["data"]["items"] == [] and "sofa" in missed["text"]                     # the miss lists what is remembered
    assert api.request("/api/search?what=")[0] == 400


def test_the_summary_describes_the_place_and_its_tip_moves_with_every_write(flat, api):
    summary = api.json("/api/summary")
    assert summary["place"] == "flat" and summary["span"] == {"first": "2026-12-14T09:00:00.000Z", "last": "2026-12-14T09:02:00.000Z"}
    assert summary["counts"]["looks"] == 3 and summary["counts"]["things"] == 2 and summary["counts"]["files"] == 3
    assert summary["frames"] == ["map"] and summary["join"] is None and summary["body"] == {"r": 0.2, "h": 0.3}
    assert summary["sensors"]["front"]["hfov_deg"] == 90 and summary["sensors"]["front"]["range_m"] == 6
    assert len(summary["tip"]) == 3 and summary["recorded"] >= flat.recorded[2]


# --- a live writer -------------------------------------------------------------------------------------------------------------------

def test_the_explorer_follows_a_writer_that_starts_after_it_and_keeps_following(flat):
    """Opened with no writer the ledger is read immutable (nothing is created); when `loci serve` starts writing, the explorer reads the
    write-ahead log and shows each run as it lands. Regression: a cache that never looked at the record's tip would show the place as it
    was when the page opened, and a person watching an agent would watch nothing."""
    with serving(flat.place) as (_, api):
        assert api.json("/api/summary")["counts"]["looks"] == 3
        with loci.open(flat.place, files=flat.files) as memory:
            memory.remember({"time": at(3), "pose": {"x": 2.0, "y": 2.0, "yaw_deg": 180, "sigma_m": 0.05},
                             "seen": [{"id": "new", "kind": "lamp", "at": {"x": 5.0, "y": 1.0, "sigma_m": 0.2}}]})
            summary = api.json("/api/summary")
            assert summary["counts"]["looks"] == 4 and summary["counts"]["things"] == 3
            memory.remember({"time": at(4), "seen": [{"id": "new", "kind": "mug", "at": {"x": 4.0, "y": 0.0, "sigma_m": 0.2}}]})
            assert api.json("/api/summary")["counts"]["things"] == 4
            assert len(api.json("/api/scene")["things"]) == 4


def test_the_explorer_sees_a_writer_that_came_and_went_between_two_requests(flat):
    """A `loci remember` or an agent's server that starts, writes and closes between two polls leaves no write-ahead log behind, only a
    changed ledger file. Regression: reading immutable without looking at the file again would keep showing the place as it was."""
    with serving(flat.place) as (_, api):
        assert api.json("/api/summary")["counts"]["looks"] == 3
        with loci.open(flat.place, files=flat.files) as memory:
            memory.remember({"time": at(3), "pose": {"x": 2.0, "y": 2.0, "yaw_deg": 180, "sigma_m": 0.05},
                             "seen": [{"id": "new", "kind": "lamp", "at": {"x": 5.0, "y": 1.0, "sigma_m": 0.2}}]})
        assert not (flat.place / "ledger.sqlite-wal").exists()
        assert api.json("/api/summary")["counts"]["looks"] == 4
        assert len(api.json("/api/scene")["things"]) == 3


# --- read-only, loopback, and what is served -----------------------------------------------------------------------------------------

def test_the_server_binds_loopback_only_and_never_writes_to_the_place(flat):
    """A person's browser can read a place; nothing the browser sends may change it. Regression: serving on 0.0.0.0, accepting a POST, or
    letting SQLite create its write-ahead files in a place nobody is writing would each break the "read-only" the page promises."""
    before = snapshot(flat.place)
    assert not any(name.endswith(("-wal", "-shm")) for name in before)
    with serving(flat.place) as (server, api):
        assert server.server_address[0] == "127.0.0.1"
        for path in ("/api/summary", "/api/scene", f"/api/look/{flat.looks[0]}", f"/api/thing/{flat.sofa}", "/api/looks", "/api/search?what=sofa"):
            api.json(path)
        for method in ("POST", "PUT", "DELETE", "PATCH", "OPTIONS"):
            status, headers, body = api.request("/api/scene", method)
            assert status == 405 and headers["Allow"] == "GET, HEAD" and json.loads(body)["error"] == "read_only"
    assert snapshot(flat.place) == before


def test_the_page_and_its_modules_are_served_and_nothing_else_of_the_disk(flat, api):
    status, headers, body = api.request("/")
    assert status == 200 and headers["Content-Type"].startswith("text/html")
    imports = json.loads(re.search(rb'<script type="importmap">(.*?)</script>', body, re.DOTALL)[1])["imports"]
    for module in ("/app.js", "/world.js", "/style.css", *imports.values()):
        assert module.startswith("/") and not module.startswith("//"), f"{module} needs external network access"
        code, kind, text = api.request(module)
        assert code == 200 and text and kind["Content-Type"].split(";")[0] in ("text/javascript", "text/css")
    for path in ("/ledger.sqlite", "/place.json", "/%2e%2e/%2e%2e/etc/passwd", "/explorer/app.js", "/nothing.js", "/api/nothing"):
        assert api.request(path)[0] == 404, path


def test_a_request_for_another_host_name_is_refused(api):
    """A page elsewhere that rebinds its own name to 127.0.0.1 must not read the place. Regression: no Host check."""
    status, _, body = api.request("/api/summary", headers={"Host": "evil.example:8765"})
    assert status == 403 and json.loads(body)["error"] == "bad_host"
    assert api.request("/api/summary", headers={"Host": "localhost:8765"})[0] == 200


def test_errors_say_where_what_and_what_is_allowed(flat, api):
    for path, status, code, where in [("/api/scene?as_of=yesterday", 400, "invalid_time", "as_of"), ("/api/scene?known_at=soon", 400, "invalid_time", "known_at"),
                                      ("/api/looks?limit=0", 400, "invalid_field", "limit"), ("/api/looks?after=r-nope", 400, "invalid_field", "after"),
                                      ("/api/look/r-nope", 404, "unknown_look", "look"), ("/api/thing/nothing-0000", 404, "unknown_thing", "thing"),
                                      ("/api/file/xyz", 400, "invalid_field", "sha256"), (f"/api/file/{'0' * 64}", 404, "unknown_file", "sha256"),
                                      ("/api/search", 400, "invalid_field", "what"), ("/api/nothing", 404, "unknown_route", "path")]:
        error = api.json(path, status=status)
        assert set(error) == {"error", "message", "where", "allowed"}, path
        assert (error["error"], error["where"]) == (code, where) and error["message"], path
    offered = api.json("/api/look/r-nope", status=404)["allowed"]
    assert offered == [f"{look} ({name})" for look, name in zip(flat.looks, FRAMES, strict=True)]     # the latest looks, as a reply names them


def test_a_folder_that_is_not_a_place_is_refused_and_left_as_it_was(tmp_path):
    folder = tmp_path / "other"
    folder.mkdir()
    (folder / "notes.txt").write_text("not a place", encoding="utf-8")
    with pytest.raises(LociError) as refused:
        explore.Place(folder)
    assert refused.value.code == "not_a_place" and sorted(os.listdir(folder)) == ["notes.txt"]
    with pytest.raises(LociError):
        explore.Place(tmp_path / "missing")
    assert not (tmp_path / "missing").exists()


def test_loci_explore_serves_a_place_from_the_command_line(flat):
    """The command opens the place read-only, prints where it listens, and answers until stopped. `--no-open` keeps a browser out of the test."""
    process = subprocess.Popen([sys.executable, "-m", "loci.cli", "explore", str(flat.place), "--port", "0", "--no-open"],
                               stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    try:
        line = process.stdout.readline()
        assert "http://127.0.0.1:" in line and "read-only" in line
        port = int(line.split("http://127.0.0.1:")[1].split("/")[0])
        assert Client(port).json("/api/summary")["counts"]["looks"] == 3
    finally:
        process.terminate()
        process.communicate(timeout=20)
