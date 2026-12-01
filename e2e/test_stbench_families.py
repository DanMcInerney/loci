"""Every SpatiotemporalBench question family is answerable through the new tools, free and scripted (LEDGER-AND-MENTAL-MAP §7, Start here:
"the scripted agent answering every SpatiotemporalBench and VSI question family through `looks` and `view`"; e2e/stb_replay.py is the
replay, e2e/frames_check.py the lookups). A case of the release is replayed through the benchmark's frames feed into a real `loci serve`
(one `remember` a frame) and the real tape server, and each question's evidence frames are found again by the time the header showed them:
`recall looks` then `view` for loci, `frames` for tape, each frame back byte for byte as served.

    uv run --group e2e --group dev pytest e2e/test_stbench_families.py -q -n 4        # about a minute, one group a case

Skipped only when the release data is missing (`LOCI_STBENCH_DATA`, default in stb_replay.py). `uv run --group e2e python e2e/stb_replay.py`
prints the per-family counts."""
from __future__ import annotations

import pytest
import stb_replay
from frames_check import table, tally

pytestmark = pytest.mark.skipif(not stb_replay.available(), reason=f"no SpatiotemporalBench release data at {stb_replay.DATA} (set LOCI_STBENCH_DATA)")


def test_the_chosen_cases_hold_every_question_family_with_evidence_frames_and_all_of_it_inside_the_case():
    # Contract: the check covers every family of the release, not the ones that happened to be easy. Regression caught: a case swapped for
    # another that lacks a family (the check would still pass, over fewer families), or a question whose evidence lies outside the frames
    # the case serves (`load` refuses it).
    held = {q.family for case in stb_replay.CASES for q in stb_replay.load(case).questions}
    assert held == set(stb_replay.FAMILIES), sorted(set(stb_replay.FAMILIES) ^ held)


@pytest.mark.parametrize("case", [pytest.param(case, marks=pytest.mark.xdist_group(f"stb-families-{case[:6]}")) for case in stb_replay.CASES])
def test_every_questions_evidence_frames_come_back_as_served_through_looks_and_view_and_through_tapes_frames(case, tmp_path):
    # Contract: for each question of the case, at the moment it is asked, each frame it rests on is found by its time and returned byte for
    # byte as the benchmark served it: through loci's `recall looks` and `view`, and through tape's `frames`. Regression caught: a look not
    # indexed by its time, a `view` that returns another file or a re-encoded one, a frame the feed had not yet written when its question came,
    # a header clock the arms cannot read.
    loci, tape = stb_replay.check(case, tmp_path)
    for arm, needs in (("loci", loci), ("tape", tape)):
        found = tally(needs)
        assert needs and all(row["questions_found"] == row["questions"] and row["frames_found"] == row["frames"] for row in found.values()), (
            "\n" + table(f"{case} {arm}", found))
