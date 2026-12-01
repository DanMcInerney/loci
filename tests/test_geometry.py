"""The frame and angle conventions every stage 1 lane shares (LEDGER-AND-MENTAL-MAP.md §2.1, `geometry`). Each test pins one
convention an agent relies on when it writes a pose or a mount; flipping a sign in `rotation` fails at least one of them, and no
other test owns these conventions."""
from __future__ import annotations

import math

import pytest

from loci.geometry import Cone, apply, attitude, compose, level, rotation


def close(a, b, tol=1e-9):
    return all(abs(x - y) <= tol for x, y in zip(a, b, strict=True))


def test_yaw_turns_anticlockwise_so_ninety_is_left():
    # an agent facing yaw 90 that writes "2 m ahead" means +y; a clockwise yaw would put it at -y
    assert close(level(90.0, ahead=2.0), (0.0, 2.0, 0.0))
    assert close(apply(rotation(90.0), (1.0, 0.0, 0.0)), (0.0, 1.0, 0.0))


def test_level_offsets_ignore_pitch_and_keep_up_as_given():
    # "3 m ahead, 1 m left, 15 m down" from a body at yaw 0 is exactly that offset, whatever its camera's pitch
    assert close(level(0.0, ahead=3.0, left=1.0, up=-15.0), (3.0, 1.0, -15.0))


def test_pitch_is_positive_looking_up():
    # the negative of ROS REP 103's pitch: agents say "looking down 30 degrees" as pitch -30
    axis = apply(rotation(0.0, 30.0), (1.0, 0.0, 0.0))
    assert axis[2] == pytest.approx(math.sin(math.radians(30.0)))
    assert apply(rotation(0.0, -30.0), (1.0, 0.0, 0.0))[2] < 0


def test_roll_is_positive_right_side_down():
    right = apply(rotation(0.0, 0.0, 10.0), (0.0, -1.0, 0.0))
    assert right[2] < 0


def test_rotations_apply_yaw_then_pitch_then_roll():
    # Z-Y-X: a camera pitched down 60 on a body at yaw 270 looks right (-y) and down; another order would aim it elsewhere
    axis = apply(rotation(270.0, -60.0), (1.0, 0.0, 0.0))
    assert close(axis, (0.0, -0.5, -math.sin(math.radians(60.0))))


@pytest.mark.parametrize("angles", [(0.0, 0.0, 0.0), (90.0, 0.0, 0.0), (270.0, -60.0, 0.0), (33.0, 12.0, -7.0), (190.0, -80.0, 25.0)])
def test_attitude_reads_back_the_angles_a_rotation_was_built_from(angles):
    yaw, pitch, roll = attitude(rotation(*angles))
    assert (yaw, pitch, roll) == pytest.approx((angles[0] % 360.0, angles[1], angles[2]), abs=1e-9)


def test_a_mount_is_carried_by_the_body_pose():
    # a front camera 0.15 m ahead of a body at (1, 2, 0) facing left sits at (1, 2.15, 0) and still looks left and down
    apex, rot = compose((1.0, 2.0, 0.0), rotation(90.0), (0.15, 0.0, 0.0), rotation(0.0, -10.0))
    assert close(apex, (1.0, 2.15, 0.0))
    yaw, pitch, _ = attitude(rot)
    assert (yaw, pitch) == pytest.approx((90.0, -10.0))


def test_a_cone_holds_what_lies_within_its_fields_of_view_and_range():
    cone = Cone((0.0, 0.0, 0.0), rotation(0.0), hfov_deg=90.0, vfov_deg=60.0, range_m=6.0)
    assert cone.contains((3.0, 2.9, 0.0))                 # 44 degrees left of the axis
    assert not cone.contains((3.0, 3.1, 0.0))             # 46 degrees: outside the horizontal field
    assert not cone.contains((3.0, 0.0, 2.0))             # 34 degrees up: outside the vertical field
    assert not cone.contains((6.5, 0.0, 0.0))             # past the range
    assert not cone.contains((-1.0, 0.0, 0.0))            # behind


def test_a_camera_frame_is_a_pinhole_pyramid_so_the_side_edges_do_not_admit_points_above_the_frame():
    """90 x 60 degrees: the frame is 1 wide and 0.577 high for each metre ahead. A point 9 across and 7 up at 10 ahead is 27.5 degrees above the
    horizontal (an angular test of the elevation would admit it) but 0.7 up per metre ahead, past the frame's 0.577."""
    cone = Cone((0.0, 0.0, 0.0), rotation(0.0), hfov_deg=90.0, vfov_deg=60.0)
    assert not cone.contains((10.0, 9.0, 7.0))
    assert cone.contains((10.0, 9.0, 5.0)) and cone.contains((10.0, 9.9, 5.7)) and not cone.contains((10.0, 10.1, 0.0))


def test_a_view_of_180_degrees_or_more_is_read_as_angles_not_as_a_frame():
    wide = Cone((0.0, 0.0, 0.0), rotation(0.0), hfov_deg=200.0)
    assert wide.contains((-0.1, 1.0, 0.0)) and not wide.contains((-1.0, 1.0, 0.0))      # 95.7 degrees off the axis of +-100; then 135


def test_a_cone_without_vertical_field_or_range_bounds_only_the_horizontal():
    cone = Cone((0.0, 0.0, 1.0), rotation(0.0), hfov_deg=360.0)
    assert cone.contains((-50.0, 0.1, 30.0))              # a full circle, every height, any distance
