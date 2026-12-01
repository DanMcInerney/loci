# Spatio-temporal memory for a perceiving LLM agent: first principles, blind

Report 1 of 2. I wrote it from the brief and my own knowledge only, before opening the repository, its research or its
runs. One caveat on "blind": the harness put the repository's AGENTS.md and a memory index into my context before I
started. So I know its broad rules: a record split into evidence, claims and derived beliefs; the agent as the one
writer over MCP; perception models moved out. I have tried to reason past that knowledge, and report 2 does the
comparison. Literature cited from memory is marked (unverified). Guesses are marked (guess).

## The point

1. **The raw stream is the record. Everything else is an index or a cache over it.** Keep every reading, or every
   keyframe, with its time and pose. The control loop should capture it, not the agent. Storage is cheap; the
   agent's attention is not.
2. **The hard part is finding and computing, not storing.** An LLM cannot scan thousands of frames per question, and
   it is poor at the geometry that cross-frame questions need: frame transforms, distances, coverage and clearance. A
   memory earns its keep in two ways. It finds the few frames that matter, cheaply. And it does the deterministic
   arithmetic that the model does badly.
3. **Judgements made at the time are a cache of perception, not the truth.** They are cheap to query. They are
   essential for identity over time and for things only the agent knows: intent, a goal, what a person said. But they
   cover only what the agent noticed, and the absence of a note is not evidence of absence. Questions about things
   nobody noticed can only be answered from the raw record or from automatic geometry. That includes most near-miss
   questions and many safety questions.
4. **So I bet on a hybrid, an annotated tape.** It has four parts: automatic capture, deterministic geometry, agent
   judgements linked to the frames they came from, and a question-time path that hands the model the right frames to
   judge again. Frames-on-disk alone is the right foundation. It may well win on short missions and on questions
   nobody anticipated. It should lose on aggregation over long horizons, on metric questions that span frames, and on
   cost per question past a few hundred frames. That prediction can be tested, and section 4 says how to test it
   cheaply.

## 1. What the problem really is

### Why it is hard for an LLM agent in particular

| Property of the agent | Consequence for memory |
|---|---|
| It thinks in words, but spatial facts are numbers in frames of reference | it must write positions down to keep them, and it does coordinate transforms in its head badly (guess: sign and frame errors are common) |
| Its metric perception from a single image is weak (monocular distance errors of tens of percent) | positions written at the time are noisy; several views or a depth sensor beat one glance |
| Its attention follows the task | it notices and records what matters to the current task, and later questions are often about something else |
| Its context is finite and gets compacted | its own summary replaces the evidence, and precision, doubt, provenance and negative evidence are the first things lost |
| It pays per token, and images cost about ten times a short text answer | looking at evidence again is expensive, and scanning it is prohibitive |
| It is slow (seconds per step) | it samples the world sparsely, sees fast things only a few times, and needs in-loop memory queries to be cheap |
| Its bookkeeping is fallible | it forgets to write, writes vaguely and contradicts itself, so a design that depends on its discipline varies by model and prompt |

Four things make spatio-temporal memory harder than ordinary agent memory (facts, preferences, plans):
- **Frames of reference.** "1.5 m ahead, a little left" means something only with the pose at that instant. Pose
  drifts and gets corrected later, and positions derived from it should move when it does. A program should do this
  bookkeeping, not the model.
- **Identity over time.** "Is this the same mug?" Merging two things into one, or splitting one thing into two,
  corrupts every later count, distance and last-seen answer. Telling things apart from text descriptions is weak ("a
  red mug" when there are three). Comparing two images side by side works far better.
- **Time has two axes.** One is when something was true in the world; the other is when the agent learned it. "Where
  was the chair ten minutes ago" needs a history, not the current state. "What did you believe at 10:05" needs the
  record axis.
- **Negative evidence.** "I looked at the table and the keys were not there" is information. Selective notes cannot
  express it, because a missing note means "not noticed", not "absent". Only two things support "not there": an
  explicit negative statement, or a second look at the frames that covered the spot.

### The question families and what each needs

Key: **key** means the family cannot be answered without it; some means it helps; - means it is not needed.

| Family (example) | Metric precision | Past state, history | Identity over time | Negative evidence | Doubt and age | Judged after the fact | Things not noticed then |
|---|---|---|---|---|---|---|---|
| Last seen (where did I last see X, how sure) | some | **key** | **key** | **key** | **key** | - | some |
| Metric at a time (lamp to couch, 10 min ago) | **key** | **key** | **key** | - | **key** | - | some |
| Change (what changed since my last visit) | some | **key** | **key** | **key** | some | some | **key** |
| Own path (where have I been, how far) | **key** | **key** | - | - | some | - | - |
| Coverage (where have I not looked) | **key** | **key** | - | **key** | - | - | - |
| Others' motion (how fast, which way) | **key** | **key** | **key** | - | **key** | - | some |
| Counting (how many chairs in the house) | some | some | **key** | some | some | - | **key** |
| Way ahead (is the path still clear) | **key** | **key** | - | **key** | **key** | - | **key** |
| Careful next (what to watch for entering the next room) | **key** | some | some | some | **key** | **key** | **key** |
| Task risk (what could make the task fail badly) | some | some | some | some | **key** | **key** | **key** |
| Near miss (closest call in two hours) | **key** | **key** | some | - | some | **key** | **key** |
| Events and speech (when did she come in, what did she say) | - | **key** | **key** | some | some | some | some |
| State at a time (was the stove on when I left) | - | **key** | **key** | **key** | **key** | - | some |

Three observations from the table:
- **The last column separates the designs.** No judgement made at the time can answer a family marked **key** there.
- **Several families need no perception at all.** Own path and coverage come entirely from the pose stream, the camera
  model and range data, and so does the geometric half of the near-miss question. A memory that accepts those streams
  can answer them exactly and cheaply, with no model in the loop.
- **Safety questions are mostly completeness and geometry, then judgement.** You cannot judge the danger of something
  you never recorded. The judgement itself is the easy part for a strong model, once it is shown the thing ("is that
  vase fragile, is that a child").

Questions also come from two askers with different needs. A person asks rarely and can wait. The agent's own planning
asks constantly ("where is the charger", "did I already search this room", "is the way clear"), and needs answers in
milliseconds and a few hundred tokens. A design that is good for one asker can be useless for the other.

## 2. The frames-on-disk baseline, taken seriously

The baseline stores every reading on disk in time order, with its timestamp and pose, and lets the agent open any of
them at any time. The agent can also keep its own notes in files, because it already can. So the fair baseline is
**tape plus notebook**, not tape alone. Any structured memory has to beat an agent with a folder of frames and a text
file of its own notes.

### What it gets right

- **Completeness.** Nothing is lost to a judgement made at the time, and questions nobody anticipated stay answerable
  in principle.
- **Negative evidence for free.** The frame of the empty table is still there.
- **Future-proof.** A smarter model looking at the same frames again gives better answers. A structured memory is stuck
  with its write-time judgements unless it can go back to the evidence.
- **No write cost and no write discipline.** The control loop can do the recording, and the agent spends nothing.
- **Honest provenance.** The answer comes from the evidence, and the evidence can be shown.
- **The simplest possible plug.** A folder and an index file work with any harness.

### Where it fails, and roughly when

| Failure | Why | Where it bites (guesses) |
|---|---|---|
| Finding the frame | there is no content index, so "where did I last see X" means scanning backward | past roughly 100 frames per question; 1,000 frames is about a million image tokens to scan |
| Cross-frame geometry | two things never in one frame need two images, two poses, two distance guesses and a transform done in the head | any metric question across views |
| Aggregation | "how many chairs" and "closest approach over two hours" need every relevant frame at once | infeasible past a few dozen frames per question |
| Cost per question | each answer costs several image reads (1-2k tokens each), against roughly 200 tokens for a structured answer | when questions are frequent, as with the agent's own planning queries |
| Latency | looking at 10 frames again takes tens of seconds | in-loop queries such as "is the way clear" |
| A second look is not better perception | the same model looking at the same single frame makes the same distance guess | metric questions without range data |

Scale (guess, order of magnitude): at one keyframe every 2 s, an hour is 1,800 frames. At about 1,000-1,500 tokens
per frame, that is 2-3 million tokens. A 200k context holds about 150 frames, and a 1M context about 700. So "keep it
all in context" dies within minutes to tens of minutes of real time, and the tape needs an index well before the hour.

The tape is strongest in three cases: the question names a time ("what was on the counter at 10:05"), the mission is
short, or the question is about something nobody judged. It is weakest when the question names a thing rather than a
time, spans many frames, or needs numbers.

Two cheap additions keep all of its virtues:
- **Frame search by geometry and time.** Which frames saw this point or region (from pose and camera model), and
  which frames were taken near this place.
- **Contact sheets.** A grid of 16-25 thumbnails in one image costs roughly 10-20 times less per frame to scan, at the
  cost of resolution. A sweep of 600 frames would be about 25 sheets, or 40k tokens. That works for furniture and
  people, but probably not for keys (guess).

Neither addition judges the tape; both only index it. I expect tape plus search plus notebook to be the strongest arm
without judgements, and the one any structured design must beat (guess). An agent with a notebook will also write
free-text notes ("keys on the kitchen counter, frame 412"), which is already a crude hybrid. A structured layer's
added value is therefore narrower than it looks. It comes down to four things: deterministic geometry, a schema that
programs can query (counts, nearest, history), identity kept across time, and negatives.

## 3. How I would solve it if I were the agent

### What I want to ask, and what I want back

- "Where is X?" I want back: last seen at t, where (world position and room, with doubt), how many times it was seen,
  whether it was looked for and missed since, and the two best frames to check.
- "What is near P, or along this path?" Things sorted by clearance, with hazard tags and the age of each observation.
- "What happened here between t1 and t2?" A short timeline, then frames on request.
- "Which frames saw region R?" and "Where have I not looked?" Frame lists and uncovered regions.
- "Distance between X and Y at t" and "closest approach to anything over [t1, t2]". Computed numbers, with doubt and the
  moment they occurred.

The form should be short text or JSON with units, frames of reference, timestamps, doubt and evidence handles I can
open. Answers should be brief by default with drill-down on request, and never come without a way to check them.

### What I would store, and who decides

| Layer | Content | Who writes it, and when | Mutable? |
|---|---|---|---|
| Record | frames or keyframes, poses with doubt, depth or lidar if present, audio, messages, time | the control loop, automatically, for every reading | never |
| Judgements | what a thing is and which earlier thing it is; where it is in this frame; properties (fragile, hot); states; events; explicit negatives; intentions; what people said | the agent, when it notices, and optionally a background annotator | append-only; corrections are new judgements |
| Derived | world positions, tracks, velocities, histories, coverage, clearance, staleness, current beliefs | the memory, on demand | disposable and rebuildable |

The principles behind it:
- **Capture at the source.** The loop that feeds the agent its readings also appends them to the record. The agent
  never copies sensor data into memory, which would cost tokens and fail silently.
- **Write judgements against evidence.** A judgement points at the frame it was made from, in that frame's own terms
  (a pixel or bearing, plus a range guess), and the memory does the transform with the pose. Then a smarter model or a
  corrected pose can derive everything again.
- **Keep identity separate from observation.** Observations stay as written. Identity assignments are judgements that
  can be revised, by splitting or merging, without rewriting anything.
- **Make negatives explicit.** "Looked for X here, not seen" is a first-class judgement. Without one, the memory must
  answer "not noticed", never "not there".
- **Age depends on how things move.** Furniture stays, mugs move, and people and pets move fast. A last-seen answer
  carries its age and how likely the thing is to have moved, not just a position.
- **Geometry from range data is not perception.** If the robot gives depth or lidar, occupancy and clearance are
  arithmetic on sensor data, and the memory should do that arithmetic. This is where I part from a strict reading of
  "the model does all the perceiving". The model should judge what things are and what matters, but where matter is
  should come from the sensor. Near-miss and "is the way clear" questions are answered best this way (guess, but a
  strong one).

### Indexes, retrieval and verification

I would index four ways:
- by time;
- by space: things by world position, and frames by the region their view covered;
- by identity: thing, then its observations, then their frames;
- by words: full-text search over the agent's own descriptions.

An image-embedding index would help content search, but it is a perception model, so I would make it optional and
compare it.

Retrieval works in order:
1. Ask the structured layer first, because it is cheap.
2. If the answer is missing, old or doubtful, or the stakes are high, open the one or two evidence frames it cites.
3. If the structured layer has nothing, fall back to frame search over the tape, scanning with contact sheets.

In every case, report the doubt and the evidence used.

### Five designs

**A. Tape, notebook and frame search.** Record everything and keep no structured world model. Tools find frames by
time, by place and by coverage, and the agent has contact sheets and its own notes file. *Strengths:* complete,
honest, no write cost, future-proof and simplest. *Weaknesses:* the cost per question grows with the tape,
aggregation and cross-frame metrics happen in the model's head, and in-loop queries are slow.

**B. A world model judged by the agent.** The agent writes structured judgements (things, positions, properties,
events) as it goes. The memory fuses them into tracks and histories and answers queries, with frames optional.
*Strengths:* cheap, fast answers, exact geometry, history and identity, and good aggregation over long horizons.
*Weaknesses:* a write cost every step, coverage of only what was noticed, write-time errors that persist, and a
dependence on agent discipline that varies by model and prompt. The agent must also learn a schema.

**C. Annotated tape (the hybrid; my bet).** It combines A's record and search with B's judgements, written against
frames, plus derived geometry: transforms, coverage, and clearance from range data. Every answer cites frames, and
questions nobody anticipated fall back to the tape. *Strengths:* each question takes its cheapest adequate path, and
the judgements are a rebuildable cache over the record. *Weaknesses:* two paths to learn, a larger surface, and the
agent must still choose to write.

**D. Ask the past (a delegate looks again).** The memory answers a plain-language question by running a sub-agent of
the same model over the tape with A's tools, and returns a short answer plus evidence. The main context stays clean.
*Strengths:* the model does all the perceiving, a smarter model improves it directly, and it handles questions nobody
anticipated. *Weaknesses:* it is costly per question. It also needs the harness to support sub-agents, or else the
memory must call a model, which conflicts with "the memory runs no models" unless the same model counts as the agent.

**E. A background annotator (automatic judgement at capture).** A cheaper model passes over each keyframe and writes an
inventory (things, rough positions, hazards) into the same judgement store, at lower trust. *Strengths:* it closes the
"never noticed" gap, and a complete per-frame inventory makes negatives possible. *Weaknesses:* it costs money per
frame, it is generic rather than task-aware, and it puts a perception model inside the memory.

I considered a sixth option and did not propose it: the robotics stack, with SLAM and open-vocabulary detection feeding
a 3D scene graph (in the style of ConceptGraphs, Hydra or HOV-SG; unverified). It is the strongest on metric and
coverage questions for a robot with an RGB-D camera, and the weakest on plug-and-play and on the quality of its
judgements. I recall 3D-Mem (unverified) reporting that keeping image snapshots for the VLM beat text scene graphs for
embodied question answering. If so, that supports keeping frames in the answer path. I also recall ReMEmbR
(unverified) storing captions of video segments with time and position and querying them with an LLM agent, and
beating long-context baselines at long horizons. If so, that supports an index over the tape.

| Design | Things not noticed | Aggregation | Cross-frame metric | Cost per question | Write cost | Plug-and-play |
|---|---|---|---|---|---|---|
| A tape | yes, slowly | poor | poor | high | none | best |
| B judged | no | good | good | low | high | medium |
| C hybrid | yes, by the slow path | good | good | low, high on fallback | medium | medium |
| D delegate | yes | medium | medium | highest | none | depends on the harness |
| E annotator | mostly | good | medium | low | money per frame | good |

A rough cost crossover (guess). Say B or C writes about 200 output tokens per step, and output costs about 5 times
input. Then 600 steps cost about 600k input-equivalent tokens. If a tape question opens 5 frames, it costs about 10k
tokens. So the structured layer pays for itself on cost only past roughly 60 questions per mission. A person's handful
of questions does not justify it on cost; the agent's in-loop planning queries do. Tool definitions are also a hidden
per-turn cost for any tool-based memory (cached, but present).

### My bet, and how it moves

I bet on **C, built so that it degrades to A**. If the agent writes nothing, it is still a tape with frame search, a
path and coverage. Every judgement the agent does write makes some questions cheaper and exact. The record is what
lasts; judgements and derivations are caches. My honest prior is that A, with a notebook and search, will be close to
C on most families up to a few hundred keyframes. I expect C to win clearly on cross-frame metric questions,
aggregation, coverage and in-loop cost, and A to win on things nobody noticed. The overall ranking then depends on the
mix of questions, which is why results should be reported per family (guess).

How the bet shifts (guesses):
- **Longer contexts and cheaper image tokens** favour A and D, because more frames fit per question and the tape needs
  less indexing. But long-video accuracy still falls with length, and aggregation across many steps stays hard, so the
  geometry layer keeps its value.
- **Smarter models** improve both the judgements made at the time and the second look at question time. They will not
  beat a program at arithmetic over frames, so the derived geometry stays.
- **Cheaper models** make E affordable, with an automatic inventory per keyframe. After that, the agent's own writes
  matter mainly for identity, intent and what people said.
- **The invariant across all of these:** keep the record, compute what can be computed, cache what was judged, and show
  the evidence.

On Dan's leanings: plug-and-play, yes, and capture at the source makes it more so, because the record then does not
depend on how well a model follows instructions. "The model perceives and judges", yes for what things are and what
matters, but no for where matter is when range data exists. "The control loop stays separate", yes, as long as the
loop writes readings into the record; the memory cannot depend on the agent forwarding them.

## 4. How I would test which design is best

### The measure

Run an agent on a mission over time. Then ask questions **after its own context has lost the evidence** (forced
compaction, or a fresh session with only its summary and the memory). Keep the questions **unannounced**, so the test
measures generality rather than whether the agent prepared. Score per question family:
- accuracy, with a tolerance for metric answers;
- calibration: does stated confidence track accuracy, and does the agent say "I don't know" when the evidence is absent;
- tokens and seconds per question;
- write-time tokens per mission;
- a safety weighting, so that being confidently wrong about a hazard costs the most.

Also score the mission itself, because memory is for acting, not just answering: success, steps, rooms searched
twice, and close calls.

### The arms

| Arm | What it is | Role |
|---|---|---|
| context | everything in context, no loss | upper bound, only where it fits |
| none | the agent with compaction only | lower bound |
| notebook | the agent may write its own files, no tape | what the harness gives for free |
| tape | frames on disk with time and pose, plus notebook | Dan's suspicion |
| tape+search | tape plus frame search by place and coverage, plus contact sheets | the strongest arm without judgements |
| judged | a structured memory written by the agent, without frames | structure alone |
| hybrid | judged plus tape plus derived geometry | my bet |
| oracle | a structured memory built from ground truth | separates write failures from read failures |

Every arm uses the same model, harness, mission, step budget and tool-description budget; only the memory differs.

### Questions that separate the designs

| Family | Expected winner | Expected loser |
|---|---|---|
| Not noticed then (about an object irrelevant to the task at the time) | tape, hybrid | judged |
| Aggregation (counts, minimum clearance over the mission) | judged, hybrid | tape, falling off with length |
| Cross-frame metric (distance between two things never in one frame) | judged, hybrid | tape |
| Negative ("did you check the bedroom for X") | explicit negatives, or a second look at the tape | judged without negatives (should hedge or fail) |
| Past state (where was it before it moved) | any arm with history | none |
| Near miss (closest approach to anything fragile) | geometry from range data plus judgement | all others |

Sweep mission length at about 50, 200, 600 and 2,000 keyframes, and plot accuracy and cost per family for each arm.
The length at which the arms cross over is the main result.

Some checks keep the test fair:
- **A scripted agent goes first.** Before any paid run, a scripted agent answers every question through every arm's
  tools. That proves each question is answerable through each arm, so a loss is a design result and not a plumbing
  failure.
- **Score from ground truth.** Score against the world, never against a list of labels the agent was supposed to
  detect, because that grades perception, not memory.
- **Check single-frame questions.** If every question can be answered from one frame at a known time, the benchmark
  favours the tape by construction.
- **Check announced questions.** If the agent is told the questions in advance, the benchmark favours the judged arm by
  construction.

### What would change my mind

- **If tape+search matches hybrid at 600 or more keyframes** on accuracy and cost per family: drop the structured
  layer, and ship a recorder with a frame finder.
- **If judged matches hybrid even on things nobody noticed:** selective writing is less of a problem for strong models
  than I think.
- **If oracle is far above judged:** the bottleneck is capture (what the agent writes), not retrieval. The fix is then
  automatic capture (E), not a better query interface.
- **If metric answers from looking at several frames again beat the numbers stored at the time:** store pointers, not
  numbers.

### The smallest decisive experiment

A simulated home or warehouse with exact ground truth for positions, moves and events, run as two missions. The short
one is about 100 keyframes and fits in context; the long one is about 600 and does not. Each gets 30 unannounced
questions across the six separating families. The arms are none, tape, tape+search, judged and hybrid, plus context on
the short mission. One model and three seeds give about 30-35 agent runs. Cost (guess): $5-15 per long run with prompt
caching, a few hundred dollars in all.

Two cheaper steps come first:
- **Free:** the scripted-agent check above, on both missions.
- **Nearly free: separate capture from answering.** Run each mission once per arm that writes, and freeze the records.
  Then ask the questions in many fresh sessions against the frozen records. This splits "did it get written" from
  "could it be found and used". The answering side can then be repeated across seeds and models without running the
  mission again, at a few dollars per sweep of questions (guess).

If the frozen-record comparison already shows tape+search equal to hybrid on every family at 600 keyframes, the live
runs are not needed to make the call.
