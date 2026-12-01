"""The record's world clock (worldtime.py), through `Memory`: what time it is in the world a record describes comes only from looks the
agent gave a time to. A setup, a retraction and a time loci stamped itself never move it, a call with no `time` takes it, and the
explorer's default `as_of` follows the same rule. Times are worked from the stated ones, never read back from the code."""
from __future__ import annotations

import time

import pytest

from loci import explore_data, stamps

PAST = 1_767_600_000.0                       # 5 January 2026, before today in every run of this suite
SETUP = {"sensors": {"front": {"hfov_deg": 90}}}
MUG = {"id": "new", "kind": "mug", "at": {"x": 1, "y": 2, "sigma_m": 0.1}}
NEAR = 120.0                                  # seconds: the real time a test takes between two calls


def world_time(reply) -> float:
    return stamps.seconds(stamps.parse(reply.data["time"], "time"))


def test_a_setup_only_call_and_a_call_with_no_time_leave_now_and_presence_where_the_stated_times_put_them(memory):
    """Regression (review B1): in a record dated before today one setup-only call, or one remember with no time, put `now` months
    ahead and every thing decayed ("Present: 0.00; last seen 99 d ago")."""
    mug = memory.remember({"time": PAST, "seen": [MUG]}).data["handles"][0]
    memory.remember({"setup": SETUP})
    item = memory.recall({"id": mug}).data["items"][0]
    assert abs(memory.beliefs().now - PAST) < NEAR and item["age_s"] < NEAR and item["p_present"] > 0.9
    stamped = memory.remember({"note": "no time given"})
    assert abs(world_time(stamped) - PAST) < NEAR and stamped.text.splitlines()[0].endswith(f"Time stamped {stamped.data['time']}.")
    item = memory.recall({"id": mug}).data["items"][0]
    assert abs(memory.beliefs().now - PAST) < NEAR and item["age_s"] < NEAR and item["p_present"] > 0.9
    assert "Present: 0.00" not in memory.recall({"brief": True}).text


def test_a_time_stamped_by_loci_never_moves_the_latest_world_time_once_a_stated_time_exists(memory):
    assert explore_data.span(memory.beliefs()) is None
    memory.remember({"time": PAST, "note": "stated"})
    memory.remember({"note": "stamped"})                                        # a few seconds after PAST: later, and still not the clock
    memory.remember({"setup": SETUP})
    assert explore_data.span(memory.beliefs()) == (PAST, PAST)
    memory.remember({"time": PAST + 3600, "note": "stated later"})
    assert explore_data.span(memory.beliefs()) == (PAST, PAST + 3600)


def test_a_record_of_stamped_looks_only_has_their_clock_and_an_empty_record_the_wall_clock(memory):
    before = time.time()
    reply = memory.remember({"note": "first of all"})                           # nothing in the record: the wall clock
    assert before - 1 <= world_time(reply) <= time.time() + 1
    stamped = memory.beliefs().looks.all()[0].t
    assert explore_data.span(memory.beliefs()) == (stamped, stamped)
    memory.remember({"setup": SETUP})
    assert explore_data.span(memory.beliefs()) == (stamped, stamped)


def test_a_call_with_no_time_in_a_record_dated_ahead_never_becomes_an_earlier_origin(memory):
    """Regression (review B1): in a record dated after today, a time-less call was stamped with the wall clock, sorted first in world
    time and became the origin of the map."""
    future = time.time() + 400 * 86_400
    first = memory.remember({"time": future, "note": "stated, ahead of the wall clock"}).data["observation"]
    second = memory.remember({"note": "no time given"})
    looks = memory.beliefs().looks.all()
    assert [look.id for look in looks] == [first, second.data["observation"]]
    assert looks[0].origin and not looks[1].origin and looks[1].t >= future and looks[1].stamped and not looks[0].stamped
    assert explore_data.span(memory.beliefs())[1] == pytest.approx(future, abs=1e-3)


def test_the_run_says_the_time_was_stamped_and_a_stated_time_or_a_re_annotation_says_nothing(memory):
    stated = memory.remember({"time": PAST, "note": "stated"}).data["observation"]
    stamped = memory.remember({"note": "no time"}).data["observation"]
    again = memory.remember({"look": stated, "note": "more about the first look"})
    setup = memory.remember({"setup": SETUP})
    runs = memory.ledger.runs()
    assert runs[stated]["params"] == {"tool": "remember"} and runs[stamped]["params"] == {"tool": "remember", "time": "stamped"}
    assert runs[again.data["observation"]]["params"] == {"tool": "remember"}
    assert runs[setup.data["observation"]]["params"] == {"tool": "remember", "time": "stamped"} and "Time stamped" in setup.text
    assert "Time stamped" not in again.text and "Time stamped" not in memory.remember({"time": PAST + 5, "note": "x"}).text
    assert {row["id"]: row["stamped"] for row in memory.ledger.looks()} == {stated: False, stamped: True, **{
        row["id"]: False for row in memory.ledger.looks() if row["id"] not in (stated, stamped)}}
