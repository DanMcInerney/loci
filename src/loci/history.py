"""History (BUILD-PLAN §2.4): the events in a thing's life, and where it is usually found.

Events are appeared, moved (movable things only), state_changed, gone and reappeared, each with the observation that caused it.
Usual places count each stay once for the space it was in; patterns by time of day are left out of this build. `as_of` needs no code
here: derive runs on the claims up to the time asked about."""
from __future__ import annotations

import math
from collections import Counter
from dataclasses import dataclass, field
from itertools import pairwise

from .identities import Identity
from .persistence import Presence, States
from .placement import Track
from .space import Spaces

_ORDER = {"appeared": 0, "reappeared": 1, "moved": 2, "state_changed": 3, "gone": 4}


@dataclass(slots=True)
class Event:
    t: float
    thing: str
    kind: str                                         # appeared | moved | state_changed | gone | reappeared
    run: str
    distance: float | None = None                     # moved
    frm: object = None                                # moved: the previous stay's last time; state_changed: the old value
    to: object = None                                 # state_changed: the new value
    p: float | None = None                            # gone: presence after the absence
    detail: dict = field(default_factory=dict)        # for the reply text only; never in `data`


def build(ident: Identity, tracks: dict[str, Track], presence: dict[str, Presence], states: dict[str, States]) -> list[Event]:
    """Every event of every thing, oldest first."""
    found: list[Event] = []
    for handle, thing in ident.things.items():
        if not thing.seen:
            continue
        first = thing.seen[0]
        found.append(Event(first.t, handle, "appeared", first.run))
        track = tracks.get(handle)
        if track is not None and thing.dynamics == "movable":
            for segments in track.segments.values():
                for before, seg in pairwise(segments):
                    found.append(Event(seg.t0, handle, "moved", seg.run, distance=math.hypot(seg.x - before.x, seg.y - before.y),
                                       frm=before.t1, detail={"before_since": before.t0}))
        for t, run, p in presence[handle].gone if handle in presence else ():
            found.append(Event(t, handle, "gone", run, p=p))
        for t, run in presence[handle].reappeared if handle in presence else ():
            found.append(Event(t, handle, "reappeared", run))
        if handle in states:
            runs = states[handle].runs
            for before, after in pairwise(runs):
                found.append(Event(after[1], handle, "state_changed", after[3], frm=before[0], to=after[0],
                                   detail={"was_since": before[1], "was_checked": before[2]}))
    found.sort(key=lambda event: (event.t, _ORDER[event.kind]))
    return found


def usual(handle: str, track: Track | None, spaces: Spaces) -> list[tuple[str, int, int]]:
    """Where a thing is usually found, as `(space, stays there, stays with a container)`, most often first. Each stay counts once,
    for the space it was in while it lasted. Empty when no stay had a container, and for mobile things. (BUILD-PLAN §2.4 asks for two
    stays, §7.4 test M expects a thing that never moves to have one usual place with share 1; the second is followed.)"""
    if track is None or track.mobile:
        return []
    first_t = track.first_t()
    counts: Counter[str] = Counter()
    for segments in track.segments.values():
        for index, seg in enumerate(segments):
            end = segments[index + 1].t0 if index + 1 < len(segments) else None
            space = spaces.nearest_space(handle, end, None if seg.t0 == first_t else seg.t0)
            if space is not None:
                counts[space] += 1
    total = sum(counts.values())
    if total < 1:
        return []
    return [(space, count, total) for space, count in sorted(counts.items(), key=lambda item: (-item[1], item[0]))]
