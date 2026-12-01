# Continuous mapping: Opus follow-up

26 September 2026. Implements the user-endorsed investigation from `04594e5`. This report distinguishes
copy-only inference experiments, the one new agent session, and subsequent geometry work.

## Changes to the agent loop

- The device records poses, camera intrinsics and capture times once, and tells the agent which claims exist.
  Native pose accuracy is unknown. Translation sigma 0.35 m is an explicit replay assumption; direct-pose
  rotation uncertainty remains unsupported.
- Depth carries exploratory relative sigma 0.3 and separately declared provisional reliability 0.5, capped
  below agents. These numbers are assumptions informed by same-scene exploration, not independent calibration.
  Missing depth sigma has a disclosed cautious 0.5 fallback. Tools without a reliability basis remain shadowed.
- Sightings use short category labels; descriptions use notes. A grounded rough position with a stated sigma
  is explicitly allowed in MCP guidance.
- Trials default to the same 20-photo prefix without a deadline. Time and usage are outcomes. The selected plan
  is durable before setup; missing results stay visible. Native stdout/stderr are retained during execution.
- Known head categories are matched conservatively. Explicit plural groups receive separate pixel-supported
  category coverage, not fabricated instance identities. Original reports are never overwritten.

## Copy-only depth adoption

Reusing Sol's original processed observations, append explicit depth sigma 0.3 and trust 0.5 on a copy:

| Outcome | Before | After |
| --- | ---: | ---: |
| Derived entities, including candidates | 66 | 31 |
| Metric object positions | 0 | 27 |

All original ledger, config and registered evidence hashes match before/after. No LLM, processor or download ran.
The nearest-category diagnostic finds nine matches at median 0.66 m point-to-box distance, with eight radii
intersecting their selected boxes. Matching is many-to-one and descriptive: these are not object-centre
calibration or identity scores. Opus used trust 0.7 and obtained different counts; this reproduces the useful
adoption mechanism below agent trust, not every original numerical result.

Artifacts: `e2e/results/opus-followup/sol-depth-adoption/report.json`, `copy_depth_diagnostic.py`, and
`investigation-notes.md`. These local artifacts are ignored by Git and must be preserved separately.

## One new live agent session

GPT-6 Sol **high**, Codex, metadata rung, same first 20 prepared ARKitScenes photos from capture `42446103`.
The mission was **Map this environment**. One invocation and one continuous native session; no retries,
deadline, image processing, model downloads or additional live matrix.

| Outcome | Observed |
| --- | --- |
| Photos delivered / acknowledged | 20 / 20 |
| Completion | Feed exhausted normally in 334.05 s |
| Native session | `01a0dfec-4c23-74f2-ba6f-67c53ec6e8ec` |
| Transcript | 2,181,250 bytes retained; parsed without error |
| Agent observations | 66 sightings, 19 same-as claims, one relabel and one retraction |
| Device readings | 20 each: pose, camera and clock; no agent pose transcription |
| Pre-triangulation map | 47 confirmed entities, zero metric object positions |
| Individual/category coverage | 6 of 20 relevant annotated objects; no group credit |
| Identity diagnostic | 2 high-confidence flags among 35 checked relationships; 103 unchecked |
| Reported tokens | 2,247,739 input (2,177,280 cached), 13,126 output; dollar cost unavailable |

The old first-photo stall did not recur. Its original cause remains unknown because its transcript was lost.
This successful rerun does not establish that any one prompt or feed change caused recovery. Label matching
remains incomplete for unknown descriptive categories; identity flags depend on the evaluator's pixel matches.
A single cell establishes neither a model ranking nor uncertainty calibration.

The transcript records 21 feed calls (the final call acknowledges photo 20), 25 claim calls, one view, one query
and one retraction. The agent received images sequentially and could not steer or skip the robot's route.

Artifacts: `e2e/results/opus-followup/trials/plan.json`, `summary.json`, `mapping-report.json` and
`gpt-6-sol-high-metadata/{result.json,events.jsonl,transcript.jsonl,place,mapping-world.html}`.
The pre-triangulation report is retained unchanged.

## Conditional triangulation

The derived geometry layer can use accepted explicit `same_as` links between box sightings, supplied exact camera
intrinsics and metric camera poses. It selects a useful camera pair and checks the intersection against every
linked box in that stationary interval. Depth and explicit positions retain precedence. The agent supplies
identity; triangulation does not write claims or independently confirm the identity it assumes.

Repeated sightings share one estimate and its error. Results expose supporting claims, the identity and stationary
conditions, assumed box-centre/shape uncertainty and the unsupported direct-pose rotation error. Furniture needs
known times within a watched interval; self-movers and fitted/registered camera paths remain unsupported.
Separate conditional estimates leave an unwatched gap. These intervals are not empirically calibrated centroid
coverage.

Regrading the **same 20-photo session**, without another agent or processor call:

| Outcome | Before geometry | After geometry |
| --- | ---: | ---: |
| Confirmed entities | 47 | 47 |
| Entities with metric placement | 0 | 8 (3 placed, 5 last seen) |
| Matched relevant annotated objects | 6 / 20 | 8 / 20 |
| Matched metric positions | 0 | 3 |
| Median matched centre error | unavailable | 1.34 m |
| Matched position radii holding truth | unavailable | 3 / 3 |
| Median stated radius, all positioned entities | unavailable | 2.96 m (8 entities) |

The eight positions are a table, television, chair, speaker, window, sofa, air conditioner and counter. Doubt is
wide: radii range from 0.91 to 5.71 m. Thirty-nine entities remain without a metric placement. Geometry changes
which annotations the matcher selects; the agent's observations and identity answers did not change. Matching
requires a compatible category and at most 2 m centre separation when a position exists. Thus the three matched
errors and 3/3 coverage are a selected, tiny subset, not evidence of global accuracy or calibrated 95% coverage.
The report's legacy `metric_positions` field counts **matched** positions (3); the snapshot has 8 positioned entities.
All **138 saved identity answers are identical** before/after geometry. The two high-confidence identity flags
among 35 checked relationships remain, with 103 unchecked.

Fresh artifacts: `e2e/results/opus-followup/triangulated-regrade/`, including per-trial snapshot, world page and
grade; `comparison.json` records the before/after populations, and `source-preservation.json` verifies
**43 record files and 17 original trial/report artifacts unchanged**.
The original ledger, configuration, evidence, transcript and pre-geometry grades are preserved. The human preview
is `gpt-6-sol-high-metadata/mapping-world.html` in the regrade directory.

## Validation and remaining limits

The feed/runner/grader scope had one fresh independent review and one repair pass. Two P2 findings—missing
interrupted cells and unconditional pose guidance in raw trials—were repaired. Delivered checks:
**1,623 passed, 11 expected failures; Ruff clean**. The model-free room oracle passed 6/7, retaining its known
unsupported relative-distance answer. Original review and candidate/delivered hashes live in
`e2e/results/opus-followup/`.

The separate geometry candidate passed **1,652 units / 11 existing expected failures** and Ruff. Its full rendered
suite returned **239 passed / 7 expected failures / 3 hard failures**: the same previously recorded rooms direction
and two watched-car presence failures. Expectations were not weakened. Independent review found four defects in
consumer boundaries: `same` reusing conditional geometry as identity evidence, raw-region temporal support,
fallback velocity and historical position provenance. All four were repaired in one pass. The delivered state
has **1,667 unit passes / 11 existing expected failures in 47.12 s; Ruff clean**. The affected geometry/identity/time
selection passed 230 with 3 existing expected failures; 44 focused triangulation checks pass, including 15 review
regressions. Original and delivered probe outputs are separate. There was no second independent review; the
rendered result above belongs to the reviewed candidate, while required units and affected checks cover repairs.
The immutable original review, probes and 48-file before/after hash checks are retained beside results.

General depth-inspection queries, typed-tool redesign and write feedback remain deferred as recommended.
