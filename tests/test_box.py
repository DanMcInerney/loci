"""The box a thing is believed to fill (`Beliefs.box`, LEDGER-AND-MENTAL-MAP §3.1): its fused place, its size fused per dimension by
inverse variance where doubts are stated (else the latest), and its yaw fused modulo 180 by the circular mean of twice the angles,
resolved through the yaw of the look that saw it. Expected numbers are worked by hand."""
from __future__ import annotations

import math

import pytest
from beliefs_kit import T0, World, beliefs

BOX = "box-1a2b"
LEVEL = {"x": 0, "y": 0, "yaw_deg": 0}                                                    # a body at the origin facing +x: yaws are the map's
FACING = {"x": 0, "y": 0, "yaw_deg": 90, "sigma_m": 0.0}                                  # the same body facing left (yaw 90)


def box_of(world: World, now: float | None = None):
    return beliefs(world, T0 + 1000 if now is None else now).box(BOX)


def see(world: World, step: int, *, at=None, size=None, yaw=None, yaw_sigma=None, pose=LEVEL, dynamics=None) -> str:
    """One look a minute from the start, from `pose` (None: a look with no pose) at the thing, with what is given of it."""
    item = {"id": BOX, "kind": "box", "at": at or {"x": 2.0, "y": 1.0, "sigma_m": 0.1}}
    if size is not None:
        item["size_m"] = size
    if yaw is not None:
        item["yaw_deg"] = yaw
        if yaw_sigma is not None:
            item["yaw_sigma_deg"] = yaw_sigma
    if dynamics:
        item["dynamics"] = dynamics
    return world.run(T0 + step * 60, pose=pose, seen=[item])


def modulo_180(a: float, b: float) -> float:
    """The distance between two directions of a box, which is the same turned half a circle."""
    return abs((a - b + 90.0) % 180.0 - 90.0)


def test_a_thing_with_no_place_or_that_is_unknown_has_no_box():
    world = World()
    world.run(T0, seen=[{"id": BOX, "kind": "box"}])
    assert box_of(world) is None
    assert beliefs(world, T0 + 1).box("nothing-1a2b") is None


def test_the_box_is_around_the_fused_place_in_its_frame_with_its_doubt_and_whether_a_height_was_given():
    world = World()
    see(world, 0, at={"x": 0.0, "y": 0.0, "sigma_m": 1.0})
    see(world, 1, at={"x": 1.0, "y": 0.0, "sigma_m": 0.5})
    found = box_of(world)
    assert found.frame == "map" and found.centre == pytest.approx((0.8, 0.0, 0.0)) and found.z_known is False
    assert found.sigma_m == pytest.approx(0.4472, abs=1e-3) and (found.size, found.yaw_deg, found.yaw_sigma_deg, found.size_sigma_m) == (None, None, None, None)
    tall = World()
    see(tall, 0, at={"x": 1.0, "y": 2.0, "z": 0.7, "sigma_m": 0.1})
    assert box_of(tall).centre == (1.0, 2.0, 0.7) and box_of(tall).z_known is True


def test_a_size_without_a_doubt_is_the_latest_stated_and_the_latest_says_which_dimensions_there_are():
    world = World()
    see(world, 0, size={"w": 1.0, "d": 1.0, "h": 1.0})
    see(world, 1, size={"w": 1.2, "d": 0.9})
    see(world, 2)
    assert box_of(world).size == {"w": 1.2, "d": 0.9} and box_of(world).size_sigma_m is None
    round_ = World()
    see(round_, 0, size={"w": 1.0, "d": 1.0, "h": 1.0})
    see(round_, 1, size={"r": 0.4})
    assert box_of(round_).size == {"r": 0.4}, "{r} after {w, d, h}: the shape follows the latest statement"


def test_a_size_with_doubts_is_fused_per_dimension_by_inverse_variance():
    """w: 1.0 (sigma 0.2) and 1.2 (sigma 0.1) have weights 25 and 100, so (25 * 1.0 + 100 * 1.2) / 125 = 1.16; h: 1.0 and 1.5 fuse to
    (25 * 1.0 + 100 * 1.5) / 125 = 1.4. The doubt of each is 1 / sqrt(125) = 0.0894, and the box's is the larger."""
    world = World()
    see(world, 0, size={"w": 1.0, "h": 1.0, "sigma_m": 0.2})
    see(world, 1, size={"w": 1.2, "h": 1.5, "sigma_m": 0.1})
    found = box_of(world)
    assert found.size == pytest.approx({"w": 1.16, "h": 1.4}) and found.size_sigma_m == pytest.approx(1 / math.sqrt(125), abs=1e-9)
    thin = World()
    see(thin, 0, size={"w": 1.0, "h": 1.0, "sigma_m": 0.1})
    see(thin, 1, size={"w": 1.2, "sigma_m": 0.1})
    assert box_of(thin).size == pytest.approx({"w": 1.1}), "the latest statement has no height: the box has none"
    assert box_of(thin).size_sigma_m == pytest.approx(0.1 / math.sqrt(2), abs=1e-9)


def test_a_size_with_a_doubt_beside_estimates_without_one_fuses_only_those_with_one():
    world = World()
    see(world, 0, size={"w": 5.0})
    see(world, 1, size={"w": 1.0, "sigma_m": 0.1})
    see(world, 2, size={"w": 1.2, "sigma_m": 0.1})
    assert box_of(world).size["w"] == pytest.approx(1.1) and box_of(world).size_sigma_m == pytest.approx(0.1 / math.sqrt(2), abs=1e-6)


def test_a_yaw_is_resolved_through_the_yaw_of_the_look_that_saw_it():
    """A box 30 degrees anticlockwise of the robot's facing, seen from a body facing 90, points 120. In a look with no pose the yaw is
    as said, in that look's view frame."""
    world = World()
    see(world, 0, yaw=30, pose=FACING)
    found = box_of(world)
    assert found.frame == "map" and found.yaw_deg == pytest.approx(120.0) and found.yaw_sigma_deg is None
    viewed = World()
    viewed.run(T0 - 60, note="start")
    run = see(viewed, 0, yaw=30, at={"ahead_m": 2.0, "sigma_m": 0.1}, pose=None)
    assert box_of(viewed).frame == f"view-{run}" and box_of(viewed).yaw_deg == pytest.approx(30.0)


def test_a_yaw_is_fused_modulo_180_so_170_and_190_are_one_direction_not_a_bad_average_of_180():
    """A naive mean of 170 and 190 degrees is 180 and of 5 and 175 is 90; as directions of a box they are 0 and 0: 2 * 170 = 340 and
    2 * 190 = 380 = 20 average to 0, 2 * 5 = 10 and 2 * 175 = 350 average to 0."""
    for pair in ((170, 190), (5, 175), (175, -175)):
        world = World()
        for step, yaw in enumerate(pair):
            see(world, step, yaw=yaw)
        assert modulo_180(box_of(world).yaw_deg, 0.0) == pytest.approx(0.0, abs=1e-9), pair
    world = World()
    for step, yaw in enumerate((10, 20, 30)):
        see(world, step, yaw=yaw)
    assert box_of(world).yaw_deg == pytest.approx(20.0, abs=1e-9) and 0.0 <= box_of(world).yaw_deg < 180.0


def test_a_yaw_with_doubts_weighs_by_one_over_the_doubt_squared_and_an_unstated_doubt_takes_the_largest_stated():
    """10 degrees (doubt 1) and 20 degrees (doubt 3): weights 1 and 1/9, mean (10 + 20/9) / (10/9) = 11 degrees (for small angles), fused
    doubt 1/sqrt(1 + 1/9) = 0.9487. A 40 degrees estimate with no doubt takes 3, the largest stated, so it weighs 1/9 like the second."""
    world = World()
    see(world, 0, yaw=10, yaw_sigma=1)
    see(world, 1, yaw=20, yaw_sigma=3)
    found = box_of(world)
    assert found.yaw_deg == pytest.approx(11.0, abs=0.05) and found.yaw_sigma_deg == pytest.approx(1 / math.sqrt(1 + 1 / 9), abs=1e-9)
    plus = World()
    see(plus, 0, yaw=10, yaw_sigma=1)
    see(plus, 1, yaw=20, yaw_sigma=3)
    see(plus, 2, yaw=40)
    assert box_of(plus).yaw_sigma_deg == pytest.approx(1 / math.sqrt(1 + 2 / 9), abs=1e-9)
    none = World()
    see(none, 0, yaw=10)
    see(none, 1, yaw=30)
    assert box_of(none).yaw_deg == pytest.approx(20.0, abs=1e-9) and box_of(none).yaw_sigma_deg is None, "no doubt stated: an equal-weight mean, no doubt"


def test_a_yaw_doubt_adds_the_yaw_doubt_of_the_look_it_was_seen_from():
    world = World()
    see(world, 0, yaw=0, yaw_sigma=3, pose={**FACING, "yaw_sigma_deg": 4})
    assert box_of(world).yaw_sigma_deg == pytest.approx(5.0)


def test_a_thing_that_moved_keeps_only_the_yaw_it_had_since_and_a_mobile_thing_only_its_latest():
    moved = World()
    see(moved, 0, yaw=0, at={"x": 0.0, "y": 0.0, "sigma_m": 0.1})
    see(moved, 1, yaw=0, at={"x": 0.0, "y": 0.0, "sigma_m": 0.1})
    see(moved, 2, yaw=90, at={"x": 9.0, "y": 0.0, "sigma_m": 0.1})
    see(moved, 3, yaw=90, at={"x": 9.0, "y": 0.0, "sigma_m": 0.1})
    assert box_of(moved).yaw_deg == pytest.approx(90.0, abs=1e-9), "the yaws from before the move are of the old place"
    mobile = World()
    for step, yaw in enumerate((0, 10, 80)):
        see(mobile, step, yaw=yaw, dynamics="mobile", at={"x": float(step), "y": 0.0, "sigma_m": 0.1})
    assert box_of(mobile, T0 + 150).yaw_deg == pytest.approx(80.0)


def test_a_re_annotation_replaces_the_size_and_yaw_of_a_look_instead_of_fusing_a_second_estimate():
    world = World()
    first = see(world, 0, size={"w": 1.0, "sigma_m": 0.1}, yaw=0, yaw_sigma=2)
    world.again(first, seen=[{"id": BOX, "size_m": {"w": 2.0, "sigma_m": 0.1}, "yaw_deg": 40, "yaw_sigma_deg": 2}])
    found = box_of(world)
    assert found.size["w"] == pytest.approx(2.0) and found.size_sigma_m == pytest.approx(0.1)             # not (1.0 + 2.0) / 2
    assert found.yaw_deg == pytest.approx(40.0) and found.yaw_sigma_deg == pytest.approx(2.0)


def test_a_yaw_seen_from_a_look_with_no_facing_is_in_its_own_frame_and_never_fused_with_the_maps():
    """The yaw of a box is anticlockwise from the robot's facing, so a look that does not know its facing cannot say which way the box
    points in the map: its estimate stays in its view frame, and the map's box has only the yaws that can be turned."""
    world = World()
    see(world, 0, yaw=10)
    see(world, 1, yaw=80, pose={"x": 0, "y": 0})                                           # a body with a position and no yaw
    assert box_of(world).yaw_deg == pytest.approx(10.0)
