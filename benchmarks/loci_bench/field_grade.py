"""T3 field missions' per-run grades (FIELD-MISSIONS.md §3, §6), from a run folder's journals and its transcript alone (nothing is
re-run, no place is opened). `grade(run_dir)` returns the dict below and writes it to `grades.json`.

    {"template", "seed", "arm", "memory": "loci" | "tape" | "none",
     "questions": [{"ask_id", "trigger": "fixed"|"after_loss"|"end", "step", "slot", "family", "id", "graded", "memory",
                    "answered", "valid", "score", "covered", "confidently_wrong", "unknown"}],
     "summary": {"asked", "graded", "answered", "score", "post_loss_score", "post_loss_memory", "coverage", "confidently_wrong",
                 "unknown"},
     "process": {"compactions", "compaction_log": [{"time", "trigger", "step"}],
                 "reground": [bool], "reads_after_loss": [int], "tokens_after_loss": [int],
                 "calls", "calls_by_tool": {tool: n}, "tokens", "tokens_detail": {"input", "cache_read", "cache_creation", "output"},
                 "dollars", "seconds", "waiting_steps", "invalid_reports",
                 "unsure": {"events", "read_share", "by_kind": {"target_lost"|"blocked"|"goal_change": {"events", "read_share"}}}},
     "writes": {"remember_calls", "things_per_remember", "new_share", "recall_calls", "recall_forms": {form: n}, "view_calls", "map_calls",
                "refused"},
     "outcome": {} | scout_follow {"first_seen", "in_view_share", "mean_reacquire_steps", "reacquire_steps": [int], "lost_at_end"}
                   | fetch_return {"reached_goal", "returned_to_start", "went_back"}}     # every outcome flag is 1.0 or 0.0

questions: one row per asked question, in ask order. A plan question is recorded, never graded (`graded` false, `score`
None). An ask with no valid report, or a question missing from the valid report, scores 0 and has `answered` false.
`memory` is the question row's own flag (field_questions): false for arithmetic from odometry and for a subject in view at
the ask, true otherwise; a plan has none. The `slot` pairs arms: `fixed@<step>/<family>`, `after_loss#<n>/<family>` (the n-th
post-loss ask of the run) or `end/<family>`; for a recorded task the question's id alone. `summary` means are over graded questions (unanswered ones count as 0);
`post_loss_score` is over the after-loss ones and `post_loss_memory` (the primary score) over the after-loss ones that need
memory; `coverage` is over the covered-or-not numeric answers; the shares are over graded questions.

process (the transcript, one parser for scripted and live runs; a tool is matched by the last `__` part of its name, so
`mcp__loci__recall` is `recall`): `compactions` counts `compact_boundary` events; `compaction_log` is compactions.jsonl
with the observation step the agent had last seen, from the steps.jsonl row that stamped the compaction. `reground[i]` is whether a read of memory (`recall`, `view`, `frames`, `notes` with no text) came within REGROUND_CALLS calls after
compaction i; `reads_after_loss[i]` how many successful reads came between compaction i and the next `report` (or the
next compaction), and `tokens_after_loss[i]` what they cost: the characters of the reads' results over 4. A read whose result is
an error is not a read. `calls` is the number of tool calls (`calls_by_tool` by tool). `tokens_detail` and `dollars` come from
each session's last `result` event (cumulative per session), summed over sessions: the tokens are `modelUsage` summed over its
models (it counts the compaction call that `usage` leaves out, as `total_cost_usd` does; `usage` only when a result has no
`modelUsage`), and `tokens` is the four kinds added; `seconds` is the same from `duration_ms`. `waiting_steps` counts step calls
made while an ask was pending, a "waiting" result carrying an ask the agent had already been shown (the end asks arrive as a
first "waiting" result, which is a delivery, not a wasted call); `invalid_reports` the refused reports.
`unsure` (every arm) counts the moments the templates make an agent doubt, each a step whose observation the agent was shown:
`target_lost` (scout_follow: the target was identified at step k and not at k+1 or k+2: step k+1, the first of each gap of 2+ steps),
`blocked` (a step row whose `moved` begins "blocked" or "stopped": the go fell short) and `goal_change` (the observation a radio
message carrying a `mission` came with). `read_share` is the share of events after which the agent read memory (a successful
`recall`) after the step call that delivered the observation and before its next step call (None with no event).

writes (every arm; zeros and None for an arm without loci), from the transcript's loci calls: `remember_calls`, `things_per_remember`
(the mean number of `seen` items in a remember), `new_share` (the share of those items with id "new"), `recall_calls`, `recall_forms`
(recall calls by form: the first present key of RECALL_FORMS, else "brief"), `view_calls` (view calls) and `map_calls` (those that asked the map:
`map` true in the input), `refused` (loci calls whose result was an error).

outcome (reported, never gated): scout_follow from truth `shown` (the target's name in `scenario.subjects`): the first
step it was in view, the share of later steps it was, the steps each completed loss took to reacquire (and their mean) and
whether it ended lost; fetch_return whether the robot's true pose came within REACH_M of the goal, then of the start, then of
the goal again (the goal in force, when the operator switches it)."""
from __future__ import annotations

import json
import math
import statistics
from pathlib import Path
from typing import Any

from . import field_arms, question_score
from .field_types import ARM, ASKS, COMPACTIONS, OK, PAUSE, REPORTS, RUN, SCENARIO, STEPS, TRANSCRIPT, TRUTH, WAITING, Scenario, rows

GRADES = "grades.json"
REACH_M = 2.0                                           # metres from the goal or the start that counts as there
FLOORED = ("start_distance", "target_distance", "goal_distance")   # metres: FIELD-MISSIONS.md §5 "floor 1 m"
FLOOR_M = 1.0
REGROUND_CALLS = 3                                      # a recall this soon after a compaction is a re-grounding
RECALL_FORMS = ("id", "brief", "route", "self", "distance", "looks", "changes_since", "stale", "coverage", "near", "what", "in")   # BUILD-PLAN §1.2
LOCI_TOOLS = ("remember", "recall", "view", "forget")
TAPE_TOOLS = ("frames", "notes")                        # the tape arm's (loci_bench.tape)
READ_TOOLS = ("recall", "view", "frames")               # a call that reads memory; `notes` reads when it has no text
TOKEN_CHARS = 4                                         # characters per token, for the re-grounding cost
USAGE = (("input", "inputTokens", "input_tokens"), ("cache_read", "cacheReadInputTokens", "cache_read_input_tokens"),
         ("cache_creation", "cacheCreationInputTokens", "cache_creation_input_tokens"), ("output", "outputTokens", "output_tokens"))


def short(name: Any) -> str:
    """A tool's own name: Claude Code prefixes MCP tools (`mcp__field__step`)."""
    return str(name).rsplit("__", 1)[-1]


def _asks_memory(call: dict) -> bool:
    """A call that reads memory, answered or not: a `recall`, a `view`, `frames`, or `notes` with no text."""
    return call["name"] in READ_TOOLS or (call["name"] == "notes" and not call["input"].get("text"))


def _read(call: dict, results: dict[str, dict]) -> bool:
    """A call that read memory and got an answer: `_asks_memory` and not an error."""
    found = results.get(call["id"])
    return bool(found) and not found["error"] and _asks_memory(call)


def _text(content: Any) -> str:
    if isinstance(content, str):
        return content
    return "".join(b.get("text", "") for b in content or [] if isinstance(b, dict))


def _json(text: str) -> dict:
    try:
        value = json.loads(text)
    except ValueError:
        return {}
    return value if isinstance(value, dict) else {}


def transcript(path: Path) -> dict[str, Any]:
    """One pass over a stream-json transcript: `calls` (every tool_use in order: name, input, id; Claude Code writes one
    assistant event per content block, so a call is taken once by its id), `results` (tool_use id -> {text, error}),
    `boundaries` (each compact_boundary: its metadata and `at`, how many calls came before it) and `sessions` (session id ->
    its last result event)."""
    out: dict[str, Any] = {"calls": [], "results": {}, "boundaries": [], "sessions": {}}
    ids: set[str] = set()
    if not path.is_file():
        return out
    for line in path.read_text(encoding="utf-8").splitlines():
        try:
            event = json.loads(line)
        except ValueError:
            continue
        if not isinstance(event, dict):
            continue
        kind = event.get("type")
        content = (event.get("message") or {}).get("content")
        blocks = [b for b in content if isinstance(b, dict)] if isinstance(content, list) else []
        if kind == "system" and event.get("subtype") == "compact_boundary":
            out["boundaries"].append({**(event.get("compact_metadata") or {}), "at": len(out["calls"])})
        elif kind == "assistant":
            for block in (b for b in blocks if b.get("type") == "tool_use" and b.get("id") not in ids):
                ids.add(block["id"])
                out["calls"].append({"name": short(block.get("name")), "input": block.get("input") or {}, "id": block["id"]})
        elif kind == "user":
            for block in (b for b in blocks if b.get("type") == "tool_result"):
                out["results"][block.get("tool_use_id")] = {"text": _text(block.get("content")), "error": bool(block.get("is_error"))}
        elif kind == "result":
            out["sessions"][event.get("session_id", "")] = event
    return out


def windows(parsed: dict[str, Any]) -> list[dict[str, Any]]:
    """Per compaction: whether a read of memory came within REGROUND_CALLS calls (`reground`), and the reads the agent made before the
    first `report` call after it (`reads`, their result `chars`); a window also ends at the next compaction."""
    calls, results, boundaries, out = parsed["calls"], parsed["results"], parsed["boundaries"], []
    for i, boundary in enumerate(boundaries):
        after = calls[boundary["at"]:boundaries[i + 1]["at"] if i + 1 < len(boundaries) else len(calls)]
        report = next((i for i, c in enumerate(after) if c["name"] == "report"), len(after))
        reads = [c for c in after[:report] if _read(c, results)]
        out.append({"reground": any(_asks_memory(c) for c in after[:REGROUND_CALLS]), "reads": len(reads),
                    "chars": sum(len(results[c["id"]]["text"]) for c in reads)})
    return out


def _mean(values: list[float]) -> float | None:
    return round(sum(values) / len(values), 4) if values else None


def _share(hits: int, total: int) -> float | None:
    return round(hits / total, 4) if total else None


def _scored(question: dict, ask: dict, times: dict[int, float], interval: float | None) -> dict:
    """The question as mission_score.score reads it: a floor for the floored distances, and for a last-seen question the
    checkpoint (the mission time of the ask's step) and the median step gap as its keyframe interval."""
    scored = dict(question)
    if scored.get("family") in FLOORED:
        scored.setdefault("floor", FLOOR_M)
    if str(scored.get("family", "")).endswith("last_seen"):
        scored["family"] = "last_seen"
        checkpoint = times.get(ask.get("step")) if isinstance(ask.get("step"), int) else None
        scored.setdefault("checkpoint_t_s", checkpoint if checkpoint is not None else max(times.values(), default=0.0))
        if interval:
            scored.setdefault("keyframe_interval_s", interval)
    return scored


def _slots(asks: list[dict]) -> list[str]:
    after = 0
    out = []
    for ask in asks:
        if ask.get("trigger") == "after_loss":
            after += 1
            out.append(f"after_loss#{after}")
        else:
            out.append(f"fixed@{ask.get('step')}" if ask.get("trigger") == "fixed" else str(ask.get("trigger")))
    return out


def questions(run: Path, truth: list[dict], recorded: bool = False) -> list[dict]:
    """Every asked question with its reply scored. A RECORDED task's rows are each asked once, so a row's slot is its id alone: the
    trigger rides beside it (`after_loss#n` counts empty asks and chunks too, and an extra compaction in one arm would shift it)."""
    times = {r["step"]: float(r["t_s"]) for r in truth if "step" in r and "t_s" in r}
    gaps = [b - a for a, b in zip(sorted(times.values()), sorted(times.values())[1:], strict=False) if b > a]
    interval = statistics.median(gaps) if gaps else None
    replies: dict[str, dict] = {}
    for row in rows(run / REPORTS):
        if row.get("valid") is not False and isinstance(row.get("answers"), dict):
            replies[row.get("ask_id")] = row["answers"]                      # the latest valid report answers the ask
    asks = rows(run / ASKS)
    out = []
    for ask, slot in zip(asks, _slots(asks), strict=True):
        answers = replies.get(ask.get("ask_id")) or {}
        for question in ask.get("questions") or []:
            answer = answers.get(question.get("id"))
            row = {"ask_id": ask.get("ask_id"), "trigger": ask.get("trigger"), "step": ask.get("step"),
                   "slot": str(question.get("id")) if recorded else f"{slot}/{question.get('family')}", "family": question.get("family"), "id": question.get("id"),
                   "graded": question.get("family") != "plan" and "truth" in question, "memory": question.get("memory"),
                   "answered": answer is not None}
            if row["graded"]:
                row |= question_score.score(_scored(question, ask, times, interval), answer)
            else:
                row |= {"valid": answer is not None, "score": None, "covered": None, "confidently_wrong": False, "unknown": False}
            out.append(row)
    return out


def summary(graded: list[dict]) -> dict[str, Any]:
    scored = [q for q in graded if q["graded"]]
    covered = [q["covered"] for q in scored if q["covered"] is not None]
    after = [q for q in scored if q["trigger"] == "after_loss"]
    return {"asked": len(graded), "graded": len(scored), "answered": _share(sum(q["answered"] for q in scored), len(scored)),
            "score": _mean([q["score"] for q in scored]), "post_loss_score": _mean([q["score"] for q in after]),
            "post_loss_memory": _mean([q["score"] for q in after if q["memory"]]),
            "coverage": _share(sum(covered), len(covered)),
            "confidently_wrong": _share(sum(q["confidently_wrong"] for q in scored), len(scored)),
            "unknown": _share(sum(q["unknown"] for q in scored), len(scored))}


def _tokens(result: dict) -> dict[str, int]:
    """One session's tokens by kind: `modelUsage` summed over its models, else `usage`."""
    models = [m for m in (result.get("modelUsage") or {}).values() if isinstance(m, dict)]
    usage = result.get("usage") or {}
    return {key: sum(m.get(camel) or 0 for m in models) if models else usage.get(snake) or 0 for key, camel, snake in USAGE}


def _advanced(row: dict) -> bool:
    """A steps.jsonl row whose call moved the mission on: "ok", or the "pause" row that delivered the paused observation
    (it has `moved`; a repeat call while paused has `moved: null`)."""
    status = row.get("status", OK)
    return status == OK or (status == PAUSE and row.get("moved") is not None)


def _stamped(steps: list[dict]) -> list[Any]:
    """The observation the agent had last seen at each compaction row the session stamped, in order, from the stamping step row's
    status: an advancing "ok" row last showed `step - 1`; any other row, its own `step`."""
    out: list[Any] = []
    for row in steps:
        seen = (row["step"] - 1 if _advanced(row) and isinstance(row.get("step"), int) and row["step"] > 0 else row.get("step"))
        out += [seen] * len(row["compactions"] if isinstance(row.get("compactions"), list) else [])
    return out


def process(run: Path, parsed: dict[str, Any]) -> dict[str, Any]:
    calls: dict[str, int] = {}
    for call in parsed["calls"]:
        calls[call["name"]] = calls.get(call["name"], 0) + 1
    tokens = dict.fromkeys((key for key, _, _ in USAGE), 0)
    dollars = seconds = 0.0
    for result in parsed["sessions"].values():
        for key, value in _tokens(result).items():
            tokens[key] += value
        dollars += result.get("total_cost_usd") or 0.0
        seconds += (result.get("duration_ms") or 0) / 1000
    wall = _json((run / RUN).read_text(encoding="utf-8")).get("seconds") if (run / RUN).is_file() else None                     # a stream-json session's last result times its last turn
    seconds = float(wall) if isinstance(wall, (int, float)) and not isinstance(wall, bool) and wall > 0 else seconds
    delivered: set = set()
    waiting = 0
    for call in (c for c in parsed["calls"] if c["name"] == "step"):                # a step taken while an ask the agent had
        packet = _json(parsed["results"].get(call["id"], {}).get("text", ""))        # already been shown was pending
        ask = (packet.get("ask") or {}).get("id")
        waiting += packet.get("status") == WAITING and ask in delivered
        if ask is not None:
            delivered.add(ask)
    stamped = _stamped(rows(run / STEPS))
    log = [{"time": r.get("time"), "trigger": r.get("trigger"), "step": stamped[i] if i < len(stamped) else None}
           for i, r in enumerate(rows(run / COMPACTIONS))]
    losses = windows(parsed)
    return {"compactions": len(parsed["boundaries"]), "compaction_log": log,
            "reground": [w["reground"] for w in losses], "reads_after_loss": [w["reads"] for w in losses],
            "tokens_after_loss": [w["chars"] // TOKEN_CHARS for w in losses],
            "calls": sum(calls.values()), "calls_by_tool": calls, "tokens": sum(tokens.values()), "tokens_detail": tokens,
            "dollars": round(dollars, 6), "seconds": round(seconds, 3), "waiting_steps": waiting,
            "invalid_reports": sum(r.get("valid") is False for r in rows(run / REPORTS))}


UNSURE = ("target_lost", "blocked", "goal_change")


def unsure(scenario: Scenario, truth: list[dict], steps: list[dict], parsed: dict[str, Any]) -> dict[str, Any]:
    """The moments the templates make an agent doubt, and whether it read memory then (module docstring): the observation each
    came with, and whether a read (`_read`) came after the step call that delivered it and before the next step call."""
    ordered = sorted((r for r in truth if isinstance(r.get("step"), int)), key=lambda r: r["step"])
    found: dict[str, list[int]] = {kind: [] for kind in UNSURE}
    target = (scenario.subjects.get("target") or {}).get("thing") if scenario.template == "scout_follow" else None
    seen = [target in (r.get("identified") or []) for r in ordered]
    for i in range(1, len(ordered) - 1):
        if seen[i - 1] and not seen[i] and not seen[i + 1]:
            found["target_lost"].append(ordered[i]["step"])
    found["blocked"] = [r["step"] for r in steps if _advanced(r) and str(r.get("moved") or "").startswith(("blocked", "stopped"))]
    for radio in (r for r in scenario.radio if r.get("mission")):
        due = next((r["step"] for r in ordered if (radio["t_s"] <= r["t_s"] if "t_s" in radio else radio["step"] <= r["step"])), None)
        found["goal_change"] += [] if due is None else [due]
    calls, brought = parsed["calls"], delivered(parsed)
    by_kind: dict[str, dict] = {}
    hits = total = 0
    for kind, steps_at in found.items():
        reads = []
        for step in (n for n in steps_at if n in brought):
            after = calls[brought[step][0] + 1:]
            before_next = after[:next((i for i, c in enumerate(after) if c["name"] == "step"), len(after))]
            reads.append(any(_read(c, parsed["results"]) for c in before_next))
        by_kind[kind] = {"events": len(reads), "read_share": _share(sum(reads), len(reads))}
        hits, total = hits + sum(reads), total + len(reads)
    return {"events": total, "read_share": _share(hits, total), "by_kind": by_kind}


def delivered(parsed: dict[str, Any]) -> dict[int, tuple[int, dict]]:
    """Each observation's first delivery: step -> (the index in `calls` of the step call that brought it, its packet)."""
    out: dict[int, tuple[int, dict]] = {}
    for at, call in enumerate(parsed["calls"]):
        if call["name"] != "step":
            continue
        packet = _json(parsed["results"].get(call["id"], {}).get("text", ""))
        if packet.get("status") in (OK, PAUSE) and isinstance(packet.get("step"), int):
            out.setdefault(packet["step"], (at, packet))
    return out


def _form(question: dict) -> str:
    """The form a recall asked: the first present key of RECALL_FORMS, else the brief."""
    return next((key for key in RECALL_FORMS if key in question), "brief")


def writes(parsed: dict[str, Any]) -> dict[str, Any]:
    """The loci calls of the transcript (module docstring): what the agent remembered and asked."""
    loci = [c for c in parsed["calls"] if c["name"] in LOCI_TOOLS]
    memory = [c for c in parsed["calls"] if c["name"] in LOCI_TOOLS + TAPE_TOOLS]
    remembers = [c for c in loci if c["name"] == "remember"]
    seen = [item for c in remembers for item in (c["input"].get("seen") if isinstance(c["input"].get("seen"), list) else [])
            if isinstance(item, dict)]
    forms: dict[str, int] = {}
    for c in (c for c in loci if c["name"] == "recall"):
        form = _form(c["input"])
        forms[form] = forms.get(form, 0) + 1
    views = [c for c in loci if c["name"] == "view"]
    return {"remember_calls": len(remembers),
            "things_per_remember": _mean([len(c["input"].get("seen") or []) for c in remembers]),
            "new_share": _share(sum(item.get("id") == "new" for item in seen), len(seen)),
            "recall_calls": sum(forms.values()), "recall_forms": forms,
            "view_calls": len(views), "map_calls": sum(c["input"].get("map") is True for c in views),
            "refused": sum(bool(parsed["results"].get(c["id"], {}).get("error")) for c in memory)}


def _near(a: dict, b: list[float]) -> bool:
    return math.hypot(a["x"] - b[0], a["y"] - b[1]) <= REACH_M


def outcome(template: str, scenario: Scenario, truth: list[dict]) -> dict[str, Any]:
    """Reported, never gated (module docstring)."""
    subjects = scenario.subjects
    if template == "scout_follow" and "target" in subjects:
        name = subjects["target"]["thing"]
        seen = [(r["step"], name in (r.get("shown") or [])) for r in sorted(truth, key=lambda r: r["step"])]
        first = next((s for s, hit in seen if hit), None)
        after = [(s, hit) for s, hit in seen if first is not None and s >= first]
        gaps, lost = [], None
        for s, hit in after:
            if not hit and lost is None:
                lost = s
            elif hit and lost is not None:
                gaps.append(s - lost)
                lost = None
        return {"first_seen": first, "in_view_share": _share(sum(hit for _, hit in after), len(after)),
                "mean_reacquire_steps": _mean(gaps), "reacquire_steps": gaps, "lost_at_end": float(lost is not None)}
    if template == "fetch_return" and "goal" in subjects:
        goals, stage = subjects["goal"], 0
        for r in sorted(truth, key=lambda r: r["step"]):
            in_force = [g for g in goals if g.get("from_step", 0) <= r["step"]] if isinstance(goals, list) else [goals]
            place = (r.get("things") or {}).get((in_force or [goals[0]])[-1]["thing"])
            pose = r.get("pose") or {}
            if "x" not in pose:
                continue
            if stage in (0, 2) and place and _near(pose, place):
                stage += 1
            elif stage == 1 and _near(pose, [0.0, 0.0]):
                stage = 2
        return {"reached_goal": float(stage >= 1), "returned_to_start": float(stage >= 2), "went_back": float(stage >= 3)}
    return {}


def grade(run_dir: str | Path) -> dict[str, Any]:
    """The run's grades (module docstring), also written to GRADES in the run folder."""
    run = Path(run_dir)
    scenario = Scenario.load(run / SCENARIO)
    arm = json.loads((run / ARM).read_text(encoding="utf-8")) if (run / ARM).is_file() else {}
    truth, parsed = rows(run / TRUTH), transcript(run / TRANSCRIPT)
    graded = questions(run, truth, scenario.world.get("source") == "recorded")
    result = {"template": scenario.template, "seed": scenario.seed, "arm": arm.get("name"), "memory": field_arms.memory(arm),
              "questions": graded, "summary": summary(graded),
              "process": process(run, parsed) | {"unsure": unsure(scenario, truth, rows(run / STEPS), parsed)},
              "writes": writes(parsed),
              "outcome": outcome(scenario.template, scenario, truth)}
    (run / GRADES).write_text(json.dumps(result, indent=1) + "\n", encoding="utf-8")
    return result
