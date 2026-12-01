"""The record underneath: append-only (UPDATE and DELETE are refused, nothing replaces a row) and record times, seen through
Memory. Corrections are new claims."""
from __future__ import annotations

import sqlite3

import pytest

from loci import stamps

T0 = 1_767_600_000.0


def writer(memory) -> sqlite3.Connection:
    """A second, writing connection to the ledger: what a person with sqlite3 could try."""
    return sqlite3.connect(memory.root / "ledger.sqlite", isolation_level=None)


@pytest.fixture
def filled(memory, files):
    memory.files = files.resolve()
    memory.remember({"time": T0, "seen": [{"id": "new", "kind": "mug", "at": {"x": 1, "y": 2}}], "note": "a mug", "files": ["k1.jpg"]})
    memory.forget({"claim": memory.claims[-1].id, "reason": "r"})
    return memory


@pytest.mark.parametrize("table", ["meta", "runs", "evidence", "looks", "claims"])
def test_update_and_delete_are_refused_on_every_table(filled, table):
    connection = writer(filled)
    try:
        for statement in (f"UPDATE {table} SET rowid = rowid + 100", f"DELETE FROM {table}"):
            with pytest.raises(sqlite3.DatabaseError, match="append-only"):
                connection.execute(statement)
    finally:
        connection.close()


def test_a_row_cannot_be_replaced_by_insert_or_replace(filled):
    connection = writer(filled)
    try:
        row = connection.execute("SELECT * FROM claims LIMIT 1").fetchone()
        with pytest.raises(sqlite3.DatabaseError, match="append-only"):
            connection.execute("INSERT OR REPLACE INTO claims SELECT * FROM claims LIMIT 1")
        assert connection.execute("SELECT * FROM claims LIMIT 1").fetchone() == row
        with pytest.raises(sqlite3.DatabaseError, match="append-only"):
            connection.execute("INSERT OR REPLACE INTO evidence SELECT * FROM evidence LIMIT 1")
        with pytest.raises(sqlite3.DatabaseError, match="append-only"):
            connection.execute("INSERT OR REPLACE INTO looks SELECT * FROM looks LIMIT 1")
    finally:
        connection.close()


def test_the_counts_only_grow_and_a_forget_adds_a_retraction_instead_of_removing(memory):
    sizes = []

    def size():
        connection = writer(memory)
        try:
            return tuple(connection.execute(f"SELECT count(*) FROM {t}").fetchone()[0] for t in ("runs", "looks", "claims"))
        finally:
            connection.close()
    run = memory.remember({"time": T0, "note": "one"}).data["observation"]
    sizes.append(size())
    undo = memory.forget({"observation": run, "reason": "r"}).data["observation"]
    sizes.append(size())
    memory.forget({"observation": undo, "reason": "restore"})
    sizes.append(size())
    assert sizes == [(1, 1, 1), (2, 1, 2), (3, 1, 3)], "a forget makes a run and a retraction, and no look"
    assert memory.claims[0].value == "one"


def test_record_times_go_forward_across_every_row_of_every_call(filled, files):
    filled.remember({"time": T0 - 500, "note": "an observation of the past, recorded now"})
    filled.remember({"files": ["k2.jpg"]})
    connection = writer(filled)
    try:
        stamped = connection.execute("SELECT recorded_at, 'claim' FROM claims UNION ALL SELECT recorded_at, 'evidence' FROM evidence "
                                     "UNION ALL SELECT recorded_at, 'look' FROM looks UNION ALL SELECT started_at, 'run' FROM runs "
                                     "ORDER BY 1").fetchall()
        rows_in_order = connection.execute("SELECT recorded_at FROM claims ORDER BY rowid").fetchall()
    finally:
        connection.close()
    times = [row[0] for row in stamped]
    assert len(set(times)) == len(times), "two rows share a record time"
    assert [row[0] for row in rows_in_order] == sorted(row[0] for row in rows_in_order)
    assert all(stamps.parse(time, "x") == time for time in times)


def test_a_run_is_stamped_before_its_rows_and_its_reply_holds_the_last_stamp(memory):
    reply = memory.remember({"time": T0, "seen": [{"id": "new", "kind": "mug"}], "note": "n"})
    connection = writer(memory)
    try:
        (started,) = connection.execute("SELECT started_at FROM runs WHERE id = ?", (reply.data["observation"],)).fetchone()
        stamps_ = [row[0] for row in connection.execute("SELECT recorded_at FROM claims WHERE run = ? ORDER BY recorded_at",
                                                        (reply.data["observation"],))]
    finally:
        connection.close()
    assert started < stamps_[0] and stamps_[-1] == reply.data["recorded_at"] and len(stamps_) == len(memory.claims)


def test_the_world_time_of_a_claim_is_the_observation_time_not_the_record_time(memory):
    memory.remember({"time": "2026-01-05T08:00:00Z", "note": "long ago"})
    (claim,) = memory.claims
    assert claim.t == stamps.seconds("2026-01-05T08:00:00.000000Z") and claim.recorded_at > "2026-10"
    connection = writer(memory)
    try:
        assert connection.execute("SELECT valid_from, valid_to FROM claims").fetchone() == ("2026-01-05T08:00:00.000000Z", None)
    finally:
        connection.close()


def test_the_ledger_says_when_the_record_began_and_when_it_last_grew(memory):
    assert memory.ledger.first_started() is None and memory.ledger.latest_recorded() is None
    first = memory.remember({"time": T0, "note": "one"})
    second = memory.remember({"time": T0 + 1, "note": "two"})
    connection = writer(memory)
    try:
        started = connection.execute("SELECT started_at FROM runs WHERE id = ?", (first.data["observation"],)).fetchone()[0]
    finally:
        connection.close()
    assert memory.ledger.first_started() == started
    assert memory.ledger.latest_recorded() == second.data["recorded_at"] > first.data["recorded_at"]
