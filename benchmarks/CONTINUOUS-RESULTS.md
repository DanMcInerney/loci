# Continuous room mapping: first live ladder

26 September 2026. Six real Codex agents ran concurrently for 300 seconds each, starting at
21:17:39.424 UTC. Five wrote observations; one made no progress beyond receiving its first image.
The resulting records contain partial semantic memories and some camera paths, but **no metric object
positions**. This is exploratory evidence about how agents use loci, not a model ranking or a calibrated
accuracy result.

## What ran

Each trial invoked Codex once, with one ongoing native session and its own loci store. The mission was
**Map this environment**. The simulated robot followed a fixed recorded route; the agent could neither
steer nor select, skip or reorder viewpoints. After processing a photo, it acknowledged that observation
to receive the next queued photo. This is delivery backpressure, not a movement command. Recorded capture
time remains separate from agent processing time. The loop follows nervelet's pattern; it does not run
the nervelet package.

All trials used the same ordered sample of 60 photos from downloaded ARKitScenes capture `42446103`.
The 256 × 192 pixels were preserved, including their original orientation. Neutral frame markers prevent
identical captures from collapsing into one evidence ID; original image metadata was removed.

| Rung | Agent received |
| --- | --- |
| Photos only | One raw photo and its neutral evidence ID |
| Metadata | The same photo, capture time, camera intrinsics and native camera pose readings |
| Processing | The same inputs plus real MapAnything inferred depth, a depth preview and provenance |

Native pose accuracy is unknown. Readings remain evidence until the agent chooses to adopt them with
its own uncertainty. Depth is explicitly uncalibrated and shadowed by default. The processor saw only
the current image and its intrinsics; evaluator annotations, native depth and future images were excluded.
Preprocessing all 60 images used cached weights offline: 44.12 seconds total, including 12.00 seconds to
load the model; median inference was 0.345 seconds per image. These costs were outside the agent window.
No weights were downloaded. Grading used held-out native assets after execution, without another LLM.

## Saved work

| Model / effort | Inputs | Delivered / acknowledged photos | Sightings | Identity claims | Camera pose claims | Placed objects |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Luna / xhigh | Photos | 17 / 16 | 72 | 8 | 0 | 0 |
| Luna / xhigh | Metadata | 8 / 7 | 34 | 5 | 7 | 0 |
| Luna / xhigh | Processing | 11 / 10 | 43 | 0 | 6 | 0 |
| Sol / high | Photos | 20 / 19 | 86 | 28 | 0 | 0 |
| Sol / high | Metadata | 1 / 0 | 0 | 0 | 0 | 0 |
| Sol / high | Processing | 17 / 16 | 66 | 0 | 16 | 0 |

Counts describe claims, not correct identifications or distinct physical objects. The last delivered photo
may have partial work at the deadline. All six reached the time limit; process-tree shutdown completed
about 1.6 seconds later. Each had a separate record, agent working directory and feed event log.

The raw Sol run wrote 28 identity claims linking observations, whereas processed Sol wrote none. More
sightings therefore do not by themselves imply a more consistent map. No run wrote a retraction or a trust
override. Processed depth remained shadowed, and none of the agents supplied object ranges or positions.

## Two concrete examples

**Luna with photos only** recorded a first-frame “wooden floor” sighting at probability 0.96 and later
linked observations across views with uncertain identity claims. It acknowledged 16 photos. This establishes
that the agent saw evidence and used loci as semantic memory. It does not establish a metric reconstruction:
there were no camera pose or object position claims.

**Sol with processing** recorded a first-frame “wood floor” at 0.98 and “interior doorway” at 0.90. It
adopted 16 native camera poses with its own 0.35 m sigma. Its “gray sofa” hypothesis has canonical kind
`sofa`, but querying its place even at its actual last-seen time returns unknown because no trusted range
or position accompanies its sighting. Camera trajectory information alone did not place the sofa in space.
The supplied uncalibrated depth did not automatically become trusted geometry.

These are observations of saved claims, not claims about the agent's private reasoning. Confidence numbers
are agent assertions; they have not been shown to match empirical error rates.

## Limits and findings

- Sol with metadata received one photo, acknowledged none and wrote no agent claims. Preserve this failed
  progression as part of the six trials; its cause is unknown.
- The existing Windows timeout handler discarded buffered CLI output. All six original transcripts are
  empty, so native session IDs and token totals are unavailable. Dollar cost is also unknown. The databases
  and feed event logs survived. Each runner made exactly one invocation; a separate model-free native CLI
  probe verified that two successive MCP images become vision input in one session. That probe does not
  recover missing live transcripts.
- The timeout capture bug is fixed for future runs. Before the fix, three regressions failed, including
  a real Windows subprocess; after it, all three passed within 71 affected checks. No paid rerun was made,
  and no historical transcript or result was changed.
- The all-six shared acknowledged prefix is zero because of the stalled trial. A six-way comparison after
  equal completed evidence is unavailable. Final maps also cover different route prefixes.
- The annotation matcher expects literal labels and misses descriptive labels such as “gray sofa” even
  when the entity kind is `sofa`. Its 0–2 matches per run are not reliable overall perception accuracy scores.
  The original grades are retained. Tiny matched-only label calibration populations, with normalized label
  distributions, do not establish uncertainty calibration.
- Zero placed objects means metric position accuracy and interval coverage are unavailable. It is a useful
  finding about the agent/tool interaction, not a reason to invent placements or demand perfect maps.

The next useful change is a small, inspectable path from a sighting to a tentative range: show the agent
what raw evidence and fallible depth support, let it choose its uncertainty, and preserve attribution and
revision. Evaluation should match canonical categories without losing descriptive labels and score identity
consistency on a fixed observed population. These are follow-up directions, not implemented changes or claims
of improved quality. More paid runs are needed before comparing models or calibration.

## Artifacts

Local ignored artifacts live in `e2e/results/continuous-mapping/`: prepared manifests and processor reports,
offline native probes, original review and reproductions, delivered checks, and the six `trials/` stores.
`trials/index.html` links each saved world view. `record-audit.json` records the counts above;
`mapping-report.json` retains the original automated grades. `events.jsonl` records delivered/acknowledged
photos and ledger cutoffs per trial. Empty original transcripts remain empty.

The independent joined review found three boundary defects, repaired in one pass: unsupported pose precision,
cross-rung input validation, and custom dataset-root handling. Required full checks and subsequent narrow
timeout-regression outcomes are recorded in FINDINGS.md. No second review or extra paid trial was run.
