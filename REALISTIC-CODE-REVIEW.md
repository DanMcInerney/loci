# Independent review of the frozen realistic candidate

Original verdict: **request changes**. Reviewed 2026-09-27. No repairs were made by this reviewer. The 324 files in `e2e/results/realistic-v1/verification/review-source-manifest.json` matched their frozen hashes during review. This report records the original candidate judgment; subsequent repairs should be recorded separately.

The integration leaves and retained evidence provide useful, inspectable experiments. The candidate is not ready: path summaries mix body and camera geometry, identity both joins different actors and suppresses established stationary support, session transitions do not fence effects, and a new identity rule breaks the existing timing bound. The calibrated-mapping mechanism gate also rejects a valid gauge origin.

## Findings

### R1 — P1, high confidence: body path summaries still accumulate camera travel

Location: `src/loci/path.py:230-246`, especially the camera difference at `:302`; the fallback at `:264-273` and `calibration_math.path_samples` also operate on camera points.

The new path rows report body positions, but `_legs` iterates consecutive photos and measures the cameras. A stereo baseline therefore becomes body travel, including between two simultaneous captures. Best estimates and uncertainty samples do not describe the same quantity as the reported rows. This affects total distance, average speed and the resulting intervals. The other path consumers must use the same body-relative owner rather than retaining camera differences in endpoint, ground-distance or stay calculations.

Independent reproduction: a stationary body with two cameras 0.23 m apart, observed at t=0 and t=1, has four `at_m: [0,0,0]` rows yet reports `total_m: 0.46`, `average_mps: 0.46` and interval `[0.46,0.684]`, excluding the true zero. The actual calibrated-mapping v2 artifact reports 9.419 m; its 24 simultaneous stereo legs alone contribute 5.52 m. This decomposition is not a claim that subtracting those legs yields ground-truth travel.

Evidence: `independent-review/reproduce.py`, `reproduce.json` (`stationary_rig`, `actual_calibrated`). All review evidence paths below are relative to `e2e/results/realistic-v1/`.

Required correction: use one body location and joint uncertainty representation throughout path consumers. Dropping only zero-duration legs does not address asynchronous camera switching or rotation of an offset camera.

### R2 — P1, high confidence: the new gap rule still permits a confident cross-actor join

Location: `src/loci/identity_gaps.py:35-50`, as consumed by `likelihood.py` and `scores.py`.

Removing geometric identity support is conditional on a prior displacement passing the stationary-witness test. Failure to prove that displacement is treated as permission to keep geometric identity support despite an intervening observation gap. This leaves the intended conservative-identity acceptance unmet. This finding is a remaining demonstrated failure, not a claim that the candidate introduced every part of the prior joining behavior.

Independent reproduction uses a separate copy of the v2 `lookalike-follow-seed1/runtime/scene-oracle/place`, matching retained regions back to evaluator actors only for grading. Entity `crate-3a0d` contains the decoy at t=0.252–2.752 and the different crate at t=10.5–11.5. The crossing link has probability **0.9999899502201417**. The decoy's last observed displacement is about 0.0978 m; it does not trigger the existing covariance separation test, so the missing observations fail to suppress the strong join. No appearance evidence establishes this identity.

Evidence: `independent-review/reproduce_additional.py`, `reproduce_additional.json` (`actual_mixed`) and copied `lookalike-place`. The v2 scene oracle independently reports the same failed scenario.

Required correction: distinguish absence of evidence of motion from positive identity support across a capture gap. Do not fix this by tuning the covariance threshold or evaluator tolerance to this population.

### R3 — P2, high confidence: old displacement permanently overrides a later stationary witness

Location: `src/loci/identity_gaps.py:39-50`.

The witness is selected from the entire retained prefix by minimum relative covariance. It is not limited to the later stationary interval. With equal precision, an old observation remains the witness after several consistent observations at a new location, so a single later missed capture suppresses a join that the otherwise identical stationary control accepts. The rule has no way to restore place support after stopping.

Independent reproduction supplies positions x=0,0.2,0.4,0.4,0.4,0.4 at t=0…5, one capture without a sighting at t=7, then x=0.4 at t=8, with unchanged uncertainties. The last pair is split at p=0.5. An always-stationary control at x=0.4 joins all seven observations at p=1.0. This demonstrates the dependency on obsolete prefix motion; it does not assert identity from evaluator truth. The current full unit run also regresses `test_a_gap_reuses_only_an_observed_still_place[unwatched]` and `[onward]`; `[returned]` loses its expected vacancy provenance.

Evidence: `independent-review/reproduce_additional.json` (`stopped_after_motion`) and `verification/unit-candidate.xml`.

Required correction: establish the applicable stationary support and gap evidence through a shared, explicit identity rule. Preserve the existing returns/vacancy contracts while addressing R2; a blanket ban following any historical displacement is insufficient.

### R4 — P1, high confidence: the per-pair gap scan dominates resolution time

Location: `src/loci/tracking.py:345-346`, with repeated prefix/covariance scans at `identity_gaps.py:39-46` and stream suffix traversal at `:72-79`.

The vectorized candidate scorer now invokes a Python history scan for every candidate pair. The same track and capture boundary are repeatedly examined, and earlier witnesses repeatedly receive covariance calculations. This causes a material regression at the already established rendered population, not a speculative large-input concern.

Independent reproduction of the existing 100-thing/120-photo timing population yielded 5,708 sightings and 1,137 entities. The unchanged-result timing wrapper counted **4,445,374** calls to `interrupted`, consuming **63.41 s** of a **76.99 s** cold resolve. The coordinator's uninstrumented full rendered run took **81.74 s**, failing the existing **40 s** limit. The wrapper only times and returns the original function result.

Evidence: `independent-review/profile_identity.py`, `profile_identity.json`, `profile_identity.log`; `verification/rendered-candidate.xml`.

Required correction: derive reusable per-track/per-stream boundary information or equivalent disposable summaries, with one semantic owner for scalar and batch consumers. Preserve the existing population and threshold.

### R5 — P1, high confidence: session completion does not fence queued writes or commands

Locations: `src/loci/eval/mission_loop.py:278-281` (write admission), `:164-180` (command admission/effect), `:191-210` (transition); the server's `mission_server.py:81-83` check occurs after the robot effect, and memory dispatch at `:95-98` has no equivalent post-admission segment binding.

`ensure_active` checks mutable runtime state before acquiring the store lock. A request admitted by segment 1 can wait, then commit after segment 2 begins; `self.model` is read after that wait. Command checks release the lock before the robot-port effect, so an already admitted drive can execute after the finishing hold. Revoking the old HTTP session does not retract work already admitted in a worker thread.

Independent write reproduction holds `store_lock`, admits an old-model claim, finishes segment 1, starts segment 2 with new-model, then releases the lock. The old judgment is appended with run.model **new-model**, and its event says segment 2. The action reproduction pauses an admitted command at the port boundary: finish returns after `hold`, segment 2 starts, then the old `drive` is accepted. Its event says segment 2 while the new segment's action counter is zero. This uses the real MissionLoop and the test robot port; it is a deterministic adapter concurrency reproduction, not a claim of an observed paid-agent incident.

Evidence: `independent-review/reproduce_additional.json` (`stale_claim`), `reproduce_action_race.py`, `reproduce_action_race.json`; the initial evidence-write variant is in `reproduce.json` (`stale_write`).

Required correction: bind immutable segment/model identity to admitted operations, and serialize, drain or reject stale effects at the transition boundary. An error delivered after the effect has happened cannot enforce this contract.

### R6 — P2, high confidence: calibrated-mapping rejects the correct zero-radius origin

Location: `src/loci/eval/mission_oracle.py:74-76`.

The gate requires strictly positive `within_m` for every placed row, including the first body position relative to itself. Shared uncertainty cancels at that chosen origin, so zero is valid. The actual v2 calibrated-mapping run fails this mechanism gate solely on the first origin row, while the population is present and later rows have nonzero uncertainty. The failure confuses a correct relative gauge convention with missing sensor uncertainty.

Evidence: `independent-review/reproduce.json` (`actual_calibrated.zero_radius`, `gate`) and the original v2 semantic oracle.

Required correction: grade the origin convention explicitly and require propagated uncertainty where independent relative positions warrant it. Do not add fictitious uncertainty or loosen sensor accuracy tolerances to make the gate pass. R1 remains a separate real geometry failure even after this gate is corrected.

## Second pass: shared causes and repair boundaries

R1 and R6 expose inconsistent ownership of the measured quantity and its uncertainty: a body-relative query, camera-based path integrator and absolute-style uncertainty gate do not share a contract. The repair should cover all path consumers and interval sampling, rather than only the observed simultaneous stereo legs.

R2, R3 and R4 arise from the same historical-motion predicate being used as identity policy and recomputed deep inside pair scoring. Defining capture-gap evidence and current stationary support once should allow both conservative decisions and bounded computation. The opposite false-join and over-split examples need to remain separate checks.

R5 is one authority-lifetime defect across memory, robot actions, observation delivery and audit attribution. Rechecking only the mutable `finished_segment` flag misses a finish-and-begin transition. An immutable admission identity and effect boundary are necessary; append-only records make incorrect producer attribution especially costly to repair later.

## Verification and coverage limits

Independently read README, STORE, DESIGN and the requested code/API guidance; reviewed the evidence view and public wiring, all mission leaves, native/photo scenario and grading changes, body/rig/registration/shared-error changes, presence transitions and identity changes, with relevant tests and interactions. No source, test or implementation documentation was changed. All experiment writes are in the reviewer evidence directory; this report is the only other write.

The independent focused run passed **105 tests** in 30.96 s (`independent-review/pytest.log`): evidence view, body scopes, registration sources, identity observation gaps, presence transitions, native photo inputs, real-photo trials, mission loop/protocol grading/uncertainty. Evidence API paging/read-only/history behavior had no additional demonstrated defect in that coverage. No evaluator truth was found entering the live agent tool surface in the reviewed paths. This is not exhaustive proof of API parity or truth isolation.

The coordinator's full candidate results remain acceptance blockers: **6 unit failures** (including three minimal-fixture attribute-access failures involving `registration_limits`/`registrations`, in addition to the identity-return failures); **5 rendered failures**, versus 3 in the supplied baseline. New rendered symptoms include house counts/area and rooms appearance order, plus the timing failure. This review did not independently minimize every downstream rendered symptom. Those failures must be resolved or explicitly accounted for against the unchanged baseline; passing the focused subset does not override them.

The actual botyard+nervelet v2 matrix reports 14/14 execution and physical gates but 12/14 memory gates. Original real-photo diagnostics still report 8/8 floor, 0/6 ARKit mapping, 8/12 EuRoC gates. These are model-free mechanism/scene results, not live-agent success. Live paid/external runs were not authorized and were not performed. Semantic-oracle stimuli and evaluator truth were used only in their separate oracle/grading stores. Live protocol grades that are explicitly unavailable, including external delivery confirmation and some recovery/calibration measurements, remain unverified product outcomes.

No models were called or downloaded, sibling repositories were read-only, and existing result stores were preserved. Reproduction scripts run with the existing botyard Python environment and loci/sibling site-packages on PYTHONPATH; no installation is required. The first mixed-actor inspection encountered a reviewer script attribute error, retained in `reproduce.json`; the corrected independent rematch is in `reproduce_additional.json`. The profile and race scripts are isolated checks, not added product tests or repairs.
