# Delivered repairs for realistic usage

The original independent review is [REALISTIC-CODE-REVIEW.md](REALISTIC-CODE-REVIEW.md). Its six findings and
candidate results remain unchanged. The implementation below is the single subsequent repair pass; its checks
are validation, not a second independent review. The scenario matrix and complete experiment results are in
[REALISTIC-SCENARIOS.md](e2e/bench/REALISTIC-SCENARIOS.md) and
[REALISTIC-RESULTS.md](e2e/bench/REALISTIC-RESULTS.md).

## Repairs

| Finding | Delivered change | Evidence |
| --- | --- | --- |
| R1: paths accumulate camera baselines | `path_points.py` owns the retained body point for rows, legs, endpoints, ground distance, stays and calibrated sampling. Joint errors remain shared. Mounted/registered length intervals use a triangle-inequality bound; camera measurements still measure cameras | 11 new path tests; unchanged stationary review store now reports zero travel. Actual v2 travel changes from 9.419 m to 1.666 m, with [0, 9.194] containing exact sample-matched body truth 0.62246 m |
| R2: confident join across different actors | The stationary movable-object branch rejects support contradicted by recent explicit positions or the return boundary across a missing capture. Appearance and explicit identity keep their owners | Both original actual scenes pass all 9 checks on unchanged records, including the 59-observation v2 population |
| R3: obsolete motion suppresses a later stop | The latest time-separated explicit positions supply the current stationary witness. Earlier movement does not permanently veto a later observed stop; dynamic-kind return/vacancy rules remain intact | Stopped/always-still controls and established car-return tests pass |
| R4: repeated historical scans | Explicit positions, stream indices and track frontiers are disposable summaries reused by scalar and batch consumers | Unchanged 5,708-sighting cold resolve: 8.604 s, versus 76.989 s in review; unchanged 40-second timing gate passes |
| R5: stale operations cross session boundaries | Immutable admission generation/segment/model plus one execution gate fence writes, actions and deliveries. Transitions drain in-flight effects and reject stale queued effects before execution | Deterministic store-lock, RobotPort, delayed-wait and reused-segment tests; attribution stays with the admitted model |
| R6: valid gauge origin rejected | Zero radius is valid at the relative origin and its same-body, same-navigation, exact-acquisition counterpart. Independent positions still need positive finite uncertainty | Unchanged v2 mechanism oracle passes; missing/negative/nonfinite uncertainty and independent zero-radius controls fail |

Three lightweight fixtures also regain their established contracts through defaults for absent new registration
fields; their original assertions are unchanged. The house's new chair/area regressions and rooms' new appearance-order
regression are removed. No rendered truth, threshold or known-failure expectation was changed.

## Architectural boundaries

The record remains original evidence plus the append-only SQLite ledger. No belief, simulator truth or cached
frontier is written back as evidence. Body ownership belongs to capture claims; reusable mount calibration owns
geometry. Registration and path points each have one owner for shared errors. Better model judgments remain
new attributed claims over the same evidence.

Botyard physics, nervelet scheduling, sensor conversion, mission checks and model harnesses are optional evaluation
leaves. External action/report receipts remain distinct from a committed memory claim. Model changes and session
resumption do not change which actor owns an already admitted effect.

The identity repair requires independent explicit object-position claims. Depth-derived surface proxies and
identity-conditioned triangulation cannot supply its witness. It does not settle indistinguishable actors returning
to compatible locations. Path intervals are conservative and can be wide; the actual best estimate remains noisy.
Passing a constructed interval check is not measured sensor calibration. Unsupported registration uncertainty
keeps separate islands rather than silently producing exact geometry.

## Delivered validation

- Full ordinary units: **1,955 passed, 10 skipped, 11 expected failures**, 123.81 s. All skips concern optional
  botyard/nervelet integration and are exercised separately with the actual installed runtime.
- Whole-tree Ruff: **passed**.
- Actual botyard/nervelet matrix: **28/28 cases passed** (fourteen scenarios, two seeds), **186 physical,
  60 mechanism and 138 scene checks passed**; 1,368 photos, 672 deliveries, zero model calls, 229.519 s.
  Scene checks apply to eight scenarios; the other six retain `not_run` for scene grading.
- Optional actual-runtime units: **31 passed, no skips**, 23.29 s.
- Original photo replays: **26 completed, zero execution errors**. Gate counts remain **8/8 floors, 0/6 ARKit
  mapping, 8/12 EuRoC command diagnostics**; every per-run outcome matches the candidate.
- Actual-runtime e2e: **15 passed, no skips**, 84.23 s, including the real-time world/client lifecycle.
- Complete rendered e2e: **240 passed, one optional module skipped, seven expected failures, three hard
  failures**, 392.04 s. All 249 baseline test outcomes are unchanged; the new actual-photo protocol passes.
  The optional module is covered by the separate actual-runtime e2e command above.

The remaining rendered hard failures are rooms seed-3 direction and seed-1 lookalike departure at rungs 2 and 3.
The full suite is not wholly green. No acceptance threshold or known-failure list was changed. Results and the
per-test comparison are `e2e/results/realistic-v1/verification/rendered-delivered.xml` and
`rendered-delivered-comparison.json`. All 327 Python/TOML files match `delivered-source-manifest.json` after testing.

Repair evidence is retained under `e2e/results/realistic-v1/`: `identity-diagnosis/REPAIR-REPORT.md`,
`shared-nav-diagnosis/path-repair-v2-final.json`, `shared-nav-diagnosis/review-stationary-repaired.json` and
`repair-checks/r6-origin-gate.json`. The independent reproductions remain in `independent-review/`.

## Remaining acceptance gaps

The original real-photo mapping diagnostics still have quality failures. Native stereo/IMU input without an
executed reconstruction producer does not yield a trajectory. Scene oracles use evaluator observations in their
own stores, and memory protocols use declared synthetic judgments; neither establishes model perception or
autonomous mission completion. Aerial/crop simulations are surrogates, not flight dynamics or long-duration hardware
validation. External delivery guarantees still require receiver-side evidence.

Live photo/model transmission is pending explicit approval after automatic review rejected the launch. The
interrupted EuRoC attempt and its unknown cost remain recorded separately; no completed live success is claimed.
