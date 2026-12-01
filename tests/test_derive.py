"""Derive (BUILD-PLAN §1.4, §2): the Beliefs interface lane A1 relies on, the cut for `as_of`, order independence, and speed."""
from __future__ import annotations

import json
import random
import time

import pytest
from beliefs_kit import DAY, HOUR, MINUTE, T0, World, ask, beliefs, detail, synthetic_world

from loci import contract, derive, identities, questions
from loci.errors import LociError

MUG, DOOR, KITCHEN = "mug-1a2b", "door-3f2a", "kitchen-4c1d"


def small_world() -> World:
    world = World()
    world.name(KITCHEN, "kitchen")
    world.run(T0, pose={"x": 0, "y": 0, "yaw_deg": 0}, region=KITCHEN, note="start",
              seen=[{"id": MUG, "kind": "mug", "at": {"ahead_m": 2, "sigma_m": 0.2}, "in": KITCHEN},
                    {"id": DOOR, "kind": "door", "dynamics": "fixed", "state": "closed", "at": {"x": 5, "y": 0, "sigma_m": 0.1}}])
    world.run(T0 + HOUR, region=KITCHEN, seen=[{"id": DOOR, "state": "open"}], not_seen=[{"id": MUG}])
    return world


def test_the_stubs_are_gone():
    assert not getattr(derive, "STUB", False) and not getattr(questions, "STUB", False)


def test_beliefs_resolve_group_and_handles_behave_as_lane_a1_relies_on():
    b = beliefs(small_world(), T0 + 2 * HOUR)
    assert b.handles == frozenset({MUG, DOOR, KITCHEN})
    assert (b.resolve("MUG-1A2B"), b.resolve("Kitchen"), b.resolve("nothing")) == (MUG, KITCHEN, None)
    assert b.group(MUG) == frozenset({MUG}) and b.group("unknown-ffff") == frozenset({"unknown-ffff"})
    assert identities.normalise("  Kitchen   Area ") == "kitchen area" and b.names == {"kitchen": KITCHEN}


def test_memo_makes_a_value_once_per_beliefs_and_a_later_now_keeps_its_own():
    b = beliefs(small_world(), T0 + HOUR)
    made = []

    def make():
        made.append(1)
        return {"seen": len(made)}
    first = b.memo("k", make)
    assert b.memo("k", make) is first and made == [1], "the second ask finds it"
    assert b.memo("other", dict) == {} and b.memo("k", make) is first
    assert b.at(T0 + DAY).memo("k", make) == {"seen": 2} and made == [1, 1], "time-dependent values are not shared across `at`"


def test_at_re_evaluates_the_same_beliefs_at_a_later_now_without_deriving_again():
    """Equal to a fresh derive at the later time, and cheap: the derived core is shared."""
    world = small_world()
    b = beliefs(world, T0 + HOUR)
    later = b.at(T0 + 3 * DAY)
    assert later.core is b.core and later.now == T0 + 3 * DAY and b.now == T0 + HOUR
    fresh = beliefs(world, T0 + 3 * DAY)
    for question in ({"brief": True}, {"id": MUG}, {"id": DOOR}, {"stale": "1h"}, {"coverage": True}, {"what": "mug"}):
        assert questions.answer(later, question) == questions.answer(fresh, question), question
    assert ask(b, id=MUG)[1] != ask(later, id=MUG)[1]               # the original is unchanged


def test_claims_in_any_order_give_the_same_beliefs():
    """`Memory` appends a run's claims to its list as they are written, so a run timed in the past arrives late."""
    world = small_world()
    shuffled = world.without(lambda claim: False)
    random.Random(3).shuffle(shuffled.claims)
    for question in ({"brief": True}, {"id": MUG}, {"id": DOOR}, {"coverage": True}):
        assert questions.answer(beliefs(shuffled, T0 + 2 * HOUR), question) == questions.answer(beliefs(world, T0 + 2 * HOUR), question)


def test_without_a_cut_every_claim_counts_even_one_after_now():
    """cut=False is the default now of `Memory`, which is never before the latest claim; derive does not drop claims."""
    world = small_world()
    assert ask(beliefs(world, T0 - HOUR), id=DOOR)[1]["items"][0]["state"]["value"] == "open"
    assert ask(beliefs(world, T0 - HOUR, cut=True), brief=True)[1]["memory"]["things"] == 0


def test_a_cut_at_a_time_before_a_claim_leaves_it_out():
    b = beliefs(small_world(), T0 + 30 * MINUTE, cut=True)
    assert detail(b, DOOR)["state"]["value"] == "closed" and detail(b, MUG)["p_present"] > 0.9


def test_every_recall_form_answers_in_json_without_infinity_or_nan_within_the_text_bound():
    b = beliefs(synthetic_world(), T0 + 150 * 300 + 7 * DAY)
    handle = sorted(b.handles)[1]
    for question in ({}, {"brief": True}, {"id": handle}, {"what": "door", "limit": 50}, {"in": "room 3", "limit": 50}, {"near": {"x": 10, "y": 10}, "radius_m": 50, "limit": 50},
                    {"changes_since": T0, "limit": 50}, {"stale": "1h", "limit": 50}, {"coverage": True, "limit": 50}, {"self": True, "limit": 50},
                    {"route": {"from": "room 1", "to": "room 5"}}):
        text, data = questions.answer(b, question)
        json.dumps(data, allow_nan=False)
        assert 0 < len(text) <= contract.TEXT_MAX and data["form"], question


def test_derive_over_a_world_sized_record_is_fast():
    """One derive over 10 000 claims in the shape of a world run (about 160 observations of about 65 claims, 60 things, 10 spaces).
    The target is 100 ms; the assertion is 0.5 s so that a loaded machine does not flake while a blow-up still fails."""
    world = synthetic_world()
    assert 9_000 < len(world.claims) < 11_500
    best = min(_timed(lambda: derive.derive(world.claims, T0 + 160 * 300)) for _ in range(3))
    assert best < 0.5, f"{best * 1000:.0f} ms"


def _timed(call) -> float:
    start = time.perf_counter()
    call()
    return time.perf_counter() - start


def test_asking_at_a_world_sized_record_after_deriving_is_fast_too():
    b = beliefs(synthetic_world(), T0 + 160 * 300)
    start = time.perf_counter()
    for question in ({"brief": True}, {"what": "mug"}, {"stale": "1h"}, {"coverage": True}):
        questions.answer(b.at(b.now + 1), question)
    assert time.perf_counter() - start < 0.5


@pytest.mark.parametrize("bad", [{"id": MUG, "what": "mug"}, {"coverage": True, "what": "mug"}])
def test_a_refused_question_changes_nothing(bad):
    b = beliefs(small_world(), T0 + HOUR)
    before = questions.answer(b, {"brief": True})
    with pytest.raises(LociError):
        questions.answer(b, bad)
    assert questions.answer(b, {"brief": True}) == before
