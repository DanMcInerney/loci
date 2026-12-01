# The agent interface: how an agent gains a spatio-temporal memory

Implementation follow-up: the core changes and current evidence are recorded in
[implementation and results](e2e/bench/INTERFACE-RESULTS.md). E0's scientific gates
remain failed; the user subsequently authorized Codex-only paid diagnostics.
The original proposal and its acceptance thresholds are preserved below.

Status when proposed: **hypotheses, 27 September 2026; nothing here is built.** A review of how live agents actually used loci
(`codex/fidelity-foundations`, `dev/e2e-handoff-2026-09-27/`), of Codex's recommendations, of the agent-facing surface
as measured on that snapshot, and of outside work on agent ergonomics and embodied memory. It ends in testable
hypotheses, an evaluation plan and a build order. Labels as elsewhere: **published**, **checked** (re-verified here),
**proposal** (ours, untested). Settled by STORE's rules: future-proof, simple, elegant.

**Implementing this? Start with §13, then §10 and §9.**

---

## 0. The short answer

**The record is right; the agent surface is a database API, and an agent in a robot's loop needs a memory.** Evidence,
append-only attributed claims with two time axes, and disposable beliefs are the correct trunk, and Codex is right to
keep them. But the way an agent meets that trunk was designed like an API for a careful programmer: pull-only, exact
words and IDs, write-and-hope. The live runs show what agents do with such a surface: they write, and they barely read.

| What the runs show | What it means |
| --- | --- |
| The only complete live session with a transcript made 25 claim calls but **1 view and 1 query** over 20 photos | loci was used as a write-only log; the agent's own context window was its memory |
| 47 derived things against 20 relevant annotated objects (6 matched; the 47 include unannotated floors and walls, so this bounds fragmentation from above); the same pixels labelled "sofa" then "couch" become two things (probe, §2) | identity was never asked at the moment the agent could see the image and the memory together |
| Zero metric object positions in all seven live stores; later, without new agent work, adopting depth on a copy gave 27 and triangulating the agent's own `same_as` links gave 8 | the store waited for a range; the agent did not know to give one; neither filled the gap |
| Patrol v1: **zero claims** in all three sessions; the agent dead-reckoned in its head | agents do not write what the loop does not require |
| Two patrol misses were the agent's own arithmetic on loci's numbers | agents compute instead of asking unless the answer already holds the number |
| ~2.45 tool calls per photo at ~46k input tokens per call (2.25M input tokens for 20 photos, 97% cached) | cost is dominated by the number of turns per observation, not by response size |
| In Claude Code, server instructions and each tool description are cut at 2,048 characters (checked in the 2.1.283 binary; the harness does not raise it): loci's instructions stop mid-step 4 of 7, and 19 of the 26 `query` op signatures never reach the model | the surface a Claude Code agent sees is not the surface we wrote |

The one-sentence principle this document argues for: **memory must meet the agent at the moment of perception and
decision, in the agent's own terms, and every write must come back with what the memory made of it.** Concretely,
six changes, all views, feeds and translation layers over the unchanged record (§8 has the hypotheses, §9 the tests, §10 the order):

1. **Situated observations.** Deliver each observation *with* what memory holds about that view: things expected in
   it, things recently seen, open questions touching them, categories in use, and what the store made of the
   previous batch. Pull becomes push.
2. **Refer to what memory already holds.** Give the agent a short menu of what the store can name: earlier views,
   known things (shown in the frames where the agent itself outlined them), the words in use, ruler cells in the image
   margin, and only when tools or poses exist, detector boxes and projected regions. It answers by reference: "same
   view as f-0031", "sofa-3 is here, C2:D3", "new: ottoman, B4", "tv-1 absent". At the floor the menu comes from
   memory alone, with no detector; re-identification becomes the cheapest thing to write.
3. **One round trip per observation.** Submit this observation's judgments, acknowledge it and receive the next
   situated observation in one call. Feedback on the batch rides in the next packet, so it cannot be skipped. The
   call belongs to the loop package (nervelet or any other); loci supplies what it carries.
4. **Never a silent miss, never a hidden vocabulary.** An empty `find` returns the categories in use and candidates;
   a label loci's kind table does not know is flagged at write time. loci keeps no synonym table; the LLM matches.
5. **The agent is not the ingestion path.** Sensors are retained by the robot's software; the loop wakes the agent for
   decisions (a new candidate, a lost target, a contradiction), consolidates in batches, and reads compact,
   egocentric answers.
6. **Design for the hosts as they are.** Fit the working loop into the 2,048 characters Claude Code shows of server
   instructions and each tool description, with everything else one call away; push changes through session hooks
   or channels, since resource notifications reach no model in either host.

Every one of these is scaffolding for today's models, so each is a *view* that can be measured per client model and
switched off when a model no longer needs it (STORE §4, "helper views are producers too"). None enters the record.

---

## 1. How the live agents used loci

Sources: `snapshot/e2e/bench/CONTINUOUS-RESULTS.md`, `OPUS-FOLLOWUP.md`, `snapshot/e2e/RESULTS.md`,
`snapshot/E2E-AGENT-HANDOFF.md` (all under `dev/e2e-handoff-2026-09-27/` on `codex/fidelity-foundations`). The native
transcripts are not in the handoff; the counts below are those the reports record.

| Run | What the agent did | Interface reading |
| --- | --- | --- |
| Six-way continuous ladder, 300 s, Luna xhigh / Sol high × photos / metadata / processing | 0–20 photos each; 34–86 sightings; 0–28 `same_as`; **0 positions, 0 retractions, 0 trust changes**; one arm stalled on its first photo | writes happened because the loop required a write; nothing required a read. Pixel-level depth could not be sampled over MCP before adopting it (E2E-AGENT-HANDOFF, "confirmed") |
| Sol high, metadata, 20-photo prefix, with transcript | 21 feed calls, 25 claim calls, **1 view, 1 query**, 1 retraction; 66 sightings, 19 `same_as`; 47 things; 6/20 relevant objects covered; 0 positions until conditional triangulation gave 8 (median radius 2.96 m) | the observation carried no memory, so identity can only have come from the agent's own context (an inference; the transcript is not in the handoff); after compaction or a reset that context is gone |
| Copy-only depth adoption on Sol's processed store | 66 → 31 things; 0 → 27 metric positions, without any new agent work | geometry is what lets the tracker join; the agent never adopted the depth, and nothing in the loop showed what adopting it would change |
| Fast-tier patrol v1 | **zero claims** in all three sessions; commands summed in the head | "keep what matters" in the prompt is not enough; memory must be on the loop's path |
| Fast-tier patrol v2 | two misses from the agent's arithmetic on loci's numbers; fixed by answers that already hold the number | answers should be the finished number, in the frame the agent acts in |
| First suite, memory scenario | the notes baseline found its own notes on 2 of 3 seeds; loci v2 kept names and the person's words | loci's value is highest across sessions, exactly where it must be read without being asked |
| House (three days, fresh sessions) | loci 0.86 vs files+Python 0.64, at ~40% of the cost and a quarter of the time | when the agent does read, the memory pays |

Two caveats that Codex also makes and I keep: one transcript is not a behavioral study, and none of these runs
compared interfaces on the same evidence. They are enough to form hypotheses, not to accept them.

---

## 2. What the surface costs and hides (checked)

Measured on the snapshot (`uv sync --extra dev`; `python -m loci.eval.fidelity --frames 40 --seed 2`; stores opened as
an agent and called through `mcp_server.call`, exactly as MCP would). Tokens ≈ characters / 4.

| Probe | Result |
| --- | --- |
| Up-front cost | server instructions 5.7k characters (~1.4k tokens); tool list 18.3k (~4.6k), almost all of it the `query` description of 28 ops in one string; `view(kind="guide")` 25.4k (~6.3k); `docs/` 100 KB (~25k) |
| What Claude Code shows of it | a 2,048-character cap per tool description and on server instructions (Claude Code's changelog, 2.1.280: `CLAUDE_CODE_MAX_MCP_DESCRIPTION_LENGTH` "changes the 2,048-character cap"). Instructions end at "…and what a det", mid-step 4: the query how-to (5), people's words (6), brief/review/agenda (7), batching, retries and the rough-position example are cut. `query` shows the signatures of `claims`, `evidence`, `why`, `history`, `names`, `subject`, `measure` (and `receipt`, `calibrations` on the snapshot); `at`, `find`, `entities`, `changes`, `near`, `camera_path`, `agenda` are cut. Codex shows everything (research brief, Codex source) |
| Unknown arguments | refused by name with the op's signature (`find takes no argument 'limit'`): good, and under the cap it is how a Claude Code agent discovers signatures, one failed call each |
| `entities` | ~190 tokens per thing; the same position appears three times (`state_at.at_m`, `position_m_in_island`, `at_m`) with an axes sentence repeated per thing |
| `find("seat")`, nothing labelled seat | `{"at":…,"counts":{},"entities":[]}`: a silent empty. Nothing says a vocabulary exists or that `alternatives=True` would help |
| `find("seat", alternatives=True)` | ~820 tokens of "recent example for agent review" entities, not ranked by any relation to "seat" |
| `at("couch")` when `couch-a107` exists | `unknown_subject`; the error lists declared names but not entity handles. `find` → copy handle → `at` is two round trips |
| A batch writing a "couch" sighting | returns `{"run":…,"claims":[…]}` only: not that it became new thing `couch-a107`, not that it is unplaced, not that `sofa-2baa` holds the same pixels one photo earlier. Codex's `query("receipt", run)` does say entity and placement, if the agent thinks to ask |
| Same box, "sofa" in one photo, "couch" in the next | two things. `Kinds.label_factor` gives couch/sofa, sedan/car, man/person, quadcopter/drone and UAV/drone all **0.1, the same penalty as car/truck**: a word loci does not know counts as evidence of a different thing |
| "quadcopter" or "UAV" for the red drone | not in the kind table: treated as **movable furniture** (still while watched, no top speed, not a flyer). "drone" gets a flyer with a 30 m/s prism. A synonym silently changes the tracker's physics |
| The agent tries to fix it | declaring `loci.kind` for "couch" leaves couch/sofa at 0.1 (a declaration cannot say which kind a word belongs to); a declared "quadcopter" that moves by itself at up to 30 m/s **still does not fly**: flyers are a fixed set, {bird, drone}, that no declaration extends |
| Pointing precision | every pixel an agent points at is assumed within 1.5 px (`PIXEL_SIGMA`, `measure.py`), in lifting and in triangulation; no claim can say otherwise. A weak model's box is treated as precise |
| Validation errors | good: `unknown keys ['confidence']` with the allowed keys; `sigma_m` → the accepted forms. Strict, explicit, cheap to fix |

The errors are a strength worth keeping. The rest are the same pattern: the store knows something the agent needs at
that moment (the vocabulary, the entity it just made, the physics a word implies) and does not say it. The last two rows
are worse than hidden: they are prescriptions the agent cannot override, which is the one thing VISION's "least
prescription" rules out.

---

## 3. Codex's recommendations: agree, and where I'd move the weight

| Codex (FINAL-RECOMMENDATIONS, FIDELITY-REVIEW) | My view |
| --- | --- |
| Keep the evidence/claims/beliefs trunk, five verbs, stdlib record, append-only history | **Agree.** Everything below is views, feeds and a translation layer over it |
| Retain captures independently of agent attention (adapter), report captured/selected/retained/delivered | **Agree, and go further**: at the ceiling the agent should never be the ingestion path; it is woken for decisions (H10) |
| No universal joint fit, no generic size-to-range, no F8 quarter-sigma restatement detector, no synonym ontology | **Agree** on all four |
| Four focused journeys against a competent files/notes baseline, with resets and fixed populations | **Agree**; add "same model twice" to every cell, because nondeterminism is the thing to measure (H15) |
| Score outcomes, not prescribed call sequences | **Agree** for mission grades; but record interface metrics (calls, reads, validation errors, tokens per observation) alongside, since they are what an interface change moves |
| "Fix concrete missing information in existing answers when a trace shows it"; typed-tool redesign and write feedback deferred | **Disagree on emphasis.** The traces already show the failure is the *interaction pattern*, not missing fields: brief, review, receipt and `alternatives` are all opt-in pulls an agent must know to call, and the one full transcript shows it calls almost nothing. Push the memory into the loop (H1–H3) |
| Separate commit from interpretation; receipt as a read after commit | **Agree on the semantics.** Deliver the receipt in the next observation packet: committed first, interpreted second, and unavoidable (H2) |
| `find(..., alternatives=True)`, bounded suggestions, categories | **Keep, but invert the default**: a miss always carries the vocabulary; suggestions are ranked by relation to the query (words, notes, optional embeddings), not recency (H5) |
| Mission target anchored to evidence, not a derived handle | **Agree**, and apply it to every reference: "sofa-3 is here" is stored as `same_as` to sofa-3's anchor *sighting*, never to the handle (§5.3) |
| (not addressed) how an LLM should refer to image regions | Pixel boxes typed by a weak model claim a precision it lacks (loci assumes 1.5 px). Selection over generation, with the candidates drawn from memory so it works at the floor with no detector: known things, earlier views, words in use, ruler cells (§5.1, H4) |
| (not addressed) code mode vs MCP | DESIGN says "Python first", but the live e2e disabled shell and Python. Test it (H12) |
| (not addressed) how an agent should state doubt | Free numeric `p` is where LLM nondeterminism is largest; test a fixed verbal scale (H14) |
| (not addressed) what each host actually shows the model | Checked: Claude Code cuts loci's instructions mid-step 4 and 19 of 26 op signatures; the Claude Code arms of past suites ran under that cap. Reported: resource notifications reach neither host's model, so STORE §9's pinned-question subscriptions need a hook or channel path (H10, H13) |

---

## 4. Principles for an agent-facing memory

These refine VISION §1 for the interaction itself. Each is backed by a finding above or by outside work (§12).

1. **Situated over searchable.** Memory is most useful at the moment the agent perceives and decides. Deliver the
   relevant slice with the observation; keep search for questions the agent brings itself.
2. **Every write is a question.** "Here is what I saw" should come back as "here is what that became": the thing it
   joined or created, placed or why not, what it might duplicate, what a label implies.
3. **Selection over generation, from memory first.** Choosing a known thing, an earlier view, a word in use or a
   ruler cell is more reliable than typing IDs, synonyms or pixel coordinates, and it is where a weak model gains
   most. At the floor the memory is the only candidate set; tools add to it, never replace it. Always keep a
   free-form fallback so a strong model is never constrained.
4. **Loud misses, visible vocabulary.** An empty answer names what exists and what would find it. loci never decides
   that two words mean the same thing; it makes sure the LLM can.
5. **Answers are finished and egocentric.** The number asked for, in the frame the agent acts in (range and bearing
   from the robot now), with its doubt and age, then world coordinates. Totals first; lists as compact rows.
6. **The agent is woken, not fed.** Sensors stream into the record without the agent; the agent spends attention on
   events, consolidation and decisions. Per-frame agent processing is a test harness artefact.
7. **Beliefs, not claims, are the unit of stability.** Agents are nondeterministic; two runs will write different
   claims. The interface should make the same evidence converge to the same beliefs (§7).
8. **Design for the host, measure per host.** What a model sees is decided by its harness: Claude Code cuts each
   tool description and the server instructions at 2,048 characters and moves oversized results to a file; both
   hosts show only `structuredContent` when a result has it; neither turns a resource notification into a turn. Put
   the loop first, keep the rest one call away, and compare interfaces within one harness and one model.
9. **Scaffolding is a view, and it fades.** Marks, packets, crops, row formats and verbal scales are derived views,
   measured per client model and switchable; the record never depends on them. A future model that reads raw
   sensors and writes world-frame claims directly uses the same five verbs, in code, with none of the scaffolding.

### 4.1 loci and the loop

The loop the agent lives in (when it is woken, what it sees, whether its answer still counts, which actions run) comes
from a separate package: nervelet, or any other loop or control package. loci must not own it, depend on it or assume
its shape. So everything this document proposes for the agent's side is split in two: what loci computes, and what a
loop does with it.

| Piece | Owner | How |
| --- | --- | --- |
| Acting, fast control, tracking at frame rate | the robot's software and controller | outside both |
| Retaining captures independently of the mind | an adapter between the robot and loci | `add` and the robot software's own claims (Codex's recommendation 2) |
| When to wake the mind, deadlines, leases, acknowledgements, what one call carries | the loop package | its own API (nervelet: triggers, `Decision`, `observe`/`wait`/`answer`/`act`) |
| The memory slice for an observation: referents, candidates, words in use, last receipt, open questions | loci | `view(kind="observation", photo=, since=, budget_tokens=)`: text, data and images |
| Turning the agent's references into claims | loci | `claim_batch(drafts, cursor=)` accepts reference forms (`is`, `new`, `at`, `same_view`, view states) and resolves them against the cursor the slice was built at |
| What changed and what matters now | loci | `diff(since=cursor)`, ranked; the loop decides whether it wakes anyone |

Four properties make that split work with any loop:

1. **Pure functions of (record, cursor).** Every slice, menu, receipt and diff is deterministic given the record
   and a cursor, so a loop can compute it off its own thread, cache it, show its age and replay it. nervelet's
   situation hooks must return in about 10 ms and a resolve can take seconds, so the adapter pushes the latest slice
   into a latest-wins stream (nervelet: a `sample` stream with a `max_age`), and the hook reads it.
2. **loci never calls the loop.** It never schedules, waits or blocks; loops pull, or the adapter pushes loci's
   outputs into the loop's streams (a ranked diff becomes an `event` stream that the loop's triggers wake on).
3. **The reference vocabulary is loci's.** A loop forwards the agent's reply as opaque JSON; loci validates it and
   answers with `LociError` (`where`, `allowed`), which the loop shows to the mind. No loop reimplements what "is
   sofa-3" means.
4. **The cursor travels with the question.** A slice names its cursor; the reply names it back; references resolve
   against it, so a resolve in between cannot change what "sofa-3" meant when the agent saw it.

Some loop features fit the memory well without loci knowing about them: nervelet's closed-choice `Menu`s can carry
"tv-1: in view, out of view, absent, can't tell"; its `event` streams with interrupt delivery can carry "target lost".
Those mappings belong in a thin optional adapter that depends on both public interfaces, as Codex recommended, and
the same slices must serve the mapping feed, a plain script or a loop nobody has written yet.

---

## 5. The loop, floor to ceiling

### 5.1 Picking needs something to pick from

"Selection over generation" only helps when there is a set to select from. At the floor there is no detector, no
depth, no pose and perhaps no capture time: nothing proposes regions in the image, and nothing can project a known
thing into it. So the design starts from what exists at the floor: **the memory itself**. Everything the agent has
already recorded (things, the views it saw them in, the words it used) is a menu of referents, and the choices that
matter most at the floor are among those, not among image regions.

Two kinds of image work must be kept apart. *Perception* (detecting, segmenting, estimating depth, embedding) is
fallible, model-based and optional; it is absent at the floor. *Rendering* (cropping, scaling, outlining the agent's
own earlier regions, printing a ruler in the margin) is deterministic bookkeeping over retained pixels, which the core
already does with Pillow for its photo and review views. The floor excludes perception, not rendering. If even
rendering were unwanted, every referent below still works as text, and the agent opens earlier frames itself.

| Referent | Where it comes from at the floor | What higher rungs add |
| --- | --- | --- |
| Earlier views (`f-0031`) | the last few frames, and frames that share things with them through the agent's own identity claims | frames whose recorded pose is near this one |
| Known things (`sofa-3`) | the agent's own earlier sightings, each shown as the frame where it was best seen with its region outlined (not a tight crop, so a bad box still shows the right context); ranked by recency, co-visibility with things already matched in this frame, and mission interest | projection into this frame from poses and places |
| Words in use | the categories the store holds, with counts | the same |
| Image cells (`C2`, `B2:D4`) | a ruler printed along the image's edges (letters across, numbers down), never lines through the picture | kept as a fallback |
| Tool proposals (`d3`) | none | detector boxes, masks |

What the agent can answer, each translated by loci into ordinary claims:

- **"same view as f-0031"** (with p). The agent's own place recognition, recorded as a `loci.motion` of zero shift and
  turn with its doubt (the "same place" move loci already accepts). It joins the two photos in one island. At the
  floor this is the only geometry there is, and it is what makes expectation possible: a thing that does not move by
  itself, outlined at C2 in f-0031, is expected near C2 in a photo with the same view. A small turn ("the same, turned
  a little left") is the same move with a `turn_deg`, read through the default field of view with its stated doubt.
- **"sofa-3 is here, C2:D3"**, or **"sofa-3 is here"** with no place in the image: a sighting on the cells (or the
  whole image) and `same_as` to sofa-3's anchor sighting.
- **"new: ottoman, B4"**: a sighting with its labels and a note.
- **For each known thing the packet listed: in view, out of view, absent, or can't tell.** "Out of view" means the
  camera looks elsewhere; "absent" means the view covers where the thing was and it is not there. Only "absent" is
  evidence of absence, and at the floor only the agent can judge that a view covers a place; it is recorded as that
  judgment, with its own miss rate, in the photo's `loci.searched`. In a street, "car-3: absent" from the same view a
  second later says the car left its place, not that it stopped existing: a mover seen moving becomes unknown, with its
  last place, speed and heading.

Four things decide whether this helps or hurts. Each is part of H1 or H4.

1. **Honest precision.** loci assumes every pointed pixel is within 1.5 px (`PIXEL_SIGMA`, `measure.py`), and
   triangulation uses the same figure. A weak model's typed box does not have that precision, and the e2e suite
   already found intervals from one pointed pixel too tight. A cell range carries its precision with it: the region is
   the cells and the pointing doubt is half a cell. Two runs are also more likely to pick the same cells than the same
   pixels. A strong model keeps boxes, points or masks, with a stated pixel doubt (`sigma_px`, a small vocabulary
   addition) instead of the fixed 1.5 px.
2. **When the agent sees memory.** *Memory first*: candidates are in the packet before the agent looks, which makes
   "is sofa-3" easy and invites anchoring on the store's expectation. *Perception first*: the agent writes what it sees
   on a clean image; the receipt answers each new sighting with gated candidates (same kind or an unknown word, never
   seen in one photo together, possible at the kind's speed) shown as outlined earlier frames; the agent settles them
   in its next call. That is the order tracking systems use (detect, then associate), keeps the first read
   independent, and costs one observation of lag but no extra call. H1 tests both orders.
3. **List effects.** Language models favour some positions in a list and accept offered answers too readily. Keep
   the menu short (at most eight things, "and 12 more chairs: ask"), make "new" and "none of these" first-class, rotate
   the order with a recorded seed, and, in evaluation only, add a canary candidate known to be wrong to measure how
   often agents accept what they are offered.
4. **The scaffold hides pixels.** Numbers and outlines drawn on a picture cover content and pull attention to what
   is marked; the red drone may be three unmarked pixels. The clean image always comes first, rulers stay in the
   margin, and outlines or tool marks go on separate images.

Ranking by recency may use the order frames arrived in, but that order is never written as a capture time: an untimed
photo stays untimed (docs/agents.md). The menu is a view; the claims are what the agent chose.

### 5.2 An observation packet (proposal)

What the agent receives when woken for a frame: the loop's own observation (nervelet's `Situation`, the mapping feed's
photo) with loci's slice from `view(kind="observation", photo=…)` attached, built from beliefs at a record cursor.
At the floor, memory first:

```
obs f-0042 · 42nd frame (no capture time) · pose unknown · no processing tools
your last batch (f-0041): lamp-7 NEW · sofa-3 re-seen · "couch" is not a word in use; "sofa" is (sofa-3)
previous frame f-0041 showed: sofa-3 sofa (C2:D3), lamp-7 lamp (A1:A2)
earlier views sharing things with it: f-0031 (sofa-3, tv-1), f-0012 (tv-1)
things (outlined in the frames where best seen): sofa-3 · lamp-7 · tv-1 · chair-2      [images 2–3]
words in use: chair 6 · table 3 · door 2 · lamp 2 · sofa 1 · tv 1
ruler: A–H across, 1–6 down                                                             [image 1: the clean frame]
```

With poses, depth and a detector, the same shape fills further: a "you" line with the robot's place and heading and
the move since the last frame; which recorded readings are shadowed and how to adopt them; projected regions for
things whose place falls in the frame (drawn as their 95% region on a separate image, labelled "expected"); detector
proposals `d1…dn`; egocentric range and bearing for each expected thing; open questions touching them. **One packet
shape, filled as far as the evidence allows.** About 300–600 tokens of text plus two or three small images.

`f-0042` is a name the adapter declares for the frame (`loci.name`; names are accepted as subjects everywhere), so the
agent never copies a 16-hex evidence ID.

Weak results must still be usable. Without metres, memory is topological: which things were seen together, in what
order, on which side of each other in a shared photo (`angle_in_photo_deg` exists), and in which cluster of views.
Answers at the floor should lead with that ("seen with tv-1 in 6 photos, always to its left; last f-0031") before the
honest "distance unknown" and its fix, so a floor agent can still act ("turn back toward the TV"). Relations the agent
writes ("the cup is on table-2") belong here too. Codex is right that they should not constrain geometry until a
resolver knows what they mean; but they need no resolver to be *answered*: with no metric place, `at(cup)` can say "on
table-2, as said at f-0031", as anchor-relative places do in OCC4M and R4DSG (§12, reported).

### 5.3 One reply per observation (proposal)

The call itself is the loop's (in nervelet, an `answer` that carries the write and returns the next observation, as
`wait` does; H3); loci defines only what `claims` may contain. At the floor:

```python
next(done="f-0042", claims=[
  {"same_view": "f-0041", "turn": "a little left", "p": 0.7},   # the agent's own place recognition
  {"is": "sofa-3", "at": "C2:D3"},
  {"new": "ottoman", "at": "B4", "labels": {"ottoman": 0.6, "stool": 0.3}, "note": "round grey pouf"},
  {"thing": "lamp-7", "view": "out"},                             # the camera turned away from it
  {"thing": "tv-1", "view": "absent"},                            # this view covers where it stood
  {"searched": ["person", "drone"], "p_miss": 0.4},
])
```

Higher up, the same reply may also use tool proposals and precise regions: `{"mark": "d3", "is": "chair-2"}`,
`{"mark": "d5", "not": "a reflection in the TV screen"}`, `{"box": [212, 118, 340, 260], "sigma_px": 4, "new": "bin"}`.
Raw drafts remain accepted alongside all of these.

loci translates the reply into ordinary drafts and one `claim_batch` pinned to the slice's cursor. Cells become a box with a pointing doubt of
half a cell; `same_view` a `loci.motion` with zero shift, the turn and their doubts; `is` a `loci.same_as` to the
thing's **anchor sighting** (an evidence region, so the claim keeps its meaning if the thing is later split); `new` a
`loci.sighting` and a `loci.note`; `not` the agent's own sighting at p 0 on a tool's region, weighed against the tool's
by trust; every `is`, `absent` and `searched` of the observation folds into that photo's one `loci.searched` for the
agent's family. The record is unchanged; referents resolve deterministically from `(photo, cursor)`, so a replay
reproduces them. `is` without a `p` takes a default the packet states (H14 tests fixed words instead). The next packet
reports what the batch became.

Tool proposals also make the agent the tools' grader at no extra cost: every `is` or `not` on a detector's mark is a
confirmation or refutation that the scorecard counts, which is how STORE §4 says tools earn weight. Today that
requires the agent to write a separate claim about a tool's output, which no live report records. And "absent" answers
the other half of "not seen is not gone": today it rests on the agent remembering to write a `loci.searched` for every
photo, which none of the live reports records an agent doing.

### 5.4 The red drone, end to end

Mission: "Scout this block, find the red drone, then follow it at about 10 m."

- **Scout.** The robot's software streams frames, odometry or GPS, and optional detector boxes into loci without the
  agent. The adapter wakes the agent every N seconds and whenever a mission-relevant candidate appears (a detector's
  "drone" or "bird", anything red the agent marked as interesting). Each wake is a packet.
- **Candidate.** The agent notes a speck: `{"new": "drone", "at": "B2", "labels": {"drone": 0.4, "bird": 0.4}, "p":
  0.5}` with interest 0.9. The receipt tells it that "drone" is a flyer with a 30 m/s bound. With poses, later packets
  show the speck's expected region; "is" confirms it; bearings from different robot poses narrow its place. loci's look
  suggestion (H17) says which move gives the best baseline.
- **Follow.** The agent names the target (`loci.name target → drone-1`, anchored to evidence) and hands the fast loop
  to the controller ("track drone-1 at 10 m"). The controller's tracker writes sightings at frame rate as a producer.
  The agent is woken only when the tracker reports a loss or a low-confidence handoff.
- **Reacquire.** The wake packet is a reacquisition card: the last good view of the target beside each candidate, with
  gap, distance, the speed each join needs against the prism, and p. The agent answers with one `is` (or "none").
- **Answer and grade.** `at(drone-1)` gives range and bearing from the robot with doubt and age; `velocity(drone-1)`
  its speed and heading; `measure(robot, drone-1, last_s=60, within_m=13)` gives `true_for_s` for follow compliance,
  the same function the evaluator uses against the simulator's truth.

At the floor the same mission is honestly impossible past "seen in frames 41–47, last near B2 8 frames ago, distance
unknown: a range, a size, or a second viewpoint would settle it". The agent can still state a rough range itself,
with a wide sigma, and "same view" picks still tell it whether the drone left the part of the sky it was in. At the
ceiling it should work from the first minute.

---

## 6. Vocabulary: couch, sofa and quadcopter

The problem appears in four places, and they need different answers. The rule across them: flexible on vocabulary,
strict on physics and geometry.

| Where | Example | Answer |
| --- | --- | --- |
| Writing across photos | "sofa" at f-0040, "couch" at f-0041 → two things, 0.1 join factor | **Prevent**: the packet lists categories in use; the receipt says "'couch' is not in use; 'sofa' is (sofa-3)"; referring to sofa-3 lets the agent say "is sofa-3" without naming its kind at all |
| Querying later | a new session asks for the couch | **Never miss silently**: a miss returns the category list with counts (≈3 tokens per category) and the top candidates by word, note and, if a producer exists, embedding similarity. The LLM picks. Accept a unique label as a subject (`at("sofa")` when one thing is a sofa) and list the choices when several are |
| Across models and granularity | Haiku's "couch" vs Opus's "sectional sofa"; "chair" vs "armchair" | the agent relabels things (`loci.label` on the thing, attributed, reversible); a curator pass does it in bulk; the kind's head noun keeps "grey sofa" and "sofa" together already |
| Physics behind words | "quadcopter" → furniture semantics | **Surface the prior and let the agent own it**: at write time, name the kind a label maps to and what it implies, or that it has none. The agent declares which kind a word belongs to (`loci.kind {label: "quadcopter", kind: "drone"}`) or what an unlisted kind is (moves, speeds, **flies**). At mission start it may declare the kinds that matter |
| Words loci does not know | "couch" vs "sofa", "lamp" vs "vase": both 0.1 today | **Unknown is not different**: a pair of words with no known kinds is no evidence either way; only known-different kinds (car/truck), declared differences or an embedding producer's low similarity should lower the odds (H6 tests the false-join cost) |

What loci must **not** do: ship a synonym table or ontology (it rots, it is English-only, and it is exactly the
judgment a better model makes better), or merge labels by lexical similarity ("seat" in "three-seater" already
matches a sofa's note by substring; lexical closeness is not meaning). What it should keep for the future: the crops.
A label is a lossy summary chosen by one model at one moment; the pixels let a later model re-label from evidence,
and let an agent match "the grey couch" to `sofa-3` visually at a cost of tens of image tokens per crop.

Kind membership as a declaration (`loci.kind {label: "couch", kind: "sofa"}`) is the agent's synonym table, not
loci's: attributed, reversible, per place, in any language, and applied everywhere the store compares labels (joins,
counts, `find`). Today no such statement is possible (§2), so it is part of H6 rather than a fallback.

### 6.1 Prescriptions to surface

The same reasoning applies to every built-in assumption that decides an answer. None needs removing; each should be
visible where it acts, and the ones that are beliefs about the world should be overridable by declaration.

| Built in today | Acts on | Make it |
| --- | --- | --- |
| Kind table (motion class, speeds); unlisted = movable, no top speed | identity joins, the prism, densities | stated in write feedback and in `how`; `loci.kind` overrides motion and speeds (exists) and should also set kind membership |
| Flyers: a fixed set, {bird, drone} | whether densities are per m³ or top-down per m² | a column of the kind table that a declaration can set; today nothing can |
| `LABEL_FACTOR` 0.1 between different kinds **or different unknown words** | joins across synonyms | 0.1 only for known-different kinds; named in `same`'s `rests_on` when it decided the pair |
| `PIXEL_SIGMA` 1.5 px for any pointed pixel | lifting and triangulating boxes | a stated `sigma_px` per sighting; ruler cells carry half a cell |
| Default field of view 70° ± 25° without `loci.camera` | lifting boxes | already in `how`; show in the packet's "recorded" line |
| `P_PLACE_ONLY` 0.75, `p_exists` < 0.5 = candidate, `find`'s 0.2 label floor | joins, counts, search | named when they exclude or cap something the agent asked about |
| Trust priors (tools shadowed until declared or measured; agent moderate) | whether depth or a detector counts at all | the packet's "recorded" line says which readings are shadowed and how to adopt them, since the live agents never found out |

---

## 7. Nondeterminism

An LLM is a noisy sensor of meaning. The same model on the same frame will pick different boxes, words and
probabilities. loci's layering already treats claims as noisy and attributed; the interface should add three things.

- **Anchor on the store, not on phrasing.** Showing existing things, earlier views and words in use turns each
  judgment into a choice among the memory's hypotheses plus "something new". Choices vary less than free text. The
  risk is anchoring: an agent told "sofa-3 expected here" may accept it when a lookalike stands there. That is why
  H1 is tested with swapped lookalikes and moved objects, in two orders (memory first, perception first; §5.1).
- **Resample where it matters, not everywhere.** Identity judgments that decide a join at p near 0.5, or a target
  handoff, can be asked twice (the same agent later, or an independent subagent). Disagreement becomes an open
  question, never an overwrite. Claims from the same family about the same subject count once, so resampling cannot
  inflate certainty; it measures it, and the agreement rate is the family's test-retest reliability for the scorecard.
- **Measure stability at the belief layer.** Claim-level disagreement between runs is expected. The target is that two
  runs of the same model on the same evidence converge to the same things, places and identities, and converge more
  as evidence accumulates. That is H15, and it should be a column in every live result.

**Writes never require reading.** mem0 moved in April 2026 from asking its model to diff each new fact against memory
(add, update, delete) to adding only, with duplicates and conflicts resolved at read time, because "the model spends
its capacity on understanding the input rather than diffing against existing state" (§12). loci has been add-only from
the start, and the packet must not undo that. A bare sighting with a new label is always a valid write; `is` is an
offer the agent may take, not a check it must pass; identity stays a derived cascade that can be re-run (the store's
own rules, then attributed `same_as` from agents and curators), as in Graphiti. What the packet adds is the one
judgment only the agent can make, and only while it sees the image. Consolidation belongs to curators working later
from evidence (H11).

A fixed verbal scale for stated doubt (five words, "almost certain, likely, even odds, unlikely, almost impossible",
mapped to fixed p, alongside free numbers) is the other lever: it removes the least informative variance (0.8 vs 0.85)
without claiming the words are calibrated (H14). Calibration then comes from outcomes per producer family, as STORE §4
intends, not from the agent's digits.

---

## 8. Hypotheses

Each is stated so it can fail. "Free" tests use scripted agents and check the mechanism; "live" tests use real
agents on fixed evidence and check behavior. Thresholds are proposals to be fixed before any run. Tier 1: build and
test first, together; tier 2: next, each on its own; tier 3: only if the earlier results leave room for it.

| # | Hypothesis (short) | Tier | Tests (§9) |
| --- | --- | --- | --- |
| H1 | Situated observations raise re-identification and reads without raising false joins; memory first vs perception first decides the anchoring cost | 1 | E0c, E2, E5 |
| H2 | Write feedback in the next packet lowers fragmentation and raises corrections | 1 | E0c, E2, E5 |
| H3 | One loop call per observation (judgments, acknowledgement, next observation) halves calls and input tokens at equal quality | 1 | E2 |
| H4 | At the floor, referring to what memory holds (things, earlier views, words, ruler cells) beats re-describing; tool marks add to it higher up | 1 | E0b, E3 |
| H5 | Visible vocabulary plus loud misses fix paraphrase retrieval without a synonym table | 1 | E0e, E2, E4 |
| H6 | Kinds the agent owns (membership, flight) and neutral scoring of unknown words fix synonym errors | 1 | E0d, E4, E6 |
| H7 | Egocentric answers reduce arithmetic errors and improve action choice | 2 | E6; its own test (H7) |
| H8 | Compact rows match JSON accuracy at a fraction of the tokens | 2 | its own test (H8) |
| H9 | Comparative doubt statements improve weak models' decisions | 3 | its own test (H9) |
| H10 | Event wakes beat per-frame processing on mission outcome per token | 2 | E5, E6 |
| H11 | A curator subagent over review pages beats per-frame identity work | 2 | E7 |
| H12 | Python in the sandbox beats MCP-only for multi-step reads | 2 | E8 |
| H13 | A surface fitted to the host's limits, with help one call away, beats today's front-loaded one; in Claude Code it exposes ops the model cannot see now | 1 | E0a, E1 |
| H14 | A verbal doubt scale is more stable and no worse calibrated than free p | 3 | E3, later |
| H15 | Belief-level agreement between repeat runs exceeds claim-level and rises with evidence | 1 | E0f; every live cell |
| H16 | Resampling doubtful identity judgments reduces confident false joins | 3 | E5 |
| H17 | "Where to look" answers shorten time to localize a target | 3 | E6 |

### H1. Situated observations, in the right order

- **Claim.** When each observation carries a bounded slice of memory (§5.2), agents (a) attach re-sightings to
  existing things more often, (b) use memory (reads per observation rise from ~0.1), and (c) need fewer calls, while
  confident false joins stay within a fixed margin. Which order is better, memory first or perception first (§5.1), is
  part of the hypothesis: memory first is predicted to cut fragmentation more, perception first to anchor less.
- **Why.** One view and one query in 20 photos; 47 derived things against 20 relevant objects; Opus's FIDELITY-SPEC
  §I2 proposed a nearby-things list in each observation and Codex's delivered contracts did not include it. Outside
  (§12, reported): GraphPad's per-frame "what is visible" log was worth +9.6 points on OpenEQA against +1.7 for a
  static scene graph; 3D-Mem filters memory snapshots by category and puts them in front of the model; a planner given
  an 18-object graph dropped a step that a 3-object subgraph kept (JITOMA). The pattern: a small relevant slice,
  shown.
- **Build.** `situation.py`: from beliefs at a cursor, the referents of §5.1 for the photo (things projected into it
  when poses exist; otherwise things of the previous frames and those co-visible with them), earlier views sharing
  things with it, open questions touching them, words in use, the producer's last-run receipt.
  `view(kind="observation", photo=, since=, budget_tokens=)` returns text, data and images, pure in (record, cursor).
  Perception first uses the same function on the receipt of the agent's batch instead of before it. The loop attaches
  either.
- **Free test.** A scripted agent that answers `is` for offered candidates with accuracy q, against one that labels
  afresh: things per truth object falls. With a planted lookalike swap, the scripted anchored agent's false joins show
  up as open questions, not silent joins. The slice is identical when rebuilt at the same cursor.
- **Live test.** E2 and E5 (§9): today's bare observation, memory first, perception first; then the lookalike journey
  with swaps. **Metrics**: things per matched truth object, re-identification rate at write time, confident false
  joins (p ≥ 0.8 across truth objects), canary acceptance, reads and calls per observation. **Accept** an order if
  fragmentation falls by at least 30% against today and false joins rise by at most one per trial on the swap subset.
- **Risk.** Anchoring (the counter-hypothesis, and why perception first exists). Packet size creep: cap it by budget
  (at most eight things; the rest counted, not listed) and measure. Latency: a slice needs beliefs; the adapter builds
  it off the loop's thread from the last resolve, the slice names its cursor and age, and ingestion never waits for
  it. Context: every packet stays in the session's context and is re-read on every later call; today's agent read
  almost nothing, so packets add tokens before they save any. H3 must pay for them; measure the net per observation.

### H2. Feedback in the next packet

- **Claim.** Reporting what the last batch became (new or joined thing, placed or why not, possible duplicate, kind
  implied) raises corrective claims (relabels, `same_as`, ranges) and lowers fragmentation.
- **Why.** Receipts exist since Codex's work but are a separate read; nothing leads an agent to call it.
- **Build.** The slice carries `receipt(previous run)`, compacted, so it arrives with the next observation whatever
  the loop. Possible duplicates: same category or shared words or a close crop, spatially compatible, never seen in
  one photo together.
- **Test.** Live A/B inside H1's cells (packet with and without the feedback lines). **Metric**: corrections per
  observation, duplicates resolved within 3 observations of creation.

### H3. One round trip per observation (a loop-side hypothesis)

- **Claim.** A loop whose one call submits this observation's judgments, acknowledges it and returns the next
  observation halves tool calls per observation (2.45 → ~1.2) and roughly halves input tokens, since each call
  re-reads the growing context, at equal map quality.
- **Why.** The Sol session averaged ~46k input tokens per call; turns, not payloads, drive cost. AXI's browser
  benchmark points the same way (4.5 turns against MCP's 6.2 at equal success), though it is one author's, on one
  model (§12).
- **Build.** In the loop package, not in loci. nervelet: let `answer` carry the memory write (an action such as
  `remember(claims, cursor)` that the adapter forwards to loci's `claim_batch`) and return the next observation, as
  `wait` does. The mapping feed: `next_photo(completed_photo=, claims=)`. loci's part is `claim_batch(drafts,
  cursor=)` and a failed batch that commits nothing and names the field; idempotency via `request_id`.
- **Test.** E2 (§9): same evidence and model, two calls vs one. **Metrics**: calls, input tokens (cached apart),
  seconds per observation; fragmentation and coverage unchanged within noise.

### H4. Refer to what memory holds, first at the floor

- **Claim.** At the floor, with no detector, no pose and no metadata: (a) a menu built from memory alone (things of
  the previous frames and those co-visible with them, each shown in the frame where the agent outlined it; earlier
  views; words in use) lowers fragmentation and raises correct re-identification without raising confident false
  joins; (b) ruler-cell references give regions that repeat across runs more often than typed pixel boxes, and whose
  stated precision holds (the true box centre within the stated doubt), for the weaker model; (c) the agent's "same
  view as" picks are right often enough that the islands they join help more than their errors hurt; (d) at higher
  rungs, detector proposals and projected regions add to the memory menu rather than replace it.
- **Why.** Pixel boxes from a weak model claim a precision they lack: loci assumes 1.5 px for any pointed pixel,
  including in triangulation, and the e2e suite found intervals from one pointed pixel too tight. Selection beats
  generation in every nearby result (§12, reported): Set-of-Mark marks, shared IDs across images (Coarse
  Correspondences, +20.5% ScanQA), enums of valid IDs (GraphEQA), numbered points (Explore-until-Confident), and
  selecting among candidates over comparing pairs in LLM entity matching. All of those draw their candidates from
  perception; at the floor the only candidate set is the memory, so that is what this tests first.
- **Build.** `referents.py`: the menu for `(photo, cursor)` with a recorded order seed; the ruler and outlined earlier
  frames as renderings in the photo view (clean frame first); cell ranges resolved to boxes with half a cell of
  pointing doubt; `sigma_px` on sightings in place of the fixed 1.5 px when stated; `same_view` resolved to a
  zero-shift `loci.motion`; view states folded into the photo's `loci.searched`; `is` resolved to anchor sightings.
  Raw drafts stay valid.
- **Free test.** Every referent resolves back to what it names; a cell range round-trips to its box and doubt; the
  menu is identical at a cursor and its order follows the seed; a scripted agent with a 10% false "same view" rate
  joins islands and the frames resolver sets the planted false matches aside or keeps them visible as disagreeing.
- **Live test.** E3 (§9): floor rung only, typed boxes vs ruler cells, memory menu vs none, cheap and decent model,
  two repeats. **Metrics**: fragmentation, confident false joins, canary acceptance, pick rate by list position,
  region repeatability across repeats (IoU), stated-precision coverage, "same view" precision and recall against true
  poses.
- **Risk.** Anchoring and over-acceptance (canary); position bias (seeded rotation); a weak model's own earlier box
  cropping the wrong thing (show the whole earlier frame with the region outlined, not a tight crop); scaffolds hiding
  pixels (clean frame first, rulers in the margin).

### H5. Vocabulary without a synonym table

- **Claim.** Categories in use in every packet, plus loud misses (vocabulary and ranked candidates on an empty
  `find`), bring paraphrase retrieval ("couch", "settee", "quadcopter", "UAV", "television") to ≥ 95% for the decent
  model and cut synonym fragmentation, with no loss of accuracy on genuinely new categories.
- **Why.** §2's probes and Codex's own "no synonym table" rule. Outside (§12, reported): Graphiti resolves entities by
  retrieving candidates (cosine ≥ 0.6, up to 15) and letting the LLM pick one or none; a VLM rerank over retrieved
  candidates added +35% Acc@1 (FARM); open-vocabulary 3D retrieval alone scores 1–11% mAP (OpenLex3D), so embeddings
  should propose, not decide; adding descriptions and keyphrases to memory keys at write time raised recall 9.4%
  (LongMemEval), which is what notes on sightings already are.
- **Build.** `find` on a miss: `{"none": "no thing matches 'couch'", "categories": {...}, "closest": [...]}`; a unique
  label accepted as a subject; ranking by words and notes, and by an embedding producer's vectors when one exists.
- **Free test.** Seed "sofa"; `find("couch")` carries the category list; `at("sofa")` answers when unique and lists
  when not.
- **Live test.** Fresh-session retrieval with three paraphrases per object; a novel-category subset (an ottoman in a
  room of chairs) to catch collapse into existing categories. **Metrics**: retrieval success within two calls;
  label-split fragmentation; novel-category accuracy.

### H6. Kinds the agent owns; unknown is not different

- **Claim.** Three changes together remove the synonym failures of §2 without a synonym table: (a) say at write time
  which kind a label maps to and what that implies, or that it has none; (b) let the agent declare kind membership
  (`kind`) and flight (`flies`) in `loci.kind`; (c) score a pair of words with no known kinds as neutral rather than as
  different. Synonym fragmentation falls, the drone is tracked as a flyer under any name, and confident false joins
  between genuinely different unlisted things (a lamp and a vase side by side) do not rise beyond a fixed margin.
- **Why.** Checked: couch/sofa, sedan/car, man/person and quadcopter/drone all score 0.1 today, like car/truck;
  declarations cannot merge them or make a kind fly. In tracking, space-time gates and appearance decide identity
  (DeepSORT's motion gate, multiple-hypothesis tracking; §12); a lexical difference between two words the store does
  not know should not do that job.
- **Build.** `kinds.py`: `kind` and `flies` in a declaration; buckets through declared membership; a neutral factor for
  unknown pairs (or an optional text-embedding producer's similarity, when one is installed and trusted); the line in
  receipts and packets. The shipped table stays, as a stated default.
- **Free test.** Couch/sofa sightings at one place join with neutral scoring or a membership declaration; a declared
  flying "quadcopter" gets per-m³ densities; the rooms and lookalike scenes' identity metrics with neutral scoring,
  to price (c) in false joins before any live run.
- **Live test.** The drone journey with the target's label left to the agent; the room journey's synonym subset.
  **Metrics**: unlisted labels on movers, declarations made, synonym fragmentation, confident false joins.

### H7. Egocentric answers

- **Claim.** Answers that lead with range, bearing and height from the robot now (with doubt and age) cut arithmetic
  errors and produce better next moves than first-photo camera axes (right, down, forward).
- **Why.** Both patrol misses were hand conversions; `camera_path`'s finished `from_start_m` fixed them. A botyard
  seat read a position in the first camera's raw axes as forward, left, up and flew 35 m short (FINDINGS, "What
  worked"). Models reproduce a target view only 7.8–12% of the time (TVRBench, reported): turning a spatial difference
  into a body movement is arithmetic the store should do.
- **Build.** An `ego` block in `at`, `entities` rows and packets when the robot and the thing share an island.
- **Test.** Live: questions that need a direction or a move ("turn how far to face the sofa?"), and follow-mission
  steering quality.

### H8. Compact rows

- **Claim.** Default list rows of five or six fields (handle, kind with p, state, place ± r95 or ego, last seen,
  photos) with totals and scope stated ("12 of 47 things") answer the same questions as today's JSON at a fraction of
  the tokens; `detail="full"` keeps everything.
- **Why.** §2's ~190 tokens per thing with triplicated positions. What holds up outside is fewer default fields,
  totals and definitive empties: AXI's GitHub success gap came almost entirely from agents reporting a 30-item page as
  the total. Format itself is not settled: TOON's savings are self-reported and independent studies found it no
  better, or worse, than JSON or Markdown key-value (§12). OpenEQA's scene-graph text barely beat blind (36.5 vs 33.5;
  frames 55.3), so rows are an index and the crops and photos stay one call away (retrieve and verify, CapMem); the
  `world` image should be tested per model, since maps a model draws itself have helped more than maps it is handed.
- **Build.** A row renderer in `answers.py`. If `structuredContent` is ever added, it must be the compact form: both
  hosts then show the model only that JSON. Oversized answers: Claude Code saves them to a file the agent can read, so
  `_fit`'s 40k-character cut throws away what the host would keep; return a summary and a pointer instead.
- **Test.** Free: tokens per answer. Live: list questions ("how many chairs, which is nearest the door") at 5, 50 and
  500 things, JSON vs rows vs Markdown key-value, within one harness and model.

### H9. Comparative doubt

- **Claim.** A sentence that relates a radius to the decision's scale ("r95 2.9 m exceeds the 1.2 m between chair-2
  and chair-5: this cannot tell them apart") improves weak models' choices and abstentions, without hard-coding what
  precision is enough (the mission still decides).
- **Also.** Set-valued answers ("one of {chair-2, chair-5}") give an agent a stopping rule, as conformal sets do in
  KnowNo and Explore-until-Confident (§12); test them as the alternative phrasing.
- **Test.** Live: "which chair is nearest the door?" style questions with overlapping regions; score correct
  abstentions and correct picks.

### H10. Woken, not fed

- **Claim.** With ingestion independent of the agent (Codex's adapter), waking the agent on salient events (new
  mission-relevant candidate, target lost or low-confidence handoff, contradiction, a pinned answer leaving its
  interval, a time budget) beats per-frame processing on mission outcome per token, at the same retained evidence.
- **Why.** Per-frame work cost ~17 s and ~112k input tokens per photo in the one full session; a robot sees 10–30
  frames a second. STORE §9's plan to push through MCP resource subscriptions cannot work as written: the MCP
  2026-07-28 revision makes `resources/updated` a hint that "does not wake a model or start an agent turn", Claude
  Code closed resource subscriptions as not planned, and Codex only logs them (reported, §12).
- **Build.** loci: a salience-ranked `diff(since=cursor)` (new mission-relevant thing, target lost or handed off with
  low confidence, contradiction, pinned answer out of its interval) and a `loci changes --since` CLI form, both pure
  in (record, cursor). The loop decides whom to wake and how: nervelet, as an `event` stream with interrupt delivery
  that its triggers wake on; the mapping feed, in `next`; Claude Code without a loop package, a SessionStart or
  UserPromptSubmit hook (up to 10k characters), a channel server, or the Monitor tool on a `loci watch` stream.
  Codex's hooks are experimental. Every answer carries a record cursor so a pull can ask what changed since.
- **Test.** Free: event generation on botyard replays is complete (no lost target goes unannounced). Live: the drone
  journey at wake policies {every frame, every 10 s, events only, events + 30 s heartbeat}. **Metrics**: time within
  10 ± 3 m, time to reacquire, tokens per minute.

### H11. A curator subagent

- **Claim.** Consolidation by a subagent over review pages every K observations and on agenda pressure lowers
  fragmentation and false joins at lower main-context cost than asking the main agent to judge identity per frame.
- **Why.** Letta's sleep-time agents reorganise memory in the background and report about five times less compute at
  answer time for the same accuracy; LangMem notes that writing memory during the conversation adds latency and a
  competing goal; an independent study of twelve memory systems found local maintenance cheaper than global
  reorganisation (§12).
- **Build.** Nothing in loci (review and agenda exist); a skill and a harness pattern.
- **Test.** Live, the floor room at 60 photos: main-only, main + curator every 20, curator only at the end.

### H12. Code mode

- **Claim.** A Python handle in the agent's sandbox (the `loci` library, discoverable through compact generated stubs)
  beats MCP-only for multi-step reads (composing queries, filtering large results, exact arithmetic) and bulk work
  (hundreds of photos, trajectory scans), is no worse for writes through `claim_batch`, and loses where the model must
  see images or intermediate results, which stay with MCP (the one thing MCP gives loci that a CLI does not: images
  inline).
- **Why.** For code: SpatialClaw (checked in RESEARCH.md §5) scored multi-turn code 59.9% against JSON tools 56.7% and
  no tools 53.4% over 20 spatial benchmarks; CodeAct measured up to +20 points and 30% fewer actions across 17 models;
  Cypher over a scene graph beat a JSON dump 77% to 33%; the files+Python baseline was strong in loci's own suite.
  Against or unclear: AXI's code-mode arm (a thin hand-written wrapper, not Cloudflare's design) was cheaper than MCP
  on GitHub but no more successful (84% vs 87%) and the costliest on the browser; on small models, domain tools beat
  raw SQL 0.939 to 0.666, so the verbs (`measure`, `at`, `changes`), which carry the intervals, should stay rather
  than exposing the ledger (§12). Harness choice moved cost 20× in one study, so compare within one harness.
- **Build.** `loci describe --python`: stubs generated from the same source as the MCP schemas; the CLI kept at parity
  (structured output, exit codes, no prompts) for harnesses without MCP.
- **Test.** Live journeys "remember a room" and "improve old understanding", MCP vs Python vs both, one harness.

### H13. Progressive disclosure, inside the host's limits

- **Claim.** Server instructions of at most 2,048 characters that lead with the working loop, a `query` description
  that names every op with a five-to-eight-word purpose and points to per-op help, typed schemas with one or two
  examples for the six most used ops, topic help (`view(kind="guide", topic=…)`), a skill with rung examples, and a
  session hook that injects the brief, reduce validation errors and time to the first useful write, and let a Claude
  Code agent use ops it cannot see today, most for the weaker model.
- **Why.** Checked: Claude Code shows 2,048 characters of each; loci's loop, the rough-position example,
  brief/review/agenda and 19 of 26 op signatures are beyond it. Tool search is on by default, so only tool names and
  instructions load at start; Anthropic advises against it below ten tools (`alwaysLoad: true`). Examples in tool
  definitions raised accuracy on complex parameters from 72% to 90% in Anthropic's measurements; consolidating ops
  behind one `action` parameter is explicitly endorsed, so `query(op)` can stay (§12).
- **Build.** Text first (no code risk): rewrite `INSTRUCTIONS` and the `query` description to the cap and add a test
  that fails when either exceeds it; then `oneOf` schemas per op (whether hosts show them to the model is untested);
  `help` per op; the skill and hook recipe, installed by the user, never by loci.
- **Free test.** A unit test that fails when the instructions or any tool description exceed 2,048 characters or
  leave an op unnamed.
- **Test.** Live, Claude Code, today's surface vs the fitted one, on tasks that need a late op (`near`, `changes`,
  `camera_path`) and on H1's first five observations. **Metrics**: ops used, validation errors per call, calls before
  the first accepted batch.

### H14. A verbal doubt scale

- **Claim.** Letting agents state doubt as one of five fixed words (mapped to fixed p) alongside free numbers makes
  repeated judgments more stable, and no worse calibrated per family, than free p.
- **Why.** LLM judges disagree with themselves across identical runs (Krippendorff's α 0.27–0.79), and temperature 0
  does not cure it (Rating Roulette, reported). The least informative variance (0.8 vs 0.85) is what a fixed scale
  removes.
- **Test.** Live repeat runs: test-retest agreement of stated doubt on the same sightings; calibration by outcome on the
  annotated subset.

### H15. Belief stability

- **Claim.** Two runs of the same model on the same evidence agree more at the belief layer (things, places,
  identities) than at the claim layer, agreement rises with evidence count, and the redesigned interface (H1–H5)
  raises it.
- **Why.** The same self-disagreement (H14) at the level of labels, boxes and identity judgments. No public benchmark
  found by the research measures whether answers improve and stay calibrated as evidence accumulates (§12); loci's
  fidelity curves plus this metric would.
- **Metric.** B-cubed F1 between the two runs' groupings of (photo, truth object) items into things; median distance
  between their positions for each truth object relative to the combined r95; label agreement per truth object.
- **Test.** Free: scripted agents with independent noise; live: every cell run twice.

### H16. Resampling doubtful identity

- **Claim.** Asking a second, independent judgment (a subagent, or the agent later) for identity decisions near p 0.5
  and for target handoffs reduces confident false joins at a modest cost, because disagreement becomes an open
  question rather than a join.
- **Why.** Identity is where memories fail: the saved lookalike replay joined distinct actors at p ≈ 0.99999
  (LOOKALIKE-WALKTHROUGH); long-term identity questions fall to about 60% in ICM-Bench; judges disagree with
  themselves (H14); and enforcing transitivity over pairwise LLM matches added +24.4 F1 (TransClean). Joins built from
  explicit `same_as` claims should also be checked for broken triangles, which go on the agenda.
- **Test.** Botyard lookalikes, with and without resampling; count confident false joins and fragmentation.

### H17. Where to look

- **Claim.** Answering "what view would settle this?" in the robot's frame (the baseline a bearing-only target needs,
  the side of a thing no photo saw) shortens time and moves to localize a target, at the ceiling where the agent can
  command motion.
- **Why.** Information-gain search that keeps where-doubt and which-doubt apart reached confident decisions in
  75–92.5% of trials against 20% for random search; models cannot turn a spatial difference into a move on their own
  (TVRBench); Explore-until-Confident stops when its answer set shrinks to one (§12, reported).
- **Build.** Generalize `what_would_change` to a look suggestion: the evidence that most shrinks a named doubt,
  expressed as a viewpoint, never as a command (the controller owns motion). At the floor the most useful suggestion
  is often a calibration: "a move of known length (the robot's own 10 m forward) would give this island a scale".
- **Test.** Free: suggestions reduce r95 fastest on synthetic bearing-only targets. Live: the drone journey with and
  without suggestions.

---

## 9. End-to-end tests (designed, not built)

Written for the agent that implements this. Each test names the hypotheses it tests, its data, arms, protocol,
metrics and acceptance. Free tests run first and gate paid ones: a scenario the free twin or oracle cannot answer is a
loci finding, fixed before any paid run (AGENTS.md). Paid runs need Dan's explicit go-ahead.

### 9.1 Rules for every live test

- Arms differ only in the interface: same evidence, model, harness, prompt text apart from the interface's own
  instructions, and budget. Compare within one harness and one model; never across harnesses.
- Every live cell runs twice. Both runs are reported, and H15's belief agreement between them is a column.
- Keep the transcript, the loop's events, the store, snapshots at fixed checkpoints (after observations 5, 10, 15 and
  20 in the room tests), token usage with cached input apart, and wall time. Failed and incomplete trials stay in the
  results as such.
- Thresholds live in the run's config, written before it runs and never changed after. Tolerances are not loosened to
  turn a failure into a pass.
- Read a sample of each transcript (at least three observations per trial) and record what the agent did, not only
  the scores.
- The competent baseline (Codex's): the same photos and questions as files, with notes and Python allowed, no loci.
  Where cheap, a shortcut control too (retrieval by image embedding alone, answering from the retrieved frame), since a
  bag-of-words SigLIP baseline scored 95% on VSI-SUPER's recall task (§12); a test the shortcut passes does not test
  memory.

### 9.2 Metrics

All computed after the run from the saved store, transcript and held-out truth, in a new
`src/loci/eval/interface_metrics.py` beside the existing object matcher (`mapping_grade.py`, `object_grading.py`).

| Metric | Definition |
| --- | --- |
| Fragmentation | derived things matched to a truth object, per matched truth object (1 is ideal); unmatched things reported apart, since they include unannotated floors and walls |
| Re-identification at write | of sightings of a truth object that already had a thing, the share the agent attached to that thing in the same batch (`is`, `same_as`) rather than leaving as new |
| Confident false join | a thing holding sightings of two truth objects through a join at p ≥ 0.8; count per trial |
| Canary acceptance | share of evaluation-only canary candidates (known wrong, one in four packets) the agent accepted with `is` |
| Position bias | among accepted candidates, the pick rate by list position against uniform, using the recorded order seed |
| Region repeatability | for a truth object in a photo, IoU between the two repeats' regions |
| Stated-precision coverage | share of regions whose truth-box centre lies within the region widened by twice its stated pointing doubt |
| View-match precision, recall | `same_view` picks against true poses: same view means under 0.5 m apart and under 15° of rotation (config) |
| Belief agreement (H15) | B-cubed F1 between the two repeats' groupings of (photo, truth object) items into things; label agreement per truth object; claim-level agreement for contrast |
| Interface | tool calls, reads (`view`, `query`) and writes per observation; validation errors per call; input (cached, uncached) and output tokens and seconds per observation; slice size in tokens |
| Question accuracy | answers of a fresh session to fixed questions, graded against truth; an honest "unknown" counts as correct where the evidence cannot support an answer (decided per question in advance) |
| Mission (botyard) | follow compliance: share of mission time with robot-to-target distance, by simulator truth, within 10 ± 3 m; time to find; false identifications; false target switches; time to reacquire; time without a usable target; tokens and wakes per minute |

### 9.3 The tests

**E0. Free twins (model-free; gates everything).** Unit and scripted tests in `tests/` and `e2e/`, with a scripted
referent agent added to the fidelity fixture (`src/loci/eval/fidelity.py`, `fidelity_scene.py`).
- E0a (H13): server instructions and every tool description are at most 2,048 characters, and every `query` op is
  named in the `query` description; `query(op="help", args=[op])` returns that op's signature and one example.
- E0b (H4): every referent in a slice resolves to what it names; a cell range round-trips to its box and doubt; the
  menu is identical when rebuilt at the same cursor and its order follows the recorded seed; `same_view` becomes a
  zero-shift move; view states fold into one `loci.searched` per photo per family.
- E0c (H1, H2): a scripted agent that answers `is` with accuracy q in {1.0, 0.9, 0.7}, memory first and perception
  first, against one that labels afresh; fragmentation falls; with a planted lookalike swap, wrong `is` answers show
  as open identity questions, not silent joins; the receipt in the next slice names each new thing and its placement.
- E0d (H6): couch/sofa and quadcopter/drone join with a kind-membership declaration and with neutral scoring; a
  declared flying quadcopter gets per-m³ densities; the rendered lookalike and rooms scenes (`e2e/`) rerun with
  neutral scoring, to price its false joins before any live run.
- E0e (H5): `find` on a miss returns the words in use and ranked closest things; a unique label is accepted as a
  subject and an ambiguous one lists its choices.
- E0f (H15): the belief-agreement metric on known partitions; two scripted agents with independent noise agree more at
  the belief layer than at the claim layer, and more after 20 observations than after 5.
- **Pass**: all. A failure is a loci finding.

**E1. What the host shows (H13).** Claude Code, cheap and decent model, three repeats; small and cheap.
- Data: an existing rendered patrol store from `e2e/` (camera path, revisits, changes).
- Tasks: eight questions, each needing one of `near`, `changes`, `camera_path`, `find`, `entities`, `at`, `agenda`
  and `view(kind="brief")`.
- Arms: today's surface; the fitted surface (§10 step 1).
- Metrics: task success, ops used, validation errors per call, calls to first success.
- **Accept** the fitted surface if its success is at least today's, its validation errors are lower, and each needed
  op is used in at least two of three repeats.

**E2. Floor room memory (H1, H2, H3, H5, H15).** The core A/B.
- Data: ARKitScenes capture `42446103`, the prepared 20-photo prefix, rung `raw` (pixels only: no times, poses,
  intrinsics or tools). Truth: the held-out annotation boxes and poses.
- Arms: **A** today (`next_photo`, then separate claim calls); **B** memory first, ruler cells, one call per
  observation; **C** perception first, ruler cells, one call per observation.
- Protocol: one session to photo 10; a reset (a new session that starts from the brief); a second session to photo 20;
  then a fresh session answers twelve fixed questions: four retrievals under paraphrase ("where is the couch?"), four
  topological floor questions ("what is to the left of the TV?", "which frames show the sofa?", "is the chair still
  where it was?", with "unknown" correct where it is), and four counts.
- Models: the cheap and decent model of one harness (Claude Code if E1 passes, else Codex), two repeats: twelve trials.
- Metrics: all memory, interface and question metrics; duplicates created within five observations after the reset;
  belief agreement.
- **Accept** an arm if fragmentation is at most 0.7 of A's, confident false joins at most A's plus one per trial, calls
  per observation at most 0.6 of A's, and question accuracy at least A's. Between B and C, prefer fewer false joins,
  then lower fragmentation.

**E3. Floor references (H4; H14 later).** Same data and rung, the order E2 chose, one call per observation.
- Arms: E2's winner (memory menu, ruler cells); **D** memory menu, typed pixel boxes; **E** ruler cells, no memory
  menu. Canary candidates in one packet in four; the order seed recorded.
- Metrics: region repeatability, stated-precision coverage, view-match precision and recall, canary acceptance,
  position bias, fragmentation, confident false joins.
- **Accept** cells if, for the cheap model, they beat typed boxes on repeatability and coverage without worse
  fragmentation; the menu if it beats no menu on fragmentation with false joins at most one per trial higher. Canary
  acceptance above 10% means adding friction (a required `p`, "none of these" listed first) and rerunning.

**E4. Vocabulary under paraphrase (H5, H6).** Text-only questions; cheap.
- Data: the stores E2 saved, plus a seeded store with a sofa/couch split and a quadcopter track.
- Protocol: fresh sessions ask for ten objects under three paraphrases each (sofa, couch, settee; TV, television,
  monitor; plant, houseplant, fern; drone, quadcopter, UAV), plus two objects of a category the store never used.
- Arms: today's `find`; loud misses and kind lines. The files-and-Python baseline and the shortcut control run the
  same questions.
- **Accept** if retrieval within two calls is at least 95% for the decent model, with no loss on the novel
  categories.

**E5. Lose and reacquire among lookalikes (H1 anchoring, H2, H10, H16).** botyard through nervelet.
- Data: the `lookalike-follow` case (occlusion, two similar movers) with a planted swap during an occlusion, seeds 1
  and 2; simulated noisy detections and poses (a ceiling-like rung) and a camera-only variant. A reset during a gap.
- Oracle first: a scripted mind with perfect identity sets the loop's and controller's ceiling.
- Arms: today; E2's winner; E2's winner with a second, independent judgment on near-even identity and handoffs (H16).
- Metrics: false target switches, confident false joins, fragmentation, time to reacquire, time without a usable
  target, tokens per minute.
- **Accept** if false switches are at most today's and at most one per trial, and reacquisition is no more than 20%
  slower than today's.

**E6. The red drone, floor to ceiling (H6, H7, H10, H17; the fidelity curve).** A new botyard scenario; the TOML in
`e2e/bench/scenarios/botyard-red-drone.toml` is a placeholder today.
- Scene: a city block whose buildings occlude; a red drone flying a scripted path with stops and a turn around a
  corner; distractors (a blue drone, birds, a red kite, a parked red car); the robot a ground rover with a forward
  camera that the agent can command to move and turn.
- Mission: "Scout this block and find the red drone, then follow it at about 10 m."
- Rungs: **R0** camera frames only, no times, poses or tools (the agent may command moves; it gets no odometry back);
  **R1** plus capture times and executed commands; **R2** plus intrinsics and GPS or VIO poses; **R3** plus stereo depth,
  a detector, a tracker producer and a follow controller the agent can hand a target to.
- Phases, scored apart: find, follow, reacquire after the corner.
- Arms: at R3, wake policies (every observation at the loop's maximum rate, every 10 s, events only, events with a 30 s
  heartbeat); at R2, look suggestions on and off.
- Oracles: a scripted mind with perfect identity; a floor oracle that makes no metric claims.
- Models: cheap and decent, two repeats.
- **Accept** (fixed before running): at R0, no confident metric claim that misses truth (coverage of stated intervals
  at least 0.9, or unknown); at R3, follow compliance at least 80% of the oracle's; events-only waking at least as
  compliant as waking every observation, at no more than a quarter of its tokens. Across rungs, median compliance and
  error are reported as a curve, not gated per checkpoint (Codex's point: better inputs do not improve every metric).

**E7. Improve old understanding (H11).** No new evidence.
- Data: the cheap model's E2 stores.
- Protocol: the decent model, as a curator subagent over review pages, consolidates each store once.
- Metrics: fragmentation, label accuracy and confident false joins before and after; historical answers and original
  claims unchanged.
- **Accept** if fragmentation falls, false joins do not rise and the record is intact.

**E8 (optional). Code mode (H12).** E4 and E7 with a Python handle, MCP only, and both, in one harness.

### 9.4 Order and cost

1. §10 steps 1–6 with their unit tests; E0 passes.
2. E1 (small; Claude Code).
3. E2 (twelve trials); it chooses the order. Then E3 and E4, in parallel; E4 reuses E2's stores.
4. Build E6's scenario and run its oracles; then E5 and E6.
5. E7 and E8 if the earlier results leave room.

Today's decent model used 2.25M input tokens per 20-photo trial (97% cached), so E2's twelve trials are on the order
of 15–30M input tokens, mostly cached; H3 predicts about half that for the one-call arms. E4 is text-only and far
cheaper. Twelve trials can only show large effects, which are what H1–H5 predict (reads per observation from ~0.1 to
above 1, fragmentation down a third, calls halved). Anything smaller needs more: Anthropic's eval posts treat
differences under 3 points as suspect and ask for 20–50 tasks and pass^k (success on all k tries) (§12). Results go
to `e2e/bench/INTERFACE-RESULTS.md` and FINDINGS.md's log; new tests to TESTING.md; decisions to STORE §12.

---

## 10. Build order

All model-free; all views, translation and loop-side changes over the unchanged record. Each step lands with its unit
tests and its part of E0 before anything live. Module names are proposals; keep one concept per module and every
module well under 500 lines (`tests/test_architecture.py`).

| Step | What | Where | Done when |
| --- | --- | --- | --- |
| 1 | **Fit the surface to the hosts** (H13, first half): instructions of at most 2,048 characters with the loop first; a `query` description that names every op in five to eight words each; `query(op="help", args=[op])` | `mcp_server.py`, `queries.py` | E0a passes; `docs/reference.md` regenerated |
| 2 | **Loud misses and kinds the agent owns** (H5, H6): `find` misses return words in use and ranked closest things; a unique label as a subject; the kind a label implies in receipts; `kind` and `flies` in `loci.kind`; neutral scoring of unknown word pairs behind a flag | `entities.py` or `find` owner, `kinds.py`, `vocabulary.py`, `receipts.py` | E0d, E0e pass; the flag's default decided from E0d's price, in STORE §12 |
| 3 | **The observation slice** (H1, H2): memory first and perception first, the compact receipt of the last run, a token budget | `situation.py` (new), `view(kind="observation")` | E0c passes; a slice rebuilt at the same cursor is identical |
| 4 | **Referents** (H4): the menu with a recorded order seed; the ruler and outlined earlier frames; cell ranges; `sigma_px`; `same_view`; view states; `is` to anchor sightings; `claim_batch(drafts, cursor=)` accepting these forms | `referents.py` (new), `render.py`, `place.py`, `vocabulary.py` | E0b passes; raw drafts still accepted unchanged |
| 5 | **Interface metrics** (§9.2): transcript parsing, B-cubed agreement, region repeatability, canary injection (evaluation only) | `src/loci/eval/interface_metrics.py` (new) | metric unit tests on known partitions and saved transcripts; E0f passes |
| 6 | **The loop side** (H3, H10): in the mapping feed, `next_photo(completed_photo=, claims=)` and a slice-order option; for nervelet, a proposal in its own repository (an `answer` that carries a `remember` write and returns the next observation; loci's slice as a `sample` stream; loci's ranked diff as an `event` stream) | `src/loci/eval/mapping_feed.py`, `mapping_server.py`, `mapping_run.py` (arms); nervelet separately | E0 twins pass through the feed; E1 can run |
| 7 | **Rows and ego** (H7, H8): a row renderer; an `ego` block in `at`, `entities` and slices | `answers.py` | token counts in E0; H7 and H8 tests designed from their sections |
| 8 | **Progressive disclosure, second half** (H13): typed per-op schemas with one or two examples for `at`, `find`, `measure`, `entities`, `changes`, `same`; topic help; a loci skill and a session-hook recipe that the user installs | `mcp_server.py`, `docs/` | E1's second arm |
| 9 | **The red drone and look suggestions** (H10, H17): the botyard scenario of E6 with its oracles; `what_would_change` generalised to a viewpoint suggestion; the salience-ranked `diff` | botyard, `src/loci/eval/mission_*`, a new owner for suggestions | E6's oracles pass before any live run |

Vocabulary additions in steps 2 and 4 (`kind`, `flies`, `sigma_px`, reference forms, `cursor`) are decisions for STORE
§12, each with the rule that decides it. Nothing in any step changes the ledger schema or the evidence format.

---

## 11. What not to do

- Do not put an agent in the per-frame ingestion path at the ceiling, and do not grade memory by per-frame agent
  throughput.
- Do not ship synonyms, an ontology or lexical label merging. Make the vocabulary visible and let the LLM match.
- Do not write derived handles into the claims references generate; refer to evidence (an anchor sighting).
  Handles are beliefs and can split or merge.
- Do not let scaffolding into the record. Marks, packets, rows and scales are views, measured per model.
- Do not accept an interface change on mission grades alone, or on one run. Pair it with the interface metrics and a
  repeat.
- Do not count on MCP resource subscriptions to reach an agent; neither host turns them into a model turn. Push
  through the loop, hooks or channels.
- Do not weaken strict validation to be "forgiving"; keep errors explicit and cheap, and make the right input easier
  to produce instead (known things, earlier views, words in use, ruler cells).
- Do not draw on the only copy of an image the agent sees. The clean frame comes first; scaffolds go in the margin or
  on separate images.

---

## 12. Outside work this draws on

How it was checked: AXI's README and skill were read first-hand; Claude Code's 2,048-character cap was checked in the
changelog shipped inside the installed 2.1.283 binary. The research agents read the MCP specification, Codex, Graphiti,
mem0 and LangMem on GitHub, but could not reach arXiv, several vendor blogs or project pages through this environment's
proxy, so those numbers are **as reported** in abstracts, search extracts and READMEs. [M] marks a measured result
as reported, [V] one measured by a vendor or author on its own product, [D] documented behaviour, [O] opinion.
Spot-check a number before it enters STORE.md or RESEARCH.md.

**What the hosts show the model**
- Claude Code (https://code.claude.com/docs/en/mcp, hooks, channels-reference) [D]: a 2,048-character cap on each MCP
  tool description and on server instructions, changeable with `CLAUDE_CODE_MAX_MCP_DESCRIPTION_LENGTH` (checked);
  tool search on by default (`alwaysLoad: true` exempts a server); results warn at 10k tokens, cap at 25k and are saved
  to a file when larger; SessionStart and UserPromptSubmit hooks inject up to 10k characters; channels (research
  preview, stdio) push events into a session; resource subscriptions closed as not planned (issue #7252, reported).
- MCP 2026-07-28 (https://blog.modelcontextprotocol.io/posts/2026-07-28/) [D]: stateless core; `subscriptions/listen`
  replaces `resources/subscribe`; `resources/updated` is a hint that "does not wake a model, or start an agent turn";
  sampling deprecated; `structuredContent` may be any JSON.
- Codex (https://github.com/openai/codex, source at 18344a9) [D]: resource tools exposed to the model; resource and
  list-changed notifications only logged; no 2 KB description cut; hooks experimental. Both hosts show only
  `structuredContent` when a result has it.

**Designing tools for agents**
- AXI (https://github.com/kunchenguid/axi): ten principles for agent-facing CLIs: token-efficient output, minimal list
  schemas, truncation with size hints, pre-computed aggregates, definitive empty states, structured errors and
  idempotent mutations, ambient context through session hooks (a skill second), content first, contextual next steps,
  consistent help. [V, the author's benchmarks, Claude Sonnet 4.6, five repeats] GitHub: gh-axi 100%, $0.050, 3
  turns; GitHub MCP 87%, $0.148, 6; MCP with code mode 84%, $0.101, 7. Browser: every arm 99–100%; AXI $0.074 and 4.5
  turns against MCP's $0.101 and 6.2. Critique (per-task report): the CLI failures came from three tasks, two because
  a 30-item page was reported as the total, so the success gap mostly measures pre-computed totals; one model graded
  its own runs on the author's tasks.
- TOON, the format AXI recommends [M, independent, mixed]: −9 points and broken parallel calls
  (https://arxiv.org/abs/2605.29676); on GPT-4.1-nano TOON 47.5%, JSON 52.3%, Markdown key-value 60.7%
  (https://www.improvingagents.com/blog/is-toon-good-for-table-data); no overall difference over 9,649 runs
  (https://arxiv.org/abs/2602.05447).
- Anthropic, "Writing tools for agents" (https://www.anthropic.com/engineering/writing-tools-for-agents): fewer tools
  that cover workflows; names over opaque IDs; a concise response mode took one example from 206 to 72 tokens; errors
  that say what to fix. Tool-use docs endorse one tool with an `action` parameter. "Advanced tool use"
  (https://www.anthropic.com/engineering/advanced-tool-use) [V]: examples in tool definitions raised accuracy on
  complex parameters from 72% to 90%; tool search is not advised below ten tools. "Effective context engineering":
  minimal, non-overlapping tools, data loaded just in time. "Demystifying evals" and "Infrastructure noise": 20–50
  tasks, outcomes over paths, pass^k, read transcripts; differences under 3 points are suspect.

**Code, CLI and MCP**
- SpatialClaw (checked, RESEARCH.md §5): multi-turn code 59.9%, JSON tools 56.7%, no tools 53.4%. CodeAct
  (https://arxiv.org/abs/2402.01030) [M]: up to +20 points and 30% fewer actions across 17 models. Cloudflare Code Mode
  (https://blog.cloudflare.com/code-mode/) [V]: fewer tokens, schema size rather than accuracy. Anthropic, "Code
  execution with MCP": an illustrative 150k → 2k tokens, not an evaluation.
- Domain tools vs raw SQL on 3–8B models (https://arxiv.org/abs/2608.22063) [M]: 0.939 vs 0.666 (a generic tool pack
  0.605). Harnesses varied cost 20× on the same tasks (https://arxiv.org/abs/2608.08654) [M]; schema size 85–715
  tokens per tool (https://github.com/zhang-liz/mcp-token-benchmark) [M]; retrieving only relevant tools raised
  selection accuracy from 13.6% to 43.1% (RAG-MCP, https://arxiv.org/abs/2505.03275) [M].

**Memory layers for agents**
- mem0 v3 (https://github.com/mem0ai/mem0/blob/main/docs/migration/oss-v2-to-v3.mdx) [D]: from per-fact
  add/update/delete decisions to add-only with read-time resolution, so "the model spends its capacity on
  understanding the input rather than diffing against existing state".
- Graphiti (https://github.com/getzep/graphiti) [D]: raw episodes as ground truth, two time axes, contradictions
  invalidate rather than delete; deduplication as a cascade (candidates, exact and fuzzy names, then an LLM).
- Letta (https://arxiv.org/abs/2504.13171) [V]: sleep-time agents reorganise memory in the background, about 5× less
  compute at answer time; LangMem [O]: writing memory mid-conversation adds latency and a competing goal; twelve
  memory systems compared (https://arxiv.org/abs/2606.24775) [M]: keep raw context at write time, filter later; local
  maintenance is cheaper than global reorganisation.

**Memory for embodied agents**
- GraphPad (https://arxiv.org/abs/2506.01174) [M]: OpenEQA 55.3%; a per-frame "navigation log" +9.6 points, a static
  graph +1.7, memory-editing APIs +3.6.
- 3D-Mem (https://arxiv.org/abs/2411.17735) [M]: snapshot memory filtered by category, A-EQA 52.6 vs 46.9 and 47.2;
  Sequential-EQA (https://arxiv.org/abs/2607.21571) [M]: memory carried across questions +33.3%, occupancy memory 0.
- GraphEQA (https://arxiv.org/abs/2412.14480) [M]: structured outputs whose enums list valid IDs; HM-EQA 63.5% vs
  51.7% in fewer steps; a baseline given the whole graph was overconfident.
- JITOMA (https://arxiv.org/abs/2607.13245) [M]: an 18-object graph made a planner drop a step a 3-object subgraph
  kept; SayPlan's expand/contract cut input tokens 60–82%.
- ReMEmbR (https://arxiv.org/abs/2409.13682, code read) [M]: captions of 3 s clips with pose and time; three retrieval
  tools; position error 5.1 m → 46 m as runs grow from under 2 to over 7 minutes.
- CapMem (https://arxiv.org/abs/2609.17688) [M]: caption memory helps on long videos but drops small objects and
  relations; retrieve-and-verify (captions as an index, then reopening frames) helps most models.
- OpenEQA episodic split [M]: blind 33.5, scene-graph text 36.5, captions 43.6, frames 55.3, people 86.8.
- Khronos (https://arxiv.org/abs/2402.13817) and DAAAM (https://arxiv.org/abs/2512.00565) [M]: evidence of absence by
  free-space ray casting; a 4D graph queried through tools, +53.6% OC-NaVQA, position error still 35–42 m.
- OCC4M (https://arxiv.org/abs/2609.28798) and R4DSG (https://arxiv.org/abs/2608.11017) [M]: objects placed relative to
  anchors; 96.6% vs 54.6% memory success against raw history, +12.5 on "when" questions.
- DynaMem (https://arxiv.org/abs/2411.04999) and KARMA (https://arxiv.org/abs/2409.14908) [M]: memories that update
  on moved objects succeed 1.3–2× more often than static ones.
- MindCube (https://arxiv.org/abs/2506.21458), Thinking in Space (https://arxiv.org/abs/2412.14171) [M]: maps a model
  generates before reasoning help more than maps it is handed; World2Mind (already in RESEARCH.md) [M].
- Tools over a scene graph: 35.3 → 85.2 on VSI-Bench; Cypher queries 77% vs 33% for a JSON dump
  (https://arxiv.org/abs/2510.16643) [M].

**Grounding and identity**
- Set-of-Mark prompting (https://arxiv.org/abs/2310.11441) [M]: numbered marks on segments turn grounding into
  selection. Coarse Correspondences (https://arxiv.org/abs/2408.00754) [M]: shared IDs across images, +20.5% ScanQA,
  +9.7% OpenEQA; GPT4Scene (https://arxiv.org/abs/2501.01428) shares IDs between a top-down render and frames.
- Explore-until-Confident (https://arxiv.org/abs/2403.15941) and KnowNo (https://arxiv.org/abs/2307.01928): numbered
  points to choose from; conformal answer sets as a stopping rule.
- Graphiti (https://github.com/getzep/graphiti, https://arxiv.org/abs/2501.13956, code read): candidates by cosine
  ≥ 0.6, a deterministic name pass, then an LLM picks a duplicate or none; old edges invalidated, never deleted.
- LLM entity matching (https://arxiv.org/abs/2405.16884) [M]: selecting among candidates (F1 70–80%) beats comparing
  pairs (60–80%) and matching (50–70%); TransClean (https://arxiv.org/abs/2506.04006) [M]: transitivity +24.4 F1.
- FARM (https://arxiv.org/abs/2606.15476) [M]: a VLM rerank over retrieved candidates +35% Acc@1; OpenLex3D
  (https://arxiv.org/abs/2503.19764) [M]: open-vocabulary 3D retrieval 1–11% mAP for every method, with synonym,
  depiction and visually-similar tiers; LongMemEval (https://arxiv.org/abs/2410.10813) [M]: expanding memory keys at
  write time +9.4% recall.
- DeepSORT (https://arxiv.org/abs/1703.07402) and multiple-hypothesis tracking: appearance accepted only where motion
  is plausible; decisions deferred until data arrives. ICM-Bench (https://arxiv.org/abs/2609.04438) [M]: 74.0% overall,
  60.3% on long-term identity.

**Nondeterminism, active perception, benchmarks**
- Rating Roulette (https://arxiv.org/abs/2510.27106) [M]: LLM judges disagree with themselves across identical runs,
  α 0.27–0.79; temperature 0 can lower agreement with people.
- Spatial-semantic search (https://arxiv.org/abs/2609.20443) [M]: separate where and which beliefs; information-gain
  planners confident in 75–92.5% of trials vs 20% random. TVRBench (https://arxiv.org/abs/2606.01247) [M]: models
  reproduce a target view 7.8–12% of the time.
- Benchmarks of accumulating memory: OST-Bench (https://arxiv.org/abs/2507.07984), Sequential-EQA, NaVQA; of change:
  STALE (https://arxiv.org/abs/2605.06527), best model 55.2%; of shortcuts: a bag-of-words SigLIP baseline scores 95%
  on VSI-SUPER's recall task (https://arxiv.org/abs/2511.04670). None found measures improvement and calibration as
  evidence accumulates, which is what loci's curves and H15 would add.

---

## 13. For the agent implementing this

Start here, then §10 (what to build, in order) and §9 (how to test it). §0 to §8 say why.

**A decision to get from Dan first: which tree to build on.** The implementation this document measures (receipts,
brief, review, `find(alternatives=)`, calibrations, progress) exists only in `dev/e2e-handoff-2026-09-27/snapshot/` on
`codex/fidelity-foundations`; `master`, and this branch, are the older baseline. The design assumes the snapshot's
receipts and brief. The recommended path is to adopt the snapshot into the main tree first, as its README describes,
and build on that; the alternative is to build on `master` and port those pieces. Do not build on both.

**What a cloud agent can and cannot run.**
- Can: every build step, E0, and E1 (rendered `e2e/` stores; Claude Code is installed in this environment).
- Cannot without Dan: E2–E4 and E7 need the prepared ARKitScenes feed and its held-out truth, from the experiment archive (`e2e/results/continuous-mapping/prepared`, ignored by git). E5 and E6 need botyard and nervelet (separate
  repositories, github.com/DanMcInerney/nervelet is private) installed in one environment.
- Paid runs need Dan's explicit go-ahead each time, after the free twins pass (AGENTS.md).

**Rules that apply throughout** (AGENTS.md): record every run, failures included, in FINDINGS.md's log and bring its
"Where things stand" up to date; new tests and benchmarks in TESTING.md; design decisions in STORE §12 with the rule
that decided them; the record depends only on the standard library and is never edited; errors are `LociError(code,
message, where, allowed)`; tests use fake producers and never download models or call paid services;
`uv run pytest -q` and `uv run ruff check src tests e2e` stay green. In a Linux container, run the suite under
Python 3.13 (`uv run --python 3.13`): under 3.11, 56 tests fail on `master` for reasons unrelated to this work, and
45 tracking tests compare floats exactly and differ from the Windows reference in the last digit (FINDINGS, 27
September). Establish that baseline before changing anything, so new failures are yours.

**Boundaries that are easy to cross by accident.**
- loci never imports nervelet or any loop package; the loop calls loci. Adapters depend on both public interfaces.
- Slices, menus, receipts and diffs are pure functions of (record, cursor): no wall-clock time, no randomness except
  the recorded order seed, no writes.
- References resolve to evidence (anchor sightings), never to derived handles, in the claims written.
- Scaffolds (rulers, outlines, tool marks) never cover the clean frame the agent sees first.
- Canary candidates exist in evaluation runs only.
- Keep the files-and-Python baseline in every comparison it applies to.

**Deliverables.** Code and tests per §10; `e2e/bench/INTERFACE-RESULTS.md` with every E-test's results (population,
arms, both repeats, failures, tokens, transcript notes); FINDINGS, TESTING and STORE §12 entries; `docs/agents.md` and
`docs/reference.md` updated to the interface actually built.

---

## Appendix: reproducing §2

On `codex/fidelity-foundations`, in `dev/e2e-handoff-2026-09-27/snapshot/`:

```sh
uv sync --extra dev
uv run python -m loci.eval.fidelity --output /tmp/fid --frames 40 --seed 2   # model-free; floor, rough, ceiling stores
```

Then open a store as an agent and call the MCP layer directly, as a client would:

```python
import json, loci
from loci import mcp_server
with loci.open("/tmp/fid/rough", producer="agent", model="probe") as p:
    print(len(mcp_server.INSTRUCTIONS), len(json.dumps(mcp_server.tools(p))))
    for tool, args in [("view", {"kind": "guide"}), ("query", {"op": "entities"}),
                       ("query", {"op": "find", "args": ["seat"]}),
                       ("query", {"op": "find", "args": ["seat"], "kwargs": {"alternatives": True}})]:
        print(tool, args, len(mcp_server.call(p, tool, args)[0]))
```

The sofa/couch and receipt probes wrote sightings on a copy of the floor store (`"sofa"` and `"couch"` on the same box
in consecutive photos, then `query("receipt", run)` and `find`). Live-run counts come from the reports named in §1.
