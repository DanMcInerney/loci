"""T3 field missions' recorded source (FIELD-MISSIONS.md §6; benchmarks/missions/field-bench-plan.md §2): a mission package
(MISSION-TESTS.md §3: ARKitScenes homes, botyard car flights) replayed through the same session, arms, forced loss and grader as
a simulated task. The route is fixed: `act` returns the next recorded keyframe whatever the action is.

    ReplaySim(package)                       implements field_types.Sim
    scenario(package, loss_after=None, long=False) -> Scenario        the task: mission, body, steps = keyframes, the asks
    loss_steps(package) -> [step]            where a forced loss goes (one before each checkpoint)
    instantiate(package) -> instantiate      the question source FieldSession asks with (the package's questions.jsonl rows)
    ground(package) -> dict | None           the package's declared ground, in the pose frame (None: not a drone's)
    find(package_id, packages=None) -> Path  the package folder (`packages`, else $LOCI_PACKAGES, else ~/.loci/benchmarks/loci-packages/v5)

Frames. Keyframe 0 is the origin of the pose frame, x along the camera's initial heading (where it points on the ground plane;
looking steeply down, where the top of the image points), y to its left, z up; metres, degrees anticlockwise. Poses, camera
rotations, truth positions and the ground are expressed in it, so everything an agent is given matches a simulated task. A package
is z-up. Observations carry the keyframe's PNG, its time and intrinsics and no detections (`seen` is empty: a recorded task is
images only). `moved` says "followed the recorded route, N m"; the action is validated and journaled by the session and not executed.
A package's times are when it was recorded, which may be months back; an agent is shown a world happening now. So `ReplaySim(package,
anchor=...)` shifts every keyframe's time by one amount: keyframe 0 is at the anchor (the wall clock at run preparation,
field_entry.prepare, by default now) and each later keyframe keeps its offset. `t_s` and every truth row are the package's own.

A pose-free package (frames with a null `pose`: a plain video, benchmarks/missions/vsi-tier-plan.md §3) has no origin: an observation has no
pose, position or rotation (and the package's camera, if any), a packet no `pose`, `moved` no distance, and the truth rows no things; the
body text says no position or heading is given (the arms' shared text promises a pose; the arms stay as they are). Its scenario's world
carries `poseless` so the scripted agent plays it blind (field_scripted_blind). scenario.json may declare `losses` (the forced losses; `loss_steps`
merges them with the one-before-each-checkpoint rule, so the after-loss asks are as many as the losses) and `ask_chunk` (the most questions
one ask holds: the session queues the rest). A `scenario` with loss steps `[]` (no loss: the `context` arm) asks every row at the end; one whose package declares losses also
ends with an end ask, a net for rows no loss asked (an arm whose agent was compacted more often than planned uses up `after_loss.max`).

Truth rows are the package's: `things` are every truth object's position at the keyframe's time (tracks interpolated), `shown` and
`identified` the objects whose visibility entry is `seen` (absent: seen). Checkpoints: a forced loss falls at `after_frame - 1` of
each question's checkpoint, so the after-loss ask arrives one step later, at `after_frame`, in every arm; the questions are the
package's own rows (`memory: true`, its scoring keys intact: mission_score scores them as T2 did). A question after keyframe 0
cannot follow a loss and is never asked.
"""
from __future__ import annotations

import io
import math
from pathlib import Path

import numpy as np
from PIL import Image, PngImagePlugin

from . import data_paths, mission_package, stamps
from .errors import BenchError
from .field_types import ACTIONS, Observation, Scenario

ENV = "LOCI_PACKAGES"
SIGMA_M = 0.35                   # the assumed odometry error (mapping_feed.SENSOR_ERROR_MODEL)
LEVEL = 0.25                     # a camera whose forward axis is flatter than this (horizontal share) points steeply up or down
FRAME = "pose"                   # the frame name FieldSession's sensor producer writes
BODY = {True: "a drone with one camera, flying a route that was recorded in advance",
        False: "a handheld camera carried along a route that was recorded in advance"}
POSELESS = "a handheld camera carried along a route that was recorded in advance; no position or heading is given"
NOTE = " The route is fixed: your actions are noted but do not steer it, so each step shows the next view along it."


def packages_root(given: str | Path | None = None) -> Path:
    return data_paths.directory("loci-packages/v5", env=ENV, given=given)


def find(package_id: str, packages: str | Path | None = None) -> Path:
    """The folder of a package by its id."""
    base = packages_root(packages)
    folder = base / package_id
    if not (folder / "scenario.json").is_file():
        raise BenchError("unknown_package", f"no package {package_id!r} under {base}", where="packages",
                        allowed=[p.name for p in mission_package.packages(base)] or ["a folder of packages (--packages or $LOCI_PACKAGES)"])
    return folder


def rotation(q_xyzw: list[float]) -> np.ndarray:
    """The 3x3 rotation matrix of a quaternion [x, y, z, w] (normalised first)."""
    x, y, z, w = (float(c) for c in q_xyzw)
    n = math.sqrt(x * x + y * y + z * z + w * w)
    x, y, z, w = x / n, y / n, z / n, w / n
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                     [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                     [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])


def _yaw(matrix: np.ndarray) -> float:
    """Where a camera points on the ground plane, in radians anticlockwise from +x: its forward axis, or, looking steeply up or
    down, the top of the image (the same azimuth for a camera that only pitches)."""
    forward, top = matrix[:, 2], -matrix[:, 1]
    flat = forward if math.hypot(forward[0], forward[1]) >= LEVEL else top
    return math.atan2(flat[1], flat[0])


def _frame(package: mission_package.Package) -> tuple[np.ndarray, np.ndarray]:
    """(origin, spin): a package point p is `spin @ (p - origin)` in the pose frame."""
    if package.up not in (None, "+z"):
        raise BenchError("invalid_package", f"up is {package.up!r}: a replayed package is z-up", where=str(package.root),
                        allowed=["+z"])
    first = package.frames[0]["pose"]
    if first is None:
        return np.zeros(3), np.eye(3)
    yaw = _yaw(rotation(first["rotation_xyzw"]))
    c, s = math.cos(yaw), math.sin(yaw)
    return np.asarray(first["position_m"], float), np.array([[c, s, 0.0], [-s, c, 0.0], [0.0, 0.0, 1.0]])


def _at(track: list[dict], t_s: float) -> list[float]:
    """A truth object's position at a time: linear between track entries, held outside them."""
    times = [e["t_s"] for e in track]
    return [float(np.interp(t_s, times, [e["position_m"][axis] for e in track])) for axis in range(3)]


def ground(package: mission_package.Package) -> dict | None:
    """scenario.json's `ground` in the pose frame ({"frame", "height_m"} and `sigma_m` when given), or None (it also says whether the
    package is a drone's)."""
    declared = package.scenario.get("ground")
    if declared is None:
        return None
    origin, _ = _frame(package)
    out = {"frame": FRAME, "height_m": round(float(declared["height_m"]) - float(origin[2]), 6)}
    return out | ({"sigma_m": float(declared["sigma_m"])} if declared.get("sigma_m") is not None else {})


def loss_steps(package: mission_package.Package) -> list[int]:
    """The package's declared losses and one step before each checkpoint (a loss there puts the checkpoint's ask right after it)."""
    return sorted({*package.losses, *(q["after_frame"] - 1 for q in package.questions if q["after_frame"] >= 1)})


def scenario(package: mission_package.Package, loss_after: list[int] | None = None, long: bool = False) -> Scenario:
    """The recorded task: the template is the package's id, the steps are its keyframes (more than LONG_FRAMES is a long test)."""
    mission_package.refuse_long([package.root], long, "scenario")
    drone = ground(package) is not None
    poseless = _poseless(package)
    asks: dict = ({} if loss_after == [] else
                  {"after_loss": {"k": 1, "families": ["package"], "max": len(loss_steps(package) if loss_after is None else loss_after)}})
    if loss_after == [] or package.losses:               # no loss: every row at the end; declared losses: an end ask is the net for rows no loss asked
        asks["fixed"] = [{"step": "end", "families": ["package"]}]
    if package.scenario.get("ask_chunk"):
        asks["chunk"] = int(package.scenario["ask_chunk"])
    return Scenario(
        template=package.id, seed=0, steps=len(package.frames), mission=package.mission,
        body=(POSELESS if poseless else BODY[drone]) + "." + NOTE,
        robot={"start": [0.0, 0.0], "heading_deg": 0.0, "camera_height_m": None, "speed_mps": 0.0, "stride_m": 0.0, "drone": drone},
        world={"source": "recorded", "package": package.id, **({"poseless": True} if poseless else {})}, asks=asks)


def _poseless(package: mission_package.Package) -> bool:
    return all(f.get("pose") is None for f in package.frames)


def instantiate(package: mission_package.Package):
    """The question source for a recorded task, in `field_questions.instantiate`'s form: the package's rows whose checkpoint is the
    ask's step, each once (every key kept for the grader; an agent is shown id, text, kind, options and unit)."""
    asked: set[str] = set()

    def due(scenario: Scenario, families: list[str], truth_rows: list[dict], radio_shown: list[dict], step: int):
        found = [q for q in package.questions if q["after_frame"] == step and q["id"] not in asked]
        asked.update(q["id"] for q in found)
        return [{**q, "memory": True} for q in found], [] if found else [{"family": "package", "reason": f"nothing is asked after keyframe {step}"}]

    return due


class ReplaySim:
    """The recorded route as a Sim: `start` is keyframe 0 and each `act` the next one. `anchor`: the world time of keyframe 0 (an ISO
    time; default the wall clock now, to the second), which the package's times are shifted to; tests pass one to keep `time` fixed."""

    def __init__(self, package: mission_package.Package, *, anchor: str | None = None):
        self.package, self.scenario, self.next = package, scenario(package, long=True), 0
        self.shift = stamps.moment(anchor or stamps.wall_clock(), "anchor") - stamps.moment(package.frames[0]["time"], "frames[0].time")
        origin, spin = _frame(package)
        self.poseless = _poseless(package)
        self.truth_objects = [] if self.poseless else package.truth.get("objects") or []
        self.points, self.rotations, self.yaws = [], [], []
        for frame in [] if self.poseless else package.frames:
            matrix = rotation(frame["pose"]["rotation_xyzw"])
            self.points.append(spin @ (np.asarray(frame["pose"]["position_m"], float) - origin))
            self.rotations.append(spin @ matrix)
            self.yaws.append(math.degrees(_yaw(spin @ matrix)))
        self.visible = [{v["id"]: v.get("seen", True) for v in row.get("visible") or []} for row in package.visibility]
        self.spin, self.origin = spin, origin

    def start(self) -> Observation:
        self.next = 0
        return self._observe()

    def act(self, action: dict) -> Observation:
        if not isinstance(action, dict) or len(action) != 1 or next(iter(action)) not in ACTIONS:
            raise BenchError("invalid_action", "an action is an object with exactly one key", where="action",
                            allowed=['{"go": [x, y]}', '{"turn": degrees}', '{"look": [x, y]}', '{"wait": seconds}'])
        if self.next >= len(self.package.frames) - 1:
            raise BenchError("mission_over", "the recorded route has ended", where="action", allowed=["no more steps"])
        self.next += 1
        return self._observe()

    def _png(self, index: int) -> bytes:
        """The keyframe's pixels with only the neutral frame marker mission_feed writes, so every capture's bytes are distinct."""
        with Image.open(self.package.image(index)) as source:
            clean = Image.fromarray(np.asarray(source.convert("RGB")))
        tags = PngImagePlugin.PngInfo()
        tags.add_text("loci.replay.frame", str(index))
        buffer = io.BytesIO()
        clean.save(buffer, format="PNG", pnginfo=tags)
        return buffer.getvalue()

    def _observe(self) -> Observation:
        i, frame = self.next, self.package.frames[self.next]
        time = stamps.fmt(stamps.moment(frame["time"], f"frames[{i}].time") + self.shift)
        if self.poseless:
            seen = [name for name, hit in self.visible[i].items() if hit]
            return Observation(
                step=i, t_s=float(frame["t_s"]), time=time, pose=None,
                camera=mission_package.camera(frame.get("camera") or self.package.scenario.get("camera")),
                position_m=None, rotation=None, png=self._png(i), seen=[],
                moved="followed the recorded route" if i else "the recorded route starts here",
                truth={"pose": {}, "things": {}, "det": {}, "shown": seen, "identified": list(seen), "walked_m": 0.0})
        point, yaw = self.points[i], self.yaws[i]
        walked = float(np.linalg.norm(point - self.points[i - 1])) if i else 0.0
        heading = (yaw + 180.0) % 360.0 - 180.0
        pose = {"x": round(float(point[0]), 3), "y": round(float(point[1]), 3), "z": round(float(point[2]), 3),
                "heading_deg": round(heading, 2)}
        things = {o["id"]: [round(float(v), 3) for v in self.spin @ (np.asarray(_at(o["track"], frame["t_s"])) - self.origin)]
                  for o in self.truth_objects}
        seen = [name for name, hit in self.visible[i].items() if hit]
        return Observation(
            step=i, t_s=float(frame["t_s"]), time=time, pose=pose | {"sigma_m": SIGMA_M},
            camera=mission_package.camera(frame.get("camera") or self.package.scenario["camera"]),
            position_m=[float(v) for v in point], rotation=self.rotations[i].tolist(), png=self._png(i), seen=[],
            moved=f"followed the recorded route, {walked:.1f} m" if i else "the recorded route starts here",
            truth={"pose": pose, "things": things, "det": {}, "shown": seen, "identified": list(seen), "walked_m": round(walked, 3)})
