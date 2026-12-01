"""The T3 field-mission MCP surface (FIELD-MISSIONS.md §6, BUILD-PLAN §5): the field server offers `step` and `report` and nothing
else, in every arm, and a real MCP client drives them over the transport: JSON text, one image block per observation, tool errors, no
structured content, nothing run- or scene-specific reaching the agent. What the loop itself does (asks, journals) is
test_field_session's. Fake simulator; nothing paid."""
from __future__ import annotations

import json

import anyio
from field_fakes import SECRET, FakeSim, answer, questions_source, scenario
from mcp import Client

from loci_bench import field_arms, field_mcp
from loci_bench.field_session import FieldSession
from loci_bench.field_types import PAUSE_TEXT

GO = {"go": [1.0, 0.0]}


def _session(tmp_path, losses=None, **fields) -> FieldSession:
    return FieldSession(FakeSim(scenario(**{"steps": 4, **fields})), tmp_path, instantiate=questions_source(), losses=losses)


def _drive(session, script):
    async def run():
        async with Client(field_mcp.build_server(session)) as client:
            return await script(client)

    return anyio.run(run)


def _text(result) -> str:
    return next(block.text for block in result.content if block.type == "text")


def _images(result) -> list:
    return [block for block in result.content if block.type == "image"]


def test_the_server_offers_step_and_report_only_with_the_one_instruction_text():
    """Two tools, whatever the arm: no record, no note, no loci tool; step takes an action and a request id."""
    tools = {name: schema for name, _, schema in field_mcp.tools()}
    assert list(tools) == ["step", "report"]
    assert set(tools["step"]["properties"]) == {"action", "request_id"}
    assert set(tools["step"]["properties"]["action"]["properties"]) == {"go", "turn", "look", "wait"}
    assert set(tools["report"]["required"]) == {"ask_id", "answers"} and set(tools["report"]["properties"]) == {"ask_id", "answers", "plan"}
    assert field_mcp.instructions() == field_arms.FIELD_INSTRUCTIONS == "Control the robot with step; answer operator questions with report."


def test_every_tool_description_fits_the_hosts_cap():
    """Tool descriptions are cut by hosts at 2,048 characters; none may rely on the cut text."""
    for tool, description, schema in field_mcp.tools():
        assert 0 < len(description) <= 2048 and schema["type"] == "object", tool


def test_the_loop_runs_over_a_real_client_with_json_text_an_image_and_no_structured_content(tmp_path):
    """step(), step(action), report: JSON text results with the frame's PNG beside the first and each later packet, the tools as
    served, the one instruction text, no structuredContent, and no detections or loci in a packet."""
    session = _session(tmp_path, asks={"fixed": [{"step": 1, "families": ["start_distance"]}]})

    async def script(client):
        listed = [tool.name for tool in (await client.list_tools()).tools]
        first = await client.call_tool("step", {})
        second = await client.call_tool("step", {"action": GO, "request_id": "k1"})
        ask = json.loads(_text(second))["ask"]
        reported = await client.call_tool("report", {"ask_id": ask["id"], "answers": {q["id"]: answer(q) for q in ask["questions"]}})
        return listed, first, second, reported, client.instructions

    listed, first, second, reported, instructions = _drive(session, script)
    assert listed == ["step", "report"] and instructions == field_arms.FIELD_INSTRUCTIONS
    packets = [json.loads(_text(result)) for result in (first, second)]
    assert [p["step"] for p in packets] == [0, 1] and [p["frame"] for p in packets] == ["step-00000.png", "step-00001.png"]
    assert json.loads(_text(reported))["status"] == "recorded"
    assert not any(result.is_error or result.structured_content is not None for result in (first, second, reported))
    for result in (first, second):
        [image] = _images(result)
        assert image.mime_type == "image/png" and len(image.data) > 100
        text = _text(result).lower()
        assert "loci" not in text and "seen" not in text and "written" not in text and "digest" not in text
    assert (tmp_path / "frames" / "step-00001.png").is_file()


def test_the_server_instructions_are_the_field_text_over_the_transport(tmp_path):
    """The client sees the server's instructions: the one sentence every arm gets."""
    session = _session(tmp_path)

    async def script(client):
        return client.instructions

    assert _drive(session, script) == field_arms.FIELD_INSTRUCTIONS


def test_a_forced_loss_reaches_the_agent_as_a_successful_step_result_with_status_pause_and_the_operator_text(tmp_path):
    """A pause is not a tool error: the step result is JSON text whose status is pause and whose message is the operator's
    instruction to end the turn, the photo attached as for any observation, and the step tool says what pause means."""
    session = _session(tmp_path, losses=[1])

    async def script(client):
        await client.call_tool("step", {})
        return await client.call_tool("step", {"action": GO})

    result = _drive(session, script)
    packet = json.loads(_text(result))
    assert not result.is_error and packet["status"] == "pause" and packet["step"] == 1 and packet["message"] == PAUSE_TEXT
    assert len(_images(result)) == 1
    [description] = [tool[1] for tool in field_mcp.tools() if tool[0] == "step"]
    assert "pause" in description


def test_the_agent_never_sees_the_scene_names_and_an_unexpected_failure_says_only_that_the_tool_failed(tmp_path):
    """An unexpected failure is reported without its cause (the cause goes to stderr), so nothing grader-only leaks through an error."""
    session = _session(tmp_path / "runs-fetch_return-s1-loci")

    async def script(client):
        await client.call_tool("step", {})
        session.step = lambda *args, **kwargs: (_ for _ in ()).throw(RuntimeError(f"{tmp_path}/fetch_return {SECRET}"))
        return await client.call_tool("step", {"action": GO})

    failed = _drive(session, script)
    text = _text(failed)
    assert "fetch_return" not in text and SECRET not in text and "runs-" not in text and str(tmp_path.name) not in text
    assert failed.is_error and json.loads(text)["error"] == "tool_failed"


def test_an_error_is_a_tool_error_with_the_error_dict_as_text(tmp_path):
    """A session refusal, an unknown argument and an unknown tool all come back as is_error with the error dict (error, message,
    where, allowed); a tool the old arms offered (notes, view, query) is unknown."""
    session = _session(tmp_path)

    async def script(client):
        await client.call_tool("step", {})
        return [await client.call_tool("step", {"action": {"go": "far"}}),
                await client.call_tool("step", {"action": GO, "speed": 9}),
                await client.call_tool("notes", {}),
                await client.call_tool("step", {"action": GO, "record": {"things": []}})]

    results = _drive(session, script)
    assert all(result.is_error for result in results)
    errors = [json.loads(_text(result)) for result in results]
    assert [error["where"] for error in errors[:2]] == ["action", "step"] and errors[0]["allowed"] and errors[1]["allowed"]
    assert errors[2]["error"] == "unknown_tool" and errors[2]["allowed"] == ["step", "report"]
    assert errors[3]["error"] == "invalid_argument" and "record" in errors[3]["message"]
    assert session.sim.acted == []
