"""Where a finished SpatiotemporalBench case keeps its journal and summary, and what its loci calls are called (read after the
run, by benchmarks/stbench's readers).

    calls_path(case) -> Path     <case>/codex.calls.jsonl, else <case>/claude.calls.jsonl
    summary_path(case) -> Path   <case>/codex.summary.json, else <case>/claude.summary.json
    call_name(event) -> str      a `memory_call` event as "remember", "recall:<form>", "view", "forget"
                                 (or, in the tape arm, "frames" or "notes")
    is_record(event) -> bool     whether the model wrote memory: a `remember` (stage 1: a look; 1b: an annotation of one, since the loop's own
                                 recording is no call of the model's and is not in the journal), or a tape `notes` call that has text

The benchmark names both files for the provider that ran the case (`codex` or `claude`); the two have the same shape. Codex is
tried first. When neither exists the codex name comes back, so a missing file is reported under the name readers always used.
A recall's form is the first of `RECALL_FORMS` its arguments hold (the tool's own rule), else "brief".
"""
from __future__ import annotations

from pathlib import Path

PROVIDERS = ("codex", "claude")
RECALL_FORMS = ("id", "brief", "route", "self", "distance", "looks", "changes_since", "stale", "coverage", "near", "what", "in")


def _first(case: Path | str, suffix: str) -> Path:
    case = Path(case)
    for provider in PROVIDERS:
        path = case / f"{provider}.{suffix}"
        if path.exists():
            return path
    return case / f"{PROVIDERS[0]}.{suffix}"


def calls_path(case: Path | str) -> Path:
    return _first(case, "calls.jsonl")


def summary_path(case: Path | str) -> Path:
    return _first(case, "summary.json")


def is_record(event: dict) -> bool:
    """Whether a `memory_call` event wrote memory: a loci `remember` (the agent's look in stage 1, its annotation in 1b), or a tape `notes` call
    that carries text (without text it reads)."""
    return event.get("tool") == "remember" or (event.get("tool") == "notes" and bool((event.get("arguments") or {}).get("text")))


def call_name(event: dict) -> str:
    """What a journal's `memory_call` event is called by the readers: the tool, and for `recall` its form."""
    tool = str(event.get("tool"))
    if tool != "recall":
        return tool
    arguments = event.get("arguments") or {}
    form = next((name for name in RECALL_FORMS if arguments.get(name) not in (None, False)), "brief")
    return f"recall:{form}"
