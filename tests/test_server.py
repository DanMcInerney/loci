"""The MCP server: its four tools, replies and `detail`, the image blocks of a `view`, the error JSON, `tool_failed`, and one stdio
smoke through `e2e/loci_stdio.py` (a real `loci serve` process)."""
from __future__ import annotations

import base64
import importlib
import json
import sqlite3
import sys
from pathlib import Path

import anyio
import pytest

import loci
from loci import contract, server
from loci.errors import LociError
from loci.memory import Memory

E2E = Path(__file__).resolve().parents[1] / "e2e"
MUG = {"id": "new", "kind": "mug", "at": {"x": 1, "y": 2}}
FOUR = ["remember", "recall", "view", "forget"]
JPEG, PNG = b"\xff\xd8\xff\xe0" + bytes(range(256)) * 3, b"\x89PNG\r\n\x1a\n" + bytes(range(255, -1, -1))     # not decodable on purpose


def stdio():
    if str(E2E) not in sys.path:
        sys.path.insert(0, str(E2E))
    return importlib.import_module("loci_stdio")


def refused(call, *args) -> LociError:
    with pytest.raises(LociError) as error:
        call(*args)
    return error.value


def in_process(memory: Memory, play):
    """Drive `play(session, client)` against the real server object, in this process (so a test can patch Memory)."""
    from mcp import Client
    loci_stdio = stdio()

    async def main():
        async with Client(server.build_server(memory)) as client:
            session = loci_stdio.Session(client)
            await session._list()
            return await play(session, client)
    return loci_stdio.run(main())


# --- call: the replies, without the SDK -------------------------------------------------------------------------------------------

def test_the_four_tools_are_offered_in_a_fixed_order():
    assert server.offered() == FOUR


def test_a_reply_is_one_text_block_and_detail_adds_one_json_block(memory):
    plain = server.call(memory, "remember", {"seen": [MUG]})
    assert len(plain.texts) == 1 and plain.images == ()
    detailed = server.call(memory, "remember", {"seen": [MUG], "detail": True})
    assert len(detailed.texts) == 2 and detailed.images == ()
    data = json.loads(detailed.texts[1])
    assert data["handles"] and detailed.texts[1] == json.dumps(data, ensure_ascii=False, separators=(",", ":"))      # compact
    assert data["observation"] in detailed.texts[0]
    assert server.call(memory, "recall", {"brief": True, "detail": False}).texts[1:] == []


def test_detail_is_the_servers_and_never_reaches_memory(memory, monkeypatch):
    seen = []
    real = Memory.recall
    monkeypatch.setattr(Memory, "recall", lambda self, arguments=None, /, **kw: seen.append(arguments) or real(self, arguments, **kw))
    server.call(memory, "recall", {"brief": True, "detail": True})
    assert seen == [{"brief": True}]
    error = refused(server.call, memory, "recall", {"detail": "yes"})
    assert (error.code, error.where) == ("invalid_field", "detail")


def test_json_larger_than_the_limit_loses_its_longest_lists_first_and_says_how_many(memory, monkeypatch):
    big = {"form": "x", "now": "2026-12-14T09:40:05Z", "items": [{"id": f"mug-{n:04x}", "text": "word " * 50} for n in range(400)], "more": 0}
    monkeypatch.setattr(Memory, "recall", lambda self, arguments=None, /, **kw: loci.Reply("ok", big))
    blocks = server.call(memory, "recall", {"detail": True}).texts
    data = json.loads(blocks[1])
    assert blocks[0] == "ok" and len(server.dumps(big)) > contract.JSON_MAX >= len(blocks[1])
    assert (data["form"], data["now"], data["more"]) == ("x", "2026-12-14T09:40:05Z", 0)
    assert 0 < len(data["items"]) < 400 and data["trimmed"] == {"items": 400 - len(data["items"])}
    assert [item["id"] for item in data["items"]] == [f"mug-{n:04x}" for n in range(len(data["items"]))]       # the head of a ranking stays
    assert len(server.dumps(big)) > contract.JSON_MAX and "trimmed" not in big, "the reply's own data is not changed"


def test_a_reply_no_list_can_shorten_is_replaced_by_a_cut_note(memory, monkeypatch):
    big = {"form": "x", "items": [], "text": "word " * 6_000}
    monkeypatch.setattr(Memory, "recall", lambda self, arguments=None, /, **kw: loci.Reply("ok", big))
    note = json.loads(server.call(memory, "recall", {"detail": True}).texts[1])
    assert note["cut"] is True and note["chars"] == len(server.dumps(big)) > contract.JSON_MAX
    assert note["hint"] == "narrow with limit, in= or id=" and len(json.dumps(note)) < 200


def test_a_crowded_remember_keeps_its_handles_ids_and_times_within_the_limit(memory, monkeypatch):
    """The cut once replaced a whole oversized reply with a note, so the agent lost the handles it needed to refer to what it had
    just remembered. Lists lose entries, never `handles`, `observation` or `recorded_at`."""
    handles = [f"mug-{n:04x}" for n in range(50)]
    data = {"observation": "r-1m58893f3dz46ght7", "time": "2026-12-14T09:40:05Z", "recorded_at": "2026-10-18T14:05:03.123456Z",
            "handles": handles, "created": [{"handle": f"room-{n:04x}", "name": f"room {n}", "from": "in"} for n in range(5)],
            "changes": [{"time": "2026-12-14T09:40:05Z", "thing": handle, "event": "moved", "observation": "r-1m58893f3dz46ght7",
                         "distance_m": 1.8, "from": "2026-12-14T09:12:00Z"} for handle in handles],
            "hints": [{"hint": "possible_same", "a": a, "b": b, "distance_m": 0.01, "within_m": 0.5, "why": "both of kind mug, never seen together " * 2}
                      for a in handles for b in handles[:5]],
            "conflicts": [{"conflict": "position_outlier", "thing": handle, "time": "2026-12-14T09:40:05Z", "why": "far " * 60, "open": True}
                          for handle in handles]}
    assert len(server.dumps(data)) > contract.JSON_MAX
    monkeypatch.setattr(Memory, "remember", lambda self, arguments=None, /, **kw: loci.Reply("r-1m58893f3dz46ght7", data))
    cut = json.loads(server.call(memory, "remember", {"note": "x", "detail": True}).texts[1])
    assert "cut" not in cut and len(server.dumps(cut)) <= contract.JSON_MAX
    assert cut["handles"] == handles and (cut["observation"], cut["recorded_at"], cut["time"]) == \
        (data["observation"], data["recorded_at"], data["time"])
    assert cut["trimmed"] and set(cut["trimmed"]) <= {"created", "changes", "hints", "conflicts"}
    for name, dropped in cut["trimmed"].items():
        assert len(cut[name]) + dropped == len(data[name]), name


def test_a_cut_keeps_the_latest_of_a_chronological_list_and_trims_inside_a_detail(memory, monkeypatch):
    events = [{"time": f"2026-12-14T09:{n:02d}:00Z", "thing": "mug-1a2b", "event": "moved", "note": "w" * 100} for n in range(60)]
    detail = {"form": "id", "now": "2026-12-14T10:00:00Z", "items": [{"id": "mug-1a2b", "events": events, "segments": events, "claims": events}], "more": 0}
    monkeypatch.setattr(Memory, "recall", lambda self, arguments=None, /, **kw: loci.Reply("ok", detail))
    data = json.loads(server.call(memory, "recall", {"id": "mug-1a2b", "detail": True}).texts[1])
    (item,) = data["items"]
    assert item["id"] == "mug-1a2b" and data["trimmed"] and set(data["trimmed"]) <= {"items[0].events", "items[0].segments", "items[0].claims"}
    assert all(item[key][-1] == events[-1] for key in ("events", "segments", "claims") if item[key])      # the newest entry stays
    assert len(server.dumps(data)) <= contract.JSON_MAX


def test_an_unknown_tool_is_refused_and_attach_is_gone(memory):
    error = refused(server.call, memory, "export", {})
    assert (error.code, error.where, error.allowed) == ("unknown_tool", "tool", FOUR)
    assert refused(server.call, memory, "attach", {"paths": ["a.jpg"]}).code == "unknown_tool"


def test_a_reply_never_holds_infinity_or_nan(memory, monkeypatch):
    monkeypatch.setattr(Memory, "recall", lambda self, arguments=None, /, **kw: loci.Reply("ok", {"x": float("inf")}))
    with pytest.raises(ValueError):
        server.call(memory, "recall", {"detail": True})


# --- the SDK server, in this process ----------------------------------------------------------------------------------------------

def test_the_server_lists_the_same_four_tools_with_or_without_a_files_folder(memory, tmp_path, files):
    """A server never names a tool it would refuse, and offers the same four whether or not it can read files: `view` reads the
    place's own copies, and `remember` says `no_files_folder` when it is given files it cannot read."""
    async def play(session, client):
        return session.tools, session.instructions, client.server_info
    plain_tools, plain_core, info = in_process(memory, play)
    with loci.open(tmp_path / "other", files=files) as attached:
        tools, core, _ = in_process(attached, play)
    assert [tool["name"] for tool in plain_tools] == FOUR == [tool["name"] for tool in tools]
    assert plain_core == core == contract.core() and info.name == "loci" and info.version == loci.__version__
    for tool in tools:
        listed = next(t for t in contract.tools() if t["name"] == tool["name"])
        assert tool["description"] == listed["description"] and len(tool["description"]) <= contract.MAX_DESCRIPTION
        assert tool["input_schema"] == listed["input_schema"] and tool["input_schema"]["properties"]["detail"] == {"type": "boolean"}
        assert tool["meta"] == {"anthropic/alwaysLoad": True}


def test_a_recorded_server_lists_the_recorded_tools_with_near_sent_bare_and_serves_the_recorded_core(recorded_memory):
    """What the agent's host receives from `loci serve --recorded`: the lean texts, `look` required, no recording field, and
    `not_seen[].near` as a bare object."""
    async def play(session, client):
        return session.tools, session.instructions
    tools, core = in_process(recorded_memory, play)
    assert core == contract.core(recorded=True)
    assert [tool["name"] for tool in tools] == FOUR
    listed = {tool["name"]: tool for tool in contract.tools(recorded=True)}
    for tool in tools:
        assert tool["description"] == listed[tool["name"]]["description"] and tool["input_schema"] == listed[tool["name"]]["input_schema"], tool["name"]
        assert tool["meta"] == {"anthropic/alwaysLoad": True}
    remember = next(tool for tool in tools if tool["name"] == "remember")["input_schema"]
    assert remember["required"] == ["look"] and not set(remember["properties"]) & {"files", "sensor", "time", "setup", "mounts", "pose"}
    assert remember["properties"]["not_seen"]["items"]["properties"]["near"] == {"type": "object"}


def test_a_recorded_server_offers_no_detail_on_any_tool_and_still_sends_the_json_block_when_it_is_asked_for(recorded_memory):
    """The agent is not offered `detail` (it repeated the text as JSON and was most of what memory returned); a program that sends it is
    still answered, and a recorded forget is not offered `claim` either."""
    async def play(session, client):
        return session.tools, await session.call("recall", {"brief": True}), await session.call("recall", {"brief": True, "detail": True})
    tools, plain, detailed = in_process(recorded_memory, play)
    assert all("detail" not in tool["input_schema"]["properties"] for tool in tools)
    assert "claim" not in next(tool for tool in tools if tool["name"] == "forget")["input_schema"]["properties"]
    assert plain.error is None and detailed.error is None and plain.data is None and detailed.data["form"] == "brief"


def test_a_recording_field_reaches_the_agent_of_a_recorded_server_as_unknown_field_json_and_the_server_keeps_working(recorded_memory):
    async def play(session, client):
        return [await session.call("remember", {"look": "k0", "files": ["k0.jpg"], "note": "x"}), await session.call("remember", {"note": "x"}),
                await session.call("recall", {"brief": True})]
    recording, unnamed, brief = in_process(recorded_memory, play)
    assert (recording.error["error"], recording.error["where"]) == ("unknown_field", "files")
    assert "annotates looks that the loop records" in recording.error["message"] and "look" in recording.error["allowed"]
    assert set(recording.error) == {"error", "message", "where", "allowed"} and recording.text.startswith("{")
    assert (unnamed.error["error"], unnamed.error["where"]) == ("missing_field", "look")
    assert brief.error is None


def test_a_kind_of_note_is_said_once_in_the_text_a_server_session_sends_and_the_data_still_lists_it(memory):
    """The reply the agent reads, over MCP: the second call's text block has no `Normalized:` line, its `detail` block has the note."""
    async def play(session, client):
        return [await session.call("remember", {"time": "2026-12-14T09:00:00", "note": "one", "detail": True}),
                await session.call("remember", {"time": "2026-12-14T09:01:00", "note": "two", "detail": True})]
    first, second = in_process(memory, play)
    assert first.text.splitlines()[1] == "Normalized: time '2026-12-14T09:00:00' read as UTC (it names no zone)."
    assert "Normalized" not in second.text and second.data["normalized"] == ["time '2026-12-14T09:01:00' read as UTC (it names no zone)"]


def test_the_server_offers_no_resources(memory):
    async def play(session, client):
        return client.server_capabilities
    capabilities = in_process(memory, play)
    assert getattr(capabilities, "resources", None) is None and getattr(capabilities, "tools", None) is not None


def test_an_error_is_a_tool_result_with_the_error_as_json(memory):
    async def play(session, client):
        return [await session.call("remember", {}), await session.call("remember", {"seen": [{"id": "mug-ffff"}]}),
                await session.call("recall", {"limit": 0}), await session.call("bogus", {}), await session.call("attach", {"paths": ["a"]})]
    empty, unknown, bad, bogus, attach = in_process(memory, play)
    assert (empty.error["error"], empty.error["where"]) == ("empty_observation", "observation") and empty.error["allowed"]
    assert (unknown.error["error"], unknown.error["where"]) == ("unknown_thing", "seen[0].id")
    assert (bad.error["error"], bad.error["where"]) == ("invalid_recall", "recall.limit")
    assert bogus.error["error"] == "unknown_tool" and bogus.error["allowed"] == FOUR
    assert attach.error["error"] == "unknown_tool"
    assert all(set(r.error) == {"error", "message", "where", "allowed"} and r.text.startswith("{") for r in (empty, unknown, bad))


def test_any_other_exception_becomes_tool_failed_and_the_server_keeps_working(memory, monkeypatch):
    real = Memory.recall

    def broken(self, arguments=None, /, **kw):
        raise RuntimeError("boom")
    monkeypatch.setattr(Memory, "recall", broken)

    async def play(session, client):
        failed = await session.call("recall", {"brief": True})
        monkeypatch.setattr(Memory, "recall", real)
        return failed, await session.call("recall", {"brief": True})
    failed, fine = in_process(memory, play)
    assert failed.error["error"] == "tool_failed" and failed.error["where"] == "tool recall" and "RuntimeError: boom" in failed.error["message"]
    assert fine.error is None


def test_detail_and_text_through_the_server(memory):
    async def play(session, client):
        return [await session.call("remember", {"seen": [MUG]}), await session.call("remember", {"seen": [MUG], "detail": True})]
    plain, detailed = in_process(memory, play)
    assert plain.data is None and detailed.data["handles"] and detailed.data["observation"].startswith("r-")
    assert detailed.data["observation"] in detailed.text


# --- a view's image blocks --------------------------------------------------------------------------------------------------------

def test_a_view_is_sent_as_the_legend_then_each_image_as_stored_and_never_as_structured_content(memory, monkeypatch):
    """What reaches a host: a TextContent, then one ImageContent per image whose base64 decodes to the exact bytes and whose
    mimeType is the stored media type; `structuredContent` would make some hosts drop the image blocks."""
    reply = loci.Reply("the legend", {"look": "r-1"}, images=(("image/jpeg", JPEG), ("image/png", PNG)))
    monkeypatch.setattr(Memory, "view", lambda self, arguments=None, /, **kw: reply)

    async def play(session, client):
        return await client.call_tool("view", {"look": "r-1"}), await client.call_tool("view", {"look": "r-1", "detail": True})
    plain, detailed = in_process(memory, play)
    for result, texts in ((plain, ["the legend"]), (detailed, ["the legend", json.dumps({"look": "r-1"}, separators=(",", ":"))])):
        assert [block.type for block in result.content] == ["text"] * len(texts) + ["image", "image"]
        assert [block.text for block in result.content if block.type == "text"] == texts
        images = [block for block in result.content if block.type == "image"]
        assert [block.mime_type for block in images] == ["image/jpeg", "image/png"]
        assert [base64.b64decode(block.data) for block in images] == [JPEG, PNG]
        assert result.structured_content is None and not result.is_error


def test_a_tool_without_images_sends_text_blocks_only(memory):
    async def play(session, client):
        return await client.call_tool("recall", {"brief": True})
    assert {block.type for block in in_process(memory, play).content} == {"text"}


# --- one real process over stdio ----------------------------------------------------------------------------------------------------

def test_a_served_place_remembers_recalls_and_survives_a_restart_with_the_same_four_tools(tmp_path, files):
    loci_stdio = stdio()
    place = tmp_path / "made" / "by" / "serve"

    async def first():
        async with loci_stdio.connect(loci_stdio.serve_argv(place, files=files, model="claude-x")) as session:
            assert [tool["name"] for tool in session.tools] == FOUR
            remembered = await session.call("remember", {"seen": [MUG], "note": "a mug", "files": ["k1.jpg"], "detail": True})
            brief = await session.call("recall", {"brief": True})
            return remembered, brief

    remembered, brief = loci_stdio.run(first())
    assert remembered.data["files"][0]["name"] == "k1.jpg" and str(files) not in remembered.text
    assert remembered.data["handles"] and brief.error is None and brief.text
    assert (place / "place.json").is_file() and (place / "ledger.sqlite").is_file()

    async def second():
        async with loci_stdio.connect(loci_stdio.serve_argv(place)) as session:
            assert [tool["name"] for tool in session.tools] == FOUR
            return await session.call("forget", {"observation": remembered.data["observation"], "reason": "test", "detail": True})

    forgotten = loci_stdio.run(second())
    assert forgotten.error is None and forgotten.data["forgot"] > 0
    with loci.open(place, create=False) as reopened:
        assert reopened.claims == []


def runs(place: Path) -> list[tuple]:
    connection = sqlite3.connect(f"{(place / 'ledger.sqlite').as_uri()}?mode=ro", uri=True)
    try:
        return connection.execute("SELECT producer, model, json_extract(params, '$.tool') FROM runs ORDER BY started_at").fetchall()
    finally:
        connection.close()


def test_the_loops_server_and_the_agents_recorded_server_started_together_share_one_place_and_the_agent_annotates_what_the_loop_recorded(tmp_path, files):
    """A benchmark starts both at once on a place that does not exist yet (AFTER-THE-KILL-RULE §10.1): neither fails, the loop's
    `remember {files, time, pose}` makes a look, and the agent's `remember {look, seen}` over its own process annotates that look."""
    loci_stdio = stdio()
    place = tmp_path / "shared" / "place"
    recorded, annotated, found = anyio.Event(), anyio.Event(), {}

    async def loop_side():
        async with loci_stdio.connect(loci_stdio.serve_argv(place, files=files) + ["--producer", "loop"]) as session:
            found["loop_tools"] = [tool["name"] for tool in session.tools]
            found["look"] = await session.call("remember", {"files": ["k1.jpg"], "time": "2026-12-14T09:00:00Z", "detail": True,
                                                            "setup": {"sensors": {"front": {"hfov_deg": 90, "vfov_deg": 67, "range_m": 6}}},
                                                            "pose": {"x": 2.0, "y": 1.0, "yaw_deg": 90}})
            recorded.set()
            await annotated.wait()

    async def agent_side():
        async with loci_stdio.connect(loci_stdio.serve_argv(place) + ["--recorded", "--model", "m-1"]) as session:
            found["agent_core"] = session.instructions
            await recorded.wait()
            found["annotation"] = await session.call("remember", {"look": "k1", "seen": [MUG], "detail": True})
            found["view"] = await session.call("view", {"look": "k1"})
            annotated.set()

    async def play():
        async with anyio.create_task_group() as group:
            group.start_soon(loop_side)
            group.start_soon(agent_side)

    loci_stdio.run(play())
    assert found["loop_tools"] == FOUR and found["agent_core"] == contract.core(recorded=True)
    assert found["look"].error is None and found["annotation"].error is None, (found["look"].error, found["annotation"].error)
    assert found["annotation"].data["look"] == found["look"].data["observation"] and found["annotation"].data["files"] == []
    assert found["view"].images and found["view"].images[0][1] == (files / "k1.jpg").read_bytes()
    assert runs(place) == [("loop", None, "remember"), ("agent", "m-1", "remember")]
    assert json.loads((place / "place.json").read_text(encoding="utf-8")) == {"format": "loci-place", "schema": 3}
