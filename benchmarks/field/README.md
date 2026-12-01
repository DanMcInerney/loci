# Field benchmark: does an agent answer from memory after it loses its context?

Benchmark validation for loci's T3 field missions (FIELD-MISSIONS.md; the plan is `benchmarks/missions/field-bench-plan.md`; where it goes next, for any store, harness and robot body: ROADMAP.md).
This folder holds what the benchmark knows about itself. Its quality card is `card.md`.

## Claim

Which loci configuration and which agent texts make an LLM agent answer its mission's questions from memory after it loses
its context. The agent flies or drives a simulated robot for 24 steps; its context is cut by `/compact` after steps 7, 14 and 21;
the operator then asks questions whose answer needs what the robot saw earlier. The score is the **post-loss memory score**:
after-loss questions with `memory` true, graded against simulator truth (`score_post_loss_memory`). It informs one decision: which
loci arm, texts and store configuration ship. It is not a model ranking, it does not grade loci's own identification, control
skill or recall against a label list (VISION.md §8), and it covers synthetic worlds: the agent is handed the camera image and the
robot's pose, and the simulator's detector feeds only the scripted agent's eyes (truth.jsonl) until `full` adds recorded homes.

**The loop (BUILD-PLAN §5).** A robot I/O server (`field`: `step`, `report`) and, for the `loci` arm, loci beside it as its own MCP
server (the agent's, `loci serve <neutral>/place --recorded`: `remember` to annotate a look, `recall`, `view`, `forget`). In that arm the field
server is also the loop that records (AFTER-THE-KILL-RULE.md §10.2): it starts its own `loci serve <neutral>/place --files <neutral>/frames
--producer loop` and, as it takes each observation in and before the packet is delivered, records `{files: [frame], time, pose}` (the camera
once, from its intrinsics). A record loci refuses ends the run (`memory_failed` in `steps.jsonl`, and the run's error). The agent never
writes a look: it names one by its packet's `frame`. **A pose-free source keeps stage 1** (AFTER-THE-KILL-RULE.md §4, §5: the recorded role
cannot state a pose): for a VSI floor video (`field_arms.loci_role` is `writes`) the field server records nothing, loci is attached in its
default role over the frames folder (`loci serve <neutral>/place --files <neutral>/frames`), and the agent writes every look itself. A paid
session also ends at once, with `mcp_failed`, when its init event shows the memory server did not connect, so a run that would play as `none`
is never scored as loci. The arms are five TOML files
of `name`, `loci`, `tape`, `loss` and, for one arm, `look_notes` (`benchmarks/arms/`): `loci` (loci attached, context lost), `loci-notes` (`loci` plus the look note, below), `tape` (the frames-and-notes baseline,
`loci_bench.tape`, over the same folders; context lost), `none` (context lost) and `context` (never lost: the reference). Their prompts are one text, and none names loci. No hooks: the driver writes `compactions.jsonl` from the
stream's `compact_boundary` events and nudges an agent that stops early. A packet is raw sensor data (pose, frame file, radio, asks);
the frames are saved to the neutral frames folder, and place and frames move into the run folder when the session ends.

**The look note (`loci-notes`; LMM-PLAN §2.3-§2.4, §4 lane E).** The one arm with `look_notes = true` (it needs loci and a source that reports a pose:
`prepare` refuses it over a pose-free video, where no loop records) differs from `loci` in exactly two things the field server does, and in
nothing the agent is told. After the `step` call that first reads a new compaction row, the loop records the next look with `context:
"began"` (the loop is the party that saw the context restart; loci keeps it as a `loci.context` claim, producer `loop`, one per loss, never
inferred). And the line of loci's own reply to each look that starts `Memory here` (what loci says it holds there and has not seen since the
marker) goes into that look's packet as `"memory": TEXT`, as loci wrote it: loci's output, not usage guidance, and no other arm's packet has
the key. Whether the agent uses it is the measurement: the post-loss memory score of `loci-notes` against `loci` (`run scripted --arms
loci,loci-notes` is free and only checks the plumbing and the note's cost (`packet_chars` in each run's `steps.jsonl`): the scripted agent ignores the note;
`run smoke --arms loci,loci-notes` plays the plumbing in 20 s). The paid comparison, `run quick --arms loci,loci-notes,none`, needs Dan's go.
The report counts the agent's map calls (`map_calls`, the `view` calls with `map` true) beside its other writes.

The comparison set is `loci` against its variants. One arm is a known-order check and sets no difficulty: `none` (no memory);
`context` (no memory, no loss) is the reference admission judges solvability by.
It must rank below `loci` with the 95% interval below 0, at calibration and in every `full`. If it does not, no claim stands. At
both calibrations it did (`card.md`; calibration-2, with no arm name visible: −0.234). The retired arms and what each
measured: docs/arms-tested.md.

## Three things kept apart

| What | Where | Costs |
| --- | --- | --- |
| Harness checks: the pipeline works (units, free e2e, `smoke`, the fake-`claude` driver test) | `tests/`, `e2e/`, `field_bench run smoke` | free (smoke's live part $0.19) |
| Benchmark validation: the tasks deserve to be in the suite | this folder: `tasks.json`, `families.json`, `rejections.jsonl`, `card.md` | admission free; calibration once, $10.57 |
| Agent measurement: how arms score | `benchmarks/results/bench/<stamp>-<profile>-<arms>/` (`bench.json`, `report.md`, `report.json`); results are untracked | per profile |

## Which command for which experiment

| I want to know | Run | Wall | Cost | It can conclude |
| --- | --- | --- | --- | --- |
| the pipeline still works | `run smoke --arms loci` (`--allow-paid --budget-usd 2` adds one live Haiku run) | 17 s scripted; 3m13s with the live run | free; live $0.19 | plumbing only |
| which tasks may be measured, after a change to scenes, questions, the scripted agent or the grader | `admit` | 8.5 min for the 40 dev tasks (120 scripted runs, 4 workers); with the 20 held-out tasks about 13 min (estimated: 180 runs) | free | which dev and held-out tasks are solvable, unearned by inaction and discriminating |
| whether a store or code change helps a noisy writer | `run scripted --arms loci,VARIANT.toml` (`--writer ideal` for the old perfect copy) | about 2 min (estimated: 16 tasks) | free | a filter, not uplift: the scripted agent forgets at each loss and writes with noise (ranges off by N(0, 30%) with doubt understated, 20% of words drifted, 20% of refs wrong, 20% of detections unwritten: post-loss memory about 0.13 below the ideal writer) over odometry that drifts 0.02 m per m |
| whether a variant helps a live agent | `run quick --arms loci,VARIANT --allow-paid --budget-usd 15` (the baseline is always played again: both arms fresh) | about 15 min | about $9 for one variant (24 runs at $0.31-0.45) | a difference of about 0.2 post-loss memory at 12 pairs, about 0.15 at 16 (scaled, see Statistics), and no win when confident errors rise |
| the baseline alone, to compare a code change | `run scripted --arms loci` on each revision, then `report NEW --against BASE_OUT --baseline loci` | about 2 min each | free | nothing by itself: one arm plays every task of every look and decides nothing |
| whether a winner holds up | `run full ...` plus the by-hand parts | about 3 h (estimated) | about $150-180 (estimated) | not run yet; needs admitted held-out tasks (`admit` first) |
| how a finished run reads | `report OUT` (a one-arm output: `report NEW --against BASE_OUT --baseline loci`) | seconds | free | rewrites `report.md` and `report.json`; `--against` grades BASE_OUT's runs again first |

For paid runs, pass the organization ID from `claude auth status` with `--org` or set `LOCI_BENCH_ORG`.

Every command is `uv run --group e2e python -m loci_bench.field_bench ...`. The primitive under it is `loci_bench.field_run`
(`plan`, `run`, `grade`: one folder, any dials). Paid runs need `--allow-paid` and `--budget-usd`, `claude auth status` showing
the subscription org, and code that has not changed since the plan (the plan records the revision and a hash of the uncommitted
diff): do not edit tracked files while a paid run is going. A launched session is never retried; a run that never started is
unscored.

```sh
uv run --group e2e python -m loci_bench.field_bench admit
uv run --group e2e python -m loci_bench.field_bench run smoke --arms loci [--allow-paid --budget-usd 2]
uv run --group e2e python -m loci_bench.field_bench run scripted --arms loci,VARIANT.toml
uv run --group e2e python -m loci_bench.field_bench run quick --arms loci,VARIANT --allow-paid --budget-usd 15
uv run --group e2e python -m loci_bench.field_bench report OUT
uv run --group e2e python -m loci_bench.field_bench report NEW --against BASE_OUT --baseline loci             # an output of one arm
```

`--model` and `--effort` change the model (default Haiku 4.5). `--decide reground_share` or `--decide unsure_read_share`
makes that process measure the deciding one (see Statistics). `--writer ideal|noisy` sets the scripted agent's write noise (`scripted`
defaults to `noisy`, every other profile and `admit` to `ideal`; a live harness ignores it). Every profile and `admit` play odometry
drift 0.02 m per metre travelled (`field_run.plan(drift=)`); the arms' prompts already say odometry drifts. For a code change, run `scripted` with `--arms loci` on the base revision and on the
branch, then `report NEW --against BASE_OUT --baseline loci`: an output of one arm pairs that arm's runs with the same arm in
BASE_OUT, and `--baseline` names it (an output with no bench.json has none recorded).

## Admission (`admit`; free)

A **dev task** is a template (`scout_follow`, `fetch_return`, `inspect_rounds`, `trail_patrol`) at a seed 1-10, played 24 steps with
forced losses after 7, 14 and 21: 40 tasks. A **held-out task** is a template at a seed 11-15 (20 tasks), judged by the same rules
and written to `tasks.json` with split `held-out`; the dev tasks alone shape the constant answers and `families.json`, so a held-out
task never changes what the primary counts. `admit` plays each task with the scripted agent (loci without a loss; loci,
`none` and `context` with forced losses: `context` never loses its context) and scores a constant answer offline. A task is **admitted** when all hold:

1. **Solvable.** Every family the primary counts, with at least 2 graded questions, is answered at 0.8 or more by the better
   of two scripted references without a loss (ideal writer: admission judges tasks, not writers): the agent with its whole
   context and no store (the `context` arm), and the agent through loci. Evidence: `reference` (the weakest family, each family
   scored by its better reference), with each reference's own weakest family as `context` and `loci_no_loss`. Neither alone
   gates: on scripted loci alone, loci's misses deleted tasks; on the store-free agent alone, its 3 m count rule (a walker seen
   at three places is three people) deleted every `trail_patrol` and most `scout_follow` tasks (count 0.0-0.3 where loci's
   fusion scored 0.6-1.0). A task the context solves and loci does not is a loci finding. A family with one question is the reference's judgement, not the family's: it is listed as
   `thin_families` in the task's evidence and never gates. Families asked only at fixed steps (`blocked`, `change`) never gate:
   the scripted reference does not answer them.
2. **Unearned by inaction.** The scripted `none` agent after a forced loss scores 0.5 or less, and a leave-one-out constant
   answer scores 0.4 or less on the primary families. The constant is the other dev tasks' median truth (the most common one
   for a choice), from any template, never fitted to the task it judges.
3. **Discriminates.** Scripted loci minus scripted `none` is at least 0.3 on post-loss memory, over at least 6 such questions.

A family whose leave-one-out constant scores 0.5 or more over the dev tasks is **predictable**: it tests no memory and leaves
the primary (`families.json`; today `target_side`, 0.6). Everything else is rejected with its reasons. `tasks.json` and
`families.json` are written by `admit`, never by hand; `rejections.jsonl` is appended by every admission run, so it holds the
history (the last run's rejections are the `admitted: false` rows of `tasks.json`).

**Result (1 October, drift 0.02, best-reference rule, 7 min for 240 scripted runs): 20 of 40 dev tasks admitted** (`fetch_return`
9, `inspect_rounds` 8, `scout_follow` 3, `trail_patrol` 0) **and 11 of 20 held-out** (5, 3, 3, 0). Dev rejections: `solvable` 10
(`scout_follow` 7: neither reference counts the people, 0.0-0.5; `inspect_rounds` 2, `fetch_return` 1), `unearned by inaction` 11
(all 10 `trail_patrol` tasks, whose constant answer scores about half their questions: the loop holds the same things and its path
is about steps x stride every seed, so the template needs more per-seed variety; and one `fetch_return`). No task failed
`discriminates`. Admitted dev tasks: best reference 0.94 (0.80-1.0), the whole context alone 0.73 (0.0-1.0: 7 tasks are solved only
through loci), loci alone 0.87 (0.5-1.0: `fetch_return` seeds 2, 3 and 5 are solved only by the context, loci findings); scripted
loci after a forced loss 0.95 (0.70-1.0), scripted `none` 0.006 (at most 0.07), constant answer 0.17 (at most 0.31), 8-15
post-loss memory questions (12 on average). Earlier rules: 16 of 40 on scripted loci alone, 13 of 40 on the context alone.

Admission found and fixed three defects in its own rules (FINDINGS, 1 October): solvability once took every family and rejected
39 of 40 tasks; a per-template constant fitted to the tasks it judged emptied `trail_patrol`'s primary; the scripted `heard`
answer pooled every radio message's words.

The held-out seeds 11-15 are judged by the same `admit`; `run full` plays the admitted held-out tasks only. Held-out tasks
(sim seeds 11-15, recorded packages) are never tuned on.

## Profiles

| Profile | Tasks | Steps / losses after | Wall / cost | Purpose |
| --- | --- | --- | --- | --- |
| smoke | scripted: 4 templates x seed 1; live Haiku (`--allow-paid`): `fetch_return` seed 1 | 10 / 4, 7 | measured: 17 s scripted; 3m13s and $0.19 with the live run | plumbing only |
| scripted | all admitted dev tasks (16), scripted, noisy writer, drift 0.02 | 24 / 7, 14, 21 | about 2 min, $0 (estimated) | store changes under noisy writes (a filter, not uplift) |
| quick | 12 admitted dev tasks taken round robin across templates (today `scout_follow` 2, `fetch_return` 5, `inspect_rounds` 5), Haiku 4.5, text, auto compaction off, 12 workers, $1 ceiling a run; extension: the rest of the admitted tasks, up to 12 more (today 4) | 24 / 7, 14, 21 | measured at calibration: 29 runs in 18 min, $10.57; a run takes a median 6 min (356 s, at most 491 s) and costs $0.445 (`loci-rule`), $0.333 (`loci-noread`), $0.31 (`none`). One variant against the baseline on 12 tasks, both arms fresh: about 15 min, $9 (derived from the per-run costs, not measured) | the iteration loop |
| full (by hand) | admitted held-out sim tasks (seeds 11-15) at 40 steps with the baseline, the variant and `none`; plus auto compaction, Sonnet 5.5 high, image sim on 2 templates, the 21 recorded packages | 40 / 10, 21, 30 | about 3 h, $150-180 (estimated; not run) | confirm winners; known order |

Only the sim part of `full` is automated (`run full` plays the admitted held-out tasks with the baseline, the variant and `none` and lists the rest as by
hand). Full's losses are 10, 21 and 30, never 20: the scenario's mid-mission ask is at half the steps, and a loss on an ask's step
would open the ask and pause the turn in one packet, which splits the arms. `run` builds every planned task's scenario and refuses a
profile whose loss steps hit a fixed ask (`ask_on_loss`). Quick's losses are announced to the agent (`PAUSE_TEXT`: "Operator: pause
here. End your turn now; you will be told to continue."), the same text in every arm.
The recorded packages (11 ARKit homes, 10 botyard flights, `$LOCI_PACKAGES`, default `~/.loci/benchmarks/loci-packages/v5`) run
through the same step tool; so far only scripted, as plumbing.

**Caveat on quick's second look.** A template with too few admitted tasks lends its slots, and only 16 tasks are admitted, so the
extension adds 4 pairs, not 12: the second look is 16 pairs until more tasks are admitted.

## Outputs

`run` writes `bench.json` (profile, key with the dials incl. drift and writer, code revision, baseline arm, the arms' fingerprints,
the looks, the decisions) and, after every look, `report.md` and `report.json`. The report leads with "decided on N tasks, families
F" for each variant: how many tasks and which question families the deciding measure rested on. What `run` does by the arms it is
given:

- **Two or more arms:** the first is the baseline and is played in this run, beside the variants, every time. Nothing is reused
  from an earlier output: a cached baseline saved about $4 a variant but hid how few tasks decided, and went stale. Look 1 plays
  every arm; the extension plays only the arms still undecided, plus the baseline. An arm's decision freezes at its first stop
  (better, worse, not better, "better (fails the confident-error guardrail)", or inconclusive at the last look) and is never re-taken.
- **One arm:** plays every task of every look in one batch, writes no report and decides nothing: a baseline for
  `report NEW --against BASE_OUT --baseline ARM` (a code change). `--against` grades BASE_OUT's runs again from their journals, so a
  change to the grader applies to both sides.
- **Pairing:** two runs pair only when their `scenario.json` are byte-identical (the same world and questions); a changed scene or
  question leaves the unit unpaired, listed under `missing` with the reason. Runs that did not complete, or whose compactions did not
  match the planned losses (`loss_mismatch`), are listed under `warnings` in the report.

## Statistics (predeclared)

- **Primary:** per task, the mean over the `after_loss#n/family` slots both arms answered of (variant - baseline) on the post-loss
  memory score. The statistic is the mean over tasks with a 95% Student-t interval (the 90% bootstrap sits beside it). One attempt
  per (task, arm). Per-template means sit beside the interval.
- **Which measure decides.** Predeclare it before the run. For a store or code change it is the post-loss memory score above,
  which only an improved memory can move. For a prompt or doc arm (the effect acts on whether the agent goes back to its memory)
  it is one of two process measures, each judged per task with the same 95% Student-t interval and stop rule and shown beside the
  primary in every report: the **re-ground share** (the share of the run's losses after which the agent read its memory, loci or
  notes, before its next step, arm minus baseline, over all three losses; about 36 events an arm at a look; the McNemar test below
  reads only the first) and the **unsure-read share** (the share of the run's moments of doubt followed by a memory read before or
  within its next step: a `scout_follow` target lost for 2 or more steps, a `go` that is blocked or stops short, a goal changed by
  radio; arm minus baseline, over the tasks where both arms met a moment of doubt, so its `n` is smaller). `--decide reground_share`
  or `--decide unsure_read_share` makes the loop extend and freeze on it.
- **Confident-error guardrail (every verdict).** A variant is "better" only if its paired `confidently_wrong` (the share of answers
  that claimed a precision the truth missed, arm minus baseline over the tasks, point estimate) rose by no more than 0.05. Otherwise
  the verdict is "better (fails the confident-error guardrail)": a stop, not a win. It rides the primary, the re-ground share and the
  unsure-read share alike, and the report prints it for each. Before this, a variant that got closer on average by being surer and
  wrong more often counted as better, and one that said "unknown" where it truly could not know counted as worse.
- **Quick's two looks:** the first look is 3 admitted tasks per template (12 pairs with four templates), the second 3 more (24; 16
  today, see the caveat above). At the first look stop if the 95% interval excludes 0 (better or worse), or stop "not better" if the
  one-sided 90% upper bound is below +0.05. Otherwise run the extension, then decide or report "inconclusive at quick". Two looks at
  5% give an overall type I error of about 8%; every quick report says so. Look sizes come from one place (`look_sizes`: tasks per
  template times the number of templates), so a fifth template moves both looks. Scripted, smoke and full have a single look: the
  report says "Difference over N pairs", the interval alone decides at 5%, and nothing is called quick's stop rule.
- **Anchors and inert families:** a task where both arms score at or above 0.95, or at or below 0.05, is an anchor: labelled and
  left out of the statistics (none at calibration). A family every arm answers at 0.95 or above is inert: dropped from the primary
  and listed. Predictable families (admission) are dropped the same way.
- **Secondary:** re-ground rate (exact McNemar on the first loss: a `recall` within 3 calls after a compaction), reads after the
  loss, confidently wrong, dollars, seconds; coverage by question family per arm (the share of answers whose 95% interval held the
  truth); and the loci arm's **writes** from the transcript (`remember_calls`, `things_per_remember`, `new_share`, `recall_calls`,
  `map_calls`, `refused`). The old convergence measure, which opened the place, is gone.
- **Failed runs:** never relaunched; a run that never started is unscored; a started one counts what it answered, and its gaps are
  listed under `missing` (never as 0), with the run itself under `warnings` when it did not complete or its compactions did not
  match the planned losses. An arm that ends early therefore loses slots without penalty: read the warnings.
- **Resolution, measured at calibration:** the SD of the paired task difference is about 0.19 (`loci-noread` against `loci-rule`,
  10 tasks) and 0.24 (`none`, 9 tasks). At 80% power that is an effect of about 0.17-0.22 at 12 pairs and about 0.12-0.15 at 24;
  at today's second look of 16 pairs about 0.15-0.19 (resolution about 0.15, scaled from the same SDs, not measured). Quick settles large design questions (the
  plan's P1 saw loci to loci-rule +0.17, notes to loci-rule +0.38, n = 1 each), not 0.05-level tuning. The SD comes from two
  contrasts of 9-10 tasks on two templates; it is an estimate, and run-to-run noise is inside it (one attempt per pair).

## The VSI tier (a sibling runner: `vsi_bench`; plan `benchmarks/missions/vsi-tier-plan.md`)

`field_bench` plays simulated tasks. The VSI tier plays Claude Code plus loci on a frozen subset of VSI-Bench's real rooms:
each video is a robot stream of 32 keyframes (image perception, no pose for the video-only scenes), the context is cut after
keyframes 7, 15, 23 and 30, and the video's VSI questions are asked after the last loss, in chunks of 12. It reuses field_run, the
session, the arms and the grader unchanged; a VSI row is scored by VSI-Bench's official rule (`vsi_score`, picked by `question_score`), while
loci's own missions keep `mission_score`'s strict rule (SpatiotemporalBench's). The subset is
`benchmarks/vsi/subset.json` (debiased questions only; 14 videos and 158 questions: the 8 posed ARKitScenes homes, and ScanNet and
ScanNet++ videos asked only counting and first-appearance order; 12 dev videos and 2 held-out; the primary is the 53 core
questions, the rest are reported beside it, and every excluded type has its reason in the file).

**The command: Haiku at effort high plus loci on the dev subset (12 videos, one arm).**

```sh
claude auth status        # set LOCI_BENCH_ORG to the organization ID for the intended subscription
uv run --group e2e --group vsi python -m loci_bench.vsi_bench run vsi-run --arms loci \
    --model claude-haiku-5-5 --effort high --allow-paid --budget-usd 20
```

Wall about 15 minutes with 12 workers (estimated: 12 sessions at once, not yet measured live); cost about $6-12 for the one arm
(estimated from the plan's $0.5-1 a run; each run carries a $1.5 ceiling). The budget must cover the ceilings of the sessions that run
at once (12 x $1.5 = $18) or launches wait for earlier ones to settle: slower, not cheaper. The model: the installed Claude Code
(2.1.284) knows Haiku 4.5 only (`haiku` -> `claude-haiku-4-5-20251001`, no effort setting; `harness.check_effort` refuses an effort for
it).
- **What the probe showed** (16 October, one word, $0.366 by the CLI's count): `claude-haiku-5-5` launches through it. The CLI prints
  `[claude-code:unrecognized_model]`, the reply comes from `claude-haiku-5-5`, and the harness skips the warning line.
- **Unverified:** whether `--effort high` reaches the model, and whether the CLI prices an unrecognized model right. The budget reads
  its `total_cost_usd`.
- **Before the first run:** run `claude update`, and read that run's cost before trusting the estimates above.
- **Fallback:** if the id is ever rejected, runs fail at launch (a launched session is never retried); use
  `--model claude-haiku-4-5 --effort default`.

**The known order and the in-context reference** (`none` must rank below `loci`; `context` is `none` with no
loss, all 32 keyframes in context, the same rows asked at the end):

```sh
uv run --group e2e --group vsi python -m loci_bench.vsi_bench run vsi-run --arms loci,none,context \
    --model claude-haiku-5-5 --effort high --allow-paid --budget-usd 40
```

| I want | Command (after `uv run --group e2e --group vsi python -m loci_bench.vsi_bench`) | Wall | Cost |
| --- | --- | --- | --- |
| the pipeline wired (1 posed home, 1 ScanNet and 1 ScanNet++ video; every arm) | `run vsi-smoke --arms loci,none,context` | 40 s | free (a blind scripted agent: plumbing only) |
| what a paid run would launch | `run vsi-run --arms loci,context --dry-run` | seconds | free (plans and prints each invocation) |
| the packages, built ahead (to `--packages`, default `~/.loci/benchmarks/loci-packages/vsi-v1`) | `build --split all` | 35 s | free |
| only the core questions | add `--core-only` (videos with no core question drop out) | shorter | less |
| the held-out videos (never tuned on) | `--split held-out` (or `all`) | | |
| a finished run again | `report OUT` | seconds | free |

Other free checks: `python -m loci_bench.vsi_subset wide|show` (the wide sweep derived from the frozen subset, and the subset; `t0.json`
is the record of the T0 evidence that froze it), `uv run --group e2e --group vsi --group dev pytest e2e/test_vsi_loop.py` (the subset
against the local VSI-Bench and the scripted smoke; skipped without it). Paid runs need `--allow-paid` and `--budget-usd`, `claude auth status` showing the subscription org
(before any paid `claude -p` run: a nested CLI bills its stored-login org), and code that has not changed since the plan. OUT
(default `benchmarks/results/vsi/<stamp>-vsi-run/`) holds `loop/` and `context/` (field_run plans: runs, journals, grades) and
`report.md` / `report.json`: per arm the core, extended and all scores (micro; macro as the mean of the types present, with the
types listed; a 95% bootstrap over videos), calibration and cost per question; paired differences per video with 95% t intervals
(`arm - baseline`, `arm - none`, `context - arm`); the known-order check ("inconclusive: extend to 24 videos" is not a failure: with
a median of 2 core questions a video the resolution of 12 videos is coarse); anchors counted, not dropped; and the
leave-one-scene-out constant as the floor reference. No change is adopted on VSI evidence alone: field_bench decides.
