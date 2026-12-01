"""benchmarks/analysis/stb_round.py: the pure parts (intervals, scene clustering, kind matching, ask windows, what= replies, compaction
sequences of both providers, the live-run guard) and a whole run over synthetic arms with no loci store. The script imports `loci` only
inside the functions that open a store, so none of this needs a place, a run or the benchmark. Journals are written here."""
from __future__ import annotations

import importlib.util
import json
import os
import time
from pathlib import Path
from types import SimpleNamespace

import pytest

SCRIPT = Path(__file__).resolve().parents[1] / "analysis" / "stb_round.py"


@pytest.fixture(scope="module")
def stb():
    spec = importlib.util.spec_from_file_location("stb_round_under_test", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def words(text: str) -> list[str]:
    return text.casefold().split()


def test_interval_is_the_mean_with_a_student_t_half_width_over_the_values(stb):
    # Contract: 95% t interval over n values: t(0.975, n - 1) * s / sqrt(n); one value has no interval, none has no mean.
    mean, low, high = stb.interval([1.0, 2.0, 3.0])
    assert mean == 2.0 and low == pytest.approx(2 - 4.302653 / 3 ** 0.5, abs=1e-5) and high == pytest.approx(2 + 4.302653 / 3 ** 0.5, abs=1e-5)
    assert stb.interval([0.5]) == (0.5, None, None) and stb.interval([]) is None
    assert stb.show((0.25, None, None)) == "+0.250" and stb.show(None) == "n/a" and stb.pct(0, 0) == "n/a" and stb.pct(1, 4) == "25% (1/4)"


def test_sizes_split_at_a_third_of_a_metre_and_a_metre(stb):
    assert [stb.size_class(e) for e in (0.0, 0.299, 0.3, 0.999, 1.0, 12)] == ["< 0.3 m", "< 0.3 m", "0.3-1 m", "0.3-1 m", "> 1 m", "> 1 m"]


def test_clustering_merges_one_kind_and_attributes_near_an_object_and_drops_zones(stb):
    # Contract: a detection of the same kind and attributes within 0.35 m of an earlier object is that object; another colour, a farther
    # place, another kind and (not merged but dropped) a zone are not; an object's extent is its first detection's largest side.
    def det(kind, x, y, extent=(0.2, 0.1), **attr):
        return {"kind": kind, "center_map": [x, y, 0.0], "extent_m": list(extent), "attributes": attr}
    frames = [{"k": 0, "detections": [det("mug", 1, 1, color="red"), det("plaza", 0, 0, (30, 20)), det("person", 5, 5, (0.5, 0.5))]},
              {"k": 1, "detections": [det("mug", 1.2, 1, color="red"), det("mug", 1.2, 1, color="blue"), det("mug", 2, 1, color="red")]}]
    objects = stb.cluster(frames)
    assert [(o["kind"], o["attr"]) for o in objects] == [("mug", {"color": "red"}), ("person", {}), ("mug", {"color": "blue"}),
                                                          ("mug", {"color": "red"})]
    assert objects[0]["ext"] == 0.2


def test_a_thing_holds_a_kind_when_one_of_its_kinds_or_its_name_has_all_the_words(stb):
    # Contract: the rule of recall's `what=`: every word of the asked kind in one kind (or the name) of one thing; underscores are spaces.
    things = [SimpleNamespace(kinds=["floor lamp", "lamp"], name=None), SimpleNamespace(kinds=["table"], name="Dining Table")]
    vocab = stb.vocabulary(things, words)
    assert stb.holds("floor_lamp", vocab, words) and stb.holds("lamp", vocab, words) and stb.holds("dining table", vocab, words)
    assert not stb.holds("floor lamp shade", vocab, words) and not stb.holds("sofa", vocab, words) and not stb.holds("", vocab, words)


def served(item: int, k: int, labels: dict | None = None, time: float = 0.0) -> dict:
    return {"event": "served", "item": item, "kind": "frame", "k": k, "time": time, **({"ask": {"when": "during", "now_k": k, "labels": labels}} if labels else {})}


def memory_call(tool: str, arguments: dict, result: str = "ok", error: bool = False) -> dict:
    return {"event": "memory_call", "server": "loci", "tool": tool, "arguments": arguments, "result": result, "error": error, "time": 1.0}


def submit(label: str) -> dict:
    return {"event": "call", "tool": "submit_answer", "arguments": {"label": label, "answer": {"type": "unknown"}}, "error": False}


def test_an_ask_window_holds_the_memory_calls_from_its_item_until_its_last_answer(stb):
    # Contract: lookups are the `what=` recalls inside an ask; one that names no thing, or only a note, is not found; Q1 was answered after
    # the recall, Q2 after both; calls before the ask and after its last answer belong to no window.
    events = [{"event": "run", "memory": {"name": "mem"}}, served(1, 0),
              memory_call("recall", {"what": "before"}, 'No thing matches "before".'),
              served(2, 1, {"Q1": "qa", "Q2": "qb"}, time=7.0),
              memory_call("recall", {"what": "lamp"}, 'No thing matches "lamp"; notes do.'), submit("Q1"),
              memory_call("recall", {"what": "mug"}, "1 thing(s) match"), memory_call("remember", {"seen": []}), submit("Q2"),
              memory_call("recall", {"what": "after"}, "x")]
    facts = stb.journal(events)
    assert facts["server"] == "mem" and facts["frames"] == 2 and facts["last_k"] == 1 and len(facts["calls"]) == 5
    assert [(look["query"], look["found"], look["note_only"]) for look in stb.lookups(facts["asks"])] == [("lamp", False, True), ("mug", True, False)]
    ask = facts["asks"][0]
    assert ask["time"] == 7.0 and ask["now_k"] == 1 and ask["labels"] == {"Q1": "qa", "Q2": "qb"} and ask["read"] == {"Q1": True, "Q2": True} and not ask["left"]


def test_a_question_answered_with_no_recall_before_it_is_not_read(stb):
    events = [served(1, 0, {"Q1": "qa", "Q2": "qb"}), submit("Q1"), memory_call("recall", {"brief": True}), submit("Q2")]
    assert stb.journal(events)["asks"][0]["read"] == {"Q1": False, "Q2": True}


NORMALIZED = "Normalized: dropped request_id from the call; read sigma_m beside at as at.sigma_m."
MISS = 'No thing matches "mug".\nOnly these 3 thing(s) are remembered: lamp-1a2b lamp; lamp-2c3d lamp; table-4e5f table.'
NOTE_ONLY = 'No thing matches "mug"; notes do.\nNote (03:05:49): k14: a mug on the left of the sink.'
FOUND = '1 thing(s) match "mug".\nmug-1b2c: mug (movable), at (1.0, 2.0), doubt 0.10 m.'


def lookup_reply(result: str, error: bool = False) -> dict:
    return {"tool": "recall", "args": {"what": "mug"}, "result": result, "error": error}


def test_a_what_lookup_names_a_thing_only_when_a_thing_matches_whatever_loci_said_first(stb):
    # Contract: loci's `Normalized:` first line (what it rewrote in the call) is not the answer: the answer is what follows it, or the JSON
    # detail's items. A reply that matches only a note is not a found thing but is told apart; a refused call names nothing.
    names = lambda result, **kw: stb.reply_names(lookup_reply(result, **kw))
    assert [names(r) for r in (MISS, NOTE_ONLY, FOUND)] == ["none", "note", "thing"]
    assert [names(f"{NORMALIZED}\n{r}") for r in (MISS, NOTE_ONLY, FOUND)] == ["none", "note", "thing"]
    assert names('No thing matches "mug".\nNothing is remembered.') == "none" and names("") == "none" and names(NORMALIZED) == "none"
    detail = lambda items: json.dumps({"form": "what", "now": "2026-10-19T03:11:32Z", "items": items, "more": 0})
    assert names(f"{FOUND}\n" + detail([{"id": "mug-1b2c", "kind": "mug"}])) == "thing"
    assert names(f"{NORMALIZED}\n{NOTE_ONLY}\n" + detail([{"note": "a mug on the left", "time": "t"}])) == "note"
    assert names(f"{NORMALIZED}\n{MISS}\n" + detail([])) == "none"
    assert names(f"{NOTE_ONLY}\n" + detail([{"note": "n", "time": "t"}, {"id": "mug-1b2c"}])) == "thing"
    assert names(FOUND, error=True) == "none" and names('{"error": "invalid_field", "where": "recall.what", "allowed": []}') == "none"


def test_lookups_count_a_normalized_miss_as_a_miss_and_report_a_note_only_match_apart(stb):
    events = [served(1, 0, {"Q1": "qa"}, time=3.0),
              memory_call("recall", {"what": "mug"}, f"{NORMALIZED}\n{MISS}"), memory_call("recall", {"what": "mug"}, f"{NORMALIZED}\n{FOUND}"),
              memory_call("recall", {"what": "mug"}, NOTE_ONLY), memory_call("recall", {"id": "mug-1b2c"}, "mug-1b2c: a mug"), submit("Q1")]
    found = stb.lookups(stb.journal(events)["asks"])
    assert [(f["found"], f["note_only"]) for f in found] == [(False, False), (True, False), (False, True)]


def test_a_refused_call_is_an_error_flag_or_loci_s_own_error_reply(stb):
    refused = stb.refused
    assert refused({"error": True, "result": "boom"}) and refused({"error": False, "result": '{"error": "x", "where": "time", "allowed": []}'})
    assert not refused({"error": False, "result": "Remembered r-1"}) and not refused({"error": False, "result": '{"error": "only"}'})


def claude_record(*steps) -> dict:
    """One exec record whose stream holds, in order, tool calls by name and compactions ("COMPACT")."""
    events = [{"type": "system", "subtype": "compact_boundary"} if step == "COMPACT"
              else {"type": "assistant", "message": {"content": [{"type": "tool_use", "name": step, "id": "t"}]}} for step in steps]
    return {"i": 0, "events": events}


def test_claude_sequence_names_frames_loci_calls_and_compactions_in_stream_order(stb):
    seq = stb.claude_sequence([claude_record("mcp__stbench__next_frame", "mcp__loci__remember", "COMPACT", "ToolSearch",
                                            "mcp__stbench__submit_answer", "mcp__loci__recall")], "loci")
    assert seq == [("frame", "next_frame"), ("loci", "remember"), ("compact",), ("call", "ToolSearch"), ("call", "submit_answer"),
                   ("loci", "recall")]


def test_a_compaction_is_regrounded_by_a_recall_among_the_next_three_calls_frames_not_counted(stb):
    frame, compact = ("frame", "next_frame"), ("compact",)
    call, remember, recall = ("call", "submit_answer"), ("loci", "remember"), ("loci", "recall")
    # recall is the third call after the first compaction (frames skipped), the fourth after the second, and no call follows the third
    seq = [compact, frame, call, frame, remember, frame, recall, compact, call, remember, call, recall, compact]
    assert stb.regrounded(seq) == [True, False, False]
    assert stb.regrounded([frame, call]) == []


def test_codex_sequence_reads_the_session_log_of_each_thread_and_is_none_when_one_is_missing(stb, tmp_path, monkeypatch):
    # Contract: the Codex journal's streams carry no compaction marker; the session log does (`compacted`), with the calls in order.
    thread = "01a13f54-26c4-76e0-8598-da2b3c6ac34f"
    log = tmp_path / "2026" / "10" / "15" / f"rollout-2026-10-15T07-30-41-{thread}.jsonl"
    log.parent.mkdir(parents=True)
    call = lambda ns, name: json.dumps({"timestamp": "t", "type": "response_item", "payload": {"type": "function_call", "name": name, "namespace": ns}})
    output = json.dumps({"timestamp": "t", "type": "response_item", "payload": {"type": "function_call_output", "output": "x" * 50}})
    log.write_text("\n".join([call("mcp__stbench", "next_frame"), call("mcp__loci", "remember"), output,
                              '{"timestamp":"t","ordinal":3,"type":"compacted","payload":{"message":""}}', call("mcp__loci", "recall")]),
                   encoding="utf-8")
    monkeypatch.setattr(stb, "SESSIONS", tmp_path)
    stb.session_index.cache_clear()
    execs = [{"thread": thread}, {"thread": thread}]
    seq = stb.codex_sequence(execs, "loci")
    assert seq == [("frame", "next_frame"), ("loci", "remember"), ("compact",), ("loci", "recall")] and stb.regrounded(seq) == [True]
    assert stb.codex_sequence([{"thread": "01a13f54-0000-0000-0000-000000000000"}], "loci") is None
    stb.session_index.cache_clear()


def write_case(root: Path, case: str, status: str, scores: list[tuple[str, str, float, str]], tokens: int = 1_000_000) -> None:
    folder = root / "cases" / case
    folder.mkdir(parents=True)
    (folder / "claude.summary.json").write_text(json.dumps({"status": status, "tokens": {"in": tokens, "out": 1000}, "run_s": 120.0, "script": "s"}),
                                                encoding="utf-8")
    (folder / "claude.calls.jsonl").write_text(
        "".join(json.dumps(e) + "\n" for e in [served(1, 0), claude_record("COMPACT", "COMPACT") | {"provider": "claude"}]), encoding="utf-8")
    (folder / "rows.jsonl").write_text("".join(json.dumps({"qid": q, "scope": scope, "family": "ego_mem" if scope == "memory" else "ego_now", "score": s})
                                               + "\n" for q, scope, s, _ in scores), encoding="utf-8")
    (folder / "answers.jsonl").write_text("".join(json.dumps({"qid": q, "answer": {"type": a}}) + "\n" for q, _, _, a in scores), encoding="utf-8")


def test_a_run_over_two_arms_pairs_per_case_over_the_cases_both_finished(stb, tmp_path, capsys):
    # Contract: only cases finished (status complete) in every arm are read, the rest listed with their reason; the credit is the mean per
    # case; the difference is paired per case; the unknown share counts memory answers whose type is unknown.
    data = tmp_path / "release"
    (data / "private").mkdir(parents=True)
    runs = {"none": tmp_path / "none", "context": tmp_path / "context"}
    for case, base in (("c1", 0.2), ("c2", 0.4), ("c3", 0.6)):
        write_case(runs["none"], case, "complete", [("q1", "now", base, "number"), ("q2", "memory", base, "unknown"), ("q3", "memory", base, "number")])
    for case, base, status, gain in (("c1", 0.2, "complete", 0.1), ("c2", 0.4, "complete", 0.3),
                                     ("c3", 0.6, "ended: observe: TransportError: context", 0.5)):
        write_case(runs["context"], case, status, [(q, scope, base + gain, "number") for q, scope in (("q1", "now"), ("q2", "memory"), ("q3", "memory"))])
    out = tmp_path / "out.json"
    assert stb.main(["--data", str(data), "--json", str(out), *[f"{n}={r}" for n, r in runs.items()], "--baseline", "none"]) == 0
    text = capsys.readouterr().out
    assert "2 of 3 cases finished by every arm" in text and "dropped, arm context: 1 case(s), status: ended: observe: TransportError: context: c3" in text
    # the header says what a memory question is (the scope, with the families counted) and that every case weighs the same
    assert "Memory questions are the rows the benchmark scopes `memory`" in text and "here: ego_mem 4." in text
    assert "every case weighs the same whatever its number of questions" in text
    result = json.loads(out.read_text(encoding="utf-8"))
    assert result["cases"] == ["c1", "c2"]
    assert result["aggregate"]["none"]["score_all"] == pytest.approx(0.3) and result["aggregate"]["context"]["score_all"] == pytest.approx(0.5)
    assert result["aggregate"]["none"]["memory_unknown"] == 2 and result["aggregate"]["none"]["memory_answered"] == 4
    assert result["paired"]["context"]["none"]["all"][0] == pytest.approx(0.2) and "loci" not in result["paired"]["context"]
    assert result["aggregate"]["context"]["compactions"] == 2 and result["aggregate"]["context"]["tokens_in"] == 1_000_000


def test_the_baseline_must_be_one_of_the_arms(stb, tmp_path):
    with pytest.raises(SystemExit):
        stb.main(["--data", str(tmp_path), "--baseline", "none", f"context={tmp_path}"])


def age(folder: Path, seconds: float) -> None:
    """Set the modification time of every file of the folder `seconds` back."""
    then = time.time() - seconds
    for path in folder.rglob("*"):
        if path.is_file():
            os.utime(path, (then, then))


def test_a_case_without_a_final_summary_that_changed_in_the_last_two_minutes_is_live(stb, tmp_path):
    # Contract: live = no final summary (`complete` or `ended: ...`; none, a status of a running case, or a summary being written) and a
    # file of the case changed within 2 minutes. A finished case is never live, nor is an abandoned one (older than that).
    run = tmp_path / "run"
    for case, status in (("done", "complete"), ("failed", "ended: observe: TransportError: context"), ("running", "running"), ("stale", "running")):
        write_case(run, case, status, [("q1", "memory", 0.5, "number")])
    (run / "cases" / "nosummary").mkdir()
    (run / "cases" / "nosummary" / "claude.calls.jsonl").write_text("{}\n", encoding="utf-8")
    (run / "cases" / "partial").mkdir()
    (run / "cases" / "partial" / "claude.summary.json").write_text('{"status": "run', encoding="utf-8")
    age(run / "cases" / "stale", 300)
    live = stb.live_cases({"a": run}, time.time())
    assert sorted(c.name for c in live) == ["nosummary", "partial", "running"]
    assert stb.live_cases({"a": run}, time.time() + 3600) == [] and stb.live_cases({"a": tmp_path / "no-such-run"}, time.time()) == []


def test_a_live_run_is_refused_with_exit_2_unless_allow_live_is_given(stb, tmp_path, capsys):
    data = tmp_path / "release"
    (data / "private").mkdir(parents=True)
    runs = {"none": tmp_path / "none", "context": tmp_path / "context"}
    for run in runs.values():
        write_case(run, "c1", "complete", [("q1", "memory", 0.5, "number")])
    write_case(runs["context"], "c2", "running", [("q1", "memory", 0.5, "number")])
    arms = [f"{n}={r}" for n, r in runs.items()]
    assert stb.main(["--data", str(data), *arms, "--baseline", "none"]) == 2
    seen = capsys.readouterr()
    assert seen.out == "" and "refusing a live run" in seen.err and "--allow-live" in seen.err and "c2" in seen.err
    assert stb.main(["--data", str(data), *arms, "--baseline", "none", "--allow-live"]) == 0
    assert "1 of 2 cases finished by every arm" in capsys.readouterr().out
    age(runs["context"], 300)
    assert stb.main(["--data", str(data), *arms, "--baseline", "none"]) == 0
