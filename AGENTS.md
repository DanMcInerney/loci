# loci

The long-term spatio-temporal memory an agent uses while it perceives through a robot's sensors. Read VISION.md first:
it says what loci is and is not, and what to test. Then read README.md, LEDGER-AND-MENTAL-MAP.md (the design of this version:
looks, annotations, beliefs and the mental map; §3.1 is the exact contract; stage 1 was built on 19 October 2026), PLUG-AND-PLAY.md
and BUILD-PLAN.md (the design before it, whose belief rules still hold), DESIGN.md (the modules, their owners and where a feature plugs in) and STORE.md (§1 and §12: the
rules and every decision; §2-§11 describe the store before 18 October 2026) before changing anything. docs/ is for agents using
loci: terse contracts, no narrative.

## Commands

```sh
uv sync --group dev --group e2e --group vsi
uv run pytest -q          # units: tests/ and benchmarks/tests, model-free, parallel by default, ~40 s; must stay green
uv run ruff check src tests e2e benchmarks
uv run loci describe      # the tools and the core, for agents
uv run loci describe --markdown > docs/reference.md               # regenerate after changing a tool, a claim or an error
uv run loci describe --hooks [SERVER]                              # the compaction hooks for Claude Code's settings or Codex's hooks.json, as JSON
uv run loci serve PLACE [--files DIR] [--model M]                  # the MCP server (stdio); makes PLACE when missing
uv run loci serve PLACE --recorded [--model M]                     # the agent's server when the loop records the looks (stage 1b)
uv run loci explore PLACE [--port 8765] [--no-open]                # the place's mental map in 3D in the browser, read-only, for people
uv run loci view PLACE '{"map": true}' --out DIR                   # the map picture (three panels, one PNG) or an old look's files, written to DIR
uv run loci check PLACE [--json]                                   # every stored file against its hash, read-only; exit code 1 when one is damaged or missing
uv run --group e2e --group dev pytest e2e -q -n 12                    # free e2e contracts, about 1 min at -n 12 (never --dist loadscope)
uv run --group e2e python -m loci_bench.field_bench admit              # free, ~8 min: which dev tasks may be measured
uv run --group e2e python -m loci_bench.field_bench run smoke --arms loci   # free scripted plumbing check, ~20 s (also --arms tape)
uv run --group e2e python -m loci_bench.field_bench run scripted --arms loci,VARIANT.toml   # free store or code experiment
uv run --group e2e python -m loci_bench.field_bench run quick --arms loci,VARIANT --allow-paid --budget-usd 15 --org ID   # live, paid: ~15 min, ~$9
uv run --group e2e python -m loci_bench.field_bench report OUT [--against BASE_OUT]
uv run --group e2e --group vsi python -m loci_bench.scoreboard --write   # benchmarks/scoreboard.md from benchmarks/runs.toml
```

## Rules

- For paid Claude benchmarks, set `LOCI_BENCH_ORG` to the organization from `claude auth status` or pass it with `--org`.
- After a benchmark run (VSI-Bench, SpatiotemporalBench), add its output folder to benchmarks/runs.toml and regenerate the
  scoreboard: every run's scores, tokens, time and cost in one table.
- After any experiment, test run or research that changes what we know, add an entry to FINDINGS.md's log (newest
  first), failures included, and bring its "Where things stand" up to date. A new test or benchmark goes in TESTING.md.
- The long tests (400-keyframe flights: long-flight T0 and the paid length sweep) run only on explicit request: never as a
  routine check, a follow-up, or a measurement of a change. The tools refuse a package over 100 keyframes without `--long`.
- Every design question is settled by three rules, in order: future-proof, simple, elegant (STORE.md, top). Record new
  decisions in STORE.md §12 with the rule that decided them.
- Three layers: evidence (kept forever) → claims (append-only, two time axes, attributed) → beliefs (derived,
  disposable). Nothing derived is ever written into the record, and the record is never edited: `ledger.py`'s triggers
  refuse UPDATE and DELETE. Corrections are new claims (`forget` writes `loci.retract`).
- The record is plain evidence files plus `ledger.sqlite`. Anything faster is a cache that can be deleted and rebuilt.
  Everything under `src/loci` uses only the standard library at module level; `mcp` and `anyio` are imported inside the
  server, and `mcp` is an optional extra.
- Two writers on one place, both over MCP (stage 1b, AFTER-THE-KILL-RULE.md): the robot's loop records each look (the sensor files
  of one dump as evidence, kept byte for byte, with its time, the pose it reports and the sensors' `setup`, and, when it knows the agent's context restarted, `context: "began"`) through its own
  `loci serve PLACE --files DIR --producer loop`; the agent annotates looks through `loci serve PLACE --recorded` (`remember` with
  `look` required and no recording fields; `forget` writes claims). The agent writes only what differs from its memory: a look with nothing new needs no call, and `still` says a stretch of looks matched (PAY-PER-CHANGE.md). A robot whose loop reports no pose can still have the agent write
  its looks (the default role). Every call is one run, all or nothing, attributed to its server's producer. Values are stored as their writer said them (the loop's looks, the agent's annotations); relative positions, lat/lon and defaults are resolved when loci
  answers. A call's slips with one reading (a `request_id`, a `sigma_m` beside `at`, a `note` on a thing) are rewritten first
  into the canonical form (`canonical.py`) and the reply names each kind once a session (`data.normalized` lists every one); the
  claims hold the canonical form, the original call nowhere.
- The interface mirrors the layers: `remember` (a look's evidence and its claims), `forget` (claims), `recall` (beliefs, as
  numbers) and `view` (a look's files back as stored, or the map drawn), the same in Python, the CLI and MCP (`server.py`); the recorded role is `loci serve --recorded` (or `loci.open(..., recorded=True)`), the CLI's other commands are the default role's. The agent
  gets a drawn map on request (`view map=true`: three orthographic panels of the same beliefs, never a render from an arbitrary pose); a
  person reads the same beliefs in 3D with `loci explore PLACE` (read-only). Whatever a reply prints to name something
  (a thing's handle, a name, a look's file) is accepted back as an id.
- loci's instructions are general. The core text (`contract.core`) alone teaches loci: no benchmark, arm or step header adds loci
  usage guidance, and the agent judges what matters from its own task. The optional host hooks are loci's own words too: `hooks.py`
  holds what a compaction's summary should leave to the memory, and the brief that follows it, the attached server answers them, and
  no benchmark or harness writes a hook's text.
- Errors are `LociError(code, message, where, allowed)`: say where, what is wrong and what is allowed.
- One concept per module, one owner per concept, modules well under 500 lines (`tests/test_architecture.py`, which also covers
  `benchmarks/loci_bench`). DESIGN.md says who owns what and where a new feature plugs in: extend the owner instead of adding a copy.
- The agent perceives, judges identity, decides what matters and plans. loci remembers, fuses and answers.
- loci is a memory store, not a sensor-processing library (STORE §12, 17 and 18 October 2026). It reasons over what the agent
  stated: positions with their doubt, sizes, states, relations. The pixel geometry, tracker, producers and toolbox were deleted
  on 18 October; depth, pose, detection and calibration models are separate tools, and the agent writes what they tell it (the
  former `addons/vision` and `addons/toolbox` are frozen in the separate `loci-perception` repository). No new tuned constants
  in the core without a win in the worlds (`e2e/test_worlds.py`) or the agent's loop.
  Experiments measure the agent-and-loci loop on a mission over time, with and without loci (VISION.md §8). Never grade
  loci's own identification, the agent's control skill, or recall against a dataset's label list.
- Benchmarks live in `benchmarks/loci_bench` and talk to loci only through `loci serve` (stdio MCP): nothing there imports `loci`,
  and `src/loci` never imports `loci_bench` (`benchmarks/tests/test_boundary.py`). A benchmark's arms are `loci` (the loop
  records each look through its own `loci serve`, the agent annotates through `loci serve --recorded`, beside the benchmark's own
  tools), `tape` (the frames the agent was served kept on disk, plus one notes file: the fair "frames
  plus notes" baseline, `loci_bench.tape`), `none` and `context` (no loss); they differ only in which memory is attached.
- `e2e` is the contract, and the acceptance bar: a change is done when `pytest e2e` is green. It runs synthetic worlds with a
  scripted noisy agent against a real `loci serve`, the plug checks, the field loop, the VSI and SpatiotemporalBench plumbing.
  Tests use scripted agents and fakes and never download models or call paid services. A free e2e check guards a contract; a
  statistic swept over seeds is a measurement and runs as a script or in the benchmark.
- Units (`tests/`) guard the laws and boundaries e2e reaches poorly: schemas and tool texts, the record's triggers and in-force rules,
  fusion, decay and geometry laws, the explorer's JSON, the CLI and MCP wiring, creation races. The belief laws reach beliefs only
  through `tests/beliefs_kit.py` (`derive.derive` + `questions.answer`), the one seam, so an internal move changes at most the kit.
  A unit test that pins an internal a refactor removes is deleted with it, or rewritten when its law survives and only its import
  moved; a failing unit whose law looks right is reported, never loosened.
- Live runs go through `field_bench` (benchmarks/field/README.md): a task is measured only once admission shows
  the scripted agent solves it, `smoke` runs before `quick`, and `none` must rank below `loci` or no claim stands. Paid runs need
  `--allow-paid` and `--budget-usd`, never relaunch a started session, and refuse code that changed since their plan: do
  not edit tracked files while one runs. A scenario the scripted agent cannot answer through loci is a loci finding, not an agent's.
  Report results as they are.
