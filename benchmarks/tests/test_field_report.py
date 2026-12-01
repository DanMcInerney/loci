"""T3 field missions' report (FIELD-MISSIONS.md §3): arms pair on (template, seed) and question slot against a baseline;
whatever is unpaired is missing, never 0; the paired difference is the mean over units of the per-unit mean over shared
slots; the re-ground rate gets an exact McNemar. Reads hand-written run folders; no model, no simulator."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from loci_bench import field_report, field_stats
from loci_bench.errors import BenchError

LOOKS = (12, 24)                 # quick's looks with four templates (field_bench.look_sizes)


def q(slot: str, score: float, trigger: str = "after_loss", **extra) -> dict:
    return {"trigger": trigger, "slot": slot, "family": "count", "score": score, "graded": True, "memory": True,
            "covered": True, "confidently_wrong": False, "unknown": False, **extra}


def run(out: Path, template: str, seed: int, arm: str, questions: list[dict], reground: list[bool], status="complete",
        process: dict | None = None, writes: dict | None = None, scenario: str | None = None,
        memory: str | None = None, **meta):
    """A run folder. Its scenario.json is the task's, so two arms of one task share it; SCENARIO says another world. MEMORY is the
    arm's memory kind as grades.json records it; META goes to run.json (a `fingerprint`, say)."""
    folder = out / "runs" / f"{template}-s{seed}" / arm
    folder.mkdir(parents=True)
    (folder / "scenario.json").write_text(json.dumps({"task": scenario or f"{template}-s{seed}"}), encoding="utf-8")
    (folder / "run.json").write_text(json.dumps({"status": status, **meta}), encoding="utf-8")
    (folder / "grades.json").write_text(json.dumps({"questions": questions, "process": {"reground": reground, **(process or {})},
                                                    "writes": writes, "memory": memory}), encoding="utf-8")


@pytest.fixture
def out(tmp_path):
    """Three paired units. Post-loss scores (base -> x), by slot:
      s1: q1 0.2 -> 0.6, q2 0.4 -> 0.4         unit difference mean(0.4, 0.0) = 0.2
      s2: q1 0.5 -> 0.5, q2 0.5 -> 0.9         unit difference mean(0.0, 0.4) = 0.2
      s3: q1 0.0 -> 0.5; x alone also has q2 0.6 (the baseline never saw it)   unit difference 0.5 (one shared slot)
    plus seed 4, which only the baseline ran. The first re-ground after a loss: base no, no, yes; x yes, yes, yes."""
    run(tmp_path, "scout_follow", 1, "base", [q("q1", 0.2), q("q2", 0.4)], [False])
    run(tmp_path, "scout_follow", 1, "x", [q("q1", 0.6), q("q2", 0.4)], [True])
    run(tmp_path, "scout_follow", 2, "base", [q("q1", 0.5), q("q2", 0.5)], [False])
    run(tmp_path, "scout_follow", 2, "x", [q("q1", 0.5), q("q2", 0.9)], [True])
    run(tmp_path, "scout_follow", 3, "base", [q("q1", 0.0)], [True])
    run(tmp_path, "scout_follow", 3, "x", [q("q1", 0.5), q("q2", 0.6)], [True])
    run(tmp_path, "scout_follow", 4, "base", [q("q1", 0.9)], [True])
    return tmp_path


def test_paired_difference_is_the_mean_over_units_of_the_shared_slots_and_unpaired_slots_are_not_zero(out):
    """A slot only one arm answered is left out of the difference and counted as unpaired: scoring it against 0 would give
    0.2333 (the pooled mean of 0.4, 0, 0, 0.4, 0.5, 0.6 over six) instead of the hand value (0.2 + 0.2 + 0.5) / 3 = 0.3."""
    value = field_report.report(out, "base")
    block = value["paired"]["x"]
    assert block["pairs"] == 3
    assert block["score_post_loss"]["n"] == 3
    assert block["score_post_loss"]["diff"] == pytest.approx(0.3)
    assert block["unpaired_slots"] == {"only_arm": 1, "only_baseline": 0}
    assert block["score_post_loss"]["lo"] == pytest.approx(0.2)           # every resample of {0.2, 0.2, 0.5} is at least 0.2
    assert 0.4 - 1e-9 <= block["score_post_loss"]["hi"] <= 0.5 + 1e-9    # and the 95th percentile of their means is 0.4 or 0.5


def test_a_unit_only_one_arm_ran_is_listed_missing_and_is_not_paired_as_zero(out):
    """Seed 4 has a baseline run and no x run: it is a missing row, the pair count stays 3 and the baseline's own summary
    still counts it."""
    value = field_report.report(out, "base")
    assert {"template": "scout_follow", "seed": 4, "arm": "base", "reason": "no graded run of x"} in value["missing"]
    assert value["paired"]["x"]["pairs"] == 3
    assert value["arms"]["base"]["graded"] == 4 and value["arms"]["x"]["graded"] == 3


def test_an_arm_that_never_asked_a_kind_of_question_has_no_score_for_it_not_a_zero(out):
    """Only post-loss questions exist here: the fixed-step score is absent (None, `n/a` in the table), not 0."""
    value = field_report.report(out, "base")
    assert value["arms"]["x"]["score_fixed"] is None
    assert "score_fixed" not in value["paired"]["x"]
    assert "n/a" in field_report.markdown(value)


def test_a_run_without_grades_is_missing_and_stays_out_of_the_means(tmp_path):
    """An ungraded run (no grades.json) is reported missing; the arm's mean uses the graded runs only."""
    run(tmp_path, "scout_follow", 1, "base", [q("q1", 0.4)], [True])
    run(tmp_path, "scout_follow", 2, "base", [q("q1", 0.8)], [True])
    folder = tmp_path / "runs" / "scout_follow-s3" / "base"
    folder.mkdir(parents=True)
    value = field_report.report(tmp_path, "base")
    assert value["arms"]["base"]["score_post_loss"] == pytest.approx(0.6)
    assert value["arms"]["base"]["completion"] == 1.0                     # no run.json: completion unknown, not a failure
    (folder / "run.json").write_text(json.dumps({"status": "failed"}), encoding="utf-8")
    value = field_report.report(tmp_path, "base")
    assert value["missing"] == [{"template": "scout_follow", "seed": 3, "arm": "base", "reason": "no grades.json"}]
    assert value["arms"]["base"]["score_post_loss"] == pytest.approx(0.6)
    assert value["arms"]["base"]["completion"] == pytest.approx(2 / 3)


def test_mcnemar_is_exact_on_the_discordant_pairs():
    """Hand values: 5 vs 0 discordant pairs is 2 * (1/2)^5 = 0.0625; 3 vs 1 is 2 * (1 + 4) / 16 = 0.625; none is 1."""
    assert field_report.mcnemar(5, 0) == pytest.approx(0.0625)
    assert field_report.mcnemar(3, 1) == pytest.approx(0.625)
    assert field_report.mcnemar(0, 0) == 1.0
    assert field_report.mcnemar(1, 1) == 1.0


def test_the_reground_test_pairs_the_first_compaction_of_each_unit(out):
    """x re-grounded in all three units, the baseline in one (seed 3): two pairs only x, none only the baseline,
    p = 2 * (1/2)^2 = 0.5. The per-arm rate pools every compaction of every graded run."""
    value = field_report.report(out, "base")
    assert value["mcnemar_reground"]["x"] == {"pairs": 3, "arm_only": 2, "baseline_only": 0, "p": pytest.approx(0.5)}
    assert value["arms"]["x"]["reground_rate"] == 1.0 and value["arms"]["base"]["reground_rate"] == pytest.approx(0.5)


def test_an_unknown_baseline_is_refused_with_the_arms_there_are(out):
    """The baseline must be an arm with runs; the error lists the ones that exist."""
    with pytest.raises(BenchError) as raised:
        field_report.report(out, "loci")
    assert raised.value.code == "unknown_arm" and raised.value.allowed == ["base", "x"]


def test_the_same_data_gives_the_same_interval(out):
    """The bootstrap is seeded: reports of one folder are reproducible."""
    first = field_report.report(out, "base", seed=7)["paired"]["x"]["score_post_loss"]
    second = field_report.report(out, "base", seed=7)["paired"]["x"]["score_post_loss"]
    assert first == second


# --- the primary measure: post-loss questions that needed memory -------------------------------------------------------

@pytest.fixture
def memory_out(tmp_path):
    """Two units. In unit 1 the post-loss slots are
      m1 (memory in both): base 0.2, x 0.8    m2 (memory in both): base 0.4, x 0.6
      v1 (memory for base, in view for x): base 0.0, x 1.0       ctl (arithmetic, not memory in either): 0.5, 1.0
    In unit 2 the one shared post-loss slot is not memory in either arm, so unit 2 has no primary pair. Hand values:
      primary unit 1 = mean(0.6, 0.2) = 0.4; all post-loss rows unit 1 = mean(0.6, 0.2, 1.0, 0.5) = 0.575; unit 2 = 0.4."""
    run(tmp_path, "fetch_return", 1, "base",
        [q("m1", 0.2), q("m2", 0.4), q("v1", 0.0), q("ctl", 0.5, memory=False)], [True])
    run(tmp_path, "fetch_return", 1, "x",
        [q("m1", 0.8), q("m2", 0.6), q("v1", 1.0, memory=False), q("ctl", 1.0, memory=False)], [True])
    run(tmp_path, "fetch_return", 2, "base", [q("c1", 0.1, memory=False)], [False])
    run(tmp_path, "fetch_return", 2, "x", [q("c1", 0.5, memory=False)], [True])
    return tmp_path


def test_the_primary_pairs_only_the_post_loss_slots_both_arms_flagged_memory(memory_out):
    """`v1` needed memory for the baseline but was in view for x: the flag follows what each agent had in view, so the slot
    is not a memory comparison and stays out of the primary; it stays in the all-rows secondary."""
    block = field_report.report(memory_out, "base")["paired"]["x"]
    assert block["score_post_loss_memory"]["n"] == 1
    assert block["score_post_loss_memory"]["diff"] == pytest.approx(0.4)
    assert block["score_post_loss"]["diff"] == pytest.approx((0.575 + 0.4) / 2)


def test_the_arm_summary_leads_with_the_memory_score_and_reports_the_memory_share(memory_out):
    """x's graded post-loss rows: m1 and m2 are memory, v1, ctl and c1 are not (2 of 5 = 0.4); the baseline's are
    m1, m2 and v1, not ctl and c1 (3 of 5 = 0.6). The memory score is over the memory rows only: x (0.8 + 0.6) / 2 = 0.7."""
    value = field_report.report(memory_out, "base")
    assert value["arms"]["x"]["score_post_loss_memory"] == pytest.approx(0.7)
    assert value["arms"]["x"]["memory_share"] == pytest.approx(0.4)
    assert value["arms"]["base"]["memory_share"] == pytest.approx(0.6)
    markdown = field_report.markdown(value)
    assert markdown.index("score_post_loss_memory") < markdown.index("| score_post_loss ")


def test_a_unit_that_drops_out_of_the_primary_or_of_mcnemar_is_listed_missing(memory_out):
    """Unit 2 has no shared memory slot (dropped from the primary pairing); in unit 3 the baseline never compacted (dropped
    from McNemar): both drops are rows in `missing`, once each, not silent."""
    run(memory_out, "fetch_return", 3, "base", [q("m1", 0.2)], [])
    run(memory_out, "fetch_return", 3, "x", [q("m1", 0.4)], [True])
    value = field_report.report(memory_out, "base")
    reasons = {(m["seed"], m["arm"]): m["reason"] for m in value["missing"]}
    assert "primary pairing" in reasons[(2, "x")]
    assert reasons[(3, "base")] == "no compaction: dropped from the re-ground test"
    assert (1, "x") not in reasons and value["mcnemar_reground"]["x"]["pairs"] == 2
    assert len(value["missing"]) == len({json.dumps(m, sort_keys=True) for m in value["missing"]})


def test_plan_questions_are_in_no_share(tmp_path):
    """A plan question is recorded and never graded: its `confidently_wrong` False and `unknown` False must not dilute the
    shares (hand value: one graded unknown row of two graded = 0.5, not 1 of 3)."""
    run(tmp_path, "scout_follow", 1, "base", [q("a", 0.0, unknown=True), q("b", 1.0),
                                              q("p", None, graded=False, family="plan", memory=None, covered=None)], [True])
    row = field_report.report(tmp_path, "base")["arms"]["base"]
    assert row["unknown_share"] == pytest.approx(0.5) and row["confidently_wrong"] == 0.0
    assert "plan" not in row["availability"]


def test_write_and_process_measures_after_the_loss_are_reported_and_paired(tmp_path):
    """remember_calls, new_share, reads_after_loss and the re-ground cost (mean tokens_after_loss) are per-arm columns and paired
    differences: x 24 remembers and 0.6 new, reads [2, 4] -> 3, cost [1000, 3000] -> 2000, against 0, 0.2, 0, 0."""
    rows = [q("m1", 0.5)]
    run(tmp_path, "trail_patrol", 1, "base", rows, [False], process={"reads_after_loss": [0], "tokens_after_loss": [0]},
        writes={"remember_calls": 0, "new_share": 0.2})
    run(tmp_path, "trail_patrol", 1, "x", rows, [True], process={"reads_after_loss": [2, 4], "tokens_after_loss": [1000, 3000]},
        writes={"remember_calls": 24, "new_share": 0.6})
    value = field_report.report(tmp_path, "base")
    x = value["arms"]["x"]
    assert (x["remember_calls"], x["new_share"], x["reads_after_loss"], x["reground_cost"]) == (24, 0.6, 3.0, 2000.0)
    paired = value["paired"]["x"]
    assert paired["reads_after_loss"]["diff"] == pytest.approx(3.0) and paired["reground_cost"]["diff"] == pytest.approx(2000.0)
    assert paired["new_share"]["diff"] == pytest.approx(0.4) and paired["remember_calls"]["diff"] == pytest.approx(24)


def test_a_compaction_hook_mismatch_in_run_json_is_a_warning_in_the_report(tmp_path):
    """run.json's `compaction_hook_mismatch` (the transcript's compactions and the hook's rows disagree) is not lost between
    the runner and the reader: it is a warning row, and shown in report.md."""
    mismatch = {"compact_boundary": 2, "post_compact_rows": 1}
    run(tmp_path, "scout_follow", 1, "base", [q("a", 0.5)], [True], compaction_hook_mismatch=mismatch)
    run(tmp_path, "scout_follow", 2, "base", [q("a", 0.5)], [True])
    value = field_report.report(tmp_path, "base")
    assert value["warnings"] == [{"template": "scout_follow", "seed": 1, "arm": "base", "compaction_hook_mismatch": mismatch}]
    assert "scout_follow seed 1 base" in field_report.markdown(value)


# --- the statistics: the t-interval, quick's two looks, anchors, inert families, the known order, --against ---------------------

def test_the_t_interval_of_a_hand_set():
    """Diffs 0.1..0.5: mean 0.3, sd sqrt(0.10 / 4) = 0.158114, se 0.070711; t(0.975, 4) = 2.776445 gives the half-width 0.19630, and
    the one-sided 90% bound uses t(0.90, 4) = 1.533206: 0.3 + 0.10841 = 0.40841. Fewer than two diffs have no interval."""
    mean, lo, hi = field_stats.t_interval([0.1, 0.2, 0.3, 0.4, 0.5])
    assert (mean, lo, hi) == (pytest.approx(0.3), pytest.approx(0.3 - 0.19630, abs=1e-4), pytest.approx(0.3 + 0.19630, abs=1e-4))
    assert field_stats.upper_bound([0.1, 0.2, 0.3, 0.4, 0.5]) == pytest.approx(0.40841, abs=1e-4)
    assert field_stats.t_interval([0.3]) is None and field_stats.upper_bound([]) is None


def test_quick_stops_at_the_first_look_when_the_interval_excludes_zero():
    """Twelve diffs 0.2/0.3/0.4 (four each): mean 0.3, sd 0.0853, se 0.02462, t(0.975, 11) = 2.2010: [0.246, 0.354] is above 0, so
    quick stops 'better' at look 1; the mirrored diffs stop 'worse'."""
    better = [0.2, 0.3, 0.4] * 4
    got = field_report.sequential(better, looks=LOOKS)
    assert (got["decision"], got["look"], got["n"]) == ("better", 1, 12)
    assert got["lo"] == pytest.approx(0.3 - 2.2010 * 0.02462, abs=1e-3)
    assert field_report.sequential([-d for d in better], looks=LOOKS)["decision"] == "worse"


def test_quick_stops_not_better_when_the_upper_bound_is_below_the_margin():
    """Twelve diffs +-0.02: mean 0, se 0.00603, t(0.90, 11) = 1.3634: the one-sided 90% upper bound 0.0082 is under +0.05 while the 95%
    interval [-0.013, 0.013] still holds 0, so quick stops 'not better' (not 'extend')."""
    got = field_report.sequential([0.02, -0.02] * 6, looks=LOOKS)
    assert got["decision"] == "not better" and got["upper90"] == pytest.approx(0.0082, abs=5e-4)
    assert got["lo"] < 0 < got["hi"]


def test_quick_extends_when_the_first_look_is_ambiguous_and_the_second_decides_or_gives_up():
    """Twelve diffs +0.4/-0.2: mean 0.1, interval [-0.099, 0.299], upper bound 0.223: undecided at look 1 -> extend. Repeated to 24
    (planned 24, look 2): mean 0.1, se 0.06255, t(0.975, 23) = 2.0687, interval [-0.029, 0.229] -> 'inconclusive at quick'. Instead the
    first twelve +0.6/-0.2 (mean 0.2, interval [-0.066, 0.466]) plus twelve 0.3 give mean 0.25, se 0.0599: [0.126, 0.374] -> 'better'."""
    ambiguous = [0.4, -0.2] * 6
    assert field_report.sequential(ambiguous, looks=LOOKS)["decision"] == "extend"
    assert field_report.sequential(ambiguous * 2, looks=LOOKS)["decision"] == "inconclusive at quick"
    first = [0.6, -0.2] * 6
    assert field_report.sequential(first, looks=LOOKS)["decision"] == "extend"
    second = field_report.sequential(first + [0.3] * 12, looks=LOOKS)
    assert (second["decision"], second["look"]) == ("better", 2)
    assert second["lo"] == pytest.approx(0.25 - 2.0687 * 0.0599, abs=2e-3)


def test_the_look_follows_the_pairs_planned_not_the_ones_that_count():
    """Anchors and failed runs shorten the diffs but not the plan: nine counted diffs of twelve planned pairs are still look 1, and a
    plan of 14 is look 2. One diff has no interval and cannot stop; beyond 24 planned there is no sequential design and an
    undecided interval is plainly 'inconclusive'."""
    spread = [0.4, -0.2, 0.4, -0.2, 0.4, -0.2, 0.4, -0.2, 0.4]
    assert field_report.sequential(spread, planned=12, looks=LOOKS)["look"] == 1
    assert field_report.sequential(spread, planned=14, looks=LOOKS)["look"] == 2
    assert field_report.sequential([0.3], planned=12, looks=LOOKS)["decision"] == "extend"
    assert field_report.sequential([0.4, -0.2] * 15, planned=30, looks=LOOKS)["decision"] == "inconclusive"


def test_the_stop_rule_knows_its_looks_a_fifth_template_moves_them_and_a_profile_with_none_never_extends():
    """The same 15 ambiguous pairs (+0.4/-0.2) are look 2 of quick's (12, 24) and its look 1 with five templates, (15, 30): 'extend'
    there, 'inconclusive at quick' here. Without looks (scripted, smoke, full) there is no look, the error is a plain 5%, and an
    undecided interval is 'inconclusive', never 'extend' and never 'at quick'."""
    ambiguous = [0.4, -0.2] * 7 + [0.4]
    assert field_report.sequential(ambiguous, looks=(12, 24))["look"] == 2
    assert field_report.sequential(ambiguous, looks=(12, 24))["decision"] == "inconclusive at quick"
    five = field_report.sequential(ambiguous, looks=(15, 30))
    assert (five["look"], five["decision"], five["type_i_error"]) == (1, "extend", 0.083)
    single = field_report.sequential(ambiguous)
    assert (single["look"], single["looks"], single["decision"], single["type_i_error"]) == (None, None, "inconclusive", 0.05)
    assert field_report.sequential(ambiguous, looks=(12, 24))["looks"] == [12, 24]


def test_the_overall_type_i_error_is_printed_beside_the_stop_rule_only_when_quicks_two_looks_apply(out):
    """Two looks at 5% each give about 8%: the report carries it and the markdown says so when it is given quick's looks. A report
    without looks (scripted, smoke, full, the bare CLI) says 'Difference over 3 pairs', never 'Quick's stop rule', and carries 5%."""
    value = field_report.report(out, "base", looks=LOOKS)
    assert value["type_i_error"] == pytest.approx(0.083)
    text = field_report.markdown(value)
    assert "type I error of about 8%" in text and "Quick's stop rule, look 1 of 2 (3 pairs)" in text
    plain = field_report.report(out, "base")
    text = field_report.markdown(plain)
    assert plain["type_i_error"] == 0.05 and "Difference over 3 pairs" in text and "Quick's stop rule" not in text and "inconclusive at quick" not in text


def test_runs_pair_only_when_their_scenario_files_are_byte_identical_otherwise_the_unit_is_missing(tmp_path):
    """Seeds 1 and 2 share a world in both arms (x 0.7 and 0.6 against base 0.5 and 0.3: differences 0.2 and 0.3, mean 0.25); in seed 3
    x ran another world (0.9 against 0.1): not the same task, so it is a missing row and not a third pair (0.4 would make the mean 0.3).
    The same holds across two outputs (`against`): a baseline run on a changed scene is not paired."""
    for seed, base, x, world in ((1, 0.5, 0.7, None), (2, 0.3, 0.6, None), (3, 0.1, 0.9, "another")):
        run(tmp_path / "a", "scout_follow", seed, "base", [q("c", base)], [True])
        run(tmp_path / "a", "scout_follow", seed, "x", [q("c", x)], [True], scenario=world)
    value = field_report.report(tmp_path / "a", "base")
    reason = "scenario.json differs between x and base: not the same task, not paired"
    assert value["paired"]["x"]["pairs"] == 2 and value["paired"]["x"]["score_post_loss"]["diff"] == pytest.approx(0.25)
    assert {"template": "scout_follow", "seed": 3, "arm": "x", "reason": reason} in value["missing"]
    for seed, score in ((1, 0.5), (2, 0.3), (3, 0.1)):
        run(tmp_path / "b", "scout_follow", seed, "base", [q("c", score)], [True], scenario="old scene" if seed == 2 else None)
    value = field_report.report(tmp_path / "a", "base", against=tmp_path / "b")
    assert value["paired"]["x"]["pairs"] == 1 and value["paired"]["x"]["score_post_loss"]["diff"] == pytest.approx(0.2)     # seed 1 only
    assert sorted((m["seed"], m["arm"]) for m in value["missing"] if "scenario.json differs" in m["reason"]) == [(2, "base"), (2, "x"), (3, "x")]


def test_the_reground_share_is_paired_per_task_over_every_loss_and_judged_by_the_same_stop_rule(tmp_path):
    """Per task the share of its losses followed by a re-ground, arm minus baseline: task 1 base [F,F,T] 1/3, x [T,T,F] 2/3 -> +1/3;
    task 2 base [T,F,F] 1/3, x [T,T,T] 1 -> +2/3; task 3 base [T,T,F] 2/3, x [F,T,F] 1/3 -> -1/3 (mean 2/9, sd 0.5092, se 0.29397,
    t(0.975, 2) = 4.3027: [-1.0426, 1.4871]: 'inconclusive'). Task 4 compacted in the baseline only: not paired, listed missing.
    The McNemar test still reads the first loss alone (x only: task 1; base only: task 3). A run with one loss in three would
    read 1/3 here, not 0 or 1."""
    shares = {1: ([False, False, True], [True, True, False]), 2: ([True, False, False], [True, True, True]),
              3: ([True, True, False], [False, True, False]), 4: ([True], [])}
    for seed, (base, x) in shares.items():
        run(tmp_path, "scout_follow", seed, "base", [q("a", 0.5)], base)
        run(tmp_path, "scout_follow", seed, "x", [q("a", 0.5)], x)
    value = field_report.report(tmp_path, "base")
    block = value["paired"]["x"]["reground_share"]
    assert (block["n"], block["mean"]) == (3, pytest.approx(2 / 9))
    assert (block["lo"], block["hi"]) == (pytest.approx(-1.0426, abs=2e-3), pytest.approx(1.4871, abs=2e-3))
    assert block["decision"] == "inconclusive" and block["looks"] is None
    assert value["mcnemar_reground"]["x"] == {"pairs": 3, "arm_only": 1, "baseline_only": 1, "p": 1.0}
    assert {"template": "scout_follow", "seed": 4, "arm": "x", "reason": "no compaction: dropped from the re-ground test"} in value["missing"]
    assert "Re-ground share after a loss (every loss of a task, arm minus baseline, 3 tasks): mean 0.222" in field_report.markdown(value)


def test_incomplete_runs_and_runs_cut_off_the_planned_losses_are_warnings(tmp_path):
    """A run whose session ended failed or incomplete keeps only the slots it reached (the rest are missing, never 0), and one whose
    compactions did not match the planned losses (`loss_mismatch`) is a run the arm did not play as planned: both are listed under
    warnings and in report.md, so a missing slot is never mistaken for a quiet arm."""
    cut = {"schedule": [7, 14, 21], "compact_boundary": 1, "post_compact_rows": 1}
    run(tmp_path, "scout_follow", 1, "base", [q("a", 0.5)], [True], loss_mismatch=cut)
    run(tmp_path, "scout_follow", 2, "base", [q("a", 0.5)], [True], status="failed")
    run(tmp_path, "scout_follow", 3, "base", [q("a", 0.5)], [True])
    value = field_report.report(tmp_path, "base")
    assert value["warnings"] == [{"template": "scout_follow", "seed": 1, "arm": "base", "loss_mismatch": cut},
                                 {"template": "scout_follow", "seed": 2, "arm": "base", "status": "failed"}]
    text = field_report.markdown(value)
    assert "scout_follow seed 1 base: loss_mismatch" in text and "scout_follow seed 2 base: status failed" in text


def test_the_cli_drops_the_families_admission_found_predictable_like_the_bench(tmp_path, monkeypatch):
    """families.json has one reader, `dropped_families`, and the bare CLI applies it too: `heard` (the constant answer predicts it)
    is left out of the primary. Two tasks, count base 0.2 x 0.6, heard base 0.0 x 1.0: counting both gives a primary difference of
    0.7, with `heard` dropped it is 0.4. A missing or broken file drops nothing."""
    bench = tmp_path / "bench"
    bench.mkdir()
    monkeypatch.setattr(field_report, "BENCH", bench)
    assert field_report.dropped_families() == []
    (bench / "families.json").write_text("{not json", encoding="utf-8")
    assert field_report.dropped_families() == []
    (bench / "families.json").write_text(json.dumps({"predictable": {"heard": 0.6}}), encoding="utf-8")
    assert field_report.dropped_families() == ["heard"]
    out = tmp_path / "out"
    for seed in (1, 2):
        run(out, "scout_follow", seed, "base", [q("c", 0.2), q("h", 0.0, family="heard")], [True])
        run(out, "scout_follow", seed, "x", [q("c", 0.6), q("h", 1.0, family="heard")], [True])
    assert field_report.main(["--out", str(out), "--baseline", "base"]) == 0
    value = json.loads((out / "report.json").read_text(encoding="utf-8"))
    assert value["paired"]["x"]["primary"]["mean"] == pytest.approx(0.4) and value["inert_families"] == ["heard"]


@pytest.fixture
def saturated(tmp_path):
    """Six units over two templates, one `count` question and one `heard` question each (post-loss, memory), arm x against base:
      count, units 1-4: base 0.2 0.3 0.5 0.4, x 0.6 0.7 0.7 0.6  -> differences 0.4 0.4 0.2 0.2 (scout_follow 1, 2; fetch_return 3, 4)
      unit 5: count 1.0 vs 1.0 (an anchor at the ceiling)      unit 6: count 0.04 vs 0.0 (an anchor at the floor)
      heard is 1.0 in every run of both arms: an inert family. If it counted, unit 1 would be (0.2+1)/2 vs (0.6+1)/2, not 0.2 vs 0.6."""
    spec = [("scout_follow", 1, 0.2, 0.6), ("scout_follow", 2, 0.3, 0.7), ("fetch_return", 3, 0.5, 0.7),
            ("fetch_return", 4, 0.4, 0.6), ("fetch_return", 5, 1.0, 1.0), ("fetch_return", 6, 0.0, 0.04)]
    for template, seed, base, x in spec:
        for arm, score in (("base", base), ("x", x)):
            run(tmp_path, template, seed, arm, [q("c", score), q("h", 1.0, family="heard")], [True])
    return tmp_path


def test_inert_families_and_anchors_are_dropped_from_the_primary_and_listed(saturated):
    """The primary is over the four non-anchor tasks, in `count` only: diffs 0.4 0.4 0.2 0.2, mean 0.3, se 0.057735, t(0.975, 3) =
    3.182446, interval [0.1163, 0.4837]; per template scout_follow 0.4 and fetch_return 0.2. Both anchors and `heard` are listed."""
    value = field_report.report(saturated, "base")
    assert value["inert_families"] == ["heard"]
    primary = value["paired"]["x"]["primary"]
    assert primary["n"] == 4 and primary["planned"] == 6 and primary["mean"] == pytest.approx(0.3)
    assert (primary["lo"], primary["hi"]) == (pytest.approx(0.1163, abs=1e-3), pytest.approx(0.4837, abs=1e-3))
    assert primary["decision"] == "better"
    assert primary["by_template"] == {"fetch_return": {"n": 2, "diff": pytest.approx(0.2)},
                                      "scout_follow": {"n": 2, "diff": pytest.approx(0.4)}}
    assert [(a["seed"], a["arm"], a["baseline"]) for a in primary["anchors"]] == [(5, 1.0, 1.0), (6, 0.04, 0.0)]
    assert value["paired"]["x"]["score_post_loss_memory"]["n"] == 4
    assert value["arms"]["x"]["score_post_loss_memory"] == pytest.approx((0.6 + 0.7 + 0.7 + 0.6 + 1.0 + 0.04) / 6)
    text = field_report.markdown(value)
    assert "Inert families" in text and "heard" in text and "Anchors" in text and "scout_follow 0.400" in text


def _arms_out(root: Path, scores: dict[str, list[float]]) -> Path:
    for arm, values in scores.items():
        for seed, score in enumerate(values, 1):
            run(root, "scout_follow", seed, arm, [q("c", score)], [True], memory="none" if arm == "none" else "loci")
    return root


def test_the_known_order_holds_only_when_none_ranks_below_the_target(tmp_path):
    """loci 0.6 0.7 0.8 0.5; none 0.1 0.2 0.2 0.0 (diffs -0.5 -0.5 -0.6 -0.5): the 95% interval is below 0, the order holds. Make
    none 0.6 0.8 0.7 0.55 (diffs 0, 0.1, -0.1, 0.05) and its interval holds 0: the order FAILS and the markdown says no claim
    stands."""
    good = _arms_out(tmp_path / "good", {"loci": [0.6, 0.7, 0.8, 0.5], "none": [0.1, 0.2, 0.2, 0.0]})
    order = field_report.report(good, "loci")["known_order"]
    assert order["holds"] is True and list(order["arms"]) == ["none"] and all(r["below"] and r["hi"] < 0 for r in order["arms"].values())
    broken = _arms_out(tmp_path / "broken", {"loci": [0.6, 0.7, 0.8, 0.5], "none": [0.6, 0.8, 0.7, 0.55]})
    value = field_report.report(broken, "loci")
    assert value["known_order"]["holds"] is False and value["known_order"]["arms"]["none"]["below"] is False
    assert "FAILS" in field_report.markdown(value)
    assert field_report.report(broken, "none")["known_order"] is None          # only a loci arm is the baseline of this check


def test_the_known_order_follows_the_baselines_memory_not_its_name(tmp_path):
    """An output recorded before the arms were cut to one has `loci-rule` for its loci arm: its runs record memory "loci", so the check
    still runs against it and the markdown names it. A baseline whose memory is not loci (here `notes`) has no known order."""
    old = _arms_out(tmp_path / "old", {"loci-rule": [0.6, 0.7, 0.8, 0.5], "none": [0.1, 0.2, 0.2, 0.0]})
    order = field_report.report(old, "loci-rule")["known_order"]
    assert order["target"] == "loci-rule" and order["holds"] is True and list(order["arms"]) == ["none"]
    assert "`none` ranks below `loci-rule`" in field_report.markdown(field_report.report(old, "loci-rule"))
    for seed, score in enumerate([0.6, 0.7, 0.8, 0.5], 1):
        run(old, "scout_follow", seed, "notes", [q("c", score)], [True], memory="notes")
    assert field_report.report(old, "notes")["known_order"] is None


def test_against_warns_when_the_baseline_arm_is_not_the_same_arm_on_both_sides(tmp_path):
    """One name across two outputs can be two arms: the run.json fingerprints say. Seed 1 differs (warned, not refused: the pair still
    counts), seed 2 matches, seed 3's baseline run recorded no fingerprint (nothing to compare)."""
    new, base = tmp_path / "new", tmp_path / "base"
    for seed, here, there in ((1, "a" * 64, "b" * 64), (2, "c" * 64, "c" * 64), (3, "d" * 64, None)):
        run(new, "scout_follow", seed, "loci", [q("c", 0.5)], [True], fingerprint=here)
        run(base, "scout_follow", seed, "loci", [q("c", 0.4)], [True], **({"fingerprint": there} if there else {}))
    value = field_report.report(new, "loci", against=base)
    assert value["paired"]["loci"]["pairs"] == 3
    assert value["warnings"] == [{"template": "scout_follow", "seed": 1, "arm": "loci", "arm_differs_from_against":
                                  f"fingerprint {'a' * 12} here, {'b' * 12} in {base}"}]
    assert "arm_differs_from_against" in field_report.markdown(value)


def test_against_pairs_the_same_task_across_two_outputs_and_a_unit_only_the_baseline_has_is_not_missing(tmp_path):
    """BASE_OUT ran seeds 1-3 (0.2 0.4 0.6), the new output seeds 2-4 (0.5 0.6 0.9): the shared seeds 2 and 3 pair, diffs 0.1 and 0.0.
    Seed 4 has no baseline run and is missing; seed 1 belongs to the baseline alone and is not listed. The same arm name on both
    sides is compared, and the baseline appears in the per-arm table as `loci@base`."""
    new, base = tmp_path / "new", tmp_path / "base"
    for seed, score in ((1, 0.2), (2, 0.4), (3, 0.6)):
        run(base, "scout_follow", seed, "loci", [q("c", score)], [True])
    for seed, score in ((2, 0.5), (3, 0.6), (4, 0.9)):
        run(new, "scout_follow", seed, "loci", [q("c", score)], [True])
    value = field_report.report(new, "loci", against=base)
    block = value["paired"]["loci"]
    assert block["pairs"] == 2 and block["score_post_loss_memory"]["diff"] == pytest.approx(0.05)
    assert value["missing"] == [{"template": "scout_follow", "seed": 4, "arm": "loci", "reason": "no graded baseline run (loci)"}]
    assert sorted(value["arms"]) == ["loci", "loci@base"] and value["arms"]["loci@base"]["graded"] == 3
    with pytest.raises(BenchError) as raised:
        field_report.report(new, "none", against=base)
    assert raised.value.code == "unknown_arm" and raised.value.allowed == ["loci"]


# --- the confident-error guardrail, what decided, coverage, the unsure-read share -------------------------------------

def test_the_guardrail_allows_a_rise_of_five_points_and_turns_a_better_over_it_into_a_non_win():
    """Twelve diffs 0.2/0.3/0.4 are 'better' (interval [0.246, 0.354], see the stop-rule test). With the paired confidently_wrong rise at
    exactly +0.05 the verdict stays 'better'; at +0.051 it is 'better (fails the confident-error guardrail)'; a fall or an unknown rise
    never fails it. A 'worse' is not softened, and the guardrail is recorded on every verdict."""
    better = [0.2, 0.3, 0.4] * 4
    assert field_stats.sequential(better, looks=LOOKS, guard=0.05)["decision"] == "better"
    failed = field_stats.sequential(better, looks=LOOKS, guard=0.051)
    assert failed["decision"] == "better (fails the confident-error guardrail)" == field_stats.FAILS_GUARD
    assert failed["guardrail"] == {"confidently_wrong": 0.051, "limit": 0.05, "fails": True}
    assert field_stats.sequential(better, looks=LOOKS, guard=-0.3)["decision"] == "better"
    assert field_stats.sequential(better, looks=LOOKS)["decision"] == "better"
    assert field_stats.sequential([-d for d in better], looks=LOOKS, guard=0.9)["decision"] == "worse"


def _guarded(root: Path, x_wrong: int) -> dict:
    """Four tasks, two post-loss `count` answers each. The baseline scores 0.2 on both and is never confidently wrong; x scores 0.6, 0.7, 0.5,
    0.6 on both (differences 0.4, 0.5, 0.3, 0.4: mean 0.4, se 0.0408, t(0.975, 3) = 3.1824: [0.270, 0.530], 'better') and is confidently
    wrong on X_WRONG of its two answers in each task. It always re-grounds against a baseline that never does, and its unsure share is 1.0
    against 0.5."""
    for seed, score in enumerate((0.6, 0.7, 0.5, 0.6), 1):
        run(root, "scout_follow", seed, "base", [q("a", 0.2), q("b", 0.2)], [False], process={"unsure": {"events": 2, "read_share": 0.5}})
        run(root, "scout_follow", seed, "x", [q("a", score, confidently_wrong=x_wrong > 0), q("b", score, confidently_wrong=x_wrong > 1)], [True],
            process={"unsure": {"events": 2, "read_share": 1.0}})
    return field_report.report(root, "base")["paired"]["x"]


def test_the_guardrail_rides_every_verdict_the_primary_the_reground_share_and_the_unsure_read_share(tmp_path):
    """Confidently wrong on one of x's two answers per task is a paired rise of +0.5 (the baseline has none): every one of the three
    measures that can decide reads 'better (fails ...)', and the markdown says the guardrail FAILS. With no confident error in x all
    three are plain 'better' and the markdown says it holds. The re-ground share (+1.0 on every task) and the unsure-read share (+0.5)
    have no spread, so their intervals exclude 0 too."""
    wrong = _guarded(tmp_path / "wrong", 1)
    right = _guarded(tmp_path / "right", 0)
    fails = "better (fails the confident-error guardrail)"
    assert [wrong[m]["decision"] for m in field_report.DECIDE] == [fails] * 3
    assert [right[m]["decision"] for m in field_report.DECIDE] == ["better"] * 3
    assert wrong["confidently_wrong"]["diff"] == pytest.approx(0.5) and right["confidently_wrong"]["diff"] == 0.0
    assert wrong["primary"]["mean"] == pytest.approx(0.4) and wrong["primary"]["lo"] == pytest.approx(0.2700, abs=1e-3)
    text = field_report.markdown(field_report.report(tmp_path / "wrong", "base"))
    assert "Confident-error guardrail: paired `confidently_wrong` 0.500 (limit +0.05): FAILS" in text
    assert "guardrail: paired `confidently_wrong` 0.000 (limit +0.05): holds" in field_report.markdown(field_report.report(tmp_path / "right", "base"))


def test_the_unsure_read_share_is_paired_per_task_where_both_arms_met_a_moment_of_doubt(tmp_path):
    """Per task the share of moments of doubt followed by a memory read, arm minus baseline. Task 1: x 1.0 (3 events), base 0.5 (2): +0.5.
    Task 2: x 0.5 (2), base 0.25 (4): +0.25. Task 3: the baseline met no doubt (0 events, share null): not paired, not 0 and not
    missing. Task 4: x 0.0 (1), base 1.0 (1): -1.0. Over the three tasks: mean -1/12, sd 0.8036, se 0.4640, t(0.975, 2) = 4.3027:
    [-2.080, 1.913], 'inconclusive'. Per arm the share pools events: x (3 + 1 + 1 + 0) / 7 = 5/7 over 7 events, base (1 + 1 + 1) / 7 = 3/7
    over 7 events (task 3 has none); the mean events per run is 1.75 in both."""
    shares = {1: ((3, 1.0), (2, 0.5)), 2: ((2, 0.5), (4, 0.25)), 3: ((1, 1.0), (0, None)), 4: ((1, 0.0), (1, 1.0))}
    for seed, (x, base) in shares.items():
        for arm, (events, share) in (("x", x), ("base", base)):
            run(tmp_path, "scout_follow", seed, arm, [q("a", 0.5)], [True], process={"unsure": {"events": events, "read_share": share}})
    value = field_report.report(tmp_path, "base")
    block = value["paired"]["x"]["unsure_read_share"]
    assert (block["n"], block["mean"]) == (3, pytest.approx(-1 / 12))
    assert (block["lo"], block["hi"]) == (pytest.approx(-2.080, abs=2e-3), pytest.approx(1.913, abs=2e-3)) and block["decision"] == "inconclusive"
    assert not [m for m in value["missing"] if "doubt" in m["reason"]]
    assert value["arms"]["x"]["unsure_events"] == pytest.approx(1.75) and value["arms"]["x"]["unsure_read_share"] == pytest.approx(5 / 7)
    assert value["arms"]["base"]["unsure_read_share"] == pytest.approx(3 / 7)
    assert "Unsure-read share (after a target lost, a blocked move or a goal change, arm minus baseline, 3 tasks): mean -0.083" in field_report.markdown(value)


def test_the_report_leads_with_the_tasks_and_families_that_decided(saturated):
    """On the saturated fixture the primary is decided on its 4 non-anchor tasks in `count` alone (heard is inert, the two anchors are
    left out): the first lines say so, before the per-arm table. Declared on the re-ground share, the deciding tasks are the 6 that
    compacted in both arms (every task, anchors included, since the share does not use the anchors), the same family: every
    re-ground diff is 0, so it is 'not better'."""
    value = field_report.report(saturated, "base")
    assert value["paired"]["x"]["decided"] == {"measure": "primary", "n": 4, "families": ["count"]}
    lead = field_report.markdown(value).split("## Per arm")[0]
    assert "- `x`: decided on 4 tasks, families count (deciding measure `primary`): **better**" in lead and lead.startswith("# Field")
    other = field_report.report(saturated, "base", decide="reground_share")
    assert other["paired"]["x"]["decided"] == {"measure": "reground_share", "n": 6, "families": ["count"]} and other["decide"] == "reground_share"
    assert "decided on 6 tasks, families count (deciding measure `reground_share`): **not better**" in field_report.markdown(other)
    with pytest.raises(BenchError) as raised:
        field_report.report(saturated, "base", decide="coverage")
    assert raised.value.code == "invalid_config" and raised.value.allowed == ["primary", "reground_share", "unsure_read_share"]


def test_the_deciding_families_are_the_ones_both_arms_answered_on_the_tasks_that_counted(tmp_path):
    """Two tasks; both arms answered `count` and `side` on task 1, and on task 2 only `count` (x alone also answered `heard`, which has
    no baseline pair). The primary decided on 2 tasks in count and side, listed in sorted order."""
    run(tmp_path, "fetch_return", 1, "base", [q("c", 0.2), q("s", 0.1, family="side")], [True])
    run(tmp_path, "fetch_return", 1, "x", [q("c", 0.6), q("s", 0.5, family="side")], [True])
    run(tmp_path, "fetch_return", 2, "base", [q("c", 0.3)], [True])
    run(tmp_path, "fetch_return", 2, "x", [q("c", 0.5), q("h", 0.9, family="heard")], [True])
    assert field_report.report(tmp_path, "base")["paired"]["x"]["decided"] == {"measure": "primary", "n": 2, "families": ["count", "side"]}


def test_coverage_is_reported_by_family_per_arm_and_the_markdown_tabulates_it(tmp_path):
    """x's `count` answers held the truth in 1 of 2 (0.5), its `heard` answer in 1 of 1 (1.0); the baseline's `count` in 2 of 2. A family
    the arm never asked has no entry (absent, not 0), and the table prints n/a for it."""
    run(tmp_path, "scout_follow", 1, "x", [q("a", 0.5, covered=True), q("b", 0.5, covered=False), q("h", 0.5, family="heard", covered=True)], [True])
    run(tmp_path, "scout_follow", 1, "base", [q("a", 0.5), q("b", 0.5)], [True])
    value = field_report.report(tmp_path, "base")
    assert value["arms"]["x"]["coverage_by_family"] == {"count": 0.5, "heard": 1.0}
    assert value["arms"]["base"]["coverage_by_family"] == {"count": 1.0}
    row = next(line for line in field_report.markdown(value).split("Coverage by family")[1].splitlines() if line.startswith("| base"))
    assert row.split("|")[2:4] == [" 1.00 ", " n/a "]

