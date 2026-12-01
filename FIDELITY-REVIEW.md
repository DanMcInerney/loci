# Fidelity architecture: scenarios, review, and implementation

27 September 2026. Reviewed the supplied Opus conversation and `claude/fidelity-spec:FIDELITY-SPEC.md`
(retained unchanged as [FIDELITY-SPEC.md](FIDELITY-SPEC.md)), against the actual code at `71cd444`.
This review supersedes that proposal where the contracts differ. Decisions follow STORE's rules:
future-proof, simple, elegant. A separate reviewer examined the scenarios and proposal before implementation.

## Start with realistic uses

| Use | Timescale / inputs | What must survive | What must remain uncertain |
| --- | --- | --- | --- |
| Cheap robot maps a room | One image per think/act cycle; minutes to hours | Original images, executed actuator units, identity corrections | Metres without an independent metric cue; wheel slip |
| Calibrated rig maps immediately | Synchronized cameras/depth/poses | Rig identity, error model, coordinate frame | Shared calibration and mounting bias |
| Return to a changed room | Days between visits | Earlier observations and what was believed then | An old object's position is not its current position |
| Follow one vehicle among lookalikes | Seconds, gaps and occlusion | A target name anchored to evidence; identity alternatives | Which object reappeared; last seen is not current location |
| Observe entries into an area | Continuous capture, occasional agent turns | Region definition, observations, report receipts | Unseen intervals and ambiguous boundary crossings |
| Report aerial sightings for eight hours | High-rate sensors, sparse supervision | Mission, coordinates/frame/time, delivery acknowledgment | A bearing alone is not a 3D fix |
| Inventory repeated patrols | Hundreds of revisits | Object identity, count population, searched areas | Repeated views are not extra instances |
| Wildlife or crop monitoring | Days to seasons, intermittent network | Species alternatives, time and original evidence | Absence without adequate observation; changing appearance |
| Multi-robot inspection | Separate cameras, clocks and local frames | Producer/device attribution and uncertain frame links | Shared errors and unsynchronized readings |
| Change wheels, camera zoom or mount | Calibration changes during use | Raw commands and calibration validity | Applying a timeless calibration across a hardware change |
| Recover from compaction/crash | At any tool boundary | Mission/owner progress, committed write receipt, caller cursor | A lost response does not mean the write failed |
| Stronger model reinterprets old evidence | Months after collection | Original bytes, earlier claims, retractions and historical answers | A new interpretation is not a new physical observation |
| Find something under the wrong name | User says couch; observations say sofa | Categories, descriptions, competing hypotheses | Lexical similarity cannot establish semantic identity |
| Plan a later route | Map reused by another task | Free-space/clearance observations and their age | Sparse object points do not prove a collision-free route |

The common need is durable evidence, accountable judgments, temporal state and explicit unknowns. A controller,
scheduler, perception model or agent harness can change independently. loci must not embed their policy in its record.

## Stable record, replaceable interpretation

```mermaid
flowchart LR
    E[Retained evidence] --> P[Optional producers and agents]
    P --> D[Attributed claim drafts]
    D --> W[Place: validation and atomic writes]
    W --> L[Append-only ledger]
    E --> R[Disposable resolvers and caches]
    L --> R
    R --> Q[Queries, views and read receipts]
```

The stable contracts are evidence IDs, attributed claims with two time axes, append-only corrections, atomic
producer batches and reproducible reads. Models supply drafts; only the place commits them. New perception models,
calibration factors, association strategies and visualizations belong downstream of those contracts. A stronger
model can reread the same bytes and append a correction without migrating old evidence or erasing past judgments.
Controllers own actuation, scheduling and external delivery; they can store their declarations through ordinary
namespaced claims. A derived answer never becomes an observation merely because an agent repeats it.

## Review of Opus's recommendations

| Proposal | Decision and reason |
| --- | --- |
| Keep raw evidence and re-solve old beliefs | Keep. Never silently downsample the retained record or write fitted answers back as observations. |
| F1: jointly fit every calibration | Narrow to a tested translation-scale model. Today's solver fits camera poses and log length factors; it does not jointly fit object identity, dimensions, lens parameters and clock drift. Unsupported parameters remain inspectable, explicitly unfitted. |
| F2: commands in native actuator units | Build. Record device, actuator, unit, amount, direction, executed status and repeatability. An intended command is not a movement measurement. Shared scale uncertainty cannot average away. |
| F3: infer ranges from typical object sizes | Do not ship generic box-size ranging yet. Projection orientation, truncation, occlusion and shared kind priors need a proper observation model. Existing explicit range/position/size claims remain available. |
| F4: qualitative relations | Leave as attributed extension observations until a resolver can specify what they constrain. A vocabulary entry alone does not make a geometric constraint. |
| F5: category plus description and near misses | Reuse existing notes for descriptions. Add opt-in bounded search suggestions/categories, clearly separate from matches. No synonym table and no promise that a lexical rule understands couch/sofa. |
| F6: consolidation view | Build snapshot-pinned paginated review, raw photo references and optional contact sheets. Derived annotations are labeled. The caller chooses when and which agent consolidates. |
| F7: brief and progress | Build. Progress is keyed by mission and stable owner, not model family. Explicit caller cursors; reading never advances an implicit acknowledgment. Bound output with omission notices. |
| F8: quarter-sigma restatement heuristic | Reject. Matching numbers may be independent; rounded copies evade it. It adds write-order effects and false confidence in a guard. Derived output is labeled and guidance prohibits copying it. General explicit dependency/correlation accounting remains unresolved, not advertised as solved. |
| F9: return geometry after every write | Separate commit from interpretation. Preserve existing ID/receipt returns; add a read-only run receipt query. A slow or failed resolve cannot turn a committed write into an apparent failure. Add explicit idempotent batch retries. |
| F10: incremental everything | Keep correctness before optimization. Existing cache reuse excludes the floor's motion/identity workload. This change does not claim to meet the existing 540-photo latency target. |
| Watches, wait loops, report schedules | Leave execution/delivery in the harness/controller. Persist mission/progress or namespaced action receipts with the normal claim API. A read cursor is not proof an external report was delivered. |

## Delivered contracts

The ledger schema, evidence format, five main verbs and existing single-claim return type remain intact.

- `loci.calibration` stores attributed priors. `loci.motion.command` retains actuator-unit readings and explicit
  executed/intended status. Translation calibration reuses the existing log-scale pose solver. Priors are keyed by
  device, actuator and parameter. Disconnected components never become independent repeated calibration votes.
  `query('calibrations')` exposes support, status, intervals, source claims and unsupported cases.
  Spatial answers currently support one actuator scale per component with posterior log-sigma at most 0.1,
  using conservatively guarded Gaussian covariance. Broader or multiple actuator fits keep relative geometry:
  `camera_path` exposes `at_units`, while unsupported metres remain unknown. This is a disclosed numerical
  support boundary, not a claim that broad calibration is impossible. Absolute metre uncertainty on a raw
  command is rejected before commit; separately measured displacement remains a separate claim.
- `loci.progress` is a declaration `{owner, mission: <mission prompt evidence>, text, next?}`. Owner identifies a
  role, not a model. A newer model can resume it. Different missions/owners remain distinct.
- `view('brief', owner=..., since=...)` is a bounded re-entry summary with explicit record cursor and observation
  time. Current wall time is not substituted for the latest sensor observation. It summarizes current uncertain
  geometry, progress, calibrations and open questions.
- `view('review', last=50, page=1)` returns a bounded manifest. Use its cursor as `as_known_at` for subsequent
  pages. `photos=[...]` selects evidence explicitly; `images=True` returns a contact sheet. Raw originals remain
  accessible through `view('photo', photo=..., annotated=False)`. Review creates no record claims.
- `claim_batch(drafts, request_id=...)` creates one run per batch. An optional place-wide retry key plus identical
  JSON payload returns the original durable receipt across reopening/model swaps. A changed payload conflicts.
  A failed batch consumes no key. Retrying a subsequently retracted batch does not restore its claims.
- `query('receipt', run_id)` explains that run against a belief snapshot, including current associations and
  unknown placements. Empty producer runs also advance the snapshot cache key. It is a read after commit, so
  failure never invites repeating a successful write.
- `query('find', text, alternatives=True)` keeps exact matches distinct from bounded suggestions and available
  categories. Concise suggestions cap notes at three of 240 characters, disclose omissions and allow full recovery.
  Existing default `find` behavior is preserved; the alternatives control requires a boolean.

All these views/queries work through Python, CLI and MCP. No harness hooks are installed into a user's setup.
The usage contract is in [docs/agents.md](docs/agents.md). New modules own calibration, retry semantics, continuity,
review and receipts; the record validators stay standard-library-only.

## Evaluation that can teach us something

The free runner is `uv run python -m loci.eval.fidelity --output <new-directory> --frames 40 --seed 1`.
It writes independent unobservable-floor, rough-observation and ceiling stores; checkpoints start at photo 1;
sessions reopen, a producer model changes, and a refined producer revisits retained evidence. Inventory tags provide
identity in this fixture: it tests inference and recovery, not recognition of unmarked lookalikes. No model is called.

Report fixed truth population, available-answer population, conditional error, conditional interval coverage and
covered fraction of the whole population separately. Compare errors only on matched available populations. No
metres is useful honesty but not successful mapping. Keep raw bytes and old claims unchanged, replay historical
answers, and verify that a supported correction can legitimately widen uncertainty. A passing scripted twin does
not prove that a live failure is a prompt defect: its error distribution may be different.

Paid evaluation should be laddered as follows; no paid results are asserted by this implementation:

1. Run free contracts and the scenario oracle; retain failures and distinguish invalid inputs from poor quality.
2. Two-model usage smoke: Codex Luna xhigh / Sol high, or Claude Haiku default / Sonnet 5 xhigh, one chosen harness.
   Use equal prefixes, durable transcripts, record checkpoints and an explicit resource budget.
3. Floor continuity: equal 60-observation traces, reset at 20/40; include a native files/tools baseline with the same
   observations and allowed capabilities. Score resumptions, duplicate writes/reports, ambiguity and useful answers.
4. Attribute differences: consolidation off, reset off, and better sensor inputs. Keep population denominators.
5. Reprocess the same saved evidence with the other model; measure change without assuming model superiority.
6. Generalize to a second environment and real hardware with actual odometry/slip/dropouts before closing the loop.

Typical-size priors and repeated dependent observations need adversarial coverage tests before adding new factors.
Truth-derived ARKit motion is synthetic odometry, not evidence that a robot executed a command. Report calibration
assumptions and actual timing; do not turn estimated trial duration into a deadline that changes the graded prefix.

The unresolved ceilings are general joint calibration, dependent-observation covariance, time-varying actuator
calibration, sparse-map route clearance, controller/watch delivery, and low-latency full floor resolves. They require
separate validated leaves or solver work; the database is not changed to pretend those capabilities exist.

The original independent implementation judgment and eight reproductions are preserved in
[FIDELITY-CODE-REVIEW.md](FIDELITY-CODE-REVIEW.md). One repair pass follows that review; delivered checks and
remaining failures are recorded in [FINDINGS.md](FINDINGS.md), separately from the review's judgment.

## Delivered validation

- Full units: 1,801 passed, 11 existing expected failures; repository-wide Ruff passed.
- Rendered model-free scenes: 239 passed, 7 existing expected failures, 3 previously recorded failures (room relative
  direction and watched-lookalike final state at rungs 2/3). Those remain failures with their original tolerances.
- The 40-frame scripted fixture preserves original evidence, claims and historical answers across reopening and
  model-identity changes. Scripted reprocessing reduces selected rough-position error from 0.391 m to 0.059 m;
  this is a controlled inference check, not a result from a stronger live model.
- The reviewed numerical reproductions have regressions, including distribution coverage, shared path uncertainty,
  explicit-pose ownership, transformed frames, empty-run receipts, bounded suggestions and invalid inputs.

No paid evaluation was run. Existing large-store performance and unresolved real-data quality issues retain their
measured status in FINDINGS.md; the new small fixtures do not establish production latency or universal calibration.
