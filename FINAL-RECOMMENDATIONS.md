# Final recommendations for loci and nervelet

27 September 2026. Architectural recommendations from the current source, the supplied Opus conversation,
[VISION](VISION.md), [STORE](STORE.md), and the preserved e2e results. These are proposals for the next work,
not a claim that the proposed integration or live evaluation has been implemented.

**Keep the evidence/claims/beliefs architecture. Make the next milestone an agent that can use this memory across
interruptions in a continuously running world. Do not make the next milestone a more ambitious geometry solver.**

Smarter models should supply better interpretations through the same contracts. They should not have to repair
corrupted provenance, infer which coordinate frame a number uses, or recover history the adapter never retained.
Conversely, loci need not recognize every object or reconstruct every trajectory to be useful.

## What the e2e evidence actually establishes

The delivered results are reproduced in [REALISTIC-RESULTS](e2e/bench/REALISTIC-RESULTS.md), with original failures
and separate repaired artifacts. This review inspected the tests, oracle construction, live graders, runtime
boundaries and those saved results; it did not rerun the suites or call a model.

| Evidence | What it establishes | What it does not establish |
| --- | --- | --- |
| 28 botyard/nervelet runs, fourteen scenarios and two seeds; 186 physical, 60 mechanism and 138 scene checks pass | Actual physics, command receipts, selected memory contracts; scene checks cover eight scenarios | Agent perception, useful autonomous decisions, eight-hour reliability; there were zero model calls |
| Actual-runtime e2e 15/15 and units 31/31 pass | Integration and lifecycle behavior, including a world that advances while clients wait | That memory changes an agent's choices or improves mission completion |
| Complete rendered suite: 240 pass, seven expected failures, three hard failures, one separately covered optional skip | Broad regression coverage; all 249 previous outcomes are unchanged | A wholly green suite or proof of general geometric/presence correctness |
| ARKit: 30/30 fixed-prefix protocol checks; 0/6 metric-map diagnostic gates | Retention, append-only corrections and protocol behavior work; mapping quality still fails | Successful interpretation of the images by an agent |
| EuRoC: native stereo/IMU retains 20 pairs, but zero non-origin trajectory estimates are evaluated | Inputs can be retained and inspected; a gauge origin must not earn an accuracy score | Reconstruction without an actual reconstruction producer |

The [mission oracle](src/loci/eval/mission_oracle.py) supplies synthetic claims after a scripted patrol. The
[scene oracle](src/loci/eval/mission_scene_oracle.py) uses evaluator-derived observations in a separate store:
exact metric positions in the metric cases, and explicit actor identities except for lookalikes. The cheap-camera
floor deliberately receives no camera poses or object positions. This isolates memory behavior. A passing inventory
test with supplied identities is not a recognition result. A route test that refuses to infer clearance from object
points is not a successful navigation mission.

The [live protocol grader](src/loci/eval/mission_protocol_grading.py) correctly leaves several outcomes unavailable:
there is no live idempotent report receiver, and duplicate-action recovery needs an actual injected retry. Merely
running a model against every row will not fill these gaps. Some grades also require particular tool calls; those
are appropriate interface checks but should not decide whether an equally valid agent workflow succeeded.

Four concrete lessons matter more than the pass totals:

- **Identity across a gap:** the saved lookalike run joined distinct actors at p≈0.99999. On unchanged evidence,
  the repair leaves that comparison unresolved at p=0.47, a resolver score rather than an empirically calibrated
  real-world probability. There are still six inferred tracks for four physical
  actors. Lower false-join risk came with fragmentation; assess both. See the
  [visual walkthrough](e2e/bench/LOOKALIKE-WALKTHROUGH.md).
- **One owner for geometry:** treating simultaneous mounted cameras as successive robot positions invented 5.52 m
  of travel. A common body-point representation removed it. A better vision model cannot fix that bookkeeping bug.
- **An interval containing truth is insufficient:** the repaired body path is 1.666 m with interval [0, 9.194],
  against 0.62246 m of travel at the matched acquisition times. This is more honest, but may still be unusable
  for a route or distance decision. Measure usefulness as well as coverage.
- **Recovery concerns effects, not just text:** generation fencing prevents stale queued work from writing or
  acting under a later session. A durable claim retry does not also make a physical command or an external report
  safe to repeat. Accepted, completed and unknown outcome must stay distinct.

These failures occurred in model-free checks. They cannot be attributed to using a weaker model. Recognition errors
and incomplete depth are different: preserve their evidence and allow replacement interpretations without encoding
today's mistakes into the trunk.

## The real-world scenarios the architecture must support

| Scenario | What the agent needs from loci | What another component owns |
| --- | --- | --- |
| A phone or cheap rover maps a room, one view per turn | Relative observations, unresolved identities, original images and explicit lack of metric scale | Choosing another view; supplying a real scale cue |
| A calibrated stereo/depth rig inspects equipment | Sensor geometry, body/frame ownership, shared error and dated measurements | Calibration and reconstruction producers |
| A fresh session returns to a room days later | Last observed location, changes, old evidence and current uncertainty | Deciding what needs rechecking before acting |
| An agent reacquires a vehicle among lookalikes | A target anchored to original evidence, competing associations and observation gaps | Active reacquisition and the fast visual/control loop |
| A camera watches an entrance while the agent thinks | Retained event evidence, observed crossing times and missing coverage | Event detection, wake policy and scheduling |
| A patrol reports sightings through an unreliable connection | Mission progress and records of requests and actual acknowledgments | Delivery, receiver deduplication and retry policy |
| Inventory or crop surveys revisit similar objects | Identity across visits, appearance changes and uncertainty about unseen objects | Recognition and application-specific counting policy |
| Two robots contribute cameras and odometry | Separate clocks, bodies and frames; explicit uncertain alignments | Clock synchronization and alignment estimation |
| Wheels slip, zoom changes or a camera is remounted | Original measurements and time-bounded calibration claims; unsupported fits remain unknown | Detecting/recalibrating the changed hardware |
| The process crashes after a write or command | Committed batch receipts, mission/owner checkpoint and observed action outcomes | Determining whether an external effect happened before retrying |
| A newer model rereads old images | Raw evidence, attributed corrections and queries at earlier record times | Choosing what to revisit and judging model reliability |
| A user asks for a couch recorded as a sofa | Bounded alternatives, descriptions and access to the original image | Semantic matching by the agent or an optional retrieval producer |
| Another task uses yesterday's map for navigation | Dated object/free-space evidence and its limits | Current collision checking and local planning |

These are combinations of a few contracts, not thirteen reasons to add public concepts. In particular, a mission
target should remain anchored to evidence even if a derived entity later splits. Start with existing names,
evidence references and mission progress; add a dedicated target mechanism only if a real resumption trace exposes
a gap. A single image can support a good *local* map with suitable depth and poses; it cannot reveal an unseen room.

## Keep the ownership boundaries explicit

| Component | Responsibility |
| --- | --- |
| Robot/world and fast controller | Acquisition, actuator execution, local tracking/control, collision checks and physical fallback |
| Optional integration adapter | Select and retain captures, translate native sensor/receipt data into attributed claims, expose evidence references |
| nervelet | Latest samples, queued events, observation age, decisions, scheduling, leases and action admission |
| loci | Durable evidence and claims, space/time/identity inference, bounded retrieval, corrections and auditability |
| Agent | Mission relevance, semantics, uncertainty judgments, what to inspect next, consolidation and reporting policy |
| Optional perception/resolver modules | Depth, embeddings, reconstruction and supported inference methods, replaceable without changing the record |

This follows nervelet's existing [contract](../nervelet/SPEC.md): it runs the slow loop; it is neither a long-term
memory nor a fast controller. loci can remain useful for offline photo analysis without importing nervelet. nervelet
can remain useful without loci. The adapter should depend on their public interfaces, never on evaluator truth or
grader code. Built-in resolvers need clear internal ownership, not a new general plugin framework by default.

## My review of Opus's plan and my earlier recommendations

Keep Opus's central ideas: original evidence, attributed revisions, a short re-entry brief, batch review, native
sensor ingestion and replaceable producers. The implemented mission/owner progress, explicit cursors, atomic batch
retry keys and separate interpretation receipts are good refinements of that plan.

I would continue to reject a universal joint fit as the next foundation. Jointly estimating identity, lens,
wheel scale, clock drift, object size and motion couples too many assumptions. Add one supported observation model
when actual use needs it. Typical object size is a fallible, often correlated prior; hundreds of copies do not
turn it into a measured metre. An executed wheel command is still not independently measured displacement.

I would also reject guaranteed monotonic improvement. Repeated biased views can reinforce an error. A new view can
disprove an identity and correctly widen uncertainty. A better model can expose a contradiction. Compare useful
accuracy, coverage and uncertainty on fixed populations; do not require every checkpoint's error or radius to fall.
Do not trust a producer more merely because its model name is newer or its self-reported confidence is higher.

Keep consolidation caller-controlled. A review page is a useful library capability; “consolidate every twenty
photos” is an experiment or application policy. Watches, report dispatch, control and wake schedules belong outside
loci. A copied fitted value must not become independent evidence; explicit source dependence is a sound direction,
whereas Opus's quarter-sigma restatement detector is not a reliable substitute.

**The correction to my own emphasis:** building fourteen executable scenarios was useful for finding structural
bugs, but it did not establish fourteen agent use cases. I would stop expanding that matrix now. The next evidence
should concern memory use by an actual agent, with context loss and a competent baseline. Likewise, more identity
heuristics or geometric factors need demonstrated user benefit, not just a better-looking map.

## Recommended next work, in order

**1. Keep the public trunk small; fix violations of its meaning.**

Keep the five verbs, standard-library record, append-only history, two time axes, producer drafts and disposable
beliefs. Preserve explicit units, frames, capture ownership, dependencies and the distinction between current,
last seen and unknown. Carry the remaining rendered failures openly. They are model-free findings to diagnose;
neither weak models nor an unchanged baseline make them correct. Change a resolver only for a general semantic
reason, with a minimal failing trace and a control for the opposite behavior.

“Future-proof” should mean old evidence remains readable and better producers can contribute through existing
contracts. It does not mean freezing every internal resolver. Record-time snapshots preserve which claims were
available; reproducing an exact old derived answer also requires the same resolver version. For an audited run,
retain source/configuration provenance alongside the result, without turning that result into a world observation.

**2. Build one small reference integration whose memory does not depend on agent attention.**

In the current [mission adapter](src/loci/eval/mission_loop.py), `sample()` updates nervelet, while `_deliver()`
writes sensor evidence into loci. Consequently loci retains the delivered subset; botyard's separate recording
does not automatically make missed captures available through loci. This is adequate for the present fixed-delivery
tests but incomplete for unattended watches and later reinterpretation.

The proposed adapter should select captures at an explicit application cadence, durably ingest the selected raw
evidence independently of agent polling, and put references plus bounded recent observations into nervelet.
Retained does not mean interpreted. Report captured/selected/retained/delivered counts and observable gaps; never
infer continuous observation from a latest-wins sample. Retention selection precedes acceptance into loci;
accepted evidence is kept. Do not silently downsample the existing record.

Use a bounded ingestion handoff with explicit backpressure or gap reporting. Do not run a heavy resolve on the
sensor/control thread, or let an ended agent session cancel sensor history. Preserve distinct capture identity
across repeated pixels, reconnects and reused sequence numbers. First use the existing evidence and namespaced
claim mechanisms; this is not a proposal for a message broker, another authoritative database or a new stream format.

A normal agent cycle then becomes: obtain a fresh situation; read a brief after reset; query or inspect selected
evidence; write attributed judgments; act through nervelet; retain actual execution receipts; checkpoint mission
progress. Command retries reconcile an unknown effect with the controller. Report retries use a receiver that
explicitly supports an idempotency key. No store read acknowledges either external effect.

**3. Make uncertainty useful for a decision, without adding a second query language.**

An answer should expose its observation time, frame, supporting evidence and relevant assumptions; an unknown
should tell the agent what information is missing. Preserve the differences between model confidence, source
reliability, geometric uncertainty and identity probability. Fix concrete missing information in existing answers
when an agent trace shows it is needed. The mission decides whether a metre-wide estimate is sufficient; loci
should not hard-code one acceptable precision or silently predict a moving target's current position.

Prefer an inspectable ambiguity that the agent can resolve by looking again to a confident invented association.
Also measure how often useful information is withheld: a resolver that always splits or always says unknown has
not solved the task.

**4. Replace breadth-first live evaluation with four focused journeys.**

| Journey | Experiment and what it should teach us |
| --- | --- |
| Remember a room | Start with retained ARKit images, a fixed population and actual model interpretations. End the session, ask a new session for an object under different wording, and inspect its evidence-backed answer. Test changed-room behavior separately in botyard. Measures usable resumption, retrieval and interface friction. |
| Lose and reacquire a target | Use botyard's lookalikes with continuing physics, occlusion, missing samples and variable thought latency. A reset occurs during the gap. Score false switches, useful reacquisition, uncertainty and time spent without a usable target. Does the agent choose a helpful new view? |
| Resume a patrol/report | Inject a committed-write lost reply, then separately a receiver-accepted report lost acknowledgment. Use an actual local deduplicating receiver and controller receipts. Compare successful recovery, duplicates and unknown-effect reconciliation. Compress scheduling time, but do not call it an eight-hour hardware test. |
| Improve old understanding | Give another model the identical retained originals and allow correction. Measure actual changes in accuracy, fragmentation and usable answers; check historical claims and original bytes. Model replacement must work even when the new judgments are worse. |

Begin with the room and lookalike journeys. Use EuRoC first as a sensor/reconstruction adapter contract: native
stereo/IMU requires an executed reconstruction producer before it is a useful trajectory challenge for an agent.
Do not add a SLAM system to loci merely to make that benchmark green.

For each journey compare loci with a competent persistent files/notes baseline using the same harness, model,
sensor capabilities and resource budget. Both arms lose conversational context and retain their allowed durable
memory. Fixed replays isolate interpretation/retrieval; closed-loop trials then score mission outcomes, allowing
the agents' actions and subsequent views to differ. Count initial ingestion and later queries when comparing costs.

Start with one configured model to find integration failures. After the protocol works, use the requested cheaper/
more capable pair within one harness, without assuming a model ranking or requiring today's models to be SOTA.
Score task outcomes rather than a prescribed sequence of calls. Report failed and incomplete trials separately;
the oracle supplies a component reference, not evidence that an agent must be capable of matching it.

Useful measures are unsupported confident answers, fixed-population availability and coverage, interval width,
false joins and fragmentation, successful continuation, repeated external effects, tokens, and time to the first
useful post-reset decision. In particular, honest abstention earns an honesty result, not a completed-map result.

**5. Measure long-run behavior at the adapter boundary, then optimize the demonstrated bottleneck.**

Use fast model-free streams for burst ingestion, out-of-order samples, capture-ID reuse after reconnect, multiple
bodies, clock/calibration boundaries and interruption during writes. Measure queue growth, query latency, bounded
brief/review output and parity after deleting/rebuilding caches. An old 540-photo timing does not establish today's
performance; the recent 8.604-second scene resolve does not establish long-run latency either.

Use real elapsed-time tests for scheduling, leases and slow thoughts; use accelerated fixtures for memory volume.
Make the required latency an application budget, then profile. Incremental disposable caches are appropriate when
they preserve full-rebuild answers. Premature partitioning or a general distributed-memory architecture is not.

## What I would defer

Defer universal joint calibration, generic size-to-range inference, mandatory qualitative-relation solvers, built-in
synonym ontologies, a loci watch/report/control scheduler, an occupancy planner, and automatic trust promotion for
new models. Do not grow the core merely to compensate for today's perception errors. If a real journey needs one
of these, first try an optional producer or application component with a clear evidence/error contract.

The next milestone is reached when a fresh agent can recover the mission, find relevant retained evidence, make a
useful uncertainty-aware decision and continue through a fault without corrupting the record or duplicating an
external effect. The ceiling should then improve by supplying better measurements and interpretations through
the same interface. That demonstrates the architecture more convincingly than perfect recognition in a scripted
scene or an ever-larger count of passing oracle checks.

One independent recommendation review found a minor missing qualification about the floor oracle, corrected in
the single revision pass. Its [original judgment and coverage limits](FINAL-RECOMMENDATIONS-REVIEW.md) are preserved
separately. The review assessed these recommendations, not the correctness of the entire implementation.
