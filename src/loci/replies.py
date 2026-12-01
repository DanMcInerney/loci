"""Replies (BUILD-PLAN §1.2, §2.12): the `data` shapes (THING, THING_DETAIL, POS, SEGMENT, EVENT, HINT, CONFLICT) and the lines of text
that say them. Times are ISO strings in UTC to the second; ages are seconds; positions are rounded to millimetres, degrees to 7
decimals and probabilities to 3; no number is Infinity or NaN (a fixed thing's persistence is null)."""
from __future__ import annotations

import math
import re
from datetime import UTC, datetime

from .contract import LIMIT, LIMIT_MAX
from .derive import Beliefs
from .hints import Hint
from .history import Event, usual
from .placement import R95, Conflict, Est, Place, Pose

RECHECK_MAX, BRIEF_AROUND, BRIEF_CHANGES = 10, 8, 5      # brief section sizes (the brief itself is in `brief`)
TRACK_POINTS = 50               # at most this many self-track points in `self`'s detail (even subsample plus the latest)
DETAIL_LIST = 50                # segments and events in a THING_DETAIL (the latest ones)


# --- numbers and times ---------------------------------------------------------------------------------------------------------

def num(value: float | None, digits: int = 3) -> float | None:
    return round(value, digits) if value is not None and math.isfinite(value) else None


def iso(t: float) -> str:
    return datetime.fromtimestamp(math.floor(t), UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def clock(t: float, now: float) -> str:
    """A time for a line of text: the time of day when it is today, else the date too."""
    moment = datetime.fromtimestamp(math.floor(t), UTC)
    return moment.strftime("%H:%M:%S" if moment.date() == datetime.fromtimestamp(now, UTC).date() else "%Y-%m-%d %H:%M:%S")


def human(seconds: float) -> str:
    seconds = max(0.0, seconds)
    if seconds < 90:
        return f"{seconds:.0f} s"
    if seconds < 5_400:
        return f"{seconds / 60:.0f} min"
    if seconds < 129_600:
        return f"{seconds / 3_600:.0f} h"
    return f"{seconds / 86_400:.0f} d"


def ago(seconds: float) -> str:
    return f"{human(seconds)} ago"


# --- data shapes ---------------------------------------------------------------------------------------------------------------

def pos_dict(b: Beliefs, place: Place | Est) -> dict:
    """POS: the frame, the place (x, y, z; lat, lon, alt in frame wgs84, and beside x, y, z on the map once a join fits the two
    frames) and its doubt with the 95% radius."""
    sigma = place.sigma
    out: dict = {"frame": place.frame}
    found = b.core.geo.lat_lon(place.frame, place.x, place.y, place.z)
    if place.frame != "wgs84" or not found:
        out.update(x=num(place.x), y=num(place.y))
        if place.z is not None:
            out["z"] = num(place.z)
    if found:
        out.update({key: num(value, 7 if key != "alt" else 3) for key, value in found.items()})
    out.update(sigma_m=num(sigma), within_m=num(R95 * sigma))
    return out


def you(b: Beliefs, pose: Pose) -> tuple[dict, str]:
    """The agent's pose as data (POS without `within_m`, with `time` and `yaw_deg` when it has one) and as text, `FRAME (x, y) yaw D`."""
    data = pos_dict(b, Est(pose.t, pose.run, pose.frame, pose.x, pose.y, pose.z, pose.sigma))
    data.pop("within_m")
    data["time"] = iso(pose.t)
    text = f"{pose.frame} {coords(b, pose)}"
    if pose.heading is not None:
        data["yaw_deg"] = num(pose.heading, 1)
        text += f" yaw {pose.heading:.0f}"
    return data, text


def _place_dict(b: Beliefs, place: Place) -> dict:
    return {**pos_dict(b, place), "since": iso(place.since), "estimates": place.estimates}


def segments(b: Beliefs, handle: str) -> list[dict]:
    """SEGMENT list: a movable or fixed thing's stays; a mobile thing's tracks (the latest point of each)."""
    track = b.core.tracks.get(handle)
    if track is None:
        return []
    found: list[tuple[float, dict]] = []
    if track.mobile:
        for points in track.points.values():
            start = 0
            for index in range(1, len(points) + 1):
                if index == len(points) or points[index].t - points[index - 1].t > track.gap_s:
                    run = points[start:index]
                    found.append((run[0].t, {"from": iso(run[0].t), "to": iso(points[index].t) if index < len(points) else None,
                                             "position": pos_dict(b, run[-1]), "estimates": len(run)}))
                    start = index
    else:
        for segs in track.segments.values():
            for index, seg in enumerate(segs):
                place = Place(seg.frame, seg.x, seg.y, seg.z, math.sqrt(seg.v), seg.t0, seg.n)
                found.append((seg.t0, {"from": iso(seg.t0), "to": iso(segs[index + 1].t0) if index + 1 < len(segs) else None,
                                       "position": pos_dict(b, place), "estimates": seg.n}))
    return [item for _, item in sorted(found, key=lambda pair: pair[0])]


def thing_dict(b: Beliefs, handle: str, distance: float | None = None) -> dict:
    """THING."""
    thing, core = b.things[handle], b.core
    p = b.p_present(handle)
    out: dict = {"id": handle, "aliases": thing.aliases, "kind": thing.kind}
    if thing.name:
        out["name"] = thing.name
    out.update(dynamics=thing.dynamics, p_present=num(p), seen=len(thing.runs))
    if thing.seen:
        out.update(last_seen=iso(thing.seen[-1].t), age_s=round(max(0.0, b.now - thing.seen[-1].t)))
        if core.presence[handle].still_at is not None:
            out["still_at"] = iso(core.presence[handle].still_at)
    place = b.place(handle)
    if place is not None:
        out["position"] = _place_dict(b, place)
    out.update(core.spaces.relations(handle))
    if handle in core.states:
        state = core.states[handle]
        out["state"] = {"value": state.value, "since": iso(state.since), "checked": iso(state.checked), "p_still": num(state.p_still(b.now))}
    size = thing.latest("loci.size")
    if size is not None and isinstance(size.value, dict):
        out["size_m"] = {key: num(value) for key, value in size.value.items()}
    track = core.tracks.get(handle)
    if track is not None and track.mobile:
        velocity = track.velocity(b.now) or {}
        out["velocity"] = {key: num(value, 1 if key == "heading_deg" else 3) for key, value in velocity.items()}
    if distance is not None:
        out["distance_m"] = num(distance)
    return out


def event_dict(e: Event) -> dict:
    """EVENT."""
    out: dict = {"time": iso(e.t), "thing": e.thing, "event": e.kind, "observation": e.run}
    if e.kind == "moved":
        out.update(distance_m=num(e.distance), **{"from": iso(e.frm)})                  # type: ignore[arg-type]
    elif e.kind == "state_changed":
        out.update(**{"from": e.frm, "to": e.to})
    elif e.kind == "gone":
        out["p_present"] = num(e.p)
    return out


def hint_dict(h: Hint) -> dict:
    """HINT."""
    out: dict = {"hint": "possible_same", "a": h.a, "b": h.b}
    if h.distance_m is not None:
        out.update(distance_m=num(h.distance_m), within_m=num(h.within_m))
    out["why"] = h.why
    return out


def conflict_dict(c: Conflict) -> dict:
    """CONFLICT."""
    return {"conflict": "position_outlier", "thing": c.thing, "time": iso(c.t), "why": c.why, "open": c.open}


def conflicts_of(b: Beliefs, handle: str) -> list[Conflict]:
    track = b.core.tracks.get(handle)
    return list(track.conflicts) if track else []


def hints_of(b: Beliefs, handle: str) -> list[Hint]:
    return [h for h in b.hints() if handle in (h.a, h.b)]


def order_things(b: Beliefs, handles: list[str]) -> list[str]:
    """Most present first (never seen last), then the most recently seen, then by handle."""
    def key(handle: str) -> tuple[float, float, str]:
        p, thing = b.p_present(handle), b.things[handle]
        return (-1.0 if p is None else -p, -(thing.seen[-1].t if thing.seen else -math.inf), handle)
    return sorted(handles, key=key)


def detail_dict(b: Beliefs, handle: str) -> dict:
    """THING_DETAIL."""
    thing, core = b.things[handle], b.core
    out = thing_dict(b, handle)
    presence = core.presence.get(handle)
    tau = presence.tau if presence else None
    out["kinds"] = list(thing.kinds)
    description = thing.latest("loci.description")
    if description is not None:
        out["description"] = description.value
    attributes: dict = {}
    for claim in thing.attrs.get("loci.attributes", ()):
        if isinstance(claim.value, dict):
            attributes.update(claim.value)
    if attributes:
        out["attributes"] = attributes
    out["persistence_s"] = num(tau, 0) if tau is not None and math.isfinite(tau) else None
    out["usual"] = [{"space": space, "share": num(count / total)} for space, count, total in usual(handle, core.tracks.get(handle), core.spaces)]
    out["segments"] = segments(b, handle)[-DETAIL_LIST:]
    out["events"] = [event_dict(e) for e in core.events if e.thing == handle][-DETAIL_LIST:]
    out["hints"] = [hint_dict(h) for h in hints_of(b, handle)]
    out["conflicts"] = [conflict_dict(c) for c in conflicts_of(b, handle)]
    evidence: list[str] = []
    for claim in thing.claims:
        evidence.extend(e for e in claim.evidence if e not in evidence)
    out["evidence"] = [{"id": e, "name": core.evidence_names.get(e, e)} for e in evidence[-5:]]
    out["claims"] = [{"id": c.id, "attribute": c.attribute, "value": c.value, "time": iso(c.t)} for c in thing.claims[-20:]]
    return out


# --- lines of text -------------------------------------------------------------------------------------------------------------

def coords(b: Beliefs, place: Place | Est) -> str:
    found = b.core.geo.lat_lon(place.frame, place.x, place.y, place.z)
    if place.frame == "wgs84" and found:
        return f"{found['lat']:.6f}, {found['lon']:.6f}"
    height = f" z {place.z:.2f}" if place.z is not None else ""
    return f"({place.x:.2f}, {place.y:.2f}){height}" + (f" = {found['lat']:.6f}, {found['lon']:.6f}" if found else "")


def where(b: Beliefs, handle: str) -> str:
    """Where a thing is, as one phrase: its place with doubt, what it is in or on, or that it is unknown."""
    place, relations = b.place(handle), b.core.spaces.relations(handle)
    parts = []
    if place is not None:
        parts.append(f"{place.frame} {coords(b, place)} +-{place.sigma:.2f} m")
    parts.extend(f"{kind} {target}" for kind, target in relations.items())
    return ", ".join(parts) or "place unknown"


def state_text(b: Beliefs, handle: str) -> str | None:
    state = b.core.states.get(handle)
    if state is None:
        return None
    return f"{state.value} since {clock(state.since, b.now)} (checked {ago(b.now - state.checked)})"


def thing_line(b: Beliefs, handle: str, distance: float | None = None) -> str:
    """One thing on one line: where, how sure, how fresh, its state."""
    thing = b.things[handle]
    p = b.p_present(handle)
    parts = [where(b, handle)]
    parts.append(f"present {p:.2f}" if p is not None else "never seen")
    if thing.seen:
        parts.append(f"seen {ago(b.now - thing.seen[-1].t)}")
    state = state_text(b, handle)
    if state:
        parts.append(state)
    if distance is not None:
        parts.append(f"{distance:.1f} m away")
    return f"{thing.label}: " + "; ".join(parts)


def listing(lines: list[str], total: int, limit: int, head: str, narrow: str) -> str:
    """A list as text: `head`, the `lines` shown, and when `total` is more than `limit` what was left out and how to see it."""
    out = [head, *lines]
    if total > limit:
        out.append(f"and {total - limit} more (" + (f"raise limit to {LIMIT_MAX}, or " if limit < LIMIT_MAX else "") + f"narrow with {narrow})")
    return "\n".join(out)


def normalized(notes: list[str] | tuple[str, ...]) -> str:
    """The reply line for what loci rewrote or left out: the first `LIMIT` notes (`data` holds them all)."""
    more = len(notes) - LIMIT
    return "Normalized: " + "; ".join(notes[:LIMIT]) + "." + (f" And {more} more." if more > 0 else "")


_VALUE = re.compile(r"""'(?:[^'\\]|\\.)*'|"(?:[^"\\]|\\.)*"|\[\d+\]""")      # a quoted value, or a position in a list


def kind(note: str) -> str:
    """The kind of a note: the rewrite and the field it touched, not the values or the places in a list. `time '2026-12-14T09:20:00'
    read as UTC (it names no zone)` is one kind whatever the time, and `seen[0].sigma_m moved into seen[0].at` is that of `seen[3]`'s
    too; `as_of` read as UTC is another kind, and so is any other field's rewrite."""
    return _VALUE.sub(lambda found: "[]" if found.group().startswith("[") else "''", note)


def unsaid(notes: list[str] | tuple[str, ...], told: frozenset[str] | set[str]) -> list[str]:
    """The notes a reply still says: those whose kind a reply of this session has not said (`told` holds the kinds said). A reply
    names every note of a kind it says, so the call that first needed a rewrite shows where; the session hears of it once."""
    return [note for note in notes if kind(note) not in told]


def hint_text(h: Hint) -> str:
    return f"{h.a} possible same as {h.b} ({h.why})"


def conflict_text(b: Beliefs, c: Conflict) -> str:
    return f"{c.thing} position outlier at {clock(c.t, b.now)} ({c.why})"


def event_phrase(b: Beliefs, e: Event, long: bool = False) -> str:
    """An event as a phrase; `long` adds what the earlier belief was."""
    if e.kind == "moved":
        more = f" (last at the old place {clock(e.frm, b.now)})" if long else ""         # type: ignore[arg-type]
        return f"{e.thing} moved {e.distance:.1f} m{more}"
    if e.kind == "state_changed":
        more = f" (was {e.frm} since {clock(e.detail['was_since'], b.now)}, checked {ago(e.t - e.detail['was_checked'])})" if long else ""
        return f"{e.thing} {e.frm} -> {e.to}{more}"
    if e.kind == "gone":
        return f"{e.thing} gone (present {e.p:.2f})"
    return f"{e.thing} {e.kind}"


def _body_lines(b: Beliefs, handle: str, data: dict) -> list[str]:
    """What the agent said a thing is, when it said it: its size and yaw on one line, its description, its attributes."""
    box = b.box(handle)
    size = data.get("size_m", {})
    body = [f"{key} {size[key]:g}" for key in ("w", "d", "h", "r") if size.get(key) is not None]
    if box is not None and box.yaw_deg is not None:
        body.append(f"yaw {box.yaw_deg:.0f}")
    lines = [f"Body: {', '.join(body)} (m, deg)."] if body else []
    if data.get("description"):
        lines.append(f"Described: {data['description']}.")
    if data.get("attributes"):
        lines.append("Attributes: " + ", ".join(f"{key} {value}" for key, value in data["attributes"].items()) + ".")
    return lines


def detail_text(b: Beliefs, handle: str) -> str:
    """THING_DETAIL as lines: where, how sure, how fresh, state, usual places, timeline, hints, conflicts, evidence."""
    thing, core = b.things[handle], b.core
    data = detail_dict(b, handle)
    head = f"{handle}: {thing.kind}" + (f' "{thing.name}"' if thing.name and thing.name != thing.kind else "")
    head += f" ({thing.dynamics})" + (f", also {', '.join(thing.aliases)}" if thing.aliases else "")
    lines = [head + "."]
    place = b.place(handle)
    if place is not None:
        lines.append(f"Where: {place.frame} {coords(b, place)}, doubt {place.sigma:.2f} m (95% within {R95 * place.sigma:.2f} m), "
                     f"since {clock(place.since, b.now)}, {place.estimates} estimate(s)." + "".join(
                         f" {kind.capitalize()} {target}." for kind, target in core.spaces.relations(handle).items()))
    else:
        lines.append(f"Where: {where(b, handle)}.")
    lines.extend(_body_lines(b, handle, data))
    p = b.p_present(handle)
    if thing.seen:
        lasts = "never decays" if data["persistence_s"] is None else f"lasts {human(data['persistence_s'])}"
        lines.append(f"Present: {p:.2f}; last seen {ago(b.now - thing.seen[-1].t)}; seen in {len(thing.runs)} observation(s); {lasts}.")
    else:
        lines.append("Never seen.")
    velocity = data.get("velocity")
    if velocity and velocity.get("speed_mps") is not None:
        lines.append(f"Moving {velocity['speed_mps']:.1f} m/s, heading {velocity['heading_deg']:.0f} deg; place doubt now "
                     f"{velocity['sigma_now_m']:.1f} m.")
    state = state_text(b, handle)
    if state:
        lines.append(f"State: {state}; still {core.states[handle].p_still(b.now):.2f}.")
    shares = usual(handle, core.tracks.get(handle), core.spaces)
    if shares:
        lines.append("Usually in " + ", ".join(f"{space} ({count} of {total} stays)" if index == 0 else f"{space} ({count} of {total})"
                                                for index, (space, count, total) in enumerate(shares)) + ".")
    changes = [e for e in core.events if e.thing == handle and e.kind != "appeared"]
    if changes:
        lines.append("Timeline: " + "; ".join(f"{clock(e.t, b.now)} {event_phrase(b, e)}" for e in changes[-8:]) + ".")
    elif thing.seen:
        lines.append(f"First seen {clock(thing.seen[0].t, b.now)}.")
    lines.extend(hint_text(h) + "." for h in hints_of(b, handle))
    lines.extend(conflict_text(b, c) + (" (open)." if c.open else " (resolved).") for c in conflicts_of(b, handle))
    if data["evidence"]:
        lines.append("Evidence: " + ", ".join(e["name"] for e in data["evidence"]) + ".")
    return "\n".join(lines)
