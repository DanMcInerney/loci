"""One free `vsi-smoke` played once per worker, for the tests that read what it left (test_vsi_loop.py, test_vsi_frames.py): the scripted
pose-free agent through the field server in every arm, `loci`, `none`, `context` and `tape`, on the local VSI-Bench and the posed home
packages. About 20 s."""
from __future__ import annotations

import atexit
import shutil
import tempfile
from functools import cache
from pathlib import Path
from types import SimpleNamespace

from loci_bench import vsi_bench, vsi_subset

SUBSET = vsi_subset.load()
ARMS = ["loci", "none", "context", "tape"]
WORKERS = 12                      # the loop plan's 9 runs (3 videos x loci, none, tape) play in one wave
ROOT = Path(tempfile.mkdtemp(prefix="vsi-smoke-"))
atexit.register(shutil.rmtree, ROOT, True)


@cache
def smoke() -> SimpleNamespace:
    """The smoke's run: `out` (its folder), `packages` (where its packages were built) and `done` (what `vsi_bench.run` returned)."""
    out, packages = ROOT / "out", ROOT / "pkgs"
    return SimpleNamespace(out=out, packages=packages, done=vsi_bench.run("vsi-smoke", ARMS, out=out, packages=packages, workers=WORKERS))
