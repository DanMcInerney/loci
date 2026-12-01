"""BUILD-PLAN §1.2, §1.3 and LEDGER-AND-MENTAL-MAP §3, §4: the four tools' schemas and descriptions, the lean wire view, the core text,
the fixed footprint, the limits, the install lines. The structural rules run over both roles (the default's tools and the recorded
role's lean ones); what makes the recorded role its own is in test_contract_roles.py."""
from __future__ import annotations

import ast
import json
import shlex
from pathlib import Path
from typing import Any

import pytest
from contract_kit import TOOL_NAMES, listed_size, nodes, schema_names

import loci
from loci import claims, contract, validation
from loci.errors import LociError

RECALL_FORMS = ["id", "brief", "route", "self", "distance", "looks", "changes_since", "stale", "coverage", "near", "what", "in"]
FORBIDDEN_IN_THE_CORE = ["this robot", "photo", "claude", "codex", "hook", "step(", "frame k"]
FOOTPRINT_MAX = 11_643         # characters of the four tools/list entries plus the core: 10,006 + 1,637 measured with the map form, `context` and `still`
#                                 (7 November 2026, LMM-PLAN §2.9: the map form, owner's decision, STORE §12). LEDGER-AND-MENTAL-MAP §4 targets 2.5k
#                                 tokens, about 9.9k characters; the target needs fields to go, and the ceiling is what is measured
ERROR_CODES = [
    "invalid_field", "unknown_field", "missing_field", "empty_observation", "invalid_time", "unknown_thing", "same_thing",
    "duplicate_in_seen", "no_files_folder", "outside_files", "not_found", "too_large", "unknown_evidence", "unknown_look",
    "unknown_sensor", "one_target", "unknown_observation", "unknown_claim", "already_forgotten", "invalid_recall", "not_a_place", "old_place",
    "unplaced", "already_a_place", "unsupported_schema", "read_only", "unknown_tool", "tool_failed", "missing_extra"]


def schemas() -> dict[str, dict]:
    return {name: tool["input_schema"] for name, tool in contract.TOOLS.items()}


def test_the_constants_are_the_planned_numbers():
    assert (contract.TEXT_MAX, contract.JSON_MAX) == (4_000, 24_000)
    assert (contract.LIMIT, contract.LIMIT_MAX) == (10, 50)
    assert (contract.MAX_DESCRIPTION, contract.CORE_CAP) == (2_048, 2_048)
    assert contract.FILE_MAX_BYTES == 64 * 1024 * 1024
    assert (contract.FILES_MAX, contract.SENSORS_MAX, contract.SETUP_SENSORS_MAX, contract.FREE_MAX) == (8, 8, 16, 8)
    assert (contract.VIEW_IMAGES, contract.VIEW_MAX_BYTES) == (2, 5 * 1024 * 1024)


def test_there_are_four_tools_in_a_fixed_order_and_attach_is_not_one_of_them():
    """The four tools are the same with or without a files folder, so `tools()` takes nothing to vary them by."""
    assert list(contract.TOOLS) == TOOL_NAMES
    assert [tool["name"] for tool in contract.tools()] == TOOL_NAMES
    for tool in contract.TOOLS.values():
        assert set(tool) == {"description", "input_schema"}


def test_every_listed_tool_carries_the_always_load_meta_and_copies_nothing_shared():
    for tool in contract.tools():
        assert tool["meta"] == {"anthropic/alwaysLoad": True}
        assert set(tool) == {"name", "description", "input_schema", "meta"}
    first = contract.tools()
    first[0]["input_schema"]["properties"].clear()
    first[0]["meta"].clear()
    assert contract.tools()[0]["input_schema"]["properties"]            # the module's own schema is untouched
    assert contract.tools()[0]["meta"]


ROLES = {"default": contract.TOOLS, "recorded": contract.TOOLS_RECORDED}


@pytest.mark.parametrize("role", ROLES)
@pytest.mark.parametrize("name", TOOL_NAMES)
def test_every_schema_node_has_a_type_and_the_schemas_are_inlined(role, name):
    text = json.dumps(ROLES[role][name]["input_schema"])
    assert "$ref" not in text and "$defs" not in text and "definitions" not in text
    for where, node in nodes(ROLES[role][name]["input_schema"]):
        assert "type" in node, f"{role} {name} {where} has no type"


@pytest.mark.parametrize("role", ROLES)
@pytest.mark.parametrize("name", TOOL_NAMES)
def test_every_object_is_closed_and_every_required_key_is_a_property(role, name):
    for where, node in nodes(ROLES[role][name]["input_schema"]):
        if node["type"] == "object" and "properties" in node:
            assert node["additionalProperties"] is False, f"{role} {name} {where} accepts unknown keys"
            assert set(node.get("required", [])) <= set(node["properties"]), f"{role} {name} {where}"
        if node["type"] == "array":
            assert "items" in node, f"{role} {name} {where} is an array without items"


@pytest.mark.parametrize("role", ROLES)
@pytest.mark.parametrize("name", TOOL_NAMES)
def test_every_schema_is_valid_json_schema_and_the_default_role_takes_detail_the_recorded_one_does_not_offer_it(role, name):
    """`detail` repeated the text as JSON and made most of what the agent's memory returned: the recorded role does not offer it
    (`tools(recorded=True)` lists none), though the server still honours it (test_server.py)."""
    jsonschema = pytest.importorskip("jsonschema")
    schema = ROLES[role][name]["input_schema"]
    jsonschema.Draft202012Validator.check_schema(schema)
    assert schema["properties"].get("detail") == ({"type": "boolean"} if role == "default" else None)
    assert schema["type"] == "object" and schema["additionalProperties"] is False


def test_the_schemas_accept_the_documented_calls_and_refuse_wrong_ones():
    jsonschema = pytest.importorskip("jsonschema")
    validator = {name: jsonschema.Draft202012Validator(schema) for name, schema in schemas().items()}
    remember = {"time": "2026-12-14T09:40:05Z", "files": ["k1.jpg", "e-0123456789abcdef"],
                "sensor": {"front": ["k1.jpg"], "rear": ["e-0123456789abcdef"]},
                "pose": {"x": 1, "y": 2, "yaw_deg": 90, "sigma_m": 0.2, "yaw_sigma_deg": 3},
                "mounts": {"front": {"pitch_deg": -60, "x": 0.1}},
                "setup": {"body": {"r": 0.18, "h": 0.1}, "sensors": {"front": {"hfov_deg": 90, "vfov_deg": 67, "range_m": 6, "mount": {"z": 0.1}}}},
                "free": [{"ahead_m": 2.5, "width_m": 0.8, "bearing_deg": -20}],
                "region": "kitchen",
                "seen": [{"id": "new", "kind": "mug", "dynamics": "movable", "at": {"ahead_m": 1.5, "left_m": -0.2, "sigma_m": 0.1},
                          "size_m": {"r": 0.05, "sigma_m": 0.01}, "yaw_deg": 30, "yaw_sigma_deg": 5, "in": "kitchen", "on": "counter", "state": "full", "confidence": 0.9,
                          "attributes": {"colour": "red", "handles": 1, "chipped": False}, "connects": ["hall"], "blocks": ["hall"]},
                         {"id": "door-3f2a", "at": {"lat": 51.5, "lon": -0.1, "alt": 3}}],
                "not_seen": [{"id": "mug-9f00"}, {"in": "kitchen", "kinds": ["mug"]},
                             {"near": {"x": 1, "y": 1}, "radius_m": 3}],
                "same": [["a-1a2b", "b-1a2b"]], "different": [["a-1a2b", "c-1a2b"]], "note": "next: check the door",
                "detail": True}
    assert not list(validator["remember"].iter_errors(remember))
    assert not list(validator["remember"].iter_errors({"time": 1_765_000_000, "note": "x"}))
    for good in ({"files": ["k1.jpg"], "sensor": "front", "pose": "same"}, {"look": "r-1", "pose": {"from": "k12.jpg", "ahead_m": 2, "turn_deg": 90}},
                 {"pose": {"lat": 51.5, "lon": -0.1, "compass_deg": 90}}, {"setup": {"sensors": {"s": {"hfov_deg": 360}}}}):
        assert not list(validator["remember"].iter_errors(good)), good
    for wrong in ({"colour": "red"}, {"seen": [{"kind": "mug"}]}, {"seen": [{"id": "new", "colour": "red"}]},
                  {"seen": [{"id": "new", "dynamics": "flying"}]}, {"seen": [{"id": "new", "size_m": {}}]},
                  {"seen": [{"id": "new", "size_m": {"w": 0}}]}, {"seen": [{"id": "new", "confidence": 1.5}]},
                  {"seen": [{"id": "new", "at": {"lat": 91, "lon": 0}}]}, {"seen": [{"id": "new", "connects": []}]},
                  {"seen": [{"id": "x"}] * 51}, {"same": [["a"]]}, {"note": "x" * 2001}, {"files": ["a"] * 9}, {"files": []},
                  {"evidence": ["a"]}, {"self": {"x": 1, "y": 2}}, {"pose": {"heading_deg": 3}}, {"pose": {"x": 1, "y": 2, "yaw_sigma_deg": -1}},
                  {"sensor": {"front": []}}, {"sensor": {f"s{i}": ["a"] for i in range(9)}}, {"sensor": ""},
                  {"mounts": {"front": {"colour": 1}}}, {"setup": {}}, {"setup": {"sensors": {"s": {}}}}, {"setup": {"sensors": {"s": {"hfov_deg": 0}}}},
                  {"setup": {"sensors": {"s": {"hfov_deg": 361}}}}, {"setup": {"sensors": {"s": {"hfov_deg": 90, "vfov_deg": 181}}}},
                  {"free": [{"ahead_m": 1}]}, {"free": [{"ahead_m": 0, "width_m": 1}]}, {"free": [{"ahead_m": 1, "width_m": 1}] * 9},
                  {"seen": [{"id": "new", "yaw_deg": "left"}]}, {"seen": [{"id": "new", "size_m": {"w": 1, "sigma_m": -1}}]},
                  {"not_seen": [{"near": {"x": 1}, "radius_m": 0}]}, {"time": True}):
        assert list(validator["remember"].iter_errors(wrong)), wrong
    for good in ({}, {"what": "mug"}, {"id": "mug-1a2b", "detail": True}, {"near": {"id": "door-3f2a"}, "radius_m": 2},
                 {"route": {"from": "hall", "to": "kitchen"}}, {"stale": "2h"}, {"stale": 7200}, {"coverage": True},
                 {"changes_since": "2026-12-14T09:00:00Z", "in": "kitchen", "limit": 50}, {"as_of": 1_765_000_000, "known_at": "x"}):
        assert not list(validator["recall"].iter_errors(good)), good
    for wrong in ({"limit": 0}, {"limit": 51}, {"radius_m": 0}, {"route": {"from": "a"}}, {"what": "x" * 201}, {"brief": "yes"}):
        assert list(validator["recall"].iter_errors(wrong)), wrong
    assert not list(validator["forget"].iter_errors({"observation": "r-1", "reason": "wrong door"}))
    assert list(validator["forget"].iter_errors({"observation": "r-1"}))
    assert list(validator["forget"].iter_errors({"observation": "r-1", "reason": ""}))
    for good in ({"look": "r-1m58893fypt5kwbv9"}, {"look": "k12.jpg", "files": ["k12.jpg", "k12.depth.png"], "detail": True},
                 {"map": True}, {"map": True, "near": "sofa-9f00", "radius_m": 5, "as_of": "2026-12-14T09:00:00Z", "detail": True}):
        assert not list(validator["view"].iter_errors(good)), good
    for wrong in ({"look": "r-1", "files": []}, {"look": "r-1", "files": ["a", "b", "c"]}, {"look": "r-1", "files": "a.jpg"}, {"look": 1},
                  {"look": "r-1", "size": 2}, {"map": "yes"}, {"map": True, "radius_m": 0}, {"map": True, "near": 1}):
        assert list(validator["view"].iter_errors(wrong)), wrong


def test_remember_holds_exactly_the_planned_fields():
    properties = contract.TOOLS["remember"]["input_schema"]["properties"]
    assert set(properties) == {"files", "sensor", "time", "pose", "mounts", "look", "setup", "region", "seen", "free", "not_seen", "still", "same",
                               "different", "note", "context", "detail"}
    assert properties["context"]["enum"] == ["began"]
    seen = properties["seen"]["items"]
    assert seen["required"] == ["id"]
    assert set(seen["properties"]) == {"id", "kind", "name", "dynamics", "description", "attributes", "at", "size_m", "yaw_deg",
                                       "yaw_sigma_deg", "in", "on", "connects", "state", "blocks", "confidence"}
    assert set(seen["properties"]["size_m"]["properties"]) == {"w", "d", "h", "r", "sigma_m"}
    assert seen["properties"]["dynamics"]["enum"] == list(claims.DYNAMICS)
    assert set(properties["pose"]["properties"]) == {"x", "y", "z", "frame", "lat", "lon", "alt", "from", "ahead_m", "left_m", "up_m",
                                                     "turn_deg", "yaw_deg", "pitch_deg", "roll_deg", "compass_deg", "sigma_m",
                                                     "yaw_sigma_deg", "pitch_sigma_deg", "roll_sigma_deg"}
    assert set(properties["mounts"]["additionalProperties"]["properties"]) == {"x", "y", "z", "yaw_deg", "pitch_deg", "roll_deg"}
    sensor = properties["setup"]["properties"]["sensors"]["additionalProperties"]
    assert sensor["required"] == ["hfov_deg"] and set(sensor["properties"]) == {"hfov_deg", "vfov_deg", "range_m", "mount"}
    assert properties["free"]["items"]["required"] == ["ahead_m", "width_m"] and properties["free"]["maxItems"] == contract.FREE_MAX


def test_position_is_inlined_wherever_it_appears_with_one_relative_form():
    remember = contract.TOOLS["remember"]["input_schema"]["properties"]
    at = remember["seen"]["items"]["properties"]["at"]
    near = remember["not_seen"]["items"]["properties"]["near"]
    assert at == near and at is not near
    assert set(at["properties"]) == {"x", "y", "z", "frame", "lat", "lon", "alt", "ahead_m", "left_m", "up_m", "sigma_m"}
    assert at["additionalProperties"] is False and at["properties"]["sigma_m"]["minimum"] == 0


def test_the_recall_form_table_names_the_forms_of_the_schema_in_precedence_order_and_each_filter_is_a_key():
    """`contract.RECALL_FORMS` (form -> its filters) and the schema are one table: the keys of both agree, in the documented order."""
    properties = contract.RECALL["properties"]
    assert list(contract.RECALL_FORMS) == RECALL_FORMS
    assert set(contract.RECALL_FORMS) | set(contract.RECALL_EVERY) | {"radius_m", "detail"} == set(properties)
    assert all(set(filters) <= set(properties) for filters in contract.RECALL_FORMS.values())


def test_the_view_form_table_and_the_schema_name_the_same_keys():
    """`contract.VIEW_FORMS` (form -> the keys that go with it) and the schema are one table, as `RECALL_FORMS` and `RECALL` are."""
    properties = contract.VIEW["properties"]
    assert list(contract.VIEW_FORMS) == ["look", "map"]
    assert set(contract.VIEW_FORMS) | {key for keys in contract.VIEW_FORMS.values() for key in keys} == set(properties) - {"detail"}


def test_the_remember_field_table_names_the_fields_of_the_schema_and_derives_what_the_compile_and_the_role_read():
    """`contract.REMEMBER_FIELDS` and the schema are one table: the same fields, and the content lists, the recording fields and the
    recorded role's schema all come from it."""
    fields = contract.REMEMBER_FIELDS
    assert set(fields) == set(contract.REMEMBER["properties"])
    assert contract.NEW_LOOK == ("files", "pose", "setup", "seen", "free", "not_seen", "same", "different", "note", "region", "context")
    assert contract.AGAIN == ("pose", "mounts", "seen", "free", "not_seen", "still", "same", "different", "note", "region")
    assert contract.MAKES_LOOK == tuple(name for name in contract.NEW_LOOK if name not in ("setup", "context"))
    assert contract.RECORDING == ("files", "sensor", "time", "setup", "mounts", "pose", "context")
    assert {fields[name].loop for name in contract.RECORDING} == set(range(1, len(contract.RECORDING) + 1))
    assert set(contract.REMEMBER_RECORDED["properties"]) == set(fields) - set(contract.RECORDING) - {"detail"}
    assert not {"files", "sensor", "time", "setup", "mounts", "pose"} & set(contract.REMEMBER_RECORDED["properties"])
    assert not set(contract.RECORDING) & {"look", "detail", "seen", "note"}


def test_a_tool_refuses_with_the_code_the_refusal_table_names_and_otherwise_with_the_schemas_own():
    """`contract.SCHEMA_REFUSAL` (tool -> code, `where` prefix) is read by `validation.validate`; nothing else names a tool there."""
    assert set(contract.SCHEMA_REFUSAL) <= set(contract.TOOLS)
    assert all(code in contract.ERRORS for code, _ in contract.SCHEMA_REFUSAL.values())
    for tool, (code, prefix) in contract.SCHEMA_REFUSAL.items():
        with pytest.raises(LociError) as error:
            validation.validate(tool, {"nonsense": 1})
        assert (error.value.code, error.value.where) == (code, f"{prefix}.nonsense")
        with pytest.raises(LociError) as error:
            validation.validate(tool, "nonsense")
        assert (error.value.code, error.value.where) == (code, f"{prefix}.arguments")
    with pytest.raises(LociError) as error:
        validation.validate("view", {"look": "k0", "nonsense": 1})
    assert (error.value.code, error.value.where) == ("unknown_field", "nonsense")


def test_recall_forms_are_the_planned_keys_and_limits():
    properties = contract.TOOLS["recall"]["input_schema"]["properties"]
    assert set(properties) == set(RECALL_FORMS) | {"radius_m", "as_of", "known_at", "limit", "detail"}
    assert properties["limit"]["maximum"] == contract.LIMIT_MAX and properties["limit"]["minimum"] == 1
    assert properties["what"]["maxLength"] == 200
    assert contract.TOOLS["recall"]["input_schema"].get("required") is None
    assert contract.TOOLS["forget"]["input_schema"]["required"] == ["reason"]


def test_view_takes_a_look_and_at_most_as_many_files_as_it_shows_images():
    schema = contract.TOOLS["view"]["input_schema"]
    assert set(schema["properties"]) == {"look", "files", "map", "near", "radius_m", "as_of", "detail"} and "required" not in schema
    files = schema["properties"]["files"]
    assert (files["minItems"], files["maxItems"]) == (1, contract.VIEW_IMAGES)


@pytest.mark.parametrize("role", ROLES)
@pytest.mark.parametrize("name", TOOL_NAMES)
def test_no_field_of_a_tool_is_left_without_words(role, name):
    """The client is sent the field names, types and enums, never the numeric bounds, and the tool description is where the
    relations between fields are said. A field (one-letter names such as `x` and `w` aside) must be named in its tool's
    description or carry a description of its own, so a field added to a schema without words fails here. The recorded role's
    lean texts leave `detail` to the schema: it is the server's own switch, not a field of the tool (`server.call` takes it out)."""
    tool = ROLES[role][name]
    exempt = {"detail"} if role == "recorded" else set()
    bare = sorted({key for key, node in schema_names(tool["input_schema"])
                   if len(key) > 1 and key not in tool["description"] and not node.get("description") and key not in exempt})
    assert not bare, f"{role} {name}: {bare}"


def test_the_bounds_the_wire_view_leaves_out_are_said_in_words_from_the_constants():
    recall, view = contract.TOOLS["recall"]["description"], contract.TOOLS["view"]["description"]
    assert f"1-{contract.LIMIT_MAX}" in recall and f"default {contract.LIMIT}" in recall
    assert f"at most {contract.VIEW_IMAGES}" in view.casefold() and f"{contract.VIEW_MAX_BYTES // (1024 * 1024)} MiB" in view


def test_recall_takes_distance_as_exactly_two_things_and_looks_as_a_non_empty_object_of_a_thing_or_a_point():
    """The host reads this schema: a `distance` with one name, or a `looks` that names nothing or a thing by `id`, must not pass it."""
    jsonschema = pytest.importorskip("jsonschema")
    recall = jsonschema.Draft202012Validator(contract.RECALL)
    for good in ({"distance": ["lamp-4b10", "sofa-9f00"], "as_of": 1_765_000_000}, {"looks": {"near": "sofa-9f00"}},
                 {"looks": {"near": {"x": 1, "y": 2, "z": 0.5, "frame": "map"}, "radius_m": 1.5}},
                 {"looks": {"near": {"lat": 51.5, "lon": -0.1, "alt": 3}}}, {"looks": {"near": {"id": "sofa-9f00"}, "radius_m": 2}},
                 {"looks": {"since": "2026-12-14T09:00:00Z", "until": 1_765_000_000}, "limit": 5}):
        assert not list(recall.iter_errors(good)), good
    for wrong in ({"distance": ["a"]}, {"distance": ["a", "b", "c"]}, {"distance": "a b"}, {"distance": [1, 2]}, {"looks": {}},
                  {"looks": {"radius_m": 0}}, {"looks": {"near": 5}}, {"looks": {"near": {"id": 5}}}, {"looks": {"colour": "red"}},
                  {"looks": "sofa-9f00"}):
        assert list(recall.iter_errors(wrong)), wrong


@pytest.mark.parametrize("role", ROLES)
@pytest.mark.parametrize("name", TOOL_NAMES)
def test_a_description_fits_the_cap_and_is_ascii_text(role, name):
    text = ROLES[role][name]["description"]
    assert 0 < len(text) <= contract.MAX_DESCRIPTION
    assert text.isascii() and text == text.strip()


TRIGGERS = {False: ("after each sensor dump, call remember once",
                    "or before you answer about anything out of view, call recall or view first"),
            True: ("remember only what differs from memory",
                   "or before you answer about anything out of view, call recall or view first")}


@pytest.mark.parametrize("recorded", [False, True])
def test_the_core_fits_its_cap_and_holds_both_triggers_in_its_first_512_characters(recorded):
    """A host that shows only the head of the server instructions must still show when to write and when to read. The recorded
    role's agent writes only what differs from its memory, not after each dump (the loop records the dumps)."""
    text = contract.core(recorded)
    assert 0 < len(text) <= contract.CORE_CAP and text.isascii()
    head = text[:512].casefold()
    for trigger in TRIGGERS[recorded]:
        assert trigger in head, trigger
    assert "when your context begins with a summary" in head


def test_the_pose_is_taught_as_the_robot_reports_it_and_the_origin_only_for_a_pose_the_agent_estimates():
    """LEDGER-AND-MENTAL-MAP §2.1: the agent copies the pose its loop reports (x, y, z and the heading as yaw_deg), on every look the
    first included, and estimates it from where the robot started only otherwise. A text that says the pose is in "the frame fixed
    at the first look" invites converting each reported pose into that frame, or mixing the two."""
    for name, text in (("the core", contract.core()), ("remember", contract.TOOLS["remember"]["description"])):
        words = text.casefold()
        assert "reports it" in words and "heading as yaw_deg" in words, name
        assert "frame fixed" not in words, name
    core = contract.core().casefold()
    assert core.index("reports it") < core.index("it is the origin"), "the origin belongs to the estimated pose, after the reported one"
    assert "the first look too" in core


@pytest.mark.parametrize("recorded", [False, True])
def test_the_core_names_no_harness_and_no_setting_and_no_tool_that_is_gone(recorded):
    text = contract.core(recorded).casefold()
    for word in (*FORBIDDEN_IN_THE_CORE, "attach", "vacuum", "drone", "warehouse", "kitchen"):
        assert word not in text, word


def test_the_core_teaches_the_four_tools_and_what_to_write_and_every_field_it_names_is_a_real_one():
    """It teaches setup once, the pose, what to write each dump, free, not_seen and view for a second look. Whatever it names as a
    field must be a tool or a property of a schema, so a renamed field cannot leave the core teaching a call that is refused."""
    text = contract.core()
    fields = ("remember", "recall", "view", "forget", "setup", "files", "pose", "free", "not_seen", "look", "looks", "distance",
              "as_of", "same", "different")
    real = {key for tool in contract.TOOLS.values() for key, _ in schema_names(tool["input_schema"])} | set(contract.TOOLS)
    assert [word for word in fields if word not in text] == [] and [word for word in fields if word not in real] == []
    assert "handle" in text and "unchanged things need nothing" in text.casefold()


def test_the_fixed_footprint_stays_under_its_ceiling():
    """The definitions and the core are re-read on every model request (TROUBLESHOOT-ROUND-1 3.2, LEDGER-AND-MENTAL-MAP §4)."""
    entries, core = listed_size()
    assert entries + core <= FOOTPRINT_MAX, f"{entries} + {core} characters of {FOOTPRINT_MAX} allowed"


NUMERIC_BOUNDS = ("minimum", "maximum", "exclusiveMinimum", "exclusiveMaximum", "maxItems", "minLength", "maxLength", "maxProperties")
STRUCTURE = ("minItems", "minProperties")


@pytest.mark.parametrize("name", TOOL_NAMES)
def test_the_wire_view_keeps_every_field_type_enum_required_key_and_structural_rule_and_states_no_numeric_bound(name):
    full, wire = contract.TOOLS[name]["input_schema"], contract.tools()[TOOL_NAMES.index(name)]["input_schema"]
    wired = dict(nodes(wire))
    assert set(wired) == {where for where, _ in nodes(full)}
    for where, node in nodes(full):
        sent = wired[where]
        assert (sent["type"], sent.get("enum"), sent.get("required"), sent.get("description")) == \
            (node["type"], node.get("enum"), node.get("required"), node.get("description")), f"{name} {where}"
        assert set(sent.get("properties", {})) == set(node.get("properties", {})), f"{name} {where}"
        assert not set(sent) & set(NUMERIC_BOUNDS), f"{name} {where} states a numeric bound"
        assert all(sent.get(key) == node.get(key) for key in STRUCTURE), f"{name} {where} drops a minimum count"
        assert (sent.get("additionalProperties") is False) == (node.get("additionalProperties") is False), f"{name} {where}"
    assert wire["additionalProperties"] is False and wire.get("required") == full.get("required")


def test_the_wire_view_is_a_copy_and_the_checked_schema_keeps_every_bound():
    contract.tools()[1]["input_schema"]["properties"]["limit"]["type"] = "changed"
    assert contract.TOOLS["recall"]["input_schema"]["properties"]["limit"] == {"type": "integer", "minimum": 1, "maximum": contract.LIMIT_MAX}
    assert contract.tools()[1]["input_schema"]["properties"]["limit"] == {"type": "integer"}


@pytest.mark.parametrize("arguments, where", [
    ({"seen": [{"id": "new", "kind": "mug", "confidence": 1.5}]}, "seen[0].confidence"),
    ({"seen": [{"id": "new", "kind": "mug", "at": {"x": 1e9, "y": 0}}]}, "seen[0].at.x"),
    ({"seen": [{"id": "new", "kind": "mug", "at": {"lat": 91, "lon": 0}}]}, "seen[0].at.lat"),
    ({"seen": [{"id": "new", "kind": "m" * 81}]}, "seen[0].kind"),
    ({"seen": [{"id": f"x{n}"} for n in range(51)]}, "seen"),
    ({"note": "n" * 2001}, "note")])
def test_a_bound_the_wire_view_leaves_out_is_still_refused_and_named(memory, arguments, where):
    with pytest.raises(LociError) as refused:
        memory.remember(arguments)
    assert refused.value.code == "invalid_field" and refused.value.where == where and refused.value.allowed


def wire_node(tool: str, path: str) -> dict[str, Any]:
    """The node of the wire schema at a dotted path; `[]` steps into a list's items."""
    node = contract.tools()[TOOL_NAMES.index(tool)]["input_schema"]
    for step in path.split("."):
        node = node["properties"][step[:-2]]["items"] if step.endswith("[]") else node["properties"][step]
    return node


@pytest.mark.parametrize("arguments, path, signal", [
    ({"seen": [{"id": "new", "kind": "mug", "connects": []}]}, "seen[].connects", ("minItems", 1)),
    ({"seen": [{"id": "new", "kind": "door", "blocks": []}]}, "seen[].blocks", ("minItems", 1)),
    ({"not_seen": [{"in": "kitchen", "kinds": []}]}, "not_seen[].kinds", ("minItems", 1)),
    ({"seen": [{"id": "new", "kind": "mug", "size_m": {}}]}, "seen[].size_m", ("minProperties", 1)),
    ({"seen": [{"id": "new", "kind": "mug", "at": {"x": 1, "y": 2, "bearing_deg": 3}}]}, "seen[].at", ("additionalProperties", False)),
    ({"seen": [{"id": "new", "kind": "mug", "size_m": {"w": 1, "x": 2}}]}, "seen[].size_m", ("additionalProperties", False)),
    ({"seen": [{"id": "new", "kind": "mug", "tags": ["red"]}]}, "seen[]", ("additionalProperties", False)),
    ({"not_seen": [{"in": "kitchen", "since": 1}]}, "not_seen[]", ("additionalProperties", False)),
    ({"not_seen": [{"near": {"x": 1, "y": 2, "bearing_deg": 3}, "radius_m": 1}]}, "not_seen[].near", ("additionalProperties", False))])
def test_a_call_the_server_refuses_for_its_shape_is_ruled_out_on_the_wire(memory, arguments, path, signal):
    """The agent sees only the wire view: a shape that is refused (an empty list or object, an unknown nested key) must be
    visible there, or the lean view invites calls that fail and an experiment counts the refusals."""
    with pytest.raises(LociError):
        memory.remember(arguments)
    key, value = signal
    assert wire_node("remember", path)[key] == value, f"remember {path} does not say {signal}"


def test_the_remember_example_is_a_call_loci_takes_as_it_stands(tmp_path):
    """One realistic call teaches the nested fields better than prose; it must stay one the real tool accepts without a rewrite."""
    example = json.loads(contract.TOOLS["remember"]["description"].split("Example: ", 1)[1])
    folder = tmp_path / "frames"
    folder.mkdir()
    for name in example["files"]:
        (folder / name).write_bytes(b"\xff\xd8\xff" + name.encode())
    with loci.open(tmp_path / "example-place", files=folder) as place:
        reply = place.remember(example)
    assert "Normalized" not in reply.text and "normalized" not in reply.data and len(reply.data["handles"]) == len(example["seen"])


def test_install_lines_use_the_git_url_and_one_home_folder():
    assert set(contract.INSTALL) == {"claude", "codex"}
    for host, line in contract.INSTALL.items():
        words = shlex.split(line)
        assert words[:4] == [host, "mcp", "add", "loci"] and words[4] == "--" and words[5:7] == ["uvx", "--from"]
        assert words[7] == "loci[mcp] @ git+https://github.com/DanMcInerney/loci"
        assert words[8:] == ["loci", "serve", "~/.loci/home"]


def test_a_union_of_object_and_string_lists_the_object_first_so_a_client_keeping_one_type_keeps_the_properties():
    """Review B4: a client that keeps only the first type of a union would drop an object's properties."""
    remember = contract.REMEMBER["properties"]
    assert remember["pose"]["type"] == ["object", "string"] and remember["sensor"]["type"] == ["object", "string"]
    assert "properties" in remember["pose"] and "additionalProperties" in remember["sensor"]


def test_a_frame_and_a_sensor_are_named_by_one_pattern_and_map_and_wgs84_are_defined_once():
    from loci import annotate, capture
    assert annotate.NAME is claims.NAME and capture.NAME is claims.NAME and claims.NAME.match("floor2.a-b_c")
    assert not claims.NAME.match("a b") and not claims.NAME.match("x" * 41)
    for module in (annotate, capture):
        assert not hasattr(module, "FRAME") and not hasattr(module, "DEFAULT_FRAME") and getattr(module, "WGS84", claims.WGS84) is claims.WGS84
    source = " ".join(Path(module.__file__).read_text(encoding="utf-8") for module in (annotate, capture))
    assert '"map"' not in source.replace('"frame": "map"', "") and '"wgs84"' not in source


def test_every_error_code_is_documented_with_a_meaning_a_place_and_what_is_allowed():
    assert set(contract.ERRORS) == set(ERROR_CODES)
    for code, row in contract.ERRORS.items():
        assert set(row) == {"meaning", "where", "allowed"}, code
        assert all(isinstance(text, str) and text for text in row.values()), code


def test_every_error_code_the_code_raises_is_documented():
    """A code raised in `src/loci` and missing from `contract.ERRORS` reaches an agent with no meaning, place or allowed list."""
    raised = set()
    for module in sorted((Path(contract.__file__).parent).glob("*.py")):
        for node in ast.walk(ast.parse(module.read_text(encoding="utf-8"))):
            if isinstance(node, ast.Call) and getattr(node.func, "id", getattr(node.func, "attr", None)) == "LociError" and node.args                     and isinstance(node.args[0], ast.Constant) and isinstance(node.args[0].value, str):
                raised.add(node.args[0].value)
    assert raised and raised <= set(contract.ERRORS), f"undocumented: {sorted(raised - set(contract.ERRORS))}"
    assert "unsupported_schema" in raised, "the sweep found the code that was once missing"


def test_every_number_a_call_can_hold_has_a_floor_and_a_ceiling_so_no_value_can_overflow_the_arithmetic():
    """sigma_m 1e160 once poisoned a place. Every number is bounded in the schema: metres by MAX_M, headings by MAX_TURN_DEG
    (an unwrapped yaw may run past one turn), the heading doubt by MAX_DEG."""
    unbounded = []
    for name, schema in schemas().items():
        for where, node in nodes(schema):
            if node["type"] == "number":
                low = node.get("minimum", node.get("exclusiveMinimum"))
                if low is None or "maximum" not in node:
                    unbounded.append(f"{name} {where}")
    assert not unbounded, unbounded
    remember = contract.TOOLS["remember"]["input_schema"]["properties"]
    position = remember["seen"]["items"]["properties"]["at"]["properties"]
    for key in ("x", "y", "z", "alt", "ahead_m", "left_m", "up_m"):
        assert (position[key]["minimum"], position[key]["maximum"]) == (-contract.MAX_M, contract.MAX_M), key
    assert (position["sigma_m"]["minimum"], position["sigma_m"]["maximum"]) == (0, contract.MAX_M)
    pose = remember["pose"]["properties"]
    assert (pose["yaw_deg"]["maximum"], pose["compass_deg"]["minimum"], pose["yaw_sigma_deg"]["maximum"]) ==         (contract.MAX_TURN_DEG, -contract.MAX_TURN_DEG, contract.MAX_DEG)
    assert remember["seen"]["items"]["properties"]["size_m"]["properties"]["r"]["maximum"] == contract.MAX_M
