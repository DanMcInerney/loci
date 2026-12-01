# Transcript review: Sonnet 5.5 medium round (T1 84 tapes, T2 928 calls), 30 September 2026

MISSION-TESTS.md §8, done by Opus 5.5 after the round. Paths: `t1/<pkg>/<arm>` is
`e2e/results/missions/t1-sonnet-medium/<pkg>/claude-sonnet-5-5-medium-metadata[-arm]`; call ids are folders under
`e2e/results/missions/t2-sonnet-medium/calls/` (raw results are git-ignored; a backup is in the main checkout's
`e2e/results/missions`). h+d = header+digest.

## Headline findings

1. **Most home losses are loci's data structure, not reading.** 8 of loci:plain's 26 home losses to frames are things
   with 4–9 joined sightings that box triangulation refuses ("no forward intersection … supports all linked boxes"):
   tv-9425 (4cf59105a0727075), sofa-bd04 (740e324abffec801), bed-bc42 (f99273717aae5d84). Across the 11 plain home
   stores, 157 of 462 multi-photo things are unplaced, 108 by that rule.
2. **Ranges turn splitting into lumping.** Once the agent writes ranges, loci's tracker joins its `new` writes onto
   existing things: home 113 of 742 (header) and 104 of 668 (h+d) against 19 of 856 (plain); car 33 of 136 against 4 of
   153. Lumped chairs become undercounts, which is where h+d's 0.136 confidently-wrong rate comes from.
3. **Without ranges, hedged refs split.** Refs written at p_same ≤ 0.5 are kept apart in 164 of 188 cases (home
   plain); the agent then follows each new handle (chair-d048→77ad→cff6→b916, t1/home-47333457/plain): 11 chairs for 5.
4. **The +42% home digest cost is mostly a test artefact** (below).

## T1: writing

- **Few ranges is a choice made at photo 0**, not a misunderstanding or a short run. 7 of 11 home plain sessions write
  no range at all; 2 write nearly every one (47204552: 0.99; 47334103: 0.92). The share does not drift (18% on photos
  0–4, 19% after). All 84 sessions processed all 40 photos. The record help says "range_m … (omit if unsure)", and its
  example's lamp has no range.
- **The header at home:** ranges 19% → 83% (h+d 90%; home-42899461 still 0%); `range_sigma_m` on 0 of 8,706 home
  things in every arm although the header asks for it (car: header 54%, h+d 81%); things per frame 5.2 → 4.8; refs 62%
  → 65%; distinct kinds per tape 58.6 → 51.6 (h+d 47.1); the bare kind "car" rises from 11 to 34 (h+d 45) of about 347
  car things, which loci then joins (car-seed1 header: two `new` "white car" writes joined into red-car-e250).
- **The digest was read but changed no vocabulary.** Refs to a handle the digest showed: car 98–99%, home 47% (digest)
  and 71% (h+d); without ranges its `here` line cannot list unplaced things. Labels per object 1.248 → 1.249; new things
  reusing an earlier kind 26% → 27%.
- **The home digest cost:** two tapes called `view(kind='observation')` on every photo (41 and 40 calls) after
  `claim(cursor={})` was refused ($2.57, $2.41: t1/home-42446103/digest, t1/home-42897541/digest); 4 of 11 digest tapes
  sent the claim and the acknowledgement in separate turns (82–113 API messages instead of 42–49); all 11 plain tapes
  did both in one. Among tapes that combined them: plain $1.03, header +8%, digest +9%, h+d +19%.
- **Rechecks were noticed and judged too weak to act on.** 154 shown, median p 0.64, 62 at p ≤ 0.6. Only 2
  retractions (t1/home-47204552/header), both on rows that also carried `implausible`, and both reasons quote it. The
  agent's own summary (car-seed8 header): "conflict with Loci's own geometry… left as made". Chair rechecks flip-flopped
  (chair-70d7 / chair-6590 at p 0.59, 0.56, 0.53). "Your joins stand" invites doing nothing.

## T2: loss classification

| Comparison | Data structure | Agent (tape) | Agent (answer) | Interface | Package | Near-tie (≤ 0.1) | Total |
| --- | --- | --- | --- | --- | --- | --- | --- |
| loci:plain < frames, home | 12 | 10 | 2 | 1 | 1 | 0 | 26 |
| h+d < frames, home | 6 | 11 | 0 | 1 | 1 | 2 | 21 |
| loci arms < log, car (arm × question) | 16 | 1 | 0 | 0 | 0 | 0 | 17 |

- loci:plain at home. Data structure: the 8 triangulation refusals, 2 kept-apart chains (14 and 11 chairs), one table
  size from a partial fit (fb2ecb460293c773), one sofa placed from a single far sighting (6dc4be8a59e116e4). Tape: 5
  single sightings with no range (oven, 1cdf06c81ed4331b), 5 labels or splits (the second sofa as "armchair",
  84613a66a1c858b0). Answer: 2 that bare answered right on the same store (f428b77c94df5abc). Interface: `find('shelf')`
  hits "open shelf" and hides "bookshelf" (70509d9365d78d29). Package: a fridge edge visible only at keyframe 29.
- h+d at home. Data structure: loci joined `new` chairs (bef0e2c4c2f221c3). Tape: 18 chair writes lumped into 2 handles
  (t1/home-45662924/h+d), the stool never recorded (fff7740540cfaad2), a "bin" written under the washer's handle (0.64
  m, 46d868da6dedf65a).
- Car: 12 of 16 are ground distance (3 questions × 4 arms), loci 0.6–1.3 m off where the log arm's ground-ray
  projection is closer (0.1–0.2 score each); 4 are loci joining a `new` generic "car" into another (car-seed4 header puts
  the blue car's last sighting at frame 6 instead of 4, confidently wrong: 10aba41d4af2a988).
- Header arms' confident errors: 7 of h+d's 9 confidently wrong home answers are chair undercounts with ±1 intervals;
  the answering agent reads "joined with p as low as 0.58" as "could be one chair" (0853f12ce092d745).
- Guide against bare: with the guide, the first call is the guide's call in every family; bare starts with `entities`
  (21 of 23 counts), `changes` (6 of 10 looked_back) and `rooms`. Home calls 3.79 → 3.27 is 1.16×: the 1.6× gate fails;
  the score lower bound −0.052 fails the −0.03 gate.

## Validity

- All 928 answers re-scored from the transcripts with `mission_score`: 0 mismatches.
- The floor arm's 4 heading wins are all "B. away" from a stated prior; 6 of 8 heading truths are B: a skewed family,
  not a leak.
- No truth ids, package paths or truth fields in any message or tool result. Every loci and bare answer made at least
  one loci call.

## Test defects

1. The claim tool asks for a cursor the T1 photo packets (bare order) never carry; two digest tapes then got a
   memory-first observation view (effectively recall) every photo, and home-47333898 h+d made up cursors.
2. The server instructions advertise `next_photo(record=…)`, which this arm refuses (17 of 84 tapes hit it once).
3. Whether a session combines claim and acknowledgement in one turn decides most of a tape's cost: raw cost per arm is
   not comparable.
4. The header asks for `on:"ground"` but these home packages declare no floor (24–43% of home things carry it, to no
   effect).
5. The confidently-wrong rule for last_seen ignores the keyframe floor (6 answers scoring ≥ 0.8 flagged).
6. Home "seen" means more than 20 depth points: for home-47333452's bed every arm, frames included, answered keyframe 24.
7. The unknown message says "no depth, range or position" for things triangulation refused (sofa-bd04 has 9 sightings).

## Next steps, ranked

1. Free: replay the header and h+d stores with `identity: "agent"` and rerun the one-call counts, to test whether
   loci's joins of `new` cause the undercounts and the car-seed4 capture.
2. Replace box triangulation's all-boxes rule with majority support, measured free on the plain stores.
3. Fix T1 defects 1–4, re-record the two contaminated digest tapes, and report cost with turn-batching controlled.
4. Record help: ask for a best-guess range with `range_sigma_m` instead of "omit if unsure"; the receipt says when a
   thing has no place and why a ref was kept apart.
5. Counting: find rows say that a row may hold several things or be a fragment; the guide's "count the rows" too.
6. Grader and package: defects 5–6; balance heading and looked_back truths.
