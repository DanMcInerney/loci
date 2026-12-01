"""VSI-Bench rows and keyframes as mission packages (MISSION-TESTS.md §3; benchmarks/missions/vsi-tier-plan.md §2, §3, §8).

    python -m loci_bench.vsi_package build --subset benchmarks/vsi/subset.json [--out DIR] [--ids ID,ID]
                                          [--homes DIR] [--data DIR] [--keyframes 32]

A package is made from a `Capture` (the keyframes, with pose and camera when the source knows them, and the grader's truth and
visibility when it has them) and the VSI rows asked about it. Two sources, one contract:
- `from_video`: a VSI-Bench mp4 (vsi_video). The floor: 32 keyframes at np.linspace(0, frames - 1, 32, dtype=int), the decoded RGB
  frame at its native size, `t_s` the frame index over the frame rate, `time` a fixed epoch plus `t_s`. No pose, no camera, no
  truth, empty visibility rows: pixels and the capture clock only. A package's `time` fixes only the offsets between keyframes:
  field_replay shifts it to the run's anchor (the wall clock at run preparation), so the agent never sees the epoch.
- `from_home`: one of the posed ARKitScenes home packages (mission_package), thinned to the same number of keyframes, with its
  pose, camera, truth and visibility. `pose=False` is the floor bridge: the same pixels and questions with pose and camera
  removed (the visibility stays in the package, for the grader only).
Rows are the dataset's own, text and options verbatim, asked after the last keyframe; a choice's truth is its letter, a number's
a float with the unit the type implies. Forced losses follow keyframes 7, 15, 23 and 30 (every 8, and one just before the end):
`loss_points`. Nothing agent-facing names a scene or a truth: the package id is `vsi-<rung>-<scene>`, frames are numbered,
and scenario.json holds the mission and the declared losses. The footage carries ScanNet, ScanNet++ and ARKitScenes terms:
packages go outside the repo (default ~/.loci/benchmarks/loci-packages/vsi-v1)."""
from __future__ import annotations

import argparse
import json
import shutil
import sys
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from pathlib import Path

from PIL import Image

from . import data_paths, field_replay, mission_package, vsi_data, vsi_video
from .errors import BenchError

KEYFRAMES = 32
EPOCH = datetime(2026, 1, 1, tzinfo=UTC)         # keyframe 0 as stored; only the offsets from it reach an agent (field_replay's anchor)
MISSION = ("Survey this indoor space. Remember what you would need to answer questions about it later: the objects in it, how many "
           "of each, where they are and how big, how big the space is, and the order in which you first saw things.")
LOSS_EVERY = 8
ASK_CHUNK = 12                       # the most questions one end ask holds (a ScanNet++ video has up to 77)
NUMERIC_UNITS = {"object_counting": None, "object_abs_distance": "m", "object_size_estimation": "cm", "room_size_estimation": "m2"}


@dataclass
class Keyframe:
    image: Image.Image
    t_s: float
    time: str | None = None
    pose: dict | None = None
    camera: dict | None = None


@dataclass
class Capture:
    """What a keyframe source hands the builder: the keyframes and, when it has them, the grader's truth and visibility."""
    id: str
    source: str
    keyframes: list[Keyframe]
    truth: dict = field(default_factory=lambda: {"objects": [], "camera_path": None, "extra": {}})
    visibility: list[dict] | None = None              # one row per keyframe; None: empty rows
    scenario: dict = field(default_factory=dict)      # keys carried into scenario.json (pose_frame, up, camera, ground)


def packages_root(given: str | Path | None = None) -> Path:
    return data_paths.directory("loci-packages/vsi-v1", given=given)


def loss_points(n: int) -> list[int]:
    """The forced-loss steps for N keyframes: every LOSS_EVERY, and one just before the end (7, 15, 23, 30 for 32)."""
    return [*range(LOSS_EVERY - 1, n - 2, LOSS_EVERY), n - 2]


def package_id(rung: str, scene: str) -> str:
    return f"vsi-{rung}-{scene}"


def from_video(row: dict, n: int = KEYFRAMES, data: str | Path | None = None) -> Capture:
    """The floor capture of a VSI-Bench video: N keyframes, no pose, no camera."""
    path = vsi_data.video(row, data)
    info = vsi_video.info(path)
    indices = vsi_video.keyframe_indices(info.frames, n)
    images = vsi_video.frames_at(path, indices)
    keyframes = [Keyframe(image, round(i / info.fps, 3), (EPOCH + timedelta(seconds=round(i / info.fps, 3))).isoformat().replace("+00:00", "Z"))
                 for i, image in zip(indices, images, strict=True)]
    return Capture(package_id("floor", row["scene_name"]), f"VSI-Bench {row['dataset']} video", keyframes)


def from_home(home: str | Path, n: int = KEYFRAMES, pose: bool = True) -> Capture:
    """A posed home package thinned to N keyframes (evenly: np.linspace(0, frames - 1, n, dtype=int)). `pose=False`: the floor bridge."""
    package = mission_package.load(home)
    scene = package.id.removeprefix("home-")
    picks = vsi_video.keyframe_indices(len(package.frames), n)
    if len(set(picks)) < n:
        raise BenchError("invalid_config", f"{package.id} has {len(package.frames)} keyframes, fewer than {n}", where="keyframes",
                        allowed=[f"at most {len(package.frames)}"])
    keyframes = []
    for new, old in enumerate(picks):
        frame = package.frames[old]
        with Image.open(package.image(old)) as source:
            image = source.convert("RGB")
        keyframes.append(Keyframe(image, float(frame["t_s"]), frame["time"], frame.get("pose") if pose else None,
                                  (frame.get("camera") or package.scenario.get("camera")) if pose else None))
    visibility = [{**package.visibility[old], "index": new} for new in range(len(picks)) for old in [picks[new]]]
    carried = {k: v for k, v in package.scenario.items() if k in ("pose_frame", "up", "ground") and pose}
    carried["camera"] = package.scenario.get("camera") if pose else None
    return Capture(package_id("posed" if pose else "bridge", scene), f"ARKitScenes raw capture {scene}", keyframes, package.truth,
                   visibility, carried)


def question(row: dict, last: int, core: bool) -> dict:
    """A VSI-Bench row as a package question, asked after keyframe LAST."""
    out = {"id": f"vsi-{row['id']}", "family": f"vsi:{row['question_type']}", "after_frame": last, "text": row["question"],
           "kind": vsi_data.kind(row), "source": "vsi", "core": core}
    if out["kind"] == "number":
        out |= {"truth": float(row["ground_truth"])} | ({"unit": NUMERIC_UNITS[row["question_type"]]} if NUMERIC_UNITS.get(row["question_type"]) else {})
    else:
        out |= {"truth": str(row["ground_truth"]), "options": list(row["options"])}
    return out


def write(capture: Capture, rows: list[dict], out: str | Path, core: set[int] | frozenset[int] = frozenset(), mission: str = MISSION,
          losses: list[int] | None = None) -> Path:
    """Write the package of CAPTURE and the VSI ROWS asked after it under OUT/<id> (replacing an earlier build); `core` holds the
    ids of the rows that are in the primary. Returns the folder."""
    folder = Path(out) / capture.id
    shutil.rmtree(folder, ignore_errors=True)
    (folder / "images").mkdir(parents=True)
    last = len(capture.keyframes) - 1
    posed = any(k.pose is not None for k in capture.keyframes)
    frames = []
    for i, k in enumerate(capture.keyframes):
        k.image.save(folder / "images" / f"{i:02d}.png")
        frames.append({"index": i, "time": k.time or (EPOCH + timedelta(seconds=k.t_s)).isoformat().replace("+00:00", "Z"), "t_s": k.t_s,
                       "image": f"images/{i:02d}.png", "pose": k.pose, "camera": k.camera})
    scenario = {"id": capture.id, "source": capture.source, "mission": mission, "frames": len(frames), "camera": None,
                "losses": loss_points(len(frames)) if losses is None else losses, "ask_chunk": ASK_CHUNK, **capture.scenario}
    if posed:
        scenario.setdefault("pose_frame", capture.id)
    (folder / "scenario.json").write_text(json.dumps(scenario, indent=1) + "\n", encoding="utf-8")
    (folder / "frames.jsonl").write_text("".join(json.dumps(f) + "\n" for f in frames), encoding="utf-8")
    (folder / "truth.json").write_text(json.dumps(capture.truth) + "\n", encoding="utf-8")
    visibility = capture.visibility or [{"index": i, "visible": [], "maybe_visible": []} for i in range(len(frames))]
    (folder / "visibility.jsonl").write_text("".join(json.dumps(v) + "\n" for v in visibility), encoding="utf-8")
    (folder / "questions.jsonl").write_text("".join(json.dumps(question(r, last, r["id"] in core)) + "\n" for r in rows), encoding="utf-8")
    problems = mission_package.validate(folder)
    if problems:
        raise BenchError("invalid_package", f"{len(problems)} problems: {problems[0]}", where=str(folder), allowed=problems[:10])
    return folder


def build_task(task: dict, rows: dict[int, dict], out: str | Path, *, data: str | Path | None = None, homes: str | Path | None = None,
               n: int = KEYFRAMES) -> Path:
    """The package of one subset task ({dataset, scene, rung, question_ids, core}): `posed` from the home package of the ARKit capture,
    `floor` from the VSI video. The rows are the dataset's, looked up by id."""
    chosen = [rows[i] for i in task["question_ids"]]
    core = set(task.get("core") or [])
    if task["rung"] == "floor":
        capture = from_video(chosen[0] | {"dataset": task["dataset"], "scene_name": task["scene"]}, n, data)
    elif task["rung"] in ("posed", "bridge"):
        capture = from_home(field_replay.find(f"home-{task['scene']}", homes), n, pose=task["rung"] == "posed")
    else:
        raise BenchError("invalid_config", f"no rung {task['rung']!r}", where="rung", allowed=["floor", "posed", "bridge"])
    return write(capture, chosen, out, core)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    b = commands.add_parser("build")
    b.add_argument("--subset", type=Path, required=True, help="benchmarks/vsi/subset.json")
    b.add_argument("--out", type=Path)
    b.add_argument("--ids", help="comma separated task ids; default every task")
    b.add_argument("--homes", type=Path, help="the posed home packages ($LOCI_PACKAGES, else field_replay's default)")
    b.add_argument("--data", type=Path, help="the VSI-Bench folder ($LOCI_VSI_DATA)")
    b.add_argument("--keyframes", type=int, default=KEYFRAMES)
    args = parser.parse_args(argv)
    try:
        subset = json.loads(args.subset.read_text(encoding="utf-8"))
        rows = {r["id"]: r for r in vsi_data.questions(args.data)}
        wanted = args.ids.split(",") if args.ids else None
        built = [build_task(t, rows, packages_root(args.out), data=args.data, homes=args.homes, n=args.keyframes).name
                 for t in subset["tasks"] if wanted is None or t["id"] in wanted]
    except BenchError as error:
        print(json.dumps(error.as_dict()), file=sys.stderr)
        return 2
    print(json.dumps({"built": built, "out": str(packages_root(args.out))}, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
