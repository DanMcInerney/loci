"""Every VSI question's frames are reachable through the new tools, free and scripted (LEDGER-AND-MENTAL-MAP §7, Start here; e2e/vsi_frames.py
has the lookups, e2e/frames_check.py the checks): after the vsi-smoke the scripted agent opens the loci arm's real server over what its run
kept and finds each frame a question rests on by its time, through `recall looks` and `view`; and the tape arm's, through `frames`; each frame
back byte for byte as the field server served it. The loops are the smoke's own (the field server, the pose-free scripted agent, forced
losses).

    uv run --group e2e --group vsi --group dev pytest e2e/test_vsi_frames.py -q -n 0            # about a minute and a half

Skipped when VSI-Bench, PyAV or the posed home packages are absent (as test_vsi_loop.py)."""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor

import pytest

pytest.importorskip("av")
pytestmark = pytest.mark.xdist_group("vsi")

import vsi_frames
import vsi_played
from frames_check import table, tally

from loci_bench import field_replay, vsi_bench, vsi_data

needs_homes = pytest.mark.skipif(not (vsi_data.available() and (field_replay.packages_root() / "home-47333457" / "scenario.json").is_file()),
                                 reason="set LOCI_VSI_DATA and LOCI_PACKAGES to the VSI dataset and recorded home packages")


@needs_homes
@pytest.mark.parametrize("arm", ["loci", "tape"])
def test_every_vsi_questions_frames_come_back_as_served_through_looks_and_view_and_through_tapes_frames(arm):
    # Contract: for every question of the smoke's three videos (a posed home, two floor videos) each frame it rests on is found by its time
    # in the arm's index and returned as the frame the field server served. Regression caught: a keyframe the arm's server cannot find (a
    # look without its time, a frame folder that is not the one the field server filled), a `view` or `frames` that returns other bytes.
    played = vsi_played.smoke()
    tasks = vsi_bench.choose(vsi_played.SUBSET, "vsi-smoke")
    with ThreadPoolExecutor(max_workers=len(tasks)) as pool:                # one server per task, each over its own run folder
        needs = [need for found in pool.map(lambda task: vsi_frames.check(played.out, played.packages, task["id"], arm), tasks) for need in found]
    found = tally(needs)
    assert needs
    assert all(row["questions_found"] == row["questions"] and row["frames_found"] == row["frames"] for row in found.values()), "\n" + table(arm, found)
