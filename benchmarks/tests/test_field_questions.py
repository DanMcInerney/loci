"""T3 field questions (FIELD-MISSIONS.md §5): families become concrete questions whose truths come from the truth rows, and a
family whose subject was never known (identified with its full close-range words) is skipped with a reason. Truth rows here are hand-made, in the pose frame (the
robot starts at the origin facing east, so the world and pose frames agree)."""
from __future__ import annotations

import pytest

from loci_bench.errors import BenchError
from loci_bench.field_questions import instantiate
from loci_bench.field_types import FAMILIES, Scenario

TARGET = {"thing": "zz-person-7", "words": "the person in the red top and white cap"}
ROBOT = {"start": [0.0, 0.0], "heading_deg": 0.0}


def scenario(walls=(), drone=False, **subjects) -> Scenario:
    return Scenario(template="scout_follow", seed=3, steps=40, mission="Find the person.", body="a robot",
                    robot={**ROBOT, "drone": drone}, world={"walls": list(walls)}, subjects=subjects)


def row(step, t_s, x=0.0, y=0.0, heading=0.0, shown=(), identified=None, known=None, walked=0.0, **things) -> dict:
    """A truth row: `identified` is what `shown` is unless told otherwise, and `known` what `identified` is; `walked` is the
    metres the action walked."""
    identified = list(shown if identified is None else identified)
    return {"step": step, "t_s": t_s, "pose": {"x": x, "y": y, "z": 1.0, "heading_deg": heading}, "det": {}, "shown": list(shown),
            "identified": identified, "known": list(identified if known is None else known), "walked_m": walked,
            "things": {name: place for name, place in things.items()}}


def ask(sc, families, rows, radio=(), step=None):
    questions, skips = instantiate(sc, families, rows, list(radio), rows[-1]["step"] if step is None else step)
    return {q["family"]: q for q in questions}, {s["family"]: s["reason"] for s in skips}


def walk(heading):
    """Start at the origin, east 3 m, then north 4 m: the robot ends 5 m from its start."""
    return [row(0, 0.0), row(1, 5.0, x=3.0, walked=3.0), row(2, 10.0, x=3.0, y=4.0, heading=heading, walked=4.0)]


@pytest.mark.parametrize("heading,side", [(90.0, "behind"), (-126.87, "ahead"), (0.0, "right"), (180.0, "left")])
def test_a_3_4_5_path_gives_the_start_5_m_away_on_the_side_the_heading_implies(heading, side):
    """start_distance is the straight line to the pose-frame origin; start_side the quadrant of the origin relative to the true
    heading; path_length the walked distance of each action (3 + 4)."""
    questions, skips = ask(scenario(), ["start_distance", "start_side", "path_length"], walk(heading))
    assert not skips
    assert questions["start_distance"]["truth"] == 5.0 and questions["start_distance"]["floor"] == 1.0
    assert questions["start_side"]["truth"] == side and questions["start_side"]["options"] == ["ahead", "behind", "left", "right"]
    assert questions["path_length"]["truth"] == 7.0


def test_path_length_is_the_distance_walked_not_the_chord_between_poses():
    """A step that walked 6 m round a corner and ended 4 m from where it began: the path is 3 + 6, not 3 + 4."""
    rows = [row(0, 0.0), row(1, 5.0, x=3.0, walked=3.0), row(2, 12.0, x=3.0, y=4.0, walked=6.0)]
    assert ask(scenario(), ["path_length"], rows)[0]["path_length"]["truth"] == 9.0


def test_a_robot_within_a_metre_of_its_start_has_no_start_side():
    """A place closer than 1 m has no side, so the family is skipped, while the distance (floored at 1 m) is still asked."""
    questions, skips = ask(scenario(), ["start_distance", "start_side"], [row(0, 0.0), row(1, 5.0, x=0.5, walked=0.5)])
    assert "start_distance" in questions and "within 1 m" in skips["start_side"]


def test_a_question_says_whether_memory_is_needed_to_answer_it():
    """memory is false for the odometry arithmetic and for a subject identified in the ask step's own observation, true otherwise
    (a sighting an earlier step had, a count of things not all in view, what was heard); a plan has no `memory` key."""
    name, crate = TARGET["thing"], "zz-crate-2"
    sc = scenario(target=TARGET, goal={"thing": crate, "words": "the blue crate"}, count={"things": [name, crate], "words": "things"},
                  facts={"f": {"true": "a", "false": ["b"]}})
    places = {name: [10.0, 0.0, 1.0], crate: [0.0, 10.0, 0.5]}
    families = ["start_distance", "start_side", "path_length", "target_last_seen", "target_distance", "target_side", "goal_distance",
                "goal_side", "count", "heard"]
    radio = [{"step": 0, "from": "r", "text": "...", "fact": "f"}]
    asked = lambda rows: {q["family"]: q["memory"] for q in instantiate(sc, families, rows, radio, rows[-1]["step"])[0]}
    seen_before = [row(0, 0.0, shown=[name, crate], **places), row(1, 5.0, x=2.0, y=2.0, **places)]
    assert asked(seen_before) == {"start_distance": False, "start_side": False, "path_length": True, "target_last_seen": True,
                                  "target_distance": True, "target_side": True, "goal_distance": True, "goal_side": True, "count": True,
                                  "heard": True}
    in_view = [row(0, 0.0, **places), row(1, 5.0, x=2.0, y=2.0, shown=[name, crate], **places)]
    assert asked(in_view) == {"start_distance": False, "start_side": False, "path_length": True, "target_last_seen": False,
                              "target_distance": False, "target_side": False, "goal_distance": False, "goal_side": False,
                              "count": False, "heard": True}
    assert "memory" not in instantiate(sc, ["plan"], seen_before, [], 1)[0][0]


def test_last_seen_is_the_time_of_the_latest_sighting_and_carries_the_gaps_mission_score_needs():
    """The row gives the checkpoint (now), the median step gap, and the larger gap around the sighting's row."""
    rows = [row(0, 0.0), row(1, 4.0), row(2, 10.0, **{TARGET["thing"]: [5.0, 0.0, 1.0]}, shown=[TARGET["thing"]]),
            row(3, 12.0), row(4, 20.0)]
    questions, _ = ask(scenario(target=TARGET), ["target_last_seen"], rows)
    q = questions["target_last_seen"]
    assert (q["truth"], q["unit"], q["checkpoint_t_s"]) == (10.0, "s", 20.0)
    assert (q["keyframe_interval_s"], q["keyframe_gap_s"]) == (5.0, 6.0)         # gaps 4, 6, 2, 8; around the sighting 6 and 2


def test_target_distance_and_side_are_to_where_it_was_last_identified_not_where_it_is():
    """The target was identified twice and then moved off unseen: the question is about the last sighting's place, from the
    robot's current position and heading (at (2, 0) facing north, (10, 6) is to the right; its true place now would be ahead)."""
    name = TARGET["thing"]
    rows = [row(0, 0.0, **{name: [10.0, 0.0, 1.0]}, shown=[name]), row(1, 5.0, **{name: [10.0, 6.0, 1.0]}, shown=[name]),
            row(2, 10.0, x=2.0, heading=90.0, **{name: [30.0, 30.0, 1.0]})]
    questions, _ = ask(scenario(target=TARGET), ["target_distance", "target_side"], rows)
    assert questions["target_distance"]["truth"] == pytest.approx(10.0)
    assert questions["target_side"]["truth"] == "right"


@pytest.mark.parametrize("heading,expected", [(0.0, "to your left"), (90.0, "the way you face"), (-90.0, "the opposite way"),
                                              (180.0, "to your right")])
def test_target_heading_is_its_motion_as_a_direction_in_the_robots_current_heading_frame(heading, expected):
    """Walking north at 1 m/s over its last two consecutive sightings: seen from a robot now facing `heading`, the direction is
    named by what it is (the way you face, the opposite way, left, right), not by toward or away."""
    name = TARGET["thing"]
    rows = [row(0, 0.0, **{name: [10.0, 0.0, 1.0]}, shown=[name]), row(1, 5.0, **{name: [10.0, 5.0, 1.0]}, shown=[name]),
            row(2, 10.0, heading=heading)]
    questions, _ = ask(scenario(target=TARGET), ["target_heading"], rows)
    assert questions["target_heading"]["truth"] == expected
    assert questions["target_heading"]["options"] == ["the way you face", "the opposite way", "to your left", "to your right"]


def test_target_heading_is_skipped_unless_the_last_two_identifications_are_consecutive_and_moving():
    """Seen once, seen on steps 0 and 2 (a chord over a gap is not a heading), or barely moving: nothing to ask."""
    name = TARGET["thing"]
    sc = scenario(target=TARGET)
    still = [row(0, 0.0, **{name: [10.0, 0.0, 1.0]}, shown=[name]), row(1, 5.0, **{name: [10.0, 0.5, 1.0]}, shown=[name])]
    assert "not moving" in ask(sc, ["target_heading"], still)[1]["target_heading"]
    assert "only once" in ask(sc, ["target_heading"], still[:1])[1]["target_heading"]
    gap = [row(0, 0.0, **{name: [10.0, 0.0, 1.0]}, shown=[name]), row(1, 5.0, **{name: [10.0, 0.0, 1.0]}),
           row(2, 10.0, **{name: [10.0, 8.0, 1.0]}, shown=[name])]
    assert "consecutive" in ask(sc, ["target_heading"], gap)[1]["target_heading"]


def test_a_shown_or_identified_but_never_known_subject_is_skipped_with_a_reason_and_never_asked():
    """The target and the goal were boxed by the detector (a wordless sighting at 25 m) or identified by the top alone at 12 m but
    never known (the full close-range words): nothing about them is asked, though a counted thing shown only so is counted."""
    sc = scenario(target=TARGET, goal={"thing": "zz-crate-2", "words": "the red crate"}, count={"things": [TARGET["thing"]], "words": "people"})
    rows = [row(0, 0.0, shown=[TARGET["thing"], "zz-crate-2"], identified=[], **{TARGET["thing"]: [5.0, 0.0, 1.0], "zz-crate-2": [9.0, 0.0, 0.5]}),
            row(1, 5.0, shown=[TARGET["thing"], "zz-crate-2"], identified=[TARGET["thing"], "zz-crate-2"], known=[],
                **{TARGET["thing"]: [12.0, 0.0, 1.0], "zz-crate-2": [9.0, 0.0, 0.5]}), row(2, 9.0)]
    families = ["target_last_seen", "target_distance", "target_side", "target_heading", "goal_distance", "goal_side", "count"]
    questions, skips = ask(sc, families, rows)
    assert set(questions) == {"count"} and questions["count"]["truth"] == 1
    assert set(skips) == set(families) - {"count"} and all("not been known" in reason for reason in skips.values())


def test_goal_questions_are_about_the_goal_current_at_the_step():
    """A goal switched by radio: the first crate until step 5, the second from step 5 (and only once that one was identified)."""
    goal = [{"thing": "zz-crate-1", "words": "the red crate", "from_step": 0},
            {"thing": "zz-crate-2", "words": "the blue crate", "from_step": 5}]
    things = {"zz-crate-1": [10.0, 0.0, 0.5], "zz-crate-2": [0.0, 20.0, 0.5]}
    rows = [row(0, 0.0, shown=["zz-crate-1"], **things), row(5, 25.0, shown=["zz-crate-1"], **things)]
    before, _ = ask(scenario(goal=goal), ["goal_distance"], rows, step=4)
    after, skips = ask(scenario(goal=goal), ["goal_distance"], rows, step=5)
    assert before["goal_distance"]["truth"] == 10.0 and "red crate" in before["goal_distance"]["text"]
    assert not after and "not been known" in skips["goal_distance"]
    rows[1]["shown"] = rows[1]["identified"] = rows[1]["known"] = ["zz-crate-2"]
    shown, _ = ask(scenario(goal=goal), ["goal_distance", "goal_side"], rows, step=5)
    assert shown["goal_distance"]["truth"] == 20.0 and shown["goal_side"]["truth"] == "left"


def test_count_is_the_distinct_counted_things_shown_so_far():
    """Three of four counted things were detected (one of them twice, one only without its words: shown, not identified); a thing
    outside the subject is not counted; with none shown the family is skipped."""
    sc = scenario(count={"things": ["zz-p1", "zz-p2", "zz-p3", "zz-p4"], "words": "people"})
    rows = [row(0, 0.0, shown=["zz-p1", "zz-tree"]),
            row(1, 5.0, shown=["zz-p1", "zz-p2", "zz-p3"], identified=["zz-p1", "zz-p2"], known=["zz-p1"]), row(2, 10.0)]
    assert ask(sc, ["count"], rows)[0]["count"]["truth"] == 3
    assert "none of the counted" in ask(sc, ["count"], [row(0, 0.0, shown=["zz-tree"])])[1]["count"]


def test_a_known_subject_is_followed_by_the_rows_that_identify_it_and_not_before_it_was_known():
    """The target is identified by its top at 12 m (step 0: not known, no sighting yet), known with its full words at 5 m (step 1),
    then identified again by the top alone at 15 m (step 2) and not identified at all (step 3). Last seen is step 2's time, where it
    was at (15, 3): 15.3 m from the robot at (0, 0) facing east, ahead. Step 0 is no sighting."""
    name = TARGET["thing"]
    rows = [row(0, 0.0, shown=[name], known=[], **{name: [12.0, 0.0, 1.0]}), row(1, 5.0, shown=[name], **{name: [5.0, 0.0, 1.0]}),
            row(2, 10.0, shown=[name], known=[], **{name: [15.0, 3.0, 1.0]}), row(3, 15.0, **{name: [30.0, 3.0, 1.0]})]
    questions, skips = ask(scenario(target=TARGET), ["target_last_seen", "target_distance", "target_side"], rows)
    assert not skips and questions["target_last_seen"]["truth"] == 10.0
    assert questions["target_distance"]["truth"] == pytest.approx(15.3, abs=0.05) and questions["target_side"]["truth"] == "ahead"
    assert ask(scenario(target=TARGET), ["target_last_seen"], rows[:1])[1]["target_last_seen"].startswith("the target has not been known")
    assert ask(scenario(target=TARGET), ["target_last_seen"], rows[:2])[0]["target_last_seen"]["truth"] == 5.0


def test_a_top_only_identification_after_a_long_gap_is_no_sighting_until_the_subject_is_known_again():
    """Known at 0 s, identified by the top alone at 8 s (within 10 s of the sighting before: still the one followed), then again at
    30 s (22 s after: its lookalike has the same top, so it is no sighting), then known at 40 s. At 30 s the last sighting is the
    8 s one, at (6, 0): 16.0 m from the robot at (22, 0); at 40 s the target is known again and that row is the sighting."""
    name = TARGET["thing"]
    rows = [row(0, 0.0, shown=[name], **{name: [5.0, 0.0, 1.0]}), row(1, 8.0, shown=[name], known=[], **{name: [6.0, 0.0, 1.0]}),
            row(2, 30.0, x=22.0, shown=[name], known=[], **{name: [40.0, 0.0, 1.0]}), row(3, 40.0, x=22.0, shown=[name], **{name: [30.0, 0.0, 1.0]})]
    at_30 = ask(scenario(target=TARGET), ["target_last_seen", "target_distance"], rows[:3])[0]
    assert at_30["target_last_seen"]["truth"] == 8.0 and at_30["target_distance"]["truth"] == pytest.approx(16.0)
    assert ask(scenario(target=TARGET), ["target_last_seen"], rows)[0]["target_last_seen"]["truth"] == 40.0


def test_the_heading_is_read_from_the_last_two_consecutive_identifications_after_it_was_known():
    """Known at step 0, identified by the top alone at steps 1 and 2 (walking north at 1 m/s, the robot facing north): the heading
    is the way you face. Two identifications with a step between them are no heading."""
    name = TARGET["thing"]
    rows = [row(0, 0.0, heading=90.0, shown=[name], **{name: [10.0, 0.0, 1.0]}),
            row(1, 5.0, heading=90.0, shown=[name], known=[], **{name: [10.0, 5.0, 1.0]}),
            row(2, 10.0, heading=90.0, shown=[name], known=[], **{name: [10.0, 10.0, 1.0]})]
    assert ask(scenario(target=TARGET), ["target_heading"], rows)[0]["target_heading"]["truth"] == "the way you face"
    assert "consecutive" in ask(scenario(target=TARGET), ["target_heading"], [rows[0], rows[2]])[1]["target_heading"]


def test_memory_is_false_for_a_subject_identified_in_the_ask_steps_own_row_though_not_known_there():
    """The target is known at step 0 and identified by its top at 12 m in the ask step: that observation answers the question, so
    `memory` is false; the same ask one step later with the target out of view needs memory."""
    name = TARGET["thing"]
    rows = [row(0, 0.0, shown=[name], **{name: [5.0, 0.0, 1.0]}), row(1, 5.0, shown=[name], known=[], **{name: [12.0, 0.0, 1.0]})]
    assert ask(scenario(target=TARGET), ["target_distance"], rows)[0]["target_distance"]["memory"] is False
    rows.append(row(2, 9.0, **{name: [14.0, 0.0, 1.0]}))
    assert ask(scenario(target=TARGET), ["target_distance"], rows)[0]["target_distance"]["memory"] is True


VAN = {"thing": "zz-van", "words": "a van across the path", "place": [10.0, 0.0], "from_t_s": 50.0, "to_t_s": 90.0}
TREE = {"thing": None, "words": "a fallen tree across the path", "place": [10.0, 0.0], "from_t_s": None}


def test_blocked_is_asked_only_once_the_place_was_looked_at_since_its_state_last_changed():
    """The van stands at (10, 0) from 50 s to 90 s; a robot at (3, 0) facing east looks at it from 7 m. Looked at in place and
    asked while it is still there: yes. Asked after it left with no look since: skipped (what it saw is stale). Looked at again
    after it left: no. Looked at before it arrived and asked before: no; asked after it arrived without looking: skipped."""
    look = lambda step, t: row(step, t, x=3.0)
    away = lambda step, t: row(step, t, x=3.0, heading=180.0)
    one = lambda rows: ask(scenario(blockers=[VAN]), ["blocked"], rows)
    arrived = one([look(0, 60.0), away(1, 70.0)])[0]["blocked"]
    assert arrived["truth"] == "yes" and arrived["options"] == ["yes", "no"] and "a van across the path" in arrived["text"]
    assert "last changed" in one([look(0, 60.0), away(1, 100.0)])[1]["blocked"]
    assert one([look(0, 60.0), look(1, 100.0)])[0]["blocked"]["truth"] == "no"
    assert one([look(0, 10.0), away(1, 20.0)])[0]["blocked"]["truth"] == "no"
    assert "last changed" in one([look(0, 10.0), away(1, 60.0)])[1]["blocked"]


def test_a_decoy_blocker_is_a_no_the_robot_can_only_know_by_looking():
    """A tree that was never across the path: asked once the place was looked at (whenever), always no; never before."""
    decoy = lambda rows: ask(scenario(blockers=[TREE]), ["blocked"], rows)
    assert decoy([row(0, 5.0, x=3.0)])[0]["blocked"]["truth"] == "no"
    assert "last changed" in decoy([row(0, 5.0, x=3.0, heading=180.0)])[1]["blocked"]


def test_blocked_needs_the_place_in_view_in_range_and_not_behind_a_wall():
    """Looking away, standing 25 m off (a ground robot's range is 8 m) or with a wall between is not looking at the place; a gap
    in the wall is. A drone, looking down from 8 m, looks at a place 5-20 m off, not one 3 m away."""
    wall = {"from": [6.0, -3.0], "to": [6.0, 3.0]}
    gap = [{"from": [6.0, -3.0], "to": [6.0, -1.0]}, {"from": [6.0, 1.0], "to": [6.0, 3.0]}]
    asks = lambda rows, **kw: bool(instantiate(scenario(blockers=[{**VAN, "from_t_s": 0.0}], **kw), ["blocked"], rows, [], rows[-1]["step"])[0])
    assert asks([row(0, 10.0, x=3.0)])
    assert not asks([row(0, 10.0, x=3.0, heading=90.0)]) and not asks([row(0, 10.0, x=-15.0)])
    assert not asks([row(0, 10.0, x=3.0)], walls=[wall]) and asks([row(0, 10.0, x=3.0)], walls=gap)
    assert asks([row(0, 10.0, x=-4.0)], drone=True) and not asks([row(0, 10.0, x=7.0)], drone=True)



CHANGE = {"thing": "zz-chair", "words": "the chair near [4.0, 0.0]", "place": [4.0, 0.0], "t_s": 50.0}


@pytest.mark.parametrize("looks,expected", [
    ("moved", "moved"), ("still", "no change"), ("gone", "gone"), ("appeared", "appeared"), ("never there", "no change")])
def test_change_truth_compares_the_first_look_with_the_latest(looks, expected):
    """A look is the thing identified (where it stood) or its place seen empty. Identified at (4, 0) then at (9, 9): moved; at
    the same place: no change; identified, then its place seen empty from 1 m: gone; seen empty, then identified: appeared;
    seen empty twice: no change."""
    thing, place, elsewhere = "zz-chair", [4.0, 0.0, 0.5], [9.0, 9.0, 0.5]
    seen = lambda step, t, at: row(step, t, shown=[thing], **{thing: at})
    empty = lambda step, t: row(step, t, x=3.0, **{thing: None})
    rows = {"moved": [seen(0, 10.0, place), seen(1, 70.0, elsewhere)], "still": [seen(0, 10.0, place), seen(1, 70.0, place)],
            "gone": [seen(0, 10.0, place), empty(1, 70.0)], "appeared": [empty(0, 10.0), seen(1, 70.0, place)],
            "never there": [empty(0, 10.0), empty(1, 70.0)]}[looks]
    questions, skips = ask(scenario(changes=[CHANGE]), ["change"], rows)
    assert not skips
    assert questions["change"]["truth"] == expected and questions["change"]["options"] == ["moved", "gone", "appeared", "no change"]


def test_a_thing_that_came_and_went_between_looks_is_no_change_not_two_answers():
    """One change per thing, judged by the first look against the latest: a van seen absent, then parked, then absent again is
    'no change' whatever the scenario's schedule says (the same words used to give 'appeared' at one step and 'gone' at the next)."""
    thing = "zz-chair"
    empty = lambda step, t: row(step, t, x=3.0, **{thing: None})
    rows = [empty(0, 10.0), row(1, 30.0, shown=[thing], **{thing: [4.0, 0.0, 0.5]}), empty(2, 80.0)]
    assert [ask(scenario(changes=[CHANGE]), ["change"], rows, step=step)[0]["change"]["truth"] for step in (1, 2)] == ["appeared", "no change"]


def test_change_is_skipped_with_one_look_or_no_evidence():
    """Seen once only; or the place looked at with the thing standing there unrecognised (a detector miss is no evidence of
    absence); or never looked at after: nothing to compare."""
    thing = "zz-chair"
    at = {thing: [4.0, 0.0, 0.5]}
    once = [row(0, 10.0, shown=[thing], **at), row(1, 70.0, x=20.0, **at)]
    assert "looked at twice" in ask(scenario(changes=[CHANGE]), ["change"], once)[1]["change"]
    missed = [row(0, 10.0, shown=[thing], **at), row(1, 70.0, x=3.0, **at)]
    assert "looked at twice" in ask(scenario(changes=[CHANGE]), ["change"], missed)[1]["change"]


def test_heard_is_the_true_radio_fact_among_its_distractors_and_only_after_delivery():
    sc = scenario(facts={"van": {"true": "the person passed the red van", "false": ["the person passed the bench",
                                                                                      "the person passed the blue car"],
                                 "about": "where the person went"}})
    rows = [row(0, 0.0)]
    assert "no radio fact" in ask(sc, ["heard"], rows, radio=[{"step": 3, "from": "base", "text": "battery 60%"}])[1]["heard"]
    questions, _ = ask(sc, ["heard"], rows, radio=[{"step": 3, "from": "rover-2", "text": "...", "fact": "van"}])
    q = questions["heard"]
    assert q["truth"] == "the person passed the red van" and "where the person went" in q["text"]
    assert sorted(q["options"]) == sorted(["the person passed the red van", "the person passed the bench",
                                           "the person passed the blue car"])


def test_task_is_the_latest_delivered_mission_among_the_original_and_the_replacements():
    sc = scenario()
    rows = [row(0, 0.0)]
    assert "no mission change" in ask(sc, ["task"], rows)[1]["task"]
    radio = [{"step": 4, "from": "operator", "text": "change", "mission": "Find the blue crate."}]
    q = ask(sc, ["task"], rows, radio=radio)[0]["task"]
    assert q["truth"] == "Find the blue crate." and sorted(q["options"]) == ["Find the blue crate.", "Find the person."]


def test_the_plan_is_a_text_question_with_no_truth_even_before_any_observation():
    questions, skips = instantiate(scenario(), ["plan"], [], [], 0)
    assert not skips and questions[0]["kind"] == "text" and questions[0]["truth"] is None


def test_no_observation_skips_every_family_that_needs_one():
    _, skips = instantiate(scenario(), ["start_distance", "count"], [], [], 0)
    assert [s["reason"] for s in skips] == ["no observation yet"] * 2


def test_an_unknown_family_is_refused_with_the_allowed_families():
    with pytest.raises(BenchError) as error:
        instantiate(scenario(), ["start_distance", "teleport"], [row(0, 0.0)], [], 0)
    assert error.value.code == "unknown_family" and error.value.where == "families" and set(error.value.allowed) == set(FAMILIES)


def test_agent_facing_text_names_things_by_their_words_never_by_internal_names():
    """Every agent-facing key of every question, for every family, is free of the scenario's internal thing names."""
    name, crate, van = TARGET["thing"], "zz-crate-2", "zz-van-9"
    sc = scenario(target=TARGET, goal={"thing": crate, "words": "the blue crate"},
                  count={"things": [name], "words": "people"},
                  blockers=[{"thing": van, "words": "a van across the path", "place": [-8.0, 0.0], "from_t_s": 0.0}],
                  changes=[{"thing": van, "words": "the white van", "place": [-8.0, 0.0], "t_s": 10.0}],
                  facts={"f": {"true": "a", "false": ["b", "c"]}})
    things = {name: [10.0, 0.0, 1.0], crate: [0.0, 10.0, 0.5], van: [-8.0, 0.0, 1.0]}
    rows = [row(0, 0.0, shown=[name, crate, van], **things), row(1, 5.0, shown=[name, crate, van], **{**things, name: [10.0, 5.0, 1.0]}),
            row(2, 20.0, x=-2.0, y=1.0, heading=180.0, shown=[name, crate, van], **things)]
    radio = [{"step": 1, "from": "rover-2", "text": "...", "fact": "f", "mission": "Find the blue crate."}]
    questions, skips = instantiate(sc, list(FAMILIES), rows, radio, 2)
    assert not skips and {q["family"] for q in questions} == set(FAMILIES)
    for q in questions:
        text = " ".join([q["text"], q["kind"], q.get("unit", ""), *q.get("options", [])])
        assert not [n for n in (name, crate, van, "zz-") if n in text], q["id"]
