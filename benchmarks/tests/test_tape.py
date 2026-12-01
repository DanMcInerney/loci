"""The `tape` arm's memory (loci_bench/tape.py): frames on disk plus notes, the baseline loci has to beat. Its tools are checked through the
class that answers them; one test starts the real server over stdio, as an agent's host would, to see what a host sees: the tools, the
instructions and the images byte for byte."""
from __future__ import annotations

import sys
from pathlib import Path

import anyio
import pytest

from loci_bench import frame_log, tape
from loci_bench.errors import BenchError

T0 = "2026-12-14T09:40:00.0"


def kept(folder: Path, count: int, *, step_s: float = 2.0) -> dict[str, bytes]:
    """COUNT frames served as a SpatiotemporalBench header names them (k0 at 09:40:00, then every STEP_S seconds): the folder, its index
    and each frame's bytes by label."""
    folder.mkdir(parents=True, exist_ok=True)
    out = {}
    for k in range(count):
        data = bytes([k % 250, 7]) * 30
        (folder / f"k{k}.jpg").write_bytes(data)
        seconds = k * step_s
        frame_log.record(folder, f"k{k}", f"k{k}.jpg", f"2026-12-14T09:{40 + int(seconds) // 60:02d}:{int(seconds) % 60:02d}.{int(seconds * 10) % 10}")
        out[f"k{k}"] = data
    return out


@pytest.fixture
def served(tmp_path):
    frames = tmp_path / "frames"
    return tape.Tape(tmp_path / "place", frames), kept(frames, 8)


def test_a_label_returns_that_frame_as_stored_with_its_label_and_time(served):
    # Contract: `frames label` shows the frames asked, in the order asked, each image byte for byte as served, and the text names each
    # frame's label and time. Regression caught: images re-encoded or in a different order, or a text that does not say which is which.
    memory, frames = served
    text, images = memory.call("frames", {"label": ["k5", "k2"]})
    assert [data for data, _ in images] == [frames["k5"], frames["k2"]] and {kind for _, kind in images} == {"image/jpeg"}
    assert text.index("k5 at 2026-12-14T09:40:10.0") < text.index("k2 at 2026-12-14T09:40:04.0")


def test_a_label_may_be_a_file_name_or_a_bare_string(served):
    memory, frames = served
    for label in ("k3.jpg", "K3", ["k3.jpg"]):
        assert [d for d, _ in memory.call("frames", {"label": label})[1]] == [frames["k3"]]


def test_at_most_two_images_a_call_whatever_is_asked(served):
    memory, _ = served
    with pytest.raises(BenchError) as error:
        memory.call("frames", {"label": ["k0", "k1", "k2"]})
    assert error.value.code == "invalid_field" and error.value.where == "label"
    assert len(memory.call("frames", {"since": T0})[1]) == tape.VIEW_IMAGES == 2
    assert len(memory.call("frames", {})[1]) == 2


def test_an_unknown_label_is_refused_with_the_newest_labels_that_exist(served):
    # Contract: errors teach (the project's error shape): an unknown label names where, and what is allowed is the newest frames' labels.
    memory, _ = served
    with pytest.raises(BenchError) as error:
        memory.call("frames", {"label": ["k99"]})
    e = error.value
    assert e.code == "unknown_frame" and e.where == "label[0]" and e.allowed == ["k3", "k4", "k5", "k6", "k7"]


@pytest.mark.parametrize("arguments", [{"label": ["k5", "k2"]}, {"label": "K3"}, {"since": "2026-12-14T09:40:04.0", "until": "2026-12-14T09:40:10.0"},
                                       {"since": T0}, {}, {"since": "2027-01-01T00:00:00Z"}])
def test_the_labels_a_reply_names_as_shown_are_the_frames_whose_images_it_returned(served, arguments):
    # Contract: a reader of a journal (which keeps a reply's text and not its images) recovers which frames a `frames` call showed. The
    # no-argument reply also names the first and last frame kept, and a range reply every frame in it; neither is shown. Regression caught:
    # a reader that counts those, which would credit a second look at frames that were never put in front of the model.
    memory, frames = served
    text, images = memory.call("frames", arguments)
    by_bytes = {data: label for label, data in frames.items()}
    assert tape.shown_labels(text) == [by_bytes[data] for data, _ in images], text


def test_a_frame_that_is_not_shown_is_not_a_shown_label(tmp_path):
    frames = tmp_path / "frames"
    frames.mkdir()
    (frames / "depth.bin").write_bytes(b"\0" * 12)
    frame_log.record(frames, "depth0", "depth.bin", T0)
    text, _ = tape.Tape(tmp_path / "place", frames).call("frames", {"label": "depth0"})
    assert tape.shown_labels(text) == []


def test_a_label_is_matched_against_the_frames_served_and_never_read_as_a_path(served, tmp_path):
    # Contract: tape reads nothing outside the frames the feed indexed (the benchmark's rule that a memory server reads only what it has been
    # served). Regression caught: a lookup that joined the label to the folder, which would read a held-out file by `../..`.
    memory, _ = served
    (tmp_path / "secret.txt").write_text("held-out truth")
    for label in ("../secret.txt", str(tmp_path / "secret.txt"), "..", "k0.jpg/../../secret.txt"):
        with pytest.raises(BenchError) as error:
            memory.call("frames", {"label": [label]})
        assert error.value.code == "unknown_frame", label


def test_a_time_range_lists_the_frames_in_it_and_shows_the_first_two(served):
    # Contract: since and until are inclusive; the text lists every frame in the range in time order and the images are the first two.
    memory, frames = served
    text, images = memory.call("frames", {"since": "2026-12-14T09:40:04.0", "until": "2026-12-14T09:40:10.0"})
    assert [data for data, _ in images] == [frames["k2"], frames["k3"]]
    assert text.startswith("4 frames in that range:") and [line.split()[1] for line in text.splitlines()[1:5]] == ["k2", "k3", "k4", "k5"]
    assert "Ask by label for the others" in text
    only, one = memory.call("frames", {"until": "2026-12-14T09:40:00.0"})
    assert [data for data, _ in one] == [frames["k0"]] and "Ask by label" not in only


def test_times_with_and_without_a_zone_are_compared_as_utc(served):
    # Regression caught: a naive header clock compared against an agent's "Z" time as local time, hiding the frame the agent asked for.
    memory, frames = served
    _, images = memory.call("frames", {"since": "2026-12-14T09:40:06.0Z", "until": "2026-12-14T09:40:06.0+00:00"})
    assert [data for data, _ in images] == [frames["k3"]]
    with pytest.raises(BenchError) as error:
        memory.call("frames", {"since": "yesterday"})
    assert error.value.code == "invalid_time" and error.value.where == "since" and error.value.allowed


def test_an_empty_range_says_what_the_frames_do_span(served):
    memory, _ = served
    text, images = memory.call("frames", {"since": "2027-01-01T00:00:00Z"})
    assert not images and "No frames in that range" in text and "from 2026-12-14T09:40:00.0 to 2026-12-14T09:40:14.0" in text


def test_a_long_range_lists_only_the_cap_and_says_how_many_more(tmp_path):
    memory = tape.Tape(tmp_path / "place", tmp_path / "frames")
    kept(tmp_path / "frames", tape.LISTED + 10, step_s=0.5)
    text, _ = memory.call("frames", {"since": T0})
    assert text.count("\n- ") == tape.LISTED and "(+10 more" in text


def test_with_no_arguments_it_shows_the_latest_two_and_counts_what_is_kept(served):
    memory, frames = served
    text, images = memory.call("frames", {})
    assert [data for data, _ in images] == [frames["k6"], frames["k7"]]
    assert text.startswith("8 frames kept, k0 at 2026-12-14T09:40:00.0 to k7 at 2026-12-14T09:40:14.0")


def test_no_frames_yet_is_a_plain_answer_not_an_error(tmp_path):
    memory = tape.Tape(tmp_path / "place", tmp_path / "frames-not-made-yet")
    assert memory.call("frames", {}) == ("No frames have been delivered yet.", [])


def test_a_frame_is_listed_only_when_its_line_and_its_file_are_both_there(tmp_path):
    # Contract: the folder is the frames served: a stray file with no index line, or a line whose file is gone, is no frame.
    frames = tmp_path / "frames"
    kept(frames, 2)
    (frames / "stray.jpg").write_bytes(b"not served")
    frame_log.record(frames, "k9", "k9.jpg", "2026-12-14T09:41:00.0")            # its file was never copied
    text, _ = tape.Tape(tmp_path / "place", frames).call("frames", {})
    assert "2 frames kept" in text and "stray" not in text and "k9" not in text


def test_a_file_a_host_cannot_show_is_named_with_its_type_and_size(tmp_path):
    frames = tmp_path / "frames"
    frames.mkdir()
    (frames / "depth.bin").write_bytes(b"\0" * 12)
    frame_log.record(frames, "depth0", "depth.bin", T0)
    text, images = tape.Tape(tmp_path / "place", frames).call("frames", {"label": "depth0"})
    assert images == [] and "depth0 at" in text and "not an image a host can show, 12 bytes" in text


def test_notes_append_and_read_back_newest_last_and_survive_a_new_server(tmp_path):
    # Contract: a note is kept in the place, not in the process: a server started again (the agent's next session) reads the same notes.
    memory = tape.Tape(tmp_path / "place", tmp_path / "frames")
    assert memory.call("notes", {}) == ("No notes yet.", [])
    assert memory.call("notes", {"text": "the door at k3 is open"})[0] == "Noted (note 1)."
    assert memory.call("notes", {"text": "plan:\n\n\nreturn to the door"})[0] == "Noted (note 2)."
    again = tape.Tape(tmp_path / "place", tmp_path / "frames")
    assert again.call("notes", {})[0] == "1. the door at k3 is open\n\n2. plan:\nreturn to the door"


def test_a_read_returns_the_newest_notes_that_fit_and_counts_the_ones_it_cut(tmp_path):
    memory = tape.Tape(tmp_path / "place", tmp_path / "frames")
    for n in range(1, 9):
        memory.call("notes", {"text": f"note number {n} " + "x" * 1_200})
    text, _ = memory.call("notes", {})
    assert len(text) <= tape.NOTES_READ + 100
    assert text.startswith("(4 older notes not shown)") and text.index("5. note number 5") < text.index("8. note number 8")
    assert "4. note number 4" not in text


def test_a_note_is_bounded_and_not_empty(tmp_path):
    memory = tape.Tape(tmp_path / "place", tmp_path / "frames")
    with pytest.raises(BenchError) as error:
        memory.call("notes", {"text": "x" * (tape.NOTE_MAX + 1)})
    assert error.value.code == "too_long" and error.value.where == "text"
    for empty in ("", "  \n "):
        with pytest.raises(BenchError) as refused:
            memory.call("notes", {"text": empty})
        assert refused.value.code == "invalid_field"
    assert memory.call("notes", {})[0] == "No notes yet."


def test_an_unknown_tool_or_field_is_refused_with_what_is_allowed(tmp_path):
    memory = tape.Tape(tmp_path / "place", tmp_path / "frames")
    for name, arguments, allowed in (("remember", {}, ["frames", "notes"]), ("frames", {"near": "k1"}, ["label", "since", "until"]),
                                     ("notes", {"note": "x"}, ["text"])):
        with pytest.raises(BenchError) as error:
            memory.call(name, arguments)
        assert error.value.allowed == allowed


def test_the_instructions_fit_a_host_carry_both_triggers_early_and_name_no_benchmark():
    # Contract (LEDGER-AND-MENTAL-MAP §7): general instructions of loci's own budget, with loci's two triggers in the first 512
    # characters: write a note when something matters for later; after a summary or before answering out of view, read notes and look at
    # frames first. Regression caught: a text that names a benchmark, a question or an arm, or that buries the triggers.
    text = tape.INSTRUCTIONS
    assert len(text) <= 2_048 and all(len(description) <= 2_048 for _, description, _ in tape.TOOLS)
    first = text[:512].lower()
    assert "when something matters for later" in first and "notes" in first
    assert "begins with a summary" in first and "out of view" in first and "frames" in first
    for word in ("loci", "benchmark", "spatiotemporal", "vsi", "question", "task", "baseline", "arm"):
        assert word not in text.lower() and not any(word in description.lower() for _, description, _ in tape.TOOLS), word


def test_a_host_sees_two_always_loaded_tools_the_instructions_and_the_images_byte_for_byte(tmp_path):
    # Contract: over stdio the server lists exactly frames and notes, each flagged as loci's tools are (no host defers one arm's tools and
    # not the other's), serves INSTRUCTIONS, returns each image as an image block of the stored bytes, and an error as is_error text.
    from mcp import Client, StdioServerParameters

    frames, place = tmp_path / "frames", tmp_path / "place"
    stored = kept(frames, 3)
    params = StdioServerParameters(command=sys.executable, args=["-m", "loci_bench.tape", "serve", str(place), "--frames", str(frames)])

    async def session():
        async with Client(params) as client:
            listed = await client.list_tools()
            shown = await client.call_tool("frames", {"label": ["k1", "k2"]})
            noted = await client.call_tool("notes", {"text": "seen at k1"})
            refused = await client.call_tool("frames", {"label": ["k99"]})
            return client.instructions, listed.tools, shown, noted, refused

    instructions, listed, shown, noted, refused = anyio.run(session)
    assert instructions == tape.INSTRUCTIONS and [t.name for t in listed] == ["frames", "notes"]
    assert all(t.meta == {"anthropic/alwaysLoad": True} for t in listed)
    text, *blocks = shown.content
    assert text.type == "text" and [b.type for b in blocks] == ["image", "image"] and not shown.is_error
    import base64
    assert [base64.b64decode(b.data) for b in blocks] == [stored["k1"], stored["k2"]] and {b.mime_type for b in blocks} == {"image/jpeg"}
    assert noted.content[0].text == "Noted (note 1)." and (place / "notes.txt").read_text(encoding="utf-8") == "seen at k1\n\n"
    assert refused.is_error and '"error":"unknown_frame"' in refused.content[0].text
