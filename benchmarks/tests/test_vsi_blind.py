"""field_scripted_blind: the scripted agent for a pose-free recorded task, against a fake field server in process, a fake loci (benchmarks/tests/
fake_loci.py) in its default role over a files folder, in process and over stdio, and the real tape server in process. A pose-free source keeps
stage 1's agent-written looks (AFTER-THE-KILL-RULE.md §4; field_arms.loci_role `writes`): there is no loop's record, so the agent's server is the
one that holds each keyframe. It needs nothing of the field loop's real session: Blind is given its clients and a tape (the transcript)."""
from __future__ import annotations

import json
import sys
from pathlib import Path
from types import SimpleNamespace

import anyio
import fake_loci
import numpy as np
import pytest
from PIL import Image

from loci.errors import LociError
from loci_bench import field_scripted_blind, frame_log, tape
from loci_bench.errors import BenchError

FRAMES = 6
QUESTIONS = [{"id": "vsi-1", "family": "vsi:object_counting", "kind": "number", "text": "How many?"},
             {"id": "vsi-2", "family": "vsi:obj_appearance_order", "kind": "choice", "text": "Order?", "options": ["A. a, b", "B. b, a"]}]


def result(value: dict | str, error: bool = False) -> SimpleNamespace:
    text = value if isinstance(value, str) else json.dumps(value)
    return SimpleNamespace(content=[SimpleNamespace(type="text", text=text)], is_error=error)


class FakeField:
    """The field server's `step` and `report` over FRAMES keyframes: a loss after each step of LOSSES (delivered as a pause), an end
    ask of the QUESTIONS in chunks of CHUNK, then `end`. It keeps what it was called with."""

    def __init__(self, losses: list[int], chunk: int = 1, never_ends: bool = False):
        self.losses, self.chunk, self.never_ends = list(losses), chunk, never_ends
        self.at, self.paused, self.pending, self.answered, self.calls = 0, False, None, [], []

    def packet(self, status: str = "ok") -> dict:
        return {"status": status, "step": self.at, "time": f"2026-01-01T00:00:{self.at:02d}Z", "t_s": float(self.at),
                "frame": f"step-{self.at:05d}.png", "moved": "followed the recorded route"}

    async def call_tool(self, name: str, arguments: dict) -> SimpleNamespace:
        self.calls.append((name, arguments))
        if name == "report":
            self.answered.append(sorted(arguments["answers"]))
            self.pending = [q for q in self.pending if q["id"] not in arguments["answers"]]
            return result({"status": "ok", "ask": self.ask()} if self.pending else {"status": "ok"})
        if self.pending:
            return result({**self.packet("waiting"), "ask": self.ask()})
        if self.paused:
            self.paused = False
            return result(self.packet())
        if arguments.get("action"):
            if self.never_ends:
                return result(self.packet())
            if self.at == FRAMES - 1:
                if self.pending is None:
                    self.pending = [dict(q) for q in QUESTIONS]
                    return result({**self.packet("waiting"), "ask": self.ask()})
                return result({"status": "end", "step": self.at})
            self.at += 1
        if self.at in self.losses and not self.paused and arguments.get("action"):
            self.paused = True
            return result(self.packet("pause"))
        return result(self.packet())

    def ask(self) -> dict:
        return {"id": f"ask-{len(self.answered)}", "questions": self.pending[:self.chunk]}


class Tape:
    def __init__(self):
        self.calls, self.boundaries = [], 0

    def call(self, server: str, name: str, arguments: dict, text: str, error: bool = False) -> None:
        self.calls.append((server, name, error))

    def boundary(self) -> None:
        self.boundaries += 1


class InProcess:
    """The fake loci as an mcp client: `call_tool` with its text and, with `detail`, its JSON; a refusal is an error result."""

    def __init__(self, fake: fake_loci.Fake):
        self.fake = fake

    async def call_tool(self, name: str, arguments: dict) -> SimpleNamespace:
        try:
            text, data = self.fake.call(name, arguments)
        except LociError as error:
            return SimpleNamespace(content=[SimpleNamespace(type="text", text=json.dumps(error.as_dict()))], is_error=True)
        return SimpleNamespace(content=[SimpleNamespace(type="text", text=t) for t in [text, *([json.dumps(data)] if data else [])]], is_error=False)


def told(tmp_path: Path) -> list[dict]:
    """What the fake loci's server was called with, in order, refused or not."""
    return [json.loads(line) for line in (tmp_path / "place" / "calls.jsonl").read_text(encoding="utf-8").splitlines()]


class TapeClient:
    """The real tape server's tools as an mcp client: `call_tool` with its text and its image blocks."""

    def __init__(self, memory: tape.Tape):
        self.memory = memory

    async def call_tool(self, name: str, arguments: dict) -> SimpleNamespace:
        try:
            text, images = self.memory.call(name, arguments)
        except BenchError as error:
            return SimpleNamespace(content=[SimpleNamespace(type="text", text=json.dumps(error.as_dict()))], is_error=True)
        return SimpleNamespace(content=[SimpleNamespace(type="text", text=text), *(SimpleNamespace(type="image", data=d, mime_type=m) for d, m in images)],
                               is_error=False)


def frames_folder(tmp_path: Path, indexed: bool = False) -> Path:
    """FRAMES small PNGs named as the field packets name them; INDEXED adds the index the field session writes (each frame by its name and
    the packet's time)."""
    folder = tmp_path / "frames"
    folder.mkdir()
    for i in range(FRAMES):
        Image.fromarray(np.full((8, 8, 3), i * 20, np.uint8)).save(folder / f"step-{i:05d}.png")
        if indexed:
            frame_log.record(folder, f"step-{i:05d}.png", f"step-{i:05d}.png", f"2026-01-01T00:00:{i:02d}Z")
    return folder


def play(tmp_path: Path, loci, field: FakeField, losses: list[int] | None = None, notes=None) -> tuple[dict, Tape]:
    transcript = Tape()
    blind = field_scripted_blind.Blind(tmp_path, SimpleNamespace(steps=FRAMES), {"name": "x"}, field, loci, transcript, losses or [], notes)
    return anyio.run(blind.play), transcript


def test_the_blind_answer_depends_only_on_the_questions_kind_and_family():
    choice = field_scripted_blind.blind(QUESTIONS[1])
    assert choice["answer"] == "A. a, b" and choice["unknown"] is False and choice["low"] is None
    number = field_scripted_blind.blind({"kind": "number", "family": "vsi:room_size_estimation"})
    assert (number["answer"], number["low"], number["high"]) == (25.0, 12.5, 50.0)
    assert field_scripted_blind.blind({"kind": "number", "family": "vsi:other"})["answer"] == field_scripted_blind.FALLBACK


def test_the_loci_arm_writes_each_keyframe_once_with_its_frame_and_time_and_no_pose_and_forgets_at_each_loss(tmp_path):
    # Contract (AFTER-THE-KILL-RULE §4): a pose-free source keeps stage 1's agent-written looks, so the blind agent makes one `remember` of each
    # keyframe that holds its frame (`files`), the time its packet gives and a note, and states no pose; it reads nothing back. Regression
    # caught: an agent that writes a keyframe twice (a pause's twin counted again), one that states a pose it was never given, one that
    # annotates a look nobody recorded (there is no loop's record in this role).
    done, tape = play(tmp_path, InProcess(fake_loci.Fake(tmp_path / "place", frames_folder(tmp_path))), FakeField(losses=[1, 3]))
    assert done == {"steps": FRAMES, "calls": len(tape.calls), "forgets": 2, "completed": True} and tape.boundaries == 2
    assert [c["arguments"] for c in told(tmp_path)] == [
        {"time": f"2026-01-01T00:00:{i:02d}Z", "note": f"keyframe {i}", "files": [f"step-{i:05d}.png"]} for i in range(FRAMES)]
    assert not any(c["refused"] for c in told(tmp_path))
    assert [(s, n) for s, n, _ in tape.calls if s == "loci"] == [("loci", "remember")] * FRAMES


def test_the_none_arm_writes_nothing_and_answers_every_row_once_in_chunks(tmp_path):
    field = FakeField(losses=[2], chunk=1)
    done, tape = play(tmp_path, None, field, losses=[2])
    assert done["steps"] == FRAMES and done["completed"] and done["forgets"] == 1
    assert {server for server, _, _ in tape.calls} == {"field"}
    assert field.answered == [["vsi-1"], ["vsi-2"]]                                                 # each row once, a chunk at a time
    assert not any(name == "step" and arguments.get("record") for name, arguments in field.calls)


def test_a_loss_the_server_did_not_pause_for_is_still_forgotten(tmp_path):
    done, tape = play(tmp_path, None, FakeField(losses=[]), losses=[2, 4])
    assert done["forgets"] == 2 and tape.boundaries == 2


def test_the_real_mcp_client_carries_the_blind_agents_calls_to_a_loci_server_over_stdio(tmp_path):
    """The loci arm as field_scripted runs it: Blind plays through a stdio `mcp.Client` on a server process (the fake loci in its default role
    over the frames folder), and every keyframe's write reaches it accepted: the server's own journal, not the agent's, counts them."""
    from mcp import Client, StdioServerParameters

    folder = frames_folder(tmp_path)
    params = StdioServerParameters(command=sys.executable, args=fake_loci.argv(tmp_path / "place", folder)[1:])

    async def main() -> dict:
        async with Client(params) as client:
            blind = field_scripted_blind.Blind(tmp_path, SimpleNamespace(steps=FRAMES), {"name": "x"}, FakeField(losses=[3]), client, Tape(), [])
            return await blind.play()

    assert anyio.run(main)["completed"]
    assert [c["arguments"]["files"] for c in told(tmp_path)] == [[f"step-{i:05d}.png"] for i in range(FRAMES)] and not any(c["refused"] for c in told(tmp_path))


def test_a_loci_refusal_stops_the_run_with_what_it_refused(tmp_path):
    # Contract: a keyframe loci will not keep is a hole in the memory: the scripted run ends with that refusal named instead of going on. Here
    # the server has no files folder, so the write of the frame is refused. Regression caught: an agent that swallows the refusal.
    with pytest.raises(BenchError) as raised:
        play(tmp_path, InProcess(fake_loci.Fake(tmp_path / "place", None)), FakeField(losses=[]))
    assert raised.value.code == "scripted_loci_refused" and raised.value.where == "remember" and "no_files_folder" in raised.value.message


def test_the_tape_arm_notes_each_keyframe_and_after_each_loss_reads_its_notes_and_looks_at_the_latest_frame(tmp_path):
    """The tape arm of the pose-free player: a note a keyframe, and a loss is followed by the notes read back and `frames`, whose reply
    holds an image (the real tape server over the frames the session indexed). It calls no loci tool."""
    memory = tape.Tape(tmp_path / "place", frames_folder(tmp_path, indexed=True))
    done, transcript = play(tmp_path, None, FakeField(losses=[1, 3]), notes=TapeClient(memory))
    assert done == {"steps": FRAMES, "calls": len(transcript.calls), "forgets": 2, "completed": True} and transcript.boundaries == 2
    calls = [(s, n) for s, n, _ in transcript.calls if s != "field"]
    assert calls.count(("tape", "frames")) == 2 and calls.count(("tape", "notes")) == FRAMES + 2 and {s for s, _ in calls} == {"tape"}
    assert memory.call("notes", {})[0].splitlines()[0] == "1. keyframe 0 at 2026-01-01T00:00:00Z: frame step-00000.png"
    assert (tmp_path / "place" / "notes.txt").read_text(encoding="utf-8").count("\n\n") == FRAMES


def test_a_tape_that_shows_no_frame_after_a_loss_stops_the_run(tmp_path):
    """The plumbing check is real: a frames folder the tape server cannot read (no index, as when two servers were given two folders)
    is the run's failure, not a quiet empty answer."""
    memory = tape.Tape(tmp_path / "place", frames_folder(tmp_path))
    with pytest.raises(BenchError) as raised:
        play(tmp_path, None, FakeField(losses=[1]), notes=TapeClient(memory))
    assert raised.value.code == "scripted_tape_no_frame" and raised.value.where == "frames"


def test_a_mission_that_never_ends_is_a_runaway(tmp_path):
    with pytest.raises(BenchError) as raised:
        play(tmp_path, None, FakeField(losses=[], never_ends=True))
    assert raised.value.code == "scripted_runaway"
