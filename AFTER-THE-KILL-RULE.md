# After stage 1's kill rule: the loop records the look, the agent writes what it judges (design, 19 October 2026)

**The point.** Stage 1 measured two things at once (FINDINGS, 19 October night). Keeping every frame and letting the agent look again
works: on the same questions, `tape`'s answers after a second look score what `context`'s score with the evidence never lost. Making the
agent write every look does not pay: its per-look `remember` costs 231 tokens a call, more than the whole difference between `loci`'s and
`tape`'s context growth, adds 142 requests a case, and its schema shrinks the room before each compaction, so `loci` compacted 1.98 times as
often as `none` and lost to `tape` on the fixed set (-0.082 [-0.183, +0.019]) at twice its tokens. The same design was recommended before
stage 1 (FIRST-PRINCIPLES-INFORMED.md §5: the loop records the tape; claims become an index).

**Recommendation: stage 1b, the recording fix.** The loop records each look (files, time, pose) through loci's existing `remember`, in its
own process; the agent's server offers a `remember` without the recording fields, and replies stop repeating themselves. SpatiotemporalBench
then checks that 1b costs about what `tape` costs and scores no worse (non-inferiority, against a fresh `tape` run). Whether the claims
layer stays whole (B), shrinks to identity, absences and notes as §7 pre-registered (C), or goes (D) is decided where structure can show
itself: §6's question families, admitted by scripted agents and compared live. SpatiotemporalBench cannot decide it: its questions are
answered by naming a frame.

**The question for Dan (§8):** approve stage 1b with its rule changes and let §6 choose between B, C and D; or choose C or D now.

---

## 1. What stage 1 measured

SpatiotemporalBench 0.11.0, `gpt-6.1-sol` high, compaction at 25k, round 2's 19 development cases; scored by
`benchmarks/analysis/stb_stage1.py` (`benchmarks/results/stbench/20261019-s1-codex/stage1-dev19.txt`). The dev cases develop and
screen; they never carry a claim.

| per case | fixed set (38 questions) | all memory (73) | compactions (x `none`) | input tokens | growth a frame (the frame is 513) |
| --- | --- | --- | --- | --- | --- |
| `none` | +0.459 | +0.430 | 3.47 | 2.07M | 539 |
| V0 (round 1's core) | +0.511 | +0.415 | 5.68 (1.64) | 3.50M | 738 |
| stage 1 `loci` | +0.654 | +0.589 | 6.89 (1.98) | 4.84M | 875 |
| `tape` | +0.736 | +0.594 | 4.37 (1.26) | 2.42M | 648 |
| `context` (no loss) | +0.794 | +0.661 | 0 | 7.62M | 540 |

- **The second look works.** On the questions where it happened, `tape`'s 45 answers after a second look score +0.633 against `context`'s
  +0.638 on the same questions; `loci`'s 47 score +0.607 against `context`'s +0.667. Lost answers without one: `tape` +0.133 (5).
- **`loci` loses where its own compactions bite:** on 12 questions whose evidence `loci`'s extra compactions removed and `tape` still held,
  `loci` +0.547, `tape` +0.684.

## 2. Where the cost went, and how frames were found

From the 19 cases' journals and Codex session logs (`benchmarks/analysis/stb_stage1_anatomy.py`, `stb_stage1_growth.py`,
`stb_stage1_room.py`; growth is attributed to the tool call a request emitted, round 2 §1.2's method, which reproduces its V0 numbers).

**Growth a frame, by tool:**

| | frame | the per-look write | second looks and reads | answers | total |
| --- | --- | --- | --- | --- | --- |
| `loci` | 513 | **`remember` 237** (231 a call, 1.02 calls a frame) | `view` 63 + `recall` 40 = 103 | 10 | 863 pooled |
| `tape` | 514 | notes 28 (51 writes in 2,602 frames) | `frames` 86 | 20 | 647 |

**What drives the kill rule's two cost quantities.** Input tokens a case are requests times the mean prompt; compactions follow growth over
room, where room is the prompt that triggers a compaction (about 24k for every arm) less the floor left after one. The fixed footprint sets
most of the floor.

| | first prompt (over `none`) | floor after a compaction | room | requests a case |
| --- | --- | --- | --- | --- |
| `none` | 2,645 | 5,673 | 18,130 | 154 |
| `loci` | 4,721 (+2,076) | 8,360 | 15,640 | **319** |
| `tape` | 3,092 (+447) | 6,143 | 17,751 | 177 |

Growth over room predicts the observed compaction ratios within 1-4% (`loci`/`tape` 1.51 predicted, 1.58 observed). `loci`'s extra 142
requests a case are its 140 remembers a case.

**What the writes held, and how frames were named:**
- A `remember` carried a pose (98%), a time (98%), files (92%), a short note (83%, 73 characters), a thing (23%; 0.38 items a call). Of its
  arguments, notes were 28%, pose 27%, things 23%, time 13%, files 7%. The pose was the served header's in 2,437 of 2,437 absolute poses.
- 72% of replies named things in the look's cones the call did not mention; 92% carried `Normalized: time '…' read as UTC`, because the
  benchmark's headers carry no zone.
- `recall looks` and `distance` were never called. `loci`'s 226 second looks named the frame by label (100) or file name (126); 181 of them
  named a label no memory reply had shown since the latest compaction, so the agent carried it itself (Codex's summaries are encrypted:
  how it carried them is inferred). `tape`'s 247 `frames` calls named labels (223) or the latest two (24), never a time range; 42 used a
  label found in a notes reply.

## 3. What the evidence implies

1. **Recording and judging are two jobs.** Recording every frame with its time and pose is mechanical: the agent copied the header's pose
   every time. Judging what matters is the agent's. Stage 1 made the agent do both, every look, in its context.
2. **The ledger and `view` earn their keep** (the second look); a call per look does not, and neither does a large fixed footprint.
3. **The claims layer has not been tested at equal cost, nor on questions that need it.** SpatiotemporalBench's dev cases were answered by
   naming a frame, and FIRST-PRINCIPLES-INFORMED §4 found that it separates `tape` from `tape` plus an index barely.

## 4. The options, in the kill rule's quantities

Projected from §2's relation: compactions as growth over room against `tape`'s 647 over 17,751; input tokens as requests times the mean
prompt. `w` is the agent's annotation calls a frame (`tape`'s notes: 0.02; at 231 tokens a call). A footprint cut of `c` tokens raises room by
`c`.

| | What changes | Growth a frame | Compactions (x `tape`) | Input tokens (x `tape`) |
| --- | --- | --- | --- | --- |
| **A. A smaller agent-written look** | claims shrink; the agent still calls once a look (files, pose) | about 700-750 | about 1.2-1.3 | **about 1.9-2.0** (319 requests stay): ruled out |
| **B. 1b with the full vocabulary** | the loop records looks; the agent's `remember` drops `files`, `sensor`, `time`, `setup`, `mounts` (`c` about 300-600) | 626 + 231 `w` | 1.06-1.10 (`w` 0.02-0.1) | about 1.10-1.14 |
| **C. 1b with §7's shrink** | as B, and the agent's claims are identity, absences and notes only (`c` about 800-1,100) | 626 + 231 `w` | 1.02-1.05 | about 1.08 |
| **D. Retire the claims layer** | the ledger, `view`, notes, the explorer's track and frustums | about 640 | about 1.0 | about 1.0 |

- **B departs from the pre-registered consequence.** §7's kill rule said the claims layer shrinks to identity, absences and notes (C). B
  keeps the vocabulary because it cost little in arguments (things, `free` and absences together about 15-20 tokens a frame) and because
  SpatiotemporalBench could not show what it is for; its weight is in the schema (`seen` 1,220, `not_seen` 566 and `free` 207 characters of
  a 6,154-character `remember`), which costs room. §6 decides whether that weight buys anything.
- **What 1b is** (shared by B and C):
  - **One write path.** The loop calls the existing `remember {files, time, pose}` through its own `loci serve` (a second MCP client of the
    same place; loci already follows writes from other processes). No new recording command; benchmarks still reach loci only through
    `loci serve`.
  - **The agent's server** is started without the recording fields (a serve option): its `remember` takes `look` (required: a label, a file
    name or an `r-` id), the annotations, and `pose` only to correct a look's pose. The agent annotates when it judges something worth
    remembering.
  - **Replies:** a rewrite is said once a session per kind (a zone-less time, a stem); cone items only on request.
  - **The core:** "Every sensor dump your robot records is kept, with its time and the robot's pose when it reports one. Write what you
    judge worth remembering about a look, citing it ... When your context begins with a summary, or before you answer about anything out of
    view, call recall or view first."
  - **The frames feed** sends each served frame to loci's `remember` (with the header's time and pose) instead of only copying it, under the
    same rule: nothing is recorded before the model has it. (Today the feed writes the label, file and time to its index, not the pose.)
- **Scope.** 1b fits a robot whose loop reports a pose (odometry, GPS, joints): most robots, and every benchmark loci runs. At VISION §3's
  floor (one camera, no pose) the loop records frames and time; the agent states poses on the looks it annotates, or the looks stay unposed
  (no cones, no `looks near`). That case is not tested by this plan.

**Rules 1b changes** (each needs Dan's yes, then STORE §12):
- **Dan's rule of 19 October** (LEDGER-AND-MENTAL-MAP §1 and §11: after every dump the agent writes the files and the pose) is reversed:
  the loop writes them.
- **"The agent is the one writer"** (AGENTS.md; STORE §12 "Who writes a look? The agent … one writer, one call per dump"; the 18 October
  deletion of "the feed" because the agent is the one writer): looks, and their pose, setup and mount claims, are written by the loop,
  attributed to it as their producer; the agent writes annotations.
- **"Values as the agent said them"** (AGENTS.md, STORE §12) and **"indexes it by the agent's numbers"** (VISION §2, STORE §12): the numbers
  of a recorded look are the loop's, stored as it said them.
- **VISION §4** ("`remember` writes a look"; "write one look per sensor dump") and §2 ("gives loci each sensor dump"): the loop does.
- **"One agent, MCP only, no subagent"** (decided): 1b keeps one agent, reaching loci only over MCP, and the loop is not an agent; Dan
  should confirm that the loop writing through its own `loci serve` is within the decision.

## 5. Stage 1b's plan (free first, one paid check)

1. **Free gate, before building:** draft the agent's lean schema and core, measure their real footprint (tokens, by the smoke's method or a
   tokenizer), and project compactions and input tokens a case with §2's relation for `w` = 0.02, 0.05 and 0.1. Build only if compactions
   are at most 1.1x `tape`'s and input tokens at most 1.2x at `w` = 0.05.
**The gate's result (19 October 2026, late night): passed, with a leaner B.** The agent's tool definitions and core were drafted per
variant and served by a stub built from loci's own contract (`benchmarks/analysis/stage1b_gate_server.py`); one minimal sol call per
variant, set up exactly as SpatiotemporalBench sets up Codex, read the first request's input tokens (`stage1b_gate_probe.py`). Attaching
any MCP server costs 274 tokens, which `none` pays in the benchmark too, so footprints are given over `none` as the benchmark sees them;
the probe reproduces stage 1's +2,076 and `tape`'s +447 exactly. Projected with §2's relation (`stage1b_gate_project.py`, which projects
stage 1 itself at 1.52x `tape`'s compactions against 1.58 observed and 1.96x its tokens against 1.98), at `w` = 0.05 (ranges over the
summary term and the read mix):

| variant | footprint over `none` | compactions x `tape` | input tokens x `tape` |
| --- | --- | --- | --- |
| stage 1 as built | 2,076 | (1.52 projected, 1.58 observed) | (1.96, 1.98 observed) |
| B as first drafted (§4) | 1,697 | 1.06-1.13 | 1.11-1.13 |
| **B, lean: the full vocabulary; no example, no `pose` (the loop records poses), `not_seen.near` collapsed on the wire, short texts** | **1,247** | **1.03-1.10** | **1.09-1.11** |
| C (§7's shrink) | 932 | 1.01-1.08 | 1.08-1.10 |
| `tape` | 447 | | |

So 1b is built as the lean B. Dropping the recording fields alone saved only 379 tokens: most of loci's footprint is the annotation
vocabulary and the `recall` and `view` texts. Without `pose` the agent cannot correct a recorded look's pose; a robot whose loop reports no
pose keeps stage 1's agent-written looks (1b's scope, §4).

2. **Build** (lanes as stage 1, one review, one repair): the serve option, the leaner `remember` and replies, the core, the frames feed
   recording through `loci serve`, the field and VSI glue, docs.
3. **Free checks:** units, e2e, the families checks (every question's evidence frame through `view`), the explorer on a recorded place.
4. **Smoke** (2 cases): every served frame recorded, `view` reaching the model, annotations without a per-look call.
5. **The check** (the same 19 dev cases, sol high, 25k; arms 1b and a fresh `tape`, about 3-4 quota points; `none`, V0 and `context` reused).
   A fresh `tape` because the model is served remotely and the glue changes; Codex and the checkout stay pinned.
   - **Passes** if, as point estimates over cases, 1b is at least `tape` minus 0.05 on the fixed set and on all memory questions, with
     compactions at most 1.1x `tape`'s and input tokens at most 1.2x. At 19 cases the per-case SD of `loci` minus `tape` is about 0.21, so
     intervals are wide (about ±0.10): a pass says the recording cost is fixed, not that 1b beats anything.
   - **Fails:** the per-look cost is not the whole story; report and stop before stage 2.

**The check's result (20 October 2026, small hours): fails narrowly.** 1b against a fresh `tape` (snapshot 9be2111; FINDINGS' log): fixed set
-0.028 [-0.103, +0.048], all memory questions -0.067 [-0.190, +0.056], compactions 1.03x, input tokens 1.21x. The recording cost is fixed
(stage 1: 1.49x compactions, 1.99x tokens); the excess is the agent annotating 20% of looks where the gate assumed 5%, and those annotations
bought no score. As this section says, the work stops before stage 2; §6's live comparison waits on Dan.
An independent review (FINDINGS, 20 October, morning) found the guard's failure rests on one case (without it -0.019) and that `tape`
moves the guard by +0.054 between runs: at 19 cases this check can gate cost, not scores. `tape`'s `frames` returns no pose; fix it before
any further comparison.

## 6. Where the claims layer can show itself: B, C or D

SpatiotemporalBench's questions are answered by naming a frame. Beliefs should matter where no frame answers: the distance between two things
at a past time, what changed across visits, coverage ("where have I not looked"), the closest approach over a window, and anything older than
a summary keeps (hours, several restarts). LEDGER-AND-MENTAL-MAP §7's stage 2 families.
1. **Admission, free:** each family in the synthetic worlds (e2e), with two scripted agents per world sharing one perception (the same noisy
   estimates from each frame). The scripted `tape` agent may write anything it perceives into notes and read it back, and may do arithmetic
   on numbers it wrote; it may not read the world's truth or numbers it never noted. The scripted loci agent writes the same perceptions as
   annotations. A family is admitted when the loci agent answers it and the `tape` agent's answers are measurably worse; a family both
   answer equally is evidence for C or D on that family. (`path` and `closest` are not built: those families wait for stage 2's measures.)
2. **One live comparison on the admitted families** (a long synthetic mission or a field task, paid, on Dan's go): 1b (B) against `tape`, as
   FIRST-PRINCIPLES-INFORMED §5 step 4 planned.
3. **Decision:** a family that separates live keeps the claims it needs (B, or C plus those claims); none separates → D.

## 7. Not in this design

- **A second agent that writes the annotations** (a scribe): Dan chose one agent; 1b removes the cost a scribe would.
- **Several looks a call:** it halves wrappers but keeps the agent recording.
- **A smaller agent-written look (A):** it keeps 319 requests a case; ruled out by input tokens.
- **Renders for the agent, sensor processing:** unchanged (decided).

## 8. The decision

**Dan, 19 October 2026 (late night): approved.** "Approve stage 1b and its rule changes (the loop records each look through its own loci
serve; the agent annotates what it judges), run the free gate, and let the stage 2 families decide between B, C and D." The rule changes of
§4 take effect in AGENTS.md, VISION.md and docs when 1b is built; until then those files describe the code as it is.

The options as they were put:

- **Recommended:** approve stage 1b and the rule changes in §4 (the loop records each look through its own `loci serve`; the agent annotates
  what it judges), run §5, and let §6 decide between B, C and D.
- **Or choose now:** C (1b plus §7's pre-registered shrink) or D (retire the claims layer; loci becomes the ledger, `view`, notes and the
  explorer).

## 9. Risks

| Risk | What would show it | Fallback |
| --- | --- | --- |
| The agent writes almost nothing once it no longer must | `w` near 0; 1b scores like `tape` | expected on SpatiotemporalBench; §6 tests whether it matters |
| 1b still costs more than `tape` | §5.1's projection over the gate | stop before building; cut the footprint further (C) |
| No family separates in §6 | admission or the live run | D |
| Model drift between runs | the fresh `tape` differs from stage 1's | that is why `tape` is re-run |

## 10. Stage 1b's contract (written before the lanes start, 19 October 2026; every lane builds to it)

Dan, after the gate: "Start the stage 1b build now as the lean B: contract first, Sonnet lanes, one Opus review, one repair, free checks,
smoke, then the paid non-inferiority check against a fresh tape; run the stage 2 family admission in parallel."

### 10.1 loci: two roles on one place

| Server | Started as | Offers | Written claims attributed to |
| --- | --- | --- | --- |
| **the loop's** (records looks) | `loci serve PLACE --files DIR --producer loop` | today's four tools, unchanged (stage 1's full `remember`) | `producer` "loop" |
| **the agent's** (annotates) | `loci serve PLACE --recorded [--model M]` | the lean B tools and core below | `producer` "agent" |

- **The loop's record call** is stage 1's `remember` with no annotations: `{files: [name], time, pose}` each dump, and `setup` once (in the
  first call, or alone). Nothing about it changes in loci.
- **`--recorded`** (a new serve option, also `Memory.open(..., recorded=True)` and `loci describe --core --recorded` /
  `contract.tools(recorded=True)`, `contract.core(recorded=True)`; the default stays stage 1's full tools):
  - `remember`'s schema is stage 1's REMEMBER without `files`, `sensor`, `time`, `setup`, `mounts` and `pose`, with `required: ["look"]`.
    A call is validated against this schema, so a recording field is `unknown_field`. `look` takes what stage 1's `look` takes (an `r-` id, a
    file name, a stem or label such as `k12`). Everything else (`seen`, `free`, `not_seen`, `same`, `different`, `note`, `region`) is
    stage 1's, with its rules.
  - `recall`, `view` and `forget` keep stage 1's schemas.
  - **On the wire** (`wire`), `remember.not_seen.items.near` is sent as `{"type": "object"}` (the server still checks the full position
    schema); nothing else differs from stage 1's wire view.
  - **The texts are the gate's B2**: `REMEMBER_B2`, `RECALL_B2`, `VIEW_B2` and `CORE_B2` of `benchmarks/analysis/stage1b_gate_server.py`
    (measured: 1,247 tokens over `none`). A lane may shorten them and must keep every field named and both triggers in the core's first 512
    characters; it may not lengthen them. The fixed footprint of the recorded tools plus core gets its own ceiling test at the measured
    characters (6,851).
- **Replies, both roles:**
  - a `Normalized:` note of a given kind (a zone-less time read as UTC, a stem read as a file name, a `self` renamed, ...) is said once per
    server session (per `Memory` instance), then no more; `data.normalized` still lists every rewrite of the call;
  - in the recorded role, the remember reply names no things in the cones (the `In the cone, not mentioned` part is dropped; `view` and
    `recall looks` still give cone information); the loop's role keeps stage 1's reply.
- **Two processes create one place at once** (the loop's server and the agent's server start together in a benchmark): place creation and
  ledger creation are race-safe. The first creates; the other finds a complete place and opens it; neither fails, neither litters.
- **Attribution:** every claim of a run carries its server's producer (as today's runs table does); the explorer and `recall id` may show
  it. No behaviour depends on it.

### 10.2 The glue

- **SpatiotemporalBench frames feed** (`benchmarks/stbench/frames_feed.py`): with `--record PLACE`, at `start` it starts its own
  `loci serve PLACE --files FRAMES_DIR --producer loop` as an MCP client (over stdio; benchmarks talk to loci only through `loci serve`) and
  states `setup` once from the start message's camera (the camera's horizontal and vertical fields of view from its intrinsics, its mount on
  the base: arithmetic on the camera's metadata, never pixels); at each `observe` it copies the frame (as today), then calls
  `remember {files: ["k<n>.<ext>"], time: <the header's clock>, pose: {x, y, z, yaw_deg} from the step's base pose}` and answers `{}` only
  after the call returns, so a look exists when the model has its frame and never before. Without `--record` it behaves as today (the
  `tape` arm). A refused record ends the case as a `memory` transport failure (never a silent hole).
- **The SPEC of the `loci` arm** (`benchmarks/stbench/spec.py`): `serve [py, -m, loci.cli, serve, {store}, --recorded, --model, {model}]`,
  `sense [py, frames_feed.py, {store}-frames, --record, {store}]`. Stage 1's agent-writes arm stays available as `--arm loci-s1`; `tape`
  is unchanged.
- **Field and VSI:** their `loci` arm records looks from the loop (the session's own frames and poses, through a `loci serve --producer loop`
  client) and attaches the agent's server with `--recorded`; their scripted agents annotate instead of recording. **Except a pose-free
  source** (a video whose scenario says `poseless`, as VSI's video-only scenes): the loop has no pose to record, so the arm keeps stage 1's
  default role (`loci serve PLACE --files FRAMES`, the agent writes every look; the review's finding, decided by §4's scope). One owner
  decides: `field_arms.loci_role`.
- **Readers:** `stb_stage1.py` and `stbench_journal` read the 1b arm (the agent's annotation calls are its writes).

### 10.3 The stage 2 family admission (free; §6)

In the synthetic worlds (`e2e/worlds.py`), two scripted agents play each world with **one shared perception**: the same noisy per-look
measurements the e2e world agent makes (`world_agent.measure`), recorded per look with a label and the world time.
- **The `tape` agent** writes notes from its perceptions (what it saw, where, with which label, in its own words and numbers, as a live
  agent would) and answers from its notes plus **second looks**: viewing a look by label gives back exactly that look's perceptions. It may
  do arithmetic on numbers it wrote or saw again; it may not read the world's truth or a look it has not named.
- **The loci agent** writes the same perceptions as annotations (stage 1's full `remember`, or the loop records and it annotates: either; this
  measures the claims layer, not the recording) and answers through `recall` (and `view` when it needs a look).
- **A budget, the same for both:** at most 4 tool calls per question, at most 2 looks viewed per call (as `view` and tape's `frames` allow).
  An answer that needs more is "not answerable within budget".
- **Families** (questions generated from the world's truth, graded against it, never shown to an agent): the distance between two things at
  a past time; what changed in a space between two visits (moved, appeared, gone, state changed); where the robot has not looked (spaces or
  areas never in view); where a thing was at a past time long before the question; how many distinct things of a kind the mission saw
  (identity across looks). `path` and `closest` are not built: their families wait.
- **Output:** per family and world (two seeds), each agent's accuracy within budget and its calls; a family is **admitted** when the loci
  agent's accuracy is high (at least 0.8 of what its own perceptions allow) and the `tape` agent's is lower by at least 0.2; a family where
  both answer equally is evidence for C or D on that family. A script prints the table; a free e2e test guards the plumbing (not the
  numbers: the numbers are a measurement).

### 10.4 Who owns what

| Lane | Files |
| --- | --- |
| A (loci's recorded role) | `contract.py`, `server.py`, `cli.py`, `memory.py`, `questions.py` (the reply), `replies.py`, `canonical.py` (once-per-session notes), `reference.py`, place and ledger creation (`memory.py`, `ledger.py`), their tests; `docs/reference.md` is regenerated by the integrator |
| D (the glue) | `benchmarks/` (the feed's record mode, the SPECs, field and VSI glue, readers), `e2e/` except the new families files |
| F (families) | new files only: `e2e/families.py`, `e2e/families_agents.py`, `e2e/test_families.py`, `benchmarks/analysis/families_table.py` (it may read `e2e/worlds.py`, `world_agent.py`, `loci_bench.tape` and `loci` and change none of them) |

The integrator merges, regenerates `docs/reference.md`, brings AGENTS.md, VISION.md, STORE §12 and the docs up to the rule changes, and runs
every free check; one Opus review of the whole of 1b and the admission follows, then one repair pass, the smoke and the paid check (§5.5).
