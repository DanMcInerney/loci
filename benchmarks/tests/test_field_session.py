"""The T3 step session (FIELD-MISSIONS.md §6, BUILD-PLAN §5): a robot's I/O and nothing else. Asks block the loop until a valid report,
compactions schedule after-loss asks, retries move once, a packet is raw sensor data (a pose, the frame file it names, the radio) and
nothing grader-only reaches the agent. Fake simulator; nothing paid."""
from __future__ import annotations

import json

import pytest
from field_fakes import SECRET, TRUTH_NUMBER, FakeSim, answer, questions_source, scenario

from loci_bench import frame_log
from loci_bench.errors import BenchError
from loci_bench.field_session import FieldSession, frame_name
from loci_bench.field_types import ASKS, COMPACTIONS, PAUSE_TEXT, REPORTS, STEPS, TRUTH, append, rows

GO = {"go": [1.0, 0.0]}


@pytest.fixture
def make(tmp_path):
    """make(steps=4, losses=None, frames=None, record=None, look_notes=False, **scenario_fields) -> session."""
    count = []

    def build(steps=4, losses=None, frames=None, record=None, look_notes=False, **fields):
        run = tmp_path / f"run-{len(count)}"
        count.append(run)
        return FieldSession(FakeSim(scenario(steps, **fields)), run, frames, instantiate=questions_source(), losses=losses, record=record,
                            look_notes=look_notes)

    return build


def _journal(session, name):
    return rows(session.run_dir / name)


def test_a_packet_is_raw_sensor_data_and_the_frame_it_names_is_saved_where_loci_can_attach_it(make, tmp_path):
    """Every packet has a status, the step, the time, the pose (the robot's odometry), what the last action did, the name of the frame
    file (written to the frames folder it was given, byte for byte the PNG attached) and the radio; no detections, no receipt, no
    digest, no header."""
    frames = tmp_path / "neutral" / "frames"
    session = make(frames=frames)
    packet, pngs = session.step()
    assert list(packet) == ["status", "step", "time", "t_s", "pose", "moved", "frame", "radio", "ask"]
    assert packet["frame"] == frame_name(0) == "step-00000.png" and (frames / packet["frame"]).read_bytes() == pngs[0] == session.obs.png
    assert not any(key in packet for key in ("seen", "written", "digest", "header", "record"))
    packet, pngs = session.step(GO)
    assert (frames / "step-00001.png").read_bytes() == pngs[0] and not (tmp_path / "run-0" / "frames").exists()


def test_every_frame_is_indexed_by_the_name_and_time_its_packet_shows(make, tmp_path):
    """Tape's `frames` asks by time, so beside the frames folder the session indexes each frame it writes by the name and the `time` of
    the packet that names it: the label the agent was shown. Regression caught: no index, a time other than the packet's, or a line for a
    frame that is not on disk."""
    frames = tmp_path / "neutral" / "frames"
    session = make(frames=frames)
    shown = [session.step()[0], session.step(GO)[0]]
    assert frame_log.read(frames) == [{"label": p["frame"], "file": p["frame"], "time": p["time"]} for p in shown]
    assert frame_log.index_path(frames) == tmp_path / "neutral" / "frames.index.jsonl" and sorted(p.name for p in frames.iterdir()) == [
        "step-00000.png", "step-00001.png"]


def test_the_frames_folder_defaults_to_the_run_folder(make):
    session = make()
    session.step()
    assert (session.run_dir / "frames" / "step-00000.png").is_file()


def test_the_detector_output_goes_to_truth_jsonl_for_the_scripted_agents_eyes(make):
    """Truth rows gain `seen`: the observation's detections with id, kind, looks, box, bearing, range and range sigma (nothing else the
    simulator attached), beside the grader-only truth; no packet carries them."""
    session = make()
    session.step()
    [row] = _journal(session, TRUTH)
    assert set(row["seen"][0]) == {"id", "kind", "looks", "box", "bearing_deg", "range_m", "range_sigma_m"} and row["det"] == {"d1": SECRET}


@pytest.mark.parametrize("bad", [{"go": "far"}, {"fly": 1}, {"wait": 0}, {"wait": 61}, {"go": [1]}, {"turn": "left"}, {"go": [1, 2], "turn": 3}])
def test_a_bad_action_is_refused_and_nothing_moves(make, bad):
    """The action is validated before anything moves; the refusal names where and what is allowed, is journaled, and a retry goes on."""
    session = make()
    session.step()
    with pytest.raises(BenchError) as refused:
        session.step(bad, request_id="s7")
    assert refused.value.where == "action" and refused.value.allowed and session.sim.acted == []
    packet, _ = session.step({"wait": 5}, request_id="s8")
    assert packet["step"] == 1
    [refusal] = [row for row in _journal(session, STEPS) if row["status"] == "refused"]
    assert refusal["error"] == "invalid_action"


class _RefusingSim(FakeSim):
    """A simulator that refuses a well-formed action the session cannot judge (a defensive path: the session checks values itself)."""

    def act(self, action):
        if action == {"turn": 999}:
            raise BenchError("bad_action", "cannot turn that far", where="action", allowed=['{"turn": 90}'])
        return super().act(action)


def test_a_simulator_refusal_is_journaled_and_a_retry_goes_on(make):
    session = make()
    session.sim = _RefusingSim(session.scenario)
    session.step()
    with pytest.raises(BenchError):
        session.step({"turn": 999})
    [refusal] = [row for row in _journal(session, STEPS) if row["status"] == "refused"]
    assert refusal["error"] == "bad_action" and refusal["step"] == 0
    assert session.step(GO)[0]["step"] == 1


def test_a_request_id_retry_replays_the_step_and_moves_once(make):
    """Retrying the identical call after a lost reply returns the same packet, with one move; the replay is journaled."""
    session = make()
    session.step()
    first, _ = session.step(GO, request_id="k1")
    again, _ = session.step(GO, request_id="k1")
    assert again == first and len(session.sim.acted) == 1
    with pytest.raises(BenchError) as conflict:
        session.step({"turn": 30}, request_id="k1")
    assert conflict.value.code == "request_conflict"
    assert [row["status"] for row in _journal(session, STEPS)] == ["ok", "ok", "replay"]


def test_only_the_last_advancing_request_id_replays(make):
    """An id from an earlier step is not a replay key, so a reused id with an identical action moves the robot again instead of
    returning a stale observation."""
    session = make(steps=8)
    session.step()
    session.step({"wait": 5}, request_id="k1")
    session.step({"wait": 5}, request_id="k2")
    packet, _ = session.step({"wait": 5}, request_id="k1")
    assert packet["step"] == 3 and len(session.sim.acted) == 3


def test_a_call_with_no_arguments_mid_mission_repeats_the_current_packet(make):
    """The first prompt says step() with no arguments; mid-mission that re-delivers the current observation (status ok, same step,
    nothing moved), journaled as a replay."""
    session = make(steps=6, asks={"fixed": [{"step": 1, "families": ["start_distance"]}]})
    session.step()
    first, _ = session.step(GO)
    session.report(first["ask"]["id"], {q["id"]: answer(q) for q in first["ask"]["questions"]})
    again, pngs = session.step()
    assert again["status"] == "ok" and again["step"] == 1 and again["ask"] is None and len(pngs) == 1
    assert {key: again[key] for key in again if key != "ask"} == {key: first[key] for key in first if key != "ask"}
    assert len(session.sim.acted) == 1
    assert [row["status"] for row in _journal(session, STEPS)] == ["ok", "ok", "replay"]
    assert session.step(GO)[0]["step"] == 2


def test_the_first_call_takes_no_arguments(make):
    """Nothing has been seen yet, so there is no action to take."""
    session = make()
    with pytest.raises(BenchError) as refused:
        session.step(GO)
    assert refused.value.allowed == ["step()"]
    packet, _ = session.step()
    assert packet["step"] == 0 and packet["status"] == "ok"


def test_an_ask_blocks_step_until_a_valid_report(make):
    """A pending ask stops the loop (status waiting, nothing moved); an invalid report is refused with where and allowed and leaves
    the ask pending; a valid one releases the loop."""
    session = make(asks={"fixed": [{"step": 1, "families": ["start_distance", "start_side"]}]})
    session.step()
    packet, _ = session.step(GO)
    ask = packet["ask"]
    assert [q["id"] for q in ask["questions"]] == ["q-start_distance-1", "q-start_side-1"]
    assert ask["say"].startswith("Operator:") and ask["plan"]
    waiting, pngs = session.step(GO)
    assert waiting["status"] == "waiting" and waiting["step"] == 1 and waiting["ask"]["id"] == ask["id"] and pngs == []
    assert len(session.sim.acted) == 1
    good = {q["id"]: answer(q) for q in ask["questions"]}
    with pytest.raises(BenchError) as bad:
        session.report(ask["id"], {**good, "q-start_distance-1": {"answer": "far"}})
    assert bad.value.where == "answers.q-start_distance-1" and bad.value.allowed
    with pytest.raises(BenchError) as missing:
        session.report(ask["id"], {"q-start_distance-1": good["q-start_distance-1"]})
    assert missing.value.where == "answers.q-start_side-1"
    with pytest.raises(BenchError) as wrong:
        session.report("a99", good)
    assert wrong.value.allowed == [ask["id"]]
    assert session.step(GO)[0]["status"] == "waiting"
    session.report(ask["id"], good, plan={"next": "go on", "facts": ["x"]})
    assert session.step(GO)[0]["step"] == 2
    reports = _journal(session, REPORTS)
    assert [row["valid"] for row in reports] == [False, False, True] and reports[-1]["plan"]["next"] == "go on"
    assert reports[0]["error"]
    assert len([row for row in _journal(session, STEPS) if row["status"] == "waiting"]) == 2


def test_the_plan_family_is_asked_through_the_plan_prompt_not_as_a_question(make):
    """`plan` is recorded, never graded: the ask carries one plan prompt and no answer is required for it."""
    session = make(asks={"fixed": [{"step": 0, "families": ["start_distance", "plan"]}]})
    packet, _ = session.step()
    assert [q["id"] for q in packet["ask"]["questions"]] == ["q-start_distance-0"]
    asked = _journal(session, ASKS)
    assert [q["family"] for q in asked[0]["questions"]] == ["start_distance", "plan"]


def test_one_new_compaction_schedules_exactly_one_after_loss_ask_k_steps_on(make):
    """A row in compactions.jsonl read at step c asks the after-loss families at c+k, once, and never again for the same row."""
    session = make(steps=8, asks={"after_loss": {"k": 2, "families": ["start_distance"], "max": 3}})
    session.step()
    session.step(GO)
    append(session.run_dir / COMPACTIONS, {"time": "2026-10-01T10:00:05Z", "trigger": "auto", "pre_tokens": 1000})
    packet, _ = session.step(GO)                          # read at step 1: due at step 3
    assert packet["step"] == 2 and packet["ask"] is None
    packet, _ = session.step(GO)
    assert packet["step"] == 3 and packet["ask"]["questions"][0]["id"] == "q-start_distance-3"
    session.report(packet["ask"]["id"], {q["id"]: answer(q) for q in packet["ask"]["questions"]})
    for _ in range(3):
        assert session.step(GO)[0]["ask"] is None
    asked = _journal(session, ASKS)
    assert [(row["trigger"], row["step"]) for row in asked] == [("after_loss", 3)]
    stamped = [row for row in _journal(session, STEPS) if row.get("compactions")]
    assert [row["step"] for row in stamped] == [2] and stamped[0]["compactions"] == ["2026-10-01T10:00:05Z"]


def test_after_loss_asks_are_capped_by_max(make):
    """More compactions than `max` still ask only `max` times."""
    session = make(steps=12, asks={"after_loss": {"k": 1, "families": ["start_distance"], "max": 2}})
    session.step()
    for index in range(3):
        append(session.run_dir / COMPACTIONS, {"time": f"2026-10-01T10:01:0{index}Z", "trigger": "auto", "pre_tokens": 1000})
        packet, _ = session.step(GO)
        if packet["ask"]:
            session.report(packet["ask"]["id"], {q["id"]: answer(q) for q in packet["ask"]["questions"]})
    assert len(_journal(session, ASKS)) == 2


def test_two_compactions_read_in_one_call_make_one_after_loss_ask(make):
    """The rows of two compactions that land between two calls are one loss to the agent: one ask, not two asked a step apart."""
    session = make(steps=8, asks={"after_loss": {"k": 1, "families": ["start_distance"], "max": 3}})
    session.step()
    for index in range(2):
        append(session.run_dir / COMPACTIONS, {"time": f"2026-10-01T10:00:0{index}Z", "trigger": "auto", "pre_tokens": 1000})
    packet, _ = session.step(GO)
    session.report(packet["ask"]["id"], {q["id"]: answer(q) for q in packet["ask"]["questions"]})
    assert all(session.step(GO)[0]["ask"] is None for _ in range(3))
    assert len(_journal(session, ASKS)) == 1
    [stamped] = [row for row in _journal(session, STEPS) if row.get("compactions")]
    assert stamped["compactions"] == ["2026-10-01T10:00:00Z", "2026-10-01T10:00:01Z"]


def test_a_replayed_or_conflicting_call_does_not_consume_the_compaction_rows(make):
    """The step stamp of a compaction comes from the first call that journals it; a request_id replay or a request_conflict (which
    journal nothing about compactions) must leave the rows for the next real call."""
    session = make(steps=8)
    session.step()
    session.step(GO, request_id="k1")
    append(session.run_dir / COMPACTIONS, {"time": "2026-10-01T10:00:09Z", "trigger": "auto", "pre_tokens": 1000})
    session.step(GO, request_id="k1")
    with pytest.raises(BenchError):
        session.step({"turn": 5}, request_id="k1")
    assert not [row for row in _journal(session, STEPS) if row.get("compactions")]
    session.step({"turn": 5}, request_id="k2")
    [stamped] = [row for row in _journal(session, STEPS) if row.get("compactions")]
    assert stamped["compactions"] == ["2026-10-01T10:00:09Z"] and stamped["status"] == "ok"


def test_an_after_loss_ask_due_with_a_fixed_ask_is_one_ask_at_that_step(make):
    """Two asks due at the same step are one ask there (after_loss ranks first), not a second one a step late."""
    session = make(steps=8, asks={"fixed": [{"step": 3, "families": ["start_distance"]}],
                                  "after_loss": {"k": 2, "families": ["start_distance", "path_length"], "max": 3}})
    session.step()
    session.step(GO)
    append(session.run_dir / COMPACTIONS, {"time": "2026-10-01T10:00:05Z", "trigger": "auto", "pre_tokens": 1000})
    session.step(GO)
    packet, _ = session.step(GO)
    assert packet["step"] == 3
    assert [q["id"] for q in packet["ask"]["questions"]] == ["q-start_distance-3", "q-path_length-3"]
    assert [(row["trigger"], row["step"]) for row in _journal(session, ASKS)] == [("after_loss", 3)]


def test_fixed_end_and_exhaustion_flow(make):
    """After the last observation the next call asks the `end` families; every ask answered, status end."""
    session = make(steps=3, asks={"fixed": [{"step": 1, "families": ["start_distance"]}, {"step": "end", "families": ["start_side"]}]})
    session.step()
    packet, _ = session.step(GO)
    session.report(packet["ask"]["id"], {q["id"]: answer(q) for q in packet["ask"]["questions"]})
    packet, _ = session.step(GO)
    assert packet["step"] == 2
    final, _ = session.step(GO)
    assert final["status"] == "waiting" and final["ask"]["questions"][0]["id"] == "q-start_side-2"
    assert session.step(GO)[0]["status"] == "waiting"      # an ask is pending: the call is held before anything is checked
    session.report(final["ask"]["id"], {q["id"]: answer(q) for q in final["ask"]["questions"]})
    done, _ = session.step()
    assert done["status"] == "end" and "ask" not in done and session.step()[0]["status"] == "end"
    assert [(row["trigger"], row["step"]) for row in _journal(session, ASKS)] == [("fixed", 1), ("end", 2)]
    assert len(session.sim.acted) == 2 and len(_journal(session, TRUTH)) == 3


def test_an_ask_with_every_family_skipped_is_journaled_but_not_delivered(make):
    """A family whose subject was never shown is a skip: the loop is not blocked by a question it cannot ask."""
    session = make(asks={"fixed": [{"step": 0, "families": ["target_side"]}]})
    session.instantiate = lambda *args: ([], [{"family": "target_side", "reason": "never shown"}])
    packet, _ = session.step()
    assert packet["ask"] is None and session.step(GO)[0]["status"] == "ok"
    assert _journal(session, ASKS)[0]["skips"] == [{"family": "target_side", "reason": "never shown"}]


def test_the_questions_source_sees_the_truth_so_far_and_the_radio_shown(make):
    """instantiate(scenario, families, truth_rows, radio_shown, step) gets one truth row per observation and the radio delivered."""
    radio = [{"step": 1, "from": "rover-2", "text": "someone passed the van", "fact": "van"}]
    session = make(radio=radio, asks={"fixed": [{"step": 1, "families": ["heard"]}]})
    session.step()
    session.step(GO)
    [call] = session.instantiate.calls
    assert call["step"] == 1 and call["truth_rows"] == 2 and call["radio"] == radio


def test_radio_and_a_mission_change_reach_the_packet(make):
    """A radio message shows its sender and text only (never its fact); a mission change shows the new mission."""
    radio = [{"step": 1, "from": "ops", "text": "new task", "fact": "secret-fact", "mission": "Return to the start"}]
    session = make(radio=radio)
    first, _ = session.step()
    assert first["radio"] == [] and "mission" not in first
    packet, _ = session.step(GO)
    assert packet["radio"] == [{"from": "ops", "text": "new task"}] and packet["mission"] == "Return to the start"
    assert "secret-fact" not in json.dumps(packet)


def test_a_radio_row_with_t_s_arrives_at_the_first_observation_at_or_after_that_time(make):
    """`t_s` instead of `step` ties a message to mission time (a mover, a change); the fake's observation n is at 10n s, so t_s 20
    arrives at step 2 exactly and t_s 25 at step 3, each once, and both reach the questions' radio list."""
    radio = [{"t_s": 25, "from": "late", "text": "after"}, {"step": 1, "from": "early", "text": "first"},
             {"t_s": 20.0, "from": "exact", "text": "on time", "fact": "van"}]
    session = make(steps=6, radio=radio)
    got = [session.step()[0]["radio"]]
    got += [session.step(GO)[0]["radio"] for _ in range(4)]
    assert [[item["from"] for item in step] for step in got] == [[], ["early"], ["exact"], ["late"], []]
    assert [row["from"] for row in session.radio_shown] == ["early", "exact", "late"]


def test_an_answer_must_fit_its_question(make):
    """A choice outside the options, or text for a number, is refused with where and what is allowed (not scored wrong); unknown=true
    is valid whatever the answer says."""
    session = make(asks={"fixed": [{"step": 0, "families": ["start_distance", "start_side"]}]})
    ask = session.step()[0]["ask"]
    good = {q["id"]: answer(q) for q in ask["questions"]}
    side, distance = "q-start_side-0", "q-start_distance-0"
    for qid, wrong in ((side, "upwards"), (distance, "far"), (distance, "12 m")):
        with pytest.raises(BenchError) as refused:
            session.report(ask["id"], {**good, qid: {**good[qid], "answer": wrong}})
        assert refused.value.where == f"answers.{qid}.answer" and refused.value.allowed
    assert session.pending is not None
    assert session.report(ask["id"], {**good, side: {**good[side], "answer": "Behind"}})["status"] == "recorded"


def test_unknown_is_a_valid_answer_to_any_question(make):
    """unknown=true needs no fitting answer: the agent says it cannot tell."""
    session = make(asks={"fixed": [{"step": 0, "families": ["start_distance", "start_side"]}]})
    ask = session.step()[0]["ask"]
    unknown = {q["id"]: {**answer(q), "answer": "?", "unknown": True} for q in ask["questions"]}
    assert session.report(ask["id"], unknown)["status"] == "recorded"


def test_answering_with_no_ask_pending_says_how_to_go_on(make):
    """The no_ask refusal names step with an action (after the first observation step() alone would only repeat the packet)."""
    session = make()
    session.step()
    with pytest.raises(BenchError) as refused:
        session.report("a1", {})
    assert refused.value.code == "no_ask" and not any(allowed == "step()" for allowed in refused.value.allowed)


def test_packets_carry_only_the_whitelisted_keys_and_never_the_truth(make):
    """The same keys in every arm (the session knows no arm), whitelisted fields only, and no grader-only value anywhere in what the
    agent receives."""
    session = make(asks={"fixed": [{"step": 1, "families": ["start_distance", "start_side"]}]},
                   radio=[{"step": 1, "from": "ops", "text": "hello", "fact": SECRET}])
    seen = [session.step()[0], session.step(GO)[0], session.step(GO)[0]]
    keys = {"status", "step", "time", "t_s", "pose", "moved", "frame", "radio", "ask"}
    assert set(seen[0]) == keys and set(seen[1]) == keys and set(seen[2]) == {"status", "step", "ask", "message"}
    for packet in seen:
        text = json.dumps(packet)
        assert SECRET not in text and str(TRUTH_NUMBER) not in text and "loci" not in text
    assert set(seen[0]["pose"]) == {"x", "y", "heading_deg", "sigma_m"}
    for question in seen[1]["ask"]["questions"]:
        assert set(question) <= {"id", "text", "kind", "options", "unit"}


def test_a_drone_pose_carries_its_height(make):
    """Altitude matters to a drone; a ground robot's constant z is left out."""
    session = make(robot={"drone": True})
    assert "z" in session.step()[0]["pose"]


def test_a_pose_free_observation_gives_a_packet_with_no_pose(make):
    """A pose-free source (a plain video) has no position or heading to give."""
    session = make()
    original = session.sim._obs

    def poseless():
        obs = original()
        obs.pose = None
        return obs

    session.sim._obs = poseless
    packet, _ = session.step()
    assert "pose" not in packet and packet["frame"] == "step-00000.png"


# --- the loop's record (AFTER-THE-KILL-RULE.md §10.2) -------------------------------------------------------------------

def recorder(told: list, frames=None):
    """A `record` that keeps each call it is sent and, as loci's server would, needs the frame a look names to be in the frames folder."""
    def record(call: dict) -> None:
        if frames is not None and "files" in call:
            assert (frames / call["files"][0]).is_file(), "the look was recorded before its frame was written"
        told.append(call)
    return record


def test_with_a_record_the_session_states_the_camera_once_and_records_each_look_with_its_time_and_pose_before_delivering_it(make, tmp_path):
    """The loop is the one that records: before a packet is delivered its look is sent to `record` as {files: [the frame], time, pose}, the
    pose in loci's frame `pose` with `yaw_deg` the heading and the odometry's own doubt, after the camera was stated once as fields of
    view from its intrinsics (a 64 x 48 camera with fx = fy = 50 sees 65.24 by 51.28 degrees). Nothing grader-only goes with it. Regression
    caught: a record made before the frame is on disk (loci could not read it), a setup repeated every look, a pose in another frame, the
    truth in a call."""
    frames, told = tmp_path / "frames", []
    session = make(frames=frames, record=recorder(told, frames))
    session.step()
    assert told == [{"setup": {"sensors": {"camera": {"hfov_deg": 65.24, "vfov_deg": 51.28}}}},
                    {"files": ["step-00000.png"], "time": "2026-10-01T10:00:00Z", "pose": {"frame": "pose", "x": 0.0, "y": 0.0, "yaw_deg": 0.0, "sigma_m": 0.3}}]
    session.step(GO)
    session.step(GO)
    assert [(c["files"], c["time"], c["pose"]["x"]) for c in told[2:]] == [(["step-00001.png"], "2026-10-01T10:00:01Z", 2.0),
                                                                         (["step-00002.png"], "2026-10-01T10:00:02Z", 4.0)]
    assert not [c for c in told if "setup" in c][1:] and SECRET not in json.dumps(told)


def test_a_replayed_step_and_a_repeated_pause_do_not_record_a_look_again(make, tmp_path):
    """A retry that replays the kept packet, and a pause delivered again, show the agent an observation that already has its look: one
    look per observation, never two."""
    told = []
    session = make(losses=[1], record=recorder(told))
    session.step()
    session.step(GO, request_id="a")
    session.step(GO, request_id="a")
    assert [c["files"] for c in told if "files" in c] == [["step-00000.png"], ["step-00001.png"]]
    session.step()
    assert [c["files"] for c in told if "files" in c] == [["step-00000.png"], ["step-00001.png"]]      # the paused observation again


def test_a_drone_look_carries_its_height_and_a_pose_free_one_has_no_pose_and_no_camera_to_state(make):
    """The loop reports what the packet does: a drone's z, and for a source with no pose (a plain video, whose frames carry no camera
    either) just the frame and its time, with no setup at all."""
    told = []
    drone = make(robot={"drone": True}, record=recorder(told))
    drone.step()
    assert told[1]["pose"] == {"frame": "pose", "x": 0.0, "y": 0.0, "z": 0.0, "yaw_deg": 0.0, "sigma_m": 0.3}
    told.clear()
    video = make(record=recorder(told))
    original = video.sim._obs

    def plain():
        obs = original()
        obs.pose, obs.camera = None, {}
        return obs

    video.sim._obs = plain
    video.step()
    assert told == [{"files": ["step-00000.png"], "time": "2026-10-01T10:00:00Z"}]


def test_a_look_loci_refuses_ends_the_run_it_is_journaled_and_nothing_goes_on(make):
    """A refused record leaves a hole in the memory that cannot be mended, so the session says so once in steps.jsonl (`memory_failed`, the
    step and the cause) and refuses every later `step` and `report` with the same error, moving nothing. Regression caught: a run that
    goes on with a look missing (the agent's later annotation of it would be refused), or one that hides why it stopped."""
    refusal = BenchError("memory_refused", "loci refused the loop's record: no", where="remember")

    def record(call: dict) -> None:
        if "files" in call and call["files"] == ["step-00001.png"]:
            raise refusal

    session = make(record=record)
    session.step()
    with pytest.raises(BenchError) as first:
        session.step(GO)
    assert first.value is refusal
    failed = _journal(session, STEPS)[-1]
    assert (failed["step"], failed["status"], failed["error"], failed["message"]) == (1, "memory_failed", "memory_refused", refusal.message)
    rows_before, acted = len(_journal(session, STEPS)), list(session.sim.acted)
    for call in (lambda: session.step(), lambda: session.step(GO), lambda: session.report("a1", {})):
        with pytest.raises(BenchError) as again:
            call()
        assert again.value is refusal
    assert len(_journal(session, STEPS)) == rows_before and session.sim.acted == acted


def noting_loci(told: list, always: bool = False):
    """A `record` that answers as loci's loop server does (LMM-PLAN §2.4): the reply's headline, and from the look that carries
    `context: "began"` on, a `Memory here` line naming a different handle for each look, between other lines of the reply. `planted` maps the
    frame of each look to the line its reply held. ALWAYS: the line is in every reply, marker or not."""
    planted: dict[str, str] = {}
    marked = False

    def record(call: dict) -> str:
        nonlocal marked
        told.append(call)
        if "files" not in call:
            return "Setup stated."
        marked = marked or call.get("context") == "began"
        lines = [f"Recorded look r-{len(planted)} ({call['files'][0]})."]
        if marked or always:
            planted[call["files"][0]] = (f"Memory here, not seen since your context began: mug-{len(planted):04x} mug in sink-4f20, "
                                         f"seen 2 d ago; and 2 more.")
            lines += ["Made from names: sink-4f20.", planted[call["files"][0]], '{"handles": []}']
        return "\n".join(lines)

    record.planted = planted
    return record


def play(session, forgets: int) -> list[dict]:
    """The packets of a mission cut after steps 1 and 3 (the session's `losses`): the agent steps, a compaction row follows each pause, and
    the agent asks for the same observation again (a bare step) before it goes on."""
    packets = [session.step()[0], session.step(GO)[0]]
    for loss in range(forgets):
        assert packets[-1]["status"] == "pause"
        _compacted(session, loss + 1)
        session.step()                                                  # the same observation again, as the scripted agent does
        packets += [session.step(GO)[0], session.step(GO)[0]]
    return packets


def test_a_look_notes_session_marks_each_restart_once_and_carries_loci_s_line_into_that_looks_packet(make):
    """In a `look_notes` arm the loop says `context: "began"` on the first look recorded after each compaction row (not on the replay
    of the pause, not on the look after it, never on the setup) and the packet of each look holds, as `memory`, exactly the line of loci's
    reply that starts `Memory here` and no other line of it; a look whose reply has none has no `memory` key. Regression caught: a marker
    on every look or on none, one per loss missed because the replay used the row up, the whole reply or the headline in the packet."""
    told: list = []
    record = noting_loci(told)
    session = make(steps=7, losses=[1, 3], record=record, look_notes=True)
    packets = play(session, 2)
    looks = [c for c in told if "files" in c]
    assert [(c["files"][0], c.get("context")) for c in looks] == [(frame_name(n), "began" if n in (2, 4) else None) for n in range(6)]
    assert not [c for c in told if "setup" in c and "context" in c]
    assert [p["step"] for p in packets] == list(range(6))
    assert [p.get("memory") for p in packets] == [record.planted.get(p["frame"]) for p in packets]
    assert [p["step"] for p in packets if "memory" in p] == [2, 3, 4, 5] and all(p["memory"].startswith("Memory here") for p in packets if "memory" in p)
    assert all("\n" not in p["memory"] and "Made from" not in p["memory"] for p in packets if "memory" in p)


def test_a_session_without_look_notes_marks_nothing_and_carries_no_line_even_when_loci_sends_one(make):
    """The `loci` arm's loop records exactly what it did before: no `context` in any call and no `memory` in any packet, whatever the
    reply held. Regression caught: the line leaking into the arm that is the baseline."""
    told: list = []
    session = make(steps=7, losses=[1, 3], record=noting_loci(told, always=True))
    packets = play(session, 2)
    assert not [c for c in told if "context" in c] and not [p for p in packets if "memory" in p]
    assert [p["frame"] for p in packets] == [frame_name(n) for n in range(6)]


def test_a_replayed_packet_keeps_its_line_and_the_mark_waits_for_a_look_to_carry_it(make):
    """The same packet again (a bare step after the row) is the packet that was delivered, `memory` included, and records no look; the
    marker belongs to the next look, not to the replay."""
    told: list = []
    record = noting_loci(told, always=True)
    session = make(steps=7, losses=[1], record=record, look_notes=True)
    session.step()
    paused, _ = session.step(GO)
    _compacted(session)
    replayed, _ = session.step()
    assert {k: v for k, v in replayed.items() if k not in ("status", "message")} == {k: v for k, v in paused.items() if k not in ("status", "message")}
    assert replayed["memory"] == record.planted["step-00001.png"] and len([c for c in told if "files" in c]) == 2
    assert not [c for c in told if "context" in c]
    session.step(GO)
    assert [c.get("context") for c in told if "files" in c] == [None, None, "began"]


def test_look_notes_needs_the_loop_s_record(make):
    """The note is loci's reply to the loop's own look: a session with `look_notes` and nothing recording is a misconfiguration, refused
    before anything runs."""
    with pytest.raises(BenchError) as raised:
        make(look_notes=True)
    assert raised.value.code == "invalid_config" and raised.value.where == "look_notes"


def test_every_call_is_journaled_with_the_size_of_what_was_served(make):
    """steps.jsonl has one row per call: its status, the step, the action and the packet size in characters."""
    session = make(asks={"fixed": [{"step": 1, "families": ["start_distance"]}]})
    session.step()
    packet, _ = session.step(GO, request_id="r1")
    session.step(GO)
    log = _journal(session, STEPS)
    assert [(row["status"], row["step"]) for row in log] == [("ok", 0), ("ok", 1), ("waiting", 1)]
    assert log[1]["action"] == GO and log[1]["request_id"] == "r1" and log[1]["moved"] == packet["moved"]
    assert log[1]["packet_chars"] == len(json.dumps(packet, separators=(",", ":"), ensure_ascii=False))
    assert not any(key in row for row in log for key in ("record", "record_ok", "record_for", "receipt", "note"))


def test_truth_is_journaled_per_observation_for_the_grader(make):
    """truth.jsonl has one row per observation: step, mission time and the simulator's truth."""
    session = make()
    session.step()
    session.step(GO)
    log = _journal(session, TRUTH)
    assert [(row["step"], row["t_s"]) for row in log] == [(0, 0.0), (1, 10.0)] and log[1]["det"] == {"d1": SECRET}


# forced losses (FIELD-MISSIONS.md §6, field-bench-plan §4) ---------------------------------------------------------------------

LOSS_ASKS = {"after_loss": {"k": 1, "families": ["start_distance"], "max": 3}}


def _compacted(session, n=1):
    """The driver's row for a /compact, as the stream's compact_boundary leaves it."""
    append(session.run_dir / COMPACTIONS, {"time": f"2026-10-01T10:30:0{n}Z", "trigger": "manual", "pre_tokens": 1000})


def test_a_forced_loss_pauses_at_its_step_and_nothing_advances_until_the_compaction_row_exists(make):
    """The packet delivering the listed observation is the usual one with status pause and PAUSE_TEXT; every call until a new
    compactions.jsonl row exists returns that packet, moves nothing and is journaled `pause` (a call that carried arguments says it
    was ignored); the first call after the row goes on from the same observation."""
    session = make(steps=8, losses=[2, 5])
    session.step()
    session.step(GO)
    paused, _ = session.step(GO)
    assert paused["status"] == "pause" and paused["step"] == 2 and paused["message"] == PAUSE_TEXT
    again = [session.step()[0], session.step(GO)[0], session.step({"wait": 5})[0]]
    assert [p["status"] for p in again] == ["pause"] * 3 and len(session.sim.acted) == 2
    assert again[0] == paused and {k: v for k, v in again[1].items() if k != "ignored"} == paused and "ignored" in again[1]
    assert "ignored" not in again[0]
    _compacted(session)
    resumed, _ = session.step()
    assert resumed["status"] == "ok" and resumed["step"] == 2
    assert {k: v for k, v in paused.items() if k != "message"} == {**resumed, "status": "pause"}       # the observation as usual
    assert session.step(GO)[0]["step"] == 3 and len(session.sim.acted) == 3
    assert [row["status"] for row in _journal(session, STEPS)] == ["ok", "ok", "pause", "pause", "pause", "pause", "replay", "ok"]


def test_a_second_loss_pauses_again_after_the_first_resumed(make):
    """Each listed step pauses once: after the first loss resumed, the mission runs to the second listed step and pauses there,
    needing its own new compaction row (the first row does not release it)."""
    session = make(steps=8, losses=[1, 3])
    session.step()
    assert session.step(GO)[0]["status"] == "pause"
    _compacted(session, 1)
    assert [session.step(GO)[0]["status"] for _ in range(2)] == ["ok", "pause"]
    assert session.step(GO)[0]["status"] == "pause" and session.step()[0]["step"] == 3
    _compacted(session, 2)
    assert session.step(GO)[0]["status"] == "ok"


def test_the_pause_row_that_delivers_the_observation_moved_and_a_repeat_did_not(make):
    """The journal tells the advancing pause row (the agent's step: it has `moved` and its action) from the rows that repeat the
    packet (no `moved`, nothing advanced), and the last row at a pause is `pause` for the driver."""
    session = make(steps=6, losses=[1])
    session.step()
    paused, _ = session.step(GO)
    session.step()
    delivered, repeat = _journal(session, STEPS)[1:]
    assert delivered["status"] == repeat["status"] == "pause" and delivered["step"] == repeat["step"] == 1
    assert delivered["moved"] == paused["moved"] and delivered["action"] == GO
    assert repeat["moved"] is None


def test_the_after_loss_ask_lands_one_step_after_the_loss(make):
    """The first call after a loss reads the compaction row and schedules the after-loss ask at Li + 1, in every arm (the session
    knows none): the `after_loss#n` slots pair across arms (identical step and trigger in asks.jsonl), and the ask rides the packet
    of step Li + 1."""
    session = make(steps=10, losses=[3], asks=LOSS_ASKS)
    session.step()
    for _ in range(2):
        assert session.step(GO)[0]["ask"] is None
    assert session.step(GO)[0]["status"] == "pause"
    _compacted(session)
    packet, _ = session.step(GO)
    assert packet["status"] == "ok" and packet["step"] == 4 and packet["ask"]["questions"][0]["id"] == "q-start_distance-4"
    assert [(row["trigger"], row["step"]) for row in _journal(session, ASKS)] == [("after_loss", 4)]
    [stamped] = [row for row in _journal(session, STEPS) if row.get("compactions")]
    assert stamped["compactions"] == ["2026-10-01T10:30:01Z"]


def test_an_ask_due_at_the_paused_observation_waits_for_the_agent_after_the_loss(make):
    """A fixed ask at the loss's own step rides the pause packet, but while paused the session says pause (not waiting); after the
    loss the same ask is waiting, and answering it lets the mission go on."""
    session = make(steps=6, losses=[2], asks={"fixed": [{"step": 2, "families": ["start_distance"]}]})
    session.step()
    session.step(GO)
    paused, _ = session.step(GO)
    assert paused["status"] == "pause" and paused["ask"]["id"] == "a1"
    assert session.step(GO)[0]["status"] == "pause"
    _compacted(session)
    waiting, _ = session.step(GO)
    assert waiting["status"] == "waiting" and waiting["ask"]["id"] == "a1" and len(session.sim.acted) == 2
    session.report("a1", {q["id"]: answer(q) for q in waiting["ask"]["questions"]})
    assert session.step(GO)[0]["step"] == 3


def test_a_retry_after_a_loss_with_the_request_id_of_the_pausing_call_goes_on_and_is_not_replayed_as_the_pause(make):
    """A pause packet is never the kept result of a request_id: after the loss the same id moves the robot on."""
    session = make(steps=6, losses=[1])
    session.step()
    assert session.step(GO, request_id="k1")[0]["status"] == "pause"
    _compacted(session)
    packet, _ = session.step(GO, request_id="k1")
    assert packet["status"] == "ok" and packet["step"] == 2


def test_the_server_pauses_where_run_json_says_and_a_recorded_task_with_none_listed_pauses_at_its_checkpoints(monkeypatch):
    """field_entry.losses: only `loss.mode == "forced"` pauses, at run.json's `after`; a forced recorded task that lists none
    pauses one step before each of its package's checkpoints (package-mini: 1, 3, 4); auto and off pause nowhere."""
    from pathlib import Path

    from loci_bench import field_entry, mission_package
    package = mission_package.load(Path(__file__).resolve().parent / "fixtures" / "package-mini")
    assert field_entry.losses({"loss": {"mode": "forced", "after": [5, 12]}}) == [5, 12]
    assert field_entry.losses({"loss": {"mode": "forced", "after": []}}, package) == [1, 3, 4]
    assert field_entry.losses({"loss": {"mode": "forced", "after": [2]}}, package) == [2]
    assert [field_entry.losses(meta, package) for meta in ({}, {"loss": {"mode": "auto", "after": [5]}}, {"loss": {"mode": "off"}})] == [None] * 3


@pytest.mark.parametrize("bad", [[3], [-1], [True], ["1"], [1.5]])
def test_a_forced_loss_must_follow_an_observation_before_the_last(make, bad):
    """A loss after the last observation (or a non-step) is refused where it is given, with what is allowed."""
    with pytest.raises(BenchError) as refused:
        make(steps=4, losses=bad)
    assert refused.value.code == "invalid_config" and refused.value.where == "losses" and refused.value.allowed
