"""T3 field benchmark (benchmarks/field/README.md): admission judges tasks on scripted evidence, the profiles pick their tasks, quick runs
its two looks, the first arm is always played as the baseline, and every verdict carries the confident-error guardrail. field_run never
plays a run: `_play` (the one function that does) is replaced by a fake that writes run folders. No model, no simulator, no money."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from loci_bench import field_bench, field_run
from loci_bench.errors import BenchError
from loci_bench.field_types import PROFILES

TEMPLATES = ["scout_follow", "fetch_return", "inspect_rounds", "trail_patrol"]      # the real ones: `run` builds their scenarios to check asks


def write(path: Path, value) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(value if isinstance(value, str) else json.dumps(value), encoding="utf-8")


def jsonl(path: Path, items: list[dict]) -> None:
    write(path, "".join(json.dumps(i) + "\n" for i in items))


def q(trigger: str, family: str, score: float, memory: bool = True, **extra) -> dict:
    return {"trigger": trigger, "family": family, "graded": True, "score": score, "memory": memory, **extra}


# --- admission -------------------------------------------------------------------------------------------------------------------

GOOD = {"reference": 0.9, "context": 0.9, "loci_no_loss": 0.9, "loci_forced": 0.8, "none_forced": 0.1, "constant": 0.0,
        "memory_questions": 6}


@pytest.mark.parametrize("change, kind", [
    ({}, None),
    ({"reference": 0.8}, None),                                # solvable: at least 0.8 passes
    ({"reference": 0.79}, "solvable"),
    ({"reference": None}, "solvable"),
    ({"context": 0.1, "loci_no_loss": None}, None),            # each reference's own score is reported; only the best gates
    ({"none_forced": 0.5, "loci_forced": 0.9}, None),          # unearned: at most 0.5 passes
    ({"none_forced": 0.51, "loci_forced": 0.99}, "unearned by inaction"),
    ({"constant": 0.4}, None),
    ({"constant": 0.41}, "unearned by inaction"),
    ({"loci_forced": 0.55, "none_forced": 0.25}, None),                # gap 0.3 passes, 0.29 does not
    ({"loci_forced": 0.54, "none_forced": 0.25}, "discriminates"),
    ({"memory_questions": 6}, None),
    ({"memory_questions": 5}, "discriminates"),
    ({"none_forced": None}, "discriminates"),
])
def test_judge_applies_plan_section_3_admission_thresholds(change, kind):
    """Solvable: the best scripted reference without a loss scores >= 0.8 on the weakest family. Unearned: none after a forced loss <= 0.5 and a
    constant answer <= 0.4. Discriminates: loci minus none >= 0.3 with >= 6 post-loss memory questions. Each boundary is a case; the
    reason names the failed criterion."""
    reasons = field_bench.judge({**GOOD, **change})
    if kind is None:
        assert reasons == []
    else:
        assert reasons and all(kind in r for r in reasons)


def test_a_task_failing_two_criteria_gives_both_reasons():
    """None at 0.9 (earned by inaction) with loci at 0.95 (gap 0.05) fails two criteria: two reasons, not the first one only."""
    reasons = field_bench.judge({**GOOD, "none_forced": 0.9, "loci_forced": 0.95})
    assert len(reasons) == 2 and any("unearned" in r for r in reasons) and any("0.05" in r for r in reasons)


def test_weakest_family_is_the_weakest_graded_familys_mean_and_post_loss_memory_counts_only_memory_rows():
    """Family a: 1.0 and 0.6 (mean 0.8); family b: 0.5 and 0.3 (0.4); family e: one 0.1, too thin to gate; a plan row is ungraded and
    ignored: the weakest family is b at 0.4. Post-loss memory:
    the after-loss rows with memory true (0.2, 0.6: mean 0.4, count 2), not the arithmetic one (0.9) or a fixed one."""
    free = {"questions": [q("fixed", "a", 1.0), q("end", "a", 0.6), q("end", "b", 0.5), q("end", "b", 0.3), q("end", "e", 0.1),
                          {"family": "plan", "graded": False, "score": None}]}
    forced = {"questions": [q("fixed", "a", 1.0), q("after_loss", "c", 0.2), q("after_loss", "c", 0.6), q("after_loss", "d", 0.9, memory=False)]}
    assert field_bench.weakest_family(free) == pytest.approx(0.4)
    assert field_bench.post_loss_memory(forced) == (pytest.approx(0.4), 2)
    assert field_bench.weakest_family(None) is None and field_bench.post_loss_memory({"questions": []}) == (None, 0)


def test_a_family_with_one_question_in_the_no_loss_run_does_not_gate_solvability_and_is_reported():
    """Goal-fix round: one question is the scripted reference's judgement, not the family's (it rejected `scout_follow`, whose count of
    people is asked once or twice). Family a: 0.9 and 0.7 (mean 0.8), c: 0.5 and 0.7 (0.6), b: a single 0.0. The weakest gating family is c
    at 0.6, not b at 0.0; b is listed thin. Asked for a and b only, the weakest is a at 0.8; for b alone nothing gates (None), and
    `judge` says no family had two questions rather than that the agent failed one."""
    free = {"questions": [q("fixed", "a", 0.9), q("end", "a", 0.7), q("end", "c", 0.5), q("end", "c", 0.7), q("end", "b", 0.0)]}
    assert field_bench.weakest_family(free) == pytest.approx(0.6) and field_bench.thin_families(free) == ["b"]
    assert field_bench.weakest_family(free, {"a", "b"}) == pytest.approx(0.8) and field_bench.thin_families(free, {"a", "c"}) == []
    assert field_bench.weakest_family(free, {"b"}) is None and field_bench.thin_families(free, {"b"}) == ["b"]
    reasons = field_bench.judge({**GOOD, "reference": None})
    assert len(reasons) == 1 and reasons[0].startswith("solvable") and "answered 2 questions in any" in reasons[0]


def test_each_family_is_judged_by_its_best_reference_so_neither_the_store_nor_the_store_free_agent_alone_deletes_a_task():
    """Admission once judged solvability on scripted loci alone (loci's misses deleted tasks), then on the store-free agent alone,
    whose 3 m count rule splits a walker into several (trail counts 0.0 where loci scored 1.0). Context answers `where` 0.9 and
    `count` 0.0; loci answers `where` 0.5 and `count` 1.0: each family takes its best (0.9 and 1.0), so the weakest is 0.9, though
    each reference alone is 0.0 and 0.5. A family with one question in every reference does not gate; no references gate nothing."""
    context = {"questions": [q("end", "where", 0.9), q("end", "where", 0.9), q("end", "count", 0.0), q("end", "count", 0.0),
                             q("end", "thin", 0.0)]}
    loci = {"questions": [q("end", "where", 0.5), q("end", "where", 0.5), q("end", "count", 1.0), q("end", "count", 1.0)]}
    assert field_bench.weakest_family(context) == 0.0 and field_bench.weakest_family(loci) == 0.5
    assert field_bench.best_reference([context, loci]) == pytest.approx(0.9)
    assert field_bench.best_reference([context, None], {"where"}) == pytest.approx(0.9)
    assert field_bench.best_reference([None, None]) is None


def test_the_constant_answer_is_the_median_or_most_common_truth_scored_like_any_answer(tmp_path):
    """Truths of `count` over three runs: 2, 6, 4 -> the median 4; of `blocked` (a choice): no, no, yes -> no. On run 1 (count 2, count 6,
    blocked no) the constant 4 scores MRA 0 (error 1.0), 0.4 (error 1/3 clears four of the ten thresholds 0.5, 0.45, 0.4, 0.35) and the
    choice 1.0: mean 0.4667. A memory-false, plan, fixed-trigger or truthless question is not asked of the constant."""
    def ask(items, trigger="after_loss"):
        return {"ask_id": "a1", "trigger": trigger, "step": 8, "questions": items}

    def count(truth, **extra):
        return {"id": f"c{truth}", "family": "count", "kind": "number", "truth": truth, "memory": True, **extra}

    def blocked(truth):
        return {"id": f"b{truth}", "family": "blocked", "kind": "choice", "options": ["yes", "no"], "truth": truth, "memory": True}

    runs = [tmp_path / "r1", tmp_path / "r2", tmp_path / "r3"]
    jsonl(runs[0] / "asks.jsonl", [ask([count(2), count(6), blocked("no"), count(99, memory=False), {"id": "p", "family": "plan"}]),
                                   ask([count(1000)], trigger="fixed")])
    jsonl(runs[1] / "asks.jsonl", [ask([count(4), blocked("no")])])
    jsonl(runs[2] / "asks.jsonl", [ask([blocked("yes")])])
    for run in runs:
        jsonl(run / "truth.jsonl", [{"step": 0, "t_s": 0.0}, {"step": 1, "t_s": 10.0}])
    answers = field_bench.constants(runs)
    assert answers == {"count": 4, "blocked": "no"}
    assert field_bench.constant_score(runs[0], answers) == pytest.approx((0.0 + 0.4 + 1.0) / 3)
    assert field_bench.constant_score(tmp_path / "none", answers) is None


CHOICE_TRUTH = {1: "b", 2: "c", 3: "d", 4: "a", 5: "b", 6: "c", 7: "d", 8: "a", 9: "b", 10: "a",
                11: "a", 12: "c", 13: "d", 14: "b", 15: "a"}                    # seeds 11-15 are held out: 14 is the dev constant's answer
SEED_CHANGES = {2: {"context": 0.5, "loci_nl": 0.5}, 3: {"none": 0.9, "loci": 0.95}, 4: {"n": 4}, 12: {"loci_nl": 0.3},
                13: {"context": 0.5, "loci_nl": 0.95}}


def fake_admission(calls: list):
    """A `_play` that writes what the scripted runs of an admission would have: per seed a score for the `context` arm (its whole
    context: it plays beside the others in the forced plan and never loses it) and for the loci arm without a loss, a loci and a none score after a loss and a number of post-loss memory questions (seed 2 unsolvable,
    3 earned by inaction, 4 with four questions, 12 with loci weak and the context strong, 13 the reverse; seed 2's references
    are both weak), plus the asks (choice truths
    per CHOICE_TRUTH, so the most common truth is `b`, which is the answer of seeds 1, 5 and 9)."""
    def play(out: Path, *, templates, seeds, arms, loss, **kwargs) -> dict:
        calls.append({"out": out.name, "templates": templates, "seeds": seeds, "arms": arms, "loss": loss, **kwargs})
        for template in templates:
            for seed in seeds:
                p = {"context": 0.9, "loci_nl": 0.9, "loci": 0.8, "none": 0.1, "n": 6, **SEED_CHANGES.get(seed, {})}
                for arm in arms:
                    run = out / "runs" / f"{template}-s{seed}" / arm
                    if loss["mode"] == "off" or arm == "context":
                        score = p["context"] if arm == "context" else p["loci_nl"]
                        questions = [q("fixed", "count", 0.95, memory=False), q("end", "blocked", score, memory=False),
                                     q("fixed", "blocked", score, memory=False),   # two answers: the family gates solvability
                                     q("fixed", "change", 0.0, memory=False)]   # change: outside the primary, never gating
                    else:
                        questions = [q("after_loss", "blocked", p["none" if arm == "none" else "loci"]) for _ in range(p["n"])]
                    write(run / "grades.json", {"questions": questions})
                    if arm == "loci" and loss["mode"] == "forced":
                        asks = [{"id": f"q{i}", "family": "blocked", "kind": "choice", "options": list("abcd"),
                                 "truth": CHOICE_TRUTH[seed], "memory": True} for i in range(p["n"])]
                        jsonl(run / "asks.jsonl", [{"ask_id": "a1", "trigger": "after_loss", "step": 8, "questions": asks}])
                        jsonl(run / "truth.jsonl", [{"step": 0, "t_s": 0.0}, {"step": 1, "t_s": 10.0}])
        return {}
    return play


def test_a_folder_planned_for_other_arms_tasks_or_dials_is_refused_not_silently_played_again(tmp_path, monkeypatch):
    """An admission once ran into a folder an older admission had planned (one arm, no drift): `_play` kept the old plan, played
    nothing new and graded the old runs as the new ones, so every task failed as unsolvable. The same plan is played again (quick's
    second look); other arms, tasks, drift or writer are refused, naming what differs."""
    played: list = []
    monkeypatch.setattr(field_run, "run_all", lambda out, **kwargs: played.append(kwargs.get("ids")) or {})
    monkeypatch.setattr(field_run, "grade_all", lambda out: {"failed": {}})
    common = {"templates": ["scout_follow"], "harness": "scripted", "loss": field_bench.OFF, "profile": "scripted", "steps": 24}
    field_bench._play(tmp_path / "out", seeds=[1], arms=["loci"], drift=0.0, writer="ideal", **common)
    field_bench._play(tmp_path / "out", seeds=[1], arms=["loci"], drift=0.0, writer="ideal", **common)
    assert len(played) == 2
    for change, differs in (({"arms": ["none", "loci"]}, "arms"), ({"seeds": [1, 2]}, "tasks"), ({"drift": 0.02}, "drift"),
                            ({"writer": "noisy"}, "writer")):
        asked = {"seeds": [1], "arms": ["loci"], "drift": 0.0, "writer": "ideal", **change}
        with pytest.raises(BenchError) as refused:
            field_bench._play(tmp_path / "out", **asked, **common)
        assert refused.value.code == "plan_mismatch" and refused.value.message.endswith(f"planned with other {differs}")
    assert len(played) == 2


def test_a_named_org_reaches_the_paid_run_gate(tmp_path, monkeypatch):
    """The field profile passes the caller's org through to the gate, which can also read LOCI_BENCH_ORG."""
    seen: list = []
    monkeypatch.setattr(field_run, "run_all", lambda out, **kwargs: seen.append(kwargs["expected_org"]) or {})
    monkeypatch.setattr(field_run, "grade_all", lambda out: {"failed": {}})
    common = {"templates": ["scout_follow"], "seeds": [1], "arms": ["loci"], "harness": "scripted", "loss": field_bench.OFF,
              "profile": "scripted", "steps": 24}
    field_bench._play(tmp_path / "a", **common)
    field_bench._play(tmp_path / "b", org="org-approved", **common)
    assert seen == [None, "org-approved"]


def test_admit_plays_four_scripted_runs_per_task_and_writes_tasks_and_rejections(tmp_path, monkeypatch):
    """Two templates x dev seeds 1-10 and held-out seeds 11-15 at 24 steps: loci with no loss, then loci, none and context with forced
    losses after 7, 14 and 21 (the `context` arm keeps its context whatever the plan says: it is what solvability judges). Dev seeds 1, 5, 6, 7, 8, 9 and 10
    pass; seed 2 is unsolvable (both references 0.5), seed 3 earned by inaction and not discriminating,
    seed 4 has four questions. The constant is leave-one-out: over all dev runs `b` is the most common truth (36 of 116 answers against
    32 for `a`), but a `b` seed's own six answers leave 30, so its constant is `a`, and an `a` seed's constant is `b`: no seed is
    answered by a constant fitted to itself (an in-sample constant would have rejected seeds 1, 5 and 9). Held-out seeds are judged by
    the same rules against the dev constant `b` (they never shaped it): seeds 11, 12 and 15 (truths a, c, a) pass at constant 0,
    seed 14 (truth b) is answered by the constant (1.0) and is rejected. No one reference gates: held-out seed 12 has a weak scripted
    loci (no-loss 0.3) over a strong context (0.9), seed 13 the reverse (context 0.5, loci 0.95), and both are admitted on the
    better one with each reference's score reported. tasks.json holds all 30 rows in the frozen shape, split dev or
    held-out; every rejection is logged once with its reasons."""
    calls: list = []
    monkeypatch.setattr(field_bench, "_play", fake_admission(calls))
    bench = tmp_path / "bench"
    found = field_bench.admit(tmp_path / "out", templates=["alpha", "beta"], bench=bench)
    assert [(c["out"], c["arms"], c["loss"]["mode"]) for c in calls] == [("no-loss", ["loci"], "off"),
                                                                       ("forced", ["loci", "none", "context"], "forced")]
    assert calls[1]["loss"] == {"mode": "forced", "after": [7, 14, 21], "compact_tokens": 0}
    assert all(c["steps"] == 24 and c["seeds"] == list(range(1, 16)) and c["harness"] == "scripted" for c in calls)
    assert all(c["drift"] == 0.02 and c["writer"] == "ideal" for c in calls)         # admission judges tasks, not writers
    rows = json.loads((bench / "tasks.json").read_text(encoding="utf-8"))
    assert rows == found and len(rows) == 30
    assert {tuple(sorted(r)) for r in rows} == {("admitted", "evidence", "id", "reasons", "seed", "source", "split", "template")}
    assert all(set(r["evidence"]) == {"reference", "context", "loci_no_loss", "thin_families", "loci_forced", "none_forced",
                                          "constant", "memory_questions"} for r in rows)
    by_id = {r["id"]: r for r in rows}
    assert {r["split"] for r in rows if r["seed"] > 10} == {"held-out"} and {r["split"] for r in rows if r["seed"] <= 10} == {"dev"}
    assert sorted(i for i, r in by_id.items() if r["admitted"]) == sorted(
        f"{t}-s{s}" for t in ("alpha", "beta") for s in (1, 5, 6, 7, 8, 9, 10, 11, 12, 13, 15))
    assert by_id["alpha-s11"]["evidence"]["constant"] == 0.0 and by_id["alpha-s14"]["evidence"]["constant"] == 1.0
    assert by_id["beta-s14"]["reasons"] == ["unearned by inaction: a constant answer scores 1.00, above 0.4"]
    assert by_id["alpha-s6"]["evidence"] == {"reference": 0.9, "context": 0.9, "loci_no_loss": 0.9, "thin_families": [], "loci_forced": pytest.approx(0.8),
                                             "none_forced": pytest.approx(0.1), "constant": 0.0, "memory_questions": 6}
    assert [r.split(":")[0] for r in by_id["beta-s3"]["reasons"]] == ["unearned by inaction", "discriminates"]
    assert by_id["alpha-s12"]["admitted"] and by_id["alpha-s12"]["evidence"]["context"] == 0.9
    assert by_id["alpha-s12"]["evidence"]["loci_no_loss"] == pytest.approx(0.3)
    assert by_id["alpha-s13"]["admitted"] and by_id["alpha-s13"]["evidence"]["reference"] == 0.95
    assert by_id["alpha-s13"]["evidence"]["context"] == 0.5
    assert by_id["alpha-s2"]["reasons"][0].startswith("solvable") and by_id["alpha-s4"]["reasons"][0].startswith("discriminates: 4 ")
    assert by_id["alpha-s5"]["evidence"]["constant"] == 0.0 and by_id["alpha-s5"]["admitted"]
    logged = [json.loads(line) for line in (bench / "rejections.jsonl").read_text(encoding="utf-8").splitlines()]
    assert sorted(r["id"] for r in logged) == sorted(i for i, r in by_id.items() if not r["admitted"]) and len(logged) == 8
    assert all(r["reasons"] and r["rev"] for r in logged)


# --- profiles and their tasks ----------------------------------------------------------------------------------------------------

def test_profiles_carry_plan_section_3_dials():
    """The four profiles of the plan: smoke 10 steps losses 4 and 7; scripted and quick 24 steps losses 7, 14 and 21 (quick on Haiku with 12
    workers and a $1 run ceiling); full 40 steps losses 10, 21 and 30 (not 20: half of 40 is the fixed ask's step). Scripted ones are free."""
    specs = field_bench.PROFILE_SPECS
    assert set(specs) == set(PROFILES)
    assert {name: (s["steps"], s["after"]) for name, s in specs.items()} == {
        "smoke": (10, [4, 7]), "scripted": (24, [7, 14, 21]), "quick": (24, [7, 14, 21]), "full": (40, [10, 21, 30])}
    assert (specs["quick"]["harness"], specs["quick"]["workers"], specs["quick"]["run_usd"]) == ("claude-code", 12, 1.0)
    assert specs["scripted"]["harness"] == specs["smoke"]["harness"] == "scripted"


def test_quick_takes_three_tasks_per_template_round_robin_so_a_thin_template_lends_its_slots(monkeypatch):
    """Two templates give quick 6 slots a look. Alpha admits 1, 2, 4, 5, 6, 7, 9, 10 (3 and 8 rejected), beta only 3 and 4: round robin
    in seed order gives look one alpha 1, beta 3, alpha 2, beta 4, alpha 4, alpha 5 (beta's last slot goes to alpha) and look two the
    rest, alpha 6, 7, 9, 10. Regression: three per template left quick at 8 tasks when one template admitted none and another two (admission,
    1 October). A recorded or held-out row is never a dev task. Smoke is seed 1 of every template; full the ADMITTED held-out tasks only
    (alpha 11 and 13, beta 12; a rejected held-out seed is not played)."""
    monkeypatch.setattr(field_bench, "_templates", lambda: ["alpha", "beta"])
    tasks = [{"template": "alpha", "seed": s, "admitted": s not in (3, 8), "split": "dev", "source": "sim"} for s in range(1, 11)]
    tasks += [{"template": "beta", "seed": s, "admitted": s in (3, 4), "split": "dev", "source": "sim"} for s in range(1, 6)]
    tasks += [{"template": "alpha", "seed": s, "admitted": s != 12, "split": "held-out", "source": "sim"} for s in (11, 12, 13)]
    tasks += [{"template": "beta", "seed": s, "admitted": s == 12, "split": "held-out", "source": "sim"} for s in (11, 12)]
    tasks += [{"template": "home", "seed": 0, "admitted": True, "split": "dev", "source": "recorded"}]
    first, second = field_bench.looks("quick", tasks)
    assert first == [("alpha", 1), ("beta", 3), ("alpha", 2), ("beta", 4), ("alpha", 4), ("alpha", 5)]
    assert second == [("alpha", 6), ("alpha", 7), ("alpha", 9), ("alpha", 10)]
    assert field_bench.looks("scripted", tasks) == [sorted((t["template"], t["seed"]) for t in tasks[:10] + tasks[10:15] if t["admitted"])]
    assert field_bench.looks("smoke", tasks) == [[("alpha", 1), ("beta", 1)]]
    assert field_bench.looks("full", tasks) == [[("alpha", 11), ("alpha", 13), ("beta", 12)]]


# --- quick's two looks ------------------------------------------------------------------------------------------------------------

def quick_tasks(path: Path) -> Path:
    """Four templates with admitted seeds 1-6: look one is seeds 1-3 of each (12 tasks), look two seeds 4-6 (12)."""
    rows = [{"id": f"{t}-s{s}", "source": "sim", "template": t, "seed": s, "split": "dev", "admitted": True, "evidence": {}, "reasons": []}
            for t in TEMPLATES for s in range(1, 7)]
    write(path, rows)
    return path


def position(template: str, seed: int) -> int:
    """The task's place in its look (template-major, seeds 1-3 then 4-6): look one 0-11, look two 12-23."""
    return TEMPLATES.index(template) * 3 + (seed - 1) % 3 + (0 if seed <= 3 else 12)


def write_run(folder: Path, unit: str, score: float, reground: list[bool] = (True,), wrong: bool = False,
              unsure: float | None = None) -> None:
    """A graded run: one post-loss memory slot at SCORE (confidently wrong when WRONG), the compactions' re-grounds, UNSURE (the share
    of two moments of doubt followed by a read, when given) and the scenario every arm of a task shares."""
    write(folder / "run.json", {"status": "complete"})
    write(folder / "scenario.json", {"task": unit})
    write(folder / "grades.json", {"questions": [q("after_loss", "count", score, slot="after_loss#1/count", confidently_wrong=wrong)],
                                   "process": {"reground": list(reground),
                                               **({"unsure": {"events": 2, "read_share": unsure}} if unsure is not None else {})}})


def fake_quick(calls: list, deltas: list[float] | dict[str, list[float]], base: float = 0.3, reground: dict | None = None,
               wrong: set | frozenset = frozenset(), unsure: dict | None = None):
    """A `_play` that writes graded runs for its ids: the baseline arm scores 0.3 on one post-loss memory slot, an arm 0.3 plus the
    delta of the task's position (DELTAS is one list for every arm, or one per arm); REGROUND is an arm's per-loss re-grounds, WRONG
    the arms whose answers are confidently wrong, UNSURE an arm's read share after its moments of doubt."""
    def play(out: Path, *, ids, arms, **kwargs) -> dict:
        calls.append({"ids": ids, "arms": arms, **kwargs})
        for run_id in ids:
            unit, arm = run_id.split("/")
            template, seed = unit.rsplit("-s", 1)
            delta = 0.0 if arm == "loci" else (deltas[arm] if isinstance(deltas, dict) else deltas)[position(template, int(seed))]
            write_run(out / "runs" / unit / arm, unit, base + delta,
                      (reground or {}).get(arm, [True]), arm in wrong, (unsure or {}).get(arm))
        return {}
    return play


@pytest.mark.parametrize("deltas, decisions, looks", [
    ([0.2, 0.3, 0.4] * 4 + [0.0] * 12, ["better"], 1),                                  # the interval excludes 0 at 12: stop
    ([0.4, -0.2] * 12, ["extend", "inconclusive at quick"], 2),                          # ambiguous twice
    ([0.6, -0.2] * 6 + [0.3] * 12, ["extend", "better"], 2),                             # the second look decides
    ([0.02, -0.02] * 6 + [0.0] * 12, ["not better"], 1),                                 # the upper bound is under +0.05
])
def test_quick_plays_twelve_tasks_and_twelve_more_only_when_the_stop_rule_says_extend(tmp_path, monkeypatch, deltas, decisions, looks):
    """The first arm is the baseline. After 12 tasks the report decides (better, worse, not better) or says extend; only extend plays the
    next 12 (the second look's ids), and a second look ends the run. Every look writes report.md; bench.json records the decisions."""
    calls: list = []
    monkeypatch.setattr(field_bench, "_play", fake_quick(calls, deltas))
    out = tmp_path / "out"
    result = field_bench.run("quick", ["loci", "context"], out=out, allow_paid=True, budget_usd=10.0,
                             tasks_path=quick_tasks(tmp_path / "tasks.json"))
    assert len(calls) == looks
    first = {f"{t}-s{s}/{a}" for t in TEMPLATES for s in (1, 2, 3) for a in ("loci", "context")}
    assert set(calls[0]["ids"]) == first and len(calls[0]["ids"]) == 24
    if looks == 2:
        assert {i.split("/")[0] for i in calls[1]["ids"]} == {f"{t}-s{s}" for t in TEMPLATES for s in (4, 5, 6)}
    meta = json.loads((out / "bench.json").read_text(encoding="utf-8"))
    assert [d["context"] for d in meta["decisions"]] == decisions and result["decisions"]["context"] == decisions[-1]
    assert (out / "report.md").is_file() and calls[0]["loss"] == {"mode": "forced", "after": [7, 14, 21], "compact_tokens": 0}
    assert calls[0]["model"] == "claude-haiku-4-5" and calls[0]["workers"] == 12 and calls[0]["steps"] == 24


def test_each_arms_decision_freezes_at_its_first_stop_and_only_undecided_arms_play_the_extension(tmp_path, monkeypatch):
    """context's deltas +0.2/0.3/0.4 stop it 'better' at 12 pairs (mean 0.3, interval [0.246, 0.354]); none's +0.4/-0.2 do not (mean
    0.1, interval [-0.099, 0.299]: extend). The extension plays the baseline and `none` on seeds 4-6 and not context, whose
    decision stays 'better' on its 12 pairs; `none`, with 24 pairs (mean 0.1, interval [-0.029, 0.229]), ends 'inconclusive at quick'.
    Regression: every arm was extended when any arm said extend, and its second-look decision replaced the first."""
    calls: list = []
    monkeypatch.setattr(field_bench, "_play", fake_quick(calls, {"context": [0.2, 0.3, 0.4] * 8, "none": [0.4, -0.2] * 12}))
    out = tmp_path / "out"
    result = field_bench.run("quick", ["loci", "context", "none"], out=out, allow_paid=True, budget_usd=10.0,
                             tasks_path=quick_tasks(tmp_path / "tasks.json"))
    assert len(calls) == 2 and len(calls[0]["ids"]) == 36
    assert {i.split("/")[1] for i in calls[1]["ids"]} == {"loci", "none"} and len(calls[1]["ids"]) == 24
    meta = json.loads((out / "bench.json").read_text(encoding="utf-8"))
    assert meta["decisions"] == [{"context": "better", "none": "extend"}, {"context": "better", "none": "inconclusive at quick"}]
    assert result["decisions"] == meta["decisions"][-1]
    value = json.loads((out / "report.json").read_text(encoding="utf-8"))
    assert value["paired"]["context"]["pairs"] == 12 and value["paired"]["none"]["pairs"] == 24


def test_the_deciding_measure_is_the_one_predeclared_the_primary_or_the_reground_share(tmp_path, monkeypatch):
    """The primary's deltas +0.4/-0.2 are ambiguous (extend), while the arm re-grounds after 2 of 3 losses and the baseline after 1 of 3
    on every task: the re-ground share's difference is 1/3 on 12 tasks with no spread, so its interval excludes 0 and a prompt or doc
    arm declared on it stops 'better' at the first look; declared on the primary it would extend."""
    calls: list = []
    monkeypatch.setattr(field_bench, "_play", fake_quick(calls, [0.4, -0.2] * 12, reground={"loci": [True, False, False], "context": [True, True, False]}))
    out = tmp_path / "out"
    result = field_bench.run("quick", ["loci", "context"], out=out, allow_paid=True, budget_usd=10.0, decide="reground_share",
                             tasks_path=quick_tasks(tmp_path / "tasks.json"))
    value = json.loads((out / "report.json").read_text(encoding="utf-8"))
    assert len(calls) == 1 and result["decisions"] == {"context": "better"}
    assert value["paired"]["context"]["primary"]["decision"] == "extend"
    assert value["paired"]["context"]["reground_share"]["mean"] == pytest.approx(1 / 3)
    assert json.loads((out / "bench.json").read_text(encoding="utf-8"))["decide"] == "reground_share"


def test_a_paid_profile_needs_the_opt_in_and_a_profile_needs_admitted_tasks(tmp_path, monkeypatch):
    """Quick without --allow-paid is refused before anything is planned; a profile with no tasks.json says to run admit; full needs
    admitted held-out tasks (a tasks.json with only dev rows has none)."""
    monkeypatch.setattr(field_bench, "_play", lambda *a, **k: pytest.fail("nothing may be played"))
    with pytest.raises(BenchError) as raised:
        field_bench.run("quick", ["loci", "none"], out=tmp_path / "out", tasks_path=quick_tasks(tmp_path / "tasks.json"))
    assert raised.value.code == "paid_disabled" and not (tmp_path / "out").exists()
    with pytest.raises(BenchError) as raised:
        field_bench.run("scripted", ["loci", "none"], out=tmp_path / "out", tasks_path=tmp_path / "missing.json")
    assert raised.value.code == "no_tasks"
    with pytest.raises(BenchError) as raised:
        field_bench.run("full", ["loci"], out=tmp_path / "out", allow_paid=True, budget_usd=10.0, tasks_path=quick_tasks(tmp_path / "tasks.json"))
    assert raised.value.code == "no_tasks" and not (tmp_path / "out").exists()


# --- the stop rule's looks and the loss steps --------------------------------------------------------------------------------------

def test_the_looks_are_quicks_tasks_per_template_times_the_templates_and_no_other_profile_has_any(monkeypatch):
    """Quick's looks are 3 and 6 tasks per template: 12 and 24 with four templates, and 15 and 30 with a fifth, so a fifth template does
    not push the first look into the second. Smoke, scripted and full have a single look."""
    assert field_bench.look_sizes("quick") == (12, 24)
    monkeypatch.setattr(field_bench, "_templates", lambda: [*TEMPLATES, "fifth"])
    assert field_bench.look_sizes("quick") == (15, 30)
    assert [field_bench.look_sizes(p) for p in ("smoke", "scripted", "full")] == [None, None, None]


@pytest.mark.parametrize("profile", sorted(field_bench.PROFILE_SPECS))
def test_no_profile_pauses_on_a_step_where_any_template_asks_a_fixed_question(profile):
    """The fixed ask opens at the step the loss pauses after: its packet would say 'answer before your next step' and 'end your turn now'
    and arms would split on it. For every profile and every template the scenario's fixed asks (half the steps, and the end) are not on a
    loss step."""
    spec = field_bench.PROFILE_SPECS[profile]
    assert field_bench.ask_clashes(spec["steps"], spec["after"], [(t, 1) for t in field_bench._templates()]) == []


def test_a_loss_on_a_fixed_ask_step_is_named_and_run_refuses_the_profile_before_planning(tmp_path, monkeypatch):
    """At 40 steps the fixed ask is at step 20, where full's first plan paused (losses 10, 20, 30): every template clashes, naming the
    step. `run` refuses such a profile at plan time, before an output exists."""
    clashes = field_bench.ask_clashes(40, [10, 20, 30], [(t, 1) for t in TEMPLATES])
    assert [c.split(":")[0] for c in clashes] == [f"{t}-s1" for t in TEMPLATES] and all("step 20" in c for c in clashes)
    spec = field_bench.PROFILE_SPECS["full"]
    monkeypatch.setitem(field_bench.PROFILE_SPECS, "full", {**spec, "after": [10, 20, 30]})
    monkeypatch.setattr(field_bench, "_play", lambda *a, **k: pytest.fail("nothing may be played"))
    rows = [{"id": f"{t}-s11", "source": "sim", "template": t, "seed": 11, "split": "held-out", "admitted": True} for t in TEMPLATES]
    write(tmp_path / "tasks.json", rows)
    with pytest.raises(BenchError) as raised:
        field_bench.run("full", ["loci"], out=tmp_path / "out", allow_paid=True, budget_usd=10.0, tasks_path=tmp_path / "tasks.json")
    assert raised.value.code == "ask_on_loss" and len(raised.value.allowed) == 4 and not (tmp_path / "out").exists()


# --- the baseline is always played, drift and the writer are the profile's -----------------------------------------------------------

def test_the_live_part_of_a_paid_smoke_plays_the_model_and_effort_asked_for(tmp_path, monkeypatch):
    """A paid smoke once played its live run at the default effort although `--effort xhigh` was given (18 October): the one
    paid run that checks the live loop must run what the measurement will run."""
    calls: list = []
    monkeypatch.setattr(field_bench, "_play", lambda out, **kwargs: calls.append(kwargs) or {"runs": []})
    field_bench.run("smoke", ["loci"], out=tmp_path / "out", model="claude-haiku-5-5", effort="xhigh", allow_paid=True,
                    budget_usd=2.0, tasks_path=tmp_path / "none.json")
    live = [call for call in calls if call["harness"] == "claude-code"]
    assert len(live) == 1 and (live[0]["model"], live[0]["effort"]) == ("claude-haiku-5-5", "xhigh")


def test_a_baseline_alone_plays_every_task_of_both_looks_in_one_batch_and_decides_nothing(tmp_path, monkeypatch):
    """`run quick --arms loci` has no variant to decide: one batch of loci on all 24 tasks of both looks, no report and no
    decision, bench.json naming it as the baseline. Nothing is looked up in an earlier output: a baseline is never reused (the cache
    was dropped, 1 October: it saved about $4 a variant and hid how few tasks decided)."""
    calls: list = []
    monkeypatch.setattr(field_bench, "_play", fake_quick(calls, [0.0] * 24))
    out = tmp_path / "out"
    result = field_bench.run("quick", ["loci"], out=out, allow_paid=True, budget_usd=10.0, tasks_path=quick_tasks(tmp_path / "tasks.json"))
    assert len(calls) == 1 and sorted(calls[0]["ids"]) == sorted(f"{t}-s{s}/loci" for t in TEMPLATES for s in range(1, 7))
    meta = json.loads((out / "bench.json").read_text(encoding="utf-8"))
    assert meta["baseline"] == {"arm": "loci"} and "uses" not in meta and result["decisions"] is None and not (out / "report.md").exists()


def test_report_against_another_output_grades_it_again_before_it_pairs_and_stops_when_that_fails(tmp_path, monkeypatch):
    """`report NEW --against BASE_OUT` (a code change): a change to the grader applies to both sides of a pair, so the report grades
    BASE_OUT's runs again (field_run.grade_all) before reading them, and a run that cannot be graded again refuses the report rather
    than pair a stale grade. The baseline arm comes from NEW's bench.json."""
    base, out = tmp_path / "base", tmp_path / "out"
    write(out / "bench.json", {"profile": "scripted", "baseline": {"arm": "loci"}})
    for template in TEMPLATES:
        write_run(base / "runs" / f"{template}-s1" / "loci", f"{template}-s1", 0.3)
        write_run(out / "runs" / f"{template}-s1" / "context", f"{template}-s1", 0.5)
    graded: list = []
    monkeypatch.setattr(field_run, "grade_all", lambda path: graded.append(Path(path)) or {"graded": 1, "failed": {}})
    assert field_bench.report(out, against=base)["paired"]["context"]["pairs"] == 4 and graded == [base]
    monkeypatch.setattr(field_run, "grade_all", lambda path: {"graded": 0, "failed": {"x": "ValueError: boom"}})
    with pytest.raises(BenchError) as raised:
        field_bench.report(out, against=base)
    assert raised.value.code == "regrade_failed" and raised.value.allowed == ["ValueError: boom"]


def test_every_profile_plays_odometry_drift_and_the_scripted_one_writes_noisily_unless_told_otherwise(tmp_path, monkeypatch):
    """Goal-fix round (1 October): odometry drifts 0.02 m per m in every profile (it was exact, so position doubt never mattered), and
    `scripted` plays the noisy scripted writer (the ideal one copied every detection exactly and sat at the ceiling). `--writer ideal`
    overrides it; quick and smoke leave the writer ideal (a live harness ignores it) and smoke's live run carries the same dials. An
    unknown writer is refused before anything is planned."""
    calls: list = []
    monkeypatch.setattr(field_bench, "_play", fake_quick(calls, [0.0] * 24))
    tasks = quick_tasks(tmp_path / "tasks.json")
    field_bench.run("scripted", ["loci", "context"], out=tmp_path / "a", tasks_path=tasks)
    field_bench.run("scripted", ["loci", "context"], out=tmp_path / "b", tasks_path=tasks, writer="ideal")
    field_bench.run("quick", ["loci", "context"], out=tmp_path / "c", tasks_path=tasks, allow_paid=True, budget_usd=10.0)
    assert [(c["drift"], c["writer"]) for c in calls] == [(0.02, "noisy"), (0.02, "ideal"), (0.02, "ideal")]
    smoke: list = []
    monkeypatch.setattr(field_bench, "_play", lambda out, **kwargs: smoke.append(kwargs) or {})
    field_bench.run("smoke", ["loci"], out=tmp_path / "d", tasks_path=tasks, allow_paid=True, budget_usd=2.0)
    assert [(c["harness"], c["drift"], c["writer"]) for c in smoke] == [("scripted", 0.02, "ideal"), ("claude-code", 0.02, "ideal")]
    monkeypatch.setattr(field_bench, "_play", lambda *a, **k: pytest.fail("nothing may be played"))
    with pytest.raises(BenchError) as raised:
        field_bench.run("scripted", ["loci"], out=tmp_path / "e", tasks_path=tasks, writer="perfect")
    assert raised.value.code == "invalid_config" and raised.value.allowed == ["ideal", "noisy"] and not (tmp_path / "e").exists()


def test_a_better_that_raises_confident_errors_is_not_a_win_and_stops_the_arm(tmp_path, monkeypatch):
    """The deltas +0.2/0.3/0.4 are 'better' at the first look (interval [0.246, 0.354]), but every post-loss answer of the arm is
    confidently wrong against none of the baseline's: the paired rise is +1.0, far over the 0.05 guardrail. The verdict is 'better
    (fails the confident-error guardrail)': a stop that is not a win, so the arm is not extended and its decision is that string."""
    calls: list = []
    monkeypatch.setattr(field_bench, "_play", fake_quick(calls, [0.2, 0.3, 0.4] * 8, wrong={"context"}))
    result = field_bench.run("quick", ["loci", "context"], out=tmp_path / "out", allow_paid=True, budget_usd=10.0,
                             tasks_path=quick_tasks(tmp_path / "tasks.json"))
    assert len(calls) == 1 and result["decisions"] == {"context": "better (fails the confident-error guardrail)"}
    value = json.loads((tmp_path / "out" / "report.json").read_text(encoding="utf-8"))
    assert value["paired"]["context"]["primary"]["guardrail"] == {"confidently_wrong": pytest.approx(1.0), "limit": 0.05, "fails": True}


def test_the_unsure_read_share_can_decide_an_arm_like_the_primary_and_the_reground_share(tmp_path, monkeypatch):
    """The primary's +0.4/-0.2 are ambiguous (extend). The arm read memory after 1.0 of its moments of doubt and the baseline after 0.5 on
    every task: the paired difference is +0.5 with no spread, so declared on `unsure_read_share` the arm stops 'better' at the first
    look; declared on the primary it would extend."""
    calls: list = []
    monkeypatch.setattr(field_bench, "_play", fake_quick(calls, [0.4, -0.2] * 12, unsure={"loci": 0.5, "context": 1.0}))
    out = tmp_path / "out"
    result = field_bench.run("quick", ["loci", "context"], out=out, allow_paid=True, budget_usd=10.0, decide="unsure_read_share",
                             tasks_path=quick_tasks(tmp_path / "tasks.json"))
    value = json.loads((out / "report.json").read_text(encoding="utf-8"))
    assert len(calls) == 1 and result["decisions"] == {"context": "better"}
    assert value["paired"]["context"]["primary"]["decision"] == "extend"
    assert value["paired"]["context"]["unsure_read_share"]["mean"] == pytest.approx(0.5) and value["decide"] == "unsure_read_share"
    assert value["paired"]["context"]["decided"] == {"measure": "unsure_read_share", "n": 12, "families": ["count"]}


def test_report_without_a_recorded_baseline_asks_for_one(tmp_path):
    """An output with no bench.json has no baseline arm to pair against: the error says to name it."""
    with pytest.raises(BenchError) as raised:
        field_bench.report(tmp_path)
    assert raised.value.code == "no_baseline" and raised.value.allowed == ["--baseline ARM"]


def test_a_family_a_constant_answer_predicts_leaves_the_primary_and_does_not_gate_solvability(tmp_path):
    """A family whose constant answer scores 0.5 or more over the dev tasks tests no memory (path length is about steps times
    stride; a fixed loop holds the same things): admission drops it from the post-loss memory score and the constant check, and
    solvability is judged only on the families the primary counts. Here `count` has the truth 10 in every run, so its constant 10
    scores 1.0 (predictable) while `blocked` (yes, no, no) is right 2 times in 3 for the constant "no" (0.667, also predictable)
    and `goal_side` (left, right, ahead) only once (0.333, kept). Regression: the oracle took the weakest of every family, so a
    family the reference never answers (blocked/change, asked at fixed steps) rejected 39 of 40 tasks."""
    def ask(items):
        return {"ask_id": "a1", "trigger": "after_loss", "step": 8, "questions": items}

    truths = [("yes", "left"), ("no", "right"), ("no", "ahead")]
    runs = [tmp_path / f"r{i}" for i in range(3)]
    for run, (blocked, side) in zip(runs, truths):
        jsonl(run / "asks.jsonl", [ask([{"id": "c", "family": "count", "kind": "number", "truth": 10, "memory": True},
                                        {"id": "b", "family": "blocked", "kind": "choice", "options": ["yes", "no"], "truth": blocked, "memory": True},
                                        {"id": "s", "family": "goal_side", "kind": "choice", "options": ["ahead", "behind", "left", "right"],
                                         "truth": side, "memory": True}])])
        jsonl(run / "truth.jsonl", [{"step": 0, "t_s": 0.0}, {"step": 1, "t_s": 10.0}])
    keys, answers = field_bench.predictable(runs)
    # leave one out: run 0's constant comes from runs 1 and 2 (blocked no, no -> "no"; goal_side right, ahead -> "ahead", the tie to
    # the first in sorted order); run 1's from runs 0 and 2 (yes, no -> "no"; left, ahead -> "ahead"); run 2's from 0 and 1 (yes,
    # no -> "no"; left, right -> "left"). blocked is right on runs 1 and 2 (0.667), count everywhere (1.0), goal_side never (0.0).
    assert [a["goal_side"] for a in answers] == ["ahead", "ahead", "left"]
    assert keys == {"blocked": pytest.approx(0.667, abs=1e-3), "count": 1.0}
    drop = set(keys)
    assert drop == {"blocked", "count"}
    forced = {"questions": [q("after_loss", "count", 1.0), q("after_loss", "goal_side", 0.5), q("after_loss", "blocked", 0.0)]}
    free = {"questions": [q("end", "goal_side", 0.9, memory=False), q("fixed", "goal_side", 0.9, memory=False),
                          q("fixed", "change", 0.0, memory=False)]}
    assert field_bench.post_loss_memory(forced, drop) == (0.5, 1)
    assert field_bench.primary_families(forced, drop) == {"goal_side"}
    assert field_bench.weakest_family(free, {"goal_side"}) == pytest.approx(0.9)
    assert field_bench.constant_score(runs[0], answers[0], drop) == 0.0    # run 0's goal_side is left; its constant says ahead


def test_an_arm_given_by_path_is_played_and_decided_under_its_toml_name(tmp_path, monkeypatch):
    """field_run names run folders and ids by the arm's TOML `name`, so the bench must too: an arm typed as a path is handed to
    field_run as typed (it loads the file) while ids, decisions and the output folder use its name. Regression (1 October): the
    bench built ids from the typed path, and field_run refused 'fetch_return-s1/C:/.../rule-variant.toml' as an unknown run."""
    variant = tmp_path / "some file.toml"
    variant.write_text((Path(field_bench.ROOT) / "benchmarks" / "arms" / "loci.toml").read_text(encoding="utf-8")
                       .replace('name = "loci"', 'name = "rule-variant"', 1), encoding="utf-8")
    calls: list = []
    monkeypatch.setattr(field_bench, "_play", fake_quick(calls, {"rule-variant": [0.2, 0.3, 0.4] * 8}))
    result = field_bench.run("quick", ["loci", str(variant)], out=tmp_path / "out", allow_paid=True, budget_usd=10.0,
                             tasks_path=quick_tasks(tmp_path / "tasks.json"))
    assert calls[0]["arms"] == ["loci", str(variant)]
    assert {i.split("/")[1] for i in calls[0]["ids"]} == {"loci", "rule-variant"}
    assert result["decisions"] == {"rule-variant": "better"}
