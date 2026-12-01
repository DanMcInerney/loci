"""External benchmark datasets and generated packages, shared by runners and their data-dependent checks."""
from __future__ import annotations

import os
from pathlib import Path


def directory(default: str, *, env: str | None = None, given: str | Path | None = None) -> Path:
    override = given or (os.environ.get(env) if env else None)
    return Path(override or Path.home() / ".loci" / "benchmarks" / default).expanduser().resolve()
