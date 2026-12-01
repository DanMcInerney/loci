"""The mental map at one time as JSON (LEDGER-AND-MENTAL-MAP.md §2.5, §5): what `loci explore` draws.

`scene(beliefs)` is a plain function of derived beliefs, never stored: things as boxes with their doubt, the robot's track, every look with
its sensors' poses, the free corridors of the latest look, and which ground any look's cones held. `beliefs.now` is the world time of the
map (`as_of`), and beliefs derived at an earlier `known_at` give the map as the agent then believed it. Times are ISO 8601 UTC to the
millisecond, positions metres in `map` (a thing or a look in another frame is listed with its own `frame` and not drawn), angles degrees
(LEDGER-AND-MENTAL-MAP.md §2.1), `null` where a value is unknown, and no number is NaN or Infinity.

The coverage grid has one bit per cell, row-major from `origin` (row j holds y = origin.y + (j + 0.5) * cell_m, column i holds x =
origin.x + (i + 0.5) * cell_m): cell n is bit n % 8 of byte n // 8, least significant bit first, base64. A cell is set when a cone of a
look at or before `as_of` holds its centre at z = 0 or at the sensor's height. A cone says a place was in a camera's view, never that it
was seen. The cells are coarsened (never past 256 by 256) so a place with thousands of looks stays quick."""
from __future__ import annotations

import base64
import math
from datetime import UTC, datetime

from .claims import MAP
from .derive import Beliefs
from .geometry import reaches
from .looks import Look, View, faces
from .placement import R95
from .replies import num

TRACK_MAX = LOOKS_MAX = 2_000     # poses and looks a scene carries, thinned evenly with the first and the latest kept
CELLS_MAX = 256                   # columns and rows of the coverage grid at most
COVERAGE_TESTS = 1_000_000          # cone tests a coverage grid may cost; the cells grow until the views fit
GRIDS_M = (0.1, 1.0, 10.0)        # the ground grid's spacing: the smallest that draws at most GRID_LINES lines across
GRID_LINES = 100
PAD_M = 1.0                       # room around everything drawn
MIN_SPAN_M = 4.0                  # a scene is at least this wide and deep, so one thing on its own still has a floor
BOX_Z_M = 2.0                     # height the bounds keep above the ground when nothing is taller


def iso_ms(t: float) -> str:
    """A time as ISO 8601 UTC to the millisecond, never before `t` (so asking `as_of` with a look's own stamp includes the look)."""
    ms = math.ceil(round(t * 1000.0, 3))
    return datetime.fromtimestamp(ms // 1000, UTC).strftime("%Y-%m-%dT%H:%M:%S") + f".{ms % 1000:03d}Z"


def thin(items: list, limit: int) -> list:
    """At most `limit` items, evenly spaced, the first and the last always kept."""
    if len(items) <= limit:
        return items
    step = (len(items) - 1) / (limit - 1)
    return [items[round(index * step)] for index in range(limit)]


# --- things ------------------------------------------------------------------------------------------------------------------

def thing_json(b: Beliefs, handle: str) -> dict:
    """One thing as the scene lists it: its kind, name and dynamics, its box and the doubts of it, how likely it is present, its
    state, when it was last seen, how many estimates fused into its place and its velocity if it is mobile. With no estimate in any
    frame, `frame`, `centre`, `size`, `yaw_deg` and the doubts are null."""
    thing, box, place = b.things[handle], b.box(handle), b.place(handle)
    track = b.core.tracks.get(handle)
    moving = track.velocity(b.now) if track is not None else None
    state = b.core.states.get(handle)
    sigma = None if box is None else num(box.sigma_m, 4)
    return {
        "handle": handle, "kind": thing.kind, "name": thing.name, "dynamics": thing.dynamics,
        "frame": None if box is None else box.frame,
        "centre": None if box is None else [num(v, 4) for v in box.centre],
        "z_known": False if box is None else box.z_known,
        "size": None if box is None or box.size is None else {key: num(value, 4) for key, value in box.size.items()},
        "yaw_deg": None if box is None else num(box.yaw_deg, 2),
        "yaw_sigma_deg": None if box is None else num(box.yaw_sigma_deg, 2),
        "sigma_m": sigma, "within_m": None if box is None else num(R95 * box.sigma_m, 4),
        "p_present": num(b.p_present(handle)),
        "state": None if state is None else state.value,
        "last_seen": iso_ms(thing.seen[-1].t) if thing.seen else None,
        "estimates": 0 if place is None else place.estimates,
        "velocity": {"vx": num(moving["vx"]), "vy": num(moving["vy"]), "speed_mps": num(moving["speed_mps"]),
                     "heading_deg": num(moving["heading_deg"], 1)} if moving and "speed_mps" in moving else None,
    }


# --- looks, the track and free space -----------------------------------------------------------------------------------------

def _body(look: Look) -> dict | None:
    """The look's body pose; `yaw_deg` is null when the pose gave a position and no yaw (the facing is unknown)."""
    body = look.body
    if body is None:
        return None
    return {"x": num(body.x, 4), "y": num(body.y, 4), "z": num(body.z, 4), "yaw_deg": num(body.yaw_deg, 2) if faces(body) else None,
            "pitch_deg": num(body.pitch_deg, 2), "roll_deg": num(body.roll_deg, 2), "sigma_m": num(body.sigma_m, 4)}


def view_json(view: View) -> dict:
    return {"sensor": view.sensor, "apex": [num(v, 4) for v in view.apex], "yaw_deg": num(view.yaw_deg, 2),
            "pitch_deg": num(view.pitch_deg, 2), "roll_deg": num(view.roll_deg, 2), "hfov_deg": num(view.hfov_deg, 2),
            "vfov_deg": num(view.vfov_deg, 2), "range_m": num(view.range_m, 3)}


def look_json(look: Look) -> dict:
    """A look as the scene lists it: its time, the names of its files, its body pose and every sensor's view."""
    return {"id": look.id, "t": iso_ms(look.t), "files": [f.name for f in look.files], "frame": look.frame, "body": _body(look),
            "views": [view_json(v) for v in look.views]}


def _track(look: Look) -> dict:
    return {"look": look.id, "t": iso_ms(look.t), **_body(look)}                      # type: ignore[dict-item]


def free(b: Beliefs, frame: str = MAP) -> list[dict]:
    """The corridors of the latest look at or before `as_of`: the only free space that counts as clear then (§3.1), when that look is
    posed in `frame` (the page's is `map`). A look with no pose holds its corridors in its own view frame, which cannot be placed, so
    they are left out."""
    latest = b.looks.latest(b.now)
    if latest is None or latest.frame != frame:
        return []
    return [{"look": c.look, "t": iso_ms(c.t), "start": [num(v, 4) for v in c.start], "yaw_deg": num(c.yaw_deg, 2),
             "length_m": num(c.length_m, 4), "width_m": num(c.width_m, 4)} for c in latest.free]


# --- bounds and coverage -----------------------------------------------------------------------------------------------------

class _Bounds:
    """The box that holds everything drawn, grown point by point."""

    def __init__(self) -> None:
        self.low = [math.inf, math.inf, 0.0]
        self.high = [-math.inf, -math.inf, 0.0]

    def grow(self, point: tuple[float, float, float], radius: float = 0.0) -> None:
        for axis in range(3):
            reach = radius if axis < 2 else 0.0
            self.low[axis] = min(self.low[axis], point[axis] - reach)
            self.high[axis] = max(self.high[axis], point[axis] + reach)

    def result(self) -> tuple[list[float], list[float]]:
        """(min, max) with room around, at least MIN_SPAN_M across and centred on what was drawn; a scene with nothing is a plain square."""
        low, high = list(self.low), list(self.high)
        for axis in range(2):
            if low[axis] > high[axis]:
                low[axis], high[axis] = 0.0, 0.0
            low[axis], high[axis] = low[axis] - PAD_M, high[axis] + PAD_M
            if high[axis] - low[axis] < MIN_SPAN_M:
                middle = (low[axis] + high[axis]) / 2.0
                low[axis], high[axis] = middle - MIN_SPAN_M / 2.0, middle + MIN_SPAN_M / 2.0
        high[2] = max(high[2], BOX_Z_M)
        return low, high


def _reach(thing: dict) -> float:
    """How far a thing's box reaches from its centre, horizontally. Its doubt shell does not count: a mobile thing unseen for a minute
    has a doubt of tens of metres, and the bounds frame what the agent placed, not what it cannot rule out."""
    size = thing["size"] or {}
    return math.hypot(size.get("w") or 0.0, size.get("d") or 0.0) / 2.0 if "w" in size or "d" in size else size.get("r") or 0.0


def _bounds(things: list[dict], track: list[dict], looks: list[Look], free: list[dict]) -> tuple[list[float], list[float]]:
    bounds = _Bounds()
    for thing in things:
        if thing["frame"] == MAP and thing["centre"] is not None:
            bounds.grow(tuple(thing["centre"]), _reach(thing))                         # type: ignore[arg-type]
            top = thing["centre"][2] + ((thing["size"] or {}).get("h") or 0.0)
            bounds.grow((thing["centre"][0], thing["centre"][1], top))
    for pose in track:
        bounds.grow((pose["x"], pose["y"], pose["z"]))
    for look in looks:
        if look.frame == MAP:
            for view in look.views:
                bounds.grow(view.apex)
    for corridor in free:
        start, yaw = corridor["start"], math.radians(corridor["yaw_deg"])
        bounds.grow(tuple(start))                                                       # type: ignore[arg-type]
        bounds.grow((start[0] + corridor["length_m"] * math.cos(yaw), start[1] + corridor["length_m"] * math.sin(yaw), start[2]))
    return bounds.result()


def grid_for(extent_m: float) -> float:
    """The ground grid's spacing: 0.1, 1 or 10 m, the smallest that draws at most GRID_LINES lines across `extent_m`."""
    return next((grid for grid in GRIDS_M if extent_m / grid <= GRID_LINES), GRIDS_M[-1])


def _unique(views: list[View]) -> list[View]:
    """The views with each distinct sensor pose once: a robot that stands still looks again from the same place."""
    seen: dict[tuple, View] = {}
    for view in views:
        seen.setdefault((view.apex, view.yaw_deg, view.pitch_deg, view.roll_deg, view.hfov_deg, view.vfov_deg, view.range_m), view)
    return list(seen.values())


def _window(view: View, low: list[float], high: list[float]) -> tuple[float, float, float, float]:
    """(x0, x1, y0, y1): the part of the box a view's cone can reach, its range around the apex, or all of the box when unbounded."""
    if view.range_m is None:
        return low[0], high[0], low[1], high[1]
    r, (x, y, _) = view.range_m, view.apex
    return max(low[0], x - r), min(high[0], x + r), max(low[1], y - r), min(high[1], y + r)


def coverage(views: list[View], low: list[float], high: list[float]) -> dict:
    """Which ground the cones held (the module's text says how the bits lie). The cell is the box's longer side over CELLS_MAX, grown
    until testing every view over its own window costs at most COVERAGE_TESTS cone tests; cells a view already set are not tested."""
    views = _unique(views)
    windows = [_window(v, low, high) for v in views]
    width, depth = high[0] - low[0], high[1] - low[1]
    cell = max(width, depth) / CELLS_MAX
    area = sum(max(0.0, x1 - x0) * max(0.0, y1 - y0) for x0, x1, y0, y1 in windows)
    cell = max(cell, math.sqrt(area / COVERAGE_TESTS))
    cols, rows = max(1, math.ceil(width / cell)), max(1, math.ceil(depth / cell))
    hit = bytearray(cols * rows)
    for view, (x0, x1, y0, y1) in zip(views, windows, strict=True):
        cone = view.cone()
        for j in range(max(0, int((y0 - low[1]) / cell)), min(rows, int((y1 - low[1]) / cell) + 1)):
            y = low[1] + (j + 0.5) * cell
            for i in range(max(0, int((x0 - low[0]) / cell)), min(cols, int((x1 - low[0]) / cell) + 1)):
                n = j * cols + i
                if not hit[n]:
                    x = low[0] + (i + 0.5) * cell
                    hit[n] = reaches(cone, (x, y, 0.0), False)
    bits = bytearray((len(hit) + 7) // 8)
    for n, covered in enumerate(hit):
        if covered:
            bits[n >> 3] |= 1 << (n & 7)
    return {"cell_m": cell, "origin": [low[0], low[1]], "cols": cols, "rows": rows, "covered": base64.b64encode(bytes(bits)).decode("ascii")}


# --- the scene -----------------------------------------------------------------------------------------------------------------

def scene(b: Beliefs, known_at: str | None = None) -> dict:
    """The map at `b.now` as the agent believed it at `known_at` (the record time the beliefs were cut at; None: latest). `b` must have
    been derived for that `as_of` (so `b.looks` holds only looks up to it)."""
    looks = b.looks.all()
    things = [thing_json(b, handle) for handle in sorted(b.things)]
    poses = [look for look in looks if look.body is not None and look.body.frame == MAP]
    track = [_track(look) for look in thin(poses, TRACK_MAX)]
    corridors = free(b)
    low, high = _bounds(things, track, looks, corridors)
    views = [view for look in looks if look.frame == MAP for view in look.views]
    return {
        "as_of": iso_ms(b.now), "known_at": known_at, "frame": MAP,
        "bounds": {"min": [num(v, 3) for v in low], "max": [num(v, 3) for v in high]},
        "grid_m": grid_for(max(high[0] - low[0], high[1] - low[1])),
        "things": things,
        "track": track, "track_total": len(poses),
        "looks": [look_json(look) for look in thin(looks, LOOKS_MAX)], "looks_total": len(looks),
        "free": corridors,
        "coverage": coverage(views, low, high),
    }
