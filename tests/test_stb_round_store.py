"""benchmarks/analysis/stb_round.py reading a real place: the claims of a copy, the things as they stood at a wall-clock time, and the kind
match with loci's own words. The pure parts of the script are tested in benchmarks/tests/test_stb_round.py; this is the part that needs
`loci` (the script imports it only to open a store), so it lives here."""
from __future__ import annotations

import importlib.util
import json
import time
from datetime import UTC, datetime
from pathlib import Path

import loci
from loci.identities import tokens

SCRIPT = Path(__file__).resolve().parents[1] / "benchmarks" / "analysis" / "stb_round.py"
T = "2026-12-14T09:40:00Z"


def _script():
    spec = importlib.util.spec_from_file_location("stb_round_store_test", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _sizes(folder: Path) -> dict[str, int]:
    return {path.name: path.stat().st_size for path in sorted(folder.iterdir())}


def test_the_things_at_a_time_are_those_recorded_by_then_and_the_run_folder_is_left_as_it_was(tmp_path):
    # Contract: open_claims reads a copy (the place's files are the same afterwards); things_at(claims, when) keeps the claims recorded
    # at or before `when` (wall clock), so a question's store is the store as the agent had written it when the question came.
    stb = _script()
    place = tmp_path / "loci-store"
    with loci.open(place) as memory:
        memory.remember({"time": T, "seen": [{"id": "new", "kind": "mug", "at": {"x": 1, "y": 1, "sigma_m": 0.1}}]})
        between = time.time()
        time.sleep(0.05)
        memory.remember({"time": T, "seen": [{"id": "new", "kind": "floor lamp", "at": {"x": 2, "y": 1, "sigma_m": 0.1}}]})
    before = _sizes(place)
    claims = stb.open_claims(place)
    assert _sizes(place) == before
    assert sorted(t.kind for t in stb.things_at(claims)) == ["floor lamp", "mug"]
    assert [t.kind for t in stb.things_at(claims, between)] == ["mug"]
    assert stb.things_at(claims, datetime(2026, 1, 1, tzinfo=UTC).timestamp()) == []


def _release(root: Path, case: str, k0: int, questions: list[tuple[str, str, str, str]], frames: list[list[tuple[str, float, float]]]) -> Path:
    """A release with one case: questions are (qid, family, kind, gold type); frames[i] the oracle detections (kind, x, y) of frame k0 + i."""
    private = root / "private" / case
    private.mkdir(parents=True)
    (private / "case.json").write_text(json.dumps({"case": case, "script": "s", "k0": k0}), encoding="utf-8")
    (private / "questions.jsonl").write_text("".join(json.dumps({"qid": q, "slots": {"kind": kind, "attributes": {}}}) + "\n" for q, _, kind, _ in questions),
                                             encoding="utf-8")
    (private / "gold.jsonl").write_text("".join(json.dumps({"qid": q, "family": family, "gold": {"type": gold}}) + "\n" for q, family, _, gold in questions),
                                        encoding="utf-8")
    oracle = root / "scripts" / "s" / "perception"
    oracle.mkdir(parents=True)
    (oracle / "oracle.jsonl").write_text("".join(
        json.dumps({"k": k0 + i, "detections": [{"kind": kind, "center_map": [x, y, 0.0], "extent_m": [0.2, 0.2], "attributes": {}}
                                                for kind, x, y in frame]}) + "\n" for i, frame in enumerate(frames)), encoding="utf-8")
    return root


def _mug(x: float, y: float) -> dict:
    return {"time": T, "seen": [{"id": "new", "kind": "mug", "at": {"x": x, "y": y, "sigma_m": 0.1}}]}


def test_the_asked_kind_and_its_instances_are_read_from_the_store_as_it_stood_when_the_question_was_served(tmp_path):
    # Contract (capture): per answerable object question, the store's things of the asked kind at the wall-clock time the ask was served
    # (not the final store) against the oracle's objects of that kind shown by the ask's frame (frames count from the case's k0): `held`
    # is any thing, `stored` how many, `truth` how many shown; the instances measure is min(stored, truth) over truth, and the store's
    # things above the truth are the overcount. Unanswerable questions and other families are out of the measure.
    stb = _script()
    mug, lamp, sofa = ("mug", 1, 1), ("floor_lamp", 5, 5), ("sofa", 7, 7)
    questions = [("qm1", "object_where", "mug", "position"), ("ql1", "ego_mem", "floor_lamp", "offset"), ("qs1", "way_to", "sofa", "heading"),
                 ("qm2", "object_where", "mug", "position"), ("qu", "ego_mem", "mug", "unknown"), ("qc", "clear_path", "mug", "heading")]
    data = _release(tmp_path / "release", "case1", 10, questions, [[mug, ("mug", 3, 1), lamp], [("person", 2, 2)], [sofa, ("mug", 9, 9)]])
    case = tmp_path / "run" / "cases" / "case1"
    with loci.open(case / "loci-store") as memory:
        memory.remember(_mug(1, 1))
        first = time.time()
        time.sleep(0.05)
        memory.remember(_mug(3, 1))
        memory.remember(_mug(3.2, 1.1))
        memory.remember(_mug(8, 8))
        second = time.time()
        time.sleep(0.05)
        memory.remember({"time": T, "seen": [{"id": "new", "kind": "sofa", "at": {"x": 7, "y": 7, "sigma_m": 0.1}}]})
    asks = [{"time": first, "now_k": 1, "labels": {"Q1": "qm1", "Q2": "ql1", "Q3": "qu", "Q4": "qc"}},
            {"time": second, "now_k": 2, "labels": {"Q1": "qm2", "Q2": "qs1"}}]
    facts = {"last_k": 2, "asks": asks}
    rows = {q: {"scope": "memory"} for q, *_ in questions}
    got = stb.capture(case, data, facts, rows, {"script": "s"})
    by_qid = {q["qid"]: q for q in got["questions"]}
    assert set(by_qid) == {"qm1", "ql1", "qs1", "qm2", "qu"}                       # the clear_path question is not an object question
    # ask 1 (frames 10-11): one mug stored of two shown, no lamp stored of one shown; ask 2 (frames 10-12): four mugs of three shown, and
    # the sofa only written after the ask, so not held then although the final store (5 things) holds it
    assert [(by_qid[i]["held"], by_qid[i]["stored"], by_qid[i]["truth"]) for i in ("qm1", "ql1", "qm2", "qs1")] == \
        [(True, 1, 2), (False, 0, 1), (True, 4, 3), (False, 0, 1)]
    assert by_qid["qu"]["answerable"] is False and got["things"] == 5
    summary = {"score_all": None, "score_memory": None, "compactions": None, "tokens_in": None, "tokens_out": None, "wall_min": None,
               "memory_families": {}, "remember": 0, **got}
    agg = stb.aggregate([summary])
    assert agg["object_questions"] == {"held": 2, "n": 4} and agg["instances"] == {"matched": 1 + 0 + 3 + 0, "truth": 2 + 1 + 3 + 1, "over": 1}

    stb = _script()
    with loci.open(tmp_path / "place") as memory:
        memory.remember({"time": T, "seen": [{"id": "new", "kind": "floor lamps", "at": {"x": 2, "y": 1, "sigma_m": 0.1}}]})
    vocab = stb.vocabulary(stb.things_at(stb.open_claims(tmp_path / "place")), tokens)
    assert stb.holds("floor_lamp", vocab, tokens) and stb.holds("lamp", vocab, tokens) and not stb.holds("mug", vocab, tokens)
