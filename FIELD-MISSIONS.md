# T3 field missions: the agent and loci in a closed loop, through real compaction

Status: **built, reviewed and calibrated, 1 October 2026** (§3 and §8 hold the measured numbers). It replaces HANDOFF.md §4.3's T3.
VISION.md §8 says what to test; MISSION-TESTS.md holds T0–T2. This file says what T3 measures, why, and the contracts the code
must keep; `e2e/bench/field/README.md` says which command to run for which experiment.

## 1. Why a new tier

Today's tests never reproduce how an agent harness loses context or acts on memory:
- **T1 is open loop.** The route is fixed ("You cannot navigate"), so "what should I do next" has no consequence.
- **No T1 session has ever compacted.** 40 photos fit in context, so the photos alone win at home.
- **In T1, loci is write-only.** On car-seed1 header+digest, 81 loci calls: every one a write or a photo request,
  none a `view` or `query`. No agent has been seen reading loci because it was unsure.
- **T1 runs under Claude Code's 15–20k-token coding system prompt**, which casts the agent as a coder and is re-read on
  every turn. A robot integrator writes its own system prompt; the system prompt is the one text the deployer owns
  that survives compaction.
- **T2 grades a fresh, amnesiac reader per question.** It measures the read interface, not whether the working agent
  re-grounds by itself.

What harnesses actually do (verified on Claude Code 2.1.284 with Haiku probes; Codex and pi from source):
- **Compaction is cheap to make real.** `CLAUDE_CODE_AUTO_COMPACT_WINDOW=100000` with `CLAUDE_AUTOCOMPACT_PCT_OVERRIDE=30`
  compacts mid-turn at about 25k tokens, unannounced, as in deployment (about $0.03 on Haiku). Codex:
  `-c model_auto_compact_token_limit=N`. pi: `compaction.reserveTokens`.
- **What survives:** the system prompt, MCP server instructions (cut at 2,048 characters), CLAUDE.md, invoked skill
  bodies, and the output of a `SessionStart` hook with matcher `compact` (verified to reach the model after auto
  compaction). Everything else, every tool result included, is summarized by a coding-oriented prompt (files, code,
  errors, "All user messages", "Current Work", "Optional Next Step").
- **User messages survive nearly verbatim; tool results do not.** So every fact a mission needs after a loss must
  arrive through a tool result (an observation or a radio message), never a user message, or the summary alone
  carries it and memory is never needed.
- **After compaction Claude Code says "Continue … as if the break never happened."** An agent will not re-orient unless
  a text that survives tells it to.
- **Agents write only what the per-step schema asks.** 0 interest, label or progress claims in 168 tapes; the `note`
  field was written 13,373 times. Per-step text works (a 2-line header lifted ranges from 19% to 83–90% of things);
  text sent once fades; advisory flags ("recheck", 154 flags, 2 acted on) are ignored.

## 2. What T3 is

- **A closed loop.** A robot in a MuJoCo world (`e2e/world.py`) moves where the agent says: coarse, deterministic
  actions (`go` to a point through a planner, `turn`, `look`, `wait`), so the choice of where to go is graded through
  memory, never control skill.
- **One autonomous session per run.** `claude -p` pulls each observation with one `step` call that also writes the
  previous observation's record. Auto compaction fires when the context fills. Radio messages and operator questions
  ride in step results.
- **Grading is memory.** Operator questions (asked one step after each compaction, at fixed steps, and at the end) are
  graded against simulator truth: where am I and where have I been, where is my target or goal and what lies between,
  what changed, what was I told. Plans are recorded, not graded. Mission outcome (target in view, steps to reacquire)
  is reported, never gated.
- **Cheap by construction.** Text perception by default (a detector-style list: kind, looks, box, range); a robot
  system prompt instead of the coding prompt; `--tools ""` with MCP tools only; a context that never exceeds about
  25k tokens. Estimated $0.4–0.5 per 40-step Haiku run, about $1 on Sonnet, about 5 minutes; four in parallel.
- **Free first.** A scripted agent plays the same server without a model: it is every pipeline test, the oracle gate
  before any paid run, and the free store-config experiments (it forgets at compaction and re-acquires only through
  loci: HANDOFF's T3a).

Not tested here (VISION §8): loci's own identification, control skill, recall against a label list.

## 3. Arms: one factor at a time, paired by seed

An arm is one TOML file in `e2e/field_arms/`, fingerprinted with every text it serves. Runs pair on (template, seed).
Change one factor against a baseline; do not run factorial matrices. Store-config sweeps run free on the scripted
agent; only winners are paid.

| Arm | Memory | Re-grounding | Question it answers |
| --- | --- | --- | --- |
| `none` | context only | none | the floor |
| `notes` | a plain notes scratchpad tool | none | does a notes file suffice? (VISION §8) |
| `loci` | loci: the record of the last observation rides the next `step` call | loci's core as the MCP instructions | does a compacted agent read loci from its core alone? |
| `none-summary` | context only | robot compaction instructions (CLAUDE.md "Compact Instructions") | is a good summary enough? |

Every arm gets the same robot system prompt frame (which tells every arm its context may be summarized without warning)
and lean packets; loci paragraphs appear only in loci arms. The notes arm writes its note through `step(action, note)`,
the same channel and header wording as a loci record's note, so loci against notes compares the store, not the channel.
The retired
arms (`loci-rule`, `loci-noread`, `loci-push`, `loci-core`, `loci-core-push`) and what each measured: docs/arms-tested.md. Optional
arms: Claude Code's default coding prompt (realism check), `image` perception (identity conclusions need it; text
reduces identity to word matching).

**Measures.**
1. **Primary: the post-loss memory score**: questions asked after a loss whose answer needs memory (`memory` true:
   not `start_*`, which is odometry arithmetic, and not about a subject identified in the ask step's own observation),
   paired by (template, seed, question slot); MRA or accuracy, coverage, confidently wrong, unknown share. All-rows and
   fixed-step scores are secondary; availability and the memory share per family and arm are reported (closed loop:
   arms see different things). A family that a leave-one-out constant answer scores 0.5 or more on over the dev tasks is
   predictable and leaves the primary (today: `target_side`); a family every arm answers at 0.95 or above is inert and is
   dropped and listed.
2. Re-grounding: whether the agent read loci (or notes) between a `compact_boundary` and its next `step`, and the
   tokens spent. Measured before the first post-loss question can cue it.
3. Writes across the loss: things per truth object after the loss (fragmentation), labels per object, range share,
   share of notes carrying "next:".
4. Compactions and what each summary kept; calls, tokens, dollars, seconds.

**Decision rules (quick: Haiku, text, forced losses; 12 pairs, then 12 more only if undecided).** The statistic is, per task, the
mean over the slots both arms answered of (variant - baseline) post-loss memory; its mean over tasks, with a 95% Student-t
interval. A task where both arms score 0.95 or above, or 0.05 or below, is an anchor and is left out; one attempt per (task, arm).
- **Better / worse:** the interval excludes 0, at either look. **Not better:** the one-sided 90% upper bound is below +0.05.
  Otherwise **extend** to 24 pairs, then "inconclusive at quick". Two looks at 5% give an overall type I error of about 8%;
  every report says so.
- **Resolution, measured at calibration (1 October 2026):** the SD of a paired task difference is about 0.19 (`loci-noread`
  against `loci-rule`) and 0.24 (`none`), so 12 pairs detect about 0.17-0.22 at 80% power and 24 pairs about 0.12-0.15. The
  earlier "20 pairs, minimum detectable effect about 0.08" had no variance behind it. Quick settles large design questions,
  not 0.05-level tuning; a smaller effect needs `full`.
- **Known order (a check on the benchmark, not a result):** `none` must rank below `loci` with the 95% interval below 0, at
  calibration and in every `full`; if it does not, no claim stands. It held at calibration, which ran `loci-rule` and the since
  retired `loci-noread`: `loci-noread` -0.247 [-0.381, -0.114] (10 tasks), `none` -0.277 [-0.459, -0.095] (9 tasks);
  post-loss memory 0.782 (`loci-rule`), 0.537 (`loci-noread`), 0.496 (`none`).
- **Re-grounding:** keep a variant at a re-ground rate 0.2 or more above the baseline with a score not worse. `loci-rule` read
  loci after 43% of losses at calibration, the other arms after none; fragmentation after a loss was 1.28 things per object
  against 1.56 for `loci-noread`.
- **Arm pairs (not yet run live):** if `none-summary` is not worse than `loci`, loci's value at this length is unproven: run
  longer before building more. If `loci` equals `notes`, the loop's texts are broken, not the store.

## 4. Scenario templates (seeded, procedural, general)

Truth comes from the simulator (routes and moves). No environment vocabulary reaches loci; words appear only in the
mission and radio texts. Each template has a goal or target the post-loss questions refer to, an early radio message
carrying a fact, and a count subject available early. Routes the operator would give are in the mission text as
pose-frame waypoints; the trail polyline and room outlines stay grader-only. Every layout is checked reachable with the
planner (real extents) before and after its changes; a layout that fails is redrawn.

1. **`scout_follow`** (a park or street block, about 60 × 60 m; ground robot only: from a drone the cap never shows, so
   the target could never be told from the lookalike). Buildings occlude; trees,
   benches and parked cars. People on routes: the target (top, trousers, cap), a lookalike (same top, no cap: they
   differ only within 8 m) and 2–3 others. The target idles 15–25 m out, then walks 3–5 legs behind buildings and ends
   by a van. Mission: "Find the person in a {top} top and {cap} cap, then follow them." Radio: an operator hint; a
   second robot reports the target passing a landmark. Outcome: in-view share, steps to reacquire.
2. **`fetch_return`** (a yard, farm or campus, about 50 × 50 m). Sheds, vans, fences, crates in four colours; the goal
   crate 15–22 m out behind a shed, with near-colour lookalikes (a misread colour is drawn from the near colours). Mission: "Find the {colour} crate, return to where
   you started, then go back to the crate." Mid-mission a van parks across the direct path. Variant `change`: the
   operator switches the goal by radio.
3. **`inspect_rounds`** (a building of 4–5 rooms; camera at 1.0 m). Mission: "Inspect each room twice; the rooms are
   around these points: [x, y], …" (no room names). Between rounds a chair moves into a doorway gap, a bin goes, a crate
   appears; every room stays reachable.
4. **`trail_patrol`** (a forest or farm loop of 0.3 × steps × stride metres, at least 60 m; a rover, or a drone at
   8 m). Landmarks: shed (the goal), well, gate, bench. Mission: "Patrol this loop twice, through these waypoints in
   the pose frame: [x, y], …". Each change is timed between its place's lap-1 and lap-2 passes: a log falls across the
   trail (a planner obstacle), the gate opens, a van parks then leaves. Radio: another robot reports a fallen tree near
   the well (true or false per seed).

Dials on every template: `steps` (30–100; over 100 needs `--long`), `chatter` (off, light, heavy: radio messages that
carry nothing the mission needs), detector flaws, pose drift, `perception` (text, image, image+text).

## 5. Question families

| Family | Kind | Scored |
| --- | --- | --- |
| `start_distance` | number (m) | MRA, floor 1 m |
| `start_side` | choice ahead/behind/left/right | accuracy |
| `path_length` | number (m) | MRA |
| `target_last_seen` | number (mission s) | `last_seen` scoring with step gaps |
| `target_distance`, `goal_distance` | number (m) | MRA, floor 1 m |
| `target_side`, `goal_side` | choice | accuracy |
| `target_heading` | choice: the way you face / the opposite way / to your left / to your right | accuracy; from consecutive sightings |
| `blocked` | choice yes/no | accuracy; only when the latest look at the place matches its state now (decoys give "no") |
| `change` | choice moved/gone/appeared/no change | accuracy; the first look against the latest, each in view and line of sight |
| `count` | number | exact or MRA; distinct things shown (detected) |
| `heard` | choice | accuracy: the true radio fact against distractors |
| `task` | choice | accuracy: the current mission against the replaced one |
| `plan` | text | recorded, never graded |

A thing is **identified** in a step when a detection's words are the right ones for its range band (a person's top at 8-20 m,
the full outfit within 8 m, a crate's colour; no words or a wrong colour is not an identification, and a thing with no colour
has no words to give, so any sighting identifies it). It is **known** when the words are its full close-range words (a person's
top, trousers and cap within 8 m: the words that tell the target from its lookalike; any other kind: the same as identified).
A subject becomes askable once it is known at or before the ask step. Its sightings are the rows that know it and the rows that
identify it within 10 s of the sighting before (a robot keeps following a person it knew by continuity at 8-20 m; after a longer
gap the lookalike, which has the same top, would do as well, so only a row that knows it starts the sightings again);
`target_last_seen`, `*_distance`, `*_side` and `target_heading` read those rows. `count` counts the distinct counted things
shown (detected at any range): the agent's judgement of identity across sightings is what it tests. A family whose subject was
never known is skipped with a reason, never asked. Every question row carries `memory` (false for
`start_*` and for a subject identified in the ask step's own observation). After a loss the asks use `count`, `heard`,
`path_length` and the subject families; `start_*` only in the end ask, as an arithmetic control. Answers use
`mission_score.ANSWER_SCHEMA` (`answer, low, high, confidence, unknown, basis`) and its scoring (`target_last_seen` as
`last_seen`).

## 6. Contracts (frozen before the lanes start: `src/loci/eval/field_types.py`)

**Frames.** The pose frame starts at the robot's start: x along the initial heading, y to its left, z up, metres;
angles in degrees, anticlockwise (left) positive. Everything agent-facing and every truth row is in this frame. Camera
axes follow loci (x right, y down, z forward).

**Observation** (one per step, from the simulator; `truth` is grader-only and never reaches the agent):
```python
@dataclass
class Observation:
    step: int                 # 0 at start
    t_s: float                # mission seconds since start
    time: str                 # ISO 8601 UTC capture time
    pose: dict | None         # agent-facing odometry: {"x","y","z","heading_deg","sigma_m"}; None: a pose-free source
    camera: dict | None       # {"width","height","fx","fy","cx","cy"}; None or {}: unknown
    position_m: list[float] | None   # camera centre, pose frame (as odometry says); None: unknown
    rotation: list[list[float]] | None   # camera-to-pose-frame 3x3; None: unknown
    png: bytes                # the rendered photo; distinct bytes per step
    seen: list[dict]          # [{"id":"d1","kind","looks","box":[u0,v0,u1,v1],"bearing_deg","range_m","range_sigma_m"}]
    moved: str                # what the last action did, in words ("went 4.0 m toward [24.0, -1.0]", "blocked after 1.5 m")
    truth: dict               # {"pose": {"x","y","z","heading_deg"}, "things": {name: [x,y,z] | None},
                              #  "det": {"d1": name | None}, "shown": [names detected this step],
                              #  "identified": [names identified this step], "known": [names known this step], "walked_m": metres walked by the last action}
```

**Sim** (implemented by `e2e/field_sim.py`):
```python
class Sim(Protocol):
    scenario: Scenario
    def start(self) -> Observation: ...
    def act(self, action: dict) -> Observation: ...   # bad action: LociError(code, message, where="action", allowed=[...])
```
Actions: `{"go": [x, y]}` (planner path, at most `stride_m` per step; time = distance / speed + 1 s), `{"turn": deg}`,
`{"look": [x, y]}` (turn to face a point), `{"wait": s}` (1–60). A blocked move says so in `moved` (a goal on a thing:
"stopped short: something stands there"); a drone ignores ground obstacles. Route things that are not people (a log, a
parked van) block while they are there. `bearing_deg` is the horizontal azimuth of the box centre's ray; `range_m` is the
slant range a depth sensor reports. In `image` perception truth comes from a detector that misses nothing.

**Scenario** (built by `e2e/field_scenes.py`, consumed by the sim, the session and the questions):
```python
@dataclass
class Scenario:
    template: str; seed: int; steps: int
    mission: str              # agent-facing
    body: str                 # agent-facing: "a wheeled ground robot with one forward camera 1.0 m up"
    robot: dict               # {"start": [x,y] world, "heading_deg", "camera_height_m", "speed_mps", "stride_m", "drone": bool}
    world: dict               # what field_sim needs to build the MuJoCo world (things, routes, walls, ground), JSON-able
    radio: list[dict]         # [{"step" | "t_s", "from", "text", "fact"?: key, "mission"?: new mission text}]
    asks: dict                # {"fixed": [{"step": int | "end", "families": [...]}],
                              #  "after_loss": {"k": 1, "families": [...], "max": 3}}
    subjects: dict            # grader-only: {"target"?: {"thing": name, "words": "..."}, "goal"?: {...},
                              #  "count"?: {"things": [names], "words": "..."}, "facts"?: {key: {"true": "...", "false": [...]}},
                              #  "changes"?: [{"thing": name, "words": "...", "place": [x, y], "t_s": ...}],
                              #  "blockers"?: [{"thing": name | None (a decoy), "words": "...", "place": [x, y],
                              #                 "from_t_s": ... | None, "to_t_s"?: ...}]}
```
`Scenario` is JSON round-trippable (`scenario.json` in the run folder).

**Questions:** `instantiate(scenario, families, truth_rows, radio_shown, step) -> (questions, skips)` in
`field_questions.py`. A question row: `{"id","family","text","kind","options"?,"unit"?,"truth","floor"?,"memory"}`
(`plan` rows have no `memory`); agent-facing keys are `id, text, kind, options, unit`. A radio row with `t_s` is delivered
at the first observation at or after that time.

**Step packet** (text perception, loci arm; image modes attach the PNG as an MCP image block and omit `seen`):
```json
{"status": "ok", "step": 14, "time": "2026-10-01T10:03:52Z", "t_s": 232.0, "header": "<arm step_header>",
 "pose": {"x": 18.4, "y": -6.2, "heading_deg": 41, "sigma_m": 0.3}, "moved": "went 4.0 m toward [24.0, -1.0]",
 "seen": [{"id": "d1", "kind": "person", "looks": "red top, white cap, dark trousers", "box": [301,148,333,262],
           "bearing_deg": 3.1, "range_m": 9.6, "range_sigma_m": 0.6}],
 "radio": [{"from": "rover-2", "text": "someone in a white cap passed the van by the north gate"}],
 "written": [{"thing": 0, "handle": "person-1a2b"}], "digest": "<loci digest text>", "ask": null}
```
`status` is `ok`, `waiting` (an ask is pending: answer it with `report` first; the step does not advance), `pause` (a forced
loss: end the turn; see Forced loss below) or `end` (steps exhausted and every ask answered: stop). In text perception loci tools return no image blocks (the arms that
have no loci never see pixels either).

**Tools.**
- `step(action, record?, note?, request_id?)`: the first call takes nothing and returns observation 0; later calls
  carry the action and, in loci arms, the observation record (`docs/agents.md`) of the observation just seen (the notes
  arm: `note`, appended to notes.md as "step N: …"). The action is validated before anything is written; an observation
  is recorded at most once (a second record is refused `already_recorded`); only the last advancing `request_id`
  replays; `step()` with no arguments mid-mission re-delivers the current packet.
- `report(ask_id, answers, plan?)`: `answers` maps question id to an answer in `ANSWER_SCHEMA`; `plan` is `{"next",
  "facts": [...]}`. An invalid answer is refused with a `LociError` showing a valid example; the ask stays pending.
- loci arms: the arm's `loci_tools` (default `view`, `query`, `add`) through `mcp_server.call`.
- notes arm: `notes()` reads `notes.md`.

**Journals** (run folder, append-only JSONL, one writer each):
- `steps.jsonl` (session): `{"step","t_s","action","moved","request_id","record_ok","record_for","receipt",
  "packet_chars","status": ok|waiting|end|pause|refused|replay,"compactions"?,"error"?,"record"? (the accepted record),
  "note"? (notes arm)}`; graders read records only from here.
- `truth.jsonl` (session): `{"step","t_s", **Observation.truth}`
- `asks.jsonl` (session): `{"ask_id","step","trigger": "fixed"|"after_loss"|"end","questions","skips"}`
- `reports.jsonl` (session): `{"ask_id","step","answers","plan","valid","error"?}`
- `compactions.jsonl` (the PostCompact hook, `field_hook post`): `{"time","trigger","summary"}`; the session journals
  the times of new rows on the steps.jsonl row that read them, and asks the after-loss questions (two compactions read in
  one call make one ask).
- `hooks.jsonl` (`field_hook start`, SessionStart matcher compact): `{"time","event","chars"}`.
- `stops.jsonl` (`field_hook stop`, the Stop hook): it blocks the session from stopping until steps.jsonl holds an
  `end` row (it gives up after 5 blocks without a new step). A run is complete only with an `end` row.

**Forced loss.** A plan's `loss` is `{mode: forced|auto|off, after: [steps], compact_tokens}`, copied into each run's `run.json`
(the server reads it). The benchmark uses `forced`: the step that delivers observation Li, Li in `after`, returns status `pause`
and `PAUSE_TEXT` ("end your turn now; you will be told to continue"). Until the PostCompact hook has written a `compactions.jsonl`
row, every call returns the same pause packet and writes and moves nothing (a record or action sent with it is ignored). The
driver (`field_driver.py`: stream-json input) sends `/compact`, waits for its `compact_boundary` and the result that follows, then
sends `CONTINUE_TEXT` ("Continue the mission.") as the one user message, in every arm. The first call after the row reads it and
goes on, and the after-loss ask lands at Li + 1 in every arm, so slots pair. The scripted agent forgets at the same steps. Only a
pause row that delivered an observation counts as a step (a repeat call has no `moved`), and the Stop hook never blocks while the
last row is a pause. `auto` (`--loss auto`, about 25k tokens through `CLAUDE_CODE_AUTO_COMPACT_WINDOW=100000` and
`CLAUDE_AUTOCOMPACT_PCT_OVERRIDE`) gives arms unequal losses: a realism mode for `full`, never paired with forced runs. `off`
never compacts.

**Source.** `plan --source sim|recorded`. `sim` is the MuJoCo closed loop above. `recorded` (`field_replay.py`) replays a mission
package (MISSION-TESTS.md §3: 11 ARKit homes, 10 botyard flights) through the same session, arms, loss and grader: `act` returns
the next recorded keyframe whatever the action (validated and journaled, not executed), `seen` is empty (image only), a forced
loss falls one step before each checkpoint, and the questions are the package's own rows. `--packages DIR` or `$LOCI_PACKAGES`
(default `~/.loci/benchmarks/loci-packages/v5`); `--templates` takes package ids and `--seeds 0`. Recorded runs have been
played scripted only (plumbing, about 10 s each), never live.
A pose-free recorded package (null poses: a VSI-Bench video) has an Observation with no pose, position, rotation or camera,
a packet with no `pose`, no `loci.pose` or `loci.camera` written, and a body that says no position or heading is given; the package's declared
`losses` are merged into the forced losses, `ask_chunk` cuts an ask into chunks (a queue in the session: each `report` that answers a
chunk opens the next in its result), and a recorded row's grade slot is its question id. With no loss (`--loss off`) the rows are asked
at the end (the VSI `context` arm). The VSI tier runner is `vsi_bench` (e2e/bench/field/README.md, "The VSI tier").

**No name reaches the agent.** After `/compact` Claude Code echoes each hook's command line to the model, and the smoke showed
`--run .../fetch_return-s1/loci-rule` naming the scenario and the arm. The driver sets `LOCI_FIELD_RUN` in the session's
environment and the hook commands carry no path. loci's tool text is stripped of the place's path, and no truth, scene or run name
is in a packet, a report result or an error (`test_field_mcp`, `test_field_driver`, `test_field_dryrun`).

**Arm** (`e2e/field_arms/<name>.toml`):
```toml
name = "loci"
memory = "loci"                         # loci | notes | none
loci_tools = ["view", "query", "add", "claim"]
digest = true                           # loci arms: the digest in every packet
push_bearings = false                   # SessionStart(compact) hook adds view(kind='brief') text
system = """..."""                      # robot system prompt; {body} {mission} {steps}
mcp_instructions = """..."""            # <= 2,048 characters
step_header = """..."""                 # <= 300 characters; "" for none
compact_hook = """..."""                # SessionStart(compact) additionalContext; "" for none
compact_instructions = """..."""        # written as CLAUDE.md "Compact Instructions"; "" for none
first_prompt = """..."""                # the one user message: {mission} {body} {steps}
[store]                                 # merged into place.json (loci arms)
resolver = { identity = "loci" }
```
The fingerprint is the SHA-256 of the canonical JSON of the arm, so a changed text is a changed arm.

**Module boundaries** (one concept each, under 500 lines; MuJoCo only under `e2e/`):

| Module | Concept | Entry points others use |
| --- | --- | --- |
| `src/loci/eval/field_types.py` | the contracts above | `Observation`, `Sim`, `Scenario`, `append`, `rows`, journal names |
| `e2e/field_kinds.py` | MuJoCo-free geometry: kinds' sizes and footprints, `Thing`, `wall_box`, `radius`, near colours | imported by world, nav, scenes |
| `e2e/field_nav.py` | occupancy grid from footprints, route things and walls, A*, stride | `Planner(world_spec, t_s).path(a, b)`, `.stand(p)`, `.clamp(p)` |
| `e2e/field_perception.py` | the detector's list, looks words, identification | `observe(...) -> (seen, det, identified)` |
| `e2e/field_sim.py` | the simulator | `FieldSim(scenario, perception="text", flaws=None, drift=0.0)` implements `Sim` |
| `e2e/field_scenes.py` | the four templates | `build(template, seed, steps=None, **dials) -> Scenario`, `TEMPLATES` |
| `src/loci/eval/field_questions.py` | families → questions with truths | `instantiate(scenario, families, truth_rows, radio_shown, step)` |
| `src/loci/eval/field_arms.py` | arm TOML: load, validate, fingerprint | `load(name_or_path) -> dict`, `fingerprint(arm)` |
| `src/loci/eval/field_session.py` | the step state machine and journals | `FieldSession(sim, arm, run_dir, place=None, perception="text")`: `.step(action=None, record=None, request_id=None, note=None) -> (packet, pngs)`, `.report(ask_id, answers, plan=None) -> dict`, `.notes() -> str` |
| `src/loci/eval/field_mcp.py` | the MCP tool surface per arm | `tools(arm) -> list`, `instructions(arm) -> str`, `serve(session, arm)` (stdio) |
| `src/loci/eval/field_hook.py` | the SessionStart(compact), PostCompact and Stop hooks | `python -m loci.eval.field_hook start|post|stop` (hook JSON on stdin; exec form; the run folder is `$LOCI_FIELD_RUN`, or `--run RUN_DIR` by hand). A paid session runs it through a launcher script in its neutral folder (`field_driver.launcher`), so the command line Claude Code echoes after /compact names no loci, arm or checkout |
| `e2e/field_entry.py` | run-folder preparation and the server process | `prepare(run_dir, scenario, arm, perception)`, `python e2e/field_entry.py serve RUN_DIR` |
| `src/loci/eval/field_run.py` | plan, run (claude-code or scripted), grade; budget and auth | the CLI above |
| `src/loci/eval/field_driver.py` | the paid Claude Code session: stream-json input, forced `/compact` at pauses, hooks, run folder in `LOCI_FIELD_RUN` | `run_session(...)` |
| `src/loci/eval/field_replay.py` | the recorded source: a mission package as a `Sim` | `ReplaySim(package)`, `scenario(package)` |
| `src/loci/eval/field_bench.py` | admission, the profiles, quick's two looks, the baseline cache | `admit`, `run(profile, arms, ...)`, `report(out)` |
| `src/loci/eval/field_scripted.py` (+ `_memory`, `_loci`) | the scripted agent: an in-process MCP client of the same server; reads only what an agent is given | `run(run_dir, server_argv, arm, forget_every=None) -> dict` |
| `src/loci/eval/field_grade.py` | per-run grades from journals and the transcript | `grade(run_dir) -> dict` (writes `grades.json`) |
| `src/loci/eval/field_report.py` (+ `field_stats.py`) | pairing, intervals, the report; the t-interval, bootstrap, McNemar and quick's stop rule | `report(out, baseline) -> dict` |

**Run folder.**
```
<out>/plan.json  report.md  report.json
<out>/runs/<template>-s<seed>/<arm>/
  run.json scenario.json arm.json settings.json prompt.txt agent/ (cwd: system.txt, mcp.json) [compact/CLAUDE.md]
  truth.jsonl asks.jsonl                         # grader-only
  place/ | notes.md  steps.jsonl reports.jsonl compactions.jsonl hooks.jsonl stops.jsonl frames/
  transcript.jsonl stderr.txt grades.json
```

**CLI** (the primitive; `field_bench`, e2e/bench/field/README.md, calls it).
```sh
uv run --group e2e python -m loci.eval.field_run plan --templates scout_follow,fetch_return --seeds 1-5 \
    --arms none,loci --harness scripted|claude-code --model claude-haiku-4-5 --perception text --steps 40 \
    [--loss forced --loss-after 7,14,21 | --loss auto --compact-tokens 25000 | --loss off] [--source sim|recorded] --out OUT
uv run --group e2e python -m loci.eval.field_run run --out OUT [--allow-paid --budget-usd 20 --workers 4] [--ids ID,ID]
uv run --group e2e python -m loci.eval.field_run grade --out OUT
uv run python -m loci.eval.field_report --out OUT --baseline loci
```
Paid runs need `--allow-paid`, `--budget-usd`, and `claude auth status` (run in the session's own environment) showing
the subscription org; each run carries `--max-budget-usd` (`--run-usd`) and `--max-turns`; a launched session is never
retried. The session gets `--system-prompt-file`, `--tools ""` (MCP tools only, `alwaysLoad`), no `--json-schema`, no
`--disable-slash-commands`, the compaction knobs (`--compact-tokens N`: window 100000 and pct ceil(N/800); 0 disables
auto compaction), `MCP_TIMEOUT`, and for `none-summary` a `compact/CLAUDE.md` added with `--add-dir` while every other
CLAUDE.md, AGENTS.md and `.claude` file is excluded (verified by probe).

## 7. The texts loci serves (product changes made with this tier)

- **The brief becomes bearings:** plain words, at most about 250 tokens: the mission; the agent's last notes,
  verbatim, newest first; where the robot is and has been (distance and side to its start, path length); the things
  that matter (declared interest, then things the last notes name, then movers, then nearest), each with its distance
  and side from the robot now, its age and motion; what changed; one or two open items; the words in use; the one-call
  questions. The cursor moves into `data`.
- **One side word with degrees** in the bearings and the digest, from the one owner `loci.sides` that `measure` uses:
  "86 m left, 114° left"; "side unsure" when the 95% radius reaches the distance; no side when the bearing is unknown.
  A mover in the digest says where it was last seen.
- **The MCP instructions' first line carries the rule** (some hosts show only that line): loci is long-term memory
  that outlasts a context reset; after a summary of earlier work, or when unsure, call `view(kind='brief')` first.
- **The record's `note` is the agent's working memory:** the header asks "note: what matters here; next: your next
  step". No new record field.
- Not built until T3 shows the need: `area`, `name`, `progress` and `goal` record fields, `absent` with a range, the
  3D `between`, path legs, "where I have not looked", pins.

## 8. Profiles and the run order

`field_bench` plays four profiles on the admitted dev tasks (commands, timings and costs: e2e/bench/field/README.md).

| Profile | What it is for | Measured |
| --- | --- | --- |
| `smoke` | plumbing: scripted on every template seed 1, plus one live Haiku `fetch_return` run, 10 steps, losses after 4 and 7 | 3m13s, $0.19 live; compaction at exactly 4 and 7, both PostCompact rows, re-grounded after both, post-loss memory 0.875 |
| `scripted` | a store or code change under ideal writes, free: a filter, not uplift | not timed (admission's 120 scripted runs took 8.5 min on 4 workers) |
| `quick` | the iteration loop: 12 admitted dev tasks, Haiku 4.5, text, 24 steps, losses after 7, 14, 21, then 12 more only if undecided | calibration: 29 runs in 18 min, $10.57; a run costs $0.31-0.45 and about 6 min |
| `full` (by hand) | held-out sim seeds 11-15 at 40 steps with the baseline, the variant and `none`; plus auto compaction, Sonnet 5.5 high, image sim on 2 templates, the 21 recorded packages | not run |

The order that happened, and the order to repeat when anything in the loop changes:

1. **Free checks and the oracle gate.** Units and the free e2e suite (about 2 min each). The oracle gate is opt-in (24+ scripted
   runs, 40 steps, seeds 1-3; `LOCI_RUN_ORACLE=1 uv run --group e2e --group dev pytest e2e/test_field_dryrun.py -m oracle -q -n 0 -s`):
   the scripted loci agent, forgetting every 10 observations and re-acquiring only through loci, scores at least 0.8 on every
   `start_*`, `target_*` and `goal_*` family a template asks; the scripted `none` agent never forgets, a perfect-context control.
   A loci agent below 0.8 where `none` clears it is a loci finding, excluded from paid grading until fixed; both low is the policy
   or the question.
2. **Admission** (free, 8.5 min, 120 scripted runs): which dev tasks may be measured. 16 of 40 were admitted: `inspect_rounds`
   8, `fetch_return` 6, `scout_follow` 2, `trail_patrol` 0 (e2e/bench/field/README.md, card.md).
3. **Smoke** (scripted, then live Haiku, $0.19): it found a name leak (the arm in a hook's command line) before any money went on
   comparison; fixed with `LOCI_FIELD_RUN`.
4. **Calibration** (Haiku, `quick`, `loci-rule` against `loci-noread` and `none`, $10.57): the known order holds, and the SD of a
   paired task difference sets quick's resolution (§3). It covered `fetch_return` and `inspect_rounds` only: the `scout_follow`
   runs were skipped by a budget bug (fixed).
5. **Next:** a first live comparison of the arms the rules in §3 name (`notes`, `none-summary`) against `loci`
   at `quick`; `full` when a winner is worth confirming. Not done: a live run on a recorded package, an admitted
   `trail_patrol` (its constant answer scores about half, so the template needs more per-seed variety), `full`.

Earlier: two Haiku pilots ($2.13 in all) ran every arm end to end (FINDINGS, 1 October). The screen of six arms over 4 templates and
5 seeds at 40 steps (about $50-60) was replaced by the `quick` profile.

## Appendix A. `Scenario.world` and `Scenario.robot`: the schema shared by the simulator and the scenes

World coordinates are east-north-up metres, as in `e2e/world.py`. The simulator converts everything agent-facing and
every truth row into the POSE FRAME (origin at `robot.start`, x along `robot.heading_deg`, y to its left, z up).

```json
{"robot": {"start": [x, y], "heading_deg": 0.0, "camera_height_m": 1.0, "speed_mps": 1.0, "stride_m": 4.0,
           "drone": false, "radius_m": 0.35, "pitch_deg": -5.0},
 "world": {
   "bounds": [xmin, ymin, xmax, ymax],            // the planner's area; the robot never leaves it
   "ground": "grass" | "tarmac" | "floor",        // passed to World(ground=...)
   "things": [                                     // static or moved-at-times things (world.Thing)
     {"name": "crate-red", "kind": "crate", "at": [x, y], "yaw_deg": 0.0, "colour": "red",
      "moves": {"120.0": [x, y] | null}}           // optional: at mission time t_s the thing jumps there, or is removed (null)
   ],
   "routes": [                                     // movers on timed waypoints (time_scenarios.Route semantics)
     {"thing": {"name": "target", "kind": "person", "at": [x, y], "colour": "red/black/white"},
      "waypoints": [[t_s, x, y], ...], "before": "first" | "absent", "after": "last" | "absent"}
   ],
   "walls": [                                      // occluding, blocking wall pieces (indoor rooms, fences)
     {"from": [x, y], "to": [x, y], "height_m": 2.5, "thick_m": 0.15}
   ],
   "trail": [[x, y], ...], "rooms": [[xmin, ymin, xmax, ymax], ...]   // grader-only; never given to an agent
 }}
```

T3's kinds (in `e2e/field_kinds.py`, re-exported by `e2e/world.py`):
- `person` (detector label "person"): legs, torso, head, optional cap. `colour` is `"top/trousers/cap"`, e.g.
  `"red/black/white"`; an empty cap part (`"red/black/"`) means no cap.
- `building` (label "building"): a large box, 6–10 m footprint, 6 m tall (an occluder and obstacle).
- `log` (label "log"): a fallen tree across a trail: a long horizontal cylinder.
- `crate` (label "crate"): a 0.6 m box in `colour`.
- `fence` (label "fence"): a 4 m panel, 1.2 m tall.
A `wall` piece is built from `walls` entries, not a kind; walls have no detector label (they are not "things"), but
they occlude and block.

Agent-facing `looks` words (from kind and colour, by the detection's horizontal range):
- person: under 8 m "red top, black trousers, white cap" (or "no cap"); 8–20 m "red top"; over 20 m "" (kind only).
- other kinds: under 20 m "red crate" style colour + kind; over 20 m "".
- 5% of detections beyond 8 m get a wrong colour word, drawn from the near colours (seeded), so words are fallible.

Truth `things` in each observation lists every thing and mover by `name` with its pose-frame centre `[x, y, z]`, or
`null` when removed or absent from its route at that time.
