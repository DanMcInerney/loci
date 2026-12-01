"""The claim vocabulary of the plug-and-play memory (BUILD-PLAN §1.6): which attributes exist, what shape their values
have, how thing handles look, and how the claims in force are read back from the ledger.

Values hold what the agent said: nothing derived is written (relative positions stay relative, a missing sigma stays
missing, lat/lon stay lat/lon). Beliefs are derived from these claims elsewhere and are never stored."""
from __future__ import annotations

import json
import re
import secrets
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from . import stamps
from .ledger import Ledger

SELF = "self"                                  # the agent's body: poses, regions and notes, never `seen`
PLACE = "place"                                # the subject of what a look says of an area (`loci.looked` with `near`, `loci.still`)
RETRACT = "loci.retract"
DYNAMICS = ("fixed", "movable", "mobile", "transient")
RELATIONS = ("in", "on", "connects", "blocks")  # the only relations
# A handle is slug(kind)-<4 to 6 hex digits>, and the hex part holds at least one letter, so a label such as `bay-0012`
# or `aisle-2024` is a name, never an unknown handle (edge rule E5).
HANDLE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*-(?=[0-9a-f]*[a-f])[0-9a-f]{4,6}$")
SLUG_MAX = 24
HEX_TRIES = 100                                # collisions at 4 hex digits before the handle takes 6
# Facts, not estimates: a look may state several of them, so a later claim replaces only an identical one (`standing`).
BY_VALUE = frozenset(("loci.looked", "loci.note", "loci.same_as", "loci.different"))
# What a loop that records the looks writes of each (AFTER-THE-KILL-RULE §10.1): the recorded role's agent annotates, never withdraws these.
RECORDED = frozenset(("loci.pose", "loci.setup", "loci.mounts", "loci.context"))

MAP = "map"
WGS84 = "wgs84"
VIEW = "view-"                  # a view frame is VIEW and the look's id
NAME = re.compile(r"^[A-Za-z0-9_.-]{1,40}$")       # what a frame or a sensor may be called (the one pattern: `NAME_WORDS` says it)
NAME_WORDS = "1 to 40 letters, digits, _ . -"
# The keys that make a position (or a pose) one of its forms; `frame` is no form's key, it qualifies x/y.
POSITION_FORMS: dict[str, frozenset[str]] = {"x/y": frozenset({"x", "y", "z"}), "lat/lon": frozenset({"lat", "lon", "alt"}),
                                             "relative": frozenset({"ahead_m", "left_m", "up_m"})}


def view_frame(look: str) -> str:
    """The frame of one look's own view: the viewer at its origin facing +x, so x is `ahead_m`, y `left_m` and z `up_m`. A look's
    id is unique, so the name is too; it passes the frame-name rules (at most 40 letters, digits, _ . -)."""
    return VIEW + look


def is_view(frame: str) -> bool:
    return frame.startswith(VIEW)


def is_world(frame: str) -> bool:
    """Whether a frame holds things beside each other over looks: `map`, or any frame a writer named (a loop's odometry `pose`, say);
    not a look's own view frame, nor `wgs84`, which joins `map`."""
    return frame != WGS84 and not is_view(frame)


def forms_in(value: Mapping[str, Any]) -> list[str]:
    """The names of the position forms whose keys appear in `value`, in the order of `POSITION_FORMS`."""
    return [form for form, keys in POSITION_FORMS.items() if keys & value.keys()]

_POSITION = "POSITION as given, minus sigma_m"
ATTRIBUTES: dict[str, dict[str, Any]] = {
    "loci.pose": {"kind": "observation", "subject": "self",
                  "value": 'the POSE as given, minus its doubts: {"x", "y", "z"?, "frame"?, "yaw_deg"?, ...} | {"lat", "lon", "alt"?, '
                           '"compass_deg"?} | {"from": look, "ahead_m"?, "left_m"?, "up_m"?, "turn_deg"?} | "same"; with "pitch_deg"?, "roll_deg"?',
                  "uncertainty": '{"sigma_m"?, "yaw_sigma_deg"?, "pitch_sigma_deg"?, "roll_sigma_deg"?} or null', "from": "pose"},
    "loci.setup": {"kind": "declaration", "subject": "self", "value": '{"body"?: {"r"|"w","d"?,"h"?}, "sensors"?: {name: SENSOR}}',
                   "uncertainty": None, "from": "setup (cites no look)"},
    "loci.context": {"kind": "declaration", "subject": "self", "value": '"began"', "uncertainty": None,
                     "from": "context: \"began\" (the agent's context began anew before the call's look; said by the loop, or the agent)"},
    "loci.mounts": {"kind": "observation", "subject": "self", "value": "{sensor: MOUNT}", "uncertainty": None, "from": "mounts"},
    "loci.free": {"kind": "observation", "subject": "self", "value": "[{ahead_m, width_m, bearing_deg?}, ...]", "uncertainty": None,
                  "from": "free"},
    "loci.in": {"kind": "observation", "subject": "thing or self", "value": '{"in": handle}', "uncertainty": None,
                "from": "seen[i].in; region (on self)"},
    "loci.on": {"kind": "observation", "subject": "thing", "value": '{"on": handle}', "uncertainty": None, "from": "seen[i].on"},
    "loci.kind": {"kind": "observation", "subject": "thing", "value": '"red mug"', "uncertainty": '{"p": c} when confidence given',
                  "from": "seen[i].kind only (at most one per thing per run)"},
    "loci.name": {"kind": "declaration", "subject": "thing", "value": '"aisle 4"', "uncertainty": None,
                  "from": "seen[i].name; a thing made from a name (the name as written)"},
    "loci.description": {"kind": "observation", "subject": "thing", "value": "text", "uncertainty": None,
                         "from": "seen[i].description"},
    "loci.attributes": {"kind": "observation", "subject": "thing", "value": "{key: str|number|bool}", "uncertainty": None,
                        "from": "seen[i].attributes"},
    "loci.dynamics": {"kind": "observation", "subject": "thing", "value": "one of DYNAMICS", "uncertainty": None,
                      "from": "seen[i].dynamics"},
    "loci.seen": {"kind": "observation", "subject": "thing", "value": "{}", "uncertainty": '{"p": c} when confidence given',
                  "from": "every seen[i]"},
    "loci.position": {"kind": "observation", "subject": "thing", "value": _POSITION,
                      "uncertainty": '{"sigma_m"} when given', "from": "seen[i].at"},
    "loci.size": {"kind": "observation", "subject": "thing", "value": '{"w"?, "d"?, "h"?} or {"r"}, minus sigma_m',
                  "uncertainty": '{"sigma_m"} when given', "from": "seen[i].size_m"},
    "loci.yaw": {"kind": "observation", "subject": "thing", "value": "degrees: the direction of the w side, anticlockwise from the "
                 "robot's facing at the look", "uncertainty": '{"yaw_sigma_deg"} when given', "from": "seen[i].yaw_deg"},
    "loci.state": {"kind": "observation", "subject": "thing", "value": "text", "uncertainty": None, "from": "seen[i].state"},
    "loci.connects": {"kind": "observation", "subject": "thing", "value": '{"to": [handle, ...]}', "uncertainty": None,
                      "from": "seen[i].connects"},
    "loci.blocks": {"kind": "observation", "subject": "thing", "value": '{"to": [handle, ...]}', "uncertainty": None,
                    "from": "seen[i].blocks"},
    "loci.absent": {"kind": "observation", "subject": "thing", "value": "{}", "uncertainty": None, "from": "not_seen[j] = {id}"},
    "loci.looked": {"kind": "observation", "subject": "space handle, or place",
                    "value": '{"kinds"?: [...]} on a space; {"near": POSITION minus sigma, "radius_m", "kinds"?} on place',
                    "uncertainty": '{"sigma_m"} when given (near)', "from": "not_seen[j] = {in, kinds?} | {near, radius_m, kinds?}"},
    "loci.still": {"kind": "observation", "subject": "place", "value": '{"within_m": metres}', "uncertainty": None,
                   "from": "still, one claim per look of the stretch"},
    "loci.same_as": {"kind": "observation", "subject": "handle b", "value": '{"other": handle a}', "uncertainty": None,
                     "from": "same[k] = [a, b]"},
    "loci.different": {"kind": "observation", "subject": "handle b", "value": '{"other": handle a}', "uncertainty": None,
                       "from": "different[k] = [a, b]"},
    "loci.note": {"kind": "observation", "subject": "self", "value": "text", "uncertainty": None, "from": "note"},
    RETRACT: {"kind": "declaration", "subject": "claim id", "value": '{"reason"}', "uncertainty": None,
              "from": "forget (ledger column `retracts` set)"},
}


@dataclass(frozen=True)
class Claim:
    """One claim in force. `t` is the world time (the look's time, Unix seconds); `recorded_at` is the record time (stamps
    format); `run` is the call that made it; `look` is the look it annotates (the run's own for a new look, an earlier one for a
    re-annotation; None for `setup` and retractions)."""
    id: str
    subject: str
    attribute: str
    value: Any
    uncertainty: dict | None
    t: float
    recorded_at: str
    run: str
    evidence: tuple[str, ...]
    look: str | None = None

    @classmethod
    def of(cls, row: Mapping[str, Any]) -> Claim:
        """The claim a ledger row (decoded as `Ledger.claims` gives it, or as `Writer.claim` was given it plus its `recorded_at`) says:
        its world time is its `valid_from`, else the time it was recorded. The one way a row becomes a claim."""
        return cls(id=row["id"], subject=row["subject"], attribute=row["attribute"], value=row["value"], uncertainty=row.get("uncertainty"),
                   t=stamps.seconds(row["valid_from"] or row["recorded_at"]), recorded_at=row["recorded_at"], run=row["run"],
                   evidence=tuple(row.get("evidence") or ()), look=row.get("look"))


def is_handle(text: str) -> bool:
    """Whether `text` has the shape of a thing handle (casefolded first, so `MUG-1A2B` is one)."""
    return isinstance(text, str) and HANDLE.fullmatch(text.casefold()) is not None


def slug(kind: str) -> str:
    """The kind in lower case, each run of characters outside [a-z0-9] turned into `-`, trimmed, cut to 24 characters;
    `thing` when nothing is left."""
    text = re.sub(r"[^a-z0-9]+", "-", kind.lower()).strip("-")[:SLUG_MAX].strip("-")
    return text or "thing"


def new_handle(kind: str, taken: set[str]) -> str:
    """`slug(kind)-<4 hex>`, the hex random and drawn again until it holds a letter (a-f). On a collision with `taken`,
    draw again; after `HEX_TRIES` collisions use 6 hex digits. `taken` is not changed."""
    base, collisions = slug(kind), 0
    while True:
        digits = secrets.token_hex(2 if collisions < HEX_TRIES else 3)
        if not any(char in "abcdef" for char in digits):
            continue
        handle = f"{base}-{digits}"
        if handle not in taken:
            return handle
        collisions += 1


def read(ledger: Ledger, known_at: str | None = None) -> list[Claim]:
    """The claims in force, retractions excluded, ordered by `(t, recorded_at, id)`. A claim is withdrawn by an in-force
    retraction, so retracting a retraction restores it. `known_at` is a record time at full precision: a claim counts
    when `recorded_at <= known_at`, compared as text."""
    rows = ledger.claims(known_at)
    force = in_force_of(rows)
    claims = [Claim.of(row) for row in rows if not row["retracts"] and force[row["id"]]]
    claims.sort(key=lambda claim: (claim.t, claim.recorded_at, claim.id))
    return claims


def _estimate(claim: Claim, canonical: Mapping[str, str]) -> tuple:
    """What a claim is an estimate of: its look, its subject (a thing by its canonical handle, so the handles of one thing are one
    subject) and attribute, and for a fact (`BY_VALUE`, whose subject stays as said) its value too."""
    if claim.attribute in BY_VALUE:
        return claim.look, claim.subject, claim.attribute, json.dumps(claim.value, sort_keys=True)
    return claim.look, canonical.get(claim.subject, claim.subject), claim.attribute, None


def standing(claims: list[Claim], canonical: Mapping[str, str] | None = None) -> list[Claim]:
    """One estimate per (look, thing): of the claims citing one look, those of the latest call to estimate something stand and the
    earlier calls' are left out, so a re-annotation replaces what it corrects instead of fusing as a second estimate. `canonical`
    maps each handle of a thing to its canonical one (`identities`), so a correction made through another handle of the thing
    replaces too; claims of one call never replace each other (two things the agent saw at one look and then joined are two
    estimates of one). Claims citing no look all stand; the order of `claims` is kept. The record is untouched: `known_at` still reads
    what was superseded."""
    names = canonical or {}
    newest: dict[tuple, Claim] = {}
    for claim in claims:
        if claim.look is not None:
            held = newest.get(key := _estimate(claim, names))
            if held is None or (claim.recorded_at, claim.id) > (held.recorded_at, held.id):
                newest[key] = claim
    return [claim for claim in claims if claim.look is None or newest[_estimate(claim, names)].run == claim.run]


def in_force_of(rows: list[dict[str, Any]]) -> dict[str, bool]:
    """Every claim id of `rows` (the ledger's claim rows, oldest first, retractions included) with whether it is in force. One
    backward pass: a retraction always comes after what it retracts, so by the time a claim is reached every retraction of it has
    been decided."""
    retracted_by: dict[str, list[str]] = {}
    for row in rows:
        if row["retracts"]:
            retracted_by.setdefault(row["retracts"], []).append(row["id"])
    force: dict[str, bool] = {}
    for row in reversed(rows):
        force[row["id"]] = not any(force.get(other, False) for other in retracted_by.get(row["id"], ()))
    return force
