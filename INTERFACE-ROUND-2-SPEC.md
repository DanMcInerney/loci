# Agent interface, round 2: implementation spec

Status: **spec for an implementing agent, 28 September 2026. Nothing here is built or run.** The rationale, the review
of round 1 and the evidence behind each choice are in [INTERFACE-ROUND-2.md](INTERFACE-ROUND-2.md); this document is
what to build, how to run it and how to decide. Where the two differ, this spec wins. Round 1's implementation and
results are merged on `master` (PR #3, `246e8ac`); its report is
[e2e/bench/INTERFACE-RESULTS.md](e2e/bench/INTERFACE-RESULTS.md).

Read [AGENTS.md](AGENTS.md) first. Its rules apply throughout: FINDINGS log entries for every run, failures
included; new tests in TESTING.md; design decisions in STORE §12 with the rule that decided them; the record is never
edited; errors are `LociError`; tests use fake producers and never call paid services.

---

## 0. Before starting

**Base.** Branch from `master` at or after `246e8ac`. Establish the baseline first: `uv run pytest -q` (expect 2,243
passed, 11 skipped, 11 expected failures on Windows Python 3.13; in a Linux container use Python 3.13, see FINDINGS,
27 September) and `uv run ruff check src tests e2e`. New failures after that are yours.

**Data this needs, and where it lives.**
- The E2 archive: `e2e/results/interface/e2-codex-live-v1/` (ignored by git): 11 complete trial
  stores, native transcripts, packets, `postgrade.json`. Required by R0, R1b, R4 and R5.
- The prepared ARKitScenes feed and its held-out truth: `e2e/results/continuous-mapping/prepared/`. Required by R0–R3.
- botyard and nervelet installed in one environment (round 1's pinned nervelet commit is `d419d80`). Required by R2's
  botyard items and R7.

**Paid runs.** Every step marked *paid* needs Dan's explicit go-ahead for that step, after its free checks pass. Each
paid step has a token cap (§6); stop at the cap and report what ran.

**Decisions to confirm with Dan before paid work.**
1. Harness sessions (Codex, as in round 1) or direct API calls for the single-decision probes (§2.2). Direct API
   roughly halves input tokens by removing the ~8.4k-token session overhead; harness sessions keep the delivery path
   identical to real use. The spec supports both; the default is harness sessions.
2. Which model pair. Default: Codex `gpt-6-luna` xhigh (cheap) and `gpt-6-sol` high (decent), as in round 1
   (`eval/profiles.py`). Claude Code's pair (`claude-haiku-4-5`, `claude-sonnet-5` xhigh) is supported but compare
   only within one harness.

---

## 1. Goals and non-goals

**Goals.** Decide, cheaply and with paired evidence, five questions round 1 left open:

1. Does memory pushed into each observation make the agent's identity decisions more **correct**, not just more
   frequent? (R0, R2)
2. Which packet content earns its uncached tokens: text candidates, outlined earlier frames, or both? In which order,
   memory first or perception first? (R2, R4)
3. How should an agent's `is` or `same_as` become a join, given that any explicit claim at p ≥ 0.5 forces one today?
   (R0, R2, R5)
4. At the floor, should the agent point with ruler cells or pixel boxes? (R3)
5. Do the memories built under each interface actually differ, measured by an instrument that can tell? (R1)

Plus two cheap checks: vocabulary retrieval under paraphrase (R6), and whether the chosen identity presentation holds
inside a running loop (R7). One confirmation trial set (R8) runs only if the earlier steps change the defaults.

**Non-goals.** No change to the ledger schema or evidence format. No new record-layer dependency. No change to any
product default before its experiment decides it. No synonym tables. No composite pass/fail gates on single trials.

---

## 2. Shared infrastructure (build first, all model-free)

Each module stays well under 500 lines (`tests/test_architecture.py`), one concept per module.

### 2.1 Truth identity: `src/loci/eval/truth_identity.py`

Replaces round 1's label-blind IoU proxy as the identity measure.

**Inputs.**
- A store (a `Place` opened read-only) and a record cursor (`as_known_at`).
- Frame truth: for each photo, its visible annotation boxes `{photo, truth, label, box}`, as
  `interface_room_questions.py` already builds them from `context.visibility` (native objects supported by more than
  20 depth pixels). Reuse that builder; do not re-derive visibility.
- The map from store photo IDs to frame names, as the E2 grader uses it (`interface_room_grade.snapshot`).

**Assignment of an agent region to a truth object.** For a region subject `e-…#box=u0,v0,u1,v1` or `#px=u,v` on a
photo:
1. Unassignable if the region covers 40% or more of the frame area (floors, walls, whole-room boxes).
2. Otherwise take the region's centre. Assigned to truth object *t* if the centre lies inside exactly one visible
   truth box, *t*'s. Zero or several: unassignable.
3. A second, stricter population, `label_gated`, additionally requires the sighting's label to share a head noun or a
   declared kind with *t*'s annotation label (use `kinds.Kinds.kind_of` and the conservative head matching of
   `object_labels.py`). Report both populations; the primary metrics use the ungated one.

**Assignment of an entity handle** (`entity:<handle>`, as memory-first agents referenced things): resolve the handle
to its entity's sightings in the beliefs **as of the referencing claim's own `recorded_at`**, assign each sighting,
and take the truth object most of the assignable ones share; a tie is unassignable.

**Functions** (signatures are the contract; internals are free):

```python
assign_regions(place, frame_truth, photo_names, *, as_known_at=None, label_gated=False) -> dict[str, str | None]
same_as_decisions(place, assignment, *, as_known_at=None) -> list[dict]
    # one row per agent same_as claim: {claim, run, recorded_at, subject, other, p, stated_p: bool,
    #  truth_subject, truth_other, correct: bool | None, reference: "region" | "handle"}
identity_metrics(decisions, assignment, place, *, as_known_at=None) -> dict
    # precision, recall on the fixed population, fragmentation, confident_false_joins (p >= 0.8),
    # forced_false_joins (p >= JOIN_P), coverage counts, AUROC of stated p for correctness,
    # reliability table (p bins 0.5-0.7, 0.7-0.8, 0.8-0.9, 0.9-0.95, 0.95-1.0: count, share correct)
reset_reuse(decisions, reset_photo) -> dict
    # for truth objects seen before and after the reset: share whose first post-reset sighting was linked
    # to a pre-reset thing
```

**Fixed population.** Truth objects assignable in at least two different photos of the trial, computed per trial
and reported with its size. Recall is the share of truth-object photo pairs in that population that end up in one
thing. Reuse `interface_metrics.fragmentation`, `confident_false_joins` and `bcubed` with the new truth map rather
than rewriting them.

**Tests** (`tests/eval/test_truth_identity.py`, synthetic stores): a centre inside one box assigns; inside two, or
none, does not; a region over 40% of the frame does not; a handle resolves through its sightings as of the claim's
record time, not the latest; a tie is unassignable; precision and recall on a hand-built three-object case; AUROC is
0.5 for constant p and 1.0 for perfectly separating p.

### 2.2 Decision probes: `src/loci/eval/probes.py`, `probe_server.py`, `probe_run.py`

A probe is one agent decision with a truth answer. The framework runs sets of probes under variants, pairs them, and
analyses them.

**Item format** (one JSON object per line in `items.jsonl`; images stored beside it by content hash):

```json
{"id": "r2-arkit-017", "set": "r2", "kind": "identity",
 "images": {"current": "sha256:…", "outlines": ["sha256:…", "…"]},
 "region": [96, 40, 150, 110],
 "candidates": [{"ref": "c1", "label": "sofa", "photo": "frame-00004", "outline": 0}, "…"],
 "answer": {"choice": "c1"},
 "tags": {"source": "arkit", "same_category_distractor": true, "canary": null, "after_reset": false},
 "provenance": {"trial": "B-decent-repeat-1", "photo": "frame-00011", "claim": "c-…"}}
```

`kind` is `identity` (answer: a candidate `ref` or `"new"`), `localize` (answer: the truth box; §4.3) or `retrieve`
(answer: a handle; §4.6). Candidate refs are neutral (`c1`…`c5`) so handles cannot leak truth.

**Variants** are pure functions from an item to what the agent is shown: which images, which text, whether the
agent answers in one turn or two, and the answer schema. They are declared by name in the set's config; §4 lists each
set's variants.

**Delivery.** `probe_server.py` is an MCP server in the feed pattern of `mapping_server.py`: one tool,
`probe_next(answer=None)`, returns the next item (text plus MCP image blocks, clean current image first) and records
the previous answer. Answers are strict JSON validated against the variant's schema; an invalid answer returns a
`LociError` naming the field and one example, and the item is re-served once, then recorded as invalid. A session
serves one batch: 8 items by default, up to 16 if the batch-position check (below) shows no drift. Each tool
description stays under 2,048 characters and shows one example answer.

**Backends.** `harness` (default): one session per batch through `eval/harness.py` (Codex or Claude Code),
transcripts and native usage captured as `interface_host_run.py` does. `api` (optional): direct provider calls with
the same prompt text and images; implement only if Dan chooses it (§0).

**Run protocol.**
1. `plan`: write `plan.json` with the set, variants, models, item order, candidate-order seeds, batch assignment,
   budget cap, and the SHA-256 of code, items and config. Nothing paid runs without a plan on disk.
2. `run --allow-paid`: execute batches, resumable; never retry a completed batch; record failures.
3. `analyse`: compute §2.3's statistics from `answers.jsonl` and `plan.json` only.

Each item appears once per variant per sample. Candidate order is rotated by a seed recorded per item and variant;
the correct candidate's position is balanced across items. Items are assigned to batches so that each batch mixes
sources and variants are not confounded with batch position.

**Commands.**

```sh
uv run python -m loci.eval.probe_run plan    --set r2 --wave 1 --output e2e/results/round2/r2-w1
uv run python -m loci.eval.probe_run run     --output e2e/results/round2/r2-w1 --allow-paid
uv run python -m loci.eval.probe_run analyse --output e2e/results/round2/r2-w1
```

**Tests** (`tests/eval/test_probes.py`, with a scripted fake mind): items round-trip; the plan is deterministic from
its seed; rotation balances correct positions within one item of even; a resumed run skips completed batches and
never duplicates answers; an invalid answer is re-served once then recorded invalid; the server's descriptions stay
under 2,048 characters; images are served clean-first.

### 2.3 Statistics: `src/loci/eval/probe_stats.py`

Standard library and NumPy only. All paired comparisons are on the same items.

| Statistic | Definition |
| --- | --- |
| Accuracy | share of items answered correctly; invalid answers count as wrong |
| Paired test | exact two-sided McNemar on discordant pairs against the control variant; Holm correction across a set's comparisons; α = 0.05 |
| Confident false join (CFJ) rate | share of identity items where a wrong candidate was chosen with confidence ≥ 0.8 (numeric) or "likely" and above (verbal) |
| Missed join rate | share of items whose answer is a candidate but the agent said "new" |
| Brier score | mean of (stated confidence − correct)²; verbal words map to 0.97, 0.8, 0.5, 0.2, 0.03 |
| AUROC | of stated confidence for correctness, on answered items |
| Position bias | among wrong picks, the pick rate by list position against uniform (χ² test) |
| Canary acceptance | share of canary-bearing items where the canary was chosen |
| Test-retest agreement | share of re-asked items given the same answer; Cohen's κ |
| Batch-position drift | accuracy by position within a batch; slope test |
| Cost | uncached input, cached input and output tokens per item, from native usage |

Report every statistic with its count. Never pool across harnesses or models.

### 2.4 Question bank v2: `src/loci/eval/interface_room_questions.py` (version 2)

Keep version 1 frozen and readable (round 1's results depend on it); add version 2 beside it.

**Kinds** (generate each from frame truth, restricted to annotation categories with an unambiguous head noun and at
least one frame where the object is supported):
- *where*: "Name one retained frame that shows a <category>." Answer: any frame in the truth set. Score 1 or 0.
- *with*: "Which categories were seen in the same frame as the <category>?" Answer: a set. Score: Jaccard.
- *order*: "Which was seen first, the <a> or the <b>?" Score 1 or 0.
- *side*: "In <frame>, is the <a> left or right of the <b>?" Only when the centres differ by more than a quarter of
  the frame width. Score 1 or 0.
- *count*: "How many distinct <category> objects appeared?" Only categories with at most four instances. Score:
  max(0, 1 − |answer − truth| / truth).
- *present*: "Is the <category> still there now?" Answer: unknown. Keep exactly one.

Generate about 40 candidates. Paraphrase the category word in half the *where* questions (sofa → couch, cabinet →
cupboard), fixed before any run.

**Pilot (R1a)** filters the bank before it is used (§4.1). **Memory-only mode**: a flag on the question-session
server (`interface_room_followup_server.py` and the question session setup in `interface_room.py`) that removes raw
and annotated photo views, review contact sheets and image-bearing observation packets, so answers come from claims,
beliefs and text only. The flag is recorded in the plan and in every transcript's header.

**Tests**: generation is deterministic; ambiguous categories and close side-by-side pairs are excluded; Jaccard and
relative-error scoring on known answers; memory-only mode refuses each image view with a `LociError` naming the mode.

---

## 3. Product improvements

Small changes that round 1 showed are needed. Each lands with tests; none changes a default that an experiment below
is meant to decide, unless marked **ship now**.

| # | Change | Why | Where | Default |
| --- | --- | --- | --- | --- |
| I1 | Show one example of each reply form (`is`, `new`, `at` with cells, `same_view`, `thing` + `view`, `searched`) in the mapping feed's tool description and in the observation packet's first lines, within 2,048 characters | no agent used the forms in round 1; none was shown | `eval/mapping_server.py` (`NEXT_PHOTO`, `INSTRUCTIONS`), `situation.py` (`_lines`) | **ship now** |
| I2 | Packet image policy option: `images="always"` (today), `"when_candidates"`, `"on_request"` | uncached input rose 15–43% with packets that carried unused images | `situation.py`, `referent_render.py`, `view(kind="observation", images=…)` | `always` until R4 and R2 decide |
| I3 | Explicit-join policy option: `resolver.explicit_join` = `force` (today: any trusted explicit claim at p ≥ `JOIN_P` forces the join), `threshold:<p>` (claims below p do not force; they stay open identity questions on the agenda), `shrink` (a claim's p is pulled toward 0.5 by its producer family's trust weight before the forcing test) | E0: wrong hints become confident joins; `_explicit` in `things.py` uses the claims' mean p, so one agent claim at 0.55 forces a join whatever the agent's trust | `things.py` (`_explicit`, the forcing test), `identity.py`, `place.json` resolver config beside `neutral_unknown_labels` | `force` until R5 decides |
| I4 | Reference without a stated confidence: the packet asks for `p` or a verbal word on every `is`; a missing one is accepted with `DEFAULT_P` and flagged in the receipt ("no confidence stated; recorded at 0.8") | a silent 0.8 is a hidden prescription that forces joins | `referent_claims.py`, `situation.py` receipt | **ship now** (the flag only; the value changes only through I3) |
| I5 | Verbal confidence scale accepted in references: `"confidence": "almost certain" \| "likely" \| "even" \| "unlikely" \| "almost impossible"`, mapped to 0.97, 0.8, 0.5, 0.2, 0.03 and stored as p | H14; R2's V3 needs it | `referent_claims.py`, `vocabulary.py` | accepted; which one the packet asks for is decided by R2 |
| I6 | Loud-miss switch for evaluation: `find(…, loud=False)` restores a silent miss, evaluation-only | R6 needs a control arm | `entities.py` `find`, `interface_room_followups.py` | loud stays the default |

I3 and I5 change how the store turns claims into beliefs; record them in STORE §12 when their defaults are decided,
with the rule that decided each. All six keep raw drafts valid and change nothing in the record.

**Tests**: I1 descriptions and packet header under 2,048 characters and contain every form's example; I2 each policy
yields the stated image set; I3 each policy on a three-sighting case (a claim at 0.55 forces under `force`, not under
`threshold:0.9`, and appears as an open question; `shrink` with trust 0.6 moves 0.8 to 0.68); I4 the receipt flag;
I5 each word maps and round-trips; I6 the silent miss only when asked.

---

## 4. Experiments

Each has: the hypothesis, the primary metric, the design, validity checks, a stopping rule, what each outcome changes,
the command and its outputs, and a budget. Results go to `e2e/results/round2/<id>/` (ignored) and are summarised in
`e2e/bench/INTERFACE-ROUND-2-RESULTS.md`.

### 4.0 R0: re-grade E2 with truth identity (free)

- **Hypotheses.** H-R0a: memory-first agents' `same_as` decisions are at least as precise as separate-write agents'.
  H-R0b: agents' stated p carries information about correctness (AUROC ≥ 0.6).
- **Method.** `truth_identity` on the 11 complete E2 stores at 20 acknowledgements (and at 5, 10, 15 for curves).
- **Primary.** Pairwise precision of agent `same_as` decisions per trial.
- **Secondary.** Recall on the fixed population; fragmentation and CFJ on it; forced false joins; AUROC and the
  reliability table of stated p; share of `is` without stated p; post-reset reuse; the same under `label_gated`.
- **Analysis.** Per trial; pairs by model and repeat (three B–A and three C–A pairs). With so few trials this is
  descriptive: no significance claims.
- **What it changes.**
  - Memory-first precision below separate-write by more than 0.05 in two of three pairs: anchoring is real. R2's V2
    (perception first) becomes the variant to beat, and I3's `threshold` policies move up in R5.
  - AUROC under 0.6: agents' p does not separate right from wrong, so no threshold in I3 can help. R5 then tests
    `threshold` only as a way to route doubtful references to questions, and second judgments (round 1's H16) become
    the next lever.
- **Command.** `uv run python -m loci.eval.truth_identity --e2 e2e/results/interface/e2-codex-live-v1 --output e2e/results/round2/r0`
- **Outputs.** `r0/metrics.json`, `r0/decisions.jsonl`, `r0/SUMMARY.md` with every trial's populations.
- **Budget.** No model calls.

### 4.1 R1: a question instrument that can discriminate

**R1a, pilot (paid, small).**
- Generate the ~40-question v2 bank (§2.4).
- Run it twice with the decent model and raw photos allowed (answerability), and once with no evidence at all (the
  round-1 shortcut control).
- Keep a question if the answerability runs score at least 0.8 partial credit on both samples and the no-evidence run
  scores at most 0.2. Keep 16, balanced by kind, one *present* question among them.
- **Budget.** 0.4M input tokens.

**R1b, memory-only questions on the E2 stores (paid).**
- **Hypothesis.** H-R1: the memories differ between arms, measurably by memory alone.
- **Method.** One fresh session per complete E2 store (11), memory-only mode, the 16 kept questions, the brief first.
- **Primary.** Mean partial-credit score per store, compared within the three B–A and three C–A pairs.
- **Secondary.** Per-kind scores; calls and tokens per question; how often the agent answers "unknown".
- **Validity check.** No store scores above the no-evidence control on *present* only; if a store's session reads any
  image, the run is invalid (the mode must prevent it).
- **What it changes.** A consistent sign across all three pairs of an arm (in the same direction as R0's precision)
  supports that arm's packet design and feeds R8. Mixed signs: memory quality does not differ at this scale, and the
  packet choice rests on cost and R2.
- **Budget.** 1.1M input tokens.

### 4.2 R2: identity decision probes (paid; the core)

- **Hypotheses.** H-R2a (images): outlined earlier frames raise decision accuracy over text candidates. H-R2b
  (order): perception first lowers CFJ against memory first at no more than 3 points of accuracy. H-R2c (verbal): a
  five-word confidence scale lowers the Brier score, or raises test-retest agreement of confidence by 0.1, at equal
  accuracy.
- **Items.** 80 identity items. 50 from ARKit, built from real E2 sightings that R0 assigned to a truth object: the
  current clean frame, the sighting's region, and up to five candidates from earlier frames of the same trial (the
  truth thing when it existed, plus distractors), with at least one same-category distractor in 60% of items and
  "new" correct in 25%. 30 from botyard's `lookalike-swap` scenario and retained frames, with simulator identity:
  same-model movers across an occlusion, a swap, and a thing that left. A canary (a candidate from another scene) in
  one item of four. 10 of the ARKit items come from the first photo after E2's reset.
- **Variants.**
  - V0: text candidates (`c1 sofa, earlier frame-00004`) and the current frame with the region outlined on a copy; the
    clean frame first.
  - V1: V0 plus each candidate's outlined earlier frame.
  - V2: perception first: turn 1 shows only the current frame and region and asks for a label and a description; turn
    2 shows V1's candidates.
  - V3: V1 with the verbal scale (I5) instead of numeric p.
  - V-easy (validity): only the correct candidate and "new" offered, V1's images.
  - V-blind (validity): V0's text candidates with a blank current image.
- **Validity checks, before any comparison.** V-easy accuracy ≥ 0.90; V0 − V-blind ≥ 0.20 (otherwise labels alone
  answer the items: remove candidate labels and rebuild); batch-position drift not significant. A failed check stops
  the set; fix the items, re-plan, and rerun wave 1.
- **Waves and stopping.**
  - Wave 1: cheap model, 40 items (25 ARKit, 15 botyard), V-easy, V-blind and V0–V3, one sample each, plus 20 items
    re-asked under V0 and V1 for test-retest.
  - Stop after wave 1 if every variant is within 10 points of V0 in accuracy and none lowers the CFJ rate by 5 points
    or more; then presentation does not matter at this scale, text-first (V0) is adopted for cost, and R2 ends.
  - Wave 2: the remaining 40 items on the cheap model for V0–V3; then the decent model on V0 and the best of V1–V3,
    all 80 items, with 20 re-asked.
- **Primary.** Accuracy of V1, V2 and V3 each against V0: exact McNemar, Holm-corrected. For H-R2b, CFJ rate of V2
  against V1.
- **Secondary.** Missed joins; Brier; AUROC; position bias; canary acceptance; test-retest; the ARKit, botyard and
  after-reset subsets apart; tokens per item.
- **What it changes.**
  - V1 beats V0 by ≥ 5 points (or lowers CFJ by ≥ 5 at no accuracy loss): packets keep images when there are
    candidates (I2 `when_candidates`). Otherwise text-first (I2 `on_request`).
  - V2 meets H-R2b: packets become perception first (`order="perception_first"`) for identity.
  - V3 meets H-R2c: packets ask for the verbal scale.
  - Canary acceptance above 10%: "none of these" moves first in the list and `p` becomes required.
  - The reliability table feeds R5.
- **Budget.** Wave 1 0.6M input; everything 1.4M input.

### 4.3 R3: localization precision (paid, small)

- **Hypothesis.** H-R3: at the floor, a ruler-cell range is at least as accurate as a typed pixel box and more
  repeatable across samples, and its stated precision is honest.
- **Items.** 40 truth objects in 40 ARKit frames, each unambiguous in its frame, named by category ("the sofa"); 20
  re-asked.
- **Variants.** Typed box (`{"box": [u0, v0, u1, v1]}`); ruler cells (`{"at": "B2:D4"}`), the ruler printed in the
  margin, one example shown.
- **Primary.** Centre hit rate: the truth box's centre inside the agent's region widened by twice its stated doubt
  (1.5 px for boxes today, or `sigma_px` if the agent gives one; half a cell for cells).
- **Secondary.** IoU with the truth box; repeatability (IoU between samples); syntax use when shown one example;
  whether agents state `sigma_px` unprompted.
- **What it changes.** Cells become the floor default if, for the cheap model, their centre hit rate is at least the
  boxes' and their repeatability higher. If boxes win for the decent model, both forms stay and a box without
  `sigma_px` is flagged in the receipt, as I4 does for p.
- **Budget.** 0.3M input, both models.

### 4.4 R4: packet token accounting (free)

- **Hypothesis.** H-R4: images the agent did not use account for most of the uncached growth in E2's packets.
- **Method.** For each of the 20 × 11 retained E2 packets, compute tokens by component (text; clean frame; ruler
  image; each outlined frame) with the provider's image-token rule and a text tokenizer (characters/4 if no tokenizer
  is available, stated in the report). Replay the packets under I2's three policies.
- **Primary.** Share of packet tokens that are images the agent never referenced.
- **What it changes.** With R2's V0-against-V1 result, sets I2's default (§4.2).
- **Budget.** None.

### 4.5 R5: explicit-join policy (free)

- **Hypothesis.** H-R5: a policy other than `force` gives a better trade-off between fragmentation and confident
  false joins, **provided agents' stated confidence is informative** (R0 AUROC or R2 AUROC ≥ 0.6).
- **Method.**
  - Scripted: rerun the E0 scripted trials (`interface_scripted.py`, `interface_twins.py`) with a scripted agent whose
    stated p is drawn from the measured reliability table (R0 for the E2 models, R2 for the probe models): p sampled
    conditional on the decision being right or wrong. Also a control agent with constant p 0.9 (round 1's).
  - Replay: resolve each of the 11 E2 stores under each I3 policy (`force`; `threshold:0.8`, `0.9`, `0.95`;
    `shrink`) and grade with `truth_identity`. Resolving a store under a different policy writes nothing; it is a
    belief computation.
- **Primary.** For each policy, the pair (fragmentation, CFJ) on the fixed population, per trial and summed; the
  policy that dominates, or the knee of the frontier.
- **What it changes.** Sets I3's default, recorded in STORE §12. If no policy beats `force` or confidence is
  uninformative, `force` stays and the next lever is second judgments on doubtful references (round 1's H16), which
  is then specified as round 3.
- **Budget.** None.

### 4.6 R6: vocabulary retrieval (paid, small)

- **Hypothesis.** H5: with loud misses, the decent model retrieves under paraphrase in at least 95% of questions
  within two calls.
- **Items.** 16 retrieval questions on round 1's seeded E4 store (`interface_room_followups.py`): 8 objects, 2
  paraphrases each (sofa/couch, drone/quadcopter, television/monitor, …), plus 2 categories never used.
- **Variants.** Loud misses on (default); off (I6). The files baseline waits for enforced read confinement.
- **Primary.** Retrieval within two calls, paired by question, exact McNemar.
- **Budget.** 0.5M input, both models, one repeat; a second repeat only if the first is within 10 points.

### 4.7 R7: reacquisition inside a running loop (paid, small)

- **Hypothesis.** H-R7: the R2 winner's decisions keep their accuracy when they arrive at real moments of a running
  loop.
- **Method.** Run `mission_interface.py` with `scenario="lookalike-swap"`, seeds 1 and 2. At each reacquisition event
  (the target lost and a candidate reappearing), pause the privileged controller, build an identity item in the R2
  winner's variant from the retained frames and simulator truth, ask the model through the probe backend, and have the
  controller follow the chosen candidate. Everything else stays privileged.
- **Primary.** Reacquisition accuracy against simulator identity, compared with R2's botyard-subset accuracy for the
  same variant and model.
- **Secondary.** False target switches; delay added per decision.
- **What it changes.** Accuracy within 10 points of R2's botyard subset: the probe results transfer, and a live E5
  can be specified. Lower: the loop context matters, and R7's transcripts are read before anything else is built.
- **Budget.** 0.3M input, cheap model; the decent model only if the cheap one is within 10 points.

### 4.8 R8: confirmation (paid; conditional)

- **Runs only if** R2, R4 or R5 changes a default.
- **Method.** Four mapping trials on E2's 20-photo raw prefix (two models, two repeats) with the new defaults, I1's
  examples, and a reset after photo 10; then R1b's memory-only questions.
- **Compared with** the E2 separate-write stores as graded by R0 and R1b; no new baseline trials.
- **Primary.** Truth same_as precision (R0's metric) and memory-only score (R1b's), per pair.
- **Secondary.** Calls, uncached and cached input, output and seconds per observation; syntax use.
- **What it changes.** Adopt the new defaults if precision and memory-only score are at least the baseline's in both
  pairs of the decent model, with cost reported as measured; otherwise report and keep the old defaults.
- **Budget.** 7.5M input (mostly cached).

---

## 5. Order and milestones

| Milestone | Contents | Done when |
| --- | --- | --- |
| M0 | §2 infrastructure, I1, I4, I5, I6 and I2/I3 as options, with their tests | full suite and Ruff green; FINDINGS and TESTING entries |
| M1 (free) | R0, R4, R5 | `INTERFACE-ROUND-2-RESULTS.md` sections for each; I3 default decided or left `force` with the reason |
| M2 (paid, cheap) | R1a, R2 wave 1, R3, R6 | each with its validity checks reported; R2 stop-or-continue decision recorded |
| M3 (paid) | R1b, R2 wave 2, R7 | defaults for I2, packet order and confidence form decided |
| M4 (paid, conditional) | R8 | adopt or keep defaults, recorded in STORE §12 |

R0, R4 and R5 can run in parallel; R1a, R3 and R6 in parallel once M0 is done; R2 wave 1 needs R0 (its ARKit items
come from R0's assignments).

---

## 6. Budgets

Round 1's E2 used 23.2M input tokens (2.5M uncached) and 0.5M output for one comparison. Caps below are input tokens,
including cached; stop at the cap and report.

| Step | Cap | Expected output tokens |
| --- | --- | --- |
| R1a | 0.4M | 0.05M |
| R1b | 1.2M | 0.1M |
| R2 wave 1 | 0.7M | 0.1M |
| R2 wave 2 | 0.9M | 0.1M |
| R3 | 0.3M | 0.05M |
| R6 | 0.5M | 0.05M |
| R7 | 0.3M | 0.05M |
| R8 | 7.5M | 0.25M |

Everything before R8: at most 4.3M input tokens. Because these sessions are short, much of it is uncached: expect an
uncached volume comparable to or somewhat above E2's, spread over seven comparisons that each end in a decision.
Direct API calls (§0) roughly halve R1–R7.

---

## 7. Reporting

`e2e/bench/INTERFACE-ROUND-2-RESULTS.md`, one section per experiment, each with:
- what ran, when, on which models and harness, with the plan's SHA-256;
- the validity checks and their outcomes, before any comparison;
- the primary metric with counts and its test, then secondary metrics;
- the decision it produced, citing §4's rule, and any product change made;
- tokens (uncached, cached, output) and seconds;
- failed, stopped or invalid runs, kept.

Each experiment also gets a FINDINGS log entry, newest first, and "Where things stand" is updated. Decided defaults
go to STORE §12 with their rule (future-proof, simple, elegant).

---

## 8. Traps from round 1

- **Do not bundle.** Each variant differs from its control in one thing.
- **Do not score memory with evidence access.** Question sessions for memory run in memory-only mode.
- **Do not grade identity by box overlap alone.** Use `truth_identity`; report coverage beside every metric.
- **Do not decide on one trial or a composite gate.** One primary metric, a paired test, a stopping rule.
- **Do not change thresholds after seeing results.** Every threshold here is fixed in the plan before running.
- **Do not assume a form will be used because it exists.** Show it, with an example, where the agent answers.
- **Do not reason about cost from call counts.** Report uncached input, cached input and output separately.
- **Do not lower `DEFAULT_P` to avoid false joins.** Any explicit claim at p ≥ 0.5 forces a join; only I3 changes
  that.
- **Do not retry a failed paid session silently.** Record it, then decide.

---

## 9. Definition of done

- M0–M3 complete (M4 if triggered), with every validity check reported.
- Full unit suite and Ruff green; no change to round 1's frozen question bank, grader or results.
- `INTERFACE-ROUND-2-RESULTS.md`, FINDINGS, TESTING and STORE §12 updated.
- `docs/agents.md` and `docs/reference.md` match the interface as shipped (`uv run loci describe --markdown >
  docs/reference.md`).
- A short handoff at the top of the results file: what was decided, what changed in the product, what is next.
