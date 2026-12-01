"""vsi_package: VSI rows and keyframes as mission packages, on synthetic frames (no dataset, no decoder)."""
from __future__ import annotations

import json

import numpy as np
import pytest
from PIL import Image

from loci_bench import mission_package, vsi_data, vsi_package, vsi_video

ROWS = [{"id": 7, "dataset": "scannet", "scene_name": "scene0001_00", "question_type": "object_counting",
         "question": "How many chair(s) are in this room?", "ground_truth": "4", "options": None},
        {"id": 9, "dataset": "scannet", "scene_name": "scene0001_00", "question_type": "obj_appearance_order",
         "question": "What will be the first-time appearance order of the following categories in the video: cup, door?",
         "ground_truth": "B", "options": ["A. cup, door", "B. door, cup"]}]


def frames(n: int, posed: bool = False) -> list[vsi_package.Keyframe]:
    out = []
    for i in range(n):
        image = Image.fromarray(np.full((48, 64, 3), i * 5 % 255, dtype=np.uint8))
        pose = {"position_m": [i * 0.1, 0.0, 1.0], "rotation_xyzw": [0.0, 0.0, 0.0, 1.0]} if posed else None
        camera = {"w": 64, "h": 48, "fx": 50.0, "fy": 50.0, "cx": 32.0, "cy": 24.0} if posed else None
        out.append(vsi_package.Keyframe(image, float(i), f"2026-01-01T00:00:{i:02d}Z", pose, camera))
    return out


def test_the_loss_points_are_every_eight_and_one_before_the_end():
    assert vsi_package.loss_points(32) == [7, 15, 23, 30]
    assert vsi_package.loss_points(40) == [7, 15, 23, 31, 38]
    assert vsi_package.loss_points(10) == [7, 8]


def test_a_floor_package_validates_and_carries_no_pose_camera_or_truth(tmp_path):
    capture = vsi_package.Capture("vsi-floor-scene0001_00", "VSI-Bench scannet video", frames(32))
    folder = vsi_package.write(capture, ROWS, tmp_path, core={7})
    assert mission_package.validate(folder) == []
    package = mission_package.load(folder)
    assert package.losses == [7, 15, 23, 30] and package.camera == {} and package.up is None
    assert all(f["pose"] is None and f["camera"] is None for f in package.frames)
    assert package.truth["objects"] == [] and all(v["visible"] == [] for v in package.visibility)
    counting, order = package.questions
    assert counting["truth"] == 4.0 and counting["kind"] == "number" and counting["core"] and counting["after_frame"] == 31
    assert order["truth"] == "B" and order["options"] == ROWS[1]["options"] and not order["core"]
    agent_facing = (folder / "frames.jsonl").read_text(encoding="utf-8") + package.mission
    assert "scene0001" not in agent_facing and "scannet" not in agent_facing.lower()


def test_a_pose_free_package_holds_no_position_rotation_or_intrinsics_anywhere(tmp_path):
    capture = vsi_package.Capture("vsi-floor-x", "video", frames(6))
    folder = vsi_package.write(capture, ROWS, tmp_path, losses=[2])
    package = mission_package.load(folder)
    assert package.losses == [2] and package.camera == {}
    assert all(set(f) == {"index", "time", "t_s", "image", "pose", "camera"} and f["pose"] is None and f["camera"] is None for f in package.frames)
    assert json.loads((folder / "scenario.json").read_text(encoding="utf-8"))["camera"] is None
    assert not any("pose_frame" in line for line in (folder / "scenario.json").read_text(encoding="utf-8").splitlines())


def test_a_number_carries_the_unit_its_type_implies_and_a_count_has_none():
    assert set(vsi_package.NUMERIC_UNITS) == set(vsi_data.NUMBER_TYPES)
    row = {"id": 1, "question_type": "object_counting", "question": "How many?", "ground_truth": "4", "options": None}
    assert "unit" not in vsi_package.question(row, 31, True)
    for kind, unit in (("object_abs_distance", "m"), ("object_size_estimation", "cm"), ("room_size_estimation", "m2")):
        asked = vsi_package.question({**row, "question_type": kind, "ground_truth": "2.5"}, 31, False)
        assert asked["unit"] == unit and asked["truth"] == 2.5 and asked["kind"] == "number" and asked["family"] == f"vsi:{kind}"


def test_a_home_is_thinned_evenly_and_the_bridge_only_loses_its_pose(tmp_path):
    objects = [{"id": "chair-1", "kind": "chair", "names": ["chair"], "size_m": [0.5, 0.5, 0.9], "track": [{"t_s": 0.0, "position_m": [1, 1, 0.4]}]}]
    visibility = [{"index": i, "visible": [{"id": "chair-1", "box": [1, 1, 30, 30], "pixels": 500, "range_m": 2.0}] if i % 2 else [],
                   "maybe_visible": []} for i in range(40)]
    home = vsi_package.Capture("home-4242", "ARKit", frames(40, posed=True), {"objects": objects, "camera_path": None, "extra": {}},
                               visibility, {"pose_frame": "arkit-4242", "up": "+z", "camera": {"w": 64, "h": 48, "fx": 50.0, "fy": 50.0, "cx": 32.0, "cy": 24.0}})
    folder = vsi_package.write(home, [], tmp_path / "homes", losses=[])
    posed = mission_package.load(vsi_package.write(vsi_package.from_home(folder, 32), ROWS, tmp_path / "out"))
    bridge = mission_package.load(vsi_package.write(vsi_package.from_home(folder, 32, pose=False), ROWS, tmp_path / "out"))
    assert (posed.id, bridge.id) == ("vsi-posed-4242", "vsi-bridge-4242")
    assert len(posed.frames) == len(bridge.frames) == 32 and posed.up == "+z" and bridge.up is None
    assert [f["t_s"] for f in posed.frames] == [float(i) for i in np.linspace(0, 39, 32, dtype=int)]
    assert all(f["pose"] for f in posed.frames) and all(f["pose"] is None and f["camera"] is None for f in bridge.frames)
    assert [v["index"] for v in bridge.visibility] == list(range(32)) and bridge.truth == posed.truth
    assert mission_package.validate(posed.root) == [] and mission_package.validate(bridge.root) == []


def test_a_home_with_too_few_keyframes_is_refused(tmp_path):
    home = vsi_package.Capture("home-1", "ARKit", frames(10, posed=True), scenario={"pose_frame": "p", "up": "+z"})
    folder = vsi_package.write(home, [], tmp_path / "homes", losses=[])
    with pytest.raises(Exception, match="fewer than 32"):
        vsi_package.from_home(folder, 32)


def test_keyframe_indices_follow_the_official_adapter_rule():
    assert vsi_video.keyframe_indices(100, 5) == [0, 24, 49, 74, 99]
    assert vsi_video.keyframe_indices(5, 3) == [0, 2, 4]
    assert json.dumps(vsi_video.keyframe_indices(1000, 32)).count(",") == 31
