# Vision: the long-term spatio-temporal memory of an agent

Read this before designing, building or testing anything. It says what loci is, what it is not, and what counts as
success. When a choice is unclear, this file decides.

---

## 1. What loci is

- **A tool an agent uses.** The agent perceives through a robot's sensors (a drone, a home cleaning robot, a robot
  arm, a humanoid) or watches their data. loci is its long-term memory of what is where, and how that changes.
- **Human memory is the model.** A person opens their eyes, sees, and keeps a mental map of what matters. They close
  their eyes and move, or wait, then open them and look again. Each look is fitted into the map: it grows richer,
  places become surer, and changes stand out. The agent is that person: its context is short-term memory, and loci is
  long-term memory.
- **A cloud that collapses into certainty.** Memory starts vague: rough sightings, wide places, open identities,
  uncertain labels. As observations arrive, the agent collapses it. Labels firm up, places tighten, identities settle,
  and how the space evolves over time becomes known.
- **In one sentence:** an append-only store of what the agent observed and judged. It fuses repeated observations into
  beliefs with honest doubt, and answers spatio-temporal questions fast.

## 2. Who does what

| The agent (the reasoner) | loci (the memory) |
| --- | --- |
| Perceives: what each thing is, where it is and how big, with its doubt (the robot's loop gives loci each sensor dump's files, time and pose) | Keeps every sensor dump it is given (a look: the files byte for byte, the time, the robot's pose), forever, and gives the files back as stored |
| Decides what matters for its mission, and records only that: new things and changes, citing the look they came from | Stores the agent's claims: attributed, with doubt, append-only, each citing its look |
| Judges identity: "the same car as before", "a different chair" | Combines the agent's repeated observations: places tighten, labels firm up, speed follows from the agent's identity judgements |
| Plans where to look and where to go | Answers the questions plans need: where last seen, how fast and which way, where already searched, what changed, where I have been |
| Corrects itself with new claims | Says "unknown" when the evidence cannot support an answer, and says what would settle it |

loci never:
- interprets a sensor file: it keeps it, indexes it by the numbers it is given (the loop's and the agent's), and returns it as
  stored;
- decides what matters;
- plans or acts;
- replaces the agent's perception or identity judgement;
- forces an answer.

Any automatic estimate or association is an optional, attributed helper: the agent sees its output and can overrule
it. The mission decides what gets stored. That is the filter that keeps out every blade of grass: told "clean this
house", the agent records furniture, doorways and dirty floor, not crumbs.

## 3. The floor, and optional processing

- **The floor is one camera and the agent's own eyes.** The agent identifies, labels, estimates distance, judges
  identity and fills the store by itself. Everything must work here.
- **Processing modules are optional and modular.** Detection, segmentation, depth, relative motion, place recognition,
  appearance embeddings and association hints are added, enabled or removed by the user. Each is a separate tool, not
  part of loci: the agent reads its output next to the raw sensor data and writes its own estimate into loci, with its
  own doubt. They help; the agent decides. Swapping a module changes no schema and no caller.
- **More data, better sensors and better models raise fidelity through more claims, on one code path.**

| | Floor | Between | Ceiling |
| --- | --- | --- | --- |
| Sensors | one camera | many photos, capture times, pose | calibrated cameras, mounts, synchronised clocks, IMU, GPS, commanded moves, several cameras |
| Processing | none | a detector, single-image depth | stereo depth, embeddings, place recognition |
| What loci can say | rough, wide doubt, often unknown | sizes, distances, a path | positions to centimetres, speeds, identity across gaps, what changed |

## 4. The interface: fast and intuitive for the agent

Agents are slow and pay per token: one see-think-act cycle takes seconds to minutes. loci's job is to minimise the
calls and tokens between the agent's question and a trustworthy answer.

- **Four tools mirror the layers:** the robot's loop records each look (evidence: the dump's files, its time and the
  robot's pose) through loci's `remember`; the agent's `remember` annotates looks (claims); `forget` withdraws claims;
  `recall` answers from beliefs; `view` gives a look's files back as stored. The same four work in Python, the CLI and MCP
  (stage 1b: AFTER-THE-KILL-RULE.md).
- **The loop records every look; the agent writes only what it judges worth remembering** (`remember` about a look,
  naming it by its frame label), when it judges it: a robot whose loop reports no pose keeps
  the default role, in which the agent writes its looks and states their poses as it can. What it writes: new things (kind, where they are and how big, with doubt, how they change:
  fixed, movable, mobile, transient), things that moved or changed, by their handle, what it looked for and did not
  find, which way is clear (`free`), and a note. A known thing that is unchanged needs nothing: its sighting is in the
  look's files, and a later question finds it through the looks index and a second look (`view`).
- **Recall is cued.** `recall(brief=true)` re-orients the agent: where it is, what is around it, what changed
  lately, its last note and what to recheck, with each thing's handle, how likely it is still there and when it was
  last seen, so the agent can recognise things. Everything else is one `recall` away. Lists are ranked and bounded;
  they say what was left out.
- **Questions the agent must be able to answer in one call:**
  - Where did I last see X, and how sure am I?
  - How fast, and which way, was it going?
  - Where have I already looked for X?
  - What changed here since I was last here?
  - Where have I been?
  - What is still uncertain, and what would settle it?
  - How far apart were two things at a given time?
  - Which looks covered this place, and what did they show?
- **Answers are short:** the number first, with its doubt, citing the evidence. "Unknown" comes with what would settle
  it.
- **Names round-trip, and errors teach.** Every name loci prints is accepted back. Errors say where, what is wrong, and
  show a valid example.
- **Seeing the world.** Agents read short text and, on request, exact numbers as JSON (`detail`), and look again at
  stored files with `view` and, on request, a drawn map of their memory from above and two sides (`view map=true`, since
  7 November 2026: three orthographic panels of the same beliefs, never a render from an arbitrary pose). Every answer about
  space has three states: clear (only where the agent said `free`), no recorded thing (inside a look's cone, occlusion
  unknown) and unknown (in no look's cone).
- **A person explores the agent's mental map in 3D** in the browser (`loci explore PLACE`): every look where it was
  taken, every annotation, the fused beliefs with their doubt, at any world time and as believed at any record time. It
  is read-only, and the agent never needs it.

## 5. Data that stays findable and converges

Agents use different words for one thing across time and models: "couch" last week, "sofa" today; "car", then "red
hatchback".

- **One identity, many names.** A thing accumulates its labels (with probabilities), its kind, its names and its
  descriptions.
- **Any word the agent has used for a thing, or its kind, finds it.**
- **The agent sees the vocabulary already in use** when it writes and searches, so it can reuse it.
- **A search never misses silently.** A miss shows the words and kinds in use nearest the query, so the agent can
  retry with its own understanding. Meaning is the agent's job, or an optional embedding module's. loci's job is to
  keep the vocabulary visible and consistent.
- **What a thing carries:**
  - identity, kind, and labels with probabilities;
  - the probability it exists;
  - its place over time, with doubt: still, moving, unseen, gone;
  - its sightings, with their evidence;
  - searches that found nothing;
  - the relations the agent states.
- **Beliefs converge.** Each observation narrows the cloud, and loci shows what is still open, so the agent can decide
  where to look next.

## 6. Doubt and time

- **Every value carries its doubt.** A position has a 95% radius, a label a probability, an identity judgement a p.
- **Hypotheses, not verdicts.** "Bird, plane or drone?" is a distribution. "The car from two minutes ago?" is an open
  question with a p.
- **Unknown is an answer.** It comes with what would settle it, which tells the agent where to look next.
- **Not seen is not gone.** A thing counts as gone only when a look that could have seen it did not.
- **Two times.** Every claim has when it was true in the world and when loci learned it. So loci answers "where was the
  car at 10:02?" and "what did I believe at noon?".
- **Each thing has a timeline:** where it stood still, when it moved, and the gaps nobody watched. Motion follows from
  the agent's identity judgements. loci flags a judgement that implies an impossible speed; the agent decides.
- **Nothing is predicted.** A thing last seen moving is unknown now, with its last place, speed and heading for the
  agent to reason from.

## 7. The record is kept; beliefs are recomputed

- **Evidence is kept forever.** A later, better model can reprocess it, or a new mission can re-read old looks,
  without flying again.
- **Claims are only added.** Each claim is attributed: who made it, how sure, and what it rests on. A correction is a
  new claim.
- **Beliefs are derived from claims on demand, and are disposable.**
- **Fusion weighs each estimate by the doubt the agent states.** Every claim is attributed to the run that wrote it
  (producer and model); weighting sources by their record of being right is not built. The agent can correct any
  estimate with `forget`.

## 8. Success, and how to test it

**Success:** an agent on a mission, using loci, gets correct, calibrated spatio-temporal answers faster and more
cheaply than without it. Its memory grows from uncertain to certain as data arrives.

**Test:**
- **The loop, not the parts.** Run the agent and loci together on a mission, over time, with memory the agent built
  itself. Grade the mission's questions (where is X, how fast, where searched, what changed, is the path clear) on
  correctness, calibration and cost (calls, tokens, seconds).
- **With and without loci.** Compare the same agent without loci, using only its context or a notes file, on the same
  data.
- **Beyond the agent's context.** Run long enough, or restart the agent's session mid-mission, that its own context
  cannot hold the mission.
- **Fidelity over time.** Answers and doubt should improve as observations accumulate, and never be confidently wrong.
- **One camera first.** First scenarios:
  - A home cleaning robot over days, on real home imagery (ARKitScenes): rooms, doorways, obstacles, what moved, where
    not yet cleaned.
  - A drone following a car that disappears behind buildings: where last seen, speed and heading, where already
    searched, what to check next.

**Do not test** (each has cost this project time):
- loci's own identification or labelling;
- the agent's control skill, such as how well it follows the car;
- recall against a dataset's label list: the agent chooses what matters, so grade what the mission needs;
- single frames with memory fed from ground truth as the main measure: the loop is the unit;
- candidate lists chosen with ground truth;
- bursts short enough for the agent's own context to hold.

Every test states what it measures, is paired and sized to answer its question, and reports failures as they are
(FINDINGS.md, TESTING.md).

## 9. Lineage

From moving-object databases (MobilityDB, MEOS): a place is a function of time, with gaps. From scene logs (Rerun):
the state at a time. From change detection (Khronos): evidence of absence only from looks that could have seen. From
bitemporal stores (XTDB, Datomic): two clocks and append-only facts. From robot knowledge bases (KnowRob): properties
over intervals. New in loci: an agent as the main writer and reader, whose judgements are attributed claims, and
answers built to be read by a model. PRIOR-ART.md has the detail.
