# Handoff: continuous e2e results and the agent interface

Follow-up: the user subsequently endorsed Opus's investigation at `04594e5`. Current implementation scope and
validation are recorded in [OPUS-FOLLOWUP.md](benchmarks/OPUS-FOLLOWUP.md), at the top of [HANDOFF.md](HANDOFF.md)
and in [FINDINGS.md](FINDINGS.md). The original
results below remain historical; their five-minute deadline, manual pose adoption and shadow-only depth policy
are superseded by the fixed-prefix follow-up. The original saved stores and reports must be preserved.

Prepared 26 September 2026 for an agent continuing work on loci. This document is self-contained; it records
what ran, where the evidence lives, what remains uncertain, and recommended next work. The recommendations
are proposals, not implemented features or instructions to start more paid runs.

## Start here

- The original trials ran on Windows with PowerShell.
- Branch at handoff: `codex/interchangeable-e2e`.
- Latest implementation commit: `59a9820` — continuous mapping ladder and six live trials.
- Previous commit: `3dfba5d` — shared Codex/Claude controlling-agent adapters for the older suites.
- Read [README](README.md), [STORE](STORE.md),
  [DESIGN](DESIGN.md), then [VISION](VISION.md).
  Follow the repository's AGENTS instructions. VISION is the guide when intent is uncertain.
- Latest measured results: [CONTINUOUS-RESULTS.md](benchmarks/CONTINUOUS-RESULTS.md).
  Ongoing diagnosis and research: [FINDINGS.md](FINDINGS.md).
  [TESTING.md](TESTING.md) describes the testing contract.

The user's priority is useful best-effort world understanding and calibrated uncertainty. Simplicity and elegance
beat perfection and complexity. The LLM identifies objects, reasons about uncertain evidence and decides what
to record. Sensor processors supply fallible assistance. loci preserves evidence and attributed claims and
derives revisable beliefs; it must not silently turn a processor's output into ground truth.

Preserve the three layers: evidence is retained, claims are append-only, beliefs are derived/disposable.
Corrections append claims/retractions. Do not write a derived answer back as independent evidence.

## What the primary e2e actually does

The mission is **Map this environment**. A simulated robot follows a fixed recorded route. One agent session
receives one photo at a time and writes its interpretation into its own loci database. Once it finishes with
the current photo, it acknowledges that photo and receives the next queued observation. The acknowledgement
is delivery backpressure: it does not move the robot, select a viewpoint, skip frames or change capture times.

Each trial invokes Codex once and maintains that invocation throughout a 300-second window. Six trials start
together and run concurrently, with separate places, agent working directories and logs. This follows
nervelet's continuous observation-loop pattern; it does not execute the nervelet package. There is no fresh
agent invocation per photo, no per-photo resume, and no final question-answer quiz. The saved record is graded.

| Controlling model | Effort | Input rungs |
| --- | --- | --- |
| `gpt-6-luna` | `xhigh` | Raw photos; photos + metadata; photos + metadata + processing |
| `gpt-6-sol` | `high` | The same three rungs |

**Sol high is intentional:** it is the user's latest setting for this experiment, overriding earlier xhigh
requests. The current continuous runner fixes these six Codex profiles. Older runners use interchangeable
Codex/Claude adapters, but this new continuous CLI has no Claude selector and no single-arm selector yet.
Claude continuous behavior has not been tested. All six current arms use loci; this is not a loci-versus-no-loci
benefit comparison.

All rungs share 60 chronological samples from downloaded ARKitScenes room capture `42446103`. Original pixels
remain 256 × 192, including the capture's sideways orientation. PNGs remove original metadata and carry neutral
frame-index markers so identical captures remain distinguishable. Recorded observations span about 126.7 seconds;
the agent's five-minute processing window is a separate clock.

| Rung | What is delivered |
| --- | --- |
| `raw` | Original photo pixels, neutral ID and dimensions; no native sensor metadata |
| `metadata` | The same photo plus capture time, intrinsics and native camera pose readings |
| `processed` | The same metadata plus actual MapAnything inferred depth, a colored preview and provenance |

Native pose accuracy is unknown. The feed retains pose readings as evidence/notes without inventing a sigma;
an agent can adopt them through its own uncertain pose claims. Clock and camera metadata are already recorded.
MapAnything depth is explicitly uncalibrated and starts shadowed, so it does not automatically influence beliefs.

Processing ran offline on each current photo and its intrinsics only. It did not receive future images,
native poses, evaluator annotations or held-out LiDAR depth. All processing was prepared before the agent clock:
60 images took 44.12 seconds total, including 12.00 seconds to load the model, with 0.345-second median inference.
No weights were downloaded. The third rung tests available sensor assistance, not live onboard processing latency.

## Code and test locations

| File | Responsibility |
| --- | --- |
| [mapping_prepare.py](https://github.com/DanMcInerney/loci/blob/59a9820/src/loci/eval/mapping_prepare.py) | Select/re-encode the common photo sequence; separate raw/metadata/processed feeds and evaluator inputs |
| [mapping_depth.py](https://github.com/DanMcInerney/loci/blob/59a9820/addons/vision/eval/mapping_depth.py) | Persistent offline GPU worker performing real single-image MapAnything inference |
| [mapping_inputs.py](https://github.com/DanMcInerney/loci/blob/59a9820/src/loci/eval/mapping_inputs.py) | Preflight channel separation, ordered image equality, metadata, processing provenance and artifact hashes/shapes |
| [mapping_feed.py](https://github.com/DanMcInerney/loci/blob/59a9820/src/loci/eval/mapping_feed.py) | Ingest only the current frame, return images/readings, enforce acknowledgement and deadline, append feed events |
| [mapping_server.py](https://github.com/DanMcInerney/loci/blob/59a9820/src/loci/eval/mapping_server.py) | Ordinary loci MCP tools plus `next_photo`; text-only add, serialized calls, no native file/shell tools |
| [mapping_run.py](https://github.com/DanMcInerney/loci/blob/59a9820/src/loci/eval/mapping_run.py) | Six isolated stores, shared start barrier, fixed profiles, one invocation each, 300-second deadline, no retries |
| [mapping_grade.py](https://github.com/DanMcInerney/loci/blob/59a9820/src/loci/eval/mapping_grade.py) | Read-only saved-store grading, historical completed-prefix snapshots and world pages |
| [harness.py](https://github.com/DanMcInerney/loci/blob/59a9820/src/loci/eval/harness.py) | Shared native Codex/Claude command construction and transcript parsing |
| [live.py](https://github.com/DanMcInerney/loci/blob/59a9820/src/loci/eval/live.py) | Subprocess execution, timeout termination and transcript capture; Windows capture defect now repaired |
| [object_grading.py](https://github.com/DanMcInerney/loci/blob/59a9820/src/loci/eval/object_grading.py) | Object matching and geometry/identity metrics; literal-label limitations described below |
| [mcp_server.py](https://github.com/DanMcInerney/loci/blob/59a9820/src/loci/mcp_server.py) | Agent-facing tool schemas, descriptions and default instructions |

Model-free guards are [test_mapping_feed.py](https://github.com/DanMcInerney/loci/blob/59a9820/tests/eval/test_mapping_feed.py),
[test_mapping_run.py](https://github.com/DanMcInerney/loci/blob/59a9820/tests/eval/test_mapping_run.py),
[test_mapping_prepare.py](https://github.com/DanMcInerney/loci/blob/59a9820/tests/eval/test_mapping_prepare.py),
[test_mapping_grade.py](https://github.com/DanMcInerney/loci/blob/59a9820/tests/eval/test_mapping_grade.py) and
[test_live_timeout.py](https://github.com/DanMcInerney/loci/blob/59a9820/tests/eval/test_live_timeout.py).
They use fake agents/processors except for the timeout test's ordinary local Python subprocess. They make no paid calls.

The older [e2e/harness.py](https://github.com/DanMcInerney/loci/blob/59a9820/e2e/harness.py) rendered suite and
[eval/run.py](https://github.com/DanMcInerney/loci/blob/59a9820/src/loci/eval/run.py) real-data batch runner remain useful diagnostics.
The historical 30 synthetic-observation replays had 16 passes and 14 failures; they ran neither an LLM nor neural
processing. They are not this continuous product e2e. See [e2e/README.md](e2e/README.md).

## Data, saved artifacts and previews

**`e2e/results/` is ignored by Git. A code-only checkout does not contain
the paid records, prepared inputs or previews. Preserve these directories when switching or archiving work.**

- Dataset root: `~/.loci/benchmarks/arkitscenes-vsi`; capture under `raw/42446103`.
- Artifact root: `e2e/results/continuous-mapping`.
- Prepared inputs: `e2e/results/continuous-mapping/prepared`.
  Files: `raw.json`, `metadata.json`, `processed.json`; `grader-input.json` is evaluator-only and must not reach agents.
- Trial root: `e2e/results/continuous-mapping/trials`.
- Six trial directories: `gpt-6-luna-xhigh-{raw,metadata,processed}` and `gpt-6-sol-high-{raw,metadata,processed}`.
- Each trial contains `place/` (evidence + ledger), `prompt.txt`, `events.jsonl`, `result.json`,
  `transcript.jsonl`, `mapping-snapshot.json`, `mapping-grade.json` and `mapping-world.html`.
- Aggregate files: `summary.json`, `record-audit.json`, original `mapping-report.json`/`.md`, readable `RESULTS.md`,
  and `index.html`. The record audit supplies the counts below; the automated grades retain their known limitations.
- Offline CLI/vision-input probe: `e2e/results/continuous-mapping/native_feed_probe.py`
  and `native-feed-probe-2/`. It used local canned model responses, not a paid model.
- Original independent review: `e2e/results/continuous-mapping/review/original-review.md`.
  Reproductions and repair checks are retained alongside it. Final full unit evidence is `unit-final.xml` in the artifact root.
- Preview: the six-trial index is `trials/index.html` in the artifact root.
  `trials/gpt-6-sol-high-processed/mapping-world.html` shows its camera path.
  The initial canvas was blank until the existing **F** fit control was pressed.
- Local processing runtime: `addons/vision/.venv/Scripts/python.exe`.
  Cached model: `$HF_HUB_CACHE/models--facebook--map-anything-apache/snapshots/00f9c245bbcb60522d1ed7f9e9d88462c6e3f38a`.

A saved place includes its complete evidence directory and SQLite state; if copying an active place, use a
consistent SQLite backup rather than copying only `ledger.sqlite` and overlooking a live WAL.

## Measured results and their limits

All six real trials started at `2026-09-26T21:17:39.424431Z`, reached their 300-second deadline, and finished
process-tree shutdown about 1.6 seconds later. Each saved store graded without a grading execution error.
That means the grader ran, not that the resulting map passed a quality threshold.

| Model / effort | Inputs | Delivered / acknowledged | Agent claims | Sightings | Same-identity claims | Camera pose claims | Metric object positions |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Luna / xhigh | Raw | 17 / 16 | 96 | 72 | 8 | 0 | 0 |
| Luna / xhigh | Metadata | 8 / 7 | 67 | 34 | 5 | 7 | 0 |
| Luna / xhigh | Processing | 11 / 10 | 71 | 43 | 0 | 6 | 0 |
| Sol / high | Raw | 20 / 19 | 152 | 86 | 28 | 0 | 0 |
| Sol / high | Metadata | 1 / 0 | 0 | 0 | 0 | 0 | 0 |
| Sol / high | Processing | 17 / 16 | 130 | 66 | 0 | 16 | 0 |

Five agents created partial semantic memories; some adopted camera trajectories. These counts are recorded
claims, not counts of correct or distinct physical objects. An acknowledged photo is the agent's completion
signal, not verified successful mapping. The last delivered photo may have partial work.

No agent wrote a `loci.position`, trust override or retraction. Inferred depth stayed shadowed. Luna adopted
camera poses with sigma 0.75 m in metadata and 1 m in processing; processed Sol used 0.35 m. Those are agent
assumptions, not measured calibration. Camera positions alone did not locate the observed furniture.

Example: raw Luna recorded a first-frame wooden-floor sighting with p=0.96. Processed Sol recorded wood floor
at p=0.98 and doorway at p=0.90, and later had a gray-sofa entity with canonical kind `sofa`. Querying that sofa
at its actual last-seen time still reported no place and requested a range/position. The sighting p describes
existence confidence, not an empirically calibrated label probability.

Three limits prevent a reliable model-quality/calibration conclusion:

1. **Original transcripts are empty.** The Windows timeout handler discarded the streams returned by its final
   `communicate()`. The fix now preserves stdout/stderr. All six original transcripts remain empty; native session
   IDs and token totals are unavailable, and dollar cost is unknown. Runner configuration/results establish one
   invocation per trial; the separate offline probe establishes native sequential image delivery in one session.
   It does not reconstruct the missing live traces. Sol metadata's first-photo stall remains unexplained.
2. **The matcher misses descriptive labels.** It requires annotation label keys such as `sofa`, so it can miss
   `gray sofa` even when the canonical entity kind is sofa. Its 0–2 matches per trial are not overall perception
   accuracy. Matched-only calibration on tiny normalized label distributions cannot establish calibrated doubt.
   Unmatched descriptions may also be outside the annotation taxonomy; do not automatically call them false positives.
3. **Completed evidence differs.** The common acknowledged prefix across all six is zero because Sol metadata
   completed none. The six-way matched-prefix comparison is unavailable. Different final route coverage and one
   run per cell do not establish a ranking or that adding a sensor improved/worsened quality on the same evidence.

## Interface diagnosis: confirmed facts versus hypotheses

**Confirmed:** the MCP-only agent cannot directly sample a shadowed depth array at a selected pixel/box.
It receives the colored preview, global percentiles and artifact references. `claims` gives the map ID;
`evidence` gives its path; raw photo viewing rejects non-image files. Native file/shell access is disabled.
An agent can explicitly adopt the depth or change producer trust and then query derived geometry, but this
requires changing beliefs before inspecting the exact local numerical reading.

**Confirmed:** [measure.py](src/loci/measure.py) defaults missing depth
`relative_sigma` to 0.02. Merely trusting this uncalibrated feed would activate an unsupported error assumption.
This did not affect the six trials because the depth stayed shadowed. Blanket trust is not the repair.

**Confirmed:** the MCP claim value and batch schemas are largely untyped, as are query args/kwargs. The query
description advertises the whole catalogue; guide discovery returns the whole vocabulary. A successful batch
returns run/claim IDs without a subject-to-entity mapping or placement feedback.

**Hypothesis:** these interface gaps and instructions emphasizing “Never invent coordinates” may have
discouraged tentative placement. Missing transcripts prevent assigning a causal explanation to any agent.
The existing [agent guide](docs/agents.md) already demonstrates uncertain positions
in a photo's camera frame; that example is not equivalently presented in MCP startup instructions.

## Recommended next work — proposed, not yet implemented

Keep the evidence/claim/belief model and the existing five main verbs. Improve their contracts in small steps.

1. **Inspect uncertain readings before adoption.** Add a read-only query such as
   `query(op="readings", subject="frame-17#box=80,40,190,150")`. It should inspect recorded artifacts directly,
   including shadowed/conflicting producers, without requiring spatial resolution or changing trust. Return
   region-specific numbers, sampling method, units, coordinate frame/alignment, valid coverage and source references.
   Pixel percentiles are sample spread, not an accuracy interval. Keep model scores, assumed uncertainty,
   measured calibration and current belief weight distinct. Require an explicit uncertainty assumption when an
   agent adopts an uncalibrated reading instead of silently manufacturing precision.
2. **Expose typed contracts and focused help.** Extend [answers.py](https://github.com/DanMcInerney/loci/blob/59a9820/src/loci/answers.py)
   and [vocabulary.py](https://github.com/DanMcInerney/loci/blob/59a9820/src/loci/vocabulary.py), the existing owners, with schema metadata.
   Generate MCP schemas and help from those definitions. Proposed named queries such as
   `query(op="at", subject="sofa-3", at="frame-17")` and topic help such as
   `view(kind="guide", topic="loci.position")` are not supported yet. Distinguish existence probability, label
   probabilities, spatial uncertainty and identity probability. Separate a category hypothesis from appearance
   description while retaining the agent's open vocabulary and extension claims.
3. **Return useful write feedback.** Keep atomic batches. Return accepted claim IDs with their canonical subjects;
   optionally return current sighting-to-entity mappings, placement state and concrete missing evidence. Reuse
   existing names/handles and resolver answers. A committed write must remain clearly committed if optional
   summary generation fails; avoid forcing expensive full-world resolution on every individual claim.
4. **Present each observation compactly.** Supply the raw image, available processing channels and what metadata
   is already recorded. Offer aligned previews/crops, local numbers and provenance detail on request. Depth,
   detection and motion should share selection/provenance conventions while keeping distinct numerical payloads.
   Preserve upstream dependency when the agent adopts a reading; copying it is not independent corroboration.
5. **Teach rough estimates and honest unknowns equally clearly.** Give short examples of a rough visual position,
   a fallible depth-assisted position and a sighting with unknown location. The agent chooses what the mission
   warrants. Qualitative descriptions, uncertain identity and useful partial maps also count as progress.
   Existing `loci.distance` is not a scalar range that automatically lifts an unplaced sighting; it currently
   constrains scale once endpoints are located. Add new geometry vocabulary only if observed use justifies it.
6. **Repair evaluation and compare interfaces.** Match canonical categories without discarding descriptions;
   evaluate confidence on a defensible population, including applicable incorrect hypotheses. Preserve failed
   trials and report unmatched/unknown cases. Compare old versus revised interfaces with the same model,
   recorded evidence, mission and budget before attributing differences to model strength. Measure useful
   answers, identity consistency, corrections, calibration, interaction cost and throughput. More coordinates
   alone are not success. A focused interface A/B requires runner configuration work; the current CLI runs six fixed arms.

Suggested first delivery: depth inspection + honest missing uncertainty, typed common contracts + focused
examples, and compact batch feedback. Keep deterministic inspection/arithmetic in tools and interpretation in
the controlling LLM. These are usability hypotheses to test, not a requirement to force every observation into 3D.

## Validation, commands and execution boundaries

The implementation had one joined independent review and one repair pass. Three findings were repaired:
unsupported pose precision, cross-rung input validation, and custom dataset-root grading. A later narrow Windows
capture fix had three failing regressions before repair, including a real subprocess, then 71 affected checks passed.
Final full model-free checks: **1,550 passed, 11 existing xfails, 125.58 s; Ruff clean**. These establish code
behavior, not model quality. No extra paid rerun followed the logging fix. The previous full rendered checkpoint
still had 239 passes, seven existing xfails and three hard failures; it was not rerun for this harness-only change.

From PowerShell in the repository root, using the existing synchronized environment:

```powershell
uv run --offline --no-sync pytest -q -n 4
uv run --offline --no-sync ruff check src tests e2e addons/vision/eval/mapping_depth.py

# Free preflight. The output destination must be new, even for this dry run.
uv run --offline --no-sync python -m loci.eval.mapping_run --prepared e2e/results/continuous-mapping/prepared --output e2e/results/continuous-mapping/trials-next --seconds 300 --dry-run
```

The prepared 60-photo feed already exists; reuse it to hold evidence constant. If a newly authorized task
requires regeneration, use `python -m loci.eval.mapping_prepare --output <new-prepared-directory>` with the
local vision runtime and cached weights. Options include `--root`, `--scene`, `--limit`, `--vision-python`
and `--model-path`. The old trial destination must never be reused or erased.

Only after a later task authorizes the paid experiment, replace `--dry-run` with `--allow-paid` and select a
new output directory. This launches all six profiles. There is a wall-time limit, not a dollar guarantee.
Grade the resulting new directory with:

```powershell
uv run --offline --no-sync python -m loci.eval.mapping_grade --prepared e2e/results/continuous-mapping/prepared --output e2e/results/continuous-mapping/trials-next
```

The grader writes derived reports/pages; preserve original reports before regrading old stores. The current
request was to prepare this handoff, not to begin more paid runs, download models or implement these proposals.
Record new experiments and failures in FINDINGS, new tests in TESTING, and accepted design decisions in
STORE §12 with the deciding rule: future-proof, simple, elegant.
