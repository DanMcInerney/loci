# Lane ID: the decision

The gates are `registered.md`'s, applied verbatim (`gates.md` has every cell; `gates.py` computes them from the rows).

| rule | G-ID1 no harm | G-ID2 no new confident errors | G-ID3 the capture | G-ID4 T0 sanity | replaces `loci` |
| --- | --- | --- | --- | --- | --- |
| `words` | **FAIL** (two cells) | pass | pass | pass | **no** |
| `agent` | **FAIL** (five cells) | pass (fails without lane C's count block) | pass | **FAIL** | no |

**The default stays `loci`.** `words` stays available as `resolver.identity: "words"`, `mission_t0 --identity words` and
`mission_counterfactual run --identity words`.

## Why `words` fails

G-ID1 asks every one of six cells for a mean of at least -0.005 and a lower 90% bound of at least -0.03. `words`' means
are all within -0.002 to +0.013, but two Sonnet car cells have lower bounds below -0.03:

| cell | words - loci | 90% interval | verdict |
| --- | --- | --- | --- |
| Sonnet medium, car | +0.001 | [-0.044, +0.041], w17/l13 | lower bound fails |
| Sonnet-high v3, car | -0.000 | [-0.0301, +0.024], w9/l9 | lower bound fails by 0.0001 |
| the other four cells | -0.002 to +0.013 | lower bounds -0.007 to +0.001 and -0.005 | pass |

Both are the car count family: 10 flights, so a wide interval, and a handful of questions that flip either way.

- Car count, all three store sets: words - loci -0.023, w17/l22.
- car-seed9 (medium, all four loops) is 12 of the lost answers (counts 1 -> 2 and 2 -> 3, 1.0 -> 0.0). `join_signals` shows
  loci joining the blue car's `new` writes there to a thing called "car", which truth says is another car (wrong x4):
  loci's answer was right with a wrong join in it, and `words` removes the join. Read it as compensating errors, not as a
  mechanism proved on the oracle's colour rule.
- The same rule wins elsewhere: car-seed1 counts (0.0 to 0.5 -> 1.0 in three medium loops and the v3 recall loop), car-seed6
  and car-seed2 counts in v3, car-seed4 C2 and C2b last_seen.

So the failure is the interval's width on ten flights and compensating errors in loci's favour, not a mean loss. The gate
is the gate: a rule that is correct only because its competitor's wrong join happened to cancel is not adopted on a
wide-interval pass, and the registered threshold was not relaxed after seeing the numbers.

## What passes, and what the hypothesis reads as

- **The capture is removed** (G-ID3): car-seed4 header C2 and C2b last_seen 0.0 -> 1.0 under `words` and under `agent`,
  ground distance 0.0 -> 0.7, looked_back 0.0 -> 1.0. The pooled car last_seen + looked_back + ground distance is
  +0.011 [+0.000, +0.032], w6/l0, for both. Loci's joins do cause the capture (the review's hypothesis).
- **No new confident errors under `words`** (G-ID2): car 0.043 -> 0.042, home 0.042 -> 0.041 with the count block (0.090 ->
  0.093 and 0.098 -> 0.098 without it).
- **T0** (G-ID4) under `words`: car +0.010, +0.017, +0.000, +0.035 (ideal, miss, drift, all), home +0.000, +0.000, +0.000,
  +0.001; no family below -0.003. Under `agent` home `all` is -0.026 and its count family -0.267.
- **`agent` is the trade the prototype found**: pooled car count -0.183 (w10/l66), home room size -0.069 (w2/l24), car
  -0.038 and -0.062 and -0.022 in the three car cells, home -0.022 and -0.018 in the v3 cells. The lumps it removes become
  splits.
- **The chair undercounts are a counting problem, not an identity default**: the one-call chair counts under `words` are
  +0.017 at home (w7/l4) and `agent` is -0.048 (w9/l14). With lane C's count block the count families' confidently-wrong
  rate and coverage are the same under all three identities (car 0.132 / 0.868 covered, home count 0.132 / 0.787, vsi
  counting 0.350 / 0.615), because the bounds are built from co-visibility and loci's own joins, which move with the
  identity exactly as the count does. The score of the point count differs (car 0.701 / 0.678 / 0.517), the honesty of the
  answer does not.

## Loci's joins of the agent's `new` writes (join_signals, diagnostic only)

Judged by the truth of both sightings (IoU 0.3); most of Haiku's boxes match no object, so they are `unmatched`.

| stores | right | wrong | precision |
| --- | --- | --- | --- |
| v3 car (Haiku + Sonnet high) | 27 | 9 | 0.75 (p at least 0.8: 7 right, 0 wrong) |
| v3 home | 40 | 71 | 0.36 (p below 0.95: 13 right, 62 wrong; p at least 0.95: 27 right, 9 wrong) |
| medium car | 17 | 13 | 0.57 |
| medium home | 21 | 60 | 0.26 (p at least 0.95: 14 right, 16 wrong) |

At home loci's helper is wrong about twice as often as right, and a high p is the only thing that separates them. On the
car it is right more than it is wrong, mostly at p at least 0.8, and it re-joins parked cars the agent wrote `new`. That
is the planning table reproduced on held-out stores, and why neither "never join" (`agent`) nor "join only the same word"
(`words`) is a free win: each trades the same lumps for splits, in a different place.

## Code the numbers came from

- Counterfactual (`lanes id2`): this branch at merge 0c49808 (the integrated branch at 39fa50b, lane C's count block and
  lane T1 merged, plus `words` as of fd7936d). The scores are identical in all runs, with and without the count block
  (C1's oracle only, fe90601: `gates-before-count-block.md`); only the confidently-wrong flags move.
- T0 (`t0.md`): run before the merge, on C1's oracle only (fe90601), one code state per identity set: the `loci` run
  spanned fd7936d (a refactor that computes the word mask only under `words`; behaviour identical, a numpy no-op for
  `loci`), `words` and `agent` ran after it. Lane C's count block changes T0's count answers, not the other families.
  Re-run T0 `ideal,all` on the integrated branch to refresh.
- Noise: the Sonnet-high v3 car cell misses its bound by 0.0001 (lower 90% bound -0.0301 against -0.03) with a fixed
  bootstrap seed; that is noise level, and the Sonnet medium car cell (-0.044) is the clear miss. The gate was applied as
  registered.
- Held-out stores: `scratchpad/stores` (84 v3 tapes, Haiku and Sonnet high, plain and recall) and `stores-medium` (84 Sonnet
  medium tapes), copied; read-only.
