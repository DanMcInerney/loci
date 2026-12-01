"""The identity of the code a T3 field run measures (field_run records it in plan.json and checks it before every paid launch;
field_bench compares it across looks). HEAD plus a sha256 over what a session runs and nothing else: `git diff HEAD` and every
untracked file under CODE_PATHS. Docs, FINDINGS, tasks.json and tests are outside it, so editing them never invalidates a run."""
from __future__ import annotations

import hashlib
import subprocess
from pathlib import Path

from .errors import BenchError

ROOT = Path(__file__).resolve().parents[2]
# git pathspecs: what a session runs
CODE_PATHS = ("src", "benchmarks/loci_bench", "benchmarks/arms", "pyproject.toml", "benchmarks/pyproject.toml", "uv.lock")


def code_identity(root: Path = ROOT) -> dict:
    """{"rev": HEAD, "dirty_sha256": the hash, "" when nothing under CODE_PATHS differs from HEAD}. Hashed as bytes, not text: a
    diff holding a byte the locale's codec lacks (cp1252 has no U+201D) must not turn into "clean"."""
    def git(*args: str) -> bytes:
        try:
            return subprocess.run(["git", *args], cwd=root, capture_output=True, check=True).stdout
        except (OSError, subprocess.SubprocessError) as failure:
            raise BenchError("no_code_identity", f"the code's identity could not be read: {failure}", where=str(root),
                            allowed=["a git checkout"]) from failure
    diff = git("diff", "--binary", "HEAD", "--", *CODE_PATHS)
    new = sorted(name for name in git("ls-files", "-z", "--others", "--exclude-standard", "--", *CODE_PATHS).split(b"\0") if name)
    digest = hashlib.sha256(diff)
    for name in new:
        try:
            digest.update(b"\0" + name + b"\0" + (root / name.decode("utf-8")).read_bytes())
        except OSError as failure:
            raise BenchError("no_code_identity", f"{name.decode('utf-8', 'replace')} could not be read: {failure}", where=str(root),
                            allowed=["a git checkout"]) from failure
    return {"rev": git("rev-parse", "HEAD").decode().strip(), "dirty_sha256": digest.hexdigest() if diff or new else ""}
