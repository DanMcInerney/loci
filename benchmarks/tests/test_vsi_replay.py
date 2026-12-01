"""A pose-free VSI package replayed through the field session: no pose anywhere, the declared losses, chunked end asks that ask every
row exactly once, and slots that pair across arms whatever else differs (benchmarks/missions/vsi-tier-plan.md §2, §5, §8).

These play the session of lane C's rewrite (packets without `seen`, `ReplaySim(package)` without a perception)."""
from __future__ import annotations

import numpy as np
from PIL import Image

from loci_bench import field_grade, field_replay, field_session, mission_package, vsi_package
from loci_bench.field_types import ASKS, COMPACTIONS, append, rows

N_FRAMES = 12
LOSSES = [3, 7, 10]


def rows_of(n: int) -> list[dict]:
    """N VSI-shaped rows: a mix of counting (numbers) and rel-direction-style choices, several of one type."""
    out = []
    for i in range(n):
        if i % 2:
            out.append({"id": 100 + i, "dataset": "scannet", "scene_name": "s", "question_type": "obj_appearance_order",
                        "question": f"What is the order {i}?", "ground_truth": "A", "options": ["A. a, b", "B. b, a"]})
        else:
            out.append({"id": 100 + i, "dataset": "scannet", "scene_name": "s", "question_type": "object_counting",
                        "question": f"How many thing {i}?", "ground_truth": "3", "options": None})
    return out


def package(tmp_path, n_rows: int = 30, **kwargs) -> mission_package.Package:
    frames = [vsi_package.Keyframe(Image.fromarray(np.full((16, 16, 3), i * 9, np.uint8)), float(i)) for i in range(N_FRAMES)]
    capture = vsi_package.Capture("vsi-floor-test", "video", frames)
    return mission_package.load(vsi_package.write(capture, rows_of(n_rows), tmp_path, losses=LOSSES, **kwargs))


def answer(question: dict) -> dict:
    value = question["options"][0] if question["kind"] == "choice" else 3
    return {"answer": value, "low": None, "high": None, "confidence": 0.6, "unknown": False, "basis": "test"}


def play(tmp_path, pkg, name: str = "run", losses=None, extra_loss: int | None = None) -> tuple:
    """Play a session over the package, writing a compaction row after each loss step (and EXTRA_LOSS, a compaction only this arm has),
    and answering every ask, chunks included. Returns (run folder, packets)."""
    run = tmp_path / f"{name}-{extra_loss}"
    steps = field_replay.loss_steps(pkg) if losses is None else losses
    session = field_session.FieldSession(field_replay.ReplaySim(pkg), run, instantiate=field_replay.instantiate(pkg),
                                         losses=steps)
    packets = [session.step()[0]]
    while packets[-1]["status"] != "end":
        last = packets[-1]
        ask = last.get("ask")
        while ask:
            done = session.report(ask["id"], {q["id"]: answer(q) for q in ask["questions"]})
            ask = done.get("ask")
        if last["status"] == "pause":                    # a forced loss: the compaction row, then the same observation again
            append(run / "compactions.jsonl", {"time": "2026-10-01T10:00:00Z", "trigger": "forced", "summary": ""})
            packets.append(session.step()[0])
            continue
        if last["step"] == extra_loss:                   # a compaction only this arm has (the session was not paused for it)
            append(run / "compactions.jsonl", {"time": "2026-10-01T10:00:01Z", "trigger": "auto", "summary": ""})
        packets.append(session.step({"wait": 1})[0])
    return run, packets


def test_a_pose_free_package_gives_no_pose_in_any_packet_and_says_so_in_its_body(tmp_path):
    pkg = package(tmp_path)
    scene = field_replay.scenario(pkg)
    assert "no position or heading is given" in scene.body and scene.world == {"source": "recorded", "package": "vsi-floor-test", "poseless": True}
    _, packets = play(tmp_path, pkg)
    assert packets and all("pose" not in p and "seen" not in p for p in packets if p["status"] in ("ok", "pause"))
    obs = field_replay.ReplaySim(pkg).start()
    assert obs.pose is None and obs.position_m is None and obs.rotation is None and obs.camera == {}


def test_a_video_package_is_shown_as_happening_now_whatever_epoch_it_was_stored_at(tmp_path):
    """A VSI package stores its keyframe times from a fixed epoch (2026-01-01), months before the wall clock a live agent's `recall`
    reads. The replay shifts them: keyframe 0 at the run's anchor, each later one at its recorded offset (`t_s` untouched)."""
    pkg = package(tmp_path)
    assert pkg.frames[0]["time"].startswith("2026-01-01")
    sim = field_replay.ReplaySim(pkg, anchor="2026-10-18T09:00:00Z")
    observed = [sim.start(), *(sim.act({"wait": 1}) for _ in range(N_FRAMES - 1))]
    assert [o.time for o in observed] == [f"2026-10-18T09:00:{i:02d}.000000Z" for i in range(N_FRAMES)]
    assert [o.t_s for o in observed] == [float(i) for i in range(N_FRAMES)]


def test_declared_losses_are_merged_so_every_vsi_row_is_asked_exactly_once_in_chunks(tmp_path):
    """The checkpoint rule alone gives one loss (before the last keyframe) and `after_loss.max` 1: the empty ask after the first
    declared loss would use it up and no row would ever be asked. Merged, max is the number of losses; the 30 rows come after the last
    one in chunks of 12, 12 and 6, all with the after-loss trigger."""
    pkg = package(tmp_path)
    assert pkg.losses == LOSSES and field_replay.loss_steps(pkg) == [3, 7, 10]       # the checkpoint rule's loss (10) is a declared one
    assert field_replay.scenario(pkg).asks == {"after_loss": {"k": 1, "families": ["package"], "max": 3}, "chunk": 12,
                                               "fixed": [{"step": "end", "families": ["package"]}]}      # the end ask is a net for rows no loss asked
    run, packets = play(tmp_path, pkg)
    asks = rows(run / ASKS)
    asked = [q["id"] for ask in asks for q in ask["questions"]]
    assert sorted(asked) == sorted(q["id"] for q in pkg.questions) and len(asked) == len(set(asked)) == 30
    assert [len(a["questions"]) for a in asks if a["questions"]] == [12, 12, 6]
    assert {a["trigger"] for a in asks if a["questions"]} == {"after_loss"} and packets[-1]["status"] == "end"
    assert all(len(a["questions"]) <= 12 for a in asks)


def test_with_no_loss_the_rows_come_as_an_end_ask_in_chunks(tmp_path):
    """The `context` arm: no loss, all keyframes in context, the same rows asked at the end."""
    pkg = package(tmp_path)
    assert field_replay.scenario(pkg, []).asks == {"fixed": [{"step": "end", "families": ["package"]}], "chunk": 12}
    run = tmp_path / "context"
    session = field_session.FieldSession(field_replay.ReplaySim(pkg), run, instantiate=field_replay.instantiate(pkg))
    packet = session.step()[0]
    while packet["status"] != "waiting":
        packet = session.step({"wait": 1})[0]
    ask = packet["ask"]
    while ask:
        ask = session.report(ask["id"], {q["id"]: answer(q) for q in ask["questions"]}).get("ask")
    assert session.step({"wait": 1})[0]["status"] == "end"
    asks = rows(run / ASKS)
    assert [a["trigger"] for a in asks] == ["end"] * 3 and [len(a["questions"]) for a in asks] == [12, 12, 6]


def test_rows_of_one_type_in_one_ask_each_pair_and_an_extra_compaction_shifts_no_slot(tmp_path):
    """The slot of a recorded row is its id: several counting rows in one ask used to share `after_loss#n/vsi:...` (the last won), and
    one more compaction in one arm shifted `n` and unpaired everything."""
    pkg = package(tmp_path, 14)
    a, _ = play(tmp_path, pkg)
    b, _ = play(tmp_path, pkg, extra_loss=5)
    first, second = (field_grade.questions(run, rows(run / "truth.jsonl"), True) for run in (a, b))
    assert len(first) == len(second) == 14
    assert [q["slot"] for q in first] == [q["id"] for q in first] and len({q["slot"] for q in first}) == 14
    assert {q["slot"] for q in first} == {q["slot"] for q in second}
    assert {q["trigger"] for q in second} == {"end"}      # the extra compaction used up after_loss.max: the end ask still asked every row
    assert {q["trigger"] for q in first} == {"after_loss"}
    legacy = field_grade.questions(a, rows(a / "truth.jsonl"), False)
    assert len({q["slot"] for q in legacy}) < 14                                    # the old slot collides: it fails before the fix


def test_the_first_chunk_pending_blocks_the_step_until_the_whole_queue_is_answered(tmp_path):
    pkg = package(tmp_path, 14)
    run = tmp_path / "blocked"
    steps = field_replay.loss_steps(pkg)
    session = field_session.FieldSession(field_replay.ReplaySim(pkg), run, instantiate=field_replay.instantiate(pkg),
                                         losses=steps)
    packet = session.step()[0]
    while not packet.get("ask") or not packet["ask"]["questions"]:
        if packet["status"] == "pause":
            append(run / COMPACTIONS, {"time": "2026-10-01T10:00:00Z", "trigger": "forced", "summary": ""})
            packet = session.step()[0]
        else:
            packet = session.step({"wait": 1})[0]
    ask = packet["ask"]
    assert len(ask["questions"]) == 12
    done = session.report(ask["id"], {q["id"]: answer(q) for q in ask["questions"]})
    assert done["ask"]["questions"] and len(done["ask"]["questions"]) == 2 and done["ask"]["id"] != ask["id"]
    assert session.step({"wait": 1})[0]["status"] == "waiting"
