"""The write path an agent's natural calls take (PLUG-AND-PLAY §4): a `same` that is true already writes nothing, a `different` undoes a
join, and a relative position on a look with no pose (or none with a yaw) is kept in that look's own view frame, which the reply,
`recall` and the brief name, and which hints and moves treat as the frame it is. The first look of a place with no pose is its origin:
its relative positions are on the map, so the tests of a view frame start with one."""
from __future__ import annotations

import sqlite3
from pathlib import Path

import pytest

from loci import claims, contract, ids
from loci.errors import LociError

T = "2026-12-14T09:40:05Z"
LATER = "2026-12-14T09:50:00Z"


def started(memory) -> str:
    """The first look of the place, with no pose and nothing seen: the origin. Returns its id."""
    return memory.remember({"time": "2026-12-14T09:00:00Z", "note": "start"}).data["observation"]


def counts(place: Path) -> tuple[int, int, int]:
    connection = sqlite3.connect(f"{(place / 'ledger.sqlite').as_uri()}?mode=ro", uri=True)
    try:
        return tuple(connection.execute(f"SELECT count(*) FROM {table}").fetchone()[0] for table in ("runs", "looks", "claims"))
    finally:
        connection.close()


def two_mugs(memory) -> list[str]:
    """Two mugs 0.3 m apart a minute apart: loci hints that they may be one."""
    first = memory.remember({"time": T, "seen": [{"id": "new", "kind": "mug", "at": {"x": 1, "y": 1, "sigma_m": 0.1}}]})
    second = memory.remember({"time": "2026-12-14T09:41:05Z", "seen": [{"id": "new", "kind": "mug", "at": {"x": 1.3, "y": 1, "sigma_m": 0.1}}]})
    assert second.data["hints"], "the two mugs are close, so loci hints"
    return [first.data["handles"][0], second.data["handles"][0]]


# --- a same that is true already ---------------------------------------------------------------------------------------------------

def test_a_same_for_two_handles_that_are_one_thing_writes_nothing_and_the_reply_says_so(memory, tmp_path):
    a, b = two_mugs(memory)
    memory.remember({"time": LATER, "same": [[a, b]]})
    before = counts(tmp_path / "home")
    for number, pair in enumerate(([a, b], [b, a], [a, a], [b.upper(), a])):
        reply = memory.remember({"time": LATER, "same": [pair]})
        assert reply.text.splitlines()[1:] == (["Normalized: same[0]: already one thing."] if number == 0 else []), "said once a session"
        assert reply.data["normalized"] == ["same[0]: already one thing"] and reply.data["handles"] == []
        assert reply.data["observation"].startswith("r-")
    assert counts(tmp_path / "home") == (before[0] + 4, before[1] + 4, before[2]), "four runs and their looks, no claim"
    c = memory.remember({"time": LATER, "seen": [{"id": "new", "kind": "mug", "at": {"x": 1.1, "y": 1, "sigma_m": 0.1}}]}).data["handles"][0]
    mixed = memory.remember({"time": LATER, "same": [[a, b], [a, c]], "note": "n"})
    assert mixed.data["normalized"] == ["same[0]: already one thing"]
    assert [(claim.subject, claim.attribute) for claim in memory.claims if claim.run == mixed.data["observation"]] == \
        [(c, "loci.same_as"), ("self", "loci.note")], "only the pair that says something new is written"


def test_after_a_same_every_name_the_agent_gave_either_thing_still_finds_the_one_thing(memory):
    """VISION §5: the agent's words keep working. Two things named differently (the vision's `Bessie` and `Daisy`) that `same` joins are
    one thing with two names, and `recall id=` and `what=` find it by either; the thing shows the latest, and a name the agent gave to
    something else later still belongs to that other thing."""
    bessie = memory.remember({"time": T, "seen": [{"id": "new", "kind": "cow", "name": "Bessie", "at": {"x": 1, "y": 1, "sigma_m": 0.1}}]}).data["handles"][0]
    daisy = memory.remember({"time": LATER, "seen": [{"id": "new", "kind": "cow", "name": "Daisy", "at": {"x": 1.3, "y": 1, "sigma_m": 0.1}}]}).data["handles"][0]
    memory.remember({"time": LATER, "same": [[bessie, daisy]]})
    for ref in ("Bessie", "daisy", "  BESSIE ", bessie, daisy):
        found = memory.recall({"id": ref, "detail": True}).data["items"][0]
        assert found["id"] == bessie and found["name"] == "Daisy" and found["aliases"] == [daisy], ref
    for word in ("Bessie", "Daisy"):
        listed = memory.recall({"what": word, "detail": True}).data["items"]
        assert [item["id"] for item in listed] == [bessie], word
    other = memory.remember({"time": LATER, "seen": [{"id": "new", "kind": "bull", "name": "Bessie", "at": {"x": 9, "y": 9, "sigma_m": 0.1}}]})
    assert memory.recall({"id": "Bessie", "detail": True}).data["items"][0]["id"] == other.data["handles"][0], "the latest to use a name keeps it"
    assert memory.recall({"id": "Daisy", "detail": True}).data["items"][0]["id"] == bessie


def test_a_same_naming_a_handle_that_does_not_exist_is_still_refused(memory):
    a, _ = two_mugs(memory)
    with pytest.raises(LociError) as error:
        memory.remember({"same": [[a, "mug-ffff"]]})
    assert (error.value.code, error.value.where) == ("unknown_thing", "same[0][1]")


# --- a different that undoes a join ------------------------------------------------------------------------------------------------

def test_different_after_same_splits_the_two_mugs_again_and_the_pair_is_not_hinted_again(memory):
    a, b = two_mugs(memory)
    joined = memory.remember({"time": LATER, "same": [[a, b]]})
    assert joined.data["hints"] == []
    assert memory.recall({"id": b}).data["items"][0]["id"] == a, "joined: both handles are the one thing"
    split = memory.remember({"time": "2026-12-14T09:55:00Z", "different": [[a, b]]})
    assert split.data["hints"] == [] and "same_thing" not in split.text
    first, second = (memory.recall({"id": handle}) for handle in (a, b))
    assert (first.data["items"][0]["id"], second.data["items"][0]["id"]) == (a, b)
    assert first.data["items"][0]["aliases"] == [] and second.data["items"][0]["aliases"] == []
    assert first.data["items"][0]["hints"] == [] and second.data["items"][0]["hints"] == []
    assert "possible same" not in first.text and "possible same" not in second.text
    assert memory.recall({"what": "mug"}).data["items"] and len(memory.recall({"what": "mug"}).data["items"]) == 2
    assert memory.recall({"brief": True}).data["hints"] == []
    again = memory.remember({"time": "2026-12-14T09:56:00Z", "seen": [{"id": a, "state": "full"}, {"id": b, "state": "full"}]})
    assert again.data["hints"] == []


def test_different_names_the_alias_of_a_joined_thing_as_itself_while_a_name_still_means_the_thing_it_names(memory):
    a, b = two_mugs(memory)
    memory.remember({"time": LATER, "same": [[a, b]], "seen": [{"id": a, "name": "the red mug"}]})
    with pytest.raises(LociError) as error:                              # the name is the joined thing, and so is a: one thing twice
        memory.remember({"different": [["the red mug", a]]})
    assert (error.value.code, error.value.where) == ("same_thing", "different[0]")
    assert memory.recall({"id": b}).data["items"][0]["id"] == a, "the refused call changed nothing"
    memory.remember({"time": "2026-12-14T09:55:00Z", "different": [[b.upper(), "the red mug"]]})     # b itself, and the name of a
    assert memory.recall({"id": b}).data["items"][0]["id"] == b and memory.recall({"id": a}).data["items"][0]["id"] == a


def test_a_different_of_a_handle_and_itself_is_still_the_same_thing_error(memory):
    a, _ = two_mugs(memory)
    with pytest.raises(LociError) as error:
        memory.remember({"different": [[a, a.upper()]]})
    assert (error.value.code, error.value.where) == ("same_thing", "different[0]") and error.value.allowed == ["two different handles"]


def test_joining_two_mugs_a_third_still_holds_together_stays_one_thing_after_a_different(memory):
    """`different` undoes the pair it names: a mug joined to both by `same` keeps them one thing (the latest word on each pair wins)."""
    a, b = two_mugs(memory)
    c = memory.remember({"time": LATER, "seen": [{"id": "new", "kind": "mug", "at": {"x": 1.15, "y": 1, "sigma_m": 0.1}}]}).data["handles"][0]
    memory.remember({"time": "2026-12-14T09:51:00Z", "same": [[a, b], [a, c]]})
    memory.remember({"time": "2026-12-14T09:52:00Z", "different": [[b, c]]})
    assert {memory.recall({"id": handle}).data["items"][0]["id"] for handle in (a, b, c)} == {a}


# --- a relative position with no yaw -------------------------------------------------------------------------------------------

def test_a_relative_position_on_a_look_with_no_pose_is_kept_and_the_reply_names_the_view_frame(memory):
    started(memory)
    reply = memory.remember({"time": T, "seen": [{"id": "new", "kind": "mug", "at": {"ahead_m": 2, "left_m": 0.5, "up_m": 0.9, "sigma_m": 0.2}}]})
    run = reply.data["observation"]
    assert reply.data["view_frame"] == f"view-{run}" and f"view-{run}" in reply.text and "normalized" not in reply.data
    thing = memory.recall({"id": reply.data["handles"][0], "as_of": LATER})
    position = thing.data["items"][0]["position"]
    assert (position["frame"], position["x"], position["y"], position["z"], position["sigma_m"]) == (f"view-{run}", 2.0, 0.5, 0.9, 0.2)
    assert f"Where: view-{run} (2.00, 0.50) z 0.90, doubt 0.20 m" in thing.text
    (stored,) = [claim for claim in memory.claims if claim.attribute == "loci.position"]
    assert stored.value == {"ahead_m": 2, "left_m": 0.5, "up_m": 0.9}, "stored as said: the view frame is derived"


def test_a_pose_with_a_position_but_no_yaw_keeps_relative_positions_in_the_view_frame_too(memory):
    reply = memory.remember({"time": T, "pose": {"x": 5, "y": 5, "sigma_m": 0.1},
                             "seen": [{"id": "new", "kind": "mug", "at": {"ahead_m": 2}}, {"id": "new", "kind": "door", "at": {"x": 1, "y": 2}}]})
    mug, door = (memory.recall({"id": handle, "as_of": LATER}).data["items"][0]["position"] for handle in reply.data["handles"])
    assert mug["frame"] == f"view-{reply.data['observation']}" and (mug["x"], mug["y"]) == (2.0, 0.0)
    assert door["frame"] == "map" and (door["x"], door["y"]) == (1.0, 2.0)
    assert reply.data["view_frame"] == f"view-{reply.data['observation']}" in reply.text


def test_a_yaw_in_the_pose_keeps_the_relative_position_in_the_poses_frame_and_the_reply_has_no_view_line(memory):
    first = memory.remember({"time": "2026-12-14T09:00:00Z", "pose": {"lat": 51.5, "lon": -0.1, "compass_deg": 90},
                             "seen": [{"id": "new", "kind": "mug", "at": {"ahead_m": 2}}]})
    assert "view frame" not in first.text and "view_frame" not in first.data, "the origin look faces +x"
    for pose in ({"x": 0, "y": 0, "yaw_deg": 90}, {"lat": 51.5001, "lon": -0.1, "compass_deg": 90}, {"from": first.data["observation"], "ahead_m": 1}):
        reply = memory.remember({"time": T, "pose": pose, "seen": [{"id": "new", "kind": "mug", "at": {"ahead_m": 2}}]})
        assert "view frame" not in reply.text and "view_frame" not in reply.data


def test_no_view_line_when_no_relative_position_was_given(memory):
    reply = memory.remember({"time": T, "seen": [{"id": "new", "kind": "mug", "at": {"x": 1, "y": 2}}], "note": "n"})
    assert "view" not in reply.text and "view_frame" not in reply.data


def test_a_relative_look_over_an_area_with_no_pose_is_kept_in_its_view_frame_and_the_reply_names_it(memory):
    started(memory)
    reply = memory.remember({"time": T, "not_seen": [{"near": {"ahead_m": 1, "left_m": 1}, "radius_m": 3}]})
    assert reply.data["view_frame"] == f"view-{reply.data['observation']}" and reply.data["view_frame"] in reply.text


def test_a_thing_seen_in_two_views_is_two_places_never_fused_and_never_moved(memory):
    started(memory)
    first = memory.remember({"time": T, "seen": [{"id": "new", "kind": "mug", "at": {"ahead_m": 2, "sigma_m": 0.3}}]})
    mug = first.data["handles"][0]
    second = memory.remember({"time": "2026-12-14T09:41:05Z", "seen": [{"id": mug, "at": {"ahead_m": 5, "left_m": 3, "sigma_m": 0.3}}]})
    assert second.data["changes"] == [] and second.data["view_frame"] != first.data["view_frame"]
    thing = memory.recall({"id": mug, "as_of": LATER, "limit": 5}).data["items"][0]
    assert thing["position"]["frame"] == second.data["view_frame"] and thing["position"]["estimates"] == 1
    assert (thing["position"]["x"], thing["position"]["y"], thing["position"]["sigma_m"]) == (5.0, 3.0, 0.3)
    assert sorted(segment["position"]["frame"] for segment in thing["segments"]) == sorted([first.data["view_frame"], second.data["view_frame"]])
    assert [event["event"] for event in thing["events"]] == ["appeared"]


def test_recall_and_the_brief_print_a_view_frame_like_any_other_and_claim_no_place_in_the_map(memory):
    started(memory)
    reply = memory.remember({"time": T, "region": "kitchen", "note": "looked around",
                             "seen": [{"id": "new", "kind": "mug", "in": "kitchen", "at": {"ahead_m": 2, "left_m": 0.5}}]})
    mug, frame = reply.data["handles"][0], reply.data["view_frame"]
    texts = [memory.recall(question).text for question in ({"brief": True}, {"id": mug}, {"what": "mug"}, {"in": "kitchen"}, {"self": True},
                                                          {"stale": "1m"}, {"coverage": True}, {"changes_since": "2026-12-14T08:00:00Z"})]
    assert all(text for text in texts)
    assert f"{frame} (2.00, 0.50)" in texts[1] and f"{frame} (2.00, 0.50)" in texts[2] and f"{frame} (2.00, 0.50)" in texts[3]
    around = memory.recall({"brief": True}).data["around"][0]
    assert around["id"] == mug and around["position"]["frame"] == frame and "distance_m" not in around, "no distance across frames"
    assert memory.recall({"near": {"x": 2, "y": 0.5}, "radius_m": 10}).data["items"] == [], "the map holds nothing: the mug is in its own frame"
    near_view = memory.recall({"near": {"x": 2, "y": 0.5, "frame": frame}, "radius_m": 1}).data["items"]
    assert [item["id"] for item in near_view] == [mug] and near_view[0]["distance_m"] == 0.0


def test_a_view_frame_keeps_the_containment_a_move_would_not_have_cancelled(memory):
    """A thing seen again in a new view says nothing about having moved, so what it was said to be in still holds; a move in one
    frame does cancel it (the control)."""
    started(memory)
    mug = memory.remember({"time": T, "seen": [{"id": "new", "kind": "mug", "in": "kitchen", "at": {"ahead_m": 2}}]}).data["handles"][0]
    memory.remember({"time": "2026-12-14T09:41:05Z", "seen": [{"id": mug, "at": {"ahead_m": 1}}]})
    assert [item["id"] for item in memory.recall({"in": "kitchen", "as_of": LATER}).data["items"]] == [mug]
    cup = memory.remember({"time": T, "seen": [{"id": "new", "kind": "cup", "in": "kitchen", "at": {"x": 1, "y": 1, "sigma_m": 0.1}}]}).data["handles"][0]
    moved = memory.remember({"time": "2026-12-14T09:41:05Z", "seen": [{"id": cup, "at": {"x": 9, "y": 9, "sigma_m": 0.1}}]})
    assert [change["event"] for change in moved.data["changes"]] == ["moved"]
    assert [item["id"] for item in memory.recall({"in": "kitchen", "as_of": LATER}).data["items"]] == [mug]


def test_a_view_frame_name_passes_the_frame_rules_with_real_run_ids(memory):
    started(memory)
    reply = memory.remember({"time": T, "seen": [{"id": "new", "kind": "mug", "at": {"left_m": 1}}]})
    assert claims.NAME.match(reply.data["view_frame"]) and reply.data["view_frame"].startswith("view-r-")
    assert len(reply.data["view_frame"]) == 5 + len(ids.new("r"))


# --- hints across frames ----------------------------------------------------------------------------------------------------------

def test_two_things_of_a_kind_in_different_view_frames_in_one_container_get_a_hint_and_in_different_containers_do_not(memory):
    started(memory)

    def see(time: str, container: str) -> dict:
        return memory.remember({"time": time, "seen": [{"id": "new", "kind": "mug", "in": container, "at": {"ahead_m": 2, "left_m": 0.5}}]}).data
    see(T, "kitchen")
    second = see("2026-12-14T09:41:05Z", "kitchen")
    (hint,) = second["hints"]
    assert "in kitchen-" in hint["why"] and "never seen together" in hint["why"] and "distance_m" not in hint
    garage = see("2026-12-14T09:42:05Z", "garage")
    assert garage["hints"] == []


def test_a_placed_thing_and_a_thing_in_a_view_frame_in_one_container_get_a_hint_but_a_placed_and_an_unplaced_one_do_not(memory):
    started(memory)
    memory.remember({"time": T, "seen": [{"id": "new", "kind": "mug", "in": "kitchen", "at": {"x": 1, "y": 1}}]})
    viewed = memory.remember({"time": "2026-12-14T09:41:05Z", "seen": [{"id": "new", "kind": "mug", "in": "kitchen", "at": {"ahead_m": 1}}]})
    assert len(viewed.data["hints"]) == 1
    unplaced = memory.remember({"time": "2026-12-14T09:42:05Z", "seen": [{"id": "new", "kind": "mug", "in": "kitchen"}]})
    assert {tuple(sorted((h["a"], h["b"]))) for h in unplaced.data["hints"]} == set(), "one placed, one not: loci cannot tell"


def test_the_contract_no_longer_documents_needs_self_and_nothing_raises_it():
    assert "needs_self" not in contract.ERRORS
