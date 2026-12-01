# Grader v5: last_seen coverage, home `seen`, the choice leak check

Lane G of the next-steps plan, with the review's four fixes. Numbers and question ids only: no ARKitScenes pixels, depth,
boxes or annotation data are kept here, and nothing under `e2e/results/` is in git. Free measurements (no model calls).

| file | holds |
| --- | --- |
| `regrade.md`, `regrade.json` | every old T2 round re-graded with the new last_seen coverage (`mission_probe grade --into`) |
| `calibration.json` | the home `seen` calibration: recorded and unrecorded entries either side of every 0.25% step |
| `package-diff.json` | home packages v4 (`packages-v4`) against `packages-v5`: files, entries, question ids that moved |
| `t0.json` | T0 (40 keyframes, `ideal` and `all`, seed 0, 2 workers) on the home packages, v4 against v5 |

## 1. last_seen coverage

The rule (`mission_score.score`): the answer's interval is widened by `dt` on each side and tested in floored elapsed time, as
the score is judged: `max(cp - (high + dt), floor) <= max(cp - truth, floor) <= max(cp - (low - dt), floor)`. `dt` is the
larger of the actual gaps from the truth's keyframe to its neighbours (`keyframe_gap_s`, set by `mission_package.load`), not
the package's median gap, which is the score's floor; keyframes are not evenly spaced (five homes have gaps above their
median, up to 3.715 s against 3.599 s, and the medium round's 1.316 s against 1.3 s flagged a point answer exactly on the
previous keyframe). Scores do not change. Coverage and the confidently-wrong flag do.

The planned rule alone (floored time, no tolerance) cleared only 2 answers of Haiku v3 and nothing else: the medium round's
six flagged answers are all home-47333452 `last_seen-39-1` (truth 38.401 s, checkpoint 51.595 s), answered 37.085 [36.5, 37.6],
the previous keyframe, 13 s of elapsed time, far above the floor.

| round | packages graded on | calls | last_seen rows | flagged before | flagged after | score changes | cleared | newly flagged | floor-only rule: cleared |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| t2-haiku-v3 | packages-v3 | 547 | 99 | 35 | 25 | 0 | 10 | 0 | 2 |
| t2-sonnet-v3 | packages-v3 | 550 | 99 | 7 | 5 | 0 | 2 | 0 | 0 |
| t2-sonnet-medium | the plan's packages (home v4) | 928 | 168 | 15 | 9 | 0 | 6 | 0 | 0 |
| t2-haiku-v2 | packages-v2 car + current home | 536 | 101 | 44 | 31 | 0 | 13 | 0 | 0 |
| t2-sonnet-v2 | packages-v2 car + current home | 536 | 101 | 15 | 12 | 0 | 3 (4 coverage changes) | 0 | 0 |

- The v3 plans record `.../packages`, a folder since rebuilt, so v3 was graded on `packages-v3` (`grade --packages`); v2 on
  `packages-v2` car plus the current home packages (packages-v2 holds no home). Zero score changes in every round confirms
  each folder is the round's own. t2-haiku and t2-haiku-s were not re-graded (t2-haiku has no grades; t2-haiku-s names
  questions that neither the plan's folder nor the v2 set holds, and no other folder was tried).
- The six cleared in the medium round: `last_seen-39-1` under loci:plain, header, digest, header+digest, bare:plain, log:plain.
- A call is graded only on the question it asked: `grade` compares the plan's frozen question hash (text, options, checkpoint,
  truth; plans made from now on carry it) or, for older plans, the question text against message.json, and refuses with
  `question_changed` on any mismatch. Grading the medium round on `packages-v5` is refused (28 calls ask a question v5 no
  longer holds); before this check it silently moved 26 scores.
- The round's own files were never written: re-grades went to a scratch folder (never the round or a folder inside it, never
  one holding grades or summaries), `changes.json` lists each change.

## 2. Home `seen`

Calibration (`mission_home_calibrate`): 1,327 visibility entries (frame, object) in the 11 home packages are visible by
Apple's rule; 795 are recorded by an agent sighting (IoU >= 0.3) on the Sonnet 5.5 medium plain tapes or the Sonnet high v3
plain tapes (724 and 766 alone). A = the largest 0.25% step of the image at which >= 95% of the recorded entries reach it:
**1.5%** (union), **1.75% for the medium stores alone**, 1.5% (v3 alone). The calibration is in-sample for the medium stores
(the medium round's own tapes set the rule its questions are then graded with).

| A (share of image) | recorded at or above / below | unrecorded at or above / below |
| --- | --- | --- |
| 0.25% | 795 / 0 | 495 / 37 |
| 1.0% | 776 / 19 | 375 / 157 |
| **1.5%** | **758 / 37** | **324 / 208** |
| 2.0% | 746 / 49 | 282 / 250 |
| 2.5% | 723 / 72 | 251 / 281 |

Other single features at their own 95% step, for the record (recorded below / unrecorded above): depth points 320 (39 / 324),
shorter box side 19 px (33 / 312), longer side 38 px (38 / 341). None separates better than area.

`packages-v5` (11 homes rebuilt from the raw captures with `--previous packages-v4`; the 10 car packages copied unchanged):
frames, images and visibility boxes are byte-identical to v4, only `seen`, notes and `extra.seen_area` are new. 245 of 1,327
visible entries (18%) are not seen. All 11 pass `mission_home.validate`.

- **Ids.** Generated ids are numbered by position, so a rebuild moved them (the refrigerator was `last_seen-39-1`, then `-39-0`).
  v5 is built with `stable_ids`: an unchanged question keeps its v4 id, any other gets the lowest number never used, and a
  dropped id stays retired. No id names two questions: 0 ids reused.
- **Questions:** 321 -> 319. 313 are the same id, text and truth (220 VSI rows, 93 generated); 8 v4 questions are not in v5
  and 6 are new. **No kept question's truth changed**, and none was re-asked with a new truth.
- **Why the 8 dropped** (`package-diff.json` lists them): dropping unseen slivers changes which things are eligible and the
  seeded pick of three per checkpoint then picks others (7 last_seen / distance_now), and one count: home-45662924
  `count-19-0` kept its text with truth 6 in v4 but a sixth chair is visible with 483 depth points and a box of 1.32% of the
  image, not seen. Whether it was counted is unknown, so a count with a visible-but-not-seen instance is now not asked
  (the honest option; the first v5 build kept the question with truth 5, which was wrong to ask).
- **VSI rows:** 220, none changed beyond metadata. `seen_kinds` (what T2's `answerable` reads) now counts seen instances: 44
  rows changed it, and `maybe_kinds` (instances not seen are counted there now) changed on 32. The rows a T2 plan asks fall
  from 199 to 182 (the rows about things only ever a sliver). This extends the plan, which named only the generated truths.
- **G-G2: the bed is not fixed.** In home-47333452 the bed's last two sightings (keyframes 27 and 28) cover 3.7% and 3.2% of the
  image, so they are seen under A = 1.5% and its last_seen truth stays 37.085 s. No Sonnet tape recorded either, and the frames
  arm still answers keyframe 24. A 19 px shorter-side rule would drop keyframe 28 and leave 27: still not 24. The `after 39`
  bed question (`last_seen-39-0`) is not asked in v5 only because the re-pick chose other things; `last_seen-19-0` (23.89 s)
  is unchanged.

## 3. T0 on the home packages, v4 against v5

`ideal` and `all`, 40 keyframes, seed 0, with the final code on both. The T0 writer writes only seen entries (as it always did
when a flag exists), so on v5 it no longer writes the slivers. "answerable" is T2's own filter, per package version.

| | v4 ideal | v5 ideal | v4 all | v5 all |
| --- | --- | --- | --- | --- |
| all questions | 0.800 (n 321) | 0.711 (n 319) | 0.674 | 0.538 |
| answerable questions | 0.907 (n 199) | 0.900 (n 182) | 0.751 | 0.685 |
| confidently wrong, answerable | 0.010 | 0.022 | 0.045 | 0.039 |

The all-questions drop is the VSI rows about things only ever a sliver, which v5 still holds and no writer can answer. On
answerable rows the `ideal` drop is 0.007: last_seen 0.946 -> 0.949 (all), distance_now 0.973 -> 0.974 (ideal), generated count
0.761 -> 0.729 (ideal, n 18 -> 17). VSI counting at `ideal` falls 0.96 -> 0.70 on its five answerable rows: the VSI truth counts
every annotated chair, and some are now seen only as slivers (`t0.json` has every family).

## 4. Choice leak check

`mission_report.gates` compares a choice family's floor with `max(chance, majority)` and calls it a leak only when the floor
beats that by 0.10 **and** a one-sided binomial test at that rate gives p < 0.05: luck at that n must be a poor explanation.
Heading's truths are 11 of 14 "away" and looked_back's 13 B / 7 A over all car packages (the plan's counts), so a floor that
always answers the commonest truth scores about 0.79 and 0.65 with no leak. A floor 4 of 4 right at 0.786 has p = 0.38 (no
evidence of a leak); 14 of 14 has p = 0.034 (a leak). Numbers keep the margin test. Not re-measured on a paid floor arm.
