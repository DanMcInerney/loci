"""The recorded source of T3 field missions (field_replay): a mission package replayed through the session as the route's own
keyframes, in the pose frame, with the package's questions asked after forced losses and scored by mission_score. The fixture
package-mini is six synthetic keyframes: the camera starts at world (10, 5, 1.5) facing +y, so every expected pose below is that
route re-expressed with keyframe 0 as the origin and x along its heading (derived by hand in each test's comment)."""
from __future__ import annotations

import io
import json
import math
import tempfile
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
import pytest
from PIL import Image

from loci_bench import field_arms, field_grade, field_replay, mission_package, mission_score, stamps
from loci_bench.errors import BenchError
from loci_bench.field_session import FieldSession
from loci_bench.field_types import ASKS, COMPACTIONS, STEPS, Scenario, append, rows

FIXTURES = Path(__file__).resolve().parent / "fixtures"
PACKAGE = FIXTURES / "package-mini"
GO = {"go": [1.0, 0.0]}
ANCHOR = "2026-10-18T09:00:00Z"      # the world time keyframe 0 is shifted to; a fixed one keeps `time` reproducible
GRADER_ONLY = ("obj-chair", "obj-walker", "synthetic fixture", "grader-only", "package-mini", "world (10")
AGENT_ASK_KEYS = {"id", "text", "kind", "options", "unit"}


@pytest.fixture
def package():
    return mission_package.load(PACKAGE)


def _observations(package, actions):
    sim = field_replay.ReplaySim(package, anchor=ANCHOR)
    return [sim.start(), *(sim.act(action) for action in actions)]


def _answer(question: dict, value) -> dict:
    return {"answer": value, "low": None, "high": None, "confidence": 0.6, "unknown": False, "basis": "test"}


def test_keyframes_arrive_in_recorded_order_whatever_the_action(package):
    """Observation n is keyframe n (its time shifted to the anchor, its own pixels) however the agent acts; the route is not steerable."""
    obs = _observations(package, [GO, {"turn": 90}, {"wait": 5}, {"look": [3.0, 3.0]}, GO])
    assert [o.step for o in obs] == [0, 1, 2, 3, 4, 5]
    assert [o.t_s for o in obs] == [0.0, 2.0, 4.0, 6.0, 8.0, 10.0]
    assert [o.time for o in obs] == [f"2026-10-18T09:00:{2 * i:02d}.000000Z" for i in range(6)]
    for i, o in enumerate(obs):                              # each frame's own flat colour (40i, 90, 200 - 30i), distinct bytes
        assert Image.open(io.BytesIO(o.png)).convert("RGB").getpixel((0, 0)) == (40 * i, 90, 200 - 30 * i)
    assert len({o.png for o in obs}) == 6


def test_a_package_recorded_long_ago_is_shown_as_a_world_happening_now_with_its_offsets_and_t_s_kept(package):
    """The fixture was recorded on 2026-09-29. An agent that recalls without `as_of` is read at the wall clock, so the replay shifts
    every keyframe's time by one amount: keyframe 0 at the anchor (by default now, to the second), later ones at their recorded offsets
    (the milliseconds of a real package too); `t_s` and the truth are the package's own."""
    before = datetime.now(UTC).replace(microsecond=0)
    sim = field_replay.ReplaySim(package)
    obs = [sim.start(), *(sim.act(GO) for _ in range(5))]
    after = datetime.now(UTC)
    moments = [stamps.moment(o.time, "time") for o in obs]
    assert before <= moments[0] <= after and [(m - moments[0]).total_seconds() for m in moments] == [o.t_s for o in obs] == [0.0, 2.0, 4.0, 6.0, 8.0, 10.0]
    assert [o.truth for o in obs] == [o.truth for o in _observations(package, [GO] * 5)]
    millis = package.frames[1] | {"time": "2026-09-29T12:00:01.382Z", "t_s": 1.382}
    package.frames[1] = millis
    assert field_replay.ReplaySim(package, anchor=ANCHOR).act(GO).time == "2026-10-18T09:00:01.382000Z"


def test_a_malformed_action_is_refused_and_the_route_does_not_advance(package):
    """An action must be one known key; a refusal leaves the next observation the same one."""
    sim = field_replay.ReplaySim(package)
    sim.start()
    with pytest.raises(BenchError) as error:
        sim.act({"fly": 3})
    assert error.value.code == "invalid_action"
    assert sim.act(GO).step == 1


def test_the_route_ends_with_the_last_keyframe(package):
    """There is no observation after the last keyframe."""
    sim = field_replay.ReplaySim(package)
    sim.start()
    for _ in range(5):
        sim.act(GO)
    with pytest.raises(BenchError) as error:
        sim.act(GO)
    assert error.value.code == "mission_over"


def test_a_recorded_package_has_no_perception_to_choose(package):
    """A recorded task is images only: ReplaySim takes the package and nothing else, and its observations hold no detections."""
    with pytest.raises(TypeError):
        field_replay.ReplaySim(package, "text")
    assert field_replay.ReplaySim(package).start().seen == []


def test_rotation_is_the_matrix_of_a_quaternion_xyzw():
    """The local numpy `rotation` (the old loci.geometry's, no longer imported): the identity, a quarter turn about z and a quaternion
    that is not unit length (normalised first)."""
    np.testing.assert_allclose(field_replay.rotation([0, 0, 0, 1]), np.eye(3), atol=1e-12)
    quarter = math.sqrt(0.5)
    np.testing.assert_allclose(field_replay.rotation([0, 0, quarter, quarter]), [[0, -1, 0], [1, 0, 0], [0, 0, 1]], atol=1e-12)
    np.testing.assert_allclose(field_replay.rotation([0, 0, 2 * quarter, 2 * quarter]), field_replay.rotation([0, 0, quarter, quarter]))


def test_poses_are_in_the_pose_frame_with_keyframe_0_at_the_origin(package):
    """World poses (10,5,1.5) (10,8,1.5) (10,11,1.5) [turn to face -x] (10,11,1.5) (7,11,1.5) (7,11,2.5), the camera facing +y at the
    start, become x along +y of the world: (0,0,0) (3,0,0) (6,0,0) then facing -x = 90 degrees left, (6,0,0) (6,3,0) (6,3,1)."""
    obs = _observations(package, [GO] * 5)
    assert [(o.pose["x"], o.pose["y"], o.pose["z"], o.pose["heading_deg"]) for o in obs] == [
        (0, 0, 0, 0), (3, 0, 0, 0), (6, 0, 0, 0), (6, 0, 0, 90), (6, 3, 0, 90), (6, 3, 1, 90)]
    assert [o.position_m for o in obs][4] == pytest.approx([6.0, 3.0, 0.0])
    assert all(o.pose["sigma_m"] == field_replay.SIGMA_M and o.seen == [] for o in obs)
    assert [o.moved for o in obs] == ["the recorded route starts here"] + [
        f"followed the recorded route, {n} m" for n in ("3.0", "3.0", "0.0", "3.0", "1.0")]
    assert obs[0].camera == {"width": 32, "height": 24, "fx": 30.0, "fy": 30.0, "cx": 16.0, "cy": 12.0}


def test_the_camera_rotation_is_camera_to_pose_frame(package):
    """x right, y down, z forward: facing +x (keyframe 0) the right axis is -y; after the turn to face +y (pose frame) it is +x."""
    obs = _observations(package, [GO] * 3)
    np.testing.assert_allclose(obs[0].rotation, [[0, 0, 1], [-1, 0, 0], [0, -1, 0]], atol=1e-9)
    np.testing.assert_allclose(obs[3].rotation, [[1, 0, 0], [0, 0, 1], [0, -1, 0]], atol=1e-9)


def test_truth_rows_match_the_package(package):
    """Things are the truth objects' positions at each keyframe's time in the pose frame (the walker moves from world (12,5) to (12,15)
    over 10 s: (0,-2) (2,-2) (4,-2) ... (10,-2); the chair stays at (10,0)), z being the ground 1.5 m below keyframe 0; shown and
    identified are the visibility entries marked seen (an absent mark counts as seen)."""
    obs = _observations(package, [GO] * 5)
    chair = [-1.5] * 6
    assert [o.truth["things"]["obj-chair"] for o in obs] == [[10.0, 0.0, z] for z in chair]
    assert [o.truth["things"]["obj-walker"] for o in obs] == [[x, -2.0, -1.5] for x in (0.0, 2.0, 4.0, 6.0, 8.0, 10.0)]
    assert [o.truth["shown"] for o in obs] == [["obj-chair"], ["obj-chair"], ["obj-chair", "obj-walker"], [], ["obj-walker"], ["obj-walker"]]
    assert all(o.truth["identified"] == o.truth["shown"] and o.truth["det"] == {} for o in obs)
    assert [o.truth["walked_m"] for o in obs] == [0.0, 3.0, 3.0, 0.0, 3.0, 1.0]
    assert obs[3].truth["pose"] == {"x": 6.0, "y": 0.0, "z": 0.0, "heading_deg": 90.0}


def test_the_declared_ground_is_expressed_in_the_pose_frame(package):
    """The package's ground is world z = 0 and keyframe 0 is 1.5 m up, so the pose frame's ground is at z = -1.5."""
    assert field_replay.ground(package) == {"frame": "pose", "height_m": -1.5}


def test_the_scenario_names_the_package_and_forces_a_loss_before_each_checkpoint(package):
    """Checkpoints are after keyframes 2, 4 (two questions) and 5, so the losses fall at 1, 3 and 4 and three after-loss asks follow."""
    assert field_replay.loss_steps(package) == [1, 3, 4]
    scene = field_replay.scenario(package)
    assert (scene.template, scene.steps, scene.mission) == ("package-mini", 6, "Keep track of the chair and the walker.")
    assert scene.world == {"source": "recorded", "package": "package-mini"}
    assert scene.asks == {"after_loss": {"k": 1, "families": ["package"], "max": 3}}
    assert scene.robot["drone"] is True                      # a declared ground makes it a flight: the pose carries z
    assert Scenario.from_json(scene.to_json()) == scene
    assert field_replay.scenario(package, loss_after=[1]).asks["after_loss"]["max"] == 1


def _play(tmp_path, package, losses, answers):
    """Play over the recorded route: a compaction row is written after each step in `losses`, and every ask is answered
    from `answers` (question id -> value). Returns (run folder, the packets in order)."""
    run = tmp_path / "run"
    session = FieldSession(field_replay.ReplaySim(package), run, instantiate=field_replay.instantiate(package))
    packets = [session.step()[0]]
    while packets[-1]["status"] != "end":
        last = packets[-1]
        if last.get("ask"):
            session.report(last["ask"]["id"], {q["id"]: _answer(q, answers[q["id"]]) for q in last["ask"]["questions"]})
        if last["step"] in losses:
            append(run / COMPACTIONS, {"time": "2026-10-01T10:00:00Z", "trigger": "forced", "pre_tokens": 0})
        packets.append(session.step(GO)[0])
    return run, packets


ANSWERS = {"mini-last-seen": 2.0, "mini-direction": "B. away", "mini-count": 3, "mini-distance": 4.0}


def test_each_checkpoint_ask_arrives_one_step_after_its_forced_loss(tmp_path, package):
    """A loss after step 1, 3 and 4 puts the asks at steps 2, 4 and 5 with exactly that checkpoint's questions, and nothing is asked
    anywhere else; with no loss nothing is asked at all."""
    _, packets = _play(tmp_path / "lost", package, {1, 3, 4}, ANSWERS)
    asked = {p["step"]: [q["id"] for q in p["ask"]["questions"]] for p in packets if p.get("ask") and p["status"] == "ok"}
    assert asked == {2: ["mini-last-seen"], 4: ["mini-direction", "mini-count"], 5: ["mini-distance"]}
    _, quiet = _play(tmp_path / "quiet", package, set(), ANSWERS)
    assert not any(p.get("ask") for p in quiet) and quiet[-1]["status"] == "end"


def test_a_recorded_question_scores_as_mission_score_does(tmp_path, package):
    """field_grade gives each asked question mission_score's score on the answer: last seen 2.0 s of truth 2.0 (checkpoint 4.0 s,
    keyframe interval 2.0 s) is 1.0; the choice "B. away" for truth B is 1.0; a count of 3 for 2 has relative error 0.5, which
    passes no threshold (strict), 0.0; a distance of 4.0 for 5.0 has error 0.2, which passes 6 of the 10 thresholds, 0.6."""
    run, _ = _play(tmp_path, package, {1, 3, 4}, ANSWERS)
    (run / "scenario.json").write_text(field_replay.scenario(package).to_json(), encoding="utf-8")
    graded = field_grade.grade(run)
    scores = {q["id"]: q["score"] for q in graded["questions"]}
    assert scores == {"mini-last-seen": 1.0, "mini-direction": 1.0, "mini-count": 0.0, "mini-distance": 0.6}
    for q in graded["questions"]:                            # and it is mission_score's own number on the package's row
        row = package.question(q["id"])
        assert q["score"] == mission_score.score(row, _answer(row, ANSWERS[q["id"]]))["score"]
    assert {q["slot"] for q in graded["questions"]} == set(ANSWERS)           # a recorded row's slot is its id alone
    assert {q["trigger"] for q in graded["questions"]} == {"after_loss"}
    assert graded["summary"]["post_loss_memory"] == pytest.approx(0.65)


def test_nothing_grader_only_reaches_the_agent(tmp_path, package):
    """Packets carry the pose, the move and the ask; an ask shows a question's id, text, kind, options and unit only. No truth id,
    note, answer key or package name appears in anything the agent was sent, while the grader's asks.jsonl keeps the truth."""
    run, packets = _play(tmp_path, package, {1, 3, 4}, ANSWERS)
    sent = json.dumps(packets)
    assert not [word for word in GRADER_ONLY if word in sent]
    shown = [q for p in packets if p.get("ask") for q in p["ask"]["questions"]]
    assert len(shown) == 4 and all(set(q) <= AGENT_ASK_KEYS for q in shown)
    assert all("seen" not in p for p in packets if p["status"] == "ok")
    kept = {q["id"]: q for row in rows(run / ASKS) for q in row["questions"]}
    assert kept["mini-count"]["truth"] == 2 and kept["mini-count"]["memory"] is True
    assert [r["step"] for r in rows(run / STEPS) if r["status"] == "ok"] == [0, 1, 2, 3, 4, 5]


def test_packages_are_found_by_folder_and_an_unknown_one_lists_what_exists(tmp_path):
    """find resolves a package id under the folder given, and says what the folder holds when the id is not there."""
    assert field_replay.find("package-mini", FIXTURES) == FIXTURES / "package-mini"
    with pytest.raises(BenchError) as error:
        field_replay.find("no-such-package", FIXTURES)
    assert error.value.code == "unknown_package" and "package-mini" in error.value.allowed


def test_prepare_records_the_package_folder_and_the_neutral_folders(tmp_path, package, monkeypatch):
    """field_entry.prepare on a recorded scenario writes the package's folder into run.json beside the neutral frames and place
    folders; it declares nothing to loci (there is no place to declare it in: `loci serve` makes it)."""
    monkeypatch.setattr(tempfile, "tempdir", str(tmp_path / "temp"))
    from loci_bench import field_entry

    run = field_entry.prepare(tmp_path / "run", field_replay.scenario(package), field_arms.load("loci"), packages=FIXTURES)
    meta = json.loads((run / "run.json").read_text(encoding="utf-8"))
    assert meta["package_dir"] == FIXTURES.as_posix() and meta["frames_dir"].endswith("/frames") and meta["place_dir"].endswith("/place")
    assert not (run / "place").exists()
