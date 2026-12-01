"""The look note, through real processes (`look-note`'s group, a few seconds). After the loop says its agent's context began (`remember
context: "began"`), the reply to its next looks adds one line, `Memory here, not seen since your context began: ...`, naming believed
things in the look's cones that no claim has touched since the marker, each once per context, at most three a look and a count of the
rest; a look that cannot be placed says "unknown" once. The loop's server (`--producer loop`) and the agent's (`--recorded`) share one place.

Each test reads one scenario played once per worker (`@cache`). Nothing here skips or calls a model."""
from __future__ import annotations

import atexit
import shutil
import tempfile
import time
from functools import cache
from pathlib import Path

import pytest
from loci_stdio import connect, run, serve_argv

pytestmark = pytest.mark.xdist_group("look-note")

SETUP = {"sensors": {"camera": {"hfov_deg": 90, "range_m": 8}}}
LINE = "Memory here"
ROOTS: list[Path] = []
atexit.register(lambda: [shutil.rmtree(root, ignore_errors=True) for root in ROOTS])


def at(ahead: float, left: float = 0.0) -> dict:
    return {"ahead_m": ahead, "left_m": left, "sigma_m": 0.1}


def note_of(reply) -> str | None:
    """The line of a reply that starts with `Memory here`, if any."""
    return next((line for line in reply.text.splitlines() if line.startswith(LINE)), None)


class Loop:
    """The robot's loop on one server: it records each look (a tiny PNG, the pose it reports) and says when the context began."""

    def __init__(self, server, files: Path, times: list[tuple[bool, float]]):
        self.server, self.files, self.times, self.count = server, files, times, 0

    async def look(self, minute: int, pose="same", context: bool = False, setup: dict | None = None):
        name = f"k{self.count}.png"
        self.count += 1
        (self.files / name).write_bytes(b"\x89PNG\r\n\x1a\n frame " + name.encode())
        call = {"files": [name], "time": f"2026-12-14T09:{minute:02d}:00Z", "detail": True}
        for key, value in (("pose", pose), ("setup", setup), ("context", "began" if context else None)):
            if value is not None:
                call[key] = value
        started = time.perf_counter()
        reply = await self.server.call("remember", call)
        self.times.append((context or bool(note_of(reply)), time.perf_counter() - started))
        assert reply.error is None, reply.error
        return reply


async def see(agent, look: str, *seen: dict):
    reply = await agent.call("remember", {"look": look, "seen": list(seen), "detail": True})
    assert reply.error is None, reply.error
    return reply


async def pocket_scenario(root: Path) -> dict:
    """One place, a mug, a box in a kitchen and a chair behind the robot: the marker, the look after it, the next, and a marker again."""
    out: dict = {"agent_replies": [], "times": []}
    place, files = root / "place", root / "files"
    files.mkdir(parents=True)
    async with connect(serve_argv(place, files, producer="loop")) as server, connect(serve_argv(place, recorded=True)) as agent:
        loop = Loop(server, files, out["times"])
        k0 = (await loop.look(0, pose=None, setup=SETUP)).data["observation"]
        first = await see(agent, k0, {"id": "new", "kind": "mug", "at": at(2.0)},
                          {"id": "new", "kind": "box", "name": "parcel", "at": at(3.0), "in": "kitchen"},
                          {"id": "new", "kind": "chair", "at": at(-2.0)})
        out["mug"], out["box"], out["chair"] = first.data["handles"]
        out["kitchen"] = first.data["created"][0]["handle"]
        out["agent_replies"].append(first)
        out["k1"] = await loop.look(10)                                              # no marker yet
        out["k2"] = await loop.look(20, context=True)                                # the marker
        out["k3"] = await loop.look(30)                                              # listed once, nothing re-annotated
        out["round_trips"] = [await agent.call("recall", {"id": handle}) for handle in (out["mug"], out["box"])]

        async with connect(serve_argv(place, files, producer="loop")) as restarted:   # a restarted loop: the session memory starts empty
            again = Loop(restarted, files, out["times"])
            again.count = 100
            out["restart"] = [await again.look(35), await again.look(36)]

        out["annotated_k3"] = await see(agent, out["k3"].data["observation"], {"id": out["mug"], "state": "dented"})
        out["k4"] = await loop.look(40, context=True)                                # a new marker: mug (its claim is older) and box again
        out["annotated_k4"] = await see(agent, out["k4"].data["observation"], {"id": out["box"], "state": "open"},
                                        {"id": "new", "kind": "lamp", "at": at(1.0)})
        out["lamp"] = out["annotated_k4"].data["handles"][1]
        out["k5"] = await loop.look(50)                                              # box and lamp met since the marker, mug already listed
        out["agent_replies"] += [out["annotated_k3"], out["annotated_k4"]]

        out["only_context"] = await server.call("remember", {"context": "began", "detail": True})
        out["k6"] = await loop.look(59)                                              # the lone marker starts a context too
        out["with_look"] = await server.call("remember", {"look": k0, "context": "began", "note": "x"})
        out["recorded_context"] = await agent.call("remember", {"look": k0, "context": "began"})
    return out


async def crowd_scenario(root: Path) -> dict:
    """Five things in view after a marker (three named, two counted, then the two), then a look with no pose after a marker."""
    out: dict = {"times": []}
    place, files = root / "place", root / "files"
    files.mkdir(parents=True)
    async with connect(serve_argv(place, files, producer="loop")) as server, connect(serve_argv(place, recorded=True)) as agent:
        loop = Loop(server, files, out["times"])
        k0 = (await loop.look(0, pose=None, setup=SETUP)).data["observation"]
        kinds = ("cup", "plate", "bowl", "fork", "spoon")
        out["things"] = (await see(agent, k0, *({"id": "new", "kind": kind, "at": at(float(i + 1))} for i, kind in enumerate(kinds)))).data["handles"]
        out["marked"] = await loop.look(10, context=True)
        out["next"] = await loop.look(20)
        out["after"] = await loop.look(30)
        out["no_pose"] = await loop.look(40, pose=None, context=True)
        out["no_pose_again"] = await loop.look(50, pose=None)
    return out


def play(scenario) -> dict:
    root = Path(tempfile.mkdtemp(prefix="loci-look-note-"))
    ROOTS.append(root)
    out = run(scenario(root))
    for name, rows in (("with the note or its marker", [s for noted, s in out["times"] if noted]),
                       ("without", [s for noted, s in out["times"] if not noted])):
        if rows:
            print(f"{scenario.__name__}: loop remember {name}: {1000 * sum(rows) / len(rows):.0f} ms mean over {len(rows)}")
    return out


@cache
def pocket() -> dict:
    return play(pocket_scenario)


@cache
def crowd() -> dict:
    return play(crowd_scenario)


def test_there_is_no_note_before_a_marker():
    # Contract (docs/agents.md, the look note): the note is inert until a `loci.context` marker exists; the cone line of the headline is unchanged.
    t = pocket()
    assert note_of(t["k1"]) is None and "memory_here" not in t["k1"].data
    assert t["mug"] in t["k1"].text, "the headline still names what the cones hold, as before the note"


def test_the_look_after_a_marker_names_what_memory_placed_there_nearest_first_and_not_what_is_outside_the_cone():
    # Contract: the note is the reply's second line; it names believed things in the look's cones that no claim has touched since the marker, as
    # `{handle} {kind} "{name}" in {target}, seen {ago}`; no position or distance; data holds the same.
    t = pocket()
    second = t["k2"].text.splitlines()[1]
    assert second == (f'Memory here, not seen since your context began: {t["mug"]} mug, seen 20 min ago; '
                      f'{t["box"]} box "parcel" in {t["kitchen"]}, seen 20 min ago.')
    assert t["chair"] not in second, "the chair is behind the robot, outside the cone"
    first = t["k2"].text.splitlines()[0]
    assert t["mug"] not in first and t["box"] not in first, "the headline's cone clause leaves out what the note names: said once"
    assert not {t["mug"], t["box"]} & {item["id"] for item in t["k2"].data["in_cone"]}
    assert t["k2"].data["memory_here"] == {"items": [
        {"id": t["mug"], "kind": "mug", "last_seen": "2026-12-14T09:00:00Z", "age_s": 1200},
        {"id": t["box"], "kind": "box", "name": "parcel", "in": t["kitchen"], "last_seen": "2026-12-14T09:00:00Z", "age_s": 1200}], "more": 0}
    for handle in t["mug"], t["box"]:
        assert next(r for r in t["round_trips"] if handle in r.text).error is None, "every handle the note names is accepted back as an id"


def test_a_thing_that_stays_in_view_and_is_never_annotated_is_listed_once_per_context():
    # Contract: each handle is listed at most once per context, however many looks it stays in view for (the case the design's review found:
    # an unrecorded thing named in every frame).
    t = pocket()
    assert note_of(t["k3"]) is None and "memory_here" not in t["k3"].data


def test_a_new_marker_lists_again_what_was_not_annotated_since_it_and_what_was_only_before_it():
    # Contract: a claim recorded before the newest marker does not count as met since; the session memory starts again with the marker, so the
    # mug (annotated at k3, before the second marker) and the box are listed again. A thing annotated since the marker is not listed.
    t = pocket()
    assert [item["id"] for item in t["k4"].data["memory_here"]["items"]] == [t["mug"], t["box"]]
    assert note_of(t["k4"]).startswith("Memory here, not seen since your context began: " + t["mug"])
    assert note_of(t["k5"]) is None, "the lamp was met since the marker; the box was too and the mug was listed at k4"


def test_a_restarted_loop_server_lists_again_once_because_its_session_memory_is_not_written():
    # Contract: the session state is derived, never written to the record; a server restarted on the place has none, so the next look lists the
    # things again once and no further.
    t = pocket()
    first, second = t["restart"]
    assert [item["id"] for item in first.data["memory_here"]["items"]] == [t["mug"], t["box"]]
    assert note_of(second) is None


def test_the_recorded_role_never_shows_the_note_and_the_loops_context_rules_hold():
    # Contract: the agent's recorded server has no note; `context` alone writes the marker and makes no look and no line; `context` with `look`
    # is refused as invalid_field; the recorded role refuses `context` as unknown_field. A lone marker starts a context like any other.
    t = pocket()
    assert all(note_of(r) is None and "memory_here" not in r.data for r in t["agent_replies"])
    lone = t["only_context"]
    assert lone.error is None and lone.data["look"] is None and note_of(lone) is None and "memory_here" not in lone.data
    assert [item["id"] for item in t["k6"].data["memory_here"]["items"]] == [t["lamp"], t["mug"], t["box"]]
    assert t["with_look"].error and (t["with_look"].error["error"], t["with_look"].error["where"]) == ("invalid_field", "context")
    assert t["recorded_context"].error and t["recorded_context"].error["error"] == "unknown_field"


def test_more_than_three_things_are_three_named_and_a_count_then_the_rest_on_the_next_look():
    # Contract: the first three (CONE_MAX), nearest first, are named and only they count as listed; the rest are counted, and the next look names them.
    t = crowd()
    things = t["things"]
    assert note_of(t["marked"]) == ("Memory here, not seen since your context began: "
                                    + "; ".join(f"{handle} {kind}, seen 10 min ago" for handle, kind in zip(things, ("cup", "plate", "bowl"), strict=False))
                                    + "; and 2 more.")
    assert [item["id"] for item in t["marked"].data["memory_here"]["items"]] == things[:3] and t["marked"].data["memory_here"]["more"] == 2
    assert [item["id"] for item in t["next"].data["memory_here"]["items"]] == things[3:] and t["next"].data["memory_here"]["more"] == 0
    assert note_of(t["next"]) == (f"Memory here, not seen since your context began: {things[3]} fork, seen 20 min ago; "
                                  f"{things[4]} spoon, seen 20 min ago.")
    assert note_of(t["after"]) is None


def test_a_look_with_no_pose_after_a_marker_says_unknown_once():
    # Contract: a look with no pose (or no sensor) cannot be placed; the first such look of a context says so, later ones say nothing.
    t = crowd()
    assert note_of(t["no_pose"]) == "Memory here: unknown (this look has no pose or no sensor, so memory cannot place its view)."
    assert t["no_pose"].data["memory_here"] == {"unknown": "no pose"}
    assert note_of(t["no_pose_again"]) is None and "memory_here" not in t["no_pose_again"].data
