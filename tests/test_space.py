"""Space (BUILD-PLAN §2.8 to §2.10): which things are spaces, containment and contents, coverage and staleness, routes."""
from __future__ import annotations

import pytest
from beliefs_kit import DAY, HOUR, MINUTE, T0, World, ask, beliefs, detail, without

from loci.errors import LociError

KITCHEN, PANTRY, GARAGE, HALL, BEDROOM, ROOM = "kitchen-4c1d", "pantry-6a7b", "garage-5e6f", "hall-77c1", "bedroom-9f00", "room-8c8c"
MUG, KEYS, COUNTER, DOOR, DOOR_2, DOOR_3 = "mug-1a2b", "keys-0b2c", "counter-7c1e", "door-3f2a", "door-9f01", "door-3c3c"
CORRIDOR, CRATE, BARREL, TRAILER = "corridor-e346", "crate-9de4", "barrel-3b3b", "trailer-4a4a"


def named(*pairs: tuple[str, str]) -> World:
    world = World()
    for handle, name in pairs:
        world.name(handle, name)
    return world


def spaces_of(world: World, now: float = T0 + HOUR) -> set[str]:
    return set(beliefs(world, now).core.spaces.spaces)


def ids(data: dict) -> list[str]:
    return [item["id"] for item in data["items"] if "id" in item]


# --- what is a space -----------------------------------------------------------------------------------------------------------

def test_spaces_are_region_in_and_looked_targets_and_nothing_else():
    """A region, an `in` target and a `looked` space are spaces; an `on` target and a node that only `connects` are not."""
    world = named((KITCHEN, "kitchen"), (GARAGE, "garage"), (HALL, "hall"), (BEDROOM, "bedroom"), (COUNTER, "counter"))
    world.run(T0, region=KITCHEN, seen=[{"id": MUG, "kind": "mug", "on": COUNTER, "in": GARAGE},
                                       {"id": DOOR, "kind": "door", "connects": [HALL, BEDROOM]}],
              not_seen=[{"in": BEDROOM}])
    assert spaces_of(world) == {KITCHEN, GARAGE, BEDROOM}


# --- containment and contents -----------------------------------------------------------------------------------------------------

def world_of_rooms() -> World:
    world = named((KITCHEN, "kitchen"), (GARAGE, "garage"))
    world.see(T0, PANTRY, "pantry", 3.0, **{"in": KITCHEN})
    world.see(T0, COUNTER, "counter", 1.0, **{"in": KITCHEN})
    world.see(T0, MUG, "mug", 3.1, **{"in": PANTRY})
    world.see(T0, KEYS, "keys", 1.0, on=COUNTER)
    world.see(T0, "car-2c2c", "car", 50.0, **{"in": GARAGE})
    return world


def test_contents_follow_the_chain_through_in_and_on_and_leave_other_spaces_out():
    """Pantry in kitchen, mug in pantry, counter in kitchen, keys on the counter: all in the kitchen; the car is not."""
    _, data = ask(beliefs(world_of_rooms(), T0 + 10), **{"in": "kitchen"})
    assert sorted(ids(data)) == sorted([PANTRY, COUNTER, MUG, KEYS])
    assert ask(beliefs(world_of_rooms(), T0 + 10), **{"in": PANTRY})[1]["items"][0]["id"] == MUG


def test_contents_are_most_present_first_then_the_most_recently_seen_and_never_include_the_space_itself():
    world = named((KITCHEN, "kitchen"))
    world.see(T0, MUG, "mug", 1.0, **{"in": KITCHEN})
    world.see(T0 + MINUTE, KEYS, "keys", 2.0, **{"in": KITCHEN})
    world.see(T0 + 2 * MINUTE, "pan-5a5a", "pan", 3.0, **{"in": KITCHEN})
    for step in range(2):
        world.miss(T0 + (3 + step) * MINUTE, KEYS)                 # presence 0.43: below the others
    _, data = ask(beliefs(world, T0 + 10 * MINUTE), **{"in": KITCHEN})
    assert ids(data) == ["pan-5a5a", MUG, KEYS]


def test_things_whose_place_lies_inside_a_spaces_extent_are_in_it_without_an_in_claim():
    world = World()
    world.run(T0, seen=[{"id": ROOM, "kind": "room", "dynamics": "fixed", "at": {"x": 0, "y": 0, "sigma_m": 0.1}, "size_m": {"w": 10, "d": 6}}])
    world.see(T0, MUG, "mug", 4.9, y=2.9)
    world.see(T0, KEYS, "keys", 5.1, y=0.0)
    assert ids(ask(beliefs(world, T0 + 1), **{"in": ROOM})[1]) == [MUG]


def test_a_space_turned_by_its_yaw_holds_what_lies_in_its_turned_extent_and_not_what_is_beside_it():
    """A 10 m by 1 m corridor turned 45 degrees about (0, 0): the barrel at (3, 3) is on its axis; the crate at (4, 0) is 2.8 m off
    the axis, outside its 0.5 m half-width, though inside the box it would fill if it were not turned."""
    world = World()
    world.see(T0, CORRIDOR, "corridor", 0.0, dynamics="fixed", size_m={"w": 10, "d": 1, "h": 3}, yaw_deg=45)
    world.see(T0, CRATE, "crate", 4.0, size_m={"w": 0.5, "d": 0.5, "h": 0.5})
    world.see(T0, BARREL, "barrel", 3.0, y=3.0, size_m={"r": 0.3})
    b = beliefs(world, T0 + 1)
    assert ids(ask(b, **{"in": CORRIDOR})[1]) == [BARREL]
    assert sorted(b.core.spaces.contents(CORRIDOR)) == [BARREL]
    changed = {e["thing"] for e in ask(b, changes_since=T0 - 1, **{"in": CORRIDOR})[1]["items"]}
    assert BARREL in changed and CRATE not in changed


def test_a_space_that_moved_is_judged_where_it_was_when_asked_about_a_time_before_the_move():
    """A trailer 4 m by 2 m at (0, 0) with a crate in it at (1, 0); an hour later the trailer is at (50, 0) and the crate stays.
    Now the trailer holds nothing, but the crate's arrival at T0 was inside the trailer where it stood then."""
    world = World()
    world.see(T0, TRAILER, "trailer", 0.0, dynamics="mobile", size_m={"w": 4, "d": 2, "h": 2})
    world.see(T0, CRATE, "crate", 1.0, dynamics="fixed", size_m={"w": 0.5, "d": 0.5, "h": 0.5})
    world.see(T0 + HOUR, TRAILER, None, 50.0)
    b = beliefs(world, T0 + 2 * HOUR)
    assert ids(ask(b, **{"in": TRAILER})[1]) == []
    assert (CRATE, "appeared") in {(e["thing"], e["event"]) for e in ask(b, changes_since=T0 - 1, limit=50, **{"in": TRAILER})[1]["items"]}
    assert b.core.spaces.believed_in(CRATE, TRAILER, T0 + HOUR / 2) and not b.core.spaces.believed_in(CRATE, TRAILER, T0 + 2 * HOUR)


def test_a_space_is_never_a_change_inside_itself():
    """The trailer is inside its own extent when it appears, but `changes_since in trailer` lists what happened to the things in it, as
    `contents` lists them: not the trailer."""
    world = World()
    world.see(T0, TRAILER, "trailer", 0.0, dynamics="mobile", size_m={"w": 4, "d": 2, "h": 2})
    world.see(T0, CRATE, "crate", 1.0, dynamics="fixed", size_m={"w": 0.5, "d": 0.5, "h": 0.5})
    b = beliefs(world, T0 + HOUR)
    changed = {(e["thing"], e["event"]) for e in ask(b, changes_since=T0 - 1, limit=50, **{"in": TRAILER})[1]["items"]}
    assert changed == {(CRATE, "appeared")}
    assert not b.core.spaces.believed_in(TRAILER, TRAILER, T0 + 1) and TRAILER not in b.core.spaces.contents(TRAILER)


def test_a_move_ends_the_containment_stated_before_it_until_it_is_stated_again():
    """Mug in the kitchen at x=0, moved to x=20 without saying where: no container now. Saying `in garage` restores one."""
    world = named((KITCHEN, "kitchen"), (GARAGE, "garage"))
    world.see(T0, MUG, "mug", 0.0, **{"in": KITCHEN})
    world.see(T0 + MINUTE, MUG, None, 20.0)
    world.see(T0 + 2 * MINUTE, MUG, None, 20.0)
    assert "in" not in detail(beliefs(world, T0 + HOUR), MUG)
    world.see(T0 + 3 * MINUTE, MUG, None, 20.0, **{"in": GARAGE})
    assert detail(beliefs(world, T0 + HOUR), MUG)["in"] == GARAGE


def test_a_container_stated_before_the_first_position_still_holds():
    """The first position is where the thing arrived in the memory, not a move."""
    world = named((KITCHEN, "kitchen"))
    world.run(T0, seen=[{"id": MUG, "kind": "mug", "in": KITCHEN}])
    world.see(T0 + MINUTE, MUG, None, 1.0)
    assert detail(beliefs(world, T0 + HOUR), MUG)["in"] == KITCHEN


def test_a_thing_without_positions_keeps_its_latest_container():
    world = named((KITCHEN, "kitchen"), (GARAGE, "garage"))
    world.run(T0, seen=[{"id": MUG, "kind": "mug", "in": KITCHEN}])
    world.run(T0 + MINUTE, seen=[{"id": MUG, "in": GARAGE}])
    world.run(T0 + 2 * MINUTE, seen=[{"id": MUG}])
    assert detail(beliefs(world, T0 + HOUR), MUG)["in"] == GARAGE


def test_forgetting_the_latest_container_falls_back_to_the_previous_valid_claim():
    """E4: the garage no longer exists, so the mug is in the kitchen it was in before."""
    world = named((KITCHEN, "kitchen"), (GARAGE, "garage"))
    world.run(T0, seen=[{"id": MUG, "kind": "mug", "in": KITCHEN}])
    world.run(T0 + MINUTE, seen=[{"id": MUG, "in": GARAGE}])
    kept = without(world, lambda claim: claim.subject == GARAGE)
    assert detail(beliefs(kept, T0 + HOUR), MUG)["in"] == KITCHEN


def test_containment_cycles_are_cut_and_the_chain_stops_at_sixteen_levels():
    world = World()
    world.run(T0, seen=[{"id": "box-1a1a", "kind": "box", "in": "box-2b2b"}, {"id": "box-2b2b", "kind": "box", "in": "box-1a1a"}])
    b = beliefs(world, T0 + 1)
    assert b.core.spaces.ancestors("box-1a1a") == ["box-2b2b"]
    chain = [f"box-{index:x}a{index:x}c" for index in range(20)]
    world = World()
    world.run(T0, seen=[{"id": chain[i], "kind": "box", **({"in": chain[i + 1]} if i < 19 else {})} for i in range(20)])
    assert len(beliefs(world, T0 + 1).core.spaces.ancestors(chain[0])) == 16


# --- coverage and staleness ----------------------------------------------------------------------------------------------------------

def looked_world() -> World:
    world = named((KITCHEN, "kitchen"), (GARAGE, "garage"), (HALL, "hall"))
    world.see(T0, PANTRY, "pantry", **{"in": KITCHEN})
    world.see(T0, MUG, "mug", **{"in": PANTRY})                         # the pantry is a space once something is in it
    world.run(T0 + 10, not_seen=[{"in": HALL}])                         # hall: looked once, early
    world.run(T0 + HOUR, region=KITCHEN, not_seen=[{"in": KITCHEN}])    # one observation, two claims: one look
    world.run(T0 + 2 * HOUR, not_seen=[{"in": KITCHEN, "kinds": ["cat"]}])
    world.run(T0 + 3 * HOUR, seen=[{"id": "car-2c2c", "kind": "car", "in": GARAGE}])        # an `in` target: a space, never looked
    return world


def coverage(world: World, now: float = T0 + 4 * HOUR) -> list[dict]:
    return ask(beliefs(world, now), coverage=True)[1]["items"]


def test_coverage_lists_looked_spaces_oldest_first_then_the_never_looked_with_each_observation_counted_once():
    rows = coverage(looked_world())
    assert [(r["id"], r["last_looked"], r["looked"]) for r in rows] == [
        (HALL, "2026-03-02T08:00:10Z", 1), (KITCHEN, "2026-03-02T10:00:00Z", 2), (PANTRY, "2026-03-02T10:00:00Z", 2), (GARAGE, None, 0)]


def test_looking_over_a_space_covers_the_spaces_inside_it_but_not_the_other_way_round():
    rows = {r["id"]: r for r in coverage(looked_world())}
    assert rows[PANTRY]["last_looked"] == rows[KITCHEN]["last_looked"] == "2026-03-02T10:00:00Z" and rows[PANTRY]["looked"] == 2
    world = named((KITCHEN, "kitchen"))
    world.see(T0, PANTRY, "pantry", **{"in": KITCHEN})
    world.run(T0 + 10, not_seen=[{"in": PANTRY}])
    rows = {r["id"]: r for r in coverage(world)}
    assert rows[PANTRY]["looked"] == 1 and rows[KITCHEN]["last_looked"] is None


def test_a_look_over_an_area_covers_no_space():
    world = named((KITCHEN, "kitchen"))
    world.see(T0, MUG, "mug", 1.0, **{"in": KITCHEN})
    world.run(T0 + 10, not_seen=[{"near": {"x": 0, "y": 0}, "radius_m": 5}])
    assert coverage(world)[0]["last_looked"] is None


def test_stale_lists_never_looked_spaces_first_then_the_oldest_of_spaces_and_non_fixed_things():
    """At T0 + 4 h with a 90-minute limit: the never-looked garage first; then, oldest first, the mug (last seen 08:00:00), the hall
    (looked 08:00:10), the kitchen and the pantry (10:00:00). A fixed door and keys seen minutes ago are left out."""
    world = looked_world()
    world.see(T0, DOOR, "door", 1.0, dynamics="fixed")
    world.see(T0 + 4 * HOUR - 10, KEYS, "keys", 3.0)
    _, data = ask(beliefs(world, T0 + 4 * HOUR), stale="90m")
    assert ids(data) == [GARAGE, MUG, HALL, KITCHEN, PANTRY]
    assert DOOR not in ids(data) and KEYS not in ids(data)


def test_stale_accepts_minutes_hours_days_and_plain_seconds():
    b = beliefs(looked_world(), T0 + 4 * HOUR)
    sizes = [len(ask(b, stale=value)[1]["items"]) for value in ("30m", 1800, "1800", "0.5h", "1d")]
    assert sizes[0] == sizes[1] == sizes[2] == sizes[3] and sizes[4] < sizes[0]


# --- routes --------------------------------------------------------------------------------------------------------------------------

def corridor() -> World:
    """hall - door - kitchen - door_2 - bedroom; the garage is a place with no door yet."""
    world = named((HALL, "hall"), (KITCHEN, "kitchen"), (BEDROOM, "bedroom"), (GARAGE, "garage"))
    world.see(T0, DOOR, "door", 1.0, dynamics="fixed", connects=[HALL, KITCHEN], state="open")
    world.see(T0, DOOR_2, "door", 2.0, dynamics="fixed", connects=[KITCHEN, BEDROOM], state="open")
    return world


def route(world: World, start: str, goal: str, now: float = T0 + HOUR) -> tuple[str, dict]:
    return ask(beliefs(world, now), route={"from": start, "to": goal})


def test_a_route_lists_every_node_with_its_state_and_is_open_when_nothing_blocks():
    text, data = route(corridor(), "hall", "bedroom")
    assert [n["id"] for n in data["path"]] == [HALL, DOOR, KITCHEN, DOOR_2, BEDROOM] and data["open"] is True and data["blocked"] == []
    assert data["path"][1]["state"]["value"] == "open" and "open since 08:00:00" in text and text.endswith("Open.")


def test_a_closed_door_on_the_only_way_makes_the_route_not_open_and_is_listed_as_blocked():
    world = corridor()
    world.see(T0 + 10 * MINUTE, DOOR_2, None, 2.0, state="Closed")
    text, data = route(world, "hall", "bedroom")
    assert data["open"] is False and data["blocked"] == [DOOR_2] and [n["id"] for n in data["path"]][2:4] == [KITCHEN, DOOR_2]
    assert "BLOCKED" in text and "closed since 08:10:00" in text and text.endswith("No open route known.")


def test_a_route_avoids_a_blocked_node_when_another_way_exists_even_if_longer():
    world = corridor()
    world.name("corridor-5e5e", "corridor")
    world.see(T0, DOOR_3, "door", 3.0, dynamics="fixed", connects=[HALL, GARAGE], state="open")
    world.see(T0, "door-4d4d", "door", 4.0, dynamics="fixed", connects=[GARAGE, "corridor-5e5e"], state="open")
    world.see(T0, "door-6e6e", "door", 5.0, dynamics="fixed", connects=["corridor-5e5e", BEDROOM], state="open")
    world.see(T0 + 10 * MINUTE, DOOR, None, 1.0, state="locked")
    _, data = route(world, "hall", "bedroom")
    assert data["open"] is True and DOOR not in [n["id"] for n in data["path"]] and len(data["path"]) == 7


def test_when_every_way_is_blocked_the_shortest_path_ignoring_blocks_is_shown_with_every_blocked_node():
    world = corridor()
    world.see(T0 + 10 * MINUTE, DOOR, None, 1.0, state="jammed")
    world.see(T0 + 10 * MINUTE, DOOR_2, None, 2.0, state="blocked")
    _, data = route(world, "hall", "bedroom")
    assert data["open"] is False and data["blocked"] == [DOOR, DOOR_2] and len(data["path"]) == 5


def test_a_blocked_endpoint_alone_makes_the_route_not_open_but_the_path_is_still_shown():
    world = corridor()
    world.see(T0 + 10 * MINUTE, BEDROOM, "bedroom", state="closed")
    _, data = route(world, "hall", "bedroom")
    assert data["open"] is False and data["blocked"] == [BEDROOM] and data["path"][-1]["id"] == BEDROOM


def test_a_thing_blocks_the_nodes_it_names_only_while_it_is_probably_there():
    """A pallet blocking the kitchen blocks while its presence is at least 0.5; three misses later (0.13) the route is open again."""
    world = corridor()
    world.see(T0 + 10 * MINUTE, "pallet-2d2d", "pallet", 9.0, blocks=[KITCHEN])
    assert route(world, "hall", "bedroom", T0 + 20 * MINUTE)[1]["blocked"] == [KITCHEN]
    for step in range(3):
        world.miss(T0 + (11 + step) * MINUTE, "pallet-2d2d")
    assert route(world, "hall", "bedroom", T0 + 20 * MINUTE)[1]["open"] is True


def test_an_endpoint_that_is_not_a_node_stands_for_the_first_node_of_its_container_chain():
    world = corridor()
    world.run(T0, seen=[{"id": MUG, "kind": "mug", "in": KITCHEN}])
    _, data = route(world, MUG, "bedroom")
    assert [n["id"] for n in data["path"]] == [KITCHEN, DOOR_2, BEDROOM]


def test_self_starts_a_route_at_the_current_region():
    world = corridor()
    world.run(T0 + MINUTE, region=KITCHEN)
    _, data = route(world, "self", "hall")
    assert [n["id"] for n in data["path"]] == [KITCHEN, DOOR, HALL]


def test_unconnected_places_have_no_route():
    world = corridor()
    world.see(T0, "gate-1e1e", "gate", 9.0, connects=[GARAGE])
    text, data = route(world, "hall", GARAGE)
    assert data["path"] == [] and data["open"] is False and text.endswith("No open route known.")


def test_a_route_from_a_place_to_itself_is_that_one_node():
    _, data = route(corridor(), "hall", "hall")
    assert [n["id"] for n in data["path"]] == [HALL] and data["open"] is True


@pytest.mark.parametrize("ref", ["nowhere", "door-ffff"])
def test_a_route_to_an_unknown_place_says_unknown_thing(ref):
    with pytest.raises(LociError) as refused:
        route(corridor(), "hall", ref)
    assert refused.value.code == "unknown_thing" and refused.value.where == "recall.route.to"


def test_a_day_later_the_closed_door_is_still_closed_but_less_sure():
    """State persists until contradicted; only the sureness of it decays."""
    world = corridor()
    world.see(T0 + 10 * MINUTE, DOOR_2, None, 2.0, state="closed")
    assert route(world, "hall", "bedroom", T0 + DAY)[1]["open"] is False
    assert detail(beliefs(world, T0 + DAY), DOOR_2)["state"]["p_still"] < detail(beliefs(world, T0 + HOUR), DOOR_2)["state"]["p_still"]
