"""The five question families of the stage 2 admission (AFTER-THE-KILL-RULE §10.3, §6), generated from a world's truth, graded against
it, never shown to an agent as truth. Every question is asked at the end of the mission about the past, and carries the one fact the
admission needs besides its gold: whether the perceptions allow the right answer at all (`answerable`).

**Tolerances, stated before any agent answered** (a number outside them is wrong):

| family | the agent answers | correct when |
| --- | --- | --- |
| `distance` | the horizontal distance between two things at a past time | within the larger of 0.5 m or 20% of the true distance |
| `where_then` | where a thing was at a past time, long before the question (it has moved since) | within the larger of 1.0 m or three times the doubt the agent stated for its last sight of the thing before then |
| `changes` | what changed in a space between two visits (moved, appeared, gone, state_changed: the net difference of the space's things) | the same set of (thing, kind) pairs as the truth; an empty set is a right answer |
| `stood_in` | which of the world's places the robot had never stood in by a past time (a tie by construction, see below) | the same set as the truth |
| `identity` | how many distinct things of a kind the mission saw (a tie by construction, see below) | the same number |

**Answerable** (per family, from the perceptions and the truth together; an unanswerable question stays in the set and is counted
apart; each world and seed keeps the first `COUNTS` answerable and unanswerable questions a seeded draw finds): `distance` and
`where_then`, the thing was seen at or before the time asked and has not moved unseen since (a sight `holds` when the thing is still in
the same stay); `changes`, a patient reader of every perception (`reader_changes`: a thing is where its last sight put it unless
`GONE_LOOKS` looks over that space have missed it since, moved past the larger of `MOVE_MIN_M` and three combined doubts, in a state
its last sight showed) states exactly the true net difference, and neither visit falls in an identity slip (from the look where the
agent wrote a thing twice up to the look where it says they are one); `stood_in` and `identity` are always answerable (every duplicate
the agent wrote is resolved by its own `same` before the end).

**Two families tie by construction.** `stood_in` is "the places the robot stood in" (the `region` of a look): not "the spaces or areas never in
view", which needs the cones of the looks. It is not built here: the worlds' visibility is a room (house, warehouse) or a 360 degree range disc
(airspace, roads), which no single pinhole cone says (and a cone sees through the walls the room rule respects), so it needs a
cone-shaped sensor in the worlds and several sensors' files in loci's writes, and the two agents would no longer write the same
perceptions. As built, any notes file holds `stood_in` in its FIRST lines and loci in its `coverage`. `identity` counts things by the idents the
agent gave them, and the `same` pairs that join a slip are part of the shared perception, so any agent that keeps those pairs counts
right. A tie on either says that notes and the ledger keep identity and places stood in alike; it says nothing about areas in view or
about identity the agent has to work out. The table marks both (`BY_CONSTRUCTION`).

"Stood in" is the agent standing in the space (the `region` of a look). A thing is "in" a space as the agent wrote `in`; a duplicate
is the agent's own identity slip and counts once, as the thing it is. A thing the agent judged mobile is left out of `changes` (it is
never in one place long), and a thing it judged fixed is only ever in another state, never gone or moved."""
from __future__ import annotations

import math
import random
from collections import Counter
from dataclasses import dataclass
from typing import Any

from families_perception import Log, Perception, Sight, Truth
from world_run import iso

FAMILIES = ("distance", "where_then", "changes", "stood_in", "identity")
BY_CONSTRUCTION = ("stood_in", "identity")                # families whose answer any notes file holds by construction (see the docstring)
DIST_ABS_M, DIST_REL = 0.5, 0.2
POS_ABS_M, POS_SIGMAS = 1.0, 3.0
MOVE_MIN_M = 1.0
GONE_LOOKS = 3                                         # gone: this many looks over its space in a row missed it (loci's own rule: P_MISS and P_GONE)
MOVED_SINCE_M = 2.0                                   # `where_then`: the thing is at least this far from where it was
COUNTS = {"distance": (8, 2), "where_then": (8, 2), "changes": (5, 1), "stood_in": (3, 0), "identity": (3, 0)}   # (answerable, not) a world and seed
EMPTY_CHANGES = 2                                      # of a changes set, the answerable questions whose true set is empty


@dataclass(frozen=True)
class Question:
    family: str
    qid: str
    text: str
    args: dict                                          # what the agent is told
    gold: Any                                           # hidden
    answerable: bool                                    # hidden
    tol: dict                                           # hidden


# --- evidence: what the perceptions let a careful reader say ------------------------------------------------------------------
def last_before(log: Log, name: str, t: float) -> tuple[Perception, Sight, Truth] | None:
    """The latest sight of `name` at or before `t`."""
    found = [s for s in log.sightings(name) if s[0].t <= t]
    return found[-1] if found else None


def state_at(log: Log, name: str, t: float) -> str | None:
    return log.at(t)[name][2]


def holds(log: Log, name: str, sight: tuple[Perception, Sight, Truth], t: float, state: bool = False) -> bool:
    """The sight still tells where `name` is at `t` (same stay: no move unseen), and with `state` what state it is in."""
    p, _, truth = sight
    return truth.stay == log.world.stay_index(name, t) and (not state or state_at(log, name, p.t) == state_at(log, name, t))


def seen_by(log: Log, name: str, t: float, state: bool = False) -> tuple[Perception, Sight, Truth] | None:
    """The latest sight of `name` at or before `t` if it still holds at `t`, else None."""
    sight = last_before(log, name, t)
    return sight if sight is not None and holds(log, name, sight, t, state) else None


def in_slip(log: Log, t: float) -> bool:
    """`t` falls from the look where the agent wrote a thing twice up to (not including) the look where it says they are one."""
    return any(log.perceptions[d["look"]].t <= t < log.perceptions[d["declared"]].t for d in log.duplicates
               if d["declared"] < len(log.perceptions))


def movable_names(log: Log) -> list[str]:
    return [n for n, thing in log.world.things.items() if thing.dynamics != "mobile"]


# --- distance, where_then -----------------------------------------------------------------------------------------------------
def _pick(candidates: list[Question], family: str) -> list[Question]:
    want_yes, want_no = COUNTS[family]
    yes, no = [q for q in candidates if q.answerable], [q for q in candidates if not q.answerable]
    chosen = yes[:want_yes] + no[:want_no]
    return [Question(q.family, f"{family}-{i}", q.text, q.args, q.gold, q.answerable, q.tol) for i, q in enumerate(chosen)]


def distance_questions(log: Log, rng: random.Random) -> list[Question]:
    n = len(log.perceptions)
    names, out = movable_names(log), []
    for _ in range(300):
        look = log.perceptions[rng.randrange(int(0.25 * n), int(0.75 * n))]
        here = [x for x in names if log.at(look.t)[x][0] is not None]
        if len(here) < 2:
            continue
        a, b = rng.sample(here, 2)
        at = log.at(look.t)
        gold = math.dist(at[a][0][:2], at[b][0][:2])
        ok = seen_by(log, a, look.t) is not None and seen_by(log, b, look.t) is not None
        text = f"How far apart horizontally, centre to centre, were {a} and {b} at {iso(look.t)}?"
        out.append(Question("distance", "", text, {"a": a, "b": b, "time": iso(look.t)}, gold, ok, {"abs": DIST_ABS_M, "rel": DIST_REL}))
    return _pick(out, "distance")


def where_questions(log: Log, rng: random.Random) -> list[Question]:
    n, out = len(log.perceptions), []
    names = [x for x in movable_names(log) if log.world.things[x].dynamics in ("movable", "transient")]
    for _ in range(300 if names else 0):
        look = log.perceptions[rng.randrange(int(0.1 * n), int(0.45 * n))]
        name = rng.choice(names)
        before, after = log.at(look.t)[name][0], log.at(log.t_end)[name][0]
        if before is None or (after is not None and math.dist(before[:2], after[:2]) < MOVED_SINCE_M):
            continue
        sight = seen_by(log, name, look.t)
        tol = max(POS_ABS_M, POS_SIGMAS * sight[1].sigma) if sight else POS_ABS_M
        text = f"Where was {name} at {iso(look.t)}? Answer as a position in the world frame, in metres."
        out.append(Question("where_then", "", text, {"thing": name, "time": iso(look.t)}, before[:2], sight is not None, {"m": tol}))
    return _pick(out, "where_then")


# --- changes ------------------------------------------------------------------------------------------------------------------
def reader_here(log: Log, name: str, space: str, t: float) -> tuple[Sight | None, bool]:
    """What a patient reader of every perception up to `t` holds about `name` in `space`: its last sight, and whether that says the
    thing is there (its last sight was in the space and fewer than `GONE_LOOKS` looks over the space have missed it since)."""
    last = last_before(log, name, t)
    if last is None or last[1].inside != space:
        return None, False
    misses = sum(1 for p in log.perceptions if p.region == space and last[0].t < p.t <= t)
    return last[1], misses < GONE_LOOKS


def reader_changes(log: Log, space: str, t1: float, t2: float) -> list[tuple[str, str]]:
    """The net difference of `space`'s things between two times as a patient reader of the perceptions would state it."""
    out: list[tuple[str, str]] = []
    for name in movable_names(log):
        (s1, here1), (s2, here2) = reader_here(log, name, space, t1), reader_here(log, name, space, t2)
        if here2 and not here1:
            out.append((name, "appeared"))
        elif here1 and not here2:
            out.append((name, "gone"))
        elif here1 and here2:
            if math.dist(s1.xyz[:2], s2.xyz[:2]) >= max(MOVE_MIN_M, 3 * math.hypot(s1.sigma, s2.sigma)):
                out.append((name, "moved"))
            if s1.state is not None and s2.state is not None and s1.state != s2.state:
                out.append((name, "state_changed"))
    return sorted(out)


def net_changes(log: Log, space: str, t1: float, t2: float) -> tuple[list[tuple[str, str]], bool]:
    """The net difference of `space`'s things between two times (the truth), and whether the perceptions let a patient reader state
    exactly that (`reader_changes` equals it, and neither time falls in an identity slip)."""
    a1, a2 = log.at(t1), log.at(t2)
    gold: list[tuple[str, str]] = []
    for name in movable_names(log):
        (p1, in1, st1), (p2, in2, st2) = a1[name], a2[name]
        here1, here2 = p1 is not None and in1 == space, p2 is not None and in2 == space
        if here2 and not here1:
            gold.append((name, "appeared"))
        elif here1 and not here2:
            gold.append((name, "gone"))
        elif here1 and here2:
            if math.dist(p1[:2], p2[:2]) >= MOVE_MIN_M:
                gold.append((name, "moved"))
            if st1 != st2:
                gold.append((name, "state_changed"))
    gold.sort()
    return gold, reader_changes(log, space, t1, t2) == gold and not in_slip(log, t1) and not in_slip(log, t2)


def changes_questions(log: Log, rng: random.Random) -> list[Question]:
    by_space: dict[str, list[Perception]] = {}                  # the first look of each round in each space: a visit
    for p in log.perceptions:
        visits = by_space.setdefault(p.region, [])
        if not visits or visits[-1].round != p.round:
            visits.append(p)
    pairs = [(s, a, b) for s, looks in by_space.items() for i, a in enumerate(looks) for b in looks[i + 1:]
             if a.round >= 1 and 1 <= b.round - a.round <= 6]
    rng.shuffle(pairs)
    full, empty, un = [], [], []
    for space, a, b in pairs:
        gold, ok = net_changes(log, space, a.t, b.t)
        text = (f"What changed in {space} between your look at {a.time} and your look at {b.time}? "
                "List each (thing, one of moved, appeared, gone, state_changed); an empty list if nothing did.")
        q = Question("changes", "", text, {"space": space, "t1": a.time, "t2": b.time}, gold, ok, {})
        (un if not ok else full if gold else empty).append(q)
    want_yes, want_no = COUNTS["changes"]
    chosen = full[:want_yes - EMPTY_CHANGES] + empty[:EMPTY_CHANGES] + un[:want_no]
    return [Question(q.family, f"changes-{i}", q.text, q.args, q.gold, q.answerable, q.tol) for i, q in enumerate(chosen)]


# --- stood_in, identity -------------------------------------------------------------------------------------------------------
def stood_in_questions(log: Log, rng: random.Random) -> list[Question]:
    first = [p for p in log.perceptions if p.round == 0]
    marks = [max(1, len(first) // 2 - 1), len(first) + len(first) // 2, len(log.perceptions) - 1]
    out = []
    for i, k in enumerate(marks):
        p = log.perceptions[k]
        visited = {x.region for x in log.perceptions if x.t <= p.t}
        gold = sorted(s for s in log.world.spaces if s not in visited)
        text = f"As of {p.time}, which of these places had you never stood in? {', '.join(sorted(log.world.spaces))}"
        out.append(Question("stood_in", f"stood_in-{i}", text, {"time": p.time, "places": sorted(log.world.spaces)}, gold, True, {}))
    return out


def identity_questions(log: Log, rng: random.Random) -> list[Question]:
    world = log.world
    kinds = Counter(t.kind for t in world.things.values())
    every = {*kinds, *(s.kind for s in world.spaces.values())}
    single = [k for k, c in kinds.items() if c >= 2 and " " not in k and not any(k in other.split() for other in every if other != k)]
    single.sort(key=lambda k: (-kinds[k], k))
    unresolved = any(d["declared"] >= len(log.perceptions) for d in log.duplicates)
    out = []
    for i, kind in enumerate(single[:COUNTS["identity"][0]]):
        gold = sum(1 for name, t in world.things.items() if t.kind == kind and log.sightings(name))
        out.append(Question("identity", f"identity-{i}", f"How many distinct {kind}s did the mission see, counting each once?",
                            {"kind": kind}, gold, not unresolved, {}))
    return out


def generate(log: Log) -> list[Question]:
    """Every family's questions for `log`, drawn with one generator per (world, seed, family)."""
    makers = {"distance": distance_questions, "where_then": where_questions, "changes": changes_questions,
              "stood_in": stood_in_questions, "identity": identity_questions}
    out: list[Question] = []
    for family in FAMILIES:
        rng = random.Random(f"families:{log.world.name}:{log.world.seed}:{family}")
        out += makers[family](log, rng)
    return out


# --- grading ------------------------------------------------------------------------------------------------------------------
def grade(log: Log, q: Question, answer: Any) -> bool:
    """Whether `answer` is right under the family's stated tolerance. None (no answer) is wrong."""
    if answer is None:
        return False
    if q.family == "distance":
        return abs(answer["metres"] - q.gold) <= max(q.tol["abs"], q.tol["rel"] * q.gold)
    if q.family == "where_then":
        return math.dist((answer["x"], answer["y"]), q.gold) <= q.tol["m"]
    if q.family == "changes":
        given = {(log.name_of.get(ident, ident), kind) for ident, kind in answer["events"]}
        return sorted(given) == q.gold
    if q.family == "stood_in":
        return sorted(set(answer["never"])) == q.gold
    return answer["count"] == q.gold
