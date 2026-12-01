# Round 1: make the agent write down what it sees (design and experiments, 19-20 October 2026)

**The point.** Five free lanes (19 October, reports in `benchmarks/reports/20261019-round1/`) agree on one cause: loci's limit is
the agent's **write policy**, not reading, search or loci's replies. The agent notices most things, says them in its own text,
notes and other things' descriptions, and records only some as things, one per kind rather than one per instance, small things
least, often later than it first saw them. Round 1 therefore changes the **core text** to an event-anchored, broad, cheap write
rule, trims loci's **fixed token footprint**, and makes a search miss **list the nearest words**. It tests them on
SpatiotemporalBench with **Codex** (`gpt-6-luna` xhigh to screen, `gpt-6.1-sol` high to confirm), compaction forced at 50k tokens,
and judges each lever first by **process measures that need few cases** (what the store holds, what lookups find), then by score
against `none`. Hooks, evidence recall and a separate scribe wait for round 2, for the reasons in §6.

Dan's instructions for this round (19 October): explore the levers (system prompt, hooks, MCP descriptions, loci's structure);
keep loci a general spatio-temporal store for any agent, task, robot and sensor; no tuning to benchmarks or their cases; the model
judges sizes, distances and what matters; Sonnet 5.5 xhigh workers, one Opus 5.5 xhigh review after the workers; paid tests on
Codex luna xhigh and sol high; no questions overnight.

---

## 1. What the free lanes found

### 1.1 The chain, link by link

A loci answer needs every link. The table gives the measured leak at each, newest runs (Haiku 5.5 xhigh, Claude Code, 18-19
October).

| Link | Measured | Source |
| --- | --- | --- |
| The agent perceives the thing | It names **87.8%** of VSI's asked categories in its own text or summaries before the questions (`none` 89.6%). Only 24 of 385 (6%) asked categories are never named anywhere | capture-analysis §0.3, §2.1 |
| It records the thing as a thing | Of the 115 asked VSI categories with no thing: **policy 50 (43%)** (named in another thing's description, a note or its text), vocabulary 41 (36%), never named 24 (21%). Small things (< 50 cm) recorded for **42%** of categories, medium 82%, large 77%. STB: a thing of the right kind for **25%** of the scene's non-person objects shown (14% under 0.3 m; persons 93%); 45% of them appear in a note | capture-analysis §0.4, §4.4 |
| One thing per instance | VSI counting: the store holds **340 things against a true 827 (41%)**; the agent's own answers 530 (64%); the `context` arm 779 (94%). The same model counts what is there when it looks | capture-analysis §3.3 |
| Recorded when first seen | Order questions with all four categories recorded (63 of 315): store's order right 17, wrong 27, tied 18. loci's first-seen order is faithful to the writes (FINDINGS 17 Oct) | capture-analysis §0.6 |
| The write lands | Refusals 3.6% on VSI after the write fix (FINDINGS 19 Oct) | — |
| The agent reads | Recall follows a compaction within 3 calls 24% (STB) / 34% (VSI), but **71% when a question is pending against 30% when not**; 53-58% of ask windows hold a recall. Every compaction summary names loci and its handles, and restates a median 80% (STB) / 100% (VSI) of the handles created so far | tokens-compaction §0.5-0.7 |
| The lookup finds it | VSI: today's `what=` surfaces a right thing for 71.4% of asked categories; a perfect synonym search would reach 75.6% and lift the store's own answers from 14.1% to 17.0%. STB: of 41 failed lookups, search could reach 2 | capture-analysis §0.9, §5.3 |
| The memory fits the context | A loci run's context grows 2.0-2.1x `none`'s. Of the excess: the agent's **thinking 31-54%**, its remember arguments 27-48%, loci's replies only 11-21%. Fixed footprint (tool definitions + core) **4.0-5.3k tokens**, re-read every request, 38-52% of loci's extra input tokens. Modelled, not measured: terse replies would save ~0.9 compactions a case; moving the trigger 25k → 40k, 15.4 → 6.9 | tokens-compaction §0.2-0.4, §0.10 |

**Reading this.** Reading, search and reply size are not where loci loses. The agent perceives broadly and writes narrowly: it
puts things in notes and descriptions, records one item where there are several, skips small things, and records late. That is
the write policy the core asks for today ("whenever you perceive something that matters to your task"): importance is the
admission gate. The embodied and video memories that score capture broadly, but by a pipeline, not by the reasoner, and filter at
read time (levers-literature §1.1, §1.3, §2.1); none lets the reasoner decide per frame what enters memory. Counter-evidence:
Cambrian-S and Flash-VStream filter at write time (by a learned or algorithmic signal), and Mem0's selective extraction comes within
6 points of full context on dialogue (levers-literature §1.2, §2.6).

### 1.2 How the agent behaves (the working model the design rests on)

1. **It acts on the nearest concrete trigger.** Standing text (server instructions, system prompt) is far from the decision; a
   sensor result is near. The evidence (levers-literature §1.9, §3.6) is that event-triggered **hooks** raised use (one practitioner,
   small n), that a one-line always-on instruction did roughly nothing there, and that blanket "always" wording over-triggered on
   Haiku 5.5. V1 is always-on text with an event-anchored wording, the cheapest form of the idea; a null V1 does not show that
   breadth fails, only that wording alone does not deliver it. The hook form waits for round 2 (§6).
2. **A write pays later; its cost shows now.** The cost is mostly the agent's own thinking and JSON arguments (§1.1), and every
   write is one more model request re-reading the whole context. Each required decision per thing (a metric offset, a doubt, a size)
   costs thinking. Breadth is affordable only if a thing is cheap.
3. **After a compaction it trusts its summary.** The host tells it to carry on: Claude Code's continuation says "Resume directly
   - do not acknowledge the summary, do not recap" (in all 634 summaries, tokens-compaction §0.5; the headless text says "Pick up the
   last task as if the break never happened", levers-hosts §1). The summary already names loci and its
   handles, so the agent knows loci exists; it reads when a question needs it. A brief pushed after each compaction would mostly
   repeat the summary while stores are this small (estimated +3.8% context growth).
4. **It reads instructions in tool results as data.** Haiku 5.5 is trained to resist instructions inside tool results; reminders
   belong in a system message (a hook), not in loci's replies (levers-literature §3.5).
5. **Small models skip tools at low effort.** Haiku 5.5 at default effort made no loci call in the field smoke; at xhigh it writes and
   reads. The vendor's guide says low effort skips searches and checks (levers-literature §3.6).
6. **Codex sends a server's instructions on every request**, so they outlast compaction, and its docs advise keeping the first 512
   characters self-contained (advice, not a documented cut); Claude Code cuts at 4,096 (levers-hosts, Codex table).

### 1.3 Noise sets the design

Replicate noise is as large as the effects sought: two same-config VSI `none` runs differ per video with SD 0.40 (49 videos);
paired `loci − none` per video SD 0.33, so 49 videos see an effect of about 0.13 at 80% power, 22 videos 0.21. On
SpatiotemporalBench the paired per-case SD measured on Codex luna (`context − none`, 16 cases, the review of 19 October) is **0.46**,
not the 0.21 inferred earlier, so 16 cases see only about 0.33 and 32 cases about 0.23. Scores therefore cannot screen levers on
small slices. **Process measures can:** questions held, lookups that find a thing, things per record and refusals are counted over
dozens of questions and hundreds of frames per arm. Round 1 screens on them and asks the score only of levers that move them, on
the stronger model, over 32 cases.

---

## 2. The levers

| Layer | Lever | Link it serves | General? | Round 1 |
| --- | --- | --- | --- | --- |
| loci's core (server instructions) | an event-anchored, broad, cheap write rule; one item per instance; first sighting; recall first after a summary | record, instances, order, read | yes: the text names no setting (examples from three) | **test (V1)** |
| loci's tool definitions | about half the characters: fields, types, enums, required keys and structural limits kept; numeric bounds off the wire (the server still enforces them); prose cut; one example | footprint, room between compactions | yes | **test (in the stack)** |
| loci's search replies | a miss lists the words in use nearest the query; a note-only match says where the agent was | lookup | yes (VISION §5 asks for exactly this) | **test (in the stack)**, measured free |
| loci's replies | terse mode | footprint | yes | not now: ~0.9 compactions a case |
| loci's store | an association helper for "new" items near a same-kind thing | instances | optional helper only (VISION §2) | not now |
| loci's evidence | `recall` returns attached frames by time, place or thing (as images); the agent re-looks | everything not recorded | yes (VISION §7) | **round 2** (§6) |
| Host adapter: hook | after a compaction, push the brief (SessionStart `compact`) | read | yes; breaks the AGENTS rule if kept | round 2: redundant now (§1.2.3) |
| Host adapter: hook | after a sensor result with no write since the last, remind (PostToolUse) | record | yes; breaks the AGENTS rule if kept | round 2 (Claude Code only; Codex cannot add context after a tool) |
| Host adapter: compaction instructions | keep handles and "recall first" in the summary | read | yes | round 2 (Codex ignores `compact_prompt` on OpenAI auth) |
| Harness | a scribe: a second agent that writes from the same stream | record, footprint | yes | round 2 |
| Harness | the task says questions will come | record | fair (known before the run) | already there: VSI's mission asks for objects, counts, places, sizes, order; STB's task says questions follow |
| Regime | compaction at 50k on Codex (40k on Claude Code) | validity | — | **set** |
| Model | Codex luna xhigh (screen), sol high (confirm); Claude Sonnet medium later | — | — | **set** |

---

## 3. What round 1 builds

Four branches, cut from `4bada7e`, each built by one Sonnet 5.5 xhigh lane in its own worktree; the stack merges the first three.

### 3.1 V1, `r1/inventory`: the write rule (core text only)

**Hypothesis.** An event-anchored rule that asks for every nameable thing at the task's scale, one item per instance, at first
sight, with kind and rough place as enough, raises scene coverage and instance counts, at a token cost the cheap-thing clause holds
down.

**The text** (draft; the lane trims to ≤ 2,048 characters with the attach paragraph, and keeps both triggers in the first 512):

> loci is your long-term memory of things and places over time. This conversation will be summarized or cut; loci keeps what you
> tell it, and nothing else. After each look at the world (each sensor reading), call remember with every distinct thing you can see
> and name, each the first time you see it, not only what your task needs now: you cannot know what you will be asked later. When
> your context begins with a summary, or before you answer about anything out of view, call recall first.
>
> remember: one call a look, in the same turn as your next action when you can. One seen item per thing, small things too, each
> instance on its own (three chairs are three items): never only inside another's description or a note. A thing needs only a kind
> (its plainest common name) and a rough place: ahead and left of your pose, in a named frame, or lat/lon, with your doubt sigma_m,
> or in/on a remembered thing. Add size, state, dynamics, connects and blocks when you can judge them. Things big enough to matter at
> your task's scale: a chair, not its legs; a parked car, not its wheels; a tree, not its leaves. Update a thing by the handle loci
> gave you; say same when two handles are one thing, different when they are not. Add what you looked for and did not see
> (not_seen), your pose (self), your space (region) and a short note: what matters and what you will do next.
>
> recall: brief=true for your bearings; what= (any word you used), id=, in=, near=, changes_since=, stale=, coverage=true, route=,
> self=true; as_of= for the past. [...]

**Why each clause** (each answers a measured leak, none names a benchmark):

| Clause | Leak it answers |
| --- | --- |
| "After each look ... call remember" | judgement-anchored trigger (§1.2.1) |
| "every distinct thing you can see and name ... you cannot know what you will be asked" | importance as the admission gate; 43% of missing categories were named but not recorded |
| "each the first time you see it" | order questions wrong 27 of 63 when all were recorded |
| "each instance on its own (three chairs are three items)" | 340 of 827 instances |
| "small things too"; "never only inside another's description or a note" | small things 42%; 45% of STB's missed objects sit in notes |
| "only a kind and a rough place ... or in/on a remembered thing" | thinking and arguments are most of the cost (§1.1) |
| "a chair, not its legs; a parked car, not its wheels; a tree, not its leaves" | the scale filter VISION §2 keeps ("not crumbs"), shown for a home, a road and a forest |
| "in the same turn as your next action" | one request fewer a frame where the host allows parallel calls |
| "When your context begins with a summary ... call recall first" | the vendor memory tool's fixed first move (levers-literature §1.6); costs nothing when the summary suffices |

**Generality check.** A forest drone: trees, trails, clearings, a person, a vehicle, not leaves; a warehouse AMR: pallets, racks,
forklifts, people, spills; a car: parked cars, cyclists, cones, signs, not wheels. No field or word is setting-specific.

**Tensions, stated.** VISION §2 ("The mission decides what gets stored ... records furniture, doorways and dirty floor, not
crumbs"), VISION §4 (one observation holds "the things the agent judged important") and AGENTS.md ("the agent judges what matters
from its own task"). V1 moves the filter from "matters to the task" to "at the task's scale"; the agent still judges what is a
thing and at what scale. If V1 wins, VISION §2 and §4, AGENTS.md and STORE §12 record the change; if it loses, the core stays.

**Where the clauses came from.** "Each instance on its own" and "the first time you see it" answer VSI's two question types
(counting, first-appearance order). They are also general memory needs (how many, since when), and V1 is tested on
SpatiotemporalBench, which asks neither as such; still, they were found on VSI's misses, and a VSI result for V1 would not be
independent of that.

**Repaired after the review** (§8): "in/on a remembered thing" now says "by its handle" (a name that is not a handle makes a new,
placeless thing), and the intro says a thing is recorded when first seen and again by its handle, so "first time" cannot read as
"only once".

### 3.2 V2, `r1/lean`: half the fixed footprint

Same tools, fields, types, enums, required keys and behaviour; descriptive text cut and numeric bounds taken off the wire (the
server still validates them), so the four definitions are about half today's 10,452 characters (description plus schema; 10,831
as whole `tools/list` entries); one valid example kept in `remember`. The review found the first cut also dropped `minItems`,
`minProperties`, nested `additionalProperties: false`, "lat/lon only" on `compass_deg` and the sentence that an unknown name makes a
new thing, so calls it invited were still refused with no signal on the wire; the repair restores them (§8). **Measure:** the fixed
footprint (tokens of the cached prefix), refusals by field (a leaner schema must not raise them), compactions a case. **Risk:** small
models fill nested fields worse with less text (levers-literature §3.2-3.3); refusals catch that. V2's sizes are Claude Code's
`tools/list`; what Codex forwards to the model was not checked.

### 3.3 V3, `r1/words`: a miss that teaches

A `what=` miss lists the words in use **nearest the query** (shared tokens, then prefix or substring, then character similarity;
ties by use), as VISION §5 says, instead of the 15 most used; a match found only in a note says where the agent was when it wrote
it. No synonyms, no tables. **Measured free** on the VSI stores as built (r1/words): of 16 misses with a right kind under another
word, the right kind is in the first 5 words for 7 (today 5) and in the first 15 for 14 (today 8); the replay's right kinds come
from a hand-made synonym table. `FRAGMENT_MIN` (3) was chosen on that replay, so it is a tuned constant until the worlds or the loop
show a win; STORE §12 marks the change proposed. A note-only match still starts "No thing matches", so the lookup measure counts it
as a miss and cannot see the note-place gain. Small by construction; it rides in the stack.

### 3.4 V4, the stack: V1 + V2 + V3

Merged by the integrator; `docs/reference.md` regenerated. If the stack beats V1 on cost at equal capture, the lean schema earns its
place.

### 3.5 The reader: `benchmarks/analysis/stb_round.py` (`r1/stb-reader`)

One read-only script that compares arms of an experiment on SpatiotemporalBench, for Codex and Claude Code run folders: the
benchmark's own credit (memory and all questions, unknown share, paired per case against `none` and `loci` with 95% t intervals;
per-case means, so every case weighs the same); capture, mission-graded (answerable object questions whose asked kind the store
held when the question was asked) and diagnostic (remembers a frame, things a remember, distinct things, refusals, scene coverage by
kind against release truth, instances against truth with an overcount); reading (recalls a frame, question-time lookups that find
a thing, found only in a note, recalls after a compaction); cost (compactions, tokens, minutes a case). On Codex it counts
compactions from `~/.codex/sessions`, for finished threads only, and refuses a live run folder.

---

## 4. The experiments

### 4.1 Free, before any paid arm (minutes)

| Check | What it guards |
| --- | --- |
| Each lane's unit tests, ruff, e2e (`-n 4`) | contracts unchanged |
| V3's replay on the VSI stores | the nearest-words list helps (counts above) |
| V2's before/after definition sizes | the footprint is halved |
| `stb_round.py` on the 19 October Claude runs | it reproduces the known numbers (41 of 56 lookups fail; 12 against 5 compactions) |
| Codex smoke: 2 cases × `none`, `loci` (V0), luna xhigh, 50k (paid, small) | the new build runs under Codex; the reader parses Codex folders |

### 4.2 The screen: luna xhigh, 16 cases, compaction at 50k

SpatiotemporalBench 0.11.0 (release-060), `benchmarks/stbench/subset-16.txt` (4 cases for each robot and environment: AMR in the
warehouse, drone downtown, helper and vacuum in the apartment), checkout c1df626, `--channel rgb_pose`,
the SPEC serve-only (no prompt file, no feed, no carried records), each variant from its own frozen worktree.

| Arm | What | Why |
| --- | --- | --- |
| `none` | the reference agent, compacted at 50k | the floor; the known order needs `none` below `loci` |
| `context` | the reference agent, no forced compaction | how much the loss costs luna here (the room memory has) |
| `loci` (V0) | today's core and schema | the baseline for every variant |
| `loci-v1` | V1 | does the write rule move capture? |
| `loci-v4` | the stack | does the stack keep V1's capture at less cost, and beat `none`? |

`none`, `context` and `loci` ran while the variants were built and reviewed; `loci-v1` and `loci-v4` start after the review's
repair.

**Luna has no loss to recover here** (measured before any variant, the review of 19 October): on memory questions, per case over
16 cases, luna's `context − none` is **−0.031 [−0.278, +0.216]** (all questions −0.077; apartment +0.08, downtown −0.39, warehouse
+0.01), luna scores below zero even with its whole context, and several cases barely pass 50k (`none` reads within 5% of
`context`'s tokens on four). The rule set before the runs (≥ +0.1, else move to 30k) fails, and a lower threshold would not help a
model that does not use its own context. So **the luna screen measures process only**: what each variant makes the agent write and
whether its lookups find it. Its score is reported and used for nothing.

**Decision rules** (repaired after the review, set before the variant runs; luna, each variant against `loci` on the cases both
finished). A variant advances to sol only if every advance condition holds; any kill condition kills it.

| Measure | Kind | Advance if | Kill if |
| --- | --- | --- | --- |
| Answerable object questions whose asked kind the store held when asked | mission-graded | ≥ +15 points over `loci` | no rise |
| Question-time `what=` lookups that find a thing | mission-graded | ≥ +15 points | no rise |
| Refused remembers | guard | ≤ `loci` + 2 points | > `loci` + 5 points |
| Input tokens a case | guard | ≤ 1.5x `loci` (V1); ≤ V1 (V4) | > 2x `loci` |
| Compactions a case | guard | reported | V4 above V1 |
| Scene coverage, things a case, instances against truth (with overcount) | diagnostic | reported; never decides (VISION §8: no recall against a label list) | — |

If both advance, V4 goes to sol when its tokens are lower at no loss on the two mission-graded measures, else V1. If neither
advances, the wording lever has failed on luna; sol then runs V1 on subset-16 only, to tell a weak model from a weak text, and
the held-out step is skipped.

### 4.3 The confirmation: sol high, 32 cases, 50k

- **subset-16:** `none`, `context` and `loci` (V0) started before the review (they do not depend on any variant; a deviation from
  the order above, recorded in §8), then the advancing variant.
- **Validity:** sol's `context − none` on memory questions, per case, must be at least +0.10. If it is not, the held-out cases
  (longer) carry the score claim alone.
- **heldout-16:** `none`, `loci` and the variant on `benchmarks/stbench/heldout-16.txt`, frozen on 19 October before any variant
  result: 4 per robot and environment, drawn with a fixed seed from the 42 reference cases not in subset-16, 43-294 frames (longer
  than subset-16, so more compactions at 50k).
- **The claim**, over the 32 cases (per-case SD 0.46 gives a 95% half-width of about 0.17): the variant minus `none` on memory
  questions with its 95% interval above zero, and the variant no worse than `loci` (variant − `loci` at or above 0, its 95% lower
  bound at or above −0.15). "Memory questions" are the ones `stb_round.py` names in its header; every case weighs the same.

### 4.4 Cost and time

| Step | Runs | Wall | Codex quota (est.) |
| --- | --- | --- | --- |
| Smoke | 4 | 10 min (measured) | < 1 point |
| Luna baselines (`none`, `context`, `loci`) | 48 | `none`, `context` 15-16 min at 6 at a time (measured) | a few points (luna ≈ 690M tokens a point) |
| Luna variants (V1, V4) | 32 | ~40 min | a few points |
| Sol subset-16 (`none`, `context`, `loci`, variant) | 64 | ~1-1.5 h at 4 at a time | ~5-10 points |
| Sol heldout-16 (`none`, `loci`, variant) | 48 | ~1.5-2 h (longer cases) | ~5-10 points |

At most ~18 Codex processes at once (memory note); the weekly window read 0% at the start.

---

## 5. Fairness and generality (set before the runs)

1. **One text per lever, everywhere.** A variant's text is the same on every benchmark and in real use; it names no benchmark,
   question type, category, answer rule or setting. Examples come from three settings.
2. **What the agent may be told.** Its task as the benchmark states it (the same in every arm); that its context will be cut; to
   record what it can see and name. Not: what the questions will ask about, lists of categories, answer recipes.
3. **The model judges.** Sizes, distances, doubt, identity and what is worth a thing are the agent's; loci adds no estimate.
4. **Arms differ in one thing.** Each variant is one frozen worktree; the benchmark's prompts, tools and data are byte for byte the
   reference's.
5. **Developed on subset-16, confirmed on held-out cases.** No case is chosen by what loci answers.
6. **Reported as they are.** Every arm, every failure (thrash, crashes, refusals), in FINDINGS.md, runs.toml and the scoreboard.

---

## 6. Not in round 1, and why

- **Hooks.** The free data says a post-compaction push would mostly repeat the summary while stores are small (§1.2.3); the capture
  nudge needs a PostToolUse context channel Codex lacks; both break AGENTS.md's "no hook adds loci usage guidance" if kept. They return
  when V1 makes stores larger than a summary can restate (then the brief matters), on Claude Code where the hook channel exists.
- **Evidence recall** (`recall` returns frames as images; the agent re-looks). Likely the largest single lever where frames are cheap
  (430 tokens each on VSI; the `context` arm's whole video is 24k tokens), and VISION §7 asks for it. But it needs a loci change
  (image replies), frames on disk (STB serves them inline only) and a fair baseline (a plain photo log without loci). Round 2, on VSI.
- **A scribe** (a second agent that writes from the same stream): the published answer to a task agent that writes selectively
  (levers-literature §1.8), and it would take the writes out of the main context. A harness change; round 2 if V1 falls short.
- **Terse replies:** ~0.9 compactions a case. The `detail=true` JSON copy is 40% of recall-reply characters; a later lane can stop
  advertising it.
- **Claude Code runs:** Dan moved paid tests to Codex for this round. VSI and the field are Claude-only today.

---

## 7. What is decided, and what waits for results

- **Decided now (experiment only):** the arms, the rules in §4 and §5, the regime (Codex, 50k), the models.
- **Waits for results:** whether V1 replaces the core (it changes VISION §2's filter: STORE §12 records it with the rule that
  decides it); whether the lean schema replaces today's; whether the nearest-words miss is adopted (VISION §5 already asks for it,
  so it needs only to do no harm).
- **Dan's call after the round:** hooks as an optional host adapter (they break an AGENTS rule as written).

---

## 8. The review, the repair and the deviations (19 October 2026)

One independent review (Opus 5.5 xhigh) read this doc at b296842, the branches `r1/inventory` (b6344b0), `r1/lean` (ffdd026),
`r1/words` (07a77eb), `r1/stack` (c55f2ce) and `r1/stb-reader` (a87eb79), the run scripts and the finished luna baselines. Its
findings, and what one repair pass did with each:

| Finding | Severity | Repair |
| --- | --- | --- |
| Luna's `context − none` is −0.031 [−0.278, +0.216]: no loss to recover; the paired SD is 0.46, not 0.21 | blocking | luna screens process only (§4.2); the score claim moved to sol over 32 cases (§4.3); §1.3 corrected |
| Scene coverage and things a case as advance rules grade recall against a label list (VISION §8), and things a case rewards duplicates | blocking | both diagnostic; advance on questions held at ask time and lookups that find a thing; an instance measure with an overcount added (diagnostic) |
| Sol had no power, no frozen held-out list, no definition of "no worse" | should fix | 32 cases, `heldout-16.txt` frozen, "no worse" defined (§4.3); sol's `context` arm was already running |
| V1's "in/on a remembered thing" makes a placeless new thing when the agent writes a name | should fix | "by its handle" (r1/inventory) |
| V2 dropped structural limits and two warnings, so refused calls looked allowed | should fix | `minItems`, `minProperties`, nested `additionalProperties`, "lat/lon only" and the unknown-name sentence restored (r1/lean) |
| Decision rules did not say how conditions combine, and had no compaction guard | should fix | every advance must hold, any kill kills; compactions a guard (§4.2) |
| Claims stronger than their sources (the hook evidence, "every memory that scores", V3's counts, modelled numbers, Codex's 512) | should fix | §1.1, §1.2, §3.2, §3.3 corrected |
| "First time you see it" can read as "only once"; V1's tensions with AGENTS.md and VISION §4; its clauses come from VSI's question types | minor | wording repaired; tensions and origin stated (§3.1) |
| r1/words recorded a STORE §12 decision before results; `FRAGMENT_MIN` is tuned on a replay | minor | marked proposed (c48bb7c); stated (§3.3) |
| The reader counts a miss after a `Normalized:` line as found; `arm.sh` always logged exit 0 | minor | reader repaired (r1/stb-reader); `arm.sh` logs the real exit code |

**Deviations from the plan as first written.** The sol baselines (`none`, `context`, `loci` V0 on subset-16) were launched at
02:02, before the review, to use idle capacity; they run only the reviewed baseline build, never a variant, so no repair could
have changed them. The luna screen's score rule was dropped after the baselines showed no loss (above), before any variant ran.

**Sol at 50k fails the validity rule on both case sets** (measured 03:55, before any sol variant ran): `context − none` on memory
questions, per case, is +0.075 [−0.002, +0.153] on subset-16 (sol compacts 0.4 times a case there) and +0.083 [−0.045, +0.211] on
heldout-16 (1.5 a case); only 4 and 12 memory questions lost their evidence to a compaction. `loci` (V0) − `none` is +0.033 and
−0.027; on the 16 lost-evidence questions `loci` recovers about half of `context`'s gain (+0.25 and +0.17 against +0.60 and +0.31,
intervals across zero). So the sol score test moves to **25k on all 32 cases** (`cases32.txt` = subset-16 + heldout-16): `none`,
`loci` (V0) and the luna screen's variant; the `context` arms never compact, so the 50k ones are reused. The claim's rule (§4.3)
is unchanged, judged at 25k over 32 cases, on memory questions and, as the more direct estimand, on the fixed set of questions whose
evidence `none`'s compactions removed (`benchmarks/stbench/arms.py`).

**The luna screen's verdict** (04:15, 12 cases every arm finished; 4 variant cases lost to OpenAI capacity errors): neither
variant advances by the rules above. Held at ask time: V0 22%, V1 41%, V4 48% (advance); lookups that found a thing: 68%, 78%, 79%
(the rule asked +15 points; lookups doubled and tripled); refusals 2.2%, 4.3%, 2.3% (V1 misses the guard by 0.1 point). The rule's
fallback is V1 on sol over subset-16 only. With quota to spare (10% of the week used), sol runs **both V1 and V4 at 25k over all 32
cases, labelled exploratory**: a sol result for either cannot adopt it; that needs a fresh, pre-registered test. FINDINGS (19
October, small hours, round 1) has the table.


**Sol at 25k, the round's score test** (08:38; FINDINGS, 19 October, morning): over 30 paired cases no variant beats `none` or today's
core (V0 −0.031, V1 −0.047, V4 −0.080 on memory questions); on the 38 questions whose evidence `none`'s compactions removed, V0
recovers about half the loss on the shorter cases and none on the longer ones, and V1 is worse than V0 on the longer ones (−0.253
[−0.461, −0.045] over cases). The write rule raised capture (asked kinds held 48% → 58-59%; recall after a compaction 45% → 85-89%) at
1.4x the tokens and half again the compactions. **Deviation:** at Dan's request (08:20), the four V1/V4 cases still unfinished that
held no lost-evidence question (52c032 and 597d6c in each arm) were stopped by `cancel_zero_cases.ps1`; 30 cases are paired.
