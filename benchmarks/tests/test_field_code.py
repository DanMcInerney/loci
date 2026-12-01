"""The identity of the code a field run measures (field_code.code_identity), on a throwaway repository laid out like loci's: what a
session runs (src, benchmarks/loci_bench, benchmarks/arms, both pyproject.toml, uv.lock) is in it, bytes and untracked files included; docs,
FINDINGS, the task lists and tests are not, so editing them never invalidates a run."""
from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from loci_bench.field_code import code_identity

FILES = {"src/loci/memory.py": "w = 1\n", "benchmarks/loci_bench/field_run.py": "x = 1\n", "benchmarks/loci_bench/field_scenes.py": "y = 1\n",
         "benchmarks/arms/none.toml": 'name = "none"\n', "pyproject.toml": "[project]\n", "benchmarks/pyproject.toml": "[project]\n",
         "uv.lock": "lock\n", "FINDINGS.md": "# log\n", "docs/reference.md": "ref\n", "benchmarks/field/tasks.json": "{}\n",
         "benchmarks/tests/test_x.py": "def test(): pass\n", "tests/test_y.py": "def test(): pass\n", "e2e/test_field_loop.py": "pass\n"}


def run(root: Path, *args: str) -> str:
    return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *args], cwd=root, capture_output=True, check=True).stdout.decode().strip()


@pytest.fixture
def repo(tmp_path) -> Path:
    root = tmp_path / "repo"
    for name, text in FILES.items():
        (root / name).parent.mkdir(parents=True, exist_ok=True)
        (root / name).write_text(text, encoding="utf-8")
    run(root, "init", "-q")
    run(root, "add", "-A")
    run(root, "commit", "-q", "-m", "base")
    return root


def test_a_clean_checkout_is_its_head_and_an_empty_hash(repo):
    """Nothing differs from HEAD: the rev is HEAD's and the hash is ""."""
    assert code_identity(repo) == {"rev": run(repo, "rev-parse", "HEAD"), "dirty_sha256": ""}


@pytest.mark.parametrize("path", ["FINDINGS.md", "docs/reference.md", "benchmarks/field/tasks.json", "benchmarks/tests/test_x.py",
                                  "tests/test_y.py", "e2e/test_field_loop.py", "NOTES.md", "docs/new.md"])
def test_editing_or_adding_a_doc_a_task_list_or_a_test_does_not_change_the_identity(repo, path):
    """Regression (final review I3): the hash covered the whole repo's diff, so a FINDINGS entry (AGENTS.md requires one after an
    experiment) or a re-admission (tasks.json) between two looks made look 2 refuse as `code_changed`."""
    before = code_identity(repo)
    (repo / path).parent.mkdir(parents=True, exist_ok=True)
    (repo / path).write_text("an edit that no session runs\n", encoding="utf-8")
    assert code_identity(repo) == before


@pytest.mark.parametrize("path", ["src/loci/memory.py", "benchmarks/loci_bench/field_run.py", "benchmarks/loci_bench/field_scenes.py",
                                   "benchmarks/arms/none.toml", "pyproject.toml", "benchmarks/pyproject.toml", "uv.lock"])
def test_editing_what_a_session_runs_changes_the_identity_and_undoing_it_restores_it(repo, path):
    """An edit under any of the paths a session runs gives a non-empty hash, a different edit a different one, and the
    original text the clean identity again."""
    clean, original = code_identity(repo), (repo / path).read_text(encoding="utf-8")
    (repo / path).write_text(original + "# one\n", encoding="utf-8")
    one = code_identity(repo)
    (repo / path).write_text(original + "# two\n", encoding="utf-8")
    two = code_identity(repo)
    assert one["rev"] == clean["rev"] and one["dirty_sha256"] and two["dirty_sha256"] not in ("", one["dirty_sha256"])
    (repo / path).write_text(original, encoding="utf-8")
    assert code_identity(repo) == clean


@pytest.mark.parametrize("path", ["src/loci/new.py", "benchmarks/loci_bench/field_new.py", "benchmarks/arms/variant.toml"])
def test_a_new_untracked_file_a_session_would_run_changes_the_identity_and_its_content_counts(repo, path):
    """Regression (final review I3): untracked files were invisible, so a new module was run but never part of the code that was
    checked. Its content is hashed too: the same file with other text is another identity."""
    clean = code_identity(repo)
    (repo / path).write_text("a = 1\n", encoding="utf-8")
    first = code_identity(repo)
    (repo / path).write_text("a = 2\n", encoding="utf-8")
    second = code_identity(repo)
    assert first["dirty_sha256"] not in ("", clean["dirty_sha256"]) and second["dirty_sha256"] not in ("", first["dirty_sha256"])


def test_a_byte_the_locale_codec_lacks_is_hashed_not_turned_into_clean(repo):
    """Regression (final review I3): the diff was decoded in text mode with cp1252, this machine's locale, and a byte it does not
    define (U+201D in UTF-8 ends in 0x9D) made stdout None, so a dirty tree was recorded clean and became cache-eligible. Bytes are
    hashed: two edits that differ only in such a character give two different non-empty hashes, tracked or untracked."""
    path = repo / "benchmarks" / "loci_bench" / "field_run.py"
    path.write_text("x = 1\n# ”quoted”\n", encoding="utf-8")
    right = code_identity(repo)["dirty_sha256"]
    path.write_text("x = 1\n# “quoted“\n", encoding="utf-8")
    left = code_identity(repo)["dirty_sha256"]
    assert right and left and right != left
    (repo / "benchmarks" / "loci_bench" / "field_hostile.py").write_bytes("# ”\n".encode())
    assert code_identity(repo)["dirty_sha256"] not in ("", left)
