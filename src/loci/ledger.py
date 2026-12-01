"""The ledger: the place's record in one SQLite file. Four append-only tables (evidence, runs, looks, claims) plus a small
metadata table. Triggers refuse every UPDATE and DELETE, and every INSERT that would replace a row, so the record can
only grow; corrections are new claims. A look (LEDGER-AND-MENTAL-MAP.md §2.2) is one sensor dump: it has the id of the run
that made it, its world time and its files (evidence ids with the names and sensors they were given); a claim cites the look
it annotates.

SQLite is the record because its file format is stable, readable from every language, and recommended for archiving;
everything faster is a cache built from it."""
from __future__ import annotations

import json
import sqlite3
import time
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any

from . import stamps
from .errors import LociError

SCHEMA_VERSION = 2
FORMAT = "loci-ledger"
BUSY_S = 30.0                      # seconds a connection waits for a lock another process holds, before it fails
RETRY_S = 0.01                     # seconds between two asks for the one lock SQLite does not wait for (`_write_ahead`)
STAMPED = "stamped"                # a run's params say `"time": STAMPED` when loci took the world time itself (the call gave none)
TABLES = ("meta", "evidence", "runs", "looks", "claims")

_SCHEMA = """
CREATE TABLE meta (key TEXT PRIMARY KEY, value TEXT NOT NULL);
CREATE TABLE runs (
    id TEXT PRIMARY KEY, producer TEXT NOT NULL, version TEXT, model TEXT, params TEXT NOT NULL DEFAULT '{}',
    session TEXT, external INTEGER NOT NULL DEFAULT 0, started_at TEXT NOT NULL, mission TEXT);
CREATE TABLE evidence (
    id TEXT PRIMARY KEY, sha256 TEXT NOT NULL UNIQUE, kind TEXT NOT NULL, media_type TEXT NOT NULL, name TEXT,
    size INTEGER NOT NULL, path TEXT NOT NULL, recorded_at TEXT NOT NULL, run TEXT NOT NULL REFERENCES runs(id));
CREATE TABLE looks (
    id TEXT PRIMARY KEY REFERENCES runs(id), t TEXT NOT NULL, files TEXT NOT NULL DEFAULT '[]', recorded_at TEXT NOT NULL);
CREATE TABLE claims (
    id TEXT PRIMARY KEY, subject TEXT NOT NULL, attribute TEXT NOT NULL, kind TEXT NOT NULL, value TEXT NOT NULL,
    uncertainty TEXT, valid_from TEXT, valid_to TEXT, recorded_at TEXT NOT NULL, run TEXT NOT NULL REFERENCES runs(id),
    evidence TEXT NOT NULL DEFAULT '[]', retracts TEXT REFERENCES claims(id), look TEXT REFERENCES looks(id));
CREATE INDEX claims_by_subject ON claims (subject, attribute);
CREATE INDEX claims_by_attribute ON claims (attribute, recorded_at);
CREATE INDEX claims_by_time ON claims (recorded_at);
CREATE INDEX claims_by_retracts ON claims (retracts);
CREATE INDEX claims_by_look ON claims (look);
"""
_FROZEN = "".join(f"""
CREATE TRIGGER {table}_append_only_update BEFORE UPDATE ON {table} BEGIN SELECT RAISE(ABORT, 'loci: the record is append-only'); END;
CREATE TRIGGER {table}_append_only_delete BEFORE DELETE ON {table} BEGIN SELECT RAISE(ABORT, 'loci: the record is append-only'); END;
""" for table in TABLES)
# INSERT OR REPLACE deletes the row it collides with without firing DELETE triggers, so an insert that would collide is
# refused before it runs.
_KEYS = {"meta": "key = NEW.key", "runs": "id = NEW.id", "looks": "id = NEW.id", "claims": "id = NEW.id",
         "evidence": "id = NEW.id OR sha256 = NEW.sha256"}
_NO_REPLACE = "".join(f"""
CREATE TRIGGER {table}_append_only_insert BEFORE INSERT ON {table}
WHEN EXISTS (SELECT 1 FROM {table} WHERE {key}) BEGIN SELECT RAISE(ABORT, 'loci: the record is append-only'); END;
""" for table, key in _KEYS.items())

CLAIM_COLUMNS = ("id", "subject", "attribute", "kind", "value", "uncertainty", "valid_from", "valid_to", "recorded_at", "run",
                 "evidence", "retracts", "look")


def _connect(path: Path) -> sqlite3.Connection:
    """A connection to the file as it stands: nothing is written to it, so a file that is no ledger is still as it was when `_checked`
    refuses it (`_write_ahead` comes after)."""
    connection = sqlite3.connect(path, isolation_level=None, timeout=BUSY_S)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def _write_ahead(connection: sqlite3.Connection) -> None:
    """Put the file in write-ahead logging, which it keeps. Every other lock makes SQLite wait up to `BUSY_S` for the process that
    holds it, but the first switch of a new file needs the file to itself and is refused at once while another connection opens it
    too (two processes making one place), so it is asked again until it is granted or `BUSY_S` is over."""
    deadline = time.monotonic() + BUSY_S
    while True:
        try:
            connection.execute("PRAGMA journal_mode = WAL")
            return
        except sqlite3.OperationalError as error:
            if error.sqlite_errorcode != sqlite3.SQLITE_BUSY or time.monotonic() >= deadline:
                raise
            time.sleep(RETRY_S)


def _statements(script: str) -> Iterator[str]:
    """The statements of a script one at a time, so a transaction already open can run them (`executescript` commits it first); a
    trigger's body holds semicolons of its own."""
    pending = ""
    for piece in script.split(";"):
        pending += piece + ";"
        if sqlite3.complete_statement(pending):
            if pending.strip(" \n;"):
                yield pending
            pending = ""


def _make(connection: sqlite3.Connection) -> None:
    """The tables, the triggers that keep them append-only, and the metadata of a new ledger."""
    for statement in _statements(_SCHEMA + _FROZEN + _NO_REPLACE):
        connection.execute(statement)
    connection.executemany("INSERT INTO meta (key, value) VALUES (?, ?)",
                           [("format", FORMAT), ("schema", str(SCHEMA_VERSION)), ("created_at", stamps.now())])


_FOREIGN = (sqlite3.SQLITE_ERROR, sqlite3.SQLITE_NOTADB, sqlite3.SQLITE_CORRUPT)     # what SQLite says of a file that is no ledger of ours


def _read(path: Path, connection: sqlite3.Connection, sql: str) -> list[sqlite3.Row]:
    """The rows of a query; a file that is not a database, or a database without the tables of a ledger, is `unsupported_schema`
    (a lock, a full disk or any other error is raised as it is)."""
    try:
        return connection.execute(sql).fetchall()
    except sqlite3.DatabaseError as error:
        if error.sqlite_errorcode not in _FOREIGN:
            raise
        raise LociError("unsupported_schema", "this file is not a loci ledger", where=str(path),
                        allowed=[f"{FORMAT} schema {SCHEMA_VERSION} (a ledger made by another loci is not opened)"]) from None


def _empty(path: Path, connection: sqlite3.Connection) -> bool:
    """Whether the file holds nothing yet: a ledger not made."""
    return _read(path, connection, "SELECT count(*) FROM sqlite_master")[0][0] == 0


def _checked(path: Path, connection: sqlite3.Connection) -> None:
    """Refuse (the caller closes the connection) a file that holds no ledger of this format and schema."""
    meta = dict(_read(path, connection, "SELECT key, value FROM meta"))
    if meta.get("format") != FORMAT or meta.get("schema") != str(SCHEMA_VERSION):
        raise LociError("unsupported_schema", f"ledger format {meta.get('format')!r} schema {meta.get('schema')!r}",
                        where=str(path), allowed=[f"{FORMAT} schema {SCHEMA_VERSION} (a ledger made by another loci is not opened)"])


class Ledger:
    """One place's record. Reads are plain queries; writes go through `write()`, one transaction at a time."""

    def __init__(self, path: Path, connection: sqlite3.Connection, readonly: bool = False):
        self.path, self.connection, self.readonly = path, connection, readonly

    @classmethod
    def create_or_open(cls, path: Path) -> Ledger:
        """The ledger at `path`, made when the file holds none. Making one is one transaction under SQLite's write lock, so two
        processes that call this at once end with the same complete ledger: the first makes it, the other waits for the lock, finds
        the tables made and opens it. A file left empty or half-made by a process that stopped (SQLite rolled back what never
        committed) is made again. A file that is no ledger of this loci is refused as it is, with nothing written to it."""
        connection = _connect(path)
        try:
            if _empty(path, connection):
                _write_ahead(connection)
                connection.execute("BEGIN IMMEDIATE")
                if _empty(path, connection):                    # another process may have made it while this one waited
                    _make(connection)
                connection.execute("COMMIT")
            _checked(path, connection)
            _write_ahead(connection)
        except BaseException:
            connection.close()                                  # a transaction still open is rolled back
            raise
        return cls(path, connection)

    @classmethod
    def open(cls, path: Path) -> Ledger:
        if not path.is_file():
            raise LociError("not_a_place", "no ledger here", where=str(path), allowed=["loci.create() a place first"])
        connection = _connect(path)
        try:
            _checked(path, connection)
            _write_ahead(connection)
        except BaseException:
            connection.close()
            raise
        return cls(path, connection)

    @classmethod
    def open_readonly(cls, path: Path, live: bool) -> Ledger:
        """Open the ledger to read, and nothing else: SQLite refuses a write on the connection, and `write()` refuses before it.
        `live` says a writer is running (its `-wal` file is there): the connection follows it (`mode=ro`), so runs landing meanwhile
        are seen, and it adds nothing to the place. Not live, the file is read as it stands and SQLite never looks again (`immutable=1`);
        it needs and creates no `-wal` or `-shm` file. (`live` with no writer would leave an empty `-wal` and a `-shm` behind: SQLite
        has to open them to read a write-ahead ledger.) No pragma is run, so nothing is written to the file either way."""
        if not path.is_file():
            raise LociError("not_a_place", "no ledger here", where=str(path), allowed=["loci.create() a place first"])
        uri = path.resolve().as_uri() + ("?mode=ro" if live else "?mode=ro&immutable=1")
        connection = sqlite3.connect(uri, uri=True, isolation_level=None, timeout=30.0, check_same_thread=False)
        connection.row_factory = sqlite3.Row
        try:
            _checked(path, connection)
        except BaseException:
            connection.close()
            raise
        return cls(path, connection, readonly=True)

    def close(self) -> None:
        self.connection.close()

    @contextmanager
    def write(self) -> Iterator[Writer]:
        """One transaction, holding SQLite's write lock: all of it lands, or none."""
        if self.readonly:
            raise LociError("read_only", "this place was opened to read only", where=str(self.path),
                            allowed=["loci.open() the place to write to it"])
        self.connection.execute("BEGIN IMMEDIATE")
        try:
            yield Writer(self.connection)
        except BaseException:
            self.connection.execute("ROLLBACK")
            raise
        self.connection.execute("COMMIT")

    @contextmanager
    def snapshot(self) -> Iterator[None]:
        """One read transaction: every read inside sees the record as it stood at the first of them, so a write that
        commits meanwhile is seen whole or not at all (a batch's claims never without their run). Inside a transaction
        already open on this connection, it adds nothing."""
        if self.connection.in_transaction:
            yield
            return
        self.connection.execute("BEGIN")
        try:
            yield
        finally:
            if self.connection.in_transaction:
                self.connection.execute("COMMIT")

    # reads ---------------------------------------------------------------------------------------------------------

    def evidence(self, as_of: str | None = None) -> list[dict[str, Any]]:
        rows = self.connection.execute("SELECT * FROM evidence WHERE ? IS NULL OR recorded_at <= ? ORDER BY recorded_at",
                                       (as_of, as_of)).fetchall()
        return [dict(row) for row in rows]

    def evidence_row(self, evidence_id: str) -> dict[str, Any] | None:
        row = self.connection.execute("SELECT * FROM evidence WHERE id = ?", (evidence_id,)).fetchone()
        return dict(row) if row else None

    def evidence_by_sha(self, sha256: str) -> dict[str, Any] | None:
        row = self.connection.execute("SELECT * FROM evidence WHERE sha256 = ?", (sha256,)).fetchone()
        return dict(row) if row else None

    def looks(self, as_of: str | None = None) -> list[dict[str, Any]]:
        """The looks recorded at or before `as_of` (all when None), oldest first; `files` decoded from JSON, and `stamped` true when
        the run that made the look says loci took its world time itself."""
        rows = self.connection.execute(
            "SELECT looks.*, runs.params AS params FROM looks JOIN runs ON runs.id = looks.id "
            "WHERE ? IS NULL OR looks.recorded_at <= ? ORDER BY looks.recorded_at, looks.id", (as_of, as_of)).fetchall()
        return [{"id": row["id"], "t": row["t"], "files": json.loads(row["files"]), "recorded_at": row["recorded_at"],
                 "stamped": json.loads(row["params"]).get("time") == STAMPED} for row in rows]

    def claims(self, as_of: str | None = None, attributes: tuple[str, ...] | None = None) -> list[dict[str, Any]]:
        """Claims recorded at or before `as_of` (all when None), optionally only some attributes, oldest first; values,
        uncertainties and evidence decoded from JSON."""
        sql, args = "SELECT * FROM claims WHERE (? IS NULL OR recorded_at <= ?)", [as_of, as_of]
        if attributes:
            sql += f" AND attribute IN ({','.join('?' * len(attributes))})"
            args += list(attributes)
        rows = self.connection.execute(sql + " ORDER BY recorded_at, id", args).fetchall()
        return [_decode(row) for row in rows]

    def tip(self) -> tuple[int, int, int]:
        """How far the record reaches: the highest row number in runs, evidence and claims. The record only grows (no row is
        ever changed or removed), so every write that lands raises one of them, a run with no claims included. Another process
        having written shows as a different tip; three index lookups, whatever the size of the record."""
        return (self._last("runs"), self._last("evidence"), self._last("claims"))

    def _last(self, table: str) -> int:
        return self.connection.execute(f"SELECT coalesce(max(rowid), 0) FROM {table}").fetchone()[0]

    def runs(self) -> dict[str, dict[str, Any]]:
        rows = self.connection.execute("SELECT * FROM runs").fetchall()
        return {row["id"]: {**dict(row), "params": json.loads(row["params"]), "external": bool(row["external"])} for row in rows}

    def latest_recorded(self) -> str | None:
        """The latest record time of anything in the ledger; None for a ledger with no run."""
        return latest_recorded(self.connection)

    def first_started(self) -> str | None:
        """When the first run started: the record's first time; None for a ledger with no run."""
        return self.connection.execute("SELECT min(started_at) FROM runs").fetchone()[0]


def latest_recorded(connection: sqlite3.Connection) -> str | None:
    """The latest record time among the claims, evidence, looks and runs of a ledger (a run's is when it started)."""
    return connection.execute("SELECT max(t) FROM (SELECT max(recorded_at) AS t FROM claims UNION ALL SELECT max(recorded_at) FROM evidence "
                              "UNION ALL SELECT max(recorded_at) FROM looks UNION ALL SELECT max(started_at) FROM runs)").fetchone()[0]


class Writer:
    """Inserts inside one transaction. Record times come from here, so they never go backwards."""

    def __init__(self, connection: sqlite3.Connection):
        self.connection = connection
        self._last = latest_recorded(connection)

    def stamp(self) -> str:
        self._last = stamps.next_record_time(self._last)
        return self._last

    def run(self, row: dict[str, Any]) -> str:
        """One run, stamped at its start. The `mission` column is kept for the records that hold one; nothing sets it now."""
        started = self.stamp()
        self.connection.execute("INSERT INTO runs (id, producer, version, model, params, session, external, started_at, mission) "
                                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                                (row["id"], row["producer"], row.get("version"), row.get("model"),
                                 json.dumps(row.get("params") or {}, sort_keys=True), row.get("session"),
                                 int(bool(row.get("external"))), started, row.get("mission")))
        return started

    def evidence(self, row: dict[str, Any]) -> str:
        recorded = self.stamp()
        self.connection.execute("INSERT INTO evidence (id, sha256, kind, media_type, name, size, path, recorded_at, run) "
                                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                                (row["id"], row["sha256"], row["kind"], row["media_type"], row.get("name"), row["size"],
                                 row["path"], recorded, row["run"]))
        return recorded

    def look(self, row: dict[str, Any]) -> str:
        """A look: `id` is its run's, `t` its world time (stamps text), `files` a list of {evidence, name, sensor}."""
        recorded = self.stamp()
        self.connection.execute("INSERT INTO looks (id, t, files, recorded_at) VALUES (?, ?, ?, ?)",
                                (row["id"], row["t"], json.dumps(row.get("files") or [], sort_keys=True), recorded))
        return recorded

    def claim(self, row: dict[str, Any]) -> str:
        recorded = self.stamp()
        self.connection.execute(f"INSERT INTO claims ({', '.join(CLAIM_COLUMNS)}) VALUES ({', '.join('?' * len(CLAIM_COLUMNS))})",
                                (row["id"], row["subject"], row["attribute"], row["kind"], json.dumps(row["value"], sort_keys=True),
                                 None if row.get("uncertainty") is None else json.dumps(row["uncertainty"], sort_keys=True),
                                 row.get("valid_from"), row.get("valid_to"), recorded, row["run"],
                                 json.dumps(list(row.get("evidence") or [])), row.get("retracts"), row.get("look")))
        return recorded


def _decode(row: sqlite3.Row) -> dict[str, Any]:
    claim = dict(row)
    claim["value"] = json.loads(claim["value"])
    claim["uncertainty"] = None if claim["uncertainty"] is None else json.loads(claim["uncertainty"])
    claim["evidence"] = json.loads(claim["evidence"])
    return claim
