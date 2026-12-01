"""The arms of one SpatiotemporalBench experiment side by side (read after the runs, never while one is live; writes only --json).

    uv run python benchmarks/analysis/stb_round.py --data RELEASE NAME=RUN [NAME=RUN ...] --baseline none [--json OUT.json] [--allow-live]

RUN is a `stbench eval` folder of either provider (cases/<id>/{codex,claude}.{calls.jsonl,summary.json}, rows.jsonl, answers.jsonl and,
for a loci arm, loci-store); RELEASE the release the cases were compiled from (private/, scripts/). Only the cases every arm finished
(summary status `complete`) are read; the others are listed with the reason. Exit 2, unless `--allow-live`, when a named run folder has
a case with no final summary (`complete` or `ended: ...`) whose files changed in the last 2 minutes: a live run (the Codex compaction
parse reads ~/.codex/sessions, whole only for finished threads). Printed, per arm:
- score: rows.jsonl `score` (the benchmark's per-question credit), the mean over cases of each case's mean over all questions and over
  the `memory`-scope ones (their families are listed), so every case weighs the same; the share of memory answers `unknown`; paired per
  case against the baseline and against `loci`, with a 95% t interval over cases;
- headline (loci arms; the mission's questions, VISION section 8): the share of answerable object questions (ego_mem, object_where,
  way_to) whose asked kind the store held a thing of when the question was served (the claims recorded by then), and the share of
  question-time `what=` lookups whose reply named a thing (a reply of only a note is a miss, counted apart; a leading `Normalized:`
  line is not the answer);
- capture: remember calls a frame, things a remember, refused remembers; reading: recall calls a frame, memory answers after a recall
  in their ask, recalls within 3 calls after a compaction;
- diagnostic (the release's oracle and label list, not the mission): things a case (final store); scene coverage (the share of the
  scene's objects, as the agent was shown them, that a final-store thing matches by kind words; by persons, objects and size);
  instances per asked kind (the smaller of the store's things of the kind at ask time and the oracle's objects of it shown by then,
  summed, over the oracle sum; and the store's things above the oracle count);
- cost: compactions a case (Claude: `compact_boundary` in the exec streams; Codex: `compacted` in its session log under
  ~/.codex/sessions, found by the journal's thread id), input and output tokens a case, wall minutes a case.
Each store is copied before it is opened; the run folders and the release are never written.
"""
from __future__ import annotations

import argparse
import json
import math
import shutil
import statistics
import sys
import tempfile
import time
from collections import Counter
from datetime import UTC, datetime
from functools import lru_cache
from pathlib import Path

from scipy import stats

from loci_bench.stbench_journal import calls_path, summary_path

NO_MATCH = "No thing matches"            # recall's reply to a `what=` that names no thing
NOTES_ONLY = "; notes do."               # ...and the end of its reply when only a note matches
LIVE_S = 120                             # a case without a final summary whose files changed this recently is still running
SESSIONS = Path.home() / ".codex" / "sessions"
ZONE = {"sidewalk", "parking_lane", "plaza", "drop_zone", "loading_zone", "nest", "bay", "staging_lane"}   # areas, not objects
CLUSTER_M = 0.35                         # an oracle detection of the same kind and attributes this close to an object is that object
REGROUND_CALLS = 3
SIZES = (("< 0.3 m", 0.3), ("0.3-1 m", 1.0), ("> 1 m", math.inf))
OBJECT_FAMILIES = ("ego_mem", "object_where", "way_to")   # questions that name a kind (slots.kind)


def jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()] if path.is_file() else []


def interval(values: list[float]) -> tuple[float, float | None, float | None] | None:
    """The mean with its 95% Student-t interval; the mean alone for one value, None for none."""
    if not values:
        return None
    mean = statistics.mean(values)
    if len(values) < 2:
        return mean, None, None
    half = stats.t.ppf(0.975, len(values) - 1) * statistics.stdev(values) / len(values) ** 0.5
    return mean, mean - half, mean + half


def show(iv: tuple | None, places: int = 3) -> str:
    if iv is None:
        return "n/a"
    mean, low, high = iv
    return f"{mean:+.{places}f}" + ("" if low is None else f" [{low:+.{places}f}, {high:+.{places}f}]")


def pct(part: int, whole: int) -> str:
    return f"{part / whole:.0%} ({part}/{whole})" if whole else "n/a"


def mean_of(values) -> float | None:
    values = [v for v in values if v is not None]
    return statistics.mean(values) if values else None


def size_class(extent_m: float) -> str:
    return next(label for label, top in SIZES if extent_m < top)


def cluster(frames: list[dict]) -> list[dict]:
    """The distinct objects of the oracle frames the agent was shown: detections of one kind and attributes within CLUSTER_M of an
    earlier one are the same object (zones are areas, not objects)."""
    objects = []
    for frame in frames:
        for d in frame["detections"]:
            x, y, attr = d["center_map"][0], d["center_map"][1], d.get("attributes") or {}
            if d["kind"] in ZONE or any(o["kind"] == d["kind"] and o["attr"] == attr and math.hypot(o["x"] - x, o["y"] - y) < CLUSTER_M
                                        for o in objects):
                continue
            objects.append({"kind": d["kind"], "x": x, "y": y, "attr": attr, "ext": max(d["extent_m"])})
    return objects


def words(text: str, tokens) -> set[str]:
    return set(tokens(text.replace("_", " ")))


def vocabulary(things, tokens) -> list[set[str]]:
    """The word set of each kind ever claimed and each name of the things."""
    return [words(text, tokens) for t in things for text in (*t.kinds, t.name) if text]


def holds(kind: str, vocab: list[set[str]], tokens) -> bool:
    """Whether a thing's kind or name has all the words of `kind` (the rule of recall's `what=`)."""
    want = words(kind, tokens)
    return bool(want) and any(want <= have for have in vocab)


def instances(kind: str, things, tokens) -> int:
    """How many of the things hold `kind` (the rule of `holds`, one thing at a time)."""
    return sum(holds(kind, vocabulary([t], tokens), tokens) for t in things)


def refused(call: dict) -> bool:
    if call["error"]:
        return True
    try:
        reply = json.loads(call["result"])
    except ValueError:
        return False
    return isinstance(reply, dict) and {"error", "where"} <= set(reply)


def journal(events: list[dict]) -> dict:
    """What the harness journal says: frames served (and the last one's k), the memory server's calls in order, and each ask (a served
    item with `ask`) with the memory calls made until all its labels were submitted."""
    out = {"frames": 0, "last_k": 0, "calls": [], "asks": [], "server": "loci"}
    open_ask = None
    for e in events:
        kind = e.get("event")
        if kind == "run":
            out["server"] = (e.get("memory") or {}).get("name") or out["server"]
        elif kind == "served":
            if e.get("kind") == "frame":
                out["frames"] += 1
                out["last_k"] = e.get("k", out["last_k"])
            if e.get("ask"):
                labels = dict(e["ask"]["labels"])
                open_ask = {"time": e.get("time"), "now_k": e["ask"].get("now_k", e.get("k")), "labels": labels, "left": set(labels),
                            "calls": [], "read": {}}
                out["asks"].append(open_ask)
        elif kind == "memory_call":
            call = {"tool": e.get("tool"), "args": e.get("arguments") or {}, "result": str(e.get("result") or ""),
                    "error": bool(e.get("error")), "time": e.get("time")}
            out["calls"].append(call)
            if open_ask and open_ask["left"]:
                open_ask["calls"].append(call)
        elif kind == "call" and e.get("tool") == "submit_answer" and open_ask and not e.get("error"):
            label = (e.get("arguments") or {}).get("label")
            if label in open_ask["left"]:
                open_ask["left"].discard(label)
                open_ask["read"][label] = any(c["tool"] == "recall" for c in open_ask["calls"])   # a recall before this answer
    return out


def reply_names(call: dict) -> str:
    """What a `what=` reply names: "thing", "note" (only a note matches) or "none" (no match, or the call was refused). The answer is
    the JSON detail's items when the call asked for detail, else the reply's first line after a leading `Normalized:` line."""
    if refused(call):
        return "none"
    lines = call["result"].splitlines()
    try:
        items = json.loads(lines[-1]).get("items") if lines and lines[-1].startswith("{") else None
    except ValueError:
        items = None
    if isinstance(items, list):
        return "thing" if any("id" in i for i in items) else "note" if items else "none"
    head = "".join((lines[1:] if lines and lines[0].startswith("Normalized:") else lines)[:1])
    return ("note" if head.endswith(NOTES_ONLY) else "none") if not head or head.startswith(NO_MATCH) else "thing"


def lookups(asks: list[dict]) -> list[dict]:
    """The question-time `recall(what=...)` calls: those inside an ask, and whether the reply named a thing or only a note."""
    named = [(c["args"]["what"], reply_names(c)) for ask in asks for c in ask["calls"] if c["tool"] == "recall" and c["args"].get("what")]
    return [{"query": query, "names": names, "found": names == "thing", "note_only": names == "note"} for query, names in named]


def kind_of_call(name: str, server: str) -> str:
    if name.rsplit("__", 1)[-1] == "next_frame":
        return "frame"
    return "loci" if name.startswith(f"mcp__{server}__") else "call"


def claude_sequence(execs: list[dict], server: str) -> list[tuple]:
    """Frames, calls and compactions in the order the exec streams show them: ("compact",), ("frame",), ("loci", tool), ("call", tool)."""
    seq = []
    for record in execs:
        for ev in record.get("events") or []:
            if ev.get("type") == "system" and ev.get("subtype") == "compact_boundary":
                seq.append(("compact",))
            content = (ev.get("message") or {}).get("content")
            for block in content if isinstance(content, list) else []:
                if block.get("type") == "tool_use":
                    seq.append((kind_of_call(block.get("name", ""), server), block.get("name", "").rsplit("__", 1)[-1]))
    return seq


@lru_cache(maxsize=1)
def session_index() -> dict[str, Path]:
    """Codex session logs by thread id (the last 36 characters of the file's stem)."""
    return {path.stem[-36:]: path for path in SESSIONS.glob("*/*/*/rollout-*.jsonl")}


def codex_sequence(execs: list[dict], server: str) -> list[tuple] | None:
    """The same from Codex's session logs of the case's threads (its `compacted` records and `function_call`s); None when a log is
    missing. The exec stream the journal keeps has no compaction marker."""
    seq, seen = [], set()
    for record in execs:
        thread = record.get("thread")
        if not thread or thread in seen:
            continue
        seen.add(thread)
        path = session_index().get(thread)
        if path is None:
            return None
        with path.open(encoding="utf-8") as lines:
            for line in lines:
                if '"type":"compacted"' in line[:400]:
                    seq.append(("compact",))
                elif '"function_call"' in line[:300]:
                    payload = json.loads(line).get("payload") or {}
                    if payload.get("type") == "function_call":
                        name = payload.get("name")
                        seq.append((kind_of_call(f"{payload.get('namespace', '')}__{name}", server), name))
    return seq


def regrounded(seq: list[tuple]) -> list[bool]:
    """For each compaction, whether one of the next REGROUND_CALLS calls (frames not counted) was a loci recall."""
    out = []
    for i, step in enumerate(seq):
        if step[0] == "compact":
            following = [s for s in seq[i + 1:] if s[0] in ("loci", "call")][:REGROUND_CALLS]
            out.append(any(s[0] == "loci" and s[1] == "recall" for s in following))
    return out


def open_claims(store: Path) -> list:
    """The claims in force of a copy of a store (the run folder stays as it was)."""
    import loci
    with tempfile.TemporaryDirectory() as tmp:
        copy = Path(tmp) / "store"
        shutil.copytree(store, copy)
        with loci.open(copy, create=False) as mem:
            return list(mem.claims)


def things_at(claims: list, when: float | None = None) -> list:
    """The things (with a `seen`) of the claims recorded by wall-clock time `when` (all, when None)."""
    from loci import identities, stamps
    cut = None if when is None else stamps.fmt(datetime.fromtimestamp(when, UTC))
    return [t for t in identities.build([c for c in claims if cut is None or c.recorded_at <= cut]).things.values() if t.seen]


def state(case: Path) -> tuple[dict | None, str | None]:
    """A case's summary and, when it is not a finished case, why."""
    if not case.is_dir():
        return None, "case not run"
    path = summary_path(case)
    if not path.is_file():
        return None, "no summary"
    try:
        summary = json.loads(path.read_text(encoding="utf-8"))
    except ValueError:
        return None, "summary unreadable"                      # being written
    if summary.get("status") != "complete":
        return summary, f"status: {summary.get('status')}"[:70]
    if summary.get("invalid"):
        return summary, "invalid"
    return (summary, None) if (case / "rows.jsonl").is_file() else (summary, "no rows.jsonl")


def live_cases(runs: dict[str, Path], now: float) -> list[Path]:
    """The cases with no final summary (`complete` or `ended: ...`) whose files changed within LIVE_S seconds: runs in progress."""
    cases = [c for run in runs.values() if (run / "cases").is_dir() for c in (run / "cases").iterdir() if c.is_dir()]
    return [c for c in cases if not str((state(c)[0] or {}).get("status")).startswith(("complete", "ended"))
            and now - max((f.stat().st_mtime for f in c.iterdir() if f.is_file()), default=0) < LIVE_S]


def object_questions(data: Path, case: str, rows: dict) -> list[dict]:
    """The memory questions that name a kind: {qid, kind, answerable} (answerable: the gold is not `unknown`)."""
    private = data / "private" / case
    gold = {g["qid"]: g for g in jsonl(private / "gold.jsonl")}
    return [{"qid": q["qid"], "kind": q["slots"]["kind"], "answerable": gold[q["qid"]]["gold"].get("type") != "unknown"}
            for q in jsonl(private / "questions.jsonl")
            if (q.get("slots") or {}).get("kind") and q["qid"] in rows and rows[q["qid"]]["scope"] == "memory"
            and gold[q["qid"]]["family"] in OBJECT_FAMILIES]


def capture(case: Path, data: Path, facts: dict, rows: dict, summary: dict) -> dict:
    """The final store against the scene's truth, and the store at each ask against the object questions."""
    from loci.identities import tokens
    claims = open_claims(case / "loci-store")
    final = things_at(claims)
    vocab = vocabulary(final, tokens)
    meta = json.loads((data / "private" / case.name / "case.json").read_text(encoding="utf-8"))
    oracle = jsonl(data / "scripts" / summary["script"] / "perception" / "oracle.jsonl")
    store_at = lru_cache(None)(lambda when: things_at(claims, when))            # the things of the store as written by wall-clock `when`
    scene_at = lru_cache(None)(lambda k: cluster([f for f in oracle if meta["k0"] <= f["k"] <= meta["k0"] + k]))   # the objects shown by frame k
    scene = [{"kind": o["kind"], "person": o["kind"] == "person", "size": size_class(o["ext"]), "matched": holds(o["kind"], vocab, tokens)}
             for o in scene_at(facts["last_k"])]
    asked = {qid: ask for ask in facts["asks"] if ask["time"] is not None for qid in ask["labels"].values()}
    questions = []
    for q in object_questions(data, case.name, rows):
        if q["qid"] in asked:
            ask = asked[q["qid"]]
            things, shown = store_at(ask["time"]), scene_at(facts["last_k"] if ask["now_k"] is None else ask["now_k"])
            questions.append({**q, "held": holds(q["kind"], vocabulary(things, tokens), tokens), "stored": instances(q["kind"], things, tokens),
                              "truth": sum(holds(q["kind"], [words(o["kind"], tokens)], tokens) for o in shown)})
    return {"things": len(final), "scene": scene, "questions": questions}


def analyse_case(case: Path, summary: dict, qids: set[str], data: Path, loci_arm: bool) -> dict:
    rows = {r["qid"]: r for r in jsonl(case / "rows.jsonl")}
    answers = {a["qid"]: a for a in jsonl(case / "answers.jsonl")}
    memory = [q for q in qids if rows[q]["scope"] == "memory"]
    events = [e for e in jsonl(calls_path(case)) if e.get("event")]
    execs = sorted((e for e in jsonl(calls_path(case)) if not e.get("event")), key=lambda r: r.get("i", 0))
    facts = journal(events)
    provider = execs[0].get("provider") if execs and execs[0].get("provider") else summary_path(case).name.split(".")[0]
    seq = claude_sequence(execs, facts["server"]) if provider == "claude" else codex_sequence(execs, facts["server"])
    out = {"provider": provider, "frames": facts["frames"], "n_questions": len(qids), "n_memory": len(memory),
           "memory_families": dict(Counter(rows[q].get("family", "?") for q in memory)),
           "score_all": mean_of(rows[q]["score"] for q in qids), "score_memory": mean_of(rows[q]["score"] for q in memory),
           "memory_unknown": sum((answers.get(q, {}).get("answer") or {}).get("type") == "unknown" for q in memory),
           "memory_answered": sum(q in answers for q in memory),
           "compactions": None if seq is None else sum(s[0] == "compact" for s in seq),
           "tokens_in": (summary.get("tokens") or {}).get("in"), "tokens_out": (summary.get("tokens") or {}).get("out"),
           "wall_min": summary["run_s"] / 60 if summary.get("run_s") is not None else None}
    if loci_arm:
        remember = [c for c in facts["calls"] if c["tool"] == "remember"]
        accepted = [c for c in remember if not refused(c)]
        found = lookups(facts["asks"])
        out |= {"remember": len(remember), "refused": len(remember) - len(accepted),
                "seen_entries": sum(len(c["args"].get("seen") or []) for c in accepted),
                "recall": sum(c["tool"] == "recall" for c in facts["calls"]),
                "memory_read": sum(ask["read"].get(label, False) for ask in facts["asks"]
                                   for label, qid in ask["labels"].items() if qid in memory),
                "lookups": len(found), "lookups_found": sum(f["found"] for f in found), "lookups_note_only": sum(f["note_only"] for f in found),
                "regrounded": None if seq is None else regrounded(seq), **capture(case, data, facts, rows, summary)}
    return out


def table(headers: list[str], body: list[list[str]]) -> list[str]:
    lines = ["| " + " | ".join(headers) + " |", "| " + " | ".join("---" for _ in headers) + " |"]
    return lines + ["| " + " | ".join(row) + " |" for row in body] + [""]


def fx(value: float | None, spec: str, scale: float = 1.0) -> str:
    return "n/a" if value is None else format(value / scale, spec)


def aggregate(cases: list[dict]) -> dict:
    """One arm's numbers over its cases (each a dict of analyse_case)."""
    total = lambda key: sum(c.get(key) or 0 for c in cases)
    scene = [o for c in cases for o in c.get("scene", [])]
    questions = [q for c in cases for q in c.get("questions", []) if q["answerable"]]
    ground = [g for c in cases for g in c.get("regrounded") or []]
    compactions = [c["compactions"] for c in cases if c["compactions"] is not None]

    def covered(objects):
        return {"matched": sum(o["matched"] for o in objects), "n": len(objects)}
    out = {"cases": len(cases), "questions": total("n_questions"), "memory_questions": total("n_memory"),
           "score_all": mean_of(c["score_all"] for c in cases), "score_memory": mean_of(c["score_memory"] for c in cases),
           "memory_unknown": total("memory_unknown"), "memory_answered": total("memory_answered"),
           "memory_families": dict(sum((Counter(c["memory_families"]) for c in cases), Counter())),
           "compactions": mean_of(compactions), "compactions_median": statistics.median(compactions) if compactions else None,
           "tokens_in": mean_of(c["tokens_in"] for c in cases), "tokens_out": mean_of(c["tokens_out"] for c in cases),
           "wall_min": mean_of(c["wall_min"] for c in cases)}
    if "remember" in cases[0]:
        frames = max(1, total("frames"))
        out |= {"remember_a_frame": total("remember") / frames, "recall_a_frame": total("recall") / frames,
                "things_a_remember": total("seen_entries") / max(1, total("remember") - total("refused")),
                "things_a_case": mean_of(c["things"] for c in cases), "refused": total("refused"), "remember": total("remember"),
                "coverage": {"all": covered(scene), "persons": covered([o for o in scene if o["person"]]),
                             "objects": covered([o for o in scene if not o["person"]]),
                             **{label: covered([o for o in scene if not o["person"] and o["size"] == label]) for label, _ in SIZES}},
                "object_questions": {"held": sum(q["held"] for q in questions), "n": len(questions)},
                "instances": {"matched": sum(min(q["stored"], q["truth"]) for q in questions), "truth": sum(q["truth"] for q in questions),
                              "over": sum(max(0, q["stored"] - q["truth"]) for q in questions)},
                "memory_read": total("memory_read"),
                "lookups": total("lookups"), "lookups_found": total("lookups_found"), "lookups_note_only": total("lookups_note_only"),
                "regrounded": sum(ground), "compactions_seen": len(ground)}
    return out


def paired(arm: list[dict], other: list[dict], key: str) -> tuple | None:
    """Mean difference of a per-case value, arm minus other, over the cases where both have it."""
    return interval([a[key] - o[key] for a, o in zip(arm, other, strict=True) if a[key] is not None and o[key] is not None])


def report(names: list[str], by_arm: dict[str, list[dict]], agg: dict[str, dict], baseline: str) -> tuple[list[str], dict]:
    """The tables, and the paired differences (arm -> reference -> all|memory -> (mean, low, high))."""
    refs = list(dict.fromkeys(r for r in (baseline, "loci") if r in by_arm))
    diffs = {n: {r: {k: paired(by_arm[n], by_arm[r], f"score_{k}") for k in ("all", "memory")} for r in refs if r != n} for n in names}
    sizes = [label for label, _ in SIZES]
    families = ", ".join(f"{f} {k}" for f, k in sorted(agg[names[0]]["memory_families"].items(), key=lambda i: (-i[1], i[0])))
    note = (f"Memory questions are the rows the benchmark scopes `memory` (rows.jsonl `scope`), the others `now`; here: {families}. A score is "
            "the mean over cases of each case's mean, so every case weighs the same whatever its number of questions; the shares below pool "
            "questions, lookups or objects across the cases.")
    lines = ["## Score (mean per case of the benchmark's per-question credit; differences paired per case, 95% t interval)", "", note, ""]
    body = []
    for n in names:
        a = agg[n]
        paired_cells = [show(diffs[n][r][k]) if r != n else "-" for r in refs for k in ("all", "memory")]
        body.append([n, f"{a['questions']} ({a['memory_questions']})", fx(a["score_all"], "+.3f"), fx(a["score_memory"], "+.3f"),
                     pct(a["memory_unknown"], a["memory_answered"]), *paired_cells])
    heads = ["arm", "questions (memory)", "all", "memory", "memory answers unknown"]
    lines += table([*heads, *[f"{k} - {r}" for r in refs for k in ("all", "memory")]], body)
    loci = [n for n in names if "remember_a_frame" in agg[n]]
    if loci:
        head, written, diagnostic = [], [], []
        for n in loci:
            a = agg[n]
            q, i = a["object_questions"], a["instances"]
            cover = [pct(a["coverage"][k]["matched"], a["coverage"][k]["n"]) for k in ("all", "persons", "objects", *sizes)]
            head.append([n, pct(q["held"], q["n"]), pct(a["lookups_found"], a["lookups"]), pct(a["lookups_note_only"], a["lookups"])])
            written.append([n, f"{a['remember_a_frame']:.2f}", f"{a['things_a_remember']:.2f}", pct(a["refused"], a["remember"]),
                            f"{a['recall_a_frame']:.3f}", pct(a["memory_read"], a["memory_questions"]), pct(a["regrounded"], a["compactions_seen"])])
            diagnostic.append([n, f"{a['things_a_case']:.1f}", *cover, pct(i["matched"], i["truth"]), str(i["over"])])
        lines += ["## Headline: what the mission's questions needed (loci arms)", ""]
        lines += table(["arm", "answerable object questions: the store held a thing of the asked kind when asked",
                        "question-time what= lookups that found a thing", "...that found only a note (a miss)"], head)
        lines += ["## Capture and reading (loci arms; things / remember over accepted remembers)", ""]
        lines += table(["arm", "remember / frame", "things / remember", "refused remembers", "recall / frame",
                        "memory answers after a recall in their ask", f"recall within {REGROUND_CALLS} calls after a compaction"], written)
        lines += ["## Diagnostic (loci arms; against the release's oracle and its label list, not the mission: VISION section 8)", ""]
        lines += table(["arm", "things / case (final store)", "scene objects covered (final store)", "persons", "other objects",
                        *[f"objects {label}" for label in sizes], "asked kinds' instances held at ask time (of the oracle's shown so far)",
                        "things above the oracle's count for the asked kinds"], diagnostic)
    lines += ["## Cost (a case)", ""]
    cost = [[n, f"{fx(agg[n]['compactions_median'], '.0f')}, {fx(agg[n]['compactions'], '.1f')}", fx(agg[n]["tokens_in"], ".2f", 1e6),
             fx(agg[n]["tokens_out"], ".1f", 1e3), fx(agg[n]["wall_min"], ".1f")] for n in names]
    lines += table(["arm", "compactions (median, mean)", "input tokens (M)", "output tokens (k)", "wall minutes"], cost)
    return lines, diffs


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="stb_round.py", description=__doc__.splitlines()[0])
    p.add_argument("--data", type=Path, required=True, help="the release the cases were compiled from")
    p.add_argument("--baseline", default="none", help="the arm the others are paired against")
    p.add_argument("--json", type=Path, help="write everything machine-readable here")
    p.add_argument("--allow-live", action="store_true", help=f"read a run folder with a case still running (changed within {LIVE_S}s)")
    p.add_argument("arms", nargs="+", metavar="NAME=RUN")
    a = p.parse_args(argv)
    arms = {name: Path(run) for name, run in (item.split("=", 1) for item in a.arms)}
    if a.baseline not in arms:
        p.error(f"--baseline {a.baseline} is not one of the arms {list(arms)}")
    if not (a.data / "private").is_dir():
        p.error(f"{a.data} holds no private/ (the release data)")
    live = [] if a.allow_live else live_cases(arms, time.time())
    if live:
        print(f"refusing a live run: {len(live)} case(s) have no final summary and changed in the last {LIVE_S // 60} minutes "
              f"(first: {live[0]}); wait for it, or pass --allow-live", file=sys.stderr)
        return 2
    cases = sorted({c.name for run in arms.values() if (run / "cases").is_dir() for c in (run / "cases").iterdir()})
    found = {name: {c: state(run / "cases" / c) for c in cases} for name, run in arms.items()}
    common = [c for c in cases if all(found[n][c][1] is None for n in arms)]
    dropped = {c: {n: found[n][c][1] for n in arms if found[n][c][1]} for c in cases if c not in common}
    print(f"# {len(common)} of {len(cases)} cases finished by every arm ({', '.join(arms)}); baseline {a.baseline}\n")
    reasons = Counter((n, why) for c in dropped for n, why in dropped[c].items())
    for (n, why), count in sorted(reasons.items()):
        print(f"- dropped, arm {n}: {count} case(s), {why}: " + ", ".join(c[:6] for c in dropped if dropped[c].get(n) == why))
    print()
    if not common:
        return 1
    qids = {c: set.intersection(*({r["qid"] for r in jsonl(run / "cases" / c / "rows.jsonl")} for run in arms.values())) for c in common}
    by_arm, per_case = {}, {}
    for name, run in arms.items():
        loci_arm = any((run / "cases" / c / "loci-store").is_dir() for c in common)
        by_arm[name] = [analyse_case(run / "cases" / c, found[name][c][0], qids[c], a.data, loci_arm) for c in common]
        per_case[name] = dict(zip(common, by_arm[name], strict=True))
    agg = {name: aggregate(cases_) for name, cases_ in by_arm.items()}
    lines, diffs = report(list(arms), by_arm, agg, a.baseline)
    print("\n".join(lines))
    if a.json:
        a.json.write_text(json.dumps({"data": str(a.data), "arms": {n: str(r) for n, r in arms.items()}, "baseline": a.baseline,
                                      "cases": common, "dropped": dropped, "aggregate": agg, "paired": diffs, "per_case": per_case},
                                     indent=1, default=str), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
