# Lane R: record help and receipt, free measurement

The 84 Sonnet-medium T1 stores (copies), every record run: 3,012 runs (car 1,265, home 1,747, of which home plain 437).
Each run was re-acknowledged with today's code at its own record time (`measure.py`; `summary.md`, `per_store.md`).
Nothing paid ran: the effect of the new help on what agents write needs a paid T1 (plan §11).

## Text (characters, compact JSON, as the MCP server sends it)

| | before | after |
| --- | --- | --- |
| `EXAMPLE_TEXT` | 246 | 280 (the lamp gains `"range_m":3.1,"range_sigma_m":0.8`) |
| `FIELDS_TEXT` | 512 | 558 |
| sum | 758 | **838 (+80, budget +90)** |
| mapping server `INSTRUCTIONS` | 1,949 | **2,029** (cap 2,048) |
| mcp `claim` description | 1,467 | 1,547 |
| `next_photo` description with recall and digest help | 1,920 | 2,000 |

- `range_m`: "best-guess metres from the camera to its centre (omit only with no guess)" (was "metres from the camera to its
  centre (omit if unsure)").
- `range_sigma_m`: "one sigma: how far off your guess typically is (default 30%)" (was "one sigma of range_m (default 30%)").
- The schema's descriptions say the same. The schema's `on` text keeps "(omit if unsure)": that is about the ground, not
  the range.

## Receipt

- `kept_apart_why`, beside `kept_apart_from`, with the p the join was judged at:
  - "your p_same P does not join (a join needs more than 0.5)": the claims' combined p (`Things.explicit`, the p the join
    test uses) is not above 0.5;
  - "your p_same P is below the place's explicit_join threshold (T)";
  - "another sighting in this photo was claimed as X and fits it better" (a contested ref);
  - "loci's p 0.46 (yours 0.6) did not clear 0.5: it counted the thing as a likely fragment of another (weight 0%)": the
    tracker's recorded p for the pair (`Things.pairs`), and the twins discount when its track counted at a weight below 1
    (`Odds.twinned`, new, in `assignment.py`);
  - "kept apart by your other claims or the place's geometry" when none of these is the recorded cause.
- `unplaced`, one line on the receipt when some of its things have no placed sighting and no range: "3 of 7: add
  range_m and range_sigma_m" (N of the receipt's named things). A thing that has a range but no pose is not counted: a
  range would not place it. Rows carry no `place`. Why a box fit refused stays the unknown's
  (`triangulation.unplaced_why`, TRI1).

## Gates (3,012 runs; `summary.md`)

| Gate | Result |
| --- | --- |
| G-R1 median added <= 60 characters per photo, p95 <= 200 (both fields) | **G-R1 fails at home plain p95 (207 > 200)**; home plain median 51 passes. All stores: median 0, p95 177 (pass). Car: median 0, p95 78. Home, all loops: 51 / 207; home header 0 / 130. `kept_apart_why` alone: median 0, p95 130 over all photos (max 520); `unplaced` alone: 51 characters on the 983 photos that carry it (33%) |
| G-R2 every instruction and tool description <= 2,048 | **Pass.** Longest: mapping `INSTRUCTIONS` 2,029; `next_photo` with both helps 2,000. Every existing length test passes. Lane T1 owns the test over every order |
| G-R3 every `kept_apart_from` row gets a why | **608 of 608 get a string, 6 of them the unexplained fallback** (home). By cause: hedged 486 (80%), tracker p below 0.5 with the twins discount 114 (19%), tracker p below 0.5 without it 2, unexplained 6, contested 0, threshold 0 (no place here sets `explicit_join`). The unexplained and contested cases are a small share, so G-R3 no longer passes by construction: 8 rows have no recorded cause |

### Notes

- The earlier "too weak to hold against loci's own evidence" text (65 of the first 368 whys) named no cause the tracker
  had. Traced on car-seed4 plain, run r-1m3te72t73b8pzfcj: p_same 0.6 became the tracker's p 0.43 for the pair because the
  named track counted at weight 0.5 as a likely fragment (twins). Those rows now print that p and the discount (114 of 608).
  The test scripts it in a real place: two alike chairs, then one unlinked chair between them, then a ref to it at 0.6.
- 2,968 of 8,706 home things have no range and no place (car 204 of 1,837); 830 of 1,747 home photos carry the `unplaced`
  line. Home plain median / p95 added by form of the place information: `place: "none: <why>; <fix>"` on every row 327 / 882
  (sampled stores); `place: "none"` plus a receipt note 228 / 574; one line "N of M things have no place yet: ..." 90 / 246; the
  line as built 51 / 207. The p95 at home plain is photos with both the line and a long `kept_apart_why` (max 494). The
  growth is a symptom: it is 0 in the loops that already write ranges (header, the car).

## Not measured (needs a paid T1)

Whether the range share at home plain (19%) rises with the new help. Also unmeasured: whether agents read `unplaced` and
`kept_apart_why` (152 of 154 rechecks were ignored in the same round).
