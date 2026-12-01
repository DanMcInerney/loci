"""`still`, the brief's note and a thing's own notes, through real processes (`still`'s group, a few seconds). The loop records every look; the agent says of the
looks that matched its memory `still: {within_m, from?}` and nothing about each thing in them (PAY-PER-CHANGE.md §3-§4). What stays put in
those views keeps its presence; what is out of view, too far, on the move or already found missing does not. The loop's server (`--producer
loop`) and the agent's (`--recorded`) share one place.

Each test reads one scenario played once per worker (`@cache`). Nothing here skips or calls a model."""
from __future__ import annotations

import atexit
import json
import math
import shutil
import sqlite3
import tempfile
from datetime import UTC, datetime, timedelta
from functools import cache
from pathlib import Path

import pytest
from loci_stdio import connect, run, serve_argv

pytestmark = pytest.mark.xdist_group("still")

SETUP = {"sensors": {"camera": {"hfov_deg": 90}}}
FACING = {"x": 0.0, "y": 0.0, "yaw_deg": 0.0}
AWAY = {"x": 0.0, "y": 0.0, "yaw_deg": 180.0}
START = datetime(2026, 12, 14, tzinfo=UTC)
NAMES = ("mug", "book", "crate", "person", "keys", "lamp")
ROOTS: list[Path] = []
atexit.register(lambda: [shutil.rmtree(root, ignore_errors=True) for root in ROOTS])


def stamp(hours: float) -> str:
    return (START + timedelta(hours=hours)).strftime("%Y-%m-%dT%H:%M:%SZ")


def thing(kind: str, ahead: float, left: float = 0.0, dynamics: str = "movable") -> dict:
    return {"id": "new", "kind": kind, "dynamics": dynamics, "at": {"ahead_m": ahead, "left_m": left, "sigma_m": 0.1}}


def line_of(reply) -> str | None:
    """The line of a reply that says what a still held, if any."""
    return next((line for line in reply.text.splitlines() if line.startswith("Still over")), None)


class Loop:
    """The robot's loop on one server: it records each look, a tiny PNG with the pose it reports."""

    def __init__(self, server, files: Path):
        self.server, self.files, self.count = server, files, 0

    async def look(self, hours: float, pose: dict | None = FACING, setup: dict | None = None) -> str:
        name = f"k{self.count}.png"
        self.count += 1
        (self.files / name).write_bytes(b"\x89PNG\r\n\x1a\n frame " + name.encode())
        call = {"files": [name], "time": stamp(hours), "detail": True, **({"pose": pose} if pose else {}), **({"setup": setup} if setup else {})}
        reply = await self.server.call("remember", call)
        assert reply.error is None, reply.error
        return reply.data["observation"]


async def see(agent, look: str, *seen: dict) -> list[str]:
    reply = await agent.call("remember", {"look": look, "seen": list(seen), "detail": True})
    assert reply.error is None, reply.error
    return reply.data["handles"]


async def still(agent, look: str, within_m: float = 5.0, **fields):
    reply = await agent.call("remember", {"look": look, "still": {"within_m": within_m, **fields}, "detail": True})
    assert reply.error is None, reply.error
    return reply


async def day_scenario(root: Path) -> dict:
    """30 hours in front of the same scene, a look and a still every few hours. The mug is watched; the book is behind the robot, the crate
    beyond within_m; the person moves; the keys are looked for three times and not found in the same calls as the stills; the lamp is held
    by the stills, then looked for three times and not found, and stills do not bring it back. The last still is forgotten at the end."""
    out: dict = {"stills": []}
    place, files = root / "place", root / "files"
    files.mkdir(parents=True)
    async with connect(serve_argv(place, files, producer="loop")) as server, connect(serve_argv(place, recorded=True)) as agent:
        loop = Loop(server, files)
        k0 = await loop.look(0.0, setup=SETUP)
        handles = await see(agent, k0, thing("mug", 3.0), thing("book", -3.0), thing("crate", 9.0), thing("person", 2.0, dynamics="mobile"),
                            thing("keys", 2.0, 1.0), thing("lamp", 4.0))
        out.update(zip(NAMES, handles, strict=True))
        for hours in (4.0, 8.0, 12.0, 13.0, 14.0, 15.0, 16.0, 20.0, 24.0, 28.0):
            look = await loop.look(hours)
            if hours in (13.0, 14.0, 15.0):
                reply = await agent.call("remember", {"look": look, "not_seen": [{"id": out["lamp"]}]})
                assert reply.error is None, reply.error
                continue
            lost = [{"id": out["keys"]}] if hours <= 12.0 else []
            reply = await agent.call("remember", {"look": look, "still": {"within_m": 5.0}, **({"not_seen": lost} if lost else {}), "detail": True})
            assert reply.error is None, reply.error
            out["stills"].append(reply)
        for name in NAMES:
            out[f"at_30h_{name}"] = (await agent.call("recall", {"id": out[name], "as_of": stamp(30.0), "detail": True})).data["items"][0]
        out["before_any_still"] = (await agent.call("recall", {"id": out["mug"], "as_of": stamp(3.0), "detail": True})).data["items"][0]
        out["stale"] = await agent.call("recall", {"stale": "6h", "as_of": stamp(30.0), "detail": True})
        forgotten = await agent.call("forget", {"observation": out["stills"][-1].data["observation"], "reason": "that look was blurred"})
        assert forgotten.error is None, forgotten.error
        out["after_forget"] = (await agent.call("recall", {"id": out["mug"], "as_of": stamp(30.0), "detail": True})).data["items"][0]
    return out


async def shapes_scenario(root: Path) -> dict:
    """A stretch, a crowd, a view of nothing, a look with no pose, each refusal, and the brief's note."""
    out: dict = {}
    place, files = root / "place", root / "files"
    files.mkdir(parents=True)
    async with connect(serve_argv(place, files, producer="loop")) as server, connect(serve_argv(place, recorded=True)) as agent:
        loop = Loop(server, files)
        k0 = await loop.look(0.0, setup=SETUP)
        out["things"] = await see(agent, k0, *(thing(kind, float(5 - i)) for i, kind in enumerate(("cup", "plate", "bowl", "fork", "spoon"))))
        out["looks"] = [k0, await loop.look(1.0), await loop.look(2.0), await loop.look(3.0), await loop.look(4.0)]
        _, k1, _, k3, k4 = out["looks"]
        out["stretch"] = await still(agent, k3, 8.0, **{"from": k1})
        out["legends"] = {look: await agent.call("view", {"look": look, "detail": True}) for look in out["looks"]}
        out["crowd"] = await still(agent, k4, 8.0)
        out["older"] = await still(agent, k1, 8.0)
        out["named_in_call"] = await agent.call("remember", {"look": k3, "seen": [{"id": out["things"][0], "state": "chipped"}],
                                                             "still": {"within_m": 8.0, "from": k1}, "detail": True})

        away = await loop.look(5.0, pose=AWAY)
        out["nothing"] = await still(agent, away, 8.0)
        unposed = await loop.look(6.0, pose=None)
        out["unposed"] = await still(agent, unposed, 8.0)
        unfaced = await loop.look(7.0, pose={"x": 0.0, "y": 0.0})
        out["unfaced"] = await still(agent, unfaced, 8.0)
        out["default_role"] = await server.call("remember", {"look": k4, "still": {"within_m": 8.0}, "detail": True})

        out["no_within"] = await agent.call("remember", {"look": k4, "still": {}})
        out["bad_from"] = await agent.call("remember", {"look": k4, "still": {"within_m": 5.0, "from": "r-nothing"}, "note": "must not land"})
        out["later_from"] = await agent.call("remember", {"look": k1, "still": {"within_m": 5.0, "from": k3}, "note": "must not land"})
        out["no_look"] = await server.call("remember", {"still": {"within_m": 5.0}, "note": "must not land"})
        out["after_refusals"] = await agent.call("recall", {"brief": True})

        many = [await loop.look(10.0 + step / 60.0) for step in range(51)]
        out["too_long"] = await agent.call("remember", {"look": many[-1], "still": {"within_m": 5.0, "from": many[0]}})
        out["just_fits"] = await agent.call("remember", {"look": many[-1], "still": {"within_m": 5.0, "from": many[1]}, "detail": True})

        await agent.call("remember", {"look": many[-1], "note": "goal: the blue door"})
        await agent.call("remember", {"look": k1, "note": "plan: try the hall, written last about an early look"})
        out["brief"] = await agent.call("recall", {"brief": True, "detail": True})
    ledger = sqlite3.connect(f"file:{(place / 'ledger.sqlite').as_posix()}?mode=ro", uri=True)
    out["rows"] = ledger.execute("SELECT look, valid_from, evidence, run FROM claims WHERE attribute = 'loci.still'").fetchall()
    ledger.close()
    return out


async def notes_scenario(root: Path) -> dict:
    """The agent names a person once, then writes how close they came only in a note; a later note is from a look turned away."""
    out: dict = {}
    place, files = root / "place", root / "files"
    files.mkdir(parents=True)
    async with connect(serve_argv(place, files, producer="loop")) as server, connect(serve_argv(place, recorded=True)) as agent:
        loop = Loop(server, files)
        k0 = await loop.look(0.0, setup=SETUP)
        out["person"] = (await see(agent, k0, thing("person", 3.0, dynamics="mobile")))[0]
        out["k1"] = await loop.look(0.001)
        written = await agent.call("remember", {"look": out["k1"], "note": "the person is 0.9 m ahead now", "detail": True})
        assert written.error is None, written.error
        away = await loop.look(0.002, pose=AWAY)
        await agent.call("remember", {"look": away, "note": "turned away, the person is behind me"})
        out["answer"] = await agent.call("recall", {"id": out["person"], "detail": True})
        forgotten = await agent.call("forget", {"observation": written.data["observation"], "reason": "misjudged"})
        assert forgotten.error is None, forgotten.error
        out["after_forget"] = await agent.call("recall", {"id": out["person"], "detail": True})
    return out


def play(scenario) -> dict:
    root = Path(tempfile.mkdtemp(prefix="loci-still-"))
    ROOTS.append(root)
    return run(scenario(root))


@cache
def day() -> dict:
    return play(day_scenario)


@cache
def shapes() -> dict:
    return play(shapes_scenario)


@cache
def noted() -> dict:
    return play(notes_scenario)


def test_a_sighting_written_only_in_a_note_comes_back_with_the_thing():
    # Contract (docs/agents.md, recall): a thing's answer lists the notes of the looks that had it in view, each by its look.
    t = noted()
    assert "the person is 0.9 m ahead now" in t["answer"].text and "k1.png" in t["answer"].text
    assert t["answer"].data["items"][0]["notes"][0]["look"] == t["k1"] and t["answer"].data["items"][0]["notes_more"] == 0


def test_a_note_from_a_look_turned_away_stays_out_of_the_thing():
    assert "turned away" not in noted()["answer"].text


def test_forget_takes_a_note_back_out_of_the_thing():
    assert "0.9 m ahead" not in noted()["after_forget"].text and "notes" not in noted()["after_forget"].data["items"][0]


def test_a_thing_kept_in_view_stays_believed_for_a_day_on_a_still_every_few_hours():
    # Contract (docs/agents.md, presence): each still restarts the decay at the level the last event left: .95, 2 hours (tau 24 h) after the last still.
    t = day()
    assert t["at_30h_mug"]["p_present"] == pytest.approx(0.95 * math.exp(-2 / 24), abs=5e-3)
    assert t["at_30h_mug"]["still_at"] == stamp(28.0) and t["at_30h_mug"]["last_seen"] == stamp(0.0) and t["at_30h_mug"]["seen"] == 1


@pytest.mark.parametrize("name", ["book", "crate"])
def test_what_was_out_of_view_or_too_far_decays_as_if_nothing_was_said(name):
    # Contract: only the looks' cones cut to within_m hold a thing: .95, 30 hours with tau 24 h.
    t = day()
    assert t[f"at_30h_{name}"]["p_present"] == pytest.approx(0.95 * math.exp(-30 / 24), abs=5e-3) and "still_at" not in t[f"at_30h_{name}"]


def test_a_mobile_thing_is_never_held_and_a_thing_found_missing_is_not_revived():
    # Contract: a still vouches only for what stays put, and a thing under P_GONE stays gone however many stills follow.
    t = day()
    assert "still_at" not in t["at_30h_person"] and t["at_30h_person"]["p_present"] < 0.01
    assert "still_at" not in t["at_30h_keys"] and t["at_30h_keys"]["p_present"] < 0.2
    assert [line_of(reply) for reply in t["stills"]] == [f"Still over 1 look: {t['mug']}, {t['lamp']}."] * 3 + [f"Still over 1 look: {t['mug']}."] * 4, "never the keys"


def test_not_finding_a_thing_outweighs_the_stills_before_it_and_the_stills_after_it_do_not_bring_it_back():
    # Contract (PAY-PER-CHANGE §3.4): a still never overrides a `not_seen`; three misses take the lamp under P_GONE though stills held it until then.
    t = day()
    assert t["at_30h_lamp"]["p_present"] < 0.2 and t["at_30h_lamp"]["still_at"] == stamp(12.0)
    assert [event["time"] for event in t["at_30h_lamp"]["events"] if event["event"] == "gone"] == [stamp(14.0)], "tau learned from that gone is 12 h: .95, .58, then .19"


def test_forgetting_a_still_undoes_it():
    # Contract: corrections are new claims; the last still is withdrawn and the one before it counts.
    t = day()
    assert t["after_forget"]["still_at"] == stamp(24.0) and t["after_forget"]["p_present"] == pytest.approx(0.95 * math.exp(-6 / 24), abs=5e-3)


def test_an_as_of_before_the_first_still_does_not_know_it_and_stale_counts_a_still_as_a_check():
    t = day()
    assert "still_at" not in t["before_any_still"] and t["before_any_still"]["p_present"] == pytest.approx(0.95 * math.exp(-3 / 24), abs=5e-3)
    stale = [item["id"] for item in t["stale"].data["items"]]
    assert t["mug"] not in stale and t["book"] in stale and t["crate"] in stale


def test_a_stretch_writes_one_claim_per_look_and_says_it_on_its_own_line():
    # Contract: `from` covers the looks from that one through `look`, and the reply says how many; each look carries its own claim.
    t = shapes()
    nearest = t["things"][::-1]
    assert line_of(t["stretch"]) == f"Still over 3 looks: {', '.join(nearest[:3])} and 2 more."
    assert t["stretch"].data["still"] == {"looks": 3, "held": nearest, "count": 5, "no_view": 0}
    said = {look: [row for row in t["legends"][look].data["annotations"] if row["attribute"] == "loci.still"] for look in t["looks"]}
    assert [len(said[look]) for look in t["looks"]] == [0, 1, 1, 1, 0] and said[t["looks"][2]][0]["value"] == {"within_m": 8.0}


def test_each_look_of_a_stretch_carries_its_own_time_and_its_own_files():
    # Contract (STORE §12): the claim of a look is at that look's time and holds the evidence of that look's files.
    t = shapes()
    rows = [(look, datetime.fromisoformat(valid_from), json.loads(evidence)) for look, valid_from, evidence, run in t["rows"] if run == t["stretch"].data["observation"]]
    assert rows == [(look, START + timedelta(hours=hours), [t["legends"][look].data["files"][0]["evidence"]])
                    for hours, look in ((1.0, t["looks"][1]), (2.0, t["looks"][2]), (3.0, t["looks"][3]))], "and all three are one run"


def test_more_than_three_held_are_three_named_nearest_first_and_a_count():
    t = shapes()
    assert line_of(t["crowd"]) == f"Still over 1 look: {', '.join(t['things'][::-1][:3])} and 2 more."


def test_a_still_about_an_older_look_says_what_it_held_though_a_newer_still_came_first():
    t = shapes()
    assert line_of(t["older"]) == line_of(t["crowd"])


def test_what_the_call_names_is_not_said_to_have_matched():
    # Contract (PAY-PER-CHANGE §3.2): `seen` the door with `still`: the door changed and the rest matched.
    t = shapes()
    cup, *rest = t["things"]
    assert set(t["named_in_call"].data["still"]["held"]) == set(rest) and cup not in line_of(t["named_in_call"])


def test_a_view_of_nothing_says_so_and_a_view_loci_cannot_place_says_unknown():
    t = shapes()
    assert line_of(t["nothing"]) == "Still over 1 look: nothing remembered was in view within that range." and t["nothing"].data["still"]["no_view"] == 0
    for name in "unposed", "unfaced":
        assert line_of(t[name]) == "Still over 1 look: unknown (no pose or no sensor, so memory cannot place those views)."
        assert t[name].data["still"]["no_view"] == 1


def test_the_default_role_takes_still_beside_a_look_and_its_cone_clause_does_not_repeat_what_the_still_named():
    # Contract: said once; the recorded role has no cone clause.
    t = shapes()
    assert t["default_role"].error is None and line_of(t["default_role"]).startswith("Still over 1 look: ")
    held = set(t["default_role"].data["still"]["held"])
    assert held and not held & {item["id"] for item in t["default_role"].data["in_cone"]}


@pytest.mark.parametrize("name, code, where", [("no_within", "missing_field", "still.within_m"), ("bad_from", "unknown_look", "still.from"),
                                               ("later_from", "invalid_field", "still.from"), ("no_look", "invalid_field", "still"),
                                               ("too_long", "invalid_field", "still.from")])
def test_each_refusal_says_where(name, code, where):
    t = shapes()
    assert t[name].error and (t[name].error["error"], t[name].error["where"]) == (code, where)


def test_a_refused_still_writes_nothing_and_fifty_looks_fit_in_one_call():
    # Contract: every call is one run, all or nothing.
    t = shapes()
    assert "must not land" not in t["after_refusals"].text
    assert t["just_fits"].error is None and t["just_fits"].data["still"]["looks"] == 50


def test_the_brief_quotes_the_note_written_last():
    # Contract: the agent's latest thinking, by when it was written, not by the look it cites.
    t = shapes()
    assert "plan: try the hall, written last about an early look" in t["brief"].text and "goal: the blue door" not in t["brief"].text
    assert t["brief"].data["note"]["text"] == "plan: try the hall, written last about an early look"
