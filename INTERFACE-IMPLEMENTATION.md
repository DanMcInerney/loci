# Agent interface implementation and experiment checkpoint

Source proposal: `AGENT-INTERFACE.md` at Claude commit `856224e5`.
The root checkout's uncommitted work is untouched. The archived fidelity source,
tests and documentation were adopted here before interface implementation. The
archive's result directories remain local evidence in the original checkout, not
fresh results. The [published evidence bundle](e2e/bench/reports/agent-interface-2026-09-27/README.md)
contains this implementation's final reports, audits and validation logs.

## Work and gates

1. Adopt snapshot and establish unchanged baseline. Unit baseline: 1,955 passed,
   10 optional skips, 11 expected failures, 142.81 s. Rendered baseline: 239
   passed, three hard failures, two skips, seven expected failures, 342.52 s.
2. Parallel implementation with one owner per shared module: host help/schema;
   vocabulary/kinds/retrieval; reference translation; observation/ego/rows;
   metrics/free twins; mapping experiments; rendered host experiment; mission
   scenarios/suggestions. Coordinator owns shared documentation and logging.
3. Join all core work, run E0 and required unit/lint/rendered checks. Preserve
   failures and existing tolerances. Regressions are repaired before live work.
4. Independent review of stable joined implementation and experiment contracts,
   followed by at most one necessary repair pass and affected checks. Baseline
   adoption uses exact archived source plus tests; no separate review gate is
   needed for the mechanical copy.
5. Run eligible experiments in Claude's order: E1, E2, then E3/E4; E5/E6 only
   after their oracles; E7 if earlier results justify it. E8 is optional. Each
   live cell's config, thresholds, models, limits and populations freeze first.
   Both repeats and failures/incomplete trials remain in reports. The user has
   explicitly authorized paid diagnostics using Codex only despite failed E0.
   The fixed E1 and E2 populations are finished; the original scientific
   gates remain failed. No expansion beyond the experiment cards is implied.

## Shared contracts

- `Place.view('observation', photo=..., since=..., order='memory_first' |
  'perception_first', order_seed=0, as_known_at=..., budget_tokens=...)` returns
  `{text, data, images}`. Images are retained clean frame first, then separate
  derived scaffolds. Data is bounded along with text.
- Cursor: `{as_known_at: record timestamp, photo: evidence id, order_seed: int}`.
  Replies resolve references against that snapshot; reads write no state.
- `Place.claim_batch(drafts, cursor=..., request_id=...)` translates reference
  forms to ordinary evidence-anchored claims atomically. Raw drafts remain valid.
  Request digests preserve original drafts and cursor, not only their translation.
- `referents.menu(beliefs, photo, order_seed=0)` provides at most eight things,
  earlier views, words in use, ruler dimensions, default identity confidence.
  Evaluation canaries are real retained wrong candidates, labeled only outside
  the agent/store. No evaluator truth enters production records.
- `query('help', op)` provides signature/examples/schemas without resolving a
  store. Five verbs remain the interface. Every host description is <=2,048 chars.
- Kind declarations may assign membership or custom physics including `flies`.
  Neutral unknown-label scoring remains an explicit resolver configuration,
  default false until experiments establish its price in false joins.

## Local data and limits

Prepared ARKit feed:
`e2e/results/continuous-mapping/prepared` (60 retained
frames; E2 uses first 20). Truth is evaluator-only in the prepared grader input
and the native `42446103` dataset. Claude 2.1.280 and Codex 0.156.0 are installed.
Configured Claude pair: Haiku 4.5/default and Sonnet 5/xhigh; Codex pair:
Luna/xhigh and Sol/high. Both Codex profiles have completed paid E1 sessions;
Claude availability is not exercised by this follow-up.
Botyard's environment supplies botyard, pinned nervelet and MuJoCo; optional
runtime checks must report its exact source/environment provenance.

The original Claude E1 budget does not apply to Codex. Codex E1 has twelve
sessions, eight questions each, a 240-second timeout per session, and at most
two simultaneous sessions. Native input/cached/output tokens are retained;
dollar and model-turn caps are unsupported. The first planned old/fitted pair
checks runtime operation before continuing only never-started cells. The free
oracle and one independent review/repair pass have completed.

## Delivery checkpoint

Core independent review found eight defects; one repair pass completed. Full
core units: 1,639 passed, eleven expected failures. Rendered: 239 passed, three
pre-existing hard failures, two skips and seven expected failures. All 251
per-case outcomes match the unchanged baseline. Experiment evaluator reviews
and their single repair passes are separate units.

The subsequent Codex follow-up's final default suite passes 2,243 tests, with
eleven optional skips and eleven expected failures; whole-tree Ruff and four
architecture checks pass. All twelve paid E1 sessions complete with 96/96
answers; the fitted surface meets adapted criteria but uses more calls. The
fixed room diagnostic finishes through Codex under the documented override:
eleven complete trials, one baseline timeout and four controls. No ABC arm meets
all paired criteria; strict original E2 acceptance remains unavailable.

A final read-only transcript audit identifies missing attribute shapes in the
live guide and a misleading exact-subject example. One bounded metadata repair
is applied after frozen-source verification, with the generated reference and
four regression tests. Final default units and Ruff pass. Paid results retain
their pre-repair source snapshot; no paid retest of the help repair is claimed.

E0 protocol 3 completed fourteen trials; E0d completed eighteen paired cases.
E0's identity/agreement hypotheses still fail. Neutral scoring stays off after
measured false joins increased. E1 and E2 diagnostics have completed; E3–E7
scaffolds/oracles are not completed live experiments. Remaining truth-isolation,
answerability and mission-host work is explicitly reported in
`e2e/bench/INTERFACE-RESULTS.md`. Optional code mode and automatic host installation
were not undertaken. The original scientific stop is E0 failure. The subsequent
user authorization permits explicitly labeled Codex diagnostics without changing
that outcome or accepting hypotheses whose original requirements are unmet.
