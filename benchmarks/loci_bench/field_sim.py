"""The field simulator (FIELD-MISSIONS.md §6): a robot in one MuJoCo world that moves where the agent says. Coarse actions
(`go` through a planner, `turn`, `look`, `wait`) so where to go is graded through memory, never control skill. Everything
agent-facing and every truth row is in the pose frame (origin at the robot's start, x along its initial heading, y to its
left, z up); the world is east-north-up. The same scenario, seed and actions (and anchor) give byte-identical observations. An
observation's `time` is a world happening now: the run's anchor (the wall clock at run preparation, field_entry.prepare) plus `t_s`,
so a live agent's `recall` without `as_of` reads a memory that is minutes old, never days.

The detector's flaws default to `field_perception.FLAWS` (mild). Detection always runs: the detector's list is the observation's
`seen` (the scripted agent's eyes, which the session writes to truth.jsonl and no packet carries), and feeds `truth.shown` (every
thing it boxed), `truth.identified` (those its right words for the range name: a person's top at 8-20 m) and `truth.known` (those
its full close-range words name: the outfit within 8 m). A live agent sees the pixels only."""
from __future__ import annotations

import math
from datetime import timedelta
from itertools import pairwise

import numpy as np

from . import stamps
from .errors import BenchError
from .field_kinds import Route, Thing
from .field_nav import Planner
from .field_perception import FLAWS, Flaws, observe, png
from .field_types import ACTIONS, Observation, Scenario
from .field_world import World, look_at

SIZE = (512, 384)                                    # the photo's width and height: T3 renders small
EXAMPLES = ['{"go": [x, y]}  a point in the pose frame, metres', '{"turn": 90}  degrees, left positive',
            '{"look": [x, y]}  face a point in the pose frame', '{"wait": 5}  seconds, 1 to 60']


def build(spec: dict, size: tuple[int, int] = SIZE) -> World:
    """The MuJoCo world of a scenario's `world` (FIELD-MISSIONS.md Appendix A): things, routes as movers, walls."""
    routes = [Route(Thing.from_spec(r["thing"]), [(float(t), (x, y)) for t, x, y in r["waypoints"]], r.get("before") == "absent",
                    r.get("after") == "absent") for r in spec.get("routes", [])]
    x0, y0, x1, y1 = spec["bounds"]
    return World([Thing.from_spec(t) for t in spec.get("things", [])], ground=spec.get("ground", "grass"), movers=routes, size=size,
                 walls=spec.get("walls"), half_size=max(120.0, *(abs(v) + 30.0 for v in (x0, y0, x1, y1))))


def _number(value) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def _bad(message: str) -> BenchError:
    return BenchError("bad_action", message, where="action", allowed=EXAMPLES)


def _normal(degrees: float) -> float:
    """An angle in (-180, 180]."""
    return 180.0 - (180.0 - degrees) % 360.0


class FieldSim:
    """Implements `field_types.Sim`. `drift`: metres of odometry error per metre travelled (a seeded random walk; 0 is
    exact), and `pose.sigma_m` says how much error has built up (at least 0.05). `seed` defaults to the scenario's. `anchor`: the world
    time of mission second 0, an ISO time (default: the wall clock now, to the second); tests pass one to keep `time` reproducible."""

    def __init__(self, scenario: Scenario, flaws: Flaws | None = None, drift: float = 0.0, seed: int | None = None,
                 anchor: str | None = None):
        self.scenario, self.drift = scenario, drift
        self.anchor = stamps.moment(anchor or stamps.wall_clock(), "anchor")
        self.flaws = FLAWS if flaws is None else flaws
        self.seed = (scenario.seed if seed is None else seed) & 0xFFFFFFFF
        robot = scenario.robot
        self.origin, self.heading0 = tuple(float(v) for v in robot["start"]), float(robot["heading_deg"])
        self.drone = bool(robot.get("drone", False))
        self.height = float(robot.get("camera_height_m", 1.0))
        self.speed, self.stride = float(robot.get("speed_mps", 1.0)), float(robot.get("stride_m", 4.0))
        self.radius = float(robot.get("radius_m", 0.35))
        self.pitch = float(robot.get("pitch_deg", -35.0 if self.drone else -5.0))
        self.world = build(scenario.world, SIZE)
        self.colours = {t.name: t.colour for t in self.world.things}
        self.x, self.y = self.origin
        self.heading = self.heading0                 # world degrees, anticlockwise from east
        self.t, self.n, self.walked = 0.0, 0, 0.0    # mission seconds, steps taken, metres walked by the last action
        self.error, self.variance = np.zeros(2), 0.0  # odometry: error in the pose frame, and its variance per axis

    def close(self) -> None:
        self.world.close()

    def start(self) -> Observation:
        return self._observe("")

    def act(self, action: dict) -> Observation:
        key, value = self._check(action)
        self.n += 1
        self.walked = 0.0
        return self._observe(getattr(self, f"_{key}")(value))

    # actions -------------------------------------------------------------------------------------------------------

    def _check(self, action) -> tuple[str, object]:
        if not isinstance(action, dict) or len(action) != 1 or next(iter(action)) not in ACTIONS:
            raise _bad(f"an action is one dict with one key of {list(ACTIONS)}, got {action!r}")
        key, value = next(iter(action.items()))
        if key in ("go", "look"):
            if not (isinstance(value, (list, tuple)) and len(value) == 2 and all(_number(v) for v in value)):
                raise _bad(f"{key} takes a point [x, y] of two numbers, got {value!r}")
        elif not _number(value):
            raise _bad(f"{key} takes a number, got {value!r}")
        elif key == "wait" and not 1 <= value <= 60:
            raise _bad(f"wait takes 1 to 60 seconds, got {value!r}")
        return key, value

    def _go(self, point) -> str:
        goal = self._world(*point)
        planner = Planner(self.scenario.world, self.t, radius_m=self.radius, drone=self.drone)
        try:
            path, aim = planner.path((self.x, self.y), goal, partial=True), planner.stand(goal)
        except BenchError:                            # nowhere free to stand: it does not move
            path, aim = [[self.x, self.y]], goal
        length = sum(math.dist(p, q) for p, q in pairwise(path))
        walked, left = 0.0, min(length, self.stride)
        for p, q in pairwise(path):
            leg = math.dist(p, q)
            part = min(leg, left)
            if part <= 0:
                break
            u = part / leg
            self.x, self.y = p[0] + u * (q[0] - p[0]), p[1] + u * (q[1] - p[1])
            self.heading = math.degrees(math.atan2(q[1] - p[1], q[0] - p[0]))
            walked, left = walked + part, left - part
        self.t += walked / self.speed + 1.0
        self.walked = walked
        if self.drift and walked:
            rng = np.random.default_rng([self.seed, self.n, 1])
            self.error = self.error + rng.normal(0.0, self.drift * walked, 2)
            self.variance += (self.drift * walked) ** 2
        target, gap = f"[{point[0]:.1f}, {point[1]:.1f}]", math.dist(path[-1], goal)
        if length > self.stride or gap <= 0.25:
            return f"went {walked:.1f} m toward {target}"
        if math.dist(path[-1], aim) > 0.25:                      # it could not reach even the nearest place to stand
            return f"blocked after {walked:.1f} m toward {target}"
        why = "the area ends there" if planner.clamp(goal) != tuple(goal) else "something stands there"
        return f"stopped {gap:.1f} m short of {target}: {why}"

    def _turn(self, degrees) -> str:
        self.heading += degrees
        self.t += 1.0
        return f"turned {degrees:.1f} degrees"

    def _look(self, point) -> str:
        gx, gy = self._world(*point)
        self.t += 1.0
        if math.hypot(gx - self.x, gy - self.y) < 0.05:
            return f"already at [{point[0]:.1f}, {point[1]:.1f}]"
        turn = _normal(math.degrees(math.atan2(gy - self.y, gx - self.x)) - self.heading)
        self.heading += turn
        return f"turned {turn:.1f} degrees to face [{point[0]:.1f}, {point[1]:.1f}]"

    def _wait(self, seconds) -> str:
        self.t += seconds
        return f"waited {seconds:g} s"

    # frames --------------------------------------------------------------------------------------------------------

    def _pose(self, x: float, y: float) -> tuple[float, float]:
        """A world point in the pose frame."""
        a, dx, dy = math.radians(self.heading0), x - self.origin[0], y - self.origin[1]
        return dx * math.cos(a) + dy * math.sin(a), -dx * math.sin(a) + dy * math.cos(a)

    def _world(self, px: float, py: float) -> tuple[float, float]:
        """A pose-frame point in the world."""
        a = math.radians(self.heading0)
        return self.origin[0] + px * math.cos(a) - py * math.sin(a), self.origin[1] + px * math.sin(a) + py * math.cos(a)

    # observation ---------------------------------------------------------------------------------------------------

    def _observe(self, moved: str) -> Observation:
        heading, pitch = math.radians(self.heading), math.radians(self.pitch)
        position = np.array([self.x, self.y, self.height])
        shot = self.world.shoot(position, position + [math.cos(heading) * math.cos(pitch), math.sin(heading) * math.cos(pitch), math.sin(pitch)], self.t)
        seen, det, identified, known = observe(shot, np.random.default_rng([self.seed, self.n, 0]), self.flaws, self.world.camera, self.colours)
        x, y = self._pose(self.x, self.y)
        turn = math.radians(_normal(self.heading - self.heading0))
        ox, oy = round(x + float(self.error[0]), 2), round(y + float(self.error[1]), 2)
        odometry = {"x": ox, "y": oy, "z": self.height, "heading_deg": round(math.degrees(turn), 1),
                    "sigma_m": round(max(0.05, math.sqrt(self.variance)), 2)}
        facing = math.radians(odometry["heading_deg"])
        rotation = look_at(np.zeros(3), [math.cos(facing) * math.cos(pitch), math.sin(facing) * math.cos(pitch), math.sin(pitch)])
        things = {}
        for thing in self.world.things:
            centre = self.world.centre(thing.name, self.t)
            things[thing.name] = None if centre is None else [round(v, 3) for v in (*self._pose(float(centre[0]), float(centre[1])), float(centre[2]))]
        shown = list(dict.fromkeys(name for name in det.values() if name))
        truth = {"pose": {"x": round(x, 3), "y": round(y, 3), "z": self.height, "heading_deg": round(math.degrees(turn), 3)},
                 "things": things, "det": det, "shown": shown, "identified": identified, "known": known, "walked_m": round(self.walked, 3)}
        return Observation(
            step=self.n, t_s=round(self.t, 3), time=(self.anchor + timedelta(seconds=self.t)).strftime("%Y-%m-%dT%H:%M:%SZ"),
            pose=odometry, camera=dict(self.world.camera), position_m=[ox, oy, self.height],
            rotation=[[round(float(v), 6) for v in row] for row in rotation], png=png(shot.rgb, self.n), seen=seen, moved=moved, truth=truth)
