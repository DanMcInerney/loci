# Interface implementation review

Independent review compared the interface candidate with the archived fidelity
source. It required changes. The original test artifact is
`e2e/results/interface/candidate-core-units.xml` (seven failures). Reviewers did
not author or repair the candidate. The coordinator permits one bounded repair
pass per reviewed unit; subsequent checks are validation, not another review.

## Original core findings

| Priority | Finding | Required repair |
| --- | --- | --- |
| P1 | Cursor batches accept explicit evidence retained after the cursor | Pin and validate evidence alongside subjects/value references |
| P1 | Committed cursor retries still resolve beliefs before receipt lookup | Recover original request fingerprints before derived work; retain atomic race check |
| P1 | Perception-first filters an already capped menu, losing all older candidates in an eight-object scene | Select eligible candidates before bounding; disclose omissions |
| P1 | Zero-shift heuristic suppresses measured stationary metric paths | Represent qualitative same-view scale explicitly; retain raw measured zero motion |
| P2 | Ranked events ignore trust and replacement of interest | Reuse trusted effective interest and normal subject resolution |
| P2 | Declared canonical kinds do not work in retrieval | Match declared kind membership without rewriting labels or inferring synonyms |
| P2 | Current diff/suggestion cursors are null | Use the snapshot's actual record tip |
| P2 | Membership declarations reject non-ASCII vocabulary | Share Unicode-aware keys across validation, cycles and lookup |

Other joined failures concerned stable answer field order, the omitted seed
mock, legitimate ego timeline caching, a generated-document newline, adapter
documentation syntax and a missing reason in a test fixture. Their original
results remain in FINDINGS.

## Original E0 evaluator findings

The evaluator review found that negative identity claims were unioned as
positive partition edges, automatic wrong joins could escape grading, and the
receipt gate did not require complete coverage. Actual candidate runs delivered
62/62 sighting receipts. An all-pairs audit confirmed the reported false-join
counts in three noisy trials; these defects do not erase their failures.

The swap probe changes hidden evaluator identity while preserving identical
pixels and claims. It therefore cannot test selective detection of that swap.
Its failed gate remains failed. Separate versioned probes distinguish ambiguous
claim-only identity from independently observable contradictions. The resolver
must never see truth labels or change confidence merely to pass a fixture.

Strict superiority/growth is impossible at a score of one. This affects all
perfect-policy controls and one noisy frame-five checkpoint. Those ceilings
remain disclosed, not recast as hypothesis support. Population changes between
five and twenty frames also limit interpretation of growth. Scripted policies
do not measure model anchoring, recognition or position bias.

## Delivery boundary

All eight core findings were repaired; core units pass 1,639 tests. E0 evaluator
defects were repaired, and its original scientific gates still fail. Independent
E0d review found no validity defect. E1's two discovery/logging defects were
repaired and its fresh free oracle passed. Mission evaluation's four defects
plus provenance gaps were repaired; eight fresh physical oracles pass 52 checks.

Mapping review found six issues. Retry and checkpoint defects were repaired;
incomplete grading and answerability paths are explicitly unavailable. Paid
files arms fail closed until real read isolation exists. E4 now separates
independent notes from exported-loci ablation and declares repeated cells. These
guards do not constitute completed live infrastructure or experiment acceptance.
Full ordinary evaluator tests pass 567, whole-tree Ruff passes, and actual
runtime validation passes 111 additional checks without skips. No second
independent review is claimed for any repaired candidate.

The delivered repair/check status and evaluator reviews are recorded in
`e2e/bench/INTERFACE-RESULTS.md` and FINDINGS. No live experiment is authorized by
passing a runner's unit tests: AGENT-INTERFACE §9.3 requires E0 to pass first.
That scientific gate has not passed. The implementation can be reviewed and
used experimentally without claiming the hypotheses were established.

## Subsequent paid Codex diagnostic units

After the preceding checkpoint, the user explicitly authorized paid tests using
Codex. That authorizes labeled diagnostics while preserving the failed E0
outcome. Each new implementation unit received one fresh independent review
and one bounded repair pass; neither received an automatic second review.

| Unit | Original finding | Delivered repair |
| --- | --- | --- |
| Codex E1 runner | P1: edited cell IDs could repeat a semantic session or skew the comparison population | Canonical twelve-cell identities, exact questions/answers, and unique model/arm/repeat membership are verified on resume and aggregation |
| Codex E1 runner | P2: coordinator dependencies could change between batches despite a frozen server runtime | Nine parent dependencies are pinned and checked alongside fixture, oracle, surface and copied runtime |
| Room diagnostic postgrader | P2: a missing question transcript could still admit comparison | All three actual transcripts and complete native session accounting are required |
| Room diagnostic postgrader | P2: quality-grading and runner exceptions discarded recoverable costs | Session audit is collected before quality grading; saved sessions, partial usage and actual completed counts survive exceptions |

E1's repair passes 41 focused tests and Ruff; renaming its evaluator test also
fixes the combined collection basename collision (2,255 tests collected at that
checkpoint). E2's repair passes 142 focused tests and scoped Ruff. Subsequent
whole-tree Ruff and four architecture checks pass. The paid E1 audit separately
checks actual transcripts and records; it is evidence inspection, not another
source review. All twelve sessions complete with 96/96 answers correct, but
fitted uses more calls. Original Claude-specific H13 remains untested.

Room metrics remain limited by annotation answerability and label-blind region
matching; broad floor/room boxes can be matched to furniture. Files control
isolation remains unavailable. These limitations are recorded before the full
room comparison finishes and cannot be erased by its eventual numeric scores.

The final room run retains all twelve attempts (eleven complete, one timeout)
and four controls. No available pair meets all four criteria and there is no
eligible ABC preference. All 39 native sessions are independently audited;
235 feed images match their frozen hashes. The active 175 source files match
the frozen snapshot through final verification.

## Guide defect exposed by live use

A fresh read-only audit identifies two documentation issues in that frozen
source: `claim` promises attribute value shapes in the guide, but the live guide
omits them; and the claims example obscures exact region-subject filtering.
Twelve searched-key rejections follow full-guide reads. Unsupported claims
arguments and attribute-help guesses are distinguished from contradictory
advertising. The original audit remains in
`e2e/results/interface/e2-codex-live-v1/SCHEMA-ADVERTISING-AUDIT.md` and JSON.

One bounded repair reuses the existing vocabulary shape renderer, names searched
`labels`, and replaces the ambiguous claims example without changing signatures
or query semantics. It passes 131 focused tests on an isolated copy before
application. The guide grows 4.55% to 27,180 characters; offered descriptions
remain unchanged. After paid execution and frozen verification, the patch is
applied once; **2,243 default tests pass**, with eleven skips and eleven expected
failures, and whole-tree Ruff passes. There is no second independent source
review or paid rerun. Actual applied hashes are recorded separately because Git
normalizes Python line endings on Windows; normalized contents match the
tested candidate. Original candidate setup failures and the review are retained.
