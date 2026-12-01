"""The reference, generated from the code so it cannot drift: the tools and their fields, the core text, the claim vocabulary,
the error codes and the limits. `loci describe --markdown` prints it; docs/reference.md is this output, and a test keeps
them equal."""
from __future__ import annotations

import json
from collections.abc import Iterator
from typing import Any

from . import claims, contract, hooks
from .validation import describe

NOTES = {
    "remember": "Reply: one text line, the look by the names of its files (its id too when it has no file or another look holds a "
                "name), then the new handles (with their `seen` index), the changes "
                "and up to 3 believed things in the look's cones that the call did not mention (occlusion unknown); a `Still over` (what a `still` held), made-from-names, "
                "`Normalized:`, view-frame, hints and conflicts line only when they apply. With `detail: true` its data "
                "(`observation`, `look`, `time`, `recorded_at`, `files` (`name`, `evidence`), `handles`, `created`, `changes`, "
                "`hints`, `conflicts`, `in_cone`; `normalized` when loci rewrote the call or left a pair out, `view_frame` when "
                "relative positions were kept in the look's view frame, `still` (`looks`, `held`, `count`, `no_view`) for a `still`). `recorded_at` is the run's last row stamp at full "
                "precision; passed back as `known_at` it shows exactly this run and what came before.",
    "recall": "Reply: one text block, and with `detail: true` its data (`form`, `now`, `items`, `more`; on a thing's own item `notes` and `notes_more`; `path`, `blocked`, `open` "
             "for a route; `inventory` for a search that found nothing or only part of its words (`total`, then `things` (`id`, `kind`, `name`) or `kinds` (`kind`, `count`) and `more_kinds`); `a`, `b`, `frame`, `centre_m`, `centre_sigma_m`, `box_m`, "
             "`box_sigma_m`, `horizontal`, `horizontal_m`, `last_seen` for a distance (3D when both things have a height, and then "
             "`horizontal_m` is the centre to centre distance along the ground; without heights `centre_m` is that distance); `target`, `state`, `looks` for looks; a look named by `id` gives `view`'s data; `normalized`). "
             "Times are UTC to the second, ages are seconds, positions are millimetres.",
    "view": "Reply: a text legend, then at most 2 image blocks (`image/jpeg`, `image/png`, `image/webp` or `image/gif`, each up to "
            "5 MiB), every file as stored, byte for byte; never `structuredContent`. Any other file, or one over the cap, is "
            "listed with its name, media type and size, and so is an image whose bytes no longer match the hash recorded when it was "
            "stored, as damaged or missing. With `detail: true` its data (`look`, `time`, `files` (`name`, `evidence`, "
            "`media_type`, `bytes`, `shown`, and `damaged` on such a file), `pose`, `views`, `annotations` (each with its `run`), `in_cone`).",
    "forget": "Reply: `observation` (this forget's own run: forget it to undo), `forgot`, `claims`; `normalized`; the recorded "
              "role's adds `kept` when it left claims it never withdraws (below).",
}
CANONICAL = ("Every tool drops a top-level `request_id`, and `remember` also takes the variants listed in docs/agents.md (a lone "
             "object where a list is meant, a `sigma_m` beside `at`, a `note` on a thing, and more); a reply lists every rewrite in "
             "`normalized` and says it in a `Normalized:` line, once a session for each kind of rewrite (the rewrite and the field it "
             "touched, whatever the value or the place in a list), then not again.")
RECORDED = ("When the loop that runs the robot records every look itself (its files, time and pose), the agent's server is started "
            "with `--recorded`: `loci serve PLACE --recorded`. The loop's own server, `loci serve PLACE --files DIR --producer loop`, "
            "offers the four tools above and takes the recording `remember`; both serve one place, and each run says which server wrote "
            "it (its `producer`). The agent's server offers the same four tools, leaner:")
RECORDED_NOTES = (
    ("`remember` has no `files`, `sensor`, `time`, `setup`, `mounts` or `pose`, and requires `look`: a recording field is "
     "`unknown_field`. Its reply starts with the look's name (the default role's says `Re-annotates` before it), names no "
     "things in the cones (`view` and `recall` with `looks` still give them), and `in_cone` in its data is empty."),
    ("`recall`, `view` and `forget` take the same fields as above, in shorter texts, and no tool lists `detail` or `forget` a `claim`: "
     "the server still checks and answers both. On the wire `remember.not_seen[].near` is a bare object; the server still checks its "
     "position fields."),
    ("`forget` withdraws only this server's own annotations, by `id`, or by `observation`: a look (a frame label, a file name or its r- id) for all it said at that look, or a forget's r- id to undo it (a `claim` is still accepted): never `loci.pose`, `loci.mounts` or "
     "`loci.setup` (what the loop recorded) and never a claim another producer wrote. It says how many it `kept`; when nothing "
     "of what it was told to forget is its own, it answers `invalid_field` and names what it does forget."))


HOOKS = ("Optional, for Claude Code and Codex. `loci describe --hooks [SERVER]` prints one JSON both read (Claude Code's settings, Codex's "
         f"`hooks.json`); SERVER is what the host calls loci. Each is an `mcp_tool` hook on that server, so it acts only in a session with loci "
         f"attached. They call `{hooks.TOOL}`, which `tools/list` never sends, with `event`:")
HOOK_NOTES = (("`SessionStart`, after a compaction: `{\"hookSpecificOutput\": {\"hookEventName\": \"SessionStart\", \"additionalContext\": ...}}`, "
               f"whose text is `{hooks.BRIEF_HEAD}` and the brief."),
              ("`PreCompact`, before one: the text below, as plain text. Claude Code adds it to what its summary follows. Codex's `PreCompact` "
               "hook cannot change the summary, and its `compact_prompt` setting is read only when Codex compacts locally."))


def _fields(schema: dict[str, Any], path: str = "", printed: dict[str, str] | None = None) -> Iterator[tuple[str, str, str]]:
    """(field, rule, description) for every property, nested ones too; a repeated object is described once."""
    printed = {} if printed is None else printed
    required = set(schema.get("required", []))
    for key, node in schema.get("properties", {}).items():
        name = f"{path}.{key}" if path else key
        rule = ("required: " if key in required else "") + describe(node)
        nested = node if node.get("properties") else node.get("items", {}) if node.get("type") == "array" else {}
        if nested.get("properties"):
            fingerprint = json.dumps(nested.get("properties"), sort_keys=True)
            if fingerprint in printed:
                yield name, rule, f"the same fields as `{printed[fingerprint]}`"
                continue
            printed[fingerprint] = name + ("[]" if nested is not node else "")
        yield name, rule, node.get("description", "")
        if nested.get("properties"):
            yield from _fields(nested, name + ("[]" if nested is not node else ""), printed)


def _cell(text: str) -> str:
    return " ".join(str(text).split()).replace("|", "\\|")


def markdown() -> str:
    lines = ["# loci reference", "", "Generated by `loci describe --markdown`. Do not edit.", "", "## Install", ""]
    lines += [f"- {host}: `{line}`" for host, line in contract.INSTALL.items()]
    lines += ["", ("`loci serve PLACE` makes PLACE when it is missing. Add `--files DIR`, the one folder `remember`'s `files` may "
                   "read, `--model M` and `--producer P` to say who writes. The four tools are the same with or without `--files`."),
              "", "## The core", "",
              "The text `loci serve` sends as its server instructions (`loci describe --core`):", "", "```text",
              contract.core(), "```", "", "## Tools", "",
              ("The rules below are what the server checks, bounds included. `tools/list` sends the same fields, types, enums, "
               "required keys and descriptions, with the minimum counts and closed objects, without the numeric bounds "
               "(`contract.wire`): a call that breaks one is refused and the refusal names it."), ""]
    for name, tool in contract.TOOLS.items():
        lines += [f"### {name}", "", "```text", tool["description"], "```", "", NOTES[name], "",
                  "| field | rule | description |", "| --- | --- | --- |"]
        lines += [f"| `{field}` | {_cell(rule)} | {_cell(text)} |" for field, rule, text in _fields(tool["input_schema"])]
        lines.append("")
    lines += [(f"Every tool also takes `detail` (true or false) in MCP: a second text block with the reply's data as compact JSON, "
               f"at most {contract.JSON_MAX} characters: a longer one loses entries from its longest lists (`trimmed` counts them; "
               "`handles`, `observation`, `recorded_at` and a recall's `form` and `now` stay), and only one no list can "
               f"shorten becomes a `{{\"cut\": true}}` note. A reply's text is at most {contract.TEXT_MAX} characters."), "",
              CANONICAL, "", "## The recorded role", "", RECORDED, "", *(f"- {note}" for note in RECORDED_NOTES), "",
              "### The recorded core", "", "`loci describe --core --recorded`:", "", "```text", contract.core(recorded=True), "```", ""]
    for name in ("remember", "recall", "view", "forget"):
        tool = contract.TOOLS_RECORDED[name]
        lines += [f"### {name} (recorded)", "", "```text", tool["description"], "```", ""]
    lines += ["## Hooks", "", HOOKS, "", *(f"- {note}" for note in HOOK_NOTES), "", "```json", json.dumps(hooks.settings(), indent=2), "```", "",
              "```text", hooks.SUMMARY, "```", ""]
    lines += ["## Claims", "",
              "What `remember` and `forget` write. Values hold what the agent said; nothing derived is stored.", "",
              "| attribute | kind | subject | value | uncertainty | written from |", "| --- | --- | --- | --- | --- | --- |"]
    lines += [f"| `{name}` | {spec['kind']} | {_cell(spec['subject'])} | `{_cell(spec['value'])}` | {_cell(spec['uncertainty'] or '-')} | "
              f"{_cell(spec['from'])} |" for name, spec in claims.ATTRIBUTES.items()]
    lines += ["", (f"Dynamics: {', '.join(claims.DYNAMICS)}. Relations: {', '.join(claims.RELATIONS)}. A thing's handle is "
                   "`slug(kind)-<hex>` (a thing made with no kind takes its name as its kind); it only identifies, and its hex part holds a letter from a to f, so a label such as `bay-0012` is a name."), "",
              "## Errors", "", "Every error is `{\"error\", \"message\", \"where\", \"allowed\"}`; over MCP it is a tool result with `is_error`.", "",
              "| code | meaning | where | allowed |", "| --- | --- | --- | --- |"]
    lines += [f"| `{code}` | {_cell(row['meaning'])} | {_cell(row['where'])} | {_cell(row['allowed'])} |"
              for code, row in contract.ERRORS.items()]
    lines += ["", "## Limits", "", f"- reply text {contract.TEXT_MAX} characters, detail JSON {contract.JSON_MAX}",
              f"- recall lists {contract.LIMIT} items by default, {contract.LIMIT_MAX} at most",
              f"- tool descriptions {contract.MAX_DESCRIPTION} characters, the core {contract.CORE_CAP}",
              f"- a file of a look {contract.FILE_MAX_BYTES // (1024 * 1024)} MiB, at most {contract.FILES_MAX} files a look",
              f"- a view returns at most {contract.VIEW_IMAGES} images, each at most {contract.VIEW_MAX_BYTES // (1024 * 1024)} MiB", ""]
    return "\n".join(lines)


def overview(recorded: bool = False) -> str:
    """`loci describe` without options: the tools offered, one line each, and the core (the recorded role's with `recorded`)."""
    lines = ["loci tools:"]
    lines += [f"  {tool['name']}: {tool['description'].split('. ', 1)[0].rstrip('.')}." for tool in contract.tools(recorded)]
    return "\n".join([*lines, "", contract.core(recorded)])
