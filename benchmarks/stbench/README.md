# loci on SpatiotemporalBench

SpatiotemporalBench (`LOCI_STBENCH`) measures an agent's spatio-temporal memory on rendered robot jobs:
a vacuum and a helper in an apartment, an AMR in a warehouse, a drone downtown. Its reference agent is a Codex or Claude model that
remembers with its own context. This folder runs the same agent, model and effort with loci as its memory, so the
benchmark's `eval compare` against the reference rows measures what loci adds (one lever: the agent, with memory `loci`
against none).

**An arm is one MCP server, and a feed that keeps the frames it was served.** The benchmark's `--memory SPEC` starts the arm's memory beside
its two tools, on the case's own store. The memory's server instructions (loci's `contract.core`; tape's own) are all the agent is told of
it; the benchmark's messages, system prompt and base instructions stay the reference agent's, byte for byte. There is no carried record and
no prompt file. The SPEC's `sense` is the frames feed (`frames_feed.py`): as the benchmark serves each frame it copies the image to
`{store}-frames/k<n>.jpg` (the label the header shows) and indexes it by the header's clock (`loci_bench.frame_log`), answers `{}`, and
writes nothing the model reads. A frame is on disk only once it has been served.

**The loci arm is two servers on one store (stage 1b, AFTER-THE-KILL-RULE.md §10).** The loop records and the agent annotates. With
`--record {store}` the feed starts its own `loci serve {store} --files {store}-frames --producer loop` at `start` (before the benchmark
starts the agent's server, for Codex and Claude alike, so the loop's server makes the store and the agent's opens it), states the robot's
body and camera once from the start message (the fields of view from the camera's intrinsics, the mount from `robot.json`), and at each
`observe`, after the copy, calls `remember {files: ["k<n>.<ext>"], time: <the header's clock>, pose: {x, y, z, yaw_deg}}` and answers `{}`
only when the call has returned: a look exists when the model has its frame and never before (a frame whose pitch is not the setup's carries
that pitch as `mounts`). A call loci refuses ends the feed non-zero with loci's message, which the benchmark journals as the transport
failure `memory`. The agent's server, `loci serve {store} --recorded`, offers the lean `remember` (`look` required, no recording fields),
`recall`, `view` and `forget`; its `remember` calls are its writes in the journal (`stbench_journal.is_record`).

| Arm | What the SPEC serves | What the agent can do with the frames |
| --- | --- | --- |
| `none` | no SPEC: the reference agent, unchanged | nothing: it has no tool that reads a file |
| `loci` | `loci serve {store} --recorded --model {model}`, the feed with `--record {store}` | `remember` what it judges about a look it names (`look`), `recall looks` to find a frame, `view` to see it again |
| `loci-s1` | `loci serve {store} --files {store}-frames --model {model}`, the plain feed (stage 1, to rerun it) | `remember` every frame with its pose (`files`), `recall looks`, `view` |
| `tape` | `python -m loci_bench.tape serve {store} --frames {store}-frames` | `frames` by label or time, `notes` |

```sh
uv run python benchmarks/stbench/spec.py SPEC.json [--arm loci|loci-s1|tape]
cd <a SpatiotemporalBench checkout whose --memory SPEC takes no prompt: branch claude/memory-prompt-optional>
uv run stbench eval claude:sonnet --data DATA --select length=short --select length=medium --reasoning medium --memory SPEC.json --out OUT
uv run stbench eval codex:gpt-6.1-sol --data DATA --select length=short --select length=medium --reasoning medium --memory SPEC.json --out OUT
uv run stbench eval compare REFERENCE_ROWS OUT     # the reference rows of the same compile, model and effort
```

The store is the agent's state (`state_bytes`, which now also counts the frames folder beside it), kept beside each case as
`loci-store` or `tape-store` (the frames are not kept); nothing carries over between cases. The frames folder is a sibling of the store
that holds only frames the model has already been served, so the benchmark's rule that a memory server reads nothing beyond its store
holds in spirit: the held-out truth is not in it.

**Earlier loci rows are not comparable.** Rows from before 18 October 2026 ran a different arm: a feed that wrote each frame
into the store, the records carried on `next_frame`, and the one-line prompt `memory.md`, over the old claim and view tools
(docs/arms-tested.md; FINDINGS.md). Compare a new row against the reference rows, not against those.

## Checks

- `e2e/test_stbench_plug.py` is the free plumbing check: the benchmark's own fake Claude drives the real 1b arm (the feed recording through
  its own `loci serve`, the agent's `loci serve --recorded`), stage 1's `loci-s1` and the real tape server, through the benchmark's runner on
  two short cases (no model, nothing paid). `e2e/test_stbench_feed_record.py` drives the feed's record mode against the real `loci serve`.
  It asserts that no call is refused, the server's
  instructions are the memory's own, the system prompt is the reference's, each frame the model is shown is there for the memory
  and comes back through `view` or `frames` as the very bytes served, tape holds exactly the frames served so far at every call, and the
  kept stores hold what was written. It is skipped unless `LOCI_STBENCH` (a checkout with the prompt-optional change) and
  `LOCI_STBENCH_DATA` (a release root compatible with it) exist; the defaults are in the test's docstring. Run it only when the
  benchmark checkout is not being edited.
- `e2e/test_stbench_families.py` replays four dev cases that between them hold all eleven question families through the feed into a
  real `loci serve` and the tape server, and finds every question's evidence frames again by the time the header showed them (`recall
  looks` then `view`; `frames`), each byte for byte. `uv run --group e2e python e2e/stb_replay.py` prints, per family, how many were found.
- `benchmarks/tests/test_stbench_spec.py` pins the SPECs, `test_frames_feed.py` the feed, `test_tape.py` the tape server and
  `test_stbench_readers.py` the readers below.

## Readers of a finished run (free, never while it is live; none writes to it)

- `usage.py RUN [REFERENCE_RUN] [--detail]`: how the agent used loci: `remember` calls a frame by third of a case, things a
  record, kinds, handles reused against new, things placed with a doubt, `recall` calls by form, loci's calls before each
  answer by family, its refusals, and tokens and wall time against the reference.
- `arms.py REFERENCE_RUN --data DATA NAME=RUN ... [--pairs X:Y]`: arms against each other on one fixed set of memory
  questions (those whose evidence the reference's compactions removed), paired per question with 95% t intervals.
- `compaction.py REFERENCE_RUN LOCI_RUN --data DATA`: memory questions split by whether a compaction removed their
  evidence before they were asked, scored side by side, and loci's use before and after the first compaction.

`loci_bench.stbench_journal` names the journal and summary files of either provider and the readers' names for loci's calls.
