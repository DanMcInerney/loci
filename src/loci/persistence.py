"""Persistence (BUILD-PLAN §2.3): the chance a thing is still where believed, and how long a state holds.

Presence follows the thing's sightings, its absences (a look that did not find it) and its stills (a stretch of looks the agent said
matched its memory). A sighting resets it, time decays it at a rate learned from the thing's own history, each absence cuts its odds,
and a still restarts the decay from where the last event left it. Decay alone never makes a thing gone: not seen is not gone. Everything here is computed at derive time and evaluated at a `now` on demand, so an idle memory still decays."""
from __future__ import annotations

import math
from bisect import bisect_right
from dataclasses import dataclass, field

from . import identities
from .geometry import reaches
from .identities import Identity, Thing
from .locate import Geo
from .placement import Track
from .space import Spaces

TAU_S = {"fixed": math.inf, "movable": 86_400.0, "mobile": 600.0, "transient": 3_600.0}   # prior persistence time per dynamics
TAU_STATE_S = 3_600.0           # the prior persistence time of any thing's state
P_SEEN = 0.95                   # presence right after a sighting at confidence 1 (5%: the agent's own misidentifications)
P_MISS = 0.2                    # the chance an agent looking where a thing is fails to see it (occlusion, angle, light)
P_GONE = 0.2                    # the first absence leaving presence below this is a `gone`; below it, no duplicate hints
P_SURE = 0.8                    # presence between P_GONE and this is unsure: such things go on the recheck list
STAYS = ("fixed", "movable")    # what a still can vouch for: a mobile or transient thing is where it was last seen only by luck


@dataclass
class Presence:
    """A thing's presence: after its last event (a sighting, an absence or a still) it was `p` at `t_p`, and decays from there."""
    tau: float
    sightings: int
    t_seen: float | None = None                       # the last sighting
    p: float | None = None
    t_p: float | None = None
    absent_since: int = 0                             # absences since the last sighting
    gone: list[tuple[float, str, float]] = field(default_factory=list)       # (time, run, presence after the absence)
    reappeared: list[tuple[float, str]] = field(default_factory=list)       # (time, run)
    held: list[tuple[float, str]] = field(default_factory=list)             # the stills that restarted it, (time, run)

    @property
    def still_at(self) -> float | None:
        return self.held[-1][0] if self.held else None

    @property
    def checked(self) -> float:
        """When anything last vouched for the thing: its last sighting or a later still."""
        return max(t for t in (self.t_seen, self.still_at) if t is not None)

    def at(self, now: float) -> float | None:
        """Presence at `now`: the last value decayed since; None for a thing never seen."""
        if self.p is None or self.t_p is None:
            return None
        if math.isinf(self.tau):
            return self.p
        return self.p * math.exp(-max(0.0, now - self.t_p) / self.tau)


@dataclass
class States:
    """A thing's state over time: runs of equal (normalised) values."""
    runs: list[list]                                  # [value, first time, last time, run of the first claim]
    changes: list[tuple[float, str, str, str]]        # (time, run, from, to)
    tau: float

    @property
    def value(self) -> str:
        return self.runs[-1][0]

    @property
    def since(self) -> float:
        return self.runs[-1][1]

    @property
    def checked(self) -> float:
        return self.runs[-1][2]

    def p_still(self, now: float) -> float:
        return math.exp(-max(0.0, now - self.checked) / self.tau)


def _odds_after_miss(p: float) -> float:
    odds = p / (1.0 - p) * P_MISS
    return odds / (1.0 + odds)


def absences(ident: Identity, spaces: Spaces, tracks: dict[str, Track], geo: Geo) -> dict[str, list[tuple[float, str]]]:
    """Every absence as `(time, run)` per thing: a `loci.absent` on it; a look over a space it was believed in; a look over an area
    holding its place. A look excludes what the same run saw, and, with `kinds`, what is of another kind."""
    found: dict[str, list[tuple[float, str]]] = {}

    def wanted(handle: str, thing: Thing, claim, nouns: set[str] | None, seen: set[str]) -> bool:
        return (handle not in seen and bool(thing.seen) and thing.seen[0].t < claim.t
                and (nouns is None or identities.noun(thing.kind) in nouns))

    def nouns_of(claim) -> set[str] | None:
        kinds = claim.value.get("kinds") if isinstance(claim.value, dict) else None
        return {identities.noun(kind) for kind in kinds} if kinds else None

    for handle, thing in ident.things.items():
        for claim in thing.attrs.get("loci.absent", ()):
            if thing.seen and thing.seen[0].t < claim.t:
                found.setdefault(handle, []).append((claim.t, claim.run))
        for claim in thing.attrs.get("loci.looked", ()):
            nouns, seen = nouns_of(claim), ident.seen_by_look.get(claim.look or claim.run, set())
            for other in spaces.candidates(handle):
                if wanted(other, ident.things[other], claim, nouns, seen) and spaces.believed_in(other, handle, claim.t):
                    found.setdefault(other, []).append((claim.t, claim.run))
    for claim in ident.place_claims:
        value = claim.value
        if claim.attribute != "loci.looked" or not isinstance(value, dict) or "near" not in value or not value.get("radius_m"):
            continue
        centre = geo.locate(claim, value["near"], claim.uncertainty)
        if centre is None:
            continue
        nouns, seen = nouns_of(claim), ident.seen_by_look.get(claim.look or claim.run, set())
        for handle, track in tracks.items():
            if handle not in ident.things or not wanted(handle, ident.things[handle], claim, nouns, seen):
                continue
            place = track.place_before(claim.t)
            if place is not None and place.frame == centre.frame and math.hypot(place.x - centre.x, place.y - centre.y) <= value["radius_m"]:
                found.setdefault(handle, []).append((claim.t, claim.run))
    return found


def stills(ident: Identity, spaces: Spaces, tracks: dict[str, Track], geo: Geo, missed: dict[str, list[tuple[float, str]]]
           ) -> dict[str, list[tuple[float, str]]]:
    """Every `loci.still` with a thing in its view, as `(time, run)` per thing (`_replay` decides which restart it). A look has in its view a
    thing that stays put (`STAYS`, not a space), that neither the look nor the call names and the look did not find absent, whose place
    just before the look lies in the look's cones cut to `within_m`. A cone says a place was in view, never that the thing was: a wrong hold can only delay a decay (`_replay`)."""
    found: dict[str, list[tuple[float, str]]] = {}
    staying = {handle: track for handle, track in tracks.items()
               if handle not in spaces.spaces and track.dynamics in STAYS}
    spots = [(seg.x, seg.y, handle) for handle, track in staying.items() for segments in track.segments.values() for seg in segments]
    for claim in ident.place_claims:
        if claim.attribute != "loci.still":
            continue
        look, reach = geo.looks.look(claim.look), claim.value["within_m"]
        cones = [view.cone().within(reach) for view in look.views]
        near = {handle for cone in cones for x, y, handle in spots                  # cheap on purpose: most things are far from most looks
                if (x - cone.apex[0]) * (x - cone.apex[0]) + (y - cone.apex[1]) * (y - cone.apex[1]) <= reach * reach}
        for handle in near - ident.seen_by_look.get(look.id, set()):
            place = staying[handle].place_before(claim.t)
            if (place is not None and place.frame == look.frame and claim.run not in ident.things[handle].runs
                    and claim.t not in {t for t, _ in missed.get(handle, ())}
                    and any(reaches(cone, (place.x, place.y, place.z or 0.0), place.z is not None) for cone in cones)):
                found.setdefault(handle, []).append((claim.t, claim.run))
    return found


def _replay(events: list[tuple[float, int, str, float]], tau: float, sightings: int) -> Presence:
    """The presence story of one thing: `events` are `(time, 0 sighting | 1 absence | 2 still, run, confidence)` in time order. A still
    restarts the clock at the level the last event left, for what was believed then: it adds no sighting, so it never raises presence."""
    out = Presence(tau=tau, sightings=sightings)
    gone = False                                      # a `gone` was said and no sighting has answered it yet
    for t, rank, run, confidence in events:
        level = out.p
        if out.p is not None and out.t_p is not None and t > out.t_p and not math.isinf(tau):
            out.p *= math.exp(-(t - out.t_p) / tau)
        if rank == 0:
            if gone:
                out.reappeared.append((t, run))
            out.p, out.t_seen, out.absent_since, gone = P_SEEN * confidence, t, 0, False
        elif rank == 2:
            if out.p is not None and out.p >= P_GONE:
                out.p = level
                out.held.append((t, run))
        else:
            if out.p is None:
                continue
            out.p = _odds_after_miss(out.p)
            out.absent_since += 1
            if not gone and out.p < P_GONE:
                out.gone.append((t, run, out.p))
                gone = True
        out.t_p = t
    return out


def _tau(thing: Thing, track: Track | None, t_seen: float | None, gones: list[tuple[float, str, float]]) -> float:
    """The persistence time from the thing's own history: (prior + the stays) / (1 + the ends). A stay runs from a segment's
    first estimate to its end (the next segment's start, or a gone), or to the last sighting while it is open; the ends are the
    closed segments and the gone events. A thing with no placed segment stays from its first to its last sighting."""
    prior = TAU_S[thing.dynamics]
    if thing.dynamics in ("fixed", "mobile") or t_seen is None:
        return prior
    times = sorted(g[0] for g in gones)
    stays, ends = 0.0, len(gones)
    spans: list[tuple[float, float]] = []
    if track is None or not track.segments:
        spans.append((thing.seen[0].t, t_seen))
    else:
        for frame, segments in track.segments.items():
            for index, seg in enumerate(segments):
                if index + 1 < len(segments):
                    end, ends = segments[index + 1].t0, ends + 1
                else:
                    end = t_seen if frame == track.frame else seg.t1
                spans.append((seg.t0, end))
    for start, end in spans:
        later = bisect_right(times, start)
        if later < len(times) and times[later] < end:
            end = times[later]
        stays += max(0.0, end - start)
    return (prior + stays) / (1.0 + ends)


def build(ident: Identity, tracks: dict[str, Track], missed: dict[str, list[tuple[float, str]]],
          stilled: dict[str, list[tuple[float, str]]]) -> dict[str, Presence]:
    """The presence of every thing that was seen, from its sightings, its absences (`missed`) and the stills with it in view (`stilled`)."""
    found: dict[str, Presence] = {}
    for handle, thing in ident.things.items():
        if not thing.seen:
            continue
        events = [(claim.t, 0, claim.run, min(1.0, max(0.0, float((claim.uncertainty or {}).get("p", 1.0))))) for claim in thing.seen]
        events.extend((t, rank, run, 1.0) for rank, told in ((1, missed), (2, stilled)) for t, run in told.get(handle, ()))
        events.sort(key=lambda event: (event[0], event[1]))
        track = tracks.get(handle)
        presence = _replay(events, _tau(thing, track, thing.seen[-1].t, []), len(thing.runs))
        if presence.gone and thing.dynamics not in ("fixed", "mobile"):
            presence = _replay(events, _tau(thing, track, presence.t_seen, presence.gone), len(thing.runs))
        found[handle] = presence
    return found


def states(ident: Identity, presence: dict[str, Presence]) -> dict[str, States]:
    """The state history of every thing that has one. A still that restarted the thing (`Presence.held`) says the state in force then
    lasted to that look; it comes after `lasted`, so repeating it teaches no persistence."""
    found: dict[str, States] = {}
    for handle, thing in ident.things.items():
        claims = thing.attrs.get("loci.state")
        if not claims:
            continue
        runs: list[list] = []
        changes: list[tuple[float, str, str, str]] = []
        for claim in claims:
            if not isinstance(claim.value, str):
                continue
            value = identities.normalise(claim.value)
            if runs and runs[-1][0] == value:
                runs[-1][2] = claim.t
                continue
            if runs:
                changes.append((claim.t, claim.run, runs[-1][0], value))
            runs.append([value, claim.t, claim.t, claim.run])
        if not runs:
            continue
        lasted = sum((runs[i + 1][1] if i + 1 < len(runs) else run[2]) - run[1] for i, run in enumerate(runs))
        for t, _ in presence[handle].held if handle in presence else ():
            in_force = next((run for run in reversed(runs) if run[1] <= t), None)
            if in_force is not None:
                in_force[2] = max(in_force[2], t)
        found[handle] = States(runs, changes, (TAU_STATE_S + lasted) / (1 + len(changes)))
    return found
