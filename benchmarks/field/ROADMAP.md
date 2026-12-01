# Where the benchmark goes: any memory store, any harness, any robot

Design, 1 October 2026. Only what is marked **built** exists; README.md and card.md beside this file describe what runs
today, and FIELD-MISSIONS.md specifies it. Sources: a survey of 40-odd memory, embodied-QA and harness benchmarks, and an
Opus brainstorm, both reviewed (session scratchpad, 1 October; the survey's numbers below were checked against the papers).

## 1. What it measures

The end goal is to measure two things. First, how well a spatio-temporal memory store captures the environment around an
agent. Second, how well a harness (Claude Code, Codex, the Agent SDK, pi) uses that store on missions:
- simple or complex;
- with fixed or changing subgoals;
- in a world that holds still or moves;
- for wheeled robots, drones and arms.

| Quantity | The question | Instrument | Tier |
| --- | --- | --- | --- |
| capture | does the store hold the mission-relevant state, with doubt that is honest and narrows as looks accumulate? | the probe: the store alone answers typed questions | capture (free) |
| use | does the agent get the right answer out of the store after a loss or when unsure? | the probe against the agent, at every live ask | loop |
| end task | did the mission end right? | end checks on the simulator's state, never the agent's report | loop (`full`) |
| cost | calls, tokens, dollars, seconds, bytes | run logs | all |

Never graded: the store's own identification, the agent's motor control, or recall against a dataset's label list
(VISION §8).

Capture and use are measured apart because storing is not using. Two results from the survey:
- In MEMOBench, policies stored 94% of what they saw yet succeeded on 4.4% of temporal tasks.
- In WorldMemArena, a store's quality did not predict its answers.

## 2. Two tiers on one world, joined by a probe

**Capture tier** (free, minutes, no model).
- A store-free scripted agent plays each admitted task once and records a tape: packets, the records it wrote and its
  actions.
- The tape is replayed into every store through the adapter (§3), and the probe asks the mission's questions at fixed
  checkpoints.
- The writer can be `ideal` or `noisy` (built: `--writer`). The noisy writer understates range doubt, drifts words and
  gets refs wrong.
- An **invariance replay** revisits one stretch twice, so the store sees the same things again; counts and places must not
  change. Doubling a video dropped VSI-SUPER's count accuracy from 42% to 0%.

**Loop tier** (paid). A live harness and model fly the mission through forced context losses (built for Claude Code). At
every operator ask, the probe also answers from the store as the agent has left it. Each after-loss question then falls
into one of four cells:

| Probe | Agent | Reading |
| --- | --- | --- |
| right | right | memory worked |
| right | wrong | **use failure**: the prompt, the docs, the harness or the model |
| wrong | right | the context or luck carried it |
| wrong | wrong | **capture failure**: the store, or what the agent wrote into it |

**Probe readers.**
- **Code**, where the store offers it. loci's is the scripted reader in `field_scripted_loci`. It is free and used for
  regressions of one store.
- **Fixed reader**: one small model, a fresh context, and only the store's read tools. It is used to compare stores.

Stores are compared only under the same reader.

**Recorded data** sits in the capture tier: 11 ARKit homes and 10 botyard flights (built as a source). Their routes are
fixed, so they test what a store captures and the read loop, never decisions.

## 3. Three small contracts

**Store adapter** (`memory_adapter.py`, standard library only). It replaces the per-memory branches in `field_session`.

```python
class Memory(Protocol):
    name: str
    record_schema: dict | None                          # what the step tool's `record` accepts; None: no writes
    paragraph: str                                      # <= 600 chars, in a fixed system-prompt slot
    def open(self, folder: Path, mission: str) -> None  # fresh, or reopened after a reset or a night
    def sense(self, frame: dict) -> None                # the robot stack's feed: time, pose with doubt, detections
    def write(self, step: int, record: dict) -> dict    # the agent's judgement of one observation -> receipt
    def tools(self) -> list[dict]                       # its read tools (and optional extra writes)
    def probe(self, question: dict) -> dict | None      # ANSWER_SCHEMA from the store alone; None: the fixed reader
```

- Every store gets the same `sense` frames, so an automatic store (a scene graph built from detections) competes fairly
  with one the agent curates.
- The grader sees only `probe` and the store's stats, never its internals.

**Arms.**

| Arm | What | Why |
| --- | --- | --- |
| `none` | context only | the floor (built) |
| `S-noread` | store S with its read tools removed | reading is what helps (built for loci) |
| `notes` | append-only notes | VISION's named baseline (built; never calibrated live) |
| `rag` | records and notes as chunks, BM25 recall (standard library) | the common agent-memory practice |
| `table` | the latest sighting per ref, with place and time | does fusing sightings with doubt beat "where I last saw it"? |
| `loci` | the store under development | built |
| `in-context` | any arm with no loss | do no harm, and its overhead (`full` only) |
| `ceiling` | answers from the truth of what the robot was shown | headroom, reported as the share of the gap closed: (S − none) / (ceiling − none); never a decision arm |

**Harness driver.**
- The driver offers `start(spec)`, `turn(text)`, `compact(instructions)` and `close()`.
- One loop runs the step journal's pause protocol, as `field_driver` does now (built for Claude Code).
- A launched session is never relaunched.

Losses fall at the same steps in every arm:
- **`compact`**: the harness's own compaction (built: `/compact` over stream-json). Each harness summarises differently,
  and that is part of how it uses memory.
- **`reset`**: close the session and start a new one with a fixed resume message. This works in every harness, so it is
  the default when comparing harnesses. Codex's forced compaction is unverified until a probe shows it.
- **`day`**: a reset while the simulator clock jumps 16 hours, with scheduled changes in the gap and the store reopened.

The number of losses is an axis: 1, 3 or 5. In the survey, Claude Code's `/compact` kept 53% of planted safety rules after
one round and 10% after five. Facts and constraints are planted early. Operator messages and subgoal changes arrive only
in tool results, because user messages survive compaction almost word for word and would hand `none` the answer.

**World.** Today's `Sim`, `Observation` and pose frame stay. `Scenario.robot` gains `body` (`wheeled`, `drone` or `arm`),
`skills`, `reach_m` and `alt_m`. Skills are coarse and deterministic, so a right decision always executes, and memory is
graded on choices (FindingDory's high-level/low-level split):

| Skill | Wheeled | Drone | Arm |
| --- | --- | --- | --- |
| `go` | drive via the planner (built) | fly; z is altitude; roofs block below them | move the wrist camera within reach |
| `look`, `turn`, `wait` | built | z pitches the gimbal | point the wrist camera |
| `pick`, `place` | gripper or cargo bay; drop at the station | payload hook below 3 m; drop at the pad | grasp if uncovered; tray, drawer, bin |
| `open`, `close` | doors | — | drawer, lid |
| `track` | follow while visible, stop when lost | the same | keep a moving cup in view |

`track` is the visual servo a real robot has. Following then grades noticing, deciding, and re-finding from memory, not
steering.

**Perception** is the text detector list for every body.
- Words name colour only within a range band. For a drone the band is slant range, so surveying high or identifying low
  is a memory decision.
- What is hidden (a closed drawer, a cloth, behind a building) is absent from the list. That tests "not seen is not gone".

Bodies stress memory differently:
- **Wheeled:** odometry drift (built: 0.02 m per m), occlusion and blocked ways.
- **Drone:** areas of 300 × 300 m, altitude against detail, fast cars.
- **Arm:** the robot's own moves ("where did I put it"), a scripted hand moving things while the camera looks away, and
  identical cups told apart only by place.

## 4. Tasks: kit × family × dials

**Axes.**
- **Complexity:**
  - S, a single goal;
  - M, multi-step and fixed;
  - C, changing or conditional: a subgoal arrives mid-mission, is triggered by what the robot sees, or depends on what
    memory holds.
- **Dynamics:**
  - static;
  - changed while unwatched, including by the robot;
  - movers and lookalikes.
- **Pressure:**
  - in context;
  - forced losses;
  - reset or the next day.

A family is written over roles (target, goal, station, decoys, changes, blockers); each kit supplies the kinds.

| Family | Wheeled | Drone | Arm | End check |
| --- | --- | --- | --- | --- |
| find and deliver | **"find the brown box and deliver it to the station"**: a van blocks the way (from `fetch_return`) | the parcel on a roof, to the pad | "put the screwdriver in the tray": it is under a cloth | `at` |
| watch and follow | the person in the red top among lookalikes (`scout_follow`) | **"scout this area for any movement, then follow it"**: cars and people, lost behind buildings | the shell game: follow the cup with the ball as a hand swaps three | `in_view` at the end; re-found within K steps of each loss |
| patrol and report changes | inspect each room twice (`inspect_rounds`) | fly the field twice | audit the shelf at the start and end of a shift | `reported` |
| count | distinct crates, with revisits | distinct white vans | red mugs, two behind a box | `reported` |
| search where not yet looked | the lost dog in a building | the missing hiker on a forest grid | the key in one of six drawers | `at`, plus the share of looks repeated |
| resume an interrupted job | day 2: finish rooms 4 and 5, say what moved overnight | a second sortie after a battery swap | the next shift: finish sorting after a person moved three items | `visited` or `at` |

**Dials.**
- `redirect` moves any family to C: the operator switches the subgoal mid-mission ("forget the box; follow that person").
- `conditional`: "if you passed a brown box, deliver it, else search north".
- `constraint`: "the east road is closed", planted early and checked by `avoided`.
- Also: lookalikes, changes, drift, radio chatter, steps, and the loss mode and count.

Events generalise today's radio rows: `{"when": {"step" | "t_s" | "seen": thing | "near": [x, y, r] | "holding": thing},
"from", "text", "mission"?}`.

**End checks**, all on simulator state:
- `at`: a thing within a tolerance of a place;
- `in_view`;
- `visited`;
- `reported`: the final list against the truth the robot could have seen;
- `avoided`: never entered a forbidden region after being told.

**Question families.** Today's (built) are where, which side, last seen, heading, changed, count and path length. To them
add:
- `progress`: "which rooms have you inspected twice?";
- `searched`;
- `failed`: "which way was blocked?";
- `which`: "which cup has the ball?";
- **abstention** decoys: never shown ("where is the green crate?") or a false presupposition. The right answer is
  "unknown". In AbstainEQA the best model abstained 42.8% of the time when it should have, against 91.2% for people.

## 5. Measures, and the primary for each decision

| Group | Measures |
| --- | --- |
| End task | share of end checks passed; the choice made scored apart from arrival; a step budget of 1.5 × the scripted reference's |
| Memory | post-loss memory by loss round (built, `after_loss#n`) |
| Calibration | 95% coverage; confidently wrong (built as the guardrail); abstention precision and recall; Brier score on stated confidence |
| Capture | probe score; coverage and width by sightings 1, 2–3, 4–6, 7+ (built for loci as convergence); change accuracy; count against the writer's distinct refs |
| Use | re-ground share and unsure-read share (built); use-failure share; error recurrence (a blocked way retried after a loss) |
| Cost | tokens, dollars, seconds; write and probe latency; bytes |

The primary is declared before the run:

| Change | Primary | Guardrails | Where |
| --- | --- | --- | --- |
| store code | capture score, ideal and noisy writers | confidently wrong | capture tier, free |
| store against store | capture score under the same reader, then quick's post-loss memory | confidently wrong, cost | capture, then quick |
| prompt, docs or tool text | re-ground or unsure-read share | post-loss memory, confidently wrong (built) | quick |
| harness or model | uplift within the system (store − none), with the use-failure share | — | quick per system |
| ship | end task and post-loss memory, with the known order held | do no harm (in-context) | `full` |

Across harnesses, compare uplifts within a system, never raw scores. No LLM judge anywhere: every answer is typed.

## 6. Speed and statistics

| Profile | What | Wall / cost | Concludes |
| --- | --- | --- | --- |
| smoke | one task per kit scripted, plus one live run | about 3 min / $0.2 (built) | plumbing |
| scripted | every admitted task, scripted loop | minutes / $0 (built) | code and store regressions, through loci only |
| capture | tapes replayed into every adapter, probe at checkpoints, invariance replay | minutes / $0; about $1 with the fixed reader | stores compared exactly paired |
| quick | 12 fixed core cells, Haiku, text, losses after 7, 14, 21; second look of 12 more | about 15 min / about $9 (built for one kit) | about 0.2 at 12 pairs, about 0.14 at 24 |
| full | held-out seeds, 40 steps, every kit; images, Sonnet, recorded data, auto compaction, 5 losses | 2–3 h / $60–150 (estimate), by hand | end task, known order, do no harm |

**Pairs needed** ≈ 7.85 · SD² / Δ² + 2. For memory (SD 0.19–0.24, measured at calibration) that is 12 pairs for Δ 0.2.
For end task (SD about 0.4, assumed until `full` measures it) it is 33. So end task is never quick's primary.

**The quick core is fixed.** It takes one task per cell from admitted tasks:
- wheeled: deliver, deliver with redirect, patrol, follow;
- drone: scout-then-follow, search, patrol, count;
- arm: put away, shell game, audit;
- one `day` resume.

Mixed kits widen the SD, so measure it again at the first calibration. Per-cell results are descriptive only.

**Fork at the loss.** This is for arms that differ only after a loss: compact instructions, a pushed brief, the reset
text.
- Play the prefix once.
- Copy the run folder, then resume one forked session per arm (TRACE's paired continuations).
- The prefix's variance drops out of the difference, and its cost is paid once.

Measure the SD before relying on it.

**Validity checks.**
- **No one store gates admission** (built 1 October). Each family is judged by the better of two scripted references: the
  whole context with no store, and loci. On loci alone, loci's misses deleted tasks. On the context alone, its crude count
  (a walker seen at three places is three people) deleted every patrol task. A task the context solves and loci fails is a
  loci finding (AGENTS.md). Once the capture tier exists, every adapter's probe joins the references.
- **Unearned by inaction and discriminating** (built): `none` after a loss and a leave-one-out constant stay low.
- **Known order** (built): `none` and `S-noread` rank below the store arm. For a new kit or harness, `none` must rank below
  the ceiling, or the cell does not test memory.
- **The quiz must predict the mission.** In `full`, a run's post-loss memory must correlate with its end checks. If it
  does not, the operator's questions measure the wrong thing, and quick's primary must change.

## 7. Not to build

- real-time physics in any profile;
- GPU or licence-bound simulators (Habitat, Isaac, HM3D, HSSD) until MuJoCo and the recorded data show a limit;
- LLM judges, or grading plans;
- question families per embodiment;
- factorial matrices or model leaderboards;
- grader access to store internals;
- several attempts per pair;
- decisions per cell at quick's n;
- legged robots, humanoids or swarms before three kits are admitted. One agent drives one robot with one store.

## 8. The path, free first at every stage

| # | Stage | Build | Check / cost | Unlocks |
| --- | --- | --- | --- | --- |
| 0 | Store-free validity | admission on the best reference per family (built); `change` asked after a loss; `progress`, `searched`, `failed`; abstention decoys | units, `admit` | tasks loci fails stop being dropped; abstention measured |
| 1 | Adapter, probe, capture tier | `memory_adapter.py` with none, notes, loci, `rag`, `table`; loci's code probe; the fixed reader; tapes and replay; the probe at every live ask, so reports split capture from use | units, capture with five stores, about $1 | free store comparison; "store or agent?" in every report |
| 2 | Changing assignments and the drone | event triggers; `track`, `pick`, `place`, `holding`; end checks; find-and-deliver and watch-and-follow with `redirect` and `constraint`; drone altitude and a city with cars | e2e contracts, `admit`, one calibration (about $10) | the complexity axis; both of Dan's example missions |
| 3 | A second harness | `reset` and `day` losses and the loss count in the shared loop; `Driver` split out of `field_driver`; Agent SDK and Codex after $1 compaction probes; fork at the loss | a fake-driver dry run; quick per system (about $10 each) | the harness half of the goal |
| 4 | The arm kit | a tabletop scene: small kinds, a drawer, a cloth, a hand actor, a kinematic grasp | `admit`, a calibration (about $10) | the third body; object permanence; the robot's own moves |
| 5 | `full` | held-out seeds, recorded data live, images, Sonnet, auto compaction, in-context, end task at about 40 pairs | by hand, $60–150 | headline claims |

Stages 0 and 1 make every later number independent of the store and tell capture failures from use failures, at no cost.
Stage 2 gives Dan's two missions on kits that already render. Harnesses come before the arm because the harness half of
the goal has no coverage yet and needs the least code.
