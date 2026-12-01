"""The field arms (field_arms; BUILD-PLAN §5): four TOML files of four keys, one fixed text for every arm, and a fingerprint that
changes if and only if the arm or a text it serves does."""
from __future__ import annotations

import re

import pytest

from loci_bench import field_arms, field_mcp
from loci_bench.errors import BenchError
from loci_bench.field_types import INSTRUCTIONS_LIMIT

NAMES = ("context", "loci", "loci-notes", "none", "tape")


# the fingerprints the four arms had before `look_notes` existed (SHA-256 of the arm and the texts it serves, 7 November 2026, commit 33c735b):
# a changed one is a changed arm, and a paid comparison against an old output would no longer pair
FINGERPRINTS = {"loci": "ff2de2d68028dd2ce036816344d0a212b4e766c71ebbf20c98defe2d4134593d",
                "tape": "76ec44b5324193f0a2916c9b4f97ea20bf0d1f136cf72396ec49cb4924ac295c",
                "none": "91df07bd4ef600bb47184386ed91a31ac40c30cd809cc8fea5f4b603a7e8c2f4",
                "context": "dc86212d2301ae1ae1a66a928f09f9311edc2713780729ffdefe0da0eef1f15c"}


def test_the_arms_are_configured_as_the_design_says():
    """loci: loci attached, context lost. loci-notes: that, and the loop marks each restart and carries loci's reply line. tape: the
    frames-and-notes baseline attached, context lost. none: nothing attached, context lost. context: nothing attached, never lost. Notes
    and the summary variants are gone."""
    assert sorted(p.stem for p in field_arms.ARMS_DIR.glob("*.toml")) == list(NAMES)
    arms = {name: field_arms.load(name) for name in NAMES}
    assert arms == {"loci": {"name": "loci", "loci": True, "tape": False, "loss": True},
                    "loci-notes": {"name": "loci-notes", "loci": True, "tape": False, "loss": True, "look_notes": True},
                    "tape": {"name": "tape", "loci": False, "tape": True, "loss": True},
                    "none": {"name": "none", "loci": False, "tape": False, "loss": True},
                    "context": {"name": "context", "loci": False, "tape": False, "loss": False}}
    assert {name: field_arms.memory(arm) for name, arm in arms.items()} == {"loci": "loci", "loci-notes": "loci", "tape": "tape", "none": "none",
                                                                            "context": "none"}


def test_an_arm_without_look_notes_keeps_the_fingerprint_it_had_and_look_notes_makes_another_arm():
    """The four arms that existed before `look_notes` hash to the digests recorded when it was added (the key is in a loaded arm only
    when true), so outputs measured before still pair; the key is part of an arm's identity."""
    assert {name: field_arms.fingerprint(field_arms.load(name)) for name in FINGERPRINTS} == FINGERPRINTS
    loci, notes = field_arms.load("loci"), field_arms.load("loci-notes")
    assert field_arms.fingerprint(notes) not in FINGERPRINTS.values()
    assert field_arms.fingerprint({**loci, "look_notes": True}) != field_arms.fingerprint(loci)


def test_loci_is_recorded_where_the_source_reports_a_pose_and_written_by_the_agent_where_it_reports_none():
    """AFTER-THE-KILL-RULE §4, §5 in one place: an arm with loci over a source with a pose gets the recorded role (the loop records, the agent
    annotates); over a pose-free source (the scenario's world says `poseless`) the agent writes its looks, as in stage 1; an arm without loci
    has no role whatever the source. Regression caught: the choice made in two places that drift apart (the loop recording where the agent's
    server cannot take a pose, or neither recording)."""
    from loci_bench.field_types import Scenario

    def source(**world) -> Scenario:
        return Scenario(template="t", seed=1, steps=4, mission="m", body="b", robot={}, world=world)

    loci, tape = field_arms.load("loci"), field_arms.load("tape")
    assert field_arms.loci_role(loci, source()) == field_arms.RECORDED == "recorded"
    assert field_arms.loci_role(loci, source(source="recorded", poseless=True)) == field_arms.WRITES == "writes"
    assert field_arms.loci_role(loci, source(source="recorded")) == field_arms.RECORDED
    assert field_arms.loci_role(tape, source(poseless=True)) is None and field_arms.loci_role(field_arms.load("none"), source()) is None


def test_no_text_an_agent_reads_from_the_field_side_names_loci():
    """The system prompt, the first prompt, the field server's instructions and its tool descriptions are the same in every arm
    and say nothing of loci: loci's own instructions come from its own server."""
    texts = [field_arms.SYSTEM, field_arms.FIRST_PROMPT, field_arms.FIELD_INSTRUCTIONS, field_mcp.instructions(),
             *(description for _, description, _ in field_mcp.tools())]
    assert texts and not [t for t in texts if re.search(r"\bloci\b|\bremember\b|\brecall\b|\battach\b", t, re.IGNORECASE)]
    assert len(field_arms.FIELD_INSTRUCTIONS) <= INSTRUCTIONS_LIMIT and all(len(d) <= INSTRUCTIONS_LIMIT for _, d, _ in field_mcp.tools())


def test_the_system_prompt_describes_what_the_camera_shows_without_detections():
    """The packet carries an image (also saved as the frame file it names), not detections; the placeholders are the ones the driver
    fills."""
    assert "an image, also saved as the frame file the packet names" in field_arms.SYSTEM
    assert "detections" not in field_arms.SYSTEM
    assert set(re.findall(r"\{(\w+)\}", field_arms.SYSTEM)) == {"body", "mission", "steps"}
    assert set(re.findall(r"\{(\w+)\}", field_arms.FIRST_PROMPT)) == {"steps"}


def test_the_fingerprint_changes_if_and_only_if_the_arm_or_a_served_text_changes(monkeypatch):
    """The same arm has the same fingerprint, another arm another, and a changed system prompt, first prompt or field instructions a
    changed one."""
    loci, none = field_arms.load("loci"), field_arms.load("none")
    base = field_arms.fingerprint(loci)
    assert base == field_arms.fingerprint(field_arms.load("loci")) and base != field_arms.fingerprint(none)
    assert base != field_arms.fingerprint({**loci, "loss": False})
    for constant in ("SYSTEM", "FIRST_PROMPT", "FIELD_INSTRUCTIONS"):
        with monkeypatch.context() as patch:
            patch.setattr(field_arms, constant, getattr(field_arms, constant) + " x")
            assert field_arms.fingerprint(loci) != base, constant


def test_an_arm_by_path_is_validated_and_named_by_its_own_name(tmp_path):
    """A TOML path loads like a bare name; `name` defaults to the file's stem; the keys are checked."""
    path = tmp_path / "variant.toml"
    path.write_text("loci = true\nloss = true\n", encoding="utf-8")
    assert field_arms.load(path) == {"name": "variant", "loci": True, "tape": False, "loss": True}


def test_look_notes_defaults_to_false_and_is_left_out_of_an_arm_that_says_false(tmp_path):
    """An arm without `look_notes`, or with it false, is the arm it always was: the key is not in the loaded arm, so its fingerprint is the
    one of an arm that never had the key."""
    path = tmp_path / "variant.toml"
    path.write_text("loci = true\nloss = true\nlook_notes = false\n", encoding="utf-8")
    assert field_arms.load(path) == {"name": "variant", "loci": True, "tape": False, "loss": True} == {**field_arms.load("loci"), "name": "variant"}


@pytest.mark.parametrize(("text", "where"), [("loci = 1\n", "x.loci"), ("loss = \"yes\"\n", "x.loss"), ("memory = \"loci\"\n", "x"),
                                             ("name = \"\"\n", "x.name"), ("notes = true\n", "x"),
                                             ("look_notes = true\n", "x.look_notes"),
                                             ("tape = true\nlook_notes = true\nloss = true\n", "x.look_notes"),
                                             ("loci = true\nlook_notes = \"yes\"\n", "x.look_notes")])
def test_a_bad_arm_says_where_and_what_is_allowed(tmp_path, text, where):
    """An unknown key (the old `memory`), a non-boolean flag, an empty name or an arm that attaches both memories is an invalid_arm that says
    where."""
    path = tmp_path / "x.toml"
    path.write_text(text, encoding="utf-8")
    with pytest.raises(BenchError) as raised:
        field_arms.load(path)
    assert raised.value.code == "invalid_arm" and raised.value.where == where


def test_look_notes_is_refused_at_prepare_over_a_source_with_no_pose_and_accepted_over_one_with_a_pose(tmp_path):
    """The note is loci's reply to the loop's look, and a pose-free source has no loop (the agent writes its looks): `look_notes` over
    one is an invalid_arm that says where, before any folder is made; over a source with a pose the run is prepared and its arm.json
    keeps the key the session reads."""
    import json

    from loci_bench import field_entry
    from loci_bench.field_types import Scenario

    def source(**world) -> Scenario:
        return Scenario(template="t", seed=1, steps=4, mission="m", body="b", robot={}, world=world)

    notes = field_arms.load("loci-notes")
    with pytest.raises(BenchError) as raised:
        field_entry.prepare(tmp_path / "video", source(poseless=True), notes)
    assert raised.value.code == "invalid_arm" and raised.value.where == "loci-notes.look_notes" and not (tmp_path / "video").exists()
    run = field_entry.prepare(tmp_path / "posed", source(), notes)
    assert json.loads((run / "arm.json").read_text(encoding="utf-8")) == notes
    plain = field_entry.prepare(tmp_path / "plain", source(), field_arms.load("loci"))
    assert "look_notes" not in json.loads((plain / "arm.json").read_text(encoding="utf-8"))


def test_an_unknown_arm_lists_the_arms_there_are():
    with pytest.raises(BenchError) as raised:
        field_arms.load("notes")
    assert raised.value.code == "unknown_arm" and raised.value.allowed == list(NAMES)
