"""The scoreboard reads each registered run from its own folder: scores from complete units only, tokens, time and dollars per unit."""
import json

from loci_bench import scoreboard


def _vsi_out(root, arm_runs):
    """A vsi_bench output: plan.json plans every (video, arm) of ARM_RUNS; each value is a run's (status, score, tokens detail)."""
    loop = root / "loop"
    loop.mkdir(parents=True)
    items = [{"arm": arm} for (_, arm) in arm_runs] + [{"arm": "none"}]          # one more `none` planned, never started (budget)
    (loop / "plan.json").write_text(json.dumps({"model": "claude-haiku-5-5", "effort": "xhigh", "packages": str(root / "p"), "runs": items}),
                                    encoding="utf-8")
    for (video, arm), (status, score, detail) in arm_runs.items():
        folder = loop / "runs" / f"{video}-s0" / arm
        folder.mkdir(parents=True)
        (folder / "run.json").write_text(json.dumps({"status": status}), encoding="utf-8")
        (folder / "asks.jsonl").write_text(json.dumps({"questions": [{"id": "q1", "core": True}]}) + "\n", encoding="utf-8")
        question = {"id": "q1", "graded": True, "family": "vsi:object_counting", "score": score, "trigger": "end", "covered": True,
                    "confidently_wrong": False, "unknown": False, "answered": True}
        process = {"tokens_detail": detail, "seconds": 120.0, "dollars": 0.05}
        (folder / "grades.json").write_text(json.dumps({"arm": arm, "questions": [question], "process": process}), encoding="utf-8")


def test_a_vsi_arm_is_scored_on_its_complete_runs_and_counts_what_was_planned(tmp_path):
    detail = {"input": 100, "cache_read": 800, "cache_creation": 100, "output": 50}
    _vsi_out(tmp_path / "out", {("v1", "none"): ("complete", 1.0, detail), ("v2", "none"): ("complete", 0.5, detail),
                                ("v3", "none"): ("incomplete", 0.0, detail)})
    [row] = scoreboard.vsi_rows({"out": str(tmp_path / "out"), "subset": "s"})
    assert (row["arm"], row["model"], row["effort"]) == ("none", "claude-haiku-5-5", "xhigh")
    assert (row["units"], row["planned"], row["questions"]) == (2, 4, 2)          # the cut-off run is counted, never scored
    assert row["micro"] == 0.75 and row["tokens_in"] == 1000 and row["cached"] == 0.8 and row["tokens_out"] == 50
    assert row["seconds"] == 120.0 and row["dollars_total"] == 0.1


def test_a_stbench_row_reads_each_maps_headline_and_the_cases_usage(tmp_path):
    case = {"status": "complete", "wall_s": {"task": 10.0, "observe": 50.0}, "cost_usd": 2.0,
            "usage": {"models": {"m": {"tokens_in": 1_000_000, "tokens_cached_in": 900_000, "tokens_out": 1000}}}}
    results = {"system": "claude:sonnet", "reasoning": "xhigh", "cases": [case, case, {"status": "failed"}],
               "layouts": {"apartment_a": {"headline": {"mean": 0.6, "ci": [0.5, 0.7]}}}}
    (tmp_path / "results.json").write_text(json.dumps(results), encoding="utf-8")
    [row] = scoreboard.stbench_rows({"results": str(tmp_path), "data": "0.11.0", "date": "2026-10-18 00:16"})
    assert (row["model"], row["effort"], row["arm"], row["units"], row["planned"]) == ("claude:sonnet", "xhigh", "none", 2, 3)
    assert row["tokens_in"] == 1_000_000 and row["cached"] == 0.9 and row["seconds"] == 60.0 and row["dollars_total"] == 4.0
    text = scoreboard.markdown([row])
    assert "| 0.11.0 | 2026-10-18 | claude:sonnet | xhigh | none | 2/3 | +0.600 [+0.500, +0.700] | - | - | 1.00M | 90% | 1k | 1.0 | 2.000 | 4.00 |" in text


def test_a_registered_run_whose_folder_is_gone_is_shown_missing_not_dropped(tmp_path):
    registry = tmp_path / "runs.toml"
    registry.write_text(f'[[vsi]]\nsubset = "s"\nout = "{(tmp_path / "gone").as_posix()}"\n\n'
                        f'[[stbench]]\ndata = "d"\nresults = "{(tmp_path / "gone2").as_posix()}"\n', encoding="utf-8")
    text = scoreboard.markdown(scoreboard.collect(registry))
    assert text.count("missing:") == 2
    published = tmp_path / "scoreboard.md"
    published.write_text("Previous results", encoding="utf-8")
    assert scoreboard.main(["--registry", str(registry), "--write"]) == 1
    assert published.read_text(encoding="utf-8") == "Previous results"


def test_registry_paths_follow_the_registry_when_it_moves(tmp_path):
    (tmp_path / "runs.toml").write_text('[[vsi]]\nsubset = "smoke"\nout = "results/vsi"\n[[stbench]]\ndata = "smoke"\nresults = "results/stb"\n', encoding="utf-8")
    _vsi_out(tmp_path / "results/vsi", {("v1", "none"): ("complete", 1.0, {})})
    stb = tmp_path / "results/stb"
    stb.mkdir()
    (stb / "results.json").write_text('{"system": "claude:sonnet", "cases": []}', encoding="utf-8")
    vsi, stbench = scoreboard.collect(tmp_path / "runs.toml")
    assert vsi["model"] == "claude-haiku-5-5" and vsi["micro"] == 1.0
    assert stbench["model"] == "claude:sonnet"
    assert scoreboard.main(["--registry", str(tmp_path / "runs.toml"), "--write"]) == 0
    assert (tmp_path / "scoreboard.md").read_text(encoding="utf-8") == scoreboard.markdown([vsi, stbench])


def _stb(model, effort, arm, data, date, mean, units=42, variant=""):
    return {"benchmark": "stbench", "model": model, "effort": effort, "arm": arm, "data": data, "date": date, "variant": variant,
            "units": units, "planned": 42, "maps": {m: {"mean": mean} for m in scoreboard.MAPS}}


def test_the_top_shows_each_models_newest_run_with_and_without_loci_and_leaves_variants_out():
    rows = [_stb("claude:sonnet", "xhigh", "none", "0.11.0", "2026-10-16", 0.1),
            _stb("claude:sonnet", "xhigh", "none", "0.11.0", "2026-10-18", 0.6),
            _stb("claude:sonnet", "xhigh", "loci (C)", "0.11.0", "2026-10-19", 0.9, variant="compaction at 50k")]
    best = scoreboard.latest(rows, "stbench")
    assert best[("sonnet", "xhigh", "none")]["date"] == "2026-10-18" and ("sonnet", "xhigh", "loci") not in best
    text = "\n".join(scoreboard.summary(rows))
    assert "| sonnet | xhigh | **+0.60 / +0.60 / +0.60** · 0.11.0, 2026-10-18, 42/42 | - |" in text
    assert "| luna | - | not run: vsi_bench drives Claude Code only | not run: vsi_bench drives Claude Code only |" in text


def test_a_loci_cell_on_other_cases_names_its_own_reference_and_a_thin_run_is_partial():
    rows = [_stb("codex:gpt-6.1-sol", "medium", "none", "42 cases", "2026-10-15 18:58", 0.5),
            _stb("codex:gpt-6.1-sol", "medium", "none", "12 fresh", "2026-10-15 04:23", 0.3, units=12),
            _stb("codex:gpt-6.1-sol", "medium", "loci (C)", "12 fresh", "2026-10-15 16:44", 0.4, units=12)]
    line = next(x for x in scoreboard.summary(rows) if x.startswith("| sol | medium"))
    assert "**+0.50 / +0.50 / +0.50** · 42 cases" in line and "its reference on these cases **+0.30 / +0.30 / +0.30**" in line
    assert "(partial)" in line                                                   # 12 of 42 planned
    same = [_stb("claude:opus", "medium", "none", "42 cases", "2026-10-16", 0.5), _stb("claude:opus", "medium", "loci (C)", "42 cases", "2026-10-17", 0.4)]
    line = next(x for x in scoreboard.summary(same) if x.startswith("| opus | medium"))
    assert "reference" not in line                                               # the pair is the cell beside it
