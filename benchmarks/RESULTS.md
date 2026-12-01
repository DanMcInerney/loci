# Synthetic-observation inference baseline on real datasets — 26 September 2026

These 30 replays exercise the store and query interfaces with synthetic observations generated from dataset
annotations and seeded noise. No LLM or neural processing tool ran. Real images and metadata do not make simulated
perception a raw-sensor processing accuracy baseline. Actual processing-tool measurements require executed tools,
their versions and raw inputs. Current agent + tools + loci product comparison remains unverified.

The free grades diagnose inference under this feed. A `passed` result is not product readiness; a quality failure
does not block a budgeted agent evaluation. The agent must be tested interpreting raw evidence, using fallible tools,
and correcting provisional claims and identity against an appropriate same-agent baseline. Useful quality,
calibration and correction over time determine that comparison, without requiring a perfect map.

The original independent review requested six structural repairs; one repair pass addressed all six and their
reproductions pass. There was no second review. Delivered
units pass (1,365 passed/11 existing xfails in 137.28 s); rendered validation returned 239 passed/seven existing
xfails/three hard failures in 438.69 s across 249 tests. These measurements do not establish product readiness.
Repaired and reviewed measurements are recorded separately below.
[FINDINGS.md](../../FINDINGS.md) records later repairs and checks.

## Repaired candidate comparison

Thirty fresh runs completed: **16 passed, 14 failed, zero execution errors/blocked/cached runs, $0**. All 97
production Python hashes stayed unchanged from 17:09:28 to 17:13:29 UTC. All input fingerprints and question
grades exactly match the checkpoint and reviewed state. Gate outcomes are unchanged: budget 30/30, questions
16/30, honesty 22/30. The scenario pass counts remain EuRoC floor 6/6, ceiling 8/12, ARKit floor 2/2, room map
0/6 and same-time map 0/4.

Changes against the reviewed state:

| Scenario, seed 1 | Metric | Reviewed | Repaired | Comparison |
| --- | --- | ---: | ---: | --- |
| Same-time, 100 frames | Median position error (m) | 0.099144 | 0.086199 | Same 25 native object IDs |
| Same-time, 100 frames | Pooled interval holds | 43/50 | 44/50 | Recovers checkpoint hold; 0.88 remains below 0.90 |
| Same-time, 100 frames | Identity flagged/checked; unknown | 54/553; 21 | 46/550; 25 | Different pair populations |
| Same-time, 100 frames | Label ECE | 0.120897 | 0.123394 | Descriptive calibration error worsens |
| Same-time, 10 frames | Recall | 16/21 | 17/21 | Same 21 relevant native object IDs; 0.809524 |
| Same-time, 10 frames | Position population | 16 | 17 | Error comparison unavailable |
| Same-time, 10 frames | Pooled interval holds | 30/32 | 32/34 | Different populations |
| Same-time, 10 frames | Identity flagged/checked | 5/81 | 3/76 | Different pair populations |
| Room map, 10 frames | Identity flagged/checked | 4/78 | 2/76 | Different pair populations |
| Room map, 10 frames | Label ECE | 0.117892 | 0.135049 | Descriptive calibration error worsens |

The added same-time 10-frame position is native object `Ws3BejyT3AUcE1Yd`. All recall populations match; this is
the only changed position population. All question errors, question interval holds and outcomes are unchanged. Across-image
comparisons remain unavailable. Exact per-object query snapshots, match assignments and individual interval-hold
lists are not retained by the runner; no claim about their causal contribution is made.

Evidence: `e2e/results/correctness-2/bench-arkit-repaired/repaired-comparison.json`, the three
`bench-*-repaired/results.json` files, and `bench-floor-repaired/source-check.json` under the same root.

## Reviewed candidate comparison

Thirty fresh reviewed-candidate replays completed: **16 passed, 14 failed, zero execution errors/blocked/cached
runs, $0**. All input fingerprints and corresponding position/recall populations exactly match checkpoint
`717c137` and the intermediate candidate. All 96 production Python hashes stayed unchanged from 16:21:25 to
16:25:38 UTC. Gate outcomes match the checkpoint table below: EuRoC floor 6/6, ceiling 8/12,
ARKit floor 2/2, room map 0/6 and same-time map 0/4. All 18 EuRoC grades are identical.

ARKit's 100-frame median position errors recover the intermediate regressions on the same matched objects:

| Scenario | Seed | Matched objects | Checkpoint error (m) | Intermediate error (m) | Stabilized error (m) |
| --- | ---: | ---: | ---: | ---: | ---: |
| Room map | 1 | 24 | 0.098922 | 0.156834 | 0.098922 |
| Room map | 2 | 23 | 0.143667 | 0.225302 | 0.138499 |
| Same-time map | 1 | 25 | 0.099144 | 0.126539 | 0.099144 |
| Same-time map | 2 | 24 | 0.082407 | 0.177414 | 0.082407 |

Only two runs have any grade differences from the checkpoint: room-map 100 seed 2 improves slightly in median
position/distance error; same-time 100 seed 1 loses one interval hold, **44/50 (0.88) → 43/50 (0.86)**. Seed 2
same-time coverage stays 43/48; both remain below 0.90. Coverage pools position-radius and size-vector-interval
holds. Comparisons across image counts remain unavailable because those populations differ, are empty or lack
support. They establish no monotonic improvement conclusion.

Evidence: `e2e/results/correctness-2/bench-floor-final`, `bench-ceiling-final`, `bench-arkit-final`, and
`bench-arkit-final/final-comparison.json` under the same root. The earlier intermediate batch also completed
16 pass/14 fail at $0; its same-population regressions remain recorded in `bench-arkit/baseline-comparison.json`.

## Inputs and truth

EuRoC uses V1_01_easy: 2,912 cam0 frames, of which 2,871 have evaluator camera truth within the supported 10 ms
matching window. Body truth is transformed through the sensor calibration; unsupported endpoints are omitted
before sampling. The pixels-only floor supplies no metric anchors. The ceiling supplies the calibrated rig,
raw IMU and stereo evidence, and relative commands simulated with 2 cm translation noise. Raw unrectified stereo
is not treated as a metric depth map. The dataset supplies no surface truth for the stereo geometry question.

ARKitScenes uses scene 42446103, Validation split. The official annotation contains 30 objects, including two sofas,
three chairs and two tables. There are 1,268 frames with supported pose, low-resolution depth and intrinsics out of
7,653 RGB frames. Visibility follows Apple's executable rule: more than 20 measured depth points inside an object
box. It can suffer depth dropout and overlapping-box errors; it is not separate semantic visibility annotation.

| Official asset | Bytes | SHA-256 |
| --- | ---: | --- |
| [Annotation](https://docs-assets.developer.apple.com/ml-research/datasets/arkitscenes/v1/raw/Validation/42446103/42446103_3dod_annotation.json) | 33,539 | `DA561B8BCAA095D64609374CC1162EA7B609121957158827FCC69258991CDA74` |
| [Mesh](https://docs-assets.developer.apple.com/ml-research/datasets/arkitscenes/v1/raw/Validation/42446103/42446103_3dod_mesh.ply) | 70,397,836 | `E704C036E0964B3A974A9864A54A027F9AFE1D1EF580CC7464FB9C7A7BBD8B60` |

The files remain in the external dataset directory. URLs were obtained from Apple's
[downloader](https://raw.githubusercontent.com/apple/ARKitScenes/main/download_data.py); the visibility rule is in
[data_prepare_online.py](https://raw.githubusercontent.com/apple/ARKitScenes/main/threedod/benchmark_scripts/data_prepare_online.py).
The [taxonomy](https://raw.githubusercontent.com/apple/ARKitScenes/main/threedod/benchmark_scripts/utils/taxonomy.py)
does not label fire extinguishers, so that absence question is blocked. Dataset use remains subject to Apple's
[license](https://raw.githubusercontent.com/apple/ARKitScenes/main/LICENSE).

## Gates and interpretation

Question wording and tolerances are fixed in the scenario TOMLs before execution. Grades inspect both the stored
map and its answers. A missing metric prerequisite can justify unknown at the floor; an unknown where retained
evidence should suffice fails. The mesh world-axis room-extent question currently fails because `space()` does not
return that quantity. Identity and measured-interval failures remain failures.

Across-run aggregate metrics are compared only when their per-seed evaluation population IDs match. Adding frames
can introduce previously unseen objects or different timestamps: those populations are reported separately, and
their aggregate comparison is unavailable. An unavailable comparison does not prove monotonic improvement.

## Reproduction

```sh
uv run --extra eval python -m loci.eval.run e2e/bench/configs/free-floor.toml --jobs 2 --out e2e/results/correctness-2/bench-floor-repaired
uv run --extra eval python -m loci.eval.run e2e/bench/configs/free-euroc-ceiling.toml --jobs 2 --out e2e/results/correctness-2/bench-ceiling-repaired
uv run --extra eval python -m loci.eval.run e2e/bench/configs/free-arkit-floor.toml e2e/bench/configs/free-arkit-map.toml e2e/bench/configs/free-arkit-same-time.toml --jobs 2 --out e2e/results/correctness-2/bench-arkit-repaired
```

Each output contains `results.json`, a summary, and per-attempt stores, transcripts, answers and grades. Add
`--regrade` to grade a saved store without a harness. Active plugin implementations without reproducible identity
disable resume/regrade; unsupported auto reconstruction is blocked rather than silently skipped. Paid execution
requires `--allow-paid` and a positive explicit budget, with durable accounting across retries. No paid comparison
is reported here.

## Historical checkpoint `717c137`: first review and repair pass

All 30 runs completed with zero execution errors and **$0** cost: **16 passed, 14 failed**.

| Matrix | Passed / completed | Remaining failures |
| --- | --- | --- |
| EuRoC pixels-only floor | 6/6 | None; unavailable metric answers are expected |
| EuRoC calibrated command ceiling | 8/12 | All four 100-frame cases miss one or more revisit, endpoint, hover-duration or middle-position questions; interval coverage remains 1.0 |
| ARKit one-photo floor | 2/2 | None |
| ARKit room map | 0/6 | Room extent unavailable through the public query; identity failures at 10/100 frames; some size/distance/count answers fail |
| ARKit same-time map | 0/4 | Room extent and identity; 100-frame pooled store interval coverage 0.880/0.896 falls below the 0.90 gate |

ARKit room-map 100-frame pooled store interval coverage is 0.918/1.0, recall 1.0/0.92, median position error 0.099/0.144 m
at seeds 1/2. These are within-run descriptions, not a claim of improvement across changing populations. All
budget gates pass. Neither the failed oracle gates nor unavailable comparisons were changed into successes.

The position-error values above are unchanged. Earlier prose called them means; `loci.eval.object_grading.grade`
computes medians with `np.median`. Pooled interval coverage and its denominators are separate metrics.

The six EuRoC floor stores also regraded successfully without a harness, with `regrade_dollars=0`. Full and
full-decent presets expanded to 168 configurations with zero dataset-readability failures; this dry run checks
readability, not truth availability, model compatibility or scenario acceptance. Local detailed reports are under
`e2e/results/bench-floor`, `bench-ceiling` and `bench-arkit`; the dry run is `e2e/results/bench-full-dry-run.json`.
