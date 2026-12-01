# Running loci against a benchmark

`loci_bench` measures an agent on a mission with and without loci. It is a separate package (the `loci-bench` member of the repository's
uv workspace) that talks to loci only through `loci serve`, over stdio MCP: nothing in it imports `loci`, and `src/loci` never imports it
(`benchmarks/tests/test_boundary.py`). loci's own instructions, the core text, are all the agent is told about loci; no benchmark adds loci text.

Each benchmark owns its cases, its protocol (what the agent sees, and when) and its scoring. The glue does two things: it attaches
loci beside the benchmark's own tools, and it reads the results. The scripted checks are free. For a paid field or VSI run, supply
`--allow-paid`, a dollar budget and the Claude subscription orgId from `claude auth status` (`--org ID` or `LOCI_BENCH_ORG`).

The [scoreboard](scoreboard.md) records scores, tokens, time and cost. Its [registry](runs.toml) resolves relative paths from the
registry's own directory. Raw run folders are external inputs. To regenerate the published tables, place those folders under
`benchmarks/results/` at their registered paths. To build a scoreboard for your own outputs, pass `--registry FILE` to
`python -m loci_bench.scoreboard`. By default it prints a preview including missing rows. `--write` saves the table beside the registry when all registered outputs are available. After adding a run to the repository's registry, regenerate
(`uv run --group e2e --group vsi python -m loci_bench.scoreboard --write`).

## Layout

```
benchmarks/
  pyproject.toml     loci-bench: numpy, pillow, scipy, mcp; extras sim (MuJoCo) and vsi (PyAV)
  loci_bench/        the glue, flat: field_* (session, driver, runner, bench, scripted agents, graders, reports, the MuJoCo simulator),
                     vsi_* (data, packages, runner, report), mission_*, tape and frame_log (the tape arm's memory and the frames index),
                     stbench_journal, scoreboard, errors, stamps
  arms/              the arms: loci.toml, tape.toml, none.toml, context.toml
  field/             the field benchmark's data and README: tasks.json, families.json, rejections.jsonl, card.md
  vsi/               the VSI tier's frozen subsets
  stbench/           SpatiotemporalBench: the loci and tape SPECs, the frames feed, and the readers of finished runs
  tests/             unit tests of the glue (model-free), with package-mini, a tiny mission package
  missions/ reports/ older notes and archived reports that FINDINGS cites (history)
  runs.toml scoreboard.md results/ (untracked output of field_bench and vsi_bench)
```

## Arms

Four TOML files of `name`, `loci`, `tape` and `loss`. They differ in one thing, which memory is attached; the prompts are one text, and none
names loci or tape. Every frame the benchmark serves is written under the label its packet or header shows (the glue changes nothing any
arm sees), where only an arm with a tool that opens the folder can reach it.

| Arm | Memory attached | Context lost at the forced pauses |
| --- | --- | --- |
| `loci` | `loci serve <neutral>/place --recorded` as a second MCP server: `remember` (to annotate a look), `recall`, `view`, `forget`; the field server records each look through its own `loci serve --producer loop` on the same place | yes |
| `tape` | `loci_bench.tape` over the same folders: `frames` (the stored frames by label or time) and `notes` (one text file), the fair "frames on disk plus notes" baseline | yes |
| `none` | no | yes |
| `context` | no | no: the in-context reference |

`none` must rank below `loci`, or no claim stands; `loci` must beat `tape` on the decisive set (LEDGER-AND-MENTAL-MAP §7). SpatiotemporalBench's
`loci` (stage 1b: the feed records each frame as the loop, the agent annotates), `loci-s1` (stage 1, the agent writes every look) and `tape` arms are
the benchmark's `--memory SPEC` (stbench/spec.py), each with the frames feed as `sense`; `none` is the same agent with no SPEC. The scripted agent plays `tape` as plumbing (it answers as `none` does): the paid experiment is what a model does with it.

## The field missions

A simulated robot (MuJoCo) with a robot I/O server of two tools, `step` and `report`; the agent's context is cut after fixed steps and
the operator then asks questions whose answers need what the robot saw. The score is post-loss memory against simulator truth. Admission,
profiles, statistics and every command: [field/README.md](field/README.md).

**The world is happening now.** A live agent copies a packet's `time` into `remember` and then calls `recall` without `as_of`, which
loci reads at the wall clock. So a run's clock is anchored to the wall clock when the run is prepared (`run.json`'s `anchor`, to the
second): a packet's `time` is the anchor plus `t_s`, and a replayed package (ARKit homes, botyard flights, VSI videos) is shifted so its
first keyframe is at the anchor and the rest keep their offsets. `t_s`, the questions and every grading input are untouched, so grading is
deterministic; tests pass a fixed anchor to keep `time` reproducible. The scripted agent always passes `as_of`, which is why only
`e2e/test_field_loop.py` (a `recall` without `as_of` after the last step) can see a clock in the past.

```sh
uv run --group e2e python -m loci_bench.field_bench run smoke --arms loci       # free, scripted, ~20 s: plumbing only
uv run --group e2e python -m loci_bench.field_bench admit                       # free, ~8 min: which tasks may be measured
uv run --group e2e python -m loci_bench.field_bench run quick --arms loci,VARIANT --allow-paid --budget-usd 15 --org ID   # paid
uv run --group e2e python -m loci_bench.field_bench report OUT
```

## VSI-Bench

The VSI tier replays each VSI-Bench video as a robot's sensor stream: 32 keyframes, one per step, with no pose. It forces context losses
after keyframes 7, 15, 23 and 30, then asks VSI's own questions verbatim. Scores use VSI-Bench's official rules, and a free check
compares the scorer with VSI's own code. The runner reads `test.jsonl`, `pruned_ids.txt` and `<dataset>/<scene_name>.mp4` from
`LOCI_VSI_DATA` (default `~/.loci/benchmarks/VSI-Bench`). The official scoring check looks for the evaluation checkout at
`LOCI_VSI_EVAL` (default `~/.loci/benchmarks/VSI-Bench-eval`). Posed home packages come from `LOCI_PACKAGES`
(default `~/.loci/benchmarks/loci-packages/v5`). `--data` and `--homes` override those inputs for a run.

```sh
uv run --group e2e --group vsi python -m loci_bench.vsi_bench build                       # packages, into ~/.loci/benchmarks/loci-packages/vsi-v1
uv run --group e2e --group vsi python -m loci_bench.vsi_bench run vsi-smoke --arms loci,none,context   # free, scripted
uv run --group e2e --group vsi python -m loci_bench.vsi_bench run vsi-run --arms loci,none,context \
    --model claude-haiku-5-5 --effort high --allow-paid --budget-usd 30 --org ID           # paid
uv run --group e2e --group vsi python -m loci_bench.vsi_bench report OUT
```

- **This is not VSI-Bench's official setup.** The official one shows all frames at once, one question per call, so these numbers cannot
  be compared with its leaderboard.
- **The footage is non-commercial** (ScanNet, ScanNet++, ARKitScenes terms). It stays out of the repo.
- Data and commands: [vsi/README.md](vsi/README.md); the plan: [missions/vsi-tier-plan.md](missions/vsi-tier-plan.md).

## SpatiotemporalBench

SpatiotemporalBench runs its own Codex or Claude Code reference agent. The free integration tests read the checkout from
`LOCI_STBENCH` (default `~/.loci/benchmarks/SpatiotemporalBench`) and release data from `LOCI_STBENCH_DATA`
(default `~/.loci/benchmarks/release-060`). [Benchmark repository](https://github.com/DanMcInerney/SpatiotemporalBench).

`--memory SPEC` starts `loci serve` on each case's own store beside the agent's tools; loci's core is the only text about loci.
The benchmark checkout needs the prompt-optional change (branch `claude/memory-prompt-optional`). Details, and the readers of finished
runs: [stbench/README.md](stbench/README.md).

```sh
uv run python benchmarks/stbench/spec.py SPEC.json
uv run stbench eval claude:sonnet --data DATA --select length=short --reasoning medium --memory SPEC.json --out OUT    # in the benchmark checkout
uv run stbench eval compare REFERENCE_ROWS OUT
```

Earlier loci rows (carry, sense, `memory.md`, the old claim and view tools) ran a different arm and are not comparable with a serve-only
row (docs/arms-tested.md; FINDINGS.md).

The frames the benchmark serves carry its own clock: each episode's `start_clock` is a seeded date in 2026, 07:00 to 10:00, local time with
no time zone (`stbench/generate.py`). That is the benchmark's, not the glue's (the arm is `loci serve` and nothing else), and it is not
changed here: those times are days to months before the wall clock, and loci refuses a time without a zone, so an agent must add one when it
copies a frame's clock into `remember`, and a `recall` without `as_of` reads that memory as old.

## Free checks

```sh
uv run pytest -q                                                   # includes benchmarks/tests (the glue's unit tests, the boundary test)
uv run --group e2e --group dev pytest e2e -q -n 12                 # the field loop (test_field_loop), the VSI loop, the SpatiotemporalBench plumbing
```

Output folders (`benchmarks/results/`, `benchmarks/runs/`) are untracked. A paid run refuses code that changed since its plan: do not edit
tracked files while one runs.
