"""What a call says about the look itself (LEDGER-AND-MENTAL-MAP.md §2.1-2.2, §3.1): its files, the sensors they came from, the
robot's pose, the mounts it overrides, and the setup of the robot. The files are checked here (and copied by content when the call
is written); the pose, mounts and setup become claim rows, stored as said. Nothing is resolved: a pose relative to another look,
"same", lat/lon and the origin are worked out when beliefs are derived (`looks`). Every check runs before anything is written."""
from __future__ import annotations

import difflib
import re
from collections.abc import Callable, Collection, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from . import claims, contract, stamps
from .annotate import frame_name, row
from .claims import MAP, NAME, NAME_WORDS, POSITION_FORMS
from .errors import LociError, join
from .looks import Look, Looks

EVIDENCE_ID = re.compile(r"^e-[0-9a-z]+$")                                      # `e-` ids; anything else cited is a path
NEAREST = 5                                                                     # names a `not_found` offers
DOUBTS = ("sigma_m", "yaw_sigma_deg", "pitch_sigma_deg", "roll_sigma_deg")
STEP = ("from", *sorted(POSITION_FORMS["relative"]), "turn_deg")                 # the keys of a pose relative to a look
FORMS = ['{"x": 1, "y": 2, "yaw_deg": 90}', '{"lat": 51.5, "lon": -0.1, "compass_deg": 90}',
         '{"from": "r-...", "ahead_m": 2, "turn_deg": 90}', '"same"']


@dataclass
class Filing:
    """One file of a new look: its `name` (posix, relative to the files folder, or the name an evidence id was attached under),
    the `path` to copy by content (None for an evidence id the place holds), its evidence id (None until copied) and its sensor."""
    name: str
    path: Path | None
    evidence: str | None
    sensor: str | None


@dataclass
class Capture:
    """What a call says about its look: the files of a new look and the claim rows for the setup (no look), the pose and the mounts,
    and a note for each name that was read as another (`k12` as `k12.jpg`)."""
    files: list[Filing] = field(default_factory=list)
    rows: list[dict[str, Any]] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)


def resolve_file(text: str, files: Path | None, where: str, notes: list[str] | None = None) -> tuple[Path, str]:
    """A cited path as the file it names and its name: the path relative to the files folder, in posix form. A relative
    path starts at the folder; the resolved path (symlinks and `..` followed) must lie inside it. `files` is resolved. A path that
    names no file but is the name of exactly one without its extension (`k12` for `k12.jpg`, the header's label) names that one,
    and `notes` gets a note saying so."""
    if files is None:
        raise LociError("no_files_folder", "this server has no files folder, so a path cannot be kept", where=where,
                        allowed=["an evidence id e-...", "serve with --files DIR"])
    given = Path(text)
    target = (given if given.is_absolute() else files / given).resolve()
    if not target.is_relative_to(files):
        raise LociError("outside_files", "that path is outside the files folder", where=where,
                        allowed=["a path relative to your files folder"])
    if not target.is_file():
        target = _read_as(target, files, text, where)
        if notes is not None:
            notes.append(f"{where} {text!r} read as {target.relative_to(files).as_posix()!r}")
    if target.stat().st_size > contract.FILE_MAX_BYTES:
        raise LociError("too_large", f"{target.stat().st_size} bytes is more than the {contract.FILE_MAX_BYTES} loci keeps",
                        where=where, allowed=["a file of at most 64 MiB"])
    return target, target.relative_to(files).as_posix()


def _read_as(target: Path, files: Path, text: str, where: str) -> Path:
    """The one file whose name without its extension is the last name of `target` (in its folder, else anywhere under the files
    folder); else `not_found` offering the nearest names in the folder (up to 5), or the files that share the stem."""
    stem = target.name
    under = [path for path in sorted(files.rglob("*")) if path.is_file() and path.resolve().is_relative_to(files)]
    sharing = [path for path in under if path.stem == stem]
    nearby = [path for path in sharing if path.parent == target.parent] or sharing
    if len(nearby) == 1:
        return nearby[0].resolve()
    folder = target.parent if target.parent.is_dir() and target.parent.is_relative_to(files) else files
    names = [path.relative_to(files).as_posix() for path in sorted(folder.iterdir()) if path.is_file()]
    wanted = target.relative_to(files).as_posix() if target.is_relative_to(files) else text
    near = [path.relative_to(files).as_posix() for path in nearby] or difflib.get_close_matches(wanted, names, n=NEAREST, cutoff=0.0)
    raise LociError("not_found", ("several files in the files folder have that name without an extension" if nearby
                                  else "no such file in the files folder"),
                    where=where, allowed=near[:NEAREST] or ["an existing file in your files folder"])


def look_named(ref: str, looks: Looks, where: str, notes: list[str] | None = None) -> Look:
    """The look a reference names (its `r-` id, or a file name a reply printed, with or without its extension), or `unknown_look`
    offering the latest five. When the reference is a name without its extension, `notes` gets a note saying which name it was."""
    found = looks.get(ref)
    if found is None:
        raise LociError("unknown_look", f"nothing is remembered as the look {ref!r}", where=where,
                        allowed=looks.recent() or ["no look has been remembered yet"])
    if notes is not None and found.id != ref and not any(file.name == ref for file in found.files):
        notes.append(f"{where} {ref!r} read as the look of {looks.stem(ref)!r}")
    return found


def compile(observation: dict[str, Any], *, looks: Looks, time: str, cite: Look | None, makes_look: bool, files: Path | None,
            evidence: Callable[[str], dict[str, Any] | None], latest_evidence: Callable[[], Sequence[str]] | None = None) -> Capture:
    """Check what a call says about its look and make its rows. `looks` are the current beliefs' (the setup in force and the looks a
    reference may name), `cite` the look a call annotates again, `makes_look` whether the call makes a look of its own, `evidence`
    finds an evidence row by id."""
    out = Capture()
    setup = _setup(observation["setup"], "setup") if observation.get("setup") else None
    if setup is not None:
        out.rows.append({**row(claims.SELF, "loci.setup", setup, None, time), "look": None})
    if observation.get("context"):
        out.rows.append({**row(claims.SELF, "loci.context", observation["context"], None, time), "look": None})
    names = {*looks.setup.sensors, *((setup or {}).get("sensors") or {})}
    if "sensor" in observation and "files" not in observation:
        raise LociError("invalid_field", "sensor names the sensor of the files, so it needs files", where="sensor", allowed=["files beside it"])
    if observation.get("files"):
        out.files = _files(observation["files"], observation.get("sensor"), names, files, evidence, latest_evidence, out.notes)
    if observation.get("pose") is not None:
        value, doubt = _pose(observation["pose"], looks, "pose", cite.id if cite else None, out.notes)
        out.rows.append(row(claims.SELF, "loci.pose", value, doubt, time))
    if observation.get("mounts"):
        if not (makes_look or cite):
            raise LociError("invalid_field", "mounts are a look's: give files or look", where="mounts", allowed=["files", "look"])
        for name in observation["mounts"]:
            if name not in names:
                raise _unknown_sensor(name, names, f"mounts.{name}")
        out.rows.append(row(claims.SELF, "loci.mounts", observation["mounts"], None, time))
    if observation.get("still"):
        out.rows.extend(_still(observation["still"], cite, looks, out.notes))
    return out


def _still(still: dict[str, Any], last: Look, looks: Looks, notes: list[str]) -> list[dict[str, Any]]:
    """One `loci.still` row per look of the stretch that ends at `last`, each citing its look at that look's own time."""
    first = look_named(still["from"], looks, "still.from", notes) if "from" in still else last
    stretch = looks.between(first, last)
    if not stretch:
        raise LociError("invalid_field", f"{still['from']!r} is later than look", where="still.from", allowed=["a look at or before look"])
    if len(stretch) > contract.STILL_LOOKS_MAX:
        raise LociError("invalid_field", f"that stretch holds {len(stretch)} looks", where="still.from",
                        allowed=[f"a later from: at most {contract.STILL_LOOKS_MAX} looks in one call"])
    return [{**row(claims.PLACE, "loci.still", {"within_m": still["within_m"]}, None, stamps.parse(look.t, "still")), "look": look.id}
            for look in stretch]


# --- the robot -----------------------------------------------------------------------------------------------------------------

def _setup(setup: dict[str, Any], where: str) -> dict[str, Any]:
    """A SETUP as its claim value: the body's footprint and the sensors, as given."""
    value: dict[str, Any] = {}
    if "body" in setup:
        body = setup["body"]
        if "r" in body and {"w", "d"} & set(body):
            raise LociError("invalid_field", "give a radius r, or w and d, not both", where=join(where, "body"),
                            allowed=['{"r": 0.18}', '{"w": 4.5, "d": 1.8, "h": 1.5}'])
        if not {"r", "w", "d"} & set(body):
            raise LociError("invalid_field", "a body is a radius r, or any of w and d, each with an optional h", where=join(where, "body"),
                            allowed=['{"r": 0.18, "h": 0.1}', '{"w": 4.5, "d": 1.8, "h": 1.5}'])
        value["body"] = body
    if "sensors" in setup:
        for name in setup["sensors"]:
            if not NAME.match(name):
                raise LociError("invalid_field", f"{name!r} cannot name a sensor", where=join(where, "sensors"), allowed=[NAME_WORDS])
        value["sensors"] = setup["sensors"]
    return value


def _unknown_sensor(name: str, names: Collection[str], where: str) -> LociError:
    return LociError("unknown_sensor", f"no setup names the sensor {name!r}", where=where,
                     allowed=sorted(names) or ['state the sensors first: setup {"sensors": {"front": {"hfov_deg": 90}}}'])


# --- the files -----------------------------------------------------------------------------------------------------------------

def _files(cited: list[str], sensor: Any, names: Collection[str], folder: Path | None, evidence: Callable[[str], dict[str, Any] | None],
           latest: Callable[[], Sequence[str]] | None, notes: list[str]) -> list[Filing]:
    """The files of a new look: paths in the files folder (one file once) and evidence ids the place holds, each with its sensor. The
    files are checked before the sensors."""
    found: list[tuple[str, Path | str, Filing]] = []
    for index, ref in enumerate(cited):
        where = f"files[{index}]"
        if EVIDENCE_ID.match(ref):
            held = evidence(ref)
            if held is None:
                raise LociError("unknown_evidence", f"no evidence {ref!r} in this memory", where=where, allowed=list(latest()[:5]) if latest else [])
            found.append((ref, ref, Filing(held.get("name") or ref, None, ref, None)))
        else:
            path, name = resolve_file(ref, folder, where, notes)
            found.append((ref, path, Filing(name, path, None, None)))
    by_text = _sensors(cited, sensor, names)
    filings: list[Filing] = []
    first: dict[Path | str, int] = {}
    for index, (ref, key, filing) in enumerate(found):
        filing.sensor = by_text[ref]
        if key not in first:
            first[key] = len(filings)
            filings.append(filing)
        elif filings[first[key]].sensor != filing.sensor:
            raise LociError("invalid_field", f"{ref!r} is a file already listed, under another sensor", where=f"files[{index}]",
                            allowed=["one sensor for a file"])
    return filings


def _sensors(cited: list[str], sensor: Any, names: Collection[str]) -> dict[str, str | None]:
    """The sensor of each file as the call named it. A name: every file is that sensor's. An object: each file listed under exactly one
    name. Omitted: the one sensor the setup names; none named, none for the files; several, `sensor` is required."""
    if sensor is None:
        if len(names) > 1:
            raise LociError("missing_field", "several sensors are stated, so say which one took these files", where="sensor",
                            allowed=[*sorted(names), "{sensor: [file, ...]}"])
        return dict.fromkeys(cited, next(iter(names), None))
    if isinstance(sensor, str):
        if sensor not in names:
            raise _unknown_sensor(sensor, names, "sensor")
        return dict.fromkeys(cited, sensor)
    found: dict[str, str] = {}
    for name, listed in sensor.items():
        if name not in names:
            raise _unknown_sensor(name, names, f"sensor.{name}")
        for index, ref in enumerate(listed):
            if ref not in cited:
                raise LociError("invalid_field", f"{ref!r} is not one of the files", where=f"sensor.{name}[{index}]", allowed=cited)
            if ref in found:
                raise LociError("invalid_field", f"{ref!r} is listed under two sensors", where=f"sensor.{name}[{index}]",
                                allowed=["each file under one sensor"])
            found[ref] = name
    missing = [ref for ref in cited if ref not in found]
    if missing:
        raise LociError("invalid_field", f"{missing[0]!r} is listed under no sensor", where="sensor", allowed=["each file under one sensor"])
    return found


# --- the pose ------------------------------------------------------------------------------------------------------------------

def _cycle(looks: Looks, own: str, where: str, why: str) -> LociError:
    """The refusal of a pose that would be worked out from the pose of the look it is for: no look on the chain would have one."""
    free = [look.id for look in reversed(looks.all()) if look.id != own and not looks.chain_reaches(look.id, own)][:NEAREST]
    return LociError("invalid_field", f"{why}, so this pose would be a cycle and no look on the chain would have one", where=where,
                     allowed=free or ["a look whose pose is not worked out from this one"])


def _pose(pose: str | dict[str, Any], looks: Looks, where: str, own: str | None = None,
          notes: list[str] | None = None) -> tuple[Any, dict[str, Any] | None]:
    """A POSE as its claim value (as given, minus the doubts; a look it is from named by its id) and its uncertainty. Exactly one
    form: absolute, geo, relative, or "same". `own` is the look being annotated again: a pose that chains back to it is refused."""
    if isinstance(pose, str):
        if pose != "same":
            raise LociError("invalid_field", f"{pose!r} is not a pose", where=where, allowed=FORMS)
        before = looks.previous(own) if own else None
        if before is not None and looks.chain_reaches(before, own):
            raise _cycle(looks, own, where, f"same copies {before}, whose pose is worked out from the pose of this look")
        return "same", None
    keys = set(pose)
    value = {key: item for key, item in pose.items() if key not in DOUBTS}
    if "from" in keys:
        refused = sorted(keys & {"x", "y", "z", "lat", "lon", "alt", "frame", "yaw_deg", "compass_deg"})
        if refused:
            raise LociError("invalid_field", f"{refused[0]} cannot go with from: a pose from a look is a step from it",
                            where=join(where, refused[0]), allowed=["ahead_m", "left_m", "up_m", "turn_deg"])
        source = look_named(pose["from"], looks, join(where, "from"), notes).id
        if own is not None and looks.chain_reaches(source, own):
            raise _cycle(looks, own, join(where, "from"), "a look cannot be posed from itself" if source == own
                         else f"{source}'s pose is worked out from this look's own, down a chain of relative poses and same")
        value["from"] = source
    elif keys & set(STEP):
        raise LociError("missing_field", "a pose relative to a look needs from", where=join(where, "from"),
                        allowed=["a look: its r- id, or a file name a reply printed"])
    elif keys & {"x", "y"}:
        _need(pose, ("x", "y"), where)
        if keys & {"lat", "lon"}:
            _need(pose, ("lat", "lon"), where)
        elif keys & {"alt", "compass_deg"}:
            stray = min(keys & {"alt", "compass_deg"})
            raise LociError("invalid_field", f"{stray} goes with lat/lon", where=join(where, stray), allowed=["lat and lon beside it"])
        value["frame"] = frame_name(pose["frame"], join(where, "frame")) if "frame" in pose else MAP
    elif keys & {"lat", "lon"}:
        _need(pose, ("lat", "lon"), where)
        refused = sorted(keys & {"yaw_deg", "frame", "z"})
        if refused:
            raise LociError("invalid_field", f"{refused[0]} cannot go with lat/lon: give compass_deg (clockwise from north) and alt",
                            where=join(where, refused[0]), allowed=["compass_deg", "alt"])
    else:
        raise LociError("invalid_field", "give exactly one pose form", where=where, allowed=FORMS)
    doubt = {key: pose[key] for key in DOUBTS if key in pose}
    return value, doubt or None


def _need(pose: dict[str, Any], keys: tuple[str, ...], where: str) -> None:
    for key in keys:
        if key not in pose:
            raise LociError("missing_field", f"{key} is required with {'/'.join(keys)}", where=join(where, key), allowed=["a number"])
