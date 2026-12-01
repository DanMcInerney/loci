"""Questions (BUILD-PLAN §1.2, §1.4, §2.13, §2.14): recall's forms, their filters and refusals, the brief, search, the self form, and the
lines `remember` adds to its reply. Expected values are worked by hand."""
from __future__ import annotations

import json
import re

import pytest
from beliefs_kit import DAY, HOUR, MINUTE, T0, World, ask, beliefs, detail, synthetic_world

import loci
from loci import asking, contract, questions, remembered
from loci.contract import TEXT_MAX
from loci.errors import LociError
from loci.remembered import Remembered

KITCHEN, GARAGE, HALL = "kitchen-4c1d", "garage-5e6f", "hall-77c1"
MUG, MUG_2, MUG_3, DOOR, KEYS, CHAIR, LAMP = "mug-1a2b", "mug-9f00", "mug-5c5c", "door-3f2a", "keys-0b2c", "chair-4d5e", "lamp-6d6d"


def ids(data: dict) -> list[str]:
    return [item["id"] for item in data["items"] if "id" in item]


def refused(b, **question) -> LociError:
    with pytest.raises(LociError) as error:
        questions.answer(b, question)
    return error.value


def house() -> World:
    world = World()
    world.name(KITCHEN, "kitchen")
    world.name(GARAGE, "garage")
    world.see(T0, MUG, "red mug", 1.0, **{"in": KITCHEN}, description="chipped handle", attributes={"colour": "teal"})
    world.see(T0 + MINUTE, MUG_2, "mug", 3.0, **{"in": KITCHEN})
    world.see(T0 + 2 * MINUTE, DOOR, "door", 4.0, dynamics="fixed", state="open", **{"in": KITCHEN})
    world.see(T0 + 3 * MINUTE, CHAIR, "chair", 20.0, **{"in": GARAGE})
    return world


NOW = T0 + HOUR


# --- the forms and their order -------------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("question, form", [
    ({"id": MUG}, "id"), ({"brief": True}, "brief"), ({"route": {"from": "kitchen", "to": "garage"}}, "route"), ({"self": True}, "self"),
    ({"changes_since": T0}, "changes_since"), ({"stale": "1h"}, "stale"), ({"coverage": True}, "coverage"),
    ({"near": {"x": 0, "y": 0}}, "near"), ({"what": "mug"}, "what"), ({"in": "kitchen"}, "in"), ({}, "brief"), ({"limit": 2}, "brief"),
])
def test_each_key_alone_selects_its_form(question, form):
    assert questions.answer(beliefs(house(), NOW), question)[1]["form"] == form


def test_when_several_form_keys_are_present_the_first_in_precedence_is_the_form_and_the_others_must_filter_it():
    b = beliefs(house(), NOW)
    assert ask(b, **{"in": "kitchen", "what": "mug"})[1]["form"] == "what"
    assert ask(b, what="mug", near={"x": 0, "y": 0})[1]["form"] == "near"
    assert ask(b, stale="1h", **{"in": "kitchen"})[1]["form"] == "stale"
    error = refused(b, stale="1h", coverage=True)
    assert error.code == "invalid_recall" and error.where == "recall.coverage" and "stale" in error.message
    assert "in" in refused(b, id=MUG, **{"in": "kitchen"}).message


def test_every_recall_form_the_contract_names_has_one_answer_and_no_other_does():
    assert set(questions.ANSWERS) == set(contract.RECALL_FORMS)


def test_a_false_flag_is_no_form_key():
    assert ask(beliefs(house(), NOW), brief=False, coverage=False, what="mug")[1]["form"] == "what"


@pytest.mark.parametrize("question, where", [
    ({"radius_m": 3}, "recall.radius_m"), ({"what": "mug", "radius_m": 3}, "recall.radius_m"), ({"stale": "soon"}, "recall.stale"),
    ({"stale": 0}, "recall.stale"), ({"stale": "-5m"}, "recall.stale"), ({"what": " "}, "recall.what"), ({"near": {}}, "recall.near"),
    ({"near": {"x": 1}}, "recall.near"),
])
def test_a_question_that_does_not_hold_together_is_refused_with_invalid_recall_and_says_where(question, where):
    error = refused(beliefs(house(), NOW), **question)
    assert error.code == "invalid_recall" and error.where == where and error.allowed


@pytest.mark.parametrize("question, where", [
    ({"colour": "red"}, "recall.colour"), ({"what": "mug", "limit": 0}, "recall.limit"), ({"what": "mug", "limit": 51}, "recall.limit"),
    ({"what": "mug", "limit": "3"}, "recall.limit"), ({"what": "mug", "limit": True}, "recall.limit"), ({"brief": "yes"}, "recall.brief"),
    ({"near": {"x": 0, "y": 0}, "radius_m": 0}, "recall.radius_m"), ({"route": {"from": "kitchen"}}, "recall.route.to"),
    ({"distance": ["mug"]}, "recall.distance"), ({"stale": True}, "recall.stale"),
])
def test_a_question_of_the_wrong_type_is_refused_by_the_schema_as_invalid_recall_before_any_form_reads_it(tmp_path, question, where):
    """`contract.RECALL` is the one type check: `questions.answer` trusts what `Memory.recall` has validated."""
    with loci.open(tmp_path / "place") as memory, pytest.raises(LociError) as error:
        memory.recall(question)
    assert error.value.code == "invalid_recall" and error.value.where == where and error.value.allowed


@pytest.mark.parametrize("where, near, forms", [
    ("near", {"x": 1, "y": 2, "lat": 51.5, "lon": -0.1}, "x/y and lat/lon"),
    ("near", {"id": MUG, "x": 1, "y": 2}, "x/y and id"),
    ("near", {"id": MUG, "lat": 51.5, "lon": -0.1}, "lat/lon and id"),
    ("near", {"x": 1, "lat": 51.5}, "x/y and lat/lon"),                  # an incomplete form is still a form given
    ("looks.near", {"x": 1, "y": 2, "lat": 51.5, "lon": -0.1}, "x/y and lat/lon"),
    ("looks.near", {"x": 1, "y": 2, "alt": 3}, "x/y and lat/lon"),         # `alt` belongs to the lat/lon form
])
def test_a_near_holding_two_position_forms_is_refused_not_read_as_one_of_them(where, near, forms):
    """loci never picks between two places the agent gave: `near` and `looks.near` refuse it alike, at the near, naming the forms."""
    b = beliefs(house(), NOW)
    with pytest.raises(LociError) as error:
        asking.target(b, near, where)
    assert (error.value.code, error.value.where) == ("invalid_recall", f"recall.{where}")
    assert error.value.message == f"near holds {forms} together; give one of them" and error.value.allowed
    if where == "near":
        assert refused(b, near=near).message == error.value.message
    else:
        assert refused(b, looks={"near": near}).message == error.value.message


def test_a_near_of_one_position_form_is_read_whatever_else_it_carries():
    b = beliefs(house(), NOW)
    assert asking.target(b, {"x": 1, "y": 2, "z": 3, "frame": "map"}, "near", 2.0) == asking.Target("map", (1.0, 2.0, 3.0), True, 2.0)
    assert asking.target(b, {"id": MUG}, "near").handle == MUG
    for near in ({"x": 1}, {"lat": 51.5}, {"frame": "map"}):
        assert refused(b, near=near).message == "near needs x and y, lat and lon, or id"


def test_a_caller_that_asking_has_no_words_for_gets_a_refusal_not_a_crash():
    """`target` answers in `near`'s words for a `where` it has no words of its own for."""
    b = beliefs(house(), NOW)
    with pytest.raises(LociError) as error:
        asking.target(b, {}, "elsewhere")
    assert (error.value.code, error.value.where, error.value.message) == ("invalid_recall", "recall.elsewhere", "near must be an object")
    with pytest.raises(LociError) as error:
        asking.target(b, {"x": 1, "y": 2, "id": MUG}, "elsewhere")
    assert error.value.where == "recall.elsewhere" and error.value.allowed == asking.NEAR_FORMS
    assert asking.target(b, {"x": 1, "y": 2}, "elsewhere").point == (1.0, 2.0, 0.0)


def test_a_handle_or_name_that_names_no_thing_is_unknown_thing_with_the_handles_that_could_be_meant():
    """Handle-shaped or not: the allowed list is the handles sharing its kind word, else the ten latest."""
    b = beliefs(house(), NOW)
    error = refused(b, id="mug-ffff")
    assert error.code == "unknown_thing" and error.where == "recall.id" and error.allowed == [MUG, MUG_2]
    assert refused(b, id="spoon").allowed[:2] == [CHAIR, DOOR] and len(refused(b, id="spoon").allowed) <= 10
    assert refused(b, **{"in": "nowhere"}).where == "recall.in" and refused(b, near={"id": "nowhere"}).where == "recall.near.id"


def test_what_on_a_form_that_takes_none_names_where_it_works_and_how_to_get_the_looks_that_saw_a_thing():
    b = beliefs(house(), NOW)
    for question in ({"looks": {"since": 1}, "what": "mug"}, {"id": MUG, "what": "mug"}, {"self": True, "what": "mug"}, {"coverage": True, "what": "mug"}):
        error = refused(b, **question)
        assert (error.code, error.where) == ("invalid_recall", "recall.what")
        assert error.allowed == ["changes_since with in, near, radius_m, what", "stale with in, near, radius_m, what", "near with what, in, radius_m",
                                 "what with in", "recall id (it lists the looks that saw a thing)"]
    assert refused(b, looks={"since": 1}, **{"in": "kitchen"}).allowed == ["looks alone"], "another key keeps its own way out"


def test_the_answer_echoes_as_of_and_known_at_and_the_current_time():
    data = questions.answer(beliefs(house(), NOW), {"id": MUG, "as_of": T0 + 5, "known_at": "2026-03-02T09:00:00.000123Z"})[1]
    assert (data["now"], data["as_of"], data["known_at"]) == ("2026-03-02T09:00:00Z", "2026-03-02T08:00:05Z", "2026-03-02T09:00:00.000123Z")


# --- lists -----------------------------------------------------------------------------------------------------------------------------

def shelf(count: int = 12) -> World:
    world = World()
    for index in range(count):
        world.see(T0 + index * MINUTE, f"mug-{index:x}a{index:x}c", "mug", float(index))
    return world


def test_a_list_shows_at_most_limit_items_and_says_how_many_more_and_how_to_see_them():
    b = beliefs(shelf(), NOW)
    text, data = ask(b, what="mug", limit=5)
    assert len(data["items"]) == 5 and data["more"] == 7
    assert text.splitlines()[-1] == "and 7 more (raise limit to 50, or narrow with in= / near=)"
    assert len(ask(b, what="mug")[1]["items"]) == 10 and ask(b, what="mug")[1]["more"] == 2          # the default limit is 10
    assert ask(b, what="mug", limit=50)[1]["more"] == 0
    assert ask(beliefs(shelf(60), NOW), what="mug", limit=50)[0].splitlines()[-1] == "and 10 more (narrow with in= / near=)"


def test_near_sorts_nearest_first_with_distances_and_a_default_radius_of_five_metres():
    text, data = ask(beliefs(shelf(), NOW), near={"x": 7.0, "y": 0.0})
    assert [item["distance_m"] for item in data["items"]] == [0.0, 1.0, 1.0, 2.0, 2.0, 3.0, 3.0, 4.0, 4.0, 5.0] and data["more"] == 0
    assert "within 5 m" in text.splitlines()[0]
    assert len(ask(beliefs(shelf(), NOW), near={"x": 7.0, "y": 0.0}, radius_m=1.0)[1]["items"]) == 3


def test_near_a_thing_uses_its_current_place_leaves_it_out_and_ignores_other_frames():
    world = shelf(4)
    world.run(T0 + HOUR, seen=[{"id": "tag-7a7a", "kind": "tag", "at": {"x": 0.0, "y": 0.0, "frame": "floor2", "sigma_m": 0.1}}])
    b = beliefs(world, NOW + HOUR)
    assert ids(ask(b, near={"id": "mug-1a1c"})[1]) == ["mug-0a0c", "mug-2a2c", "mug-3a3c"]
    assert "tag-7a7a" not in ids(ask(b, near={"x": 0.0, "y": 0.0}, radius_m=50)[1])
    assert ids(ask(b, near={"x": 0.0, "y": 0.0, "frame": "floor2"})[1]) == ["tag-7a7a"]


def test_near_a_thing_without_a_place_is_refused_and_near_a_latlon_needs_the_gps_frame():
    world = World()
    world.run(T0, seen=[{"id": MUG, "kind": "mug"}, {"id": DOOR, "kind": "door", "at": {"lat": 48.0, "lon": 11.0, "sigma_m": 1}}])
    b = beliefs(world, NOW)
    assert "no known position" in refused(b, near={"id": MUG}).message
    assert ids(ask(b, near={"lat": 48.00001, "lon": 11.0}, radius_m=5)[1]) == [DOOR]
    assert ask(beliefs(shelf(3), NOW), near={"lat": 48.0, "lon": 11.0})[1]["items"] == []


def test_near_says_when_what_emptied_it_that_no_thing_matches_and_lists_what_is_there():
    b = beliefs(shelf(4), NOW)                                                  # four mugs on the line y = 0, x = 0..3
    text, data = ask(b, near={"x": 1.0, "y": 0.0}, radius_m=15, what="shelving unit")
    head, listed = text.splitlines()
    assert head == 'No thing within 15 m of that point matches "shelving unit".' and listed.startswith("Only these 4 thing(s) are within 15 m of that point: ")
    assert data["items"] == [] and data["inventory"]["total"] == 4
    assert [thing["kind"] for thing in data["inventory"]["things"]] == ["mug"] * 4
    assert ask(b, near={"x": 1.0, "y": 0.0}, radius_m=0.5, what="mug")[0].splitlines()[0] == "1 thing(s) within 0.5 m of that point, nearest first."
    assert ask(b, near={"x": 90.0, "y": 0.0}, radius_m=5, what="mug")[0] == "Nothing is known within 5 m of that point."
    assert ask(b, near={"x": 1.0, "y": 0.0}, radius_m=15, what="mug")[0].splitlines()[0] == "4 thing(s) within 15 m of that point, nearest first."


def test_near_with_what_holding_some_words_answers_among_the_things_inside_the_radius():
    world = shelf(3)                                                            # mugs at x = 0, 1, 2
    world.see(T0 + HOUR, "lamp-6d6d", "red lamp", 50.0)
    b = beliefs(world, NOW + HOUR)
    text, data = ask(b, near={"x": 0.0, "y": 0.0}, radius_m=10, what="red mug")           # the lamp holds red, the mugs mug, but it is 50 m out
    assert ids(data) == ["mug-0a0c", "mug-1a1c", "mug-2a2c"]
    assert text.splitlines()[0] == '3 thing(s) within 10 m of that point match 1 of 2 words of "red mug", nearest first.'
    text, data = ask(b, near={"x": 0.0, "y": 0.0}, radius_m=100, what="red mug")         # now the lamp is inside, and holds as much as a mug
    assert ids(data) == ["mug-0a0c", "mug-1a1c", "mug-2a2c", "lamp-6d6d"]


def test_self_is_the_robots_latest_pose_wherever_near_takes_a_thing():
    world = shelf(4)                                                            # mugs at x = 0..3
    world.pose(T0 + HOUR, 3.0, 0.0)
    world.pose(T0 + 2 * HOUR, 20.0, 0.0)                                        # the latest pose: far from the mugs
    world.see(T0 + 2 * HOUR + MINUTE, "tag-7a7a", "tag", 21.0)
    b = beliefs(world, T0 + 3 * HOUR)
    assert ids(ask(b, near={"id": "self"}, radius_m=2)[1]) == ["tag-7a7a"]
    assert ids(ask(b, near={"id": "self"}, radius_m=50, what="mug")[1]) == ["mug-3a3c", "mug-2a2c", "mug-1a1c", "mug-0a0c"]
    assert ask(b, near={"id": "self"})[1]["items"][0]["distance_m"] == 1.0


def test_near_self_before_any_pose_is_the_unplaced_answer_not_an_unknown_thing():
    b = beliefs(World(), NOW)
    assert ask(b, near={"id": "self"})[0] == "near cannot be placed: you have no recorded pose yet."
    assert ask(b, near={"id": "self"}, what="mug")[0] == "near cannot be placed: you have no recorded pose yet."
    assert ask(beliefs(shelf(3), NOW), near={"lat": 48.0, "lon": 11.0})[0] ==         "near cannot be placed: nothing has a lat/lon yet, so a lat/lon place has no neighbours."
    assert ask(beliefs(shelf(3), NOW), near={"x": 90.0, "y": 0.0})[0] == "Nothing is known within 5 m of that point.", "a placed near that finds none"
    assert isinstance(asking.target(b, "self", "looks.near"), asking.Unplaced) and asking.target(b, "self", "looks.near").handle is None


# --- search ----------------------------------------------------------------------------------------------------------------------------

def test_what_matches_every_word_among_kinds_name_description_attributes_and_handle_ignoring_plurals():
    b = beliefs(house(), NOW)
    assert ids(ask(b, what="mugs")[1]) == [MUG_2, MUG]            # the exact kind "mug" before "red mug"
    assert ids(ask(b, what="chipped")[1]) == [MUG] and ids(ask(b, what="TEAL mug")[1]) == [MUG] and ids(ask(b, what="1a2b")[1]) == [MUG]
    assert ids(ask(b, what="red chipped")[1]) == [MUG] and ids(ask(b, what="kitchen")[1]) == [KITCHEN]
    assert ask(b, what="red mug")[0].splitlines()[0] == '1 thing(s) match "red mug".'      # every word held: said as it always was


def test_what_with_no_thing_holding_every_word_answers_the_things_holding_the_most_and_says_how_many_words_they_hold():
    b = beliefs(house(), NOW)
    text, data = ask(b, what="red door")                       # the mug holds red, the door holds door: one word of two each
    assert sorted(ids(data)) == sorted([MUG, DOOR]) and text.splitlines()[0] == '2 thing(s) match 1 of 2 words of "red door".'
    text, data = ask(b, what="red teal garage")                # the mug holds two of three (its kind, an attribute), the garage one
    assert ids(data) == [MUG] and text.splitlines()[0] == '1 thing(s) match 2 of 3 words of "red teal garage".'
    assert ids(ask(b, what="tote crate rack shelving box")[1]) == [] and "No thing matches" in ask(b, what="tote crate rack")[0]


def test_the_partial_tier_scores_kinds_names_handles_and_attributes_never_the_free_text_of_a_description():
    world = World()
    world.see(T0, "mug-1a1a", "red mug", 1.0)
    world.see(T0 + MINUTE, "bottle-2b2b", "bottle", 2.0, description="a green bottle on the shelf by the door")
    b = beliefs(world, NOW)
    text, data = ask(b, what="a red mug on the table")         # no thing holds every word: the bottle's "a", "on" and "the" are no match
    assert ids(data) == ["mug-1a1a"] and text.splitlines()[0] == '1 thing(s) match 2 of 6 words of "a red mug on the table".'
    assert ids(ask(b, what="green bottle shelf")[1]) == ["bottle-2b2b"], "every word, the description's included, is the rule it was"
    assert ids(ask(b, what="a on the")[1]) == ["bottle-2b2b"], "so a query of words all in the description still finds it"
    assert ask(b, what="the table")[0].startswith("No thing matches"), "one word of a description is not a partial match"


def test_changes_since_and_stale_with_a_what_that_no_candidate_fully_holds_answer_the_best_of_their_own_candidates_and_say_so():
    b = beliefs(house(), NOW)
    text, data = ask(b, changes_since=T0 - 1, what="red door")        # the events are the mug's and the door's: one word of two each
    assert text.splitlines()[0] == '2 change(s) since 07:59:59 to things matching 1 of 2 words of "red door".'
    assert [item["thing"] for item in data["items"]] == [DOOR, MUG] and ask(b, changes_since=T0 - 1, what="red mug")[0].splitlines()[0] == "1 change(s) since 07:59:59."
    text, data = ask(b, stale="1m", what="red door")                  # the door is fixed, so it is no stale candidate: only the mug holds a word
    assert text.splitlines()[0] == '1 not checked for 60 s, matching 1 of 2 words of "red door".' and ids(data) == [MUG]
    assert ask(b, stale="1m", what="red mug")[0].splitlines()[0] == "1 not checked for 60 s."
    assert ask(b, changes_since=T0 - 1, what="cat")[0] == "No changes since 07:59:59."


def test_near_scores_the_words_among_the_things_inside_the_radius_so_a_far_thing_holding_more_displaces_none():
    world = shelf(3)                                                  # mugs at x = 0, 1, 2
    world.see(T0 + HOUR, "mug-7a7a", "red mug box", 50.0)             # far away, and it holds more of the words than any mug
    b = beliefs(world, NOW + HOUR)
    text, data = ask(b, near={"x": 0.0, "y": 0.0}, radius_m=10, what="red mug box")
    assert ids(data) == ["mug-0a0c", "mug-1a1c", "mug-2a2c"] and text.splitlines()[0] == '3 thing(s) within 10 m of that point match 1 of 3 words of "red mug box", nearest first.'
    assert ids(ask(b, near={"x": 0.0, "y": 0.0}, radius_m=100, what="red mug box")[1]) == ["mug-7a7a"]


def test_a_note_matches_only_when_it_holds_every_word_while_the_things_may_match_in_part():
    world = house()
    world.run(T0 + 10 * MINUTE, note="shelf only")
    world.run(T0 + 11 * MINUTE, note="the mug is on the shelf")
    text, data = ask(beliefs(world, NOW), what="mug shelf")           # no thing holds both words: the mugs answer with one
    assert ids(data) == [MUG_2, MUG] and [item["note"] for item in data["items"][2:]] == ["the mug is on the shelf"]
    assert text.splitlines()[0] == '2 thing(s) match 1 of 2 words of "mug shelf".'


def test_a_query_sharing_a_word_with_a_thing_outside_in_is_still_a_miss_listing_only_what_is_inside():
    text, data = ask(beliefs(house(), NOW), what="coffee chair", **{"in": "kitchen"})      # the chair is in the garage
    head, listed = text.splitlines()
    assert data["items"] == [] and head == 'No thing matches "coffee chair".'
    assert listed.startswith(f"Only these 3 thing(s) are in {KITCHEN}: ") and CHAIR not in listed and all(handle in listed for handle in (MUG, MUG_2, DOOR))
    empty = World()
    empty.name(KITCHEN, "kitchen")
    assert ask(beliefs(empty, NOW), what="mug", **{"in": "kitchen"})[0].splitlines()[1] == f"Nothing is in {KITCHEN}."


def test_a_thing_answer_says_what_the_agent_said_it_is_its_size_yaw_description_and_attributes():
    world = house()
    world.run(T0 + 5 * MINUTE, pose={"x": 0, "y": 0, "yaw_deg": 0},               # a yaw is resolved through the look's own
              seen=[{"id": "box-8e8e", "kind": "box", "at": {"x": 6.0, "y": 0.0, "sigma_m": 0.1}, "size_m": {"h": 0.3, "d": 0.4, "w": 0.5},
                     "yaw_deg": 90, "description": "taped shut", "attributes": {"colour": "brown", "fragile": True}}])
    lines = ask(beliefs(world, NOW), id="box-8e8e")[0].splitlines()
    assert "Body: w 0.5, d 0.4, h 0.3, yaw 90 (m, deg)." in lines and "Described: taped shut." in lines and "Attributes: colour brown, fragile True." in lines
    bare = ask(beliefs(house(), NOW), id=DOOR)[0]
    assert "Body:" not in bare and "Described:" not in bare and "Attributes:" not in bare, "nothing said, nothing shown"
    assert "Described: chipped handle." in ask(beliefs(house(), NOW), id=MUG)[0] and "Attributes: colour teal." in ask(beliefs(house(), NOW), id=MUG)[0]


def test_what_holds_the_most_words_among_the_things_in_its_space_not_among_all_of_them():
    b = beliefs(house(), NOW)
    assert ids(ask(b, what="red mug chair")[1]) == [MUG]                                      # the mug holds two of three
    text, data = ask(b, what="red mug chair", **{"in": "garage"})                             # only the chair is in the garage
    assert ids(data) == [CHAIR] and text.splitlines()[0] == '1 thing(s) match 1 of 3 words of "red mug chair".'


def test_what_ranks_an_exact_match_of_the_latest_kind_first_then_presence_then_recency():
    world = World()
    world.see(T0, "mug-1a1a", "red mug", 1.0)
    world.see(T0 + MINUTE, "mug-2b2b", "mug", 2.0)
    world.see(T0 + 2 * MINUTE, "mug-3c3c", "mug", 3.0)
    for step in range(2):
        world.miss(T0 + (3 + step) * MINUTE, "mug-3c3c")
    assert ids(ask(beliefs(world, NOW), what="mug")[1]) == ["mug-2b2b", "mug-3c3c", "mug-1a1a"]


def test_what_in_a_space_keeps_only_what_is_in_it():
    assert ids(ask(beliefs(house(), NOW), what="chair", **{"in": "garage"})[1]) == [CHAIR]
    assert ids(ask(beliefs(house(), NOW), what="chair", **{"in": "kitchen"})[1]) == []


def kinds_world(**counts: int) -> World:
    """A world of things of the kinds given (`kind=how many`); an underscore in a kind is a space."""
    world, number = World(), 0
    for kind, count in counts.items():
        for _ in range(count):
            number += 1
            world.see(T0 + number * MINUTE, f"{kind.replace('_', '-')}-{number:x}a{number:x}b", kind.replace("_", " "), float(number))
    return world


def test_a_miss_lists_everything_remembered_and_says_that_is_all_of_it():
    text, data = ask(beliefs(house(), NOW), what="cat")
    head, listed = text.splitlines()
    assert head == 'No thing matches "cat".' and data["items"] == [] and listed.startswith("Only these 6 thing(s) are remembered: ")
    assert all(handle in listed for handle in (MUG, MUG_2, DOOR, CHAIR, KITCHEN, GARAGE)) and data["inventory"]["total"] == 6
    assert ask(beliefs(World(), NOW), what="cat")[0] == 'No thing matches "cat".\nNothing is remembered.'
    assert ask(beliefs(World(), NOW), what="cat")[1]["inventory"] == {"total": 0, "things": []}


def test_a_search_in_another_word_shows_the_thing_by_its_handle_kind_and_name_so_the_agent_can_pick_it():
    world = kinds_world(chair=2)
    world.see(T0 + HOUR / 2, "sofa-2bb8", "sofa", 9.0, name="living room sofa")
    text, data = ask(beliefs(world, NOW + HOUR), what="couch")
    assert 'sofa-2bb8 sofa "living room sofa"' in text
    assert {"id": "sofa-2bb8", "kind": "sofa", "name": "living room sofa"} in data["inventory"]["things"]


@pytest.mark.parametrize("query, near", [
    ("telephone", "phone"),           # one is inside the other
    ("cupboards", "cup"),             # one is the start of the other (a plural folds to its singular)
    ("couch", "pouch"),               # alike in characters only
])
def test_a_miss_lists_the_closest_word_first_before_any_other_thing(query, near):
    _, data = ask(beliefs(kinds_world(chair=5, table=4, **{near: 1}), NOW), what=query)
    assert data["inventory"]["things"][0]["kind"] == near and data["inventory"]["total"] == 10


def test_a_miss_lists_the_nearest_things_to_the_robot_first_and_those_it_cannot_place_last():
    world = World()
    for x, kind in ((1.0, "chair"), (3.0, "table"), (5.0, "lamp")):
        world.see(T0 + x * MINUTE, f"{kind}-1a2b", kind, x)
    world.see(T0 + 6 * MINUTE, "vase-1a2b", "vase")
    world.pose(T0 + 7 * MINUTE, x=6.0)
    assert [thing["id"] for thing in ask(beliefs(world, NOW), what="zzz")[1]["inventory"]["things"]] == ["lamp-1a2b", "table-1a2b", "chair-1a2b", "vase-1a2b"]


def test_a_partial_hit_lists_the_other_things_and_a_hit_with_nothing_else_left_or_a_full_hit_lists_none():
    world = house()
    text, data = ask(beliefs(world, NOW), what="mug shelf")
    last = text.splitlines()[-1]
    assert last.startswith("Only these 4 other thing(s) are remembered: ") and MUG not in last and DOOR in last and data["inventory"]["total"] == 4
    full = ask(beliefs(world, NOW), what="mug")
    assert "Only these" not in full[0] and "inventory" not in full[1]
    alone = kinds_world(mug=1)
    only = ask(beliefs(alone, NOW), what="mug shelf")
    assert "Only these" not in only[0] and "inventory" not in only[1]


def test_a_miss_that_a_note_answers_still_lists_what_is_remembered():
    world = house()
    world.run(T0 + 10 * MINUTE, note="saw a cat by the door")
    lines = ask(beliefs(world, NOW), what="cat")[0].splitlines()
    assert lines[0] == 'No thing matches "cat"; notes do.' and lines[1].startswith("Note (") and lines[2].startswith("Only these 6 thing(s) are remembered: ")


def long_kinds(count: int) -> World:
    """`count` things of different kinds, each kind long enough that few fit in a reply."""
    return kinds_world(**{f"{'x' * 60}k{number}": 1 for number in range(count)})


def test_a_memory_too_big_to_list_collapses_to_its_kinds_with_counts_and_a_name_close_to_the_query():
    world = kinds_world(big_red_leather_chair=50, big_wooden_dining_table=40, tall_brass_floor_lamp=30)
    world.see(T0 + HOUR / 2, "cat-3c3c", "cat", 1.0, name="Mochi")
    text, data = ask(beliefs(world, NOW + HOUR), what="mochy dog")
    listed = text.splitlines()[1]
    assert listed.startswith("Only these 121 thing(s) are remembered, by kind: mochi (1), cat (1), ") and "chair (50)" in listed and listed.endswith(".")
    assert data["inventory"]["total"] == 121 and data["inventory"]["more_kinds"] == 0 and {"kind": "lamp", "count": 30} in data["inventory"]["kinds"]


def test_kinds_that_do_not_fit_are_counted_and_the_reply_says_how_to_narrow_within_the_reply_cap():
    text, data = ask(beliefs(long_kinds(90), NOW + HOUR), what="zzz")
    held = data["inventory"]
    assert len(text) <= TEXT_MAX and "..." not in text and held["more_kinds"] > 0 and len(held["kinds"]) + held["more_kinds"] == 90
    assert text.endswith(f", and {held['more_kinds']} more kinds (narrow with in or near).")


def test_notes_that_match_follow_the_things_newest_first_at_most_three():
    world = house()
    for step in range(5):
        world.run(T0 + 10 * MINUTE + step * MINUTE, note=f"shelf {step}")
    world.run(T0 + 20 * MINUTE, note="the mug is on the shelf")
    _, data = ask(beliefs(world, NOW), what="mug")
    assert ids(data) == [MUG_2, MUG] and [item["note"] for item in data["items"][2:]] == ["the mug is on the shelf"]
    notes = ask(beliefs(world, NOW), what="shelf")
    assert [item["note"] for item in notes[1]["items"]] == ["the mug is on the shelf", "shelf 4", "shelf 3"] and "notes do" in notes[0]


def test_in_lists_the_contents_with_presence_and_freshness_and_says_when_empty():
    text, data = ask(beliefs(house(), NOW), **{"in": "kitchen"})
    assert ids(data) == [DOOR, MUG_2, MUG]                     # a fixed door does not decay; the newer mug before the older
    assert text.splitlines()[0] == f"{KITCHEN} holds 3 thing(s) now." and "present 0.9" in text and "seen" in text
    assert ask(beliefs(house(), NOW), **{"in": "garage"})[1]["items"][0]["id"] == CHAIR
    world = World()
    world.name(HALL, "hall")
    assert ask(beliefs(world, NOW), **{"in": "hall"})[0] == f"Nothing is known in {HALL}."


# --- one thing in full ---------------------------------------------------------------------------------------------------------------

def test_a_thing_in_full_names_each_evidence_file_the_latest_five_and_the_latest_twenty_claims():
    world = World()
    for index in range(7):
        world.run(T0 + index * MINUTE, seen=[{"id": MUG, "kind": "mug", "at": {"x": 1.0, "y": 0, "sigma_m": 0.1}}], evidence=[f"e-{index:016x}"])
    world.evidence = {f"e-{index:016x}": {"id": f"e-{index:016x}", "name": f"k{index}.jpg"} for index in range(7)}
    b = beliefs(world, NOW)
    data = detail(b, MUG)
    assert [e["name"] for e in data["evidence"]] == [f"k{i}.jpg" for i in range(2, 7)]
    assert len(data["claims"]) == 20 and data["claims"][-1]["attribute"] == "loci.position" and data["claims"][0]["time"] <= data["claims"][-1]["time"]
    assert data["segments"] == [{"from": "2026-03-02T08:00:00Z", "to": None, "position": {"frame": "map", "x": 1.0, "y": 0.0, "sigma_m": 0.038,
                                                                                         "within_m": 0.093}, "estimates": 7}]


def test_a_thing_in_full_carries_description_attributes_size_aliases_and_hints():
    world = house()
    world.see(T0 + 4 * MINUTE, MUG_3, "mug", 1.05, size_m={"r": 0.05})
    world.run(T0 + 5 * MINUTE, seen=[{"id": MUG, "attributes": {"material": "clay"}, "size_m": {"w": 0.1, "d": 0.1, "h": 0.12}}])
    data = detail(beliefs(world, NOW), MUG)
    assert data["description"] == "chipped handle" and data["attributes"] == {"colour": "teal", "material": "clay"}
    assert data["size_m"] == {"w": 0.1, "d": 0.1, "h": 0.12} and data["in"] == KITCHEN
    assert [(h["a"], h["b"]) for h in data["hints"]] == [(MUG, MUG_3)] and data["hints"][0]["hint"] == "possible_same"


# --- the brief -------------------------------------------------------------------------------------------------------------------------

def briefed() -> World:
    world = World()
    world.name(KITCHEN, "kitchen")
    world.run(T0, pose={"x": 4.9, "y": 5.1, "yaw_deg": 90, "sigma_m": 0.1}, region=KITCHEN, note="kitchen checked. next: bedroom",
              seen=[{"id": MUG, "kind": "mug", "at": {"x": 5.0, "y": 6.0, "sigma_m": 0.1}, "in": KITCHEN},
                    {"id": DOOR, "kind": "door", "dynamics": "fixed", "state": "closed", "at": {"x": 8, "y": 5, "sigma_m": 0.1}, "in": KITCHEN},
                    {"id": KEYS, "kind": "keys", "at": {"x": 5.5, "y": 5.5, "sigma_m": 0.1}, "in": KITCHEN}])
    world.run(T0 + 600, region=KITCHEN, seen=[{"id": DOOR, "state": "open"}, {"id": KEYS}], not_seen=[{"id": MUG}])
    world.run(T0 + 800, region=KITCHEN, seen=[{"id": DOOR}, {"id": KEYS},
                                               {"id": MUG_2, "kind": "mug", "at": {"x": 5.1, "y": 6.0, "sigma_m": 0.1}, "in": KITCHEN}])
    return world


def test_the_brief_has_the_fixed_sections_in_order():
    text, data = ask(beliefs(briefed(), T0 + 1000), brief=True)
    lines = text.splitlines()
    assert lines[0] == "Now 2026-03-02T08:16:40Z."
    assert lines[1] == "You: map (4.90, 5.10) yaw 90 (17 min ago), in kitchen-4c1d (3 min ago)."
    assert lines[2] == "Last note (08:00:00): kitchen checked. next: bedroom"
    assert lines[3].startswith("Around you: door-3f2a door, 3.1 m, present 0.95, seen 3 min ago, open since 08:10:00; keys-0b2c keys, 0.7 m")
    assert lines[4:] == ["Changed lately: 08:10:00 door-3f2a closed -> open",
                         "Hints: mug-1a2b possible same as mug-9f00.",
                         "Memory: 4 things (mug 2, door 1, key 1), 1 space, 4 observations from 2026-03-02T08:00:00Z.",
                         "Map: view map=true draws it from above and two sides."]
    assert [item["id"] for item in data["around"]] == [DOOR, KEYS, MUG_2, MUG] and data["you"]["region"] == KITCHEN
    assert data["map"] is True and list(data)[-2:] == ["map", "more"], "the map line has its flag, before `more`"
    assert data["you"]["yaw_deg"] == 90.0 and "heading_deg" not in data["you"], "a pose is written yaw_deg, so it is read back as yaw_deg"
    assert data["memory"] == {"things": 4, "kinds": {"mug": 2, "door": 1, "key": 1}, "spaces": 1, "observations": 4, "since": "2026-03-02T08:00:00Z"}


def test_the_brief_is_deterministic_and_holds_no_record_times():
    """The claims were recorded at 09:00 (the kit's record clock); the world is at 08:16. Nothing of the record leaks into the brief."""
    a, b = (ask(beliefs(briefed(), T0 + 1000), brief=True) for _ in range(2))
    assert a == b and "09:00" not in a[0] and "09:00" not in json.dumps(a[1])


def test_the_brief_never_passes_fifteen_hundred_characters_and_data_matches_the_text():
    b = beliefs(synthetic_world(), T0 + 160 * 300)
    text, data = ask(b, brief=True)
    assert 0 < len(text) <= 1500
    around = next(line for line in text.splitlines() if line.startswith("Around you: "))
    assert len(data["around"]) == len(around.removeprefix("Around you: ").split("; ")) and data["more"] >= 0


def test_the_brief_limit_caps_each_list_section():
    _, data = ask(beliefs(synthetic_world(), T0 + 160 * 300), brief=True, limit=2)
    assert len(data["around"]) <= 2 and len(data["changes"]) <= 2 and len(data["recheck"]) <= 2


def test_the_brief_of_an_empty_memory_says_so():
    text, data = ask(beliefs(World(), T0), brief=True)
    assert text == "Now 2026-03-02T08:00:00Z.\nMemory: nothing remembered yet." and data["around"] == [] and "map" not in data


def test_around_you_lists_the_regions_contents_then_the_near_without_repeats_and_leaves_out_what_is_gone():
    world = World()
    world.name(KITCHEN, "kitchen")
    world.run(T0, pose={"x": 0, "y": 0, "yaw_deg": 0}, region=KITCHEN,
              seen=[{"id": MUG, "kind": "mug", "at": {"x": 30, "y": 0, "sigma_m": 0.1}, "in": KITCHEN},
                    {"id": KEYS, "kind": "keys", "in": KITCHEN},
                    {"id": LAMP, "kind": "lamp", "at": {"x": 1, "y": 0, "sigma_m": 0.1}},
                    {"id": CHAIR, "kind": "chair", "at": {"x": 40, "y": 0, "sigma_m": 0.1}},
                    {"id": "spill-5e6f", "kind": "spill", "in": KITCHEN}])
    for step in range(3):
        world.run(T0 + (step + 1) * MINUTE, region=KITCHEN, not_seen=[{"id": "spill-5e6f"}])
    _, data = ask(beliefs(world, T0 + 10 * MINUTE), brief=True)
    assert [item["id"] for item in data["around"]] == [KEYS, MUG, LAMP]          # the kitchen's contents first; the lamp is near, the chair is not


def test_recheck_puts_open_conflicts_first_then_unsure_things_seen_at_least_twice():
    world = World()
    for step in range(10):
        world.see(T0 + step * MINUTE, DOOR, "door", 0.0, dynamics="fixed")
    world.see(T0 + 10 * MINUTE, DOOR, None, 0.5, dynamics="fixed")
    world.see(T0, MUG, "mug", 5.0)
    world.see(T0 + MINUTE, MUG, None, 5.0)
    world.miss(T0 + 2 * MINUTE, MUG)
    world.see(T0, KEYS, "keys", 6.0)                                        # seen once: not rechecked
    world.miss(T0 + 2 * MINUTE, KEYS)
    text, data = ask(beliefs(world, T0 + 11 * MINUTE), brief=True)
    assert [item["id"] for item in data["recheck"]] == [DOOR, MUG]
    assert "Recheck: door-3f2a (position outlier at 08:10:00); mug-1a2b (absent once, present 0.78)" in text


# --- the agent itself ------------------------------------------------------------------------------------------------------------------

def test_self_says_where_you_are_how_far_you_went_and_the_last_regions():
    world = World()
    world.name(KITCHEN, "kitchen")
    world.name(HALL, "hall")
    world.run(T0, pose={"x": 0, "y": 0, "yaw_deg": 0}, region=HALL)
    world.run(T0 + 10 * MINUTE, pose={"x": 3, "y": 4, "yaw_deg": 90, "sigma_m": 0.2}, region=KITCHEN)
    world.run(T0 + 20 * MINUTE, region=KITCHEN)
    text, data = ask(beliefs(world, T0 + 30 * MINUTE), self=True)
    assert text.splitlines() == ["You were at map (3.00, 4.00) yaw 90 20 min ago, in kitchen-4c1d since 08:10:00.", "Travelled 5.0 m in map.",
                                 "Regions: hall-77c1 (08:00:00-08:10:00), kitchen-4c1d (08:10:00-now).",
                                 "Track (3 of 3 points, oldest first): 08:00:00 (0.0, 0.0) yaw 0; 08:00:00 (0.0, 0.0) yaw 0; 08:10:00 (3.0, 4.0) yaw 90."]
    assert len(data["track"]) == 3
    assert data["pose"]["sigma_m"] == 0.2 and data["distance_m"] == {"map": 5.0} and data["region"] == KITCHEN
    assert data["pose"]["yaw_deg"] == 90.0 and "heading_deg" not in data["pose"], "a pose is written yaw_deg, so it is read back as yaw_deg"
    assert data["items"] == [{"space": HALL, "from": "2026-03-02T08:00:00Z", "to": "2026-03-02T08:10:00Z"},
                             {"space": KITCHEN, "from": "2026-03-02T08:10:00Z", "to": None}]


def test_the_track_has_at_most_fifty_points_and_always_the_latest():
    world = World()
    for step in range(137):
        world.pose(T0 + step * 10, float(step), 0.0)
    data = ask(beliefs(world, T0 + DAY), self=True)[1]
    assert len(data["track"]) <= 50 and data["track"][-1]["x"] == 136.0 and data["track"][0]["x"] == 0.0
    assert data["distance_m"] == {"map": 136.0}


def driven(count: int = 137) -> World:
    world = World()
    for step in range(count):
        world.pose(T0 + step * 10, float(step), 0.0)
    return world


@pytest.mark.parametrize("limit, xs", [
    (15, [*range(0, 131, 10), 136]),             # every 10th of 137 poses is 14 points, so the latest is the fifteenth
    (None, [*range(0, 113, 14), 136]),           # the default limit 10: every 14th is 10 points, the latest takes the tenth's place
    (1, [136]),
])
def test_self_lists_the_driven_path_in_its_text_at_most_limit_points_evenly_with_the_latest_oldest_first(limit, xs):
    text = ask(beliefs(driven(), T0 + DAY), self=True, **({"limit": limit} if limit else {}))[0]
    line = next(line for line in text.splitlines() if line.startswith("Track ("))
    points = re.findall(r"(\d\d:\d\d:\d\d) \(([-\d.]+), ([-\d.]+)\) yaw (\d+)", line)
    assert [float(x) for _, x, _, _ in points] == [float(x) for x in xs] and all((y, yaw) == ("0.0", "0") for _, _, y, yaw in points)
    assert line.startswith(f"Track ({len(xs)} of 137 points, oldest first)")
    assert [at for at, *_ in points] == [f"08:{x * 10 // 60:02d}:{x * 10 % 60:02d}" for x in xs]        # a pose every 10 s from 08:00:00


def test_the_track_header_counts_the_points_it_lists_not_the_limit():
    """51 poses and a limit of 50: every second pose is 26 points, the latest (the 51st) among them."""
    line = next(line for line in ask(beliefs(driven(51), T0 + DAY), self=True, limit=50)[0].splitlines() if line.startswith("Track ("))
    assert line.startswith("Track (26 of 51 points, oldest first)") and len(re.findall(r"\) yaw 0", line)) == 26


def test_self_with_a_short_path_lists_it_whole():
    assert "Track (3 of 3 points, oldest first): 2026-03-02 08:00:00 (0.0, 0.0) yaw 0; " in ask(beliefs(driven(3), T0 + DAY), self=True)[0]


def test_self_with_nothing_remembered_asks_for_a_pose_or_region():
    text, data = ask(beliefs(World(), NOW), self=True)
    assert "not said where you are" in text and data["items"] == [] and data["pose"] is None


def test_regions_listed_are_the_last_limit_with_the_rest_counted():
    world = World()
    for step, room in enumerate((KITCHEN, HALL, GARAGE, KITCHEN)):
        world.name(room, room.split("-")[0]) if step < 3 else None
        world.run(T0 + step * MINUTE, region=room)
    data = ask(beliefs(world, NOW), self=True, limit=2)[1]
    assert [r["space"] for r in data["items"]] == [GARAGE, KITCHEN] and data["more"] == 2


# --- stale and coverage with filters -------------------------------------------------------------------------------------------------------

def test_stale_and_coverage_can_be_narrowed_to_a_space_a_circle_or_words():
    world = house()
    world.run(T0 + 4 * MINUTE, not_seen=[{"in": KITCHEN, "kinds": ["cat"]}])
    b = beliefs(world, T0 + 5 * HOUR)
    assert ids(ask(b, stale="1h", **{"in": "kitchen"})[1]) == [MUG, MUG_2, KITCHEN]
    assert set(ids(ask(b, stale="1h", near={"x": 20.0, "y": 0.0}, radius_m=1.0)[1])) == {CHAIR}
    assert set(ids(ask(b, stale="1h", what="chair")[1])) == {CHAIR}
    assert ids(ask(b, coverage=True, **{"in": "kitchen"})[1]) == [KITCHEN] and ids(ask(b, coverage=True)[1]) == [KITCHEN, GARAGE]


# --- what remember adds to its reply ------------------------------------------------------------------------------------------------------------

def test_a_look_can_make_a_thing_gone_that_the_run_did_not_list():
    world = house()
    for step in range(3):
        run = world.run(T0 + (10 + step) * MINUTE, not_seen=[{"in": KITCHEN, "kinds": ["mug"]}])
    text, data = remembered.remembered(beliefs(world, T0 + HOUR), Remembered(look=run, run=run, time="2026-01-01T00:00:00.000000Z", recorded_at=""))
    assert {c["thing"] for c in data["changes"]} == {MUG, MUG_2} and "gone (present 0.1" in text


def test_replies_are_bounded_for_a_record_of_a_whole_world():
    b = beliefs(synthetic_world(), T0 + 160 * 300)
    for question in ({"stale": "1m", "limit": 50}, {"what": "o", "limit": 50}, {"changes_since": T0, "limit": 50}):
        text, _ = questions.answer(b, question)
        assert len(text) <= contract.TEXT_MAX
