"""Stored files are held to their hash (STORE §12, 8 November 2026): the bytes reach the disk before the file takes its name, a damaged
copy is put right when the same bytes arrive again, and `read` and `check` never pass off anything else as the file."""
from __future__ import annotations

import hashlib
import os
from pathlib import Path

from loci import evidence

BYTES = b"\xff\xd8\xff the frame as the sensor wrote it"
SHA = hashlib.sha256(BYTES).hexdigest()


def stored_in(tmp_path: Path, content: bytes = BYTES) -> tuple[Path, dict]:
    """A file kept in a new evidence tree: the tree and what `store_file` said of it."""
    source = tmp_path / "k1.jpg"
    source.write_bytes(content)
    root = tmp_path / "evidence"
    return root, evidence.store_file(root, source)


def rows_for(tmp_path: Path, item: dict, name: str = "k1.jpg") -> list[dict]:
    return [{"id": "e-1", "name": name, "sha256": item["sha256"], "path": item["path"].relative_to(tmp_path).as_posix()}]


def test_the_bytes_reach_the_disk_before_the_file_takes_its_name(tmp_path, monkeypatch):
    calls: list[str] = []
    real_fsync, real_replace = os.fsync, os.replace
    monkeypatch.setattr(os, "fsync", lambda fd: (calls.append("fsync"), real_fsync(fd))[1])
    monkeypatch.setattr(os, "replace", lambda a, b: (calls.append("replace"), real_replace(a, b))[1])
    stored_in(tmp_path)
    assert calls[:2] == ["fsync", "replace"]


def test_a_damaged_copy_is_put_right_when_the_same_bytes_arrive_again(tmp_path):
    root, item = stored_in(tmp_path)
    item["path"].write_bytes(b"what a torn write left")
    assert evidence.store_file(root, tmp_path / "k1.jpg")["path"] == item["path"]
    assert item["path"].read_bytes() == BYTES


def test_a_copy_that_went_missing_is_put_back_when_the_same_bytes_arrive_again(tmp_path):
    root, item = stored_in(tmp_path)
    item["path"].unlink()
    evidence.store_file(root, tmp_path / "k1.jpg")
    assert item["path"].read_bytes() == BYTES


def test_an_intact_copy_is_left_alone_and_no_stray_file_stays_behind(tmp_path, monkeypatch):
    root, item = stored_in(tmp_path)
    replaced: list[Path] = []
    monkeypatch.setattr(os, "replace", lambda a, b: replaced.append(Path(b)))
    evidence.store_file(root, tmp_path / "k1.jpg")
    assert replaced == [] and item["path"].read_bytes() == BYTES
    assert [path.name for path in root.rglob("*") if path.is_file()] == [item["path"].name]


def test_read_gives_the_bytes_only_while_they_are_the_ones_the_hash_names(tmp_path):
    _, item = stored_in(tmp_path)
    assert evidence.read(item["path"], SHA) == BYTES
    item["path"].write_bytes(BYTES + b"!")
    assert evidence.read(item["path"], SHA) is None
    item["path"].unlink()
    assert evidence.read(item["path"], SHA) is None


def test_check_counts_the_intact_and_names_each_damaged_and_missing_file(tmp_path):
    _, good = stored_in(tmp_path)
    assert evidence.check(tmp_path, rows_for(tmp_path, good)) == (
        "Checked 1 file(s): 1 intact, 0 damaged, 0 missing.", {"checked": 1, "intact": 1, "damaged": [], "missing": []})
    good["path"].write_bytes(b"not it")
    text, data = evidence.check(tmp_path, rows_for(tmp_path, good))
    assert (data["intact"], len(data["damaged"]), data["missing"]) == (0, 1, []) and data["damaged"][0]["name"] == "k1.jpg"
    assert text.splitlines()[0] == "Checked 1 file(s): 0 intact, 1 damaged, 0 missing." and text.splitlines()[1].startswith("damaged: k1.jpg (e-1) at ")
    good["path"].unlink()
    text, data = evidence.check(tmp_path, rows_for(tmp_path, good))
    assert (data["damaged"], len(data["missing"])) == ([], 1) and text.splitlines()[1].startswith("missing: k1.jpg (e-1) at ")


def test_check_of_a_place_with_no_files_says_so(tmp_path):
    assert evidence.check(tmp_path, [])[0] == "Checked 0 file(s): 0 intact, 0 damaged, 0 missing."
