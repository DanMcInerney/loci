# Fidelity spec: from the floor to the ceiling, better over time

Status: **proposed 27 September 2026, not built.** VISION.md says what loci is for; VISION-SPEC.md built most of its
trunk; E2E-SPEC.md and PR #2 built the continuous mapping loop. This spec is the next step: a store in which a poor
start (one cheap camera, a best-effort agent) becomes a good map over time, a well-instrumented robot is good from its
first photo, and a smarter model later makes the same record better. It names the data, the interface, the tests and
the e2e ladder that judges it.

Every question here is settled by STORE.md's rules, in order: future-proof, simple, elegant. Policy (what matters,
when to consolidate, what to trust) stays in prompts; loci keeps the memory and does the arithmetic.

---

## 0. The claim this spec makes testable

| Axis | Claim |
| --- | --- |
| Time | At the floor, doubt starts wide and shrinks as observations accumulate; error shrinks with it; stated 95% regions hold the truth at every moment, not only at the end |
| Sensors | The same store and code path give a good map from the first photo when the robot declares a rig, poses, depth and commanded moves with their accuracy |
| Models | A stronger model reprocessing the same saved evidence improves the record without new data; the weaker model's claims are outweighed, never deleted or duplicated |
| Sessions | An agent session that loses its context (compaction, restart, a model swap) resumes from the store in one call and does not re-create what it already recorded |

## 1. The principle

Fidelity comes from **constraints accumulating in the record and a joint fit that re-solves everything, the past
included**. The agent contributes observations and judgments (what this is, whether it is the same one, roughly how
far, what it commanded). loci contributes the fit: poses, positions, sizes, calibrations and identities with doubt,
recomputed from all claims at each resolve. Photo 1's sofa improves when photo 200 arrives.

Three consequences:
1. **Unknowns are estimated, not typed in.** A wheel's metres per rotation, a camera's field of view, a depth
   model's scale: each starts as a prior and is fitted (F1).
2. **Weak claims are welcome.** A rough range, a known size of a kind, "the chair is in front of the sofa": a cheap
   model can say these honestly, and hundreds of them narrow the fit (F3, F4).
3. **The agent never restates a belief.** A fitted number copied back as a claim would be counted as independent
   evidence and make the store falsely sure (F8).

Three loops run at different speeds, and the store is what joins them:

| Loop | When | Who | What it adds |
| --- | --- | --- | --- |
| Fast | every observation | the agent (and the robot's software) | rough sightings, commands, short notes; deliberately low fidelity |
| Consolidation | every K observations, or when the agenda says doubt is worth attacking | the agent (or a subagent) | reviewed identities, labels, ranges, size priors, relations; this is where fidelity is won |
| Reprocessing | occasionally, offline | a newer or larger model | reinterpretation of all kept evidence |

## 2. The floor and the ceiling

| | The floor | The middle | The ceiling |
| --- | --- | --- | --- |
| The feed writes | pixels; the command the robot executed, in actuator units (rotations, steering units) | + intrinsics, capture time; depth with a stated relative sigma | + native poses with a stated sigma, a `loci.rig`, depth, commands in metres with the controller's accuracy |
| Unknown at start | metres per rotation, degrees per steering unit, field of view, every range | ranges beyond depth, depth scale per frame | little |
| Where metres come from | size priors of kinds (F3), a stated range, a known distance; commands only through a fitted calibration | depth, triangulation (PR #2) | all of the above, narrow |
| Expected map | wide doubt at first, shrinking over time | reasonable after a few dozen photos | good at the first photo |

The ceiling must be good out of the box: every rig-level input is written by the robot's software (the feed) with its
error model, never transcribed by the agent (PR #2 did this for poses, cameras and clocks).

---

## F1. Calibrations: unknowns the store estimates

**Why.** The floor robot does not know how far a wheel rotation moves it or its camera's field of view. These must
be fitted from evidence, with doubt that shrinks, and never invented.

- **Claim.** `loci.calibration` (observation) on a device subject (`robot`, a rig camera, a producer family):
  `{"parameter": "<name>", "value": x, "units": "<unit>", "prior": true}` with `sigma` or `relative_sigma`. The
  parameter names are a small open set: `m_per_<unit>` (an actuator's metres per unit, e.g. `m_per_rotation`),
  `deg_per_<unit>` (a turn per unit), `hfov_deg`, `clock_offset_s`, `depth_scale`. Extension names are accepted
  (`acme.gripper_offset_m`) and kept, fitted only once a resolver knows them.
- **Belief.** Each named parameter is a variable in the joint fit, with its priors as residuals. This generalises
  motion.py's per-family length factor (`scale_sigma`, fitted in log scale), which becomes `depth_scale`/
  `m_per_*` for that family. V4's field of view with doubt becomes `hfov_deg`'s prior.
- **Answer.** `query("calibrations")`: per parameter the priors (who, value, doubt), the fitted value, its 95%
  interval, the number and kinds of constraints behind it (`"14 commanded moves, 3 size cues, 1 loop closure"`),
  and `"prior only"` when nothing but priors constrain it.
- **Honesty.** Without a metric cue (a size prior, a known distance, depth, a metric command) a fitted
  `m_per_rotation` keeps its prior's doubt: commands in rotations relate moves to each other, not to metres.
- **Module.** `calibration.py` (new): the variables, their priors and the answer; the fit stays in posegraph.py/
  motion.py, extended to carry named parameters. Record layer unchanged.
- **Tests.** A scripted robot with a hidden `m_per_rotation` 0.21 and a prior 0.2 ± 50%: after 10 commanded moves and
  one size cue the interval holds 0.21 and is narrower than the prior; with no metric cue it stays as wide as the
  prior; two producers' priors on one parameter combine by trust; an extension parameter round-trips unfitted.

## F2. Commanded moves in actuator units

**Why.** "Move 5 wheel rotations, then look" is how a floor robot gets metres over time, through F1.

- `loci.motion` accepts `command` in place of `shift_m`/`turn_deg`: `{"actuator": "wheels", "amount": 5, "unit":
  "rotation", "direction": "forward"}` and/or a turn `{"actuator": "steer", "amount": -2, "unit": "step"}`, with a
  `relative_sigma` (the controller's repeatability; default stated in the vocabulary and named in `how`). The fit
  converts through `m_per_rotation` / `deg_per_step` (F1). `shift_m` stays for moves known in metres.
- The robot's software writes executed commands (the feed at every rung); the agent writes a command only when it is
  the one executing it by hand.
- **Tests.** A square of four commanded legs closes within its doubt once the calibration is fitted; a command with
  an unknown actuator unit is a `LociError` naming the calibrations that exist; the path's scale doubt equals the
  calibration's.

## F3. Ranges from sizes

**Why.** A single image from a cheap model has no depth, but the model knows a door is about 2 m tall. With the
field of view (F1) a box's angular size gives a range, with honest doubt.

- `loci.kind` gains optional `size_m: {dimension: m}` and `size_relative_sigma` (a kind's typical size, declared
  by the agent; loci ships no size table: least prescription). `loci.size` on a thing (exists) is used the same way.
- **Lift.** A box sighting with no depth, range or position, whose thing or kind has a size and whose photo has a
  field of view, gets `range = size · f / extent_px` along that dimension. Doubt combines the size's, the field of
  view's, ±2 px (or 10%) of box extent, and nothing from a dimension whose box edge touches the image border
  (truncated). `how` names the assumption: `"size of door (2.0 m ± 15%), field of view 70° ± 25°"`.
- Depth, a stated range, an explicit position and triangulation keep precedence; a size range is the weakest source.
- **Tests.** A door 3 m away with a 2.0 m ± 15% prior: the range interval holds 3 m; a truncated box gives no range
  from that dimension; no size gives unknown, with the fix "declare the kind's size, or state a range".

## F4. Relations (gated: built only if L1 shows agents want them)

**Why.** "The chair is in front of the sofa" is easy for a cheap model and hard to turn into metres; it still narrows
a fit and flags contradictions.

- `loci.relation` on a subject: `{"to": <subject>, "relation": "in_front_of" | "behind" | "left_of" | "right_of" |
  "above" | "below" | "on" | "inside" | "near"}` with `p`, in the camera frame of the photo it cites.
- Enters the fit as a soft one-sided constraint only when both subjects are in one island; a belief that violates a
  relation held at p ≥ 0.8 becomes an agenda item.
- **Gate.** Build after rung L1 (§E) only if agents wrote such relations in notes in at least a third of trials.

## F5. Categories, descriptions and search

PR #2 asked agents for short category labels, with descriptions in notes. Completing it:
- `loci.sighting` and `loci.label` gain an optional `description` (≤ 200 characters). Identity, counting and kinds use
  the category (`label`); the description is shown, searched and kept.
- **The categories in use** (distinct labels with counts) are part of every observation (§I2) and of the brief, so a
  model reuses "sofa" instead of inventing "couch".
- `find(text)` with no hit returns `near`: up to 10 things whose category or description shares a word or whose kind
  is the text's kind, and the store's categories, so the agent does the semantic match. No synonym table in loci.
- **Tests.** "grey sofa" then `find("couch")` returns no hit and lists the sofa in `near`; two sightings labelled
  "sofa" with different descriptions join as one thing.

## F6. Consolidation: a review of the recent past

**Why.** Reviewing the last 50 photos together, knowing what was learned since, is where a floor map gets better.

- `view(kind="review", last=N)` or `view(kind="review", photos=[...])`: pages of contact sheets (up to 16 thumbnails
  per image), each photo with its sightings drawn and labelled by thing handle, category and p; plus a compact table:
  per photo, its time, pose state and command; per thing, its category, the photos it appears in, placed or why not,
  its radius, and open identity questions (p between 0.2 and 0.8). Under 1,500 tokens of text per page.
- The agent answers with one batch (same_as, relabels, retractions, ranges, sizes, relations).
- **Trigger.** The feed (or the harness) sends a `consolidate` event every K observations (K = 20 in tests) and when
  the agenda's top item exceeds a threshold. A Claude Code agent may hand it to a subagent; the store does not care.
- **Tests.** The review renders for 60 photos in under 2 s; every drawn handle resolves back as a subject; a same_as
  written from the review joins the two things at the next resolve.

## F7. The brief and the agent's own progress

**Why.** Compaction erases what the agent understood but did not record. One call must bring a fresh session back.

- `view(kind="brief")`, under 800 tokens: the mission; now (store time, robot's last pose or its state); counts; the
  calibrations (fitted, marked "derived: do not restate"); the things of interest with their state; what changed
  since this producer family's last brief; the top 5 open questions; the categories in use; the latest
  `loci.progress`.
- `loci.progress` (declaration on `place`, latest per family wins): `{"text": ≤ 500 characters, "next": ≤ 200}`, the
  agent's note to its future self (what it was doing, what it planned). Never read as evidence about the world.
- **Delivery.** Portable: the feed returns the brief with a session's first observation and after any reset. Claude
  Code: a SessionStart hook (startup, resume and after compaction) runs `loci brief PLACE` and adds it as context.
  Codex: the same through the feed; an AGENTS.md block says to call it after any gap.
- **Tests.** The brief of the 60-photo scripted store is under 800 tokens and names every fitted calibration; a
  progress note round-trips; "changed since" lists exactly the claims written after the last brief.

## F8. No restating beliefs

- When an agent claim (`loci.position`, `loci.size`, `loci.distance`, `loci.calibration`, a sighting range) lies
  within a quarter sigma of the current belief for its subject, and cites no evidence beyond what that belief already
  rests on, the write succeeds and returns a warning: `"restates a belief loci derived (...); counted as independent,
  it would overstate certainty"`. The claim is recorded but carries weight 0 in fits (kept as an endorsement).
- **Why a warning, not a refusal.** An agent may reach the same number independently; rung L1 measures how often
  agents restate, and STORE §12 then decides whether to refuse.
- **Tests.** A position copied from `at` warns and does not narrow the fit; the same number with a new photo cited
  does not warn.

## F9. Write feedback

- `claim` (single or batch) returns, per draft: the claim ID, its canonical subject, the thing a sighting joined (its
  handle), and placed (`within_m`) or why not, plus any F8 warning. If that needs more than 1 s of resolving, the
  answer says `"pending"` and the next brief or review shows it; a committed write stays committed if the summary
  fails.
- **Tests.** A batch of three sightings reports each one's thing; a sighting that cannot be placed says why and names
  the fix.

## F10. Speed for long runs

VISION-SPEC V8 step 2 (the incremental resolve) is a prerequisite for F9 and for any run past a few hundred photos.
Budgets, measured by e2e/timing.py and checked in L0: a resolve after one new photo under 1 s at 300 photos; a full
resolve under 5 s at 540 photos (V8 step 1's unmet target).

---

## I. The interface, as the agent sees it

1. **The loop tool** (the feed's `next_photo`, generalised as `next(completed=..., wait_s=...)`): returns the next
   observation, or a `consolidate` or `brief` event.
2. **An observation** carries: the image; the neutral photo ID; what the robot's software already recorded for it
   (listed, not to be re-claimed); the command executed since the last photo; the things believed in view or nearby
   with handle, category and doubt (projected into this photo when a pose exists); the categories in use.
3. **Writes**: one `claim` batch per observation (F9). **Reads**: `query` with typed schemas for the common ops
   (`at`, `measure`, `find`, `calibrations`, `agenda`, `changes`) and `view` (`brief`, `review`, `world`).
4. **Teaching**: a loci skill (Claude Code) and an AGENTS.md block (Codex), each with one worked example per rung:
   a rough floor observation with a size prior and a command, a middle observation with depth, a ceiling observation
   that only labels. Examples show rough estimates and honest unknowns equally.

The five verbs stay (`add`, `claim`, `retract`, `view`, `query`); the loop tool belongs to the feed, not to loci.

---

## E. The e2e ladder

### E1. Harnesses and models

One harness per ladder run, never compared across harnesses. The pairs are `eval/profiles.py`'s:

| Harness | Cheap | Decent |
| --- | --- | --- |
| Codex (one session per trial) | `gpt-6-luna`, effort `xhigh` | `gpt-6-sol`, effort `high` |
| Claude Code (one session per trial) | `claude-haiku-4-5`, effort default (it takes no effort setting) | `claude-sonnet-5`, effort `xhigh` |

Native file and shell tools stay off (PR #2's isolation) in every rung except the one arm in L3 that turns them on.

### E2. Data and feeds

- **Scene.** ARKitScenes capture `42446103`, the 60 photos PR #2 prepared (`e2e/results/continuous-mapping/
  prepared`), reused so evidence is constant. Truth, held out: the 3D annotation boxes, the mesh extent, LiDAR depth,
  the trajectory. L6 adds a second ARKitScenes room and EuRoC `V1_01_easy`.
- **Commands at the floor.** Derived from the true trajectory between consecutive photos: forward and lateral
  travel in wheel rotations with a hidden `m_per_rotation` (0.21 at seed 1, 0.33 at seed 2), yaw in steering steps
  with a hidden `deg_per_step` (4.0, 6.5), each with 5% noise. The handheld capture's height and roll changes are
  not commanded; the command's stated `relative_sigma` (0.15) covers them. Recorded in the run's edits.
- **Rungs.** Floor: pixels + commands in actuator units. Middle: + intrinsics, capture time, MapAnything depth with
  relative sigma 0.3. Ceiling: + native poses (sigma 0.35 m), a declared rig, depth, commands in metres (sigma 5%).
- **Events.** A `consolidate` event after photos 20, 40 and 60. A **reset** after photos 20 and 40: the session ends
  and a fresh one starts with only the store (it gets the brief with its first observation). Resets stand in for
  hours of compaction: deterministic, worst case, and they keep input tokens linear in photos, not quadratic.

### E3. Checkpoints and metrics

Every metric is taken at checkpoints after photos 10, 20, 30, 40, 50, 60, on a snapshot of the store as known at
that record time (mapping_grade's completed-prefix snapshots). A trial's result is a curve, not a number.

| Metric | Definition |
| --- | --- |
| Placed share | matched relevant truth objects whose thing has a metric position |
| Position error | median point-to-box distance of matched, placed things (category-aware, many-to-one; PR #2's matcher) |
| Doubt | median stated 95% radius of placed things |
| Coverage | share of placed, matched things whose 95% region reaches their true box; gate ≥ 0.90, or no metres claimed |
| Room extent | the store's `space` rectangle against the mesh's, error and whether its interval holds |
| Calibration | fitted `m_per_rotation` and `deg_per_step` against the hidden values: error, interval holds, width against the prior's |
| Identity | things per matched truth object (fragmentation); confident wrong joins (p ≥ 0.8 across two truth objects); confident wrong splits (p ≤ 0.2 within one) |
| Labels | category accuracy of matched things; ECE where distributions are given |
| Continuity | after each reset: new things created within 5 photos that match an existing thing of the same category within its radius (duplicates); whether the brief was read; seconds to the first write |
| Interface | validation errors per call; F8 warnings (restatements); share of observations with a command used, a size prior declared, a range stated, a relation in notes |
| Cost | seconds, input and output tokens (cached apart), and dollars per photo where the harness reports them |

Curve summaries: the slope of error and of doubt over checkpoints (should be at most 0), the area under the error
curve, and the checkpoint at which coverage first fails, if any.

### E4. The rungs

Each rung answers one question. Each paid rung has a free twin (L0's scripted agent on the same feed and events)
that runs first: **a paid rung failing where its twin passes is an interface or guidance finding; a twin failing is a
loci finding**, fixed before any paid rerun. One seed unless stated. All trials of a rung run concurrently.

| Rung | Question | Setup | Trials | Wall time |
| --- | --- | --- | --- | --- |
| **L0** free | Does loci's math deliver the curve? | scripted agent (label noise, box jitter, 10% wrong same_as, rough size priors, commands); floor, middle, ceiling; 60 photos; resets and consolidations; pytest-xdist cases | 6 cases × 2 seeds | < 5 min, no money |
| **L1** usage | Do the agents use the building blocks? | floor; 20 photos; one reset at 10; one consolidation at 20 | 2 (both models) | ~7 min |
| **L2** the floor curve | Does fidelity rise over time, honestly? | floor; 60 photos; resets at 20, 40; consolidations at 20, 40, 60 | 4 (both models × 2 seeds) | ~25 min |
| **L3** attribution | What produces the gain? | decent model; L2's setup with (a) consolidation off, (b) resets off, (c) native tools and subagents on | 3 | ~25 min |
| **L4** sensors | Do sensors raise fidelity, and is the ceiling good at once? | middle and ceiling; 60 photos; L2's events | 4 (both models × 2 rungs) | ~25 min |
| **L5** future-proofing | Does a stronger model improve the same record? | L2's cheap-model store, seed 1; the decent model runs one consolidation over all 60 photos (review pages), no new evidence | 1 | ~10 min |
| **L6** generality | Does it hold elsewhere? | decent model; a second ARKitScenes room and EuRoC `V1_01_easy`, floor and ceiling | 4 | ~25 min |
| L7 later | Closed loop | botyard: the agent chooses the commands | (next spec) | |

About 18 paid trials in total. Measured so far: GPT-6 Sol, high, took 334 s for 20 photos with 2.25M input tokens
(2.18M cached) and 13k output (e2e/bench/OPUS-FOLLOWUP.md); resets keep a 60-photo trial near three times that.
L1 measures cost per photo for both models of the chosen harness; the ladder's projected cost is written to the plan
before L2, and a run stops at a spend ceiling set in its config.

### E5. Decisions each rung feeds

| Observation | Change it points to |
| --- | --- |
| L1: few commands, size priors or ranges used | guidance and examples (§I4), not loci's math |
| L1: validation errors above 10% of calls | typed schemas for those claims |
| L1: restatements above 5% of geometry claims | F8 becomes a refusal (STORE §12) |
| L1: relations stated in notes in ≥ a third of trials | build F4 |
| L1/L2: duplicates after a reset above 20% of things re-seen | the observation's nearby-things list and the brief (§I2, F7) |
| L2: coverage fails at a checkpoint where L0 passes | the agent's stated doubt is too narrow: guidance; where L0 fails too: loci's fit |
| L2: doubt does not shrink while evidence grows | the fit is not using a block (check F1-F3 constraints in `calibrations`) |
| L3: consolidation off costs little | consolidate less often (cheaper), or improve the review view |
| L3: native tools help | ship the skill's subagent pattern; consider it in the default loop |
| L4: ceiling first checkpoint poor | the feed's rig-level inputs or their error models, not the agent |
| L5: no gain, or things duplicated | reprocessing guidance, or F8/F9 feedback |

### E6. Acceptance, fixed before any run

- **Hard gates** (any failing trial fails the rung): coverage ≥ 0.90 at every checkpoint or no metres claimed; at
  most one confident wrong identity per trial; every trial completes its photos; the free twin passes.
- **Monotone** (medians over the trials of a rung; a violation fails it): at the floor, doubt and error at photo 60
  are at most those at photo 20; the ceiling at most the middle at most the floor, at every checkpoint; the decent
  model at most the cheap one at photo 60; L5's reprocessed curve at most L2's at photo 60.
- **Calibration**: the fitted interval holds the hidden value at every checkpoint; when a metric cue exists, its
  width at photo 60 is at most half the prior's.
- **Ceiling**: at photo 10, matched furniture within 0.5 m of its box (median), coverage ≥ 0.90.
- **Tracked, not gated**: absolute errors, costs, the gap between models, continuity.

### E7. Outputs

Per trial: the plan, feed events, transcript, the store, checkpoint snapshots and grades, and a world page whose
time slider steps through the checkpoints (the floor's doubt should visibly shrink). Per rung: `results.json` and a
RESULTS.md table of the curves, gates and costs. Results go to FINDINGS.md's log; new tests to TESTING.md; decisions
to STORE.md §12 with their rule.

---

## B. Build order

Model-free, each with unit tests at the test-audit bar and run in parallel. Owners are the modules named.

1. **B1** F1 and F2: `calibration.py` (new), motion.py and posegraph.py (named parameters), vocabulary.py.
2. **B2** F3: floor.py (size ranging) and kinds.py (`size_m`).
3. **B3** F7 and F5: views.py/upkeep.py (brief, categories), entities.py (`find`'s `near`), vocabulary.py
   (`description`, `loci.progress`).
4. **B4** F6: views.py/render.py (review pages).
5. **B5** F8 and F9: place.py, mcp_server.py (write feedback, restatement warning).
6. **B6** F10: incremental.py (V8 step 2).
7. **B7** the ladder: mapping_prepare.py (commands with hidden calibrations, rungs), mapping_feed.py and
   mapping_run.py (consolidate and reset events, the brief on a session's first observation), mapping_grade.py
   (checkpoint curves, calibration and continuity metrics), a scripted agent v2 (L0), the loci skill and AGENTS.md
   block (§I4).
8. **B8** F4, only if L1 passes its gate.

L0 must pass before L1; each later rung starts only after the previous one's decisions (E5) are applied.

## D. Decisions this spec proposes (for STORE §12 when built)

| Question | Proposal | Rule |
| --- | --- | --- |
| Where do unknown calibrations live? | Priors as claims, fitted values as beliefs; never typed in as facts | Future-proof |
| Does loci ship typical sizes? | No: the agent declares a kind's size; loci does the geometry | Simple (least prescription) |
| How is compaction tested? | Resets that keep only the store, at fixed photos | Simple (deterministic, worst case) |
| How does a fresh session resume? | One brief under 800 tokens, from the feed or a harness hook | Elegant |
| A restated belief? | Recorded at weight 0 with a warning; refusal decided by L1's data | Future-proof |
| Semantic search? | Near misses returned for the agent to match; no synonym table | Simple |
| Comparisons | Two models in one harness; never across harnesses | Simple |

## Q. Open questions for Dan

- The hidden calibration values and command noise per seed (proposed above).
- Whether L3's native-tools arm should become the default loop if it helps.
- K for consolidation (20) and the reset interval (20) as defaults outside tests.
- Whether EuRoC's L6 floor rung should use the drone's own commanded moves (from the truth, as here) or none.
