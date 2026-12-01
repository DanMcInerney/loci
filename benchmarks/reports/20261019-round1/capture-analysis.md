# Capture gap: perception, policy or vocabulary? (19 October 2026; free analysis of finished runs)

Question: when the store does not hold what a question asks about, is it because the agent **never noticed** the thing (perception),
**noticed it but did not record it as a thing** (policy), or **recorded it under another word** (vocabulary)? How much would simple,
general search changes recover? Observations come first in every section; implications are marked **Implication**.

## 0. Answer in ten lines

Observations (VSI = the 19 Oct write-fix run, 49 videos, 385 (video, asked category) units; STB = the 11 finished
SpatiotemporalBench `loci` cases):

1. VSI: **270 of 385 units (70.1%)** have a thing whose kind or name holds the category's words. Of the **115 that do not**:
   vocabulary (a synonym or related kind holds it) **41 (36%)**, policy (named in another thing's description, a note or the
   agent's own text, but no thing) **50 (43%)**, never named anywhere **24 (21%)**. As shares of all 385: 10.6% / 13.0% / 6.2%.
2. The 24 "never named" is an upper bound on perception failure: 7 of them were named by the `none` arm's text, and the context
   arm (all frames in context) counted at least one for 7 of the 12 that are counting units. A look at 2 videos shows a "never
   named" category plainly visible (ceiling lights in 10 of 32 keyframes, truth 12, never written down).
3. The agent writes its perception down: **338 of 385 (87.8%)** categories appear in its assistant text or compaction summaries
   before the questions (`none` arm 345, 89.6%; `context` arm 12, 3.1%, but it writes almost no text). Thinking blocks exist in
   every transcript and are all empty (redacted): perception that was never written is invisible here.
4. Small things are the gap: recorded as a thing for **42% of small (<50 cm) category units, 82% of medium, 77% of large**; 17 of the
   24 never-named units are small. Whole categories live inside other things' descriptions (pillow 4 of 16 recorded, window 10 of
   17, computer mouse 4 of 9; "desk with monitor, keyboard, mouse").
5. The larger shortfall is **instances, not categories**: for 145 counting questions the store holds 340 things against a truth of
   827 (41%); the agent's own answers sum to 530 (64%), `none` 576 of 812 (71%), and the `context` arm 779 (94%). The same model counts what is there when it
   looks; the store holds what it chose to write.
6. First-seen order: when all four categories of an order question are recorded (63 of 315), the store's order is right for 17,
   wrong for 27 and tied (two categories first written in one call) for 18.
7. STB: of the **41** question-time `what=` lookups that found no thing: 28 name an object the scene shows; of those 2 are recorded
   under another description, 9 appear only in a note, 2 only in the agent's compaction summary, **15 nowhere** (the other 13 are 4
   trap questions about an object never shown, 4 queries in another word than the scene's, 5 a colour word alone; see 4.1).
   Of 28 answerable object questions, a thing of the asked kind exists for 6 (21%); 21 were answered unknown.
8. A "place unknown" reply is rare: 3 of 166 final things (no `at` given); 3 of 23 `recall(id=)` replies (one thing with no `at`,
   two space handles made from region names). No position was kept in a view frame in STB (163 of 163 placed things are in the map frame).
9. Search: loci's `what=` already folds plurals, matches a word inside a multiword kind, and searches names, descriptions and
   attribute values; on a miss it prints up to 3 matching notes and the 15 most common kind words. Today it surfaces a thing of
   the category for **275 of 385 (71.4%)**; the ceiling for any word search with my synonym table is 291 (75.6%), or 311 (80.8%)
   adding related kinds. A perfect synonym search lifts the store's own answers to core questions from 14.1% to 17.0% (21% with related
   kinds) of 460, against 49.3% for the agent. A "nearest five kinds" list lists the right kind for 10 of the 16 misses that have one (today's list 7).
10. **Implication.** Mostly **policy** (what the agent chooses to write as things, and how many of each), then **vocabulary** (largest on
    trash can/bin, pillow/cushion, heater/radiator), and **perception** least on VSI but a larger share on STB, where the agent works to a
    mission and 36% of answerable object questions concern objects it never wrote down. Round-1 experiments should target the write policy
    (breadth, instances, small things as things, the common word for a kind); search changes can recover at most 4-9 points of categories and little of
    what is asked.

## 1. Data, units and method

- **VSI**: `benchmarks/results/vsi/20261019-wide3-haiku55-xhigh-writes-loci-none-context` (arms `loci`, `none`, `context`; the
  `context` arm sits beside `loop/`). Unit: **(video, category a core question asks about)**: 385 units over 49 videos (145 from
  counting questions, 240 only in order questions; 56 distinct categories). Truth: every asked category is in the video (a counting
  truth is at least 1; order questions list present categories). A replicate on the 18 Oct plug run of the same 49 videos is in
  `capture/p18/` and agrees (section 2.1).
- **The store as the questions found it**: claims written before the first question arrived (the 417 claims of later remember calls are
  excluded; places are copied before opening). Things are loci's own identity groups (`identities.build`); a "thing" here has a
  `loci.seen` claim, which leaves out the space handles that a `region` or an `in` creates (loci's `what=` counts those too: a space
  named "bed" has the kind "bed").
- **Classes** (a unit gets the first that applies): **a** a thing whose kind (any kind ever claimed) or name (before its first
  preposition, so "bed with purple blanket" is not a blanket) holds the category's words, after loci's own folding (casefold,
  singular, a word inside a multiword kind); **b1** only a synonym kind (hand-made table, `capture/synonyms.py`, written from the 56
  category names and pruned once); **b1r** only a related or broader kind (the same table; kept apart because it may be something else);
  **b2** the category (or a synonym) is in another thing's description, state, attribute or name tail; **b3** only in a note; **c** not in the store but in the agent's
  assistant text, compaction summaries or a refused remember; **d** nowhere. Mapping: vocabulary = b1 + b1r, policy = b2 + b3 + c, perception = d.
- **STB**: `benchmarks/results/stbench/20261019-c25k-haiku-xhigh/loci` (the 11 `complete` cases; the 5 that thrashed are skipped), the
  agent's Claude Code streams (all exec records, so resumed cases are whole), and release-060's oracle (`scripts/*/perception/oracle.jsonl`:
  per-frame ground-truth detections with kind, map position, extent, bbox) and `private/*/gold.jsonl`. Scene truth exists, so coverage
  is measured.
- **Rules**: no model calls, no tracked-file edits, run folders read-only (no file was changing; every folder is from 18-19 Oct).

## 2. VSI, task 1: classification

### 2.1 Classes, 385 units

| class | meaning | 19 Oct writes run | 18 Oct plug run (replicate) |
| --- | --- | --- | --- |
| a | thing of the category's own words | **270 (70.1%)** (kind 254, name only 16; 216 an exact kind string) | 254 (66.0%) |
| b1 | synonym kind (`waste bin` for trash can) | 21 (5.5%) | 25 (6.5%) |
| b1r | related kind (`bag` for backpack, `desk` for table) | 20 (5.2%) | 20 (5.2%) |
| b2 | in another thing's words only | 34 (8.8%) | 36 (9.4%) |
| b3 | only in a note | 13 (3.4%) | 17 (4.4%) |
| c | only in the agent's text before the questions | 3 (0.8%) | 4 (1.0%) |
| d | named nowhere | 24 (6.2%) | 29 (7.5%) |

Of the 115 non-(a) units (29.9%): vocabulary 41 (36%), policy 50 (43%), never named 24 (21%). Sensitivity: without the related-kind
table, b1 21, policy 60, d 34 (8.8%); with no table at all (category words only) policy 53 and d 62 (16.1%), where d then holds
vocabulary and never-named together. 22 of the 270 (a) units rest on a name only (16) or on a kind whose head noun differs (6, e.g. `table lamp` for table).

Observation: the 61% / 24% / 15% split quoted in TROUBLESHOOT.md and FINDINGS (18 Oct) is the **18 Oct** run (`vsi_misses.py` gives
236 / 92 / 57). The 19 Oct run gives **255 / 79 / 51 = 66% / 21% / 13%** by the same script.

### 2.2 Perception baseline: how often each arm names the category in its own text before the questions

Assistant text blocks plus compaction summaries (the summary is the agent's own words). Units: 385.

| arm | named | text blocks (chars) | summaries (chars) |
| --- | --- | --- | --- |
| `loci` | 338 (87.8%) | 196 (226k) | 196 (1.76M) |
| `none` | 345 (89.6%) | 347 (309k) | 196 (1.41M) |
| `context` | 12 (3.1%) | 73 (12k) | 0 |
| any arm | 354 (91.9%) | | |

- The `context` arm never compacts and writes almost no text, so its row is not a perception baseline. Its counting answers are
  (section 3.4): it counted at least one for 35 of the 40 non-(a) counting units (88%) and for 7 of the 12 (d) counting units; the 5 it missed are heater x3, washer, stool.
- The `loci` and `none` agents carry what they saw into long status reports at the forced pauses (4 a video for `loci`, 7 for `none`) and into the compaction summaries; both name 88-90% of the asked categories.
- **Thinking is unreadable**: all 2,082 (`loci`), 1,442 (`none`) and 1,204 (`context`) thinking blocks have an empty `thinking` field (signature only, 4.9 MB of it in the `loci` arm).
- Chance baseline for the "named" test: 2,217 (video, category) pairs where the category is asked of other videos but no VSI-Bench question
  of this scene names it are found in this video's store or text 24.0% of the time (533). Many of those objects are in the room, so this is an upper bound on the false-positive rate;
  against it the 91 of 115 non-(a) units named in some form (79%) is a real signal.
- Compaction summaries say it outright: 67 of 196 (34%) carry a sentence that something seen is not (yet) recorded in loci
  (a loose pattern; it includes refusals), e.g. "Not yet remembered in loci (seen in images): white spider-plant pot on the dining table; ..." (09c1414f1b, step 7).
  That sentence names the missing asked category for 15 of the 115 non-(a) units.
- After the questions the `loci` agent made 291 `recall` calls (median 4 a video): 140 `id=`, **125 `what=`** (82% found things, 12% no thing with the word list, 6% no thing with notes), 10 `in=`, 8 `brief`. That is 0.32 `what=` lookups a unit: it does not look up most categories.

### 2.3 By object size and by category

Size = median longest dimension of the category in VSI-Bench's own `object_size_estimation` answers (55 of 56 categories; `cushion` takes `pillow`'s).

| size | units | a | b1 | b1r | b2 | b3 | c | d | a share |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| small < 50 cm | 99 | 42 | 15 | 7 | 10 | 6 | 2 | 17 | **42.4%** |
| medium 50-120 cm | 148 | 122 | 2 | 3 | 13 | 5 | 1 | 2 | 82.4% |
| large > 120 cm | 138 | 106 | 4 | 10 | 11 | 2 | 0 | 5 | 76.8% |

By family: counting-asked 145 units, a 105 (72%), d 12 (8%); order-only 240 units, a 165 (69%), d 12 (5%).
Categories (units; recorded as a thing): chair 35 (35), door 26 (25), monitor 20 (18), sofa 14 (13), backpack 13 (12), bed 12 (12), lamp 10 (10),
tv 9 (9), window 17 (10), ceiling light 13 (5; d 4), **pillow 16 (4)**, **trash bin 13 (4) and trash can 5 (0)** (14 of 18 are `waste bin`, `wastebasket`, `bin`),
computer mouse 9 (4), heater 6 (0; radiators, or nothing: d 4), keyboard 8 (5). Full list: `capture/w19/out_tables.txt`.

### 2.4 A look at "never named" (visual, 2 videos, my reading of 320-px thumbnails)

- `38d58a7a31` (a classroom; ceiling light, truth 12, counted 8 by the `context` arm, 6 by the `loci` agent at question time): fluorescent ceiling
  fixtures are plainly visible in about 10 of the 32 keyframes (01, 04, 08, 15, 19, 20, 22, 25, 26, 27). The `loci` agent wrote none of them down; the `none` arm named them.
- `27dd4da69e` (kitchen and bedroom): pans are visible in keyframes 00 and 31, a red and white kettle-like object in 30; none was named. Laptop and power strip are not clearly visible at that size.
  **Observation**: what was missed in these two is attention (background infrastructure, incidental small things), not a capability limit; I did not look at the other 18 (d) units.

## 3. VSI, task 2: breadth

### 3.1 Things per remember call and per video (19 Oct run, before the questions)

- 1,331 accepted remember calls (51 refused) = 27.2 a video (15-33, for 32 keyframes). Every accepted call carries a note.
- `seen` entries per accepted call: 0: 124 (9%), 1: 170, 2: 321, 3: 305, 4: 210, 5: 106, 6 or more: 95 (**mean 2.83, median 3**). 3,767 entries: 2,134 new things, 1,633 re-sightings of a handle.
- Things in a store (after `same` merges): median 39 (21-73). **Distinct kinds** a video: median 32 (12-56); distinct head nouns median 27. Of 1,529 kind groups, 1,207 (79%) hold one thing.
- Truth categories: the core questions ask about a median 8 categories a video (3-19); every category any VSI-Bench question of the scene names (all types): median 18 (8-37).

### 3.2 Recorded categories against truth categories

- Asked categories recorded as a thing of that kind or name: **270 of 385 (70.1%)** (section 2.1; by size 2.3).
- Categories that only other question types of the scene name (534 pairs: stove, sink, towel...): 111 (20.8%) have a thing of that kind or name (no synonyms). A lower bound on what is in the room: some are not visible in the 32 keyframes and some are recorded in other words.

### 3.3 Undercounting (145 graded counting questions, 44 videos; truth sum 827)

| | equal to truth | below | above | sum | share of truth |
| --- | --- | --- | --- | --- | --- |
| **store** (things of the category) | 21 (14.5%) | 112 (77.2%) (40 with zero things) | 12 (8.3%) | 340 | 41% |
| `loci` agent's answer | 30 (20.7%) | 103 (71.0%) | 12 (8.3%) | 530 | 64% |
| `none` arm's answer (143) | 33 (23.1%) | 93 (65.0%) | 17 (11.9%) | 576 of 812 | 71% |
| `context` arm's answer | 47 (32.4%) | 56 (38.6%) | 42 (29.0%) | 779 | **94%** |

By truth: truth 2 (31 questions) store 1.45 things on average; truth 3-4 (59) 1.71 against 3.41; truth 5 or more (54) 3.57 against 10.43. The agent's answer is closer to the truth than the store in 73 questions, the store closer in 24, equal distance in 48. Among the 105 questions where the store has at least one thing the mean store/truth ratio is 0.70. Only 14 of the 112 below-truth questions have a larger number written next to the category in the agent's notes or descriptions (a group recorded as one thing is not the main cause).
The `context` arm shows the instances can be seen; the store holds what the agent chose to write.

### 3.4 Why each store answer is wrong (the probe's method on the final places; 460 core questions; store right = score of at least 0.5)

- Counting (145): store right 34 (23.4%); **undercount 61 (42.1%)**; overcount 9 (6.2%); no thing of the category 41 (28.3%: b2 11, d 11, b1 7, b3 5, a-by-name 4, b1r 3). Agent right 43 (29.7%).
- Order (315): store right 17 (5.4%; 2 of them by a tie broken by luck); **a category has no thing 252 (80.0%)**; all four categories have things in 63: right 17, order wrong 27, two categories first written in the same call (tie) 18, no time 1. Agent right 184 (58.4%).
- Even a perfect vocabulary match changes little: store answers right 65 of 460 (14.1%) with the category's own words (my emulation; the probe's 11% uses `appeared` events and kinds only), **78 (17.0%) with synonym kinds, 96 (20.9%) with related kinds**; the agent: 227 (49.3%) (`capture/w19/out_oracle_search.txt`).

## 4. SpatiotemporalBench, task 3

11 finished `loci` cases (apartment_a 5, downtown_a 4, warehouse_a 2), 74 ask groups, 82 questions (67 memory, 15 now). The question-time lookup
counts reproduce the earlier review: **56 `what=` lookups, 41 found no thing (15 of those print a matching note)**; 23 `recall(id=)` replies, 3 "place unknown".

### 4.1 The 41 failed `what=` lookups (the scene's truth from the oracle; the store as it stood at each lookup)

| class | n of 41 | note |
| --- | --- | --- |
| the asked object was never shown (trap question; unknown is the right answer) | 4 (10%) | plunger, fridge paper, blue shoes, brown sack |
| the scene's word differs from the query | 4 (10%) | weight (dumbbells), loudspeaker (speaker), vehicle, truck (pickup) |
| a colour word alone ("green", "blue", "red") | 5 (12%) | b 1, only in a note 4 |
| **the object exists, recorded under another description** | 2 (5%) | `dark object on drop pad` (a dumpster seen from above), `white flat strip under the sofa` (power strip) |
| exists, **only in a note** | 9 (22%) | router, dumbbell x2, floor lamp x2, lamp, bowl, cable, toilet |
| exists, only in the agent's compaction summary | 2 (5%) | pickup x2 |
| exists, **never recorded or named** | 15 (37%) | portable toilet x4, plate x2, bag x3, laptop, clothes, pickup, dumpster, mail, bowl |

Of the 28 lookups that name an object the scene shows: 2 other words (7%), 9 note only (32%), 2 summary only (7%), 15 never (54%). Nine of the 41 also have a
neighbour thing within 1 m of an existing object (the tv console under a router, a coffee table under a bowl): the agent recorded the furniture, not the object.
The reply on these misses: the word list was printed on 26 of 41, matching notes on 15 (up to 3, newest first; they carry no position).

### 4.2 Question level: the asked object (ego_mem, object_where, way_to: 37 questions that name a kind)

9 are trap questions (the object was never shown; mean score +0.78, the agent abstained correctly). Of the **28 answerable**, by what the store held when the question came:

| class | n of 28 | answered unknown | mean score |
| --- | --- | --- | --- |
| a thing of that kind at its true place | 4 (14%) | 0 | +0.27 |
| a thing of that kind, elsewhere or unplaced | 2 (7%) | 2 | 0.00 |
| the object under another description | 1 (4%) | 0 | +0.46 |
| only in another thing's description | 3 (11%) | 2 | +0.07 |
| only in a note | 5 (18%) | 5 | 0.00 |
| only in the agent's text (summary) | 3 (11%) | 3 | 0.00 |
| **never recorded or named** | 10 (36%) | 9 | +0.08 |

21 of 28 (75%) were answered unknown. Objects never recorded had a median largest bounding box of 82 px (of 640 x 480) in their evidence frames (recorded at their place: 153 px): visible, not tiny. In two questions (speaker and router, one console) the console's description says "with speaker, router, books and figurines on top": noticed, kept as a description of the furniture.

### 4.3 Why a place is unknown

Of 166 things in the 11 final stores, **163 are placed, all in the map frame** (the agent gives its pose with a heading in each call, so no relative position lands in a view frame) and 3 are not (rug, vehicle, street: `seen` entries with no `at`).
The 3 "place unknown" `recall(id=)` replies: `kiosk-ef17` (no `at` in its remember, given later), and `aisle-a881` and `charger-bay-829e` (space handles made from region names, "Never seen": no position by design).
Three more `what=` replies list an unplaced thing (rug, street, a hall console). Answers of unknown are therefore not a placement problem on STB.

### 4.4 Scene coverage (oracle objects shown to the agent, clustered within 0.35 m by kind and colour; 535 over 11 cases = 48.6 a case; stores hold 15.1 things a case)

| objects | n | a thing of that kind | any thing within 1 m | kind words in a note |
| --- | --- | --- | --- | --- |
| persons | 70 | 65 (93%) | 27 (39%) | 65 (93%) |
| non-person | 465 | **114 (25%)** | 221 (48%) | 211 (45%) |
| small < 0.3 m | 190 | 26 (14%) | 125 (66%) | 43 (23%) |
| medium 0.3-1 m | 104 | 28 (27%) | 48 (46%) | 46 (44%) |
| large >= 1 m | 171 | 60 (35%) | 48 (28%) | 122 (71%) |
| apartment_a / downtown_a / warehouse_a (non-person) | 337 / 65 / 63 | 72 (21%) / 16 (25%) / 26 (41%) | | |

"Within 1 m" is generous: a bookshelf counts for the books on it (66% of small objects). The "kind" column is the strict figure.

## 5. Task 4: search counterfactuals

### 5.1 What `recall(what=...)` does today (`src/loci/asking.py:134-150`, `questions.py:155-174`)

`what` splits the query into words (casefold, NFKC, singular: `benches` -> `bench`) and keeps every thing whose word set contains **all** of them. A thing's word set is every kind
ever claimed, its latest kind, its name, its handles, its **latest** description and the values of its attributes. `state` and `size` are not searched. Things found are ordered exact-kind first, then most present.
With **no thing**, it searches the agent's notes the same way (up to `NOTES_MAX` = 3, newest first, no position) and, if there are none, replies `No thing matches "x". Words in use: <noun> (n), ...` with the last
word of each kind by count, 15 at most (`WORDS_MAX`), ties alphabetical, not ordered by closeness to the query. No synonym, no edit distance, no hypernym.

### 5.2 VSI: cumulative rungs on the 385 units (a RIGHT thing = a thing of the category by its words or a synonym kind)

| rung | right thing surfaced | of the 169 units rung 0 misses |
| --- | --- | --- |
| 0 exact kind string | 216 (56.1%) | |
| 1 + plural folding, category as a word inside a multiword kind (i) | 254 (66.0%) | 38 (22.5%) |
| 1b + a kind that is part of the category's words (`mouse` for `computer mouse`) | 254 (66.0%) (+9 mentions of other things) | 38 |
| 2 + names (ii) | 270 (70.1%) | 54 (32.0%) |
| 2b + descriptions and attribute values = **loci today** | **275 (71.4%)** | 59 (34.9%) |
| 2c + states | 275 (71.4%) | 59 |
| ceiling: any word search with my synonym kinds | 291 (75.6%) | |
| ceiling: also related kinds | 311 (80.8%) | |

So (i) and (ii) are **already in loci**; the only additions I tried (a kind inside the category's words, states) surface no further right thing. Of today's 110 misses (28.6%): a note is printed for 46, the word list for 61;
**16 hold the category under a synonym kind, 20 under a related kind only, 74 (67%) hold nothing of that kind** (b2, b3, c, d: search cannot find what is not a thing).
(iii) The nearest five kinds in use (token overlap, then character similarity; no models) include the right kind for **10 of the 16** (today's 15-word list: 7), and a related kind in 8 lists.
These are upper bounds: the table is mine, "surfaced" is not "used", and the 16 are 4.2% of units. The 18 Oct run: today 259 (67.3%), 20 synonym-kind misses, nearest five 16 of 20, today's list 13 of 20.

### 5.3 STB: the 41 failed lookups

(i) A kind that is part of the query words surfaces a thing for 0 of 41. (ii) Notes are already printed for 15; states add nothing. (iii) Of the 2 objects recorded under another description,
the nearest five kinds list 1 (`white flat strip under the sofa` shares "strip"). The other 26 of the 28 existing-object misses have no thing of the object to find.

## 6. What this implies (judgement, not measurement)

- **Policy is the largest piece and is the agent's.** On VSI 43% of the uncaptured units were seen and written down in another form (a description, a note, a summary); on STB 39% of the
  answerable object questions and 9 of the 28 existing-object lookup misses. The core says to record "whatever you perceive that matters to your task", and the agent follows it: it
  writes what the mission needs and a status note, and leaves bystanders (pillows on a sofa, a mouse on a desk, ceiling lights, a bag by a console) inside bigger things' words or out. Counting adds a second policy: it records one or a few of each kind (3.57 things against a truth of 10.4 when five or more).
  Timing is a third: first-seen is the time of writing, so it is tied or late (27 wrong + 18 tied of 63 fully recorded order questions).
- **Vocabulary is second and small**: 10.6% of VSI units (trash can/bin 14 of 18, heater/radiator, pillow/cushion, desk for table), at most 5% of the STB misses. A synonym table or embedding search is bounded by 16-36 units
  (4-9 points of categories) and a perfect one moves the store's answers by 3-7 points of 460. A "nearest kinds" list on a miss is cheap and adds about 3 units; it is not worth leading with.
- **Perception is the smallest on VSI and cannot be separated from attention here.** 6.2% never named (at most), and about half of those the same model finds when asked (counting units, the `context` arm).
  The two videos I looked at show a visible category never written (attention). On STB, where the agent works to a mission, 36% of answerable object questions concern objects never written down (visible at a median 82 px); a prompt
  that asks for breadth (everything nameable, with a position, not only what the task needs) acts on perception-as-attention and write policy together, which this data cannot tell apart (thinking is redacted).
- **For round 1**: (1) target the write policy first: breadth and instances (one thing per instance, small things as things, the common word for a kind), measured on the same 49 videos and 11 cases by this script's
  classes (a rises from 70%; undercount falls from 41% of truth; small-object a share from 42%); (2) a perception-side line (name what is on the walls and ceiling, count the visible instances) belongs to the same edit; (3) leave search
  alone for now except the cheap word list change; a synonym or embedding search is the least valuable lever here. This is a change to the core text, so it is Dan's call (AGENTS.md).

## 7. Caveats and checks

- The synonym and related tables are my judgement (`capture/synonyms.py`); the strict variant (no tables) is given. Related kinds (b1r, 20 units) are the least certain (`desk` for table, `bin` for trash can).
- "Named" is a word match, so generic words (window, door, table) inflate the policy classes; the decoy test above bounds that at 24%. "Never named" misses what the thinking would have shown.
- Units are not independent (56 categories over 49 videos; the two VSI runs share the same videos and are replicates, not independent samples). STB is 11 cases and 28 answerable object questions, one model, one run; the two same-object judgements (dumpster, power strip) were adjudicated by hand.
- STB coverage by "kind" depends on the oracle's vocabulary (`pickup`, `dock_door`): 0 of 14 pickups have a thing of that kind and all 14 are named in a note; 0 of 8 dock doors, 8 of 8 in a note.
- Checks run: my emulation of loci's `what=` agrees with loci's own `questions.answer` on 371 of 385 units (in the other 14, loci also returns a space handle named for the category, such as a region "bed", which my thing list leaves out); the strict kind-match count (254) equals `vsi_misses.py` on the final place (255); the STB lookup counts (56 / 41 / 15) equal the earlier review; the VSI results hold on the 18 Oct replicate; the whole pipeline re-runs in 2 minutes (`capture/run_all.sh`).
- A seam: `benchmarks/stbench/compaction.py` and the earlier `stb_trace.py` windows miss questions delivered inside a `next_frame` result and the resumed exec records of case 127557; `capture/stb_common.py` reads the exec streams instead (all 74 ask groups map to their 82 questions).

## 8. Scripts and outputs (all under the scratchpad's `capture/`; reproduce with `sh run_all.sh` from the repo root)

`common.py`, `match.py`, `synonyms.py` (readers, matching, tables) | `vsi_dump.py` (stores, texts, remember calls) | `vsi_classify.py` (classes) | `vsi_tables.py` | `sizes.py`, `vsi_breadth.py`, `vsi_arm_counts.py`, `vsi_question_reasons.py`
| `vsi_perceivable.py`, `vsi_deferred.py`, `vsi_decoys.py`, `vsi_lookups.py` | `vsi_search.py`, `vsi_oracle_search.py` (counterfactuals) | `stb_common.py`, `stb_capture.py`, `stb_report.py` | `sheets.py` (contact sheets).
Outputs: `capture/w19/out_*.txt` (the 19 Oct run), `capture/p18/out_*.txt` (replicate), `capture/stb/out_stb.txt`, `capture/stb/stb_results.json`, per-unit `vsi_classes.json`, `vsi_search.json`.
