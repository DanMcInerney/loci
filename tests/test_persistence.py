"""Persistence (BUILD-PLAN §2.3): presence from sightings, decay and absences; gone and reappeared; a persistence time learned from
the thing's own history; state with since; what counts as an absence. Expected numbers are worked by hand."""
from __future__ import annotations

import math

import pytest
from beliefs_kit import DAY, HOUR, MINUTE, T0, World, beliefs, detail

MUG, DOOR, SPILL, KEYS, PERSON = "mug-1a2b", "door-3f2a", "spill-5e6f", "keys-0b2c", "person-0aaa"
KITCHEN, GARAGE, PANTRY = "kitchen-4c1d", "garage-5e6f", "pantry-6a7b"


def present(world: World, ref: str, now: float) -> float | None:
    return detail(beliefs(world, now), ref)["p_present"]


def events(world: World, ref: str, now: float) -> list[dict]:
    return [e for e in detail(beliefs(world, now), ref)["events"] if e["event"] != "appeared"]


def door_missed(times: int) -> World:
    """A fixed door (no decay) seen once, then looked for `times` times, a minute apart."""
    world = World()
    world.see(T0, DOOR, "door", 1.0, dynamics="fixed")
    for step in range(times):
        world.miss(T0 + (step + 1) * MINUTE, DOOR)
    return world


# --- presence ------------------------------------------------------------------------------------------------------------------

def test_a_sighting_sets_presence_to_095_times_the_confidence_and_sightings_do_not_accumulate():
    world = World()
    world.see(T0, MUG, "mug", 1.0, confidence=0.5)
    assert present(world, MUG, T0) == pytest.approx(0.475, abs=1e-3)
    for step in range(1, 4):
        world.see(T0 + step, MUG, None, 1.0)
    assert present(world, MUG, T0 + 3) == pytest.approx(0.95, abs=1e-3)


def test_presence_decays_exponentially_with_the_dynamics_prior_for_a_thing_never_seen_to_move():
    """Movable prior 86 400 s: one hour on, 0.95 * exp(-1/24) = 0.9112. Transient prior 3 600 s: 0.95 * exp(-1) = 0.3495."""
    world = World()
    world.see(T0, MUG, "mug", 1.0)
    world.see(T0, SPILL, "spill", 2.0, dynamics="transient")
    assert present(world, MUG, T0 + HOUR) == pytest.approx(0.9112, abs=1e-3)
    assert present(world, SPILL, T0 + HOUR) == pytest.approx(0.3495, abs=1e-3)


def test_a_fixed_thing_does_not_decay_and_has_no_persistence_time():
    world = World()
    world.see(T0, DOOR, "door", 1.0, dynamics="fixed")
    data = detail(beliefs(world, T0 + 365 * DAY), DOOR)
    assert data["p_present"] == pytest.approx(0.95, abs=1e-3) and data["persistence_s"] is None


def test_each_absence_multiplies_the_odds_by_the_miss_chance():
    """odds(0.95) = 19; one miss 3.8 (0.7917); two 0.76 (0.4318); three 0.152 (0.1319)."""
    for misses, expected in ((1, 0.7917), (2, 0.4318), (3, 0.1319)):
        assert present(door_missed(misses), DOOR, T0 + 10 * MINUTE) == pytest.approx(expected, abs=1e-3)


def test_a_thing_is_gone_at_the_third_miss_and_not_before():
    """k_gone = 3: p stays above 0.2 after two misses, falls to 0.132 after the third; one `gone` event at that miss's time."""
    assert events(door_missed(2), DOOR, T0 + 10 * MINUTE) == []
    (gone,) = events(door_missed(3), DOOR, T0 + 10 * MINUTE)
    assert gone["event"] == "gone" and gone["time"] == "2026-03-02T08:03:00Z" and gone["p_present"] == pytest.approx(0.132, abs=1e-3)


def test_more_misses_after_gone_do_not_make_a_second_gone():
    assert len(events(door_missed(6), DOOR, T0 + HOUR)) == 1


def test_decay_alone_never_makes_a_thing_gone():
    """Not seen is not gone: a hundred days of silence leaves presence near zero and no gone event."""
    world = World()
    world.see(T0, MUG, "mug", 1.0)
    data = detail(beliefs(world, T0 + 100 * DAY), MUG)
    assert data["p_present"] < 1e-6 and [e["event"] for e in data["events"]] == ["appeared"]


def test_a_spill_unseen_for_hours_is_gone_at_the_first_look_that_misses_it():
    """The event fires even though decay had already taken presence below 0.2 (10 h at tau 1 h: 4e-5)."""
    world = World()
    world.see(T0, SPILL, "spill", 2.0, dynamics="transient")
    world.miss(T0 + 10 * HOUR, SPILL)
    (gone,) = events(world, SPILL, T0 + 11 * HOUR)
    assert gone["event"] == "gone" and gone["time"] == "2026-03-02T18:00:00Z"


def test_a_sighting_after_gone_is_a_reappearance_and_resets_presence():
    world = door_missed(3)
    world.see(T0 + 30 * MINUTE, DOOR, None, 1.0)
    assert [e["event"] for e in events(world, DOOR, T0 + HOUR)] == ["gone", "reappeared"]
    assert present(world, DOOR, T0 + HOUR) == pytest.approx(0.95, abs=1e-3)


def test_a_second_gone_needs_a_new_sighting():
    world = door_missed(3)
    world.see(T0 + 30 * MINUTE, DOOR, None, 1.0)
    for step in range(3):
        world.miss(T0 + (31 + step) * MINUTE, DOOR)
    assert [e["event"] for e in events(world, DOOR, T0 + HOUR)] == ["gone", "reappeared", "gone"]


def test_a_thing_never_sighted_has_no_presence():
    world = World()
    world.name(KITCHEN, "kitchen")
    data = detail(beliefs(world, T0), KITCHEN)
    assert data["p_present"] is None and data["seen"] == 0 and "last_seen" not in data


def test_age_is_the_time_since_the_last_sighting_and_never_negative():
    world = World()
    world.see(T0, MUG, "mug", 1.0)
    assert detail(beliefs(world, T0 + 90), MUG)["age_s"] == 90
    assert detail(beliefs(world, T0 - 10), MUG)["age_s"] == 0


# --- the persistence time learned from history ----------------------------------------------------------------------------------

def test_tau_grows_for_a_thing_that_stays_and_shrinks_for_one_that_keeps_moving():
    """Ten daily sightings. The chair never moves: stay 9 d, tau = (1 d + 9 d) / 1 = 864 000 s. The mug holds each place two days and
    moves four times: stays 4 * 2 d + 1 d = 9 d over 5 ends, tau = (1 d + 9 d) / 5 = 172 800 s (a fifth of the chair's)."""
    world = World()
    for day in range(10):
        world.run(T0 + day * DAY, seen=[{"id": "chair-4d5e", "kind": "chair", "at": {"x": 1.0, "y": 0.0, "sigma_m": 0.1}},
                                        {"id": MUG, "kind": "mug", "at": {"x": 10.0 * (day // 2), "y": 5.0, "sigma_m": 0.1}}])
    b = beliefs(world, T0 + 9 * DAY)
    assert detail(b, "chair-4d5e")["persistence_s"] == 864_000 and detail(b, MUG)["persistence_s"] == 172_800


def test_a_thing_that_moves_decays_faster_after_its_next_sighting_than_one_that_does_not():
    world = World()
    for day in range(4):
        world.run(T0 + day * DAY, seen=[{"id": "chair-4d5e", "kind": "chair", "at": {"x": 1.0, "y": 0.0, "sigma_m": 0.1}},
                                        {"id": MUG, "kind": "mug", "at": {"x": 10.0 * (day // 2), "y": 5.0, "sigma_m": 0.1}}])
    b = beliefs(world, T0 + 3 * DAY + 12 * HOUR)
    assert detail(b, MUG)["p_present"] < detail(b, "chair-4d5e")["p_present"]


def test_a_gone_ends_the_stay_and_counts_as_an_end():
    """Seen at T0 and T0 + 1 d (stay 1 d), then three misses: the gone ends the stay at the third miss, tau = (1 d + 1 d + 3 min) / 2."""
    world = World()
    world.see(T0, MUG, "mug", 1.0)
    world.see(T0 + DAY, MUG, None, 1.0)
    for step in range(3):
        world.miss(T0 + DAY + (step + 1) * MINUTE, MUG)
    assert detail(beliefs(world, T0 + DAY + 10 * MINUTE), MUG)["persistence_s"] == pytest.approx((DAY + DAY) / 2, abs=1)


def test_a_mobile_thing_keeps_its_prior_of_ten_minutes():
    world = World()
    world.see(T0, PERSON, "person", 0.0, dynamics="mobile")
    assert detail(beliefs(world, T0 + 5), PERSON)["persistence_s"] == 600
    assert present(world, PERSON, T0 + 600) == pytest.approx(0.95 / math.e, abs=1e-3)


# --- what counts as an absence ---------------------------------------------------------------------------------------------------

def kitchen_with_mug() -> World:
    world = World()
    world.name(KITCHEN, "kitchen")
    world.see(T0, MUG, "red mug", 1.0, **{"in": KITCHEN})
    return world


def look_in(world: World, t: float, space: str = KITCHEN, kinds: list[str] | None = None, seen: tuple = ()) -> None:
    world.run(t, seen=list(seen), not_seen=[{"in": space, **({"kinds": kinds} if kinds else {})}])


def after_three_looks(world: World, **look) -> float:
    for step in range(3):
        look_in(world, T0 + (step + 1) * MINUTE, **look)
    return present(world, MUG, T0 + 5 * MINUTE)


def test_a_look_over_a_space_is_an_absence_of_what_was_believed_in_it_and_not_listed():
    assert after_three_looks(kitchen_with_mug()) == pytest.approx(0.132, abs=6e-3)


def test_a_look_does_not_count_against_what_the_same_run_saw():
    world = kitchen_with_mug()
    for step in range(3):
        look_in(world, T0 + (step + 1) * MINUTE, seen=[{"id": MUG}])
    assert present(world, MUG, T0 + 5 * MINUTE) == pytest.approx(0.95, abs=3e-3)


def test_kinds_narrow_a_look_to_things_of_those_kinds_by_their_noun():
    assert after_three_looks(kitchen_with_mug(), kinds=["cup"]) > 0.9
    assert after_three_looks(kitchen_with_mug(), kinds=["mugs"]) == pytest.approx(0.132, abs=6e-3)       # "red mug" is a mug


def test_a_look_over_a_space_reaches_what_is_in_its_sub_spaces_and_on_things_in_it():
    world = World()
    world.name(KITCHEN, "kitchen")
    world.see(T0, PANTRY, "pantry", **{"in": KITCHEN})
    world.see(T0, "counter-7c1e", "counter", **{"in": KITCHEN})
    world.see(T0, MUG, "mug", **{"in": PANTRY})
    world.see(T0, KEYS, "keys", on="counter-7c1e")
    for step in range(3):
        look_in(world, T0 + (step + 1) * MINUTE)
    assert present(world, MUG, T0 + 5 * MINUTE) < 0.2 and present(world, KEYS, T0 + 5 * MINUTE) < 0.2


def test_a_look_over_another_space_is_not_an_absence():
    world = kitchen_with_mug()
    world.name(GARAGE, "garage")
    assert after_three_looks(world, space=GARAGE) > 0.9


def test_a_look_after_the_thing_moved_elsewhere_is_not_an_absence_in_the_old_space():
    """The move invalidates `in kitchen`, so the thing is no longer believed there."""
    world = kitchen_with_mug()
    world.see(T0 + 30, MUG, None, 40.0, **{"in": GARAGE})
    world.see(T0 + 45, MUG, None, 40.0)
    assert after_three_looks(world) > 0.9


def test_a_thing_inside_the_extent_of_a_space_is_believed_there_without_any_in_claim():
    world = World()
    world.run(T0, seen=[{"id": "room-8c8c", "kind": "room", "dynamics": "fixed", "at": {"x": 0, "y": 0, "sigma_m": 0.1}, "size_m": {"w": 10, "d": 10}}])
    world.see(T0, MUG, "mug", 1.0, y=1.0)
    for step in range(3):
        look_in(world, T0 + (step + 1) * MINUTE, space="room-8c8c")
    assert present(world, MUG, T0 + 5 * MINUTE) < 0.2


def test_a_look_over_an_area_is_an_absence_of_what_lies_inside_its_radius_only():
    def after(radius: float) -> float:
        world = World()
        world.see(T0, MUG, "mug", 3.0)
        for step in range(3):
            world.run(T0 + (step + 1) * MINUTE, not_seen=[{"near": {"x": 0, "y": 0, "sigma_m": 0.5}, "radius_m": radius}])
        return present(world, MUG, T0 + 5 * MINUTE)
    assert after(4.0) < 0.2 and after(2.0) > 0.9


def test_a_look_over_an_area_given_relative_to_the_pose_is_resolved_against_it():
    world = World()
    world.see(T0, MUG, "mug", 13.0)
    for step in range(3):
        world.run(T0 + (step + 1) * MINUTE, pose={"x": 10, "y": 0, "yaw_deg": 0},
                  not_seen=[{"near": {"ahead_m": 3, "sigma_m": 0.5}, "radius_m": 1.0}])
    assert present(world, MUG, T0 + 5 * MINUTE) < 0.2


def test_an_absence_is_one_look_after_the_sighting_cut_from_the_sighting_only():
    """A single miss a minute after the sighting: odds 19 * 0.2 = 3.8, p = 0.79."""
    world = World()
    world.see(T0 + MINUTE, MUG, "mug", 1.0)
    world.run(T0 + 2 * MINUTE, not_seen=[{"id": MUG}])
    assert present(world, MUG, T0 + 2 * MINUTE) == pytest.approx(0.79, abs=1e-2)


# --- state ---------------------------------------------------------------------------------------------------------------------------

def reports(*pairs: tuple[float, str]) -> World:
    world = World()
    for t, state in pairs:
        world.see(T0 + t, DOOR, "door", 1.0, dynamics="fixed", state=state)
    return world


def test_a_state_has_a_since_the_start_of_its_latest_run_and_a_checked_the_latest_report():
    """closed, closed, open, open (0, 10, 20, 30 min): open since 20 min, checked 30 min; one state_changed event at 20 min."""
    b = beliefs(reports((0, "closed"), (10 * MINUTE, "closed"), (20 * MINUTE, "open"), (30 * MINUTE, "open")), T0 + 45 * MINUTE)
    data = detail(b, DOOR)
    assert data["state"]["value"] == "open" and data["state"]["since"] == "2026-03-02T08:20:00Z" and data["state"]["checked"] == "2026-03-02T08:30:00Z"
    (change,) = [e for e in data["events"] if e["event"] == "state_changed"]
    assert (change["from"], change["to"], change["time"]) == ("closed", "open", "2026-03-02T08:20:00Z")


def test_how_sure_a_state_still_holds_decays_with_a_time_learned_from_how_often_it_changed():
    """Runs: closed 20 min (to the change), open 10 min (to the last report): tau = (3600 + 1800) / (1 + 1) = 2700 s; 15 min after the
    last check, p_still = exp(-900 / 2700) = 0.7165."""
    b = beliefs(reports((0, "closed"), (10 * MINUTE, "closed"), (20 * MINUTE, "open"), (30 * MINUTE, "open")), T0 + 45 * MINUTE)
    assert detail(b, DOOR)["state"]["p_still"] == pytest.approx(0.7165, abs=1e-3)


def test_states_compare_after_stripping_and_casefolding():
    data = detail(beliefs(reports((0, "Closed"), (MINUTE, " closed ")), T0 + 2 * MINUTE), DOOR)
    assert data["state"]["value"] == "closed" and data["state"]["since"] == "2026-03-02T08:00:00Z"
    assert [e["event"] for e in data["events"]] == ["appeared"]


def test_a_state_that_flips_often_is_events_not_a_conflict():
    data = detail(beliefs(reports(*((i * MINUTE, "open" if i % 2 else "closed") for i in range(6))), T0 + 10 * MINUTE), DOOR)
    assert len([e for e in data["events"] if e["event"] == "state_changed"]) == 5 and data["conflicts"] == []
