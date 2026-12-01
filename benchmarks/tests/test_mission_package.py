"""The mission package contract (MISSION-TESTS.md §3): a package that keeps it loads with each question's checkpoint,
and every way truth or an impossible question could enter one is named by `validate`."""
from __future__ import annotations

import json

import pytest
from mission_scene import home

from loci_bench import mission_package
from loci_bench.errors import BenchError


def _rewrite(folder, name, change):
    path = folder / name
    if name.endswith(".jsonl"):
        rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
        change(rows)
        path.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
    else:
        value = json.loads(path.read_text(encoding="utf-8"))
        change(value)
        path.write_text(json.dumps(value), encoding="utf-8")


def test_a_package_that_keeps_the_contract_loads_with_its_checkpoints(tmp_path):
    folder = home(tmp_path / "home-test")
    assert mission_package.validate(folder) == []
    package = mission_package.load(folder)
    assert package.id == "home-test" and len(package.frames) == 10 and package.camera["width"] == 128
    question = package.question("q-dist-table")
    assert question["checkpoint_t_s"] == package.frames[6]["t_s"] == 12.0
    assert question["keyframe_interval_s"] == 2.0                  # the median keyframe gap: last_seen's floor
    assert package.start == pytest.approx(1790676000.0) and mission_package.packages(tmp_path) == [folder]
    _rewrite(folder, "questions.jsonl", lambda rows: rows[5].update(truth="B"))           # a choice's truth by its letter
    assert mission_package.validate(folder) == []


@pytest.mark.parametrize("name,change,problem", [
    ("frames.jsonl", lambda rows: rows[0].update(visible=["sofa-1"]), "not agent-facing"),
    ("frames.jsonl", lambda rows: rows[1].update(image="images/sofa-1.png"), "does not exist"),
    ("frames.jsonl", lambda rows: rows[2]["pose"].pop("rotation_xyzw"), "pose needs"),
    ("frames.jsonl", lambda rows: rows[3].update(t_s=0.0), "must increase"),
    ("questions.jsonl", lambda rows: rows[0].update(after_frame=10), "is not a keyframe index"),
    ("questions.jsonl", lambda rows: rows[5].update(truth="D. sofa"), "truth names one of them"),
    ("questions.jsonl", lambda rows: rows[5].update(truth="D"), "truth names one of them"),
    ("questions.jsonl", lambda rows: rows[1].update(truth=None), "finite number"),
    ("visibility.jsonl", lambda rows: rows[0]["visible"][0].update(id="ghost"), "no truth object"),
    ("visibility.jsonl", lambda rows: rows[0]["visible"][0].update(seen="yes"), "seen is a boolean"),
    ("scenario.json", lambda value: value.update(frames=11), "scenario.frames"),
])
def test_validate_names_each_breach_of_the_contract(tmp_path, name, change, problem):
    folder = home(tmp_path / "home-test")
    _rewrite(folder, name, change)
    problems = mission_package.validate(folder)
    assert any(problem in p for p in problems), problems


def test_truth_words_in_agent_facing_frames_are_a_leak(tmp_path):
    """An image path or any frames.jsonl text naming a truth object is how an answer leaks through file names (§6)."""
    folder = home(tmp_path / "home-test")
    (folder / "images" / "0000.png").rename(folder / "images" / "grey sofa.png")
    _rewrite(folder, "frames.jsonl", lambda rows: rows[0].update(image="images/grey sofa.png"))
    assert any("truth's object ids or names" in p and "grey sofa" in p for p in mission_package.validate(folder))


def test_a_missing_file_is_one_problem_and_load_refuses(tmp_path):
    folder = home(tmp_path / "home-test")
    (folder / "truth.json").unlink()
    assert len(mission_package.validate(folder)) == 1
    with pytest.raises(BenchError, match="invalid_package"):
        mission_package.load(folder)


def test_a_last_seen_question_gets_the_larger_gap_around_its_truths_keyframe(tmp_path):
    """Keyframes are not evenly spaced: the coverage tolerance of last_seen is the larger gap from the truth's keyframe to its
    neighbours (2 s here, the median is 1 s), set by load and left alone when the row has one."""
    folder = home(tmp_path / "home-test")
    _rewrite(folder, "frames.jsonl", lambda rows: [r.update(t_s=float(r["index"] + (1 if r["index"] >= 3 else 0)),
                                                            time=f"2026-09-29T10:00:{r['index'] + (1 if r['index'] >= 3 else 0):02d}Z")
                                                   for r in rows])
    _rewrite(folder, "questions.jsonl", lambda rows: [r.update(truth=4.0) for r in rows if r["family"] == "last_seen"])
    package = mission_package.load(folder)
    last = package.question("q-last-sofa")
    assert last["keyframe_interval_s"] == 1.0 and last["keyframe_gap_s"] == 2.0          # frame 3 at 4 s: gaps 2 s before, 1 s after
    assert "keyframe_gap_s" not in package.question("q-count-chair")
    _rewrite(folder, "questions.jsonl", lambda rows: [r.update(keyframe_gap_s=0.5) for r in rows if r["family"] == "last_seen"])
    assert mission_package.load(folder).question("q-last-sofa")["keyframe_gap_s"] == 0.5
