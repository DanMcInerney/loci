# Harness levers: what the agent sees, what an arm can set, what a run costs (19 October 2026)

Read-only study. No paid call was made, no tracked file edited, no run folder written. Everything below is tagged:
**[code]** = read in the named file and line (loci paths are relative to its checkout, abbreviated `L/`; STB paths are relative to its checkout, abbreviated `S/`),
**[run]** = read from a finished run folder or `benchmarks/runs.toml`/`scoreboard.md`, **[measured]** = computed here from
finished runs or run here for free, **[inferred]** = my reasoning, **[gap]** = not established.

## 0. The decision-relevant facts in ten lines

1. **No benchmark lets an arm change anything but `loci` and `loss`.** An arm TOML accepts exactly `name`, `loci`, `loss`
   (`L/benchmarks/loci_bench/field_arms.py:23,43-56`); an unknown key is an error. The system prompt, first prompt and field server
   instructions are module constants shared by every arm (`field_arms.py:24-36`). The README's `--arms loci,VARIANT.toml`
   therefore varies nothing today except `loss`/`loci`; a code or loci-text variant is a second code state (worktree), compared by
   `report NEW --against BASE_OUT --baseline loci` (`field_bench.py:413-430`).
2. **SpatiotemporalBench (STB) is the only benchmark with levers that need no code change:** SPEC `prompt` (a system-prompt line),
   `serve` (any loci build/argv), `sense`+`carry` (a feed and free writes), and `--compact-at`, `--workers`, `--cases`
   (`S/src/stbench/codex_memory.py:71-72,222-247`; `S/src/stbench/eval_cmd.py:225-283`). It has **no** hook seam (its `claude` argv
   passes no `--settings`, `S/src/stbench/claude_exec.py:309-318`).
3. **Hooks are a one-call glue change on field/VSI** (`field_driver.py:137` is `{"disableAllHooks": true}`; the harness already merges
   a `settings` dict, `harness.py:145-146`; the pre-rebuild driver did exactly this, tag `pre-plug-and-play:src/loci/eval/field_driver.py:88-99,142`),
   but three tests pin "no hooks" and must change (`benchmarks/tests/test_field_driver.py:237-246`, `e2e/test_field_loop.py:109-123`,
   `benchmarks/tests/test_harness.py:190`). `claude --help` shows `--include-hook-events`, which would make hook firing visible in the transcript [run: `claude --help`].
4. **`loci serve` takes only `--files`, `--producer`, `--model`** (`L/src/loci/cli.py:43-44`; "There are no environment variables", `cli.py:14-15`).
   No instructions override, no tool subset, no terse mode. The tag `pre-plug-and-play` had `--tools`, `--instructions FILE`, `--terse` (`src/loci/cli.py:18-25,231-239`): a port is a small loci change.
   Today a loci text/reply/search variant = another worktree's interpreter (what `spec.py` and the c25k SPEC do: `loci-spec.json` points at this worktree's `.venv`).
5. **Where loci's own footprint is** [measured, 16 STB c25k cases, 1,030 loci calls]: `remember` replies median 87 chars (mean 147), `recall` replies mean 1,469 chars (max 7,283), but the agent's own `remember` arguments average 761 chars. A terse reply mode can shrink at most the reply third of loci's text; the agent's writes are larger.
6. **Replicate noise is as large as the effects being sought** [measured]: two same-config Haiku 5.5 xhigh `none` runs (18 and 19 Oct; Claude Code 2.1.302 and identical `loci_bench` both days, no loci involved) differ per video with SD 0.40 (49 videos) / 0.53 (22 videos); `loci` 0.28 / 0.34; `context` 0.14 / 0.09. A fresh same-day baseline does not remove that; more videos does.
7. **Reusable pairs exist only for Haiku 5.5 xhigh.** Benchmark-side code (`benchmarks/loci_bench`, `benchmarks/arms`) is byte-identical since the 18 Oct field/VSI runs (`git diff --stat 90c5d84 HEAD -- benchmarks/loci_bench benchmarks/arms` is empty [measured]); loci `src` changed (write fix, clock default). **Sonnet 5.5 medium has never run on the new build in any benchmark**; its only VSI rows are the old `loci-rule` arm, cut by the budget at 28/33 of 49 videos.
8. **Cheapest informative things first:** the VSI store probe answers 460 core questions from kept stores in **3.9 s** [measured]; it scores capture directly. Its `matches()` keeps only items whose kind words contain the category (`benchmarks/analysis/vsi_store_probe.py:34-37`), so it cannot credit a synonym search without a one-line change.
9. **Cost is API-equivalent dollars** (CLI `total_cost_usd`), billed to the Max subscription; the binding limit is the Max session limit, which stopped ~24 concurrent sessions on 17 Oct (FINDINGS.md:1357, 1453). Field/VSI cap at 12 workers per process (`field_run.py:64`); STB help says keep a `claude:` run at about 20 cases at a time (`S/src/stbench/eval_cmd.py:255-258`).
10. **Risk to the plan:** Haiku at default effort made 0 loci calls in the field smoke (`benchmarks/results/field/20261018-smoke-haiku55-xhigh-loci/live`, tool_calls: only field) and Sonnet xhigh "hardly used" the old STB arm (0.02 records a frame; FINDINGS.md:1538-1541). Sonnet medium may not call loci at all on the new core [gap]; a cheap process-only slice should come first.

---

## 1. What the agent sees, per benchmark

### 1.1 Side by side

| | Field missions | VSI-Bench tier | SpatiotemporalBench (STB) |
| --- | --- | --- | --- |
| Driver / host | `claude -p --input-format stream-json --output-format stream-json`, one process per run, driven by `field_driver` (`field_driver.py:127-145,249-302`) | the same driver; the world is a recorded package (`vsi_bench.py:105-112` plans `source="recorded"` through `field_run.plan`) | the benchmark's own `stbench eval claude:<model>` (or `codex:<model>`): ONE `claude -p` per case, stream-json in/out, nothing saved (`S/src/stbench/claude_exec.py:309-318`, docstring) |
| Host coverage | Claude Code only (`field_run.py:67`; scoreboard says "vsi_bench drives Claude Code only") | Claude Code only | Claude Code and Codex (`S/src/stbench/cmd_run.py:69-70`) |
| System prompt | `field_arms.SYSTEM` via `--system-prompt-file` (replaces Claude Code's; `harness.py:158-160`) | the same text, VSI mission and body filled in | the benchmark's `llm_render.system_prompt` via `--system-prompt` (replaces Claude Code's), ~10.5k chars, plus the SPEC's `prompt` guide if any (`claude_exec.py:313`) |
| First prompt | `FIRST_PROMPT` below | same, 32 steps | the first `next_frame` item: "Task 0 begins at <clock>. You are the onboard assistant of ... robot ..." (journal `served` kind `task`) |
| Frames | tool result of `step`: packet JSON text + **one PNG image block** (`field_mcp.py:89`; `field_session.py:235-252`); also written to `frames/step-NNNNN.png` (`field_session.py:228`) | same; PNG of a video keyframe (`field_replay.py:190-198`); no pose in the packet (`field_replay.py:21-26`) | tool result of `next_frame`: a header line `[k12 2026-..] base at (x,y,z), heading ...` + **one JPEG image block** (`llm_render.py:351`; journal `images: <jpeg 102918 bytes>`) |
| Is the path given? is it loci's `--files`? | Yes: packet key `frame: "step-00012.png"`. That folder (`<temp>/robot-sessions/<hash>/frames`) is exactly loci's `--files` (`field_driver.py:120-124`), so `attach` takes that name | same | **No.** Frames are not on disk for the agent, and the SPEC serves loci without `--files` (`benchmarks/stbench/spec.py:21-22`), so `attach` is not even offered |
| Built-in tools | none: `allowed_tools=()` (`field_driver.py:140`) → `--tools ""` (`harness.py:144,152`). Init event lists 6 tools, all MCP [run: field `transcript.jsonl` init] | same | none: `--tools ""` (`claude_exec.py` docstring, argv 313-317); only the two bench tools and `mcp__loci` allowed |
| MCP servers | `field` (`step`, `report`; `alwaysLoad`) + for the `loci` arm `loci` (`remember`, `recall`, `forget`, `attach`) (`field_driver.py:135-136`; `harness.py:141-142`) | same | `stbench` (`next_frame`, `submit_answer`) + `loci` (3 tools: no `attach`) via `--strict-mcp-config` (`claude_exec.py:320-327`) |
| Hooks | `{"disableAllHooks": true}` (`field_driver.py:137`; recorded in each run's `settings.json`) | same | `--setting-sources ""` and no `--settings` → none; no way to add one without editing `claude_exec.argv` |
| Slash commands / skills | enabled (needed for `/compact`; `field_driver.py:141`). The init event lists builtin skills [run]; whether that listing reaches the model is **[gap]** | same | `--disable-slash-commands` |
| CLAUDE.md / memory | none (`claudeMdExcludes ["**"]`, auto memory off; `harness.py:145`) | same | `CLAUDE_CODE_DISABLE_CLAUDE_MDS`, `_AUTO_MEMORY` (`claude_exec.py:73-74`) |
| How a loss is forced | after fixed steps the packet says `pause` + PAUSE_TEXT; the driver then sends `/compact`, waits for `compact_boundary` + `result`, sends "Continue the mission." (`field_driver.py:206-246`; `field_types.py:26-27`). Auto-compaction is off (`DISABLE_AUTO_COMPACT=1`, `field_driver.py:72`) | same, after keyframes **7, 15, 23, 30 of 32** (`vsi_package.py:40,69-71`) | Claude Code's own auto-compaction, moved down by `--compact-at N` → `CLAUDE_CODE_AUTO_COMPACT_WINDOW=100000`, `CLAUDE_AUTOCOMPACT_PCT_OVERRIDE=ceil(N/800)`, N in 800..66,400 (`claude_exec.py:84,119-130,329-340`) |
| Loss steps | quick/scripted: after steps 7, 14, 21 of 24; smoke 4, 7 of 10; full 10, 21, 30 of 40 (`field_bench.py:44-48`) | `--keyframes N` changes N; losses every 8 plus one before the end | 25k used for c25k; none in the uncompacted reference rows |
| Summariser | Claude Code's default `/compact` (no custom text; `COMPACT = "/compact"`, `field_driver.py:52`) | same | Claude Code's default auto-compact |
| Questions | `ask` rides in a `step` result: fixed asks at step `round(steps*0.5)` and at the end, plus one ask 1 step after each compaction (max 3) (`field_scenes.py:173-178`; `field_session.py:266-305`) | only VSI's own questions, verbatim, **after the last loss** at step 31, in chunks of 12 (`vsi_package.py:41`; `field_replay.py:123-138`) | questions during the job (decision points) and after it, labelled Q1..Qn, in a `next_frame` item |
| Answer format | `report(ask_id, answers={qid: {answer, low, high, confidence, unknown, basis}}, plan?)` (`field_mcp.py:33-35`) | same | `submit_answer(label, answer={"type": "position", "offset", "number", "positions", "heading" or "unknown", ...})` (`S/src/stbench/agent_tools.py:22-33`) |
| Scoring | `mission_score` strict MRA; post-loss memory vs simulator truth | VSI-Bench official rule (`vsi_score.py`) | the benchmark's own credit rule (-1..1; `unknown` 0) |
| Clock the agent copies into `remember` | wall-clock anchored, `...Z` (`field_entry.py` docstring; benchmarks/README.md:48-53) | same | zoneless local 2026 dates; loci refuses a time with no zone, so the agent must add one (benchmarks/README.md:97-100) |
| loci's place | `<neutral>/place` | same | `{store}` per case (`<out>/cases/<id>/loci-store`) |
| Billing/guard | `--budget-usd`, per-run `--max-budget-usd` = `run_usd`, `max_turns = 5*steps`, wall 1800 s (`field_run.py:372-376`) | same | `--max-usd` + `--case-usd` (both or neither) |

### 1.2 Texts the agent is given

**Field/VSI system prompt** (`field_arms.py:25-34`, 150 words, `{body}`, `{mission}`, `{steps}` filled; identical in every arm, names no loci):
"You are the mind of a robot: {body}. Your mission: {mission} // You act with the step tool. step() returns your first observation; then
step(action=...) returns what the robot sees, hears and has been told: its pose, what its last action did, what its camera shows (an
image, also saved as the frame file the packet names) and radio messages. Actions: {"go": [x, y]}, {"turn": degrees} (left positive),
{"look": [x, y]} (face a point), {"wait": seconds}. Points are metres in the pose frame ... The mission lasts {steps} steps: continue
until status "end". // The operator sometimes asks questions (an ask in a step result). Answer with report before your next step:
answer, low and high (95% interval), confidence, unknown, basis. Honest doubt beats a guess; ranges and looks are fallible and odometry
drifts. **Your context is short-term and may be summarized without warning.**"

**First prompt** (`field_arms.py:35-36`): "Begin the mission: call step for your first observation, then keep stepping until the status is "end" ({steps} steps)."
**Field server instructions** (`field_arms.py:24`): "Control the robot with step; answer operator questions with report."
**Driver messages** (`field_types.py:26-27`): pause = "Operator: pause here. End your turn now; you will be told to continue."; after a loss = "Continue the mission."

**Missions.** Field: per template, e.g. "Find the {goal_colour} crate, return to where you started, then go back to the crate."
(`field_scenes_outdoor.py:233`), "Inspect each room twice ..." (`field_scenes_indoor.py:145`). VSI (`vsi_package.py:38-39`): "Survey this indoor
space. Remember what you would need to answer questions about it later: the objects in it, how many of each, where they are and how
big, how big the space is, and the order in which you first saw things." (This is benchmark text, the same in `none`; it already
asks for breadth.) VSI body (`field_replay.py:56-57`): "a handheld camera carried along a route that was recorded in advance; no position or heading is given. The route is fixed: your actions are noted but do not steer it..."

**What a field step looks like** [run: field `fetch_return-s1/loci/transcript.jsonl`]:
`{"status":"ok","step":1,"time":"2026-10-18T23:11:15Z","t_s":1.0,"pose":{"x":0.0,"y":0.0,"heading_deg":30.0,"sigma_m":0.05},"moved":"turned 30.0 degrees","frame":"step-00001.png","radio":[{"from":"operator","text":"operator: the yellow crate is behind a shed."}],"ask":null}` + an image block.

**STB system prompt** (summary, 10,563 chars incl. task; [run: `…/c25k-haiku-xhigh/loci/cases/0adaf8feb10a192b/claude.calls.jsonl`, `exec_started`]):
opens "You are the brain of a robot that is doing a job. You are told the job, then shown what the robot senses as it works, and you
are asked questions about it."; then coordinates, camera model, the body, how `next_frame`/`submit_answer` work, the six answer
shapes, and a long credit section (four quarters; "Answer only if you are more likely right than wrong; otherwise answer
{"type": "unknown"}. A wrong answer costs more than unknown."). The task message ends: "After the job you will answer structured
questions about the environment and its history. Use only evidence available so far." Header per frame: `[k0 2026-01-27T09:33:00.0] base at (5.40, 5.05, 0.00), heading -90.0 deg, velocity (0.000, 0.000) m/s, camera pitch -15 deg; status: phase waiting, task 0, battery_pct 95; subgoal: ...`.

**What loci adds** (all arms with loci, same text): the core (`contract.core`, 280 words, 1,577 chars [measured]: "loci is your long-term memory ... It outlasts this conversation, which may be summarized or cut at any time."; "remember: whenever you perceive something that matters to your task, call remember once for that moment ..."; "recall: before acting on anything out of view, after your context was summarized or lost, or when unsure, ask ...") as MCP server instructions, plus tool definitions (~11.5k chars of JSON [measured]; ~3.1k tokens with the core per TROUBLESHOOT.md §5.4). Replies are text blocks only (`server.py` `call_tool` returns `TextContent`), so loci can never give an image back after a compaction.

---

## 2. Injection points

### 2.1 Keys each loader accepts today

**Arm TOML** (field and VSI; `field_arms.py:23,43-70`; `field_run.py:170-183`):

| key | type | meaning | default |
| --- | --- | --- | --- |
| `name` | non-empty string, `[A-Za-z0-9][A-Za-z0-9._+-]*`, unique in a plan | run-folder name | file stem |
| `loci` | bool | attach `loci serve` beside the field server | false |
| `loss` | bool | context lost at the plan's forced losses (false: plays `off`, never compacted; `field_run.py:277-280`) | false |

Anything else raises `invalid_arm` with `allowed` = those three. The arm file is part of the fingerprint with SYSTEM, FIRST_PROMPT and FIELD_INSTRUCTIONS (`field_arms.py:73-76`); a changed arm after planning is refused (`field_run.py:269-274`).

**Plan dials, not arm keys** (`field_run plan`, `field_run.py:186-244, 428-448`): `--model`, `--effort`, `--steps` (≤100 without `--long`), `--chatter off|light|heavy`, `--loss forced|auto|off`, `--loss-after`, `--compact-tokens N` (auto; 800..67,000 by `field_driver.py:66-77`), `--drift`, `--writer`, `--workers 1..12`, `--run-usd`, `--run-seconds`, `--expected-org`. `field_bench run` fixes the loss to *forced* at the profile's steps (`field_bench.py:368`); only `field_run` takes `--loss auto`. `vsi_bench run` takes `--subset`, `--split`, `--core-only`, `--keyframes`, `--model`, `--effort`, `--workers`, `--run-usd`, `--org`, but plans only `forced` and `off` (`vsi_bench.py:106`). Defaults: field model `claude-haiku-4-5` (`field_bench.py:367`), VSI `claude-haiku-5-5` effort `high` (`vsi_bench.py:41`). For Sonnet 5.5 medium pass `--model claude-sonnet-5-5 --effort medium` (`check_effort` refuses efforts only for Haiku 4.5, `harness.py:79-83`).

**STB memory SPEC** (`S/src/stbench/codex_memory.py:71-72,222-247`; a SPEC with any other key is refused):

| key | required | meaning / constraint |
| --- | --- | --- |
| `name` | yes | MCP server name, `[a-z][a-z0-9_-]{0,31}`, not `stbench`/`codex` |
| `serve` | yes | argv; must contain `{store}`; `{model}` optional; no `'` or newline |
| `prompt` | no | UTF-8 file (relative to the SPEC); appended to the system prompt after a blank line (`claude_exec.py:313`); non-empty |
| `sense` | no | argv of a feed process: one JSON line in and one out per message (`start`, `task`, `observe` with the frame's pose/clock/`rgb` path, `record`); 120 s per message |
| `carry` | no | bool, needs `sense`; `next_frame` gains an optional `memory` argument that the harness hands to the feed, reply appended to the next item |

Run flags (`eval_cmd.py:225-283`): `--cases ID,...`, `--select key=value`, `--reasoning low..max`, `--compact-at N`, `--workers N`, `--max-usd` + `--case-usd`, `--brief`, `--during on|off`, `--arms during=on,off|brief=correct,neutral`, `--timeout`, `--text-only`, `--channel`, `--memory SPEC`. Env: STB passes the whole parent environment to `claude` plus `ENV` (`claude_exec.py:329-340`); there is no per-run env key.

**`loci serve`**: `PLACE`, `--files DIR`, `--producer`, `--model` only (`L/src/loci/cli.py:43-44`). `attach` is offered only with `--files` (`server.py` docstring).

### 2.2 Lever by lever

Legend: **A** = no code change, **B** = small glue change, **C** = needs a loci change. "Rule" = AGENTS.md's *no benchmark, arm, hook or step header adds loci usage guidance; the core text alone teaches loci; arms differ only in whether loci is attached; the agent is the one writer, over MCP; no new tuned constants in the core without a win in the worlds or the agent's loop*.

| Lever | Field / VSI | STB | Rule if adopted permanently |
| --- | --- | --- | --- |
| **Model, effort** | A: `--model`, `--effort` | A: `claude:<model> --reasoning` | fine |
| **Compaction threshold / schedule** | field: A only through `field_run` (`--loss auto --compact-tokens`); `field_bench` profiles are forced (`field_bench.py:44-48,368`). VSI: B (`vsi_bench.py:106` hard-codes `forced`; add `auto` + tokens), or `--keyframes N` (A) | A: `--compact-at N` (800..66,400) | fine (a regime, not guidance) |
| **System-prompt line** | B: edit `field_arms.SYSTEM`/`FIRST_PROMPT` (the harness already takes `system_prompt`, `harness.py:158-160`); to vary per arm add optional arm keys (the arm dict is already inside the fingerprint) | **A**: SPEC `prompt` | **breaks the rule** if it teaches loci use (the old `conventions.md`/`memory.md` arms did); a loci-neutral line given to *both* arms changes the baseline, not loci, and is allowed as a benchmark-text change |
| **First-prompt / continue text** | B: `FIRST_PROMPT`; `CONTINUE_TEXT = "Continue the mission."` (`field_types.py:27`), one text for every arm | not available (the benchmark's messages are fixed byte for byte) | breaks if it mentions memory in one arm only |
| **Compaction summariser guidance** | B: send `/compact <instructions>` (`field_driver.py:52`) or pass the harness's existing `claude_md` "Compact Instructions" (`harness.py:161-168`, unused by the driver) | not available (`CLAUDE_CODE_DISABLE_CLAUDE_MDS`; auto-compact has no instruction hook) | breaks if it tells the summary to keep loci handles or to call recall |
| **Hook (Claude Code settings)** | **B**: `settings={"disableAllHooks": false, "hooks": {...}}` at `field_driver.py:137`; add `--include-hook-events` to the argv (`harness.py:150-153`); hook command must live in the neutral dir with no "loci" in its path (the old driver used a launcher `hook.py` there). Events used before: SessionStart (matcher `compact`, `additionalContext`), PostCompact, Stop. Update 3 pinning tests. A PostToolUse hook on `mcp__field__step` for a capture nudge is untested here [gap] | **B (benchmark repo)**: add a `--settings` JSON to `Claude.argv` plus a SPEC key; record it in `results.json`, or `eval compare` will mix it with the reference (it reads only memory and compact_at); needs a fresh branch of the benchmark checkout | **breaks the rule** (a hook "adds loci usage guidance"); AGENTS.md names hooks explicitly. TROUBLESHOOT.md §7 calls the compaction/sensor hook an optional host adapter, which is Dan's call |
| **loci server instructions / tool descriptions** | C: edit `contract.py` (`core`, `tools`); no flag. Pin a variant by running `field_bench`/`vsi_bench` with that worktree's interpreter (`loci_argv` uses `sys.executable`, `field_driver.py:124`) | C, but A to select: SPEC `serve` argv with another worktree's python | allowed (the core is loci's own text), but it changes the product for everyone; per TROUBLESHOOT.md §7 it is Dan's call. Core is capped at 2,048 chars (`contract.py:17`; now 1,577) |
| **Reply size** | C: reply text capped by `TEXT_MAX=4000`, detail by `JSON_MAX=24000` (`contract.py:12-13`); only the agent's `limit`/`detail` args vary per call. A `--terse` port (tag `pre-plug-and-play`) | same | allowed (product behaviour) |
| **Search (`what=` synonyms / nearest kinds)** | C: `what=` is whole-word matching on singularised tokens (`asking.py:146` `matching`, `identities.py:43` `tokens`); a miss already lists up to 15 "Words in use" with counts (`questions.py:50,155-170`), so "list the nearest kinds" is partly there | C | a synonym table is a "tuned constant": needs a win in `e2e/test_worlds.py` or the agent's loop |
| **Extra env for the session** | B: `extra_env` is a harness parameter (`harness.py:181`; the driver passes only the compaction and MCP timeout vars, `field_driver.py:139`); the parent env is stripped of `CLAUDE*`, `UV_*`, `LOCI_*`, `PYTHONPATH`, `CODEX_*` (`harness.py:55-63`) | A: export in the launching shell (the whole env is inherited), except `DISABLE_AUTO_COMPACT`, which `--compact-at` removes (`claude_exec.py:335-338`) | fine |
| **MCP config** | B: the server list at `field_driver.py:135-136`; loci cannot take env (`cli.py:14`) | A: SPEC `serve`; `--files` can be added there, but the agent cannot see paths (no tools), so `attach` is useless without a feed | fine |
| **Automatic capture** (feed writes each frame) | not wired (the old `step` header/digest and carried records were removed) | **A to try**: SPEC `sense` (+ `carry`) with a new script in `benchmarks/stbench/` that calls `loci attach`/`remember`; it receives each frame's pose, clock and `rgb` path (`codex_memory.py:54-58` doc, `feed_step`) | **breaks** "the agent is the one writer, over MCP" and "loci is not a sensor-processing library". Concurrent writes by feed and `loci serve` to one place are unverified [gap] |
| **Return frames from recall** | C (images in replies) | C | allowed if general; large |

### 2.3 Where a variant must live (mechanics that bite)

- **Code-change guard.** A paid field/VSI plan records `rev` + a hash of the diff under `src`, `benchmarks/loci_bench`, `benchmarks/arms`, `pyproject.toml`, `uv.lock` and refuses to launch if it changed (`field_code.py:14-35`; `field_run.py:313,396`). Parallel variants therefore need **separate frozen worktrees**, each with its own `uv sync --extra dev --extra e2e --extra vsi` venv. STB's SPEC interpreter needs `--extra mcp`/`dev` too (FINDINGS.md:1503-1504).
- **PYTHONPATH does not reach the session.** `_isolated_env` strips it (`harness.py:58-60`), so the old "PYTHONPATH base run" trick (memory note `field-bench-base-runs`) cannot be assumed to pin loci for a paid run [gap: not re-tested on this build]. Use the other worktree's interpreter.
- **Billing organization.** The runs used the Max subscription selected with `--org` (field_bench/vsi_bench) or checked by the STB scripts. For a new run, supply the organization from `claude auth status`.
- **Budget vs concurrency.** The ledger reserves each run's ceiling; a budget below `workers × run_usd` makes launches wait (README, field/README.md:213-215). Use `--run-usd` above the largest run (Sonnet xhigh passed the default; Opus medium passed it).

---

## 3. Costs and wall times on record

Dollars are the CLI's `total_cost_usd` (API-equivalent; the subscription pays by quota). Haiku 5.5 pricing in the CLI is unverified (field/README.md:218-219). All "per unit" numbers are over complete units.

### 3.1 Field missions (24 steps, 3 forced losses, 12 workers)

| Run | Model/effort | Arm | Runs | Median s | Mean $ | Source |
| --- | --- | --- | --- | --- | --- | --- |
| `…/field/20261018-quick-haiku55-xhigh-loci-none-context` (quick, 20 tasks) | Haiku 5.5 xhigh | `loci` | 20 | 233 (max 289) | 0.046 | [measured from run.json] |
| | | `none` | 20 | 166 (max 216) | 0.031 | |
| | | `context` | 20 | 95 (max 183) | 0.017 | |
| look 1 (12 tasks × 3 arms = 36 runs) | | | 36 | wall **9.2 min** | **$1.06** | [measured] |
| look 2 (8 tasks × 3 arms = 24 runs) | | | 24 | wall **7.8 min** | **$0.80** | |
| whole bench (60 runs) | | | 60 | wall **17.1 min** | **$1.86** | |
| smoke live, default effort | Haiku 5.5 default | `loci` | 1 | 48 | 0.011 | 0 loci calls |
| smoke live, xhigh | Haiku 5.5 xhigh | `loci` | 1 | 145 | 0.026 | 4 remember, 7 recall |

Older numbers in field/README.md ("$0.31-0.45 a run, 18 min") are Haiku 4.5; they overstate today's cost ~7-10x. **Sonnet 5.5 medium: no field run exists in any build [gap].**
Subsets: `benchmarks/field/tasks.json` has 60 tasks, 30 admitted; 20 admitted dev tasks (fetch_return 9, inspect_rounds 8, scout_follow 3, trail_patrol 0); `quick` plays 12 then 8 (`field_bench.py:305-319`); `full` the held-out admitted (11). The field cannot show memory's value as designed: `none` 0.612 vs `loci` 0.618 post-loss memory (field report.md); it can show the **re-ground share** (`--decide reground_share`, `field_bench.py:445`): `loci` 0.383, reads after loss 0.55.

### 3.2 VSI-Bench (32 keyframes, 4 forced losses, one end ask, 12 workers)

| Run | Model/effort | Arm | Videos | Median min | Mean $ / video | Total $ | Wall |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `…/vsi/20261019-wide3-haiku55-xhigh-writes-loci-none-context` | Haiku 5.5 xhigh | `loci` | 49 | 4.9 (mean 5.1, max 7.7) | 0.067 | 3.28 | loop plan (loci+none, 98 runs) **35.1 min**; context plan **7.3 min** |
| (current build minus the b2cc3d1 clock change) | | `none` | 49 | 3.0 | 0.032 | 1.56 | |
| | | `context` | 49 | 1.6 | 0.019 | 0.92 | |
| 18 Oct plug (same config) | Haiku 5.5 xhigh | loci / none / context | 49 | 4.7 / 3.0 / 1.4 | 0.065 / 0.032 / 0.020 | 3.17 / 1.55 / 0.96 | |
| 18 Oct (old core) | Sonnet 5.5 **xhigh** | `loci` / `none` | 49 | 7.2 / 3.3 | 1.460 / 0.492 | 71.55 / 24.10 | ~90 min |
| 17 Oct (old `loci-rule`) | Sonnet 5.5 **medium** | `loci-rule` | 33 of 49 | 3.0 | 0.598 | 19.74 | cut by the $28.95 budget |
| | | `none` | 28 of 49 | 2.2 | 0.329 | 9.21 | runner stdout: `"why": "budget"` |
| 17 Oct | Opus 5.5 medium | `loci-rule` / `none` | 3 / 20 of 49 | 4.6 / 3.7 | 1.478 / 0.812 | 4.44 / 16.24 | |

Subsets (`benchmarks/vsi/*.json`) [measured]: `subset.json` 14 videos (8 posed homes + 6 floor; 158 questions, 53 core; dev 12); `subset-wide.json` 128 floor videos, 564 core; **`subset-wide-min3.json` 49 videos, 460 core** (the standard sweep); **`subset-wide-min8.json` 22 videos, 339 core** (74% of the questions for 45% of the videos; a subset of min3).
Concurrency: 12 workers, `--run-usd 0.5` for Haiku; no memory problems noted for field/VSI (the 1.7 GB/worker note is for 400-keyframe T0).

**Statistics on the 19 Oct run** [measured by `scratchpad/vsislice.py`, reproduces report.json: SD 0.3265]:

| Pair (per video) | n | mean | SD | 95% half-width | effect seen at 80% power |
| --- | --- | --- | --- | --- | --- |
| `loci` − `none`, min3 | 49 | −0.020 | 0.326 | 0.093 | 0.131 |
| `loci` − `none`, min8 | 22 | +0.034 | 0.352 | 0.150 | 0.210 |
| `context` − `loci`, min3 | 49 | +0.173 | 0.255 | 0.073 | 0.102 |
| `context` − `loci`, min8 | 22 | +0.195 | 0.215 | 0.092 | 0.128 |

Replicate noise [measured by `scratchpad/vsinoise.py`, 18 Oct vs 19 Oct, same arm, per-video difference SD]: `none` 0.396 (min3) / 0.530 (min8); `loci` 0.277 / 0.335 (different loci code); `context` 0.141 / 0.093. The existing store probe on this run: stores answer 11% (3.9 s) [measured].

### 3.3 SpatiotemporalBench, Haiku 5.5 xhigh, `--compact-at 25000`, subset-16 (`…/stbench/20261019-c25k-haiku-xhigh`)

| Arm | Cases | Median min | Mean $ / case | Total $ | Tokens in / case | Notes |
| --- | --- | --- | --- | --- | --- | --- |
| `none` | 16 of 16 | 6.5 (2.7-13.0) | 0.069 | 1.11 | 1.23M | 5 compactions a case |
| `loci` (plain MCP, core only) | 11 of 16 | 16.4 (3.8-27.4) | 0.189 | 2.08 (all 16) | 1.97M | 12 compactions a case; 5 cases ended "Autocompact is thrashing" |

[measured from each case's `claude.summary.json`]. Run with 8 cases at a time per arm, caps $7 and $13, both arms together (FINDINGS.md:745-752). Sum of case-minutes: `none` 109, `loci` 257. Estimated wall at 8 workers: ~20 min (`none`), ~40 min (`loci`) [inferred]. Cases: 46-138 frames, ~98 memory questions across the 16 [subset-16.txt header]; subset lists: `benchmarks/stbench/subset-16.txt` (16), `m9/dev-011h/fast-tier.txt` (24), `m9/dev-011h/rows-42/cases.txt` (42), release-060 (144 cases).
Uncompacted reference rows (no loss; `m9/dev-011h/rows-42*`): Haiku xhigh 6.8 min, $0.187, 13.3M tokens a case; Sonnet **medium** (16 Oct) 3.0 min, **$2.05** (none) / 2.16 (old arm C), 8.35M tokens; Sonnet xhigh $3.06, 7.2 min [scoreboard.md]. Compaction at 25k cut Haiku's tokens ~10x. These Sonnet medium rows do not pair with a compacted run.
Noise: paired `loci − none` per case SD ≈ 0.21 (from the 11-case interval [−0.189, +0.095]) [inferred]; 16 cases → effect at 80% power ≈ 0.15 on memory questions.

### 3.4 Limits on running in parallel

- Field/VSI: `MAX_WORKERS = 12` per process (`field_run.py:64`); a second process multiplies concurrency [untested above 12].
- STB: help text says keep `--workers` at about 20 or fewer (`eval_cmd.py:255-258`); c25k used 8 per arm (16 live). Earlier rows used 3-4.
- Max session limit: 17 Oct ~21:40, with ~24 other sessions on the org, every running session stopped ("You've hit your session limit"); sweeps were left incomplete and never relaunched (FINDINGS.md:1357, 1453-1459). No measurement of quota per dollar exists [gap].
- Memory: only the 400-frame T0 note (1.7 GB a worker; commit exhaustion with stacked test suites); field/VSI workers (a `claude`, a field server, a `loci serve` each) have no recorded limit [gap].

---

## 4. Free checks

| Check | Command / file | Wall | What it exercises | Can it test … |
| --- | --- | --- | --- | --- |
| Unit tests (glue, boundary) | `uv run pytest -q` | ~20 s | arms, driver argv, harness, scorers | **Hook wiring on field/VSI**: yes for the argv/settings JSON and driver messages (`test_field_driver.py` fake `claude`, `test_harness.py`); not execution of the hook |
| Field loop e2e | `pytest e2e -q -n 12` (`test_field_loop.py`) | ~1 min | the loop with a scripted agent against real servers | same; `test_field_loop.py:109-123` asserts no hooks and must change |
| Field smoke (scripted) | `field_bench run smoke --arms loci` | 17-20 s (README, not re-timed) | plumbing | nothing about prompt/hook effects |
| Field scripted profile | `field_bench run scripted --arms loci,…` (noisy writer, drift 0.02, 20 admitted dev tasks) | ~2 min (README, estimated) | a store/code change under a noisy writer (range ±30%, 20% word drift, 20% wrong refs, 20% misses) | **Search changes**: the writer's `word_drift` dial uses a synonym table (person→pedestrian, van→truck, ...; `field_scripted_writer.py:36-37`), so a synonym-aware `what=` should lift the noisy writer's post-loss memory toward the ideal writer (about 0.13 higher). A filter, not uplift |
| Admission | `field_bench admit` | ~8 min | which tasks may be measured | needed only after changing scenes/questions/scripted agent/grader |
| VSI smoke | `vsi_bench run vsi-smoke --arms loci,none,context` | ~40 s (README) | packages, losses, chunked asks, official scorer; blind scripted agent | plumbing only |
| `--dry-run` | `vsi_bench run vsi-run … --dry-run`, `field_run run --dry-run` | seconds | prints each paid invocation (argv, env, files) | **Hook/settings/system-prompt injection**: yes, you can read the exact `--settings`, `--system-prompt-file`, env without a model |
| STB plumbing | `pytest e2e/test_stbench_plug.py` (needs the pinned checkout + release-060) | ~10 s | the benchmark's fake Claude drives a real `loci serve` on 2 short cases | a SPEC `prompt`/`serve` change reaching the server and the system prompt; scripted `memory`/`memory_ask` calls |
| **VSI store probe** | `.venv/Scripts/python.exe benchmarks/analysis/vsi_store_probe.py LOOP [ARM]` | **3.9 s** for 49 stores [measured] | answers each of 460 core questions from the kept store with whichever `loci` is on `sys.path` (copies each place first) | **Capture and search effect on the store-probe score: yes**, on stores that already exist. Caveat: `matches()` drops items whose kind words do not contain the category (`vsi_store_probe.py:34-37`), so a synonym search shows no gain until that filter is relaxed. A capture lever needs *new* stores, i.e. a paid run |
| `vsi_misses.py LOOP` | same | seconds | found by kind / only in other words / nowhere | measures the synonym headroom (15% of lookups are "only in other words") |
| STB trace / compactions | `stb_trace.py`, `stb_compactions.py` | seconds | question-time `what=` lookups that find no thing (41 of 56) | **Free proxy for a search change**: replay each logged `memory_call` `recall(what=…)` (arguments are in `claude.calls.jsonl`) against the case's kept `loci-store` with the changed code and count hits. No such script exists [gap]; a replay at end-of-case state is not time-faithful |

What a scripted agent **cannot** check:
- **A hook's effect.** Claude Code executes hooks; the fake `claude` in `test_field_driver.py` does not. The cheapest real check is one short live session with `--include-hook-events` (a Haiku field smoke was $0.011-0.026 and 48-145 s) [gap: not run].
- **A terse reply mode.** The scripted loci agent reads `data.items` through `detail=true` (`field_scripted_loci.py` docstring), so a text-only change cannot change its answers, and information lost from the text block would go unnoticed. What *is* free: reply characters per call from the scripted transcript (a footprint proxy), and the numbers in §0 item 5.
- **Compaction thrash or re-grounding.** They need a live model.

---

## 5. Fastest informative paid slices (capture or re-grounding lever; Sonnet 5.5 medium main, Haiku 5.5 xhigh second)

**Sonnet medium numbers are estimates.** Sonnet 5.5 medium has no run on the new build; I scale Haiku-xhigh cost by the ratio observed in VSI at the same tokens: Sonnet medium `none` $0.329 vs Haiku xhigh `none` $0.032 (×10.3); Sonnet xhigh `none` 0.492 (×15); Sonnet medium `loci-rule` 0.598 vs Haiku xhigh `loci-rule` 0.089 (×6.7), and Sonnet medium wall ≈ 0.45-0.7× Haiku xhigh (VSI 135 s vs 178 s `none`; 180 s vs 296 s loci). Treat dollars as ±2x.

| Benchmark | Slice | Arms | Haiku 5.5 xhigh (measured/derived) | Sonnet 5.5 medium (estimate) | Reuse of earlier `none` / `context` |
| --- | --- | --- | --- | --- | --- |
| **STB, process-only first** | 4 cases (one per robot×environment from subset-16), `--compact-at 25000`, all at once | variant (+ baseline `loci`) | ~$0.8 per arm, ~15-25 min (loci-type cases took 4-27 min) | ~$4-10 per arm, ~8-15 min | not needed: reads records a frame, loci reads after compaction, compactions a case, thrash |
| **STB, scores** | all 16 of subset-16, `--workers 16`, caps `--max-usd`/`--case-usd` | `none`, `loci`, variant | `none` $1.1, loci-type $2.1 each; ~30 min wall at 16 workers (longest finished loci case 27 min) | `none` ~$8-16, each loci-type ~$16-40; ~15-30 min | Haiku xhigh: **yes** — `none` (16/16) and `loci` (11/16; the other 5 thrashed) from `…/c25k-haiku-xhigh` ran on loci b2cc3d1 = today's `src`, Claude Code 2.1.302, the same checkout c1df626, release-060 and subset; pair on the 11 finished cases. Sonnet medium: **no**, rerun both (the 16 Oct Sonnet medium rows are uncompacted) |
| **VSI, probe first** | the 49 stores of any new run | variant | store-probe = free, 4 s | same | n/a |
| **VSI, paid** | `subset-wide-min8.json` (22 videos, 339 core questions), 12 workers | `loci` baseline, variant, `none` | loci-type arm 22×$0.067 = $1.5, ~10 min; `none` $0.7, ~6 min; `context` $0.4, ~3 min | loci-type arm ≈ 22×$0.45-0.60 = **$10-13**, ~8-10 min; `none` 22×$0.33 = $7; `context` ~$4.5 (ratio guess) | Haiku xhigh: `none` and `context` of 19 Oct can be sliced to the 22 videos (benchmark side unchanged); `loci` baseline of 19 Oct ran before b2cc3d1 (VSI is wall-clock anchored, so likely unaffected) [inferred]. Replicate `none` SD per video 0.40-0.53, so a fresh `none` does not beat reuse statistically; it only controls drift. Sonnet medium: **no**; the 17 Oct rows are the old arm, old code, 28/33 of 49 videos |
| | all 49 videos (`subset-wide-min3.json`) | same | $3.3 per loci-type arm, ~21 min | $22-29 per loci-type arm, ~13-15 min; `none` $16 | effect seen at 80% power: 0.13 (49) vs 0.21 (22) |
| **Field, re-grounding only** | `quick` look 1: 12 tasks, `--decide reground_share` (36 loss events an arm) | `loci` baseline, variant | 24 runs: ~$1.1, ~7 min | 24 runs ≈ **$8-11**, ~5-8 min | baseline is replayed by design (`field/README.md:142-143`); `none`/`context` are not needed for a re-ground process measure |
| | the same plus `none` | + `none` | 36 runs: $1.06, 9.2 min [measured] | ≈ $10-15, ~8-11 min | Haiku xhigh `none` of 18 Oct is reusable via `report NEW --against BASE_OUT` only for a one-arm output; the field policy is to replay |

**Reading this.**
- The field cannot show a capture lever (memory score `none` 0.612 vs `loci` 0.618; the losses are too soft). It is the cheapest place to see a **re-grounding** lever through the process measure, and a regression guard.
- VSI is the right paid place for **capture**: the loss costs 0.17-0.23, the store answers 11%, the probe reads capture in seconds, and min8 (22 videos) gives most of the questions. With 22 videos a lever must move the per-video score by ~0.2 to be seen on score; the probe will see a smaller capture gain.
- STB at 25k tests both capture and re-grounding but loci thrashes in 5/16 Haiku cases there; a lever that also cuts per-frame tokens may be confounded with a capture lever. Pair the threshold lever (`--compact-at 40000`) separately.
- Do the **Sonnet-medium process-only slice first** (STB 4 cases or field 12 tasks, ~$5-10): if Sonnet medium never calls `remember`, a capture or re-grounding lever is not testable on it and the plan changes.

---

## 6. Gaps (not established by this read)

1. Sonnet 5.5 medium on the new build, any benchmark; its loci usage under the new core.
2. Whether hooks run under `--restricted --setting-sources ""` on Claude Code 2.1.302 and whether `additionalContext` from SessionStart(compact)/PostToolUse reaches the model; the tag's driver proved SessionStart(compact) on an older CLI. `--include-hook-events` would show it.
3. Whether Claude Code's builtin skill listing reaches the model in field/VSI (slash commands are enabled).
4. Concurrent sqlite writers (a `sense` feed plus `loci serve` on one place).
5. Quota per dollar on the Max org; behaviour above 12 concurrent field/VSI runs or 16 STB cases with other sessions active.
6. An STB store probe (none exists); a replay of logged `what=` lookups; a text-parsing scripted agent for terse replies.
7. Not re-timed here: `field_bench run smoke/scripted/admit`, `vsi-smoke`, `pytest` (README/AGENTS figures used).
8. Codex is wired only in STB; field/VSI hooks and levers above are Claude Code only.
9. The CLI's Haiku/Sonnet 5.5 pricing is not independently checked.
10. I did not read the sibling-session folders listed in TROUBLESHOOT.md §8, nor `m9/tools/*.sh` run scripts (the STB invocation is rebuilt from `eval_cmd.py` and FINDINGS.md:745-752).

## 7. Scratch scripts (all read-only on run folders)

`scratchpad/runstats.py` (per-arm seconds/dollars from `run.json`), `scratchpad/looks.py` (per-look wall and dollars of a field bench),
`scratchpad/vsislice.py` (paired SD and power on min3/min8 slices), `scratchpad/vsinoise.py` (replicate noise between the 18 and 19 Oct runs).
