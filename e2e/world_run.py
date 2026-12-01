"""What a scripted run keeps (BUILD-PLAN §7.3): its settings, every reply it received, its own observation log, and the
ledger readers the tests use."""
from __future__ import annotations

import sqlite3
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path

from loci_stdio import Result
from worlds import Position, World

MISS = 0.1                                   # each visible thing is missed with this probability
RANGE_REL, RANGE_ABS, BEARING_DEG, HEADING_DEG = 0.05, 0.1, 2.0, 1.0
POSE_SIGMA_M = {"house": 0.05, "warehouse": 0.05, "roads": 0.5, "airspace": 2.0}
TRACK_GAP_S = 600.0                          # a mobile thing's track breaks past this gap (placement's TAU_S["mobile"])
CHECKPOINTS = (1, 4, 8)                      # recall a thing after its 1st, 4th and 8th sighting in a stay
FORCED_DUPLICATES = 4
STALE = "6h"
MOBILE_CHECKS = 40                           # most velocity checkpoints per mobile thing


@dataclass
class Seen:
    """One thing the agent wrote in a look."""
    name: str                         # the truth name
    handle: str
    dup: bool                         # written as "new" although the agent already had a handle: a forced duplicate


@dataclass
class Sighting:
    name: str
    handle: str
    t: float
    look: int
    truth: Position
    sigma_m: float                    # the total stated doubt loci reads (§2.2): sigma_m, the pose and the heading together
    stay: int
    declared_in: str | None
    state: str | None
    dup: bool


@dataclass
class Look:
    index: int
    t: float
    day: int
    round: int
    space: str
    request: dict
    observation: str = ""
    recorded_at: str = ""
    seen: list[Seen] = field(default_factory=list)
    hints: list[dict] = field(default_factory=list)
    pose: tuple[float, float] = (0.0, 0.0)      # the stop's true position: what the agent could see from there


@dataclass
class Query:
    """A question the agent asked, with the time it passed as `as_of`."""
    label: str
    args: dict
    t: float
    result: Result


@dataclass
class EndOfDay:
    t: float
    day: int
    brief: Query
    coverage: Query
    stale: Query
    changes: dict[str, Query]         # by space name: changes_since the day began, in that space
    changes_all: Query                # the same without a space


@dataclass
class Run:
    world: World
    looks: list[Look] = field(default_factory=list)
    sightings: dict[str, list[Sighting]] = field(default_factory=lambda: defaultdict(list))
    states: dict[str, list[tuple[float, str, int]]] = field(default_factory=lambda: defaultdict(list))   # (t, value, look)
    handles: dict[str, str] = field(default_factory=dict)          # truth name -> the handle the agent keeps using
    names: dict[str, str] = field(default_factory=dict)            # every handle -> its truth name
    dups: list[dict] = field(default_factory=list)                 # {"name", "original", "duplicate", "look", "hinted"}
    declared: list[dict] = field(default_factory=list)             # {"kind": same|different, "pair", "look"}
    checkpoints: list[dict] = field(default_factory=list)          # {"name", "handle", "stay", "n", "t", "look", "result"}
    routes: list[Query] = field(default_factory=list)
    eod: dict[int, EndOfDay] = field(default_factory=dict)
    final: dict[str, Query] = field(default_factory=dict)          # recall(id) per truth name at the last look
    duplicate_recalls: dict[str, Query] = field(default_factory=dict)
    past: dict[float, dict] = field(default_factory=dict)          # {"things": {name: Query}, "contents": {space: Query}}
    mobile: dict[str, dict] = field(default_factory=dict)          # {"last": t, "early": Query, "late": Query}
    brief_known_at: Query | None = None
    restart: dict[str, dict] = field(default_factory=dict)         # "before" / "after": {"as_of", "brief", "things"}
    spaces_used: list[str] = field(default_factory=list)           # region, in and not_seen.in targets, by first use
    calls: list[tuple[str, float]] = field(default_factory=list)
    claim_count: int = 0
    remember_count: int = 0
    seconds: float = 0.0


def iso(t: float) -> str:
    return datetime.fromtimestamp(t, UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def claim_count(place: Path) -> tuple[int, int]:
    """(claims, remember runs) read from the ledger read-only; (0, 0) when there is no ledger."""
    path = place / "ledger.sqlite"
    if not path.exists():
        return 0, 0
    connection = sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)
    try:
        claims_n = connection.execute("SELECT COUNT(*) FROM claims").fetchone()[0]
        runs_n = connection.execute("SELECT COUNT(*) FROM runs WHERE params LIKE '%\"remember\"%'").fetchone()[0]
    finally:
        connection.close()
    return claims_n, runs_n


def evidence_count(place: Path) -> int:
    """The evidence rows of the place's ledger, read read-only."""
    connection = sqlite3.connect((place / "ledger.sqlite").as_uri() + "?mode=ro", uri=True)
    try:
        return connection.execute("SELECT COUNT(*) FROM evidence").fetchone()[0]
    finally:
        connection.close()


class AgentError(AssertionError):
    """The agent wrote something the contract or the server refused: a defect of this lane or of loci, never noise."""
