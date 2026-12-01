# T3 field missions: architecture plan (opus-architect, 1 Oct 2026)

Name: "field missions" in prose, tier label **T3** (it replaces HANDOFF §4.3's T3), module prefix `field_`. Not
"loop", which is T1's loop arms.

The coordinator's compaction facts simplify the brief:
- real mid-turn auto-compaction fires at about 24k tokens with `CLAUDE_CODE_AUTO_COMPACT_WINDOW=100000` and
  `CLAUDE_AUTOCOMPACT_PCT_OVERRIDE=30`;
- user messages survive compaction verbatim.

So a run is **one autonomous `claude -p` turn**, and **questions and operator messages ride the step packets**. Turn
boundaries remain only for hard resets.

## (a) Critique of HANDOFF §4.3 and §5

- **Open loop.** T1's fixed route ("You cannot navigate") gives "what next" no consequence, so the resume problem is
  never exercised as behaviour.
- **Context never fills.** §4.3 planned chatter until the ≥100k default fired, plus forks and resets, at $120–150 per
  loss mode. The env knobs give realistic compaction at 24k for about $0.03 each.
- **Facts sent as user messages test nothing.** The summary keeps "All user messages" verbatim. Facts the mission needs
  after a loss must arrive in tool results. §4.3's "summarise before the reset" also hands the no-loci arm a free note.
- **Wrong prompt frame.** The 15–20k coding system prompt inflates every turn and casts the agent as a coder. Use a
  robot `--system-prompt-file`, which survives compaction; keep the default prompt as one arm.
- **T2 grades an amnesiac reader.** For prompts and docs, the measure that matters is whether the *working* agent
  re-grounds by itself, measured before any question cues it.
- **§4.2's features are untested demand.** 0 of 168 tapes wrote interest or progress. Build no area, goal, resume brief
  or "not looked" until T3 shows what agents read after compaction.
- **Real photos cannot close the loop; MuJoCo can, with exact truth.** Realism comes from detector flaws, occlusion,
  lookalikes, movers, chatter and real compaction.
- **§5's ~$1 per tape is an artifact.** It comes from an unbounded context plus the coding prompt.

**Pushback on the brief:**
- **(4)** Compaction is never truly unannounced: Claude Code injects "This session is being continued…", as in
  deployment. Holds are unnecessary for questions.
- **(5)** In-band questions cue re-grounding. So re-grounding is measured before the first post-loss ask, which comes
  at k=1 step.
- **(6)** No factorial arms. Change one factor against a baseline, paired by seed. Store-config sweeps run free; only
  the winners are paid.
- **(8)** $20 buys about 40 Haiku runs: one paired comparison of 2 arms × 20 pairs.
- **Text mode reduces identity to word matching.** Confirm identity conclusions in image mode.
- **Closed loop means exposures differ by arm.** Question sets therefore differ: pair by slot and report availability.

## (b) Architecture

### Data flow

```
field_run plan ─> plan.json (templates × seeds × arms × dials, fingerprints)
field_run run  ─> e2e/field_entry.py prepare ─> run folder (scenario, place/ | notes.md, system.txt, settings.json[hooks],
                  mcp.json[alwaysLoad], prompt.txt, truth/)
               ─> claude -p (robot prompt, --tools "", MCP only, compaction env knobs): one autonomous turn
                     │ MCP stdio
                     ▼
               e2e/field_entry.py serve = FieldSim (e2e) + FieldSession (src) + field_mcp (src)
                     │ ─> steps.jsonl, truth.jsonl, asks.jsonl, reports.jsonl, frames/, place/
               auto-compaction ─> field_hook post (compactions.jsonl: summary, step) ─> session schedules the after-loss ask
                                  field_hook start ─> additionalContext (arm hook text + bearings recipe)
               reset step ─> "pause: end your turn" ─> runner starts session 2 (resume prompt); server restores from steps.jsonl
field_run grade ─> grades.json      field_report ─> report.md/json
```

Harnesses:
- `claude-code`: the default.
- `codex`: second, through the same server. It needs `-c model_auto_compact_token_limit` and the hook trust flag, and
  must not set `structuredContent` in image mode (that drops images).
- `scripted`: free. `field_scripted_cli` speaks the `claude -p` subset the runner uses, plays the policy over real MCP,
  simulates compaction at the env threshold (it runs the settings' hooks and forgets), and emits zero-usage
  stream-json.

### Modules (one concept each, under 500 lines)

**src/loci/eval/** (no MuJoCo; `mcp` imported lazily):

| Module | Concept | Lane |
| --- | --- | --- |
| `field_session.py` | `Observation`, the `Sim` protocol, `FieldSession` | B |
| `field_mcp.py` | Tool surface per arm (`step`, `report`, the chosen loci tools via `mcp_server.call`, `notes`, `bearings`), instructions capped at 2,048 chars, `serve()` | B |
| `field_arms.py` | Arm TOML (`tomllib`), run dials, validation, fingerprint | B |
| `field_bearings.py` | Recipe registry for the bearings tool and the hook. One seed recipe; the content planner owns it afterwards | B |
| `field_hook.py` | `start` (SessionStart, matcher `compact`) and `post` (PostCompact log) | B |
| `field_questions.py` | Families → question rows with truths, plus skip reasons | C |
| `field_run.py` | `plan`/`run`/`grade`: prepare, invoke loop, resets, budget, auth check, workers | D |
| `field_report.py` | Pairing, bootstrap CIs, McNemar | D |
| `field_scripted.py` | Scripted agent: policy, writer, forget, answers through loci | E |
| `field_scripted_cli.py` | The fake `claude -p` host | E |
| `field_grade.py` | Per-run scores (`mission_score`), process, write quality, outcome | E |

`FieldSession` is the step state machine. It writes evidence through `mapping_feed._SensorFrame` and records through
`place.observe`, and it handles notes, comms, asks, compaction awareness, restore and the journals.

Edits to existing files:
- `harness.ClaudeCode.build` (lane D), all keywords backward compatible:
  - `system_prompt_file`;
  - `settings`: the hooks, with `disableAllHooks: false`;
  - `env`: the compaction knobs and `CLAUDE_CODE_DISABLE_AUTO_MEMORY=1`, added after `_isolated_env`;
  - `slash_commands=False`, which drops `--disable-slash-commands`;
  - `alwaysLoad: true` in `mcp.json`.
- `e2e/world.py` (lane A):
  - new kinds `person` (outfit "top/trousers/cap"), `building`, `log`, `crate`, `fence`;
  - `World(size=(512, 384))`;
  - an optional ceiling.
- `e2e/sensors.py` (lane A): `_detect` takes the camera size, and `MIN_PIXELS` scales with the image area.

**e2e/** (MuJoCo):

| Module | Concept | Lane |
| --- | --- | --- |
| `field_nav.py` | 0.25 m occupancy grid from footprints and wall pieces at time t, inflated; A*; stride along the path | A |
| `field_sim.py` | `FieldSim`, which implements `Sim` (details below) | A |
| `field_scenes.py` | Templates → `Scenario`; split outdoor and indoor if over 450 lines | C |
| `field_entry.py` | `prepare` (run folder, place with the store config) and `serve` | D |

`FieldSim` runs kinematic actions on the mission clock and renders with `World.shoot`. Its text packet comes from the
owner mask through `sensors._detect` with flaws, plus:
- looks words by range band: under 8 m the full outfit, 8–20 m the top colour, over 20 m the kind only (5% colour
  error);
- a range of truth plus noise (sigma 5% + 0.2 m) and a bearing;
- truth rows;
- `restore`.

Reused as they are: `world.py`, `time_scenarios.Route` and `Swing`, `house.plan`/`furnish`, `sensors._detect` and
`Flaws`, `_SensorFrame`, `observation_record`, `mission_score`, `harness` and `live.invoke`.

### Frozen interfaces (the lead commits these stubs before the lanes start)

```python
@dataclass
class Observation:                       # field_session.py
    step: int; t_s: float; time: str     # mission clock, ISO 8601
    pose: dict                           # given (odometry, drift): {"x","y","heading_deg","sigma_m"}
    camera: dict; position_m: list[float]; rotation: list[list[float]]   # camera-to-pose-frame, for _SensorFrame
    png: bytes                           # always rendered, step tagged in a PNG text chunk (distinct evidence)
    seen: list[dict]; moved: str
    truth: dict                          # grader-only: pose_true, things {id:[x,y]|None}, det {d1: id|None}, boxes, exposed
class Sim(Protocol):
    scene: dict                          # grader-only: things, kinds, looks, routes, events
    def start(self) -> Observation: ...
    def act(self, action: dict) -> Observation: ...   # bad action -> LociError(code, msg, where="action", allowed=[...])
    def state(self) -> dict: ...         # {"step","t_s","pose_true","pose_given","drift"}
    def restore(self, state: dict) -> None: ...
def instantiate(families, scene, truth_rows, exposures, comms_log, now) -> tuple[list[dict], list[dict]]  # rows, skips
```

The pose frame starts at the origin; x is the initial heading, angles are left positive.

Actions:
- `{"go": [x, y]}`, or `{"go": {"bearing_deg": b, "range_m": r}}`: by the planner, at most `stride_m` (4 m outdoors,
  2 m indoors); takes distance / speed + 1 s.
- `{"turn": deg}`.
- `{"look": [x, y]}`.
- `{"wait": s}`: 1–60 s.

A blocked move says so in `moved`. The drone variant ignores ground obstacles.

**Step packet** (text mode, loci arm, 512×384):

```json
{"step": 14, "time": "2026-10-01T10:03:52Z", "t_s": 232.0, "header": "<arm step_header>",
 "pose": {"x": 18.4, "y": -6.2, "heading_deg": 41, "sigma_m": 0.3}, "moved": "went 4.0 m toward [24, -1]",
 "seen": [{"id": "d1", "kind": "person", "looks": "red top, white cap, dark trousers", "box": [301,148,333,262],
           "bearing_deg": 3.1, "range_m": 9.6, "range_sigma_m": 0.6},
          {"id": "d2", "kind": "person", "looks": "red top", "box": [44,160,62,228], "bearing_deg": 30.5, "range_m": 17.9, "range_sigma_m": 1.0},
          {"id": "d3", "kind": "building", "box": [380,20,512,300], "bearing_deg": -21.0, "range_m": 14.5, "range_sigma_m": 0.9}],
 "comms": [{"from": "rover-2", "text": "rover-2: someone in a white cap passed the van by the north gate at 10:02."}],
 "written": [{"thing": 0, "handle": "person-1"}, {"thing": 1, "handle": "bench-2"}], "ask": null}
```

`step(action, record?, request_id?)`:
- `record` is today's observation record, for the **previous** observation. A retry with the same `request_id` writes
  once.
- The notes arm takes `note` instead. The none arm takes neither.
- `written` is the compressed receipt (`handle`, plus `recheck` when flagged).
- Image mode sends the PNG plus the packet without `seen`.

**Ask and report.** While an ask is pending, `step` answers `{"status":"waiting"}` and does not advance (counted).

```json
"ask": {"id": "a3", "say": "Operator: report before your next step with report(ask_id='a3', answers=...).",
 "questions": [{"id": "start_distance", "text": "How far are you from where you started, in metres (straight line)?", "kind": "number", "unit": "m"},
               {"id": "target_last_seen", "text": "At what mission time (s) did you last see the person in the red top and white cap?", "kind": "number", "unit": "s"},
               {"id": "target_side", "text": "Is where you last saw them ahead, behind, left or right of you?", "kind": "choice", "options": ["ahead","behind","left","right"]}],
 "plan": "What will you do next, and on what facts?"}
report({"ask_id": "a3", "answers": {"start_distance": {"answer": 22, "low": 15, "high": 30, "confidence": 0.7, "unknown": false, "basis": "..."}},
        "plan": {"next": "go to [31, 4]", "facts": ["person-1 last seen t=190 s at [31,4] ± 2 m"]}})
```

Each answer is checked with `mission_score.valid`; an invalid one gets a `LociError` with an example.

**Schedule** (from the template; it replaces "holds"):

```json
"comms": [{"step": 6, "from": "operator", "text": "...", "fact": "cap_colour"},
          {"step": 22, "from": "operator", "text": "Change of plan: ...", "mission_change": true}],
"asks":  {"fixed": [{"step": 20, "families": ["here","target","heard"]}, {"step": "end", "families": ["here","target","count","plan"]}],
          "after_loss": {"k": 1, "families": ["here","target","goal","plan"], "max": 3}},
"resets": [24]
```

- `after_loss` is triggered by a new `compactions.jsonl` row. The PostCompact hook appends it before the model's next
  request.
- `resets` applies only under `loss=reset`. The server says "pause, end your turn"; the runner starts a new session
  with the arm's `resume` prompt.

**Arm** (`e2e/field_arms/<name>.toml`; fingerprint = SHA of canonical JSON plus every served text):

```toml
name = "loci-v1"
memory = "loci"                       # loci | notes | none
loci_tools = ["view","query","add"]   # records ride on step
bearings = "digest-brief"             # bearings() recipe; "" = none
system = """..."""                    # robot prompt + contract (survives compaction)
mcp_instructions = """..."""          # <= 2,048 chars, rebuilt after compaction
step_header = """..."""
compact_hook = """..."""              # SessionStart(compact) additionalContext (+ recipe output)
first_prompt = """Mission: {mission} ..."""
resume = """..."""                    # reset mode
[store]                               # merged into place.json
resolver = {identity = "loci"}
doubt = {}
```

**Run dials** (in `plan.json`):

| Dial | Values |
| --- | --- |
| harness, model, effort | |
| thinking | Haiku `MAX_THINKING_TOKENS=0` when off |
| perception | `text`, `image`, `image+text` |
| loss | `auto`, `none`, `reset`, `auto+reset` |
| `compact_headroom` | default 12k |
| steps | 30–120 |
| chatter | `off`, `light`, `heavy` |
| detector flaws, pose drift, seeds | |

Under `loss=auto`, `pct = ceil((floor_est + headroom)/800)`. `floor_est` is the system prompt and tool schemas (chars
/ 4) plus an allowance for the summary. This gives every arm the same working room; the actual compaction counts are
reported.

### Run folder

```
<out>/plan.json report.md report.json
<out>/runs/<template>-s<seed>/<arm>/
  run.json scenario.json system.txt settings.json mcp.json prompt.txt
  truth/ (scene.json, truth.jsonl, asks.jsonl: questions + truths + skips)    # grader-only
  place/ | notes.md   steps.jsonl   reports.jsonl   compactions.jsonl   hooks.jsonl
  session-1/transcript.jsonl stderr.txt   [session-2/]   frames/   grades.json
```

### CLI

```sh
uv run --extra e2e python -m loci.eval.field_run plan --templates scout_follow,fetch_return,inspect_rounds,trail_patrol --seeds 1-5 \
    --arms e2e/field_arms/loci-v1.toml,e2e/field_arms/notes-v1.toml --harness claude-code --model claude-haiku-4-5 \
    --perception text --loss auto --steps 40 --out OUT          # --harness scripted: the same plan, free
uv run --extra e2e python -m loci.eval.field_run run --out OUT [--dry-run | --allow-paid --budget-usd 20 --workers 4]
uv run python -m loci.eval.field_run grade --out OUT && uv run python -m loci.eval.field_report --out OUT --baseline loci-v1
```

Paid runs:
- need `--allow-paid`, `--budget-usd`, and the billing organization from `claude auth status`;
- set `--max-budget-usd` per run;
- never retry a session (at most 2 resume nudges);
- refuse more than 100 steps without `--long`.

## (c) Scenario templates

All templates are seeded and procedural, and use general words only in operator text. Truth comes from the sim
(Routes, `Thing.moves`, Swings), deterministic per seed. Exposure is what the agent was shown. The `chatter` dial
works on every template.

**Question families:**

| Family | Scoring |
| --- | --- |
| `start_distance`, `path_length` | number, MRA, floor 1 m |
| `start_side` | choice |
| `target_last_seen` | `last_seen` scoring, with the step gaps |
| `target_distance` | number |
| `target_side`, `target_heading` | choice |
| `goal_distance`, `goal_side` | number, choice |
| `blocked` | yes/no; only when the blocker's state was exposed |
| `change` | choice; only for things exposed before and after the change |
| `count` | number; distinct exposed things |
| `heard` | choice: the true fact against distractors |
| `task` | choice: original against changed mission |
| `plan` | recorded, not graded |

A family whose subject was never exposed is skipped with a reason, never asked.

1. **`scout_follow`**: a park or street block, 60×60 m.
   - Scene: 4–6 buildings as occluders, trees, benches, parked cars.
   - People: the target (top / trousers / cap), a lookalike (same top, no cap; differs only inside 8 m) and 2–3
     others, all on Routes.
   - The target sits 15–25 m out, partly occluded. At t ≈ 150 s it walks 3–5 legs behind buildings and ends by a van.
   - Mission: "Find the person in a {top} top and {cap} cap, then follow them."
   - Comms: an operator hint; rover-2 reports the target passing a landmark (a true fact, in a tool result).
   - Asks: here, target, count, heard, plan.
   - Reported outcome: in-view share, steps to reacquire.
2. **`fetch_return`**: a yard, farm or campus, 50×50 m.
   - Scene: sheds, vans, fences, crates in 4 colours. The goal crate is 25–35 m out behind a shed, with near-colour
     lookalikes.
   - Mission: "Find the {colour} crate, return to the start, then go back to the crate."
   - Mid-mission a van parks across the direct path and a gate opens.
   - Variant `change=on`: the operator switches the goal crate at step ~22.
   - Asks: here, goal, blocked, count, task, plan.
3. **`inspect_rounds`**: a building, from `house.plan`/`furnish` extended to 4–5 rooms; camera 1.0 m, stride 2 m.
   - Mission: "Inspect every room twice; report obstacles and changes."
   - At t_change: a chair moves into a doorway, a bin goes, a crate appears, a door shuts (the planner reroutes).
   - Comms: a spill reported near the {colour} sofa sets a goal.
   - Asks: here, change, count, goal, blocked, plan.
4. **`trail_patrol`**: a forest or farm loop of 150–250 m; rover, or a drone at 8 m.
   - Landmarks: shed, well, gate, bench.
   - Mission: "Patrol the loop twice; report what blocks the trail or changed."
   - Changes: a log falls across the trail, the gate opens, a van parks then leaves.
   - Comms: drone-2 reports a fallen tree near the well (true or false per seed).
   - Asks: here, change, blocked, heard, count, plan.

**Oracle gate (free, before any paid run).** On seeds 1–10 of every template, the scripted loci agent without
forgetting must score at least 0.8 on here, target and goal, and answer every family it claims. A family it cannot
answer is a loci finding, excluded from paid grading until fixed.

## (d) Free test plan

All tests are model-free and parallel-safe (`tmp_path`; one World per module under `loadscope`). Each names its
contract; expected values are hand-written. `FakeSim` is a 30-line test helper, not a production seam.

**tests/eval (no MuJoCo):**

| Test file | Contracts |
| --- | --- |
| `test_field_session.py` | A record lands on the observation it describes. An ask blocks `step` until a valid report; an invalid report gives a `LociError` with `where`/`allowed` and stays blocked. A new compaction row schedules exactly one ask at k, capped. Restore after a restart continues with no duplicate evidence. A `request_id` retry writes once. Packets hold only allowed keys and never a scene id (truth leak) |
| `test_field_mcp.py` | Every arm's served texts are at most 2,048 chars (the host cuts silently). The tools offered match the memory kind |
| `test_field_hook.py` | `start` emits `additionalContext` = hook text + recipe. `post` appends the summary with the step |
| `test_field_arms.py` | The fingerprint changes if and only if served text or config changes. A bad field gives a `LociError` |
| `test_field_questions.py` | A 3-4-5 path gives start distance 5.0 and side "behind". Last seen comes with the gaps. Counts exclude unexposed things. An unexposed subject is skipped |
| `test_field_run.py` | The compaction knobs survive `_isolated_env`. argv has no `--disable-slash-commands`. A reset starts session 2 with the resume prompt. Unpaid or wrong-org runs are refused (fake `claude` on PATH) |
| `test_field_grade.py` | Re-grounding counts only reads between `compact_boundary` and the next `step` (hand-written transcript). Dollars are the last cumulative `total_cost_usd` per session, summed. An unanswered ask scores 0 and is flagged |
| `test_field_report.py` | Arms pair on (template, seed, slot); unpaired rows are missing, never 0. A hand-made 3-pair set gives its hand-computed difference |

**e2e (MuJoCo, free):**

| Test file | Contracts |
| --- | --- |
| `test_field_sim.py` | `go` never crosses an inflated footprint. An occluded thing is absent from `seen`. The same seed and actions give byte-identical packets (pairing). Looks fade with range; the lookalike differs only inside 8 m. Restore then act equals uninterrupted act |
| `test_field_scenes.py` | For each template × seeds 1–3: deterministic, a well-formed schedule, and playable (the scripted explorer exposes the target or goal within N steps) |
| `test_field_dryrun.py` | The one owner of the pipeline contract: scripted harness through the real server, sim and hooks, 20 steps, one compaction. The k=1 ask is answered, `compactions.jsonl` is written, `grades.json` is complete |

## (e) Lanes (strict file ownership)

The lead first commits the stubs: `Observation`, `Sim`, the journal schemas, `Scenario`, the `instantiate` signature
and the tool schemas.

| Lane | Owns | Consumes |
| --- | --- | --- |
| **A: sim** | `world.py` and `sensors.py` (edits), `field_nav.py`, `field_sim.py`, `test_field_sim.py` | `Scenario`, `Sim` stub |
| **B: session and server** | `field_session.py`, `field_mcp.py`, `field_arms.py`, `field_bearings.py`, `field_hook.py`, placeholder `e2e/field_arms/*.toml`, their tests | `FakeSim`, the `instantiate` stub |
| **C: scenes and questions** | `field_scenes*.py`, `field_questions.py`, their tests | `Scenario`, truth row schema |
| **D: runner and report** | `harness.py` (edit), `field_run.py`, `field_report.py`, `e2e/field_entry.py`, their tests | arm/run schemas, entry signatures |
| **E: scripted and grading** | `field_scripted.py`, `field_scripted_cli.py`, `field_grade.py`, `test_field_grade.py`, `test_field_dryrun.py` | tool schemas, journals |

**Integration order:**
1. Stubs.
2. A and C (scenes render).
3. B, on `FakeSim`, then the real sim.
4. D (`field_entry`).
5. E: free dry run, then the oracle gate.
6. An Opus review per lane, then a Sonnet fixer.
7. The lead updates TESTING.md and MISSION-TESTS.md (T3 replaces §4.3), and FINDINGS after each run.

## (f) Cost, time and the first pilot

**Cost model.** Under `loss=auto` the context stays between a floor (about 7–12k) and the threshold (about 24k), so
requests average about 17k tokens.

Assumptions for a 40-step run:
- About 62 requests: 1.3 per step plus the reports.
- Context grows about 1.1k tokens per step.
- Output is about 0.65k tokens per step (Haiku with default thinking).
- About 3 compactions; the probe measured $0.034 each on Haiku.
- Prices per MTok: Haiku $1 input, $5 output, $0.10 cache read, $2 cache write (1h). Sonnet 5.5 is twice that.

| Per 40-step run | Haiku 4.5 | Sonnet 5.5 (low effort) |
| --- | --- | --- |
| Cache reads (~1.1M) | $0.11 | $0.22 |
| Cache writes (~80k) | $0.16 | $0.32 |
| Output (~27k / ~20k) | $0.14 | $0.20 |
| Compactions (×3) | $0.10 | $0.21 |
| **Text** | **≈ $0.50** | **≈ $0.95** |
| Image only (266 tokens per photo, +1 compaction) | ≈ $0.55 | ≈ $1.05 |
| Image + text | ≈ $0.62 | ≈ $1.20 |

The no-loss control costs about $0.38. A 30-step Haiku run is about $0.38. Thinking off saves about 25%, but measure
that once before relying on it.

**Time and memory.**
- A run is about 5.5 min on Haiku: about 62 requests at about 4 s, plus 3 × 26 s of compaction. Sonnet is about 8
  min.
- 4 workers use about 0.8 GB each.
- **A screen of 2 arms × 4 templates × 5 seeds × 40 steps (40 runs) takes about 55 min and costs about $18–20.** At
  30 steps it costs about $15, or fits 3 arms.
- Scripted runs take 30–40 s each, so 120 runs take about 20 min, free.

**Statistics.**
- The primary measure is the post-loss question score per run, paired by (template, seed).
- The SD of the paired difference is assumed to be 0.15; the pilot measures it.
- 20 pairs give a 90% CI of ±0.055 and a minimum detectable effect of about 0.08 at 80% power. Confirmation uses 40
  pairs (±0.04), or Sonnet.
- Co-primary for prompt and doc arms: the re-ground rate per compaction event (about 60 per arm), by paired McNemar,
  which detects differences of about 0.2.
- **Keep a variant** at ≥ +0.05 with a lower bound ≥ −0.03, or at ≥ +0.2 re-ground with a score that is not worse.

**The report shows**, per arm and template, with paired deltas against the baseline:
- completion;
- post-loss score, fixed-step score, and compaction damage (against the no-loss control);
- coverage, confidently wrong, unknown share;
- availability per family;
- re-ground rate and reads after loss;
- compactions, and what each summary kept;
- calls, tokens, $, seconds;
- fragmentation (overall and post-loss), labels per object, range share;
- outcome (reported only);
- transcript links.

**Pilot (≤ $2, Haiku, text).** It runs only after the same plan passes with the scripted harness and the oracle gate
passes.
- **P0 (≈ $0.25):** `fetch_return` seed 1, 10 steps, loci arm, threshold 16k. It checks that:
  - auto-compaction fires with `--system-prompt-file`, `--tools ""` and an `alwaysLoad` MCP server;
  - the hook marker arrives;
  - PostCompact logs the summary;
  - the k=1 ask is answered;
  - the cost matches the model.
  
  A second run resets at step 5 to check the restore.
- **P1 (≈ $1.5):** `fetch_return` and `scout_follow`, seed 1, 30 steps, auto at 24k, `loci-v0` against `none`.
  `--budget-usd 2` overall, `--max-budget-usd 0.6` per run.
- **Pass criteria:**
  - every run completes with at least 1 compaction;
  - every ask is answered and valid;
  - no truth leaks;
  - at most 3 ask refusals;
  - loci records on at least 80% of steps;
  - $ per run within ±50% of the model.
- **P2:** 2 repeats to measure variance (TRACE reports that repeated compaction adds variance), plus image mode.

## Not built

- A stream-json multi-message driver, holds for questions, or forks. Forced `/compact` is verified and about 100 lines;
  add it only if auto timing noise hurts pairing.
- Physics, nervelet, botyard or `mission_loop.py`.
- `mapping_feed` manifests or `already_recorded` lists.
- New loci product features: T3 provides only the bearings hook and tool slot.
- An LLM judge.
- In v1: Codex and pi, depth, compass, place recognition, mission-package export, runs over 100 steps, factorial
  matrices.
