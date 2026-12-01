"""Memory beyond a compacted context: how a run's answers fared on questions whose evidence Codex compacted away before they
were asked, against a reference run (read after both runs; writes nothing).

    uv run python benchmarks/stbench/compaction.py REFERENCE_RUN LOCI_RUN --data DATA

For each case both runs finished: the frames where Codex compacted each thread (from its own session log under
~/.codex/sessions, `"type":"compacted"`, found by the journal's thread id; a frame is the image of a `next_frame` output, so the images
a memory's `view` or `frames` returns are not counted; a Claude Code case's compactions are the `compact_boundary` events of the exec
streams its journal keeps), then every answerable question of the memory
families, classed by whether a compaction fell between its last evidence frame (`gold.evidence_k`, in script numbering)
and the frame it was asked at (`questions.decision_k`, or the case's end for an end question) in that run: lost in both,
in one, or in neither. Printed: compactions per case and arm, the mean score by class and family for both runs, and the
loci arm's records and reads before and after its first compaction.
"""
from __future__ import annotations

import argparse
import collections
import functools
import json
import re
import statistics
from pathlib import Path

from loci_bench.stbench_journal import call_name, calls_path, is_record

MEMORY = ("ego_mem", "object_where", "task_things", "closest_person")
SESSIONS = Path.home() / ".codex" / "sessions"


def _session(case_dir: Path) -> Path | None:
    thread = None
    for line in calls_path(case_dir).read_text(encoding="utf-8").splitlines():
        m = re.search(r'"thread": "([0-9a-f-]{36})"', line)
        if m:
            thread = m.group(1)
    return next(iter(SESSIONS.glob(f"*/*/*/*{thread}*.jsonl")), None) if thread else None


FRAME_TOOL = "next_frame"       # the benchmark's tool whose outputs are the frames the model is shown


def _images(payload: dict) -> int:
    return sum(isinstance(item, dict) and item.get("type") == "input_image" for item in payload.get("output") or [])


@functools.lru_cache(maxsize=256)
def _scan(path: Path) -> tuple[tuple[int, ...], int, int]:
    """One pass over a Codex session log: (the frames sent before each compaction, the tokens the context grew between model requests,
    the frames sent in all).

    A frame is the image of a `next_frame` output. Frames arrive as MCP tool outputs and so do the images a memory tool returns (loci's
    `view`, tape's `frames`), so an image counts only when its `function_call_output` answers a `function_call` named `next_frame`
    (matched by `call_id`): re-look images are never frames. The context grows from one request to the next by the difference of the
    `input_tokens` their `token_usage_record`s report (the whole prompt of the request); only growth within a stretch between
    compactions counts, as the context shrinks at one (round 2's `s2_growth.py`, whose per-frame totals this reproduces)."""
    names: dict[str, str] = {}
    frames = grown = 0
    previous: int | None = None
    out: list[int] = []
    with path.open(encoding="utf-8") as lines:
        for line in lines:
            head = line[:400]
            if '"type":"compacted"' in head:
                out.append(frames)
                previous = None
            elif '"type":"function_call"' in head:
                payload = json.loads(line).get("payload") or {}
                names[payload.get("call_id")] = payload.get("name")
            elif '"type":"function_call_output"' in head and '"type":"input_image"' in line:
                payload = json.loads(line).get("payload") or {}
                if names.get(payload.get("call_id")) == FRAME_TOOL:
                    frames += _images(payload)
            elif '"type":"token_usage_record"' in head:
                size = ((json.loads(line).get("payload") or {}).get("usage") or {}).get("input_tokens")
                if isinstance(size, int):
                    grown += max(size - previous, 0) if previous is not None else 0
                    previous = size
    return tuple(out), grown, frames


def _claude_scan(journal: Path) -> tuple[tuple[int, ...], int, int]:
    """`_scan` for a Claude Code case, from the exec streams its journal keeps: a `compact_boundary` system event is a compaction, a
    frame is an image in the `tool_result` of a `next_frame` `tool_use` (matched by id), and a request's prompt is its assistant
    message's usage (input plus cache read plus cache creation; a message streamed in several events counts once)."""
    names: dict[str, str] = {}
    frames = grown = 0
    previous: int | None = None
    seen: set[str] = set()
    out: list[int] = []
    for line in journal.read_text(encoding="utf-8").splitlines():
        for event in json.loads(line).get("events") or []:
            if event.get("type") == "system" and event.get("subtype") == "compact_boundary":
                out.append(frames)
                previous = None
            message = event.get("message") or {}
            content = message.get("content")
            for block in content if isinstance(content, list) else []:
                if block.get("type") == "tool_use":
                    names[block.get("id")] = str(block.get("name", "")).rsplit("__", 1)[-1]
                elif block.get("type") == "tool_result" and names.get(block.get("tool_use_id")) == FRAME_TOOL:
                    items = block.get("content")
                    frames += sum(isinstance(i, dict) and i.get("type") == "image" for i in (items if isinstance(items, list) else []))
            usage = message.get("usage") if event.get("type") == "assistant" else None
            if usage and message.get("id") not in seen:
                seen.add(message.get("id"))
                size = sum(usage.get(k) or 0 for k in ("input_tokens", "cache_read_input_tokens", "cache_creation_input_tokens"))
                grown += max(size - previous, 0) if previous is not None else 0
                previous = size
    return tuple(out), grown, frames


def _case_scan(case_dir: Path) -> tuple[tuple[int, ...], int, int] | None:
    journal = calls_path(case_dir)
    if journal.name.startswith("claude"):
        return _claude_scan(journal)
    path = _session(case_dir)
    return _scan(path) if path is not None else None


def compactions(case_dir: Path) -> list[int]:
    """The frames (case numbering: the count of `next_frame` images the thread had been sent) at which the agent's context was
    compacted (Codex's session log, or a Claude Code case's exec streams)."""
    scanned = _case_scan(case_dir)
    return list(scanned[0]) if scanned is not None else []


def context_growth(case_dir: Path) -> tuple[int, int] | None:
    """(tokens the context grew between requests within its stretches, frames served) of a case; None without a session log. Their ratio
    is the context added a frame (TROUBLESHOOT-ROUND-2.md 1.2): the frame (image, header, the call), what the agent wrote and read of its
    memory, its answers, and its reasoning, as the prompt of each request grew."""
    scanned = _case_scan(case_dir)
    if scanned is None:
        return None
    _, grown, frames = scanned
    return grown, frames


def scores(case_dir: Path) -> dict[str, float]:
    return {json.loads(line)["qid"]: json.loads(line)["score"]
            for line in (case_dir / "rows.jsonl").read_text(encoding="utf-8").splitlines()}


def loci_use(case_dir: Path, cut: int | None) -> dict[str, collections.Counter]:
    use = {"before": collections.Counter(), "after": collections.Counter()}
    k = -1
    for line in calls_path(case_dir).read_text(encoding="utf-8").splitlines():
        e = json.loads(line)
        if e.get("event") == "served" and e.get("kind") == "frame":
            k = e["k"]
            use["before" if cut is None or k < cut else "after"]["frames"] += 1
        elif e.get("event") == "memory_call":
            name = "record" if is_record(e) else call_name(e)
            use["before" if cut is None or k < cut else "after"][name] += 1
    return use


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="compaction.py", description=__doc__.splitlines()[0])
    p.add_argument("reference", type=Path)
    p.add_argument("loci", type=Path)
    p.add_argument("--data", type=Path, required=True)
    a = p.parse_args(argv)
    by = collections.defaultdict(lambda: {"ref": [], "loci": []})
    use_tot = {"before": collections.Counter(), "after": collections.Counter()}
    for case_dir in sorted((a.loci / "cases").iterdir()):
        ref_dir = a.reference / "cases" / case_dir.name
        if not (case_dir / "rows.jsonl").exists() or not (ref_dir / "rows.jsonl").exists():
            continue
        private = a.data / "private" / case_dir.name
        case = json.loads((private / "case.json").read_text(encoding="utf-8"))
        k0, n = case["k0"], case["k1"] - case["k0"]
        asked = {json.loads(line)["qid"]: json.loads(line)
                 for line in (private / "questions.jsonl").read_text(encoding="utf-8").splitlines()}
        cr, cl = compactions(ref_dir), compactions(case_dir)
        sr, sl = scores(ref_dir), scores(case_dir)
        print(f"{case_dir.name}: {n} frames; compactions alone {cr}, with loci {cl}")
        for line in (private / "gold.jsonl").read_text(encoding="utf-8").splitlines():
            g = json.loads(line)
            if g["family"] not in MEMORY or g.get("slice") == "unknown" or not g.get("evidence_k"):
                continue
            q = asked.get(g["qid"], {})
            at = q["decision_k"] - k0 if q.get("when") == "during" and q.get("decision_k") is not None else n
            last = max(g["evidence_k"]) - k0
            lost_r = any(last < c <= at for c in cr)
            lost_l = any(last < c <= at for c in cl)
            cls = "lost in both" if lost_r and lost_l else "lost with loci only" if lost_l else "lost alone only" if lost_r else "kept in both"
            if g["qid"] in sr and g["qid"] in sl:
                for key in (cls, f"{cls} / {g['family']}"):
                    by[key]["ref"].append(sr[g["qid"]])
                    by[key]["loci"].append(sl[g["qid"]])
        use = loci_use(case_dir, cl[0] if cl else None)
        for w in use:
            use_tot[w].update(use[w])
    print("\nmemory questions by whether their evidence was compacted away before they were asked (mean score):")
    for key in sorted(by, key=lambda k: (k.split(" / ")[0], k)):
        r, l = by[key]["ref"], by[key]["loci"]
        indent = "     " if " / " in key else "  "
        print(f"{indent}{key:40s} n {len(r):3d}  alone {statistics.mean(r):+.3f}  with loci {statistics.mean(l):+.3f}  "
              f"difference {statistics.mean(l) - statistics.mean(r):+.3f}")
    for w in ("before", "after"):
        f = use_tot[w]["frames"]
        rec = use_tot[w]["record"]
        reads = {k: v for k, v in use_tot[w].items() if k not in ("frames", "record")}
        print(f"loci use {w} the first compaction: {f} frames, {rec} records ({rec / max(1, f):.3f} a frame), reads {reads}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
