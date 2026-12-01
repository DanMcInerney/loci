# E5/E6 bounded protocol repair and fresh physical validation

27 September 2026. The independent mission protocol review found four grading/lifecycle defects and
incomplete source provenance. One bounded repair pass addressed them. There was no second independent
review. Core library files remained frozen throughout this mission repair. Original v1/v2 artifacts
and reports are preserved unchanged.

## Repaired contracts

- Execution/oracle status is finalized after runtime and simulator cleanup. Simulator run errors,
  controller errors, premature duration and cleanup failures force failure. Each cleanup and artifact
  write is attempted independently; partial population and result files survive cleanup exceptions.
  Failed-run metrics stop at the observed simulator time, never the unexecuted requested endpoint.
- Reacquisition preserves the earliest unresolved loss through wrong-target recoveries and subsequent
  losses. Correct target recovery closes that original gap; otherwise it remains censored.
- Red-drone oracles require `oracle_follow_viable`: positive measured post-find follow compliance over
  a positive duration. This only establishes controller viability; it is not the live >=80%-of-oracle
  acceptance criterion. E5 does not inherit a 10-metre following requirement.
- `without_usable_target_s` now covers the full observed mission, including pre-find search.
  `mission_denominator_s` names its population. Post-find denominators and unusable time are separately
  retained. Fragmentation is groups per matched mission-target truth object (ideal 1); extra groups are
  separately named, and an unmatched target reports null fragmentation rather than zero.
- Each result embeds SHA256s for all mission_interface modules plus red_drone_scene, mission_cases,
  mission_sim, mission_checks and mission_loop. Each run also has runtime-provenance.json, captured from
  the unchanged actual interpreter and installed sources during this concurrent execution batch.

## Validation

Final focused regression suite: **25 passed in 0.98 s** using the actual nervelet environment; Ruff
passed. The tests reproduce simulator termination at 3/8 s, with and without a reported run error;
controller failure after full duration; independent and combined cleanup failures; preservation of
artifacts even when loop stopping and place closing fail; unresolved loss t1/wrong recovery t2/loss
t3/correct recovery t4 (3 s); censored recovery; 99 s search in a 100 s mission; null and multiple-group
fragmentation; zero-follow red failure; and a clean completed control. Existing channel, actual
nervelet, pixel-stereo and sensor-only follow tests remain in the suite.

Intermediate checks are preserved in the task log: default environment 20 passed/1 skipped because
nervelet was unavailable there; actual environment 23 passed before adding silent-premature and clean
completion controls. Ruff identified one mutable test-class default, corrected before the final pass.
No failing test was weakened or converted to an expected failure.

## Fresh physical results

**8/8 runs, 52/52 oracle checks passed; zero execution/controller/cleanup errors; $0.** All requested
physical durations completed before status was accepted. Across these runs: 2,552 fixed forward-camera
acquisition samples, 4,512 retained images, and 1,670 distinct images delivered to scripted minds.

| Directory | Case/rung/seed | Policy | Observed seconds | Retained | Delivered | Wakes | Checks |
| --- | --- | --- | ---: | ---: | ---: | ---: | --- |
| look-floor-seed1 | E5 / R0 / 1 | every observation | 12 | 48 | 47 | 47 | 9/9 |
| look-floor-seed2 | E5 / R0 / 2 | every observation | 12 | 48 | 47 | 47 | 9/9 |
| look-tools-seed2 | E5 / R3 / 2 | every observation | 12 | 96 | 94 | 47 | 7/7 |
| red-floor-seed1 | E6 / R0 / 1 | every observation | 120 | 480 | 480 | 480 | 7/7 |
| red-r3-every-seed1 | E6 / R3 / 1 | every observation | 120 | 960 | 960 | 480 | 5/5 |
| red-r3-10s-seed1 | E6 / R3 / 1 | every 10 seconds | 120 | 960 | 24 | 12 | 5/5 |
| red-r3-events-seed1 | E6 / R3 / 1 | events only | 120 | 960 | 6 | 3 | 5/5 |
| red-r3-heartbeat-seed1 | E6 / R3 / 1 | events plus 30 s heartbeat | 120 | 960 | 12 | 6 | 5/5 |

E5: all three runs grade 49 forward-camera acquisitions. Find occurs at 0.252 s. The target is hidden
4.000–8.252 s, and reacquisition takes 4.252 s. Full-mission unusable time is **4.504/12 s**; post-find
unusable time is **4.252/11.748 s**. Each run executes the planted hidden trajectory reversal and
resets the actual mind during the gap. Zero false oracle switches/joins; fragmentation 1.0, extra groups
0. The first reset frame can remain retained without a corresponding delivered observation.

E6: all five runs grade 481 forward-camera acquisitions. Find occurs at 0.252 s. The privileged route
controller remains within 7–13 m for **119.748/119.748 post-find seconds** (floating compliance
0.9999999999999999). The corner hides the drone 75.752–110.000 s, a **34.248 s** recovery interval.
Full-mission unusable time is **34.500/120 s**, including the initial 0.252 s search; post-find unusable
time is **34.248/119.748 s**. All physical losses are announced, with 0.108 s delay. Zero false oracle
switches/joins; fragmentation 1.0, extra groups 0. Each run captures 962 images across both cameras;
latency leaves the final two captures undelivered by the requested endpoint.

## Runtime and source provenance

Actual interpreter: `botyard/.venv/Scripts/python.exe`, Python 3.13.9. PYTHONPATH
selected this worktree's src, botyard src, and the worktree's .venv/Lib/site-packages. Installed botyard
0.1.0 is the existing editable checkout; nervelet 0.1.0 is pinned to
`d419d80a95b9a46bf99603b9c79895a562698aba`; MuJoCo 3.14.0 and MCP 2.2.0. No sibling source changed.

runtime-provenance.json includes individual hashes and combined hashes for 120 botyard Python source
files (`d6e5d7411e533b47ae3a07c611019eeae8b49292a9bbe7b62672a549b408e898`) and 38 nervelet Python source
files (`0756c565161dd2ea1bf820159ac7dbce6725f26ba895c55d025c57bcc57cb57b`). It is an explicitly captured
sidecar for this batch; the runner's own result embeds its local evaluation-source manifest.

## What these results do not establish

The physical renderer, rover, nervelet decisions and pixel processors actually run. The scripted mind
still receives perfect identity, and its route controller receives exact geometry including hidden
target position. Pixel stereo/detection/tracking outputs are not the oracle controller's input. The
frozen viability gate is therefore a privileged control ceiling, not autonomous perception or live
model acceptance. The model-free floor writes no metric claims and R0 writes no capture times.

No paid model, second independent model judgment, live E2-winner comparison, R2 suggestions on/off,
cheap/decent repeats, token-per-minute estimate, or quarter-token gate ran. Tokens remain null. R3 wake
reduction with unchanged retained evidence is a scheduling observation, not a claim of token savings
or model performance. This repair adds no live host integration. H1/H2/H10/H16/H17 live acceptance
remains unmeasured.
