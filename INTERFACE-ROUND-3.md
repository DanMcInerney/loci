# Agent interface, round 3: measure the unit of work, keep only what earns its place

Status: **design 28 September 2026; X0, X1, X4, X5 (two arms) and the X2b pilot run by 29 September; X2, X3, X6, X7 not run.** Supersedes the unrun parts of
[INTERFACE-ROUND-2.md](INTERFACE-ROUND-2.md). Models: Claude Haiku 4.5 (floor) and Claude Sonnet 5.5 at high effort
(the strong model), through Claude Code. Today's results below used Opus 5.5 at medium effort as the strong model. Round 2's experiments and the mapping loop have now run on both Claude models
(§2, FINDINGS.md); they already sort some elements into core, aid and delete.

---

## 1. The question, stated for the future

A perfect model will read raw sensor data (camera frames above all, with GPS, compass, IMU or a rangefinder beside
them) and write what it measured straight into loci: which things, of what kind, where in the frame, how far away,
whether each is one it already knows, and what it looked for and did not find. It needs nothing else from the
interface except a way to ask loci for the bookkeeping (distances, changes, where was X when). That record is the core
interface. Everything else we have built for agents (ruler cells, outlined earlier frames, verbal confidence, ordering
modes, image policies, loud misses) is scaffolding for today's weaker models.

So round 3 asks one question per interface element: **does it help, and whom?**

| Removing it costs the strong model more than the margin | Adding it helps Haiku more than the margin | Verdict |
| --- | --- | --- |
| yes | any | **core** |
| no | yes | **optional aid**, off by default for strong models |
| no | no | **delete** |

Simplicity is the default: an element stays only if the data says so. As models improve, aids fall out of use on
their own, and the core is what a perfect model would write anyway. That is the future-proof test.

---

## 2. What we know going in

**X1, the write form (done, $50.60; FINDINGS.md).** The core record is adopted: at 90%, non-inferior for Sonnet 5.5
on simulator and real frames, a clear aid to Haiku on the simulator (+0.11 F1), flat for Haiku on real rooms, with
fewer confident false joins and a range for every thing. X4's replay settles decision 2 (`new` writes nothing) and
finds a fourth store gap: a single-photo range pre-empts the multi-view fit (`triangulation.apply`), so the record's
ranges made memories worse. Before X2 and X5, loci should combine a model's range with geometry, weighted by that
model's measured range reliability (Sonnet about 1.25 times off with 79–88% coverage; Haiku 1.4–1.8 times with
31–66%); the free replay confirms the fix before any spend. Fragmentation (1.2–2.1 things per object) is the main
identity problem left.

**X0, the ceiling (done, free; FINDINGS.md).** Perfect records replayed into loci do not rebuild the truth: recall
0.981, 8 things mixing objects, positions 0.14 m median at 89% coverage, 0 of 5 removed things called gone. Before
X1–X4 could be read, these needed decisions: (1) a trusted `same_as` below p = 1 lost to a lookalike's geometry (at 0.99,
12% of sightings misjoined); (2) whether the record's `new` is a judgement ("not any shown candidate of this kind") or
says nothing; (3) overlapping same-label boxes in one record merged; (4) absence ignored labels without a loci kind;
(5) the record's absence needs a miss rate. **(1), (3) and (4) are fixed in the store** (STORE §12): at p 0.9–0.99,
misjoins fall to 0.9% and things per object to 1.000. (2) is decided from data: X4 replays both translations. The
positions-with-covariance bug it found is fixed.

**Round 2 re-run on Claude** ($13.62 for R1a, R2 on both models, R3 and R6; details in FINDINGS.md):

| Element | Haiku | Opus 5.5 medium | Verdict by §1 (provisional) |
| --- | --- | --- | --- |
| Ruler cells instead of pixel boxes (R3) | 10% → 65% of targets hit (p < 10⁻⁶) | 85% → 80% (no difference) | **aid** for weak models; boxes stay core |
| Earlier-view images of each candidate (R2 V1 against V0) | 35% → 35% | 53% → 75% (+22, p ≈ 0.02) | **core**: text candidates alone are no better than no image |
| Perception first (R2 V2) | 40% | 72.5% | no gain over V1; likely delete |
| Verbal confidence (R2 V3) | confident false joins 8 → 21 of 40 | 2 of 40 | harms the floor, nothing for the ceiling: **delete** |
| Loud vocabulary misses (R6, 18 per arm) | 11/18 both | 17/18 both | no evidence of benefit; weak test |

The two tiers fail in opposite directions on real frames: Haiku picks the wrong candidate (false joins), Opus says
"new" (missed joins, i.e. fragmentation). R2 and R3 were built on 256 × 192 rotated frames with truth assigned from
agents' earlier regions; on simulator items Opus with images scored 15/15. R1a's questions leak the evaluator's
vocabulary ("annotation categories"), and Opus correctly answered "unknown".

**The rendered suite** (10 scenarios × 3 seeds, $69.19): with the same simulated readings, loci against files plus
Python lifts Haiku from 53% to 75% of checks (better in 22 of 30 pairs, worse in 2) and Opus from 96% to 98% (better
in 4, worse in 0), in half the time for both. loci itself follows the pattern of §1: its accuracy advantage shrinks
as the model improves (Opus with files also scores 27/27 on memory across sessions), while its time and cost advantage
holds. Round 3's X4 and X5 should report time and dollars per useful answer, not accuracy alone.

**The completed mapping loop** (all six trials, 20 photos; $3.66): Opus found 6–7 of 20 annotated objects, Haiku
0–1, matching Codex's Sol (5–7) and Luna (0–2). Still no position, identity, search or size claim from any agent.
Haiku with processing gave up after three rejected claims whose errors did not show a valid example.

**From the first, partial Claude runs** (all stopped at 9–12 of 20 photos when the account hit its spend limit; $1.52
at list prices):

- **Agents write the easiest thing and nothing else.** The agents wrote 245 claims across the six stores: 194
  sightings (label and box), 39 notes and 12 labels. Not one `loci.position`, `loci.same_as`, `loci.searched` or
  `loci.size`. The six Codex continuous-mapping trials matched: none produced metric object positions.
- **What Opus knows ends up in prose.** Its notes say "likely the same white doorway as frame-00000 seen from further
  back" and "near-duplicate of frame-00004, slightly shifted": identity and pose judgments that loci cannot use.
- **Haiku misuses the vocabulary without an error.** With processing output, it wrote zero sightings and put scene
  labels ("hallway with pictures") on `place`.
- **Instance matches**: Haiku 0/16 in every rung; Opus 2–5/16. Partial prefixes, one scene: diagnostic only.
- **The test frames were handicapped.** The prepared ARKit frames are 256 × 192 and rotated 90°: every Opus note starts
  "Rotated". All Codex and Claude mapping runs so far saw rooms through sideways thumbnails.

**From rounds 1–2** ([review](INTERFACE-ROUND-2.md), [results](e2e/bench/INTERFACE-ROUND-2-RESULTS.md)):

- Fragmentation, not false joins, is the identity problem in agent-written memory (Luna 2.0–4.0 things per object,
  Sol 1.25–2.0; zero confident false joins).
- Scaffolds go unused unless forced: 0 of 160 rulers referenced by cell.
- The one-call loop cuts calls by a third to a half; it does not cut cost.
- The instruments, not the models, limited round 2: every probe item ran inside an agent session (one tool call per
  item, the whole context re-sent each time: 141k–474k input tokens per 8 items on Codex); 40 items shared a handful of
  physical objects; items were built from agents' earlier regions, of which only 15–20% could be matched to truth;
  question banks sat at ceiling or floor.

---

## 3. How round 3 measures

1. **Measure the unit of work.** The agent's job, frame by frame, is: one frame (plus metadata) and what memory
   holds in, one observation record out. Grade that record against truth. No missions, no question banks, no proxies.
2. **One call per item.** A frame needs no tools to be described, so each item is a single `claude -p` call with no
   tools and a JSON schema: harness context plus the item. Today's smoke test measured 4.6k (Haiku) and 2.8k (Opus)
   tokens of harness context; once cached, that is about $0.0005 per call at list prices. No agent loop, no item
   seeing another item.
3. **Items come from truth.** The MuJoCo simulator (`e2e/world.py`) renders any viewpoint with exact truth per frame:
   visible things, boxes, pixel counts, world and camera-frame centres. ARKitScenes adds real rooms through its
   annotated 3D boxes and poses, upright and at the highest resolution downloaded. Many scenes, about ten frames each,
   so no scene dominates.
4. **Paired.** Every frame is shown under every variant to both models. Differences are taken per frame and tested
   with a scene-clustered bootstrap.
5. **Power first, then one pilot, then the full wave.** Sample sizes below come from the paired-test formulas with the
   scene design effect (about 1.5 for ten frames per scene). A 20-frame pilot per cell measures actual cost, schema
   adherence and variance; n is then fixed and the full wave runs once. No peeking.
6. **Validity checks are built into every experiment.** A perfect scripted agent must score about 1.0 (the grader
   works); a blank image must score near the floor (nothing leaks through the text); 10% of items are re-asked
   (nondeterminism is measured, not averaged away).
7. **Build memories without running missions.** Per-frame records are replayed in route order into fresh places
   (teacher-forced: the memory shown to the model comes from truth). Map-vs-truth scoring of those places gives
   mission-level comparisons for free. A few real loops then measure only what replay cannot: compounding errors and
   whether the agent follows the reply shape.
8. **Models are a capability axis.** Haiku is the floor, Sonnet 5.5 high the strong model, and a scripted perfect agent
   stands in for the future. An interface is good when each model's memory approaches the perfect agent's, and the
   gap closes as the model improves.
9. **Light process.** One pre-registration file per experiment: item hash, variants, metrics, n, decision rule,
   budget in dollars. Results and failures are appended, never rewritten. Stop when the dollar budget is spent.

---

## 4. The core record

What a perfect model would write for one camera frame. Cameras are the first-class sensor: the most used and most
practical on drones, and the one every experiment here tests. The record compiles to existing claims, so the store
does not change:

```json
{"things": [
   {"ref": "chair-3", "kind": "chair", "box": [412, 230, 520, 388], "p_same": 0.9,
    "range_m": 2.4, "range_sigma_m": 0.5},
   {"ref": "new", "kind": "lamp", "box": [40, 60, 90, 210]}],
 "absent": ["dog"],
 "note": "doorway on the left leads to the kitchen"}
```

| Field | Claim | Notes |
| --- | --- | --- |
| `box`, `kind` | `loci.sighting` on the region | pixel box, native resolution |
| `ref` + `p_same` | `loci.same_as` to that handle's sighting | `new` writes nothing |
| `range_m` ± `range_sigma_m` | `loci.position` along the box-centre ray | optional; loci does the geometry |
| `absent` | `loci.searched` on the frame | what was looked for and not seen |
| `note` | `loci.note` | prose stays available |

**Other sensors, same shape.** A drone also carries GPS, a compass and an IMU, and sometimes a rangefinder, depth
sensor or LiDAR. Their readings are the same few kinds of geometry the record already holds: a position, a range, a
bearing, a motion or an orientation, each with its doubt. loci already takes GPS, compass, IMU gravity, odometry and
depth maps (`loci.gps`, `loci.heading`, `loci.up`, `loci.motion`, `loci.depth`), but defines each on a photo, and it
points into evidence only with pixels. The future-proof requirement is small: a reading that is not a photo (a GPS
fix on its own, a rangefinder return) must still carry those fields, so a new sensor never needs a new schema. X7
checks this for free; no money goes to other sensors until a robot needs one.

The read side shows the agent a compact list of known things that could be in view (handle, kind, when and where
last seen) and one image of each: R2 on Opus shows text alone is no better than no image for deciding identity. X2
decides which image form is cheapest at equal accuracy. Weak models may point with ruler cells instead of pixel boxes
(R3); the record accepts either.

Today's full surface is the other arm: free claim drafts with the reference syntax (`new`/`is`/`at` with ruler
cells), rulers and outlined earlier frames, numeric or verbal confidence, memory-first ordering and
`images="always"`.

---

## 5. The experiments

### X0. Instruments and the ceiling (free; build first)

- **Frame truth.** Simulator scenes: rooms, house, a yard with same-model lookalikes, moved and removed things.
  About 15 scenes, 10 frames each along a route. ARKit: fix orientation, use the largest frames available, 8 or more
  scenes. Per frame: visible things with ID, box and range; the earlier frames' things for memory context.
- **Graders.** Match predicted to truth things by box (IoU ≥ 0.3 or centre inside, one-to-one); then identity (does
  `ref` name the right thing, or `new` for a first sighting), range (log ratio to truth, 95% interval coverage), and
  absence (listed kinds really not in view).
- **The ceiling.** The scripted perfect agent writes perfect records; replayed into loci, the memory must equal truth:
  one thing per object, positions within the geometry's own doubt. **If it does not, loci or the record is the
  bottleneck, not the model**, and that is fixed before any paid run. This is the future-proof check.
- **Noise sweep.** The same scripted agent with graded error rates (missed joins, false joins, box noise, range
  noise, no ranges) shows which error hurts the memory most. That sets where paid effort goes and what effect size
  is worth detecting.

### X1. The write form (paid; the core experiment)

- **Question.** Does the core record produce more complete and more correct per-frame writes than today's free claim
  vocabulary, for each model?
- **Items.** 200 frames (built: 141 simulated across 15 scenes; ARKit has 20 frames from one annotated room until more
  annotations are downloaded; 80 across 8 or more rooms is the target), each with truth memory
  context including one or two lookalike distractors where the scene has them.
- **Variants.** `free`: today's mapping prompt and agent guidance; the reply is claim drafts. `record`: the core
  record schema. Same frame, same context, same model.
- **Primary metric.** Per-frame record F1: truth things matched with the right identity, against truth things plus
  extra things. Secondary: object recall, identity accuracy, confident false joins, share of things with a range,
  range error and interval coverage, stated-p AUROC, output tokens and dollars.
- **n.** 200 paired frames detect a 5-point per-frame difference at a standard deviation of 0.2 with the scene design
  effect (126 without it). 800 calls.
- **Decision.** Adopt the record as the loop's reply if it is non-inferior for both models (3-point margin) and
  better for either. The claim layer remains underneath as the escape hatch.

### X2. What memory to show (paid; the read side, replacing R2)

- **Question.** What does an agent need to see about memory to decide "a thing I know, or new"?
- **Variants** on the winning form. `C1`: text list (handle, kind, last seen), kept as the control R2 says loses.
  `C2`: C1 plus one tight crop per candidate. `C3`: today's outlined earlier frames. The question is now which image
  form is cheapest at equal accuracy (crops cost fewer tokens), and whether a larger frame closes the real-image gap.
  Candidates: those that could be in view, never more than eight.
- **Items.** 240 frames with at least one re-sighting, weighted toward the hard cases the simulator makes cheaply:
  lookalikes, moved things, a thing that left, viewpoint changes.
- **Primary metric.** Identity accuracy per matched thing (right handle, or `new` when first seen). Secondary:
  confident false joins, missed joins, stated-p calibration, tokens.
- **n.** 240 frames with several things each: about 600 paired identity decisions per comparison. That detects a
  10-point difference comfortably and a 5-point one only if discordance is near 10%; the pilot's measured discordance
  and within-frame clustering fix the final n.
- **Decision.** By the rule in §1. Images stay only if they beat the text list by the margin.

### X3. Perception from raw data (paid, folded into X1 and X2)

- **Question.** How far is each model from not needing processing tools? This is the trend the whole design bets on.
- **Factor on X1's `record` arm only.** Rung: `raw` (the frame), `meta` (plus intrinsics and pose), `tool` (plus the
  depth tool's reading at each box). Resolution: 256 px against 768 px on 60 simulated frames rendered at both sizes,
  because image tokens are now cheap and today's frames were thumbnails. (The 11 local ARKit scenes have only the
  256 × 192 `lowres_wide` frames; larger ARKit frames need a download.)
- **Metrics.** Box IoU, range error and coverage per rung and model. When the strong model's `raw` ranges match the tool's, the
  tool is a floor aid, not core.
- **Pointing forms.** R3 already shows boxes failing for Haiku (10% against 65% with cells) and not for Opus. X1
  therefore gives Haiku both a box arm and a cell arm; the strong model answers with boxes. Re-test on 768 px frames: if Haiku's
  boxes recover at a larger size, cells were compensating for thumbnails, not for the model.

### X4. Memories by replay (free)

- Replay X1–X3 records in route order into fresh places. Score each place against truth: instance recall, things per
  object (fragmentation), false joins, position error and 95% coverage, all per model and variant.
- This is where the decisions of X1–X3 become memory quality, at no cost.

### X5. Free-running confirmation (paid, small)

- The real Claude Code mapping loop on the same store, per model: 2 upright homes (ARKit 42446103, 45662924) × 2
  repeats × 20 frames, metadata rung. Built arms (`mapping_run --reply`): `claims` (bc45bf1's interface, byte-identical),
  `record` (the record in the bare loop), `record-push` (the record sent with `next_photo`'s acknowledgement in
  memory_first slices). record − claims measures the record; record-push − record measures the loop.
- Same map-vs-truth scoring as X4, plus B-cubed and what agents wrote per attribute. Purpose: measure compounding
  (free-running against teacher-forced), whether agents follow the reply shape, and cost per frame. Eight sessions per
  arm confirm large effects only; they do not settle push against pull (X2b).
- **Result (29 September, two arms, 16 sessions, $6.57).** record − claims for Sonnet: B-cubed F1 0.42 → 0.91 (all four
  pairs), metric positions 0.25 → 7 per run at 0.6–1.3 m median error, 17% cheaper per photo, objects found unchanged;
  2 of 4 record runs fail the confident-wrong-identity gate in the chair-heavy home, mostly loci's own splits of one
  chair (the tracker's new-thing prior). Haiku: no measured effect. The record stays core. `record-push` was not run;
  push against pull is X2b's question (FINDINGS, 29 September).

### X2b. Pushed against pulled memory (paid, powered)

- **Question.** With the record as the reply, is identity better when memory is pushed with the photo or when the
  agent pulls what it wants? No experiment has compared them: E2 bundled push with ruler cells and the one-call loop,
  and R2 and X1 always showed memory. Round 1 established only that pushing cuts calls and not cost; round 2's truth
  re-grade hinted at anchoring (FINDINGS, 29 September).
- **Status: pilot, ARKit full wave and a simulator re-check run, 29 September (1,270 calls, $40.83).**
  - Pull − C2g identity accuracy, ARKit full: Sonnet −0.065 [−0.083, −0.041], Haiku −0.108 [−0.149, −0.066].
  - Simulator, 20 frames: Sonnet +0.15 to +0.19, Haiku +0.08 to +0.09.
  - Neither arm wins everywhere. Push wins where its short list holds the answer, and its crops tell lookalikes apart;
    pull wins where memory is crowded and the list misses.
  - Pull costs about the same per frame on the terse `entities` answer.
  - X1's C2 is no ceiling on ARKit: its lookalike decoys cost about 0.1 against C2g.
  - Next, not run: the hybrid, the geometric list with crops pushed and the read tools beside it (FINDINGS, 29
    September).
- **Arms**, on X1's frames, sizes and truth, paired per frame:
  - `C2g`, honest push: C2's message (list and one crop each, one call) with the list loci could choose. That is memory
    things whose last place projects into the frame (50% margin), nearest first, at most 8. It holds every visible
    remembered handle in 43–57% of simulator frames and 89% of ARKit frames that have one.
  - `pull`: no list, no handles in the reply schema. The agent has loci's read-only `query` (find, entities, at, same)
    and `view(kind="photo")` over its own copy of a teacher-forced store holding the route's earlier frames, up to 16
    turns. Every one of the 481 stores holds exactly the memory push shows.
  - X1's `C2` calls, already paid, as the oracle reference. Truth chose their list, so it always offers the right
    handle (FINDINGS, 29 September).
  - Same record schema and grading in all three.
- **Metrics.** Identity accuracy, missed joins, confident false joins, recall, invalid refs; turns, tool calls, input
  tokens and dollars per frame; identity split by whether the right handle was offered. Primary: pull − C2g identity
  accuracy, 3-point margin, 90% interval resampling scenes or homes.
- **n and cost.** Pilot 192 calls, about $12 ($10–14), to measure variance and real pull cost. Full wave 1,882 calls
  (every X1 frame; Haiku on X1's Haiku frames), about $108 ($85–129). Pull is estimated at 2–4× C2g per call, mostly
  the `entities` answer (16–34k characters).
- **Decision** by §1: push stays only if it helps a model by more than the margin without costing the strong model;
  otherwise pull, which a perfect model would choose, is the default.

### X6. Product check (existing suite)

- The rendered suite (loci against files against photos alone) on Haiku and Sonnet 5.5, three seeds, once per adopted
  change. It answers "does loci still help agents answer spatial questions?" end to end.

### X7. Other sensors do not break it (free)

- Cameras stay first-class; no paid experiment on other sensors until a robot needs one.
- In the simulator, the perfect scripted agent adds the sensors a drone commonly carries beside its camera: GPS,
  compass, IMU with odometry, and a downward rangefinder or depth. loci must reproduce the truth from the camera
  records plus those readings, including a GPS fix or a range with no photo attached. Each place it cannot is a store
  gap, listed for one STORE §12 decision (future-proof rule: a new sensor must not need a new attribute).

---

## 6. What round 2 becomes

| Round 2 | Round 3 |
| --- | --- |
| R0 truth re-grade of E2 stores | kept as history; items now come from truth, not agent regions |
| R1 question banks | replaced by map-vs-truth scoring (X4) |
| R2 identity probes in agent batches | X2, single calls on truth items, both models |
| R3 cells against boxes | folded into X1/X3; revisited only if boxes fail |
| R4 packet token accounting | measured directly as dollars per frame |
| R5 join policies | X0 noise sweep and X4 |
| R6 loud misses | later, as a small loop test (it needs tool calls) |
| R7, R8 | X5 |
| Budget ledgers, reservations, reuse | one dollar budget per experiment |

---

## 7. Budget and order

Measured on the smoke call: a Haiku frame call costs $0.038 and takes about 60 s, almost all of it hidden thinking
(6,934 output tokens), which Claude Code enables for Haiku by default. Sonnet 5.5 at high effort thinks more; the
pilot measures it. Estimates below assume $0.04 (Haiku) and $0.08 (Sonnet) per call.

| Step | Calls | Estimate | Needs |
| --- | ---: | ---: | --- |
| X0 truth, graders, ceiling, noise sweep | 0 | done, free | simulator and ARKit data |
| Pilot (20 frames per cell) | ~200 | ~$12 | X0 |
| X1 write form | 800 | ~$48 | pilot |
| X2 memory context | 1,440 | ~$85 | X1 |
| X3 rungs and resolution | ~500 | ~$30 | with X1 |
| X4 replay | 0 | free | X1–X3 |
| X5 loops | 16 sessions | ~$10 | X4 |
| X6 rendered suite | 180 conversations | $69 with Opus today; less with Sonnet 5.5 | an adopted change |
| X7 other sensors, store check | 0 | free | simulator |
| **Total before X6** | | **~$185** | |

Cheaper options, each a decision rather than a default: X2 with two contexts instead of three (about −$30); X3 on 30
frames (about −$15); thinking capped for both models (changes the models being measured).

At a concurrency of four, each paid step takes under an hour. With an API key instead of the Claude Code login, the
Message Batches API would halve the price, and the harness context disappears.

---

## 8. Rules fixed before any paid call

- Margin: 3 points on per-frame record F1; 5 points on identity accuracy.
- Core, aid or delete by the table in §1, using the 95% scene-clustered bootstrap interval.
- Ties go to fewer tokens, then to fewer concepts.
- Every result is logged in FINDINGS.md, including failures and stopped steps. An unrun comparison is reported as
  unrun.

## 9. Before starting

- Done: claim errors show the exact subject to send, and a core attribute sets its own `kind` (STORE §12). Haiku had
  abandoned a whole mapping run after such rejections.
- Done: ARKit frames load upright (`loci.eval.upright`; gravity decides, since Apple's `sky_direction` is wrong for one
  capture). Eleven captures are local (`~/.loci/benchmarks/arkitscenes-vsi/raw`) with poses, intrinsics and
  low-resolution depth, but only 42446103 has its 3D annotation, so ARKit items are 20 frames from one room until the
  other annotation files are downloaded; frames are 256 × 192.
- Before any paid run, check that `claude auth status` reports the intended organization: nested `claude -p`
  sessions bill the CLI's stored login, not the desktop session's.
- The Claude model pair is now Haiku 4.5 and Sonnet 5.5 high in `src/loci/eval/profiles.py` (today's runs used Opus 5.5
  medium). Claude Code 2.1.280 does not know Sonnet 5.5's prices (`costBasis: unknown`); compute its dollars from tokens. The round-2 probe and
  R1 runners have a Claude Code path; their Claude results are in FINDINGS.md.
- Never poll files a running experiment writes on Windows; it broke one batch today (FINDINGS.md).
