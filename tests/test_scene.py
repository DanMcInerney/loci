"""The scene's pure parts (LEDGER-AND-MENTAL-MAP.md §5): how times are written, how long lists are thinned, which grid spacing a map gets, and
which ground a sensor's cone covers in the coverage bitmask. Each has expected values worked out by hand, not by the code under test; the
scene as a whole, from a real place, is tested through the API in test_explore.py."""
from __future__ import annotations

import base64
from itertools import pairwise

import pytest

from loci import scene
from loci.geometry import rotation
from loci.looks import View


def covered(grid: dict, x: float, y: float) -> bool:
    """Whether the coverage grid holds the point (x, y): its cell's bit, least significant bit first, row-major from the origin."""
    col = int((x - grid["origin"][0]) // grid["cell_m"])
    row = int((y - grid["origin"][1]) // grid["cell_m"])
    assert 0 <= col < grid["cols"] and 0 <= row < grid["rows"], f"({x}, {y}) is outside the grid"
    n = row * grid["cols"] + col
    return bool(base64.b64decode(grid["covered"])[n >> 3] >> (n & 7) & 1)


def view(apex=(0.0, 0.0, 0.3), yaw=0.0, pitch=0.0, hfov=90.0, vfov=60.0, range_m=3.0) -> View:
    return View("front", apex, yaw, pitch, 0.0, hfov, vfov, range_m)


def test_a_time_is_written_to_the_millisecond_and_never_before_the_moment():
    """A look's stamp, asked back as `as_of`, must include that look: the stamp rounds up to the millisecond, never down.
    Regression: truncating would drop a look at 12.0004 s from the map drawn at its own timeline tick."""
    assert scene.iso_ms(1_797_000_000.0) == "2026-12-11T14:40:00.000Z"
    assert scene.iso_ms(1_797_000_000.0004) == "2026-12-11T14:40:00.001Z"
    assert scene.iso_ms(1_797_000_000.9996) == "2026-12-11T14:40:01.000Z"


def test_a_long_list_is_thinned_evenly_keeping_the_first_and_the_latest():
    """The track and the looks are thinned to at most 2,000 with the first and latest kept (§5). Regression: a plain slice would lose the
    latest pose, which is where the body's footprint is drawn."""
    items = list(range(5_001))
    thinned = scene.thin(items, 2_000)
    assert len(thinned) == 2_000 and thinned[0] == 0 and thinned[-1] == 5_000
    assert thinned == sorted(set(thinned))
    gaps = {b - a for a, b in pairwise(thinned)}
    assert gaps <= {2, 3}                                    # 5,000 steps over 1,999 gaps: 2.5 apiece
    assert scene.thin([1, 2, 3], 2_000) == [1, 2, 3]


@pytest.mark.parametrize(("extent", "grid"), [(2.0, 0.1), (10.0, 0.1), (10.5, 1.0), (100.0, 1.0), (100.5, 10.0), (5_000.0, 10.0)])
def test_the_ground_grid_is_the_finest_spacing_that_draws_at_most_a_hundred_lines(extent, grid):
    """§5: 0.1, 1 or 10 m, "whichever gives 10 to 100 lines across". Regression: a fixed spacing would turn a 2 km map into a black slab."""
    assert scene.grid_for(extent) == grid


def test_coverage_holds_the_cells_a_cone_holds_and_no_others():
    """A sensor at 0.3 m facing +x with a 90 degree field of view and 3 m range covers a wedge, at the floor or at its own height.
    Regression: a wrong bit order, row order or origin would shade the wrong ground in the explorer."""
    low, high = [-4.0, -4.0, 0.0], [4.0, 4.0, 2.0]
    grid = scene.coverage([view()], low, high)
    assert grid["cols"] * grid["rows"] <= 256 * 256 and grid["origin"] == [-4.0, -4.0]
    assert covered(grid, 2.0, 0.0) and covered(grid, 1.5, 1.0) and covered(grid, 1.5, -1.0)
    assert not covered(grid, -2.0, 0.0)                      # behind it
    assert not covered(grid, 0.5, 2.0)                       # 76 degrees off the axis: outside a 45 degree half-angle
    assert not covered(grid, 3.5, 0.0)                       # past the 3 m range
    assert not covered(grid, 0.0, -3.0)


def test_an_unbounded_range_covers_to_the_edge_of_the_box_and_a_turned_sensor_turns_the_wedge():
    low, high = [-4.0, -4.0, 0.0], [4.0, 4.0, 2.0]
    far = scene.coverage([view(range_m=None)], low, high)
    assert covered(far, 3.8, 0.0) and not covered(far, -3.8, 0.0)
    left = scene.coverage([view(yaw=90.0)], low, high)       # yaw 90 is left: +y
    assert covered(left, 0.0, 2.0) and not covered(left, 2.0, 0.0) and not covered(left, 0.0, -2.0)


def test_a_camera_looking_straight_down_covers_the_floor_under_it_and_not_the_plane_at_its_own_height():
    """A nadir camera at 2 m with a 40 degree field of view holds the floor in a disc under it, not the plane at its own height beyond."""
    down = View("nadir", (0.0, 0.0, 2.0), 0.0, -90.0, 0.0, 40.0, 40.0, None)
    assert rotation(0.0, -90.0)[2][0] == pytest.approx(-1.0)                    # pitch -90 looks straight down
    grid = scene.coverage([down], [-4.0, -4.0, 0.0], [4.0, 4.0, 2.0])
    assert covered(grid, 0.2, 0.2) and covered(grid, 0.5, 0.0)                   # inside the 20 degree half-angle at 2 m: radius 0.73 m
    assert not covered(grid, 1.5, 0.0) and not covered(grid, 0.0, -2.5)


def test_many_views_make_coarser_cells_not_a_slower_scene():
    """The cell grows with the cost of testing every view, never past 256 by 256 cells: a place with thousands of looks stays quick.
    Regression: a fixed fine grid would take minutes at 1,000 unbounded looks."""
    views = [view(apex=(i * 0.05, 0.0, 0.3), range_m=None) for i in range(800)]
    grid = scene.coverage(views, [-5.0, -5.0, 0.0], [45.0, 5.0, 2.0])
    assert grid["cols"] <= 256 and grid["rows"] <= 256
    assert grid["cell_m"] > 50.0 / 256                       # coarser than the nominal cell
