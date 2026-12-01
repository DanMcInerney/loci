# Agent interface implementation and experiments

27 September 2026. Based on Claude's proposal at `856224e5`, on the archived
fidelity foundation. Core implementation is present, but **E0 does not pass**.
The user subsequently authorized paid diagnostics using **Codex only**. E1 is
complete and meets its adapted numerical criteria; the room diagnostic finishes
without a qualifying ABC winner. Original H13's Claude-specific claim remains untested. Proposal §9.3
says E0 gates everything; its failed findings remain visible. The scripted and
physical oracle runs below incurred no external model charges. Codex dollar
usage is unavailable; native tokens are retained.

The [published evidence bundle](reports/agent-interface-2026-09-27/README.md)
includes final reports, plans, audits, detailed metrics and validation logs.
Original raw recordings remain in the local experiment archive.

## Implemented

- Bounded memory-first and delayed perception-first observation packets,
  last-write feedback, clean images plus separate ruler/reference images.
- Cursor-pinned, evidence-anchored reference replies and durable retries before
  belief resolution; explicit relative scale for qualitative same-view motion.
- Five MCP verbs with instructions/descriptions below 2,048 characters;
  progressive help, typed per-op schemas, topic guides, optional skill/hook recipe.
- Loud retrieval misses, unique-label subjects, attributed kind membership and
  flight physics, Unicode vocabulary, opt-in neutral unknown-label scoring.
- Compact row renderer, conditional ego/topology, viewpoint suggestions and
  trusted ranked diffs; `loci changes PLACE --since CURSOR`.
- Mapping write/ack/next adapter and experiment scaffolding, separate from core
  memory. No host skill was installed or sibling source modified.

The record remains append-only. Eight independent core review findings were
repaired in one pass; [original review](../../INTERFACE-REVIEW.md).

## Validation

Unchanged archived baseline (Windows Python 3.13.9):

- Units: **1,955 passed, 10 skipped, 11 expected failures**, 142.81 s.
- Rendered: **239 passed, three failed, two skipped, seven expected failures**,
  342.52 s. Existing failures: rooms measurement seed 3, and seed-1 lookalike
  T2/T3 acceptance cases.

Delivered core: **1,639 passed, 11 expected failures**, 116.52 s. Evaluator
units: **567 passed, 11 optional skips**, 25.51 s. Together these cover the
complete ordinary unit population: **2,206 passed**, eleven expected failures
and eleven optional skips. Whole-tree Ruff passes. Final architecture, generated
docs and new E0 integration contracts: **nine passed**, 3.05 s.
All mission test modules plus actual mission e2e checks: **111 passed**, no
skips, 82.45 s, in the installed botyard/nervelet environment. This separate
runtime population overlaps some ordinary pure tests and is not added to 2,206.
Delivered rendered validation: **239 passed, three failed, two skipped, seven
expected failures**, 354.72 s. All 251 per-case outcomes match baseline exactly;
`rendered-comparison.json` records the comparison. Original seven candidate unit failures
remain in JUnit. No legacy tolerances or failure expectations changed.
Artifacts: `e2e/results/interface/*units.xml` and `*rendered.xml`.

After the Codex follow-up, the entire default unit suite passes in one command:
**2,239 passed, eleven optional skips, eleven expected failures**, 54.52 s.
JUnit: `delivered-codex-followup-units.xml`. Whole-tree Ruff and four architecture
checks pass. The earlier duplicate-basename collection collision is repaired.

After the guide omission found in paid transcripts is repaired, the final
default suite passes **2,243 tests, eleven skips and eleven expected failures**,
69.85 s. Whole-tree Ruff passes. JUnit: `delivered-schema-guide-units.xml`.
The paid experiments used their frozen pre-repair source; the help repair has
model-free validation only. Generated reference and four regressions accompany it.

The compact renderer's read-only twenty-thing patrol probe yields 3,616
characters versus 19,604 concise JSON and 77,030 full JSON. These are character
counts, not provider tokens or an accuracy comparison. Rows are an available
renderer; default MCP answers remain JSON. The proposal's broader H8 format
comparison and large-output transport change remain unevaluated.

## E0 scripted trials

The repaired protocol ran **14 trials**, twenty observations each, two repeats.
Runtime source hashes stayed fixed; summed trial time 34.58 s. Policy correctness
q is scripted, not measured model recognition.

| Order | q | Fragmentation, two repeats | Confident false joins, two repeats |
| --- | ---: | --- | --- |
| Label afresh | — | 15.5 / 15.5 | 0 / 0 |
| Memory first | 1.0 | 1 / 1 | 0 / 0 |
| Memory first | 0.9 | 3.5 / 2.75 | 3 / 1 |
| Memory first | 0.7 | 6.25 / 5.25 | 6 / 5 |
| Perception first | 1.0 | 1 / 1 | 0 / 0 |
| Perception first | 0.9 | 3 / 2.75 | 4 / 2 |
| Perception first | 0.7 | 4.75 / 4.5 | 5 / 4 |

Hints reduce fragmentation, but noisy hints cause confident false joins.
Belief repeat-agreement does not consistently exceed claim agreement or grow
with evidence. Final perception-first q=0.7 claim B³ F1 is 0.6748 versus belief
0.6433. Perfect policies and one noisy checkpoint reach a mathematical ceiling:
strict superiority is impossible there. Those are not hypothesis passes.
Five/twenty-frame populations differ, limiting causal growth claims.

Every packet trial delivers **62/62** sighting receipts across twenty runs.
Calls/observation are 1 / 2.05 / 2.1 for labels / memory / perception; these
standalone view/write trials do not test combined-feed H3 call savings.

The original identical-pixel swap still produces two confident wrong joins and
zero questions. Review established that its only distinguishing identity facts
are hidden: no resolver can selectively detect that swap from identical evidence.
Its gate remains failed. Separate probes pass **2/2 ambiguous pairs** with
explicit claim-only support, and **2/2 observable contradictions** refused and
surfaced. Supplementary diagnostics do not replace original acceptance criteria.

Artifacts: `e2e/results/interface/e0-twins-repaired-v3/results.md`, JSON,
stores, transcripts, checkpoints and source snapshot. Original v2 is preserved.
Core and evaluator both changed between versions, so differences cannot be
attributed solely to metric repairs. Focused repaired tests: 22 passed, Ruff clean.

## E0d neutral labels

**18 frozen paired cases** completed with equal retained records in both arms.
Keep `resolver.neutral_unknown_labels` **false by default**.

| Rooms seed | Confident false joins, conservative → neutral | Fragmentation | B³ F1 | Raw query grades |
| --- | --- | --- | --- | --- |
| 1 | 3 → 11 | 1.750 → 3.833 | 0.776 → 0.370 | 6/7 → 2/7 |
| 2 | 4 → 7 | 1.846 → 2.846 | 0.803 → 0.560 | 4/7 → 3/7 |

All sixteen lookalike cases have worse fragmentation; ten have more confident
false joins, none fewer. Independent review reproduced metrics, verified 134
source hashes, 3,450 record-file hashes and 38,088 claim rows, and found no
evaluator identity names/handles. No actionable validity finding; five frozen
regression tests passed. Two conditional query populations differ and are
disclosed without comparing their totals as equivalent tests.

This tests inference from simulated observations on rendered scenes, not agent
or neural perception accuracy. Report:
`e2e/results/interface/neutral-20260927-e0d-v2/run/SUMMARY.md`.
The incomplete original attempt and its inadmissible native survey handles
remain preserved. No core or grading tolerance changed between E0d protocols.

## E1 paid Codex host comparison

All twelve fixed sessions completed normally; all **96/96 questions** were
answered correctly, with the records unchanged. Each cell uses the same rendered
store and eight questions. Native Codex exposes the full old surface, so this
does not test Claude's description-truncation mechanism.

| Model | Surface | Correct | Calls | Validation errors | Mean seconds | Uncached input | Output |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Luna/xhigh | Old | 24/24 | 33 | 1 | 101.29 | 133,799 | 13,107 |
| Luna/xhigh | Fitted | 24/24 | 64 | 1 | 124.11 | 139,401 | 16,572 |
| Sol/high | Old | 24/24 | 31 | 2 | 29.24 | 107,137 | 2,892 |
| Sol/high | Fitted | 24/24 | 52 | 0 | 38.98 | 92,716 | 3,188 |

Both models meet the predeclared nondecreasing correctness, lower error-rate,
and operation-adoption criteria. Luna's absolute error count is unchanged;
the fitted denominator is larger, including 21 help calls. Neither model gains
question accuracy and both use more calls. Timing is descriptive, with the first
pair sequential and remaining cells at concurrency two. Uncached input varies
by model; billed dollars are unavailable.

Independent inspection covers at least three exchanges per trial and verifies
all 180 calls, 96 answers, native usage and 264 record hashes. Full entity
responses truncate under either surface; agents recover through compact queries.
No raw artifacts were rewritten. Full native input: 1,547,613, including
1,074,560 cached; uncached input 473,053; output 35,759. Reasoning output is a
subset and is not added again. This twelve-session diagnostic does not establish
statistical significance, physical accuracy, original H13 or E0 acceptance.

Artifacts: `e2e/results/interface/e1-codex-final-summary-v1.md` and JSON;
raw `e1-codex-live-v1`, including `transcript-review.md` and JSON.

## E2 paid room diagnostic

All twelve planned trial attempts and four no-evidence controls finish, with
**eleven complete trials and one baseline timeout**. The timeout retains 14/20
ACKs, fifteen deliveries and unasked questions; it was not retried. The full run
retains 234 ACKs and 235 deliveries. Every successful trial uses fresh sessions
for photos 1–10, photos 11–20, and the twelve questions.

Each cell below shows **mapping calls / correct proxy questions out of twelve**.
A is separate writes; B is memory-first combined feed; C is perception-first.

| Model / repeat | A | B | C |
| --- | --- | --- | --- |
| Luna/xhigh 1 | 52 / 5 | 36 / 4 | 34 / 5 |
| Luna/xhigh 2 | 54 / 6 | 27 / 5 | 31 / 6 |
| Sol/high 1 | 57 / 5 | 34 / 5 | 34 / 6 |
| Sol/high 2 | Incomplete; questions unasked | 32 / 6 | 32 / 7 |

Mapping calls fall **31–50%** in the six complete baseline comparisons. Yet
**none meets all four preset criteria**. B's first Luna repeat fails calls and
questions; its second fails fragmentation and questions; Sol repeat 1 fails
fragmentation. All three available C pairs fail fragmentation, and its first
Luna repeat also fails calls. All six meet the allowed geometric false-join
bound. The remaining two pairs are unavailable because of the baseline timeout.
There is **no eligible ABC winner**. All four no-evidence controls score 1/12,
solely the required unknown-current-state answer. These controls do not replace
the missing competent files baseline.

Question accuracy is an operational annotation proxy, using retained memory
and permitted raw-photo rereading. Cabinet units, sectional sofas, cropped
frames and some relative relationships remain ambiguous. No strict original
E2 acceptance or statistical improvement is established.

Identity measures are conditional **geometric proxies**. At primary IoU 0.10,
the complete trials cover only 23–35 of 87 annotated truth-frame items. Broad
floor/room/counter regions can match furniture; in the first baseline, two of
four proxy false-join things are floor-to-floor and counter-to-counter links.
The full report retains every primary value, coverage count and frozen 0.25/0.50
sensitivity, without substituting a favorable threshold. All five available
twenty-photo repeat comparisons have lower conditional belief F1 than claim F1.
Jointly missing items number 50–60 of 87, and changing five/twenty-photo
populations prevent a causal H15 growth conclusion.

The independent audit inspects all **39 native sessions**, verifies all 235
feed image hashes and finds no recorded external-tool actions. Frozen source,
config and input verification passes before any repair. The aggregation hashes
1,944 saved artifacts with no consistency issues; independent final aggregation
verification passes 931 checks with zero discrepancies. Recorded session time is
11,844.13 seconds. Known native usage, including controls, is **23,241,456 input**
(20,740,608 cached; **2,500,848 uncached**) and **497,062 output**. These are
retained subtotals: the interrupted turn's usage and billed dollars are unknown.
Cached input and reasoning output are subsets, not extra tokens.

The transcripts expose a real guide omission: shapes were promised but omitted,
and twelve searched-key rejections followed guide reads. Claims examples also
obscured exact region-subject matching; one session made twenty empty parent-photo
queries. One bounded repair now reuses validator-owned shapes and clarifies
examples without changing query semantics. It is applied only after the frozen
run and verified by the final unit suite; no paid effect is claimed for it.

Native completion-event previews over 1 MiB can truncate image base64. A
version-matched source audit and free MCP replay identify event-log truncation,
not missing model images; actual paid HTTP payloads were not captured.

Artifacts: [final report](reports/agent-interface-2026-09-27/interface/e2-codex-final-summary-v1.md),
JSON, raw `e2-codex-live-v1`, its `TRANSCRIPT-AUDIT.md`, and the original schema
audit plus `schema-guide-repair/`. E0 remains failed and strict E2 acceptance null.

## Remaining experiments and gates

| Experiment | Executed / available | Limitation |
| --- | --- | --- |
| E1 | Complete: twelve Codex sessions, 96/96 answers, all transcripts inspected; adapted criteria met | Fitted uses more calls; original Claude-specific H13 untested; E0 remains failed |
| E2 | Complete fixed population: eleven complete trials, one baseline timeout, four controls; final postgrade and transcript audit | No eligible ABC winner; original acceptance null; annotation/geometric proxies and missing files baseline limit claims |
| E3 | Cells/pixels/no-menu and evaluator-only canary scaffolding | Disabled without a measured paired E2 winner and complete postgrading; arbitrary winner selection refused |
| E4 | Seeded memory, 32 questions, explicit two repeats; preserved independent files memory distinct from exported-loci ablation | No live run; paid file access fails closed until isolation exists; E0 remains failed |
| E5 | Actual botyard/nervelet privileged identity/controller oracles; occlusion/swap/reset controls | No paid host integration, E2-winner comparison or actual independent model judgment |
| E6 | Rendered city, R0–R3 channels, pixel tools, four wake policies, privileged route oracle | Hidden identity/geometry controls the oracle; no perception-control success, token saving or live suggestion effect measured |
| E7 | Clone/integrity and historical-answer checks scaffolded | Live disabled pending before/after quality postgrading and eligible E2 trials |
| E8 | Optional in proposal | Not scheduled |

Earlier E1 delivered fixture: `e2e/results/interface/e1-delivered-fixture`; plan:
`e1-delivered-plan.json`. Both surfaces yield the same eight answers. This is
retrieval of recorded beliefs, not a physical truth oracle or model trial.
Old/fitted instruction sizes are 5,690/1,949 characters; query descriptions
13,195/1,719. Fresh preparation and dry run took 9.65 s.

The earlier mapping repair passed **95 tests**, 13.42 s. Actual-data staging and
verification: `e2e/results/interface-protocol-repaired-stage`, config hash
`24a17517f9d77f501a0191ffe4b8cf2c49184c5733a20d92396ce670aa592522`.
Grading self-check 12/12; answerability explicitly UNVERIFIED. Processing commits
are recovered without duplicate claims, and a lost initial packet replays after
restart. That checkpoint lacked complete postgrading. The subsequent Codex unit
adds frozen public-snapshot grading and all-session accounting, with 142 targeted
tests passing after one independent review/repair. Exact answerability and file
read confinement remain unresolved.

The current room plan is `e2e/results/interface/e2-codex-live-v1/plan.json`, SHA
`031cc01c4ab188d94b7b7e5df3d64eec4c674c5d18fa7a61ce9def75901d2356`.
It fixes twelve ABC trials and four shortcut controls, up to forty sequential
Codex sessions, with 900 seconds per session and no retries. Label-blind box
matching uses independent best IoU >=0.10, keeps duplicate sightings, leaves
best-score ties unmatched and reports fixed sensitivities at 0.25/0.50. Coverage
is reported alongside conditional identity metrics. Complete question streams
and complete native costs are required for paired comparison. Strict original
E2 acceptance remains null; any ABC threshold result is only diagnostic.

## E5/E6 delivered physical oracle evidence

One mission-evaluator repair pass fixed premature-failure/cleanup handling,
recovery bookkeeping, follow viability, metric populations and source provenance.
**Eight fresh physical runs pass 52/52 checks**, with no runtime/controller/
cleanup errors; 2,552 acquisition samples and 4,512 retained frames. Twenty-five
focused actual-nervelet tests pass. Original v1/v2 candidate reports are preserved.

| R3 seed-1 wake policy | Retained frames | Oracle wakes | Post-find compliance | Reacquisition |
| --- | ---: | ---: | ---: | ---: |
| Every observation | 960 | 480 | 100% | 34.248 s |
| Every 10 s | 960 | 12 | 100% | 34.248 s |
| Events only | 960 | 3 | 100% | 34.248 s |
| Events + 30 s heartbeat | 960 | 6 | 100% | 34.248 s |

Each policy grades all 481 forward acquisitions. Full-mission unusable-target
time is 34.500/120 s, including initial search; post-find is 34.248/119.748 s.
The additional R0 red-drone oracle makes no metric/time claims. E5 R0 seeds 1/2
and R3 seed 2 each grade 49 acquisitions: 4.252 s reacquisition, 4.504/12 s
full-mission unusable time, one identity group per matched target.

These controllers use privileged identity and hidden geometry. Pixel processors
execute but do not drive the oracle. Reduced wakes are **not measured token
savings**, and no live-agent or perception-control success is established.
Delivered report: `e2e/results/interface-mission-v3/REPORT.md`. Runtime sidecars
record Python 3.13.9, actual imported dependencies, botyard's 120 source hashes,
and nervelet's 38 hashes at pinned commit `d419d80a95b9a46bf99603b9c79895a562698aba`.

The external loop API proposal is saved in
[NERVELET-INTERFACE-PROPOSAL.md](../../NERVELET-INTERFACE-PROPOSAL.md) for handoff;
it has not been applied to the nervelet repository.

Original checkout source and sibling repositories remain untouched.
