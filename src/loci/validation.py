"""The one type check of every tool's arguments (BUILD-PLAN §1.2): a call is checked against the JSON Schema `contract` holds for its
tool, so the schema is the one description of what a call may hold. `check` reads exactly the schema keywords `contract` uses;
`validate` is the check of a whole call, with the code and `where` its tool refuses with (`contract.SCHEMA_REFUSAL`). What a schema
cannot say is checked by what compiles a call (`observation`, `capture`, `annotate`) and what answers it (`asking`)."""
from __future__ import annotations

import math
from typing import Any

from . import contract
from .errors import LociError, join

_LIMITS = (("minimum", "at least {}"), ("exclusiveMinimum", "above {}"), ("maximum", "at most {}"),
           ("minLength", "at least {} characters"), ("maxLength", "at most {} characters"), ("minItems", "at least {} items"),
           ("maxItems", "at most {} items"), ("minProperties", "at least {} keys"), ("maxProperties", "at most {} keys"))
_WORDS = {"number": "a number", "integer": "an integer", "string": "a string", "boolean": "true or false", "array": "an array",
          "object": "an object"}


def _kind(value: Any) -> str:
    if isinstance(value, bool):
        return "a boolean"
    return {str: "a string", list: "an array", dict: "an object", type(None): "null"}.get(
        type(value), "a number" if isinstance(value, (int, float)) else type(value).__name__)


def _is(value: Any, name: str) -> bool:
    if name == "number":                                   # an int is finite however long it is (`isfinite` would overflow on it)
        return not isinstance(value, bool) and (isinstance(value, int) or isinstance(value, float) and math.isfinite(value))
    if name == "integer":
        return isinstance(value, int) and not isinstance(value, bool)
    return isinstance(value, {"object": dict, "array": list, "string": str, "boolean": bool}[name])


def describe(schema: dict[str, Any]) -> str:
    """What a schema accepts, in words an agent can act on."""
    if "enum" in schema:
        return "one of " + ", ".join(map(str, schema["enum"]))
    names = schema["type"] if isinstance(schema["type"], list) else [schema["type"]]
    limits = [label.format(schema[key]) for key, label in _LIMITS if key in schema]
    return " or ".join(_WORDS[name] for name in names) + (" of " + ", ".join(limits) if limits else "")


def check(value: Any, schema: dict[str, Any], where: str = "") -> None:
    """Raise `invalid_field`, `unknown_field` or `missing_field` where `value` breaks `schema`. Reads exactly the schema
    keywords `contract` uses."""
    types = schema["type"] if isinstance(schema["type"], list) else [schema["type"]]
    if not any(_is(value, name) for name in types):
        raise LociError("invalid_field", f"expected {describe(schema)}, got {_kind(value)}", where=where or "arguments",
                        allowed=[describe(schema)])
    broken = _broken(value, schema)
    if broken:
        raise LociError("invalid_field", f"{broken}: {str(value)[:60]!r}", where=where, allowed=[describe(schema)])
    if isinstance(value, list) and isinstance(schema.get("items"), dict):
        for index, item in enumerate(value):
            check(item, schema["items"], f"{where}[{index}]")
    if isinstance(value, dict):
        _check_object(value, schema, where)


def _broken(value: Any, schema: dict[str, Any]) -> str | None:
    """The first enum or bound that `value` breaks, as a short message; None when it keeps them all."""
    if "enum" in schema and value not in schema["enum"]:
        return "not one of the allowed values"
    number = value if isinstance(value, (int, float)) and not isinstance(value, bool) else None
    sized = {str: "Length", list: "Items", dict: "Properties"}.get(type(value))
    for key, _ in _LIMITS:
        bound = schema.get(key)
        measured = len(value) if sized and key.endswith(sized) else number if key in ("minimum", "exclusiveMinimum", "maximum") else None
        if bound is None or measured is None:
            continue
        if (key.startswith("min") and measured < bound) or (key == "exclusiveMinimum" and measured <= bound) \
                or (key.startswith("max") and measured > bound):
            return f"breaks {key} {bound}"
    return None


def _check_object(value: dict, schema: dict[str, Any], where: str) -> None:
    properties, extra = schema.get("properties", {}), schema.get("additionalProperties", True)
    for key in schema.get("required", []):
        if key not in value:
            raise LociError("missing_field", f"{key} is required", where=join(where, key), allowed=[describe(properties[key])])
    for key, item in value.items():
        if key in properties:
            check(item, properties[key], join(where, key))
        elif isinstance(extra, dict):
            check(item, extra, join(where, key))
        elif extra is False:
            raise LociError("unknown_field", f"{key!r} is not a field here", where=join(where, key), allowed=list(properties))


def validate(tool: str, arguments: Any) -> dict[str, Any]:
    """The arguments of a tool call, checked against its schema; the arguments themselves. A tool in `contract.SCHEMA_REFUSAL`
    refuses with its own code, placed under its own `where`."""
    try:
        check(arguments, contract.TOOLS[tool]["input_schema"])
    except LociError as error:
        refusal = contract.SCHEMA_REFUSAL.get(tool)
        if refusal is None:
            raise
        code, prefix = refusal
        raise LociError(code, error.message, where=join(prefix, error.where) if error.where else prefix,
                        allowed=error.allowed) from None
    return arguments
