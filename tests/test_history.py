"""History (BUILD-PLAN §2.4): events with the observation that caused them, usual places, changes since a time, and as_of."""
from __future__ import annotations

import pytest
from beliefs_kit import DAY, HOUR, MINUTE, T0, World, ask, beliefs, detail

from loci import derive
from loci.errors import LociError

KITCHEN, LIVING, GARAGE = "kitchen-4c1d", "living-77c1", "garage-5e6f"
MUG, DOOR, CHAIR, KEYS = "mug-1a2b", "door-3f2a", "chair-4d5e", "keys-0b2c"


def life() -> World:
    """A door that is closed then open, a mug that is moved, a pair of keys that vanish and come back."""
    world = World()
    world.name(KITCHEN, "kitchen")
    world.see(T0, DOOR, "door", 1.0, dynamics="fixed", state="closed")
    world.see(T0, MUG, "mug", 0.0, **{"in": KITCHEN})
    world.see(T0, KEYS, "keys", 5.0)
    world.see(T0 + HOUR, DOOR, None, 1.0, state="open")
    world.see(T0 + HOUR, MUG, None, 0.0)
    world.see(T0 + 2 * HOUR, MUG, None, 6.0)
    world.see(T0 + 2 * HOUR + MINUTE, MUG, None, 6.0)
    world.see(T0 + 3 * HOUR - MINUTE, KEYS, None, 5.0)
    for step in range(3):
        world.miss(T0 + 3 * HOUR + step * MINUTE, KEYS)
    world.see(T0 + 4 * HOUR, KEYS, None, 5.0)
    return world


def kinds(data: dict) -> list[str]:
    return [event["event"] for event in data["items"]]


def test_every_event_names_the_observation_that_caused_it():
    """appeared by the first sighting's run, state_changed by the run that reported the new state, moved by the run of the first
    estimate at the new place, gone by the run that looked, reappeared by the run that saw it again."""
    b = beliefs(life(), T0 + 5 * HOUR)
    events = {(e["thing"], e["event"]): e["observation"] for e in ask(b, changes_since=T0 - 1, limit=50)[1]["items"]}
    assert events[(DOOR, "appeared")] == "r-002" and events[(DOOR, "state_changed")] == "r-005"
    assert events[(MUG, "moved")] == "r-007" and events[(KEYS, "gone")] == "r-012" and events[(KEYS, "reappeared")] == "r-013"


def test_moved_is_for_movable_things_only_and_carries_the_distance_and_the_end_of_the_previous_stay():
    b = beliefs(life(), T0 + 5 * HOUR)
    (moved,) = [e for e in ask(b, changes_since=T0 - 1, limit=50)[1]["items"] if e["event"] == "moved"]
    assert moved["thing"] == MUG and moved["distance_m"] == 6.0 and moved["from"] == "2026-03-02T09:00:00Z" and moved["time"] == "2026-03-02T10:00:00Z"


def test_changes_since_lists_events_after_the_time_newest_first_and_not_the_ones_at_it():
    b = beliefs(life(), T0 + 5 * HOUR)
    text, data = ask(b, changes_since=T0 + HOUR)
    assert [(e["time"], e["event"]) for e in data["items"]] == [
        ("2026-03-02T12:00:00Z", "reappeared"), ("2026-03-02T11:02:00Z", "gone"), ("2026-03-02T10:00:00Z", "moved")]
    assert text.splitlines()[0] == "3 change(s) since 09:00:00." and "keys-0b2c gone (present 0.13)" in text


def test_changes_since_takes_an_iso_time_and_says_when_there_is_nothing():
    b = beliefs(life(), T0 + 5 * HOUR)
    assert ask(b, changes_since="2026-03-02T12:00:00Z")[1]["items"] == []
    assert ask(b, changes_since="2026-03-02T12:00:00Z")[0].startswith("No changes since")
    with pytest.raises(LociError) as bad:
        ask(b, changes_since="yesterday")
    assert bad.value.code == "invalid_time"


def test_changes_since_in_a_space_keeps_what_was_there_now_or_at_the_time_of_the_event():
    """The mug moved out of the kitchen to the garage: its move is still a change of the kitchen (it was there then)."""
    world = World()
    world.name(KITCHEN, "kitchen")
    world.name(GARAGE, "garage")
    world.see(T0, MUG, "mug", 0.0, **{"in": KITCHEN})
    world.see(T0 + MINUTE, MUG, None, 0.0)
    world.see(T0 + HOUR, MUG, None, 30.0, **{"in": GARAGE})
    world.see(T0 + HOUR + MINUTE, MUG, None, 30.0)
    b = beliefs(world, T0 + 2 * HOUR)
    assert kinds(ask(b, changes_since=T0 + MINUTE, **{"in": "kitchen"})[1]) == ["moved"]
    assert kinds(ask(b, changes_since=T0 + MINUTE, **{"in": "garage"})[1]) == ["moved"]
    assert kinds(ask(b, changes_since=T0 - 1, **{"in": "kitchen"})[1]) == ["moved", "appeared"]


def test_changes_since_can_be_narrowed_by_words_and_by_a_circle():
    b = beliefs(life(), T0 + 5 * HOUR)
    assert {e["thing"] for e in ask(b, changes_since=T0 - 1, what="keys", limit=50)[1]["items"]} == {KEYS}
    near = ask(b, changes_since=T0 - 1, near={"x": 5.0, "y": 0.0}, radius_m=0.5, limit=50)[1]
    assert {e["thing"] for e in near["items"]} == {KEYS}


# --- usual places ----------------------------------------------------------------------------------------------------------------

def stays(*places: tuple[str, float]) -> World:
    """A mug that spends two sightings in each (room, x) in turn, restating its room at the first of each."""
    world = World()
    world.name(KITCHEN, "kitchen")
    world.name(LIVING, "living")
    for index, (room, x) in enumerate(places):
        world.see(T0 + index * DAY, MUG, "mug", x, **{"in": room})
        world.see(T0 + index * DAY + HOUR, MUG, None, x)
    return world


def usual(world: World) -> list[dict]:
    return detail(beliefs(world, T0 + 10 * DAY), MUG)["usual"]


def test_usual_places_count_each_stay_once_for_the_space_it_was_in():
    """Kitchen, living room, kitchen: kitchen 2 of 3 stays, living room 1 of 3; the text says so."""
    world = stays((KITCHEN, 0.0), (LIVING, 10.0), (KITCHEN, 0.0))
    assert usual(world) == [{"space": KITCHEN, "share": 0.667}, {"space": LIVING, "share": 0.333}]
    assert "Usually in kitchen-4c1d (2 of 3 stays), living-77c1 (1 of 3)." in ask(beliefs(world, T0 + 10 * DAY), id=MUG)[0]


def test_a_thing_that_never_moves_has_one_usual_place_with_share_one():
    assert usual(stays((KITCHEN, 0.0))) == [{"space": KITCHEN, "share": 1.0}]


def test_stays_without_a_container_are_left_out_of_the_shares():
    """The third stay never says where it is, so the shares are over two stays."""
    world = stays((KITCHEN, 0.0), (LIVING, 10.0))
    world.see(T0 + 2 * DAY, MUG, None, 20.0)
    world.see(T0 + 2 * DAY + HOUR, MUG, None, 20.0)
    assert usual(world) == [{"space": KITCHEN, "share": 0.5}, {"space": LIVING, "share": 0.5}]


def test_a_thing_with_no_container_or_a_mobile_one_has_no_usual_place():
    world = World()
    world.see(T0, MUG, "mug", 0.0)
    world.see(T0 + HOUR, MUG, None, 0.0)
    assert usual(world) == []
    world.see(T0, "person-0aaa", "person", 1.0, dynamics="mobile", **{"in": KITCHEN})
    assert detail(beliefs(world, T0 + DAY), "person-0aaa")["usual"] == []


# --- as_of -------------------------------------------------------------------------------------------------------------------------

def test_deriving_with_a_cut_equals_deriving_from_the_claims_up_to_the_time():
    """derive(claims, T, cut=True) is derive of the claims with t <= T: the same brief and the same detail for every thing."""
    world = life()
    when = T0 + 2 * HOUR + 30 * MINUTE
    cut = beliefs(world, when, cut=True)
    early = beliefs(world.without(lambda claim: claim.t > when), when)
    assert cut.handles == early.handles
    assert ask(cut, brief=True)[0] == ask(early, brief=True)[0]
    for handle in cut.handles:
        assert ask(cut, id=handle) == ask(early, id=handle)
    assert ask(beliefs(world, when), id=KEYS)[1]["items"][0]["events"][-1]["event"] == "reappeared"          # the uncut one has the future
    assert [e["event"] for e in ask(cut, id=KEYS)[1]["items"][0]["events"]] == ["appeared"]


def test_the_past_as_it_was_known_does_not_see_later_claims_even_with_a_future_now():
    """A cut at T asked about at a later `at(now)` still has no claim after T: the thing just decays."""
    world = life()
    cut = beliefs(world, T0 + 2 * HOUR, cut=True)
    later = cut.at(T0 + 10 * DAY)
    assert ask(later, id=KEYS)[1]["items"][0]["last_seen"] == "2026-03-02T08:00:00Z"
    assert derive.derive(world.claims, T0 + 2 * HOUR, cut=True).now == T0 + 2 * HOUR
