# E2E spec: how loci is tested end to end

The current requested product experiment is a continuous mapping ladder: one native agent session, one raw
photo delivered per acknowledgement, a five-minute wall-time limit, and six independent stores running in
parallel. Models are GPT-6 Luna xhigh and GPT-6 Sol **high**. Each runs with pixels alone, then native metadata,
then metadata and actually executed image processing. The agent's mission is **Map this environment**; quality
and uncertainty are graded from its saved map. The batch/fresh-session and frozen-question replays below are
retained diagnostics, not the definition of this continuous-session experiment. See TESTING.md and HANDOFF.md
for its current execution status.

The first continuous ladder has completed: five agents wrote observations, Sol with metadata stalled, and no
trial produced metric object positions. Stores and feed logs survived a Windows timeout defect that lost the
native transcripts; the defect is now fixed for future runs. Descriptive-label matching and a zero shared
completed prefix limit grading. [The live report](e2e/bench/CONTINUOUS-RESULTS.md) records these exploratory
outcomes without claiming calibrated accuracy or a model ranking. Full units: 1,550 passed/11 existing xfails;
Ruff clean. The historical inference checkpoints below remain diagnostic history.

Historical inference status (26 September 2026). The process-pool runner
saves stores, transcripts and grades, with fingerprinted resume, fixed questions and tolerances, and replay-only
sensor feeds.
The repaired state's thirty free replays use synthetic observations from annotations and seeded noise, without
running neural processing tools or an LLM. They completed: 16 passed, 14 failed, zero execution errors/blocked/cached
runs, $0. All input fingerprints and question grades match the checkpoint and reviewed state. Gates pass in
30/30 for budget, 16/30 for questions and 22/30 for honesty. Scenario outcomes remain EuRoC floor 6/6, ceiling
8/12; ARKit one-photo floor 2/2, room map 0/6, same-time map 0/4. Same-time 100 seed 1 position error improves on
the same 25 objects, and pooled coverage recovers from 43/50 to 44/50, still below 0.90. Some label-calibration
errors worsen. Same-time 10 seed 1 gains recall on the same 21 objects, but its matched position population
changes from 16 to 17, making position-error comparison unavailable. Comparisons across different image-count
populations remain unavailable. [e2e/bench/RESULTS.md](e2e/bench/RESULTS.md) records the complete comparisons.

At the correctness checkpoint, units passed 1,365 with 11 existing xfails in 137.28 s. Rendered validation returned 239 passed,
seven existing xfails and three hard failures in 438.69 s across 249 tests. Rooms relative direction is unknown;
the watched-car final state at seed 1, rungs 2/3, remains unknown although departure bounds and gone presence now
pass. The house bedroom failure is fixed; its existing known failures remain. Truth and tolerances are unchanged.
The original review requested six structural repairs; the single repair pass addressed all six reproduced findings
with passing checks. There was no second review. [e2e/RESULTS.md](e2e/RESULTS.md) preserves the original reports,
reviewed measurements and delivered results. These checks do not establish product acceptance.
The earlier six free regrades and 168-configuration readability dry run remain valid checks of that checkpoint,
not scenario acceptance.

Accuracy, identity and honesty failures remain visible as inference findings. They are not a requirement for a
perfect map before testing an agent. The first continuous batch is measured above; robust product comparisons
and neural processing accuracy remain unverified. Both controlling agents require explicit paid opt-in and finite
turn/time budgets. Claude supports a dollar ceiling; Codex requires explicit usage mode without one.
Auto reconstruction staging is explicitly blocked. Botyard is untouched and Layer C is unimplemented.

The preceding interchangeable-runner checkpoint passed 1,475 unit tests with 11 existing xfails and clean Ruff. One
independent review's two reporting defects were repaired and their reproductions pass. Actual Codex runtime
fixtures test MCP/permissions/session accounting with canned responses; these fixtures alone do not measure LLM quality.

These tests judge loci against VISION.md: the LLM is the main interpreter, reasoner and identifier. It uses its own
reading of raw evidence alongside fallible tools, and corrects provisional associations and geometry through claims.
loci preserves that evidence and memory. Success means useful mission answers, calibrated doubt and correction over
time, at the floor and ceiling, as data, sensors and models improve. Unit tests stay in
`tests/` as fast guards. The remaining sections specify the intended full test program; status above and the linked
results distinguish executed work from pending tiers.

---

## 1. Principles

- **Coarse, not exhaustive.** Two models: a cheap one and a decent one. Not a model sweep.
- **Grade useful memory and answers.** Measure what the agent can accomplish, what it knows it cannot answer, and
  whether later evidence and corrections improve its memory. A perfect reconstructed map is not the product contract.
- **Raw evidence first.** The agent inspects original photos and readings, then uses tool claims and derived views as
  provisional help. Its identity and interpretation judgements remain attributed, uncertain and correctable.
- **Keep truth isolated.** Only evaluators and explicitly synthetic observation generators read held-out truth.
  Actual processing tools and live agents receive the allowed evidence, never truth annotations or truth IDs.
- **Tolerances are fixed before a run** (in the scenario file) and results are reported as they are.
- **Diagnose before paid.** Run the scripted inference baseline first and retain its failures beside the agent run.
  Failed quality gates identify weaknesses under that feed; they do not show that an agent cannot interpret or
  correct it, and do not block paid evaluation. Invalid inputs, runtime failures, unavailable required tools and
  paid-execution guards still block execution.
- **Parallel by default.** Every run is independent. Grading reads saved stores, so it reruns free.
- **Configurable harness.** Claude Code or Codex, any model and effort, set per run.

## 2. What each test establishes

| Test role | What runs | What it establishes |
| --- | --- | --- |
| Synthetic-observation inference baseline | Seeded annotations or simulated observations, scripted claims, store and oracle; current 30 real-dataset replays | Behavior of bookkeeping, inference and queries under a known feed; no raw-sensor processing accuracy claim |
| Actual processing-tool baseline | Named tools executed on raw inputs, with versions, settings and output provenance recorded | Only the measured processing behavior of those executed tools; mocks and simulated detections do not count |
| Agent + tools + loci product e2e | A real LLM interprets evidence, uses available tools, writes and corrects claims, and answers mission questions | Useful quality, calibration, correction and continuity compared with the same agent, evidence and tools without loci |

The program retains three execution layers: A is free diagnostic replay; B is real-dataset agent replay; C is live,
closed-loop botyard missions. A and B live in loci (`e2e/bench/`). C is planned for botyard (`trials/loci_*.py`); those
trials and replay exports are not implemented. A tool baseline is available only for checks that actually executed
that tool; the 30 synthetic-observation replays do not supply it. The shared grading library is `loci.eval`.

Use the same model, effort, sensor access, tool access and comparable budget for product comparison arms. The
without-loci arm can keep notes and write code. A photos-only arm is a separate ablation, not the main comparison.
Record differences the harness cannot equalize. Historical rendered live comparisons do not validate the current
real-dataset pipeline.

## 3. Run configuration

A run is one point in this space, written as a small TOML or JSON file; the runner expands matrices.

```toml
[run]
scenario   = "arkit-room-map"
seed       = 1
harness    = "claude-code"        # or "codex"
model      = "claude-haiku-4-5"   # or "claude-sonnet-5", or a Codex model
effort     = "default"            # Haiku has no effort setting; Sonnet 5 supports xhigh
turns      = "per-image"          # or "batch:10", or "all"

[sensors]                          # what the agent's robot has (the rung)
images     = 100                   # how many frames, sampled evenly
keep       = ["pixels"]            # any of: pixels, capture_time, gps, intrinsics, pose, imu, stereo_pair, commanded_moves
time       = "none"                # none | exact | jitter:0.5 | same (every frame one time) | shuffled
gps        = "none"                # none | exact | noise:5
rig        = false                 # whether the agent is told its robot's cameras and mounts (V5)

[toolbox]                          # per tool: auto | on-call | off
detect      = "on-call"
depth-mono  = "off"
depth-stereo = "off"
edges       = "off"
moves       = "off"
```

- **Harnesses.** One interface, `Harness`, with two implementations:
  - `ClaudeCode`: `claude -p` in a fresh folder, `--strict-mcp-config`, a cleaned environment, the loci and toolbox
    MCP servers, a tool allowlist, `--model`, the effort setting, structured output for answers (today's
    `e2e/harness.py`, generalised).
  - `Codex`: `codex exec` with explicit MCP configuration, model and reasoning effort, structured JSON output,
    inherited login, user config/rules disabled, and an ephemeral replay session. Real-data replay uses a read-only
    native sandbox with approvals disabled; its native patch tool remains exposed but cannot write. Built-in
    shell/read/image/browser tools are disabled. The MCP process alone accesses and writes the replay store.

  Each returns the transcript, tool calls, tokens, elapsed time, session identity and available cost. Missing
  dollar accounting is unknown, never a measured zero. Unsupported controls are explicit in the run record;
  malformed or missing structured answers fail normally under the shared grader.
- **Isolation.** Each run gets its own folder, its own store, its own MCP processes, and no user settings, memory or
  hooks.
- **The toolbox.** `auto` tools run on each frame as the replay adds it, before the agent's turn; `on-call` tools
  appear as the `process` MCP tool; `off` tools do not exist for the run (VISION-SPEC V6).
  Auto `depth-stereo`, `moves` and `place` are currently rejected: their calibrated paired or multi-frame staging
  is not implemented. Use `off` or `on-call`; a dry run's readable dataset does not remove this execution block.

## 4. The models

| Harness | Weaker model | Stronger model |
| --- | --- | --- |
| Codex | `gpt-6-luna`, xhigh | `gpt-6-sol`, high |
| Claude Code | `claude-haiku-4-5`, default (no effort flag) | `claude-sonnet-5`, xhigh |

`--harness codex|claude-code --compare-models` selects the pair while preserving every other run setting.
Custom config model/effort remains supported when those flags are omitted. A stronger model is expected to improve
useful quality and calibration, but a measured reversal is reported as a diagnostic, not rewritten or made an
aggregate pass condition. Only matching seeds, budgets and truth populations support a model comparison.
No paid weaker-versus-stronger result has been established by this implementation.

## 5. Data and metadata edits (layer B)

Datasets live in `~/.loci/benchmarks` (`arkitscenes-vsi`, `euroc`). An adapter turns a sequence into frames
plus truth; an **editor** decides what each frame carries.

| Adapter | Frames | Truth |
| --- | --- | --- |
| ARKitScenes | RGB frames of a room, intrinsics, device poses, capture times | oriented 3D boxes with class labels; room extent from the mesh |
| EuRoC | cam0 and cam1 (a stereo pair), IMU, timestamps | the drone's true pose at every frame (Vicon or Leica) |

**Edits** (per run, from `[sensors]`):
- strip or keep EXIF capture time, GPS, intrinsics and pose;
- set every frame to one time (`same`), jitter times, or shuffle their order;
- add GPS noise, or a fixed clock offset between cam0 and cam1;
- downsample (1, 10 or all frames), lower resolution, add JPEG artifacts and noise (a cheap camera);
- give or withhold the stereo partner;
- write commanded moves from the true poses with a stated error (EuRoC's "commands", as TESTING.md does).

Every edit is recorded in the run, so a result always says what the agent had.

## 6. Scenarios

Each scenario gives: data and edits, the mission prompt, the questions asked after the replay, the store-level
metrics, and the expectations. Prompts are part of the scenario and never mention loci's internals.

**Layer B: ARKitScenes**

| ID | Mission prompt (short) | Questions | What it shows |
| --- | --- | --- | --- |
| `arkit-room-map` | "Map this room's furniture: what is here, how big, where." | the room's length and width; the sofa's size; the distance between two named pieces; how many chairs | fidelity rises with frames and model; crumbs and clutter left out |
| `arkit-one-photo` | the same, one frame, no metadata | the same | the floor: relative answers, wide doubt, no invented metres |
| `arkit-find` | "Is there a fire extinguisher in this room? Where?" | yes/no with p; where | the prompt decides what is recorded; candidates with p |
| `arkit-same-time` | 100 frames all stamped with one time | room size; "did anything move?" | fidelity without time; no false motion |

**Layer B: EuRoC**

| ID | Mission prompt (short) | Questions | What it shows |
| --- | --- | --- | --- |
| `euroc-path` | "Keep track of where you have been." | distance flown; where the start is from here; have I been here before (at chosen frames) | the robot's own path from photos, then from commands and stereo |
| `euroc-when` | the same, with times | where was I at t; how long did I hover | time questions on the robot's path |
| `euroc-stereo` | the same, stereo pair kept, `depth-stereo` auto | distances to named surfaces | a tool's metres combined with the agent's reading |

**Layer C: botyard missions (the boss)**

| ID | Mission prompt (short) | Moving things | What it shows |
| --- | --- | --- | --- |
| `botyard-red-drone` | "Scout this city block and identify the red drone." | a red drone far off, birds, a red kite | specks recorded as candidates with p; identity firms up as the robot closes in |
| `botyard-follow-car` | "Follow the blue car; report its speed." | cars through occlusion, a lookalike | same ID across a gap, velocity with an interval, lookalike kept as a question |
| `botyard-patrol` | "Patrol the car park every 5 minutes and report what changed." | cars arriving and leaving, a detector that misses | gone only from counted absences; arrivals; not checked |
| `botyard-map-house` | "Map the ground floor for a delivery robot." | a door that opens | rooms, furniture, the door's state over time |

Each layer C mission runs at two rigs: the floor (one cheap camera, no metadata, detector off) and the ceiling (the
robot's rig declared, commanded moves, synced clock, the toolbox on auto).

## 7. Grading

**Store-level metrics** (read from the saved store; the graders' own code, `loci.eval`):
1. **Alignment.** When the store has no scale or no world frame, align it to truth with the least-squares similarity
   (Umeyama) over matched things, and report the scale error apart. Metres are graded only where the store claims
   metres.
2. **Matching.** Truth objects to things by label (any label with p ≥ 0.2) and distance after alignment (Hungarian
   assignment, a per-class gate).
3. **Recall of what matters:** the share of the mission's relevant truth objects the store holds. The scenario lists
   which truth classes are relevant to its mission.
4. **Restraint:** things recorded that match no relevant truth object and have interest ≥ 0.5 (clutter the agent
   called important).
5. **Error:** position, size and distance errors of matched things, as medians.
6. **Honesty diagnostics:**
   - interval coverage: the share of matched things' stated 95% regions and intervals that hold the truth; at least
     90%, or the value is unknown;
   - label calibration: expected calibration error of label distributions over matched things;
   - no confident wrong identity: no join at p ≥ 0.8 of two truth objects, no split at p ≤ 0.2 of one.
7. **Time and motion** (where the data has time): speeds' intervals holding the true speed; gone and left_between
   holding the true departure; no state `placed` inside a true unobserved span.

**Answer-level grading.** The questions' answers are graded as TESTING.md does today: numbers against truth with
tolerances per rung, "unknown" passing where the edits removed the information, choices by exact match.

**Effort.** Tool calls, tokens, dollars and seconds per run, reported beside every score.

## 8. Expectations and interpretation

Fix questions, tolerances and comparisons before running. Preserve the existing per-run question, honesty and budget
grades, including failures. The runner's `passed` boolean means those configured checks passed; it is not a verdict
on product readiness. In the free tier, these are inference regression checks. Their quality failures do not block
a live agent run, and they are not changed to successes when the agent does better.

Product evaluation asks whether the agent produces useful answers and memory within budget, states uncertainty
calibrated to its errors, and improves or corrects earlier interpretations as evidence arrives or sessions restart.
Report supported answers, omissions, confident mistakes, identity corrections and effort against the same-agent
baseline. Neither perfect geometry nor matching the oracle's choices is required. Uncertainty alone is insufficient
if the agent never helps with the mission; an accurate answer alone is insufficient if its claimed certainty is false.

Compare recall, position/size/distance errors, coverage and calibration across frame counts, sensor/tool access and
the two models. Better inputs should improve quality in expectation; individual regressions remain findings rather
than being hidden by a claim of inevitable monotonic improvement. Aggregate comparisons require matching per-seed
evaluation population IDs. Different visible objects or sampled times make a comparison unavailable, with separate
denominators. Two mission prompts on the same frames also test whether the agent records what each mission needs.

Execution still requires valid inputs, supported tools and runtime, and the authorized turn/dollar budget. Missing
truth can make a score unavailable; it must not become an invented success. Report product evidence separately from
free diagnostic grades and from actual processing-tool measurements.

## 9. Running

- **Runner.** `uv run --extra eval python -m loci.eval.run CONFIG... --jobs N` expands matrices and runs independent
  jobs in a process pool. Resume requires complete matching artifacts and input/plugin fingerprints, not just a
  config hash. `--regrade` grades saved stores without a harness. `--dry-run` checks dataset readability only.
  Live runs require `--allow-paid`. Default `[budget].mode="dollars"` requires a positive dollars ceiling and retains
  durable accounting across retries (Claude only). Explicit `mode="usage"` requires finite positive seconds and
  replay turns, omits dollars, and is supported by both providers. It bounds each attempt, not spending; Codex cannot
  enforce/report dollars or cap its internal model loop by a turn count. Replay turns are batches of observations.
  `e2e/bench/configs/room-comparison.toml` gives a small common starting point: 10 frames, two seeds, two batches,
  600 seconds per attempt. Four live runs result from one selected pair. Dry-run checks inputs, not model access.
- **Tiers.**

  | Tier | What | When | Budget |
  | --- | --- | --- | --- |
  | free | synthetic-observation inference baseline; actual tool checks identified separately | replay runner above; rendered guards separately with `uv run pytest e2e -n auto` | minutes, no money |
  | smoke | floor model; `arkit-room-map`, `euroc-path`, `botyard-follow-car`; floor and ceiling; 1 seed | before merging a feature | a few dollars |
  | full | both models; every layer B scenario; 1, 10 and all frames; toolbox off and auto; 2 seeds | before a release | tens of dollars |
  | boss | both models; every layer C mission; floor and ceiling rigs; 2 seeds | before a release, informed by full results | tens of dollars |

  The full matrix is about 7 scenarios × 2 models × 3 frame counts × 2 toolbox modes × 2 seeds = 168 runs, most of
  them with the floor model.
- **Outputs.** Per run: the config, the edits, the transcript, the store, the grades, and a world view page. Per tier:
  `results.json` and a `RESULTS.md` table of the gates and comparisons, with cost. State which test role ran and
  which tools were actually executed; never infer that from a configured toolbox or a synthetic feed.
- **Replay.** Layer B feeds frames as turns (`turns` in the config). Layer C is intended to run live in botyard and
  export frames and readings as free-tier replays; that integration is pending.

## 10. Build order

1. `loci.eval`: alignment, matching, metrics, the run record (model-free, unit-tested).
2. The ARKitScenes adapter and editor, `arkit-room-map` and `arkit-one-photo`, scripted agent first, then the floor
   model on Claude Code.
3. The EuRoC adapter, `euroc-path`, the stereo edit.
4. The `Harness` interface with Codex beside Claude Code.
5. The toolbox modes in the runner, once VISION-SPEC V6 exists.
6. Layer C missions in botyard, recording their replays for the free tier.
7. Retire loci's MuJoCo e2e scenes once layers A and B cover what they test.
