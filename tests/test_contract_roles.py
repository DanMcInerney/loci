"""The two roles of the contract (AFTER-THE-KILL-RULE §10.1): the default role (stage 1's tools and core, for an agent that records its
own looks) is unchanged, and the recorded role (the agent's server of a loop that records the looks) is stage 1's `remember` without
what the loop records, with the stage 1b gate's lean texts, at the footprint the gate measured. The structural rules every schema keeps,
in both roles, are in test_contract.py."""
from __future__ import annotations

import hashlib
import json
from typing import Any

import pytest
from contract_kit import TOOL_NAMES, listed_size, nodes, schema_names

from loci import contract
from loci.errors import LociError

RECORDED_FOOTPRINT_MAX = 7_465  # characters, measured as test_contract.FOOTPRINT_MAX is: the recorded tools and core (6,230 + 1,235)
#                                 8 November 2026, PAY-PER-CHANGE: `still` and what a summary needs, owner's decision, STORE §12 (was 7,057: the map form; 6,851: the gate)
DEFAULT_ROLE_DIGEST = "699c435083242839bfc0bb7c15263dd9b2dc20b093ef7a93fe2483f0627d084d"       # of the blob below, taken on 8 November 2026 (`looks.near` takes `{id}`, paid for by 20 characters cut from the texts: `stated once;`, `remembered` to `known`, `a world time` to `world time`; before: f516fbaa...; before that `still`, and forget's text: the run's id is in detail; and 7 November 2026, the map form and `context`)
RECORDING = {"files", "sensor", "time", "setup", "mounts", "pose", "context"}


def test_the_default_role_is_stage_1s_tools_and_core_byte_for_byte():
    """`--recorded` is a second role beside the default, which an agent that records its own looks (and every place and benchmark made
    before 1b) relies on as it was: the four tools as sent, their checked schemas and the core. A deliberate change to the default
    role's text or schema moves this digest on purpose, in the same commit; an accident of the recorded role's work cannot."""
    blob = json.dumps({"tools": contract.tools(), "core": contract.core(), "full": {n: t["input_schema"] for n, t in contract.TOOLS.items()}},
                      sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    assert hashlib.sha256(blob.encode("utf-8")).hexdigest() == DEFAULT_ROLE_DIGEST


def test_the_recorded_remember_is_stage_1s_without_what_the_loop_records_and_requires_look():
    recorded = contract.TOOLS_RECORDED["remember"]["input_schema"]
    assert set(contract.REMEMBER["properties"]) - set(recorded["properties"]) == RECORDING | {"detail"}
    assert set(recorded["properties"]) == {"look", "region", "seen", "free", "not_seen", "still", "same", "different", "note"}
    assert recorded["required"] == ["look"] and recorded["additionalProperties"] is False
    assert all(recorded["properties"][key] == contract.REMEMBER["properties"][key] for key in recorded["properties"])
    assert "required" not in contract.REMEMBER, "the default role's look stays optional: a call with files makes a look"


def test_the_recorded_role_keeps_stage_1s_recall_view_and_forget_schemas_without_detail_and_forgets_claim_and_the_same_four_tools_in_order():
    """The recorded role does not offer `detail` on any tool, nor `claim` on forget (a c- id is in detail only); everything else is stage 1's."""
    assert list(contract.TOOLS_RECORDED) == TOOL_NAMES
    for name, dropped in (("recall", {"detail"}), ("view", {"detail"}), ("forget", {"detail", "claim"})):
        recorded, default = contract.TOOLS_RECORDED[name]["input_schema"], contract.TOOLS[name]["input_schema"]
        assert recorded == {**default, "properties": {key: node for key, node in default["properties"].items() if key not in dropped}}, name
    assert all("detail" not in tool["input_schema"]["properties"] for tool in contract.tools(recorded=True))
    assert all("detail" in tool["input_schema"]["properties"] for tool in contract.tools())
    forget = contract.TOOLS_RECORDED["forget"]["description"]
    assert forget != contract.TOOLS["forget"]["description"] and "detail" not in forget and "claim" not in forget
    assert "observation (a look as k23, file or r- id" in forget, "the agent names the look it annotated: it has no run ids without detail"
    assert [tool["name"] for tool in contract.tools(recorded=True)] == TOOL_NAMES
    assert all(tool["meta"] == {"anthropic/alwaysLoad": True} for tool in contract.tools(recorded=True))


def shallow(node: dict[str, Any]) -> dict[str, Any]:
    """A schema node without its children."""
    return {key: value for key, value in node.items()
            if key not in ("properties", "items") and not (key == "additionalProperties" and isinstance(value, dict))}


def test_the_recorded_wire_view_is_stage_1s_for_every_field_it_keeps_and_sends_not_seen_near_as_a_bare_object():
    """§10.1: nothing else about the wire view differs; `near`'s position fields are still checked by the server (the test below)."""
    stage_1 = dict(nodes(contract.tools()[0]["input_schema"]))
    sent = dict(nodes(contract.tools(recorded=True)[0]["input_schema"]))
    near = "$.not_seen[].near"
    assert sent[near] == {"type": "object"}
    kept = {where for where in stage_1 if (where == "$" or not where.startswith(tuple(f"$.{key}" for key in (*RECORDING, "detail"))))
            and not where.startswith(near + ".")}
    assert set(sent) == kept
    for where in kept - {"$", near}:
        assert shallow(sent[where]) == shallow(stage_1[where]), where
    assert shallow(sent["$"]) == {**shallow(stage_1["$"]), "required": ["look"]}


@pytest.mark.parametrize("near, where, code", [({"x": 1e9, "y": 0}, "not_seen[0].near.x", "invalid_field"),
                                                ({"x": 1, "bearing_deg": 3}, "not_seen[0].near.bearing_deg", "unknown_field")])
def test_the_recorded_role_checks_the_whole_position_of_a_not_seen_near_though_the_wire_sends_a_bare_object(recorded_memory, near, where, code):
    """The agent sees `near` as a bare object, and a call that breaks a bound or names a key it was never sent is refused, and the
    refusal names it."""
    with pytest.raises(LociError) as refused:
        recorded_memory.remember({"look": "r-1", "not_seen": [{"near": near, "radius_m": 1}]})
    assert (refused.value.code, refused.value.where) == (code, where)


def test_the_recorded_wire_view_is_a_copy():
    contract.tools(recorded=True)[0]["input_schema"]["properties"]["look"]["type"] = "changed"
    assert contract.tools(recorded=True)[0]["input_schema"]["properties"]["look"] == {"type": "string"}


def test_the_recorded_role_stays_within_its_measured_footprint():
    """The stage 1b check against `tape` rested on the recorded tools and core costing 1,247 tokens over `none` (AFTER-THE-KILL-RULE §5,
    6,851 characters). The map form raised it to 7,057 on 7 November 2026 and `still` to 7,465 on 8 November by the owner's
    decisions without a new paid gate (STORE §12; LMM-PLAN's P0 probe is written, not run), so that gate's result no longer covers this role. Any text or schema field added to the
    recorded role raises the cost of every request of the agent: raise this number only with a decision recorded in STORE §12."""
    entries, core = listed_size(recorded=True)
    assert entries + core <= RECORDED_FOOTPRINT_MAX, f"{entries} + {core} characters of {RECORDED_FOOTPRINT_MAX} allowed"


def test_the_recorded_remember_text_defines_every_field_it_lists_that_a_name_alone_does_not_explain():
    """`region.` once stood in the text with no words: an agent cannot know it is the space it is in. The gate's text was shortened
    elsewhere to pay for the definition (the footprint test above holds the total)."""
    text = contract.TOOLS_RECORDED["remember"]["description"]
    assert "region: the space you are in" in text and "look (required)" in text and "1-sigma" in text


def test_the_documented_empty_observation_list_is_true_in_both_roles():
    """`ERRORS` is one static table for two roles: what it lists first is taken by both, and what it says only the default role takes is
    a field of the default `remember` and not of the recorded one."""
    allowed = contract.ERRORS["empty_observation"]["allowed"]
    both, extra = allowed.split("(the default role also takes ")
    default, recorded = set(contract.REMEMBER["properties"]), set(contract.REMEMBER_RECORDED["properties"])
    listed = {"seen", "free", "not_seen", "still", "same", "different", "note", "region"}
    only = {"files", "pose", "setup", "mounts", "context"}
    assert {word for word in both.replace(",", " ").split() if word != "or"} == listed and listed <= default & recorded
    assert only <= default and not only & recorded and all(word in extra for word in only)


def test_the_recorded_core_teaches_the_annotation_fields_and_every_field_it_names_is_a_real_one_of_that_role():
    """The recorded agent annotates a look the loop recorded: its core names the fields it may use, each a property of the recorded
    schemas, and never tells it to state what the loop records (the setup, the files, the mounts)."""
    text = contract.core(recorded=True)
    fields = ("remember", "recall", "view", "forget", "free", "not_seen", "still", "note", "sigma_m", "as_of", "distance", "looks", "same", "different")
    real = {key for tool in contract.TOOLS_RECORDED.values() for key, _ in schema_names(tool["input_schema"])} | set(contract.TOOLS_RECORDED)
    assert [word for word in fields if word not in text] == [] and [word for word in fields if word not in real] == []
    assert [word for word in ("setup", "files", "mounts") if word in text] == []
    assert "handle" in text and "unchanged things need nothing" in text.casefold()
