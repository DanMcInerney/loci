"""A kit for the tests of the contract (test_contract.py, test_contract_roles.py): the tools' names, a walk over a schema's nodes and
the size of what a server sends a client."""
from __future__ import annotations

import json
from typing import Any

from loci import contract

TOOL_NAMES = ["remember", "recall", "view", "forget"]


def nodes(schema: Any, where: str = "$"):
    """Every schema node under `schema`: the schema itself, each property, each `items`, each map of additionalProperties."""
    yield where, schema
    for key, child in (schema.get("properties") or {}).items():
        yield from nodes(child, f"{where}.{key}")
    if isinstance(schema.get("items"), dict):
        yield from nodes(schema["items"], f"{where}[]")
    if isinstance(schema.get("additionalProperties"), dict):
        yield from nodes(schema["additionalProperties"], f"{where}{{}}")


def schema_names(schema: Any):
    """(name, node) for every property at any depth, through objects, arrays and maps."""
    for key, child in (schema.get("properties") or {}).items():
        yield key, child
        yield from schema_names(child)
    if isinstance(schema.get("items"), dict):
        yield from schema_names(schema["items"])
    if isinstance(schema.get("additionalProperties"), dict):
        yield from schema_names(schema["additionalProperties"])


def listed_size(recorded: bool = False) -> tuple[int, int]:
    """(characters of the four tools/list entries as the SDK writes them, characters of the core): what the server sends."""
    def compact(value: Any) -> int:
        return len(json.dumps(value, separators=(",", ":"), ensure_ascii=False))
    entries = sum(compact({"name": tool["name"], "description": tool["description"], "inputSchema": tool["input_schema"],
                           "_meta": tool["meta"]}) for tool in contract.tools(recorded))
    return entries, len(contract.core(recorded))
