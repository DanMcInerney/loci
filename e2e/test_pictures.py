"""The map picture (LMM-PLAN §2.2) through a real `loci serve`: `view {"map": true}` returns one PNG of three panels one under the other (from
above, from behind, from the right) of the same beliefs, centred on the robot in its own axes, on a thing or on a look in map axes. One
scenario is played once per worker (`@cache`); every expected pixel is computed here from what the scenario planted and the reply's own
scale, panels and centre, and the picture is decoded by a PNG reader written here from the specification.

The robot is at the origin facing +x at 09:00 (k0) and at (1, 0) facing +y at 09:05 (k1), both looking 90 degrees wide to 8 m. At k0 it
saw a sofa 3 m ahead (2 by 0.9 m, no height), a lamp 2 m to its left (0.3 by 0.3 m, 1.5 m tall from the floor), a tree 30 m ahead and a
cat with no place, a bench behind it (2 by 0.4 m, turned 30 degrees, 0.6 m tall from 0.6 m up), and said it was in the kitchen (a space
with no extent); it also saw a hall (4 by 3 m) that the stool then stood in. At k1 it saw a mug 1 m ahead and a stool (a disc) 2 m ahead
and 1.5 m to its right, and said a corridor 2 m ahead and 1 m wide was free. Small places beside it have no body, no sensor or a
thing that has gone."""
from __future__ import annotations

import atexit
import itertools
import math
import re
import shutil
import struct
import tempfile
import time
import zlib
from functools import cache
from pathlib import Path

import pytest
from loci_stdio import connect, run, serve_argv

from loci import raster

pytestmark = pytest.mark.xdist_group("pictures")

DAY = "2026-12-14T"
AS_OF = DAY + "09:06:00Z"
SETUP = {"body": {"r": 0.2, "h": 0.5}, "sensors": {"front": {"hfov_deg": 90, "vfov_deg": 60, "range_m": 8}}}
FRAME = b"\x89PNG\r\n\x1a\ntiny "                  # a stand-in frame (loci never decodes one); a look's file is this and its name
ROBOT = (1.0, 0.0, 90.0)                         # where the robot stood at k1: x, y, yaw_deg
BENCH = (-2.0, -4.0, 0.9, 1.0, 0.2, 30.0)        # the bench: map x, y, height of its middle, half w, half d, yaw (map, since k0 faced +x)
BLACK, FOG, HATCH, GRID, FREE, FAN, GONE, INK = (0, 0, 0), (222, 222, 222), (198, 198, 198), (205, 212, 226), (190, 232, 190), (40, 90, 220), (190, 190, 190), (30, 30, 30)
_ROOTS: list[Path] = []
atexit.register(lambda: [shutil.rmtree(root, ignore_errors=True) for root in _ROOTS])


def seen(kind: str, ahead: float | None = None, left: float = 0.0, up: float | None = None, size: dict | None = None, **more) -> dict:
    thing: dict = {"id": "new", "kind": kind, **more}
    if ahead is not None:
        thing["at"] = {"ahead_m": ahead, "left_m": left, "sigma_m": 0.1, **({} if up is None else {"up_m": up})}
    if size is not None:
        thing["size_m"] = size
    return thing


def png_pixels(png: bytes) -> tuple[int, int, list[bytes]]:
    """(width, height, rows of RGB bytes) of an 8-bit RGB PNG with filter 0 rows, every chunk's CRC checked."""
    assert png[:8] == b"\x89PNG\r\n\x1a\n"
    pos, idat, header = 8, b"", b""
    while pos < len(png):
        length, kind = struct.unpack(">I4s", png[pos:pos + 8])
        body = png[pos + 8:pos + 8 + length]
        assert struct.unpack(">I", png[pos + 8 + length:pos + 12 + length])[0] == zlib.crc32(kind + body)
        header, idat = (body, idat) if kind == b"IHDR" else (header, idat + body if kind == b"IDAT" else idat)
        pos += 12 + length
    width, height, *rest = struct.unpack(">IIBBBBB", header)
    assert rest == [8, 2, 0, 0, 0]
    raw = zlib.decompress(idat)
    stride = 1 + 3 * width
    assert all(raw[j * stride] == 0 for j in range(height))
    return width, height, [raw[j * stride + 1:(j + 1) * stride] for j in range(height)]


def pixel(png: bytes, x: float, y: float) -> tuple[int, int, int]:
    _, _, rows = png_pixels(png)
    return tuple(rows[int(y)][int(x) * 3:int(x) * 3 + 3])                          # type: ignore[return-value]


def warm(rgb: tuple[int, int, int]) -> bool:
    """Whether a pixel is in the orange of a movable thing (the grid is bluish, the fog and the page grey or white)."""
    return rgb[0] > rgb[2] + 20


def panel(data: dict, axis: str) -> dict:
    return next(p for p in data["panels"] if p["axis"] == axis)


def land(data: dict, axis: str, right_m: float, up_m: float) -> tuple[float, float]:
    """The pixel `right_m` and `up_m` metres from the middle of a panel."""
    x0, y0, x1, y1 = panel(data, axis)["box"]
    return (x0 + x1) / 2 + right_m / data["metres_per_px"], (y0 + y1) / 2 - up_m / data["metres_per_px"]


def in_axes(pose: tuple[float, float, float], x: float, y: float) -> tuple[float, float]:
    """(ahead, left) of a map point for a robot at `pose` (x, y, yaw_deg): the offset turned into the body's axes."""
    dx, dy, yaw = x - pose[0], y - pose[1], math.radians(pose[2])
    return dx * math.cos(yaw) + dy * math.sin(yaw), -dx * math.sin(yaw) + dy * math.cos(yaw)


def robot_axes(x: float, y: float) -> tuple[float, float]:
    """(ahead, left) of a map point for the robot at k1."""
    return in_axes(ROBOT, x, y)


def expect_px(data: dict, axis: str, ahead: float, left: float, up: float) -> tuple[float, float]:
    """Where a point of the robot's axes lands (z_mid is where the side panels are centred vertically)."""
    z_mid = data["centre"]["z_mid"]
    return {"z": land(data, "z", -left, ahead), "x": land(data, "x", -left, up - z_mid), "y": land(data, "y", ahead, up - z_mid)}[axis]


def close(got, want, within: float = 1.0) -> bool:
    return abs(got[0] - want[0]) <= within and abs(got[1] - want[1]) <= within


def labels(png: bytes, data: dict, axis: str) -> dict[str, tuple[int, int, int, int]]:
    """Where each drawn thing's label is in a panel, found by its handle's glyphs (the font is `loci.raster`'s) in the label ink: the cell
    (x0, y0, x1, y1, half-open) its text fills; a thing with no label there is left out."""
    x0, y0, x1, y1 = panel(data, axis)["box"]
    _, _, rows = png_pixels(png)
    ink = {(x, y) for y in range(y0, y1) for x in range(x0, x1) if tuple(rows[y][x * 3:x * 3 + 3]) == INK}
    found = {}
    for item in data["drawn"]:
        text = item["id"]
        lit = [(n * raster.ADVANCE + col, row) for n, char in enumerate(text) for row, bits in enumerate(raster.glyph(char))
               for col in range(raster.GLYPH_W) if bits >> (raster.GLYPH_W - 1 - col) & 1]
        for px, py in sorted(ink):
            ox, oy = px - lit[0][0], py - lit[0][1]
            if all((ox + dx, oy + dy) in ink for dx, dy in lit):
                found[item["id"]] = (ox, oy, ox + len(text) * raster.ADVANCE - 1, oy + raster.GLYPH_H)
                break
    return found


async def scenario(root: Path) -> dict:
    out: dict = {}
    place, files = root / "place", root / "files"
    files.mkdir()
    for name in ("k0.png", "k1.png"):
        (files / name).write_bytes(FRAME + name.encode())
    async with connect(serve_argv(place, files)) as s:
        k0 = await s.call("remember", {"files": ["k0.png"], "time": DAY + "09:00:00Z", "setup": SETUP, "region": "kitchen", "detail": True, "seen": [
            seen("sofa", 3, size={"w": 2, "d": 0.9, "h": 0.8}), seen("lamp", 0, 2, up=0.75, size={"w": 0.3, "d": 0.3, "h": 1.5}),
            seen("tree", 30), seen("cat"), seen("room", 4, -3, size={"w": 4, "d": 3, "h": 2.5}, name="hall", dynamics="fixed"),
            seen("bench", BENCH[0], BENCH[1], up=BENCH[2], size={"w": 2 * BENCH[3], "d": 2 * BENCH[4], "h": 0.6}, yaw_deg=BENCH[5])]})
        k1 = await s.call("remember", {"files": ["k1.png"], "time": DAY + "09:05:00Z", "detail": True,
                                       "pose": {"x": ROBOT[0], "y": ROBOT[1], "yaw_deg": ROBOT[2], "sigma_m": 0.05},
                                       "free": [{"ahead_m": 2, "width_m": 1}],
                                       "seen": [seen("mug", 1), seen("stool", 2, -1.5, size={"r": 0.3}, **{"in": "hall"})]})
        assert k0.error is None and k1.error is None, (k0.error, k1.error)
        out["k0"], out["k1"] = k0.data["observation"], k1.data["observation"]
        out["sofa"], out["lamp"], out["tree"], out["cat"], out["hall"], out["bench"] = k0.data["handles"][:6]
        out["mug"], out["stool"] = k1.data["handles"][:2]
        out["kitchen"] = next(c["handle"] for c in k0.data["created"] if c["name"] == "kitchen")
        ask = {"map": True, "as_of": AS_OF, "detail": True}
        out["steered"] = await s.call("view", {**ask, "radius_m": 10})
        out["again"] = await s.call("view", {**ask, "radius_m": 10})
        out["all"] = await s.call("view", ask)
        out["sofa_centre"] = await s.call("view", {**ask, "near": out["sofa"]})
        out["k0_centre"] = await s.call("view", {**ask, "near": "k0.png"})
        out["early"] = await s.call("view", {"map": True, "as_of": DAY + "09:02:00Z", "detail": True})
        out["cat_centre"] = await s.call("view", {**ask, "near": out["cat"]})
        out["small"] = await s.call("view", {**ask, "radius_m": 1.5})
        started = time.perf_counter()
        out["tiny"] = await s.call("view", {**ask, "radius_m": 1e-5})
        out["tiny_secs"] = time.perf_counter() - started
        out["recalled"] = {}
        for handle in sorted(set(re.findall(r"\b[a-z]+-[0-9a-f]{4,6}\b", "\n".join(line for line in out["steered"].text.splitlines()
                                                                                 if line.startswith(("Drawn", "Not drawn", "Height", "Spaces")))))):
            out["recalled"][handle] = await s.call("recall", {"id": handle, "as_of": AS_OF})
        out["both"] = await s.call("view", {"look": "k0.png", "map": True})
        out["none"] = await s.call("view", {})
        out["map_files"] = await s.call("view", {"map": True, "files": ["k0.png"]})
        out["look_near"] = await s.call("view", {"look": "k0.png", "near": "self"})
        out["nothing_such"] = await s.call("view", {"map": True, "near": "nothing such"})
        out["map_false"] = await s.call("view", {"map": False, "look": "k0.png"})
    async with connect(serve_argv(place, recorded=True)) as agent:
        out["recorded"] = await agent.call("view", {"map": True, "as_of": AS_OF, "radius_m": 10, "detail": True})
        out["recorded_tools"] = [tool for tool in agent.tools if tool["name"] == "view"]
    async with connect(serve_argv(root / "empty")) as empty:
        out["empty_self"] = await empty.call("view", {"map": True, "near": "self"})
        out["empty"] = await empty.call("view", {"map": True, "detail": True})
    out.update(await small_places(root))
    return out


async def small_places(root: Path) -> dict:
    """Places that hold one thing the main scenario does not: a robot with no body and no sensor that moved three times (the track, the
    pose marker, no fog), one whose pose states no yaw, and a spill that left."""
    out: dict = {}
    small = root / "small"
    small.mkdir()
    for name in ("a.png", "b.png", "c.png"):
        (small / name).write_bytes(FRAME + name.encode())
    track = [(0.0, 0.0, 0.0), (2.0, 0.0, 0.0), (2.0, 2.0, 90.0)]                      # x, y, yaw of the three looks of `bare`
    async with connect(serve_argv(root / "bare", small)) as s:
        for n, (x, y, yaw) in enumerate(track):
            r = await s.call("remember", {"files": ["abc"[n] + ".png"], "time": DAY + f"09:0{n}:00Z", "pose": {"x": x, "y": y, "yaw_deg": yaw, "sigma_m": 0.05}})
            assert r.error is None, r.error
        out["bare"] = await s.call("view", {"map": True, "detail": True})
        out["bare_pose"] = track[-1]
    async with connect(serve_argv(root / "faceless", small)) as s:
        r = await s.call("remember", {"files": ["a.png"], "time": DAY + "09:00:00Z", "pose": {"x": 2.0, "y": 1.0, "sigma_m": 0.05}})
        assert r.error is None, r.error
        out["faceless"] = await s.call("view", {"map": True, "detail": True, "radius_m": 2})
    async with connect(serve_argv(root / "ghost", small)) as s:
        k0 = await s.call("remember", {"files": ["a.png"], "time": DAY + "09:00:00Z", "setup": SETUP, "detail": True, "seen": [
            seen("spill", 2, 0.5, size={"w": 0.6, "d": 0.4, "h": 0.01}, dynamics="transient"), seen("box", 3, -1, up=0.3, size={"w": 0.5, "d": 0.5, "h": 0.6})]})
        r = await s.call("remember", {"files": ["b.png"], "time": DAY + "12:00:00Z", "pose": {"x": 0.0, "y": 0.0, "yaw_deg": 0.0, "sigma_m": 0.05}})
        assert k0.error is None and r.error is None, (k0.error, r.error)
        out["spill"], out["box"] = k0.data["handles"]
        out["ghost"] = await s.call("view", {"map": True, "detail": True, "radius_m": 5})
        out["ghost_far"] = await s.call("view", {"map": True, "detail": True, "radius_m": 1})
    return out


@cache
def played() -> dict:
    root = Path(tempfile.mkdtemp(prefix="loci-pictures-"))
    _ROOTS.append(root)
    return run(scenario(root))


def test_the_map_is_one_png_of_three_panels_centred_on_the_robot_in_its_own_axes():
    # Contract (§2.2): one image of three panels (above, behind, right) at one scale; the robot's axes are ahead, left and up, so a
    # thing 1 m ahead is above the middle from above, one on the robot's right is right of it, one on its left left of it. Regression
    # caught: a panel mirrored or turned, a thing drawn in map axes in a robot-centred picture.
    t = played()["steered"]
    assert t.error is None, t.error
    assert len(t.images) == 1 and t.images[0][0] == "image/png"
    width, height, _ = png_pixels(t.images[0][1])
    data = t.data
    assert data["image"] == {"media_type": "image/png", "width": width, "height": height} and width == 480
    assert [p["axis"] for p in data["panels"]] == ["z", "x", "y"] and data["panels"][0]["box"] == [0, 16, 480, 496]
    assert data["centre"]["of"] == "self" and data["centre"]["look"] == played()["k1"] and data["centre"]["axes"] == "self"
    assert data["centre"]["map"] == {"x": 1.0, "y": 0.0, "z": 0.0, "yaw_deg": 90.0} and data["radius_m"] == 10.0
    assert data["metres_per_px"] == pytest.approx(20 / 480, abs=1e-6)
    drawn = {item["id"]: item for item in data["drawn"]}
    planted = {"mug": (1, 1, None), "sofa": (3, 0, None), "lamp": (0, 2, 0.75), "stool": (1 + 1.5, 2, None), "bench": BENCH[:3]}   # map x, y, height
    for kind, (x, y, height) in planted.items():
        ahead, left = robot_axes(x, y)
        item = drawn[played()[kind]]
        assert item["at"] == [pytest.approx(ahead, abs=1e-3), pytest.approx(left, abs=1e-3), None if height is None else pytest.approx(height, abs=1e-3)]
        for axis in "zxy":
            want = expect_px(data, axis, ahead, left, 0.0 if height is None else height)
            assert close(item["px"][axis], want), (kind, axis, item["px"][axis], want)
    mug, sofa, lamp = (drawn[played()[k]]["px"]["z"] for k in ("mug", "sofa", "lamp"))
    middle = land(data, "z", 0, 0)
    assert abs(mug[0] - middle[0]) <= 1 and mug[1] < middle[1] - 20, "the mug, 1 m ahead, is straight above the middle"
    assert sofa[0] > middle[0] + 40 and abs(sofa[1] - middle[1]) <= 1, "the sofa is 2 m to the robot's right"
    assert lamp[0] < middle[0] and lamp[1] < middle[1], "the lamp is ahead and to the left"
    for kind in ("mug", "sofa", "lamp"):
        assert warm(pixel(t.images[0][1], *drawn[played()[kind]]["px"]["z"])), f"the {kind} is drawn where it says"


def test_what_is_left_out_is_counted_and_named_in_the_text_and_the_data():
    # Contract (§2.2, "Membership"): a thing beyond the radius, one with no place in map, one with no height and a space with no place are
    # each named, never silently dropped.
    t, scenario_ = played()["steered"], played()
    assert t.data["beyond"] == [scenario_["tree"]] and t.data["unplaced"] == [scenario_["cat"]] and t.data["gone"] == []
    assert set(t.data["z_unknown"]) == {scenario_["mug"], scenario_["sofa"], scenario_["stool"]}, "no height was said for these; the lamp's was"
    assert t.data["spaces"] == [scenario_["kitchen"]]
    by_prefix = {line.split(":")[0]: line for line in t.text.splitlines()}
    assert scenario_["tree"] in by_prefix["Not drawn"] and "beyond 10 m" in by_prefix["Not drawn"] and scenario_["cat"] in by_prefix["Not drawn"]
    assert all(scenario_[k] in by_prefix["Height unknown, drawn on the floor from the sides"] for k in ("mug", "sofa", "stool"))
    assert scenario_["kitchen"] in by_prefix["Spaces with no place, not drawn"]
    assert scenario_["lamp"] in by_prefix[next(p for p in by_prefix if p.startswith("Drawn"))]
    assert t.text.splitlines()[0].startswith("Map as of 2026-12-14T09:06:00Z: one image, three panels at 0.042 m a pixel")
    assert t.text.splitlines()[1].startswith(f"Centred on you at {scenario_['k1']} (k1.png), your axes: from above ahead is up and left is left;")
    assert t.text.splitlines()[1].endswith("10 m around.")


def test_from_behind_a_things_height_is_its_column_and_the_floor_is_where_a_thing_with_no_height_stands():
    # Contract (§2.2, panels 2 and 3): the side panels share the top panel's scale; a thing with a height spans it from its middle, one
    # with none stands hollow on the floor. The lamp is 1.5 m tall from the floor: drawn at 0.2 m and at 1.3 m, not at 2.0 m.
    t = played()["steered"]
    png = t.images[0][1]
    ahead, left = robot_axes(0, 2)
    for axis, right in (("x", -left), ("y", ahead)):
        for height, drawn in ((0.2, True), (1.3, True), (2.0, False)):
            x, y = land(t.data, axis, right, height - t.data["centre"]["z_mid"])
            assert warm(pixel(png, x, y)) == drawn, (axis, height)
    sofa = {item["id"]: item for item in t.data["drawn"]}[played()["sofa"]]
    for axis in ("x", "y"):
        px, py = sofa["px"][axis]                                  # the sofa's own window: its middle and the floor, wherever the labels are
        rows = sorted({y for x in range(int(px) - 8, int(px) + 9) for y in range(int(py) - 4, int(py) + 5) if warm(pixel(png, x, y))})
        assert rows and max(rows) - min(rows) <= 3 and min(rows) >= py - 4, f"the sofa's box stands on the floor, 3 pixels tall (from {axis}): {rows}"


def test_from_a_side_a_turned_box_is_as_wide_as_its_corners_reach():
    # Contract (§2.2, item 7): a side panel draws a rect by its projected half-extent |a cos t| + |b sin t| along the panel's horizontal axis
    # (t is the box's turn in the robot's axes, 30 - 90 = -60 degrees: from behind the axis is `left`, from the right `ahead`). The bench is 2 by 0.4 m: 1.93 m wide from behind, 1.35 m from the right. Regression caught: both drawn as the larger of the two.
    t, s = played()["steered"], played()
    png, mpp = t.images[0][1], t.data["metres_per_px"]
    a, b, turn = BENCH[3], BENCH[4], math.radians(BENCH[5] - ROBOT[2])
    drawn = {item["id"]: item for item in t.data["drawn"]}
    want = {"x": 2 * (abs(a * math.sin(turn)) + abs(b * math.cos(turn))), "y": 2 * (abs(a * math.cos(turn)) + abs(b * math.sin(turn)))}
    for axis, metres in want.items():
        px, py = drawn[s["bench"]]["px"][axis]
        x0, _, x1, _ = panel(t.data, axis)["box"]
        reach = int(metres / 2 / mpp) + 8
        cols = [x for x in range(max(x0, int(px) - reach), min(x1, int(px) + reach + 1)) if warm(pixel(png, x, py))]
        assert cols and abs((max(cols) - min(cols) + 1) * mpp - metres) <= 3 * mpp, (axis, metres, cols[:1], cols[-1:])


def test_the_side_panels_are_strips_under_the_top_panel_as_tall_as_what_they_draw_and_no_more():
    # Contract (§2.2, layout): one scale, the top panel a square 480 wide, the side panels strips of the same width under it, each cropped to
    # the heights drawn (here the floor to the lamp's 1.5 m) plus padding, at least a title and two tick labels tall, at most 2R.
    # Regression caught: side panels 2R tall, two thirds of the image, empty at ground-robot scale.
    for name in ("steered", "all", "faceless"):
        t = played()[name]
        top, behind, right = (p["box"] for p in t.data["panels"])
        assert top == [0, 16, 480, 496] and behind[0] == right[0] == 0 and behind[2] == right[2] == 480
        assert behind[1] == top[3] + 16 and right[1] == behind[3] + 16 and t.data["image"]["height"] == right[3] and png_pixels(t.images[0][1])[1] == right[3]
        strip = behind[3] - behind[1]
        assert strip == right[3] - right[1] and 40 <= strip < 480, (name, strip)
    t = played()["steered"]
    strip, mpp = t.data["panels"][1]["box"][3] - t.data["panels"][1]["box"][1], t.data["metres_per_px"]
    assert 1.5 / mpp + 10 <= strip <= 1.5 / mpp + 100, "the lamp's 1.5 m, the floor and room around them"
    for axis in ("x", "y"):
        _, y0, _, y1 = panel(t.data, axis)["box"]
        top_px, floor_px = expect_px(t.data, axis, 0, 1, 1.5)[1], expect_px(t.data, axis, 0, 1, 0.0)[1]
        assert y0 + 8 <= top_px and floor_px <= y1 - 8, (axis, y0, top_px, floor_px, y1)


def test_the_top_panel_is_grey_where_no_look_reached_and_white_where_a_cone_did():
    # Contract (§2.2, item 1): fog is unknown ground. (2.5, -5.5) lies in neither cone; (5.5, 2.5) is inside k0's (90 degrees wide, 8 m).
    t = played()["steered"]
    png = t.images[0][1]
    fog = pixel(png, *expect_px(t.data, "z", *robot_axes(2.5, -5.5), 0.0))
    assert fog[0] == fog[1] == fog[2] and 150 < fog[0] < 250, f"grey, not white: {fog}"
    assert pixel(png, *expect_px(t.data, "z", *robot_axes(5.5, 2.5), 0.0)) == (255, 255, 255)
    side = pixel(png, *expect_px(t.data, "x", *robot_axes(2.5, -5.5), 6.0))       # 6 m up: above every mark and label
    assert side == (255, 255, 255) or side[2] > side[0], "the side panels have no fog"


def test_with_no_sensor_stated_there_is_no_fog_and_the_text_says_so():
    # Contract (§2.2, item 1): fog is where no look's cone reached; a place whose looks state no sensor has no cones to say it from, so the
    # ground is not painted grey (it would say nothing) and one line says why. Regression caught: the whole route hatched as unknown.
    t, main = played()["bare"], played()["steered"]
    png = t.images[0][1]
    x0, y0, x1, y1 = t.data["panels"][0]["box"]
    _, _, rows = png_pixels(png)
    assert not any(tuple(rows[y][x * 3:x * 3 + 3]) in (FOG, HATCH) for y in range(y0, y1) for x in range(x0, x1))
    lines = t.text.splitlines()
    assert "No look states a sensor, so what was seen is unknown: no fog drawn." in lines
    assert "grey where" not in lines[-1] and lines[-1].startswith("From above: green where you said free")
    assert "No look states a sensor" not in main.text and "grey where no look's cone reached" in main.text.splitlines()[-1]


def test_the_latest_pose_is_drawn_with_or_without_a_body_a_triangle_along_its_yaw_or_a_disc_with_none():
    # Contract (§2.2, item 4): the latest pose is a filled triangle pointing along its yaw (up the page in the robot's axes) and a disc when
    # no yaw was stated, whatever the setup says of a body. `bare` has no body: its last pose (2, 2) faces +y; `faceless` has a pose with no yaw.
    # Regression caught: no marker at all unless the setup stated a body.
    t = played()["bare"]
    png = t.images[0][1]
    cx, cy = land(t.data, "z", 0, 0)
    tip = [pixel(png, cx + dx, cy - 6) for dx in (-1, 0)]
    assert BLACK in tip and pixel(png, cx + 3, cy - 6) != BLACK, "the triangle's tip is 9 pixels ahead, narrow at 6"
    assert pixel(png, cx + 3, cy + 3) == BLACK and pixel(png, cx + 3, cy + 9) != BLACK, "its base is 4 to 5 pixels behind the pose, 9 wide"
    f = played()["faceless"]
    assert f.error is None and f.data["centre"]["axes"] == "map"
    cx, cy = land(f.data, "z", 0, 0)
    disc = [pixel(f.images[0][1], cx + dx, cy + dy) for dx, dy in ((2, 2), (-2, -2), (0, -3), (3, 0))]
    assert all(p == BLACK for p in disc) and pixel(f.images[0][1], cx, cy - 6) != BLACK and pixel(f.images[0][1], cx + 6, cy) != BLACK


def test_the_track_is_shaded_from_light_grey_for_the_oldest_leg_to_black_for_the_newest_and_the_view_and_corridor_are_drawn():
    # Contract (§2.2, items 2, 4 and 5; the track's ramp): black is the newest leg, the oldest the lightest grey; the latest look's two rays
    # and chord are blue; the corridor it said was free is light green. `bare` walked (0,0) to (2,0) to (2,2).
    t = played()["bare"]
    png = t.images[0][1]

    def darkest(point: tuple[float, float]) -> tuple[int, int, int]:
        return min((pixel(png, point[0] + dx, point[1] + dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1)), key=sum)

    pose = played()["bare_pose"]
    old, new = (land(t.data, "z", -in_axes(pose, *mid)[1], in_axes(pose, *mid)[0]) for mid in ((1.0, 0.0), (2.0, 1.0)))
    assert darkest(new) == BLACK and darkest(old)[0] == darkest(old)[1] == darkest(old)[2] and 0 < darkest(old)[0] < 255
    main = played()["steered"]
    png = main.images[0][1]
    ahead, left = robot_axes(0.5, 0.0)
    assert darkest(land(main.data, "z", -left, ahead)) == BLACK, "k0 to k1, the newest (only) leg"
    swing = math.radians(45)
    for ahead, left in ((4 * math.cos(swing), 4 * math.sin(swing)), (8 * math.cos(swing), 0.0)):                # the left ray 4 m out, the chord's middle
        assert FAN in [pixel(png, land(main.data, "z", -left, ahead)[0] + dx, land(main.data, "z", -left, ahead)[1] + dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1)]
    assert pixel(png, *land(main.data, "z", -0.2, 0.6)) == FREE, "inside the corridor 2 m ahead and 1 m wide"
    assert pixel(png, *land(main.data, "z", -0.2, 2.6)) != FREE, "and not beyond it"


def test_a_thing_believed_gone_is_drawn_dashed_and_light_where_it_was_and_named_apart_from_the_present():
    # Contract (the review's "where it has been, what changed"): a placed thing whose presence fell below P_GONE is a dashed light outline
    # at its last box, no fill, listed in `gone` with its pixels; one beyond the radius is listed with none. The spill (0.6 by 0.4 m, 2 m ahead
    # and 0.5 m left of the robot, transient) was seen at 09:00; the robot looked again at 12:00 and it is no longer believed there.
    s = played()
    t, far = s["ghost"], s["ghost_far"]
    assert t.error is None and [item["id"] for item in t.data["gone"]] == [s["spill"]] and [item["id"] for item in t.data["drawn"]] == [s["box"]]
    item = t.data["gone"][0]
    assert set(item["px"]) == {"z", "x", "y"} and isinstance(item["labelled"], bool) and item["at"][:2] == [pytest.approx(2.0, abs=1e-3), pytest.approx(0.5, abs=1e-3)]
    lines = t.text.splitlines()
    assert any(line.startswith("Believed gone") and s["spill"] in line for line in lines) and s["spill"] not in next(l for l in lines if l.startswith("Drawn"))
    assert "dashed light grey outlines" in lines[-1]
    png = t.images[0][1]
    edge_y = land(t.data, "z", 0, 2.3)[1]                                                            # the far edge: ahead 2.0 + w / 2 (w runs ahead)
    xs = range(int(land(t.data, "z", -0.7, 0)[0]) + 1, int(land(t.data, "z", -0.3, 0)[0]))        # left 0.5 +- d / 2, and the horizontal is -left
    on = [x for x in xs if any(pixel(png, x, y) == GONE for y in (int(edge_y) - 1, int(edge_y), int(edge_y) + 1))]
    assert 0.3 < len(on) / len(xs) < 0.7, f"a dashed edge: {len(on)} of {len(xs)} columns"
    assert pixel(png, *item["px"]["z"]) != GONE and not warm(pixel(png, *item["px"]["z"])), "no fill"
    assert far.error is None and far.data["gone"] == [{"id": s["spill"], "at": item["at"], "px": None, "labelled": False}]
    assert f"gone, beyond 1 m ({s['spill']})" in far.text


def test_grid_lines_are_a_round_step_apart_and_at_least_fifteen_pixels_from_each_other():
    # Contract (§2.2, item 3): ticks at 1, 2 or 5 times a power of ten metres, grid lines at least about 15 pixels apart. Regression caught:
    # 0.1 m lines 4.8 pixels apart with ticks every 0.9 m at a 5 m radius.
    s = played()
    for name in ("steered", "all", "small", "faceless", "bare"):
        t = s[name]
        x0, y0, x1, _ = t.data["panels"][0]["box"]
        _, _, rows = png_pixels(t.images[0][1])
        lines = [[x for x in range(x0, x1) if tuple(rows[y][x * 3:x * 3 + 3]) == GRID] for y in range(y0 + 1, y0 + 7)]
        xs = min((row for row in lines if row), key=len)                                           # a row that crosses no horizontal line
        step = (xs[-1] - xs[0]) / (len(xs) - 1)                                                    # pixels a line, the mean: a line lands on a pixel
        assert len(xs) >= 3 and all(abs(b - a - step) <= 1.5 for a, b in itertools.pairwise(xs)), (name, xs)
        mantissa = step * t.data["metres_per_px"] / 10 ** math.floor(math.log10(step * t.data["metres_per_px"]))
        assert step >= 14.5 and any(abs(mantissa - m) <= 0.06 * m for m in (1, 2, 5, 10)), (name, step, mantissa)


def test_labels_keep_a_glyph_apart_stand_on_white_and_never_cover_a_mark():
    # Contract (§2.2, item 8): a label is the handle on a white box, at least one glyph advance (6 pixels) from every other label and
    # covering no mark. The bench stands in fog: its label box must be white all round the text, not grey. Regression caught:
    # `bath-909dhall-f537` as one word, text crossed by lines, a label over the sofa's edge.
    s = played()
    for name in ("steered", "all", "sofa_centre", "small"):
        t = s[name]
        for axis in "zxy":
            cells = labels(t.images[0][1], t.data, axis)
            assert axis != "z" or len(cells) >= (1 if name == "small" else 4), (name, cells)
            for (a, ca), (b, cb) in itertools.combinations(cells.items(), 2):
                assert max(cb[0] - ca[2], ca[0] - cb[2], cb[1] - ca[3], ca[1] - cb[3]) >= 6, (name, axis, a, b)
            for handle, (x0, y0, x1, y1) in cells.items():
                for item in t.data["drawn"]:
                    px, py = item["px"][axis]
                    assert not (x0 <= px < x1 and y0 <= py < y1), (name, axis, handle, "covers the mark of", item["id"])
    t = s["steered"]
    png = t.images[0][1]
    x0, y0, x1, y1 = labels(png, t.data, "z")[s["bench"]]
    ring = [(x, y) for x in range(x0 - 1, x1 + 1) for y in (y0 - 1, y1)] + [(x, y) for y in range(y0, y1) for x in (x0 - 1, x1)]
    assert all(pixel(png, x, y) == (255, 255, 255) for x, y in ring)
    frame = [(x, y) for x in range(x0 - 4, x1 + 4) for y in range(y0 - 4, y1 + 4) if not (x0 - 2 < x < x1 + 1 and y0 - 2 < y < y1 + 1)]
    assert any(pixel(png, x, y) in (FOG, HATCH) for x, y in frame), "the bench's label lies on fog: the box is not the ground's colour"


def test_a_radius_too_small_for_a_pixel_draws_in_the_time_of_the_picture_whatever_the_body_is():
    # Regression caught: the robot's body (0.2 m) at a radius of 1e-5 m is millions of pixels across, and drawing took seconds (10 times more
    # for each 10 times smaller). The drawing time is bounded by the image.
    s = played()
    assert s["tiny"].error is None and len(s["tiny"].images) == 1 and s["tiny_secs"] < 3.0, s["tiny_secs"]


def test_with_no_radius_the_map_holds_all_of_it_and_the_text_says_so():
    t, s = played()["all"], played()
    assert t.error is None and t.data["beyond"] == [] and s["tree"] in {item["id"] for item in t.data["drawn"]}
    assert t.data["radius_m"] >= 29 and "(all of it)" in t.text.splitlines()[1]
    steered = s["steered"].data
    assert t.data["metres_per_px"] > steered["metres_per_px"], "all of it is farther out than 10 m"


def test_centred_on_a_thing_the_map_has_its_own_axes_and_the_thing_is_in_the_middle():
    # Contract (§2.2, the centre): a thing's axes are the map's x, y, z (from above +x is right, +y is up).
    s = played()
    t = s["sofa_centre"]
    assert t.error is None and t.data["centre"]["of"] == s["sofa"] and t.data["centre"]["axes"] == "map" and t.data["centre"]["look"] is None
    assert t.data["centre"]["map"]["yaw_deg"] is None and "map axes: from above +x is right and +y is up" in t.text
    drawn = {item["id"]: item for item in t.data["drawn"]}
    middle = land(t.data, "z", 0, 0)
    assert close(drawn[s["sofa"]]["px"]["z"], middle)
    (mx, my), (cx, cy) = drawn[s["mug"]]["px"]["z"], drawn[s["sofa"]]["px"]["z"]
    mpp = t.data["metres_per_px"]
    assert close((mx, my), (cx - 2.0 / mpp, cy - 1.0 / mpp)), "the mug at map (1, 1) is 2 m left and 1 m above the sofa at (3, 0)"
    assert drawn[s["lamp"]]["at"][:2] == [pytest.approx(0.0, abs=1e-3), pytest.approx(2.0, abs=1e-3)], "at is in map coordinates: the lamp is at (0, 2)"
    here = land(t.data, "z", ROBOT[0] - 3.0, ROBOT[1] - 0.0)                                       # the robot at k1, 2 m left of the sofa in map axes
    assert BLACK in [pixel(t.images[0][1], here[0] + dx, here[1] - 6) for dx in (-1, 0)], "its latest pose is still drawn, a triangle along its yaw (+y: up)"


def test_centred_on_a_look_named_by_its_file_the_map_has_that_looks_axes():
    # Contract (§2.2): a look is centred on its body base in its body's axes (yaw 0 at k0: ahead is +x), found by id or file name.
    s = played()
    t = s["k0_centre"]
    assert t.error is None and t.data["centre"]["of"] == s["k0"] and t.data["centre"]["look"] == s["k0"] and t.data["centre"]["axes"] == "self"
    assert t.data["centre"]["map"]["yaw_deg"] == 0.0 and t.data["centre"]["map"]["x"] == 0.0
    drawn = {item["id"]: item for item in t.data["drawn"]}
    assert close(drawn[s["sofa"]]["px"]["z"], land(t.data, "z", 0, 3)), "the sofa, 3 m ahead of k0, is straight above its middle"
    assert close(drawn[s["lamp"]]["px"]["z"], land(t.data, "z", -2, 0)), "the lamp, 2 m to the left of k0, is left of the middle"


def test_the_map_as_of_an_earlier_time_holds_what_was_known_then():
    # Contract (§2.1, `as_of`): the beliefs at that world time, so the centre is the look then and the mug seen later is not there.
    s = played()
    t = s["early"]
    assert t.error is None and t.data["centre"]["look"] == s["k0"] and t.text.startswith("Map as of 2026-12-14T09:02:00Z")
    ids = {item["id"] for item in t.data["drawn"]}
    assert s["mug"] not in ids and s["sofa"] in ids and s["mug"] not in str(t.data) and s["mug"] not in t.text


def test_a_space_with_a_body_is_drawn_as_an_outline_and_labelled():
    # Contract (§2.2, item 6): spaces whose extent is a box in map are drawn dashed and named among the drawn.
    s = played()
    drawn = {item["id"]: item for item in s["steered"].data["drawn"]}
    hall = drawn[s["hall"]]
    assert hall.get("space") is True and s["hall"] in s["steered"].text.splitlines()[2]
    left, ahead = robot_axes(4, -3)[1], robot_axes(4, -3)[0]
    assert close(hall["px"]["z"], expect_px(s["steered"].data, "z", ahead, left, 0.0))
    png = s["steered"].images[0][1]
    edge = expect_px(s["steered"].data, "z", *robot_axes(2.0, -3.0), 0.0)                      # the middle of the hall's west edge
    teal = [pixel(png, edge[0] + dx, edge[1] + dy) for dx in range(-8, 9) for dy in range(-8, 9)]
    assert any(p[1] > p[0] + 60 and p[2] > p[0] + 60 for p in teal), "a teal (dashed) edge within 8 pixels of where the hall's edge is"


def test_every_handle_the_text_names_is_a_thing_recall_knows():
    # Contract: whatever a reply prints to name something is accepted back as an id.
    s = played()
    assert len(s["recalled"]) >= 8, sorted(s["recalled"])
    for handle, reply in s["recalled"].items():
        assert reply.error is None, (handle, reply.error)
    named = {s[k] for k in ("sofa", "lamp", "mug", "stool", "tree", "cat", "kitchen", "hall", "bench")}
    assert set(s["recalled"]) == named


def test_the_same_call_gives_the_same_bytes_and_the_agents_recorded_server_gives_them_too():
    s = played()
    assert s["steered"].images == s["again"].images and s["steered"].text == s["again"].text
    assert s["recorded"].error is None and s["recorded"].images == s["steered"].images and s["recorded"].text == s["steered"].text
    assert "map=true" in s["recorded_tools"][0]["description"]


def test_a_picture_that_is_asked_for_wrongly_is_refused_with_what_is_allowed():
    s = played()
    for name in ("both", "none"):
        assert s[name].error["error"] == "one_target" and s[name].error["where"] == "view" and s[name].error["allowed"], name
    assert s["map_files"].error["error"] == "invalid_field" and s["map_files"].error["where"] == "files"
    assert s["look_near"].error["error"] == "invalid_field" and s["look_near"].error["where"] == "near"
    assert s["nothing_such"].error["error"] == "unknown_thing" and s["nothing_such"].error["allowed"]
    assert s["map_false"].error is None and s["map_false"].images == (("image/png", FRAME + b"k0.png"),), "map=false is no form: the look"
    assert s["cat_centre"].error["error"] == "unplaced" and s["cat_centre"].error["where"] == "near" and s["cat_centre"].error["allowed"]


def test_a_place_with_nothing_in_map_says_so_in_one_line_and_has_no_image_and_you_are_nowhere():
    s = played()
    assert s["empty_self"].error["error"] == "unplaced" and s["empty_self"].error["where"] == "near"
    empty = s["empty"]
    assert empty.error is None and empty.images == () and empty.text.startswith("Nothing is placed in map as of ") and "\n" not in empty.text
    assert empty.data["image"] is None and empty.data["drawn"] == []


def test_a_radius_that_holds_only_the_robot_leaves_the_rest_beyond_and_names_each():
    t = played()["small"]
    assert t.error is None and t.data["radius_m"] == 1.5
    s = played()
    assert {s["sofa"], s["tree"], s["lamp"], s["stool"]} <= set(t.data["beyond"]) and s["mug"] not in t.data["beyond"]
    assert s["mug"] in {item["id"] for item in t.data["drawn"]} and "beyond 1.5 m" in t.text
