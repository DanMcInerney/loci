"""Space (BUILD-PLAN §2.8 to §2.10, §2.12): which things are spaces, what is in what, when each space was looked at, and the paths
through what connects what.

Containment is the agent's `in` and `on` claims. A claim stated before the thing last moved no longer holds, and one naming a thing
that no longer exists (all its claims forgotten) counts as absent (edge rule E4). Routes count hops, not metres."""
from __future__ import annotations

from bisect import bisect_left
from collections import deque
from collections.abc import Callable
from dataclasses import dataclass

from . import geometry, placement
from .claims import SELF, Claim
from .geometry import Box
from .identities import Identity
from .placement import Track

IN_DEPTH_MAX = 16               # the deepest containment chain followed (cycles are cut)
BLOCKED_WORDS = frozenset(("closed", "blocked", "locked", "impassable", "jammed"))   # a node whose state holds one blocks a route
P_BLOCKS = 0.5                  # a thing blocks a node only while its presence is at least this: as likely there as not
_AUTO = object()                # "work out where the thing last arrived"


@dataclass(slots=True)
class Link:
    t: float
    kind: str                   # "in" or "on"
    target: str                 # a canonical handle of a thing that exists
    run: str


class Spaces:
    """Containment, spaces, looks and the route graph of one record. Built once; questions at a time are cheap."""

    def __init__(self, ident: Identity, tracks: dict[str, Track], orient: Callable[[Claim], tuple[str, float, float | None] | None]):
        self.ident, self.tracks, self._orient = ident, tracks, orient
        self.links: dict[str, list[Link]] = {}
        self._times: dict[str, list[float]] = {}
        self.spaces: set[str] = set()
        self._extents: dict[tuple[str, float | None], Box | None] = {}     # extent_of, asked per (space, time)
        for handle, thing in ident.things.items():
            self._add_links(handle, [*thing.attrs.get("loci.in", ()), *thing.attrs.get("loci.on", ())])
            if "loci.looked" in thing.attrs:
                self.spaces.add(handle)
        self._add_links(SELF, [claim for claim in ident.self_claims if claim.attribute == "loci.in"])
        self.regions = [link for link in self.links.get(SELF, ()) if link.kind == "in"]
        self.spaces.update(link.target for links in self.links.values() for link in links if link.kind == "in")
        self._ancestors_now: dict[str, list[str]] = {}
        self._ever: dict[str, set[str]] | None = None
        self._adjacent: dict[str, dict[str, None]] | None = None

    def _add_links(self, handle: str, claims: list) -> None:
        if not claims:
            return
        if len(claims) > 1:
            claims = sorted(claims, key=lambda claim: (claim.t, claim.recorded_at, claim.id))
        found = []
        for claim in claims:
            kind = "in" if claim.attribute == "loci.in" else "on"
            ref = claim.value.get(kind) if isinstance(claim.value, dict) else None
            target = self.ident.alias.get(ref) if isinstance(ref, str) else None
            if target is not None and target != handle:         # a target that no longer exists is absent (edge rule E4)
                found.append(Link(claim.t, kind, target, claim.run))
        if found:
            self.links[handle] = found
            self._times[handle] = [link.t for link in found]

    # --- containment ------------------------------------------------------------------------------------------------------

    def current(self, handle: str, when: float | None = None, since: object = _AUTO) -> list[Link]:
        """What the thing was in or on at `when` (None: now): the latest `in` and the latest `on` claim before `when` that was
        stated since it last arrived somewhere (`since`; its first sighting does not count as an arrival)."""
        links = self.links.get(handle)
        if not links:
            return []
        if since is _AUTO:
            track = self.tracks.get(handle)
            since = track.start_before(when) if track else None
        top = len(links) if when is None else bisect_left(self._times[handle], when)
        found: list[Link] = []
        for index in range(top - 1, -1, -1):
            link = links[index]
            if since is not None and link.t < since:     # type: ignore[operator]
                break
            if all(link.kind != other.kind for other in found):
                found.append(link)
                if len(found) == 2:
                    break
        return found

    def parents(self, handle: str, when: float | None = None, since: object = _AUTO) -> list[str]:
        """The targets of `current`, latest claim first."""
        return [link.target for link in self.current(handle, when, since)]

    def relations(self, handle: str) -> dict[str, str]:
        """What the thing is in and on now, as `{"in": handle, "on": handle}` (either may be missing)."""
        return {link.kind: link.target for link in self.current(handle)}

    def container(self, handle: str) -> str | None:
        """What the thing is in or on now (the latest such claim since it last arrived), if anything."""
        found = self.parents(handle)
        return found[0] if found else None

    def ancestors(self, handle: str, when: float | None = None) -> list[str]:
        """The containers up the chain, nearest first, to `IN_DEPTH_MAX` levels, cycles cut. `on` counts as containment."""
        if when is None and handle in self._ancestors_now:
            return self._ancestors_now[handle]
        seen, order, frontier = {handle}, [], [handle]
        for _ in range(IN_DEPTH_MAX):
            following: list[str] = []
            for node in frontier:
                for parent in self.parents(node, when):
                    if parent not in seen:
                        seen.add(parent)
                        order.append(parent)
                        following.append(parent)
            if not following:
                break
            frontier = following
        if when is None:
            self._ancestors_now[handle] = order
        return order

    def nearest_space(self, handle: str, when: float | None = None, since: object = _AUTO) -> str | None:
        """The first space up the chain from the thing's direct containers (a counter is not a space; the room it is in is)."""
        seen, frontier = {handle}, self.parents(handle, when, since)
        for _ in range(IN_DEPTH_MAX):
            following: list[str] = []
            for node in frontier:
                if node in seen:
                    continue
                seen.add(node)
                if node in self.spaces:
                    return node
                following.extend(self.parents(node, when))
            if not following:
                break
            frontier = following
        return None

    def extent_of(self, space: str, when: float | None = None) -> Box | None:
        """What the space fills: its box as `Beliefs.box` builds it (place, size, yaw), at the place it had just before `when`
        (its latest place when None); None when it has no place yet or its size draws no body. Kept per (space, time): the
        history questions ask it for every thing at the same times."""
        key = (space, when)
        if key not in self._extents:
            self._extents[key] = self._extent(space, when)
        return self._extents[key]

    def _extent(self, space: str, when: float | None) -> Box | None:
        track, thing = self.tracks.get(space), self.ident.things.get(space)
        place = None if track is None else track.place(0.0) if when is None else track.place_before(when)
        found = None if place is None or thing is None else placement.box(place, thing, self._orient)
        return found if found is not None and geometry.has_body(found) else None

    def believed_in(self, handle: str, space: str, when: float) -> bool:
        """Whether the thing was believed in the space just before `when`: through its containers, or by its place inside the
        space's extent. Never the space itself, as in `contents`."""
        if handle == space:
            return False
        if space in self.ancestors(handle, when):
            return True
        found = self.extent_of(space, when)
        track = self.tracks.get(handle)
        if found is None or track is None:
            return False
        place = track.place_before(when)
        return place is not None and place.frame == found.frame and geometry.contains(found, place.x, place.y)

    def contents(self, space: str) -> list[str]:
        """Things whose chain reaches the space, plus things whose place lies inside its extent; never the space itself."""
        found = self.extent_of(space)
        inside = []
        for handle in self.ident.things:
            if handle == space:
                continue
            if space in self.ancestors(handle):
                inside.append(handle)
            elif found is not None and handle in self.tracks:
                place = self.tracks[handle].place(0.0, found.frame)
                if place is not None and geometry.contains(found, place.x, place.y):
                    inside.append(handle)
        return inside

    def candidates(self, space: str) -> set[str]:
        """The things that could have been believed in the space at some time: those that were ever in or on anything leading to
        it, and, when the space has an extent, every placed thing. A superset; `believed_in` decides."""
        if self._ever is None:
            self._ever = {}
            for handle in self.ident.things:
                seen, stack = {handle}, [handle]
                while stack:
                    node = stack.pop()
                    for link in self.links.get(node, ()):
                        if link.target not in seen:
                            seen.add(link.target)
                            stack.append(link.target)
                for target in seen - {handle}:
                    self._ever.setdefault(target, set()).add(handle)
        found = set(self._ever.get(space, ()))
        if self.extent_of(space) is not None:
            found.update(self.tracks)
        found.discard(space)
        return found

    # --- the agent's regions and the looks ---------------------------------------------------------------------------------

    def region_runs(self) -> list[dict]:
        """Where the agent has been: runs of the same region, as `{space, from, to}` (`to` is None for the current one)."""
        runs: list[dict] = []
        for link in self.regions:
            if runs and runs[-1]["space"] == link.target:
                continue
            if runs:
                runs[-1]["to"] = link.t
            runs.append({"space": link.target, "from": link.t, "to": None})
        return runs

    def looks(self) -> list[tuple[float, str, str]]:
        """Every look at a space as `(time, run, space)`: a region claim naming it, or a `loci.looked` on it."""
        found = [(link.t, link.run, link.target) for link in self.regions]
        for handle, thing in self.ident.things.items():
            found.extend((claim.t, claim.run, handle) for claim in thing.attrs.get("loci.looked", ()))
        return found

    def coverage(self) -> dict[str, tuple[float | None, int]]:
        """Every space -> (when it was last covered, in how many observations). A look at a space covers it and every space
        whose `in` chain reaches it. `loci.looked` over an area covers no space."""
        inside: dict[str, set[str]] = {}
        for space in self.spaces:
            for above in self.ancestors(space):
                if above in self.spaces:
                    inside.setdefault(above, set()).add(space)
        last: dict[str, float] = {}
        runs: dict[str, set[str]] = {}
        for t, run, space in self.looks():
            for covered in (space, *inside.get(space, ())):
                if t > last.get(covered, float("-inf")):
                    last[covered] = t
                runs.setdefault(covered, set()).add(run)
        return {space: (last.get(space), len(runs.get(space, ()))) for space in sorted(self.spaces)}

    # --- routes ------------------------------------------------------------------------------------------------------------

    @property
    def adjacent(self) -> dict[str, dict[str, None]]:
        """The route graph: nodes are the subjects and targets of `connects`; edges are undirected."""
        if self._adjacent is None:
            graph: dict[str, dict[str, None]] = {}
            for handle, thing in self.ident.things.items():
                for claim in thing.attrs.get("loci.connects", ()):
                    for ref in claim.value.get("to", ()) if isinstance(claim.value, dict) else ():
                        target = self.ident.alias.get(ref) if isinstance(ref, str) else None
                        if target is not None and target != handle:
                            graph.setdefault(handle, {})[target] = None
                            graph.setdefault(target, {})[handle] = None
            self._adjacent = graph
        return self._adjacent

    def blockers(self) -> dict[str, list[str]]:
        """Node -> the things whose latest `blocks` claim names it."""
        found: dict[str, list[str]] = {}
        for handle, thing in self.ident.things.items():
            claim = thing.latest("loci.blocks")
            for ref in claim.value.get("to", ()) if claim and isinstance(claim.value, dict) else ():
                target = self.ident.alias.get(ref) if isinstance(ref, str) else None
                if target is not None and target != handle:
                    found.setdefault(target, []).append(handle)
        return found

    def node_of(self, handle: str) -> str | None:
        """The route node a thing stands for: itself when it is one, else the first node of its container chain."""
        if handle in self.adjacent:
            return handle
        return next((above for above in self.ancestors(handle) if above in self.adjacent), None)

    def route(self, start: str, goal: str, blocked: Callable[[str], bool]) -> list[str]:
        """The fewest-hops path over unblocked interior nodes (the endpoints may be blocked); when every path is blocked, the
        shortest path ignoring blocks; [] when the nodes are not connected."""
        graph = self.adjacent

        def search(avoid: bool) -> list[str]:
            before: dict[str, str | None] = {start: None}
            queue = deque([start])
            while queue and goal not in before:
                node = queue.popleft()
                for other in sorted(graph.get(node, ())):
                    if other not in before and not (avoid and other != goal and blocked(other)):
                        before[other] = node
                        queue.append(other)
            if goal not in before:
                return []
            path, node = [], goal
            while node is not None:
                path.append(node)
                node = before[node]
            return path[::-1]

        return search(True) or search(False)
