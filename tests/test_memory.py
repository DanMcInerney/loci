"""Memory: the opening rules, atomic writes, forget in its three forms and restoring, the files of a look and their content dedup,
the claim list kept in memory, and the cache of derived beliefs."""
from __future__ import annotations

import json
import os
import sqlite3
import subprocess
import sys
import time
from itertools import pairwise
from pathlib import Path

import pytest

import loci
from loci import claims, contract, derive, ledger, questions, remembered, server, stamps
from loci.errors import LociError
from loci.ledger import Ledger

T0 = 1_767_600_000.0
MUG = {"id": "new", "kind": "mug", "at": {"x": 1, "y": 2, "sigma_m": 0.1}}


def sql(place: Path, query: str, *args):
    connection = sqlite3.connect(f"{(place / 'ledger.sqlite').as_uri()}?mode=ro", uri=True)
    try:
        return connection.execute(query, args).fetchall()
    finally:
        connection.close()


def counts(place: Path) -> tuple[int, int, int]:
    return tuple(sql(place, f"SELECT count(*) FROM {table}")[0][0] for table in ("runs", "claims", "evidence"))


def fresh(place: Path) -> list[claims.Claim]:
    opened = Ledger.open(place / "ledger.sqlite")
    try:
        return claims.read(opened)
    finally:
        opened.close()


def listing(place: Path) -> list[str]:
    """Every file under a place, by relative path."""
    return sorted(path.relative_to(place).as_posix() for path in place.rglob("*") if path.is_file())


def refused(call, *args, **kwargs) -> LociError:
    with pytest.raises(LociError) as error:
        call(*args, **kwargs)
    return error.value


# --- the opening rules (BUILD-PLAN §1.1) --------------------------------------------------------------------------------------

def test_a_missing_path_becomes_a_place_with_its_parents(tmp_path):
    with loci.open(tmp_path / "deep" / "er" / "home") as mem:
        assert mem.root.is_dir()
    home = tmp_path / "deep" / "er" / "home"
    assert sorted(path.name for path in home.iterdir() if path.suffix != ".sqlite-wal" and not path.name.endswith(("-wal", "-shm"))) \
        == ["ledger.sqlite", "place.json"]
    assert json.loads((home / "place.json").read_text()) == {"format": "loci-place", "schema": 3}


def test_an_empty_folder_becomes_a_place_and_a_place_reopens_with_its_memory(tmp_path):
    (tmp_path / "empty").mkdir()
    with loci.open(tmp_path / "empty") as mem:
        handle = mem.remember({"seen": [MUG]}).data["handles"][0]
    with loci.open(tmp_path / "empty", create=False) as again:
        assert {claim.subject for claim in again.claims} == {handle}


def test_a_schema_1_place_is_old_and_not_opened(tmp_path):
    (tmp_path / "old").mkdir()
    (tmp_path / "old" / "place.json").write_text('{"format": "loci-place", "schema": 1}')
    (tmp_path / "old" / "ledger.sqlite").write_bytes(b"not read")
    error = refused(loci.open, tmp_path / "old")
    assert error.code == "old_place" and "pre-plug-and-play" in error.allowed[0]
    assert (tmp_path / "old" / "ledger.sqlite").read_bytes() == b"not read"


def test_a_schema_2_place_is_old_and_not_opened_and_names_the_commit_that_opens_it(tmp_path):
    (tmp_path / "old").mkdir()
    (tmp_path / "old" / "place.json").write_text('{"format": "loci-place", "schema": 2}')
    (tmp_path / "old" / "ledger.sqlite").write_bytes(b"not read")
    error = refused(loci.open, tmp_path / "old")
    assert error.code == "old_place" and "19 October 2026" in error.message and error.allowed == ["open it with loci at commit 6832db6"]
    assert (tmp_path / "old" / "ledger.sqlite").read_bytes() == b"not read"


def test_a_folder_that_is_not_a_place_is_never_littered(tmp_path):
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs" / "notes.txt").write_text("mine")
    assert refused(loci.open, tmp_path / "docs").code == "not_a_place"
    assert [path.name for path in (tmp_path / "docs").iterdir()] == ["notes.txt"]
    (tmp_path / "file.txt").write_text("a file")
    assert refused(loci.open, tmp_path / "file.txt").code == "not_a_place"
    (tmp_path / "other").mkdir()
    (tmp_path / "other" / "place.json").write_text('{"format": "something-else", "schema": 2}')
    assert refused(loci.open, tmp_path / "other").code == "not_a_place"
    (tmp_path / "broken").mkdir()
    (tmp_path / "broken" / "place.json").write_text("{")
    assert refused(loci.open, tmp_path / "broken").code == "not_a_place"


def test_create_false_refuses_a_missing_path_and_creates_nothing(tmp_path):
    error = refused(loci.open, tmp_path / "nowhere", create=False)
    assert error.code == "not_a_place" and not (tmp_path / "nowhere").exists()
    (tmp_path / "empty").mkdir()
    assert refused(loci.open, tmp_path / "empty", create=False).code == "not_a_place"
    assert list((tmp_path / "empty").iterdir()) == []


def test_create_refuses_an_existing_place(tmp_path):
    loci.create(tmp_path / "home").close()
    assert refused(loci.create, tmp_path / "home").code == "already_a_place"
    assert refused(loci.Memory.create, tmp_path / "home").code == "already_a_place"


def test_a_place_closed_by_its_writer_opens_read_only_without_adding_a_file_or_changing_a_byte(tmp_path):
    home = tmp_path / "home"
    with loci.open(home) as writer:
        handle = writer.remember({"seen": [MUG]}).data["handles"][0]
    before = listing(home)
    ledger_bytes = (home / "ledger.sqlite").read_bytes()
    with loci.Memory.open_readonly(home, live=False) as reader:
        assert reader.producer == "reader" and {claim.subject for claim in reader.claims} == {handle}
        assert reader.recall({"what": "mug"}).data["items"][0]["id"] == handle
    assert listing(home) == before == ["ledger.sqlite", "place.json"]
    assert (home / "ledger.sqlite").read_bytes() == ledger_bytes


def test_a_live_read_only_open_follows_the_writer_that_has_the_place_and_adds_no_file(tmp_path):
    home = tmp_path / "home"
    with loci.open(home) as writer:
        mug = writer.remember({"seen": [MUG]}).data["handles"][0]
        before = listing(home)
        assert "ledger.sqlite-wal" in before                            # the writer is there: the explorer opens live exactly then
        with loci.Memory.open_readonly(home, live=True) as reader:
            assert {claim.subject for claim in reader.claims} == {mug}
            pen = writer.remember({"seen": [{"id": "new", "kind": "pen", "at": {"x": 3, "y": 4, "sigma_m": 0.1}}]}).data["handles"][0]
            assert [item["id"] for item in reader.recall({"what": "pen"}).data["items"]] == [pen]
        assert listing(home) == before


def test_a_write_through_a_read_only_place_is_refused_before_anything_is_written(tmp_path):
    home = tmp_path / "home"
    with loci.open(home) as writer:
        run = writer.remember({"seen": [MUG]}).data["observation"]
    for live in (False, True):
        with loci.Memory.open_readonly(home, live=live) as reader:
            for write in (lambda: reader.remember({"seen": [MUG]}), lambda: reader.forget({"observation": run, "reason": "a test"})):
                error = refused(write)
                assert error.code == "read_only" and error.code in contract.ERRORS and error.where == str(home / "ledger.sqlite")
            with pytest.raises(sqlite3.OperationalError, match="readonly"):         # and SQLite itself refuses what bypasses the API
                reader.ledger.connection.execute("INSERT INTO meta (key, value) VALUES ('x', 'y')")
    assert counts(home) == (1, 3, 0)
    with loci.open(home, create=False) as writer:                          # the place still takes a writer
        assert writer.remember({"seen": [MUG]}).data["observation"]


def test_read_only_opening_refuses_what_open_refuses_and_creates_nothing(tmp_path):
    assert refused(loci.Memory.open_readonly, tmp_path / "nowhere", live=False).code == "not_a_place"
    assert not (tmp_path / "nowhere").exists()
    (tmp_path / "empty").mkdir()
    assert refused(loci.Memory.open_readonly, tmp_path / "empty", live=False).code == "not_a_place"
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs" / "notes.txt").write_text("mine")
    assert refused(loci.Memory.open_readonly, tmp_path / "docs", live=True).code == "not_a_place"
    (tmp_path / "old").mkdir()
    (tmp_path / "old" / "place.json").write_text('{"format": "loci-place", "schema": 2}')
    (tmp_path / "old" / "ledger.sqlite").write_bytes(b"not read")
    assert refused(loci.Memory.open_readonly, tmp_path / "old", live=False).code == "old_place"
    (tmp_path / "bare").mkdir()
    (tmp_path / "bare" / "place.json").write_text('{"format": "loci-place", "schema": 3}')
    assert refused(loci.Memory.open_readonly, tmp_path / "bare", live=False).code == "not_a_place"      # a place with no ledger is not made one
    assert listing(tmp_path) == ["bare/place.json", "docs/notes.txt", "old/ledger.sqlite", "old/place.json"]
    loci.create(tmp_path / "home").close()
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(ledger, "SCHEMA_VERSION", 0)                          # the ledger on disk is a newer schema than this loci knows
        assert refused(loci.Memory.open_readonly, tmp_path / "home", live=False).code == "unsupported_schema"


def test_a_place_json_without_its_ledger_gets_an_empty_ledger(tmp_path):
    loci.create(tmp_path / "home").close()
    for name in ("ledger.sqlite", "ledger.sqlite-wal", "ledger.sqlite-shm"):
        (tmp_path / "home" / name).unlink(missing_ok=True)
    with loci.open(tmp_path / "home", create=False) as mem:
        assert mem.claims == []


def test_a_ledger_of_a_newer_schema_is_refused_with_a_documented_code(tmp_path, monkeypatch):
    loci.create(tmp_path / "home").close()
    monkeypatch.setattr(ledger, "SCHEMA_VERSION", 0)                          # the ledger on disk is schema 2: newer than this loci knows
    error = refused(loci.open, tmp_path / "home", create=False)
    assert error.code == "unsupported_schema" and error.code in contract.ERRORS
    assert error.where == str(tmp_path / "home" / "ledger.sqlite") and "another loci" in error.allowed[0]
    monkeypatch.setattr(ledger, "SCHEMA_VERSION", 3)                          # and a ledger older than this loci's is no more opened
    assert refused(loci.open, tmp_path / "home", create=False).code == "unsupported_schema"


def test_a_tilde_is_expanded(tmp_path, monkeypatch):
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("USERPROFILE", str(tmp_path))
    with loci.open("~/.loci/home") as mem:
        assert mem.root == tmp_path / ".loci" / "home"


def test_the_runs_say_who_wrote_and_share_one_session_per_memory(tmp_path):
    with loci.open(tmp_path / "home", producer="agent", model="claude-x") as mem:
        mem.remember({"note": "one"})
        mem.remember({"note": "two"})
    with loci.open(tmp_path / "home", producer="person") as again:
        again.remember({"note": "three"})
    rows = sql(tmp_path / "home", "SELECT producer, model, session, params FROM runs ORDER BY started_at")
    assert [row[0] for row in rows] == ["agent", "agent", "person"] and rows[0][1] == "claude-x" and rows[2][1] is None
    assert rows[0][2] == rows[1][2] != rows[2][2]
    assert {json.loads(row[3])["tool"] for row in rows} == {"remember"}


# --- remember ------------------------------------------------------------------------------------------------------------------

def test_the_reply_names_the_run_the_handles_and_what_was_created(memory):
    reply = memory.remember({"time": "2026-12-14T09:40:05Z", "region": "kitchen", "seen": [MUG, {"id": "hall", "state": "clear"}]})
    mug, hall = reply.data["handles"]
    kitchen = reply.data["created"][0]["handle"]
    assert [(made["name"], made["from"]) for made in reply.data["created"]] == [("kitchen", "region"), ("hall", "seen")]
    assert reply.data["created"][1]["handle"] == hall and kitchen not in (mug, hall)
    assert reply.data["observation"] in reply.text and mug in reply.text and hall in reply.text
    assert reply.data["time"] == "2026-12-14T09:40:05Z" and reply.data["observation"].startswith("r-")
    assert len(reply.data["recorded_at"]) == len("2026-12-14T09:40:05.000000Z")
    assert reply.data["changes"] == [] and reply.data["hints"] == [] and reply.data["conflicts"] == []
    note = memory.remember({"note": "just a note"})
    assert note.data["handles"] == [] and note.data["observation"] in note.text


def test_a_second_remember_of_a_known_thing_is_not_new(memory):
    mug = memory.remember({"seen": [MUG]}).data["handles"][0]
    reply = memory.remember({"seen": [{"id": mug.upper(), "state": "full"}]})
    assert reply.data["handles"] == [mug] and "(new)" not in reply.text.splitlines()[0]


def test_keyword_arguments_work_like_a_dict_and_detail_is_ignored(memory):
    reply = memory.remember(note="by keyword", pose={"x": 1, "y": 2, "yaw_deg": 0}, detail=True)
    assert reply.data["handles"] == [] and {claim.attribute for claim in memory.claims} == {"loci.note", "loci.pose"}
    assert refused(memory.remember, ["not", "a", "dict"]).code == "invalid_field"


def test_an_invalid_observation_writes_nothing(memory, tmp_path):
    before = counts(tmp_path / "home")
    for bad in ({}, {"seen": [{"id": "mug-ffff"}]}, {"note": "x", "colour": 1}, {"seen": [{"id": "new", "kind": "m", "at": {"up_m": 1}}]}):
        assert isinstance(refused(memory.remember, bad), LociError)
    assert counts(tmp_path / "home") == before and memory.claims == []


def test_a_failure_in_the_middle_of_the_write_leaves_no_trace(memory, tmp_path, monkeypatch):
    memory.remember({"seen": [MUG]})
    before, listed = counts(tmp_path / "home"), list(memory.claims)
    real, calls = ledger.Writer.claim, []

    def failing(self, row):
        calls.append(row["attribute"])
        if len(calls) == 3:
            raise RuntimeError("disk full")
        return real(self, row)
    monkeypatch.setattr(ledger.Writer, "claim", failing)
    with pytest.raises(RuntimeError):
        memory.remember({"note": "n", "seen": [{"id": "new", "kind": "pen"}], "region": "attic"})
    monkeypatch.undo()
    assert len(calls) == 3 and counts(tmp_path / "home") == before and memory.claims == listed
    assert fresh(tmp_path / "home") == memory.claims
    assert memory.remember({"note": "still works"}).data["observation"]


def test_a_time_in_the_past_keeps_the_claim_list_in_world_order(memory):
    memory.remember({"time": T0 + 100, "note": "later"})
    memory.remember({"time": T0, "note": "earlier"})
    assert [claim.value for claim in memory.claims] == ["earlier", "later"]
    assert fresh(memory.root) == memory.claims


def two_mugs(mem: loci.Memory, when: float) -> loci.Reply:
    """Two mugs 0.3 m apart, looked at a minute apart: the second remember's reply hints that they may be one."""
    mem.remember({"time": when, "seen": [{"id": "new", "kind": "mug", "at": {"x": 1, "y": 1, "sigma_m": 0.1}}]})
    return mem.remember({"time": when + 60, "seen": [{"id": "new", "kind": "mug", "at": {"x": 1.3, "y": 1, "sigma_m": 0.1}}]})


def test_the_hints_of_a_reply_are_judged_at_the_observations_time_not_the_wall_clock(tmp_path, monkeypatch):
    """A replay or a backfill is stamped weeks or months back: its mugs were fresh when seen, so the reply hints, whatever the
    clock says now. A recall asks about now (edge rule E10) and sees them faded."""
    with loci.open(tmp_path / "today") as mem:
        today = two_mugs(mem, T0)
    real = time.time
    monkeypatch.setattr(time, "time", lambda: real() + 200 * 86_400)                       # the wall clock, months on
    with loci.open(tmp_path / "later") as mem:
        later = two_mugs(mem, T0)
        faded = mem.recall({"brief": True, "as_of": T0 + 30 * 86_400}).data["hints"]
    (hint,) = today.data["hints"]
    assert [(h["distance_m"], h["within_m"], h["why"]) for h in later.data["hints"]] == \
        [(hint["distance_m"], hint["within_m"], hint["why"])] and "never seen together" in hint["why"]
    assert len(later.text.splitlines()) == len(today.text.splitlines()) == 2 and later.text.splitlines()[1].startswith("Hints:")
    assert faded == [], "a month on, a day-long prior has faded both mugs: the recall, unlike the reply, asks about then"


# --- numbers beyond the limits -------------------------------------------------------------------------------------------------

def test_a_huge_doubt_is_refused_before_anything_is_written_and_the_largest_allowed_ones_fuse_and_answer(tmp_path):
    """sigma_m 1e160 on two estimates made the variance infinite and the fusion divide by zero after the write had landed, so
    every later call on the place failed, restarts included."""
    limit = contract.MAX_M
    with loci.open(tmp_path / "home") as mem:
        before = counts(mem.root)
        for sigma in (1e160, 1e154, limit + 1):
            error = refused(mem.remember, {"seen": [{"id": "new", "kind": "mug", "at": {"x": 1, "y": 2, "sigma_m": sigma}}]})
            assert (error.code, error.where) == ("invalid_field", "seen[0].at.sigma_m")
        for given in ({"pose": {"x": 0, "y": 0, "yaw_deg": 0}, "seen": [{"id": "new", "kind": "mug", "at": {"ahead_m": 1e155}}]},
                      {"pose": {"x": 1e160, "y": 0}}, {"seen": [{"id": "new", "kind": "mug", "size_m": {"w": 1e160}}]}):
            assert refused(mem.remember, given).code == "invalid_field"
        assert counts(mem.root) == before and mem.claims == []
        mug = mem.remember({"time": T0, "seen": [{"id": "new", "kind": "mug", "at": {"x": limit, "y": -limit, "sigma_m": limit}}]}).data["handles"][0]
        edge = {"x": -limit, "y": limit, "yaw_deg": 360, "sigma_m": limit, "yaw_sigma_deg": 360}
        for step in range(3):                                              # more estimates, at the edge of every limit
            mem.remember({"time": T0 + step + 1, "self": edge, "seen": [{"id": mug, "at": {"ahead_m": limit, "left_m": -limit, "sigma_m": limit}},
                                                                         {"id": "new", "kind": "pen", "at": {"x": limit, "y": limit, "sigma_m": limit}}]})
        replies = [mem.recall({"id": mug}), mem.recall({"brief": True}), mem.recall({"what": "mug"}), mem.recall({"self": True}),
                   mem.recall({"near": {"x": 0, "y": 0}, "radius_m": limit}), mem.recall({"stale": "1h"})]
        assert all(json.loads(server.dumps(reply.data)) for reply in replies)       # strict JSON: no Infinity, no NaN
        assert mem.forget({"id": mug, "reason": "test"}).data["forgot"] > 0
        assert mem.recall({"brief": True}).text


def test_an_unwrapped_yaw_past_one_turn_is_taken_and_places_a_thing_where_the_wrapped_heading_does(tmp_path):
    """A robot's yaw counter may run past 360 degrees; the agent should not have to wrap it."""
    places = []
    for name, heading in (("wrapped", 5.0), ("unwrapped", 725.0), ("negative", -715.0)):
        with loci.open(tmp_path / name) as mem:
            mug = mem.remember({"time": T0, "pose": {"x": 1, "y": 2, "yaw_deg": heading},
                                "seen": [{"id": "new", "kind": "mug", "at": {"ahead_m": 10, "left_m": 2}}]}).data["handles"][0]
            position = mem.recall({"id": mug, "as_of": T0}).data["items"][0]["position"]
            places.append((position["x"], position["y"]))
    assert all(abs(a - b) < 1e-6 for other in places[1:] for a, b in zip(places[0], other, strict=True)), places


def test_a_record_that_already_holds_absurd_doubts_still_answers(tmp_path):
    """A place written before the limits can hold sigma_m 1e160 (twice) or ahead_m 2e155: it answers, restarts included."""
    place = tmp_path / "old"
    with loci.open(place) as mem:
        mem.remember({"time": T0, "note": "made"})
    record = Ledger.open(place / "ledger.sqlite")
    when = stamps.parse(T0, "t")
    with record.write() as w:
        w.run({"id": "r-old", "producer": "agent", "params": {}})

        def say(subject, attribute, value, uncertainty=None):
            w.claim({"id": f"c-{len(say.rows):04d}", "subject": subject, "attribute": attribute, "kind": "observation", "value": value,
                     "uncertainty": uncertainty, "valid_from": when, "run": "r-old"})
            say.rows.append(attribute)
        say.rows = []
        say("self", "loci.pose", {"frame": "map", "x": 0, "y": 0, "yaw_deg": 0})
        for handle in ("mug-1a2b", "pen-1a2b"):
            say(handle, "loci.seen", {})
            say(handle, "loci.kind", handle[:3])
        for _ in range(2):
            say("mug-1a2b", "loci.position", {"x": 1, "y": 2, "frame": "map"}, {"sigma_m": 1e160})
        say("pen-1a2b", "loci.position", {"ahead_m": 2e155, "left_m": 0}, None)
        say("pen-1a2b", "loci.position", {"ahead_m": 2e155, "left_m": 1e155}, None)
    record.close()
    for restart in range(2):                                               # and again after a restart
        with loci.open(place) as mem:
            for reply in (mem.recall({"id": "mug-1a2b"}), mem.recall({"id": "pen-1a2b"}), mem.recall({"brief": True}),
                          mem.recall({"near": {"x": 1, "y": 2}, "radius_m": 5})):
                json.loads(server.dumps(reply.data))
            if not restart:
                assert mem.remember({"seen": [{"id": "mug-1a2b", "at": {"x": 1, "y": 2, "sigma_m": 0.5}}]}).data["observation"]
                assert mem.forget({"claim": "c-0000", "reason": "x"}).data["forgot"] == 1


@pytest.mark.parametrize("failing", ["derive", "reply"])
def test_a_remember_that_cannot_be_derived_or_answered_is_rolled_back_and_nothing_is_written(memory, monkeypatch, failing):
    """tool_failed says nothing was written: a run is kept only once the state it leaves and its reply exist."""
    memory.remember({"time": T0, "seen": [MUG]})
    before, listed, tip = counts(memory.root), list(memory.claims), memory.ledger.tip()

    def boom(*args, **kwargs):
        raise ZeroDivisionError("boom")
    monkeypatch.setattr(derive if failing == "derive" else remembered, "derive" if failing == "derive" else "remembered", boom)
    with pytest.raises(ZeroDivisionError):
        memory.remember({"time": T0 + 1, "seen": [{"id": "new", "kind": "pen"}], "note": "n", "region": "attic"})
    monkeypatch.undo()
    assert counts(memory.root) == before and memory.claims == listed and memory.ledger.tip() == tip
    assert fresh(memory.root) == memory.claims
    assert memory.remember({"note": "still works"}).data["observation"] and memory.claims == fresh(memory.root)


# --- forget --------------------------------------------------------------------------------------------------------------------

def test_forget_an_observation_withdraws_all_it_said_and_forgetting_the_forget_restores_it(memory):
    keep = memory.remember({"time": T0, "note": "keep me"}).data["observation"]
    run = memory.remember({"time": T0 + 1, "seen": [MUG], "note": "wrong"}).data["observation"]
    all_claims = list(memory.claims)
    reply = memory.forget({"observation": run, "reason": "it was a shadow"})
    assert reply.data["forgot"] == 4 and len(reply.data["claims"]) == 4 and reply.data["observation"] != run
    assert reply.text == (f"Forgot 4 claims (observation {reply.data['observation']}); "
                          f"forget observation={reply.data['observation']} to undo.")
    assert {claim.run for claim in memory.claims} == {keep} and memory.claims == fresh(memory.root)
    again = refused(memory.forget, {"observation": run, "reason": "twice"})
    assert again.code == "already_forgotten" and "restore" in again.allowed[0]
    undo = memory.forget({"observation": reply.data["observation"], "reason": "no, it was real"})
    assert undo.data["forgot"] == 4
    assert memory.claims == all_claims and memory.claims == fresh(memory.root)


def test_forget_a_thing_withdraws_every_claim_about_it_and_the_same_as_that_names_it(memory):
    one = memory.remember({"time": T0, "seen": [MUG]}).data["handles"][0]
    two = memory.remember({"time": T0 + 1, "seen": [{"id": "new", "kind": "mug"}]}).data["handles"][0]
    three = memory.remember({"time": T0 + 2, "seen": [{"id": "new", "kind": "cup"}], "same": [[one, two]], "different": [[two, one]]}).data["handles"][0]
    reply = memory.forget({"id": one.upper(), "reason": "never existed"})
    gone = set(reply.data["claims"])
    assert gone and all(claim.id not in gone for claim in memory.claims)
    assert {claim.subject for claim in memory.claims} == {two, three}
    assert not [claim for claim in memory.claims if claim.attribute in ("loci.same_as", "loci.different")]
    assert refused(memory.forget, {"id": one, "reason": "again"}).code == "unknown_thing"          # nothing is left to name it
    assert memory.claims == fresh(memory.root)


def test_forget_one_claim_and_forget_a_retraction_restores_its_target(memory):
    reply = memory.remember({"time": T0, "seen": [MUG], "note": "n"})
    state = next(claim for claim in memory.claims if claim.attribute == "loci.note")
    gone = memory.forget({"claim": state.id, "reason": "wrong note"})
    assert gone.data["forgot"] == 1 and state not in memory.claims
    retraction = sql(memory.root, "SELECT id FROM claims WHERE retracts = ?", state.id)[0][0]
    assert refused(memory.forget, {"claim": state.id, "reason": "x"}).code == "already_forgotten"
    memory.forget({"claim": retraction, "reason": "it was right"})
    assert state in memory.claims and len(memory.claims) == 4 and memory.claims == fresh(memory.root)
    assert reply.data["handles"]


def test_forget_errors_say_what_is_wrong(memory):
    run = memory.remember({"seen": [MUG]}).data["observation"]
    for given in ({"reason": "x"}, {"observation": run, "id": "mug", "reason": "x"}, {"observation": run, "claim": "c-1", "id": "x", "reason": "x"}):
        error = refused(memory.forget, given)
        assert error.code == "one_target" and error.where == "forget" and error.allowed == ["observation", "id", "claim"]
    assert refused(memory.forget, {"observation": run}).code == "missing_field"
    assert refused(memory.forget, {"observation": run, "reason": ""}).code == "invalid_field"
    assert refused(memory.forget, {"observation": "r-nothing", "reason": "x"}).code == "unknown_observation"
    assert refused(memory.forget, {"claim": "c-nothing", "reason": "x"}).code == "unknown_claim"
    error = refused(memory.forget, {"id": "mug-ffff", "reason": "x"})
    assert error.code == "unknown_thing" and error.where == "id"
    assert refused(memory.forget, {"id": "no such name", "reason": "x"}).code == "unknown_thing"


def test_remember_forget_and_recall_offer_the_same_latest_things_when_a_reference_names_none(memory):
    """The things last claimed about, newest first, each once by its canonical handle (an alias is its thing): one owner
    (`Beliefs.latest_things`) for every reference that names no thing."""
    cup, mug = (memory.remember({"time": T0 + step, "seen": [{"id": "new", "kind": kind}]}).data["handles"][0]
                for step, kind in ((0, "cup"), (1, "mug")))
    twin = memory.remember({"time": T0 + 2, "seen": [{"id": "new", "kind": "lamp"}]}).data["handles"][0]
    other = memory.remember({"time": T0 + 3, "seen": [{"id": "new", "kind": "lamp"}]}).data["handles"][0]
    memory.remember({"time": T0 + 4, "same": [[twin, other]]})
    latest = memory.beliefs().latest_things()
    assert latest == [twin, mug, cup] and other not in latest
    offered = [refused(memory.forget, {"id": "nothing-ffff", "reason": "x"}).allowed,
               refused(memory.recall, {"id": "nothing-ffff"}).allowed,
               refused(memory.remember, {"time": T0 + 5, "seen": [{"id": "nothing-ffff"}]}).allowed[:3]]
    assert offered == [latest] * 3


@pytest.mark.parametrize("digits", ["0a1b", "00a1b", "00a1b2"])
def test_forgetting_a_handle_shaped_id_that_names_no_thing_offers_the_handles_of_its_kind_whatever_its_hex_length(memory, digits):
    aisles = memory.remember({"time": T0, "seen": [{"id": "new", "kind": "aisle"}, {"id": "new", "kind": "aisle"}]}).data["handles"]
    memory.remember({"time": T0 + 1, "seen": [{"id": "new", "kind": "door"}]})
    error = refused(memory.forget, {"id": f"AISLE-{digits}", "reason": "x"})
    assert error.code == "unknown_thing" and error.where == "id"
    assert error.allowed == sorted(aisles), "the kind's handles, not the latest ten of every kind"


def test_a_forget_is_its_own_run_and_the_record_only_grows(memory):
    run = memory.remember({"note": "x"}).data["observation"]
    before = counts(memory.root)
    forgot = memory.forget({"observation": run, "reason": "r"}).data["observation"]
    assert counts(memory.root) == (before[0] + 1, before[1] + 1, before[2])
    assert sql(memory.root, "SELECT json_extract(params, '$.tool') FROM runs WHERE id = ?", forgot) == [("forget",)]
    assert sql(memory.root, "SELECT attribute, kind, value FROM claims WHERE run = ?", forgot) == \
        [("loci.retract", "declaration", '{"reason": "r"}')]


# --- the files of a look --------------------------------------------------------------------------------------------------------

def looks_of(place: Path) -> list[dict]:
    return [{"id": row[0], "files": json.loads(row[1])} for row in sql(place, "SELECT id, files FROM looks ORDER BY recorded_at")]


def test_a_look_keeps_its_files_by_content_under_their_relative_posix_names(tmp_path, files):
    with loci.open(tmp_path / "home", files=files) as mem:
        reply = mem.remember({"files": ["k1.jpg", str(files / "sub" / ".." / "k2.jpg")]})
        assert [item["name"] for item in reply.data["files"]] == ["k1.jpg", "k2.jpg"]
        assert all(item["evidence"].startswith("e-") for item in reply.data["files"])
        assert str(files) not in reply.text and str(files) not in json.dumps(reply.data)
        assert sql(mem.root, "SELECT name, size FROM evidence ORDER BY name") == [("k1.jpg", 123), ("k2.jpg", 123)]
        assert mem.claims == [] and looks_of(mem.root) == [{"id": reply.data["observation"], "files": [
            {"evidence": item["evidence"], "name": item["name"], "sensor": None} for item in reply.data["files"]]}]
        stored = sql(mem.root, "SELECT path FROM evidence")[0][0]
        assert (mem.root / stored).is_file() and stored.startswith("evidence/")
        assert (mem.root / stored).read_bytes() == (files / "k1.jpg").read_bytes()


def test_the_same_bytes_in_two_looks_or_two_names_are_one_evidence_row_and_one_id(tmp_path, files):
    with loci.open(tmp_path / "home", files=files) as mem:
        first = mem.remember({"files": ["k1.jpg"]}).data["files"][0]["evidence"]
        again = mem.remember({"files": ["k1.jpg", "copy.jpg"]})
        assert [item["evidence"] for item in again.data["files"]] == [first, first]
        assert [item["name"] for item in again.data["files"]] == ["k1.jpg", "copy.jpg"], "each look keeps the names it was given"
        assert counts(mem.root) == (2, 0, 1)                                      # both calls wrote their run, nothing else wrote evidence
        assert sql(mem.root, "SELECT name FROM evidence") == [("k1.jpg",)]
        assert mem.remember({"files": [first]}).data["files"] == [{"name": "k1.jpg", "evidence": first}]      # an evidence id is a file too


def test_a_remember_refuses_a_file_that_is_outside_missing_too_large_or_without_a_folder_and_writes_nothing(tmp_path, files, monkeypatch):
    (tmp_path / "secret.txt").write_text("no")
    with loci.open(tmp_path / "home", files=files) as mem:
        for given, code, place in (("../secret.txt", "outside_files", "files[0]"), (str(tmp_path / "secret.txt"), "outside_files", "files[0]"),
                                   ("nothing.jpg", "not_found", "files[0]"), ("sub", "not_found", "files[0]"),
                                   ("e-ffffffffffffffff", "unknown_evidence", "files[0]")):
            error = refused(mem.remember, {"files": [given], "note": "x"})
            assert (error.code, error.where) == (code, place)
        assert refused(mem.remember, {"files": ["k1.jpg", "../secret.txt"]}).where == "files[1]"
        assert counts(mem.root) == (0, 0, 0) and looks_of(mem.root) == [], "a refused remember wrote something"
        monkeypatch.setattr(contract, "FILE_MAX_BYTES", 10)
        assert refused(mem.remember, {"files": ["k1.jpg"]}).code == "too_large"
        monkeypatch.undo()
        assert refused(mem.remember, {"files": []}).code == "invalid_field"
        assert refused(mem.remember, {"files": ["k2.jpg", "../nope"], "note": "x"}).code == "outside_files"
        assert counts(mem.root) == (0, 0, 0), "a refused remember kept a file"
    with loci.open(tmp_path / "plain") as plain:
        error = refused(plain.remember, {"files": ["k1.jpg"]})
        assert error.code == "no_files_folder" and "serve with --files DIR" in error.allowed


def test_a_look_does_not_follow_a_symlink_out_of_the_folder(tmp_path, files):
    (tmp_path / "secret.txt").write_text("no")
    try:
        os.symlink(tmp_path / "secret.txt", files / "link.txt")
    except (OSError, NotImplementedError):
        pytest.skip("this machine cannot make symlinks")
    with loci.open(tmp_path / "home", files=files) as mem:
        assert refused(mem.remember, {"files": ["link.txt"]}).code == "outside_files"


def test_every_claim_of_a_look_cites_it_and_holds_its_files_evidence(tmp_path, files):
    with loci.open(tmp_path / "home", files=files) as mem:
        reply = mem.remember({"seen": [MUG], "note": "n", "files": ["k1.jpg", "copy.jpg"]})
        (row,) = sql(mem.root, "SELECT id, run FROM evidence")
        assert row[1] == reply.data["observation"]
        assert {claim.evidence for claim in mem.claims} == {(row[0],)} and {claim.look for claim in mem.claims} == {reply.data["observation"]}
        assert fresh(mem.root) == mem.claims
        again = mem.remember({"note": "again", "files": [row[0], "k1.jpg"]})
        assert counts(mem.root)[2] == 1 and again.data["observation"] != reply.data["observation"]
        assert len(looks_of(mem.root)) == 2


def test_annotating_a_look_again_cites_it_and_holds_its_files_and_its_time(tmp_path, files):
    with loci.open(tmp_path / "home", files=files) as mem:
        first = mem.remember({"time": T0, "files": ["k1.jpg"], "seen": [MUG]}).data
        mug = first["handles"][0]
        mem.remember({"time": T0 + 500, "files": ["k2.jpg"], "note": "later"})
        again = mem.remember({"look": first["observation"], "seen": [{"id": mug, "state": "dusty"}]})
        assert again.data["look"] == first["observation"] and again.data["observation"] != first["observation"] and again.data["files"] == []
        (state,) = [claim for claim in mem.claims if claim.attribute == "loci.state"]
        assert (state.look, state.run, state.t) == (first["observation"], again.data["observation"], T0)
        assert state.evidence == tuple(item["evidence"] for item in first["files"])
        assert len(looks_of(mem.root)) == 2, "a re-annotation makes no look"
        assert mem.remember({"look": "k1.jpg", "note": "by name"}).data["look"] == first["observation"]


# --- the claim list and the cache -------------------------------------------------------------------------------------------

def test_the_claim_list_equals_a_fresh_read_after_every_kind_of_write(memory, files):
    mem = loci.open(memory.root.parent / "again", files=files)
    try:
        for index in range(5):
            mem.remember({"time": T0 + (3 - index) * 10, "seen": [MUG], "note": str(index), **({"files": ["k1.jpg"]} if index == 2 else {})})
        mem.remember({"files": ["k2.jpg"]})
        assert mem.claims == fresh(mem.root)
        mem.forget({"observation": mem.claims[-1].run, "reason": "r"})
        assert mem.claims == fresh(mem.root)
        assert [(c.t, c.recorded_at, c.id) for c in mem.claims] == sorted((c.t, c.recorded_at, c.id) for c in mem.claims)
    finally:
        mem.close()


def test_a_known_at_question_reads_the_record_once_and_keeps_nothing(memory, monkeypatch):
    first = memory.remember({"time": T0, "seen": [MUG]}).data
    memory.remember({"time": T0 + 1, "note": "later"})
    reads, real = [], claims.read
    monkeypatch.setattr(claims, "read", lambda ledger_, known_at=None: reads.append(known_at) or real(ledger_, known_at))
    kept = list(memory.claims)
    memory.recall({"brief": True, "known_at": first["recorded_at"]})
    assert reads == [first["recorded_at"]] and memory.claims == kept
    seen = memory.beliefs(known_at=first["recorded_at"])
    assert first["handles"][0] in seen.handles and len(reads) == 1             # the same question again used the cache


def test_beliefs_are_derived_once_per_state_and_the_cache_never_serves_a_stale_state(memory, monkeypatch):
    calls, real = [], derive.derive
    monkeypatch.setattr(derive, "derive", lambda *a, **k: calls.append((a[1], k.get("cut"))) or real(*a, **k))
    memory.remember({"time": T0 - 1, "note": "the first call derives the empty state too"})
    calls.clear()
    one = memory.remember({"time": T0, "seen": [MUG]})
    assert len(calls) == 1, "remember derives the state it leaves behind, and the next question reuses it"
    memory.recall({"brief": True})
    memory.recall({"what": "mug"})
    assert len(calls) == 1
    memory.recall({"brief": True, "as_of": T0 + 5})
    assert len(calls) == 2 and calls[-1] == (T0 + 5, True)
    memory.recall({"what": "mug", "as_of": T0 + 5})
    assert len(calls) == 2
    memory.recall({"what": "mug", "as_of": T0 + 6})
    assert len(calls) == 3
    two = memory.remember({"time": T0 + 10, "seen": [{"id": "new", "kind": "pen"}]})
    assert len(calls) == 4
    # forget then restore a run, then forget the other: equal-sized claim lists must not share a cached state
    gone = memory.forget({"observation": one.data["observation"], "reason": "r"}).data["observation"]
    after_one = memory.beliefs()
    assert one.data["handles"][0] not in after_one.handles and two.data["handles"][0] in after_one.handles
    memory.forget({"observation": gone, "reason": "undo"})
    memory.forget({"observation": two.data["observation"], "reason": "r2"})
    after_two = memory.beliefs()
    assert two.data["handles"][0] not in after_two.handles and one.data["handles"][0] in after_two.handles


def test_at_most_four_derived_states_are_kept(memory, monkeypatch):
    calls, real = [], derive.derive
    monkeypatch.setattr(derive, "derive", lambda *a, **k: calls.append(a[1]) or real(*a, **k))
    memory.remember({"time": T0, "note": "n"})
    calls.clear()
    for offset in range(6):
        memory.beliefs(as_of=T0 + offset)
    assert len(calls) == 6
    memory.beliefs(as_of=T0 + 5)
    memory.beliefs(as_of=T0 + 4)
    assert len(calls) == 6                                  # the latest few are kept
    memory.beliefs(as_of=T0)
    assert len(calls) == 7                                  # the oldest was dropped


def test_the_default_now_is_the_latest_stated_time_plus_the_real_time_since_it_was_written(memory):
    """A world stamped in the past keeps its own clock (it is not read as long gone); one stamped ahead too; as_of is as given."""
    import time as clock
    memory.remember({"time": T0, "note": "old"})
    assert T0 <= memory.beliefs().now <= T0 + 5
    ahead = clock.time() + 86_400
    memory.remember({"time": ahead, "note": "future"})
    assert ahead <= memory.beliefs().now <= ahead + 5
    assert memory.beliefs(as_of=T0).now == T0


# --- recall ---------------------------------------------------------------------------------------------------------------------

def test_recall_refuses_a_bad_question_as_invalid_recall_and_a_bad_time_as_invalid_time(memory):
    for bad, place in (({"limit": 0}, "recall.limit"), ({"limit": 51}, "recall.limit"), ({"colour": 1}, "recall.colour"),
                       ({"what": 5}, "recall.what"), ({"route": {"from": "a"}}, "recall.route.to"), ({"brief": "yes"}, "recall.brief")):
        error = refused(memory.recall, bad)
        assert (error.code, error.where) == ("invalid_recall", place), bad
    assert refused(memory.recall, {"as_of": "yesterday"}).code == "invalid_time"
    assert refused(memory.recall, {"known_at": "2026-13-01T00:00:00"}).code == "invalid_time"


def test_recall_passes_parsed_times_and_the_other_keys_to_the_questions(memory, monkeypatch):
    seen = []
    monkeypatch.setattr(questions, "answer", lambda b, question: seen.append((b.now, question)) or ("ok", {"form": "x"}))
    memory.recall({"what": "mug", "as_of": "2026-12-14T09:40:05Z", "known_at": "2026-12-14T09:40:06.5Z", "limit": 3, "detail": True})
    now, question = seen[0]
    assert now == 1_797_241_205.0 and question == {"what": "mug", "limit": 3, "as_of": 1_797_241_205.0,
                                                   "known_at": "2026-12-14T09:40:06.500000Z"}
    memory.recall(what="mug")
    assert seen[1][1] == {"what": "mug"}


def test_a_reply_text_is_cut_to_the_text_limit(memory, monkeypatch):
    monkeypatch.setattr(questions, "answer", lambda b, question: ("line\n" * 5_000, {"form": "x"}))
    reply = memory.recall({})
    assert len(reply.text) <= contract.TEXT_MAX and "cut" in reply.text


# --- more than one memory on a place -------------------------------------------------------------------------------------------

@pytest.fixture
def pair(tmp_path):
    """Two `Memory` objects on one place: what two `loci serve` processes on ~/.loci/home are (one connection each)."""
    first, second = loci.open(tmp_path / "shared"), loci.open(tmp_path / "shared")
    yield first, second
    first.close()
    second.close()


def test_each_memory_sees_what_the_other_wrote_without_a_restart(pair, tmp_path):
    a, b = pair
    made = a.remember({"time": T0, "seen": [MUG], "region": "kitchen", "note": "a was here"}).data
    mug = made["handles"][0]
    assert [item["id"] for item in b.recall({"what": "mug"}).data["items"]] == [mug]
    assert b.claims == a.claims == fresh(a.root)
    assert "a was here" in b.recall({"brief": True, "as_of": T0 + 5}).text
    b.remember({"time": T0 + 10, "seen": [{"id": mug, "state": "full"}], "not_seen": [{"in": "kitchen"}]})
    assert a.recall({"id": mug}).data["items"][0]["state"]["value"] == "full"
    assert a.claims == b.claims == fresh(a.root)
    a.forget({"observation": made["observation"], "reason": "mis-seen"})                    # what is in force changed in b too
    assert "a was here" not in b.recall({"brief": True, "as_of": T0 + 5}).text and b.claims == a.claims == fresh(a.root)
    assert refused(b.forget, {"observation": made["observation"], "reason": "twice"}).code == "already_forgotten"


def test_each_memory_names_the_evidence_the_other_stored(tmp_path, files):
    with loci.open(tmp_path / "shared", files=files) as a, loci.open(tmp_path / "shared", files=files) as b:
        mug = a.remember({"time": T0, "seen": [MUG]}).data["handles"][0]
        kept = a.remember({"files": ["k1.jpg"]}).data["files"][0]
        again = b.remember({"time": T0 + 1, "seen": [{"id": mug, "state": "dusty"}], "files": [kept["evidence"]]})
        assert again.data["handles"] == [mug]
        assert a.recall({"id": mug}).data["items"][0]["evidence"] == [{"id": kept["evidence"], "name": "k1.jpg"}]
        assert b.recall({"id": mug}).data["items"][0]["evidence"] == [{"id": kept["evidence"], "name": "k1.jpg"}]
        assert b.remember({"files": ["copy.jpg"]}).data["files"][0]["evidence"] == kept["evidence"]       # one id for one content, across memories


def test_two_memories_never_mint_one_handle_twice(pair, monkeypatch):
    """Each draws the same four hex digits first, as chance sometimes makes two processes do: the second must see the first's
    handle in the record, under the write lock, and draw again."""
    drawn = iter(["1a2b", "1a2b", "3c4d", "3c4d", "5e6f", "5e6f", "7a8b", "9c0d"])
    monkeypatch.setattr(claims.secrets, "token_hex", lambda nbytes: next(drawn))
    a, b = pair
    first = a.remember({"seen": [{"id": "new", "kind": "mug"}]}).data["handles"][0]
    second = b.remember({"seen": [{"id": "new", "kind": "mug"}]}).data["handles"][0]
    third = a.remember({"region": "attic", "seen": [{"id": "new", "kind": "mug"}]}).data["handles"][0]
    assert first == "mug-1a2b" and second == "mug-3c4d" and third == "mug-5e6f"
    assert len({claim.subject for claim in a.claims if claims.is_handle(claim.subject)}) == 4        # the three mugs and the attic
    b.recall({"brief": True})
    assert a.claims == b.claims == fresh(a.root)


def test_the_claim_list_is_read_again_only_when_the_record_moved_and_the_derive_cache_keeps_working(pair, monkeypatch):
    a, b = pair
    reads, derived = [], []
    real_read, real_derive = claims.read, derive.derive
    monkeypatch.setattr(claims, "read", lambda ledger_, known_at=None: reads.append(known_at) or real_read(ledger_, known_at))
    monkeypatch.setattr(derive, "derive", lambda *args, **kwargs: derived.append(args[1]) or real_derive(*args, **kwargs))
    for index in range(3):
        a.remember({"time": T0 + index, "seen": [MUG], "note": str(index)})
    a.recall({"brief": True})
    assert reads == [], "a memory that alone wrote to the place read nothing again"
    b.recall({"brief": True})
    assert reads == [None] and b.claims == a.claims
    before = len(derived)
    for _ in range(3):
        b.recall({"brief": True})
        b.recall({"what": "mug"})
    assert reads == [None] and len(derived) == before, "nothing moved: no read, and the derived beliefs are served from the cache"
    b.remember({"time": T0 + 9, "note": "b writes"})
    assert reads == [None] and "b writes" in [claim.value for claim in b.claims], "b's own write needed no read"
    a.recall({"what": "mug"})
    assert reads == [None, None] and a.claims == b.claims == fresh(a.root)


def test_the_tip_moves_with_every_write_that_lands_and_with_nothing_else(pair, files):
    a, _ = pair
    a.files = files.resolve()
    tips = [a.ledger.tip()]
    steps = (lambda: a.remember({"time": T0, "seen": [MUG]}), lambda: a.recall({"brief": True}), lambda: a.remember({"files": ["k1.jpg"]}),
             lambda: a.remember({"files": ["copy.jpg"]}),                   # a run and a look with no new evidence and no claims
             lambda: a.forget({"claim": a.claims[0].id, "reason": "r"}))
    for step in steps:
        step()
        tips.append(a.ledger.tip())
    assert [later != before for before, later in pairwise(tips)] == [True, False, True, True, True]
    assert all(later[index] >= before[index] for before, later in pairwise(tips) for index in range(3))


CROWD = """
import sys, loci
with loci.open(sys.argv[1]) as mem:
    for n in range(12):
        mem.remember({"seen": [{"id": "new", "kind": "mug", "at": {"x": n, "y": 0}}], "note": sys.argv[2]})
        mem.recall({"brief": True})
"""


def test_a_memory_sees_a_write_by_another_process_and_two_processes_writing_at_once_keep_every_thing_apart(tmp_path):
    """The case a host's global `mcp add` makes normal: two `loci serve` processes on one place."""
    place = tmp_path / "shared"
    with loci.open(place) as mine:
        mine.remember({"time": T0, "note": "mine"})
        done = subprocess.run([sys.executable, "-m", "loci.cli", "remember", str(place), "-", "--json"], capture_output=True, text=True,
                              input=json.dumps({"time": T0 + 1, "seen": [MUG], "note": "theirs"}), check=True)
        theirs = json.loads(done.stdout)["handles"]
        assert [item["id"] for item in mine.recall({"what": "mug"}).data["items"]] == theirs
        assert {claim.value for claim in mine.claims if claim.attribute == "loci.note"} == {"mine", "theirs"}
        writers = [subprocess.Popen([sys.executable, "-c", CROWD, str(place), name], stderr=subprocess.PIPE, text=True)
                   for name in ("one", "two")]
        for writer in writers:
            assert writer.wait(timeout=120) == 0, writer.stderr.read()
        things = mine.recall({"what": "mug", "limit": 50}).data["items"]
        assert len(things) == 1 + 2 * 12 and len({item["id"] for item in things}) == len(things)
        assert mine.claims == fresh(place) and len({claim.id for claim in mine.claims}) == len(mine.claims)


def test_context_began_is_a_declaration_on_self_that_cites_no_look_and_makes_none(memory, recorded_memory):
    """`context: "began"` alone is one `loci.context` claim on `self` at the call's time, with no look; with a new look it rides beside
    the look's own claims; with `look` it is refused; the recorded role takes no recording field, this one included."""
    alone = memory.remember({"context": "began", "time": "2026-12-14T09:00:00Z", "detail": True})
    assert alone.data["look"] is None
    (marker,) = [claim for claim in memory.claims if claim.attribute == "loci.context"]
    assert (marker.subject, marker.value, marker.look, marker.t) == (claims.SELF, "began", None, stamps.seconds(stamps.parse("2026-12-14T09:00:00Z", "time")))
    assert sql(memory.root, "select kind from claims where attribute = 'loci.context'") == [("declaration",)]
    with_look = memory.remember({"context": "began", "pose": {"x": 0, "y": 0, "yaw_deg": 0}, "seen": [MUG], "time": "2026-12-14T09:05:00Z",
                                 "detail": True})
    assert with_look.data["look"] and [c.look for c in memory.claims if c.attribute == "loci.context"] == [None, None]
    with pytest.raises(LociError) as with_cited:
        memory.remember({"look": with_look.data["look"], "context": "began"})
    assert (with_cited.value.code, with_cited.value.where, with_cited.value.allowed) == ("invalid_field", "context",
                                                                                        ["context on a new look, or alone"])
    with pytest.raises(LociError) as other_value:
        memory.remember({"context": "restarted"})
    assert (other_value.value.code, other_value.value.where) == ("invalid_field", "context")
    with pytest.raises(LociError) as recorded:
        recorded_memory.remember({"look": "r-1", "context": "began"})
    assert (recorded.value.code, recorded.value.where) == ("unknown_field", "context")
