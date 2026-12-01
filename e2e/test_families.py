"""The plumbing of the stage 2 family admission (AFTER-THE-KILL-RULE §10.3): free, no model, nothing here asserts a number of the table.

What these tests guard, each a contract the table depends on:
- the two agents are given one and the same perception, which holds no truth, and play a world end to end through real servers
  (`loci serve`, `loci_bench.tape serve`), one `remember` a look and one file a look for loci, notes in the tape place;
- every family yields questions in every world, and a question's gold is not something an agent is shown;
- the budget (4 tool calls a question, 2 looks a call) is enforced for any agent, and an agent over it has not answered;
- a viewed look gives back exactly that look's perceptions; the tape agent answers from the numbers in its notes, and looks again
  only when the notes do not hold the answer;
- the tolerances of `families.grade` and the admission rule of the table are the stated ones.

Expected values are written out by hand (literals, or read from the world's stop list), never computed by the code under test.
The table itself is `benchmarks/analysis/families_table.py`: the numbers are a measurement and live there."""
from __future__ import annotations

import atexit
import json
import math
import shutil
import sys
import tempfile
from dataclasses import replace
from functools import cache
from pathlib import Path
from types import SimpleNamespace

import pytest
from families import FAMILIES, Question, generate, grade
from families_agents import MAX_CALLS, MAX_LOOKS, Belief, BudgetError, Toolbox, diff_beliefs, run_questions
from families_dense import dense
from families_loci import LociAgent
from families_notes import parse, snapshot, view_recs
from families_perception import Log, perceive
from families_run import play
from families_tape import LookViewer, TapeAgent
from loci_stdio import Result, run
from world_run import claim_count, evidence_count
from worlds import WORLDS, build

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "benchmarks" / "analysis"))
import families_table as table

RUNS = [(w, s) for w in WORLDS for s in (1, 2)]
_FOLDERS: list[Path] = []
atexit.register(lambda: [shutil.rmtree(folder, ignore_errors=True) for folder in _FOLDERS])


def small_house():
    """The house for its first 45 looks (nine passes): enough for every family, a few seconds a server."""
    world = build("house", 1)
    return replace(world, stops=world.stops[:45])


@cache
def small_log() -> Log:
    return perceive(small_house())


@cache
def played_small():
    folder = Path(tempfile.mkdtemp(prefix="loci-families-"))
    _FOLDERS.append(folder)
    return folder, play(small_house(), folder / "play", ("loci", "tape"))


# --- one perception, no truth -------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("world,seed", RUNS)
def test_the_perception_is_deterministic_and_every_family_yields_questions(world, seed):
    """Two runs of a world and seed give the same looks, the same questions and the same gold; each of the five families is asked."""
    a, b = perceive(build(world, seed)), perceive(build(world, seed))
    assert [p.dump() for p in a.perceptions] == [p.dump() for p in b.perceptions]
    qa, qb = generate(a), generate(b)
    assert [(q.qid, q.args, q.gold, q.answerable) for q in qa] == [(q.qid, q.args, q.gold, q.answerable) for q in qb]
    assert {q.family for q in qa} == set(FAMILIES)
    assert all(q.answerable for q in qa if q.family in ("stood_in", "identity"))        # these two are always answerable


@pytest.mark.parametrize("world,seed", RUNS)
def test_a_thing_written_twice_is_declared_the_same_at_the_next_look(world, seed):
    """The agent's identity slip is its own and short: the duplicate is a new thing under `<name>#2`, and the very next look says the pair
    is one thing (original first), so every question that counts things can count them once."""
    log = perceive(build(world, seed))
    assert log.duplicates                                                  # the e2e agent forces some in every world
    for d in log.duplicates:
        assert d["ident"] == d["original"] + "#2" and log.name_of[d["ident"]] == d["original"]
        made, resolved = log.perceptions[d["look"]], log.perceptions[d["look"] + 1]
        assert any(s.ident == d["ident"] and s.new for s in made.seen)
        assert (d["original"], d["ident"]) in resolved.same and d["declared"] == d["look"] + 1


def test_the_agents_are_handed_the_looks_and_the_frame_and_no_truth():
    """What an agent gets (`Log.feed`) is the looks in order and the mission's frame; the world's things, spaces and truth are not in it."""
    log = small_log()
    feed = log.feed()
    assert list(feed.perceptions) == log.perceptions
    assert (feed.frame.things, feed.frame.spaces, feed.frame.stops) == ({}, {}, [])
    assert feed.frame.never_visited == "" and feed.frame.days == log.world.days
    allowed = {"label", "time", "round", "region", "pose", "seen", "not_seen", "same"}
    sight_keys = {"ident", "kind", "at", "space", "new", "dynamics", "state", "in", "size_m", "connects"}
    for p in feed.perceptions:
        dump = p.dump()
        assert set(dump) <= allowed
        assert all(set(s) <= sight_keys for s in dump["seen"])
        assert json.loads(json.dumps(dump)) == dump                       # a sensor file is plain JSON, what `view` and `frames` hand back
    # a thing is perceived with noise: its estimate is near the truth, never equal to it
    errors = [math.dist(s.xyz[:2], log.truth[(p.n, s.ident)].position[:2]) for p in log.perceptions for s in p.seen
              if not s.space and log.truth[(p.n, s.ident)].position is not None]
    assert errors and all(0.0 < e < 5.0 for e in errors)


def test_an_agent_holds_no_log_and_so_no_truth():
    """The agents are built from a `Feed`; nothing they keep is a `Log` (which carries the truth)."""
    log, feed = small_log(), small_log().feed()
    tape = TapeAgent(feed, None, Path("."))
    loci = LociAgent(feed, None)
    for agent in (tape, loci):
        assert not any(isinstance(value, Log) for value in vars(agent).values())
        assert agent.feed is feed
    assert log.truth                                                      # the truth exists, on the other side


def test_gold_is_the_truth_of_the_world_not_a_reading_of_the_perceptions():
    """The coverage gold of the first question is the places no stop had reached by then, read off the world's stop list; the
    identity gold of a kind is at most the number of things of that kind the world holds."""
    log = small_log()
    questions = generate(log)
    first = next(q for q in questions if q.family == "stood_in")
    when = next(p for p in log.perceptions if p.time == first.args["time"])
    reached = {stop.space for stop in log.world.stops if stop.t <= when.t}
    assert first.gold == sorted(set(log.world.spaces) - reached)
    assert "attic" in first.gold                                          # the house's attic is never a stop
    for q in (q for q in questions if q.family == "identity"):
        assert 1 <= q.gold <= sum(1 for t in log.world.things.values() if t.kind == q.args["kind"])


def test_a_dense_world_has_more_objects_and_the_same_walk():
    """`dense(world, 3)` keeps every thing, adds two shifted copies of each thing that joins no places (named `<name>.<k>`), and leaves the
    spaces, the passages and the stops alone; the agents still perceive it and every family is asked."""
    world = small_house()
    objects = [n for n, t in world.things.items() if not t.connects]
    passages = [n for n, t in world.things.items() if t.connects]
    assert objects and passages
    thick = dense(world, 3)
    assert len(thick.things) == len(passages) + 3 * len(objects)
    assert {f"{n}.{k}" for n in objects for k in (1, 2)} <= set(thick.things) and not any(f"{n}.1" in thick.things for n in passages)
    assert thick.stops == world.stops and thick.spaces == world.spaces
    original, copy = world.things["mug"].schedule[0], thick.things["mug.1"].schedule[0]
    assert (copy.t_from, copy.space) == (original.t_from, original.space) and 0.0 < math.dist(copy.position, original.position) < 2.0
    assert dense(world, 1) is world and thick.things["mug"] == world.things["mug"]            # the original things are not moved
    assert {q.family for q in generate(perceive(thick))} == set(FAMILIES)


# --- the budget ---------------------------------------------------------------------------------------------------------------
async def _tool(args: dict) -> Result:
    return Result("ok", None, None)


def test_the_budget_is_four_calls_and_two_looks_a_call():
    """A fifth call, and a call that would show a third look, are refused for any agent, with BudgetError."""
    assert (MAX_CALLS, MAX_LOOKS) == (4, 2)
    tb = Toolbox({"notes": _tool, "frames": _tool}, lambda tool, args: len(args.get("label", ())) if tool == "frames" else 0)
    run(tb.call("frames", {"label": ["k0", "k1"]}))                       # two looks: allowed
    with pytest.raises(BudgetError):
        run(tb.call("frames", {"label": ["k0", "k1", "k2"]}))             # three looks: refused, and not counted as a call
    assert tb.calls == 1
    for _ in range(3):
        run(tb.call("notes", {}))
    assert tb.left == 0
    with pytest.raises(BudgetError):
        run(tb.call("notes", {}))                                         # the fifth call


def test_an_agent_over_budget_has_not_answered_and_is_wrong():
    """The runner records a question an agent could not answer in four calls as `over_budget`, without an answer, and wrong."""
    class Greedy:
        name = "greedy"

        def toolbox(self):
            return Toolbox({"notes": _tool})

        async def answer(self, q, tb):
            for _ in range(MAX_CALLS + 1):
                await tb.call("notes", {})
            return {"count": 3}

    log = small_log()
    question = next(q for q in generate(log) if q.family == "identity")
    [outcome] = run(run_questions(Greedy(), log, [question]))
    assert (outcome.status, outcome.answer, outcome.correct, outcome.calls) == ("over_budget", None, False, MAX_CALLS)


# --- a viewed look is its perceptions -----------------------------------------------------------------------------------------
def test_a_viewed_look_gives_back_exactly_that_looks_perceptions():
    """`frames` by label returns each look's sensor file as it was written; a range lists labels and shows the first two; no more than
    two looks a call; a look never delivered is an error."""
    feed = small_log().feed()
    viewer = LookViewer(feed)
    reply = run(viewer.frames({"label": ["k3", "k7"]}))
    shown = [json.loads(line.split(": ", 1)[1]) for line in reply.text.splitlines()]
    assert shown == [feed.perceptions[3].dump(), feed.perceptions[7].dump()]
    assert run(viewer.frames({"label": ["k0", "k1", "k2"]})).error["error"] == "unknown_frame"
    assert run(viewer.frames({"label": ["k9999"]})).error["error"] == "unknown_frame"
    p = feed.perceptions[10]
    ranged = run(viewer.frames({"since": p.time, "until": feed.perceptions[14].time})).text
    assert ranged.startswith("5 frames in that range:") and all(f"- k{n} at " in ranged for n in range(10, 15))
    assert ranged.count(" at ") == 5 + 2                                  # five listed, two shown


def test_view_recs_place_a_thing_by_arithmetic_on_the_dump():
    """The robot at (1, 2) facing 90 degrees sees a thing 3 m ahead and 1 m to the left: it is at (0, 5) and 0.9 m up."""
    dump = {"label": "k0", "time": "2026-12-14T07:00:00Z", "pose": {"x": 1.0, "y": 2.0, "yaw_deg": 90.0, "sigma_m": 0.3, "yaw_sigma_deg": 0.0},
            "seen": [{"ident": "mug", "kind": "mug", "dynamics": "movable", "at": {"ahead_m": 3.0, "left_m": 1.0, "up_m": 0.9, "sigma_m": 0.4},
                      "in": "kitchen"}, {"ident": "kitchen", "kind": "room", "space": True, "at": {"ahead_m": 0.0, "left_m": 0.0, "sigma_m": 0.1}}]}
    [rec] = view_recs(build("house", 1), dump)                            # the room is a place, not a thing to hold
    assert (rec.ident, rec.kind, rec.dyn, rec.inside, rec.label) == ("mug", "mug", "movable", "kitchen", "k0")
    assert rec.xyz == pytest.approx((0.0, 5.0, 0.9))
    assert rec.sigma == pytest.approx(math.hypot(0.4, 0.3))               # no heading doubt: the range and pose doubts together


# --- the tape agent reads its notes -------------------------------------------------------------------------------------------
NOTES = """1. k3 12-14T09:00:00 hall
FIRST hall
NEW a thing fixed 0.0 0.0 0.0 s0.10 in=hall
NEW b thing movable 3.0 4.0 0.0 s0.10 in=hall

2. k9 12-14T12:00:00 kitchen
MOVED b 6.0 8.0 0.0 s0.10 in=kitchen
STATE a open>closed in=hall"""


def _fake(notes: str, frames=None) -> Toolbox:
    async def read(args: dict) -> Result:
        return Result(notes, None, None)

    async def no_frames(args: dict) -> Result:
        raise AssertionError("the notes hold the answer: the agent must not look again")

    return Toolbox({"notes": read, "frames": frames or no_frames}, lambda tool, args: LookViewer.SHOWN if tool == "frames" else 0)


def _question(family: str, args: dict) -> Question:
    return Question(family, f"{family}-0", "", args, None, True, {})


def test_notes_parse_back_into_what_the_agent_believed():
    """The notes above, read back: where each thing was and in what state at a time, from the latest record at or before it."""
    notes = parse(NOTES)
    assert not notes.cut and notes.baseline == -math.inf
    t = parse("1. k3 12-14T09:00:00 hall\nNEW x thing fixed 0 0 0 s0.1").recs[0].t      # 2026-12-14T09:00:00Z
    at_noon = snapshot(notes.recs, t + 3 * 3600)
    assert at_noon["b"].xyz == (6.0, 8.0, 0.0) and at_noon["b"].inside == "kitchen"
    assert at_noon["a"].state == "closed" and at_noon["a"].xyz == (0.0, 0.0, 0.0)
    before = snapshot(notes.recs, t + 60)
    assert before["b"].xyz == (3.0, 4.0, 0.0) and before["a"].state is None
    assert notes.visited() == {"hall": t}
    cut = parse("(12 older notes not shown)\n\n13. k40 12-15T09:00:00 hall\nNEW c thing fixed 1 1 1 s0.1")
    assert cut.cut and cut.baseline == math.inf                           # cut, and no digest read in full: no snapshot is complete


def test_the_tape_agent_answers_a_distance_from_the_numbers_in_its_notes_and_looks_no_more():
    """a is at (0, 0) and b at (3, 4) at 09:00, and b moved at 12:00: at 10:00 they were 5 m apart, at 13:00 10 m, in one call."""
    agent = TapeAgent(small_log().feed(), None, Path("."))
    early = _question("distance", {"a": "a", "b": "b", "time": "2026-12-14T10:00:00Z"})
    late = _question("distance", {"a": "a", "b": "b", "time": "2026-12-14T13:00:00Z"})
    tb = _fake(NOTES)
    assert run(agent.answer(early, tb)) == {"metres": pytest.approx(5.0)} and tb.calls == 1
    assert run(agent.answer(late, _fake(NOTES))) == {"metres": pytest.approx(10.0)}


def test_the_tape_agent_looks_again_when_its_notes_do_not_hold_the_answer():
    """With no notes it views the look at the time asked: two things seen in that look are as far apart as that look's numbers say."""
    log = small_log()
    feed = log.feed()
    p = next(p for p in feed.perceptions if sum(not s.space for s in p.seen) >= 2)
    a, b = [s for s in p.seen if not s.space][:2]
    agent = TapeAgent(feed, None, Path("."))
    viewer = LookViewer(feed)
    tb = _fake("No notes yet.", viewer.frames)
    answer = run(agent.answer(_question("distance", {"a": a.ident, "b": b.ident, "time": p.time}), tb))
    assert answer == {"metres": pytest.approx(math.dist(a.xyz[:2], b.xyz[:2]))}
    assert tb.calls == 2                                                  # the notes, then the look at that time
    # a thing no look shows is not found, and the agent stops at its budget instead of overrunning it (no answer, not over budget)
    late, gone = feed.perceptions[30], _fake("No notes yet.", viewer.frames)
    assert run(agent.answer(_question("distance", {"a": a.ident, "b": "nothing-by-that-name", "time": late.time}), gone)) is None
    assert gone.calls == MAX_CALLS


def test_the_tape_agent_answers_stood_in_and_identity_from_its_notes():
    """Places first looked in after the time asked, or never, are the ones it had not looked in; kinds count distinct idents, a
    duplicate and its original once."""
    text = ("1. k0 12-14T07:00:00 hall\nFIRST hall\nNEW chair-1 chair movable 1.0 1.0 0.0 s0.1 in=hall\nNEW chair-2 chair movable 2.0 1.0 0.0 s0.1 in=hall\n\n"
            "2. k1 12-14T07:10:00 kitchen\nFIRST kitchen\nNEW chair-2#2 chair movable 2.1 1.0 0.0 s0.1 in=hall\n\n"
            "3. k2 12-14T07:20:00 hall\nSAME chair-2#2 chair-2")
    agent = TapeAgent(small_log().feed(), None, Path("."))
    never = run(agent.answer(_question("stood_in", {"time": "2026-12-14T07:05:00Z", "places": ["attic", "hall", "kitchen"]}), _fake(text)))
    assert never == {"never": ["attic", "kitchen"]}
    assert run(agent.answer(_question("identity", {"kind": "chair"}), _fake(text))) == {"count": 2}


# --- loci and tape play a world, end to end -----------------------------------------------------------------------------------
@pytest.mark.xdist_group("families-small")
def test_both_agents_play_a_small_world_end_to_end_through_real_servers():
    """Each agent answers every question inside the budget; loci holds one `remember` and one file a look, tape holds the notes."""
    folder, played = played_small()
    looks = len(played.log.perceptions)
    assert looks == 45 and {q.family for q in played.questions} == set(FAMILIES)
    keys = {"distance": {"metres"}, "where_then": {"x", "y"}, "changes": {"events"}, "stood_in": {"never"}, "identity": {"count"}}
    for name in ("loci", "tape"):
        outcomes = played.outcomes[name]
        assert [o.question for o in outcomes] == played.questions
        for o in outcomes:
            assert o.calls <= MAX_CALLS and o.status in ("answered", "no_answer", "over_budget")
            assert (o.answer is None) == (o.status != "answered")
            assert o.chars >= o.text_chars > 0                                   # every question read something, and its cost is counted
            if o.answer is not None:
                assert set(o.answer) == keys[o.question.family]
    place = folder / "play" / "loci" / "place"
    assert claim_count(place)[1] == looks and evidence_count(place) == looks      # one remember run and one file a look
    notes = (folder / "play" / "tape" / "place" / "notes.txt").read_text(encoding="utf-8")
    blocks = [b for b in notes.split("\n\n") if b.strip()]
    assert len(blocks) == played.wrote["tape"]["writes"] > 0 and sum(len(b) for b in blocks) == played.wrote["tape"]["chars"]
    assert played.wrote["loci"]["writes"] == looks and played.wrote["loci"]["chars"] > 0 and played.wrote["loci"]["reply_chars"] > 0


@pytest.mark.xdist_group("families-small")
def test_a_look_is_viewable_by_its_label_through_loci():
    """The loci agent's `view` is one look a call, found by the label of the file it kept (`k4`), with its annotations in the legend."""
    async def view() -> tuple[str, int]:
        async with LociAgent.open(small_log().feed(), Path(tempfile.mkdtemp(prefix="loci-families-view-"))) as agent:
            tb = agent.toolbox()
            reply = await tb.call("view", {"look": "k4"})
            return reply.text, tb.calls

    text, calls = run(view())
    assert "k4.json" in text and calls == 1


# --- tolerances, the rule ----------------------------------------------------------------------------------------------------
def _q(family: str, gold, **tol) -> Question:
    return Question(family, "q", "", {}, gold, True, tol)


def test_the_stated_tolerances():
    """distance: the larger of 0.5 m or 20%; where_then: the stated metres; changes, coverage, identity: exact; no answer is wrong."""
    log = SimpleNamespace(name_of={"chair-1#2": "chair-1"})
    d = _q("distance", 10.0, abs=0.5, rel=0.2)
    assert grade(log, d, {"metres": 12.0}) and grade(log, d, {"metres": 8.0}) and not grade(log, d, {"metres": 12.01}) and not grade(log, d, {"metres": 7.99})
    short = _q("distance", 1.0, abs=0.5, rel=0.2)
    assert grade(log, short, {"metres": 1.5}) and not grade(log, short, {"metres": 1.51})
    w = _q("where_then", (3.0, 4.0), m=2.0)
    assert grade(log, w, {"x": 3.0, "y": 6.0}) and not grade(log, w, {"x": 3.0, "y": 6.01})
    c = _q("changes", [("chair-1", "moved"), ("mug", "gone")])
    assert grade(log, c, {"events": [("mug", "gone"), ("chair-1#2", "moved")]})        # a duplicate's ident is the thing it duplicates
    assert not grade(log, c, {"events": [("mug", "gone")]}) and not grade(log, c, {"events": [("mug", "gone"), ("chair-1", "moved"), ("cat", "moved")]})
    assert grade(log, _q("changes", []), {"events": []}) and not grade(log, _q("changes", []), {"events": [("mug", "gone")]})
    assert grade(log, _q("stood_in", ["attic"]), {"never": ["attic"]}) and not grade(log, _q("stood_in", ["attic"]), {"never": []})
    assert grade(log, _q("identity", 3), {"count": 3}) and not grade(log, _q("identity", 3), {"count": 4})
    for family in FAMILIES:
        assert not grade(log, _q(family, 1), None)


def test_diff_beliefs_states_the_net_difference_of_two_snapshots():
    """appeared, gone, moved past the larger of 1 m or three combined doubts, state changed; a fixed thing is only ever in another state."""
    here = Belief((0.0, 0.0), 0.1, "open")
    before = {"mug": here, "chair": here, "door": Belief((0.0, 0.0), 0.1, "open", fixed=True), "cat-toy": here, "pad": Belief((0.0, 0.0), 0.1, "clear")}
    after = {"mug": Belief((2.0, 0.0), 0.1, "open"), "chair": Belief((0.5, 0.0), 0.1, "open"), "door": Belief((5.0, 0.0), 0.1, "closed", fixed=True),
             "box": here, "pad": Belief((0.0, 0.0), 0.1, "occupied", present=False)}
    assert diff_beliefs(before, after) == [("box", "appeared"), ("cat-toy", "gone"), ("door", "state_changed"), ("mug", "moved"), ("pad", "gone")]
    far = diff_beliefs({"x": Belief((0.0, 0.0), 2.0, None)}, {"x": Belief((5.0, 0.0), 2.0, None)})
    assert far == []                                                      # 5 m is less than three combined doubts of 2 m (8.5 m)
    assert diff_beliefs({"wall": Belief((0.0, 0.0), 0.1, None, fixed=True)}, {}) == []        # a fixed thing missing from a look was missed


def test_the_admission_rule_is_08_and_a_gap_of_02_and_equal_within_01():
    """ADMITTED: loci at least 0.8 and the comparator at least 0.2 lower; EQUAL: within 0.1; else neither, and which part failed."""
    def cell(correct: int, answerable: int = 10) -> dict:
        return {"correct": correct, "answerable": answerable}

    assert table.verdict(cell(10), cell(8)) == "ADMITTED"                 # exactly 0.2 lower (in floating point 1.0 - 0.8 is less)
    assert table.verdict(cell(10), cell(9)) == "EQUAL"
    assert table.verdict(cell(9), cell(8)) == "EQUAL"
    assert table.verdict(cell(9), cell(7)) == "ADMITTED"
    assert table.verdict(cell(8), cell(5)) == "ADMITTED"
    assert table.verdict(cell(7), cell(2)) == "neither (loci under 0.8)"
    assert table.verdict(cell(9), cell(3, 4)) == "neither (gap under 0.2)"  # 0.9 against 0.75
    assert table.verdict(cell(0, 0), cell(1)) == "n/a"


# --- cost, intervals, and what the table says -----------------------------------------------------------------------------------
def test_the_cost_of_an_answer_is_the_characters_its_tool_results_returned():
    """A call adds its result's text and its JSON block (compact) to `chars` and its text alone to `text_chars`; the runner keeps both."""
    async def reply(args: dict) -> Result:
        return Result("abcde", {"a": 1, "b": [2, 3]}, None)               # the block {"a":1,"b":[2,3]} is 17 characters

    async def plain(args: dict) -> Result:
        return Result("xyz", None, None)

    tb = Toolbox({"recall": reply, "notes": plain})
    run(tb.call("recall", {}))
    run(tb.call("notes", {}))
    assert (tb.chars, tb.text_chars) == (5 + 17 + 3, 5 + 3)

    class Reader:
        name = "reader"

        def toolbox(self):
            return Toolbox({"notes": plain})

        async def answer(self, q, tb):
            await tb.call("notes", {})
            return {"count": 3}

    log = small_log()
    question = next(q for q in generate(log) if q.family == "identity")
    [outcome] = run(run_questions(Reader(), log, [question]))
    assert (outcome.chars, outcome.text_chars, outcome.calls) == (3, 3, 1)


def test_the_interval_resamples_the_world_seeds_not_the_questions():
    """Two world-seeds of four questions: loci right and tape wrong in one, both right in the other. Pooled, loci is 4 of 8 ahead; drawing
    two world-seeds with replacement gives 1.0, 0.5 or 0.0 (a quarter, a half, a quarter), so the interval is [0.0, 1.0], where drawing
    the eight questions one by one would give a narrow one."""
    def rows(agent: str, correct_in_house: bool) -> list[dict]:
        return [{"agent": agent, "world": world, "seed": 1, "qid": f"q{i}", "answerable": True, "correct": correct_in_house or world == "roads"}
                for world in ("house", "roads") for i in range(4)]

    point, low, high = table.cluster_gap({"loci": rows("loci", True), "tape": rows("tape", False)}, "tape")
    assert (point, low, high) == (0.5, 0.0, 1.0)


def test_a_family_sentence_names_the_tape_agents_it_is_admitted_or_equal_against():
    """The sentence a family earns: admitted, equal and neither, each against the agents by name; a tie by construction is said so."""
    said = table.sentence("distance", {"tape": "ADMITTED", "tape-daily": "EQUAL", "tape-file": "EQUAL"})
    assert said == "distance: admitted against the per-pass-digest tape; equal against the daily-digest tape, whole notes"
    assert table.sentence("changes", {"tape": "neither (gap under 0.2)"}) == "changes: neither against the per-pass-digest tape"
    assert table.sentence("identity", {"tape": "EQUAL"}) == "identity: equal against the per-pass-digest tape (a tie by construction)"
    assert (table.sentence("distance", {"tape": "ADMITTED", "tape-daily-3k": "ADMITTED", "tape-file": "EQUAL"})
            == "distance: admitted against the per-pass-digest tape; equal against whole notes [the daily-digest tape through half the window: admitted]")


def test_the_table_reads_the_verdict_against_each_tape_agent_and_says_what_it_cannot():
    """From hand-made rows (two world-seeds; tape misses three of four on the retrieval families, everything else right): the verdict is
    given against each tape agent, the header says loci is an upper bound for 1b live, the two ties are marked, the record is set against
    the window, and `changes` is split by what the truth holds."""
    agents = ("loci", "tape", "tape-daily", "tape-file")
    results = []
    for world in ("house", "roads"):
        rows = [{"agent": agent, "world": world, "seed": 1, "family": family, "qid": f"{family}-{q}", "answerable": True, "calls": 2, "chars": 1500,
                 "text_chars": 500, "status": "answered" if ok else "no_answer", "correct": ok,
                 "gold_kinds": ["gone"] if family == "changes" and q == 0 else []}
                for family in FAMILIES for q in range(4) for agent in agents
                for ok in [agent != "tape" or q == 0 or family in ("stood_in", "identity")]]
        wrote = {a: {"writes": 10, "chars": 6_000 if a == "tape-daily" else 24_000, "reply_chars": 100, "looks": 90} for a in agents}
        results.append({"world": world, "seed": 1, "rows": rows, "wrote": wrote})
    text, summary = table.report(results, agents)
    assert "upper bound for 1b live" in text and "No tape agent is the comparator" in text
    assert ("distance: admitted against the per-pass-digest tape (record 4.0 windows); "
            "equal against the daily-digest tape (record 1.0 windows), whole notes") in text
    assert ("stood_in: equal against the per-pass-digest tape (record 4.0 windows), the daily-digest tape (record 1.0 windows), "
            "whole notes (a tie by construction)") in text
    assert "no extra cost" in text and "Reading, a question on average" in text
    assert "the per-pass-digest tape 4.0 windows (does not)" in text and "the daily-digest tape 1.0 windows (reads back whole)" in text
    assert summary["changes_split"]["tape"] == {"has a gone": [2, 2], "nothing changed": [0, 6], "other changes": [0, 0]}
    assert summary["pooled"]["distance"]["versus"]["tape"]["verdict"] == "ADMITTED"
