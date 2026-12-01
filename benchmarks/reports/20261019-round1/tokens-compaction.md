# Where loci's tokens go, and what the agent does after a compaction (19 October 2026)

Read-only analysis of three finished paid runs (Claude Haiku 5.5, xhigh effort, Claude Code 2.1.302). No model calls, no tracked
files edited. Every number below comes from a script in the scratchpad (list in section 9); each table says its population and
unit. Sections 1 to 7 are findings; **section 8 is implications and is marked as inference**.

## 0. The answer in ten lines

**Short answer.** loci's tokens go to (a) the agent's own **thinking and remember arguments**, which are where the extra
context comes from, (b) a **4-5k-token tool footprint** re-read on every turn, and (c) more **compaction cycles**, each of which
re-sends the prefix and the summary and costs a summarisation call. Its replies are a minor share. After a compaction the agent
**keeps writing and recalls only when a question is near**.

1. **Tokens are cached tokens.** 88-92% of loci's input tokens are cache reads. Counted as tokens a loci run reads 1.7x (STB), 3.4x
   (VSI) and 2.4x (field) the input of `none` (turn sum, same runs). Adding the summarisation request of each compaction (which
   reads the whole context), VSI is 1.18M against 0.36M, which is the 1.18M / 0.37M already known.
2. **What fills the context is mostly not loci's replies.** Of the context a loci run adds beyond `none`'s (STB 109k tokens a case, VSI
   34k a run, field 13k a run): the agent's own **thinking** is 54% / 31% / 51%, the arguments of its **remember** calls 27% / 48% /
   35%, loci's **replies** (remember + recall) 14% / 21% / 11%. Thinking is 45-49% of all context growth in STB, 29-30% in VSI and
   42-45% in the field, in both arms.
3. **A fixed footprint is re-read every turn:** loci's tool definitions and core text cost **4.0-5.3k tokens** in Claude Code's
   context (TROUBLESHOOT.md counts 3.1k for tool text and core), 52% / 38% / 50% of loci's extra input tokens.
4. **Terse replies save little** (estimate): dropping the run id, handle echoes and hints from remember replies and the JSON
   copy and echoed notes from recall replies saves 5.5% of STB's context growth (the model puts it at 0.9 compactions a case: 16.8
   -> 15.8, 15.4 observed), 6.8% in VSI, 1.4% in the field. The single biggest reply item is the JSON copy `detail=true` appends to a
   readable answer: 40% of all recall-reply characters.
5. **The summary always carries loci**: all 365 loci summaries name loci (97% also recall), 99-100% name handles, and they restate a
   median 80% (STB) / 100% (VSI) of the handles created so far. All 634 summaries (365 loci, 269 `none`) end with Claude Code's own
   "Resume directly - do not acknowledge the summary, do not recap" text.
6. **After a compaction the agent writes, it does not read**: first call is `remember` in 56% (STB), `step` in 70% (VSI). A recall in
   the next 3 calls follows 24% / 34% of compactions (37% / 39% if frame calls are not counted). It is **question-driven**: 71%
   when a question is pending against 30% when not (STB, p < 0.001); VSI 69% at the loss just before the final questions, 12-31%
   at the other three. The summary cannot predict it (always present); a plan to recall in the summary's own next step lifts it
   from 36% to 47% (STB, p = 0.41) and 56% (VSI, p = 0.06), counting calls other than frame/step.
7. **At question time** the loci arm recalls in 53% of STB ask windows (1.3 recalls a window; median 1.1k reply tokens in a
   window that has one) and 58% of VSI asks (4.1 recalls an ask; a median 2.8k tokens in an ask that has one); 52% / 72% of all its
   recall calls are there. STB: 70% of
   memory answers are `unknown` (10 of the 51 correctly, 41 abstaining on answerable questions); VSI: answers equal the count recall
   returned in 33%, and scores do not differ by whether recall was used.
8. **Thrash is a room problem.** At the 25k trigger loci has 12.2k tokens of room between a compaction and the next (post-compaction
   context 14.3k, +6.5k over `none`'s 7.8k), `none` has 18.4k. 21% of loci's compaction cycles last 1-3 turns (`none`: 2%) and 71%
   of what refills them is thinking. Thinking bursts are not more frequent in loci (>= 8k tokens: 1.3 a case against 1.9).
9. **VSI footprint at the forced loss**: loci's context is 2.0-2.1x `none`'s at all four losses (19.0k / 26.2k / 25.3k / 24.4k against
   9.3k / 12.3k / 12.5k / 12.5k). At loss 4 it equals the whole video in the no-loss `context` arm (24.0k).
10. **Order of levers by size** (model estimates, sections 3 and 8): trigger 25k -> 40k, 15.4 -> 6.9 compactions a case; every 1k of
    loci footprint removed, -1.1; thinking is 49% of loci's growth; terse replies -0.9; a recall push after each compaction adds
    +3.8% growth.

## 1. Method, populations and units

**Runs.** Finished, read-only (nothing live).

| set | arms | cases | what | trigger of a compaction |
| --- | --- | --- | --- | --- |
| STB `20261019-c25k-haiku-xhigh` | loci, none | 16 each, 16 `subset-16` cases | drone/robot frames, questions during and after | automatic at 25k (observed trigger median 26.5k) |
| VSI `20261019-wide3-haiku55-xhigh-writes-loci-none-context` | loci, none, context | 49 videos each | 32 keyframes, questions at the end | forced after keyframes 7, 15, 23, 30 (4 a run) |
| Field `20261018-quick-haiku55-xhigh-loci-none-context` | loci, none, context | 20 runs each | 24 steps | forced after steps 7, 14, 21 (3 a run) |

**STB population.** 5 of the 16 loci cases ended by "Autocompact is thrashing" (`01e43d7d`, `0893a917`, `0faea2c4`, `3d068aa1`,
`400243f8`) and **their Claude Code stream was not saved** (the exec failed). Token anatomy, compactions and summaries therefore
cover the **11 finished loci cases** against `none`'s 16 (paired tables: the same 11). Loci's cost is understated by leaving out the five
worst cases. Their calls log (frames, loci calls and replies, answers) exists, so reply lengths (task 1) and ask windows (task 4)
cover all 16.

**Units.** A *turn* is one API call (one assistant message id). *Context at a turn* = input + cache-creation + cache-read tokens
from that message's `usage`, exact. *Context growth after turn k* = context(k+1) - context(k) (or `pre_tokens` - context(k) when
a compaction follows), exact: it holds the turn's thinking, text and tool calls and the tool replies and images that answered it. *Input
tokens of a run* = the sum of the contexts of its turns; it equals the CLI's per-invocation result usage in all 165 loci and `none`
streams that carry one (ratio 1.000 each), so no tokens are invented. The summarisation request of a compaction is not in it; I add `pre_tokens` of each
compaction as "compaction-call input". *Carried* tokens = input tokens attributed to the source whose chunk is re-read: a chunk added
after turn k is carried by every later turn until the next compaction; chunks plus the base (system prompt, tools, task prompt,
summary) add up to the input tokens exactly.

**Splitting a turn's growth into sources.** Tokens per character are measured, not assumed: a regression of each turn's exact
growth on the characters of loci call arguments, loci reply text, benchmark call arguments, benchmark reply text, assistant text,
image count, call count and the thinking-token estimate (`thinking_tokens` events), pooled over both arms (R^2 0.996 STB, 0.996 VSI,
0.988 field; median |residual| 28 / 55 / 54 tokens a turn; 2,376 / 4,408 / 1,462 turns):

| | STB | VSI | field |
| --- | ---: | ---: | ---: |
| loci call (JSON arguments), tokens per char (chars per token) | 0.63 (1.6) | 0.51 (2.0) | 0.52 (1.9) |
| loci reply text | 0.48 (2.07) | 0.48 (2.07) | 0.54 (1.84) |
| benchmark reply text | 0.36 (2.8) | 0.38 (2.6) | 0.33 (3.0) |
| tokens per image (640x480; field 512x384) | 446 | 430 | 315 |
| tokens per call (wrapper) | 58 | 91 | 97 |
| tokens per thinking-estimate token | 1.02 | 1.00 | 1.07 |

So **a flat 4 chars per token would undercount loci's text 2x**: handles, hex ids and JSON tokenise poorly. Images use the
usage fields (residual of image turns), not a rule. Parts are scaled per turn so they add up to the exact growth (sum of growth / sum of
unscaled parts: 1.08 STB loci, 1.05 STB none, 0.98-1.00 VSI and field). **Thinking stays in the context**: this turn's thinking estimate has
coefficient 1.0 on its growth and last turn's has 0.00 (STB 0.002, VSI 0.005), i.e. it is carried until the next compaction.
Independent check: thinking + calls + text estimated this way reach 1.02-1.05 of the CLI's own `output_tokens` in every arm; thinking
is 51-95% of the model's output tokens (STB none 95%, STB loci 78%, VSI loci 51%).

**Limits.** One model and effort (Haiku 5.5 xhigh). The thinking text is empty in the logs; only its size is known. The
counterfactuals hold behaviour fixed. The 5 lost STB loci streams are not in the token tables. Medians are per run; shares are of
totals over the runs unless said.

## 2. Task 1: token anatomy

### 2.1 Overview, loci against none

Run-level figures, medians unless marked (STB: loci n = 11 finished cases, none n = 16; VSI n = 49 each; field n = 20 each).

| | STB loci | STB none | VSI loci | VSI none | VSI context | field loci | field none | field context |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| API turns a run | 122 | 86 | 60 | 39 | 36 | 44 | 35 | 29 |
| sensor frames a run | 74 | 84 | 34 | 33 | 34 | 27 | 26 | 26 |
| input tokens a run, median (mean) | 2.22M (2.03M) | 1.20M (1.27M) | 1.04M (1.08M) | 0.31M (0.32M) | 0.56M | 0.73M (0.74M) | 0.32M (0.31M) | 0.40M |
| total input over the runs | 22.3M | 20.3M | 53.0M | 15.6M | 28.1M | 14.9M | 6.3M | 8.7M |
| + compaction-call input a run (mean) | 0.42M | 0.13M | 0.10M | 0.05M | 0 | 0.07M | 0.04M | 0 |
| compactions a run (mean) | 15.4 | 4.6 | 4.0 | 4.0 | 0 | 3.0 | 3.0 | 0 |
| peak context a run (median) | 25.1k | 23.9k | 31.4k | 13.1k | 32.2k | 26.1k | 15.8k | 27.3k |
| context growth a run (median) | 204k | 100k | 69k | 34k | 30k | 49k | 34k | 25k |
| thinking tokens a run (median) | 104k | 40k | 21k | 11k | 9k | 21k | 14k | 10k |
| cached prefix: system + tools (after a compaction) | 7.5k | 3.6k | 6.6k | 1.8k | | 6.4k | 1.7k | |
| first-turn context | 9.2k | 4.4k | 7.8k | 2.6k | 2.6k | 7.7k | 2.5k | 2.5k |

Paired on the same runs (STB 11 cases, VSI 49, field 20): input tokens, turn sum, loci / none = **1.72x / 3.41x / 2.38x**; with the
compaction calls added **1.88x / 3.24x / 2.31x** (STB 2.45M against 1.30M, VSI 1.18M against 0.36M, field 0.81M against 0.35M). On the
11 shared STB cases loci compacts 15.4 times a case against 4.0 (3.8x) while its context growth is 2.14x (204k against 95k); the rest
is the room (sections 3 and 6). Cache reads are 87.9% (STB loci), 92.5% (STB none), 91.6% (VSI loci), 84.8% (VSI none) of input tokens.

**loci's fixed footprint** (tool definitions + core text as Claude Code sends them): the cached prefix after a compaction is 4.0k
(STB), 4.8k (VSI) and 4.7k (field) larger with loci; the first turn is 4.8k / 5.3k / 5.2k larger. It is paid again on every turn and
after every compaction.

### 2.2 Sources, side by side (the numbers behind section 0)

Growth = tokens added to the context, bases excluded. Input = tokens carried (re-read), bases shown separately. Shares are of the
total over the runs of that arm.

**stb: context growth by source (tokens added to the context; bases excluded)** (loci n=11, none n=16)

| source | loci median / run | loci share | none median / run | none share |
| --- | ---: | ---: | ---: | ---: |
| frame images (benchmark) | 41,781 | 20.0% | 40,274 | 38.4% |
| frame / step reply text (benchmark) | 10,120 | 5.0% | 9,822 | 9.3% |
| next_frame / step call (benchmark) | 6,093 | 2.9% | 5,728 | 5.5% |
| submit_answer / report call + reply (benchmark) | 1,223 | 0.6% | 1,299 | 1.3% |
| remember call: the agent's arguments | 27,441 | 14.2% | 0 | 0.0% |
| remember reply | 3,895 | 1.9% | 0 | 0.0% |
| recall call | 1,179 | 0.6% | 0 | 0.0% |
| recall reply | 9,311 | 5.3% | 0 | 0.0% |
| forget / attach call + reply | 282 | 0.3% | 0 | 0.0% |
| assistant text | 0 | 0.0% | 0 | 0.1% |
| thinking | 108,325 | 49.2% | 39,720 | 45.4% |
| unseen resume prompts | 0 | 0.0% | 0 | 0.0% |
| **all** | 203,656 | 100% | 99,799 | 100% |
| totals over runs | 2,247,061 | | 1,684,869 | |

**stb: input tokens by source (each token counted once per turn it is re-read)** (loci n=11, none n=16)

| source | loci median / run | loci share | none median / run | none share |
| --- | ---: | ---: | ---: | ---: |
| [base] system prompt + Claude Code tool definitions | 433,100 | 19.4% | 303,525 | 25.0% |
| [base] loci tool definitions + core text | 484,584 | 21.7% | 0 | 0.0% |
| [base] task prompt + compaction summaries | 758,608 | 32.0% | 279,110 | 22.4% |
| frame images (benchmark) | 130,094 | 7.1% | 337,865 | 29.4% |
| frame / step reply text (benchmark) | 32,401 | 1.6% | 84,237 | 6.6% |
| next_frame / step call (benchmark) | 18,252 | 1.0% | 48,002 | 4.1% |
| submit_answer / report call + reply (benchmark) | 1,955 | 0.2% | 6,853 | 0.6% |
| remember call: the agent's arguments | 79,743 | 4.1% | 0 | 0.0% |
| remember reply | 11,461 | 0.6% | 0 | 0.0% |
| recall call | 3,684 | 0.2% | 0 | 0.0% |
| recall reply | 27,847 | 1.3% | 0 | 0.0% |
| forget / attach call + reply | 1,394 | 0.1% | 0 | 0.0% |
| assistant text | 0 | 0.0% | 0 | 0.1% |
| thinking | 224,286 | 10.8% | 157,024 | 11.7% |
| unseen resume prompts | 0 | 0.0% | 0 | 0.0% |
| **all** | 2,216,930 | 100% | 1,198,658 | 100% |
| totals over runs | 22,349,263 | | 20,293,622 | |

**stb: loci minus none, added tokens per run** (n=11 paired runs)

| source | mean per run | share of the difference |
| --- | ---: | ---: |
| thinking | +58,601 | 54% |
| remember call: the agent's arguments | +29,080 | 27% |
| recall reply | +10,731 | 10% |
| remember reply | +3,814 | 4% |
| frame images (benchmark) | +3,438 | 3% |
| recall call | +1,225 | 1% |
| frame / step reply text (benchmark) | +1,046 | 1% |
| forget / attach call + reply | +562 | 1% |
| next_frame / step call (benchmark) | +480 | 0% |
| **total** | +108,931 | 100% |

**stb: loci minus none, carried tokens per run** (n=11 paired runs)

| source | mean per run | share of the difference |
| --- | ---: | ---: |
| [base] loci tool definitions + core text | +440,531 | 52% |
| [base] task prompt + compaction summaries | +400,552 | 47% |
| frame images (benchmark) | -214,632 | -25% |
| [base] system prompt + Claude Code tool definitions | +95,527 | 11% |
| thinking | +88,818 | 10% |
| remember call: the agent's arguments | +83,094 | 10% |
| frame / step reply text (benchmark) | -51,323 | -6% |
| next_frame / step call (benchmark) | -30,156 | -4% |
| recall reply | +25,765 | 3% |
| remember reply | +11,251 | 1% |
| submit_answer / report call + reply (benchmark) | -4,478 | -1% |
| recall call | +3,735 | 0% |
| forget / attach call + reply | +1,900 | 0% |
| assistant text | -725 | -0% |
| unseen resume prompts | -294 | -0% |
| **total** | +849,565 | 100% |

**vsi: context growth by source (tokens added to the context; bases excluded)** (loci n=49, none n=49)

| source | loci median / run | loci share | none median / run | none share |
| --- | ---: | ---: | ---: | ---: |
| frame images (benchmark) | 14,105 | 19.9% | 13,686 | 37.6% |
| frame / step reply text (benchmark) | 2,839 | 4.1% | 2,737 | 8.1% |
| next_frame / step call (benchmark) | 3,995 | 5.6% | 3,753 | 10.3% |
| submit_answer / report call + reply (benchmark) | 1,322 | 2.9% | 1,224 | 5.5% |
| remember call: the agent's arguments | 15,996 | 23.3% | 0 | 0.0% |
| remember reply | 2,907 | 4.7% | 0 | 0.0% |
| recall call | 691 | 1.1% | 0 | 0.0% |
| recall reply | 3,130 | 5.4% | 0 | 0.0% |
| forget / attach call + reply | 0 | 0.1% | 0 | 0.0% |
| assistant text | 1,212 | 1.6% | 1,570 | 4.3% |
| thinking | 20,839 | 30.0% | 9,243 | 28.8% |
| unseen resume prompts | 668 | 1.1% | 1,976 | 5.5% |
| **all** | 68,774 | 100% | 34,310 | 100% |
| totals over runs | 3,465,786 | | 1,782,154 | |

**vsi: input tokens by source (each token counted once per turn it is re-read)** (loci n=49, none n=49)

| source | loci median / run | loci share | none median / run | none share |
| --- | ---: | ---: | ---: | ---: |
| [base] system prompt + Claude Code tool definitions | 108,060 | 10.1% | 70,239 | 22.3% |
| [base] loci tool definitions + core text | 285,540 | 26.7% | 0 | 0.0% |
| [base] task prompt + compaction summaries | 255,510 | 23.9% | 124,036 | 38.8% |
| frame images (benchmark) | 97,477 | 8.9% | 59,340 | 18.8% |
| frame / step reply text (benchmark) | 17,940 | 1.8% | 10,101 | 3.7% |
| next_frame / step call (benchmark) | 27,418 | 2.5% | 15,797 | 5.0% |
| submit_answer / report call + reply (benchmark) | 3,779 | 0.7% | 2,031 | 1.5% |
| remember call: the agent's arguments | 99,778 | 9.7% | 0 | 0.0% |
| remember reply | 19,355 | 1.9% | 0 | 0.0% |
| recall call | 3,741 | 0.5% | 0 | 0.0% |
| recall reply | 15,649 | 2.1% | 0 | 0.0% |
| forget / attach call + reply | 0 | 0.0% | 0 | 0.0% |
| assistant text | 0 | 0.0% | 0 | 0.2% |
| thinking | 110,706 | 11.2% | 26,157 | 9.7% |
| unseen resume prompts | 0 | 0.0% | 0 | 0.0% |
| **all** | 1,037,439 | 100% | 308,403 | 100% |
| totals over runs | 53,028,038 | | 15,550,177 | |

**vsi: loci minus none, added tokens per run** (n=49 paired runs)

| source | mean per run | share of the difference |
| --- | ---: | ---: |
| remember call: the agent's arguments | +16,501 | 48% |
| thinking | +10,738 | 31% |
| recall reply | +3,844 | 11% |
| remember reply | +3,295 | 10% |
| unseen resume prompts | -1,186 | -3% |
| recall call | +813 | 2% |
| frame images (benchmark) | +449 | 1% |
| assistant text | -410 | -1% |
| next_frame / step call (benchmark) | +239 | 1% |
| forget / attach call + reply | +55 | 0% |
| **total** | +34,360 | 100% |

**vsi: loci minus none, carried tokens per run** (n=49 paired runs)

| source | mean per run | share of the difference |
| --- | ---: | ---: |
| [base] loci tool definitions + core text | +288,551 | 38% |
| [base] task prompt + compaction summaries | +135,359 | 18% |
| remember call: the agent's arguments | +105,482 | 14% |
| thinking | +89,886 | 12% |
| [base] system prompt + Claude Code tool definitions | +38,372 | 5% |
| frame images (benchmark) | +36,854 | 5% |
| recall reply | +22,753 | 3% |
| remember reply | +20,783 | 3% |
| next_frame / step call (benchmark) | +11,364 | 1% |
| frame / step reply text (benchmark) | +7,502 | 1% |
| recall call | +5,233 | 1% |
| submit_answer / report call + reply (benchmark) | +2,760 | 0% |
| assistant text | -494 | -0% |
| forget / attach call + reply | +448 | 0% |
| **total** | +764,854 | 100% |

**field: context growth by source (tokens added to the context; bases excluded)** (loci n=20, none n=20)

| source | loci median / run | loci share | none median / run | none share |
| --- | ---: | ---: | ---: | ---: |
| frame images (benchmark) | 7,750 | 16.5% | 7,664 | 22.3% |
| frame / step reply text (benchmark) | 3,609 | 7.6% | 3,549 | 10.1% |
| next_frame / step call (benchmark) | 3,337 | 7.1% | 3,260 | 9.5% |
| submit_answer / report call + reply (benchmark) | 4,433 | 9.1% | 4,474 | 12.6% |
| remember call: the agent's arguments | 4,235 | 9.3% | 0 | 0.0% |
| remember reply | 689 | 1.6% | 0 | 0.0% |
| recall call | 173 | 0.5% | 0 | 0.0% |
| recall reply | 455 | 1.4% | 0 | 0.0% |
| forget / attach call + reply | 0 | 0.1% | 0 | 0.0% |
| assistant text | 624 | 1.4% | 582 | 1.8% |
| thinking | 20,726 | 44.5% | 13,750 | 42.3% |
| unseen resume prompts | 408 | 1.0% | 432 | 1.6% |
| **all** | 49,287 | 100% | 33,977 | 100% |
| totals over runs | 950,530 | | 696,193 | |

**field: input tokens by source (each token counted once per turn it is re-read)** (loci n=20, none n=20)

| source | loci median / run | loci share | none median / run | none share |
| --- | ---: | ---: | ---: | ---: |
| [base] system prompt + Claude Code tool definitions | 76,829 | 10.7% | 60,428 | 19.4% |
| [base] loci tool definitions + core text | 209,239 | 29.0% | 0 | 0.0% |
| [base] task prompt + compaction summaries | 155,847 | 21.7% | 97,558 | 30.8% |
| frame images (benchmark) | 47,169 | 6.6% | 34,644 | 11.4% |
| frame / step reply text (benchmark) | 22,824 | 3.1% | 17,415 | 5.5% |
| next_frame / step call (benchmark) | 20,081 | 2.7% | 14,082 | 4.6% |
| submit_answer / report call + reply (benchmark) | 25,823 | 3.6% | 21,130 | 6.6% |
| remember call: the agent's arguments | 20,091 | 3.2% | 0 | 0.0% |
| remember reply | 3,707 | 0.6% | 0 | 0.0% |
| recall call | 1,767 | 0.3% | 0 | 0.0% |
| recall reply | 4,731 | 0.9% | 0 | 0.0% |
| forget / attach call + reply | 0 | 0.0% | 0 | 0.0% |
| assistant text | 0 | 0.0% | 0 | 0.1% |
| thinking | 131,536 | 17.6% | 64,819 | 21.6% |
| unseen resume prompts | 0 | 0.0% | 0 | 0.0% |
| **all** | 733,128 | 100% | 320,636 | 100% |
| totals over runs | 14,899,215 | | 6,257,985 | |

**field: loci minus none, added tokens per run** (n=20 paired runs)

| source | mean per run | share of the difference |
| --- | ---: | ---: |
| thinking | +6,424 | 51% |
| remember call: the agent's arguments | +4,435 | 35% |
| remember reply | +745 | 6% |
| recall reply | +686 | 5% |
| recall call | +259 | 2% |
| frame / step reply text (benchmark) | +83 | 1% |
| next_frame / step call (benchmark) | +78 | 1% |
| unseen resume prompts | -70 | -1% |
| frame images (benchmark) | +67 | 1% |
| submit_answer / report call + reply (benchmark) | -60 | -0% |
| **total** | +12,717 | 100% |

**field: loci minus none, carried tokens per run** (n=20 paired runs)

| source | mean per run | share of the difference |
| --- | ---: | ---: |
| [base] loci tool definitions + core text | +216,292 | 50% |
| [base] task prompt + compaction summaries | +65,294 | 15% |
| thinking | +63,251 | 15% |
| remember call: the agent's arguments | +23,571 | 5% |
| [base] system prompt + Claude Code tool definitions | +18,819 | 4% |
| frame images (benchmark) | +13,125 | 3% |
| recall reply | +6,941 | 2% |
| submit_answer / report call + reply (benchmark) | +6,346 | 1% |
| frame / step reply text (benchmark) | +6,196 | 1% |
| next_frame / step call (benchmark) | +5,599 | 1% |
| remember reply | +4,161 | 1% |
| recall call | +2,606 | 1% |
| assistant text | -222 | -0% |
| forget / attach call + reply | +83 | 0% |
| **total** | +432,062 | 100% |

Reading the tables: in STB the loci arm adds about **2.55k tokens a frame** against 1.19k (same 11 cases, 80 frames each). Its
`remember` turns carry 73% of its thinking (562 turns, 1,360 thinking tokens a turn, against 283 in turns that only call the
benchmark); VSI 51% (378 a turn), field 21% (455 a turn).

### 2.3 What the agent writes into remember (its output, which sits in the context from then on)

Arguments of 1,434 (VSI), 784 (STB), 198 (field) remember calls: median 882 / 688 / 666 characters (about 450 / 430 / 350 tokens),
2.8 / 1.1 / 1.2 things a call. The free-text **note is 30% (VSI), 47% (STB), 38% (field) of the argument characters**, then
`seen.description` (20% / 14% / 13%), `self` (4% / 11% / 12%), `seen.at` (11% / 8% / 9%). The notes are returned verbatim by
`recall(what=)`, so they are paid twice (section 2.4).

### 2.4 Reply sizes and what makes them long

Population: every loci call of the loci arm (VSI 1,434 remember + 378 recall; STB 784 + 213 from the calls log of all 16 cases;
field 198 + 48). Tokens = chars x 0.48 (STB, VSI) or 0.54 (field).

#### vsi: remember replies (loci arm)

1434 remember calls: 1382 accepted, 52 refused. Accepted reply chars: median 188, p90 442, max 1514; in tokens (x0.48): median 91, p90 214, max 732. Refusal replies: median 214 chars.

| part of the reply | replies that have it | chars | share of all remember-reply chars |
| --- | ---: | ---: | ---: |
| first line: id, time, handles | 1382 (96%) | 189,927 | 55.6% |
| Hints: possible duplicates | 242 (17%) | 66,707 | 19.5% |
| No heading: view-frame note | 297 (21%) | 27,918 | 8.2% |
| Normalized: rewrites named | 192 (13%) | 17,057 | 5.0% |
| refusal (error JSON) | 51 (4%) | 14,182 | 4.2% |
| Conflicts: position outliers | 45 (3%) | 13,482 | 3.9% |
| Changes: moves, state changes | 74 (5%) | 11,541 | 3.4% |
| other | 1 (0%) | 508 | 0.1% |

#### vsi: recall replies by form (loci arm)

| form | calls | with detail=true | reply chars median / p90 / max | reply tokens median / p90 | total tokens | share of recall-reply chars |
| --- | ---: | ---: | --- | --- | ---: | ---: |
| what | 153 | 42 | 1344 / 3150 / 5578 | 650 / 1523 | 115,941 | 61.1% |
| id | 158 | 22 | 291 / 1452 / 4781 | 141 / 702 | 42,542 | 22.4% |
| brief | 42 | 0 | 1105 / 1453 / 1489 | 534 / 703 | 21,688 | 11.4% |
| changes_since | 4 | 1 | 1772 / 7875 / 7875 | 857 / 3808 | 6,234 | 3.3% |
| other:changes_since,limit | 1 | 0 | 2708 / 2708 / 2708 | 1309 / 1309 | 1,309 | 0.7% |
| in | 16 | 2 | 38 / 436 / 897 | 18 / 211 | 1,129 | 0.6% |
| near | 1 | 0 | 982 / 982 / 982 | 475 / 475 | 475 | 0.3% |
| self | 2 | 0 | 198 / 218 / 218 | 96 / 105 | 191 | 0.1% |
| coverage | 1 | 0 | 199 / 199 / 199 | 96 / 96 | 96 | 0.1% |

recall reply parts: text lines (things, where, present) 44%; Note lines (the agent's own notes) 28%; JSON tail (detail=true copy) 27%; Timeline line 0%

#### stb: remember replies (loci arm)

784 remember calls: 758 accepted, 26 refused. Accepted reply chars: median 85, p90 334, max 938; in tokens (x0.48): median 41, p90 162, max 454. Refusal replies: median 244 chars.

| part of the reply | replies that have it | chars | share of all remember-reply chars |
| --- | ---: | ---: | ---: |
| first line: id, time, handles | 758 (97%) | 68,830 | 59.4% |
| Changes: moves, state changes | 102 (13%) | 27,020 | 23.3% |
| Normalized: rewrites named | 93 (12%) | 7,949 | 6.9% |
| refusal (error JSON) | 26 (3%) | 6,504 | 5.6% |
| Hints: possible duplicates | 32 (4%) | 4,894 | 4.2% |
| Conflicts: position outliers | 5 (1%) | 741 | 0.6% |

#### stb: recall replies by form (loci arm)

| form | calls | with detail=true | reply chars median / p90 / max | reply tokens median / p90 | total tokens | share of recall-reply chars |
| --- | ---: | ---: | --- | --- | ---: | ---: |
| id | 68 | 48 | 1904 / 4552 / 6130 | 922 / 2203 | 70,873 | 46.8% |
| what | 97 | 58 | 1083 / 2700 / 7283 | 524 / 1307 | 60,889 | 40.2% |
| brief | 23 | 0 | 1049 / 1430 / 1469 | 508 / 692 | 10,562 | 7.0% |
| changes_since | 2 | 1 | 3936 / 6479 / 6479 | 1905 / 3136 | 3,810 | 2.5% |
| near | 5 | 3 | 2024 / 2526 / 2526 | 980 / 1223 | 3,641 | 2.4% |
| in | 7 | 3 | 100 / 290 / 574 | 48 / 140 | 623 | 0.4% |
| self | 4 | 0 | 210 / 271 / 271 | 101 / 131 | 400 | 0.3% |
| route | 5 | 1 | 95 / 304 / 304 | 46 / 147 | 374 | 0.2% |
| coverage | 2 | 0 | 240 / 291 / 291 | 116 / 141 | 232 | 0.2% |

recall reply parts: JSON tail (detail=true copy) 57%; text lines (things, where, present) 21%; Note lines (the agent's own notes) 20%; Timeline line 1%

#### field: remember replies (loci arm)

198 remember calls: 159 accepted, 39 refused. Accepted reply chars: median 95, p90 225, max 534; in tokens (x0.54): median 52, p90 122, max 290. Refusal replies: median 221 chars.

| part of the reply | replies that have it | chars | share of all remember-reply chars |
| --- | ---: | ---: | ---: |
| first line: id, time, handles | 159 (80%) | 15,587 | 55.7% |
| refusal (error JSON) | 39 (20%) | 7,968 | 28.5% |
| Changes: moves, state changes | 20 (10%) | 2,980 | 10.6% |
| Hints: possible duplicates | 10 (5%) | 1,464 | 5.2% |

#### field: recall replies by form (loci arm)

| form | calls | with detail=true | reply chars median / p90 / max | reply tokens median / p90 | total tokens | share of recall-reply chars |
| --- | ---: | ---: | --- | --- | ---: | ---: |
| id | 8 | 4 | 982 / 2221 / 3986 | 533 / 1207 | 5,792 | 41.3% |
| brief | 19 | 0 | 419 / 817 / 958 | 228 / 444 | 4,837 | 34.5% |
| self | 15 | 0 | 200 / 244 / 259 | 109 / 133 | 1,554 | 11.1% |
| what | 3 | 1 | 907 / 1222 / 1222 | 493 / 664 | 1,287 | 9.2% |
| near | 3 | 0 | 277 / 587 / 587 | 150 / 319 | 550 | 3.9% |

recall reply parts: text lines (things, where, present) 58%; JSON tail (detail=true copy) 38%; Note lines (the agent's own notes) 4%; Timeline line 0%

#### longest replies (all benchmarks)

remember:
- vsi or-scene0643_00-s0  1514 chars (~732 tokens): Hints: possible duplicates 75%, first line: id, time, handles 17%, Changes: moves, state changes 8%
- vsi or-scene0643_00-s0  1426 chars (~690 tokens): Hints: possible duplicates 62%, Changes: moves, state changes 21%, first line: id, time, handles 17%
- vsi loor-21d970d8de-s0  1308 chars (~632 tokens): Conflicts: position outliers 51%, Hints: possible duplicates 34%, first line: id, time, handles 15%
- vsi loor-fb5a96b1a2-s0  1302 chars (~630 tokens): Hints: possible duplicates 90%, first line: id, time, handles 10%
- vsi loor-fb5a96b1a2-s0  1288 chars (~623 tokens): Hints: possible duplicates 90%, first line: id, time, handles 10%
- vsi loor-578511c8a9-s0  1266 chars (~612 tokens): Hints: possible duplicates 85%, first line: id, time, handles 15%
- vsi loor-fb5a96b1a2-s0  1258 chars (~608 tokens): Hints: possible duplicates 91%, first line: id, time, handles 9%
- vsi loor-578511c8a9-s0  1246 chars (~602 tokens): Hints: possible duplicates 79%, first line: id, time, handles 21%

recall:
- vsi or-scene0608_00-s0 changes_since 7875 chars (~3808 tokens): JSON tail (detail=true copy) 74%, text lines (things, where, present) 26%; call {"changes_since": "2026-10-19T01:43:40Z", "limit": 50, "detail": true}
- stb 572cd29e31de5b44 what 7283 chars (~3525 tokens): JSON tail (detail=true copy) 67%, Note lines (the agent's own notes) 17%, text lines (things, where, present) 15%; call {"what": "person", "limit": 50, "detail": true}
- stb 0adaf8feb10a192b changes_since 6479 chars (~3136 tokens): JSON tail (detail=true copy) 56%, text lines (things, where, present) 44%; call {"changes_since": "2026-10-19T03:04:50Z", "limit": 30, "detail": true}
- stb 0faea2c488af642c id 6130 chars (~2967 tokens): JSON tail (detail=true copy) 82%, Timeline line 11%, text lines (things, where, present) 7%; call {"id": "person-fbd0", "detail": true}
- stb 4a34a45e429869d8 id 5608 chars (~2714 tokens): JSON tail (detail=true copy) 86%, Timeline line 7%, text lines (things, where, present) 7%; call {"id": "basket-bd8d", "detail": true}
- vsi or-scene0591_01-s0 what 5578 chars (~2697 tokens): JSON tail (detail=true copy) 68%, text lines (things, where, present) 18%, Note lines (the agent's own notes) 14%; call {"what": "monitor", "detail": true}
- stb 494174b100946ed8 id 5400 chars (~2614 tokens): JSON tail (detail=true copy) 82%, Timeline line 10%, text lines (things, where, present) 8%; call {"id": "green-toy-e816", "detail": true}
- stb 4fbee92f0e7d7374 id 5230 chars (~2531 tokens): JSON tail (detail=true copy) 95%, text lines (things, where, present) 5%; call {"id": "workbench-eaf7", "detail": true}

Reading: a remember reply is small (median 41-91 tokens by benchmark, p90 122-214, max 290-732). 56-59% of its characters are the
first line (run id, time, a `seen[i] handle` echo of every thing, even those the agent named itself), then `Hints` (VSI 19.5%: up
to ten "possible same as" pairs plus "And N more"; they are 62-91% of seven of the eight longest remember replies, the eighth is
`Conflicts` outlier lines), `No heading in self` (VSI 8%, 297 replies), `Normalized` rewrites (5-7%), `Changes` lines (STB 23%).
Recall replies are larger: medians 1.0-1.9k characters for `what`, `id` and `brief` in STB (VSI: `id` 291, `brief` 1,105, `what` 1,344)
against 85-188 for remember. **The JSON copy that `detail=true` appends is 40% of all recall-reply characters** (186 of 639 recalls used
`detail`; all 186 carry the copy; median reply 2,029 chars with it, 405 without); the agent's own `Note (...)` lines are 24% (46% of VSI
`what` replies); a `changes_since` or a `what=` over many things is long by count (48 changes: 7,875 chars).

## 3. Task 2: terse counterfactual (an estimate)

Rules. **Remember reply**: v1 drops the `Hints:` lines; v2 keeps only `ok; new: <handles>; created: <handle>`, `Changes:` and
`Conflicts:` lines and refusals verbatim (drops run id and time, the echo of handles the agent already knew, Hints, Normalized, "No
heading" notes). **Recall reply**: q1 drops the JSON copy; q2 / q3 keep the first 10 / 5 lines as printed; q4 drops the JSON copy
and Note lines and keeps 10 lines. Saved tokens = saved characters x the measured tokens per character; saved context is
counted once, saved input is multiplied by the turns that would have re-read it. The agent's behaviour (calls, thinking) is held
fixed, so this is an upper bound for a fixed policy, not a prediction of a changed agent.

### stb (loci arm, 11 runs with a stream)

| variant | tokens saved from the context per run (median; total) | share of context growth | tokens saved from input per run (median) | share of input tokens |
| --- | --- | ---: | ---: | ---: |
| v1 no hints | 0; 1,552 | 0.1% | 0 | 0.0% |
| v2 essentials | 2,122; 24,227 | 1.1% | 7,627 | 0.3% |
| q1 no JSON copy | 6,203; 75,080 | 3.3% | 13,819 | 0.7% |
| q2 first 10 lines | 0; 5,941 | 0.3% | 0 | 0.0% |
| q3 first 5 lines | 5,027; 54,668 | 2.4% | 6,430 | 0.4% |
| q4 no JSON, no Notes, 10 lines | 8,382; 100,413 | 4.5% | 18,324 | 0.9% |
| **v2 + q1** | 8,085; 99,307 | 4.4% | 21,446 | 1.0% |
| **v2 + q4** | 10,264; 124,640 | 5.5% | 23,412 | 1.3% |
| **v1 + q1** | 6,203; 76,631 | 3.4% | 13,819 | 0.7% |

Capacity model (STB, auto-compaction at 25k): a cycle starts at a median 14,325 tokens (fixed prefix + summary) and compacts at a median 26,499, so one cycle holds 12,174 tokens of growth. compactions ~ growth / 12,174.

Check against the observed: loci runs observed 169 compactions in total (15.4 a run), model 184.6 (16.8 a run); per-run |error| median 1.3.
none arm: cycle capacity 18,419; observed 4.6 a run, model 5.7 a run.

| variant | tokens saved per run (mean) | compactions a run: observed -> model (before) -> model (after) | compactions avoided a run |
| --- | ---: | --- | ---: |
| v1 no hints | 141 | 15.4 -> 16.8 -> 16.8 | 0.01 (0.1%) |
| v2 essentials | 2,202 | 15.4 -> 16.8 -> 16.6 | 0.18 (1.1%) |
| q1 no JSON copy | 6,825 | 15.4 -> 16.8 -> 16.2 | 0.56 (3.3%) |
| q4 no JSON, no Notes, 10 lines | 9,128 | 15.4 -> 16.8 -> 16.0 | 0.75 (4.5%) |
| v2 + q1 | 9,028 | 15.4 -> 16.8 -> 16.0 | 0.74 (4.4%) |
| v2 + q4 | 11,331 | 15.4 -> 16.8 -> 15.8 | 0.93 (5.5%) |

For scale (the same 11 cases in both arms): loci's mean growth per run 204,278 against none's 95,347 (excess 108,931); the best combined reply saving above is 10% of that excess.


### vsi (loci arm, 49 runs with a stream)

| variant | tokens saved from the context per run (median; total) | share of context growth | tokens saved from input per run (median) | share of input tokens |
| --- | --- | ---: | ---: | ---: |
| v1 no hints | 336; 32,255 | 0.9% | 1,714 | 0.4% |
| v2 essentials | 2,211; 123,309 | 3.6% | 13,906 | 1.4% |
| q1 no JSON copy | 0; 51,922 | 1.5% | 0 | 0.5% |
| q2 first 10 lines | 0; 25,181 | 0.7% | 0 | 0.2% |
| q3 first 5 lines | 1,258; 97,141 | 2.8% | 4,747 | 1.0% |
| q4 no JSON, no Notes, 10 lines | 1,055; 111,480 | 3.2% | 5,198 | 1.1% |
| **v2 + q1** | 2,618; 175,231 | 5.1% | 16,102 | 2.0% |
| **v2 + q4** | 3,970; 234,789 | 6.8% | 22,497 | 2.5% |
| **v1 + q1** | 712; 84,177 | 2.4% | 4,449 | 0.9% |


### field (loci arm, 20 runs with a stream)

| variant | tokens saved from the context per run (median; total) | share of context growth | tokens saved from input per run (median) | share of input tokens |
| --- | --- | ---: | ---: | ---: |
| v1 no hints | 0; 795 | 0.1% | 0 | 0.0% |
| v2 essentials | 331; 7,248 | 0.8% | 1,659 | 0.3% |
| q1 no JSON copy | 0; 5,320 | 0.6% | 0 | 0.4% |
| q2 first 10 lines | 0; 0 | 0.0% | 0 | 0.0% |
| q3 first 5 lines | 0; 4,986 | 0.5% | 0 | 0.3% |
| q4 no JSON, no Notes, 10 lines | 0; 5,870 | 0.6% | 0 | 0.4% |
| **v2 + q1** | 432; 12,568 | 1.3% | 2,604 | 0.6% |
| **v2 + q4** | 432; 13,117 | 1.4% | 2,604 | 0.7% |
| **v1 + q1** | 32; 6,116 | 0.6% | 127 | 0.4% |

"First N lines" is a poor cut: the JSON copy is **one very long line**, so q2 (10 lines) saves 0.3% in STB while dropping the copy
(q1) saves 3.3%. The hints are small in STB (4% of remember characters) and larger in VSI (19.5%: more things per record).

**Compaction model (STB, automatic compaction).** Compactions ~ context growth / room, with room = trigger (median `pre_tokens`)
minus the first context of the next segment. Loci: 26.5k - 14.3k = 12.2k; none: 26.4k - 7.8k = 18.4k. Check against the observed
counts: loci 16.8 modelled against 15.4 observed (median per-case |error| 1.3), none 5.7 against 4.6, so I scale by observed / model
(0.92, 0.80).

| arm | runs | mean context growth per run | first context after a compaction | overshoot of the 25k trigger | cycle capacity at 25k | model compactions at 25k | observed | observed / model |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| loci | 11 | 204,278 | 14,325 | +1,499 | 12,174 | 16.8 | 15.4 | 0.92 |
| none | 16 | 105,304 | 7,845 | +1,264 | 18,419 | 5.7 | 4.6 | 0.80 |

Compactions per case under the model, scaled by observed / model at 25k (so the 25k column is the observed value). Room = cycle capacity.

| trigger | loci room | loci compactions | none room | none compactions | loci / none |
| --- | ---: | ---: | ---: | ---: | ---: |
| 25k | 12,174 | 15.4 | 18,419 | 4.6 | 3.4x |
| 30k | 17,174 | 10.9 | 23,419 | 3.6 | 3.0x |
| 40k | 27,174 | 6.9 | 33,419 | 2.5 | 2.7x |
| 50k | 37,174 | 5.0 | 43,419 | 1.9 | 2.6x |
| 60k | 47,174 | 4.0 | 53,419 | 1.6 | 2.5x |

loci with the terse replies (v2 + q4, saving 11,331 tokens a run) at 25k: 15.4 -> 14.5 compactions a case
loci with the terse replies (v2 + q4, saving 11,331 tokens a run) at 40k: 6.9 -> 6.5 compactions a case

what if loci's 4.7k fixed footprint were absent (room +4.8k at 25k): loci 11.0 compactions a case (from 15.4)

VSI and field compactions are forced at fixed keyframes, so terse replies do not change their count; they shrink the context
at each loss by about 1k tokens at best (VSI: 4.8k saved a run over 4 segments) and the input tokens by 2.5% (VSI) and 0.7% (field) at best.

## 4. Task 3: what the summary says and what the agent does next

Population: every compaction in the loci arm with a stream: STB 169 (11 cases), VSI 196 (49 runs); `none` for comparison (STB 73,
VSI 196). The summary is the user message after the `compact_boundary` ("This session is being continued ... Summary: ..."). "Next 3
calls" are the next three tool calls the agent makes; classes are mutually exclusive in the order recall > answer > remember >
benchmark tools only. The earlier scripts count differently (STB: not counting `next_frame`; VSI: counting `step`); I give both.

#### stb/loci: 169 compactions in 11 runs

summary length: median 10,563 chars (p10 6,594, p90 14,745); post_tokens median 5,418; pre_tokens median 26,499

| summary mentions | compactions | share |
| --- | ---: | ---: |
| the word loci | 169 | 100% |
| recall | 160 | 95% |
| loci or recall | 169 | 100% |
| a loci handle (e.g. sofa-a389) | 167 | 99% |
| an observation id (r-...) | 157 | 93% |
| an instruction to use loci/recall (call/use/should/next ... loci|recall) | 53 | 31% |
| what is stored (loci memory, observations stored...) | 117 | 69% |

handles named per summary: median 24, mean 25.5, max 72

what the agent did in the next 3 calls (mutually exclusive: recall > answer > remember > benchmark tools only):

| next 3 calls | compactions | share |
| --- | ---: | ---: |
| remember (no recall) | 97 | 57% |
| recall | 40 | 24% |
| answer | 19 | 11% |
| benchmark tools only | 12 | 7% |
| other loci (forget/attach) | 1 | 1% |

same, counting only the next 3 calls that are not next_frame/step (the earlier stb_compactions.py / step_review.py definition): remember (no recall) 81 (48%); recall 63 (37%); answer 20 (12%); none (run ended) 4 (2%); other loci (forget/attach) 1 (1%)

first call after the compaction: loci remember 94 (56%); benchmark next_frame 39 (23%); benchmark submit_answer 13 (8%); loci recall:what 8 (5%); loci recall:brief 4 (2%); loci recall:id 4 (2%); loci forget 3 (2%); loci recall:in 2 (1%)

- summary mentions loci or recall: with 169, without 0 compactions (no contrast)
- summary names a handle: recall in next 3 calls 39 of 167 (23%); summary does not: 1 of 2 (50%); Fisher exact p = 0.418
- summary instructs to use loci/recall: recall in next 3 calls 15 of 53 (28%); summary does not: 25 of 116 (22%); Fisher exact p = 0.338

- summaries with an Optional Next Step section: 167 of 169
  next step names recall: 15 (9%); names loci: 79; names remember: 82; names next_frame/step: 165
  next step names recall: recall in the next 3 non-frame calls 7 of 15 (47%); next step does not: 54 of 152 (36%); Fisher p = 0.4105
  handles named in the summary: median 22 when a recall followed, 26 when not
- recall in the next 3 calls (frame/step calls counted) by compaction number in the run: #1: 6/11, #2: 2/11, #3: 4/11, #4: 2/10, #5: 2/10, #6+: 24/116
- per run: always re-grounds 0, never 2, mixed 9 (of 11 runs)

#### stb/none: 73 compactions in 16 runs

summary length: median 7,934 chars (p10 5,162, p90 10,525); post_tokens median 4,326; pre_tokens median 26,264

next 3 calls in the none arm: benchmark tools only 60 (82%); answer 12 (16%); none (run ended) 1 (1%)

#### vsi/loci: 196 compactions in 49 runs

summary length: median 8,879 chars (p10 5,909, p90 11,411); post_tokens median 3,244; pre_tokens median 24,176

| summary mentions | compactions | share |
| --- | ---: | ---: |
| the word loci | 196 | 100% |
| recall | 195 | 99% |
| loci or recall | 196 | 100% |
| a loci handle (e.g. sofa-a389) | 196 | 100% |
| an observation id (r-...) | 174 | 89% |
| an instruction to use loci/recall (call/use/should/next ... loci|recall) | 82 | 42% |
| what is stored (loci memory, observations stored...) | 143 | 73% |

handles named per summary: median 58, mean 60.6, max 188

what the agent did in the next 3 calls (mutually exclusive: recall > answer > remember > benchmark tools only):

| next 3 calls | compactions | share |
| --- | ---: | ---: |
| remember (no recall) | 113 | 58% |
| recall | 66 | 34% |
| answer | 15 | 8% |
| benchmark tools only | 2 | 1% |

same, counting only the next 3 calls that are not next_frame/step (the earlier stb_compactions.py / step_review.py definition): remember (no recall) 108 (55%); recall 76 (39%); answer 12 (6%)

first call after the compaction: benchmark step 137 (70%); loci remember 42 (21%); loci recall:brief 14 (7%); loci recall:id 3 (2%)

- summary mentions loci or recall: with 196, without 0 compactions (no contrast)
- summary names a handle: with 196, without 0 compactions (no contrast)
- summary instructs to use loci/recall: recall in next 3 calls 33 of 82 (40%); summary does not: 33 of 114 (29%); Fisher exact p = 0.125

- summaries with an Optional Next Step section: 196 of 196
  next step names recall: 27 (14%); names loci: 27; names remember: 111; names next_frame/step: 193
  next step names recall: recall in the next 3 non-frame calls 15 of 27 (56%); next step does not: 61 of 169 (36%); Fisher p = 0.0592
  handles named in the summary: median 68 when a recall followed, 52 when not
- recall in the next 3 calls (frame/step calls counted) by compaction number in the run: #1: 15/49, #2: 6/49, #3: 11/49, #4: 34/49
- per run: always re-grounds 1, never 7, mixed 41 (of 49 runs)

#### vsi/none: 196 compactions in 49 runs

summary length: median 6,863 chars (p10 4,532, p90 10,203); post_tokens median 2,395; pre_tokens median 11,947

next 3 calls in the none arm: benchmark tools only 147 (75%); answer 49 (25%)

**What the summary holds.** 100% of loci summaries mention loci and 95-99% `recall`; 99-100% name a handle (median 24 in STB, 58 in
VSI) and 89-93% an observation id. By characters, 39% (STB) and 43% (VSI) of a summary is on lines that name a handle or observation id
(none: 0%), so **the summary is a second copy of the store**: it names a median 80% (STB; p10 36%) and 100% (VSI; p10 89%) of the things
created so far. It is also larger: `post_tokens` 5.4k against 4.3k (STB), 3.2k against 2.4k (VSI). All 365 loci summaries (and the 269 `none`
ones) end with Claude Code's fixed text: "Continue the conversation from where it left off without asking the user any further
questions. Resume directly - do not acknowledge the summary, do not recap what was happening ... Pick up the last task as if the break
never happened." The summary's own "Optional Next Step" names `remember` in 49% (STB) / 57% (VSI) and `recall` in 9% / 14%.

Representative fragments (summary text, each under 40 words):

- STB, `0adaf8feb10a192b`, compaction 7 (next calls: remember, remember, remember): "- loci: remember stores observations with self pose, region, sigma and description. recall gives position, presence (p_present), state and claims." and as the next step: "Record k40 with remember (person-be88 about ahead 2.5, left -0.6, sigma 0.5, estimate about (6.6, 3.4); self (4.10, 3.99), heading 0). Then call next_frame and check the distance to the person before any further moves."
- VSI, `scene0231_00`, compaction 2 (next calls: remember x3): "When told to continue, call step (for example {"go": [16, 0]}) and keep stepping through steps 16-31, logging new objects with remember and resolving duplicate hints."
- VSI, `38d58a7a31`, compaction 3, a summary that does plan a recall: "After the mission: resolve the duplicate candidates with recall (id or near);" (next calls: step, remember, step).
- Claude Code's text in all of them: "Resume directly - do not acknowledge the summary, do not recap what was happening".

**Does a summary that mentions loci predict a recall?** No contrast exists: every loci summary mentions loci, recall and handles. Finer
features: an explicit instruction to call loci/recall (31% of STB, 42% of VSI summaries): recall 28% against 22% (STB, Fisher p =
0.34), 40% against 29% (VSI, p = 0.13). A next step that names recall (9% / 14%): 47% against 36% (STB, p = 0.41), 56% against 36%
(VSI, p = 0.06). Summary length: longer summaries 33% against 41% (STB). Compaction number: STB #1-3 48%, #4+ 35%.

**What does predict it: a question.**

STB loci, 169 compactions (the next 3 calls that are not next_frame):
- a question was pending when the context was compacted: recall in the next 3 non-frame calls 20 of 28 (71%); no question pending 43 of 141 (30%); Fisher p = < 0.001
- summary longer than the median (10,563 chars): 28 of 84 (33%); shorter: 35 of 85 (41%)
- compaction #1-3 in the run: 16 of 33 (48%); #4 or later: 47 of 136 (35%)

VSI: see the recall rate by compaction number above; the 4th forced loss (after keyframe 30) is the one just before the end-of-video questions.

## 5. Task 4: question time

Population: STB loci arm, every ask window that has an answer (the served item that carries questions up to the next served item;
85 windows, 94 answers, all 16 cases); VSI loci arm, each ask with questions from the reply that presents it to the `report` that
answers it (66 asks in 49 runs). Scores are the benchmark's (rows.jsonl, grades.json).

#### STB loci arm: question time (16 cases; memory-scope = about what the robot saw earlier)

ask windows with at least one answer: 85; with at least one recall: 45 (53%); recalls per window: mean 1.29, median 1, max 10
recall calls in ask windows: 110 of 213 (52%); their reply tokens: 80,984 of 151,403 (53%); per window with a recall: median 1132 tokens (mean 1800)
forms asked in ask windows: what 58 (53%); id 25 (23%); brief 8 (7%); in 5 (5%); self 4 (4%); near 3 (3%); route 3 (3%); changes_since 2 (2%); coverage 2 (2%)

| scope | what the answer was | answers | mean score |
| --- | --- | ---: | ---: |
| memory | answered (distance/number), lookup in window | 4 | -0.43 (n=4) |
| memory | answered (distance/number), no lookup in the window | 5 | +0.61 (n=5) |
| memory | answered, lookup in window but numbers not in it | 7 | +0.16 (n=7) |
| memory | answered, no lookup in the window | 4 | -0.08 (n=4) |
| memory | answered, numbers copied from a recall | 2 | -0.13 (n=2) |
| memory | unknown, a lookup returned a placed thing | 19 | +0.16 (n=19) |
| memory | unknown, every lookup missed or had no place | 19 | +0.26 (n=19) |
| memory | unknown, no lookup in the window | 13 | +0.15 (n=13) |
| now | answered (distance/number), lookup in window | 1 | -0.25 (n=1) |
| now | answered (distance/number), no lookup in the window | 3 | +0.78 (n=3) |
| now | answered, no lookup in the window | 9 | +0.45 (n=9) |
| now | unknown, every lookup missed or had no place | 1 | +0.00 (n=1) |
| now | unknown, no lookup in the window | 7 | +0.14 (n=7) |

(total answers parsed: 94; scores come from rows.jsonl on the benchmark's own scale: an unknown answer scores 0 on an answerable question and +1 on one whose truth is unknown; a wrong answer -1)


#### VSI loci arm: question time (49 runs; the asks come after the last keyframe)

asks answered with a report: 66; with at least one recall before the report: 38 (58%); recalls per ask: mean 4.14, median 3, max 21
recall calls in ask windows: 273 of 378 (72%); their reply tokens: 138,063 of 189,606 (73%); per ask with a recall: median 2775 tokens (mean 3633)
forms in ask windows: id 138 (51%); what 119 (44%); in 6 (2%); brief 4 (1%); changes_since 3 (1%); coverage 1 (0%); self 1 (0%); other:changes_since,limit 1 (0%)

| question family | how it was answered | answers | mean score |
| --- | --- | ---: | ---: |
| count | answered, basis cites a handle that a recall in the window returned | 64 | +0.39 (n=64) |
| count | answered, no recall in the window | 35 | +0.43 (n=35) |
| count | answered, recall in the window but no returned handle cited | 34 | +0.29 (n=34) |
| count | unknown flagged | 12 | +0.00 (n=12) |
| order | answered, basis cites a handle that a recall in the window returned | 42 | +0.79 (n=42) |
| order | answered, no recall in the window | 103 | +0.74 (n=103) |
| order | answered, recall in the window but no returned handle cited | 113 | +0.66 (n=113) |
| order | unknown flagged | 57 | +0.00 (n=57) |

count answer minus the returned count (what= lookup for that category): {-11: 2, -6: 2, -5: 3, -4: 3, -3: 3, -2: 6, -1: 11, 0: 23, 1: 5, 2: 6, 3: 1, 5: 3, 7: 1, 19: 1}
mean score: answer = returned count +0.41 (n=23); answer differs from it +0.36 (n=47); no lookup for that category +0.31 (n=75)

count questions answered (145): a recall in the window asked for that category (what=) in 70; the answer equals the count that recall returned in 23 (33%); of those with a returned count of 0, the agent answered 4 with a positive number anyway

Reading. STB: 53% of ask windows contain a recall, a median 1.1k reply tokens when they do; 63% of answers (59 of 94) are `unknown`,
70% of memory-scope answers (51 of 73). Ten of the 51 are right (the truth is unknown, +1) and 41 abstain on answerable questions (0);
by what the window did, 19 had a lookup that returned a placed thing, 19 had every lookup miss and 13 had none. Only 2 of the
position/offset answers copy their numbers from a recall in the window (7 had a lookup whose numbers they do not use).
VSI: 58% of asks contain a recall (mean 4.1, 51% by `id`, 44% by `what`), 72% of all recall calls and tokens are in ask windows; 64 of
145 count answers cite in their `basis` a handle that a window recall returned, but the scores do not separate (+0.39 cited, +0.29
recall without a cited handle, +0.43 no recall, partial credit in 0..1). The answer equals the returned count in 23 of the 70
count answers that had a `what=` lookup for their category; differing answers go both ways (-11..+19).

## 6. Task 5: thrash

**What exists.** The five thrash cases have no stream (exec failed), so the refill cannot be read directly. Two things are available:
their calls log, and the 158 complete compaction cycles of the 11 finished loci cases (57 for `none`'s 16).

**A. The five cases' last frames** (`thrash_tail.py`): visible content is ordinary, frames 525 tokens, remembers 0.5-1.6k, one recall
of 3.0k (`0faea2c4`, `recall(id=person-fbd0, detail=true)`, 6,130 chars). Three compactions each followed within 3 turns by a refill
of the observed p10 room (10.2k) need >= 30.5k tokens of growth in about 9 turns; the logged visible tokens in the last 9 served items are
12.0k, 13.6k, 15.7k, 12.2k, 17.9k, so **at least 41-61% of the refill must be thinking**, which is not logged. By source, the logged
visible content of those last 9 served items (tokens, estimated; `thrash_sources.py`):

| case (last 9 served items) | frame images | frame text + questions | remember call + reply | recall call + reply | forget + submit_answer | total visible | largest single loci call |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 5e9f76 | 4,018 | 997 | 5,448 | 1,143 | 433 | 12,040 | 1,300 |
| 5bbca0 | 4,018 | 830 | 7,033 | 1,762 | 0 | 13,644 | 1,332 |
| af642c | 4,018 | 730 | 7,674 | 3,048 | 258 | 15,729 | 3,048 |
| a20648 | 4,018 | 694 | 7,443 | 0 | 0 | 12,155 | 1,163 |
| 4f62ad | 4,018 | 1,018 | 7,568 | 4,903 | 428 | 17,935 | 2,382 |

**B. Complete cycles** (`thrash_cycles.py`, `thrash_bursts.py`, `post_compaction_thinking.py`). In tokens, the first 3 turns of a
short cycle (<= 3 turns) add 11.8k on average: thinking 8.4k, remember call 1.3k, frame images 0.9k, recall reply 0.5k, benchmark
calls and replies 0.5k, remember reply 0.1k; the first 3 turns of the other cycles add 5.2k (thinking 2.6k, images 0.9k, remember call
0.8k, benchmark 0.4k, recall reply 0.3k):

#### stb/loci: 158 complete compaction cycles in 11 runs

cycle length in turns: median 6, p10 2, p90 11, min 1; cycles of 1-3 turns: 33 (21%); of 4-6: 52
first context after a compaction: median 14,280, p90 16,237; trigger (pre_tokens of the next compaction): median 26,468; room: median 12,444, p10 10,166, min 2,955
- short cycles (<= 3 turns): 33 cycles; first context 14,863; room 12,232; tokens added in their first 3 turns 11,782 a cycle: thinking 71%, remember call 11%, frame images 8%, recall reply 4%, benchmark calls + replies 4%, remember reply 1%, forget / attach 0%, recall call 0%
- other cycles: 125 cycles; first context 14,157; room 12,544; tokens added in their first 3 turns 5,157 a cycle: thinking 50%, frame images 17%, remember call 15%, benchmark calls + replies 7%, recall reply 6%, remember reply 2%, recall call 1%, forget / attach 0%, text 0%
- largest single turns that ended a cycle (tokens added, thinking tokens, run, cycle turns, calls): 18,750 (17,750 thinking) 0a192b 1 ['recall']; 17,252 (17,100 thinking) 9869d8 1 ['submit_answer']; 16,735 (15,500 thinking) 0a192b 6 ['remember']; 13,143 (11,550 thinking) dacf70 9 ['forget', 'submit_answer', 'remember']; 12,023 (11,650 thinking) 4d5002 1 ['forget']; 11,277 (10,900 thinking) eab222 12 ['submit_answer']
- cycles ended by one turn that added >= 4,000 tokens: 58 of 158 (37%); thinking in that turn >= 3,000: 33

#### stb/none: 57 complete compaction cycles in 16 runs

cycle length in turns: median 18, p10 6, p90 26, min 1; cycles of 1-3 turns: 1 (2%); of 4-6: 7
first context after a compaction: median 7,762, p90 9,290; trigger (pre_tokens of the next compaction): median 26,372; room: median 19,285, p10 17,227, min 16,472
- short cycles (<= 3 turns): 1 cycles; first context 8,052; room 18,868; tokens added in their first 3 turns 18,868 a cycle: thinking 97%, benchmark calls + replies 3%
- other cycles: 56 cycles; first context 7,718; room 19,419; tokens added in their first 3 turns 2,713 a cycle: frame images 48%, thinking 32%, benchmark calls + replies 19%, text 1%
- largest single turns that ended a cycle (tokens added, thinking tokens, run, cycle turns, calls): 32,121 (29,800 thinking) a20648 8 ['submit_answer', 'next_frame']; 26,514 (26,300 thinking) dacf70 22 ['submit_answer']; 24,445 (23,900 thinking) 0a192b 4 ['submit_answer', 'next_frame']; 23,912 (23,300 thinking) fec093 9 ['submit_answer', 'submit_answer', 'submit_answer', 'submit_answer', 'submit_answer']; 23,679 (21,300 thinking) 9869d8 6 ['submit_answer', 'next_frame']; 19,211 (18,650 thinking) fec093 21 ['submit_answer', 'next_frame']
- cycles ended by one turn that added >= 4,000 tokens: 27 of 57 (47%); thinking in that turn >= 3,000: 27

stb/loci: 1220 turns in 11 runs; turns with thinking >= 3,000: 90 (8.2 a run), 5,000: 35 (3.2 a run), 8,000: 14 (1.3 a run), 10,000: 8 (0.7 a run), 15,000: 3 (0.3 a run)
stb/none: 1431 turns in 16 runs; turns with thinking >= 3,000: 64 (4.0 a run), 5,000: 50 (3.1 a run), 8,000: 31 (1.9 a run), 10,000: 24 (1.5 a run), 15,000: 9 (0.6 a run)
stb/loci: turns that add at least 80% of the median room (9,955 tokens): 13 of 1209 (1.1%)
stb/none: turns that add at least 80% of the median room (15,428 tokens): 9 of 1415 (0.6%)
loci cycles with the least room (room, first context, post_tokens, turns, run): (2955, 24057, 8432, 1, '7d7374'); (8278, 17895, 8072, 2, '5e314f'); (8675, 16991, 7583, 3, '5e314f'); (8713, 17617, 7206, 2, '9869d8'); (9310, 16952, 5074, 6, '4d5002'); (9421, 16521, 6561, 8, '946ed8')

Thrash needs three compactions each followed within 3 turns by a refill of the room (p10 of observed rooms 10,166 tokens; median 12,444), so at least ~30,498 tokens of growth in the last ~9 turns.
| case | frames | logged visible tokens in the last 9 served items (no thinking) | tokens the refills need | at least this share must be thinking |
| --- | ---: | ---: | ---: | ---: |
| 5e9f76 | 22 | 12,042 | 30,498 | 61% |
| 5bbca0 | 73 | 13,644 | 30,498 | 55% |
| af642c | 69 | 15,729 | 30,498 | 48% |
| a20648 | 22 | 12,155 | 30,498 | 60% |
| 4f62ad | 62 | 17,937 | 30,498 | 41% |

Thinking in the first turn after a compaction (mean tokens, median in brackets; STB): loci 1,914 (950) against 490 before any compaction
and 578 four or more turns on; none 750 (306) against 383 and 560. VSI and field peak one to two turns later (VSI loci 764, 922 in
turns 1-2 against 290; field loci 862, 806 against 428). The agent re-orients by thinking, about 1.3-1.4k extra tokens a compaction
in STB loci (169 compactions, about 0.23M tokens over 11 cases, 21% of its thinking).

## 7. Task 6: footprint at the forced losses

Context (`pre_tokens`, tokens) at each forced loss; the `context` arm never compacts, its column is its context at the same keyframe.
VSI n = 49 paired videos, field n = 20.

#### vsi: forced losses after keyframes [7, 15, 23, 30] (49 paired runs)

| loss | loci: context at the loss (median; mean) | none | no-loss `context` arm at the same keyframe | loci minus none (paired mean) | loci / none (median of ratios) |
| --- | --- | --- | --- | --- | --- |
| 1 (after keyframe 7) | 19,038; 19,060 | 9,286; 9,444 | 7,493; 7,520 | +9,616 | 2.00x |
| 2 (after keyframe 15) | 26,216; 26,236 | 12,335; 12,123 | 13,272; 13,277 | +14,113 | 2.12x |
| 3 (after keyframe 23) | 25,293; 26,495 | 12,505; 12,830 | 19,015; 19,103 | +13,665 | 2.06x |
| 4 (after keyframe 30) | 24,416; 25,005 | 12,498; 12,439 | 23,960; 24,107 | +12,566 | 2.00x |

vsi/loci: median composition of the context at each loss (tokens)
| part | loss 1 | loss 2 | loss 3 | loss 4 |
| --- | ---: | ---: | ---: | ---: |
| start of the segment (system + tools + prompt or summary) | 7,814 | 10,775 | 11,567 | 12,132 |
| thinking | 2,012 | 4,056 | 3,826 | 3,076 |
| frame images | 3,519 | 3,558 | 3,484 | 3,098 |
| benchmark calls + replies | 1,586 | 1,498 | 1,461 | 1,304 |
| remember call | 3,108 | 4,569 | 4,456 | 3,674 |
| remember reply | 590 | 850 | 861 | 848 |
| recall call + reply | 10 | 429 | 229 | 323 |
| total at the loss | 19,038 | 26,216 | 25,293 | 24,416 |

vsi/none: median composition of the context at each loss (tokens)
| part | loss 1 | loss 2 | loss 3 | loss 4 |
| --- | ---: | ---: | ---: | ---: |
| start of the segment (system + tools + prompt or summary) | 2,551 | 4,865 | 5,565 | 6,069 |
| thinking | 1,393 | 1,721 | 1,679 | 1,476 |
| frame images | 3,427 | 3,390 | 3,396 | 2,993 |
| benchmark calls + replies | 1,379 | 1,419 | 1,425 | 1,259 |
| total at the loss | 9,286 | 12,335 | 12,505 | 12,498 |

fixed prefix (system + tools): loci 6,560, none 1,801; loci tool definitions + core text = 4,759 tokens in every turn

#### field: forced losses after keyframes [7, 14, 21] (20 paired runs)

| loss | loci: context at the loss (median; mean) | none | no-loss `context` arm at the same keyframe | loci minus none (paired mean) | loci / none (median of ratios) |
| --- | --- | --- | --- | --- | --- |
| 1 (after keyframe 7) | 16,554; 16,843 | 8,721; 8,761 | 7,394; 7,656 | +8,082 | 1.91x |
| 2 (after keyframe 14) | 24,379; 25,316 | 15,118; 15,944 | 15,540; 16,435 | +9,372 | 1.54x |
| 3 (after keyframe 21) | 24,890; 24,880 | 14,245; 14,671 | 20,878; 22,902 | +10,209 | 1.65x |

field/loci: median composition of the context at each loss (tokens)
| part | loss 1 | loss 2 | loss 3 |
| --- | ---: | ---: | ---: |
| start of the segment (system + tools + prompt or summary) | 7,679 | 10,127 | 10,913 |
| thinking | 3,180 | 7,181 | 6,766 |
| frame images | 2,476 | 2,336 | 2,325 |
| benchmark calls + replies | 1,553 | 3,688 | 2,625 |
| remember call | 1,362 | 1,085 | 1,352 |
| remember reply | 245 | 169 | 227 |
| recall call + reply | 58 | 392 | 255 |
| total at the loss | 16,554 | 24,379 | 24,890 |

field/none: median composition of the context at each loss (tokens)
| part | loss 1 | loss 2 | loss 3 |
| --- | ---: | ---: | ---: |
| start of the segment (system + tools + prompt or summary) | 2,473 | 4,475 | 5,277 |
| thinking | 1,902 | 5,132 | 4,071 |
| frame images | 2,489 | 2,291 | 2,285 |
| benchmark calls + replies | 1,526 | 3,600 | 2,692 |
| total at the loss | 8,721 | 15,118 | 14,245 |

fixed prefix (system + tools): loci 6,428, none 1,726; loci tool definitions + core text = 4,702 tokens in every turn

## 8. Implications (inference, not measurement)

Everything in this section is a reading of sections 1-7 for the round-1 choices; none of it was tested.

**Reply size / a terse mode.** Replies are 14% (STB), 21% (VSI) and 11% (field) of what loci adds to the context beyond `none`.
The best terse rendering above removes 10% / 14% / 5% of that excess (5.5% / 6.8% / 1.4% of loci's own growth; 0.9 compactions a case
in the STB model; 1.3% / 2.5% / 0.7% of input tokens). Worth doing because it is cheap and loses nothing the agent acted on:
(1) `detail=true` should return the readable text **or** the JSON, not both (3.3% of STB growth, 40% of recall-reply characters);
(2) `what=` should not echo the agent's own notes in full (1.2-1.7% more); (3) a remember reply can drop the run id, the time and the
echo of handles the agent named itself (1.1% STB, 3.6% VSI). A terse mode will not change the compaction count by itself, and will
not remove thrash.

**What moves the STB compaction count more (15.4 a case observed, 16.8 modelled):**

| lever | model effect | basis |
| --- | --- | --- |
| trigger 25k -> 40k (50k) | 15.4 -> 6.9 (5.0) a case; loci / none 3.4x -> 2.7x (2.6x) in the 16-case model; room 12.2k -> 27.2k (37.2k) | section 3 |
| remove loci's fixed footprint | -1.1 a case for each 1k; all 4.8k: 15.4 -> 11.1 | sections 2.1, 3 |
| thinking | 49% of loci's growth; loci adds 58.6k a case over `none` and thinks 1,360 tokens in each `remember` turn; the first turn after a compaction thinks 1.9k | sections 2.2, 6 |
| terse replies (v2 + q4) | -0.9 a case | section 3 |
| smaller summary (1.1k larger than `none`'s and a second copy of the store) | each 1k less raises the room by 1k (same as footprint) | sections 4, 6 |

The trigger is the largest lever and the one that also removes the thrash condition: the largest single turn in a finished
loci case adds 18.8k tokens (17.8k thinking) against 12.2k of room at 25k and 27.2k at 40k (the lost cases may have had larger
ones). The footprint is next: 4.0-5.3k tokens in Claude Code's context against the 2.7k + 0.4k (tool text + core) written
down, and 38-52% of loci's extra input tokens, though those are cache reads (cheap in money). Both are host settings, not loci
text. Whether loci's tool definitions can be made smaller or deferred in Claude Code was not looked at here.

**Re-grounding (a hook that pushes the brief; custom compaction instructions).**
- The summary already restates 80-100% of the store's handles with the positions the agent wrote, so a pushed `recall(brief)` (median
  1,049-1,105 characters, about 510-535 tokens) adds mostly what is already there. +508 tokens a compaction is +7.8k a case (+3.8% of STB
  growth), as much as the whole terse saving, for an unknown gain.
- The agent recalls when a question is near: 71% against 30% (question pending / not, STB); 69% at the loss just before the VSI
  questions against 12-31% at the others; the driver sends the same "Continue the mission." after every loss, so the difference is in the
  summary and the agent's own state. At question time it already reads in 53-58% of asks. In STB 70% of the memory answers are
  `unknown` (41 abstentions on answerable questions, 10 correct): 19 of the 51 after lookups that all missed, 19 after a lookup that
  returned a placed thing, 13 with no lookup. A push after compaction is unlikely to change that; if tried, VSI losses 1-3 (no
  question for 8+ frames) are the place, and only if the store holds content worth reading.
- The first call after a compaction follows the summary's "Optional Next Step" (it names `remember` in 49-57% of summaries, `recall`
  in 9-14%); a next step that names recall goes with 47-56% recalls against 36% (not significant: p = 0.41 STB, 0.06 VSI). Claude Code
  appends "Resume directly - do not acknowledge the summary, do not recap" to every summary (634 of 634). The compaction hook
  events (PreCompact; SessionStart with source compact) are where a re-grounding instruction could be injected; I did not check
  here what they allow, nor whether `/compact <instructions>` can change the appended text.

**Compaction threshold.** At 25k loci has 12.2k of room, `none` 18.4k, because its first context after a compaction is 14.3k:
7.5k cached prefix (4.0k of it loci's definitions) and about 6.8k of summary and carried messages (`none`: 3.6k + 4.3k). Thrash is three
refills of that room in a row; finished loci cycles are 1-3 turns in 21% (`none` 2%) while thinking bursts of 8k+ are *not* more
frequent in loci (1.3 a case, `none` 1.9): the same bursts meet a room one third smaller. Do not read the 25k loci result as loci's
cost at another trigger: the model puts loci at 6.9 compactions a case at 40k and at 2.7x `none`.

**Where the weight is.** In STB loci roughly doubles the context growth (2.14x on the 11 shared cases) because the agent thinks
(+58.6k) and writes (+29.1k) about each frame (2.55k tokens a frame against 1.19k); loci's replies are 14% of the excess. Its fixed
footprint is 52% of the extra input.

## 9. Scripts and files

Everything is in `scratchpad`
(run with `uv run --project <repo> python SCRIPT`; set `PYTHONIOENCODING=utf-8`). Order: `norm.py all` (builds `cache/`, the normalised
streams, 20 MB), `calib3.py` (writes `coef.json`), `anatomy.py` (writes `anatomy.json`), then any of:

| script | does |
| --- | --- |
| `norm.py`, `ledger.py` | normalise Claude Code streams (VSI/field transcripts, STB exec `events`); turns, segments, exact growth |
| `calib.py`, `calib3.py`, `calib4.py`, `check_totals.py`, `check_scale.py`, `check_output_tokens.py` | chars per token, thinking persistence, totals against the CLI's usage, split error, output-token check |
| `anatomy.py`, `report1.py`, `report1b.py`, `totals.py`, `bases.py` | token anatomy, side-by-side and paired tables, input totals and cache split, fixed prefix |
| `replies.py`, `report_replies.py`, `recall_parts.py`, `remember_args.py`, `longest.py` | reply distributions, parts, longest replies, remember arguments |
| `terse.py`, `threshold.py`, `paired11.py` | terse counterfactual, compaction model and trigger sensitivity, the 11 shared STB cases |
| `compaction_anatomy.py`, `summary_content.py`, `summary_coverage.py`, `recall_predictors.py`, `quote_check.py` | summaries and the next 3 calls |
| `stb_windows.py`, `question_time.py` | ask windows and question-time recalls |
| `thrash_tail.py`, `thrash_sources.py`, `thrash_cycles.py`, `thrash_bursts.py`, `post_compaction_thinking.py` | thrash |
| `footprint.py` | context at the forced losses |

Outputs: `out_*.md` (the tables above), `coef.json`, `anatomy.json`, `replies.json`, `compactions.pkl`.

## 10. Cross-checks and caveats

- Sum of per-turn contexts equals the CLI's own per-invocation result usage in all 165 loci and `none` streams that carry one (ratio
  1.000; totals e.g. VSI loci 53,028,038 and none 15,550,177). VSI loci 1.08M + 0.10M compaction calls = 1.18M and none 0.32M + 0.05M =
  0.36M reproduce the known 1.18-1.21M and 0.37M. STB turn sums (2.03M, 1.27M a case) are within 3.5% of the known 1.97M and 1.23M.
- The split of a turn's growth into sources is an estimate (regression weights); the total per turn is exact. In STB loci the
  unscaled parts fall 8% short of the growth (120 of 1,207 turns are off by more than 25% and 300 tokens; probably turns whose thinking the
  events under-size, not verified), so the scaling spreads that gap over all parts of those turns.
- The `thinking_tokens` events are Claude Code's estimates; thinking + calls + text pass the output-token check (1.02-1.05).
- The recall-after-compaction rates differ from `stb_compactions.py` / `step_review.py` by definition (frame calls counted or not);
  mine reproduce VSI 34% (step counted) and give STB 37% (frame calls not counted) against 39% there (my count stops at the next
  compaction).
- "A question was pending" is detected from the text: a frame reply that contains "Questions" and "Q1", until the next `submit_answer`.
- Model-level counterfactuals (terse, trigger, footprint) hold the agent's calls and thinking fixed; none is a measurement. The
  capacity model overshoots the observed compaction count by 9% (loci) and 25% (none).
- One model, one effort level, one 25k setting. The 5 lost STB loci streams make loci's STB token costs a lower bound.
- Another agent's files share the scratchpad; the ones in section 9 are mine.
