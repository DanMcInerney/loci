# Memory arms tested

*History: this page describes the arms before 18 October 2026 (the old store, tag `pre-plug-and-play`). Today's arms are `loci`, `none` and `context`, and loci's tools are `remember`, `recall`, `forget` and `attach`: see benchmarks/README.md.*

loci has one memory arm. loci's core (`memory_guide.core`) is the server's instructions, and the agent's record of what it
just saw rides its next loop call, so writing costs no request of its own ("free writes"). SpatiotemporalBench calls it
arm C (`e2e/bench/stbench/spec.py`). The field and VSI benchmarks call it `loci` (its arm file is in `e2e/field_arms/`).

The arms below were tried on the way and removed on 17 October 2026 (STORE §12). They are in git history at 2d7da6f. Runs
recorded before then keep their arms' names. Details and intervals are in FINDINGS.md, by date.

## SpatiotemporalBench

Measured with `gpt-6.1-sol` medium on Codex, with compaction forced at 50k tokens (15-16 October). Tokens are input tokens
against sol alone.

| Arm | What it was | Measured |
| --- | --- | --- |
| A | the guide: `guide.md` in the base instructions, `instructions.txt` as the server's; the agent writes with `claim` | 1.41-1.42x tokens; the memory reference for B and C |
| B | the core as the server's instructions, `conventions.md` as the prompt; writes with `claim` | 1.28x; memory against A +0.056 [−0.073, +0.185] on 64 fixed questions |
| **C (kept)** | B, with the record carried in `next_frame` (SPEC key `carry`) | 1.17-1.20x (1.14x cost-weighted); memory against A +0.008; uncompacted, at or above B on 2 of 3 maps |

Arm C on Claude Code, 42 cases at 0.11, no compaction, headline against no memory (17 October; the minus sign means loci
scored lower; FINDINGS, 17 October, late night, "loci on SpatiotemporalBench 0.11 under Claude Code"):

| Model | apartment | downtown | warehouse |
| --- | --- | --- | --- |
| Sonnet 5.5 medium | −0.078 | −0.153 [−0.271, −0.053] | −0.374 |
| Opus 5.5 medium | −0.019 | −0.066 [−0.127, −0.005] | +0.129 |

Four Opus cases were voided: Opus called `claim` under the benchmark server's name (`mcp__stbench__claim`).

### SpatiotemporalBench's `conventions.md` (retired 18 October)

Arm C's prompt until 18 October: the map frame, "Record a person or vehicle (and the frames where one comes nearest)", and
answer rules for places, offsets (`from_camera.nearest`), lists within a distance, closest approach, corridors and times. It
was loci text written for one benchmark's questions, so it went: loci teaches through the core alone, and the prompt the SPEC
requires is now `memory.md`, one line that names loci (STORE §12, 18 October).

What the log review found under it (Claude Code, medium, 42 cases):
- **Sonnet recorded almost only people** (92% of its things) and carried no record in 5,666 frame pulls; 16 of 42 cases wrote
  nothing. Its `clear_path` answers fell against the reference (−0.139 [−0.248, −0.032], paired) with no loci read behind them:
  the file's corridor rule and the core's "unknown only when neither can" moved it from unknown to long distances.
- **Opus used loci as intended despite it** (722 carried records, 31% people, reads at memory questions), and the guide-era
  gains on Codex (headings +0.133, corridors, task lists) came from its answer rules.
- **What it was worth, measured:** Haiku xhigh ran arm C with it and again with `memory.md` (18 October, 42 cases each).
  Without it the scores were apartment +0.034, downtown +0.024 and warehouse +0.177 [+0.068, +0.285]: the file cost Haiku a
  little and earned nothing.

## Field missions (T3) and VSI-Bench

| Arm | What it was | Measured |
| --- | --- | --- |
| `loci` (the first) | loci's tools and digest, the arm's own texts, no rule for after a loss | pilots: the agent never re-read loci after a loss (1 October) |
| `loci-rule` | the first, plus "after a summary, call `view(kind='brief')` first"; the field baseline from 1 to 17 October | Haiku 4.5 field calibration: post-loss memory 0.782 against `none` 0.496. VSI floor core against `none`: Haiku 5.5 high +0.013 ± 0.095 (49 videos), −0.11 ± 0.16 at 96 keyframes; Haiku 5.5 xhigh −0.011 [−0.128, +0.106] (33); Sonnet 5.5 medium −0.093 [−0.190, +0.004] (28); Sonnet 5.5 xhigh −0.022 [−0.070, +0.027] (42) |
| `loci-noread` | writes records into loci, has no tool to read them | the known-order control: −0.247 [−0.381, −0.114] against `loci-rule` (calibration), −0.14 (calibration-2) |
| `loci-push` | `loci-rule`, with the bearings pushed back after every compaction | one pilot run (1 October); never paired against `loci-rule`. The push was measured only as `loci-core-push` (below) |
| **`loci-core` (kept, now `loci`)** | `loci-rule`'s robot frame and step header, the core as the MCP instructions, `claim` offered | Haiku 4.5, against `loci-rule`: post-loss memory −0.035 [−0.136, +0.065]; interval coverage 0.70 against 0.62; re-ground share after a loss −0.267 [−0.386, −0.147], **worse** (re-reads 2% against 28%) |
| `loci-core-push` | `loci-core` with the push | −0.023 [−0.101, +0.056] against `loci-rule`, about `loci-core`'s −0.035: the push added nothing measurable |

The arms without loci stay: `none`, `context`, `notes` and `none-summary`.

## What the kept arm costs, and what is open

- **Fewer re-reads after a loss.** `loci-rule`'s system prompt said "Assume your context can be reset at any time ... call
  `view(kind='brief')` first ... Trust it over your summary"; the kept arm carries that rule only in the core's first line and
  the step header. Post-loss memory held, but FIELD-MISSIONS §3 keeps a variant whose re-ground share is 0.2 higher at a score
  no worse, so by that rule `loci-rule` would have stayed. Open: the paragraph added back to `loci`'s system prompt, on Haiku
  and Sonnet.
- **The known order fails for arm C on SpatiotemporalBench with Claude.** `none` ranked above it on downtown for both Sonnet
  and Opus medium, with intervals below 0 (the table above), so no loci claim stands there. Sonnet's loss is mostly
  `clear_path`, where it answered unknown less and never read loci.
- **The core is written for SpatiotemporalBench's loop.** It names frames `k<n>` and `add(paths=[...])`. The field loop names
  photos `step-NNNNN`, never shows the name in a packet, and its `add` takes text, so a `claim` from the core's example may
  name a photo the agent never saw. Not measured.

## What changed with the removal

- **The known order:** a loci result stands only if `none` ranks below `loci`.
- **Arm options no arm uses** (`push_bearings`, `loci_tools = []`) stay supported. A retired arm can come back as a TOML
  variant for one experiment, e.g. `field_bench run scripted --arms loci,VARIANT.toml`.
- **The name `loci` changed meaning.** The P1 pilots' `loci` was the first arm, not this one; a report that pairs outputs
  across 17 October by name compares different arms.
