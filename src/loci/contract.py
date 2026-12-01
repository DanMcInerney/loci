"""The contract of the four tools (BUILD-PLAN §1.2, §1.3): schemas, descriptions, the core text a server serves, limits,
the install lines and the error codes. One owner: the server, the CLI, the docs and the tests all read this module.

Schemas are plain JSON Schema, inlined (no `$ref`, no `$defs`: hosts differ on them). The server checks a call against the whole
schema; the client is sent `wire`'s lean view of it, because an agent re-reads the definitions on every request. Standard library
only."""
from __future__ import annotations

from typing import Any, NamedTuple

from . import claims

TEXT_MAX = 4_000                    # characters in the text block of a reply
JSON_MAX = 24_000                   # characters in the `detail` block of a reply
LIMIT = 10                          # items in a recall list, by default
LIMIT_MAX = 50
MAX_DESCRIPTION = 2_048             # characters in one tool description (hosts cut longer ones)
CORE_CAP = 2_048                    # characters in the core text (the server instructions)
FILE_MAX_BYTES = 64 * 1024 * 1024   # bytes in one file of a look
FILES_MAX = 8                       # files in one look, and in the list one sensor names
SENSORS_MAX = 8                     # sensors one look's files name, and one look's mount overrides
SETUP_SENSORS_MAX = 16              # sensors one setup states
FREE_MAX = 8                        # free-space corridors in one call
STILL_LOOKS_MAX = 50                # looks one `still` covers
NAME_MAX = 40                       # characters in a sensor name
VIEW_IMAGES = 2                     # images one `view` returns (an image resent with every request costs context)
VIEW_MAX_BYTES = 5 * 1024 * 1024    # an image over this is listed by `view`, not shown
MAX_M = 10_000_000                  # metres: the largest coordinate, offset, size, radius or doubt a call may hold (10,000 km)
MAX_DEG = 360                       # degrees: the largest angle doubt
MAX_TURN_DEG = 3_600_000            # degrees: a yaw or compass bearing, either way round (an unwrapped yaw: 10,000 turns)
META = {"anthropic/alwaysLoad": True}   # every tool carries it, as `_meta`, so hosts never defer loci's tools
SERVER = "loci"                     # the server's name, and what the install lines call it in a host

MCP_PACKAGE = "loci[mcp] @ git+https://github.com/DanMcInerney/loci"
INSTALL = {host: f'{host} mcp add loci -- uvx --from "{MCP_PACKAGE}" loci serve ~/.loci/home' for host in ("claude", "codex")}


def _number(**extra: Any) -> dict[str, Any]:
    return {"type": "number", **extra}


def _metres(**extra: Any) -> dict[str, Any]:
    """A coordinate or offset: a number of metres within `MAX_M` either way."""
    return _number(minimum=-MAX_M, maximum=MAX_M, **extra)


def _doubt() -> dict[str, Any]:
    """A 1-sigma doubt in metres, from 0 to `MAX_M`."""
    return _number(minimum=0, maximum=MAX_M)


def _size() -> dict[str, Any]:
    """A size or radius in metres: above 0, to `MAX_M`."""
    return _number(exclusiveMinimum=0, maximum=MAX_M)


def _degrees(**extra: Any) -> dict[str, Any]:
    """A heading or bearing in degrees; any number of turns within `MAX_TURN_DEG`, so an unwrapped yaw needs no wrapping."""
    return _number(minimum=-MAX_TURN_DEG, maximum=MAX_TURN_DEG, **extra)


def _text(**extra: Any) -> dict[str, Any]:
    return {"type": "string", **extra}


def _position() -> dict[str, Any]:
    """POSITION, wherever it appears: inlined each time."""
    return {"type": "object", "additionalProperties": False,
            "properties": {
                "x": _metres(), "y": _metres(), "z": _metres(), "frame": _text(),
                "lat": _number(minimum=-90, maximum=90), "lon": _number(minimum=-180, maximum=180), "alt": _metres(),
                "ahead_m": _metres(), "left_m": _metres(), "up_m": _metres(),
                "sigma_m": _doubt()}}


def _pairs() -> dict[str, Any]:
    return {"type": "array", "maxItems": 20,
            "items": {"type": "array", "minItems": 2, "maxItems": 2, "items": _text()}}


def _handles(max_items: int, **extra: Any) -> dict[str, Any]:
    return {"type": "array", "minItems": 1, "maxItems": max_items, "items": _text(), **extra}


def _seen() -> dict[str, Any]:
    return {"type": "array", "maxItems": 50, "items": {
        "type": "object", "additionalProperties": False, "required": ["id"],
        "properties": {
            "id": _text(),
            "kind": _text(maxLength=80), "name": _text(maxLength=80),
            "dynamics": _text(enum=list(claims.DYNAMICS)),
            "description": _text(maxLength=500),
            "attributes": {"type": "object", "maxProperties": 16,
                           "additionalProperties": {"type": ["string", "number", "boolean"]}},
            "at": _position(),
            "size_m": {"type": "object", "additionalProperties": False, "minProperties": 1,
                       "properties": {**{key: _size() for key in ("w", "d", "h", "r")}, "sigma_m": _doubt()}},
            "yaw_deg": _degrees(),
            "yaw_sigma_deg": _number(minimum=0, maximum=MAX_DEG),
            "in": _text(), "on": _text(),
            "connects": _handles(8),
            "state": _text(maxLength=80),
            "blocks": _handles(8),
            "confidence": _number(minimum=0, maximum=1)}}}


def _not_seen() -> dict[str, Any]:
    return {"type": "array", "maxItems": 50, "items": {
        "type": "object", "additionalProperties": False,
        "properties": {
            "id": _text(), "in": _text(), "near": _position(), "radius_m": _size(),
            "kinds": {"type": "array", "minItems": 1, "maxItems": 20, "items": _text(maxLength=80)}}}}


def _still() -> dict[str, Any]:
    return {"type": "object", "additionalProperties": False, "required": ["within_m"],
            "properties": {"within_m": _size(), "from": _text()}}


def _angle_doubt(**extra: Any) -> dict[str, Any]:
    """A 1-sigma doubt in degrees, from 0 to `MAX_DEG`."""
    return _number(minimum=0, maximum=MAX_DEG, **extra)


def _pose() -> dict[str, Any]:
    """POSE: one object schema; which form it is (absolute, geo, relative) is checked in code. Or the string "same". The object
    comes first in the union: a client that keeps only the first type of one must keep the properties."""
    return {"type": ["object", "string"], "additionalProperties": False,
            "properties": {
                "x": _metres(), "y": _metres(), "z": _metres(), "frame": _text(),
                "lat": _number(minimum=-90, maximum=90), "lon": _number(minimum=-180, maximum=180), "alt": _metres(),
                "from": _text(),
                "ahead_m": _metres(), "left_m": _metres(), "up_m": _metres(),
                "turn_deg": _degrees(), "yaw_deg": _degrees(), "pitch_deg": _degrees(), "roll_deg": _degrees(), "compass_deg": _degrees(),
                "sigma_m": _doubt(), "yaw_sigma_deg": _angle_doubt(), "pitch_sigma_deg": _angle_doubt(), "roll_sigma_deg": _angle_doubt()}}


def _mount() -> dict[str, Any]:
    """MOUNT: where a sensor sits on the body (x ahead, y left, z up from its base) and its attitude relative to the body."""
    return {"type": "object", "additionalProperties": False,
            "properties": {"x": _metres(), "y": _metres(), "z": _metres(), "yaw_deg": _degrees(), "pitch_deg": _degrees(),
                           "roll_deg": _degrees()}}


def _sensor() -> dict[str, Any]:
    return {"type": "object", "additionalProperties": False, "required": ["hfov_deg"],
            "properties": {"hfov_deg": _number(exclusiveMinimum=0, maximum=360), "vfov_deg": _number(exclusiveMinimum=0, maximum=180),
                           "range_m": _size(), "mount": _mount()}}


def _setup() -> dict[str, Any]:
    footprint = {"type": "object", "additionalProperties": False, "minProperties": 1,
                 "properties": {key: _size() for key in ("r", "w", "d", "h")}}
    return {"type": "object", "additionalProperties": False, "minProperties": 1,
            "properties": {"body": footprint,
                           "sensors": {"type": "object", "maxProperties": SETUP_SENSORS_MAX, "additionalProperties": _sensor()}}}


def _free() -> dict[str, Any]:
    return {"type": "array", "maxItems": FREE_MAX, "items": {
        "type": "object", "additionalProperties": False, "required": ["ahead_m", "width_m"],
        "properties": {"ahead_m": _size(), "width_m": _size(), "bearing_deg": _degrees()}}}


def _time() -> dict[str, Any]:
    return {"type": ["string", "number"]}


_DETAIL = {"type": "boolean"}

REMEMBER: dict[str, Any] = {
    "type": "object", "additionalProperties": False,
    "properties": {
        "files": {"type": "array", "minItems": 1, "maxItems": FILES_MAX, "items": _text()},
        "sensor": {"type": ["object", "string"], "minLength": 1, "maxLength": NAME_MAX, "maxProperties": SENSORS_MAX,
                   "additionalProperties": {"type": "array", "minItems": 1, "maxItems": FILES_MAX, "items": _text()}},
        "time": _time(),
        "pose": _pose(),
        "mounts": {"type": "object", "maxProperties": SENSORS_MAX, "additionalProperties": _mount()},
        "look": _text(),
        "setup": _setup(),
        "region": _text(),
        "seen": _seen(),
        "free": _free(),
        "not_seen": _not_seen(),
        "still": _still(),
        "same": _pairs(), "different": _pairs(),
        "note": _text(maxLength=2000),
        "context": _text(enum=["began"]),
        "detail": _DETAIL}}



class Field(NamedTuple):
    """What a `remember` field is to a call. `holds`: content that makes a call non-empty, in a call that makes a look ("new"), in one
    that annotates an earlier look ("again"), in "both" or in neither (""). `look`: that content makes the call a look of its own
    (a setup alone does not). `loop`: 0 for what the agent says, else the place (1, 2, ...) among the fields the loop records of a look,
    which the recorded role's `remember` does not take, in the order a refusal names them."""
    holds: str = ""
    look: bool = True
    loop: int = 0


# One row per `remember` property, in the order a refusal lists the content fields; a new field gets its row here and its schema node
# above (tests/test_contract.py keeps the two naming the same fields). The recorded role, the empty-call rule and the compile read it.
REMEMBER_FIELDS: dict[str, Field] = {
    "files": Field("new", loop=1), "sensor": Field(loop=2), "time": Field(loop=3), "pose": Field("both", loop=6),
    "mounts": Field("again", loop=5), "setup": Field("new", look=False, loop=4), "look": Field(),
    "seen": Field("both"), "free": Field("both"), "not_seen": Field("both"), "still": Field("again"), "same": Field("both"), "different": Field("both"),
    "note": Field("both"), "region": Field("both"), "context": Field("new", look=False, loop=7), "detail": Field()}
NEW_LOOK = tuple(name for name, field in REMEMBER_FIELDS.items() if field.holds in ("new", "both"))   # a call holds at least one
AGAIN = tuple(name for name, field in REMEMBER_FIELDS.items() if field.holds in ("again", "both"))    # so does a call with `look`
MAKES_LOOK = tuple(name for name in NEW_LOOK if REMEMBER_FIELDS[name].look)     # content that makes a call without `look` a look
RECORDING = tuple(sorted((name for name, field in REMEMBER_FIELDS.items() if field.loop), key=lambda name: REMEMBER_FIELDS[name].loop))

def _listing(schema: dict[str, Any], *dropped: str) -> dict[str, Any]:
    """A schema as the recorded role lists it: without the properties it does not offer (the server still checks, and honours, them)."""
    return {**schema, "properties": {key: node for key, node in schema["properties"].items() if key not in dropped}}


REMEMBER_RECORDED: dict[str, Any] = {**_listing(REMEMBER, "detail", *RECORDING), "required": ["look"]}

RECALL: dict[str, Any] = {
    "type": "object", "additionalProperties": False,
    "properties": {
        "what": _text(maxLength=200), "id": _text(), "in": _text(),
        "near": {"type": "object", "additionalProperties": False,
                 "properties": {"x": _metres(), "y": _metres(), "z": _metres(), "frame": _text(),
                                "lat": _number(minimum=-90, maximum=90), "lon": _number(minimum=-180, maximum=180), "id": _text()}},
        "radius_m": _size(),
        "changes_since": _time(), "stale": _time(),
        "coverage": {"type": "boolean"},
        "route": {"type": "object", "additionalProperties": False, "required": ["from", "to"],
                  "properties": {"from": _text(), "to": _text()}},
        "self": {"type": "boolean"}, "brief": {"type": "boolean"},
        "distance": {"type": "array", "minItems": 2, "maxItems": 2, "items": _text()},
        "looks": {"type": "object", "additionalProperties": False, "minProperties": 1,
                  "properties": {
                      "near": {"type": ["object", "string"], "additionalProperties": False,
                               "properties": {"x": _metres(), "y": _metres(), "z": _metres(), "frame": _text(),
                                              "lat": _number(minimum=-90, maximum=90), "lon": _number(minimum=-180, maximum=180),
                                              "alt": _metres(), "id": _text()}},
                      "radius_m": _size(),
                      "since": _time(), "until": _time()}},
        "as_of": _time(), "known_at": _text(),
        "limit": {"type": "integer", "minimum": 1, "maximum": LIMIT_MAX},
        "detail": _DETAIL}}

# The recall forms in precedence order (the first present key is the form), each with the keys that may filter it; `RECALL_EVERY` go
# with every form.
RECALL_FORMS: dict[str, tuple[str, ...]] = {
    "id": (), "brief": (), "route": (), "self": (), "distance": (), "looks": (), "changes_since": ("in", "near", "radius_m", "what"),
    "stale": ("in", "near", "radius_m", "what"), "coverage": ("in",), "near": ("what", "in", "radius_m"), "what": ("in",), "in": ()}
RECALL_EVERY = ("as_of", "known_at", "limit")

FORGET: dict[str, Any] = {
    "type": "object", "additionalProperties": False, "required": ["reason"],
    "properties": {
        "observation": _text(), "id": _text(), "claim": _text(),
        "reason": _text(minLength=1, maxLength=500),
        "detail": _DETAIL}}

VIEW: dict[str, Any] = {
    "type": "object", "additionalProperties": False,                       # no "required": exactly one form, checked in code
    "properties": {
        "look": _text(),
        "files": {"type": "array", "minItems": 1, "maxItems": VIEW_IMAGES, "items": _text()},
        "map": {"type": "boolean"},
        "near": _text(),
        "radius_m": _size(),
        "as_of": _time(),
        "detail": _DETAIL}}

# The view forms in precedence order, each with the keys that may go with it (like RECALL_FORMS).
VIEW_FORMS: dict[str, tuple[str, ...]] = {"look": ("files",), "map": ("near", "radius_m", "as_of")}

_REMEMBER_TEXT = """\
One sensor dump and what you judge worth remembering about it, all or nothing. files: paths in the files folder; sensor: which sensor made each, or {sensor: [files]}; time: ISO 8601 (no zone: UTC) or Unix time; default loci's clock. look: annotate an earlier look instead (r- id or file name). setup: body (r, or w, d, h) and sensors (hfov_deg, vfov_deg, range_m, mount), stating again replaces. mounts: this look's mount override. context: "began" if your context began anew (a session start or a summary) before this look.
pose (metres, degrees): as the robot reports it (copy x, y, z and its heading as yaw_deg), else estimated from the start. yaw_deg (anticlockwise); pitch_deg (up +), roll_deg (right side down +); sigma_m, yaw_sigma_deg, pitch_sigma_deg, roll_sigma_deg are 1-sigma doubts. Or lat, lon, alt, compass_deg (clockwise from north); or from (a look) with ahead_m, left_m, up_m, turn_deg (anticlockwise); or "same".
seen: id "new" with kind, or a handle loci gave; name, description, attributes, state, confidence (0-1); at: x,y,z,frame | lat,lon,alt | ahead_m,left_m (left +),up_m of the robot, with sigma_m; size_m: {r} | {w,d,h}, with sigma_m; yaw_deg (where its w side points), yaw_sigma_deg; dynamics: fixed (walls), movable (default), mobile (people), transient (spills); in, on, connects, blocks. free: level corridors you judge clear (ahead_m, width_m, bearing_deg left +). not_seen: where you looked and found nothing: {id} | {in, kinds?} | {near, radius_m, kinds?}. still {within_m, from?}, with look: all in view that near, from look `from` through that one, matched memory. same, different: handle pairs. note. region: the space you are in.
A name that is not a handle makes a new thing; point at known things by handle. The reply gives new handles, changes, and things in the cone you did not mention. detail=true adds JSON.
Example: {"files":["k12.jpg"],"pose":{"x":1.2,"y":0.4,"yaw_deg":90,"sigma_m":0.1},"seen":[{"id":"new","kind":"sock","at":{"ahead_m":0.8,"left_m":-0.2,"sigma_m":0.1}}]}"""

_RECALL_TEXT = """\
Ask your memory. The first of these present is the form: id, brief=true, route={from,to}, self=true, distance=[a, b], looks={near (a thing, or a point), radius_m, since, until} (the looks whose cones covered it), changes_since (events after a time), stale ("2h": not checked that long), coverage=true, near={x,y,z,frame}|{lat,lon,alt}|{id} (radius_m, default 5), what (words of a kind, name or note), in; in, near and what also narrow others. as_of: world time; known_at: a past recorded_at. limit: 1-50, default 10. detail=true adds JSON."""

_VIEW_TEXT = """\
Look again at an earlier look: its image files as stored, and a legend. At most 2 images, each under 5 MiB; other files are listed. The legend gives its time, files, sensors, pose, what its annotations say, and believed things in its cones it did not annotate (occlusion unknown). look: an r- id, or a file name a reply printed; files: which of its files. To judge it again, call remember with look. Or map=true: your map as one image seen along z (from above), x and y, centred on near (self, the default, a thing or a look), radius_m around it (default: all of it), as of as_of (a world time). detail=true adds JSON."""

_FORGET_TEXT = """\
Withdraw what you now believe was wrong. Give a reason and exactly one of observation (an r- id in detail: its annotations, never its files), id (a thing) or claim (a c- id in recall's detail)."""

# The code and `where` prefix a tool refuses a call its schema rejects with, when they are not the schema's own (`invalid_field`,
# `unknown_field`, `missing_field`, `where` from the arguments): `validation.validate` reads it.
SCHEMA_REFUSAL: dict[str, tuple[str, str]] = {"recall": ("invalid_recall", "recall")}

TOOLS: dict[str, dict[str, Any]] = {
    "remember": {"description": _REMEMBER_TEXT, "input_schema": REMEMBER},
    "recall": {"description": _RECALL_TEXT, "input_schema": RECALL},
    "view": {"description": _VIEW_TEXT, "input_schema": VIEW},
    "forget": {"description": _FORGET_TEXT, "input_schema": FORGET},
}

# The recorded role (AFTER-THE-KILL-RULE §10.1): the loop records every look through its own `loci serve --producer loop`, and the
# agent's server (`--recorded`) offers the lean tools below. These texts are the stage 1b gate's, measured at 1,247 tokens over
# `none` (benchmarks/analysis/stage1b_gate_server.py), with `region` defined and a few words cut to pay for it: shorten them, never
# lengthen them without a decision in STORE §12 (the footprint ceiling in tests/test_contract_roles.py is their total).
_REMEMBER_RECORDED_TEXT = """\
What differs from memory at one look (time, frames and pose are kept already), all or nothing. look (required): its frame label (k12), file name or r- id.
seen: id "new" with kind, or a handle loci gave; name, description, attributes, state, confidence 0-1; at: ahead_m, left_m (left +), up_m | x,y,z,frame | lat,lon,alt, with sigma_m (1-sigma); size_m {r}|{w,d,h} with sigma_m; yaw_deg (its w side, anticlockwise), yaw_sigma_deg; dynamics: fixed, movable (default), mobile, transient; in, on, connects, blocks. free: corridors you judge clear (ahead_m, width_m, bearing_deg left +). not_seen: looked, not found: {id} | {in, kinds?} | {near (as at), radius_m, kinds?}. still {within_m, from?}: all in view that near, from look `from` through this one, matched memory. same, different: handle pairs. note: goal, plan, open questions. region: the space you are in. A new name makes a thing; point at known things by handle."""

_RECALL_RECORDED_TEXT = """\
Ask your memory; first present is the form: id (a thing, or a look: its legend), brief=true, route={from,to}, self=true (your path, limit points), distance=[a,b], looks={near (thing, self or point), radius_m, since, until}, changes_since, stale ("2h"), coverage=true, near={x,y,z,frame}|{lat,lon,alt}|{id: a thing or self} (radius_m, default 5), what (words: the best matches if none holds all), in; in, near, what narrow others. as_of: world time; known_at: a past recorded_at. limit 1-50, default 10."""

_VIEW_RECORDED_TEXT = """\
An old look's frames as stored (at most 2 images, each under 5 MiB) and a legend: its time, pose, annotations and believed things in its cones. look: frame label, file name or r- id; files: which. Or map=true: your map, one image seen along z (above), x and y; near: self (default), a thing or a look; radius_m; as_of."""

_FORGET_RECORDED_TEXT = """\
Withdraw what you now believe was wrong. Give a reason and one of id (a thing: all you said of it) or observation (a look as k23, file or r- id: all you said at it; a forget's r- id undoes it)."""


TOOLS_RECORDED: dict[str, dict[str, Any]] = {
    "remember": {"description": _REMEMBER_RECORDED_TEXT, "input_schema": REMEMBER_RECORDED},
    "recall": {"description": _RECALL_RECORDED_TEXT, "input_schema": _listing(RECALL, "detail")},
    "view": {"description": _VIEW_RECORDED_TEXT, "input_schema": _listing(VIEW, "detail")},
    "forget": {"description": _FORGET_RECORDED_TEXT, "input_schema": _listing(FORGET, "detail", "claim")},
}

_UNSTATED = frozenset(("minimum", "maximum", "exclusiveMinimum", "exclusiveMaximum", "maxItems", "minLength", "maxLength",
                       "maxProperties"))


def wire(schema: dict[str, Any]) -> dict[str, Any]:
    """A schema as a client is sent it: a fresh copy with every field, type, enum, required key and description, the structural
    keys that say what is refused (`minItems`, `minProperties`, `additionalProperties: false`), and without the numeric bounds
    (values, maximum counts, lengths). `check` reads the whole schema, and a refusal names the bound that was broken, so a call
    that crosses one learns it; a bound an agent could not guess is said in words (limit 1-50). The definitions are re-read on
    every request, so what only the server needs stays out."""
    out: dict[str, Any] = {}
    for key, value in schema.items():
        if key in _UNSTATED:
            continue
        if key == "properties":
            value = {name: wire(child) for name, child in value.items()}
        elif key == "items" or (key == "additionalProperties" and isinstance(value, dict)):
            value = wire(value)
        elif isinstance(value, list):
            value = list(value)
        out[key] = value
    return out


def tools(recorded: bool = False) -> list[dict[str, Any]]:
    """The four tools a server offers, with or without a files folder, as `{"name", "description", "input_schema", "meta"}`
    (fresh copies; the schema is `wire`'s view of the tool's own). `recorded` is the agent's server of a loop that records the looks
    (`TOOLS_RECORDED`): its `remember.not_seen.items.near` is sent as a bare object, the server still checks the whole position."""
    listed = [{"name": name, "description": tool["description"], "input_schema": wire(tool["input_schema"]), "meta": dict(META)}
              for name, tool in (TOOLS_RECORDED if recorded else TOOLS).items()]
    if recorded:
        remember = next(tool for tool in listed if tool["name"] == "remember")
        remember["input_schema"]["properties"]["not_seen"]["items"]["properties"]["near"] = {"type": "object"}
    return listed


_CORE = """\
loci is your long-term memory of what your robot senses: every sensor file you give it, and what you judge worth remembering about each. Your context may be summarized or cut; loci keeps what you give it. After each sensor dump, call remember once. When your context begins with a summary, or before you answer about anything out of view, call recall or view first.

Once, remember with setup states the robot's body and sensors. Each dump: remember its files and the robot's pose, in metres and degrees, with doubt, every look the same way: as the robot reports it (odometry, GPS, joints: copy x, y, z and the heading as yaw_deg; the first look too), else estimated from where it started (omit the first look's: it is the origin; x its first facing, y left, z up, yaw anticlockwise, 90 is left). "same" if it did not move. Then only what you judge worth remembering for your task: new things (kind, where they are ahead, left and up of the robot with sigma_m, size) and things that moved or changed, by the handle loci gave. Unchanged things need nothing: the files keep them. free says which way is clear; not_seen what you looked for and did not find.

recall: where things are and were (as_of), how far apart two things are (distance), which looks covered a place (looks); brief=true re-orients you. A place is clear only if you said free; covered by a look with nothing recorded, occlusion is unknown; else unknown. view map=true draws your map; view shows an old look's files: for detail or precision, view it, then remember with look to annotate it again. You judge identity (same, different); forget withdraws what you got wrong."""

_CORE_RECORDED = """\
loci is your long-term memory of what your robot senses: every look is kept with its time and pose. Your context may be summarized or cut; loci outlasts it, so a summary needs only your goal, plan, open questions and "recall brief=true first" (places and handles are one call away). When your context begins with a summary, or before you answer about anything out of view, call recall or view first.

remember only what differs from memory: the look's label, then new things (kind, where ahead/left/up of the robot with sigma_m, size) and, by handle, what moved or changed or is now seen far closer; unchanged things need nothing. A look with nothing new needs no call; still says a stretch matched. free: which way is clear; not_seen: what you looked for and did not find; note: your goal, plan and open questions when they change, not what you see.

recall: where things are and were (as_of), distance, which looks covered a place (looks); brief=true re-orients you. Clear only where you said free; covered with nothing recorded: occlusion unknown; else unknown. view an old look for detail or precision, then remember about it; view map=true draws your map. You judge identity (same, different); forget withdraws what you got wrong."""


def core(recorded: bool = False) -> str:
    """The server instructions: harness-neutral, at most `CORE_CAP` characters, the same with or without a files folder. `recorded`
    is the agent's server of a loop that records the looks (`TOOLS_RECORDED`)."""
    return _CORE_RECORDED if recorded else _CORE


def _error(meaning: str, where: str, allowed: str) -> dict[str, str]:
    return {"meaning": meaning, "where": where, "allowed": allowed}


ERRORS: dict[str, dict[str, str]] = {
    "invalid_field": _error("wrong type, range, enum or length", "seen[2].at.sigma_m", "a number of at least 0"),
    "unknown_field": _error("a key not in the schema", "seen[0].colour", "the keys allowed there"),
    "missing_field": _error("a required key is missing", "seen[1].kind", '{"id": "new", "kind": "mug"}'),
    "empty_observation": _error("nothing to remember", "observation",
                                "seen, free, not_seen, still, same, different, note or region (the default role also takes files, pose, setup and "
                                "context for a new look, and pose and mounts with look)"),
    "invalid_time": _error("unparseable, or a time no calendar holds (a time with no zone is read as UTC)", "time",
                           "ISO 8601 (no zone: UTC), or Unix seconds"),
    "unknown_thing": _error("a handle-shaped id, or a name, that names no thing; a new name shaped like a handle (north-face) "
                            "is read as one", "not_seen[0].id",
                            "up to 10 known handles sharing its kind slug, else the 10 latest; for a new name, the same words with spaces"),
    "same_thing": _error("a different pair that names one thing twice (a same pair that does is left out, with a note)", "different[0]",
                         "two different handles"),
    "duplicate_in_seen": _error("one thing listed twice in seen", "seen[3].id", "one item per thing"),
    "no_files_folder": _error("a path, but serve has no --files", "files[0]", "an evidence id e-...; serve with --files DIR"),
    "outside_files": _error("the path resolves outside the files folder", "files[0]", "a path relative to your files folder"),
    "not_found": _error("the file is missing (a name without its extension is read as the one file with that stem; none, or several, "
                        "is not found)", "files[1]", "the nearest names in your files folder, up to 5"),
    "too_large": _error("over FILE_MAX_BYTES", "files[0]", "a file of at most 64 MiB"),
    "unknown_evidence": _error("an e- id not in this memory", "files[0]", "the latest 5 evidence ids"),
    "unknown_sensor": _error("a sensor (in sensor or mounts) that no setup names", "sensor", "the sensors the setup in force names"),
    "one_target": _error("forget without exactly one of observation, id or claim; view without exactly one of look or map",
                         "forget", "observation, id or claim; view: look or map=true"),
    "unknown_observation": _error("no such run", "observation", "an r-... id from a reply's detail"),
    "unknown_claim": _error("no such claim", "claim", "a c-... id from recall's detail"),
    "unplaced": _error("a map centred on what has no place in a world frame (map, or the frame your poses name): self before a posed "
                       "look, a look with no pose, a thing with no position there", "near",
                       "a thing or look placed in a world frame; or no near: you, else the whole map"),
    "unknown_look": _error("a look (view, remember's look, a pose's from) that names no look", "view.look",
                           "the 5 latest looks, as r-... (k12.jpg)"),
    "already_forgotten": _error("nothing left in force to withdraw", "claim", "forget the forget's observation to restore"),
    "invalid_recall": _error("any recall question that cannot be answered: an unknown key, a wrong type or range, a key that cannot "
                             "filter the chosen form, a bad duration, or a bad limit", "recall.what",
                             "the form's filters, from the forms table"),
    "not_a_place": _error("a non-empty folder without place.json, or a missing path with create=False", "the path",
                          "an empty folder, a new path, or a place"),
    "old_place": _error("a place made by loci before 19 October 2026 (before 18 October: the schema-1 place)", "the path",
                        "open it with loci at commit 6832db6 (schema 1: the pre-plug-and-play tag)"),
    "already_a_place": _error("create refuses an existing place", "the path", "open it instead"),
    "unsupported_schema": _error("a ledger made by a newer loci, or not a loci ledger", "the path to ledger.sqlite",
                                 "upgrade loci to open it, or open a place made by this version"),
    "read_only": _error("a write (remember, forget) through a place opened with open_readonly", "the path to ledger.sqlite",
                        "open the place with loci.open() to write"),
    "unknown_tool": _error("a tool name the server does not offer", "tool", "the tools offered"),
    "tool_failed": _error("any other exception inside a tool", "tool <name>",
                          "report it; a call that fails is rolled back, so nothing was written"),
    "missing_extra": _error("the MCP SDK is not installed", "tool", f'pip install "{MCP_PACKAGE}"'),
}
