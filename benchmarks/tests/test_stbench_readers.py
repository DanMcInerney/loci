"""The SpatiotemporalBench readers (benchmarks/stbench) on finished cases of either provider. The benchmark writes
`codex.calls.jsonl` and `codex.summary.json` for a Codex case and `claude.calls.jsonl` and `claude.summary.json` for a Claude
case, in one shape; a reader that opened only the codex names raised on every Claude run. Journals are written here, so none
needs the benchmark or a finished run."""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import pytest

from loci_bench import stbench_journal

STBENCH = Path(__file__).resolve().parents[1] / "stbench"
PROVIDERS = ["codex", "claude"]
REMEMBER = {"seen": [{"id": "new", "kind": "grey box", "at": {"ahead_m": 2, "left_m": 0.5, "sigma_m": 0.4}}], "note": "k0"}
REFUSED = '{"error": "not_found", "message": "no such thing", "where": "recall id", "allowed": []}'


def _script(name: str):
    module = importlib.util.spec_from_file_location(f"stbench_readers_{name}", STBENCH / f"{name}.py")
    loaded = importlib.util.module_from_spec(module)
    module.loader.exec_module(loaded)
    return loaded


def _case(root: Path, provider: str, name: str = "c1", tokens: int = 1_000_000) -> Path:
    """A finished case as `provider` leaves it: two frames, a `remember` after the first, a recall, a refused recall, a score row."""
    case = root / "cases" / name
    case.mkdir(parents=True)
    pull = {"event": "call", "tool": "next_frame"}
    call = {"event": "memory_call", "server": "loci"}
    events = [{"event": "run", "model": "fake"},
              {"event": "served", "item": 1, "kind": "frame", "k": 0},
              {**pull, "item": 1},
              {**call, "tool": "remember", "arguments": REMEMBER, "result": "r-1 saw h-1"},
              {"event": "served", "item": 2, "kind": "frame", "k": 1},
              {**pull, "item": 2},
              {**call, "tool": "recall", "arguments": {"what": "grey box"}, "result": "h-1 a grey box"},
              {**call, "tool": "recall", "arguments": {"id": "nothing"}, "result": REFUSED}]
    (case / f"{provider}.calls.jsonl").write_text("".join(json.dumps(e) + "\n" for e in events), encoding="utf-8")
    (case / f"{provider}.summary.json").write_text(json.dumps({"status": "complete", "tokens": {"in": tokens}, "run_s": 3.0}), encoding="utf-8")
    (case / "rows.jsonl").write_text(json.dumps({"qid": "q1", "family": "ego_mem", "scope": "x", "score": 0.5}) + "\n", encoding="utf-8")
    return case


def test_the_journal_and_summary_are_the_codex_ones_when_both_exist_else_the_claude_ones(tmp_path):
    # Contract: codex first, then claude; with neither, the codex name (what a missing file was always reported as).
    case = tmp_path / "case"
    case.mkdir()
    assert stbench_journal.calls_path(case) == case / "codex.calls.jsonl" and stbench_journal.summary_path(case) == case / "codex.summary.json"
    for name in ("claude.calls.jsonl", "claude.summary.json"):
        (case / name).write_text("", encoding="utf-8")
    assert stbench_journal.calls_path(case) == case / "claude.calls.jsonl" and stbench_journal.summary_path(case) == case / "claude.summary.json"
    for name in ("codex.calls.jsonl", "codex.summary.json"):
        (case / name).write_text("", encoding="utf-8")
    assert stbench_journal.calls_path(str(case)) == case / "codex.calls.jsonl" and stbench_journal.summary_path(case) == case / "codex.summary.json"


def test_a_recall_is_named_by_its_first_form_and_other_tools_by_their_name():
    # Contract: call_name follows the recall tool's own rule (the first form present), "brief" with none, and ignores a false flag.
    name = stbench_journal.call_name
    assert name({"tool": "recall", "arguments": {"what": "box", "in": "kitchen"}}) == "recall:what"
    assert name({"tool": "recall", "arguments": {"id": "h-1", "what": "box"}}) == "recall:id"
    assert name({"tool": "recall", "arguments": {"brief": True}}) == "recall:brief"
    assert name({"tool": "recall", "arguments": {"coverage": False, "limit": 5}}) == "recall:brief"
    assert name({"tool": "recall"}) == "recall:brief"
    assert name({"tool": "recall", "arguments": {"looks": {"near": "box-1a2b"}}}) == "recall:looks"
    assert name({"tool": "recall", "arguments": {"distance": ["box-1a2b", "door-3c4d"], "as_of": "2026-12-14T10:00:00Z"}}) == "recall:distance"
    assert [name({"tool": t}) for t in ("remember", "view", "forget", "frames", "notes")] == ["remember", "view", "forget", "frames", "notes"]


@pytest.mark.parametrize("provider", PROVIDERS)
def test_usage_reads_the_remember_calls_of_either_providers_case(tmp_path, provider):
    # Contract: usage.py reads a Claude case as it reads a Codex one. Regression: read_case opened codex.calls.jsonl only and
    # raised FileNotFoundError on every Claude run.
    case = _case(tmp_path, provider)
    usage = _script("usage")
    read = usage.read_case(case)
    stats = usage.claim_stats(read)
    assert read["summary"]["status"] == "complete" and stats["claims"] == 1
    assert (stats["things"], stats["placed"], stats["doubted"], stats["reused"], stats["absent"]) == (1, 1, 1, 0, 0)
    assert stats["kinds"] == {"grey box": 1} and stats["by_third"][0] > 0      # the record came after frame 0, in the first third
    assert [r["what"] for r in read["reads"]] == ["recall:what", "recall:id"]
    assert [r["refused"]["error"] for r in read["refusals"]] == ["not_found"]


@pytest.mark.parametrize("provider,reference", [("claude", "claude"), ("claude", "codex"), ("codex", "claude")])
def test_usage_main_prints_the_totals_and_the_token_ratio_against_a_reference_of_either_provider(tmp_path, capsys, provider, reference):
    # Regression: the reference's summary was opened under the codex name, so a Claude reference gave no ratio (or, with the case
    # present, a crash).
    run, ref = tmp_path / "run", tmp_path / "ref"
    _case(run, provider, tokens=2_000_000)
    _case(ref, reference, tokens=1_000_000)
    assert _script("usage").main([str(run), str(ref)]) == 0
    out = capsys.readouterr().out
    assert "1 records" in out and "2.00x the reference" in out and "1 cases" in out and "not_found" in out


def test_a_tape_note_with_text_is_a_record_and_a_read_of_notes_or_frames_is_not(tmp_path):
    # Contract: the readers count what an arm wrote the same way for both memories: loci's `remember`, tape's `notes` with text. Regression
    # caught: a tape run read as one that kept nothing (records 0), which would make loci's records a frame look like the only writing.
    case = tmp_path / "cases" / "t1"
    case.mkdir(parents=True)
    call = {"event": "memory_call", "server": "tape"}
    events = [{"event": "served", "item": 1, "kind": "frame", "k": 0},
              {**call, "tool": "notes", "arguments": {"text": "the door at k0 is open"}, "result": "Noted (note 1)."},
              {**call, "tool": "frames", "arguments": {"label": ["k0"]}, "result": "k0 at 2026-12-14T09:40:00.0"},
              {**call, "tool": "notes", "arguments": {}, "result": "1. the door at k0 is open"}]
    (case / "claude.calls.jsonl").write_text("".join(json.dumps(e) + "\n" for e in events), encoding="utf-8")
    assert [stbench_journal.is_record(e) for e in events[1:]] == [True, False, False]
    assert _script("arms").use(case)["records"] == 1 and _script("compaction").loci_use(case, None)["before"]["record"] == 1


@pytest.mark.parametrize("provider", PROVIDERS)
def test_compaction_and_arms_count_either_providers_journal(tmp_path, provider):
    case = _case(tmp_path, provider)
    compaction, arms = _script("compaction"), _script("arms")
    assert compaction._session(case) is None and compaction.compactions(case) == []        # a Claude journal names no Codex thread
    use = compaction.loci_use(case, None)
    assert use["before"]["frames"] == 2 and use["before"]["record"] == 1 and use["before"]["recall:what"] == 1
    counted = arms.use(case)
    assert counted["frames"] == 2 and counted["calls"] == 3 and counted["records"] == 1 and counted["refusals"] == 1
