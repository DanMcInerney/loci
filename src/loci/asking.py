"""How a recall question is read (BUILD-PLAN §1.2, edge rule E8): which key is the form, which keys may filter it, durations,
references to things, the place `near` stands for (`target`), and the words of `what`. The schema (`contract.RECALL`) has already
checked the keys and their types, so nothing here repeats it. The answers are in `questions` (`ANSWERS`) and `measure`."""
from __future__ import annotations

import math
import re
from collections.abc import Collection
from dataclasses import dataclass

from . import cones, identities, placement
from .claims import MAP, SELF, WGS84, forms_in
from .contract import RECALL_EVERY, RECALL_FORMS
from .derive import Beliefs
from .errors import LociError
from .geometry import Vec

_FLAGS = ("brief", "coverage", "self")
_DURATION = re.compile(r"^\s*(\d+(?:\.\d+)?)\s*([smhd]?)\s*$")
_SECONDS = {"": 1.0, "s": 1.0, "m": 60.0, "h": 3_600.0, "d": 86_400.0}
NEAR_FORMS = ["{x, y, z?, frame?}", "{lat, lon}", "{id}"]
_LOOKSNEAR_FORMS = ['"sofa-9f00"', '{"x": 1, "y": 2}']
# What `near` may be, in the words of each place that reads one, keyed by `where` (a place not listed speaks as `near` does): (the
# refusal of an empty one and what it allows, the refusal of one with no point in it and what it allows).
_NEAR_WORDS = {
    "near": (("near must be an object", NEAR_FORMS), ("near needs x and y, lat and lon, or id", NEAR_FORMS)),
    "looks.near": (("near is a thing, or a point {x, y, z?, frame?} or {lat, lon, alt?}", _LOOKSNEAR_FORMS),
                   ("near needs x and y, or lat and lon", ['{"x": 1, "y": 2}', '{"lat": 51.5, "lon": -0.1}'])),
}


# Where `what` works, from the table of forms: asked of a form that takes none, a refusal says where, and how to get a thing's looks.
_WHAT_FORMS = [f"{form} with {', '.join(filters)}" for form, filters in RECALL_FORMS.items() if "what" in filters or form == "what"]
_WHAT_FORMS.append("recall id (it lists the looks that saw a thing)")


def _where(where: str) -> str:
    return where if where.startswith("recall.") else f"recall.{where}"


def refuse(message: str, where: str, allowed: list[str]) -> LociError:
    return LociError("invalid_recall", message, where=_where(where), allowed=allowed)


# --- reading the question ------------------------------------------------------------------------------------------------------

def form_of(question: dict) -> tuple[str, dict]:
    """The form and the question's keys. What the schema says is not checked again; what it cannot say is: a false flag is no form
    key, a key that cannot filter the form, `radius_m` without `near`."""
    keys = {key: value for key, value in question.items() if key != "detail" and not (key in _FLAGS and value is False)}
    form = next((key for key in RECALL_FORMS if key in keys), "brief")
    filters = (*RECALL_FORMS[form], *RECALL_EVERY)
    for key in keys:
        if key == form or key in filters:
            continue
        taken = ", ".join(RECALL_FORMS[form]) or "no filters"
        allowed = [f"{form} with {name}" for name in RECALL_FORMS[form]] or [f"{form} alone"]
        raise refuse(f"{key} cannot filter the {form} form (it takes: {taken}; and as_of, known_at, limit)", key,
                     _WHAT_FORMS if key == "what" else allowed)
    if "radius_m" in keys and "near" not in keys:
        raise refuse("radius_m needs near", "radius_m", ["near together with radius_m"])
    return form, keys


def seconds(value: float | str, where: str) -> float:
    """A duration: seconds, or "30m", "2h", "1d"."""
    if isinstance(value, str):
        match = _DURATION.match(value)
        amount, unit = (float(match.group(1)), match.group(2)) if match else (0.0, "")
    else:
        amount, unit = float(value), ""
    if not amount > 0:
        raise refuse(f"{value!r} is not a duration", where, ['"30m", "2h", "1d" or seconds'])
    return amount * _SECONDS[unit]


def resolve_thing(b: Beliefs, ref: str, where: str) -> str:
    """The canonical handle `ref` (a handle, alias or name) names; `unknown_thing` offers the handles that could have been meant:
    those sharing its kind word, else the ones last claimed about (`Beliefs.latest_things`)."""
    handle = b.resolve(ref)
    if handle is None:
        raise identities.unknown_thing(ref, _where(where), b.things, b.latest_things)
    return handle


# --- the place `near` stands for -----------------------------------------------------------------------------------------------

@dataclass(frozen=True, slots=True)
class Target:
    """A place and how far around it counts: its `frame`, its `point` (a height only when `z_known`, else 0), `radius_m` around it, and
    the thing it stands for, if any."""
    frame: str
    point: Vec
    z_known: bool
    radius_m: float = 0.0
    handle: str | None = None


@dataclass(frozen=True, slots=True)
class Unplaced:
    """A `near` with no place to measure against: why, and the thing it named, if any."""
    reason: str
    handle: str | None = None


def _robot(b: Beliefs, radius: float | None) -> Target | Unplaced:
    """The robot, as a place: its latest known pose, `radius` around it (0 when none is given)."""
    if not b.core.geo.track:
        return Unplaced("you have no recorded pose yet")
    pose = b.core.geo.track[-1]
    return Target(pose.frame, (pose.x, pose.y, pose.z or 0.0), pose.z is not None, radius or 0.0)


def _thing(b: Beliefs, ref: str, where: str, radius: float | None) -> Target | Unplaced:
    """The thing `ref` names (`self`: the robot) as a place."""
    if ref == SELF:
        return _robot(b, radius)
    handle = resolve_thing(b, ref, where)
    box = b.box(handle)
    if box is None:
        return Unplaced(f"{handle} has no recorded position", handle)
    if radius is None:                                  # a thing's own radius is its 95% radius, at the doubt of its last sighting
        radius = placement.R95 * (cones.sighted(b, handle) or box).sigma_m
    return Target(box.frame, box.centre, box.z_known, radius, handle)


def target(b: Beliefs, near: str | dict, where: str, radius: float | None = None) -> Target | Unplaced:
    """`near` (a thing, `{id}`, `{lat, lon, alt?}` or `{x, y, z?, frame?}`) as the place it stands for, `radius` around it (a thing's
    own 95% radius, a point's 0, when none is given). `self` is the robot, where a thing is named. Refused when it holds more than one
    of those forms. Unplaced for a thing with no position, for `self` before any pose and for a lat/lon with nothing to be measured
    against."""
    if isinstance(near, str):
        return _thing(b, near, where, radius)
    empty, no_point = _NEAR_WORDS.get(where, _NEAR_WORDS["near"])
    if not near:
        raise refuse(empty[0], where, empty[1])
    forms = [*forms_in(near), *(["id"] if "id" in near else [])]
    if len(forms) > 1:                                  # one reading only: loci never picks between two places the agent gave
        raise refuse(f"near holds {' and '.join(forms)} together; give one of them", where, no_point[1])
    if forms == ["id"]:
        return _thing(b, near["id"], f"{where}.id", radius)
    if forms == ["lat/lon"] and near.keys() >= {"lat", "lon"}:
        frame, x, y, z = b.core.geo.point(near["lat"], near["lon"], near.get("alt"))
        if frame == WGS84 and b.core.geo.origin is None:
            return Unplaced("nothing has a lat/lon yet, so a lat/lon place has no neighbours")
        return Target(frame, (x, y, z or 0.0), z is not None, radius or 0.0)
    if forms == ["x/y"] and near.keys() >= {"x", "y"}:
        z = near.get("z")
        return Target(str(near.get("frame") or MAP), (float(near["x"]), float(near["y"]), float(z or 0.0)), z is not None, radius or 0.0)
    raise refuse(no_point[0], where, no_point[1])


def far(distance: float | None) -> float:
    """A distance for sorting and filtering; a thing with no place in the frame is infinitely far."""
    return math.inf if distance is None else distance


def distance_to(b: Beliefs, centre: Target | None, handle: str) -> float | None:
    place = b.place(handle) if centre else None
    if centre is None or place is None or place.frame != centre.frame:
        return None
    return math.hypot(place.x - centre.point[0], place.y - centre.point[1])


# --- search --------------------------------------------------------------------------------------------------------------------

def _tokens(b: Beliefs, handle: str, described: bool = True) -> set[str]:
    """The words of a thing: its kinds, names, handles and attribute values, and (`described`) its description, which is free text."""
    cache = b.memo("tokens", dict)
    if (handle, described) not in cache:
        thing = b.things[handle]
        words = [*thing.kinds, thing.kind, *thing.names, *thing.members]
        if described:
            words += [str(claim.value) for claim in thing.attrs.get("loci.description", ())[-1:]]
        words += [str(value) for claim in thing.attrs.get("loci.attributes", ()) if isinstance(claim.value, dict)
                  for value in claim.value.values()]
        cache[handle, described] = {word for text in words for word in identities.tokens(text)}
    return cache[handle, described]


@dataclass(frozen=True, slots=True)
class Matched:
    """The things a `what` found: the candidates that hold the most of its `words` (`held` of them, so all of them when any candidate
    holds every word), or none when no candidate holds any."""
    handles: list[str]
    held: int
    words: int
    query: str

    @property
    def partial(self) -> bool:
        return bool(self.handles) and self.held < self.words

    @property
    def says(self) -> str:
        """`2 of 5 words of "tote crate rack"`: how much of the query the things hold."""
        return f'{self.held} of {self.words} words of "{self.query}"'


def matching(b: Beliefs, query: str, where: str, among: Collection[str] | None = None) -> Matched:
    """The things among `among` (the candidates the form can return; all things when None) that hold every word of `query`, in any of
    their words; when none does, those that hold the most of them in their kinds, names, handles and attributes (a description is
    free text, whose "a", "on" and "the" would match anything). An agent's list of alternatives still finds the best of them."""
    wanted = set(identities.tokens(query))
    if not wanted:
        raise refuse("what needs at least one word", where, ["words of a kind, name, description or note"])
    pool = [handle for handle in b.things if among is None or handle in among]
    every = [handle for handle in pool if wanted <= _tokens(b, handle)]
    if every:
        return Matched(every, len(wanted), len(wanted), query)
    held = {handle: len(wanted & _tokens(b, handle, described=False)) for handle in pool}
    best = max(held.values(), default=0)
    return Matched([handle for handle, count in held.items() if best and count == best], best, len(wanted), query)
