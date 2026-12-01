"""The paths of the contract that only units guarded before, through the real processes (`test_plug`'s group, a few seconds): a space turned
by its yaw holds what lies in its turned body; what arrived in a space that moved is judged where the space was then; `forget` by id in the
default role; the recorded role (the agent's `loci serve --recorded` beside the loop's `--producer loop`) forgets its own annotations and is
refused the loop's records; the CLI's remember, recall and forget; and `loci explore` answering its JSON read-only.

Each test reads one scenario played once per worker (`@cache`). Nothing here skips or calls a model."""
from __future__ import annotations

import atexit
import hashlib
import json
import queue
import shutil
import subprocess
import sys
import tempfile
import threading
import urllib.error
import urllib.request
from functools import cache
from pathlib import Path

import pytest
from loci_stdio import connect, run, serve_argv

import loci

pytestmark = pytest.mark.xdist_group("plug")

AS_OF = "2026-12-14T10:00:00Z"
_ROOTS: list[Path] = []
atexit.register(lambda: [shutil.rmtree(root, ignore_errors=True) for root in _ROOTS])


def temp_root(prefix: str) -> Path:
    root = Path(tempfile.mkdtemp(prefix=prefix))
    _ROOTS.append(root)
    return root


def at(x: float, y: float) -> dict:
    return {"x": x, "y": y, "sigma_m": 0.05}


def ids(reply) -> list[str]:
    """The things a recall's items name, in order."""
    return [item["id"] for item in reply.data["items"]]


def changed(reply) -> set[str]:
    """The things a `changes_since` reply lists a change of."""
    return {item["thing"] for item in reply.data["items"]}


# --- spaces: a yawed one, and one that moved, and forget by id (the default role) -------------------------------------------------

async def spaces_scenario(place: Path) -> dict:
    out: dict = {}
    async with connect(serve_argv(place)) as s:
        async def see(time: str, *seen: dict) -> list[str]:
            reply = await s.call("remember", {"time": time, "seen": list(seen), "detail": True})
            assert reply.error is None, reply.error
            return reply.data["handles"]

        # two roads, 10 m by 2 m: S1 turned to run along y (its w side points left, yaw 90), S2 left unturned along x. A thing 4 m along
        # each one's long side is on its axis; a thing 4 m across it is in the unturned box's reach only when the road runs along x.
        out["s1"], out["on_axis"], out["across"] = await see(
            "2026-12-14T08:00:00Z",
            {"id": "new", "kind": "road", "name": "S1", "dynamics": "fixed", "at": at(0.0, 0.0), "size_m": {"w": 10.0, "d": 2.0}, "yaw_deg": 90.0},
            {"id": "new", "kind": "cone", "name": "on S1's axis", "at": at(0.0, 4.0)},
            {"id": "new", "kind": "cone", "name": "beside S1", "at": at(4.0, 0.0)})
        out["s2"], out["along_s2"], out["across_s2"] = await see(
            "2026-12-14T08:05:00Z",
            {"id": "new", "kind": "road", "name": "S2", "dynamics": "fixed", "at": at(0.0, 30.0), "size_m": {"w": 10.0, "d": 2.0}},
            {"id": "new", "kind": "cone", "name": "on S2's axis", "at": at(4.0, 30.0)},
            {"id": "new", "kind": "cone", "name": "beside S2", "at": at(0.0, 34.0)})
        out["in_s1"] = await s.call("recall", {"in": out["s1"], "as_of": AS_OF, "detail": True})
        out["in_s2"] = await s.call("recall", {"in": out["s2"], "as_of": AS_OF, "detail": True})

        # a trailer 4 m by 2 m, parked at (20, 0); a crate put in it; the trailer drives to (50, 0); a crate put in it there; a crate left
        # where the trailer was
        out["trailer"], = await see("2026-12-14T09:00:00Z", {"id": "new", "kind": "trailer", "name": "trailer", "dynamics": "mobile",
                                                             "at": at(20.0, 0.0), "size_m": {"w": 4.0, "d": 2.0}})
        out["early"], = await see("2026-12-14T09:05:00Z", {"id": "new", "kind": "crate", "name": "early crate", "at": at(20.0, 0.0)})
        await see("2026-12-14T09:10:00Z", {"id": out["trailer"], "at": at(50.0, 0.0)})
        out["late"], = await see("2026-12-14T09:20:00Z", {"id": "new", "kind": "crate", "name": "late crate", "at": at(50.0, 0.0)})
        out["left"], = await see("2026-12-14T09:30:00Z", {"id": "new", "kind": "crate", "name": "left-behind crate", "at": at(20.0, 0.0)})
        out["parked"] = await s.call("recall", {"in": out["trailer"], "as_of": "2026-12-14T09:08:00Z", "detail": True})
        out["gone"] = await s.call("recall", {"in": out["trailer"], "as_of": AS_OF, "detail": True})
        out["arrivals"] = await s.call("recall", {"changes_since": "2026-12-14T08:59:00Z", "in": out["trailer"], "as_of": AS_OF, "detail": True})
        out["after_move"] = await s.call("recall", {"changes_since": "2026-12-14T09:15:00Z", "in": out["trailer"], "as_of": AS_OF, "detail": True})

        # forget by id: the lamp is gone from every way of asking; a second forget of it is refused and writes nothing
        lamp, = await see("2026-12-14T09:40:00Z", {"id": "new", "kind": "lamp", "name": "reading lamp", "at": at(5.0, 5.0)})
        out["lamp"], out["lamp_before"] = lamp, await s.call("recall", {"what": "lamp", "as_of": AS_OF, "detail": True})
        out["lamp_near_before"] = await s.call("recall", {"near": {"x": 5.0, "y": 5.0}, "radius_m": 3, "as_of": AS_OF, "detail": True})
        out["forgot_lamp"] = await s.call("forget", {"id": lamp, "reason": "not a lamp", "detail": True})
        out["lamp_by_id"] = await s.call("recall", {"id": lamp, "as_of": AS_OF})
        out["lamp_by_what"] = await s.call("recall", {"what": "lamp", "as_of": AS_OF, "detail": True})
        out["lamp_near"] = await s.call("recall", {"near": {"x": 5.0, "y": 5.0}, "radius_m": 3, "as_of": AS_OF, "detail": True})
        out["forgot_twice"] = await s.call("forget", {"id": lamp, "reason": "again"})
    return out


@cache
def spaces() -> dict:
    return run(spaces_scenario(temp_root("loci-spaces-") / "place"))


def test_a_space_turned_by_its_yaw_holds_what_lies_in_its_turned_body_and_an_unturned_one_what_lies_in_its_box():
    # Contract (§3.1, `seen[].yaw_deg`): a space's extent is its w by d body turned by its yaw, and `recall {in}` asks that body. Regression
    # caught: containment that ignored the yaw (the corner of the unturned box counted as in, a thing on the turned axis as out).
    t = spaces()
    for reply in (t["in_s1"], t["in_s2"]):
        assert reply.error is None, reply.error
    assert ids(t["in_s1"]) == [t["on_axis"]], "S1 runs along y: its axis holds the cone 4 m up, and the cone 4 m to its side lies outside"
    assert ids(t["in_s2"]) == [t["along_s2"]], "S2 has no yaw, so it runs along x: the cone 4 m along x is in and the one 4 m along y is out"


def test_what_arrived_in_a_space_that_moved_is_judged_where_the_space_was_then():
    # Contract (§3.1, `recall {in}`, `changes_since`): a mobile space's body is where it was at the time asked, so the changes in it are the
    # arrivals at the place it had then, and its contents now are what lies where it is now. Regression caught: a space judged only where
    # it is now (the early crate lost, the left-behind one counted).
    t = spaces()
    assert ids(t["parked"]) == [t["early"]], "while parked at (20, 0) the trailer held the early crate"
    assert ids(t["gone"]) == [t["late"]], "now at (50, 0) it holds the late crate; the early one and the left-behind one lie where it was"
    arrivals = changed(t["arrivals"])
    assert {t["early"], t["late"]} <= arrivals and t["left"] not in arrivals, arrivals
    assert t["late"] in changed(t["after_move"]) and not {t["early"], t["left"]} & changed(t["after_move"]), changed(t["after_move"])


def test_forget_by_id_withdraws_a_thing_and_everything_said_about_it():
    # Contract (§3.1, `forget`): `id` withdraws a thing: it leaves every way of asking, and forgetting it again names nothing in force.
    t = spaces()
    assert ids(t["lamp_before"]) == [t["lamp"]] and ids(t["lamp_near_before"]) == [t["lamp"]]
    assert t["forgot_lamp"].error is None and t["forgot_lamp"].data["forgot"] > 0 and t["forgot_lamp"].data["observation"].startswith("r-")
    assert t["lamp_by_id"].error and t["lamp_by_id"].error["error"] == "unknown_thing"
    assert t["lamp_by_what"].error is None and t["lamp"] not in ids(t["lamp_by_what"])
    assert t["lamp_near"].error is None and t["lamp"] not in ids(t["lamp_near"])
    assert t["forgot_twice"].error and t["forgot_twice"].error["error"] in ("unknown_thing", "already_forgotten")


# --- the recorded role: the agent's server beside the loop's ---------------------------------------------------------------------

SETUP = {"body": {"r": 0.18, "h": 0.1}, "sensors": {"front": {"hfov_deg": 90, "vfov_deg": 67, "range_m": 6}}}
POSE = {"x": 2.0, "y": 1.0, "yaw_deg": 90, "sigma_m": 0.05}
CHAIR = {"id": "new", "kind": "chair", "at": {"ahead_m": 1.5, "left_m": 0.0, "sigma_m": 0.1}}
TABLE = {"id": "new", "kind": "table", "at": {"ahead_m": 3.0, "left_m": 0.0, "sigma_m": 0.1}}


async def recorded_scenario(root: Path) -> dict:
    out: dict = {}
    place, files = root / "place", root / "files"
    files.mkdir()
    (files / "k0.jpg").write_bytes(b"\xff\xd8\xff frame k0")
    async with connect(serve_argv(place, files, producer="loop")) as loop, connect(serve_argv(place, recorded=True)) as agent:
        out["tools"] = [t["name"] for t in agent.tools]
        look = (await loop.call("remember", {"files": ["k0.jpg"], "time": "2026-12-14T09:00:00Z", "setup": SETUP, "pose": POSE, "detail": True}))
        assert look.error is None, look.error
        out["look"] = look.data["observation"]
        out["note"] = await loop.call("remember", {"look": out["look"], "note": "the loop's own note", "detail": True})

        # the agent annotates the loop's look twice; it forgets one annotation by its observation and the other thing by its id
        chair = await agent.call("remember", {"look": out["look"], "seen": [CHAIR], "detail": True})
        table = await agent.call("remember", {"look": out["look"], "seen": [TABLE], "detail": True})
        out["chair"], out["table"] = chair.data["handles"][0], table.data["handles"][0]
        out["forgot_run"] = await agent.call("forget", {"observation": chair.data["observation"], "reason": "not a chair", "detail": True})
        out["chair_after"] = await agent.call("recall", {"id": out["chair"], "as_of": AS_OF})
        out["forgot_id"] = await agent.call("forget", {"id": out["table"], "reason": "not a table", "detail": True})
        out["table_after"] = await agent.call("recall", {"id": out["table"], "as_of": AS_OF})

        # what it may not withdraw: the loop's look (its pose, mounts and setup) and another server's note
        out["refused_look"] = await agent.call("forget", {"observation": out["look"], "reason": "wrong pose", "detail": True})
        out["refused_note"] = await agent.call("forget", {"observation": out["note"].data["observation"], "reason": "not mine"})
        out["viewed"] = await loop.call("view", {"look": out["look"]})
        out["note_after"] = await loop.call("view", {"look": out["look"], "detail": True})
        out["looks"] = await agent.call("recall", {"looks": {"since": "2026-12-14T08:00:00Z"}, "as_of": AS_OF, "detail": True})
    return out


@cache
def recorded() -> dict:
    root = temp_root("loci-recorded-")
    return run(recorded_scenario(root))


def test_the_recorded_role_forgets_its_own_annotations_by_observation_and_by_thing():
    # Contract (docs/reference.md, the recorded role): beside the loop's server, the agent's `forget` withdraws what it annotated, by `observation`
    # or by `id`; the look the annotation cited stays.
    t = recorded()
    assert t["tools"] == ["remember", "recall", "view", "forget"]
    assert t["forgot_run"].error is None and t["forgot_run"].data["forgot"] > 0 and "kept" not in t["forgot_run"].data
    assert t["chair_after"].error and t["chair_after"].error["error"] == "unknown_thing"
    assert t["forgot_id"].error is None and t["forgot_id"].data["forgot"] > 0
    assert t["table_after"].error and t["table_after"].error["error"] == "unknown_thing"
    assert [row["id"] for row in t["looks"].data["looks"]] == [t["look"]], "forgetting what a look said never removes the look"


def test_the_recorded_role_is_refused_the_loops_records_and_the_look_is_left_whole():
    # Contract (docs/reference.md, the recorded role): `forget` never withdraws what the loop recorded (the look's pose, mounts, setup) nor a claim
    # another server wrote: `invalid_field`, naming what it does forget, and nothing is written. The look's r- id is a look to this role: what the
    # agent said at it was withdrawn already (by `forgot_run`), so that is `already_forgotten`, naming the forgets that did it (by run, then by thing); the pose stays.
    t = recorded()
    error = t["refused_note"].error
    assert error and error["error"] == "invalid_field" and error["where"] == "observation", error
    assert error["allowed"] and "forgets only its own annotations" in error["message"], error
    error = t["refused_look"].error
    assert error and error["error"] == "already_forgotten" and error["where"] == "observation", error
    assert error["allowed"] == [f"forget observation={t[name].data['observation']} to restore it" for name in ("forgot_run", "forgot_id")], error
    assert "Pose:" in t["viewed"].text and t["viewed"].images, "the loop's look keeps its pose and its file"
    assert "the loop's own note" in t["note_after"].text + json.dumps(t["note_after"].data)


# --- the CLI ---------------------------------------------------------------------------------------------------------------------

def loci_cli(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, "-m", "loci.cli", *args], capture_output=True, text=True, check=False, stdin=subprocess.DEVNULL, timeout=120)


@cache
def cli_round_trip() -> dict:
    root = temp_root("loci-cli-")
    place, files = root / "place", root / "files"
    files.mkdir()
    (files / "k1.png").write_bytes(b"\x89PNG\r\n\x1a\n cli frame")
    call = root / "look.json"
    call.write_text(json.dumps({"time": "2026-12-14T09:00:00Z", "files": ["k1.png"], "pose": {"x": 0.0, "y": 0.0, "yaw_deg": 0.0},
                                "seen": [{"id": "new", "kind": "mug", "name": "blue mug", "at": {"ahead_m": 1.0, "left_m": 0.0, "sigma_m": 0.1}}]}), encoding="utf-8")
    out: dict = {}
    out["remember"] = loci_cli("remember", str(place), str(call), "--files", str(files), "--json")
    handle = json.loads(out["remember"].stdout)["handles"][0] if out["remember"].returncode == 0 else None
    out["handle"] = handle
    asked = json.dumps({"what": "mug", "as_of": AS_OF})
    out["recall"] = loci_cli("recall", str(place), asked, "--json")
    out["forget"] = loci_cli("forget", str(place), "--id", str(handle), "--reason", "not a mug", "--json")
    out["after"] = loci_cli("recall", str(place), asked, "--json")
    out["by_id_after"] = loci_cli("recall", str(place), json.dumps({"id": handle, "as_of": AS_OF}))
    out["bad"] = loci_cli("forget", str(place), "--reason", "no target")
    return out


def test_the_cli_remembers_recalls_and_forgets_a_thing_with_json_replies_and_json_errors():
    # Contract (cli.py): `loci remember PLACE FILE --files DIR` makes the place and keeps the look, `loci recall PLACE '{...}'` finds the thing,
    # `loci forget PLACE --id H --reason R` withdraws it; an error prints as JSON on stderr with exit code 2.
    t = cli_round_trip()
    for name in ("remember", "recall", "forget", "after"):
        assert t[name].returncode == 0, (name, t[name].stderr)
    kept = json.loads(t["remember"].stdout)
    assert t["handle"] and kept["look"].startswith("r-") and [f["name"] for f in kept["files"]] == ["k1.png"]
    found = json.loads(t["recall"].stdout)
    assert found["form"] == "what" and [item["id"] for item in found["items"]] == [t["handle"]]
    assert json.loads(t["forget"].stdout)["forgot"] > 0
    assert json.loads(t["after"].stdout)["items"] == [], "the forgotten thing is gone from recall"
    gone = json.loads(t["by_id_after"].stderr.strip().splitlines()[-1])
    assert t["by_id_after"].returncode == 2 and gone["error"] == "unknown_thing"
    refused = json.loads(t["bad"].stderr.strip().splitlines()[-1])
    assert t["bad"].returncode == 2 and refused["error"] == "one_target" and refused["allowed"]


# --- the explorer ----------------------------------------------------------------------------------------------------------------

def snapshot(place: Path) -> dict:
    """The place as it lies on disk: every file with its size and content hash."""
    return {str(path.relative_to(place)): (path.stat().st_size, hashlib.sha256(path.read_bytes()).hexdigest())
            for path in sorted(place.rglob("*")) if path.is_file()}


def fetch(base: str, path: str, method: str = "GET") -> tuple[int, dict]:
    try:
        with urllib.request.urlopen(urllib.request.Request(base + path, method=method), timeout=30) as reply:
            return reply.status, json.loads(reply.read())
    except urllib.error.HTTPError as error:
        return error.code, json.loads(error.read())


def explorer_url(process: subprocess.Popen) -> str:
    """The URL `loci explore` printed on its first line (it was started with `--port 0`, so the system picked a free port)."""
    lines: queue.Queue[str] = queue.Queue()
    threading.Thread(target=lambda: lines.put(process.stdout.readline()), daemon=True).start()
    try:
        line = lines.get(timeout=60)
    except queue.Empty:
        raise AssertionError("loci explore printed nothing in 60 s") from None
    assert " at http://127.0.0.1:" in line, line
    return line.split(" at ", 1)[1].split()[0]


def test_the_explorer_answers_its_json_read_only_and_leaves_the_place_as_it_was():
    # Contract (explore.py): `loci explore PLACE --port 0 --no-open` serves /api/summary, /scene, /looks and /thing/<handle> as JSON, an unknown
    # handle is a 404 `unknown_thing`, any method but GET is a 405 `read_only`, and the place's files are byte for byte what they were.
    root = temp_root("loci-explore-")
    place = root / "place"
    with loci.open(place) as memory:
        seen = memory.remember({"time": "2026-12-14T09:00:00Z", "detail": True, "pose": {"x": 0.0, "y": 0.0, "yaw_deg": 0.0},
                                "seen": [{"id": "new", "kind": "mug", "name": "blue mug", "at": {"ahead_m": 1.0, "left_m": 0.0, "sigma_m": 0.1}},
                                         {"id": "new", "kind": "door", "dynamics": "fixed", "at": {"x": 4.0, "y": 1.0, "sigma_m": 0.1}}]})
    mug, door = seen.data["handles"]
    before = snapshot(place)
    process = subprocess.Popen([sys.executable, "-m", "loci.cli", "explore", str(place), "--port", "0", "--no-open"],
                               stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    try:
        base = explorer_url(process).rstrip("/")
        status, summary = fetch(base, "/api/summary")
        assert status == 200 and summary["place"] == "place" and summary["counts"]["things"] == 2 and summary["counts"]["looks"] == 1, summary
        status, scene = fetch(base, "/api/scene")
        assert status == 200 and {thing["handle"] for thing in scene["things"]} == {mug, door}, scene
        status, looks = fetch(base, "/api/looks")
        assert status == 200 and [row["id"] for row in looks["looks"]] == [seen.data["look"]] and looks["next"] is None, looks
        status, thing = fetch(base, f"/api/thing/{mug}")
        assert status == 200 and thing["handle"] == mug and thing["kind"] == "mug" and thing["believed"]["centre"][:2] == [1.0, 0.0], thing
        status, unknown = fetch(base, "/api/thing/no-such-thing")
        assert status == 404 and unknown["error"] == "unknown_thing" and set(unknown["allowed"]) == {mug, door}, unknown
        status, refused = fetch(base, "/api/summary", method="POST")
        assert status == 405 and refused["error"] == "read_only" and refused["allowed"] == ["GET", "HEAD"], refused
    finally:
        process.terminate()
        try:
            process.wait(timeout=20)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait()
        process.stdout.close()
        process.stderr.close()
    assert snapshot(place) == before, "the explorer wrote to the place"
