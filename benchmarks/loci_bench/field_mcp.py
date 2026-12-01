"""T3 field missions' MCP surface: the robot's I/O over one FieldSession (FIELD-MISSIONS.md §6, BUILD-PLAN §5). Two tools, whatever
the arm, and loci is never proxied here (an arm with loci attaches `loci serve` beside this server):

    step     the robot's one loop call: an action, and the observation that follows (a packet and the camera image)
    report   the answers to an operator ask

Results are JSON text plus an image block for a step's frame; structured content is never set. A BenchError is a tool error whose
text is the error dict. Nothing grader-only reaches the agent, and an unexpected failure is reported without its cause (the
cause goes to stderr). The server's instructions are arm.FIELD_INSTRUCTIONS, the same in every arm. This module imports nothing
from loci."""
from __future__ import annotations

import base64
import sys
from typing import Any

from .errors import BenchError
from .field_arms import FIELD_INSTRUCTIONS
from .field_session import ACTION_FORMS, FieldSession, dumps
from .mission_score import ANSWER_SCHEMA

ACTION = {"type": "object", "additionalProperties": False, "description": "exactly one key: " + "; ".join(ACTION_FORMS),
          "properties": {"go": {"type": "array", "items": {"type": "number"}, "description": "[x, y]: drive toward this point (pose frame, metres)"},
                         "turn": {"type": "number", "description": "degrees, left positive"},
                         "look": {"type": "array", "items": {"type": "number"}, "description": "[x, y]: turn to face this point"},
                         "wait": {"type": "number", "description": "seconds, 1 to 60"}}}
REQUEST_ID = {"type": "string", "description": "a unique key for this call: retry with the same one after a lost reply"}
STEP = ("Take the robot's next step. The first call takes no arguments and returns the first observation; with no arguments later it "
        "returns the current observation again. Every later call takes an action and returns what the robot then perceives: pose, "
        "what it did, the camera image (also saved as the frame file the packet names), radio and an operator ask. status: ok; "
        "waiting (an ask is pending: nothing happened, answer it with report and call step again); pause (end your turn now; you "
        "will be told to continue); end (stop). A bad action is refused and nothing moves.")
REPORT = ("Answer the operator's pending ask: ask_id and answers, a map from each question id to {answer, low, high, confidence, "
          "unknown, basis} (low and high are your 95% interval for a number, null for a choice; unknown=true when you cannot tell). "
          "plan, optional: {next: what you will do, facts: [what it rests on]}. An invalid answer is refused and the ask stays pending.")


def tools() -> list[tuple[str, str, dict[str, Any]]]:
    """The (name, description, schema) of the two tools every arm offers."""
    return [("step", STEP, {"type": "object", "properties": {"action": ACTION, "request_id": REQUEST_ID}, "additionalProperties": False}),
            ("report", REPORT, {"type": "object", "required": ["ask_id", "answers"], "additionalProperties": False, "properties": {
                "ask_id": {"type": "string"}, "answers": {"type": "object", "additionalProperties": ANSWER_SCHEMA},
                "plan": {"type": "object", "properties": {"next": {"type": "string"}, "facts": {"type": "array", "items": {"type": "string"}}}}}})]


def instructions() -> str:
    """The MCP server instructions: FIELD_INSTRUCTIONS in every arm."""
    return FIELD_INSTRUCTIONS


def call(session: FieldSession, name: str, arguments: dict[str, Any]) -> tuple[str, list[tuple[bytes, str]]]:
    """Run one tool: its text and any images (bytes, mime type). A BenchError propagates."""
    offered = tools()
    if name not in [tool[0] for tool in offered]:
        raise BenchError("unknown_tool", f"no tool {name!r}", where="tool", allowed=[tool[0] for tool in offered])
    arguments = dict(arguments or {})
    properties = next(tool for tool in offered if tool[0] == name)[2]["properties"]
    if set(arguments) - set(properties):
        raise BenchError("invalid_argument", f"unknown arguments {sorted(set(arguments) - set(properties))}", where=name,
                        allowed=sorted(properties))
    if name == "step":
        packet, pngs = session.step(**arguments)
        return dumps(packet), [(png, "image/png") for png in pngs]
    return dumps(session.report(arguments.get("ask_id"), arguments.get("answers"), arguments.get("plan"))), []


def build_server(session: FieldSession) -> Any:
    """The SDK's low-level server for one session, not yet running."""
    import anyio
    from mcp import types
    from mcp.server import Server

    lock = anyio.Lock()

    async def list_tools(ctx: Any, params: Any) -> Any:
        return types.ListToolsResult(tools=[types.Tool(name=n, description=d, input_schema=s) for n, d, s in tools()])

    async def call_tool(ctx: Any, params: Any) -> Any:
        async with lock:
            try:
                text, images = call(session, params.name, params.arguments or {})
            except BenchError as error:
                return types.CallToolResult(content=[types.TextContent(text=dumps(error.as_dict()))], is_error=True)
            except Exception as error:  # noqa: BLE001  every failure reaches the agent as an instruction, never a crash
                sys.stderr.write(f"field mcp: {params.name} failed: {type(error).__name__}: {error}\n")
                failure = BenchError("tool_failed", "the tool failed unexpectedly", where=f"tool {params.name}",
                                    allowed=["retry the call", "continue with step or report"])
                return types.CallToolResult(content=[types.TextContent(text=dumps(failure.as_dict()))], is_error=True)
            blocks = [types.ImageContent(data=base64.b64encode(data).decode(), mime_type=mime) for data, mime in images]
            return types.CallToolResult(content=[types.TextContent(text=text), *blocks])

    return Server("field", version="0.1", instructions=instructions() or None, on_list_tools=list_tools, on_call_tool=call_tool)


def serve(session: FieldSession) -> None:
    """Serve the session over stdio until the client closes the connection."""
    import anyio
    from mcp.server.stdio import stdio_server

    server = build_server(session)

    async def main() -> None:
        async with stdio_server() as (reader, writer):
            await server.run(reader, writer, server.create_initialization_options())

    anyio.run(main)
