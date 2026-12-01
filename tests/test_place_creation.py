"""Making a place is race-safe (AFTER-THE-KILL-RULE §10.1): the loop's server and the agent's server start together in a benchmark and
each opens the one missing place with `create=True`. The first makes it; the other finds a complete place and opens it; neither fails
and neither litters. The race is run with real processes, over and over (the failure was one of timing); the places a process that
stopped half-way leaves are made complete by the next open; a folder that is not a place is still never touched. How an existing place
is validated and refused is pinned in test_memory.py."""
from __future__ import annotations

import json
import sqlite3
import threading
from pathlib import Path

import pytest
from place_race import racers

import loci
from loci.errors import LociError
from loci.ledger import Ledger

PRODUCERS = ("loop", "agent", "agent-2")
ROUNDS = 25
PLACE = {"format": "loci-place", "schema": 3}


def listing(folder: Path) -> list[str]:
    return sorted(entry.name for entry in folder.iterdir())


def producers_of(place: Path) -> list[str]:
    connection = sqlite3.connect(f"{(place / 'ledger.sqlite').as_uri()}?mode=ro", uri=True)
    try:
        return sorted(row[0] for row in connection.execute("SELECT producer FROM runs"))
    finally:
        connection.close()


def test_processes_opening_one_missing_place_at_the_same_moment_all_get_the_one_complete_place(tmp_path):
    """Before the fix: `database is locked` (the switch to write-ahead logging), `table meta already exists` (both made the schema),
    `unsupported_schema` (one opened a ledger the other was still making) and `not_a_place` (a folder with a ledger in it): most
    rounds of four processes failed. Now every process opens, writes a run, and the folder holds exactly the place."""
    with racers(PRODUCERS) as race:
        for number in range(ROUNDS):
            place = tmp_path / f"place-{number}"
            outcomes = race(place)
            assert [(o.producer, o.status, o.detail) for o in outcomes if o.status != "ok"] == [], f"round {number}"
            assert listing(place) == ["ledger.sqlite", "place.json"], f"round {number}: nothing is left beside the place"
            assert json.loads((place / "place.json").read_text(encoding="utf-8")) == PLACE
            assert producers_of(place) == sorted(PRODUCERS), f"round {number}: every process wrote its run to the one ledger"


def test_a_place_with_its_ledger_made_and_no_place_json_is_completed_by_the_next_open(tmp_path):
    """A process that stopped after making the ledger and before publishing place.json: the marker means a complete place, and the
    next open that may create joins in rather than refusing the folder."""
    home = tmp_path / "home"
    with loci.open(home) as made:
        made.remember({"note": "kept"})
    (home / "place.json").unlink()
    with pytest.raises(LociError) as unmade:
        loci.open(home, create=False)
    assert unmade.value.code == "not_a_place" and listing(home) == ["ledger.sqlite"], "without the marker it is not a place yet, and is not touched"
    with loci.open(home) as joined:
        assert "kept" in joined.recall({"brief": True}).text
    assert json.loads((home / "place.json").read_text(encoding="utf-8")) == PLACE and listing(home) == ["ledger.sqlite", "place.json"]


@pytest.mark.parametrize("left", ["no bytes", "write-ahead logging only"])
def test_a_ledger_file_a_stopped_process_left_without_tables_is_made_again(tmp_path, left):
    """What a process leaves when it stops before its schema transaction commits: a file with nothing in it, or only the switch to
    write-ahead logging (the first thing a connection does)."""
    home = tmp_path / "home"
    home.mkdir()
    if left == "no bytes":
        (home / "ledger.sqlite").write_bytes(b"")
    else:
        connection = sqlite3.connect(home / "ledger.sqlite", isolation_level=None)
        connection.execute("PRAGMA journal_mode = WAL")
        connection.close()
    with loci.open(home) as memory:
        assert memory.remember({"note": "first"}).text.startswith("r-")
    assert listing(home) == ["ledger.sqlite", "place.json"]


def test_a_place_json_draft_a_stopped_process_left_is_joined_and_removed_once_the_place_is_made(tmp_path):
    """A draft is half a place.json: it must not refuse the folder, and must not stay beside the place made after it."""
    home = tmp_path / "home"
    home.mkdir()
    (home / "place.json.1m5bj2dxhefkw6z0g.tmp").write_text("{", encoding="utf-8")
    (home / "place.json.1m5bj2e0000000000.tmp").write_text("", encoding="utf-8")
    with loci.open(home):
        pass
    assert json.loads((home / "place.json").read_text(encoding="utf-8")) == PLACE
    assert listing(home) == ["ledger.sqlite", "place.json"]


def test_a_process_that_finds_the_folder_empty_and_a_complete_place_when_it_lists_it_opens_the_place(tmp_path, monkeypatch):
    """Another process publishes place.json after this one decided to look at the folder and before it listed it. The listing has
    place.json and the ledger in it: that is a complete place, not a foreign folder (it was refused as `not_a_place`)."""
    home = tmp_path / "home"
    home.mkdir()
    real, state = Path.iterdir, {"other": False}

    def iterdir(self):
        if self == home and not state["other"]:
            state["other"] = True
            with loci.open(home) as other:                          # the other process makes the whole place, then this one lists
                other.remember({"note": "the other's"})
        return real(self)

    monkeypatch.setattr(Path, "iterdir", iterdir)
    with loci.open(home) as memory:
        assert "the other's" in memory.recall({"brief": True}).text
    assert state["other"] and listing(home) == ["ledger.sqlite", "place.json"]


@pytest.mark.parametrize("foreign", ["a SQLite database of another program", "a text file"])
@pytest.mark.parametrize("beside_place_json", [False, True])
def test_a_foreign_file_named_ledger_sqlite_is_refused_untouched_and_no_connection_is_left_on_it(tmp_path, foreign, beside_place_json):
    """Someone else's ledger.sqlite: it is not switched to write-ahead logging (no -wal, no -shm, its journal mode and bytes are as they
    were), the refusal is a `LociError` (`unsupported_schema`: not a loci ledger), and its connection is closed (on Windows an open one
    would keep the file from being deleted)."""
    home = tmp_path / "home"
    home.mkdir()
    ledger = home / "ledger.sqlite"
    if foreign == "a text file":
        ledger.write_bytes(b"this is not a database, just text\n" * 40)
    else:
        connection = sqlite3.connect(ledger, isolation_level=None)
        connection.execute("CREATE TABLE notes (text TEXT)")
        connection.execute("INSERT INTO notes VALUES ('mine')")
        connection.close()
    if beside_place_json:
        (home / "place.json").write_text(json.dumps(PLACE), encoding="utf-8")
    before, listed = ledger.read_bytes(), listing(home)
    for open_it in (lambda: loci.open(home), lambda: Ledger.open(ledger)):
        with pytest.raises(LociError) as refused:
            open_it()
        assert refused.value.code == "unsupported_schema" and "not a loci ledger" in refused.value.message
    assert ledger.read_bytes() == before and listing(home) == listed, "nothing was written, and nothing was added"
    if foreign != "a text file":
        check = sqlite3.connect(ledger, isolation_level=None)
        assert check.execute("PRAGMA journal_mode").fetchone()[0] == "delete" and check.execute("SELECT text FROM notes").fetchall() == [("mine",)]
        check.close()
    ledger.unlink()                                                 # no connection of loci's holds it


def test_a_folder_with_anything_else_beside_a_ledger_is_not_a_place_and_stays_as_it_was(tmp_path):
    """Joining the making of a place covers only what making one leaves: loci never adds files to another folder."""
    home = tmp_path / "home"
    home.mkdir()
    (home / "ledger.sqlite").write_bytes(b"")
    (home / "notes.txt").write_text("mine", encoding="utf-8")
    for create in (True, False):
        with pytest.raises(LociError) as refused:
            loci.open(home, create=create)
        assert refused.value.code == "not_a_place"
    assert listing(home) == ["ledger.sqlite", "notes.txt"] and (home / "ledger.sqlite").read_bytes() == b""


def test_opening_a_place_that_exists_never_waits_for_a_writer(tmp_path):
    """The check for a ledger to make takes no write lock: an agent's server restarting while the loop's is mid-write opens at once."""
    home = tmp_path / "home"
    opened: list[str] = []

    def reopen() -> None:
        with loci.open(home, create=False) as again:
            opened.append(again.recall({"brief": True}).text)

    with loci.open(home) as writer, writer.ledger.write():            # a write transaction holds SQLite's write lock
        thread = threading.Thread(target=reopen)
        thread.start()
        thread.join(timeout=10)
        assert not thread.is_alive() and len(opened) == 1, "the open waited for the writer's lock"
