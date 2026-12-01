"""The map picture's painting (LMM-PLAN §2.2, "What is drawn"): the layers of the picture on a canvas, later over earlier, in the panels
`picture_frame` lays out, and the labels that name what is drawn. `picture` decides what goes in; this draws it. Nothing here reads a sensor
file or a belief beyond the latest look's free corridors and views.

Colours and sizes are named constants (sizes in pixels). A label is the handle on a white box one pixel larger than its text, placed beside
its mark where it keeps `LABEL_GAP` pixels from every other mark, label and tick label and stays in its panel; one that fits nowhere is
skipped and reported, never drawn over something."""
from __future__ import annotations

import base64
import itertools
import math
from dataclasses import dataclass

from . import raster, scene
from .derive import Beliefs
from .looks import Look, View, faces
from .picture_frame import Colour, Layout, P, Panel, Shape, T
from .placement import R95

WHITE, FOG, HATCH, GRID = (255, 255, 255), (222, 222, 222), (198, 198, 198), (205, 212, 226)
FREE, TRACK, OLD_TRACK, FAN, TEAL, INK, RULE = (190, 232, 190), (0, 0, 0), (160, 160, 160), (40, 90, 220), (0, 128, 128), (30, 30, 30), (120, 120, 120)
GONE, GONE_INK = (190, 190, 190), (140, 140, 140)
DYNAMICS = {"fixed": (70, 70, 70), "movable": (210, 120, 0), "mobile": (200, 0, 110), "transient": (130, 70, 200)}
HATCH_PX, GRID_PX, TICK_PX, MARK_PX, POSE_PX, DASH_PX = 8, 15, 40, 3, 9, 4      # rendering constants: sizes in pixels (grid lines and labels at least
LABEL_SCALE, LABEL_NEAR, LABEL_GAP = 1, 3, raster.ADVANCE                        # this far apart; a label this near its mark, this far from others)
FILL, DOUBT = 0.35, 0.45                                                         # how much of a colour a fill and a doubt ring keep
Mark = tuple[float, float, float, float]                                         # a pixel box: x0, y0, x1, y1


def _mix(a: Colour, b: Colour, share: float) -> Colour:
    return (round(a[0] + (b[0] - a[0]) * share), round(a[1] + (b[1] - a[1]) * share), round(a[2] + (b[2] - a[2]) * share))


def _tint(colour: Colour, keep: float) -> Colour:
    return _mix(WHITE, colour, keep)


def _apart(a: Mark, b: Mark, gap: float) -> bool:
    return a[2] + gap <= b[0] or b[2] + gap <= a[0] or a[3] + gap <= b[1] or b[3] + gap <= a[1]


def _inside(box: Mark, outer: tuple[int, int, int, int]) -> bool:
    return outer[0] <= box[0] and box[2] <= outer[2] and outer[1] <= box[1] and box[3] <= outer[3]


@dataclass(frozen=True, slots=True)
class Pen:
    """The canvas, where things land and the panel being drawn in (the canvas is clipped to it by the caller)."""
    canvas: raster.Canvas
    layout: Layout
    panel: Panel

    def px(self, e: tuple[float, float, float]) -> tuple[float, float]:
        return self.layout.px(self.panel, e)

    def up(self, e3: float) -> float:
        """The pixel row of a height."""
        return self.layout.px(self.panel, (0.0, 0.0, e3))[1]


# --- what the latest looks stated -----------------------------------------------------------------------------------------------

def views_of(b: Beliefs, frame: str) -> list[View]:
    """Every view of every look at or before `b.now` posed in `frame`: what the cones of the fog are made of."""
    return [view for look in b.looks.all() if look.t <= b.now and look.frame == frame for view in look.views]


def latest_views(b: Beliefs, frame: str) -> tuple[View, ...]:
    """The views of the latest look at or before `b.now`, none when it is not posed in `frame`."""
    latest = b.looks.latest(b.now)
    return latest.views if latest is not None and latest.frame == frame else ()


# --- the ground -------------------------------------------------------------------------------------------------------------------

def _fog(pen: Pen, views: list[View]) -> None:
    """The top panel's ground: grey with a sparse hatch where no look's cone reached, white where one did; each pixel is looked up in the
    cell of `scene.coverage` it falls in."""
    layout, panel = pen.layout, pen.panel
    centre, mpp, turn = layout.centre, layout.mpp, math.radians(layout.centre.yaw_deg or 0.0)
    reach = layout.radius * (abs(math.cos(turn)) + abs(math.sin(turn)))
    cx, cy = centre.position[0], centre.position[1]
    cover = scene.coverage(views, [cx - reach, cy - reach, 0.0], [cx + reach, cy + reach, 0.0])
    bits, cell, (ox, oy), cols, rows = base64.b64decode(cover["covered"]), cover["cell_m"], cover["origin"], cover["cols"], cover["rows"]
    (kh, sh), (kv, sv) = panel.horizontal, panel.vertical
    ax, ay = centre.turn(sh * (kh == 0), sh * (kh == 1))                              # the offset in map of a metre to the right
    bx, by = centre.turn(sv * (kv == 0), sv * (kv == 1))                              # and of a metre up
    fog, hatch, white, left = bytes(FOG), bytes(HATCH), bytes(WHITE), (0.5 - P / 2) * mpp
    for j in range(panel.h):
        up = (panel.h / 2 - j - 0.5) * mpp
        x, y = cx + bx * up + ax * left, cy + by * up + ay * left
        row = bytearray(white * P)
        for i in range(P):
            fx, fy = (x - ox) / cell, (y - oy) / cell
            n = int(fy) * cols + int(fx)
            if fx < 0.0 or fy < 0.0 or fx >= cols or fy >= rows or not bits[n >> 3] >> (n & 7) & 1:
                row[i * 3:i * 3 + 3] = hatch if (i + j) % HATCH_PX == 0 else fog
            x, y = x + ax * mpp, y + ay * mpp
        k = ((panel.y0 + j) * pen.canvas.width + panel.x0) * 3
        pen.canvas.pixels[k:k + P * 3] = row


def _free(pen: Pen, b: Beliefs) -> None:
    """The corridors the latest look stated free, light green."""
    for c in scene.free(b, pen.layout.centre.frame):
        yaw, half = math.radians(c["yaw_deg"]), c["width_m"] / 2.0
        (sx, sy, sz), dx, dy = c["start"], math.cos(yaw), math.sin(yaw)
        corners = [(sx + a * dx + side * half * dy, sy + a * dy - side * half * dx, sz) for a, side in ((0, 1), (c["length_m"], 1), (c["length_m"], -1), (0, -1))]
        pen.canvas.polygon([pen.px(pen.layout.centre.local(p)) for p in corners], FREE)


def _nice(least: float, unit: float = 0.0) -> float:
    """The least 1, 2 or 5 times a power of ten that is at least `least` and a whole number of `unit`s (any, when `unit` is 0)."""
    steps = (m * 10.0 ** e for e in itertools.count(math.floor(math.log10(least)) - 1) for m in (1, 2, 5))
    return next(s for s in steps if s >= least * (1.0 - 1e-9) and (not unit or abs(s / unit - round(s / unit)) < 1e-6))


def _grid(pen: Pen) -> list[Mark]:
    """Grid lines at the least 1, 2 or 5 x 10^k metres that keeps them `GRID_PX` apart, labelled with what the named axes read on the lines
    that are a whole step of the labels' own (`TICK_PX` apart) where there is room; returns the labels' boxes."""
    layout, canvas, panel = pen.layout, pen.canvas, pen.panel
    gap = _nice(GRID_PX * layout.mpp)
    every = round(_nice(TICK_PX * layout.mpp, gap) / gap)
    labels: list[tuple[Mark, str]] = []
    for across, (k, _) in enumerate((panel.horizontal, panel.vertical)):
        half = (P if across == 0 else panel.h) * layout.mpp / 2.0
        middle = layout.centre.offset[k] + layout.mid[k]                                  # the value at the panel's middle
        for n in range(math.ceil((middle - half) / gap), math.floor((middle + half) / gap) + 1):
            e = [0.0, 0.0, 0.0]
            e[k] = n * gap - layout.centre.offset[k]
            x, y = pen.px((e[0], e[1], e[2]))
            text = f"{n * gap:.6g}"
            width, height = raster.text_size(text)
            if across == 0:
                canvas.line(x, panel.y0, x, panel.y0 + panel.h, GRID)
                left, top = math.floor(x + 2.5), panel.y0 + panel.h - height - 2
            else:
                canvas.line(panel.x0, y, panel.x0 + P, y, GRID)
                left, top = panel.x0 + 2, math.floor(y - height - 0.5)
            box = (left, top, left + width, top + height)
            if n % every == 0 and _inside(box, panel.box) and all(_apart(box, o, 2) for o, _ in labels):
                labels.append((box, text))
    for box, text in labels:
        canvas.text(box[0], box[1], text, RULE)
    return [box for box, _ in labels]


# --- the track, the robot and what it saw -------------------------------------------------------------------------------------------

def _track(pen: Pen, track: list[Look]) -> None:
    """The robot's track, its oldest segment `OLD_TRACK` and its newest black, a ramp over the segments."""
    points = [pen.px(pen.layout.centre.local(look.body.position)) for look in track]                    # type: ignore[union-attr]
    for n, ((xa, ya), (xb, yb)) in enumerate(itertools.pairwise(points)):
        pen.canvas.line(xa, ya, xb, yb, _mix(OLD_TRACK, TRACK, 1.0 if len(points) < 3 else n / (len(points) - 2)))


def _pose(pen: Pen, look: Look) -> Mark:
    """The latest pose: from above a triangle pointing along its yaw, or a disc when no yaw was stated; from a side a small disc."""
    body, centre = look.body, pen.layout.centre
    x, y = pen.px(centre.local(body.position))                                            # type: ignore[union-attr]
    if pen.panel.axis != "z" or not faces(body):
        r = POSE_PX / 2.0 if pen.panel.axis == "z" else POSE_PX / 3.0
        pen.canvas.circle(x, y, r, TRACK, fill=True)
        return x - r, y - r, x + r, y + r
    yaw = math.radians(body.yaw_deg)                                                      # type: ignore[union-attr]
    (kh, sh), (kv, sv) = pen.panel.horizontal, pen.panel.vertical
    here, ahead = centre.local(body.position), centre.local((body.x + math.cos(yaw), body.y + math.sin(yaw), body.z))   # type: ignore[union-attr]
    ux, uy = sh * (ahead[kh] - here[kh]), -sv * (ahead[kv] - here[kv])                    # the unit step ahead, in pixels
    half = POSE_PX / 2.0
    points = [(x + ux * POSE_PX, y + uy * POSE_PX), (x - ux * half - uy * half, y - uy * half + ux * half),
              (x - ux * half + uy * half, y - uy * half - ux * half)]
    pen.canvas.polygon(points, TRACK)
    return min(p[0] for p in points), min(p[1] for p in points), max(p[0] for p in points), max(p[1] for p in points)


def _fan(pen: Pen, views: tuple[View, ...]) -> None:
    """Views from above: the two rays at a view's yaw plus and minus half the field, to the range (or past the panel), and the chord."""
    for view in views:
        length = view.range_m if view.range_m is not None else 4.0 * pen.layout.radius
        apex, *ends = (pen.px(pen.layout.centre.local(p)) for p in (view.apex, *(
            (view.apex[0] + length * math.cos(math.radians(view.yaw_deg + side * view.hfov_deg / 2.0)),
             view.apex[1] + length * math.sin(math.radians(view.yaw_deg + side * view.hfov_deg / 2.0)), view.apex[2]) for side in (-1, 1))))
        for end in ends:
            pen.canvas.line(*apex, *end, FAN)
        pen.canvas.line(*ends[0], *ends[1], FAN)


# --- things and spaces --------------------------------------------------------------------------------------------------------------

def _above(pen: Pen, s: Shape, line: Colour, fill: Colour | None, dash: int) -> Mark:
    """A shape from above: the 95% doubt of its place, then its footprint (a body with no size is a dot). Returns the pixels it covers."""
    x, y = pen.px(s.e)
    doubt = R95 * s.sigma_m / pen.layout.mpp
    if not s.space and 2.0 <= doubt <= 4 * P:
        pen.canvas.circle(x, y, doubt, _tint(line, DOUBT))
    if s.radius is not None:
        r = max(s.radius / pen.layout.mpp, MARK_PX / 2)
        if fill:
            pen.canvas.circle(x, y, r, fill, fill=True)
        pen.canvas.circle(x, y, r, line, dash=dash)
        return x - r, y - r, x + r, y + r
    if not s.corners:
        pen.canvas.rect(x - MARK_PX / 2, y - MARK_PX / 2, x + MARK_PX / 2, y + MARK_PX / 2, line)
        return x - MARK_PX / 2, y - MARK_PX / 2, x + MARK_PX / 2, y + MARK_PX / 2
    points = [pen.px((c[0], c[1], s.e[2])) for c in s.corners]
    if fill:
        pen.canvas.polygon(points, fill)
    pen.canvas.polygon(points, line, fill=False, dash=dash)
    return min(p[0] for p in points), min(p[1] for p in points), max(p[0] for p in points), max(p[1] for p in points)


def _side(pen: Pen, s: Shape, line: Colour, fill: Colour | None, dash: int) -> Mark:
    """A shape from a side: its footprint's extent across the panel by its height range; an unknown height is a hollow `MARK_PX` tall box
    on the floor."""
    k = pen.panel.horizontal[0]
    across = [pen.px(tuple(v if i == k else 0.0 for i in range(3)))[0] for v in s.across(k)]                    # type: ignore[arg-type]
    x0, x1 = min(across), max(across)
    x0, x1 = min(x0, (x0 + x1) / 2 - MARK_PX / 2), max(x1, (x0 + x1) / 2 + MARK_PX / 2)
    top, bottom = (pen.up(s.z[1]), pen.up(s.z[0])) if s.z else (pen.up(s.floor) - MARK_PX, pen.up(s.floor))
    if bottom - top < MARK_PX:
        top, bottom = (top + bottom) / 2 - MARK_PX / 2, (top + bottom) / 2 + MARK_PX / 2
    if fill and s.z_known:
        pen.canvas.rect(x0, top, x1, bottom, fill)
    pen.canvas.polygon([(x0, top), (x1, top), (x1, bottom), (x0, bottom)], line, fill=False, dash=dash)
    return x0, top, x1, bottom


def _label(pen: Pen, others: list[Mark], mark: Mark, text: str, ink: Colour) -> Mark | None:
    """Write `text` on a white box beside the mark (right, left, above, below, then the corners: the first place that fits) inside the panel
    and `LABEL_GAP` from every box in `others`. Returns the box it took, None when nowhere fits."""
    width, height = raster.text_size(text, LABEL_SCALE)
    near_x, near_y = LABEL_NEAR + width, LABEL_NEAR + height
    middle_x, middle_y = (mark[0] + mark[2]) / 2.0 - width / 2.0, (mark[1] + mark[3]) / 2.0 - height / 2.0
    for x, y in ((mark[2] + LABEL_NEAR, middle_y), (mark[0] - near_x, middle_y), (middle_x, mark[1] - near_y), (middle_x, mark[3] + LABEL_NEAR),
                 (mark[2] + LABEL_NEAR, mark[1] - near_y), (mark[2] + LABEL_NEAR, mark[3] + LABEL_NEAR),
                 (mark[0] - near_x, mark[1] - near_y), (mark[0] - near_x, mark[3] + LABEL_NEAR)):
        left, top = math.floor(x + 0.5), math.floor(y + 0.5)
        box = (left - 1, top - 1, left + width + 1, top + height + 1)
        if _inside(box, pen.panel.box) and all(_apart(box, o, LABEL_GAP) for o in others):
            pen.canvas.rect(*box, WHITE)
            pen.canvas.text(left, top, text, ink, LABEL_SCALE)
            return box
    return None


# --- the picture ----------------------------------------------------------------------------------------------------------------------

def paint(b: Beliefs, layout: Layout, posed: list[Look], views: list[View], things: list[Shape], rooms: list[Shape], gone: list[Shape],
          robot: Shape | None) -> tuple[raster.Canvas, dict[str, bool]]:
    """The picture (LMM-PLAN §2.2, "What is drawn", in its order; `views` colour the top panel's ground, none: no fog) and whether each
    shape got its label in every panel. `posed` are the looks with a body in the centre's frame, `robot` its body at the latest."""
    canvas = raster.Canvas(*layout.size)
    track = scene.thin(posed, scene.TRACK_MAX)
    fan = latest_views(b, layout.centre.frame)
    pens = [Pen(canvas, layout, panel) for panel in layout.panels]
    with canvas.clip(pens[0].panel.box):
        if views:
            _fog(pens[0], views)
        _free(pens[0], b)
    everything = [*things, *rooms, *gone]
    marks: dict[str, dict[str, Mark]] = {s.handle: {} for s in everything}
    fixed: dict[str, list[Mark]] = {}
    for pen in pens:
        axis = pen.panel.axis
        paint_shape = _above if axis == "z" else _side
        with canvas.clip(pen.panel.box):
            fixed[axis] = _grid(pen)
            _track(pen, track)
            if robot is not None:
                fixed[axis].append(paint_shape(pen, robot, TRACK, None, 0))
            if posed:
                fixed[axis].append(_pose(pen, posed[-1]))
            if axis == "z":
                _fan(pen, fan)
            for s in sorted(gone, key=lambda s: -s.distance):
                marks[s.handle][axis] = paint_shape(pen, s, GONE, None, DASH_PX)
            for s in sorted(rooms, key=lambda s: -s.distance):
                marks[s.handle][axis] = paint_shape(pen, s, TEAL, None, DASH_PX)
            for s in sorted(things, key=lambda s: -s.distance):
                marks[s.handle][axis] = paint_shape(pen, s, s.colour, _tint(s.colour, FILL), 0)
    labelled = {s.handle: True for s in everything}
    ghost = {s.handle for s in gone}
    for pen in pens:
        axis = pen.panel.axis
        keep_clear = [*fixed[axis], *(marks[s.handle][axis] for s in (*gone, *things))]                       # a space is hollow: no obstacle
        with canvas.clip(pen.panel.box):
            for s in sorted(everything, key=lambda s: (s.handle in ghost, s.distance, s.handle)):
                mine = marks[s.handle][axis]
                box = _label(pen, [o for o in keep_clear if o != mine], mine, s.handle, GONE_INK if s.handle in ghost else INK)
                if box is not None:
                    keep_clear.append(box)
                labelled[s.handle] = box is not None and labelled[s.handle]
    for panel in layout.panels:
        canvas.text(panel.x0 + 4, panel.y0 - T + 3, panel.title, INK)
        canvas.rect(panel.x0, panel.y0 - T, panel.x0 + P, panel.y0 - T + 1, RULE)
        canvas.rect(panel.x0, panel.y0 - 1, panel.x0 + P, panel.y0, RULE)
    return canvas, labelled
