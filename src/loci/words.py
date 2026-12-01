"""What memory holds, for a search that did not find all it asked for (VISION §5): the agent reads it and judges the meaning.

A search goes by words and never by meaning, so "couch" does not find a sofa. A search that found nothing, or only part of its words,
therefore lists what else is there and says that is all of it: the agent picks the sofa, or stops looking. Every thing, as
`handle kind "name"`, while they fit the reply; past that the kinds and how many of each; past that the first kinds and how many are
left. What decides who survives the cut is the order: the most words shared with the query, then one word inside another or spelled
close to it (lexical, never meaning), then nearest. A name beside the kinds is listed only when the query is close to it."""
from __future__ import annotations

from collections import Counter
from collections.abc import Callable, Sequence
from difflib import get_close_matches
from itertools import accumulate
from typing import Any

from . import identities
from .identities import Thing

FRAGMENT_MIN = 3                # characters a word needs for being a prefix or substring of another to count


def _alike(a: str, b: str) -> bool:
    """One word inside the other (both at least FRAGMENT_MIN characters), or spelled close to it (difflib's own default cutoff)."""
    return (min(len(a), len(b)) >= FRAGMENT_MIN and (a in b or b in a)) or bool(get_close_matches(a, [b], 1))


def _words(thing: Thing) -> set[str]:
    """The words a thing is listed by: its kind's and its name's."""
    return set(identities.tokens(f"{thing.kind} {thing.name or ''}"))


def _by_kind(head: str, ranked: Sequence[Thing], close: set[str], room: int) -> tuple[str, dict[str, Any]]:
    """The kinds of `ranked` and how many of each, first met first, as many as fit in `room` characters."""
    counted: Counter[str] = Counter()
    for thing in ranked:
        if thing.name and close & set(identities.tokens(thing.name)) and identities.normalise(thing.name) != identities.normalise(thing.kind):
            counted[identities.normalise(thing.name)] += 1
        counted[identities.noun(thing.kind) or thing.kind] += 1
    entries, opening, more = [f"{word} ({count})" for word, count in counted.items()], f"{head}, by kind: ", ", and {} more kinds (narrow with in or near)."
    shown = len(entries)
    if len(opening) + len(", ".join(entries)) + 1 > room:
        spare = room - len(opening) - len(more.format(len(entries)))
        shown = sum(1 for used in accumulate(len(entry) + 2 for entry in entries) if used <= spare)
    left = len(entries) - shown
    return opening + ", ".join(entries[:shown]) + (more.format(left) if left else "."), {
        "kinds": [{"kind": word, "count": count} for word, count in list(counted.items())[:shown]], "more_kinds": left}


def inventory(things: Sequence[Thing], query: str, distance: Callable[[str], float], scope: str, room: int, *,
              other: bool = False) -> tuple[str, dict[str, Any]]:
    """`things` (all that the question could have returned, or with `other` all but what it did) as one line of at most `room`
    characters, and its data. `scope` finishes the sentence: "remembered", "in kitchen-4c1d". `things` keep their order among equals."""
    if not things:
        return f"Nothing is {scope}.", {"total": 0, "things": []}
    wanted = identities.tokens(query)
    every = {word for thing in things for word in _words(thing)}
    close = set(wanted) | {word for word in every if any(_alike(asked, word) for asked in wanted)}
    ranked = sorted(things, key=lambda thing: (-len(set(wanted) & _words(thing)), not close & _words(thing), distance(thing.handle)))
    head = f"Only these {len(ranked)} {'other ' if other else ''}thing(s) are {scope}"
    whole = f"{head}: " + "; ".join(thing.label for thing in ranked) + "."
    if len(whole) <= room:
        return whole, {"total": len(ranked), "things": [{"id": thing.handle, "kind": thing.kind, **({"name": thing.name} if thing.name else {})} for thing in ranked]}
    text, data = _by_kind(head, ranked, close, room)
    return text, {"total": len(ranked), **data}
