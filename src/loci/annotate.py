"""From what an agent says about a look to the claims that record it (BUILD-PLAN §1.2, §1.7; LEDGER-AND-MENTAL-MAP.md §2.3): the
validation and the claim rows of `seen`, `free`, `not_seen`, `same` and `different`, `note` and `region`. No math happens here:
values are stored as said, and a relative position is resolved against its look's pose when beliefs are derived. Every check runs
before anything is written.

Schema checks are in `validation`, the look itself (files, sensors, pose) in `capture`. What a schema cannot say is checked here:
exactly one position form, a relative position needing ahead_m or left_m, what a reference may name."""
from __future__ import annotations

from collections.abc import Callable, Collection, Sequence
from dataclasses import dataclass, field
from typing import Any

from . import claims
from .claims import MAP, NAME, NAME_WORDS, POSITION_FORMS, WGS84, forms_in
from .errors import LociError, join
from .identities import handle_shaped, normalise, unknown_thing

POSITION_ALLOWED = ['{"x": 1, "y": 2, "frame": "map"}', '{"lat": 51.5, "lon": -0.1}', '{"ahead_m": 2, "left_m": 0.5}']
RELATIVE_KEYS = tuple(sorted(POSITION_FORMS["relative"]))


@dataclass
class Annotated:
    """What a call says about its look, as claim rows. `rows` are drafts (`valid_from` is the look's time) without run, look,
    evidence or record time."""
    rows: list[dict[str, Any]] = field(default_factory=list)
    handles: list[str] = field(default_factory=list)          # one per seen item, in order
    created: list[dict[str, str]] = field(default_factory=list)
    fresh: set[str] = field(default_factory=set)              # handles made by this call ("new" ids and names)
    touched: list[str] = field(default_factory=list)          # the things the call said something about
    notes: list[str] = field(default_factory=list)            # what the call left out: "same[0]: already one thing"
    relative: bool = False                                    # it holds a relative position (ahead, left, up of the body)


class _Things:
    """The references of one call: a known handle or name resolves; an unknown name makes one new thing (once per normalised
    name); an unknown handle-shaped reference is refused."""

    def __init__(self, out: Annotated, time: str, resolve: Callable[[str], str | None], handles: Collection[str],
                 latest: Callable[[], Sequence[str]] | None):
        self.out, self.time, self.resolve, self.handles, self.latest = out, time, resolve, handles, latest
        self.made: dict[str, str] = {}                           # normalised name -> handle made in this call
        self.taken = set(handles)

    def known(self, ref: str, where: str, itself: bool = False) -> str:
        """A thing that must already exist (or was made by name earlier in this call). With `itself`, a known handle stands for
        itself, not for the thing it is joined to: `different` names the pair the agent named, so it can undo that join."""
        folded = ref.casefold().strip()
        found = folded if itself and folded in self.handles else self.resolve(ref) or self.made.get(normalise(ref))
        if found is None:
            raise unknown_thing(ref, where, self.handles, self.latest)
        return found

    def name_or_make(self, ref: str, where: str, source: str, kind: str | None = None) -> str:
        """The thing `ref` names, made under that name when none has it. A handle only identifies: it comes from the `kind` when one
        was said, so what a name says about one moment ("right ahead") stays in the name, which stays searchable."""
        found = self.resolve(ref) or self.made.get(normalise(ref))
        if found is not None:
            return found
        if claims.is_handle(ref):
            raise handle_shaped(ref, where, self.handles, self.latest)
        if not normalise(ref):
            raise unknown_thing(ref, where, self.handles, self.latest)
        handle = claims.new_handle(kind or ref, self.taken)
        self.taken.add(handle)
        self.made[normalise(ref)] = handle
        name = ref.strip()
        self.out.created.append({"handle": handle, "name": name, "from": source})
        self.out.fresh.add(handle)
        self.out.rows.append(row(handle, "loci.name", name, None, self.time))
        return handle


def row(subject: str, attribute: str, value: Any, uncertainty: dict | None, time: str) -> dict[str, Any]:
    return {"subject": subject, "attribute": attribute, "kind": claims.ATTRIBUTES[attribute]["kind"], "value": value,
            "uncertainty": uncertainty, "valid_from": time}


def frame_name(frame: str, where: str) -> str:
    """A metric frame's name: 1 to 40 letters, digits, _ . -, and not `wgs84`, which is reserved for lat/lon."""
    if not NAME.match(frame) or frame.casefold() == WGS84:
        raise LociError("invalid_field", f"{frame!r} cannot name a metric frame", where=where,
                        allowed=[NAME_WORDS, f"{WGS84} is reserved for lat/lon"])
    return frame


def _position(pos: dict[str, Any], where: str) -> tuple[dict[str, Any], dict[str, Any] | None]:
    """A POSITION as its claim value (as given, minus sigma_m; a metric position names its frame) and its uncertainty."""
    keys = set(pos) - {"sigma_m"}
    forms = forms_in(pos)
    if "frame" in keys and "x/y" not in forms:                  # `frame` is no form's key, it qualifies x/y: alone it is that form
        forms.insert(0, "x/y")
    if len(forms) != 1:
        raise LociError("invalid_field", "give exactly one position form", where=where, allowed=POSITION_ALLOWED)
    uncertainty = {"sigma_m": pos["sigma_m"]} if "sigma_m" in pos else None
    if forms[0] == "relative":
        if not ({"ahead_m", "left_m"} & keys):
            raise LociError("missing_field", "a relative position needs ahead_m or left_m", where=where, allowed=["ahead_m", "left_m"])
        return {key: pos[key] for key in RELATIVE_KEYS if key in pos}, uncertainty
    first, second = ("x", "y") if forms[0] == "x/y" else ("lat", "lon")
    for key in (first, second):
        if key not in pos:
            raise LociError("missing_field", f"{key} is required with {first}/{second}", where=join(where, key), allowed=["a number"])
    value = {first: pos[first], second: pos[second]}
    if forms[0] == "x/y":
        value["frame"] = frame_name(pos["frame"], join(where, "frame")) if "frame" in pos else MAP
        value.update({"z": pos["z"]} if "z" in pos else {})
    else:
        value.update({"alt": pos["alt"]} if "alt" in pos else {})
    return value, uncertainty


def compile(observation: dict[str, Any], *, time: str, resolve: Callable[[str], str | None], handles: Collection[str],
            latest: Callable[[], Sequence[str]] | None = None) -> Annotated:
    """The claim rows of what a call says about its look: `resolve` and `handles` are the current beliefs' (a handle, alias or name
    -> the canonical handle), `latest` lists handles newest first, for errors; `time` is the look's world time."""
    out = Annotated()
    things = _Things(out, time, resolve, handles, latest)
    region = things.name_or_make(observation["region"], "region", "region") if observation.get("region") else None
    seen, not_seen = observation.get("seen", []), observation.get("not_seen", [])
    refs = [_seen_refs(item, index, things) for index, item in enumerate(seen)]
    _refuse_duplicates(refs, seen)
    absent = [_absence_ref(item, index, things) for index, item in enumerate(not_seen)]
    pairs = [(name, found) for name in ("same", "different") for index, pair in enumerate(observation.get(name, []))
             if (found := _pair(pair, name, index, things, out.notes)) is not None]
    if region:
        out.rows.append(row(claims.SELF, "loci.in", {"in": region}, None, time))
    for index, (item, ref) in enumerate(zip(seen, refs, strict=True)):
        out.handles.append(ref["handle"])
        _seen_rows(item, ref, f"seen[{index}]", things)
    if observation.get("free"):
        out.rows.append(row(claims.SELF, "loci.free", [dict(corridor) for corridor in observation["free"]], None, time))
    for index, (item, ref) in enumerate(zip(not_seen, absent, strict=True)):
        _absent_rows(item, ref, f"not_seen[{index}]", out, time)
    for name, (first, second) in pairs:
        out.rows.append(row(second, "loci.same_as" if name == "same" else "loci.different", {"other": first}, None, time))
    if observation.get("note"):
        out.rows.append(row(claims.SELF, "loci.note", observation["note"], None, time))
    out.touched = list(dict.fromkeys([*out.handles, *(ref["id"] for ref in absent if "id" in ref),
                                      *(handle for _, pair in pairs for handle in pair)]))
    out.relative = any(_relative(r) for r in out.rows)
    return out


def _relative(claim_row: dict[str, Any]) -> bool:
    """Whether a claim row holds a relative position: a thing's own, or the `near` of a look over an area."""
    value = claim_row["value"].get("near") if claim_row["attribute"] == "loci.looked" else (
        claim_row["value"] if claim_row["attribute"] == "loci.position" else None)
    return isinstance(value, dict) and any(key in value for key in RELATIVE_KEYS)


def _seen_refs(item: dict[str, Any], index: int, things: _Things) -> dict[str, Any]:
    """Resolve what one seen item names, in the order of §1.7: its id, then in, on, connects and blocks."""
    where = f"seen[{index}]"
    ref: dict[str, Any] = {}
    if item["id"].strip().casefold() == "new":
        if not item.get("kind"):
            raise LociError("missing_field", 'id "new" needs a kind', where=f"{where}.kind", allowed=['{"id": "new", "kind": "mug"}'])
        ref["handle"] = claims.new_handle(item["kind"], things.taken)
        things.taken.add(ref["handle"])
        things.out.fresh.add(ref["handle"])
    else:
        ref["handle"] = things.name_or_make(item["id"], f"{where}.id", "seen", item.get("kind"))
    for key in ("in", "on"):
        if key in item:
            ref[key] = things.name_or_make(item[key], f"{where}.{key}", key)
    for key in ("connects", "blocks"):
        if key in item:
            ref[key] = list(dict.fromkeys(things.name_or_make(name, f"{where}.{key}[{n}]", key) for n, name in enumerate(item[key])))
    return ref


def _refuse_duplicates(refs: list[dict[str, Any]], seen: list[dict[str, Any]]) -> None:
    first: dict[str, int] = {}
    for index, ref in enumerate(refs):
        if ref["handle"] in first:
            raise LociError("duplicate_in_seen", f"{seen[index]['id']!r} is the same thing as seen[{first[ref['handle']]}]",
                            where=f"seen[{index}].id", allowed=["one item per thing"])
        first[ref["handle"]] = index


def _size(item: dict[str, Any], where: str) -> tuple[dict[str, float], dict[str, float] | None]:
    """The size of a seen item (as given, minus sigma_m) and its uncertainty."""
    size = item.get("size_m", {})
    dimensions = {key: value for key, value in size.items() if key != "sigma_m"}
    if "r" in dimensions and {"w", "d", "h"} & set(dimensions):
        raise LociError("invalid_field", "give a radius r, or any of w, d and h, not both", where=f"{where}.size_m",
                        allowed=['{"r": 0.5}', '{"w": 1, "d": 2, "h": 3}'])
    if "sigma_m" in size and not dimensions:
        raise LociError("invalid_field", "sigma_m is the doubt of a size: give r, or any of w, d and h", where=f"{where}.size_m.sigma_m",
                        allowed=['{"r": 0.5, "sigma_m": 0.05}', '{"w": 1, "d": 2, "h": 3, "sigma_m": 0.1}'])
    return dimensions, {"sigma_m": size["sigma_m"]} if "sigma_m" in size else None


def _seen_rows(item: dict[str, Any], ref: dict[str, Any], where: str, things: _Things) -> None:
    out, handle = things.out, ref["handle"]
    confidence = {"p": item["confidence"]} if "confidence" in item else None
    size, size_doubt = _size(item, where)
    if "yaw_sigma_deg" in item and "yaw_deg" not in item:
        raise LociError("invalid_field", "yaw_sigma_deg is the doubt of yaw_deg", where=f"{where}.yaw_sigma_deg", allowed=["yaw_deg beside it"])
    position = _position(item["at"], f"{where}.at") if "at" in item else None
    made_name = next((made["name"] for made in out.created if made["handle"] == handle), None)

    def add(attribute: str, value: Any, uncertainty: dict | None = None) -> None:
        out.rows.append(row(handle, attribute, value, uncertainty, things.time))

    add("loci.seen", {}, confidence)
    if "kind" in item:
        add("loci.kind", item["kind"], confidence)
    if "name" in item and item["name"].strip() != made_name:
        add("loci.name", item["name"].strip())
    for key, attribute in (("dynamics", "loci.dynamics"), ("description", "loci.description"), ("attributes", "loci.attributes")):
        if key in item:
            add(attribute, item[key])
    if position:
        add("loci.position", *position)
    if size:
        add("loci.size", size, size_doubt)
    if "yaw_deg" in item:
        add("loci.yaw", item["yaw_deg"], {"yaw_sigma_deg": item["yaw_sigma_deg"]} if "yaw_sigma_deg" in item else None)
    for key in ("in", "on"):
        if key in ref:
            add(f"loci.{key}", {key: ref[key]})
    if "state" in item:
        add("loci.state", item["state"])
    for key in ("connects", "blocks"):
        if key in ref:
            add(f"loci.{key}", {"to": ref[key]})


def _absence_ref(item: dict[str, Any], index: int, things: _Things) -> dict[str, Any]:
    where = f"not_seen[{index}]"
    given = [key for key in ("id", "in", "near") if key in item]
    if len(given) != 1:
        raise LociError("invalid_field", "give exactly one of id, in or near", where=where,
                        allowed=['{"id": "mug-1a2b"}', '{"in": "kitchen", "kinds": ["cat"]}', '{"near": {"x": 1, "y": 2}, "radius_m": 3}'])
    key = given[0]
    if key == "near" and "radius_m" not in item:
        raise LociError("missing_field", "an area needs radius_m", where=f"{where}.radius_m", allowed=["a number above 0"])
    if key != "near" and "radius_m" in item:
        raise LociError("invalid_field", "radius_m goes with near", where=f"{where}.radius_m", allowed=["near with radius_m"])
    if key == "id" and "kinds" in item:
        raise LociError("invalid_field", "kinds goes with in or near", where=f"{where}.kinds", allowed=["in", "near"])
    if key == "id":
        return {"id": things.known(item["id"], f"{where}.id")}
    if key == "in":
        return {"in": things.name_or_make(item["in"], f"{where}.in", "not_seen")}
    return {}


def _absent_rows(item: dict[str, Any], ref: dict[str, Any], where: str, out: Annotated, time: str) -> None:
    kinds = {"kinds": item["kinds"]} if "kinds" in item else {}
    if "id" in ref:
        out.rows.append(row(ref["id"], "loci.absent", {}, None, time))
    elif "in" in ref:
        out.rows.append(row(ref["in"], "loci.looked", kinds, None, time))
    else:
        near, sigma = _position(item["near"], f"{where}.near")
        out.rows.append(row(claims.PLACE, "loci.looked", {"near": near, "radius_m": item["radius_m"], **kinds}, sigma, time))


def _pair(pair: list[str], name: str, index: int, things: _Things, notes: list[str]) -> tuple[str, str] | None:
    """The two things of a `same` or `different` pair; None for a `same` that says what is true already (it writes nothing).
    `different` takes a known handle as itself, so it can undo a join; a name still means the thing it names."""
    where = f"{name}[{index}]"
    first, second = (things.known(ref, f"{where}[{n}]", itself=name == "different") for n, ref in enumerate(pair))
    if first != second:
        return first, second
    if name == "same":
        notes.append(f"{where}: already one thing")
        return None
    raise LociError("same_thing", f"{pair[0]!r} and {pair[1]!r} are one thing", where=where, allowed=["two different handles"])
