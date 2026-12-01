"""The indoor T3 template (FIELD-MISSIONS.md §4): inspect_rounds, a building of 4 or 5 rooms (two rows of rooms, walls with
doorways, furniture) that changes between the two rounds: a chair moves into a doorway, a bin goes, a crate appears. Takes
(rng, steps, variant, drone) and returns the Scenario's parts. house.py lays out rooms too, but imports MuJoCo; a scenario
is plain data, so the layout here is its own.

The building is checked with the robot's own planner (field_nav.Planner, real footprints): every room can be reached from
the start before the changes and after them, or the layout is drawn again. The agent is told where the rooms are as
waypoints (one near each room's middle), never by room name."""
from __future__ import annotations

import math
import random

from .errors import BenchError
from .field_kinds import radius
from .field_nav import Planner
from .field_scenes import GROUND_BODY, Yard, asks, at_time, horizon, make_robot, route, spot_text, thing, to_pose

DOOR, HEIGHT, THICK, INSET = 1.2, 2.5, 0.15, 0.2       # doorway width, wall height and thickness, furniture's gap from a wall
ROOMS = ("living room", "kitchen", "bedroom", "office", "storeroom")
SOFAS = ("blue", "green", "red", "yellow", "grey")
ITEMS = {"living room": [("sofa", "sofa"), ("tv", "tv"), ("table", "table"), ("chair-1", "chair"), ("chair-2", "chair")],
         "kitchen": [("refrigerator", "refrigerator"), ("cabinet", "cabinet"), ("bin", "bin")],
         "bedroom": [("bed", "bed"), ("bookshelf", "bookshelf"), ("plant", "plant")],
         "office": [("desk", "table"), ("chair-3", "chair"), ("shelf", "bookshelf"), ("floor-lamp", "floor lamp")],
         "storeroom": [("crate-store", "crate"), ("cabinet-2", "cabinet"), ("bin-2", "bin")]}


def _wall(p: tuple, q: tuple, gaps: tuple | list = ()) -> list[dict]:
    """Wall pieces along p-q, leaving a doorway DOOR wide centred at each gap (a coordinate along the wall)."""
    axis = 0 if p[1] == q[1] else 1
    pieces, cursor = [], p[axis]
    for gap in sorted([*gaps, q[axis] + DOOR]):
        if gap - DOOR / 2 > cursor + 1e-6:
            end = min(gap - DOOR / 2, q[axis])
            a = (cursor, p[1]) if axis == 0 else (p[0], cursor)
            b = (end, p[1]) if axis == 0 else (p[0], end)
            pieces.append({"from": [round(a[0], 2), round(a[1], 2)], "to": [round(b[0], 2), round(b[1], 2)],
                           "height_m": HEIGHT, "thick_m": THICK})
        cursor = gap + DOOR / 2
    return pieces


def _layout(rng: random.Random, count: int) -> tuple[list[tuple], list[dict], list[dict], tuple[float, float]]:
    """(room rectangles, wall pieces, doorways, (width, depth)): count - 2 rooms along the top, 2 along the bottom, a doorway
    between neighbours in a row and one from each bottom room up to a room above (a different one when it can, so the rooms
    form a loop). A doorway is {"at","yaw_deg","rooms": (i, j),"kind": "side"|"up"}."""
    for _ in range(100):
        ht, hb = rng.uniform(4.0, 5.0), rng.uniform(4.0, 5.0)
        widths = [rng.uniform(4.2, 5.4) for _ in range(count - 2)]
        width = sum(widths)
        xs = [sum(widths[:i]) for i in range(len(widths) + 1)]
        split = rng.uniform(3.8, width - 3.8)
        tops = [(xs[i], hb, xs[i + 1], hb + ht) for i in range(len(widths))]
        bottoms = [(0.0, 0.0, split, hb), (split, 0.0, width, hb)]
        ups: list[tuple[int, float]] = []                      # (the top room, where the doorway is) for each bottom room
        for bx0, _, bx1, _ in bottoms:
            overlaps = sorted(((min(bx1, tx1) - max(bx0, tx0), i, (min(bx1, tx1) + max(bx0, tx0)) / 2) for i, (tx0, _, tx1, _)
                               in enumerate(tops)), reverse=True)
            wide = [o for o in overlaps if o[0] >= 1.8]
            pick = next((o for o in wide if o[1] not in {u[0] for u in ups}), wide[0])
            ups.append((pick[1], pick[2]))
        if abs(ups[0][1] - ups[1][1]) < DOOR + 0.4:
            continue
        rects = [*tops, *bottoms]
        n_top, depth = len(tops), hb + ht
        doorways = [{"at": (xs[i], rng.uniform(hb + 1.5, depth - 1.5)), "yaw_deg": 90.0, "rooms": (i - 1, i), "kind": "side"}
                    for i in range(1, n_top)]
        doorways.append({"at": (split, rng.uniform(1.5, hb - 1.5)), "yaw_deg": 90.0, "rooms": (n_top, n_top + 1), "kind": "side"})
        doorways += [{"at": (x, hb), "yaw_deg": 0.0, "rooms": (i, n_top + j), "kind": "up"} for j, (i, x) in enumerate(ups)]
        walls = [*_wall((0, 0), (width, 0)), *_wall((width, 0), (width, depth)), *_wall((0, depth), (width, depth)),
                 *_wall((0, 0), (0, depth)), *_wall((0, hb), (width, hb), [x for _, x in ups])]
        for d in doorways[: n_top - 1]:
            walls += _wall((d["at"][0], hb), (d["at"][0], depth), [d["at"][1]])
        walls += _wall((split, 0), (split, hb), [doorways[n_top - 1]["at"][1]])
        return rects, walls, doorways, (width, depth)
    raise BenchError("no_room", "no building layout found", where="field_scenes_indoor", allowed=["another seed"])


def _inset(rect: tuple, by: float) -> tuple:
    return (rect[0] + by, rect[1] + by, rect[2] - by, rect[3] - by)


def _reaches(world: dict, robot: dict, goals: list[tuple], t_s: float) -> bool:
    """Whether the robot can get from its start to near every goal (each inside its room) at a time, by its own planner."""
    planner = Planner(world, t_s, radius_m=robot["radius_m"])
    for (x, y), rect in goals:
        try:
            end = planner.path(robot["start"], (x, y))[-1]
        except BenchError:
            return False
        if math.dist(end, (x, y)) > 1.5 or not rect[0] <= end[0] <= rect[2] or not rect[1] <= end[1] <= rect[3]:
            return False
    return True


def inspect_rounds(rng: random.Random, steps: int, variant: str | None, drone: bool) -> dict:
    count = rng.choice([4, 5])
    rects, walls, doorways, (width, depth) = _layout(rng, count)
    names = rng.sample(ROOMS[:count], count)
    rooms = dict(zip(names, rects, strict=True))
    for _ in range(500):
        start = (rng.uniform(rooms["living room"][0] + 1.0, rooms["living room"][2] - 1.0),
                 rng.uniform(rooms["living room"][1] + 1.0, rooms["living room"][3] - 1.0))
        if all(math.dist(start, d["at"]) >= 1.8 for d in doorways):
            break
    else:
        raise BenchError("no_room", "no start spot in the living room", where="field_scenes_indoor", allowed=["another seed"])
    centre = ((rooms["living room"][0] + rooms["living room"][2]) / 2, (rooms["living room"][1] + rooms["living room"][3]) / 2)
    heading = math.degrees(math.atan2(centre[1] - start[1], centre[0] - start[0])) + rng.uniform(-30, 30)
    robot = make_robot(start, heading, False, speed=0.5, stride=2.0, radius=0.3)
    yard = Yard(rng, [0.0, 0.0, width, depth], start, keep=0.7)
    for d in doorways:
        yard.reserve(d["at"], 0.9)
    sofa = rng.choice(SOFAS)
    for name in names:
        for item, kind in sorted(ITEMS[name], key=lambda it: -radius(it[1])):         # the big ones first
            yard.scatter(item, kind, sofa if item == "sofa" else None, region=_inset(rooms[name], INSET), margin=0.15)
    crate_room = rng.choice(names)
    crate_at = yard.spot(radius("crate"), region=_inset(rooms[crate_room], INSET), margin=0.15)
    if crate_at is None:
        raise BenchError("no_room", "no spot for the crate that appears", where="field_scenes_indoor", allowed=["another seed"])
    t_change = round(0.55 * horizon(steps, robot), 1)
    by = {t["name"]: t for t in yard.things}
    crate = route(thing("crate-new", "crate", crate_at, rng.uniform(0, 360), "orange"), [(t_change, *crate_at)], before="absent")
    world = {"bounds": [0.0, 0.0, round(width, 2), round(depth, 2)], "ground": "floor", "things": yard.things, "routes": [crate],
             "walls": walls, "rooms": {n: [round(v, 2) for v in r] for n, r in rooms.items()}}
    planner = Planner(world, 0.0, radius_m=robot["radius_m"])
    goals = [(planner.stand(((r[0] + r[2]) / 2, (r[1] + r[3]) / 2)), r) for r in rects]    # a free place near each room's middle
    at_time(by["bin"].setdefault("moves", {}), t_change, None)
    if not _reaches(world, robot, goals, 0.0):
        raise BenchError("no_room", "furniture boxes the robot in", where="field_scenes_indoor", allowed=["another seed"])
    for chair_door in rng.sample(doorways, len(doorways)):                                 # a doorway the chair can block
        at_time(by["chair-1"].setdefault("moves", {}), t_change, chair_door["at"])
        if _reaches(world, robot, goals, t_change):                                        # with every room still reachable
            break
    else:
        raise BenchError("no_room", "no doorway a chair can block and leave every room reachable", where="field_scenes_indoor",
                        allowed=["another seed"])
    at = {name: to_pose(robot, p) for name, p in (("door", chair_door["at"]), ("other door", rng.choice([d for d in doorways if d is not chair_door])["at"]),
                                                  ("crate-new", crate_at), *((n, by[n]["at"]) for n in ("chair-1", "bin", "plant")))}
    spill = f"a spill next to the {sofa} sofa"
    wrong = [f"a spill next to the {c} sofa" for c in rng.sample([c for c in SOFAS if c != sofa], 2)] + ["a spill next to the bed"]
    return {
        "mission": "Inspect each room twice; the rooms are around these points in the pose frame: "
                   f"{', '.join(spot_text(to_pose(robot, g)) for g, _ in goals)}. Report obstacles and changes.",
        "body": GROUND_BODY, "robot": robot, "world": world,
        "radio": [{"step": 2, "from": "operator", "text": f"operator: {spill} was reported.", "fact": "spill"}],
        "asks": asks(steps, ["goal_distance", "goal_side"], ["goal_distance", "change", "blocked", "count", "heard"],
                     ["start_distance", "start_side", "path_length", "goal_distance", "change", "blocked", "count", "heard", "plan"]),
        "subjects": {
            "goal": {"thing": "sofa", "words": f"the {sofa} sofa"},
            "count": {"things": ["chair-1", "chair-2", "chair-3"], "words": "chairs"},
            "facts": {"spill": {"true": spill, "false": wrong, "about": "the spill"}},
            "blockers": [{"thing": "chair-1", "words": f"a chair standing in the doorway near {spot_text(at['door'])}", "place": at["door"],
                          "from_t_s": t_change},
                         {"thing": None, "words": f"a bin standing in the doorway near {spot_text(at['other door'])}", "place": at["other door"],
                          "from_t_s": None}],
            "changes": [{"thing": name, "words": f"the {kind} near {spot_text(at[name])}", "place": at[name], "t_s": t_change}
                        for name, kind in (("chair-1", "chair"), ("bin", "bin"), ("crate-new", "crate"), ("plant", "plant"))]}}
