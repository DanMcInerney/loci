"""The canonical form of what an agent sends (PLUG-AND-PLAY §4): a call that says one thing in a form the schema does not take
is rewritten into the form it does, and every rewrite is named, so the agent learns the form from the reply and nothing is lost.

Only what has one reading is rewritten: a `request_id` copied from another server is dropped; the old names `self` (with its
`heading_deg` and `heading_sigma_deg`) and `evidence` are the new `pose` (`yaw_deg`, `yaw_sigma_deg`) and `files`; one object or
string where a list is meant is wrapped; a `sigma_m` or `frame` beside `at` goes into it; a `note` on a thing is a description; a
`state` too long to be a state keeps its full text in the description; a `radius_m` inside `near` goes beside it (in a recall's `looks`
too); a size of a radius and a height is the cylinder's width, depth and height; any other plain
scalar on a seen item is an attribute, unless its name is a near-miss of a field (a typo is refused, never filed away); a `pose` or
`sensor` sent as the JSON text of an object is the object; a time with no zone (a sensor header's clock) is read as UTC. In a recall,
`brief` beside another form is dropped (alone it is the brief), and `self` with `what` or `radius_m` is `near` the robot. Everything
else is left for `validation.check` to refuse, as before. An already canonical call is returned as it came, with no notes.
Standard library only."""
from __future__ import annotations

import copy
import difflib
import json
import math
import string
from typing import Any

from . import contract, stamps
from .claims import MAP, POSITION_FORMS, SELF, forms_in
from .errors import LociError

CLOSE = 0.8                                      # how alike a key must be to a field's name to count as a typo of it (difflib ratio)
ELLIPSIS = "…"
_SEEN = contract.REMEMBER["properties"]["seen"]["items"]["properties"]
_ABSENCE = ("radius_m", "kinds")                 # what a not_seen item holds beside its `near`
_OLD_POSE = {"heading_deg": "yaw_deg", "heading_sigma_deg": "yaw_sigma_deg"}    # the old names of a pose's keys
_HANDLED = {"note", "sigma_m", "frame"}          # seen-item keys with a rule of their own
# Never filed as attributes: the keys with a rule of their own, and the position keys (a number under one was meant as a position).
_SKIP = _HANDLED | {key for names in POSITION_FORMS.values() for key in names}


def canonicalize(tool: str, arguments: dict[str, Any]) -> tuple[dict[str, Any], list[str]]:
    """The arguments of a call in canonical form (a copy; the call's own are untouched) and a short note for each rewrite."""
    call, notes = copy.deepcopy(arguments), []
    if tool == "remember":
        _remember(call, notes)
    elif tool == "recall":
        _recall(call, notes)
    if "request_id" in call:
        del call["request_id"]
        notes.append("request_id dropped")
    return call, notes


def cut(text: str, limit: int) -> str:
    """`text` within `limit` characters: cut at a word boundary and ended with an ellipsis (a single long word is cut where it is)."""
    if len(text) <= limit:
        return text
    head = text[:limit - 1]
    if not (text[limit - 1].isspace() or head[-1:].isspace()):
        words = head.rsplit(None, 1)
        head = words[0] if len(words) == 2 else head
    return head.rstrip(string.whitespace + ",;:") + ELLIPSIS


def _form(position: dict[str, Any]) -> str | None:
    """The one form a position's keys belong to ('x/y', 'lat/lon' or 'relative'); None for none or several."""
    forms = forms_in(position)
    return forms[0] if len(forms) == 1 else None


def _renamed(call: dict[str, Any], notes: list[str]) -> None:
    """`self` is the `pose`, `evidence` the `files`, and a pose's `heading_deg` and `heading_sigma_deg` its `yaw_deg` and
    `yaw_sigma_deg`; a call that holds both the old and the new name is left for the schema to refuse."""
    if "self" in call and "pose" not in call:
        call["pose"] = call.pop("self")
        notes.append("self renamed pose")
    pose = call.get("pose")
    if isinstance(pose, dict):
        for old, new in _OLD_POSE.items():
            if old in pose and new not in pose:
                pose[new] = pose.pop(old)
                notes.append(f"pose.{old} renamed {new}")
    if "evidence" in call and "files" not in call:
        call["files"] = call.pop("evidence")
        notes.append("evidence renamed files")


def _parsed(call: dict[str, Any], notes: list[str]) -> None:
    """A pose or a sensor map sent as the JSON text of an object (a client that sends a union as a string) is that object."""
    for key in ("self", "pose", "sensor"):
        value = call.get(key)
        if isinstance(value, str) and value.lstrip().startswith("{"):
            try:
                found = json.loads(value)
            except ValueError:
                continue
            if isinstance(found, dict):
                call[key] = found
                notes.append(f"{key} parsed from a JSON string into an object")


def _utc(holder: Any, key: str, where: str, notes: list[str]) -> None:
    """A time with no zone is read as UTC, as a sensor's header clock is: it is rewritten with its zone, and the note says so."""
    value = holder.get(key) if isinstance(holder, dict) else None
    if isinstance(value, str) and stamps.zoneless(value):
        try:
            holder[key] = stamps.parse(value, where)
        except LociError:
            return                                   # a time no calendar holds is refused by the check, as before
        notes.append(f"{where} {value!r} read as UTC (it names no zone)")


def _recall(call: dict[str, Any], notes: list[str]) -> None:
    for key in ("as_of", "known_at", "changes_since"):
        _utc(call, key, key, notes)
    for key in ("since", "until"):
        _utc(call.get("looks"), key, f"looks.{key}", notes)
    _brief(call, notes)
    if call.get("self") is True and "near" not in call and {"what", "radius_m"} & call.keys():
        del call["self"]
        call["near"] = {"id": SELF}
        notes.append("self with what or radius_m became near {id: self}")
    looks = call.get("looks")
    near = looks.get("near") if isinstance(looks, dict) else None
    if isinstance(near, dict) and "radius_m" in near and "radius_m" not in looks:
        looks["radius_m"] = near.pop("radius_m")
        notes.append("looks.near.radius_m moved up to looks.radius_m")


def _brief(call: dict[str, Any], notes: list[str]) -> None:
    """`brief` beside another form is "keep the reply short", which has one reading: the other form, and `brief` alone is the brief."""
    if call.get("brief") is True and any(key != "brief" and call.get(key) not in (None, False) for key in contract.RECALL_FORMS):
        del call["brief"]
        notes.append("brief dropped (it is a form of its own: beside another form it says nothing)")


def _remember(call: dict[str, Any], notes: list[str]) -> None:
    _parsed(call, notes)
    _renamed(call, notes)
    _utc(call, "time", "time", notes)
    for key, kind in (("seen", dict), ("not_seen", dict), ("free", dict), ("files", str)):
        if isinstance(call.get(key), kind):
            call[key] = [call[key]]
            notes.append(f"{key} wrapped in a list")
    for key in ("same", "different"):
        pair = call.get(key)
        if isinstance(pair, list) and len(pair) == 2 and all(isinstance(ref, str) for ref in pair):
            call[key] = [pair]
            notes.append(f"{key} wrapped as one pair in a list")
    pose = call.get("pose")
    frame = pose.get("frame") if isinstance(pose, dict) else None
    mine = frame if isinstance(frame, str) and frame else MAP
    for index, item in enumerate(call["seen"] if isinstance(call.get("seen"), list) else ()):
        if isinstance(item, dict):
            _seen(item, f"seen[{index}]", mine, notes)
    for index, item in enumerate(call["not_seen"] if isinstance(call.get("not_seen"), list) else ()):
        if isinstance(item, dict):
            _not_seen(item, f"not_seen[{index}]", mine, notes)


def _seen(item: dict[str, Any], where: str, mine: str, notes: list[str]) -> None:
    at = item.get("at")
    if isinstance(at, dict):
        if "sigma_m" in item and "sigma_m" not in at:
            at["sigma_m"] = item.pop("sigma_m")
            notes.append(f"{where}.sigma_m moved into {where}.at")
        if "frame" in item and "frame" not in at and _form(at) == "x/y":
            at["frame"] = item.pop("frame")
            notes.append(f"{where}.frame moved into {where}.at")
        _relative(at, f"{where}.at", mine, notes)
    _cylinder(item, where, notes)
    _description(item, where, notes)
    _attributes(item, where, notes)


def _cylinder(item: dict[str, Any], where: str, notes: list[str]) -> None:
    """A size of a radius and a height (and its doubt) is a cylinder: as wide and deep as its diameter."""
    size = item.get("size_m")
    if isinstance(size, dict) and {"r", "h"} <= size.keys() <= {"r", "h", "sigma_m"} and _number(size["r"]):
        diameter = 2 * size["r"]
        item["size_m"] = {"w": diameter, "d": diameter, **{key: value for key, value in size.items() if key != "r"}}
        notes.append(f"{where}.size_m {{r, h}} became {{w, d, h}} (w and d are the diameter, 2r)")


def _number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _relative(position: dict[str, Any], where: str, mine: str, notes: list[str]) -> None:
    """A relative position is in the pose's frame already: a frame beside it that is the pose's own says nothing, another is a question."""
    if _form(position) == "relative" and position.get("frame") == mine:
        del position["frame"]
        notes.append(f"{where}.frame dropped (a relative position is in the pose's frame)")


def _description(item: dict[str, Any], where: str, notes: list[str]) -> None:
    """A `note` on a thing, and a `state` too long to be one, go into its description."""
    limit = _SEEN["description"]["maxLength"]
    old = item.get("description")
    if not (old is None or isinstance(old, str) and len(old) <= limit):      # a description already refused stays as it is
        return
    note = item.get("note")
    if isinstance(note, str):
        del item["note"]
        if note.strip():
            had = isinstance(old, str) and bool(old.strip())
            joined = _join(item, note.strip(), limit)
            notes.append(f"{where}.note {'joined to' if had else 'became'} {where}.description{joined}")
        else:
            notes.append(f"{where}.note dropped (empty)")
    state, room = item.get("state"), _SEEN["state"]["maxLength"]
    if isinstance(state, str) and len(state) > room:
        item["state"] = cut(state, room)
        joined = _join(item, state, limit)
        notes.append(f"{where}.state cut to {room} characters, its full text joined to {where}.description{joined}")


def _join(item: dict[str, Any], text: str, limit: int) -> str:
    """Add `text` to the description as `description; text`, cut to `limit`; the note part saying so when it was cut."""
    old = item.get("description")
    joined = f"{old}; {text}" if isinstance(old, str) and old.strip() else text
    item["description"] = cut(joined, limit)
    return f", cut to {limit} characters" if len(joined) > limit else ""


def _attributes(item: dict[str, Any], where: str, notes: list[str]) -> None:
    """A plain scalar under a name that is no field, and no near-miss of one, is an attribute of the thing."""
    limit = _SEEN["attributes"]["maxProperties"]
    for key in [key for key in item if isinstance(key, str) and key not in _SEEN and key not in _SKIP]:
        value, attributes = item[key], item.get("attributes", {})
        scalar = isinstance(value, (str, bool, int)) or isinstance(value, float) and math.isfinite(value)
        if not scalar or not isinstance(attributes, dict) or key in attributes or len(attributes) >= limit \
                or difflib.get_close_matches(key.casefold(), [*_SEEN, *_HANDLED], n=1, cutoff=CLOSE):
            continue
        item["attributes"] = {**attributes, key: item.pop(key)}
        notes.append(f"{where}.{key} moved into {where}.attributes")


def _not_seen(item: dict[str, Any], where: str, mine: str, notes: list[str]) -> None:
    near = item.get("near")
    if isinstance(near, dict):
        for key in _ABSENCE:
            if key in near and key not in item:
                item[key] = near.pop(key)
                notes.append(f"{where}.near.{key} moved up to {where}.{key}")
        _relative(near, f"{where}.near", mine, notes)
