"""Memory: one place, opened. It writes what an agent says (remember, forget) as looks and claims in the ledger, one run per
call, and answers questions (recall) from beliefs derived from the claims in force (BUILD-PLAN §1.1, §1.4).

    mem = loci.open("~/.loci/home", create=True, files="~/frames")
    reply = mem.remember({"files": ["k0.jpg"], "seen": [{"id": "new", "kind": "mug", "at": {"x": 1, "y": 2}}]})
    print(reply.text)

The record as last read, and the beliefs derived from it, are the `Cache`'s. A write takes SQLite's write lock first and follows the
record under it, so what it reads (the handles to avoid, the things to resolve) is what the record holds, and it derives the state it
leaves behind, and its reply, before it lands: a run that cannot be answered is rolled back, never kept."""
from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any, Self

from . import (
    canonical,
    capture,
    claims,
    contract,
    derive,
    evidence,
    ids,
    looks,
    observation,
    picture,
    place,
    questions,
    remembered,
    replies,
    stamps,
    validation,
    withdraw,
)
from .cache import Cache, Written
from .errors import LociError
from .ledger import STAMPED, Ledger, Writer
from .remembered import Remembered
from .view import Images, asked_look
from .view import form_of as view_form
from .view import show as show_view


@dataclass(frozen=True)
class Reply:
    """What a tool answers: short text for the agent, `data` for a program (the MCP server sends it on `detail`), and the images
    of a `view` as (media type, bytes) exactly as stored; empty for every other tool."""
    text: str
    data: dict[str, Any]
    images: tuple[tuple[str, bytes], ...] = ()


def _clip(text: str) -> str:
    if len(text) <= contract.TEXT_MAX:
        return text
    return text[: contract.TEXT_MAX - 60].rstrip() + "\n(cut: raise limit or narrow with in= or id=)"


def _arguments(arguments: Any, extra: dict[str, Any]) -> dict[str, Any]:
    """The call's arguments as one dict (a dict, keyword arguments, or both); `detail` is the server's, not Memory's."""
    if arguments is not None and not isinstance(arguments, dict):
        raise LociError("invalid_field", "the arguments are an object", where="arguments", allowed=["a dict of the tool's fields"])
    merged = {**(arguments or {}), **extra}
    merged.pop("detail", None)
    return merged


class Memory:
    """A place opened for one producer. Not safe to share between threads. `recorded` is the agent's side of a loop that records the
    looks (AFTER-THE-KILL-RULE §10.1): its `remember` annotates an earlier look (`look` required) and takes no recording field, and
    its reply names no things in the cones."""

    def __init__(self, root: Path, ledger: Ledger, files: Path | None, producer: str, model: str | None, recorded: bool = False):
        self.root, self.ledger, self.files, self.producer, self.model, self.recorded = root, ledger, files, producer, model, recorded
        self._told: set[str] = set()                                 # the kinds of `Normalized:` note this session has said (`replies.kind`)
        self._context = remembered.Context()                         # what the look note has listed since the context marker (derived)
        self._session = ids.new("s")
        self.cache = Cache(ledger)

    @property
    def claims(self) -> list[claims.Claim]:
        """The claims in force, ordered by (t, recorded_at, id), as the cache holds them."""
        return self.cache.claims

    @classmethod
    def open(cls, path: str | Path, *, create: bool = True, files: str | Path | None = None, producer: str = "agent",
             model: str | None = None, recorded: bool = False) -> Memory:
        """Open the place at `path`. A missing path (or an empty folder) becomes a place when `create` is true; a folder
        that is not a place is never touched. `files` is the folder remember's file paths may read (a recorded server reads none).
        Two processes opening one missing place at once both get the one complete place (`place`)."""
        root = Path(path).expanduser()
        ledger = place.open_ledger(root, create)
        folder = Path(files).expanduser().resolve() if files is not None else None
        return cls(root, ledger, folder, producer, model, recorded)

    @classmethod
    def open_readonly(cls, path: str | Path, *, live: bool) -> Memory:
        """Open the place at `path` to read, and nothing else: what is not a place, or is an old one, is refused as `open` refuses it,
        no file is created in the place, and `remember` and `forget` raise `read_only`. `live` says a writer may be running, whose runs
        are followed as they land (`Ledger.open_readonly`); the producer is "reader"."""
        root = Path(path).expanduser()
        place.prepare(root, False)
        return cls(root, Ledger.open_readonly(root / place.LEDGER_FILE, live), None, "reader", None)

    @classmethod
    def create(cls, path: str | Path, **options: Any) -> Memory:
        """Make a new place; an existing one is refused."""
        root = Path(path).expanduser()
        if (root / place.PLACE_FILE).exists():
            raise LociError("already_a_place", "there is a place here already", where=str(root), allowed=["loci.open() it instead"])
        return cls.open(root, create=True, **options)

    def close(self) -> None:
        self.ledger.close()

    def __enter__(self) -> Self:
        return self

    def __exit__(self, *exc: object) -> None:
        self.close()

    def remember(self, arguments: dict | None = None, /, **fields: Any) -> Reply:
        """Store one sensor dump (a look) and what the agent judges worth remembering about it, or annotate an earlier look again, all
        or nothing. What the agent sent in a form the schema does not take is first rewritten into the form it does (`canonical`),
        and the reply says so."""
        observed, notes = self._asked("remember", arguments, fields, schema=False)
        with self._writing() as w:
            beliefs = self.cache.beliefs()
            compiled = observation.compile(observed, beliefs=beliefs, files=self.files, evidence=self.ledger.evidence_row,
                                           latest=beliefs.latest_things, latest_evidence=self.cache.latest_evidence,
                                           recorded=self.recorded)
            written = self._insert(w, "remember", compiled.rows, compiled.files, compiled.time if compiled.makes_look else None,
                                   compiled.look, compiled.stamped)
            projected = self.cache.project(written)
            # The reply is the look's own: judged at its time, however far the wall clock has gone since (a replay, a backfill).
            then = projected.beliefs.at(stamps.seconds(compiled.time))
            reply = Reply(*self._reply(then, beliefs, written, compiled, notes))
        self.cache.land(projected)
        self._told.update(map(replies.kind, (*notes, *compiled.notes)))             # said: the reply has landed with its call
        self._context = remembered.next_context(self._context, then, reply.data)    # listed: likewise
        return reply

    def _reply(self, beliefs: derive.Beliefs, before: derive.Beliefs, written: Written, compiled: observation.Compiled,
               notes: list[str]) -> tuple[str, dict]:
        """The reply to one remember: `remembered.remembered` words what the call wrote and what it left behind (`beliefs`, against
        `before` for the looks it left unposed), as `(text, data)`."""
        look_id = written.run if compiled.makes_look else compiled.look or ""
        look = beliefs.looks.look(look_id)
        call = Remembered(
            look=look_id, run=written.run, time=compiled.time, recorded_at=written.recorded_at,
            files=tuple({"name": file["name"], "evidence": file["evidence"]} for file in (written.look or {}).get("files", ())),
            handles=tuple(compiled.handles), fresh=frozenset(compiled.fresh), created=tuple(compiled.created),
            touched=tuple(compiled.touched), notes=(*notes, *compiled.notes),
            view_frame=look.frame if look is not None and compiled.relative and claims.is_view(look.frame) else None,
            reannotation=compiled.look is not None, stamped=compiled.stamped, unposed=_unposed(before, beliefs),
            recorded=self.recorded, told=frozenset(self._told), context=self._context,
            still=tuple(row["look"] for row in compiled.rows if row["attribute"] == "loci.still"))
        text, data = remembered.remembered(beliefs, call)
        return _clip(text), data

    def _said(self, text: str, data: dict[str, Any], notes: list[str]) -> Reply:
        """A reply with its text clipped. When loci rewrote the call (a `request_id` dropped), `data` holds every note as `normalized`
        and a first line says what, but only for a kind of note (`replies.kind`) this session has not said yet."""
        if notes:
            if said := replies.unsaid(notes, self._told):
                text = f"{replies.normalized(said)}\n{text}"
            self._told.update(map(replies.kind, notes))
            data = {**data, "normalized": notes}
        return Reply(_clip(text), data)

    def recall(self, arguments: dict | None = None, /, **fields: Any) -> Reply:
        """Ask the memory. The form is the first present key (BUILD-PLAN §1.2); `as_of` is a world time, `known_at` a record time."""
        asked, notes = self._asked("recall", arguments, fields)
        as_of, known_at = _times(asked.get("as_of"), asked.get("known_at"))
        question = {**asked, **({"as_of": as_of} if as_of is not None else {}), **({"known_at": known_at} if known_at else {})}
        beliefs = self.cache.beliefs(as_of, known_at)
        if (ref := asked_look(beliefs, question)) is not None:           # an id that names a look, not a thing: its legend, no images
            named = capture.look_named(ref, beliefs.looks, "id", notes)
            text, data, _ = self._legend(named, {"look": named.id}, images=False)
            return self._said(text, {"form": "id", "now": replies.iso(beliefs.now), **data}, notes)
        text, data = questions.answer(beliefs, question)
        return self._said(text, data, notes)

    def view(self, arguments: dict | None = None, /, **fields: Any) -> Reply:
        """Look again at an earlier look: its image files as stored, with a legend of what it and its annotations say. Or the map as one
        picture (`picture.draw`), as of `as_of`."""
        asked, notes = self._asked("view", arguments, fields)
        form, keys = view_form(asked)
        if form == "map":
            text, data, images = picture.draw(self.beliefs(keys.get("as_of")), keys.get("near"), keys.get("radius_m"))
            return replace(self._said(text, data, notes), images=images)
        named = capture.look_named(asked["look"], self.cache.beliefs().looks, "look", notes)
        text, data, images = self._legend(named, asked)
        return replace(self._said(text, data, notes), images=images)

    def _legend(self, named: looks.Look, asked: dict[str, Any], images: bool = True) -> tuple[str, dict[str, Any], Images]:
        """The legend (and, unless `images` is off, the images) of a look, which it judges as of the look, as known now."""
        then = self.cache.beliefs(named.t)
        return show_view(then, self.root, self.claims, then.looks.look(named.id) or named, asked, images)

    def forget(self, arguments: dict | None = None, /, **fields: Any) -> Reply:
        """Withdraw an observation, a thing or a claim, with a reason. Every withdrawal is a `loci.retract` claim, so
        forgetting a forget restores what it withdrew."""
        asked, notes = self._asked("forget", arguments, fields, schema=False)             # checked after the one-target rule
        target, value = withdraw.named(asked, self.recorded)
        validation.validate("forget", asked)
        with self._writing() as w:
            forgotten, kept, at = withdraw.targets(self.ledger, self.cache, target, value, recorded=self.recorded, producer=self.producer)
            now = stamps.now()
            rows = [{"subject": claim, "attribute": claims.RETRACT, "kind": "declaration", "value": {"reason": asked["reason"]},
                     "uncertainty": None, "valid_from": now, "retracts": claim} for claim in forgotten]
            written = self._insert(w, "forget", rows)
        self.cache.reload()                                        # what is in force changed
        noun = "claim" if len(forgotten) == 1 else "claims"
        said = f" said at {at[0]}" if at else ""
        text = f"Forgot {len(forgotten)} {noun}{said} (observation {written.run}); forget observation={written.run} to undo."
        if kept:
            text += f" Kept {kept} {'claim' if kept == 1 else 'claims'} the loop recorded or another server wrote."
        return self._said(text, {"observation": written.run, "forgot": len(forgotten), "claims": forgotten,
                                 **({"kept": kept} if kept else {}), **({"look": at[1]} if at else {})}, notes)

    def check(self) -> Reply:
        """Every stored file against the hash the record holds (`evidence.check`). It only reads."""
        return Reply(*evidence.check(self.root, self.ledger.evidence()))

    def beliefs(self, as_of: Any = None, known_at: Any = None) -> derive.Beliefs:
        """The derived beliefs, for tests and programs: at a world time (default now) and as known at a record time."""
        return self.cache.beliefs(*_times(as_of, known_at))

    def _asked(self, tool: str, arguments: dict | None, fields: dict[str, Any], *, schema: bool = True) -> tuple[dict[str, Any], list[str]]:
        """The call's arguments in canonical form with a note per rewrite (`canonical`), checked against the tool's schema unless
        `schema` is off: remember's is its compile's (the role's schema), forget's comes after its one-target rule."""
        asked, notes = canonical.canonicalize(tool, _arguments(arguments, fields))
        if schema:
            validation.validate(tool, asked)
        return asked, notes

    @contextmanager
    def _writing(self) -> Iterator[Writer]:
        """One transaction, holding SQLite's write lock, with the claim list brought up to the record under it: no other process
        can write until this run lands or fails, so what the run reads is what the record holds. Whatever raises inside rolls
        the run back."""
        with self.ledger.write() as w:
            self.cache.follow()
            yield w

    def _store(self, w: Writer, run: str, files: list[capture.Filing]) -> tuple[list[dict[str, Any]], dict[str, dict[str, Any]]]:
        """Copy the files of a look into the evidence tree by content, and record the evidence a content not stored before makes.
        Returns the look's files as {evidence, name, sensor} and the new evidence rows. A rolled-back run leaves nothing in the
        record, only harmless copies."""
        entries: list[dict[str, Any]] = []
        added: dict[str, dict[str, Any]] = {}
        for filing in files:
            evidence_id = filing.evidence
            if filing.path is not None:
                item = evidence.store_file(self.root / place.EVIDENCE_DIR, filing.path)
                existing = self.ledger.evidence_by_sha(item["sha256"])
                evidence_id = existing["id"] if existing else ids.evidence(item["sha256"])
                if existing is None:
                    row = {"id": evidence_id, "sha256": item["sha256"], "kind": item["kind"], "media_type": item["media_type"],
                           "name": filing.name, "size": item["size"], "path": item["path"].relative_to(self.root).as_posix(), "run": run}
                    added[evidence_id] = {**row, "recorded_at": w.evidence(row)}
            entries.append({"evidence": evidence_id, "name": filing.name, "sensor": filing.sensor})
        return entries, added

    def _insert(self, w: Writer, tool: str, rows: list[dict[str, Any]], files: list[capture.Filing] | tuple = (),
                look_time: str | None = None, cited: str | None = None, stamped: bool = False) -> Written:
        """One run: the run (its params say when loci stamped the world time, the call having given none), then its files (a content
        already stored keeps its evidence row), then its look when it makes one (at `look_time`), then its claims. A claim cites the
        run's look, or the earlier look `cited`, or none (a draft with `"look": None`, and every retraction); a claim holds the
        evidence of the files of the look it cites."""
        run = ids.new("r")
        made: list[claims.Claim] = []
        recorded = w.run({"id": run, "producer": self.producer, "model": self.model, "session": self._session,
                          "params": {"tool": tool, **({"time": STAMPED} if stamped else {})}})
        entries, added = self._store(w, run, list(files))
        look = None
        if look_time is not None:
            look = {"id": run, "t": look_time, "files": entries, "stamped": stamped}
            recorded = w.look(look)
            look["recorded_at"] = recorded
        cites = run if look is not None else cited
        wanted = {row.get("look", cites) for row in rows}
        files_of = {run: entries, **{row["id"]: row["files"] for row in self.cache.looks if row["id"] in wanted}}
        for row in rows:
            claim_id, cite = ids.new("c"), row.get("look", cites)
            held = tuple(dict.fromkeys(entry["evidence"] for entry in files_of.get(cite, ())))
            stored = {**row, "id": claim_id, "run": run, "evidence": held, "look": cite}
            recorded = w.claim(stored)
            made.append(claims.Claim.of({**stored, "recorded_at": recorded}))
        return Written(run, recorded, made, look, added, self.ledger.tip())


def _unposed(before: derive.Beliefs, after: derive.Beliefs) -> tuple[str, ...]:
    """The looks that had a pose with a facing before a call and have none after it: a correction can leave a chain of looks unposed."""
    held = {look.id: look for look in after.looks.all()}
    return tuple(look.id for look in before.looks.all() if looks.faces(look.body) and not looks.faces(held[look.id].body))


def _times(as_of: Any, known_at: Any) -> tuple[float | None, str | None]:
    """A question's `as_of` (a world time, as Unix seconds) and `known_at` (a record time, as stamps text); None for one not given."""
    return (None if as_of is None else stamps.seconds(stamps.parse(as_of, "as_of")),
            None if known_at is None else stamps.parse(known_at, "known_at"))
