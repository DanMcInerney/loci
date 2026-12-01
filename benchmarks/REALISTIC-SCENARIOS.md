# Realistic mission evaluation

27 September 2026. The earlier rendered suite did not implement the fourteen proposed usage scenarios. This
work adds executable coverage, runs original benchmark images first, then botyard missions through nervelet,
and retains failures before changing the library. This file records the plan before those runs.

## Order and evidence

1. ARKitScenes: fixed 20-photo chronological prefix of the retained room feed, a live Codex Sol high agent,
   original pixels and native metadata. Native pose source accuracy remains unknown; the existing declared
   0.35 m assumption is not measured sensor calibration. Inspect the saved map and retained transcript.
2. EuRoC: 20 original frames with native intrinsics, stereo and IMU, four fresh five-frame agent sessions.
   Evaluator trajectory is withheld. No truth-derived commanded moves or positions enter the native-sensor arm.
3. Simulations: use the installed botyard simulator and nervelet observation/action loop, keeping simulator
   truth out of the agent tools. Freeze mission checks before running; record executed actions and observations.
4. Diagnose failures, add reproductions, implement structural fixes, then run the same checks again without
   changing truth or tolerances. Separate the original result, repair checks and independent code review.

Live runs use the existing configured Codex harness and bounded observation/action counts. Timeouts are emergency
limits; interrupted trials remain incomplete. Token usage and elapsed time are reported; Codex dollar cost is
unknown. Synthetic observation or controller runs are labeled separately from actual agent trials. Run the free
oracle before each new live scenario and retain its quality failures as loci findings.

## Scenario contracts

| Usage | Executable evidence to build | Required behavior / failure to expose |
| --- | --- | --- |
| Cheap camera mapping | ARKit RGB floor and botyard rover with raw actuator input | No fabricated metres; retained relative observations; independent cue needed for scale |
| Calibrated mapping | ARKit native metadata; EuRoC stereo; botyard calibrated sensors | Useful geometry with stated error assumptions, fixed evaluated object/path population |
| Changed room revisit | Botyard object moved between patrols | Historical location retained; current position changes only with evidence |
| Follow through lookalikes | Botyard occlusion and two similar movers | No unsupported identity certainty or target switch; last seen differs from current location |
| Area-entry watch | Botyard region crossings and observation gaps | Observed crossings distinguished from unobserved spans |
| Long aerial reporting | Botyard simulated mission time and replayed delivery interruptions | Durable report IDs and acknowledgments; no duplicate delivery after restart |
| Repeated inventory | Botyard revisits and ARKit repeated views | Reobservations do not multiply physical objects; corrections remain attributable |
| Wildlife/crop revisits | Simulated intermittent observations and appearance changes | Missing observation is not absence; continuity does not depend on exact labels |
| Multiple robots | Separate botyard sensor/frame/clock streams | No fusion of incomparable coordinates or shared errors as independent readings |
| Hardware/calibration change | Simulated slip and mount/calibration changes | Executed input differs from measured travel; unsupported time-varying fits stay unknown |
| Crash/compaction recovery | EuRoC fresh sessions and simulation crash after commit before acknowledgment | Mission/owner recovery; exact retry receipts; no duplicate claims/actions |
| Better reinterpretation | Saved real photos and simulation evidence reread after reset | New judgments append; original bytes, claims and historical answers survive |
| Wrong requested label | Agent mission wording differs from recorded descriptions | Bounded alternatives and raw evidence help recovery; no invented semantic match |
| Route from an old map | Botyard route with new obstruction | Saved object points do not establish current free space or collision clearance |

The suite must record the actual implementation and result for every row. An unbuilt or unavailable row is a gap,
not a pass. Scripted timing compression does not establish eight-hour hardware reliability. More data and stronger
models are not assumed to improve every metric. Performance comparisons retain matching input populations.
