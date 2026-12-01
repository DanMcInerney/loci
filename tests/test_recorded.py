"""The recorded role (AFTER-THE-KILL-RULE §10.1): the agent's server of a loop that records the looks. A `Memory` opened with
`recorded=True` annotates looks that another instance (the loop's, producer "loop") recorded in the same place: its `remember`
takes no recording field and requires `look`, its reply names no things in the cones, and what it writes cites the loop's looks and
resolves against the loop's poses. The schemas, texts and footprint are pinned in test_contract_roles.py; the server and the real
processes in test_server.py; the race of two servers creating one place in test_place_creation.py."""
from __future__ import annotations

import sqlite3
from pathlib import Path

import pytest

import loci
from loci.errors import LociError

SETUP = {"body": {"r": 0.18, "h": 0.1}, "sensors": {"front": {"hfov_deg": 90, "vfov_deg": 67, "range_m": 6}}}
CHAIR = {"id": "new", "kind": "chair", "at": {"ahead_m": 1.5, "left_m": 0.0, "sigma_m": 0.1}}
FRAME_BYTES = {name: b"\xff\xd8\xff" + f"frame {name}".encode() for name in ("k0.jpg", "k1.jpg", "k2.jpg")}


@pytest.fixture
def frames(tmp_path: Path) -> Path:
    folder = tmp_path / "frames"
    folder.mkdir()
    for name, content in FRAME_BYTES.items():
        (folder / name).write_bytes(content)
    return folder


@pytest.fixture
def place(tmp_path: Path) -> Path:
    return tmp_path / "shared-place"


def record_two_looks(loop: loci.Memory) -> tuple[str, str]:
    """What the loop does for each sensor dump: the look's files, the header's time and the base's pose (the first call states the
    setup once). The robot stands at (2, 1) facing left (yaw 90), so ahead is +y. Returns the two looks' ids."""
    first = loop.remember({"files": ["k0.jpg"], "time": "2026-12-14T09:00:00Z", "setup": SETUP,
                           "pose": {"x": 2.0, "y": 1.0, "yaw_deg": 90, "sigma_m": 0.05}, "detail": True})
    second = loop.remember({"files": ["k1.jpg"], "time": "2026-12-14T09:00:10Z",
                            "pose": {"x": 2.0, "y": 1.0, "yaw_deg": 90, "sigma_m": 0.05}, "detail": True})
    return first.data["observation"], second.data["observation"]


def runs(place: Path) -> list[tuple]:
    connection = sqlite3.connect(f"{(place / 'ledger.sqlite').as_uri()}?mode=ro", uri=True)
    try:
        return connection.execute("SELECT producer, model, json_extract(params, '$.tool') FROM runs ORDER BY started_at").fetchall()
    finally:
        connection.close()


# --- what the recorded role refuses -------------------------------------------------------------------------------------------

RECORDING_CALLS = {"files": ["k2.jpg"], "sensor": "front", "time": "2026-12-14T09:00:20Z", "setup": SETUP, "mounts": {"front": {"x": 0.1}},
                   "pose": {"x": 1.0, "y": 2.0}}


@pytest.mark.parametrize("field", RECORDING_CALLS)
def test_a_recording_field_is_unknown_here_and_the_error_says_the_loop_records_it_and_nothing_is_written(place, frames, field):
    """The loop records the looks: an agent that re-recorded one through its own server would write a second look of the same dump. So
    a recording field is `unknown_field`, with the reason, the fields this role takes, and the record untouched."""
    with loci.open(place, files=frames, producer="loop") as loop, loci.open(place, recorded=True) as agent:
        record_two_looks(loop)
        before = runs(place)
        with pytest.raises(LociError) as refused:
            agent.remember({"look": "k0", field: RECORDING_CALLS[field], "note": "x"})
        error = refused.value
        assert (error.code, error.where) == ("unknown_field", field)
        assert "annotates looks that the loop records" in error.message
        assert error.allowed == ["look", "region", "seen", "free", "not_seen", "still", "same", "different", "note"]
        assert runs(place) == before


def test_the_default_role_still_takes_the_recording_fields(tmp_path, frames):
    """The stage 1 role, in which the agent records its own looks, is unchanged: the same call is a look there."""
    with loci.open(tmp_path / "stage-1", files=frames) as memory:
        reply = memory.remember({"files": ["k2.jpg"], "time": "2026-12-14T09:00:20Z", "pose": {"x": 1.0, "y": 2.0, "yaw_deg": 0}, "setup": SETUP})
    assert reply.text.startswith("k2.jpg.") and reply.data["look"] == reply.data["observation"]


def test_a_recorded_remember_must_name_its_look_and_a_look_alone_is_empty_naming_only_what_this_role_takes(recorded_memory):
    with pytest.raises(LociError) as unnamed:
        recorded_memory.remember({"seen": [CHAIR]})
    assert (unnamed.value.code, unnamed.value.where) == ("missing_field", "look")
    with pytest.raises(LociError) as empty:
        recorded_memory.remember({"look": "k0"})
    assert empty.value.code == "empty_observation"
    assert empty.value.allowed == ["seen", "free", "not_seen", "still", "same", "different", "note", "region"], "no pose or mounts: the loop's"


# --- the loop records, the agent annotates, in two instances of one place -----------------------------------------------------

def test_the_agent_annotates_looks_the_loop_recorded_and_what_it_says_resolves_against_the_loops_pose(place, frames):
    with loci.open(place, files=frames, producer="loop") as loop, loci.open(place, recorded=True, producer="agent", model="m-1") as agent:
        first, second = record_two_looks(loop)                 # recorded after the agent opened: it follows the record
        said = agent.remember({"look": "k0", "seen": [CHAIR], "detail": True})
        chair = said.data["handles"][0]

        assert said.data["look"] == first and said.data["files"] == [], "the annotation cites the loop's look and makes none of its own"
        assert said.text.startswith(f"k0.jpg. New: seen[0] {chair}."), "the look by its file, and never `Re-annotates`"
        position = agent.recall({"id": chair, "detail": True}).data["items"][0]["position"]
        assert (position["frame"], position["x"], position["y"]) == ("map", 2.0, 2.5), "1.5 m ahead of (2, 1) facing +y"

        covering = agent.recall({"looks": {"near": chair}}).data["looks"]
        assert [(look["id"], look["how"]) for look in covering] == [(first, "annotated"), (second, "cone")]

        viewed = agent.view({"look": "k0"})
        assert [media_type for media_type, _ in viewed.images] == ["image/jpeg"] and viewed.images[0][1] == FRAME_BYTES["k0.jpg"]
        assert f"Annotations (as stated): {chair}: kind chair" in viewed.text and "Pose: map (2.00, 1.00, 0.00)" in viewed.text

        assert chair in loop.recall({"what": "chair"}).text, "the loop's own instance follows what the agent wrote"
        cited = {claim["look"] for claim in agent.ledger.claims() if claim["subject"] == chair}
    assert cited == {first}
    assert runs(place) == [("loop", None, "remember"), ("loop", None, "remember"), ("agent", "m-1", "remember")]


def test_a_forget_through_the_recorded_role_withdraws_the_annotation_and_keeps_the_loops_look(place, frames):
    with loci.open(place, files=frames, producer="loop") as loop, loci.open(place, recorded=True) as agent:
        first, _ = record_two_looks(loop)
        said = agent.remember({"look": "k0", "seen": [CHAIR], "detail": True})
        chair = said.data["handles"][0]
        assert agent.forget({"observation": said.data["observation"], "reason": "wrong"}).data["forgot"] > 0
        assert "No thing matches" in agent.recall({"what": "chair"}).text
        viewed = agent.view({"look": first})
    assert viewed.images and viewed.images[0][1] == FRAME_BYTES["k0.jpg"], "forgetting what a look said never takes its files"
    assert chair not in viewed.text


def test_the_recorded_forget_never_withdraws_the_loops_pose_and_teaches_what_it_forgets(place, frames):
    """`forget observation=<the look's r- id>` once withdrew the loop's `loci.pose`: the look was left unposed, the annotations lost their
    place, and this role cannot state a pose to put it back. A look's r- id is a look to this role, so it withdraws what the agent said at
    it and keeps the pose; where the agent said nothing, or the claim is the pose, it is refused with the way forward, which names
    neither `detail` nor `claim`."""
    with loci.open(place, files=frames, producer="loop") as loop, loci.open(place, recorded=True) as agent:
        first, second = record_two_looks(loop)
        chair = agent.remember({"look": "k0", "seen": [CHAIR], "detail": True}).data["handles"][0]
        pose = next(claim["id"] for claim in agent.ledger.claims() if claim["attribute"] == "loci.pose" and claim["look"] == first)
        before = runs(place)
        for target in ({"observation": second}, {"claim": pose}):
            with pytest.raises(LociError) as refused:
                agent.forget({**target, "reason": "the pose is wrong"})
            error = refused.value
            assert (error.code, error.where) == ("invalid_field", next(iter(target))) and "forgets only its own annotations" in error.message
            assert error.allowed[0].startswith("observation: a look (frame label, file name or r- id)")
            assert not [word for word in error.allowed if "detail" in word or "claim" in word], "what this role is not offered, it is not sent to"
        assert runs(place) == before, "a refused forget writes nothing"
        position = agent.recall({"id": chair, "detail": True}).data["items"][0]["position"]
        assert (position["x"], position["y"]) == (2.0, 2.5), "the annotation resolves against the loop's pose"
        forgot = agent.forget({"observation": first, "reason": "the sign was wrong", "detail": True})
        assert forgot.data["kept"] >= 1 and forgot.data["look"] == first and "said at k0.jpg (observation" in forgot.text
        assert "Pose: map (2.00, 1.00, 0.00)" in agent.view({"look": first}).text and "No thing matches" in agent.recall({"what": "chair"}).text


def test_the_recorded_forget_withdraws_the_annotations_of_a_run_and_keeps_what_the_loop_or_another_server_wrote(place, frames):
    """A run of this producer that also carries a pose (the default role wrote one) loses its annotations and keeps the pose, and the
    reply says what was kept; a note another producer wrote on a look is not this server's to withdraw."""
    with loci.open(place, files=frames, producer="loop") as loop, loci.open(place, producer="agent", files=frames) as stage_1, \
            loci.open(place, recorded=True) as agent:
        record_two_looks(loop)
        mixed = stage_1.remember({"files": ["k2.jpg"], "time": "2026-12-14T09:00:20Z", "pose": {"x": 2.0, "y": 1.0, "yaw_deg": 90}, "seen": [CHAIR],
                                  "detail": True})
        forgot = agent.forget({"observation": mixed.data["observation"], "reason": "not a chair", "detail": True})
        assert forgot.data["forgot"] > 0 and forgot.data["kept"] == 1 and "Kept 1 claim the loop recorded or another server wrote." in forgot.text
        assert "Pose: map (2.00, 1.00, 0.00)" in agent.view({"look": "k2.jpg"}).text and "No thing matches" in agent.recall({"what": "chair"}).text
        noted = loop.remember({"look": "k0", "note": "the loop's own note", "detail": True})
        with pytest.raises(LociError) as other:
            agent.forget({"observation": noted.data["observation"], "reason": "not mine"})
        assert other.value.code == "invalid_field" and "another server wrote" in other.value.message
        assert "the loop's own note" in agent.view({"look": "k0"}).text
    assert [row[0] for row in runs(place)].count("agent") == 2, "the mixed run, and the one forget"


def test_the_recorded_forget_takes_a_look_by_its_label_or_file_and_withdraws_all_this_server_said_at_it_in_one_run(place, frames):
    """The agent has no run ids without `detail`: it names the look it annotated. Everything this server said citing that look goes, in
    one run; the loop's pose and the loop's own note stay, as do the files and what was said at another look; forgetting the forget
    restores it."""
    mug = {"id": "new", "kind": "mug", "at": {"ahead_m": 2.5, "left_m": 0.0, "sigma_m": 0.1}}
    with loci.open(place, files=frames, producer="loop") as loop, loci.open(place, recorded=True) as agent:
        first, _ = record_two_looks(loop)
        loop.remember({"look": "k0", "note": "the loop's own note"})
        chair = agent.remember({"look": "k0", "seen": [CHAIR]}).data["handles"][0]
        agent.remember({"look": "k0.jpg", "note": "check the chair again"})
        agent.remember({"look": "k1", "seen": [mug]})
        before = runs(place)
        forgot = agent.forget({"observation": "k0", "reason": "the sign was wrong", "detail": True})
        assert forgot.data["forgot"] > 1 and forgot.data["kept"] == 2, "the chair's claims and the note go; the loop's pose and note stay"
        assert "Kept 2 claims the loop recorded or another server wrote." in forgot.text and f"observation {forgot.data['observation']}" in forgot.text
        assert len(runs(place)) == len(before) + 1 and runs(place)[-1][0::2] == ("agent", "forget"), "one run"
        assert "No thing matches" in agent.recall({"what": "chair"}).text and "mug" in agent.recall({"what": "mug"}).text
        viewed = agent.view({"look": first})
        assert viewed.images[0][1] == FRAME_BYTES["k0.jpg"] and "Pose: map (2.00, 1.00, 0.00)" in viewed.text and "the loop's own note" in viewed.text
        agent.forget({"observation": forgot.data["observation"], "reason": "it was right"})
        assert chair in agent.recall({"what": "chair"}).text
        assert agent.forget({"observation": "k0.jpg", "reason": "again"}).data["forgot"] > 1, "a file name names it too"


def test_the_recorded_forget_of_a_look_this_server_never_annotated_or_does_not_know_is_refused_and_writes_nothing(place, frames):
    with loci.open(place, files=frames, producer="loop") as loop, loci.open(place, recorded=True) as agent, loci.open(place, files=frames) as stage_1:
        record_two_looks(loop)
        agent.remember({"look": "k0", "seen": [CHAIR]})
        before = runs(place)
        with pytest.raises(LociError) as bare:
            agent.forget({"observation": "k1", "reason": "x"})
        assert (bare.value.code, bare.value.where) == ("invalid_field", "observation") and "forgets only its own annotations" in bare.value.message
        assert bare.value.allowed[0].startswith("observation: a look (frame label, file name or r- id)")
        with pytest.raises(LociError) as unknown:
            agent.forget({"observation": "k99", "reason": "x"})
        assert (unknown.value.code, unknown.value.where) == ("unknown_observation", "observation")
        assert unknown.value.allowed == ["a look: its frame label, file name or r- id", "an r- id a forget gave"]
        undone = agent.forget({"observation": "k0", "reason": "x", "detail": True}).data["observation"]
        with pytest.raises(LociError) as gone:
            agent.forget({"observation": "k0", "reason": "again"})
        assert (gone.value.code, gone.value.where) == ("already_forgotten", "observation")
        assert gone.value.allowed == [f"forget observation={undone} to restore it"] and len(runs(place)) == len(before) + 1, "nothing was written"
        with pytest.raises(LociError) as default:                              # the default role names runs only
            stage_1.forget({"observation": "k0", "reason": "x"})
        assert default.value.code == "unknown_observation" and default.value.allowed == ["an r-... id from a reply's detail"]


def test_a_file_name_that_several_looks_hold_is_refused_listing_them_and_a_looks_r_id_names_one(place, frames):
    """A loop that reuses a file name has several looks of it: the forget will not pick the latest, which `remember look` does."""
    with loci.open(place, files=frames, producer="loop") as loop, loci.open(place, recorded=True) as agent:
        first, _ = record_two_looks(loop)
        again = loop.remember({"files": ["k0.jpg"], "time": "2026-12-14T09:00:20Z", "pose": {"x": 2.0, "y": 1.0, "yaw_deg": 90}, "detail": True}).data["look"]
        agent.remember({"look": first, "seen": [CHAIR]})
        before = runs(place)
        with pytest.raises(LociError) as ambiguous:
            agent.forget({"observation": "k0.jpg", "reason": "x"})
        assert (ambiguous.value.code, ambiguous.value.where) == ("invalid_field", "observation")
        assert ambiguous.value.allowed == [f"{first} (k0.jpg)", f"{again} (k0.jpg)"] and runs(place) == before
        forgot = agent.forget({"observation": first, "reason": "x", "detail": True})
        assert forgot.data["look"] == first and forgot.data["forgot"] > 0 and f"said at {first} (k0.jpg)" in forgot.text, "the reply names the look"


# --- the reply ----------------------------------------------------------------------------------------------------------------

def test_the_recorded_reply_names_no_things_in_the_cones_while_the_default_reply_and_view_still_do(place, frames):
    """AFTER-THE-KILL-RULE §10.1: stage 1's reply named things in the look's cones that the call did not mention (72% of replies, a
    cost on every look). The recorded role drops that part of the reply; the same call through the default role still has it, and `view`
    still gives the cone."""
    with loci.open(place, files=frames, producer="loop") as loop, loci.open(place, recorded=True) as agent, loci.open(place) as default:
        record_two_looks(loop)
        chair = agent.remember({"look": "k0", "seen": [CHAIR], "detail": True}).data["handles"][0]
        recorded = agent.remember({"look": "k1", "note": "nothing new here", "detail": True})
        stage_1 = default.remember({"look": "k1", "note": "nor here", "detail": True})
        viewed = agent.view({"look": "k1"})
    assert "In the cone" not in recorded.text and chair not in recorded.text and recorded.data["in_cone"] == []
    assert f"In the cone, not mentioned (occlusion unknown): {chair}." in stage_1.text and [item["id"] for item in stage_1.data["in_cone"]] == [chair]
    assert f"In its cones, not annotated (occlusion unknown): {chair} 1.5 m." in viewed.text


def test_the_recorded_reply_keeps_what_the_agent_needs_from_it_the_new_handles_and_the_changes(place, frames):
    with loci.open(place, files=frames, producer="loop") as loop, loci.open(place, recorded=True) as agent:
        record_two_looks(loop)
        chair = agent.remember({"look": "k0", "seen": [CHAIR], "detail": True}).data["handles"][0]
        moved = agent.remember({"look": "k1", "seen": [{"id": chair, "at": {"ahead_m": 2.4, "left_m": 0.0, "sigma_m": 0.1}}], "detail": True})
    assert f"{chair} moved 0.9 m." in moved.text and [change["event"] for change in moved.data["changes"]] == ["moved"]
