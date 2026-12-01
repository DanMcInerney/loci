# Round-two implementation record

Source: `INTERFACE-ROUND-2-SPEC.md` at `8fc3405`, descendant of merged master
`246e8ac`. Working branch: `codex/interface-round-2`, reusing the clean round-one
worktree and its retained experiment archive. Original checkout stays separate.

## Authorization and execution choices

User authorized paid tests for this round and retains the earlier Codex-only
preference. Use native Codex sessions, `gpt-6-luna` xhigh and `gpt-6-sol` high.
No direct API or Claude runs. On 28 September UTC the user explicitly chose
"Use Codex with batch-level caps" after being told usage arrives after each
session and the final batch may exceed a cap. Plans must retain this amendment:
`hard_cap=false`, `budget_enforcement=between_batches`. Reserve conservatively,
stop between batches, retain failed work, and freeze further spending when usage
is unavailable. This is not an enforceable provider input-token ceiling.

Use the smaller conflicting limits: R1a 400k; R1b 1.1M; R2 wave 1 600k and
wave 2 800k (R2 cumulative 1.4M); R3 300k; R6 500k; R7 300k input tokens,
including cached input. Total reservations before R8: 4.0M. Rebuilds/retries
consume the same step allowance. R8 remains conditional, 7.5M. Output and
uncached input are reported separately; missing costs are never zero.

## Milestones and review

M0 builds truth assignment, probe delivery/resumption, paired statistics, v2
questions and memory-only isolation, plus the six product improvements as
specified. Separate owners implement coherent modules; the coordinator owns
shared surfaces, documentation and experiment decisions. Scoped free tests
precede joined full-suite/lint checks. Fresh independent reviewers inspect
stable product and evaluator contracts before dependent scientific or paid runs;
one bounded repair pass per reviewed unit. Review does not manufacture oracle
answerability or substitute synthetic tests for paid outcomes.

M1 executes free R0/R4/R5 after those checks. M2 executes eligible R1a/R2 wave 1/
R3/R6 with frozen plans. M3 follows measured eligibility (R1b/R2 wave 2/R7).
M4 runs R8 only if an earlier result proposes changed defaults. All stopped,
invalid, unavailable and failed populations remain in reports. No failed gate
can be relaxed after observing paid outcomes.

## Prospective interpretations and known limitations

- Reserve one `present` unknown-answer control outside R1a's discriminative
  no-evidence filter. Keep 15 qualifying questions plus that control, balanced
  by kind; report the specified 16-item mean and the 15-item discriminative
  mean separately. Insufficient eligible questions stop the instrument.
- R2's no-effect stopping comparison concerns V1--V3, excluding validity arms.
  V-blind blanks both current-image copies; V-easy retains one fixed distractor
  alongside `new` for new-object items. Keep eight-item batches this round.
  Freeze statistic families, drift test, seeds and winner/tie rules in plans.
- V3 confidence retest is not present in the specified wave-one repeats. Use
  the Brier alternative; mark confidence agreement unavailable without a
  prospectively budgeted V3 repeat population.
- R0 fixes each trial's primary truth-photo population at its 20-ACK ungated
  assignable sightings (truth identities in at least two photos). Reuse it
  for earlier checkpoints, label gating and R5 policies; report coverage and
  the differing per-trial populations. Duplicate boxes never multiply recall
  photo-pair denominators. Original handle references resolve at claim time.
- R5 has no defined knee rule. Prefer a policy only when it Pareto-dominates
  `force` without hiding a model/trial regression; otherwise report tradeoffs
  and retain force. Unstated/default confidence does not become calibration
  evidence. Symmetric shrink changes derived p only, including negative claims.
- Experiment winners are proposed configurations until R8's adoption rule
  passes. The required second Sol baseline is absent: round-one
  `A-decent-repeat-2` timed out at 14 ACKs. That comparison remains unavailable;
  neither repeat duplication nor an unrequested new baseline repairs it.
- R6 uses 16 positive paraphrases plus two absent controls. Actual tool calls
  determine within-two-call success, never an agent's reported call count.
- R4 describes images/candidates not explicitly referenced, not images the
  agent cognitively ignored. Exact Luna/Sol image-token rules are unavailable
  in inspected metadata/docs; any alternate-rule estimates are sensitivities,
  not native token facts or uncached-cost attribution.
- Initial archive inventory has 194 assignable box regions; all 15 first-reset
  regions across seven trials concern one shelf. Ten reset items may therefore
  be strongly correlated. Existing lookalike traces contain no true permanent
  departure and have hidden, visually ambiguous swaps. Generators must expose
  insufficient/unanswerable cohorts; they cannot invent truth or success.
- R3 has 60 distinct retained frames and 48 with a unique supported category,
  but only 30 physical objects. Forty items mean forty distinct frames, not
  forty independent physical identities; report that limitation.

## Baseline and data

`uv run pytest -q --junitxml=e2e/results/round2/baseline-units.xml`:
2,243 passed, 11 skipped, 11 expected failures in 73.79 seconds. Ruff passes.
No baseline regression. No round-two paid runs have started at this checkpoint.

The local E2 archive `e2e/results/interface/e2-codex-live-v1` retains all eleven
complete 20-ACK stores, native sessions, 20 packets and checkpoints 5/10/15/20.
Its truth has 87 boxes, 23 identities and 19 supported frames. The incomplete
baseline remains present. Prepared ARKit data is in the original checkout at
`e2e/results/continuous-mapping/prepared`.

Actual simulator runtime: `botyard/.venv/Scripts/python.exe`,
Python 3.13.9, nervelet `d419d80a95b9a46bf99603b9c79895a562698aba`. Round-one
MuJoCo 3.14.0 selection uses worktree `src`, botyard `src`, then worktree
`.venv/Lib/site-packages` on PYTHONPATH. Native botyard environment alone selects
MuJoCo 3.13.0. Existing artifact paths/provenance remain immutable.

## Review refinements before scientific use

Independent review exposed cross-component boundary defects despite 2,622 passing
tests. Bounded repairs precede dependent runs. Historical handle truth must use
the offered state before the referring batch, never membership changed by its
own join. For legacy unmarked batches, conservative run-start or pre-claim
witnesses carry explicit provenance. Primary CFJ uses resolved cross-truth
pair confidence; asserted-p attempts stay separate. R2 reference IDs are
assigned independently of truth. Unavailable tests stay in planned Holm families.
R1 replans share one per-step allowance.

Departure eligibility is audited at forward sequences 29–48; centre-only
disappearance was insufficient. A separate marked same-model swap control uses
a white band and raised parallel lane to make endpoint identity observable.
This is designed-control answerability, not success on original hidden swaps.
All original fixture bytes remain retained.

## Paid admission and decision rules

Plans freeze an empirical reservation policy: the first batch for each
model/effort/kind/variant reserves 100,000 input tokens; later reservations use
1.5 times the largest measured native input in that stratum, rounded up, with
20,000 visual / 10,000 text minimums. The actual reservation and its source
batch are retained before dispatch. Unknown usage blocks admission; these
remain estimates and the authorized final-batch overrun remains possible.
Source/model/variant streams are interleaved, all first samples before repeats,
and every R2 batch mixes ARKit and botyard. Administrative one-batch pauses
permit native tool-boundary audits without changing the frozen population.

R2 comparisons require complete primary observations and passed validity checks.
Unavailable comparisons are not evidence of equality. For the verbal Brier
alternative, equal accuracy means an absolute difference no larger than 0.01,
fixed before paid outcomes. If a valid R2 result permits a winner, choose
highest accuracy, then lowest CFJ, then lowest Brier, then the fixed cost-order
tie break V0, V1, V3, V2. All choices are candidates pending R8.
R6 assesses the 16 positive questions separately from its 2 absence controls;
second-repeat eligibility is per-model absolute loud/silent accuracy difference
at most 0.10, within the same 500k step allowance.

Wave-one stopping must see the difficult cohorts: both waves are prospectively
stratified to include real occlusion, audited complete departure and audited
observable swap items. Each keeps 25 ARKit / 15 botyard, 10 new, 5 reset, 10 canaries
and at least 24 same-category distractors. Earlier item drafts with the difficult
cohorts only in wave two are superseded before paid use. Repeated physical
objects and the one-shelf reset cohort remain dependence limitations; nominal
paired p-values do not establish independent-scene generalization.

R7 retains event actor-selection accuracy, but compares R2's item accuracy
against R7's region-item identity accuracy with its actual denominator. Event
accuracy transfer remains unavailable without equivalent R2 event units.
After handoff, loss tracking follows the selected actor, including a wrong
selection; simulator truth cannot silently repair the control path.

The additional assumption that all reset items were known was rejected by
the free pool census: five reset regions have assigned prior matches and ten
do not. New and reset quotas may overlap, as the original specification allows.
The blocked v4 artifact retains that infeasibility; final stratification uses
joint new/reset strata without changing any truth label.

## Pre-pilot M0 checkpoint and first paid plans

The pre-pilot joined gate passes 2,699 tests, 11 optional skips and 11 expected
failures in 74.42 seconds. The saved command is `uv run pytest -q
--junitxml=e2e/results/round2/m0-joined-units-v2.xml`; `uv run ruff check src tests e2e`
is clean. Final focused passes are questions 41 (24.30 seconds), loop 48
(7.11 seconds), decisions 16 (5.03 seconds) and item builders 25. Independent
reviews and their bounded repairs are complete for these units. Passing
software checks do not establish model validity or product benefit.

`items-r2-validity-v5` passes the free data audit: 80 items, 199 PNG assets,
and verified hashes for 16 inputs, 88 original images and six source files.
Both waves retain 25 ARKit / 15 botyard items, 10 new, five reset and 10 canaries;
new/reset overlap is two / three and same-category distractors are 30 / 31.
Each wave includes one actual occlusion, audited departure and observable swap.
The item hash is `c8ba2bd4ba145c27f527ffc0c8afef176fd21f65ca373a64c55b559ee17d3642`.
Earlier drafts stay retained and ineligible. The first read-only audit report's
`KeyError` was corrected without changing the dataset. This validates the
retained inputs and quotas; the model validity controls have not yet run.

The first plans were frozen under `e2e/results/round2/` with source hashes
checked before and after staging. The paid admission outcomes are recorded
below; these identities describe the original plans:

| Output | Frozen population | Input cap | Plan SHA256 |
| --- | --- | ---: | --- |
| `r1a-v1` | Three Sol/high sessions: two raw answerability, one no-evidence | 400,000 | `7b62265a765bfa7473dead33577e87fc5000a1b30a6c052b5592d5ccde3bcef6` |
| `r2-w1-v1` | 40 wave-one items, 280 cells | 600,000 | `cbc1881bbc8a1052504aa2701ad1f9010940b64569edb550e28017816f96dfaf` |
| `r3-v1` | 40 items, 240 cells, 32 batches | 300,000 | `9dd71f426378cde4d8cbec8f310b5a92169025c21db565d367979e0eb7766326` |
| `r6-v1` | 18 items, 72 cells, 12 batches | 500,000 | `09cb54d1e94edbbd90144d803f63fbad2d72efbffa382f6a85327265b574bfed` |

R1a reserves 160,000 input tokens for each raw session and 60,000 for the
no-evidence session, with a 900-second session limit. Probe batches use the
frozen adaptive reservation rule above. Plans preserve `hard_cap=false` and
`budget_enforcement=between_batches`, with all retries/replans charged to the
same step ledger. Source changes require a new plan rather than mutation of
an active one. Missing native usage stops further spending.

## Paid admission outcome and retained-source boundary

Five native Codex sessions/batches completed with known usage: one R1a raw
session, one R2 easy-control batch, two R3 form batches and one R6 loud batch.
They used 1,561,550 input tokens, including 1,377,280 cached and 184,270 uncached,
and 28,388 output tokens. No per-step cap was exceeded. Native billed dollars
remain unavailable. The independent observer verified 77 exact native image
events and no forbidden calls against the original frozen source and assets.

R1a, R3 and R6 stopped before their next reservations could fit. R2's next
unseen-variant 100k reservation would mechanically fit the 136,349 remainder,
but the measured 463,651-token same-kind batch made a large overrun foreseeable.
Its separate `ADMISSION-STOP.json` conservatively refuses further admission
without altering the plan or scientific thresholds. Batch-level authorization
permits a possible final-batch overrun; it does not expand per-step caps or
require admitting a foreseeable one. Unused allowances from other or conditional
steps are not reallocated. Any future replan retains the same step's spending.

All original paid decisions are incomplete: R1a completed one of three sessions;
R2 observed 8/280 cells, R3 16/240 and R6 8/72. R1's bank also contains only one
side candidate where three eligible side questions are required. R6's literal
scorer incorrectly distinguishes a returned bare handle from the same handle
with an `entity:` prefix; original 0/8 and the separate 6/8 exact-prefix audit
sensitivity are retained. R3's two form batches share only seven primary pairs,
so their equal six-of-eight hit totals do not establish paired equality.

Free repairs now address candidate-count preflight and question eligibility,
exact optional-prefix scoring, and printed-photo-basename round trips. These
repairs occur after paid source freeze and do not rewrite original plans,
transcripts or grades. The corrected grading sidecar is complete; final joined verification passes as recorded below and no paid retest is claimed. R1b, R2 wave two and R7 lack eligibility.
R8 has no selected changed default and still lacks the required second complete
Sol baseline. No default may be adopted from the partial paid populations.

The printed-photo-basename repair now passes 62 focused tests in 35.36 seconds
and scoped Ruff, including 15 new targeted cases. Its first run passed 59 and
failed three fixture setups using unsupported `images="never"`; the fixtures
now use `on_request`. Subsequent question/scorer checks are recorded below; final joined verification passes as recorded below. These repairs are free
checks after the paid source freeze, not paid retests.

The question repair is now frozen after 45 focused passes in 26.72 seconds and
scoped Ruff. Eligibility no longer depends on where-paraphrase membership.
Before staging, paid-budget creation or dispatch, preflight requires three
distinct wordings per discriminative kind, globally unique IDs and exactly
one present control. Free `r1a-bank-readiness-v2` has 40 questions (where 12,
with 8, order 8, side 4, count 7, present 1). Its four side questions share one
frame. The mechanical truth-answer grade of 1.0 is only a grading-wiring check,
not visual answerability. All 253 original R1a files match their prior hashes;
no new paid plan, call or budget reset occurred. The scorer repair is recorded below; final joined verification passes as recorded below.

The exact optional `entity:`-prefix scorer repair passes 43 focused tests in
1.12 seconds and scoped Ruff. Generated retrieval data exercises the query
hook, answer validator and scorer; seven near-miss handles remain rejected,
measured call limits are unchanged, and agreement uses the same normalization.
`r6-v1/corrected-postgrade-v2` retains all 72 grade changes, metrics, the
incomplete decision, evaluator/provenance, original-file hashes and the isolated
replacement scorer. Its `reproduce.py --check` passes; all 247 original R6
files are byte-identical. The replacement scorer hash is
`92bd1fe5d14f63dcdaf3d21a2e6f9f759c05c0d4a9a9f8cbedde1d92280a0daf`.
Original 0/8 and corrected 6/8 remain separate; 64 answers are still missing.
This is a retrospective correction, not a paid retest or an experimental pass.
All repairs are frozen; final joined checks pass as recorded below.

## Delivered verification

After the free post-pilot repairs, `uv run pytest -q
--junitxml=e2e/results/round2/m0-delivered-final-v3.xml` passes 2,720 tests,
11 optional skips and 11 expected failures in 72.42 seconds. The first required
Ruff command reported four findings only in the verbatim archived paid-audit
Python copy: I001 twice, F841 and C401. Its failure log is retained. A scoped
report-bundle `ruff.toml` extends root configuration and excludes archived
Python copies, preserving their exact hashes; live code did not change.
Repeated `uv run ruff check src tests e2e` passes, retained in
`m0-delivered-final-ruff-v2.log`. The full suite was not repeated solely for
documentation and archive-lint scope. Source, tests and paid evidence are frozen.
No paid retest or completion of the missing scientific populations is claimed.

## Conditional implementation not delivered

M0/M1 are complete, M2 is partial, and the full specification definition of done
has not been met. R2 wave-two combined-population reporting intentionally refuses
to decide without a frozen wave-one validity reference and a combined protocol.
The R5 runner currently consumes R0 confidence; using future R2 confidence needs
an explicit adapter. R8 has an acceptance gate but no new launch adapter because
no candidate or adequate paired baseline qualifies. These are outstanding
conditional implementation tasks, not completed or simulated experiments.
