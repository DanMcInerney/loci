"""A kit for the tests of what a look's cones hold and of the reply to a remember: real `Look` shapes (the stage 1 contract of
looks.py) built by hand at poses the test chooses, held by the real `Looks` reader. The write path that makes looks from `remember`
calls is tested where it lives; these tests need only what a look says."""
from __future__ import annotations

from loci import derive
from loci.looks import BodyPose, Look, LookFile, Looks, Setup, View

RECORDED = "2026-03-02T08:10:00.000000Z"


def view(x: float = 0.0, y: float = 0.0, yaw: float = 0.0, *, z: float = 0.1, hfov: float = 90.0, vfov: float | None = 60.0,
         range_m: float | None = 6.0, pitch: float = 0.0, sensor: str = "front") -> View:
    """One sensor's view at a body standing at (x, y) facing `yaw`: its apex a little above the floor, looking straight ahead."""
    return View(sensor, (x, y, z), yaw, pitch, 0.0, hfov, vfov, range_m)


def look(look_id: str, t: float, *, x: float = 0.0, y: float = 0.0, yaw: float = 0.0, names: tuple[str, ...] = ("k12.jpg",),
         views: tuple[View, ...] | None = None, frame: str = "map", posed: bool = True) -> Look:
    """A look at `t` (Unix seconds): the robot at (x, y) facing `yaw`, one front sensor unless `views` says otherwise, one file per
    name (evidence ids `e-<name>`). `posed=False` makes a look with no pose, whose frame is its own view frame."""
    body = BodyPose(frame, x, y, 0.0, yaw, 0.0, 0.0, 0.1, 5.0) if posed else None
    files = tuple(LookFile(name, f"e-{name}", "front", "image/jpeg", 1_000, "0" * 64, f"evidence/{name}") for name in names)
    return Look(look_id, t, RECORDED, files, body, frame if posed else f"view-{look_id}",
                (view(x, y, yaw),) if views is None else views, (), False)


def with_looks(b: derive.Beliefs, *looks: Look) -> derive.Beliefs:
    """The beliefs, holding `looks` as their looks."""
    b.core.looks = Looks(list(looks), Setup(None, {}), None, {})
    return b
