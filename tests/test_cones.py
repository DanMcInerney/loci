"""cones.held (LEDGER-AND-MENTAL-MAP §2.4, §3.1): the believed things whose place lies in a look's cones, nearest the robot first.
Expected values are worked by hand for a robot at the origin facing +x with a 90 degree by 60 degree view reaching 6 m."""
from __future__ import annotations

import pytest
from beliefs_kit import MINUTE, T0, World, beliefs
from looks_kit import look, view

from loci import cones

CHAIR, LAMP, SOFA, BOX, MUG, HIGH, RUG, KITCHEN = (
    "chair-1a2b", "lamp-4b10", "sofa-9f00", "box-5c5c", "mug-7e21", "lamp-6d6d", "rug-3a3a", "kitchen-4c1d")
NOW = T0 + 30 * MINUTE
LOOK = look("r-look", T0 + 10 * MINUTE)


def scene() -> World:
    """Things on the floor around the robot; each name says where it sits against the cone."""
    world = World()
    world.see(T0, CHAIR, "chair", 2.0, 0.0)
    world.see(T0 + 1, LAMP, "lamp", 3.0, 2.9)            # 44 degrees to the left of the axis: inside the 45 degree half angle
    world.see(T0 + 2, SOFA, "sofa", 3.0, 3.2)            # 46.8 degrees: outside
    world.see(T0 + 3, BOX, "box", 7.0, 0.0)              # beyond the 6 m range
    world.see(T0 + 4, MUG, "mug", -2.0, 0.0)             # behind the robot
    world.see(T0 + 5, RUG, "rug", 1.5, 0.0)
    return world


def held(world: World, one=LOOK, **options) -> list[tuple[str, float]]:
    return cones.held(beliefs(world, NOW), one, **options)


def test_the_things_inside_the_cone_come_nearest_the_robot_first_and_those_outside_it_never():
    found = held(scene())
    assert [handle for handle, _ in found] == [RUG, CHAIR, LAMP]
    assert [round(distance, 2) for _, distance in found] == [1.5, 2.0, 4.17]            # hypot(3, 2.9) = 4.17 to the body's base


def test_a_thing_above_the_view_is_outside_it_and_a_thing_with_no_height_counts_on_the_ground():
    world = scene()
    world.run(T0 + 6, seen=[{"id": HIGH, "kind": "lamp", "at": {"x": 2.0, "y": 0.0, "z": 3.0, "sigma_m": 0.1}}])
    handles = [handle for handle, _ in held(world)]
    assert HIGH not in handles and RUG in handles                  # atan((3.0 - 0.1) / 2) is 55 degrees; the half angle is 30
    steep = look("r-steep", T0 + 10 * MINUTE, views=(view(vfov=None),))
    assert HIGH in [handle for handle, _ in held(world, steep)]    # a sensor with no vertical field of view takes every height


def test_a_thing_with_no_height_is_tried_at_the_sensors_height_as_well_as_on_the_ground_and_one_with_a_height_only_where_it_is():
    """A camera 1.5 m up looking level with a 10 degree field: the floor 3 m ahead is 26 degrees below its axis. A thing whose height was not
    said may be anywhere from the floor up, so the cone that reaches it at the camera's height counts (the explorer's coverage asks the same)."""
    high = look("r-high", T0 + 10 * MINUTE, views=(view(z=1.5, vfov=10.0),))
    world = World()
    world.see(T0, CHAIR, "chair", 3.0, 0.0)
    world.run(T0 + 1, seen=[{"id": MUG, "kind": "mug", "at": {"x": 3.0, "y": 0.0, "z": 0.0, "sigma_m": 0.1}}])
    assert [handle for handle, _ in held(world, high)] == [CHAIR]


def test_a_mobile_things_shell_keeps_the_doubt_of_its_last_sighting_while_a_distance_keeps_the_doubt_that_grew():
    """A person seen 10 minutes ago with sigma 0.1: its place doubt has grown at 1 m/s to about 600 m, which says it may have gone, not that it
    may be anywhere in 600 m; its presence (0.35 now) already says that, and a shell of 1,400 m would hold the whole map."""
    world = World()
    world.see(T0, "person-1a2b", "person", 3.0, 0.5, dynamics="mobile")
    world.see(T0, CHAIR, "chair", 2.0, 0.0)
    b = beliefs(world, T0 + 10 * MINUTE)
    shells = dict(cones.believed(b))
    assert shells["person-1a2b"].sigma_m == 0.1 and shells[CHAIR].sigma_m == 0.1
    assert b.box("person-1a2b").sigma_m > 500, "the grown doubt is still what `distance` reports"


def test_a_space_and_a_thing_believed_gone_are_not_believed_things():
    world = scene()
    world.see(T0 + 6, KITCHEN, "kitchen", 2.5, 0.0)
    world.see(T0 + 7, "pan-8b8b", "pan", 2.4, 0.1, **{"in": KITCHEN})
    for minute in (7, 8, 9):
        world.miss(T0 + minute * MINUTE, MUG)
    handles = [handle for handle, _ in cones.believed(beliefs(world, NOW))]
    assert KITCHEN not in handles and MUG not in handles and "pan-8b8b" in handles and RUG in handles


def test_what_the_call_mentioned_is_left_out():
    assert [handle for handle, _ in held(scene(), skip={CHAIR})] == [RUG, LAMP]


def test_a_thing_believed_gone_is_not_in_the_cone_but_a_thing_merely_unseen_for_a_while_is():
    world = scene()
    for minute in (7, 8, 9):                                        # three looks for the chair that did not find it
        world.miss(T0 + minute * MINUTE, CHAIR)
    assert [handle for handle, _ in held(world)] == [RUG, LAMP]
    assert [handle for handle, _ in held(scene())] == [RUG, CHAIR, LAMP]


def test_a_space_is_not_a_thing_in_the_cone_even_with_a_place():
    world = scene()
    world.see(T0 + 6, KITCHEN, "kitchen", 2.5, 0.0)
    world.see(T0 + 7, "pan-8b8b", "pan", 2.4, 0.1, **{"in": KITCHEN})
    handles = [handle for handle, _ in held(world)]
    assert KITCHEN not in handles and "pan-8b8b" in handles


@pytest.mark.parametrize("empty", [look("r-none", T0, posed=False), look("r-blind", T0, views=())],
                         ids=["no pose: its positions are in a frame of their own", "no sensor: no cone"])
def test_a_look_with_no_pose_or_no_sensor_holds_nothing(empty):
    assert held(scene(), empty) == []


def test_a_thing_placed_in_another_frame_than_the_looks_is_not_compared():
    world = scene()
    world.run(T0 + 6, seen=[{"id": "tray-2d2d", "kind": "tray", "at": {"x": 2.0, "y": 0.0, "frame": "floor2", "sigma_m": 0.1}}])
    assert "tray-2d2d" not in [handle for handle, _ in held(world)]
