# Independent round-two paid-run observation

Static plan audit passed for R1a-v1, R2 wave one, R3 and R6. Plans and original/runtime source/asset hashes verified before result analysis. No model dispatch or source edits were performed by this observer.

The runner fixes Codex with Luna/xhigh or Sol/high, a fresh isolated agent directory, explicit MCP servers, no built-in file tools, strict configuration, ignored user configuration and rules, and disabled native shell/image/web/app/agent capabilities. Skills and project documents are disabled. Native apply_patch remains advertised but the read-only sandbox and never-approval policy reject mutation; this is an explicit retained limitation.

Question prompts contain public IDs and wording, not evaluator answers. R1 raw sessions can obtain only read-only memory text and unannotated raw photos through the question server. Memory-only mode also blocks photo/evidence/image paths in both advertised schemas and server call dispatch; records are opened read-only. The no-evidence trial has no MCP server. Probe packet identifiers are opaque, candidate references are neutral, and evaluator truth stays outside the agent working directory.

Caps include cached input and are enforced between batches using the approved reservations. Native aggregate usage is the accounting source; unknown input/output freezes admission. The final running batch can overrun, and dollar/image-token attribution is unavailable.

## R1a actual session

Only answerability-1 ran, on Sol/high. Native completion, result and budget agree: 342,277 total input = 310,144 cached + 32,133 uncached; 6,666 output; 224.711 seconds. The next 160,000 reservation exceeds the 57,723 remaining cap, so the retained experiment is pilot_incomplete and R1b is unavailable. This is a cap admission stop, not an answerability failure.

All 37 generated question IDs have a structured answer. The session used only 32 loci.view and 2 loci.query calls. Five initial raw-photo calls reused the evidence filenames returned by query(evidence), including their .png extensions, and received unknown_subject because those returned references failed to resolve. The agent recovered using the declared extensionless aliases and obtained all 20 intended frames. This was a product reference roundtrip defect, not an invented-name error. The 26 successful image events decode as complete base64 and their 20 distinct SHA-256 values exactly match all 20 frozen raw input images. No image event was truncated here, and no native shell, file, web, mutation or external tool call occurred. The brief came first. Six image re-reads are retained.

The single raw-session mean partial credit is 0.632432; its discriminative mean is 0.622222. These are descriptive grades, not instrument eligibility: the second raw repeat and no-evidence control were not run. Per-kind counts, per-question grades, tool calls and source hashes are retained in r1a-audit.json.

## R1 bank feasibility blocker

The frozen 37-question bank contains where 12, with 6, order 12, side 1, count 5 and present 1. Pilot selection requires three eligible questions of each discriminative kind. One side candidate cannot yield three side survivors even with perfect raw answers and the desired no-evidence result. This feasibility failure was detectable before any paid session and should have blocked instrument validation spending. The cap caused the observed runtime stop, but insufficient side candidates independently prevents this bank from validating R1a or enabling R1b. No further paid session on this frozen bank can repair it.

This observer made no source, bank, plan or run-artifact changes. A future implementation should guard minimum per-kind candidate counts at staging, and any scientifically changed question bank requires a new retained plan against the same shared step budget, without relaxing eligibility after observing responses.

## Actual probe batches

All four completed batches used only probes.probe_next and returned all eight journaled answers with valid syntax. Native turn.completed usage exactly equals session.json and run.json. No server-error replies, native shell/file/web/mutation calls, or external tool calls occurred. Public packets expose only opaque item/delivery IDs, position/phase, presentation text, answer schema and permitted retrieval results. Source truth is absent. Every native image event was complete base64 and exactly matched the frozen renderer's expected byte hash for that delivery.

| Set and batch | Variant/model | Answered | Frozen primary correct | Calls | Images | Total input | Cached | Uncached | Output | Seconds |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| R2 1 | V-easy / Luna xhigh | 8 | 8 | 10 | 27 | 463,651 | 412,544 | 51,107 | 5,986 | 128.119 |
| R3 1 | V-box / Luna xhigh | 8 | 6 | 9 | 8 | 140,895 | 117,888 | 23,007 | 5,934 | 172.487 |
| R3 2 | V-cells / Luna xhigh | 8 | 6 | 9 | 16 | 140,761 | 118,400 | 22,361 | 5,117 | 115.038 |
| R6 1 | V-loud / Luna xhigh | 8 | 0 (grader defect) | 22 | 0 | 473,966 | 418,304 | 55,662 | 4,685 | 121.274 |

R2's extra call re-served the first outstanding packet without an answer, explaining its 27 image events rather than 24. The partial 8/8 easy-control outcome cannot pass the full 40-item validity check or establish any presentation comparison. R2 first-batch native input exceeded its initial 100k reservation by 363,651; only 136,349 remains under the 600k cap. Another unseen variant's initial 100k reservation would mechanically fit, but the measured same-kind cost makes a large overrun foreseeable. An administrative conservative spending stop must be recorded as incomplete, not a failed hypothesis.

R3 uses the requested pixel and ruler-cell representations correctly; all eight box answers fit the original 256x192 image and state sigma_px. The schema offers optional sigma_px, so this is voluntary use without a prose request, not evidence that the capability was undisclosed. Original-image dimensions and per-item IoU/centre scores are preserved in the audit JSON.

The two R3 batches overlap on only 7 of the 40 planned primary pairs. Equal descriptive centre-hit counts of 6/8 therefore do not establish equality on paired populations. No 20-item retest cohort or Sol population has completed; the product decision remains unavailable.

## R6 returned-handle grading blocker

The public find response for the first query returns `entity: "couch-45da"`; the prompt requests the retrieved handle and gives a bare-handle example. The answer `{"handle":"couch-45da"}` is accepted as valid by the delivery validator. Frozen evaluator truth instead lists `entity:couch-45da`, and the scorer uses literal string equality. Six actually retrieved semantic handles are consequently marked wrong. Two additional answers are null misses. The frozen grade 0/8 is preserved, alongside a clearly separate sensitivity that removes only the optional `entity:` prefix on both sides, giving 6/8 within the measured two-call limit. This is a grading representation bug, not a six-answer model failure; the partial Luna/loud result cannot establish H5 for the unrun decent model or compare loud versus silent.

The audit script imports the frozen R2 runtime source shared by these plans, so later source repairs cannot silently change these original grades. No paid rerun is needed to demonstrate the handle-string mismatch.

## Prospective probe population feasibility

No analogous minimum-count impossibility was found in R2, R3 or R6. R2 has every required wave-one variant on the same 40 items and 20 matched V0/V1 repeats, with 25 ARKit/15 botyard, 10 new, 5 reset, 10 canaries and all three difficult cohorts in each wave. R3 has 40 primary items and 20 repeats for each form/model. R6 has 16 positive questions and 2 absent controls per arm/model. No duplicate cells were found within model/variant/sample. Botyard's 30 region marks are explicitly one-pixel simulator centres, not object extents; visual answerability remains a control requirement. Forty R3 observations reuse physical objects, and R2's reset shelf items are correlated. These limitations prevent interpreting nominal item-level tests as independent-scene generalization.

## Final observed population and cost

Five paid Codex sessions/batches completed with known usage and no per-step cap overrun: one R1 raw session, one R2 V-easy batch, two R3 form batches, and one R6 loud batch. Total input is 1,561,550, comprising 1,377,280 cached and 184,270 uncached; output is 28,388. Summed session duration is 761.629 seconds and is not elapsed wall time because runs overlapped. All 77 native image events matched expected frozen bytes. Native billed dollars are unavailable.

R1, R3 and R6 stopped before the next reservation could fit. R2 stopped administratively after measured same-kind cost made a large overrun foreseeable; ADMISSION-STOP.json retains that decision separately from frozen protocol metrics. Every experiment's original decision remains incomplete. R1b, R2 wave two, R7 and R8 are gated; no default may be inferred from these partial paid results.

Source repairs were authorized only after all these native sessions completed. This report covers original frozen source and artifacts, not a second review of later repairs. The R1 frozen source copy is retained in r1a-v1/runtime/src/loci with source-snapshot.json; each probe plan retains its own original runtime. The audit itself edited only paid-audit-v1.
