"""`loci explore PLACE`: the agent's mental map in the browser, for people (LEDGER-AND-MENTAL-MAP.md §5).

A local, read-only web server. It opens the place's ledger read-only (SQLite `mode=ro`; when no writer has the ledger open, `immutable=1`
too, so the place gains not even SQLite's two housekeeping files), derives beliefs per request from the record (cached by the record's tip,
`as_of` and `known_at`), and follows the record when its tip moves, so it can run beside a live `loci serve` writing the same place. It
binds 127.0.0.1 only, answers only GET and HEAD, and serves the static page in `explorer/`. It adds nothing and writes nothing.

    GET /api/summary                         the place, its span, counts, the record's tip, frames, the wgs84 fit, body and sensors
    GET /api/scene?as_of=&known_at=          the map at a world time as believed at a record time (scene.py)
    GET /api/looks?since=&until=&limit=&after=   the timeline, paged
    GET /api/look/<id>[?known_at=]           one look: files, pose, views, mounts, annotations
    GET /api/thing/<handle>[?as_of=&known_at=]   one thing's history (its beliefs up to as_of; every annotation, with when)
    GET /api/file/<sha256>                   the stored bytes with their media type, unaltered
    GET /api/search?what=&as_of=&known_at=   `recall(what=)`'s answer

`as_of` is an ISO 8601 time or Unix seconds (default: the latest world time of the record); `known_at` a record time. An error is
`{"error", "message", "where", "allowed"}` with an HTTP status: 400 for a bad parameter (`invalid_time`, `invalid_field`), 403 `bad_host`
(any Host but 127.0.0.1 or localhost), 404 `unknown_look`, `unknown_thing`, `unknown_file`, `unknown_route`, 405 `read_only` (any method
but GET and HEAD), 503 `unavailable` (the ledger could not be read just now; try again). These are the explorer's own errors, for a
person's browser (`ExploreError`); `contract.ERRORS` holds the agent's."""
from __future__ import annotations

import json
import re
import sqlite3
import threading
import time
import webbrowser
from collections import OrderedDict
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, unquote, urlsplit

from . import explore_data, stamps
from .errors import LociError
from .explore_data import ExploreError
from .memory import Memory
from .place import LEDGER_FILE, prepare
from .scene import scene

HOST = "127.0.0.1"
PORT = 8765
STATIC = Path(__file__).with_name("explorer")
STATIC_TYPES = {".html": "text/html; charset=utf-8", ".js": "text/javascript; charset=utf-8", ".css": "text/css; charset=utf-8"}
STATIC_NAME = re.compile(r"[a-z0-9_-]+\.(?:html|js|css)|vendor/[A-Za-z0-9_.-]+\.js")
HOSTS = {"127.0.0.1", "localhost"}                    # the Host headers served: a page elsewhere cannot reach this through a rebound name
INLINE = ("image/", "text/", "application/json")      # media types a browser may show in place; any other stored file downloads
CACHE = 16                                            # scenes and row sets kept
CHUNK = 1 << 20


class Place:
    """One place opened read-only for every request. Beliefs, rows and scenes are derived under one lock (a `Memory` is not shared
    between threads), and kept by the record's tip: while no writer has landed a run, a repeated request costs nothing."""

    def __init__(self, path: str | Path):
        self.root = Path(path).expanduser().resolve()
        prepare(self.root, False)                                  # refuses what is not a place, without writing a thing
        self.lock = threading.RLock()
        self._file = self.root / LEDGER_FILE
        self._wal = self.root / (LEDGER_FILE + "-wal")
        self._memory: Memory | None = None
        self._seen: tuple = ()
        self._made: OrderedDict[tuple, Any] = OrderedDict()
        self._open()

    def _signature(self) -> tuple:
        """What says the ledger moved under the connection. With a write-ahead log a writer is there, and SQLite follows it (`mode=ro`).
        Without one the read is immutable, which never looks again, so the main file's time and size say whether a writer has come and
        gone (it checkpoints into the file when it closes)."""
        if self._wal.exists():
            return (True,)
        stat = self._file.stat()
        return (False, stat.st_mtime_ns, stat.st_size)

    def _open(self) -> None:
        """Open (or reopen) the ledger: `mode=ro` when a writer is there so its runs are seen as they land, else immutable, which
        creates nothing in the place."""
        if self._memory is not None:
            self._memory.close()
        self._seen = self._signature()
        self._memory = Memory.open_readonly(self.root, live=self._seen[0])
        self._made.clear()

    def _current(self) -> Memory:
        if self._signature() != self._seen:
            self._open()
        assert self._memory is not None
        return self._memory

    def close(self) -> None:
        with self.lock:
            if self._memory is not None:
                self._memory.close()
                self._memory = None

    def _kept(self, key: tuple, make) -> Any:
        """What `make()` returns for `key` (and the record's tip), made once while the record has not moved."""
        mem = self._current()
        full = (mem.ledger.tip(), *key)
        if full in self._made:
            self._made.move_to_end(full)
            return self._made[full]
        found = self._made[full] = make(mem)
        while len(self._made) > CACHE:
            self._made.popitem(last=False)
        return found

    # --- the API ------------------------------------------------------------------------------------------------------------

    def summary(self) -> dict:
        with self.lock:
            return self._kept(("summary",), lambda mem: explore_data.summary(self.root, mem.ledger, mem.beliefs()))

    def _beliefs(self, mem: Memory, as_of: str | None, known_at: str | None) -> Any:
        """The beliefs at `as_of` as known at `known_at`. The default `as_of` is the latest world time of the record, so a map shows
        everything the agent has said."""
        span = explore_data.span(mem.beliefs(None, known_at))
        return mem.beliefs(_seconds(as_of, "as_of") if as_of else span[1] if span else time.time(), known_at)

    def scene(self, as_of: str | None, known_at: str | None) -> dict:
        with self.lock:
            return self._kept(("scene", as_of, known_at), lambda mem: scene(self._beliefs(mem, as_of, known_at), known_at))

    def looks(self, query: dict[str, str]) -> dict:
        with self.lock:
            mem = self._current()
            rows = self._kept(("rows", None), lambda m: explore_data.Rows(m.ledger))
            since = _seconds(query["since"], "since") if "since" in query else None
            until = _seconds(query["until"], "until") if "until" in query else None
            return explore_data.looks_page(mem.beliefs(), rows, since, until, explore_data.limit_of(query.get("limit")), query.get("after"))

    def look(self, ref: str, known_at: str | None) -> dict:
        with self.lock:
            mem = self._current()
            rows = self._kept(("rows", known_at), lambda m: explore_data.Rows(m.ledger, known_at))
            return explore_data.look_detail(mem.beliefs(None, known_at), rows, ref)

    def thing(self, ref: str, as_of: str | None, known_at: str | None) -> dict:
        with self.lock:
            mem = self._current()
            rows = self._kept(("rows", known_at), lambda m: explore_data.Rows(m.ledger, known_at))
            return explore_data.thing_detail(self._beliefs(mem, as_of, known_at), rows, ref)

    def search(self, what: str, as_of: str | None, known_at: str | None) -> dict:
        with self.lock:
            asked: dict[str, Any] = {"what": what, "limit": 50}
            if as_of:
                asked["as_of"] = _seconds(as_of, "as_of")
            if known_at:
                asked["known_at"] = known_at
            reply = self._current().recall(asked)
            return {"text": reply.text, "data": reply.data}

    def file(self, sha256: str) -> tuple[Path, str, int]:
        with self.lock:
            return explore_data.stored_file(self.root, self._current().ledger, sha256)


def _seconds(value: str, where: str) -> float:
    """A world time asked for: ISO 8601 with a zone, or Unix seconds."""
    try:
        return float(value)
    except ValueError:
        return stamps.seconds(stamps.parse(value, where))


def _record_time(value: str | None) -> str | None:
    """A record time asked for (`known_at`) as the store writes it: ISO 8601 with a zone, or Unix seconds."""
    if not value:
        return None
    try:
        return stamps.parse(float(value), "known_at")
    except ValueError:
        return stamps.parse(value, "known_at")


# --- HTTP ----------------------------------------------------------------------------------------------------------------------

class Handler(BaseHTTPRequestHandler):
    """GET and HEAD only. `server.place` is the `Place`."""
    protocol_version = "HTTP/1.1"
    timeout = 30
    server_version = "loci-explore"

    def log_message(self, format: str, *args: Any) -> None:         # the command line stays quiet
        pass

    # -- replies ---------------------------------------------------------------------------------------------------------------

    def _send(self, status: int, body: bytes, content_type: str, headers: dict[str, str] | None = None) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        for key, value in (headers or {}).items():
            self.send_header(key, value)
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def _json(self, status: int, data: Any) -> None:
        body = json.dumps(data, ensure_ascii=False, allow_nan=False, separators=(",", ":")).encode("utf-8")
        self._send(status, body, "application/json; charset=utf-8", {"Cache-Control": "no-store"})

    def _error(self, status: int, error: LociError, headers: dict[str, str] | None = None) -> None:
        body = json.dumps(error.as_dict(), ensure_ascii=False).encode("utf-8")
        self._send(status, body, "application/json; charset=utf-8", {"Cache-Control": "no-store", **(headers or {})})

    # -- routes ----------------------------------------------------------------------------------------------------------------

    def do_GET(self) -> None:
        try:
            self._route()
        except ExploreError as error:
            self._error(error.status, error)
        except LociError as error:                                  # a bad parameter
            self._error(HTTPStatus.BAD_REQUEST, error)
        except (sqlite3.DatabaseError, OSError) as error:           # a writer was mid-checkpoint, or a file went: say so, the page retries
            self._error(HTTPStatus.SERVICE_UNAVAILABLE, ExploreError("unavailable", f"the place could not be read just now: {error}",
                                                                      status=503, where="place", allowed=["try again"]), {"Retry-After": "1"})

    do_HEAD = do_GET

    def _refuse(self) -> None:
        self._error(HTTPStatus.METHOD_NOT_ALLOWED, ExploreError("read_only", f"{self.command} is not served: the explorer only reads",
                                                                status=405, where="method", allowed=["GET", "HEAD"]), {"Allow": "GET, HEAD"})

    do_POST = do_PUT = do_PATCH = do_DELETE = do_OPTIONS = _refuse

    def _route(self) -> None:
        if self.headers.get("Host", "").rsplit(":", 1)[0].strip("[]") not in HOSTS:
            raise ExploreError("bad_host", "this server answers to 127.0.0.1 and localhost only", status=403, where="Host", allowed=sorted(HOSTS))
        parts = urlsplit(self.path)
        path, query = unquote(parts.path), {key: values[-1] for key, values in parse_qs(parts.query).items()}
        place: Place = self.server.place                                # type: ignore[attr-defined]
        known_at = _record_time(query.get("known_at"))
        if path == "/api/summary":
            self._json(HTTPStatus.OK, place.summary())
        elif path == "/api/scene":
            self._json(HTTPStatus.OK, place.scene(query.get("as_of"), known_at))
        elif path == "/api/looks":
            self._json(HTTPStatus.OK, place.looks(query))
        elif path.startswith("/api/look/"):
            self._json(HTTPStatus.OK, place.look(path.removeprefix("/api/look/"), known_at))
        elif path.startswith("/api/thing/"):
            self._json(HTTPStatus.OK, place.thing(path.removeprefix("/api/thing/"), query.get("as_of"), known_at))
        elif path.startswith("/api/file/"):
            self._file(place, path.removeprefix("/api/file/"))
        elif path == "/api/search":
            if not query.get("what", "").strip():
                raise LociError("invalid_field", "search needs words", where="what", allowed=["?what=words of a kind, name or description"])
            self._json(HTTPStatus.OK, place.search(query["what"], query.get("as_of"), known_at))
        elif path.startswith("/api/"):
            raise ExploreError("unknown_route", f"no such endpoint {path}", status=404, where="path",
                               allowed=["/api/summary", "/api/scene", "/api/looks", "/api/look/<id>", "/api/thing/<handle>",
                                        "/api/file/<sha256>", "/api/search"])
        else:
            self._static(path)

    def _file(self, place: Place, sha256: str) -> None:
        """A stored file's bytes, unaltered, with the media type the record holds. Content-addressed, so cacheable for good; never
        run as a page (sandboxed, no sniffing), and only images, text and JSON show in place."""
        path, media_type, size = place.file(sha256)
        shown = media_type.startswith(INLINE)
        self.send_response(HTTPStatus.OK)
        for key, value in (("Content-Type", media_type), ("Content-Length", str(size)), ("Cache-Control", "public, max-age=31536000, immutable"),
                           ("X-Content-Type-Options", "nosniff"), ("Content-Security-Policy", "sandbox; default-src 'none'"),
                           ("Content-Disposition", ("inline" if shown else "attachment") + f'; filename="{sha256[:12]}{path.suffix}"')):
            self.send_header(key, value)
        self.end_headers()
        if self.command != "HEAD":
            with path.open("rb") as stored:
                while chunk := stored.read(CHUNK):
                    self.wfile.write(chunk)

    def _static(self, path: str) -> None:
        name = "index.html" if path == "/" else path.lstrip("/")
        file = STATIC / name
        if not STATIC_NAME.fullmatch(name) or not file.is_file():
            raise ExploreError("unknown_route", f"no such page {path}", status=404, where="path", allowed=["/"])
        self._send(HTTPStatus.OK, file.read_bytes(), STATIC_TYPES[file.suffix], {"Cache-Control": "no-cache"})


class Explorer(ThreadingHTTPServer):
    """The server: bound to 127.0.0.1, one `Place`."""
    daemon_threads = True

    def __init__(self, place: Place, port: int = PORT):
        try:
            super().__init__((HOST, port), Handler)
        except OSError as error:
            raise ExploreError("port_in_use", f"cannot listen on {HOST}:{port}: {error}", status=500, where="--port",
                               allowed=["another port, or 0 for any free one"]) from None
        self.place = place

    @property
    def url(self) -> str:
        return f"http://{HOST}:{self.server_address[1]}/"

    def server_close(self) -> None:
        super().server_close()
        self.place.close()


def run(path: str | Path, port: int = PORT, open_browser: bool = True) -> None:
    """Serve the place until interrupted; `open_browser` opens the page in the default browser."""
    server = Explorer(Place(path), port)
    print(f"Exploring {server.place.root.name} at {server.url} (read-only; Ctrl+C stops)", flush=True)
    if open_browser:
        webbrowser.open(server.url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
