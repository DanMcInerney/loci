# Realistic mission evaluation — 27 September 2026

This report distinguishes completed experiments from incomplete acceptance. The scenario contracts are in
[REALISTIC-SCENARIOS.md](REALISTIC-SCENARIOS.md). Original failures are retained; a corrected fixture or a changed
grader does not rewrite its earlier result. No completed live model trial is claimed for this expansion yet.

## Original benchmark photos first

| Run | Completed | Outcome | What ran |
| --- | ---: | --- | --- |
| ARKit/EuRoC floors | 8/8 | Floor gates pass | Local inference diagnostics on retained benchmark inputs |
| ARKit metric mapping | 6/6 | 0/6 frozen gates pass | Synthetic semantic observations with native poses |
| EuRoC command diagnostics | 12/12 | 8/12 frozen gates pass | Seeded truth-derived commands, explicitly a diagnostic |
| ARKit fixed-prefix memory protocol | 3/3 | 30/30 protocol checks; 1/3 overall | Same 20 original photos; hand-authored interpretations and simulated session identities |
| EuRoC native stereo/IMU | 1/1 | All three trajectory questions fail | 20 native stereo pairs, 29,120 IMU readings; no reconstruction processor or model |

ARKit protocol tests retain bytes, append corrections, preserve historical answers and recover descriptions.
The raw floor correctly withholds metres. Both metadata cases lack target geometry and fail the distance gate.
These checks do not establish actual model reasoning, native session resumption or improvement from a stronger model.
The original metric matrix cannot establish monotonic improvement: its evaluated object/path populations differ.
The same 26 floor/metric replays were repeated after the core repairs: all completed with zero execution errors;
the original gate counts remain 8/8 floors, 0/6 ARKit mapping and 8/12 EuRoC command diagnostics. The CLI exits 1
for quality failures and unavailable aggregate comparisons. Results are retained in
`../results/realistic-v1/photo-replay-candidate/RESULTS.md`. The delivered source was replayed again into
`../results/realistic-v1/photo-replay-delivered/RESULTS.md`: 26 completed, zero errors, and identical per-run gate
outcomes. These are diagnostic results; the six ARKit mapping and four EuRoC failures remain failures.

Saved records:

- `../results/realistic-v1/photo-oracles/`
- `../results/realistic-v1/photo-metric-initial/RESULTS.md`
- `../results/realistic-v1/photo-protocol/results.json`
- `../results/realistic-v1/euroc-native-oracle/results.json`

The first native EuRoC result exposed a grading defect: its one placed origin reported zero position error
and full coverage by coordinate convention. The corrected rerun at
`../results/realistic-v1/euroc-native-oracle-gauge-fixed/` excludes the origin from reconstruction accuracy:
retained 20, placed 1, evaluated 0, error null and coverage unavailable. The original remains available.

## Real botyard and nervelet execution

All fourteen physical cases ran using actual MuJoCo rendering and RobotPort commands. The original suite passed
85 physical checks, but a visibility audit found the plant centre hidden behind another prop. Six added readiness
checks fail across five original cases. Moving the plant into view, while retaining all original checks, gives
91/91 physical checks, 1,338 captured PNGs and 672 command receipts across fourteen 12.004-second simulations.
This is compressed simulated time, not an eight-hour hardware trial.

The slip case measures 0.199 m actual movement from 0.363 m nominal commanded travel; camera servicing changes
height by 0.0803 m. A separate real-time run verifies that physics continues during client waiting, command leases
expire, and two clients reconnect to one persistent nervelet loop and loci place.

Physical results are separate from memory mechanism tests, evaluator-derived scene-observation ceilings and live
agent grades. Exact scene positions/identity are confined to a separate oracle store. The shared live scene grader
reads an agent store without writing oracle claims into it. Model-free oracle success cannot establish perception
accuracy or autonomous mission completion.

- [Original physical results](runs/botyard-physical-original/results.json)
- [Original readiness failures](runs/botyard-physical-original/readiness-recheck.json)
- [Corrected physical results](runs/botyard-physical-candidate/results.json)
- [Runtime provenance](runs/botyard-physical-original/runtime.json)
- [Real-time lifecycle](runs/botyard-realtime-lifecycle/lifecycle.json)

The local runtime uses botyard's CPython 3.13.9 with already installed botyard and loci site-packages. Botyard's
environment alone lacks SciPy; no dependencies were downloaded and neither sibling repository was changed.
Optional botyard/nervelet tests skip in an environment that does not have those packages; their separate executed
results must therefore be reported alongside the ordinary e2e command.

Sensor claims retain their assumptions: simulation seconds use a fixed comparison epoch, navigation transport
assumes a level body and constant velocity between readings, and direct poses propagate translation error only.
Native heading uncertainty remains in retained metadata; it is not a claim of complete navigation covariance
support or measured hardware accuracy. Surrogate reporting and crop cases do not simulate aerial dynamics,
eight-hour reliability or biology.

## Candidate before independent review

The complete v2 matrix retains 684 photos and 336 nervelet deliveries. All fourteen runs execute successfully
and pass 93 physical checks; twelve pass their applicable memory gates. Scene-oracle grades use evaluator
observations in a separate place. Mechanism grades supply explicit synthetic claims and receiver assumptions.
Every live-agent grade is `not_run`.

| Case | Mechanism oracle | Scene oracle |
| --- | --- | --- |
| Cheap camera | pass | pass |
| Calibrated mapping | fail: origin-radius assertion | pass |
| Changed room | pass | pass |
| Lookalike following | pass | fail: crate/decoy join |
| Area-entry watch | pass | pass |
| Aerial reporting surrogate | pass | not run |
| Repeated inventory | pass | pass |
| Wildlife/crop surrogate | pass | pass |
| Multiple robots | pass, including actual retained shared covariance | not run |
| Calibration change | pass | not run |
| Crash/recovery | pass | not run |
| Reinterpretation | pass | not run |
| Wrong requested label | pass | not run |
| Old-map route | pass | pass |

The new lookalike run has 59 visible observations, compared with 125 in the earlier preserved scene reproduction;
passing that earlier reproduction did not establish success at this lower delivery cadence. Path inspection also
found 5.52 m of fictitious travel from 24 simultaneous camera-baseline legs. These failures remain in
[the v2 matrix](runs/botyard-nervelet-candidate-v2/summary.json).

Candidate verification before review: full units 1,918 pass/9 skip/11 xfail/6 fail; complete rendered e2e
239 pass/1 skip/6 xfail/5 fail; actual optional integration 13 pass/2 fail/no skips; Ruff passes. Unit failures
include registration fixture interfaces and dynamic-car identity regressions. Rendered failures include newly
changed house/furniture behavior and a confirmed identity-check slowdown, alongside earlier unresolved cases.
These are preserved results, not a claim that the candidate is ready.

## Delivered implementation after review repairs

The single repair pass is recorded in [REALISTIC-REPAIRS.md](../../REALISTIC-REPAIRS.md); the
[original independent review](../../REALISTIC-CODE-REVIEW.md) remains unchanged. Final execution uses both seeds
for every one of the fourteen scenarios, with two sessions, at most twelve observations and twenty-four actions
per session, and twelve simulated seconds per run.

| Delivered actual-runtime result | Count |
| --- | ---: |
| Executed cases / successful physical and memory gates | 28 / 28 |
| Physical checks | 186 / 186 |
| Memory mechanism checks | 60 / 60 |
| Separate scene-oracle checks | 138 / 138 |
| Scene-oracle runs | 16 (eight cases, two seeds) |
| Retained photos / nervelet deliveries | 1,368 / 672 |
| Model calls / execution errors | 0 / 0 |
| Matrix wall time | 229.519 s |

Every scenario's mechanism gate passes at both seeds. Scene checks additionally cover cheap-camera mapping,
calibrated mapping, changed-room revisits, lookalike following, area-entry watch, inventory, wildlife/crop and
old-map routing. The remaining six cases exercise memory mechanisms and physics; their scene oracle is `not_run`.
All 28 live product statuses remain `agent_not_evaluated`. Actual-runtime unit checks pass **31/31 with no skips**
in 23.29 s, covering the optional tests skipped in the ordinary environment. The full actual-runtime e2e test
command passes **15/15 with no skips** in 84.23 s, including real-time world execution and client reconnection.

Artifacts: [summary](runs/botyard-nervelet-delivered/summary.json),
[per-seed verification](runs/botyard-nervelet-delivered/verification.json) and the corresponding
[actual units](runs/botyard-nervelet-delivered-units.xml) /
[actual e2e](runs/botyard-nervelet-delivered-e2e.xml) verification records. All original candidate and failure artifacts remain.

One body point now owns path rows, travel, endpoints, ground distance, stays and uncertainty sampling. On the
unchanged calibrated record, total travel is **1.666 m**, with interval **[0, 9.194]**, against **0.62246 m** of
held-out body travel matched to the delivered acquisition times. The previous result was 9.419 m and excluded
the truth. The repaired best estimate is still noisy and its interval is wide. The stationary stereo reproduction
now reports zero travel; camera-to-camera measurements retain their actual baseline.

Recent explicit object positions and cached capture boundaries replace the expensive whole-prefix identity rule.
Both original lookalike records pass all nine scene checks without changing their bytes or populations. Established
stopping/return/vacancy behavior is restored. The unchanged large-scene cold resolve falls from 76.989 s to 8.604 s.
Session admission now retains its generation and model, rejecting queued stale effects and draining in-flight
effects before transitions. The gauge-origin gate accepts correct shared-error cancellation while still rejecting
independent positions with absent or invalid uncertainty.

Run these commands in the historical loci checkout with `BOTYARD_ROOT` set to the simulator checkout. Choose a fresh output directory.

```powershell
$env:PYTHONPATH = "src;$env:BOTYARD_ROOT/.venv/Lib/site-packages;.venv/Lib/site-packages"
& "$env:BOTYARD_ROOT/.venv/Scripts/python.exe" -B -m loci.eval.mission_run --mode oracle --seeds 1 2 --segments 2 --duration 12 --max-observations 12 --max-actions 24 --max-seconds 120 --output <new-directory>
& "$env:BOTYARD_ROOT/.venv/Scripts/python.exe" -B -m pytest -q -n 0 tests/eval/test_mission_authority.py tests/eval/test_mission_loop.py tests/eval/test_mission_sim.py
& "$env:BOTYARD_ROOT/.venv/Scripts/python.exe" -B -m pytest -q -n 0 e2e/test_missions.py
```

The ordinary delivered commands are `uv run --no-sync pytest -q -n 4`, `uv run --no-sync ruff check src tests e2e`
and `uv run --extra e2e --extra dev pytest e2e -q`, with XML output paths recorded in the verification directory.
The 327 Python/TOML source files used by these runs are hashed in
`../results/realistic-v1/verification/delivered-source-manifest.json`.

| Complete delivered check | Result |
| --- | --- |
| Ordinary units | 1,955 passed, 10 optional-runtime skips, 11 expected failures; 123.81 s |
| Optional actual-runtime units | 31 passed, no skips; 23.29 s |
| Actual-runtime e2e | 15 passed, no skips; 84.23 s |
| Full rendered e2e, including actual-photo protocol | 240 passed, one optional module skip, seven expected failures, three hard failures; 392.04 s |
| Ruff | Pass |

The rendered suite is **not wholly green**: rooms seed-3 direction and seed-1 lookalike departure at rungs 2 and 3
still fail. Every one of the 249 original baseline test outcomes matches; the two added outcomes are the passing
actual-photo protocol and the optional mission-module skip, whose fifteen tests pass in the separate runtime.
The new house, appearance-order and timing regressions found during review are repaired. Truth, tolerances and
known-failure lists remain unchanged. See `../results/realistic-v1/verification/rendered-delivered-comparison.json`.

## Findings and implementation boundaries

- Retained sensor text was inaccessible through the restricted agent interface. The ordinary evidence view now
  pages original UTF-8 text/JSON through the same Python, CLI and MCP contract as other views.
- EuRoC grading treated calibrated stereo as unobservable and mixed IMU text with photo instructions. Availability,
  actual reconstruction, typed input access and explicit sensor error assumptions are now separate.
- Old still-location absence checks continued past a contiguous moving episode. The corrected boundary retains
  historical vacancy but no longer presents it as the moving object's current absence.
- Multiple mounted bodies can collapse under the old single-robot assumption. Explicit ownership and conservative
  trajectory boundaries use `taken_by.body`, including uncalibrated cameras. Shared navigation covariance is a
  retained registration source; unsupported uncertainty keeps islands separate.
- Unknown moving objects received stationary-place identity support after missing observations. Removing that
  contradicted support fixes the demonstrated false joins in both unchanged actual lookalike populations: each
  passes all nine scene checks. The final rule uses recent independent explicit positions, allows a later stop,
  and excludes depth-derived surface proxies. No original photos, truth or tolerance changed.
- A real six-second nervelet wait exceeded the HTTP client's default five-second read timeout. The proxy now uses
  an explicit 60-second read timeout; actions are not retried. Fifteen focused boundary tests pass.
- Clipped/occluded sofa boxes still create overconfident centres and false absence in the rendered rooms seed 3.
  The two rendered seed-1 lookalike cases also remain failures; no movement threshold or truth was changed to pass them.

External delivery and physical actions require receiver semantics. Retaining a report ID or claim receipt does not
by itself provide exactly-once delivery or execution. Tests must state receiver deduplication assumptions and retain
unknown effects when acknowledgments are lost.

## Live status

Automatic approval review rejected the ARKit live launch because images/metadata would go to an external model
and consume account usage without sufficiently explicit approval. The concurrently started EuRoC attempt was
stopped; its partial transcript/result remains in `../results/realistic-v1/euroc-initial/`, with an interruption note.
Its cost is unknown. The pending authorization covers two prepared photo trials: 20 ARKit photos, and 20 EuRoC
stereo pairs plus IMU across four sessions, sent to OpenAI through the configured Codex account with a twenty-minute
emergency limit per trial. It does not cover the expanded live robot matrix. No completed live outcome is inferred
from protocol or oracle tests.
