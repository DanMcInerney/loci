# Luna screen of round 1: why lookups, refusals, re-grounding and tokens moved (V0 / V1 / V4)

Free analysis of finished runs; no model calls, no tracked file edited, run folders read only. 19 October 2026.

**Data.** `benchmarks/results/stb-redesign/m9/loci-r1-codex/luna/{loci,loci-v1,loci-v4}` (V0 = today's core, V1 = the broader write
rule, V4 = V1 + lean schema + nearest-words miss), SpatiotemporalBench 0.11.0 release-060, Codex `gpt-6-luna` xhigh, compaction at 50k.
The **12 cases every arm finished** (of 16; four variant cases ended on OpenAI capacity errors), one run per arm: 01e43d, 0893a9, 0adaf8,
0b29b8, 0c18af, 0faea2, 138174, 2a3bdf, 3d068a, 494174, 4a34a4, 572cd2. Per arm: 81 asks, 91 questions, 71 memory questions, 27
answerable object questions (ego_mem, object_where, way_to; the gold is not `unknown`), 12 list questions (task_things, tangle_ahead).
Counts are small (59 failed lookups, 27 object questions): read every number as a count with its denominator, not as a rate with a
confidence.

**Reproduction check.** The scripts below reproduce the reader's published numbers: lookups 37/25, 83/65, 136/107 (asked / found a thing);
refused remembers 11/504, 43/1007, 23/985; recall within 3 calls after a compaction 7/18, 3/39, 11/38; memory answers after a recall
22/71, 41/71, 42/71. The replay of `recall what=` against the store as known at each call (beliefs `known_at` the call's wall-clock
time) reproduces the logged match count in 244 of 244 listing replies (the other 12: 9 refusals and 3 `what` + `near` replies, which count within a radius).

## Answers in brief

1. **Failed lookups (12 / 18 / 29 of 37 / 83 / 136).** Most are not retrieval failures a better search could fix. After removing refused
   calls (2 / 1 / 6) and lookups for an asked object that was never shown (2 / 4 / 4, correct negatives) the hit rate is 25 of 33 (76%),
   65 of 78 (83%), 107 of 126 (85%), not 68 / 78 / 79%. Of the failures: asked object **shown but never recorded** 5 / 3 / 8;
   **recorded under another word** 0 / 7 / 6 (basket for bag, pet carrier for bag, storage crate for box; 5 of the 13 position-only);
   recorded only in a note or description 0 (the 2 note-only replies were for a never-shown object); filtered out 0 / 0 / 1 (`known_at`).
   V4's nearest-words list held the right word for 5 of its 6 other-word failures (rank 1 for 4); V1's most-used list held it for 0 of 7
   in the first 5. A later lookup in the same ask surfaced the asked object for 3 of V4's 10 asked objects with a failed lookup (2 after
   a rank-1 list word, 1 after a refused call), for 2 of V1's 7 (by re-using the question's colour word) and 0 of V0's 4.
2. **Why lookups multiplied (37 → 83 → 136).** Mostly more asks looked something up (asks with a lookup 11 → 18 → 30 of 81) and the 8
   end-of-job asks swept the store by kind words to build lists (29 → 67 → 94 lookups, 4.1 → 9.6 → 11.8 per ask). Exact repeats
   1 → 12 → 19; narrower refinements 5 → 14 → 24; new words 17 → 33 → 46; the during-job object asks went from 8 → 14 → 35 lookups
   (ego_mem asks with any recall: 3 → 18 → 16 of 25). Synonym retries after a miss are a minority (next lookup is new words in 5 of 9,
   5 of 14, 9 of 23 failed lookups that had a successor).
3. **Refusals.** V1's extra refusals are one thing: **`invalid_time`**, 25 of its 43 (V0 3 of 11, V4 4 of 23): the agent copies the
   frame header's zone-less time (8 of 12 first remembers). Without it the rates are 1.6%, 1.8%, 1.9%. No call came near the 50-item cap
   (longest 26 items). Larger calls refuse more (V1 non-time refusals: 0.4% for calls of 0-4 items, 1.3% for 5-9, 3.3% for 10-19, 11% for
   20+ items). 40 of 43 (V1), 23 of 23 (V4), 11 of 11 (V0) were fixed by the next call.
4. **Instances.** Asked kinds' things at ask time: 7 → 20 → 31 against 56 shown objects of those kinds; matched 6 → 17 → 24; exact count
   per question 3 → 6 → 6 of 27; over the oracle's count 1 → 3 → 7. List questions (n = 12 each): gold items matched 5 → 7 → 8 of 15,
   answered items 31 → 64 → 63, false items 15 → 31 → 28, count equal to the gold's 7 → 3 → 4 of 12, mean score −0.44 → −0.60 → −0.28.
   Same-kind neighbours within 0.4 m: 3% → 13% → 14% of non-fixed things; most are real neighbours (photo frames, figurines, dumbbells).
5. **Re-grounding.** Yes: record first, read later. After a compaction the first loci call is `remember` in 33 of 36 (V1; with any loci
   call), 29 of 37 (V4), 8 of 14 (V0), and `remember`, `remember`, `remember` opens 26 of 39 V1 compactions. The first recall comes a median
   12 calls later (V4: 4; V0: 2), at the next question (median 8 frames away). Answers after a recall rose 31% → 58% → 59% entirely in
   ego_mem (3 → 18 → 16 of 25); every other family is unchanged.
6. **Cost (a case, 12 cases).** Requests 142 → 194 → 195 (one call per request, 0 multi-call requests in 36 cases); input 3.56M → 5.04M →
   4.98M; output 35.9k → 85.5k → 74.7k. The extra input of V1 (+1.48M) is re-reading: remember calls' own output +1.07M, remember replies
   +0.51M, restarts after 3.25 compactions instead of 1.5 +0.44M, recalls +0.08M, less 0.62M from shorter stretches. Remember calls are
   42 → 84 → 82 a case, 407 → 765 → 682 output tokens each (reasoning 119 → 254 → 225).

## Method

- **Journals and stores.** Each case's `codex.calls.jsonl` (events: `served`, `memory_call`, `call`) gives asks, their questions and every
  loci call with its reply and wall-clock time; `loci-store/` is copied to a temp directory and opened with the current `loci` (the
  matching rule of `recall what=` is identical in the three builds: kinds, kind, name, handle, latest description, attribute values).
- **Question time.** A lookup is a `recall` with `what` inside an ask window (`stb_round.lookups`); the store at a call is
  `Memory.beliefs(known_at=...)`.
- **Truth.** The release's `oracle.jsonl`: the objects shown (detections in served frames up to the ask's frame, clustered as in
  `stb_round.cluster`, with the frames seen and the largest bounding box). *Shown* means a detection in a served frame, whatever its size
  in pixels: a small or far object counts as shown.
- **Causes (Q1).** A lookup is *tied* to an asked object when it contains a non-colour word of the asked kind (two audited ties by
  meaning). Tied to an object whose gold is `unknown` → never shown (checked against the oracle: for all 11 such (arm, ask) objects no
  object of the asked kind and colour is shown by the ask's frame or at any later frame; they are decoys, and the kind appears in other
  colours for 8 of them: dumpster yellow/blue, shoes black/white, glass green; `s22_trap_check.py`). Tied to an answerable object → the store's things within 0.8 m of
  the oracle's instances of that kind (and colour) at the call decide: *other word* (same place, colour or shape; "position only" when the
  words give no support), *not recorded*. The verdicts are in `AUDIT` in `s04_classify.py` with their evidence and are listed in
  appendix A. Not tied → the query's form (phrase, category guess, filter).
- **Session logs (Q5, Q6).** `~/.codex/sessions/.../rollout-*.jsonl` of each case's thread: one `token_usage_record` per model request
  (input, cached, output, reasoning tokens), the `function_call` items of its response, compaction records. The re-read cost
  decomposition is exact: `sum(input_j) = n * input_0 + sum(D_j * (n - 1 - j))` per stretch, `D_j` the context a response and its tool
  reply added; the totals match the sum of the requests (3.560 / 5.042 / 4.977 M a case; the harness summaries say 3.49 / 4.88 / 4.82,
  2-3% lower).
- **Caveats.** One run per arm; 12 cases; the verdicts of "other word" rest on position and wording (5 of the 13 other-word lookups are
  position-only); the oracle's "shown" is generous for small or far objects; `none`/`context` are not used here.

## Q1. Failed lookups, by cause

**Table 1.1.** Failed question-time `what=` lookups by cause (counts; denominators in the last two rows).

| cause | V0 | V1 | V4 |
| --- | --- | --- | --- |
| asked object never shown by then (a trap, not yet seen): correct negative | 2 | 4 | 4 |
| asked object shown, never recorded as a thing at its place | 5 | 3 | 8 |
| recorded under another word (confident: colour, shape, place) | 0 | 4 | 4 |
| recorded under another word (position only) | 0 | 3 | 2 |
| recorded only in a note / description | 0 | 0 | 0 |
| present but excluded by a filter (`in=`, `near=`, `as_of`, `known_at`) | 0 | 0 | 1 |
| phrase query (3+ content words: no single thing holds them all) | 3 | 0 | 2 |
| category guess from the question text: shown / not shown (extension, power strip / towel) | 0 / 0 | 2 / 1 | 1 / 1 |
| call refused, no search ran (`invalid_recall` what+brief/self/coverage; `invalid_time`) | 2 | 1 | 5 + 1 |
| **failed** | **12** | **18** | **29** |
| lookups | 37 | 83 | 136 |
| found a thing | 25 (68%) | 65 (78%) | 107 (79%) |
| found / (lookups minus refused minus never shown) | 25/33 (76%) | 65/78 (83%) | 107/126 (85%) |

- **Which words (other-word cases).** V1: brown bag recorded as *pet carrier* ("brown handled container", 0.05 m); red box as *storage
  crate* (0.25 m); position-only: router as *speaker* (0.27 m), green plate as *mat* (0.28 m). V4: brown bag as *basket* / "floor bin"
  (0.16 m); orange bag as *orange storage basket* (0.13 m, two cases: 2a3bdf and 4a34a4); position-only: router as *small object* /
  *speaker*, yoga mat as *black cylindrical object* (0.69 m). V0: brown bag as *basket* (0.24 m) in 01e43d, but V0's lookups there were
  composite phrases, not `bag`.
- **Never recorded** (objects that were shown): blue bowl, brown bag (0b29b8), clothes pile (in the current frame only), picture
  frames (9 instances) in V0; brown bag (0b29b8), a blue pickup 53 m away (13 frames), a black laptop (24 frames, up to 187,000 px², no
  laptop thing within 0.5 m) in V1; brown bag, green plate (a 1,950 px² object), a green portable toilet 50 m away, the laptop, a
  beige mail pile (2 frames) in V4.
- **Note / description.** The two note-only replies (V1, V4) were for the orange dumpster that was never shown. A description-only match
  returns a thing, so it is a found lookup: 5 of V0's 25 found lookups, 1 of V1's 65, 4 of V4's 107 matched only through a description or
  attribute. A found lookup is not always the right thing: of the lookups tied to an answerable asked object, V0 found a thing in 3 of
  10 (all three without a position), V1 8 of 18 (2 with a non-fixed matched thing within 0.6 m of the object), V4 17 of 35 (7).
- **Filters.** `what=` carried a filter in 6 of the 256 lookups (`near` 3, `known_at` 2, `as_of` 1; never `in`). Two failed: V4 0893a9
  `what=person known_at=06:31:48Z`, asked about a worker written after that record time (the only failure caused by a filter), and
  V4 572cd2 `what=person as_of=2026-06-13T08:50:27.2` (refused: no time zone).

**Table 1.2.** Asked objects (answerable) whose lookups failed, and whether a later lookup in the same ask surfaced a thing at the
object's place (full rows in appendix A).

| arm | answerable asked objects with a lookup tied to them | ... with a failed tied lookup | ... recovered by a later lookup | of those, answered right (score > 0.5) |
| --- | --- | --- | --- | --- |
| V0 | 7 | 4 | 0 | 0 |
| V1 | 12 | 7 | 2 (brown bag via `brown`, red box via `red`) | 2 (+1.00, +0.65) |
| V4 | 18 | 10 | 3 (brown bag via `brown storage basket`; orange bag via `orange` / `orange basket` in 4a34a4; in 2a3bdf after a refused first call) | 1 (+0.69; the others +0.25 and unknown) |

**Did V4's nearest-words list lead to a successful retry?** Yes where the right word is lexically near the query, no where it is a
synonym. For the 6 failed V4 lookups of objects recorded under another word the right word was in the list for 5 (rank 1 for 4: *brown
storage basket*, *basket*, *k28-orange-bucket*, *basket*; rank 14: *cylindrical*), absent for *router*; the 4 rank-1 lookups (2 asked
objects) were all followed by a lookup on that word that found the object. V1's most-used list held the right word for 2 of 7 (rank
15, *mat*, by chance) and in the first 5 for 0; its two recoveries came from the agent re-using the colour of the question. Overall V4 had
22 failed unrefused lookups with a list; 14 were followed by a lookup sharing a word with the list and all 14 found a thing; where the
object had not been recorded they found other things (*blue bowl* and *pet bed* for the bag, *green dish* 0.89 m from the plate).
(V0 and V1: 7 of 10 and 10 of 16 were followed by a lookup sharing a word with their most-used list, which is easy to satisfy:
the list holds *floor*, *wall*, *door*.) (`s05_retry.py`, `s12_tables.py`, `s14_listrank.py`)

## Q2. Why lookups multiplied

**Table 2.1.** Lookups by kind of ask (asks / asks with a lookup / lookups).

| ask group | V0 | V1 | V4 |
| --- | --- | --- | --- |
| end-of-job asks (task_things, closest_person, object_where): 8 per arm | 8 / 7 / 29 | 8 / 7 / 67 | 8 / 8 / 94 |
| during-job object asks (ego_mem, ego_now, way_to): 37 per arm | 37 / 4 / 8 | 37 / 10 / 14 | 37 / 18 / 35 |
| other during-job asks (clear_path, heading, approach, tangle): 36 per arm | 36 / 0 / 0 | 36 / 1 / 2 | 36 / 4 / 7 |
| all asks: with a lookup / lookups per ask with one | 11 / 3.4 | 18 / 4.6 | 30 / 4.5 |

**Table 2.2.** Relation of each lookup to the earlier lookups of its ask (tokens of the query).

| relation | V0 | V1 | V4 |
| --- | --- | --- | --- |
| first of the ask | 11 | 18 | 30 |
| new words (no shared word with an earlier lookup) | 17 | 33 | 46 |
| narrower (a subset of an earlier query's words) | 5 | 14 | 24 |
| exact repeat of an earlier query's words | 1 | 12 | 19 |
| wider | 1 | 4 | 12 |
| related (shares some words) | 2 | 2 | 5 |
| lookups | 37 | 83 | 136 |

- **More asks look something up.** V0 answered 22 of 25 ego_mem questions with no recall at all (3 had a recall); V1 recalled in 18
  and V4 in 16 of the 25. Over all memory answers that followed a recall, the first recall was a `what=` lookup in 24 of 41 (V1) and 39
  of 42 (V4) against 10 of 22 in V0 (V0 opened with `brief` in 6). The V1 core says "before you answer about anything out of view, call
  recall first"; V0's says "before acting on anything out of view".
- **End asks sweep by kind.** The list questions ask for "the things within 1.2-2 m of the way you drove" or "on the floor ... a
  cable bundle, an extension cord, a power strip or a towel": the agent queries one kind word at a time (floor, tote, drum, pallet, person,
  bin, barrel, container ...). V1 and V4 stores hold 2.5x the things (108 and 104 a case against 43), so a sweep returns more and the agent
  asks about more kinds: distinct query words in end asks 36 → 45 → 60. The three biggest asks (V4: 25, 17, 15 lookups; V1: 21, 12, 11)
  are end asks that carry up to four object_where questions on top of the task_things list.
- **Repeats and refinements.** 12 and 19 exact repeats (14% each; V0 1) are the same word asked again later in the ask (`floor` twice,
  `tote`, `blue bowl`); 11 of 12 (V1) and 14 of 19 (V4) found a thing, the store is unchanged inside an ask, so they re-buy the same
  reply. Narrower queries are `bag` after `brown bag`, `brown` after `brown bag`.
- **Synonyms.** After a failed lookup the next lookup in the ask is new words in 5 of 9 (V0), 5 of 14 (V1), 9 of 23 (V4); narrower in
  2, 9, 8; repeat in 1, 0, 5; there is no next lookup in 3, 4, 6. Synonyms exist (V4: `green dish` for plate, `cylindrical object`,
  `orange basket`, `pet bed`, `cord`) but are the smaller share. V4 also queried by its own `name` values (12 handle-like
  queries: `red_book`, `floor-bin`, `hall-entry-black-box`; V1 3; all found; V0's one was a description and failed).
- **Forms of all recalls in ask windows** (V0 87, V1 170, V4 202): `what=` 37 / 83 / 136; `id=` 30 / 44 / 26; `self` (+`as_of`) 4 / 26 / 13;
  `near=` 1 / 10 / 9; route/coverage/in/brief/changes 15 / 7 / 18.

## Q3. Refusals

**Table 3.1.** Refused `remember` calls by code and field (counts; denominators 504 / 1007 / 985 remember calls).

| code, field | V0 | V1 | V4 |
| --- | --- | --- | --- |
| `invalid_time` `time` (zone-less time) | 3 | **25** | 4 |
| `invalid_field` position / size: `seen[].at` (exactly one position form), `seen[].size_m` (r and w/d/h together), `dynamics` (enum) | 3 (at 1, size 2) | 8 (at 3, size 3, dynamics 2) | 4 (at 1, size 3) |
| `invalid_field` in `not_seen[]` (`near`: one position form; `radius_m`/`kinds` go with near/in) | 3 | 0 | 8 |
| `duplicate_in_seen` `seen[n].id` (the same handle twice in one call; calls of 7-24 items) | 0 | 4 | 6 |
| `unknown_thing` (a handle-shaped name no thing has: `radiator-6fbc`; `different` on `new`) | 2 | 6 | 1 |
| **refused / remember calls** | **11 / 504 (2.2%)** | **43 / 1007 (4.3%)** | **23 / 985 (2.3%)** |
| excluding `invalid_time` | 8 (1.6%) | 18 (1.8%) | 19 (1.9%) |
| also refused: `recall` (what+brief/self/coverage; unknown route/id; as_of without zone) | 4 | 2 | 13 |

- **Time.** V1 passed `time` in 94% of remembers; in 24 the frame header's zone-less stamp ("2026-05-26T08:50:00.0"), refused: **8 of the
  12 first remembers** (V0 and V4: 0 of 12). V0 omits `time` in 62% of calls, V4 in 90%. V0 and V1 tool text says "when you perceived this:
  ISO 8601 with a zone ... default now"; V4's lean text drops "when you perceived this" (`s18_core_and_tools.py`).
- **Larger calls.** Remembers carry 3.3 / 7.7 / 7.3 items (28 V1 calls and 12 V4 calls had 20 or more; maximum 26 and 22; the cap of 50
  was never near). Non-time refusals by items in the call: V1 1/245 (0-4), 6/467 (5-9), 8/243 (10-19), 3/27 (20+); V4 4/230, 8/513, 6/226,
  1/12; V0 6/406, 2/95. `duplicate_in_seen` (the same handle twice in one call) appears only in calls of 7-24 items (V1 4, V4 6, V0
  0); the unknown handle-shaped names in calls of 2-13 items.
- **Lean schema.** V4 had 8 `invalid_field` refusals in `not_seen` against 0 in V1 (3 in V0), where V1's schema spells out "exactly one of
  {id} | {in, kinds?} | {near, radius_m, kinds?}" on the item and "exactly one form" on `near`; V4 keeps a shorter line on the item and
  none on `near`.
- **Repair.** The next call is an accepted remember: V0 11 of 11, V1 40 of 43, V4 23 of 23. The three V1 failures were a refusal
  followed by another (0adaf8: time, then an unknown handle; 0c18af and 2a3bdf: time, then the position form).
  (`s06_refusals.py`, `s15a_time_formats.py`, `s15b_refusal_by_size.py`)

## Q4. Instances and counting

There is no pure counting family in these 12 cases; the nearest are the list questions (`task_things` 7, `tangle_ahead` 5 a arm,
graded as sets) and the asked kinds' instance counts the reader keeps.

**Table 4.1.** The 27 answerable object questions: the store's things of the asked kind when the question was served against the oracle's
objects of that kind shown by then (kind only, not the asked colour).

| | V0 | V1 | V4 |
| --- | --- | --- | --- |
| store held a thing of the kind | 6 | 11 | 13 |
| things of the asked kinds in the store | 7 | 20 | 31 |
| shown objects of those kinds | 56 | 56 | 56 |
| matched (sum of min(stored, shown)) | 6 | 17 | 24 |
| stored equals shown | 3 | 6 | 6 |
| zero stored | 21 | 16 | 14 |
| stored above shown (extra things) | 1 | 3 | 7 |
| the 10 questions whose kind has 2+ shown objects (39 objects): things stored / matched | 2 / 2 | 11 / 10 | 17 / 16 |

**Table 4.2.** The 12 list questions per arm (7 task_things at the end, 5 tangle_ahead during), benchmark score, answer items against
the gold.

| | V0 | V1 | V4 |
| --- | --- | --- | --- |
| gold items / dont_care regions | 15 / 106 | same | same |
| answered items | 31 | 64 | 63 |
| matched to a gold item (within `match_m` 0.5 m) | 5 | 7 | 8 |
| inside a dont_care region (no cost) | 11 | 26 | 27 |
| false items | 15 | 31 | 28 |
| answer count equals the gold count | 7 of 12 | 3 of 12 | 4 of 12 |
| mean benchmark score: task_things (7) / tangle_ahead (5) / all (12) | −0.33 / −0.59 / −0.44 | −0.31 / −1.00 / −0.60 | −0.36 / −0.17 / −0.28 |
| gold items with any non-fixed thing within 0.5 m at ask time | 8 of 15 | 14 of 15 | 14 of 15 |

- **Per-instance writes give more of the right objects held, not the right count.** The agents write 4.6x the items a frame (1.7 → 8.0 and
  7.4: remembers a frame x items a remember, the reader's numbers) and the store holds the asked kinds' things 3-4x more often (20 and
  31 against 7), but list answers get twice as long (31 → 64 and 63 items) with twice the false items (15 → 31 and 28); matched gold
  items rise from 5 to 7 and 8 of 15. The scores are 12 questions each with per-question swings of 1 to 3 points (a missed critical item
  costs −3): not evidence.
- **Duplication.** Three views, none exact. (a) Against the oracle: stored above shown 1 / 3 / 7 things on the 27 questions (14%, 15%, 23% of the
  asked kinds' things). (b) Same-kind-noun neighbours within 0.4 m among non-fixed things: 7 of 218 (3%), 75 of 560 (13%), 85 of 599
  (14%) over 12 cases; the pairs read as real neighbours (photo frames on a console, figurines, dumbbells, shoes) with a few possible
  duplicates (two "cat statuette" things at the same x,y). (c) loci's own "possible same as ... never seen together" hints: 106 / 536 /
  529 distinct pairs (8.8 / 44.7 / 44.1 a case), of which the agent later wrote `same` for 4 / 1 / 1 (exact pair); it wrote 39 / 145 /
  173 `same` pairs in all. Whether the extra hints are duplicates cannot be said without identities.
  (`s07_instances.py`, `s16_hints_replies.py`)

## Q5. Re-grounding

**Table 5.1.** What happens after a compaction (Codex session logs; frames not counted).

| | V0 | V1 | V4 |
| --- | --- | --- | --- |
| compactions | 18 | 39 | 38 |
| a recall within the next 3 calls | 7 (39%) | 3 (8%) | 11 (29%) |
| first loci call after it is `remember` / `recall` / none before the next compaction | 8 / 6 / 4 | 33 / 3 / 3 | 29 / 8 / 1 |
| the first three calls are `remember`, `remember`, `remember` | 3 | 26 | 20 |
| a recall at all before the next compaction or the end | 12 | 25 | 25 |
| calls until that recall (median) | 2 | 12 | 4 |
| a question was pending at the compaction: recall within 3 / compactions | 3 / 5 | 2 / 10 | 6 / 13 |
| no question pending: recall within 3 / compactions | 4 / 13 | 1 / 29 | 5 / 25 |
| frames to the next ask (median; share with 0) | 5.5; 0 of 14 | 8; 0 of 32 | 8; 0 of 31 |

**Table 5.2.** Memory answers (71 each) with a recall in their ask window, by family.

| family (memory questions) | V0 | V1 | V4 |
| --- | --- | --- | --- |
| ego_mem (25) | 3 | 18 | 16 |
| object_where (8) / task_things (7) / closest_person (3) | 8, 7, 3 | 8, 7, 3 | 8, 7, 3 |
| clear_path (13) / approach_mem (5) / tangle_ahead (5) / open_heading (3) / way_to (2) | 1, 0, 0, 0, 0 | 2, 1, 1, 0, 1 | 2, 2, 2, 0, 2 |
| **all (71)** | **22 (31%)** | **41 (58%)** | **42 (59%)** |

- **Record first, read later.** V1's rule "after each look ... call remember" is the nearest trigger once the agent resumes: the next
  tool result is a frame, and the first loci call is a remember for 33 of the 36 V1 compactions that have one; it keeps writing for a
  median 12 calls (about 6 frames) and reads at the question. Its "when your context begins with a summary ... call recall first" is
  followed in 3 of 39 (8%, Wilson 95% 3-20%); with a question pending, 2 of 10. V4, with the same core text, 29% (17-45%); V0, whose text
  says "after your context was summarized or lost", 39% (20-61%).
- **The 58% is the ego_mem instruction.** The rise in answers after a recall (31% → 58%, 59%) is all in ego_mem (3 → 18, 16 of 25): the
  clause "before you answer about anything out of view, call recall first" is followed at question time, by `what=` (V1 24, V4 39) and
  `id=` (14, 1) first recalls. 28 of the 95 compactions fell inside an open ask (recall within 3 calls: V0 3 of 5, V1 2 of 10, V4 6 of 13);
  for the rest the next ask was at least one frame away (median 5.5, 8 and 8 frames), so the agent writes a median 8 frames before a read
  is needed.
  (`s10_reground.py`)

## Q6. Where the extra tokens go

**Table 6.1.** A case, mean over the 12 cases (session logs; `none` for scale).

| | V0 | V1 | V4 | none |
| --- | --- | --- | --- | --- |
| model requests | 142.4 | 193.6 | 194.8 | 91.7 |
| requests with more than one call | 0 | 0 | 0 | 0 |
| compactions | 1.50 | 3.25 | 3.17 | 0.75 |
| first request's input (prompt + tools + core), tokens | 4,937 | 5,044 | 4,356 | 2,911 |
| input tokens (cached) | 3.56M (3.38M) | 5.04M (4.73M) | 4.98M (4.67M) | 2.09M (1.91M) |
| output tokens (reasoning) | 35.9k (20.2k) | 85.5k (36.7k) | 74.7k (31.5k) | 12.3k (10.1k) |
| remember calls | 42.0 | 83.9 | 82.1 | 0 |
| remember: output tokens per call (reasoning / arguments) | 407 (119 / 288) | 765 (254 / 511) | 682 (225 / 457) | |
| remember arguments, characters per call (items per call) | 892 (3.3) | 1,547 (7.7) | 1,381 (7.3) | |
| remember reply, characters per call | 318 | 893 | 1,227 | |
| recall calls (reply characters) | 8.0 (15.7k) | 14.9 (29.2k) | 18.3 (43.4k) | |
| requests per stretch before a compaction; context at it; first request after | 74; 50.0k; 5.9k | 52; 50.1k; 6.0k | 54; 50.0k; 5.3k | 81; 50.1k; 3.2k |

**Table 6.2.** Re-read cost of the input tokens, million tokens a case (each token added to the context is paid once per later request of
its stretch). Differences against V0 in the last two columns; they sum to the input difference.

| source | V0 | V1 | V4 | V1 − V0 | V4 − V0 |
| --- | --- | --- | --- | --- | --- |
| prompt, tools and core, first stretch | 0.388 | 0.290 | 0.255 | −0.098 | −0.133 |
| restart after a compaction (prompt + summary) | 0.372 | 0.810 | 0.717 | +0.438 | +0.345 |
| frames (image + header) and their calls | 1.538 | 1.144 | 1.164 | −0.394 | −0.374 |
| remember: the call's own output (reasoning + arguments) | 0.668 | 1.742 | 1.532 | **+1.074** | **+0.864** |
| remember: loci's reply | 0.208 | 0.714 | 0.915 | **+0.506** | **+0.707** |
| recall: call + reply | 0.108 | 0.183 | 0.292 | +0.075 | +0.184 |
| submit_answer and other | 0.278 | 0.160 | 0.102 | −0.118 | −0.176 |
| **input tokens** | **3.560** | **5.042** | **4.977** | **+1.482** | **+1.417** |

- **Remember output is the cost.** Of the +49.5k output tokens a case in V1 (+38.8k in V4), +47.1k (+38.9k) are remember calls:
  arguments 65% and reasoning 35% of that growth (reasoning 5.0k → 21.3k, arguments 12.1k → 42.9k). Per item the arguments are cheaper
  (186 → 160 → 151 characters; descriptions 73 → 39 → 26 characters), but a frame now yields 8.0 and 7.4 items instead of 1.7. The
  per-call fields (`note` ~110, `self` 70-90, `region`, `not_seen`) stay at 265-303 characters a call. (`s19_args_by_field.py`)
- **No batching.** All 36 cases show one call per request: "in the same turn as your next action when you can" saves nothing on Codex
  luna; each remember is its own request (+42 requests a case), re-reading the whole context.
- **Replies.** Remember replies are 2.8x (V1) and 3.9x (V4) V0's. "Hints: ... possible same as ... never seen together" are 25% (V1) and
  16% (V4) of reply characters (1.7 and 1.5 hints a reply, 0.3 in V0), the same pairs repeated call after call (536 distinct pairs for 1661
  appearances in V1; the agent acted on 1); V4's "Changes:" lines are 15% (3% in V1) and its handles are longer. Hints alone are ~4.5k
  tokens added a case in V1, about 0.1M of the re-read cost.
- **Fixed prefix.** The lean schema cuts the first request from 5,044 to 4,356 tokens (−688, −14%; loci's footprint 2,133 → 1,445
  tokens, V0 2,026): about 0.13M a case, 2.7% of V4's input. V4 and V1 are otherwise the same: input −1%, output −13%, compactions equal.
- **Compactions.** The loci arms' compaction summaries are the same size in all three (~13k characters, `none` 6k) and restart at ~5.3-6.0k
  tokens. V1's context grows faster (92k tokens a case from remember calls against 23k), so a stretch is 52 requests against 74.
  (`s09_cost.py`, `s17_compaction_sizes.py`)

## Implications for round 2 (inference, not measured)

1. **Do not judge the search lever by pooled lookups.** The pre-set rule (+15 points on lookups that found a thing) was not reachable by
   search: 8 of V1's 18 and 15 of V4's 29 failures are refusals, correct negatives, phrase queries, category guesses and a filter; the
   share a better word search could reach (other-word failures) is 7 of 83 lookups in V1 and 6 of 136 in V4. A per-asked-object measure (a thing of the asked
   kind held, and a lookup that surfaced a thing at its place) separates the effects: held 6 → 11 → 13 of 27; recovered after a miss 0 →
   2 → 3 objects. Lookups per asked kind are 0.5 → 1.0 → 2.0 and mostly sweeps.
2. **The nearest-words list is cheap and works for near-words, not for meaning.** 5 of 6 right words listed (4 at rank 1) against 0 of 7
   in the first 5 for the most-used list. It cannot reach router → speaker or yoga mat → cylinder, and its recoveries did not always become
   answers (one of 3 right). Keep it (VISION §5 asks for it, it cost nothing in refusals) but expect at most +4 to +8 points of pooled
   hit rate from it, not +15.
3. **What still limits answers is capture of small, distant and brief things and large close ones.** Shown-never-recorded: plate (1,950
   px²), pickup and portable toilet 50 m away, mail pile (2 frames) and a laptop that fills up to 61% of the frame for 24 frames. V1's rule
   raised held 22% → 41%; V4 48%. These are capture misses the write rule did not remove; whether a second pass or a scale cue helps is a
   round-2 question, not a search one.
4. **Count refusals without the clock.** V1 "missed the refusal guard by 0.1 point" only because of `invalid_time`; content refusals are
   1.6 / 1.8 / 1.9%. A zone-less frame clock is a benchmark-interface fact. V4 drops `time` in 90% of calls (measured; that its lean text no longer
   says "when you perceived this" is why is inference), so its record is stamped with the wall clock: check that `as_of`, ages and
   order stay right on temporal questions before adopting that. The lean schema's `not_seen` refusals (8) suggest keeping the form-specific lines on `not_seen.near`.
5. **Drop "recall within 3 calls after a compaction" as a measure for write-first rules.** The agent reads where a question needs it (58%
   of memory answers, all of ego_mem) and has a median 8 frames before the next question; V1's 8% is the event rule winning the nearest-trigger
   contest, not a failure to read. If a hook is considered, a question-time trigger is where the read happens.
6. **Cost levers, in order of size:** fewer remember requests (one per frame, 42 extra requests a case; Codex does not batch), shorter
   reasoning per remember (254 tokens a call), shorter replies (hints once per pair or not at all: 16-25% of reply characters and the
   agent acted on 1 of 536; V4's Changes lines), then the fixed prefix (2.7%). The 50k threshold with remember calls growing the context
   by ~92k a case makes a compaction every ~52 requests; a larger window or a terse mode moves that, not the search.
7. **List questions need places, not more words.** End asks produce 67 and 94 lookups by kind word (V0 29) and 2x the answer items with 2x
   the false ones; `near=` was used 10 and 9 times in ask windows (V0 once). A read by place (what is within r of the route) is the
   shape of the question; the benchmark-specific part stays out of the core.

## Scripts and outputs

Folder: `scratchpad/luna-screen/`
(forward slashes; run from the repo with `uv run --extra e2e python -I SCRIPT`; `bash run_all.sh` re-runs everything in ~2 minutes and
writes `out/*.txt`; shared modules `common.py`, `world.py`, `sess.py`).

| step | script | what | output |
| --- | --- | --- | --- |
| 1 | `s01_asks.py` | every ask window, its questions and recalls; reproduces 37/25, 83/65, 136/107 | `out/s01_asks.txt` |
| 2 | `s02_lookups.py` | the 256 lookups replayed against the store as known at the call | `lookups.json` |
| 3 | `s03_failures.py` | context of the 59 failed lookups (asked objects, oracle instances, nearest store things, notes) | `failures.json`, `failures.txt` |
| 4 | `s04_classify.py` | causes (rules + audited verdicts `AUDIT`) | `lookup_causes.json` |
| 5 | `s05_retry.py`, `s05b_objects.py`, `s13_success.py`, `s13b_success.py`, `s14_listrank.py` | retries after a miss, per-asked-object audit, success at the object's place, rank of the right word in the list | `retries.json`, `out/s05b_objects.txt` |
| 6 | `s06_refusals.py`, `s15a_time_formats.py`, `s15b_refusal_by_size.py` | refusals by code, field, size, time format | `refusals.json` |
| 7 | `s07_instances.py`, `s16_hints_replies.py` | asked-kind instances, list questions, duplication, reply composition and hints | `list_questions.json`, `instances_summary.json` |
| 8 | `s08_parse.py`, `s09_cost.py`, `s17_compaction_sizes.py`, `s19_args_by_field.py` | session-log parse (cached), token decomposition, argument fields | `cost.json`, `sess_cache/` |
| 9 | `s10_reground.py` | post-compaction behaviour, recall before answers | `reground.json` |
| 10 | `s11_structure.py`, `s12_tables.py` | lookups per ask, relations, forms | `ask_structure.json` |
| 11 | `s18_core_and_tools.py`, `s20_appendix.py`, `s21_placeless.py`, `s22_trap_check.py` | core text and schema sizes of the frozen builds; appendix tables; placeless found things; the never-shown check | `appendix.md` |

The reader `benchmarks/analysis/stb_round.py` is imported (not changed) for the journal, reply and refusal rules.

## Appendix

Verdicts: *other word* = a store thing within 0.8 m with a plausible other kind (confident when colour, shape or wording agree); *other word?* = position only; *not recorded* = nothing there that could be it. Distances are metres from the oracle's instance. Scores are the benchmark's per-question credit.

### A. Asked objects whose question-time lookups failed (answerable object questions)

| arm | case | asked object (family) | verdict at the call | store, nearest thing(s) | a later lookup in the ask surfaced a thing at its place | answer score |
| --- | --- | --- | --- | --- | --- | --- |
| V0 | 0adaf8 | picture frame (ego_now) | not recorded | 9 instances; only coffee table, doorway, window, books within 0.8 m | no | -0.44 (offset) |
| V0 | 0b29b8 | brown bag (object_where) | not recorded | nothing within 0.8 m | no | +0.00 (unknown) |
| V0 | 0b29b8 | blue bowl (object_where) | not recorded | coffee table, rug, cushion, chair within 0.8 m; no bowl | no | +0.00 (unknown) |
| V0 | 2a3bdf | clothes pile (ego_now) | not recorded | seen in the frame being asked about (k53 only); nothing within 0.8 m | no | +0.00 (unknown) |
| V1 | 01e43d | brown bag (object_where) | other word | brown-handled-container-fbc9 'brown plastic container with white arch handle' 0.05 m | yes | +1.00 (position) |
| V1 | 0b29b8 | router (way_to) | other word? | speaker-8ece 'black speaker on console' 0.27 m; position/colour only | no | +0.00 (unknown) |
| V1 | 0b29b8 | green plate (ego_mem) | other word? | mat-918a 'green mat' 0.28 m; position/colour only (a mat, not a plate) | no | -1.00 (offset) |
| V1 | 0b29b8 | brown bag (object_where) | not recorded | photo frames, bowl, sofa, wall decoration within 0.6 m | no (false hit: the blue bowl recorded 0.37 m from the bag's place) | -0.19 (position) |
| V1 | 138174 | blue pickup (ego_mem) | not recorded | 13 frames, 5.4 m object 53 m away; nothing within 0.8 m | no | -0.02 (offset) |
| V1 | 2a3bdf | red box (object_where) | other word | red-storage-crate-b5e6 'Red crate on floor beside sofa' 0.25 m | yes | +0.65 (position) |
| V1 | 3d068a | black laptop (ego_mem) | not recorded | 24 frames; office chair, desk, wall picture, slipper within 0.5 m; no laptop | no | -0.24 (offset) |
| V4 | 01e43d | brown bag (object_where) | other word | brown-storage-basket-51b8 kinds basket, floor bin, 'brown rectangular container/bin' 0.16 m | yes | +0.00 (unknown) |
| V4 | 0b29b8 | router (way_to) | other word? | dark-floor-disc-d213 0.18 m, speaker-75ed 0.28 m; position only | no | +0.00 (unknown) |
| V4 | 0b29b8 | green plate (ego_mem) | not recorded | door, light switch, wall within 0.6 m | no | -1.00 (offset) |
| V4 | 0b29b8 | brown bag (object_where) | not recorded | decor, wall hanging, console within 0.6 m | no | +0.00 (unknown) |
| V4 | 138174 | green portable toilet (ego_mem) | not recorded | 10 frames, 2.3 m object 50 m away; nothing within 0.8 m | no | +0.00 (unknown) |
| V4 | 2a3bdf | orange bag (ego_mem) | other word | orange-storage-basket-0dc4 0.13 m | yes | +0.25 (offset) |
| V4 | 3d068a | black laptop (ego_mem) | not recorded | soft floor item, chair, footrest, pillow within 0.5 m; no laptop | no | -0.09 (offset) |
| V4 | 494174 | mail pile (ego_mem) | not recorded | 2 frames, small; nearest small dark floor item 0.24 m (not a pile) | no | +0.00 (unknown) |
| V4 | 4a34a4 | yoga mat (ego_mem) | other word? | black-double-cylinder-a9fc 0.69 m; position only | no | -0.50 (offset) |
| V4 | 4a34a4 | orange bag (object_where) | other word | k28-orange-bucket-5c4f kinds basket, bucket 0.17 m | yes | +0.69 (position) |

### B. The 59 failed question-time `what=` lookups

| arm | case | ask#n | query | extra args | cause | detail |
| --- | --- | --- | --- | --- | --- | --- |
| V0 | 01e43d | 6#1 | cable cord power strip towel floor |  | phrase (words of several kinds / a description) |  |
| V0 | 01e43d | 6#2 | black bar-shaped electronic accessory with cable loops near bookcase |  | phrase (words of several kinds / a description) |  |
| V0 | 0893a9 | 4#1 | drum pallet jack pallet stack tote |  | phrase (words of several kinds / a description) |  |
| V0 | 0adaf8 | 4#1 | hall console framed photo picture frame | brief,self | refused (invalid_recall) | brief+self |
| V0 | 0adaf8 | 4#2 | hall console picture frame |  | shown, never recorded | 9 instances; only coffee table, doorway, window, books within 0.8 m |
| V0 | 0b29b8 | 7#1 | brown bag |  | shown, never recorded | nothing within 0.8 m |
| V0 | 0b29b8 | 7#2 | blue bowl |  | shown, never recorded | coffee table, rug, cushion, chair within 0.8 m; no bowl |
| V0 | 0b29b8 | 7#3 | bag |  | shown, never recorded | nothing within 0.8 m |
| V0 | 0c18af | 6#1 | orange dumpster |  | never shown | dumpster {'color': 'orange'} |
| V0 | 0c18af | 6#3 | dumpster |  | never shown | dumpster {'color': 'orange'} |
| V0 | 2a3bdf | 7#1 | clothes pile | brief | refused (invalid_recall) | brief |
| V0 | 2a3bdf | 7#2 | clothes pile |  | shown, never recorded | seen in the frame being asked about (k53 only); nothing within 0.8 m |
| V1 | 01e43d | 6#1 | brown bag |  | recorded under another word | pet carrier / brown handled container: brown-handled-container-fbc9 'brown plastic container with white arch h |
| V1 | 01e43d | 6#2 | bag |  | recorded under another word | pet carrier / brown handled container: brown-handled-container-fbc9 'brown plastic container with white arch h |
| V1 | 01e43d | 6#5 | bag |  | recorded under another word | pet carrier / brown handled container: brown-handled-container-fbc9 'brown plastic container with white arch h |
| V1 | 01e43d | 6#6 | extension |  | category guess (shown) | extension_cord |
| V1 | 01e43d | 6#7 | power strip |  | category guess (shown) | power_strip |
| V1 | 01e43d | 6#8 | towel |  | category guess (not shown) |  |
| V1 | 0b29b8 | 3#1 | router |  | recorded under another word (position only) | speaker: speaker-8ece 'black speaker on console' 0.27 m; position/colour only |
| V1 | 0b29b8 | 5#1 | green plate |  | recorded under another word (position only) | mat: mat-918a 'green mat' 0.28 m; position/colour only (a mat, not a plate) |
| V1 | 0b29b8 | 5#2 | plate |  | recorded under another word (position only) | mat: mat-918a 'green mat' 0.28 m; position/colour only (a mat, not a plate) |
| V1 | 0b29b8 | 7#1 | brown bag |  | shown, never recorded | photo frames, bowl, sofa, wall decoration within 0.6 m |
| V1 | 0c18af | 6#1 | orange dumpster |  | never shown | dumpster {'color': 'orange'} |
| V1 | 0faea2 | 4#15 | person tote barrel container pallet jack route | brief | refused (invalid_recall) | brief |
| V1 | 138174 | 5#1 | blue pickup |  | shown, never recorded | 13 frames, 5.4 m object 53 m away; nothing within 0.8 m |
| V1 | 2a3bdf | 9#1 | blue shoes |  | never shown | shoes {'color': 'blue'} |
| V1 | 2a3bdf | 9#4 | blue drinking glass |  | never shown | glass {'color': 'blue'} |
| V1 | 2a3bdf | 9#6 | red box |  | recorded under another word | storage crate / red crate: red-storage-crate-b5e6 'Red crate on floor beside sofa' 0.25 m |
| V1 | 3d068a | 6#1 | laptop |  | shown, never recorded | 24 frames; office chair, desk, wall picture, slipper within 0.5 m; no laptop |
| V1 | 494174 | 3#1 | plunger |  | never shown | plunger {} |
| V4 | 01e43d | 6#1 | brown bag |  | recorded under another word | basket / floor bin: brown-storage-basket-51b8 kinds basket, floor bin, 'brown rectangular container/bin' 0.16  |
| V4 | 01e43d | 6#2 | bag |  | recorded under another word | basket / floor bin: brown-storage-basket-51b8 kinds basket, floor bin, 'brown rectangular container/bin' 0.16  |
| V4 | 01e43d | 6#6 | towel |  | category guess (not shown) |  |
| V4 | 01e43d | 6#7 | extension cord |  | category guess (shown) | extension_cord |
| V4 | 0893a9 | 4#2 | person | known_at | filter (known_at) | the thing was written after the known_at |
| V4 | 0b29b8 | 3#1 | router |  | recorded under another word (position only) | small object (dark floor disc) / speaker: dark-floor-disc-d213 0.18 m, speaker-75ed 0.28 m; position only |
| V4 | 0b29b8 | 5#1 | green plate | brief | refused (invalid_recall) | brief |
| V4 | 0b29b8 | 5#2 | green plate |  | shown, never recorded | door, light switch, wall within 0.6 m |
| V4 | 0b29b8 | 5#4 | plate |  | shown, never recorded | door, light switch, wall within 0.6 m |
| V4 | 0b29b8 | 6#1 | green box |  | never shown | box {'color': 'green'} |
| V4 | 0b29b8 | 7#1 | brown bag |  | shown, never recorded | decor, wall hanging, console within 0.6 m |
| V4 | 0b29b8 | 7#2 | bag |  | shown, never recorded | decor, wall hanging, console within 0.6 m |
| V4 | 0c18af | 6#1 | orange dumpster |  | never shown | dumpster {'color': 'orange'} |
| V4 | 0faea2 | 4#1 | person | brief,coverage | refused (invalid_recall) | brief+coverage |
| V4 | 0faea2 | 4#10 | red floor bin blue floor bin yellow tote barrel drum container pallet  |  | phrase (words of several kinds / a description) |  |
| V4 | 138174 | 4#1 | portable toilet | brief | refused (invalid_recall) | brief |
| V4 | 138174 | 4#2 | portable toilet |  | shown, never recorded | 10 frames, 2.3 m object 50 m away; nothing within 0.8 m |
| V4 | 2a3bdf | 5#2 | orange basket | brief | refused (invalid_recall) | brief |
| V4 | 2a3bdf | 9#1 | blue shoes |  | never shown | shoes {'color': 'blue'} |
| V4 | 2a3bdf | 9#13 | shoes red book drinking glass red box floor clutter |  | phrase (words of several kinds / a description) |  |
| V4 | 3d068a | 6#1 | laptop | brief | refused (invalid_recall) | brief |
| V4 | 3d068a | 6#2 | laptop |  | shown, never recorded | soft floor item, chair, footrest, pillow within 0.5 m; no laptop |
| V4 | 494174 | 2#1 | mail pile |  | shown, never recorded | 2 frames, small; nearest small dark floor item 0.24 m (not a pile) |
| V4 | 494174 | 2#2 | paper |  | shown, never recorded | 2 frames, small; nearest small dark floor item 0.24 m (not a pile) |
| V4 | 494174 | 3#1 | plunger |  | never shown | plunger {} |
| V4 | 4a34a4 | 4#1 | yoga mat |  | recorded under another word (position only) | black cylindrical object: black-double-cylinder-a9fc 0.69 m; position only |
| V4 | 4a34a4 | 7#1 | orange bag |  | recorded under another word | basket / orange storage basket: k28-orange-bucket-5c4f kinds basket, bucket 0.17 m |
| V4 | 4a34a4 | 7#3 | bag |  | recorded under another word | basket / orange storage basket: k28-orange-bucket-5c4f kinds basket, bucket 0.17 m |
| V4 | 572cd2 | 3#1 | person | as_of | refused (invalid_time) |  |
