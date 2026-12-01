# Quality card: field benchmark

The benchmark's measured account of itself (benchmaker quality card), as of 1 October 2026. Every entry cites its evidence;
`pending` marks what nothing has measured yet. Stage: **draft** (admission and calibration done; `trail_patrol` has no admitted
task, `scout_follow` is uncalibrated, and no fresh reviewer has audited tasks, graders or realism).

Evidence: admission is `tasks.json`, `families.json` and `rejections.jsonl` in this folder. Calibration is
`benchmarks/results/bench/calibration-2/` (and the earlier, confounded `calibration-1/`; `report.md`, `report.json`; results are
untracked, so the numbers are also in FINDINGS.md, 1 October 2026).

## Claim

See README.md. Systems the benchmark must measure: `loci` and its variants on Claude Haiku 4.5 (text perception, forced
loss); Sonnet 5.5 high in `full`. Difficulty target: the weakest comparison arm off the floor, the strongest not saturated (anchors
and inert families excluded). Calibration systems: `loci-rule`, `loci-noread` and `none`, Haiku, `quick`, once, on `fetch_return`
and `inspect_rounds` tasks. That calibration carries selection bias and is never counted as measurement; held-out tasks are
calibrated by nothing in the comparison set.

Known-order check: `none` ranks below `loci`, the 95% interval below 0 (in every `full`, and at calibration). The retired arms: docs/arms-tested.md.
**Result: holds** (calibration ran `loci-rule` and `loci-noread`, since retired). `loci-noread` -0.247, 95% t-interval [-0.381, -0.114] (10 tasks); `none` -0.277 [-0.459, -0.095] (9 tasks).

## Task admission (per task: `tasks.json`; rejections: `rejections.jsonl`)

| Criterion | Evidence |
| --- | --- |
| Realistic | synthetic MuJoCo worlds with text perception (a detector-style list), labelled as such; recorded ARKit and botyard packages and image perception only in `full`, not run; a fresh-reviewer realism review: pending |
| Solvable | every primary family answered at 0.8 or more by the better of two scripted references without a loss (the whole context with no store; loci), so neither a store's misses nor the store-free agent's crude count deletes a task. 1 October (drift 0.02): 20 of 40 dev pass (weakest family 0.94 on average, minimum 0.80; the context alone 0.73, loci alone 0.87), 10 fail; 11 of 20 held-out pass |
| Unearned by inaction | scripted `none` after a forced loss: 0.003 on average over the admitted tasks (at most 0.04), limit 0.5. Leave-one-out constant answer: 0.17 on average (at most 0.32), limit 0.4; 11 tasks fail it, 10 of them `trail_patrol`. The live `none` arm scores 0.496 at calibration: the property is the scripted agent's, not the live one's |
| Specified | `test_no_truth_reaches_an_agent_facing_text`, `test_the_agent_never_sees_the_run_or_scene_names`, the grader and question unit tests; a fresh-auditor review of tasks: pending |
| Fairly graded | `benchmarks/tests/test_field_grade.py`, `test_field_questions.py`, `mission_score` tests; a fresh-reviewer audit of the graders on deliberately broken answers: pending |
| Shortcut-resistant | constant answers scored offline in `admit` (leave-one-out): `target_side` is predictable (0.6) and leaves the primary; `trail_patrol` is rejected for it. An adversary run: not run |
| Calibrated | no anchor (both arms at or above 0.95, or at or below 0.05) among the 10 calibration tasks; one inert family, `target_side` |
| Hard for the right reason | failure transcripts read for the claimed ability: pending. Secondary measures point the right way: `loci-noread` fragments more after a loss (1.56 against 1.28 things per object) and never re-reads |

## The card

| Property | Evidence |
| --- | --- |
| Realism | synthetic worlds and a text detector list (see Realistic above); from the goal-fix round of 1 October odometry drifts 0.02 m per m in every profile and in admission (it was exact: position doubt never mattered), and the `scripted` profile writes through a noisy scripted writer (ranges off by N(0, 30%) with the stated doubt left the detector's, 20% of words drifted, 20% of refs wrong, 20% of detections unwritten; tuned so the scripted loci agent's post-loss memory falls about 0.13, from 0.92 to 0.79 on seeds 1-6 and 0.94 to 0.81 on 7-12, where T0's 10% dials moved it only 0.06; `--writer ideal` for the old perfect copy). Live calibration-1 ran with exact odometry and the ideal writer. The recorded packages ran only scripted, as plumbing; pending: a fresh-reviewer review, and `full`'s image and recorded runs |
| Honest doubt and confident errors | since 1 October every verdict carries the confident-error guardrail: a "better" whose paired `confidently_wrong` rose by more than 0.05 is "better (fails the confident-error guardrail)", not a win (unit-tested on hand values; not yet seen in a live run). Coverage by family per arm is in every report. Before the guardrail the deciding score was blind to doubt: a store variant that took the agent's range doubt at face value moved neither coverage (0.923) nor confidently wrong (0.043) (the goal review's free scripted run; the goal's place came from box triangulation, where that factor has almost no effect) |
| Memory growing surer | pending: `convergence` (loci's place and 95% radius for every thing the agent wrote, at mission end, by sightings 1, 2-3, 4-6, 7+) and the unsure-read share (memory reads after a target lost, a blocked move or a goal change) are reported as secondary measures from the next run; nothing has measured them live yet, and the earlier one-off cross-section is in FINDINGS.md |
| Validity | reference pass rate: the best scripted reference without a loss, 0.94 on the weakest primary family (admitted dev tasks); scripted loci 0.95 after forced losses. Trivial attempts: scripted `none` 0.006, a constant answer 0.17 (at most 0.31). Live arms at calibration: `loci-rule` 0.782, `loci-noread` 0.537, `none` 0.496. Adversary: not run |
| Headroom | the weakest comparison arm (`none` 0.496) is off the floor and the strongest (`loci-rule` 0.782) is below the scripted ceiling (0.97): no anchors among the 10 tasks |
| Discrimination | **calibration-2** (12 tasks: `fetch_return` 5, `inspect_rounds` 4, `scout_follow` 3; drift 0.02; no arm name visible to the model): `loci-rule` 0.627, `loci-noread` 0.442, `none` 0.394; paired `loci-noread` -0.136 [-0.267, -0.005], `none` -0.234 [-0.384, -0.085]; known order holds at the first look; re-ground after the first loss 7 of 12 pairs only in `loci-rule` (McNemar p = 0.016); unsure-read share `loci-rule` 0.17. Calibration-1, below, saw arm names: paired against `loci-rule`, post-loss memory: `loci-noread` -0.247 [-0.381, -0.114] (10 tasks; `fetch_return` -0.160, n 5; `inspect_rounds` -0.334, n 5), `none` -0.277 [-0.459, -0.095] (9 tasks; -0.192 n 5, -0.383 n 4). Known order holds. Re-grounding: `loci-rule` read loci after 43% of losses, the other arms after none (first loss, exact McNemar p = 0.062 over 10 pairs). Inert family: `target_side`. Only large differences are resolved (Reliability) |
| Reliability | SD of the paired task difference at calibration-2: 0.21 (`loci-noread`) and 0.24 (`none`), over 12 tasks of three templates; at calibration-1 0.19 (`loci-noread`) and 0.24 (`none`); the plan assumed 0.28. At 80% power: about 0.17-0.22 at 12 pairs, about 0.12-0.15 at 24, about 0.15-0.19 at today's 16 (scaled, not measured). One attempt per (task, arm), so run-to-run noise is inside the SD and was not separated; the estimate rests on 9-10 tasks of two templates |
| Coverage | 40 dev candidates, 20 admitted: `fetch_return` 9, `inspect_rounds` 8, `scout_follow` 3, `trail_patrol` 0; held-out 11 of 20. `trail_patrol` fails "unearned by inaction": a constant answer scores about half its questions, because its loop holds the same things and its path is about steps x stride every seed, so it needs more per-seed variety. `scout_follow` fails "solvable" (7 of 10): neither scripted reference counts the people (0.0-0.5). Calibration covered `fetch_return` (5 tasks) and `inspect_rounds` (5); the two `scout_follow` tasks were not run (7 runs skipped by a budget bug, fixed). Synthetic, simulated only; tasks cluster in templates, reported per template |
| Integrity | enforced and tested: no truth, scene or run name in a packet, report result or error (`test_field_dryrun`, `test_field_mcp`); loci's tool text is stripped of the place's path; hook command lines carry no arm, task or seed name (the run folder travels in `LOCI_FIELD_RUN`; the smoke found the leak, `test_field_driver`), but the `/compact` echo shows every arm alike the venv python and `loci_bench.field_hook` (the checkout's path, equal across arms); the agent gets MCP tools only (`--tools ""`); quick's losses are announced to every arm in the same words (`PAUSE_TEXT`). Names are kept out of every path the agent sees once the runner's neutral run folders land (the run folder is then named by a neutral id, not the arm, the comparison or the template). **Confound at calibration:** the calibration-1 sessions DID see their arm name in the transcript path after each compaction (the run folder was named by the arm), so every compaction told the agent which arm it was in; the known-order result stands only if that did not steer the agents, which nothing has measured. By convention, not enforced: run folders are local directories (no OS sandbox keeps a session out of its own run folder beyond the tool list). Scripted admission filters tasks (named: scripted loci, scripted `none`); live calibration filters anchors (named: Haiku `loci-rule`, `loci-noread`, `none`); held-out seeds 11-15 are judged by admission and never tuned on |
| Cost | calibration-2 $13.89 (36 runs, 31.5 min, 12 workers; per run `loci-rule` $0.459 and 365 s median, `loci-noread` $0.384, `none` $0.315); validation before it $10.76: smoke $0.19, calibration-1 $10.57 (29 runs, 18 min, 12 workers); admission free (8.5 min). A run costs $0.31-0.45 and about 6 min (median 356 s, at most 491 s). One variant in `quick`: about $9 and 15 min, both arms fresh (the baseline is played again in every run; the cached-baseline loop, about $5 a variant, was dropped because it hid how few tasks decided; derived from the per-run costs, not measured). `full`: about $150-180 (estimated) |
| Yield | 40 dev candidates, 20 admitted, 20 rejected: `solvable` 10 (`scout_follow` 7, `inspect_rounds` 2, `fetch_return` 1), `unearned by inaction` 11 (`trail_patrol` 10, `fetch_return` 1; one task fails both), `discriminates` 0. Anchors at calibration 0; failed runs 0; skipped by the budget bug 7 |

Verdict: at `quick`'s scale, on `fetch_return` and `inspect_rounds` with Haiku and text perception, the known order holds and
differences of about 0.25 are resolved, so the benchmark measures memory use. It does not yet support claims about
`scout_follow` or `trail_patrol`, differences under about 0.15, other models, image perception or recorded homes: nothing has
measured them. The review items marked pending are open.

## Stages

| Stage | Status |
| --- | --- |
| Draft | current |
| Development suite | not reached: needs every template admitted (`trail_patrol` has none), `scout_follow` calibrated, the review completed |
| Evaluation suite | not reached: needs held-out tasks, one predeclared measurement, no unresolved validity defect |
