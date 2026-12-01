# Agent interface round two: results

28 September 2026. **Free R0/R4/R5 are complete. Five paid Codex sessions/batches
ran, but R1a/R2/R3/R6 remain scientifically incomplete after admission stops.
No experimental default is adopted.** The specification is `8fc3405`; the
[implementation record](../../INTERFACE-ROUND-2-IMPLEMENTATION.md) fixes the
harness, per-step caps, prospective rules and known limits.

Final delivered checks pass **2,720 tests, 11 optional skips and 11 expected
failures in 72.42 seconds**; required Ruff passes. The initial Ruff failure on
verbatim archived audit code is retained and resolved through bundle-local
lint scope. Post-pilot printed-name, question and scorer repairs pass 62, 45
and 43 focused checks respectively. Original frozen source and paid grades
are preserved, and no paid retest of those repairs is claimed.

| Step | Status |
| --- | --- |
| R0 truth identity | Complete: 11 stores, four checkpoints; low assignment coverage |
| R1a question pilot | Incomplete: one of three sessions, next reservation refused; frozen bank also lacks enough side candidates |
| R1b memory-only comparison | Ineligible: no validated R1a bank; not run |
| R2 identity probes | Incomplete: 8/280 planned cells; only a partial easy control; conservative administrative stop |
| R3 localization | Incomplete: 16/240 planned cells; seven primary pairs overlap; next reservation refused |
| R4 packet accounting | Complete: 220 packets; native image tokens and causal attribution unavailable |
| R5 join policies | Complete: no qualifying alternative; keep force |
| R6 vocabulary | Incomplete: 8/72 planned cells; original grading defect retained; next reservation refused |
| R7 reacquisition | Implemented and reviewed; waits for valid R2 eligibility; not run |
| R8 confirmation | No selected changed defaults; required second complete Sol baseline also unavailable; not run |

## Remaining work

The specification's full definition of done is **not met**: M0/M1 are complete,
M2 is partial, and M3 has not run. Reply examples and omitted-confidence receipts
ship; verbal confidence, image policy, silent retrieval and join policies are
available as options. The exact evidence-filename roundtrip defect is also fixed.
Experimental defaults remain unchanged.

Any further paid work needs a new per-step budget decision using the measured
Codex costs, plus a new plan for changed source or the corrected question bank;
existing usage must carry forward. Conditional implementation still includes
R2 wave-two combined-population decisions (currently refused as unsupported),
an R2-confidence input adapter if R5 is recalibrated from those future results,
and an R8 launch/confirmation adapter if a candidate and adequate baselines ever
qualify. No such run or adoption is claimed here.

## Paid accounting and stopping

All five completed sessions have native usage: **1,561,550 input tokens**,
comprising 1,377,280 cached and 184,270 uncached, plus 28,388 output tokens.
No per-step cap was exceeded. Native billed dollars are unavailable. Summed
session duration is 761.629 seconds, not elapsed wall time because runs overlapped.
The [independent paid audit](reports/interface-round2-2026-09-28/paid-audit-v1/REPORT.md) verifies
all 77 native image events against exact frozen bytes and finds no forbidden
tool calls. This verifies retained delivery and execution, not the incomplete
scientific hypotheses.

| Step | Completed sessions/batches | Input used / cap | Cached | Uncached | Output | Why admission stopped |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| R1a | 1 | 342,277 / 400,000 | 310,144 | 32,133 | 6,666 | Next 160k reservation exceeds 57,723 remaining |
| R2 wave one | 1 | 463,651 / 600,000 | 412,544 | 51,107 | 5,986 | Administrative stop: measured batch cost exceeds 136,349 remaining |
| R3 | 2 | 281,656 / 300,000 | 236,288 | 45,368 | 11,051 | Next 100k reservation exceeds 18,344 remaining |
| R6 | 1 | 473,966 / 500,000 | 418,304 | 55,662 | 4,685 | Next 100k reservation exceeds 26,034 remaining |

Caps count cached input. They apply separately to each step; unused allowances
for other or conditional experiments cannot be reassigned to finish a stopped
step. The user's between-batch amendment permits a possible final-batch overrun,
but does not require knowingly admitting one. R2's separate
[ADMISSION-STOP.json](reports/interface-round2-2026-09-28/r2-w1-v1/ADMISSION-STOP.json) records that
another unseen variant's initial 100k reservation would mechanically fit;
measured same-kind cost nevertheless made a large overrun foreseeable. The
original plan and protocol metrics were not changed by this administrative stop.

The [report bundle](reports/interface-round2-2026-09-28/README.md) retains
98 exact artifacts (15,477,007 bytes) with [hash verification](reports/interface-round2-2026-09-28/MANIFEST.json),
including plans, answers, original grades, native session usage, input validation,
and the independent audit. The [paid source archive](reports/interface-round2-2026-09-28/paid-source.zip)
retains 216 verified files. Raw source photos, full native transcripts and
large runtime data remain local and are not redistributed in this bundle.

## M0: pre-pilot validation and R2 input bank

The saved joined check is `uv run pytest -q
--junitxml=e2e/results/round2/m0-joined-units-v2.xml`; lint is
`uv run ruff check src tests e2e`. Final focused checks pass: questions 41
(24.30 seconds), loop 48 (7.11 seconds), decisions 16 (5.03 seconds), and
item builders 25. No paid results are inferred from these checks.

The final [R2 validation](reports/interface-round2-2026-09-28/items-r2-validity-v5/validation.json)
retains 80 items and 199 PNG assets. All 16 input, 88 original-image and six
source hashes verify. Item SHA256:
`c8ba2bd4ba145c27f527ffc0c8afef176fd21f65ca373a64c55b559ee17d3642`.

| Cohort | Wave one | Wave two |
| --- | ---: | ---: |
| ARKit / botyard | 25 / 15 | 25 / 15 |
| New | 10 | 10 |
| First post-reset | 5 | 5 |
| Both new and post-reset | 2 | 3 |
| Canaries | 10 | 10 |
| Same-category distractors | 30 | 31 |
| Occlusion / complete departure / observable swap | 1 / 1 / 1 | 1 / 1 / 1 |

Older drafts remain retained and ineligible for paid use. The v4 known-reset
assumption was removed before paid outcomes; v5 allows new/reset overlap without
changing truth. The first read-only audit report failed with `KeyError`; its
corrected report verified unchanged data. The items share physical objects and
one shelf supplies the reset cohort. These are dependence limitations, and
model validity controls remain required before any variant comparison.

## R1a: incomplete question pilot after the first session

The first Sol/high raw answerability session completed in **224.711 seconds**.
Its native accounting is complete:

| Measure | Tokens |
| --- | ---: |
| Total input, including cached input | 342,277 |
| Cached input | 310,144 |
| Uncached input | 32,133 |
| Output | 6,666 |
| Reasoning output, included in output | 4,442 |
| Remaining input allowance | 57,723 |
| Step-cap overrun | 0 |

The session exceeded its 160,000-token reservation but remained below the
400,000-token step cap. The next 160,000-token reservation was refused, so
`answerability-2` and the no-evidence control did not run. There are no open
reservations or unknown completed-session tokens. Native dollar cost is
unavailable.

The [run summary](reports/interface-round2-2026-09-28/r1a-v1/run-summary.json) retains one completed
session out of three and the `budget_exhausted` admission refusal.
[Pilot selection](reports/interface-round2-2026-09-28/r1a-v1/pilot-selection.json) is
`pilot_incomplete`, with `bank: null`. No validated question bank exists and
**R1b is ineligible; it has not run**. Unrun controls are unavailable, not zero
scores. This run establishes cost and the stopping behavior; it cannot settle
repeat answerability, no-evidence discrimination or a memory-benefit hypothesis.
The frozen cap and selection thresholds remain unchanged.


Independent inspection finds an additional blocker: the frozen 37-question
bank has where 12, with 6, order 12, side 1, count 5 and present 1. Selection
requires three eligible questions of every discriminative kind. One side
candidate can never supply three, so this bank should have failed a free
staging check before spending. Extra paid sessions on the same bank cannot
repair it. The single raw-session mean partial credit, 0.632432 (discriminative
mean 0.622222), is descriptive only and does not establish eligibility.

Five early raw-photo calls appended `.png` to declared names and received
`unknown_subject`; all 20 intended frames were subsequently obtained. The
26 successful image events match those 20 frozen images, with six rereads.
A public printed-basename round-trip repair now passes 62 focused free checks;
it follows the frozen run and has not been paid-retested.

## R2: partial easy control, no variant decision

One Luna/xhigh V-easy batch answered eight items correctly in 128.119 seconds.
Only **8/280** planned cells are observed. This is not a complete 40-item
easy control, and the blind control, primary comparisons and retests remain
incomplete. No variant winner, wave-two eligibility or R7 configuration follows.
The first unanswered packet was requested twice, producing 27 valid image
events rather than 24; all match the frozen renderer bytes.

[Run summary](reports/interface-round2-2026-09-28/r2-w1-v1/run-summary.json),
[original decision](reports/interface-round2-2026-09-28/r2-w1-v1/decision.json) and the separate
administrative admission stop retain the distinction between incomplete
scientific evidence and conservative spending control.

## R3: two partial forms, insufficient paired coverage

Luna/xhigh completed eight box answers in 172.487 seconds and eight cell
answers in 115.038 seconds. Each batch has six centre hits, but their item
subsets differ: only **seven of 40 planned primary pairs overlap**. The total
observed population is **16/240** planned cells. Equal batch totals cannot
establish paired equality, and neither the 20-item retest cohort nor the Sol
population completed. No localization form is selected.

All box answers fit the original 256 by 192 image and state `sigma_px`, which
the schema makes optional. This is voluntary use without a prose request,
not an undisclosed capability. The [audit](reports/interface-round2-2026-09-28/paid-audit-v1/REPORT.md)
retains per-item IoU and centre scores; the
[run summary](reports/interface-round2-2026-09-28/r3-v1/run-summary.json) and
[original decision](reports/interface-round2-2026-09-28/r3-v1/decision.json) retain missing cells.

## R6: returned-handle grading defect in a partial population

One Luna/xhigh V-loud batch returned eight syntactically valid answers in
121.274 seconds: **8/72** planned cells. The frozen grader reports **0/8**.
Its literal string comparison rejects a public bare handle such as
`couch-45da` when evaluator truth stores `entity:couch-45da`, although the
response validator accepts the bare handle. Six retrieved semantic handles
are affected; two other answers are null misses.

The separate audit sensitivity normalizes only the optional `entity:` prefix
on both sides and gives **6/8 within two actual calls**. The two null misses
remain wrong. Original answers and 0/8 grades are preserved. The
[corrected postgrade](reports/interface-round2-2026-09-28/r6-v1/corrected-postgrade-v2/SUMMARY.md)
now reproduces that 6/8 result with all 247 original files byte-identical;
[grade changes](reports/interface-round2-2026-09-28/r6-v1/corrected-postgrade-v2/grade-changes.json)
retain all 72 planned rows, including 64 missing. Neither score establishes a
loud/silent effect or H5 for the unrun Sol population. The
[run summary](reports/interface-round2-2026-09-28/r6-v1/run-summary.json),
[original decision](reports/interface-round2-2026-09-28/r6-v1/decision.json) and
[independent audit](reports/interface-round2-2026-09-28/paid-audit-v1/REPORT.md) remain separate.

## Repairs after the paid pilots

The printed-photo-basename repair passes 62 focused tests in 35.36 seconds
and scoped Ruff, including 15 new targeted cases. An initial 59-pass/three-fail
run used unsupported `images="never"` in test fixtures; `on_request` corrects
those fixtures. The repair has not been paid-retested.

The question repair passes 45 focused tests in 26.72 seconds and scoped Ruff.
Eligibility is independent of where-paraphrase membership. Before staging,
paid-budget creation or dispatch, preflight checks at least three distinct
wordings per discriminative kind, globally unique IDs and exactly one present
control. The free `r1a-bank-readiness-v2` bank contains 40 questions: where 12,
with 8, order 8, side 4, count 7 and present 1. All four side questions use
one frame. Feasible counts and a mechanical truth-answer grade of 1.0 establish
only grading wiring, not visual answerability. No new paid plan or model call
was made, no budget was reset, and all 253 original R1a files retain their hashes.

The exact optional entity-prefix scorer repair passes 43 focused tests in
1.12 seconds and scoped Ruff. Its integration regression uses the actual
retrieval store through query hook, answer validator and scorer; seven near-miss
handles remain rejected, measured call limits hold, and repeat agreement uses
the same normalization. The corrected sidecar's `reproduce.py --check` passes
against frozen source with only its separately retained scorer replacement.
[Provenance](reports/interface-round2-2026-09-28/r6-v1/corrected-postgrade-v2/provenance.json)
records both scorer hashes and unchanged original files.

All repairs are frozen and final joined verification passes 2,720 tests,
11 skips and 11 expected failures in 72.42 seconds. The
[final XML](reports/interface-round2-2026-09-28/checks/m0-delivered-final-v3.xml)
and [test log](reports/interface-round2-2026-09-28/checks/m0-delivered-final-v3.log)
retain those outcomes; the pre-pilot checkpoint above remains historical.

The first required Ruff run found four issues only in the exact archived
`paid-audit-v1/audit_probes.py` copy: I001 twice, F841 and C401. Its failure log
is retained. The report bundle now extends root lint configuration with a
scoped exclusion for archived Python copies, preserving immutable artifact
bytes. Live source is unchanged; repeated `uv run ruff check src tests e2e`
passes ([final lint log](reports/interface-round2-2026-09-28/checks/m0-delivered-final-ruff-v2.log)). No additional full-suite run was
needed for documentation and archive-lint scope alone.

Frozen runtime copies, plans, transcripts and original grades remain unchanged;
no repaired-bank model validation or paid retest is claimed.

## R4: packet accounting

Plan SHA: 2c1206e5f0e5b89620d626462d75f28444e203d2c94fac6be8fc9d55bab77dc5.
[Summary](reports/interface-round2-2026-09-28/r4-v1/SUMMARY.md),
[metrics](reports/interface-round2-2026-09-28/r4-v1/metrics.json),
[components](reports/interface-round2-2026-09-28/r4-v1/components.jsonl).
11 complete Codex trials; 220 packets; 79 input / 3 implementation hashes verified.
No paid calls or archive writes.

| Arm | Images/trial always | when_candidates | on_request | Outlined not explicitly referenced |
| --- | ---: | ---: | ---: | --- |
| A |20|20|20|No historical images|
| B |77|76|20|7–10 of 37|
| C |75|73|20|27–30 of 35|

All 160 rulers lack explicit cell references. The patch32x1.2 sensitivity gives
unreferenced-image packet shares 3.42–6.12%; tile512 85+170 gives 8.35–17.02%.
Text uses characters/4. These are alternative-rule scenarios, not native
Luna/Sol counts or uncertainty bounds. The primary native-token share remains
unavailable; absence of a reference does not imply absence of use.
**H-R4's causal uncached-growth claim is unidentified.** I2 stays always
pending valid R2 evidence and conditional R8 confirmation.

## R0: historical truth identity

[Full trial table](reports/interface-round2-2026-09-28/r0-v1/SUMMARY.md),
[metrics](reports/interface-round2-2026-09-28/r0-v1/metrics.json),
[decisions](reports/interface-round2-2026-09-28/r0-v1/decisions.jsonl),
[assignments](reports/interface-round2-2026-09-28/r0-v1/assignments.jsonl).
11 complete stores, four checkpoints; one incomplete baseline excluded.
Originals/caches unchanged; 214 frozen source files verified.

B–A precision deltas: -0.429, 0, -0.075. C–A: -0.167, -0.333, +0.125.
Both satisfy the prespecified descriptive anchoring trigger (two of three drops
greater than 0.05), prioritizing R2's perception-first variant. There are only
4–8 graded decisions and 14–22 assigned regions per store; per-trial populations
differ. No statistical significance or broad coverage is claimed.

Primary resolved CFJ is zero; forced false joins are one each in B-cheap-1
and C-cheap-2. Stated-confidence AUROC is 0.429 only for A-decent-1 (n=8,
one wrong). Other A samples contain one correctness class; B/C stated-p
provenance is unknown. Missing AUROC is not evidence of uninformative confidence.
The measured informative-confidence gate does not pass. Offered-cursor
witnesses cover 270 references; 16 conservative run-start references occur in
A-cheap-2. Defaults remain unchanged.

## R5: explicit join policy

Completed in 349.610 seconds; 55 E2 replays, 140 core scripted cells and 60
supplementary cells, zero execution errors. Luna calibrated 70 core/30 twins
cells are unavailable, not fabricated. Sol's one incorrect confidence example
makes its measured replay a fragile diagnostic (AUROC 0.429).
[Summary](reports/interface-round2-2026-09-28/r5-v1/SUMMARY.md),
[full results](reports/interface-round2-2026-09-28/r5-v1/results.json),
[verification](reports/interface-round2-2026-09-28/r5-v1/verification.json).
Plan SHA: a13c42a49fdecba5672fef1d8e27c300803fea9a532d792be72016f9d361a531.

| Policy | Luna things/objects | Luna CFJ | Sol things/objects | Sol CFJ |
| --- | ---: | ---: | ---: | ---: |
| force |51/16|0|32/20|0|
| threshold:0.8 |54/16|1|37/20|0|
| threshold:0.9 |64/16|0|43/20|0|
| threshold:0.95 |69/16|0|48/20|0|
| shrink |53/16|0|36/20|0|

Every alternative fails the per-trial Pareto rule, independently of the
informative-confidence prerequisite. Stricter policies fragment these memories.
All original stores/caches and frozen source checks pass. **Keep force;
R5 proposes no R8 candidate.** No model calls ran.

R5 confidence caveat: scripted shrink retains 30 constant-confidence and 35
Sol false joins at lower confidence. Its zero CFJ count means those joins fall
below 0.8; it does not mean identity has been repaired.
