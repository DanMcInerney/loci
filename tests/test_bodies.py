"""Bodies, corridors and coverage (LEDGER-AND-MENTAL-MAP.md §3.1, `geometry`): the arithmetic behind `distance` and the three states.
Each test pins one geometric fact with a value worked by hand; the conventions of the frame itself are in test_geometry.py."""
from __future__ import annotations

import math

import pytest

from loci.geometry import (
    SAMPLES,
    Box,
    Cone,
    box_gap,
    box_gap_doubt,
    cone_reaches,
    contains,
    distance,
    has_body,
    in_corridor,
    point_gap,
    rotation,
)


def box(x=0.0, y=0.0, z=0.0, *, size=None, yaw=None, sigma=0.0, z_known=False, yaw_sigma=None, size_sigma=None) -> Box:
    return Box("map", (x, y, z), z_known, size, yaw, sigma, yaw_sigma, size_sigma)


PLANK = {"w": 2.0, "d": 1.0}


# --- the gap between two bodies ------------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("other, expected", [
    ((4.0, 0.0), 2.0),                                  # side by side: 4 between centres less the two half-widths
    ((4.0, 3.0), math.hypot(2.0, 2.0)),                 # past a corner: 2 along x and 3 - 1 = 2 along y
    ((1.5, 0.0), 0.0),                                  # overlapping
    ((2.0, 0.0), 0.0),                                  # touching
])
def test_the_gap_between_two_axis_aligned_boxes_is_the_distance_between_their_nearest_sides(other, expected):
    assert box_gap(box(size=PLANK), box(*other, size=PLANK)) == pytest.approx(expected)


def test_a_boxs_yaw_turns_its_footprint():
    # turned 90 degrees the 2 x 1 plank at (0, 3) spans y from 2 to 4, so it is 1.5 above a plank whose top is at y = 0.5; unturned it would be 2
    assert box_gap(box(size=PLANK), box(0.0, 3.0, size=PLANK, yaw=90.0)) == pytest.approx(1.5)
    assert box_gap(box(size=PLANK), box(0.0, 3.0, size=PLANK)) == pytest.approx(2.0)
    # at 45 degrees the lowest corner is 1 * sin 45 + 0.5 * cos 45 below the centre
    assert box_gap(box(size=PLANK), box(0.0, 3.0, size=PLANK, yaw=45.0)) == pytest.approx(2.5 - 1.5 * math.sqrt(0.5))


def test_two_boxes_that_cross_in_a_plus_overlap_though_no_corner_is_inside_the_other():
    bar = {"w": 4.0, "d": 0.2}
    assert box_gap(box(size=bar), box(size=bar, yaw=90.0)) == 0.0


def test_a_round_body_is_a_disc_and_meets_a_box_at_its_nearest_side():
    assert box_gap(box(size={"r": 1.0}), box(4.0, size={"r": 0.5})) == pytest.approx(2.5)
    assert box_gap(box(size={"r": 0.5}), box(3.0, size=PLANK)) == pytest.approx(1.5)


def test_in_3d_the_gaps_between_footprints_and_between_heights_add_in_quadrature():
    tall = {"w": 2.0, "d": 2.0, "h": 2.0}
    # same footprint: 5 - 1 - 2 (two half-heights) = 2 apart vertically; 4 along x less the two half-widths = 2 horizontally
    assert box_gap(box(z=1.0, size=tall, z_known=True), box(z=5.0, size=tall, z_known=True), three_d=True) == pytest.approx(2.0)
    assert box_gap(box(z=1.0, size=tall, z_known=True), box(4.0, z=5.0, size=tall, z_known=True), three_d=True) == pytest.approx(math.hypot(2.0, 2.0))
    assert box_gap(box(z=1.0, size=tall, z_known=True), box(4.0, z=5.0, size=tall, z_known=True), three_d=False) == pytest.approx(2.0)


def test_a_body_with_only_a_radius_is_a_ball_in_3d_and_a_disc_on_the_ground():
    ball, other = box(size={"r": 0.5}, z_known=True), box(0.0, 3.0, 4.0, size={"r": 0.5}, z_known=True)
    assert box_gap(ball, other, three_d=True) == pytest.approx(4.0)         # 5 between centres less two radii
    assert box_gap(ball, other, three_d=False) == pytest.approx(2.0)        # 3 on the ground less two radii


def test_a_size_that_cannot_draw_a_body_gives_no_gap_rather_than_a_guess():
    assert box_gap(box(size={"w": 2.0}), box(4.0, size=PLANK)) is None                   # a width alone
    assert box_gap(box(), box(4.0, size=PLANK)) is None                                  # no size at all
    assert box_gap(box(size=PLANK), box(4.0, size=PLANK), three_d=True) is None          # no height for 3D
    assert not has_body(box(size={"h": 1.0})) and has_body(box(size={"r": 1.0}), three_d=True) and not has_body(box(size=PLANK), three_d=True)


# --- what a body contains ----------------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("yaw", [None, 0.0, 30.0, 45.0, 90.0, 135.0, 270.0])
def test_a_point_is_in_a_rect_when_it_is_within_its_half_sides_along_the_rects_own_axes(yaw):
    """A 4 by 2 rect at (10, 5), turned by `yaw` (None: unstated, w along x): the point at (u, v) along and across its own axes is
    placed in the world by the plain rotation, and is in exactly when |u| <= 2 and |v| <= 1."""
    rect = box(10.0, 5.0, size={"w": 4.0, "d": 2.0}, yaw=yaw)
    c, s = math.cos(math.radians(yaw or 0.0)), math.sin(math.radians(yaw or 0.0))
    for u, v, inside in ((0.0, 0.0, True), (1.9, 0.9, True), (-1.9, -0.9, True), (2.1, 0.0, False), (-2.1, 0.0, False),
                         (0.0, 1.1, False), (0.0, -1.1, False), (1.9, 1.1, False), (2.1, 0.9, False)):
        assert contains(rect, 10.0 + c * u - s * v, 5.0 + s * u + c * v) is inside, (u, v)


def test_a_corridor_turned_45_degrees_holds_what_is_on_its_axis_and_not_what_is_beside_it():
    corridor = box(size={"w": 10.0, "d": 1.0, "h": 3.0}, yaw=45.0)
    assert contains(corridor, 3.0, 3.0) and contains(corridor, -3.0, -3.0)          # on the axis, 4.2 m from the centre, under its 5 m half-length
    assert not contains(corridor, 4.0, 0.0) and not contains(corridor, 0.0, 4.0)    # 2.8 m off the axis, over its 0.5 m half-width
    assert not contains(corridor, 3.6, 3.6)                                         # on the axis, 5.1 m along: past its end


def test_a_round_body_holds_what_is_within_its_radius_whatever_its_yaw():
    disc = box(10.0, 10.0, size={"r": 3.0}, yaw=30.0)
    assert contains(disc, 12.0, 12.0) and contains(disc, 13.0, 10.0) and not contains(disc, 12.2, 12.2) and not contains(disc, 10.0, 13.1)


def test_a_body_whose_size_draws_none_holds_nothing_not_even_its_own_centre():
    assert not contains(box(size={"w": 4.0}), 0.0, 0.0) and not contains(box(size={"h": 2.0}), 0.0, 0.0) and not contains(box(), 0.0, 0.0)


def test_distance_is_3d_or_between_projections_on_the_ground():
    assert distance((0.0, 0.0, 0.0), (3.0, 4.0, 12.0)) == pytest.approx(13.0)
    assert distance((0.0, 0.0, 0.0), (3.0, 4.0, 12.0), three_d=False) == pytest.approx(5.0)


# --- the doubt of a gap ----------------------------------------------------------------------------------------------------------------

def test_the_doubt_of_a_gap_is_sampled_the_same_every_time_and_is_zero_for_exact_boxes():
    a, b = box(size=PLANK, sigma=0.3), box(4.0, size=PLANK, sigma=0.4)
    assert box_gap_doubt(a, b) == box_gap_doubt(a, b)
    assert box_gap_doubt(box(size=PLANK), box(4.0, size=PLANK)) == (2.0, 0.0)


def test_far_apart_boxes_have_the_doubt_of_the_difference_of_their_places():
    # the gap along x moves with the two centres, so its doubt is hypot(0.3, 0.4) = 0.5, to the accuracy of SAMPLES draws (about 1/sqrt(2n))
    gap, doubt = box_gap_doubt(box(size=PLANK, sigma=0.3), box(8.0, size=PLANK, sigma=0.4))
    assert gap == pytest.approx(6.0)                                 # the best estimate, not a mean of the draws
    assert doubt == pytest.approx(0.5, rel=4.0 / math.sqrt(2 * SAMPLES))


def test_a_boxs_size_doubt_and_yaw_doubt_widen_the_gap_doubt():
    # gap = dx - wA / 2 - wB / 2: each width off by 0.2 moves it by 0.1 each way, hypot(0.1, 0.1) together
    sized = box_gap_doubt(box(size=PLANK, size_sigma=0.2), box(8.0, size=PLANK, size_sigma=0.2))
    assert sized[1] == pytest.approx(math.hypot(0.1, 0.1), rel=0.15)
    # a long plank turned by a doubtful yaw swings its end towards or away from its neighbour
    assert box_gap_doubt(box(size={"w": 4.0, "d": 0.2}, yaw=0.0, yaw_sigma=20.0), box(8.0, size=PLANK, yaw=0.0))[1] > 0.05


def test_a_stated_height_matters_to_the_doubt_only_when_3d_is_asked_for():
    a, b = box(size={"r": 0.5}, sigma=0.3, z_known=True), box(0.0, 0.0, 6.0, size={"r": 0.5}, sigma=0.3, z_known=True)
    assert box_gap_doubt(a, b, three_d=True)[0] == pytest.approx(5.0)
    assert box_gap_doubt(a, b, three_d=False)[0] == 0.0              # the same discs, one above the other, overlap on the ground


# --- a place and a body ----------------------------------------------------------------------------------------------------------------

def test_a_point_is_0_inside_a_body_and_its_distance_to_the_nearest_side_outside():
    plank = box(size=PLANK)
    assert point_gap(plank, (0.5, 0.2, 0.0)) == 0.0
    assert point_gap(plank, (2.0, 0.0, 0.0)) == pytest.approx(1.0)
    assert point_gap(box(4.0, 1.0), (4.0, 3.0, 0.0)) == pytest.approx(2.0)               # no size: the distance to the centre


def test_a_point_is_measured_in_3d_only_when_both_it_and_the_box_have_a_height():
    tall = box(z=1.0, size={"w": 2.0, "d": 2.0, "h": 2.0}, z_known=True)
    assert point_gap(tall, (0.0, 0.0, 4.0), point_z_known=True) == pytest.approx(2.0)    # 4 - 1 (the centre) - 1 (half the height)
    assert point_gap(tall, (0.0, 0.0, 4.0), point_z_known=False) == 0.0                  # a point with no height is above the footprint
    assert point_gap(box(z=1.0, size={"w": 2.0, "d": 2.0}, z_known=True), (0.0, 0.0, 4.0)) == 0.0   # a box with no height is a footprint


# --- corridors and cones ---------------------------------------------------------------------------------------------------------------

def test_a_corridor_runs_from_its_start_along_its_yaw_for_its_length_and_half_its_width_either_side():
    start = (1.0, 1.0, 0.0)                                           # yaw 90: up the page; 3 m long, 1 m wide
    assert in_corridor(start, 90.0, 3.0, 1.0, (1.0, 3.0, 0.0))
    assert in_corridor(start, 90.0, 3.0, 1.0, (1.49, 3.0, 0.0)) and in_corridor(start, 90.0, 3.0, 1.0, (0.51, 3.99, 0.0))   # just inside
    for outside in ((1.51, 3.0, 0.0), (1.0, 4.01, 0.0), (1.0, 0.99, 0.0)):                                                  # beside, beyond, behind
        assert not in_corridor(start, 90.0, 3.0, 1.0, outside)
    assert in_corridor(start, 90.0, 3.0, 1.0, (1.0, 3.0, 9.0))        # a corridor states no height


def test_a_cone_reaches_a_place_when_any_point_within_the_radius_is_inside_it():
    cone = Cone((0.0, 0.0, 0.0), rotation(0.0), hfov_deg=60.0, range_m=5.0)
    assert not cone_reaches(cone, (4.0, 3.0, 0.0))                    # 36.9 degrees off the axis: outside +-30
    assert cone_reaches(cone, (4.0, 3.0, 0.0), 1.0)                   # (4, 2) is 26.6 degrees off: inside
    assert not cone_reaches(cone, (4.0, 3.0, 0.0), 0.5)               # nothing within half a metre is inside
    assert cone_reaches(cone, (5.5, 0.0, 0.0), 1.0) and not cone_reaches(cone, (5.5, 0.0, 0.0), 0.4)   # the range ends at 5
    assert not cone_reaches(cone, (7.0, 0.0, 0.0), 1.0)               # a ball wholly past the range
    assert cone_reaches(cone, (-0.5, 0.0, 0.0), 1.0) and not cone_reaches(cone, (-0.5, 0.0, 0.0), 0.4)   # the apex inside the ball counts
