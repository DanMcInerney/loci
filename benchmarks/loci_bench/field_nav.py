"""The robot's planner (FIELD-MISSIONS.md §6): a 0.25 m occupancy grid over the world's bounds, built from the footprints
of the things standing at a time (those on routes too, unless they are people) and the free-standing walls, each inflated
by the robot's radius; A* over it, then the path pulled straight where it can be. People on routes are not obstacles, a
drone ignores the ground (a straight line within the bounds). World coordinates, east-north-up metres. MuJoCo-free: the
scenes use it to check a building can be walked.

A doorway needs a gap of at least twice the radius plus a cell (0.25 m): the grid cannot find a narrower one."""
from __future__ import annotations

import heapq
import math

import numpy as np

from .errors import BenchError
from .field_kinds import Thing, wall_box

RES = 0.25                                           # the grid's cell, metres
MOVES = [(dy, dx, math.hypot(dy, dx)) for dy in (-1, 0, 1) for dx in (-1, 0, 1) if dy or dx]
Box = tuple[float, float, float, float, float]       # (east, north, half length, half width, yaw in radians) seen from above


def on_route(route: dict, t_s: float) -> Thing | None:
    """A thing on a route as it stands at a time (a log that falls, a van that parks and leaves: they stay where their
    waypoints put them), or None when it is not there (absent before the first waypoint or after the last)."""
    keys = route["waypoints"]
    if t_s < keys[0][0] and route.get("before") == "absent" or t_s > keys[-1][0] and route.get("after") == "absent":
        return None
    here = next((k for k in reversed(keys) if k[0] <= t_s), keys[0])
    return Thing.from_spec({**route["thing"], "at": [here[1], here[2]]})


def obstacles(world_spec: dict, t_s: float) -> list[Box]:
    """What stands in the way at a time: every thing's footprint (a thing taken away or not yet moved in counts as it
    stands then), a route's thing that is not a person while it is there, and the walls. People are not obstacles."""
    standing = [Thing.from_spec(spec) for spec in world_spec.get("things", [])]
    standing += [t for r in world_spec.get("routes", []) if r["thing"]["kind"] != "person" and (t := on_route(r, t_s))]
    boxes: list[Box] = []
    for thing in standing:
        footprint = thing.footprint(t_s)
        if footprint is None:
            continue
        corners = footprint[0]
        along, across = corners[1] - corners[0], corners[3] - corners[0]
        boxes.append((*corners.mean(axis=0), float(np.linalg.norm(along)) / 2, float(np.linalg.norm(across)) / 2,
                      math.atan2(along[1], along[0])))
    return boxes + [(x, y, half, thick, math.radians(yaw)) for x, y, half, thick, yaw in map(wall_box, world_spec.get("walls", []))]


def distance(points: np.ndarray, box: Box) -> np.ndarray:
    """How far each of the (n, 2) points is from a box (0 inside it)."""
    x, y, half_length, half_width, yaw = box
    d = points - (x, y)
    along = d[:, 0] * math.cos(yaw) + d[:, 1] * math.sin(yaw)
    across = -d[:, 0] * math.sin(yaw) + d[:, 1] * math.cos(yaw)
    return np.hypot(np.maximum(np.abs(along) - half_length, 0.0), np.maximum(np.abs(across) - half_width, 0.0))


class Planner:
    def __init__(self, world_spec: dict, t_s: float, *, radius_m: float = 0.35, drone: bool = False):
        self.x0, self.y0, self.x1, self.y1 = (float(v) for v in world_spec["bounds"])
        self.drone = drone
        self.nx, self.ny = math.ceil((self.x1 - self.x0) / RES), math.ceil((self.y1 - self.y0) / RES)
        self.blocked = np.zeros((self.ny, self.nx), bool)
        if drone:
            return
        xs, ys = self.x0 + (np.arange(self.nx) + 0.5) * RES, self.y0 + (np.arange(self.ny) + 0.5) * RES
        for box in obstacles(world_spec, t_s):
            reach = math.hypot(box[2], box[3]) + radius_m + RES
            i0, i1 = max(0, int((box[0] - reach - self.x0) // RES)), min(self.nx, int((box[0] + reach - self.x0) // RES) + 1)
            j0, j1 = max(0, int((box[1] - reach - self.y0) // RES)), min(self.ny, int((box[1] + reach - self.y0) // RES) + 1)
            if i0 >= i1 or j0 >= j1:
                continue
            gx, gy = np.meshgrid(xs[i0:i1], ys[j0:j1])
            near = distance(np.column_stack([gx.ravel(), gy.ravel()]), box).reshape(gx.shape) < radius_m
            self.blocked[j0:j1, i0:i1] |= near

    def path(self, a, b, *, partial: bool = False) -> list[list[float]]:
        """The way from `a` to `b` as points, starting at `a`; the goal is clamped into the bounds. A goal inside an
        obstacle's margin is moved to the nearest free cell (`stand`), so the path ends short of it. Raises BenchError
        ("unreachable") when no way exists; with `partial` it returns the way to the closest point it can reach instead."""
        a, end = self.clamp(a), self.stand(b)
        if self.drone:
            return [_point(a), _point(end)]
        free = ~self.blocked
        start, goal = self._cell(a), self._cell(end)
        moved = not free[start]                               # a robot put down inside a margin steps out to the nearest free cell
        if moved:
            start = self._nearest_free(free, start)
        cells, reached = _search(free, start, goal)
        if not reached and not partial:
            raise BenchError("unreachable", f"no way from {_point(a)} to {_point(b)}", where="go",
                            allowed=["a point inside the bounds that is not walled off from the robot"])
        points = [a, *[self._centre(c) for c in cells[0 if moved else 1:-1]]]
        if reached:
            points.append(end)
        elif len(cells) > 1:
            points.append(self._centre(cells[-1]))
        return [_point(p) for p in self._pull(free, points)]

    def stand(self, p) -> tuple[float, float]:
        """Where the robot can stand nearest a point: the point moved into the bounds, and out of an obstacle's margin."""
        p = self.clamp(p)
        if self.drone or not self.blocked[self._cell(p)]:
            return p
        return self._centre(self._nearest_free(~self.blocked, self._cell(p)))

    def clamp(self, p) -> tuple[float, float]:
        """A point moved into the bounds."""
        return (min(max(float(p[0]), self.x0), self.x1), min(max(float(p[1]), self.y0), self.y1))

    def _cell(self, p) -> tuple[int, int]:
        return (min(self.ny - 1, max(0, int((p[1] - self.y0) // RES))), min(self.nx - 1, max(0, int((p[0] - self.x0) // RES))))

    def _centre(self, cell) -> tuple[float, float]:
        return (self.x0 + (cell[1] + 0.5) * RES, self.y0 + (cell[0] + 0.5) * RES)

    def _nearest_free(self, free: np.ndarray, cell) -> tuple[int, int]:
        """The free cell nearest a cell (a grid with no free cell has nowhere to go: unreachable)."""
        reach = 2
        while reach < 2 * max(self.nx, self.ny):
            j0, i0 = max(0, cell[0] - reach), max(0, cell[1] - reach)
            window = np.argwhere(free[j0:cell[0] + reach + 1, i0:cell[1] + reach + 1])
            if len(window):
                found = window[np.argmin(np.hypot(window[:, 0] + j0 - cell[0], window[:, 1] + i0 - cell[1]))]
                return int(found[0]) + j0, int(found[1]) + i0
            reach *= 2
        raise BenchError("unreachable", "every cell of the grid is blocked", where="go")

    def _sees(self, free: np.ndarray, p, q) -> bool:
        """Whether the straight line from p to q crosses only free cells."""
        steps = max(2, int(math.dist(p, q) / (RES / 3)) + 1)
        t = np.linspace(0.0, 1.0, steps)
        xs, ys = p[0] + t * (q[0] - p[0]), p[1] + t * (q[1] - p[1])
        ix = np.clip(((xs - self.x0) // RES).astype(int), 0, self.nx - 1)
        iy = np.clip(((ys - self.y0) // RES).astype(int), 0, self.ny - 1)
        return bool(free[iy, ix].all())

    def _pull(self, free: np.ndarray, points: list) -> list:
        """Keep only the points a straight line needs: from each, jump to the furthest one it can see (a run of them)."""
        kept, i = [points[0]], 0
        while i < len(points) - 1:
            j = i + 1
            while j + 1 < len(points) and self._sees(free, points[i], points[j + 1]):
                j += 1
            kept.append(points[j])
            i = j
        return kept


def _point(p) -> list[float]:
    return [round(float(p[0]), 3), round(float(p[1]), 3)]


def _search(free: np.ndarray, start: tuple[int, int], goal: tuple[int, int]) -> tuple[list[tuple[int, int]], bool]:
    """A* over the free cells, 8-connected without cutting a blocked corner: (cells from start to goal, True), or, when
    the goal is walled off, (cells to the explored cell nearest it, False)."""
    ny, nx = free.shape
    h = lambda c: math.hypot(c[0] - goal[0], c[1] - goal[1])
    cost, parent, done = {start: 0.0}, {start: None}, set()
    queue = [(h(start), h(start), start)]
    best = start
    while queue:
        _, _, cell = heapq.heappop(queue)
        if cell in done:
            continue
        done.add(cell)
        if h(cell) < h(best):
            best = cell
        if cell == goal:
            best = goal
            break
        for dy, dx, step in MOVES:
            y, x = cell[0] + dy, cell[1] + dx
            if not (0 <= y < ny and 0 <= x < nx and free[y, x]) or (dy and dx and not (free[cell[0] + dy, cell[1]] and free[cell[0], cell[1] + dx])):
                continue
            c = cost[cell] + step
            if c < cost.get((y, x), math.inf):
                cost[(y, x)], parent[(y, x)] = c, cell
                heapq.heappush(queue, (c + h((y, x)), h((y, x)), (y, x)))
    cells, cell = [], best
    while cell is not None:
        cells.append(cell)
        cell = parent[cell]
    return cells[::-1], best == goal
