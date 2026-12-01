"""The record's world clock (one owner): what time it is in the world the record describes (edge rule E10), and the span its looks
cover. Only a look the agent gave a time to tells it. A look whose time loci stamped itself (a call with no `time`: it took this very
clock, so it adds nothing), a setup (no look), a retraction (stamped when forgotten) and a claim never move it, so a setup-only call
or a call with no time cannot carry the world months ahead of what the agent stated. A record with no look of any kind has no clock
(the wall clock stands in); one whose looks are all stamped has only theirs.

The clock reads `(latest world time, when the look that holds it was written)`: the world's `now` is that world time plus the real
time since the look was written, which for a robot stamping what it senses as it senses it is the wall clock, and for a replay or a
simulation stamped in another time is that world's own clock."""
from __future__ import annotations

import time
from collections.abc import Iterable

from . import stamps
from .looks import Look

Clock = tuple[float, float] | None                        # (latest world time, when its look was written, Unix seconds)


def stated(looks: Iterable[Look]) -> list[Look]:
    """The looks whose time tells the clock: those with a time the agent gave; when none has one, all of them."""
    held = list(looks)
    return [look for look in held if not look.stamped] or held


def of(looks: Iterable[Look]) -> Clock:
    """The clock the looks set: the latest stated world time and when the look holding it was written; None for no look."""
    found = stated(looks)
    if not found:
        return None
    latest = max(found, key=lambda look: (look.t, look.recorded_at))
    return latest.t, stamps.seconds(latest.recorded_at)


def now(clock: Clock) -> float:
    """The world's time now: the clock's latest world time plus the real time since it was written (the wall clock for no clock)."""
    if clock is None:
        return time.time()
    latest, written = clock
    return latest + max(0.0, time.time() - written)


def span(looks: Iterable[Look]) -> tuple[float, float] | None:
    """The first and the latest world time of the looks that tell the clock; None for no look."""
    found = stated(looks)
    return (min(look.t for look in found), max(look.t for look in found)) if found else None
