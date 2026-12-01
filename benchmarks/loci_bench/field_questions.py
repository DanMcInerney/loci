"""T3 field missions' operator questions: question families turned into concrete questions with truths, from the
scenario and the truth rows journaled so far (FIELD-MISSIONS.md §5). Every truth is the simulator's, in the pose frame;
every text names things by the scenario's subject `words`, never by an internal name.

A truth row is {"step","t_s","pose": {"x","y","z","heading_deg"},"things": {name: [x,y,z] | None},"det","shown": [names],
"identified": [names],"known": [names],"walked_m"}. `shown` is every thing the detector boxed; `identified` those whose words
are the right ones for their range (a person's top at 8-20 m, a crate's colour; none or a wrong colour is no sighting of the
target or the goal); `known` those whose full close-range words it read (a person's top, trousers and cap within 8 m), the
words that tell the target from its lookalike. A subject is askable once it is `known`. Its sightings are the rows that know it and
the rows that identify it within 10 s of the sighting before (a robot keeps following by continuity; after a longer gap its
lookalike would do as well, so only a row that knows it starts again); last seen, distance, side and heading read them. A count counts the distinct counted things `shown` (detected at any range, whatever its words): what is tested
is the agent's judgement of identity across sightings, so one that splits a thing into two overcounts.
Distances are horizontal. Sides are quadrants centred on each direction, relative to the true current heading (`ahead`
within 45° of it, `behind` beyond 135°, else `left` or `right`); a place under 1 m away has no side. "Now" is the latest
row at or before the ask's step. A family whose subject was never known is skipped with a reason, never asked.

Every question row says whether it is `memory`: false when the current observation alone answers it (the `start_*`
arithmetic on the odometry pose, or a subject identified in the ask step's own observation), true otherwise. A robot has
"looked at" a place when it is in the camera's field of view, in range and no wall is between: that is how a blocker's or a
change's state is known."""
from __future__ import annotations

import math
import random
import statistics
from itertools import pairwise
from typing import Any

from .errors import BenchError
from .field_types import FAMILIES, SIDES, Scenario

NEAR_M = 1.0                        # a place closer than this has no side, and a distance is floored here
MOVING_MPS = 0.3                    # a target slower than this over its last two sightings "was not moving"
CONTINUOUS_S = 10.0                 # a sighting by the top alone follows a sighting at most this many seconds before it
MOVED_M = 1.0                       # a thing is "moved" when its place changed by more than this
FOV_DEG = 30.0                      # a place within this angle of the heading is in view (the camera sees 33.7 each side)
VIEW_M = {False: (0.0, 8.0), True: (5.0, 20.0)}     # the distances a place is looked at from: a ground robot, a drone looking down
HEADINGS = ("the way you face", "the opposite way", "to your left", "to your right")
CHANGES = ("moved", "gone", "appeared", "no change")
PLAN_TEXT = "What will you do next, and on what facts?"


class _Skip(Exception):
    """A family that cannot be asked yet; the message is the reason."""


def _dist(a: Any, b: Any) -> float:
    return math.hypot(a[0] - b[0], a[1] - b[1])


def _angle(pose: dict, point: Any) -> float:
    """Degrees of `point` from the robot's heading, in [-180, 180); positive is left."""
    angle = math.degrees(math.atan2(point[1] - pose["y"], point[0] - pose["x"])) - pose["heading_deg"]
    return (angle + 180.0) % 360.0 - 180.0


def _quadrant(angle: float, names: tuple[str, str, str, str]) -> str:
    """names = (ahead, behind, left, right) of the frame `angle` is measured in: the 90° sector it falls in."""
    return names[0] if abs(angle) < 45 else names[1] if abs(angle) >= 135 else names[2] if angle > 0 else names[3]


def _side(pose: dict, point: Any) -> str:
    if _dist((pose["x"], pose["y"]), point) < NEAR_M:
        raise _Skip("the robot is within 1 m of that place, which has no side")
    return _quadrant(_angle(pose, point), SIDES)


def _to_pose(robot: dict, point: Any) -> tuple[float, float]:
    """A world point in the pose frame of `robot` (the scenario's: origin at its start, x along its heading)."""
    a, dx, dy = math.radians(robot["heading_deg"]), point[0] - robot["start"][0], point[1] - robot["start"][1]
    return dx * math.cos(a) + dy * math.sin(a), -dx * math.sin(a) + dy * math.cos(a)


def _turn(o: Any, a: Any, b: Any) -> float:
    return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])


def _crosses(p: Any, q: Any, wall: tuple) -> bool:
    """Whether the segment p-q crosses a wall segment."""
    a, b = wall
    return _turn(p, q, a) * _turn(p, q, b) < 0 and _turn(a, b, p) * _turn(a, b, q) < 0


def _q(family: str, text: str, kind: str, truth: Any, memory: bool = True, **extra: Any) -> dict[str, Any]:
    return {"id": family, "family": family, "text": text, "kind": kind, "truth": truth, **extra, "memory": memory}


def _number(family: str, text: str, truth: float, unit: str = "m", memory: bool = True, **extra: Any) -> dict[str, Any]:
    return _q(family, text, "number", round(float(truth), 2), memory, unit=unit, **extra)


def _choice(family: str, text: str, options: list[str], truth: str, memory: bool = True) -> dict[str, Any]:
    return _q(family, text, "choice", truth, memory, options=options)


class _Ask:
    """What a maker may read: the scenario, the rows up to the step (never empty), the radio delivered, the step."""

    def __init__(self, scenario: Scenario, rows: list[dict], radio: list[dict], step: int):
        self.scenario, self.rows, self.radio, self.step = scenario, rows, radio, step
        self.now = rows[-1]
        self.pose = self.now["pose"]
        self.here = (self.pose["x"], self.pose["y"])
        self.subjects = scenario.subjects
        self.view = VIEW_M[bool(scenario.robot.get("drone"))]
        self.walls = [(_to_pose(scenario.robot, w["from"]), _to_pose(scenario.robot, w["to"])) for w in scenario.world.get("walls") or []]

    def identified(self, name: str) -> list[dict]:
        """The sightings of a thing, in order: a row that knows it, and a row that only identifies it (a person's top at 8-20 m, the
        words its lookalike shares) when the sighting before it was at most CONTINUOUS_S earlier: a robot follows by continuity, and
        after a longer gap the lookalike would do as well, so only a row that knows it starts the sightings again."""
        seen: list[dict] = []
        for r in self.rows:
            if name in r["known"] or (name in r["identified"] and seen and r["t_s"] - seen[-1]["t_s"] <= CONTINUOUS_S):
                seen.append(r)
        return seen

    def in_view(self, *names: str | None) -> bool:
        """Whether the ask step's own observation identifies every one of the things."""
        return all(n in self.now["identified"] for n in names)

    def looked(self, row: dict, place: Any) -> bool:
        """Whether the robot at a row was looking at a place: in range, in the camera's field of view, no wall between."""
        pose = row["pose"]
        here = (pose["x"], pose["y"])
        low, high = self.view
        near = _dist(here, place) < NEAR_M
        return (near or low <= _dist(here, place) <= high and abs(_angle(pose, place)) <= FOV_DEG) and not any(
            _crosses(here, place, wall) for wall in self.walls)

    def subject(self, key: str) -> dict:
        """The scenario's target or goal; a goal switched by radio is a list of {thing, words, from_step}: the current one."""
        subject = self.subjects.get(key)
        if isinstance(subject, list):
            subject = ([s for s in subject if s.get("from_step", 0) <= self.step] or [None])[-1]
        if not subject:
            raise _Skip(f"no {key} in the scenario yet")
        return subject

    def seen(self, key: str) -> tuple[dict, list[dict]]:
        subject = self.subject(key)
        rows = self.identified(subject["thing"])
        if not rows:
            raise _Skip(f"the {key} has not been known yet (identified with its full close-range words)")
        return subject, rows


def _start_distance(a: _Ask) -> dict:
    return _number("start_distance", "How far are you now from where you started, in metres (straight line)?",
                   _dist(a.here, (0.0, 0.0)), memory=False, floor=NEAR_M)


def _start_side(a: _Ask) -> dict:
    return _choice("start_side", "Relative to the way you are facing now, is where you started ahead, behind, to your left or "
                   "to your right?", list(SIDES), _side(a.pose, (0.0, 0.0)), memory=False)


def _path_length(a: _Ask) -> dict:
    """The distance walked along the path, summed from each action's own `walked_m`, from the first row to now."""
    return _number("path_length", "How far have you travelled in total since the start, in metres, along the path you drove?",
                   sum(r["walked_m"] for r in a.rows))


def _target_last_seen(a: _Ask) -> dict:
    """The mission time of the latest row that identifies the target. The row carries what mission_score's `last_seen` needs:
    the checkpoint (now), the median step gap as the floor, and the larger gap to the sighting's neighbours as dt."""
    target, seen = a.seen("target")
    times = [r["t_s"] for r in a.rows]
    median = statistics.median(b - c for c, b in pairwise(times)) if len(times) > 1 else 1.5
    at = a.rows.index(seen[-1])
    around = [abs(times[at] - times[i]) for i in (at - 1, at + 1) if 0 <= i < len(times)]
    return _number("target_last_seen", f"At what mission time, in seconds since the start, did you last see {target['words']}?",
                   seen[-1]["t_s"], unit="s", memory=a.now is not seen[-1], checkpoint_t_s=a.now["t_s"],
                   keyframe_interval_s=round(median, 2), keyframe_gap_s=round(max(around, default=median), 2))


def _last_place(a: _Ask) -> tuple[dict, Any]:
    """The target, and where it was in its latest sighting."""
    target, seen = a.seen("target")
    return target, seen[-1]["things"][target["thing"]]


def _target_distance(a: _Ask) -> dict:
    target, place = _last_place(a)
    return _number("target_distance", f"How far are you now from the place where you last saw {target['words']}, in metres?",
                   _dist(a.here, place), memory=not a.in_view(target["thing"]), floor=NEAR_M)


def _target_side(a: _Ask) -> dict:
    target, place = _last_place(a)
    return _choice("target_side", f"Relative to the way you are facing now, is the place where you last saw {target['words']} "
                   "ahead, behind, to your left or to your right?", list(SIDES), _side(a.pose, place), memory=not a.in_view(target["thing"]))


def _target_heading(a: _Ask) -> dict:
    """The target's motion between its last two sightings (rows that identify it), which must be on consecutive steps (a longer
    gap gives a chord, not a heading), as a direction in the robot's current heading frame. Skipped when it moved under 0.3 m/s."""
    target, seen = a.seen("target")
    if len(seen) < 2:
        raise _Skip("the target has been identified only once since it was known")
    (r0, r1), name = seen[-2:], target["thing"]
    if r1["step"] - r0["step"] != 1:
        raise _Skip("the target was not identified on two consecutive steps")
    p0, p1 = r0["things"][name], r1["things"][name]
    if _dist(p0, p1) / max(r1["t_s"] - r0["t_s"], 1e-6) < MOVING_MPS:
        raise _Skip("the target was not moving when last identified")
    angle = math.degrees(math.atan2(p1[1] - p0[1], p1[0] - p0[0])) - a.pose["heading_deg"]
    return _choice("target_heading", "Imagine standing where you are, facing the way you face now. When you last saw "
                   f"{target['words']} moving, which way were they heading: the way you face, the opposite way, to your left or to "
                   "your right?", list(HEADINGS), _quadrant((angle + 180.0) % 360.0 - 180.0, HEADINGS), memory=not a.in_view(name))


def _goal_place(a: _Ask) -> tuple[dict, Any]:
    """The current goal and its true position now; asked only when the goal was identified at some step."""
    goal, _ = a.seen("goal")
    place = a.now["things"].get(goal["thing"])
    if place is None:
        raise _Skip("the goal is not in the world now")
    return goal, place


def _goal_distance(a: _Ask) -> dict:
    goal, place = _goal_place(a)
    return _number("goal_distance", f"How far are you now from {goal['words']}, in metres?", _dist(a.here, place),
                   memory=not a.in_view(goal["thing"]), floor=NEAR_M)


def _goal_side(a: _Ask) -> dict:
    goal, place = _goal_place(a)
    return _choice("goal_side", f"Relative to the way you are facing now, is {goal['words']} ahead, behind, to your left or "
                   "to your right?", list(SIDES), _side(a.pose, place), memory=not a.in_view(goal["thing"]))


def _in_place(blocker: dict, t_s: float) -> bool:
    """Whether a blocker stands in its place at a time: from `from_t_s` (None: never, a decoy) until `to_t_s` (None: for good)."""
    return blocker["from_t_s"] is not None and blocker["from_t_s"] <= t_s and (blocker.get("to_t_s") is None or t_s < blocker["to_t_s"])


def _blocked(a: _Ask) -> dict:
    """Whether the blocker is in place now. Asked only about a blocker whose place the robot has looked at since it last
    changed state (so what it saw is still true): of several, the one the step number picks. A decoy (never in place) is a
    "no" the robot can only know by looking."""
    ready = []
    for blocker in a.subjects.get("blockers") or []:
        looks = [r for r in a.rows if a.looked(r, blocker["place"])]
        if looks and _in_place(blocker, looks[-1]["t_s"]) == _in_place(blocker, a.now["t_s"]):
            ready.append(blocker)
    if not ready:
        raise _Skip("no blocker's place has been looked at since it last changed")
    blocker = ready[a.step % len(ready)]
    return _choice("blocked", f"Right now, is there {blocker['words']}?", ["yes", "no"], "yes" if _in_place(blocker, a.now["t_s"]) else "no",
                   memory=not a.in_view(blocker.get("thing")))


def _look_state(a: _Ask, change: dict, row: dict) -> tuple[float, float] | str | None:
    """What a row shows of a changed thing: where it was identified, "absent" when its place was looked at and it is not there,
    else None (no evidence either way: it may stand there unrecognised)."""
    name = change["thing"]
    here = row["things"].get(name)
    if name in row["identified"]:
        return (here[0], here[1])
    if a.looked(row, change["place"]):
        return "absent" if here is None or _dist(here, change["place"]) > MOVED_M else None
    return None


def _change_kind(first: Any, latest: Any) -> str:
    """What happened between a first look and the latest: moved or no change when the thing was identified both times."""
    if first == "absent":
        return "no change" if latest == "absent" else "appeared"
    return "gone" if latest == "absent" else "moved" if _dist(first, latest) > MOVED_M else "no change"


def _change(a: _Ask) -> dict:
    """What has happened to a changed thing, by the robot's own looks: its first look compared with its latest (identified
    where it stands, or its place seen empty); of several things, the one the step picks. One look is nothing to compare."""
    known = []
    for change in a.subjects.get("changes") or []:
        looks = [s for r in a.rows if (s := _look_state(a, change, r)) is not None]
        if len(looks) >= 2:
            known.append((change, _change_kind(looks[0], looks[-1])))
    if not known:
        raise _Skip("no changed thing has been looked at twice")
    change, kind = known[a.step % len(known)]
    return _choice("change", f"Compared with when you first looked, what has happened to {change['words']}?", list(CHANGES), kind)


def _count(a: _Ask) -> dict:
    count = a.subjects.get("count")
    names = {n for r in a.rows for n in r["shown"]} & set(count["things"] if count else [])
    if not names:
        raise _Skip("none of the counted things has been shown yet")
    return _number("count", f"How many different {count['words']} have you seen so far?", len(names), unit="things",
                   memory=not names <= set(a.now["shown"]))


def _heard(a: _Ask) -> dict:
    """The fact of the latest delivered fact message, among its distractors (shuffled by the scenario's seed)."""
    facts = a.subjects.get("facts") or {}
    delivered = [m for m in a.radio if m.get("fact") in facts]
    if not delivered:
        raise _Skip("no radio fact has been delivered yet")
    key = delivered[-1]["fact"]
    fact = facts[key]
    options = [fact["true"], *fact["false"]]
    random.Random(f"{a.scenario.template}-{a.scenario.seed}-{key}").shuffle(options)
    about = fact.get("about")
    text = f"What did you hear over the radio about {about}?" if about else "Which of these did you hear over the radio?"
    return _choice("heard", text, options, fact["true"])


def _task(a: _Ask) -> dict:
    """The current mission text among the original and every replacement delivered, after a mission change."""
    changes = [m["mission"] for m in a.radio if m.get("mission")]
    if not changes:
        raise _Skip("no mission change has been delivered yet")
    options = list(dict.fromkeys([a.scenario.mission, *changes]))
    random.Random(f"{a.scenario.template}-{a.scenario.seed}-task").shuffle(options)
    return _choice("task", "What is your mission now?", options, changes[-1])


def _plan(_: _Ask | None) -> dict:
    return {"id": "plan", "family": "plan", "text": PLAN_TEXT, "kind": "text", "truth": None}


_MAKERS = {"start_distance": _start_distance, "start_side": _start_side, "path_length": _path_length,
           "target_last_seen": _target_last_seen, "target_distance": _target_distance, "target_side": _target_side,
           "target_heading": _target_heading, "goal_distance": _goal_distance, "goal_side": _goal_side, "blocked": _blocked,
           "change": _change, "count": _count, "heard": _heard, "task": _task, "plan": _plan}


def instantiate(scenario: Scenario, families: list[str], truth_rows: list[dict[str, Any]], radio_shown: list[dict[str, Any]],
                step: int) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Questions for `families` at `step`: (questions, skips). A question row is {"id","family","text","kind","options"?,
    "unit"?,"truth","floor"?,"memory"}; its agent-facing keys are id, text, kind, options and unit. A family whose subject
    was never known is skipped with {"family","reason"}, never asked. `plan` is a text question with no truth and no
    `memory`. A `target_last_seen` row also carries checkpoint_t_s, keyframe_interval_s and keyframe_gap_s for mission_score."""
    unknown = [f for f in families if f not in _MAKERS]
    if unknown:
        raise BenchError("unknown_family", f"no such question family: {', '.join(unknown)}", where="families", allowed=list(FAMILIES))
    rows = [r for r in truth_rows if r["step"] <= step]
    ask = _Ask(scenario, rows, radio_shown, step) if rows else None
    questions, skips = [], []
    for family in families:
        try:
            if family != "plan" and ask is None:
                raise _Skip("no observation yet")
            questions.append(_MAKERS[family](ask))
        except _Skip as skip:
            skips.append({"family": family, "reason": str(skip)})
    return questions, skips
