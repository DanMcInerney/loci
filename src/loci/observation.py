"""From what an agent says to the claims that record it (BUILD-PLAN §1.2, §1.7; LEDGER-AND-MENTAL-MAP.md §3.1): the compiling of one
`remember` call into the look it makes (or annotates again) and its claim rows. No math happens here: values are stored as said, and
a relative position is resolved against the pose of its look when beliefs are derived. Every check runs before anything is written.

The call is first checked against the schema (`validation`, which reads `contract`), so the schema is the one description of what a
call may hold, and which fields make a call non-empty is `contract.REMEMBER_FIELDS`. `compile` adds what a schema cannot say, with
`capture` (the look's files, sensors, pose, mounts and setup) and `annotate` (seen, free, not_seen, same, different, note, region).
What an agent sends in a form the schema does not take is rewritten before it gets here (`canonical`)."""
from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from . import annotate, capture, contract, stamps, validation
from .derive import Beliefs
from .errors import LociError


@dataclass
class Compiled:
    """One `remember` as the write needs it. `rows` are claim drafts (`valid_from` is the look's time) without run, look, evidence
    or record time; a draft with `"look": None` cites no look (the setup). `look` is the earlier look a call annotates again;
    `makes_look` says the call makes a look of its own (its run's id), with `files`. `stamped` says the call gave no time and loci
    took the record's clock (`worldtime`) for it."""
    time: str
    stamped: bool = False
    look: str | None = None
    makes_look: bool = False
    files: list[capture.Filing] = field(default_factory=list)
    rows: list[dict[str, Any]] = field(default_factory=list)
    handles: list[str] = field(default_factory=list)          # one per seen item, in order
    created: list[dict[str, str]] = field(default_factory=list)
    fresh: set[str] = field(default_factory=set)              # handles made by this call ("new" ids and names)
    touched: list[str] = field(default_factory=list)          # the things the call said something about
    notes: list[str] = field(default_factory=list)            # what the call left out: "same[0]: already one thing"
    relative: bool = False                                    # it holds a relative position (ahead, left, up of the body)


def _not_recorded_here(observation: dict[str, Any]) -> None:
    """The recorded role's `remember` takes no recording field: the loop that runs the robot records the looks, this server
    annotates them. Refused as any unknown field is, with the reason."""
    for key in contract.RECORDING:
        if key in observation:
            raise LociError("unknown_field", f"{key!r} is not a field of this server: it annotates looks that the loop records "
                            f"({', '.join(contract.RECORDING)} are the loop's)", where=key,
                            allowed=list(contract.REMEMBER_RECORDED["properties"]))


def compile(observation: dict[str, Any], *, beliefs: Beliefs, files: Path | None, evidence: Callable[[str], dict[str, Any] | None],
            latest: Callable[[], Sequence[str]] | None = None, latest_evidence: Callable[[], Sequence[str]] | None = None,
            recorded: bool = False) -> Compiled:
    """Validate one `remember` and compile it to claim rows. `beliefs` are the current ones (a handle, alias or name resolves; the
    looks and the setup in force; their `now` is the record's clock, which a call with no `time` takes); `evidence` finds an evidence
    row by id; `latest` lists handles newest first, `latest_evidence` evidence ids, for errors. `recorded` is the recorded role: the
    call is checked against `contract.REMEMBER_RECORDED`, so it always names its look."""
    if recorded:
        _not_recorded_here(observation)
    schema = contract.REMEMBER_RECORDED if recorded else contract.TOOLS["remember"]["input_schema"]
    validation.check(observation, schema)
    cite = observation.get("look")
    if cite is not None and "context" in observation:
        raise LociError("invalid_field", "context says your context began before a new look; it cannot go with look", where="context",
                        allowed=["context on a new look, or alone"])
    if cite is None and "still" in observation:
        raise LociError("invalid_field", "still says which looks matched your memory, so it needs look", where="still", allowed=["still beside look"])
    wanted = tuple(name for name in contract.AGAIN if name in schema["properties"]) if cite is not None else contract.NEW_LOOK
    if not any(observation.get(name) for name in wanted):
        raise LociError("empty_observation", "there is nothing to remember", where="observation", allowed=list(wanted))
    earlier, notes, stamped = None, [], False
    if cite is not None:
        for key in ("files", "sensor", "time"):
            if key in observation:
                raise LociError("invalid_field", f"{key} cannot go with look: the look keeps its own", where=key, allowed=[f"look without {key}"])
        earlier = capture.look_named(cite, beliefs.looks, "look", notes)
        time = stamps.parse(earlier.t, "time")
    else:
        stamped = "time" not in observation
        time = stamps.parse(beliefs.now if stamped else observation["time"], "time")
    makes_look = cite is None and any(observation.get(name) for name in contract.MAKES_LOOK)
    made = capture.compile(observation, looks=beliefs.looks, time=time, cite=earlier, makes_look=makes_look, files=files,
                           evidence=evidence, latest_evidence=latest_evidence)
    said = annotate.compile(observation, time=time, resolve=beliefs.resolve, handles=beliefs.handles, latest=latest)
    return Compiled(time=time, stamped=stamped, look=earlier.id if earlier else None, makes_look=makes_look, files=made.files,
                    rows=[*made.rows, *said.rows], handles=said.handles, created=said.created, fresh=said.fresh, touched=said.touched,
                    notes=[*notes, *made.notes, *said.notes], relative=said.relative)
