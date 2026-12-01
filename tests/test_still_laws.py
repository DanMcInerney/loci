"""The laws of `still` and of the brief's note (PAY-PER-CHANGE.md §3-§4), reached through the kit. A still says a stretch of looks matched
the agent's memory. The looks restart the decay of what stays put in their views, and change nothing else. Expected numbers are worked
by hand from PAY-PER-CHANGE: a movable thing decays with tau 24 h from .95, a state with tau 1 h."""
from __future__ import annotations

import math

import pytest
from beliefs_kit import HOUR, MINUTE, T0, World, ask, beliefs, detail

MUG, KITCHEN = "mug-1a2b", "kitchen-4c1d"
SETUP = {"sensors": {"camera": {"hfov_deg": 90}}}
HERE = {"x": 0.0, "y": 0.0, "yaw_deg": 0.0}
FRAME = [{"evidence": "e-0123456789abcdef", "name": "k.jpg", "sensor": "camera"}]       # a look has a view of each sensor with a file in it
STILL = "loci.still"


def seen_at(world: World, hours: float, setup=None, pose=HERE, dynamics: str = "movable", at: dict | None = None, **item) -> str:
    return world.run(T0 + hours * HOUR, setup=setup, pose=pose, files=FRAME,
                     seen=[{"id": MUG, "kind": "mug", "dynamics": dynamics, "at": {"x": 3.0, "y": 0.0, "sigma_m": 0.1, **(at or {})}, **item}])


def watched(setup=SETUP, dynamics: str = "movable", at: dict | None = None, **item) -> World:
    """The robot at the origin facing +x, and a thing seen once at T0, 3 m ahead unless `at` says otherwise."""
    world = World()
    seen_at(world, 0.0, setup, dynamics=dynamics, at=at, **item)
    return world


def look(world: World, hours: float, pose=HERE, **fields) -> str:
    return world.run(T0 + hours * HOUR, pose=pose, files=FRAME, **fields)


def read(world: World, hours: float, ref: str = MUG, **options) -> dict:
    return detail(beliefs(world, T0 + hours * HOUR, **options), ref)


def stilled(world: World, hours: float = 6.0, within_m: float = 100.0, **fields) -> World:
    """`world` with one more look at `hours` and a still on it."""
    world.still(look(world, hours, **fields), within_m=within_m)
    return world


def never_stilled(world: World) -> World:
    return world.without(lambda claim: claim.attribute == STILL)


# --- presence --------------------------------------------------------------------------------------------------------------------

def test_a_still_restarts_the_decay_at_the_level_the_last_event_left():
    world = stilled(watched())
    assert read(world, 10.0)["p_present"] == pytest.approx(0.95 * math.exp(-4 / 24), abs=1e-3)
    assert read(never_stilled(world), 10.0)["p_present"] == pytest.approx(0.95 * math.exp(-10 / 24), abs=1e-3)


def test_a_still_never_raises_presence_above_what_the_last_absence_left():
    world = watched()
    world.miss(T0 + HOUR, MUG)
    left = read(world, 1.0)["p_present"]
    assert left < 0.95 * math.exp(-1 / 24), "the absence cut it"
    stilled(world, 2.0)
    assert read(world, 2.0)["p_present"] == pytest.approx(left, abs=1e-3)


def test_what_memory_no_longer_believes_is_not_restarted_and_stays_gone():
    world = watched(state="open")
    for step in range(1, 4):
        world.miss(T0 + step * MINUTE, MUG)
    assert read(world, 1.0)["p_present"] < 0.2, "three absences from .95 end under P_GONE"
    assert read(world, 1.0)["state"]["p_still"] < 0.5, "and nothing has checked its state since"
    assert read(stilled(world, 2.0), 3.0) == read(never_stilled(world), 3.0)


def test_what_had_decayed_out_of_belief_by_the_look_is_not_restarted():
    world = stilled(watched(), 40.0)                                        # .95 exp(-40/24) = .18, under P_GONE
    assert read(world, 41.0) == read(never_stilled(world), 41.0)


def test_each_look_of_a_stretch_restarts_the_clock_and_the_last_one_counts():
    world = watched()
    world.still(*(look(world, hours) for hours in (2.0, 4.0, 6.0)))
    assert read(world, 7.0)["p_present"] == pytest.approx(0.95 * math.exp(-1 / 24), abs=1e-3)


def test_a_still_teaches_no_persistence_a_stay_ends_at_the_last_sighting():
    world = stilled(watched(), 20.0)
    for hours in (21.0, 22.0, 23.0):
        world.miss(T0 + hours * HOUR, MUG)
    assert "lasts 12 h" in ask(beliefs(world, T0 + 30 * HOUR), id=MUG)[0], "(the 24 h prior + no stay) / (1 + one gone)"


def test_a_fixed_thing_is_vouched_for_though_it_does_not_decay():
    world = stilled(watched(dynamics="fixed"))
    assert read(world, 8.0)["p_present"] == pytest.approx(0.95, abs=1e-3) and "still_at" in read(world, 8.0)


def test_a_still_written_late_about_an_old_look_takes_its_place_in_time():
    world = watched()
    old = look(world, 6.0)
    seen_at(world, 8.0)
    world.still(old)
    held, without = read(world, 10.0), read(never_stilled(world), 10.0)
    assert "T14:00:00" in held["still_at"] and held["p_present"] == without["p_present"], "the later sighting rules"


# --- what a look holds --------------------------------------------------------------------------------------------------------------

def _behind() -> World:
    return stilled(watched(at={"x": -3.0}))


def _beyond_within_m() -> World:
    return stilled(watched(at={"x": 9.0}), within_m=5.0)


def _beyond_the_sensors_range() -> World:
    return stilled(watched({"sensors": {"camera": {"hfov_deg": 90, "range_m": 4.0}}}, at={"x": 3.0 + 3.0}))


def _mobile() -> World:
    return stilled(watched(dynamics="mobile"))


def _transient() -> World:
    return stilled(watched(dynamics="transient"), 0.5)                      # still believed then: .95 exp(-.5) = .58


def _named_at_that_look() -> World:
    world = watched()
    world.still(seen_at(world, 6.0, state="dented"))
    return world


def _absent_at_that_look() -> World:
    world = watched()
    world.still(look(world, 6.0, not_seen=[{"id": MUG}]))
    return world


def _first_seen_after_that_look() -> World:
    world = World()
    early = world.run(T0, setup=SETUP, pose=HERE, files=FRAME)
    seen_at(world, 1.0)
    world.still(early)
    return world


def _look_with_no_pose() -> World:
    world = watched()
    world.still(world.run(T0 + 6 * HOUR, note="no pose here", files=FRAME))
    return world


def _look_with_no_file_of_the_sensor() -> World:
    world = watched()
    world.still(world.run(T0 + 6 * HOUR, pose=HERE, note="no frame here"))
    return world


def _look_in_another_frame() -> World:
    return stilled(watched(), pose={**HERE, "frame": "rover"})


def _moved_beyond_within_m_since_first_seen() -> World:
    world = watched()
    seen_at(world, 1.0, at={"x": 9.0})
    return stilled(world, within_m=5.0)


def _beyond_within_m_upwards() -> World:
    """3 m ahead and 5 m up: near enough on the ground, 5.8 m away. A stated range does not widen `within_m`."""
    return stilled(watched({"sensors": {"camera": {"hfov_deg": 90, "vfov_deg": 150, "range_m": 100.0}}}, at={"z": 5.0}), within_m=4.0)


def _height_out_of_view() -> World:
    return stilled(watched({"sensors": {"camera": {"hfov_deg": 90, "vfov_deg": 30}}}, at={"z": 5.0}))


@pytest.mark.parametrize("build", [_behind, _beyond_within_m, _beyond_the_sensors_range, _mobile, _transient, _named_at_that_look,
                                   _absent_at_that_look, _first_seen_after_that_look, _look_with_no_pose, _look_with_no_file_of_the_sensor, _look_in_another_frame,
                                   _moved_beyond_within_m_since_first_seen, _beyond_within_m_upwards, _height_out_of_view], ids=lambda build: build.__name__.strip("_"))
def test_a_look_that_does_not_hold_a_thing_leaves_it_exactly_as_if_never_stilled(build):
    world = build()
    assert [claim for claim in world.claims if claim.attribute == STILL], "the scenario wrote its still"
    assert read(world, 10.0) == read(never_stilled(world), 10.0)
    assert "still_at" not in read(world, 10.0)


@pytest.mark.parametrize("build", [lambda: stilled(watched(at={"x": 9.0}), within_m=10.0),
                                   lambda: stilled(watched({"sensors": {"camera": {"hfov_deg": 90, "range_m": 4.0}}})),
                                   lambda: stilled(watched({"sensors": {"camera": {"hfov_deg": 90, "vfov_deg": 30}}}, at={"z": 0.5})),
                                   lambda: _at_the_sensors_height(), lambda: _moved_only_after_that_look()],
                         ids=["inside_within_m", "inside_range", "height_in_view", "no_height_at_the_sensors", "moved_only_after"])
def test_the_near_side_of_each_limit_holds_the_thing(build):
    assert "still_at" in read(build(), 10.0)


def _moved_only_after_that_look() -> World:
    """What counts is where the thing was just before the look."""
    world = watched()
    early = look(world, 6.0)
    seen_at(world, 8.0, at={"x": 9.0})
    world.still(early, within_m=5.0)
    return world


def _at_the_sensors_height() -> World:
    """A thing with no stated height is tried on the floor and at the sensor's own height: from 2 m up, the floor 3 m ahead is below a
    30 degree view, the sensor's height is not."""
    pose = {**HERE, "z": 2.0}
    world = World()
    seen_at(world, 0.0, {"sensors": {"camera": {"hfov_deg": 90, "vfov_deg": 30}}}, pose=pose)
    return stilled(world, pose=pose)


def test_a_space_is_not_vouched_for():
    world = World()
    world.run(T0, setup=SETUP, pose=HERE, files=FRAME,
              seen=[{"id": KITCHEN, "kind": "kitchen", "dynamics": "fixed", "at": {"x": 3.0, "y": 0.0, "sigma_m": 0.1}}, {"id": MUG, "kind": "mug", "in": KITCHEN}])
    assert "still_at" not in read(stilled(world), 10.0, KITCHEN)


def test_the_later_still_on_a_look_replaces_the_earlier_one():
    narrowed = watched()
    last = look(narrowed, 6.0)
    narrowed.still(last, within_m=100.0)
    narrowed.still(last, within_m=1.0)
    assert "still_at" not in read(narrowed, 10.0)
    widened = watched()
    last = look(widened, 6.0)
    widened.still(last, within_m=1.0)
    widened.still(last, within_m=100.0)
    assert "still_at" in read(widened, 10.0)


# --- what a still does not change --------------------------------------------------------------------------------------------------

def test_a_still_leaves_the_last_sighting_the_place_and_its_doubt():
    world = stilled(watched())
    with_still, without = read(world, 10.0), read(never_stilled(world), 10.0)
    assert with_still["still_at"] != with_still["last_seen"] and "T14:00:00" in with_still["still_at"]
    assert with_still["last_seen"] == without["last_seen"] and with_still["seen"] == without["seen"] == 1
    assert with_still["position"] == without["position"]


def test_withdrawing_the_stills_is_as_if_they_were_never_said():
    world = stilled(watched(state="open"))
    never = watched(state="open")
    look(never, 6.0)
    assert read(never_stilled(world), 10.0) == read(never, 10.0)


def test_an_as_of_before_the_still_does_not_know_it():
    world = stilled(watched())
    assert read(world, 3.0, cut=True) == read(never_stilled(world), 3.0, cut=True)


# --- state and staleness ----------------------------------------------------------------------------------------------------------

def test_a_still_before_a_change_of_state_says_when_the_old_state_was_last_checked():
    world = stilled(watched(state="open"), 2.0)
    seen_at(world, 3.0, state="closed")
    assert "checked 60 min ago" in ask(beliefs(world, T0 + 4 * HOUR), changes_since=T0)[0]


def test_a_still_says_the_state_lasted_without_teaching_how_long_states_last():
    world = stilled(watched(state="open"))
    state = read(world, 7.0)["state"]
    assert state["value"] == "open" and "T14:00:00" in state["checked"] and "T08:00:00" in state["since"]
    assert state["p_still"] == pytest.approx(math.exp(-1.0), abs=1e-2), "checked an hour ago, and the tau is still an hour"


def test_recall_stale_counts_a_still_as_a_check():
    world = stilled(watched())
    assert [item["id"] for item in ask(beliefs(world, T0 + 6.5 * HOUR), stale="1h")[1]["items"]] == []
    assert [item["id"] for item in ask(beliefs(never_stilled(world), T0 + 6.5 * HOUR), stale="1h")[1]["items"]] == [MUG]


# --- the brief's note ------------------------------------------------------------------------------------------------------------

def test_the_brief_quotes_the_note_written_last_whichever_look_it_cites():
    world = World()
    first = world.run(T0, note="the first look's note")
    world.run(T0 + HOUR, note="written earlier about a later look")
    world.again(first, note="goal: the blue door. plan: try the hall")
    text, data = ask(beliefs(world, T0 + 2 * HOUR), brief=True)
    assert data["note"]["text"] == "goal: the blue door. plan: try the hall" and "goal: the blue door" in text


def test_the_brief_quotes_six_hundred_characters_of_the_note():
    world = World()
    world.run(T0, note="n" * 600 + "CUT")
    text, data = ask(beliefs(world, T0 + HOUR), brief=True)
    assert "n" * 600 in text and "CUT" not in text and data["note"]["text"].endswith("CUT")
