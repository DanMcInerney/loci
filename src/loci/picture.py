"""The map picture (LMM-PLAN §2.2): `draw(b, near, radius_m)` is the one entry point, three orthographic panels of the same cube in one PNG,
one under the other: from above (along z), from behind (along x) and from the right (along y), at one scale, centred on the robot (its own
axes, heading up), a thing or a look (map axes). It draws the beliefs as they are, never a render from an arbitrary pose, and counts and
names what it leaves out. Nothing here reads a sensor file. The centre, the panels and the shapes are `picture_frame`, the painting
`picture_paint`, the pixels `raster`; this decides what goes in and says it."""
from __future__ import annotations

import math
from dataclasses import dataclass, replace

from . import cones, raster, scene
from .claims import MAP
from .contract import LIMIT
from .derive import Beliefs
from .geometry import Box
from .looks import Look, faces
from .picture_frame import AXES_TEXT, Centre, Layout, Shape, posed_in, resolve, shape
from .picture_paint import DYNAMICS, GONE, TEAL, TRACK, latest_views, paint, views_of
from .replies import iso, num

Images = tuple[tuple[str, bytes], ...]


# --- what is on the map ---------------------------------------------------------------------------------------------------------

@dataclass
class Found:
    placed: list[tuple[str, Box]]            # believed present, placed in the picture's frame
    outlines: list[tuple[str, Box]]          # spaces with an extent in it
    unplaced: list[str]                      # no place in it
    gone: list[tuple[str, Box]]              # placed in it, believed present below `P_GONE`, at their last box
    spaces: list[str]                        # spaces with no extent in it


def _found(b: Beliefs, frame: str) -> Found:
    believed = dict(cones.believed(b))
    found = Found([], [], [], [], [])
    for handle in sorted(b.things):
        if handle in b.core.spaces.spaces:
            box = b.core.spaces.extent_of(handle)
            if box is not None and box.frame == frame:
                found.outlines.append((handle, box))
            else:
                found.spaces.append(handle)
        elif handle in believed:
            if believed[handle].frame == frame:
                found.placed.append((handle, believed[handle]))
            else:
                found.unplaced.append(handle)
        else:
            box = cones.sighted(b, handle)
            if box is None or box.frame != frame:
                found.unplaced.append(handle)
            else:
                found.gone.append((handle, box))
    return found


def _middle(found: Found) -> tuple[float, float, float]:
    """The middle (in x and y) of everything placed in the frame, on the floor."""
    centres = [box.centre for _, box in (*found.placed, *found.outlines)]
    return ((min(c[0] for c in centres) + max(c[0] for c in centres)) / 2.0, (min(c[1] for c in centres) + max(c[1] for c in centres)) / 2.0, 0.0)


def _robot(b: Beliefs, centre: Centre, look: Look) -> Shape | None:
    """The robot's body at a look as `setup` stated it, standing on its base (a body of one side only, `w` or `d`, is a square, as the
    explorer draws it); None when no body was stated."""
    body, size = look.body, b.looks.setup.body
    if size is None or body is None:
        return None
    if "r" not in size:
        side = size.get("w", size.get("d"))
        size = {**size, "w": size.get("w", side), "d": size.get("d", side)}
    box = Box(body.frame, (body.x, body.y, body.z + (size.get("h") or 0.0) / 2.0), True, size, body.yaw_deg if faces(body) else None, 0.0)
    return shape(centre, "body", box, TRACK)


def _extent(shapes: list[Shape], track: list[Look], centre: Centre, robot: Shape | None = None) -> tuple[float, float, float]:
    """The reach along e1 and e2, and the lowest and highest e3, of the shapes, the track and the centre (the robot's body only adds height)."""
    reach, lows, highs = 0.0, [0.0], [0.0]
    for s in shapes:
        reach = max(reach, max(abs(s.e[0]), abs(s.e[1])) + s.reach)
        lows.append(s.z[0] if s.z else s.floor)
        highs.append(s.z[1] if s.z else s.floor)
    if robot is not None and robot.z:
        lows.append(robot.z[0])
        highs.append(robot.z[1])
    for look in track:
        e = centre.local(look.body.position)                                          # type: ignore[union-attr]
        reach = max(reach, abs(e[0]), abs(e[1]))
        lows.append(e[2])
        highs.append(e[2])
    return reach, min(lows), max(highs)


def _in(s: Shape, radius: float) -> bool:
    """Whether a shape's centre lies in the square of `radius` around the centre (a space: whether its footprint touches it)."""
    if not s.space:
        return max(abs(s.e[0]), abs(s.e[1])) <= radius
    (low1, high1), (low2, high2) = s.across(0), s.across(1)
    return low1 <= radius and high1 >= -radius and low2 <= radius and high2 >= -radius


# --- the reply ----------------------------------------------------------------------------------------------------------------

@dataclass
class Drawn:
    """What the picture holds, for the reply: the things and spaces `shown` and the believed gone `ghosts` that lie in the window, the
    handles `beyond` it (things and spaces) and `outside` it (gone), whether each got its label, and which layers were painted."""
    shown: list[Shape]
    ghosts: list[Shape]
    beyond: list[str]
    outside: list[Shape]
    labelled: dict[str, bool]
    fog: bool
    fan: bool
    track: bool


def _names(handles: list[str]) -> str:
    return ", ".join(handles[:LIMIT]) + (f", and {len(handles) - LIMIT} more" if len(handles) > LIMIT else "")


def _centre_text(centre: Centre, radius: float, requested: bool) -> str:
    if centre.of == "self":
        who = f"you at {centre.look.label}"                                                # type: ignore[union-attr]
    else:
        who = centre.look.label if centre.look is not None else centre.of or "the middle of the map"
    axes = f"{centre.frame} axes" if centre.axes == "map" else "your axes" if centre.of == "self" else "its axes"
    return f"Centred on {who}, {axes}: {AXES_TEXT[centre.axes]}. {radius:.3g} m around{'' if requested else ' (all of it)'}."


def _legend(d: Drawn) -> str:
    ground = (["grey where no look's cone reached (unknown), white where one did (occlusion unknown)"] if d.fog else []) + ["green where you said free"]
    marks = (["your track light grey (oldest) to black (latest)"] if d.track else []) + (["blue your latest view"] if d.fan else []) + (
        ["dashed light grey outlines things believed gone"] if d.ghosts else [])
    return "From above: " + ", ".join(ground) + ("; " + ", ".join(marks) if marks else "") + "."


def _in_frame(frame: str) -> str:
    """How the text names a world frame other than `map` (none for `map` itself)."""
    return "" if frame == MAP else f" in frame {frame}"


def _text(b: Beliefs, found: Found, layout: Layout, requested: bool, d: Drawn) -> str:
    frame = layout.centre.frame
    head = (f"Map{_in_frame(frame)} as of {iso(b.now)}: one image, three panels at {layout.mpp:.2g} m a pixel, from above (along z), from "
            "behind (along x) and from the right (along y).")
    lines = [head, _centre_text(layout.centre, layout.radius, requested)]
    if d.shown:
        lines.append(f"Drawn ({len(d.shown)}): {_names([s.handle for s in d.shown])}.")
    if d.ghosts:
        lines.append(f"Believed gone, drawn dashed and light where last seen ({len(d.ghosts)}): {_names([s.handle for s in d.ghosts])}.")
    gone = [s.handle for s in d.outside]
    left = [(d.beyond, f"beyond {layout.radius:.3g} m"), (found.unplaced, f"with no place in {frame}"), (gone, f"gone, beyond {layout.radius:.3g} m")]
    if any(items for items, _ in left):
        lines.append("Not drawn: " + "; ".join(f"{len(items)} {what} ({_names(items)})" for items, what in left if items) + ".")
    if unknown := [s.handle for s in d.shown if not s.z_known and not s.space]:
        lines.append(f"Height unknown, drawn on the floor from the sides: {_names(unknown)}.")
    if skipped := [s.handle for s in (*d.shown, *d.ghosts) if not d.labelled[s.handle]]:
        lines.append(f"No room for a label in every panel: {_names(skipped)}.")
    if found.spaces:
        lines.append(f"Spaces with no place, not drawn: {_names(found.spaces)}.")
    if not d.fog:
        lines.append("No look states a sensor, so what was seen is unknown: no fog drawn.")
    lines.append(_legend(d))
    return "\n".join(lines)


def _data(b: Beliefs, found: Found, layout: Layout, canvas: raster.Canvas, d: Drawn) -> dict:
    centre = layout.centre

    def entry(s: Shape, drawn: bool = True) -> dict:
        floor = s.z_known or s.space
        e = s.e if floor else (s.e[0], s.e[1], s.floor)
        return {"id": s.handle, "at": [num(s.e[i] + centre.offset[i]) for i in range(2)] + [num(s.e[2] + centre.offset[2]) if s.z_known else None],
                "px": {p.axis: [math.floor(v) for v in layout.px(p, e)] for p in layout.panels} if drawn else None,
                "labelled": drawn and d.labelled[s.handle], **({"space": True} if s.space else {})}
    return {"form": "map", "time": iso(b.now), "frame": centre.frame,
            "centre": {"of": centre.of, "look": None if centre.look is None else centre.look.id, "axes": centre.axes,
                       "map": {"x": num(centre.position[0]), "y": num(centre.position[1]), "z": num(centre.position[2]),
                               "yaw_deg": None if centre.yaw_deg is None else num(centre.yaw_deg, 2)}, "z_mid": num(layout.zmid + centre.offset[2])},
            "radius_m": num(layout.radius, 3), "metres_per_px": num(layout.mpp, 6),
            "image": {"media_type": "image/png", "width": canvas.width, "height": canvas.height},
            "panels": [{"axis": p.axis, "title": p.title, "box": list(p.box), "right": p.right, "up": p.up} for p in layout.panels],
            "drawn": [entry(s) for s in d.shown], "beyond": d.beyond, "unplaced": found.unplaced,
            "gone": [entry(s) for s in d.ghosts] + [entry(s, False) for s in d.outside],
            "z_unknown": [s.handle for s in d.shown if not s.z_known and not s.space], "spaces": found.spaces,
            "unlabelled": [s.handle for s in (*d.shown, *d.ghosts) if not d.labelled[s.handle]]}


def _nothing(b: Beliefs, found: Found) -> tuple[str, dict, Images]:
    other = len(found.unplaced) + len(found.gone)
    text = f"Nothing is placed in map as of {iso(b.now)}" + (f"; {other} things have no place in map or are gone (recall id= gives each)." if other else ".")
    return text, {"form": "map", "time": iso(b.now), "frame": MAP, "image": None, "drawn": [], "unplaced": found.unplaced,
                  "gone": [{"id": h} for h, _ in found.gone], "spaces": found.spaces}, ()


def draw(b: Beliefs, near: str | None = None, radius_m: float | None = None) -> tuple[str, dict, Images]:
    """The reply text, its data and the one image (media type, bytes) of the map centred on `near` (`self`, a thing or a look; none: you,
    else the middle of everything in map), `radius_m` around it (none: all of it), as of `b.now`. It draws the world frame of its centre:
    `map`, or the frame the robot's latest pose names (a loop's odometry `pose`, say), and the text names any frame but `map`."""
    centre = resolve(b, near)
    found = _found(b, centre.frame if centre is not None else MAP)
    if centre is None:
        if not found.placed and not found.outlines:
            return _nothing(b, found)
        centre = Centre(None, None, _middle(found), None)
    posed = posed_in(b, centre.frame)
    things = [shape(centre, handle, box, DYNAMICS[b.things[handle].dynamics]) for handle, box in found.placed]
    rooms = [shape(centre, handle, box, TEAL, space=True) for handle, box in found.outlines]
    ghosts = [replace(shape(centre, handle, box, GONE), sigma_m=0.0) for handle, box in found.gone]                 # their doubt is not drawn
    robot = _robot(b, centre, posed[-1]) if posed else None
    reach, low, high = _extent([*things, *rooms, *ghosts], posed, centre, robot)
    radius = radius_m if radius_m is not None else max(max(reach, (high - low) / 2.0) + scene.PAD_M, scene.MIN_SPAN_M / 2.0)
    inside = {kind: [s for s in shapes if _in(s, radius)] for kind, shapes in (("things", things), ("rooms", rooms), ("ghosts", ghosts))}
    _, low, high = _extent([s for shapes in inside.values() for s in shapes], posed, centre, robot)
    layout = Layout(centre, radius, low, high)
    views = views_of(b, centre.frame)
    canvas, labelled = paint(b, layout, posed, views, inside["things"], inside["rooms"], inside["ghosts"], robot)
    d = Drawn(sorted((*inside["things"], *inside["rooms"]), key=lambda s: (s.distance, s.handle)), sorted(inside["ghosts"], key=lambda s: (s.distance, s.handle)),
              [s.handle for s in (*things, *rooms) if s not in (*inside["things"], *inside["rooms"])], [s for s in ghosts if s not in inside["ghosts"]],
              labelled, bool(views), bool(latest_views(b, centre.frame)), bool(posed))
    return _text(b, found, layout, radius_m is not None, d), _data(b, found, layout, canvas, d), (("image/png", canvas.png()),)
