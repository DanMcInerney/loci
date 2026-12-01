from __future__ import annotations

from pathlib import Path

import pytest

import loci


@pytest.fixture
def memory(tmp_path: Path) -> loci.Memory:
    """A fresh place under tmp_path, opened for an agent and closed at the end."""
    opened = loci.open(tmp_path / "home", create=True, producer="agent")
    yield opened
    opened.close()


@pytest.fixture
def recorded_memory(tmp_path: Path) -> loci.Memory:
    """A fresh place under tmp_path, opened as the agent's server of a loop that records the looks (`recorded=True`)."""
    opened = loci.open(tmp_path / "recorded-home", create=True, producer="agent", recorded=True)
    yield opened
    opened.close()


@pytest.fixture
def files(tmp_path: Path) -> Path:
    """A files folder: two different small files and a copy of one of them."""
    folder = tmp_path / "files"
    (folder / "sub").mkdir(parents=True)
    (folder / "k1.jpg").write_bytes(b"\xff\xd8\xff" + b"one" * 40)
    (folder / "k2.jpg").write_bytes(b"\xff\xd8\xff" + b"two" * 40)
    (folder / "copy.jpg").write_bytes(b"\xff\xd8\xff" + b"one" * 40)
    return folder
