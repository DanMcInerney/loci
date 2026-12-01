"""A small JSON Schema checker for the scripted agent (BUILD-PLAN §7.3): types, required keys, enums and bounds, with no new
dependency, plus the contract rules for `remember` that go beyond the schema."""
from __future__ import annotations

import math
from typing import Any

from loci import contract


def _is(value: Any, name: str) -> bool:
    if name == "number":
        return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)
    if name == "integer":
        return isinstance(value, int) and not isinstance(value, bool)
    return isinstance(value, {"object": dict, "array": list, "string": str, "boolean": bool}[name])


def check(value: Any, schema: dict, path: str = "") -> list[str]:
    """The errors of `value` against `schema` (the subset of JSON Schema the contract uses); empty when it conforms."""
    errors: list[str] = []
    types = schema.get("type")
    if types is not None and not any(_is(value, name) for name in ([types] if isinstance(types, str) else types)):
        return [f"{path or 'value'}: {type(value).__name__} is not {types}"]
    if "enum" in schema and value not in schema["enum"]:
        errors.append(f"{path}: {value!r} not in {schema['enum']}")
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        for key, bad in (("minimum", lambda v, b: v < b), ("maximum", lambda v, b: v > b),
                         ("exclusiveMinimum", lambda v, b: v <= b), ("exclusiveMaximum", lambda v, b: v >= b)):
            if key in schema and bad(value, schema[key]):
                errors.append(f"{path}: {value} violates {key} {schema[key]}")
    if isinstance(value, str):
        if "maxLength" in schema and len(value) > schema["maxLength"]:
            errors.append(f"{path}: longer than {schema['maxLength']}")
        if "minLength" in schema and len(value) < schema["minLength"]:
            errors.append(f"{path}: shorter than {schema['minLength']}")
    if isinstance(value, list):
        if "minItems" in schema and len(value) < schema["minItems"]:
            errors.append(f"{path}: fewer than {schema['minItems']} items")
        if "maxItems" in schema and len(value) > schema["maxItems"]:
            errors.append(f"{path}: more than {schema['maxItems']} items")
        for i, item in enumerate(value):
            errors += check(item, schema.get("items", {}), f"{path}[{i}]")
    if isinstance(value, dict):
        properties = schema.get("properties", {})
        for key in schema.get("required", ()):
            if key not in value:
                errors.append(f"{path}.{key}: required")
        if "minProperties" in schema and len(value) < schema["minProperties"]:
            errors.append(f"{path}: fewer than {schema['minProperties']} keys")
        if "maxProperties" in schema and len(value) > schema["maxProperties"]:
            errors.append(f"{path}: more than {schema['maxProperties']} keys")
        for key, item in value.items():
            if key in properties:
                errors += check(item, properties[key], f"{path}.{key}" if path else key)
            elif schema.get("additionalProperties") is False:
                errors.append(f"{path}.{key}: unknown key")
            elif isinstance(schema.get("additionalProperties"), dict):
                errors += check(item, schema["additionalProperties"], f"{path}.{key}")
    return errors


def check_remember(observation: dict) -> list[str]:
    """Schema errors of a remember call, plus the contract's rules beyond the schema that the agent can break."""
    errors = check(observation, contract.TOOLS["remember"]["input_schema"], "")
    fields = ("files", "pose", "setup", "seen", "free", "not_seen", "same", "different", "note", "region")
    if not any(key in observation for key in fields):
        errors.append("empty_observation: none of " + ", ".join(fields))
    pose = observation.get("pose")
    if isinstance(pose, dict):                                   # one of the three forms of a pose (LEDGER-AND-MENTAL-MAP §3.1)
        if "lat" in pose or "lon" in pose:
            errors += [f"pose.{key}: with lat/lon give compass_deg" for key in ("yaw_deg", "frame") if key in pose]
            errors += [f"pose.{key}: a geo pose needs lat and lon" for key in ("lat", "lon") if key not in pose]
        elif "from" in pose:
            errors += [f"pose.{key}: a relative pose has no {key}" for key in ("x", "y", "yaw_deg", "frame", "lat", "lon") if key in pose]
        else:
            errors += [f"pose.{key}: an absolute pose needs x and y" for key in ("x", "y") if key not in pose]
    ids = [item.get("id") for item in observation.get("seen", ()) if isinstance(item, dict)]
    errors += [f"duplicate_in_seen: {i!r}" for i in set(ids) if i != "new" and ids.count(i) > 1]
    for i, item in enumerate(observation.get("seen", ())):
        if item.get("id") == "new" and "kind" not in item:
            errors.append(f"seen[{i}]: id new needs kind")
        at = item.get("at", {})
        if {"ahead_m", "left_m", "up_m"} & set(at) and not {"ahead_m", "left_m"} & set(at):
            errors.append(f"seen[{i}].at: a relative position needs ahead_m or left_m")
        size = item.get("size_m", {})
        if "r" in size and len(size) > 1:
            errors.append(f"seen[{i}].size_m: r with w/d/h")
    return errors
