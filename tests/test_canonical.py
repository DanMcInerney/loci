"""canonical (PLUG-AND-PLAY §4): the variants an agent sends that have one reading (the old `self` and `evidence`, one object where a
list is meant, a `sigma_m` beside `at`) are rewritten into the canonical form, each with a note; everything else, and every call already
canonical, comes back as it was. Then `Memory` applies it to every tool and the reply says what was done."""
from __future__ import annotations

import copy
import json
import sqlite3
from pathlib import Path

import pytest

import loci
from loci import canonical, contract
from loci.canonical import canonicalize, cut
from loci.errors import LociError

SEEN = contract.REMEMBER["properties"]["seen"]["items"]["properties"]
DESCRIPTION, STATE = SEEN["description"]["maxLength"], SEEN["state"]["maxLength"]
MUG = {"id": "new", "kind": "mug"}


def remembered(**call) -> tuple[dict, list[str]]:
    return canonicalize("remember", call)


def seen(**item) -> tuple[dict, list[str]]:
    """The one seen item of a call, canonicalized: the item, and the notes."""
    call, notes = remembered(seen=[{**MUG, **item}])
    return call["seen"][0], notes


def sql(place: Path, query: str):
    connection = sqlite3.connect(f"{(place / 'ledger.sqlite').as_uri()}?mode=ro", uri=True)
    try:
        return connection.execute(query).fetchall()
    finally:
        connection.close()


# --- a canonical call is left alone ------------------------------------------------------------------------------------------------

CANONICAL = [
    ("remember", {"time": "2026-12-14T09:40:05Z", "pose": {"x": 4.9, "y": 5.1, "yaw_deg": 90, "frame": "map", "sigma_m": 0.1},
                  "files": ["k12.jpg"], "sensor": "front", "free": [{"ahead_m": 2, "width_m": 0.8}], "region": "kitchen",
                  "seen": [{"id": "new", "kind": "mug", "description": "red", "state": "half full", "attributes": {"colour": "red"},
                            "at": {"ahead_m": 2.0, "left_m": 0.5, "up_m": 0.9, "sigma_m": 0.3}, "in": "kitchen", "confidence": 0.8},
                           {"id": "door-3f2a", "at": {"x": 1, "y": 2, "frame": "floor2", "sigma_m": 0.1}}],
                  "not_seen": [{"in": "kitchen", "kinds": ["cat"]}, {"near": {"x": 1, "y": 2}, "radius_m": 3, "kinds": ["mug"]}],
                  "same": [["mug-1a2b", "mug-9f00"]], "different": [["a-1a2b", "b-1a2b"]], "note": "next"}),
    ("remember", {"note": "x"}), ("remember", {}), ("recall", {"brief": True}), ("recall", {"id": "mug-1a2b", "as_of": 5}),
    ("forget", {"observation": "r-1", "reason": "wrong"}),
]


@pytest.mark.parametrize("tool, call", CANONICAL)
def test_a_canonical_call_comes_back_equal_with_no_notes_and_the_callers_own_is_never_touched(tool, call):
    before = copy.deepcopy(call)
    out, notes = canonicalize(tool, call)
    assert out == before and notes == [] and call == before
    assert out is not call


def test_the_callers_call_is_not_touched_when_it_is_rewritten_either():
    call = {"request_id": 5, "seen": {**MUG, "sigma_m": 0.2, "note": "n", "at": {"x": 1, "y": 2}}}
    before = copy.deepcopy(call)
    out, notes = canonicalize("remember", call)
    assert call == before and out != before and len(notes) == 4


@pytest.mark.parametrize("garbage", [
    {"seen": [None, 5, "x", [], {"id": "new", "at": 5, "note": 5, "state": 5, "sigma_m": "x", "frame": 3, "attributes": 4, 9: 1}],
     "not_seen": [None, {"near": 5}, {"near": {"radius_m": None}}], "self": 5, "same": [1, 2], "different": "ab", "evidence": 5,
     "free": 5, "files": None, "pose": []},
    {"seen": 5, "not_seen": None, "same": None, "request_id": None}, {"seen": [{"id": "new", "at": {"ahead_m": float("nan")}}]},
    {"self": {"frame": 5}, "seen": [{"id": "new", "at": {"ahead_m": 1, "frame": 5}}]}, {"seen": {"at": {}}},
    {"self": {"heading_deg": None, "heading_sigma_deg": "x"}}, {"pose": {"heading_deg": 1, "yaw_deg": 2}, "self": {}}, {"evidence": [], "files": 5},
])
def test_whatever_is_sent_the_rewrite_never_raises_so_the_schema_has_the_say(garbage):
    out, _ = canonicalize("remember", garbage)
    assert isinstance(out, dict)


# --- request_id, wrapping ----------------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("tool, call", [("remember", {"note": "x"}), ("recall", {"brief": True}),
                                        ("forget", {"observation": "r-1", "reason": "x"})])
@pytest.mark.parametrize("request_id", ["abc", 7, None, {"a": 1}])
def test_a_top_level_request_id_is_dropped_by_every_tool(tool, call, request_id):
    out, notes = canonicalize(tool, {**call, "request_id": request_id})
    assert out == call and notes == ["request_id dropped"]


def test_one_object_or_string_where_a_list_is_meant_is_wrapped_and_a_single_pair_is_a_list_of_one_pair():
    free = {"ahead_m": 2, "width_m": 0.8}
    out, notes = remembered(seen=MUG, not_seen={"in": "kitchen"}, files="k1.jpg", free=free, same=["mug-1a2b", "mug-9f00"],
                            different=["a-1a2b", "b-1a2b"])
    assert out == {"seen": [MUG], "not_seen": [{"in": "kitchen"}], "files": ["k1.jpg"], "free": [free], "same": [["mug-1a2b", "mug-9f00"]],
                   "different": [["a-1a2b", "b-1a2b"]]}
    assert notes == ["seen wrapped in a list", "not_seen wrapped in a list", "free wrapped in a list", "files wrapped in a list",
                     "same wrapped as one pair in a list", "different wrapped as one pair in a list"]


def test_the_old_names_self_and_evidence_become_pose_and_files_and_a_pose_keeps_every_other_key():
    """Agents that learned `self` and `evidence` keep working: the call is rewritten into the pose and files it meant, and each
    rename is said. Only the two heading keys change their names (yaw_deg, yaw_sigma_deg); a lat/lon pose and a position are as sent."""
    out, notes = remembered(self={"x": 1, "y": 2, "z": 0.5, "frame": "floor2", "heading_deg": 90, "sigma_m": 0.1, "heading_sigma_deg": 3},
                            evidence=["k1.jpg", "e-0123456789abcdef"], note="n")
    assert out == {"pose": {"x": 1, "y": 2, "z": 0.5, "frame": "floor2", "yaw_deg": 90, "sigma_m": 0.1, "yaw_sigma_deg": 3},
                   "files": ["k1.jpg", "e-0123456789abcdef"], "note": "n"}
    assert notes == ["self renamed pose", "pose.heading_deg renamed yaw_deg", "pose.heading_sigma_deg renamed yaw_sigma_deg", "evidence renamed files"]
    geo = {"lat": 51.5, "lon": -0.1, "alt": 3, "compass_deg": 90, "sigma_m": 2}
    assert remembered(self=dict(geo)) == ({"pose": geo}, ["self renamed pose"])
    assert remembered(pose={"x": 1, "y": 2, "heading_deg": 5}) == ({"pose": {"x": 1, "y": 2, "yaw_deg": 5}}, ["pose.heading_deg renamed yaw_deg"])


def test_a_call_that_holds_both_the_old_and_the_new_name_is_left_for_the_schema_to_refuse():
    for call in ({"self": {"x": 1, "y": 2}, "pose": {"x": 3, "y": 4}}, {"evidence": ["a.jpg"], "files": ["b.jpg"]},
                 {"pose": {"x": 1, "y": 2, "heading_deg": 5, "yaw_deg": 6}}, {"pose": {"x": 1, "y": 2, "heading_sigma_deg": 5, "yaw_sigma_deg": 6}}):
        assert canonicalize("remember", call) == (call, []), call


def test_what_cannot_be_read_as_one_wrapped_value_is_left_for_the_schema_to_refuse():
    for call in ({"seen": "mug"}, {"seen": 5}, {"not_seen": "kitchen"}, {"files": {"a": 1}}, {"free": "ahead"}, {"same": ["a"]}, {"same": ["a", "b", "c"]},
                 {"same": ["a", 1]}, {"same": [["a", "b"], ["c", "d"]]}, {"different": [["a", "b"]]}, {"same": "ab"}):
        assert canonicalize("remember", call) == (call, []), call


# --- at: sigma_m, frame ---------------------------------------------------------------------------------------------------------------

def test_a_sigma_m_beside_at_moves_into_it_but_not_over_one_and_not_without_an_at():
    item, notes = seen(at={"x": 1, "y": 2}, sigma_m=0.3)
    assert item["at"] == {"x": 1, "y": 2, "sigma_m": 0.3} and "sigma_m" not in item and notes == ["seen[0].sigma_m moved into seen[0].at"]
    item, notes = seen(at={"ahead_m": 1}, sigma_m=0.3)
    assert item["at"] == {"ahead_m": 1, "sigma_m": 0.3}
    twice = {**MUG, "at": {"x": 1, "y": 2, "sigma_m": 0.1}, "sigma_m": 0.3}
    assert canonicalize("remember", {"seen": [twice]}) == ({"seen": [twice]}, [])           # two doubts: the agent must choose
    alone = {**MUG, "sigma_m": 0.3}
    assert canonicalize("remember", {"seen": [alone]}) == ({"seen": [alone]}, [])           # no at: refused, as it was


def test_a_frame_beside_an_x_y_at_without_one_moves_into_it_and_nowhere_else():
    item, notes = seen(at={"x": 1, "y": 2, "z": 3}, frame="floor2")
    assert item["at"] == {"x": 1, "y": 2, "z": 3, "frame": "floor2"} and "frame" not in item
    assert notes == ["seen[0].frame moved into seen[0].at"]
    for item in ({**MUG, "at": {"x": 1, "y": 2, "frame": "map"}, "frame": "floor2"},          # two frames
                 {**MUG, "at": {"lat": 1, "lon": 2}, "frame": "map"}, {**MUG, "at": {"sigma_m": 1}, "frame": "map"},
                 {**MUG, "at": {"x": 1, "lat": 2}, "frame": "map"}, {**MUG, "frame": "map"}):
        assert canonicalize("remember", {"seen": [item]}) == ({"seen": [item]}, []), item
    item, notes = seen(at={"ahead_m": 1}, frame="map")
    assert item["frame"] == "map" and notes == []                                           # a relative position has no frame to give


# --- a relative position that names a frame ---------------------------------------------------------------------------------------

@pytest.mark.parametrize("pose, frame, dropped", [
    ({"x": 1, "y": 2, "yaw_deg": 0}, "map", True), ({"x": 1, "y": 2, "yaw_deg": 0, "frame": "floor2"}, "floor2", True),
    (None, "map", True), ({"lat": 1, "lon": 2, "compass_deg": 0}, "map", True),
    ({"x": 1, "y": 2, "yaw_deg": 0, "frame": "floor2"}, "map", False), ({"x": 1, "y": 2, "yaw_deg": 0}, "floor2", False),
    (None, "floor2", False), ({"x": 1, "y": 2, "yaw_deg": 0, "frame": "floor2"}, "Floor2", False)])
def test_a_relative_at_naming_the_frame_of_the_pose_drops_it_and_another_frame_is_left_to_be_refused(pose, frame, dropped):
    at = {"ahead_m": 1, "left_m": 0.5, "frame": frame}
    call, notes = remembered(**({"pose": pose} if pose else {}), seen=[{**MUG, "at": dict(at)}], not_seen=[{"near": dict(at), "radius_m": 2}])
    if dropped:
        assert call["seen"][0]["at"] == {"ahead_m": 1, "left_m": 0.5} and call["not_seen"][0]["near"] == {"ahead_m": 1, "left_m": 0.5}
        assert notes == ["seen[0].at.frame dropped (a relative position is in the pose's frame)",
                         "not_seen[0].near.frame dropped (a relative position is in the pose's frame)"]
    else:
        assert call["seen"][0]["at"] == at and call["not_seen"][0]["near"] == at and notes == []


def test_a_frame_with_a_relative_and_an_absolute_key_is_two_forms_and_is_left_alone():
    at = {"ahead_m": 1, "x": 1, "y": 2, "frame": "map"}
    assert canonicalize("remember", {"seen": [{**MUG, "at": at}]}) == ({"seen": [{**MUG, "at": at}]}, [])


# --- note and state become the description ---------------------------------------------------------------------------------------

def test_a_note_on_a_thing_becomes_its_description_or_is_joined_to_the_one_it_has():
    item, notes = seen(note="red, chipped")
    assert item["description"] == "red, chipped" and "note" not in item and notes == ["seen[0].note became seen[0].description"]
    item, notes = seen(note=" chipped ", description="red")
    assert item["description"] == "red; chipped" and notes == ["seen[0].note joined to seen[0].description"]
    item, notes = seen(note="   ")
    assert "note" not in item and "description" not in item and notes == ["seen[0].note dropped (empty)"]
    item, notes = seen(note="n", description=" ")
    assert item["description"] == "n" and notes == ["seen[0].note became seen[0].description"]       # a blank description is none


def test_a_joined_description_over_its_limit_is_cut_at_a_word_boundary_with_an_ellipsis_and_the_note_says_so():
    old = "word " * 99                                                                         # 495 characters
    item, notes = seen(description=old.strip(), note="extra text here")
    assert item["description"] == old.strip() + "…" and "note" not in item                       # the separator before the cut word goes too
    assert notes == [f"seen[0].note joined to seen[0].description, cut to {DESCRIPTION} characters"]
    item, notes = seen(note="w" * 600)
    assert len(item["description"]) == DESCRIPTION and item["description"] == "w" * (DESCRIPTION - 1) + "…"      # one long word is cut where it is
    assert notes == [f"seen[0].note became seen[0].description, cut to {DESCRIPTION} characters"]


def test_a_description_that_is_already_too_long_or_not_text_is_not_touched_and_leaves_the_note_to_be_refused():
    for description in ("x" * (DESCRIPTION + 1), 5, ["a"]):
        call = {"seen": [{**MUG, "description": description, "note": "n", "state": "s" * 100}]}
        assert canonicalize("remember", call) == (call, [])
    call = {"seen": [{**MUG, "note": 5}]}
    assert canonicalize("remember", call) == (call, [])


def test_a_state_over_its_limit_is_cut_at_a_word_boundary_and_its_full_text_joins_the_description():
    text = "the door is open but the latch is stuck and it will not close without a push from the other side"
    assert len(text) > STATE
    item, notes = seen(state=text)
    assert item["state"] == "the door is open but the latch is stuck and it will not close without a push…"
    assert len(item["state"]) <= STATE and item["description"] == text
    assert notes == [f"seen[0].state cut to {STATE} characters, its full text joined to seen[0].description"]
    item, notes = seen(state=text, description="a door", note="seen at dusk")
    assert item["description"] == f"a door; seen at dusk; {text}" and item["state"].endswith("…")
    assert notes == ["seen[0].note joined to seen[0].description",
                     f"seen[0].state cut to {STATE} characters, its full text joined to seen[0].description"]
    item, notes = seen(state="x" * STATE)
    assert item["state"] == "x" * STATE and "description" not in item and notes == []         # exactly at the limit: nothing to do
    item, notes = seen(state="y" * 700, description="d" * 400)
    assert item["description"] == "d" * 400 + "…" and notes[0].endswith(f", cut to {DESCRIPTION} characters")      # the long word does not fit


# --- not_seen: radius_m and kinds inside near -------------------------------------------------------------------------------------

def test_a_radius_or_kinds_inside_near_move_up_beside_it_unless_the_item_has_them():
    call, notes = remembered(not_seen=[{"near": {"x": 1, "y": 2, "radius_m": 3, "kinds": ["cat"]}}])
    assert call["not_seen"] == [{"near": {"x": 1, "y": 2}, "radius_m": 3, "kinds": ["cat"]}]
    assert notes == ["not_seen[0].near.radius_m moved up to not_seen[0].radius_m", "not_seen[0].near.kinds moved up to not_seen[0].kinds"]
    both = {"near": {"x": 1, "y": 2, "radius_m": 3}, "radius_m": 5}
    assert canonicalize("remember", {"not_seen": [both]}) == ({"not_seen": [both]}, [])
    only = {"near": {"x": 1, "y": 2, "radius_m": 3}, "kinds": ["cat"]}
    out, notes = canonicalize("remember", {"not_seen": [only]})
    assert out["not_seen"][0] == {"near": {"x": 1, "y": 2}, "kinds": ["cat"], "radius_m": 3}


# --- a size of a radius and a height is a cylinder -----------------------------------------------------------------------------------

def test_a_radius_and_a_height_are_a_cylinders_width_depth_and_height_with_its_doubt_kept():
    item, notes = seen(size_m={"r": 0.25, "h": 2, "sigma_m": 0.05})
    assert item["size_m"] == {"w": 0.5, "d": 0.5, "h": 2, "sigma_m": 0.05}
    assert notes == ["seen[0].size_m {r, h} became {w, d, h} (w and d are the diameter, 2r)"]
    assert seen(size_m={"r": 1, "h": 3})[0]["size_m"] == {"w": 2, "d": 2, "h": 3}


@pytest.mark.parametrize("size", [{"r": 0.5}, {"r": 0.5, "sigma_m": 0.1}, {"h": 2}, {"r": 0.5, "h": 2, "w": 1}, {"r": 0.5, "h": 2, "d": 1},
                                  {"r": "wide", "h": 2}, {"r": True, "h": 2}, {"r": 0.5, "h": 2, "colour": 1}])
def test_a_size_that_is_not_exactly_a_radius_and_a_height_is_left_for_the_check(size):
    assert seen(size_m=dict(size)) == ({**MUG, "size_m": size}, [])


def test_a_cylinder_is_written_as_the_box_it_stands_for(memory):
    reply = memory.remember({"seen": [{"id": "new", "kind": "drum", "at": {"x": 1, "y": 2}, "size_m": {"r": 0.3, "h": 0.9, "sigma_m": 0.02}}]})
    assert reply.data["normalized"] == ["seen[0].size_m {r, h} became {w, d, h} (w and d are the diameter, 2r)"]
    (size,) = [claim for claim in memory.claims if claim.attribute == "loci.size"]
    assert (size.value, size.uncertainty) == ({"w": 0.6, "d": 0.6, "h": 0.9}, {"sigma_m": 0.02})
    with pytest.raises(LociError) as error:                                         # the refusal of a radius beside a width stays
        memory.remember({"seen": [{"id": "new", "kind": "pail", "size_m": {"r": 0.3, "h": 0.9, "w": 1}}]})
    assert error.value.where == "seen[0].size_m"


# --- recall: brief beside another form, self with what, a radius inside looks.near ---------------------------------------------------

def recalled(**call) -> tuple[dict, list[str]]:
    return canonicalize("recall", call)


BRIEF_DROPPED = "brief dropped (it is a form of its own: beside another form it says nothing)"


@pytest.mark.parametrize("call", [{"id": "mug-1a2b"}, {"near": {"x": 1, "y": 2}}, {"what": "mug"}, {"looks": {"since": 1}}, {"self": True},
                                  {"route": {"from": "a", "to": "b"}}, {"in": "kitchen"}, {"stale": "2h"}, {"coverage": True},
                                  {"changes_since": "2h"}, {"distance": ["a", "b"]}, {"what": "mug", "limit": 3}])
def test_brief_beside_another_form_is_dropped_because_it_says_keep_it_short_and_the_other_form_is_what_was_asked(call):
    assert recalled(**call, brief=True) == (call, [BRIEF_DROPPED])


@pytest.mark.parametrize("call", [{"brief": True}, {"brief": True, "limit": 5}, {"brief": True, "as_of": 1_765_000_000}, {"brief": True, "self": False},
                                  {"brief": True, "coverage": False}, {"brief": False, "id": "mug-1a2b"}, {"brief": False}])
def test_brief_alone_is_the_brief_and_a_false_brief_or_flag_is_left_as_it_came(call):
    assert recalled(**call) == (call, [])


def test_self_with_what_or_a_radius_and_no_near_is_near_the_robot():
    got, notes = recalled(what="blue pickup truck", self=True, radius_m=40)
    assert got == {"what": "blue pickup truck", "radius_m": 40, "near": {"id": "self"}} and notes == ["self with what or radius_m became near {id: self}"]
    assert recalled(self=True, radius_m=3)[0] == {"radius_m": 3, "near": {"id": "self"}}
    assert recalled(self=True, what="mug", brief=True) == ({"what": "mug", "near": {"id": "self"}},
                                                           [BRIEF_DROPPED, "self with what or radius_m became near {id: self}"])
    for call in ({"self": True}, {"self": True, "limit": 3}, {"self": False, "what": "mug"}, {"self": True, "what": "mug", "near": {"x": 1, "y": 2}}):
        assert recalled(**call) == (call, [])


def test_a_radius_inside_looks_near_moves_up_beside_it_unless_looks_has_one():
    got, notes = recalled(looks={"near": {"x": 1, "y": 2, "radius_m": 3}, "since": 1})
    assert got == {"looks": {"near": {"x": 1, "y": 2}, "since": 1, "radius_m": 3}} and notes == ["looks.near.radius_m moved up to looks.radius_m"]
    both = {"looks": {"near": {"x": 1, "y": 2, "radius_m": 3}, "radius_m": 5}}
    assert recalled(**both) == (both, [])
    for call in ({"looks": {"near": "sofa-9f00"}}, {"looks": {"near": {"id": "sofa-9f00"}, "radius_m": 2}}, {"looks": "sofa-9f00"}):
        assert recalled(**call) == (call, [])


def test_the_agents_recall_slips_are_answered_and_the_reply_names_each_kind_once(memory):
    handle = memory.remember({"time": "2026-12-14T09:00:00Z", "pose": {"x": 0, "y": 0, "yaw_deg": 0},
                              "seen": [{"id": "new", "kind": "blue pickup truck", "at": {"x": 3, "y": 0, "sigma_m": 0.1}}]}).data["handles"][0]
    first = memory.recall({"id": handle, "brief": True})
    assert first.data["form"] == "id" and first.data["normalized"] == [BRIEF_DROPPED] and first.text.startswith("Normalized: brief dropped")
    again = memory.recall({"what": "pickup", "brief": True})
    assert again.data["form"] == "what" and handle in again.text and "Normalized" not in again.text
    here = memory.recall({"what": "blue pickup truck", "self": True, "radius_m": 40})
    assert here.data["form"] == "near" and [item["id"] for item in here.data["items"]] == [handle]
    assert memory.recall({"looks": {"near": {"id": handle, "radius_m": 2}}}).data["target"]["id"] == handle


# --- any other plain key on a seen item is an attribute, unless it looks like a typo of a field ----------------------------------

def test_an_unknown_key_with_a_plain_value_is_filed_under_attributes_in_the_order_given():
    item, notes = seen(colour="red", size=None, weight=2.5, fragile=True, label="L")
    assert item["attributes"] == {"colour": "red", "weight": 2.5, "fragile": True, "label": "L"} and item["size"] is None
    assert notes == [f"seen[0].{key} moved into seen[0].attributes" for key in ("colour", "weight", "fragile", "label")]
    item, notes = seen(attributes={"colour": "red"}, shape="round", colour="blue")
    assert item["attributes"] == {"colour": "red", "shape": "round"} and item["colour"] == "blue"        # an existing key stays
    assert notes == ["seen[0].shape moved into seen[0].attributes"]


@pytest.mark.parametrize("key", ["dynamic", "dynamicss", "Dynamics", "KIND", "states", "descriptions", "notes", "names", "confidence_",
                                 "attribute", "connect", "blocks_", "ids", "size_ms", "sigma", "frames", "x", "y", "z", "lat", "lon",
                                 "alt", "ahead_m", "left_m", "up_m", "sigma_m", "frame"])
def test_a_key_that_is_near_a_field_or_a_position_key_is_left_to_be_refused_so_a_typo_is_never_filed_away(key):
    call = {"seen": [{**MUG, key: "stuck"}]}
    assert canonicalize("remember", call) == (call, [])


def test_a_value_that_is_not_a_string_number_or_boolean_is_left_alone():
    for value in (None, [1], {"a": 1}, float("inf"), float("nan")):
        call = {"seen": [{**MUG, "colour": value}]}
        out, notes = canonicalize("remember", call)
        assert notes == [] and set(out["seen"][0]) == set(call["seen"][0])


def test_a_full_attributes_or_one_that_is_not_an_object_is_left_alone():
    full = {f"k{n}": n for n in range(SEEN["attributes"]["maxProperties"])}
    call = {"seen": [{**MUG, "attributes": full, "colour": "red"}]}
    assert canonicalize("remember", call) == (call, [])
    call = {"seen": [{**MUG, "attributes": [1], "colour": "red"}]}
    assert canonicalize("remember", call) == (call, [])
    out, _ = seen(attributes=dict(list(full.items())[:-1]), colour="red")
    assert len(out["attributes"]) == SEEN["attributes"]["maxProperties"]                      # room for exactly one more


def test_what_has_more_than_one_reading_is_still_refused_with_the_same_message(memory):
    """A top-level description, a size given twice, two position forms, an unknown handle and a duplicate are refused by `remember`,
    in the place and with the message they had, after the rewrite and with nothing written."""
    mug = memory.remember({"seen": [MUG]}).data["handles"][0]
    cases = [({"description": "x", "note": "n"}, "unknown_field", "description"),
             ({"seen": [{**MUG, "size_m": {"r": 1, "w": 1}}]}, "invalid_field", "seen[0].size_m"),
             ({"seen": [{**MUG, "at": {"x": 1, "y": 2, "ahead_m": 1}}]}, "invalid_field", "seen[0].at"),
             ({"seen": [{**MUG, "at": {"ahead_m": 1, "frame": "floor2"}}]}, "invalid_field", "seen[0].at"),
             ({"seen": [{"id": "mug-ffff"}]}, "unknown_thing", "seen[0].id"),
             ({"seen": [MUG, {"id": mug}, {"id": mug}]}, "duplicate_in_seen", "seen[2].id"),
             ({"seen": [{**MUG, "kind": "m" * 90}]}, "invalid_field", "seen[0].kind"),
             ({"seen": [{**MUG, "dynamic": "fixed"}]}, "unknown_field", "seen[0].dynamic")]
    for call, code, place in cases:
        with pytest.raises(LociError) as error:
            memory.remember(call)
        assert (error.value.code, error.value.where) == (code, place), call
    assert {claim.subject for claim in memory.claims} == {mug}


# --- cut -------------------------------------------------------------------------------------------------------------------------

def test_cut_ends_at_a_word_boundary_within_the_limit_with_an_ellipsis():
    assert cut("short", 10) == "short" and cut("exactly ten", 11) == "exactly ten"
    assert cut("aaa bbb ccc", 8) == "aaa bbb…"                                   # the cut falls on the space after bbb
    assert cut("aaa bbbb ccc", 8) == "aaa…"                                      # bbbb would pass the limit: the word goes whole
    assert cut("aaa bbb  ccc", 9) == "aaa bbb…"
    assert cut("abcdefghij", 5) == "abcd…"                                       # one word: cut where it is
    assert all(len(cut("lorem ipsum dolor sit amet " * 40, limit)) <= limit for limit in range(2, 80))
    assert canonical.ELLIPSIS == "…"


# --- Memory applies it to every tool, and the reply says so ----------------------------------------------------------------------

def test_a_remember_with_a_sigma_beside_at_and_a_request_id_is_accepted_and_the_reply_names_both(memory):
    reply = memory.remember({"request_id": "req-7", "time": "2026-12-14T09:40:05Z",
                             "seen": [{"id": "new", "kind": "mug", "at": {"x": 1, "y": 2}, "sigma_m": 0.3}]})
    assert reply.text.splitlines()[1] == "Normalized: seen[0].sigma_m moved into seen[0].at; request_id dropped."
    assert reply.data["normalized"] == ["seen[0].sigma_m moved into seen[0].at", "request_id dropped"]
    (position,) = [claim for claim in memory.claims if claim.attribute == "loci.position"]
    assert position.value == {"x": 1, "y": 2, "frame": "map"} and position.uncertainty == {"sigma_m": 0.3}


def test_a_remember_in_the_old_shapes_is_accepted_the_reply_names_each_rename_and_the_record_holds_the_new_names(memory, files):
    memory.files = files.resolve()
    reply = memory.remember({"time": "2026-12-14T09:40:05Z", "evidence": ["k1.jpg"],
                             "self": {"x": 1, "y": 2, "heading_deg": 90, "sigma_m": 0.1, "heading_sigma_deg": 3},
                             "seen": [{"id": "new", "kind": "mug", "at": {"ahead_m": 2, "sigma_m": 0.2}}]})
    assert reply.data["normalized"] == ["self renamed pose", "pose.heading_deg renamed yaw_deg", "pose.heading_sigma_deg renamed yaw_sigma_deg",
                                        "evidence renamed files"]
    assert reply.text.splitlines()[1] == "Normalized: " + "; ".join(reply.data["normalized"]) + "."
    (pose,) = [claim for claim in memory.claims if claim.attribute == "loci.pose"]
    assert pose.value == {"x": 1, "y": 2, "yaw_deg": 90, "frame": "map"} and pose.uncertainty == {"sigma_m": 0.1, "yaw_sigma_deg": 3}
    assert [file["name"] for file in reply.data["files"]] == ["k1.jpg"]
    position = memory.recall({"id": reply.data["handles"][0]}).data["items"][0]["position"]
    assert (position["x"], position["y"]) == (pytest.approx(1.0), pytest.approx(4.0))                  # 2 m ahead of a body facing left


def test_the_record_keeps_the_canonical_claims_and_the_original_call_nowhere(memory, tmp_path):
    memory.remember({"request_id": "req-7", "seen": {"id": "new", "kind": "mug", "note": "chipped rim", "colour": "red", "state": "x" * 120}})
    values = {claim.attribute: claim.value for claim in memory.claims}
    assert values["loci.description"] == "chipped rim; " + "x" * 120 and values["loci.attributes"] == {"colour": "red"}
    assert values["loci.state"] == "x" * (STATE - 1) + "…"
    everything = " ".join(str(sql(tmp_path / "home", f"SELECT * FROM {table}")) for table in ("runs", "claims", "evidence"))
    assert "req-7" not in everything and "request_id" not in everything
    assert [json.loads(row[0]) for row in sql(tmp_path / "home", "SELECT params FROM runs")] == [{"tool": "remember", "time": "stamped"}]


def test_a_canonical_remember_has_no_normalized_line_and_no_normalized_data(memory):
    reply = memory.remember({"seen": [{"id": "new", "kind": "mug", "at": {"x": 1, "y": 2, "sigma_m": 0.1}}], "note": "n"})
    assert "Normalized" not in reply.text and "normalized" not in reply.data and "view_frame" not in reply.data


def test_recall_and_forget_say_the_same_when_they_drop_a_request_id(tmp_path, files):
    """The first reply of a session to need the rewrite says it (once: test_normalized_once.py); every reply's data lists it."""
    with loci.open(tmp_path / "home", files=files) as mem:
        run = mem.remember({"time": "2026-12-14T09:40:05Z", "seen": [{"id": "new", "kind": "mug", "at": {"x": 1, "y": 2}}]}).data
        mug, then = run["handles"][0], {"as_of": "2026-12-14T09:50:00Z"}
        plain = mem.recall({"id": mug, **then})
        asked = mem.recall({"id": mug, "request_id": "r1", **then})
        assert asked.text == "Normalized: request_id dropped.\n" + plain.text
        assert asked.data == {**plain.data, "normalized": ["request_id dropped"]} and "normalized" not in plain.data
        again = mem.recall({"brief": True, "request_id": 1, **then})
        assert not again.text.startswith("Normalized") and again.data["normalized"] == ["request_id dropped"]
        forgot = mem.forget({"observation": run["observation"], "reason": "test", "request_id": "x"})
        assert forgot.text.startswith("Forgot ") and forgot.data["normalized"] == ["request_id dropped"]
    with loci.open(tmp_path / "home") as next_session:
        forgot = next_session.forget({"observation": forgot.data["observation"], "reason": "undo", "request_id": "y"})
        assert forgot.text.startswith("Normalized: request_id dropped.\nForgot ")


def test_an_unknown_thing_is_still_an_error_after_the_rewrite_and_nothing_is_written(memory, tmp_path):
    before = sql(tmp_path / "home", "SELECT count(*) FROM claims")
    with pytest.raises(LociError) as error:
        memory.remember({"request_id": "x", "seen": {"id": "mug-ffff", "sigma_m": 1, "at": {"x": 1, "y": 1}}})
    assert error.value.code == "unknown_thing" and error.value.where == "seen[0].id"
    with pytest.raises(LociError) as error:
        memory.recall({"request_id": "x", "colour": 1})
    assert error.value.code == "invalid_recall"
    assert sql(tmp_path / "home", "SELECT count(*) FROM claims") == before and memory.claims == []


def test_a_note_state_and_attributes_filed_by_the_rewrite_come_back_on_recall(memory):
    text = "closed since the morning but the handle turns freely and the latch seems to be broken somewhere inside"
    mug = memory.remember({"seen": [{"id": "new", "kind": "mug", "note": "chipped rim", "colour": "red", "state": text}]}).data["handles"][0]
    thing = memory.recall({"id": mug}).data["items"][0]
    assert thing["description"] == f"chipped rim; {text}" and thing["attributes"] == {"colour": "red"}
    assert thing["state"]["value"].endswith("…") and len(thing["state"]["value"]) <= STATE
    assert [item["id"] for item in memory.recall({"what": "chipped"}).data["items"]] == [mug]
    assert [item["id"] for item in memory.recall({"what": "red"}).data["items"]] == [mug]


def test_radius_inside_near_and_a_lone_not_seen_object_are_accepted(memory):
    reply = memory.remember({"not_seen": {"near": {"x": 1, "y": 2, "radius_m": 3, "kinds": ["cat"]}}})
    assert reply.data["normalized"] == ["not_seen wrapped in a list", "not_seen[0].near.radius_m moved up to not_seen[0].radius_m",
                                        "not_seen[0].near.kinds moved up to not_seen[0].kinds"]
    (look,) = [claim for claim in memory.claims if claim.attribute == "loci.looked"]
    assert look.value == {"near": {"x": 1, "y": 2, "frame": "map"}, "radius_m": 3, "kinds": ["cat"]}


def test_a_relative_at_that_names_the_frame_of_the_pose_is_accepted_and_another_frame_is_refused(memory):
    reply = memory.remember({"pose": {"x": 0, "y": 0, "yaw_deg": 90, "frame": "floor2"},
                             "seen": [{"id": "new", "kind": "mug", "at": {"ahead_m": 2, "frame": "floor2"}}]})
    assert reply.data["normalized"] == ["seen[0].at.frame dropped (a relative position is in the pose's frame)"]
    position = memory.recall({"id": reply.data["handles"][0]}).data["items"][0]["position"]
    assert (position["frame"], position["x"], position["y"]) == ("floor2", pytest.approx(0.0, abs=1e-6), pytest.approx(2.0, abs=1e-6))
    with pytest.raises(LociError) as error:
        memory.remember({"pose": {"x": 0, "y": 0, "yaw_deg": 90}, "seen": [{"id": "new", "kind": "mug", "at": {"ahead_m": 2, "frame": "floor2"}}]})
    assert error.value.code == "invalid_field" and error.value.where == "seen[0].at"


def test_a_long_list_of_rewrites_shows_the_first_ten_in_the_text_and_all_of_them_in_the_data(memory):
    reply = memory.remember({"seen": [{"id": "new", "kind": "mug", "note": f"mug {n}"} for n in range(12)], "request_id": "x"})
    line = reply.text.splitlines()[1]
    assert line.startswith("Normalized: seen[0].note became seen[0].description; seen[1].note") and line.endswith("seen[9].note became seen[9].description. And 3 more.")
    assert len(reply.data["normalized"]) == 13 and reply.data["normalized"][-1] == "request_id dropped"
    assert len(reply.data["handles"]) == 12


def test_the_detail_json_of_the_reply_is_strict_json(memory):
    reply = memory.remember({"request_id": "x", "seen": {"id": "new", "kind": "mug", "note": "n"}})
    assert json.loads(json.dumps(reply.data, allow_nan=False))["normalized"] == [
        "seen wrapped in a list", "seen[0].note became seen[0].description", "request_id dropped"]
