"""The place folder (BUILD-PLAN §1.1): what makes a folder a place, how a folder is checked, and how a place is made when two processes
may make it at the same moment (the loop's server and the agent's server start together in a benchmark).

A place is `place.json` and `ledger.sqlite` in one folder. Making one is three steps, each safe to run twice at once: the folder, the
ledger (`Ledger.create_or_open`: one transaction under SQLite's write lock) and, last and whole, `place.json` (a draft renamed into
place). So `place.json` means a complete place; a folder holding only what making a place leaves (a ledger and SQLite's side files, a
draft) is a place being made, by another process or by one that stopped, and whoever opens it with `create` joins in. Any other
folder is never touched. Standard library only."""
from __future__ import annotations

import json
from pathlib import Path

from . import ids
from .errors import LociError
from .ledger import Ledger

PLACE_FILE, LEDGER_FILE, EVIDENCE_DIR = "place.json", "ledger.sqlite", "evidence"
FORMAT, SCHEMA = "loci-place", 3
_DRAFT = PLACE_FILE + ".{}.tmp"
_LEFT = {LEDGER_FILE, *(LEDGER_FILE + suffix for suffix in ("-wal", "-shm", "-journal"))}      # what a ledger being made leaves


def open_ledger(root: Path, create: bool) -> Ledger:
    """The ledger of the place at `root`, making the place first when `create` is true and the folder holds none (`prepare`)."""
    making = prepare(root, create)
    ledger = Ledger.create_or_open(root / LEDGER_FILE)
    if making:
        try:
            publish(root)
        except BaseException:
            ledger.close()
            raise
    return ledger


def _making(names: set[str]) -> bool:
    """Whether a folder with these entries holds nothing but what making a place leaves: none at all, or a ledger with SQLite's side
    files, or a place.json draft."""
    return all(name in _LEFT or (name.startswith(PLACE_FILE + ".") and name.endswith(".tmp")) for name in names)


def _foreign(root: Path) -> LociError:
    return LociError("not_a_place", "this folder is not a loci place, and loci does not add files to other folders", where=str(root),
                     allowed=["an empty folder", "a new path", "a loci place"])


def publish(root: Path) -> None:
    """Write place.json, last and whole: the text goes to a file of its own, renamed to place.json, so no process ever reads half of
    it. Two processes making one place both write the same text; the later rename finds the first in place and leaves it. Once the
    place stands, every draft is removed, ours and those of processes that stopped (a live process whose draft goes loses only its
    rename, which the standing place makes harmless; a draft that cannot be removed now, because Windows still holds it, is left)."""
    marker, draft = root / PLACE_FILE, root / _DRAFT.format(ids.new("p"))
    draft.write_text(json.dumps({"format": FORMAT, "schema": SCHEMA}, indent=2) + "\n", encoding="utf-8")
    try:
        draft.rename(marker)
    except OSError:
        if not marker.is_file():                                   # Windows refuses to rename onto a place.json already there
            raise
    finally:
        _remove(draft)
    for stale in root.glob(_DRAFT.format("*")):
        _remove(stale)


def _remove(draft: Path) -> None:
    try:
        draft.unlink(missing_ok=True)
    except OSError:
        pass


def _checked(marker: Path) -> None:
    """Refuse a place.json that is not a place of this schema."""
    try:
        info = json.loads(marker.read_text(encoding="utf-8"))
    except ValueError:
        raise LociError("not_a_place", "place.json cannot be read", where=str(marker), allowed=["a place made by loci"]) from None
    if not isinstance(info, dict) or info.get("format") != FORMAT:
        raise LociError("not_a_place", "place.json is not a loci place", where=str(marker), allowed=["a place made by loci"])
    if info.get("schema") == 1:
        raise LociError("old_place", "this place was made by loci before 18 October 2026", where=str(marker.parent),
                        allowed=["open it with the pre-plug-and-play tag"])
    if info.get("schema") == 2:
        raise LociError("old_place", "this place was made by loci before 19 October 2026", where=str(marker.parent),
                        allowed=["open it with loci at commit 6832db6"])
    if info.get("schema") != SCHEMA:
        raise LociError("not_a_place", f"place.json has schema {info.get('schema')!r}", where=str(marker), allowed=[f"schema {SCHEMA}"])


def prepare(root: Path, create: bool) -> bool:
    """Make `root` ready to be a place folder, or refuse. A folder that is not a place is never littered. True when it holds no place
    yet and the caller is to make one (`open_ledger`).

    The folder is listed once and both questions are answered from that listing (is there a place.json? is anything else in the
    way?), so a process publishing place.json while this one looks can never make a complete place read as a foreign folder."""
    if root.exists() and not root.is_dir():
        raise _foreign(root)
    names = {entry.name for entry in root.iterdir()} if root.exists() else set()
    marker = root / PLACE_FILE
    if PLACE_FILE in names and marker.is_file():
        _checked(marker)
        return False
    if not _making(names):
        raise _foreign(root)
    if not create:
        raise LociError("not_a_place", "there is no place here", where=str(root), allowed=["a loci place", "create=True"])
    root.mkdir(parents=True, exist_ok=True)
    return True
