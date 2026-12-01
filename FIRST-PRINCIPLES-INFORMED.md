# Spatio-temporal memory for a perceiving LLM agent: first principles, informed

Report 2 of 2, written after reading the repository and its research. Report 1 (FIRST-PRINCIPLES-BLIND.md) is unchanged.

**What I read.** VISION, README, PLUG-AND-PLAY, STORE §1 and §12, docs/agents.md, PRIOR-ART, RESEARCH, the round 1 reports, the
FINDINGS log from the top back to 14 October (plus older entries on frames), the three TROUBLESHOOT files, docs/arms-tested.md, the
benchmark docs, SpatiotemporalBench's README and docs, and loci-perception's README. Nothing was run except reading files and
printing loci's core text; no model was called.

**Labels.** **E** is evidence, with its source (a file and section, or a FINDINGS date). **I** is my inference. "(guess)" is a number
I estimated. "STB" is SpatiotemporalBench.

## The point

1. **Report 1's bet survives the evidence, and loci's own history is its strongest support.** **E:** every regime in which loci beat
   `none` had the loop write for it (each frame and its exact camera pose fed into the store, or the agent's records carried in the
   loop's own call), usually with a guide written for that benchmark: STB 0.9.0 on luna (headline +0.115 apartment, +0.220 downtown),
   STB 0.10.0 on sol with compaction forced at 50k (+0.583 against +0.126 on questions both arms had lost), the field missions under
   `loci-rule` (0.782 against 0.496), and Sonnet xhigh's warehouse (+0.202). The 18 October rebuild removed all of that, and no run
   has beaten `none` since (TROUBLESHOOT.md §4).
2. **The current build is report 1's design B (an agent-judged world model) without design A's tape.** It fails in the three ways
   report 1 predicted, plus one I underrated. **E:** capture is selective (the VSI stores hold 340 of 827 counted objects; the STB
   stores hold a thing of the right kind for 25% of the non-person objects shown). Positions written at the time are 2-3 times
   rougher than the same agent's answer with the frame in view (0.20-0.33 m against 0.10 m). And, the one I underrated, loci's own
   calls fill the same context and cause 1.7-2.5 times the compactions, which costs more than loci recovers (TROUBLESHOOT-ROUND-2 §1).
3. **Frames-on-disk has never been run as an arm after a context loss.** **E:** every comparison where the agent had the frames in
   view tied or beat loci, except motion and ground distance from posed frames, which the old loci's geometry won (mission tests T2,
   30 September; VSI `context` 0.71 against `loci` 0.51). **I:** a plain tape with a time index would very likely beat today's loci on
   VSI, and probably on STB's lost-evidence questions. Dan's suspicion is the best-supported untested hypothesis in the repo, and the
   cheapest to test.
4. **Recommendation.** Make the tape the record, written by the loop, not the agent. Keep loci's claims as an index and cache over
   it, give frames back through `recall`, compute geometry over the pose stream, and run a tape arm before any further tuning of what
   the agent writes. The first decisive run costs about $3-5 on VSI and a few Codex quota points on STB.

## 1. What in report 1 holds, and what the evidence changes

### Holds

| Report 1 said | Evidence (source) |
| --- | --- |
| Capture is the crux; judgements made at the time cover only what was noticed | VSI: the agent names 87.8% of asked categories in its own text but records 70% as things (small things 42%); the store holds 41% of counted instances, the agent's answers 64%, the `context` arm 94% (capture-analysis §0, §3.3). The store answers 11% of core questions; capture failure 48%, use failure 3% (FINDINGS 19 Oct). STB: 73% of question-time lookups find no thing (TROUBLESHOOT §5.1) |
| Filter late, not early | The literature's "Late Filtering Principle"; ReMEmbR captioning every 3 s beats every 12 s; no embodied memory that scores lets the reasoner decide per frame what enters it (levers-literature §1.1, §2.1) |
| Discretionary writes do not happen | 0 interest, label or progress claims in 168 tapes; 154 recheck flags shown, 2 acted on (FIELD-MISSIONS §1; FINDINGS 30 Sep) |
| Write discipline varies by model and prompt | Haiku 5.5 at default effort never called loci; Sonnet medium recorded almost only people under a benchmark-specific text; Opus used loci as intended (FINDINGS 18 Oct; docs/arms-tested.md) |
| Capture at the source | "The robot's software writes, the agent asks. Agents asked to log their own commands did not" (FINDINGS, What worked) |
| A missing note is not evidence of absence | loci reached the same rule after its look-based "gone" verdicts had precision 0.00-0.24 (STORE §12, 17 Oct) |
| Keep frames in the answer path | OpenEQA: frames 55.3 > captions 43.6 > scene-graph text 36.5 (second-hand); CapMem retrieve-and-verify up to +5.3; GraphPad's per-frame log +9.6 (levers-literature §2.5) |
| A program should do the arithmetic | "Agents do arithmetic on loci's numbers and get it wrong"; answers carrying the finished number fixed it (FINDINGS, What worked). The old pixel geometry placed ideal writes to 3-4 cm (FINDINGS 14 Oct) |

### Changes

1. **The memory's own traffic speeds up the context loss it is meant to repair.** Report 1 counted write cost only in tokens and
   dollars. **E:** a frame adds 539 tokens of context for `none`, 736 for today's core and 1,041 for the broader write rule;
   compactions rise 1.66-2.47 times, and the questions only the loci arm's extra compactions removed cost it 0.076-0.085 a question,
   more than its whole deficit (ROUND-2 §1.1-1.2). At a 25k trigger on Claude Code, 5 of 16 loci cases ended in "Autocompact is
   thrashing" (FINDINGS 19 Oct). The fixed footprint is 4.0-5.3k tokens re-read every turn; most of the extra context is the agent's
   own thinking and `remember` arguments, and loci's replies are 11-21% (tokens-compaction §0). **I:** whatever the agent must do on
   every frame is paid in context, its scarcest resource. Capture belongs outside that context, and reads should be rare and targeted.
2. **A second look beats the stored number.** Report 1 hedged ("a second look is not better perception"). **E:** with the evidence
   frame in context the agent answers `ego_mem` (a thing seen earlier, located from the camera now) to 0.10 m; from loci's stored
   point it answers at 0.20-0.33 m, next to that point (ROUND-2 §1.3). Asking for "a kind and a rough place" raised stated doubt from
   0.30 to 0.50 m and cost 0.42 on long cases. **I:** the write-time estimate is quick and generic, while the question-time look aims
   at the quantity asked. Store pointers to frames; treat numbers as a cache.
3. **Frames are cheaper at benchmark scale than I assumed** (report 1: 1,000-1,500 tokens). **E:** a VSI keyframe is about 430 tokens
   and a 32-frame video about 24k; an STB frame with its header about 514 (Codex accounting); sol's 475k context holds cases up to
   about 850 frames (ROUND-1 §6; ROUND-2 §1.2; FINDINGS "Where things stand"). **I:** at today's benchmark scales the tape often fits
   in one re-read; the index matters over hours, not minutes.
4. **Re-grounding is driven by questions, not a failure of its own.** **E:** a recall follows 71% of compactions with a question
   pending and 30% without, and every compaction summary names loci and its handles (tokens-compaction §0.5-0.6). **I:** pushing a
   brief is not the lever; making evidence findable is.
5. **Most of report 1's question families are absent from the benchmarks.** **E:** STB asks no change over time, no relation between
   two things (its one-side rule), no own path and no counts, and tests memory over 1-3 tasks, that is, minutes (STB README, Limits;
   categories.md). The VSI tier asks only counting and first-appearance order, with no pose. Section 4 has the table.
6. **Noise is larger than report 1 budgeted.** **E:** per-case SD 0.46 on STB (luna) and 0.37-0.48 on its fixed lost-evidence set
   (sol); 0.33-0.40 per video on VSI (ROUND-1 §1.3; ROUND-2 §4.4). **I:** report 1's 30 questions over 3 seeds detect only large
   effects. The repo's current approach is right: pair by question on fixed lost-evidence sets, and screen on process measures (what
   the store held when asked, what a lookup found).

## 2. loci's design and history against report 1's designs

| Report 1 design | Closest loci state | Measured | Reading |
| --- | --- | --- | --- |
| A: tape, notebook, frame search | never built as an arm; `context` and T2's `frames` arm (all frames shown, no loss) are its ceiling | T2 home: frames 0.689, loci 0.512. VSI: `context` 0.71, `none` 0.45-0.49 | untested where it matters, after a loss |
| B: agent-judged world model | plug-and-play loci, from 18 Oct | no gain: VSI −0.020 [−0.114, +0.073]; STB Claude 25k −0.047 [−0.189, +0.095]; sol 25k V0 −0.031 [−0.106, +0.043] | limited by capture, precision, footprint |
| C: annotated tape (loop-written record, judgements tied to frames, geometry, second look) | old loci with STB's sensor feed: every frame and exact pose stored, the agent's boxes placed by loci's geometry, photo views returning images | luna, 121 cases: memory +0.185 (apartment), +0.411 (downtown). sol at 50k: +0.583 against +0.126 on questions both lost | the only regime that won, with per-benchmark guides and 4-9x tokens on luna |
| D: ask the past (delegate) | not built | — | — |
| E: background writer (scribe) | proposed only (levers-literature idea 1c; ROUND-2 §4.6) | — | — |
| Robotics stack | loci-perception add-ons, frozen | true depth halves place error (0.135 to 0.062 m); floor-calibrated MapAnything keeps two thirds of that (FINDINGS 16 Oct) | out of loci by decision |

### Where loci is right

- **Layers and time.** Evidence, then append-only attributed claims with world and record time, then disposable beliefs; corrections
  are new claims; `as_of` and `known_at` answer for any past time (STORE §12; docs/agents.md). This is report 1's layering, reached
  independently.
- **Presence is evidence, not a verdict,** and "unknown" comes with what would settle it (VISION §6; STORE §12, 17 Oct). **Staleness
  follows the dynamics class** (fixed, movable, mobile, transient), as in report 1.
- **Interface hygiene:** names round-trip, errors say where and what is allowed, and one-reading slips are rewritten into canonical
  form (refusals on VSI fell from 9% to 3.6%; FINDINGS 19 Oct).
- **Test discipline, better than report 1's plan:** arms differ in one thing; `none` must rank below `loci` or no claim stands; free
  scripted checks before paid runs; decision rules registered first; process measures where scores are noisy; every failure logged.

### Where it is wrong, in my judgement

1. **The record holds only what the agent chose to say.** VISION §7 promises evidence kept for a better model to reprocess, but
   evidence enters only when the agent calls `attach`, loci cannot return it as an image (`server.py` has no image replies), and STB's
   loci configuration offers no `attach` at all (harness-levers §1.1). **E:** capture is the measured limit on every benchmark
   (TROUBLESHOOT §5.1).
2. **Capture happens inside the agent's context.** Every `remember` is a model request that re-reads the context, so breadth costs
   compactions. **E:** the broader write rule raised the asked kinds held from 48% to 58-59% and lowered the long-case score by 0.253
   [−0.461, −0.045] (FINDINGS 19 Oct). **I:** no wording of the core can fix a cost that is structural.
3. **Importance is the gate for what gets stored** ("whenever you perceive something that matters to your task"). **I:** the brief's
   safety and near-miss questions are about things that did not matter at the time. Generative Agents score importance for
   retrieval, not admission (levers-literature §1.3).
4. **Positions are write-time numbers, not pointers.** The store's precision is the agent's glance (0.20-0.33 m on STB). The pixel
   geometry, which sharpened a place from about 0.27 m at one sighting to 0.11 m at six to nine, was deleted (PLUG-AND-PLAY §8).
5. **The pose stream passes through the agent.** The loop already has the pose, yet the agent must copy it into `self` on every call,
   and clocks without a zone are refused. **E:** with no pose given, 909 of 1,361 VSI remembers used an invented `self` (FINDINGS
   18 Oct). **I:** a recorder fed by the loop gets pose and time right at no cost to the agent.
6. **"Plug-and-play" was read as "the agent is the only writer".** **I:** any harness needs only a neutral read interface, and MCP is
   fine for that; the agent need not be the path sensor data takes in. The repo's earlier lesson was the opposite (What worked), and
   STORE §12 (17 Oct) still allowed "geometry over claims ... a box with its camera's pose ... gives a place". The 18 October rebuild
   went further than that rule required.

### What it is missing

- **Frames returned to the agent** (round 2 plans `recall(id=..., evidence=true)`), frame search by time and by place (which frames'
  views covered a point), and contact sheets.
- **Geometry over the pose stream.** Coverage comes from region names the agent wrote, not from what the camera saw. There is no
  closest approach or minimum clearance over a period: PRIOR-ART §4.3-4.4 proposed distances lifted over time, but the rebuild did
  not carry them, and `near` with `as_of` gives distances at one instant only.
- **A writer outside the main context** (a scribe), and **a fair tape arm and notes arm** in every benchmark. The field's `notes` arm
  ran once, in a pilot, on 3 questions (FINDINGS 1 Oct).
- **Safety properties:** nothing records fragility, value or hazard as such, and nothing answers "the closest I came to anything".

### The history of decisions

**E:** the 17-18 October decisions (a memory store, not sensor processing; the core text alone teaches loci; the agent is the only
writer; no loop help) removed the three mechanisms present in every win (TROUBLESHOOT §6). **I:** two of those removals were right.
Per-benchmark guides were tuning (Haiku did no worse without `conventions.md`, FINDINGS 18 Oct), and the old code was large and slow
(a 540-photo resolve took about 29-32 s, down from 1,132 s) and made confident wrong verdicts. The third was not: capturing at the
source is not sensor processing, and it is the one mechanism that both the literature and loci's history say decides the outcome.

## 3. The frames-on-disk question

### What the runs already say (evidence)

| Comparison | Result | Source |
| --- | --- | --- |
| Mission tests T2: Sonnet 5.5 medium, 40 frames with time, pose and intrinsics, a fresh reader per question | Home: frames 0.689, loci 0.512-0.615, agent's own log 0.611; loci − frames −0.177 [−0.280, −0.055]. Car: frames 0.800, loci 0.957; +0.157 [+0.090, +0.212]. Cost a question: frames $0.038-0.045, loci $0.018-0.026 | FINDINGS 30 Sep |
| Where loci won the car | speed, heading and ground distance from posed frames, through the old loci's geometry | FINDINGS 30 Sep, review table |
| VSI tier: Haiku 5.5 xhigh, 49 videos, 4 forced losses | `context` 0.706-0.724, `none` 0.449-0.485, `loci` 0.460-0.508; `context` $0.019-0.020 a video, `loci` $0.065-0.067 | FINDINGS 18-19 Oct; scoreboard |
| VSI, free T0 (scripted ideal writer) | photos alone answer counting (0.89) and first-appearance order (0.83) | FINDINGS, "Where things stand" |
| STB, sol high at 25k, `ego_mem` | frame in context 0.10 m; from loci's stored point 0.20-0.33 m | ROUND-2 §1.3 |
| STB, `context` − `none` | +0.33 on the fixed lost-evidence set at 25k (sol); +0.26 on memory questions (Claude Haiku) | ROUND-2 §1.1; FINDINGS 19 Oct |
| Early suites, simulated readings | House: loci 0.92, files plus Python 0.64, photos alone 0.27. Rendered: photos only 53.6% (Haiku), 69.4% (Opus) against loci 75.2%, 98.2%. Not like-for-like: loci and files got simulated sensor and detector readings, and the scenes do not test perception | FINDINGS 23, 28 Sep |

### What they cannot say

- **No run gave the agent a tape after a loss.** Every frames arm showed all frames at once with no loss: the `context` ceiling, not
  frames on disk. Whether an agent, after compaction, finds and opens the right frames, and at what cost, is unmeasured. Round 2
  defers the "plain frame log" arm to round 3 (ROUND-2 §4.4).
- **No long horizon.** STB's long cases have no rows, the 400-keyframe flights run only when Dan invokes them, and VSI uses 32
  keyframes.
- **No family where a tape should fail:** aggregation over hundreds of frames, distance between two things never seen in one frame,
  coverage, change across visits, minimum clearance over hours.

### What Dan's suspicion predicts, benchmark by benchmark (inference)

The tape arm keeps frames on disk with their headers, offers an index by time (and by pose where there is one), and keeps the
agent's own notes.

| Benchmark as configured | Predicted for the tape arm | Why |
| --- | --- | --- |
| VSI tier, 32 keyframes, questions at the end | about `context`: 0.65-0.72 against loci's 0.46-0.51, at about `none`'s cost plus one re-read (guess: $0.03-0.05 a video) | the tape is about 24k tokens; photos answer counting and order (T0); `context` counts 94% of instances |
| VSI at 96 keyframes | still above loci (guess: 0.6 or more) | about 70k tokens, one or two re-reads |
| STB short and medium at 25k, lost-evidence questions | recovers most of the `ego_mem` and `object_where` gap when the agent can find the frame (answers near 0.10 m); weaker on `task_things` lists | in-view precision; but scanning 100 frames is about 50k tokens, twice the trigger, so the index decides |
| STB long cases (up to 1,055 frames) | needs an index by thing or place; unindexed scanning fails | about 500k tokens of frames |
| Field missions (text perception, 24 steps) | no difference | the loss is mild: live `none` keeps 0.61 |
| Posed motion questions (T2 car) | loses to geometry unless given a pose tool | the car's speed and heading came from loci's projection |

**I:** if these hold, today's benchmarks would show a tape beating today's loci wherever memory matters, and could not show what a
structured layer adds beyond the tape, except cost on long cases. That is the decisive gap (sections 4 and 5).

## 4. What the benchmarks measure and miss

### Against real missions and the brief's questions

| Question, from the brief or a real mission | STB 0.11 | VSI tier | Field missions |
| --- | --- | --- | --- |
| Where did I last see X, and how sure am I? | yes: `object_where`, `ego_mem`, including `unknown` golds | no | yes |
| How far was the lamp from the couch 10 minutes ago? | no: the one-side rule asks only relations to the robot | no | no |
| What changed since I was last here? | no: excluded by design for lack of data (Limits) | no | at fixed steps, mostly the default answer (FINDINGS 17 Oct) |
| Where have I been; where have I not looked? | own path not asked (the pose is given); coverage not asked | no | partly |
| How fast, and which way, was it moving? | people only: `closest_approach`, `approach_mem` | no | `scout_follow` |
| Is the way ahead still clear? | `clear_path`, `open_heading`, as seen | no | partly |
| What should I be careful of entering the next room? | partly: `tangle_ahead` (vacuum), `task_things` | no | no |
| What was my closest call in two hours? | `closest_person` within a task, people only | no | no |
| What could make the task fail catastrophically? | no | no | no |
| How many X are there? | no | yes | `count` |

**What STB gets right for robotics** (STB README, Scoring): it grades decisions, with credit weighted by harm and a catastrophe
charge; it gives `unknown` its due; and it asks about things the robot passed, not only things in view. That is close to the brief.

**What the benchmarks miss:** hours (STB's memory spans minutes, VSI's 32 frames), change over time, near misses over a period,
hazards judged after the fact for things not noticed then, counting at scale, and metric relations between two things. Two have
weaknesses of their own. The VSI tier is not a mission: its mission text says what will matter ("how many of each ... the order in
which you first saw things"; FINDINGS 18 Oct), so it partly announces the questions. The field missions use text perception by
default and lose too little at a `/compact`.

### Can they separate the designs?

- **Tape against claims judged by the agent:** yes, on VSI and on STB's lost-evidence questions, and cheaply (section 5).
- **Tape against tape plus a structured index:** barely. **I:** on 32-frame VSI an index cannot help; on STB's short and medium cases
  the difference shows mainly in cost and `task_things`; the families where report 1 expects the index to win are not asked.
- **Power:** process measures and fixed lost-evidence sets separate designs at 16-30 cases; headline scores need about 30 cases for
  an effect of 0.2 on STB and 49 videos for about 0.13 on VSI (ROUND-1 §1.3; ROUND-2 §4.4).
- **I:** to settle the design, the benchmarks need questions that need many frames at once (aggregation, minimum clearance over a
  mission), two things never seen together, coverage, change across visits, and missions of hundreds to thousands of keyframes.
  The synthetic worlds already simulate days of change (`e2e/worlds.py`): the cheapest place to add them.

## 5. Recommendation

### Direction

**Record everything at the source; index it by thing, place and time; let the model look again when it needs precision; judge late.**

- **The tape is the record.** The control loop, not the agent, writes each frame or keyframe into loci's evidence layer through a
  file drop or a small feed, with the header it was served with (time, pose, camera pitch) and any range data. loci never interprets
  pixels; it keeps them with their poses. By STORE's rules: future-proof (a better model can re-read everything), simple (one recorder
  in place of a many-field schema the agent fills every frame), elegant (each layer filled by its natural owner). A tape of a home is
  personal data, so retention is a policy its owner sets.
- **Claims become an index and a cache over the tape:** new things and changes, identities (`same`, `different`), names, states,
  explicit negatives and notes, each citing its frame. A position is optional; a frame citation is the default.
- **`recall` returns evidence:** the frames of a thing's sightings, the frames in a time window, and the frames whose view covered a
  place (from the poses and the camera model), with a stated cap on images per reply.
- **Geometry over the pose stream:** the robot's own path, coverage of what the camera saw, and, where range data exists, clearance
  and closest approach over a period. This is arithmetic on sensor readings, not perception.

| Keep | Change | Drop |
| --- | --- | --- |
| the three layers, append-only, two time axes; presence as evidence; unknown with what would settle it; one core text; names that round-trip; teaching errors; canonical rewrites; the arms rule and the known-order check; free first; process measures | "loci never reads sensor data" becomes "loci never interprets sensor data; it keeps what the loop gives it"; the agent writes judgements, not readings; positions optional and frame-cited first | importance as the gate for storing; a `remember` for every look; the agent copying pose and clock into every call; replies that echo every handle |

### The smallest decisive experiments, in order

| Step | What | Cost (estimate) | Decides |
| --- | --- | --- | --- |
| 0 | Free. Add a tape arm to the glue: one read tool, `frames` (a frame number or time range; returns images with their headers), in its own small server, not loci, at the same instruction budget. Frames already land in the field and VSI frames folders; STB needs round 2's frames feed. A scripted agent proves every VSI and STB question family is answerable through it. On the Claude 25k STB transcripts, check whether each lost-evidence frame's label survives in the agent's own summary | free, a few hours | the plumbing; whether an agent can find frames without an index |
| 1 | VSI tier, Haiku 5.5 xhigh, the same 49 videos and losses: `tape` and a fresh `none` (and `context` if the glue changed) | about $3-5, 30 min | if `tape` reaches about `context`, VSI's loss is a capture problem a recorder solves and loci's claims add nothing there; if `tape` stays near `none`, agents do not re-look unprompted, and an index or a nudge is needed |
| 2 | STB, sol high at 25k, round 2's 19 development cases: `tape`, paired with the existing `none`, V0 and `context` | about 2-3 Codex quota points | the share of the lost-evidence loss a tape recovers (V0 recovered 0.31); `ego_mem` error after a second look |
| 3 | Round 2's stack S (claims plus evidence re-look) against `tape` and `none`, on the ~30 fresh cases | about 11 points (round 2's step 3 plus one arm) | whether claims plus a second look beat a tape: S must beat `tape`, not only `none`, to justify the claims layer here |
| 4 | New families in the synthetic worlds (aggregation over a mission, two-thing distance at a past time, coverage, change across visits, minimum clearance): scripted tape and claims agents first, then one paid long run when Dan invokes it | free, then Dan's call | where a structured layer earns its keep, if anywhere |
| 5 | Only if step 3 shows claims help but their cost binds: a scribe (a second agent writes claims from the same stream) against the main agent writing them | about twice the model calls, on a slice | who should write the claims |

On Claude, run steps 1 and 3 on Sonnet or Opus as well as Haiku. Opus used loci as intended where Sonnet medium barely did
(FINDINGS 17-18 Oct), so the answer may differ by model.

### What would change my mind

- **The tape scores near `none` on VSI** (agents do not open frames after a loss): findability, not capture, is the limit, and loci's
  index plus a pushed pointer is the right path.
- **S beats `tape` on STB by more than the noise:** claims plus a second look is the design, and the tape is its evidence layer, not
  a rival.
- **The tape equals S everywhere, including the new families at length:** the product is a recorder with a frame finder and a
  geometry tool, and the claims layer should shrink to identity, negatives and notes.

### Dan's leanings, after the evidence

- **Works with any harness:** agreed. A recorder fed by the loop is as harness-neutral as an MCP server, and every robot integrator
  already writes the loop. The one host risk for a second look is that Codex's handling of MCP images is unverified (levers-hosts §2).
- **The model perceives and judges:** agreed, and strengthened: its second look (0.10 m) beats its stored glance (0.20-0.33 m). Where
  the robot has depth or lidar, distances should come from the sensor, not from a judgement.
- **The control loop stays separate:** agreed, but it should own capture. That is the change to the current design I would make
  first.
