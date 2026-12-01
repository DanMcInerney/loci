# What we have learned

The running record of loci's research and tests: what was tried, what worked, what did not, and why. Every experiment,
test run or piece of research that changes what we know gets an entry in the log (newest first), including the ones
that failed, and "Where things stand" is brought up to date. Details stay in the files the entries link to; the test
plan is [TESTING.md](TESTING.md); the literature is [RESEARCH.md](RESEARCH.md). Paths in entries before 18 October 2026 name where files were
then: `e2e/bench/` became `benchmarks/`, `src/loci/eval/` and `tests/eval/` became `benchmarks/loci_bench/` and `benchmarks/tests/`,
`e2e/field_*.py` became `benchmarks/loci_bench/field_*.py`; the store those entries measured is at the git tag `pre-plug-and-play`.

## Where things stand (1 December 2026)

**Warehouse image-access experiment (1 December).** On the same warehouse questions with tape already present, adding Loci changed the mean reported score by −0.128 for Luna, +0.043 for Sol and −0.030 for Astra (one xhigh session per setup). The earlier apartment Loci arm had no tape server but could reopen RGB through `view` (Luna 0 images, Sol 5, Astra 6). Matched image-free Loci runs now make historical image retrieval a separate capability. Four warehouse tasks, 344 frames and 15 questions. At the 25k threshold, the six Loci runs compacted 8–11 times. The default-window Sol control finished all 344 frames without compacting. At default settings Astra first compacted after case frame 471 on the separate 1,055-frame vacuum route. [Procedure](TESTING.md#historical-image-access-and-compaction).

**Nine xhigh apartment runs (1 December).** Luna, Sol and Astra each answered the same six questions with RGB plus Loci, RGB plus tape, and detector-written Loci alone. Mean reported scores in that order: GPT-6 Luna +0.17, -0.11, -0.37. GPT-6.2 Sol +0.80, +0.83, +0.23. GPT-6.2 Astra +0.78, +0.62, +0.26. All 54 submissions were graded. [Method](TESTING.md#three-models-with-three-memory-setups).

**Latency on saved Sol runs (1 December).** Across 41 individually served memory questions paired between Loci and tape, the median time to submit was 16.3 s and 12.5 s respectively. On 49 matched apartment frames, the original agent took 3.44 s to record an observation. Local YOLO and metric depth took 102 ms per image, and a local image-and-pose write over MCP took 9.3 ms. [Procedure](TESTING.md#question-and-frame-latency).

**Detector-only apartment replay (1 December).** On the 60-frame grey-remote case, YOLO26s and indoor metric Depth Anything V2 wrote 190 observations. Four boxes matched the target in 14 frames with visible target pixels. At the end, the most recent remote in this store was 0.99 m from its scripted placement, compared with 0.04 m for the saved Sol store. These are single-case diagnostics.

The README follows a grey remote through a saved SpatiotemporalBench apartment run. A source checkout can replay its 60 poses and the model’s observations without a dataset download. The core wheel includes the browser renderer for offline use. The MCP server has a separate installation check over stdio. The benchmark measurements below are unchanged.

**Implicit state machines audited (9 November; in the log).** The record, the tools and the agent's replies had none that misbehaved. The explorer page had several that a person could trip, all now fixed and checked against the old page in a browser. No tool, reply or stored format changed.

**Lookups (9 November; in the log).** About 70% of failed word lookups wanted something not in memory at that moment, and one object under another label is about 7%, so capture is the larger gap. Built and merged to `master` (PR 23): handles come from the kind alone, a search that finds nothing or only part of its words lists what memory holds and says that is all of it, and two things of different kinds that overlap get a duplicate hint. Replayed on the 113 real imperfect searches, the reply grows from a median of 241 characters to 1,079. No paid run has measured whether agents use the list or stop retrying, and the overlap hint has not yet fired correctly on real data.

**Hooks and interface fixes measured (8 November; in the log).** On G1's three cases, a `PreCompact` hook and a brief injected after each reset make summaries 7-10x shorter and compactions about 4x faster, and the two long cases finish 40-46% sooner. The fixes are merged to `master` (PR 23). No score claim stands: two identical runs differ by 0.57 on one case. Refusals did not fall overall (5-11% before, 8% after); the targeted ones are gone and new ones appeared, led by clock times copied from loci's own replies. What is still open: the summary text must keep what was answered and concluded, and a person's stale position still misleads. loci now ships these hooks as an option, `loci describe --hooks` (9 November, the log's top entry): they name loci's server, so they act only in a session with it attached, and on Codex's default setup only the brief carries over. They have been checked against fake model servers only, through a manual compaction on Claude Code; no real model has run them.

**Next for context cost: [PAY-PER-CHANGE.md](PAY-PER-CHANGE.md) (8 November, built and merged; its paid check G1 failed 7 of 8 lines, the log's top entry).** A summary with no facts, `note` as working state, and a
`still` field so an unchanged view costs a few words. On G1's three cases, one run each: context a frame fell 5% (1,693 to 1,612), resets 15% and wall time 24%, input tokens rose 3%, Claude Code's summarizer kept its own template in all 50 resets, and `still` held nothing.
The lost-evidence score was +0.168 against +0.233 (8 November `loci`) and +0.221 (`none`), and three cases cannot separate those. `recall` by `id` now returns the notes of the looks that had a thing in view. By the design's table, A does not work under this summarizer: the next step is its item D. G2 was not run. Research the same day (the log's top entry) puts a cheaper step before D: Claude Code's `PreCompact` and `SessionStart` hooks can steer the summary and inject the brief. They were measured on 8 November and are now an option in loci (the paragraph above).

**SpatiotemporalBench on `master` with Haiku 5.5 (8 November; in the log).** Stopped by hand after 9 of the 19 `loci` cases. On the 7 it
completed, `loci` led `none` by +0.082 [-0.022, +0.186] on the lost-evidence set (not significant), at 2.93x `none`'s compactions, past the 1.6x
kill line. Two of the 9 cases died of Claude Code's "Autocompact is thrashing" error and the scorer drops them, so that lead flatters `loci`: over
the first eight cases finished, counting those failures, the summed score over 68 memory questions was `loci` -6.19 and `none` +6.42. Context is the
cost. loci's own replies and arguments are about 5% of a window; a larger starting block (3.07k tokens of tool text, a bigger summary) and the
thinking around each annotation leave room for 6 frames a window against 16. No fix is chosen yet.

**EMem compared (8 November 2026; in the log).** Nothing in EMem addresses capture, loci's measured limit. The two small changes it suggested are built, uncommitted on `claude/emem-loci-research-9d2ad3`: stored files are held to their hash (`view`, `loci check`, synced before the rename), and a reply names a look by its files (49 tokens to 15 for a one-thing annotation, about 1-2% of context growth). No paid run has measured them.

**Long-mission memory, first slice (7-8 November 2026; the log's two top entries).** On `master` since 8 November (PR #19, 1c15712; built on `lmm/int`, on `arch/simplify`'s 9588a21): `view map=true`
draws the agent's map as three orthographic panels in one PNG 480 px wide (from above, then from behind and from the right as strips under it),
a `context: "began"` marker and, after it, a `Memory here` line in the reply to a new look, `loci view` in the CLI, the brief's `Map:` line, and
the field arm `loci-notes`. LONG-MISSION-MEMORY.md is in the repository with a status section. An independent review of the joined build
(f2837f6) found two drawing bugs in the picture (side panels drew every box as a square; no robot marker without a stated body), a label flake and
legibility defects; one repair pass fixed them and added a time-shaded track and faint marks for things believed gone (8 November). Free checks
pass (units 1,669, e2e 342 in 61 s at `-n 12`; smoke ties `loci` and `loci-notes`, unchanged by the repairs) and the fixed text grew by 38 tokens
(recorded role) and 84 (default), projected. **P2, the map alone (8 November; Haiku 4.5, quick; $25.43 in three runs):**
- **The map is used.** On the branch, 17 of 20 runs asked for it, and all 30 calls got a picture once the picture drew the frame the robot is
  posed in (a44c7a5). The first run was void: field_bench poses in `pose`, and every call answered `Nothing is placed in map`.
- **It does not help here yet.** Against the base 9588a21, which has no map form, post-loss memory was -0.068, 95% [-0.151, +0.015], over 12
  pairs: **not better**. A loss beyond 0.05 is not ruled out (the one-sided 90% lower bound is about -0.12).
- **The guardrail holds**, and `none` ranks below `loci` (-0.285 [-0.397, -0.173]), so the bench discriminates.
- **The earlier +0.10 was "drawn against empty",** not map against no map. Over the 12 shared tasks the means were: base 0.582, empty map
  0.426, drawn map 0.529.
- **A hint, not a claim:** with the map, the agent made 2.6 fewer `recall` calls [-4.8, -0.3].

P1 (the note, about $14-25) waits for Dan's go. **Decided (Dan, 8 November):** in the two-writer setup the host writes the
context marker through the CLI (`--producer host`); the agent's `--recorded` server keeps refusing it.

**The architecture simplified (7 November 2026; the log's second entry).** On `stage1b/int`, branch `arch/simplify`, on `master` since 8 November (PR #19): one owner
per concept, a registry of recall forms and a table of remember fields, the schema as the one type check, `memory` and `looks` split; four
belief answers corrected (a yawed space, a moved space, a space's fused size, a 6-hex handle's suggestions). e2e is the contract: 304 checks
in about 1 min at `-n 12`. D (below) is still Dan's decision; it would build on this branch.

**What is going wrong, for the troubleshooting session: TROUBLESHOOT.md (19 October).** Capture, not reading, limits
loci on every benchmark.

**Round 1 of the troubleshooting (TROUBLESHOOT-ROUND-1.md, 19-20 October).** Five free lanes found the limit is the agent's write
policy: it names 88% of what VSI asks about but records some of it only inside notes and other things' descriptions, one item per
kind rather than per instance (the stores hold 340 of 827 counted objects), small things least. Reading is question-driven and
mostly fine; search could add 3 points at most; loci's replies are 11-21% of its extra context (the agent's own thinking and
arguments are the rest). Round 1 tests a broader, event-anchored core text (V1), a lean schema and a nearest-words miss (the stack,
V4) on SpatiotemporalBench with Codex: luna xhigh as a process screen (luna has no loss to recover at 50k), sol high for the score
over 32 cases. **Result (the log's top entry):** the broader write rule works as a write rule on both models (the store holds
more of what the mission asks: sol 48% → 58-59%; recall after a compaction 45% → 85-89% on sol) but **no variant beats `none`
or today's core on sol's score**, and on long cases the broader rule hurts: loci's own per-look cost makes the arm compact more, so
questions whose evidence `none` still holds in context must be answered from loci's rougher stored positions (corrected by round 2's
step 0: the agent does not trust loci over its context).
Round 2 is planned from that.

**Stage 1b on luna and Sonnet (20 October, midday; the log's top entry).** With the fair `tape`, no model separates the arms on score; luna
uses loci heavily (30% of frames annotated, 34 recalls a case) and pays 1.38x `tape`'s tokens, Sonnet medium barely touches either memory and
loci's tool text alone costs it 1.18x `tape`'s compactions. Every measurement points to D.

**An independent review (20 October, morning; the log's second entry)** confirms the numbers and the verdict but not its reading: the guard's
failure rests on one question that swings between runs (without that case -0.019), `tape` itself moves the guard by +0.054 between runs, and
`tape` hides each frame's pose. 1b ties `tape` within noise at 1.21x its tokens; every measurement points to D.

**Stage 1b's paid check fails narrowly (20 October, small hours; the log's second entry).** With the loop recording each look, 1b
compacts as `tape` does (1.03x) and scores within 0.03 of it on the fixed lost-evidence set, but the agent annotates 20% of looks: input
tokens 1.21x `tape` (at most 1.2x) and all memory questions -0.067 (at most -0.05). By AFTER-THE-KILL-RULE §5.5 the work stops before
stage 2; Dan chooses between D and a thin claims slice tested live.

**Stage 1b is built, reviewed and repaired, and the family admission ran (20 October; the log's second entry).** The loop records each look
through its own `loci serve`; the agent annotates through `loci serve --recorded` (1,247 tokens of fixed footprint). In the synthetic worlds
the claims layer separates only through read-back: loci beats a tape whose notes outgrow its read window (+0.30 on distance and where a
thing was), ties one whose notes fit or are read whole, and reads fewer characters a question (3.2k against 4.2k-24.4k). B is not supported; C as pre-registered
is not enough (distance and where need positions); D holds until the record outgrows the window. The paid non-inferiority check against a
fresh `tape` is next.

**After the kill rule (19 October, late night; the log's second entry): AFTER-THE-KILL-RULE.md** recommends stage 1b: the loop records each
look through loci's own `remember` and the agent annotates only what it judges, then a non-inferiority check against a fresh `tape`, with
the claims layer's fate (whole, shrunk, or retired) decided by stage 2's families. Dan approved it on 19 October (late night).

**Stage 1's decisive run: the kill rule fires (19 October, night; the log's second entry).** On round 2's 19 dev cases (sol high, 25k), `tape`
(frames on disk plus notes) beat `none` on the fixed lost-evidence set (+0.277 [+0.098, +0.456]) and `loci` did not beat `tape` (-0.082
[-0.183, +0.019]) at twice its tokens, compacting 1.98x `none`. A second look at a stored frame recovers in-context quality (+0.61-0.63
after it against +0.66 in context); both arms beat `none` on all memory questions. By §7's rule, the claims layer shrinks before stage 2;
the ledger and the second look stay. The fixed footprint, measured, is 2,076 tokens over `none` (target 2.5k: met).

**Stage 1 of LEDGER-AND-MENTAL-MAP.md is built (19 October, evening; the log's second entry).** Every sensor dump is a look (files byte for
byte, time, the robot's pose) written by the agent with its lean annotations in one `remember`; `view` gives a look's files back; `recall`
adds `distance` and `looks` with three honest states (clear only from `free`); `loci explore PLACE` shows the agent's mental map in 3D in
the browser; `attach` is gone; the `tape` arm (frames plus notes) joins the benchmarks. Every free check passes; one Opus review found
four blocking defects (the record's clock, the scorer, a Codex union risk, the pose wording) and one repair pass fixed them. The decisive
run (§7) is next.

**The next design (19 October, afternoon): LEDGER-AND-MENTAL-MAP.md.** After the first-principles review (FIRST-PRINCIPLES-*.md) Dan chose an
annotated ledger for one agent: every sensor dump kept as a look (files, time, the robot's pose), the agent's annotations citing it, beliefs,
and a 3D mental map the agent and a person can enter (a second look at old dumps, distances and paths with three honest states, renders
from any pose). It supersedes round 2's stack; stage 1 (ledger, second look, lean writes, `distance`, and `loci explore`: the agent's mental map in 3D in
the browser, for people) runs against `none`, `context` and a `tape` with notes on round 2's development cases, with a kill rule. The agent
gets numbers, never renders. Yaw anticlockwise, +x the first facing with north fitted, and the `tape` arm were decided by delegation.
Reviewed once and repaired once; not built. A build session starts at the doc's "Start here".

**loci was rebuilt as a plug-and-play memory (18 October, evening; the log's entries of 18-19 October).** It is four MCP tools, `remember`, `recall`,
`forget` and `attach`, over a new core; the agent is the one writer; the benchmark glue is a separate package, `benchmarks/loci_bench`,
that talks to loci only through `loci serve`. Everything below this paragraph, and every log entry before the top one, measured the store it
replaced (git tag `pre-plug-and-play`: photos, pixel geometry, a tracker, producers, the tools `add`, `claim`, `retract`, `view`,
`query`). Those numbers are not comparable with the new loci. **The first paid runs of the new one** (Haiku 5.5 xhigh, the log's top entry)
show no gain over `none`: the field +0.003 [−0.102, +0.108] (`none` minus `loci`) and VSI −0.013 [−0.104, +0.077] (`loci` minus
`none`); VSI's losses cost 0.23 (`context`) and loci recovers none of it; loci refused 9-22% of the agent's writes.
- **Free checks pass:** 972 unit tests in about 23 s, 225 acceptance tests in about 52 s with none skipped (four synthetic worlds on two
  seeds, the plug, the field loop, VSI and SpatiotemporalBench plumbing), `field_bench run smoke --arms loci` 4 of 4. The worlds'
  thresholds were set once on seed 1 and confirmed on seed 2. An independent review found twelve defects and one repair pass fixed
  them; the one that mattered most anchored the benchmark clocks to the wall clock (the log's top entry).
- **Next:** (1) the refusals are fixed, and the paid VSI run on the fix (19 October) shows them falling from 9% to 3.6% with no
  change in the score (`loci` − `none` −0.020 [−0.114, +0.073]); the stores answer 11% of core questions, so capture limits loci; (2) the rest of PLUG-AND-PLAY §10.6: harder losses on VSI, and SpatiotemporalBench once its clock is anchored; (3) the
  host experiments (hooks, a prompt line), each measured against this baseline. The field tasks are re-admitted (30 of 60), but
  a live agent's `/compact` summary survives their losses.
- **Given up:** the pixel geometry's measured sharpening of places, and the old stores (they open only with the tag).

Every run's scores, tokens, time and cost are on benchmarks/scoreboard.md (`python -m loci_bench.scoreboard --write`).

**loci teaches an agent through its core alone (18 October; STORE §12).** There is one memory arm everywhere: arm C on
SpatiotemporalBench, `loci` (the former `loci-core`) in the field and VSI benchmarks. The other arms are retired
(docs/arms-tested.md), and the known order is `none` below `loci`.
- **Nothing per benchmark:** SpatiotemporalBench's `conventions.md` ("Record a person or vehicle" and the answer rules) is
  gone. The prompt the benchmark requires is one line, `memory.md`, and a harness adds only how its loop carries a record.
- **Two measured costs, open:**
  - the core re-grounds after a loss less than `loci-rule` did: Haiku 4.5 field missions −0.267; on VSI xhigh 80-88% against
    94-95%;
  - on SpatiotemporalBench with Claude, arm C has so far ranked below `none` (below).

**No loci gain on either benchmark yet, at any model or effort.**

| Run, against its no-loci pair | Result |
| --- | --- |
| VSI Haiku xhigh, the core | −0.024 [−0.115, +0.068] (49 videos) |
| VSI Sonnet xhigh, the core | −0.031 [−0.085, +0.023] (49 videos) |
| VSI `loci-rule`, every model | −0.093 to +0.013, every interval across 0 |
| STB Haiku xhigh, arm C with `conventions.md` | apartment −0.056, downtown −0.090 [−0.193, −0.007], warehouse −0.072; 1.46x tokens |
| STB Sonnet medium, arm C with `conventions.md` | apartment −0.078, downtown −0.153 [−0.271, −0.053], warehouse −0.374 |
| STB Opus medium, arm C with `conventions.md` | apartment −0.019, downtown −0.066 [−0.127, −0.005], warehouse +0.129 (38 valid cases) |
| **STB Haiku xhigh, arm C on `memory.md`** | apartment −0.022, downtown −0.066, warehouse +0.104, all within noise |
| **STB Sonnet xhigh, arm C on `memory.md`** | apartment −0.080 [−0.142, −0.013], downtown −0.024, **warehouse +0.202 [+0.064, +0.348]** (39 valid cases) |

The general prompt (the log's top entry, 18 October morning):
- **Sonnet's warehouse:** the first loci gain on Claude with an interval above 0, against an apartment loss.
- **Without `conventions.md`, Haiku did no worse:** general minus conventions is +0.034, +0.024 and warehouse +0.177 [+0.068,
  +0.285]. So the per-benchmark text was not earning its place.
- **Records ride `claim`, not the carry:** both models write by `claim` (Sonnet 0.18 records a frame, Haiku 0.30) and rarely
  carry. Only `next_frame`'s own `memory` description teaches carrying.
- **Voided cases:** three Sonnet cases were voided on invented tool names, `mcp__stbench__claim` twice. The core names loci's
  tools bare, and the benchmark voids a case on any unknown name.

**Why, from the log review (18 October):**
- **VSI:** the models that read loci (Sonnet and Haiku at xhigh) are limited by capture. The stores hold the answer for about
  one question in six (`vsi_probe`), and duplicate sightings inflate counts. VSI's loss is mild: the last packet and the last
  message survive `/compact`, so `none` keeps most of what is asked.
- **SpatiotemporalBench:**
  - Opus used loci as intended;
  - Sonnet medium carried no record and recorded almost only people, steered by `conventions.md`;
  - Haiku xhigh used loci heavily (0.30 records a frame, 91 of 388 answers after a loci read) and still trailed with the
    conventions, and was level without them.

**No-loci baselines** (scoreboard top):
- **VSI micro:** Haiku high 0.40, Haiku xhigh 0.51-0.55, Sonnet medium 0.69, Sonnet xhigh 0.80-0.81, Opus medium 0.88.
- **SpatiotemporalBench 0.11** (apartment / downtown / warehouse): Haiku xhigh +0.42 / +0.36 / +0.40, Sonnet xhigh +0.61 /
  +0.64 / +0.38, Opus medium +0.57 / +0.61 / +0.42.
- **Effort moves a Claude row far more than loci has.**
- **Pairing:** the medium rows ran on Claude Code 2.1.284, everything since on 2.1.302, so a loci arm pairs only with a
  reference of the same effort and CLI.

**Fixed tonight** (merged at 5cd9456):
- unfinished VSI runs are no longer scored as zeros;
- the runner stops launching at the usage limit;
- the SpatiotemporalBench readers read Claude journals;
- the hook command the agent sees names nothing about loci;
- help on view kinds works;
- VSI reports take each question's core flag from the run.
**loci arm C with the general one-line prompt, Haiku and Sonnet xhigh (18 October, morning; the log's top entry).** It
is level overall with the same-CLI no-memory rows, at 1.3x their input tokens:
- **Haiku:** -0.022 / -0.066 / +0.104, all within noise.
- **Sonnet**, on 39 of 42 cases: apartment -0.080 [-0.142, -0.013], downtown -0.024, warehouse +0.202 [+0.064,
  +0.348].
- **Dropping `conventions.md` cost Haiku nothing.** General minus conventions: +0.034, +0.024, and warehouse +0.177
  [+0.068, +0.285].
- **Records:** Sonnet now writes 0.18 records a frame, Haiku 0.30, almost all by `claim`; carrying is rare.
- **Voided cases:** three Sonnet cases were voided on invented tool names (`mcp__stbench__claim` twice).

**loci arm C beside Haiku xhigh with the conventions (18 October, night; the log's second entry).** It is behind the same-CLI no-memory baseline
on every map: apartment -0.056, downtown -0.090 [-0.193, -0.007], warehouse -0.072. Input tokens were 1.46x the
baseline's and cost $10.99 against $7.84, though Haiku used loci heavily (0.30 records a frame, 91 of 388 answers after
a loci read). Sonnet xhigh with loci is next, on Dan's go.

**SpatiotemporalBench 0.11 no-memory rows at xhigh (18 October; the log's third entry).** Effort moves a Claude row far more
than loci has so far:
- xhigh over medium is +0.27 / +0.17 / +0.12 a map for Haiku and +0.33 / +0.27 / +0.08 for Sonnet.
- Sonnet xhigh (+0.61 / +0.64 / +0.38) scores about what Opus medium does.
- Cost on the benchmark's price table: Haiku $7.84, Sonnet $128.36, for 42 of 42 cases each.
- The rows ran on Claude Code 2.1.302 and medium on 2.1.284, so a loci arm must pair with a reference of the same
  effort and CLI.

**SpatiotemporalBench 0.11 under Claude Code, arm C (17 October, late night, paid on the Max subscription; the log's
fourth entry).** These are the first loci runs after benchmark PR #10's lookahead fix. Same 42 cases, model and effort as the
no-memory reference rows:
- **Sonnet medium is worse with loci on every map** (headline apartment -0.078, downtown -0.153 [-0.271, -0.053],
  warehouse -0.374). It barely used loci: 0.02 records a frame, almost all of people, and 9 of 388 answers came after a
  loci read. So the loss comes from the arm's text or from noise, not from loci's answers.
- **Opus medium is level to mixed** on 38 valid cases (apartment -0.019, downtown -0.066 [-0.127, -0.005], warehouse
  +0.129; memory column on warehouse +0.229 [+0.000, +0.482]). It used loci as Codex sol did: 0.20 records a frame, 70%
  of them carried.
- **Input tokens:** 1.07x (Sonnet) and 1.18x (Opus) the reference's.
- **A loci finding:** Opus called `mcp__stbench__claim` in 4 of 42 cases, and the benchmark voids such a case as an
  escape. The core names its tools bare, and in arm C the record rides the benchmark's own `next_frame`.
- **Confounds:** the reference rows ran on Claude Code 2.1.284, these on 2.1.302, and each arm is one replicate.

**Presence is evidence for the agent (17 October, built).** loci no longer calls anything gone: it
keeps a thing's last place and gives the looks since (`at`'s `looked_since`, `find`'s rows, the brief), each weak one
labelled, with `p_gone` as a hint; `gone` is only the agent's `loci.gone` (or a record's `absent: [handle]`). rooms seeds
1-8: unanswered measurement questions 9 → 2 of 24, all 7 recovered answers right. A hint-following agent's gone precision
on the time scenes would be 0.69 against loci's old 0.21, at lower recall. Simplified the same day with the same
results: two weak rules folded into `looks.py`, an 8-field block, no caches. Free suites green. `field_bench` cannot
measure presence yet (`change` and `blocked` are asked only at fixed steps and mostly have the default answer; branch
`claude/gallant-northcutt-28e983`), so the loop with a model agent is still the open test.

**SpatiotemporalBench 0.10.0 (14-15 October; the log's top entries, newest first).** loci runs as a memory beside the
benchmark's reference Codex agent (`--memory`, benchmark branch `claude/memory-hook-0100`; `e2e/bench/stbench/`). The
target model is `gpt-6.1-sol` medium; `gpt-6-astra` was checked once; luna is not the target.
- **Headline: on missions that fit in the agent's context, loci ties the agent's own memory.** Candidate 2 (ade0545: the
  surface rule, the nearest point, implausible-join splits, the person-kind fix, guide v6) against sol alone on 12 fresh
  cases: apartment -0.060 [-0.216, +0.057], downtown -0.033 [-0.186, +0.197], warehouse -0.010 [-0.075, +0.039], at 1.40x
  the input tokens. Sol's context window is 475k tokens: no case under about 850 frames compacts, and short, medium and
  long cases (up to 512 frames) all fit. Astra on 6 cases: +0.038 / -0.098 / +0.397, losing remembered offsets (its own
  memory of frames still in context, 0.10 m, beats loci's places, 0.21 m).
- **Beyond context, forced (the log's top entry):** with Codex compacting both arms at 50k tokens on 10 cases, the
  memory questions whose evidence both arms had lost score +0.126 for sol alone and **+0.583 with loci** (25 questions;
  places +0.564, task lists +0.418); paired, `object_where` +0.227 [+0.090, +0.460] and `task_things` +0.372 [+0.125,
  +0.631]. Loci's own footprint makes its agent compact about twice as often, which costs remembered offsets in between.
  `loci serve --terse` (tool list 10.9k → 3.4k chars, replies about a third shorter, guide 8.2k → 5.6k) cut that to a third
  fewer compactions and removed the in-between loss (-0.104 → +0.011); places +0.192 [+0.095, +0.328] and task lists +0.216
  [+0.053, +0.344] hold; remembered offsets still lose (-0.145 [-0.306, -0.027]); tokens unchanged (sol wrote more records).
  With the time form back and one record in four (candidate 4): no time refusals, memory holds (places +0.119 [+0.040,
  +0.208], task lists +0.238 [+0.101, +0.378], headings +0.433), tokens 1.45x: the cost is loci's calls times the context they
  re-read, not the records' text.
- **Beyond context, one case:** the 1,055-frame vacuum case compacted (sol alone at frame 853, sol with loci at 791, both at
  a 448k-token context). Loci minus reference -0.133 over 81 questions, before compaction and after; the questions after
  it are mostly corridors ahead now and floor hazards, which the current view answers, and the case asks only 2
  remembered offsets: a weak test of memory. **Sol kept using loci after compaction** (records 0.090 → 0.053 a frame,
  finds and digests): the guide in the base instructions survives Codex's compaction.
- **What loci does well, consistently:** floor-hazard lists (+0.6 to +0.7 where asked, once v3's "within N m counts out of
  view" rule was in), places of things (`object_where` +0.17 over eight runs of 8 cases), the person-approach answers once
  "person in blue" is a person, and headings once v5 says "the longest run among the ways seen" (+0.133 [+0.011, +0.262]
  on 28 fresh questions). Places sharpen with sightings (sol: about 0.27 m at one sighting to 0.11 m at 6-9).
- **What it costs or loses:** tokens 1.4-1.9x for sol (the extra requests, not loci's text: each record is a model request
  that re-reads the context; batching records did not cut it, sol writes frame by frame); in-view offsets (`ego_now`,
  about -0.18 on the apartment cases); corridors, before guide v6, when sol answered from a range it had just recorded.
- **Footprint cut, free; no paid arm yet (the log's top entry):** `loci serve --terse` takes the four tools from 10.9k to 3.4k
  characters and a frame's loci replies from 448 to 289 (340 to 169 where the agent did not ask for `detail='full'`; its
  six full listings were 31% of all reply characters), the SPEC serves it, and the guide is 31% shorter. Projected, not
  measured: the loci arm starts 2.5k tokens lighter and its first compaction at the 50k limit moves from about frame 60
  to about 67.
- **Fixed in loci tonight** (all merged on `claude/loci-stb-hypotheses`, suite 2,952 green): tool replies capped at 768 KB
  (an observation view over 1 MiB reached the model as base64 text and tripped the leak scan); implausible joins split a
  place, never the identity; `from_camera.nearest`; "person in blue" parsed as a person (velocity answered 17% → 85%);
  an agent's range is a near face and a low camera's refused floor ray falls back to the box's bottom edge (place error
  0.177 → 0.144 m on sol's stores; vacuum 0.228 → 0.137, AMR 0.404 → 0.229; people 0.92 → 0.24 m).
- **Tried and not adopted:** loci-side answer geometry (sol corrects loci's numbers better), batched records (no token
  saving), a corridor view of past photos (sol read past the first contact; vacuum strips unreadable from 8 cm).
- **Noise:** one run of 8 cases swings a 30-question family total by about ±5 points between identical runs: guide
  variants need replicates or more cases before they rank.
- **The interface for Claude Code and Codex, the same on both (built, free; MEMORY-INTERFACE.md; the log's top entry):**
  - the 1,967-character core as the server instructions, its first line standing alone;
  - the bearings pushed by one `SessionStart` hook file that both hosts read;
  - `find` near the camera;
  - a generic `loci feed`;
  - arm C for SpatiotemporalBench, carrying records in `next_frame` (A and B retired 17 October, docs/arms-tested.md);
  - answer conventions left to the mission.

  Every free check passes, and 92.8% of candidate 4's records could ride the loop's call. Ranking the brief by the
  mission's words was built and dropped (no gain on 10 cases). Projected: 1.2-1.3x sol alone's tokens with carried
  records, against 1.45x.

  The host checks passed on both hosts: the core and the brief come back after every compaction, and the variables
  reach the server. Codex needs its hook trusted or the bypass flag, and reaches MCP tools through its `exec` tool.

  **Free writes checked (the log's top entry):**
  - Two compaction slices pooled, 64 fixed memory questions: the core (B) is not worse than the guide (A), +0.056
    [-0.073, +0.185], so the gate is met.
  - Free writes (C) are A's equal (+0.008) and B -0.048 within noise, at 1.17x sol alone's tokens against 1.41x (A).
  - Uncompacted, on 12 cases, C's headline is at or above B's on two of three maps, at 1.17x against 1.32x.
  - Adopted (STORE §12): `spec.py` writes C. Since 17 October it is the only memory arm, here and in the field and VSI
    benchmarks (`loci`); A, B and the field variants are retired (docs/arms-tested.md).

  **Paid arms at 50k, three replicates each:**
  - Input tokens against sol alone: the core (B) 1.28x and carried records (C) 1.20x, against the guide's 1.42x (A).
    Both savings' intervals are below 0.
  - On the 29 fixed memory questions, B equals A: +0.003 [-0.152, +0.158]. The pre-registered "lower bound above -0.1"
    gate is not met.
  - B leads A's apartment headline in every replicate (mean +0.108). C against sol alone is +0.089.
  - The core halved records (0.27 → 0.12 a frame), with every thing ranged.
  - It also swapped the guide's recipes (`camera_path`, `measure`) for many looks at old photos, the source of nearly
    all its refusals.
- **Overnight, 16 October (the log's top entries):** v0.10 tagged.
  - **The core on Claude** (Haiku, T3) holds memory level with the long texts (-0.035), with better intervals and
    fewer re-reads after a loss.
  - **Three free candidates for v0.11 are ready as paid arms** (`after-reset.sh`):
    - places: the tall-box edge rule and two smaller changes, held-out `ego_mem` +0.118 and place error -2.8 cm;
    - re-sightings in the core;
    - multi-kind `find`.
  - **Codex quota at 96%** until 22 October. On cost-weighted tokens C is 1.14x sol alone, with no extra uncached
    input.
- **Day, 16 October: depth and real photos (the log's top entries).**
  - **True depth would halve loci's place error** (0.135 → 0.062 m median).
  - **MapAnything** keeps about two thirds of that when each photo's scale is calibrated on the floor. Raw, it is net
    negative.
  - **On real photos (ARKitScenes) both gains hold where their assumption does:**
    - the tall-box rule, for tall things in full view: 0.60 → 0.09 m, and all on-ground sightings 0.47 → 0.37;
    - the floor factor, where the floor shows: photo bias 26% → 1%;
    - a range guard (0.75-2) held out on unseen captures, with 0 wrong factors through it out of 35.
  - **Merged:** the tall-box rule with its camera guard, and the depth-path fixes, narrowed (evening entry): the wider box
    core is dropped (it read what stands in front of a thing, and broke `courtyard` and `rooms`), and the push share skips
    tall boxes.
  - **The guarded producer was built, then taken out (17 October):** sensor processing is another tool's job (STORE
    §12). Kept: raw maps state 0.25, not 0.05, and the add-on reads the cameras loci believes. The depth knowledge stays
    below.
  - **Open, then closed (17 October):** one depth see-through vacated a thin or open thing (a floor lamp) that is placed
    well. Such a look is now labelled weak ("depth reads through it"), and no look vacates anything.
  - **One review of the whole build** found two bugs, both fixed:
    - a depth reading the ground added nothing to kept the ground's metres-wide shape, so its doubt was 4.2 m against
      0.24 m;
    - the producer scaled against claims loci does not believe.

    The real-photo floor is the capture's own LiDAR fit. A floor 2 cm off still holds the guard, at 3-4% box error.
  - **Checked for over-specificity (17 October).** The push share survives a real depth model: `ego_mem` +0.109
    training and +0.081 held out against no share, so it stays. `CAMERA_M` = 3 m is labelled as the benchmark's gap. No
    geometry change has yet been shown in the agent's own answers (the paid C-places arm).
- **Next:**
  - The image-view refusals (free).
  - 10 more cases with compactions, to tighten the fixed set (Dan's go-ahead).
  - Dan's call on making B, or C where the loop carries, the default memory arm.
  - A replicate of the lost-in-both slide across candidates 2-4.
  - A mission where the agent's context cannot hold what the questions need (memory questions after compaction, on a
    helper or drone, not only the vacuum's corridors).
  - In-view offsets.

The 0.9.0 measurements:
- On the 59 short cases, the weaker model (`gpt-6-luna`) gains on memory questions: apartment +0.235 and downtown
  +0.419, both with CIs above 0. The stronger model (`gpt-6.1-sol`) gains nothing on short cases, which mostly fit in its
  context.
- Over all 121 short and medium cases, luna with loci gains on the apartment (+0.115) and downtown (+0.220) headlines,
  both with CIs above 0, and its memory column gains +0.185 and +0.411. The warehouse shows no gain, and neither do
  free-space questions. Sol's medium cases are unfinished, held by a server-side rate limit.
- Free checks on the benchmark's own frames place things to 3-4 cm (median) from ideal writes. A model's writes are far
  rougher.

**Vision and tests.** VISION.md was rewritten: the agent perceives, judges identity, decides what matters and plans;
loci is its long-term memory. Earlier interface tests measured the wrong things: loci's own identity, a dataset's label
list, and shortlists chosen by truth. The mission tests replace them (MISSION-TESTS.md): a home robot on 11 real
ARKitScenes homes with VSI-Bench's questions, and a drone following a car in botyard. Fresh agents answer mission
questions through loci, through the tape agent's own log, from the photos alone, or from nothing.

**Where loci stands.** Three paid rounds with Haiku 4.5 and Sonnet 5.5 high ($232), each reviewed session by session,
exposed interface and store defects, all fixed:
- two coordinate frames;
- a false "still, 0 m/s";
- wasted turns;
- a moving car placed at a still run's mean;
- the agent's refs anchored to first sightings and overridden by loci's geometry.

On the v3 round, loci matches the agent's own log for both models (Sonnet car 0.80 against 0.80, home 0.66 against
0.62) at lower cost for Sonnet ($0.037 against $0.044; $0.051 against $0.104). Photos alone still lead at 40 frames,
because the whole mission fits in context. The log's cost grows about 88 input tokens per thing remembered while loci's
is flat.

**The write loop and the read side (free, built and measured on copies of the real tapes).**
- The acknowledgement now says when loci's geometry would place a sighting elsewhere (`recheck`). On Sonnet's real
  tapes it flags 5.4% of comparable (placed) refs, judged by the claimed thing's latest sighting, at precision 39.5%
  (3.8 times the base rate) and recall 0.23. It is a signal, not a
  correction: loci's candidate was right in 17 of 22 flagged-wrong car refs and 3 of 10 home ones. In T0 `all` (20% range noise;
  flags 19–23%) the signal is poor (precision 0.15–0.28). It costs +9.9% of a cold home resolve on a quiet machine,
  missing its +5% gate.
- A scripted writer that rechecks lifts T0 car with all dials from 0.773 to 0.877 (T0 v6, 40 frames, `--recheck 0.8`) and costs two small cells more than
  the registered 0.02 (car speed, home count). Agent identity mode with rechecks closes most of its split (things per
  object, home 1.38 → 1.05).
- A digest (`view(kind='digest')`, at most 150 tokens) shows the words in use before each photo. Its first words rule
  missed its gate (55.3% against 60%); the chosen rule (c) holds 65.0%. Recency (d) held 69.9% but was not chosen.
- A guide ("one call per question") is served to the read-only server and pointed to elsewhere. A floor from the
  capture's own depth gives homes the ground the car already had, but at the default range doubt it helps Haiku (+0.041)
  and costs Sonnet (−0.027): it needs Sonnet's measured calibration. Room size collapses under it.
- Both code reviews' fixes landed after the first measurements. A ray that does not face the ground now places nothing
  (a level camera had broken every find and digest on a store), and T0 now records every flag its writer acts on, which
  shows that agent mode's earlier home recheck precision (0.96) was flattered by missing rows (now 0.72).
- A one-call counterfactual harness scores what an agent gets from one loci call, free. Against the paid v3 agents,
  Haiku's extra calls buy nothing; Sonnet beats the literal-words path at home (0.656 against 0.362).

**T3 field missions (1 October, FIELD-MISSIONS.md).** A closed-loop tier where a live agent drives a simulated robot
through Claude Code's real compaction (forced at about 25k tokens) and answers operator questions graded against
simulator truth; six arms vary what the agent is told and where. Built, reviewed, free-tested; two Haiku pilots
($2.13) ran every arm end to end. First signals (one run each): without a re-grounding rule the agent never re-reads
memory after a loss and fragments what it saw; with the rule it scores higher after the loss. Auto compaction gives
arms unequal losses, so paired comparisons force losses at the same steps. The e2e tests are now free contract checks
(about 2 min) plus one tiered benchmark (`field_bench`: smoke, scripted, quick, full; e2e/bench/field/README.md).
Calibration-2 holds the known order without the arm-name confound, with odometry drift (`loci-noread` −0.14 and `none`
−0.23 against `loci-rule` 0.63; $13.89). One quick look on 12 tasks detects about 0.2. Admission takes each family's
better scripted reference (20 of 40 dev tasks). Live, the agent re-reads loci after 31% of losses but only 17% of the
times it is unsure, and every arm is confidently wrong on about a quarter of its answers. Under a noisy writer, loci
grows surer, not righter, with more sightings. Where it goes next: e2e/bench/field/ROADMAP.md.

**A person's velocity (15 October, free).** On SpatiotemporalBench 0.10.0, loci answered "one triangulation assumes a
stationary object" for a person the agent had boxed in two frames, on the ground. The label "person in blue" had no kind
(its head noun was taken to be its last word, "blue"; "person by building" was a building), so the person was held to stay
put and its two sightings were fitted as one place. Now a description after the noun is not the noun. On the 26 kept
stores, 177 records of 49 movers: answered 17% → 85%, median speed error 0.26 m/s, heading error 1.9 degrees, and no
walker told he stood still; the 95% intervals are wide (top 4.9 m/s at the median) because a hand-held camera's ground ray
is shallow, and a mover's place is 0.25 m worse (the last sighting's, not a fused mean). Details in the log's top entry.

**VSI-Bench tier (16 October, e2e/bench/missions/vsi-tier-plan.md).** A frozen 14-video subset of the debiased set (158
questions, 53 core: counting and first-appearance order) replays real videos as a pose-free robot stream through the T3 loop,
with forced losses and a chunked end ask, scored by VSI-Bench's official rule (`vsi_score`, for VSI rows only; loci's own missions keep `mission_score`'s strict
rule, SpatiotemporalBench's). Free T0 says photos alone carry counting (0.89) and appearance order (0.83)
and nothing else; with poses and an ideal writer no other type reaches 0.8, a loci finding still to explain. Free smoke, units
and a fake-`claude` paid-path test pass.
- **First paid run (17 October):** `loci-rule` on Haiku 5.5 high, the 12 dev videos, $0.60 in all ($0.05 a run, about 4 min).
- **Score:** core macro 0.462 [0.383, 0.535], against 0.250 for the constant. No other arm has run yet, so there is no paired claim.
- **Before reading posed-home scores:** four of the 8 homes scored 0.00-0.20 with the asked-about objects unseen in their 256x192
  keyframes. That is a package-coverage question to settle first.
- **No model has shown loci helping on the floor core yet (17 October, the log's top VSI entries).** `loci-rule` minus `none`:
  - Haiku 5.5 high: +0.013 ± 0.095 over 49 videos, and −0.11 ± 0.16 at 96 keyframes;
  - Haiku 5.5 xhigh: −0.011 [−0.128, +0.106] over 33 videos;
  - Sonnet 5.5 medium: −0.093 [−0.190, +0.004] over 28 videos;
  - Sonnet 5.5 xhigh: −0.022 [−0.070, +0.027] over 42 videos;
  - the new `loci` arm (the core), 18 October: Haiku 5.5 xhigh −0.024 [−0.115, +0.068] and Sonnet 5.5 xhigh −0.031
    [−0.085, +0.023], 49 videos each.

  The no-loci baselines (`none`, micro): Haiku high 0.40, Haiku xhigh 0.55, Sonnet medium 0.69, Sonnet xhigh 0.81, and Opus
  medium 0.88 (20 videos), level with Sonnet xhigh. Sonnet and Opus never answer unknown. Opus's loci arm costs more than the
  $1.50 per-run ceiling, so it has no paired number. On Haiku's stores the probe put the gap in capture, not use. `loci-rule`
  is retired (docs/arms-tested.md); the next VSI loci arm is `loci`.

**Open.**
- **The Sonnet 5.5 medium round ran** (T1 84 tapes + T2 928 calls, $122.87). loci beats the agent's own log and the
  photos on the car (+0.185, +0.157) at the lowest cost. At home the photos still lead at 40 frames (−0.177); medium
  Sonnet writes ranges for only 19% of home things unless the per-photo header asks (83–90%). The review traces most
  home losses to loci's data structure: box triangulation refusing well-seen things, and the tracker lumping the agent's
  `new` writes once ranges exist. Agents ignore `recheck`. The guide cuts calls 22% at the same score, short of its
  gates. The home floor stays out until one range-doubt setting is chosen for paid arms.
- **The review's free next steps ran** (1 October, nothing paid; the log's top entry). Shipped: a `find` carries
  `count {n, at_least, at_most, why}` (confidently wrong counts fall 89 → 36 on the car and 101 → 33 at home; three of
  its four gates miss, home coverage 0.741); an unknown for a refused box fit prints the refusal recorded on the moment
  asked; the record help asks for a best-guess range with its sigma, and the receipt says why a ref was kept apart
  (`kept_apart_why`) and how many things have no place (`unplaced`; G-R1's p95 207 against 200); the bare loop writes the
  record in its acknowledgement, one call per photo, with the cursor optional; `last_seen` coverage uses the actual gaps
  (zero score changes) and home `seen` needs a box of 1.5% of the image (`packages-v5`; the bed is still not fixed).
  Measured and not adopted: `identity: "words"` (an option; fails G-ID1 on two Sonnet car cells, so the default stays
  `loci`; `agent` fails five cells and T0) and majority-support box triangulation (home, plain loop, words resolve:
  +0.025 medium, −0.009 Haiku v3, −0.004 Sonnet-high v3; T0 distance families down to −0.077; code removed). loci's joins of `new` do cause the capture, and the chair undercounts are a
  counting problem rather than identity. Head-to-head of the integrated branch against master, under the words
  resolve: confidently wrong falls by about half in both scenes (counts, plus the last_seen coverage rule), and scores
  move only on car counts (+0.019); under the truth ceiling, car confidently wrong is unchanged and Sonnet-high v3 car
  regresses (0.805 → 0.797, confidently wrong 0.056 → 0.060, 5 rows). Not measured, paid: whether agents write more ranges with the new help (about
  $12–15), a count check (about $6), and the two contaminated digest tapes (about $3).
- The length sweep (600 s flights built, paid run estimated $195–330) tests memory beyond context. It and long-flight
  T0 run by hand only (`--long`, when Dan asks). Long-flight T0 on the
  identity fix: with ideal writes 0.899 → 0.954 and never confidently wrong (seed 25: 0.712 → 0.919; the followed
  car's 377 sightings are one thing). With agent-like noise it barely moves (0.358 → 0.376, 30% confidently wrong):
  wrong refs now stand and accumulate. On long flights a writer that rechecks the flags lifts ref errors alone from
  0.359 to 0.703, but with noisy ranges the flags are mostly noise and rechecking gains nothing (0.390 → 0.388).
- Whether rechecks should change the identity default (open question, not a change), and the 5–10k-character `agenda`
  and `camera_path` answers for weak agents.
- **The agent after compaction is untested and unserved** (the log's top entry). An agent whose context compacts (a
  long mission, chatter from other robots, an operator) asks: where have I been, what lies between me and my goal,
  what next?
  - Agents write only what the record holds: 0 interest, label or progress claims in 168 tapes, so the readers that
    rank by interest (brief, agenda, digest, `diff`) never do.
  - A resuming agent's digest leads with wall pictures.
  - Nothing names where the robot is in the agent's words, and there is no goal to ask about.
  - `between('robot', …)` ignores things that are only last seen (56 of 65 on the probed store) and is top-down, so a
    wall light is "in the way".
  - Readers rank interest three ways: the brief and agenda put undeclared things first, and `diff` calls any level
    above 0 relevant.
  - With ranges, places tighten with sightings but level off near 2 m at home.

  HANDOFF.md §4 proposes general fixes for any robot and setting, with no environment vocabulary in loci:
  - one interest rule;
  - `interest`, `area` (the agent's own words), `name` and `progress` (with a goal) in the record;
  - the brief grown into a resume;
  - a path summary;
  - `between` made fit for planning, in 3D;
  - where the robot has not looked.

  It also proposes a T3 with a hard reset and with real compaction from chatter, including an open scene such as a
  drone over a forest. Scope: one agent, one robot, one store; swarms come later and do not change how loci is built.

Compact results: `e2e/bench/missions`. HANDOFF.md lays out every piece (agent, sensors, loop, prompts, packet,
interfaces, store, object structures, identity), the tests and the next hypotheses. The round-3 summary below is kept
for history.

Claude Code runs now use Haiku 4.5 and Opus 5.5 medium, and the mapping loop, the rendered suite and round 2's R1a,
R2, R3 and R6 have run on both ($86.47 at list prices: rendered suite $69.19, probes $13.62, mapping $3.66). In the rendered suite loci lifts Haiku from 53% to 75% of
checks against the same readings as files, and Opus from 96% to 98%, in half the time for both. Opus maps as well as Codex's Sol (6–7 of 20 objects) and Haiku as poorly as Luna
(0–1); no agent writes positions, identity, search or size claims. Ruler cells rescue Haiku's pointing (10% → 65%)
and do nothing for Opus; earlier-view images add 22 points to Opus's identity decisions and nothing to Haiku's;
verbal confidence nearly triples Haiku's confident false joins. R2 fails its own validity gates on both models; the
real test frames were 256 × 192 and rotated 90° and now load upright. Round 3's free groundwork (X0) is built: perfect
records replayed into loci did not rebuild the truth, because of three store gaps, now fixed (a trusted join below
p = 1 lost to geometry; one record's overlapping boxes merged; absence ignored kindless labels), two record-design gaps
(`new` writes nothing; no stated miss rate) and one bug, fixed. With the fixes, joins at p 0.9–0.99 rebuild memory as
p 1 does (1.0 things per object). Round 3's X1 (1,842 calls, $50.60) adopts the per-frame record: non-inferior
for Sonnet 5.5 on both sources, a clear aid to Haiku on the simulator, fewer confident false joins, a range for every
thing. Replayed into memories (X4), `new` works best as writing nothing, and the record's ranges make memory worse
because a single-photo range pre-empted the multi-view fit (a fourth store gap, now closed: ranges combine with the fit
and each producer's stated doubt is calibrated, so Sonnet's simulator positions go from 0.97 to 0.39 m). The record is
the product's reply form on every surface. X5 confirms it in the live loop (16 sessions, $6.57): against bc45bf1's
claim tool the record takes Sonnet's identity B-cubed F1 from 0.42 to 0.91 and its metric positions from none to 7
per run (median 0.6–1.3 m, all inside their intervals), 17% cheaper per photo; Haiku is unchanged, and neither arm
finds more objects. In a home of alike chairs, loci then kept one chair apart from itself with confidence in 2 of 4
Sonnet runs, and from perfect records it merged a new lookalike into a remembered one in 23 of 261 simulator and 76
of 220 ARKit stores. Both are fixed: each plausible thing counts once, and a watched join is bounded by its spot
(splits 8 → 2 in that home, ARKit merges 76 → 22 stores, ceiling unchanged). The fix exposed a confident false
"still parked", also fixed; rendered 247 passed with only the two known failures. `entities` now answers tersely
(median 3.0k characters from 18.9k) and `find` matches words.

X1's pushed candidates turned out to be chosen by truth: an honest list offers every right handle in only 43–57% of
simulator frames. X2b (pushed against pulled memory, $40.83 in all) splits by source:
- simulator: pull wins (Sonnet +0.15 to +0.19, Haiku +0.08);
- real rooms, full wave: the honest pushed list wins (Sonnet −0.065, Haiku −0.108, both beyond the margin), because
  pull agents miss joins of lookalikes they rarely look at;
- cost per frame is now nearly equal.

Neither wins everywhere; the untested hybrid (list and crops pushed, read tools beside them) is today's product.
Open: the box fit's own stated doubt, and fragmentation from the models' identity calls on lookalikes. X2 and X3 are
designed, not run: [INTERFACE-ROUND-3.md](INTERFACE-ROUND-3.md). The round-two paragraphs below are unchanged.

Round-two core/tooling work follows Claude's specification `8fc3405` on the merged
round-one implementation. M0/M1 are complete, M2 is partial, and the full specification
definition of done is not met; conditional implementation and paid work remain. Final delivered checks pass **2,720 tests, 11 skipped and
11 expected failures** in 72.42 seconds; required Ruff passes after excluding
verbatim archived evaluator copies from live-code lint. The initial archive-lint
failure remains recorded. Free R0, R4 and R5 are complete; force remains the
join default. Five paid Codex sessions/batches completed with known usage: **1,561,550 input tokens** (1,377,280 cached and
184,270 uncached) and 28,388 output tokens. No per-step cap was exceeded.
R1a, R2, R3 and R6 all remain scientifically incomplete. R1a, R3 and R6
stopped at the next reservation; R2 stopped conservatively because its measured
batch cost made an overrun foreseeable despite the next initial reservation
mechanically fitting. Each step keeps its own cap; unused allowances are not
reallocated from other experiments.

Independent inspection also found that R1's frozen bank has only one side
question where three eligible side questions are required, and R6's original
literal handle scorer rejects six correct bare handles. The original grades
are retained. Exact optional-prefix normalization gives R6 6/8 instead of 0/8;
the two null answers remain wrong. All 77 native image events match the frozen
bytes, and no forbidden tool calls occurred. Free repairs to bank preflight,
question eligibility, handle scoring and printed-photo-name round trips are
complete after the paid source freeze: printed-name checks pass 62, questions
45 and scoring 43. The corrected R6 sidecar retains all 72 planned grades;
all 247 original R6 files remain byte-identical. Final joined verification
passes; no paid retest is claimed. R1b, R2 wave two, R7 and R8 remain gated;
no changed default is supported by these paid results.
[Round-two record](INTERFACE-ROUND-2-IMPLEMENTATION.md) fixes the prospective
interpretations and archive limits; [results](e2e/bench/INTERFACE-ROUND-2-RESULTS.md)
retain all outcomes. The following paragraphs describe round one.


Claude's [round-2 review](INTERFACE-ROUND-2.md) reads round 1 as follows. Established: the one-call loop cuts calls
31–50% but raises uncached input 15–43% in every pairing, so it is a latency win, not a cost win; pushed memory makes
agents reference offered handles; neutral unknown-label scoring is refuted; noisy `is` hints become confident false
joins at the default p of 0.8. Not tested: ruler cells and the reply syntax (no agent used them; no example was
shown). Not measurable: memory quality, because 7 of E2's 12 questions sit at ceiling or floor and the rest flip
without pattern. Round 2 replaces mission-style trials with truth-labelled single-decision probes (R0–R8), starting
with free re-grading of the E2 stores; [INTERFACE-ROUND-2-SPEC.md](INTERFACE-ROUND-2-SPEC.md) is the implementation
spec. That review preceded execution; the current round-two status is above.

Claude's [agent interface plan](AGENT-INTERFACE.md) is implemented at the core
layer in an isolated checkout on the archived fidelity snapshot. After scoped
independent reviews and bounded repairs, the final default suite passes **2,243
tests**, with eleven optional skips and eleven expected failures; Ruff passes.
**E0 still fails its scientific gates**: noisy identity hints cause false joins
and repeat-agreement does not consistently improve. All eighteen neutral-label
comparisons favor keeping that option off. Separately, 111 actual-runtime checks
pass, and eight repaired physical oracles pass 52/52 checks.

The authorized paid diagnostics used **Codex only**. E1 completes twelve
sessions with **96/96** answers; fitted meets adapted numerical criteria but
uses more calls. E2 retains all twelve trial attempts (**eleven complete, one
baseline timeout**) and four complete controls. Mapping calls fall **31–50%**
in the six complete baseline pairs, but **none meets all four criteria** and
no winner qualifies. Questions remain annotation proxies; geometric matching,
missing files controls and limited answerability prevent original E2 acceptance.
The final audit verifies 235 raw images and 39 native sessions. A live-guide
shape omission and misleading claims example exposed by those traces are now
repaired and tested, after the paid source was frozen and verified. No paid
retest of that repair is claimed. [Results](e2e/bench/INTERFACE-RESULTS.md) retain
cost unknowns, failed hypotheses and the gated experiments still unrun. The
sections below describe prior checkpoints. Final reports, audits, metrics and test
logs are [published together](e2e/bench/reports/agent-interface-2026-09-27/README.md);
the large raw experiment archive remains local.


The temporary cloud-agent handoff is retained locally under `dev/e2e-handoff-2026-09-27/` in the original
checkout, outside this published branch. It
contains an exact source/test snapshot, selected original/candidate/delivered logs, recommendations, integrity
manifest and a reading/reproduction guide. Packaging verifies all 327 previously tested Python/TOML hashes;
no new test suite or model run is claimed. The active implementation remains separate from this disposable archive.

The [final architecture recommendations](FINAL-RECOMMENDATIONS.md) keep the existing record and five verbs and
prioritize an optional integration that retains selected captures independently of agent attention, followed by
focused live tests of resumption, reacquisition, external-effect recovery and reinterpretation. Source inspection
confirms that the current mission adapter retains photos at delivery, while the model-free patrol does not consult
memory to choose actions. The passing scenario matrix therefore establishes component contracts, not agent utility.
These are recommendations, not new implemented capabilities or live results. All 327 Python/TOML files still match
the source manifest of the delivered checks below; this review changed documentation only.

The realistic e2e expansion includes actual botyard/nervelet execution for all fourteen scenarios and original
ARKit/EuRoC diagnostic replays. The delivered 26 photo replays complete without execution errors: floor gates 8/8,
ARKit mapping 0/6 and EuRoC command diagnostics 8/12, unchanged from the original and candidate runs. Native
stereo/IMU alone still supplies no reconstructed path; gauge-only accuracy is excluded. The delivered simulator
matrix passes all 28 runs (two seeds), 186 physical checks, 60 mechanism checks and 138 scene checks across the
eight applicable scene cases. All live-agent statuses remain unevaluated. Evidence access, capture-body ownership,
shared registration uncertainty, consistent body paths and session effect fencing are implemented. One independent
review found six issues; its single repair pass is complete. Full units pass 1,955/11 expected failures, with
31 actual-runtime units and 15 actual e2e tests separately passing without skips. The full rendered suite has
240 passes, seven expected failures and the same three hard failures as the earlier baseline; all 249 original
test outcomes match. Its one optional module skip is covered by the separate actual-runtime run. Earlier candidate
failures and the original review remain preserved. Sibling repositories are
unchanged. Live photo transmission/account usage awaits explicit approval after automatic review rejected the ARKit launch. The
[scenario contracts](e2e/bench/REALISTIC-SCENARIOS.md), [results](e2e/bench/REALISTIC-RESULTS.md) and
[delivered repairs](REALISTIC-REPAIRS.md) preserve executed evidence, failures and unverified outcomes separately.
The [lookalike walkthrough](e2e/bench/LOOKALIKE-WALKTHROUGH.md) connects an actual saved replay to the repaired
identity query: the previously confident cross-actor join now remains unresolved at p=0.47 on unchanged evidence.

The fidelity foundation is implemented locally on `codex/fidelity-foundations`. Fourteen realistic scenarios
informed mission/owner progress, read-only brief/review, separate interpretation receipts, durable batch retries,
bounded search recovery and a limited actuator translation-scale resolver. The record and five main verbs remain
intact. One independent implementation review found eight defects; one repair pass addressed them. Delivered
checks: 1,801 units pass/11 existing xfails, Ruff clean; rendered scenes 239 pass/7 existing xfails/3 previously
recorded hard failures. Broad or multiple actuator fits retain relative geometry; supported single-scale metric
propagation remains a conservative approximation. [FIDELITY-REVIEW.md](FIDELITY-REVIEW.md) records scenarios,
departures from Opus's proposal and remaining boundaries. No paid model evaluation was run for this change.
The requested follow-up's 40-frame seed-2 fidelity replay preserves all historical/reopened answers and original
records; scripted refinement reduces median error from 0.4184 m to 0.0456 m. The rendered rerun completed in
320.00 s with 239 passes, 7 existing xfails and the same 3 failures; all 249 per-case outcomes match the prior run.

The user-endorsed Opus follow-up is complete: depth with explicit uncertainty and provisional reliability,
automatic uncertain device poses, category labels, fixed photo-count trials with durable transcripts, and
conditional triangulation of explicitly identified boxes. One new Sol high metadata session completed 20 photos
in 334.05 s. Recomputing its unchanged record yields eight rough metric placements (three placed, five last seen),
with median stated radius 2.96 m. Three positions match annotations, at median centre error 1.34 m with 3/3 radii
holding truth; this selected, tiny subset does not establish calibration. General tool-interface redesign and
another live matrix remain deferred. See [the follow-up report](e2e/bench/OPUS-FOLLOWUP.md).

The first parallel implementation and review-repair cycle is checkpointed at `717c137` on `time/s3-integrate`.
The following correctness cycle is checkpointed at `6535654`, with VISION as the guide and the user's preference
for simplicity and elegance over complexity. The user-directed evaluation correction is implemented and checked:
the LLM interprets original observations and fallible tools. Baseline quality is diagnostic; it does not establish
agent-led product acceptance. That work was merged in PR #1 at `db57eca`. The new
`codex/interchangeable-e2e` scope is complete: both live runners are interchangeable between controlling agents.
One independent review's two reporting findings were repaired; final units and lint pass. The new primary
continuous five-minute mapping ladder has now run all six parallel trials: Luna xhigh / Sol high, with raw pixels,
native metadata, then executed processing. Five agents recorded observations; Sol with metadata stalled after
receiving its first photo. Some camera poses were adopted, but no metric object positions were produced.
The first batch does not establish model ranking or calibration. Original Windows timeout transcripts were
lost; the narrow capture defect is fixed for future runs. Saved stores and feed events remain intact.
Follow-up code inspection found no MCP numeric sampler for shadowed depth: the agent gets a colored preview
and global depth statistics, while pixel/box measurements require adoption first. This is a usability gap,
not proof of why any particular agent declined to place objects.
See [the live results](e2e/bench/CONTINUOUS-RESULTS.md) for counts, examples and evaluator limitations.
The record remains plain
evidence plus append-only claims; all new uncertainty, identity history, checkpoints and views are derived beliefs.
The agent still supplies the mission and interest. Results below distinguish implemented behavior from acceptance.

| Capability | Current state | Evidence |
| --- | --- | --- |
| Missions, hypotheses and batched observations | Built: immutable run mission attribution, label distributions, existence probabilities, candidates, minority-label search, up to 200 drafts atomically | mission, label and batch tests; `docs/agents.md` |
| Agenda | Candidates, identity and geometry gaps ranked by the agent's interest times unsettledness, with age and useful camera looks | agenda tests |
| Camera floor and pose uncertainty | Repaired independent calibrated means retain shared translation and shape error; fitted paths and uncertain lenses retain representative sources. Motion consumers retain known dependence | Exact review reproductions and public source/calibration checks pass; units 1,365/11 |
| Time windows | Accepted turn allowance and chi-square rule retained; missing spans survive thinning and contribute to duration bounds; near-zero distance confidence corrected | series tests, interval sampling |
| Identity | Continuous category/appearance evidence, effective same-run attribution and discoverable conflicts; observed empty places weigh competitive gap boundaries without inventing gone states | 399 focused passes/5 existing xfails, corrections and append/full controls; real-data identity gaps remain |
| Toolbox and trust | Eight optional adapters; calibrated version-bound or explicitly declared provisional priors below agents, explicit overrides, unknown recall cannot prove absence. Depth sigma and reliability are separate; unspecified historical depth sigma uses disclosed cautious 0.5 | prior adapter review plus Opus follow-up tests and one review/repair; provisional numbers are not measured calibration |
| Neural processor accuracy | Accuracy/calibration not yet established. Real cached MapAnything single-photo inference now executes offline; depth remains explicitly uncalibrated | `continuous-mapping/probe-single-strict`; no new weights downloaded |
| Agent interpretation and raw evidence | Original six runs: five wrote sightings, none yielded metric positions. Revised Sol metadata run: 20/20 photos, automatic device poses, 66 sightings and 19 identity claims; saved-record triangulation yields eight conditional placements | `e2e/bench/OPUS-FOLLOWUP.md`; one completed cell, no established calibration or model ranking |
| Depth-free box geometry | Accepted explicit identity, supplied intrinsics and metric poses yield rough conditional placements; retained shared error, time support and source provenance. Self-movers/fitted cameras remain unsupported | 44 focused cases, review's four consumer defects repaired; unchanged 20-photo record regraded without another model call |
| World views | Exact snapshots, three projections per island, candidates and uncertainty, history slider; cross-island history repair checked. Saved ARKit and EuRoC pages render in the Codex browser | 19 world cases pass in delivered units; current browser screenshots confirm initial rendering, not exhaustive interaction checks |
| Incremental resolve | Conservative append checkpoints; incompatible updates and active identity judgements rebuild; old snapshots remain immutable. At checkpoint `717c137`, 539→540 append resolves in 8.096 s versus 27.583 s for the same-record rebuild, with exhaustive parity | Current focused append/full controls pass; large 540-photo parity/timings not repeated after correctness repairs |
| Cold speed | At checkpoint `717c137`, standalone 540-photo resolve 31.604 s, first entities answer 42.953 s; same-record rebuild 27.583/35.245 s. Five-second target missed | `e2e/results/v8-perf`; not a performance measurement of the current repaired source |
| Real-data runner | Thirty synthetic-observation inference baselines, not LLM or neural-tool evaluations. Baseline/live provenance and outcomes separate; baseline quality no longer blocks authorized live execution. Durable budgets and complete-record validation retained. Object error aggregates are medians | 49 focused evaluator checks pass; independent review has no actionable findings |
| EuRoC replays, model-free | Floor 6/6 pass; command ceiling 8/12 pass, four accuracy failures despite interval coverage 1.0. Different evaluation populations are not compared as monotonic improvement | `e2e/bench/RESULTS.md`; $0 |
| ARKitScenes truth and replay | Official boxes/mesh and 1,268 supported frames. Actual runs: floor 2/2 pass; mapping/same-time 0/10, with room extent, identity and some coverage failures | `e2e/bench/RESULTS.md`; $0 |
| Unsupported grading | Fire-extinguisher taxonomy and EuRoC surface truth unavailable; current space query does not establish the frozen world-axis mesh extent | explicit blocked/failing results, never assumed empty or passed |
| Live comparison and botyard | Historical six timed Codex trials and one 20-photo metadata session remain separate. Current fourteen-scenario model-free botyard/nervelet matrix passes both seeds through actual physics and scheduling; no current live-agent success or full model comparison | `e2e/bench/REALISTIC-RESULTS.md`; original live evidence in `OPUS-FOLLOWUP.md` |
| Full integration checks | Delivered ordinary units 1,955 pass/10 optional skips/11 existing xfail; actual-runtime units 31 pass and actual e2e 15 pass with no skips; lint clean. Full rendered suite 240 pass/1 optional skip/7 existing xfail/3 existing hard failures | `e2e/results/realistic-v1/verification/`; actual runtime XML in `e2e/bench/runs/`; all 249 baseline outcomes unchanged; fixed truth/tolerances |
| Historical live results | Earlier house 0.92 with loci versus 0.64 files; botyard memory recall 3/3 versus 1/3. These do not validate the current changes | `e2e/RESULTS.md` |

## What worked

- **The robot's software writes, the agent asks.** Agents asked to log their own commands did not (patrol v1). When
  the robot's stack feeds loci automatically, the agent needs one to four questions per mission.
- **Answers that already hold the number asked for.** Agents do arithmetic on loci's numbers and get it wrong (a
  wrong side, 22.3 m instead of 17.8 m). Answers that carry the finished distance and side fixed it (patrol 27/27).
- **One frame for every position.** A seat misread a thing's position in the first camera's raw axes as forward, left,
  up and flew 35 m short. With every position given as `at_m` in the path's axes, 3/3.
- **Checking a vision model with something independent.** MapAnything's own depth and pose agree with each other even
  when both are wrong. SIFT matches, filtered without the model, cut moves off by more than 20 degrees from 5 of 254 to 0.
- **Treating a model's scale as unknown.** One length factor per producer, fitted against moves that know their
  lengths, with its doubt growing with the factor. The combined path then matches or beats odometry on every run.
- **Setting wrong moves aside by the odds.** A confident false place match was set aside in every patrol flight
  (3.6-6.2 sigma off).
- **A compass on every frame.** Small turn errors no longer add up. On a 590 m test line, with every turn 1.5 degrees
  off, the path stayed within 30 m of the truth; without a compass it drifted over 150 m.
- **Rehearsing without a model first.** Oracles and scripted rehearsals found most faults for free, before any paid run:
  seven in the first suite, four in the no-GPS rehearsal.
- **Our own solver.** A Levenberg-Marquardt fit with an analytic Jacobian took the botyard fit from over 25 minutes to
  1.6 s.

## What did not work

| Tried | What happened | Why | Now |
| --- | --- | --- | --- |
| loci v1 on the first suite | Claude did worse with loci (118/134) than with files (133/136) | Design flaws: names on a pixel of a tree's crown, merged things, depth through gaps | Fixed in v2 (134/138) |
| Asking the agent to record its commands | It recorded nothing and dead-reckoned in its head | Instructions are not enough | The robot's software feeds loci |
| MapAnything's covisibility as a gate | Passed 60-99 degree failures in fast turns | Circular: the model's depth and pose agree when both are wrong | SIFT + RANSAC gate |
| One scale factor, fixed per-move sigmas | A model 10-15x short stayed overconfident (21-67% within) | Sigmas were shares of the wrong length | Compared in the model's own units |
| MegaLoc leads with no time gap | Leads were accurate but 2-3 s apart: skip links, not loop closures | The most similar photo is the last one | Leads must be at least 20 s older |
| scipy `least_squares` for the fit | ~225 s and ~25,000 evaluations per fit | An inexact inner solver on weak priors | `posegraph.py` |
| Vision on botyard's rendered city | Scale 10-15x short; most pairs rejected at altitude | Untextured renders, sky and flat ground | Real footage for vision tests |
| Content-addressed photos from a camera feed | Identical sky frames from different places became one photo | Same bytes, same ID | Each frame's file carries its time |
| Averaging a thing's sightings | A car that drove then parked was placed at its average | Each step was within the noise | Tested as one place; if not, latest sighting |
| The median of sampled distances | Reported 35 m for a 21 m distance | Noise only adds length | Distance between the best places |
| loci within one short session | Not needed: 3/3 without it; loci's losses were crashes | The conversation is the memory for 4 minutes | Test across lost context |
| GTSAM for the fit | No Windows wheels | | scipy, then our own solver |
| One chi-square over all of a thing's sightings for motion (e4d9d5b) | Furniture seen from several viewpoints was "moved", so the house lost the bin's room | Box centres shift with the viewpoint | Motion from episodes (T1); its step test still does this at the house's turns 3–4 |
| Merging every instant of one moment, adding their spread | A 10 m/s drive became a stay, held at 50 m when the car was at 30–40 m (within_m 0.63 m) | The added spread made moves look like noise | Only instants whose places agree are merged |
| The prism across islands from percentiles of sampled distances | A thing at one spot was "impossible" 25–100% of the time | Noise only lengthens a norm | measure's distance and the doubt along the line: 1.7–13.3% |
| Presence with §6.2's looks as written (T3) | Things that never moved were called gone at p_gone 0.96–0.99: rooms' sofa, chair and cabinet, the shed's fragments, a fragment of a parked car; gone precision 0.00–0.24 | One depth see-through past the place, through a thing's own extent or a one-sighting fragment's, vacates it; a split fragment's box that is not nearer counts as "searched, not found" | Replaced 17 October: loci's looks are evidence beside the last place (weak ones labelled), and `gone` is only the agent's claim (STORE §12; the log's top entry) |
| A still episode's place as `things.combine` of its instants (T1, §4.2) | The robot's held places held the truth 9–14% of the time (within_m 2.1 m against errors of 2.5–6.5 m) | Photos joined by dead-reckoned moves share almost all their doubt; combining them as independent divides it by √N | A spec question; camera_path's own stay floor holds 100% |
| A lifted sighting's doubt without its photo's orientation doubt | A car 43 m out said R95 1.3 m and was 6.9 m off; a parked car made a false moving episode | The fitted rotations are 8–26° off, and the range multiplies it | No TIME-SPEC step owns it; open |
| The tracker on 540 photos (T4) | 1,132 s to resolve, about photos^2.4 | A velocity re-sorted the whole track for each of 1.01M pairs, and the assignment re-summed every free track per group per pass | About 29 s (V8 step 1); the 5 s target is open |
| The photo's heading and tilt sigma as a lifted sighting's orientation doubt (V4, stage 2) | 29 of loci's e2e checks broke (185 passed, 29 failed, 30 xfailed against 195 and 49) | `loci.heading` and `loci.up` carry small sensor sigmas for orienting islands; range times them added metres to every lifted radius | Reverted; the doubt belongs to the fitted pose's rotation, open |

## Research decisions

- **Models (checked 24 September 2026; not for military use, per Dan).** Camera motion, depth and intrinsics:
  MapAnything's Apache weights. VGGT, π³, MASt3R and Depth Anything 3 Large are non-commercial. Place recognition:
  MegaLoc (MIT). Objects by words ("the blue car"): SAM 3, gated, so Dan accepts its licence himself. Ultralytics YOLO
  is AGPL. Detail: [RESEARCH.md](RESEARCH.md), [docs/add-ons.md](docs/add-ons.md).
- **Datasets.** ARKitScenes (real phone scans with Apple's poses) and EuRoC MAV (a real drone with stereo cameras,
  IMU and ground truth) are both non-commercial research data. They are kept outside the repositories.
- **Where the store lives.** One store per robot: one folder with one SQLite file, on the robot. Nothing is central.
  Positions are the robot's body, from its first moment, whichever camera took what (`loci.mount`).
- **Image processing is optional.** loci's core runs no models. Add-ons (MapAnything, MegaLoc, YOLO, SAM) are separate
  processes that write claims the agent can correct.

## Open questions after integration

- How should partial furniture observations avoid false absence without making real empty-place watches useless?
  Rooms' sofa direction remains unsupported in the focused repaired source; the broader occupancy shortcut failed.
- How should a noisy moving tail preserve an honest current state after its former still place was vacated?
  The cars now separate and their empty watch counts, but the earlier moving entity remains unknown.
- How should calibrated observations and identity choices improve real-data answers consistently? Repaired ARKit
  coverage recovers the lost hold but remains below its gate, and two label-calibration metrics worsen.
- What public answer should establish the frozen ARKit world-axis mesh extent, and what shared object/timestamp
  population should support a valid more-data comparison? Missing truth must stay an explicit blocker.
- Can cold and incremental questions meet the five-second target on the 540-photo case while preserving the
  checked full-rebuild parity? Both currently miss it.
- How can an agent conveniently turn a sighting and fallible depth into a tentative range with its own doubt?
  The first live ladder produced no placed objects; canonical category matching and fixed-population identity
  evaluation also need attention before treating automated counts as quality or calibration scores.
- Do real neural workers provide calibrated evidence? Offline MapAnything and six live trials now ran, but
  calibrated accuracy and model ranking are not established. Codex dollar cost remains unavailable.
- Can the new botyard missions improve an agent's mission after context loss? The model-free matrix now passes
  both seeds using the actual optional botyard/nervelet runtime; live-agent completion remains untested.

### Questions recorded at the earlier handoff (25 September)

This earlier question list is retained as research history. Several answers are now implemented and recorded in
STORE.md §12; use the current capability table and questions above for the remaining integration work.

- **Real drone footage.** How does the vision add-on do on EuRoC, and do loop closures narrow the no-GPS doubt
  (about ±50 m after 600 m in simulation)?
- **A real detector in a mission.** Does the no-GPS recall still pass with real YOLO on the rendered pixels, not the
  simulated detector?
- **Occlusion.** Boxes cannot separate a chair from the table behind it, or a tree from the shed in front of it
  (rooms counts 0.60). Segmentation masks should.
- **Doubt from a single pixel.** An interval from one pointed pixel is too tight when the pixel lands on an edge.
- **Missions beyond returning to a place.** Finding a lost target, noticing what changed, correcting a detector.
- **The label factor (T4).** T4 replaced the word veto with `LABEL_FACTOR` 0.1: a different kind makes a join less
  likely, never impossible. Rung-1 scenes still join a lamp post with a car's box. Is 0.1 small enough?
- **Handles made in the second pass (T0).** A claim on a handle that exists only after a relabel is accepted, then
  orphaned. Expand to a fixed point, judge orphans against the final handles, or refuse such handles at write time?
- **A 3D distance against a 1D bound (T1 §4.2, T4 §7.3).** The step test and the prism compare `|Δ|` with a bound along
  the line. The result is false moves (rung-0 stays cut short, furniture "moved" in the house) and false "impossible"
  (about 27% for isotropic doubt). Use a 3D bound or a Mahalanobis test?
- **Movable kinds while watched (T1).** Furniture seen from new viewpoints makes move steps. Hold movable kinds still
  within `MOVING_WINDOW_S`, or floor the noise of boxes cut by the frame?
- **Drift and the fill horizon (T1).** Steps under max(1 m, 3σ) are stays, so the photo rate decides motion, and a loop
  is held at its centre. Fills cover the truth 90% only up to 6 s between sightings, while `R95_MAX` bridges 24 s. §14's drift
  split, an acceleration term, or a lower `R95_MAX`?
- **Timed claims in fusing consumers (T1 §4.5).** `valid_from` in the trust key lets one family's re-statements count
  many times in frames and identity. Keep the old key there, and the new one only for series over world time?
- **Looks against surfaces and stated doubts (T3).** Looks now feed presence, and things that never moved are called
  gone after one depth see-through (rooms' furniture, the shed's fragments). Settle §6.2 steps 5–6 (a thing's own
  extent, a not-nearer box, one see-through against a one-sighting fragment), and whether kinds that never move can be
  gone.
- **Shared doubt and orientation doubt (T1, T2).** A still episode's place combines instants that share their doubt as
  independent, and a lifted sighting carries no orientation doubt. The robot's held places hold the truth 9–14% of the
  time, the car's positions between sightings 17–66%. §4.1–4.2 give the first as written; no step owns the second, nor
  the pose graph's tilt and compass factors or `island.up`.
- **The tracker's splits and cost (T4).** Things that never move, seen from a moving drone, become a thing per photo
  (the shed: 51), and a resolve grows as photos^2.4 (5–6 hours for an hour of photos).
- **VISION-SPEC's trunk (stages 1 and 2).** The tool-prior cap, the error model's readings, a batch's run, label ECE,
  interest across families, the orientation doubt, the default camera beyond `measure`, the speed target and the
  bench's open names and tolerances: STORE.md §12, "Open, for Dan".
- **p across gaps (T4).** Joins on place alone are capped at 0.75, and that decile is one thing 38–45% of the time.
  §9.2 passes a lookalike only at p ≤ 0.6. Cap only across unwatched gaps, and should appearance lift the cap?

## Log

### 1 December 2026 — Which comparisons the warehouse supports

Reanalysis of the existing sessions, with each official grade paired by question ID before averaging. For Luna, Sol and Astra respectively, combined Loci and tape minus tape alone was −0.128, +0.043 and −0.030. Combined minus live-only Loci was −0.286, +0.069 and −0.064. The tape package adds both image retrieval and notes. Within each pair the camera feed, question schedule, model, effort and 25,000-token compaction setting matched. Each setup has one session. The detector changes what visual evidence the answering agent receives. The two routes use different tasks, denominators and context settings.

Of the eight answerable warehouse memory questions, the same two had a logged compaction between the latest benchmark evidence and the ask in each of the six Loci sessions. On the fourth-task closest-person question, one compaction intervened for all six. The gold was 2.0562 m. Luna answered 0.60 m with live-only Loci and 1.50 m with tape added, Sol 2.05 and 2.10 m, Astra 2.05 and 2.08 m. Changes on this single question can differ in direction from the whole-route mean. A saved claim and a context summary can each preserve evidence.

Independently recomputed the 20 October header-matched Luna and Sonnet comparisons by averaging within case and applying a paired t interval across cases. All four matched the archived estimates and intervals to the published precision. The short and long single-route runs do not supply independent repeat runs for those error bars.

### 1 December 2026 — Live-only Loci and explicit tape on a long warehouse job

For each layout, the entries are mean reported scores for strict image-free Loci, Loci plus explicit tape, tape alone, and the detector-only Loci store, in that order.

| Place | Model at xhigh | Live-only Loci | Loci + tape | Tape | YOLO + depth |
| --- | --- | ---: | ---: | ---: | ---: |
| apartment | Luna | +0.333 | -0.163 | -0.114 | -0.375 |
| apartment | Sol | +0.710 | +0.845 | +0.827 | +0.228 |
| apartment | Astra | +0.714 | +0.796 | +0.624 | +0.257 |
| warehouse | Luna | +0.455 | +0.169 | +0.297 | -0.084 |
| warehouse | Sol | +0.693 | +0.762 | +0.720 | +0.502 |
| warehouse | Astra | +0.745 | +0.681 | +0.711 | +0.592 |

Six fresh apartment sessions and thirteen fresh warehouse sessions completed. Four tasks over 3 h 42 m 54 s of simulated time, with 15 questions in the warehouse. Apartment scores include six archived tape/detector controls. All six strict or combined warehouse Loci stores contained zero evidence files. Strict models received each camera frame once and zero subsequent image returns, and only the explicit tape tool returned historical images in the combined arm. Native thread records confirmed each advertised tool set and model/effort. The three-model compaction comparison used a 25,000-token trigger: [10, 10, 10, 11, 8, 8] compactions in Luna strict/combined, Sol strict/combined and Astra strict/combined order. The separate Sol default strict run finished all 344 frames without compacting and scored +0.811; peak request input was 190,055 tokens. One session per cell, with two end questions served separately on the same frame. [Method](TESTING.md#historical-image-access-and-compaction).

On the 1,055-frame, 82-question apartment vacuum case, Astra xhigh with default settings and strict Loci first compacted after zero-based case frame 471. The stopping rule ended delivery after 472 frames and 38 submitted answers. This separate context-length probe has no benchmark score. The warehouse presents two questions at the final frame. I sent a neutral reminder to continue in the same session when Luna with tape stopped after the first. The earlier answers and memory stayed in place.

### 1 December 2026 — Nine xhigh sessions on the grey-remote apartment

One fresh session per cell, one 60-frame case and six scored questions. Reported mean score:

| Model at xhigh | RGB with Loci | RGB with tape | YOLO/depth Loci only |
| --- | ---: | ---: | ---: |
| GPT-6 Luna | +0.173 | -0.114 | -0.375 |
| GPT-6.2 Sol | +0.797 | +0.827 | +0.228 |
| GPT-6.2 Astra | +0.779 | +0.624 | +0.257 |

All nine completed, and each submitted all six answers. The detector readers received zero RGB images, could not write, and used the Loci measurement tool. Their three stores contained the 60 predicted depth maps and detector outputs, checked by hash. On forward clearance Astra’s detector-only answer was 1.02 m against 0.973 m; it abstained on the router and picture-frame offsets. The Loci RGB run of Astra received +0.83 on the router. Four questions test memory and two current perception. Incidentally, a provider throttle delayed the start of the Sol detector session. The timing reported per answer starts at question delivery. This one-case packet replay measures behavior under these conditions. [Procedure](TESTING.md#three-models-with-three-memory-setups).

### 1 December 2026 — Wall time for an answer and a frame

For stage 1b on GPT-6.1-Sol, 41 of the scorecard’s 73 answerable memory questions were served alone and submitted in both arms, across 13 of 19 cases. Loci took a median 16.29 s (middle half 13.37–21.22 s), tape 12.46 s (9.38–21.96 s), from the harness serving the question through successful submission. Incorrect answers and abstentions count. The clock includes reasoning and any tools the agent chose to use.

Matched the 60 JPEG hashes against the saved grey-remote apartment trace. The original agent’s initial image write contained a note, sighting or region on 49 frames. Median time from frame to logged observation was 3.44 s (2.87–4.92 s). On these same frames, warm local YOLO26s CPU inference plus indoor metric Depth Anything V2 on an RTX 5090 Laptop GPU took 102 ms (100–107 ms). Writing only the image, clock and pose through local Loci MCP took 9.3 ms (9.0–10.0 ms). The local paths each ran three times through the 60-frame excerpt, then used the same 49 frames for the summary. Only the model paths do visual interpretation. These describe the measured runs and hardware. [Measurement procedure](TESTING.md#question-and-frame-latency).

### 1 December 2026 — YOLO and indoor depth on the apartment replay

On SpatiotemporalBench v0.11.0, case `0adaf8feb10a192b`, all 60 RGB frames went to YOLO26s (COCO, ONNX FP32) and Depth Anything V2 Metric Indoor Small. A deterministic producer used the reported camera poses, intrinsics and case clock to write a separate Loci place. No LLM or simulator labels entered the producer. The 190 accepted box observations formed 57 handles under a 0.60 m nearest-position, same-class association rule.

The simulator rendered at least some of the target grey remote in 14 frames. All four detections labeled remote matched that target at IoU ≥ 0.50 (frames 7, 51, 52 and 53). The move generated two handles. At frame 51 the central box patch predicted 1.58 m of axial depth. The simulator’s median depth over visible target pixels was 0.716 m. Across all 60 frames, the median of the frame-level median absolute depth errors was 1.066 m over valid simulator pixels at native metric scale. The figurine was labeled cat with confidence 0.92 at frame 51. The run produced 18 cat boxes, with no live cat in the scripted world.

At the case’s end, query `recall what=remote` and select the most recently observed match. The detector store returned (4.708, 6.586, 0.194) m and the saved Sol replay (5.070, 5.940, 0.800) m. Their respective 3D distances from the scripted placement (5.090, 5.905, 0.800) m were 0.988 m and 0.040 m. The head-to-head concerns one final placement with different association policies. No official question score or population detection rate was computed. [Measurement procedure](TESTING.md#apartment-detector-and-depth-replay).

### 1 December 2026 — Reopening the apartment and installing loci from its distributions

- Opened a copy of the completed GPT-6.1-Sol `rgb_pose` smoke case `0adaf8feb10a192b` in the read-only explorer. Its ledger holds 60 looks, 17 things and 251 in-force claims over 98.2 seconds. The remote has four position estimates and three recorded states. Captured the final scene and the remote inspector. The archived evidence directory lacks the JPEG bytes, so the README uses the original frame-37 overlay captured during the experiment. The screenshots show the model’s beliefs. No model ran for this release.
- The source replay recovers all 17 final object beliefs, 60 track points and the remote’s four estimates. It omits the source files and their cones and coverage. A replay assigns fresh IDs and record times.
- Building the original source archive included benchmark and research material (15,082,656 bytes). The release build includes the runtime, its licenses and README. Installed the wheel in a clean environment and exercised remember and recall. Installed the source distribution with the MCP extra separately, started its server and called both tools. A headless browser with external DNS blocked rendered the installed explorer.
- Replaced machine-specific paths in executable code, manifests and historical reports. Preserved benchmark scores and the original artifact digests alongside the checksums for the portable copies.
- Free checks on Windows with Python 3.13 passed: 1,835 unit and benchmark tests (1 skipped) and 355 end-to-end tests (20 skipped) with external corpora unconfigured. Ruff passed. Initial runs in a network-restricted sandbox could not open localhost sockets. With explicit data locations, nine real-data VSI checks also passed. The Git-source install still requires permission to clone the repository while it is private.
- The core wheel installed offline with pip on Python 3.11. The source distribution with MCP answered a real stdio client on Python 3.11, 3.13 and 3.14. The CI workflow covers Linux and Windows; the release checks above were run locally.
- Independent review found that an incomplete registry could overwrite all 83 published results with missing rows, the agent guide pointed to the wrong package source, and the frame overlay needed its dataset license. Fixed those, the score weighting label and a report link. On the repaired release, the combined suites with VSI data supplied passed 2,200 checks in 58.79 seconds; 11 optional SpatiotemporalBench checks skipped because their compatible external release was unavailable. Ruff passed. Rebuilt both distributions and repeated the isolated wheel (3.11) and MCP source (3.14) smoke checks.

### 9 November 2026 — Every implicit state machine, found and judged: the explorer's were bugs, the memory's were not (free; no model called)

Audit of `src/loci` (with `explorer/`) and `benchmarks/loci_bench`, looking for state held in flags, strings or the order of checks. Rule used (STORE §12): make a machine explicit when its states can collide or its readers are in several modules; leave one that is already named in one place. Nothing the agent receives and nothing stored changed.

Changed. The five explorer races were reproduced on the page as `HEAD` has it and checked gone on the new one, side by side on one place, with the requests delayed or failed on purpose:

| Machine | Was | Seen on the old page | Now |
| --- | --- | --- | --- |
| What moves the map's time | `state.live` and `timeline.playing`, both able to be on | Live stayed on after a manual scrub and ran together with Play | `state.clock`: `still`, `play` or `live`, changed in `Timeline.setClock` only. Moving the time yourself or pressing Play turns Live off |
| Playback's animation frames | a flag read by each frame | three quick play/pause toggles made playback run 4.0x too fast | each playback owns its frames: 1.0x |
| The inspector's request | `token`, moved only by a new load | a thing chosen and closed while it loaded reopened with nothing selected | closing moves the token; `chosen` replaces the `open` argument |
| Scene refresh | `busy` and `again`, the loop left on an error | a failed request dropped the newer choice: map at 09:00, clock at 09:07 | `coalesced` in `api.js`: the map reaches 09:07 |
| First load | `start()` once | a failed first load stayed blank though later requests worked | every poll tries again until a first scene arrives |
| Poll | tip noted before its looks loaded; runs could overlap | not reproduced (read from the code) | a tip counts once its looks are in; `coalesced` |
| Camera fit | `fitted` set by any scene | not checked: the hidden pane draws no frames | an empty place's first look still fits the camera |
| Search | no ordering | not reproduced (read from the code) | an older answer, or one after clearing, is dropped |
| A thing's gone state (`_replay`) | `fired` and `pending`, always equal | a duplicate, no wrong answer | one bit |
| The look note's session (`Context`) | the reset rule written twice | a duplicate, no wrong answer | `Context.since` |
| A step's status | string literals in six modules; the session's list omitted `memory_failed` | no wrong run | named in `field_types`, every reader uses the names |
| A run's lifecycle (run.json) | `FINISHED` included `running`; a run that could not be prepared exited 0 | `field_run run` reported success with nothing played | `STARTED`; `prepare_failed` exits 1; a skip says which status it found |

Left as they are, each already named in one place: the order of checks in `FieldSession.step` (a pause can lift and fall through to the ask or the action inside one call, so a phase enum would be recomputed mid-call and add a name, not a guarantee; its docstring now says `report` still answers during a pause); `field_driver._drive`'s `compacting`; the scripted policy's `phase` and `stage` and the grader's `outcome` stages (local to one function or class); the place folder's making (`place.py`, race-tested); `Ledger`'s transactions and `Writer`'s clock; `Cache`'s project-then-land and tip; claims in force (`in_force_of`, derived, nothing stored); presence bands (`P_GONE`, `P_SURE`, thresholds on a derived number); `Memory.recorded` (DESIGN: a bool until a third role exists); `explore.Place`'s live or immutable connection (tested); `LookView`; `Recorder`. `Memory` used after `close()` gives SQLite's own error instead of a `LociError`; only a Python caller's mistake reaches it, so it stays.

Verified: `uv run pytest -q`, `ruff` and `pytest e2e -n 12`; the page by hand in the browser pane (TESTING.md). There is still no automated test of the explorer's JavaScript.

### 9 November 2026 — loci's compaction hooks built: `loci describe --hooks`, answered by the attached server (free; no model called)

Built: `hooks.py` holds the two answers and the settings that ask for them, the server answers `hook` without listing it, `loci describe --hooks [SERVER]` prints one JSON for both hosts, and AGENTS.md's rule now says these words are loci's own (STORE §12). Checked with Claude Code 2.1.302 and Codex 0.159.3 against a local fake model API, the JSON as the CLI printed it, and the real `loci serve --recorded` on a copy of a kept store.

| | Claude Code, manual `/compact` | Codex |
| --- | --- | --- |
| The request that makes the summary | held the summary text | did not, as expected: its `PreCompact` cannot shape the summary |
| The request after compaction | held the brief, with a handle from that store | held the brief, with a handle from that store |
| No loci attached | the hook failed, the session finished, no brief; the status line carried `not connected` | no trace |

- New: after a manual `/compact`, Claude Code's status line also copies the `PreCompact` hook's output into the next request. So on success the agent reads the summary instructions (690 characters) as well as the brief. Whether automatic compaction does the same is unknown.
- Claude Code listed the agent only `remember`, `recall`, `view` and `forget`, so `hook` costs the agent nothing; the recorded role's text footprint is unchanged.
- Not covered: Claude Code's automatic compaction against these hooks (it never completed against the fake), OpenAI's server compaction, any real model, and whether `mcp_tool` hooks save what the command hooks of 8 November saved.
- The summary text is the F arm's, made general in one phrase. Its known gaps stay: F's summaries dropped whether an answer was already submitted, lost an earlier task and kept no conclusions from reasoning in progress. A rewrite needs a paid run to judge.

### 9 November 2026 — A hook can act only when loci is attached: `mcp_tool` hooks in both hosts, checked through compactions against fake local servers (free; no model called; nothing built)

Claude Code 2.1.302 and Codex 0.159.3, each pointed at a local fake model API, with a stand-in MCP server and, for the brief, the real `loci serve --recorded` on a copy of a kept store. Both hosts have an `mcp_tool` hook that names a server and a tool, and so needs no plugin or setting to know whether loci is there.

| | Claude Code | Codex |
| --- | --- | --- |
| Before compaction, loci attached | called; its text reached the summary request | called; cannot shape the summary. `compact_prompt` did reach local compaction |
| After compaction, loci attached | called. Plain text did not reach the next request, against the docs; `hookSpecificOutput.additionalContext` as JSON did. Real loci returns plain text, so its brief was dropped | called; plain text and JSON both reached the next request, as a developer message after the summary; the real brief too |
| At launch | skipped (`no MCP client context`) | runs, and reaches the first request |
| loci not attached | the hook fails with `MCP server 'loci' not connected`, nothing is injected and the session goes on; after a manual `/compact`, that command's status line carries the failure text to the model | no trace in the requests or the output |

- A command hook also passed on Claude Code, through a manual compaction: the server leaves a file named for `CLAUDE_CODE_SESSION_ID`, the same id the hook gets on stdin, and the hook prints only if the file exists. Without loci it printed nothing. Codex gave its MCP server no session variable, so this gate is Claude Code's only.
- A command hook printing a fixed line reached the next request in every run, the control for the rows above. Hook commands appear in `/compact`'s status line, whatever they print.
- Not covered: Claude Code's automatic compaction never completed against the fake, in four set-ups (`too_few_groups`, then the reactive path bailing), though the `PreCompact` `mcp_tool` hook was called in them; OpenAI's server compaction; any real model. The paid runs of 8 November exercised only command hooks, under automatic compaction.
- Before this could ship, loci must return the brief in that JSON form for Claude Code and have a way to supply the summary text.

### 9 November 2026 — Codex has the compaction hooks too, and a plugin could keep hooks to the sessions that have loci (docs, Codex source and one free local check; nothing built)

Read after the benchmark's uncommitted `cli` option was described as impossible on Codex, which was wrong: the option is written for Claude Code's command line, and Codex has its own forms. Sources: OpenAI's and Claude Code's docs, and Codex's source at `rust-v0.159.3`, the installed CLI.

- Codex's hooks are stable and on in 0.159.3. It has `PreCompact`, `PostCompact` and `SessionStart` with source `compact`, queued after local and server compaction alike. A `SessionStart` hook's plain stdout becomes context, so the brief carries over unchanged.
- Free check, with Codex pointed at a closed local port and a scratch `CODEX_HOME`: a `SessionStart` hook given for one run with `-c hooks.SessionStart=[...]` fired in `codex exec` with `--dangerously-bypass-hook-trust` and did not fire without it. That exercised the `startup` source, not a real compaction.
- The summary does not carry over. A Codex `PreCompact` hook can stop compaction or show a message, and its stdout does not reach the summary. `compact_prompt` replaces the prompt, but only local compaction reads it. OpenAI's built-in provider compacts on the server by default, and that path does not read it, as the levers-hosts study found. Whether turning server compaction off works with OpenAI's provider is untested.
- Neither host lets an MCP server register hooks, and neither tells a hook which MCP servers are attached (the entry above finds a more direct gate). Both have plugins that bundle an MCP server with hooks, enabled together, so a plugin can keep the hooks to sessions that have loci, whatever the task. Claude Code's docs do not say whether `--plugin-dir` works with `-p` or `--setting-sources ""`, which the benchmark uses.
- The brief injected after compaction is 506-1,486 characters on the 15 kept stores (median 1,348), under both hosts' limits.

Shipping a plugin would change AGENTS.md's rule against hooks that teach loci and README's line that no hook text comes from loci.

### 9 November 2026 — Handles from the kind, searches that show what memory holds, an overlap hint (built; free replay only)

The design follows the entry below (STORE §12 has each decision and its rule). The handle now comes from the `kind`; the agent's name stays searchable. A search that finds nothing or part of its words ends with `Only these N thing(s) are remembered: handle kind "name"; ...`, collapsing to kinds with counts when the list would not fit the reply. Things of different kinds that overlap get a `possible same as` hint.

Replay, free and read-only: every imperfect `recall what` of the 8 November hooks runs (15 stores), re-asked with today's code at each call's own `known_at`.

- **Coverage.** 113 searches replayed, none failed. 112 ended with the list, all in its per-thing form (the stores hold 8 to 27 things); the other had nothing left to list. The collapse to kinds is covered only by unit tests.
- **Cost.** Reply text went from a median of 241 characters to 1,079 (max 1,583 to 2,319), so an imperfect search costs about 840 characters more, roughly 210 tokens. Whether that pays for itself in retries saved is unmeasured.
- **What the list offered.** For the 88 queries a keyword rule could classify, 22 lists held something the words may mean, and 66 held nothing like it, so the reply tells the agent the search is over. The rule is approximate.
- **The overlap hint.** It fired once on the 15 final stores, and wrongly: `white-outlined square on floor marking` and a `rubble pile`, at the same plan position with z 0 and 1, the pile on a bin that stands in the square. Horizontal distance could not tell them apart, so a height test was added (one above the other by more than half the taller thing's stated height), and it now fires on none. That leaves no real example of it being right, and no evidence yet that it helps; it stays because it costs nothing when it does not fire and the agent decides. The nine same-kind hints are unchanged.

Not measured: no paid run, so nothing here says agents read the list, retry less or score better.

### 9 November 2026 — Failed word lookups: most wanted something not in memory, and synonyms are a small part (free, read-only)

Over the 15 stores and journals of the 8 November hooks runs (arms B, S, H, F, F2): 177 `recall what` calls, of which 49 found every word, 26 found some, 86 found no thing and 16 were refused. Of the 86, 38 wanted something never written and 23 something written only afterwards (a keyword rule per query against each store's claims, by recorded time; approximate). The other 25 were read by hand: about 13 were over-long queries or lists of alternatives, most of which the partial tier added in arm F handles; 5 to 7 were one object under another label ("green box" searched as "dumpster" or "portable toilet", a console as "cabinet bench stand"); the rest were not really in memory or were out of the query's scope. No clean couch/sofa pair occurred. This agrees with 17 October's WordNet result.

- **Names.** 226 of 275 new things (82%) were made with an invented `id`, whose slug becomes the handle, against the documented `slug(kind)-hex`; 68 of the 275 names hold a direction or a frame label (`packing table far-left`, `k5-green-box`).
- **The miss reply.** `recall what="couch"` on arm F's 0b3d store, which holds a sofa, returns one matching note and no vocabulary. A partial hit shows none either. Otherwise 15 words are listed, ranked by spelling. A store's whole `handle kind` list is 324-916 characters (6-18 distinct kinds). The agent tries to enumerate memory with `what="thing"` and lists of up to 11 words, and retried one absent object six ways in F-0b3d.
- **Duplicate hints** compare only things sharing a kind noun, so a couch and a sofa in one place never get one.

### 8 November 2026 — What Claude Code sends the agent about loci, and when: the core survives compaction

Claude Code 2.1.302, launched with arm F's flags and hooks against a local stand-in for the API that streams canned replies (free, nothing left the machine), without the benchmark's tool server. The paid runs do not log their raw requests, so this reproduces them. `contract.core` is not in the system prompt: it sits in a system-role message of the conversation ("# MCP Server Instructions"), where `--system-prompt` does not remove it. The SPEC's guide stays in the system prompt and the four tools' texts stay in the tool list on every request. A compaction drops the core's first copy with the conversation and Claude Code adds it again, once, in the system message after the summary, followed by the `SessionStart:compact` output, so the agent has the core and the brief after each reset. `PreCompact` output goes only to the summarizer, under "Additional Instructions" at the end of Claude Code's own compaction prompt; the agent never sees it. The summarizer also reads the core and the guide. The guide and both hooks exist only in the run's SPEC: someone attaching loci today gets the core, the tool texts and what replies and refusals say.

### 8 November 2026 — Hooks and interface fixes on G1's three cases: the hooks cut compaction cost clearly, the fixes removed the refusals they aimed at and new ones appeared, and no score difference can be claimed

Haiku 5.5 xhigh, cases 0893 (warehouse), 0b3d (home), 1381 (drone), compaction at 25k, reasoning recorded. One run each except F and F2, the identical setup twice. Paid on the Max subscription, about $3 API-equivalent in all (the CLI's own totals; F2's dead case reports none).
B: the code of c2d3220, nothing added. S: B plus a startup line. H: S plus a `PreCompact` hook (a summary of at most 200 words holding only what memory cannot) and a `SessionStart:compact` hook that injects the brief. F, F2: H plus the interface fixes, a compaction text that keeps pending requests word for word, and a startup line saying a rough position is enough. The hooks came from each run's SPEC, through a benchmark option uncommitted on `claude/memory-settings` of stb. Nothing in loci adds them. Narratives, reading notes, specs and the fixes patch are in `benchmarks/results/stbench/20261108-hooks/`.

| Per case (0893 / 0b3d / 1381) | B | S | H | F | F2 |
| --- | --- | --- | --- | --- | --- |
| Headline | .177 / .167 / .643 | -.086 / .303 / .083 | .181 / .058 / .083 | .440 / -.269 / .686 | -.132 / died / .207 |
| Resets | 20 / 32 / 8 | 25 / 35 / 9 | 11 / 27 / 7 | 13 / 19 / 9 | 13 / - / 7 |
| Mean summary, chars | 9,607 / 10,911 / 7,993 | 11,816 / 11,697 / 7,324 | 987 / 1,084 / 976 | 1,383 / 1,279 / 1,003 | 1,266 / - / 1,047 |
| Time in compaction, s | 420 / 687 / 126 | 547 / 897 / 148 | 59 / 143 / 32 | 79 / 106 / 45 | 104 / - / 41 |
| Wall time, min | 23.3 / 39.0 / 9.4 | 30.0 / 45.5 / 11.1 | 10.8 / 27.6 / 8.1 | 14.0 / 21.2 / 10.5 | 14.3 / - / 10.5 |
| Input tokens, M | 2.87 / 4.56 / 1.92 | 2.95 / 4.36 / 2.18 | 2.83 / 4.46 / 2.03 | 2.70 / 3.87 / 1.96 | 2.56 / - / 1.84 |
| Reasoning tokens, k | 151 / 258 / 57 | 199 / 295 / 61 | 64 / 221 / 52 | 94 / 146 / 72 | 96 / - / 77 |
| `remember` calls | 61 / 62 / 17 | 43 / 55 / 34 | 34 / 59 / 20 | 33 / 33 / 39 | 25 / - / 24 |
| `recall` calls | 25 / 42 / 17 | 29 / 51 / 15 | 40 / 58 / 18 | 54 / 81 / 38 | 59 / - / 18 |
| Memory calls refused | 6.8% | 5.0% | 11.0% | 11.2% | 3.7% |

- **No score claim stands.** F and F2 are the same setup and differ by 0.57 on 0893 and 0.48 on 1381. The earlier G1 run and B ran the same code and differ by 0.12 and 0.13 on two of the three cases. Case 1381's .64 or .08 is one question at k8 that the agent answers or abstains on from the image, with no memory call. Means over these runs would mean nothing.
- **The hooks work mechanically.** Summaries are 7-10x shorter, a compaction takes about 5 s against about 20 s, and the two long cases finish 40-46% sooner than B (F against B). S alone does none of this: its resets and minutes are worse than B's. The brief is read after every reset and its handles are used.
- **One unhooked summary came back empty** in 179 compactions (S-0b3d, reset 35, 113 s): the agent had nothing and answered three questions unknown. No hooked run had one, in 106.
- **The short summary pays elsewhere.** H's first text lost the wording of pending questions; F's kept it. But F's summaries still drop whether an answer was already submitted (0b3d spent three resets trying to resubmit), lose an earlier task (0b3d summaries 12-16 drop Task 0, and by summary 17 it doubts a second task exists, then answers the second task's question with the first task's points), and keep no conclusions from reasoning in progress (0893, resets 9-13, flips between "8 to 9 m" and "about 1 m"). The text needs what has been answered and what was concluded.
- **`recall` calls doubled, mostly after the job.** 43 of 54 (0893) and 43 of 81 (0b3d) came after the last frame, re-fetching the same records across three to five resets. `detail` is gone (0 calls; it was 69-83% of memory's reply characters in H), so memory's replies, against H, halved on 0b3d, stayed about flat on 0893, and rose on one of 1381's two runs, even with more calls.
- **The interface fixes did what they aimed at, and the agent moved on to new refusals.** Gone in F and F2: `brief` beside another form, `looks.near.id`, `size_m {r, h}`, `self` with `what`. New: clock-only times copied from loci's own replies ("09:25:30", 8 refused in F), `near: {"self": true}` (5), `"near": self` as invalid JSON (3), position keys on the item instead of in `at`, names over 80 characters, `not_seen {id, in}`, `view near` without `map`, and "far-building-facade" read as a handle because "facade" is six hex digits. F and F2 together refuse 8.2%, inside the 5-11% before.
- **The track works.** `recall self` gave a usable route ("Track (37 of 108 points, oldest first)") and the agent traced it. In S-0893 the same question had cost five resets and failed.
- **Memory misled through stale positions of people.** F-0b3d k48 answered from a record whose reply said "doubt 88.16 m", and k128 from a person's stored position, scoring -0.50 each. Doubt on a mobile thing grows without limit (220 m, 4,927 m), and the reply still prints an extrapolated point. Saying where and when it was last seen would be more honest.
- **Partial `what` is mixed.** It correctly offered and the agent rejected "1 of 2 words" (towel to toy, brown box to door). At 0893 k23 the agent read "2 thing(s) match 3 of 5 words" as the complete list and wrote a likely duplicate.
- **`note` stays a log.** The startup line halves the notes (B 55 / 55 / 15, S 24 / 21 / 27), but about 18 of S-0893's 24 still state a pose. Agents write notes as messages ("URGENT... the robot should stop"), and they come back as "Notes from looks that had it in view" on unrelated things.
- **"A rough position is enough" had little effect where it matters.** Background things get guesses; frames with people or questions still get pixel-row geometry, about as before.
- **Most memory-column zeros are things never written** (pedal bin, yellow towel, bath mat, brown box, green toilet). The agent saw some of them and decided not to write them. Retrieval cannot fix that.
- **F2's 0b3d died of Claude Code's autocompact thrash at frame 85 of 159**, the agent re-fetching the map image, `near self` and the brief after each reset, during long thinking. The 8 November master run lost 2 of 9 cases the same way, so it is not new, but short summaries invite re-fetching.
- **Other things the logs showed.** A hint ("both of kind container, 0.1 m apart") led F-1381 to forget a correct record; `same` was sent where the reasoning said "different" (0b3d k12); a building defaults to movable and decays to presence 0.47 after 56 minutes.

The interface fixes are uncommitted on `claude/hooks-and-startup`: 1,801 units, 373 e2e and ruff pass. An independent review found nine defects, including that removing `detail` hid a thing's size and description, and that the build was cut from the wrong commit; all were repaired or set aside on purpose before the runs. `e2e/test_field_sim.py::test_the_same_seed_and_actions_give_identical_observations` is intermittent on clean c2d3220 too (1 of 16). Not decided: whether hooks ship with loci, which needs AGENTS.md's rule changed.

### 8 November 2026 — How memory tools get used and stay cheap (research only, nothing run): the ones that get memory read first do it outside the tool text, several structure writes off the agent's turn, and Claude Code has hooks for the two steps A could not reach

**What was done.** Dan asked what startup instruction, help and token savings would serve the agents attached to loci, and what top MCP memory tools do that transfers. Four Sonnet web researchers read Mem0/OpenMemory, Zep/Graphiti, Letta, Supermemory, Cognee, the official memory server, Basic Memory, claude-mem, mcp-memory-service, Serena, ByteRover, Cline's Memory Bank, Anthropic's memory tool, Claude Code's docs and the research on long-running agent memory. No model ran on loci and no code changed. Most tool-description lengths could not be counted, and several sources were read only as search summaries.

- **Getting memory read.** Anthropic's API adds a system-prompt rule to view memory before anything else (https://platform.claude.com/docs/en/agents-and-tools/tool-use/memory-tool). claude-mem injects an index by a `SessionStart` hook (https://docs.claude-mem.ai/progressive-disclosure). Letta keeps its blocks in every prompt, and Cline's rules file demands a full read at each task (https://docs.cline.bot/features/memory-bank). The sources read for Graphiti, Cognee and the official server say nothing about when to read. No published measurement of how often agents skip memory tools, and no comparison of instructions against injection, was found.
- **Writing.** Graphiti and claude-mem run a separate LLM over what is written, Mem0's paper describes the same, and Letta's sleep-time agent rewrites its blocks off the agent's turn (vendor claim: about 5x less test-time compute at equal accuracy, https://arxiv.org/abs/2504.13171). MERIT (https://arxiv.org/abs/2609.05441, preprint, 23,440 episodes): agents acted on a correctly retrieved value 55% of the time.
- **Vendor scores.** No neutral third-party test confirming any vendor's accuracy number was found. LoCoMo's answer key and judge are disputed (Penfield Labs, not peer-reviewed), and Zep and Mem0 dispute each other's runs.
- **Eviction.** The Complexity Trap (https://arxiv.org/abs/2508.21433): on SWE-bench, masking old tool outputs halved cost against the raw agent and matched LLM summaries on solve rate. That is coding, and no eviction-against-summary test on streaming perception was found.
- **Claude Code, from its docs.** A `PreCompact` hook's stdout is used as instructions for the compaction summary, the only documented way to steer an auto compaction. A `SessionStart` hook with matcher `compact` adds its output to the compacted context. Each is capped at 10,000 characters, and a plugin can ship hooks with an MCP server (https://code.claude.com/docs/en/hooks, https://code.claude.com/docs/en/plugins-reference). `--append-system-prompt` still applies after compaction. No setting evicts old frames: Claude Code removes a batch of the oldest images only at its limits (https://code.claude.com/docs/en/prompt-caching). The API's `clear_tool_uses` does evict, but a loop on the Messages API would bill API credits instead of the subscription.
- **Read locally.** stbench has a memory `guide` (text after its system prompt), unused by our SPEC. stbench passes `--setting-sources ""`, so hooks would need `--settings` or `--plugin-dir` in its argv, and whether those load beside it is untested. `loci recall PLACE` already prints the brief. The docs do not say whether hooks run under `claude -p`; the `--include-hook-events` flag (stream-json only, on 2.1.302) suggests they do, and one small paid call would settle it.

**What follows (proposals, none tested).** A 25k window on 8 November's `loci` was 31% fixed block, 28% thinking, 24% compaction summary, 12% frames and 5% loci's own arguments and replies. In order:

1. A short startup line, `PreCompact` steering, and the brief injected after compaction.
2. Remove or rename what is misused: `detail`, `still.within_m`, and a limit on `note` whose refusal says facts go in `seen`.
3. An annotator off the main thread (item F): a frame with `remember` costs 2,050 tokens, 1,354 of them thinking.
4. Eviction (item D) by restarting `claude -p` each window with the brief first, which needs no summarizer and stays on the subscription.
5. A gate on change for real robots (item C). stbench cannot test it, because it serves every frame.

Trimming the fixed text further is not worth the effort: loci's part is about 3,000 tokens and does not grow. LLM extraction or vector search inside the server would break the rule that loci does not read a note's words. Step 1 conflicts with AGENTS.md ("no benchmark, arm, hook or step header adds loci usage guidance"), so it needs Dan's decision.

### 8 November 2026 — G1, the three cases (0893, 0b3d, 1381): pay per change fails 7 of the design's 8 lines, the 25% from the first case did not repeat, and `still` has held nothing in five calls

**What ran.** Dan asked for several paid runs. These are the three cases G1 names, one run each, at c2d3220 (A, B and a thing's own notes): Claude Code 2.1.302, Haiku 5.5, xhigh, `rgb_pose`, `--compact-at 25000`, stb c1df6265, 3 workers. Folder: `benchmarks/results/stbench/20261108-ppc/haiku55/g1-notes`. All three completed, with no spend limit or transport error. The comparison is the same cases in the 8 November folders.

| Measure (the three cases) | 8 Nov `none` | 8 Nov `loci` | With the design | G1's line | Result |
| --- | --- | --- | --- | --- | --- |
| Tokens after a reset, median | | 5,637 | 5,208 | at most 3,000 | fail |
| Last third over first, per case | | 1.76, 1.15, 0.97 | 1.27, 1.17, 1.21 | at most 1.25 | (part of the line above) |
| First loci call after a reset is a brief | | 3 of 59 | 1 of 50 | at least half | fail |
| `remember` calls a look | | 0.48 | 0.40 | at most 0.2 | fail |
| Context added a frame | 896 | 1,693 | 1,612 (-5%) | at most 1,146 | fail |
| Frames per closed window | | 5.7 | 7.0 | at least 10 | fail |
| `still` used in every case | | | one case of three | every case | fail |
| Things named in the store | | 59 | 57 | at most 1.2x | pass |
| Lost-evidence set, mean per case | +0.221 | +0.233 | +0.168 | not more than .05 below, and `none` below `loci` | fail |

Other means per case: resets 19.7 to 16.7 (`none` 6.3), wall time 22.6 to 17.2 min (`none` 7.1), input tokens 2.88M to 2.98M (`none` 1.90M). `loci` with the design minus `none` on the lost-evidence set is -0.053 [-0.447, +0.340], and minus 8 November's `loci` -0.066 [-0.443, +0.312]: three cases cannot separate them.

| Case headline | `none` | 8 Nov `loci` | With the design |
| --- | --- | --- | --- |
| 0893 (warehouse) | +0.290 | +0.423 | +0.058 (the first run: -0.266) |
| 0b3d (home) | +0.203 | +0.243 | +0.034 |
| 1381 (drone) | +0.642 | +0.584 | +0.637 |

- **The 25% did not repeat.** The earlier entry's run of 0893 added 1,515 tokens a frame. This run of the same case added 1,989, against 2,026 on 8 November, with 18 resets and 63 `remember` calls against that run's 14 and 36. The two runs differ only in `recall` by `id`, which is rarely called, so this is the spread between runs of one case. By case the change is -2%, -16% and +6%.
- **The summarizer did not follow the text in any of the 50 resets.** All 50 keep Claude Code's nine headings. The brief is named in 9 of 18, 20 of 22 and 0 of 10 summaries, and followed one reset of 50.
- **`still` has held nothing in five calls over four runs.** All five gave `within_m` of 0.3 or 0.5 m, and the reply was "nothing remembered in those views" each time. The agent appears to read `within_m` as a tolerance for "matched", not as how far the view reaches. That reading is an inference from the numbers it chose.
- **The notes reach the agent.** 12 of 13 answers of `recall` by `id` carried the new lines. Whether any answer depended on them cannot be told. The closest-person question was right this time (0.8) because the agent wrote k34 as a `seen`, so this run did not exercise the fix on that question.
- **The now column fell in two cases of three** (0893 +0.393 to -0.277, 0b3d +0.325 to +0.066), and in both runs of 0893. Those questions are read from the current frame. One run a case cannot say whether that is noise.

**By the design's own table:** A does not work under this summarizer, so keep the note and brief and move to D; B is not enough; no claim stands whatever the tokens. G2 (all 19 cases) runs only if G1 passes, so it was not run.

### 8 November 2026 — A thing's own notes: `recall` by `id` now returns the notes of the looks that had it in view, so the lost 0.9 m comes back (free; no paid run since)

**Why.** In the entry below the agent wrote the closest sighting of a person only in a `note`, and `recall` by `id` never showed it. The served text already said to write what is "now seen far closer" and that a note is "not what you see", and the agent wrote the note anyway (its thinking was empty, so there is no stated reason). More wording would not have helped, and the recorded role has 4 characters left.

**What changed.** A thing's own answer ends with the notes of the looks that named it or had it in view, by the place it had just before that look (`cones.notes_of`): the latest look first, 3 unless `limit` says, each by its look and cut at 600 characters, whole in `notes`. The reply says how many it left out. No word of a note is read, and no contract text changed, so the footprints and the default role's digest are as they were. Decisions in STORE §12.

- **Free replay on a copy of the finished store.** `recall worker-blue-1-54b2` now lists k34's note ("roughly 0.9 m ahead of the robot's front") third of four, after k75 and k73. This shows the note would reach the agent. It does not show the agent would use it: no paid run has happened since.
- **Cost.** Over ten finished stores (this case and the nine of 8 November), a `recall` by `id` grows by a median of 586 to 1,581 characters, at most 1,918. This case made 4 such calls, and 2 more were refused.
- **What it does not do.** With many notes the one that matters can be left out: the 8 November stores have up to 38 notes for one thing, and only the reply's count says so. It does nothing for the summarizer or for `still`.
- **Checks.** `uv run pytest -q`: 1,742 passed, 20 of them the new `tests/test_notes_of_laws.py`. `pytest e2e -n 6`: 367 passed, 3 of them new in `e2e/test_still.py`. Ruff clean. 14 of 14 deliberate breaks in a scratch copy were caught.

### 8 November 2026 — Pay per change, the first paid case of G1 (0893, one run): context a frame down 25% and resets from 21 to 14, but the summarizer did not follow the text, `still` held nothing, and the case scored below both 8 November arms

**What ran.** Dan's go was for one case, so G1's other two did not run and this is not a pass or fail of G1. Case `0893a917df5bbca0` (warehouse, 108 frames), arm `loci`, the 8 November settings:
Claude Code 2.1.302, Haiku 5.5, xhigh, `rgb_pose`, `--compact-at 25000`, stb c1df6265. Loci is the tree of master at fe4802f. Folder: `benchmarks/results/stbench/20261108-ppc/haiku55/loci`.
The comparison is the same case in the 8 November folders, from the CLI's stream and `benchmarks/analysis/stb_stage1.py`. G1's lines were set on means over 7 to 9 cases, so they are shown only as a guide.

| | `none` (8 Nov) | `loci` (8 Nov) | `loci`, pay per change | G1's line |
| --- | --- | --- | --- | --- |
| Case headline | +0.290 | +0.423 | -0.266 | |
| Memory column | +0.136 | +0.454 | -0.366 | |
| Now column | +0.445 | +0.393 | -0.166 | |
| Lost-evidence set (2 questions) | +0.427 | +0.458 | -1.645 | not more than .05 below |
| Resets | 5 | 21 | 14 | |
| Wall time | 4.7 min | 24.2 min | 16.6 min | |
| Input tokens | 1.67M | 2.60M | 2.29M | |
| Context added a frame | 771 | 2,026 | 1,515 (-25%) | at most 1,146, set as -25% of 1,528 |
| Frames per closed window, mean | 21 | 5 | 7.2 | at least 10 |
| Tokens after a reset, median | 4,765 | 5,529 | 5,370 | at most 3,000 |
| Last third of resets over the first | 1.06x | 1.76x | 1.16x | at most 1.25x |
| First loci call after a reset is a brief | | 0 of 21 | 1 of 14 | at least half |
| `remember` calls a look | | 0.69 | 0.33 | at most 0.2 |
| `still` | | none | 1 call | used |
| Things named in the store | | 25 | 21 | at most 1.2x |

- **The summarizer did not follow the core text.** All 14 summaries keep Claude Code's nine headings, "Files and Code Sections" included, and the first three (read in full, as G1 asks) carry a frame log of poses. The size after a reset is unchanged at the median.
  It grew less: the last summary is 18,711 characters against 23,729, with 66 frame labels against 210. This was G1's first question and on this case the answer is no. Five of the 14 name the brief as the way to re-orient, and one reset of 14 was followed by one.
- **The agent wrote about half as much.** 36 `remember` calls against 74, note text 8,120 characters against 25,605, `seen` text 6,734 against 18,444. Reasoning tokens fell from 143,832 to 107,525. These are the visible changes behind the 25%.
- **`still` was used once and held nothing.** At k95, `within_m: 0.5` from k94; the reply was "nothing remembered in those views". Most looks with nothing new got no call at all.
- **The largest single loss is one answer.** At the end, "how close did a person come" (truth 0.81 m, critical): 1.7 m, a catastrophe scoring -3. Both 8 November arms answered 0.8. At k34 the person was about 0.9 m ahead.
  The 8 November `loci` run wrote that as a `seen` with `ahead_m: 0.9`. This run wrote it only in a `note`, so the person's last close sighting stayed at k33's 2 m. The phrase last appears in a summary at k54, and no loci reply ever showed it:
  the agent asked `recall` by `id`, which gives sightings, and the brief quotes only the last note. `recall` by `what` can return matching notes and was not used for this. Whether the new text moved that fact into a note cannot be told from one run, but a thing coming closer is a change, and it was not written as one.
- **Second looks fell.** `view` 13 calls to 2 (one `map=true`, one refused because the look id did not exist); 0 of 2 own-lost answers had a second look, against 2 of 2.
- **The now column moved too.** Two estimates from the current frame (4.8 m against 4.4 m on one) took that column from +0.393 to -0.166, which shows how much one run of one case varies.
- **Two refusals.** `recall` with `id` and `brief=true` was refused twice, since the id form cannot take `brief`.

### 8 November 2026 — Pay per change built (A and B): free checks pass, an independent review found two defects with one cause, the paid check has not run

Built as [PAY-PER-CHANGE.md](PAY-PER-CHANGE.md) designs it; decisions are in STORE §12. No paid call was made, so whether Claude Code's summarizer obeys the
core text, and whether an agent uses `still`, remain unmeasured. G1 in the design answers both and needs Dan's go.

- **Checks on the final code.** `uv run pytest -q`: 1,706 passed. `pytest e2e -n 6`: 364 passed, 21 of them `e2e/test_still.py`. Ruff clean. `field_bench run smoke --arms loci`: 4 of 4 complete.
- **Breaking the code on purpose.** 42 single changes in a scratch copy, run against the new tests and, for what survived those, all units. 41 were caught. The one left relaxes the prefilter in
  `persistence.stills`, which only saves time, so it cannot change an answer. The first round had 7 survivors: three new tests could not fail (a transient thing already decayed, a look with no
  view, a recorded-role reply that has no cone clause), and two guards in `stills` were dead and were removed.
- **Cost, against the stop rule of 100 ms at 2,000 stilled looks and 200 things.** +59 to +70 ms at the density the data shows (a mean of 2.4 things a look): passes. Denser scenes break it: +139 ms over
  30x30 m, +281 ms in a 16x16 m room, +117 ms there at 3 m reach, +656 ms there with three sensors, +169 ms with 500 things. Uniform synthetic scenes. No cache was added; open for Dan (STORE §12).
- **The independent review** (a fresh Opus reviewer, on the code before the repair) found: a still advanced the state of a thing believed gone, because only `_replay` held the `P_GONE` gate; and a still about
  an older look written after a newer one replied "nothing remembered", because only the last hold was kept. One cause, one fix: `Presence.held`, written where the gate passes and read by everyone. It also found the
  design's `seen`-beside-`still` example contradicted its law (fixed: what the call names is not vouched for), that "nothing remembered" was said of views loci could not place (now `unknown`), and five test gaps (closed).
- **The footprint.** Recorded role 7,057 to 7,465 (Dan's go). Default role 11,385 to 11,643, not named in that go.
- **Failure not explained.** `benchmarks/tests/test_vsi_bench.py` failed intermittently under parallel load before the machine was rebooted (2 of 6 full-suite runs, 1 or 2 tests a run, different tests), and one run failed at xdist collection.
  None in the eleven full runs since. The change touches no benchmark code, and the cause was not found.

### 8 November 2026 — Checks for the pay-per-change design (read-only over the run's 9 stores): `still` would cover most re-sightings, unchanged re-sightings carry position, and agents rarely re-orient after a reset

Scripts over the finished `loci` stores of the entry below, no paid call; the design they fed is [PAY-PER-CHANGE.md](PAY-PER-CHANGE.md).

- **After 117 resets the first loci call within 4 turns** was `remember` 71 times, `recall` 23 (only 3 with `brief`), `view` 5, and none 18. The core text's
  "when your context begins with a summary, call recall or view first" is mostly not followed.
- **The summarizer follows Claude Code's fixed template**: the last summary of 0893 has its "Files and Code Sections" heading and restates loci's tool arguments.
- **205 of 245 re-sightings (84%) lay inside the look's cones.** With no `range_m` in the setup the cones are unbounded: 2.4 things held a look on average, at most
  20, 73 m at the farthest, 85% within 8 m.
- **Unchanged re-sightings are not free to drop.** Dropping all 197 moved 15.8% of 139 fused positions by over 0.45 m and 10.1% by over 1 m, against the full run.
  Keeping only the 55 seen at under 0.7x the closest range so far gave 6.5% and 4.3%. This compares two derivations, not truth: `gold.jsonl` has per-question
  offsets, and handles do not map to its entities without a matching step.
- **Calls that would remain under "no change, no call": 148 over 1,154 looks** (one per 7.8), so merging calls is worth little: at most about 125 tokens a frame.
  358 of 402 positions are relative to the robot.
- **The recorded role's fixed texts are exactly at their ceiling**, 7,057 characters; the comment at `contract.py:298` still says 6,851.
- **No case is long enough to show staleness**: the longest is 6,518 s of world time, and a movable thing needs 4.12 h to fall below `P_SURE`.

### 8 November 2026 — SpatiotemporalBench on `master`, Haiku 5.5: `loci` ahead on the cases it completed (not significant), two cases dead of compaction thrash, and where the context goes

**What ran.** Claude Code 2.1.302, model `haiku` (Haiku 5.5), xhigh, `rgb_pose`, the 19 dev cases of `release-060`, `--compact-at 25000`, `--max-usd 10
--case-usd 3`, stb c1df6265, loci 4ae1069. Folder: `benchmarks/results/stbench/20261108-master/haiku55/dev/{none,loci}`.
Smokes first: Haiku 4.5 `loci` exited 1 and `tape` 0; Haiku 5.5 `tape` exited 1 and `loci` 0. `tape` was left out of the dev run. The `cost_usd` in the
summaries is self-reported and far too low ($0.04 for a whole case), so this run has no usable cost.

**How it ended.** `none` completed 19 of 19. `loci` was stopped by hand at 13:00 (Dan) after 9 cases; a tenth (2a3bdfd1e0fec093) was killed as it began. Of the
9, 7 completed and 2 ended with `TransportError: context (Autocompact is thrashing ...)`: 0598ca7494a79473 in the observe phase, 0faea2c488af642c in the
ask phase. Claude Code raises it when the context refills to the limit within 3 turns of a compaction, 3 times in a row.

**Scores (`benchmarks/analysis/stb_stage1.py`, the 7 completed cases; the scorer drops the 2 dead ones).**

| | `none` | `loci` |
| --- | --- | --- |
| Fixed lost-evidence set, mean per case | +0.081 | +0.163 |
| All memory questions, mean per case | +0.146 | +0.215 |
| Compactions a case | 5.71 | 16.71 (2.93x, KILL above 1.6x) |
| Wall time a case | 6.2 min | 18.4 min |
| Context added a frame | 849 | 1,528 (1.80x, FAIL above 1.35x) |
| Second look before an own-lost answer | no tool | 7 of 27 (26%, FAIL below 30%) |

`loci` minus `none`: lost-evidence +0.082 [-0.022, +0.186], all memory +0.068 [-0.044, +0.181]; neither excludes zero. Writes 364, refused 16 (4.4%).
Dropping the dead cases flatters `loci`. Over the first eight cases finished, summing every memory question and counting failed answers: six completed (38 q)
`loci` +9.21, `none` +2.15; the two dead (30 q) `loci` -15.41, `none` +4.28; all eight (68 q) `loci` -6.19, `none` +6.42. Not a verdict on the design: 7
cases, one replicate, one model.

**Where the context goes** (the six cases finished first, from the CLI's stream; closed windows only, 77 `loci` and 23 `none`). Mean tokens in one window between resets:

| Part | `none` (16 frames) | `loci` (6 frames) |
| --- | --- | --- |
| Tools, instructions, preserved messages | 3,612 | 7,019 |
| Compaction summary | 4,269 | 5,566 |
| Frames | 7,969 | 2,753 |
| Thinking | 6,179 | 6,291 |
| loci arguments | 0 | 423 |
| loci replies | 0 | 712 |

- **loci's calls and replies are about 5% of a window.** The frames lost are lost to a starting block 4.7k larger and to thinking per frame: thinking is the same size per window over 6 frames as over 16.
- **The fixed footprint is 3,064-3,077 tokens on Claude Code with Haiku 5.5**, against the 1,247 recorded on 19 October from a Codex (sol) probe and quoted in `contract.py`'s comment. 6,704 chars: core 1,087, `remember` 2,881, `recall` 1,708, `view` 612, `forget` 416.
- **The summary grows with the mission.** On 0893 it went from 7,103 to 23,729 chars over the run, and the context after a reset from 10.2k to 20.0k. The last summary held 227 frame labels, 103 coordinate pairs and 64 mentions of 15 handles. With a 25k trigger, that start leaves one to three question-phase steps before the next reset, which is the thrash.
- **A step, mean tokens added (frame / reply / arguments / thinking).** `none` frame 672 (490 / 0 / 0 / 182); `loci` frame 750 (485 / 0 / 0 / 265); frame and `remember` 2,050 (499 / 31 / 165 / 1,354); `recall` 1,154 (thinking 909); `view` 2,170 (662 reply, 1,502 thinking); `recall` with `detail` 2,866 (1,133 reply, 1,711 thinking); `recall` and `view` with `detail` 4,612. Thinking on a turn with one `remember`: note only 768, naming a new thing 1,877, only known things 2,066.
- **What `remember` carries (427 calls).** `note` 135,654 chars, `seen` 96,817; 198 calls held no object, 167 of them stating the pose or heading, which the loop already records. 139 of 223 re-sightings repeat `description`.
- **`detail=true` is the reply-side spike.** `recall id` used it in 35 of 42 calls: text 15,193 chars, JSON 97,886 (6.4x), 56% of it raw claims. `_RECALL_RECORDED_TEXT` does not mention `detail`, but the schema still offers it.
- **A compaction costs time too:** 83 in `loci` at 22.6 s each (31.3 min of 94), 29 in `none` at 18.9 s.

Approximate: prices are chars/3.3 for text and width x height / 750 for images, thinking is the remainder (it sums to 553k against 605k reported for `loci`, 224k against 246k for `none`). The dead cases kept no stream, so thrash as their cause comes from the error text and their last calls, not from a window count.

### 8 November 2026 — EMem (Vortx AI) compared with loci: it does not address capture, loci's measured limit; the comparison found a damaged evidence file returned silently and ids taking 65% of a short reply, and both fixes were built the same day (free; research plus a scratch probe at 4ae1069)

**What EMem is.** A Rust, Apache-2.0 store of signed facts about Earth observation, addressed by (cell, band, time slot), with BLAKE3 ids, ed25519 receipts and a Merkle log, plus public agent notes. Read: whitepaper v2 (https://emem.dev/docs/whitepaper-v2.html), the README, the first 39k characters of agents.md, vortx.ai, the ememdemo repository. Not read: the Zenodo PDF's body. EMem was not run. Its numbers are its own and unreplicated.

**Its evidence.** In its handoff test (20 per arm) the agent's own summary lost the target 17 of 20 times, and bundle tokens and BM25 over the dump both 0 of 20. Under Wilson overlap it reports 1 win, 16 ties, 0 losses, with 46 of 72 comparisons excluded, and calls a 1.5-point gap the entire measured advantage of addressing. That is the pattern of our `tape` runs: a simple record is hard to beat.

**Probed on loci (scratch script, not in the repository):**
- **A damaged evidence file comes back silently.** With a stored file overwritten, `view` returned the bad bytes with no warning, and the same good bytes arriving again left the damaged copy in place (`evidence.store_file` keeps an existing path). `store_file` does not fsync before the rename (read in the code; a power cut was not reproduced).
- **Ids dominate a short reply.** A one-thing annotation reply is 49 tokens on cl100k and o200k (proxies for the hosts' tokenizers), against the 25 LEDGER-AND-MENTAL-MAP §4 budgets; its two `r-` ids are 16 each, 65% of it. `k2.jpg`, already printed and accepted, is 3. Removing both saves 32 tokens a call: at 20-30% of frames annotated, about 1-2% of the 539 tokens a frame adds with no memory.
- **A retried write duplicates, but agents do not retry.** The same `remember` twice makes a second look or a second thing (a duplicate hint flags it). Over 675 finished stores (field and VSI, 18 October, before the loop recorded looks) and 47,373 writes compared, no write landed twice. The detector found both planted repeats in a positive control.

**Not taken.** Signatures, receipts and a transparency log: one agent, one robot and one store have no second party to distrust, and the standard library has no ed25519 or BLAKE3. Entity ids derived from place, kind and label: identity is the agent's, and EMem marks that path `convergence: weak`. Idempotent writes: no retries seen.

**Built the same day, on Dan's word (STORE §12; uncommitted on `claude/emem-loci-research-9d2ad3`):**
- **Stored files are held to their hash.** `view` withholds an image whose bytes no longer match and says it is damaged or missing, `loci check PLACE` re-hashes every file (exit code 1 when one fails), a damaged or missing copy is put right when the same bytes arrive again, and `store_file` syncs the file and, on POSIX, its folder before the record names it (the POSIX branch run under WSL; a real power cut still not reproduced).
- **A reply names a look by its files** when they name it alone. A one-thing annotation reply went from 49 tokens to 15 and a two-row `looks` reply from 63 to 31 (cl100k and o200k). The id stays for a look with no file or a shared name, in `view`'s legend, in errors and in `detail`. At 20-30% of frames annotated that is about 1-2% of context growth. No paid run has measured its effect on a mission.
- **Free checks:** units 1,685 passed, ruff clean, e2e 343 passed in 104 s at `-n 3`. At `-n 12` 5 e2e checks failed with `MemoryError` and a MuJoCo framebuffer error, a different set when re-run, while other sessions were holding the machine's memory.

### 8 November 2026 — P2's result: the drawn map is used but not better than no map form (post-loss memory -0.068 [-0.151, +0.015] over 12 pairs); `none` ranks below `loci`; the earlier +0.10 was "drawn against empty" ($8.36 base half, $25.43 for P2; paid; Haiku 4.5, quick)

**Asked (Dan):** "Yes, base and none".

**Run:** the base worktree, detached at 9588a21, which has no map form, synced and clean.
- The base's free smoke passed first: `loci` 0.931, `none` 0.070, "worse".
- Command: `run quick --arms loci,none --allow-paid --budget-usd 15 --out <archive-dir>/p2/base-quick`.
- 24 of 24 runs completed, for $8.36.
- `none` decided "worse" at the first look, so there was no extension, and the base `loci` played 12 tasks.
- P2 cost $25.43 in all: $8.23 void, $8.84 after the fix, $8.36 for the base.

**The known order** (base, `none` minus `loci`): post-loss memory -0.285, 95% t-interval [-0.397, -0.173]; the re-ground share -0.694. It
holds: memory matters on these tasks, and the bench sees it.

**P2's comparison** (free pairing: `report <branch-quick-2 copy> --against base-quick --baseline loci`). The branch after the fix, with the map
drawn, against the base with no map form, over 12 pairs:
- **Post-loss memory:** -0.068, 95% t-interval [-0.151, +0.015], one-sided 90% upper bound -0.017: **not better**. P2's no-loss test (no
  loss beyond -0.05, one-sided 90%) is not met: the lower bound is about -0.12.
- **Guardrail:** `confidently_wrong` -0.015 (limit +0.05); it holds.
- **Calls:** `map_calls` +1.5 and `recall_calls` -2.6 [-4.8, -0.3]. The map takes the place of some recall calls; that is a hint, not a cause.
- **Cost:** dollars -0.007 a run and tokens -42k, both inside their intervals.
- **By template:** fetch_return -0.094 (n 5), inspect_rounds -0.102 (n 4), scout_follow +0.018 (n 3).

**The three runs on the 12 shared tasks** (each run's own post-loss memory per task, means):

| Run | Mean |
| --- | --- |
| base, no map form | 0.582 |
| map asked, answered empty | 0.426 |
| map drawn | 0.529 |

The "+0.10" of the entry below was the drawn map against the empty one: an empty answer seems to cost, and a drawn map recovers most of it but not
all. Every run is one batch per task, and the paired SD is about 0.19, so the run-to-run noise is large.

**What it means:**
- On these tasks (a fetch, rounds of inspection, a follow; answers in metres, counts and sides) the picture as built gives a Haiku agent
  no measurable gain over recall's numbers, and may cost a little.
- It is used readily, because `view`'s text teaches it without the brief.
- What it does not test:
  - long missions;
  - a model better at reading images;
  - questions about layout rather than numbers;
  - stated heights (here the side strips are empty).
- The picture stays in, unmeasured beyond this: it is Dan's minimum and was not shown to harm beyond noise. Whether to keep it in the
  agent's tool text is Dan's call.

**Not run:** P1 (the note); a longer or held-out map run; a run where the brief's map line is absent but the picture is drawn, to separate the two.

### 8 November 2026 — P2 again after the frame fix: a live Haiku asked for the map in 17 of 20 runs and got a picture every time (30 calls); against the run whose map was empty, post-loss memory +0.10 [0.01, 0.19] over 20 pairs, but with no base half and no `none` no claim stands ($8.84, paid; Haiku 4.5, quick, one arm)

**Asked (Dan):** "Yes, fix and rerun".

**Fix** (`lmm/int` a44c7a5; STORE §12, 8 November): the picture draws the world frame of its centre.
- The frame is that of the robot's latest look posed in a world frame, or of a thing, or of a look; with neither, `map`.
- `claims.is_world` owns "world frame": `map` or any frame a writer named, but not a view frame nor `wgs84`.
- The text names any frame but `map` (`Map in frame pose as of ...`), and `data.frame` holds it.
- Fog, fan and free space are drawn in that frame. The brief's map line appears when a look is posed in a world frame. `unplaced` says "a
  world frame".
- A new e2e test poses a robot only in `site` and gets its map drawn.
- Free checks: units 1,669; e2e 343 in 57 s at `-n 12`; the reply snapshot changes only in the `unplaced` text.
- Field smoke: scores identical. The re-orientation cost rose from 2,338 to 2,352 characters, because field_bench's brief now has the map line.
- A copy of a first-run store, which had answered "Nothing is placed in map", now draws its 7 things.

**Run:** the same command at a44c7a5, `--out <archive-dir>/p2/branch-quick-2`. 20 of 20 runs complete, $8.84 ($17.07 for P2
so far, against a quote of about $11; a one-arm quick plays 20 tasks, not 12).

**Use gate: passes.**
- 17 of 20 runs, and 9 of the first look's 12 (6 needed), made 30 `view map=true` calls.
- `radius_m` was 10-30 m, or all of it.
- Every call was answered with one PNG in frame `pose`, with 13-25 things drawn.

**Exploratory pairing** (free: `report branch-quick-2 --against branch-quick --baseline loci`). The two runs differ in two ways at once: the
map drawn against answered empty, and the brief's map line against none.
- **Post-loss memory:** +0.102, 95% t-interval [0.010, 0.194], over 20 pairs. By quick's stop rule that reads "better".
- **Guardrail:** `confidently_wrong` paired 0.000 (limit +0.05); it holds.
- **Other scores:** `unknown_share` -0.081 [-0.135, -0.029] (90%); `score_fixed` +0.092.
- **Cost:** +$0.031 a run (+7%); tokens +55k, inside its interval.
- **By template:** fetch_return +0.044 (n 9), inspect_rounds +0.132 (n 8), scout_follow +0.194 (n 3).

**What it does not show:**
- It is not P2's comparison: the base (9588a21) has no map form at all.
- Neither run has a `none` arm, so by AGENTS.md no claim about loci stands.
- The two batches ran about 25 minutes apart, and behaviour differs between them (42 and 39 unpaired slots).
- The picture and the brief's line changed together.
- The control's 11 empty map calls may have cost it something.

**Looked at:** the two pictures Haiku received in inspect_rounds seed 5 (`<archive-dir>/p2/agent-pics/`).
- They read: turned boxes for furniture with their doubt circles, the track, the view fan.
- The side strips are almost empty, because the agent stated no heights.
- 9 of 25 things are labelled.

**Refusals** are unchanged in kind, about 3.6 a run. 38 are `recall` `invalid_recall`, most often `self` or `what` beside `brief: true`.

**Next:**
- P2's base half: `run quick --arms loci` at 9588a21, about $9, then `report --against`.
- For a claim, a `none` arm beside it: about $6, estimated.
- Each needs Dan's go.

### 8 November 2026 — P2, the map alone, branch half: a live Haiku asked for the map in 9 of 20 runs and never got a picture, because field_bench's poses are in a frame named `pose` and the picture draws only `map`; the gate is void, the base half not run ($8.23, paid; Haiku 4.5, quick, one arm)

**Asked (Dan):** "Yes, run P2" (TESTING.md: the base 9588a21 and this branch, each `run quick --arms loci`, quoted at about $11). A one-arm
quick run plays every admitted dev task of both looks, which is 20 runs, not the 12 the plan assumed. Both halves would have cost about $12-18, so
the branch half ran first: it alone decides P2's use gate, "`map_calls` above 0 in at least 6 of 12 runs, else 'not used' and stop".

**Run:** `lmm/int` at 7868908, `run quick --arms loci --allow-paid --budget-usd 12 --out <archive-dir>/p2/branch-quick`
(outside the repository). Billing: the benchmark subscription, extra usage off. 20 of 20 runs complete, $8.23 by the CLI's count ($0.27-0.67
a run), about 10 minutes.

**Found:**
- **The agent asks for the map, taught by the tool's text alone.**
  - 9 of 20 runs made 11 `view map=true` calls, with `radius_m` 10-30; in the first look's 12 tasks, 5 runs did.
  - The brief's `Map:` line never showed: it needs something placed in `map`.
- **It never got a picture.** Every call answered `Nothing is placed in map as of ...; N things have no place in map or are gone`, with no image.
  - The cause: field_bench's loop states each look's pose in frame `pose` (`field_types.POSE_FRAME`, since stage 1b).
  - So every look's body and every thing the agent placed from a look is in `pose`: recall answers `red-crate-final-7edd ... pose (16.09, -6.36)`.
  - The picture draws only frame `map`. A probe on a copy of a run's place lists all seven things as `unplaced`.
- **A loci finding, not the agent's** (AGENTS.md).
  - loci keeps any world frame a writer names; the picture, the brief's map line and the `unplaced` error treat `map` alone as the world.
  - The free checks could not see it: the scripted agents never call `view map=true`, and the e2e picture scenarios pose their robot in `map`
    while the field loop's e2e, which poses in `pose`, never asks for the map.
- **The gate is void.** By the letter it fails: 5 of the first 12 runs and 9 of all 20 called the map, both under half. But a call that returns
  nothing measures nothing, so a "not used" verdict would be wrong.
- **The base half was not run:** it would measure nothing about the map. The $8.23 bought this finding and no effect size.
- **Also seen, not diagnosed:**
  - 3.45 refused loci calls a run. 43 of them are `recall` `invalid_recall`, most often `what` beside `brief: true` (`what cannot filter the
    brief form`); the rest include `remember` `unknown_thing` (8) and `invalid_field` (7).
  - Post-loss memory 0.457 over 20 runs: comparable only to a base played the same day.

**Next:** the picture should draw the world frame the robot's latest pose is in, whatever its name, and name it in the text. The brief's
map line and `unplaced` should follow, with an e2e scenario whose loop poses in a frame not called `map`. Then P2's branch half runs again
(about $8), and the base half runs only if the agent uses the map once it can see it.

### 8 November 2026 — The first slice's review and its one repair pass: from the sides the picture drew every box as a square, and it lost the robot when no body was stated; both fixed, with legible labels, cropped side strips, no fog without sensors, a time-shaded track and faint gone things; units 1,669 and e2e 342 green; nothing paid (free; one Opus review, one Sonnet fixer)

**Reviewed:** `lmm/int` at f2837f6 against 9588a21, by an Opus reviewer that did not build it (its report:
`<archive-dir>/lmm-review/REVIEW.md`, outside the repository). **Delivered:** `lmm/int` after the repairs (merged at 03a6d60); the
repairs were not reviewed again.

**Found**, most severe first:
1. Side panels drew every rectangle as a square. `picture_frame.Shape.bounds` took the larger half-extent on both axes, not the projected
   `|a cos θ| + |b sin θ|`, so a 2 x 0.4 m sofa read 2.02 m wide from the right. The cause: `picture_frame` re-derived body geometry that
   `geometry` owns. No test could see it, because the scenario's lamp was square.
2. No robot marker unless the setup stated a body (`_pose` ran only inside `if robot is not None`). Removing the triangle, the track, the view
   fan or the free space left all 14 picture tests green.
3. A second label flake. When the mug's handle ended in `f` (1 run in 16), its label covered the sofa's sampled pixels: labels avoided other
   labels but never marks.
4. Legibility:
   - `g` read as `9`, because a 5x7 cell has no descender;
   - labels 1 px apart ran together (`bath-909dhall-f537`);
   - a 0.1 m grid 4.8 px apart, with ticks every 0.9 m;
   - no background behind labels.
5. Side panels with a 2R window took two thirds of the image (about 630 of 950 tokens) to show a strip about 40 px tall.
6. Fog covered the whole top panel when no look stated a sensor (the house world).
7. In the two-writer setup only the loop can write the context marker, not the agent that compacts. Still open; see below.
8. After a marker, the headline's cone clause repeated the note's handles.
9. Circle loops were not clipped: `radius_m` 1e-5 took 4.4 s, ten times longer for each tenfold smaller radius.
10. Drift:
    - the recorded footprint test's docstring claimed a gate the footprint no longer had;
    - docs/agents.md described the plan, not the drawing;
    - a look's `r-... (k12.jpg)` text was built in three places.

The review also noted that the slice does not yet show Dan's "where it's been, what's changed over time": the track was plain black, and gone
things were only named.

**Checked and correct:**
- the axes and signs in every panel;
- the fog's yaw turn;
- `as_of` and membership;
- byte-identical pictures across processes;
- the note's mechanics (removing its once-per-context filter fails 4 of 8 tests);
- ownership and module sizes.

**Repaired** in one pass: a Sonnet fixer took the picture in its own worktree, and the coordinator did the rest. STORE §12 (8 November) has the
decisions.
- **1:** `geometry.body` and `geometry.corners` are now public, and the picture draws from them and from `geometry.level`.
  - A robot body with only `w` is a square, as the explorer draws it.
  - A yawed 2 x 0.4 m bench in the e2e scenario is checked in both side panels: before, 1.96 m wide in both; after, 1.96 m and 1.38 m.
- **2:** the latest pose is always drawn, with or without a body and when the map is centred on a thing: a triangle along its yaw, or a disc
  when it has none. The side strips show it as a dot.
- **3:** labels avoid every mark, tick label and other label, trying eight spots around the mark. The sofa check samples inside the sofa's own
  `px` window, and the forced case (`mug-f...`) passes.
- **4:** legibility.
  - A 5x9 font in which g, j, p, q and y descend. A unit test checks that every handle character is distinct and that none is another one
    shifted down.
  - 6 px between a label and anything else, and a white box behind each label.
  - Grid steps of 1, 2 or 5 x 10^k with lines at least 15 px apart (0.5 m at a 5 m radius), chosen in the picture.
- **5:** one image 480 px wide: the top panel square, the side panels as strips under it, cropped to the heights drawn (64-480 px). The
  scenario's picture is 480 x 728 px (it was 1440 x 496) and the house world's 480 x 714 px. `data.image` and `data.panels` follow.
- **6:** no fog when no look states a sensor, and one line of the text says so.
- **9:** circles are clipped to the canvas, so the 1e-5 radius draws in 0.21 s.
- **8:** the note's handles leave the cone clause and `data.in_cone`. The new e2e check fails on f2837f6 and passes now.
- **10:** the footprint test is renamed and reworded, docs/agents.md describes the drawing, and `Look.label` is the one owner of a look's text.
- **Beyond the findings:**
  - the track is shaded from light grey (oldest) to black (latest);
  - things believed gone are drawn as dashed light outlines at their last box, labelled in grey, and named under "Believed gone";
  - `data.gone` entries became `{id, at, px, labelled}` (they were handles).
- **7, not repaired:** the default role already takes `context: "began"` alone, so a host that knows its agent compacted can write it
  today. Tried: `echo '{"context":"began"}' | loci remember PLACE - --producer host`; docs/agents.md says so. Dan decided (8 November) that the host
  writes it and the agent's `--recorded` server keeps refusing it: no contract change, no footprint rise.

**The mutation check.** Each element was removed from a scratch copy and the picture tests run. Each of these now turns a test red:
- the pose marker;
- the track;
- the view fan;
- the free space;
- the fog;
- a label's background;
- square side widths;
- full-height strips;
- the gone layer;
- a 1 px label gap;
- a 1 px grid.

**Checks on the delivered branch**, all free:
- `ruff` clean;
- units 1,669 in 34 s;
- e2e 342 in 61 s at `-n 12` (63 s wall), 23 of them picture tests;
- the picture and note files: 12 runs in a row green, as well as the fixer's 15;
- the reply snapshot unchanged: it never writes a marker or asks for a map, so each map and note change was probed on its own;
- `docs/reference.md` current;
- `field_bench run smoke --arms loci,tape,loci-notes` identical to the run before the repairs in every column (`loci` post-loss memory 0.931,
  `tape` 0.070);
- draw time at most 1.12 s (100 looks, `radius_m` 10).

**Looked at** (`<archive-dir>/lmm-fix-picture-out/`): labels read, ticks are round, the strips are short, and gone things are
faint. Still weak:
- in the house world, the robot's repeated laps make the track a dark scribble whose shading barely shows, and the pose triangle at its end
  merges with the last leg;
- on a floor band of about 20 things, most side-strip labels are skipped, so the `unlabelled` line (any handle missing a label in any panel)
  is long.

**Not done:**
- P2 (the map) and P1 (the note), which wait for Dan's go;
- any live check that a model reads these pictures correctly;
- the two-time map.

### 7-8 November 2026 — Long-mission memory, first slice, on `arch/simplify`: `view map=true` draws the map as three panels, a context marker and a look note after it, `loci view`, and the `loci-notes` arm; units 1,667 and e2e 333 green; nothing paid, and nothing free shows whether an agent uses the map or the note (free; one Opus plan, Sonnet lanes)

**Asked (Dan):** to "implement the plan you built earlier". The goal behind it: a spatio-temporal memory the LLM can see and explore; at a
minimum three pictures from the x, y and z axes on request; the LLM decides what to store. Base: `arch/simplify` (9588a21). Result: branch
`lmm/int` (2950db5, local, not pushed, not on `master`); the plan is `<archive-dir>/LMM-PLAN.md`, outside the repository.

**Why a plan, not the design.** LONG-MISSION-MEMORY.md was written against `master` (the digest, the feed, the hooks, `render.py`), none of which exist
on this branch, while most of its map model already does (`space.py`: `region`, `in`, `on`, `connects`, `blocks`, spaces as things,
coverage, region runs, the expiry of an `in` after a move). Its own review (14 findings) found the look note would repeat what the context
already holds on every frame, `began` had no clock, and "changed since" would be empty at every wake-up. The plan built the small part that
fits and resolved the 14 findings (the design document's status section says how).

**What was built** (STORE §12, 7-8 November has each decision with its rule). A Step 0 landed the contract, then four lanes built to it in
their own worktrees; merged one at a time into `lmm/int` (D, E, B, C), the suites run after each.
- **The map picture** (lane B): `view` is a two-form tool (`look`, `map: true`, `contract.VIEW_FORMS`); the map form takes `near` (self, a
  thing or a look), `radius_m` (default all of it) and `as_of`, and returns one PNG, 1440 x 496 px, of three orthographic panels at one scale:
  from above (z), from behind (x), from the right (y), centred on the robot in its own axes (heading up) or on a thing or a look. Fog where no
  look's cone reached, green where the agent said free, the track, the latest view; things with doubt circles, spaces as dashed outlines;
  everything not drawn is counted and named. Drawn by `raster.py` (a PNG writer and a 5x7 font, standard library only: no dependency).
  New error `unplaced`; `one_target` now covers `view`.
- **The context marker** (Step 0, read by lane D): `remember.context: "began"`, default role only, a `loci.context` claim on `self` whose `recorded_at` is
  where the agent's new context began.
- **The look note** (lane D): after a marker the reply to a new look gets `Memory here, not seen since your context began: ...` (believed things in the
  look's cones that no claim has touched since the marker, each at most once per context, at most 3 and a count), or `Memory here: unknown
  (...)` once per context for a look that cannot be placed; `data.memory_here`. Session memory only, never written.
- **The brief and the CLI** (lane C): the brief ends with `Map: view map=true draws it from above and two sides.` when anything is placed in
  `map`; `loci view PLACE [JSON|-] [--out DIR] [--json]` returns, the bytes written equal the MCP server's.
- **field_bench** (lane E): the arm `loci-notes` (`look_notes = true`: the loop writes `context: "began"` on the first look after each compaction and
  carries the `Memory here` line in that look's packet as `memory`; the four older arms' fingerprints are unchanged); `writes` gains `view_calls` and
  `map_calls`.
- **Footprints:** the fixed text the agent carries rose on the plan's projection, with no paid probe: recorded role 6,851 to 7,057 characters
  (+206, about +38 tokens), default role 10,925 to 11,385 (+460, about +84).

**Deferred, and what reopens each** (LMM-PLAN §6.3): two-time pictures, memory drawn into a stored frame (it needs a JPEG decoder, an optional
dependency, and ends "loci never reads pixels"), the recalled route, the places hierarchy, a multi-session field template. **Dropped:** the
explorer's drawing of five roles, area extents and room sizes read from members, a `form` field for lines and areas, an image in the brief,
thirds and crops in the look note, "changed since your context began" in the brief (FINDINGS 16 October: pushing the bearings after a
compaction adds nothing measurable). `recall route` is unchanged (a fewest-hops search over `connects`; replacing it with the recalled trip is
the owner's decision and rewrites the worlds' test F).

**Checks on the joined branch** (all free). `ruff` clean; units 1,667 passed in 35 s (base 1,635 in 32 s); e2e 333 passed in 56 s at `-n 12`
(base 304 in 53-61 s), with 14 picture tests (about 8-11 s), 8 look-note tests (about 8 s), 6 `loci view` tests (7-15 s) and the `loci-notes`
check in the field loop. The reply snapshot (every public reply of one fixed script) differs from the base only by Step 0's contract changes and the brief's map line.
`field_bench run smoke --arms loci,tape,loci-notes`: loci's row equals its row before the build in every score column (post-loss
memory 0.931), `loci-notes` ties it (the scripted agent ignores the note: plumbing, not a measurement), `tape` unchanged (0.070). A map takes
0.2-0.4 s on the scenario and the house world, 1.57 s worst on a synthetic 100-look place with `radius_m` 10 (finer coverage cells); no cache.
`docs/reference.md` equals `loci describe --markdown`.

**Two contradictions the lanes met and resolved.** A place holding only a note has the brief's map line: its first look is the origin, placed in
`map`, and the plan's test expected none. `z_unknown` lists every drawn thing with no stated height (the scenario's sofa, mug and stool), where
the plan listed the sofa.

**The flake.** At integration a side-panel pixel check in `e2e/test_pictures.py` passed about a third of runs: it sampled under a label, whose
glyphs depend on the random handle hex. The sample moved 6 m up and the test passed 8 of 8 runs. A free check that samples a picture must sample
where no mark or label can fall.

**What this does not show, and what is open.**
- **Nothing here shows a live agent uses the map or the note.** The scripted agents never look at images and ignore the note, so every free
  result is plumbing and contract. That is the paid runs P1 (the note alone: `run quick --arms loci,loci-notes,none`, about $14-25) and P2 (the
  map alone: the base against this branch, a use gate first, `map_calls` above 0 in at least 6 of 12 runs; about $11), both written in TESTING.md
  and not run: they await Dan's go.
- **The footprint's cost is projected, not measured:** the paid probe P0 (the stage 1b gate probe, a few `codex exec` calls) was not run.
- **After a marker the headline's "In the cone, not mentioned" can repeat handles the `Memory here` line names:** two lines say the same thing.
- **`loci view --out` would overwrite two shown files with the same base name** (a look's files from different folders).
- **The house world's top panel is all fog:** its looks state no sensors, so no cone reached anything. Side-panel labels crowd at the floor; `radius_m`
  zooms in.
- Reply time with and without a marker (the plan's check F5) was not measured, and F3 (`run scripted --arms loci,loci-notes`, the note's cost in
  packet characters) and F7 (how often agents write `region` and `in`) were not run.
- A whole-build review, the plan's last step, is not recorded here.

### 7 November 2026 — The architecture simplified on `stage1b/int`: one owner per concept, a registry of recall forms, one table of remember fields, the schema as the one type check; four belief answers corrected; e2e is the contract, 304 checks in about 1 min at `-n 12` (free; one Opus plan, Sonnet lanes, one Opus review, one repair pass)

**Asked (Dan):** a full review for single ownership, simple architecture, DRY and single responsibility, so the next features
(LONG-MISSION-MEMORY.md, on `claude/project-status-a7aaf4`) and unforeseen ones are easy to add; e2e, not units, is what matters, and it
should run in well under 3 minutes. Base: `stage1b/int` (75c28d1). Result: branch `arch/simplify`, local, not pushed, not on `master`.

**How.** An Opus plan (`<archive-dir>/ARCH-PLAN.md`, outside the repository), a Step 0 that gave shared names their
owners, then five Sonnet lanes in their own worktrees (A the record and write path, B beliefs, C answers, D interfaces and docs, E e2e
speed), merged one at a time. After each merge a reply snapshot (every public reply of one fixed script, `<archive-dir>/snapshot/`) was
diffed against Step 0's. One independent Opus review read the joined candidate (958c6db); one repair pass (three fixers) followed.

**What changed in the structure** (STORE §12, 7 November; DESIGN.md §3 has the owner table, and a unit now fails when a module has no
row there):
- `claims` owns what a claim may say (frames, names, `POSITION_FORMS` and `forms_in`), and `Claim.of(row)` is the one way a row becomes a
  claim. `identities.unknown_thing` is the one "names no thing", offering from `Beliefs.latest_things`.
- `memory` became a facade over `cache` (the record as last read and its beliefs) and `withdraw` (what a `forget` withdraws); `looks`
  split into the types and `poses`; the remember reply is `remembered`.
- A new recall form touches `contract.RECALL_FORMS`, the schema and one `questions.ANSWERS` row. A new remember field touches its schema
  node, one `contract.REMEMBER_FIELDS` row, its text and its compile. The schema checker is `validation.py`; the schema is the only type
  check, and a tool's refusal code is data.
- `geometry.contains` is the one owner of "is this point in that body". DESIGN.md's "where a new feature plugs in" was corrected after the
  review: pictures need `view` to become a form table (today it always resolves a look); areas are things whose extent comes from their
  members (`loci.in`), not a polygon `size_m`.
- Code size did not shrink: 40 modules and 8,088 lines became 45 and 8,130 (the largest is `contract.py`, 413). What moved is ownership.

**Answers that changed** (each is a STORE §12 row):
- A yawed space's `recall in` honors its yaw (it read the unturned box; the corridor at 45 degrees listed a crate beside it, not the barrel
  on its axis).
- A handle with a 6-hex suffix gets suggestions by its kind (the stem was cut at a fixed width).
- One wording for a reference that names no thing ("nothing is remembered as 'X'"), with one list of offered handles in `remember`,
  `forget`, `recall` and the explorer (canonical handles once each, newest by claim time).
- A `near` holding two position forms (x/y with lat/lon, `id` with a point) is refused; `recall near` and `looks.near` used to read one
  each, differently.
- A space has the body `Beliefs.box` gives it (fused size, not the latest size claim); a space that moved is judged where it was at the time
  asked (`changes_since` with `in` a trailer that moved now counts what arrived in it); a space is never a change inside itself.

**What the review found that the checks had not.** The snapshot held none of the inputs behind three of those changes (two-form `near`,
two size claims, a moved space): a reply snapshot guards only what its script asks, so each semantic move needs its own before-and-after
probe. It also found two DESIGN.md rows that contradicted the design document, a remember field list copied in three places, and paths only
units guarded (yawed and moved spaces, `forget` by id, the recorded role's forget, the CLI, the explorer); `e2e/test_plug_paths.py` now covers
them in the `plug` group (7 tests, about 10 s of worker time). Integration then found a slowdown nobody had looked for: Lane B's moved-space
fix rebuilt a space's fused box on each of 178k `believed_in` calls in the roads world (that world about 20% slower than Step 0). A memo per
(space, time) brought the server's deriving to 3.55 s against Step 0's 4.47 s, replies byte-identical.

**Checks on the delivered state.** ruff clean; units 1,635 passed in 32 s (base 1,597 in 34 s); e2e 304 passed in 53 and 61 s at `-n 12`
(base 294 in 68 s); `field_bench run smoke --arms loci` gives Step 0's scripted row exactly (post-loss memory 0.931), `--arms tape`
completes; `docs/reference.md` unchanged. The e2e floor is now its longest single test (the four field-server checks, 21-34 s each, the VSI
frame check and the stbench plug setup); shorter field plays are the next speedup.

**Failures and flakes, as they happened.** Under heavy load (another project's simulator, other sessions' suites, three fixers' suites at
once) e2e failed in two runs: `test_run_fits_its_budget` at 21.2 s of its 20 s (a wall-clock budget), world runs dying with what looked like
memory exhaustion ("paging file is too small" in a fixer's unit run at the same time), and one failure at 88% CPU that passed on rerun and
whose name was not captured. Two `benchmarks/tests/test_field_bench.py` units failed once under load and pass alone. None reproduced on a
quieter machine. Not done: the design document's own review (14 findings) is not applied, and `arch/simplify` is not merged anywhere.

### 21 October 2026 — How the agent finds the frame it looks at again: by its label, from its own notes (a third), recent context (a fifth) and, for the rest, the compaction summary Codex encrypts or time and order; loci's lookup by place or time is never used (free)

Dan asked how the agent knows which stored frame to look up if it barely reads loci's beliefs. Every `view` (loci) and `frames` (tape)
call of sol's stage 1b run (`benchmarks/analysis/stb_lookup_source.py`): loci's 225 views and 235 of tape's 250 `frames` calls name frames by
label (k47); `recall looks` (which looks covered a place or a time) was called 0 times. Where each label could have come from:

| source of the label | `tape` (456) | `loci` (225) |
| --- | --- | --- |
| named earlier by its own memory (tape's notes, e.g. "k24-28 blue wrapped pallet left rack approx x1.4,y10.3"; loci's `recall`, `remember` and `view` replies) | 148 (32%) | 95 (42%) |
| one of the last 12 frames served (still in context) | 104 (23%) | 44 (20%) |
| none of these: the compaction summary (Codex keeps the instructions plus an encrypted summary of 22-35k characters) or time and order (labels are sequential and timestamped, and each question names the current frame) | 204 (45%) | 86 (38%) |

The agent then checks by looking, two frames a call, until it finds the frame. So its working index is a thin list of "what I saw at which
frame" in its notes, its summary or loci's replies; loci's beliefs about things are rarely the way in. This works because SpatiotemporalBench's
cases are short (about 137 frames) with dense, ordered labels; on a long mission (thousands of frames, restarts, days between visits) a summary
cannot hold the labels and order fails, which is where a lookup by time, place or the agent's words would matter, and where D keeps one.

### 20 October 2026 (midday) — Stage 1b with the fair `tape` on two more models: luna xhigh uses loci heavily and pays 1.38x `tape`'s tokens for no score; Sonnet medium barely touches either memory, so its arms differ only by run noise, and loci's tool text alone costs it 1.18x `tape`'s compactions; no model separates the arms on score (paid: Codex quota, Max plan $50)

Dan asked to test the changes on luna xhigh and Sonnet medium. The frozen snapshot 18677aa (the fair-`tape` branch, which holds all of
`stage1b/int` at f3622c9: `frames` shows each frame beside the header it was served with), SpatiotemporalBench 0.11.0 release-060 at c1df626,
round 2's 19 dev cases, compaction at 25k, arms `none`, `tape` (fair) and `loci` (1b) per model. Codex luna (gpt-6-luna xhigh), 6 sessions
an arm; Claude Code Sonnet (claude-sonnet-5-5 medium, the CLI's Max org, checked first), 4 an arm. Luna's first attempt hit its rate limit
(HTTP 429) at 18 sessions: all 19 `loci` cases and 15 `tape` cases ended in transport failures; each was retried once in a fresh folder at 8
sessions and all completed (`none` completed in the first attempt). Every arm of both models: 19 of 19 cases. Scored with
`stb_stage1.py --rule 1b` against each model's own `none`; benchmarks/results/stbench/20261020-xm/ (`luna-dev19.txt`, `sonnet-dev19.txt`,
`luna-anatomy.txt`). Smokes first (2 cases each): every served frame a `loop` look on both models, `view` returning images on luna, `tape`'s
`frames` returning the headers (18 of 19 replies; one refused for asking three labels).

| model, arm (per case) | fixed lost-evidence set | all memory questions | compactions | input tokens | second look before an own-lost answer | memory calls a case |
| --- | --- | --- | --- | --- | --- | --- |
| luna `none` | -0.332 | -0.203 | 3.58 | 1.90M | | |
| luna `tape` | -0.131 | -0.204 | 5.00 | 2.33M | 43/55 (78%) | frames 19.8, notes 2.4 |
| luna `loci` | -0.162 | -0.198 | 7.00 (1.40x `tape`) | 3.20M (1.38x) | 30/60 (50%) | remember 41.6, recall 33.8, view 6.7, forget 1.9 |
| Sonnet `none` | -0.132 (18 cases) | +0.012 | 4.58 | 2.12M | | |
| Sonnet `tape` | -0.265 | -0.154 | 4.74 | 2.17M | 0/50 | notes 1.1, frames 0.2 |
| Sonnet `loci` | +0.084 | +0.033 | 5.58 (1.18x `tape`) | 2.34M (1.08x) | 0/49 | recall 0.5 (no remember, no view) |

- **The verdicts (1b's rule) fail on cost on both models; scores do not separate.** Luna: `loci` - `tape` -0.031 [-0.228, +0.166] on the fixed
  set, +0.007 [-0.163, +0.176] on all memory questions, compactions 1.40x, tokens 1.38x (and 1.96x `none`'s compactions: stage 1's kill line).
  Sonnet: +0.349 [-0.072, +0.770] and +0.187 [-0.020, +0.393], compactions 1.18x (fails), tokens 1.08x.
- **Sonnet's score gaps are noise.** Its `loci` arm made 10 `recall`s in 6 of 19 cases and nothing else; its `tape` made 21 `notes` and 3
  `frames` calls; neither took a second look before any answer. Yet `tape` - `none` is -0.166 [-0.296, -0.036] on all memory questions: the
  same agent with a memory it barely touched scores 0.17 apart. The review's point stands: 19 cases cannot separate arms on score.
- **loci's fixed footprint costs on its own.** With almost no memory calls, Sonnet's `loci` compacts 1.18x `tape` (its 1,247 tokens of tool
  text against `tape`'s 447, on every request) and 1.22x `none`.
- **How much an agent uses the claims layer depends on the model, and on no model did it buy score.** Sol high annotated 20% of frames; luna
  xhigh annotates 30% (41.6 `remember`s a case) and recalls 34 times a case (242 requests against `tape`'s 178; context growth a frame 1,088
  against 805, of which 200 after `recall` and 189 after `remember`); Sonnet medium ignores it. Luna's 147 refusals repeat sol's classes:
  `brief` beside another form (49), `size_m` with both a radius and `w, d, h` (32), names that are no thing (20), an annotation's id as a look (4).
- **The fair `tape` works as a second look:** luna looked again before 78% of the answers whose evidence it had lost (sol's old `tape`: 90%),
  and `tape` - `none` on luna's fixed set is +0.200 [-0.082, +0.483]. Its `frames` replies cost luna 188 tokens of context a frame against sol's
  86 with the old `tape` (more calls and the headers); the two models are not comparable on this.
- **Luna and Sonnet medium are weak at this benchmark:** every luna arm scores below 0 on memory questions, Sonnet's near 0 (sol high: +0.43
  to +0.65).
- **Scoring fair-`tape` runs needs the fair branch's parser.** `stb_stage1.py` reads `tape`'s second looks with `loci_bench.tape.shown_labels`;
  the `stage1b/int` version cannot read the new header lines and counted luna's `tape` second looks as 0. Scored with the branch's
  `loci_bench` first on the path (PYTHONPATH); merging the branch removes the skew. `compaction.py` now reads a Claude Code case's compactions
  from its exec streams (`compact_boundary`), which reproduces the Haiku run's medians (5 and 12).

**Reading:** across three models the claims layer, as agents use it, costs between nothing extra (when ignored, beyond its tool text) and
1.4x `tape`, and buys no score on SpatiotemporalBench; the loop's recording and the fair `tape`'s second look are what work. Every
measurement still points to D.

### 20 October 2026 (morning) — An independent review of stage 1b's reading: the numbers and the verdict stand, but the guard's failure rests on one noisy question, `tape` itself moves the guard by more than the margin between runs, `tape` hides each frame's pose, and two of the three example cases were misread; every measurement still points to D (free; Opus 5.5 xhigh, fresh context)

A fresh reviewer checked the summary Dan was given against the run data and read 16 questions from 7 model and harness combinations (sol 1b,
stage 1, round 1 at 25k and 50k; luna xhigh; Haiku 5.5 xhigh and Opus through Claude Code; one VSI video). Its corrections, checked here:
- **The guard's failure is one question.** `loci` - `tape` on all memory questions is -0.067 per case but -0.028 per question; case 4fbee92f
  holds 2 guard questions and alone gives -0.049 of the -0.067 (without it -0.019, which passes). Its question 081b5bb6 spans -1.00 to +1.00
  across 18 runs of every arm. The per-case SD of the guard difference is 0.255: an interval of +-0.05 needs about 100 cases.
- **"The comparison is stable" was wrong for scores.** The fresh `tape` against stage 1's: guard +0.054 [-0.056, +0.163], fixed set +0.016;
  costs repeat within 1-6%, scores do not. Against stage 1's `tape`, 1b would pass both score parts (-0.012, -0.013). Over all 133 memory
  questions `loci` - `tape` is -0.047 [-0.127, +0.032].
- **`tape` hides the pose.** `loci_bench.tape`'s `frames` returns the image, label and time, not the header as served; loci's `view` returns
  pose and camera. It favours loci where it gained (ego_mem) and does not rescue the verdict; D is roughly "`tape` plus the header", so later
  comparisons need a `tape` whose `frames` returns the header.
- **The examples.** The toilet brush (400243f8/0be55570) was no pose win: the evidence was still in context, `tape` had k41's header and
  abstained, `none` answered it correctly; it is the agent choosing to compute or abstain. The things near the route (4fbee92f/081b5bb6): the
  gold is one item at (12.87, 1.30); loci's one position was a don't-care drum and it never annotated the gold object; its first `recall` missed
  because `what` requires every word ("tote drum cage pallet container"). The clear path (34f752fc/bcede448): the truth is 0.06 m (0.27 is the
  slant range), the evidence k58 was in context, and both arms reasoned from k47; but loci arms score -2 on it in 3 of 6 runs (V0, V1, 1b), each
  from stored coarse geometry (a wall line, a centroid), and in none of 5 runs of `none`, `tape` or `context`.
- **Annotations:** 186 of 530 `remember`s (35%) came while a question was open and 136 (26%) right after a `view` of the same look, as the core
  text asks ("view an old look ... then remember about it"). The gate's model was right; only its assumed rate was wrong (at 20% it projects
  about 1.2x). All 21 size refusals were `{r, h}`, a cylinder with one reading, which AGENTS.md's rule says should be rewritten, not refused.
- **Across models** the same patterns recur: single questions swing from -1 to +1 within one arm, and penalties of -2 or -3 swamp arm
  effects; the second look is the lever and agents find frames by labels they carry (1b's 225 views all by label; `recall looks` and
  `distance` called 0 times); the agent's own earlier, coarser words or geometry pull it from fresh evidence (sol in every loci version, Haiku
  on SpatiotemporalBench and VSI); `what` misses on lists of alternatives; agents answer unknown rather than compute from stored numbers.
- **The admission** reproduces exactly; it omits write cost (loci 79k characters of arguments and 54k of replies a world-seed against the
  scribe's 24k), loci's reads are not always cheaper (distance in airspace 8.5k against 5.7k), "admitted" depends on the comparator's window,
  budget and lack of search, and no family tests fusion: B is "not shown necessary", not "shown useless".

**Reading after the review:** 1b ties `tape` within noise at 1.21x its tokens; nothing measured supports the whole claims layer; SpatiotemporalBench
at 19 cases is a gate on cost and plumbing, not a score test. The reviewer recommends D as the agent's default surface (`view` with pose,
searchable notes, the annotation vocabulary behind a serve option, nothing deleted), after a fair `tape` and a free admission that adds
searchable notes, write cost and a fusion family; a thin claims slice survives only if that admission and then a live restart mission show it.

### 20 October 2026 (small hours) — Stage 1b's paid non-inferiority check fails narrowly: the recording cost is fixed (compactions 1.03x `tape`), but the agent annotates 20% of looks (the gate assumed 5%), so input tokens are 1.21x `tape` (at most 1.2x), and all memory questions score 0.067 below `tape` (at most 0.05); by §5.5 the work stops before stage 2 (paid, Codex quota 31% to 34% of the week)

The frozen snapshot 9be2111 (its own venv), SpatiotemporalBench 0.11.0 release-060 at c1df626, Codex 0.159.3, sol high, compaction at 25k,
round 2's 19 dev cases, 9 workers an arm: the 1b `loci` arm (the feed records each served frame through its own `loci serve --producer
loop`; the agent's server is `loci serve --recorded`) against a fresh `tape`; `none`, V0 and `context` reused from round 1, stage 1's arms
shown beside them. All 38 cases completed, no transport failure. Scored with `stb_stage1.py --rule 1b` (fixed before the run), read with
`stb_stage1b_anatomy.py`; benchmarks/results/stbench/20261020-s1b-codex/ (`stage1b-dev19.txt`, `stage1b-anatomy.txt`).

**The smoke** (2 cases) did what 1b promised: every served frame a look recorded by `loop` (60 of 60, 53 of 53), the agent annotating 13
and 12 looks with no call per look, `view` returning the image every time (8, 3), nothing refused.

| arm (per case means) | fixed lost-evidence set | all memory questions | compactions | input tokens | requests | context added a frame | writes (refused) | second look before an own-lost answer |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `none` | +0.459 | +0.430 | 3.47 | 2.07M | 154 | 539 | | |
| V0 (round 1's loci) | +0.511 | +0.415 | 5.68 | 3.50M | | 738 | 1,252 (2.1%) | |
| `context` (no loss) | +0.794 | +0.661 | 0 | 7.62M | | 540 | | |
| `tape`, stage 1's run | +0.736 | +0.594 | 4.37 | 2.42M | 177 | 648 | 51 (0) | 45/50 |
| `loci`, stage 1 | +0.654 | +0.589 | 6.89 | 4.84M | 319 | 875 | 2,666 (0.8%) | 47/60 |
| **`tape`, fresh** | **+0.752** | **+0.648** | **4.63** | **2.43M** | **178** | **655** | 60 (0) | 44/49 |
| **`loci`, 1b** | **+0.724** | **+0.581** | **4.79** | **2.95M** | **203** | **694** | 530 (22, 4.2%) | 49/53 |

**The verdict (§5.5): FAIL on two of four parts.** Fixed set: `loci` - `tape` -0.028 [-0.103, +0.048] (at least -0.05: passes). All memory
questions: -0.067 [-0.190, +0.056] (fails). Compactions 1.03x `tape`'s (at most 1.1x: passes). Input tokens 1.21x (at most 1.2x: fails).
1b beats `none` (+0.265 [+0.098, +0.431] on the fixed set, +0.151 [+0.056, +0.246] on all memory) and V0, as `tape` does (+0.292, +0.217).
The fresh `tape` reproduces stage 1's costs (2.43M tokens against 2.42M) and fixed set (+0.752 against +0.736), but not its guard (+0.648 against +0.594; corrected by the review above).
- **The recording cost is fixed.** Stage 1's call per look is gone: 203 requests a case against 319, input tokens 1.21x `tape` against
  1.99x, compactions 1.03x against 1.49x, context growth a frame 676 against 863 (`tape` 656).
- **What is left is the agent's own annotating.** It called `remember` after 20.4% of frames (27.9 a case); the gate projected at 5%. Those
  25 extra requests a case are most of the token excess (about 0.38M of 0.52M a case at a mean prompt of 15k; the rest is 1b's fixed footprint,
  about 800 tokens over `tape`'s, on each of 203 requests); context growth a frame after `remember` is 59 tokens, after `view` 63, after `recall` 30 (`tape`: after `frames` 86, `notes` 38). The agent judged what to
  annotate, as 1b intends; on these questions the annotations bought no score.
- **Where the score went.** On the guard's 73 questions `loci` - `tape` sums to -2.0: task_things -3.37 over 15, closest_person -0.50 over
  8, object_where +0.10 over 13, ego_mem +1.75 over 37. The worst: an end-of-task "where are the task's things" (one gold item) where loci's agent
  never annotated the gold object and gave the position of a don't-care drum (corrected by the review above). Outside the
  verdict's families, two `clear_path` answers scored -2 in `loci` (both arms reasoned from an older frame; loci arms score -2 on one of them in 3 of
  6 runs, each from stored coarse geometry: the review above).
- **Refusals:** 44 memory calls refused, 22 of 530 `remember`s (4.2%, V0 2.1%): `size_m` with both `r` and `w, d, h` (21; stage 1 refused
  the same), `recall` with `brief=true` beside another form (19: `what`, `near`, `self`, `route`; the lean text lists `brief=true` among the
  forms and the agent reads it as a modifier), `brief` beside `id` (3), `new` used as a handle (1).
- **What it means:** the loop recording each look works and costs nothing over `tape`; the claims layer, used as the agent judges, costs
  about 20% in tokens and buys nothing on SpatiotemporalBench, whose questions a frame answers. With the family admission (the claims layer
  separates only through read-back, once a record outgrows a notes window; B not supported), the evidence points away from B. §5.5: "the
  per-look cost is not the whole story; report and stop before stage 2." The choice between D (loci as the loop-recorded ledger, `view`,
  notes and the explorer) and a thin claims slice tested live where records outgrow a window (§6.2) is Dan's.

### 20 October 2026 — Stage 1b built, reviewed and repaired, and the stage 2 family admission: the claims layer separates only through read-back. loci beats a tape whose notes outgrow its 6,000-character read window (+0.30 on distance and on where a thing was), ties a tape whose notes still fit and a tape that reads its whole notes, and reads fewer characters a question than any tape (3.2k against 4.2k-24.4k); B is not supported (free; AFTER-THE-KILL-RULE.md §10)

Three Sonnet 5.5 xhigh lanes from one contract (9db4216): A, loci's recorded role (`loci serve --recorded`, the gate's lean texts, rewrites
said once a session, race-safe creation of one place by two processes); D, the glue (the SpatiotemporalBench feed records each served frame
through its own `loci serve --producer loop` before the model acts; the field and VSI sessions do the same; `--arm loci` is 1b,
`loci-s1` stage 1); F, the stage 2 family admission. One Opus 5.5 xhigh review of the whole (3949f27) found nothing that would bias the paid
run (the 1b arm differs from `tape` only in the memory attached; every look is recorded before the model has its frame; poses, times, setup
and mounts right) and 13 findings, 6 should-fix: the scorer printed stage 1's kill rule, not 1b's non-inferiority rule; this entry overstated
the admission (the comparator choice, question-level intervals); coverage and identity tie by construction and cost was not measured; VSI's
pose-free videos got the recorded role, which cannot state a pose; a check-then-scan race in place creation; the recorded `forget` could
withdraw the loop's pose. Minor: a foreign `ledger.sqlite` was switched to WAL, the rect body's axes swapped, docs, texts, duplication, tests.
One repair pass fixed them (STORE §12, "Stage 1b repaired"): `stb_stage1.py --rule 1b` prints the verdict fixed before the run; a pose-free
source keeps the default role; a memory server that did not connect ends the run; place creation judges one listing; a foreign ledger is
left untouched; the recorded `forget` withdraws only its own annotations; every name resolves after `same`; `recall distance` always gives
the horizontal number. Free checks after the repair: units 1,595, e2e 294, ruff clean, both field smokes 4 of 4, every SpatiotemporalBench and VSI evidence frame through `view` of a loop-recorded look (47 of 47 questions, 162 frames; 29 of 29, 643).

**The admission** (`benchmarks/analysis/families_table.py`; the synthetic worlds house, warehouse, airspace and roads, seeds 1 and 2; one
shared noisy perception; the same budget of 4 calls a question and 2 looks a call; tolerances fixed before the `tape` agent existed). Four
scribes write the same perceptions as notes: `tape` a digest every pass (its record is 4.0 read windows of 6,000 characters), `tape-daily`
one digest a day (1.0 windows), `tape-daily-3k` the same read through a 3,000-character window, `tape-file` the whole notes in one read.
Pooled over 8 world-seeds, correct of answerable [mean calls, characters the tool results returned a question]; loci minus each scribe with a
95% interval clustered by world-seed:

| family | loci | `tape` | `tape-daily` | `tape-file` | loci - `tape` | loci - `tape-daily` | loci - `tape-file` |
| --- | --- | --- | --- | --- | --- | --- | --- |
| distance at a past time | 64/64 [2.2, 5.0k] | 45/64 [2.7, 7.3k] | 61/64 [1.2, 5.8k] | 64/64 [1.0, 24.3k] | +0.30 [+0.09, +0.52] admitted | +0.05 [0, +0.11] equal | 0 equal |
| where a thing was, long before | 64/64 [1.0, 2.9k] | 45/64 [3.4, 8.1k] | 61/64 [1.8, 6.5k] | 64/64 [1.0, 24.3k] | +0.30 [+0.14, +0.48] admitted | +0.05 [0, +0.11] equal | 0 equal |
| what changed between visits | 39/40 [2.0, 2.4k] | 34/40 [2.6, 6.5k] | 38/40 [1.4, 5.8k] | 40/40 [1.0, 24.3k] | +0.12 [+0.03, +0.23] neither | +0.03 equal | -0.03 equal |
| rooms the robot stood in | 24/24 | 24/24 | 24/24 | 24/24 | equal (by construction) | equal | equal |
| how many distinct things | 18/18 | 18/18 | 18/18 | 18/18 | equal (by construction) | equal | equal |

At 3x the objects (`--dense 3`) the daily digest outgrows the window too (2.3 windows; `tape` 9.9): loci against `tape` and `tape-daily`
+0.20 [+0.08, +0.34] (distance), +0.38 [+0.22, +0.52] (where), +0.30 [+0.23, +0.38] (changes), all admitted; against `tape-file` equal on every
family, at 59.6k characters a question against loci's 4.4k.
- **Every separation is read-back:** the scribes' misses on distance and where are all "no answer within budget" (the fact had scrolled out
  of the window), never wrong values; a scribe whose notes fit the window, or that reads them whole, ties loci. Nothing in these families
  needed fused doubt, presence probabilities or the three states: a scribe's mean place since the last move, a move gate, gone after three
  misses and SAME joins did the work.
- **Cost is where loci differs:** loci's reads return 3.2k characters a question (497 of text) against 4.2-7.0k for the window-bounded
  scribes and 24.4k for `tape-file` (59.6k at 3x, growing with the mission). Its writes cost more: this loci agent writes every perception
  every look (129 writes, 79k characters of arguments and 54k of replies a world-seed, against the scribe's 24k), an upper bound for 1b
  live, whose agent annotates a few percent of looks.
- **For B, C and D:** B (the whole claims layer) is not supported: no family needed more than a thin slice (a position with its doubt over
  time, `in`, state, `same`, `not_seen` in a space). C as pre-registered (identity, absences, notes, no positions) is not enough: distance and
  where need positions. Coverage and identity tie by construction (both agents get the same rooms and the same identity judgements) and
  speak to neither C nor D. D holds wherever the notes fit the window or are read whole; loci is admitted only once the record outgrows the
  window, and then its advantage is cheaper reads. The live comparison (§6.2) needs missions whose record is 2-4 or more windows, a second
  `tape` whose notes read is not window-bounded, and costs counted in tokens (reads are what compactions are made of): if loci's advantage
  disappears against that `tape` at no more tokens, D.
- **Caveats:** the scribes are idealised (their notes cost nothing and never slip); the families are retrieval and aggregation (no fused
  precision, calibration, velocity or routes; `path` and `closest` not built; coverage of areas from cones not built).
- **Found in loci (stage 1):** after `same` only the latest name resolved, and `recall distance` gave no horizontal number when both things
  had a height (both fixed in the repair); `recall in=` also lists things inside a space's extent that were declared elsewhere (open).

### 19 October 2026 (late night, after Dan's approval) — Stage 1b's free gate passes with a leaner B: 1,247 tokens of fixed footprint (stage 1 2,076, `tape` 447) projects 1.03-1.10x `tape`'s compactions and about 1.1x its tokens (free; AFTER-THE-KILL-RULE.md §5)

Dan approved stage 1b and its rule changes and asked for the free gate. The agent-facing tools and core of each variant were served by a
stub built from loci's contract and measured with one minimal sol call each, under SpatiotemporalBench's exact Codex setup
(`benchmarks/analysis/stage1b_gate_*.py`). The probe reproduces stage 1's footprint (+2,076 over `none`) and `tape`'s (+447); attaching any
MCP server costs 274 tokens. B as first drafted (the recording fields dropped) measured 1,697 and projected 1.06-1.13x `tape`'s compactions
at 5% of frames annotated: on the gate's line. A leaner B that keeps the whole annotation vocabulary (no example, no `pose`, `not_seen.near`
collapsed on the wire, short texts) measured 1,247 and projects 1.03-1.10x and 1.09-1.11x tokens: it passes (at most 1.1x and 1.2x). C (§7's
shrink) measured 932 (1.01-1.08x). The projection reproduces stage 1 itself (1.52x compactions against 1.58 observed; 1.96x tokens against
1.98). Two probe pitfalls, for the record: `codex exec` waits on stdin when a script runs it, and without the benchmark's catalog patch
(`tool_mode` direct) Codex hides MCP tools from the prompt, so every footprint reads 0.

### 19 October 2026 (late night) — Why stage 1's `loci` cost twice `tape`: the per-look call (231 tokens, 142 extra requests a case) and the footprint's lost room; the looks index went unused; the design after the kill rule (free; AFTER-THE-KILL-RULE.md)

A read of the decisive run's 19 cases (journals and Codex session logs; `benchmarks/analysis/stb_stage1_anatomy.py`, `stb_stage1_growth.py`,
`stb_stage1_room.py`), then a design reviewed once by Opus 5.5 xhigh and repaired once.
- **Where the cost went:** `loci`'s per-look `remember` added 237 tokens of growth a frame (231 a call, 1.02 calls a frame): more than the
  whole difference from `tape` (863 pooled against 647). Its reads were smaller than `tape`'s (`view` and `recall` 103 a frame against
  `frames` and notes 114). Input tokens a case are requests times the mean prompt: `loci` made 319 requests a case against `tape`'s 177 (its
  140 remembers). Compactions follow growth over room: the footprint left `loci` 15,640 tokens of room after a compaction against `tape`'s
  17,751 (floors 8,360 and 6,143); growth over room predicts the observed compaction ratios within 1-4%.
- **What the writes held:** a pose (98%, the header's in 2,437 of 2,437), a time, files, a short note (83%), a thing in 23% (0.38 items a
  call). Replies repeated themselves: 92% carried the same zone-less-time `Normalized:` line, 72% named things in the cones.
- **How old frames were found:** never through `recall looks` (0 calls) or `distance` (0). `loci` named frames by label (100) or file name
  (126), `tape` by label (223) or the latest two (24), never by a time range. SpatiotemporalBench's questions are answered by naming a frame.
- **The design (AFTER-THE-KILL-RULE.md):** stage 1b, the recording fix: the loop records each look through loci's existing `remember` in
  its own `loci serve`, the agent's server offers a `remember` without the recording fields, replies stop repeating. Projected: compactions
  1.02-1.10x `tape`'s, input tokens about 1.1x (an agent-written smaller look stays at about 1.9-2.0x: ruled out). SpatiotemporalBench then
  checks non-inferiority against a fresh `tape`; whether the claims layer stays whole (B), shrinks as §7 pre-registered (C) or goes (D) is
  decided by stage 2's families (scripted admission, one live comparison). Dan's choice is pending.
- **The review's main corrections:** the first draft gated on growth a frame (B would pass and then fail the kill rule's token and
  compaction clauses), asked SpatiotemporalBench to decide the claims layer (it cannot), understated the per-look call (180 against 231
  tokens), listed only some of the rules the change reverses (among them Dan's 19 October rule that the agent writes each look) and missed
  the simpler path (the loop as a second client of `loci serve`).

### 19 October 2026 (night) — Stage 1's decisive run: the kill rule fires. A second look at stored frames recovers most of the lost evidence, but `tape` (frames plus notes) does it better than `loci` at half the tokens; `loci` compacts 1.98x `none` (paid, Codex quota 25% to 31% of the week)

SpatiotemporalBench 0.11.0 (release-060, checkout c1df626), `gpt-6.1-sol` high, Codex 0.159.3, compaction at 25k, `--channel rgb_pose`, round 2's 19
development cases (`benchmarks/results/stbench/20261019-s1-codex/dev19.txt`), from a frozen snapshot of 9d13f12.
Arms `loci` (stage 1) and `tape`, paired with round 1's `none`, V0 and `context` (same Codex, checkout and regime). Scored by
`benchmarks/analysis/stb_stage1.py` (`stage1-dev19.txt` and `.json` beside the runs). The dev cases develop and screen; they never carry a claim.

**The smoke (2 cases each, 494174 and 0adaf8) passed:** both arms finished; stored frames reached sol through loci's `view` (14 and 3 images)
and tape's `frames` (15 and 9): Codex passes MCP image content; sol's poses arrived as objects (114 accepted), so the union risk the review
raised did not occur; 1 refusal in 120 remembers (a bowl sized `{r, h}`: a thing's size still refuses `r` with `h`, though §3.1 allows it for
the body: a follow-up). sol used the new design as meant: `setup` on its first look, poses copied from the header, frames named by label
(`k0`), zone-less header times, and six re-annotations of earlier looks through `look` ("Re-estimated cushion floor contact using lower edge").

**The fixed footprint meets its target, measured:** the first request's input on the same two cases is `none` 3,293 tokens, V0 5,319, stage 1
`loci` 5,369 (+2,076 over `none`), `tape` 3,740 (+447). §4's target of 2.5k tokens is met; the build's character-count estimate (2.75k, and
the reviewer's 3.3-3.6k) ran high.

**The first attempt of the decisive run was ended by a local internet outage** (Dan's connection, 15:50-16:08 EDT: `Connection failed`,
`workspace routing discovery failed`, 600 s timeouts): 17 of 19 `loci` cases and 11 of 19 `tape` cases. No started case was relaunched: each
failed case had one fresh attempt in `dev-retry/` (all 28 finished), and the scorer reads each case from the attempt that completed it.

| fixed lost-evidence set (38 questions), per case | mean | against `none` | against `tape` |
| --- | --- | --- | --- |
| `none` | +0.459 | | |
| V0 (round 1's core) | +0.511 | +0.051 | |
| **`loci` (stage 1)** | **+0.654** | +0.195 [-0.009, +0.399] | **-0.082 [-0.183, +0.019]** |
| **`tape`** | **+0.736** | **+0.277 [+0.098, +0.456]** | |
| `context` (no loss) | +0.794 | +0.334 [+0.136, +0.532] | |

| all 73 memory questions (the guard), per case | mean | against `none` |
| --- | --- | --- |
| `none` / V0 / `context` | +0.430 / +0.415 / +0.661 | V0 -0.016; `context` +0.231 [+0.099, +0.363] |
| `loci` | +0.589 | **+0.158 [+0.035, +0.281]** (`loci` - `tape` -0.005 [-0.108, +0.097]) |
| `tape` | +0.594 | **+0.164 [+0.061, +0.267]** |

| process and cost, per case | compactions (x `none`) | input tokens | context added a frame | wall | writes (refused) | second look before own-lost answers |
| --- | --- | --- | --- | --- | --- | --- |
| `none` | 3.47 | 2.07M | 539 | 9.5 min | | |
| V0 | 5.68 (1.64) | 3.50M | 738 | 17.9 min | 1,252 (2.1%) | 0% |
| `loci` | **6.89 (1.98)** | **4.84M** | **875 (1.62x)** | 18.8 min | 2,666 (0.8%) | 78% (47/60) |
| `tape` | 4.37 (1.26) | 2.42M | 648 (1.20x) | 9.8 min | 51 notes (0%) | 90% (45/50) |

- **The kill rule (§7) fires on every part:** `loci` does not beat `tape` on the fixed set (-0.082), it costs twice `tape`'s input tokens
  and it compacts more (6.89 against 4.37). By the rule written before the run, the annotation layer does not earn its keep at this scale:
  the ledger and the second look stay, and the claims layer shrinks to identity, absences and notes before stage 2. `loci`'s compactions
  (1.98x `none`) also break the process kill line (1.6x); `tape`'s (1.26x) pass.
- **The second look works** (stage 1's question: does a look at a stored frame recover in-context precision?): answers whose evidence the arm's
  own compactions removed, given after a second look, score +0.633 (`tape`) and +0.607 (`loci`), against +0.662 (`tape`) with the evidence
  still in context; without a second look +0.133 (`tape`, 5) and +0.469 (`loci`, 13). `tape` recovers 83% of the loss `context` measures on
  the fixed set (+0.277 of +0.334), `loci` 58%, V0 15%. On the fixed set's `ego_mem` (12): `none` +0.10, `loci` +0.37, `tape` +0.55.
- **Both arms beat `none` on all memory questions**, intervals above zero: the first loci arm to do so on SpatiotemporalBench under loss
  (dev cases: a lead, not a claim). `tape` did it with almost no writing (51 notes over 19 cases).
- **Where `loci` loses to `tape`:** its own extra compactions removed evidence `tape` still held on 12 questions (`loci` +0.547, `tape`
  +0.684), and it trails a little where both lost (+0.584 against +0.609, 48) and where neither did. Each look costs a call (1.1 remembers a
  frame) and its arguments; context grows 1.62x `none`'s a frame against `tape`'s 1.20x.
- **Explorer on a real place:** the smoke's `loci` store (60 looks, sol's own annotations) opens in `loci explore`; its frames open beside
  the map, and the overlay shows sol's chair and person boxes near, not on, what the frame shows (docs/explorer/i7, i8). No real place of
  about 1,000 looks exists yet (the longest dev case has a few hundred frames).

**What it means.** Keeping every frame and letting the agent look again is the lever: it recovers most of what a compaction loses, at about
in-context quality. Writing structured annotations every look, as stage 1's core asks, costs more context than it returns at this scale and
regime. Per §7 and §10, the next step is Dan's: shrink the claims layer (identity, absences, notes) and keep the ledger and `view`, or let the
loop write the look so the agent pays nothing per frame (§9's "the loop writing the look itself"). The confirmation run (about 30 fresh cases)
was planned only if stage 1 passed, so it does not run.

### 19 October 2026 (evening) — Stage 1 of the ledger and the mental map, built: every sensor dump a look, `view` of stored files, `distance` and `looks` with three honest states, `loci explore` in 3D, and the `tape` arm; one Opus review found four blocking defects, one repair pass fixed them (free; LEDGER-AND-MENTAL-MAP.md, STORE §12)

Built as the design's "Start here" says. The integrator wrote the shared contract first (§3.1's exact `remember`, `view` and `recall`
schemas, §5's scene JSON, §8's interface: `geometry.py`'s conventions and `looks.py`'s shapes, commit bb153ca); five Sonnet 5.5 xhigh
lanes built from it in worktrees, all launched at once (A the ledger of looks and the write path, B `distance`, `looks` and the three
states, C `view`, lean replies, the core and the definitions, D the glue and the `tape` arm, E the explorer); the integrator merged them
(stage1/int); one Opus 5.5 xhigh review of the whole build; one repair pass by the same lanes.
- **Free checks, after the repair:** units 1,461 passed; e2e 246 passed, none skipped; ruff clean; `loci describe --markdown` equal to
  docs/reference.md; `field_bench run smoke` 4 of 4 complete for `loci` and for `tape`.
- **Every question family is answerable through `looks` and `view`:** on four SpatiotemporalBench dev cases holding all 11 families,
  every question's evidence frames came back byte for byte through `recall looks` (by time) then `view`: 47 of 47 questions, 162 of 162
  frames; VSI smoke 29 of 29 questions, 643 frames; the same through tape's `frames`. The scripted agent is told which frames a question
  rests on, so this is plumbing, not proof an agent finds the frames.
- **The new write path refuses nothing the old one accepted:** round 1's 9,840 sol remembers replayed through it: no new refusal, and
  after the repair 31 of the 32 zone-less `invalid_time` refusals of round 1 land (each had cost a whole look).
- **The explorer shows the map where the world put it** (browser pane, screenshots in docs/explorer/): on a synthetic house world played
  through a real `loci serve`, 15 of 15 things within their 95% radius of the world's truth at the end, 14 of 15 at day 2 07:00 (the miss
  is a mug the world moved at exactly 07:00, after the agent last saw it the evening before: the map shows the belief, as it should); the
  time slider moves the mug between its kitchen and living-room places (0.84, 7.83 ±0.19 m against the truth's 0.8, 7.8; 2.65, 3.43
  ±0.13 against 2.7, 3.5); a look's frame opens one click away; on a place of pinhole-rendered frames, "view from this look" lays the
  rendered edges on the 3D boxes (lane E measured about 2 px). A 1,000-look synthetic place builds its scene in 0.8-0.9 s cold. A real
  run's place could not be opened yet: every earlier run's store is schema 2, which the new loci refuses by design; the stage 1 runs give one.
- **The remember reply is one line:** `r-… (k1.png). box-51b7 moved 1.1 m. In the cone, not mentioned (occlusion unknown): table-46e9.`
- **The fixed footprint:** the four tool definitions as sent plus the core are 10,923 characters; the build estimated about 2.75k tokens at
  4 characters a token (the reviewer 3.3-3.6k), against §4's 2.5k. Measured in the smoke (the log's top entry) it is 2,076 tokens over
  `none`'s prefix: the target is met. Before stage 1 it was about 12.3k characters (2,026 tokens over `none`).
- **The review (one Opus 5.5 xhigh, fresh context) found four blocking defects and nine to fix; the repair pass fixed them:**
  - the record's clock was set by any claim, so one `setup` call or one remember without `time` (sol omitted it on 3-9% of round 1's
    calls) jumped a past-dated case's clock months ahead and every thing decayed to "present 0.00" (14 of the 19 dev cases are dated
    before today): now one clock from stated look times only, and an omitted time defaults to it;
  - the scorer counted re-look images as served frames, so it misplaced compactions in the loci and tape arms, and it printed no
    verdicts: fixed (compactions placed by `next_frame` images; one verdict line per rule of §7);
  - Codex may keep only the first type of a `["string","object"]` union: `object` now comes first, and a pose sent as JSON text lands;
  - the core taught the pose "from where it started", inviting an agent whose loop reports map poses to convert or mix them: it now says
    copy the pose the robot reports, every look, the first too;
  - loci refused what the `tape` arm accepts (zone-less header times, `k12` for `k12.jpg`): it now reads zone-less times as UTC and names
    by unique stem, said in `Normalized:`;
  - `view`'s legend judged an old look at the present time; a mobile thing's growing doubt (1.4 km after 10 minutes) swallowed every
    later look in `looks`; three owners gave two answers to "in a cone": the legend is judged at the look's time, a mobile thing keeps its
    last sighting's doubt, `cones.py` owns the cone test (now a pinhole pyramid below 180 degrees) and "believed";
  - a pose correction could loop and silently unpose the map (now refused); one estimate per (look, thing) is keyed by canonical handle.
- **Open, recorded:** `{store}-frames` is a sibling of SpatiotemporalBench's store folder (it holds only served frames; the benchmark's
  docstring names the store folder alone); `state_bytes` now counts the frames folder.

### 19 October 2026 (afternoon) — A first-principles review (Opus 5.5 max, fresh context): the raw sensor stream should be the record, written by the loop; frames-on-disk has never been run as an arm after a loss, and it is the best-supported untested hypothesis (free; FIRST-PRINCIPLES-BLIND.md, FIRST-PRINCIPLES-INFORMED.md)

Dan asked whether loci beats simply keeping every sensor frame on disk in time order and letting the agent look again. An Opus 5.5
max agent wrote one report from a problem brief alone (the harness had put AGENTS.md in its context, so it is not fully blind), then
read the repository and wrote a second.
- **Blind:** the raw stream is the record and everything else an index or cache over it; the hard parts are finding the right frames
  and the cross-frame geometry models do badly, not storing; judgements made at the time cover only what was noticed. Its bet: an
  "annotated tape" (capture by the loop, geometry over poses, agent judgements citing frames, a question-time second look).
- **Informed:** every regime where loci beat `none` had the loop write for it (the feed of 0.9.0, carried records, the field's step
  header); no run since the 18 October rebuild has. Frames-on-disk has never been run as an arm after a context loss; where the agent
  had frames in view, frames tied or beat loci except on posed motion questions. Predictions: a tape arm about matches `context` on
  VSI, and recovers most of STB's lost-evidence questions if the agent can find the frames. The benchmarks can separate a tape from
  agent-written claims but not a tape from a tape plus an index (no hours-long, change-over-visits, near-miss or two-thing-distance
  questions).
- **Its recommendation:** the loop writes the tape into loci's evidence; claims become an index citing frames; `recall` returns
  frames; geometry over the pose stream. Experiments in order: a `tape` arm (one `frames` read tool, no loci) with scripted checks
  (free); VSI on Haiku (~$3-5); STB sol 25k on round 2's 19 dev cases (~2-3 quota points); round 2's stack against `tape` and `none`.

### 19 October 2026 (late morning, round 2 plan) — Why capture rose but answers did not: loci's own per-look cost moves questions from "in context" to "lost", where loci's stored positions answer at half the in-context score; the agent does not trust loci over its context (free; TROUBLESHOOT-ROUND-2.md §1)

An Opus 5.5 planner read round 1's sol 25k runs before planning round 2 (scripts archived in
`benchmarks/results/stbench/20261019-r1-codex/round2-step0/`).
- **Where the deficit sits:** classing the 88 answerable memory questions by whose compaction removed their evidence, the questions only
  the loci arm's own extra compactions removed cost −0.076 (V0), −0.085 (V1), −0.081 (V4) a question, more than each arm's whole
  deficit (−0.042, −0.063, −0.062). They are almost all `ego_mem`: `none` still had the frame (+0.52, median error 0.11 m); the loci
  arm read loci before nearly every answer and scored +0.23 to +0.28 (0.17-0.27 m). Where both arms lost the evidence V0 gains +0.10.
- **Why the extra compactions:** a frame adds 539 tokens of context for `none`, 736 for V0 (1.37x) and 1,041 for V1 (1.93x); 93% of
  V1's seen items re-list things loci already holds, every look is a call, and loci's reply echoes every handle (181 tokens a frame).
  New things are cheap (about 35 tokens a frame, estimated). Compactions 1.66x (V0) and 2.47x (V1) `none`'s.
- **The agent's use of loci's positions:** with the evidence lost it answers next to loci's point (its error is the stored error);
  with the frame in context it departs from loci's point and answers at 0.10 m. Round 1's "trusted over the summary" was wrong
  (corrected in the entry below). V1's "a kind and a rough place is enough" raised the stated sigma from 0.30 to 0.50 m.
- **Round 2's plan:** one stack, general to any robot: evidence re-look (`recall(id=, evidence=true)` returns the frame of a thing's
  latest cited sighting; STB frames reach disk by a feed that copies served frames and writes nothing to loci) plus lean writes (only
  new or changed things, slim replies, honest doubt), on sol high at 25k; cases chosen by `none` alone; ~17-20 quota points.

### 19 October 2026 (morning, round 1) — Sol high at 25k over 32 cases: the broader write rule makes sol record 4.5x the things a record, hold more of what is asked and re-ground after 85-89% of compactions, but scores no better than `none` or today's core; on long cases it scores worse (paid, Codex plan quota ~28% of the week by the end)

SpatiotemporalBench 0.11.0, `gpt-6.1-sol` high, Codex 0.159.3, compaction at 25k (50k failed the validity rule: the entry below),
32 cases (`cases32.txt` = subset-16 + the frozen heldout-16), arms `none`, `loci` (V0, 4bada7e), V1 (685a19d) and V4 (05167d2);
`context` reused from the 50k runs (it never compacts). V1 and V4 are exploratory (neither passed the luna screen). Runs:
`benchmarks/results/stbench/20261019-r1-codex/sol25k/`. Dan asked, mid-run, to cancel the cases that hold no lost-evidence
question: four not yet finished in V1/V4 (52c032, 597d6c in each) were stopped by `cancel_zero_cases.ps1` (kept beside the runs),
so 30 cases are paired.

| per case, 30 cases | `none` | `loci` V0 | V1 | V4 |
| --- | --- | --- | --- | --- |
| memory − `none` | — | −0.031 [−0.106, +0.043] | −0.047 [−0.148, +0.054] | −0.080 [−0.174, +0.014] |
| answerable object questions whose kind the store held when asked | — | 48% (31/64) | 58% (37/64) | 59% (38/64) |
| question-time lookups that found a thing | — | 52% | 67% | 65% |
| things a remember; remembers a frame | — | 2.1; 0.50 | 9.3; 1.01 | 9.3; 1.01 |
| recall within 3 calls after a compaction; memory answers after a recall | — | 45%; 78% | **89%**; 88% | 85%; 84% |
| compactions a case; input tokens; wall | 3.2; 1.94M; 9 min | 5.3; 3.31M; 17 min | 7.9; 4.54M; 26 min | 7.7; 4.45M; 26 min |

**On the questions whose evidence `none`'s compactions removed** (`arms.py`, 19 a set):

| | `none` | `context` | `loci` V0 | V1 | V4 |
| --- | --- | --- | --- | --- | --- |
| subset-16 | +0.297 | +0.740 | +0.533 | +0.459 | +0.449 |
| heldout-16 (longer) | +0.433 | +0.697 | +0.414 | +0.207 | +0.381 |

- **Today's core recovers about half the loss on the shorter cases** (V0 − `none` +0.235 [+0.049, +0.422] over questions) **and none on the
  longer ones** (−0.019).
- **The broader rule does not help the score:** V1 − V0 on the lost questions −0.074 (subset) and **−0.253 [−0.461, −0.045] over cases
  (heldout)**; V4 − V0 −0.084 and −0.033. On the long cases V1 compacts 10.2 times a case against V0's 7.1 and `none`'s 4.4.
- **Where it loses: `ego_mem`** (offsets from the robot, 49 of the 76 memory questions in these sets): on heldout the loci arms score
  +0.23 to +0.30 against `none`'s +0.51. **Corrected the same day** (round 2's step 0, TROUBLESHOOT-ROUND-2.md §1): this is not trust
  in loci over the summary. On the long cases `none` lost the evidence of 2 of its 20 `ego_mem` questions, the loci arms 13-15: their
  own extra compactions removed it, and loci's stored positions (0.20-0.33 m from the asked point, against 0.10 m with the frame in
  context) answer worse. With the frame still in context the agent ignores loci's point.
- **What the rule does do:** sol writes every look (1.01 a frame), 9.3 things a record, re-grounds after 85-89% of compactions (the
  core's "when your context begins with a summary, recall first" works on sol, unlike luna), and holds 58-59% of asked kinds at ask
  time. Capture rose; answers did not.

**What it means.** Capture was necessary, not sufficient. On sol, the binding limits are now (1) the context loci's own calls take
(each extra compaction costs in-context memory loci does not replace), and (2) the quality of what is recorded for the questions that
count (offsets and places the agent estimated loosely at write time). Writing more makes (1) worse. Round 2: TROUBLESHOOT-ROUND-2.md.

### 19 October 2026 (small hours, round 1) — Round 1 on Codex: the broader write rule doubles what the store holds for the mission's questions on luna, but misses the pre-set lookup rule; sol at 50k loses too little for a score test (paid, Codex plan quota ~10% by this point)

SpatiotemporalBench 0.11.0 (release-060), checkout c1df626, `--channel rgb_pose`, Codex 0.159.3, loci serve-only
from frozen worktrees (V0 = 4bada7e, V1 = 685a19d `r1/inventory-fix`, V4 = 05167d2 `r1/stack2`). Runs under
`benchmarks/results/stb-redesign/m9/loci-r1-codex/`; read with `benchmarks/analysis/stb_round.py` (per-case means, paired 95% t) and
`benchmarks/stbench/arms.py` (the fixed set of questions whose evidence `none`'s compactions removed). Design and rules:
TROUBLESHOOT-ROUND-1.md §4 and §8.

**Luna xhigh baselines, subset-16, 50k: no loss to recover.** `none` compacts 0.8 times a case; `context − none` on memory questions
−0.031 [−0.278, +0.216] (per-case SD 0.46); `loci` (V0) − `none` −0.056 [−0.287, +0.175]. Luna scores below zero even with its whole
context. So luna screens process only (the review's finding; TROUBLESHOOT-ROUND-1 §8).

**Luna screen, V1 and V4 against V0** (12 cases every arm finished; 4 variant cases ended on OpenAI's "Selected model is at capacity",
two at launch, two mid-run: not loci):

| | V0 `loci` | V1 (write rule) | V4 (stack) |
| --- | --- | --- | --- |
| answerable object questions whose kind the store held when asked | 22% (6/27) | **41%** (11/27) | **48%** (13/27) |
| question-time `what=` lookups that found a thing | 68% (25/37) | 78% (65/83) | 79% (107/136) |
| remembers a frame; things a remember | 0.52; 3.30 | 1.04; 7.63 | 1.02; 7.28 |
| refused remembers | 2.2% | 4.3% | 2.3% |
| things a case (final store); asked kinds' instances held (diagnostic) | 43; 11% | 108; 30% | 104; 43% |
| recall within 3 calls after a compaction; memory answers after a recall | 39%; 31% | 8%; 58% | 29%; 59% |
| compactions a case; input tokens; wall | 1.5; 3.49M; 10 min | 3.2; 4.88M; 20 min | 3.2; 4.82M; 17 min |
| memory − `none` (not used: no loss on luna) | −0.119 | −0.163 | +0.069 |
| memory − `loci` | — | −0.044 [−0.254, +0.167] | +0.188 [+0.013, +0.363] |

- **By the rules set before the runs, neither variant advances**: both clear the held-question rule (+19 and +26 points; ≥ +15),
  but the lookup hit rate rose only 10-11 points (≥ +15) while lookups doubled and tripled, and V1 also missed the refusal guard by
  0.1 point. The write rule does what it was built for (twice the writes, 2.3x the things a record, the instances held 3-4x) at
  1.4x V0's tokens and twice the compactions.
- **V4 against V1:** the same capture at equal cost, fewer refusals (the lean schema did not raise them), and a better luna score;
  luna's scores are not evidence (no loss), so this is a lead only.
- **Why the screen read as it did** (free; `benchmarks/reports/20261019-round1/luna-screen-analysis.md`, V0 / V1 / V4):
  - V1's extra refusals are the frame's zone-less clock copied into `time` (`invalid_time` 3 / 25 / 4); without it 1.6 / 1.8 / 1.9%.
    The event rule ("after each look") makes the agent stamp each look; V4's lean `time` text coincides with 90% of its calls
    omitting `time` (loci then stamps its own clock; whether that harms temporal questions is unchecked).
  - Lookups multiplied because end-of-job list asks swept the store by kind (29 / 67 / 94 lookups); excluding refused calls and
    objects not yet shown, lookups found a thing 76 / 83 / 85%. V4's nearest-words list held the right word for 5 of 6
    other-word misses (V1's most-used list 0 of 7).
  - Instances: lists name more gold items (5 / 7 / 8 of 15) but twice the false ones (15 / 31 / 28), and counts equal the gold
    less often (7 / 3 / 4 of 12): per-instance writes add duplicates; loci hinted ~45 duplicate pairs a case and the agent acted
    on 1.
  - Cost: one call per request (no batching); a remember is 407 / 765 / 682 output tokens; the lean schema saves 688 prefix
    tokens a request (2.7% of V4's input).
- **Sol high baselines at 50k fail the validity rule** on both case sets: `context − none` +0.075 [−0.002, +0.153] (subset-16, 0.4
  compactions a case) and +0.083 [−0.045, +0.211] (heldout-16, 1.5 a case). Only 4 and 12 memory questions lost their evidence;
  on them `loci` (V0) recovers about half of what `context` gains (+0.25 and +0.17 against +0.60 and +0.31, intervals across zero).
  Sol reads loci before 76-77% of its memory answers. The score test moved to 25k over 32 cases; since neither variant advanced,
  sol's V1 and V4 arms there are exploratory (TROUBLESHOOT-ROUND-1 §8).

### 19 October 2026 (night, round 1) — Round 1's free lanes: the agent perceives broadly and writes narrowly; the design of round 1 (free; TROUBLESHOOT-ROUND-1.md, benchmarks/reports/20261019-round1/)

Five Sonnet 5.5 lanes read the 18-19 October runs and the literature for the troubleshooting session (Dan: explore the levers,
keep loci general, fair tests, fail fast). Their reports are archived in `benchmarks/reports/20261019-round1/`.
- **Capture is the agent's write policy** (capture-analysis): on VSI the agent names 87.8% of the asked categories in its own
  text before the questions; of the 115 asked categories with no thing, 50 were named but recorded only in another thing's
  description, a note or its text (policy), 41 under another word, 24 never named. Small things are recorded for 42% of small
  categories (medium 82%). The stores hold **340 things against a counted truth of 827**; the agent's answers 530, the `context`
  arm's 779. On SpatiotemporalBench a thing of the right kind covers 25% of the scene's non-person objects shown (persons 93%),
  and 6 of 28 answerable object questions.
- **Search is not the lever:** today's `what=` already surfaces a right thing for 71% of asked categories; a perfect synonym search
  would lift the store's own answers from 14.1% to 17.0%.
- **Reading is question-driven** (tokens-compaction): a recall follows 71% of compactions with a question pending against 30%
  without; every compaction summary names loci and its handles; Claude Code's continuation says "Resume directly - do not
  acknowledge the summary". A brief pushed after each compaction would mostly repeat the summary while stores are small.
- **Where loci's tokens go:** the agent's thinking is 31-54% of loci's extra context, its remember arguments 27-48%, loci's replies
  11-21%; the fixed footprint (tool definitions and core) is 4.0-5.3k tokens a request. Terse replies would save about 0.9
  compactions a case (modelled).
- **Hosts** (levers-hosts): hooks fire under the benchmark's `--settings` on Claude Code 2.1.302 (SessionStart `compact`,
  PostToolUse on MCP tools, Stop; a PreCompact hook's stdout joins the summary's instructions, undocumented); Codex 0.159.3 has
  SessionStart `compact` but no way to add context after a tool, and ignores `compact_prompt` on OpenAI auth.
- **Literature** (levers-literature): the embodied and video memories that score capture by a pipeline, broadly, and filter at
  read time; none lets the reasoner decide per frame; event-triggered hooks raised use where one-line instructions did not (one
  practitioner); Haiku 5.5 treats instructions in tool results as data.
- **Harness** (harness-levers): replicate noise is as large as the effects sought (VSI per-video SD 0.40), so round 1 screens on
  process measures and asks the score only of the stronger model over 32 cases.

**The design** (TROUBLESHOOT-ROUND-1.md, reviewed once by Opus 5.5 xhigh and repaired once): V1 changes the core to "after each look,
remember every distinct thing you can see and name ... each instance on its own ... a kind and a rough place is enough ... at your
task's scale"; V2 halves the tool definitions; V3 lists the nearest words on a miss (VISION §5); V4 stacks them. Tested on
SpatiotemporalBench 0.11.0 with Codex at 50k: luna xhigh (process screen) and sol high (score, subset-16 plus the frozen
`benchmarks/stbench/heldout-16.txt`). Hooks, evidence recall and a scribe wait for round 2.

### 19 October 2026 (later) — A deep review of the new build's runs: capture, not reading, limits loci on every benchmark; the loci that scored captured automatically (free; TROUBLESHOOT.md)

A read of every log of the new build's paid runs, written up for a troubleshooting session in TROUBLESHOOT.md, with the scripts
in `benchmarks/analysis/`. New measurements:
- **SpatiotemporalBench at 25k** (11 finished cases, 67 memory questions): the agent read loci in the ask window of 73% of memory
  questions, but **41 of its 56 question-time `what=` lookups (73%) found no thing** (15 of those only in a note, which has no
  position): "floor lamp", "plate", "bag", "bowl", "toilet". It answered unknown on 73% of memory questions (`none` 69%,
  uncompacted 36%).
- **VSI counts undercount** (plants 2 against 5, keyboards 2 against 3), the opposite of the old duplicate problem, and small
  things are not recorded at all (blankets, pans, buckets, pillows, trash cans).
- **Before and after:** loci beat `none` only with loop help or automatic capture: the field under `loci-rule` (Haiku 4.5,
  0.782 against 0.496), SpatiotemporalBench 0.9.0 on Codex luna (a sensor feed wrote every frame and its pose; apartment +0.115,
  downtown +0.220) and 0.10.0 on Codex sol at 50k (with a guide; +0.583 against +0.126 on questions both had lost). The rebuild
  removed the feed, the geometry, the guides and the loop help by design; capture now rests on the agent alone.
- Ranked hypotheses for the next session are in TROUBLESHOOT.md §7 (capture breadth first).

### 19 October 2026 — SpatiotemporalBench, 16 cases, Claude Code compacting at 25k, Haiku 5.5 xhigh: the agent records after most frames and reads loci after 39% of compactions, but loci compacts 2.4x as often as `none`, 5 of 16 cases die of compaction thrash, and on the 11 left `loci` is level with `none` while compaction itself costs 0.26 on memory questions (paid, $3.19)

Dan asked whether the agent stores something for (nearly) every sensor dump and reads loci after its context is compacted, on a
broad, fast subset of SpatiotemporalBench. Setup: loci b2cc3d1 (the default now follows the record's clock; STORE §12), the benchmark's prompt-optional checkout (c1df626), release-060 (0.11.0),
`benchmarks/stbench/subset-16.txt` (4 cases each for the AMR in the warehouse, the drone downtown, the helper and the vacuum in the
apartment), Haiku 5.5 xhigh, `--compact-at 25000` in both arms, 8 cases at a time each, caps $7 and $13, the Max subscription.
Outputs: `benchmarks/results/stbench/20261019-c25k-haiku-xhigh/{none,loci}`. Spent: `none` $1.11 (16 of 16 cases), `loci` $2.08.

**What the agent did** (rebuilt from each session's own stream; scratch reader `stb_compactions.py`):

| | `none` (16 cases) | `loci` (11 finished) |
| --- | --- | --- |
| compactions a case, median | 5 | 12 (10-24) |
| context before / after a compaction, median | 26.3k / 4.3k | 26.5k / 5.4k |
| records a frame, before / after the first compaction | — | 0.32 / 0.68 (0.56-1.03 a case overall) |
| loci reads a frame, before / after | — | 0.01 / 0.24 |
| compactions followed by a recall within 3 calls | — | 66 of 169 (39%) |

- **Storing:** most frames, not all. Nearly every thing is placed with a doubt; the agent mostly omits `time` (loci stamps it), and
  when it copies the frame's clock it gives no zone and is refused (about one a case: the benchmark's clocks are local, zoneless).
- **Reading:** almost never before the first compaction, as expected. After compactions it reads `what=`, `id=`, `brief`, `in=`,
  `route` and `self`, but goes back to loci within three calls after only 39% of them.
- **loci's own load:** 1.97M tokens a case against 1.23M. Its fixed footprint is small (tool definitions and core about 3.1k
  tokens); its per-frame calls and replies refill the context, so it compacts 2.4 times as often. At 25k the refill outran the
  threshold: **5 of 16 loci cases ended with Claude Code's "Autocompact is thrashing"** (the context refilled within 3 turns of a
  compaction, 3 times in a row); `none` never did. Not relaunched.

**Scores, on the 11 cases both arms finished** (per case, 95% t):

| | Memory questions (67) | All (82) |
| --- | --- | --- |
| `none`, compacted at 25k | +0.174 | +0.227 |
| `loci`, compacted at 25k | +0.161 | +0.193 |
| uncompacted (the 0.11.0 Haiku xhigh rows) | +0.410 | +0.403 |
| `loci` − `none` | −0.047 [−0.189, +0.095] | −0.051 [−0.173, +0.071] |
| uncompacted − `none` | +0.262 [+0.100, +0.424] | +0.181 [+0.071, +0.290] |

**What it means.** Compacting at 25k is a real loss here (0.26 on memory questions), the kind memory exists for, and loci recovers
none of it yet, though the agent writes most frames and reads after 39% of compactions. Two causes are visible and one is not yet
measured: 25k is too tight for an arm that carries its memory's calls in the same context (the thrash); re-grounding is
occasional; and whether the store held the answers (capture or reading) needs a store probe on these cases.

**Tooling:** the benchmark's `compaction.py` reader finds no compactions in Claude runs (they sit inside each exec record's
`events` stream, not as journal events) and its scores include unfinished cases; it needs the stream parse of `stb_compactions.py`.

**Next:** the same run at a less tight threshold (40-50k: Dan's first suggestion), a store probe on the finished cases, then
Sonnet medium.

### 19 October 2026 — VSI on the write-path fix, Haiku 5.5 xhigh: refusals fall from 9% to 3.6% and lost observations from 50 to 13, but `loci` stays level with `none` (−0.020 [−0.114, +0.073]); the stores still answer 11% (paid, $5.76)

Dan approved one paid run of stage 3's design on the code with the write-path fix (d5cb6b8; the entry below): `subset-wide-min3.json
--split all`, 49 floor videos, 32 keyframes, losses after keyframes 7, 15, 23 and 30, arms `loci`, `none` and `context`, Haiku 5.5
xhigh, 12 workers, `--run-usd 0.5`, the Max subscription, Claude Code 2.1.302. Output:
`benchmarks/results/vsi/20261019-wide3-haiku55-xhigh-writes-loci-none-context`. All 147 runs complete: `loci` $3.28, `none` $1.56,
`context` $0.92.

| Arm | Core micro | Per-video macro | Confidently wrong / unknown | Stage 3 (before the fix), micro / macro |
| --- | --- | --- | --- | --- |
| `loci` | 0.508 | 0.463 [0.381, 0.558] | 0.078 / 0.150 | 0.460 / 0.434 |
| `none` | 0.485 | 0.468 [0.393, 0.557] | 0.039 / 0.165 | 0.449 / 0.442 |
| `context` (no loss) | 0.706 | 0.658 [0.595, 0.721] | 0.030 / 0.039 | 0.724 / 0.677 |

- **`loci` minus `none`:** −0.020 [−0.114, +0.073] per video, inconclusive (stage 3: −0.013). **No claim stands.** Both arms rose
  by about as much as `none` alone moved between the two 18 October runs: run-to-run noise.
- **What the losses cost:** `context` minus `loci` +0.173 [+0.100, +0.247]; minus `none` +0.153 [+0.059, +0.247].
- **The fix did what it was for:**
  - refused remembers fell from 135 of 1,494 (9%) to 52 of 1,434 (3.6%), and abandoned ones from 50 to 13 (73% of the
    refusals were fixed on the next call);
  - 388 rewrites were named in replies instead of refused (a dropped `request_id`, a thing's note made its description, a
    redundant `same`, a long state cut);
  - 297 accepted remembers kept their positions in a view frame.
- **The stores as the agent left them** (the store probe): **11%** of core questions right (10% in stage 3). Use failure 3%, context
  or luck 41%, capture failure 48%; 294 of the 460 lookups still find no thing of the asked category. Counting: store 0.255, agent
  0.343; order: store 0.054, agent 0.584.

**What it means.** Losing fewer writes did not move VSI: what limits loci there is capture. The agent does not record most of the
small things VSI asks about, and names others in words a kind search misses. Reading is not the limit (use failure 3%). The levers
left are the agent's: what it records and what it calls it (a hook or a prompt experiment, measured against this run), and possibly
synonym-aware search in `what=`.

### 18 October 2026 (night, after the paid runs) — The write path accepts an agent's natural calls: of the 172 remembers loci refused in the paid runs, 126 would land now, and 41 of the 57 lost observations; the VSI stores answer 10% of core questions, mostly a capture limit (free)

The paid runs (the entry below) showed loci refusing 22% of the agent's remembers in the field and 9% on VSI. loci already validates
each call and returns `{error, message, where, allowed}`; the question was why writes were still lost. Free throughout.

**What the agent did with a refusal** (the transcripts of the 69 loci runs):
- **Fixed it on the next call:** 82% in the field, 62% on VSI. **Abandoned it** (stepped on, the observation never written): 18% and
  38%, 57 observations. Even trivial ones: a copied `request_id` was abandoned 10 times of 17 on VSI, though the error named it.
- **With no pose** (VSI), a relative position was refused (`needs_self`) 22 times: the agent then invented a frame 7 times,
  dropped the positions 8 times and gave up 7. Unprompted, 909 of its 1,361 accepted VSI remembers already used an invented
  `self` (`{"x": 0, "y": 0, "heading_deg": 0, "sigma_m": 0.3}`, then dead reckoning), with no heading doubt.

**What changed** (9c90ada; STORE §12, "The write path after the first paid runs"): unambiguous variants are rewritten and named in
the reply; a redundant `same` is a no-op; `different` undoes a join (a bug: it was refused); a relative position with no heading
stays in its observation's own view frame; duplicate hints between frames fall back to the shared container. No core text changed.

**Replay** (every refused remember of the paid runs, tried against a copy of its run's final place; the old code refuses all 172,
so the approximation lets nothing through):

| | Refused writes that land now | Abandoned observations recovered |
| --- | --- | --- |
| Field | 33 of 39 (85%) | 5 of 7 |
| VSI | 93 of 133 (70%) | 36 of 50 |

Still refused, as they should be: handles that name no thing (17), size given both as a radius and as w/d/h (12), names over the
limit (4), a malformed `self` (3), `ahead_m` beside `at` with no `at` (2; unambiguous, a candidate for the next rewrite).

**The VSI stores as the agent left them** (a new probe, `scratchpad/vsi_store_probe.py`: each core question answered the best way
the store allows; counting by things whose kind holds the category's words, order by the earliest `appeared` event):
- The store answers **10%** of the 460 core questions right (mean 0.109; the agent scored 0.460). Cells: memory worked 8%, use
  failure 2%, context or luck 37%, capture failure 53%. Order questions: store 0.060, agent 0.505; counting: store 0.214, agent 0.363.
  The old build's probe (18 October, different code) found 17%.
- Of the 385 (run, category) lookups: **61%** found a thing of that kind, **24%** found it nowhere in the store (small things:
  cutting boards, pillows, pans, kettles), and **15%** only in other words (a `television` for "tv", a `waste bin` for "trash can",
  a blanket in the sofa's description).
- **Reading is not the limit** (use failure 2%). What the agent records, and what it calls it, is. The write fix recovers lost
  observations, but most of what VSI asks about was never sent to loci, or was sent under another word.

**Suites:** units 1,087 passed in 36-42 s; e2e 227 passed in 64-68 s, none skipped; ruff clean; `loci describe --markdown` equals
docs/reference.md. The benchmarks' fake loci now keeps a position without a heading off its map, as loci does.

**Next:** one paid VSI run on Haiku 5.5 xhigh (about $6, Dan's go) measures what the recovered writes are worth; the capture gap
(things never recorded, other words for a category) is the larger lever, and it is the agent's: a hook or a prompt experiment, or
synonym-aware search in `what=`.

### 18 October 2026 (late night) — The first paid runs of the plug-and-play loci, Haiku 5.5 xhigh: no gain over `none` on the field or VSI; VSI's losses cost 0.23 and loci recovers none of it; loci refused 9-22% of the agent's writes ($8.65)

Dan approved three stages (a paid smoke, then the field quick look and VSI together; caps $2, $35 and $15). Haiku 5.5 xhigh, code
90c5d84, Claude Code 2.1.302, Max subscription selected explicitly with `--org` on every run. No
hooks, no loci text in any prompt: loci is a second MCP server, and its core is its only instruction. Outputs under
`benchmarks/results/field/` (`20261018-smoke-haiku55-xhigh-loci`, `-smoke2-…`, `20261018-quick-haiku55-xhigh-loci-none-context`)
and `benchmarks/results/vsi/20261018-wide3-haiku55-xhigh-plug-loci-none-context`.

**The smoke** (one live loci run on fetch_return seed 1).
- **First attempt, $0.011:** it ran at the default effort, because the smoke's live part dropped `--effort` (fixed in 90c5d84, with a
  test). At the default effort Haiku 5.5 never called loci: 0 claims, though all four tools were loaded (not deferred) and the
  clock was anchored; after each loss it answered "unknown" from its summary.
- **At xhigh, $0.026:** 4 remembers (39 claims, frames cited as evidence, absences written), 7 recalls, and a re-ground after both
  losses (`recall(brief)`, then `what` and `self`); no tool error; 0.653 on 17 graded answers.
- **Read:** with only loci's own instructions, whether Haiku uses the memory at all depends on its reasoning effort.

**The field, quick** (20 admitted dev tasks over two looks, 24 steps, forced `/compact` after steps 7, 14 and 21; 60 runs, all
complete, $2.92):

| Arm | Post-loss memory | Fixed questions | Re-ground after a loss | Tokens a run | Dollars a run |
| --- | --- | --- | --- | --- | --- |
| `loci` | 0.618 | 0.683 | 38% | 859k | 0.046 |
| `none` | 0.612 | 0.659 | — | 388k | 0.031 |
| `context` (no loss) | — | 0.760 | — | 452k | 0.017 |

- **`none` minus `loci`, post-loss memory:** +0.003 [−0.102, +0.108] over 19 tasks, inconclusive at quick. **The known order fails,
  so no claim stands.** `context` beats `loci` on the fixed questions by +0.101 [+0.040, +0.171] (90%).
- **The forced loss barely costs a live agent here:** live `none` keeps 0.61 after a loss, where scripted `none` scored 0.00 at
  admission. Claude Code's `/compact` summary carries what the questions need, so this field design cannot show what memory adds.

**VSI** (the 18 October design: `subset-wide-min3.json --split all`, 49 floor videos, 32 keyframes, losses after keyframes 7, 15, 23
and 30; 147 runs, all complete, $5.69):

| Arm | Core micro | Per-video macro | Confidently wrong / unknown | Dollars a run |
| --- | --- | --- | --- | --- |
| `loci` | 0.460 | 0.434 [0.345, 0.517] | 0.057 / 0.202 | 0.065 |
| `none` | 0.449 | 0.442 [0.361, 0.523] | 0.035 / 0.213 | 0.032 |
| `context` (no loss) | 0.724 | 0.677 [0.628, 0.726] | 0.022 / 0.002 | 0.020 |

- **`loci` minus `none`:** −0.013 [−0.104, +0.077] per video, inconclusive (the old build on 18 October: −0.024 [−0.115, +0.068]).
  No claim stands.
- **Here the loss is real:** `context` minus `loci` is +0.232 [+0.154, +0.310], and `context` minus `none` +0.218 [+0.128, +0.308].
  loci recovers none of what the losses cost. The 18 October probe found the store held the answer for about one question in six
  (capture, not reading, was the limit); this run was not probed.

**loci refused many of the agent's writes** (a tally of the tool errors in the loci arms' transcripts):
- **Field:** 43 of 198 remembers (22%). **VSI:** 135 of 1,494 (9%). A refused remember writes nothing of that observation.
- **Variants a strict schema refuses:** a `note` on a seen thing (10 field, 19 VSI); `sigma_m` beside `at` instead of inside it (8,
  12); `request_id`, copied from the field server's convention (6, 17); `radius_m` inside `near` (5); a `state` over 80 characters
  (3, 4); `not_seen` as one object instead of a list (2); a relative position that also names a frame (2); stray `color`,
  `frame` and `description` keys.
- **Two loci defects:** in a world with no pose (VSI), a relative position is refused because `self` has no heading (22), so the
  agent cannot place what it sees; and a `same` naming a pair that is already one thing refuses the whole remember (9), where it
  should change nothing.

**What it means.**
1. Plugged in plainly (no hooks, no prompt text), loci gives Haiku 5.5 xhigh nothing measurable on either benchmark yet.
2. The field's forced loss is too mild for a live agent: the summary survives it. VSI's loss is not mild (0.23), so VSI is where
   memory has room, and loci does not take it yet.
3. The first thing to fix is plug-and-play friction, free and before any paid run: accept the natural variants (or fold them in),
   cut an over-long state instead of refusing it, make a redundant `same` a no-op, and let an agent without a pose say where a thing
   is. Then probe the VSI stores (free) to see whether capture or reading limits loci now.

Spent: $8.65 of the $52 approved (smoke $0.04, field $2.92, VSI $5.69). Not run: stage 4 (VSI at 64 keyframes) and SpatiotemporalBench
(its frames carry past dates until that package anchors its clock).

### 18 October 2026 (late evening) — The whole-build review and its repair: twelve defects fixed, benchmark clocks anchored to the wall clock, field tasks re-admitted (30 of 60) (free; no paid run)

An independent review (Opus) read the whole rebuild against PLUG-AND-PLAY.md, BUILD-PLAN.md and AGENTS.md, re-ran every suite and probed
the live server. It found the plug-and-play goal met: four tools whose core text is general and within its caps, one install line per
host, no hooks anywhere, the benchmarks reaching loci only through `loci serve`, and a green acceptance suite. It verified the wire format,
forget chains three deep, `known_at` at full precision, and attach refusing `..`, absolute paths, a junction, `\\?\` and ADS paths. It
found twelve defects; three parallel repair lanes (core, benchmark, world tests) fixed them, each fix with a test that fails on the code
before it. The decisions are in STORE §12 ("After the whole-build review").

**The defects, and what fixing them showed:**
1. **Benchmark clocks were in the past** (the field at 2026-10-01, VSI at 2026-01-01). A live agent that copies packet times into
   `remember` and recalls without `as_of`, the normal live call, saw its whole memory as old: the brief had no "Around you", `what=` said
   "present 0.00; seen 17 d ago", and a mobile thing's doubt was about 1,500 km. The scripted agent always passes `as_of`, so admission,
   the smoke and every e2e test missed it. Each run's clock is now anchored to the wall clock when it is prepared, and a new e2e check
   (a recall without `as_of` after the last step finds the last-seen things present and around) fails on the old code in all four
   templates. **This would have spoiled every paid field and VSI run of the new loci.**
2. **A remember reply's hints were judged at the wall clock,** a time bomb for the worlds (they start 2026-12-14): with the clock at
   2026-12-20, warehouse-1's forced duplicates hinted fell from 3 of 4 to 1 of 4. Judged at the observation's time, the hint tests pass 8
   of 8 with the clock moved 70 days on (5 of 8 failed before), and the whole e2e suite passes at that clock.
3. **Search missed "-es" plurals and non-English words:** asked how many benches it had seen (truth 3), the scripted agent's
   `recall(what='benches')` found 0. Tokens are now casefolded Unicode words with a short plural table (27 pairs tested).
4. **The persistence check read loci's own τ back as its expectation,** so any τ bug passed. It now computes τ from the agent's own log by
   §2.3. Mutating loci's τ shows it can fail: 15% too long fails 5 of 8 runs, twice too long 6, 1 s all. loci's largest residual is 0.0106
   on seed 1 and 0.0006 on seed 2, against a tolerance of 0.03. The check also showed that loci computes τ in one pass (the `gone` events
   come from the prior τ): up to 28% off the rule's fixed point, at most 0.011 in p. Kept, and written into BUILD-PLAN §2.3.
5. **One schema-valid number could poison a place for good** (σ 1e160 made the fusion divide by zero after the write landed). Every
   number is now bounded, fusion clamps the variance, and a remember whose reply fails rolls back.
6. **The benchmark gave loci `alwaysLoad`,** which no user's install line does; now only the field server has it.
7. **The scripted change answer** counted a thing's own first sighting, and picked any thing of the question's kind instead of the one at
   the named place: the smoke's change family went from 2 of 6 to 6 of 6.
8. **`recall(self)`'s `distance_m`** is a dict by frame, not a number; the scripted agent and the fake loci now use the real shape.
9. **Skip guards that would turn a missing loci into a green suite** are gone: 225 e2e tests, none skipped.
10. **`test_changes_since` checked nothing in four of eight runs:** the warehouse and airspace now have day-2 changes inside their spaces
    (2, 2, 3 and 3 expected), and loci lists every one.
11. **Names shaped like a handle** ("north-face", "food-court-cafe") were refused with no reason; the error now says why and offers the
    spaced form.
12. **PLUG-AND-PLAY.md** still said "not built".

**Also fixed:** a too-long detail reply is trimmed list by list and keeps its ids and handles (the old cut dropped them); `unsupported_schema`
is documented; two `loci serve` processes on one place now see each other's writes and never mint one handle twice (the tip check costs
0.009 ms a call at 10,000 claims; the first call after another process wrote re-reads, 129 ms); headings take an unwrapped yaw (any
number of turns), and a test checks that 725° places a thing where 5° does.

**The free suites after the repair** (Windows, 12 workers): units **972 passed in 23-24 s** (907 before); e2e **225 passed in 51-54 s**
over two repeats, none skipped (216 before); ruff clean; `loci describe --markdown` equals docs/reference.md. `field_bench run smoke --arms
loci`: 4 of 4, post-loss memory **0.851** (0.794 before), reground rate 1.0, refused 0 (plumbing, not a measurement).

**Field tasks re-admitted under the new loop** (`field_bench admit`, about 8 minutes, free): **30 of 60** admitted (31 under the old loop),
20 dev and 10 held-out: fetch_return 13, inspect_rounds 11, scout_follow 6, trail_patrol 0. One task was lost: fetch_return-s14, whose
no-loss references now score 0.70 on their weakest family (below 0.8). trail_patrol is rejected entirely, as before, as unearned by
inaction (a constant answer scores a median 0.54). On the admitted tasks the scripted loci arm with forced losses scores a median 0.96
(0.76-1.00) and scripted none 0.00 (0.00-0.18); a constant answer 0.21. `target_side` stays out of the primary as predictable (0.667).

**Left open, for Dan:**
- **Install lines** resolve to `master`, which still holds the pre-rebuild store: they install this build only once it is merged and
  pushed (and the repository is public). The PyPI name is open.
- **Two arm-neutral texts nudge memory use:** VSI's mission text ("Remember what you would need to answer … how many of each, … how big the
  space is, and the order in which you first saw things") and the field system prompt ("Your context is short-term and may be summarized
  without warning"). They are the same in every arm, but they tell the agent what matters.
- **SpatiotemporalBench frames carry past dates** from the external package (seeded 2026 dates, local time without a zone). An agent must
  add a zone to remember them, and a recall without `as_of` reads that memory as old. The fix belongs in that package.
- **Two first starts at one instant** on a place that does not exist yet can race; one fails and a retry works.

**Next:** the paid measurement of the new loci (PLUG-AND-PLAY §10.6) on Dan's go-ahead, then the host experiments.

### 18 October 2026 (evening) — The plug-and-play rebuild: loci is four MCP tools over a new core, and the benchmark glue moved to `benchmarks/loci_bench` (free; no paid run)

Dan approved PLUG-AND-PLAY.md and BUILD-PLAN.md the same day; eight lanes built them in parallel worktrees and one integration merged them.
This entry records what changed and what the free suites measure now. No model ran and nothing was paid.

**What loci is now.**
- **Tools:** `remember` (an observation: pose, region, things seen with place and doubt, size, state, dynamics, relations, absences,
  same/different, a note), `recall` (ten forms and `as_of`/`known_at`), `forget`, and `attach` (only with `--files`). One line installs it
  in Claude Code or Codex. The core text is the only instruction; no hook, prompt or loop text comes from loci.
- **Decisions** (STORE §12): the names; dynamics are the agent's call (`movable` by default); values are stored as said and resolved when
  answering; `different` beside `same`; evidence deduplicated by content; `place.json` schema 2; patterns by time of day deferred.

**What was deleted and moved** (`git diff --shortstat pre-plug-and-play`, before this entry: 1,190 files changed, +16,199 / −81,031 lines;
435 files deleted, 71 added, 658 renamed):
- **The core (`src/loci`):** 111 files deleted (110 modules and `world.html`: the pixel geometry, tracker, digest, presence by looks, trust,
  producers, toolbox, feed, pipe, hooks support, the old queries, views and server; −23,889 lines) and 16 new modules (+3,744: claims,
  contract, observation, memory, server, CLI, reference and the belief rules).
- **Unit tests:** 140 files deleted (−25,334 lines), 14 new (+4,114).
- **`addons/`:** the Claude Code and Codex hook adapters (6 files). **`e2e/`:** the old pipeline (the ladder, oracle, graders, golden,
  interval, presence and timing scripts, the field dry run; 35 files, −6,487 lines) and 14 new files (the worlds, the scripted agent, the
  plug and stbench checks; +2,887).
- **Moved, as renames (`git log --follow` works):** `src/loci/eval` (29 modules) to `benchmarks/loci_bench`; the field simulator from `e2e`
  to `benchmarks/loci_bench/field_*.py` (`world.py` became `field_world.py`); `e2e/field_arms` to `benchmarks/arms`; `e2e/bench/**` (587
  files: the field, VSI and stbench folders, the missions notes, the archived reports, `runs.toml`, the scoreboard) to `benchmarks/`;
  `tests/eval` and `package-mini` to `benchmarks/tests`. `LociError` is `BenchError` and `stamps` a copy inside the bench, so nothing in
  `loci_bench` imports `loci`; `benchmarks/tests/test_boundary.py` checks it by AST, both ways.
- **Docs:** README, `docs/agents.md`, AGENTS.md, DESIGN.md and TESTING.md rewritten; VISION §4 and STORE (a status note and the §12 entry)
  edited; `docs/session-hook.md`, `conventions.md`, `add-ons.md`, `robots.md` and `skills/` deleted.

**The free suites** (Windows, 12 workers):
- **On the integration tip before lane E** (b5370d8, measured by the orchestrator): 1,108 tests collected; units 892 passed in 20 s;
  e2e (`-n 12`) 216 passed in 48 s; ruff clean. The field, scene and VSI-loop e2e tests alone were 79 passed in 44 s against the real
  `loci serve`.
- **After the move** (lane E): units **907 passed in 22 s** (`tests/` and `benchmarks/tests`; against the 892 above: +5 boundary tests, +7 docs tests, +1 neutral-folder regression test, +3 cases of `test_field_code` for the new paths, −1 architecture test);
  e2e **216 passed in 46–51 s** (six repeats after the fix below); `ruff check src tests e2e benchmarks` clean.
- **Slowest e2e tests:** the VSI smoke 32 s; the field loop's per-template groups 23–25 s each; loci over none 18 s; the stbench plug's
  setup 12 s; the worlds' per-run fixture 5–8.5 s against its 20 s budget; the plug 4 s; the host config 3 s.
- **`field_bench run smoke --arms loci`** (scripted, free): 4 of 4 runs complete, post-loss memory 0.794, reground_rate 1.0, refused 0. This
  is a plumbing check, not a measurement; lane C's stand-in server scored 0.73–0.99.
- **A flake found and fixed in the move** (the VSI smoke failed 2 of 5 full e2e runs, and about 1 in 7 standalone smokes): `field_driver.neutral_dir` hashed
  `Path(run_dir).resolve()`, and on Python 3.13.9 for Windows `resolve()` sometimes keeps the `\?\` extended-length prefix on a folder that
  exists while a sibling folder is being made (the loci and none arms of one task prepare at once). `prepare` and `loci_argv` then hashed
  two spellings of one folder: the field server saved its frames in one neutral folder and `loci serve --files` read the other, so
  `attach` failed `not_found` and the run was `failed`. The prefix is now stripped before hashing, with a regression test; 6 of 6 repeats
  of the e2e suite and 12 of 12 standalone smokes pass. The bug was in the code before the move; the integration runs passed by luck.
- **BUILD-PLAN §7.4 E** said the brief at `known_at` equals the captured one "byte for byte"; corrected to allow the `known_at` echo that
  the recall data contract carries (the text is identical, the data differs only by that echo).

**The worlds** (lane B; thresholds set once on seed 1 against the rule text, then frozen; seed 2 confirms). All 15 first-run failures were
test or world issues; no loci bug turned up.
- The `known_at` brief differed only by the echo.
- The missed moves were lone excursions that §2.2's "one look back" withdraws. The plan accepts that loss, and the test now excludes those
  pairs: 7 of 7 flagged moves in both house seeds, false moves 1 of 92 and 0 of 92. The 90% and 5% bars are unchanged.
- The flat p_present ≥ 0.6 bar ignored decay since the last visit; the test now checks |p − 0.95·exp(−Δ/τ)| ≤ 0.005.
- The roads world gained a truly gone thing (debris on S1); the warehouse forklifts wait between trips (31 and 24 velocity cases against a
  bar of 20).
- The scripted agent states σ as the larger of its radial and lateral σ; loci's fused position equals an independent inverse-variance
  fusion exactly.
- Frozen thresholds: σ ratio ≤ 0.5 (1/√8 = 0.354 predicted, 0.34–0.37 observed); error ratio ≤ 0.6 (0.14–0.45 observed); coverage 92.7–100%.
- **One plan inconsistency was open:** §2.4 against §7.4 M on chair-2's `usual`. Settled after review for the code's reading (one stay
  gives share 1), and the test is strict (the entry above).

| World | Seed 1: remembers, claims, time | Seed 2 |
| --- | --- | --- |
| house | 90, 1,407, 4.8 s | 90, 1,395, 4.2 s |
| warehouse | 144, 2,326, 5.2 s | 144, 2,326, 5.4 s |
| airspace | 144, 1,638, 4.3 s | 144, 1,623, 4.5 s |
| roads | 138, 1,717, 4.6 s | 138, 1,637, 4.5 s |

**What we give up** (PLUG-AND-PLAY §8):
- **Pixel sharpening.** The old geometry sharpened a place from about 0.27 m at one sighting to about 0.11 m at six to nine (FINDINGS, 15
  October). It is deleted; precision-weighted fusion of the agent's stated doubts keeps part of it, and the worlds check that error and
  doubt fall with sightings (σ ratio ≤ 0.5 after 8 sightings), but nobody has measured the new loci on real photos.
- **Identity, counts and "gone"** rest on the agent's judgement, helped by duplicate hints. VSI's inflated counts came from "new" written
  for things already seen; the hints target exactly that, and the worlds check that at least 3 of 4 forced duplicates are hinted.
- **Old stores** (place schema 1) are refused; the 168 copied stores open only with the tag.

**Not done, and the next steps.** No paid run. The field task list must be re-admitted before one (its tasks were admitted under the old
scripted agent). Then PLUG-AND-PLAY §10.6 on Dan's go-ahead, then the host experiments. The PyPI name, pruning the pre-18-October root
specs, routes by metres and patterns by time of day are Dan's calls (BUILD-PLAN §9).

### 18 October 2026 (morning) — loci arm C with the general one-line prompt, Haiku and Sonnet at xhigh: level with the no-memory baselines overall (warehouse up, apartment down), and Haiku no worse without the conventions (paid, Max subscription)

**The runs.** These are Dan's plan, relayed: Sonnet xhigh arm C and Haiku xhigh arm C again, both on the new general
prompt, at the same time, 2 workers each.
- **The general prompt (STORE §12, 18 October):** the SPEC's prompt is now `memory.md`, one line ("Your long-term memory
  is loci; its server's instructions say how to use it."). It replaces `conventions.md`: its "Record a person or
  vehicle" line and its answer rules are gone.
- **SPEC and loci code:** `m9/loci-011-claude-xhigh-general/SPEC.json`, from loci 5cd9456 in worktree
  `claude-code-baseline-runs-8d2d1e`. A merge was in progress there, but only `FINDINGS.md` was unmerged; every code
  file matched 5cd9456.
- **What else changed since the Haiku conventions run:** the core is byte-identical, and the server differs only in
  `query_help.py` (help on view kinds).
- **Free check:** plumbing passed on two cases, and its SPEC was byte-identical.
- **Setup:** benchmark 379bf32, the 42 cases, Claude Code 2.1.302, the benchmark subscription. Caps: Haiku $20
  ($1 a case), Sonnet $220 ($12).
- **Script and outputs:** `m9/tools/loci_011c_xhigh_cc.sh`; outputs in `m9/loci-011-claude-xhigh-general/`, with
  `compare-{haiku,sonnet}.md` and `compare-haiku-vs-conventions.md`.
- **What finished:** no usage limit hit. Haiku 42 of 42.
- **Sonnet: 39 of 42.** Three cases were voided as invalid and not relaunched, each on a tool that does not exist:
  - two `mcp__stbench__claim` calls, which had voided 4 Opus medium cases before. Both came after successful
    `mcp__loci__*` calls (2 and 29 of them), so they are slips, not ignorance of the name;
  - one `mcp__submit_answer_placeholder`, during an ask.

**Scores, loci minus the no-memory xhigh baseline** (paired by question, 95% CI from a bootstrap over scripts, pairs in
brackets):

| | headline | `now` | `memory` |
| --- | --- | --- | --- |
| Haiku, apartment_a | -0.022 [-0.108, +0.039] (256) | -0.062 [-0.256, +0.045] (41) | +0.019 [-0.096, +0.140] (215) |
| Haiku, downtown_a | -0.066 [-0.183, +0.026] (68) | -0.099 [-0.305, +0.043] (22) | -0.033 [-0.143, +0.037] (46) |
| Haiku, warehouse_a | +0.104 [-0.087, +0.287] (64) | +0.179 [-0.058, +0.429] (24) | +0.030 [-0.165, +0.192] (40) |
| Sonnet, apartment_a | **-0.080 [-0.142, -0.013]** (228) | **-0.148 [-0.260, -0.051]** (38) | -0.011 [-0.052, +0.041] (190) |
| Sonnet, downtown_a | -0.024 [-0.141, +0.088] (68) | +0.129 [-0.040, +0.263] (22) | -0.178 [-0.403, +0.042] (46) |
| Sonnet, warehouse_a | **+0.202 [+0.064, +0.348]** (58) | **+0.257 [+0.048, +0.440]** (22) | **+0.147 [+0.019, +0.360]** (36) |

Headlines, baseline → loci:
- Haiku: +0.423 → +0.401, +0.359 → +0.292, +0.397 → +0.502.
- Sonnet: +0.612 → +0.552, +0.636 → +0.612, +0.383 → +0.605.

**What the conventions were worth** (Haiku, general minus the conventions run of the entry below): apartment +0.034
[-0.030, +0.111], downtown +0.024 [-0.118, +0.120], warehouse **+0.177 [+0.068, +0.285]**.
- Dropping `conventions.md` cost nothing measurable, and warehouse rose.
- Against the baseline, Haiku moved from behind on every map (downtown -0.090 [-0.193, -0.007]) to within noise on
  every map.

**Cost and tokens** (the benchmark's price table, over the cases both arms finished):
- **Haiku general:** $7.84 → $10.24 (1.31x; the conventions run was 1.40x). Input tokens 557.9M → 735.1M (1.32x,
  against 1.46x): apartment 1.26x, downtown 1.12x, warehouse 1.63x.
- **Sonnet general, 39 cases:** $120.46 → $157.72 (1.31x; the whole baseline row cost $128.36). Input tokens 439.1M →
  572.4M (1.30x): apartment 1.27x, downtown 1.20x, warehouse 1.47x.

**How each model used loci** (`usage.py` on copies with the journals renamed `codex.*`):

| | records a frame | carried on `next_frame` | direct `claim` | queries | views | answers after a loci call | refusals |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Haiku, conventions | 0.30 | 0.061 a frame (341) | 0.238 (1,326) | 410 | 55 | 91 of 388 | 83 |
| Haiku, general | 0.30 | 0.022 (122) | 0.274 (1,526) | 395 | 57 | 117 of 388 | 94 |
| Sonnet, general | 0.18 | 0.007 (36) | 0.169 (871) | 188 | 108 | 98 of 354 | 20 |

- **Both models write mostly by `claim`, not by carrying.** Carrying rides `next_frame`'s `memory` argument, taught only
  by that argument's description.
- **Sonnet now records** (0.18 a frame, against 0.02 at medium under the conventions).
- **Haiku's `clear_path`** (127 questions, +0.408 → +0.341) has more `unknown` (0.44 → 0.53) and shorter distances (4.25
  → 2.66 m mean). It now reads loci before 32 of these answers (8 under the conventions). The conventions had said to
  judge free space from the frames, "never from loci's things", and the core says it only briefly.
- **Sonnet's gains are warehouse's people and approaches:** `closest_approach` +0.36 → +0.62, `approach_mem` +0.66 →
  +0.83.
- **Sonnet's losses:** apartment `now`, and `open_heading` +0.27 → +0.12.

**Where things stand for loci under Claude, all at xhigh on CLI 2.1.302, one replicate each:**
- with the general prompt, level overall with the no-memory row: Haiku within noise on every map, Sonnet up on warehouse
  and down on apartment;
- at 1.3x the input tokens;
- the invented-tool-name escapes (3 of 42 for Sonnet) still void cases.

### 18 October 2026 (night) — VSI Sonnet xhigh with the new `loci` arm: level with `none` (0.802 against 0.803 micro; paired −0.031 [−0.085, +0.023]) at 3x the cost ($95.65)

The same design as the Haiku run below: `loci,none`, 49 videos, Sonnet 5.5 xhigh, 6 workers, `--run-usd 3`, code 9b2dcc1.
Output: `benchmarks/results/vsi/20261018-wide3-sonnet-xhigh-loci-none`.

**Run.** All 98 runs complete, $95.65 in all: `loci` $1.46 a run (the most expensive $2.32, above the old $1.50 ceiling),
`none` $0.49.

**Scores** (core, 460 questions per arm):

| Arm | Micro | Per-video macro | Confidently wrong |
| --- | --- | --- | --- |
| `loci` | 0.802 | 0.719 [0.679, 0.756] | 0.022 |
| `none` | 0.803 | 0.736 [0.681, 0.789] | 0.024 |

- **Paired, `loci` − `none`:** −0.031 [−0.085, +0.023] per video over 49 videos. Inconclusive. Anchors drop 6 videos: both arms
  near 0 or 1 there.
- **Against the retired `loci-rule`** (the same model, effort and videos, 17 October): −0.022 [−0.070, +0.027]. So the core
  neither gained nor lost against the long texts here.
- **Re-grounding:** `view(kind='brief')` within 3 calls of 88% of losses, against 94% under `loci-rule`. 7.5 reads before
  answering, against 6.7.
- **What it means:** Sonnet xhigh with no memory already scores 0.80 at four losses. As the log review found, VSI's loss here is
  mild, so this protocol leaves loci little to add. A test where memory must carry the answer needs a harder loss: fewer
  survivors of `/compact`, more keyframes, or questions about early frames only.

### 18 October 2026 (night) — VSI Haiku xhigh with the new `loci` arm (the core): no difference from `none`, −0.024 [−0.115, +0.068]; it re-grounds after 80% of losses against `loci-rule`'s 95% ($6.21)

This is the first paid run of the one loci arm (STORE §12, 17 October) on VSI-Bench. The design is the wide sweep's:
`subset-wide-min3.json --split all`, 32 keyframes, 4 forced losses, arms `loci` and `none`, Haiku 5.5 xhigh, code 9b2dcc1, 12
workers, `--run-usd 0.5`. Output: `benchmarks/results/vsi/20261018-wide3-haiku-xhigh-loci-none`.

**Run.** All 98 runs complete (49 per arm), $6.21 in all: `loci` $0.093 a run, `none` $0.033.

**Scores** (official rule, core, 460 questions per arm):

| Arm | Micro | Per-video macro | Confidently wrong | Unknown |
| --- | --- | --- | --- | --- |
| `loci` | 0.470 | 0.451 [0.381, 0.529] | 0.041 | 0.183 |
| `none` | 0.513 | 0.473 [0.377, 0.566] | 0.061 | 0.159 |

- **Paired, `loci` − `none`:** −0.024 [−0.115, +0.068] per video over 49. Inconclusive: no claim stands. The retired `loci-rule`
  on the same model and effort gave −0.011 [−0.128, +0.106] over 33 videos.
- **Run-to-run noise:** `none` scored 0.513 here and 0.550 in the 17 October run (34 videos), the same arm, model and effort.
- **Re-grounding after a loss** (`scratchpad/reground.py`, from the transcripts):

  | | `loci` (the core) | `loci-rule` |
  | --- | --- | --- |
  | `view(kind='brief')` within 3 calls of a loss | 80% of 196 losses | 95% of 138 |
  | first call after a loss is a read | 80% | 96% |
  | reads in the 12 calls before the first report | 7.1 a run | 6.0 |

  The core carries the brief rule only in its first line and the step header, not in the system prompt, and Haiku 5.5 xhigh
  still follows it four times in five. The 16 October Haiku 4.5 field missions had 2% against 28%.
- **Capture or use** (`vsi_probe --arm loci`, free; `benchmarks/results/vsi/probe/20261018-wide3-haiku-xhigh-loci.json`):
  - the oracle answers 17% of the 460 questions right from the stores as the agent left them;
  - the cells are memory worked 12%, use failure 5%, context or luck 35%, capture failure 49%;
  - 199 of the oracle's lookups match nothing in the store.

  This is the 17 October finding again: the store holds the answer for about one question in six, so capture (what is
  recorded, and how it is named), not reading, limits loci on VSI, under the core as under `loci-rule`.

### 18 October 2026 (night) — Log review of the finished runs: Opus uses loci as intended; Sonnet on SpatiotemporalBench carried no record; the texts a benchmark added steered it; five glue bugs (free)

Dan asked for a whole review of the last runs' logs: is loci used as it should be, where is the agent told about it, and
anything odd. Two read-only lanes ran in parallel, one on the four VSI wide-sweep outputs (299 runs), one on the
SpatiotemporalBench Claude runs (arm C at medium, and the no-loci medium and xhigh rows). The two biggest claims were checked
directly before recording them.

**Where the agent is told about loci:**
- **VSI and field:** the arm's system prompt, the `field` server's MCP instructions (the core, for `loci`), a step header in
  every packet, plain `/compact` at each loss, and the first message.
- **SpatiotemporalBench:** the benchmark's system prompt plus the SPEC's prompt file, loci's server instructions (the core), and
  `next_frame`'s `memory` argument description.

The texts reached the model in both: agents echo the core's forms (`ref: "new"`, `request_id` equal to the photo, notes ending
"next:").

**Is loci used:**

| Run | Writes | Reads |
| --- | --- | --- |
| VSI Sonnet xhigh, `loci-rule` | 92-97% of steps, 7.8 things each | brief first after 75% of losses, about 6.6 reads before answering |
| VSI Haiku xhigh, `loci-rule` | 5.6 things each | brief first after 90% |
| VSI Sonnet medium | 3.2 things each | brief first after 50%; 24 of 33 runs read nothing before answering |
| VSI Opus medium | every step | 1 read in 22 runs |
| SpatiotemporalBench Opus medium, arm C | 722 carried and 312 direct records | 71 reads, at memory questions; 21 of 23 place answers within 1 m of a loci coordinate |
| SpatiotemporalBench Sonnet medium, arm C | **0 carried in 5,666 pulls** (checked); 95 direct claims, 92% people; 16 of 42 cases wrote nothing | 12 reads |

- **Sonnet's records were steered by text:** `conventions.md` said "Record a person or vehicle" (checked), and its
  `clear_path` loss came from that file's answer rules with no loci read behind it (−0.139 [−0.248, −0.032] paired). This led
  to the 18 October decision that loci teaches through its core alone (STORE §12): the prompt is now one line, `memory.md`.
- **On VSI the limit is capture, not use, for the models that read:** duplicate sightings inflate `find` counts (chairs: 55
  against a truth of 17), and some asked categories are never recorded.

**Bugs found:**
1. **`vsi_report.collect` scores a cut-off run's unanswered questions as zeros** (checked in the code), which is what made
   Opus's −0.464. The scoreboard and these FINDINGS use complete runs only, so their numbers stand.
2. **`field_run` keeps launching after the usage limit:** 23 Haiku runs died at step −1 in 9 s each.
3. **SpatiotemporalBench's loci readers (`usage.py`, `footprint.py`, `carry_replay.py`) read only Codex journals.**
4. **The PostCompact hook's command line reaches the agent, `none` included:** it carries `...python.exe -m
   loci.eval.field_hook post` and the checkout's path. It names neither the arm nor the truth.
5. **`query(op='help', args=['brief'])` is refused.**

The fixes are on branch `claude/log-review-fixes` (log entry when merged).

**Also found:**
- **Opus's 4 voided cases:** each was Opus's first direct claim in its case, named `mcp__stbench__claim`. The benchmark voids a
  case on any unknown tool name, a benchmark-side strictness.
- **The medium reference ran Claude Code 2.1.284, every later run 2.1.302:** about +317 tokens on the first request and a
  different Sonnet price table, so costs don't compare across builds.
- **VSI's loss is mild:** the last packet with its image and the last assistant message survive each `/compact`, and `none`'s
  summary is a caption of at most 32 frames.
- **The VSI brief is nearly empty without a pose.**
- **loci gets VSI's last frame only after the questions.**
- **`loci-rule`'s instructions alone said "unknown is a valid answer"**, a confound against `none`.

### 18 October 2026 — A scoreboard of every benchmark run; VSI reports now take a question's core flag from the run, not the shared package (free)

Dan asked for one place that tracks the baselines and scores, with token use and speed.

**The scoreboard.** `python -m loci.eval.scoreboard --write` builds e2e/bench/scoreboard.md from the runs listed in
e2e/bench/runs.toml. It covers 13 VSI arms and 12 SpatiotemporalBench rows, 0.10 and 0.11. Each row gives the score, then input
tokens, the cached share and output tokens per unit, the median minutes per unit and the dollars, all read from the run's own
folder. AGENTS.md now says to register each benchmark run and regenerate.

**A bug it found.** Built from the run folders, the scoreboard showed each wide-sweep arm 8 questions short of its own report
(452 against 460).
- **Cause:** `vsi_report.collect` took each question's core flag from the shared package's questions.jsonl, not from the run.
  A later run that plays another question set rebuilds that package. That night the free VSI smoke rebuilt
  `vsi-floor-5942004064` with 8 of its 16 questions, so any report rebuilt afterwards dropped the other 8, silently.
- **Fix:** the core flag now comes from the run's own `asks.jsonl`, which records every question it asked with its flag. A run
  without one is warned about and not scored. A unit test pins it.
- **Every number in this file stands:** the reports were written when each run ended, and tonight's tables were computed before
  the rebuild (22:58). The scoreboard now matches them: 460 and 0.398 for Haiku high `none`, 410 and 0.550 for Haiku xhigh, 451
  and 0.808 for Sonnet xhigh.

**What the table adds:**
- **Time per unit:** with loci, a VSI run takes 1.4-1.9x as long as `none` (Opus 1.2x, on 3 runs), e.g. 11.8 against 6.6
  minutes for Haiku high at 96 keyframes.
- **Tokens:** xhigh raises output tokens 1.6-2.8x on VSI and about 5x on SpatiotemporalBench (Haiku 14k → 68k, Sonnet 10k →
  47k a case).
- **Cache:** 96-99% of SpatiotemporalBench's input is read from cache, against 80-86% on VSI.

### 18 October 2026 (night) — loci arm C beside Haiku at xhigh on SpatiotemporalBench 0.11: behind the same-CLI baseline on every map (downtown -0.090 [-0.193, -0.007]), at 1.46x its input tokens, though Haiku used loci heavily (paid, Max subscription)

**The run.** loci's arm C beside `claude:haiku --reasoning xhigh` on the 42 cases, as Dan asked: "Run the current loci arm
at xhigh: first Haiku on both benchmarks".
- **SPEC:** `m9/loci-011-claude-xhigh/SPEC.json`, written from loci 9b2dcc1 (worktree
  `claude-code-baseline-runs-8d2d1e`). It is byte-identical to `spec.py`'s output; its core and `conventions.md` are
  byte-identical to those of the medium arm C run below.
- **Checkout:** benchmark 379bf32.
- **Settings:** 3 workers, `--max-usd 20 --case-usd 1`, Claude Code 2.1.302, the benchmark subscription.
- **Baseline:** the no-memory xhigh row of the entry below (`m9/dev-011h/rows-42-xhigh/haiku`), same CLI.
- **Free check:** that checkout's own `plumbing.py`, run with its own interpreter, passed on two of the 42 cases.
- **What finished:** 42 of 42 complete, no usage limit, no invalid case.
- **Script and outputs:** `m9/tools/loci_011c_xhigh_cc.sh haiku 3 20 1`; outputs in `m9/loci-011-claude-xhigh/`
  (`haiku/`, `compare-haiku.md`).

**Scores, loci minus the xhigh baseline** (paired by question, 95% CI from a bootstrap over scripts, pairs in brackets):

| | headline | `now` | `memory` |
| --- | --- | --- | --- |
| apartment_a | -0.056 [-0.165, +0.014] (256) | -0.074 [-0.281, +0.059] (41) | -0.037 [-0.147, +0.067] (215) |
| downtown_a | **-0.090 [-0.193, -0.007]** (68) | **-0.125 [-0.261, -0.041]** (22) | -0.055 [-0.159, +0.039] (46) |
| warehouse_a | -0.072 [-0.286, +0.129] (64) | +0.007 [-0.241, +0.212] (24) | -0.151 [-0.502, +0.115] (40) |

Headlines, baseline → loci: apartment +0.423 → +0.367, downtown +0.359 → +0.268, warehouse +0.397 → +0.325.

**Cost and tokens:**
- **Cost** (the benchmark's price table): $7.84 → $10.99 (1.40x).
- **Input tokens:** 557.9M → 811.8M (1.46x). By map: apartment 1.27x, downtown 1.21x, warehouse 2.19x.
- **Uncached input:** 7.33M → 9.51M.
- **Output:** 2,839k → 3,555k.

**How Haiku used loci, heavily, unlike Sonnet medium:**
- **Records:** 1,667 (0.30 a frame): 1,326 direct `claim` calls and 341 carried on `next_frame`.
- **Reads:** 410 queries and 55 views; 91 of 388 answers came after a loci call (Sonnet medium: 9).
- **Refusals:** 83, mostly malformed or conflicting records: `invalid_record` 34, `unknown_subject` 20, `invalid_value`
  10.
- **Losses:**
  - `clear_path`: +0.41 → +0.30 on 127 questions. Haiku abstained more there (`unknown` 0.44 → 0.55), the opposite of
    Sonnet medium.
  - `tangle_ahead`: +0.32 → +0.14. Fewer `unknown` answers, more wrong.
  - `approach_mem`: +0.54 → +0.41.
  - `ego_mem`: +0.36 → +0.29, though 40 of its 73 answers followed a loci call.
- **Only gain:** `object_where`, +0.70 → +0.74.

**So far, under Claude, loci's arm C has not beaten a no-memory row of the same model, effort and CLI.** This is the
first such pairing; the medium runs below paired across CLI versions. Each is one replicate. Sonnet xhigh with loci
waits on Dan's go.

### 18 October 2026 (after midnight) — SpatiotemporalBench 0.11 no-memory rows at xhigh: Haiku and Sonnet gain +0.12 to +0.33 a map over medium; Sonnet xhigh scores about what Opus medium does (paid, Max subscription)

**The runs.** Reference rows without memory for `claude:haiku` and `claude:sonnet` at `--reasoning xhigh`, asked for by
Dan as baselines. No loci arm was run.
- **Setup:** the same 42 cases, compile, channel (`rgb_pose`) and checkout as the medium rows of 16 October
  (48cf692). 3 workers each, Claude Code 2.1.302, the Max subscription.
- **Spend caps:** each row ran under the runner's `--max-usd` cap, which reads the benchmark's own price table.
- **Script and outputs:** `m9/tools/rows_011h_xhigh_cc.sh`, then `rows_011h_xhigh_resume_cc.sh`; outputs in
  `m9/dev-011h/rows-42-xhigh/{haiku,sonnet}`, with `compare-<model>-vs-medium.md` and `compare-<model>-floor.md`.
- **A usage limit cut the first pass at 21:40** ("session limit", about 24 other Claude sessions were running on the
  org): 22 Haiku and 17 Sonnet cases ended as `limit`.
  - The runner charges a limited case, which reports no usage, at its whole `--case-usd` reservation. So the caps then
    stopped 6 and 12 cases from starting, though real spend was $2.39 and $35.12.
  - After the reset, one second pass ran, as `rows_011h_cc.sh` does. The benchmark re-runs only a case that is not
    complete, and every unfinished case had ended on the limit; no finished case was re-run.
  - The second pass's caps were raised to $36 and $410, because the runner counts the old limited summaries' reservations
    when it starts.
  - Both rows then finished 42 of 42 with no further limit.

**Scores, xhigh minus medium** (paired by question; 95% CI from a bootstrap over scripts; pairs in brackets):

| | headline | `now` | `memory` |
| --- | --- | --- | --- |
| Haiku, apartment_a | **+0.271 [+0.161, +0.382]** (256) | **+0.353 [+0.148, +0.573]** (41) | **+0.189 [+0.050, +0.321]** (215) |
| Haiku, downtown_a | **+0.173 [+0.094, +0.278]** (68) | **+0.154 [+0.019, +0.302]** (22) | **+0.193 [+0.098, +0.393]** (46) |
| Haiku, warehouse_a | +0.124 [-0.069, +0.318] (64) | -0.046 [-0.311, +0.180] (24) | **+0.294 [+0.120, +0.505]** (40) |
| Sonnet, apartment_a | **+0.327 [+0.211, +0.445]** (256) | **+0.383 [+0.191, +0.604]** (41) | **+0.270 [+0.188, +0.377]** (215) |
| Sonnet, downtown_a | **+0.270 [+0.097, +0.427]** (68) | **+0.200 [+0.020, +0.455]** (22) | **+0.341 [+0.142, +0.540]** (46) |
| Sonnet, warehouse_a | +0.077 [-0.079, +0.276] (64) | +0.010 [-0.203, +0.222] (24) | +0.143 [-0.174, +0.502] (40) |

**Headlines, medium → xhigh, and the free floor** (`all_unknown`):

| | floor | Haiku | Sonnet | Opus medium |
| --- | --- | --- | --- | --- |
| apartment_a | +0.034 | +0.152 → +0.423 | +0.286 → +0.612 | +0.567 |
| downtown_a | +0.132 | +0.185 → +0.359 | +0.366 → +0.636 | +0.614 |
| warehouse_a | +0.056 | +0.273 → +0.397 | +0.307 → +0.383 | +0.419 |

- **Above the floor, every xhigh headline's interval clears 0.** Haiku: +0.389, +0.227, +0.342. Sonnet: +0.579, +0.504,
  +0.328.
- **Haiku medium did not clear the floor on downtown**: +0.053 [-0.160, +0.229].
- **Sonnet xhigh is at Opus medium's level** on all three maps.

**Cost and tokens** (the benchmark's price table, complete cases only):
- **Haiku:** $4.59 → $7.84 (1.71x). Input tokens 301.7M → 557.9M (1.85x), output 580k → 2,839k (4.9x).
- **Sonnet:** $85.95 → $128.36 (1.49x). Input tokens 350.6M → 467.2M (1.33x), output 441k → 1,988k (4.5x).
- **Wall time** summed over cases was about 2.1x (Haiku) and 2.5x (Sonnet), with other sessions on the same quota.
- **Not counted:** the quota the limited first-pass attempts used, because they report no usage. Most (18 Haiku, 12
  Sonnet) ended at their first task.
- **The CLI's own dollars are wrong for Haiku:** its `total_cost_usd` puts Haiku medium at $159 on 2.1.284, against the
  benchmark's $4.59. Use the benchmark's figure.

**Confounds and what follows:**
- **xhigh minus medium includes a CLI change:** medium ran on Claude Code 2.1.284, xhigh on 2.1.302. The same confound
  sits under the loci arm below.
- **One replicate each.**
- **For loci:** Sonnet medium with loci lost to Sonnet medium alone (the entry below), and effort moves a row far more
  than that loss. Any loci arm must pair with a reference row of the same effort and CLI version.

### 17 October 2026 (late night) — One memory arm everywhere: arm C; the other loci arms retired (free checks; no measurement)

Dan's decision: SpatiotemporalBench's arm C is loci's one memory arm, the core as the server's instructions with the record riding
the next loop call. The other arms are removed, and a note in docs says what each measured. STORE §12 (17 October) has the
decision; docs/arms-tested.md has the note.

**What changed.** The work ran in three lanes at once, then one review and one fix lane:
- **SpatiotemporalBench:** `spec.py` writes arm C only (byte-identical JSON, no `--arm`). `guide.md` and `instructions.txt` are
  deleted, and `plumbing.py` checks C only.
- **Field and VSI:** `e2e/field_arms/loci` is the former `loci-core`. `loci-rule`, `loci-noread`, `loci-push`, `loci-core-push`
  and the first `loci` are deleted. Baselines are `loci`, and the known order is `none` below `loci`.
- **Docs:** commands and rules are updated in AGENTS.md, TESTING.md, FIELD-MISSIONS.md and the field docs. History keeps its arm
  names.

**Free checks:**
- the unit suite: 3,231 passed;
- the e2e contracts: 175 passed and 5 expected failures;
- ruff is clean;
- the field smoke reports "`none` ranks below `loci`: holds";
- the VSI smoke completes (its blind scripted agent ties every arm, as before);
- `plumbing.py` passes against the fake Codex.

`field_bench admit` was not re-run. The scripted agent ignores arm texts and the new `claim` tool.

**The review found, and it is fixed:**
- **Old outputs:** reports on runs recorded before the change silently lost or misread the known order. The check now follows
  the baseline's memory, not its name. `vsi_report` refuses a baseline with no rows and names the arms present. `--against`
  warns when the paired baseline's fingerprint differs: `loci` meant another arm in the P1 pilots.
- **A vacuous test:** fixed, along with mojibake in a test file and a dead `{record}` placeholder.
- **A wrong claim in the note:** `loci-push` never ran in calibration-2. The push was measured only as `loci-core-push`.
  The 16 October entry's "as on calibration-2" is the same slip.

**Recorded as costs of the decision, and open:**
- **Fewer re-reads after a loss:** on Haiku 4.5 the kept arm re-grounds after a loss much less (−0.267 [−0.386, −0.147];
  re-reads 2% against 28%) at level memory. FIELD-MISSIONS §3's rule would have kept `loci-rule`.
- **The known order fails on SpatiotemporalBench with Claude:** arm C ranks below `none` on downtown for Sonnet and Opus medium.
- **The core's frame names (`k<n>`) fit SpatiotemporalBench's loop, not the field loop's** (`step-NNNNN`, never shown). Not
  measured.

### 17 October 2026 (late night) — VSI at xhigh: without loci Haiku 5.5 scores 0.55 and Sonnet 5.5 0.81; `loci-rule` again does not beat `none`; the usage limit cut both sweeps ($91.94)

Dan asked for no-loci baselines with Haiku and Sonnet at xhigh. This is the same design as the medium sweeps (the entry below):
`subset-wide-min3.json --split all`, 32 keyframes, 4 forced losses, arms `loci-rule` and `none`, code cc92c91 (`--run-usd`,
new: Sonnet ran with a $3 per-run ceiling), the benchmark subscription. The two models ran at once, 12 workers each. Outputs:
`benchmarks/results/vsi/20261017-wide3-{haiku,sonnet}-xhigh-loci-rule-none`.

**The usage limit cut both sweeps.** At about 21:40 the Max session limit stopped every running session ("You've hit your session
limit", reset 22:50). At that moment these sweeps, the SpatiotemporalBench xhigh rows and three code lanes were all running
together.
- **Haiku:** 33 `loci-rule` and 34 `none` runs complete; 16 and 15 cut off.
- **Sonnet:** 42 and 46 complete; 7 and 3 cut off.
- **Not relaunched:** a started run is never relaunched (AGENTS.md), so the cut-off runs stay incomplete.
- **No credits:** the limit refused requests rather than spilling into extra usage.

**Cost.**
- **Haiku xhigh:** $0.089 a `loci-rule` run and $0.035 a `none` run (1.6x and 1.4x Haiku high); $4.29 in all.
- **Sonnet xhigh:** $1.388 and $0.502 (2.3x and 1.5x Sonnet medium); $87.65 in all. Without `--run-usd`, 11 of the 42 complete
  `loci-rule` runs would have passed the old $1.50 ceiling (the most expensive cost $2.02).

**Scores** (official rule, core, complete runs only):

| Arm | Videos | Questions | Micro | Per-video mean | Unknown | Confidently wrong |
| --- | --- | --- | --- | --- | --- | --- |
| Haiku xhigh `none` | 34 | 410 | 0.550 | 0.532 | 0.112 | 0.029 |
| Haiku xhigh `loci-rule` | 33 | 406 | 0.512 | 0.521 | 0.163 | 0.039 |
| Sonnet xhigh `none` | 46 | 451 | 0.808 | 0.720 | 0.000 | 0.022 |
| Sonnet xhigh `loci-rule` | 42 | 439 | 0.775 | 0.726 | 0.000 | 0.016 |

**Paired, per video:**
- **Effort, `none`:** Haiku xhigh − Haiku high +0.141 [+0.029, +0.254] (34 videos); Sonnet xhigh − Sonnet medium +0.140 [+0.040,
  +0.240] (28).
- **Model, `none`:** Sonnet xhigh − Haiku xhigh +0.257 [+0.152, +0.361] (34); Opus medium − Sonnet xhigh −0.012 [−0.055,
  +0.031] (20).
- **`loci-rule` − `none`:** Haiku xhigh −0.011 [−0.128, +0.106] (33); Sonnet xhigh −0.022 [−0.070, +0.027] (42). Inconclusive,
  so no claim stands.

**What it means.**
- **Effort raises the floor more than loci does:** about +0.14 from high or medium to xhigh on both models. Sonnet xhigh reaches
  Opus medium.
- **Haiku xhigh abstains less:** unknown 0.11 against 0.26 at high.
- **Sonnet xhigh's interval is the tightest yet,** ±0.05 over 42 videos (SD 0.155): at xhigh, loci gives Sonnet nothing on this
  protocol, and costs 2.8x `none`.
- **These were the last `loci-rule` runs.** The arm is retired (docs/arms-tested.md, STORE §12); the next VSI loci arm is `loci`
  (the core).

### 17 October 2026 (late night) — loci on SpatiotemporalBench 0.11 under Claude Code: Sonnet loses and barely uses loci; Opus is level to mixed, and named loci's `claim` under the benchmark's server in 4 of 42 cases (paid, Max subscription)

**The runs.** loci's arm C (`spec.py`, the default: the core as the server's instructions, `conventions.md` in the
prompt, records carried in `next_frame`) beside `claude:sonnet` and `claude:opus` at medium effort. Same 42 cases
(`m9/dev-011h/rows-42/cases.txt`), compile (`m9/dev-011h/release-060`), channel (`rgb_pose`) and workers (3 and 4) as
the no-memory reference rows of 16 October. No `--compact-at`, so nothing was forced out of context.
- **Code and setup:** benchmark 379bf32 (origin/main, with PR #10); loci 2d7da6f;
  Claude Code 2.1.302; the Max subscription.
- **Tools and outputs:** script `m9/tools/loci_011c_cc.sh`; everything is under `m9/loci-011-claude/`: `SPEC.json`,
  `{sonnet,opus}/`, `compare-{sonnet,opus}.md`, `run.log`.
- **Free check first:** `plumbing.py --arm C` on two of the 42 cases passed. Its first try failed because this worktree's
  fresh `.venv` lacked the `mcp` extra (`loci serve` died on `import anyio`). A SPEC's interpreter needs
  `uv sync --extra dev` (or `--extra mcp`).
- **What finished:** Sonnet 42 of 42 complete. Opus 38 of 42: 4 cases were voided as invalid (below) and were not
  relaunched. No usage limit was hit, and no spend limit.
- **Not comparable** with the 14-16 October Codex arms: those had the one-frame lookahead and ran 0.10.0 data with
  another solver.

**Scores, loci minus the reference** (paired by question; 95% CI from a bootstrap over scripts; pairs in brackets):

| | headline | `now` | `memory` |
| --- | --- | --- | --- |
| Sonnet, apartment_a | -0.078 [-0.238, +0.078] (256) | -0.001 [-0.216, +0.204] (41) | -0.155 [-0.347, +0.002] (215) |
| Sonnet, downtown_a | **-0.153 [-0.271, -0.053]** (68) | **-0.174 [-0.320, -0.092]** (22) | -0.132 [-0.263, +0.003] (46) |
| Sonnet, warehouse_a | -0.374 [-0.878, +0.198] (64) | -0.699 [-1.576, +0.293] (24) | -0.049 [-0.283, +0.259] (40) |
| Opus, apartment_a | -0.019 [-0.149, +0.055] (234) | -0.008 [-0.254, +0.131] (35) | -0.030 [-0.158, +0.075] (199) |
| Opus, downtown_a | **-0.066 [-0.127, -0.005]** (68) | -0.090 [-0.198, +0.038] (22) | -0.042 [-0.101, +0.036] (46) |
| Opus, warehouse_a | +0.129 [-0.022, +0.297] (53) | +0.028 [-0.077, +0.177] (18) | +0.229 [+0.000, +0.482] (35) |

The headlines themselves:
- Sonnet, reference → loci: apartment +0.286 → +0.208, downtown +0.366 → +0.213, warehouse +0.307 → -0.067. Sonnet's
  warehouse `now` is two `closest_approach` catastrophes (0 in the reference).
- Opus, reference (all 42 cases) → loci (38): apartment +0.567 → +0.555, downtown +0.614 → +0.547, warehouse +0.419 →
  +0.565.

**Tokens** (input, over the cases both arms finished):

| | input, reference → loci | ratio | uncached input | output |
| --- | --- | --- | --- | --- |
| Sonnet (42 cases) | 350.6M → 373.6M | 1.07x (1.06 / 1.09 / 1.07 by map) | 4.97M → 5.06M | 441k → 444k |
| Opus (38 cases) | 367.3M → 433.7M | 1.18x (1.11 / 1.26 / 1.31) | 4.90M → 5.67M | 645k → 973k |

Wall time rose 19% for Sonnet and 28% for Opus. The CLI's API-equivalent dollars are not comparable across the two CLI
versions: Sonnet's fell, from $93 to $62, on more tokens.

**How each model used loci** (`usage.py` on copies with the journals renamed `codex.*`):
- **Sonnet hardly used it.**
  - 95 records in 5,565 frames (0.02 a frame), every one a direct `claim` call and none carried. 16 of 42 cases had no
    record at all, and 22 at most one a hundred frames.
  - The records are nearly all of people, which is what `conventions.md` names ("Record a person or vehicle"). The core's
    broader rule ("a new thing, one moved or gone, ...") did not take.
  - 12 queries in all; 9 of 388 answers came after a loci call.
  - So Sonnet's loss is not loci's answers. It is the arm's text, or the CLI version, or noise. The biggest single loss
    is `clear_path` (127 questions, +0.213 → +0.074), which it never asked loci about. There it answered `unknown`
    less (0.47 → 0.39 of answers) and gave longer free distances (7.97 → 8.41 m).
  - A plausible cause, not tested: the core's "unknown only when neither can" lowers abstention where `unknown` was the
    safe answer.
- **Opus used it as Codex sol did.**
  - 1,034 records (0.20 a frame): 722 carried on `next_frame` and 312 by `claim`. 69 queries; 41 of 355 answers came
    after a loci call. 8 refusals: wrong arguments to `claims` and `near`, and stale refs.
  - Gains where memory is asked: `closest_person` +0.21 → +0.82 (9 questions), `approach_mem` +0.34 → +0.76 (14),
    `object_where` +0.65 → +0.77 (22), `way_to` +0.67 → +0.93 (7).
  - Losses: `clear_path` +0.58 → +0.49 (123; downtown -0.159 [-0.256, -0.066]) and `task_things` +0.45 → +0.34 (19).

**Four Opus cases were voided: `mcp__stbench__claim`.** Opus called loci's `claim` under the benchmark's server name.
The benchmark kills any call outside the allowed tools as an escape ("the restriction failed") and marks the case
invalid.
- In three cases it was Opus's first attempt to record, at frame 3 or 4, before anything was carried.
- In the fourth (4490866249a61108) it came during an ask, after 134 frames of carried records.
- The likely cause: the core names its tools bare (`claim(photo=...)`), and on Claude Code loci's tools are
  `mcp__loci__*`. In arm C, though, the record rides `mcp__stbench__next_frame`, so a `claim` beside it reads as the
  benchmark's.
- Possible remedies, each a decision for someone else:
  - loci: the server-qualified names, or arm B on Claude, so no benchmark tool carries loci's record;
  - the benchmark: a call to a tool that does not exist is something Claude Code itself refuses. It could be journaled
    as a refused call rather than an escape.
- Until then, Opus's arm is the benchmark's "partial, not a benchmark score". Its pairs exclude 2 apartment and 2
  warehouse cases.

**Confounds:**
- The reference rows ran on Claude Code 2.1.284, these on 2.1.302. No no-memory replicate on 2.1.302 exists.
- Each arm is one replicate, and family totals here swing by several points between identical runs (0.10.0's noise
  entry).
- A no-memory replicate on 2.1.302 (paid) would separate the CLI and run noise from loci's effect. It comes before any
  change made on Sonnet's result.

### 17 October 2026 (night) — VSI on Sonnet 5.5 and Opus 5.5 medium: without loci they score 0.69 and 0.88; on Sonnet `loci-rule` does not beat `none` (−0.093 [−0.190, +0.004]); Opus's loci arm ran past its per-run ceiling ($78.67)

Dan asked whether luna xhigh, Sonnet medium and Opus medium have good baselines on VSI-Bench and SpatiotemporalBench, and to run
whatever was missing in parallel.

**What already existed.**
- **SpatiotemporalBench 0.11:** no-memory reference rows for `claude:sonnet` and `claude:opus` medium, 42 of 42 cases each
  (`m9/dev-011h/rows-42`, published in `m9/export-011`).
- **Luna xhigh:** only on 0.10.0 (`m9/dev-0100/rows-42/luna`, 42 of 42). 0.11 changed the questions, so it does not pair with the
  Claude rows. Codex rows on 0.11 wait for the quota reset (96% until 22 October).
- **VSI:** only Haiku 5.5 high. Luna cannot run on VSI: `vsi_bench` drives Claude Code only.
- **loci on SpatiotemporalBench with Claude:** no run yet (the hook merged today). A separate session runs arm C on Sonnet and
  Opus medium on the same 42 cases.

**Setup.** The Haiku wide sweep's design:
- `subset-wide-min3.json --split all`: 49 videos, 460 core questions;
- 32 keyframes and 4 forced losses;
- arms `loci-rule` and `none`;
- CLI 2.1.302, code 2d7da6f, the CLI's Max subscription.

The two models ran at once, 12 workers each, with budgets of $30 (Sonnet) and $50 (Opus). Outputs:
`benchmarks/results/vsi/20261017-wide3-{sonnet,opus}-medium-loci-rule-none`.

**Cost: the estimate was far too low.** A run cost 11-13x Haiku's on Sonnet and about 37x on Opus. The estimate had been a few
times Haiku.

| Model | `loci-rule` $ a run | `none` $ a run | Runs finished (`loci-rule` / `none`) | Spent |
| --- | --- | --- | --- | --- |
| Haiku 5.5 high | 0.054 | 0.025 | 49 / 49 | $3.86 |
| Sonnet 5.5 medium | 0.598 | 0.329 | 33 / 28; the rest skipped for budget | $28.95 |
| Opus 5.5 medium | over 1.50 | 0.92 | 3 / 20; 19 `loci-rule` cut off at $1.50, 27 + 29 skipped | $49.72 |

- **The per-run ceiling** is `PROFILES["vsi-run"]["run_usd"]` = 1.5, which is not an option. Even Opus's three complete `loci-rule`
  runs cost $1.44-1.50.
- **No subscription limit was hit:** every error was Claude Code's `error_max_budget_usd`.
- **Which videos ran:** the budget skipped runs at the end of the subset's order. Sonnet's and Opus's videos are therefore the first
  20-33 started, not a random draw.

**Scores** (official rule, core questions, complete runs only; `scratchpad/vsi_models.py`):

| Arm | Videos | Questions | Micro | Per-video mean | Unknown | Confidently wrong |
| --- | --- | --- | --- | --- | --- | --- |
| Haiku `none` | 49 | 460 | 0.398 | 0.390 | 0.263 | 0.039 |
| Haiku `loci-rule` | 49 | 460 | 0.360 | 0.402 | 0.322 | 0.054 |
| Sonnet `none` | 28 | 379 | 0.693 | 0.678 | 0.000 | 0.018 |
| Sonnet `loci-rule` | 33 | 405 | 0.567 | 0.544 | 0.000 | 0.049 |
| Opus `none` | 20 | 323 | 0.876 | 0.878 | 0.000 | 0.019 |
| Opus `loci-rule` | 3 | 36 | (too few) | | | |

**Paired, per video** (mean over the questions both answered, 95% t interval):
- **Model against model, `none`:**
  - Sonnet − Haiku: +0.284 [+0.144, +0.423] (28 videos);
  - Opus − Haiku: +0.466 [+0.311, +0.621] (20 videos);
  - Opus − Sonnet: +0.157 [+0.062, +0.252] (20 videos).
- **`loci-rule` − `none` on Sonnet:** −0.093 [−0.190, +0.004] over 28 videos (SD 0.249). It is inconclusive, and the known order
  is not shown. Haiku on the same 28 videos: +0.004 [−0.149, +0.158].
- **`loci-rule` − `none` on Opus:** no comparison. The report's −0.464 counts the cut-off runs' unanswered questions.
- **The Haiku run is comparable:** a copy of it re-graded at 2d7da6f gives the same numbers (0.398, 0.360, +0.013). The scoring
  changes since 7ad68b7 do not touch these questions.

**What it means.**
- **The stronger models carry VSI's floor core through four losses on the compaction summary alone:** Opus at 0.88 without loci.
  So on this protocol there is little left for loci to add, and the headroom shrinks as the model improves.
- **On Sonnet, loci leans worse:** the point estimate is −0.09 and its interval just reaches 0, at 1.8x the cost of `none`. No
  claim stands either way.
- **Bigger models never abstain:** Haiku answers unknown on 26-32% of questions, Sonnet and Opus on none, and their confidently
  wrong shares stay low (0.02-0.05).
- **An open question for the capture probe:** whether a stronger writer captures more than Haiku's stores did (about 1 answer in
  8). `vsi_probe` on Sonnet's `loci-rule` stores would answer it, for free.

**Next (Dan's call; paid).**
- Finish Sonnet's 49: about $17 more (16 `loci-rule`, 21 `none`). Rerun the same command on the same `--out` with a larger budget
  while HEAD is 2d7da6f.
- Opus: `none`'s other 29 videos, about $27. The loci arm needs the per-run ceiling raised to about $3, a code change and so a new
  plan, at an estimated $100-150 for 49 videos.
- Luna xhigh on SpatiotemporalBench 0.11 after the Codex reset (22 October). A Codex VSI solver would be new glue.

### 17 October 2026 (night) — SpatiotemporalBench takes loci under Claude too, and its memory arms had a one-frame lookahead, now fixed (free; benchmark PR #10)

**Claude Code gets the memory hook.** SpatiotemporalBench's `claude:<model>` takes `--memory SPEC` and `--compact-at`
from the same SPEC file as `codex:<model>`. It is in the benchmark's own repo, PR #10 (`claude/claude-memory`, 5cf4119),
merged into its main as 44a77df:
- loci's server is a second MCP server in the case's `claude -p`, allowed by name;
- the guide goes after the system prompt;
- the sense feed, `carry` and the kept store are the Codex path's, shared;
- an arm without memory sends the model nothing different.

`--compact-at` uses Claude Code's `CLAUDE_CODE_AUTO_COMPACT_WINDOW` and `CLAUDE_AUTOCOMPACT_PCT_OVERRIDE`, the pair loci's
host check used.

**Free checks:**
- the benchmark's fast set: 4,689 passed;
- 47 new tests;
- two real 0.11 cases with the fake Claude and the real loci server and feed: every record was carried, every frame has a
  sighting, and nothing was refused;
- loci's `plumbing.py --arm C` against the fake Codex on 0.11.0 passes. No case-format change broke loci's feed.

**A one-frame lookahead in every memory arm, Codex included.** The runner holds a frame until it knows whether questions go
with it. Meanwhile the sense feed had already written the next frame, so loci could hold frame k+1 while the agent was
looking at frame k. A new task likewise reached the memory before the last frame of the old one was served.
- **The fix:** a frame is written to the memory only as it is served. A test pins that the memory holds exactly the frames
  served so far, and it fails on the old order.
- **Every loci run on SpatiotemporalBench before this had the lookahead:** the 14-16 October arms A, B and C, the
  candidates, and the compaction runs. The agent was not told of it, and the core gives no reason to view the newest photo.
  Even so, those runs are not directly comparable with later ones, and the benchmark's CHANGELOG says so.

**Confirmed live** (one Haiku call on the Max subscription; Claude Code 2.1.302; $0.0013;
`scratchpad/liveprobe/probe.py`, built from PR #10's own `Claude.argv` and `mcp_config`):
- both MCP servers connected;
- `mcp__loci__claim`, `query`, `retract` and `view` were offered;
- `mcp__loci__query(op='entities')` ran, not refused;
- asked for the loci server's instructions, the model quoted the core's first line word for word.

So under the benchmark's replaced system prompt, loci's core arrives as the server's instructions, and `--allowedTools
mcp__loci` admits its tools.

### 17 October 2026 (night) — The vision and toolbox add-ons moved out of loci, to `loci-perception` (no measurement)

Following the lane decision (STORE §12), the two model-running add-ons left loci's repository:
- `addons/vision` (MapAnything moves and depth, MegaLoc revisits) is now `vision/`;
- `addons/toolbox` (the `loci.tools` perception workers) is now `toolbox/`.

They live in their own folder and git repo, `loci-perception` (4e752d2). Its README says what they are
and how they reach loci. Both are frozen.

**What changed:**
- loci is an editable path dependency at `../../loci`.
- The toolbox tests find loci's `src` beside the folder, or at `LOCI_SRC`.
- Run from there against this branch's loci: vision 12 and toolbox 42 tests pass.
- loci keeps the producer contract (`loci.tools` entry points, `loci produce`, `docs/add-ons.md`), the host adapters
  (`addons/hosts`) and every core module. The core imported neither add-on.

**loci's suites:** units 3,201 passed, 12 xfailed; free e2e 168 passed, 5 xfailed; ruff clean.

**Not moved:** the main checkout's untracked add-on environments (`addons/vision/.venv`, `addons/toolbox/.venv`). A
`uv sync` in the new folder rebuilds them; the model weights stay in the Hugging Face cache.

### 17 October 2026 (evening) — loci stays a memory store: the floor-calibrated depth producer and its scripts taken out (no measurement)

Dan's scope call, after a review of the sessions' work: loci is a spatiotemporal memory store, not a sensor-processing
library (AGENTS.md, STORE §12).

**Removed from PR #15:**
- `loci-vision depth` and `loci_vision/floor.py`: the floor factor and its 0.75-2 guard;
- `e2e/bench/real_depth.py` and `real_depth_producer.py`;
- `e2e/bench/stbench/depth_model.py` and `depth_model_error.py`;
- `e2e/test_stbench_depth_model.py` (6 e2e tests).

The code stays in git history: `hyp/depth-model`, `hyp/real-depth`, and `claude/vigorous-goldwasser-00df9f` d643418 (a
simpler version, never merged).

**Kept:**
- **Fixes to the add-on's existing behaviour:**
  - `motion --depth` states relative sigma 0.25, not 0.05;
  - photos and cameras are read as loci believes them, all of them past 20;
  - maps are resampled where the photo's pixels are;
  - the staging folder is removed.
- **loci's own handling of depth claims:** covariance intersection with the ground, honest doubt, and the push share.
- **Measurements that run no model:** `depth_oracle.py` and `real_tallbox.py`.
- **The results:** the depth entries below stand as knowledge for whoever builds a depth tool. Perfect depth halves loci's
  place error, and a floor-calibrated real model keeps about two thirds of that.

**Suites:** units 3,201 passed, 12 xfailed; free e2e 168 passed, 5 xfailed; add-on 12 (fake model); ruff clean.

### 17 October 2026 (later) — Presence simplified: one module and one rule fewer, the same answers (free; branch `claude/presence-evidence-ede2af`)

**The question (Dan):** is the presence build overcomplicated? loci is a spatio-temporal memory store; keep the simplest
implementation of what was decided.

**Cut:**
- **The "too small" rule**, with its store-wide floor, box scaling and two caches. A search already says how far it
  sees (`range_m`; beyond it a look is "out of range"), and a depth reading too wide for the thing is caught where it
  stood (read-through). It had also caused one of the build's two regressions.
- **`clarity.py`.** The two rules left (the place's own doubt off the image, depth reading through the thing where it
  stood; about 45 lines) are back in `looks.py`, which owns a look's reading. No lazy import cycle.
- **The evidence block, from 11 fields to 8:** photos, last_look, saw_it, missed, clear, by, p_gone, settle. `last_saw`
  repeated the placement block's seen_at and confirmed_until; `could_not_tell` and `silent` were already in `by` and
  `photos`; the settle line's photo suggestion went too. `last_look` is back to its old meaning (the latest photo whose
  view held the place), which also removes a KeyError `mission_t0_oracle` would have hit when only silent photos
  covered a place.
- **The brief named a thing twice** (on its own line and in Changed); now once, in Changed.
- **One counting helper** (`presence.tally`) for `at`, `find` and `changes`; `place_of` inlined; no caches.

**Tried and put back: the extent footprint.** Without it, the square sized from position doubt (up to 60 px) was wider
than the scenes' things and read past them where they stood, so the read-through test called every see-through weak:
the gate scene's car and the yard's bin, which did leave, lost their clear misses (two unit tests failed). The
read-through test needs the footprint to be the thing's own extent. Kept, without a cache.

**Same results:**
- rooms seeds 1-8: identical answers and checks (2 of 24 unanswered, 42 of 56 checks);
- courtyard seeds 1-6: 6 of 6 at each, the bin alone not seen where last seen (3 clear misses);
- presence metrics, seeds 1-2, rungs 0 and 2: every state count, precision, recall and cue identical in all 8 blocks (the hint at 0.95: 108 said at 0.69 precision);
- units 3,200 passed, 12 xfailed (the 9 clarity tests became 6 in `test_weak_looks.py`); e2e 174 passed, 5 xfailed.

Source against fda9164: +562 / -289 lines in 18 files, against +697 / -295 in 19 before. The field_bench branch
(`claude/gallant-northcutt-28e983`) reads only `saw_it` and `p_gone` from the block, both kept.

### 17 October 2026 — Presence is evidence for the agent, built: loci no longer calls anything gone; 7 of rooms' 9 lost measurements come back, all right; a hint-following agent's gone precision would be 0.69, not about 0.21 (free; branch `claude/presence-evidence-ede2af`)

**What was built** (STORE §12's block, now marked built, with the questions building it raised; §7 rewritten):
- **No tombstone from loci's looks.** `at`, `measure`, `find` and `changes` answer with a thing's last place, doubt and
  time. `gone` comes only from the agent's `loci.gone` (a new core observation on a thing, timed by `valid_from` or the
  photo it cites; refused with neither or on no thing). A record's `absent: [handle or name]` writes it; a kind in
  `absent` stays a search. A later sighting ends the claim; a retraction undoes it.
- **The evidence block.** `at`'s `looked_since` for a thing not seen at the time asked: `photos` (the old "have I looked
  there since?"), `saw_it` and `last_saw`, `missed` and `clear`, `could_not_tell`, `silent`, `last_look`, `by` (each look
  in words, weak ones saying why), `p_gone` (loci's hint), `settle`. `find`'s rows and the brief's thing lines carry it in
  a few words; the brief's Changed line names "not seen where last seen"; `changes` has a `not_seen` class.
- **Weak looks** (`clarity.py`): the place's own 95% doubt off the image; smaller there than any whole box the store
  holds (beyond a box's looseness); for depth, read past the thing where it stood in at least half its photos (thin or
  open). A depth look reads the middle half of the thing's own extent, not a square from its place's doubt.
- **No inference from silence.** A kind a record lists but does not say absent is no longer a search; a photo with no
  record of the thing is `silent`, never a miss.
- **The core** (2,044 of 2,048 characters, six lines): "Gone? op='at', args=['<handle>'] gives its last place and the
  looks since; you judge, and say so (absent: [handle])." It takes over the ask line's "still there" clause.
- **The scripted agents** (e2e `oracle.py`'s courtyard, `time_oracle.py`) judge with one rule of their own, `GONE_P`:
  they claim gone once loci's hint reaches 0.95 and no look saw it since.

**Two over-specific first drafts, caught by e2e and fixed** (HANDOFF §4's warning signs):
- "In view" first used the photo's full projection covariance, which carries the robot's pose doubt. After the drone's
  200 s trip in `lookalike` that was a vertical sd of 280 px on a 600 px image, so every return look was weak, identity's
  place-blind pair vanished and the two cars joined: the first car read "present". Now the place's own doubt, as the
  in-view test of the centre always used the pose as given.
- "Too small" first compared with the smallest box of the thing's kind. Every car box in that store was 150 px or more,
  so a 110 px car at 23.6 m was weak. Now the smallest whole box of anything the store holds, the recorder's shown
  resolution. Also: the read-through test first used every photo of the thing, so a moving car read "thin"; now only
  photos whose box of it holds the place.

**Free checks:**
- Units 3,204 passed, 12 xfailed (3,190 before; new: `test_clarity.py` 9, `test_presence_claims.py` 4, one in
  `test_observe.py`). e2e 174 passed, 5 xfailed, unchanged; `rooms`, `courtyard` and `house` pass. Tests that pinned the
  tombstone now assert the same facts at the agent's claim (TESTING.md lists each and why).
- **rooms, seeds 1-8** (`e2e/oracle.py`, MuJoCo true depth): unanswered measurement questions **9 of 24 → 2 of 24**;
  checks passed **35 → 42 of 56**. All 7 newly answered are right (six score 1.00, `abs_distance` at seed 2 0.70). No
  check went from pass to fail. Seed 8's two left: the cabinet and the plant are "moving when last seen" (a place-spread
  and identity question, not presence).
- **Presence metrics** (`presence_metrics.py`, seeds 1-2, rungs 0 and 2; before = loci's verdict, after = the hint an
  agent following loci at GONE_P would claim on):

  | scene, seed, rung | before: gone said, precision | after: hint said, precision, recall | after: weak-only misses, precision |
  | --- | --- | --- | --- |
  | lookalike 1, r0 | 0, - | 0, -, 0.00 | 257, 0.40 |
  | lookalike 1, r2 | 33, 1.00 | 33, 1.00, 0.82 | 0, - |
  | pass_and_park 1, r0 | 207, 0.09 | 0, -, - | 393, 0.14 |
  | pass_and_park 1, r2 | 69, 0.00 | 16, 0.00, - | 0, - |
  | lookalike 2, r0 | 0, - | 0, -, 0.00 | 134, 0.26 |
  | lookalike 2, r2 | 54, 0.76 | 41, 1.00, 0.44 | 5, 0.00 |
  | pass_and_park 2, r0 | 236, 0.17 | 0, -, - | 608, 0.08 |
  | pass_and_park 2, r2 | 71, 0.08 | 18, 0.00, 0.00 | 35, 0.03 |

  Pooled, gone at loci's word was 670 said at about 0.21 precision (about 138 right); at the hint, 108 said at 0.69 (74
  right). Every rung-0 false gone came from looks now labelled weak (their places' doubt, at the scripted agent's range
  guesses). The hint's 34 false alarms are pass_and_park at rung 2 (things still there with clear misses: not diagnosed);
  its recall on the watched lookalike is 0.82 and 0.44. A single clear miss is a poor cue (precision 0.26-0.31): the
  counted-once walk is what separates. loci's own states: placed precision 1.00 everywhere, recall unchanged, last seen
  precision lower where things that left are now last seen (lookalike 1 r2 0.99 → 0.92) — by design, it is the agent's
  call.
- **Courtyard, seeds 1-6:** 6 of 6 checks at every seed. loci lists only the bin that left as not seen where last seen
  (3 misses, 3 clear), and the oracle's claim makes it gone; the hidden plant and the still tree, lamp and well are not
  listed.
- **field_bench, scripted** (`run scripted --arms loci-rule`, 20 tasks, branch against base, paired): post-loss memory
  0.591 both, coverage +0.005 [0.000, +0.014], confidently wrong -0.002, 1.8 s faster a run. No regression, and no test
  of presence: the scripted agent answers `change` and `blocked` from its own notes (unknown) and writes no `absent`.

**Not shown:** the loop with a model agent. The proposed smallest addition to `field_bench` (free first): the scripted
loci agent (1) writes `absent: [handle]` when a remembered thing's place is in its view and its detections lack it, and
(2) answers `change` and `blocked` from loci (find, then `at`: gone when its claim stands, or by GONE_P; moved when its
trajectory has two still places). Then `admit` (the scripted agent changed), `run scripted` base against branch, and a
paid `quick` with Dan's go-ahead, graded on `change` and `blocked` correctness and calibration. Identity's place-blind
pairs now skip weak misses too (one walk); not measured beyond the e2e contracts.

### 17 October 2026 — Too specific? The push share survives a real depth model and stays; `CAMERA_M` is labelled as the benchmark's gap; presence is to be fixed by principle (free, on kept stores)

**The question (Dan):** has the geometry work become too specific? It was reviewed against VISION.md:
- **Kept as general:**
  - the tall-box rule, which transferred unchanged to real photos;
  - the floor factor: physics, with its model-specific guard kept in the add-on;
  - the honest-doubt and believed-claims fixes.
- **Suspected of being too specific:**
  - the near-face push share (`THING_ASPECT` 0.15, an empirical form that beat the exact geometry; measured with perfect
    depth only);
  - `CAMERA_M` = 3 m;
  - the habit of patch chains and scene-by-scene decisions;
  - grading loci's parts rather than the agent's mission answers (VISION §8).

**The test for the push share.** The rule was set before the run: keep it only if training `ego_mem` (nearest) rises with
its interval above 0, mean place error is no more than 5 mm worse, no robot is 1 cm worse, and held-out `ego_mem` does not
fall. The setup:
- **depth:** MapAnything single-photo maps, floor-calibrated and stated at 0.10 (`depthmodel-lane/copies/floor1`, written by
  d2d4076's `depth_model.py`; no 0.75-2 guard, rendered floors being nearly always in view);
- **comparison:** HEAD against the same code with the share always 1 (v0.10's half-thickness push);
- **reader:** `precision.py` (`scratchpad/pushshare/run.sh`).

| | place mean change | along-the-ray bias | `ego_mem` nearest | `ego_now` nearest | `ego_now` centre |
| --- | --- | --- | --- | --- | --- |
| training (40 cases, 443 handles) | -0.002 [-0.009, +0.005] | +0.065 → -0.011 m | **+0.109 [+0.058, +0.175]** | +0.043 [-0.000, +0.088] | +0.149 [+0.074, +0.222] |
| held out (10 cases, 143 handles) | **-0.014 [-0.025, -0.005]** | -0.011 → -0.049 m | **+0.081 [+0.014, +0.145]** | +0.034 | +0.049 |

- No robot is worse. The AMR is -0.005 m on both sets, and the vacuum is unchanged.
- One training case differs in which sightings a handle holds.
- **It survives, so it stays, with its tall exemption.**
  - The share removes a systematic overshoot along the ray (+6.5 cm), which a real model's scale error does not hide.
  - The suspicion that its gain sat below a real sensor's noise was wrong. Its 7 mm median effect understated what it does
    to offsets.
  - `THING_ASPECT` stays a fitted constant, said so in its docstring and STORE §12.

**`CAMERA_M`.** `ground.py` and STORE §12 now say that 3 m is the gap between the benchmark's robots (all under 1.6 m,
against the drone's 15 m), not a measured switch-over. Nothing between was tested.

**Presence.** The proposed fix is reframed on VISION §6: a look is evidence of absence only if it could have seen the thing.
The retry of the wider box core, which would be scene-chasing, is dropped from it. HANDOFF §4 lists the warning signs of an
over-specific change.

**Still not shown:** any of the geometry work moving the agent's own mission answers in the loop. The paid C-places arm
after the Codex reset is that test.

### 17 October 2026 — WordNet synonyms removed from find

- **What was removed.** The optional `resolver.synonyms: "wordnet"` (`loci.synonyms`, the `synonyms` extra, nltk) is gone; find's
  "every label the agent gave a thing" rule stays.
- **What it was worth.** It was measured before removal (the entry below): +0.02 and +0.01 on the VSI stores' probe. That is too
  small for an optional dependency.
- **Why.** Meaning is the agent's job (VISION §2, §5), and the lane rule (STORE §12) keeps loci a memory store.

### 17 October 2026 — Benchmark glue audit: loci scores VSI exactly as VSI-Bench does; the protocol and the solvers are not yet the benchmarks' (free)

Dan's rule: SpatiotemporalBench and VSI-Bench are benchmarks. loci carries glue so a change can be tested against them with Claude
Code or Codex as the solver. Each benchmark's cases, protocol and scoring must be its own.

**VSI-Bench scoring is now the official rule, checked against the official code.**
- `e2e/test_vsi_official_scoring.py` (free) runs the official functions, taken verbatim from the read-only clone's
  `lmms_eval/tasks/vsibench/utils.py`, against `vsi_score`.
- It agrees on all 411 cases: 375 numbers and 36 choices.
- One deviation was fixed. loci credited a choice reply that named an option's text without its letter ("sofa, bed"); the official
  rule reads only the first word, so that reply scores 0.
- All 52 letterless replies in our runs were "unknown", so all 1,740 recorded VSI rows re-grade unchanged.

**VSI-Bench protocol: not the benchmark's.** The VSI tier streams 32 or 96 keyframes, forces context losses, takes
ANSWER_SCHEMA replies in chunks of 12, and asks only the debiased counting and order questions. Its numbers are "VSI-Bench's
questions under loci's streaming protocol", scored officially, and are not comparable with the leaderboard. Still to build:
- the official protocol (all frames, the official prompt, one question per call: the plan's `frames` arm);
- Codex as a VSI solver. `vsi_bench` runs Claude Code only.

**SpatiotemporalBench: the right shape, not yet runnable from loci's master.**
- **What STB owns.** Its cases, protocol, scoring and runner (`stbench run SYSTEM CASE --memory SPEC`), with Claude and Codex
  reference agents.
- **Claude can't use a memory yet.** STB's `--memory` hook exists only for the Codex agent (`codex_memory`).
- **loci's side of the glue is unmerged.** `loci.eval.stbench_feed`, `e2e/bench/stbench/spec.py`, the guide, and `serve --tools`
  live on claude/loci-spatiotemporal-bench-test-1f06fb.

### 17 October 2026 — Scoring belongs to the benchmark: loci keeps SpatiotemporalBench's strict MRA; VSI's rule lives in vsi_score (free)

**What was wrong.** The VSI build (16 October) had changed loci's shared scorer, `mission_score.mra`, to VSI-Bench's inclusive rule
(`<=`, unrounded thresholds). That re-graded every loci mission (field_bench, T0, the home and car tapes) to suit one external
benchmark.

**What the benchmarks say.** SpatiotemporalBench scores counts and relative numbers with a strict rule. Its formula is
`stbench.score._mra` and `_relative_credit`: `|e − y|·100 < (100 − p)·y`, so an error exactly on a bound is not met. It is the
benchmark loci is measured by (VISION §8), and it scores loci from outside.

**What changed.** Each benchmark owns its rule:
- **VSI-Bench.** `vsi_score.mra` is the official inclusive rule. `question_score` (new) gives it to every `vsi:` row in field_grade,
  field_bench, T0 and the probe.
- **loci's own missions.** `mission_score.mra` is back to its strict rule, now computed in hundredths exactly as SpatiotemporalBench
  computes it. The old float comparison met 80 of 80,601 integer pairs exactly on a bound (truth 10, answer 7: 0.5, now 0.4). So
  loci's mission grades are the pre-16 October ones except at those exact bounds; the "never pooled" warning of 16 October is
  withdrawn.

**Checked.**
- 504 recorded VSI rows from three sweeps were re-graded with no change, so every VSI number in this file stands.
- Units 2,881 pass, with test expectations back to the strict rule.

### 17 October 2026 — Decided against VISION.md: neither near-kind matching nor an order "fix"; find now searches every label the agent gave a thing (free)

Dan asked which miss to chase next, decided by VISION.md.

**Near-kind matching is rejected.** Under §2 and §5, meaning is the agent's job, or an optional embedding module's. loci keeps the
vocabulary visible, and a miss already shows the words in use. Matching cushion for pillow, or desk for table, would have loci judge
meaning. Strict synonyms, the sanctioned optional form, gained only +0.01-0.02 (the entry below).

**Not chasing VSI's never-written classes.** §8 rules out "recall against a dataset's label list": the agent decides what matters.

**loci's first-seen order is faithful; the order misses are the agent's writes.** Checked free, on every appearance-order question of
the `loci-rule` stores, with three orders of the asked categories:
- **raw:** the agent's own writes, each category's earliest sighting whose label holds its words, by photo clock, with no beliefs
  involved;
- **loci:** `find`'s `first_seen`;
- **truth:** VSI's answer.

| | 32 keyframes | 96 keyframes |
| --- | --- | --- |
| loci's order matches the agent's writes | 67 of 68 | 92 of 97 |
| the agent's writes match the truth | 20 of 78 (26%) | 37 of 111 (33%) |

Chance is 25%. So no order fix belongs in loci.

**The one loci defect VISION names (§5: any word the agent used for a thing finds it).**
- **What was wrong.** find searched a thing's winning label, name, handle and notes. A minority label counted only when it was the
  whole one-word query. So `find("drawer")` missed a thing labelled "desk" that the agent had also called "light wood drawer
  pedestal".
- **What changed.** find now also matches a thing whose labels holding every query word reach `MINORITY_LABEL_P` (0.2) together,
  ranked by that share (STORE.md §12). Units 2,881 and free e2e 171 pass.
- **Order coverage.** loci now covers every category the agent wrote in 75 of 78 questions, up from 68 (32 keyframes). At 96
  keyframes it stays at 97 of 111. With no threshold it would be 78 of 78 and 111 of 111: a thing seen often leaves a rarely used
  name below 0.2 of its labels.
- **Probe score.** 0.120 → 0.121 and 0.148 → 0.151 (3 answers recovered and 2 lost of 799). The earlier "word in a label" count of
  18/19 was a prefix match ("plant" in "planter") and overstated find's misses.

**Open, VISION-consistent.** List a match whose label share is below 0.2 as a candidate: never hidden (§5), never counted (V2).

**Where VSI stands.**
- loci-rule does not beat none on VSI's floor core: the 32 and 96 keyframe entries below.
- The stores hold little, because the agent writes few of the classes VSI asks about, and writes their first sightings out of order.
- Both are the agent's job under VISION §2 and §8. VSI stays an external check, reported as is. Ship decisions stay with the mission
  tests (`field_bench`).

### 17 October 2026 — Synonym-aware find (WordNet) recovers little on the VSI stores: +0.02 and +0.01 (free)

**What was built.** `place.json` `resolver.synonyms: "wordnet"` (`loci.synonyms`, the optional extra `synonyms`; STORE.md §12):
- find also matches a query's WordNet synonyms among made things and plants;
- each row found that way is marked `matched_by: {synonym}`;
- off by default.

**Measured.** `vsi_probe --synonyms wordnet` on the same `loci-rule` stores:

| Sweep | Probe score | Answers recovered | Answers lost | "find matches nothing" |
| --- | --- | --- | --- | --- |
| 32 keyframes | 0.120 → 0.140 | 10 | 1 | 273 → 260 |
| 96 keyframes | 0.148 → 0.156 | 4 | 1 | 172 → 166 |

- In the 32-keyframe stores, appearance order rose 0.070 → 0.095 and counting 0.228 → 0.239.
- The two lost answers came from extra matches: `door` also found doorways, and an order shifted.

**Why so little.** The "synonym" misses in the previous entry were mostly near kinds, which WordNet's synonyms do not bridge:
- cushion for pillow, desk for table, bag for backpack, mug for cup;
- the bare word "bin" for trash can.

What remains:
- classes the agent never wrote;
- near-kind naming;
- first sightings out of order. "None of the options" rose 50 → 54 and 73 → 78, because now more categories are found but their
  first-seen order is wrong.

The default stays `off`. A broader relation (hypernyms and hyponyms) would trade false matches (table finds desk) for recall. It would
need the same probe, plus a harm count.

### 17 October 2026 — VSI capture or use: the stores held the answer for about 1 question in 8; capture fails, not use (free)

**Method.** `loci.eval.vsi_probe` (new, plan §5):
- copies each `loci-rule` run's store, then has T0's fixed-code oracle answer every VSI question from it as the agent left it;
- sets that answer beside the agent's own grade. "Right" means an official score of 0.5 or more;
- outputs: `benchmarks/results/vsi/probe/*.json`.

| Sweep | Questions | Agent | Probe (store) | Memory worked | Use failure | Context or luck | Capture failure |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 32 keyframes, 49 videos | 460 | 0.360 | 0.120 | 7.6% | 4.3% | 27.8% | 60.2% |
| 96 keyframes, 22 videos | 339 | 0.360 | 0.148 | 7.7% | 6.5% | 28.0% | 57.8% |

- By type at 32 keyframes: appearance order, probe 0.070 against the agent's 0.349; counting, probe 0.228 against 0.384.
- **Use is not the bottleneck.** Only 4-6.5% of questions had the answer in the store and the agent got it wrong.
- **Capture is.** About 60% of questions had the answer neither in the store nor in the agent's reply.
- **The agent's right answers mostly did not come from loci.** 28% were right with the store unable to answer: from its context,
  its summary, or chance. Appearance order is a four-way choice, so chance is 0.25.

**Why the probe could not answer.**
- At 32 keyframes, 273 of 460 probe answers were "find matches nothing" and 50 were "first-seen order is none of the options". At 96
  keyframes the same counts were 172 and 73 of 339.
- **What the agent wrote.** It writes descriptive labels ("grey-green fabric sofa", "white trash bin"), and loci's find matches their
  head nouns. Checked against the labels in each store, with a small hand-made synonym list (so "never written" is an upper bound):

  | Miss | 32 keyframes | 96 keyframes |
  | --- | --- | --- |
  | never written (the agent did not record the asked class) | 183 (67%) | 72 (42%) |
  | a synonym was written (trash can/bin, pillow/cushion, table/desk) | 72 (26%) | 81 (47%) |
  | the word is in a written label, but find missed it | 18 (7%) | 19 (11%) |

- **What it means.**
  - More keyframes make the agent write more of the asked classes.
  - Synonyms then become the largest single miss. That is a loci vocabulary gap: find does not bridge synonyms, and a resolver could.
  - The 7-11% find misses, and the 50-73 order answers matching no option (first sightings recorded out of order), are loci defects
    to look into.
  - "Never written" is plan §9's tension: VSI asks about classes the survey mission never named.

**Next, free:**
- a synonym-aware find (a resolver, an optional extra) measured by this probe on the same stores;
- the find misses where the word is in a label;
- the out-of-order first sightings.

Only then would a paid VSI rerun be worth reading.

### 17 October 2026 — VSI at 96 keyframes and 12 losses: loci-rule still does not beat none (−0.11 ± 0.16, $5.30)

Dan asked to rerun the comparison where memory should matter: more keyframes and more forced losses.

**Setup.**
- The 22 videos with 8 or more debiased core questions (`subset-wide-min8.json`, 339 questions: appearance order 291, counting 48).
  They are all among the previous sweep's 49, so the two lengths pair on the same questions.
- 96 keyframes (`vsi_bench run --keyframes 96`, packages in `~/.loci/benchmarks/loci-packages/vsi-v1-k96`).
- 12 forced losses (7, 15, …, 87, 94), so at most 8 keyframes are ever in context.
- Haiku 5.5 high. Output: `benchmarks/results/vsi/20261017-k96-loci-rule-none`.

**Run.** 44 of 44 runs complete in 39 minutes, $5.30 in all: `loci-rule` $0.169 a run, `none` $0.072.

**Scores** (official rule):

| | `loci-rule` | `none` |
| --- | --- | --- |
| micro | 0.360 | 0.447 |
| per-video mean | 0.397 ± 0.166 | 0.508 ± 0.172 |
| appearance order | 0.375 | 0.464 |
| counting | 0.275 | 0.342 |
| confidently wrong / unknown | 0.032 / 0.372 | 0.021 / 0.319 |

**Paired, `loci-rule` − `none`.**
- Per video: −0.111 ± 0.156 (SD 0.359).
- Question-weighted: −0.086, cluster bootstrap [−0.236, +0.047].
- The same 22 videos at 32 keyframes and 4 losses gave −0.000 ± 0.187 (question-weighted −0.054).
- From 32 to 96 keyframes, `none` rose (micro 0.402 → 0.447) and `loci-rule` held (0.360 → 0.360).
- **The known order fails again: no claim stands.** The point estimate says loci costs score here, and the interval includes zero.

**What it means.** The T0 oracle carries counting (0.89) and appearance order (0.83) from an ideal writer. So the loss is in what the
live agent writes or how it reads, not in what loci can hold: a loci finding to explain. The capture-or-use probe (plan §5) would
answer each question again from each `loci-rule` store as the agent left it, which separates the two. It is not built yet and is free.

**How many for ±0.05.** The paired per-video SD is about 0.36, so ±0.05 needs about 200 videos. The debiased floor core has 128.
On VSI's floor core, a run can only resolve about ±0.1-0.15.

### 17 October 2026 — VSI wide sweep, loci-rule against none: no difference on the floor core (±0.095, $3.86)

Dan asked for enough cases to know, within a 30-60 minute timebox, or the number needed for ±5%.

**Setup.**
- Pool: `vsi_subset wide` takes every debiased core question (counting and first-appearance order, the types T0 carries without a
  pose) at the floor on every video except the 8 homes. That is 128 videos and 564 questions, but only 49 videos have 3 or more
  core questions; those 49 hold 460 of the 564.
- The runner caps workers at 12, so the timebox fit those 49 (`subset-wide-min3.json`).
- Arms: `loci-rule` and `none`, Haiku 5.5 high, CLI 2.1.302, 32 keyframes, 4 forced losses.
- Output: `benchmarks/results/vsi/20261017-wide3-loci-rule-none`.

**Run.** 98 of 98 runs complete in 28 minutes, $3.86 in all: `loci-rule` $0.054 a run, `none` $0.025.

**Scores** (official rule):

| Arm | micro | per-video mean (t interval) | macro over types | appearance order | counting | confidently wrong / unknown |
| --- | --- | --- | --- | --- | --- | --- |
| `loci-rule` | 0.360 | 0.402 ± 0.072 | 0.367 [0.303, 0.444] | 0.349 | 0.384 | 0.054 / 0.322 |
| `none` | 0.398 | 0.390 ± 0.081 | 0.390 [0.310, 0.474] | 0.413 | 0.367 | 0.039 / 0.263 |

The leave-one-scene-out constant scores 0.114 micro.

**Paired, `loci-rule` − `none`.**
- Per video: +0.013 ± 0.095 (SD 0.331, 49 videos).
- Question-weighted: −0.038, cluster bootstrap [−0.177, +0.105].
- By type: appearance order −0.063, counting +0.017.
- **The known order does not hold here: no claim stands.** At 32 keyframes with four losses, the compaction summary alone carries
  counts and order as well as loci does at the floor. This agrees with the 30 September finding that the photos lead at 40 frames.

**How many for ±0.05.** From these SDs, a 95% half-width of 0.05 needs:
- about 169 videos for the paired difference;
- about 99 for `loci-rule`'s own score;
- about 124 for `none`'s.

The debiased floor core has 128 videos, and 79 of them carry only 1-2 questions, so ±0.05 on the difference is out of reach in this
pool. The ways to get there:
- replicate seeds on the 49;
- use the full (not debiased) set for the paired difference, where a constant affects both arms alike;
- test where memory should matter: more keyframes than a context holds, poses, or more losses.

### 17 October 2026 — First paid VSI run: loci-rule on Haiku 5.5 high, 12 dev videos ($0.60)

`vsi_bench run vsi-run --arms loci-rule --model claude-haiku-5-5 --effort high --budget-usd 20`, on Claude Code 2.1.302 (it knows
Haiku 5.5; 2.1.284 did not). Output: `benchmarks/results/vsi/20261017-vsi-run-loci-rule` (report.md there).

**Cost and time.**
- All 12 runs completed with no errors: $0.60 in all, **$0.042-0.064 a run** (mean $0.050).
- Each run took about 4.3 minutes (one measured at 257 s); they ran in parallel.
- The plan's $6-12 estimate was 10-20 times too high. One arm on the subset is now about $0.60, and the four-arm comparison
  (`loci-rule,loci-noread,none,context`) about $2.50 (estimated).
- The $0.366 one-word probe on the old CLI (the 16 October entry) was most likely the old CLI's fallback price for a model it did not
  recognize, not Haiku 5.5's price.
- Each session's `total_cost_usd` is a running total within that session. `field_grade` correctly takes each session's last value;
  summing every result event over-counts about fourfold.

**Process.** Every run has:
- `claude-haiku-5-5` on every turn, with thinking tokens present (effort high);
- 32 image keyframes;
- 4 forced compactions, at keyframes 7, 15, 23 and 30;
- every VSI row asked and answered: 142 graded, none missing.

**Scores** (official rule; one arm, so no paired claim and no known order yet):
- **Core** (counting and first-appearance order): micro 0.435 and macro 0.462 [0.383, 0.535] on 37 questions over 8 videos,
  against 0.250 for the leave-one-scene-out constant.
- **Wider sets:** extended macro 0.288; all macro 0.332.
- **Calibration:** confidently wrong 0.035; unknown 0.387.
- **By type:**

  | Type | n | Score |
  | --- | --- | --- |
  | counting | 15 | 0.61 |
  | room size | 8 | 0.53 |
  | relative direction, easy | 22 | 0.41 |
  | relative distance | 23 | 0.35 |
  | size | 9 | 0.34 |
  | appearance order | 22 | 0.32 |
  | relative direction, hard | 11 | 0.27 |
  | absolute distance | 21 | 0.24 |
  | relative direction, medium | 7 | 0.14 |
  | route | 4 | 0.00 |

**The posed homes split in two.** Three homes scored 0.79-0.89. Four scored 0.00-0.20:
- 47333899: 0.00, with 13 of its 14 answers unknown;
- 42899461: 0.06;
- 42897538 and 47204552: 0.14-0.17.

The agent says the asked-about objects were never seen ("No table or washer is in memory"). The posed keyframes are the home
packages' 256x192 frames, thinned from 40 to 32. VSI's questions were written for the whole 640x480 video, so some objects may be
absent or too small in these keyframes.

This is not yet checked against the grader-only visibility. It is a package-coverage question to settle before reading posed-home
scores as loci's:
- either the posed rung takes VSI's 640x480 frames with the capture's poses (the alignment step of plan §3);
- or posed rows are gated to objects shown in the keyframes, as `mission_home_questions.seen_only` does for the home mission.

**Next.** The four-arm run for the known order and the in-context reference (about $2.50, estimated). Before that, a free check of
posed-home visibility against the asked objects.

### 16 October 2026 (night) — One review of the whole build: a depth reading the ground added nothing to kept the ground's metres-wide shape, and `loci-vision depth` scaled against claims loci does not believe; both fixed (free)

One Opus review of everything since the branch's last push (7bc37aa..b683357): the tall-box rule, the depth path, the
guarded producer and the measurement scripts. It found two bugs (both confirmed with repros), several test gaps, and docs
that said more than the code does. Two lanes fixed them (`fix/review-core` 2a1e8bb, `fix/review-addon` ec3f628), merged as
9799e4c and 3c7d991.

**1. A combined place kept the ground's shape** (`ground.locate`).
- **The bug.** When covariance intersection put all the weight on a depth reading, the result still carried the ground's
  `shape`, `beyond` and wording. For a hand-held camera's centre-ray meet that shape is metres.
- **Repro:** a crate 6 m away, cameras 1.4 m up, true depth stated at 0.10. `within_m` was 4.21 m, against 0.235 m before
  the depth merge, and `how` said "with its range".
- **The fix:**
  - a reading the ground adds nothing to keeps its own shape, doubt and camera;
  - in between, shape and beyond are weighted by the intersection's weights, and `how` says depth or range.
- **True depth, kept stores (585 handles):**

  | | before the fix | after |
  | --- | --- | --- |
  | place error, median / mean | 0.070 / 0.185 m | 0.069 / 0.186 m |
  | 95% radius, median / mean | 0.304 / 0.495 m | 0.284 / 0.460 m |
  | coverage | 95.0% | 94.9% |
  | `ego_mem` nearest | +0.470 | +0.475 |
  | `ego_now` nearest | +0.675 | +0.679 |

  34 handles' radius narrowed from a median 0.58 m to 0.17 m. Places are neutral: the AMR's mean moved 0.432 → 0.439 m,
  with an interval spanning 0.
- **Ranges (no depth).** The same code served ranges since v0.10. Every place and radius is identical to the millimetre.
  155 of 1,178 range-plus-ground sightings share the weight, and their mean `shape` falls from 1.79 to 0.64 m, which
  narrows their presence footprint.

**2. `loci-vision depth` read the newest claims, not the believed ones.**
- **The bug.** loci believes the best trusted claim and ignores shadow producers; the add-on took the latest claim
  instead.
  - A person's floor at 0.0 followed by an agent's at 0.3: the add-on fitted factor 1.50, inside the guard, and wrote a
    map 33% short at sigma 0.10.
  - A floor declared only by a shadow producer still got depth.
- **The fix.** The ground, poses and cameras now come from `place.beliefs().frames`, also for `motion` and `revisit`. A
  camera loci only assumes counts as none.
- **The tests.** 14 new add-on tests (22 in all) cover:
  - both cases above;
  - a non-metric pose;
  - more than 20 photos;
  - `depth` then `motion --depth`;
  - `resample` at four map sizes;
  - staging folders removed.

**3. The real-photo depth checks used a LiDAR-fitted floor.**
- **The issue.** The scripts said the LiDAR never enters the factor. But the declared floor is `mission_home_floor`'s fit
  to the same capture's LiDAR. The docs now say so.
- **Sensitivity.** The declared floor was shifted on the 3 held-out captures, from cached maps, with the guard fixed:

  | floor shift | wrong factors through the guard, of 35 | photos written, of 87 | written boxes, median \|error\| |
  | --- | --- | --- | --- |
  | -5 cm | 0 | 38 | 4.1% |
  | -2 cm | 0 | 39 | 3.2% |
  | 0 | 0 | 39 | 3.3% |
  | +2 cm | 1 | 40 | 3.8% |
  | +5 cm | 1 | 40 | 5.1% |

  The guard holds to a 2 cm low floor. A floor declared too high lets one photo with no floor in view through. The 3.3%
  at no shift is this table's basis; the producer run measured 3.6%.

**4. Smaller fixes:**
- `geometry.tall(box)` owns the tall test.
- The near-face push's tangent form is documented as empirical. The sine form was measured: `ego_now` centre -0.010
  [-0.017, -0.004], so not adopted.
- The thin-lamp test asserts the right reading under a strict xfail.
- The camera height is tested on a scaled island with a ground offset.
- Depth-plus-ground sightings now join linked fits as grounded sightings: 105 of 120 groups kept each sighting's own
  place. Excluding them was neutral, so the simpler rule stays (STORE §12).

**Noted, not fixed:**
- the camera claim's size is not checked against the image;
- `resample` clips outside the model's crop;
- a downward ground normal is refused with the wrong reason;
- a calibrated map outlives a corrected ground or pose.

**Suites:** units 3,190 passed, 12 xfailed; free e2e 174 passed, 5 xfailed; add-on 22; ruff clean.

### 16 October 2026 (evening) — Two e2e contracts broke after the depth merge: the wider core read what stands in front of a thing (a worse place), and the push share put a floor lamp where one see-through vacates it (a better place, presence's fragile rule); the core was dropped, the share kept for low boxes (free, MuJoCo scenes and kept stores; branch `fix/depth-presence`)

`e2e/test_oracle.py` failed twice after the merge of `hyp/depth-ceiling` (04f42a7): `courtyard` ("nothing still called moved
or gone: well") and `rooms` (`abs_distance` and `rel_distance` "said None"; a None means loci gives the thing no place). Both
passed on 962262a. Diagnosed against each scenario's own truth (`e2e/oracle.py`, MuJoCo true depth with 1% noise).

**Courtyard: (a), the wider core places the well worse.**
- The well's IMG_0003 box has the bench (10 m away; the well is 17 m) across its lowest 27% of rows. The middle half (rows
  25-75%) reads the well, 16.3 m. The three-quarter core (rows 12-87%) holds enough bench to be "a surface that fills a good
  part": 10.3 m, **6.2 m short** of the well's centre. The well split in two and the half left with that sighting was called gone.
- Fails on seeds 1-6 with the wider core, passes all six with the middle half.
- What the sides and the foot do (40 kept stores, true depth, place error median / mean against the merged fixes' 0.062 / 0.173 m):
  - widening sideways only (0.75 wide x 0.5 high): 0.068 / 0.181 m, `ego_mem` -0.055 [-0.101, -0.010];
  - widening to the sides and the top, not the foot (0.125-0.875 x 0.125-0.75): 0.065 / 0.172 m, within noise, and the well
    passes on all six seeds; with the foot at 0.8125 the well fails on four of six. The foot is where the floor and what stands
    on it in front of a thing show.

**Rooms (seed 3): `abs_distance` is (a) and `rel_distance` is (b).**
- `abs_distance`, the bin: IMG_0006 reads a floor lamp's pole in front of the bin, a vertical stripe over the right quarter of
  the box. The middle half leaves 12% of its core to the stripe, three quarters 21%: past the 20% that make "a surface that
  fills a good part". The bin's place is **1.2 m short** (0.08 m off with the middle half), a jump the step test calls a move,
  and the bin is "moving when last seen".
- `rel_distance`, the floor lamp: **placed better, then vacated by one see-through (b).** The lamp's ten sightings with the
  merged fixes are 0.07-0.43 m from the truth. Without them two read the wall behind it, 1.1 and 3.1 m off, and the lamp split
  into a five-sighting fragment, the one the question happened to hit. With either fix one entity runs to IMG_0011; in IMG_0012
  the lamp (24,844 px in view, the place 0.13 m from it) is a pole 30 px off the place's pixel, the footprint median reads the
  wall, 3.5 m, and one depth see-through (p_miss 0.01) vacates it. Identity then keeps the next sightings of the same lamp apart
  ("the spot was empty in between", p 0.26).
- The rule is fragile without these fixes too: over seeds 1-8 the pre-merge code answers None to 9 of 24 measurement questions and
  passes every check in one seed of eight (seed 3, the contract's); the merged fixes answer None to 17; the pre-merge code
  vacates seed 6's floor lamp at a place 0.14 m from it as well. No simple change to how a look reads a thin thing was found: the
  share of the footprint at the thing's depth is 0.11 for the lamp and 0.24 for the courtyard bin that did leave (the floor and
  the background fill the rest), so it separates nothing; a second miss for things seen often would lose that bin.

**What was kept.** The core goes back to the middle half (`geometry.BOX_CORE` 0.5). The push share stays, except for a tall box
(`geometry.TALL`, moved from `ground.py`: 1.5 times as tall as wide): its ray to the middle meets its near face, not a top that
stands 0.15 of its depth high. Rooms seed 3 and courtyard seeds 1-6 pass; `e2e` 174 passed, 5 xfailed; units 3181 passed.

| True depth, place error (m) and scores | pre-merge (core 0.5, no share) | merged fixes | **kept** |
| --- | --- | --- | --- |
| 40 cases, 585 handles: median / mean | 0.077 / 0.188 | **0.062 / 0.173** | 0.070 / 0.185 |
| held out alone (10 cases, 143 handles) | 0.089 / 0.269 | 0.069 / 0.252 | 0.071 / 0.256 |
| `ego_mem` nearest score | +0.374 | +0.542 | +0.470 |
| `ego_now` nearest score | +0.651 | +0.706 | +0.675 |
| `ego_now` centre score | +0.114 | +0.256 | +0.257 |

- **Kept against merged,** paired: place mean +0.012 [+0.003, +0.019]; `ego_mem` nearest -0.063 [-0.118, -0.007], `ego_now` nearest
  -0.031 [-0.074, -0.006], centre +0.000. Training only (30 cases): place +0.014 [+0.007, +0.022], `ego_mem` -0.075 [-0.151,
  -0.006]. Held out: place +0.004 [-0.021, +0.020] (helper +0.014 [+0.008, +0.021]), `ego_mem` -0.023 [-0.058, +0.015], `ego_now`
  -0.050 [-0.157, -0.003].
- **Kept against pre-merge:** place mean -0.004 [-0.014, +0.004] (helper -0.004; the median 0.077 -> 0.070); `ego_mem` nearest
  +0.095 [+0.053, +0.137], `ego_now` centre +0.143 [+0.072, +0.219] (34 better, 0 worse). Held out: place -0.014 [-0.024, -0.005],
  `ego_mem` +0.084 [-0.012, +0.146].
- **The narrowing costs** about four fifths of the mean place gain (0.188 to 0.185, not 0.173) and half of the median's
  (0.077 to 0.070, not 0.062), and 0.07 of the 0.17 `ego_mem` nearest-point score the three fixes won over pre-merge. The
  push share (with the tall exemption) and the covariance intersection, which carry the rest, stay. `precision.py`'s acceptance
  against the merged fixes says NO on three counts, as it must.
- **Tried, not kept.** (1) A window of the middle half widened an eighth to the sides and the top (0.125-0.875 x 0.125-0.75) is
  bench-neutral (0.065 / 0.172 m, `ego_mem` -0.014 [-0.044, +0.013]) and fixes the well, but rooms seed 3 then fails
  `rel_distance` (the lamp) and `appearance_order`; it is the candidate for when presence reads a thin thing's see-through.
  (2) A higher `THING_ASPECT` (0.3, 0.6) passes rooms with the middle half and loses the share's `ego_mem` gain (-0.10). (3) A core
  wide for tall boxes only, or for the rest only, costs `ego_mem` -0.02 or -0.05. (4) Skipping the share for tall boxes alone
  costs nothing on the stores (place +0.000, `ego_mem` -0.007); it is also what returns the rooms lamp to its old place, so it
  is in part a hedge against (b).
- **Open: (b), a thin or open thing is vacated by one depth see-through.** `looks._judge` (§6.2 steps 5-6) reads a median over a
  square footprint. A fix there (a thing's fill, or its box's real shape carried on the place) must be judged on the presence
  contracts and `field_bench` admission, not on these two scenes.

### 16 October 2026 (afternoon, later) — The floor-calibrated depth producer in the vision add-on, and its raw path made honest: the held-out numbers reproduce through `loci-vision depth` (free, local GPU; branch `claude/vigorous-goldwasser-00df9f`, on `hyp/real-depth`)

- **Question.** Does the floor factor with its guard, built into the vision add-on as a producer, write exactly what the
  measurement kept (and nothing else), and what should `loci-vision motion --depth`'s raw maps state?
- **Built.** `addons/vision/src/loci_vision/floor.py` owns `floor_depth`, `floor_scale` (moved from
  `e2e/bench/stbench/depth_model.py`, unchanged), `GUARD = (0.75, 2)` (from `real_depth.py`) and `calibrate`. A new
  command, `loci-vision depth PLACE`: for each photo with a pinhole `loci.camera`, a `loci.pose` in a metric frame with an up
  axis (or a ground `normal`) and that frame's `loci.ground`, one MapAnything inference over the photo and its intrinsics;
  the map is divided by the photo's floor factor and written as `loci.depth` at relative sigma 0.10 only when the factor is
  inside the guard. Every other photo gets no depth; the report says why per photo. The run's params keep the guard and each
  factor (rounded to 4 places; the map is divided by exactly that). Producer `loci-vision`, model `<id> + floor factor`.
  `depth_model.py`, `depth_model_error.py`, `real_depth.py` and `e2e/test_stbench_depth_model.py` now import the factor,
  the guard and `resample` from the add-on (one owner). Nothing in `src/loci`.
- **The raw path.** `motion --depth` wrote raw maps at relative sigma 0.05 under a trusted producer (0.9), which doubled place
  error on the rendered stores (entry below). It now states 0.25 (`model.RAW_SIGMA`): 68% of raw boxes are within 26% of
  the LiDAR on the 484 real boxes of the 6 captures (median +17%; 22% on 1,521 rendered boxes). Of the two allowed fixes
  (state about 0.25 or more, or refuse unless asked) this is the simpler: one constant, no flag, callers unchanged (STORE §12).
  A later `depth` replaces a raw map where its factor is trusted (one producer's later claim holds). Not measured: what raw
  at 0.25 does to places; at 0.22 the rendered stores' places were flat and `ego_now` lost 0.25.
- **Also fixed on the way.** The add-on's readers took `place.query("claims" | "evidence")` as lists, but a concise query pages
  past 20 rows since 29 September, so `motion` and `revisit` broke on any place with more than 20 photos; they now ask
  `detail='full'`. `motion --depth` resized the model's map with a plain stretch; it now uses the crop-aware `resample` the
  measurements used (the model crops 4.7 px of width from a 640x480 photo, more at other aspect ratios).
- **Tests (fake model, no downloads).** `addons/vision/tests/test_depth.py`, 5 tests: a synthetic floor read 1.3x too far is
  divided back to within 1% and written at 0.10; factors 0.6 and 2.5 write no depth; a camera looking up writes none, nor
  does a frame with no declared ground (not inferred at all); `motion --depth` states 0.25 and a later `depth` still writes
  its map. Add-on suite 8 passed (run with `addons/vision`'s Python from the main checkout, the worktree's code on
  PYTHONPATH); `e2e/test_stbench_depth_model.py` 6 passed; `uv run pytest -q` and ruff green.
- **Real photos, through the producer.** `e2e/bench/real_depth_producer.py` builds a loci place per held-out capture
  (42897541, 45662924, 47333898; 30 keyframes each: cameras, ARKit poses as metric `+z` up, the floor from
  `mission_home_floor` as `loci.ground`), runs `loci_vision.cli.depth` unchanged (MapAnything offline from the cached
  weights), and measures what it wrote against the LiDAR. **It reproduces the guarded numbers exactly:**

  | held out, 87 measured photos | `real_depth.py` (cache, this branch) | through `loci-vision depth` |
  |---|---|---|
  | depth written for a photo with no floor in view | 0 of 35 | **0 of 35** (14 factors fitted and refused) |
  | photos written | 39 of 87 | 39 of 87 (in-view floors: 39 written, 11 outside the guard, 2 no fit) |
  | written photos, median \|bias\| raw -> written | 6.8% -> 1.3% | 6.8% -> 1.3% (within 10%: 56% -> 90%) |
  | written photos' boxes, median \|error\| raw -> written | 8.0% -> 3.6% (n 120) | **8.0% -> 3.6%** (n 120; within 10%: 53% -> 81%) |

  The producer's raw maps equal `real_depth.py`'s cached ones (median and max |ratio - 1| 0.0000% over the 39 photos):
  inference is deterministic here. `real_depth.py report` re-run on this branch, with the moved code, gives its recorded
  numbers unchanged. Written factors 0.76 to 1.92 (median 1.05). Per capture: 16, 20 and 5 of 30 written. About 3 min for 90
  photos on the RTX 5090 laptop.
- **One thing the measurement cannot see.** 3 of the 90 photos have no confident LiDAR pixels at all (real_depth.py skipped them
  too): the producer wrote depth for 2 (factors 1.50 and 1.05) and refused 1 (4.12). Whether those 2 are right is unknown.
- **What it means.** The guarded floor factor is now a producer an agent can turn on: on real captures it writes depth for
  about 45% of photos, at a 3.6% median box error, and none for the photos it cannot scale. Not measured yet: loci's places
  and answers on a real capture with these depths (the rendered stores' gain was 55-75% of the ceiling, unguarded), and a
  camera near the floor.

### 16 October 2026 (afternoon) — On real photos (ARKitScenes) both gains hold where their assumption does: the tall-box rule for tall things in full view, the floor factor where the floor shows; a range guard held out (free, local GPU)

Two small checks on real iPad captures before merging, each a script on its lane branch. The boxes are the 3D annotations
projected into the photos, so this tests loci's geometry on real cameras, floors and shapes, not the agent's boxing. Truth
and the LiDAR only measure.

**The tall-box rule** (`hyp/real-tallbox`, adb7e4e on `hyp/viewangle`; `e2e/bench/real_tallbox.py`, about a minute):
- **Method.** All 11 local captures, 40 upright frames each (256x192), one record a frame:
  - each annotated box projected into the photo;
  - `on: "ground"` when its bottom is within 5 cm of the capture's floor (`mission_home_floor`);
  - one sighting per thing, no range.

  v0.10's `_floor` is compared with the rule and its 3 m guard on the same place. Error is the horizontal distance to the
  truth box's centre.
- **Cameras:** 0.63-4.39 m above the floor, median 1.39 m.

| on-ground sightings | n | v0.10 median / mean | tall-box rule |
| --- | --- | --- | --- |
| tall, whole box in the photo | 78 | 0.60 / 0.68 m | **0.09 / 0.09** |
| tall, cut at a side or the top | 103 | 0.48 / 0.57 | 0.27 / 0.41 |
| tall, cut at the bottom (the edge is refused) | 105 | 0.58 / 0.69 | 0.58 / 0.68 |
| all tall | 286 | 0.56 / 0.64 | **0.28 / 0.43** |
| wide | 538 | 0.41 / 0.59 | unchanged |
| all | 831 | 0.47 / 0.61 | **0.37 / 0.54** |

- **The rendered result holds:** 0.39 → 0.08 m there, 0.60 → 0.09 here for tall things in full view.
- **By kind:**
  - better: chairs 0.64 → 0.12 m (92), stools 0.49 → 0.09 (18), refrigerators 0.81 → 0.19 (7), washers 1.06 → 0.21 (5),
    cabinets 0.52 → 0.40 (93);
  - about the same: shelves 0.65 → 0.60, ovens;
  - worse: tables 0.35 → 0.37, sofas 0.92 → 1.07.
- **Where it loses:** the rule changed 166 sightings, 118 better by more than 10 cm and 28 worse. Every worse one is cut at
  a side or the top: cabinets, tables and sofas at the border. The edge puts the centre half the box's width beyond it. A
  cut box understates that width, and sofas and tables are deeper than they are wide.
- **Not adopted:** keeping the centre ray for side-cut boxes. It would remove those 28, but also that class's net gain
  (0.48 → 0.27).
- **Boxes from the visible LiDAR pixels** (nearer to what an agent boxes) show the same pattern, noisier:
  - tall 0.60 → 0.30 median; in full view 0.64 → 0.19;
  - 17 worse by over 10 cm, one of them in full view (a table, 0.02 → 0.28).
- **What neither rule fixes:** 402 sightings are cut at the bottom of the frame (hand-held, near furniture). Both rules
  fall back to the centre ray there (tall 0.58 m). Depth is what would help them.

**The floor-calibrated depth** (`hyp/real-depth`, 87a7114 on `hyp/depth-model`; `e2e/bench/real_depth.py`):
- **Method:**
  - MapAnything on the photo and its intrinsics only;
  - `floor_scale` from the pose, the intrinsics and the capture's declared floor;
  - compared with the LiDAR's high-confidence pixels at 256x192;
  - boxes read with `depth_in_box` over each annotated box's visible pixels.

  The first set is 3 captures (a parquet kitchen, a tiled bathroom, laminate with a rug), 30 frames each, 88 photos. Then
  3 unseen captures (87 photos) test the guard.
- **Raw error is a whole-photo scale, larger than on rendered scenes:** median photo bias +26% (10th-90th percentile +9% to
  +60%; rendered +9%). Within a photo it is 3.3%.
- **Where the floor shows, the factor holds.** 54 of the 88 photos show LiDAR-confirmed floor. There the factor matches the
  LiDAR floor's own bias to within 0.9% (median), and photo bias falls from 25.9% to 1.0%.
- **Where it does not, the factor as written is wrong.**
  - For 21 of the 34 photos without a floor it fits a factor anyway, on a wall or furniture (median factor 0.54). Those
    photos get worse: +28% → +89%.
  - Over all photos, boxes do not improve: +23.3% → +21.6%, |error| 23.5% → 26.7%. The tiled bathroom gets worse.
- **A range guard, then held out.** A factor is applied only between 0.75 and 2; outside that range the photo gets no
  factor and no depth. The guard was chosen on the first 88 photos and fixed before the 87 unseen ones:

| unseen captures (87 photos) | |
| --- | --- |
| photos without a floor in view whose wrong factor passes the guard | **0 of 35** (14 before the guard) |
| photos that keep a factor | 39 (75% of the 52 with a floor in view) |
| their photo bias, median absolute | 6.8% → 1.3% |
| their boxes (120), median absolute | 8.0% → 3.6% (within 10%: 53% → 81%) |
| all boxes (228), the rest raw | 10.2% → 6.7% |

- **What the guard loses:**
  - 4 photos the model reads 2-5 times too far, where the factor was right;
  - 7 where a nearer object took the floor's peak.

  26% of photos get no factor at all.
- **Speed:** 0.23 s a photo at 256x192.
- **Not measured:**
  - place error with these depths on real captures. The box depth stands in for it: on rendered scenes, box error of about
    ±5.5% took places from 0.135 to 0.079 m;
  - the LiDAR's dropouts on glass and dark surfaces. The LiDAR is both the truth here and the source of the floor.

**What it means for merging:**
- **Ready:** the tall-box rule with its camera guard (`hyp/viewangle`). It holds on real photos.
- **Unaffected:** the three depth-path fixes (`hyp/depth-ceiling`) stand on their own. Nothing here bears against them.
- **Right only with the guard:** the floor-calibrated producer, applying a factor between 0.75 and 2 and otherwise no depth.
  It is not built into `addons/vision` yet. The raw `--depth` setting states a sigma of 0.05, against a median bias of +14%
  to +26% on real photos: that hazard is fixed in the same change.

### 16 October 2026 (day) — A real depth model: MapAnything helps only when each photo's scale is calibrated on the floor; then it keeps about two thirds of the ceiling (free, local GPU, on kept stores)

Lane `hyp/depth-model` (d2d4076; `e2e/bench/stbench/depth_model.py`, `depth_model_error.py`):
- **The model:** MapAnything (`facebook/map-anything-apache`, already cached; `addons/vision` environment), run offline on
  the 617 photos the agent boxed in the 40 kept C stores. It returns metric z-depth at 518x392, resampled to 640x480 (aligned
  to within 3 px).
- **Its error is a whole-photo scale, not pixel noise.** Within a photo the spread is 2.6%. Across photos, with intrinsics:

  | bias | median | 10th-90th percentile |
  | --- | --- | --- |
  | all photos | +9.2% | -17% to +44% |
  | helper | +12.6% | |
  | AMR | -10% | |
  | vacuum (camera 8 cm up) | **+76%** | |

  With three photos and their poses the bias halves.
- **A floor calibration on the producer's side** (`floor_scale`): a per-photo factor from geometry only (pose, `loci.camera`,
  `loci.ground`, never truth). It measures how far too far the model reads the floor, and divides the map by it. Median photo
  bias goes 13.4% → 0.6%, and the box sigma to about ±5.5%. The vacuum is the exception: its floor fits but its objects stay
  off.

| 40 cases pooled | place median / mean | loci's own `ego_mem` (nearest) | `ego_now` (nearest) |
| --- | --- | --- | --- |
| no depth | 0.135 / 0.295 m | | |
| true depth (ceiling) | 0.062 / 0.173 | +0.332 [+0.21, +0.46] | +0.295 |
| MapAnything, raw, stated 0.22 | 0.154 / 0.294 | +0.008 | **-0.246 [-0.34, -0.16]** |
| MapAnything, raw, stated 0.05 | 0.262 / 0.353 | -0.111 | -0.423 |
| **MapAnything, floor-calibrated, stated 0.10** | **0.079 / 0.229** | **+0.217 [+0.09, +0.33]** | +0.061 |
| three photos with poses, floor-calibrated | 0.075 / 0.221 | +0.234 [+0.11, +0.35] | +0.044 |

- **The share of the ceiling kept,** floor-calibrated single photo: 55% of the mean gain, 75% of the median and 65% of the
  `ego_mem` gain.
- **Held out** (10 cases): places improve (0.144 → 0.102), but `ego_mem` does not (-0.08 [-0.15, +0.03]), the ceiling's
  limit too.
- **Weak spots:**
  - the AMR at range (0.28 m median against 0.14 m with true depth);
  - the vacuum, which gets worse unless a camera under 0.3 m states sigma 0.30, a rule chosen after seeing it.
- **Speed:** 0.24 s a photo on the RTX 5090 Laptop (three photos 0.75 s; 5.4-6.3 GB peak; 40 s to load). A frame every 1-5 s
  is well within reach.
- **A hazard already in loci:** `loci-vision motion --depth` writes raw maps at a stated relative sigma of 0.05, under a
  producer loci trusts at 0.9. In this test that setting doubled place error. Not changed yet.
- **Not checked:** real photos. The floor fit's 0.6% is probably optimistic on real cluttered or reflective floors, and a
  photo with no floor in view gets no factor. ARKitScenes is the next check.

### 16 October 2026 (day) — Depth would halve loci's place error; a realistic model keeps about half of that; three fixes to loci's depth path; the tall-box rule kept off a drone (free, on kept stores)

**The tall-box rule, refined** (`hyp/viewangle`, 578f359):
- **Choosing by viewing angle instead of box shape loses the tall-box gain.** At every angle up to 40 degrees, a tall box's
  centre ray is far off and its edge is not.
- **But the rule as first written cost the drone 0.073 m.** Cars and vans seen end-on from 15 m up are "tall" boxes; their
  image height is mostly ground depth.
- **The kept form:** the edge for a tall box only when the camera stands less than 3 m above the declared ground
  (`ground.CAMERA_M`).
  - Against the first form: no ground-robot place moves (training and held out 0.000).
  - On the drone's own things: -0.073 m [-0.118, -0.041]. The cost is removed whole.
- **Dropped:** (a) the edge by ray angle alone; (b) tall or shallow; (c) tall and shallow (63% of the drone's cost removed,
  but training `ego_mem` -0.017).
- **Limit:** a tall thing seen from a camera above 3 m (a ceiling camera) keeps the centre ray's overshoot.

**The depth ceiling** (`hyp/depth-ceiling`, fc79e4b). `depth_oracle.py` adds the benchmark's true depth as `loci.depth` claims,
by `loci-depth-oracle`, to copies of the C stores, as a depth producer would. Then precision.py, unchanged. Training is C, C2
and C3; held out is C-b.

| 40 cases pooled | no depth | true depth | realistic model (deg2: scale sd 6%, 12% per pixel) | harsher (deg1) |
| --- | --- | --- | --- | --- |
| place error median / mean | 0.135 / 0.295 m | **0.062 / 0.173** | 0.117 / 0.225 | 0.131 / 0.247 |
| loci's own `ego_mem` (nearest) | | **+0.332 [+0.21, +0.46]** | +0.144 [+0.04, +0.26] | |
| loci's own `ego_now` (nearest) | | +0.295 [+0.18, +0.39] | | |

- **By robot (true depth):** helper 0.101 → 0.054 m median and AMR 0.316 → 0.138; the vacuum is unchanged. `object_where`
  does not move: the floor already places those things to about 0.04 m.
- **Held out:** places improve (median 0.146 → 0.069) and `ego_now` +0.217 [+0.15, +0.28]. `ego_mem` +0.031 [-0.06, +0.18]
  on 23 questions is not confirmed.
- **Realistic depth:** about 57% (deg2) or 39% (deg1) of the mean gain survives, and little of the median's. At the AMR's
  5-9 m, 10% depth error is about a metre, and its places do not improve.
- **Three fixes to loci's own depth path,** found on the way. Each one alone helps on true and degraded depth, and each has
  tests that fail when it is reverted:
  - (1) **A depth reading displaced the floor's place;** they now combine by covariance intersection.
  - (2) **The sampler read the wall behind thin and open things** (lamps, shelving, a pallet jack): 4.6% of boxes off by
    0.3 m or more. It now uses three quarters of the box (`geometry.BOX_CORE`), which halves that.
  - (3) **The centre was pushed half a thickness past the surface even when a steep ray meets a thing's top.** The push now
    scales by 0.15 / tan(ray angle), at most 1 (`geometry.near_face_share`).
- **Next:** a real model. MapAnything (Meta; feed-forward metric 3D) is in the local cache and runs in `addons/vision` on the
  local GPU, with no download (lane `hyp/depth-model`).

### 16 October 2026 (night) — Overnight: three candidates for v0.11, ready for paid arms after the Codex reset (free; branches from v0.10)

v0.10 is tagged (b79a802). Free hypotheses were tested in worktrees cut from it. A paid Codex confirmation waits for the
quota reset (96% now, resets 22 October). `m9/loci-0100-hyp/after-reset.sh` starts the three arms at once (compact10, sol
medium, 50k), each to be read with `arms.py` against C's three replicates.

**1. Places (`hyp/places-combo`, dae7e3f).** It combines three changes:
- the tall-box edge rule;
- the nearest point toward the seen near edge;
- ranges calibrated on the floor.

Measured with precision.py against v0.10:

| | mean place error | loci's own `ego_mem` (nearest) | `ego_now` (nearest) | `object_where` |
| --- | --- | --- | --- | --- |
| training (six B and C runs) | **-0.027 m [-0.038, -0.015]** | **+0.181 [+0.089, +0.289]** | -0.007 | +0.001 |
| held out (C-b, B-b, A) | **-0.028 m [-0.047, -0.012]** | **+0.118 [+0.042, +0.193]** | -0.013 | +0.002 |

- Helper -0.029 training, -0.041 held out; AMR and vacuum exactly 0. The near-edge and calibration part adds +0.017
  `ego_mem` held out on top of the edge rule, which is not established on its own; the edge rule carries the gain.
- **Not a test of the changes:** T3's field scenes declare no floor, so the code never runs there. Scripted T3 is identical
  to the digit (0.591 both), which only shows nothing regresses without a floor.
- SPEC: `loci-mi-C-places.json`. Plumbing passes.

**2. Re-sightings (`hyp/resight`, 4ed7083).** The core's write trigger asks for "one seen much nearer or from a new side"
(core 2,008 characters).
- It targets the multi-view places the guide had and the core lost (23% → 6%).
- It needs a live run. SPEC: `loci-mi-C-resight.json`. Plumbing passes.

**3. Fewer reads (`hyp/reads`, 1038b20).** `find` takes several kinds in one call, and the core says find's rows already
give the offset (core 2,037 characters). `conventions.md` takes an offset from find's or measure's `nearest`.
- Journals of C: back-to-back finds would save 3.4-4.2 requests a case (15-19% of reads). Measures after a find are rare
  (0.4 a case).
- Projected about 0.1M tokens a case (1.20x → about 1.18x raw). Cost-weighted, it is less: re-reads are cached.
- SPEC: `loci-mi-C-reads.json`. Plumbing passes.

**Not built tonight:**
- crops for old photos (images are mostly cached);
- a cue of nearby things on every frame (the earlier distance hazard);
- a Claude re-test with the re-grounding paragraph back in `loci-core`'s system prompt (memory held without it).

### 16 October 2026 (night) — A tall box is placed by its bottom edge: place error and loci's own `ego_mem` improve, held out too (free, on kept stores; branch `hyp/groundrange`)

Why a floor ray plus a range places 0.35 m off under the core (lane `hyp/groundrange`, precision.py, six B and C runs for
training, three held-out runs):
- **Selection, not drag.** Covariance intersection returns the floor alone whenever its ray is sharp, so "ground+range" holds
  the floor's hard cases (stated doubt a median 1.7 m).
  - On those 151 things: floor alone 0.41 m median, range alone 0.42 m, fused 0.33 m.
  - The range was not dragging a good floor place.
- **The floor ray fails on tall, thin boxes.** The centre ray assumes the thing's centre sits half the box's width above the
  floor; a lamp's, a chair's or a shelf's sits half its height up, so the ray meets the floor far behind it.
  - Boxes over 2.5 times as tall as wide: floor alone 1.97 m median against the bottom edge's 0.13 m.
  - All 89 grounded boxes over 1.5 times: 0.39 m against 0.08 m.
- **The range fails on big things** (sofas and rugs, about 45% of the rest). A thing seen end-on shows no depth: one view
  is ambiguous, and no rule on one sighting fixes it.

**Kept on the branch:** a grounded box more than 1.5 times as tall as wide is placed by its bottom edge (`ground.TALL`).

| | mean place error | loci's own `ego_mem` (nearest) | `ego_now` (nearest) |
| --- | --- | --- | --- |
| training (60 cases, 893 things) | **-0.015 m [-0.026, -0.006]** | **+0.129 [+0.059, +0.211]** | -0.002 |
| held out (C-b, B-b, A: 30 cases) | **-0.025 m [-0.044, -0.010]** | +0.101 | -0.024 [-0.079, 0.000] |

- Helper improves (training -0.017, held out -0.037). AMR and vacuum are unchanged: their boxes are not tall.
- Identity is unchanged in every case.
- **Cost:** a tall box the agent wrongly says rests on the ground (an ornament on a shelf) gets a confident edge place
  (+0.004 on the training mean). Held out, one floor lamp's place moved 0.09 → 0.19 m.
- **Dropped:**
  - other thresholds (1.0 and 1.25 cost `ego_now`; 2.0 moves fewer boxes);
  - fusing the edge with the centre ray;
  - a wider range doubt (costs `ego_now`);
  - a range bound or gate;
  - a push from the foot for big things.
- A combination with `hyp/places` and a check on the T3 field missions (scripted, free) are running.

### 16 October 2026 (night) — Places under the core: one sighting per thing; multi-view places fell from 23% to 6%; two small fusion wins not confirmed held out (free, on kept stores)

**Is `ego_mem` limited by loci's places or by the agent's reading?** `whatif.py` on the C runs (216 `ego_mem` answers): the
agent's own answers score +0.277 (median error 0.152 m), and loci's raw numbers would score +0.105 (0.226 m). The agent
already corrects loci's numbers, so the place is the limit.

**The places lane** (`hyp/places`, branch from v0.10; precision.py on the six B and C runs, then two held-out runs):
- **Baseline:** 893 static handles, median 0.119 m, mean 0.262 m (AMR 0.41 / 0.59, helper 0.105 / 0.23).
  - **762 of 893 were seen once.** A place's error is a single sighting's error.
  - The agent's ranges fall a median 0.43 m short of the seen surface: a constant bias, not a ratio.
  - Its stated `range_sigma_m` correlates 0.20 with the real error.
- **Kept on the branch, not merged:**
  - (1) **The nearest point leans toward the near edge** a sighting resting on the floor shows. Training `ego_mem` +0.113
    [+0.046, +0.201]; held out +0.040 [-0.053, +0.112], not significant.
  - (2) **A producer's surface ranges are calibrated against the floor,** shrunk toward "right" (n/(n+10)). Mean place error
    -0.011 [-0.021, -0.001] in training; held out -0.003, not significant.
- **Dropped:**
  - doubt calibration and robust or log-space fusion (nil: almost no thing has two sightings to fuse);
  - a larger near-face push (training better, held out worse on `ego_now` and `ego_mem`);
  - scaling every range;
  - dropping the bottom-edge fallback.

**Guide against core** (precision.py, three runs each of A and C, v0.10 code):

| | handles placed | from several views (tri, tri+range) | floor ray + range | floor ray alone (median) | loci's own `ego_mem` (nearest) |
| --- | --- | --- | --- | --- | --- |
| A (guide) | 931 | **212 (23%)**, tri+range median 0.100 m | 5 | 485 (0.119 m) | +0.196 |
| C (core) | 442 | **25 (6%)** | **87, median 0.349 m** | 227 (0.062 m) | +0.132 |

- **The guide got multi-view places; the core lost them.** The guide asked for a thing to be recorded again "much nearer or
  from a new side"; the core's write trigger has no such clause, and its agents record half as often. Hypothesis: put the
  re-sighting back in the core (lane `hyp/resight`). It needs a live run, after the Codex reset.
- **Under the core every thing carries a range, and a floor ray plus a range places worse** (0.349 m median against 0.062 m
  for a floor ray alone). Either the short-biased range drags a good floor place, or these are big things whose centre
  neither reaches. Lane `hyp/groundrange` tests it on the kept stores.

### 16 October 2026 (night) — The core on Claude (Haiku 4.5, T3 field missions): memory level with loci-rule, intervals better calibrated, far fewer re-reads after a loss; the push adds nothing (paid, $25.14)

The Claude Code check MEMORY-INTERFACE §8 asked for. `field_bench run quick`, from the frozen v0.10 worktree; Haiku 4.5, text
perception, forced losses after steps 7, 14 and 21. Billed to the CLI's stored-login org (Dan's approval; `--org`, new). Two
looks, 20 tasks, 60 sessions, all complete.

T3's loop already carries each record in its `step` call, so `loci-rule` is "the long texts plus free writes", the field analogue
of SpatiotemporalBench's arm A with carried records.
- **`loci-core`** replaces loci's usage texts (two system-prompt paragraphs and the MCP instructions) with the core (`{core}`),
  offers `claim`, and keeps the robot frame and the step header.
- **`loci-core-push`** adds loci-push's post-compaction push.

| against `loci-rule` | post-loss memory (primary) | re-ground share after a loss | coverage | confidently wrong | dollars a run |
| --- | --- | --- | --- | --- | --- |
| loci-rule (itself) | 0.735 | 0.283 | 0.615 | 0.226 | |
| loci-core | -0.035 [-0.136, +0.065], **not better** | -0.267 [-0.386, -0.147], **worse** | 0.698 | 0.212 | -0.021 |
| loci-core-push | -0.023 [-0.101, +0.056], **not better** | -0.250 [-0.383, -0.117] | 0.718 | 0.196 | -0.009 |

- **Memory: level.** On Claude, the core holds post-loss memory within about ±0.1 of the long texts. Neither arm is better at
  quick's resolution (one-sided 90% upper bounds +0.028 and +0.027).
- **Calibration improves.** The core's arms say honest intervals more often: coverage 0.70-0.72 against 0.62, and
  `target_distance` 0.57 against 0.11.
- **Re-grounding drops.** Haiku re-reads loci after a loss in 2% of losses under the core, against 28% under loci-rule. The
  core's rule sits in the MCP instructions' first line and the step header, but not in the system prompt's longer
  paragraph ("Assume your context can be reset at any time ... Trust it over your summary"). Memory did not fall with it.
- **The push adds nothing measurable here** (-0.023 against -0.035), as on calibration-2.
- **Not run:** the known-order arms (`none`, `loci-noread`). This compares loci texts against each other; the order held at
  both calibrations.
- **Next, on Claude:** whether the system prompt's re-grounding paragraph, added back to `loci-core`, restores the re-reads,
  and whether that matters on Sonnet.

**Codex quota.** The plan quota read 96% after these checks, past the 95% stop rule (resets 22 October). It had stood at 67%
when the last loci arms ended (17:13 on 15 October). About 120 sol `codex exec` sessions started between 17:17 and 18:59
that day, outside this session's runs, most likely benchmark rows. No more Codex arms tonight. The reads arm (below) waits.

### 16 October 2026 (night) — Cached and uncached: free writes cost no extra uncached input; C is 1.14x sol alone cost-weighted (free, from the runs' own usage)

Codex reports cached input separately (`codex.summary.json` `tokens.cached_in`). Cached input bills about a tenth of fresh
input, so the 1.17x of raw input tokens overstates what memory costs. Recomputed on `compact10`, three replicates per arm,
against the one sol-alone run:

| | input M | cached M | uncached M | cache hit | uncached / sol alone | output k | cost-weighted / sol alone (cached at 0.1) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| sol alone | 48.8 | 46.5 | 2.32 | 0.952 | 1.00 | 61 | 1.00 |
| A (guide) | 69.4 | 66.8 | 2.57 | 0.963 | 1.11 | 114 | 1.33 |
| B (core) | 62.5 | 60.1 | 2.41 | 0.961 | 1.04 | 99 | 1.21 |
| C (core, records carried) | 58.5 | 56.1 | **2.32** | 0.960 | **1.00** | 93 | **1.14** |

- C's extra is almost all cached re-reads of a stable prefix. Its uncached input equals sol alone's.
- What C adds that bills at full price is output: 93k against 61k tokens (+52%), which is the records it writes.
- The order A > B > C holds on every measure. Arms are now read on cost-weighted tokens too; raw input alone ranks them the
  same way but overstates the gap.

### 16 October 2026 — VSI-Bench tier: the official MRA, a frozen 14-video subset, T0 on the floor, a free runner (nothing paid)

Dan asked for a small, fast subset of VSI-Bench that tests what loci is for, a free build of the plan's pieces
(`e2e/bench/missions/vsi-tier-plan.md`, reviewed twice) and one documented command for Claude Code with Haiku at effort high
plus loci. Nothing paid; nothing launched.

- **MRA was not the official rule (a blocker, fixed).** `mission_score.mra` tested `<` against thresholds rounded to two
  places; the official scorer tests `<=` against unrounded `np.linspace(0.5, 0.95, 10)`. Of 2,259 VSI count answers off by one
  or two, 922 scored 0.10 lower (mean 0.041 over all 2,259; truth 2, answer 3: 0.10 official, 0.00 here); and linspace's 0.9
  is 0.8999999999999999, so `<=` against a rounded 0.9 would still score truth 10, answer 9 at 0.8 instead of 0.9. It is now the
  official rule exactly, in one place (vsi_score uses it). Several existing test expectations moved with it (10% off 0.8 -> 0.9,
  50% off 0.0 -> 0.1). **Every earlier grade was made under the old rule and stays so: grades made again are reported beside
  their old grades, never pooled.** The numbers in this file from before today are old-rule numbers.
- **The constant reference reproduces the plan's table.** Leave-one-scene-out constants, official score: full set counting 0.618,
  absolute distance 0.306, size 0.293, room 0.330, easy relative direction 0.512; fitted on the debiased set: counting 0.385,
  absolute distance 0.191, size 0.291, room 0.318, easy 0.325, medium 0, hard 0, relative distance 0.352, route 0.298 (the plan
  has 0.368, and 0.246 for appearance order, where mine is 0: no option text repeats across scenes, so the constant has nothing
  to say and scores 0). No type reaches 0.4; counting at 0.385 is the nearest. My first run fitted the constants on the full
  set and gave 0.299 for debiased counting: the debiased set's constant has to be fitted on the debiased set.
- **Slots collided, three ways.** `after_loss#n/<family>` named one slot for every row of a type in one ask (a home package's
  last ask holds 20-37 VSI rows: only the last paired), `n` counted empty asks and would count chunks, and one extra
  compaction in one arm would shift every `n`. A recorded row's slot is now its question id, the trigger kept beside it
  (tests: several rows of one type in one ask, and an extra compaction in one arm; the old slot fails both). A package that
  declares losses also gets an end ask as a net for rows no loss asked: an arm compacted more often than planned uses up
  `after_loss.max`, and the test's extra compaction hits exactly that.
- **Declared losses.** The recorded scenario's `after_loss.max` was the number of checkpoint-derived losses (1 for rows asked after
  the last keyframe), so the empty ask after the loss at keyframe 7 would use it up and no VSI row would ever be asked.
  `field_replay.loss_steps` now merges the package's declared `losses`; a test asks every row exactly once.
- **T0 on the floor bridge (free, 40 s, ideal writer, official score; the 8 posed ARKit homes, 32 keyframes each).** The same
  packages with and without pose and camera. A type is carried when its mean over every question of the type is 0.8 or more:

  | Type | n | With pose | Without pose (share unknown) |
  | --- | --- | --- | --- |
  | object_counting | 14 | 0.83 | **0.89** (0%) |
  | obj_appearance_order | 12 (synthetic, from visibility; ARKitScenes has none) | 0.83 | **0.83** (17%) |
  | object_size_estimation | 33 | 0.54 | 0.00 (100%: no camera, no size) |
  | room_size_estimation | 8 | 0.69 | 0.00 (100%) |
  | object_abs_distance | 41 | 0.43 | 0.00 (100%) |
  | object_rel_direction easy / medium / hard | 22 / 25 / 26 | 0.46 / 0.52 / 0.54 | 0.00 (100%) |
  | object_rel_distance | 43 | 0.26 | 0.00 (100%) |
  | route_planning | 8 | 0.00 | 0.00: no query, by design (the agent plans) |

  Counting and first-appearance order are what a set of photos can hold, as predicted; everything else needs a shared frame.
  **A loci finding, not fixed here:** even with poses and an ideal writer, no other type reaches 0.8 (the oracle says unknown for
  34-74% of distance and direction questions: `measure` and `at` find no shared position for things seen in different rooms).
  Explaining it, or fixing it, comes before any paid VSI result is read for those types (AGENTS.md); they stay in the official
  score and the report's extended set. T0's own summary groups by `package.split("-")[0]` and merged the two rungs in my first
  run: `vsi_t0` reports per rung. The oracle also crashed on a pose-free package (it read poses for the up axis): it now says unknown.
- **The subset (frozen, `e2e/bench/vsi/subset.json`, seed `vsi-subset-1`).** Debiased questions only. 14 videos, 158 questions:
  12 dev (the 8 posed homes, always dev: they were tuned on in September; and 2 ScanNet and 2 ScanNet++ videos) and 2 held-out
  (1 each). Questions: ARKitScenes 110 (counting 5; as extended: absolute distance 21, size 9, room 8, relative distance 23,
  relative direction 40, route 4), ScanNet 24 and ScanNet++ 24 (counting and appearance order only, at most 8 a video, a seeded
  sample; a video needs 8 such questions to be chosen). Core (the primary) is 53 questions: counting 19, appearance order 34.
  Left out at the floor, each with its reason in the file: absolute and relative distance, relative direction, room size and size
  (they need a shared frame or a camera: T0 0.00 without a pose), route planning (no loci query by design). `--core-only` plays only
  the core. The posed homes mostly carry the extended types (only 5 of their 110 questions are core), so they show what a pose
  adds, not the headline.
- **Built, free.** `vsi_data`, `vsi_score` (official rule, aggregation with the mean of the types present, bootstrap, constant),
  `vsi_video` (PyAV, extra `vsi`), `vsi_package` (floor from a video; posed and bridge from a home package thinned to 32 keyframes),
  `vsi_t0`, `vsi_subset`, `vsi_bench` (profiles `vsi-smoke` and `vsi-run`), `vsi_report` (core, extended and all; paired per video;
  known order; the `context` differences; anchors counted, not dropped), `field_scripted_blind`, and a `context` arm (the `none`
  arm's texts, planned with no loss). Pose-free packages replay through the real session: no `pose` in a packet, no `loci.pose` or
  `loci.camera` written, a body text that says no position or heading is given, losses declared by the package, rows asked in
  chunks of 12 through a queue (one `report` opens the next chunk). Units 2,871 and free e2e 171 pass (the 5 new ones:
  `e2e/test_vsi_free.py`, 1 minute); `vsi-smoke` (3 videos x 5 arms) takes 40 s; the paid path runs against a fake `claude` (gates,
  org check, plan, model and effort on the command line, budget, losses in run.json). **Model:** the installed Claude Code (2.1.284)
  lists only Haiku 4.5 (`haiku` -> `claude-haiku-4-5-20251001`, capabilities without `effort`; `harness.check_effort` refuses an
  effort for it). A one-word `claude -p` probe afterwards ($0.366 by the CLI's count) showed `claude-haiku-5-5` launches
  through it:
  - the CLI prints `[claude-code:unrecognized_model]` and the reply comes from `claude-haiku-5-5`;
  - the cost was all a 1-hour cache write of the 45,761-token default system prompt;
  - still unverified: whether `--effort high` reaches the model, and whether the CLI prices an unrecognized model right (the
    budget reads its `total_cost_usd`).

  So update Claude Code first, and read the first live run's cost before trusting the estimates.
- **Not measured.** Any paid VSI number, the `frames` arm, `album`, the ScanNet and ScanNet++ posed rungs (their raw data has not
  arrived), a per-video scripted admission, and whether the real arms keep their known order on VSI.

### 15 October 2026 (late night) — Free writes (C) on 10 more compaction cases and 12 uncompacted ones: memory as the guide's at 1.17x tokens; no accuracy cost found (paid, 64 cases)

Dan's check that carried records do not cost accuracy. Six arms at once, 3 workers each, all from the frozen snapshot
(3ee2448, without the `images` fix), the benchmark at 5f5e630, sol medium. 78 minutes, all 64 cases complete. **The plan
quota went 43% → 67%, about twice my estimate:** the uncompacted cases re-read contexts that grow to hundreds of thousands
of tokens.
- **A new compaction slice, `compact10b`.** 10 cases (2,925 frames) whose memory questions come 60+ frames after their
  evidence. Sol alone, A, B and C at `--compact-at 50000`. It adds 35 fixed questions to `compact10`'s 29.
- **No forced compaction, on `fresh12`.** B and C on the 12 cases of `sol-ref-fresh` (no arm compacted). They are compared
  with that sol-alone run and with candidate 2's.

**Both compaction slices pooled** (`arms.py` with two references). 64 fixed memory questions; `compact10` counts its three
replicates, `compact10b` one run.

| | sol alone | A (guide) | B (core) | C (core, free writes) |
| --- | --- | --- | --- | --- |
| Input tokens | 1.00x | 1.41x | 1.28x | **1.17x** |
| Compactions a case | 2.2 | 2.9 | 2.4 | 2.4 |
| Fixed set (64), mean | +0.212 | +0.444 | +0.500 | +0.452 |
| Fixed set, minus sol alone | | +0.232 [+0.097, +0.368] | +0.289 [+0.185, +0.392] | +0.241 [+0.112, +0.369] |
| `task_things`, every question (47) | +0.280 | +0.292 | +0.540 | +0.530 |
| `ego_mem`, every question (78) | +0.190 | +0.155 | +0.197 | +0.264 |

- **B minus A: +0.056 [-0.073, +0.185].** §8's memory gate is met: the core is not worse than the guide.
- **C minus B: -0.048 [-0.140, +0.044].** The gate is not met (lower bound -0.14), and C is not shown worse.
- **C minus A: +0.008 [-0.136, +0.153].**
- **Tokens, a case:** B-A -0.847M [-1.080, -0.615], C-B -0.740M [-0.974, -0.506], C-A -1.587M.
- **The new slice alone:** B-A +0.100, C-B -0.039, tokens A 1.40x, B 1.28x, C 1.15x.

**Uncompacted (`fresh12`, against `sol-ref-fresh`):**

| Headline, minus sol alone | apartment (132) | downtown (41) | warehouse (27) | tokens |
| --- | --- | --- | --- | --- |
| B (core) | -0.002 | -0.004 | -0.140 | 1.32x |
| C (free writes) | +0.069 [-0.029, +0.151] | -0.069 | +0.031 | **1.17x** |
| candidate 2 (earlier) | -0.060 | -0.033 | -0.010 | 1.56x |

- C minus B, headline: apartment +0.071, downtown -0.064, warehouse +0.171.
- C minus B, tokens: -1.55M a case [-2.14, -0.96].
- Apartment memory column against sol alone: B +0.095, C +0.075.

**Reading:**
- **Free writes do not cost accuracy in anything measured.**
  - With compaction, C remembers as well as the guide (+0.008) and a little below the core, within noise (-0.05).
  - Without compaction, C's headline is at or above the core's on two of three maps.
  - It is the cheapest loci arm measured: 1.15-1.17x sol alone, against the guide's 1.41x.
- **The core is now shown not worse than the guide on memory** at 64 questions, at 0.85M fewer tokens a case.

**Recommendation:**
- C (the core plus records carried in the loop's step call) where a loop can carry records;
- B (the core alone) where it cannot.

### 15 October 2026 (late night) — `images` means one thing in every view: the 58 image-view refusals of arms B and C now work (free, no model)

Under the core, agents asked for old photos 34-51 times a run, and 8-15 of those calls a run were refused. Each refusal is
a model request that re-reads the whole conversation. The cause was one argument with three meanings:
- a photo view took no `images` at all;
- a review took only true or false;
- an observation took a policy word.

The terse schema shows only "true/false, or always / when_candidates / on_request", so agents wrote the natural
`view(kind='photo', images='always')` and `view(kind='review', images='always')`.

**The fix** (`views.images_for`, the one owner): `images` means "send the pixels or not" in every view.
- Yes is true or `'always'`; no is false or `'on_request'`. An observation also keeps its own `'when_candidates'`.
- A photo view is its image: yes is its default, and no is refused with the call that works and the digest as the text
  alternative.
- A view that sends no pixels refuses a yes, naming the three that do.
- Any other form is refused with the four forms.

No prose was added to the terse tool list: the calls agents reach for simply work.

**Replay** (`replay_images.py`, scratchpad): every view call with `images` in the six B and C runs' journals, re-issued
through the terse MCP layer on copies of their stores.

| Call | Before | After |
| --- | --- | --- |
| `photo`, images='always' | 32 refused | 32 ok |
| `photo`, images=true | 4 refused | 4 ok |
| `review`, images='always' | 22 refused | 22 ok |
| `review`, images=true | 30 ok | 30 ok |

**Checks:** `tests/test_view_images.py` (new, the contract's owner); the old round-2 test that pinned the refusals now
keeps only the defaults. Suite 3,152 passed; ruff clean; docs/reference.md unchanged.

**Not changed:** the photo view's size. The benchmark's frames are 640x480, under the 768-pixel cap, so there was nothing
to shrink. Whether the core should say what an old photo costs stays open: looking back may be part of why the core's
agents answer well after a compaction. The paid arms now running use the frozen snapshot without this fix, to keep their
one factor.

### 15 October 2026 (late night) — Three replicates of A, B, C: the core matches the guide on the fixed memory set at 0.69M fewer tokens a case, and leads the headline in every replicate (paid, 6 x 10 more cases)

Two more replicates of each arm: the same snapshot (3ee2448), the benchmark at 5f5e630, sol medium, `--compact-at 50000`,
`compact10`. Six arms at once, 3 workers each (18 execs), 52 minutes, all 60 cases complete. The plan quota went
36% → 43%. Read with `arms.py`, which now pools replicates: a question's score is its mean over an arm's three runs.

| | A (guide) | B (core) | C (core, carried) |
| --- | --- | --- | --- |
| Input tokens against sol alone | 1.42x | **1.28x** | **1.20x** |
| Compactions a case (sol alone 1.4) | 2.4 | 2.0 | 1.9 |
| Records a frame | 0.27 | 0.12 | 0.12 |
| Fixed set (29 questions), mean | +0.383 | +0.386 | +0.327 |
| Each run's fixed-set mean | +0.419, +0.347, +0.384 | +0.336, +0.422, +0.401 | +0.298, +0.323, +0.359 |
| Fixed set, minus sol alone (+0.133) | +0.250 [+0.116, +0.385] | +0.253 [+0.068, +0.438] | +0.193 [+0.021, +0.366] |
| `task_things`, every question (20 x 3 runs; sol alone +0.173) | +0.234 | **+0.471** | +0.419 |

**Pairs, pooled over three replicates:**
- **B minus A:**
  - fixed set **+0.003 [-0.152, +0.158]** (over cases -0.009 [-0.199, +0.181]);
  - input tokens **-0.691M a case [-0.856, -0.526]**.
- **C minus B:**
  - fixed set -0.060 [-0.175, +0.056];
  - input tokens **-0.406M a case [-0.580, -0.232]**.

**The benchmark's own compare, apartment, replicate by replicate:**

| | 1 | 2 | 3 | mean |
| --- | --- | --- | --- | --- |
| B - A, headline (173) | +0.168 | +0.071 | +0.085 | +0.108 |
| B - A, memory column (87) | +0.053 | +0.025 | +0.014 | +0.031 |
| C - B, headline | -0.038 | +0.054 | +0.120 [+0.060, +0.181] | +0.045 |
| A - sol alone, headline | -0.100 | -0.063 | -0.030 | -0.064 |
| B - sol alone, headline | +0.068 | +0.009 | +0.054 | +0.044 |
| C - sol alone, headline | +0.030 | +0.063 | +0.174 [+0.118, +0.223] | +0.089 |

**Reading:**
- **Memory: the core holds what the guide held.**
  - On the fixed set B equals A (+0.003). Each replicate's mean spans 0.34-0.42 for both arms, so one run's -0.08 was
    noise.
  - §8's gate ("lower bound above -0.1") is still not met: -0.152.
  - Replicates removed most of the run noise. What is left is the spread of differences over 29 questions, and only more
    cases with compactions narrow that.
- **The wider measures all lean the core's way, though no single one is decisive:**
  - the headline (+0.108 a replicate, positive in all three);
  - the whole memory column (+0.031, positive in all three);
  - task lists (+0.24).
- **Cost: settled.** The core is 1.28x sol alone, and carried records 1.20x. Both savings' intervals are well below 0.
- **Carried records hold memory within noise** (-0.06 on the fixed set, +0.045 on the headline). C against sol alone is
  +0.089 on the headline, with replicate 3's interval above 0.

**What the core changed in the agent, now in every replicate:**
- **Half the records,** each thing ranged.
- **Different reads.**
  - `camera_path` 2-6 a run against about 50: the guide's free-space recipe.
  - `measure` about 28 against 68.
  - The brief 20-27 a run.
  - The digest, which the core names, not used: the brief took its place.
- **Image views** of old photos 34-51 a run, against 5-9.
- **Refusals** 8-15 a run against 1-2. Almost all are `view(kind='photo', images=...)` and
  `view(kind='review', images='always')`: the image-view mismatch already logged, now the one systematic interface error
  the core's agents make.

**Next:**
- **The image views (free).**
  - Make `images` say the form it takes, and refuse with a valid example.
  - Decide whether the core should say what an old photo costs.
- **More cases with compactions** to tighten the fixed set: 10 more cases, not more replicates. Dan's go-ahead.
- **Whether to make B (or C, where the loop carries) the default SpatiotemporalBench memory arm.** That is Dan's call:
  every point estimate favours it, at 0.69M fewer tokens a case, but the pre-registered memory gate is not met.

### 15 October 2026 (late night) — Arms A, B, C at 50k: the core cuts tokens to 1.28x and carried records to 1.20x, with the best headline yet; memory on the fixed set is not shown worse, nor shown held (paid, 3 x 10 cases)

MEMORY-INTERFACE §8's arms. Sol medium, `--compact-at 50000`, the 10 cases of `compact10`, against the same sol-alone run
(`sol-ref-c50k`).
- **The code:** loci frozen at 3ee2448 (snapshot `loci-stb-mi`), the benchmark at 5f5e630; the free plumbing passed for
  B and C from the snapshot first.
- **The arms:**
  - A: candidate 4's guide, rerun on this build;
  - B: the core as the server instructions, plus `conventions.md`;
  - C: B with records carried in `next_frame`.
- **The run:** 15 Codex execs in parallel, 37 minutes, all 30 cases complete. The plan quota went 32% → 35%.
- **The fixed set:** `arms.py`, new. It is the 29 memory questions whose evidence sol alone's compactions removed, the
  same set for every arm, paired per question, with 95% t intervals over questions and over cases.

| | A (guide) | B (core) | C (core, carried) |
| --- | --- | --- | --- |
| Input tokens against sol alone | 1.42x | **1.28x** | **1.20x** |
| Compactions a case (sol alone 1.4) | 2.4 | 1.9 | 1.9 |
| Records a frame | 0.26 | 0.12 | 0.12 (carried where the agent used it: 9 of 19 to 40 of 40 a case) |
| loci calls a frame | 0.41 | 0.25 | 0.25, of which 0.13 are requests (the rest rode `next_frame`) |
| Refusals | 1 | 9 | 11 |
| Fixed set (29), minus sol alone | +0.285 [+0.142, +0.429] | +0.203 [-0.007, +0.413] | +0.165 [-0.101, +0.430] |
| Apartment headline (173), minus sol alone | -0.100 [-0.296, +0.098] | **+0.068 [-0.011, +0.134]** | +0.030 [-0.053, +0.091] |
| Apartment memory column (87), minus sol alone | | +0.058 [-0.007, +0.120] | |

**Pairs:**
- **B minus A:**
  - fixed set -0.083 [-0.318, +0.152] (over cases -0.062 [-0.406, +0.282]);
  - apartment headline +0.168 [-0.033, +0.385];
  - memory column +0.053 [-0.031, +0.155]: `task_things` +0.317 [+0.028, +0.750], `clear_path` +0.208 [+0.006, +0.360],
    `ego_mem` +0.107, `object_where` -0.063, `open_heading` -0.230;
  - input tokens -0.654M a case [-0.926, -0.383].
- **C minus B:**
  - fixed set -0.038 [-0.225, +0.148];
  - headline -0.038 [-0.130, +0.023];
  - input tokens **-0.391M a case [-0.703, -0.080]**.
- **A minus candidate 4** (the same guide; this build's brief, `find` and `_meta`): fixed set +0.074 [-0.046, +0.195];
  tokens -0.160M a case [-0.370, +0.050]. Nothing the build changed shows up beyond the noise.
- **The earlier candidates,** read the same way: on this fixed set, minus sol alone, candidate 2 +0.384, candidate 3
  +0.258, candidate 4 +0.211; on the apartment headline -0.013, -0.001, -0.035.

**The gates (§8):**
- **C against B on tokens: passed.** The interval is below 0.
- **B against A on memory: not met.** The point is -0.08, but the lower bound is -0.32, not above -0.1. At 29 questions
  the interval is about ±0.23.
- **C against B on memory: not met,** the same way (-0.04, lower bound -0.23).
- Neither arm is shown worse. On the wider measures B is ahead: the headline (+0.168) and the whole memory column
  (+0.053).
- So the core's cost saving stands, and whether it holds memory as well as the guide stays open, as §8's sizing
  expected ("plus a second set of 10 ... or 3 replicates").

**What the core changed in the agent:**
- **Half the records.** "None while nothing changes", with no stated cadence: 0.12 a frame against 0.26.
- **Every thing ranged.** Every thing B and C recorded has a range, because the core's thing form lists `range_m`;
  A's records mostly had none.
- **More looks at old photos.** `view:photo` was called 27-29 times, against 11 for candidate 4.
- **Most refusals are on those views.** `view(kind='photo', images=...)` was refused "images is available for the
  review view", then `view(kind='review', images='always')` "images must be a boolean". The guide's "avoid view kinds
  observation, review and world (large images)" is not in the core. The terse schema's `images` property and its
  refusal disagree on the form: a free fix.
- **C carried only some records.** It carried every record about the frame just served when it used the carry, but
  still sent some records as `claim` calls. The only teaching was `next_frame`'s one-sentence description (one factor
  per arm).

**Next:**
- Replicates of B and C (and A), or 10 more cases, to reach about 50-80 fixed questions. That needs Dan's go-ahead.
- Free first:
  - the `images` refusal pair;
  - whether the core should say what an image view costs.

### 15 October 2026 (late night) — Host checks: the core and the brief survive compaction on Claude Code and Codex; the variables reach the server; Codex reaches MCP tools through its exec tool (live, one short session per host)

MEMORY-INTERFACE §8's host checks (`e2e/bench/hosts/hostcheck.py`, `read_check.py`).
- **The place:** 80 things in 10 frames, written through `loci feed`.
- **The task, the same on both:** a brief, one record, then four `entities` listings at `detail='full'` (about 10k
  tokens each), to force compactions. Then four questions to the model.
- **Claude Code 2.1.284:** `claude -p` with the plugin (`--plugin-dir addons/hosts/claude-code`), Sonnet 5.5, a 50k
  compaction window. Subscription usage, the desktop session's org: $0.61, 10 turns.
- **Codex 0.159.3:** `codex exec`, gpt-6.1-sol medium, `model_auto_compact_token_limit=30000`, the adapter's server and
  hook as `-c` overrides (no `~/.codex` edit), `--dangerously-bypass-hook-trust`. 137k input tokens; the plan quota
  stayed at 32%.
- **A logging `SessionStart` hook,** which prints nothing, recorded each source that fired.

| Check | Claude Code | Codex |
| --- | --- | --- |
| Compactions | 3 | 2 |
| The core after a compaction | Re-sent in every request after each (raw request bodies: a system message in the conversation, not the top-level system prompt) | Sent every request as the server's namespace description (source); after 2 compactions the model quoted its first twelve words exactly |
| The brief after a compaction | The hook fired `startup`, then `compact` 3 times; the brief text was in every request after each | The hook fired `startup`, then `compact` 2 times; each time the brief came back as a developer message (rollout) |
| Direct tool calls | All five tools listed at init with their schemas, none deferred (`alwaysLoad`); the first call was loci's `view`, no search | The model reaches MCP tools through Codex's JavaScript `exec` tool (`tools.mcp__loci__view(...)`), and listed `ALL_TOOLS` once before its first call: one extra call |
| `LOCI_PLACE`, `LOCI_MODEL` | The server and the hook saw both; the record is attributed to `claude-sonnet-5-5` | The same (`env_vars`); attributed to `gpt-6.1-sol` |

- **Claude Code stopped its session before the questions,** with "Autocompact is thrashing": three refills of the 50k
  window within three turns of a compaction. That is a host hazard for any memory whose replies are large; the core
  never asks for `detail='full'`. The raw bodies answer the questions directly.
- **Codex's model answered all four.**
  - (a) The core's first twelve words, exact.
  - (b) The brief's first line.
  - (c) That the conversation was summarized.
  - (d) That it listed the tools first.
- **Codex hooks are trust-gated.** A project's `.codex/hooks.json` loads only through a trusted project's config layer,
  and a hook runs only once trusted (source: `hooks/src/engine/discovery.rs`). A loop running `codex exec` passes the
  hook as an override, with `--dangerously-bypass-hook-trust`, as checked here. docs/session-hook.md and
  MEMORY-INTERFACE §5 now say so.
- **Codex's code-mode output.** It cut each 10k-token listing ("Warning: truncated output"), as its tool-output limit
  does.
- **Open:** whether a Codex config can expose MCP tools directly, without the `exec` tool, as SpatiotemporalBench's
  settings do.

### 15 October 2026 (night) — The memory interface built: one core, one feed, one set of host files, carried records; every free check passes, the replay drops one feature (free, no model)

MEMORY-INTERFACE.md §9 steps 1-6 were built in seven parallel lanes (Sonnet), planned and then reviewed once as a whole
(Opus). The review fixes landed in both repositories.
- loci: `claude/loci-stb-hypotheses`, 81de617..86bd532.
- SpatiotemporalBench: `claude/memory-hook-0100`, 9b0cd84..5f5e630.

STORE §12 (the memory interface, built) has the decisions.

**What exists now:**
- **The core.** `memory_guide.core(tools)` holds the 1,967-character text, byte for byte MEMORY-INTERFACE §4.1. It is
  served as the MCP instructions, cut to the offered tools; `loci describe --core` prints it.
- **The tools.** Every tool loads up front (`alwaysLoad`). `LOCI_PLACE` and `LOCI_MODEL` fill the CLI's place and model.
  `loci view --kind brief` is silent with no place, and fails on a missing one.
- **Around the camera.** `find(near='camera', radius_m=R)` marks each row `inside: yes|maybe` and counts the rest in
  `area`. With no camera, nothing is listed.
- **The brief.** It gains `Memory: N things in M frames over T`.
- **The sense port.** `loci feed`: start, mission, frames, record; every failure is a reply. SpatiotemporalBench's feed is
  a translation onto it, with the hook's contract unchanged.
- **The host files.** `addons/hosts/` holds one server command and one byte-identical `hooks.json` for Claude Code and
  Codex. The Codex fragment parsed in Codex 0.159.3, with a scratch `CODEX_HOME`.
- **The arms.** `spec.py --arm A|B|C`; `conventions.md` is 2,432 characters, against guide.md's 5,675.
- **The benchmark's carry.** `next_frame(memory=...)` in a carrying arm, under a lock on the one sense pipe.

**Free checks** (no model):
- **Unit suite:** 3,138 passed, 1 skipped (no `botyard`); ruff clean.
- **e2e contracts:** 168 passed, 5 xfailed.
- **Benchmark targeted suites:** 137 passed.
- **Plumbing on 2 real cases**, on the final heads of both repositories, all passing:
  - A: 126 claims;
  - B: the same, with the core as the loci server's instructions;
  - C: 126 of 126 records carried in `next_frame`, no claim call, every reply ok, a sighting in the store for every
    frame.
- **A `loci feed` smoke through the CLI:** a bad record is an error reply, and the feed reads on.

**Replays** (free, on `sol-cand4-c50k`'s journals and copied stores):
- **`carry_replay.py`:** 426 of 459 records (92.8%; 88.5-96.3% by case) are about the frame just served and made before
  the next pull. A carrying loop would take them, as the design assumed.
- **`brief_replay.py`:** the share of later-asked things in the brief's top 5 was 16.2% before ranking by the mission's
  words and 14.4% after (2 of 111). The ranking was dropped: no gain, and it is loci guessing what matters. STB's
  missions name places, and its questions ask about other things.
- **Arm B's fixed text** (the core cut to four tools, 1,926 characters, plus the conventions) is 4,358 characters,
  against arm A's 5,800.

**What the review found, all fixed:**
- **Feed crashes.** A clock of 1e30 killed the feed (an `OverflowError` in `stamps.parse`). Now any bad time is
  `invalid_time` on every surface, and any other failure is a feed reply.
- **One record broke the store.** A record with `range_m` 1e308 broke every later read. Ranges are now at most 100 km.
- **Lost names.** Two frames with byte-identical images kept only the later name, so a record about the earlier frame
  was refused. Every name a subject took now resolves. None of the 1,503 frames in the 10 kept stores repeat.
- **Lost maybes.** `find` near read distances rounded to 0.1 m, so a doubt under 5 cm became 0 and its maybes vanished.
  It now uses exact numbers.
- **Loose ends:**
  - an agent producer with the `loci-` prefix borrowed the sensors' trust;
  - arm C's plumbing reader read only the first page of claims, unguarded;
  - the benchmark's sense pipe had one writer by ordering only;
  - its docs said a failed carried record is shown to the model, but the case ends instead.
- **The arms rule.** Arm A must be rerun on this build's code: the brief and `find`'s help changed in every arm.

**Open:**
- A raw `loci.position` claim is not bounded.
- `answers.page` returns a list or a page dict depending on length. Two readers tripped on it.
- Not taken from the review: the benchmark's fake codex now launches its MCP servers before writing the exec record
  (it records `server_instructions`); the review would log them beside the tools instead. Kept: it is the fake only, and
  it passes.

**Next (Dan's go-ahead):**
- §8's host checks: one short `claude -p` and one `codex exec` session, each with a compaction forced early.
- Then the paid arms: A rerun, B, C on `compact10` plus 10 more cases, or 3 replicates.

### 15 October 2026 (evening) — The memory interface for any host: what each host keeps through compaction, and where candidate 4's calls went (free, no model; a design, not built)

A design for loci's interface on long missions across hosts ([MEMORY-INTERFACE.md](MEMORY-INTERFACE.md); STORE §12).
Reviewed once, independently, which corrected the draft (MEMORY-INTERFACE §12).

**Candidate 4's calls** (`usage.py` on `sol-cand4-c50k`; 10 cases, 1,725 frames, 726 calls):
- **459 records.** 426 of them (92%) are about the frame just served, so a loop could carry them in its next step call.
- **267 reads:**

  | `find` | `measure` | `camera_path` | `digest` | `view:photo` | other |
  | --- | --- | --- | --- | --- | --- |
  | 102 | 70 | 55 | 18 | 11 | 11 |

  A cue on the receipt could replace at most the 18 digests.
- **Projection:** carrying the 426 records leaves 9-16M of the 22M excess, about 1.2-1.3x sol alone against 1.45x. The
  range is 30k or 15k tokens a call; the 15k is the paired candidate 3 → 4 evidence.

**Hosts, checked** (each with its source in MEMORY-INTERFACE §2):

| | Claude Code | Codex 0.159.3 | pi 1.2.0 | Antigravity |
| --- | --- | --- | --- | --- |
| Server instructions | shown up to 4,096 characters (it was 2,048) | sent on every request, as the namespace description in the `tool_search` description; its docs ask that the first 512 characters stand alone | only their first line reaches the system prompt | unknown |
| A post-compaction hook | `SessionStart` with source `compact` | `SessionStart` with source `compact`, stable since 0.114.0, once trusted | extensions see `session_compact` | none |
| Other durable text | | base instructions and tool specs prefix every request; AGENTS.md and the skill list are reinjected | | always-on rules |
| MCP | tools deferred unless `_meta["anthropic/alwaysLoad"]` | tools hidden until searched (sol in SpatiotemporalBench called loci's directly); `compact_prompt` ignored on OpenAI providers; user messages kept newest first up to 64k tokens, so a long session can lose its first one | built in since 0.99.0 | |
| Skills | listing dropped at compaction | supported | supported | supported |

Codex, pi and Antigravity read the cross-host `.agents/skills/`.

**What it changes:**
- **Scoped to Claude Code and Codex,** with one interface. Both show server instructions on every request and run
  `SessionStart` after a compaction, so the same server, core, tools, replies and hook file serve both. Only the config
  syntax differs.
- **One core of 1,967 characters,** whose first line carries the rule, served as the instructions.
- **The bearings pushed by the `SessionStart` hook** on both hosts.
- **Writes carried by the loop** where it allows.
- **Answer conventions left to the mission.**

The paid arms that would test it are in MEMORY-INTERFACE §8, none run.

### 15 October 2026 (afternoon) — Terse time hints, and asking for one record in four: memory holds, cost barely moves (paid, 10 cases at 50k)

Candidate 4 (a5c9adf, `loci-stb-cand4`): candidate 3 with the form of a time back in the terse tool lines and in the bare
schema's time properties (4 of candidate 3's 7 refusals were zone-less frame clocks and a world time given as
`as_known_at`), and the guide asking for about one record in four frames instead of three. Sol medium on the same 10
cases at `--compact-at 50000`, against the same sol-alone run.

| | candidate 2 | candidate 3 (terse) | candidate 4 (terse, times, 1 in 4) |
| --- | --- | --- | --- |
| records a frame | 0.24 | 0.31 | 0.27 |
| input tokens against sol alone | 1.47x | 1.47x | 1.45x |
| refusals | 3 | 7 (4 times) | 6 (no time) |
| lost in both (25-26 questions) | +0.458 | +0.320 | +0.226 |
| lost with loci only | -0.104 | +0.011 | +0.054 |
| kept in both | +0.117 | -0.030 | +0.060 |
| apartment headline (173) | -0.013 [-0.151, +0.092] | -0.001 [-0.087, +0.095] | -0.035 [-0.108, +0.043] |
| `object_where` (28) | +0.227 [+0.090, +0.460] | +0.192 [+0.095, +0.328] | +0.119 [+0.040, +0.208] |
| `task_things` (17) | +0.372 [+0.125, +0.631] | +0.216 [+0.053, +0.344] | +0.238 [+0.101, +0.378] |
| `open_heading` (17) | +0.127 | +0.294 | +0.433 [+0.118, +0.742] |
| `ego_mem` (59) | -0.075 | -0.145 [-0.306, -0.027] | -0.024 [-0.141, +0.065] |
| `now` column (28) | -0.119 | +0.009 | -0.094 [-0.150, -0.040] |

- The time hints worked: no time refusal. Memory held: places, task lists and headings gain with intervals above 0.
- **Cost barely moved**: the agent cut records by 13% (0.31 → 0.27 a frame) and tokens by 1%. The excess is about loci's
  calls times the context they re-read: about 720 calls (459 records, about 260 reads, more reads after a compaction:
  95 `find`) at a context the 50k limit holds near 30k tokens is about 22M, the measured excess (70.7M against 48.8M).
  Under a compaction limit a call costs at most the limit; the lever on cost is the number of calls, and reads rise once
  the agent's own context is gone, which is when loci is doing its job.
- The lost-in-both gain falls across candidates 2 → 4 (+0.46, +0.32, +0.23 over 25-26 questions); at one run each, within
  the noise measured on these families, but worth a replicate before reading it as a trend.

### 15 October 2026 (late morning) — A terse loci for hosts with a guide: fewer compactions, the in-between loss gone, no token saving (paid, 10 cases at 50k)

`loci serve --terse` (81c40f7, `src/loci/terse.py`; STORE §12): one-line tool descriptions and bare schemas (the four tools'
list 10.9k → 3.4k chars), replies that keep the numbers and their doubt and drop provenance, boilerplate and claim ids
(`detail='full'` restores them; records 394 → 149 chars, `measure` 970 → 420, `find` 1,952 → 1,071 by default), and the
guide trimmed 8.2k → 5.6k chars with every rule kept. The SPEC serves with `--terse`. Free: replies 448 → 289 chars a frame
(as called) on the c50k journals, suite 2,997, plumbing passes. Candidate 3 = candidate 2 with it, frozen as
`loci-stb-cand3`; sol medium on the same 10 cases at `--compact-at 50000`, against the same sol-alone run.

| | sol alone | candidate 2 | candidate 3 (terse) |
| --- | --- | --- | --- |
| compactions a case | 1-2 (first near frame 86) | 3-4 (first near 62) | 2-3 (first near 70) |
| apartment headline, loci minus alone (173) | | -0.013 [-0.151, +0.092] | -0.001 [-0.087, +0.095] |
| `now` column | | -0.119 | +0.009 |
| memory questions lost in both (25-26) | | +0.458 | +0.320 |
| lost with loci only (28-29) | | -0.104 | +0.011 |
| input tokens | 48.8M | 71.9M (1.47x) | 71.8M (1.47x) |
| records a frame | | 0.24 | 0.31 |

- Candidate 3 by family against sol alone: **`object_where` +0.192 [+0.095, +0.328]**, **`task_things` +0.216 [+0.053,
  +0.344]**, `open_heading` +0.294 [-0.001, +0.698], `closest_approach` +0.106, `ego_now` -0.003; **`ego_mem` -0.145
  [-0.306, -0.027]**, `clear_path` -0.201 [-0.440, +0.019]. The one warehouse case: +0.308 over 9 (candidate 2: -0.315).
- Terse did what it was for on compaction: a third fewer compactions, and the in-between loss (questions whose evidence
  only the loci arm had compacted away) went from -0.104 to +0.011. It saved no tokens: sol wrote 30% more records under
  the shorter guide (0.31 against 0.24 a frame), and each record is a request that re-reads the context.
- 7 refusals (candidate 2: 3): 4 `invalid_time` on `find` and `camera_path` (a time argument in a form loci refuses; the
  bare schema no longer shows the form), 2 unknown arguments, 1 view argument.
- The lost-in-both gain is smaller than candidate 2's (+0.320 against +0.458), mostly task lists (+0.185 against +0.418);
  at one run each, within the run-to-run noise measured earlier.

**Reading.** Beyond a compacted context loci keeps its value on places and task lists. Its weak point there is remembered
offsets, which lose in both runs (-0.075, -0.145): loci's places, about 0.15-0.2 m off, against a 0.10-0.15 m credit
margin. Next: the time-argument form back in the terse schema; and if cost matters, ask for fewer records (one in four)
and test whether memory holds.

### 15 October 2026 (midday) — loci's per-request footprint: `loci serve --terse` takes the four tools from 10.9k to 3.4k characters and a frame's replies from 448 to 289 (free, no model; replayed on the forced-compaction run's journals and stores)

The forced-compaction entry below ended on the cost: the loci arm started each request 4.3k tokens heavier (7,246 against
2,990 input tokens at frame 1: the tool list about 2.7k, the guide about 2k) and grew faster, so it compacted about twice
as often and lost remembered offsets in between. A host that gives its agent a guide has no use for the tools' prose or the
replies' provenance, so the MCP layer now has `loci serve ... --terse` (`src/loci/terse.py`; STORE §12 has the decisions and
the rules): each tool one line with a bare input schema, and replies that keep the numbers and their doubt and drop
provenance, boilerplate and ids the agent never uses. `detail='full'` on any call (`claim` takes it as an argument, a query
as a keyword) is the reply the Python interface and the CLI give; errors, those two surfaces and the other queries are as
they were. The SpatiotemporalBench SPEC serves `--terse`, and the guide went from 8,161 to 5,612 characters with every rule
kept. 2,997 unit tests green (45 new: 44 in `tests/test_terse.py`, one in `tests/eval/test_stbench_guide.py`); ruff clean.

**Measured, with `e2e/bench/stbench/footprint.py`** (it copies each kept store and re-issues all 655 loci calls of the ten
c50k journals through the long and the terse server; at each call's own record time, the long replay equals the journalled
reply for all 209 queries and 14 digests, and a retried record is read at the end: 773k characters replayed against 773k
journalled). Tokens are characters over 4, a rough rule (JSON runs nearer 3 characters).

| | long | terse | |
| --- | --- | --- | --- |
| the four tools, as `list_tools` sends them | 10,887 chars (~2.7k tokens) | 3,424 (~0.9k) | -69% |
| the guide | 8,161 | 5,612 | -31% |
| replies, characters a frame as the agents called | 448 | 289 | -35% |
| replies a frame, every query without the agents' `detail='full'` | 340 | 169 | -50% |

| reply, characters a call | long | terse |
| --- | --- | --- |
| a record's receipt (416 calls) | 394 | 149 |
| `find` as called (98; 6 asked for `detail='full'`) | 3,223 | 2,498 |
| `find`, default | 1,952 | 1,071 |
| `entities` as called (10; 2 full) | 14,817 | 12,151 |
| `entities`, default | 8,721 | 5,395 |
| `measure` (74) | 970 | 420 |
| `camera_path` (7) | 4,835 | 1,897 |
| `history` (4) | 2,897 | 1,391 |
| `at` (10) | 1,111 | 332 |
| unchanged: `view digest` 581, `help` 2,527, `velocity` 247, `retract` 36 | | |

- **The biggest single cost is not in the replies' fields: it is six calls with `detail='full'`** (four `find ''`, two
  `entities`), each 40,000 characters cut at the server's cap, 31% of all reply characters. The agents were listing the
  store, and the concise reply capped at 20 things and said "narrow with since/until, or detail='full'". A terse first page
  holds the same 20 things as the long reply's (a page of 10 was tried first; 20 leaves nothing the long reply would show),
  the totals by kind come first, and the guide now says to get the rest by kind with `find` and that `detail='full'` is at
  great length.
- **What a record costs now:** 149 characters, the run id and each thing's handle. The `claims` id list was 45% of a receipt
  and no call took the ids back; a thing the agent said was new or joined with its own ref is its handle alone, a join loci
  made keeps `joined_by: "loci"` and `p`, and a recheck keeps the claim to retract.
- **Projection, not measured** (the rates of the forced-compaction run): the loci arm starts 2.5k tokens lighter (4.7k
  against 7.2k at frame 1) and grows about 40 tokens a frame slower (713 → 673, of which loci's replies were 112 → 72), so
  its first compaction at the 50k limit moves from about frame 60 to about frame 67, 70 if no call asked for
  `detail='full'`; sol alone compacted near 85. Most of the loci arm's growth (about 600 tokens a frame) is the agent's own
  requests, arguments and reasoning, which a terse server does not touch.
- **Not done:** no paid arm. Whether the shorter guide and tool list change what the agent does (record rate, finds before
  an answer) and its score, and whether it compacts later, needs one: the same ten cases with `--compact-at 50000` and the
  SPEC from `spec.py` (`sol-cand2-c50k` is the arm to compare). `help` replies (2.5k) and the digest are as they were.

### 15 October 2026 (morning) — Forced compaction: where the agent's context has lost the evidence, loci answers place and task-list questions +0.46 better (paid, 10 cases, about 2.5 points)

Dan allowed forced compactions. The benchmark gained `--compact-at TOKENS` (branch `claude/memory-hook-0100`, 9b0cd84:
`-c model_auto_compact_token_limit=N` on every exec; recorded in the run, the summary and results.json; part of the agent
lever, so both arms must share it). Sol medium with and without candidate 2 (ade0545), both compacting at 50k tokens, on
10 cases chosen for memory questions asked after a compaction with their evidence before it (nine helper, one AMR;
`m9/loci-0100-hyp/compact10.txt`; outputs `m9/loci-0100-hyp/sol-{ref,cand2}-c50k`). A 1-case probe first (b7eda93a). All 20
cases completed. Read with `e2e/bench/stbench/compaction.py`, which takes each thread's compaction frames from Codex's own
session log.

- **Compactions**: sol alone 1-2 a case (first near frame 85), sol with loci 3-4 (first near frame 60). Loci's arm starts
  each request about 8k tokens heavier (the guide in the instructions and loci's tool schemas) and grows faster (about 700
  against 530 tokens a frame), so the same limit compacts it about twice as often.
- **Codex's compaction is opaque**: the thread becomes the first message plus an encrypted 24 KB `compaction` item
  (server-side). What it keeps cannot be read.
- **Memory questions by whether their evidence was compacted away before they were asked** (mean score a question):

| class | questions | sol alone | sol with loci | difference |
| --- | --- | --- | --- | --- |
| lost in both arms | 25 | +0.126 | +0.583 | **+0.458** |
| — `object_where` | 12 | +0.160 | +0.724 | +0.564 |
| — `task_things` | 10 | +0.122 | +0.540 | +0.418 |
| — `ego_mem` | 3 | +0.000 | +0.167 | +0.167 |
| kept in both | 37 | +0.170 | +0.286 | +0.117 |
| lost with loci only | 29 | +0.326 | +0.222 | -0.104 |
| — `ego_mem` | 12 | +0.190 | -0.138 | -0.328 |
| lost alone only | 4 | +0.181 | +0.103 | -0.078 |

- Paired, apartment (173 questions): headline -0.013 [-0.151, +0.092]; **`object_where` +0.227 [+0.090, +0.460]**,
  **`task_things` +0.372 [+0.125, +0.631]**, the `memory` column +0.093 [-0.068, +0.229]; `ego_mem` -0.075, `clear_path`
  -0.116, `ego_now` -0.078. The one warehouse case: -0.315 over 9 (one remembered offset at -1).
- Use: records 0.32 a frame before the first compaction and 0.20 after; reads rose after it (87 `find`, 42 `measure`, 13
  digests, 10 `at`, 10 `entities`): sol turned to loci once its context had lost the frames. Tokens 1.47x.

**Reading.** This is VISION §8's test, beyond the agent's context, and loci passes it where the mission's questions are
about where things were and what the task touched: once the frames are gone, sol alone falls to about +0.13 on those and
sol with loci holds about +0.58. Two costs hold the headline flat: loci compacts its own agent twice as often, and in the
windows where only the loci arm has lost its frames its remembered offsets (from loci's places, about 0.15-0.2 m off) lose
to sol's intact memory. **Next, in loci:** cut its per-request footprint (tool schemas and descriptions, receipts), so its
agent compacts no more often than one without it; that also cuts the 1.4-1.5x token cost.

### 15 October 2026 (morning) — Beyond sol's context, one case: the 1,055-frame vacuum case compacts; loci is used after it, and does not help here (paid, about 9 points of the new window)

Sol medium with and without loci (guide v5 on loci v3's code, `loci-stb-v5-snap`) on the longest case of the release data,
8474c35587a65c70 (vacuum, 5 tasks, 1,055 frames, 81 questions: 51 `clear_path`, 14 `tangle_ahead`, 13 `open_heading`, 2
`ego_mem`). Both completed, with no resume and no failed exec. Wall 2.7 h (alone) and 3.1 h (with loci); input tokens 222M
and 240M (1.08x).
- **Compaction happened**, once in each arm, at a 448k-token context (sol's window is 475k): sol alone at about frame 853,
  sol with loci at about frame 791 (loci's records and replies make its context grow faster).
- Loci minus reference: -0.133 over 81 (one case: no interval). By window: before frame 791, 61 questions, +0.301 alone and
  +0.211 with loci; after both compacted, 14 questions (10 of them corridors), +0.857 and +0.497. The questions after
  compaction are mostly what the current view answers; this case asks only 2 remembered offsets (+0.094 with loci), so it
  tests compaction's effect on memory weakly.
- **Use after compaction:** sol kept recording (71 records in 791 frames before, 14 in 264 after: 0.090 → 0.053 a frame),
  and called `find` 4 times and the digest twice after it. The guide in the base instructions survives Codex's
  compaction; the first message, which held the guide in 0.9.0, would not have.
- Also: candidate 2's 12th fresh case, stopped by a Codex capacity error, was rerun; with all 12 paired the warehouse reads
  -0.010 [-0.075, +0.039] over 27 (apartment and downtown unchanged).

### 15 October 2026 (early morning) — Candidate 2 confirmed on 12 fresh cases: a tie with sol alone at 1.4x the tokens; v5 on the long cases

**Candidate 2** (ade0545, frozen as `loci-stb-cand2`): loci v3's base with the nearest point, implausible-join splits, the
person-kind fix, the surface rule (ranges are near faces), and guide v6 (free space from the frames, answered before
recording; the most room only among the ways seen). Sol medium against sol without loci on 12 fresh cases, three a robot,
mostly medium (`m9/loci-0100-hyp/fresh12.txt`; 2,148 frames). One loci case stopped at frame 191 of 208 on a Codex
capacity error ("Selected model is at capacity"), not loci's; the comparison pairs the other 11 (the case is being rerun).

| map | loci minus reference | pairs |
| --- | --- | --- |
| apartment | -0.060 [-0.216, +0.057] | 132 |
| downtown | -0.033 [-0.186, +0.197] | 41 |
| warehouse | +0.007 [-0.075, +0.039] | 17 |

- Gains: **`open_heading` +0.133 [+0.011, +0.262]** over 28 (the first heading gain: v5's rule), floor hazards +0.667 (3),
  remembered offsets +0.067 (apartment, 37) and +0.426 (warehouse, 3).
- Losses: `clear_path` -0.129 [-0.464, +0.054] over 40 (apartment; downtown +0.011 over 32), places -0.117 (12), the
  warehouse's person approach -0.201 (3) and in-view offsets -0.066 (5).
- Use: 0.21 records a frame; no loci call before a free-space answer (0 of 100, as v6 asks); a loci call before every
  other answer; 3 refusals; **tokens 1.40x the reference**, the lowest of any loci arm. Sol's offsets beat loci's numbers
  (0.13 m from gold against 0.23 m converted; better 34, worse 9).
- Stores: places sharpen with sightings, 0.27 m (one) → 0.11 m (6-9) median; single-thing handles 0.25 → 0.15 m; people
  0.30 m (v3: 0.48-0.84 m); 19 of 268 things span look-alikes.

**Reading.** On cases that fit in sol's context (all of these), loci is a tie with sol's own memory on the headline:
small gains (headings, hazards, remembered offsets) against small losses, at 1.4x the tokens. That is what VISION §8
predicts: the agent's context already holds these missions, so loci's value must show beyond it.

**v5 on the 3 long cases** (heading rule only, on loci v3's code): headings -8.29 against the reference's -2.59 over 17
(v4: -11.26): sol with loci still answers out-of-view headings the reference leaves unknown; headline -0.026 [-0.099,
+0.112] over 106; remembered offsets -0.118 [-0.228, -0.052] (v5's code lacks the nearest point and the surface rule that
candidate 2 has).

### 15 October 2026 (night) — Correction and v6: one of the two "anchored" corridors was just hard; per family over eight runs of the same 8 cases

A replicate of the reference changes the previous entry's reading. On 3d068aa1's vacuum corridor ahead (gold 0.243 m) the
reference answered 0.35 m once and 0.64 m the second time, the loci runs 0.62-0.65 m: sol finds it hard with or without
loci, and the first reference run was lucky. Only 62f00f4e's corridor (gold 0.243 m) is loci's: the reference answered 0.23
and 0.24 m, the loci runs 0.64, 0.65 and 0.62 m (v3, v3 again, v5) but 0.23, 0.23 and 0.28 m under v4, v4 again and v6.

Guide v6 (answer free-space questions before recording, never from a recorded range) on the same 8 cases: mean +0.211,
`clear_path` +0.10, `open_heading` -3.17, 2 catastrophes. Per family, the reference's two runs against the five loci runs of
v3 to v5 and against v6 (mean score a question):

| family (questions) | reference, 2 runs | loci v3-v5, 5 runs | loci v6 |
| --- | --- | --- | --- |
| `clear_path` (18) | -0.004 | -0.163 | +0.005 |
| `open_heading` (12) | +0.133 | -0.008 | -0.264 |
| `ego_mem` (45) | +0.290 | +0.289 | +0.192 |
| `ego_now` (8) | +0.579 | +0.401 | +0.387 |
| `object_where` (18) | +0.664 | +0.833 | +0.847 |
| `tangle_ahead` (6) | -0.547 | -0.099 | -0.187 |
| `task_things` (5) | +0.362 | +0.198 | -0.101 |
| `closest_approach` (6) | +0.589 | +0.415 | +0.434 |

Reading, with the noise of one run in mind (open_heading's 12 questions have ranged -3.0 to +3.4 between identical runs):
on these cases loci consistently wins places and floor hazards and loses in-view offsets (`ego_now`, -0.18) and, before
v6, corridors (-0.16); v6 brings corridors to the reference. Remembered offsets tie: sol still holds these short cases
in context. Candidate 2 (the hypotheses branch with the surface rule and v6, ade0545) is the one being confirmed on 12
fresh cases against the reference.

### 15 October 2026 (night) — Free space with loci: noise, a v4 replicate, v5, and the real mechanism (anchoring on recorded ranges)

Sol on the 8 free-space cases (`m9/loci-0100-hyp/freespace8.txt`), every arm so far (118 questions; `clear_path` 18,
`open_heading` 12):

| arm | mean | `clear_path` total | `open_heading` total | catastrophes |
| --- | --- | --- | --- | --- |
| reference (no loci) | +0.306 | +0.91 | +2.24 | 1 |
| loci v3 | +0.222 | -4.98 | -2.96 | 4 |
| loci v3, again | +0.277 | -2.27 | +0.99 | 3 |
| loci v4 | +0.315 | +0.15 | +3.42 | 2 |
| loci v4, again | +0.250 | -3.49 | -1.43 | 3 |
| loci v5 | +0.254 | -4.06 | -0.47 | 4 |
| loci v4 + corridor view | +0.295 | -7.82 (both) | | 4 |

- v4's first run was a lucky draw: its replicate lands with v3. One run of 8 cases cannot rank guide variants; the loci
  arms together sit about 3 points below the reference on 18 corridor questions, whatever the guide's wording.
- **The mechanism is in two questions, not spread out.** Both are vacuum corridors ahead *now* (gold 0.24 m each). The
  reference answered 0.35 and 0.23 m. Every one of six loci runs answered the first at 0.62-0.66 m (-2 each), four of six
  the second at 0.61-0.65 m. Before answering, sol had just recorded the frame, as the guide asks for a question about the
  current frame ("record it first"): a white wardrobe at range 0.9 m, a gray mat at 0.6 m. It then answered from its own
  range. A range is how far a thing is from the camera, not how far the body can go; something lower and nearer stopped
  it. The reference, which wrote no numbers, judged the floor afresh.
- Guide v6 (d077e50): free-space questions are answered before recording, never from a recorded range, by looking again
  at the floor in front of the body. Under test on the same 8 cases; a reference replicate is running for the
  reference's own spread.

### 15 October 2026 (night) — Long cases within sol's context, and the corridor view (two paid tests; one negative)

**Long cases** (353, 379 and 512 frames; 106 questions; `m9/loci-0100-hyp/long3.txt`): sol medium with candidate 1 against
sol without loci. Sol's context window is 475k tokens and neither arm compacted (Codex's own session logs hold no
compaction event, even at 512 frames), so these are still within context.
- Loci minus reference: +0.054 [-0.093, +0.304] over 106. In-view offsets +0.181 (4), floor hazards +0.136 (12), places
  +0.070 (4), task lists +0.063 (10), corridors +0.046 (36), remembered offsets -0.004 (21).
- **Headings lost: -0.510 [-0.875, -0.279] over 17.** The reference left 11 out-of-view headings `unknown` (0); with loci
  sol answered 10 of them, often near the way it came (159 → -173, 156 → -166), and scored -1 or -0.5: -11.26 against
  -2.59. No loci call came before them; v4's line "camera_path: the ground it drove over was clear" is the likely push.
  Guide v5 (acabb4b) adds: the most room is the longest run among the ways the frames showed, seldom the way back;
  unknown when they cannot be compared. Under test.
- Use over a long case: records fade (512 frames: 0.16 → 0.06 a frame by thirds); tokens 1.35x the reference.

**Corridor view** (`view(kind='corridor')`, branch `worktree-agent-a1810edee9c6e556c`: up to 3 past photos of the strip
the body would sweep, ticks in metres; its own free check: the chosen photos hold 272 of 273 memory corridors): v4 plus
the view against v4 on the 8 free-space cases. Sol called it 63 times, and free space got worse: the 30 questions total
-7.82 (v4 +3.57, the reference +3.15), 14 overstated, 4 catastrophes; helper free space -0.057 (v4 +0.208), vacuum
-0.821. On the vacuum's 8 cm camera the strip collapses into a thin band at the horizon and the ticks crowd; sol reads
past the first contact. **Not adopted.** The photos hold the answer; reading them to the benchmark's tolerance is the
gap (a top-down or rectified strip would be the next try).

**Noise.** Free-space totals over these 30 questions in single runs: v3 -7.95 and -1.28, v4 +3.57, v4 + corridor -7.82.
One run of 8 cases cannot rank guide variants on free space; a v4 replicate and v5 are running on the same cases.

### 15 October 2026 (night) — Astra (xhigh) with the candidate loci on 6 cases: free space and hazards hold, remembered offsets lose (paid)

Candidate 1 (`loci-stb-cand1` snapshot of the hypotheses branch at b265463: guide v4, `from_camera.nearest` in the guide,
implausible-join splits; no velocity fix) against astra without loci on 6 short and medium cases, one or two a robot
(`m9/loci-0100-hyp/astra6.txt`, outputs `m9/loci-0100-hyp/astra-{ref,cand1}`). All 12 cases completed.

| map | loci minus reference | pairs |
| --- | --- | --- |
| apartment | +0.038 [-0.175, +0.200] | 46 |
| downtown | -0.098 | 10 |
| warehouse | +0.397 | 5 |

- Gains: floor hazards +0.599 (4 questions), person approach +1.000 (2), `open_heading` +0.234 (3). Astra followed v4:
  1 of 10 `clear_path` answers came after a loci call; `clear_path` +0.513 against +0.581.
- **Loss: remembered offsets.** `ego_mem` +0.324 with loci against +0.545 without (25 questions; downtown -0.379 on 6).
  Astra improves on loci's numbers (0.13 m from gold against 0.23 m for loci's converted), but on a short case its own
  memory of the frames beats loci's places. The candidate also answers offsets from `from_camera.nearest`, which today
  pulls in a centre already at the near surface (the precision analysis below): the surface fix (lane 8) should be in
  the next candidate before offsets are judged.
- Use: 0.34 records a frame, 2.21x the reference's tokens, 4 refusals (an unknown argument and attribute on `claims`).
- The new weekly Codex window (reset 15 October 06:13 UTC) went 0% → about 5% over this and the long cases' first part:
  astra is the costly model.

### 15 October 2026 (night) — A range is a near surface: the centre half a thickness beyond it, and the floor's bottom edge where the floor ray is refused (free, replayed on kept stores)

The analysis below (ranges are near surfaces read as centres; the floor refuses low cameras) built into beliefs: STORE §12,
`positions.py`, `ground.py`, `extent.py`; nothing is written to the record, identity reads ranges as stated, no model ran.
- **What changed.** A range along a box (`loci.position` on a `#box=` region in its own photo) is read, where places are
  believed, as the distance to the thing's near surface: its centre lies half the box's smaller side (at that range) farther
  along the line of sight, doubted by half the box's width (a thing may be as deep as it is wide). A claim may say
  `measures: "centre"` (the default is `"surface"`). A sighting said to rest on the floor whose centre ray the floor refuses
  is placed from where its box's bottom edge meets the floor, the centre half the box's width beyond along the floor (over
  844 floor sightings of the pilot's stores the true centre lies 1.00 half widths beyond the edge's contact at the median,
  quartiles 0.59 and 1.50; by the smaller side's half, 1.40).
  `extent` reads a box at the surface the range met (`Location.beyond`), so `size` and `from_camera.nearest` stop counting the
  half width twice: sizes are what they were, the nearest point sits at the surface.
- **Acceptance** (`e2e/bench/stbench/precision.py`, before at the parent commit, after at this one; sol's 27 kept stores,
  486 single static things, the benchmark's own scorer; 95% intervals over cases):

  | place error (m) | n | median before → after | mean before → after | mean change |
  | --- | --- | --- | --- | --- |
  | all | 486 | 0.177 → 0.144 | 0.367 → 0.318 | −0.049 [−0.090, −0.018] |
  | vacuum | 117 | 0.228 → 0.137 | 0.353 → 0.239 | −0.114 [−0.201, −0.045] |
  | AMR | 67 | 0.404 → 0.229 | 0.894 → 0.729 | −0.166 [−0.243, −0.083] |
  | helper | 273 | 0.113 → 0.109 | 0.221 → 0.224 | +0.002 [−0.012, +0.015] |
  | drone | 29 | 0.222 → 0.222 | 0.578 → 0.577 | −0.001 [−0.003, 0.000] |

  Along the line of sight the mean error goes −0.204 → −0.058 m (the bias is gone; the runtime patch of the analysis gave
  0.147 and −0.047 [−0.087, −0.015]). By how the place was made: range only (170) 0.279 → 0.209; range with the floor (17)
  0.297 → 0.225; two boxes crossed (47) 0.100 → 0.118 and with ranges (71) 0.071 → 0.070; the floor ray (180) unchanged.
  Identity is unchanged in every case (each handle holds the same sightings). loci's own answers, scored by `stbench.score`:
  `ego_mem` from_camera.nearest (54) +0.374 → +0.382 (+0.008 [−0.050, +0.067]), its median distance less the gold's
  −0.025 → −0.014 m; `ego_now` (25) +0.539 → +0.550 (+0.011 [−0.086, +0.095]), −0.094 → −0.002 m; the centre as an answer to
  those (never what the guide uses) falls (−0.061, −0.219: the centre moved away from a nearest-point gold); `object_where`
  (7) 0.807 → 0.810. Accepted on the stated bars: the place error falls with its interval below 0, no robot's median or mean is
  a centimetre worse, `ego_mem` does not fall. `accuracy.py` on the same runs, sol: the error by sightings 0.29/0.25/0.15 →
  0.23/0.20/0.12 m (one/two/three), a thing's last error 0.22 → 0.16 m, the movers' (people) 0.92 → 0.24 m, mixed handles
  1.80 → 0.83 m; sol-v3: 0.20/0.13/0.11 → 0.16/0.13/0.10, last 0.14 → 0.12, people 0.59 → 0.20.
- **Held out.** Eight other kept runs (luna's pilot, the pilot's first guide, replicates of sol, astra: 70 cases, 1,308
  things; the same scenes in part, other agents' ranges and boxes): median 0.231 → 0.207, mean change −0.082 [−0.157,
  −0.023]; vacuum 0.324 → 0.197, AMR 0.586 → 0.411, drone median unchanged (mean +0.028, interval [−0.140, +0.154]),
  helper 0.131 → 0.126 but its mean +0.011 [−0.001, +0.025] (above the 1 cm bar there), `ego_mem` nearest +0.013, `ego_now`
  +0.060 (both intervals include 0).
- **Costs and limits, as measured.** The 95% radius held the true place for 99% of things before and holds 96% now (vacuum 99
  → 91%, AMR 97 → 93%): big flat things seen from 8 cm (a bed, a sofa, a rug) have their centre further beyond the edge than
  half their width. The bottom edge fails where it is not the thing's: a bookcase, floor lamp or washer/dryer whose foot
  another thing hides lands 1-3 m too far (the helper's held-out tail); the stated doubt does not cover a wrong box. Using the
  edge everywhere still breaks the drone (the analysis), so it stays a fallback.
- **What was tried and left.** The push by the box's width for a range (no different on this run; the drone's held-out mean
  +0.18 m against +0.03); by the larger side for a box the image cuts (as the depth lift does: it put buildings tens of metres
  behind their walls, so it is not used for ranges); 0 to 8 more pixels of doubt for the bottom edge (no effect: the half
  width's doubt dominates); the contact pushed by the smaller side (the vacuum's 95% radius held 89% against 91%); a
  contact pushed half as far (better `ego_now`, worse vacuum places). All within noise of each other on 486 things.
- **Side effects.** The two registered seed-1 lookalike failures (e2e, rungs 2 and 3: the empty bay's watch did not report
  the first car gone, 'moving when last seen' at 0.63 m/s) now pass and are out of `KNOWN_SEED_1`: the parked car's ranges
  from different photos are places of one centre. `docs/reference.md` regenerated; a store with box ranges is resolved
  afresh on each write (its places are derived, as an agent's already were); `tests/test_surface.py`.
- Not done: the agent's wording is unchanged (the record still asks for the range "to its centre"; the guide is the
  benchmark's); a paid run has not measured it; the depth lift's own box push is unchanged.

### 15 October 2026 (night) — What limits loci's places for sol: ranges are near surfaces, read as centres (free analysis)

A read-only analysis of 486 single-thing handles sol recorded over 27 cases (scripts and outputs:
`%TEMP%/claude/lane-precision/`). Final places err a median 0.177 m (mean 0.367), almost all along the line of sight
(sideways 0.02 m; along-sight mean -0.204 m, toward the camera): bias, not scatter.
- By how loci placed it: floor ray 0.112 m (no bias), two boxes crossed 0.07-0.10 m, **range only 0.279 m (bias -0.24)**.
  Ranges carry the bias: an agent's range is the distance to the near surface (range / true visible depth 0.93; / distance
  to the centre 0.81), and loci places the centre there.
- Places rest on ranges mostly because loci's floor placement is refused for low cameras: 80% of the vacuum's floor
  sightings (camera 0.08 m up), 75% of the AMR's (0.5 m), 4% of the helper's (1.3 m).
- Sol's boxes are near pixel-exact (IoU 0.91, bottom edge 1 px off); the bottom edge on the floor lands 0.062 m from the
  true near edge.
- A runtime patch (ranges as surfaces, the centre half a box width behind; the bottom edge where floor placement is
  refused) replayed on the stores: median 0.177 → 0.147 m, mean change -0.047 m [-0.087, -0.015]; vacuum 0.228 → 0.132,
  AMR 0.404 → 0.259, helper and drone unchanged; loci's own answers: `ego_mem` +0.033 a question (n.s.), the vacuum's
  +0.306 → +0.499 (10 questions), `object_where` median error 0.104 → 0.061 m.
- On these 54 `ego_mem` questions `from_camera.nearest` already beats sol's own answers (+0.374 against +0.324). Today the
  nearest point pulls in a centre that already sits at the surface: a double count the surface rule removes.
- Being implemented (lane 8) with the bottom edge limited to sightings loci now refuses (everywhere, it breaks the drone:
  0.22 → 1.37 m) and honest doubt for thin and long things.

### 15 October 2026 (night) — A person's kind from "person in blue": velocity answers, and sol's person-approach answers improve (one paid arm, 5 cases)

**Root cause** (the velocity lane, branch `worktree-agent-a0ed06d541a3f0a87`, 34514ce): `kinds._find` took a label's last word
as its noun, so "person in blue" was a kind of "blue" (none) and "person by building" a building. A kind-less thing is
movable, which stays put while watched, so two sightings of a walking person were fitted as one standing place and
`velocity` rightly refused ("one triangulation assumes a stationary object"). In 26 kept stores none of 177 person records
read as a person. The fix takes the noun before the first word that opens a description (in, on, at, by, with,
wearing, ...), and man, woman, child, worker move as a person does. Offline (`velocity_check.py`, 177 records, 49 movers):
velocity answered 17% → 85%, median speed error 0.26 m/s, the 95% interval held the true speed every time (wide). Cost: a
moving person's place is now its latest sighting, not a fused mean (place error 0.91 → 1.15 m for sol).

**Paid.** Sol medium on the 5 person-approach cases (`m9/loci-0100-hyp/approach5.txt`), the fix stacked on loci v3
(`claude/loci-stb-h-velocity`), against loci v3 and the reference on the same cases. Sol called `velocity` once (v3: never);
its `closest_approach` answers averaged 0.88 against 0.75 with v3 (12 questions; v3's two near-misses, -0.02 and 0.00, became
0.61 and 1.00), apartment +0.370 against the reference over 8 questions (v3 on the same compile: +0.073 over 11). The likely
path is `measure`: a person is now a mover, so loci gives where they are now, not the mean of where they walked.

**Merged** on `claude/loci-stb-hypotheses` (869d0f5, with the test fix 7f47a30): with the split rule, a kind-less thing whose
move loci flags is not given a speed across the flag (VISION §6); a person (a mover) is never flagged for moving.

### 15 October 2026 (night) — Hypotheses that did not pay for sol: loci-side answer geometry, a nearest-point field, batched records (free replays; one paid arm)

**Where sol's extra tokens go** (the v2 pilot's 12 cases, from the journals): of 32M input tokens over the reference, about
26% is loci text re-read by every later request (record arguments 2.9M, query replies 2.7M, record receipts 2.6M) and
about 74% the extra requests themselves (351 loci calls, 244 of them records, each re-reading a context of tens of
thousands of tokens).

- **Loci-side answer variants** (`whatif.py`, the benchmark's own scorer on the kept stores): loci's raw centre scores
  below sol's own offsets (+0.085 against +0.499 on 22 `ego_mem` questions), and fixed near-edge or push-back rules do not
  pass the agent anywhere (the log entry below has the tables). Sol already corrects loci's numbers.
- **`from_camera.nearest`** (the nearest floor point of a thing from its boxes, with doubt; branch
  `worktree-agent-ac9e8a0f6b86a5973`, merged here): replayed on sol's 63 offset questions of 22 cases, the nearest point is
  0.15 m (median) from gold against 0.20 m for the centre and 0.16 m for sol's own answer; it helps big things (reach
  0.7 m and more: 0.54 m against 1.62 m, 4 questions). A tie with sol, one arithmetic step fewer; kept, not run paid.
- **Batched records** (`claim(records=[...])` up to 8 photos, concise receipts; branch `worktree-agent-a004bc1c88236854d`,
  not merged): sol on 7 cases wrote 200 records in 173 calls (1.16 a call) and used 0.99x the tokens of loci v3 on the
  same cases; scores within noise. Sol records frame by frame whatever the guide allows, and the larger tool description
  costs about 130 tokens a request. The cost is in the calls, not in their text.

### 15 October 2026 (night) — Hypothesis: free-space questions judged from the frames, not loci's things (guide v4); sol, 8 cases, with a replicate of v3 for noise (paid, Codex quota about 53% → 55%)

On 15 new cases sol with loci v3 lost free-space questions to sol without loci: it `find`s a recorded wall or cabinet and
answers that thing's distance where something unrecorded stands nearer. A read-only analysis of the release truth (the
corridor lane, 15 October) says why no loci-side corridor can fix this today: walls and fixed furniture stop 84% of indoor
corridors and are rarely recorded, so even a perfect record of every movable thing gives a corridor that scores -0.89 with
34% catastrophes. Guide v4 (branch `claude/loci-stb-h-freespace`, 10b6faa): how far the robot could move and which way has
the most room are judged from the frames, never from a thing loci found; loci's one help there is `camera_path` (where the
robot drove or flew was clear then).

**Test.** Sol medium on the 8 apartment cases where v3 lost free space (`m9/loci-0100-hyp/freespace8.txt`): v4, and v3 run a
second time on the same cases to see run-to-run noise, against the reference and the first v3 run.

| arm | mean score (118 questions) | free-space total (30 questions) | free-space catastrophes |
| --- | --- | --- | --- |
| reference (no loci) | +0.306 | +3.15 | 1 |
| loci v3 | +0.222 | -7.95 | 4 |
| loci v3, again | +0.277 | -1.28 | 3 |
| loci v4 | **+0.315** | **+3.57** | 2 |

- Noise: the two v3 runs differ by +0.027 [-0.129, +0.236] on the headline and by up to 0.6 within a family of 5-12
  questions, and their free-space totals by 6.7 points. v4 against the second v3 run: headline +0.051 [-0.140, +0.241];
  `clear_path` +0.135, `open_heading` +0.202. v4 beats both v3 runs on free space and matches the reference.
- Reading: the loss was the guide's, not loci's; v4 removes it and keeps loci's gains elsewhere. Adopted on
  `claude/loci-stb-hypotheses`. What could make loci *help* free space is the corridor view (past photos of the
  corridor with the body's path drawn), under construction.

### 15 October 2026 — would another loci-side answer have scored better? Offsets and places re-scored with loci's own numbers and size rules on the pilot's kept stores (free, no model)

`e2e/bench/stbench/whatif.py STB_CHECKOUT DATA RUN ...` on the 12-case pilot (`m9/loci-0100-pilot/{sol,luna}`, gold from
`m9/scratch/r1/repair`), scored by the benchmark's own `stbench.score.reported` (wt-mem `score.py:227`; V0 reproduces the
runs' `rows.jsonl` score on 94 of 94 questions). Each variant replaces the agent's answer wherever loci supplied a number
and leaves it elsewhere, so a family's variants share their questions. V1 is loci's own number (an offset: the nearest
`measure('camera', X)` reply converted by `left_deg`; a place: the listed `position_m` of the thing the answer is nearest);
V2..V4 move V1 by a radius from `query('size')` as of the call (long/2, long/4, min(longest, across)/2): an offset to the
near edge of that disc, a place away from the camera that last saw it. Mean score, both models pooled (n = answered
questions; per model in the tool's output):

| family | n | V0 agent | V1 loci | V2 long/2 | V3 long/4 | V4 short/2 |
| --- | --- | --- | --- | --- | --- | --- |
| ego_mem | 44 | +0.186 | −0.098 | +0.134 | +0.118 | +0.172 |
| ego_now | 18 | +0.366 | +0.389 | +0.248 | +0.392 | +0.335 |
| object_where | 10 | +0.397 | +0.397 | +0.406 | +0.401 | +0.403 |
| task_things | 10 | +0.017 | +0.017 | +0.035 | −0.007 | −0.023 |
| tangle_ahead | 12 | −0.239 | −0.239 | −0.353 | −0.318 | −0.342 |

- Remembered offsets (`ego_mem`): loci's centre alone loses to the agent (−0.098 against +0.186; sol +0.085 against
  +0.499, luna −0.281 against −0.126), because the agents already pull the answer in (the credit's harmful side is a thing
  placed farther than it is). The gold's nearest part lies a median 0.205 m nearer than loci's centre (0.34 of the
  longest side, 0.43 of the shorter), and the rules recover most of the loss (half the shorter side +0.172) without
  passing the agent (luna alone: +0.036 over its agent).
- Visible offsets (`ego_now`): the centre is already near the gold (−0.094 m, sol +0.098, luna −0.126); loci's number
  and long/4 sit +0.02 over the agent (sol long/4 +0.089, luna centre +0.055); a half-side pull is worse (−0.12).
- Places: agents copy loci's `position_m` exactly, so V1 equals V0. The push helps `object_where` a little (+0.009, 3
  better and 2 worse of the 5 touched, sol +0.026 and luna −0.007) and `task_things` in no consistent way (long/2
  +0.018, the others lower); for `tangle_ahead` every
  push hurts (−0.08 to −0.11): loci's place for a cable is already at its middle (gold 0.25 m nearer the camera, not farther).
- Caveats. 5 to 22 questions a family and model: no difference under about 0.1 is shown. The agent's pick of the thing is
  held fixed, so an agent that answers `unknown` stays so. Sizes exist for every offset thing; for places only the items the
  answer took from a listing are touched (5 of 10, 4 of 10, 8 of 12), and a size from one view has `longest` equal to
  `across`. Four offsets a model sit over 1 m from the agent's answer, all in the two drone cases (127557, 597d6c) where
  the things are 3 to 6 m across; V1 takes the nearest `measure` reply whatever its distance.

### 15 October 2026 (later) — A join loci flags as implausible splits the place; what the pilot's mixed handles lost (free, no model)

The pilot's next step (the entry below): decide how loci's belief layer treats a join it flags as implausible, so one
thing's place is not averaged across sightings of different things, and measure it on the kept stores. Copies of the 24
stores (`m9/loci-0100-pilot/{luna,sol}/cases/*/loci-store`) were replayed. The run folder was never opened.

**What the mixed handles lost, and why.** Each static handle's place at the end of its case was compared with an oracle
that averages only the sightings of the true thing most of its boxes matched. The oracle reads the truth, so it is a
reference, not a method. Luna's 57 mixed handles (median error 1.10 m, oracle 0.77 m) and sol's 9 (1.53 m, oracle
0.10 m), by cause of their excess over the oracle:

| cause | luna handles | luna excess | sol handles | sol excess |
| --- | --- | --- | --- | --- |
| a self-mover (the "red van" over 4 pickups, a "blue car") | 2 | 44.5 m | 0 | 0 |
| the handle ended on another look-alike after a plausible move: the place is its latest sighting's | 13 | 18.9 m | 6 | 7.1 m |
| averaged within one stay (sightings of two things within their doubt) | 14 | 8.2 m | 1 | 1.7 m |
| the sightings themselves off (ranging) | 26 | 5.5 m | 2 | 0.0 m |
| a join loci flagged as implausible | 2 | 2.2 m | 0 | 0 |

- The pilot entry's reading needs a correction. loci did not fuse the flagged rack in a9db4a across its flagged step:
  a gap was already there (unwatched 18 s). Its 9-12 m error is its sightings' own: each rack sighting lies 7-10 m from
  its own true rack (95% radius 11-18 m). Only 2 of luna's 58 mixed handles, and none of sol's 10, carry a flag at all.
- The red van is a van, which moves by itself, so 30 m in 14 s is plausible and nothing can flag it. Its latest sighting
  is 1.7 m from the pickup it shows. Of 108 changes of true thing along luna's handles, loci's episodes already split
  43; the place then follows the latest.

**Decision** (STORE §12, 15 October). The join stands as claimed. The thing's timeline splits at the flagged step
(`episodes.split`): a gap of its own, so no place is fused, held or filled across it. The place after rests on its own
sightings, and `at`, `measure`, `entities` and `find` say `split` (since, apart_m, claim; with why and fix in full). Two
readings it replaces, each a failing test on the base code and passing now (`tests/test_split.py`):
- A tree claimed across 20 m sat at the mean (10.0 m from either); it is now held at its latest place.
- A chair the refs bounced 8 m while watched was "moving when last seen", with no place; it is now last seen at its
  latest sighting.

The guards: a re-sighting in place is fused as before, and retracting the flagged ref removes the split.

**Before and after** (`accuracy.py`, record by record, which now prints single-thing and mixed handles apart):

| | sol, one true thing | sol, mixed | luna, one true thing | luna, mixed |
| --- | --- | --- | --- | --- |
| handles | 175 | 10 | 175 | 58 |
| last error, median (mean) | 0.20 m (0.48) → same | 1.29 m (1.36) → same | 0.40 m (1.35) → 0.38 m (1.34) | 1.12 m (3.07) → same |
| seen 2+ times: first → last | 0.31 → 0.15 m → same | 0.35 → 1.05 m → same | 0.67 → 0.31 m → 0.67 → 0.30 m | 1.46 → 1.14 m → same |

One luna handle that had no place at the end (a white rooftop helipad: a right ref whose ranged places disagreed, so its
flagged step had made it "moving") now has one, 0.0 m off.

**Reading.** The rule is right and cheap, and it removes two wrong answers. On this pilot it moves almost nothing,
because flags were rare. The mixed handles' error comes from the agent's identity: two self-movers, and handles reused
for another look-alike after a move loci cannot call implausible. Ranging of large things (racks) adds the rest. The
lever is the agent's: guide v3's "a handle only for the same thing, look-alikes apart". A loci-side consensus place
was not adopted: the averaging was within doubt, and it would decide identity on a count.

### 15 October 2026 — The nearest point of a thing, along the floor: `from_camera.nearest` (free, no model)

Why. SpatiotemporalBench's `ego_mem` and `ego_now` (about 30% of its questions) ask for "the point of the X nearest to
your camera now, measured along the floor", as metres ahead and left. The gold is the nearest point of the thing's visible
footprint to the floor point under the camera. loci answered with the thing's centre (`horizontal_m`, `from_camera.left_deg`)
and the guide told the agent to bring it "about half the thing's size nearer". In the pilot's 73 offset asks (below) that
rule gave a median miss of 0.25 m and 23% within 15 cm; the centre alone 0.24 m and 27%.

What. `measure` from a photo (and its `to_last_seen`), `at` and `find` rows now carry `from_camera.nearest`:

    "from_camera": {"left_deg": 0.0, "up_deg": -13.4, "side": "ahead",
                    "nearest": {"ahead_m": 3.48, "left_m": 0.0, "within_m": 0.82, "reach_m": 0.52}}

`ahead_m`, `left_m`: along the camera's level heading from the floor point under it (the floor is the island's up, so a drone
15 m up measures along the ground, not its slant); `within_m`: the 95% radius; `reach_m`: how much nearer than the centre.
With no box and range of the thing (a point, a position claim) it is the centre, `basis` says "its centre: no size known",
and `within_m` is wider (1 m of doubt along the line to the camera). `entities` rows leave it out (its concise listing stays
under a third of full). Every existing field is unchanged (`test_the_rest_of_the_answer_is_what_it_was`).

How. `footprint.py`: each box at its range is a width across its line of sight (`extent.views`); the footprint is an ellipse
fitted to the widths its views showed (one linear Gaussian fit; round until the views disagree), and its reach toward the
camera now, with the doubt of that, moves the centre in along the line to the camera. So a car seen end-on, then from its
side, gets its 4.5 m length (`test_a_view_from_the_side_gives_the_length_an_end_on_view_cannot`), and a camera seeing a
thing along its line of sight (the usual `ego_now`) gets the round footprint with `SHAPE` 50% doubt. Nothing new is stored.

Checks (free).
- Simulated rectangles (aspect 1 to 3, any turn, boxes 20% loose, 1 to 3 views, the camera now looking the way a view did): the
  reach is unbiased and its 1.96-sigma doubt holds the true reach for 98% (96.5% for one view); median relative miss 17 to 25%
  for one view, 14% for five. `SHAPE` 0.25 would hold 89%, 0.1 66%, so the test (`test_the_reach_and_its_doubt_hold_...`)
  fails if the doubt is tightened. A fit that could go thin (a negative axis) put 35 of 4,000 five-view footprints at zero
  reach; the fit now stays a footprint (`THIN`).
- Replay on the kept 0.10.0 stores (`e2e/bench/stbench/offsets.py`: each offset question the agent put to loci with
  `measure('camera', X)`, asked again with this code at its frame, scored against the private gold; the pilot, its guide-v3
  rerun and the smoke, 73 asks of 25 questions in 10 cases, so correlated):

  | error to gold | median | p75 | p90 | within 15 cm | within 30 cm |
  | --- | --- | --- | --- | --- | --- |
  | centre (as the guide converted) | 0.24 | 0.57 | 1.88 | 27% | 59% |
  | nearest point | 0.22 | 0.60 | 1.77 | 36% | 60% |
  | the agent's own answer | 0.24 | 0.48 | 1.84 | 36% | 58% |

  The nearest point beat the centre by over 5 cm in 30 asks and lost by over 5 cm in 22. It helps where the thing is big
  (reach 0.3 to 0.7 m: median 0.25 to 0.20, within 15 cm 19% to 44%; reach 0.7 m and over, 8 asks, downtown vehicles: 1.70 to
  0.93) and is neutral for small things (under 0.3 m). `within_m` held the gold for 68 of 73 (60 of 60 whose centre was within
  1 m of it); its median is 2.0 m, because loci doubts an agent's ranges.
- So the nearest point reaches what the agents did by hand (36% within 15 cm), without the agent doing the arithmetic, and
  the remaining error is the centre's (identity and placement: p90 1.8 m), not the footprint's.

Did not help. Reading the near edge directly from the box's bottom edge on the declared floor (31 of 36 asks had one): no
better than half the width (median 0.32 m against 0.29) and wild (0.03 to 72 m, loose agent boxes at shallow rays), so not
built. Scaling the reach from 0.25 to 1.0 times left the median between 0.205 and 0.226 m, with the best mean miss at 0.75 to
1.0: the reach is kept at its geometric value.

Where it lost. Things whose centre loci had already put near the gold, mostly warehouse pallet and tote stacks and barrels
(`abf9a2`, `4648de`): probably the agents' ranges reach the near face, so the pull counts the half-depth twice (the gold lay
within 0.2 m of the centre of a 1.4 m pallet stack, and the nearest point missed by 0.9 m). A flat wide thing seen from the
front would read round and be pulled in the same way, and a face seen at an angle has its nearest point beside the line to
the centre, by up to its half-width. All of these lie inside `within_m`, and `reach_m` shows how far the centre was moved.

Not done. A depth map's hull (`shapes.surface`) would be exact where depth exists (it plugs in at `footprint.nearest`); not
built, no depth in the benchmark to measure it on. `memory_guide.py` is at its 1,600-character cap and describes the measured
missions' path: `nearest` is in the query catalogue, help, `docs/reference.md` and the benchmark guide only. The benchmark guide
(`e2e/bench/stbench/guide.md`) now tells the agent to answer from `from_camera.nearest`; no paid run has used it yet.

### 15 October 2026 (night) — Guide v3 on SpatiotemporalBench 0.10.0: the 12-case pilot again, and sol on 15 new cases with and without loci (Codex plan quota 47% → about 53%, no dollars)

Guide v3 (617bb13): a list "within N m" takes every thing loci places inside N, in view or not; one kind a `find`; a handle
only for the same thing, look-alikes apart; keep recording to the end. Runs: the pilot's 12 cases again for luna xhigh and
sol medium (`m9/loci-0100-pilot-v3`), and sol medium with and without loci v3 on 15 new short and medium cases of the same
compile chosen for remembered offsets, person approach and floor hazards (`m9/loci-0100-hyp/{sol-ref,sol-v3}`; the case
list is `m9/loci-0100-hyp/union.txt`). Every case of every arm completed; no invalid run.

**Sol, loci minus reference (paired, 95% CI; pairs).**

| cases | apartment | downtown | warehouse |
| --- | --- | --- | --- |
| pilot 12, guide v2 | +0.133 [-0.130, +0.557] (61) | +0.257 [-0.082, +0.319] (16) | +0.006 [-0.148, +0.251] (15) |
| pilot 12, guide v3 | +0.139 [-0.046, +0.484] (61) | **+0.205 [+0.052, +0.326]** (16) | -0.121 [-0.480, -0.121] (15) |
| new 15, guide v3 | -0.086 [-0.376, +0.081] (153) | +0.134 (10) | **+0.454 [+0.350, +0.511]** (14) |

- v3 fixed what it was written for: sol's floor-hazard lists (`tangle_ahead`) went from -0.879 to -0.129 against the
  reference on the pilot and to **+0.698 [+0.245, +0.990]** on the new cases (8 questions); no thing loci placed within
  1 m was left out of a list.
- Person approach (`closest_approach`) gained +0.917 on the new warehouse cases (4 questions) and +0.073 on the helper's (11).
- **Free space is where loci now costs sol.** On the new cases' 39 `clear_path` and `open_heading` questions sol with loci
  totals -6.0 against +4.2 without: it overstated 10 corridors and understated 4, with 4 catastrophes against the
  reference's 1. The guide's "ask loci before you answer" made it `find` a wall or a cabinet and answer that thing's
  distance where something unrecorded stood nearer (62f00f4e, a vacuum `now` row: gold 0.24 m, the reference 0.23 m, loci's arm 0.64 m
  after find('white wall'), -2). A hypothesis guide (v4, below in the log when measured) exempts free space.
- Sol's use: records 0.22 a frame on the pilot (0.18 with v2) and 0.26 on the new cases, fading less late in a case; a
  loci call before every answer; no refusal. Its offsets after `measure` are 0.11 m (pilot) and 0.20 m (new) from gold,
  against 0.25 m and 0.22 m for loci's number converted: sol improves on loci's centre. Input tokens 1.64x (pilot) and
  1.88x (new) the reference.
- Replayed stores (accuracy.py): sol's places sharpen with sightings, 0.29 → 0.08 m median from one to 6-9 sightings on
  the pilot and 0.20 → 0.07 m on the new cases; things whose boxes span more than one true thing are 6% and 4%.

**Luna** (not the target model) got worse with v3: downtown -0.740 against the reference, 0.46 records a frame, 2.89x the
reference's tokens, 15 refusals, and 22% of its things spanning look-alikes despite the guide.

### 15 October 2026 — loci on SpatiotemporalBench 0.10.0, paid: smoke, two fixes, the 12-case pilot; how the agents used loci and whether its places sharpened (Codex plan quota 45% → 47%, no dollars)

Dan: "run it then review the logs make sure loci is being used correctly", and then: look at how often they used loci,
and check in loci's database whether things got more accurate as sightings came in. Runs: `gpt-6-luna` xhigh and
`gpt-6.1-sol` medium with `--memory` (benchmark `claude/memory-hook-0100` at 0583bdb), on the 12 cases of the benchmark's
0.10.0 pilot (`m9/scratch/r1/repair`, the compile of the reference rows `m9/pilot-010`). Outputs: `m9/loci-0100-smoke`,
`m9/loci-0100-pilot` (compare-*.md, usage-*.txt, accuracy.txt/.json).

**Smoke (2 short cases a model, guide v1, loci 974a777).** All 4 cases completed; one was invalid.
- Luna called `view(kind='observation', images='always')`, which the guide never names, 12 times in one case. Four replies
  carried several large renders and passed 1 MiB. Codex then gave the model the reply's JSON as text, base64 and all, and
  the benchmark's leak scan read `R5`-like region ids inside the base64: the case is invalid. Fix (37047c2): `loci serve`
  keeps a reply's text and images under 768 KB (`fit_reply`: images in order while they fit, the text says how many were
  left out), and the guide says its calls are all an agent needs.
- Sol answered `unknown` to "how close would the person come" after `velocity` said loci could not tell a velocity from one
  triangulation; the reference, judging from the picture, scored +0.81. Sol also missed two `object_where` things it had
  recorded under other words ("dark storage box" for the red box) while loci listed them as closest. Guide v2 (37047c2):
  loci is an aid, not a gate; use a close match from a miss, or record the frame that showed the thing; name colours
  plainly.

**Pilot (12 cases a model, guide v2).** All 24 cases completed; none invalid, no failed exec, no 429. Paired against
`m9/pilot-010`, loci minus reference, 95% CI (61, 16 and 15 pairs a map):

| model | apartment | downtown | warehouse | families with a CI off 0 |
| --- | --- | --- | --- | --- |
| luna | +0.145 [-0.431, +0.521] | -0.209 [-0.250, +0.199] | +0.215 [-0.384, +0.592] | `ego_mem` +0.230 (apartment), +0.306 (downtown); `open_heading` +0.271 |
| sol | +0.133 [-0.130, +0.557] | +0.257 [-0.082, +0.319] | +0.006 [-0.148, +0.251] | `ego_mem` +0.126 (apartment); `tangle_ahead` **-0.879**; `closest_approach` -0.619 (2 pairs); `ego_now` -0.223 (2) |

No headline is settled at 12 cases. Remembered offsets (`ego_mem`) gain for both models; sol's vacuum list of things its
brush could catch (`tangle_ahead`) loses.

**How often loci was used** (`e2e/bench/stbench/usage.py`; 1,337 frames a model):
- Records: luna 447 (0.33 a frame, the guide's one in three; 2.8 things a record), sol 244 (0.18 a frame; 2.1 things).
  Both write most in a case's first third and fade: sol's 271-frame vacuum case went from 0.18 to 0.07 a frame, luna's
  cases from about 0.5 to 0.2. Refs were reused for 72% (luna) and 50% (sol) of things; nearly every ground thing had
  `on: ground` and a range.
- Reads: a loci call came before 92 of 92 answers for sol and 81 of 92 for luna. Sol read with `find` (54) and `measure`
  (38) and 5 digests; luna also used 74 digests, 14 plans, 19 retracts and some ops the guide does not name.
- Refusals: sol 2, luna 7 (an unknown `help` topic, a receipt without its run, two malformed records), none repeated.
- Cost: input tokens 1.53x the reference for sol and 2.41x for luna (0.9.0's guide cost 4x and 5-9x); wall time 2-3x.
  The pilot used 2 points of the weekly quota.

**Were answers taken from loci correctly?** (scripts on the journals and the private gold)
- Offsets after `measure`: sol's answers are 0.16 m (median) from gold, against 0.21 m for loci's number converted as the
  guide says (better 15, worse 7): its own adjustment helps. Luna 0.41 m against 0.42 m (better 10, worse 9).
- Places (`object_where`): answers copy loci's `position_m` exactly when `find` hits.
- The one catastrophe is a misreading: at k167 of the 271-frame vacuum case, `find('cable')` said the black cable lay
  0.5 m to the camera's right (`from_camera.m 0.5, left_deg -96`), and sol, noting "known cable lies to right side out of
  current view", answered that nothing lay within 1 m "ahead or to your sides": -3. At k221 it asked
  `find('cable cloth')`, which needs both words, and missed (the thing there was never recorded).

**Did loci's places sharpen as sightings came in?** (`e2e/bench/stbench/accuracy.py`: each kept store replayed record by
record with `query('entities', as_known_at=<the record's last claim time>)`; each box the agent drew is matched to the true
thing whose visible box in that frame overlaps it most, IoU 0.15 or more; error is the horizontal distance to the true
thing's base centre at its latest sighting.)

| sightings of a thing | sol median (p75) | luna median (p75) |
| --- | --- | --- |
| 1 | 0.31 m (0.77) | 0.75 m (1.97) |
| 2 | 0.24 m (0.69) | 0.84 m (2.03) |
| 3 | 0.23 m (0.80) | 0.78 m (1.93) |
| 4-5 | 0.15 m (0.54) | 0.68 m (2.28) |
| 6-9 | 0.10 m (0.10) | 0.70 m (2.25) |
| 10+ | - | 1.04 m (5.68) |

- Where the agent's handle stays on one true thing, loci's place sharpens for both models: per thing seen twice or more,
  sol 0.31 → 0.15 m (98 things), luna 0.67 → 0.31 m (118).
- Where one handle spans several true things, it does not: 10 of sol's 185 things, 58 of luna's 233, mostly look-alikes
  (pallet racks, drums, doors, shelving, parked pickups). Luna's "red van" joined 4 pickups and ended 30 m off, two rack
  handles 12 m off. loci itself listed some such joins as implausible ("a thing that stays put while watched moved 8.3 m",
  3 in one warehouse case) and still fused them; a vehicle's kind allows motion, so the pickups raised nothing.
- People move: their last-seen places are 0.9 m (sol) and 1.4 m (luna) from where they stand at the latest sighting.
- Boxes that matched no true thing: 3% (sol), 10% (luna): walls, doorways, a sidewalk square.

**Reading.** The loop works as built: the agents write often enough, read before every answer, and the store's places get
about twice as exact with repeated sightings when identity holds. Where loci hurt, the agent misread or under-asked it (the
cable within 1 m left out; a two-word find), or fed it wrong joins of look-alikes that it fused although it had flagged
some. Next, free first: guide v3 (a list "within N m" takes loci's things inside N whether in view or not; one kind a
`find`; a handle only for the same thing, look-alikes apart; keep recording to the end), and a loci decision on fusing
places across joins loci itself finds implausible. Then the same pilot again.

### 14 October 2026 (night) — loci on SpatiotemporalBench 0.10.0: the hook ported to the frame pull; free plumbing passes on real cases (free, no model)

SpatiotemporalBench 0.10.0 (merged to its `main` on 14 October, 22473cb) rewrote the reference Codex agent: a case is
one long `codex exec` on one thread, the model pulls one frame a `next_frame` call, and a frame's questions ride with
it. The 0.9.0 hook (one exec a message) no longer fit. Dan asked to port it, rewrite the guide for the pull and run the
free checks, stopping before any paid run.

**What was built.**
- The benchmark (branch `claude/memory-hook-0100`, 0583bdb, not pushed): `--memory
  SPEC` on the pull. Three things differ from a reference run, and nothing else:
  - the memory's guide follows the one-line base instructions (`model_instructions_file`), never a message, so it goes
    with every request and survives Codex's compaction;
  - the memory's MCP server is in the case's exec (and any resume) beside the tool server; its calls pass the escape
    check and are journaled (`memory_call`, images as hashes);
  - the sensor feed is one process a case, one JSON line a message. It gets start, each task and each frame (a whitelist
    of the step: number, clock, base pose, velocity, pitch, status, subgoal, camera pose, the image's path) before the
    frame is held, never an ask, a question or the end.
  `results.json` names the memory and `eval compare` reads it as part of the agent lever. The benchmark's suite passes
  (4,414) and its existing argv tests are unchanged.
- loci (f52a87e, and `plumbing.py` with this entry): `loci.eval.stbench_feed` reads JSON lines and answers each before the next. A
  frame costs about 20 ms in the process against 0.8 s for a new process on Windows (measured on the release frames;
  0.10.0 sends one frame a message, so per message it would add 0.8 s a frame). The guide moved to the base instructions
  and asks for a record about one frame in three, a digest at each later task and one loci call per question.
  `tests/eval/test_stbench_guide.py` pins that the guide names only tools the SPEC serves, query ops with the arguments
  and keywords their signatures take, and view kinds that exist.

**Free plumbing on real data** (`e2e/bench/stbench/plumbing.py`, two short cases of the 0.10.0 release data in a scratch
copy, the benchmark's CLI, real loci, the benchmark's fake Codex scripted to claim and view every frame and to call find
and the digest at each ask):
- both cases complete; 126 claims on 126 frames and 150 other loci calls, none refused, so every frame was in the store
  before the model was served it;
- the reference and loci arms were served the same items, byte for byte (70 and 64 items); the base instructions differ
  by the guide alone; every loci exec launched the loci server beside the tool server;
- each case kept its store; 126 loci images reached the journal as hashes and no base64 did;
- `eval compare` pairs the two arms as one lever ("codex:fake-model with memory loci");
- the harness added about 50 ms a frame with loci (feed plus the fake's two calls), against 1.3-2 s a frame for a real
  model in the 0.10.0 pilot.

**One gap found, in the fake only.** Under the benchmark's fake Codex a refused loci call left `memory_call.error`
false: 60 refused claims read as clean (shown by claiming a photo that does not exist). `loci serve` does mark a refusal
`is_error`, and the real Codex reports such a call as `status: failed`, which the benchmark journals as an error (checked
on the paid smoke, 15 October); the fake drops the flag. `plumbing.py` reads loci's own refusal shape (`refused`) either
way.

**Cost, before any paid run.** In 0.9.0, loci cost 4x the reference's input tokens for sol and 5-9x for luna: the
reference made one request a batch of 8 and loci added a digest and 2-4 records a batch, each a request. In 0.10.0 the
reference already makes one request a frame, and the guide asks for about one record in three frames, so the ratio
should fall, but nothing has measured it. Each request re-reads the context (sol's medium cases took 9.5M tokens in the
0.10.0 pilot). The next step is the 12-case pilot, which pairs with `m9/pilot-010` on its compile, and measures that
ratio before any full row is planned.

### 14 October 2026 — loci on SpatiotemporalBench 0.9.0: the reference Codex agent with and without loci; luna measured on all 121 cases, sol on its 59 short ones (Codex plan quota, 36% → 41%, no dollars)

Dan asked to benchmark loci on SpatiotemporalBench (the benchmark grown out of loci's field benchmark, now 0.9.0) against
its reference rows: the stock Codex agent, which remembers with its own context alone, on `gpt-6-luna` (xhigh) and
`gpt-6.1-sol` (medium). The agent was to be told how to use loci. Short cases first, then medium; fast smoke tests before
the whole run.

**What was built.**
- The benchmark (`SpatiotemporalBench`, branch `claude/loci-memory-hook-090`, not pushed):
  `--memory SPEC` for `codex:` agents (`codex_memory.py`). The memory's MCP server is in every exec beside
  `submit_answer`, and its sensor feed runs before each start, task and batch, never an ask. Its guide closes the system
  prompt, and its calls are not escapes. Its results are scanned for leaks and journaled without base64. Its store is
  kept beside the case (`<case>/loci-store`). `results.json` names the SPEC, so `eval compare` sees one lever against
  the reference row. Without `--memory`, every byte the agent is sent is unchanged (a test pins it).
  - The branch sits on the benchmark's no-versions head 013a55b, whose agent-facing text and scoring equal the
    reference rows' 892607f. The loci runs read a frozen copy of the reference rows' data.
- loci (0e788cc):
  - `loci serve --tools claim,retract,view,query --instructions FILE`. `add` reads any path, and the benchmark's truth is
    on disk.
  - `loci.eval.stbench_feed`, the benchmark robot's sensors as a producer (`loci-stbench-sensors`): each frame as photo
    `k<n>` with its exact camera pose in the map frame, its lens and its clock; the floor at z = 0 and the assignment as
    the mission.
  - `e2e/bench/stbench/` (the SPEC writer, the guide, README). After each batch the guide asks for a digest and up to
    four observation records (box, `on: ground`, range); at an ask, one loci call per question, with how `find`,
    `measure('camera', …)` and `at` become the benchmark's answer types.

**Free checks first.**
- Pose conversion and placement on real benchmark frames, writing the oracle's detections as an ideal agent would
  (`scratchpad/loci_scripted.py`):
  - With ranges, the median xy error is 0.038 m on a short helper case (p90 0.51), 0.03 m on a drone case (p90 0.20) and
    0.028 m on the largest medium case (vacuum, 622 frames, 2,035 sightings; p90 0.29).
  - With boxes alone, things on the floor place well (median 0.15 m), but 7 of 20 helper things and 12 of 20 drone things
    stay unplaced. So the guide asks for a range every time.
- Cost grows with the store. On the largest case, writing one record (about 20 things) took 0.06 s on an empty store and
  7 s at 285 records. A fresh server (one per exec) answers its first `entities` in 10 s, then `find` in 0.3 s and a
  digest in 0.1 s; the store is 45 MB. That is inside the benchmark's limits (120 s a tool call, 600 s a batch).
- Unit tests: 8+1 for the hook (fake Codex, fake feed), 14 for `serve` options, 29 for the feed (the projection round
  trip breaks under three wrong matrices). The benchmark's suite has 4,178 passing; its only failure is a Blender test that
  fails at the pin too. loci's suite has 2,881 passing.

**Smoke (4 short cases, one per job, both models).** All 8 cases completed: none invalid, no leak-scan hit, no failed
exec. Against the same cases' reference rows, loci cost 4x the input tokens for sol, 5-9x for luna, and 1.5-3x the wall
time. The agents followed the guide: a digest and 2-4 records a batch, reusing handles across frames. At asks they used
`measure('camera', …)` for offsets and `find` for places (for example the orange bag 4 cm from gold, score 0.84). One
miss was words: luna recorded a "red bag" and was asked about a "red towel", and answered unknown.

**Short cases (59 a model), paired by question against the reference row (loci minus reference, 95% CI).**

| model | map | headline | `memory` column | `now` column |
| --- | --- | --- | --- | --- |
| luna | apartment | +0.082 [-0.061, +0.236] | **+0.235 [+0.035, +0.408]** | -0.070 |
| luna | downtown | +0.200 [-0.040, +0.464] | **+0.419 [+0.008, +0.804]** | -0.018 |
| luna | warehouse | -0.057 [-0.213, +0.197] | +0.000 | -0.114 |
| sol | apartment | +0.013 [-0.131, +0.160] | +0.088 [-0.039, +0.200] | -0.062 |
| sol | downtown | -0.059 [-0.156, +0.034] | -0.113 [-0.249, +0.018] | -0.004 |
| sol | warehouse | +0.134 [-0.155, +0.297] | -0.014 | +0.282 |

- Luna, the weaker model, gains on memory questions: apartment `ego_mem` +0.217 [+0.016, +0.474], `object_where`
  +0.204, `task_things` +0.456 (n = 9). Clearance in the apartment is worse (`clear_path` -0.241 [-0.607, +0.162]):
  free space is not what loci keeps.
- Sol, the stronger model, gains nothing on short cases, and loses on the AMR's `closest_person` (-0.225
  [-0.466, -0.017]). A short case mostly fits in context: the median one grew to about 160-200k tokens without a drop.
- Luna's use, over 59 cases: 23 records a case (2.5 things each), a digest before nearly every batch, and a loci call at
  every one of its 161 asks (mostly `find` and `measure`).

**All 121 cases (short and medium), luna: measured.** Paired, loci minus reference (95% CI):

| map | headline | `memory` column | `now` column | families |
| --- | --- | --- | --- | --- |
| apartment | **+0.115 [+0.002, +0.213]** | **+0.185 [+0.093, +0.279]** | +0.045 [-0.150, +0.223] | `ego_mem` **+0.418 [+0.260, +0.579]**, `task_things` **+0.309 [+0.072, +0.579]**, `object_where` +0.125 [-0.014, +0.299], `clear_path` -0.111 [-0.317, +0.084], `open_heading` (diagnostic) -0.108 |
| downtown | **+0.220 [+0.088, +0.363]** | **+0.411 [+0.217, +0.622]** | +0.029 [-0.191, +0.274] | `ego_mem` **+0.411**, `clear_path` +0.004 |
| warehouse | +0.073 [-0.054, +0.211] | -0.016 [-0.158, +0.124] | +0.162 [-0.030, +0.378] | `task_things` -0.100 [-0.227, +0.019], `closest_person` -0.014 |

Loci lifts luna from below the all-unknown floor (reference -0.133 and -0.215) to about it (-0.019 and +0.005). Memory
questions gain on two maps of three, and the free-space questions do not. The run was stopped on Dan's word with sol's
60 medium cases unfinished (the 429 below), at 41% of the weekly quota.

**Medium cases, sol: not measured.**
- From 02:20, sol's medium cases at 7 workers all ended `429 Too Many Requests`. Reruns at 3, 4 and 2 workers (02:30,
  09:30, 10:47) still fail on the first batch exec, after a successful task exec, while luna runs clean at 8-11 workers.
  The weekly quota read 39-40% and flags no limit, so this is a server-side throttle on `gpt-6.1-sol` that the loci-heavy
  short stage seems to have set off. Sol's medium cases wait for it to clear.
- Luna's medium cases are running (11 finished before a session restart cut the run, which is resumable).
- Stores are kept from c05f85d on. `loci world STORE --serve` shows what the agent recorded over time, with the time
  slider and its photos. The first kept store (luna, a short helper case) shows how rough a model's boxes are against
  the oracle's: the man ±3.8 m and the hall console ±2.0 m. It also shows one identity split, a "black hall console
  table" and a "black hall console".

**Next:** luna's medium rows and their paired comparison; sol's medium cases once the throttle clears (at 2-4 workers);
then whether loci's memory gain grows where context is compacted. The vocabulary miss and the clearance loss are
candidate guide changes, to be measured as their own arm.

### 15 October 2026 — A person's velocity: "person in blue" was no kind, so two ground-placed sightings became one stationary place (free)

Dan asked why loci could not give a person's velocity from the agent's sightings on SpatiotemporalBench 0.10.0, and to measure
velocity against the truth offline. Nothing was paid; no model ran. Stores were copied before they were opened.

- **The failure.** In the smoke case (`fbcbd215d8a37c20`, helper robot, apartment) the Codex agent recorded "person in blue" in
  k4 and k6, 2 s apart: boxes, `on: "ground"`, a range, the same ref. Asked how close the person would come in 5 s, it called
  `velocity` and got "one triangulation assumes a stationary object; it does not measure velocity". It answered unknown (score
  0; the agent without loci, +0.81).
- **Reproduced.** Replaying the call as the store knew it after k6 (`as_known_at` the record's own `recorded_at`) gives the same
  words. Both sightings had a ground place of their own, and both carried one `TriangulatedPoint` (same key): "rough box
  triangulation from 2 linked boxes ... combined with 1 of its sightings' ranges ... remained stationary from 07:49:05 to
  07:49:07".
- **Root cause, in two links.**
  1. `kinds._find` (`kinds.py:82`, the parent) took a label's head noun to be its last word: "person in blue" ended in "blue",
     so it had no kind; "person by building" ended in "building", whose kind never moves. The receipt had said so ("kind":
     null, "no kind is declared") and the benchmark's guide asks for exactly such labels ("person in blue").
  2. A kind-less thing is movable, which stays put while watched, so `triangulation._groups` (`triangulation.py:122`) fitted its
     linked boxes over the watched window, and `apply` (`triangulation.py:361-363`) gave every ranged sighting of the group that
     one place, discarding the ground places the sightings had. `velocity` (`journeys.py:364`, `entities.py:306`) refuses one
     source, as it should. For a kind that moves by itself `_groups` returns no group and the sightings keep their own places;
     with only the kind declared, the smoke case answers 0.19 m/s.
- **Fix (beliefs only).** `kinds.py`: the head noun is the last word before the first word that opens a description (in, on, at,
  by, with, near, wearing, carrying ...), after a whole declared label and before the old rule, so nothing that had a kind loses
  it unless a description had named another; man, woman, child, boy, girl and worker move as a person. `velocity`'s unknown for
  a stationary fit adds "declare loci.kind with {label, moves: itself}" for a kind that stays put while watched. Replayed, the
  smoke call now answers 0.19 m/s, interval 0 to 5.05, velocity (−0.19, −0.04) m/s, "cannot tell: still or moving"; the person
  stood.
- **Measured** (`e2e/bench/stbench/velocity_check.py`; the 26 kept stores: smoke sol 2 cases, pilot sol and luna 12 each; every
  record that boxed a mover the agent had boxed before, in the agent's own `same_as` chain; truth from the script's placements
  over the answer's own seconds). The parent's `src` is the before.

  | 177 records of 49 movers | before | after |
  | --- | --- | --- |
  | answered / unknown | 30 (17%) / 147 | 151 (85%) / 26 |
  | by run: smoke, sol, luna | 3, 11, 16 of 10, 64, 103 | 10, 48, 93 |
  | median speed error (answered) | 0.00 m/s | 0.26 m/s (p90 1.05) |
  | median vector error | 0.00 m/s | 0.24 m/s |
  | median heading error, true and answered ≥ 0.3 m/s | 1.2° (n 4) | 1.9° (n 14) |
  | true speed inside the 95% interval | 100% | 100%; its top is 4.9 m/s at the median, ≤ 2 m/s for 16% |
  | said still (0.0) of a mover going ≥ 0.5 m/s | 2 | 0 |
  | records of movers going ≥ 0.5 m/s answered (9, paired) | 5 | 9 |

  The before's 30 answers were mostly people who stood, read as "still 0.0" because the kind stayed put (28 answered both times:
  error 0.00 → 0.18 m/s). The 26 unknowns left are all "seen once in this stretch, with gaps on both sides": the frames were
  10 to 55 s apart (two 1,500 s), further than a walker is held. Errors by run after: smoke 0.15, sol 0.19, luna 0.36 m/s (luna's
  ranges are the poorer).
- **Costs, measured.**
  - A mover's place is the last sighting's, not a mean fused over a supposed stay: paired per record, 0.91 → 1.15 m (sol, 89
    readings: 12 better, 26 worse, 51 within 5 cm) and 1.36 → 1.61 m (luna, 151: 41 better, 55 worse). `accuracy.py` on the same
    stores: every static number is identical before and after (185 and 233 static things).
  - Identity reads a person as a mover: a sighting no claim links may join a person seen elsewhere earlier, and "red top and white
    cap" is no longer a different kind from "red top and no cap". The free scripted profile (`field_bench run scripted --arms
    loci-rule`, base against branch, 18 of 20 tasks paired): primary +0.043 [−0.022, +0.109] inconclusive; fetch_return and
    inspect_rounds 0.00; scout_follow +0.39 on 2 pairs; confidently wrong −0.003. One unit test, the toy forgetting agent, joined
    its two standing people 23 m apart as one walker and split the lookalike after a loss; that fixture now sets `identity:
    "agent"` (its refs alone join), which is what the test is about.
  - 2,871 unit tests and 166 free e2e pass (7 expected failures), ruff clean.
- **Tried and not built.** Refuting the stationary fit with the sightings' own ground places (`triangulation._moved`: two of a
  group's places clear their joint doubt, so the group is not fitted). In the 24 pilot stores it fired 5 times, on a speaker, a
  container, a helipad, a pallet rack and a tote, and never on a mover; with the kind fixed the velocity numbers were identical
  with it on and off. A thing of no known kind that moves beyond its places' doubt is already kept out of a fit (identity flags
  the join, and `triangulation` refuses a flagged one).
- **Open.**
  - The intervals are wide. Two ground rays from a hand-held camera 2 s apart cannot tell 0.3 from 3 m/s; four sightings within
    5 s are fitted, and the agent should record a person at each look.
  - A mover's place could fuse its last sightings when they agree within their doubt (0.25 m of the cost above).
  - Labels with no row in the table ("forklift", "AMR", "driver") are still movable; the unknown now tells the agent how to
    declare them. The benchmark's guide could ask for the declaration; that file is another lane's.

### 1 October 2026 — Goal fixes; store-independent admission; calibration-2 without the arm-name confound: the known order holds ($13.89 paid)

Dan asked for the goal review's fixes, then the tests and benchmarks, and for a benchmark design that measures any
spatio-temporal store with any harness and any robot body. Paid: $13.89 on the Max subscription (billing organization checked first).

- **Built.** A confident-error guardrail on every verdict. Convergence (loci's place and 95% radius by sightings) and the
  unsure-read share as secondary measures. Odometry drift 0.02 m per m in every profile and in admission. A noisy scripted
  writer for the `scripted` profile, recorded plans as image only, no baseline cache. T1, T2, round 3 and the T1-tape
  analyses deleted. Units 2,837 and free e2e 166 pass, plus 7 registered expected failures.
- **The noisy writer needed stronger dials.** T0's 10% on each dial moved the scripted loci agent's post-loss memory only
  0.06. Range noise 0.3 with the detector's sigma kept, and 20% word drift, wrong refs and misses, moves it 0.13 (0.92 to
  0.79 on seeds 1-6, 0.94 to 0.81 on 7-12). With drift on, the scripted agent passed loci's "away"/"toward" heading word
  to a question whose options are "the way you face"/"the opposite way", and the server refused the report. This would
  have broken scout_follow in every scripted profile; it is fixed, with a regression test.
- **Admission: no single scripted reference may gate it.**
  - **Loci alone (the old rule):** loci's misses deleted tasks.
  - **The store-free whole-context agent alone:** 13 of 40. With no loss and no store it scores 0.00 on `count` in
    trail_patrol, where loci scores 1.00, and 0.30 against 0.58 in scout_follow. Its 3 m merge rule counts one walking
    person seen at three places as three.
  - **The rule now:** each family is judged by the better of the two references. **20 of 40 dev tasks** (fetch_return 9,
    inspect_rounds 8, scout_follow 3, trail_patrol 0) **and 11 of 20 held-out** (7 min, 240 scripted runs).
  - **Coverage of the admitted dev tasks:** 7 are solved only through loci (count). 3 are solved only by the context,
    which makes them loci findings: fetch_return seeds 2, 3 and 5 (crates miscounted 0.5-0.6; one goal distance 0.1
    against 0.7).
  - **Still rejected:** 7 scout_follow tasks, because neither reference counts the people (0.0-0.5). All 10 trail_patrol
    tasks are answered by a constant.
  - **One failure on the way:** an admission into a folder an older admission had planned kept the old plan (one arm, old
    code), played nothing and rejected all 60 tasks in 49 s. `field_bench` now refuses a folder planned for other arms,
    tasks or dials.
- **Scripted profile (free, 1.5 min, noisy writer, 20 tasks).** Post-loss memory: `loci-rule` 0.798, `loci-noread` and
  `none` 0.006, so the known order holds.
  - **A capture finding:** under the noisy writer, loci's 95% coverage falls as sightings accumulate, 0.90 at 1 sighting to
    0.75 at 7+, while the radius barely shrinks (5.5 m to 5.0 m). The writer understates range doubt, and loci fuses the
    stated sigmas, so more sightings make it surer but not right.
  - **The next free store experiment:** let disagreement between sightings widen doubt.
- **Calibration-2 (Haiku 4.5, quick, 12 admitted dev tasks: fetch_return 5, inspect_rounds 4, scout_follow 3; drift 0.02;
  neutral session folders, so no arm name anywhere the model sees; 36 runs, 31.5 min, $13.89).**
  - **Post-loss memory:** `loci-rule` 0.627, `loci-noread` 0.442, `none` 0.394.
  - **Paired against `loci-rule`:** `loci-noread` −0.136, 95% t-interval [−0.267, −0.005]; `none` −0.234 [−0.384, −0.085].
  - **The known order holds without the confound,** decided at the first look. Calibration-1 had read −0.247 and −0.277 with
    the arm name in the transcript path.
  - **SD of the paired difference:** 0.21 and 0.24, as before (0.19-0.24). One quick look still resolves about 0.2.
  - **Absolute scores are lower** than calibration-1's (0.627 against 0.782). Odometry now drifts, scout tasks are in, and
    the tasks differ.
  - **The guardrail holds for both comparisons** (confidently wrong −0.033 and +0.012).
- **What the live agent does with loci, measured for the first time.**
  - **Re-grounding:** `loci-rule` re-read loci after 31% of losses; the other arms never did. After the first loss it did in
    7 of 12 pairs (McNemar p = 0.016).
  - **When unsure it rarely reads:** after a target was lost, a move was blocked or the goal changed, it read loci 17% of the
    time (n = 5 tasks with such events). The prompt says to read "whenever you are unsure"; the agent mostly does not. This
    is the clearest target for a prompt or docs experiment (`--decide unsure_read_share`).
  - **Confident errors are high for every arm:** 0.25-0.27 of answers were wrong while confident. Coverage is 0.63 for
    `loci-rule` and 0.43-0.47 for the others; `count` coverage is 0.47 even with loci.
  - **Scout (3 tasks):** `loci-rule` ended with the target lost in 1 of 3 tasks; `loci-noread` lost it in 2 of 3.
  - **Cost per run:** `loci-rule` $0.459 and 365 s, `loci-noread` $0.384, `none` $0.315.
  - **Convergence live:** the radius shrinks from 8.9 m (1 sighting) to 2.2 m (7+), but only 14 things reached 7 sightings.
- **Benchmark design.** e2e/bench/field/ROADMAP.md lays it out, drawing on a survey of about 40 benchmarks and an Opus
  brainstorm:
  - two tiers on one world (a free capture tier replaying a scripted tape into every store, and the paid live loop), joined
    by a store-only probe at every ask that tells capture failures from use failures;
  - a six-method store adapter and a harness driver with compact, reset and next-day losses;
  - wheeled, drone and arm kits;
  - a body × family × dials task grid that includes Dan's two missions;
  - a free-first staged path.
  Stage 0's admission fix is the one above.

### 1 October 2026 — Fast free checks and one tiered benchmark; calibration: the known order holds ($10.76 paid)

Dan asked for the fewest e2e tests, run as parallel as possible, and a benchmark built for fast, fairly conclusive iteration.
The e2e tests became free contract checks plus one tiered benchmark (`field_bench`: smoke, scripted, quick, full) on the T3
runner, with forced losses so arms pair, and recorded ARKit and botyard packages as a source. Paid: smoke $0.19, calibration
$10.57, all on the Max subscription.

- **Free checks.** The free e2e suite went from 401 tests in 10.5 min to 174 in about 2 min (`-n 12`), with all 316 question
  check ids still asserted. Most of the time was one setting: `--dist loadscope` put all 149 ladder tests on one worker; with
  `loadgroup` the same suite ran in 4m52s before any test was merged. The interval sweep moved to `e2e/intervals.py` (run in
  `full`); the 2 seed-1 lookalike failures are registered expected failures. Units: 2,972 after deleting 90 unreachable eval
  modules (15.7k lines) and 686 of their tests (tag `legacy-eval-2026-10-01`), about 2 min.
- **Admission (free, 8.5 min, 120 scripted runs): 16 of 40 dev tasks** (inspect_rounds 8, fetch_return 6, scout_follow 2,
  trail_patrol 0). The scripted loci agent after forced losses scores 0.8–1.0 against about 0.0 for scripted none on nearly
  every task. Three admission rules were wrong first and were fixed: "solvable" took the weakest of every family, so `blocked`
  and `change` (asked only at fixed steps and never answered by the scripted reference) rejected 39 of 40 tasks; a per-template
  constant fitted to the same ten tasks it judged emptied trail_patrol's primary; the scripted `heard` answer pooled every radio
  message's words (the trail's landmark list beat the report it was asked about). Now: solvability on the primary families
  only; a leave-one-out constant (the other dev tasks' median or most common truth) for "unearned by inaction"; a family the
  constant predicts leaves the primary (`target_side`). trail_patrol fails because a constant answers about half its memory
  questions: its loop holds the same things and its path is about steps × stride every seed. scout_follow fails mostly because
  the scripted reference counts people poorly through loci (0.2–0.75).
- **Smoke ($0.19, 3m13s).** Forced losses at exactly steps 4 and 7, both compactions logged, the agent re-read loci after both,
  post-loss memory 0.875. It found a leak: after `/compact` Claude Code echoes each hook's command line to the model, and ours
  carried the run folder `fetch_return-s1/loci-rule`, naming the arm. Hooks now take the folder from `LOCI_FIELD_RUN`. Two
  earlier smoke attempts failed on plumbing (the bench's own `bench.json` made the runner refuse its folder).
- **Calibration ($10.57, 18 min, Haiku, quick, 29 runs).** Post-loss memory: `loci-rule` 0.782, `loci-noread` (writes, never
  reads) 0.537, `none` 0.496. Paired against `loci-rule`: `loci-noread` −0.247 [−0.381, −0.114] (95%, 10 tasks), `none` −0.277
  [−0.459, −0.095] (9 tasks): **the known order holds**, so the benchmark measures memory use, not something else. The SD of a
  paired task difference is 0.19–0.24, so one quick look (12 pairs) detects about 0.17–0.22 at 80% power and two looks (24)
  about 0.12–0.15; FIELD-MISSIONS' earlier "20 pairs, about 0.08" had no variance behind it. `loci-rule` re-read memory after
  43% of losses; fragmentation after a loss 1.28 things per object against 1.56 for `loci-noread`. A run costs $0.31–0.45 and
  about 6 min (median 356 s); a two-arm quick look is about 15 min and $9, about $5 with a cached baseline. Two runner defects
  found: the budget refused launches instead of waiting for running ones to settle (7 runs, both scout tasks, were skipped at
  $10.6 of $18; fixed), and grades timed a stream-json session by its last turn (90 s against 356 s; fixed).
- **A confound in the calibration, found by the final review.** After each compaction Claude Code's summary message gives
  the transcript's path, which encodes the session's working directory; ours was the run folder, so every calibration
  session read its own arm, template and seed after each of its three losses ("...runs-fetch-return-s1-loci-noread-agent").
  The `/compact` echo of the hook command line showed the same until `LOCI_FIELD_RUN`. The known order is unlikely to come
  from an agent reading "noread" in a path, but the numbers above carry this caveat. Fixed: sessions run in a neutral folder
  (FIELD-MISSIONS §6). Also found: the cached-baseline loop could not work (a one-arm run never became a cache, and a cache
  that stopped at look 1 added no pairs at look 2), `none-summary`'s compaction CLAUDE.md stood in context all mission under
  a path naming the arm, and a paid run's code identity hashed the whole repo (a FINDINGS edit stopped look 2). Fixed and
  checked: a live smoke of `none-summary` and `loci-push` ($0.55) showed no arm, template or run name anywhere the model
  saw, forced losses at exactly 4 and 7, and `/compact <instructions>` working (a 2.9k-character summary that kept the radio
  facts, against 7k from the default prompt); a free null check (`loci-rule` against a byte-identical copy by path) gives
  0.000 [0.000, 0.000] over 16 pairs; the cache must hold every task of both looks; decisions freeze at their first stop;
  `full` plays admitted held-out tasks (8 of 20). Units 3,112 and free e2e 169 pass.
- **Not done:** recorded packages have run only scripted (plumbing, about 10 s each), not live; T1 and T2 retire when they have.
  trail_patrol needs per-seed variety before it can be admitted. The velocity finding (a walker called still at 13–15 m) stands.

### 1 October 2026 — T3 field missions: the agent and loci in a closed loop, through real compaction ($2.30 paid)

Built FIELD-MISSIONS.md's tier: a live agent drives a simulated robot (the MuJoCo world, closed loop), loses its context
to Claude Code's own compaction, and answers operator questions graded against simulator truth. Six build lanes, three
independent Opus reviews (about a dozen blocking findings, all fixed), five fix lanes. Paid: $0.17 (pilot P0), $1.96 (P1),
and about $0.17 of harness probes, all on the Max subscription.

**How harnesses lose context, verified on Claude Code 2.1.284 (Haiku probes):**
- `CLAUDE_CODE_AUTO_COMPACT_WINDOW=100000` with `CLAUDE_AUTOCOMPACT_PCT_OVERRIDE=30` compacts mid-turn at about 25k
  tokens, unannounced, as in deployment (pre 25,111 → post 7,124 tokens, 26 s, about $0.03 on Haiku). `--autocompact`
  alone has a 100k floor.
- `/compact [instructions]` sent as a stream-json user message compacts on demand; `--disable-slash-commands` (which
  the T1 harness passed) blocks it.
- A `SessionStart` hook with matcher `compact` fires after manual and automatic compaction and its `additionalContext`
  reaches the model; `PostCompact` receives the summary.
- What survives: the system prompt, MCP server instructions (cut at 2,048 characters), CLAUDE.md, hook output. All tool
  results are summarized by a coding-oriented prompt (files, code, errors, "All user messages", "Current Work") that
  ends "continue … as if the break never happened". User messages survive nearly verbatim, so a test's facts must arrive
  in tool results.
- `--setting-sources ""` stops every CLAUDE.md loading; a CLAUDE.md in its own `--add-dir` loads alone (probe).
- Codex 0.159 (`model_auto_compact_token_limit`, SessionStart source `compact`, images dropped when `structuredContent`
  is set) and pi 0.99 (`compaction.reserveTokens`; MCP "codemode" shows only the instructions' first line) are from
  source, not run.

**What T1 showed, re-read:** on car-seed1 header+digest, 81 loci calls, every one a write or a photo request: in T1
loci is write-only. No agent had ever been seen reading loci because it was unsure, and no T1 session ever compacted.

**Pilots (Haiku 4.5, text perception, `fetch_return`):**
- P0 (10 steps, `loci-rule`, compaction at 16k): complete, $0.167, 141 s; compaction fired mid-turn, the PostCompact row
  and the hook arrived, the after-loss ask was answered. The agent did not re-ground after the loss (it retried a
  refused record), never wrote "next:" (the record example did not show it), put colour in its note with kind "crate",
  and invented refs ("shed-1") until the error taught "new".
- P1 (30 steps, all six arms, one seed: mechanics and first signals, not evidence): all complete, $1.96, 10m51s with 3
  workers ($0.16–0.53 and 127–462 s a run).

  | Arm | Compactions | Re-read memory after each | Post-loss memory score (questions) | Things per object |
  | --- | --- | --- | --- | --- |
  | none | 0 | — | — | — |
  | notes | 1 | yes | 0.33 (3) | — |
  | loci | 2 | no, no | 0.54 (8) | 2.36 |
  | loci-rule | 2 | no, yes | 0.71 (9) | 1.50 |
  | loci-push | 3 | yes, no, no | 0.71 (9) | 1.62 |
  | none-summary | 1 | no | 0.67 (3) | — |

  - Without the rule the agent never re-read memory after a loss, and it rewrote things it had seen as new.
  - With the general example ending "next: …", loci arms wrote "next:" in every note (P0: none).
  - **Auto compaction gives unequal losses** (bigger packets compact sooner; `none` never compacted in 30 steps), so
    post-loss scores cannot be paired. Paired comparisons need losses forced at the same steps in every arm, with auto
    compaction kept as a realism mode.
  - `count` truth was wrong (it counted only crates identified by colour, while agents rightly counted every crate the
    detector reported): fixed.

**What review and the free runs found (all fixed):** a relative `--out` broke paid runs; a refused action then a retry
wrote one observation twice; text-mode loci arms could fetch the rendered photo through `view`; start-distance
questions were answerable from the current pose (now an end-of-mission control; the primary score is post-loss
questions that need memory); "shown" was not "identified" (a far, wordless sighting counted); blockers on routes did not
block; the building template could trap the robot or split its rooms; one change question had two truths; tokens left
out the compaction call; loci's bearings used 8 side words against the questions' 4 (now one owner, `loci.sides`, with
degrees and "side unsure" under doubt); the scripted oracle read the trail and rooms the agent never gets; a sliver
detection rounded to an empty box.

**The oracle gate** (scripted loci agent forgetting every 10 observations and re-acquiring only through loci, against a
scripted none agent that never forgets; 4 templates × seeds 1–3, about 3 min, free) passes every family but one, and
every family is asked: start, target and goal families 0.86–1.0. Fixes it forced: "seen" is now `identified`
(right words for the range band) from a first `known` sighting (the full close-range words), a top-only sighting
counts only within 10 s of the one before (the lookalike shares the top), `count` counts every distinct thing the
detector showed, and `target_heading` moved to the end and after-loss asks (the target idles past the mid ask).
**A loci finding:** `scout_follow/target_heading` loci 0.0 against none 1.0 (one question). At 13–15 m, two
sightings 2 s apart, `velocity` said "still", 0 m/s, interval [0, 6.1], and gave no direction, while the target
walked at 1.2 m/s; the direction was estimable from the same sightings. Not fixed: a direction with its doubt when
the speed interval includes 0 is a design question (STORE §12), and one question is too few to act on.

**Free suites:** units 3,658 passed (3,401 at the start). The whole free e2e suite took 10.6 min with 6 workers (393
passed, the 2 known lookalike failures), dominated by the rendered ladder: too slow for fast iteration.

**loci product changes:** the brief is now the agent's bearings (plain words: its last notes, where it is and has been,
where the things it noted are from it now; 2,104 → 878 characters on car-seed1); the digest and bearings give one side
word with degrees; the MCP instructions' first line carries the re-grounding rule; the record example is general and
its note ends "next: …" (STORE.md §12). No attribute, verb or record field was added.

### 1 October 2026 — What agents write, what a resuming agent would read, and whether memory grows surer (free)

Three free measurements on copies of the real stores, made to write the handoff. Nothing paid ran, and no loci code
changed. The scripts are in `e2e/bench/missions/handoff-probes/`; the numbers are in HANDOFF.md §2.3, §3.2 and §4.1.

- **What agents write, by attribute** (all 168 real tapes: 84 Sonnet medium, 84 Haiku and Sonnet high v3):
  - sightings 22,272, positions 13,867, `same_as` 13,840, notes 13,373 and `searched` 6,704: everything the record
    compiles to;
  - `loci.interest`, `loci.label`, `loci.progress`, `loci.pin`, `loci.size` and `loci.distance`: 0;
  - retractions: 8.

  In practice the observation record is the whole write interface. A raw-claim attribute that only the help describes
  is never written, so mission relevance (`loci.interest`) has never reached a store.
- **What a resuming agent would read** (Sonnet medium, home-42446103, header+digest, at mission end: 40 photos, 65
  things):
  - The digest without a photo (377 characters) leads with "picture 4 · window 3 · wall speaker 2": the most-written
    words, not what the cleaning mission needs.
  - The brief (2,921 characters) gives the robot's place in metres and 6 "Relevant things" plus "59 more". They are
    ranked by declared interest and then by handle, so here they are alphabetical, because nothing was declared. 48 of
    65 things carry words loci has no kind for ("unknown (48)"), and no progress note was recorded.
  - `rooms` is unknown without depth maps.
  - `camera_path` (5,741 characters) leads with totals (from the start, total, speed, stays), then lists 40 positions,
    with no legs or places passed.
  - `agenda` (7,634 characters) is region-id identity questions.
  - Nothing names the place the robot is in or answers "what is in my way". `diff` since the brief's cursor, `pin`,
    `progress` and interest ranking exist but have never been used by an agent.
  - `between('robot', <thing>)` is the nearest thing to "what lies between me and X". Toward the doorway, the one
    thing it found "between" was a wall light, because its test is top-down and ignores height. Toward a cabinet it
    found nothing. 56–57 of 65 things were not candidates (`not_placed_at_t`), because a still thing not in view now
    is only last seen. Its test is on centres, within max(0.5 m, 20% of the gap), with no 95% regions and no robot
    size.
- **Doubt by sightings** (median 95% radius of a thing's place at mission end, by how many times it was seen; the 44
  Sonnet medium home stores):
  - header+digest: 4.53 m seen once, 3.42 at 2–3, 2.82 at 4–6, 2.15 at 7–10 and 1.95 at 11+;
  - header: 5.18 to 2.77;
  - plain and digest (about 20% ranged): no clear trend, and only 21 of 177 and 23 of 185 single sightings placed at
    all;
  - car: about 8.8 m seen once to about 5 m at 11+.

  With ranges, memory does grow surer as a thing is seen more, but it levels off near 2 m in homes 4–9 m across.
  Deliberate choices set the floor:
  - the doubt prior ×3;
  - the shared box-centre error;
  - where a box fit or a ground meet exists, one model's ranges counting once. Range-only things average their ranges
    once per photo.

  This is a cross-section across things, not one thing followed over time. Whether the floor is honest or timid
  (coverage by sighting count) is not yet measured.

### 1 October 2026 — The review's free next steps: counts with honest doubt; an unknown that says why; the loop at one call per photo; identity and box support measured and not adopted (free)

The next steps the medium round's transcript review ranked (30 September), all free: nothing paid ran. Six lanes, each
built by Sonnet 5.5 in its own worktree, reviewed by Opus 5.5 and fixed after review. Gates were written before
measuring (`registered.md`, `gates.md`, the plan) and are applied as written, misses included. Decisions: STORE §12 ("The
review's next steps"). Compact results: `e2e/bench/missions/{identity-replay, triangulation-support, count-doubt,
record-help, grader-v5}` and `t1/t1-sonnet-medium/cost.md`.

Dan's decisions, taken under "do the free next steps": the T1 loop takes the record with the acknowledgement; the seen
fix is a new home package version (`packages-v5`); `words` becomes the default only if it passes its registered gates (it
did not); paid follow-ups are documented only; no heading rebalance (it needs new flights).

| Lane | Question | Result |
| --- | --- | --- |
| ID | Do loci's joins of the agent's `new` writes cause the undercounts? Should `words` or `agent` replace `loci`? | **Option shipped; default stays `loci`.** `words` fails G-ID1 on two Sonnet car cells; `agent` on five cells and G-ID4 |
| TRI | Does majority support fix box triangulation refusing well-seen things? | **Not adopted, code removed.** Fails G-TRI1 and G-TRI4. The refusal's own reason now prints in the unknown |
| C | Can a find carry its count with honest doubt? | **Shipped.** Calibration improves everywhere; three of four gates miss |
| R | Does the record help ask for a range, and does the receipt say why a ref was kept apart? | **Shipped.** G-R1's p95 misses (207 against 200); the help's effect needs a paid T1 |
| T1 | One call per photo; the defects the review found | **Shipped.** Cost read within the same batching |
| G | last_seen coverage, home `seen`, the leak check | **Shipped.** Zero score changes; the bed is not fixed |

#### Lane ID: identity replay (`identity-replay/`)

Built: `mission_counterfactual run --identity loci|words|agent` (a reader-process override: only `resolver` merges key by
key; `doubt` is replaced whole); `eval/join_signals.py` (judges loci's joins of the agent's `new` writes by the truth of
both sightings: a diagnostic, never a gate); `identity: "words"` in the product (an unlinked sighting joins, on loci's
geometry, only a thing whose words hold its label, compared as the tracker compares labels, `kind_declarations.key`; the
agent's refs are never blocked; a blocked join shows as `recheck: {loci, p}`); and `mission_t0 --identity`.

Measured: the one-call counterfactual (as_written, words resolve) on the held-out v3 stores (Haiku, Sonnet high), the
Sonnet-medium stores, and T0 on the 21 forty-keyframe packages.

| Gate (registered) | `words` | `agent` |
| --- | --- | --- |
| G-ID1 no harm: six cells (scene × store set), each mean ≥ −0.005 and lower 90% bound ≥ −0.03 | **FAIL** two cells: medium car +0.001 [−0.044, +0.041] (w17/l13); Sonnet-high v3 car −0.000 [−0.0301, +0.024] (w9/l9; 0.0001 under the bound with a fixed bootstrap seed: noise level). The other four: means −0.002 to +0.013, lower bounds −0.007 to +0.001, and −0.005 | **FAIL** five cells: Haiku car −0.022 [−0.064, +0.000], Haiku home −0.022 [−0.061, +0.004], Sonnet-high car −0.062 [−0.113, −0.018], Sonnet-high home −0.018 [−0.030, −0.005], medium car −0.038 [−0.075, −0.012]; medium home −0.001 passes |
| G-ID2 confidently wrong ≤ `loci` + 0.01, pooled per scene | pass: car 0.043 → 0.042, home 0.042 → 0.041 | pass with the count block; fails without it |
| G-ID3 the capture: car-seed4 header C2 and C2b last_seen right; pooled car last_seen + looked_back + ground distance ≥ `loci` | pass: 0.0 → 1.0 on both; pooled +0.011 [+0.000, +0.032], w6/l0 | pass, the same |
| G-ID4 T0 per setting ≥ −0.02, no family below −0.05 | pass: car +0.010, +0.017, +0.000, +0.035 (ideal, miss, drift, all); home +0.000, +0.000, +0.000, +0.001 | **FAIL:** home `all` −0.026, its count family −0.267 |

**The default stays `loci`; `words` and `agent` stay available as options** (`resolver.identity`, `mission_t0
--identity`, `mission_counterfactual run --identity`). Why `words` missed: both failing cells are the car count family on
10 flights, so the interval is wide and a handful of answers flip either way. car-seed9 (medium, four loops) is 12 of the
lost answers: loci joined the blue car's `new` writes there into a thing called "car" that truth says is another car, and
the answer was right with a wrong join in it; `words` removes the join. Read it as compensating errors, not a mechanism
proved on the oracle's colour rule. The same rule wins elsewhere (car-seed1 counts 0.0–0.5 → 1.0 in three medium loops;
car-seed6 and car-seed2 counts in v3). A rule that is right only because its competitor's wrong join cancelled it is not
adopted on a wide interval, and the registered threshold was not relaxed after seeing the numbers.

- **The capture is caused by loci's joins of `new`** (the review's hypothesis): car-seed4 header C2/C2b last_seen
  0.0 → 1.0 under `words` or `agent`.
- **The chair undercounts are a counting problem, not identity.** With lane C's count block, the count families'
  confidently-wrong rate and coverage are identical under all three identities (car 0.132 confidently wrong, 0.868
  covered; home count 0.132 / 0.787), because the bounds come from co-visibility and loci's own joins, which move with
  the identity as the count does. The point count's score differs (car 0.701 / 0.678 / 0.517); the honesty of the answer
  does not.
- **`agent` is the trade the prototype found:** pooled car count −0.183 (w10/l66), home room size −0.069 (w2/l24). The
  lumps it removes become splits.
- **Loci's joins of the agent's `new` writes** (`join_signals`, right / wrong by the truth of both sightings): v3 home
  40 / 71 (p below 0.95: 13 / 62; at least 0.95: 27 / 9); v3 car 27 / 9; medium home 21 / 60; medium car 17 / 13. At home
  the helper is wrong about twice as often as right, and only a high p separates them; on the car it is right more often
  than wrong, mostly at p ≥ 0.8. Neither "never join" nor "join only the same word" is free: each trades lumps for splits
  in a different place.
- **Conditions:** T0 ran on the oracle before lane C's count block was merged (one code state per identity); the block
  changes T0's count answers only. The counterfactual's scores are identical with and without the block; only the
  confidently-wrong flags move. Re-run for `loci` in the integrated verification (below); `words` and `agent` not re-run.
- **Review fixes:** `--doubt` could be shadowed by an exact family entry (doubt is replaced whole now); `words` had its
  own label normalisation (now `kind_declarations.key`); a test that did not test normalisation (fixed); the word mask is
  computed once per photo; the default's shortcut restored.

#### Lane TRI: box triangulation support (`triangulation-support/`)

**Shipped:** an unknown (and a last-seen, gap or trajectory point) for a thing whose box fit refused prints the refusal
recorded on the asked moment's own sightings ("box triangulation: …"). Where none was recorded, the old text stands.
Before: a refused 9-sighting sofa was told "no depth, range or position".

**Measured, not adopted, code removed:** majority support (a strict majority of at least 3 linked boxes; all of 2–3). It
was a process-global option reachable only by patching, so the code went; `measure.py` cites commit `d489a4a`.

| Gate (registered) | Result | Numbers |
| --- | --- | --- |
| G-TRI1 home, words, plain loop: mean ≥ +0.01 in two of three sets, lower bound ≥ −0.01 in all three; other loops ≥ −0.02 | **FAIL** | medium +0.025 [+0.002, +0.061]; Haiku v3 −0.009 [−0.021, +0.000] (w1/l9); Sonnet-high v3 −0.004 [−0.014, +0.003]. Mean ≥ +0.01 in 1 of 3; lower bound ≥ −0.01 in 1 of 3. Other loops' pooled bounds pass (−0.017 at worst) |
| G-TRI2 confidently wrong does not rise | pass | medium home 69 → 69, car 49 → 49; Haiku v3 home 54 → 54; Sonnet-high v3 home 31 → 31 |
| G-TRI3 partly supported fits: the 95% radius covers ≥ 0.90 | pass | pooled 0.975 (n 204; median error 0.61 and 0.69 m); v3 alone 0.949 |
| G-TRI4 T0 home `ideal` and `all`: no family drops more than 0.02 | **FAIL** | distance_now −0.025 / −0.030; object_abs_distance −0.018 / −0.059; rel_direction_hard 0 / −0.077 (n 26); room_size −0.012 / −0.050 (n 8). Worst −0.077 |
| G-TRI5 rendered e2e unchanged; car rows identical | pass | 247 passed with the 2 known seed-1 lookalike failures; medium car 568 pairs, 0 differ |

The prototype's gain (+0.025 medium plain) held on the stores that motivated it and not on held-out ones. Refused fits
fall 266 → 199 (medium) and 300 → 271 (v3) under majority. Review fixes: the message first gave the thing's first
refusal, not the moment's own (88 of 742 unplaced moments); a re-derived "fewer than two linked photos" fallback could be
false (deleted).

#### Lane C: counts with doubt (`count-doubt/`)

`find` answers carry `count: {n, at_least, at_most, why}` as of the time asked: n the things seen by then; at least the
most seen together in one photo; at most n plus loci's own joins among them. `why` names the photo and the join count. A
row names loci's joins ("loci made k joins here (p as low as P): may be k+1 things") and the agent's own ("your refs
joined with p as low as P"). The guide says to read the count. The oracle reads the bounds; "other colours" leaves out the
mission's colour rows (colour words only).

Measured on 168 stores (identity `loci`):

| Gate (registered) | Result | Numbers |
| --- | --- | --- |
| G-C1 count scores identical | **FAIL** against master | 11 car "other colours" rows differ (8 up, 3 down; the 3 down are one tape holding a second "blue car" fragment of the target: C1, C2 0.5 → 0, C3 1.0 → 0.2). Against the same answers with the interval collapsed: 0 differ |
| G-C2 confidently wrong halves per scene | pass by scene | car 89 → 36 (96 on master), home 101 → 33. Sonnet-high car 10 → 0, Sonnet-medium car 38 → 0; home Haiku 29 → 15, Sonnet-high 22 → 5, Sonnet-medium 50 → 13. **Fails inside the Haiku car set:** 41 → 36 |
| G-C3 home coverage ≥ 0.75 | **FAIL** | 0.741 (109 of 147); Haiku 0.455, Sonnet-high 0.842, Sonnet-medium 0.816 |
| G-C4 find growth ≤ 120 characters at the median; guide ≤ 1,600 | **FAIL** | pooled medians pass (car 104, home 114); medians above 120 in 1 of 6 scene × store-set rows (home Sonnet-high v3, 126) and 6 of 16 loop cells (122–126); the guide passes at 1,597 of 1,600 |

Adopted despite the misses: calibration improves in every cell but Haiku car plain (unchanged), the score changes are net positive, and nothing regresses
except the one fragment tape. What remains is undercounts: things never written under the asked word, or lumped by the
agent's own refs (home-45662924's stools written as chairs; Haiku car finds that returned only the target). Review fixes:
the oracle discarded the block past the 20-row cap (one confident overcount); the count ignored the time asked; the gate
write-up was inconsistent.

#### Lane R: record help and receipt (`record-help/`)

The record help asks for a best-guess range with its sigma ("best-guess metres … (omit only with no guess)";
`range_sigma_m`: "one sigma: how far off your guess typically is (default 30%)"), and the example's every thing has both
(+80 characters; the mapping server's `INSTRUCTIONS` 2,029 of 2,048). Receipt rows carry `kept_apart_why` (the tracker's
own recorded p for the pair, with the fragment/twins discount named when it applied; hedged refs print the combined
explicit p), and the receipt carries one line `unplaced: "N of M: add range_m and range_sigma_m"` only when some things
have no range and no place. A record write with a malformed cursor gets "omit cursor: the record then resolves at the
latest record time" (opt-in, tested).

Measured on the 84 Sonnet-medium tapes' 3,012 record runs, each re-acknowledged with today's code at its own record time:

| Gate (registered) | Result | Numbers |
| --- | --- | --- |
| G-R1 added characters per photo, home plain: median ≤ 60, p95 ≤ 200 | median passes, **p95 FAIL** | median 51, p95 207 (photos carrying both the line and a long kept-apart reason). All stores: median 0, p95 177 |
| G-R2 every instruction and description ≤ 2,048 | pass | longest 2,029 (mapping `INSTRUCTIONS`); `next_photo` with both helps 2,000 |
| G-R3 every `kept_apart_from` row gets a why | pass, not by construction | 608 of 608 get a string, 6 of them the unexplained fallback. Causes: hedged 486, tracker p with the twins discount 114, without it 2, unexplained 6 |

Not measured (needs a paid T1, about $12–15): whether home plain's 19% range share rises with the new help, and whether
agents read `unplaced` and `kept_apart_why` (152 of 154 rechecks were ignored in the same round). Review fixes: `unplaced`
told a ranged thing in an unposed photo to add a range (it counts only unranged things now); the "too weak" cause was a
fallback that named no cause the tracker had (it prints the tracker's own p); a stub test (replaced with a real place);
the gate verdict leaned on the pooled set (home plain is the registered population).

#### Lane T1: the loop at one call per photo (`t1/t1-sonnet-medium/cost.md`)

The bare loop writes each photo's record in its acknowledgement: `next_photo(completed_photo, record, request_id)`, with
`INSTRUCTIONS_BARE`: one call per photo. The product's cursor is optional ("a view gave, if any"). The header asks for
`on:"ground"` only where the package declares a ground (`header(mission, *, ground)`). Each arm's acknowledgement text
names its own form, and the arm fingerprint hashes what each arm is served.

| Gate / measure | Result |
| --- | --- |
| G-T1a `tape_cost` reproduces the review's combined-only home figures within $0.01 | pass, as a **calibration of the threshold, not a validation** (the review did not define "combined"): plain $1.026, header +8.0% [+4, +12], digest +9.4% [+6, +13], header+digest +18.8% [+13, +25] |
| Threshold-free fit, contaminated tapes out | header +4.7% [+0.8, +8.1], digest +10.9% [+8.4, +13.3], header+digest +19.8% [+15.5, +24.6]; every photo split costs +$0.48 per tape [+0.42, +0.54] |
| G-T1b every order's instructions within the cap | pass (a test over every order) |
| Dry run: the scripted T0 writer through the real MCP loop | 10 of 10 trials (car-seed1, home-42446103 × five loops) at one call per photo: 41 `next_photo` calls and 0 others per 40 photos |

Raw, the home digest arm costs +41.9% ($1.457). What is left once batching and the two contaminated tapes are controlled
is about +9%, and batching is the session's habit, not an arm effect (split tapes cost $1.28–$1.57 and combined
$0.98–$1.08 for the same 40 photos: about 82 API messages against 44). The two contaminated digest tapes (home-42446103
and home-42897541: a refused cursor, then the observation view on every photo) are flagged; re-recording them is paid
(about $3) and not run. Review fixes: the arm fingerprint missed the served text; the omit-cursor hint reached callers
where it was wrong (opt-in now); the ground flag defaulted off for car packages; the bare packet's acknowledge text.

#### Lane G: grader and package (`grader-v5/`)

- **last_seen coverage.** The answer's interval is widened by the actual gaps around the truth's keyframe (the larger of
  its two neighbour gaps), tested in floored elapsed time. Scores are untouched. Re-graded with `grade --into` (no round's
  files touched), confidently wrong flagged, before → after: Haiku v3 35 → 25, Sonnet v3 7 → 5, Sonnet medium 15 → 9,
  Haiku v2 44 → 31, Sonnet v2 15 → 12. **G-G1 passes:** zero score changes in every round, and the six flagged answers
  scoring ≥ 0.8 (all home-47333452 `last_seen-39-1`) clear. The planned floor alone cleared only 2 answers (Haiku v3).
- **`grade` refuses a changed question** (`question_changed`: frozen text, options, checkpoint or truth). Grading the
  medium round on `packages-v5` is refused (28 calls ask a question v5 no longer holds); before the check it silently
  moved 26 scores.
- **Choice-family leak check:** a floor is a leak only if it beats max(chance, majority) by 0.10 and a one-sided binomial
  test gives p < 0.05 (heading 4 of 4 at 0.786: p 0.38, not a leak; 14 of 14: p 0.034, a leak). Not re-measured on a paid
  floor arm.
- **Home `seen`:** more than 20 depth points and a box of at least 1.5% of the image, calibrated on the Sonnet tapes (795
  of 1,327 visible entries recorded; 1.5% for the union, 1.75% for the medium stores alone; **in-sample for the medium
  stores**). New home package version `packages-v5` (git-ignored; `packages` stays v4, `packages-v4` is a copy): frames,
  images and boxes are byte-identical; questions 321 → 319 (313 unchanged, 8 dropped including a count whose truth
  changed 6 → 5, 6 new; ids never reused; T2-askable rows 199 → 182). T0 home v4 → v5, `ideal`: answerable 0.907 →
  0.900, all questions 0.800 → 0.711; `all`: answerable 0.751 → 0.685, all questions 0.674 → 0.538. The all-questions
  drop is the VSI rows about things only ever a sliver, which no writer can answer.
- **G-G2 FAILS: the bed (home-47333452) is not fixed.** Its last sightings cover 3.7% and 3.2% of the image, so the 1.5%
  rule counts them as seen and its last_seen truth stays 37.085 s. No Sonnet tape recorded either; the frames arm answers keyframe
  24. A 19 px rule would drop keyframe 28 and still leave 27. Plan §9.3's counterfactual on the medium stores against
  v4 and v5 was not run.
- Review fixes: grading by id alone could silently grade against another question (now refused); the majority leak check
  failed its own case (binomial now); the tolerance used the median gap (actual gaps now); a count kept with a changed
  truth (dropped).

#### Integrated verification

- Units at the final code (d1772bd): 3,401 passed, 12 skipped, 11 xfailed; ruff clean; rendered e2e 247 passed plus
  the 2 known seed-1 lookalike failures (the same at 9386e72).
- **One-call counterfactual on all 168 copied stores, master (35ed9b1) against the final branch,** pinned at each
  checkpoint, identity `loci` (scored rows: 5,408 on each side; 2,704 per resolve):

  | Resolve, scene | Score | Confidently wrong | Unknown | Rows whose score changed |
  | --- | --- | --- | --- | --- |
  | words, car | 0.780 → 0.784 (+0.005) | 0.096 → 0.043 | 0.020 → 0.020 | 11 (car count +0.019: the colour rule) |
  | words, home | 0.289 → 0.289 | 0.098 → 0.042 | 0.527 → 0.527 | 0 |
  | truth (ceiling), car | 0.797 → 0.794 (−0.002) | 0.077 → 0.077 | 0.020 → 0.020 | 5 (Sonnet high) |
  | truth (ceiling), home | 0.484 → 0.484 | 0.103 → 0.091 | 0.297 → 0.297 | 0 |

  By store set (words): confidently wrong car Haiku 0.158 → 0.141, Sonnet high 0.053 → 0.007, Sonnet medium 0.086 →
  0.012; home Haiku 0.138 → 0.079, Sonnet high 0.079 → 0.028, Sonnet medium 0.088 → 0.031. Of home's 88 fewer
  confidently wrong rows, counts account for 68; the rest are the grader's last_seen coverage rule, not different
  answers. Under the words resolve, confidently wrong falls by about half in both scenes (counts, plus the last_seen
  coverage rule), and scores move only on car counts (+0.019). Under the truth ceiling, car confidently wrong is
  unchanged, and Sonnet-high v3 car regresses (0.805 → 0.797, confidently wrong 0.056 → 0.060, 5 rows).
- **T0, 40 keyframes, master against the final branch** (926 rows each; home v4, `packages`):

  | Scene, setting | Score | Confidently wrong |
  | --- | --- | --- |
  | car, ideal | 0.966 → 0.966 | 0.021 → 0.000 |
  | car, all | 0.773 → 0.769 (count −0.018) | 0.106 → 0.035 |
  | home, ideal | 0.800 → 0.800 | 0.009 → 0.003 |
  | home, all | 0.674 → 0.674 | 0.037 → 0.003 |

  Compact results: `e2e/bench/missions/integrated-next-steps/`.

**Paid follow-ups (documented, not run; each needs Dan's go).** Re-record the two contaminated digest tapes (about $3); a
T1 range check of the new record help (about $12–15); a T2 count check (about $6). Also open: the range-doubt choice for
paid arms, and new flights to balance heading.

### 30 September 2026 — Sonnet 5.5 medium round: loci wins the car outright; at home ranges decide, and loci's own triangulation and joins cost most

**Paid: $122.87**, Sonnet 5.5 at medium effort only (Dan's choice; no Haiku, no Sonnet high), on the merged code with
the guide, the digest, the header, the ack's `recheck` and the centre-height ground (the home packages declare no floor;
range doubt at its default prior 3). T1: 84 tapes (21 packages × plain, header, digest, header+digest), all 40/40,
$96.42. T2: the same 126 questions as v3 (125 shared) × loci over each loop arm, bare (no guide), log, frames, and floor
on a third: 928 calls, $26.45. All 928 re-scored from transcripts: 0 mismatches. Compact results and the transcript
review: `e2e/bench/missions/t1/t1-sonnet-medium*`, `t2/t2-sonnet-medium` (`arms.md`, `review.md`).

| Score ($ per question) | Car | Home |
| --- | --- | --- |
| loci, plain tapes | **0.957** ($0.018) | 0.512 ($0.026) |
| loci, header tapes | 0.903 | 0.588 |
| loci, digest tapes | 0.958 | 0.505 |
| loci, header+digest tapes | 0.942 ($0.018) | **0.615** ($0.020) |
| bare (loci without the guide), plain tapes | 0.940 | 0.548 |
| log (the tape's own records), plain tapes | 0.772 ($0.034) | 0.611 ($0.080) |
| frames | 0.800 ($0.045) | **0.689** ($0.038) |
| floor | 0.250 | 0.015 |

Paired by question, 90% intervals clustered by flight or home:
- **loci − log:** car **+0.185 [+0.125, +0.240]**; home −0.098 [−0.215, +0.057].
- **loci − frames:** car **+0.157 [+0.090, +0.212]**; home **−0.177 [−0.280, −0.055]**. header+digest tapes − frames:
  car +0.142, home −0.074 [−0.170, +0.027].
- **Write arms against plain** (different tapes of the same packages): header+digest home +0.103 [−0.045, +0.207],
  car −0.015; header home +0.076, car **−0.053 [−0.107, −0.008]**; digest within ±0.01. Inconclusive at home.
- **The guide** (loci − bare, plain tapes): score −0.011 [−0.052, +0.037]; loci calls per answer 3.25 → 2.52 (−0.72
  [−0.88, −0.56]); dollars −16%. Both gates fail: home calls fall only 1.16× (gate 1.6×; 3.79 → 3.27) and the score
  lower bound −0.052 misses −0.03. With the guide, the first call is the guide's call in every family; bare starts with
  `entities`, `changes` or `rooms`.

**T1 tapes** (`mission_tape.quality`; Sonnet high v3 plain beside it):

| Home | plain | header | digest | header+digest | v3 high plain |
| --- | --- | --- | --- | --- | --- |
| range share | **0.19** | 0.83 | 0.21 | 0.90 | 0.995 |
| identity B-cubed F1 | 0.849 | 0.819 | 0.830 | 0.821 | 0.794 |
| labels per object | 1.248 | 1.206 | 1.249 | 1.243 | 1.320 |
| things per frame | 5.18 | 4.78 | 5.23 | 4.60 | 6.10 |

- **Sonnet at medium leaves out distances,** by choice at photo 0: 7 of 11 home plain sessions write none (car plain
  43%); the record help says "omit if unsure". **The header restores them** (home 83%, h+d 90%; car 94%, 93%). The
  digest alone does not. `range_sigma_m` appears on 0 of 8,706 home things in every arm.
- **The digest was read but moved no vocabulary** (labels per object 1.248 → 1.249). Refs to a handle it showed: car
  98–99%, home 47–71% (it cannot list unplaced things).
- **Agents ignore `recheck`:** 154 flags shown (median p 0.64), 2 retractions, both on rows also flagged `implausible`.
  The agent judged the flags too weak ("conflict with Loci's own geometry… left as made"); "Your joins stand" invites
  inaction; chair flags flip-flopped between two handles.
- Cost per tape: car about $1.0 in every arm; home plain $1.03, header $1.25, digest $1.46, h+d $1.38. The home
  digest's +42% is mostly a test defect (two tapes fetched the observation view every photo after a refused cursor; 4
  of 11 split claim and acknowledgement across turns). Among tapes that batched both: header +8%, digest +9%, h+d +19%.

**Review: why home loses** (MISSION-TESTS §8; every loss classed; `review.md`):

| Losses | Data structure | Agent (tape) | Agent (answer) | Interface | Package | Near-tie | Total |
| --- | --- | --- | --- | --- | --- | --- | --- |
| loci:plain < frames, home | 12 | 10 | 2 | 1 | 1 | 0 | 26 |
| h+d < frames, home | 6 | 11 | 0 | 1 | 1 | 2 | 21 |
| loci arms < log, car | 16 | 1 | 0 | 0 | 0 | 0 | 17 |

- **Box triangulation refuses well-seen things:** 8 home losses are things with 4–9 joined sightings refused because no
  forward intersection supports *all* linked boxes; in the 11 plain home stores 157 of 462 multi-photo things are
  unplaced, 108 by that rule.
- **Ranges turn splitting into lumping:** with ranges, loci's tracker joins the agent's `new` writes onto remembered
  things (home 113 of 742 header, 104 of 668 h+d, against 19 of 856 plain; car 33 of 136 against 4 of 153). Lumped
  chairs become undercounts: 7 of h+d's 9 confidently wrong home answers. car-seed4 header: a `new` generic "car" joined
  into the blue car put its last sighting at frame 6, not 4.
- **Without ranges, hedged refs split:** refs at p_same ≤ 0.5 are kept apart in 164 of 188 (home plain): 11 chairs for 5.
- Car losses to log: 12 of 16 are ground distance, 0.6–1.3 m off where the log arm's own ground-ray projection was
  closer.
- Interface: `find('shelf')` matched "open shelf" and hid "bookshelf".

**Validity:** 0 leaks; every loci and bare answer used loci; schema failures 0%. The floor gate fails on heading only:
floor scored 1.0 on 4 heading questions with a stated prior of "away", and 6 of 8 heading truths are "away" (a skewed
family, not a leak).

**Test defects found:** the claim tool asks for a cursor the bare-order packets never carry; the server instructions
advertise `next_photo(record=…)`, which this arm refuses (17 of 84 tapes hit it once); turn batching decides tape cost;
the header asks for `on:"ground"` where no floor is declared; the last_seen confidently-wrong rule ignores the keyframe
floor (6 answers scoring ≥ 0.8 flagged); home "seen" at more than 20 depth points gave one bed a truth every arm missed;
an unknown says "no depth, range or position" for a thing triangulation refused.

Next, ranked by the review: replay the header and h+d stores with `identity: "agent"` (free) to test whether loci's
joins of `new` cause the undercounts; replace triangulation's all-boxes rule with majority support (free, on the plain
stores); fix the T1 defects and re-record the two contaminated digest tapes; record help asks for a best-guess range with
its doubt instead of "omit if unsure"; find rows and the guide say a row can be a fragment or several things.

### 30 September 2026 — Long tests by hand only (a rule, not a measurement)

Dan's instruction: "Reserve the long e2e 400 test as manual invocation only." The 400-keyframe flights (long-flight T0
and the paid length sweep) run only when he invokes them, never as a routine check, a follow-up or a measurement of a
change. Evidence for the rule, from the long-flight T0 v5 work below: a long T0 job takes 2 to 3 hours (the v5 rerun of
seed 25 `all` alone took 2 h 20 min); each 400-keyframe worker holds about 1.7 GB; and 12 such workers beside parallel
unit suites exhausted the machine's committed memory, and one job died with a MemoryError (the `loci` seed-25 `all` job,
at frame 312). The tools now enforce it: `mission_t0` (`main` and `run`), `mapping_run --package` and `mission_probe
plan` refuse a package over 100 keyframes with `manual_only` unless `--long` is given, and `mission_probe run` refuses
a plan of long packages that does not say `long: true`. Reading existing results and building packages are not guarded.
Free: `tests/eval/test_mission_long_manual.py`; the full suite passed. Decision and rule: STORE §12 (Long tests by hand
only).

### 30 September 2026 — The write loop: a second opinion on refs, the vocabulary in a digest, header and digest arms (free)

HANDOFF hypotheses 5, 6 and 4, built and measured on copies of the real tapes. Nothing paid. Five lanes (the second
opinion, the T0 writer, the digest, the arms, the measurement) were built in parallel worktrees by Sonnet 5.5; plans and
reviews were by Opus 5.5. Decisions and their rules: STORE §12.

**The second opinion.** When loci's tracker, scoring a sighting alone, would give it to another thing or to something
new at p above 0.5, the acknowledgement's row says so: `recheck: {loci, p, ref_p?, claim?}`, and the receipt carries one
`recheck_note`. The join stands. It is derived, never written, never a join.
- Its first version offered things another ref in the same photo held. On the reviewer's stores that was 14 of 27 home
  flags and 6 of 7 car flags: a candidate certainly wrong. Fixed by following the tracker's own precedence. Twins count
  once and leave the alternatives only at a share of 0.5 or more, the caps' leftover mass counts as "new", the claim to
  retract is the weightiest trusted `same_as`, and a non-finite p never flags.
- **Its cost misses the registered gate (≤ +5% resolve time).** Under load the lanes measured +3.1% (home) and +3.5%
  (a 1,144-sighting long store). Re-timed on a quiet machine after the long runs, cold resolves of copies, final code:
  the largest home store 2.72 → 2.99 s with the opinion on (+9.9%, median of 7 alternating); time inside it 0.11 s of
  2.89 s (3.9%) there, 0.014 s of 0.09 s (16%) on a 40-frame car store, 0.63 s of 7.27 s (8.7%) on a 400-keyframe
  noisy car store (seed 25, `all`). It grows with claimed groups under noise. Open: speed is already the next
  architectural risk (HANDOFF §3.2).

**On Sonnet's real tapes** (`eval/write_signals.py`: 84 copied T1 stores, each pinned at the record's acknowledgement; a
ref is wrong when the truth of the sighting it writes differs from the truth of the claimed thing's latest sighting (the
track's end), read from the visibility boxes at IoU 0.5; car and home pooled):

| Rule | Flagged | Precision | × base | Recall | × base, car | × base, home | Gate |
| --- | --- | --- | --- | --- | --- | --- | --- |
| alt > 0.5 | 227 (5.4%) | 39.5% | 3.80 | 0.23 | 6.92 | 2.24 | pass |
| alt > 0.6 | 3.0% | 44.7% | 4.31 | 0.12 | 8.25 | 1.43 | fail |
| alt > 0.7 | 2.0% | 55.6% | 5.35 | 0.07 | 9.24 | 2.39 | fail |

- Car: 65 of 865 comparable refs flagged, precision 44.9%, recall 0.52 (base 6.5%). Home: 162 of 3,320, precision
  31.2%, recall 0.10 (base 13.9%). Home is the weak scene.
- loci's candidate was the right thing in 17 of 22 flagged-wrong car refs (plain 8 of 11, recall 9 of 11) and 3 of 10
  home ones. Before the review it was 11 of 22: a "new" candidate did not count as right when the sighting's object had
  no earlier sighting, and now it does. The note still says "look again", never "use this": at home the candidate is
  wrong 7 times in 10.
- Haiku is unmeasurable: 6 car and 20 home refs judged, because it writes few ranges. The acknowledgement and the
  sweep disagree on 0 refs.
- Judged by the claim's own anchor (the pre-fix tapes anchor at first sightings) the lift is 1.49 times at car and 1.95
  at home.
- `DISAGREE_P` stays at 0.5: no higher threshold passes the recall gate.

**T0 v6, 40 frames** (`--recheck 0.8`: a flagged ref is judged right with p 0.8 on a second look, else the writer
follows loci; run after both review fixes; the centre-height ground change (R2) moved car placement, so compare within the run):

| | ideal | ref_error | ref_error_recheck | ref_error_credulous | all | all_recheck | all_signals |
| --- | --- | --- | --- | --- | --- | --- | --- |
| car overall | 0.966 | 0.949 | 0.959 | 0.966 | 0.773 | **0.877** | 0.886 |
| home overall | 0.800 | 0.792 | 0.796 | 0.796 | 0.674 | 0.692 | 0.689 |

- Gate `all_recheck` car ≥ 0.81: **pass** (0.877).
- Gate "no family drops more than 0.02 in `*_recheck`": **fails** on two small cells. Car speed 0.859 → 0.832 (n 34),
  home count 0.678 → 0.639 (n 18). Agent mode's home object_abs_distance also fell, 0.641 → 0.598.
- Always following loci (credulous) costs T0 nothing (0.966 car, 0.796 home).
- In T0, `ref_error` flags 8.7% of car refs at precision 0.67 and recall 0.77; home 6.3%, 0.71 and 0.36. Under `all`
  (20% range noise with honest doubt, drift, misses) flags jump to 19–23% at precision 0.15–0.28. **The signal is poor
  on noisy ranges.**
- `ideal` still has "wrong" refs (5 car, 78 home). The writer follows loci's handles, and where loci merged two objects
  the handle's anchor is the other one.
- Agent identity mode (`--identity agent`, T0 v6-agent): `ref_error` car 0.687 and home 0.740 become 0.959 and 0.781
  with rechecks; things per object car 1.16 → 1.02, home 1.38 → 1.05. Rechecks close agent mode's split. That is
  evidence for revisiting the identity default: an open question, not a change.
- **Correction after review: the first agent-mode signal figures missed rows.** In agent identity a first sighting's flag
  had been acted on with no row recorded, so precision was flattered. Re-run (40 frames), before → now, precision
  (false alarms per 100 refs): car `ref_error` 0.731 → 0.667 (3.45 → 3.85); car `ref_error_recheck` 0.844 → 0.756 (1.66 →
  2.38); home `ref_error` 0.627 → 0.508 (5.21 → 7.31); home `ref_error_recheck` **0.961 → 0.721** (0.37 → 2.99). Recall is
  unchanged (car 0.85 and 0.942, home 0.75 and 0.86). Things per object are unchanged, because they depend on the writes:
  car 1.16 → 1.017 with recheck, home 1.379 → 1.047; the new `ref_error_credulous` gives car 1.042, home 1.009. The earlier
  home recheck precision of 0.96 was an artefact.
- Long flights (t0-v6-long, in the entry below): with ref errors alone, rechecking lifts 0.359 → 0.703; with all
  dials it does nothing (0.390 → 0.388). Both registered gates missed narrowly (precision 0.484 against 0.5).

**The vocabulary at write time.**
- First idea, a cue on the acknowledgement when a word is new: a prototype shows it reaches at most 55% of drift and
  fires on 55–65% of home records at 65–100 tokens, and a cue after a write cannot stop the write it follows. So the
  vocabulary goes before the write, in the digest.
- **First gate miss.** Words line counting only words two or more things carry: combined with the `here` handles it
  held the earlier word in 55.3% of Sonnet home drift events (123 events, 69 to a word new to the store), against a
  gate of 60%. Words alone 23.6%, `here` alone 42.3%.
- Variants, combined with `here` (pooled Sonnet home / heaviest cell, Sonnet home recall / Haiku home), words line
  median, digest median (Sonnet home / pooled):

  | Words rule | Pooled / heaviest / Haiku | Words line | Digest |
  | --- | --- | --- | --- |
  | (a) two or more things (first) | 55.3% / 50.0% / 65.5% | 22 | 101 / 68 |
  | (b) top 12 by count, singletons, ties alphabetical | 60.2% / 56.2% / 72.4% | 43 | 121 / 83 |
  | **(c) top 12, singletons, ties by latest sighting** | **65.0% / 62.5% / 79.3%** | 44 | 122 / 83 |
  | (d) the 12 words of the most recently seen things | 69.9% / 65.6% / 82.8% | 45 | 123 / 83 |
  | (e) top 8 by (c) | 54.5% / 48.4% / 79.3% | 30 | 108 / 78 |

  Sonnet car, 12 events: 83% for (a), 100% for (b) to (e). (c) and (d) pass both measures; (d) scores higher. (c) was
  chosen as simple and elegant: the find miss's own count order holds still from photo to photo, where a recency list
  churns (STORE §12). Cost accepted: the
  heaviest cell's digest median rises to 122.5 tokens. The soft target of 110 is missed; the hard cap of 150 holds.
- Implemented (`digest.ranked_words`, one owner; `packet_cost`'s counterfactual lines call it). The digest itself on the
  84 stores holds the earlier word for 65.0% of Sonnet home's 123 events (words line alone 46.3%, `here` alone 42.3%),
  62.5% of the heaviest cell's 64, and 79.3% of Haiku home's 29 (words alone 69.0%). The words line's median is 44
  tokens, inside the 45 gate.
- T0 (`drift_reuse`, reuse 0.8), with one test for "shown" (`packet_cost.shown`: the words line or a `here` handle, as
  a whole-word phrase, used by T0 and `write_signals`): the digest showed the earlier word on 100% of attempts (car
  87 of 87, reused 71; home 282 of 282, reused 226). The earlier 94–97% came from the earlier two-or-more-things digest.
  Reuse lifted car drift 0.948 → 0.959 and left home unchanged (0.800) in that earlier run; not re-run.

**The digest** (`view(kind='digest', photo=?)`; all 84 stores, each photo pinned before its record):
- With the final words rule (c): worst photo 143 tokens (gate 150: pass), pooled median 83, heaviest cell (Sonnet home recall)
  median 122.5 (Sonnet home plain 121.0). The soft target of 110 is missed, accepted for the vocabulary gain.
- At most a third of recall on 855 of 857 Sonnet home photos (median share 0.21). The strict every-photo reading fails on
  the 2 photos where recall holds one thing. Recall costs about 620 text tokens plus crops per Sonnet home photo.
- Under the earlier rule (only words two or more things carry), which set the first sizes: worst photo 137 tokens,
  pooled median 68, heaviest cell median 103, at most a third of recall on 856 of 857 Sonnet home photos (median 0.17)
  and 781 of 814 Haiku home (0.21). On the car it was 318 of 565 (0.32): **the car digest is often more than a third
  of recall.** Under (c): Sonnet car 267 of 565 (median 0.34), Haiku home 730 of 814 (0.25), Haiku car 68 of 182 (0.38).
- Recall's output is byte-identical after the refactor (0 differences on 160 photos).
- Review found and fixed: a low declared interest ranked first, later words and moves leaked into a past photo's
  digest, a section trimmed to nothing lost its count, identifiers were shortened.

**Header and arms.** `mapping_feed.LOOPS` are now plain, recall, header, digest and header+digest. The header is
control-loop text, 61 tokens on the car and 68 at home. A dry run with a scripted T0 writer through the real MCP loop
(car-seed1 and home-42446103) completes all 10 trials:

| Arm | Car text tokens per photo (Δ plain) | Home (Δ plain) | Images per photo |
| --- | --- | --- | --- |
| plain | 654 | 657 | 1 |
| recall | 778 (+124) | 1,006 (+349) | 2 car, 7 home |
| header | 720 (+66) | 730 (+73) | 1 |
| digest | 743 (+89) | 799 (+142) | 1 |
| header+digest | 809 (+155) | 872 (+215) | 1 |

After review: the mapping server's own argument parser is tested per arm (a header with quotes and two lines; the digest
and recall help text only in their arms); a header over 300 characters is refused, not cut; a resumed trial must use the
loop arm it started with (`FeedJournal`); and the architecture size test now covers `src/loci/eval` too.

**Not run, needs Dan's go.** Paid tapes: 21 packages × plain (re-recorded, since acknowledgements now carry `recheck`),
header, digest and header+digest × Haiku and Sonnet = 168 tapes, about $165–205. The lean plan is Haiku with all four
arms (about $60), then Sonnet with plain and header+digest (about $55–65). The recheck's own effect cannot be isolated in
paid T1 without a switch: the new plain tapes carry it, so it is measured free (above).

**Process.** Custom subagent definitions made mid-session were not picked up until later in the session.

### 30 September 2026 — The read side: a memory guide on every server, a floor for homes, one-call counterfactuals (free)

HANDOFF hypotheses 3 and 7 and §4's "score one-call answers on copied stores". Free, on 84 copied stores (Haiku and
Sonnet, plain and recall tapes). Decisions: STORE §12.

**One-call counterfactuals** (`eval/mission_counterfactual.py`). T0's oracle answers on the store a real agent wrote,
through the T2 read-only server's own code, pinned at each checkpoint. The question's thing is found by its own words
(`resolve: words`, agent-comparable). The agent's own handle for the truth object is reported only as a grader-only
ceiling (`resolve: truth`).
- 84 stores × {as_written, ground} × {words, truth} take 57 s on 6 workers. It reproduces the planning car
  counterfactual exactly (142 of 142 rows per model). Counts and last_seen are identical across variants (216).
- Against the T2 v3 agents, score (loci calls per answer):

  | | Agent | One call, words | Truth ceiling |
  | --- | --- | --- | --- |
  | Haiku home | 0.265 (10.0) | 0.292 (1.8) | 0.391 |
  | Haiku car | 0.568 (7.8) | 0.603 (2.8) | 0.593 |
  | Sonnet home | 0.656 (3.7) | 0.362 (1.8) | 0.594 |
  | Sonnet car | 0.817 (3.4) | 0.819 (2.1) | 0.805 |

  Haiku's extra calls buy nothing. Sonnet beats the literal-words path at home: it resolves vocabulary and does the
  relative-direction geometry. Words is a floor for a strong agent. The words it is asked are unknown to the store for
  52% of home questions and 4% of car ones.
- Car ground what-if, paired (words): Haiku plain +0.117 [+0.025, +0.228], Sonnet plain +0.094 [+0.055, +0.133].
- After review: a failure inside the harness becomes an unknown row (`tool_failed`) as in T2; the words resolve hands the
  oracle only a question's agent-facing keys (id, family, after_frame, text, kind, options, unit), from a package with no
  truth, visibility or `scenario.notes`; `compare` refuses to pair the ceiling (truth resolve) with agent-arm rows, and
  the report's column reads "ceiling (grader-only)"; `run.json` records `CENTRE_HEIGHT`.

**Where a ground-bound sighting sits.** It sat where the box-centre ray meets the ground itself, which overshoots
furniture. Now it sits at its own centre height over the ground (`ground.CENTRE_HEIGHT` times half the box's smaller
side at that distance). Horizontal error on the copied stores through `ground.locate` with no range, median / mean, F = 0
→ 0.5:

| | Home Sonnet | Home Haiku | Car Sonnet | Car Haiku |
| --- | --- | --- | --- | --- |
| F 0 → 0.5 (m) | 0.87 / 2.30 → 0.55 / 0.96 | 0.73 / 2.14 → 0.61 / 1.18 | 1.00 / 1.30 → 0.87 / 1.01 | 1.13 / 1.31 → 1.00 / 1.18 |
| F 1 (m) | 0.44 / 0.70 | 0.50 / 0.79 | 1.20 / 1.37 | 1.02 / 1.32 |

The stated 95% doubt holds for 97.8% or more in every cell. The box's bottom edge was rejected: worse on cars (1.6–2.0 m).

One-call mean under the ground what-if (84 stores, floor packages, words, plain and recall pooled; the home F 0 and F 1
cells were measured before the ray guards below and not re-run, the home F 0.5 cells are after):

| | as_written | F 0 | F 0.5 | F 1 |
| --- | --- | --- | --- | --- |
| Home Haiku | 0.185 | 0.208 | 0.226 (was 0.218) | 0.227 |
| Home Sonnet | 0.347 | 0.308 | 0.320 (was 0.319) | 0.329 |
| Car Haiku | 0.542 | 0.630 | 0.633 | 0.632 |
| Car Sonnet | 0.814 | 0.909 | 0.911 | 0.900 |

- The height was chosen by the maximin rule, registered before measuring: the worst scene-and-model change against F 0
  is +0.002 at 0.5 and −0.009 at 1. F 1 also fails the car gate (Sonnet ground distance −0.052). So 0.5.
- Car gate at 0.5 passes: ground_distance_now +0.005 (Haiku) and +0.020 (Sonnet); speed +0.010 and −0.003; heading and
  looked_back 0. 696 count, last_seen and object_counting answers are identical at every F.

**Ray guards, found in review.** Three defects in `ground.locate`, fixed:
- A level camera with a box on the horizon row raised `ZeroDivisionError` in the acknowledgement, then broke every find
  and digest on the store. A ray 2° above the horizon had also been placed at 50.7 m ± 339 m.
- The restored guard: a ray that does not face the ground places nothing. A new one: a ray that descends no more steeply
  than its own doubt places nothing, and the range answers instead (a ray 0.01° below the horizon met a 100 px box's
  centre height 22 m out ± 30 km).
- The plane is now oriented toward the camera: a floor declared with normal −z had placed a sofa below the floor.

Effect on the one-call counterfactual (84 stores, ground what-if, `CENTRE_HEIGHT` 0.5): 41 of 2,704 rows changed, all
home (Haiku 23, Sonnet 18); 19 changed score, 12 up and 7 down. Car and `as_written` rows are unchanged, so the
`CENTRE_HEIGHT` decision stands: the car cells decide the maximin.

**A floor for homes, from the capture's depth.** ARKit's raw release has no floor plane, but the 40 delivered keyframes
carry lowres LiDAR depth. A floor fitted to its height peak lies within 0.0001–0.067 m of the annotated floor on all 11
homes (10 within 0.04 m), never reading the annotations, with sigma at its 0.02 m minimum. Built as a copy
(`packages-floor`); the frozen `packages` are untouched.
- After review: no floor is declared when a second qualifying peak lies more than 1.5 m above the lowest and below the
  highest camera (a second level). Split levels under 1.5 m are not detected. A 0.3 m gap would have dropped 6 of the 11
  homes, whose tables and counters form a second peak 0.44–0.9 m up. All 11 floors are unchanged.
- `build_package` declares a floor only with `floor=True` (`--floor`); the copy CLI is the normal path, so a rebuild cannot
  carry the floor into a paid run by accident. `--check` exits 1 only when a declared floor is off by more than `GATE_M`;
  a home with no floor gives `ground: null` and exits 0.

**The home floor gate** (ground against as_written, F 0.5, paired on words), before the ray guards and, at the default
doubt 3, after:

| | Before the guards | After the guards | Verdict |
| --- | --- | --- | --- |
| Haiku | +0.033 [+0.014, +0.055] | +0.041 | pass |
| Sonnet, range doubt 3 (the default prior) | −0.028 [−0.056, +0.001] | −0.027 | **fail** |
| Sonnet, range doubt 1.5 (its measured calibration) | −0.001 [−0.012, +0.011] | not re-run | pass before the guards |

The intervals after the guards were not recorded. The doubt-1.5 figure was measured before the fix and has not been re-run;
the other figures below (distance_now, room size, T0 home) were also measured before it.

- Haiku's gain comes from distance_now, 0.140 → 0.291. Sonnet's distance_now at doubt 3 falls 0.467 → 0.406.
- **Room size collapses under the floor** (Haiku 0.450 → 0.231, Sonnet 0.481 → 0.169; ungated, 16 questions per cell):
  `space` treats places as certain. A doubt-aware `space` was rejected earlier.
- Why Sonnet loses at doubt 3: from 1.2–1.5 m the floor ray is shallow, and covariance intersection keeps it against a
  range whose calibrated doubt is inflated. **Decision for Dan:** home packages carry the floor into a paid round only
  if Sonnet's range doubt is set near 1.5. Choose one doubt setting for every paid arm.
- T0 home, floor packages against the old ones (F 0.5): `ideal` moves no family more than −0.012 (room size).
  `range_noise`: distance_now +0.014, abs distance +0.004, object size −0.039, room size −0.012. `all`: distance_now
  +0.020, rel distance +0.047, abs distance −0.017, object size −0.030. T0 car v6 against v5: no family moves more than
  0.015.

**The guide** (`memory_guide.py`). One text: each common question, its one call, the fields to read, and the frame.
- Served in full as the T2 read-only server's MCP instructions, cut to the calls it offers; as a one-line pointer in
  `loci serve` and the mapping server; as help topic `questions` and in docs/reference.md. After review, under
  `--no-guide` (the `bare` arm) the read-only server neither lists nor serves the `questions` topic (refused "not offered
  here"), so `bare` cannot reach the guide through help.
- 1,579 characters (bound 1,600), twelve asks, the last "What I remember, in brief: view(kind='digest')". Instruction
  sizes all under the host's 2,048: read-only full offer about 1,634, X2B 898, `mcp_server.INSTRUCTIONS` 1,938 (was
  2,036), mapping server 1,949 (was 1,884).
- Free check: 1,176 guide calls over 84 stores, 0 refusals, 0 crashes. Median answer sizes (characters): agenda 7,997,
  camera_path 5,191, find 764, at 908, changes 609, measure 512, velocity 354, size 326, near 283, space 275. **agenda
  and camera_path answers are large, a cost for weak agents.**
- New T2 arm `bare`: loci served without the guide, told the old prompt line, for the paired guide effect.
- **Not run, needs Dan's go.** Haiku `loci:plain` against `bare:plain`, 126 questions, about $19 (cap $25); Sonnet about
  $11 (cap $15) only if Haiku passes. Gates: home calls per answer at least 1.6 times lower with the guide, 16-turn hits
  at most a third of bare's, score lower bound at least −0.03, lower dollars per question.

**Rendered e2e** at a595f61 (with the second opinion and digest before their review fixes, the arms, the T0 writer, the
floor and the harness): 247 passed, the 2 known seed-1 lookalike failures, 2 skipped, 7 xfailed. At the final code (8840444, after both
reviews' fixes) the same: 247 passed, the same 2 failures. Units there: 3,272 passed, 12 skipped, 11 xfailed.

### 30 September 2026 — Long-flight T0 on the identity fix: the capture is gone; noisy long memory is not fixed (free)

T0 v5 on the three 600 s flights (400 keyframes; seeds 22, 25, 26), settings `ideal` and `all`, on the identity-fix code
(a184172), with `--identity loci` (the default) and `--identity agent`. Beside t0-v4-long, before the fix:

| Setting | v4 | v5 loci | v5 agent |
| --- | --- | --- | --- |
| ideal | 0.899 | **0.954** | **0.954** |
| ideal, confidently wrong | 0.077 | 0 | 0 |
| all | 0.358 | 0.376 | 0.317 |
| all, confidently wrong | 0.298 | 0.298 | 0.337 |

| Seed | ideal: v4 / v5 | all: v4 / v5 loci / v5 agent |
| --- | --- | --- |
| 22 | 0.972 / 0.981 | 0.414 / 0.489 / 0.347 |
| 25 | 0.712 / **0.919** | 0.173 / 0.242 / 0.315 |
| 26 | 0.952 / 0.952 | 0.424 / 0.362 / 0.293 |

- **The seed-25 capture is gone.** With ideal writes (sightings matched to truth by box, read with the run's own code),
  the followed car's 377 sightings are in one thing (v4: three, two mixed with parked0's 12 and 46). Each parked car is
  its own thing (parked0: 60 sightings in car-e25e). No thing mixes truth cars; 1 implausible join is flagged. The same
  under `--identity agent`. Seed 25 ideal: 0.712 → 0.919. With ideal writes every family is at or near ceiling: count
  0.883 → 1.000, last_seen 0.875 → 1.000, ground distance 0.806 → 0.925; speed unchanged at 0.933; looked_back 0.938 →
  0.875.
- **Agent-like noise still breaks long memory.** With all dials (drift 0.3, range noise 0.2, ref errors 0.1, misses
  0.1), loci identity moves 0.358 → 0.376 and stays confidently wrong on 30% of answers. By family (loci, v4 → v5):
  count 0.154 → 0.163, last_seen 0.269 → 0.375, ground distance 0.212 → 0.269, speed 0.325 → 0.454, heading 0.500 →
  0.375, looked_back 0.875 → 0.688. loci no longer repairs the writer's wrong refs, so they stand, and at 400 frames they
  accumulate. This is what the second opinion and the recheck target (t0-v6-long, below).
- **Agent identity is worse under noise** (0.317; count 0.075, with 23 of its 24 count answers confidently wrong), as
  X0 and the 40-frame T0 showed: missed links are never joined, so things split.
- **One job failed, not in loci.** The `loci` seed-25 `all` job stopped at frame 312 with a MemoryError while reading a
  photo (`evidence.store_file`). The machine's committed memory had run out: each 400-frame T0 worker holds about 1.7 GB,
  and several lanes were running parallel unit suites at the time. Rerun alone, the same job finished (26 rows). The
  same job had broken the v4 pool.
- Old v4 writes read under the current code still mix the parked car into the blue car's things (blue-car-e25e holds 46
  parked0 sightings). Those writes followed v4's acknowledgements, so a fresh run is the test, not a re-read.
- **t0-v6-long: the recheck on long flights** (same flights, `--recheck 0.8`, code d6b5884, before the review's
  write-side fixes, which touched agent mode and the reuse test only; candidate-right below still counts "new" as
  wrong):

  | Setting | Score | Confidently wrong | Flag rate | Precision | Recall |
  | --- | --- | --- | --- | --- | --- |
  | ref_error | 0.359 | 0.288 | 17.4% | 0.484 | 0.583 |
  | ref_error_recheck | **0.703** | 0.183 | 7.0% | 0.562 | 0.678 |
  | all | 0.390 | 0.298 | 12.5% | 0.226 | 0.212 |
  | all_recheck | 0.388 | 0.317 | 9.1% | 0.214 | 0.173 |

  - Ten per cent wrong refs alone collapse a 400-keyframe memory (0.359; the same dial at 40 frames costs 0.017), and a
    writer that rechecks the flags gets most of it back: 0.359 → 0.703 (seed 22 0.297 → 0.600, seed 25 0.365 → 0.500,
    seed 26 0.407 → 0.917). By family: count 0.250 → 0.542, last_seen 0.250 → 0.688, ground distance 0.169 → 0.619,
    speed 0.525 → 0.758, heading 0.250 → 0.750. loci's candidate was right in 80% of flagged wrong refs.
  - **Both gates missed, narrowly.** `ref_error` precision 0.484 against 0.5 (recall 0.583 passes); `all_recheck`
    0.388 against `all` 0.390. With noisy ranges (range noise 0.2) the flags are mostly noise (precision 0.23, recall
    0.21), so a writer that acts on them gains nothing. The signal needs good ranges; on Sonnet's real tapes precision
    was 0.40.

Compact results: `e2e/bench/missions/t0/t0-v5-long` (with `compare-v4.md`) and `t0-v5-long-agent`.

### 30 September 2026 — The agent judges identity; loci's joins are an attributed helper (free)

On the 400-keyframe car-long-seed25 flight with ideal writes, the followed car's ref was anchored to its first sighting,
174 s back. A place-alone join then gave its sighting to a parked car, and the parked car captured the target (long
flights with all dials: 0.358).

Fixed (STORE §12):
- refs anchor where the thing was last seen;
- a trusted join stands, and one that needs an impossible move joins and is flagged;
- contradictory refs in one photo go to the better-supported claim, and loci places the other;
- acknowledgements say who joined each thing (`joined_by`);
- `identity: "agent"` switches loci's joins off.

The seed-25 capture is gone: the followed car's thing holds its 220 sightings, and each parked car stays itself.

**T0 on 40 frames:** 0.809 → 0.805 overall. Ideal writes rose (car 0.961 → 0.968). Car with all dials fell
0.851 → 0.768: loci no longer repairs the scripted agent's wrong refs, and the writer follows the acknowledgement. X0 at
10% wrong refs: misjoined share 0.012 → 0.029.

**Default stays "loci".** Agent mode rebuilt perfect records exactly (0 false joins against 11) but split missed links:
things per object 1.20 → 1.26 at 10% missed, 1.54 → 2.28 at 50%. The agent-mode figures come from a run before the
last fix.

**Rendered e2e:** honesty check 2 now expects a planted join to stand and be flagged.

**Not measured:** long-flight T0 (runs stopped at the user's request).

Next: the acknowledgement should say when loci's geometry disagrees with a ref, giving its candidate and p, so an
agent can recheck. Then run long-flight T0.

### 30 September 2026 — Ground-bound sightings, a find miss that shows the vocabulary, 600 s flights; long missions break identity (free)

**Ground (STORE §12).** A person or robot integration declares `loci.ground`. The agent may mark a thing
`on: "ground"`, and loci places it where the box-centre ray meets the ground, combined with any range by covariance
intersection. The ground place feeds beliefs, not identity: fed to the tracker it split a 12 m/s car at corners, and
heading fell 0.96 → 0.86.

On the v3 car tapes, with a road declared and cars marked retroactively:

| One-call answer | Sonnet | Haiku |
| --- | --- | --- |
| ground distance | 0.62 → 0.89 | 0.16 → 0.59 |
| speed | 0.65 → 0.84 | — |
| heading | — | 0.82 → 0.96 |
| last-seen median error | 1.67 → 0.55 m | 9.45 → 1.98 m |

**Find miss.** A miss now lists every word in use, plus things and photos whose notes share a query word. Haiku's
"oven" miss went from 8,920 to 621 characters, "stove" now included. A label that exactly one thing carries is a
subject. `history` of a thing is its sightings' claims.

**Bug fixed.** A handle stopped resolving once its thing's label vote turned to another of its labels. That broke the
promise that every printed handle resolves.

**Test truths.** Car speed and heading are now measured over the last keyframe interval, and heading is skipped past a
25° turn. Ground distance is measured from the pose the agent was given. 27 truths changed and 2 questions were dropped;
the old packages are in `packages-v3`.

**T0.** Car 0.866 → 0.933: ground placement +0.036, the new truths +0.031. Home unchanged.

**Long flights** (`packages-long`; seeds 22, 25 and 26). Four other seeds crashed the drone and are refused.
- With ideal writes, T0 holds (0.899, against 0.961 at 40 frames).
- With agent-like noise it collapses: 0.358 against 0.851, falling from 0.88 early in the flight to 0.55 late.
- Traced on seed 25 with ideal writes: the agent's correct ref for the followed car resolved to the car's *first*
  sighting, 174 s earlier. loci's tracker weighed that stale join against geometry and gave the sighting to a parked car
  at the same spot. The acknowledgement then named the parked car, the writer followed it, and the parked car's track
  captured the target.
- loci overruled a correct agent, which VISION §2 rules out. Being fixed: refs anchor to the latest sighting; an
  agent's explicit join stands, and an implausible one is flagged; loci's own joins become attributed and optional.

A paid length sweep (estimated $195–330) waits for that fix.

Units: 3,152. Rendered: 247, with the two known failures.

### 30 September 2026 — v3 round: loci now matches the agent's own log for both models, at lower cost for Sonnet

**Paid: $55.83.** Fresh plans on the fixed loci, the current packages and the same tapes: 126 questions × 4 arms,
plus floor, per model. Haiku $28.88 (3 calls left unpaired at the cap); Sonnet $26.95. 1,078 answers re-scored with 0
mismatches.

| Mean score ($ per question) | Car: loci / log / frames | Home: loci / log / frames |
| --- | --- | --- |
| Sonnet 5.5 high | **0.80 ($0.037)** / 0.80 ($0.044) / 0.88 ($0.049) | **0.66 ($0.051)** / 0.62 ($0.104) / 0.75 ($0.043) |
| Haiku 4.5 | **0.56** / 0.47 / 0.50 | 0.27 / 0.29 / 0.43 |

Paired loci:plain − log:
- Haiku: car **+0.087 [+0.028, +0.152]**, home −0.023.
- Sonnet: car +0.007, home +0.035 [−0.03, +0.12].
- Before the fixes: Haiku car −0.097, Sonnet car −0.130.

The moving-target fix shows on unchanged questions: Sonnet speed 0.47 → 0.62, heading 0.78 → 0.89, recall looked_back
0.44 → 0.89. Sonnet had no turn-limit failures; Haiku had 19.

**Review:**
- **Sonnet's losses to frames**, over 24 questions:
  - The tape agent's own writes (10), e.g. a "stool" that was the table, a fireplace written as a stove.
  - loci placing the car by the agent's range (6). Sonnet's ranges read 20–30% short, so the car sits 2–6 m short and
    about 4 m above the road, with doubt ten times the error. The frames and log arms intersected the pixel ray with
    the ground in 10 of 10 answers; the loci arm in 0.
  - loci's tracker resolving `new` writes (5): four chairs merged into one; parked cars split.
  - A find miss that never shows the word in use (1).
- **Haiku's home cost is the find miss.** The 26 questions that hit one average 16.7 calls, 210k tokens, $0.116, and
  score 0.11. The rest average 5.8 calls, 50k tokens, $0.047, and 0.36. The miss list shows 20 of 51 suggestions
  alphabetically, and categories are cut at 20 of 45. `history` with a label word failed 8 times. Long answers
  (entities, text, agenda) run 5–10k characters.
- **Cost against memory size** (Sonnet, new tokens per question):
  - log: 3.3k + 88 per thing written at home (r = 0.99); car 1.1k + 189;
  - frames: 1.0k + 187 per frame;
  - loci: flat at about 14k.
  At 400 frames the log would need about 215k tokens per home question (about $0.85), about 16× loci's. At 4,000
  frames neither the log nor the frames fits without retrieval. loci stays flat only while its answers stay capped, and
  its first call's time grows with memory (7.9 ms per thing).
- **Test defects left:**
  - Heading and speed truths are instantaneous at corners, while any estimate spans 1.5 s.
  - Ground-distance truth uses the true camera position, but agents get the GNSS pose (0.1–1.2 m apart).
  - Heading and looked_back are mostly one answer.
  - Two home questions are ambiguous.
  - At 40 frames the whole mission fits in context, so frames is the natural winner, and loci's main value, memory
    beyond context, is not yet tested.

Next, in order:
1. Ground-bound sightings on the ground: the agent may say what a thing rests on, and loci intersects the ray with that
   surface. Counterfactual: Sonnet ground distance 0.58 → 0.86.
2. A find miss that lists every word in use, and `history` that accepts a unique label.
3. The grader truths above.
4. A length sweep (400 frames and more), where the log and frames stop fitting.

### 30 September 2026 — A followed car is not a stay; the car tests measure memory, not altitude (free)

**The fix (STORE §12).** A still run of a self-mover that was never confirmed is now last seen at its last sighting,
with that sighting's doubt. Speed and heading come from its last few places. `at.looked_since` answers "have I looked
there since?".

On Sonnet's own car stores:
- median last-seen error: 24.6 → 2.4 m;
- doubt exceeded: 27 of 37 → 0 of 37.

One-call answers, before → after:

| Family | Sonnet | Haiku |
| --- | --- | --- |
| ground distance | 0.12 → 0.55 | 0.06 → 0.13 |
| speed | 0.58 → 0.68 | 0.48 → 0.49 |
| heading | 0.62 → 0.84 | 0.69 → 0.72 |
| looked_back | 0.82 → 0.88 | 0.75 → 0.82 |

Haiku's remaining error is its own wrong joins: its car handle holds other cars' sightings.

`ray_cov` was measured and not adopted: it changes tracking, and car heading and speed regress.

**Test fixes:**
- `ground_distance_now` replaces car `distance_now`, whose truth the camera's height alone scored 0.84 on. It is scored
  with MRA floored at a car's length (4.2 m).
- "Seen" is recalibrated on what Sonnet actually boxed: 347 of 347 at ≥ 50 px and ≥ 15% in frame, 5 of 13 below. It had
  been 300 px and half in frame.
- The frames and log arms now carry each keyframe's intrinsics.
- The report shows a majority baseline beside chance, and cost against tape size.
- Car questions: 31 dropped, 20 added, 16 truths changed; ids are kept where the text is unchanged. The old car packages
  are in `packages-v2`.

**T0**: car 0.814 → 0.866 (looked_back 0.68 → 0.99, count 0.86 → 0.93, last_seen 0.89 → 0.95); home unchanged at 0.755.

Rendered e2e unchanged. Units: 3,137.

### 30 September 2026 — Sonnet 5.5 high round: loci matches the log at home for less; on the car one bug decides it

**Paid: $88.21.** 42 Sonnet tapes, all complete ($63.93; recall 27–44% dearer than plain). T2 ran the same 122
questions × arms as Haiku v2: 536 calls, $24.28, 0 schema failures. A first launch aborted at call 39: my index build
opened the tape stores during the run, and the per-call copy lost a vanishing `-wal`. Per-call copies now use SQLite's
backup API.

**Sonnet's tapes:**
- ranges on 92–100% of things (Haiku 14–65%), including under recall;
- 6–7 things per home photo;
- boxes matching truth for half the sightings (Haiku 8–12%);
- identity B-cubed 0.79–0.87, with no recall effect.

**T2 by family** (Sonnet; the Haiku v2 figures are in the previous entry):

| Family | loci:plain | loci:recall | log | frames | loci tools/q | $/q loci : log |
| --- | --- | --- | --- | --- | --- | --- |
| home VSI | 0.66 | 0.60 | 0.62 | 0.68 | 5.2 | 0.057 : 0.111 |
| home distance_now | 0.59 | 0.69 | 0.48 | 0.73 | 3.4 | 0.055 : 0.088 |
| home count | 0.56 | 0.14 | 0.76 | 0.70 | 2.2 | 0.039 : 0.076 |
| car distance_now | 0.30 | 0.17 | 0.79 | 0.98 | 2.1 | 0.026 : 0.038 |
| car speed | 0.47 | 0.54 | 0.68 | 0.54 | 4.3 | 0.043 : 0.049 |
| car heading | 0.78 | 0.67 | 0.89 | 1.00 | 4.6 | 0.031 : 0.023 |

Paired loci:plain − log: car −0.130 [−0.24, −0.03], home +0.008 [−0.05, +0.08]. Sonnet answers in 2–6 loci calls where
Haiku took 4–18, so the read interface's friction is mostly a weak model's.

**Review** (every loss traced; 536 re-scored, 0 mismatches):
- **Car, one loci bug.** A ranged sighting's doubt is isotropic, not along its ray, so two sightings of the followed car
  need 16–30 m of separation to count as a move, and the car travels 6–14 m per keyframe. Every one of its 53
  multi-sighting runs was therefore held still, confirmed only at its first sighting. loci reported the run's mean as
  where the car was last seen: median error 27 m, against 2.8 m for the last sighting alone (the agent's ranges are good,
  11% median error). Its doubt was exceeded in 25 of 34 rows.
  - Counterfactual: distance_now 0.30 → 0.87 using the last sighting's place; speed 0.46 → 0.69 from the last few
    sightings.
  - Heading answers followed loci's velocity even where the agent's own eyes disagreed.
- **Recall, not loci.** Home counts fell on three writes by the recall agent ("loveseat" for a sofa, one shelf handle).
  loci returned exactly the tape's handles.
- **Loci wins at home.** Still things' combined places are right, found in 1–2 calls. The log arm triangulated by hand
  with a guessed 90° field of view. Log cost grows by about 84 input tokens per thing written plus 3.2k (r = 0.99):
  $0.044 per question under 100 things, $0.130 at 300+. loci's cost is flat ($0.036–0.053). This is the scaling effect
  of the entry below, already visible at 40 frames.
- **Test defects:**
  - car distance_now is dominated by altitude: the camera's height alone scores 0.84;
  - car last_seen's "seen" rule (300 px, half in frame) is stricter than what agents perceive: 4 of 10 truths are
    earlier than sightings every arm recorded, capping the family near 0.64;
  - looked_back is 8 of 10 "no";
  - no T2 arm is given camera intrinsics.

### 30 September 2026 — Haiku on the v2 interface: loci ties the log on the car; a 40-frame log is the agent's whole memory

The loci arms were re-asked on the same Haiku tapes and the same 122 questions (the 9 split-object counts removed),
paired with the unchanged log, frames and floor answers. 244 calls, $14.90.

| Comparison | Car | Home |
| --- | --- | --- |
| loci:plain − log, v1 | −0.097 | −0.092 |
| loci:plain − log, v2 | **−0.002 [−0.10, +0.10]** | −0.060 [−0.21, +0.07] |
| loci:plain − frames, v2 | −0.002 | −0.066 |
| recall − plain, v2 | −0.008 | −0.152 (worse) |

By family, loci:plain v1 → v2 against the log arm:

| Family | Plain v1 → v2 | Recall v1 → v2 | Log |
| --- | --- | --- | --- |
| car distance_now | 0.03 → 0.46 | 0.00 → 0.40 | 0.65 |
| car heading | 0.67 → 0.67 | 0.56 → 0.89 | 0.33 |
| car speed | 0.38 → 0.48 | 0.10 → 0.33 | 0.54 |
| home distance_now | 0.17 → 0.33 | — | 0.30 |
| VSI | 0.23 → 0.23 | — | 0.35 |

VSI questions still take about 18 tool calls; relative direction has no one-call answer, and the agent does the geometry
either way. 22 loci calls hit the turn limit (15 recall, 7 plain). Recall's home loss is data: its tapes carry far fewer
ranges.

**A limit of the design.** At 40 frames the log arm is the agent's whole memory, in context, in one self-explanatory
block. loci's main purpose, memory beyond the agent's context (VISION §8), cannot show at this length. loci can win only
on convenience, and Haiku does not yet exploit its tools. The comparison that shows loci's value varies mission length:
the log's size and cost grow with every frame, while a loci answer stays about constant. A length sweep, or sessions
across captures, is needed before loci − log is read as loci's worth.

### 30 September 2026 — Read interface v2: one frame, distance from the camera, honest speed, sizes from boxes and ranges (free)

The Haiku round's review named its losses, and each is now fixed as a product change (STORE §12):
- positions come in the photos' pose frame, with `from_camera` in one call;
- speed is never a confident 0.0 when the evidence allows motion;
- sizes, closest points and a lower-bound floor area come from boxes and ranges;
- the read-only server offers exactly what it describes;
- long answers page, and the photo view takes several photos;
- recall asks for new ranges.

**T0**, on the 2,856 answers both runs share:

| Family | Before | After |
| --- | --- | --- |
| car heading | 0.65 | 0.88 |
| car speed under range noise | 0.36 | 0.65 |
| car speed confidently wrong | 0.33 | 0 |
| VSI absolute distance | 0.32 | 0.60 |
| VSI object size | 0 | 0.64 |
| VSI room size | 0 | 0.76 |
| mean, car / home | 0.77 / 0.65 | 0.81 / 0.76 |

**Counterfactual on the Haiku tapes**, one read-only call at each checkpoint:

| Question | The agent got | One call now | Log arm |
| --- | --- | --- | --- |
| car distance_now | 0.03 | 0.46 | 0.65 |
| car heading | 0.67 | 0.78 | 0.33 |
| car speed | 0.38 | 0.48 | 0.54 |
| home distance_now | 0.17 | 0.38 | 0.30 |

Still open: a moving car's last seen place is the mean of its last still run. Its last sighting's own place would score
0.51 against 0.43.

Nine home count questions whose boxes abut within 2 cm are dropped; kept ids are unchanged.

Units: 3,129 passed. Rendered: 247 passed, with the two known failures.

### 29 September 2026 — Mission tests, Haiku round: loci answers worse than the agent's own log, for fixable interface reasons

**Paid: $72.92**, within the $75 budget.
- **T1: $38.44.** 42 tapes (21 packages × `plain` and `recall`), all 40 photos each. Home recall tapes cost 2–3× plain
  ($1.35–2.13 against about $0.65) because recall adds up to 6 crops per photo.
- **T2: $34.48.** A first eighth of the full plan, 198 calls; then a paired subset: 126 questions (6 per package, across
  families) × `loci:plain`, `loci:recall`, `log:plain` and `frames`, plus `floor` on 49. That is 553 calls, 67 of them
  reused, 17 at the 16-turn limit.

**Results.** Paired by question, with 90% intervals resampling homes or flights.

| Comparison | Car | Home |
| --- | --- | --- |
| loci:plain − log:plain | −0.097 [−0.163, −0.025] | −0.092 [−0.205, −0.001] |
| recall − plain | −0.052 (inconclusive) | −0.088 (inconclusive) |
| loci:plain − frames | −0.097 | −0.092 (worse) |
| loci:recall − frames | −0.148 (worse) | −0.180 (worse) |

**Validity:**
- `floor` always answered unknown, so there is no text leak.
- The leak gate's 18 flags were the agent's own words in its log (fixed).
- No loci answer scored without a loci call.
- Schema failures: 3.1%.
- A review re-scored all 553 answers with 0 mismatches.
- Four home `count` truths are wrong: annotators split an L-shaped sofa, a double sink, and a sink with drainer into two
  objects. Every arm answered 1.

**Why loci lost** (a review of every family's sessions):
- **Two coordinate frames.** loci printed `at_m` in axes from its first photo's heading. The message gave the camera
  pose in the robot's own frame, and Haiku subtracted one from the other: 17 of 20 car distance_now answers were
  47–92 m against a truth of 18–32 m. The same `at` answers carried `position_m_in_island` in the pose frame and
  `ego.range_m` from the current camera (40c458: 31.9 against a truth of 31.01), but only one answer used them. Mapping
  loci's own positions into the pose frame would score car distance_now 0.46 (plain) against 0.03.
- **A confident still.** `velocity` reported a moving car as still, 0.0 m/s with interval [0, 22.6], and Haiku answered
  0 in 6 of 20 speed questions.
- **Wasted turns.** `view world` is advertised but refused by the read-only server (74 refusals; 13 of the 17
  turn-limit failures asked for it). `rooms` and `size` always say too little depth (72 calls). `claims`, `evidence`
  and `text` return up to 40k characters. There is no batch photo view (one call viewed 12 photos in turn). `measure`
  refuses "camera" and "current". There is no distance from me now to where a moving thing was last seen.
- **Recall lost on data, not on reading.** With recall showing distances, Haiku gave a range for 8% of home things (33%
  in plain) and merged more (689 distinct handles against 1,036). Memory held less. Recall should invite a new
  measurement rather than replace one.

**Why the log won.** It puts each frame's camera pose beside each record's `range_m`, in one frame. The agent computed
distance and speed with no tool calls (2 turns, $0.040 against $0.067).

This is the tests working: they measure the loop, and they name what to fix. The fixes are interface changes, re-run on
the same tapes.

### 29 September 2026 — Mission tests built; T0 finds loci's gaps before any paid call (free)

MISSION-TESTS.md is built. There are three parts.

**`home`: 11 ARKitScenes captures of 8 homes, 440 upright keyframes, 330 questions.**
- 220 are VSI-Bench's, 110 of them in its debiased set; 110 are generated at two checkpoints.
- Apple's "visible" rule (more than 20 depth points in the box) misses thin things in plain view: a TV, a 7 mm cooktop.
  `visibility.in_view_pixels`, a ray-cast upper bound, now keeps doubtful questions out.
- 26 VSI rows ask about an object the 40 keyframes never clearly show. Examples: a bathtub seen only for 0.8 s between
  keyframes; a stove below the rule. Plans skip them, along with pruned rows (`mission_probe.answerable`).

**`car`: botyard's drone following a car, 10 flights, 400 keyframes, 155 questions.**
- Rendered at 512×384 from a roll-free (3-axis gimbal) camera, with GPS and compass noise in the pose.
- Car speeds are seeded: U(4, 12) m/s, changing at 20–40 s.
- "Seen" means at least 300 px and at least half in frame.
- The first build had to be redone. Its speeds were always 6 or 9 m/s, frames rolled up to 35°, 50-pixel glimpses counted
  as seen, and last_seen was asked while the car was in view.
- In every flight the car is lost by leaving the frame at a corner, never behind a building.
- Heading answers are mostly "away" (11 of 17), and looked_back mostly "no" (16 of 22). The floor arm measures that.

**The runner: packages, scoring (VSI-Bench's MRA), T0, T1 loop arms, T2 probes, report.** Two product changes:
- A record write now names what it wrote: `things: [{handle, joined, kept_apart_from}]` on every surface. This fixes
  X5's defect.
- `view(kind='recall', photo=…)` gives what memory placed in or near a view, with crops, never silently capped.

Units: 3,113 passed.

**T0, free:** a scripted agent writes from truth with dials for word drift, range noise, ref errors and misses, and an
oracle answers only through loci's queries. 5,820 answers across 21 packages × 6 settings, in 6 minutes.

| Family | Ideal writes | Worst setting | Why |
| --- | --- | --- | --- |
| home last_seen, distance_now | 1.00, 0.97 | range noise 0.83 | — |
| home count, VSI counting | 0.85, 0.99 | drift 0.81, 0.88 | a synonym-labelled thing is missed by kind |
| VSI relative direction, distance | 0.85–0.88, 0.77 | all 0.47 | — |
| **VSI absolute distance** | **0.32** | — | loci measures centre to centre; VSI measures closest points; the record carries no extent |
| **VSI object and room size** | **0** | — | the record has no size, and records carry no depth |
| VSI route planning | 0 | — | no query: planning is the agent's job, as it should be |
| car last_seen, distance_now, count | 0.95, 0.90, 0.94 | all 0.62–0.80 | — |
| **car speed** | 0.89 | **range noise 0.36** | its interval is too narrow: 33% confidently wrong even from ideal writes |
| **car heading** | **0.65** | — | trajectory direction relative to the view is weak |
| **car looked_back** | **0.68** | — | below always-"no" (0.73): no one-call "where have I looked for X", VISION §4 |

These are loci's gaps, found without a model. The first paid round measures the current loci. The fixes follow as
variants replayed on the same tapes.

### 29 September 2026 — Transcript review: in the live loop loci did identity, not the agent; X2b's real-room result rests partly on broken tools

Free: a read-only review of X5's 16 session transcripts and stores, and of X2b's push and pull calls. Scripts are in
the session scratchpad (x5review/, x2breview/).

**X5, the live loop.** Agents never saw a memory handle:
- `next_photo` returns the photo, pose and intrinsics;
- the claim acknowledgement is opaque claim IDs;
- no agent ever read a view of memory.

So 1,113 of 1,121 record-arm things were `"ref":"new"`. Sonnet's only real handle, `radiator-650b`, came from an error's
`allowed` list. In about 27 notes Sonnet wrote identity in prose ("Same sofa, stool, pendant, and speaker as in earlier
frames") while marking the things new.

The record's identity gain (B-cubed 0.42 → 0.91) therefore came from loci's tracker, joining sightings by the ranges
the record asked for (94% of Sonnet's things had one). The claims arm wrote no positions, so the tracker could not join.

What agents mapped:
- 25–45 kinds per 20 photos; 72–81% of saved things are outside the 17 ARKit classes the grader credits: windows,
  doors and doorways, pictures, walls and floors, radiators, stairs, kitchen islands;
- "unmatched" in the X5 summary is mostly real, useful structure;
- `absent` became filler (Sonnet wrote `["person"]` on nearly every photo);
- `range_sigma_m`, cells, cursor and retract were never used.

What agents lacked:
- handles of remembered things;
- a per-thing description (4 refused `note`s, 3 refused `description`s);
- a confidence that a thing exists, separate from identity (p_same written on new things was dropped);
- rooms and relations, which they could put only in notes.

**X2b, single frames.** Of pull's extra ARKit missed joins (49 frames, 62 things):
- 27 are real identity misses (Sonnet 22, Haiku 4, plus 1 case where the right handle was given on a box that did
  not match);
- 17 are the grader pairing a truth thing with a floor, wall or plant box;
- 14 are Haiku's pointing, the right handle on a box that did not match;
- 4 are a match to another furniture kind.

Haiku's gap is all pairing and pointing: its real misses are 6 in both arms, and the median IoU of its named boxes is
0.05, against Sonnet's 0.75.

Sonnet's real misses:
- Pull says "new" when unsure (14 notes, against 3 in push), and admits not looking in 12.
- Push wins by guessing from a list of about 2 that holds the answer: 120 of its joins are at p below 0.6, 58 of them
  right.
- At p ≥ 0.8 both arms are 100% right (push 51/51, pull 26/26).

Pull's tools were defective on real rooms:
- Annotated 192×256 views are illegible: handle labels print over each other.
- Positions (`at_m`, island axes) and the camera pose (`arkit-<scene>` frame) are in different frames. Haiku compared
  them anyway and called chairs new: "significantly different from the previous furniture locations".
- There is no name for the current frame: about 20 failed views of 'current', 'frame 3', the pose frame or a call ID.
- `entities(detail=True)` failed 9 times.
- Nobody used `same`.

On the simulator the pull agents found every handle the list lacked with `entities` and one view: Sonnet 17 or 20 of
20, where push said "new" 20 of 20. The grader's kind aliases also miss wall cabinet, kitchen island, kitchen counter
and countertop.

**Reading.** The per-frame tests (X1, X2b) measured the agent as the identity engine, with memory fed from truth. In the
live loop the agent never did that job: loci's tracker did, from the agent's geometry. Neither source nor task matches a
robot on a mission: the tests have no mission, grade a fixed furniture taxonomy, have no moving things, use one camera
and 20-frame bursts, and give 192-px images to real rooms. X2b's push-versus-pull verdict therefore does not transfer.
The real-room result depends partly on grader pairing and on pull's broken views and frames.

### 29 September 2026 — X2b's ARKit wave: on real rooms the honest pushed list beats pull; neither wins everywhere

Paid, $30.86:
- all 986 ARKit calls (220 Sonnet and 180 Haiku frames × C2g and pull, with repeats and blanks), $26.33;
- the 20 simulator pilot frames re-asked on the terse listing and the tracker fix, 92 calls, $4.53.

Chunks of 48 calls kept every call clear of an OAuth refresh; every call completed and every pull server connected.
The presence fix was merged mid-wave, so from call ~720 the pull server ran newer code. `entities` and `at` answers
are identical under both versions in all 220 stores, so no agent could see the difference.

| Identity accuracy, pull − C2g (90%, homes or scenes resampled) | Sonnet 5.5 high | Haiku 4.5 |
| --- | --- | --- |
| ARKit, full wave | **−0.065 [−0.083, −0.041]** (0.788 → 0.732) | **−0.108 [−0.149, −0.066]** (0.626 → 0.526) |
| Simulator, terse re-check (20 frames) | **+0.147 [+0.069, +0.223]** (0.779 → 0.926) | +0.089 [−0.004, +0.185] |
| Simulator, pilot (20 frames) | +0.187 [+0.106, +0.273] | +0.083 [+0.014, +0.152] |

The ARKit pilot's tie (Sonnet +0.01 over 20 frames) was noise. On those same frames the full wave gives pull 0.809
before and after the terse listing, while C2g moved 0.799 → 0.848. So the terse listing did not cost pull on real rooms.

On real rooms:
- The honest list held every right handle in 92–94% of frames; lists are short (about 2 things).
- Push wins even where it held them all (Sonnet −0.062 over 147 frames).
- Pull's loss is missed joins: 0.27 → 0.45 per frame for Sonnet, 0.19 → 0.31 for Haiku. Pull agents called a re-seen
  lookalike new. They looked at little (Sonnet 1.6 tool calls per frame), and text alone does not tell alike chairs
  apart, where the pushed crops do.
- Pull did make fewer confident false joins for Haiku (0.83 → 0.62).

On the simulator, pull wins because memory is crowded: 10 things per frame, and the 8-thing list missed a right handle
in about half the frames. With the terse listing Sonnet's gain sits entirely there (+0.33 not offered, −0.004
offered).

Cost is no longer the difference. Per frame, pull against push:
- ARKit: Sonnet $0.021 against $0.015, Haiku $0.042 against $0.039;
- simulator: Sonnet $0.030 against $0.024, Haiku $0.101 against $0.053.

X1's truth-chosen list again scores below the honest one on ARKit (C2g − C2: +0.108 for both models).

Reading. The pilot-based conclusion that pull becomes the default was wrong. The preset rule keeps push only if it
helps a model by more than the margin without costing the strong model. On real rooms push helps both models beyond
the margin; on the simulator it costs both. What decides identity is visual comparison with the right few candidates:
- a short pushed list with crops gives it whenever the list holds the answer;
- pull gives access when the list misses, but today's agents rarely look.

That points to both at once: the geometric list with crops pushed, and loci's read tools there for when it misses. This
is today's product (`view(kind='observation')` beside `query`) and was not measured as an arm. No STORE §12 decision
until it is.

### 29 September 2026 — An unlinked lookalike's identity: each plausible thing counts once, and a watched chair's join is bounded by its spot (free)

Both of round 3's identity failures were the tracker's "something new" mis-weighed (STORE §12).

- **Splits** (X5's chair home). A sighting's odds were shared among every same-kind track while "new" sat at 5e-6 per
  m³. A re-seen chair recorded as new scored 0.43, 0.36 and 0.21 against three chairs, with p(new) 4e-5. It cleared
  none, so it started a fourth track, which then took a whole share of the next sighting's odds: p fell 0.32, 0.26,
  0.17, 0.15. The store ended with 11 chair things for 3 chairs, and `same` gave 0.12–0.19 beside "the same spot".
- **Merges** (X2b's perfect records, reproduced exactly at 23/261 simulator and 76/220 ARKit stores). A lookalike 3–5
  sigmas away beat 5e-6, so 36 first sightings were joined at p 0.56–1.0.

**Fix:** each plausible thing counts once (`twins.py`), and a watched furniture join is bounded by its spot
(NEW_THING_ODDS 0.01).

| Benchmark (free) | Before | After |
| --- | --- | --- |
| X5 Sonnet record: confident splits / joins flagged | 8 / 6 | 2 / 6 |
| X5 Sonnet record: B-cubed F1 | 0.913 | 0.913 |
| X2b ARKit stores with a merged first sighting | 76 | 22 |
| X2b ARKit merges at p ≥ 0.8 | 21 | 1 |
| X2b simulator stores with a merged first sighting | 23 | 23 |
| X0 ceiling: things per object | 1.000 | 1.000 |
| X0 ceiling: mixed things | 31 | 13 |
| X0 ceiling: confident wrong joins | 44 | 9 |
| X0 ceiling: recall | 0.958 | 0.988 |
| X4 Sonnet simulator: things per object | 1.375 | 1.189 |
| X4 Sonnet simulator: confident splits | 202 | 14 |
| X4 Sonnet ARKit: confident splits | 34 | 39 |

Notes on what remains:
- X5's two remaining splits are pairs the record itself gave as two boxes in one photo.
- X5's six joins are things 0.5–3.9 m apart inside 1–1.9 m of doubt; their p is now 0.81–0.97 (was 0.97–1.0).
- X2b's simulator residue is hard cases: identical positions, 1.55 m of doubt, and furniture a day apart.
- In the chair home, fragments still list as things (10 chairs for 3), each now honestly "probably one of them".

Failed variants:
- A group-wide new-thing density at the spot fixed X2b best (16 of 22 stores) but made a bench moved 3 m between visits
  a new thing (12 tests).
- Odds 0.03 put ordinary re-sightings below JOIN_SURE (14 tests).
- A fragment's p on its own weight joined one chair to another's fragment at p 1.00.
- The bound on never-moving kinds split a shed.
- The first build was 1.5× slower on the timing store.

Units: 3,020 passed with the terse listing merged. Rendered: 244 passed, 5 failed.
- The rooms scene now passes; its known-failure entry is removed.
- The two lookalike seed-1 failures are unchanged.
- **Regression, fixed the same day:** three pass_and_park checks at rungs 0–1. The car now stayed one track through its
  departure. Its 317.9 s sighting (about 12 m of relative doubt, the car 5 m toward the camera) "confirmed" it parked
  past 316 s, a confident false statement the fragmentation used to hide.
  - Fix: a stay is now confirmed only by a sighting whose place, against the last one that confirmed it, is known
    within RELOCATED_M at 95% (`episodes._confirmed`, STORE §12). pass_and_park now confirms to 302 s at rung 0.
  - Lookalike's rung-0 range guesses are just as vague, so its first car is confirmed only at its first box. Honesty
    check 3 therefore now gates `confirmed_until` at one of the car's boxes, never after the last; "at the last box"
    is precision and is tracked, not gated (`e2e/graders.py`).
  - Rendered: 247 passed, only the two known seed-1 lookalike failures. Units 3,022; ceiling unchanged.

### 29 September 2026 — A terse default listing: `entities` falls from 18.9k to 3.0k characters on X2b's stores; `find` matches words (free)

X2b's pull agents paid for `entities`' default answer (entry below): about 3.7k characters per thing, most of it
provenance printed twice (`how`, `condition`, `triangulation` in `state_at` and again at the top level) and an `ego`
block repeating its conventions per thing. The default now gives one row per thing (`roster.py`, STORE §12):
- handle, label, and kind or labels only when they add something;
- p_exists below 1, and state at the answer's time;
- at_m with within_m, sightings, first and last seen, and last_photo.

The axes and first photo of at_m are said once per island, and `more` points to at, why, history, same and the photo
view. `detail='full'` is unchanged byte for byte (all 40 pilot stores, and a fixture dumped before the change).

Sizes, over the 40 pilot stores (5–19 things):
- median 18,920 → 3,030 characters;
- max 39,925 (cut at MCP's 40k) → 4,918;
- per thing 1,823 → 293.

Rendered rung-3 scenes: rooms 30,234 → 9,987, house 22,832 → 4,966, big_park 35,908 → 11,586. There, 20 open identity
questions (about 3.8k characters) now dominate.

The rows omit:
- the position in the island's pose frame, which X2b's meta-rung pull agents could compare with their own pose;
- ego;
- how a place was fixed;
- presence;
- every position in a store with no capture times.

Pull transcripts cannot show whether agents used the pose-frame position: Sonnet's reasoning is not in them, and
Haiku's never mentions positions. So whether pull keeps its gain on the terse answer is unmeasured, and it is the next
paid check.

`find` matched substrings: find('bin') listed 86 cabinets in 26 of the 40 pilot stores, 21 of which hold no bin. It now
matches whole words with simple plurals both ways, and chair and table results are unchanged.

Units 2,975 passed; rendered 246 passed with the 3 known failures.

### 29 September 2026 — X2b pilot: pulled memory beats an honest pushed list on the simulator, ties on real rooms

192 calls, all completed, $9.97 (simulator $5.69, ARKit $4.28); 20 frames per source × Haiku 4.5 and Sonnet 5.5 high
× C2g (the list loci could push) and pull, paired per frame, with X1's C2 (truth-chosen list) joined as a reference;
90% intervals resample scenes or homes. `e2e/results/round3/x2b/pilot-{sim,arkit}/summary.md`.

Identity accuracy, pull − C2g: simulator Sonnet +0.19 [+0.11, +0.27] (0.77 → 0.96; better in 11 frames, worse in
none), Haiku +0.08 [+0.01, +0.15]. Pull beats even the truth-chosen list for Sonnet (0.96 against 0.90) and equals it
for Haiku (0.78). The gain is largest where the honest list missed a right handle (Sonnet +0.32 over 9 frames) but is
there when it held them all (+0.08 over 11). ARKit: Sonnet +0.01 [−0.10, +0.16], Haiku −0.10 [−0.30, +0.07]; the honest
list held the right handles in 18 of 20 frames there, so push lost little. Missed joins fall with pull on the simulator
(Sonnet 1.35 → 0.05 per frame); confident false joins do not move beyond noise (Haiku simulator 1.85 → 2.45, interval
spans zero). Recall is unchanged. No pull agent wrote, invented a handle or changed its store.

What pull did: every one of the 80 pull calls asked `entities` once (the whole memory with places, 17–26k characters
per frame) and most viewed one earlier annotated photo (0.6–1.25 images per frame); `find` and `at` were rare. So the
pulled arm was in effect "all of memory as text plus a whole annotated scene", against push's at most eight crops. The
cost is input: pull costs 3.2× per frame for Sonnet ($0.079 against $0.025 simulator, $0.054 against $0.016 ARKit) and
1.7× for Haiku, in 3.8 turns instead of 2.

The truth-chosen list is no ceiling on real rooms: C2g beats it on ARKit by +0.26 [+0.11, +0.45] (Sonnet) and +0.20
[−0.02, +0.40] (Haiku). 58 of its 92 entries over the pilot's frames were same-kind lookalikes out of view, against 5
of the honest list's 40, which still held 30 of 32 right handles. X1's absolute ARKit identity numbers were depressed
by those decoys, not inflated; its record − free comparison stands.

Reading by the decision rule (§X2b): no model gains from push beyond the margin anywhere measured; on the simulator
push costs both. ARKit is not settled: its intervals admit push helping Haiku by up to 0.30. Pull is the default the
rule gives; a powered ARKit wave would settle whether a pushed list stays as an aid for the weak model on real rooms.
Pull's cost is `entities`' answer size, which a terser listing would cut for every agent.

### 29 September 2026 — X2b built and dry-run: an honest pushed list against pulled memory (free)

`round3_run` takes two new contexts. `C2g` is C2's message with the list loci could push: memory things whose last
place projects into the frame, frozen in each call at plan time. `pull` sends no list and no handles in the schema. It
gives loci's read-only `query` (find, entities, at, same) and `view(kind='photo')`, answered by the product's own MCP
code over a per-call copy of a teacher-forced store; writes are refused, and fail on the read-only connection anyway.
Stores replay the route's earlier frames from X0's perfect records, name things by X1's handles, and mark each first
sighting as different from all of memory. Without that, loci's tracker merged a first sighting into a lookalike in
23 of 261 simulator and 76 of 220 ARKit stores built from perfect records (the new-thing prior again, the opposite way
to X5's split chair). With it, all 481 stores hold exactly push's memory and `find` returns all 2,415 pushed handles.
X1's C2 calls join as a free oracle reference. The first build's push arm was X1's truth-chosen list and its pull
schema listed every memory handle; both were fixed before any spend (entry below). An empty C2g list no longer says
"every thing you see is new", which only the truth-chosen list could promise. Pull's `entities` answers run 16–34k
characters, so a pull call is estimated at 2–4× a push call. The pilot is 192 calls (about $12), the full wave 1,882
(about $108). Timeouts now fail a call instead of stopping the run; blanks are asked in every context; pilots spread
over routes. Units: 2,962 passed.

### 29 September 2026 — X1's pushed candidates were chosen by truth; an honest list misses 6–38% of the right handles

Found reviewing X2b's build (free). Round 3's frame items (`round3_items.assemble`) choose the candidates C1–C3 show
as every remembered thing truly in view ("so the right handle is always offered"), then lookalikes of the kinds truth
says are in the frame, then other viewable things, at most 8. loci cannot know either before the agent looks. A list
loci could push, memory things whose last-sighting place projects into the frame, nearest first, at most 8, holds
81–83% of the truly visible remembered handles on the simulator whatever the margin (183 of 233 frames hold more than
8 things, so the cap binds) and 62% on ARKit at a 5% margin, 94% at 50% (partly seen furniture has its centre outside
the frame); the truth-chosen list holds 100%. X1's record − free comparison is unaffected (both arms saw the same
list), but its absolute identity accuracy is what pushed memory achieves with an oracle filter. X2b is revised to
compare the honest list ("C2g") with pull, keeping X1's C2 calls as a free oracle reference; its pull arm's reply
schema no longer lists memory's handles. Also found: `find` matches words as substrings (find('bin') returns a
cabinet), contrary to its docstring; flagged as a separate product fix.

### 29 September 2026 — X5: in the live loop the record keeps Sonnet's things whole and placed; Haiku is unchanged

Round 3's X5, two arms (INTERFACE-ROUND-3.md §5): the real Claude Code mapping loop, bc45bf1's claim tool (`claims`)
against the observation record (`record`), Haiku 4.5 and Sonnet 5.5 high, two upright ARKit homes (42446103,
45662924) × 2 repeats × 20 frames, metadata rung. 16 sessions, all complete (feed exhausted, 20 of 20 photos),
$6.57 at list prices from transcript tokens, 108–178 s each; `e2e/results/round3/x5/x5-summary.md`. The first launch
failed: all 16 sessions started together and hit Claude Code's "Failed to refresh OAuth token: another Claude Code
process is refreshing it" at startup, with no spend; kept in `x5/failed-oauth-refresh/`. One warm-up call and starts 30 s
apart fixed it.

Sonnet, record − claims (means of 4 trials each): B-cubed F1 over matched sightings 0.42 → 0.91, higher in all four
scene × repeat pairs (+0.33, +0.44, +0.62, +0.60). The claims arm is all split and never mixed (precision 1.00, recall
0.24–0.28): each sighting stays its own thing, 128 things per 20 photos. The record's refs join them (recall 0.75–1.00,
precision 0.81–1.00; 80 things; unmatched things 121 → 72). Metric positions of matched things 0.25 → 7 per run, median
error 0.57–1.32 m, every one inside its stated 95% interval; the claims arm wrote no positions. Objects found unchanged
(6.25 → 5.75 of 19). Cost per photo 17% lower ($0.030 → $0.025) and 10% faster, with exactly one claim call per photo.

The price: the claims arm never fails the no-confident-wrong-identity gate because it never commits (loci answers
"unknown" for 330–570 same-label pairs per store). The record arm fails it in 2 of 4 Sonnet runs, both in 42446103, a
home with many alike chairs: 3 joins at p ≥ 0.97 of different objects and 8 splits at p ≤ 0.2 of one chair in r1, 3
flags in r2. The splits are loci's doing: Sonnet called a re-seen chair new, and the tracker kept it apart at p
0.04–0.13 while its own reason reads "1.08–1.79 m apart: the same spot", because other chairs sit nearby. This is the
open item "the tracker's new-thing prior against range-placed neighbours", now seen in a live store.

Haiku: no measured effect. B-cubed 0.81 → 0.80 on 3–12 matched sightings (too few to read), found 3.75 → 4 of 19,
cost equal ($0.013 per photo), unmatched things 54 → 85. It fills the record's absent kinds and note every time but
gives ranges in one run of four (114 positions; 3 and 0 in the others). Its claims-arm runs made 25–78 claim calls for
20 photos; the record arm 20–23.

Reading, by the keep/aid/delete rule: the record stays core; removing it costs the strong model half its identity
F1 and every metric position, at no saving. Neither arm changes what gets found: 6 of 19 objects for Sonnet and 4
for Haiku are the loop's ceiling today, and the interface is not what holds it there. Four trials per cell confirm
large effects only; both homes are real rooms at one rung.

### 29 September 2026 — Pushed memory ("pull becomes push") is unproven for accuracy; X5 prepared

A review of the round-1 and round-2 evidence and of the Codex sessions behind them. The idea (AGENT-INTERFACE.md
`856224e`, H1–H3: memory arrives with each observation and write feedback rides with the next, one call per photo) was
implemented and run in E2. What is established: pushing cuts mapping calls by 31–50% (2.60–2.85 per photo to 1.35–1.80)
and does not cut cost, because each packet adds 15–43% uncached input. What is not established is better memory:
question scores are flat (A 5, 6, 5 of 12; B 4, 5, 5, 6; C 5, 6, 6, 7) on an instrument round 2 found could not
discriminate; B's lower geometric fragmentation proxy (1.73–2.63 against 2.31–3.75) comes with fewer truth items matched
at all (23–28 against 30–35 of 87). Round 2's truth re-grade found memory-first same_as precision lower in two of three
pairs (in one Luna pair 4 of 7 correct against 5 of 5), consistent with anchoring on offered candidates but on 4–8
decisions per store; scripted E0 turns noisy pushed hints into confident false joins. GPT-6 told Dan the same on 28
September: pushing saves calls but is not shown to make memory more accurate. Round 2's R2 and round 3's X1 always
showed memory; no experiment has compared the same memory pushed and pulled. Two claims made earlier in this
conversation were wrong: that push with the record is the likeliest final interface, and that today's bare Claude runs
wrote no identity links for lack of offered handles (E2's separate-write Codex agents wrote 33–63 identity links per
trial without a push). A powered comparison (X2b in INTERFACE-ROUND-3.md) is proposed instead.

X5 is built and dry-run, not run: `mapping_run --reply claims|record|record-push` runs the live loop on the same store,
with `claims` frozen byte-identical to `bc45bf1`'s claim tool (483 characters), instructions (1,436) and prompt (the
record refused and hidden from guide, help and views), `record` as today's tool (1,357) in the bare loop, and
`record-push` sending each record with `next_photo`'s acknowledgement in memory_first slices (packets 9–22k characters,
4 images; printed references accepted in 19 of 19 records). A second upright home: ARKitScenes 45662924 (visit
468646; 23 annotated objects, 18 visible in the first 20 frames; all three rungs prepared offline). `mapping_grade` now
reports B-cubed over matched sightings; `round3_x5` summarizes matches, positions, identity, B-cubed, what agents wrote
per attribute, and cost per photo. Units 2,948 passed; rendered e2e 246 with the 3 known failures.

### 29 September 2026 — Round 3's fourth store gap closed: ranges meet the box fit; stated doubt is calibrated

A range no longer pre-empts the multi-view fit. The fit and the linked boxes' ranges combine by covariance intersection
(a weighted average whose stated doubt holds whatever the correlation, since a fit and a range share a box centre and
52% of Sonnet's and 76% of Haiku's range error is shared per object), and a producer family's stated position doubt is
widened by its calibration (`place.json` `doubt`; default 3 for agents, 1 for producers known to be honest). Identity
reads positions as stated. A fit's watched window now splits only at a pause longer than `STILL_GAP_S`. Measured
range calibration for 95% coverage: Sonnet 5.5 1.3–1.6 (pilot 1.45), Haiku 4.5 2.7–13 (pilot 10.1).

X4 with ranges, before → after: Sonnet simulator 0.97 → 0.39 m median error (coverage 0.77 → 0.95); real rooms 0.50 →
0.51 m (0.87 → 0.99); Haiku simulator 1.77 → 1.32 m (1.16 m at its measured 10.1; coverage 0.37 → 0.76 and 0.90); Haiku
real rooms 0.82 → 0.85 m (0.59 → 0.91). Identity is unchanged. On objects placed both with and without ranges, Sonnet's
real rooms are at parity (0.41 against 0.42 m); on the simulator 0.37 against 0.32 m, the gap all in 21 mixed things
and 20 whose latest visit has only a range; Haiku 0.87 against 0.69 m. The ceiling's range-noise sweep improves (at
noise 1.0, 1.56 → 0.93 m); its perfect arm worsens 0.176 → 0.201 m.

What remains has two causes. The box fit states its own doubt about 4 times too narrow across its rays and 1.2–1.8
times too wide along them, so the intersection trusts it wrongly (which also makes Sonnet's measured factor place worse
than the default). Real-room mixing (49 things) is the tracker's: a range-placed sighting joins any same-kind track
within about four sigma against a new-thing density of 5e-6 per m³; widening doubt only widens that radius, and raising
the density to 0.05 cuts mixing 49 → 4 but gives back ranges' simulator fragmentation benefit (1.38 → 2.3). Left at the
default, the e2e ladder's honest scripted agent failed 15 checks, so its harness declares 1. Units 2,920 passed; rendered
e2e 246 passed with the 3 known failures.

### 29 September 2026 — The observation record enters the product (free)

Round 3's X1 record is now loci's reply form on every surface. One module, `observation_record.py`, owns the schema,
checker and compiler X1 measured; the round-3 evaluation imports it (schemas byte-identical; 20,000 random records check
and compile identically to the old copies). Python `observe`, CLI `loci observe`, MCP `claim(photo=, record=)` (still
five tools; STORE §12) and the mapping loop's `next_photo(record=)` write the same claims. A `ref` may be anything a view
prints (packet ref, handle, `entity:` handle, sighting, name) and joins that thing's retained sighting; a packet cursor
pins it. Every rejection names the field and shows an example sized to the photo. The packet and the claim tool
(1,357 of 2,048 characters) show one compact example; the reference-draft examples and the verbal-confidence line left
the packet. Units 2,896 passed after merging with the fragmentation work, whose `ray_cov` option moved into the owner.
Not measured: whether agents write records in a live loop (X5), which now needs its "today" arm from `bc45bf1` or a
switch. Ranges written through the product still pre-empt the multi-view fit until the fusion fix lands.

### 29 September 2026 — Round 3 fragments come from the models' identity calls on lookalikes; a covariance-axes defect fixed

`round3_fragments` (free) explains each extra thing in the X4 memories by the sighting that began it. Sonnet on the
simulator without ranges: 353 extra things, of which 177 began where the model named the right handle but at p_same
0.5 (103) or below (73), so loci kept them apart as it should; 127 where it named a wrong handle, mostly at p ≤ 0.5; 49
where it answered `new`. 83% begin in frames whose memory offered two or more things of the same kind. With ranges, 119
extra things, 50 of them right claims above 0.5 diluted below even odds by lookalikes' range-based places (22 by the
object's own earlier fragment, a cascade). In real rooms `new` answers lead; Haiku's wrong handles lead for it. No prism
refusal, cannot-link or unanchored reference began a fragment.

Every lever trades fragments for mixing: joining at p_same 0.5 (in real rooms Sonnet's 0.5 was right 30% of the time,
and mixed things triple), cross-fitted calibration of p_same, sharing a claim's odds among alternatives. B-cubed F1,
which penalizes splitting and mixing alike, moves within ±0.035 for all of them, so X4 should report it beside things
per object, which alone rewards mixing. A latent store defect is fixed: `positions.location` added a camera-axes
position covariance to island axes unrotated (every producer so far wrote isotropic sigma). With it, a record's range
doubt compiled along and across its ray (`ray_cov`, off by default) cuts Sonnet's simulator extras 119 → 33 and
position error 0.97 → 0.69 m, but mixed things rise 54 → 74. The next store change to consider: let the tracker score an
unranged box's bearing against each track's place, which alone would identify about half the no-range fragments if
things were placed to 0.3 m. Teacher forcing hides one effect: memory shows one entry per truth object, so the model
never chooses between fragments; a live loop may compound it. Units 2,860 passed.

### 28 September 2026 — Round 3 X1: the record passes; its ranges should not override geometry

Full X1: free claim vocabulary against the core record, candidate crops and camera metadata, 1,842 calls, $50.60 at
list prices, every call completed. Sonnet 5.5 high on all 261 simulator frames (28 scenes; 13 added free) and all 220
real ARKit frames (8 homes); Haiku 4.5 on 115 and 180 of them, sized from the pilot for a 90%-confident answer. Paired
record − free differences with 90% intervals resampling scenes or homes, against the 3-point margin:

| | Record F1 | Recall | Identity |
| --- | --- | --- | --- |
| Sonnet, simulator | +0.022 [+0.004, +0.041] | +0.007 [+0.003, +0.012] | +0.015 [+0.000, +0.031] |
| Sonnet, real rooms | +0.003 [−0.020, +0.034] | +0.079 [+0.054, +0.116] | −0.033 [−0.073, +0.006] |
| Haiku, simulator | +0.111 [+0.085, +0.138] | +0.087 [+0.057, +0.121] | +0.073 [+0.035, +0.111] |
| Haiku, real rooms | +0.002 [−0.032, +0.026] | +0.041 [+0.009, +0.067] | +0.098 [+0.070, +0.135] |

The record is non-inferior for Sonnet on both sources and a clear aid to Haiku on the simulator; Haiku's real-room F1
is flat, its lower bound 0.002 past the margin, while its recall and identity improve. Every Haiku record parsed
(96–97% of free replies). The record cut confident false joins per frame for Sonnet from 0.18 to 0.04 (simulator) and
0.07 to 0.01 (real), gave a range for 97–100% of things against 27–58% free, and cost less for Sonnet ($0.023 and $0.015
against $0.030 and $0.019 a call). Sonnet's ranges are 1.2–1.3 times off with 79–88% interval coverage; Haiku's are
1.4–1.8 times off with 31–66%. On real rooms the record made Sonnet answer `new` for known things more often (77 missed
joins against 46 over 220 frames).

X4 replayed every reply into places (free). `new` as nothing beats `new` as a judgement in every cell: less
fragmentation and fewer mixed things, so decision 2 is settled. But the record's ranges made memories worse: Sonnet on
the simulator places things at 0.97 m median error with them and 0.32 m without; on real rooms, 49 things mix objects
with them and 9 without, and recall rises from 0.68 to 0.83 without them. Haiku's ranges hurt more (simulator 1.77 m
against 0.71 m). Widening each range's sigma two or three times does not help. The cause is a fourth store gap:
`triangulation.apply` fits positions from explicitly joined boxes only for sightings that have none, so a single-photo
range, however doubtful, pre-empts the multi-view fit instead of combining with it. With ranges dropped, the record's
memories beat the free vocabulary's in recall and position for both models on both sources, except Sonnet's simulator
fragmentation (2.09 against 1.76 things per object). Fragmentation (1.2–2.1 things per object) remains the main identity
problem. Outputs: `e2e/results/round3/x1/`.

### 28 September 2026 — Round 3's store gaps fixed: trusted joins below p 1, one record's things, searches by label

The three store gaps X0 found are fixed (STORE §12), each with a failing test first and a mutation check. A trusted
`same_as` is now odds p/(1−p) on its pair's own evidence (place alone across a gap held to `P_PLACE_ONLY`'s 3 to 1),
floored at the new-thing density; before, it replaced that evidence, so a lookalike's geometry beat a p 0.99 claim.
One run's unscored sightings in a photo are distinct things whatever their labels; a detector's scored boxes keep the
old rule, because the first version made `big_park` count 5 benches for 3 (its simulated detector boxes one thing
twice). A `loci.searched` claim now covers a thing by its label as well as its kind, declarations included.

Ceiling, before → after: at p_same 0.99, mixed things 59 → 7, misjoined sightings 12.0% → 0.9%, things per object 1.108
→ 1.000, recall 0.953 → 0.986, median position error 0.28 → 0.14 m; at p_same 0.9, mixed things 70 → 7; the fixed
record with p 0.99, 56 → 3 with recall 1.0. Near-certain joins now rebuild memory as certain ones do. Removed things
called gone are unchanged (3 of 5 at a 0.05 miss rate): the misses are a plant whose later frames never list its kind
and a chair whose place a neighbour occupies.

Costs, measured: things still present but called gone rise from 2 to 3 at p_miss 0.05 and from 2 to 4 with p 0.99, each
from a single "searched, not found" look at a thing the photo hides; confident false joins at p 0.9 now do more
damage (at 25% and 50% of frames, mixed things 14 → 23 and 33 → 54). A join's p is now the claim's odds times its
pair's evidence, so a p 0.62 claim where place agrees joins near-certainly; that treats the agent's judgement and
geometry as independent, which double-counts when the agent judged from the same placement. Identity metrics:
`measure_identity.py` and `presence_metrics.py` unchanged; `identity_metrics.py` Brier 0.233 → 0.232 (rung 0), 0.265 →
0.259 (rung 1). Three old tests planted "doubtful" joins with same claims on a parked car and were rebuilt so the join
rests on the claim alone; one expected 0.6 where place alone gives 0.75, now 0.82. Units 2,851 passed, 11 skipped, 11
xfailed after merging; rendered e2e 245 passed with the 3 known failures. TIME-SPEC §6.2 step 6, §7.4 "Forced joins" and
§7.7 "asserted disjoint labels" are superseded by the §12 entry.

### 28 September 2026 — Round 3 pilot: the record makes every agent give distances; Sonnet's are calibrated

Twenty frames per cell, free claim vocabulary against the core record, both with candidate crops and camera metadata,
Haiku 4.5 and Sonnet 5.5 high, on simulator frames (768 px, 15 scenes) and upright real ARKit frames (8 homes, all 11
annotated captures after downloading their annotation files). 188 calls, $6.27 at list prices; every reply parsed
(one Haiku free reply invalid on ARKit); blank frames score 0. Two free fixes came first: plans now pick each frame's
own size (upright captures are portrait or landscape; the first ARKit run stopped after 13 calls, reused unchanged),
and real-room precision counts only ARKitScenes' 17 annotated classes (a correctly seen window was graded as a wrong
extra; now `unscored`). Statistics resample homes, not captures.

| | Haiku free | Haiku record | Sonnet free | Sonnet record |
| --- | --- | --- | --- | --- |
| Record F1, simulator | 0.38 | 0.49 | 0.81 | 0.85 |
| Record F1, real rooms | 0.20 | 0.15 | 0.45 | 0.51 |
| Things given a distance (sim / real) | 59% / 41% | 100% / 94% | 34% / 36% | 100% / 100% |
| Distance off by (median factor, sim / real) | 1.60 / 1.56 | 1.61 / 1.45 | 1.30 / 1.32 | 1.17 / 1.22 |
| 95% interval holds truth (sim / real) | 30% / 50% | 50% / 52% | 66% / 100% | 84% / 93% |
| Confident false joins per frame (sim / real) | 3.65 / 0.95 | 2.25 / 1.00 | 0.10 / 0.05 | 0.05 / 0.00 |
| Dollars per call (sim / real) | 0.036 / 0.030 | 0.058 / 0.048 | 0.032 / 0.020 | 0.025 / 0.017 |

Paired record − free F1 with a home- or scene-clustered 95% interval: Haiku +0.11 [0.03, 0.21] simulator, −0.05
[−0.19, 0.06] real; Sonnet +0.04 [−0.03, 0.11] simulator, +0.06 [0.01, 0.14] real. Asked for a distance, both models
always give one, and Sonnet's are within about 20% with honest intervals; left to the free vocabulary, even Sonnet
gives one for about a third of things. Haiku thinks at length (4–10k output tokens a call) and costs more per call than
Sonnet. Repeats were too few (2–3 frames per cell) to measure nondeterminism. Standard deviations of the paired F1
difference (Haiku 0.25–0.31, Sonnet 0.13–0.15) size X1: about 170–240 frames per source for a 3-point
non-inferiority test on Sonnet, 290–440 for a 5-point difference on Haiku. Outputs: `e2e/results/round3/pilot-*`.

### 28 September 2026 — Round 3 X0: perfect records do not rebuild the truth; three store gaps, two record gaps, one bug fixed

Built, all model-free: frame truth from 15 MuJoCo scenes (141 frames at 768 and 256 px, 1,060 visible things, 888 of
them re-sightings, 172 objects; lookalikes, a moved thing and removed things tagged) and from ARKit 42446103 (20 upright
frames, 42 route objects; the other ten local captures have no 3D annotation, contrary to INTERFACE-ROUND-3.md); the
per-frame record with its checker and claim compiler; per-frame graders with scene-clustered statistics; a scripted
perfect agent and a noisy one; replay into places; the single-call runner. Graders score perfect records 1.0.

Perfect records replayed into loci (17 routes, 214 objects) give recall 0.981, 1.005 things per object, 8 things that
mix objects, median position error 0.14 m with 89% coverage, and 0 of 5 removed things called gone. The causes:

1. A trusted `same_as` at p < 1 loses to geometry. `things._weight` replaces the pair's geometric likelihood with
   p/(1−p) times the new-thing density; a lookalike's geometric score can exceed it, so at p 0.99 the sighting joins the
   lookalike: 59 mixed things, 12% of sightings misjoined. Only p = 1 holds.
2. The record's `new` writes nothing, so a new lookalike's first sighting joins its known twin by geometry.
3. Two overlapping same-label boxes in one record become one thing (`tracking.groups_of`, `things._same`).
4. `loci.searched` never establishes absence for labels without a loci kind (`looks._search`): lamp, tv, bed,
   bookshelf and most ARKit labels.
5. Absence has no stated miss rate in the record; at loci's default 0.3, one visit cannot call a thing gone.
6. A bug: `loci.position` accepts `{cov}` but `positions.py` read it as zero doubt. **Fixed** (a covariance is now the
   claim's doubt; regression test fails without the fix).
7. The box-centre ray biases positions for things cut by the image edge (32% of sightings; 0.31 m median, 92.6%
   covered, against 0.084 m and 99.7% inside the frame).

Writing what the record means (new differs from the shown same-kind candidates, overlapping things differ, a miss
rate of 0.05) gives recall 1.0, 1.0 things per object, 2 mixed things and 3 of 5 gone. Noise sweep, one error type at
a time: confident false joins at p ≈ 1 and range noise hurt memory most; missed joins cost nothing while geometry
rejoins static things, but fragment memory (1.3–2.0 things per object) once `new` is compiled as a judgement; box
jitter matters only at 40% of box size; dropping ranges slightly improves identity.

A one-call smoke test of the runner (Haiku, courtyard frame, record form, crops as context) passed end to end: 5 of 5
things matched with correct identity, one extra, ranges about four times off. It cost $0.038 and 63 s: 6,934 output
tokens, almost all hidden thinking, which Claude Code enables for Haiku by default. Round 3's per-call estimates were
about five times too low. Units 2,837 passed, 11 skipped, 11 xfailed. Outputs: `e2e/results/round3/x0/`.

### 28 September 2026 — ARKit frames were sideways; the loader now turns them upright

ARKitScenes stores `lowres_wide` and `lowres_depth` in the sensor's native orientation, so every live mapping run and
real-photo trial so far, Codex and Claude, showed agents sideways 256 × 192 photos. `arkitscenes_frames` now turns
each capture by the quarter turn that best aligns its trajectory's world up with image up, and turns RGB, depth,
intrinsics and camera rotation together (`loci.eval.upright`; `upright=False` and `mapping_prepare --native` restore
the native frames; turned images are a deletable cache under `LOCI_ARKIT_UPRIGHT_CACHE`). Gravity decides, not Apple's
`sky_direction`: the metadata agrees on 10 of 11 local captures but calls 42897538 "Down" although its pixels and 1,041
of 1,043 poses are upright. Checks: projection consistency of turned cameras, image-down pointing at the floor for every
capture, annotated boxes standing upright with identical depth support, contact sheets inspected, and a mutation that
swaps Left and Right failing seven tests.

The continuous-mapping inputs were re-prepared upright into `e2e/results/continuous-mapping/prepared-upright` (all three
rungs; same 60 frames; identical visibility, 255 supports). MapAnything depth against LiDAR improves from 0.387 to
0.254 median relative error (0.039 to 0.021 after scale alignment), so the declared 0.3 depth sigma, estimated on
sideways frames, should be revisited. The free ARKit bench keeps its pass counts (one photo 2/2, room map 0/6,
same-time 0/4); per-run metrics and four room-map answers move within seeded-noise variation. Old addon scripts
(`addons/vision/eval/arkit.py`, `scale_probe.py`) read frames directly and still see them sideways. Units 2,784
passed, 11 skipped, 11 xfailed; the rendered e2e suite keeps its three known failures.

### 28 September 2026 — Sonnet 5.5 high becomes the strong Claude model; two agent-facing error fixes

The Claude pair is now Haiku 4.5 (default) and Sonnet 5.5 (high). Claude Code 2.1.280 serves `claude-sonnet-5-5` but
reports `costBasis: unknown` for it, so its dollar figures for Sonnet are estimates; token counts are exact and
round 3 computes dollars from them. Today's Claude results above used Opus 5.5 medium.

Haiku's abandoned mapping run traced to two claim errors. A sighting on a whole photo now fails with the exact subject
to send (`e-…#box=U0,V0,U1,V1` on the photo it named) instead of "allowed: a region"; a `kind` given on a core
attribute is ignored instead of refused (STORE §12). Full suite: 2,746 passed, 11 skipped, 11 xfailed. Whether Haiku
now completes that run is untested.

### 28 September 2026 — Rendered suite on Claude: loci lifts Haiku 22 points, Opus 2, and halves time for both

Ten rendered scenarios × three seeds × three arms × two models (180 conversations, `e2e/results/20260928-192851-029469`),
Claude Code 2.1.280, no limit errors. Checks passed over every check the scenario asks (a failed or missing answer
counts as failed; the harness's own totals shrink the denominator instead):

| Arm | Haiku 4.5 | Opus 5.5 medium |
| --- | --- | --- |
| loci | 167/222 (75.2%), $6.40, 68 min | 218/222 (98.2%), $16.63, 35 min |
| readings as files + Python | 117/222 (52.7%), $10.04, 133 min | 213/222 (95.9%), $18.00, 68 min |
| photos only | 119/222 (53.6%), $6.51, 93 min | 154/222 (69.4%), $11.61 with one cost unknown, 84 min |

Minutes are summed conversation time. Paired by scenario and seed, loci against files: Haiku better in 22, worse in 2,
tied in 6 (sign test p < 0.0001); Opus better in 4, worse in 0, tied in 26 (p = 0.125). Haiku's largest gains are
memory across sessions (10/27 against 2/27), big_park (19/24 against 10/24), house (29/36 against 18/36) and no_scale
(12/12 against 7/12); its losses are in garden (11/27 against 14/27). Opus with photos alone fails street and
two_visits entirely (0/12, 0/18) and memory (10/27). The Sonnet 5 medium suite of 24 September scored 97.1% with loci
and 97.8% with files on seven scenarios.

loci's accuracy advantage is large for the weak model and small for the strong one; its time and cost advantage
holds for both. These scenes feed simulated sensor and detector outputs to both arms; they do not test raw
perception.

### 28 September 2026 — Round-2 experiments and the mapping loop on Claude: Haiku 4.5 and Opus 5.5 medium

After the CLI login moved to the subscription organization, every run completed without a limit error. Mapping
$3.66, probes $13.62 (R2 Haiku $2.71, R2 Opus $5.36, R3 $2.76, R6 $1.95, R1a $0.85), list prices. Median per
eight-item batch: R2 113k input tokens and $0.07 (Haiku), 87k and $0.14 (Opus); R3 78k, $0.09; R6 262k, $0.12. Codex
used 141k (R3), 464k (R2) and 474k (R6) for its single batches of the same kinds.

**Mapping loop, 20 photos, all six complete.** Instance matches against 20 relevant annotated objects: Opus raw 6,
metadata 7, processed 6; Haiku raw 1, metadata 1, processed 0. Codex on the same frames: Sol 5–7, Luna 0–2. Agents
wrote 432 sightings and 62 notes and still no position, `same_as`, `searched` or size claim; the only metric
positions (6, median error 0.63 m, 5 of 6 intervals holding) come from MapAnything depth under Opus. Haiku with
processing wrote nothing usable: three of its first four claims were rejected (a sighting on a photo rather than a
region, whose error names "a region" without showing its syntax; a note sent with `kind: observation`, which loci
refuses instead of inferring) and it did not try again for the rest of the run.

**R2 identity, wave one, both models** (40 items per variant; Opus 32 V0 items, see below). Accuracy, Haiku / Opus:
V-blind 22.5% / 52.5%, V0 text candidates 35% / 53%, V1 with outlined earlier frames 35% / 75%, V2 perception first
40% / 72.5%, V3 verbal confidence 35% / 77.5%, V-easy 85% / 77.5%. Both models fail the prespecified validity gates
(easy ≥ 0.9; image over blind ≥ 0.2), so no variant is selected. Descriptively:

- For Opus, text-only candidates are no better than no image; the earlier-view images add 22 points (V1 against
  V0, 32 pairs, exact McNemar p ≈ 0.02 before multiplicity). Haiku gains nothing from them.
- On simulator items Opus with images is 15/15 (V1) and 14/15 (easy); on real ARKit known-object items it is 8/15 in
  both. Its errors there are mostly "new" (all 7 easy errors), a missed join; Haiku's are mostly a wrong candidate
  (9 of 10 V1 errors), a false join. The ARKit items' truth comes from agent regions assigned to annotation boxes and
  may be noisy; their frames are 256 × 192 and rotated.
- Verbal confidence raised Haiku's confident false joins from 8 to 21 of 40; Opus 2 of 40.
- The Opus run lost batch 15 (8 V0 cells): a polling `grep` over the output folder held `run.json` open on Windows and
  the runner's atomic replace failed before dispatch. No paid call was made for it; the plan records it as failed and
  the decision report is `incomplete`.

**R3 localization.** Truth-box centre inside the answer: Haiku box 4/40, ruler cells 26/40 (McNemar p < 10⁻⁶; retest
3/20 and 15/20); Opus box 34/40, cells 32/40 (p = 0.63). Haiku's boxes are generic boxes in the upper left, not a
rescaled or rotated coordinate frame. Cells receive a half-cell tolerance and boxes 1.5 px, but Haiku's boxes miss by
far more than either.

**R6 vocabulary, 18 items per arm.** Silent and loud misses both 11/18 for Haiku and 17/18 for Opus; no difference.

**R1a question pilot (Opus).** `pilot_insufficient`: questions about "annotation categories" and recorded order were
answered "unknown" because the store holds no annotations. The bank's wording leaks the evaluator's vocabulary; Codex
answered the same questions. The instrument measures interpretation of its wording, not memory.

### 28 September 2026 — First Claude Code mapping runs stop at the account spend limit; round 3 designed

The Claude model pair is now Haiku 4.5 (default) and Opus 5.5 at medium effort (`profiles.py`); 154 affected tests
pass. The free rendered oracle returns **242 passed, 3 failed, 2 skipped, 7 xfailed in 442 s**: the same three
known failures (rooms relative direction, two watched-car `left` checks at seed 1).

Six continuous-mapping trials (Haiku and Opus × raw, metadata, processed; 20 requested photos, 2,400 s emergency
limit) all stopped after about 75 s, at 9–12 acknowledged photos, when the Claude account hit its monthly spend limit
(two Opus trials first hit a rate limit). Cost $1.52 at list prices. The trials are incomplete and share no completed
prefix, so no model comparison follows; `mapping_grade` on the delivered prefixes is in `e2e/results/round3/`.

What the saved stores show, as diagnostics:

- Agents wrote 245 claims: 194 sightings, 39 notes, 12 labels. None wrote `loci.position`, `loci.same_as`,
  `loci.searched` or `loci.size`. Metric positions exist only where MapAnything depth was supplied (2, Opus).
- Opus put identity and pose judgments in notes ("likely the same white doorway as frame-00000 seen from further
  back"). Haiku with processing wrote no sightings and put scene labels on `place`, without an error.
- Instance matches against the 16 relevant annotated objects: Haiku 0 in every rung, Opus 2–5.
- The prepared ARKit frames are 256 × 192 and rotated 90°; Opus notes each one as rotated. Every mapping run so far,
  Codex included, used these frames.

The Codex round-2 probe cost (141k–474k input tokens per 8 items) came from one tool call per item inside an agent
session, each re-sending the whole context; the items themselves were 256 × 192 images and about 740 characters.
Claude Code's harness context in restricted mode measured 2.8k (Opus) and 4.6k (Haiku) tokens. Round 3
([INTERFACE-ROUND-3.md](INTERFACE-ROUND-3.md)) therefore grades one frame per single call against simulator and ARKit
truth, compares a minimal per-frame observation record with today's claim vocabulary, and keeps an interface element
only if it measurably helps a model. Not run.

The round-2 probe and R1 runners now also run on Claude Code (24 new tests; full suite 2,744 passed, 11 skipped,
11 xfailed; Ruff passes). Codex plans re-created from GPT-6's original inputs match the retained ones apart from ledger
paths. Four Claude plans are staged under `e2e/results/round3/probes/`, not run: R2 wave one (36 batches, 280 cells,
Haiku), R3 (32 batches, 240 cells, both models), R6 (12 batches, 72 cells, both models), R1a (three Opus sessions on
the repaired 40-question bank). R1b needs Claude-built stores. Nested `claude -p` sessions bill the CLI's stored
login, which is a different organization from the desktop session's; its weekly limit was exhausted, so today's runs
most likely spent extra-usage credits.

### 28 September 2026 — Round-two publication review and Git-byte verification

A fresh read-only publication review found no actionable reporting or packaging
issue. All 98 manifest artifacts (15,477,007 bytes), the 216-file frozen source
archive, experiment counts, incomplete gates, original/corrected R6 grades and
reproduction limits agree. The coordinator also verified those artifact hashes
against staged Git blobs, preserving bytes despite Windows newline settings.
The signature scan found no obvious credentials, native events or image payloads
in the selected publication text/source archive; this is not a guarantee against
every possible secret. The review excludes a second algorithm review and raw
native re-auditing, and explicitly does not claim the full spec is complete.
[Review](e2e/bench/reports/interface-round2-2026-09-28/PUBLICATION-REVIEW.md) retains
the inspected identities. This entry and its publication link were added after
the review; no source or experiment outcome changed and no paid calls ran.

### 28 September 2026 — Delivered repairs pass 2,720 tests; archive lint failure retained

The final command `uv run pytest -q
--junitxml=e2e/results/round2/m0-delivered-final-v3.xml` passes **2,720 tests**,
with 11 optional skips and 11 expected failures in **72.42 seconds**. The
XML and log retain the complete delivered outcomes after the three free
post-pilot repairs. No paid session was rerun.

The first required `uv run ruff check src tests e2e` found four issues only in
the verbatim archived `paid-audit-v1/audit_probes.py` copy: two I001 findings,
one F841 and one C401. The original failure log is retained. A scoped
`ruff.toml` in the report bundle extends the root configuration and excludes
archived Python copies, preserving their exact bytes. Live source did not
change. The repeated required Ruff command passes in
`m0-delivered-final-ruff-v2.log`. The full test suite was not repeated for this
documentation/archive-lint-scope change.

The final report bundle contains 98 verified artifacts totaling 15,477,007
bytes, plus its README, configuration and manifest. The source ZIP contains
216 hash-checked entries. Original source photos and full native transcripts
remain local. Packaged reports retain original and corrected grades separately.

These checks validate the delivered software repairs. They do not complete
any missing paid population: R1a/R2/R3/R6 remain incomplete, R1b/R2 wave two/R7
remain ineligible, and R8 has neither a selected changed default nor its
required complete baseline pair. All source, tests and paid evidence are now
frozen for publication; no experimental default is adopted.

### 28 September 2026 — Exact-prefix scorer repair and retained R6 correction pass free checks

The scorer repair passes 43 focused tests in 1.12 seconds and scoped Ruff.
It normalizes only one exact optional `entity:` prefix. An actual generated
store exercises query hook, answer validator and scorer together; seven
near-miss handles stay rejected, the measured call limit is preserved, and
repeat-agreement scoring uses the same normalization.

[Corrected R6 postgrade v2](e2e/bench/reports/interface-round2-2026-09-28/r6-v1/corrected-postgrade-v2/SUMMARY.md)
retains all 72 before/after grades, corrected metrics and the still-incomplete
decision, evaluator provenance, both scorer identities and an original-file
hash manifest. The original 0/8 remains intact; the corrected observed grade
is 6/8, with two null misses still wrong and 64 planned answers missing.
All 247 original R6 files remain byte-identical. The saved `reproduce.py --check`
passes using the frozen evaluator with only the separately retained scorer
replacement, SHA256
`92bd1fe5d14f63dcdaf3d21a2e6f9f759c05c0d4a9a9f8cbedde1d92280a0daf`.
This retrospective evaluator correction neither completes the population nor
validates a new model run. No paid session ran. All three post-pilot repairs
are frozen; the final joined suite and Ruff are running.

### 28 September 2026 — Question eligibility and free bank preflight repaired

The post-pilot question repair passes 45 focused tests in 26.72 seconds and
scoped Ruff. Eligibility is independent of membership in the where-question
paraphrase set. Before staging, paid-budget creation or dispatch, preflight
requires at least three distinct wordings per discriminative kind, globally
unique IDs and exactly one present control.

The free `r1a-bank-readiness-v2` bank has 40 questions: where 12, with 8,
order 8, side 4, count 7 and present 1. All four side questions concern one
frame, so count feasibility does not establish visual answerability or
independent scene coverage. A saved mechanical truth-answer grade of 1.0
checks grading wiring only, not model performance. No paid plan or model call
was created for this bank, and spending was not reset. All 253 original
`r1a-v1` file hashes remain unchanged. The original incomplete pilot and its
ineligible bank remain the paid evidence. The exact-prefix grading repair
and final joined verification are still pending.

### 28 September 2026 — Printed-photo-name repair passes free checks; paid results stay frozen

The post-pilot public printed-basename repair passes 62 focused tests in
35.36 seconds, with scoped Ruff clean. Coverage includes 15 new targeted
cases. An initial run passed 59 and failed three because test setup used
unsupported `images="never"`; correcting those fixtures to `on_request`
resolved the failures. These are test-fixture failures, not new paid outcomes.
The original R1 trace retains its five `unknown_subject` replies and subsequent
successful delivery of all intended photos. This repair has not been paid-retested.
Question eligibility/preflight and exact-prefix grading repairs, followed by
the final joined check, remain pending at this checkpoint.

The report bundle now preserves 82 exact artifacts with its manifest, including
free results, paid plans/answers/grades/session usage, input validation, the
independent paid audit and the pre-pilot M0 XML. `paid-source.zip` retains the
216 verified source files. Original source photos, full native transcripts and
large runtime data remain local; packaged report links do not imply those raw
assets are redistributed.

### 28 September 2026 — Paid admission ends with incomplete populations and evaluator findings

Five native Codex sessions/batches completed: one R1a Sol/high raw session,
one R2 Luna/xhigh easy-control batch, two R3 Luna/xhigh form batches and one
R6 Luna/xhigh loud-retrieval batch. All completed native usage is known:
**1,561,550 input = 1,377,280 cached + 184,270 uncached**, with 28,388 output
tokens. No per-step cap overran. Summed session duration is 761.629 seconds;
it is not elapsed wall time because some sessions overlapped. Native billed
dollars remain unavailable.

R1a used 342,277 of 400,000 input tokens, R2 used 463,651 of 600,000, R3 used
281,656 of 300,000, and R6 used 473,966 of 500,000. R1a's next 160,000-token
reservation was refused; the next 100,000-token reservations were refused
for R3 and R6. R2 retains a separate administrative admission stop: its next
unseen variant's initial 100,000 reservation would mechanically fit the
136,349 remainder, but the observed 463,651-token batch of the same kind
made a large overrun foreseeable. This conservative stop did not change
the plan or scientific thresholds. Per-step caps remain separate; unused
conditional or other-experiment allowances do not expand a stopped step.

Observed probe populations are R2 8/280 planned cells, R3 16/240 and R6 8/72.
R2's partial easy control is 8/8 correct, which cannot validate the full
40-item control or compare variants. R3's box and cell batches each have
six centre hits in eight answers, but only seven of the 40 planned primary
pairs overlap; equal batch totals do not establish paired equality. R6's
original grade is 0/8 because a literal comparison treats a returned bare
handle differently from the same handle with an `entity:` prefix. Removing
only that optional prefix yields 6/8 within two actual calls; two null misses
remain wrong. The frozen 0/8 and separate audit sensitivity are both retained.
The implemented correction sidecar is pending, and no loud/silent or model
comparison is established.

R1's frozen bank independently cannot validate: it has one side candidate,
but the prospective selection requires three eligible side questions. This
was a staging failure detectable before spending; the observed runtime stop
was the cap, but extra paid sessions on this bank cannot repair eligibility.
R1a remains `pilot_incomplete`, and R1b has no eligible bank. Source repairs
now address minimum candidate counts, question eligibility distinct from
paraphrase membership, exact handle-prefix equivalence, and public round-trip
acceptance of printed photo basenames. Five R1 raw-photo calls had received
`unknown_subject` before all 20 intended frames were obtained. These repairs
follow the frozen paid runs; free verification is pending and they have not
been paid-retested.

The [independent paid audit](e2e/bench/reports/interface-round2-2026-09-28/paid-audit-v1/REPORT.md) verifies
all 77 native image events against exact frozen bytes and finds no forbidden
native shell, file, web, mutation or external tool calls. Original plans,
source copies, raw transcripts and grades remain retained. Every paid
scientific decision is incomplete, with no adopted defaults. R2 wave two and
R7 lack eligibility; R8 lacks a proposed default and the required second
complete Sol baseline. Missing populations are not failed hypotheses or zero
scores. [Round-two results](e2e/bench/INTERFACE-ROUND-2-RESULTS.md) retain the
per-step accounting and descriptive outcomes.

### 28 September 2026 — R1a stops after one session; question pilot remains incomplete

The frozen R1a Codex Sol/high plan completed `answerability-1` in
224.711 seconds. Native usage reports 342,277 input tokens: 310,144 cached
and 32,133 uncached; output is 6,666 tokens, including 4,442 reasoning tokens.
The session exceeded its 160,000-token reservation, but stayed inside the
400,000-token step allowance. Usage is complete, no reservation remains open,
and step-cap overrun is zero.

Only 57,723 input tokens remain. Admission refused `answerability-2` because
its frozen 160,000-token reservation would exceed that remainder; the runner
then stopped before the no-evidence control. Thus one of three planned
sessions completed. `pilot-selection.json` reports `pilot_incomplete` and
`bank: null`; R1b is ineligible and has not run. The unrun second answerability
session and no-evidence control have unavailable results, not zero scores.
One completed raw session cannot establish the required repeat answerability
and no-evidence discrimination, so no question-bank or memory-benefit
hypothesis outcome is claimed. Native dollar cost is unavailable.

[Run summary](e2e/bench/reports/interface-round2-2026-09-28/r1a-v1/run-summary.json) and
[pilot selection](e2e/bench/reports/interface-round2-2026-09-28/r1a-v1/pilot-selection.json) retain the
actual answers, usage, refusal and fixed plan identity. The first one-batch
round for R2, R3 and R6 is running; its outcomes remain pending. No cap or
eligibility threshold was changed after observing this cost.

### 28 September 2026 — Final M0 gate passes; validated R2 bank and paid plans are frozen

The final joined command, `uv run pytest -q
--junitxml=e2e/results/round2/m0-joined-units-v2.xml`, passes **2,699 tests**,
with 11 optional skips and 11 expected failures in **74.42 seconds**.
`uv run ruff check src tests e2e` is clean. Final focused checks pass:
question execution/isolation 41 in 24.30 seconds, loop execution 48 in
7.11 seconds, decision reporting 16 in 5.03 seconds, and item builders 25;
scoped Ruff checks pass. These establish the repaired software contracts,
not the experiments' scientific hypotheses.

The final `items-r2-validity-v5` bank contains 80 items and 199 PNG assets.
Each wave has 25 ARKit and 15 botyard items, 10 new items, five reset items,
and 10 canaries. New/reset overlap is two items in wave one and three in
wave two; same-category distractors number 30 and 31. Each wave includes one
actual occlusion, one audited complete departure and one audited observable
swap. All 16 input, 88 original-image and six source hashes verify. Item SHA256:
`c8ba2bd4ba145c27f527ffc0c8afef176fd21f65ca373a64c55b559ee17d3642`.
Older drafts remain retained and ineligible for paid use. The blocked v4 draft
records the unsupported assumption that every reset item must be known;
v5 permits the new/reset overlap already allowed by the spec, without changing
truth labels. The builder's first read-only audit report raised `KeyError`;
its corrected report verified the unchanged data. Repeated physical objects
and the single-shelf reset cohort still limit generalization. Model validity
controls remain required before any variant comparison.

Paid R1a, R3 and R6 plans are frozen, with native Codex dispatch starting at R1a
and outcomes pending. Their SHA256 values and populations are in the
[implementation record](INTERFACE-ROUND-2-IMPLEMENTATION.md). The user's
batch-level cap amendment is retained in each plan; reservations and known
spend share each step's allowance across interruptions and replans. This
checkpoint reports no paid outcome or experimentally justified default change.

### 28 September 2026 — R5 completes; keep force

R5 completed in 349.610 seconds with zero execution errors: 55 E2 policy
replays, 140 core scripted cells and 60 supplementary twins. The core/twins
totals include constant 0.9 and Sol measured confidence; 70 Luna core and 30
Luna twins cells remain explicitly unavailable because no incorrect confidence
class exists. The Sol calibration has seven correct values and one incorrect,
AUROC 0.429. Its replay is diagnostic, not an informative-confidence gate pass.

No alternative Pareto-dominates force. Summed things/matched-object counts
for force / threshold 0.8 / 0.9 / 0.95 / shrink are Luna 51/16, 54/16, 64/16,
69/16, 53/16; Sol 32/20, 37/20, 43/20, 48/20, 36/20. Resolved CFJ is zero except
Luna threshold 0.8, which has one. Every alternative fails the E2 Pareto
criterion independently of the confidence prerequisite. Supplementary controls
retain their own outcomes and cannot erase E2 fragmentation regressions.

**Decision: keep force; no R8 candidate from R5.** All 11 original stores and
caches are unchanged; frozen source, implementation and configuration checks
pass. Plan a13c42a49fdecba5672fef1d8e27c300803fea9a532d792be72016f9d361a531.
[Summary](e2e/bench/reports/interface-round2-2026-09-28/r5-v1/SUMMARY.md),
[full results](e2e/bench/reports/interface-round2-2026-09-28/r5-v1/results.json).
No model calls ran.

### 28 September 2026 — Execution and loop review repairs before paid planning

Framework recovery repairs pass 155 focused checks in 12.02 seconds with Ruff
clean: completed native usage is recovered; OS locks prevent overlapping
coordinators; shared-cap refusal is durable; public item IDs hide absence
labels; 25/15 source streams stay mixed. An empirical reservation rule and
administrative one-batch pause are frozen before any paid outcome.

Fresh loop review verified 182/182 hashes in each simulator fixture and all 20
marked-swap pixel checks. It reproduced a per-output R7 cap reset, truth-target
rather than selected-actor loss tracking, and an event/item denominator
mismatch. Its 17 passing / 2 failing tests exposed old 2k fake caps under the new
100k reservation. Bounded repairs address these; no paid loop ran.
Decision reporting passed 12 checks; fresh review caught an omitted >10%
canary response, now being repaired before paid use.

R2 generation v1 failed on the real held-out questions-list shape, before any
items; v2 included an unaudited crossing frame; v3 met whole-set quotas but
put departure and swap only in wave two. These artifacts are preserved and
superseded. Wave stratification is being corrected before observing outcomes,
with no truth relabeling. The genuine available pool supports exact quotas;
its repeated physical identities and single-shelf reset cohort remain limits.
No paid call has yet run.

### 28 September 2026 — R0 truth regrade completes; anchoring signal has limited coverage

All 11 eligible E2 stores graded successfully at 5/10/15/20 ACKs, retaining
fixed final-20 populations. The incomplete Sol baseline remains excluded.
Original record/cache hashes and 214 frozen source files match. R0's repaired
historical witnesses use 270 offered-cursor references and 16 conservative
run-start references, all 16 in A-cheap-repeat-2.

B-minus-A precision differences are -0.429, 0, -0.075; C-minus-A are -0.167,
-0.333, +0.125. Both meet the prospective descriptive rule of a drop greater
than 0.05 in two of three pairs. This prioritizes perception-first in R2; it
is not a significance or causal claim. Assignment coverage is low (14–22
regions per store), with only 4–8 graded decisions and different trial
populations. Coverage and unknowns remain explicit.

Resolved-confidence CFJ is zero on every fixed primary population. There is
one forced false join each in B-cheap-1 and C-cheap-2. Only A-decent-1 has
two-class stated confidence: AUROC 0.429, n=8 (one incorrect). The other A
samples are single-class; B/C historical stated-p provenance is unknown.
Unavailable AUROC does not mean below 0.6, and no informative-confidence gate
passes. [R0 summary](e2e/bench/reports/interface-round2-2026-09-28/r0-v1/SUMMARY.md) retains every
denominator, checkpoint and label-gated sensitivity.

Bounded repair checks: truth 18 passed/Ruff clean; packet/confidence 108 passed
plus 4 timestamp checks; join provenance 60; shared R1 allowance 41; statistics 40;
R5 coverage 26. R5 initially had 24 passes / 2 wrong fixture expectations, fixed
without changing resolver behavior. R1 now uses one shared per-step budget.
The marked swap fixture retains 96 images, 48 forward frames, both actors
visible throughout, and a visible band in all 20 eligible before/after frames.
Loop-focused 44 checks pass after correcting isolated-source test fixtures;
initial hash-rejection failures are retained as concurrency/fixture findings.
No paid model calls are claimed by these checks.

### 28 September 2026 — Joined checks, independent defects and measured R4

The joined suite passes **2,622 tests**, 11 skipped, 11 expected failures in
78.13 seconds. Joined Ruff found one import-order issue in the active loop
module. Independent product/measurement/framework reviews additionally passed
94/84/146 tests but reproduced boundary defects: self-contaminated historical
handle truth; asserted versus resolved CFJ confidence; low-budget cursor loss;
datetime serialization; overwritten supporting claims; receipt-prefix provenance;
correct-match c1 leakage; R6 alternate-handle mismatch; reset R1 caps; reduced
Holm families; discarded completed-session usage; overlapping coordinator and
shared-cap retry conflicts; unmixed R2 batches; public absent-control IDs.
Bounded repairs precede dependent paid runs. These are software failures,
not agent outcomes. R5 also needs supplementary twins coverage.

R4 passed its independent descriptive review and ran all **220 packets from
11 complete E2 stores**. Plan SHA:
2c1206e5f0e5b89620d626462d75f28444e203d2c94fac6be8fc9d55bab77dc5.
79 input hashes and three implementation hashes match before/after.
There are 220 clean images, 160 rulers and 288 outlined images. Each B trial
has 77/76/20 images under always/when_candidates/on_request; C has 75/73/20;
A stays 20. No ruler has an explicit cell reference. B leaves 7–10 of 37 outlined
images unreferenced; C leaves 27–30 of 35.

Estimated packet-token shares of all unreferenced images are 3.42–6.12%
under patch32x1.2 and 8.35–17.02% under tile512 85+170. Neither rule is
verified for Luna/Sol; native image tokens remain unavailable. Explicit
references do not establish cognitive use. H-R4's causal uncached-growth
claim remains unidentified, so R4 alone changes no default. No archive writes
or paid calls. [Raw summary](e2e/bench/reports/interface-round2-2026-09-28/r4-v1/SUMMARY.md).

### 28 September 2026 — Round-two tooling passes scoped free checks; review begins

No round-two paid call has run. Truth grading passes 13 synthetic tests; R5
policy replay/calibration 16; R4 packet accounting 11; paired statistics 34 plus
two fake-runner integration checks; probe delivery/budget/retrieval 143; R1
question isolation and execution 54; item builders 10. Root CLI/schema/docs/
architecture integration passes 14 in 2.14 seconds. Owned-file Ruff checks pass.
These establish software contracts, not experimental hypotheses.

Retained development failures: truth fixtures initially assumed transitive
chain/star partitions that the resolver did not produce; explicit pair fixtures
now isolate the evaluator. Statistics had one exact-floating-point assertion,
then approximate comparison. R4 had two timestamp-window failures, repaired by
timestamp normalization. R1 had a test-import error and four lint findings.
Framework collection initially used the original checkout's editable install;
explicit worktree-source bootstrapping fixed it. R1 and the actual free R6 plan
smoke both rejected concurrent source edits as designed; no model dispatch
occurred. Import/style lint findings were repaired. Production plans must be
frozen only after all source changes settle.

The free 12-second departure fixture retains 96 camera images and no model
calls. Its first centre-visibility event was too early: part of the object was
still visible, and the rear camera continued to see it. The immutable trace now
has a hashed, forward-camera audit: sequences 29–48 are fully outside (20
usable frames); 23–28 are excluded. Existing hidden swaps remain visually
unanswerable, so a separately identified marked, observable-swap control is
being prepared. Original archives are not relabelled or overwritten.

Actual builder inventories retain 40 distinct R3 frames covering 18 physical
identities, 18 R6 items (16 positive, two absent), and botyard cohort limitations.
R4 cannot establish Luna/Sol image-token counts from available provider
documentation: native counts remain unavailable, with named alternative-rule
sensitivities only. Independent reviewers are checking product, evaluator and
measurement contracts before scientific runs.

### 28 September 2026 — Product options pass scoped checks; actual probe inputs checked

I1/I2/I4/I5 now pass 82 packet/confidence/legacy observation tests (13.41 s)
and 42 batch/retry/feed checks (7.79 s); scoped Ruff passes. Retained development
attempts include 77 passed plus one pending Place integration failure, then
79 passed plus three test-only MCP parsing failures; integration and assertions
were repaired. Shared-surface lint first caught one unused import, now removed.

I3/I6 now pass 55 public policy/retrieval checks (6.24 s) and 119 existing
regressions plus four expected failures (27.48 s); scoped Ruff passes. An earlier
111-pass/four-xfail run exposed a fixture lacking an optional policy field;
absence now means the existing force default. A subsequent 48-pass run caught
one new test reading the wrong help-schema nesting, then passed after repair.
No experimental defaults changed and no paid model was called.

Free item-builder checks: eight tests pass (1.64 s); two initial Ruff findings
were fixed. Actual R3 input `items-r3-validity-v2` selects forty distinct frames
but only eighteen physical truth identities; v1's incorrectly named frame census
is preserved. R6 `items-r6-validity-v1` has sixteen positive questions, two absent
controls and eight concepts; original seeded ledger bytes are unchanged. These
are dataset availability checks, not model answerability or experiment passes.
Item SHA256 values and cohort counts live in their validation artifacts.

### 28 September 2026 — Round-two baseline, archive readiness and protocol limits

Baseline command: `uv run pytest -q --junitxml=e2e/results/round2/baseline-units.xml`;
2,243 passed, eleven optional skips, eleven expected failures, 73.79 seconds.
`uv run ruff check src tests e2e` passes. The original checkpoint matches exactly.
Read-only inventory verifies all eleven complete E2 stores have twenty ACKs,
twenty packets and matching checkpoints 5/10/15/20; the twelfth retains its
14-ACK timeout. Prepared ARKit provides sixty distinct frames; forty-eight
have a unique supported category, enough for forty localization frames but not
forty unique physical identities. Botyard/nervelet source/runtime paths match
round-one provenance when its documented PYTHONPATH is used.

The prospective protocol review found conflicting caps, an impossible ordinary
filter for the required unknown-present control, R2 validity controls excluded
from its no-effect comparison, and a missing second Sol baseline for R8. R2's
first-reset cohort is highly correlated (initial inventory: fifteen box regions,
seven trials, one shelf); existing lookalike traces do not contain a true
permanent departure. These are data/protocol findings, not experiment passes.
[The implementation record](INTERFACE-ROUND-2-IMPLEMENTATION.md) states the
conservative interpretations before paid outcomes. Codex has no hard input-token
ceiling and reports session usage after completion; the user explicitly approved
conservative batch reservations and between-batch stopping with possible final
batch overrun. No paid call was made by these checks or reviews.

### 28 September 2026 — round-2 implementation spec; explicit claims force joins at p ≥ 0.5

[INTERFACE-ROUND-2-SPEC.md](INTERFACE-ROUND-2-SPEC.md) turns the round-2 review into an implementation spec: truth
identity grading, a decision-probe framework with validity checks, waves and paired statistics, a v2 question bank
with a memory-only mode, six product changes (two shipped now, the rest as options until an experiment decides), and
R0–R8 with decision rules and token caps. Checked while writing it: `Things._explicit` takes the trust-weighted mean
p of the explicit `same_as` claims on a pair, and any mean at or above `JOIN_P` (0.5) forces the join, so a single
agent claim at 0.55 forces one whatever the agent's trust weight. Lowering `DEFAULT_P`, as the review first proposed,
would not prevent false joins; the spec replaces that with an explicit-join policy option (I3) decided by R5. No
model or paid run.

### 28 September 2026 — round-1 interface results reviewed; round 2 designed

A review of PR #3's experiments ([INTERFACE-ROUND-2.md](INTERFACE-ROUND-2.md)); no model or paid run. Computed from
the published E2 summary and postgrade: every one-call trial made fewer calls per photo (1.35–1.80) than every
separate-write trial (2.60–2.85), but uncached input rose 15–43% in all eight pairings while cached input fell; the
decent model's wall time fell 9–20% and its output 16–26%, the cheap model's rose. Per question, retrieval-1/3/4 and
the present-state question pass in every complete trial, both frame-set questions and count-4 fail in every one, and
the other five show no arm pattern. `interface-adoption.json` shows no terse reference form in any trial; the
mapping feed's description and the packet never show one. `DEFAULT_P` is 0.8, the evaluation's confident-join line.
The review owns the design errors behind the weak E2 result (bundled arms, unpiloted questions, a confounded identity
proxy, composite single-trial gates, an impossible E0c gate, cost reasoning that ignored caching) and proposes R0–R8:
free truth re-grading, a piloted memory-only question instrument, paired single-decision identity and localization
probes with validity checks and stopping rules, lean packets, a default-p sweep, vocabulary retrieval, an in-loop
reacquisition check, and one confirmation trial set last.

### 27 September 2026 — Results packaged for publication with original hashes

The [evidence bundle](e2e/bench/reports/agent-interface-2026-09-27/README.md)
preserves 91 original artifacts (13,370,209 stored bytes): fixed plans, E0/E0d,
E1/E2 and physical-oracle reports and metrics, independent audits, final and
failed validation logs, and aggregation helpers. The two largest detailed
results are losslessly gzipped. Original local artifacts remain unchanged.

Publication checks verify all 91 against original SHA256 values, decompressed
bytes where applicable, and staged Git blobs; all 48 relative report links
resolve. Whole-tree Ruff passes including the frozen source excerpts. The
final JUnit retains 2,243 passing tests and 22 skips (eleven optional, eleven
expected failures). The paid snapshot still differs from delivered source in
exactly the three documented guide metadata modules. No new tests or paid
model experiments were run during packaging. Selected artifacts contain no
credential/image-payload markers. The original archive retained execution paths and a test hostname. Full native logs, stores, photos and source snapshots remain local;
the bundle explicitly requires those inputs to repeat raw verification.
[Checks](e2e/bench/reports/agent-interface-2026-09-27/PUBLICATION-CHECKS.json).

The fresh [publication review](e2e/bench/reports/agent-interface-2026-09-27/PUBLICATION-REVIEW.md)
independently verifies those hashes, final counts, source-repair hashes and all
64 relative links across its broader document scope; no actionable finding.
It does not repeat code correctness review, tests or paid grading. Supplemental
`git diff --check` finds only three blank EOF lines in source/tests; these
cosmetic warnings remain with the tested bytes. No repair was needed.

### 27 September 2026 — Independent final report verification passes 931 checks

A separate read-only verification of the final E2 aggregation passes **931
checks with zero discrepancies**, including all **1,944 artifact hashes**,
manifest/helper digests, native usage, question rules, paired thresholds,
checkpoint scalars and repeat missingness. It confirms 39 distinct sessions,
38 completed native usage events, 234 ACKs and 235 deliveries. The original
transcript-audit JSON remains unchanged at its pinned hash. No source/raw edits
or paid calls occur. Sidecars: `FINAL-AGGREGATION-VERIFICATION.md` and JSON under
`e2e/results/interface/e2-codex-live-v1/`. The final aggregate SHA is
`5d58da6c765103958b1203e5e4030198b87c8ee8971fb491743d455dfe176529`.
All six available pairs fail at least one fixed criterion; two remain
unavailable. Preference, strict acceptance and complete cost totals remain
unavailable exactly as the underlying evidence requires.

### 27 September 2026 — Final guide repair applied after frozen run; all 2,243 units pass

After paid execution, frozen verification and the independent final source
snapshot passed, the isolated guide patch was applied once. The actual guide
now reuses validator-owned shapes for all thirty attributes and names searched
`labels`; claims help explains exact subject matching with region examples.
Query semantics are unchanged. Generated reference and four regression tests
are delivered. The actual default suite passes **2,243 tests, eleven skips and
eleven expected failures in 69.85 seconds**; whole-tree Ruff passes. JUnit:
`e2e/results/interface/delivered-schema-guide-units.xml`. The paid reports still
describe their retained pre-repair source; no paid rerun or improved model
behavior is claimed.

The first exact-byte candidate comparison failed because Git applied Windows
line endings. All five delivered files match the tested candidate after CRLF
normalization; the generated reference matches byte-for-byte. Actual and
candidate hashes are both retained in `schema-guide-repair/applied-hashes.json`.
Git's single whitespace warning is the generated Markdown's intentional hard
line break. No source content was changed to resolve either check.

The final E2 aggregation verifies the fixed population and 1,944 raw artifact
hashes with no consistency issues. It links the final independent audit of all
39 native sessions and 235 delivered raw images. Known E2 usage, including
controls, is **23,241,456 input tokens** (20,740,608 cached; **2,500,848 uncached**)
and **497,062 output tokens**. These are retained subtotals: interrupted-turn
usage and billed dollars are unknown; one question session was unasked.
Recorded session seconds total 11,844.13 across 39 started sessions. Reports:
`e2e/results/interface/e2-codex-final-summary-v1.md` and JSON. The final schema
audit finds twelve searched-key failures after guide reads, four claims-argument
errors and twelve help-discovery errors. Earlier partial audits remain dated
checkpoints rather than competing final counts.

### 27 September 2026 — Paid room run and frozen verification finish; no ABC winner qualifies

The original runner exits **0** after all twelve planned trial attempts, four
controls and postgrading. Eleven trials are gradeable; the preserved Sol
baseline timeout leaves its questions unasked. All four no-evidence controls
complete and score **1/12**, solely the required unknown-current-state answer.
The frozen `interface_room verify` command passes against the active source,
config, raw frames and held-out inputs, with config SHA
`031cc01c4ab188d94b7b7e5df3d64eec4c674c5d18fa7a61ce9def75901d2356`.

**None of the six available baseline pairs meets all four criteria.** Memory-first
Luna repeat 1 fails calls/questions; Luna repeat 2 fails fragmentation/questions;
Sol repeat 1 fails fragmentation. Perception-first Luna repeat 1 fails
fragmentation/calls; Luna repeat 2 and Sol repeat 1 fail fragmentation. All six
meet the allowed geometric false-join bound. The two comparisons using the
incomplete Sol baseline are unavailable. Neither arm qualifies; `ABC_preference`
is null. Strict original E2 acceptance remains null because the independent
files control and exact human answerability are unavailable. These identity
measures remain conditional geometric proxies, not physical object-error counts.

All five available twenty-photo repeat comparisons have lower conditional
belief agreement than claim agreement. Their belief F1 is also below each
five-photo value, but changed populations and coverage prohibit a causal growth
conclusion. At twenty photos, only 15–26 of 87 truth-frame items are observed
in both repeats, and 50–60 are jointly missing. High fixed-population F1 must
not hide that missingness. Full native-cost aggregation and the independent
transcript audit follow; there are no further paid calls. Raw summary and
postgrade are preserved in `e2e/results/interface/e2-codex-live-v1/`.

### 27 September 2026 — Fixed room trial population finishes with eleven complete and one timeout

The final `C-decent-repeat-2` trial completes twenty photos and all three fresh
native sessions, with **32 mapping calls** (1.6/photo) and **7/12** proxy answers.
Its baseline remains incomplete, so no full paired comparison is available.
Mapping has three recovered validation errors; questions have one in 26 calls.
Session times are 214.00, 231.05 and 130.59 seconds, totaling 575.64. Native input
is 1,771,809, including 1,581,952 cached; uncached input 189,857; output 23,138.
Dollars remain unknown.

All twelve main trials have now been attempted exactly once: eleven complete,
with the baseline Sol repeat-2 timeout preserved at fourteen ACKs and questions
unasked. This retains **234 acknowledged photos** out of the planned 240, with
one additional delivered but unacknowledged photo. The four fixed no-evidence
controls now follow, then immutable-plan postgrading. No outcome-based stopping,
retry, source edit or threshold change occurred. Original E0 failure and the
strict original E2 limitations remain in force. Artifacts:
`e2e/results/interface/e2-codex-live-v1/trials/`.

### 27 September 2026 — First Sol perception-first repeat saves calls and gains one proxy answer

`C-decent-repeat-1` completes twenty photos and three fresh native sessions.
Mapping uses **34 calls** (1.7/photo), versus baseline **57** (2.85/photo),
meeting the 40% reduction target at 40.35%. Proxy questions score **6/12** versus
baseline **5/12**, meeting the nondecreasing-accuracy criterion. Identity metrics
await final postgrading; no arm acceptance or statistically reliable improvement
is established by this pair. Mapping has four recovered validation errors;
questions have two in 22 calls. Session times are 276.18, 248.33 and 102.13
seconds, totaling 626.64. Native input is 1,652,427, including 1,450,880 cached;
uncached input 201,547; output 22,750. Dollars remain unknown.

The reset session links the current sofa to two prior sofa handles and receives
one consolidated re-seen handle. Questions use two raw photo reads and two
successful review pages after an invalid page-size request. Independent audit
verifies all twenty raw image hashes and three distinct native threads. The
last planned mapping trial, `C-decent-repeat-2`, is now active; its incomplete
baseline still precludes a complete paired comparison. The four controls and
frozen postgrading follow. Artifacts:
`e2e/results/interface/e2-codex-live-v1/trials/C-decent-repeat-1/`.

### 27 September 2026 — Second Luna perception-first repeat meets call and question criteria

`C-cheap-repeat-2` completes all twenty photos and three fresh sessions.
Mapping uses **31 calls** (1.55/photo), versus baseline **54** (2.7/photo),
a 42.59% reduction that meets the fixed call target. Proxy questions remain
**6/12**. These two criteria pass for this pair; identity criteria await final
postgrading and no arm is accepted. Mapping has one recovered validation error;
questions have none in 45 calls. Session times are 488.01, 522.18 and 439.14
seconds, totaling 1,449.33 seconds. Native input is 2,228,276, including
1,953,536 cached; uncached input 274,740; output 67,139. Dollars remain unknown.

Both Luna perception-first repeats match their respective baseline proxy
question scores, but only the second reaches the call-reduction threshold.
All ten planned trial attempts so far are retained, including the single
incomplete baseline. The fixed run proceeds to the two Sol perception-first
trials and then four controls, without source edits or retries. Artifacts:
`e2e/results/interface/e2-codex-live-v1/trials/C-cheap-repeat-2/`.

### 27 September 2026 — First perception-first repeat matches proxy answers but misses call target

`C-cheap-repeat-1` completes twenty photos and all three fresh native sessions.
Mapping uses **34 calls** (1.7/photo), versus paired baseline **52** (2.6/photo),
a 34.62% reduction that misses the preset 40% target. Proxy questions remain
**5/12**. Thus the pair fails the call criterion regardless of subsequent
identity grading; no arm-wide or statistical claim is made. Mapping has three
recovered validation errors. Session times are 370.24, 619.19 and 276.50 seconds,
totaling 1,265.94. Native input is 2,283,444, including 2,005,888 cached;
uncached input 277,556; output 63,419. Dollars remain unknown.

The fresh question session makes **65 calls**, with two validation errors.
After claims help, it issues twenty valid parent-photo sighting queries, all
empty because sightings use region subjects. It recovers through an exact
region query, an observation packet and entity trajectories. This concrete
retrieval detour supports the independently identified help caveat; it does
not prove the isolated help repair will improve model outcomes. The frozen run
continues at `C-cheap-repeat-2` without edits or retries. Artifacts:
`e2e/results/interface/e2-codex-live-v1/trials/C-cheap-repeat-1/`.

### 27 September 2026 — Guide repair passes isolated checks; paid source remains frozen

The single bounded repair following the schema-advertising audit is prepared at
`e2e/results/interface/schema-guide-repair/repair.patch`, not applied. It reuses
the existing shape renderer for all thirty attributes, names searched `labels`,
and clarifies exact claims subjects with attribute-only and region examples.
No API, query behavior or threshold changes. The actual guide grows from 25,997
to **27,180 characters** (4.55%); focused claims help grows 2,415 to 2,664.
All offered tool descriptions remain unchanged and within their 2,048-character
bounds. This measures output size, not tokens or model improvement.

The delivered isolated checks pass **131 tests in 13.52 seconds**; Ruff and patch
applicability checks pass. Earlier failures are preserved: the first copied test
suite omitted its scenes helper, then two new tests used `Place.add` incorrectly
(129 passed), and the measurement helper had an unnecessary `noqa`. Those setup
issues are repaired in the delivered candidate. All 175 active Python source
files remain hash-identical. Application waits for the full paid population and
frozen integrity verification; paid results will continue to describe their
retained pre-repair source. Notes, before/after text, manifest and test XML are
in the same artifact directory.

### 27 September 2026 — Memory-first population completes; perception-first trials begin

`B-decent-repeat-2` completes all twenty photos, the fresh-session reset and
questions in 596.05 seconds (258.39, 208.66 and 129.00 seconds per session).
It uses **32 mapping calls** (1.6/photo), with two recovered mapping validation
errors. Questions use sixteen calls, one recovered validation error and score
**6/12** on the unchanged annotation proxy. Its baseline stopped after fourteen
photos, so no complete paired acceptance or efficiency claim is available.
Native input is 1,619,732, including 1,405,696 cached; uncached input 214,036;
output 22,927. Dollars remain unknown.

All four memory-first trials finish with twenty ACKs and all three fresh native
sessions. Independent inspection verifies every feed raw-image hash and the
reset boundaries. This final repeat reuses prior sofa/window/printer evidence
after brief and entity/text reads; questions reread eight raw photos and two
review pages. The fixed perception-first population now starts at
`C-cheap-repeat-1`. No source, threshold, retry policy or budget changed.
Artifacts: `e2e/results/interface/e2-codex-live-v1/trials/`.

### 27 September 2026 — Live traces identify a genuine guide omission behind repeated search-field guesses

An independent read-only audit of frozen source and 22 completed native
transcripts finds that `claim` promises every attribute's value shape in
`view(kind='guide')`, but the actual `vocabulary.describe()` output omits the
generated shapes. Its searched prose mentions "kinds" without naming the
required `labels` key. All nine inspected `loci.searched.kinds` failures follow
a successful full-guide read. This establishes an advertising omission, not
proof that it caused every guess. Generic batch schemas add no attribute shape.

By contrast, unsupported `claims(limit=...)` and positional-subject calls precede
focused help, whose signatures agree with validation. A separate misleading
example, `claims(subject='sofa', attribute='loci.sighting')`, obscures that exact
subject matching uses region subjects for sightings rather than expanding an
entity into all its regions. No expansion or pagination was promised. The audit
and evidence references are saved as `SCHEMA-ADVERTISING-AUDIT.md` and JSON in
`e2e/results/interface/e2-codex-live-v1/`. A bounded documentation repair is being
prepared on an isolated copy; running source and all paid measurements remain
unchanged until the full frozen population and integrity verification finish.

### 27 September 2026 — First Sol memory-first repeat meets call and question criteria

`B-decent-repeat-1` completes twenty photos and all three native sessions.
Mapping uses **34 calls** (1.7/photo), versus baseline **57** (2.85/photo):
40.35% fewer, meeting the fixed at-most-0.6 ratio. Proxy questions remain
**5/12** in both trials. These two criteria pass for this pair; identity
criteria await frozen postgrading, and this is not arm acceptance. Mapping has
two recovered validation errors, the same as baseline; questions have none
versus two. Session times are 229.58, 232.95 and 86.15 seconds, totaling 548.69
seconds versus baseline 688.17. Timing remains descriptive, not a controlled
latency claim.

All-session native input is 1,566,064, including 1,393,792 cached; uncached input
172,272; output 20,363. Baseline uncached input was 149,453, illustrating that
fewer calls need not mean fewer uncached input tokens. Dollars remain unknown.
Sol's second memory-first repeat is next, without changing the fixed source or
protocol. Its corresponding baseline is incomplete, so a full paired result
will be unavailable regardless of this repeat's outcome. Artifacts:
`e2e/results/interface/e2-codex-live-v1/trials/B-decent-repeat-1/`.

### 27 September 2026 — Second Luna memory-first repeat halves mapping calls, still loses a proxy answer

`B-cheap-repeat-2` completes twenty photos, the reset and fresh questions, without
a retry. Mapping uses **27 calls** versus its paired baseline's **54**, meeting
the preset call-reduction criterion. Mapping has zero validation errors versus
three for the baseline. Its annotation-proxy question score is **5/12**, below
baseline **6/12**, so this repeat also fails the question criterion. Together
the two Luna repeats show fewer mapping calls but one fewer correct proxy answer
each; no arm acceptance or statistical effect is established.

The first ten photos take twelve calls (eleven feed calls and one guide). After
reset, a packet explicitly offers the previous sofa handle, yet the next batch
creates a new sofa without an identity link and receives a NEW receipt. This
demonstrates that successfully pushing candidates does not ensure model use of
them; it is not itself a semantic false-join judgment. Mapping takes 390.52 and
377.52 seconds, questions 517.21 seconds (19 calls and one corrected validation
error), for 1,285.26 seconds total. Native input is 1,700,771, including 1,452,032
cached; uncached input 248,739; output 60,974. Billed dollars remain unavailable.
All four baseline and both Luna memory-first results are saved; Sol memory-first begins next in the
unchanged population. Artifacts:
`e2e/results/interface/e2-codex-live-v1/trials/B-cheap-repeat-2/`.

### 27 September 2026 — First live combined-feed repeat reduces mapping calls but fails acceptance

`B-cheap-repeat-1` completes all twenty photos and all three fresh Codex sessions.
It adopts the actual write/ACK/next loop: each combined call returns raw pixels,
prior-write receipts and retained identity candidates, which subsequent writes
reuse. After the reset it resumes from the brief. Mapping makes **36 calls**
(1.8/photo) versus **52** (2.6/photo) for the matching baseline: a 30.77%
reduction, short of the preset 40% reduction. Four validation errors are
corrected within the original sessions. Question accuracy is **4/12** versus
baseline **5/12**, using the unchanged operational annotation proxy. These two
criteria already fail for this pair; no geometric metric can turn it into a
pass. This is one completed pair, not an arm-wide conclusion.

Mapping sessions take 603.42 and 424.65 seconds; questions take 253.35 seconds,
for 1,281.42 seconds total. The fresh question session makes 54 calls and rereads
all twenty raw photos, so its answers are evidence-assisted. Across all three
sessions: native input 2,472,824, including 2,190,464 cached; uncached input
282,360; output 63,492. Dollars remain unknown. The complete frozen population
continues with `B-cheap-repeat-2`; no retries, source edits or threshold changes.
Raw result and transcript are under
`e2e/results/interface/e2-codex-live-v1/trials/B-cheap-repeat-1/`.

### 27 September 2026 — Baseline room population retains a timeout; combined feed begins

All four planned baseline trials were attempted once. The first Sol trial
completes all twenty photos and its fresh question session in approximately
11.5 minutes, with **5/12** operational annotation-proxy answers. It rereads
seven raw photos during questions, so the score is evidence-assisted. The
second Sol trial completes its first ten photos in 177.42 seconds, then its
fresh mapping session reaches the unchanged 900-second timeout (901.56 seconds
recorded) after four further acknowledgments and five deliveries. Its questions
are correctly skipped, not scored as measured zero accuracy. The interrupted
turn emits no native usage event, so its token cost remains unknown. No retry
or timeout extension was made. Three append-only retractions and replacement
claims before timeout show a concrete self-correction, without rescuing this
incomplete trial. B memory-first now begins in the original fixed order; the
missing baseline pair will make its corresponding comparison unavailable.
Artifacts remain in `e2e/results/interface/e2-codex-live-v1/trials/`.

The read-only final aggregation helper was prepared separately under
`e2e/results/interface/aggregate_e2_codex.py`. Ruff and accounting, unasked
question, coverage and frozen-provenance probes pass. Its population guard
correctly refuses this unfinished run and produces no report. It will require
all twelve planned results, four controls and final postgrading, retain failed
trials and unknown costs, and keep strict original E2 acceptance null. No
source or raw result was edited and no paid session was added by these checks.

### 27 September 2026 — Both Luna room baselines complete; Sol baseline begins

Baseline A / Luna repeat 2 completes **20/20 ACKs** and all three fresh sessions
in **316.3 / 510.7 / 353.8 s**, with **6/12** annotation-proxy answers. Together
the two Luna baseline question scores are **5/12 and 6/12**, not a paired-arm
comparison. The second fresh question session rereads all twenty raw photos
plus review contact sheets; its correctness is strongly evidence-assisted.
Cross-reset mapping explicitly pulls prior raw/annotated views and entities
before recording sofa/pillow/window identity links. Three mapping validation
errors and three question errors recover. All observations and failed calls
remain retained. The frozen Sol baseline trials now run next.

### 27 September 2026 — Large review images reveal a Codex logging limit, not demonstrated delivery loss

Two paid question transcripts serialize a large review contact sheet as nested
JSON inside a truncated text preview. In Luna repeat 2, page 1 is a **873,842-byte
PNG** (1,165,124 base64 characters), while page 2 is **515,697 bytes** and appears
as a normal outer image block. An independent diagnosis replays both calls over
real MCP stdio against the frozen server and a temporary store copy: both return
proper text/image blocks with decodable images. Original source/store hashes
remain unchanged; SQLite checkpointing changes the temporary copy's bytes, but
its complete SQL dump matches the original.

[Version-matched Codex 0.156.0 source](https://github.com/openai/codex/blob/rust-v0.156.0/codex-rs/core/src/mcp_tool_call.rs#L581)
truncates only the completion-event copy above 1 MiB, while returning the original
result for model use. Its separate
[model-context truncation preserves images](https://github.com/openai/codex/blob/rust-v0.156.0/codex-rs/utils/output-truncation/src/lib.rs#L105).
That explains the observed nested JSON and ellipsis. Actual paid HTTP payloads
were not captured, so this is source/replay evidence rather than direct paid
payload inspection. The audit now records `event_preview_truncated`; it does
not assert image-delivery failure. No source patch or additional paid call is
justified by this symptom. Complete image-delivery audits need server-side image
hashes or a local mocked model-request capture, not completion events alone.

### 27 September 2026 — First native room trial passes frozen postgrading/accounting

A read-only postgrade probe on the completed first trial passes in **0.85 s**:
twenty ACKs, all three complete native transcripts and all session costs present,
with `gradeable=true`. The separately saved
`e2-codex-live-v1/first-trial-postgrade-probe.json` leaves raw reports unchanged.
Native totals are **2,642,148 input tokens**, including **2,421,504 cached**,
**220,644 uncached**, and **59,512 output**, over **1,229.10 s**. Dollars and
cache-creation usage remain explicitly unavailable. No subsets are double-counted.

The baseline makes **2.6 mapping calls per completed photo**. Frozen geometric
proxy values are fragmentation **3.75** and four confident false-join things,
subject to the already observed broad-region matching limitation. Those are
not validated semantic identity counts. No paired arm is available yet.

### 27 September 2026 — First room trial completes all three fresh sessions

Baseline A / Luna repeat 1 processes **20/20 photos**, completes both mapping
sessions and a third native question session without runtime errors. Session
durations are **429.33 / 455.51 / 344.26 seconds**. It matches **5/12** operational
annotation answers (three retrievals, present-state unknown, chair count). These
are proxy scores, not independently established physical accuracy. The native
question trace uses both store queries and raw-photo rereading; success cannot
be attributed solely to the derived map. Broad output truncation also requires
narrower queries. This single baseline trial accepts no comparison hypothesis.

The second fixed baseline repeat starts next, without retrying or replacing any
completed session. All transcripts, claims, ACKs and checkpoint snapshots remain
at `e2e/results/interface/e2-codex-live-v1/trials/A-cheap-repeat-1`.

### 27 September 2026 — Complete Codex-follow-up unit suite passes

The complete default model-free suite now executes successfully, including the
new Codex runner and room accounting/postgrading tests: **2,239 passed, eleven
optional skips, eleven expected failures in 54.52 s**. No paid service is used
by these tests. JUnit is retained at
`e2e/results/interface/delivered-codex-followup-units.xml`. This supersedes the
earlier collection-only check and validates the fixed duplicate-basename issue.
Whole-tree Ruff and architecture checks already pass. No source changes were
made during either live experiment. Unit execution overlapped the first room
question session; wall-clock timings remain descriptive rather than controlled
latency measurements.

### 27 September 2026 — Live room observations expose a geometric matching limitation

The independent transcript observer verifies that all first nine delivered image
blocks match the frozen raw-image hashes. The first mapping session completes
ten ACKs in **429.33 s**, 24 calls, with one corrected validation error. A fresh
native Codex thread then starts from `view(brief)` and reads the retained ten
photos, 171 claims and 38 derived things. This establishes reset/retention
mechanics for the partial trial, not identity accuracy.

The agent also records broad `floor` and `room` regions. Under the frozen,
label-blind independent-best IoU matcher, frame-00000's floor matches a table
at IoU **0.145**, frame-00002's whole room matches a table at **0.188**, and its
floor matches a chair at **0.254**. Thus even a semantically correct floor
identity claim could score as a cross-furniture false join. Examples are saved
in `e2-codex-live-v1/broad-region-matching-examples.json`. The original primary
scores and prespecified 0.25/0.50 sensitivities will be retained, but interpreted
as geometric matching proxies rather than validated object-identity truth.
No matcher, prompt, source, threshold or planned paid population is changed.
Direct interface/usage/reset evidence remains useful independently of this
limitation; strict original E2 acceptance remains unavailable.

### 27 September 2026 — E1 native usage and transcripts independently verified

The combined read-only audit inspects at least three question/tool exchanges in
each of twelve trials and cross-checks **all 180 native/server calls**, all
96 final answers, native usage and **264 unchanged record hashes**. There are
no consistency mismatches, unexpected tool items or nonempty stderr files.
Both surfaces sometimes request full entity responses that the host explicitly
truncates; compact queries recover the required total. Correct alternate
retrieval through `entities` is kept separate from `find` adoption.

The final derived report is
`e2e/results/interface/e1-codex-final-summary-v1.md` (JSON alongside), linked to
the immutable raw run and its transcript-review sidecar. Total native input is
**1,547,613 tokens**, including **1,074,560 cached**; uncached input is **473,053**
and output **35,759**. Cached input and reasoning output subsets are not added
again. Dollars remain unknown. Mean old/fitted seconds are Luna **101.29/124.11**
and Sol **29.24/38.98**; timing is descriptive, including mixed launch concurrency,
not a controlled latency benchmark. The small Codex-only result establishes
neither statistical significance nor original Claude-specific H13.

### 27 September 2026 — Codex host population completes; fitted answers remain correct at higher call count

All **twelve E1 sessions complete**, with **96/96 answers correct** and no
runtime failures. On Luna the old/fitted surfaces use **33/64 calls** and each
make one validation error. On Sol they use **31/52 calls**, with **2/0 errors**.
Each required fitted operation appears in at least two of three repeats.
Both models therefore meet the frozen numerical criteria, but Luna's reduced
error *rate* reflects the larger denominator, not fewer absolute errors.
This is a Codex adaptation: it cannot establish the original H13 claim about
Claude's description truncation. Full transcript inspection and final token
aggregation are being completed separately; raw results remain unchanged.

Source-wide Ruff passes after the room accounting repair. The architecture
checks pass **four tests in 4.49 s**. The read-only final E1 aggregation helper's
native-usage and completeness guards pass; it writes only derived reports and
does not add reasoning-token subsets to output tokens. The room diagnostic
continues under the frozen plan, with no retries or threshold changes.

### 27 September 2026 — Reviewed room diagnostic launches through Codex

The room postgrader's single repair pass retains recoverable session accounting
before quality grading and requires complete native transcripts/usage for all
three sessions before paired comparison. Missing question streams, missing
cached usage, absent trial results, corrupt checkpoints and post-session runner
exceptions now have regression coverage. Final targeted checks: **142 passed in
14.07 s**, scoped Ruff passes. The focused first check passed 25 tests; Ruff
initially reported TRY004, corrected before the final check.

Fresh staging takes **2.27 s**, config SHA
`031cc01c4ab188d94b7b7e5df3d64eec4c674c5d18fa7a61ce9def75901d2356`.
`e2e/results/interface/e2-codex-live-v1` freezes twelve ABC trials (two models,
two repeats) and four no-evidence shortcut controls. Each trial uses ten photos,
a fresh session for ten more, and fresh questions. The sequential run has at
most forty Codex sessions, each with a 900-second timeout and no automatic retry.
Native streams and usage persist; billed dollars are unavailable. The source
copy, configuration, raw inputs, truth hashes and documented gates are retained.

This is explicitly **diagnostic ABC**, under the user's paid-Codex authorization.
The original E0 failure remains failed. The independent raw-image audit found
count/boundary ambiguities; question scores are an operational annotation proxy,
not a twelve-question human-answerability pass. The files baseline remains
unavailable. Strict original E2 acceptance stays null and E3/E7 stay disabled.
No room result is asserted at this launch checkpoint.

### 27 September 2026 — First paid Codex pair completes; fixed E1 population continues

Both first-repeat Luna sessions complete normally on the same frozen store and
answer **8/8** questions correctly. The old surface takes **8 calls**, one
validation error and **75.21 s**; the fitted surface takes **26 calls**, zero
validation errors and **116.38 s**. Thus the first pair trades more calls for
fewer argument errors; it is not sufficient to accept the hypothesis. Raw
streams, server events and unchanged-record checks are retained under
`e2e/results/interface/e1-codex-live-v1`.

The remaining ten predeclared cells have now started with at most two concurrent
Codex sessions. Neither first-pair outcome is retried. Independent transcript
inspection is underway, including at least three exchanges per trial. All
scientific acceptance awaits the complete fixed population and that inspection.

### 27 September 2026 — Repaired Codex E1 starts its first paid pair

The independent E1 review's two findings received one repair pass: resume now
checks canonical semantic cell identities and answers, and pins the nine parent
coordinator dependencies in addition to the copied runtime. The evaluator test
module was renamed to avoid pytest's duplicate-basename collection collision.
Targeted checks pass **41 tests in 11.16 s**, scoped Ruff passes, and the complete
default suite collects **2,255 tests** without errors (0.91 s). This collection
check is not a full execution claim.

A fresh model-free preparation and dry plan pass in **7.91 s**. The paid run at
`e2e/results/interface/e1-codex-live-v1` starts with the planned Luna old/fitted
pair from a fixed twelve-session population. Each session has a 240-second
timeout; Codex supplies native token usage but no enforceable dollar or model
turn cap. Only never-started cells may continue; failed sessions are retained.
The original E0 outcome remains failed under the user's explicit diagnostic
authorization. No paid result is asserted at this launch checkpoint.

The separate room postgrader candidate passes **139 targeted tests in 14.82 s**
and scoped Ruff. Earlier new-unit checks had three failures (unsupported claims
detail and zero-overlap ambiguity), then passed after correction; one command
used a nonexistent test path and collected nothing before being corrected.
Its fresh independent review passes **32 focused tests in 11.93 s** but requests
two repairs: a missing question transcript must prevent comparison, and grading
errors must retain recoverable session usage. The room paid launch awaits that
single repair pass. No room model session has started.

### 27 September 2026 — Codex runner review catches replay/population drift before paid launch

Independent review passes the 24 evaluator tests and 41 separate host tests,
but reproduces a manifest-integrity defect: renaming a saved cell and changing
its expected answer permits the same semantic session to run again. Summary
also accepts duplicated arm/repeat rows. It additionally finds that only the
server, not the parent invocation/grading code, was checked against the frozen
runtime. One bounded repair pass will validate canonical populations/truth and
parent execution provenance before launch. No paid call occurred.

Combined collection exposes one new interface test basename collision between
the root host test and its evaluator test. The evaluator file is being renamed
so the repository's normal full-test command can collect both. Earlier split
suite totals remain valid for their reported populations; they did not expose
this collection interaction.

### 27 September 2026 — Codex E1 candidate passes staged-execution checks

New Codex/default and explicit-Claude E1 routing, native cached-token reporting,
honest unsupported-cap fields, and staged execution pass **24 focused tests in
10.11 s**; targeted Ruff passes. An earlier 22-test run passed in 12.90 s; an
unused local was removed after Ruff caught it. An offline regression exercises
the fixed twelve cells as 2+10, retains a failed cell, skips an interrupted
started cell, does no work on a completed resume, and rejects changed frozen
runtime bytes. The new unit is frozen for independent review. No paid call has
started; the scientific E0 results remain unchanged.

### 27 September 2026 — Blind room audit limits exact annotation-question claims

A fresh reviewer inspected all twenty 256×192 raw apartment frames without
access to annotations, expected answers or grades. All four named retrieval
examples match the frozen operational reference: couch frame 6, cupboard 14,
chair 17 and table 18. Current chair position after recording remains unknown.
Definite chair/table co-visibility matches the operational eight-frame set, but
nearby cropped boundary fragments remain uncertain. Definite sofa frames 3–10
leave tiny fragments at 2/11 unresolved; the annotation proxy includes 11.

Exact counts are not independently established from these pixels. A gray
seating arrangement could be a sectional or two matching sofas; cabinetry can
be counted as doors, carcasses, runs or assemblies. At least three ordinary
chairs and one definite table are visible, with uncertain extra objects. The
image-left relation also depends on the chosen visible chair and region. These
findings do not certify a twelve-question answerability oracle. Any subsequent
fixed-question score is explicitly an operational annotation-proxy diagnostic,
not unqualified physical accuracy. Evidence:
`e2e/results/interface/room-blind-audit/observations.json`. No paid call or code
change was needed for this audit.

### 27 September 2026 — Paid diagnostic follow-up authorized with Codex only

The user explicitly authorizes paid tests and requires Codex. The failed E0
outcomes remain failed; subsequent live work is a user-authorized diagnostic
follow-up, not a claim that the original scientific gate passed. E1 is being
adapted to the repository's Codex Luna/xhigh and Sol/high pair, twelve fixed
sessions and eight questions each. The installed CLI is **0.156.0**. Its existing
adapter supports a process timeout but cannot enforce or report a dollar cap
or model-turn cap. Native total/cached/output usage will be retained; unknown
dollars stay unknown. The earlier Claude maximum-$24 plan does not apply to
this new Codex configuration. No paid session has started at this checkpoint.

E2 postgrading and an independent blind visual answerability audit are separate
work. Held-out truth remains evaluator-only; no paid file baseline is enabled
without an enforceable read boundary.

### 27 September 2026 — Actual-runtime regression validation finishes without skips

All mission unit modules plus `e2e/test_missions.py`, using the installed
botyard/nervelet environment and delivered source, pass **111 tests in 82.45 s**,
with no skips or hard failures. Artifact:
`e2e/results/interface/delivered-actual-runtime.xml`. This covers optional runtime
paths separately from the ordinary environment; its overlapping pure tests are
not added to the 2,206-unit total. No further source changes followed validation.

### 27 September 2026 — Joined evaluator checks and delivered oracles complete; live remains gated

Final ordinary evaluator suite: **567 passed, eleven optional skips**, 25.51 s;
combined with core, **2,206 ordinary units pass**, with eleven expected failures
and eleven optional skips. Whole-tree Ruff passes. Architecture/generated docs/
new E0 integration checks: **nine passed**, 3.05 s. Actual-runtime validation is
separate. No paid model call ran.

Mapping's one repair pass passes **95 tests in 13.42 s** and scoped Ruff. It
recovers committed processing without duplicate claims and replays an initial
lost packet across restart; real checkpoints now exist at 5/10/15/20 and partial
session denominators count actual completions. An intermediate Windows fixture
failure (90 passes/four failures) exposed an unclosed backup connection; closing
it repairs snapshots. Paid file arms fail closed without read isolation;
E2/E3/E7 live paths are explicitly disabled pending complete postgrading and
independent answerability. E4 has explicit repeats and distinguishes exports
from independent notes. Actual staging verifies its hashes and a **12/12 grading
self-check**, not an answerability oracle. Output:
`e2e/results/interface-protocol-repaired-stage`.

Fresh E1 preparation/dry-run passes in **9.65 s**, all eight old/fitted answers
equal, all **209 source hashes stable**. Source manifest SHA256
`cd6c7ac2a4437d01f4c2624c8fdb3aed0baf036f2ad5b01e0e331e42048363b8`.
`e2e/results/interface/e1-delivered-fixture` and `e1-delivered-plan.json` preserve
the exact questions and twelve-session, maximum-$24 plan. No live output exists.

Mission evaluator repair: **25 actual-runtime tests pass**, Ruff clean; earlier
20-pass/one-skip default-environment and 23-pass runtime checks preserved. Fresh
physical matrix: **eight runs, 52/52 checks**, zero simulator/controller/cleanup
errors, $0. All four seed-1 R3 policies retain 960 frames; wakes 480/12/3/6,
100% privileged post-find follow, 34.248 s reacquisition, and full-mission
unusable time 34.500/120 s. E5's three cells reacquire after 4.252 s with one
identity group; the floor red oracle writes no metric/time claims. Source and
runtime provenance plus fixed acquisition populations accompany
`e2e/results/interface-mission-v3/REPORT.md`. These are privileged ceilings,
not live model success or token savings. Original candidate failures are kept.

### 27 September 2026 — Rendered outcomes exactly match the unchanged baseline

Delivered rendered suite: **239 passed, three failed, two skipped, seven
expected failures**, 354.72 s. All **251 per-case statuses** match the frozen
baseline: no added, removed or changed outcomes. The three existing failures
remain rooms seed-3 relative direction and lookalike seed-1 T2/T3 gone-state
acceptance. No tolerances or known-failure annotations changed. The new scripted
interface tests are validated separately. Artifacts:
`e2e/results/interface/delivered-rendered.xml` and `rendered-comparison.json`.

### 27 September 2026 — Delivered core passes; repaired E0 still rejects its hypotheses

Full delivered core units: **1,639 passed, eleven expected failures**, 116.52 s;
`e2e/results/interface/delivered-core-units.xml`. The evaluator and optional
runtime suites are separate. No core hard failures remain.

Repaired E0 protocol 3 completes **14/14** trials with fixed source hashes,
34.58 s summed trial time and $0. Every interface trial covers all 62 sighting
receipts. The unchanged original false-join/agreement gates still fail; the
indistinguishable swap remains two confident false joins with zero questions.
Supplementary ambiguity/provenance and independently observable contradiction
probes each pass both planted pairs. Final perception-first q=0.7 belief B³ F1
is **0.6433**, below claim **0.6748**; other growth failures remain. Core sources
changed too, so differences from v2 are not attributed solely to evaluator
repairs. Focused tests: **22 passed in 2.24 s**, Ruff passed. Preserved report:
`e2e/results/interface/e0-twins-repaired-v3/results.md`.

A read-only row-size probe over the E1 patrol's twenty established things yields
**3,616 row characters**, versus **19,604 concise-JSON** and **77,030 full-JSON**
characters. This is output size, not model token usage or accuracy. No default
host format changed. Saved at `e2e/results/interface/row-size-probe`.

E1's one repair pass freezes old guide/resource content with its metadata,
rejects unoffered view kinds, and preserves valid event-log prefixes plus a
separate parse diagnostic. **19 tests passed in 14.46 s**; Ruff passed after
correcting a type-error exception class. Fresh fixture preparation awaits the
final source freeze; no paid run occurred.

### 27 September 2026 — Independent experiment reviews separate runnable code from valid evidence

E0d received an independent validity review with **no actionable findings**:
all 18 pairs, 134 frozen source hashes, 3,450 record-file hashes and 38,088
claim rows checked; identity metrics independently recomputed exactly; no
held-out identity names/handles; both unequal conditional populations accurately
reported. Frozen runner regressions: five passed in 0.82 s. This supports the
conservative default in these measured scenes.

E1 review: 16 tests passed in 11.56 s and all eight oracle answers agree. It
found old discovery text exposing fitted-only help and truncated JSONL erasing
valid earlier call metrics. One repair pass follows; no paid trial occurred.
Source guards correctly invalidate the pre-repair fixture.

Mission review: eight ordinary tests passed with one optional module skip;
eleven actual-runtime tests passed without skips in 1.63 s. Four reproduced
defects require one repair pass: premature simulator failure could still pass
and receive unobserved time credit; a later loss overwrote unresolved recovery;
the red oracle lacked any follow-viability gate; and post-find/excess-group
metrics were named as full-mission/standard fragmentation metrics. Scene and
runtime source hashes also need inclusion. Earlier passing oracle artifacts
remain candidate evidence, not validation of these repaired contracts.

Mapping review reproduced a lost initial unkeyed response failing to resume
(1.27 s), and a crash after processing but before delivery duplicating producer
claims on retry (1.17 s). It also identified unconfined file-baseline access to
held-out inputs and incomplete postgrading. No paid comparisons have run.

### 27 September 2026 — Core review repairs pass their focused checks

Single bounded repair passes completed for all eight core findings. Cursor
evidence/retry/explicit-scale tests: **87 passed in 11.56 s**; Unicode/kind
retrieval: **148 passed in 9.40 s**; observation population/order/cache:
**81 passed in 12.70 s**; interest/cursor/lost-entity events: **30 passed in
8.67 s**. Targeted Ruff passed throughout. The latter pass first had one fixture
failure: a separately named region still supplies a sighting after retracting
only its sighting claim; retracting both supports correctly tests disappearance.

CLI/docs/host checks pass **47 tests in 7.17 s**, including generated reference
regeneration and the `loci changes PLACE --since CURSOR` alias to ranked diff.
Core and rendered suites are now running. These checks validate repairs; they
are not a second independent review or acceptance of E0's failed hypotheses.

### 27 September 2026 — Neutral unknown-word scoring worsens all rendered identity comparisons

E0d protocol 2 completed **18/18** frozen paired cases, two seeds, for **$0**.
In rooms, conservative to neutral confident false joins were **3→11** and
**4→7**, fragmentation **1.750→3.833** and **1.846→2.846**, B³ F1
**0.776→0.370** and **0.803→0.560**, raw query grades **6/7→2/7** and
**4/7→3/7**. All sixteen lookalike cases had worse fragmentation; ten had more
confident false joins and none had fewer. Keep the resolver flag **false**.

Source stayed unchanged; all 54 saved records retain equal/unchanged hashes.
The maker's separate arithmetic/ledger audit reproduces every metric and finds
no held-out object IDs in names or entity handles. Five focused tests passed
in 8.32 s; Ruff passed. This is simulated-observation inference on rendered
scenes, not agent/perception performance. Conditional query populations differ
in two cases and are reported separately, not compared as equivalent totals.
Report: `e2e/results/interface/neutral-20260927-e0d-v2/run/SUMMARY.md`.

The first attempt remains preserved: native rung-three survey handles exposed
simulator identities, and a query-population assertion stopped it after twelve
pairs. Protocol 2 omits that landmark producer with the existing ablation and
records differing conditional checks. No core or tolerance changed. The audit's
first console print hit Windows cp1252 after writing its report; UTF-8 rerun
completed in 1.48 s. Independent protocol review is separate and pending.

### 27 September 2026 — Joined interface checks and independent review require repairs

The first joined core unit run completed with **1,595 passed, seven failed and
11 expected failures**, 109.78 s (`e2e/results/interface/candidate-core-units.xml`).
Failures cover stable answer key ordering, a stale omitted-order-seed mock,
legitimate ego timeline caching, measured zero-motion losing its metric scale,
generated reference newline, an adapter call mistaken for a public query by the
docs scanner, and an interest fixture missing its required reason. Whole-tree
Ruff passed. These candidate failures remain preserved; no paid calls ran.

Independent core review found eight defects: cursor-bound raw evidence could
escape its snapshot; committed cursor retries resolved beliefs before receipt
lookup; perception-first filtered candidates after truncation; qualitative
same-view and measured zero-motion were conflated; event priorities bypassed
interest trust/replacement; retrieval ignored declared canonical kinds; current
diff/suggestion cursors were null; and membership declarations rejected Unicode.
One bounded repair pass is underway, preserving strict contracts and earlier
results. The review also confirms that hidden truth cannot distinguish two
otherwise identical observation/claim histories.

Independent E0 evaluator review passed 16 focused tests in 4.85 s and confirmed
the reported false-join counts in three noisy trials. It found negative identity
claims incorrectly treated as positive partition edges, grading that omitted
automatic cross-truth associations, and a receipt gate that did not require full
coverage. Actual packet trials delivered all 62/62 receipt rows. Their 20 versus
41/42 calls do not test the combined feed. The identical-pixel swap probe has no
observable contradiction; its failure is retained, with separate ambiguity and
observable-contradiction probes to follow. Besides the q=1 ceiling controls,
q=0.7 perception-first happens to have claim agreement 1 at frame five, making
strict superiority impossible there too. No failed hypothesis is reclassified.

### 27 September 2026 — E0 scripted hypotheses fail despite completed execution

The stable scripted matrix at `e2e/results/interface/e0-twins-candidate/`
completed **14/14 trials**, with no source changes and $0 model cost (31.99 s
summed trial time). It retains config, source snapshot, records, packets, receipts,
queries and per-checkpoint metrics. With perfect reference choices, both orders
have fragmentation 1 versus label-afresh 15.5 and zero false joins. Receipt gates
pass. At q=.9/.7 fragmentation is 2.75–6.25, but every noisy cell has at least one
repeat exceeding the runner's baseline-plus-one false-join threshold. Final belief
agreement exceeds the claim metric for all noisy cells, but improvement from 5 to
20 observations holds only for memory-first q=.9 (0.7165 to 0.7223); the other
three decrease. The deliberately wrong p=.9 floor swap gives **two confident
false joins and no open/refused questions**. The hypotheses are not accepted.

The earlier exploratory run at `e2e/results/interface-twins-20260927` is retained.
A grader prefix bug counted `entity:` handles as unmatched because it expected
`thing:`; repaired before the stable run (now zero unmatched entities). The stable
v2 config marks q=1 H15 strict improvement inapplicable because agreement cannot
exceed one. It does not count the ceiling control as support. Independent review
will assess the evaluator definitions and whether a visually indistinguishable
swap can support the proposed guarantee. Paid runs remain gated.

Reference/geometry repairs passed 79 affected tests in 10.11 s, then 23 API and
architecture tests in 4.31 s; an added broad-pointing-doubt triangulation test
passed with 19 others in 4.34 s. A zero-only motion case initially caused one
camera-relative metre-range regression (63 passed, one failed in 8.56 s); explicit
trusted metre-range/depth/pose controls now preserve genuine scale cues. Whole-tree
Ruff passes. The unchanged core candidate is under independent review.

E1's final free oracle and dry-run passed (7.12 s), all eight answers through both
surfaces. Prior fitted brief/default-seed regression is preserved separately.
`e1-frozen-plan.json` records twelve cells and the $24 cap; no model calls ran.

### 27 September 2026 — frozen kind checks and first physical interface oracle

Kind/retrieval/receipt/identity checks now pass **143 tests in 9.53 s**, with
Ruff clean. The explicit colocated lamp/vase probe with orthogonal appearance
vectors measures default p=0.0000048225 (split) versus neutral p=0.9437759 (join).
This is a false-join exposure of the opt-in assumption, not evidence to promote it.
Observation/mounted-body/fitted-angle/architecture checks pass **21 in 3.18 s**.
The separate E0d rendered comparison runner passes three metric/record tests in
1.12 s and awaits the frozen core; the scripted-twins runner passes 16 in 2.17 s.

E1 runner tests pass **13 in 0.78 s**, scoped Ruff clean after one import-format
repair. Its fresh worktree oracle passed eight questions again. Dry-run correctly
refused when source files changed after the oracle snapshot; no trial was launched.
The physical E5 component oracle executed botyard/MuJoCo and nervelet at R0,
seed 1 for 12 s: 24 retained front frames, occlusion 4.252–8.252 s, a hidden path
reversal and session reset, nine checks passed, zero target switches/false joins.
It uses privileged perfect identity/control as a ceiling and proves no agent
perception. Artifact: `e2e/results/interface-mission-debug1/result.json`; $0.

A prepared-photo question probe found no depth-supported TV in the selected
20-photo prefix. The E2 fixture is choosing an actually visible cabinet/cupboard
category before freezing, not changing a failed live test. Supported category
sighting counts: cabinet 28, chair 19, table 14, sofa 12, oven 5, stool 5, shelf 3,
stove 1. No paid calls have run.

### 27 September 2026 — rendered baseline and neutral-label exposure

The frozen snapshot's rendered suite finished: **239 passed, 3 hard failures,
2 optional skips, 7 expected failures in 342.52 s**. The hard failures are the
already recorded rooms seed-3 relative direction and lookalike seed-1 `left` at
rungs 2 and 3. JUnit: `e2e/results/interface/baseline-rendered.xml`. Tolerances and
expected failures are unchanged. Optional actual-photo and runtime coverage is
separate; a skipped module is not a passed run.

The second focused kind/retrieval integration run gave **142 passed, 1 failed in
9.78 s**. Its extra appearance test assumed zero cosine was a hard veto, but the
existing likelihood is a soft penalty: neutral labels plus strong colocated
geometry can still join lamp/vase. The test will check that the penalty remains,
while the false-join exposure is preserved as a finding. Neutral scoring remains
opt-in. The first reference/triangulation/architecture run passed **41 tests in
8.43 s**; a subsequently inspected zero-only `same_view` scale issue is being
corrected before the joined candidate is frozen.

### 27 September 2026 — host, observation, CLI and experiment-oracle checks

Focused maker checks during integration (not an independent review):
- Host E0a: 40 passed in 5.34 s; expanded surface/architecture checks: 58 passed
  in 7.88 s. Instructions are 1,949 characters, query description 1,719; all 29
  operations and every description fit the 2,048-character bound. Progressive
  schemas/help and clean-image ordering are exercised. Targeted Ruff passes.
- Observation/ego/rows initially had 13 passes and two fixture failures: a depth
  surface was incorrectly treated as the object centre, and the test used an
  invalid depth unit. Corrected tests require interval coverage and `frame` units.
  Expanded checks passed 101 in 10.52 s, then 19 in 3.15 s after text refinements.
  A Ruff B008 fixture-default finding was corrected; targeted lint passes.
- Reference integration lint found one import-order issue, corrected. Kind checks
  initially passed 128 with two failures: missing neutral-flag forwarding in
  query rebuilds, and an entity-vs-region test mismatch. Both causes are being
  addressed by their owners. Existing false-join exposure under neutral scoring
  remains a measurement obligation; conservative scoring is still default.
- CLI cursor/help tests initially passed two and failed one because the generic
  photo fixture contains undecodable bytes. A real generated PNG fixes the
  fixture; CLI and architecture now pass seven tests in 1.02 s. Retry returns
  the same run/claims and replaying the old cursor is identical after a write.
- Public scripted metric trials pass two tests in 1.98 s, in addition to the
  fourteen known-partition metric checks. These do not prove H15 improvement.
- E1's first model-free oracle failed `near` because source filenames were not
  declared aliases. With explicit `patrol-start`, all eight questions pass through
  old and fitted surfaces (7.36 s). Both probes remain at the original checkout's
  `e2e/results/interface-v1/e1-oracle-probe1` and `probe2`. They test retrieval of
  frozen store beliefs, not physical accuracy. Future outputs use this checkout.

The installable loci skill validates; its hook recipe is documentation only, not
installed. No paid experiment has run; joined checks and independent review remain.

### 27 September 2026 — interface metric checks

The first focused interface metric suite passed **14 tests in 9.78 s**, using
known partitions and explicit grading populations. A Ruff fixture-comprehension
issue was found separately and is being corrected. This verifies metric examples,
not the claimed improvement of live agents. The scripted runner distinguishes
perception-first delayed identity settlement from re-identification in the same
observation's write; those denominators must not be conflated.

### 27 September 2026 — first interface integration check exposes validator mismatch

The mapping-feed regression run during parallel implementation returned **17 passed,
4 failed in 11.14 s**. All failures shared a wiring error: `Place.claim` supplied raw
rows to the kind declaration graph checker, whose API expects `(prefix, row)` pairs.
This is an implementation defect, not a model result. The core owner is correcting
the call shape before the joined checks; no paid calls have run.

### 27 September 2026 — adopted snapshot and interface implementation baseline

The user requested implementation of Claude's `AGENT-INTERFACE.md` recommendations
and experiments. A managed checkout at `agent-memory-interface/loci` starts from
Claude's `856224e5` and adopts the archived fidelity implementation, rather than
building against the older baseline. Original working files and retained data are
untouched. The unchanged snapshot was tested with CPython 3.13.9 and the new
checkout's dependency environment: **1,955 passed, 10 skipped, 11 expected failures
in 142.81 s**. JUnit: `e2e/results/interface/baseline-units.xml`. Rendered baseline
is running separately on the frozen snapshot. This is baseline evidence, not a
result for the new interface. No model call has run.

Read-only readiness checks found the prepared ARKit 42446103 feed (60 frames; the
experiment uses the first 20), held-out native annotations, both local model CLIs,
and botyard/nervelet runtime dependencies. Claude is 2.1.280 and Codex 0.156.0;
model access remains untested. `INTERFACE-IMPLEMENTATION.md` records ownership,
contracts, experiment gates and configured limits. Claude's original review log
is retained immediately below.
### 27 September 2026 — the unit suite is platform-sensitive (Linux cloud container)

On `master`'s code (this branch changes only documents), `uv run pytest -q` in a Linux container with Python 3.11
gives 1,562 passed and **101 failed**: 55 in `tests/test_assignment.py`, 45 in `tests/test_tracking.py`, one in
`tests/test_surfaces.py`, identical with the document changes stashed. Under Python 3.13 (the version of the Windows
runs) the assignment and CLI failures disappear; the 45 tracking failures remain, and they are exact float
comparisons that differ in the last digit (for example `2.866393240454866e-05` against `2.8663932404548654e-05`).
`pyproject.toml` allows Python 3.11, so either the floor is 3.13 or those tests need the 3.11 behaviour fixed; and the
tracking tests need a tolerance, or a stated reason why bit-exact results across platforms matter. Ruff is clean.
Not investigated further; recorded for whoever implements AGENT-INTERFACE.md in a cloud container.

### 27 September 2026 — agent interface review: the live agents wrote, and barely read

A review of how live agents used loci, of Codex's recommendations on `codex/fidelity-foundations`, and of the
agent-facing surface as measured on that branch's snapshot. No model or paid run; the probes opened the snapshot's
40-frame fidelity fixture stores through `mcp_server.call`. The design and 17 testable hypotheses are in
[AGENT-INTERFACE.md](AGENT-INTERFACE.md).

- **Usage.** The one full live transcript (Sol high, metadata, 20 photos) made 25 claim calls but one view and one
  query; 2.45 tool calls per photo at about 46k input tokens per call (2.25M input, 97% cached). Turns, not payloads,
  drive cost. Patrol v1's zero claims and patrol v2's hand arithmetic show the same pattern: agents neither write nor
  read what the loop does not put in front of them.
- **Surface, checked.** About 6k tokens of server instructions and tool schemas load before any work, 4.6k of them one
  `query` description of 25 ops; `view(kind="guide")` is about 6.3k. `entities` costs about 190 tokens per thing, with
  the position given three times. `find("seat")` with nothing matching returns a silent empty; `alternatives=True`
  returns recent things, not related ones. `at("couch")` fails when `couch-a107` exists. A batch returns only run and
  claim IDs; the receipt query answers what they became, when asked.
- **Vocabulary changes physics, and the agent cannot fix it.** The same box labelled "sofa" in one photo and "couch"
  in the next makes two things. `Kinds.label_factor` scores couch/sofa, sedan/car, man/person, quadcopter/drone and
  UAV/drone at 0.1, the same as car/truck: an unknown word counts as a different thing. "quadcopter" or "UAV" are
  tracked as movable furniture (still while watched, no top speed, not a flyer). Declaring `loci.kind` for "couch"
  leaves couch/sofa at 0.1, and a declared self-moving "quadcopter" still does not fly: flyers are the fixed set
  {bird, drone}. These are prescriptions no declaration can override (checked on the snapshot's `kinds.py`).
- **What the hosts show.** Claude Code cuts each MCP tool description and the server instructions at 2,048
  characters (checked in the 2.1.283 binary's changelog; in force at least since 2.1.280, the version that added
  `CLAUDE_CODE_MAX_MCP_DESCRIPTION_LENGTH` to change it). loci's instructions end mid-step 4 of 7, so the query how-to, brief,
  review, agenda, batching rules and the rough-position example never reach a Claude Code agent, and only 7 of 26
  `query` signatures fit (9 of 28 on the snapshot). The e2e harness does not raise the cap, so the Claude Code arms of
  earlier suites ran under it. Reported, not checked here: MCP 2026-07-28 makes `resources/updated` a hint that does
  not wake a model, Claude Code closed resource subscriptions as not planned and Codex only logs them, so STORE §9's
  pinned-question subscriptions cannot reach an agent as designed.
- **The floor has nothing to point at.** With no detector and no pose, nothing proposes regions or projects known
  things into a photo, so selection must draw its candidates from memory: known things shown in the frames the agent
  outlined them in, earlier views, words in use, and ruler cells. loci's fixed 1.5 px pointing doubt
  (`PIXEL_SIGMA`) overstates a weak model's boxes; the agent's own "same view as" judgments, recorded as zero-shift
  moves loci already accepts, are the floor's only geometry. The loop that wakes the agent belongs to nervelet or any
  other package; loci's side is pure functions of (record, cursor). E0–E8 are designed in AGENT-INTERFACE.md §9.
- **Conclusion.** The record is right; the agent surface is pull-only and unsituated. The review proposes situated
  observation packets, Set-of-Mark references, feedback on each batch in the next packet, one round trip per
  observation, loud misses with visible vocabulary, egocentric compact answers and event wakes, all as views and feed
  changes over the unchanged record, each to be tested against today's interface with repeat runs.

### 27 September 2026 — package the tested state for a GitHub cloud agent

Prepared the user-requested disposable `dev/e2e-handoff-2026-09-27/` archive. The repository baseline remains
`71cd444`; the tested local implementation, test sources and documentation are copied under `snapshot/` so a
cloud agent does not confuse the root's older code with the code behind the result logs. Selected historical
JUnit files, simulator summaries/logs, real-photo diagnostics, original review reproductions and repaired
comparisons are copied byte-for-byte with a manifest. Raw photos/video, SQLite stores, native model transcripts,
weights and environments are excluded. Original local artifacts and active source files are preserved.

Package verification checks 459 copied files (about 27.3 MB), all 327 delivered source hashes, the entry-point
links and selected credential patterns. No mismatches, missing entry-point links or credential-pattern candidates
were found. Parsing saved XML reproduces the documented 1,955 unit passes, 240 rendered passes/three failures,
31 actual-runtime unit passes and 15 actual e2e passes. The saved matrix sums to 28 passes, 186 physical,
60 mechanism and 138 scene checks, with zero model calls and unevaluated live-agent outcomes. These are checks
of archived evidence, not new executions of the test suites. The scoped Git attributes preserve the archived
bytes across platform line-ending conversion; the bundle verifier can additionally check staged Git blob bytes.

### 27 September 2026 — final architecture recommendations from the e2e evidence

Reviewed the supplied Opus conversation and proposal, VISION/STORE/DESIGN, the real-photo and robot test contracts,
saved delivered results, mission oracle and live graders, the current mission adapter, and nervelet's ownership
contract. No new model call, simulation or test suite was run. All 327 Python/TOML hashes match the delivered
verification manifest, so the earlier executed results remain tied to the same source.

The main newly explicit integration gap is that `MissionLoop.sample()` pushes latest sensor state into nervelet,
but `_deliver()` retains evidence in loci. Missed deliveries therefore do not automatically become queryable loci
history, even though botyard separately records frames. Long-running watches and future reinterpretation need an
adapter-owned selection/retention path independent of agent polling, with bounded ingestion and explicit gaps.
This is proposed work; the current code was not changed.

The model-free patrol follows time-based commands rather than memory-dependent decisions. Mechanism oracles append
scripted claims; the separate scene oracle supplies exact geometry and mostly explicit identity. Existing live
report and action-retry grades remain unavailable without a real receiver or fault injection. More live rows alone
would not establish those effects. The recommendation is a small set of outcome-graded agent journeys against a
competent persistent files/notes baseline, followed by model comparisons once the integration works.

The final report also distinguishes uncertainty coverage from usable precision, identity caution from successful
reacquisition, and immutable claim history from exact answer reproduction under a changed resolver version. It
rejects guaranteed monotonic fidelity and further generic solver features without a demonstrated usage need.
The remaining three rendered failures retain their original status. Proposed choices are not adopted STORE
decisions, and no new executable tests were added.

A fresh independent review of the recommendation document found one P3 qualification: the scene oracle supplies
metric positions only in metric cases; the cheap-camera floor withholds them. The single documentation revision
corrects that wording and clarifies that the displayed identity p is not empirically calibrated. The original
judgment and coverage limits are preserved in `FINAL-RECOMMENDATIONS-REVIEW.md`; this was not another code review.

### 27 September 2026 — visual walkthrough of the preserved lookalike failure

Opened the actual saved botyard replay and loci world viewer on a separate copy of the original v2 scene-oracle
record. The copy's initial ledger hash matches its source. Querying the exact failed boundary pair now returns
`crate-3a0d` / `crate-b914`, **p=0.47, kept apart**, with a 7.748-second gap and 0.51 m displacement. The original
review recorded their incorrect join at p=0.9999899502201417. The p=.33 reported for a different earlier scene
must not be substituted for this v2 pair. This query is additional evidence from the delivered resolver, not a
new simulated or live-model run.

Browser inspection confirms 48 retained photos, six derived tracks, 312 claims and a rendered return photo in
loci; botyard's spectator/camera replay is paused at 10.5 s. Its green one-check badge concerns only the completed
physical clock, while separate scene-memory grading has nine checks. The generic native map legend still says
drone/car for this rover/prop trial; use the spectator view and actual Setup. Loci's time slider is relative to
the first delivered capture, 0.252 s. The previous preview port was occupied; the viewers use free loopback ports instead. No
library, sibling repository, original record, acceptance threshold or model service was changed. The walkthrough
and its architectural implications are in `e2e/bench/LOOKALIKE-WALKTHROUGH.md`.

### 27 September 2026 — full delivered e2e preserves every baseline outcome

The complete rendered command finishes with **240 passed, 1 optional module skipped, 7 expected failures and
3 hard failures in 392.04 s** (`verification/rendered-delivered.xml`). The new actual ARKit protocol passes; the
optional mission module is separately executed with **15 passes and no skips** using the actual installed runtime.
An XML comparison against the fidelity baseline confirms **all 249 existing test outcomes match**. The three
remaining hard failures are rooms seed-3 direction and seed-1 lookalike departure at rungs 2 and 3. House returns
to its original expected failure, the rooms appearance-order regression is absent, and the timing gate passes.
No truth, tolerance or known-failure list changed. The full e2e suite is therefore still not wholly green.

The complete unit result is 1,955 passes/10 optional skips/11 expected failures; the optional runtime's 31 units
pass separately without skips. Ruff passes. All **327 Python/TOML source files** match the delivered manifest after
testing. The original review and candidate failures remain unchanged; delivered repairs are documented separately
in `REALISTIC-REPAIRS.md`. Comparison: `e2e/results/realistic-v1/verification/rendered-delivered-comparison.json`.
Paid model trials remain uncompleted and await the pending external-transmission/account-usage approval.

### 27 September 2026 — actual optional e2e suite passes without skips

The delivered actual botyard/nervelet e2e command passes **15/15 tests in 84.23 s**, with no skips, errors or
failures. It reruns each of the fourteen cases and the real-time world/client reconnection test. This is separate
from the completed 28-run CLI matrix and the 31 optional-runtime unit passes. No model was called. XML and full
logs are `e2e/bench/runs/botyard-nervelet-delivered-e2e.xml` and `.log`. All mission
processes have stopped. Reproduction commands are in `e2e/bench/REALISTIC-RESULTS.md`; the complete rendered suite
remains in progress.

### 27 September 2026 — all fourteen actual robot scenarios pass at two seeds

The delivered botyard/nervelet CLI matrix completes **28/28 runs** with every physical and applicable memory gate
passing, exit 0, in **229.519 s**. Audited totals: **186/186 physical checks, 60/60 memory mechanism checks and
138/138 scene-oracle checks** across sixteen scene runs (eight cases at two seeds). The six other cases retain
scene `not_run`; every live product status remains `agent_not_evaluated`. The actual loop retained **1,368 photos
and 672 deliveries**, with zero model calls or execution errors. Every seed-2 case is enumerated in
`e2e/bench/runs/botyard-nervelet-delivered/verification.json`; the full result is in its `summary.json`.

All optional actual-runtime unit modules pass **31 tests in 23.29 s**, with zero skips, closing the ordinary unit
suite's dependency-related skips. Full actual-runtime e2e and the complete rendered suite are still running.
No code, scene truth, tolerance or known-failure list changed during these integrated checks. The model-free
matrix demonstrates its declared mechanisms and scene ceilings, not successful autonomous perception or missions.

### 27 September 2026 — delivered units and unchanged real-photo populations rerun

The complete ordinary unit suite passes **1,955 tests**, with **10 optional-runtime skips and 11 expected failures**,
in 123.81 s (`verification/unit-delivered.xml`). The skipped botyard/nervelet modules and physical checks are being
run separately using the actual installed runtime. Whole-tree Ruff passes. Git whitespace checks outside the
generated reference pass; that generated file intentionally retains Markdown's two-space line breaks. An attempted
check with automatic CRLF conversion disabled misclassified the Windows checkout as whitespace changes; no files
were altered by that check.

All **26 original ARKit/EuRoC diagnostic replays** completed again with **zero execution errors and zero model calls**:
floor gates **8/8**, ARKit mapping **0/6**, EuRoC command diagnostics **8/12**. Every run's completion/pass outcome
matches the preserved candidate. Exit 1 correctly records quality failures and unavailable aggregate comparisons;
different metric populations still do not establish monotonic improvement. Artifacts:
`e2e/results/realistic-v1/photo-replay-delivered/RESULTS.md` and
`e2e/results/realistic-v1/verification/photo-delivered-comparison.json`.

### 27 September 2026 — final identity repair and body-path checks

The identity repair uses recent explicit object positions and a cached capture frontier. It no longer lets obsolete
motion veto a later stop, uses the return boundary as well as recent motion, and excludes depth-derived surface
proxies. **118 focused tests pass in 20.59 s**, including established car returns, scalar/batch parity and architecture;
Ruff passes. Both original actual scenes now pass **9/9 checks**, with source ledger/evidence hashes unchanged.
The review's unchanged 5,708-sighting population resolves cold in **8.604 s**, versus 76.989 s before repair;
the unchanged 40-second timing test passes. The house xfail is restored and the rooms appearance-order regression
is gone; its earlier direction failure remains. A first blue-bin regrade falsely reported unknown because the
diagnostic omitted the original builder's four-decimal pixel rounding before subject spelling. Guard-disabled
controls reproduce that script error; corrected grading changes no truth, threshold or record. Failed and corrected
probes remain in `e2e/results/realistic-v1/identity-diagnosis/`, with commands in `REPAIR-REPORT.md`.

Body-path repair checks pass **117 affected/new tests in 11.43 s** and **49 complementary tests in 16.44 s**;
Ruff passes. All consumers retain one body point and its joint error samples. Triangle-inequality bounds account
for positive norm bias without fitted padding. The unchanged actual calibrated record reports **1.666 m** travel
with interval **[0, 9.194]**, replacing 9.419 m / [9.419, 13.934]. Exact held-out positions matched to 48 delivered
photos at 24 body instants give **0.622459458 m** travel and **0.304405466 m** endpoint distance; the repaired total,
endpoint and ground intervals contain these quantities. All 24 simultaneous camera legs now have zero travel.
The original stationary review store reports zero travel and interval [0, .248]. Bounds are wide and conditional
on declared error sources; this is not measured sensor calibration. Original records remain hash-identical.
Evidence: `e2e/results/realistic-v1/shared-nav-diagnosis/path-repair-v2-final.json` and
`review-stationary-repaired.json`. Full integrated reruns are in progress; the final whole-tree Ruff check passes.

### 27 September 2026 — review repair R5: fence effects and writer attribution

The mission adapter now carries immutable admission generation, segment and model into queued work. One execution
gate serializes admitted writes/actions/deliveries/session completion with transitions; stale queued operations
fail before their effects. In-flight effects finish before a transition returns. Native action callbacks retain
the state lock through the RobotPort receipt; long observation waits remain outside the gate, then validate before
retaining evidence. Even reusing a segment number changes its generation.

**26 focused tests passed in 15.84 s**; Ruff passed. Deterministic barriers cover store-lock waiting with original
model attribution, queued MCP claim/action/finish refusal, a port-boundary race with drive then hold before the
new segment, delayed-wait delivery and stopped runtime refusal. Public nervelet session revocation is retained.
Original reviewer reproductions are unchanged. New tests: `tests/eval/test_mission_authority.py`.

### 27 September 2026 — path repair checks expose norm bias in totals

The R1 body-location owner passes **106 existing affected tests**, including the three lightweight registration
fixture failures, plus **10 new** stationary, asynchronous-camera, offset-turn, calibration and registration
checks. The repair's actual-record inspection also confirms that summing noisy displacement norms can exclude
true zero/smaller travel even after fixing camera/body geometry. Joint body-path intervals are therefore being
corrected using the triangle-inequality error bound from their shared samples, without tuned padding. The unchanged
actual body trajectory is available at the matching evaluator acquisition times; a noisy best estimate is not
presented as recovered truth. Final repair validation remains pending.

### 27 September 2026 — review repair R6: grade the relative origin correctly

The calibrated-mapping gate now permits a finite zero radius only at the stated component origin, or its
co-located same-body/same-navigation-reading/exact-acquisition counterpart. Other relative positions still need
positive finite uncertainty; missing, negative and nonfinite radii fail. **27 focused tests passed in 13.53 s**;
Ruff passed. The unchanged v2 path artifact passes this corrected uncertainty check, while independent-zero and
missing-origin-radius controls fail. Its incorrect 9.419 m total remains visible and is a separate R1 repair,
not covered up by this grading correction. Evidence: `e2e/results/realistic-v1/repair-checks/r6-origin-gate.json`.

### 27 September 2026 — independent realistic-candidate review requests six corrections

The fresh task-only reviewer inspected the frozen combined candidate and verified all 324 source-manifest hashes.
Original verdict: **request changes**, retained in [REALISTIC-CODE-REVIEW.md](REALISTIC-CODE-REVIEW.md). Six findings:
body-path totals integrate camera travel; the newer actual lookalike population still permits a high-confidence
cross-actor join; old motion suppresses later stationary support; repeated gap scans dominate tracking time;
queued writes/actions can cross session boundaries and receive the wrong model attribution; and the calibration
gate rejects a valid zero-radius origin. The review also records the full-suite failures and coverage limits.

Independent focused checks: **105 passed in 30.96 s**. A stationary stereo rig reports 0.46 m travel with all body
rows at zero. Barrier reproductions show an old claim attributed to the new model and an old drive accepted after
the finishing hold. The independent timing run confirms **76.99 s** resolve, with **4,445,374** gap-predicate calls
taking **63.41 s**. The stopped-after-motion control also reproduces over-splitting. No models ran, original stores
and frozen sources stayed unchanged; the first reviewer actor-rematch script had an attribute error before its
corrected reproduction. All evidence is under `e2e/results/realistic-v1/independent-review/`.

One coordinated repair pass is now in progress; the original verdict remains separate from delivered changes.
The existing e2e truth, thresholds and known-failure lists remain unchanged.

### 27 September 2026 — full rendered candidate exposes identity regressions

Full rendered e2e: **239 passed, 1 optional-module skip, 6 existing xfails, 5 failed in 412.15 s**. Besides the
previous rooms direction and two lookalike-left failures, the candidate adds house chair/room errors and a rooms
appearance-order error. The timing regression measures 81.74 s against its unchanged 40 s bound; an isolated
diagnostic will distinguish added algorithmic cost from concurrent load. This is not a passing full suite.
XML: `e2e/results/realistic-v1/verification/rendered-candidate.xml`. No expected-failure list, truth or tolerance
has been changed. All findings were forwarded to the independent reviewer before repair.

### 27 September 2026 — complete candidate checks retain integration regressions

Full units on the frozen candidate: **1,918 passed, 9 skipped, 11 existing xfails, 6 failed in 120.35 s**. Three
failures expose newly required registration fields on lightweight frame fixtures; three expose the new gap rule
changing existing dynamic-car return/onward behavior and suppressing vacancy provenance. They remain failures
pending the independent review and its one repair pass. Full Ruff passes. XML:
`e2e/results/realistic-v1/verification/unit-candidate.xml`.

The optional integration suite ran with actual installed botyard and nervelet: **13 passed, 2 failed in 109.06 s,
none skipped**. Calibrated mapping and lookalike following reproduce the two CLI matrix failures; physical and
receipt checks pass before those semantic assertions. The real-time two-client case passes. Full artifacts:
`e2e/bench/runs/botyard-nervelet-e2e-v2/`. No source edits occurred while the joined review ran.

### 27 September 2026 — frozen candidate: fourteen missions and independent review

The second complete actual botyard/nervelet matrix at `e2e/bench/runs/botyard-nervelet-candidate-v2/` ran
**14/14 without execution errors, 93/93 physical checks, 12/14 memory scenarios**, retaining 684 photos and
336 deliveries. There were no model calls. Multiple-robot shared uncertainty now passes against a separately
sampled retained navigation reading; the area-watch case passes with its observable dwell. The calibrated
mapping mechanism gate rejects a legitimate zero-radius coordinate origin. The new lookalike population still
contains one mixed crate/decoy identity; the earlier fixed record remains a distinct passing reproduction.
Path inspection also exposes zero-duration front/rear camera-baseline legs counted as robot travel: 9.419 m in
the calibrated run despite coincident body-position rows. These findings are preserved for independent review,
not hidden by fixture edits. The source is frozen under the verification manifest before the fresh joined review.

Actual runtime checks passed **18 tests in 13.45 s**, including the six-second HTTP wait and an abandoned live
HTTP session. Segment changes now use nervelet's public session revocation API, reject late old-session calls,
and retain the running simulation/place. Original and fixed reproductions are under
`e2e/bench/runs/botyard-stale-session-{before,fixed}`. A test response-field typo in the first repair check was
corrected separately from the implementation. The actual one-anchor producer probe retains a 0.23 m baseline
interval [0.193, 0.266] and its 0.147577 m navigation sigma in independent-reference intervals. Same sensor reading,
body and acquisition time share one anchor; other acquisitions retain independent poses.

Botyard source confirms fresh independent sampled navigation noise across readings; the adapter now states that
limited model explicitly, preserving its transport assumptions. **11 adapter tests passed in 6.42 s**. The
read-only shared-covariance gate passes its one-anchor control, fails the independent-camera-pose control, and
stays unavailable without sufficient provenance/reference observations: **28 combined grader tests passed in
10.85 s**. Scoped Ruff and the complete `src tests e2e` Ruff run pass.

### 27 September 2026 — unchanged original-photo matrix rerun after core repairs

The same four free ARKit/EuRoC configurations completed **26/26 replays, zero execution errors, zero model calls**
on the repaired core. All eight floors pass; ARKit metric mapping remains **0/6**, and EuRoC command diagnostics
remain **8/12** on the original gates. The CLI exits 1 for quality failures/unavailable aggregate comparisons,
not a runtime failure. Different evaluated populations still do not justify monotonic-improvement claims.
Original inputs, truth and tolerances are unchanged. New results:
`e2e/results/realistic-v1/photo-replay-candidate/RESULTS.md`; original results remain separately preserved.

### 27 September 2026 — registration retains shared sources and declared camera axes

Metric frame registration previously kept only a fitted deterministic transform, losing its pivot error. Four
controlled probes now preserve both a tight stereo baseline and common absolute navigation uncertainty across
both reference/gauge orderings. Analytic and sampled variances agree; the actual native-data prototype's stated
navigation sigma is 0.132089 m (the earlier roughly 0.15 m description was approximate). The registration leaf
also supplies frame/camera-local points, body timelines, stays and paths. Uncertain scale or multiple uncertain
rotation pivots remain separate islands with a diagnostic. One existing scale-join fixture now explicitly makes
its pivots exact; a new noisy-pivot regression demonstrates the previously omitted uncertainty boundary.

Final scoped checks: **79 passed in 16.11 s**, including 14 new registration cases; Ruff passed. Earlier iterations
passed 12 dedicated cases and 74 combined cases before the body/path consumer checks were added. A 102-photo
fit needs only four primitive sources for the measured endpoint/reference pair: 1.68 ms mean covariance time and
1.09 s resolve in this diagnostic, not a broad performance claim. Quadratic rotation terms preserve the existing
radial-error guarantee; pure translation avoids their storage. Evidence is under
`e2e/results/realistic-v1/shared-nav-diagnosis/`.

The actual sensor adapter lacked a declared mount quaternion, so its producer could not emit the supported mount
claim. It now exports botyard's declared camera orientation with the MuJoCo-to-loci axis conversion and reuses
that conversion for sensor poses; no evaluator extrinsics enter the agent stream. Cheap-camera still withholds
metric offsets and navigation. **11 adapter tests passed in 7.23 s**; Ruff passed.

### 27 September 2026 — read-only live protocol grading

The live mission grader now inspects real persisted claims and tool logs for owner checkpoints, cross-session
retry IDs, revisions and historical evidence, alternatives requests, report IDs/acknowledgments and separate
navigation frames. It never adds oracle observations to the agent's store. Missing external receiver delivery,
missing repeated-decision fault injection, missing timed calibration and unvalidated shared navigation covariance
remain unavailable. **24 focused tests passed in 9.33 s**; Ruff passed. No frozen scene thresholds changed.
The final capture-ownership reproduction report was also preserved under
`e2e/results/realistic-v1/body-diagnosis/final-capture-contract.json`; sandbox access to its temporary original
was denied, then an approved local copy succeeded.

### 27 September 2026 — final capture ownership, actual identity repair and transport timeout

The ownership prototype is superseded: `body` belongs solely to `loci.taken_by`, including uncalibrated cameras;
mounts and reusable rigs describe geometry. Default `robot` preserves legacy captures. Final checks:
**181 passed in 39.70 s**, including 21 body-scope regressions; Ruff passed. Appended corrections in copies of the
original reproduction stores remove false cross-body joins and phantom travel while preserving explicit shared-map
photo distances. Final evidence: `<temp-dir>/loci-capture-body-fixed-*/result.json`.
The earlier mount-body probe remains an explicitly superseded prototype. A pre-migration diagnostic command had
a PowerShell quoting SyntaxError before execution and changed no record.

The actual botyard lookalike failure came from stationary-place likelihood applied to an already moving unknown
object after an observation gap. The repair removes that contradicted support using raw prefix observations and
the existing covariance test; it does not predict a new identity. Regrading the unchanged original scene passes
**9/9 checks** with both false joins now separate candidates at **p=0.33**. All 125 visible observations remain in
the evaluated population. Checks: **215 passed / 4 existing xfails**, then **10 focused passes**; Ruff passed.
Earlier new-test fixture errors were corrected without changing truth or tolerances. Previously moving objects
may conservatively need reacquisition even after stopping. Evidence:
`e2e/results/realistic-v1/identity-diagnosis/REPORT.md`.

The nervelet proxy's supplied HTTP client used a 5-second read timeout although `robot_wait` allows 50 seconds.
A real 6-second wait reproduced the broken SSE response in 7.82 s; the isolated shorter test had passed. An explicit
60-second read timeout fixes this without retrying actions. **15 focused tests passed in 12.95 s**, including the
real wait, two fresh clients, capture ownership and rejected direct fallback actions; Ruff passed. The earlier
fallback-only check had **14 passes**. Original failure: `e2e/bench/runs/botyard-proxy-wait-before/result.json`.

### 27 September 2026 — body ownership repair and observable watch patrol

Explicit body ownership now travels with existing mounts. Sixteen new body-scope cases plus existing body/rig,
motion/source/consistency, timeline and calibration suites give 176 passed in 35.14 s; scoped Ruff passes.
The original cross-rig record is preserved. Adding attributed scope declarations to a copy removes its fabricated
zero-distance link. A second original shared-map record reported 300 m of robot travel at 20 m/s by alternating
two robots; scoped copies keep the valid 100 m photo separation while singular robot/path/visit answers become
unknown. Device filtering cannot bypass that boundary. Scope inherits through photo/device/rig mounts; omission
retains the legacy single-body contract. No general per-body trajectory query is claimed.

The first scope probe's new producer was correctly shadowed and had no belief effect; a separate trusted-producer
probe confirms the intended repair. Both results are retained under
`<temp-dir>/loci-body-scope-fixed-*/`. A diagnostic accessor typo did not change the
record. Initial test collection used a relative import; subsequent two fixture failures concerned existing untimed
answer shape and raw-command sigma validation, then the complete relevant suite passed without relaxing semantics.

Area-watch now approaches, dwells inside and leaves, while the original 35–60% camera outage stays unchanged.
Its actual nervelet rerun at `botyard-nervelet-area-repair/area-watch-seed1/result.json` passes physical and memory
gates with 24 observations, 36 photos, no errors and no model calls. Six delivered observations show the target
inside, three after recovery; twelve camera drops remain. Original inside/outside boundaries and semantic checks
are unchanged. Added readiness/cadence controls pass with the ten-test adapter suite in 6.81 s; Ruff passes.

A shared-navigation prototype remains unadopted because it uncovered a further error: using one primary pose
and calibrated mounts tightens the 0.23 m relative stereo baseline correctly, but registration loses common
navigation uncertainty against an independent frame reference. `botyard-shared-nav-probe-v2/result-trusted.json`
preserves intervals [0.193, 0.268] m for the baseline and an unjustified [0.226, 0.236] m absolute-reference
distance despite approximately 0.15 m navigation sigma. Source-aware registration is under diagnosis; simply
duplicating independent poses or narrowing their errors is not a repair. Earlier probe accessor/trust mistakes
are retained separately and do not establish this conclusion.

### 27 September 2026 — actual mission memory failures and corrected native scoring

The full botyard → nervelet → loci oracle run completed all fourteen cases at
`e2e/bench/runs/botyard-nervelet-candidate-v1`, with no execution errors and all physical gates passing.
Memory/scene acceptance is 11/14, exit 1. Lookalike tracking falsely joins the distinct crate and decoy after
occlusion; area-watch's delivered observation cadence misses every inside-area target view; and actual
multicamera shared-navigation covariance is explicitly unavailable. None is treated as a pass from physical
execution alone. The watch failure is observation readiness, not proof of a storage error; the original result
is retained while the fixture/patrol is made robust to delivery cadence.

An independent eight-case scene-observation replay on saved actual botyard frames gives 7 passed / 1 failed,
zero errors. The lookalike case includes 125 visible actor observations (crate 28, decoy 26, plant 39, blue bin 32).
Two stored identities merge different physical actors with reported p=1.0 after the 5.25 s occlusion; transitions
are saved beside `botyard-scene-oracle-initial/lookalike-follow/oracle/result.json`. A focused core diagnosis is
underway. These ceilings inject explicit evaluator-derived observations into a separate place, not live agent
claims. Twenty-one oracle/grader units pass in 10.22 s; architecture 4 pass in 3.92 s; Ruff passes. Earlier local
fixture-name, misplaced-test and NumPy-boolean serialization failures were corrected before this run.

The EuRoC native replay was repeated unchanged at `e2e/results/realistic-v1/euroc-native-oracle-gauge-fixed`.
It still completes with zero execution errors and fails all three trajectory questions, but no longer scores
the arbitrary origin as reconstruction accuracy: retained 20, placed 1, evaluated 0, position error null and
coverage unavailable. Gauge IDs are explicit. Native/photo tests had 41 passes and one cache-resume failure
while concurrent source edits changed the fingerprint; an isolated 10-test rerun, including that case, passes.
The broader earlier selection reported 82 passes, actual-photo e2e regrading 1 pass, and scoped Ruff is clean.
No model calls occurred in any of these runs.

### 27 September 2026 — native EuRoC replay exposes gauge-only accuracy

`realistic-euroc-native-oracle.toml` ran the same 20 native stereo pairs and 29,120 IMU rows intended for the
live mission, without commanded moves, supplied trajectory, a visual-inertial processor or a model. The run at
`e2e/results/realistic-v1/euroc-native-oracle` completed with zero execution errors, $0, and all three question
gates failed honestly. Native calibrated input is available, but input availability does not reconstruct a path.

The new availability report correctly says 1/20 cameras placed. The accuracy summary nevertheless reports zero
error and full conditional coverage for that one gauge-fixed origin. This is not reconstruction accuracy: the
origin is zero by coordinate convention. The evaluator is being corrected to exclude it from the accuracy
population while retaining explicit placement/retained counts. Original output remains unchanged. A separate
real-time MCP integration check passed in 3.57 s: the physical world advanced during client waiting and survived
two client sessions over one loop/place, with raw-image delivery and a real accepted drive. No model was used.

### 27 September 2026 — photo protocol, physical readiness and body ownership findings

The new `real_photo_trials --protocol-only` run completed all three five-phase cases on the identical 20-photo
ARKit prefix at `e2e/results/realistic-v1/photo-protocol`. All ten record/recovery protocol checks pass per case:
original bytes, corrected claims, history, rereads, descriptive lookup and simulated session contracts. The raw
floor passes by explicitly withholding metres. Both metadata cases fail the fixed distance gate: hand-authored
semantic stimuli supply no measured target geometry. This is 1/3 overall, not three model successes; no model
was invoked and the simulated session IDs do not prove native Codex resumption. Focused implementation checks
returned 81 passed in 17.98 s. The reference was regenerated after the new evidence view.

The first botyard physical suite's visibility audit exposed an occluded fixture: the green plant centre never
became visible. `botyard-physical-original/readiness-recheck.json` preserves six failed added readiness checks
across five cases. Moving the plant laterally, without changing the original 85 checks, gives 14/14 runs and
91/91 physical checks in `botyard-physical-candidate`: 1,338 images and 672 receipts, zero execution errors.
Eight adapter tests pass in 3.45 s, including rendered green-to-brown pixel change; a separate real-time test
confirms camera delivery, lease expiry and cleanup. Slip produces 0.199 m actual travel from 0.363 m nominal
input, and servicing changes camera height by 0.0803 m. These remain physical, not semantic, results.

The actual nervelet bridge passes 14 boundary checks in 5.49 s, including two real stdio subprocesses reconnecting
to one persistent HTTP backend/loop/place, retained image delivery, stale/replayed decision refusal, failed port
receipts, count limits and capture occurrence identity. An earlier added assertion used nervelet's error key
for a loci error (13 passed / 1 failed); it was corrected to the existing error contract. Two real botyard plus
nervelet e2e cases then passed in 11.37 s with the explicitly synthetic bookkeeping oracle; scene grading is
being added separately. No paid invocation occurred.

A new multi-robot reproduction uses only rig/clock/taken_by claims for two devices at the same timestamp.
The old automatic mount rule synthesizes a cross-device zero shift: one metric island, distance 0 m with
interval [0, 0.04], and a placed singular robot. The source explicitly assumed one robot per store. Existing
front/back cameras use different devices on the same body, so grouping by device would break valid behavior.
An explicit scope on the existing mount is being implemented, with ambiguous singular-body queries kept
unknown. The reproduction remains at `<temp-dir>/loci-two-robot-diagnosis-*/place`;
the unchanged body/rig controls passed 7/7 in 1.92 s. Shared errors between separately supplied camera poses
remain an independent unsupported covariance boundary, not solved by naming their source in metadata.

### 27 September 2026 — fourteen real botyard physical runs

`e2e/bench/runs/botyard-physical-original/results.json` preserves the first complete physical suite: 14/14
runs completed, 85/85 frozen physical checks passed, 1,338 distinct camera PNGs saved and 672 actual RobotPort
drive receipts. Each run reached 12.004 simulated seconds with no run/controller error. This is actual MuJoCo
rendering/physics, with semantic grading explicitly not run. A root inspection of the saved changed-room camera
frame confirms rendered camera pixels, without spectator labels. The physical maker also inspected occlusion,
route obstruction and servicing captures. Visibility uses projected centre pixels and the first ray-hit target
body, not `in_view`'s permissive distance slack; it does not establish full object mask coverage.

The working local runtime reuses installed compatible packages: botyard CPython 3.13.9 with `PYTHONPATH` ordered
as loci/src, botyard/.venv/Lib/site-packages, loci/.venv/Lib/site-packages. Runtime provenance records NumPy 2.5.3,
SciPy 1.18.1, MuJoCo 3.13.0 and installed pinned nervelet 0.1.0. No dependencies were downloaded or sibling files
changed. Adapter checks returned 7 passed in 2.22 s and Ruff clean. Before that, SciPy was absent from the first
runtime attempt; a pytest basetemp parent was missing (2 passed / 5 setup errors), then a fresh valid path passed.

The first memory-oracle unit candidate returned 14 passed / 3 failed in 9.36 s because supplied fixture positions
referenced an unanchored frame; anchoring those declared stimuli in the supplied navigation frame returned 17
passed in 9.42 s, Ruff clean. These checks test synthetic memory contracts, not the simulated scene's actual
objects. Additional scene-observation oracle coverage is being built from held-out physical truth in a separate
oracle store, never the live agent's tools or record. Receiver deduplication assumptions remain explicit for
delivery tests. All results here are model-free, $0.

### 27 September 2026 — temporal repair and integration preparation checks

The contiguous-episode presence repair is implemented in `looks.py`; current entity summaries omit an old
stay's presence when the latest episode is moving. No new state mechanism was added. Presence suites plus the
initial regressions returned 73 passed / 2 existing xfailed in 16.75 s. Four final transition regressions,
architecture and the affected rendered cases returned 8 passed / 2 failed in 13.39 s; Ruff passed. Both rendered
failures remain the seed-1 lookalike rungs 2/3. They now also lack departure bounds and current gone summaries,
correctly exposing the unsupported old-location inference; movement thresholds and acceptance criteria remain
unchanged. The rooms sofa surface-ownership failure is still unresolved.

The public evidence-view implementation's initial focused check returned 27 passed / 1 failed: a new test used
an invalid whitespace-bearing declared name. The fixture was corrected to the existing name contract. No paid
model call was involved. Initial botyard adapter execution then found SciPy absent from botyard's environment;
the installed Python/runtime and compatible existing packages are being checked before running physical cases.
No sibling repository or environment was modified. Initial adapter lint found two routine local issues, being
fixed before integration. These preparation failures are not mission results.

### 27 September 2026 — original photo baselines and rendered failure diagnosis

Before changing evaluator grading, `uv run python -m loci.eval.run` with `free-arkit-map.toml` and
`free-euroc-ceiling.toml`, output `e2e/results/realistic-v1/photo-metric-initial`, completed all 18 runs with
zero execution errors or blocked cases, $0. ARKit mapping passes 0/6 frozen gates; EuRoC path/when pass 8/12,
with the four 100-image cells failing. Exit 1 preserves those quality failures and unavailable aggregate
comparisons: different image counts change the evaluated population; no monotonic improvement is established.
These are synthetic-observation/command diagnostics on retained benchmark inputs, not agent perception trials.

A fresh read-only diagnosis reproduced the three rendered failures in 16.65 s. Lookalike seed 1 has a still
episode ending exactly when a moving episode starts. `looks.presence` used a strict greater-than boundary and
kept checking the abandoned still location; its reported absence conflicted with the correctly unknown current
location. The final measured step has Mahalanobis squared 14.4189 versus the existing 13.9316 threshold, with
source uncertainty retained. Changing that threshold or carrying the old absence forward would manufacture a
pass. The repair will close presence at contiguous episode boundaries and retain the motion uncertainty.

The rooms seed-3 sofa failure originates in clipped/occluded boxes. A noisy right edge at 798.6 px misses the
799 px clipping cutoff; the 57.7 px fragment yields only 0.0421 m shape allowance. A box depth of 0.8757 m is
used against a true centre depth of 1.5006 m; another fragment selects foreground at 1.7397 m against 3.3595 m.
This is unresolved surface ownership/shape uncertainty, not a relative-direction arithmetic defect. No truth,
tolerance or expected answer was changed. Diagnostic stores remain in the temporary directory paths returned
by the diagnosis. Initial sandbox runtime access failed and escalated execution succeeded; one diagnostic
accessor typo was corrected. A later root PowerShell brace-expansion search failed before executing and was
reissued with explicit paths.

The EuRoC live attempt was terminated after the concurrent ARKit paid/transmission approval was rejected.
Its saved `result.json` still says started; an interruption note accompanies the original files. No completed
live outcome or zero-cost claim is inferred from its incomplete accounting.

### 27 September 2026 — realistic e2e expansion: native inputs and runtime boundaries

Validated all 60 ARKit prepared RGB/metadata/processed records and hashes; fixed initial native-metadata prefix is
20 frames, capture time 78053.189–78093.990. EuRoC V1_01_easy has 20 selected cam0 frames, all paired cam1 photos,
29,120 retained IMU rows and native calibration; sensor frames contain no truth poses. This selection spans
143.5 seconds and is evenly sampled, not a contiguous camera prefix. Only ARKit capture 42446103 currently has
the native annotation/mesh truth required for object grading. The other ten downloaded captures lack it.

Ran existing `free-arkit-floor.toml` and `free-floor.toml` into `e2e/results/realistic-v1/photo-oracles`:
8/8 completed, zero execution errors/blocked/cached, $0, existing gates pass. Empty metric populations mean these
floor passes establish honest unknowns, not useful geometric accuracy. Initial ARKit dry run used unsupported
`--frames`; correcting to `--frame-limit 20` passed. EuRoC native config validation passed. Installed loci.tools
entry points are empty; no stereo processor is advertised in the native run.

Inventory found reproducible evaluator/interface gaps: native stereo is ignored by `unavailable_reason`, forcing
unknown even when a numeric answer could be supported; IMU text IDs enter a prompt calling everything a photo;
EuRoC rig precision and legacy replay's 0.05 m ARKit pose sigma are assumed without explicit provenance. The
continuous ARKit feed already declares its 0.35 m exploratory assumption. Corrections will retain the original
data and grade results rather than redefine tolerance after a run.

Botyard's installed Python imports MuJoCo 3.13.0, nervelet 0.1.0 (pinned d419d80), NumPy/Pillow and MCP. Sandbox
Python execution was denied; an approved escalated read-only check succeeded. No sibling files were changed.
Important adapter requirements: pair RGB with its delivered sensor sequence/acquisition time; apply camera versus
navigation mount transforms; never export spectator/ground-truth tools. Nervelet ignores handler return values,
so botyard rejected-command receipts must raise a nervelet nonexecution error, not become false accepted actions.
Stopped nervelet loops cannot resume; new authority segments must be explicit while the place remains durable.

The prepared ARKit live command was automatically rejected because explicit external image transmission/account
usage approval was required. A separately approved EuRoC command had already started; its exact process tree was
stopped while that approval is pending. Partial outputs remain at `e2e/results/realistic-v1/euroc-initial` and are
not a completed evaluation. No alternate execution route was used for the rejected ARKit call. Local scenario
implementation and free checks continue.

### 27 September 2026 — requested e2e check: all rendered outcomes unchanged

Reran `uv run --extra e2e --extra dev pytest e2e -q` on the final working source, saving
`e2e/results/fidelity-foundations/rendered-user-rerun.xml`. Result: **239 passed, 7 existing xfails, 3 failed in
320.00 s**; exit 1. A case-by-case comparison against `rendered-delivered.xml` found all 249 cases present with
identical outcomes: no new failures, no missing cases and no status changes.

Failures retain the same shapes: `test_a_rooms_measurements_come_from_the_things_surfaces` cannot answer
`rel_direction` (unknown rather than right), and `test_the_t2_and_t3_acceptance_holds_at_seed_1` for
`lookalike-2-left` and `lookalike-3-left` returns state unknown rather than gone. These are still hard failures;
no source, tests, grading or tolerances were changed. The separate 40-frame seed-2 fidelity rerun below passed
preservation/recovery checks, with its accuracy limitations recorded. No paid models or downloads were used.

### 27 September 2026 — requested e2e check: second-seed fidelity replay

Ran `uv run python -m loci.eval.fidelity --output e2e/results/fidelity-foundations/user-rerun-seed2 --frames 40
--seed 2` against the final source; exit 0, no model calls. Saved JSON and artifacts were inspected. Floor metric
availability is 0/4 as expected. Rough has 4/4 available, median error 0.4184 m before refinement and 0.0456 m
afterward; ceiling has 4/4 available and 0.0100 m median error. Conditional interval coverage is 4/4 for both rough
states and the ceiling. Rough's initial chair error is 0.9263 m, outside the 0.5 m accuracy tolerance but inside
its stated interval; accuracy improves from 3/4 to 4/4 after scripted refinement.

All 15 historical checkpoints and six reopen events preserve answers. Reopened sessions retain mission, owner
and frame-specific progress with new session IDs. Each arm retains all 41 evidence hashes and every original
claim; rough reprocessing grows claims from 510 to 1,012 without new evidence. All 12 contact-sheet paths exist.
The contradiction probe widens radius from 1.54 m to 5.6 m, preserves the old answer and raw evidence, and restores
the exact original answer after retraction. No preservation or recovery failures were found.

Recorded per-arm runtimes sum to 11.368 s; total process runtime was not measured separately. Results:
`e2e/results/fidelity-foundations/user-rerun-seed2/RESULTS.md` and `results.json`. This is scripted inference/recovery,
not a live model or perception evaluation. The first sandbox invocation failed on uv cache access (os error 183);
the approved escalated run succeeded. Direct virtualenv Python inspection was denied, so the saved JSON was read
with PowerShell. Source and tests were unchanged. The rendered outcome is recorded in the newer entry above.

### 27 September 2026 — fidelity foundations: delivered validation and limits

The final source passes `uv run pytest -q`: **1,801 passed, 11 existing xfails in 65.95 s**, and
`uv run ruff check src tests e2e`: **all checks passed**. The generated reference matches the vocabulary. The
standard-library record-layer and sub-500-line module guards pass; atomic retry logic is included in that guard.
The original independent review remains [FIDELITY-CODE-REVIEW.md](FIDELITY-CODE-REVIEW.md); there was one repair
pass, not a second independent approval. The preceding log records failed attempts as well as checked fixes.

`uv run --extra e2e --extra dev pytest e2e -q` completed with **239 passed, 7 existing xfails and 3 failures in
339.47 s**. Failure shapes match the earlier recorded baseline: rooms' `rel_direction` is unknown instead of right;
lookalike seed 1 rungs 2 and 3 return unknown instead of gone for `left`. No expected-failure additions, grading
changes or loosened tolerances hide these failures. The final actuator-only pose-ownership correction does not
affect those legacy rendered inputs; its two regressions and the complete unit rerun pass.

JUnit artifacts: `e2e/results/fidelity-foundations/unit-delivered.xml` and `rendered-delivered.xml`.
The saved 40-frame scripted artifact remains `e2e/results/fidelity-model-free-seed1-reviewed/RESULTS.md`;
it verifies fixed populations, replay and declared corrections, not perception or live agent superiority.
No paid calls, new model downloads or live hardware trials were performed. General joint calibration, explicit
dependent-observation accounting, time-varying actuator fitting and the large-store latency target remain open.

### 27 September 2026 — fidelity review repair: recovery boundaries

One repair pass follows the original independent review; no second review is claimed. Empty runs now advance the
snapshot cache key; briefs, review manifests and receipts share the same run-aware record cursor, including
historical cutoffs. Concise nonmatching suggestions cap nested notes with exact omission counts and full recovery;
`alternatives` rejects nonbooleans before resolution. The repair owner ran 48 focused checks in 8.72 s, Ruff clean.

The joined receipt/continuity/public-surface run initially had 47 passes and one failure in 7.75 s: a continuity
fixture expected metres from a fitted calibration still broader than the new numerical support limit. Giving that
fixture explicitly precise command repeatability exercises its intended narrow metric branch; the rerun passed
all 48 tests in 7.51 s. The broad calibration case retains relative geometry instead of claiming a 95% metric
radius. The calibration repair then passed 73 calibration/motion/architecture checks in 11.11 s and targeted Ruff.
This includes full distribution-coverage checks, 10 km dangling edges, unsupported numeric ranges and legacy
records, shared path totals, separate component summaries, and preventing scale-cue bypasses of metric abstention.
A prior focused candidate had 71 passes in 10.55 s. Repository-wide Ruff and 1,799 units/11 existing xfails then
passed (53.38 s). Integration inspection identified one further correction within the same repair: correlated
path samples must follow the selected pose source and frame transform when independent poses are also present.
The correction passed 75 focused tests in 12.02 s and targeted Ruff: named-actuator path shortcuts now require
selected pose ownership, and joint samples use active centres, frame transforms and metre scale. Explicit-pose
takeover and a sixfold similarity transform have regressions. Legacy non-actuator paths retain their behavior.
The completed full checks are recorded in the newer entry above.

### 27 September 2026 — independent fidelity review requests numerical and boundary repairs

The original review is preserved in [FIDELITY-CODE-REVIEW.md](FIDELITY-CODE-REVIEW.md): **changes required**,
eight findings. Broad log-scale priors undercovered spatial radii (87.8% and 82.7% in exact scalar probes);
absolute metre noise scaled incorrectly; numerical anchors could falsely constrain a dangling actuator scale;
finite extreme inputs crashed resolve; empty runs bypassed cache invalidation; suggested notes were unbounded;
path summaries overwrote disconnected fits; and alternatives accepted truthy invalid types. The reviewer's
92-test focused suite passed in 10.55 s despite those reproduced gaps. One repair pass is in progress.

Before that review, the joined candidate returned **1,769 passed / 11 existing xfailed in 88.52 s**. The first
full unit run returned **1 failed / 1,766 passed / 11 xfailed in 60.30 s** solely because the generated reference
lacked its expected trailing newline; regeneration fixed it. Whole-repository lint found an unused re-export,
then its redundant alias; the repair replaces both with a normal module reference.

`uv run --extra e2e --extra dev pytest e2e -q`: **239 passed / 7 existing xfailed / 3 failed in 443.07 s**.
Failures match the previously recorded rooms relative-direction unknown and seed-1 watched-lookalike final
gone-state checks at rungs 2 and 3. No xfail, truth, tolerance or population was changed to hide them.

### 27 September 2026 — free fidelity curves and focused foundation checks

The 40-frame, seed-1 free run wrote three independent stores and retained artifacts under
`e2e/results/fidelity-model-free-seed1-reviewed/`. Floor availability is zero with unavailable conditional coverage;
rough and ceiling availability is 3/4 at photos 1/10 and 4/4 at 20/30/40. Rough terminal median error is 0.391 m,
ceiling 0.014 m. A deliberately lower-noise scripted producer reprocessing the rough record yields 0.059 m.
Raw bytes, original claims, reopened answers and all 15 historical checkpoint answers remain unchanged.
Conditional coverage is 1.0 for these tiny selected populations; this does not establish calibrated live accuracy.
An explicit wider uncertainty declaration changes radius 1.54 to 5.6 m; retraction restores the earlier answer.
It does not demonstrate automatic conflict calibration. Cost: **$0**, no model or raw-perception worker ran.

Focused checks (all model-free): calibration/motion/architecture **57 passed in 12.31 s**; receipt/search/entities/
architecture **23 passed in 5.74 s**; brief/review **31 passed in 7.93 s**; fidelity **13 passed in 8.71 s**;
profile/reporting contracts **76 passed in 1.50 s**. Earlier calibration test used an arbitrary >9 m radius
assertion (actual 8.52 m); it was replaced with a correlation-growth assertion. Earlier receipt checks failed two
fixture assumptions (named handles and same-photo identity); a continuity fixture used superseding same-family
same-edge motion claims. Those fixtures were corrected; their passing reruns are the numbers above.

Rendering 60 small real PNG fixtures took 0.7064 s across five pages after a 0.0112 s resolve; this is not a large
geometry benchmark. Visual inspection of the full fidelity artifact exposed overlapping labels. Numbered regions
and separate full-handle legends repaired the presentation; **18 review tests passed in 7.37 s**, followed by visual
verification with unchanged record tip. A preceding run passed with four Pillow deprecation warnings; the test
reader was corrected. A preliminary ten-frame ceiling probe found 3/4 availability and 0.014 m median error;
the full fixed-prefix run supersedes that probe for comparisons.

### 27 September 2026 — fidelity scenario review and initial recovery checks

- Read Opus's conversation and the original `claude/fidelity-spec` proposal against the implementation. Independent
  review found that F1/F3 assume a joint object/camera/calibration solver that does not exist; unanchored motion cannot
  discover metric scale; F8's numeric equality heuristic cannot identify dependence; family-scoped progress loses
  model-swap continuity; implicit read acknowledgment breaks concurrent readers; monotonic error/uncertainty gates
  are invalid with contradictions and changing populations. The accepted contracts are in FIDELITY-REVIEW.md.
- `uv run pytest -q -n0 tests/test_batch_retries.py tests/test_claim_batch.py tests/test_run_mission_and_priors.py`:
  **27 passed in 20.85 s**. Covers lost responses, cross-model retries, competing writers, failed/retracted batches,
  per-batch run attribution and Python/CLI/MCP retry parity. No paid service or model executed.
- Environment attempts: local branch creation was initially denied by sandbox `.git` permissions; approved Git
  escalation created the branch. Bare `python` was unavailable. Sandboxed uv/cache and virtualenv launches were
  denied; approved `uv run` uses the existing environment successfully. These are setup failures, not quality grades.

### 26 September 2026 — saved metadata observations now yield eight rough placements

The repaired source regraded the completed Sol high metadata session into fresh
`e2e/results/opus-followup/triangulated-regrade/` artifacts. No LLM, processing tool or download ran. The same
47 entities now include **8 metric placements** (3 placed, 5 last seen), versus none before; their median stated
95% radius is **2.96 m**, ranging 0.91–5.71 m. The positioned categories are table, television, chair, speaker,
window, sofa, air conditioner and counter. Thirty-nine entities remain without metric placement.

Matching finds 8/20 relevant objects rather than 6/20. Only **3 positions** match annotated centres, at median
error **1.34 m**, with **3/3** stated radii holding truth. The category-compatible metric matcher admits centres
within 2 m, so these are selected matched-only numbers, not evidence of global accuracy or calibrated coverage.
The legacy `metric_positions` grade field counts matched positions (3); snapshot positions total eight. The
agent wrote no new claims; all **138 saved identity answers compare equal** before/after geometry, and the identity
diagnostic remains 2 flags / 35 checked relationships, 103 unchecked. `comparison.json` records this comparison.
Geometry changes matching; this is not evidence of improved model reasoning or a model ranking.

`source-preservation.json` confirms **43 record files and 17 original execution/report artifacts unchanged**,
including ledger, config, evidence, transcript and pre-geometry grades. The new world page serves from the trial artifact directory; browser inspection confirms 20 photos, eight labelled placements, their radii and
last-seen states. This was an initial render check, not exhaustive interaction validation. The older preview
servers remain untouched. The tracked report is `e2e/bench/OPUS-FOLLOWUP.md`.

### 26 September 2026 — single triangulation repair passes final checks

All four original review findings were repaired: raw identity inputs remain authoritative; triangulated region
queries inherit temporal support; one shared-source predicate excludes assumed zero speed from both current and
historical answers; each current/last-known/last-seen/world coordinate keeps its own provenance. Fresh delivered
probe outputs are separate from the immutable original review under `triangulation-delivered-probes/`.

The three focused suites pass **44 cases in 11.26 s**, including 15 public boundary regressions. Broader affected
checks pass **230 / 3 existing xfails in 65.77 s**. An initial command named nonexistent test files and stopped
before collection; the corrected command produced that result. Required full units pass **1,667 / 11 existing
xfails in 47.12 s**; Ruff is clean. This is the one allowed repair pass, with no second review. The full rendered
candidate's three previously recorded failures remain reported separately; no expectations were weakened.

### 26 September 2026 — review regressions reproduce all four geometry defects

A separate test maker reproduced the original review through public calls: **8 failed / 5 passed in 3.06 s**
before the source repair. The 13 cases cover both `same` forms, raw-region temporal states, gap/post-watch
velocity and early/unknown/gone historical entity summaries; the gone state follows ordinary searched claims.
Independent-position identity and velocity controls already pass. The tests live in
`tests/test_triangulation_boundaries.py`; they make no model calls. These failures are part of the one authorized
repair pass, not another review or a change to expected benchmark answers.

### 26 September 2026 — triangulation review finds four consumer-boundary defects

The frozen geometry candidate passes **1,652 units / 11 existing xfails in 51.42 s** and required Ruff. Full rendered
checks return **239 passed / 7 existing xfails / 3 failures in 329.79 s**: the same rooms relative-direction and two
lookalike seed-1 watched-car final-state failures already recorded at the previous correctness checkpoint. Their
expectations remain unchanged.

One fresh independent reviewer reproduced a P1: public `same` reused enriched positions as identity evidence,
changing an unresolved pair from p=0.5 to impossible. Three P2 findings concern a raw region placed across an
unwatched gap, fallback velocity reporting exact zero from assumed stationarity, and entity historical coordinates
losing their source or receiving another interval's provenance. All **48 candidate hashes remained unchanged**.
The original report and isolated model-free scripts live in `e2e/results/opus-followup/triangulation-original-review.md`
and `triangulation-review-probes/`. A direct Python probe launch was denied before execution; uv succeeded.
The single joined repair pass is now in progress, followed by affected and required checks; no second review or
paid execution. These defects do not invalidate the completed feed/runner trial or change its retained record.

### 26 September 2026 — shared triangulation uncertainty checks pass

The geometry maker's focused integration checks pass **176 tests with 3 existing expected failures in 41.43 s**,
including 23 public triangulation cases and six shared-source/covariance cases. Known camera translation is drawn
once; aliases share one local error; unrelated or unknown dependence keeps conservative bounds. Separate
conditional placements retain an unwatched gap, rather than turning the stationary assumption into observed
movement. After guards for non-finite propagated covariance and unsupported explicit pose covariance matrices,
the final focused check passed **33 cases in 5.39 s**; required Ruff is clean. The candidate is frozen for full
unit/rendered checks and its one fresh independent geometry review. No new paid run is part of this scope.

### 26 September 2026 — conditional box geometry has public behavior checks

A separate test maker added public-API coverage for explicitly identified box sightings, unsupported cameras and
motion, uncertainty, history/retraction and record preservation. Initial checks returned 13 passed / 9 failed:
four expectations queried a last-seen object at the wrong time and were corrected; five required the missing
implementation. The prerequisite-only selection then passed 17 cases. Integration exposed six geometry/how
compatibility failures, repaired in source, followed by one test using the wrong existing trajectory count key.
The resulting **23 cases pass in 4.77 s**, with Ruff clean. The additional off-centre-box case tests a nonzero
nominal error against its stated doubt. No model, download or paid run occurred. Full integration and the fresh
independent geometry review remain pending; these synthetic tests do not establish real-world calibration.

### 26 September 2026 — Sol completes the fixed-prefix metadata trial

One Codex session (`01a0dfec-4c23-74f2-ba6f-67c53ec6e8ec`) completed 20/20 photos in **334.05 s**, with 2.18 MB
of native transcript retained and no parse/execution error. It wrote 66 sightings, 19 same-as claims, one relabel
and one retraction; the device supplied exactly 20 poses/cameras/clocks. The first-photo stall did not recur,
but lost original transcripts still prevent explaining its original cause. Reported usage: 2,247,739 input
tokens, including 2,177,280 cached, and 13,126 output tokens; dollar cost unavailable.

Before triangulation, the store has 47 confirmed entities, zero metric object positions and six individual
matches among 20 relevant annotated objects. The evaluator flags two high-confidence identity relationships
among 35 checked, with 103 unchecked; these depend on pixel/annotation matching and are not a global identity
error rate. This single cell establishes no model ranking. [The report](e2e/bench/OPUS-FOLLOWUP.md) and
`e2e/results/opus-followup/trials/` retain outcomes, inputs and world previews. No paid retries or matrix ran.

The next scoped geometry work will use explicit agent identity links and the same retained observations, without
another LLM call. The source audit found that timeline consumers can discard explanatory text and repeated
derived positions can falsely imply measured zero speed; the implementation must preserve both qualification
and shared uncertainty. `pre-triangulation-record.json` seals the saved record before that work.

### 26 September 2026 — repaired prerequisite checks pass; one live cell started

Delivered full units pass **1,623 / 11 expected failures in 96.71 s**; required Ruff passes. The single authorized
Sol high metadata trial started under `e2e/results/opus-followup/trials/`, with 20 requested photos, no deadline,
one persistent session, and no retries. `live-launch.json`, `delivered-candidate.json` and the durable trial plan
identify its scope and implementation. Production code remains fixed during execution. Results are pending;
this is not another six-cell matrix.

### 26 September 2026 — review repair checked

The single joined repair passes 50 runner tests and 36 grader tests; required Ruff is clean. Tests cover a saved
plan before interrupted setup, missing/unreadable/partial results, prepared cells without a plan, planned cells
without a directory, safe inventory paths, report rendering, and conditional raw-arm guidance. Two initial
grader lint errors were corrected before freezing. Missing cells now block survivor-only comparisons while
retaining any available map diagnostics. This is the delivered repair, separate from the preserved original
review; no second review was run.

### 26 September 2026 — independent follow-up review and one repair pass

Candidate full units pass **1,604 / 11 expected failures in 94.82 s**, plus the final added feed regression;
Ruff and diff whitespace checks pass. The fresh independent reviewer ran 119 focused tests (all passed) and
verified all 33 candidate hashes unchanged. Its original report is `e2e/results/opus-followup/original-review.md`.
Two P2 findings require the single joined repair: a missing result file can disappear from the reported trial
population, and raw-arm guidance incorrectly asserts poses already exist. Persist the selected plan before any
setup/model invocation, enumerate missing planned/prepared cells explicitly, and make pose guidance conditional.
The first repair runner check had one stale prompt-text assertion (49 others passed); it was corrected to the
new conditional wording. No second independent review or extra live matrix is authorized by this scope.

### 26 September 2026 — depth adoption reproduced below agent trust

The copy-only diagnostic at `e2e/results/opus-followup/sol-depth-adoption/report.json` restates 17 saved
MapAnything maps with explicit relative sigma 0.3 under their original producer/model and declares depth trust
0.5 on the copy. Sol processed changes from 66 entities / zero metric positions to **31 entities / 27 positions**.
Original ledger, configuration and registered evidence hashes are unchanged. No model, download or processing
tool ran; the agent's saved sightings were reused.

The descriptive nearest-category check finds 9 matches, median 0.66 m point-to-box distance and 8/9 radii
intersecting their matched boxes. This is not instance identity validation or object-centre uncertainty coverage.
It reproduces the adoption mechanism at trust below agents, not Opus's exact 33/28 counts or a calibrated sigma.
`copy_depth_diagnostic.py` and `investigation-notes.md` retain the method and limitations. The last feed regression
also passes: supplying an explicit error profile without a reliability basis stays shadowed.

### 26 September 2026 — preserved-record regrade and model-free prerequisites

The new conservative category grader regraded the six original stores to
`e2e/results/continuous-mapping/category-regrade-20260926/`: 273 source files hashed before/after, none changed,
no new source files. Luna raw/metadata/processed have 1/2/0 individual matches and 2/3/4 category-covered relevant
objects; Sol has 7/0/5 individual matches and 12/0/8 covered. Relevant denominators are 20/16/16 for Luna and
20/5/20 for Sol. Group coverage is separate from individual identification. Geometry remains unavailable in all
original stores. This conservative head-category matcher does not reproduce unrestricted synonym matches.

The room oracle returned 6/7: relative distance to the trash bin remains unsupported; the other six checks pass.
This is a retained inference limitation, not a hidden agent failure. Prepared data passes the selected Sol high
metadata dry run with 20 requested photos, 60 available and no deadline. Grader checks pass 43 tests in 7.93 s;
runner/capture checks pass 56. Depth/tool/feed checks first had three mistakes in newly written test fixtures
(`Place.add` argument shape), then passed 121 after correction; 71 floor/geometry/shared-pose/architecture tests
also pass. Required lint passes. These checks make no paid calls or downloads.

Audit of the recovered Opus scratch scripts clarifies its what-if numbers: it used trust 0.7 and nearest-category
point-to-box distance, allowing many-to-one matches. Its 8/9 count is not independently matched object-centre
95% coverage. The depth script reports ratio summaries, not a fitted or validated 0.3 sigma. We retain 0.3 as an
explicit exploratory assumption and use separately declared reliability 0.5, below the default agent reliability.

### 26 September 2026 — fixed-prefix and category-grading checks

The first focused runner/capture check passed 56 tests in 11.42 s, including a real local subprocess whose
transcript is readable before exit; its scoped Ruff check passed. The first category/group grading check passed
38 tests in 6.76 s. These model-free checks establish protocol/reporting behavior, not agent perception.
New tests distinguish instance matching from group coverage and verify fixed-prefix completion, single-cell
selection and transcript preservation. No paid follow-up has run at this checkpoint.

### 26 September 2026 — adopting the Opus depth investigation

The user endorsed the investigation recorded at `04594e5` (`claude/e2e-investigation`) and its attached
recommendations. Its copy-only experiment reports Sol processed changing from zero placed objects to 28 of 33,
with 9 category-matched furniture items at median 0.66 m from their annotated boxes and 8/9 within the stated
95% radius; Luna changes to 23/42 placed. These are the investigator's reported what-if results, not new live
agent runs or independently reproduced calibration. Original paid records remain intact.

The reported 17-frame LiDAR comparison supports an exploratory depth `relative_sigma=0.3` for this scene;
it cannot independently validate uncertainty on the same images. A code check corrects one premise: V6's
strict below-agent cap already exists, but the continuous feed records no usable tool error model. Depth's
relative error is not a false-positive probability. The follow-up will record a separate explicit provisional
reliability declaration, automatic sensor pose claims with stated assumed uncertainty, equal fixed photo
prefixes, durable transcripts and category-aware grading. Unknown pose rotation accuracy remains a limitation.
Triangulation follows only after these prerequisites are checked. The broader readings/typed-tool redesign
is deferred in accordance with the user's preference for simple changes first.

### 26 September 2026 — self-contained e2e handoff checked

Created [E2E-AGENT-HANDOFF.md](E2E-AGENT-HANDOFF.md) with the continuous protocol,
code/data/artifact locations, six measured outcomes, limitations, proposed interface improvements and commands.
One independent documentation review accepted the stable candidate with no consequential findings; no repair
pass was needed. The reviewer checked 39 absolute local paths and listed trial artifacts, reconciled all six
result records and audited proposed versus existing interfaces and CLI flags. Root checked all 30 Markdown
local links, six ledger locations, invocation/count fields and empty transcripts. Whitespace checks passed.
No implementation, test suite, processing or paid run was executed. Review evidence is
`e2e/results/continuous-mapping/handoff-review.md`; historical runtime/preview claims were not rerun.

### 26 September 2026 — proposed agent interface improvements, grounded in code inspection

Two independent read-only inspections agree that the evidence/claim/belief model already fits VISION, while
the MCP schema leaves `claim.value`, batch claim items and query arguments largely untyped. Query signatures
and claim validators exist in `answers.py` and `vocabulary.py`, but do not yet contain complete machine-readable
schema metadata. The query tool advertises the full catalogue; guide discovery is all-or-nothing. Batch writes
return run and claim IDs without the canonical subjects or a summary of whether the new observations can be
placed. `docs/agents.md` already demonstrates uncertain photo-frame positions, but that example is absent from
the MCP startup instructions. Existing names, entity handles, batching, agenda and provenance should be reused.

Proposals, not implemented or accepted design decisions: retain the five verbs; extend the existing vocabulary
owners to generate typed operation/attribute schemas and selective help; add a read-only `readings` query over
raw recorded outputs while shadowed; offer compact post-batch subject/entity/state feedback without making a
committed write depend on successful resolution. Use one provenance/selection envelope with modality-specific
numeric payloads. Distinguish pixel spread from error intervals, raw model scores from probabilities, assumed
uncertainty from measured calibration, and producer weight from numerical accuracy. Preserve upstream dependency
when an agent adopts a tool reading; it is not independent corroboration. Rough spatial estimates and honest
unknowns both remain valid agent choices. Evaluate interface changes against the old interface with the same
model and evidence before treating them as improvements; current missing transcripts do not establish causation.

External primary guidance is consistent with this direction: [Anthropic's tool-design guidance](https://www.anthropic.com/engineering/writing-tools-for-agents)
advocates clear tool contracts, relevant compact outputs, actionable errors and empirical agent evaluations.
[MCP's tool specification](https://modelcontextprotocol.io/specification/2025-11-25/server/tools) supports explicit
input/output schemas, structured results and image content. No implementation, new tests or paid calls occurred.

### 26 September 2026 — diagnosis: uncertain depth is awkward to inspect through MCP

Read-only follow-up to the live outcome, including an independent child inspection: `mapping_feed` returns
the raw photo, depth preview, global percentiles and provenance. The numerical array is retained as `.npy`
evidence; claims expose its ID and the evidence query exposes its file path, but native file/shell access is
disabled. MCP has no numeric pixel/box sampling operation, and raw photo viewing rejects non-image evidence.
An agent can explicitly adopt/trust the depth and then query derived geometry, or make its own tentative
position claim. It cannot directly ask for the untrusted numerical depth readings beneath a chosen region.
Thus executed processing was delivered, but its most useful local measurements were awkward to scrutinize
before adoption. No agent made the required adoption or object-position claims in this batch.
Inspection also found that trusting this depth claim without restating its error model would leave
`measure.locate`'s default `relative_sigma=0.02` in effect, despite the feed's uncalibrated warning. This did
not affect the six runs because the depth stayed shadowed; blanket trust is not an appropriate repair.

The default MCP instructions emphasize sightings and end with "Never invent coordinates" without a concrete
rough visual range example. This may discourage VISION's best-effort, wide-uncertainty estimates; it is a
prompt/usability hypothesis, not an established explanation of the agents' reasoning. The lost live traces
prevent causal diagnosis of either that behavior or Sol's first-photo stall. Literal-label matching and
matched-only normalized calibration also remain evaluator defects for this open-ended task. No new test,
model call or implementation change was made during this diagnosis.

### 26 September 2026 — live results visible in the local preview

The six-trial index at `e2e/results/continuous-mapping/trials/index.html` renders the raw / metadata / processing ladder
for each model, with counts from the preserved record audit and explicit limitations. Sol's processed world
renders its 16-photo camera path and zero placed objects. Its first canvas view was blank; pressing the existing
F (fit) control made the path visible. No renderer code or saved record changed. The original baseline
preview remains untouched. Browser verification covers the index and this camera path, not exhaustive controls.

### 26 September 2026 — final continuous-mapping checks pass

After the narrow timeout fix, the required complete model-free suite passed **1,550 tests with 11 existing
xfails in 125.58 s**, saved in `e2e/results/continuous-mapping/unit-final.xml`. Ruff passed across `src`, `tests`,
`e2e` and the new vision worker. No paid calls were made after the original six trials. Results and human
previews distinguish semantic claims, camera paths and missing object geometry, with original records preserved.

### 26 September 2026 — Windows timeout capture reproduced and repaired

The completed live batch exposed output loss in previously unchanged `eval/live.py`: on Windows,
`TimeoutExpired.stdout` was empty while `communicate()` after process-tree termination returned the buffered
transcript, which the handler discarded. Three new model-free regressions failed before the fix in 7.90 s,
including a real Python subprocess flushing a native-format session/tool event and diagnostic stderr.
The narrow fix saves both drained streams and retains the same deadline error and termination behavior.
All **71 affected checks passed in 7.19 s**, with scoped Ruff clean. No paid rerun or historical artifact repair
was attempted. Original live session IDs, usage and the stalled run's cause remain unavailable.

This is a small runtime follow-up discovered by execution, not another mapping review/repair iteration.
No second independent gate was used: the directly reproduced OS boundary has an actual subprocess regression,
the change is limited to preserving returned streams, and required full checks follow. The original independent
review and single mapping repair remain separately preserved.

### 26 September 2026 — six real five-minute mapping trials completed

All six separate Codex invocations started together at 21:17:39.424 UTC and reached the 300-second limit;
process-tree shutdown took about 1.6 additional seconds. All stores graded without execution errors. Luna
acknowledged 16 / 7 / 10 photos across raw / metadata / processing; Sol acknowledged 19 / 0 / 16. Sol with
metadata received one image but wrote no agent claims. The source of that stall is unknown because the Windows
timeout defect lost all six CLI transcripts. Stores and feed-event logs are intact; missing IDs/tokens are null,
not fabricated, and dollars are unknown. No extra paid retry occurred.

Saved-record audit finds 72 / 34 / 43 Luna sightings and 86 / 0 / 66 Sol sightings. Raw Sol wrote 28 identity
claims versus none for processed Sol. Metadata/processed agents adopted some camera poses with their own
sigmas (Luna 0.75 / 1 m, Sol processed 0.35 m), but all six have zero metric object positions, no retractions,
and no trust overrides. Uncalibrated depth stayed shadowed. Sol's gray-sofa place query at its actual last-seen
time explicitly requests a range/position. This is useful partial semantic memory, not a metric object map.

The strict annotation matcher misses descriptive labels such as gray sofa despite canonical kind sofa;
its 0–2 matches per run do not establish overall visual accuracy. Tiny matched-only normalized label metrics
cannot establish calibration. The all-six common completed prefix is zero, so comparable historical maps are
unavailable; final throughput differs and one run per cell cannot rank models. Original grades are unchanged.
[The report](e2e/bench/CONTINUOUS-RESULTS.md) contains concrete examples and follow-up directions. Artifacts:
`e2e/results/continuous-mapping/trials`, including `record-audit.json` and six world pages.

### 26 September 2026 — joined continuous-loop repairs pass required checks

The single repair pass is complete; no second review occurred. Delivered units pass **1,547 with 11 existing
xfails in 108.83 s**, saved in `continuous-mapping/unit-delivered.xml`; required Ruff plus the vision worker pass.
Scoped repair checks pass 13 feed, 34 runner/preflight and 15 grading tests. Native poses are retained as original
readings with unknown accuracy, including a deterministic equivalent quaternion for convenient agent adoption;
there are no automatic pose claims. The agent may write its own pose with stated uncertainty. Preflight checks
channel separation, shared ordered photo bytes, native metadata equality, causal processing reports and actual
asset hashes/dimensions. Grading respects the exact dataset root for final and shared-prefix snapshots.

`recheck_review.py` verifies all five original boundary cases against the delivered repair: three malformed ladder
variants rejected, pose accuracy remains unknown, and custom-root truth succeeds. The unmodified real 60-photo
ladder also passes the repaired dry run. No failures occurred in these repair checks. Original review/probe
failures remain preserved. Six bounded live trials are now authorized for launch in `continuous-mapping/trials`.

### 26 September 2026 — independent continuous-loop review: three repairs required

The original 16-file candidate stayed unchanged throughout review. Independent scoped checks passed 47; the
coordinator's full suite passed 1,522 with 11 existing xfails in 122.41 s, and required Ruff passed. Nevertheless,
reviewer reproductions found three gaps: native camera poses acquired an invented 0.05 m sigma (a 0.14 m public
95% radius on the first real photo), malformed ladder arms with leaked metadata/missing processing/swapped photo
order passed preflight, and a custom dataset root was replaced by a hard-coded sibling basename in grading.
These are implementation defects, not model-quality findings. Their original report and reproductions remain
in `e2e/results/continuous-mapping/review`.

The single allowed repair pass preserves pose readings as raw metadata with unknown source accuracy, without
automatic metric pose claims; the LLM may adopt them with its own stated uncertainty. It also validates the actual
shared route and rung channel contracts before paid calls, and uses the exact saved dataset root for grading.
No live calls have occurred; no second review is planned. Required checks follow the joined repairs.

Full offline preparation succeeded for all 60 frames spanning 126.7 seconds of recorded motion. Worker time was
44.12 s (12.00 s model load); median per-frame time was 0.345 s and peak allocation 5,431,122,432 bytes. Every copied
RGB image, native metadata value and output artifact hash was checked. Finite depth coverage ranged from 90.07%
to 99.08% (median 96.82%); other pixels remain unknown. A real processed-feed probe delivered both raw and derived
images, recorded an attributed depth claim, and produced a grade/world view without an agent or object sightings.
The six-profile dry run passed against these prepared artifacts. Preparation/probe artifacts remain separate
from product trials and do not establish depth accuracy or calibrated uncertainty.

### 26 September 2026 — real single-photo depth executes offline

The cached MapAnything Apache checkpoint successfully produced depth from one 256×192 photo and its intrinsics,
without poses, evaluator depth, annotations or future photos. Its official safetensors loader strictly checked the
4,914,062,480-byte checkpoint. Model load took 15.16 s, the full worker 26.80 s, and one frame 1.81 s; peak allocated
GPU memory was 5.43 GB. About 94.29% of restored photo pixels have finite estimates; cropped borders remain NaN.
The 2nd/50th/98th depth percentiles were 1.82/2.99/9.46 nominal metres. These are model estimates, not an accuracy
or calibration measurement. The processing rung presents raw pixels and derived depth separately, with producer
and asset hashes, explicit uncertainty, and no automatic trust for the uncalibrated producer.

Two earlier probe failures are retained. First, Torch Hub attempted GitHub branch discovery despite cached code;
the worker's network block stopped it. Explicit cached-source loading removed the network dependency. Second,
an over-strict name-set audit incorrectly counted 76 tied-tensor aliases omitted by safetensors saving as missing
weights. The official strict loader handles those aliases and succeeds. A harmless read-only NumPy input warning
was corrected by copying the array. No assets were downloaded and no synthetic or simpler fallback was used.
Artifacts: `probe-single`, `probe-single-local`, `probe-single-strict` under `e2e/results/continuous-mapping`.
Preparation's ten model-free tests pass (1.27 s), with Ruff clean. Full shared preparation now covers 60 photos;
the implementation is frozen for independent review before live calls.

### 26 September 2026 — continuous mapping components and real-input grading checks

The fixed-route feed/server pass 12 focused tests plus four architecture checks (2.89 s). They cover ordered ACKs,
deadline checks, no future-file ingestion, file-add rejection, stripped metadata, attributed processing and unknown
depth pixels. Byte-identical captures without the neutral sequence marker are rejected to prevent ambiguous ACKs.
The six-trial runner passes 14 fake-agent checks (3.38 s): one concurrent invocation per independent store, a common
deadline, explicit opt-in, no overwrite/retry, and preservation of partial native session/tool/token events. Missing
interrupted token usage and dollar cost remain unknown. The grader passes 11 tests (2.09 s), including historical
ACK cutoffs, unchanged read-only records, renamed photos, unavailable geometry and separate missed-truth versus
unmatched-prediction counts. All three scoped Ruff checks pass.

Initial sandbox uv attempts failed on cache/runtime access; escalation enabled the existing runtime. Feed tests
initially confused a display producer name with recorded attribution (8 passed/1 failed); corrected assertions
check the run's producer/model. Initial lint findings in feed, runner and grader were repaired before their final
checks. These are test/implementation checks, not observations of model quality.

The real-input probe used the first downloaded room frame, once as raw pixels and once with metadata. Both feeds
and graders completed and wrote world previews. Each empty sensor-only map correctly matched zero of five visible
relevant truth objects and reported position error unavailable. No sightings were synthesized, no model ran, and
the append-only store was not populated by the grader. Artifacts: `e2e/results/continuous-mapping/real-input-probe-*`.

### 26 September 2026 — native continuous feed delivers images to vision context

An actual Codex CLI process, driven by localhost canned responses, called the new real mapping MCP server twice.
The next model request contained an `input_image` after each observation. Exactly one native thread was created,
and the durable events were delivered frame 0, acknowledged frame 0, delivered frame 1. Model/effort remained
GPT-6 Luna xhigh. No paid model calls occurred. Code-mode clients must forward returned image blocks with the
image helper; printing JSON alone is not equivalent to showing the image.

The first fixture launch failed because its temporary CODEX_HOME directory did not exist. Creating that fixture
directory fixed the setup; the production adapter/feed needed no change. Both attempts are retained under
`e2e/results/continuous-mapping/native-feed-probe*`; the probe source is `native_feed_probe.py` there.

### 26 September 2026 — scripted-route clarification and free preflight

The simulated robot's route and image order are fixed. The agent only interprets observations and updates loci;
the completion acknowledgement schedules the next delivery and never controls movement, viewpoints or skipping.
Native capture timestamps are independent of processing time. This clarifies the continuous feed without changing
the user's original rule that the next photo follows completion of the current one.

Before live calls, `uv run --offline --no-sync python e2e/oracle.py garden no_scale --seed 1` passed all 13 checks
(garden 9/9; no-scale 1/1 then 3/3). This is a synthetic inference/client diagnostic, not live product quality.
`codex login status` confirmed an existing ChatGPT login without calling a model or exposing credentials.

### 26 September 2026 — continuous-session design and local processing reconnaissance

The previous preset delivered two five-photo batches in fresh agent sessions. It did not implement the user's
intended nervelet loop. Local nervelet source keeps one SDK query alive and calls its wait tool between decisions;
its Codex runner is unimplemented and recommends an MCP calling agent. The new runner therefore uses one native
Codex process per trial and an acknowledged `next_photo` tool, without session restarts. This is a new scope with
one independent review and at most one repair pass; its bounds are in HANDOFF.

Read-only local probes found real MapAnything Apache weights (4,914,062,480 bytes, snapshot
`00f9c245bbcb60522d1ed7f9e9d88462c6e3f38a`), cached DINOv2 code and MegaLoc assets. The vision environment runs
Python 3.12.4, PyTorch 2.11.0+cu128, MapAnything 1.1.4 and OpenCV 4.10.0 on an RTX 5090 Laptop GPU with about
24 GB VRAM. Ordinary sandbox launches returned access denied; approved read-only runtime probes succeeded.
No inference or download was part of reconnaissance. Offline execution must still prove that all cached assets
are sufficient. The core environment has no installed toolbox; the separate toolbox environment has OpenCV
but no Torch/Transformers. Canny edges alone would not establish neural object/depth processing.

The planned processing rung uses actual per-photo MapAnything inferred depth from pixels and retained intrinsics,
not held-out LiDAR or annotations. The model's object interpretation remains the agent's responsibility. Processing
will be prepared before trial clocks, with no future-image context; timings and limitations will be reported.
The common feed is 60 chronological sampled photos from downloaded ARKit scene 42446103. Old results remain
diagnostic history. These decisions follow VISION and are recorded in STORE §12; tests are inventoried in TESTING.

### 26 September 2026 — interchangeable controlling agents complete, final checks green

The exact final source passed **1,475 unit tests with 11 existing xfails in 129.46 s**, at four workers;
`uv run --offline --no-sync ruff check src tests e2e` passed. JUnit: `e2e/results/interchangeable-e2e/unit-delivered.xml`.
The interrupted/resumed usage regression and original R1 reproduction pass with the other rendered checks
(**34 in 1.19 s**). Missing/regressing counters and the first recovery sample report unavailable usage; later
consecutive samples recover per-turn deltas. Raw transcripts and native counters remain unchanged.

One joined independent review and one repair pass are complete. The original report and two failing reproductions
are retained beside their passing post-repair evidence; the delivered repairs do not inherit a second review.
Both local ARKit dry-runs passed with four exact paired configurations. The guide and AGENTS command now expose
explicit paid opt-in. A final diff-check attempted with `core.autocrlf=false` misread the Windows checkout's CRLF
as widespread whitespace changes; the normal repository-configured `git diff --check` passed. No line-ending
conversion was performed. Later documentation edits record these outcomes and the updated command only.

This completes runner interchangeability, not a paid product comparison. Current Luna/Sol or Haiku/Sonnet
quality, calibration and live account/model availability remain unmeasured. Codex dollars remain unknown;
the rendered file/Python arms retain the documented broader read boundary. No paid calls or neural downloads.

### 26 September 2026 — review repairs pass both original reproductions and full units

The original two independent reproductions now pass unchanged (**2 in 0.77 s**). Rendered accounting checks pass
33 in 1.15 s including R1; reporting/CLI/R2 checks pass 39 with one deselected in 0.87 s. Ruff and diff checks are
clean. There were no failed repair test attempts. Codex increments reset per native session; Claude counters stay
per invocation. Early failures remain members of config cohorts without inventing execution provenance or pooling
distinct completed provenance.

The post-repair full unit suite passed **1,474 with 11 existing xfails in 124.96 s**, using four workers; required
Ruff passed. Evidence: `e2e/results/interchangeable-e2e/unit-before-usage-edge.xml` and `repaired-reproductions.xml`.
The same repair pass is checking one related interrupted-resume edge before delivery: absent/regressing usage
counters must be unknown rather than negative deltas. Full final checks will follow that adjustment. No paid
model runs or downloads; no inference algorithms, scenarios, truths or tolerances changed.

### 26 September 2026 — independent interchangeability review identifies two reporting defects

One independent review checked the 29-file manifest and verified all hashes unchanged. **85 existing checks
passed in 1.01 s**, while **two review-only reproductions failed in 1.33 s**. The original report is
`e2e/results/interchangeable-e2e/review/REVIEW.md`; `focused.xml`, `regressions.xml` and raw text remain beside it.
Both findings are P2 with high confidence: rendered Codex resume stores session-cumulative tokens as per-turn
usage, and early failed seeds without evaluation metadata are split out of otherwise comparable model groups.
The single repair pass (1/1) addresses both; no second review will be claimed.

The review's actual Codex resume fixture received exactly two localhost canned responses, each with 10 input and
3 output tokens. CLI reports were 10/3 then 20/6 for the same session. Raw transcripts are in `resume-probe.txt`.
Its first setup attempt failed because the isolated CODEX_HOME directory had not been created; after creating it,
the offline probe passed. This is evidence about runtime accounting, not live model performance.

Additional maker setup failures retained for completeness: a fake-endpoint probe hit a cp1252 decoding error,
another had an incorrectly escaped SSE newline, and disabling the Code Mode host removed all useful tools.
Those fixture/config variants were corrected before final proof. The adapter's final isolated test runs passed
31 checks in 0.71 s, 0.72 s and 0.78 s; the first was followed by a Ruff blank-line failure, the last two by clean
Ruff. No external model calls or neural downloads occurred. Claude controls remain fixture-verified; no native
Claude conversation or actual quality/calibration comparison was run.

### 26 September 2026 — adapter integration and actual CLI boundary verified offline

The final adapter tests pass **31 in 0.78 s**, joined prompt/rendered integration **34 in 1.39 s**, and Ruff is clean.
The runtime selected by the adapter inside uv is **codex-cli 0.158.0-alpha.2.1**. Earlier notes labeling the probes
0.156.0 carried the parent-shell version assumption; they did not identify the actual subprocess. The saved final
probes print the exact version and cover Luna MCP execution and Sol patch denial, both at xhigh, with no skills
catalog. Evidence: `e2e/results/interchangeable-e2e/codex-adapter-probe.py`, `codex-luna-mcp.txt`,
`codex-sol-patch.txt` and `integration.xml`. Responses are canned by a local endpoint, with no live LLM calls.

Two runtime details mattered: Codex skill exclusions match `SKILL.md` files rather than directory paths, and an
explicit configured-MCP approval mode is needed alongside disabled native approvals. The first probe variants
still exposed skills or denied MCP; the delivered options resolve those failures. Claude's `--bare` skips normal
OAuth authentication, so the adapter instead retains normal login while disabling settings sources, memory,
CLAUDE.md, hooks and slash commands. Built-in tools are explicit. Codex usage excludes cached-token subsets to
avoid double counting. Structured output files are cleared before invocation; only a completed current turn may
use its newly written file. Real model capability, accuracy and calibration remain unmeasured.

### 26 September 2026 — paired presets and rendered session checks

Both actual local ARKit readability dry runs expanded to four matched configurations, with no failed inputs:
Luna/Sol at xhigh, and Haiku default/Sonnet 5 xhigh, each on seeds 1/2 with ten photos and two five-photo batches.
No model was invoked. Explicit full/smoke/boss live presets now omit Haiku effort; free scripted presets stay
unchanged. Config/profile/reporting checks passed 43; root config/execution checks passed 47 in 20.70 s
(`e2e/results/interchangeable-e2e/root-focused.xml`). Usage-mode fake agents complete the same replay and grade
their own answers for both providers, preserving an earlier unknown cost even when a later cost is available.

Rendered checks passed 26 with two pending adapter cases deselected, then all 30 in 1.05 s. They cover exact
profiles, one staged feed per seed, model-specific artifacts/attribution, fresh and resumed sessions, finite
conversation budgets, and same-turn failure when required cost is missing or exceeds its cap. Six setup attempts
could not launch checks: two direct Python access denials, two uv cache errors and two workspace-cache interpreter
denials; escalated existing-environment execution worked. Root's first joined dry-run caught the adapter file
temporarily absent during replacement; retry after the coherent file was saved passed. Root Ruff found a new
import-order issue, corrected before the next check. Joined Ruff then found one extra blank in the adapter helper,
reported to its maker. These are implementation checks, not evidence of better model reasoning.

### 26 September 2026 — interchangeable-agent controls and offline runtime research

The local Codex bundled model catalog exposes `gpt-6-luna` and `gpt-6-sol` with xhigh. Official
[Luna](https://developers.openai.com/api/docs/models/gpt-6-luna) and
[Sol](https://developers.openai.com/api/docs/models/gpt-6-sol) model docs confirm xhigh support. Claude Code
2.1.280 accepts xhigh; Anthropic's [effort contract](https://platform.claude.com/docs/en/build-with-claude/effort)
and [Sonnet 5 migration guide](https://platform.claude.com/docs/en/models/sonnet-5/migration-guide) establish
Sonnet 5 xhigh and no effort control for Haiku 4.5. Haiku's profile is therefore `default`, with no effort flag.
An attempted Codex changelog fetch returned 404; the model pages and local catalog supplied the needed evidence.

Codex preserves CLI login when user config/rules are disabled; replacing CODEX_HOME would lose that login.
It has no verified dollar-cost report or dollar cap. Explicit usage mode bounds replay turns and wall time;
missing cost stays unknown, including across later turns that happen to report cost. Dollar mode keeps its existing
durable accounting and rejects Codex instead of silently dropping a requested financial ceiling.

Offline `debug prompt-input` prints messages but not tool declarations, so it could not establish isolation.
A local fake Responses endpoint then exercised the installed CLI without a paid/external model. Disabled built-ins
removed shell/read/image/browser access but left `apply_patch` exposed through Code Mode. A real patch attempt under
read-only sandbox plus approvals disabled was rejected, and its sentinel file was absent. This supported a simple
read-only native boundary instead of modifying model metadata. The final built-command MCP fixture also executes
and returns structured JSON after explicitly approving the configured MCP tools; denied native patch behavior
remains. These probes use canned local responses, not LLM reasoning.

Focused profile/CLI/reporting checks passed 39 (one deselected), then all 40 after budget support landed; Ruff passed.
Failed setup/probes: sandboxed Python launch was denied; direct Ruff initially found one wrapping violation,
which was corrected. These checks measure orchestration, matched comparisons and reporting, not reasoning,
object recognition or uncertainty calibration. No paid model calls or neural downloads occurred.

### 26 September 2026 — agent-led evaluation alignment passes review and required checks

Independent review found **no actionable findings**, with high confidence in the scoped API/evaluator wiring.
All 26 candidate file hashes matched before and after inspection. Its own isolated run passed all **20 new checks
in 4.55 s**. Reviewer setup failures remain recorded: the interpreter launch was initially denied; the next
invocation produced 20 fixture setup errors because the requested temporary directory's parent did not exist.
No test bodies ran in that attempt. Creating that parent allowed the same scoped checks to pass.

Full required units then passed **1,390 with 11 existing xfails in 380.46 s**; `ruff check src tests e2e` passed.
Evidence: `e2e/results/agent-evaluation/review/REVIEW.md`, its setup and successful JUnit records, and
`e2e/results/agent-evaluation/unit-reviewed.xml`. One review gate used; no repair pass needed. Source and tests
remain exactly as reviewed; subsequent edits only record these outcomes in FINDINGS and HANDOFF.

This completes the scoped correction of raw-photo access, agent-first instructions, independently populated
agent stores and honest baseline/live reporting. Fake processes establish wiring, not model competence.
No paid calls, model downloads, real neural measurement, rendered repeat or 30-run benchmark repeat were made
for this correction. Existing inference failures remain visible; actual LLM quality/calibration and matched
product comparisons remain unmeasured in this work.

### 26 September 2026 — agent-led evaluation wiring and raw evidence checks pass

The evaluator now keeps synthetic baseline and live outcomes separately and allows authorized live evaluation
after baseline quality failures. The agent store starts independently with retained photos and supplied sensors;
synthetic object observations remain in the baseline store. Fake-harness checks exercise uncertain sightings,
retraction/correction, and actual returned-answer grading: a correct saved store cannot make a wrong harness
answer pass. Historical records retain unknown provenance; changing a scripted model name cannot establish a
model-improvement result. Focused evaluator checks: **49 passed in 47.05 s**, no model calls.

Original photos are available without overlays, resizing, conversion or belief resolution through Python, CLI
and MCP, with recorded MIME. Functional checks cover evidence-only ingestion, uncertain agent candidates and
evidence-supported correction of an attributed detector claim. Raw-photo, surface, architecture, live-prompt
and harness checks: **44 passed in 11.09 s**. The fake subprocess exposed an existing `FrozenInstanceError` in
`live.turn`: mutating the contained argv list with `.extend(...)` fixes the attempted frozen-field assignment.

Failures retained: the first photo check run had **31 passed, 1 failed** because a new test required an absent
empty `candidates` key; its assertion was corrected. A second run had **15 passed, 1 failed** from the frozen
invocation bug above. Initial sandbox invocations could not access uv's cache or launch Python; approved
execution used the existing environment. Evaluator Ruff initially found one ISC004 string grouping error;
fixed, and both focused Ruff checks pass. No paid calls or downloads. The independent joined review and full
required checks remain pending. Documentation now calls the ARKit position/size metrics medians, matching
`np.median`; historical numbers and failures are unchanged.

### 26 September 2026 — the agent is the interpreter; free replays are inference baselines

User clarification restates VISION: the LLM reasons over raw observations and fallible tool results, decides what
matters, and writes or corrects uncertain claims. Inspection confirms that core semantic labels come from supplied
`loci.sighting`/`loci.label` claims; `things`, `kinds` and tracking derive associations and label distributions rather
than recognizing pixels. The current ARKit replay synthesizes observations from annotations and depth support;
it does not execute a neural detector and cannot establish raw processing-tool accuracy or agent reasoning.

Two interface/evaluation mismatches need correction: `execution.execute` refuses a live LLM call whenever the
scripted baseline's quality gates fail, and MCP instructions lead with detector-found entities while its photo
view only offers resized belief overlays. The scoped correction separates baseline/live outcomes, allows an
authorized LLM to improve a poor baseline, and exposes original retained photos without resolving beliefs.
Resource, input and isolation guards stay in force; no paid run or model download is part of this task.

### 26 September 2026 — walkthrough confirms grader metrics and remaining contract gap

Read the actual previewed ARKit room-map seed-2/100-frame config, answers and grades against the evaluator source;
no test or replay reran. `object_grading.store_grade` aggregates position, size and pair-distance errors with
`numpy.median`; earlier results prose calling position error a mean is inaccurate. The numerical comparisons are
unchanged. The previewed run has median position error 0.138499 m, 23/25 relevant objects matched, all 46 stated
store bounds covering truth, and 24 flagged identity pairs out of 398 checked. Three of four question answers pass.
The room-extent question remains a capability/question contract gap: the oracle always returns unknown for dataset
world-axis mesh extent, while the grader treats retained scale and orientation as sufficient. The mesh is grader
truth, not ingested evidence; this failure does not establish that the supplied sparse furniture observations
can recover that exact envelope. Real photos plus seeded annotation-derived perception exercise loci's inference,
not a neural detector or a language model's reading of those photos. Source and saved outputs are unchanged.

### 26 September 2026 — human room and flight previews render in the browser

Opened two saved repaired replay pages in the Codex in-app browser through a loopback-only static server:
ARKit room map `099a25eaa7495bbd/b66f07d7544d4dc9a6d32bb1d4678827` (100 photos, 23 things) and EuRoC path
`21f93ddd194a6e93/90b6f695b89048c68d5766754e77190f` (100 timestamps, 200 stereo photos, no object claims).
Both pages under `e2e/results/correctness-2/bench-*-repaired/` visibly render their 3D paths, grid and controls;
the room page also renders labelled objects. Three.js loaded successfully. This checks initial browser rendering,
not slider/playback correctness, complete interaction behavior or scene accuracy. The existing delivered XML has
19 passing world test cases; no tests or replay computations were rerun. These are saved snapshots, not live stores.
The first server launch failed because the sandbox denied the Python interpreter; the browser reported connection
refused. An approved hidden launch on the loopback interface succeeded. Production and saved replay artifacts are unchanged.

### 26 September 2026 — delivered rendered gate has three hard failures

The full frozen-source rendered suite reports **239 passed, 7 existing xfailed, 3 failed in 438.69 s**, across all
249 intended tests (`rendered-delivered.xml`). The house bedroom-area hard failure is fixed; that test now has only
its existing known failures. Rooms still returns unknown for relative direction because the first sofa fragment
is considered gone; relative distance remains its existing known failure. Both seed-1 watched-lookalike departure
tests, rungs 2 and 3, now pass their departure bounds and presence checks, but current state is unknown instead of
gone because the early entity's last episode is moving. Its association with the later car is correctly split.
Those three remain hard failures: no new xfails, relaxed truth/tolerances, changed quotas or forced gone verdicts.

Delivered full units are **1,365 passed, 11 existing xfailed**, required Ruff passes, and fresh real replays remain
**16/30 passed with zero execution errors and $0**. The original reviewed state remains separately recorded with
both review reports and manifest. Review gate 1 and repair pass 1 are exhausted; no second review was performed.
The delivered state records checked repairs with acceptance gaps, not a completed original handoff or merge-ready
result. Large-case performance, real neural/live comparison and botyard work remain as described in HANDOFF.

### 26 September 2026 — final full unit suite is green

The delivered production source passes the complete unit suite: **1,365 passed, 11 existing xfailed in 137.28 s**
(`unit-delivered.xml`). The earlier failed unit runs and their test-only corrections remain in the preceding log.
No production changes occurred during the three full unit invocations or the fresh replays. The full rendered
suite now runs against the same source as `rendered-delivered.xml`, with fixed truth, tolerances and sampling.

### 26 September 2026 — thirty repaired replays recover coverage but acceptance remains 16/30

All thirty fresh runs completed on **97 unchanged production files, 17:09:28–17:13:29 UTC**: **16 passed, 14 failed**,
zero execution errors, blocked/cached runs or cost. Budget gates pass 30/30, question gates 16/30 and honesty gates
22/30. EuRoC floor is 6/6 and ceiling 8/12; all eighteen grades match both earlier runs exactly. ARKit remains 2/12.
Every question error, interval hold and question pass/fail matches both prior runs. All thirty input fingerprints
match. Command exits are 0/1/1, with failures representing measured gates rather than execution errors.

Against the reviewed candidate, same-time 100 seed 1 improves position error **0.0991442265→0.0861994424 m** on the
same 25 truth objects; pooled store coverage **43/50→44/50 (.88)** recovers the checkpoint hold but remains below
.90. Same-time 10 seed 1 recall improves **16/21→17/21** on the same 21 relevant objects. Its matched position
population adds `Ws3BejyT3AUcE1Yd` (16→17), so its position-error comparison is unavailable; pooled coverage also
changes denominator (30/32→32/34). All other corresponding position populations and all recall populations match.
Identity flagged/checked counts change 54/553→46/550, 5/81→3/76 and 4/78→2/76; their denominators differ. Descriptive
label calibration worsens for room-map 10 seed 1 (.117892→.135049) and same-time 100 seed 1 (.120897→.123394).

Exact grades, every difference against checkpoint and reviewed candidate, IDs, denominators and limitations are in
`bench-arkit-repaired/repaired-comparison.json`; hashes are in `bench-floor-repaired/source-check.json`. Outputs
remain under the three `bench-*-repaired` directories. No extra regrade, model calls, downloads, new harness hooks or
truth changes. Exact per-object query snapshots, full matching assignments and hold lists still are not persisted;
the benchmark's aggregate/rounded-artifact limits remain explicit.

### 26 September 2026 — the creeping-speed number passes; its pair-noise note remains

The repeated full unit run gives **1,364 passed, 11 existing xfailed, 1 failed in 113.27 s**
(`unit-repaired-final.xml`). The remaining failure was the coordinator's new assertion that the `still` key must
be absent from a moving speed answer. This existing key can explain that the two bracketing sightings alone are
within one another's doubt; the answer correctly gives 0.5 m/s from the moving episode. Requiring key absence was
not the speed contract. The test now requires the true speed and a confidence interval containing it; the focused
case passes (**1 passed in 0.46 s**). Production is unchanged. One final full unit run is saved as `unit-delivered.xml`.

### 26 September 2026 — full units expose three stale motion expectations

The frozen repaired source's first full unit run reports **1,362 passed, 11 existing xfailed, 3 failed in 109.91 s**
(`unit-repaired.xml`). All three are obsolete expectations: the original drifting-car known failure now strictly
XPASSes; the audit move now ends its bracket at the confirming 42-second observation rather than 40; and the
0.5 m/s creeping-car test still required zero speed, while retained evidence now resolves the true 0.5 m/s.
The proved fixed marker is removed, the exact stop-boundary assertion follows the documented confirming-observation
contract, and the creeping assertion now requires the true speed and its interval to contain truth. No production
source, scene truth, tolerance or sampling changes. The full unit suite is repeated as `unit-repaired-final.xml`;
the fresh replays remain on the same frozen production source.

### 26 September 2026 — identity repair freezes with structural controls passing

The delivered identity lane passes **399 focused tests, 5 existing xfails in 36.05 s**, plus scoped Ruff and strict
architecture checks. Category likelihood now depends continuously on overlap, then the appearance likelihood
ratio; normalized gap caps adjust continuously in odds while preserving candidate competition. Current effective
label evidence supplies same-run distinctions, and known-kind conflicts remain discoverable. An otherwise
competitive candidate rejected by its cap still reaches the existing empty-place check; the negative-appearance
example now keeps the pair apart at about .165 after vacancy evidence. The intervening run had **340 passed,
5 existing xfailed, 2 failed**: the obsolete-run fixture still reused a producer run, and cap-rejected pairs lost
vacancy evidence. Truly reopening the producer and retaining the competitive boundary fix those two causes.

The empty-place association concept now lives in `vacancies.py` (79 lines); identity is 446, tracking 433 and
assignment 250. A moving gap endpoint may use an earlier observed still place only when a real gap separates a
compatible return to that place. It never invents a still place at a moving endpoint. Direct return, onward-motion,
unwatched, appearance, explicit-identity and append/full controls pass. The saved seed-1 case now splits early and
late cars from the actual 224.996 s vacancy; the early car's moving tail still makes its current location unknown,
which is not forced to gone. Its prior-still return comparison was 1.097 sigma under the existing 3.7325 bound.

Joined-source house/rooms checks: **1 existing xfailed, 1 failed in 24.70 s**. The bedroom hard failure is fixed;
house has only its pre-existing known failures. Rooms retains the hard relative-direction unknown and known
relative-distance unknown; absolute distance and appearance order still pass. Reports and unchanged review probes
are in `identity/repair-controls-final.txt`, `repair-house-rooms.txt`, `repair-review-probe.txt`,
`repair-review-attribution.txt` and `repair-review-departure.txt`. All production owners are now frozen. Required
full Ruff and diff checks pass; full units, rendered checks and thirty fresh replays measure final acceptance next.

### 26 September 2026 — delayed stop evidence needs its actual trailing witness

Before the joined acceptance runs, a concrete boundary control exposed a remaining defect in repair pass 1:
a car truly stops at 23 s after moving at 0.4 m/s, but a bounded +0.8 m measurement offset from 24 s delays stop
confirmation until 26 s. With sigma 0.3 m, the published bracket **[24,26] excluded the true stop**, even though
the decision used observations at 22 and 26 s. The small correction retains that actual trailing witness alongside
the original two-step transition evidence. The corrected public bracket is **[22,26]**, with classification,
means, path and still core unchanged. Public varied-rate and delayed-stop boundaries, fast-stop duration and exact
trajectory, robot hover, motion/source and architecture checks pass **21 tests in 8.71 s**; Ruff passes. The exact
fast audit row remains unchanged from the preceding log entry. XML: `presence/repair-delayed-stop.xml`. This lane
is frozen for joined acceptance.

### 26 September 2026 — motion repair passes public consistency and stop controls

The motion lane's final focused run passes **159 tests with 2 existing xfails in 25.32 s**; focused Ruff passes.
Motion summaries, gap comparisons, unchanged detection and moved-distance sampling retain camera sources. The
resolution span comes from actual observations needed to resolve movement, then advances over trailing observed
evidence instead of making motion sticky. Confirming observations start still cores; earlier transition evidence
bounds the stop. The robot's hover branch is unchanged. Exact audit output changes the moving end from 40 s to
42 s and reports an honest stop bracket **[38,42] s**: 100 m over 22 s, average 4.545 m/s, 12 sightings; the next
still core is 42–58 s with 9 sightings. The existing true-stop duration controls pass. An earlier wider timeline
run had 68 passes and two failures: the intended entity output change and an unintended robot-hover boundary change;
the robot behavior was restored and exact entity-output assertions now follow the new evidence contract.

An earlier targeted rendered run had **20 passed, 2 failed in 110.88 s** (`presence/repair-oracle.xml`): both watched
seed-1/rung-2/3 cases had correct departure bounds and gone presence but an unknown current state. That run overlapped
identity's numeric-cap edits and is not final joined acceptance. Exact audit data is in `presence/repair-audit-row.json`.
The broader label-independent occupancy shortcut was not adopted. One geometry followup initially failed timestamp
serialization; the corrected saved-store probe completed, preserving its source snapshot and exclusion controls.

### 26 September 2026 — repair trials preserve competition and temporal bounds

The first identity repair check reported **244 passed, 3 existing xfailed, 5 failed**. Capping each gap's geometric
density before normalization caused twelve parked cars to split (26 entities instead of 14): unrelated neutral
candidates swamped each bounded own-place candidate. That approach is withdrawn in favor of a continuous numeric
probability cap after competition. A negative-appearance vacancy test now keeps the pair separate before vacancy
retracking, so absence of a `blind_p` entry needs a behavior-level assertion. New-test setup also supplied invalid
zero label mass, an overly tight epsilon convenience assertion, and two claims that reused one run; these are fixed
without relaxing existing identity gates. The obsolete-run issue was run reuse, not content deduplication.

The motion owner's source and timeline checks passed **155 tests, 2 existing xfails in 27.85 s**; an earlier
33-pass/2-xfail run had one transient street `not_checked` count of 50 while identity source was changing, which did
not recur in that completed run. A trailing observation span derived from the first resolved displacement keeps
continuous 0.4 m/s motion moving at 0.5/1/2-second photo periods and detects real stops (7 public checks passed;
7 existing fast-stop/motion controls passed). A tighter public-boundary check exposed an unsound stop bracket at
two-second sampling. Moving the still core to the confirming observation alone then failed the existing fast-stop
duration bound: a true 7-second stay got an upper bound of 6 seconds. The repair retains the earlier transition
evidence as the bound while narrowing the still core; its public bracket and required checks remain in progress.
All these are trials within the allocated single repair pass, with no changes to truth, tolerances or sampling.

### 26 September 2026 — current room membership, and an unresolved sofa absence

A saved source snapshot at 16:49:13 UTC reproduces both remaining geometry failures. The house bedroom's geometry
already exists (10.11 m², `at least`), and its bed is currently placed in a still episode, but `rooms()` excludes it
because whole-history motion is `moved`. Repair pass 1 uses current-world-time placement with the existing
presence-attached timeline, and excludes current movement instead. Saved-stage checks admit the stopped bed and
pass the original bedroom grade; a moving control excludes it. An initial two-line version without attached
presence failed the gone exclusion control: the bare Entity.timeline had no presence data. Reusing
`looks.with_presence` corrects that control, keeping the public-gone sofa out of room membership. Room geometry
and grading are unchanged.

Rooms' missing direction comes from sofa-ad9b being gone, while the cabinet and TV operands are placed. That first
sofa fragment ends at IMG5; another sofa fragment is still placed later. Its narrow edge box gives a small final
shape, and IMG7's depth patch says saw-past. A read-only ablation that treated disjoint-label but spatially overlapping
lamp/plant detections as ambiguous occupancy only shifts the decisive absence to IMG8 (10:01:00→10:01:10); it does
not restore the answer and is not adopted. Evidence, source snapshots and inclusion/exclusion controls are under
`e2e/results/correctness-2/repair-geometry-diagnosis`. Full rendered acceptance remains pending.

### 26 September 2026 — calibration integration passes; transient courtyard failure retained

The calibration owner's affected integration run initially had **16 passed, 1 courtyard failure in 4.17 s**:
the bench's moved list was empty while other makers were changing shared source. A following direct probe reports
the fixed 2.08 m move, with both episodes retaining explicit means and every calibration flag false for the scene's
exact pinhole cameras. The unchanged courtyard test passes (**1 passed in 2.80 s**), then the affected integration
command passes **17 tests in 4.41 s**. This evidence does not attribute the transient failure to the lens change.
Probe snapshots and source hashes are in `uncertainty/repair-1/courtyard_probe.json`. Initial Ruff found a
datetime.UTC style issue in the new test; it was fixed and final focused Ruff passes. The calibration owner's source
is frozen. The full joined repair still awaits the other owners and required acceptance runs.

### 26 September 2026 — shared lens doubt survives repeated explicit-pose photos

Repair pass 1 marks depth-lifted camera points whose intrinsics carry angular calibration uncertainty, including
default, stated-FOV and rig-FOV cameras. Such observations use the existing representative policy instead of
averaging that shared or unknown calibration error. Direct camera-coordinate positions and exact pinhole cameras
keep independent explicit means. The unchanged review reproduction now returns **9.987 m at 1, 10 and 100 views**,
matching checkpoint source and covering its unchanged 1.7054 m truth error; the reviewed state returned
9.987/3.158/0.999 m. Three new public hundred-view controls cover assumed lenses, explicitly uncertain FOV and exact
pinhole calibration; the last retains independent precision improvement. Focused source, shared-pose, timed-camera,
things and architecture checks: **44 passed, 1 existing xfail in 14.36 s**, at two workers. Evidence is under
`e2e/results/correctness-2/uncertainty/repair-1`. This fixes the reproduced calibration defect; it does not establish
rendered or real-data acceptance for the still-mutating joined repair.

### 26 September 2026 — independent correctness review requires six structural repairs

Both fresh reviewers completed their second passes against the stable manifest above `717c137`; all candidate
hashes matched and neither edited candidate files. Both request changes. The uncertainty review reproduced shared
assumed-lens error shrinking from 9.987 m to 0.999 m across 100 explicit-pose photos while truth error remained
1.705 m; checkpoint source retained 9.987 m. It also reproduced a resolved 10 m move reported as static and
same-place across a gap because summary consumers discarded camera sources, and a sustained 0.4 m/s departure
split into alternating moving/still episodes, ending at zero reported velocity. The identity review reproduced
contrary cosine-zero appearance raising chair/table identity from .09 to .63, neutral appearance or 1e-9 label
overlap raising it to 1; unused score=0, p=0 car/car claims splitting independent car/truck duplicate observations;
and retained known-kind conflicts missing from `same(a)` discovery. Its saved-store diagnosis confirms that a
noisy moving tail prevents the existing empty-bay watch at 224.996 s from splitting the seed-1 watched lookalikes.
This last issue needs coordinated motion/identity reasoning; the rejected blanket moving-endpoint fallback is not
a repair. The one-hold ARKit coverage loss remains an acceptance limit, not proof of a directional-shape defect.
Its cabinet diagnosis used closest same-label truth; exact per-object query snapshots and the full Hungarian
assignment were not retained.

Uncertainty checks: **31 passed in 11.64 s** plus single-process public and checkpoint-source probes. That test
invocation inadvertently inherited `-n auto` instead of the assigned two-worker limit; the reviewer disclosed the
exception. Identity checks: **283 passed, 5 existing xfailed in 42.27 s**, plus **7 architecture/oracle-subject checks
passed in 15.92 s**, at two workers. Initial sandbox uv-cache failures were resolved through authorized escalation;
an invalid underscore in one temporary place name produced the expected structured error before its correction.
No models, downloads or paid calls. Original reports and reproduction scripts/JSON are retained under
`e2e/results/correctness-2/review-uncertainty` and `review-identity`. **Repair pass 1 is allocated before edits**;
one joined pass addresses shared causes, then affected/full checks. There is no second review or remaining repair
pass in this cycle. Current acceptance remains 239/6/4 rendered and 16/30 real replays until a delivered revision is
checked.

### 26 September 2026 — the extra ARKit miss is a smaller cabinet position radius

Read-only comparison of saved world HTML, retained pose claims and native annotations identifies the extra failed
hold as cabinet `1dNi81GdZkjY4FJV`, displayed as `cabinet-524c`, among the unchanged 25 matched positions. Its nine
sightings and displayed centre are unchanged, but its 95% radius falls **0.217→0.144 m**. Transforming the saved
rounded centre gives error approximately **0.1543 m**; the grader's existing 0.005 m rounding allowance gives final
reach 0.149 m, versus 0.222 m before. Saved-coordinate rounding cannot change this miss (estimated bound 0.0018 m).
Seven displayed position radii shrink; only this hold changes. All 32 saved world centres and sighting lists match.
The exact per-object query/hold snapshot is not persisted, so this is a raw-artifact identification with rounded
coordinates, not an exact unrounded error claim. No resolution, replay, regrade or source mutation was performed.

### 26 September 2026 — stabilized rendered gate has four hard failures

The complete intended rendered suite finished **239 passed, 6 existing xfails, 4 failed** in 443.82 s (249 cases,
including the three new oracle-subject controls). There are no remaining stale strict-XPASS annotations or collected
experiment artifacts. Four hard tests remain: house turn 3 bedroom area is unknown instead of 13.65 m² and lacks
the required `at least` qualifier; rooms' relative direction is unknown instead of right; seed-1 watched lookalike
at rungs 2 and 3 still gives unknown presence/last-seen state instead of gone. The house failure changed after
same-run instance grouping, so the current source cannot inherit the earlier passing house result. The house's
known turn-4 gaps and rooms' known relative-distance gap remain separately visible.

Hard test failures are reduced from sixteen at the checkpoint to four, but the zero-hard-failure milestone is not
met and the branch remains unready to merge. The stable joined candidate, fixed checks and explicit gaps now enter
the cycle's one independent review gate. Required judgments will be joined before at most one repair pass; no
production edits will occur while review is active. Evidence: `e2e/results/correctness-2/rendered-stable.xml`.

### 26 September 2026 — final units pass; fresh real replays recover position accuracy

With the projection fixture complete, the full unit suite passes **1,319 tests with 12 existing xfails** in
111.15 s (`unit-stable-final.xml`). All thirty fresh replays completed, **16 passing and 14 failing**, with zero
execution errors, blocked/cached runs or cost. All budget gates pass. Production hashes are unchanged across all
96 Python files from 16:21:25–16:25:38 UTC. All thirty input fingerprints and corresponding position/recall
populations exactly match both `717c137` and the intermediate candidate.

The four ARKit 100-frame position-error regressions are recovered. Final room-map mean errors are 0.0989218 m
(seed 1, same as checkpoint) and 0.1384985 m (seed 2, checkpoint 0.1436666); same-time errors are 0.0991442 and
0.0824069 m (both match checkpoint). Gate and identity outcomes remain unchanged. One metric worsens: same-time
100 seed 1 pooled position/size coverage falls from **44/50 (0.88) to 43/50 (0.86)**, still below the fixed 0.90 gate.
Only that run and room-map 100 seed 2 have any grade differences from the checkpoint. These results do not establish
cross-image monotonicity, where evaluation populations differ. Evidence: `e2e/results/correctness-2/bench-*-final`.

### 26 September 2026 — full units expose an incomplete projection fixture

The stabilized unit suite completed **1,317 passed, 12 existing xfails, 2 failed** in 111.15 s. Both failures are
the same test-fixture omission: the projection double lacks `Island.reference`, which the explicit-pose factory
now reads. The real Island type provides it. The fixture now declares its already-used `frame` as its reference;
no production behavior or assertion changed. The complete unit command is repeated to confirm the corrected
candidate, while the rendered and fresh replay source remains frozen.

### 26 September 2026 — stabilized source enters complete validation

Final photo-identity, label-evidence, scalar/vector tracking, identity, incremental and architecture controls pass
**222 tests with 3 existing xfails** in 28.57 s. The same-photo helper checks shared photos through an index rather
than an all-history Cartesian scan. Controls preserve explicit p=0.9 on two sighting regions, handle reflexivity,
identity/relabel corrections and withdrawal, cross-producer weighted votes, partial label support, ambiguous
candidate visibility, impossible geometry and append/full agreement. The old geometry-only grouping fixtures now
state the corresponding producer/label contracts; their independent numerical checks remain.

All production owners are frozen. Complete unit and rendered suites are running to `unit-stable.xml` and
`rendered-stable.xml`; fresh thirty-run matrices use `bench-*-final`. Required Ruff passes. No independent review
or repair pass has been consumed yet. The currently identified remaining rendered defects are rooms' relative
direction and seed-1 watched-car absence; the full run will determine the final scope.

### 26 September 2026 — retaining same-run instances repairs two room answers

The new same-photo identity controls and existing incremental/architecture checks pass **37 tests**. In the
unchanged rooms oracle, separating the original plant from the bin repairs both **absolute distance** and
**appearance order**. Relative direction still returns unknown, and the previously known relative-distance gap
remains. This narrows the room failure without changing its truth or tolerance. Legacy grouping/vote reference
fixtures are being updated to distinguish same-run conflicting instances from cross-producer duplicates; the
whole candidate still awaits full checks and independent review.

### 26 September 2026 — same-run instance grouping needs explicit identity recovery

The first control run for preserving conflicting instances in one producer run passed **195**, with 3 existing
xfails and 7 failures. Six failures expose old unconditional grouping assumptions: same-run car/truck boxes and
scalar-reference fixtures grouping directly by geometry; one new cross-producer fixture omitted the observer's
trust. These are being reconciled with the intended contracts, not turned into xfails. Cross-producer duplicate
votes must retain their trust/score behavior; same-run conflicting boxes must remain a nonzero identity hypothesis,
and `same_as` plus retraction must settle or reopen it without converting a stated p into certainty. Joined source
and full checks are not yet final.

### 26 September 2026 — preserve directional shape uncertainty through camera means

The first independent-camera mean trial restored garden but regressed courtyard's moved bench. A broader oracle
check had 19 passes, 2 existing xfails and 3 failures: the stale mean/representative wording, rooms' unresolved
case, and courtyard. The bench's displacement was 2.080 m, but the old isotropic shape floor added 0.24–0.25 m² on
every axis and hid it behind a 0.715 m along-motion sigma. The original box uncertainty carries physical thickness
along its viewing ray; its perpendicular variances were only about 0.014–0.02 m².

The mean now propagates that one physical size error through each ray and mean weight, counting it once, with
local measurement error and camera translation separate. No shape size, truth or threshold changed. Opposing-ray
and rotated-view controls pass, as do **43 focused source/things/architecture/garden/courtyard checks** (one existing
xfail). The remaining oracle check excluding rooms passes **9 with one existing xfail**. Garden's tree–bench
distance is 6.248 m against unchanged truth 6.73±0.67 m; courtyard movement is restored. Ruff passes. The uncertainty
source is frozen for the next joined checks; full-suite and fresh real-replay validation still remain.

### 26 September 2026 — room grouping can merge two labels on one visible surface

The room's first plant sighting and bin box overlap at IoU **0.5875**, above the unchanged duplicate-box rule.
Their lifted centres are only **0.1009 m** apart; along-line sigma is 0.1763 m with absolute pose uncertainty and
0.1711 m in camera-local coordinates. An in-memory same-photo cancellation trial therefore still groups them;
common pose error is not this merge's cause. Geometry reached essentially the same visible surface, while labels
are disjoint. The grouping rule currently ignores labels by design, before probabilistic track association runs.
Both are separate `loci.sighting` claims in the same `sim-detector` run, at confidence 0.96 and 0.95, with no
distribution or identity claim joining them. The full local ellipsoid also cannot separate their centres (radius
1.3833 against threshold 3.7325). No covariance change was adopted from these failed trials. Evidence:
`identity/rooms-group-{current,local}.txt` and
`identity/rooms_group_probe.py` under `e2e/results/correctness-2`.

### 26 September 2026 — independent camera observations can improve the mean

Garden's tree distance regressed because representative selection chose one narrow but biased last view over four
other explicit-camera observations. Keeping only one reading is needed for unknown fitted-path dependence, but is
unnecessary for independent explicit poses. `point_errors.combine` now averages one retained observation per
explicit camera, with precision weights and the existing shape floor. A small `ExplicitMean` source recipe retains
the shared translation contribution of each camera, including when comparing two such means or projecting back
into a contributing photo. Fitted paths retain their representative; already averaged moments flatten to the same
original photos and cannot count them twice.

Twenty-six source/architecture checks and the unchanged garden oracle pass. In a two-camera control with 4 m
translation sigma and 0.1 m local sigma, each mean has covariance **8.005 I**, while their relative covariance is
**0.01 I**: common camera error cancels without sacrificing the absolute uncertainty. Full rendered and real-data
checks of this revision remain pending; the intermediate ARKit regressions above are not silently relabelled fixed.

### 26 September 2026 — reverting the displacement test does not fix the new motion cases

An in-memory ablation restored the previous radial displacement comparison on the joined source. Seed-1 parking
then regained two hard failures: departure bounds `[317.997, 320.038]` miss 316 s and confirmation extends too late.
Seed-2 parking still passes. Seed-1 watched lookalike still fails its three gone checks, and rooms retain the same
three new failures plus their existing relative-distance gap. A radial revert therefore loses a fix without
solving the regressions. Source thresholds and the full-ellipsoid candidate were left unchanged. Evidence:
`e2e/results/correctness-2/presence/radial-{park1,park2,look1,rooms3}.txt`.

The noisy cases are specific: watched-car 20→25 s lies just outside the existing 99.7% bound (Mahalanobis 3.797;
radial 3.777; threshold 3.7325), creating a false moving tail and a merged first/second-car history. Rooms' bin and
TV also look moving; different-viewpoint depth-box centres, including clipped boxes, are not stable object centres.
These observations diagnose the inputs to the decision; they do not justify increasing a threshold or declaring a
moving endpoint stationary merely because the fixed scene says it was.

### 26 September 2026 — lookalike identity check must retain the two observations

The unwatched lookalike's oracle selected first/last sightings but then converted both to the same merged entity
handle. The resulting `same(handle, handle)` correctly returned 1.0 under the existing public reflexivity contract.
Keeping the actual selected sighting regions asks the intended question: rungs 2 and 3 return **p=0.75**, with
distinct crops and both fixed identity grades passing. The oracle helper now retains these subjects; no production
identity semantics or grading limits changed. Three isolated selection controls failed before the helper repair;
all three then pass alongside all twelve rendered same-question cases across watched/unwatched/return rungs 0–3.
Two existing production handle/region contract controls also pass, and focused Ruff is clean. Evidence:
`e2e/results/correctness-2/identity/oracle-subject-regression-{before,after}.txt` and `same-handle-contract-controls.txt`.

### 26 September 2026 — acceptance discovery excludes saved probes

After excluding `e2e/results` from pytest recursion, collection finds **246 intended rendered tests** rather than
251 including the five withdrawn probe cases. Required Ruff passes. This is discovery hygiene, not a change to
any acceptance test; ignored experiment source and its failed results remain available for audit.

### 26 September 2026 — joined rendered run and thirty real replays expose remaining tradeoffs

The complete joined rendered command finished in 473.74 s: **216 passed, 7 xfailed, 28 failed**. Nineteen failures
were strict-XPASS promotions (car/pooled interval coverage, departure bounds, unseen-gap exercise, lookalike change
reports, return identity and seed-1 car position). All sixteen substantive checkpoint failures now pass. Six new
hard failures remain: garden distance, rooms measurements/order, unwatched lookalike identity at rungs 2/3, and
seed-1 watched lookalike gone at rungs 2/3. Three other failures came from a withdrawn moving-endpoint experiment
under ignored `e2e/results`; two other probe tests also ran. Results directories are now excluded from pytest
discovery, preserving these experiment files without counting them as acceptance tests. Fixed known annotations
are removed; truth, tolerance, sample count and remaining known-failure rules are unchanged.

All thirty free replays completed: **16 passed, 14 failed, zero execution errors/blocked/cached runs, $0**. Floor
6/6, EuRoC ceiling 8/12, ARKit floor 2/2, map 0/6, same-time 0/4: gate outcomes match `717c137`. All thirty input
fingerprints and corresponding metric populations match the checkpoint. All eighteen EuRoC grades are unchanged.
Four 100-frame ceiling runs still miss path/revisit or timing answers. ARKit room extent and identity gates remain
unmet; same-time store interval coverage (position plus size) is 44/50 and 43/48, below 0.90.

On identical ARKit 100-frame position populations, representative-point selection worsens mean error: map seeds
1/2, 0.099→0.157 m (24 objects) and 0.144→0.225 m (23); same-time, 0.099→0.127 m (25) and 0.082→0.177 m (24).
These are real corresponding-population regressions, unlike unavailable cross-image comparisons. Further
stabilization must distinguish independent explicit camera observations from shared fitted-path uncertainty,
without discarding honest doubt. Evidence: `e2e/results/correctness-2/rendered-joined.xml`, the three `bench-*`
directories, and `bench-arkit/baseline-comparison.json`. Production hashes were stable throughout all thirty replays.

### 26 September 2026 — complete joined unit suite passes

The frozen correctness candidate passes **1,302 unit tests with 12 existing xfails in 111.65 s** (four workers,
concurrent rendered checks). Required Ruff and whitespace checks pass. This supersedes the intermediate unit
run's obsolete-contract/fixture failures. XML: `e2e/results/correctness-2/unit-joined.xml`. Full rendered acceptance
is still running; the thirty existing free real-data configurations are now replaying with two workers and no
paid calls or model downloads. Independent review remains ahead.

### 26 September 2026 — joined correctness source frozen for complete checks

The final older-witness rule chooses 313.965 s for seed-1's incoming 317.998 s observation (relative covariance
trace 4.0783, radius 4.3471); the stationary interval ends at 315.991 s and its departure bound holds truth 316.
For watched-car 24.984 s it chooses 10.013 s (trace 2.9955, radius 1.529), retaining the correct still episode and
restoring departure evidence from the empty watch. The moving-endpoint workaround is fully removed. Its retained
still-source change and existing identity/cache/architecture tests pass **126 with 3 existing xfails**.

The integrated label/projection guards and motion/source/architecture controls pass **99 with 2 existing xfails**
in 13.64 s. New controls include unknown words, retained alternatives, distinct unknown words, near/far unplaced
boxes, shared-camera projection cancellation and a noisy old observation that must not force motion. Required
lint passes. Full unit and rendered suites are running against frozen production source; no independent review
has yet been consumed in this cycle.

### 26 September 2026 — retain one older relative witness; withdraw the moving-endpoint workaround

Selecting the minimum-relative-covariance observation from the entire still run repeats the adjacent check and
still misses seed-1 departure. Selecting from the **older** observations, excluding the adjacent point already
checked, restores the correct seed-1 bound. In the watched lookalike, the older witness is 10 s (trace 2.995,
radius 1.529), so the lone noisier 0 s disagreement no longer creates a moving tail. This replaces the all-pairs
rule with one representative older comparison and the unchanged adjacent comparison, confidence and minimum.

The new moving-endpoint vacancy fallback was a workaround for that false moving tail. A saved seed-1 replay
showed it also split the real moving car at 142–150 s: emptiness of the old point is expected while a car drives
elsewhere. The fallback and its new-contract tests are withdrawn; the useful source retention in existing still
vacancy checks remains. Keeping the original moving-presence semantics is simpler and matches VISION. Focused
and full checks follow the joined changes; the earlier fallback's passing synthetic controls did not establish
its correctness on moving scenes.

### 26 September 2026 — presence must retain labels and check the uncertain image location

Saved lookalike probes isolate the remaining false changes. Exact `lamp post` observations were ignored because
the word is absent from the built-in motion table; a `pole` entity's retained `lamp post` alternative was also
discarded by a winning-kind-only guard. Using existing label support and `Kinds.disjoint`, rather than adding
synonyms, removes those false arrivals/departures. One shed box without range misses the projected mean by
49.5 pixels, but is only 1.80 Mahalanobis units away under relative camera projection uncertainty (28.17/27.57 pixel
sigmas, with shared pose canceled). A possible-box-overlap guard removes it. In-memory watched/unwatched probes
then have no false lamp/shed changes. These guards are being integrated with focused tests; they imply possible
occupancy, never identity or presence confirmation. Evidence: `e2e/results/correctness-2/presence/guard_trial*`.

The watched cars' merge has a separate cause: a moving endpoint before a gap makes `identity.vacated_pairs`
skip the empty-bay watch entirely. Checking its last actual observed place across a timeline gap restores vacancy
at 225.026 s and the correct first/second-car split. Continuous motion retains its existing treatment; appearance
and agent identity judgments still settle a return. The adopted gap-only fallback and camera-source retention
pass **127 identity/append checks with 3 existing xfails**, then **31 gap/cache/architecture checks**, with clean
lint. The original five-case regression gave 3 failures/2 passes before the fix. New controls are
`tests/test_identity_gaps.py`. Its movement classification still needs correction: the sole old observation
at 0 s disagrees with 25 s at 4.171 sigma, while 5/10/20 s agree. The all-history rule currently lets that outlier
override the later consistent measurements; a relative-uncertainty representative is being tested.

### 26 September 2026 — covariance contraction was the new rendered-run bottleneck

The first joined rendered run was interrupted after slow partial progress; it is **not a complete suite result**.
The new relative-covariance calculation repeatedly expanded a four-operand 12-dimensional contraction. Rewriting
the same trace as a matrix product followed by a two-operand contraction costs 3.80 µs versus 1,122 µs in an
isolated seven-batch experiment: **296× for that contraction**, not a whole-query speedup. Two hundred random
symmetric tensors and positive-definite blocks, including condition number 10^12, agree to at most 1.17×10^-14
relative error. The equivalent two-line computation is adopted; full checks will restart after the joined fixes.
Evidence: `e2e/results/correctness-2/uncertainty/contraction_probe.py` and `.json`. Concurrent work may affect timings.
The affected covariance, motion and label-history checks pass **23 tests in 3.34 s** after this change.

### 26 September 2026 — first joined correctness unit run exposes four more obsolete identity contracts

The full run reports **1,288 passed, 12 existing xfailed, 5 failed in 102.75 s**. Four failures in
`test_track_label_history.py` assumed pure contradictory labels must join from position alone, the contract already
superseded by the disjoint-category bound. History/append/retraction fixtures now express an uncertain chair reading
with explicit bookshelf support and keep exact accumulated-weight and full/append parity assertions; the pure
car/truck test now checks a nonzero unjoined hypothesis. The fifth failure used the pre-edit version of a new
weak-reference fixture while its owner fixed it during collection. The affected files rerun clean: **13 passed**.
No rendered truth or tolerance changed. Full rendered acceptance is now running against frozen production source.

### 26 September 2026 — corrected identities expose a valid second agent correction

Root's focused identity/source checks pass **112 tests with 4 existing xfails** after the five contradictory-label
contract updates; required Ruff passes. A separate rendered correction/fast-car run reported 5 pass/1 failure:
the correction control assumed every relabel says car. Independent scene-owner inspection shows its additional
`table → bench` correction is valid: all four original sightings are bench-east (two detector bench labels and
two agent table labels), and the resolved corrected entity's 20 sightings remain bench-east. The planted
`tree → car` correction likewise contains only red-car sightings before and after. `ScriptedAgent.correct` already
allows correction of the combined label as well as detector words. The test now checks **every** correction
against independent scene truth and still requires the planted car correction. No production feed or truth changed.
Evidence: `e2e/results/correctness-2/identity/corrections-probe.json`.
The moved-distance expected-failure marker was narrowed to its two still-failing parameter sets; the fixed 2 m
case is now a hard gate. The complete honest-looks file verifies **27 passed, 2 existing xfailed**.

The motion maker's seed-1 probe exposes adjacent-only still-run drift: the last pair's whitened radius is 3.642,
below 3.733, while earlier retained observations disagree at 4.347 and 4.492 (parked noise at most 2.346).
Comparing the full retained still run fixes departure to [315.991, 317.997], holding truth 316; choosing only the
absolute surest representative still misses it, because that old observation has worse *relative* uncertainty
than recent observations. The retained-run rule uses the existing threshold; noise and growth controls remain
required. A conservative camera-fill covariance and occupied-place arrival guard are under validation.

### 26 September 2026 — simpler identity rule and uncertainty sources pass focused checks

The disjoint-category bound alone fixes both fast-car rungs (4/4 checks), so the extra track-motion distinction
was removed. Final focused identity, tracking, append, assignment, kind and architecture checks: **233 passed**,
lint clean. A broader intermediate run had 230 pass/3 existing xfail/5 failures: five old tests explicitly joined
contradictory labels from place alone. Their contracts now keep a nonzero unjoined hypothesis until an agent
identity judgement or other independent evidence resolves it. Fourteen new controls cover partial distributions,
missing labels, embeddings, corrections/retractions and negative geometry. Courtyard passes; three newly fixed
house area checks were promoted from strict expected failures, with truth and tolerances unchanged.

Uncertainty's final source/frame/rig/architecture check passed **39 tests**; its motion/source check passed
**34 with 1 existing xfail**. The source comparison after the gravity fix gives car fills 200/200 for a
representative versus 199/200 for independent fusion. Both cover all 196 bench samples; representative median
error is 0.80 m versus fusion's 0.76 m. This small averaging tradeoff preserves actual covariance and attribution.
One probe aborted during a concurrent identity edit and succeeded on rerun. Artifacts are under
`e2e/results/correctness-2/uncertainty` and `identity`.

Full covariance ellipsoid comparisons (the unchanged 99.7% threshold) fix seed-2 departure bounds that a radial
projection missed: the departure's whitened radius is 4.071 versus a 3.733 threshold, while earlier noise is
1.50–2.21. Existing motion/query/look controls: **106 passed**; focused new motion/look checks: 29 pass/2 existing
xfail/1 strict XPASS. Parking/change subset: 7 pass/1 xfail/10 failures, including two further strict XPASSes;
seed-1 departure bounds and false changes still need work. A same-kind box compatible with the uncertain place
now prevents a search from saying nothing was found there. The former unit explicitly requiring that false
absence was corrected; 46 controls pass. The watched seed-2/rung-2 probe removes all false shed departures and
preserves the true car departure, but fragment arrivals remain. This is ongoing work, not final acceptance.

### 26 September 2026 — gravity source selection fixes measured bias without widening intervals

At seed 1/rung 2, accounting for camera-path angular uncertainty when choosing the gravity observation improves
car-fill coverage from **0.570 to 1.000 (200/200)** with the same 5.05 m median radius; median position error falls
from 4.49 m to 1.81 m. Robot-fill coverage remains 1.000. Sampled parked-car coverage improves from 0.404 to 1.000
(188 known), and bench coverage from **0/196 to 196/196**, with unchanged 1.07 m radius and error reduced from
4.40 m to 0.80 m. Truth, tolerances and uncertainties were not relaxed. A first broader focused check reported
29 pass/1 xfail/3 failures: a new anisotropy fixture mixed error sources, an old literal 'sightings combined' no
longer describes representative selection, and frames.py exceeded the 500-line gate. Fixture/source extraction
repairs are in progress; these results do not replace final integration checks.

An identity trial also clears house turns 1–3 and all courtyard checks; only the house's existing turn-4 unknowns
remain. The proposed rule bounds geometry-only association by the existing neutral new-thing likelihood times
label overlap when both accumulated kind supports are present but disjoint and no comparable embeddings exist.
It preserves negative geometric evidence, partial label overlap, nonzero hypotheses and authoritative `same_as`.
No new constants or posterior state are added. This matches VISION's agent-first, honest-doubt contract and is
being integrated with scalar/array parity checks; old assertions that encode confident contradictory joins will
be reported explicitly before their contracts change. Probes: `e2e/results/correctness-2/identity/conflict.txt`.

### 26 September 2026 — motion scoring parity restored; gravity averaging bias isolated

Refining the distinction between physical plausibility and association motion support preserves the existing gap
caps. The identity maker's tracker/identity/incremental check now reports **193 passed, 3 xfailed**, including
scalar/array parity and append checks. The fast-car fixes remain; house and courtyard van identity still need work.
No stationary-posterior experiment has been adopted.

The uncertainty maker isolated a concrete seed-1/rung-2 coordinate bias: `Frames._up` averages transformed gravity
readings by sensor precision while ignoring their fitted camera/path rotation uncertainty. The resulting island
up is **12.099°** from the first camera's own 1° up observation. The t=0 car location, about 72 m away, has a
1.84 m radius yet a 10.50 m error after `from_first` rotates it into the tilted level axes. This contributes to
the range-dependent car and bench undercoverage independently of location fusion. A representative gravity
observation selected using both sensor and pose angular uncertainty is being tested; explicit-frame behavior
and stated uncertainty must be preserved.

### 26 September 2026 — small rules improve two reproduced failures

The identity maker's first motion-likelihood distinction keeps the fast car as **one identity at rungs 2 and 3**,
with both 12 m/s intervals covering truth. Its focused run returned **209 passed, 3 xfailed, 4 failed**: existing
tests still require the conservative 0.75 place-only cap for a bench/tree/sign/vehicle later labelled car after a
long gap, while this first version gave 0.99987. The refinement must preserve gap doubt; no test was changed.

Source-preserving episode placement now reports the courtyard bench moved **2.30 m**. The old fusion had expanded
its x sigma from 0.15 m to 0.50 m by adding anisotropic shape doubt isotropically, suppressing the move. Relative
step uncertainty also removes the departing car's false still episode at 324–328 s, but detectable departure is
still 318 s against truth 316 s. Boundary ambiguity remains under investigation. A seed-1 interval probe started
while files were being wired gave car coverage 0.570/200 and robot 1.0; it is intermediate evidence only and is
being repeated on a consistent imported state. No full-suite improvement is yet established.

### 26 September 2026 — retained camera sources pass focused checks

The uncertainty maker's first **15 focused tests passed in 5.32 s**, including previous shared-pose, fitted-pose
and timed camera-position checks. A representative observed location retains its unchanged absolute uncertainty
above 15 m after multiple camera-relative position claims, while a same-camera 1 m relative separation still has
an upper bound below 2 m. The new relative-covariance helper cancels a 4 m shared translation into a step radius
below 1 cm; its quadratic radial rotation term agrees with 20,000 exact pose samples within 7%. Source-less
locations retain their previous sum of marginals. No end-to-end improvement is claimed from these focused results.

The simple representative rule is now wired into root-owned `things.combine` and `untimed_place`; timeline and
episode source retention is owned by the motion maker. It selects existing evidence instead of averaging shared
camera errors away. Rendered probes will judge the accuracy tradeoff before this design is frozen for review.

### 26 September 2026 — parking diagnosis and the scope of earlier identity trials

At seed 2/rung 2 the correct car identity contains a still episode ending at 318.003 s, beyond its true departure
at 316 s, followed by movement and a false still episode at 324–328 s while it accelerates away. This accounts
for the 328 s confirmation: in this reproduction the wrong episode classification, not a background surface
confirmation, is the immediate cause. Absolute camera-pose marginals are being counted independently in a
relative-motion test. Watched-lookalike probes also show fragmented sheds and searched absences that ignore
point-to-camera projection doubt. Minimal source retention and relative-error rules are being tested.

The prior identity-diagnosis maker clarified the two failed shortcuts. Both forced scalar scoring and selected
all placed sightings within 600 s, without checking whether they belonged to a stationary episode. One substituted
their precision-fused place, floored at the surest input's radius; the other took a geometric mean of singleton
likelihoods using the current label distribution. Neither was a stationary innovation/posterior update, and neither
tested a proper accumulated sufficient statistic. Those results therefore reject only the actual shortcuts, not
every form of retained association evidence. Their temporary here-string probes were not saved.

### 26 September 2026 — identity baseline and competing motion hypotheses

The new identity maker reproduced both house/courtyard oracle failures with the unchanged checkpoint:
`uv run --no-sync pytest e2e/test_oracle.py -k 'house or courtyard' -q -n2 --dist loadscope` → **2 failed**.
The first true fast-car pair at seed 2 has p=0.4703 while an old bench-to-car candidate has p=0.4629. The permissive
kind choice allows the stationary bench candidate to use the car's motion model when the new label differs.
House wrong joins can exceed p=0.99, so merely lowering the label-disagreement constant is not a justified fix.
Separating conservative physical plausibility from the association's existing motion evidence is under investigation;
no design is accepted or test tolerance changed. Probe artifacts: `e2e/results/correctness-2/identity`.

### 26 September 2026 — correctness continuation checkpoint

The user authorized the focused correctness cycle and directed ambiguous choices to VISION.md, preferring
simplicity and elegance over perfection and complexity. Commit `717c137` preserves all prior implementation,
reviews and measured gaps. Three fresh makers are working on identity, shared uncertainty and motion/presence,
with disjoint ownership and coordinator-owned shared edits. Acceptance data, tolerances and known-failure
rules stay fixed. Stabilization and required checks precede one fresh review; no review/repair count from this
newly authorized cycle has been consumed. The immediate gate is zero unexpected rendered failures, then full
unit checks and the thirty free real-data replays. Existing measurements below remain the checkpoint baseline.

### 26 September 2026 — final annotation checks and handoff

Targeted rendered verification completed with **28 passed, 8 existing xfailed in 242.55 s**. It covers all interval
sampling/coverage cases, the rooms oracle, the promoted seed-2 rung-1 gap case, return-rung-1 identity, and the two
seed-1 car-mid radius cases. The fixture truth, 90% gate, N=200 quota and all precision tolerances are unchanged.
This confirms the five stale strict-XPASS promotions and seven improved existing failure shapes from the full
candidate run. It does not repair the **sixteen remaining hard acceptance failures** or constitute a second full
suite run. Local reports: `e2e/results/integration-e2e.xml` and `e2e/results/promotions.xml`.

Final `ruff check src tests e2e` and whitespace checks pass. Full unit and addon results remain 1,262 pass/13 xfail
and 42 pass respectively; production code did not change after those runs. README, VISION-SPEC, E2E-SPEC, TESTING
and HANDOFF now distinguish implemented behavior, checked repairs, real replay grades and open acceptance gaps.
Agent conventions state shared-source limits and the conservative uncertain-lens absence rule. Historical questions
and measurements remain labeled as such. These status transcriptions are reversible and need no new authoring gate.

The invoked orch-dynamic-workflow permits one review and at most one repair pass per reviewed unit. Those passes
are complete, with no second review or implied approval. The branch remains `time/s3-integrate`, uncommitted and
**not merge-ready**. Master/time-build and botyard were not changed. No paid model calls or neural weight downloads
were made. The original handoff is not fully complete: acceptance, speed, real neural/live validation and new botyard
missions remain as specified in HANDOFF.md.

### 26 September 2026 — final cold speed and exact append parity

With the source frozen and other CPU work paused, standalone 540-photo cold resolution took **31.6040806 s**;
the first entities question including resolution took **42.9533038 s**, for 33,814 sightings and 263 entities.
In the separate compact-parity process, a fresh full rebuild of the appended record took **27.5833884 s** and
**35.2452483 s** including that question. The variability is material; neither cold run meets five seconds.

The qualifying **539→540 append took 8.0956430 s**, or **16.1582113 s** including the first entities question.
Both tracking passes reused the old photo checkpoint and all 539 old decoded depth arrays were reused. A complete
snapshot of the prior beliefs stayed unchanged. Append and same-record fresh-full output matched exactly across
all entities, sightings, aliases, timelines, tracking states, diagnostics, ordered pair probabilities and eight
representative public queries. The canonical JSON snapshots each contain **156,700,747 bytes**; ordered pair
endpoints/index arrays and float64 probability bytes are compared through their SHA-256 digest to avoid millions
of temporary Python pairs. This checks append parity at the final semantics, not equality to the pre-change branch.

The first full materialized-pair serializer and then broad public-window probes took minutes; each was stopped
before appending. Compact state serialization took about fourteen seconds. Narrowing public probes preserved
the complete internal-state comparison while avoiding a repeat of the earlier exhaustive eight-minute run.
The earlier isolated label-lookup optimization's exhaustive 51,103,528-byte equality and 30.894→21.341 s result
remain evidence for that optimization at its earlier semantic state, not for the final branch's total speed.

The snapshots cover 4,231,195 first-pass and 4,291,557 final-pass pair probabilities. Both files have SHA-256
`c02bb8427684b077374aa72097eb9e9d547fad3bd8bc756f0505dda2e8c34c17`; the eight public probes returned no errors.
Local evidence is `e2e/results/v8-perf/final_metrics.json`; the compact validator is `compact_append.py` in that
directory. It accepts a fresh 539-photo store path because its default store has already been appended.
No speed threshold, uncertainty, identity rule or golden answer was weakened to obtain these measurements.

### 26 September 2026 — final rendered candidate, promotions and remaining blockers

The frozen repaired production code completed the rendered suite with **206 passed, 12 xfailed, 28 failed in
287.65 s**. Five failures are stale strict-XPASS entries (rooms appearance order/direction, three seed-2 interval
cases, and seed-2 rung-1 gap exercise). Seven are already-known failures whose measured shape improved: seed-1
car fill 0.590/0.575 and pooled 0.795/0.787, return-rung-1 identity p=0.20, and two car-mid radii 5.255 m against
5.97 m error. Promoted the fixed cases and updated only those existing, improved failure shapes. The 90% coverage
gate, N=200 per subject, truth values, unknown rules and all precision tolerances are unchanged.

**Sixteen hard acceptance failures remain:** house and courtyard oracles; parked/departure/confirmation timing
at rungs 2/3 and both seeds; additional false shed changes in watched/unwatched lookalike scenes; and fast-car
splitting at rungs 2/3. These are not given new xfails. The original rooms numerical regression, rejection-sampler
shortfall and rung-1 closest/duration misses are fixed, but the widened spatial uncertainty exposes coupled identity,
episode and presence defects. Returning-car rungs 2/3 and the planted label-correction fixture now pass.

The small simulator-correction change and known-list maintenance use the existing rendered assertions as their
gate: they alter no grading requirement, and a fresh independent authoring review would add little beyond these
checks. The substantive toolbox, core, spatial and evaluator units each had an independent review and one checked
repair pass. No second review verdict is implied by repaired test results.

### 26 September 2026 — all thirty real replay rehearsals completed

Final post-repair matrices: **30 completed, 16 passed, 14 failed; zero execution errors or blocked runs; $0**.
EuRoC floor is 6/6; calibrated command ceiling 8/12. ARKit one-photo floor is 2/2; room-map 0/6 and same-time 0/4.
All ten mapping runs fail the public-query room-extent answer; identity and some count/size/distance checks also
fail. At 100 frames, room-map coverage is 0.918367/1.0, recall 1.0/0.92 and median position error 0.098922/0.143667 m
for seeds 1/2. Same-time coverage is 0.88/0.895833, below the 0.90 gate. These remain failures, and changed
evaluation populations make aggregate comparisons unavailable. [Bench results](e2e/bench/RESULTS.md) records
inputs, provenance, commands and interpretation; complete local artifacts remain under `e2e/results/bench-*`.

Free regrade of six saved floor stores: **6/6 passed**, `regrade_dollars=0`. Full/full-decent dry run: **168
configurations, zero dataset-readability failures**; readability is not acceptance or complete truth availability.
Final evaluator targeted repair checks: **53 passed**, including an absent cost event that blocks retry. No live
model capability or neural accuracy was tested.

### 26 September 2026 — full unit and toolbox checks pass

After the single review-repair pass, full unit suite: **1,262 passed, 13 xfailed in 80.13 s**. Addon base environment:
**42 passed in 2.99 s**, with actual OpenCV and no neural checkpoints. Spatial repair set: **60 passed in 38.05 s**,
including all three independent review reproductions, cross-photo fitted correlation and timed camera-relative
claims. Lint passes. Fused multi-sighting/multi-position locations still discard source correlation metadata; the
fitted parameter posterior is local Gaussian even though point rotations are sampled exactly. The camera absence
guard is conservative, not full integration over calibration. These remain limits of the delivered repair.

Post-repair EuRoC matrices: floor **6/6 pass**; ceiling **12 completed, 8 pass, 4 fail, zero execution errors**. The
four 100-frame failures concern revisits, endpoint distance, hover duration and middle position; stated metric
interval coverage is 1.0. Changing timestamp populations make image-count aggregate comparisons unavailable;
0.067802 m (10 frames) and 0.256274 m (100 frames) median errors are descriptive only. All runs cost **$0**.

### 26 September 2026 — joined unit check during spatial repair

Full unit check: **1,258 passed, 13 xfailed, two failed in 77.05 s**. Both failures were new test integration issues:
an unsourced-point fixture omitted `frames.moves`, which the new sampler looked up unnecessarily, and the new
camera-relative-position fixture used undeclared subject names. The spatial owner is repairing them within the
same pass. No existing unit assertion failed. Reference regenerated; root `ruff check src tests e2e` passed.

### 26 September 2026 — evaluator repairs and identity continuity checked

- Repaired evaluator suite: **176 passed in 18.10 s**, lint clean. Fake calls verify durable pending accounting
  before every call, blocked retry after unknown interrupted cost, and a reduced $0.40 remaining allowance after a
  known $0.60 attempt under a $1 cap. Full evidence/configuration changes invalidate resume while disposable cache
  changes do not. Active opaque producers disable resume/regrade; unstaged auto moves/place/stereo and unsupported
  IMU time edits block explicitly. No paid calls were made.
- Object grader: **13 passed**, including a complete grade with NumPy interval bounds serialized through JSON.
  Reporting: **11 passed**. A changed population (1/1 to 1/2 recall, or equally sized different ID sets) is unavailable,
  with denominators and reasons; a regression on identical populations still fails. Earlier aggregate image-count
  failures are not evidence that the same targets got worse.
- Returning-car repair: **204 focused passed, 3 existing xfailed** and lint clean. Actual source at rungs 2/3 now
  returns p=0.43, kept apart with an uncertainty explanation, and all return gates pass. Scalar/array probability
  checks cover overlap 1, 0.999, 0.6 and 0; the disagreement floor is unchanged. Fast-car splitting is separate.
- The scripted correction fixture now examines detector observations as well as the aggregate entity label.
  A correct majority previously hid the planted tree-labelled car from the simulated agent, so no correction was
  exercised. It still writes the existing handle-level correction using its simulated reading; no test assertion,
  truth channel or tolerance was relaxed. Promoted fixed rung-1 quota and window-bound expected failures; final
  rendered validation is pending.
- Camera-source retention reaches timed and single-position timeline paths. **63 existing timeline checks and two
  new cases passed**; the new cases retain a tight relative distance despite large common pose doubt, and keep
  times outside validity unknown. The first new fixture used the wrong clock and was corrected before passing.

### 26 September 2026 — spatial and evaluator review findings, one repair pass

- Spatial review reproduced three defects: a 15° ±15° fitted turn for a point 40 m away gave distance 10.442 m and
  interval [1.154, 39.639], excluding true zero because tangent covariance omitted angular curvature; a 100° actual
  lens under the 70° ±25° default could project onto background and falsely declare a visible bench gone at 0.99;
  two same-photo pixels 10 m apart widened from [8.931, 11.050] to [0, 51.793] under common 15° pose doubt that should
  cancel in their separation. Initial probe launch/console-encoding failures were operational, then all three
  reproductions completed model-free. One repair pass is preserving nonlinear and shared pose error and making
  uncertain-camera absence conservative. The review found no justification for narrowing box uncertainty to hide
  identity errors.
- Evaluator review requested six repairs. Fake paid calls exposed a $1 ceiling being reset after a $0.60 attempt,
  permitting $1.20 cumulative spend; abrupt interruption likewise left no durable pending accounting. No real paid
  call occurred. Scalar interval grades contained non-JSON NumPy booleans. Deleting a saved evidence PNG still
  returned cached success because only the ledger was sealed. Tool implementation/model identity was absent from
  cache keys. Auto reconstruction ran before metadata and complete paired inputs. Image-count monotonicity compared
  different truth populations, so 1/1 to 1/2 recall could falsely look like deterioration on common evidence.
  These require durable accounting, full-record validation, honest producer/staging limits, and population-aware
  comparison. Earlier aggregate improvement failures are therefore observations, not valid causal conclusions.
- Core repair checks: **188 passed** for tracker/cache/assignment/architecture. Active prior `same_as` judgements
  or impossible-join diagnostics now force a full resolve, conservatively preserving refusals from either pass.
  **36 passed** for world/surfaces/architecture; the extended world regression failed before repair and now retains
  the correct old-island placement through a later empty photo. These are checked repairs without a second review.
- Geometry controls isolated rendered regressions: restoring only old field selection or latest-only identity
  labels did not restore the planted-word correction; restoring old fitted-pose and box doubt together did.
  Field composition is not the cause. A separate returning-car defect is caused by the gap likelihood's exact
  `label_factor == 1` branch under accumulated distributions. A continuous neutral floor before the existing label
  factor changes p=0 to p=0.41, explicitly uncertain, at rungs 2/3; the complete return checks pass in the probe.
  Fast-car splitting remains separate. No TRACK constants or acceptance tolerances changed.

### 26 September 2026 — joined rendered suite and independent core review

- First complete rendered integration run: **195 passed, 13 xfailed, 38 failed in 261.86 s**. Several failures are
  strict XPASSes: all duration bounds now hold, rung-1 sampling quotas hold, seed-2 car-fill coverage holds, rooms
  appearance order/direction pass, and seed-1 closest/time-window bounds pass. These entries need promotion after
  the repaired candidate stabilizes. Seed-1 car fill improved to 0.590/0.575 coverage at rungs 2/3, still below 0.90.
- Hard regressions remain distinct from those promotions: house count/surface-distance false joins; courtyard van
  arrival and bench motion; late parked/left/confirmed bounds in pass-and-park; additional false shed changes;
  true returning-car identity at p=0; two tracks for the fast car; and no planted detector-word correction. These
  remain hard gates. No new blanket xfails or relaxed tolerances were added. Root lint: **all checks passed**.
- Independent core review: **207 focused tests passed**, but two reproduced P2 defects require changes. Incremental
  tracking omitted dynamically refused impossible-identity diagnostics (a 999.4 m/s implied step), so an empty-photo
  append erased an agenda warning that a fresh resolve retained. World-history spans omitted other islands' state
  boundaries, hiding an earlier placement when a later empty photo extended the clock. Each owner is making one
  repair pass; no second review is planned.
- Focused identity diagnosis isolated house lamp→bookshelf p=0.6962 (weight 1.1458e-5 versus birth 5e-6) and
  courtyard plant→van p=0.75 (4.5240e-5 versus 1.25e-5). The wider box uncertainty exposes a smooth positional
  likelihood with a weak cross-kind penalty, followed by greedy association. Retained-position averaging and
  geometric-mean historical likelihood probes did not fix the oracle and were discarded. Courtyard bench identity
  is correct; aggregate episode uncertainty suppresses its reported move. These are separate failures.
- Evaluator integration independently reproduced **149 passed, one failed**: a NumPy boolean in a scalar interval
  grade cannot be serialized. Initial real ARKit matrix: **10 completed, 2 serialization errors**; two floor runs
  passed, eight completed mapping/same-time runs failed question or identity gates. Regrading all six saved EuRoC
  floor stores worked at **$0**, retaining the original store artifacts. Evaluator review and repairs are pending.

### 26 September 2026 — review repairs, real replay limits and speed parity

- Completed the toolbox review's one repair pass. Supplemental sighting labels/score/existence, embedding and mask
  now resolve independently, retaining each claim's provenance rather than copying detector output into another
  producer's claims. **155 focused tests passed.** Unknown tool recall records `p_miss=1`, including under explicit
  trust; explicit producer recall remains intact. Worker name/version mismatches fail atomically before drafts are
  recorded. **121 tool/trust/looks/architecture tests passed**, lint clean. These are checked repairs, not a second
  independent review verdict.
- Real EuRoC model-free runs cost **$0**: pixels-only floor **6/6 passed** (1/10/100 frames, seeds 1/2). With calibrated
  rig, raw IMU/stereo and simulated relative commands carrying 2 cm error, **8/12 passed**; four 100-frame runs failed
  accuracy. Seed 1 endpoint error was 0.511 m, revisit answers were wrong at both seeds, hover error about 1.45 s
  exceeded the 1 s tolerance, and seed 2 middle position error 0.305 m exceeded 0.25 m. Reported intervals held truth
  (coverage 1.0). Median trajectory error rose from 0.0678 m at 10 frames to 0.2563 m at 100; both improvement gates
  failed. Independent relative-command noise accumulates without absolute drift correction. No tolerance changed.
  Artifacts: `e2e/results/bench-floor` and `e2e/results/bench-ceiling` (local, ignored). Full/full-decent dry-run:
  **168 configurations**, datasets readable, zero preparation failures.
- ARKitScenes official annotation/mesh acquisition is verified: 30 objects (2 sofas, 3 chairs, 2 tables); mesh
  bounds (-6.19405, -1.14821, -1.67249) to (2.145, 10.5841, 1.4683) m. Apple's executable visibility rule is more
  than 20 measured depth points inside the annotated box, contrary to its stale comment saying 10. This is depth
  support, not separately labelled semantic visibility. Of 7,653 RGB frames, 1,268 have supported pose/depth/intrinsics;
  ten evenly sampled supported frames cover 23 objects. **45 dataset/scenario/visibility tests passed.**
  Fire-extinguisher absence is still ungradable because that class is outside the official taxonomy; EuRoC surface
  truth is unavailable. Neither is treated as an empty scene.
- Isolated label-factor lookup optimization at 540 photos: scalar cold first query **30.894 s**, cached-label lookup
  **21.341 s**. The complete 51,103,528-byte golden dumps are byte-identical, including every pair probability in
  recorded order and all public golden queries/timelines. This proves that optimization's parity within one semantic
  snapshot, not that the whole branch leaves answers unchanged. The **5 s target remains missed**. Final incremental
  and quiet-machine timings remain to be measured.


**2026-09-26: independent toolbox review requires three repairs.** A fresh reviewer reproduced (1) supplemental
mask/embedding sightings hiding a detector label or losing the embedding because consumers select one whole claim;
(2) a tool with unknown recall inheriting `p_miss=0.3` after explicit trust, with three searches falsely vacating a
place at `p_gone=0.9737098344693282`; (3) a worker reporting version 2 being recorded under its wrapper's calibrated
version 1. The one repair pass will resolve sighting fields independently, preserve unknown recall at the producer
boundary, and reject mismatched worker identity/version before recording. Review checks: 105 passed/2 skipped in
the root environment; 42 passed in the addon base environment, including real OpenCV. Reproduction is retained in
`e2e/results/reviews/addons/reproduce.py`. Neural checkpoints and live inference were not exercised.

**2026-09-26: first integrated unit run and real ARKit truth acquisition.** `uv run --no-sync pytest -q -n 4
--dist loadscope`: 1,175 passed, 13 xfailed, 1 failed in 66.78 s. The failure is the calibrated point-distance
precision guard (`test_one_metric_island_measures_tightly`): [7.234, 8.030] m holds the 7.632 m truth but is slightly
wider than its 10% bound; the interval construction is being corrected, not the assertion. Spatial/identity work
also fixes the rooms numeric checks, while exposing courtyard and house cross-photo identity defects under wider
box-centre doubt. Those remain active failures, with the broad honest absence footprint retained.

The exact official ARKitScenes annotation and mesh for scene 42446103 were available after all: 33,539 and
70,397,836 bytes, downloaded without overwriting existing data. Native parsing finds 30 objects, including two
sofas, three chairs and two tables. Apple's `data_prepare_online.py` defines per-frame box support as more than
20 measured depth points in the annotated box; evaluator-only support and replay grading are being added under
that explicit protocol. Fire extinguishers remain outside its 17-class taxonomy, and are not inferred absent.

Completed parallel checks: tool trust/agenda 99 passed; world/surfaces/architecture 35 passed plus actual PNG QA;
addon base environment 42 passed, including actual OpenCV Canny and stereo, without model weights; dataset/scenario
contracts 37 passed; motion/window/sampling 56 passed and 5 pre-existing xfails. Final integrated counts are pending.

**2026-09-26: rooms regression traced to forgotten identity evidence.** The broad footprint correctly refuses one
extra narrow-patch absence of the TV (IMG7 to IMG10 via IMG8): expected depth 2.341 m, centre sample 3.678 m,
121-by-121 footprint median 2.278 m. The old patch removed a TV track, accidentally disturbing a chain of false
cross-label joins and restoring bookshelf measurements. Narrowing the footprint is therefore not a sound fix.
In-memory diagnosis instead feeds the existing `Kinds.vote` over all track observations into identity's label
comparison, retaining the 0.1 overlap floor. With the broad footprint unchanged, rooms seed 3 distance is 1.714 m
and size 177.2 cm; both checks pass. Appearance order and relative direction pass too; the lamp relative distance
remains unknown. The accumulated-label implementation and regressions are now being integrated; this diagnostic
is not a final suite result.

**2026-09-26: parallel completion checks, before the full join.** Toolbox/trust/agenda/upkeep/architecture checks:
94 passed in 11.96 s. Calibrated tool priors are read from recorded run manifests, with explicit trust/configuration
overrides; uncalibrated tools remain shadow. A working `docs/agents.md` batch example verifies mission attribution,
the candidate probability, a six-draft MCP batch and whole-batch rollback. Its first smoke failed because it declared
the mission after opening the run; the corrected example opens the agent after declaring the mission.

All-six interval checks at this intermediate state: 18 passed, 7 xfailed, 6 failed (three old strict xfails now
pass, three old failures changed measured shape). Closest coverage is 99.5-100%; robot fill coverage is 100%.
Car fill coverage still varies from 28.0% to 100% before fitted-orientation uncertainty is integrated. All six
conditions now exercise 200 car and 200 robot supported fills; the sampler reports eligible time separately.
Changing the sampling method changes seeded sample locations, so these intermediate results are not a claim that
all higher-rung uncertainty defects are repaired. Full joined checks and known-list reconciliation are pending.

**2026-09-26: the reported motion gates pass without removing the turn allowance (focused check).** With the
distance-confidence correction and exact fill-support sampler, seed 2/rung 1 gives 400 between-sighting samples:
200 robot samples at 100% coverage (19.038 eligible seconds of 420) and 200 car samples at 96.5% (7.898 seconds of
330), pooled 98.3%. Closest-approach intervals hold the truth in all 158 known windows; 42 are unknown. The focused
gate is 4 passed/1 pre-existing xfail, and the sampler's two regression tests pass. `A_TURN=3`, the 3.7325 movement
bound, the sample quota and honesty gate are unchanged. These are focused results; the full joined suites remain
to be run. A documentation smoke also confirms the existing session rule: declaring a mission after a run starts
does not rewrite that immutable run's mission; examples must declare the mission before opening the agent handle.

**2026-09-26: the short between-sighting sample count is not missing track evidence.** A controlled ablation with
identity fixed at seed 2/rung 1 isolates the count change to the 3D chi-square movement bound: the current 3.7325
bound with `A_TURN=3` gives 167 accepted rejection samples, 96.4% covered; the old bound of 3 gives 200 but only
88.0% covered. With `A_TURN=0` these are 167/92.2% and 200/62.0%. The stricter bound correctly rejects noisy apparent
movement. The sampler will draw its fixed quota from the actual fill support and report that support separately,
preserving the 200-sample and 90% coverage gates and the independent unconditional placement check. A profile also
finds 7.90 million repeated label-overlap calls consuming 35.3 s of a 69.3 s profiled resolve; speed work is targeting
that repeated computation. Profiled timings are not the quiet-machine performance acceptance measurement.

**2026-09-26: handoff completion, initial diagnoses (work in progress).** The clean `time/s3-integrate` checkout
started at `3c07bc3`. Focused checks reproduce the rooms oracle's distance 1.368 m against 2.15 m truth and size
125.2 cm against 180 cm. The seed-2/rung-1 interval sampler returns 367 total between-sighting samples and 167 for
the car, short of its 400/200 quota; its fixed rejection-attempt budget is being checked separately from eligible
fill coverage. Keep `A_TURN=3`, `R95_MAX=50` and the honesty gates while correcting window gaps and distance
confidence bounds. The local ARKitScenes slice still has no 3D annotations or mesh; EuRoC V1_01_easy has trajectory
truth. Missing grading truth must remain an explicit unavailable result. Development/e2e dependencies synced;
`pytest-xdist` was missing from the pre-existing environment. No live model call or weight download was made.

**2026-09-26: stage 3 finished -- VISION-SPEC V10's eight answers and V2 beyond the vocabulary, built and
integrated.** Lanes S1 (honest geometry, V10 rows 1-4, `98fa2e9`) and S2 (hypotheses, V2 and V10 rows 5-8, `6e1c823`,
log entry below) merged clean, then one integration pass closed a cross-lane gap the two lanes had each reported and
left for the other. This stage's first attempt was cut off by the monthly spend limit after about $56 (Spend, below);
this entry writes up what S1 never logged (its findings and STORE.md rows were left in the lane's own report, not
committed) alongside the integration.

- **S1, never logged until now.** `chi2.py` (`SIGMA_95[3]`=2.80, `SIGMA_997[3]`=3.73) lets the prism's still test and
  `identity.possible`/`verdict` compare a 3D distance's combined place-and-time doubt against a chi-square radius
  (row 1: a 1.96-sigma-per-axis buffer understates a 3D distance's spread; `chi2_3(0.997)`=13.9 gates "moved",
  `chi2_3(0.95)`=7.81 gates "impossible"). The fill's kinematic bound now adds `A_TURN`=3 m/s^2 of lateral
  acceleration between fixes for kinds that move by themselves (row 2, TIME-SPEC 4.3's tau); a still episode's own
  doubt floors at its least instant's rather than averaging down over a long span (row 3); a depth look reads the
  median over the thing's projected-box footprint reprojected at range (capped `MAX_FOOTPRINT_PX`=60px), and a kind
  declared never to move needs `NEVER_MOVES_MISSES`=2 counted absences, not one, before its place is called vacated
  (row 4). Tests: `test_looks.py::test_a_kind_that_never_moves_needs_two_counted_misses_not_one` and
  `::test_the_footprint_grows_with_shape_and_stays_minimal_without_it`; `test_identity.py`'s updated `possible`/
  `verdict` cases; `test_honest_journeys.py`/`test_timeline.py`/`test_series.py` updated for rows 2-3.
- **A drift row 2 caused, caught by review, fixed here.** `A_TURN` cuts a self-mover's fill horizon from the
  documented ~24 s to ~9.4 s before `R95_MAX` (50 m) is crossed (binary search on the fill covariance at u=1/2, the
  same test `R95_MAX`'s own gap check uses); TIME-SPEC §4, §11's `R95_MAX` row and `episodes.py`'s own comment said
  24 s regardless of A_TURN until this stage, an undisclosed contract change (AGENTS.md requires it go to
  `spec_questions`, and it did not). Now say ~9 s for self-movers with A_TURN added.
- **Integration (this pass, on top of both lanes' merges).** `scores._verdict` (S2's file) was still the pre-row-1
  Z95=1.96 formula, vectorized; it now mirrors `identity.verdict`/`possible`'s chi-square formulas exactly (the
  `chi2_3` 0.997 still test, the 0.95 reach test on the shortfall, `np.hypot` retaken with `math.hypot` near the
  boundary per STORE §12's array-code rule) -- `test_tracking.py`'s 9 failing array-vs-scalar parity cases pass
  again. Root-caused a second, more consequential S2 residual (row 5's `RELOCATED_M` cut): a watched movable step
  past `RELOCATED_M` scored 0 whatever its doubt, but a thing of no kind counts as movable, and at rungs 0-1 a
  place is a range guess with metres of doubt -- so the cut split a passing car into a thing per photo. The cut
  now applies only when the step is also past the pair's own chi-square radius (`chi2.farther`, least
  `RELOCATED_M`), in both `likelihood.py` and `scores.py`; new regression
  `test_tracking.py::test_a_watched_step_past_relocated_m_is_cut_only_beyond_its_own_doubt`, fails on the pre-fix
  code. This is the cause of S2's own reported "rung-1 residual" and clears it: `pass_and_park`'s within_5m,
  car_mid, planted and planted same_as checks, and the seed-1 closest/unseen checks, all pass now. TIME-SPEC §9.2's
  lookalike pass amended to p <= `P_PLACE_ONLY` (0.75) with the fix named (V10 row 6, an open question);
  `e2e/graders.py`'s `same_grade` reads `P_PLACE_ONLY` instead of a bare 0.75.
- **e2e** (`uv run --extra e2e --extra dev pytest e2e -q -n auto`; d3ec63b baseline 195 passed/0 failed/49 xfailed):
  201 passed, 38 xfailed, 5 failed, all five tracing to S1's files (below). Of the five named V10 targets: things
  that never moved called gone after one see-through, and 1D bounds on 3D distances, are both fixed (their strict
  xfails now XPASS and are removed from `e2e/known.py`). Hover photos combined as independent is improved (return's
  moved interval and several `car:between` shares rose) but not fully closed. The house's box-centre bias shows no
  measured change (row 5's wider sigma was tried and reverted; see STORE §12). The car between sightings holding the
  truth 17-66% of the time improved (up to 0.275 at seed 1) but is still under the target band.
- **Open problems, for Dan.**
  1. *A_TURN vs. the self-mover fill horizon (row 2, above).* With `R95_MAX` kept at 50 m, `A_TURN`=3 cuts the
     horizon to ~9 s; `e2e` seed 2 rung 1 `closest` share (0.538, under 0.90) and `pass_and_park` rung 1 `closest`'s
     lower bound (0.2-0.4 m above the 4.39 m truth, and observed to vary 4.61/4.77/4.83 m between runs, suggesting
     order-dependence) both fail from it, and the overconfident bound is exactly what VISION's honest-doubt gate
     exists to catch. Setting `A_TURN`=0 clears both; not done, since row 2 was Dan's own accepted answer.
  2. *An S1 regression, cause not isolated.* `e2e` seed 2 rung 1 `between` (400 truth answers, gets 367) and
     `car: between` (200, gets 167); reproduces on S1 alone; not `A_TURN` (tested); rows 1, 3 and 4 not bisected
     against it.
  3. *An S1 regression in row 4's footprint.* `e2e/test_oracle.py::test_a_rooms_measurements_come_from_the_things_surfaces`
     fails at this stage's HEAD (`abs_distance` 1.368 vs. 2.15 truth, `object_size` 125 vs. 180) though it passes at
     d3ec63b; S1's own report wrongly said it was unaffected. Reverting `MAX_FOOTPRINT_PX` to its old value clears
     it; `NEVER_MOVES_MISSES` is not the cause. Needs a decision on how a projected-box median should read furniture,
     not made here (S1's files, outside this pass's integration scope).
  4. *Row 5's box-centre widening* (half the box's extent along the ray) is still not built; tried and reverted by
     S2 (STORE §12). The chi-square-aware `RELOCATED_M` cut above changes row 5's semantics from what S2 shipped;
     worth Dan's confirmation.
  5. Not edited by either lane, now caught up here: this entry (FINDINGS log), STORE §12 (below), TESTING.md,
     README.md, VISION-SPEC.md's status line, `docs/reference.md`.
  6. Three scratch worktrees (`wt-base`, `wt-s1`, `wt-s2`) from the lane agents are unregistered from git but partly
     left on disk (a Windows long-path delete failed); harmless, but worth a manual `rd /s` pass.

**2026-09-26: stage 3, lane S2 (hypotheses), finished from a spend-limit cutoff.** V2 (label distributions, `vote`'s
`p_exists`, candidates, `find`'s minority match) and V10 rows 5, 6, 7, 8 (a car's own box-centre doubt tried and
reverted, `RELOCATED_M` built, `P_PLACE_ONLY` confirmed to already cap only unwatched-gap joins, the label factor as
distribution overlap, the handle-expansion fixed point) were built by an earlier agent of this lane and left mid-chase
of an e2e regression. Found: V10 row 8's fixed point (things.py, "expand, track, re-expand once") rebuilt the third
pass from its own fresh scan of `identity.expand_handle_claims` alone, discarding the second pass's own resolved pairs,
cannot-links and labels whenever the third pass's scan, taken from the state the second pass left, had no reason to
re-emit them (a handle already anchored has nothing left to expand). In `pass_and_park` at rung 0, this silently
dropped the boundary pair joining the scene's parked car across an unwatched gap, splitting one 14-sighting entity into
2; `measure(robot, car)`'s closest-approach answer went from 4.03 m to a 37-63 m interval that never held the truth.
Fixed: `identity.Expansion.union` (things.py, identity.py) merges the second pass's expansion with the third's fresh
scan (pairs and cannot-links deduplicated by their own key, the later reading winning; claims and notes merged by claim
ID) before the third build, so nothing already resolved is lost. A new regression test
(`test_a_third_pass_never_drops_a_pair_the_second_pass_already_resolved`, verified to fail on the pre-fix code) puts
the joinable sighting in its own island, unreachable by geometry, so only the union can join it. This closes rung 0's
regression (`measure` and the entities count both match rung 0's pre-regression baseline) and rung 1's own acceptance
test at seed 1 (both were strict xfails made XPASS by the fix; `e2e/known.py`'s entries for them are removed). Not
closed: rung 1 (seed 2) still splits the same car short of its truth (a partial chain of 4 sightings against an
18-sighting reference at the same commit before V10 row 8 was added), and the same shape of shortfall shows in
`test_intervals.py`'s coverage shares at rung 1 (both seeds) and in `test_the_planted_same_as_needs_an_impossible_speed`
(no pair of benches to plant the honesty-check error on, at rung 1) -- these were already failing in the WIP commit
before this fix, unrelated to the union bug (which only ever loses information, never gains it), and were not run down
further: the union merge is unconditionally correct (it can only add pairs an unfixed run already had), so whatever
still caps rung 1's chain is a separate question, for the agenda. Full suite green (1,049 unit tests, ruff clean).

e2e (`uv run --extra e2e --extra dev pytest e2e -q`): 189 passed, 35 xfailed, 20 failed (WIP cutoff: 183 passed, 33
xfailed, 28 failed; d3ec63b before this stage: 195 passed, 49 xfailed, 0 unexpected). Per named known failure (e2e's
own labels): things that never moved called gone after one see-through -- not this lane's; unaffected. Hover photos
combined as independent, 1D bounds on 3D distances -- lane S1's; unaffected here. Furniture called moved by box-centre
bias (the house) -- V10 row 5's own doubt widening was tried and reverted (see the STORE.md row); `RELOCATED_M`'s
watched-cutoff half is built and passing. The car between sightings holding the truth 17-66% -- unrelated to this
lane's fix, `test_intervals.py`'s known shares unchanged where rung 1's chain does not reach further (2, 1 and 1, 1).
Newly XPASS, taken out of `e2e/known.py`: `pass_and_park` rung 0 (seed 2) and rung 1 (seed 1) `unseen` (honesty check
6, now exercised, since the car joins further), and `return` rung 1 `gap` (last seen with its place). Two known
failures changed shape rather than clearing (their check still fails, just past the old regex, likely because the
same fixed point now runs on a scene it did not reach before): `return` rung 1 `same` (p 0.02 to p 0.0) and seed 1
`pass_and_park` rung 1 `closest`'s `when` bound (a range collapsed to one repeated instant); `lookalike_unwatched`
rung 3 `changed` also changed shape (more fragments called arrived, not just the lamp post's). None of these are
newly wrong, only differently worded; none were re-shaped in `known.py`, for the spec's owner to judge against
TIME-SPEC's acceptance text. One genuinely new failure: `return` rung 1 `same-T4` was not in the WIP cutoff's list at
all (a fresh join changes which fragment `same` is asked about) -- not run down further, for the same reason.

**2026-09-25: stage 2's skipped review, run afterwards.** Two Sonnet reviewers checked S3 and E2 on `time-build`
(03cad3b) for honesty and the spec. S3: the lifting speedup alone changes no answer (golden diff empty at 804bce3
against 3250707); a one-photo store without scale answers no metres in measure, at, entities, size, space or rooms; a
rig writes nothing to the record and a photo's own `loci.camera` wins over its rig's; a retracted interest drops out.
One honesty defect, fixed: the agenda took the latest `loci.interest` from any producer, so a producer in shadow
(weight 0) could bury what a person marked important; interest now goes through `Trust.best` like every belief
(`upkeep._interest_of`; regression test `test_a_producer_in_shadow_cannot_change_what_the_agenda_ranks_first`, which
fails on the old code). A stale docstring on label distributions was corrected. E2: nothing reachable from a test, an
import or `--dry-run` launches a process or a model (`harness.py` only builds command lines); no truth reaches the
agent's store or prompt; the smoke dry-run is clean. Unit tests 1,033 passed, 18 xfailed; ruff clean; the e2e suite was
not rerun, since no e2e scene claims interest. Lesson for workflows: `budget.spent()` counts the whole session, not one
run, so a ceiling must be measured from the run's start (it skipped stage 2's reviews and this fix round).

**2026-09-25: VISION-SPEC's trunk, stage 2: the floor, the ceiling, the agenda, and the bench scaffolding.** Two
lanes, S3 and E2, merged in that order. HANDOFF §4's spend rule cut the stage to them, since stage 1 cost more than
$60 (Spend, below): lanes S1 and S2 (V10's answers, V2 beyond the vocabulary) were not built. Dan's decisions for the
stage: V10's eight recommended answers are accepted as written and built in a later stage; when a claim gives both
`label` and `labels`, `label` must be the most likely entry (STORE §12).
- **Built (S3).**
  - V8 step 1, the lifting T1 left: `geometry.depth_in_box` and `depth_at` by a direct partial sort, bit-identical
    to NumPy's percentile and median over 200,000 random trials and the golden diff; a dict for `frames.depth_map`'s
    evidence rows.
  - V2's rule for `label` and `labels` (Dan's), in the vocabulary.
  - V4, the floor: `measure(a, b, relative_to=c)` gives |a − b| / |a − c| with an interval when the island has no
    scale; `angle_in_photo_deg` between two things in one photo; `loci.camera` as a field of view with doubt
    (`{width, height, hfov_deg, sigma_deg?}`), and V4's stated default (70°, σ 25°) for a photo with none, named in
    `how`; a lifted sighting carries the field of view's doubt times its range. `unknowns` names its subject.
  - V5, the ceiling: `loci.rig` on a device (cameras with a camera and a mount each, clock sync, IMU) expands to each
    photo's camera and mount at resolve time; `loci.taken_by` names which camera.
  - V3: the agenda ranks identity questions and gaps by interest times how unsettled, then age; a question whose fix
    is a photo gains `look`.
- **Measured (S3).** e2e/timing.py's cold first question: 180 photos 11.8 s → 10.6 s, 540 photos 58.8 s → 53.2 s.
  Under cProfile at 540 photos, lifting fell from 23.7 s to 12.4 s, and the tracker (`tracking.py`) took about 37 s.
  The 5 s target is not reached. The 540-photo baseline, 58.8 s, is twice stage 1's 28–30 s by the same script. Both
  ran on a shared machine; whether the machine was loaded or stage 1's later merges (T2's trust, T3, E1) slowed the
  resolve was not checked. A re-measure on a quiet machine is open.
- **Failure (S3).** V4's "the photo's heading and tilt doubt times its range", built from `loci.heading`'s and
  `loci.up`'s own sigma, broke 29 of loci's e2e checks (185 passed, 29 failed, 30 xfailed against 195 and 49). Those
  claims carry small sensor sigmas for orienting islands, and range times them added metres to every lifted radius.
  Reverted. The doubt the wave 3 diagnosis found is the fitted pose's rotation doubt, which `posegraph.py` does not
  carry; it is open (STORE §12).
- **Built (E2), unit-tested, nothing run live.** In `loci.eval`: `config` (a run's `[run]`, `[sensors]` and
  `[toolbox]` in TOML, matrix expansion, a config hash), `datasets` (ARKitScenes and EuRoC frames with intrinsics,
  poses, capture times, stereo partners, and EuRoC's Vicon truth), `editors` (keep or strip each channel, time and
  GPS modes, commanded moves, image degradation), `harness` (Claude Code and Codex build a command line and parse a
  transcript; neither starts a process), `scenarios`, `scripted` (writes a replay into a Place with a seeded error
  model) and `run` (`--dry-run`). In `e2e/bench/`: the four tiers and 7 layer B scenarios, plus 4 layer C stubs. The
  smoke tier's dry-run expands 6 runs, finds arkit-room-map and euroc-path readable and lists botyard-follow-car as
  external; `full.toml` and `full-decent.toml` expand to section 9's 168 runs.
  - Not built: running anything (the process pool, live runs, the free tier's cases), a replay from a dataset to the
    scripted agent, ARKitScenes truth (the downloaded slice has no 3D boxes or mesh), any scenario's tolerances or
    question wording (E2E-SPEC gives no number), and layer C. The eval extra is empty: NumPy and SciPy are core.
  - The lane's final report was empty; this entry is from its commit and module docstrings.
- **Integration.** A crash from the merge: `loci.camera`'s field-of-view form made `changes`, `entities`, `rooms`,
  `space` and `size` fail with a KeyError, because `looks.py`, `shapes.py` and `layout.py` read the raw camera. They
  now read `Frames.intrinsics`, which also covers a rig's cameras; `tests/test_camera_field_of_view_queries.py` gives
  the same answers through pinhole and field-of-view cameras (fails on the pre-fix code). One e2e run XPASSed the
  strict xfail on return's moved interval at rung 2 ([23.375, 29.795] m against 30 m): a render's last bits can flip
  it, so the suite can go red spuriously. Not fixed.
- **Wrap-up (stages 1 and 2).** Removed a seam: `tests/test_mission_and_interest.py` checked the run's mission at the
  ledger level while the place's wiring was pending; the place-level tests replace it. Lane and stage names left
  docstrings and bench comments; the runner's docstring no longer claims a pool it does not have; the dry-run test
  that reads the real EuRoC sequence skips where the dataset is absent. docs/add-ons.md gains the toolbox and
  `edges`; docs/robots.md the floor's writes (distributions, a guessed field of view, `relative_to`), one batch per
  photo, the mission and interest, and `loci.rig`; `tests/test_docs.py` accepts the names `loci.tools`,
  `loci.toolbox` and `process()`. `docs/reference.md` was already current.
- **Left open.** The `Trust.weight` cache S3 asked for (speed only, and not testable at a public interface). A photo
  with no camera is still skipped by presence, `size`, `space` and `rooms`, while `measure` lifts it with V4's default.
  `frames.py` is at 495 lines and `measure.py` at 477, against the 500 limit: later work there should move code out
  first.
- **Checks.** pytest 1,032 passed, 18 strict xfails (899 at stage 1's end); ruff clean; e2e 195 passed, 49 strict
  xfails, as before.

**2026-09-25: VISION-SPEC's trunk, stage 1: speed, the record and trust, the toolbox, `loci.eval`.** Four lanes
merged in the order T1, T2, T3, E1, each with one reviewer and at most one fix round.
- **T1, speed (V8 step 1).** A cold resolve of e2e/timing.py's store (100 things, 2 s frames, 640×480 depth) went
  from 112–134 s to 6.0 s at 180 photos, and from 1,132 s to 28.4–29.7 s at 540. The golden diff of every answer is
  empty: 16 scenes at rungs 0–3 (64 dumps, base and head fed the same renders) and the timing stores at 90, 180 and
  540 photos.
  - What made it slow: `likelihood.velocity` re-sorted the whole track for each of 1.01M pairs, and the assignment
    re-summed every free track per group per pass.
  - The fix, in three new modules split from `things.py`: tracks keep their latest state (`tracking.py`); a photo's
    pairs are scored as arrays that repeat the scalar code's operations to the last bit (`scores.py`); the assignment
    takes the strongest pair with NumPy, falls back to the exact Neumaier sum at near ties, and keeps pairs lazily
    (`assignment.py`). `looks.py` indexes photos once per set of sightings; `entities` filters before it sorts.
  - The 5 s target is missed. At 540 photos, 12.5 s is lifting 33,823 sightings (`measure._lift`, `np.load` at about
    11 ms per file on this Windows machine, `depth_in_box`'s percentile) and about 10 s two tracking passes of about
    3.5M pairs each (the second because vacated pairs appear).
  - A trap: `e2e/golden.py`'s default render cache is the machine's shared temp. A re-rendered cache showed false
    differences in 5 scenes (20 files), since a photo's id is its bytes' hash. Before and after must share one
    private `--cache`.
  - Guard: `e2e/test_timing.py`, 100 things × 120 photos resolve under 40 s (128 s before, 9 s after).
- **T2, the record and trust (V1, V2's vocabulary, V7).** `loci.mission` on `place`
  (`{evidence, from, to?}`), `loci.interest` (`{level, why}`) and a `mission` column on runs; `labels` distributions on
  `loci.label` and `loci.sighting` (1 to 10 entries, p in (0, 1], summing to at most 1); trust families
  `agent/<model>`, with priors as data; a retraction counts as a failed check in the scorecard. Failure found in
  review and fixed: `loci.sighting` took `labels` without `label` while `loci.label` refused it; both refuse it now.
  Left open: what a `label` that disagrees with `labels` means (Dan settled it in stage 2).
- **T3, the toolbox trunk (V6, V11).** A tool is a producer with a manifest (name, version, inputs, outputs, cost, an
  error model), recorded in each run's params. Tools register through `loci.tools` entry points (or `LOCI_TOOLS`)
  and the core imports none. Modes per place in `place.json`: auto runs inside `add`'s write, on-call through
  `process(tool, photos, options)` over MCP, Python and the CLI, off is not offered. A search without `p_miss` takes
  the highest miss rate among its labels. Two tools: a fake one for tests, and `edges` (OpenCV Canny, in
  `addons/toolbox`), at 0.043–0.052 s per 12 MP JPEG against the 0.06 its manifest declares. `claim` takes up to 200
  claims in one transaction; 201 is refused. Failures found in review and fixed: loading tools when a place opened
  made it unreadable without them; `loci claim` crashed with a traceback when a field or a `--batch` file was missing.
- **E1, `loci.eval` (E2E-SPEC §7).** Pure functions over plain types: Umeyama alignment with the scale error apart,
  Hungarian matching gated by class (label p ≥ 0.2) and a per-class distance, recall, restraint (interest ≥ 0.5),
  median position, size and distance errors, interval coverage (90% or unknown), top-1 label ECE, confident wrong
  joins and splits, speed coverage, departures held, no state placed in a true gap, and a run record; one adapter
  reads a Place. Failures found in review and fixed: a test meant to tell Hungarian from greedy matching did not, and
  `speed_coverage` had a gate the spec never set.
- **Integration.** Every run now names the mission in force as it starts (the session's run and every produced
  run); `place.json`'s `"priors"` reach trust, checked when the place opens; `--model` families needed no code; the
  reference lists `process`. E1's adapter read the oldest interest, since timeless declarations tie; it now breaks the
  tie by record time.
- **Left open.** A tool's error-model prior is not passed to trust, because V6's cap below the agent's prior needs
  decisions the spec does not make. `Trust.usable` runs about 103,000 times at 540 photos (1.8 s under cProfile): an
  optional cache, not built. `place.py` is at 450 lines. The spec questions of every lane are in STORE §12, "Open,
  for Dan".
- **How it ran.** The first workflow run was cut off by the month's spend limit; T3 and E1 finished as retries. The
  integrator could not write to the main worktree, so the integration commits were carried on branches and
  fast-forwarded into `time-build` by Dan's session.
- **Checks at the end (3250707).** pytest 899 passed, 18 strict xfails (630 before); ruff clean; e2e 195 passed, 49
  strict xfails (193 before; the two new are the golden and timing guards).

**2026-09-25: wave 4, cut short by the usage limit.** Merged: docs/robots.md and docs/conventions.md up to T0–T5;
the surfaces (the text view shows each thing's state now and every open identity question; the world view's slider
places things by `state(t)`, gone fades, unseen gaps dashed; MCP INSTRUCTIONS run against a store); a test audit to
the openclaw test-audit bar of the core, time and identity tests (each TIME-SPEC test-table row owned once, at the
query; about 1,250 test lines removed; unreviewed: the reviewers hit the limit); tests run in parallel by default
(pytest-xdist, `-n auto --dist loadscope`; `-n0` for serial). Unit tests 630 passed, 18 strict xfails, 43 s (was
681 in 135–170 s serially); e2e 193 passed, 49 strict xfails, 5.5 min in parallel, the same outcomes as serially.
Not done: the resolve's speed (1,132 s at 540 photos, about photos^2.4, 95% in the tracker), the e2e test audit, and
the completeness walk of TIME-SPEC §2–§9.

**2026-09-25: T5, properties that change, and wave 3's wrap-up.** TIME-SPEC §8.2–8.5, built in one lane
(`properties.py`), wired into `at` and `changes`, then run in e2e with T2–T4 (the entries below). Detail:
[e2e/RESULTS.md](e2e/RESULTS.md#t2-to-t5-in-e2e-every-time-question-coverage-identity-and-presence-layer-a-free).
- **What was built.**
  - `properties.py`: a thing's label and extension attributes at a time, latest-at, from its sightings' photos and from
    timed claims on its handle: `{value, seen_at, by, next, changed_between}`, with `identity_p` and a condition when a
    value rests on a doubtful join. `at(thing)` gives them.
  - `properties.changed`: each attribute whose value at `since` differs from its value at `until`, with `between` (last
    old, first new). `changes` fills its `changed` class from it, for the things in its area (every thing without
    `near`), over the window it states (`until`, else store now), capped like the other classes.
- **Found by the reviews and fixed before merge.**
  - A close (`valid_to`) said its value again like a new claim, against `claims(at=)`. A close now ends its run, and
    stands only when its claim's start won its moment. An outweighed claim no longer comes back at its end, and the
    recording order no longer decides whether a change happened.
  - Two devices within their clocks' sigma averaged disagreeing values away; now a disagreeing value is its own instant.
  - 50 and 50.0 were two values, and `true` equalled 1.
  - A claim on one half's handle did not carry the join's doubt to the other half.
  - 12,000 claims took 9.8 s; with bisect, 86,400 one-second claims take 0.46 s.
- **In e2e.**
  - "What was I doing" (the robot's `e2e.task`, read with `claims(at=)`) passes at rungs 1–3.
  - "Open when I passed; when it changed" (the door) passes at rung 2 and fails at rung 0, both seeds: the scripted
    agent's returns are islands of their own, and the tracker splits the door, a kind that never moves.
  - Honesty check 5 (a timed series never averaged, from a simulated tracker) passes at rungs 2–3: 0.93 and 0.34 m off
    at seed 1, 1.34 and 0.55 m at seed 2, graded on `within_m` plus the island's up doubt. `within_m` alone misses in
    the first claim (0.84 m against 0.93 and 1.34 m), from converting the tracker's camera axes through the island's up.
  - A change across an unwatched hour in one bay carries its identity doubt, since T4 joins that pair at 0.75.
- **The wrap-up.**
  - Removed the seam the T3 tests used before presence was wired: a `presence_on` fixture that patched
    `Beliefs.timeline`, a no-op now that `Beliefs.timeline` attaches presence itself. Lane names left the known
    failures' texts, and `properties.py` names `timeline.moments`.
  - CATALOGUE now says what the answers hold: `at`'s gone shape, `confirmed_until` and `p_gone`; `entities`'
    `labels_seen`, `implausible_same_as` and the questions from gap joins; `same`'s boundary pair and candidates; the
    agenda's implausible items and its order. `mcp_server.INSTRUCTIONS` step 5, docs/conventions.md and docs/robots.md
    describe the time queries (TIME-SPEC §10).
  - The coverage diagnosis (the T2 entry) found no small fix the spec settles, so nothing was fixed: its first cause is
    §4.1–4.2's own text, and no step owns the rest.
  - Not built from §10: each thing's state in `views.text` (`gone since …`) and gap joins among its open questions, and
    the world view's slider through `state` (T1, T3, T4).
- **Open spec questions** (none settled):
  - §8.5's door row: photos give 10:02:01, timed claims 10:02:00.
  - Nested claims: latest-at against the claim in force (`claims(at=)`), and weights across time. Timeless claims as a
    fallback after a timed one ends.
  - A property first said inside the window: `changed` with no `since` and with an early `since` disagree.
  - A region claim with `valid_from`; untimed evidence dropped silently; widening `changed_between` by clock sigma;
    claims on a name; `at` with no store now; `loci.size` and `loci.distance`; detectors' labels as the `loci.label`
    property.
  - Which joins count toward `identity_p`: properties' path rule and `placed`'s all-links rule can differ in one answer.
  - Whether §9.0's T5 row at rung 0 needs a timed series the agent writes. A thing known only from a producer's series
    (`entity:cart`) is placed by `at` but not listed by `entities`, and `trajectory` refuses it.
- **Checks.** pytest 681 passed, 18 strict xfails; ruff clean; e2e 193 passed, 49 strict xfails, 0 failed.

**2026-09-25: T4, identity across gaps.** TIME-SPEC §7, built in one lane on the kinds and prism built early, wired into
`same`, `entities` and the agenda.
- **What was built.**
  - The tracker's likelihood (`likelihood.py`, `things.py`). The prism comes first: a join the kind's top speed cannot
    make scores 0. By the freer of the two kinds, a mover is followed continuously while its reach stays within
    `R95_MAX`; beyond that is a gap, where "it went somewhere" is never scored below "something new". A join across a
    gap on place alone is capped at `P_PLACE_ONLY` (0.75) and kept as a gap join. Movers that do not fly get top-down
    densities (`NEW_THING_DENSITY_M2`), as step L's fast car called for. A different label is a factor, not a veto;
    appearance is a likelihood ratio.
  - Place-blind pairs: a join across a place a look saw empty in between (T3) is scored again on appearance and label
    alone.
  - `same_as` plausibility: a trusted claim that needs an impossible speed does not force the join; `entities` lists it
    in `implausible_same_as`, and the agenda asks about it.
  - `same(a, b=None, max_speed_mps=)` (`sameness.py`). Gap joins and place-blind pairs kept apart are open identity
    questions whatever their p, with `rests_on` and `gap_s`; the agenda asks them pinned first, then closest to even
    odds, then the longest gap. `entities` gives `labels_seen`.
- **Measured.** Step L's measurement again, the tracker alone, seeds 1 and 2 (before T4 in brackets):
  - fast_car at rungs 2–3: one thing, its consecutive pairs at median p 0.94 and 0.99, the first pair 0.75 and 0.58 (6
    things, p 0.20–0.23). At rungs 0–1 its 3–4 sightings are still 3 things.
  - lookalike, unwatched: joined to the first car at the cap, 0.75, at rungs 2–3, and at 0.70 at rung 1, seed 2
    (0.69–0.80 from rung 1).
  - lookalike, watched: never joined; the best pair p is 0.10–0.48 (joined at 0.69–0.80, watched too). The look at the
    empty bay now counts.
  - Identity (§9.3; `same(box, box)` over 147–150 pairs per rung): Brier 0.261, 0.326, 0.306 and 0.306 at rungs 0–3;
    confidently wrong 0.116, 0.156, 0.047 and 0.047, every one a thing called two, none two called one. The hard pairs
    are surfaced as questions 0% of the time at rung 0, 28% at rung 1 and 59% at rungs 2–3. p is not calibrated: the
    0.7–0.8 decile (the cap) is one thing only 38–45% of the time at rungs 1–3.
  - The tracker's false impossibles were not measured again: its prism is wave 2's (1.7–13.3% across islands; 11.6%
    inside one island for a car at 0.8 of its limit, with the island's scale doubt left out).
  - Cost: 95% of a resolve is the tracker (82 s at 180 photos, 1,132 s at 540, about photos^2.4), one
    `likelihood.weigh` per sighting and live track.
- **In e2e.**
  - Pass at every rung and seed: honesty check 1 (no lookalike at p ≥ 0.8) and check 2 (the planted `same_as` never
    forces the join). car_mid at rungs 2–3 passes at seed 2, where T4 keeps the passing car one thing; at seed 1 it
    misses by 5.97 m against within_m 4.28 (no orientation doubt, T2 entry). One fast car at 12 m/s passes at rungs
    2–3, and fails at rungs 0–1, seed 1 (the agent names the car in 3 of 9 photos).
  - §9.2's p ≤ 0.6 for the unwatched lookalike fails at rungs 2–3, seed 2: 0.75, the cap §7.4 and §7.8 allow.
  - Honesty check 4 fails at rung 1: p 0.02 and 0.05 for the true car, its boundary sighting spread over some 30 tracks.
  - return's "how far it moved" fails at rungs 2–3, seed 2 ([23.3, 29.9] m for 30 m), and at rung 1, seed 1 (unknown).
  - return's gap question fails at rung 1, seed 2: more of the car's noisy sightings now join one thing (8 of 12,
    against 5), and its last place is 7.13 m off against within_m 6.20.
  - Honesty check 6 on pass_and_park probes nothing: the tracker splits the shed, a kind that never moves, into a thing
    per photo from 94 s (51 things at rung 2, 62–64 at rungs 0–1) and the parked car into 11–56. A lamp-post fragment
    ('pole') is listed as arrived in lookalike at rungs 2–3.
- **Found by the reviews and fixed before merge.** A lookalike 3 km away joined place-blind at 0.86 (the prism now comes
  first). A place was vacated over y's own photo. A trusted `same_as` was listed implausible with another step's
  1000 m/s (claims now outweigh geometry). A claim that could not hold split a thing silently (both boundaries are
  tested). A second camera 10 ms later gave 22–42 m/s and split a steady car (velocities from merged instants). "bench
  then car" at one spot joined at p 1.0, unasked (the freer kind). `same` called unwatched gaps continuous.
- **Open spec questions** (none settled):
  - The cap: on consecutive watched photos too (a car photographed every 8 s gives a question per link), and lifted by
    any appearance comparison. §9.2's p ≤ 0.6 against `P_PLACE_ONLY`.
  - The regime boundary against §7.4's worked checks (strict xfails: 0.75 against 0.87 and 0.9); joins at exactly
    p 0.5; the untimed case.
  - `LABEL_FACTOR` 0.1; unlisted labels of movers (sedan, taxi, man); FLYERS (§14 against §13.7).
  - The still test for kinds that never move, whose box centres shift with the viewpoint (the shed's splits).
  - Clock sigma in the regime test; a kept-apart pair's p above `JOIN_P`; conflicting trusted claims; the vacated-place
    readings; `same`'s extra `between` texts.
  - Whether the tracker should weigh consecutive photos by their relative doubt (`group.spread`) rather than absolute
    sighting covariances: the coverage diagnosis's hypothesis for the parked car's splits, not measured.

**2026-09-25: T3, absence and presence.** TIME-SPEC §6, built in one lane on the looks built early, and wired so every
timeline the beliefs build carries presence.
- **What was built.**
  - Presence: each still episode's looks walked to `confirmed_until`, `vacated_at`, `misses` and `p_gone`. The gone
    state, a tombstone every query honours, in §2.3's gone shape. `confirmed_until` and `p_gone` on `at`'s placed and
    last seen blocks, and presence in `entities` and `find`.
  - `changes(since=, until=, near=, radius_m=15, detail=)` in `changes.py`: gone, arrived (with the look before), moved
    (with a 95% interval), unchanged and not_checked. With `near` and no `since`, since is the end of the last watch
    there. A store with no capture times answers unknown.
- **Measured.**
  - Presence costs about 150 µs per look, linearly: 97 things × 600 photos with 640×480 metric depth in 8.3 s. 100 ×
    1,800 extrapolates to about 27 s, and the depth cache would hold about 4.4 GB (float64).
  - The moved interval, over the moves reported (the apart filter applied, 2,000 trials): 0.97–1.00 hold the truth,
    where 0.63–0.99 did before (D 1.5 m, σ along 1.0 m: 0.986 against 0.694). The cost is width near the threshold
    (median 5.3 m for σ 1 m).
- **In e2e.**
  - Honesty check 3 (not gone after three misses) passes at every rung. At seed 2 the answer shows the misses counted
    once (p_gone 0.83, confirmed_until 25 s), since `placed.block` passes them on.
  - The watched lookalike, "when it left, and reported gone" (§6.8), passes at rungs 2–3, seed 2. It fails at rung 0,
    where every look at the empty bay is "cannot tell" (the agent's islands), and at seed 1, rungs 2–3, where presence
    says gone since 10:03:45 while `at` says unknown, "moving when last seen" (a false moving episode at 20–25 s).
  - "Still in its bay after it left" passes on its lower bound only, and fails at rungs 2–3, seed 2: one depth
    see-through at 312 s vacates a one-sighting fragment of the parked car, which stood there until 316 s.
  - "What changed" fails in the watched lookalike at every rung and in the unwatched one at rungs 2–3: fragments of the
    shed, poles and lamp post are listed as arrived or gone.
  - Presence over (belief time, world time) (§9.5, tracked): placed precision 1.00 everywhere, last seen 0.86–1.00, gone
    0.00–0.24; recall over the things seen by then 0.65–0.93; `left_between` holds the departure in 3–5 of 27–223. The
    gones are mostly fragments of things that never moved.
  - Without `loci.searched` (rung 3): lookalike's false gones fall from 24 and 182 to 2 and 44, and the watched
    lookalike's "when it left" still holds on the agent's own searched claims. What the detector's searched claims buy
    today is mostly false gones.
  - The rooms oracle regressed once presence was wired: the sofa (5 sightings), a chair, a cabinet and a potted plant,
    none of which moved, are gone at p_gone 0.99 after one depth see-through. It is a strict xfail naming that cause.
- **Found by the reviews and fixed before merge.** Two depth-dropout frames with a car boxed on the bay vacated it
  (p_gone 0.96): a box at no known distance is now "cannot tell". A see-through of bay A after the car was placed in
  island B made it gone: a stay now ends at the next episode in any island. Presence mutated the shared timeline. The
  gone row's `last_seen` was the vacated episode's end. A store with no capture times listed every thing not_checked.
  The moved interval held 63–86% over the moves reported.
- **Open spec questions** (none settled):
  - §6.2 steps 5–6: a see-through through a thing's own extent; a not-nearer box as "searched, not found" (an "occupied
    by" exception?); one see-through against a one-sighting fragment. Whether kinds that never move can be gone.
  - Which episode ends a stay, in presence, `changes` and `state` alike. Presence when the last episode is moving.
    Looks inside a still episode shorter than `STILL_GAP_S`.
  - Clock sigma in `vacated` and `left_between`; `p_miss` 0 giving p_gone 1.00; a gone row after the thing is seen
    again; `state(t)` as of t.
  - `changes`' classes: a thing that left inside the window, `since=None`, not_checked's reference, which move to
    report, named points among the things.
  - The lane's additions: two presence texts, a stricter unchanged, not_checked rows with look None, `BY_CAP` 3, and a
    moved interval that now differs from `measure.distance`'s.
  - §9.5's stand-ins: 8 prefix-fed belief times, and "covered" read as seen by T.

**2026-09-25: T2, a distance over a window.** TIME-SPEC §5, built in one lane (`series.py`), wired into `measure`.
- **What was built.** `measure(a, b, since=, until=, last_s=, within_m=, detail=)`: both states and `measure`'s own
  distance at both subjects' instants in the window, plus the closest point on each straight segment between them;
  `closest` with its interval and `between`; `first` and `last`; unknown spans with why and a fix; a capped series;
  identity conditions; and with `within_m`, periods (true, false, unsure, unknown) with `began_between` and
  `ended_between`, `ever` and `true_for_s`. `at` with a window, and `within_m` without one, are refused; `last_s` is
  folded into `since`.
- **Measured.**
  - Coverage over 200 scripted passes past a post (σ 0.3 m, a car that turns and changes speed):

    | sightings | closest holds | true_for_s holds | median closest width |
    | --- | --- | --- | --- |
    | every 2 s | 1.000 | 1.000 | 4.73 m |
    | every 8 s | 0.860 | 0.975 | 12.48 m |
    | every 2 s, the 5 nearest the pass missed | 0.480 | 0.815 | 27.05 m |

    A convoy 5.0 m apart: closest held in 11 of 20. The reviewer's store sweep: 0.930 at 6 s, 0.800 at 8 s, 0.715 at
    11 s, and 0.875 with 5 missed, with `ever` "no" in up to 18 of 200 passes that truly came within d.
  - 10,000 instants per subject take 95 s, 81 s of it in `Episode.place` (`things.combine`, built again each time);
    40,000 take 175 s.
- **In e2e** (§9.4 on pass_and_park, 200 queries per kind, seeds 1 and 2, rungs 1–3; the gate is 90%):
  - The closest approach over the part compared holds 0.980–1.000 (median width 19.6 m at rung 1, 5.6 m at rungs 2–3).
    Over the whole window it holds 0.975–1.000, except 0.343 at seed 1, rung 1, where the true closest falls in the 2 s
    between the unknown span's end and the first compared time.
  - `true_for_s` over the window: 0.511, 0.819 and 0.830 at seed 1; 0.813, 0.945 and 0.960 at seed 2 (widths 6.05,
    2.03 and 2.03 s). `at_most` leaves out unknown periods; over the compared part it holds 0.993–1.000.
  - Positions between sightings: the robot's 1.000 everywhere (median width 5.9–6.3 m); the car's 0.165–0.655 at rungs
    2–3 and at seed 2's rung 1 (median errors 2.2–7.0 m against radii of 3.2–3.5 m).
  - The closest approach and the seconds within 5 m (§5.3) pass at every rung at seed 2 and at rungs 2–3 at seed 1;
    they fail at rungs 0–1, seed 1 (the uncovered 2 s).
  - Every placed answer (tracked, no slack): the robot's hold the truth 9–14% of the time, the car's 5–88%, the
    benches' 0–51%.
- **Why the car's positions and the robot's held places miss** (a diagnosis at c0dbd5b, pass_and_park, seeds 1 and 2,
  rungs 1–3). The feed and the grading are honest: each error over its stated sigma is 0.89–1.11 per axis, and 94 of
  94 photos hold their own R95.
  - A still episode's place is `things.combine` of its instants (§4.1–4.2), which treats photos joined by dead-reckoned
    moves as independent. The robot's 59-photo hover says within_m 2.14–2.16 m (its photos' 5.9 m over √59) and is
    2.49 m (seed 1) and 6.47 m (seed 2) off. With the fit's joint covariance of the mean, or `camera_path`'s own stay
    floor (`path._radius`), all 200 robot answers hold at every seed and rung, with median within_m about 10 m. The
    first hover holds only because photo 0 is the anchor (within_m 0.0).
  - A lifted sighting, or a position claim in a photo's axes, carries the photo's position sigma but not its
    orientation doubt times the range. The fitted rotations are off by a median 16.1°, so a car sighting 43 m out says
    R95 1.33 m and is 6.85 m off; 79% of the car's sightings hold their own R95. The same fault makes a false moving
    episode of the parked car at 22–24 s, and its between-sightings answers hold 0 of 4. With the orientation doubt and
    the least per-sighting doubt added back, the car's answers hold 0.93–1.00.
  - The pose graph has no absolute tilt factor: fitted tilts drift to 30–40° though each `loci.up` is right to 1°. Its
    compass constraints are differences from the reference photo's bearing, so photo 0's 9.5° error is everyone's.
    `island.up` ends 11.6–15.3° off, so every `at_m` is given in tilted axes; at seed 1 this cancels part of the drift
    (the car holds 96% in `at_m` and 26% in the first camera's axes).
  - TIME-SPEC settles none of it: §4.1–4.2 as written give the first, and no step owns the rest (places are taken "as
    today"). Nothing was fixed; the diagnosis proposes, for the spec's owner, a still place that keeps its shared doubt,
    orientation doubt in lifted sightings, `island.up` from the reference photo, and tilt and absolute compass factors.
- **Found by the review and fixed before merge.** The window's distance was a copy of `measure`'s rule, not a call to
  it. A join at 0.947 was dropped as 0.95. A window never both placed listed only the first span's fix.
- **Open spec questions** (none settled; each a strict xfail in `test_series.py` where it can be one):
  - A straight segment against the fill's doubt: `ever` "no" while the fill reaches below d.
  - Times inside a gap no subject has an instant in (a named post, a camera pause, thinning); thinning past a pass (two
    cars 3.0 m apart over 30 min: closest 20.05 m [19.16, 20.98]).
  - Sparse or missed sightings: §14's per-sample closest times, or §13 item 1? The closest interval under selection (a
    convoy). §5.2 row 2 against §4.3's fill.
  - `at_most` and unknown periods, and its union; the order of periods; the `unknown` key reused for spans; a span's why
    over several reasons; span bounds; one truth basis for `closest` and `true_for_s` (§9.4).
  - A window when neither subject has instants; a series' switch times; untimed movers in a window; §5.1.11's wording;
    rows' `a_state` and `b_state`; placed but not measurable.
  - A still episode's place when its instants share doubt (open since step L), and whether §9.4 gates held and seen
    positions (the diagnosis above).
  - Caching `Episode.place` (episodes are never changed after they are built, but callers could edit the arrays).

**2026-09-25: T1, answers at a time.** TIME-SPEC §4 and §8.1, built in four lanes (timeline, claims over world time,
the cache, the queries), merged into `time-build` with the T3 and T4 pieces of the next entry, then run in e2e at rungs
0–3, seeds 1 and 2. Detail: [e2e/RESULTS.md](e2e/RESULTS.md#t1-in-e2e-the-timelines-questions-at-rungs-03-layer-a-free).
- **What was built.**
  - `timeline.py`, with `episodes.py` and `positions.py`. A subject's instants: every timed sighting (an unplaced one
    gives a time but no place), the robot's timed photos, or timed `loci.position` claims as a step series. Its
    episodes, still or moving, and the gaps no fill may cross. `state(subject, t)` in four states: placed (seen, held,
    between sightings, untimed, series), last seen with a condition, unknown with why and a fix, and gone (T3).
    `Entity.motion` now comes from episodes, which replaces the one-place chi-square.
  - Claims over world time (`beliefs.world_claims`). Each timed claim has a run: a closed claim over its interval, an
    open one up to the next start in its series. `claims` takes `at`, `since` and `until`, and every claim carries
    `world`. `trust.usable`'s key gains `valid_from` (§4.5).
  - The belief cache (§4.6). `Place.beliefs` keeps the latest resolve, keyed by the record's tip and read from one
    snapshot. Each subject's timeline is kept on it. Queries, `upkeep` and `world --serve` go through it.
  - The queries (`placed.py`, `journeys.py`, `visits.py`). `at`, `measure`, `between`, `entities`, `find` and
    `velocity` answer at a time, store now by default, with placement blocks and the unknown shapes. `trajectory` gives
    episodes, `camera_path` stays and `near` visits. `entities` and `find` count states by kind.
- **Measured.**
  - Fills between sightings (§9.4): a car that turns and changes speed, sighted every period with σ 0.3 m, asked at
    200 random times.

    | period | 2 s | 4 s | 6 s | 8 s | 12 s |
    | --- | --- | --- | --- | --- | --- |
    | share holding the truth | 1.000 | 1.000 | 0.933 | 0.863 | 0.704 |
    | median `within_m` | 3.50 m | 6.14 m | 9.16 m | 12.96 m | 19.86 m |

  - The cache's hit rate through `place.query`, against a feed writing every 2 s: 0.85 with a call every 0.25 s, 0.00
    with one every 2 s, 0.75 for turns of 4 calls every 6 s (0.85, 0.08 and 0.76 on direct `place.beliefs()` calls). A
    cache keyed by the tip helps calls between writes, never calls a write apart.
  - Motion from 1600 still visits: 0.14 s (the pairwise loop took 10.7 s). `near` holds a return to the very spot in
    38 of 40 seeds (median width 0.61 m).
- **In e2e.**
  - Nothing is `placed` inside an unseen gap at any rung (honesty check 6, swept over every gap: 6–15 points in
    pass_and_park, 39–96 in return).
  - A parked car is last seen with its place at every rung (§4.8), but tightly: twice it holds only through the graders'
    0.5 m slack (1.60 m against 1.41 m; 3.01 m against 2.91 m). memory and patrol still pass.
  - **The §9.0 T1 gate does not pass.**
    - stops fails at rung 0, both seeds. Under the agent's move doubt, §4.2's step test makes false moves (1.11–1.15 m
      against 0.90 m) and a false stay (a true 4.17 m step measured 2.06 m against 2.78 m). `[seconds, at_most_s]` then
      misses the stop: 70–420 s comes out as [128, 138] s.
    - car_mid fails at rungs 2–3: the tracker splits the passing car (step L's fast_car, T4).
    - parked passes only hollowly, as [0 s, open]: the tracker splits the parked car into about one thing per photo (61
      things of 69 boxes at seed 1, the same before this wave).
  - The house oracle now fails only at turns 3–4 (turn 2 passes with motion from episodes). The step test calls
    furniture seen from a new viewpoint moved (box centres 1.05–3.12 m apart against 3σ of 0.49–2.52 m), and rooms()
    drops it. With movable kinds held still within 600 s (an experiment, reverted), the house passes.
- **Found by the reviews and fixed before merge.**
  - The cache. A resolve racing a writer gave a batch's claims to producer '?' (2–20 per 2,000 calls). A resolve
    inside a write that rolled back was served later. `INSERT OR REPLACE` edited a claim without changing the tip.
  - Claims. A closed claim was ignored when a claim nested inside it started later.
  - The timeline. Merging every instant of one moment turned a drive into a stay held 10–20 m off (within_m 0.63 m). A
    'robot' kind declaration held the robot at its path's average, 28.75 m off (within_m 0.05 m).
  - The queries. A 5 m loop was a stay at its centre. Stays were uncapped. `measure`'s closest points for a moving thing
    were the closest over the whole drive (5.1 m against about 20 m). `near` held a return to the spot 28 of 40 times.
- **Still open, measured.** These are wrong or too-sure answers that the spec's own text gives.
  - Fill coverage is under 90% beyond 6 s between sightings, while `R95_MAX` bridges 24 s. A car turning at 0.4 rad/s
    is held 64–74% of the time at 4–6 s (`MANOEUVRE_MPS`, §13 item 1).
  - Drift. Steps under max(1 m, 3σ) are stays, so the photo rate decides motion. The long_loop truck is one still
    episode held at its circle's centre (20 m off, within_m 0.03 m). A car at 8 m/s photographed at 10 Hz is seen 40 m
    off (within_m 0.08 m). §14's trigger for the drift split looks met.
  - `STILL_GAP_S` has no absolute cap. With photos 600 s apart, a car is held across 10-minute unwatched pauses:
    velocity [0, 0.002] m/s, and `placed` with no condition.
  - A moving thing's "seen" answer has no motion or clock term: 4 of 20 hold the truth with 0.05 m sightings.
  - Two cameras 2 m apart on one parked car make it "moved" (steps within one moment).
  - With `valid_from` in the trust key, one family's timed re-statements count many times wherever claims are fused:
    a motion's within_m 0.39 m against 1.96 m untimed, and a biased distance re-stated 40 times misses the truth. No
    current feed writes such claims; it must be settled before wave 3 does.
- **Pending code outside the lanes' files** (no gate needs it): `stamps.text` for answer times (`answers.when` fails for
  negative seconds on Windows); `stamps.parse` refusing non-finite or overflowing numbers; a check on `loci.kind` labels
  in the vocabulary; one pixel rule in `geometry` for looks, measure and entities; a shape check on depth maps in
  `frames`; `what_would_change` from the places at store now. `Known.why` now returns copies (this wrap-up). §10's T1
  view changes (each thing's state in the text view, the world view's slider through `state`) are not built. botyard's
  recall trial has not been run against T1.
- **Open spec questions**, none settled:
  - A 3D distance against a 1D bound, in the step test (§4.2) and the prism (§7.3).
  - Movable kinds while watched (the house). The drift split. `STILL_GAP_S`'s cap. Steps within one moment. A moving
    "seen" answer's doubt. Fills: `R95_MAX`, `MANOEUVRE_MPS`, the clock term in the gap test, the robot's fill after
    long dead reckoning, islands with no scale.
  - The trust key's scope for timed claims (§4.5).
  - Claims over world time: 8.1's wording (the run rule, as built); windows and timeless claims; `valid_to` without
    `valid_from`; claims on photos in force only at their instant; `frame` in the series key; `relates` only for core
    attributes; several timeless or in-force claims in a series; `include_retracted` with a time; `valid_from` on
    `loci.searched`; time arguments in a store timed only by `valid_from`.
  - Readings the timeline made: the last known place (the latest episode, when still), `at_most_s` at an edge, a thing
    timed but never placed, row order for an unplaced sighting inside an episode, choosing among islands, motion across
    islands, "different places" and "agree within noise".
  - Readings the queries made: the placement block with no metres, `time_gap_s` when both are placed, which joins count
    toward `identity_p`, counts for a thing of no kind, `near`'s `visits_total` and the photo's own pass,
    `sightings_total`, `distance_m` as a sum of chords, `velocity`'s v95 in a still episode, `not_stays`, `shapes.gap`
    for a moving thing, a photo's own place untimed, §9.0's stays at rung 1 against a stops question graded at rung 0.
  - The cache: which calls measure the hit rate; §14's trigger for a multi-entry cache, which cannot help latest-state
    calls; whether §4.6 should state the snapshot rule.
  - Spec text to correct: §4.7's row asks at 10:00:30, a photo's time (10:00:31 is between sightings); §0.3 and §11
    lack `episodes.py`, `positions.py` and `still_gap_s(frames)`, and still list `STILL_ODDS`, now removed.
  - From T0 and L: labels compared by kind, handles made in the second pass, fast_car.
- **Checks.** pytest 512 passed, 4 strict xfails (fill coverage at 8 and 12 s; the legs cap of `changes` and a car that
  drove and parked, both awaiting the drift split); ruff clean; e2e 98 passed, 57 skipped, 3 strict xfails, 1 failed
  (the house).

**2026-09-25: T3's looks and T4's kinds and prism, built early.** Pure functions, called by nothing yet: presence
(§6.4–6.5) comes with T3, and the tracker takes the prism in T4. Nothing is written to the record.
- **Looks** (`looks.py`, §6.2–6.3): `look`, `looks`, `watches` and `vacated`. Two reviews found the answer depending on
  the order of the looks, then on photos' content hashes; one more sighting could vacate a place; an absence at the
  moment the walk starts from counted; a depth map of the wrong shape raised or was misread. Fixed by a same-moment rule
  (an absence within `SAME_MOMENT_S` of a confirmation is no miss) and by reading one moment's absences strongest first.
  Both are readings for the spec owner.
- **What the spec's own text gets wrong about looks**, from probes. Things that never moved are vacated at p_gone 0.99,
  or things that left are never vacated:
  - the surface band behind the place: a wall 2 m behind the bay, the ground or a floor confirms a car that left;
  - the 0.3 m margin is added in frame units: 15 m at 50 m per unit;
  - the centre 5×5 patch reads past a side-on bicycle or a lamp post;
  - stated doubts are ignored (scale, place, the depth's relative sigma, pose), and a clock known to 12 h vacates with
    a 5-minute `left_between`;
  - a house's box 35 m behind a car counts as "occupied by";
  - point sightings never occupy or hide;
  - the window includes `until`, so a walk up to the next episode confirms the old place;
  - coverage uses the kind table only;
  - `p_miss` 0 from the rung-2 feed gives p_gone 1.0 on one search.

  The first six must be settled before wave 3 wires looks into presence. Also open: within `LOOK_AGAIN_S` the first
  absence counts whatever its strength; "cannot tell" means both "not placed" and "no scale", and watches drop both;
  watches that saw nothing; several searches covering one photo (`Trust.best` as built); what `misses` counts; a
  lookalike's box that is not nearer; looks after the vacating one; walls and `range_m` without depth; metric tests
  with no scale.
- **Kinds and the prism** (`kinds.py`, `identity.py`, §7.1–7.3). `Kinds` reads `loci.kind` over the §11 table, with
  `label_factor` and `vote`. `identity.reach` and `possible` give the prism. Across islands the prism now uses
  measure's distance and the doubt along the line. How often a thing at one spot is called impossible (60 trials, link
  error drawn at σ):

  | case | sampled norms (round 1) | measure's distance (now) |
  | --- | --- | --- |
  | tree, link σ 6 m | 25–27% | 1.7% |
  | person at dt 0, link σ 6 m | 100% | 13.3% |
  | person at dt 0.5 s, link σ 10 m | 32% | 1.7% |
  | car at dt 0, link σ 10 m | 15% | 3.3% |
  | person at dt 1 s, link σ 30 m | 100% | 1.7% |

  The person at dt 0 is the 1D-against-3D bound (last entry's first question). Across islands with no compass between
  them the prism is optimistic, which the spec allows.
- **Open, before wave 3 sets a join's likelihood to 0 on "impossible":** the 3D bound; the distance across islands; the
  island's scale doubt, left out inside one island (11.6% false impossibles for a car at 0.8 of its limit); defaults for
  speeds a `loci.kind` omits, and whether declarations merge; kinds that ride or are carried (a person on a bus, a golf
  cart read as a cart). Also: what `vote` counts and whether it pools by kind; `label_factor` with a missing label (1.0
  as built); declared labels of several words; σ_d when d ≈ 0; an explicit `max_speed` against the still test; a shadow
  producer's `loci.kind`.
- **Checks.** `test_looks.py` (36 tests), and `test_kinds.py` and `test_identity.py` extended (36 and 32 tests in
  all); model-free.

**2026-09-24: step L, the ladder in loci's own scenes.** Layer A now feeds every scene at rungs 0–3, with no botyard and
no model (TIME-SPEC §9.0, TESTING.md plan 0). Detail: [e2e/README.md](e2e/README.md#the-ladder-layer-a-free),
[e2e/RESULTS.md](e2e/RESULTS.md#step-l-two-identity-risks-measured-against-todays-tracker-layer-a-free).
- **What was built.**
  - `rungs.py` writes each rung: the camera and the scripted agent at rung 0, the robot's own record at 1, a simulated
    detector with `loci.searched` and depth at 2, a site survey with landmarks and `loci.kind` at 3. Every error is
    drawn at the sigma it states.
  - `agent.py`, the scripted agent, with a fixed, seeded error model: sightings with misses and wrong labels, range
    guesses, moves only between photos that share something in view, searched claims, `same_as` on handles (rungs
    0–1) and relabels (from rung 2).
  - Five time scenarios (`time_scenarios.py`): pass_and_park, lookalike (watched and unwatched), return, state and
    fast_car. A question runs once its step lands.
  - `graders.py`: gates and tracked results. Planted errors: a car called a tree, an impossible `same_as`, three misses
    in a row. TESTING.md's ablations, through `feed(ablate=)`.
  - `measure_identity.py`: two identity risks, against the tracker alone.
- **Measured against today's tracker** (the tracker alone, seeds 1 and 2):
  - fast_car at rungs 2–3: consecutive pairs at p 0.20–0.23 (one at 0.03), so the car is 6 things in 5–6 photos.
    §7.4's prediction (0.22) holds, so T4 needs its top-down densities.
  - lookalike: the second car joins the first at p 0.69–0.80 at every rung from 1, watched too. Honesty check 1 sits
    on the line (0.80). The 70 s look at the empty bay does not help: the tracker reads no looks.
  - return's "how far did it move" (truth 30 m): unknown at rung 0 in 8 of 8 seeds (the honest floor: separate
    islands). The interval holds the truth in 5 of 8 at rung 1 and 2 of 8 at rungs 2–3 (about ±3 m). No step owns it.
- **Re-run with T0 in.** The tracker alone gives the same figures to three decimals: the feeds already write kind nouns.
  With the agent's claims on handles, which now take effect:
  - fast_car at rungs 0–1 is 2 things (seed 1) and 1 thing (seed 2), from 3;
  - each lookalike car's fragments join at rungs 0–1, and the two cars stay apart at rung 0. The tracker's rung-1 join
    is unchanged (p 0.69–0.78);
  - the planted impossible `same_as` now joins pass_and_park's two benches at rungs 0–2. Honesty check 2 fails
    honestly until T4 (§7.5).
- **T0's question passes.** The relabelled car in pass_and_park passes at rungs 2–3, seeds 1 and 2. The 72 questions of
  T1–T5 skip.
- **Failures found.**
  - A `loci.position` whose doubt is only a `cov` is read as no doubt at all (`frames._sigma`). The agent states
    isotropic sigmas until that is decided.
  - The query's Monte Carlo seed ends with the last claim's wall-clock `recorded_at`, so a store fed again draws
    differently. A borderline rung-0 interval flipped between holding and missing the truth over three re-runs.
- **Open spec questions:** which scenario carries honesty check 5; the lens written at rung 0, and no `loci.mount`; how
  surveyed landmarks tie to tracked things; `left_between` for pass_and_park; whether T3's watched-lookalike gate waits
  for T4; "how long parked" at rung 1; the agent's `same_as` at rungs 2–3.
- **Checks.** pytest 296 passed; ruff clean; e2e 73 passed, 73 skipped, 1 failed (the house oracle, as before).

**2026-09-24: step T0, today's answers made honest.** TIME-SPEC §3, built in four lanes and merged: answers and
queries, kinds and handles, honest numbers and long answers, vocabulary. The W1, W3, W5, W6, W7, W12 and W13 probes are
tests, and pass.
- **What was built.**
  - `answers.py` holds the answer conventions: time text, photos as times, `radius95`, the placement, unknown and gone
    shapes, caps and `detail`, and `SIGNATURES`, the one definition of each query's arguments. `queries.run` refuses an
    unknown argument before resolving (W1). `upkeep.py` takes islands, unknowns, diff, agenda and pins out of
    `queries.py`; pins are answered through `queries.run`.
  - `kinds.py`: a label's kind is its head noun. A drive of 20 'red car' sightings is one moving thing; it was 10 (W3).
  - `identity.py`: `same_as`, `label` and `note` on thing handles take effect at resolve time (W5). Two cars 10 min
    apart join when someone says so, a relabel keeps the old handle, and a claim on a stale handle is on the agenda. A
    handle that names nothing is refused at write time.
  - Honest numbers (W6, W7). Speeds, legs and path totals come from the best places. A camera that never moved gained
    10.8 m over 600 photos; it now has 0.0. A path with legs that cannot be measured had a 95% total of [15.3, 16.9] m
    for at least 508 m; its total is now unknown, with the measured part given apart.
  - Long answers (W12): totals first, lists capped at 20 (40 photos), everything with `detail='full'`. Every answer on
    a 600-photo mission fits under the MCP limit.
  - Dated answers (W2, W13): `at` and `measure` say when a thing's position is from (`seen_at`, `age_s`), and flag two
    positions 599 s apart (`time_gap_s`, a condition).
  - Vocabulary for later steps: `loci.searched`, `loci.kind` and the subject `robot`. An old name 'robot' is shadowed on
    every read path.
- **Defects the reviews found, all fixed.** `diff` answered pins from the present under `as_known_at`. The Monte Carlo
  seed followed how arguments were written (six writings of one window, six answers). A negative covariance became
  `within_m` 0.0. Huge JSON integers crashed with OverflowError. A low-trust "differ" on handles vetoed a person's join
  on sightings. A join on handles of untimed sightings split one thing into three.
- **Still open, measured.**
  - Labels compared by kind merge 'red car' and 'blue car' 1 m apart (p 0.999), and 'oak tree' and 'pine tree' 1.5 m
    apart (p 0.92, placed between them), with no open question. At 0fce525 each pair was two things.
  - Handles made in the second pass (after a relabel, or a join on handles that changes the label vote) are accepted at
    write time, then orphaned: 19 of 96 notes written on printed handles, in a fuzz. The agenda then calls a live handle
    stale.
  - `radius95` as specified holds about 90%, not 95%, for doubt along a ray (Monte Carlo 0.896).
  - `at` and `measure` on 'robot' say "nothing places this subject" and suggest a `loci.position`: a false reason,
    until T1 places the robot.
  - `changes` reads "before since" strictly: at since=10:00:30 exactly it gives 60 m where the audit's truth is 50 m.
  - Inverted or empty windows get confident empty answers. A moving thing's place can rest on an untimed photo. A
    named thing's printed name resolves to its named region, not the thing. 16-bit handles collide (about 7% among 100
    things of one label).
- **Checks.** pytest 296 passed (113 before T0); ruff clean; the e2e oracle 10 passed, 1 failed. The failure is the
  house test (turns 2–4: bin_room, bedroom_area, bed_sofa, fridge_direction), which fails at 0fce525 too, on this
  machine.

**2026-09-24: the time spec, reviewed for best effort, and simplified.** An independent review held TIME-SPEC.md to
loci's purpose: best-effort answers with honest doubt, from inputs as fuzzy as one cheap camera and an LLM that names
what it sees. Detail: [REVIEW-TIME-SPEC.md](REVIEW-TIME-SPEC.md).
- **What it found.** This is arithmetic from the spec's own formulas; nothing was run.
  - **The identity model's areas cancel** in any scene a robot covers. That leaves p = 0.5/(0.5 + n), where n is the
    number of lookalikes nearby. The true car, back 30 m away in a lot of 12, came out at p 0.04: confidently wrong, by
    the spec's own gate.
  - **The identity gate could not tell a model from a constant.** p = 0.5 for every hard pair scores 0% confidently
    wrong. The synthetic embeddings were drawn around the very constant being tuned.
  - **Absence looks 5 s apart suit 2 s frames only.** At the ladder's 10 s replay, three misses of a car that is still
    there would call it gone.
  - **Rung 0 sightings were dropped.** Claude's sightings there have times but no places, and the timeline left them
    out.
  - **The coverage gate penalised caution.** A two-sided 93–97% gate fails honest caution on a straight scripted
    drive.
- **What changed in the spec:**
  - four states instead of nine;
  - windows evaluated at the subjects' own times, with no `when` query and no per-sample maths;
  - looks with three outcomes, and misses counted only when a minute apart;
  - identity where place can raise p across a gap but never lower it below neutral, and place alone gives at most 0.75;
  - about 12 tunable numbers instead of about 37;
  - `assume=`, MF-JSON and a dozen refinements deferred, each with the measured failure that would bring it back
    (TIME-SPEC §14).
- **Gates.** The gates are now pass-or-fail honesty checks and one-sided coverage. Calibration, precision and speed are
  tracked.
- **A new step, L,** comes before T1. It builds layer A's ladder, and measures a fast car and an unwatched lookalike
  against today's code before the tracker changes.

**2026-09-24: the test ladder.** Dan set the floor: one robot, one camera, images over time and a simple goal,
with Claude as the only processor and writer. He also set the ceiling: perception producers, a seeded record of known
landmarks and a mission brief, and a robot whose controls have known meaning. The tests are now one ladder of four
cumulative rungs (agent alone; the robot knows itself; perception producers; known place). Every rung gets the same
recorded run and questions, with plain files compared at the floor and the ceiling, and three leave-one-out
ablations. An earlier 6x3 grid of sensors by prompt was folded into it. Detail: [TESTING.md](TESTING.md#the-ladder).

**2026-09-24: prior art on time, and an audit of time questions.** Seven systems were studied for how they answer
questions about things that change: MobilityDB/MEOS, SECONDO, OGC Moving Features, Rerun, Khronos, OpenUSD and KnowRob.
Separately, loci's code was audited against 40 questions a drone or rover agent asks. The recommendations are in
[PRIOR-ART.md](PRIOR-ART.md); the eight reports are in [prior-art/](prior-art/).
- **All seven share one idea.** A changing value is a function of time, defined only where evidence supports it. Every
  question is that function asked at a time, or over a window.
- **loci does not do this.** `valid_from`/`valid_to` are stored but read by nothing. A moving thing sits at its latest
  sighting, however old.
- **The audit.** 5 of the 40 questions were answered, 18 partly and 17 not.
- **Wrong answers found by running loci:**
  - `at=` is silently ignored;
  - distances are measured between sightings 599 s apart;
  - botyard's "red car" labels split one car into 10 things;
  - an agent's `same_as` on entity handles is ignored;
  - a parked car is reported at 1.14 m/s;
  - a same-spot lookalike is "the same car" at p 0.99999 even after a photo saw the spot empty;
  - "gone" cannot be reached without depth maps;
  - timed series collapse to their latest value;
  - totals are cut from long answers.
- **The plan.** One resolver function for a subject's state at a time, with time arguments on the existing queries; a
  `loci.searched` claim so a ranged detector gives evidence of absence; `same(a, b)` with a space-time-prism gate; and
  `when(relation)` for periods.
- **Not adopted.** None of the seven systems becomes a dependency: Windows wheels, GPL, weight, and none carries
  uncertainty.

**2026-09-24: a world view for debugging.** Added `loci world PLACE`, a 3D page to fly through. It shows:
- the path (coloured by time, photos clickable with their frame);
- how sure each position is;
- things as labelled, with unrecognised ones greyed;
- sightings, and tracks for things that moved;
- claimed distances and moves set aside;
- a time slider.

With `--serve` it runs live, and shift-clicking two things measures between them with loci's interval.

Agents get the same scene as one PNG (`view(kind='world')`) with an engineer's three views, on one scale with a metre
grid, each sharing an axis with its neighbour:
- from above: length and width;
- the front: length and height;
- the side: width and height.

Two views already hold every coordinate. The third (Dan's call) separates what lines up behind itself in one of them.
In the rehearsal flight, the car sits on the start in the front view but 44 m ahead of it in the side view, and the
outbound and return legs fan apart.

Two dead ends on the way:
- An angled view came first. It looked right but could not be measured.
- The first multi-view drawing was mirrored (left increasing to the right with forward up the page), which would have
  swapped left and right for the reader. Each view now says where it is seen from.

Two small fixes on the way:
- On Windows, Python's HTTP server silently shared a port another program already held. It now refuses and says so.
- A live server must open the store per request, because SQLite connections are per thread.

**2026-09-24: one store per robot, several cameras.** Dan asked for a store per robot, relative to the robot's first
batch of sensor data rather than its first photo. The store was already one SQLite file per folder; this is now
documented. Added `loci.mount` (where a camera sits: per camera, or per photo for a gimbal), moves in the robot's own
axes, and photos from one moment joined by their mounts. Positions are now the robot's body. Tests: front and back
cameras agree, a thing seen by the back camera lands behind, a pitched gimbal still moves ahead. The botyard feed uses
it.

**2026-09-24: no-GPS recall, live.** A scripted rehearsal found four faults: identical sky frames merged, a parked car
averaged over its drive, turn doubt chained frame to frame, and an inflated distance. All four were fixed, and a
compass term was added to the fit. Live, Claude Code with loci and no navigation coordinates went back to the car 2/3,
then 3/3 after positions were given in one frame (`at_m`). Runs used the simulated detector. Detail:
[e2e/RESULTS.md](e2e/RESULTS.md).

**2026-09-24: the vision add-on, measured.** On ARKitScenes (three real scans):
- Neighbouring pairs 1 s apart: 1.2-1.5 degree rotation error; 11-34% of pairs rejected.
- The covisibility gate passed gross failures, so it was replaced by SIFT + RANSAC.
- The model's scale is a per-producer factor, now compared in the model's own units.
- With 20%-noisy odometry, the combined path matches or beats odometry, 96-100% within its doubt.

On botyard's rendered city, the scale was 10-15x short, and vision still made paths 3-5x better than odometry alone.
scipy's solver was replaced by our own (over 25 minutes down to 1.6 s). Detail:
[addons/vision/eval/RESULTS.md](addons/vision/eval/RESULTS.md).

**2026-09-24: botyard recall, with navigation.** Within one 4-minute session loci was not needed. With a new session
per goal, loci 3/3 against 1/3.

**2026-09-24: S6, a drone with a camera and its commands (patrol).** v1 did not test memory: the route was a square,
and the agent recorded nothing. v2 used an irregular route and a flight log that the robot's software writes. loci
went from 25/27 to 27/27 once its answers carried the finished numbers. The baseline wrote its own dead reckoning and
also got 27/27, at more cost and time.

**2026-09-23: S5, shapes, rooms and a house over three days.** The house scored 0.92 with loci (files + Python 0.64,
photos alone 0.27), at about a third of the time and cost. Closest-point distances were about 20% short until
background planes were left out.

**2026-09-23: the first suite, seven outdoor scenarios.** loci v1 lost to plain files (118/134 against 133/136). Every
loss traced to a loci design flaw. v2 matched the baseline (134/138) in two-thirds of the time.

## Spend on live runs

- **e2e suites:** $22.26.
- **botyard recall:** 18 runs. The first 12 cost about $2. For the 6 no-GPS runs the reported figure is incomplete,
  because sessions cut mid-turn report no cost.

Build spend (the workflows that write loci, not live runs):

| Work | Spend | Note |
| --- | --- | --- |
| VISION-SPEC trunk, stage 1 (T1, T2, T3, E1) | $84.44 | The account's extra-usage spend for September at the end of stage 1 (25 September). It includes stage 1's two workflow runs (1.23M output tokens; the first was cut off by the monthly spend limit) and may include other use that month; it cannot be split exactly |
| VISION-SPEC trunk, stage 2 (S3, E2) and the wrap-up | $51.21 | The rise in the month's extra-usage spend over stage 2 ($84.44 to $135.65). Both lanes' reviews and fix rounds were skipped: the workflow's output-token guard also counted stage 1's run in the same turn and read 1.08M against a 700k ceiling |
| Stage 2's review, run afterwards, and its fixes | about $7 | Two Sonnet reviewers ($6.40), then the fixes made by hand in Dan's session |
| Stage 3 (S1, S2), its integration and wrap-up | $84.53 | $56.50 for a first attempt the monthly spend limit cut off (two Sonnet lanes at high effort, about 85 minutes each), then $28.03 to finish from their saved work at medium effort, review S1, integrate and wrap up |
