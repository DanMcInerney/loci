"""Duplicate hints (BUILD-PLAN §2.1, §2.6): two things the agent may have taken for two when they are one.

A hint is offered for two non-mobile things that were never seen together in one observation and that the agent has not judged
different, when they are one of two cases. Of one kind noun and close: within the 95% radius of their combined doubt, or in one
container when their distance is unknown (both unplaced, or placed in different frames, as things kept in view frames are). Or of
different kind nouns, which is how one sofa gets written as a couch too, and overlapping: both sizes stated and each centre inside
the other's footprint, not one above the other. That needs no threshold of its own and scales with the smaller thing: a book must land
within its own radius of a table's centre, and one that is on or in the other is left out. A thing believed gone is not offered. The
agent decides; loci only hints."""
from __future__ import annotations

import math
from dataclasses import dataclass

from . import identities, placement
from .identities import Identity, Thing
from .persistence import P_GONE, Presence
from .placement import R95, Place, Track
from .space import Spaces


@dataclass(frozen=True)
class Hint:
    a: str
    b: str
    why: str
    distance_m: float | None = None
    within_m: float | None = None


def candidates(ident: Identity, tracks: dict[str, Track], spaces: Spaces) -> list[Hint]:
    """Every pair that meets the rules that do not depend on the time asked about, closest first. Only things sharing a kind noun
    are compared."""
    by_noun: dict[str, list[str]] = {}
    for handle, thing in ident.things.items():
        word = identities.noun(thing.kind)
        if thing.seen and word and thing.dynamics != "mobile":
            by_noun.setdefault(word, []).append(handle)
    found: list[Hint] = []
    for word, handles in by_noun.items():
        if len(handles) < 2:
            continue
        handles.sort()
        places = {handle: tracks[handle].place(0.0) if handle in tracks else None for handle in handles}
        containers = {handle: spaces.container(handle) for handle in handles}
        for index, a in enumerate(handles):
            for b in handles[index + 1:]:
                if frozenset((a, b)) in ident.different or not ident.things[a].runs.isdisjoint(ident.things[b].runs):
                    continue
                pa, pb = places[a], places[b]
                d = placement.distance(pa, pb) if pa is not None and pb is not None else None
                if d is not None:
                    gate = R95 * math.hypot(pa.sigma, pb.sigma)
                    if d <= gate:
                        found.append(Hint(a, b, f"both of kind {word}, {d:.1f} m apart (within {gate:.1f} m), never seen together", d, gate))
                elif (pa is None) == (pb is None) and containers[a] is not None and containers[a] == containers[b]:
                    found.append(Hint(a, b, f"both of kind {word}, in {containers[a]}, never seen together"))
    found.extend(_overlapping(ident, tracks, spaces))
    found.sort(key=lambda hint: (hint.distance_m is None, hint.distance_m or 0.0, hint.a, hint.b))
    return found


@dataclass(frozen=True, slots=True)
class _Body:
    """What a thing's stated size and place say about the room it takes."""
    handle: str
    place: Place
    reach: float                # the radius of its footprint: its stated `r`, else half its longer side
    height: float               # its stated height, 0 when none


def _body(handle: str, thing: Thing, tracks: dict[str, Track]) -> _Body | None:
    """A thing's `_Body`, when it is a settled thing with a kind, a place and a stated footprint."""
    place = tracks[handle].place(0.0) if handle in tracks else None
    size, _ = placement.fuse_size(thing.attrs.get("loci.size", []))
    reach = (size.get("r") or max(size.get("w", 0.0), size.get("d", 0.0)) / 2) if size else 0.0
    if not (thing.seen and identities.noun(thing.kind) and thing.dynamics != "mobile" and place is not None and reach):
        return None
    return _Body(handle, place, reach, size.get("h", 0.0))


def _stacked(a: _Body, b: _Body) -> bool:
    """Whether one is above the other: both heights above the floor known, further apart than half the taller thing's stated height."""
    return a.place.z is not None and b.place.z is not None and abs(a.place.z - b.place.z) > max(a.height, b.height) / 2 > 0


def _overlapping(ident: Identity, tracks: dict[str, Track], spaces: Spaces) -> list[Hint]:
    """Pairs of different kind nouns that overlap (the module's second case). Each frame is swept along x, so only things within
    reach of each other are compared."""
    frames: dict[str, list[_Body]] = {}
    for handle, thing in ident.things.items():
        body = _body(handle, thing, tracks)
        if body is not None:
            frames.setdefault(body.place.frame, []).append(body)
    found: list[Hint] = []
    for row in frames.values():
        row.sort(key=lambda body: (body.place.x, body.handle))
        for index, first in enumerate(row):
            for other in row[index + 1:]:
                if other.place.x - first.place.x > first.reach:
                    break
                a, b = sorted((first.handle, other.handle))
                kind_a, kind_b = ident.things[a].kind, ident.things[b].kind
                d, within = placement.distance(first.place, other.place), min(first.reach, other.reach)
                if (d is not None and d <= within and identities.noun(kind_a) != identities.noun(kind_b)
                        and not _stacked(first, other) and _may_be_one(ident, spaces, a, b)):
                    found.append(Hint(a, b, f"{kind_a} and {kind_b}, {d:.1f} m apart, each inside the other's footprint, never seen together", d, within))
    return found


def _may_be_one(ident: Identity, spaces: Spaces, a: str, b: str) -> bool:
    """Whether nothing already says `a` and `b` are two: judged different, seen together, or one on or in the other."""
    return (frozenset((a, b)) not in ident.different and ident.things[a].runs.isdisjoint(ident.things[b].runs)
            and b not in spaces.ancestors(a) and a not in spaces.ancestors(b))


def offered(hints: list[Hint], presence: dict[str, Presence], now: float) -> list[Hint]:
    """The hints whose two things are both still believed present (presence at least `P_GONE`) at `now`."""
    def believed(handle: str) -> bool:
        found = presence.get(handle)
        p = found.at(now) if found else None
        return p is not None and p >= P_GONE
    return [hint for hint in hints if believed(hint.a) and believed(hint.b)]
