"""Which in-force claims a forget withdraws: the claims of one observation, one claim, or one thing and everything said about it
(with its identity claims), in record order. The recorded role (the agent's side of a loop that records the looks) withdraws only
its own annotations: never a pose, mounts or setup (what the loop recorded: the look would be left unposed, and this role cannot
state a pose again) and never what another producer wrote. Its `observation` may be a look (a frame label, a file name or the look's
r- id; a name that several looks hold is refused, listing them): every claim in force that cites the look, of which it withdraws its
own. Any other id is a run, as in the default role. The recorded role is offered no `detail` and no `claim`, so its refusals name
neither."""
from __future__ import annotations

from typing import NamedTuple

from . import claims, identities
from .cache import Cache
from .errors import LociError
from .ledger import Ledger
from .looks import Look

TARGETS = ("observation", "id", "claim")
RECORDED_TARGETS = ("observation", "id")


class Withdrawn(NamedTuple):
    """What a forget withdraws: the claim ids in record order, how many more the role keeps, and the look they were said at when
    the `observation` named one, as a reply calls it (with its id)."""
    claims: list[str]
    kept: int
    at: tuple[str, str] | None = None


def named(asked: dict, recorded: bool = False) -> tuple[str, str]:
    """The one target a forget names, as (which of `TARGETS`, its value); a call naming none or several is refused."""
    found = [key for key in TARGETS if key in asked]
    if len(found) != 1:
        raise LociError("one_target", "forget needs exactly one of observation, id and claim", where="forget",
                        allowed=list(RECORDED_TARGETS if recorded else TARGETS))
    return found[0], asked[found[0]]


def targets(ledger: Ledger, cache: Cache, target: str, value: str, *, recorded: bool, producer: str) -> Withdrawn:
    """The claims in force that forgetting `target` (`observation`, `id` or `claim`) named `value` withdraws, in record order, how many
    of those the role keeps and the look it named, if any. The record's claims and runs are read once."""
    rows, runs = ledger.claims(), ledger.runs()
    by_id, force = {row["id"]: row for row in rows}, claims.in_force_of(rows)
    look: Look | None = None
    if target == "observation":
        beliefs = cache.beliefs()
        found = beliefs.looks.named(value) if recorded else []
        if len(found) > 1:
            raise LociError("invalid_field", f"{value!r} names {len(found)} looks: name one of them", where="observation",
                            allowed=[each.label for each in found])
        if found:
            look = found[0]
            chosen = [row["id"] for row in rows if row["look"] == look.id and force[row["id"]]]
        elif value not in runs:
            raise LociError("unknown_observation", f"no observation {value!r}", where="observation",
                            allowed=["a look: its frame label, file name or r- id", "an r- id a forget gave"] if recorded
                            else ["an r-... id from a reply's detail"])
        else:
            chosen = [row["id"] for row in rows if row["run"] == value and force[row["id"]]]
    elif target == "claim":
        if value not in by_id:
            raise LociError("unknown_claim", f"no claim {value!r}", where="claim", allowed=["a c-... id from recall's detail"])
        chosen = [value] if force[value] else []
    else:
        beliefs = cache.beliefs()
        handle = beliefs.resolve(value)
        if handle is None:
            raise identities.unknown_thing(value, "id", beliefs.handles, beliefs.latest_things)
        group = beliefs.group(handle)
        chosen = [row["id"] for row in rows if force[row["id"]] and not row["retracts"] and (
            row["subject"] in group or (row["attribute"] in identities.IDENTITY and row["value"].get("other") in group))]
    if not chosen:
        raise LociError("already_forgotten", f"nothing of that {target} is in force", where=target,
                        allowed=["forget the forget's observation to restore it"])
    if not recorded:
        return Withdrawn(chosen, 0)
    own = [claim for claim in chosen if _is_own(by_id[claim], runs, producer)]
    if not own:
        _refuse(rows, runs, force, target, look, producer)
    at = None if look is None else (beliefs.looks.called(look), look.id)
    return Withdrawn(own, len(chosen) - len(own), at)


def _is_own(row: dict, runs: dict, producer: str) -> bool:
    """An annotation of this producer: not what the loop records, nor what another server wrote."""
    return row["attribute"] not in claims.RECORDED and runs[row["run"]]["producer"] == producer


def _refuse(rows: list[dict], runs: dict, force: dict, target: str, look: Look | None, producer: str) -> None:
    """The recorded role has nothing of its own in force to withdraw. At a look whose annotations it already withdrew, that is
    `already_forgotten`, naming the forgets that did it; else it is what the loop recorded or another server wrote."""
    if look is not None:
        said = {row["id"] for row in rows if row["look"] == look.id and _is_own(row, runs, producer)}
        undone = [row["run"] for row in rows if row["retracts"] in said and force[row["id"]]]
        if undone:
            raise LociError("already_forgotten", f"what this server said at {look.label} is withdrawn already", where=target,
                            allowed=[f"forget observation={run} to restore it" for run in dict.fromkeys(undone)])
    raise LociError("invalid_field", f"that {target} holds what the loop recorded (pose, mounts, setup) or what another server "
                    "wrote: this server forgets only its own annotations", where=target,
                    allowed=["observation: a look (frame label, file name or r- id): what this server said at it",
                             "observation: an r- id a forget gave, to undo it", "id: a thing"])
