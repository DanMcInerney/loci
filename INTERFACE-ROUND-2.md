# Agent interface, round 2: what round 1 showed, and cheaper tests that can decide

Status: **review and design, 28 September 2026; nothing here is run.** Round 1 is PR #3 (`codex/agent-memory-interface`,
merged at `246e8ac`): the implementation of [AGENT-INTERFACE.md](AGENT-INTERFACE.md) and its experiments, reported in
[e2e/bench/INTERFACE-RESULTS.md](e2e/bench/INTERFACE-RESULTS.md) with the evidence bundle under
`e2e/bench/reports/agent-interface-2026-09-27/`. This document reviews those results, says what they establish, owns the
design errors that made the main experiment weak, and replaces the rest of the plan with tests built to decide
questions cheaply. Labels: **established** (clear, consistent effect in the data), **suggestive** (direction seen,
confounded or underpowered), **not tested**, **refuted**.

**Implementing this? Use [INTERFACE-ROUND-2-SPEC.md](INTERFACE-ROUND-2-SPEC.md), the implementation spec; where the two
differ, the spec wins. One correction there: lowering `DEFAULT_P` cannot prevent false joins (R5 below).**

---

## 1. The short answer

The implementation is sound: 2,243 unit tests pass, all 251 rendered outcomes match the baseline, the record stays
append-only, and agents adopted the new loop without trouble. The experiments, though, bought little knowledge for
their cost. E2 used 23.2M input tokens (2.5M uncached) and 3.3 hours of sessions and could not pick a winner, mostly
because of how I designed it: its arms bundled three changes each, its questions could not discriminate, and its
identity measure was a geometric proxy that the arms' own region styles confounded.

What round 1 does establish:

| Finding | Status | Evidence |
| --- | --- | --- |
| One loop call per observation cuts calls by a third to a half | **established** | every one-call trial (1.35–1.80 calls per photo) below every separate-write trial (2.60–2.85); −31% to −50% in all six pairs |
| ...but it does not cut cost, because packets add uncached content | **established** | uncached input **+15% to +43%** in all eight pairings; total input −6% to −33% only because cached input fell |
| Pushed memory changes how agents refer to things | **established** | memory-first agents linked sightings to offered entity handles in every identity claim (40–61 per trial); separate-write agents linked mostly to earlier raw regions from their own context (33–63 per trial; one trial also used 16 handles) |
| Pushed memory reduces fragmentation | **suggestive** | memory-first fragmentation below its pair in all three pairs at every IoU threshold, but it also matched fewer truth items, and region style differed between arms |
| Pushed memory is not always used | **established** (as an existence proof) | after a reset, a cheap memory-first agent was offered the prior sofa and window and created new ones anyway |
| Agent identity hints turn into confident false joins at the store's default p | **established** (scripted) | E0: fragmentation 15.5 → 1–6.25 with hints, but 1–6 confident false joins per 20 observations once hints are wrong 10–30% of the time; an `is` without p defaults to 0.8 (`DEFAULT_P`), exactly the line the evaluation counts as a confident join |
| Scoring unknown label pairs as neutral | **refuted** | E0d, 18 paired cases: confident false joins 3 → 11 and 4 → 7 on the rooms scenes, worse fragmentation in all 16 lookalike cases. Different words usually do name different things; my "unknown is not different" was wrong |
| Ruler cells and the reference syntax (`is`, `new`, `at`) help | **not tested** | no agent used them in any trial: neither the tool description nor the packet showed a single example of the syntax |
| Belief agreement between repeats exceeds claim agreement | **not supported** | lower belief than claim F1 in E0 and in all five E2 comparisons, though missing items (50–60 of 87) weaken the measure |
| A fitted surface under 2,048 characters changes accuracy | **not tested where it matters** | E1 ran on Codex, which shows the full surface: 96/96 correct on both surfaces, with 68–94% more calls on the fitted one (help lookups). Claude Code, where the cap applies, was not run |
| Memory quality differed between arms | **not measurable with this instrument** | of the 12 questions, 7 are at ceiling or floor in every complete trial and 5 flip with no pattern; every question session also reread raw photos (1–20 times), so the scores measure evidence access more than memory |

Also learned: a documentation defect costs real calls (the guide promised value shapes it omitted, and 12 rejected
writes followed guide reads; one session made 20 empty queries on a parent photo); the botyard/nervelet physical
oracles work (52/52 checks) and are ready to host an agent; and the nervelet interface proposal is written but not
applied.

---

## 2. Where my round-1 design was wrong

These are mine, not the implementer's. Each becomes a rule in §4.

1. **E2 bundled changes.** Arm B was memory-first content, ruler-cell references and the one-call loop at once. When
   B moved a metric, nothing could say which change did it; when agents ignored cells, B still paid for the ruler and
   outlined-frame images.
2. **E2's questions were never piloted.** Exact frame sets without partial credit, exact counts of ambiguous
   categories ("cabinet" units, a sectional sofa) and one question everyone answers made an instrument with almost no
   signal. Allowing raw-photo rereading made it measure evidence access instead of memory.
3. **The identity measure was a proxy with a confound.** Label-blind best-IoU matching at 0.10 lets floor and room
   regions match furniture, and coarser regions in one arm change which truth items match at all.
4. **One composite pass/fail per pair, one run per cell.** Requiring four criteria at once from single trials turned
   noise into "no winner"; there was no primary metric and no statistical test.
5. **The E0c swap gate was impossible.** Two identical-pixel lookalikes swapped behind an occluder carry no
   information that could reveal the swap; no resolver can flag it.
6. **H3's cost argument ignored prompt caching.** Re-reading context is mostly cached and cheap; new content in each
   observation is not.
7. **The reply syntax was specified in a document, not at the point of use.** An agent can only use a form it is shown.

---

## 3. What to keep, change and stop

- **Keep** the one-call loop, as a latency and call-count win on the decent model (wall time −9% to −20%, output
  −16% to −26%). Do not claim cost savings for it.
- **Keep** memory in the observation, but test its content against its cost (R2, R4): the uncached growth came with
  images the agents did not use.
- **Keep** the conservative label factor; neutral scoring stays off (E0d). Fix synonyms through the agent's own kind
  declarations instead, which are implemented and untested live.
- **Change** how an identity reference becomes a join: today any explicit claim at p ≥ 0.5 forces one, and an `is`
  with no stated p is recorded at 0.8 (R2, R5).
- **Stop** judging memory by mission-style question sets until the instrument is validated (R1), and stop composite
  pass/fail gates on single trials.

---

## 4. Principles for round 2

1. **Measure decisions, not missions.** The memory's quality is made of a few atomic agent decisions: *is this a
   thing I already know, or new?*, *where is it in the image?*, *is the expected thing absent?*, *which thing did the
   user mean?* Each can be posed as a single call against a truth-labelled item. Hundreds of such items cost less
   than one mapping trial and give paired, powered comparisons. Full-loop trials come last, only to confirm.
2. **Reuse what exists before paying.** The 11 E2 stores, their transcripts and packets, the ARKit truth (the
   evaluator already computes each frame's visible annotation boxes with object IDs), and botyard's simulator (perfect
   identity truth for lookalikes, for free) are enough to build every probe set below.
3. **One change per comparison**, against a fixed control, on the same items.
4. **Validate the instrument before comparing.** Every probe set has a built-in check it must pass first: an easy
   variant that must score high (for example, only the correct candidate offered), a no-evidence control that must
   score near chance, and a pilot that drops items everyone gets right or wrong.
5. **One primary metric per hypothesis, a paired test, and a stopping rule**, fixed before running. Everything else is
   descriptive.
6. **Nondeterminism is measured, not averaged away.** Each probe set re-asks a subset of items to give test-retest
   agreement for free.
7. **Run cheap first, in waves.** The cheap model and half the items first; stop if nothing moves; the decent model
   only on what survives.
8. **Show every reply form at the point of use,** with one example, inside the tool description or packet.

---

## 5. The tests

Costs are estimated from round 1's own figures: a Codex session with no tools or images used 8.4k input tokens; E2
question sessions and mapping trials are in the E2 summary. Round-1 images are 256 × 192 and cheap. "Batched" means
one session answers 8 independent items, each with its own images, in randomized order; with direct API access
instead of a harness session, the per-item overhead roughly halves.

### R0. Re-grade E2 with truth identity (free; do first)

- **Questions.** Did pushed memory make the agents' identity decisions more *correct*, not only more frequent? Are the
  p values agents state calibrated?
- **Method.** For each agent sighting in the 11 stores, assign a truth object when the region's centre falls inside
  exactly one visible annotation box of that frame (the boxes `interface_room_questions.py` already builds from
  `context.visibility`) and the region covers under 40% of the frame; everything else is "unassignable" and counted.
  Then score every `same_as` claim the agents wrote: correct if both ends share a truth object. A reference to an
  entity handle is resolved to that entity's sightings as of the claim's own record time, and takes the truth object
  most of its assignable sightings share (ties unassignable).
- **Metrics.** Primary: pairwise identity precision of agent `same_as` claims, per arm. Secondary: recall on a fixed
  population (truth objects assignable in at least two frames); fragmentation and confident false joins on that same
  population; a reliability table of stated p against correctness; handle reuse after the reset.
- **Decision.** If memory-first precision is at least separate-write precision and its recall is higher, pushed
  memory helps identity; if precision falls, anchoring is real and R2's perception-first and confidence variants
  matter most. Either way this replaces E2's IoU proxy.
- **Cost.** No model calls; a few hours of evaluator work on the run archive.

### R1. A question instrument that can discriminate (cheap)

- **R1a, build and pilot.** Generate about 40 candidate questions from truth in four kinds that test memory: *where*
  (name a frame showing X), *with* (what was seen next to X), *which* (of two things, which was seen first, or on
  which side), *how many*, restricted to unambiguous categories. Score sets by Jaccard and counts by relative error,
  not exact match. Pilot once: a decent model with raw photos (answerability must exceed 0.8), and a no-evidence
  control (must be near chance). Keep the 16 questions with the most spread in the pilot, balanced by kind.
- **R1b, memory-only questions on the existing stores.** Run the 16 questions against each of the 11 E2 stores in a
  fresh session with raw-photo viewing disabled, so answers come from memory alone. This compares the arms' memories
  without new mapping runs.
- **Metric.** Primary: memory-only score per store, compared between arms paired by model and repeat.
- **Cost.** R1a about 0.3M input tokens; R1b 11 sessions, roughly 1M.

### R2. Identity decision probes (the core of round 2)

- **Hypotheses.** H1 (situated memory), H4's visual half (outlined earlier frames), H14 (verbal confidence) and the
  order question (memory first or perception first), each as one change against a control.
- **Items.** 80 truth-labelled decisions. 50 from ARKit, built from real E2 sightings: the current clean frame and a
  region, plus up to five memory candidates from the frames before it, with the answer being one candidate or "new".
  30 from botyard lookalikes, with perfect truth: two same-model cars or drones across an occlusion, a swap, and a
  thing that left. In one decision of four, add a canary candidate from another scene.
- **Variants.** V0 text candidates (handle, label, earlier frame name) with the clean current frame; V1 V0 plus the
  outlined earlier frames; V2 perception-first (the agent labels the region first, then sees V1's candidates in a
  second turn); V3 V1 with the five-word verbal confidence scale instead of numeric p. Plus the validity check:
  V-easy, which offers only the correct candidate and "new", must score above 0.9 before anything else is compared.
- **Controls against list effects.** Candidate order rotated by a recorded seed; position of the correct candidate
  balanced across items.
- **Metrics.** Primary: decision accuracy (right candidate or right "new"), V1–V3 each against V0, McNemar on the
  paired items. Secondary: confident false joins (a wrong candidate chosen at p ≥ 0.8, or "likely" and above);
  missed joins; Brier score of stated confidence; pick rate by list position among wrong picks; canary acceptance;
  test-retest agreement on a 40-item re-ask; uncached tokens per decision.
- **Waves.** Wave 1: the cheap model, 40 items, V-easy and V0–V3. Stop if no variant differs from V0 by more than 10
  points and none lowers confident false joins; otherwise wave 2 runs the remaining 40 items, then the decent model
  on V0 and the best variant.
- **Power.** 80 paired items detect a difference of about 15 points in accuracy at the usual 5% level; wave 1 is a
  screen, not a verdict.
- **Cost.** Wave 1: 200 decisions, about 25 batched sessions, about 0.5M input. Everything: about 520 decisions, about
  1.3M input and 0.2M output, under an hour at a concurrency of four.

### R3. Where the agent points (localization precision)

- **Hypothesis.** H4's syntax half: at the floor, a ruler-cell range is at least as accurate as a typed pixel box, more
  repeatable across runs, and its stated precision is honest.
- **Items.** 40 truth objects in 40 ARKit frames, named by category ("the sofa").
- **Variants.** Typed box; ruler-cell range (the ruler shown in the margin, one example of the syntax shown).
- **Metrics.** Primary: truth-box centre inside the agent's region widened by its stated doubt (1.5 px for boxes,
  half a cell for cells). Secondary: IoU with the truth box; repeatability (IoU between two samples); how often each
  model uses the syntax when shown one example.
- **Decision.** Cells become the floor default if they are at least as accurate and more repeatable for the cheap
  model. If boxes win for the decent model, both stay, and `sigma_px` becomes required rather than optional.
- **Cost.** About 200 localizations, batched ten per session: about 0.25M input.

### R4. Lean packets (free, then folded into R2)

- **Hypothesis.** Most of the uncached growth comes from images the agents did not use (the ruler and outlined
  frames on every observation). Text-first packets, with images only when there are candidates to compare, cut
  uncached input per observation by at least a quarter.
- **Method.** Recompute the token size of the 20 × 11 E2 packets with and without each image, using the provider's
  image-token rule; take R2's V0-against-V1 accuracy difference as the benefit side.
- **Decision.** If V1 does not beat V0 by at least 5 points in R2, packets default to text, with images on request.
- **Cost.** None beyond R2.

### R5. How an explicit claim becomes a join (free, from R0 and R2)

- **Correction to my first draft.** I proposed lowering `DEFAULT_P` below 0.8. That cannot work: `things.py` forces a
  join for any trusted explicit `same_as` whose mean p is at least `JOIN_P` (0.5), and one claim's p is used as it is,
  whatever the producer's trust weight. A default of 0.6 would still force every join; it would only stop being
  counted as "confident".
- **Hypothesis.** A different explicit-join policy (claims below a threshold do not force a join and stay open
  identity questions; or a claim's p is pulled toward 0.5 by its producer's trust before the test) gives a better
  trade-off between fragmentation and false joins, provided the agents' stated p carries information (R0 or R2 AUROC
  at least 0.6). If it carries none, no threshold helps, and the next lever is a second judgment on doubtful
  references.
- **Method.** Replay the scripted E0 trials with p drawn from the measured reliability tables, and resolve the E2
  stores under each policy; nothing is written.
- **Metric.** The fragmentation / false-join frontier per policy; pick the dominating policy or the knee.
- **Cost.** None.

### R6. Vocabulary retrieval (cheap; round 1's E4, loci arms only)

- **Hypothesis.** H5: loud misses and kind lines bring retrieval under paraphrase to at least 95% for the decent
  model.
- **Items.** 16 questions (8 objects × 2 paraphrases, including couch/sofa and quadcopter/drone) on the seeded store.
- **Variants.** Today's `find` with loud misses switched off; loud misses on. The files baseline waits until its
  isolation exists.
- **Metric.** Retrieval within two calls, paired by question.
- **Cost.** 8 sessions, about 0.5M input.

### R7. Reacquisition in the loop, lite (bridges to E5 and E6)

- **Hypothesis.** The R2 winner holds up when the decision arrives at a real moment in a running loop.
- **Method.** Run the botyard lookalike scenario with the privileged controller, but at each reacquisition event,
  hand the identity decision to the model as an R2-style card; the controller follows whatever the model chose.
- **Metrics.** False target switches; reacquisition correctness and delay.
- **Cost.** 5–10 decisions per run; four runs, about 0.2M input.

### R8. Confirmation trial (only after R0–R6)

- **Method.** Four mapping trials (two models, two repeats) with the chosen packet, reply syntax shown by example,
  the chosen confidence form and threshold, and R1's memory-only questions. Compare against the existing E2
  separate-write stores, already scored memory-only in R1b, so no new baseline trials are needed.
- **Metrics.** R0's truth identity metrics and R1's memory-only score, against the E2 baseline.
- **Cost.** About 7M input tokens (mostly cached), roughly a third of E2, and only if the earlier results justify it.

### Deferred

- **Claude Code surface (original H13).** The fitted surface is now the default; what remains is whether help lookups
  cost Claude Code agents as many calls as they cost Codex agents (68–94% more). Worth one small run of eight
  late-op tasks with Haiku, two repeats, when a Claude Code slot is free; it does not block anything.
- **Belief stability (H15)** is retired as a hypothesis. Test-retest agreement stays as a metric in R2 and R0.
- **Live E5/E6** wait for R7.

---

## 6. Order, stopping and budget

| Step | Depends on | Model cost | Wall time | Decides |
| --- | --- | --- | --- | --- |
| R0 | Dan's E2 archive | none | hours of evaluator work | whether pushed memory made identity more correct; agent calibration |
| R4, R5 | R0 (R5); packets (R4) | none | minutes | packet content default; the explicit-join policy |
| R1a, R1b | truth, E2 stores | ~1.3M input | ~1 hour | a valid memory instrument; memory-only comparison of the E2 arms |
| R2 wave 1 | R0 items | ~0.5M | ~20 min | whether presentation matters at all (stop if not) |
| R2 wave 2 | wave 1 moves | ~0.8M | ~30 min | the packet and confidence form |
| R3 | none | ~0.25M | ~15 min | cells or boxes at the floor |
| R6 | seeded store | ~0.5M | ~15 min | loud misses |
| R7 | R2, botyard | ~0.2M | ~30 min | whether the decision holds in a loop |
| R8 | all above | ~7M (mostly cached) | ~2 hours | confirmation |

Everything before R8 costs about 3.5M input tokens. The sessions are short, so much of that is uncached: expect an
uncached volume comparable to or somewhat above E2's 2.5M. What it buys is different: seven independent comparisons,
each with a primary metric, a paired test and a stopping rule, run in parallel in about two hours, where E2 gave one
underpowered comparison in 3.3 sequential hours. The decisive free steps (R0, R4, R5) come first, and R2's wave 1
(about 0.5M) decides whether the larger waves are needed at all. Two levers cut the rest: direct API calls instead of
harness sessions (the 8.4k-token session overhead disappears, roughly halving input), and batches of up to 16 items
per session if the pilot shows no accuracy drift by position within a batch. Paid steps still need Dan's go-ahead
each time.

---

## 7. What to build

- **`src/loci/eval/truth_identity.py`**: truth assignment of agent regions from the frame's visible annotation boxes
  (centre inside exactly one box, region under 40% of the frame), pairwise identity precision and recall of `same_as`
  claims, a fixed assignable population, and the reliability table. Used by R0, R5 and R8.
- **`src/loci/eval/probes.py`**: a probe-set format (item, images, candidates, truth answer, variant, seed), a batched
  runner over the existing harness adapter (`harness.py`, one session per batch, images through a small MCP probe
  server like E1's), strict JSON answers, and paired analysis (McNemar, Brier, position bias, test-retest). Used by R2,
  R3, R6 and R7.
- **Probe builders**: ARKit identity items from E2 sightings and truth; botyard lookalike items from simulator truth;
  localization items from annotation boxes.
- **`interface_room_questions.py` v2**: the R1 kinds, partial-credit scoring, the pilot filter, and a memory-only mode
  that disables raw-photo viewing in question sessions.
- **Documentation fix**: one example of each reply form in the mapping feed's tool description and in the packet's
  first lines, within the 2,048-character budget.
- **No changes to the record**; the explicit-join policy changes only after R5, recorded in STORE §12 with its rule.

Results go to `e2e/bench/INTERFACE-ROUND-2-RESULTS.md` and FINDINGS.md's log, with every failed or stopped wave kept.
