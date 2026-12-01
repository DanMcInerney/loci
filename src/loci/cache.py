"""The record as last read, and the beliefs derived from it. The in-force claims, the looks and the evidence rows are read at open and
kept, a cache of the record that follows it (edge rule E9): a committed run lands in it (its claims and look are appended, nothing is
read again); a forget, which changes what is in force, reads them again; so does any call that finds the record has moved on because
another process wrote to this place, which one cheap query tells (`Ledger.tip`). A known_at question reads the record once and keeps
nothing. The last few derived beliefs are kept, so a question without as_of re-evaluates the time-dependent parts only (`Beliefs.at`)."""
from __future__ import annotations

from collections import OrderedDict
from dataclasses import dataclass
from typing import Any

from . import claims, derive, worldtime
from .ledger import Ledger

KEPT = 4                                                   # derived beliefs kept
RECENT_EVIDENCE = 5                                        # evidence ids offered when a reference names none
Clock = worldtime.Clock                                    # the record's clock: (latest world time, when it was written)
Derived = tuple[derive.Beliefs, Clock]


@dataclass
class Written:
    """One run written: its claims (not yet in the cache's list), its look (when it made one), the evidence rows it added, and how
    far the record reached when it was written (read inside its transaction, so it is exactly the record the run lands in)."""
    run: str
    recorded_at: str
    claims: list[claims.Claim]
    look: dict[str, Any] | None
    evidence: dict[str, dict[str, Any]]
    tip: tuple[int, int, int]


@dataclass
class Projection:
    """What `Cache.project` made of a run: the run, the claims in force once it lands and the state it leaves, derived. Only
    `Cache.land` reads it back, except `beliefs`, which a reply is worded from."""
    written: Written
    claims: list[claims.Claim]
    derived: Derived

    @property
    def beliefs(self) -> derive.Beliefs:
        return self.derived[0]


def _order(claim: claims.Claim) -> tuple[float, str, str]:
    return claim.t, claim.recorded_at, claim.id


class Cache:
    """What one `Memory` holds of the record: `claims` (in force, ordered by (t, recorded_at, id)), the `looks` in record order and
    the `evidence` rows by id, as they stood at `tip`, and the beliefs derived from them. Not safe to share between threads."""

    def __init__(self, ledger: Ledger):
        self.ledger = ledger
        self.claims: list[claims.Claim] = []
        self.looks: list[dict[str, Any]] = []
        self.evidence: dict[str, dict[str, Any]] = {}
        self._tip: tuple[int, int, int] = (0, 0, 0)                  # how far the record reached when `claims` was read
        self._revision = 0                                           # changes whenever `claims`, the looks or the evidence do
        self._derived: OrderedDict[tuple, Derived] = OrderedDict()
        self.reload()

    def beliefs(self, as_of: float | None = None, known_at: str | None = None) -> derive.Beliefs:
        """The beliefs at a world time (default: the record's clock, edge rule E10) as known at a record time (default: now)."""
        self.follow()
        key = (self._revision, as_of, known_at)
        entry = self._derived.pop(key, None)
        if entry is None and known_at is None:
            entry = self._derive(self.claims, as_of)
        elif entry is None:
            entry = self._derive(claims.read(self.ledger, known_at), as_of, self.ledger.looks(known_at),
                                 {row["id"]: row for row in self.ledger.evidence(known_at)})
        self._keep(key, entry)
        beliefs, clock = entry
        return beliefs if as_of is not None else beliefs.at(max(worldtime.now(clock), beliefs.now))

    def follow(self) -> None:
        """Make the cache follow the record (E9): another process may have written to this place since the last call. The record
        only grows, so its tip changes with every write that lands; while it has not changed there is nothing to read."""
        if self.ledger.tip() != self._tip:
            self.reload()

    def reload(self) -> None:
        """Read the claims in force, the looks and the evidence again, as one snapshot, and note how far the record reached."""
        with self.ledger.snapshot():
            tip = self.ledger.tip()
            self.claims = claims.read(self.ledger)
            self.looks = self.ledger.looks()
            self.evidence = {row["id"]: row for row in self.ledger.evidence()}
        self._tip = tip
        self._revision += 1

    def project(self, written: Written) -> Projection:
        """The state the record holds once `written` lands, derived before it does (the run is rolled back when what it leaves cannot
        be answered)."""
        rows = sorted([*self.claims, *written.claims], key=_order)
        return Projection(written, rows, self._derive(rows, looks=[*self.looks, *([written.look] if written.look else [])],
                                                      evidence={**self.evidence, **written.evidence}))

    def land(self, projected: Projection) -> None:
        """A committed run joins the cache as `project` left it: its claims (they are new, and none is a retraction, so nothing is read
        again), its look and its new evidence, how far the record now reaches and the state it left, already derived."""
        written = projected.written
        self.claims = projected.claims
        if written.look is not None:
            self.looks.append(written.look)
        self.evidence.update(written.evidence)
        self._tip = written.tip
        self._revision += 1
        self._keep((self._revision, None, None), projected.derived)

    def latest_evidence(self) -> list[str]:
        return [row["id"] for row in reversed(self.ledger.evidence())][:RECENT_EVIDENCE]

    def _derive(self, rows: list[claims.Claim], as_of: float | None = None, looks: list[dict[str, Any]] | None = None,
                evidence: dict[str, dict[str, Any]] | None = None) -> Derived:
        """Beliefs from `rows`, the looks and the evidence (those held unless given) at `as_of`, and the record's clock (`worldtime`,
        from the looks). Without `as_of` the beliefs are for no time yet: `beliefs` sets their `now` to the clock's (edge rule E10),
        which no claim without a look, setup or stamped time can move."""
        beliefs = derive.derive(rows, as_of if as_of is not None else 0.0, cut=as_of is not None,
                                evidence=self.evidence if evidence is None else evidence,
                                looks=self.looks if looks is None else looks)
        return beliefs, worldtime.of(beliefs.looks.all())

    def _keep(self, key: tuple, entry: Derived) -> None:
        self._derived[key] = entry
        while len(self._derived) > KEPT:
            self._derived.popitem(last=False)
