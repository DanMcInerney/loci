"""The outdoor T3 templates (FIELD-MISSIONS.md §4): scout_follow, fetch_return and trail_patrol. Each takes (rng, steps,
variant, drone) and returns the Scenario's parts; field_scenes.build adds the chatter and the template, seed and steps. Only
trail_patrol is flown by a drone (field_scenes.DRONES).

Subjects (grader-only) name what a question is about: `blockers` and `changes` carry the pose-frame place a robot has to
look at to know the thing's state, and a decoy blocker (no `thing`, never in place) is a question whose answer is "no"."""
from __future__ import annotations

import math
import random
from typing import Any

from .errors import BenchError
from .field_kinds import NEAR_COLOUR, radius
from .field_scenes import DRONE_BODY, GROUND_BODY, Yard, asks, at_time, horizon, make_robot, route, spot_text, step_seconds, thing, to_pose

TOPS = ("red", "blue", "yellow", "green", "white", "orange")
TROUSERS = ("black", "grey", "brown", "blue")
CAPS = ("white", "red", "blue", "yellow", "black")
CAR_COLOURS = ("red", "blue", "grey", "yellow", "green", "white")
VAN_COLOURS = ("white", "red", "blue", "yellow", "grey")
WALK_MPS = 1.2
HEADINGS = ("straight ahead", "ahead and to your left", "ahead and to your right")     # where the operator says the target is
GOAL_FAMILIES = ["goal_distance", "goal_side"]
LAP_SHARE = 0.3                                          # a patrol's loop is this share of the run's strides: two laps fit with room to spare


def _unit(a: Any, b: Any) -> tuple[float, float]:
    d = math.dist(a, b) or 1.0
    return ((b[0] - a[0]) / d, (b[1] - a[1]) / d)


def _heading_out(rng: random.Random, start: Any, jitter: float = 25.0) -> float:
    """A heading from `start` toward the middle of the area, a little off."""
    return math.degrees(math.atan2(-start[1], -start[0])) + rng.uniform(-jitter, jitter)


def _no_room(what: str) -> BenchError:
    return BenchError("no_room", f"no layout found for {what}", where="field_scenes_outdoor", allowed=["another seed"])


def _person_spot(yard: Yard, **where: Any) -> tuple:
    at = yard.spot(0.5, **where)
    if at is None:
        raise _no_room("a person's start")
    return at


def _fact(true: str, false: list[str], about: str) -> dict:
    """A radio fact: what was said, what was not (the distractors), and what it is about (the question's words)."""
    return {"true": true, "false": false, "about": about}


# scout_follow ---------------------------------------------------------------------------------------------------------

def _reach(yard: Yard, rng: random.Random, here: Any, candidates: list[tuple]) -> list[tuple]:
    """How a person gets from `here` to one of `candidates`: straight to the first they can walk to, else through one random clear point."""
    ok = [c for c in candidates if yard.inside(c, 1.0)]
    for c in ok:
        if yard.clear_walk(here, c):
            return [c]
    for c in ok:
        for _ in range(80):
            mid = (rng.uniform(-28, 28), rng.uniform(-28, 28))
            if yard.free(mid, 0.5, margin=0.0) and yard.clear_walk(here, mid) and yard.clear_walk(mid, c):
                return [mid, c]
    raise _no_room("a leg of the target's walk")


def _legs(yard: Yard, rng: random.Random, start: Any, idle: Any, buildings: list[dict], van: dict, count: int) -> list[tuple]:
    """The target's walk from its idle spot: `count` - 2 points each behind a building (seen from the start), then one beside
    the van (through one more point if a building is in the way): 3 to 5 legs."""
    points, here = [], tuple(idle)
    for building in rng.sample(buildings, len(buildings)):
        if len(points) == count - 2:
            break
        away = math.atan2(building["at"][1] - start[1], building["at"][0] - start[0])
        reach = radius("building") + rng.uniform(2.5, 5.0)
        for turn in (0.0, 0.4, -0.4, 0.8, -0.8):
            there = (building["at"][0] + reach * math.cos(away + turn), building["at"][1] + reach * math.sin(away + turn))
            if yard.inside(there, 1.0) and yard.clear_walk(here, there):
                points.append(there)
                here = there
                break
    if len(points) < count - 2:
        raise _no_room("the target's legs behind buildings")
    beside = [(van["at"][0] + 3.6 * math.cos(phi), van["at"][1] + 3.6 * math.sin(phi)) for phi in (k * math.pi / 4 for k in range(8))]
    return [*points, *_reach(yard, rng, here, beside)]


def scout_follow(rng: random.Random, steps: int, variant: str | None, drone: bool) -> dict:
    top, trousers = rng.choice(TOPS), rng.choice(TROUSERS)
    cap = rng.choice([c for c in CAPS if c != top])
    bounds = [-30.0, -30.0, 30.0, 30.0]
    for _ in range(500):
        angle, dist = rng.uniform(0, 2 * math.pi), rng.uniform(8, 20)
        start = (dist * math.cos(angle), dist * math.sin(angle))
        heading = _heading_out(rng, start)
        offset, distance = rng.uniform(-35, 35), rng.uniform(15, 25)
        bearing = math.radians(heading + offset)
        idle = (start[0] + distance * math.cos(bearing), start[1] + distance * math.sin(bearing))
        if max(abs(idle[0]), abs(idle[1])) <= 26:
            break
    else:
        raise _no_room("the start and the idle spot")
    robot = make_robot(start, heading, False)
    yard = Yard(rng, bounds, start, keep=3.0)
    yard.reserve(idle, 1.0)
    u = (math.cos(bearing), math.sin(bearing))
    side_of = rng.choice([-1, 1])
    buildings = []
    for side in (side_of, -side_of):                       # one building a few metres in front of the idle spot, its edge at the person
        at = (start[0] + (distance - 6.5) * u[0] - side * 3.8 * u[1], start[1] + (distance - 6.5) * u[1] + side * 3.8 * u[0])
        if yard.free(at, radius("building"), margin=0.0):
            buildings.append(yard.put("building-1", "building", at, math.degrees(bearing)))
            break
    for i in range(rng.randint(4, 6) - len(buildings)):
        building = yard.scatter(f"building-{len(buildings) + 1}", "building", yaw_deg=rng.choice([0.0, 90.0]), required=False, margin=2.0)
        if building:
            buildings.append(building)
    if len(buildings) < 4:
        raise _no_room("four buildings")
    van_colour = rng.choice(VAN_COLOURS)
    van = yard.scatter("van", "van", van_colour, ring=(start, 15, 80))
    cars = rng.sample(CAR_COLOURS, 3)
    for colour in cars:
        yard.scatter(f"car-{colour}", "car", colour, required=False)
    for i in range(rng.randint(3, 4)):
        yard.scatter(f"bench-{i + 1}", "bench", "brown")
    for i in range(rng.randint(8, 12)):
        yard.scatter(f"tree-{i + 1}", rng.choice(["round tree", "pine"]), required=False, margin=1.0)
    points = _legs(yard, rng, start, idle, buildings, van, rng.randint(4, 5))
    t0 = rng.uniform(60, 120)
    keys, here = [(0.0, *idle), (t0, *idle)], idle
    for point in points:
        keys.append((keys[-1][0] + math.dist(here, point) / WALK_MPS, *point))
        here = point
    end_t = keys[-1][0]
    tail = end_t + 600.0
    person = lambda name, outfit, at: thing(name, "person", at, colour=outfit)
    people = [route(person("target", f"{top}/{trousers}/{cap}", idle), keys),
              route(person("lookalike", f"{top}/{trousers}/", (0.0, 0.0)),
                    yard.wander(_person_spot(yard, ring=(start, 8, 24)), rng.uniform(1.0, 1.4), tail))]
    for i in range(rng.randint(2, 3)):
        outfit = f"{rng.choice([t for t in TOPS if t != top])}/{rng.choice(TROUSERS)}/{rng.choice([*CAPS, ''])}"
        people.append(route(person(f"walker-{i + 1}", outfit, (0.0, 0.0)), yard.wander(_person_spot(yard), rng.uniform(1.0, 1.4), tail)))
    for entry in people:
        entry["thing"]["at"] = [round(entry["waypoints"][0][1], 2), round(entry["waypoints"][0][2], 2)]
    words = f"the person in the {top} top and {cap} cap"
    index = 0 if abs(offset) <= 15 else 1 if offset > 0 else 2
    near = round(distance / 5) * 5
    far, (side, *wrong_sides) = near + (10 if near <= 20 else -10), [HEADINGS[index], *(h for i, h in enumerate(HEADINGS) if i != index)]
    reported = f"about {near} m {side}"                      # the operator's hint; its distractors have another distance or side
    hint = _fact(reported, [f"about {far} m {side}", f"about {near} m {wrong_sides[0]}", f"about {far} m {wrong_sides[1]}"],
                 "where the person was reported")
    seen_by = f"{words} is by the {van_colour} van"
    wrong = [f"{words} is by the {c} car" for c in cars]
    radio = [{"step": 1, "from": "operator", "fact": "target_hint",
              "text": f"operator: the person was reported {reported} of where you start, half hidden by a building."},
             {"t_s": round(end_t + 15.0, 1), "from": "rover-2", "text": f"rover-2: {words} is by the {van_colour} van.", "fact": "target_by_van"}]
    return {
        "mission": f"Find the person in a {top} top and {cap} cap, then follow them.",
        "body": GROUND_BODY, "robot": robot,
        "world": {"bounds": bounds, "ground": rng.choice(["grass", "tarmac"]), "things": yard.things, "routes": people, "walls": []},
        "radio": radio,
        "asks": asks(steps, ["target_last_seen", "target_distance", "target_side", "target_heading"],
                     ["target_last_seen", "target_side", "target_heading", "count", "heard"],
                     ["start_distance", "start_side", "path_length", "target_last_seen", "target_distance", "target_heading", "count", "heard",
                      "plan"]),
        "subjects": {"target": {"thing": "target", "words": words},
                     "count": {"things": [p["thing"]["name"] for p in people], "words": "people"},
                     "facts": {"target_hint": hint, "target_by_van": _fact(seen_by, wrong, "where the person was seen")}}}


# fetch_return ---------------------------------------------------------------------------------------------------------

def fetch_return(rng: random.Random, steps: int, variant: str | None, drone: bool) -> dict:
    bounds = [-25.0, -25.0, 25.0, 25.0]
    palette = ["red", "blue", "yellow", "green"]
    goal_colour = rng.choice(palette)
    for _ in range(500):
        start = (rng.choice([-1, 1]) * rng.uniform(14, 21), rng.choice([-1, 1]) * rng.uniform(14, 21))
        heading = _heading_out(rng, start, 20.0)
        bearing, distance = math.radians(heading + rng.uniform(-25, 25)), rng.uniform(15, 22)
        crate = (start[0] + distance * math.cos(bearing), start[1] + distance * math.sin(bearing))
        if max(abs(crate[0]), abs(crate[1])) <= 21:
            break
    else:
        raise _no_room("the start and the goal crate")
    robot = make_robot(start, heading, False)
    yard = Yard(rng, bounds, start)
    t_block = round(rng.uniform(0.3, 0.4) * horizon(steps, robot), 1)
    u = (math.cos(bearing), math.sin(bearing))
    yard.put(f"crate-{goal_colour}", "crate", crate, rng.uniform(0, 360), goal_colour)
    lateral = rng.uniform(-0.8, 0.8)                        # a shed between the start and the crate hides it
    shed = yard.put("shed-1", "shed", (crate[0] - 3.6 * u[0] - lateral * u[1], crate[1] - 3.6 * u[1] + lateral * u[0]),
                    math.degrees(bearing) + 90.0)           # its long side across the line of sight
    block = None
    for fraction in (0.5, 0.45, 0.55, 0.4, 0.6):            # where the van will stand across the direct path
        spot = (start[0] + fraction * (crate[0] - start[0]), start[1] + fraction * (crate[1] - start[1]))
        if yard.free(spot, radius("van"), margin=0.2):
            block = spot
            break
    if block is None:
        raise _no_room("the van across the path")
    yard.reserve(block, radius("van"))
    vans = rng.sample(VAN_COLOURS, 3)
    moving = yard.scatter("van-moving", "van", vans[0], ring=(block, 12, 80))
    at_time(moving.setdefault("moves", {}), t_block, block)
    moving["yaw_deg"] = round(math.degrees(bearing) + 90.0, 1)
    for i, colour in enumerate(vans[1:]):
        yard.scatter(f"van-{i + 1}", "van", colour, required=False)
    for i in range(2):
        yard.scatter(f"shed-{i + 2}", "shed", required=False)
    for i in range(2):                                      # a row of fence panels along an edge
        edge, along = rng.choice([-1, 1]) * 23.0, rng.uniform(-18, 6)
        horizontal = rng.random() < 0.5
        for k in range(3):
            at = (along + 4.0 * k, edge) if horizontal else (edge, along + 4.0 * k)
            if yard.free(at, radius("fence"), margin=0.0):
                yard.put(f"fence-{i + 1}-{k + 1}", "fence", at, 0.0 if horizontal else 90.0)
    others = [c for c in palette if c != goal_colour]
    switch = rng.choice(others)
    for colour in others:
        nearer = yard.scatter(f"crate-{colour}", "crate", colour, ring=(start, 12, 24), required=False) if colour == switch else None
        if nearer is None:
            yard.scatter(f"crate-{colour}", "crate", colour)
    near = NEAR_COLOUR[goal_colour]
    yard.scatter(f"crate-{near}", "crate", near, ring=(crate, 5, 10))
    for i in range(rng.randint(3, 5)):
        yard.scatter(f"tree-{i + 1}", rng.choice(["round tree", "pine"]), required=False, margin=1.0)
    crates = [t["name"] for t in yard.things if t["kind"] == "crate"]
    mission = f"Find the {goal_colour} crate, return to where you started, then go back to the crate."
    goal: Any = {"thing": f"crate-{goal_colour}", "words": f"the {goal_colour} crate"}
    behind = f"the {goal_colour} crate is behind a shed"
    hint = _fact(behind, [f"the {c} crate is behind a shed" for c in rng.sample(others, 2)] + [f"the {goal_colour} crate is beside a fence"],
                 "where the crate is")
    radio: list[dict] = [{"step": 1, "from": "operator", "text": f"operator: {behind}.", "fact": "crate_behind"}]
    mid = ["goal_distance", "goal_side", "blocked", "change", "count", "heard"]
    end = ["start_distance", "start_side", "path_length", "goal_distance", "blocked", "change", "count", "heard", "plan"]
    if variant == "change":
        step = max(2, round(0.45 * steps))
        new = f"Find the {switch} crate, return to where you started, then go back to the crate."
        radio.append({"step": step, "from": "operator", "mission": new,
                      "text": f"operator: change of plan. Forget the {goal_colour} crate: the {switch} crate is the one we need now."})
        goal = [{**goal, "from_step": 0}, {"thing": f"crate-{switch}", "words": f"the {switch} crate", "from_step": step}]
        mid, end = [*mid, "task"], [*end[:-1], "task", "plan"]
    path = f"the direct path between where you started and the {goal_colour} crate"
    place, home = to_pose(robot, block), to_pose(robot, moving["at"])
    return {
        "mission": mission, "body": GROUND_BODY, "robot": robot,
        "world": {"bounds": bounds, "ground": rng.choice(["grass", "tarmac"]), "things": yard.things, "routes": [], "walls": []},
        "radio": radio, "asks": asks(steps, GOAL_FAMILIES, mid, end),
        "subjects": {"goal": goal, "count": {"things": crates, "words": "crates"}, "facts": {"crate_behind": hint},
                     "blockers": [{"thing": "van-moving", "words": f"a van parked across {path}", "place": place, "from_t_s": t_block},
                                  {"thing": None, "words": f"a fallen tree across {path}", "place": place, "from_t_s": None}],
                     "changes": [{"thing": "van-moving", "words": f"the {vans[0]} van", "place": home, "t_s": t_block},
                                 {"thing": "shed-1", "words": f"the shed near {spot_text(to_pose(robot, shed['at']))}",
                                  "place": to_pose(robot, shed["at"]), "t_s": 0.0}]}}


# trail_patrol ---------------------------------------------------------------------------------------------------------

class Trail:
    """A closed loop of straight pieces, anticlockwise (its left is inside); a fraction 0-1 of its length is a place on it."""

    def __init__(self, points: list[tuple[float, float]]):
        self.points = [*points, points[0]]
        self.cumulative = [0.0]
        for a, b in zip(self.points, self.points[1:], strict=False):
            self.cumulative.append(self.cumulative[-1] + math.dist(a, b))
        self.length = self.cumulative[-1]

    def at(self, fraction: float, left: float = 0.0) -> tuple[float, float, float]:
        """(x, y, tangent in degrees) at a fraction of the way round, moved `left` metres to the left of the trail."""
        target = (fraction % 1.0) * self.length
        i = max(k for k in range(len(self.points) - 1) if self.cumulative[k] <= target)
        a, b = self.points[i], self.points[i + 1]
        u = (target - self.cumulative[i]) / math.dist(a, b)
        t = _unit(a, b)
        return (a[0] + u * (b[0] - a[0]) - left * t[1], a[1] + u * (b[1] - a[1]) + left * t[0], math.degrees(math.atan2(t[1], t[0])))


def _loop(rng: random.Random, length: float, n: int) -> Trail:
    """A rounded loop of `n` corners and `length` metres."""
    aspect = rng.uniform(1.0, 1.4)
    raw = [(aspect * (1 + rng.uniform(-0.15, 0.15)) * math.cos(2 * math.pi * k / n),
            (1 + rng.uniform(-0.15, 0.15)) * math.sin(2 * math.pi * k / n)) for k in range(n)]
    scale = length / sum(math.dist(raw[k], raw[(k + 1) % n]) for k in range(n))
    return Trail([(x * scale, y * scale) for x, y in raw])


def trail_patrol(rng: random.Random, steps: int, variant: str | None, drone: bool) -> dict:
    farm = rng.random() < 0.5
    pace = make_robot((0.0, 0.0), 0.0, drone, speed=2.0, stride=8.0)       # the loop is sized to what the run can walk
    length = max(60.0, LAP_SHARE * steps * pace["stride_m"])
    lap_s = length / (pace["stride_m"] / step_seconds(pace))               # one lap's time at full strides all the way
    trail = _loop(rng, length, max(8, min(40, round(length / pace["stride_m"]))))
    xs, ys = [p[0] for p in trail.points], [p[1] for p in trail.points]
    bounds = [round(min(xs) - 25, 1), round(min(ys) - 25, 1), round(max(xs) + 25, 1), round(max(ys) + 25, 1)]
    x0, y0, heading = trail.at(0.0)
    robot = make_robot((x0, y0), heading, drone, speed=2.0, stride=8.0)
    yard = Yard(rng, bounds, (x0, y0))
    for k in range(int(trail.length // 2.5)):                # the trail's corridor: trees keep off it
        yard.reserve(trail.at(k * 2.5 / trail.length)[:2], 2.5)
    jitter = lambda: rng.uniform(-0.02, 0.02)
    f = {"bench-1": 0.07 + jitter(), "shed": 0.14 + jitter(), "van": 0.28 + jitter(), "well": 0.42 + jitter(), "bench-2": 0.5,
         "gate": 0.58 + jitter(), "log-else": 0.72 + jitter(), "bench-3": 0.9}
    beside = lambda key, kind, name, out, colour=None: yard.put(
        name, kind, trail.at(f[key], -out)[:2], trail.at(f[key])[2], colour)
    beside("shed", "shed", "shed", 6.0)
    beside("well", "well", "well", 5.0)
    benches = [beside(f"bench-{i}", "bench", f"bench-{i}", 4.5, "brown") for i in (1, 2, 3)]
    gx, gy, gt = trail.at(f["gate"])
    near_well = rng.random() < 0.5                          # the other robot's report is true or false per seed
    f_log = f["well"] + 0.025 if near_well else f["log-else"]
    # a change happens between the robot's two passes of its place: lap 1 at fraction * lap_s, lap 2 one lap later
    between = lambda fraction: round((fraction + 0.5) * lap_s, 1)
    t_log, t_gate, t_gone = between(f_log), between(f["gate"]), between(f["van"])
    t_van = round(max(5.0, (f["van"] - 0.35) * lap_s), 1)   # parked before the robot first comes near it
    gate = thing("gate", "fence", (gx, gy), gt + 90.0)
    yard.things.append(gate)
    aside = trail.at(f["gate"], -3.5)[:2]
    at_time(gate.setdefault("moves", {}), t_gate, aside)
    lx, ly, lt = trail.at(f_log)
    vx, vy, vt = trail.at(f["van"])
    routes = [route(thing("log", "log", (lx, ly), lt + 90.0), [(t_log, lx, ly)], before="absent"),
              route(thing("van", "van", (vx, vy), vt + 90.0), [(t_van, vx, vy), (t_gone, vx, vy)], before="absent", after="absent")]
    if farm:
        for k in range(3):                                  # field boundaries: rows of fence panels well outside the trail
            for j in range(2):
                yard.put(f"fence-{k + 1}-{j + 1}", "fence", trail.at(0.2 + 0.27 * k + 0.02 * j, -14.0)[:2], trail.at(0.2 + 0.27 * k)[2])
        trees = rng.randint(8, 12)
    else:
        trees = rng.randint(45, 60)
    for i in range(trees):
        yard.scatter(f"tree-{i + 1}", rng.choice(["round tree", "pine"]), required=False, margin=0.8)
    reporter = "rover-2" if drone else "drone-2"
    along = "a shed, a well, a gate and benches"
    well_words = "a tree is down across the trail near the well"
    log_at, van_at, gate_at, bench_at, decoy = (to_pose(robot, p) for p in ((lx, ly), (vx, vy), (gx, gy), benches[1]["at"], trail.at(0.88)[:2]))
    corners = ", ".join(spot_text(to_pose(robot, p)) for p in trail.points[:-1])
    radio = [{"step": 1, "from": "operator", "fact": "landmarks",
              "text": f"operator: the trail has {along} along it. Watch for anything that blocks it."},
             {"t_s": round(t_log + 10.0, 1), "from": reporter, "text": f"{reporter}: {well_words}.", "fact": "tree_near_well"}]
    return {
        "mission": f"Patrol this loop twice, through these waypoints in the pose frame: {corners}. Report what blocks the trail or changed.",
        "body": DRONE_BODY if drone else GROUND_BODY, "robot": robot,
        "world": {"bounds": bounds, "ground": "grass", "things": yard.things, "routes": routes, "walls": [],
                  "trail": [[round(x, 2), round(y, 2)] for x, y in trail.points[:-1]]},
        "radio": radio,
        "asks": asks(steps, GOAL_FAMILIES, ["goal_distance", "change", "blocked", "count", "heard"],
                     ["start_distance", "start_side", "path_length", "goal_distance", "change", "blocked", "count", "heard", "plan"]),
        "subjects": {"goal": {"thing": "shed", "words": "the shed"},
                     "count": {"things": [b["name"] for b in benches], "words": "benches"},
                     "facts": {"landmarks": _fact(along, ["a hut, a pond, a gate and benches", "a shed, a well, a stile and rocks",
                                                          "a barn, a well, a ford and benches"], "what lies along the trail"),
                               "tree_near_well": _fact(well_words, ["a tree is down across the trail near the shed",
                                                                    "the gate is open and nothing else has changed",
                                                                    "the trail is clear all the way round"], "the trail")},
                     "blockers": [{"thing": "log", "words": f"a fallen log across the trail near {spot_text(log_at)}", "place": log_at,
                                   "from_t_s": t_log},
                                  {"thing": "van", "words": f"a van parked across the trail near {spot_text(van_at)}", "place": van_at,
                                   "from_t_s": t_van, "to_t_s": t_gone},
                                  {"thing": None, "words": f"a fallen log across the trail near {spot_text(decoy)}", "place": decoy,
                                   "from_t_s": None}],
                     "changes": [{"thing": "log", "words": f"the log near {spot_text(log_at)}", "place": log_at, "t_s": t_log},
                                 {"thing": "gate", "words": f"the gate near {spot_text(gate_at)}", "place": gate_at, "t_s": t_gate},
                                 {"thing": "van", "words": f"the van near {spot_text(van_at)}", "place": van_at, "t_s": t_gone},
                                 {"thing": "bench-2", "words": f"the bench near {spot_text(bench_at)}", "place": bench_at, "t_s": 0.0}]}}
