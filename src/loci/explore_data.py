"""What `loci explore` shows besides the scene (LEDGER-AND-MENTAL-MAP.md §5): the summary, the looks of the timeline, one look, one
thing and the stored files, as JSON, read from the record and from derived beliefs and never written back.

An annotation is a claim that cites a look or names a thing. It is `forgotten` when an in-force retraction withdraws it, `superseded`
when an in-force claim from a later call replaced it (one estimate per look, thing and attribute: LEDGER-AND-MENTAL-MAP.md §2.3), and
`in force` otherwise. Everything takes `known_at` (a record time), so a person sees the record as it then stood."""
from __future__ import annotations

import re
from collections import Counter
from dataclasses import asdict
from pathlib import Path
from typing import Any

from . import __version__, stamps, worldtime
from . import claims as record
from .claims import MAP
from .derive import Beliefs
from .derive import standing as standing_claims
from .errors import LociError
from .identities import IDENTITY
from .identities import unknown_thing as unknown_handle
from .ledger import Ledger
from .looks import faces
from .replies import hint_dict, hints_of
from .scene import iso_ms, thing_json, view_json


class ExploreError(LociError):
    """An error of the explorer's HTTP surface, which reaches a person's browser and never an agent: LociError's four fields and the HTTP
    status it answers with. (A bad parameter is a plain LociError and answers 400. The codes of the agent's tools are in `contract.ERRORS`;
    these are listed in `explore`'s docstring.)"""

    def __init__(self, code: str, message: str, *, status: int, where: str | None = None, allowed: list[str] | None = None):
        super().__init__(code, message, where=where, allowed=allowed)
        self.status = status


SHA256 = re.compile(r"^[0-9a-f]{64}$")
LIMIT_DEFAULT, LIMIT_MAX = 200, 1_000
OFFERED = 5                                           # looks or things an error offers


def _t(row: dict[str, Any]) -> float:
    return stamps.seconds(row["valid_from"] or row["recorded_at"])


# --- the record's claims, with what became of each ----------------------------------------------------------------------------

class Rows:
    """Every claim row recorded by `known_at`, in record order, with what became of it: `forgotten` (no longer in force), `superseded`
    (in force, but a later call's claim stands in its place: `claims.standing` decides) or `in force`."""

    def __init__(self, ledger: Ledger, known_at: str | None = None):
        with ledger.snapshot():
            self.rows = [row for row in ledger.claims(known_at) if not row["retracts"]]
            held = record.read(ledger, known_at)
        standing = {claim.id for claim in standing_claims(held)[0]}
        in_force = {claim.id for claim in held}
        self.state: dict[str, str] = {row["id"]: "in force" if row["id"] in standing else "superseded" if row["id"] in in_force else "forgotten"
                                      for row in self.rows}
        self.counts = Counter(row["look"] for row in self.rows if row.get("look") and self.state[row["id"]] == "in force")

    def annotation(self, row: dict[str, Any]) -> dict[str, Any]:
        return {"claim": row["id"], "subject": row["subject"], "attribute": row["attribute"], "value": row["value"],
                "uncertainty": row["uncertainty"], "recorded_at": row["recorded_at"], "run": row["run"], "look": row.get("look"),
                "t": iso_ms(_t(row)), "state": self.state[row["id"]]}

    def of_look(self, look: str) -> list[dict[str, Any]]:
        return [self.annotation(row) for row in self.rows if row.get("look") == look]

    def of_things(self, group: frozenset[str]) -> list[dict[str, Any]]:
        """Every annotation about a thing: claims whose subject is one of its handles, and identity claims naming one."""
        return [self.annotation(row) for row in self.rows if row["subject"] in group
                or (row["attribute"] in IDENTITY and isinstance(row["value"], dict) and row["value"].get("other") in group)]


# --- the summary and the timeline ------------------------------------------------------------------------------------------------

def _mount(sensor: Any) -> dict:
    return {"hfov_deg": sensor.hfov_deg, "vfov_deg": sensor.vfov_deg, "range_m": sensor.range_m, "mount": asdict(sensor.mount)}


def span(b: Beliefs) -> tuple[float, float] | None:
    """The first and the latest world time of the record: those of the looks whose time the agent gave (`worldtime`, the one rule of
    the record's clock, so a setup or a time loci stamped itself never stretches it); None for a place with no look."""
    return worldtime.span(b.looks.all())


def summary(root: Path, ledger: Ledger, b: Beliefs) -> dict:
    """The place, the world-time span, counts, the latest record time and tip (for live polling), the frames and the `wgs84` fit,
    the body's footprint and the sensors."""
    looks, found = b.looks.all(), span(b)
    frames = {look.frame for look in looks} | {box.frame for box in map(b.box, b.things) if box is not None}
    join = b.looks.join
    return {
        "place": root.name, "loci": __version__,
        "span": {"first": iso_ms(found[0]), "last": iso_ms(found[1])} if found else None,
        "counts": {"looks": len(looks), "things": len(b.things), "claims": len(b.core.claims), "files": len(ledger.evidence())},
        "recorded_from": ledger.first_started(), "recorded": ledger.latest_recorded(), "tip": list(ledger.tip()),
        "frames": [MAP, *sorted(frames - {MAP})],
        "join": None if join is None else {"lat0": join.lat0, "lon0": join.lon0, "alt0": join.alt0, "rotation_deg": join.rotation_deg,
                                           "sigma_deg": join.sigma_deg, "offset": list(join.offset), "links": join.links},
        "body": b.looks.setup.body,
        "sensors": {name: _mount(sensor) for name, sensor in b.looks.setup.sensors.items()},
    }


def limit_of(text: str | None) -> int:
    if text is None:
        return LIMIT_DEFAULT
    if not text.isdigit() or not 1 <= int(text) <= LIMIT_MAX:
        raise LociError("invalid_field", f"limit {text!r} is not a whole number from 1 to {LIMIT_MAX}", where="limit",
                        allowed=[f"an integer from 1 to {LIMIT_MAX}"])
    return int(text)


def looks_page(b: Beliefs, rows: Rows, since: float | None, until: float | None, limit: int, after: str | None) -> dict:
    """The looks of the timeline in world-time order, `limit` at a time: each with its time, file names and how many annotations
    stand on it. `next` is the `after` that fetches the next page (the last look's id), null on the last page."""
    looks = [look for look in b.looks.all() if (since is None or look.t >= since) and (until is None or look.t <= until)]
    start = 0
    if after is not None:
        found = next((index for index, look in enumerate(looks) if look.id == after), None)
        if found is None:
            raise LociError("invalid_field", f"{after!r} is not a look of this page's range", where="after",
                            allowed=["the `next` of the previous page, with the same since and until"])
        start = found + 1
    page = looks[start:start + limit]
    return {"looks": [{"id": look.id, "t": iso_ms(look.t), "files": [f.name for f in look.files], "annotations": rows.counts[look.id]}
                      for look in page],
            "next": page[-1].id if page and start + limit < len(looks) else None}


# --- one look ------------------------------------------------------------------------------------------------------------------

def unknown_look(b: Beliefs, ref: str) -> ExploreError:
    return ExploreError("unknown_look", f"{ref!r} names no look", status=404, where="look", allowed=b.looks.recent(OFFERED) or ["a look's id (r-...)"])


def look_detail(b: Beliefs, rows: Rows, ref: str) -> dict:
    """A look: its files (with the url that serves their bytes), its pose as stated and as resolved, its sensors' views, the mounts
    it overrides and every annotation citing it. `recorded_at` is when its row was written and `written` when its own call finished
    (its claims come after its row): the record time at which the look stood complete."""
    look = b.looks.get(ref)
    if look is None:
        raise unknown_look(b, ref)
    annotations = rows.of_look(look.id)
    stated = next((a for a in reversed(annotations) if a["attribute"] == "loci.pose" and a["state"] == "in force"), None)
    mounts = [a for a in annotations if a["attribute"] == "loci.mounts" and a["state"] == "in force"]
    body = None if look.body is None else {key: round(value, 4) if isinstance(value, float) else value for key, value in asdict(look.body).items()}
    if body is not None and not faces(look.body):
        body["yaw_deg"] = None                                       # a position and no yaw: the facing is unknown
    return {
        "id": look.id, "t": iso_ms(look.t), "recorded_at": look.recorded_at,
        "written": max([look.recorded_at, *(a["recorded_at"] for a in annotations if a["run"] == look.id)]), "frame": look.frame,
        "files": [{"name": f.name, "evidence": f.evidence, "sha256": f.sha256, "media_type": f.media_type, "bytes": f.size,
                   "url": f"/api/file/{f.sha256}", "sensor": f.sensor} for f in look.files],
        "pose": {"stated": None if stated is None else {"value": stated["value"], "uncertainty": stated["uncertainty"]}, "resolved": body},
        "views": [view_json(view) for view in look.views],
        "mounts": mounts[-1]["value"] if mounts else None,
        "annotations": annotations,
    }


# --- one thing -------------------------------------------------------------------------------------------------------------------

def unknown_thing(b: Beliefs, ref: str) -> ExploreError:
    """The 404 for a reference that names no thing: the code, wording and offer of `identities.unknown_thing` (the things of its kind,
    else the last claimed about), cut to the explorer's own count."""
    error = unknown_handle(ref, "thing", b.things, b.latest_things)
    return ExploreError(error.code, error.message, status=404, where=error.where, allowed=error.allowed[:OFFERED] or ["a thing's handle"])


def _attributes(claims: list[record.Claim]) -> dict:
    merged: dict = {}
    for claim in claims:
        if isinstance(claim.value, dict):
            merged.update(claim.value)
    return merged


def thing_detail(b: Beliefs, rows: Rows, ref: str) -> dict:
    """A thing's whole history: who it is (aliases, `same`, `different`, duplicate hints), what it is called and is, its state
    history, its believed place and box, every sighting with its own estimate and doubt, and every annotation about it."""
    handle = b.resolve(ref)
    if handle is None:
        raise unknown_thing(b, ref)
    thing, group = b.things[handle], b.group(handle)
    identity = [claim for claim in b.core.claims if claim.attribute in IDENTITY and isinstance(claim.value, dict)
                and (claim.subject in group or claim.value.get("other") in group)]

    def links(attribute: str) -> list[dict]:
        return [{"with": c.value["other"] if c.subject in group else c.subject, "look": c.look or c.run,
                 "t": iso_ms(c.t)} for c in identity if c.attribute == attribute]

    sightings = []
    for claim in thing.attrs.get("loci.position", ()):
        est = b.core.geo.locate(claim)
        if est is not None:
            sightings.append({"look": claim.look or claim.run, "t": iso_ms(claim.t), "frame": est.frame,
                              "estimate": [round(est.x, 4), round(est.y, 4), None if est.z is None else round(est.z, 4)],
                              "sigma_m": round(est.sigma, 4), "claim": claim.id})
    description = thing.latest("loci.description")
    return {
        "handle": handle, "kind": thing.kind, "kinds": thing.kinds, "name": thing.name,
        "names": [c.value for c in thing.attrs.get("loci.name", ()) if isinstance(c.value, str)],
        "attributes": _attributes(thing.attrs.get("loci.attributes", [])),
        "description": description.value if description is not None else None,
        "dynamics": thing.dynamics,
        "identity": {"aliases": thing.aliases, "same": links("loci.same_as"), "different": links("loci.different"),
                     "hints": [hint_dict(h) for h in hints_of(b, handle)]},
        "believed": thing_json(b, handle),
        "states": [{"value": c.value, "t": iso_ms(c.t), "look": c.look or c.run, "recorded_at": c.recorded_at}
                   for c in thing.attrs.get("loci.state", ())],
        "sightings": sightings,
        "annotations": rows.of_things(group),
    }


# --- files -----------------------------------------------------------------------------------------------------------------------

def stored_file(root: Path, ledger: Ledger, sha256: str) -> tuple[Path, str, int]:
    """The path, media type and size of the stored file with this content hash, as the record holds them."""
    if not SHA256.match(sha256):
        raise LociError("invalid_field", f"{sha256!r} is not a SHA-256", where="sha256", allowed=["64 lowercase hex digits"])
    row = ledger.evidence_by_sha(sha256)
    path = (root / row["path"]).resolve() if row else None
    if row is None or not path.is_relative_to(root.resolve()) or not path.is_file():
        raise ExploreError("unknown_file", f"the place holds no file with the hash {sha256}", status=404, where="sha256",
                           allowed=["a hash from a look's files"])
    return path, row["media_type"], row["size"]

