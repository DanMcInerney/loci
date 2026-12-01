"""The brief (BUILD-PLAN §2.13) and the recheck list (§2.3, §2.7): the answer to "where am I, what is around, what changed, what
should I look at again", for an agent that has lost its context.

At most `BRIEF_MAX` characters of text in fixed sections, each omitted when empty. It holds no record times, so for one record and
one `as_of` it is byte for byte the same every time."""
from __future__ import annotations

import math
from collections import Counter

from . import identities
from .claims import MAP, is_world
from .derive import Beliefs
from .persistence import P_GONE, P_SURE
from .replies import (
    BRIEF_AROUND,
    BRIEF_CHANGES,
    RECHECK_MAX,
    ago,
    clock,
    event_dict,
    event_phrase,
    hint_dict,
    iso,
    num,
    order_things,
    thing_dict,
    you,
)

BRIEF_MAX = 1_500               # characters in the brief's text
NOTE_CHARS = 600                # characters of the last note the brief quotes


def _count(count: int, noun: str) -> str:
    return f"{count} {noun}" + ("" if count == 1 else "s")


def _times(count: int) -> str:
    return {1: "once", 2: "twice"}.get(count, f"{count} times")


def recheck(b: Beliefs) -> list[dict]:
    """What to look at again: open conflicts (newest first), then non-fixed things that may be gone (presence between `P_GONE` and
    `P_SURE`) seen at least twice, the most seen first and, among those, the longest unseen."""
    found: list[dict] = []
    listed: set[str] = set()
    for c in sorted((c for c in b.core.conflicts if c.open and c.thing in b.things), key=lambda c: -c.t):
        if c.thing not in listed:
            listed.add(c.thing)
            found.append({"id": c.thing, "kind": b.things[c.thing].kind, "why": f"position outlier at {clock(c.t, b.now)}",
                          "conflict": "position_outlier", "time": iso(c.t)})
    unsure = []
    for handle, presence in b.core.presence.items():
        p, thing = presence.at(b.now), b.things[handle]
        if p is not None and P_GONE <= p < P_SURE and thing.dynamics != "fixed" and len(thing.runs) >= 2 and handle not in listed:
            unsure.append((-len(thing.runs), thing.seen[-1].t, handle, p, presence.absent_since))
    for _, last, handle, p, absent in sorted(unsure):
        why = f"absent {_times(absent)}, present {p:.2f}" if absent else f"last seen {ago(b.now - last)}, present {p:.2f}"
        found.append({"id": handle, "kind": b.things[handle].kind, "why": why, "p_present": num(p), "absent": absent})
    return found[:RECHECK_MAX]


def placed_in_map(b: Beliefs) -> bool:
    """Whether the map picture has something to draw at `b.now`: a look's body in a world frame (the geo's track: `map`, or a frame the
    robot's poses name, which the picture then draws around it) or a thing's place in `map` (`Track.place`), the same readings `around`
    makes of the robot and the things."""
    return any(is_world(pose.frame) for pose in b.core.geo.track) or any(track.place(b.now, MAP) is not None for track in b.core.tracks.values())


def around(b: Beliefs, radius: float) -> list[tuple[str, float | None]]:
    """The region's contents, then what is within `radius` of the latest pose, without repeats, each with its distance from that
    pose when both are placed in one frame. Things believed gone are left out."""
    core = b.core
    pose = core.geo.track[-1] if core.geo.track else None
    region = core.spaces.regions[-1].target if core.spaces.regions else None
    handles = order_things(b, core.spaces.contents(region)) if region else []
    distances: dict[str, float] = {}
    if pose is not None:
        for handle, track in core.tracks.items():
            place = track.place(b.now, pose.frame)
            if place is not None:
                distances[handle] = math.hypot(place.x - pose.x, place.y - pose.y)
        handles += [h for h in sorted((h for h, d in distances.items() if d <= radius), key=distances.__getitem__) if h not in handles]
    return [(h, distances.get(h)) for h in handles if (b.p_present(h) is None or b.p_present(h) >= P_GONE)]


def _around_text(b: Beliefs, handle: str, distance: float | None) -> str:
    thing, p = b.things[handle], b.p_present(handle)
    parts = [f"{handle} {thing.kind}"]
    if distance is not None:
        parts.append(f"{distance:.1f} m")
    if p is not None:
        parts.append(f"present {p:.2f}")
    if thing.seen:
        parts.append(f"seen {ago(b.now - thing.seen[-1].t)}")
    state = b.core.states.get(handle)
    if state is not None:
        parts.append(f"{state.value} since {clock(state.since, b.now)}")
    return ", ".join(parts)


def brief(b: Beliefs, limit: int | None = None, radius: float = 5.0) -> tuple[str, dict]:
    """The brief as `(text, data)`: the data keys of a recall's `brief` form, `more` last. `limit`, when given, also caps each list
    section."""
    core = b.core

    def cap(size: int) -> int:
        return min(size, limit) if limit else size

    sections: dict[str, tuple[str, list[str]]] = {}
    data: dict = {}
    pose = core.geo.track[-1] if core.geo.track else None
    region = core.spaces.regions[-1] if core.spaces.regions else None
    if pose is not None or region is not None:
        mine: dict = {}
        parts = []
        if pose is not None:
            mine, where = you(b, pose)
            parts.append((where, pose.t))
        if region is not None:
            mine["region"] = region.target
            parts.append((f"in {region.target}", region.t))
        moment = max(t for _, t in parts)
        mine["age_s"] = round(max(0.0, b.now - moment))
        data["you"] = mine
        if len({ago(b.now - t) for _, t in parts}) == 1:
            text = ", ".join(part for part, _ in parts) + f", {ago(b.now - moment)}."
        else:
            text = ", ".join(f"{part} ({ago(b.now - t)})" for part, t in parts) + "."
        sections["you"] = ("You: ", [text])
    notes = core.ident.notes()
    if notes:
        note = max(notes, key=lambda claim: claim.recorded_at)      # the agent's current thinking, whichever look it cites
        data["note"] = {"time": iso(note.t), "text": note.value}
        sections["note"] = (f"Last note ({clock(note.t, b.now)}): ", [note.value[:NOTE_CHARS]])
    nearby = around(b, radius)[:cap(BRIEF_AROUND)]
    data["around"] = [thing_dict(b, handle, d) for handle, d in nearby]
    if nearby:
        sections["around"] = ("Around you: ", [_around_text(b, handle, d) for handle, d in nearby])
    changes = [e for e in reversed(core.events) if e.kind != "appeared"][:cap(BRIEF_CHANGES)]
    data["changes"] = [event_dict(e) for e in changes]
    if changes:
        sections["changes"] = ("Changed lately: ", [f"{clock(e.t, b.now)} {event_phrase(b, e)}" for e in changes])
    again = recheck(b)[:cap(RECHECK_MAX)]
    data["recheck"] = again
    if again:
        sections["recheck"] = ("Recheck: ", [f"{item['id']} ({item['why']})" for item in again])
    duplicates = b.hints()[:3]
    data["hints"] = [hint_dict(h) for h in duplicates]
    if duplicates:
        sections["hints"] = ("Hints: ", [f"{h.a} possible same as {h.b}." for h in duplicates])
    held = [thing for handle, thing in b.things.items() if handle not in core.spaces.spaces]
    kinds = sorted(Counter(identities.noun(t.kind) or t.kind for t in held).items(), key=lambda item: (-item[1], item[0]))
    data["memory"] = {"things": len(held), "kinds": dict(kinds), "spaces": len(core.spaces.spaces), "observations": b.runs()}
    if core.claims:
        data["memory"]["since"] = iso(core.claims[0].t)
        top = ", ".join(f"{word} {count}" for word, count in kinds[:3]) + (", ..." if len(kinds) > 3 else "")
        sections["memory"] = ("Memory: ", [f"{_count(len(held), 'thing')}" + (f" ({top})" if kinds else "") + f", {_count(len(core.spaces.spaces), 'space')}, "
                                           f"{_count(b.runs(), 'observation')} from {iso(core.claims[0].t)}."])
    else:
        sections["memory"] = ("Memory: ", ["nothing remembered yet."])
    if placed_in_map(b):
        data["map"] = True
        sections["map"] = ("Map: ", ["view map=true draws it from above and two sides."])
    text, data["more"] = _fit(f"Now {iso(b.now)}.", sections, data)
    return text, data


def _fit(head: str, sections: dict[str, tuple[str, list[str]]], data: dict) -> tuple[str, int]:
    """The text within `BRIEF_MAX` and the number of list items left out: while it is too long, the longest list loses its last item
    (and `data` loses it too)."""
    def render() -> str:
        return "\n".join([head, *(label + ("; ".join(items) if name not in ("you", "note", "memory", "map") else items[0])
                                  for name, (label, items) in sections.items())])
    more = 0
    while len(render()) > BRIEF_MAX:
        name = max((k for k in ("around", "changes", "recheck", "hints") if k in sections and len(sections[k][1]) > 1),
                   key=lambda k: len(sections[k][1]), default=None)
        if name is None:
            break
        sections[name][1].pop()
        data[name].pop()
        more += 1
    return render()[:BRIEF_MAX], more
