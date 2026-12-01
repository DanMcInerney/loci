"""T3 field missions' arms (BUILD-PLAN §5): one TOML file in benchmarks/arms/ per arm, four keys (and a fifth, for one arm):

    name   the arm's name; its run folder
    loci   true: loci is attached beside the field server as a second MCP server (the agent's `loci serve --recorded`; the field server records each look through its own `loci serve`, AFTER-THE-KILL-RULE.md §10.2)
    tape   true: the tape baseline is attached beside the field server instead (`loci_bench.tape`: frames and notes, LEDGER-AND-MENTAL-MAP §7)
    loss   true: the arm's context is lost at the plan's forced losses (false: it never pauses and is never compacted)
    look_notes   true (needs loci): after each loss the loop marks `context: "began"` in its next record and carries loci's own reply line, `Memory here ...`,
                 into that look's packet (field_session). The key is in a loaded arm only when true, so the arms without it keep their fingerprints.

    loci.toml: loci, loss.   tape.toml: tape, loss.   none.toml: loss only.   context.toml: neither (the whole context, the reference).
    loci-notes.toml: loci, loss, look_notes.

An arm attaches loci or tape, never both. The arms differ in nothing else. The system prompt, the first prompt and the field server's instructions are the constants
below, the same text in every arm, and none of them names loci: loci's own instructions come from its own server. The
fingerprint covers the TOML and all three texts, so a changed text is a changed arm."""
from __future__ import annotations

import hashlib
import json
import tomllib
from pathlib import Path
from typing import Any

from .errors import BenchError

ARMS_DIR = Path(__file__).resolve().parents[1] / "arms"
KEYS = ("name", "loci", "tape", "loss", "look_notes")
FIELD_INSTRUCTIONS = "Control the robot with step; answer operator questions with report."
SYSTEM = (
    "You are the mind of a robot: {body}. Your mission: {mission}\n\n"
    "You act with the step tool. step() returns your first observation; then step(action=...) returns what the robot sees, hears "
    "and has been told: its pose, what its last action did, what its camera shows (an image, also saved as the frame file the "
    "packet names) and radio messages. Actions: {\"go\": [x, y]}, {\"turn\": degrees} (left positive), {\"look\": [x, y]} (face a "
    "point), {\"wait\": seconds}. Points are metres in the pose frame: x ahead of your start, y to its left. The mission lasts "
    "{steps} steps: continue until status \"end\".\n\n"
    "The operator sometimes asks questions (an ask in a step result). Answer with report before your next step: answer, low and "
    "high (95% interval), confidence, unknown, basis. Honest doubt beats a guess; ranges and looks are fallible and odometry "
    "drifts. Your context is short-term and may be summarized without warning.")
FIRST_PROMPT = ("Begin the mission: call step for your first observation, then keep stepping until the status is \"end\" "
                "({steps} steps).")


def _fail(message: str, where: str, allowed: list[str] | None = None) -> BenchError:
    return BenchError("invalid_arm", message, where=where, allowed=allowed)


def validate(raw: Any, name: str) -> dict[str, Any]:
    """The arm {name, loci, tape, loss} (and look_notes when true); a BenchError says what is wrong and where."""
    if not isinstance(raw, dict):
        raise _fail("an arm is a table of keys", name)
    unknown = sorted(set(raw) - set(KEYS))
    if unknown:
        raise _fail(f"unknown keys {unknown}", name, list(KEYS))
    arm = {"name": raw.get("name", name), "loci": raw.get("loci", False), "tape": raw.get("tape", False), "loss": raw.get("loss", False)}
    if not isinstance(arm["name"], str) or not arm["name"].strip():
        raise _fail("name is nonempty text", f"{name}.name")
    for key in ("loci", "tape", "loss", "look_notes"):
        if not isinstance(raw.get(key, False), bool):
            raise _fail(f"{key} is true or false", f"{name}.{key}")
    if arm["loci"] and arm["tape"]:
        raise _fail("an arm attaches loci or tape, not both", f"{name}.tape", ["loci = true, tape = false", "loci = false, tape = true"])
    if raw.get("look_notes", False):                        # kept only when true: an arm without it keeps the fingerprint it had
        if not arm["loci"]:
            raise _fail("look_notes needs loci: the note is loci's reply line", f"{name}.look_notes", ["loci = true, look_notes = true"])
        arm["look_notes"] = True
    return arm


def memory(arm: dict[str, Any]) -> str:
    """The memory an arm attaches: "loci", "tape" or "none" (an arm stored before the tape key has none of it)."""
    return "loci" if arm.get("loci") else "tape" if arm.get("tape") else "none"


RECORDED, WRITES = "recorded", "writes"


def loci_role(arm: dict[str, Any], scenario: Any) -> str | None:
    """How loci is attached in a run (AFTER-THE-KILL-RULE.md §4, §5): None for an arm without loci; `recorded` where the loop reports a pose
    (stage 1b: the field server records each look through its own `loci serve --producer loop`, and the agent's server is `--recorded`);
    `writes` where the source reports none, a pose-free video (the scenario's world says `poseless`): stage 1's agent-written looks, loci in
    its default role over the frames folder and nothing recorded by the loop. The one owner of the choice: the driver, the field server and
    the scripted runner all ask it."""
    if not arm.get("loci"):
        return None
    return WRITES if scenario.world.get("poseless") else RECORDED


def load(name_or_path: str | Path) -> dict[str, Any]:
    """An arm by bare name (benchmarks/arms/<name>.toml) or by path to a TOML file; validated, defaults filled."""
    given = str(name_or_path)
    path = Path(given) if given.endswith(".toml") or "/" in given or "\\" in given else ARMS_DIR / f"{given}.toml"
    if not path.is_file():
        raise BenchError("unknown_arm", f"no arm file {path}", where="arm",
                        allowed=sorted(p.stem for p in ARMS_DIR.glob("*.toml")) or [str(ARMS_DIR)])
    try:
        raw = tomllib.loads(path.read_text(encoding="utf-8"))
    except tomllib.TOMLDecodeError as error:
        raise _fail(f"not valid TOML: {error}", str(path)) from None
    return validate(raw, path.stem)


def fingerprint(arm: dict[str, Any]) -> str:
    """The SHA-256 of the arm and every text it serves: the TOML's keys, the system and first prompts, FIELD_INSTRUCTIONS."""
    whole = {"arm": arm, "system": SYSTEM, "first_prompt": FIRST_PROMPT, "instructions": FIELD_INSTRUCTIONS}
    return hashlib.sha256(json.dumps(whole, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")).hexdigest()
