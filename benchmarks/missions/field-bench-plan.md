# Plan: fast free checks and one tiered benchmark (1 October 2026)

Planning only; nothing in the repo was edited.

## 0. Measured while planning (free)

- `pytest e2e -n 8 --dist load --durations=120`: **4m52s**, 393 passed, 2 failed, 7 xfailed, 3 skipped (404 collected).
  The 10.6 min figure ran under the pyproject default `--dist loadscope`, which puts each module on **one** worker: all
  149 ladder tests ran serially. Under `load`, the per-process `@cache` of `_solved(name, rung)` misses in each worker,
  so the same solve repeats (pass_and_park rung 3: 29 s, 26 s, 24 s in three tests).
- CPU (top 120 tests): test_ladder ≥ 1,328 s; test_intervals ≥ 485 s (31 tests of 40–66 s, each kind recomputing
  its queries); everything else under 45 s per file. Each field_scenes and field_sim test is under 7 s.
- The 2 failures are `test_the_t2_and_t3_acceptance_holds_at_seed_1[lookalike-{2,3}-left]` (KNOWN_SEED_1 lists rung 0
  only).
- P1, per question: post-loss memory scores have an SD of 0.41–0.47 (mostly 0/1). The loci arms had about 4.5 memory
  questions per loss. `heard` scored 1.0 in every arm (likely inert).
- `src/loci/eval`: 170 modules, 33.2k lines. 92 modules (16.1k lines) are reachable from none of these: the T3 core,
  T0, T1, T2 and the package builders. Of the 3,678 unit tests, 740 sit in 58 files that import those 92 modules.

## 1. Free checks: contracts, not measurements (target ≤ 3 min)

**Rule.** A free check guards a contract (an honesty invariant, a schema, the pipeline). A statistic swept over seeds
and rungs is a measurement: it runs as a script or in the benchmark.

**Command.** `uv run --extra e2e --extra dev pytest e2e -n 12 --dist loadgroup -q`.
- `loadgroup` distributes like `load`. Only a module sharing a fixture marks `xdist_group` (test_field_dryrun).
- Expensive setup is `@cache`d per process and is exactly one test, so no worker repeats another's solve.

| File | Now | After | Change |
| --- | --- | --- | --- |
| test_ladder.py | 149 | ~39 | **One case per (time scenario, rung, seed):** 23 at seed 2 and 6 at seed 1. Each case:<br>• feeds once (`TimeOracle`);<br>• asserts the feeds-and-resolves invariants on that place;<br>• runs every question's checks, with KNOWN merged per (scenario, rung). `known.expect` still works per check.<br>**Folded in:** planted, nothing_planted and relabel go into their cases; tagged-and-asked goes into question_list_is_current.<br>**Dropped from the rung matrix:** the 10 old SCENARIOS (test_oracle feeds them).<br>**Kept as is:** the 9 cheap harness tests.<br>**Seed-1 failures:** registered in KNOWN_SEED_1 with their measured shapes (xfail; a fix shows XPASS) and logged in FINDINGS. |
| test_intervals.py | 31 | 2 | The gate at seed 2, rung 2: one test computes the queries once and asserts every kind; plus the too-few-answers test. The sweep (seeds 1–2 × rungs 1–3) moves to `e2e/intervals.py`, run in `full`. |
| test_field_scenes.py | 118 | ~25 | `test_the_scenario_contract[template-seed]` (12 cases) checks determinism, JSON round trip, well-formedness, that blockers block, and that the agent is never told a name. Each template's own test loops over its seeds, including inspect reachability over seeds 1–30. Bad dials are one loop. |
| test_field_sim.py | 24 | 24 | Unchanged. |
| test_field_dryrun.py | 5 | ~7 | xdist_group. Adds the forced-loss contract (pauses at the listed steps, identical `after_loss#n` slots across arms) and scripted loci > none (the free known-order check). |
| test_oracle, graders, feeds, known, timing, golden, interval_sampling, oracle_subjects | 67 | 67 | Unchanged. |
| test_metrics.py (+ identity_metrics.py, measure_identity.py) | 2 | 0 | Delete: they grade loci's own identification (VISION §8). |
| test_missions, test_interface_twins, test_real_photos | 6 | 0 | Delete with their modules (stage 1). |
| test_round3_frames (+ e2e/round3_*.py) | 4 | 0 | Delete in stage 2 (round3_items imports them until then). |

**Expected result.**
- About 165 tests (from 404), about 710 CPU-s, **1.5–2.5 min** on 12 workers. The critical path is the interval gate,
  about 70 s.
- Proof nothing was lost: a script lists every (scenario, rung, seed, question, check) id before and after. The lists
  must match, except the interval cells moved to the script.

**Also.**
- Delete e2e/harness.py and summary.py (the old paid rendered suite).
- Run units with `-n 12`, not 3. After about 700 legacy tests go, expect roughly 2 min (measure it).

## 2. One benchmark, one runner

**Tasks.** A task is (source, template-or-package, seed). One list, `e2e/bench/field/tasks.json`, holds every
candidate with:
- its split: dev is sim seeds 1–10; held-out is sim seeds 11–20 plus every recorded package, never tuned on;
- its admission evidence and disposition (rejections go to `rejections.jsonl`).

Every source runs through the same `FieldSession`, step tool, arms, forced loss, `field_grade` and `field_report`.

| Source | Loop | Perception | World | Haiku $/run (est.) | Role |
| --- | --- | --- | --- | --- | --- |
| sim, scripted agent | closed | text list | synthetic | 0 | admission; store-change filter |
| sim, text | closed | detector-style list | synthetic, seeded | ~0.35 | **quick** |
| sim, image | closed | MuJoCo renders | synthetic | ~0.8–1 | full: identity by eye |
| recorded ARKit (11 captures, 8 homes) | fixed route | real photos | real homes, VSI questions | ~1 | full: realism confirmation |
| recorded botyard (10 flights) | fixed route | renders | synthetic | ~1 | full only (continuity); drop after one full if it adds nothing over scout_follow |

**How the tiers rank.** No single ladder fits.
- ARKit is the most realistic data we have, not a lower tier. But it is open loop, has 8 independent homes and costs
  the most per pair, so it **confirms**.
- Botyard recordings are renders like MuJoCo, and open loop. `scout_follow` now covers their moving car in closed
  loop.
- The text sim gives the most control per dollar, so iteration happens there. Text reduces identity to word matching:
  identity claims wait for image mode in `full`.

**Botyard's closed loop (mission_sim/server, nervelet/zenoh): do not integrate.** It runs in real time, so it measures
latency and control skill (VISION §8 says not to). It is nondeterministic, so nothing pairs, and its dependencies are
heavy. `field_sim` is already a deterministic closed loop.

**Recorded source.** New `src/loci/eval/field_replay.py` (~250 lines).
- `ReplaySim(package)` implements `Sim`. `act()` returns the next frame; the action is validated and recorded, not
  executed (`moved` = "followed the recorded route, N m").
- Observation: the pose in the pose frame (origin at frame 0), the PNG, `seen=[]` (image only). Truth comes from
  truth.json; `shown`/`identified` come from visibility `seen`.
- `scenario(package)` puts forced losses at `after_frame − 1` of each checkpoint, with
  `asks.after_loss = {"k": 1, "families": ["package"]}`. So every checkpoint ask is post-loss, in every arm.
- `instantiate()` returns the questions.jsonl rows due at that step (`memory: true`). field_grade scores them with
  `mission_score`, as T2 did.
- Admission evidence is T0's oracle on the same packages.
- Packages move from a worktree (`...d529bd/e2e/results/missions/packages-v5`) to
  `~/.loci/benchmarks/loci-packages/v5` (`--packages` / `LOCI_PACKAGES`).

**T0, T1, T2.**
- T0 is kept, frozen: the free real-package store diagnostic and the recorded admission oracle.
- T1 (`mapping_run/server/reply/inputs/prepare`) and T2 (`mission_probe/prompts/report` and its round3 chain) retire
  after the recorded smoke passes. So do the T1-tape analyses: `mission_counterfactual(_report)`, `mission_ceiling`,
  `tape_cost`, `write_signals`, `join_signals`.
- Results stay on disk; FINDINGS cites a tag.

**Deletions.** Tag `legacy-eval-2026-10-01` first.
- **Stage 1 (now).** The 92 unreachable modules: round2_*, probe_*, most interface_*, the botyard closed loop (mission_{sim,
  server,loop,run,cases,oracle*,scene_*,checks,interface*,protocol_grading,uncertainty}), real_photo_*,
  truth_identity_*, fidelity*, run, execution, adapter, editors, align, match, metrics, motion, record, replay,
  reporting, scripted, sensors, red_drone_scene, round3_{ceiling,fragments,memory,x5}.
  - That is about 16k lines and about 700 unit tests (split the mixed files). Also e2e/test_missions,
    test_interface_twins, test_real_photos and bench/botyard_smoke.py.
  - Keep `__init__.py`. Recompute reachability with a script; never delete from a hand-written list.
- **Stage 2 (after the recorded smoke).** T1, T2, the tape analyses, round3_*, profiles, object_* and e2e/round3_*:
  about 8k more lines. Final eval is about 9k lines.
- **Also.** `field_scripted_memory` imports `mission_t0` only for `COLOURS`; move it into `field_types`.

**Runner.**
- `field_run` stays the primitive: plan, run, grade.
- New `field_bench.py` (≤ 400 lines) owns profiles, admission, the sequential loop and the baseline cache.
- plan.json gains `source`, `loss: {"mode": "forced"|"auto"|"off", "after": [...], "compact_tokens"}`, `profile` and
  `code: {"rev", "dirty_sha256"}`. A paid run refuses changed code, as it refuses a changed arm.
- `run_all` gains `ids=`, and `MAX_WORKERS` becomes 12.

## 3. Profiles

| Profile | Tasks | Steps / losses after | Wall / cost | Purpose |
| --- | --- | --- | --- | --- |
| smoke | scripted: 4 templates × s1; live Haiku: fetch_return s1 and one 6-frame ARKit home | 10 / 4, 7 | ~4 min / ~$1 | plumbing only |
| scripted | all admitted dev tasks (≤ 40), scripted | 24 / 7, 14, 21 | ~2 min / $0 | store changes under ideal writes (a filter, not uplift) |
| **quick** | 12 admitted dev tasks (first 3 seeds per template), Haiku 4.5, text, auto compaction off, 12 workers, `--run-usd 1`; extension: next 3 per template | 24 / 7, 14, 21 | ~9 min, ~$4 (cached baseline); ~15 min, ~$8.5 (both arms) | the iteration loop |
| full (by hand) | held-out sim 4 × 5 at 40 steps (losses 10/20/30) with baseline, variant, loci-noread and none; plus auto compaction, Sonnet 5.5 high, image sim on 2 templates, 21 recorded packages | — | ~3 h / ~$150–180 | confirm winners; known order |

**Quick, predeclared.**
- **Losses.** Avoid the fixed ask (step 12) and the end ask; after-loss asks land at steps 8, 15 and 22.
- **Primary.** `score_post_loss_memory`: per task, the mean of (variant − baseline) over the `after_loss#n/family`
  slots both arms answered.
- **Statistic.** The mean over tasks with a 95% Student-t interval (the existing 90% bootstrap is also shown). One
  attempt per (task, arm).
- **Secondary.** Re-ground rate (paired over 3 losses; McNemar on the first), fragmentation after loss, confidently
  wrong, dollars, seconds.
- **Stopping, two looks.**
  - **12 pairs:** stop if the interval excludes 0 (better or worse). Stop as "not better" if the one-sided 90% upper
    bound is below +0.05.
  - Otherwise extend to **24 pairs** (~9 min, ~$4), then decide or report "inconclusive at quick".
  - Overall type I error is about 8%; the report says so.
- **Failed runs.** Never relaunched. A run that never started is unscored; a started one counts what it answered, and
  its gaps are listed under `missing`.

**Power (assumptions explicit).** SD_diff is not measured yet; calibration fixes it. It rests on:
- per-question SD 0.43 (P1);
- m ≈ 12 memory questions per run (3 losses × ~4);
- within-run correlation 0.1–0.4 (P1 cannot estimate it), giving a per-run SD of 0.18–0.29;
- arm-to-arm correlation 0.4 per task.

| SD_diff | n=12: 95% half-width | n=12: effect at 80% power | n=24: half-width | n=24: effect at 80% power |
| --- | --- | --- | --- | --- |
| 0.20 | 0.13 | 0.18 | 0.08 | 0.12 |
| 0.28 (central) | 0.18 | 0.25 | 0.12 | 0.17 |
| 0.35 | 0.22 | 0.31 | 0.15 | 0.21 |

**What quick can settle.**
- Large design questions: in P1, loci → loci-rule was +0.17 and notes → loci-rule +0.38 (n = 1 each).
- Not 0.05-level tuning. That belongs to the scripted tier or `full`.
- FIELD-MISSIONS §3's "20 pairs, MDE about 0.08" implies an SD_diff of 0.12. Nothing supports that; replace it with the
  calibrated number.
- **Contingency, not built:** if SD_diff > 0.30, quick switches to fixed routes. The sim replays the scripted oracle's
  trajectory through `ReplaySim`, which removes trajectory variance at the price of the closed loop.

**Admission into quick.** `field_bench admit`: free, ~4 min, 80 sim tasks × 3 scripted runs at 24 steps.
1. **Solvable:** the scripted loci agent without loss scores ≥ 0.8 on every graded family the task asks.
2. **Unearned by inaction:** the scripted none agent with forced loss scores ≤ 0.5 post-loss memory. A constant answer
   (each family's median dev truth, computed offline) scores ≤ 0.4.
3. **Discriminates:** scripted loci minus scripted none (both forced) is ≥ 0.3, with ≥ 6 post-loss memory questions.
4. **Specified and fairly graded:** the grader unit tests, and no truth reaches an agent-facing text (dryrun).
5. **Live calibration, once.** Haiku, quick-24, `loci-rule` against `loci-noread`, ~$17, ~30 min, needs Dan's go.
   - A task where both arms score ≥ 0.95 or ≤ 0.05 becomes a labelled anchor, left out of the statistics.
   - A family where every arm scores ≥ 0.95 is inert and dropped from the primary (probably `heard`).
   - The run measures SD_diff.

**Known-order checks.**
- Scripted: loci beats none at every admission.
- Live, at calibration and in every full: `loci-noread` (new arm: `loci` with `loci_tools = []` and `digest = false`)
  and `none` both rank below `loci-rule`, with the interval excluding 0. If either fails, no claim stands.

**Kept apart:** harness checks (units, free e2e, smoke, the fake-claude driver test); benchmark validation
(`e2e/bench/field/`: README with claim and commands, card.md, tasks.json, rejections.jsonl); agent measurement
(`e2e/results/bench/<stamp>-<name>/`).

## 4. Deterministic loss

**Session.** `field_session` takes `losses` from the plan.
- The packet delivering observation Li has `"status": "pause"`: the observation as usual, plus "Operator: pause here.
  End your turn now; you will be told to continue."
- Until a new compactions.jsonl row exists, every step call returns the same pause packet (journal `pause`) and
  advances nothing.
- The next call reads the row and schedules the after-loss ask at Li + 1, the same step in every arm.

**Driver.** New `field_driver.py`; it takes `invocation`/`_paid` out of field_run, which is at 471 lines.
- It runs `claude -p --input-format stream-json --output-format stream-json --verbose` plus today's flags. The first
  prompt goes in as a stdin user message; stdout is copied to transcript.jsonl.
- On each `result` event, it reads the last steps.jsonl row:
  - `pause`: send `/compact`, wait for `compact_boundary` and its `result`, then send "Continue the mission." (the same
    for every arm);
  - `end`: close stdin;
  - anything else: send the same continue message, at most 3 times with no new step, then mark the run incomplete.
- A wall limit kills the process.

**Forced mode settings.**
- Auto compaction is off (`DISABLE_AUTO_COMPACT=1`); 7-step segments stay near 15k tokens.
- A run whose `compact_boundary` count misses its schedule is flagged and left out of the primary.
- The Stop hook also allows stopping at `pause`.
- The scripted agent takes the same `losses` (`forget_every` becomes shorthand).

**Auto mode.** Unchanged: `loss.mode="auto"`, 25k tokens, mid-turn, unannounced. It is realism in `full` and is never
paired with forced runs. A turn-boundary pause resembles a session restart, which VISION §8 counts, and the summarizer
is the same.

## 5. Experiments it serves fast

| Experiment | Command | Wall | Cost |
| --- | --- | --- | --- |
| (a) store config | `python -m loci.eval.field_bench run scripted --arms loci,<variant>.toml --out OUT` (the variant is an arm TOML with `[store]`; arms already load by path) | ~2 min | $0 |
| (a) loci code | scripted on the base rev (cached) and on the branch, then `field_report --out NEW --against BASE_OUT` | ~2 min each | $0 |
| (a), only if scripted is ≥ +0.03 or the change is agent-facing | `field_bench run quick --arms <variant> --baseline-from CACHE --allow-paid --budget-usd 10` | ~9 min (+9 extension) | ~$4 (+$4) |
| (b) prompt, doc or arm | quick with the cached baseline, or both arms fresh | ~9 / ~15 min | ~$4 / ~$8.5 |
| (c) model | `field_bench run quick --arms loci --model claude-sonnet-5-5 --effort high --baseline-from HAIKU_CACHE` | ~10 min | ~$12 |
| (c) harness | not built: the driver is Claude Code's | — | — |

**Baseline cache.**
- Key: profile, arm fingerprint, model, effort, perception, steps, losses, code rev.
- For a code change, the cached rev must be an ancestor of HEAD; the report prints `git diff --stat`.
- Refresh weekly or after 3 uses, so one lucky sample does not bias many comparisons. Winners are confirmed in `full`
  with fresh baselines.

## 6. Lanes (Sonnet, worktrees, disjoint files)

**Lane 0 (lead, first, ~30 min).**
- Tag the legacy code.
- Freeze in `field_types.py`: status `pause`; plan keys `source`, `loss`, `code`, `profile`; the pause and continue
  texts; recorded `world = {"source": "recorded", "package": id}`.
- Freeze the tasks.json row: `{id, source, template|package, seed, split, admitted, evidence{oracle, loci_forced,
  none_forced, constant, memory_questions}, reasons}`.

| Lane | Owns | Measured by |
| --- | --- | --- |
| A free checks | e2e/test_ladder, test_intervals, test_field_scenes, known.py, intervals.py; deletes e2e/harness.py, summary.py, identity_metrics.py, measure_identity.py, test_metrics.py | check-id lists equal; e2e wall ≤ 3 min with `--durations=20` attached |
| B loss, server side | field_session, field_hook, field_scripted*, field_mcp; e2e/test_field_dryrun; tests/eval/test_field_{session,hook,scripted,mcp} | pause at the listed steps; no advance while paused; after-loss slots identical across arms; dryrun green |
| C driver and runner | new field_driver.py; field_run.py; test_field_run; new test_field_driver (a fake `claude` stub emitting stream-json) | /compact exactly at pauses; continue after; nudge cap. Live smoke: compact_boundary = PostCompact rows = schedule |
| D recorded source | new field_replay.py; e2e/field_entry.py; field_grade.py; test_field_replay + tests/fixtures/package-mini (6 frames); copies packages | fixture plays end to end; scores equal mission_score's; live smoke on one home |
| E bench and statistics | new field_bench.py; field_report.py (t-interval, `sequential()`, `--against`, inert families, anchors); field_arms/loci-noread.toml; e2e/bench/field/*; test_field_{bench,report} | stop rules on constructed differences; admission on fake grades, then the real free admission writes tasks.json |
| F stage-1 deletions | the 92 modules, their tests, the three e2e tests, bench/botyard_smoke.py | units and ruff green; reachability output attached; unit wall before and after at `-n 12` |

**Order.**
1. Lane 0, then A–F in parallel.
2. Integrate on one branch; free checks, units and ruff.
3. Smoke: the scripted part is free; the live part is ~$1 and needs Dan's go.
4. Admission (free), then calibration (~$17, Dan's go).
5. Lane G (docs).
6. F2: stage-2 deletions.

**Lane G (docs).** TESTING.md: a short top section on the free checks and the benchmark; older sections marked
historical. MISSION-TESTS.md: T0 kept, T1/T2 retired, recorded tier replaces them. FIELD-MISSIONS.md: §3 rules from
calibration, §6 pause/loss/source contracts, §8 replaced by profiles. e2e/README.md: rewritten (stale text moves to
RESULTS). AGENTS.md commands. STORE.md §12 decisions. FINDINGS: today's durations, the seed-1 failures, admission,
calibration.

**Do not build:** the botyard closed loop; Codex or pi drivers; a fixed-route sim unless SD_diff > 0.30; new
question families or record fields; image perception for the scripted agent or text perception for recorded packages;
LLM judges, dashboards, profile TOMLs, factorial arm matrices, a statistics library (one 30-line function), a
Harbor-style package; more than 100 steps in any profile (`--long` and car-long stay manual).

**Risks.**
- 12 concurrent Haiku sessions may hit Max-plan rate limits. Calibration shows it; fall back to 8 workers (quick about
  20 min).
- `--max-budget-usd` across stream-json turns is unverified; smoke checks it.
- 12 sessions need about 10 GB. Never stack them on the free suite.
- Tasks cluster in 4 templates; the report shows per-template means beside the interval.
