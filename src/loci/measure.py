"""Measures (LEDGER-AND-MENTAL-MAP.md §3.1): `recall`'s `distance` and `looks` forms, and the three states of a place.

`distance`: two things, centre to centre and box to box, each with its doubt; 3D when both centres have a height, horizontal
otherwise; the horizontal centre-to-centre distance is always given too (maps and floor plans measure along the ground). `looks`:
the looks in a time window, or those whose cones held a place or that annotated a thing, newest first, with the state of the place. A place is in one of three states, and silence is never "clear":
- clear: it lies in a corridor the agent stated `free` at the latest look, and no believed thing holds it;
- no recorded thing: some look's cone held it, nothing believed holds it, and it is not clear. Occlusion is unknown, so the looks
  to open are listed;
- unknown: no look's cone ever held it.
A place a believed thing's 95% shell holds answers with that thing instead. A cone says a place was in a sensor's view, never that it
was seen. The logic is plain functions over `Look`, `Box` and `Target` values, so it needs no place to be tested; `distance` and `looks`
read them out of the beliefs."""
from __future__ import annotations

import math
from collections.abc import Iterable
from dataclasses import dataclass

from . import asking, cones, geometry, placement, stamps
from .asking import Target, Unplaced, refuse, resolve_thing
from .claims import VIEW, WGS84
from .derive import Beliefs
from .errors import LociError
from .geometry import Box
from .looks import Look
from .persistence import P_GONE
from .replies import clock, iso, listing, num, thing_line

CLEAR, UNRECORDED, UNKNOWN, THING = "clear", "no_recorded_thing", "unknown", "thing"
FILES_SHOWN = 3                 # file names a look's line names


# --- a place, and what held it ---------------------------------------------------------------------------------------------------

@dataclass(frozen=True, slots=True)
class Cover:
    """A look whose cones held a target, and the sensors whose cones they were."""
    look: Look
    sensors: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class State:
    """Which state a place is in (`name`), the thing that holds it, or the look whose corridor says it is clear."""
    name: str
    thing: str | None = None
    corridor: Look | None = None


def covering(looks: Iterable[Look], target: Target) -> list[Cover]:
    """The looks, in the target's frame, whose cones held it or any point within its radius (`geometry.reaches`: a target with no height is
    tried on the floor and at each sensor's own height)."""
    found = []
    for look in looks:
        if look.frame != target.frame:
            continue
        held = [view.sensor for view in look.views if geometry.reaches(view.cone(), target.point, target.z_known, target.radius_m)]
        if held:
            found.append(Cover(look, tuple(dict.fromkeys(held))))
    return found


def holder(target: Target, shells: Iterable[tuple[str, Box]]) -> str | None:
    """The believed thing whose 95% shell (its body grown by `R95` times its doubt at its last sighting, see `cones.believed`) holds the
    target's centre; the nearest if several."""
    best: tuple[float, str] | None = None
    for handle, box in shells:
        if box.frame != target.frame:
            continue
        gap = geometry.point_gap(box, target.point, target.z_known)
        if gap <= placement.R95 * box.sigma_m and (best is None or (gap, handle) < best):
            best = (gap, handle)
    return best[1] if best else None


def state_of(target: Target, latest: Look | None, covers: list[Cover], shells: Iterable[tuple[str, Box]]) -> State:
    """The target's state, given `latest` (the latest look at or before the question's time), the looks that covered it and the
    believed things. Only the latest look's corridors count: free space is what the agent last said, and an older statement is
    not renewed by silence."""
    thing = holder(target, shells)
    if thing is not None:
        return State(THING, thing)
    if latest is not None and latest.frame == target.frame and any(
            geometry.in_corridor(c.start, c.yaw_deg, c.length_m, c.width_m, target.point) for c in latest.free):
        return State(CLEAR, corridor=latest)
    return State(UNRECORDED if covers else UNKNOWN)


# --- the gap between two things --------------------------------------------------------------------------------------------------

@dataclass(frozen=True, slots=True)
class Gap:
    """Centre to centre and box to box (None without two bodies), each with its doubt, horizontal unless 3D; `level_m` is the centre to
    centre distance along the ground whether or not both have a height (it equals `centre_m` when they do not), with `centre_sigma_m`."""
    centre_m: float
    centre_sigma_m: float
    box_m: float | None
    box_sigma_m: float | None
    horizontal: bool
    level_m: float


def gap_between(a: Box, b: Box) -> Gap:
    """The gap between two boxes in one frame: 3D when both centres have a height, else horizontal. The centres' doubt is both places'
    doubts together (`hypot`: exact for the part of the error along the line between them); the boxes' is sampled
    (`geometry.box_gap_doubt`), which also covers their yaw and size doubts."""
    three_d = a.z_known and b.z_known
    boxes = geometry.box_gap_doubt(a, b, three_d) or (None, None)
    return Gap(geometry.distance(a.centre, b.centre, three_d), math.hypot(a.sigma_m, b.sigma_m), *boxes, not three_d,
               geometry.distance(a.centre, b.centre, False))


def _digits(sigma: float) -> int:
    """The decimals a value with this doubt is worth (at least one, at most four)."""
    return 2 if sigma <= 0.0 else max(1, min(4, math.ceil(-math.log10(sigma))))


def _pm(value: float, sigma: float) -> str:
    """`2.3 m (+-0.3)`: the value to the digits its doubt allows."""
    digits = _digits(sigma)
    return f"{value:.{digits}f} m (+-{sigma:.{digits}f})"


def _who(handles: list[str]) -> str:
    return " and ".join(handles) + (" has" if len(handles) == 1 else " have")


def _fix(*frames: str) -> str:
    """What would bring places into one frame, for each frame that stands apart: a look with no pose, `wgs84` with no join."""
    fixes = []
    for frame in dict.fromkeys(frames):
        if frame.startswith(VIEW):
            look = frame.removeprefix(VIEW)
            fixes.append(f"give look {look} a pose with yaw_deg (remember with look={look} and pose), so its positions join the world frame")
        elif frame == WGS84:
            fixes.append("state a look in both frames (a pose with x, y, lat, lon and compass_deg), which joins map and wgs84")
    return "; ".join(fixes) or "state both in one frame (at with x, y and frame)"


def _gone(b: Beliefs, handle: str) -> str:
    """A caveat for a thing that is probably no longer where it was believed (presence below `P_GONE`), else nothing."""
    p = b.p_present(handle)
    return f" {handle} is probably gone (present {p:.2f})." if p is not None and p < P_GONE else ""


def _seen_at(b: Beliefs, handle: str) -> float | None:
    seen = b.things[handle].seen
    return seen[-1].t if seen else None


def _distance_text(b: Beliefs, keys: dict, sides: tuple[tuple[str, Box], tuple[str, Box]], gap: Gap, seen: list[float | None]) -> str:
    (one, _), (two, _) = sides
    head = f"At {clock(b.now, b.now)}, {one} was" if "as_of" in keys else f"{one} is"
    centre = f"{head} {_pm(gap.centre_m, gap.centre_sigma_m)} from {two}, centre to centre"
    if gap.horizontal:
        centre += f", horizontal (no height for {' and '.join(handle for handle, box in sides if not box.z_known)})"
    else:
        centre += f" ({gap.level_m:.{_digits(gap.centre_sigma_m)}f} m horizontal)"
    if gap.box_m is not None and gap.box_sigma_m is not None:
        boxes = f"{_pm(gap.box_m, gap.box_sigma_m)} box to box" + (", overlapping" if gap.box_m == 0.0 else "")
    else:
        need = "w and d, or r" if gap.horizontal else "w, d and h, or r"
        lacking = [handle for handle, box in sides if not geometry.has_body(box, not gap.horizontal)]
        boxes = f"no box to box ({_who(lacking)} no size: it needs {need})"
    last = " and ".join("never" if t is None else clock(t, b.now) for t in seen)
    return f"{centre}; {boxes}. Last seen {last}." + "".join(_gone(b, handle) for handle, _ in sides)


def _cannot(b: Beliefs, keys: dict, data: dict, reason: str, fix: str) -> tuple[str, dict]:
    """The answer when two things cannot be measured: unknown, why, and what would settle it."""
    data["unknown"] = f"{reason}. To settle it: {fix}."
    at = f" at {clock(b.now, b.now)}" if "as_of" in keys else ""
    return f"Unknown: the distance between {data['a']} and {data['b']}{at}. {data['unknown']}", data


def distance(b: Beliefs, keys: dict, limit: int) -> tuple[str, dict]:
    """The `distance` form: the reply text and the form's own `data` keys (`questions` adds `form`, `now`, `as_of` and `known_at`).
    Raises `invalid_recall` for two names of one thing and `unknown_thing` for a name that names no thing."""
    one, two = (resolve_thing(b, ref, f"recall.distance[{index}]") for index, ref in enumerate(keys["distance"]))
    if one == two:
        raise refuse(f"both names are {one}", "distance", ["two different things"])
    first, second = b.box(one), b.box(two)
    seen = [_seen_at(b, handle) for handle in (one, two)]
    data: dict = {"a": one, "b": two, "frame": None, "centre_m": None, "centre_sigma_m": None, "box_m": None, "box_sigma_m": None,
                  "horizontal": None, "horizontal_m": None,
                  "last_seen": {side: None if t is None else iso(t) for side, t in zip("ab", seen, strict=True)}}
    if first is None or second is None:
        missing = [handle for handle, box in ((one, first), (two, second)) if box is None]
        return _cannot(b, keys, data, f"{_who(missing)} no recorded position", "remember it with an at that has sigma_m")
    if first.frame != second.frame:
        return _cannot(b, keys, data, f"{one} is in frame {first.frame} and {two} in frame {second.frame}, and frames are never compared",
                       _fix(first.frame, second.frame))
    gap = gap_between(first, second)
    data.update(frame=first.frame, centre_m=num(gap.centre_m), centre_sigma_m=num(gap.centre_sigma_m), box_m=num(gap.box_m),
                box_sigma_m=num(gap.box_sigma_m), horizontal=gap.horizontal, horizontal_m=num(gap.level_m))
    return _distance_text(b, keys, ((one, first), (two, second)), gap, seen), data


# --- the looks of a place or a time ----------------------------------------------------------------------------------------------

@dataclass(frozen=True, slots=True)
class Entry:
    """One look in an answer: why it is listed (`how`: cone, annotated or time), the sensors whose cones held the target (else its
    files' sensors) and how far its body was from the target."""
    look: Look
    how: str
    sensors: tuple[str, ...]
    distance_m: float | None


def _time(spec: dict, key: str) -> float | None:
    if key not in spec:
        return None
    try:
        return stamps.seconds(stamps.parse(spec[key], f"recall.looks.{key}"))
    except LociError as error:
        raise refuse(error.message, f"looks.{key}", error.allowed) from None


def _spec(keys: dict) -> tuple[dict, float | None, float | None, float | None]:
    """The `looks` object, checked for what the schema cannot say: (the object, its radius, since, until)."""
    spec = keys["looks"]
    radius = spec.get("radius_m")
    if radius is not None and "near" not in spec:
        raise refuse("radius_m needs near", "looks.radius_m", ["near together with radius_m"])
    since, until = _time(spec, "since"), _time(spec, "until")
    if since is not None and until is not None and since > until:
        raise refuse("since is after until", "looks.since", ["a since that is not after until"])
    return spec, None if radius is None else float(radius), since, until


def _where(target: Target) -> str:
    return f"{target.frame} ({target.point[0]:.2f}, {target.point[1]:.2f}" + (f", {target.point[2]:.2f})" if target.z_known else ")")


def _state_line(b: Beliefs, target: Target | None, label: str, state: State, in_frame: bool) -> str:
    if target is None:
        return f"Unknown: {label}, so no camera cone can be tested. To settle it: remember it with an at that has sigma_m."
    if state.name == THING:
        line = thing_line(b, state.thing)                                                                  # type: ignore[arg-type]
        return (line if state.thing == target.handle else f"Held by a believed thing: {line}") + "."
    if state.name == CLEAR:
        free = state.corridor
        return (f"Clear at {label}: inside the corridor stated free at {free.id} ({clock(free.t, b.now)}), "     # type: ignore[union-attr]
                "and no believed thing holds it.")
    if state.name == UNRECORDED:
        return (f"No recorded thing at {label}: nothing believed holds it and no free space was stated there. "
                "Occlusion is unknown, so this is not clear: open a look with view.")
    fix = "look there (remember the sensor's files with the robot's pose)" if in_frame else _fix(target.frame)
    elsewhere = "" if in_frame else f" (no look is in frame {target.frame})"
    return f"Unknown at {label}: no look's camera cone ever held it{elsewhere}. To settle it: {fix}."


def _line(b: Beliefs, entry: Entry) -> str:
    names = [f.name for f in entry.look.files]
    shown = ", ".join(names[:FILES_SHOWN]) + (f" +{len(names) - FILES_SHOWN}" if len(names) > FILES_SHOWN else "") if names else "no files"
    named = "" if b.looks.named_alone(entry.look) else f"{entry.look.id} "             # the file names already name the look
    return (f"{named}{clock(entry.look.t, b.now)}: {shown}" + (f" [{', '.join(entry.sensors)}]" if entry.sensors else "")
            + (f", {entry.distance_m:.1f} m away" if entry.distance_m is not None else "") + (f" ({entry.how})" if entry.how != "time" else ""))


def _entries(b: Beliefs, lead: list[str], head: str, entries: list[Entry], limit: int) -> tuple[str, dict]:
    """The text (lead lines, head, the first `limit` entries, what was left out) and the data keys `looks` and `more`."""
    shown = entries[:limit]
    text = listing([_line(b, entry) for entry in shown], len(entries), limit, "\n".join([*lead, head]), "since / until")
    return text, {"looks": [{"id": e.look.id, "time": iso(e.look.t), "files": [f.name for f in e.look.files], "sensors": list(e.sensors),
                             "distance_m": num(e.distance_m), "how": e.how} for e in shown], "more": len(entries) - len(shown)}


def _file_sensors(look: Look) -> tuple[str, ...]:
    return tuple(dict.fromkeys(f.sensor for f in look.files if f.sensor))


def _timeline(b: Beliefs, window: list[Look], windowed: bool, limit: int) -> tuple[str, dict]:
    entries = [Entry(look, "time", _file_sensors(look), None) for look in window]
    head = (f"{len(entries)} look(s)" + (" in that time window" if windowed else "") + ", newest first:" if entries
            else "No look in that time window." if windowed else "No looks yet.")
    text, data = _entries(b, [], head, entries, limit)
    return text, {"target": None, "state": None, "thing": None, **data}


def _place(b: Beliefs, near: object, radius: float | None, window: list[Look], limit: int) -> tuple[str, dict]:
    found = asking.target(b, near, "looks.near", radius)
    if isinstance(found, Unplaced):
        target, label, handle = None, found.reason, found.handle
    else:
        target, handle = found, found.handle
        label = f"{handle}'s place {_where(target)}" if handle else _where(target)
    every = b.looks.all()
    covers = covering(every, target) if target is not None else []
    by_id = {cover.look.id: cover for cover in covers}
    annotated = {look.id for look in b.looks.citing(b.group(handle))} if handle is not None else set()
    entries = [Entry(look, "annotated" if look.id in annotated else "cone", by_id[look.id].sensors if look.id in by_id else _file_sensors(look),
                     geometry.distance(look.body.position, target.point, target.z_known)
                     if target is not None and look.body is not None and look.frame == target.frame else None)
               for look in window if look.id in annotated or look.id in by_id]
    state = State(UNKNOWN) if target is None else state_of(target, b.looks.latest(b.now), covers, cones.believed(b))
    in_frame = target is not None and any(look.frame == target.frame for look in every)
    entries.sort(key=lambda entry: entry.how != "annotated")           # the looks that annotated it come first: the cones of a doubtful place are many
    means = "in a camera's cone or annotated it" if handle is not None else "in a camera's cone"
    order = "annotated looks first, each group newest first" if handle is not None else "newest first"
    head = (f"{len(entries)} look(s) held it {means}, {order} (a cone is not a sighting; occlusion unknown):" if entries
            else f"No look held it {means}.")
    lead = _state_line(b, target, label, state, in_frame) + (_gone(b, handle) if handle is not None else "")
    text, data = _entries(b, [lead], head, entries, limit)
    shape = {} if target is None else {
        "frame": target.frame, "x": num(target.point[0]), "y": num(target.point[1]), "radius_m": num(target.radius_m),
        **({"z": num(target.point[2])} if target.z_known else {})}
    return text, {"target": {**({"id": handle} if handle else {}), **shape}, "state": state.name, "thing": state.thing, **data}


def looks(b: Beliefs, keys: dict, limit: int) -> tuple[str, dict]:
    """The `looks` form: the reply text and the form's own `data` keys (`questions` adds `form`, `now`, `as_of` and `known_at`).
    Raises `invalid_recall` for a question that does not hold together and `unknown_thing` for a name that names no thing."""
    spec, radius, since, until = _spec(keys)
    window = [look for look in reversed(b.looks.all()) if (since is None or look.t >= since) and (until is None or look.t <= until)]
    if "near" in spec:
        return _place(b, spec["near"], radius, window, limit)
    return _timeline(b, window, since is not None or until is not None, limit)
