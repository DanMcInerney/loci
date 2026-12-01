# loci: what is going wrong, and how it differs from the loci that scored (19 October 2026)

For the troubleshooting session. Every number below is in FINDINGS.md (by date) or a run folder named in §8; the scripts that
produced the new ones are in `benchmarks/analysis/`. Branch `claude/claude-code-baseline-runs-8d2d1e`, local, not pushed
(`master` still holds the store before the rebuild; tag `pre-plug-and-play`).

## 1. The verdict in five lines

1. The plug-and-play loci works as built: the agent plugs it in with one line, writes to it after most sensor frames, and reads
   it when asked, with few refusals left. No benchmark run of it beats `none`.
2. Where a context loss really costs the agent (VSI −0.17 to −0.23, SpatiotemporalBench at 25k −0.26 on memory questions), loci
   recovers none of it.
3. The cause is capture: the store does not hold what the questions ask about. VSI's stores answer 10-11% of core questions;
   on SpatiotemporalBench 73% of the agent's question-time lookups find no thing. Reading is not the limit.
4. The loci that did score (SpatiotemporalBench on Codex, 14-16 October) captured automatically: a sensor feed wrote every frame
   and its exact camera pose into the store, loci placed things from the agent's boxes with its own geometry, and a guide told
   the agent what to record and how to answer. The rebuild removed all three on purpose (loci is only an MCP server).
5. Secondary: the agent re-grounds after only 31-39% of compactions; loci's calls roughly double a run's tokens, so it compacts
   about twice as often (and at 25k it thrashed in 5 of 16 cases); Haiku at the default effort ignores loci entirely.

## 2. How loci works now (the plug-and-play build, 18-19 October)

**Shape.** One MCP server, `loci serve PLACE [--files DIR]`, installed with `claude mcp add` or `codex mcp add`. Four tools:
`remember` (an observation), `recall` (ten forms, `as_of`, `known_at`), `forget`, `attach` (with `--files`). The only text loci
gives the agent is its core (`contract.core`, about 370 tokens) and the tool descriptions (about 2.7k tokens); no hook, prompt or
loop text. PLUG-AND-PLAY.md is the design, BUILD-PLAN.md the contracts, STORE.md §12 every decision.

**What the agent does.** It decides what matters and writes it: an observation is its pose (`self`), its space (`region`), the
things it sees (`id: "new"` with a kind, or a handle loci gave it; a position ahead/left of its pose, in a named frame, or lat/lon,
with its doubt; size, state, dynamics, `in`/`on`/`connects`/`blocks`), what it looked for and did not see (`not_seen`), `same` /
`different` judgements, a note and evidence files.

**What loci does.** It keeps the record (evidence files, append-only claims with world time and record time) and derives beliefs:
identity (handles, aliases, `same`/`different`), placement (inverse-variance fusion per frame, moves by a 3-sigma rule, mobile
tracks and velocity), presence (decay by a learned persistence time, absences, `gone`), history (events, usual places), space
(containment, coverage, staleness, routes by hops), duplicate hints, the brief, and search. Since 18-19 October:
- unambiguous variants of a call are rewritten and named in the reply (`canonical.py`); a redundant `same` is a no-op;
  `different` undoes a join;
- a relative position with no heading stays in that observation's own view frame (`view-<run>`), never fused across views;
- the default now is the latest world time plus the real time since it was written (a world stamped in the past is not read as
  long gone).

**How the benchmarks run it.** Each benchmark's loop is a separate tool that feeds the agent sensor data and asks questions; it
does nothing for loci (no hooks, no loci text, only its own MCP server). Arms: `loci` (loci attached), `none`, `context` (no
loss). A claim stands only if `none` ranks below `loci`.
- Field (`benchmarks/loci_bench/field_*`): a MuJoCo robot; forced `/compact` after fixed steps.
- VSI (`vsi_bench`): recorded floor videos with no pose; forced `/compact` after keyframes 7, 15, 23, 30 of 32; questions at the end.
- SpatiotemporalBench: the benchmark's own `--memory SPEC` starts `loci serve` beside its tools; `--compact-at` sets Claude
  Code's auto-compaction.

## 3. How loci worked before (to 18 October; tag `pre-plug-and-play`, docs/arms-tested.md)

- **Tools:** `add` (evidence), `claim`/`retract`, `view`/`query`; photos were first-class.
- **Automatic capture.** SpatiotemporalBench's sensor feed (`loci.eval.stbench_feed`, a producer) wrote every frame into the
  store as photo `k<n>` with its exact camera pose, lens and clock, before the agent did anything. The field loop's step header
  and digest put loci's state in front of the agent every step.
- **loci's own geometry.** The agent gave boxes (and ranges); loci placed them from the camera pose (pixel geometry, floor model,
  a tracker). On 0.9.0 frames the placement error was a median 3-4 cm with ranges.
- **Instructions written for the benchmark.** The guide asked for a digest after every batch and up to four records, and gave
  answer recipes (`find`, `measure('camera', …)`, `at`) per question type; `conventions.md` held per-benchmark answer rules;
  `loci-rule`'s system prompt said "after a summary, call `view(kind='brief')` first … trust it over your summary".
- **Free writes.** The agent's record rode the loop's own call (`next_frame(memory=…)`, the field's `step`), so writing cost no
  request.
- **Host adapters:** Claude Code and Codex hooks; a `--terse` server mode.

## 4. Scores, before and after (paired against the no-loci arm unless said; 95% intervals)

**SpatiotemporalBench**

| When, build | Model, regime | Result |
| --- | --- | --- |
| 14 Oct, 0.9.0, feed + geometry + guide | Codex luna xhigh, 121 cases, no forced loss | apartment headline **+0.115 [+0.002, +0.213]**, memory +0.185 [+0.093, +0.279] (`ego_mem` +0.418); downtown **+0.220 [+0.088, +0.363]**, memory +0.411 [+0.217, +0.622]; warehouse +0.073. 4-9x input tokens. Sol short: no gain |
| 15 Oct, 0.10.0, guide / core | Codex sol medium, 12 cases, within context | ties: −0.060, −0.033, −0.010 at 1.40x tokens |
| 15 Oct, 0.10.0, compaction at 50k | Codex sol medium, 10 cases × 3 replicates | memory questions both arms had lost: sol alone +0.126, **with loci +0.583** (25 questions); fixed set against sol alone: guide **+0.250 [+0.116, +0.385]**, core +0.253 [+0.068, +0.438], carried records (kept arm C) **+0.193 [+0.021, +0.366]**; loci's arms compacted 1.9-2.4 times a case against 1.4 |
| 17-18 Oct, 0.11.0, arm C | Claude, no compaction (Claude never compacted) | Haiku xhigh −0.022 / −0.066 / +0.104; Sonnet xhigh −0.080 [−0.142, −0.013] / −0.024 / **warehouse +0.202 [+0.064, +0.348]**; Sonnet medium −0.078 / −0.153 / −0.374; Opus medium −0.019 / −0.066 / +0.129 |
| **19 Oct, new build, compaction at 25k** | Claude Haiku 5.5 xhigh, 16 cases (11 finished) | memory questions: `none` +0.174, `loci` +0.161, uncompacted +0.410; **`loci` − `none` −0.047 [−0.189, +0.095]**; uncompacted − `none` +0.262 [+0.100, +0.424] |

**VSI-Bench (core: counting and first-appearance order; 49 floor videos, 32 keyframes, 4 forced losses)**

| When, build | Model | `loci` − `none` per video |
| --- | --- | --- |
| 17-18 Oct, `loci-rule` | Haiku high / xhigh, Sonnet medium / xhigh | +0.013 ± 0.095 / −0.011 [−0.128, +0.106] / −0.093 [−0.190, +0.004] / −0.022 [−0.070, +0.027]; at 96 keyframes −0.11 ± 0.16 |
| 18 Oct, old core | Haiku xhigh / Sonnet xhigh | −0.024 [−0.115, +0.068] / −0.031 [−0.085, +0.023]; the store answered 17% of questions |
| **18 Oct, new build** | Haiku 5.5 xhigh | **−0.013 [−0.104, +0.077]**; `context` − `loci` +0.232 [+0.154, +0.310]; store answers 10% |
| **19 Oct, + write fix** | Haiku 5.5 xhigh | **−0.020 [−0.114, +0.073]**; `context` − `loci` +0.173 [+0.100, +0.247]; store answers 11% |

**Field missions (T3; post-loss memory)**

| When, build | Model | Result |
| --- | --- | --- |
| 1 Oct, `loci-rule` | Haiku 4.5 | `loci-rule` 0.782 against `none` 0.496 (calibration); calibration-2 `none` −0.23 against 0.63 |
| 16 Oct, old core against `loci-rule` | Haiku 4.5 | −0.035 [−0.136, +0.065]; re-ground after a loss 2% against 28% |
| **18 Oct, new build** | Haiku 5.5 xhigh, 20 tasks | `loci` 0.618, `none` 0.612: `none` − `loci` +0.003 [−0.102, +0.108]; `context` beats both on fixed questions (0.760 against 0.683 and 0.659) |

**Reading the history.** loci beat the agent's own memory in three regimes only: the field missions under `loci-rule` (Haiku
4.5: the loop's step header and digest, records carried in the step call, and a re-ground rule in the system prompt), a weaker
model (luna) on SpatiotemporalBench with loci capturing every frame itself, and a forced compaction there (Codex at 50k) with a
guide. Each had loop help, automatic capture or benchmark-written instructions. Otherwise no loci build has beaten `none` on
Claude except Sonnet xhigh's warehouse (+0.202, old arm C), and on VSI no build ever has.

## 5. What the logs show is going wrong (new build), most important first

### 5.1 Capture: the store does not hold what is asked

- **VSI** (`vsi_store_probe.py`, `vsi_misses.py`): answered the best way the store allows, the stores get 10% (stage 3) and 11%
  (with the fix) of the 460 core questions right; the agent scores 0.46-0.51 from its own context. Cells (19 Oct): memory worked
  8%, use failure 3%, context or luck 41%, capture failure 48%. Of 385 (run, category) lookups: 61% find a thing of that kind,
  **24% find it nowhere** (blankets, pillows, pans, kettles, cutting boards, buckets, trash cans), **15% only in other words** (a
  `television` for "tv", a `waste bin` for "trash can", a blanket inside the sofa's description).
- **Counts undercount**, the opposite of the old duplicate problem: plants 2 against 5, keyboards 2 against 3, computer mice 3
  against 4; the agent's own answers are often closer (4 plants) than its store. Order questions fail when one of four categories
  is missing.
- **SpatiotemporalBench** (`stb_trace.py`, 11 finished cases, 67 memory questions): the agent reads loci in the ask window of
  73% of memory questions, but **73% of its question-time `what=` lookups find no thing** (41 of 56; 15 of those only in a
  note, which has no position). Examples: `what="floor lamp"`, `"plate"`, `"bag"`, `"bowl"`, `"toilet"` → "No thing matches";
  `recall(id="kiosk-ef17")` → "place unknown". It answers unknown on 73% of memory questions (`none` 69%, uncompacted 36%).
- **Field** (`step_review.py`): the agent stores after 29% of steps (VSI 83%; SpatiotemporalBench 0.62 records a frame,
  0.32 before the first compaction and 0.68 after).

Why: the agent records what it judges matters now (the core says "whenever you perceive something that matters to your task"),
at about 1-2 things a record; the questions ask about things it passed. In the old build the feed captured every frame
regardless.

### 5.2 Losses: where memory has room, and where it has none

- **Field:** the forced `/compact` at 12-24k tokens loses little: live `none` keeps 0.61 post-loss (scripted `none` scored 0.00
  at admission). The field cannot show memory's value as designed.
- **VSI:** the loss is real (`context` +0.17 to +0.23 over both arms).
- **SpatiotemporalBench at 25k:** real (+0.26 on memory questions without compaction), but too tight for loci (§5.4).

### 5.3 Re-grounding is occasional

- Reads before the first compaction: about 0 (0.01-0.04 a step) in every benchmark, as expected.
- A recall within 3 calls after a compaction: field 38% of 60, VSI 31-34% of 196, SpatiotemporalBench 39% of 169.
- On SpatiotemporalBench the agent does read at question time (73%), so the gap there is capture, not reading.

### 5.4 loci's own token load

- VSI: 1.18-1.21M input tokens a `loci` run against 0.37M for `none`. SpatiotemporalBench: 1.97M a case (its 11 finished
  cases) against 1.23M.
- loci's fixed footprint is small (tools and core about 3.1k tokens). Its per-frame `remember` calls and replies refill the
  context, so `loci` compacts about twice as often (SpatiotemporalBench at 25k: 12 a case against 5).
- **At 25k, 5 of 16 `loci` cases ended with Claude Code's "Autocompact is thrashing"** (the context refilled within 3 turns of a
  compaction, 3 times in a row); `none` never did. The old Codex runs showed the same doubling; `--terse` cut it by a third.

### 5.5 Writes: mostly fixed

- Refusals: field 22% (43 of 198), VSI 9% (135 of 1,494); the agent abandoned 18-38% of them, losing 57 observations.
- After the write fix (9c90ada): VSI 3.6% (52 of 1,434), 13 abandoned; 388 rewrites named in replies; 297 positions kept in view
  frames. The replay (`replay_refused.py`) lands 126 of the 172 old refusals.
- Left: zoneless times (SpatiotemporalBench's clocks are local; the agent copies them), a top-level `id`, invented handles, size
  given both as a radius and as w/d/h, `ahead_m` beside `at`.

### 5.6 The model

- Haiku 5.5 at the default effort never called loci in the field smoke (0 claims, tools loaded); at xhigh it writes and reads.
  Sonnet medium has not run on the new build.

### 5.7 Tooling gaps

- `benchmarks/stbench/compaction.py` sees no compactions in Claude runs (they sit inside each exec record's `events` stream) and
  scores unfinished cases; `stb_compactions.py` has the right parse.
- The benchmark's `--memory` help text says "codex agent only"; it works for `claude:` since 0.11.0.
- The VSI store probe lives in `benchmarks/analysis/` (it imports `loci`, so it cannot be in `loci_bench`).

## 6. Before and after, side by side

| | Before (to 18 Oct) | Now |
| --- | --- | --- |
| Who captures | a feed (every frame, exact pose) plus the agent's records | the agent alone, when it judges it matters |
| Who places | loci, from boxes and camera poses (pixel geometry) | the agent, as ahead/left with a doubt; loci fuses |
| What the agent is told | a guide or `conventions.md` per benchmark, answer recipes, a re-ground rule in the system prompt | loci's core (370 tokens), the same everywhere |
| Cost of a write | none (rode the loop's call) | one tool call |
| Loop help | step header, digest, carried records, hooks | none |
| Where it scored | the field under `loci-rule` (Haiku 4.5); SpatiotemporalBench on Codex (luna; sol at 50k) | nowhere yet |

The rebuild traded the mechanisms that produced the gains for plug-and-play generality, as Dan decided (STORE §12, 17-18
October): a memory store, not a sensor-processing library; general instructions; no loop help.

## 7. Hypotheses for the troubleshooting session (cheap and free first)

1. **Capture breadth (the main lever).** Measure first, free: object coverage of the stores against scene truth
   (SpatiotemporalBench and VSI ground truth), per kind and size. Then candidate fixes, each measured against the 19 October runs:
   - a core line, general to any robot, that asks for breadth ("record what you can see and name, with where it is, not only
     what matters now: you cannot know what will be asked") — a change to the core, so Dan's call;
   - the host phase Dan planned: a hook that nudges `remember` after each sensor dump, or re-grounds after a compaction (Claude
     Code's compaction hooks), as an optional adapter;
   - `attach` every frame and let `recall` return the frames near a time or place (a photo memory the agent captures, closest to
     the old feed without loci processing pixels).
2. **Words.** 15% of VSI's misses are other words for the category: `what=` could match related kinds (a small synonym table, or
   embeddings as an optional extra), and a miss could list the nearest kinds.
3. **Re-grounding.** A post-compaction `recall(brief)` push (a hook) on VSI, where the loss is real (the old `loci-push` added
   nothing on the field, where it was not).
4. **Footprint.** Shorter replies and remembers (a terse mode), measured by compactions a case and the thrash.
5. **Regimes.** SpatiotemporalBench at 40-50k so `loci` does not thrash; VSI at 64 keyframes with compaction at 50k; drop the
   field's forced losses as a memory test.
6. **Model.** Sonnet medium (and Opus) once a Haiku variant shows a gain.

## 8. Where everything is

- **Runs (read-only):**
  - field: `benchmarks/results/field/20261018-quick-haiku55-xhigh-loci-none-context` (smokes beside it);
  - VSI: `benchmarks/results/vsi/20261018-wide3-haiku55-xhigh-plug-loci-none-context`, `…/20261019-wide3-haiku55-xhigh-writes-loci-none-context`;
  - SpatiotemporalBench: `benchmarks/results/stbench/20261019-c25k-haiku-xhigh/{none,loci}`; the uncompacted reference
    `benchmarks/results/stb-redesign/m9/dev-011h/rows-42-xhigh/haiku`; data `~/.loci/benchmarks/release-060`; benchmark checkout
    c1df626; subset `benchmarks/stbench/subset-16.txt`.
- **Scripts:** `benchmarks/analysis/` (README there); readers in `benchmarks/stbench/` (`usage.py`, `arms.py`, `compaction.py`).
- **Scoreboard:** `benchmarks/scoreboard.md` from `benchmarks/runs.toml`.
- **Rules to keep** (AGENTS.md): paid runs need Dan's go-ahead and caps, with the billing organization selected by `--org` or `LOCI_BENCH_ORG`; never relaunch a started session; no tracked-file edits while a paid run runs; the 400-keyframe tests only when Dan
  asks; don't read live run files on Windows; leave other active runs and their worktrees alone.

**Start here:** read this file, then FINDINGS.md's top five entries. Re-run `benchmarks/analysis/stb_trace.py` and
`vsi_store_probe.py` on the folders above to see the misses yourself before changing anything.
