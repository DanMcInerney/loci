"""What a look's cones hold (LEDGER-AND-MENTAL-MAP.md §2.4, §3.1). A cone says a place was in a sensor's view, never that anything was
seen there (`geometry.reaches`): walls and occlusion are unknown to loci, so a list of what a cone held is a prompt to look again, never
evidence that a thing is missing or present.

- `believed`: the things that can hold a place or lie in a cone: placed, not a space (a room holds everything in it), and believed
  present (`P_GONE`), each as a box with the doubt it had when last sighted. A mobile thing's place doubt grows at its walking pace
  while it is unseen; that growth says it may have gone, which its presence already says (it decays with the thing's persistence), and
  a shell that swelled with it would hold the whole map. So a shell is the doubt of the sighting, and `b.box` keeps the grown doubt
  for a distance.

`held` is read by the reply to a `remember` (the things the call did not mention), by `view`'s legend (the things the look's
annotations do not name) and by `measure` (`looks` and the three states). `notes_of` is read by a thing's own answer."""
from __future__ import annotations

import math
from collections.abc import Collection
from dataclasses import replace

from .claims import Claim
from .derive import Beliefs
from .geometry import Box, reaches
from .looks import Look
from .persistence import P_GONE

CONE_MAX = 3                    # things a `remember` reply names from the cones; `view` lists up to `contract.LIMIT`


def sighted(b: Beliefs, handle: str) -> Box | None:
    """The box of a thing (its canonical handle) at `b.now` with the place doubt it had when last sighted (a mobile thing's own doubt
    grows, see the module's text); None for a thing with no place, an unknown one, and a space."""
    box, track = b.box(handle), b.core.tracks.get(handle)
    if box is None or handle in b.core.spaces.spaces:
        return None
    return replace(box, sigma_m=track.current().sigma) if track is not None and track.mobile else box


def believed(b: Beliefs, skip: Collection[str] = ()) -> list[tuple[str, Box]]:
    """The things that can hold a place or lie in a cone (the module's text), with the doubt of their last sighting; the `skip` handles
    are left out."""
    found = []
    for handle in b.things:
        p = b.p_present(handle)
        box = sighted(b, handle) if handle not in skip and p is not None and p >= P_GONE else None
        if box is not None:
            found.append((handle, box))
    return found


def held(b: Beliefs, look: Look, skip: Collection[str] = ()) -> list[tuple[str, float]]:
    """The believed things whose place lies inside any of the look's cones, as (handle, metres from the robot's body), nearest first. A
    thing counts where its fused place is (`reaches`). Spaces, the `skip` handles and things placed in another frame than the look's
    are left out; a look with no pose or no sensor holds nothing."""
    if look.body is None or not look.views:
        return []
    cones = [view.cone() for view in look.views]
    found = [(math.dist(box.centre, look.body.position), handle) for handle, box in believed(b, skip)
             if box.frame == look.frame and any(reaches(cone, box.centre, box.z_known) for cone in cones)]
    return [(handle, distance) for distance, handle in sorted(found)]


def notes_of(b: Beliefs, handle: str) -> list[Claim]:
    """The agent's notes written at a look that named the thing or had it in view, the latest look first, so that what a note says of
    a look comes back with the things of that look. In view: the place the thing had just before the look lay in one of its cones. The
    join reads no word of a note (VISION §2). A space lies in no cone (the module's text), so only naming it counts."""
    ident, track = b.core.ident, None if handle in b.core.spaces.spaces else b.core.tracks.get(handle)

    def in_view(claim: Claim) -> bool:
        look, place = b.looks.look(claim.look or claim.run), track.place_before(claim.t) if track is not None else None
        return (place is not None and place.frame == look.frame
                and any(reaches(view.cone(), (place.x, place.y, place.z or 0.0), place.z is not None) for view in look.views))

    return [claim for claim in reversed(ident.notes()) if handle in ident.seen_by_look.get(claim.look or claim.run, ()) or in_view(claim)]
