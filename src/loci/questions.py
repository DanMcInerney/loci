"""Questions (BUILD-PLAN §1.2, §1.4, §2.14): recall's forms.

The form is the first key present in the order of `contract.RECALL_FORMS`: id, brief, route, self, distance, looks, changes_since,
stale, coverage, near, what, in. The other present keys filter it where the table allows, and are refused with `invalid_recall` where
they cannot (edge rule E8). `as_of`, `known_at` and `limit` go with every form. Whenever `near` is present, items sort nearest first.
`ANSWERS` holds one function per form: it returns the reply's text and the form's own `data` keys, and `answer` adds what every form
has (`form`, `now`, `as_of`, `known_at`) and clips the text. `distance` and `looks` are answered in `measure`."""
from __future__ import annotations

import math
import re
from collections.abc import Callable, Collection

from . import brief as brief_module
from . import cones, identities, measure, placement, replies, stamps, words
from .asking import (
    NEAR_FORMS,
    Target,
    Unplaced,
    distance_to,
    far,
    form_of,
    matching,
    refuse,
    resolve_thing,
    seconds,
    target,
)
from .claims import MAP, SELF
from .contract import LIMIT, TEXT_MAX
from .derive import Beliefs
from .replies import (
    TRACK_POINTS,
    clock,
    detail_dict,
    detail_text,
    event_dict,
    event_phrase,
    human,
    iso,
    num,
    order_things,
    pos_dict,
    thing_dict,
    thing_line,
)
from .space import BLOCKED_WORDS, P_BLOCKS

Answer = Callable[[Beliefs, dict, int], tuple[str, dict]]     # (beliefs, the question's keys, limit) -> (text, the form's data keys)

NEAR_RADIUS_M = 5.0             # `near`'s default radius, and the brief's "around you"
NOTES_MAX = 3                   # matching notes after the things of a `what`; a thing's own notes unless `limit` says


def _near_filter(b: Beliefs, keys: dict) -> tuple[Target | None, float, str | None] | None:
    """The `near` of a question as (centre, radius, why), or None when the question has none. The centre is None, and `why` says why,
    for a `near` with no place to measure from (a lat/lon with nothing to be measured against, `self` before any pose): nothing is
    near it."""
    if "near" not in keys:
        return None
    radius = float(keys.get("radius_m", NEAR_RADIUS_M))
    found = target(b, keys["near"], "near", radius)
    if isinstance(found, Unplaced):
        if found.handle:
            raise refuse(f"{found.handle} has no known position to be near", "near.id", NEAR_FORMS)
        return None, radius, found.reason
    return found, radius, None


def _inside(b: Beliefs, keys: dict) -> set[str] | None:
    """The things inside the space of an `in` filter; None without one."""
    if "in" not in keys:
        return None
    return set(b.core.spaces.contents(resolve_thing(b, keys["in"], "recall.in")))


# --- the reply ----------------------------------------------------------------------------------------------------------------

def _listed(head: str, lines: list[str], items: list[dict], total: int, limit: int) -> tuple[str, dict]:
    """A list answer: the text and the `items` and `more` data keys."""
    return replies.listing(lines, total, limit, head, "in= / near="), {"items": items, "more": max(0, total - limit)}


def answer(b: Beliefs, question: dict) -> tuple[str, dict]:
    """The reply text and `data` for a recall question; raises LociError(invalid_recall, ...) for a question that does not hold
    together, and unknownthing for a handle or name that names no thing. The schema (`contract.RECALL`) has checked the question's
    keys and types: every caller validates with it first."""
    form, keys = form_of(question)
    text, fields = ANSWERS[form](b, keys, keys.get("limit", LIMIT))
    data: dict = {"form": form, "now": iso(b.now)}
    if "as_of" in keys:
        as_of = keys["as_of"]
        data["as_of"] = iso(as_of) if isinstance(as_of, (int, float)) else str(as_of)
    if "known_at" in keys:
        data["known_at"] = str(keys["known_at"])
    data.update(fields)
    if len(text) > TEXT_MAX:
        text = text[:TEXT_MAX - 1].rsplit("\n", 1)[0] + "\n..."
    return text, data


def _things(b: Beliefs, handles: list[str], limit: int, head: str, centre: Target | None = None) -> tuple[str, dict]:
    shown = handles[:limit]
    distances = {handle: distance_to(b, centre, handle) for handle in shown} if centre else {}
    return _listed(head, [thing_line(b, h, distances.get(h)) for h in shown], [thing_dict(b, h, distances.get(h)) for h in shown],
                   len(handles), limit)


def _noted(b: Beliefs, handle: str, limit: int) -> tuple[str, dict]:
    """A thing's notes (`cones.notes_of`) as the lines after its answer and the keys they add to its THING_DETAIL; nothing without one."""
    notes = cones.notes_of(b, handle)
    if not notes:
        return "", {}
    shown = [(claim, b.looks.look(claim.look or claim.run)) for claim in notes[:limit]]
    lines = [f"{b.looks.called(look)}, {clock(claim.t, b.now)}: {claim.value[:brief_module.NOTE_CHARS]}" for claim, look in shown]
    return "\n" + replies.listing(lines, len(notes), limit, "Notes from looks that had it in view:", "as_of="), {
        "notes": [{"note": claim.value, "time": iso(claim.t), "look": claim.look or claim.run} for claim, _ in shown],
        "notes_more": max(0, len(notes) - limit)}


def _id(b: Beliefs, keys: dict, limit: int) -> tuple[str, dict]:
    handle = resolve_thing(b, keys["id"], "recall.id")
    notes, fields = _noted(b, handle, keys.get("limit", NOTES_MAX))
    return detail_text(b, handle) + notes, {"items": [{**detail_dict(b, handle), **fields}], "more": 0}


def _brief(b: Beliefs, keys: dict, limit: int) -> tuple[str, dict]:
    return brief_module.brief(b, keys.get("limit"), NEAR_RADIUS_M)


def _in(b: Beliefs, keys: dict, limit: int) -> tuple[str, dict]:
    space = resolve_thing(b, keys["in"], "recall.in")
    handles = order_things(b, b.core.spaces.contents(space))
    return _things(b, handles, limit, f"{space} holds {len(handles)} thing(s) now." if handles else f"Nothing is known in {space}.")


def _near(b: Beliefs, keys: dict, limit: int) -> tuple[str, dict]:
    found = _near_filter(b, keys)
    centre, radius, unplaced = found if found else (None, NEAR_RADIUS_M, None)
    within = _inside(b, keys)
    ranked = []
    for handle in b.things:
        d = distance_to(b, centre, handle)
        if d is not None and d <= radius and handle != (centre.handle if centre else None) and (within is None or handle in within):
            ranked.append((d, handle))
    around = {handle for _, handle in ranked}
    matched = matching(b, keys["what"], "recall.what", around) if "what" in keys else None
    if matched is not None:
        ranked = [(d, handle) for d, handle in ranked if handle in matched.handles]
    handles = [handle for _, handle in sorted(ranked)]
    where = "that point" if centre is None or centre.handle is None else centre.handle
    if handles:
        head = f"{len(handles)} thing(s) within {radius:g} m of {where}" + (f" match {matched.says}" if matched and matched.partial else "") + ", nearest first."
    elif unplaced:                                      # no place to measure from: say so, not that the map is empty
        head = f"near cannot be placed: {unplaced}."
    elif around:                                        # `what` emptied it: the agent must not take the map for empty
        head = f'No thing within {radius:g} m of {where} matches "{keys["what"]}".'
    else:
        head = f"Nothing is known within {radius:g} m of {where}."
    text, data = _things(b, handles, limit, head, centre)
    if matched is None or not around or (handles and not matched.partial):
        return text, data
    return _with_inventory(b, text, data, keys["what"], around, f"within {radius:g} m of {where}", handles, centre)


def _with_inventory(b: Beliefs, text: str, data: dict, query: str, pool: Collection[str], scope: str, found: list[str], centre: Target | None) -> tuple[str, dict]:
    """A search's reply when it found nothing or only part of its words, with what else `pool` holds (`words.inventory`), as much as
    the reply has room for, nearest `centre` first."""
    answered = set(found)
    rest = order_things(b, [handle for handle in pool if handle not in answered])
    if found and not rest:
        return text, data
    listed, held = words.inventory([b.things[handle] for handle in rest], query, lambda handle: far(distance_to(b, centre, handle)), scope,
                                   TEXT_MAX - len(text) - 1, other=bool(found))
    return f"{text}\n{listed}", {**data, "inventory": held}


def _what(b: Beliefs, keys: dict, limit: int) -> tuple[str, dict]:
    inside = _inside(b, keys)
    matched = matching(b, keys["what"], "recall.what", inside)
    handles = matched.handles
    wanted = identities.tokens(keys["what"])
    exact = [h for h in handles if identities.tokens(b.things[h].kind) == wanted]
    order = order_things(b, handles)
    handles = [*(h for h in order if h in exact), *(h for h in order if h not in exact)]
    notes = [c for c in reversed(b.core.ident.notes()) if set(wanted) <= set(identities.tokens(c.value))][:NOTES_MAX]
    said = matched.says if matched.partial else f'"{keys["what"]}"'
    head = f"{len(handles)} thing(s) match {said}." if handles else f'No thing matches "{keys["what"]}"' + ("; notes do." if notes else ".")
    text, data = _things(b, handles, limit, head)
    data["items"].extend({"note": c.value, "time": iso(c.t)} for c in notes)
    text += "".join(f"\nNote ({clock(c.t, b.now)}): {c.value}" for c in notes)
    if handles and not matched.partial:
        return text, data
    pool = b.things.keys() if inside is None else inside & b.things.keys()
    scope = "remembered" if inside is None else f"in {resolve_thing(b, keys['in'], 'recall.in')}"
    robot = target(b, SELF, "near")
    return _with_inventory(b, text, data, keys["what"], pool, scope, handles, robot if isinstance(robot, Target) else None)


def _changes(b: Beliefs, keys: dict, limit: int) -> tuple[str, dict]:
    since = stamps.seconds(stamps.parse(keys["changes_since"], "recall.changes_since"))
    found = _near_filter(b, keys)
    centre, radius, _ = found if found else (None, NEAR_RADIUS_M, None)
    within = _inside(b, keys)
    space = resolve_thing(b, keys["in"], "recall.in") if "in" in keys else None
    events = []
    for e in reversed(b.core.events):
        if e.t <= since:
            continue
        if space is not None and e.thing not in (within or ()) and not (
                b.core.spaces.believed_in(e.thing, space, e.t) or b.core.spaces.believed_in(e.thing, space, math.nextafter(e.t, math.inf))):
            continue
        d = distance_to(b, centre, e.thing) if found else None
        if found and (d is None or d > radius):
            continue
        events.append((d if d is not None else math.inf, e))
    matched = matching(b, keys["what"], "recall.what", {e.thing for _, e in events}) if "what" in keys else None
    if matched is not None:
        events = [(d, e) for d, e in events if e.thing in matched.handles]
    if found:
        events.sort(key=lambda pair: pair[0])
    shown = [e for _, e in events[:limit]]
    head = (f"{len(events)} change(s) since {clock(since, b.now)}" + (f" to things matching {matched.says}" if matched and matched.partial else "") + "."
            if events else f"No changes since {clock(since, b.now)}.")
    return _listed(head, [f"{clock(e.t, b.now)} {event_phrase(b, e, True)}" for e in shown], [event_dict(e) for e in shown], len(events), limit)


def _space_item(b: Beliefs, space: str, last: float | None, looked: int) -> dict:
    thing = b.things[space]
    item: dict = {"id": space, "kind": thing.kind}
    if thing.name:
        item["name"] = thing.name
    item.update(last_looked=iso(last) if last is not None else None, looked=looked)
    if last is not None:
        item["age_s"] = round(max(0.0, b.now - last))
    return item


def _spaces_in(b: Beliefs, keys: dict) -> set[str] | None:
    """The spaces an `in` filter keeps: that space and those whose chain reaches it."""
    if "in" not in keys:
        return None
    top = resolve_thing(b, keys["in"], "recall.in")
    return {s for s in b.core.spaces.spaces if s == top or top in b.core.spaces.ancestors(s)}


def _coverage(b: Beliefs, keys: dict, limit: int) -> tuple[str, dict]:
    kept = _spaces_in(b, keys)
    table = {s: v for s, v in b.core.spaces.coverage().items() if kept is None or s in kept}
    looked = sorted(((s, v) for s, v in table.items() if v[0] is not None), key=lambda i: (i[1][0], i[0]))
    never = sorted(s for s, v in table.items() if v[0] is None)
    rows = [(s, v[0], v[1]) for s, v in looked] + [(s, None, 0) for s in never]
    lines = [f"{s} {b.things[s].kind}: " + (f"last looked {human(b.now - last)} ago, {n} time(s)" if last is not None else "never looked")
             for s, last, n in rows[:limit]]
    head = f"Coverage of {len(rows)} space(s); {len(never)} never looked at." if rows else "No spaces are known."
    return _listed(head, lines, [_space_item(b, s, last, n) for s, last, n in rows[:limit]], len(rows), limit)


def _stale(b: Beliefs, keys: dict, limit: int) -> tuple[str, dict]:
    age = seconds(keys["stale"], "recall.stale")
    found = _near_filter(b, keys)
    centre, radius, _ = found if found else (None, NEAR_RADIUS_M, None)
    cut = b.now - age
    kept = _spaces_in(b, keys)
    within = _inside(b, keys)
    rows: list[tuple[float, float, str, dict, str]] = []                       # (never first, time, handle, item, line)
    coverage = b.core.spaces.coverage()
    for space, (last, n) in coverage.items():
        if (last is None or last < cut) and (kept is None or space in kept):
            line = f"{space} {b.things[space].kind}: " + ("never looked" if last is None else f"last looked {human(b.now - last)} ago, {n} time(s)")
            rows.append((0.0 if last is None else 1.0, last or 0.0, space, _space_item(b, space, last, n), line))
    for handle, thing in b.things.items():
        if handle in coverage or not thing.seen or thing.dynamics == "fixed" or b.core.presence[handle].checked >= cut:
            continue
        if within is not None and handle not in within:
            continue
        p = b.p_present(handle)
        line = f"{handle} {thing.kind}: last seen {human(b.now - thing.seen[-1].t)} ago, present {p:.2f}, {replies.where(b, handle)}"
        rows.append((1.0, thing.seen[-1].t, handle, thing_dict(b, handle), line))
    if found:
        rows = [r for r in rows if far(distance_to(b, centre, r[2])) <= radius]
    matched = matching(b, keys["what"], "recall.what", {r[2] for r in rows}) if "what" in keys else None
    if matched is not None:
        rows = [r for r in rows if r[2] in matched.handles]
    if found:
        rows.sort(key=lambda r: (far(distance_to(b, centre, r[2])), r[1]))
    else:
        rows.sort(key=lambda r: (r[0], r[1], r[2]))
    head = (f"{len(rows)} not checked for {human(age)}" + (f", matching {matched.says}" if matched and matched.partial else "") + "."
            if rows else f"Everything was checked within {human(age)}.")
    return _listed(head, [r[4] for r in rows[:limit]], [r[3] for r in rows[:limit]], len(rows), limit)


# --- routes and the agent itself -----------------------------------------------------------------------------------------------

def _blocked_by(b: Beliefs, node: str) -> list[str]:
    """Why a node blocks a route now: its state's words, or a thing present enough that holds a `blocks` claim on it."""
    reasons = []
    state = b.core.states.get(node)
    if state is not None and BLOCKED_WORDS & set(re.findall(r"[a-z]+", state.value)):
        reasons.append(state.value)
    blockers = b.memo("blockers", b.core.spaces.blockers)
    reasons.extend(f"blocked by {h}" for h in blockers.get(node, ()) if (b.p_present(h) or 0.0) >= P_BLOCKS)
    return reasons


def _route(b: Beliefs, keys: dict, limit: int) -> tuple[str, dict]:
    route = keys["route"]
    ends = []
    for side in ("from", "to"):
        ref = route[side]
        if ref == "self":
            region = b.core.spaces.regions[-1].target if b.core.spaces.regions else None
            if region is None:
                raise refuse("self has no region to start a route from", f"route.{side}", ["a region claim first, or a handle or name"])
            ref = region
        ends.append(resolve_thing(b, ref, f"recall.route.{side}"))
    nodes = [b.core.spaces.node_of(h) for h in ends]
    path = b.core.spaces.route(nodes[0], nodes[1], lambda n: bool(_blocked_by(b, n))) if None not in nodes else []
    blocked = [n for n in path if _blocked_by(b, n)]
    is_open = bool(path) and not blocked
    out, listing = [], []
    for node in path:
        thing, state = b.things[node], b.core.states.get(node)
        item: dict = {"id": node, "kind": thing.kind, "blocked": node in blocked}
        if state is not None:
            item["state"] = {"value": state.value, "since": iso(state.since), "checked": iso(state.checked)}
        out.append(item)
        note = f" ({state.value} since {clock(state.since, b.now)}, checked {clock(state.checked, b.now)})" if state else ""
        listing.append(node + note + (" BLOCKED" if node in blocked else ""))
    head = f"Route {ends[0]} -> {ends[1]}: "
    text = head + (", ".join(listing) + ". " + ("Open." if is_open else "No open route known.") if path
                   else "no connection known between them. No open route known.")
    return text, {"path": out, "blocked": blocked, "open": is_open}


def _spread(poses: list, count: int) -> list:
    """At most `count` of the poses, evenly spaced over the whole track, oldest first, the latest always among them."""
    chosen = poses[::max(1, math.ceil(len(poses) / count))]
    if poses and chosen[-1] is not poses[-1]:
        chosen = [*chosen[:count - 1], poses[-1]] if len(chosen) >= count else [*chosen, poses[-1]]
    return chosen


def _track_line(b: Beliefs, poses: list, count: int) -> str:
    """The driven path as text: `count` of its points, each with its clock time, x, y and yaw (a frame other than the map is named)."""
    chosen = _spread(poses, count)
    points = [f"{clock(p.t, b.now)} " + ("" if p.frame == MAP else f"{p.frame} ") + f"({p.x:.1f}, {p.y:.1f})"
              + (f" yaw {p.heading:.0f}" if p.heading is not None else "") for p in chosen]
    return f"Track ({len(chosen)} of {len(poses)} points, oldest first): " + "; ".join(points) + "."


def _self(b: Beliefs, keys: dict, limit: int) -> tuple[str, dict]:
    core = b.core
    poses, runs = core.geo.track, core.spaces.region_runs()
    if not poses and not runs:
        return ("You have not said where you are yet (give a pose or region in remember).",
                {"items": [], "more": 0, "pose": None, "region": None, "track": []})
    parts = []
    data: dict = {"pose": None, "region": runs[-1]["space"] if runs else None}
    if poses:
        data["pose"], where = replies.you(b, poses[-1])
        parts.append(f"You were at {where} {replies.ago(b.now - poses[-1].t)}")
    if runs:
        parts.append(("in " if parts else "You were in ") + f"{runs[-1]['space']} since {clock(runs[-1]['from'], b.now)}")
    travelled = placement.travelled(poses)
    data["distance_m"] = {frame: num(total) for frame, total in travelled.items()}
    lines = [", ".join(parts) + "."]
    if travelled:
        lines.append("Travelled " + ", ".join(f"{total:.1f} m in {frame}" for frame, total in travelled.items()) + ".")
    shown = runs[-limit:]
    if shown:
        lines.append("Regions: " + ", ".join(f"{r['space']} ({clock(r['from'], b.now)}-" + (clock(r["to"], b.now) if r["to"] else "now") + ")"
                                              for r in shown) + ".")
    if poses:
        lines.append(_track_line(b, poses, limit))
    data["track"] = [{**pos_dict(b, placement.Est(p.t, p.run, p.frame, p.x, p.y, p.z, p.sigma)), "time": iso(p.t)} for p in _spread(poses, TRACK_POINTS)]
    items = [{"space": r["space"], "from": iso(r["from"]), "to": iso(r["to"]) if r["to"] else None} for r in shown]
    return "\n".join(lines), {"items": items, "more": max(0, len(runs) - len(shown)), **data}


ANSWERS: dict[str, Answer] = {
    "id": _id, "brief": _brief, "route": _route, "self": _self, "distance": measure.distance, "looks": measure.looks,
    "changes_since": _changes, "stale": _stale, "coverage": _coverage, "near": _near, "what": _what, "in": _in}
