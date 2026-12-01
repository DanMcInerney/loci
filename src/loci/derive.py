"""Derive (BUILD-PLAN §1.4, §2): the beliefs of a memory, computed from the claims in force and never stored.

`derive` runs every rule once over the claims (identity, placement, space, persistence, history). What depends on the time asked
about (presence decay, ages, a mobile thing's doubt, staleness) is evaluated on demand at `Beliefs.now`, so `at(now)` is free and
an idle memory still decays. With `cut=True` (an `as_of` question) only claims and looks with `t <= now` count, so the past needs no
separate code; the setup (the robot as last stated) has no world time and always counts. Of the claims citing one look, only the
latest of each estimate stands (`claims.standing`, a thing by its canonical handle): a re-annotation corrects, it does not fuse as a
second estimate."""
from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from operator import attrgetter
from typing import Any, TypeVar

from . import claims as record
from . import hints as duplicates
from . import history, identities, persistence, placement, poses, stamps
from .geometry import Box
from .identities import Identity, Thing
from .locate import Geo, reference
from .looks import Looks
from .placement import Conflict, Place, Track
from .space import Spaces

_ORDER = attrgetter("t", "recorded_at", "id")
T = TypeVar("T")


@dataclass
class Core:
    """Everything derived that does not depend on the time asked about. Shared by every `Beliefs.at(now)`."""
    claims: list[record.Claim]                           # the claims that stand (one estimate per look and thing)
    ident: Identity
    geo: Geo
    tracks: dict[str, Track]
    spaces: Spaces
    presence: dict[str, persistence.Presence]
    states: dict[str, persistence.States]
    events: list[history.Event]
    conflicts: list[Conflict]
    evidence_names: dict[str, str]
    looks: Looks
    _candidates: list[duplicates.Hint] | None = field(default=None, repr=False)

    def candidates(self) -> list[duplicates.Hint]:
        if self._candidates is None:
            self._candidates = duplicates.candidates(self.ident, self.tracks, self.spaces)
        return self._candidates


@dataclass
class Beliefs:
    now: float                                           # the time the beliefs are for (Unix seconds)
    handles: frozenset[str]                              # every thing handle with an in-force claim, aliases included
    core: Core
    _memo: dict = field(default_factory=dict, init=False, repr=False, compare=False)

    @property
    def names(self) -> dict[str, str]:
        """Every normalised name the agent gave a thing -> canonical handle."""
        return self.core.ident.names

    @property
    def looks(self) -> Looks:
        """The looks of these beliefs (those with t <= now when the question has an `as_of`), with the setup and the join."""
        return self.core.looks

    def resolve(self, ref: str) -> str | None:
        """A handle (any case) or an alias -> the canonical handle; else a name (normalised) -> canonical; else None."""
        return self.core.ident.resolve(ref)

    def latest_things(self) -> list[str]:
        """The things most recently claimed about, newest first (`Identity.latest`): what an error offers for a reference that names no
        thing, in `recall`, `remember`, `forget` and the explorer alike."""
        return self.core.ident.latest()

    def group(self, handle: str) -> frozenset[str]:
        """The canonical handle and all its aliases (a lone handle for anything unknown)."""
        thing = self.core.ident.things.get(self.core.ident.alias.get(handle, handle))
        return frozenset(thing.members) if thing else frozenset({handle})

    def at(self, now: float) -> Beliefs:
        """The same beliefs evaluated at another `now`, usually a later one: decay, ages, a mobile thing's doubt and staleness, with
        no re-derive. A `now` before a sighting leaves what the sighting set (ages and doubts never go below zero): a `remember`
        reply is judged at its observation's own time, which a backfill puts before the claims it sits among."""
        return Beliefs(now=now, handles=self.handles, core=self.core)

    # --- what the reply modules read ------------------------------------------------------------------------------------------

    @property
    def things(self) -> dict[str, Thing]:
        return self.core.ident.things

    def p_present(self, handle: str) -> float | None:
        found = self.core.presence.get(handle)
        return found.at(self.now) if found else None

    def place(self, handle: str) -> Place | None:
        track = self.core.tracks.get(handle)
        return track.place(self.now) if track else None

    def box(self, handle: str) -> Box | None:
        """What the thing (a handle, alias or name) is believed to fill at `now`: its place, its size and its yaw with their doubts.
        None for an unknown thing and for one with no place."""
        canonical = self.resolve(handle)
        thing = self.things.get(canonical) if canonical else None
        place = self.place(canonical) if thing else None
        if thing is None or place is None:
            return None
        return placement.box(place, thing, self.core.geo.orient)

    def memo(self, key: str, make: Callable[[], T]) -> T:
        """What `make()` returns, made once for these beliefs (a `Beliefs.at(now)` has its own): what a reply module keeps while it
        answers from them."""
        if key not in self._memo:
            self._memo[key] = make()
        return self._memo[key]

    def hints(self) -> list[duplicates.Hint]:
        """The duplicate hints still standing at `now`."""
        return self.memo("hints", lambda: duplicates.offered(self.core.candidates(), self.core.presence, self.now))

    def runs(self) -> int:
        return len({claim.run for claim in self.core.claims})


def standing(ordered: list[record.Claim]) -> tuple[list[record.Claim], Identity]:
    """The claims that stand, from the claims in force in `(t, recorded_at, id)` order, and the identity they say: one estimate per
    look and thing, a thing by its canonical handle (`claims.standing`). Whatever shows which claims stand (the beliefs, a look's
    legend, the explorer) asks here, so they agree."""
    first = record.standing(ordered)
    ident = identities.build(first)
    final = record.standing(first, ident.alias)             # a correction through another handle of a thing replaces too
    return (final, identities.build(final)) if len(final) != len(first) else (first, ident)


def derive(claims: list[record.Claim], now: float, *, cut: bool = False, evidence: dict[str, dict[str, Any]] | None = None,
           looks: list[dict[str, Any]] | None = None) -> Beliefs:
    """Beliefs from claims, look rows and evidence rows already cut at `known_at`. `cut=True` (an as_of question): only claims and
    looks with t <= now count, and the setup always does."""
    held = evidence or {}
    kept = [claim for claim in claims if not cut or claim.t <= now or claim.attribute == "loci.setup"]
    ordered, ident = standing(sorted(kept, key=_ORDER))
    origin = reference(ordered)
    seen = poses.build([row for row in looks or () if not cut or stamps.seconds(row["t"]) <= now], ordered, held, origin)
    geo = Geo(seen, origin)
    tracks: dict[str, Track] = {}
    for handle, thing in ident.things.items():
        track = placement.build_track(handle, thing.dynamics, placement.estimates(geo, thing.attrs.get("loci.position")),
                                      persistence.TAU_S["mobile"])
        if track is not None:
            tracks[handle] = track
    spaces = Spaces(ident, tracks, geo.orient)
    missed = persistence.absences(ident, spaces, tracks, geo)
    stilled = persistence.stills(ident, spaces, tracks, geo, missed)
    presence = persistence.build(ident, tracks, missed, stilled)
    states = persistence.states(ident, presence)
    conflicts = sorted((c for track in tracks.values() for c in track.conflicts), key=lambda c: (c.t, c.thing))
    core = Core(claims=ordered, ident=ident, geo=geo, tracks=tracks, spaces=spaces, presence=presence, states=states,
                events=history.build(ident, tracks, presence, states), conflicts=conflicts,
                evidence_names={key: row.get("name") or key for key, row in held.items()}, looks=seen)
    return Beliefs(now=now, handles=ident.handles, core=core)
