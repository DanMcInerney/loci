"""What loci reads as another form, said in `Normalized:` (canonical.py, capture.py, looks.py): a time with no zone is UTC (a sensor's
header clock is zone-less), a file or a look named without its extension or by the header's label is the one file with that stem, and
a pose or sensor sent as the JSON text of an object is the object. Each is said, and what has two readings is refused as before."""
from __future__ import annotations

from datetime import UTC, datetime

import pytest

import loci
from loci import stamps

SETUP = {"sensors": {"front": {"hfov_deg": 90}, "rear": {"hfov_deg": 120}}}
HEADER_CLOCK = "2026-12-14T09:41:05.3"                                  # SpatiotemporalBench's header clock: no zone
HEADER_SECONDS = datetime(2026, 12, 14, 9, 41, 5, 300_000, tzinfo=UTC).timestamp()


def refused(call, *args) -> loci.LociError:
    with pytest.raises(loci.LociError) as error:
        call(*args)
    return error.value


@pytest.fixture
def place(tmp_path, files):
    """A place serving the files folder, with a setup naming two sensors."""
    (files / "sub" / "k9.png").write_bytes(b"\x89PNG" + b"nine" * 30)
    opened = loci.open(tmp_path / "home", files=files)
    opened.remember({"setup": SETUP, "time": 1_765_000_000})
    yield opened
    opened.close()


# --- a time with no zone is UTC -----------------------------------------------------------------------------------------------------

def test_a_time_with_no_zone_is_read_as_utc_and_the_reply_says_so(memory):
    reply = memory.remember({"time": HEADER_CLOCK, "note": "from the header"})
    assert memory.beliefs().looks.all()[0].t == HEADER_SECONDS
    assert reply.data["normalized"] == [f"time '{HEADER_CLOCK}' read as UTC (it names no zone)"]
    assert reply.text.splitlines()[1] == f"Normalized: time '{HEADER_CLOCK}' read as UTC (it names no zone)."
    aware = memory.remember({"time": "2026-12-14T09:41:05.3Z", "note": "with its zone"})
    assert "normalized" not in aware.data and memory.beliefs().looks.all()[1].t == HEADER_SECONDS
    assert memory.beliefs().looks.all()[0].t == memory.beliefs().looks.all()[1].t


def test_a_date_alone_is_midnight_utc_and_a_time_no_calendar_holds_is_still_refused(memory):
    memory.remember({"time": "2026-12-14", "note": "a date"})
    assert memory.beliefs().looks.all()[0].t == datetime(2026, 12, 14, tzinfo=UTC).timestamp()
    for bad in ("2026-12-14T25:00:00", "2026-13-01T00:00:00", "yesterday", "0000-01-01T00:00:00"):
        error = refused(memory.remember, {"time": bad, "note": "x"})
        assert (error.code, error.where) == ("invalid_time", "time"), bad


def test_every_time_a_question_takes_is_read_the_same_way_and_each_is_named(memory):
    memory.remember({"time": HEADER_SECONDS, "seen": [{"id": "new", "kind": "mug", "at": {"x": 1, "y": 2, "sigma_m": 0.1}}]})
    asked = {"as_of": "2026-12-14T09:41:10", "changes_since": "2026-12-14T09:00:00", "known_at": "2999-01-01T00:00:00",
             "looks": {"since": "2026-12-14T09:00:00", "until": "2026-12-14T10:00:00"}}
    for key, value in asked.items():
        question = {key: value} if key != "looks" else {"looks": value}
        reply = memory.recall(question)
        names = [key] if key != "looks" else ["looks.since", "looks.until"]
        assert reply.data["normalized"] == [f"{name} {(value[name.split('.')[-1]] if key == 'looks' else value)!r} read as UTC (it names no zone)"
                                            for name in names], key
    same = memory.recall({"as_of": "2026-12-14T09:41:10Z", "what": "mug"})
    zoneless = memory.recall({"as_of": "2026-12-14T09:41:10", "what": "mug"})
    assert zoneless.data["items"] == same.data["items"] and "normalized" not in same.data
    inside = memory.recall({"looks": {"since": "2026-12-14T09:00:00", "until": "2026-12-14T10:00:00"}})
    outside = memory.recall({"looks": {"since": "2026-12-14T10:00:00", "until": "2026-12-14T11:00:00"}})
    assert [look["time"] for look in inside.data["looks"]] == ["2026-12-14T09:41:05Z"] and outside.data["looks"] == []     # read as UTC, not local


def test_stamps_reads_a_zone_less_time_as_utc_for_everything_that_takes_a_time():
    assert stamps.parse(HEADER_CLOCK, "t") == "2026-12-14T09:41:05.300000Z"
    assert stamps.parse(datetime(2026, 12, 14, 9, 41, 5), "t") == "2026-12-14T09:41:05.000000Z"  # noqa: DTZ001  a naive one, on purpose
    assert stamps.zoneless(HEADER_CLOCK) and stamps.zoneless("2026-12-14")
    assert not stamps.zoneless("2026-12-14T09:41:05Z") and not stamps.zoneless("2026-12-14T09:41:05+02:00") and not stamps.zoneless(5)
    assert not stamps.zoneless("yesterday")


# --- a file or a look named without its extension ------------------------------------------------------------------------------------

def test_a_file_named_without_its_extension_is_the_one_file_with_that_stem_and_the_reply_says_so(place):
    reply = place.remember({"files": ["k1", "sub/k9"], "sensor": {"front": ["k1"], "rear": ["sub/k9"]}, "time": 1_765_000_010})
    look = place.beliefs().looks.look(reply.data["observation"])
    assert [(file.name, file.sensor) for file in look.files] == [("k1.jpg", "front"), ("sub/k9.png", "rear")]
    assert reply.data["normalized"] == ["files[0] 'k1' read as 'k1.jpg'", "files[1] 'sub/k9' read as 'sub/k9.png'"]
    assert [file["name"] for file in reply.data["files"]] == ["k1.jpg", "sub/k9.png"]
    label = place.remember({"files": ["k2"], "sensor": "front", "time": 1_765_000_020})              # the header's label, no folder
    assert label.data["normalized"] == ["files[0] 'k2' read as 'k2.jpg'"]
    deeper = place.remember({"files": ["k9"], "sensor": "front", "time": 1_765_000_030})              # the label of a file in a folder
    assert deeper.data["normalized"] == ["files[0] 'k9' read as 'sub/k9.png'"]
    exact = place.remember({"files": ["k1.jpg"], "sensor": "front", "time": 1_765_000_040})
    assert "normalized" not in exact.data


def test_a_name_with_several_files_or_none_is_not_found_and_offers_the_nearest_names_in_the_folder(place, files):
    (files / "k1.png").write_bytes(b"\x89PNG" + b"one" * 30)
    tip = place.ledger.tip()
    error = refused(place.remember, {"files": ["k1"], "sensor": "front"})
    assert (error.code, error.where) == ("not_found", "files[0]") and "several" in error.message and error.allowed == ["k1.jpg", "k1.png"]
    for number in range(8):
        (files / f"frame-{number}.jpg").write_bytes(b"\xff\xd8\xff" + bytes([number]) * 20)
    error = refused(place.remember, {"files": ["frame-9"], "sensor": "front"})
    assert (error.code, error.where) == ("not_found", "files[0]") and 1 < len(error.allowed) <= 5
    assert all((files / name).is_file() for name in error.allowed) and error.allowed[0].startswith("frame-")
    error = refused(place.remember, {"files": ["sub/k8"], "sensor": "front"})                      # a folder that exists: its names
    assert error.code == "not_found" and error.allowed == ["sub/k9.png"]
    assert place.ledger.tip() == tip, "a refused call wrote nothing"
    assert refused(place.remember, {"files": ["../k1"], "sensor": "front"}).code == "outside_files"


def test_a_look_named_without_its_extension_is_the_look_of_the_one_file_with_that_stem(place):
    first = place.remember({"files": ["k1.jpg"], "sensor": "front", "time": 1_765_000_010}).data["observation"]
    place.remember({"files": ["k2.jpg"], "sensor": "front", "time": 1_765_000_020})
    again = place.remember({"look": "k1", "note": "the first one again"})
    assert again.data["look"] == first and again.data["normalized"] == ["look 'k1' read as the look of 'k1.jpg'"]
    posed = place.remember({"time": 1_765_000_030, "files": ["sub/k9.png"], "sensor": "rear", "pose": {"from": "k2", "ahead_m": 1}})
    assert posed.data["normalized"] == ["pose.from 'k2' read as the look of 'k2.jpg'"]
    assert place.beliefs().looks.look(posed.data["observation"]).body is None                         # k2 has no pose: nothing to chain to
    assert place.view({"look": "k1"}).images and place.view({"look": first}).images
    plain = place.remember({"look": "k1.jpg", "note": "by its name"})
    assert plain.data["look"] == first and "normalized" not in plain.data
    error = refused(place.remember, {"look": "k3", "note": "x"})
    assert (error.code, error.where) == ("unknown_look", "look")


def test_a_stem_shared_by_two_names_among_the_looks_names_no_look(place, files):
    (files / "k1.png").write_bytes(b"\x89PNG" + b"one" * 30)
    place.remember({"files": ["k1.jpg"], "sensor": "front", "time": 1_765_000_010})
    place.remember({"files": ["k1.png"], "sensor": "front", "time": 1_765_000_020})
    error = refused(place.remember, {"look": "k1", "note": "which one"})
    assert (error.code, error.where) == ("unknown_look", "look") and len(error.allowed) == 2


# --- a pose or a sensor sent as the text of an object ---------------------------------------------------------------------------------

def test_a_pose_sent_as_the_json_text_of_an_object_is_the_object_and_the_reply_says_so(place):
    reply = place.remember({"time": 1_765_000_010, "note": "x", "pose": '{"x": 1, "y": 2, "yaw_deg": 90, "sigma_m": 0.1}'})
    assert reply.data["normalized"] == ["pose parsed from a JSON string into an object"]
    assert place.beliefs().looks.look(reply.data["observation"]).body.position == (1.0, 2.0, 0.0)
    old = place.remember({"time": 1_765_000_020, "note": "x", "self": '{"x": 2, "y": 2, "heading_deg": 0}'})
    assert old.data["normalized"] == ["self parsed from a JSON string into an object", "self renamed pose",
                                      "pose.heading_deg renamed yaw_deg"]
    same = place.remember({"time": 1_765_000_030, "note": "x", "pose": "same"})
    assert "normalized" not in same.data
    for bad in ("{", "[1, 2]", "nowhere", '{"x": 1}'):
        error = refused(place.remember, {"time": 1_765_000_040, "note": "x", "pose": bad})
        assert error.code in ("invalid_field", "missing_field") and error.where.startswith("pose"), bad


def test_a_sensor_map_sent_as_the_json_text_of_an_object_is_the_object(place):
    reply = place.remember({"files": ["k1.jpg", "k2.jpg"], "sensor": '{"front": ["k1.jpg"], "rear": ["k2.jpg"]}', "time": 1_765_000_010})
    look = place.beliefs().looks.look(reply.data["observation"])
    assert [(file.name, file.sensor) for file in look.files] == [("k1.jpg", "front"), ("k2.jpg", "rear")]
    assert reply.data["normalized"] == ["sensor parsed from a JSON string into an object"]
    named = place.remember({"files": ["k1.jpg"], "sensor": "front", "time": 1_765_000_020})            # a sensor's name is a string, as before
    assert "normalized" not in named.data
