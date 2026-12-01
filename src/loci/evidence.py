"""Evidence files: original bytes, stored by content under `evidence/ab/cd/<sha256>.<ext>`, never modified. The same
bytes always land in the same file, so adding a photo twice stores it once. A file's name is its hash, so the hash says whether the
file is still what was stored: `read` and `check` hold it to that, and a copy that has been damaged is put right when the same bytes
arrive again, the one way a stored file ever changes, and back to what its name says."""
from __future__ import annotations

import hashlib
import os
import tempfile
from pathlib import Path
from typing import Any

from .errors import LociError

MEDIA_TYPES = {".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png", ".gif": "image/gif", ".heic": "image/heic", ".heif": "image/heif",
               ".webp": "image/webp", ".tif": "image/tiff", ".tiff": "image/tiff", ".dng": "image/x-adobe-dng",
               ".txt": "text/plain", ".json": "application/json", ".mp4": "video/mp4", ".mov": "video/quicktime",
               ".npy": "application/x-npy"}
CHUNK = 1 << 20


def media_type(path: Path) -> str:
    return MEDIA_TYPES.get(path.suffix.lower(), "application/octet-stream")


def _final(root: Path, sha256: str, suffix: str) -> Path:
    return root / sha256[:2] / sha256[2:4] / f"{sha256}{suffix}"


def _digest(path: Path) -> str | None:
    """The SHA-256 of the file at `path`; None when there is no file to read."""
    try:
        with path.open("rb") as file:
            return hashlib.file_digest(file, "sha256").hexdigest()
    except OSError:
        return None


def _sync_folder(folder: Path) -> None:
    """Make a rename in `folder` last through a power cut; Windows cannot open a folder to sync it."""
    if os.name == "nt":
        return
    handle = os.open(folder, os.O_RDONLY)
    try:
        os.fsync(handle)
    finally:
        os.close(handle)


def read(path: Path, sha256: str) -> bytes | None:
    """The bytes kept at `path` when they are the ones `sha256` names; None when the file is damaged or gone."""
    try:
        data = path.read_bytes()
    except OSError:
        return None
    return data if hashlib.sha256(data).hexdigest() == sha256 else None


def check(place: Path, rows: list[dict[str, Any]]) -> tuple[str, dict[str, Any]]:
    """Every file of `rows` (the record's evidence rows) against its hash, as (text, data): how many are intact, then each one that
    is damaged or missing."""
    found: dict[str, list[dict[str, Any]]] = {"damaged": [], "missing": []}
    for row in rows:
        path = place / row["path"]
        if _digest(path) != row["sha256"]:
            found["damaged" if path.exists() else "missing"].append({"evidence": row["id"], "name": row["name"], "path": row["path"]})
    bad = [f"{state}: {item['name']} ({item['evidence']}) at {item['path']}" for state, items in found.items() for item in items]
    intact = len(rows) - len(bad)
    head = f"Checked {len(rows)} file(s): {intact} intact, {len(found['damaged'])} damaged, {len(found['missing'])} missing."
    return "\n".join([head, *bad]), {"checked": len(rows), "intact": intact, **found}


def store_file(root: Path, source: Path) -> dict:
    """Copy `source` into the evidence tree by its SHA-256 (hashing while copying). The bytes reach the disk before the file takes
    its name, because the record that names the file is committed durably after this. Returns sha256, the path relative to the
    place, size, media type and original name."""
    if not source.is_file():
        raise LociError("not_found", "no such file", where=str(source), allowed=["a path to an existing file"])
    root.mkdir(parents=True, exist_ok=True)
    digest, size = hashlib.sha256(), 0
    handle, temporary = tempfile.mkstemp(dir=root, prefix=".incoming-")
    try:
        with os.fdopen(handle, "wb") as out, source.open("rb") as src:
            while chunk := src.read(CHUNK):
                digest.update(chunk)
                out.write(chunk)
                size += len(chunk)
            out.flush()
            os.fsync(out.fileno())
        sha256 = digest.hexdigest()
        final = _final(root, sha256, source.suffix.lower())
        if _digest(final) == sha256:
            os.unlink(temporary)
        else:                                     # bytes not stored before, or a stored copy damaged since
            final.parent.mkdir(parents=True, exist_ok=True)
            os.replace(temporary, final)
            _sync_folder(final.parent)
    except BaseException:
        if os.path.exists(temporary):
            os.unlink(temporary)
        raise
    return {"sha256": sha256, "path": final, "size": size, "media_type": media_type(source), "name": source.name, "kind": "file"}
