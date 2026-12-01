# Field benchmark: does an agent answer from memory after it loses its context?

The field benchmark tests what a coding agent remembers after a context reset. A scripted controller or a live agent takes a simulated robot through a mission. The robot’s camera, pose and task updates reach each comparison arm. Questions after the reset are graded against the simulator. The primary measure is the post-loss memory score.

Run these commands from the repository root.

```sh
uv run --group e2e python -m loci_bench.field_bench run smoke --arms loci
uv run --group e2e python -m loci_bench.field_bench admit
uv run --group e2e python -m loci_bench.field_bench run scripted --arms loci,tape
uv run --group e2e python -m loci_bench.field_bench report OUT
```

The smoke and scripted runs are model-free. Admission checks whether scripted reference agents can solve a task and records the eligible questions. The field data lives in [tasks.json](tasks.json), [families.json](families.json) and [rejections.jsonl](rejections.jsonl).

For a paired live run, replace `VARIANT` with the name or TOML path of the other arm and `ID` with the organization from `claude auth status`.

```sh
uv run --group e2e python -m loci_bench.field_bench run quick --arms loci,VARIANT --allow-paid --budget-usd 15 --org ID
```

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

[Benchmark arms and dataset setup](../README.md) · [VSI replay](../vsi/README.md)
