"""View (LEDGER-AND-MENTAL-MAP.md §3.1): an earlier look again, as the agent gave it.

The reply is a legend (the look's time, files, sensors and pose; what its annotations say, the replaced ones marked; the believed
things inside its cones that it did not annotate, "occlusion unknown") and, as images, the look's first files that a host can
show. Which annotation was replaced is decided where the beliefs decide it (`claims.standing`), over the claims in force. The things in
its cones are those believed at the look's own time (`Memory.view` derives `b` as of it, as known now): a thing first stated later is
not in an old look's legend, and one that has since moved is where it was then. loci never decodes, resizes or reads pixels: a file is
read as bytes and returned exactly as kept, and an image is told by the media type its name gave it. A file that is no image a host can
show, or is over `VIEW_MAX_BYTES`, is listed with its name, media type and size and the path the place keeps it at, never shown. So is an
image whose bytes no longer match the hash recorded when it was stored: what came back would not be the file, and a host can refuse a
broken image. `show` returns `(text, data, images)`; `Memory.view` makes the reply of it."""
from __future__ import annotations

from pathlib import Path
from typing import Any

from . import asking, cones, contract, evidence
from .claims import SELF, Claim, is_view
from .derive import Beliefs
from .derive import standing as standing_claims
from .errors import LociError
from .looks import Look, LookFile, View
from .replies import iso, num

SHOWN = frozenset(("image/jpeg", "image/png", "image/webp", "image/gif"))     # the images a host can show
VALUE_CHARS = 80                                                                # characters of one stated text the legend quotes
NOT_ANNOTATIONS = frozenset(("loci.pose", "loci.mounts"))                      # what the pose and sensors lines already say
DAMAGED = "damaged or missing: not the bytes loci stored"                       # why a file that should have been shown is not
Images = tuple[tuple[str, bytes], ...]


def form_of(asked: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    """The form of a view call and its keys (`detail` and a false `map` aside), the one form `contract.VIEW_FORMS` names being present
    with only the keys that go with it. The schema has checked each key's type, so what is checked here is what it cannot say;
    `as_of` is read, as recall's is, by `Memory.beliefs` (`invalid_time`)."""
    keys = {key: value for key, value in asked.items() if key != "detail" and not (key == "map" and value is False)}
    present = [form for form in contract.VIEW_FORMS if form in keys]
    if len(present) != 1:
        raise LociError("one_target", "view needs exactly one of look and map=true", where="view",
                        allowed=["look (an old look)", "map=true (your map)"])
    form = present[0]
    filters = contract.VIEW_FORMS[form]
    for key in keys:
        if key != form and key not in filters:
            raise LociError("invalid_field", f"{key} cannot go with {form} (it takes: {', '.join(filters)})", where=key,
                            allowed=[f"{form}{'=true' if keys[form] is True else ''} with {', '.join(filters)}"])
    return form, keys


def asked_look(b: Beliefs, question: dict[str, Any]) -> str | None:
    """The `id` of a recall question when it names a look and no thing (a thing wins), else None: what a reply prints to name a look is
    accepted back as an id, and `show` without images is its answer. A look's legend is judged by what is known now, so `known_at` is
    refused: a past question is never answered with later knowledge."""
    form, keys = asking.form_of(question)
    ref = keys["id"] if form == "id" else None
    if ref is None or b.resolve(ref) is not None or b.looks.get(ref) is None:
        return None
    if "known_at" in keys:
        raise asking.refuse("known_at cannot go with a look's id: its legend is what is known now", "known_at",
                            ["known_at applies to a thing's id", "a look's id without known_at"])
    return ref


def show(b: Beliefs, root: Path, held: list[Claim], look: Look, asked: dict[str, Any], images: bool = True) -> tuple[str, dict[str, Any], Images]:
    """The legend, its data and the images of `look` (the one `asked["look"]` names; `files` says which of its files; no images when
    `images` is off: files are listed, as not asked for). `root` is the place folder the files are kept under and `held` the claims
    in force: the beliefs keep only the standing one of each estimate, and the legend also shows what it replaced."""
    chosen = _chosen(look, asked.get("files")) if images else []
    wanted = [file for file in chosen if _showable(file)][:contract.VIEW_IMAGES]
    stored = {file: evidence.read(root / file.path, file.sha256) for file in wanted}
    shown, damaged = [file for file in wanted if stored[file] is not None], [file for file in wanted if stored[file] is None]
    images = tuple((file.media_type, stored[file]) for file in shown)
    annotations = _annotations(held, look)
    near = cones.held(b, look, skip={b.resolve(claim.subject) or claim.subject for claim, _ in annotations})
    lines = [f"{look.id} at {iso(look.t)}.", _files_text(look, chosen, shown, damaged, root), _pose_text(look)]
    if look.views:
        lines.append("Sensors: " + "; ".join(_sensor_text(view) for view in look.views) + ".")
    lines.append(_annotations_text(annotations))
    if near:
        lines.append("In its cones, not annotated (occlusion unknown): "
                     + ", ".join(f"{handle} {distance:.1f} m" for handle, distance in near[:contract.LIMIT])
                     + (f", and {len(near) - contract.LIMIT} more" if len(near) > contract.LIMIT else "") + ".")
    data = {"look": look.id, "time": iso(look.t),
            "files": [{"name": file.name, "evidence": file.evidence, "media_type": file.media_type, "bytes": file.size,
                       "shown": file in shown, "path": _stored(root, file), **({"damaged": True} if file in damaged else {})}
                      for file in look.files],
            "pose": _pose_data(look), "views": [_view_data(view) for view in look.views],
            "annotations": [_claim_data(claim, state) for claim, state in annotations],
            "in_cone": [{"id": handle, "distance_m": num(distance)} for handle, distance in near]}
    return "\n".join(lines), data, images


# --- which files ---------------------------------------------------------------------------------------------------------------

def _chosen(look: Look, asked: list[str] | None) -> list[LookFile]:
    """The files the call asked for, in its order and once each (a name or an evidence id of the look); else all the look's."""
    if asked is None:
        return list(look.files)
    found: list[LookFile] = []
    for index, ref in enumerate(asked):
        file = next((f for f in look.files if ref in (f.name, f.evidence)), None)
        if file is None:
            raise LociError("invalid_field", f"{ref!r} is not a file of {look.id}", where=f"files[{index}]",
                            allowed=[f.name for f in look.files] or ["this look holds no files"])
        if file not in found:
            found.append(file)
    return found


def _showable(file: LookFile) -> bool:
    return file.media_type in SHOWN and file.size <= contract.VIEW_MAX_BYTES


def _why_not(file: LookFile, chosen: list[LookFile], damaged: list[LookFile]) -> str:
    if file in damaged:
        return DAMAGED
    if file.media_type not in SHOWN:
        return "not an image a host can show"
    if file.size > contract.VIEW_MAX_BYTES:
        return f"over {contract.VIEW_MAX_BYTES // (1024 * 1024)} MiB"
    if file not in chosen:
        return "not asked for"
    return f"only {contract.VIEW_IMAGES} images a call"


def _size(count: int) -> str:
    for unit, step in (("MB", 1_000_000), ("kB", 1_000)):
        if count >= step:
            return f"{count / step:.1f} {unit}" if count < 10 * step else f"{count // step} {unit}"
    return f"{count} B"


def _stored(root: Path, file: LookFile) -> str:
    """Where the place keeps the file, as a path a harness can open."""
    return (root / file.path).resolve().as_posix()


def _files_text(look: Look, chosen: list[LookFile], shown: list[LookFile], damaged: list[LookFile], root: Path) -> str:
    if not look.files:
        return "Files: none."
    parts = [f"{file.name} ({file.sensor + ', ' if file.sensor else ''}{file.media_type}, {_size(file.size)}, "
             + ("shown)" if file in shown else f"{_why_not(file, chosen, damaged)}) stored at {_stored(root, file)}") for file in look.files]
    return "Files: " + ", ".join(parts) + "."


# --- the look's own numbers ----------------------------------------------------------------------------------------------------

def _deg(value: float, turn: bool = False) -> str:
    """Whole degrees: no negative zero, and an angle that is a turn (a yaw) kept in [0, 360)."""
    whole = round(value)
    return str(whole % 360 if turn else whole)


def _pose_text(look: Look) -> str:
    body = look.body
    if body is None:
        return f"No pose: its positions are in view frame {look.frame}, compared with nothing else."
    attitude = "".join(f", {name} {_deg(value)}" for name, value in (("pitch", body.pitch_deg), ("roll", body.roll_deg)) if round(value))
    unknown = f"; no yaw, so its positions are in view frame {look.frame}" if is_view(look.frame) else ""
    return (f"Pose: {body.frame} ({body.x:.2f}, {body.y:.2f}, {body.z:.2f}) +-{body.sigma_m:.2f} m, yaw {_deg(body.yaw_deg, True)} "
            f"+-{_deg(body.yaw_sigma_deg)} deg{attitude}" + ("; the origin" if look.origin else "") + unknown + ".")


def _pose_data(look: Look) -> dict[str, Any] | None:
    body = look.body
    if body is None:
        return None
    return {"frame": body.frame, "x": num(body.x), "y": num(body.y), "z": num(body.z), "yaw_deg": num(body.yaw_deg),
            "pitch_deg": num(body.pitch_deg), "roll_deg": num(body.roll_deg), "sigma_m": num(body.sigma_m),
            "yaw_sigma_deg": num(body.yaw_sigma_deg)}


def _sensor_text(view: View) -> str:
    field = f"{view.hfov_deg:g}" + (f" x {view.vfov_deg:g}" if view.vfov_deg is not None else "") + " deg"
    reach = f"range {view.range_m:g} m" if view.range_m is not None else "unbounded range"
    return f"{view.sensor} yaw {_deg(view.yaw_deg, True)} pitch {_deg(view.pitch_deg)}, {field}, {reach}"


def _view_data(view: View) -> dict[str, Any]:
    return {"sensor": view.sensor, "apex": [num(v) for v in view.apex], "yaw_deg": num(view.yaw_deg), "pitch_deg": num(view.pitch_deg),
            "roll_deg": num(view.roll_deg), "hfov_deg": view.hfov_deg, "vfov_deg": view.vfov_deg, "range_m": view.range_m}


# --- what the look's annotations say -------------------------------------------------------------------------------------------

def _annotations(held: list[Claim], look: Look) -> list[tuple[Claim, str]]:
    """The claims in force that cite the look, oldest record first, each "in force" if it stands in the beliefs or "superseded" if a
    later claim of the same estimate from the same look replaced it. The pose and mounts have their own lines, and a sighting
    with no confidence says nothing its other claims do not."""
    mine = sorted((claim for claim in held if claim.look == look.id and claim.attribute not in NOT_ANNOTATIONS
                   and (claim.attribute != "loci.seen" or claim.uncertainty)), key=lambda claim: (claim.recorded_at, claim.id))
    standing = {claim.id for claim in standing_claims(sorted(held, key=lambda claim: (claim.t, claim.recorded_at, claim.id)))[0]}
    return [(claim, "in force" if claim.id in standing else "superseded") for claim in mine]


def _value(value: Any) -> str:
    if isinstance(value, dict):
        return ", ".join(f"{key} {_value(item)}" for key, item in value.items())
    if isinstance(value, (list, tuple)):
        return ", ".join(_value(item) for item in value)
    if isinstance(value, float):
        return f"{round(value, 3):g}"
    text = str(value)
    return text if len(text) <= VALUE_CHARS else text[:VALUE_CHARS - 3].rstrip() + "..."


def _phrase(claim: Claim) -> str:
    said = _value(claim.value) if claim.value else ""
    doubt = f" ({_value(claim.uncertainty)})" if claim.uncertainty else ""
    return f"{claim.attribute.removeprefix('loci.')} {said}{doubt}".replace("  ", " ").strip()


def _annotations_text(annotations: list[tuple[Claim, str]]) -> str:
    """One item a subject: what it said now, and, for a re-annotated subject, what the replaced claims said."""
    if not annotations:
        return "Annotations: none."
    subjects: dict[str, list[tuple[Claim, str]]] = {}
    for item in annotations:
        subjects.setdefault(item[0].subject, []).append(item)
    items = []
    for subject, claims in subjects.items():
        now = "; ".join(_phrase(claim) for claim, state in claims if state == "in force")
        was = "; ".join(_phrase(claim) for claim, state in claims if state == "superseded")
        items.append(f"{'you' if subject == SELF else subject}: {now}" + (f" (re-annotated; was {was})" if was else ""))
    more = len(items) - contract.LIMIT
    return "Annotations (as stated): " + " | ".join(items[:contract.LIMIT]) + (f" | and {more} more" if more > 0 else "") + "."


def _claim_data(claim: Claim, state: str) -> dict[str, Any]:
    return {"claim": claim.id, "subject": claim.subject, "attribute": claim.attribute, "value": claim.value,
            "uncertainty": claim.uncertainty, "recorded_at": claim.recorded_at, "run": claim.run, "state": state}
