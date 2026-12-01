"""The four T3 field-mission templates (FIELD-MISSIONS.md §4) as plain data: `build(template, seed, ...)` returns a
`Scenario` that field_sim renders and field_questions grades. Building one needs no MuJoCo; only the simulator renders.

    scout_follow    a park or street block: find a person among lookalikes behind buildings, then follow them
    fetch_return    a yard: find a crate behind a shed, come back, go to it again; a van parks across the way
    inspect_rounds  a building of 4-5 rooms: inspect every room twice while a chair, a bin and a crate change
    trail_patrol    a forest or farm loop sized to the steps: patrol it twice while a log falls, a gate opens, a van leaves

This module holds what the templates share: the placement helper, the robot, the radio chatter and the asks. The
outdoor and indoor templates are in field_scenes_outdoor.py and field_scenes_indoor.py. Everything is deterministic
per (template, seed, dials): a template draws only from `random.Random(f"{template}-{seed}")`, and the chatter dial from
a stream of its own, so turning it on never changes the world. World coordinates are east-north-up metres (Appendix A of
FIELD-MISSIONS.md); the simulator converts them to the pose frame. What an agent is told (the mission, the radio) is in
the pose frame, and a place is named by its coordinates, never by a name the agent was not shown."""
from __future__ import annotations

import importlib
import math
import random
import re
from typing import Any

from .errors import BenchError
from .field_kinds import radius
from .field_types import FAMILIES, Scenario

TEMPLATES = ("scout_follow", "fetch_return", "inspect_rounds", "trail_patrol")
CHATTER = ("off", "light", "heavy")
VARIANTS = {"fetch_return": ("change",)}                 # a template's variants (None is always allowed)
MODULES = {"scout_follow": "field_scenes_outdoor", "fetch_return": "field_scenes_outdoor", "trail_patrol": "field_scenes_outdoor",
           "inspect_rounds": "field_scenes_indoor"}
DRONES = ("trail_patrol",)                               # the templates a drone flies: its camera cannot tell outfits or read a room
DEFAULT_STEPS, MIN_STEPS, MAX_STEPS, LONG_STEPS = 40, 5, 100, 1000   # over MAX_STEPS needs explicit long=True
TRIES = 200                                              # layouts drawn before a template gives up (a crowded building fails 9 in 10)
GROUND_BODY = "a wheeled ground robot with one forward camera 1.0 m up"
DRONE_BODY = "a small drone with one camera pointing forward and down, flying 8 m up"
BIG_M = 0.5                                              # things at least this far across are walked round by people, not through


def to_pose(robot: dict, point: Any) -> list[float]:
    """A world point in the pose frame of `robot` (origin at its start, x along its heading, y to its left), rounded to 0.1 m."""
    a, dx, dy = math.radians(robot["heading_deg"]), point[0] - robot["start"][0], point[1] - robot["start"][1]
    return [round(dx * math.cos(a) + dy * math.sin(a), 1) + 0.0, round(-dx * math.sin(a) + dy * math.cos(a), 1) + 0.0]


SPOT = re.compile(r"\[(-?\d+(?:\.\d+)?), (-?\d+(?:\.\d+)?)\]")        # what spot_text writes


def spot_text(point: Any) -> str:
    """A pose-frame point as the agent reads it: "[x, y]"."""
    return f"[{point[0]:.1f}, {point[1]:.1f}]"


def spots(text: str) -> list[list[float]]:
    """The pose-frame points a text names, in order: `spot_text`'s inverse, the one parser of the texts this module's scenes write (the
    mission's waypoints and a question's "the shed near [x, y]")."""
    return [[float(x), float(y)] for x, y in SPOT.findall(text)]


def thing(name: str, kind: str, at: Any, yaw_deg: float = 0.0, colour: str | None = None) -> dict:
    row: dict[str, Any] = {"name": name, "kind": kind, "at": [round(float(at[0]), 2), round(float(at[1]), 2)],
                           "yaw_deg": round(float(yaw_deg), 1)}
    if colour:
        row["colour"] = colour
    return row


def route(row: dict, keys: list, before: str = "first", after: str = "last") -> dict:
    """A thing on timed waypoints [t_s, x, y]; `before`/`after`: where it is outside them ("first"/"last" key, or "absent")."""
    return {"thing": row, "waypoints": [[round(t, 1), round(x, 2), round(y, 2)] for t, x, y in keys], "before": before, "after": after}


def at_time(moves: dict, t_s: float, place: Any) -> None:
    """Add a move to a thing row: at t_s it jumps to `place`, or is taken away (None)."""
    moves[f"{t_s:.1f}"] = None if place is None else [round(place[0], 2), round(place[1], 2)]


def seg_dist(p: Any, q: Any, c: Any) -> float:
    """Distance from point c to the segment p-q."""
    dx, dy = q[0] - p[0], q[1] - p[1]
    u = 0.0 if dx == dy == 0 else max(0.0, min(1.0, ((c[0] - p[0]) * dx + (c[1] - p[1]) * dy) / (dx * dx + dy * dy)))
    return math.hypot(c[0] - p[0] - u * dx, c[1] - p[1] - u * dy)


class Yard:
    """Things placed in a bounded area without overlapping: each footprint is the circle that reaches its farthest corner
    (`field_kinds.radius`), and a spot is free when it is inside the bounds and clear of every circle (the start's too:
    nothing stands on the robot)."""

    def __init__(self, rng: random.Random, bounds: list[float], start: Any, keep: float = 4.0):
        self.rng, self.bounds = rng, bounds
        self.things: list[dict] = []
        self.circles: list[tuple[float, float, float]] = [(start[0], start[1], keep)]
        self.big: list[tuple[float, float, float]] = []

    def inside(self, at: Any, radius: float = 0.0) -> bool:
        x0, y0, x1, y1 = self.bounds
        return x0 + radius <= at[0] <= x1 - radius and y0 + radius <= at[1] <= y1 - radius

    def free(self, at: Any, radius: float, margin: float = 0.5) -> bool:
        return self.inside(at, radius) and all(math.dist(at, c[:2]) >= radius + c[2] + margin for c in self.circles)

    def reserve(self, at: Any, radius: float) -> None:
        self.circles.append((at[0], at[1], radius))

    def spot(self, radius: float, region: Any = None, ring: Any = None, margin: float = 0.5, tries: int = 1000) -> tuple | None:
        """A random free spot in `region` (x0, y0, x1, y1), and within `ring` = (point, low, high) metres of a point."""
        x0, y0, x1, y1 = region or self.bounds
        for _ in range(tries):
            at = (self.rng.uniform(x0 + radius, x1 - radius), self.rng.uniform(y0 + radius, y1 - radius))
            if (ring is None or ring[1] <= math.dist(at, ring[0]) <= ring[2]) and self.free(at, radius, margin):
                return at
        return None

    def put(self, name: str, kind: str, at: Any, yaw_deg: float = 0.0, colour: str | None = None) -> dict:
        row = thing(name, kind, at, yaw_deg, colour)
        self.things.append(row)
        self.reserve(at, radius(kind))
        if radius(kind) >= BIG_M:
            self.big.append(self.circles[-1])
        return row

    def scatter(self, name: str, kind: str, colour: str | None = None, yaw_deg: float | None = None, required: bool = True,
                **where: Any) -> dict | None:
        at = self.spot(radius(kind), **where)
        if at is None:
            if required:
                raise BenchError("no_room", f"no free spot for {name} ({kind})", where="field_scenes",
                                allowed=["another seed", "a larger area"])
            return None
        yaw = float(self.rng.choice([0.0, 90.0, 180.0, 270.0]) + self.rng.uniform(-15, 15)) if yaw_deg is None else yaw_deg
        return self.put(name, kind, at, yaw, colour)

    def clear_walk(self, a: Any, b: Any, margin: float = 0.7) -> bool:
        """Whether a person can walk the straight line a-b without crossing a thing (all but the smallest)."""
        return all(seg_dist(a, b, c[:2]) >= c[2] + margin for c in self.big)

    def wander(self, start: Any, speed: float, until: float, legs: tuple[float, float] = (8.0, 20.0)) -> list[tuple]:
        """Timed waypoints (t_s, x, y) of a person who walks clear legs from `start` until `until` seconds, then stands."""
        keys, here, t = [(0.0, *start)], tuple(start), 0.0
        while t < until:
            for _ in range(40):
                length, heading = self.rng.uniform(*legs), self.rng.uniform(0, 2 * math.pi)
                there = (here[0] + length * math.cos(heading), here[1] + length * math.sin(heading))
                if self.inside(there, 2.0) and self.clear_walk(here, there):
                    break
            else:
                break
            t += length / speed
            keys.append((t, *there))
            here = there
        return keys + [(max(until, t) + 1.0, *here)]


def make_robot(start: Any, heading_deg: float, drone: bool, speed: float = 1.0, stride: float = 4.0, radius: float = 0.35) -> dict:
    """The robot of Appendix A: a ground robot with its camera 1.0 m up, or a drone at 8 m pitched 35° down (faster, longer strides)."""
    robot = {"start": [round(float(start[0]), 2), round(float(start[1]), 2)], "heading_deg": round((float(heading_deg) + 180.0) % 360.0 - 180.0, 1),
             "camera_height_m": 1.0, "speed_mps": speed, "stride_m": stride, "drone": False, "radius_m": radius, "pitch_deg": -5.0}
    if drone:
        robot.update(camera_height_m=8.0, speed_mps=3.0, stride_m=12.0, drone=True, pitch_deg=-35.0)
    return robot


def step_seconds(robot: dict) -> float:
    return robot["stride_m"] / robot["speed_mps"] + 1.0


def horizon(steps: int, robot: dict) -> float:
    """The mission time a run is nominally long: 80% of every step covering a full stride (agents turn, look and stop short)."""
    return round(0.8 * steps * step_seconds(robot), 1)


def asks(steps: int, after_loss: list[str], mid: list[str], end: list[str]) -> dict:
    """Fixed asks at half the steps and at the end, and one ask `k` = 1 step after each compaction (the first 3 of them).
    Every after-loss ask carries `count`, `heard` and `path_length` and the template's subject families (what only memory
    answers); the `start_*` families are odometry arithmetic and only go in the end ask, as a control."""
    return {"fixed": [{"step": max(1, round(steps * 0.5)), "families": mid}, {"step": "end", "families": end}],
            "after_loss": {"k": 1, "families": ["count", "heard", "path_length", *after_loss], "max": 3}}


_TRAFFIC = (("{who}: battery at {n}%, no action needed.", 20, 95), ("{who}: all quiet on my side.", 0, 0),
            ("base: wind {n} km/h from the west.", 5, 30), ("{who}: moving to checkpoint {n}.", 1, 9),
            ("base: rain expected within {n} minutes.", 15, 90), ("{who}: link check, signal good.", 0, 0),
            ("base: temperature {n} degrees C, no change expected.", 8, 28), ("{who}: nothing to report.", 0, 0),
            ("base: next status call in {n} minutes.", 5, 30))


def radio_chatter(rng: random.Random, steps: int, level: str) -> list[dict]:
    """Radio that carries nothing a mission needs: other robots' status, weather, batteries. light ~1 message per 4 steps,
    heavy 1 per step."""
    every = {"off": 0, "light": 4, "heavy": 1}[level]
    rows = []
    for first in range(1, steps, every) if every else []:
        text, low, high = rng.choice(_TRAFFIC)
        text = text.format(who=rng.choice(["rover-3", "drone-4", "rover-5"]), n=rng.randint(low, high))
        rows.append({"step": min(steps - 1, first + rng.randrange(every)), "from": text.split(":")[0], "text": text})
    return rows


def build(template: str, seed: int, steps: int | None = None, chatter: str = "off", variant: str | None = None,
          drone: bool = False, long: bool = False) -> Scenario:
    """The scenario of `template` for `seed`: the same JSON for the same arguments. `steps` is 5-100 (default 40; more needs
    `long`, as the tools refuse a long package without it), `chatter` is off, light or heavy, `variant` is None or one
    the template has (fetch_return: "change", where the operator switches the goal crate), `drone` flies it at 8 m."""
    where = "field_scenes.build"
    steps = DEFAULT_STEPS if steps is None else steps
    for argument, value, allowed in (("template", template, TEMPLATES), ("chatter", chatter, CHATTER),
                                     ("variant", variant, (None, *VARIANTS.get(template, ())))):
        if value not in allowed:
            raise BenchError(f"bad_{argument}", f"{argument} {value!r} is not one of the choices", where=f"{where}({argument})",
                            allowed=[str(a) for a in allowed])
    if not MIN_STEPS <= steps <= (LONG_STEPS if long else MAX_STEPS):
        raise BenchError("bad_steps", f"{steps} steps; over {MAX_STEPS} needs long=True", where=f"{where}(steps)",
                        allowed=[f"{MIN_STEPS} to {MAX_STEPS}", "more only with long=True"])
    if drone and template not in DRONES:
        raise BenchError("bad_drone", f"{template} needs a ground robot: a drone cannot tell outfits and colours apart or fly indoors",
                        where=f"{where}(drone)", allowed=["drone=False", *(f"drone=True with {t}" for t in DRONES)])
    make, rng = getattr(importlib.import_module(f"{__package__}.{MODULES[template]}"), template), random.Random(f"{template}-{seed}")
    for _ in range(TRIES):                              # a layout that does not fit is drawn again, from the same stream
        try:
            parts = make(rng, steps, variant, drone)
            break
        except BenchError as error:
            if error.code != "no_room":
                raise
            last = error
    else:
        raise last
    unknown = {f for ask in (*parts["asks"]["fixed"], parts["asks"]["after_loss"]) for f in ask["families"]} - set(FAMILIES)
    if unknown:
        raise BenchError("unknown_family", f"{template} asks {sorted(unknown)}", where=f"{where}(asks)", allowed=list(FAMILIES))
    chat = radio_chatter(random.Random(f"{template}-{seed}-chatter"), steps, chatter)
    parts["radio"] = sorted(parts["radio"] + chat, key=lambda row: row["step"] if "step" in row else row["t_s"] / step_seconds(parts["robot"]))
    return Scenario(template=template, seed=seed, steps=steps, **parts)
