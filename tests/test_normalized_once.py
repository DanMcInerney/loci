"""`Normalized:` notes are said once a session (AFTER-THE-KILL-RULE §10.1). Stage 1's replies repeated one on 92% of them (a benchmark's
header clock names no zone), a few dozen tokens a look for the whole session. A note's *kind* is the rewrite and the field it touched,
not the value or the place in a list; a session is one `Memory` instance (one `loci serve` process). The first reply that needs a kind
of rewrite says it, naming every place in that call; later replies do not; `data.normalized` always lists every rewrite of the call.
What the rewrites are is pinned in test_canonical.py and test_read_as.py; the line's wording in test_remembered.py."""
from __future__ import annotations

import pytest

import loci
from loci import replies
from loci.errors import LociError

ZONELESS = "time '{}' read as UTC (it names no zone)"
FIRST, SECOND = "2026-12-14T09:00:00", "2026-12-14T09:01:00"          # a sensor header's clock: no zone


def normalized_line(reply: loci.Reply) -> str | None:
    """The reply's `Normalized:` line, or None when its text has none."""
    return next((line for line in reply.text.splitlines() if line.startswith("Normalized:")), None)


@pytest.mark.parametrize("note, kind", [
    ("request_id dropped", "request_id dropped"),
    (f"time '{FIRST}' read as UTC (it names no zone)", "time '' read as UTC (it names no zone)"),
    (f"time '{SECOND}' read as UTC (it names no zone)", "time '' read as UTC (it names no zone)"),
    ("as_of '2026-12-14T09:00:00' read as UTC (it names no zone)", "as_of '' read as UTC (it names no zone)"),
    ("looks.since '2026-12-14T09:00:00' read as UTC (it names no zone)", "looks.since '' read as UTC (it names no zone)"),
    ("seen[0].sigma_m moved into seen[0].at", "seen[].sigma_m moved into seen[].at"),
    ("seen[12].sigma_m moved into seen[12].at", "seen[].sigma_m moved into seen[].at"),
    ("seen[3].colour moved into seen[3].attributes", "seen[].colour moved into seen[].attributes"),
    ("seen[3].size moved into seen[3].attributes", "seen[].size moved into seen[].attributes"),
    ("files[0] 'k1' read as 'k1.jpg'", "files[] '' read as ''"),
    ("files[4] \"it's\" read as 'sub/k9.png'", "files[] '' read as ''"),
    ("look 'k12' read as the look of 'k12.jpg'", "look '' read as the look of ''"),
    ("pose.from 'k2' read as the look of 'k2.jpg'", "pose.from '' read as the look of ''"),
    ("seen[0].at.frame dropped (a relative position is in the pose's frame)",
     "seen[].at.frame dropped (a relative position is in the pose's frame)"),
    ("same[1]: already one thing", "same[]: already one thing")])
def test_a_notes_kind_is_the_rewrite_and_the_field_without_its_values_and_places_in_a_list(note, kind):
    assert replies.kind(note) == kind


def test_a_zoneless_time_is_said_once_a_session_and_the_data_still_lists_every_rewrite(memory):
    first = memory.remember({"time": FIRST, "note": "one", "detail": True})
    second = memory.remember({"time": SECOND, "note": "two", "detail": True})
    third = memory.remember({"time": "2026-12-14T09:02:00Z", "note": "three"})
    assert normalized_line(first) == f"Normalized: {ZONELESS.format(FIRST)}."
    assert normalized_line(second) is None and "UTC" not in second.text and "Normalized" not in third.text
    assert first.data["normalized"] == [ZONELESS.format(FIRST)]
    assert second.data["normalized"] == [ZONELESS.format(SECOND)], "the data names the rewrite whether or not the text does"


def test_a_new_session_hears_of_a_kind_again(tmp_path):
    place = tmp_path / "home"
    with loci.open(place) as one:
        assert normalized_line(one.remember({"time": FIRST, "note": "one"}))
        assert normalized_line(one.remember({"time": SECOND, "note": "two"})) is None
    with loci.open(place) as another:
        assert normalized_line(another.remember({"time": FIRST, "note": "three"})) == f"Normalized: {ZONELESS.format(FIRST)}."


def test_a_kind_said_by_one_tool_is_not_said_again_by_another(memory):
    """The session is the agent's whole conversation with loci, not one tool's: `request_id` is dropped by every tool."""
    placed = memory.remember({"request_id": "a", "note": "x", "detail": True})
    assert normalized_line(placed) == "Normalized: request_id dropped."
    for reply in (memory.recall({"request_id": "b", "brief": True}),
                  memory.forget({"request_id": "c", "observation": placed.data["observation"], "reason": "test"})):
        assert normalized_line(reply) is None and reply.data["normalized"] == ["request_id dropped"]


def test_a_kind_is_per_field_so_a_zoneless_as_of_is_a_new_kind_after_a_zoneless_time(memory):
    memory.remember({"time": FIRST, "note": "x"})
    asked = memory.recall({"what": "x", "as_of": SECOND})
    assert normalized_line(asked) == f"Normalized: as_of '{SECOND}' read as UTC (it names no zone)."
    assert normalized_line(memory.recall({"what": "x", "as_of": FIRST})) is None


def test_the_call_that_first_needs_a_kind_names_every_place_in_it_and_a_later_call_names_none(memory):
    thing = {"id": "new", "kind": "mug"}
    first = memory.remember({"note": "x", "seen": [{**thing, "sigma_m": 0.1, "at": {"x": 1, "y": 2}}, {**thing, "sigma_m": 0.2, "at": {"x": 3, "y": 4}}]})
    assert normalized_line(first) == "Normalized: seen[0].sigma_m moved into seen[0].at; seen[1].sigma_m moved into seen[1].at."
    later = memory.remember({"note": "y", "seen": [{**thing, "sigma_m": 0.1, "at": {"x": 5, "y": 6}}], "detail": True})
    assert normalized_line(later) is None and later.data["normalized"] == ["seen[0].sigma_m moved into seen[0].at"]


def test_a_new_kind_in_a_later_call_is_said_beside_a_kind_already_heard(memory):
    memory.remember({"request_id": "a", "note": "x"})
    both = memory.remember({"request_id": "b", "time": FIRST, "note": "y"})
    assert normalized_line(both) == f"Normalized: {ZONELESS.format(FIRST)}.", "request_id was heard; the time is new"


def test_a_call_that_is_refused_says_nothing_so_its_kinds_are_still_to_be_said(memory):
    """A kind counts as said only once a reply carried it: a refused call has no reply."""
    with pytest.raises(LociError):
        memory.remember({"request_id": "a", "time": FIRST, "bogus": 1})
    again = memory.remember({"request_id": "a", "time": FIRST, "note": "x"})
    assert normalized_line(again) == f"Normalized: {ZONELESS.format(FIRST)}; request_id dropped."


def test_a_label_read_as_a_file_name_is_said_once_for_every_look_the_agent_names(tmp_path):
    """The recorded role's agent names looks by label (`k12`): each call's `look` is rewritten to the look's file, and says so once."""
    frames = tmp_path / "frames"
    frames.mkdir()
    for name in ("k0.jpg", "k1.jpg"):
        (frames / name).write_bytes(b"\xff\xd8\xff" + name.encode())
    with loci.open(tmp_path / "home", files=frames, producer="loop") as loop, loci.open(tmp_path / "home", recorded=True) as agent:
        for name in ("k0.jpg", "k1.jpg"):
            loop.remember({"files": [name], "time": "2026-12-14T09:00:00Z", "pose": {"x": 0.0, "y": 0.0, "yaw_deg": 0}})
        first = agent.remember({"look": "k0", "note": "one"})
        second = agent.remember({"look": "k1", "note": "two", "detail": True})
        viewed = agent.view({"look": "k1"})
    assert normalized_line(first) == "Normalized: look 'k0' read as the look of 'k0.jpg'."
    assert normalized_line(second) is None and second.data["normalized"] == ["look 'k1' read as the look of 'k1.jpg'"]
    assert normalized_line(viewed) is None
