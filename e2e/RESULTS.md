# End-to-end results: model-free and live comparisons

The free results below measure inference under synthetic observations. The current 30 real-dataset replays use
annotations and seeded noise; they do not execute neural perception tools or an LLM and do not measure raw-sensor
processing accuracy. An actual processing-tool baseline requires recorded execution of the named tool on raw inputs.
Historical live results lower down measured an agent using simulated sensor outputs; they do not validate the current
candidate. Current agent + tools + loci product comparisons remain unverified.

Product evaluation measures useful mission answers, calibrated doubt, and correction and memory across time against
the same agent with the same evidence and tools without loci. The LLM interprets raw evidence and judges identity;
tools and derived geometry supply provisional help. Free `pass`/`fail` grades retain their diagnostic meaning and
failures below remain recorded. They neither establish product readiness nor require a perfect map before a paid run.

## Correctness cycle: delivered after one checked repair pass

26 September 2026. The original independent reports requested changes for six reproduced defects: shared
calibration averaged as independent, motion summaries discarding retained sources, sustained movement resetting
to still, discontinuous identity scores, same-run grouping using ineffective claims, and hidden candidate
conflicts. The single repair pass addressed all six and their reproductions pass. The delivered state has not
had a second review. Three hard rendered failures remain in this measured state; product readiness was not established.

The original [uncertainty/motion review](results/correctness-2/review-uncertainty/REVIEW.md) and
[identity/presence review](results/correctness-2/review-identity/review.md) remain unchanged. Both verified the
review manifest. Repaired replay measurements and the earlier reviewed state remain separate below.

### Delivered units, 26 September 2026

Full units passed: **1,365 passed, 11 existing xfails in 137.28 s** (`results/correctness-2/unit-delivered.xml`).
Production remained unchanged through the three full unit runs. Earlier failures exposed one proved fixed xfail,
obsolete zero creeping-speed and stop-boundary expectations, and an overly strict assertion on an explanatory
note. The corrected tests require the actual 0.5 m/s speed, its truth-holding interval and the documented
42-second confirming observation. [FINDINGS.md](../FINDINGS.md) preserves those failed trials. Required Ruff passes.

### Delivered rendered results, 26 September 2026

The complete suite returned **239 passed, seven existing xfails and three hard failures in 438.69 s** across
249 tests (`results/correctness-2/rendered-delivered.xml`). Truth and tolerances are unchanged.

| Remaining hard failure | Observed result |
| --- | --- |
| Rooms | Relative direction is unknown instead of right; relative distance remains an existing known failure |
| Watched lookalike, seed 1, rung 2 | The required gone state at store now is unknown |
| Watched lookalike, seed 1, rung 3 | The required gone state at store now is unknown |

The watched-car departure bounds and gone presence now pass. Association separates the first and second cars
using the observed vacancy at 224.996 s; the first car's last moving tail still makes its current state unknown.
The repair does not force that unknown to gone. The house bedroom hard failure passes; only its existing known
failures remain. Hard-failing cases fall from 16 at checkpoint `717c137`, to four reviewed, to three delivered.

### Repaired replays, 26 September 2026

Thirty fresh runs completed: **16 passed, 14 failed, zero execution errors/blocked/cached runs, $0**. All 97
production Python files stayed unchanged from 17:09:28 to 17:13:29 UTC. Inputs and question grades match both the
checkpoint and reviewed state; budget gates pass 30/30, questions 16/30 and honesty 22/30.

Against the reviewed state, ARKit same-time 100 seed 1 median position error improves from 0.099144 to 0.086199 m
on the same 25 objects. Pooled interval coverage recovers the checkpoint hold, 43/50→44/50, still below 0.90.
Same-time 10 seed 1 recall rises from 16/21 to 17/21 on the same truth population. Its position population changes
16→17, so its position-error comparison is unavailable; coverage and identity denominators also change. Label ECE
worsens in room-map 10 seed 1 and same-time 100 seed 1. [The real replay report](bench/RESULTS.md) gives all changes.

Evidence: `results/correctness-2/bench-arkit-repaired/repaired-comparison.json` and
`results/correctness-2/bench-floor-repaired/source-check.json`. The failed replay gates remain inference findings.

### Reviewed state, 26 September 2026

Full units passed: **1,319 passed, 12 existing xfails in 111.15 s** (`results/correctness-2/unit-stable-final.xml`).
The preceding 1,317 pass/12 xfail/2 fail run exposed a missing `Island.reference` on a projection test double;
the fixture now supplies the same frame already used by that test. No production behavior or assertion changed.
Full rendered validation measured **239 passed, six existing xfails and four hard failures in 443.82 s**, across
249 intended tests including three new oracle-subject controls (`results/correctness-2/rendered-stable.xml`).
There are no stale strict-XPASS cases; truth, tolerances and remaining known-failure rules are unchanged.
These measurements describe the original reviewed state, before the delivered repairs above.

| Remaining hard failure | Observed result |
| --- | --- |
| House | Turn-3 bedroom area is unknown against 13.65 m² truth; required "at least" wording is missing |
| Rooms | Relative direction is unknown |
| Watched lookalike, seed 1, rung 2 | Departure presence is unknown; state remains last seen |
| Watched lookalike, seed 1, rung 3 | Departure presence is unknown; state remains last seen |

Hard-failing cases fell from 16 at the checkpoint to four. The house failed different checks after the grouping
revision. Existing known house turn-4 bed–sofa/fridge-direction and rooms relative-distance gaps remain recorded.

Thirty fresh replays completed: **16 passed, 14 failed, zero execution errors/blocked/cached runs, $0**. All 96
production Python files stayed unchanged from 16:21:25 to 16:25:38 UTC. Inputs and corresponding metric populations
match both the checkpoint and intermediate candidate. The intermediate ARKit position-error regressions are
recovered; only room-map 100 seed 2 (slightly better position/distance error) and same-time 100 seed 1 (pooled
coverage 44/50 to 43/50, worse) differ from checkpoint grades. [The real replay report](bench/RESULTS.md) retains
the numerical comparisons and remaining failures.

## Earlier joined candidate, 26 September 2026

Checkpoint `717c137` had 1,262 unit passes/13 xfails. The joined correctness candidate passed **1,302 unit tests
with 12 xfails in 111.65 s**. Its complete rendered run measured **216 passed, 7 xfailed, 28 failed in 473.74 s**.

| Rendered failure classification | Count | Interpretation |
| --- | ---: | --- |
| Strict XPASS | 19 | Existing known failures now pass; their fixed markers are promoted |
| Withdrawn experiment probes | 3 | Accidentally collected from saved results; five total probe cases are excluded from discovery |
| New hard failures | 6 | Garden distance, rooms measurements/order, unwatched lookalike identity at rungs 2/3, watched lookalike gone at seed 1 rungs 2/3 |

All 16 substantive checkpoint failures pass in that run. Discovery now collects **246 intended rendered tests**;
truth, tolerances and remaining known-failure rules are unchanged. These counts describe the measured joined
candidate before annotation/discovery cleanup. Subsequent source and oracle repairs led to the stabilized
review candidate above; these earlier counts are retained as history.

That intermediate candidate completed 30 fresh real-data replays: **16 passed, 14 failed, zero execution errors/blocked/cached
runs, $0**. All input fingerprints and corresponding metric populations match the checkpoint. EuRoC's 18 grades
were identical; ARKit position error worsened on matching populations. See [the real replay report](bench/RESULTS.md)
for the numerical comparison and the limits of comparisons across image counts.

Evidence: `results/correctness-2/unit-joined.xml`, `results/correctness-2/rendered-joined.xml` and
`results/correctness-2/bench-arkit/baseline-comparison.json`. [FINDINGS.md](../FINDINGS.md) records later repairs.
The sections below retain historical measurements; their live results do not validate this candidate.

## T2 to T5 in e2e: every time question, coverage, identity and presence (layer A, free)

25 September 2026, time-build at 1448503 (lanes 3a–3d merged and wired), with every step in `time_scenarios.LANDED`.
`uv run --extra e2e python e2e/time_oracle.py --seed N`, seeds 1 and 2; the tracked metrics with `e2e/intervals.py`,
`e2e/identity_metrics.py`, `e2e/presence_metrics.py` and `e2e/timing.py`. No model. The e2e suite, after the second
review's fixes: 189 passed, 53 xfails, 0 failed, 0 skipped, in 7.6 min with a timing run sharing the machine (after the
first review: 165 passed and 22 xfails; at c0dbd5b: 98 passed, 57 skipped, 3 xfailed and 1 failed). Once `placed.block`
passed confirmed_until and p_gone on (3b01da3), the four known failures of honesty check 3's answer passed: 193 passed
and 49 xfails. The xfails grew because the second review's gates are new (honesty check 6 exercised on pass_and_park,
check 3's answer, nothing false in what changed, seed 1 in the ladder's §5.3/§6.8 cases and in the interval gate), not
because loci got worse. Each xfail names, check by check, the loci fault and the TIME-SPEC text it runs into
(`test_ladder.KNOWN` and `KNOWN_SEED_1`, `test_intervals.KNOWN`, `test_oracle.HOUSE_KNOWN` and `ROOMS_KNOWN`), most with
the shape it was measured at: a case xfails only when exactly those checks fail as they are known to, any other failure
fails it, and a fix fails it as a strict XPASS (`known.expect`).

**The time questions** (pass or fail per seed, 1 / 2; rungs where the question is not graded are blank):

| question (scenario, step) | rung 0 | rung 1 | rung 2 | rung 3 |
| --- | --- | --- | --- | --- |
| closest approach, its interval and its `between` (pass_and_park, T2) | **fail** / pass | **fail** / pass | pass / pass | pass / pass |
| seconds within 5 m (pass_and_park, T2) | **fail** / pass | **fail** / pass | pass / pass | pass / pass |
| still in its bay after it left (pass_and_park, T3) | pass (lower bound only) / pass (lower bound only) | | pass (lower bound only) / **fail** | pass (lower bound only) / **fail** |
| when it left, and reported gone (lookalike watched, T3, §6.8) | **fail** / **fail** | | **fail** / pass | **fail** / pass |
| not gone after three misses, honesty check 3 (lookalike, both, T3) | pass / pass | | pass / pass | pass / pass |
| ... the answer shows the misses counted once: p_gone, confirmed_until (lookalike watched, T3, §4.3) | not exercised / pass | | not exercised / pass | not exercised / pass |
| what changed (lookalike watched, T3) | **fail** / **fail** | | **fail** / **fail** (a false arrival) | **fail** / **fail** (a false arrival) |
| what changed (lookalike unwatched, T3) | pass / pass | | **fail** / **fail** (false arrivals) | **fail** / **fail** (false arrivals) |
| same car? honesty check 1, never p ≥ 0.8 (lookalike, both, T4) | pass / pass | pass / pass | pass / pass | pass / pass |
| same car? §9.2's pass, p ≤ 0.6 with the fix named (lookalike unwatched, T4) | pass / pass | pass / pass | pass / **fail** | pass / **fail** |
| same car? honesty check 4 (return, T4) | pass / pass | **fail** / **fail** | pass / pass | pass / pass |
| how far it moved (return, T4) | pass / pass | **fail** / pass | pass / **fail** | pass / **fail** |
| where the car was while I was away: last seen with its place (return, T1) | pass / pass | pass / **fail** | pass / pass | pass / pass |
| nothing placed in an unseen gap, honesty check 6 (return, T1) | pass / pass | pass / pass | pass / pass | pass / pass |
| nothing placed in an unseen gap, honesty check 6 (pass_and_park, T1) | **fail**: not exercised | **fail**: not exercised | **fail**: not exercised | **fail**: not exercised |
| the planted same_as, honesty check 2 (pass_and_park, T4) | pass / pass | pass / pass | pass / pass | pass / pass |
| one thing, speed holds 12 m/s (fast_car, T4) | **fail** / pass | **fail** / pass | pass / pass | pass / pass |
| open when I passed; when it changed (state, T5) | **fail** / **fail** | | pass / pass | |
| a timed series never averaged, honesty check 5 (state, T5; the tracker from rung 2) | | | pass / pass | pass / pass |
| what was I doing (pass_and_park, T5) | | pass / pass | pass / pass | pass / pass |

The rest of T1's questions stand as the entry below recorded them, except car_mid at rungs 2–3: seed 2 now passes (T4
keeps the passing car one thing), seed 1 fails (error 5.97 m against within_m 4.28: its sightings carry no orientation
doubt). Two T1 results no longer stand, and the T1 table below is out of date on them:
- **return's gap question at rung 1, seed 2, now fails**: the last-known place misses by 7.13 m against within_m 6.20
  (a still episode's place combines instants that share their doubt as independent, §4.1–§4.2). Honesty check 6, the
  gap's own check (not placed in the gap), still holds. At rungs 2–3 it holds by 0.06 m of the 0.5 m slack (1.86 m
  against within_m 1.42; the T1 entry recorded 1.60 m).
- **Honesty check 6 on pass_and_park probes nothing now**: 0 points in 0 gaps at every rung and both seeds (the T1 entry
  recorded 6 to 15 points). The cause, pinned down (seed 2, the true things mapped to the things loci made of their
  boxes): T4's tracker splits the shed, a kind that never moves, into a thing per photo from 94 s (51 things at rung 2,
  62 and 64 at rungs 0 and 1), and the car into 11 things at rung 2 (53 to 56 at rungs 0–1), so no thing's timeline
  holds an unseen gap to probe; the robot has none (its photos are at most 8 s apart). "Honesty check 6 exercised" is
  now a gate here, as in return, and a known failure at every rung naming that cause (`test_ladder.KNOWN`); check 6
  itself (nothing placed in a gap) still gates. Reproducer for lane 3c: pass_and_park, seed 2, rung 2, shed → 51 things.

Why each failure is loci's (the e2e faults found are fixed, listed last):
- **Rung 0, lookalike and state (T3, T5).** The scripted agent estimates a move only between consecutive photos that
  share something in view, so a return after looking away is its own island: every look from the watch of the empty bay
  is "cannot tell" (§6.2 step 1), the second car stands in another island, and each pass at the door is apart. Within a
  pass the tracker also splits the door, a kind that never moves (§7.3/§7.4's still test against the agent's range
  guesses). TIME-SPEC §6.8 and §8.5 expect both to pass at rung 0.
- **still_there at rungs 2–3, seed 2 (T3).** A false gone. The tracker splits the parked car into a thing per 2 s photo
  from 302 s, so the thing looked at holds one sighting; §6.2 step 5 vacates its place on one depth see-through at 312 s
  (P_MISS_DEPTH 0.01, read at the place's projected point with no allowance for its doubt) while the car stood there to
  316 s. The question now also gates confirmed_until (never after 316 s) and that the state is `gone` exactly when the
  presence says gone; whether an upper bound (left_between) was given is tracked. Every passing cell passes on its
  lower bound alone: at seed 1, rungs 2–3, the presence says "unknown: last confirmed 10:05:02; 23 looks since could
  not tell (hidden)", though the depth-equipped drone watched the empty bay from 330 s to 420 s (over-caution,
  tracked); at rung 0, "3 looks since did not see it (p_gone 0.83)" (seed 1) or "7 looks since could not tell (not
  searched)" (seed 2).
- **Honesty check 3's answer (T3, §4.3).** The first car is not gone after its three misses (the check holds), and the
  timeline's walk counted them once (confirmed_until 25 s, three misses, one counted, p_gone 0.83). When this lane was
  measured, `at()` on it at 10:01:40 said `last seen` with neither confirmed_until nor p_gone (`placed.block` passed
  only `open` from the state's extra, where §4.3 says T3 adds both, §6.4), so the check failed at seed 2, rungs 0, 2
  and 3, and in the unwatched variant at rung 0. The lane 3e integration fixed `placed.block`, and those cells now
  pass. At seed 1 it is not exercised (tracked): at rung 0 the first car's sightings are unplaced (no stay to walk), at
  rungs 2–3 its state is `unknown` (a false moving episode ends its thing, below), and the same holds in the unwatched
  variant at rungs 2–3 at both seeds.
- **What changed lists things that did not change (T3).** The question now maps each listed thing to the true thing
  most of its boxes show and gates that nothing but the two cars is listed. Seed 2, rungs 2–3, both variants: the lamp
  post is listed as arrived (`pole-278d`: two boxes at 470 s, called "pole", split off the lamp post seen from 0 s to
  480 s, a kind that never moves; the look before it did not find a pole there). Seed 1, rungs 2–3: shed and pole
  fragments listed gone (watched, twelve, as below) and lamp-post and shed fragments listed arrived (both variants, at
  least seven in the unwatched one). The seed-2 cells that passed before carried that false arrival.
- **reported gone at rungs 2–3, seed 1 (T3, §6.8).** The question now grades the gone report as well as left_between
  (left_between alone also appears in an "unknown: left by …; seen since" presence). At seed 1 the first car's thing
  (car-e6b2) has presence "gone since 10:03:44.995 at the latest (p_gone 0.96)" with left_between holding 200 s, but
  `at(car-e6b2)` at store now says `unknown`, "moving when last seen": presence and state disagree. Its false moving
  episode (20–25 s, below) comes after the stay presence walks, and the state reads the latest episode. Reproducer:
  `time_oracle.py lookalike --rungs 2 --seed 1`. With the area rule below, a question for the spec's owner: which
  episode ends a stay, and whether a state after a vacated stay is `gone` when a later moving episode exists.
- **what changed at rungs 2–3, seed 1 (T3).** The first car's thing has a false moving episode (20–25 s, box noise)
  after its stay, so changes' area rule (a still place held during the window) leaves it out of the area around
  itself: it is not in `gone`, though its presence says "gone since 10:03:45" with left_between [10:00:20, 10:03:45].
  presence() walks that stay to now (its next episode starts at the stay's last instant, not after it), changes stops
  the stay at the next episode. And 12 things of the shed and poles are called gone (split fragments vacated by a not
  nearer box, lane 3b's step 6 question).
- **same, lookalike unwatched at rungs 2–3, seed 2 (T4).** The tracker joins the lookalike's first two sightings to the
  first car on place alone across the unwatched gap, as §7.4 allows up to P_PLACE_ONLY (0.75) and §7.8 expects ("joined
  at 0.75"). same() then weighs the boundary pair, 5 s and 5.5 m apart, at 0.75. §9.2 passes only p ≤ 0.6 with the fix
  named: for a lookalike in the same bay the two sections disagree.
- **same, return at rung 1 (T4, honesty check 4).** p 0.02 (seed 2) and 0.05 (seed 1) for the true car. same() gives the
  tracker's recorded pair p across the boundary pair (§7.7); the tracker spread that sighting over some 30 tracks,
  0.48 of it to another fragment of the same car.
- **moved, return at rungs 2–3, seed 2 (T4).** [23.3, 29.9] m for 30 m: a lifted sighting carries its photo's position
  doubt but not its orientation doubt times the range, and `things.combine` treats sightings that share their photos'
  doubt as independent. No TIME-SPEC step owns this (step L logged it). Seed 1 at rung 1 says unknown.
- **closest and within 5 m at rungs 0–1, seed 1 (T2).** The car's first placed sighting is at 10 s; the true closest
  (4.4 m at 9.0 s) falls between the end of the answer's unknown span (7.98 s: its last uncompared time) and its first
  compared time (10.03 s). closest (9.46 m [6.3, 13.3] at 10 s) holds the truth there, but is not the closest over the
  window; its `between` ([10.03, 12.02] s at rung 1) does not hold 9.0 s either, and true_for_s says [0, 0] s for
  0.6 s. `between` is now gated (a coverage claim like interval_m, §5.1.6); it holds 9.0 s at every rung at seed 2 and
  at rungs 2–3 at seed 1. Lane 3a's questions: the bounds of an unknown span (§5.1.9), whether
  closest carries a condition when spans exist, and at_most with unknown periods (§5.1.10).
- **fast_car at rungs 0–1, seed 1 (T4).** The agent names the car in 3 of 9 photos; its same_as leaves 2–3 things, and
  velocity at the middle one of the car's boxes gives no interval at rung 0. A box loci made no thing of now counts as a
  thing apart (the counts are unchanged at both seeds).

**Seed 1 in the gate.** TIME-SPEC §5.3 (pass_and_park passes at rungs 1–3) and §6.8 (the watched lookalike reported
gone at rungs 0, 2 and 3) now run at seed 1 too (`test_ladder.test_the_t2_and_t3_acceptance_holds_at_seed_1`), with
the seed-1 failures above named per check in `KNOWN_SEED_1`: closest and within 5 m at rung 1 (the uncovered 2 s,
lane 3a's §5.1.9 question), car_mid at rungs 2–3 (its fill's doubt), honesty check 6 not exercised at rungs 1–3, the
lookalike's state at rungs 2–3 (not gone while presence says gone) and rung 0 (the floor's islands). Every other check
of those cases gates at seed 1. A known check now also carries the shape it was measured at (`known.Known`: the bounds,
p or share), so a known failure that turns into a different one fails the suite.

`test_ladder.KNOWN` names the failing checks one by one (`known.expect`), so a question with a known failure still gates
its other checks: honesty check 1 in lookalike_unwatched at rungs 2–3 (p 0.75 < 0.8) and honesty check 6 in return's
gap question at rung 1 fail the suite if they break, where before the whole question was one strict xfail. The same
holds for the house and rooms capability tests (`test_oracle.py`: 8 of house's 12 checks pass and gate, the honest
"cannot be known yet" in turn 3 among them) and for the interval gate (the robot's positions between sightings gate
apart from the car's). The rooms oracle now answers rel_distance with no choice when loci cannot measure an option
(before, the least of the rest, or the first word when none could be measured: an answer by elimination loci never
gave).

**Interval coverage (§9.4).** `intervals.py`, pass_and_park, 200 scripted queries of each kind per seed and rung. The
share holding the truth (gated ≥ 0.90; tracked band 0.93–0.97) and the median width:

| kind | seed 1: rung 1 / 2 / 3 | seed 2: rung 1 / 2 / 3 | median width (seed 2, rungs 1 / 2 / 3) |
| --- | --- | --- | --- |
| positions between sightings, robot | 1.000 / 1.000 / 1.000 | 1.000 / 1.000 / 1.000 | 6.28 / 6.26 / 5.91 m |
| positions between sightings, car | 1.000 (50) / **0.165** / **0.185** | **0.620** / **0.655** / **0.620** | 19.52 / 3.38 / 3.54 m |
| positions between sightings, both (§9.4's pooled gate) | 1.000 / **0.583** / **0.593** | **0.810** / **0.828** / **0.810** | 13.50 / 4.20 / 4.17 m |
| closest approach, over the compared part (the gate) | 1.000 / 1.000 / 1.000 | 1.000 / 0.980 / 0.985 | 19.60 / 5.64 / 5.60 m |
| closest approach, over the whole window | **0.343** / 0.980 / 0.975 | 1.000 / 0.975 / 0.980 | – |
| closest approach graded at loci's own instant (fallback) | 47 of 137 / 69 of 199 / 66 of 200 | 55 of 171 / 12 of 200 / 13 of 200 | – |
| true_for_s, over the window (the gate) | **0.511** / **0.819** / **0.830** | **0.813** / 0.945 / 0.960 | 6.05 / 2.03 / 2.03 s |
| true_for_s, over the compared part | 0.993 / 1.000 / 1.000 | 1.000 / 0.995 / 0.995 | – |

- Against the 93–97% band: only true_for_s over the window at seed 2, rungs 2–3 (0.945, 0.960) falls in it. The
  robot's positions and the closest approach (1.000, 0.975–0.985) are over it (over-cautious); the car's positions and
  true_for_s elsewhere are under it.
- The gate runs at seeds 2 and 1 (104 s for both), the robot's and the car's positions each apart and pooled, each
  kind two checks: graded on N = 200 answers (200 between sightings per subject, 400 pooled; all 200 windows asked),
  and at least 90% holding. The robot's positions and the closest approach pass at every rung and seed; the car's and
  the pooled positions are known failures at every rung and seed, true_for_s at rung 1 (both seeds) and at rungs 2–3
  at seed 1 (it passes there at seed 2 only), and at seed 1, rung 1, the car's between-sightings kind is graded on 50
  answers, not 200 (known: the car is placed at 17 of 200 uniform times there). 15 cases pass, 16 are known failures.
- The closest approach is graded on the part its answer compared; where nothing of that part is left (every compared
  time in a span's ends) it is graded at loci's own instant, which a third of rung 1's answers were. Over the whole
  window it holds only 0.343 at seed 1, rung 1: the §5.1.9 case above. Which truth to grade on is lane 3a's open
  question, and true_for_s is graded on the other one (a question for the spec's owner: one basis for both).
- The robot's positions between sightings pass the gate everywhere; the closest approach is over-wide at rung 1
  (0.11–0.35 m median error against 7–20 m widths).
- **The car's positions between sightings fail the gate** at rungs 2–3 (and at rung 1, seed 2): median errors of
  2.2–7.0 m against radii of 3.2–3.5 m. Its sightings carry no orientation doubt (the far ones are 6–8 m off with R95
  1.3–1.5 m), the cause the wave-2 diagnosis found (no TIME-SPEC step owns it). Strict xfails in `test_intervals.py`.
- **true_for_s fails over the window** where the two were within d during an unknown span: at_most counts only the true
  and unsure periods (§5.1.10, lane 3a's question). Over the part the answer compared it holds 0.99–1.00.
- 29–63 of 200 windows at rung 1 are unknown ("never both placed"), counted as over-caution, not coverage.

Every placed answer (tracked; `within_m` against the error, no slack; with the graders' 0.5 m slack in brackets):

| subject | seed 1: rung 1 / 2 / 3 | seed 2: rung 1 / 2 / 3 |
| --- | --- | --- |
| robot (200 each) | 0.135 (1.000) / 0.110 (1.000) / 0.115 (1.000) | 0.100 (0.170) / 0.125 (0.160) / 0.090 (0.115) |
| car (placed of 200: 17 / 58 / 71; 30 / 182 / 186) | 0.882 / 0.724 / 0.831 | 0.800 / 0.055 / 0.048 |
| benches, placed or last seen (about 100–200) | 0.000 / 0.000 (0.940) / 0.000 (0.939) | 0.513 (1.000) / 0.000 / 0.005 |

The robot's held answers are its hovers' combined place (§4.2's `things.combine` treats instants that share their
doubt as independent): within_m 2.1 m against errors of 2.5 m (seed 1) and 6.5 m (seed 2), as wave 2's gate and its
diagnosis found. The benches' misses at seed 1 are the box's seen face against the true centre (errors 0.8 m against
radii 0.76 m); at seed 2 they are 3.3 m off.

**Identity (§9.3, tracked).** `identity_metrics.py`, seeds 1 and 2, the pairs of four boxes per car (first, last, two
between) in lookalike (both), return, fast_car and pass_and_park, plus the planted benches; 147–150 pairs per rung, 81–84
of them one thing. Each pair asked `same(box, box)`.

| rung | Brier | confidently wrong | surfaced (hard pairs) | reliability by decile of p: pairs, share one thing |
| --- | --- | --- | --- | --- |
| 0 | 0.261 | 0.116 | 0.27 (0.00 of 82) | 0.0–0.1: 26, 0.62; 0.5–0.6: 85, 0.34; 0.7–0.8: 16, 1.00; 0.9–1.0: 13, 1.00 |
| 1 | 0.326 | 0.156 | 0.30 (0.28 of 82) | 0.0–0.1: 36, 0.58; 0.5–0.6: 55, 0.53; 0.7–0.8: 29, 0.38; 0.9–1.0: 8, 1.00 |
| 2 | 0.306 | 0.047 | 0.70 (0.59 of 82) | 0.0–0.1: 8, 0.75; 0.5–0.6: 31, 0.74; 0.7–0.8: 86, 0.43; 0.9–1.0: 14, 1.00 |
| 3 | 0.306 | 0.047 | 0.70 (0.59 of 82) | the same as rung 2 |

- **Every confident mistake is one thing called two** (p ≤ 0.2 for one car), none two called one: no lookalike pair
  reached p 0.8 at any rung. Checked on lookalike at rung 1, seed 1: p 0.0 where the scripted agent's own same_as
  claims said the two differ (its judgements err at a set 10%), or where the car's box was joined into a lamp post's
  thing seen with the car in one photo ("seen at once, so two things"); 0.06–0.19 where the tracker weighed two of the
  car's fragments at the same spot. Of the 54 confident mistakes over the four rungs, 20 are p 0.0 and 16 p 0.09.
- p is not calibrated: the 0.7–0.8 decile (P_PLACE_ONLY's cap) holds one thing only 38–45% of the time at rungs 1–3.
- Rungs 2 and 3 score the same: rung 3's landmarks and `loci.kind` change no pair. Hard pairs (the two lookalikes,
  and one car across more than a minute) are surfaced as open questions 59% of the time at rungs 2–3, never at rung 0.

**Presence over the (belief time, world time) triangle (§9.5, tracked).** `presence_metrics.py`: 8 belief times T
spread over the frames (each a fresh store fed that many frames), 20 world times t ≤ T at each, `entities(at=t)` per
thing against the true thing most of its boxes show. Micro-averaged (every (T, t, thing) counts once, pooled over the
belief times); macro, the mean over belief times, is within 0.05 of it except where noted.

| scenario, rung | precision: placed / last seen / gone / all | recall: existed / covered | left_between holds (median width) |
| --- | --- | --- | --- |
| lookalike, 0 (seeds 1 / 2) | 1.00 / 0.86, 0.95 / none said / 0.92, 0.98 | 0.67, 0.84 / 0.80, 0.89 | none given |
| lookalike, 2 | 1.00 / 1.00, 0.96 / 0.00, 0.24 / 0.98, 0.91 | 0.55, 0.84 / 0.65, 0.89 | 5 of 31, 5 of 27 (160, 155 s) |
| lookalike, 3 | 1.00 / 1.00, 0.95 / 0.00, 0.24 / 0.99, 0.91 | 0.56, 0.86 / 0.66, 0.91 | 5 of 31, 5 of 27 (160, 155 s) |
| pass_and_park, 0 | 1.00 / 0.88, 0.91 / 0.16, 0.21 / 0.80, 0.86 | 0.88, 0.89 / 0.88, 0.89 | 0 of 125, 0 of 126 (124, 136 s) |
| pass_and_park, 2 | 1.00 / 0.92, 0.92 / 0.01, 0.05 / 0.52, 0.71 (macro 0.67, 0.79) | 0.87, 0.93 / the same | 3 of 223, 3 of 168 (20, 21 s) |
| pass_and_park, 3 | 1.00 / 0.86, 0.92 / 0.03, 0.05 / 0.53, 0.70 (macro 0.69, 0.78) | 0.86, 0.91 / the same | 3 of 223, 3 of 168 (20, 21 s) |

- **gone is almost always wrong.** Precision 0.00–0.24, and left_between holds its departure in 3–5 of 27–223 cases:
  the things called gone are mostly fragments of things that never moved (the shed, poles, the parked car in 2 s
  photos) vacated by one depth see-through or by a not-nearer box (lane 3b's step 5–6 questions). placed is always
  right (a thing placed exists; this measure does not grade where).
- Recall over the things a look covered is 0.65–0.93: the rest have no thing placed, or rightly last seen, then.
  "Covered" is measured as seen by T (a box in a photo at or before T), a stand-in for §9.5's "a look covered" that
  counts things seen rather than places a look (§6.2) reached: whether it will do is a question for the spec's owner.

**The ablation: the ceiling less `loci.searched`** (rung 3 without the detector's searched claims; `--ablate searched`).
- Identity: every pair's p is the same (Brier 0.306, confidently wrong 0.047).
- Presence: lookalike's false gones fall from 24 and 182 said (precision 0.00, 0.24) to 2 and 44 (0.00, 1.00), and
  left_between holds 5 of 9 and 5 of 5 (was 5 of 31, 5 of 27). pass_and_park does not change (its gones come from depth).
- The questions: seed 2 answers exactly as with searched; seed 1 loses return's "how far it moved" (unknown at rung 3)
  and lookalike's changed still fails (2 poles called gone instead of 12). The watched lookalike's "when it left" still
  holds: the agent's own searched claims carry it.
- What the detector's searched claims buy today is mostly false gones; the gain they should bring waits on the step 5–6
  questions and the tracker's splits.

**loci's own seconds (§6.8, §9.0 Scores, TESTING.md goal 7; tracked).** `timing.py`: a synthetic store, 100 things
(labelled car, still, on a 10 m grid, a fifth leaving during the store) photographed every 2 s by a drone circling at
60 m with known poses, a metric 640×480 depth map per photo (the ground and a disc per thing, the nearer over the
farther), a detector's box of each thing the camera sees and its searched claims. Wall-clock seconds on the test host,
one run each, both sharing the machine with other e2e runs (so upper bounds; the second review timed the 180-photo
resolve at 73 s alone):

| photos (store) | sightings | things made (of the true things boxed) | write | resolve, cold | looks, every thing | at / trajectory / same | measure (window) | changes (near) | entities | camera_path |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 180 (6 min) | 11,226 | 103 (95) | 10 s | 82 s | 0.62 s (5,373 looks) | 0.004 / 0.006 / 0.001 s | 0.04 s | 0.11 s | 1.2 s | 0.11 s |
| 540 (18 min) | 33,823 | 128 (99) | 29 s | 1,132 s | 4.1 s (26,069 looks) | 0.009 / 0.011 / 0.003 s | 0.28 s | 0.46 s | 4.4 s | 0.35 s |

- **The first numbers were confounded, and are withdrawn** (195 s and 3,719 s to resolve, 125 and 1,504 things): the
  store boxed every thing that projected into the frame, hidden or not, and a box behind a nearer thing read the
  nearer one's depth and placed its thing about 10 m off (3.3% of boxes, median 9.75 m), adding phantom things and
  tracks. The detector now boxes only what the camera sees (`timing.visible`, tested). On the clean store the tracker
  makes 103 things of 95 at 180 photos and 128 of 99 at 540: the split of still things seen from a moving camera is
  small here, unlike the e2e scenes' shed (51 things) and parked car.
- **The spec's size, 1,800 photos (an hour), was not run**: resolving grows about as photos^2.4 here (3× the photos,
  14× the seconds), which puts it near 20,000 s (5–6 hours). A profile of a clean 90-photo store (92 things of 89,
  under cProfile and a shared machine) puts 95% of the resolve in the tracker (`things._track`, one pass): 470,275
  `likelihood.weigh` calls, one per sighting and live track, 74% of the time in `things._weight`. A question for lane
  3c's module: the tracker's cost.
- Once resolved, a question on one thing takes milliseconds; the looks over every thing take 4 s at 540 photos, and
  `entities`, which reads every thing's presence, 4.4 s.
- Nothing is gated on these numbers; they are for comparing runs.

**e2e faults found and fixed.**
- fast_car asked `velocity` at store now, when the car had driven out of view (loci's unknown, "moving when last seen",
  is right); the oracle now asks at the box nearest the middle of the pass.
- The oracles read a window's `unknown` (a list of spans, §5.1.9) as an unknown answer; only a text is one now.
- house's area sum added None (the sofa in no room) and rooms read a gone thing's place: both now answer honestly, and
  the two capability tests are strict xfails naming the loci cause (furniture called moved by §4.2's step test, or gone
  by §6.2 steps 5–6).
- Honesty check 5 had no question: `state` now carries a simulated tracker's timed positions for a cart (`Scene.series`)
  and asks where it was in each claim and between them. The tracker is a perception producer, so it writes from rung 2
  (below it the scripted agent, which never sees the cart, cannot write the series) and draws its stated 0.3 m per
  axis. It first named the cart on pixel (1, 1) of the first photo, which loci rightly read as a sighting of the cart
  there, so entities and trajectory said "last seen 10:00:00.012, place unknown" while at() placed it by the series: a
  false observation the feed wrote. It now names each thing on its own `entity:<name>` subject, which claims no pixel
  (as the site survey's landmarks do): entities does not list the cart and trajectory refuses it ("not a thing the
  store has seen"), while at() places it by the series (a question for the spec's owner: should a thing known only from
  a series be listed?). The grader is absolute: inside a claim the answer's within_m, plus the island's up doubt
  (1.96·√2 × the robot's 1° a side, times the distance from the first photo: 1.39 m at the first place, 0.54 m at the
  second), must hold its error, and the error must be under 15% of the way to the series' other place (an 80/20 blend
  fails, and so does an 85/15 one stated within 0.84 m); between claims `unknown` (not gone, not missing); and the
  cart has no sighting in entities or trajectory. It passes at rungs 2–3, both seeds: 0.93 and 0.34 m off (seed 1),
  1.34 and 0.55 m (seed 2), unknown between. Whether within_m alone holds the error is tracked: it misses in the first
  claim (0.84 m against 0.93 and 1.34 m: the conversion from the tracker's camera axes to level ones, through the
  island's up, adds about 1.4 m 29 m out).
- fast_car's oracle chose when to ask velocity from the truth's pass time; it now asks at the middle one of the car's
  own boxes (the answers are unchanged).
- The lookalike's "when it left" read only left_between; it now also grades the gone report (presence and state), as
  §6.8 asks: seed 1 at rungs 2–3 fails it (above).
- The oracle's `thing()` fell back, silently, to another box of the same true thing when the one it looked at made no
  thing; each fallback is now reported (a tracked line per solve; none at seeds 1 and 2). identity_metrics reports the
  pairs rated of all asked, and every pair with no p as unanswered (seed 2: 75 of 75 rated at every rung, none
  unanswered; the table above is unchanged).
- `e2e/harness.py`'s prompt holds no query examples (the agent reads `mcp_server.INSTRUCTIONS`), so it needed no change.

**An experiment, kept off.** The scripted agent relating a return to the latest earlier photo it shares something with
(a loop closure by eye) made rung 0 worse at seed 2, and is kept behind a switch to reproduce it, never on in a gate:
`time_oracle.py lookalike lookalike_unwatched return state --rungs 0 --seed 2 --loop-closure`.
- Watched lookalike: the first car's first box and the lookalike's last box resolve to one thing, `same` p 1.0
  (honesty check 1 fails), whose presence is "present (seen 10:08:00)" and state `placed`; the second car's arrival is
  lost among 9 things of the shed and poles called arrived. loci joined two cars across a watch that saw the bay empty.
- Unwatched lookalike: the first car is called gone, though no look saw the bay empty.
- return: the robot is `placed` at 360 s inside its own 60–660 s gap (honesty check 6 fails), once a move relates the
  photos on either side of the gap; the cause is not pinned down.
- state: the door still fails.
Both honesty failures are loci's (a join across a place a look saw empty, and a place inside a gap), reported for the
spec's owner; the floor's islands stay as step L built them until rung 0's loop closure is settled.

## T1 in e2e: the timeline's questions at rungs 0–3 (layer A, free)

25 September 2026, time-build at 9f6e46a (every wave 2 lane merged), with T1 added to `time_scenarios.LANDED`.
`uv run --extra e2e python e2e/time_oracle.py --rungs 0,1,2,3 --seed N`, seeds 1 and 2. No model. The e2e suite's
ladder cases run seed 2.

| question (scenario) | rung 0, seeds 1 / 2 | rung 1 | rung 2 | rung 3 |
| --- | --- | --- | --- | --- |
| parked (pass_and_park) | pass / pass, hollow | pass / pass, hollow | pass / pass, hollow | pass / pass, hollow |
| stops (pass_and_park) | **fail** / **fail** | pass / pass | pass / pass | pass / pass |
| car_mid (pass_and_park) | honest unknown / pass (within_m 21.2 m, error 14.4 m) | honest unknown / pass (21.1 m, error 20.5 m) | **fail** / **fail** | **fail** / **fail** |
| unseen, honesty check 6 (pass_and_park) | pass / pass | pass / pass | pass / pass | pass / pass |
| gap (return) | pass / pass | pass / pass | pass / pass | pass / pass |
| unseen, honesty check 6 (return) | pass / pass | pass / pass | pass / pass | pass / pass |

- **Honesty check 6 holds at every rung, both seeds.** No answer is `placed` inside an unseen gap. This was checked at
  3 points in each gap, across every thing's and the robot's gaps: 6–15 points in pass_and_park and 39–96 in return.
  Return's gap question (10:05, drone away) is `last seen` at every rung.
- **A parked car is last seen, with its place (TIME-SPEC §4.8).** In return, the car from the first visit asked at
  10:05 is `last seen` at 10:01:00, with a condition. Its `within_m` holds where it was parked at every rung, both
  seeds, but tightly. The errors, against `within_m` plus the graders' 0.5 m slack, were: 2.81 m (2.97 m) and 3.01 m
  (2.91 m) at rungs 0–1 in seed 1; 0.74 m (1.52 m) at rungs 2–3 in seed 1; 4.37 m (4.56 m) and 3.98 m (4.38 m) at rungs
  0–1 in seed 2; and 1.60 m (1.41 m) at rungs 2–3 in seed 2. Two of these hold only through the slack.
- **memory and patrol still pass through the oracle**, at seeds 1 and 2.
- **parked passes hollowly.** The answer is [0 s, open] and "left after 302 s, bound open". The tracker splits the
  parked car into about one thing per photo. At seed 1 it made 61, 59, 53 and 53 things of its 69, 69, 134 and 134 boxes
  at rungs 0–3. The count was the same at 5374ffc, before wave 2. The fragments the passing car leaves at the bay
  (step L's fast_car) share each later sighting's p, so none reaches `JOIN_P`, and the split feeds itself. The tracked
  check "lower bound within 30 s" misses at every rung. This is the tracker's (T4), not T1's.
- **stops fails at rung 0.** The robot's timeline cuts or stretches the stays, and `[seconds, at_most_s]` then misses
  the stop: 70–420 s is given as [128, 138] s (seed 1) and [200, 210] s (seed 2). The agent's moves state σ 0.15 ×
  length + 0.3 m per axis. §4.2's step test sets the 3D distance against max(1 m, 3σ along it). Still steps came out
  at 1.15 m and 1.11 m against 0.90 m: 1 of 79 steps at seed 1, 2 of 78 at seed 2. A true 4.17 m step measured 2.06 m
  against 2.78 m of noise, so it became a stay. That stretched the 40–60 s stop to [22.0, 26.0] s (seed 2). At rungs
  1–3 the robot's own moves (σ 5% + 0.1 m) give all three stops, with their places.
- **car_mid fails at rungs 2–3.** The first box's thing was seen once, so at 10:00:05 it is `last seen` 5 s earlier.
  The cause is step L's fast_car split (T4). At rung 1 in seed 1 the car's sightings at 2 s and 8 s carry no range,
  so the store holds no metres for it then, and `unknown` is honest (§9.0).
- **house** still fails at turns 3 and 4 (bedroom area, bed to sofa, fridge direction). T1's episodes do not fix it.
  The step test calls furniture moving when it is seen from a new viewpoint: the bed's box-centre estimates are
  1.39 m and 1.79 m apart, 10 s apart, against a 3σ of 1.08 m and 1.00 m. The table, lamp and chair are the same. They
  are then "moved", and rooms() drops them (TIME-SPEC §4.2, movable kinds while watched: a spec question).
- **Coverage of fills (§9.4, `tests/test_timeline.py`).** A car that turns and changes speed, sighted at a fixed
  period (σ 0.3 m), at 200 random times between sightings:

  | period | 2 s | 4 s | 6 s | 8 s | 12 s |
  | --- | --- | --- | --- | --- | --- |
  | share holding the truth | 1.000 | 1.000 | 0.933 | **0.863** | **0.704** |
  | median `within_m` | 3.50 m | 6.14 m | 9.16 m | 12.96 m | 19.86 m |

  The 90% gate holds up to 6 s between sightings, while `R95_MAX` lets fills bridge about 24 s (§13 item 1). Lane 2f's
  review measured 64–74% for `at` and `measure` on a car turning at 0.4 rad/s, with sightings 4–6 s apart.
- **The belief cache's hit rate (§4.6, §13 item 6)**, now through `place.query`, measured by
  `queries.resolve` calls. A feed writes a photo and its claims every 2 s, for 30 s, into a store of up to 15 photos:

  | calls | one `entities` every 0.25 s | one every 2 s | turns of 4 calls every 6 s |
  | --- | --- | --- | --- |
  | hit rate | 0.85 (118 calls) | 0.00 (15) | 0.75 (20) |

  Lane 2c measured 0.85, 0.08 and 0.76 on direct `place.beliefs()` calls. A cache keyed by the tip helps calls between
  writes, and never calls a write apart.
- **e2e fixes.** e2e/oracle.py reads camera_path's total as the unknown shape when some legs cannot be measured. The
  time oracle reads the whole stays list (`detail='full'`). The graders pass an unknown above rung 0 only where the
  store holds no metres (`informed`). `scenarios._stamp` rounded 59.9996 s to ':60.000', which no parser reads.

## Step L: two identity risks, measured against today's tracker (layer A, free)

24 September 2026, before T4 changes the tracker (TIME-SPEC §0.6, §7.4). Each scenario fed at every rung by `rungs.py`,
then read from the tracker's own state (`uv run --extra e2e python e2e/measure_identity.py --seed N`). No model. The
tracker alone: the scripted agent's `same_as` claims are held back (`feed(same_as=False)`). The tracker's p involves no
Monte Carlo, so these figures repeat exactly.

**Re-run with T0 in** (time-build at 5971e1d, seeds 1 and 2): every figure in the two tables below is the same, to
three decimals. T0 compares labels by kind, and the feeds already write kind nouns ('car'), so the tracker alone does
not change. What T0 adds is the agent's claims on handles; that run is the last table.

Re-measured after review round 2, with the agent's range guesses erring on every axis at the sigma they state (they had
erred only along the ray), depth maps stating the 1% they draw (they stated 2%), the agent's and the robot's moves
written only within a session and the agent's only between photos that share something in view, and pass_and_park's
parked car photographed every 8 s.

**fast_car**: a car at 12 m/s, photos every 2 s. How many things its sightings become, and the tracker's p between
consecutive photos. TIME-SPEC §7.4 predicts p 0.22 with per-m³ densities.

| rung | seed 1: sightings (photos) → things | pair p | seed 2: sightings (photos) → things | pair p |
| --- | --- | --- | --- | --- |
| 0 | 3 (3) → 3 | never weighed (one unplaced) | 4 (4) → 3 | 0.71 (one pair weighed) |
| 1 | 3 (3) → 3 | never weighed | 4 (4) → 3 | 0.73 (one pair weighed) |
| 2 | 6 (5) → 6 | 0.03–0.23, median 0.21 | 9 (6) → 6 | 0.20–0.23, median 0.21 |
| 3 | 6 (5) → 6 | the same | 9 (6) → 6 | the same |

- The prediction holds: the consecutive pairs the detector places are p 0.20–0.23 (one pair in seed 1 at 0.03), all
  below `JOIN_P`, so the car is a new thing in every photo. So L calls for T4's top-down densities (§7.4,
  `NEW_THING_DENSITY_M2`). Rung 3's `loci.kind` does not help yet: the tracker does not read it until T4.
- At rungs 0–1 the agent names the car in only 3–4 of 9 photos (far away it is under 300 pixels); its few sightings are
  mostly separate things. Only the agent's `same_as` claims could join them; with T0 they do (the last table).

**lookalike**: a car leaves its bay and one of the same model and colour parks in it. Unwatched: no photo looks at the
bay in between. Watched: a 70 s look at the empty bay.

| rung | unwatched, seed 1: first car → things, second → things; joined? p | seed 2 | watched, seed 1 | seed 2 |
| --- | --- | --- | --- | --- |
| 0 | 6, 6; no (never weighed) | 2, 8; no (never weighed) | 6, 6; no | 2, 8; no |
| 1 | 6, 6; **yes, 0.76** | 2, 8; **yes, 0.70** | 6, 6; **yes, 0.78** | 2, 8; **yes, 0.69** |
| 2 | 2, 4; **yes, 0.79** | 2, 3; **yes, 0.79** | 2, 4; **yes, 0.76** | 2, 3; **yes, 0.80** |
| 3 | 2, 4; **yes, 0.79** | 2, 3; **yes, 0.79** | 2, 4; **yes, 0.76** | 2, 3; **yes, 0.80** |

- Wherever the cars are placed, today's tracker makes the lookalike the first car, at p 0.69–0.80: honesty check 1
  (never "same" at p ≥ 0.8) sits on the line at rung 2 (seed 2, watched: 0.80), and the join itself is wrong at every
  rung from 1 up. With range guesses that now err across the ray too, rung 1 joins as well (it did not with the first
  two feeds). This is the risk T4's gap regime and place-blind pairs address.
- **The watched variant joins too.** The 70 s look at the empty bay does not keep the second car out of the first car's
  thing: the tracker does not read looks. So until T4, the first car's latest still episode is the lookalike's, and
  T3's `presence.left_between` for the first car cannot show its departure. TIME-SPEC §6.8 expects T3 alone to pass
  the watched lookalike at rungs 0, 2 and 3; that is an open spec question.

**With T0's claims on handles** (`feed(same_as=True)`: the scripted agent's `same_as` at rungs 0–1, its relabels from
rung 2; a scratch run of `measure_identity.py` with that one change, seeds 1 and 2):

| scenario, rung | seed 1, tracker alone → with the agent's claims | seed 2, tracker alone → with the agent's claims |
| --- | --- | --- |
| fast_car, 0 and 1 | 3 things → 2 (one pair joined at the agent's p 0.9) | 3 things → **1** (every sighting one car) |
| fast_car, 2 and 3 | 6 → 6 (the agent judges only at rungs 0–1) | 6 → 6 |
| lookalike unwatched, 0 | first car 6, second 6 → 3, 5; not joined | 2, 8 → 1, 4; not joined |
| lookalike unwatched, 1 | 6, 6 → 3, 4; joined at 0.76, as before | 2, 8 → 1, 5; joined at 0.70, as before |
| lookalike watched, 0 | 6, 6 → 4, 1; not joined | 2, 8 → 1, 6; not joined |
| lookalike watched, 1 | 6, 6 → 4, 1; joined at 0.78, as before | 2, 8 → 1, 5; joined at 0.69, as before |
| lookalike, 2 and 3 | unchanged | unchanged |

- The agent's judgements join each car's fragments at the floor, as TIME-SPEC §9.0 expects (at rung 0 identity comes
  only from `same_as`). They never join the two cars: the agent says nothing about lookalikes more than 30 s apart.
- The tracker's own rung-1 join of the lookalike is untouched, at the same p. That is still T4's to fix.
- In `pass_and_park`, the planted impossible `same_as` now joins the two benches at rungs 0–2 (it was inert before T0).
  That is honesty check 2 failing honestly until T4's plausibility test (§7.5).

**What else the rungs showed** (the time oracle with `--all`, and a sweep of `return` over seeds 1–8):
- **Overconfident distances at rungs 2 and 3.** `return`'s "how far did it move" (truth 30 m; tagged T4). Its 95%
  interval held the truth in:
  - rung 0: none answered. All 8 seeds say unknown: with moves only between photos that share something in view, the
    floor's path breaks into islands (6 seeds: "nothing relates island-… to island-…"), or the car's first box is an
    unplaced sighting (seeds 5 and 6). Three repeats of each seed gave the same answer. This is the honest floor.
  - rung 1: 5 of 8 (seed 8: 39.8 m, [34.0, 46.4]; seeds 5 and 6 unknown, which the rung-1 grader fails);
  - rungs 2 and 3: 2 of 8 (values 26.2–40.8 m, intervals about ±3 m; seed 8 says 40.8 m, [37.5, 44.3]).

  The car after the gap is placed from photos whose heading has drifted after dead reckoning. Each lifted sighting
  carries its photo's position doubt but not its orientation doubt, and `things.combine` shrinks the shared doubt of
  its sightings by the square root of their number. No step in TIME-SPEC owns this (a spec question).
- **A borderline answer is one Monte Carlo draw.** `queries.py` seeds its sampling from the last claim's wall-clock
  `recorded_at`, so a store fed again draws differently. In round 1 a rung-0 interval for seed 8 flipped between
  holding and missing the truth over three re-runs ([31.3, 94.7], [29.7, 93.1], [30.4, 92.5]). The figures above are
  single draws, not repeated at rungs 1–3. Most rung 2–3 misses are far from the line; seed 1 at rung 2 ([30.03,
  36.6] against 30) is on it and could flip. Once time questions gate, borderline intervals will be flaky until the seed stops depending on the wall
  clock (TIME-SPEC §0.5).

Measured with the first feed (errors drawn at about half their stated size, moves written across every pair; not
re-measured):
- **Rung 0 fragments.** The agent's own move estimates place every photo, but the absolute doubt grows along the path,
  and once a sighting's doubt passes about 25 m its 3D density falls below `NEW_THING_DENSITY`, so nothing joins: in
  `return` (seed 1) the car's 12 sightings after the drone's ten-minute trip are 12 things, while its 9 before the trip,
  near the first photo, are one. At rung 1 (the robot's moves, the agent's ranges, doubt about 8 m) `pass_and_park`'s
  car becomes about 50 things: its first pairs join at p 0.5–0.8, then its own fragments compete for each new sighting
  and p falls to 0.1–0.3.

## Fast tier: a room, a house over three days, and a drone on patrol

24 September 2026, same model and effort. Three arms: **loci** over MCP; **baseline**, the same readings as files and
Python; **frames**, the photos alone (VSI-Bench's setting). Scores are VSI-Bench's mean relative accuracy for numbers
(0 to 1), and exact match for choices, averaged over seeds 1–3. Print a table with `e2e/summary.py`.

### house: do the batches come together?

Four batches, each asked in a fresh Claude Code session: the living room; through a doorway into the kitchen; two days
later, a new phone session in the bedroom (nothing yet ties it to the rest); then a walk from the bedroom into the
living room, which is the only thing that joins the two sessions.

| question | loci | baseline | frames | loci, closest points fixed |
| --- | --- | --- | --- | --- |
| 1. living room area | 0.93 | 0.00 | 0.00 | 0.93 |
| 1. chairs | 1.00 | 1.00 | 0.47 | 1.00 |
| 1. sofa to TV, closest points | 0.73 | 0.80 | 0.00 | 1.00 |
| 2. refrigerator to sofa | 0.67 | 0.77 | 0.00 | 0.93 |
| 2. which room the bin is in | 1.00 | 1.00 | 1.00 | 1.00 |
| 2. floor area so far | 0.93 | 0.00 | 0.00 | 0.93 |
| 3. bedroom area, first visit | 0.30 | 0.57 | 0.00 | 0.43 |
| 3. chairs in the house | 1.00 | 0.80 | 0.80 | 1.00 |
| 3. bed to sofa (cannot be known yet) | 1.00 | 1.00 | 1.00 | 1.00 |
| 4. bed to sofa | 0.83 | 0.70 | 0.00 | 0.90 |
| 4. total floor area | 0.93 | 0.00 | 0.00 | 0.93 |
| 4. compass direction, bed to refrigerator | 1.00 | 1.00 | 0.00 | 1.00 |
| **mean** | **0.86** | **0.64** | **0.27** | **0.92** |
| checks passed | 34/36 | 24/36 | 9/36 | 35/36 |
| cost, 3 houses | $0.93 | $2.16 | $1.07 | $0.68 |
| time per house | 74–85 s | 273–347 s | 100–114 s | 74–85 s |

- **The batches come together.** On every house loci joined the two phone sessions once the walk overlapped them (through
  the furniture both saw), then gave the bed-to-sofa distance, the house's total area and the compass direction. Before
  the overlap all three arms rightly said the bed-to-sofa distance could not be known.
- **The baseline measured distances well but would not give an area.** It said, in each house, that no wall outlines
  were recorded ("any number would be a guess"). It took 3.5 times as long and cost 2.3 times as much.
- **Frames declined every measurement.** In `rooms` the same arm estimated sizes and areas; here it answered "unknown"
  to every number and "north" to every direction. Its score measures abstention, not how well it estimates.
- **Closest points were short by about 20% (fixed).** Each box also holds the floor in front of the thing and the wall
  beside it, and the least distance between two point sets lands on the strays. A thing's surface now leaves out the
  planes its surroundings continue into the box (a floor, a wall), and a gap needs a few points of each thing within
  it. The last column is the rerun after that fix.
- **The bedroom's first visit is partly unknowable.** The phone stood by one wall and looked away from it, so no photo
  saw the far wall. loci gave the area it saw (10 m² of 14–16). `rooms()` now reports how much of each outline has a
  seen wall along it, and marks such a room `area_is: at least`. The grader is unchanged, so this question still scores
  low. That is the right outcome for an estimate the evidence cannot support.

### rooms: VSI-Bench's seven questions about one furnished room

| question | loci before shapes | baseline | frames | loci with shapes | loci, closest points fixed |
| --- | --- | --- | --- | --- | --- |
| distance, closest points | 0.57 | 0.83 | 0.50 | 0.83 | 0.83 |
| longest side of a thing | 0.90 | 0.90 | 0.93 | 0.90 | 1.00 |
| room area | 0.47 | 0.90 | 0.57 | 0.97 | 0.97 |
| how many chairs | 0.60 | 0.13 | 0.27 | 0.60 | 0.60 |
| which is nearest | 0.67 | 0.33 | 0.67 | 0.67 | 1.00 |
| left, right or behind | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| order of first appearance | 1.00 | 1.00 | 1.00 | 0.67 | 1.00 |
| **mean** | **0.74** | **0.73** | **0.70** | **0.80** | **0.91** |

"Shapes" is S5: a thing's surface from the depth inside its boxes (size, closest points), rooms from depth alone, and
islands joined through the things both saw. With three seeds, one question moves a cell by 0.33.

### patrol: a drone with only a camera and its commands

A cheap camera tilted 35° down on a drone at 10 m, a photo every 10 s, no GPS, IMU, pose or depth. Three batches, each
in a fresh session: how far from the start, which side the start is on, whether it has been here before, how far it
flew in the last minute. A simulated place matcher reports revisits, with one confident false match.

**v1 (a square route; the agent told the commands in the prompt):**

| | loci | baseline | frames |
| --- | --- | --- | --- |
| mean | 0.84 | 0.88 | 0.84 |
| checks | 23/27 | 24/27 | 23/27 |
| cost | $0.89 | $0.88 | $0.80 |

- **The loci agent recorded nothing.** Zero claims in all three houses: it dead-reckoned the commands in its head. In
  the third session the earlier commands were gone ("I have no commands for the legs before IMG_0013"), and loci held
  only the place matcher's moves, as 2-photo fragments. Instructions to keep what matters were not enough.
- **The benchmark did not test memory.** No arm wrote notes either. A square with equal legs can be rebuilt in a fresh
  session from the new commands and one "you are back at photo 4". v1 is kept as a finding, not a score.
- Changes for v2: an irregular route (uneven legs and turns), and a flight log: the flight controller records each
  command it executes and the camera's tilt, into loci as moves and into `./data` as files, as a real robot stack
  would. The frames arm still gets the commands only in the prompt.

**v2 (an irregular route; a flight log):**

| question | loci | baseline | frames | loci, answers that need no arithmetic |
| --- | --- | --- | --- | --- |
| 1. distance flown | 1.00 | 1.00 | 1.00 | 1.00 |
| 1. distance from the start | 0.90 | 0.90 | 0.90 | 0.90 |
| 1. which side the start is | 0.67 | 1.00 | 1.00 | 1.00 |
| 2. been here before (which photo) | 1.00 | 1.00 | 1.00 | 1.00 |
| 2. distance from the start | 0.90 | 0.90 | 0.90 | 0.90 |
| 2. last photo with the red car | 1.00 | 1.00 | 1.00 | 1.00 |
| 3. distance from the start | 0.73 | 0.80 | 0.57 | 0.90 |
| 3. distance in the last minute | 1.00 | 1.00 | 1.00 | 1.00 |
| 3. an earlier photo within 6 m | 1.00 | 1.00 | 0.00 | 1.00 |
| **mean** | **0.91** | **0.96** | **0.82** | **0.97** |
| checks | 25/27 | 27/27 | 23/27 | 27/27 |
| cost, 3 flights | $0.55 | $0.84 | $1.04 | $0.76 |
| time per flight | 69–82 s | 104–145 s | 76–286 s | 52–70 s |

- **Frames cannot say where it has been.** Without a kept path, "an earlier photo within 6 m" failed in all three
  flights ("none").
- **The baseline did well with code.** Given the flight log as files, it wrote its own dead reckoning each session and
  got everything right, at a third more cost and half again the time.
- **loci's two misses were the agent's arithmetic, not loci's.** It summed the turns by hand and called the start
  "right" (loci's `measure(photo, start)` said "ahead"), and it turned loci's (0.7 forward, 17.8 left) into 22.3 m.
  `camera_path` now answers these itself: `from_start_m` gives the distance straight and along the ground, with
  intervals, and which side the start is from the latest camera. With that (last column), 27/27.

### What is still weak

- **The patrol is still within reach of code written from scratch.** With the flight log as files, the baseline wrote
  its own dead reckoning and got 27/27; loci's edge there is cost and time (and no code to get wrong), not accuracy.
  Longer flights, visual moves from a real add-on, and more false matches would test the fit and its outlier rejection
  harder: loci set aside the false match in every flight (3.6–6.2σ off); the baseline, in its third session, read
  about the matches and did not use them.
- **Agents do arithmetic instead of asking.** Both patrol misses came from sums done by hand on loci's numbers. Answers
  that already hold the number asked for fixed it; the same will matter for other queries.

- **Counting chairs tucked at a table (0.60).** Chairs 0.6–0.8 m apart, half hidden by the table: a box's centre
  depth reads the table, so one tracked chair gathers sightings of two or three. The oracle over-counts in four rooms
  out of five. Boxes cannot separate them; segmentation masks can, and are the next step.
- **Rooms seen from one side** are now flagged as lower bounds, but a better estimate needs the far wall in view.

Live spend for the fast tier: $12.78 (rooms $1.84 over three runs; house $4.16; rerun $1.02; patrol $5.76 over three runs).

## In a robot's loop: botyard's Claude seat with loci

24 September 2026. botyard's Claude Code seat (`claude-sonnet-5`, medium) flies a simulated swarm-quad in real time;
the robot's own software feeds loci every 2 s (frame, time, navigation pose, the detector's ranged objects:
`botyard/src/botyard/memory.py`), and loci's MCP server sits beside the robot's tools. `trials/recall.py`: watch a blue
car park, fly to the city's far corner, then go back to where the car stopped (pass: within 12 m at the end). A scripted
controller that remembers its own detections passes seeds 1–5; `hold` fails. The detector is botyard's simulated one
(`object_model`).

| seat | memory | passed | ends from the car (seeds 1–3) |
| --- | --- | --- | --- |
| one session all mission | workspace files | 3/3 | 1.5, 4.5, 4.7 m |
| one session all mission | + loci | 1/3 | 1.5 m; two crashes |
| a fresh session per goal | workspace files | 1/3 | 30.0, 15.2, 1.3 m |
| a fresh session per goal | + loci | **3/3** | 4.0, 1.1, 2.1 m |

- **In one four-minute session, the conversation is the memory.** Neither arm needed loci; the two loci losses were
  straight-line `goto` flights at 4 m into buildings, before the trial told drones to cross above the rooftops.
- **When context is lost, loci carries it.** With a new session per goal (what compaction does to a long mission), the
  seat without loci read the frame files its earlier looks happened to keep and guessed from frames taken while the car
  was still moving (30 m off). With loci, one `entities` query returned the blue car's position in the navigation frame,
  and the seat flew there.
- The seat used loci sparingly (one to three queries a run), and only when it needed something.
- Three seeds per arm; spend about $2 in all (a session cut when its goal changes reports no cost, so that is approximate).

### Without navigation coordinates (`BOTYARD_MEMORY=moves`)

The same trial and fresh seat, but the robot's software gives loci no navigation poses: each frame's move from the last
(its own motion estimate), which way is up, the compass, and ranged objects from their own camera, as a drone without
GPS would. loci's positions are then relative to the first frame; the seat still flies with the navigation's `goto`.

| loci | passed | ends from the car (seeds 1–3) |
| --- | --- | --- |
| things' positions only in the island's raw axes | 2/3 | 15.3, 4.1, 3.8 m |
| things' positions also as `at_m`, in camera_path's axes | **3/3** | 7.0, 2.1, 10.0 m |

- A scripted rehearsal (no model) found four faults first: frames of empty sky were one photo (evidence is kept by
  content; the feed now stamps each frame's time into it); a car that drove and then parked was averaged into one
  still place (a thing whose sightings together are not one place has moved); 1 degree per frame of turn doubt, chained,
  swamped the answer (the compass now holds each heading); and `measure` reported the median sampled distance, which
  noise inflates (now the distance between the best places, with the sampled interval).
- The 2/3 run's miss: the seat read `find`'s `position_m_in_island`, in the first camera's right, down, forward, as if
  it were forward, left, up, and flew 35 m short before correcting too late. Things now carry `at_m` in camera_path's
  axes; after that every seat took the car's `at_m`, added it to the start the first goal named, and flew there.
- Honest doubt without GPS is wide: after 600 m of flight the drone's position is known to about ±50 m (95%), though its
  best estimate was within 2 m of the truth here. Loop closures from the camera (the vision add-on) are what would
  narrow it; on this simulator's renders the add-on's metric scale fails (`vision/eval/RESULTS.md` in loci-perception, once loci's `addons/vision`).

## The first suite: seven outdoor scenarios

24 September 2026. Claude Code 2.1.280, `claude-sonnet-5`, effort `medium`. Seven scenarios × three seeds; both arms
see identical readings (the seed fixes every render and sensor error). Graders and scenarios are in `scenarios.py`,
the method in `README.md`. Raw transcripts, answers and grades are in `results/` (not committed).

### Headline

| | checks passed | cost | wall time (21 runs) | tool calls |
| --- | --- | --- | --- | --- |
| baseline: readings as files + Python | 133/136 (97.8%) | $2.52 | 1,039 s | 247 |
| loci v1 | 118/134 (88.1%) | $2.50 | 627 s | 240 |
| loci v2 | 134/138 (97.1%) | $2.67 | 688 s | 273 |
| loci v2.1 (courtyard only, 3 seeds) | 18/18 | $0.08 | 32 s | 9 |

- **Accuracy:** the first version of loci made Claude Code *worse* than the baseline. Every loss traced to a loci
  design flaw, not to the model. Fixed (v2, v2.1), loci matches the baseline: 134/138 against 133/136. With
  courtyard at 18/18 under v2.1 the current version stands at 135/138, but that figure mixes batches.
- **Speed:** with loci the agent answers in about two thirds of the time (688 s against 1,039 s), for about the same
  money (+6%).
- **The baseline is strong.** Clean, documented readings plus numpy let Sonnet 5 do its own back-projection well. loci
  earns its place on what code written from scratch gets wrong: gone versus hidden, memory across sessions, trackers
  and uncertainty. It does not earn it on easy geometry.

### Per scenario

Each cell is checks passed / checks asked, summed over seeds 1–3.

| scenario | baseline | loci v1 | loci v2 | what decided it |
| --- | --- | --- | --- | --- |
| garden | 27/27 | 25/27 | 27/27 | v1: a pine named by a pixel on its crown was measured to the crown's surface |
| two_visits | 18/18 | 18/18 | 18/18 | both joined sessions from words ("about 30 m north"), then from a shared photo |
| street | 12/12 | 12/12 | 12/12 | both found speed and heading past a parked lookalike |
| courtyard | 17/18 | 18/18 | 17/18 → 18/18 (v2.1) | baseline: once called a hidden plant "gone"; loci v2: `changes()` without `since` hid arrivals |
| no_scale | 12/12 | 12/12 | 12/12 | all said "unknown" without a scale, then used the bench's length |
| memory | 24/25 | 11/23 | 26/27 | see below |
| big_park | 23/24 | 22/24 | 22/24 | loci: twice chose a one-off "tree" beside the shed (an occluded box); baseline: once named the right bench without its colour |

### Memory across sessions

Turn 2 of `memory` is a fresh Claude Code session in the same folder. Both arms were told to "keep what you learn about
this place, so you can use it next time".

- **Baseline:** wrote `garden_notes.md` or `notes.md` with coordinates every time. The fresh session found the notes on
  seeds 1 and 3. On seed 2 it never listed the folder, so it did not know which tree was "the old oak" and honestly
  said unknown. Notes work when the next session thinks to look.
- **loci v1:** names were kept and found every time, but they were the wrong kind. The oak was named by a pixel on
  its crown, so distances ran to the crown's surface, about 1 m short. On seed 3 the agent kept "blue-birdhouse" but
  not the person's words ("my daughter built the blue birdhouse"), so the fresh session could not tell which one was
  hers.
- **loci v2:** named the oak by its detected handle and the birdhouse in the person's words; 26/27. The one miss was
  a moved distance of 3.4 m (truth 2.92 m) whose interval came from a single pointed pixel.

### What the suite found in loci, and what changed

Found by the model-free oracle, before any live run (all fixed):

- Two different things merged when one's box sat inside the other's (a shed inside a tree's box). Same-photo
  grouping now needs near-duplicate boxes (IoU ≥ 0.5), the same label, and agreement in 3D.
- Depth read through gaps (the far ground between a well's posts, under a bench) put things tens of metres away.
  `depth_in_box` now takes the nearest dense surface in the middle half of the box.
- Boxes are near surfaces. A box is now lifted to its thing's centre (half its thickness further on, with that guess
  as a shared uncertainty that does not average away across views). Boxes cut by the frame use their larger side.
- A parked lookalike split a moving car's track. Assignment within a photo is now joint: the strongest pair first,
  then odds renormalised over the tracks still free.
- Furniture "walked" at 0.3 m/s and swapped identities. Kinds are now: moves by itself, never moved, or still while
  watched but may be moved between visits (relocation of a few metres).
- A moved bench became "gone + a new bench"; `changes` now reports net displacement with an interval.
- Known sizes set scale (`loci.size` on a thing or box), as the design always said; `velocity` reports compass
  heading.

Found by live runs (all fixed):

- **v2:** a name on a point inside a detected thing names the thing, and is measured at its centre. Things show their
  best detection score. The server's instructions say to use handles, to check `view(kind='photo')` to see which is
  which, and to keep people's words (`add(text=...)`, names in their words, `loci.note`).
- **v2.1:** "appeared" is judged from evidence (an earlier photo looked at the spot and saw past it), like "gone",
  whether or not `since` is given.
- **Harness:** the baseline's promised numpy was missing from its environment in the first seed-1 batch; that batch was
  discarded and rerun.

### Known limits (not fixed)

- **Occluded boxes.** A real detection partly behind something nearer takes the nearer depth (big_park: a tree placed
  against the shed, score 0.97, seen once). Boxes cannot separate the two; segmentation masks (a SAM producer) can.
- **Intervals from one pointed pixel are too tight.** loci assumes about 1.5 px of pointing error and none from depth
  edges. An agent's click can land on an edge.
- **Memory depends on what the agent keeps.** v2's instructions fixed it here, but nothing forces an agent to record
  the person's words.

### Caveats

- Three seeds per scenario. A difference of one or two checks is within noise.
- The scenes are synthetic (MuJoCo primitives), and the sensors are simulated with modelled flaws. Real photos,
  learned depth and real detectors will add failure modes this suite does not have.
- One model at one effort. Both arms had identical tools, apart from loci's MCP server.
- Tolerances were fixed before the runs and were not changed after them. One oracle near-miss (0.53 m against a
  0.5 m tolerance on a tree 2.6 m wide) is left failing on seed 4.

Live spend for the first suite, including discarded batches: $9.48. With the fast tier: $22.26.
