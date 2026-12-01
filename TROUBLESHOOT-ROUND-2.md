# Round 2: make what loci returns as good as the context it replaces, at less cost (plan, 19-20 October 2026)

**The point.** A free read of round 1's finished sol runs (step 0, §1, already done) says why capture rose but answers did not.
(1) loci's own per-look cost makes the loci arms compact 1.7-2.5 times as often as `none`, which moves about a third of the memory
questions from "evidence still in context" to "evidence lost"; on those, the answer from loci scores half what the in-context answer
does. That one class costs each loci arm about 0.08 a question, more than its whole deficit. (2) Where both arms lost the evidence,
loci recovers part of the loss (V0 +0.10 a question), limited by its stored positions: 0.20-0.33 m from the asked point against
0.10 m for the same agent looking at the frame. (3) The agent does **not** trust loci over its own context: with the evidence in
context it answers from the frame and ignores loci's point; round 1's reading of the `ego_mem` loss was wrong (§1.3). Round 2
therefore tests one stack, general to any robot: **evidence re-look** (recall returns the frame of a thing's last sighting, so the
agent re-estimates at in-context quality) plus **lean writes** (only new or changed things, slim calls and replies, honest doubt).
Sol high at 25k; developed on round 1's 19 lost-evidence cases, paired with their existing `none` and V0 runs; confirmed on about
30 fresh cases chosen by a `none` screen before any variant runs. Estimated cost 17 quota points plus a 3-point reserve, of the 25
allowed.

---

## 1. The diagnosis (step 0: free, done 19 October; scripts archived in `benchmarks/results/stbench/20261019-r1-codex/round2-step0/`)

Data: `benchmarks/results/stbench/20261019-r1-codex/sol25k/{none,loci,loci-v1,loci-v4}` (sol high, 25k, the 30 cases every arm
finished), `context` from the 50k folders (it never compacts), release-060 gold, Codex session logs. Codex compacts remotely and
encrypts the summary, so what `none`'s summary kept cannot be read; nothing below needs it.

### 1.1 Where the score goes: whose compaction removed the evidence

Every answerable memory question (the `arms.py` families, with evidence frames; 88 in 27 cases) is classed by whether `none`'s
compactions, the loci arm's, both or neither fell between its last evidence frame and the moment it was asked (`s0_decompose.py`).
Contribution = the class's summed difference over all 88 (so the rows add up to the total).

| class (evidence removed by) | V0: n, arm − `none`, contribution | V1 | V4 |
| --- | --- | --- | --- |
| both (the round 1 fixed set, nearly) | 35, +0.10, **+0.040** | 38, −0.03, −0.014 | 38, +0.05, +0.022 |
| **the loci arm only** | 26, −0.26, **−0.076** | 33, −0.23, **−0.085** | 32, −0.22, **−0.081** |
| `none` only | 3, +0.21, +0.007 | 0 | 0 |
| neither | 24, −0.05, −0.013 | 17, +0.19, +0.036 | 18, −0.01, −0.002 |
| **total, a question** | **−0.042** | **−0.063** | **−0.062** |

- The arm-only class is almost all `ego_mem` (23-24 questions an arm), asked a median 12 frames after the evidence. `none` still had
  the frame: +0.52, median error 0.11 m. The loci arm had compacted, read loci before 22-24 of the 23-24 answers, and scored +0.23
  to +0.28 (error 0.17-0.27 m).
- On the long cases (heldout-16) `none` lost the evidence of 2 of its 20 `ego_mem` questions, the loci arms 13-15. That, not trust,
  is the heldout `ego_mem` gap round 1 reported (`none` +0.51 against +0.23 to +0.30).
- On the fixed set (38 questions in 19 cases), the share of the loss recovered, (arm − `none`) / (`context` − `none`) pooled over
  questions, is V0 0.31, V4 0.14, V1 −0.09. `context` − `none` there is +0.334 [+0.136, +0.532] over cases: the loss is real at 25k.
- The class sizes are an outcome of each arm, so the split describes where the deficit sits; it does not prove cause.

### 1.2 Why each look costs so much (`s2_growth.py`, Codex session logs, tokens a frame served, mean of 30 cases)

| | `none` | V0 | V1 | V4 |
| --- | --- | --- | --- | --- |
| frame (image, header, the call) | 514 | 514 | 512 | 512 |
| remember: the agent's call (of which reasoning); loci's reply | — | 97 (18); 53 | 240 (28); 181 | 236 (28); 189 |
| recall: call + reply | — | 60 | 98 | 103 |
| answers | 25 | 13 | 9 | 9 |
| **context added a frame (x `none`)** | **539** | **736 (1.37)** | **1,041 (1.93)** | **1,051 (1.95)** |
| fixed prefix; context right after a compaction | 2.9k; 5.5k | 4.9k; 8.0k | 5.0k; 8.5k | 4.3k; 7.9k |
| compactions a case (x `none`) | 3.2 | 5.3 (1.66) | 7.9 (2.47) | 7.7 (2.41) |
| seen items a remember (share re-sighted); remembers a frame | — | 2.1 (80%); 0.50 | 9.3 (93%); 1.00 | 9.3 (94%); 1.00 |

Compactions follow from growth and room: room is the trigger (about 24k) less the restart floor, so V0 has 15.9k against `none`'s
18.3k and fills it 1.37 times as fast; the product, 1.57, is close to the observed 1.66. V1's cost is re-listing: 93% of its items
restate things loci already holds (as bare handles, so cheap each, but 8.7 a frame), every look is a call carrying `self`, `note`
and `time`, and loci's reply echoes every handle back (181 tokens a frame). New things cost little: V1 records 0.66 new things a
frame against V0's 0.21; at the 150-190 characters an item luna's arguments measured (about 80 tokens), that is about 35 tokens a
frame (an estimate). Breadth is affordable; re-listing and per-call overhead are not.

### 1.3 What the agent does with loci's positions (`s4_egomem.py`, `s5_radial.py`; `ego_mem` offset answers)

For each answer, the robot's pose at the ask turns the answer and the gold into map points; the loci point the agent most likely used
is the map position printed in that ask's recall replies nearest its answer (22-24 answers an arm with the evidence lost, 11-12 kept:
small counts, read as such).

| median, metres | V0 | V1 | V4 |
| --- | --- | --- | --- |
| evidence lost by the arm: answer error; loci point's error; answer's distance from that point | 0.19; 0.31; 0.15 | 0.20; 0.20; 0.20 | 0.30; 0.33; 0.16 |
| evidence kept: answer error; answer's distance from loci's nearest point | 0.22; 0.37 | 0.10; 0.42 | 0.10; 0.22 |

- When the evidence is gone, the agent answers next to loci's point (about half within 0.15 m), and its error is the stored error.
  The stored point is not systematically farther than the asked nearest point (median +0.05, −0.01, +0.07 m), so the gap is scatter
  in the write-time estimate, not centre-against-surface.
- When the evidence is in context, V1 and V4 answer at 0.10 m and depart from loci's point by 0.2-0.4 m: they use the frame. V0's
  0.22 m there is its own estimate, not loci's (it departs 0.37 m). **Trust in loci over the context is not the leak.**
- V1's "a kind and a rough place is enough" made positions rougher: stated sigma median 0.30 m (V0) against 0.50 m (V1, V4; p75
  1.0 m); on fixed-set `object_where` V1 erred 0.27-0.40 m against V0's 0.09-0.13 m and scored −0.42 below V0 on the long cases.

### 1.4 The diagnosis, ranked

1. **loci's context cost, through extra compactions** (largest: −0.08 a question in every arm). Per look, the write (call + reply)
   and the reads add 37-95% to the context a frame adds without loci; the fixed prefix and a longer summary shrink the room by 2.4-3.0k.
2. **The precision of what loci returns** (sets the recovery on every lost question): the stored position is the agent's quick
   write-time estimate, 2-3 times the in-context error; the score's need for an offset is 0.15 m.
3. Capture (round 1's target) still matters (asked kinds held at ask time 48% V0, 58-59% V1/V4), but it was not the binding limit.
4. Not supported: trust in loci over the context (§1.3); how recall presents doubt and age (the agent already weighs loci against the
   frame correctly); the ego-offset arithmetic (answers sit within 0.15-0.20 m of the point it used).

The arithmetic that sets the target (inference): if loci makes an arm compact r times as often, the arm-only class grows to about
(r − 1) times the both-lost class until most questions are lost (observed: 0.74 at r = 1.66, 0.87 at r = 2.47). The arm breaks even only if its recovered score on lost questions approaches the in-context
score, or r approaches 1. So round 2 raises recovered quality (re-look) and cuts r (lean writes) together.

---

## 2. Candidate changes

| Change | Leak it answers (measured) | Layer | Generality | Round 2 |
| --- | --- | --- | --- | --- |
| **E. Evidence re-look**: `recall(id=..., evidence=true)` returns the image of the thing's latest sighting that cited a file, with that sighting's time and the agent's recorded pose; an unknown file name's error lists the newest files | stored error 0.20-0.33 m against 0.10 m in context (§1.3); makes a lost question nearly as good as a kept one | loci (server image replies, recall, an error) + STB glue (frames on disk) | any sensor file the robot keeps (VISION §7: re-read old looks); no pixel processing in loci | **in the stack** |
| **W. Lean writes** (core text): remember after a look that shows something new or changed; every new nameable thing, each instance, small things too; a known thing only when it moved, changed state or is seen better; honest doubt; `self` when moved; `note` when the plan changes; cite the sensor file | re-listing 93% of items; 1 call a frame; σ 0.50 m under "rough place" (§1.2, §1.3) | loci core | no setting named; a forest drone records new trees, a moved vehicle, a closer view of a trail sign | **in the stack** |
| **R. Reply diet**: a remember reply names only new items' handles, rewrites and refusals; a duplicate hint once per pair; no no-op change lines ("open -> open", seen in round 1's briefs) | reply 181-189 tokens a frame (V1, V4) | loci replies | general | **in the stack** |
| **L. V4's lean schema and nearest-words miss**, with the `not_seen` form lines restored | prefix −0.6k; luna V4 had 8 `not_seen` refusals without them | loci tool text, search | general (VISION §5) | **in the stack** |
| Keep from V1: breadth for new things, each instance, "recall first when your context begins with a summary" (re-grounds 85-89%) | capture 48 → 58%; re-ground 45 → 89% | core | general | kept in W |
| Drop from V1: "a kind and a rough place is enough"; "after each look" as an unconditional write | §1.2, §1.3 | core | — | dropped |
| Scribe (a second agent writes from the same stream) | takes the write cost out of the main context entirely | harness | general, but doubles model calls and needs a STB harness change | **contingent** (§4.6) |
| Recall gives offsets from the robot now | arithmetic not the leak (§1.3) | loci replies | general | not now |
| Hooks (SessionStart `compact` brief; per-look nudge) | re-grounding already 85-89% with V1's line; Codex cannot add context after a tool | host | breaks AGENTS's no-hook rule if kept | not now |
| Compaction instructions | — | host | Codex ignores `compact_prompt` on OpenAI auth | not available |

**E in detail.** Frames reach disk through a STB `sense` feed (`benchmarks/stbench/frames_feed.py`) that copies each frame, as the
harness serves it, to `{store}-frames/k<n>.jpg` (the header's own label) and answers `{}`. It writes no claim, calls no loci code,
and without `carry` nothing it says reaches the model (codex_memory.py docstring); `observe` is written when the frame is served, so
no frame is on disk before the model has it. The SPEC serves loci with `--files {store}-frames` (a sibling of the store: loci refuses a
non-empty place folder; STB's rule that the memory server reads nothing beyond its store holds in spirit, since the folder holds only
frames the model has been served, and the review checks it). loci adds: `ImageContent` in a recall reply (one image a reply by
default, a stated limit, not tuned); `evidence=true` on `id=`; the latest sighting that cited a file, `as_of` for an older one; an unknown path's error lists the newest
5 files (errors teach the naming in one call). Codex passes MCP image blocks to the model when `structuredContent` is null (source,
levers-hosts §2; not yet run): the smoke checks it. Claude Code shows MCP images inline (documented). Risk: the agent's `self` may
omit the camera pitch the header gives, so a re-estimate from an old frame may be worse than one in context; the process screen
measures the re-look answers' error directly.

**W, the clauses to write** (the lane drafts; ≤ 2,048 characters with the attach paragraph; both triggers in the first 512):
"After a look at the world that shows something not yet in loci, or a change, call remember: every distinct thing you can see and
name that loci does not hold, each instance on its own, small things too, at your task's scale, not only what your task needs now.
A thing loci holds needs an item only when it moved, changed, or you see it better: its handle, the new place and doubt. Give where
each thing is with your honest doubt sigma_m; self when you have moved; a note when your plan changes; cite the sensor file you
looked at in evidence. When your context begins with a summary, or before you answer about anything out of view, call recall first;
for a precise place or a detail, recall id= with evidence=true and look again." The lane checks that "list only what is new" cannot
combine with `not_seen {in}` (which marks every unlisted thing there unseen) and phrases `not_seen` as "what you looked for and did
not find".

**Tensions, stated.** VISION §4 says "one observation per moment of perception"; W writes per moment that adds something. VISION §2
filters by "what matters"; W keeps V1's "at your task's scale". If the stack is adopted, VISION, AGENTS.md and STORE §12 record both.

---

## 3. The build (phase 0, free, lanes in parallel; one Opus review after all of them)

| Lane (Sonnet 5.5 xhigh, own worktree) | Builds | Free checks it must pass |
| --- | --- | --- |
| `r2/lean` from `r1/stack2` (05167d2) | W (core), R (replies), L's restored `not_seen` lines; `docs/reference.md` regenerated | units, ruff, e2e `-n 12`; the four worlds unchanged; **replay** of every accepted sol 25k V1/V4 remember into fresh stores: reply characters a call ≤ 40% of V4's on the same calls, no new refusal; core ≤ 2,048 characters |
| `r2/evidence` from `r1/stack2` | E in loci (server, recall, error) and `benchmarks/stbench/frames_feed.py`, `spec-r2.json` | units, ruff, e2e; an STB plug test (`e2e/test_stbench_plug.py`) with the feed: the frames folder holds exactly the frames served so far at every memory call, a scripted recall returns an image block, `none` is byte for byte unchanged |
| `r2/reader` from this branch | `benchmarks/analysis/stb_loss.py`: the four classes of §1.1, context growth a frame by source and the restart floor (§1.2), the `ego_mem` anatomy (§1.3), stated sigma, re-looks (recalls that returned an image; memory answers preceded by one); `benchmarks/stbench/select_lost.py` (a `none` run → the cases with a lost-evidence question and their fixed sets, written to a frozen list) | reproduces every number in §1 on the round 1 folders; reads only finished runs |
| coordinator (no lane) | `benchmarks/stbench/fresh-48.txt`: 48 of the 96 release-060 cases that are `short` or `medium` and not in `cases32.txt`: 6 short and 6 medium for each of the four robots, seed 20261020; frozen before step 0a | — |

The integrator merges `r2/lean` and `r2/evidence` as `r2/stack` (the arm **S**), freezes it in a worktree with its own venv, and the
Opus review reads this doc, the three branches and the smoke. One repair pass; then the paid steps.

---

## 4. The experiments

### 4.1 Regime and why

Sol (`gpt-6.1-sol`) high, Codex 0.159.3, STB 0.11.0 release-060 at checkout c1df626, `--channel rgb_pose`, compaction at **25k**.
25k is the threshold where round 1 measured a real loss (`context` − `none` +0.33 on the fixed set; 50k failed the validity rule),
and it keeps every round 1 run on the dev cases usable as a pair. It is conservative against loci on one term: the fixed prefix and
summary take 13-16% of the room at 25k and under 1% of a real window; the per-frame ratio (§1.2) does not depend on the threshold.
Luna is not used (no loss). Pre-flight: `codex --version` and the checkout must match round 1, or `none` and V0 are re-run on the
dev cases (about 4 points: the reserve, and the ablation then waits for the next quota window).

### 4.2 Cases (chosen by `none` alone, before any variant runs)

- **Dev, 19 cases**: round 1's cases with a lost-evidence question in sol 25k `none` (38 questions; 2a3bdf 6, 0598ca, 0b29b8,
  221739, 3b800c 3 each, 0b3d7a, 0faea2, 127557, 12c37e, 400243, 449086 2 each, 0893a9, 138174, 2f467b, 34f752, 3e7166, 4d322d,
  4fbee9, 572cd2 1 each). `none`, V0, V1, V4 and `context` already exist on them. The step 0 analysis used them, so they develop and
  screen; they never carry the claim.
- **Process screen, 8 of the dev cases**: per robot, the case with the most lost questions and the shortest one with at least two
  (one for the drone): helper 2a3bdf, 12c37e; AMR 221739, 0faea2; vacuum 0598ca, 400243; drone 127557, 138174 (21 lost questions).
- **Smoke, 2 cases outside both sets**: 494174 and 0adaf8 (round 1 cases with no lost question; short).
- **Confirmation**: the cases of `fresh-48.txt` whose step 0a `none` run finished with at least one lost-evidence question (round 1
  rate 63%, so about 30). Long cases (up to 1,055 frames, about 8 times the cost) are left out of the pool.

### 4.3 Estimands

- **Primary: the fixed lost-evidence set** (`arms.py`): answerable memory questions whose evidence the reference `none` run's own
  compactions removed; per case mean, paired, 95% t interval over cases.
- **Co-primary guard: all answerable memory questions on the selected cases.** The fixed set by construction excludes the arm-only
  class, where loci lost in round 1 (§1.1); a claim must survive it.
- Reported: recovered share of the loss, (S − `none`) / (`context` − `none`) on dev; per-question means; per family.

### 4.4 Steps, rules and costs

Quota: round 1's sol 25k runs used about 15-18 points (FINDINGS: ~10% of the week before them, ~28% after) for about 440M input
tokens, so 1 point ≈ 25M sol input tokens (±30%; the weekly window resets 25 October). A case
costs about 0.08 (`none`, 1.9M), 0.13 (V0, 3.3M), 0.14 (S, est. 3.5M including re-look images). At most 18 Codex processes at once.

| Step | Arms × cases | Wall (est.) | Quota | Depends on |
| --- | --- | --- | --- | --- |
| 0a `none` screen | `none` × 48 fresh | 45 min at 18 | ~4 | nothing: starts with the build |
| 0b smoke | S × 2 (494174, 0adaf8) | 20 min | 0.3 | review and repair |
| 1 process screen | S × 8 | ~60 min (two cases of 260-294 frames) | 1.1 | 0b |
| 2 dev score | S × the other 11 | ~60 min | 1.5 | 1 |
| 3 confirmation | S and V0 × ~30 selected (9 workers each) | ~2-2.5 h | ~8 | 0a, 2 |
| 4 ablation (only if 3 claims) | S without E × 19 dev | ~60 min | 2.5 | 3 |
| reserve | capacity failures, a re-smoke, dev re-baselines if Codex changed | | 3 | |
| **total** | | **~6 h of runs after the build** | **~17 + 3** | |

**0b smoke passes if** both cases finish; at every memory call the frames folder holds only frames already served; the Codex session
log shows an `input_image` in at least one loci tool output; refused remembers ≤ 5%. Else repair (free) and re-smoke.

**1, process screen** (S against round 1's V0, V1 and `none` on the same 8 cases). S advances only if every condition holds; any kill
kills; the one exception is in the last row.

| Measure | Advance if | Kill if |
| --- | --- | --- |
| compactions a case, x `none` | ≤ 1.35 (V0 1.66) | > 1.6 |
| context added a frame, x `none` | ≤ 1.25 (V0 1.37) | — (diagnostic) |
| answerable object questions whose kind the store held at ask time | ≥ V0 − 5 points | < V0 − 15 points |
| refused remembers | ≤ V0 + 2 points | > V0 + 5 points |
| stated sigma, median | ≤ 0.35 m | — |
| remembers citing a file; memory answers whose evidence the arm's compactions removed that follow a re-look | ≥ 50%; ≥ 30% | re-looks < 10% |
| `ego_mem` error after a re-look (median) | reported; the lever's mechanism (target near 0.10-0.15 m) | — |
| if only the compaction condition misses (1.35-1.6) and re-looks pass | S goes on: a good re-look makes lost questions cheap (§1.4) | |

**2, dev score** (19 cases; S against round 1's `none` and V0): advance to 3 if, as point estimates over cases, fixed set S − `none`
≥ +0.10, fixed set S − V0 ≥ 0, and all memory S − `none` ≥ 0. Intervals are reported; at 19 cases they do not decide.

**3, the claim** (confirmation cases; `none` is the 0a run that chose them): all of
1. fixed set, S − `none`: 95% interval above 0;
2. all memory questions on those cases, S − `none` ≥ 0 (the gain is not eaten by extra compactions);
3. fixed set, S − V0 ≥ 0 with its 95% lower bound ≥ −0.15 (needed to adopt S over today's core).
If 1 and 2 hold and 3 does not, loci with S beats `none` but S is not adopted. No case is dropped after a variant runs except
pairwise when an arm did not finish, reported with the reason.

**4, ablation** (only after a claim): S without E on the dev cases says whether the re-look or the lean writes carry the win. If E
carries it, a plain frame log without loci (an arm that returns frame k by number) is the fair follow-up: does loci's index by thing
and time beat a log? Round 3.

**Power.** On the dev cases the per-case SD of the fixed-set difference is 0.37-0.48 against `none` and 0.22-0.26 against V0; all
memory against `none` 0.23-0.30 (`s3_power.py`). With 30 confirmation cases, 80% power detects about 0.19-0.22 against `none` on the
fixed set (`context` − `none` is +0.33, so S must recover about 60% of the loss) and 0.12-0.14 against V0. With fewer than 25
selected, the claim's power falls; 0a's yield is known before any variant runs, and then 16 more fresh cases are screened (~1.3
points, from the reserve).

### 4.5 What a result means

| Outcome | Reading | Next |
| --- | --- | --- |
| claim holds | evidence plus lean writes make loci beat the agent's own context under loss | ablation (4); STORE §12 and VISION record the core change; Claude Code and VSI on the same build |
| 1 kills on compactions, re-looks unused | the write rule did not cut the cost and the agent does not re-look | the scribe (§4.6); why the core did not teach the re-look (it may need a nearer trigger) |
| re-looks used, `ego_mem` error after them stays near 0.2-0.3 m | re-estimating from an old frame is no better than the stored point (missing pitch, lost temporal context) | evidence carries the pose and header the frame was served with; else E is not the lever |
| dev passes, confirmation null | dev overfit or noise at this n | report as is; no adoption |
| all memory below `none` while the fixed set rises | the compaction cost still outweighs recovery | the scribe |

### 4.6 Contingent, not budgeted: a scribe

If step 1 shows S cannot hold compactions under 1.6x `none` while re-looks work, the remaining cost lever is a second agent that
writes from the same frames (levers-literature §1.8), so the answering agent's context grows like `none`'s. It needs a STB harness
change (a second Codex exec per case fed the same items), doubles model calls, and needs a fair control (the same second agent
writing a plain notes file). Designed in round 3 if needed.

---

## 5. Fairness and generality (set before any round 2 run)

1. **One text and one build per lever, everywhere.** S's core and replies name no benchmark, question type, category, robot or answer
   rule; the same text runs in real use.
2. **What the agent is told**: its task as the benchmark states it (identical in every arm), that its context will be cut, to record
   what it sees, to cite its sensor files and to look again when it needs precision. Not what will be asked.
3. **The model judges** sizes, distances, doubt, identity, what is new and what is worth a thing; loci adds no estimate and processes
   no pixel. Re-look serves a file the agent cited, as stored.
4. **Arms differ only in loci attached and its build.** The frames feed copies served frames and writes nothing to loci and nothing to
   the model; `none` has no tool that could read a file. Every byte the model is sent outside loci's tools is the reference's.
5. **Cases are chosen by `none` alone**, from a list frozen before any round 2 run; dev cases never carry the claim; the step 0
   analysis touched only dev cases.
6. **No tuned constant enters the core** without a win in the worlds or the loop: the one-image limit and the five listed files are
   stated limits, like `TEXT_MAX`.
7. **Reported as they are**: every arm, failure, refusal and capacity error, in FINDINGS.md, runs.toml and the scoreboard; this doc's
   §8 holds the deviations.

---

## 6. Not in round 2, and why

- **Hooks.** V1's core line already re-grounds after 85-89% of compactions; Codex cannot add context after a tool; and a kept hook
  breaks AGENTS's rule. They return only if a nudge is needed that text cannot give.
- **Recall presentation of doubt and age, offsets from the robot.** Not a measured leak (§1.3).
- **Luna, Claude Code, VSI, the field.** Luna has no loss; Dan set Claude Code aside this round; VSI and the field run on Claude only.
- **The 50k regime** (validity failed) and **`model_auto_compact_token_limit_scope = "body_after_prefix"`** (would remove the prefix
  term for both arms; never run, needs a benchmark change and a new `none`; a regime study for later).
- **Synonym search, terse brief, an association helper for "new" items.** Bounded or small (round 1 reports).
- **Long cases** (cost; they are not needed for the loss).

---

## 7. Where things are

- Step 0 scripts (read only, rerun in about 3 minutes from the repo with `uv run --extra e2e python -I SCRIPT`):
  `scratchpad/round2/`
  `s0_decompose.py` (classes, writes `s0_questions.json`), `s1_classes.py` (by set, family, gap), `s2_growth.py` (context a frame),
  `s3_power.py` (paired SDs), `s4_egomem.py` and `s5_radial.py` (`ego_mem` anatomy), `s6_cases.py` (dev case list). The scratchpad
  is temporary: they are archived (read-only, unlinted) beside the round 1 runs in
  `benchmarks/results/stbench/20261019-r1-codex/round2-step0/`, and the reader lane moves the measures into
  `benchmarks/analysis/stb_loss.py`.
- Runs: `benchmarks/results/stbench/20261019-r1-codex/` (round 1); round 2 under `benchmarks/results/stbench/20261020-r2-codex/`.
- Correction for FINDINGS (19 October, morning): "positions trusted over the summary" is not what the data shows; the long cases' `ego_mem`
  gap is the loci arms' own extra compactions (§1.1, §1.3).

## 8. Deviations and the review

(Filled in as round 2 runs.)
