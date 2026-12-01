# Write signals on the real tapes

84 stores read; 0 errors.
Measured in 291 s on 6 workers.

`*` marks a thin cell: under 30 judged refs or 5 wrong ones (Haiku writes few ranges, so few of its refs are comparable or judged): its figures are not evidence.

## 1. The second opinion on refs (judged by the claimed track's end)

Gate (item 1): pooled sonnet car + home, judged by the claimed track's end: flagged <= 8.0% of comparable refs, precision >= 3x the base rate, recall >= 0.2; in each scene precision >= 2x its base rate.

| rule | flagged | precision | x base (pooled) | recall | x base car | x base home | gate |
| --- | --- | --- | --- | --- | --- | --- | --- |
| alt > 0.5 | 227 (5.4%) | 39.5% | 3.80 | 0.23 | 6.92 | 2.24 | PASS |
| alt > 0.6 | 125 (3.0%) | 44.7% | 4.31 | 0.12 | 8.25 | 1.43 | fail |
| alt > 0.7 | 82 (2.0%) | 55.6% | 5.35 | 0.07 | 9.24 | 2.39 | fail |
| alt > 0.8 | 37 (0.9%) | 50.0% | 4.81 | 0.01 | 7.70 | 3.59 | fail |
| alt > 0.9 | 25 (0.6%) | 66.7% | 6.42 | 0.01 | 15.40 | 3.59 | fail |

Lowest passing DISAGREE_P in the sweep: 0.5.

Consistency: 0 refs where the ack's flag differs from the sweep at 0.5 (DISAGREE_P at measurement was 0.5; nonzero is expected only when it is not 0.5).

| cell | refs | comparable | judged | wrong | base rate | flagged (of comparable) | precision | x base | recall | candidate right / flagged wrong |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| haiku car plain | 299 | 182 | 3 | 0 | 0.0% | 0 (0.0%) | –* | –* | –* | – |
| haiku car recall | 409 | 295 | 3 | 0 | 0.0% | 40 (13.6%) | –* | –* | –* | – |
| **haiku car all** | 708 | 477 | 6 | 0 | 0.0% | 40 (8.4%) | –* | –* | –* | – |
| haiku home plain | 527 | 232 | 20 | 4 | 20.0% | 11 (4.7%) | 100.0%* | 5.00* | 0.50* | 0/2 |
| haiku home recall | 1109 | 62 | 0 | 0 | – | 0 (0.0%) | –* | –* | –* | – |
| **haiku home all** | 1636 | 294 | 20 | 4 | 20.0% | 11 (3.7%) | 100.0%* | 5.00* | 0.50* | 0/2 |
| sonnet car plain | 366 | 345 | 305 | 21 | 6.9% | 32 (9.3%) | 47.8% | 6.95 | 0.52 | 8/11 |
| sonnet car recall | 532 | 520 | 342 | 21 | 6.1% | 33 (6.3%) | 42.3% | 6.89 | 0.52 | 9/11 |
| **sonnet car all** | 898 | 865 | 647 | 42 | 6.5% | 65 (7.5%) | 44.9% | 6.92 | 0.52 | 17/22 |
| sonnet home plain | 1539 | 1529 | 347 | 48 | 13.8% | 67 (4.4%) | 36.4% | 2.63 | 0.08 | 1/4 |
| sonnet home recall | 1795 | 1791 | 363 | 51 | 14.0% | 95 (5.3%) | 28.6% | 2.03 | 0.12 | 2/6 |
| **sonnet home all** | 3334 | 3320 | 710 | 99 | 13.9% | 162 (4.9%) | 31.2% | 2.24 | 0.10 | 3/10 |

Judged by the claim's own anchor instead (pre-fix tapes anchor refs at first sightings):

| cell | refs | comparable | judged | wrong | base rate | flagged (of comparable) | precision | x base | recall | candidate right / flagged wrong |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| haiku car plain | 299 | 182 | 0 | 0 | – | 0 (0.0%) | –* | –* | –* | – |
| haiku car recall | 409 | 295 | 5 | 0 | 0.0% | 40 (13.6%) | –* | –* | –* | – |
| **haiku car all** | 708 | 477 | 5 | 0 | 0.0% | 40 (8.4%) | –* | –* | –* | – |
| haiku home plain | 527 | 232 | 9 | 4 | 44.4% | 11 (4.7%) | 100.0%* | 2.25* | 0.50* | 0/2 |
| haiku home recall | 1109 | 62 | 0 | 0 | – | 0 (0.0%) | –* | –* | –* | – |
| **haiku home all** | 1636 | 294 | 9 | 4 | 44.4% | 11 (3.7%) | 100.0%* | 2.25* | 0.50* | 0/2 |
| sonnet car plain | 366 | 345 | 304 | 80 | 26.3% | 32 (9.3%) | 39.1% | 1.49 | 0.11 | 7/9 |
| sonnet car recall | 532 | 520 | 341 | 97 | 28.4% | 33 (6.3%) | 42.3% | 1.49 | 0.11 | 9/11 |
| **sonnet car all** | 898 | 865 | 645 | 177 | 27.4% | 65 (7.5%) | 40.8% | 1.49 | 0.11 | 16/20 |
| sonnet home plain | 1539 | 1529 | 284 | 68 | 23.9% | 67 (4.4%) | 25.0% | 1.04 | 0.04 | 1/3 |
| sonnet home recall | 1795 | 1791 | 287 | 73 | 25.4% | 95 (5.3%) | 66.7% | 2.62 | 0.14 | 2/10 |
| **sonnet home all** | 3334 | 3320 | 571 | 141 | 24.7% | 162 (4.9%) | 48.1% | 1.95 | 0.09 | 3/13 |

Truth matched at IoU 0.3 instead of 0.5 (end judgement):

| cell | refs | comparable | judged | wrong | base rate | flagged (of comparable) | precision | x base | recall | candidate right / flagged wrong |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| haiku car plain | 299 | 182 | 25 | 2 | 8.0% | 0 (0.0%) | –* | –* | 0.00* | – |
| haiku car recall | 409 | 295 | 20 | 2 | 10.0% | 40 (13.6%) | –* | –* | 0.00* | – |
| **haiku car all** | 708 | 477 | 45 | 4 | 8.9% | 40 (8.4%) | –* | –* | 0.00* | – |
| haiku home plain | 527 | 232 | 70 | 24 | 34.3% | 11 (4.7%) | 75.0% | 2.19 | 0.12 | 1/3 |
| haiku home recall | 1109 | 62 | 2 | 0 | 0.0% | 0 (0.0%) | –* | –* | –* | – |
| **haiku home all** | 1636 | 294 | 72 | 24 | 33.3% | 11 (3.7%) | 75.0% | 2.25 | 0.12 | 1/3 |
| sonnet car plain | 366 | 345 | 307 | 21 | 6.8% | 32 (9.3%) | 45.8% | 6.70 | 0.52 | 8/11 |
| sonnet car recall | 532 | 520 | 345 | 21 | 6.1% | 33 (6.3%) | 42.3% | 6.95 | 0.52 | 9/11 |
| **sonnet car all** | 898 | 865 | 652 | 42 | 6.4% | 65 (7.5%) | 44.0% | 6.83 | 0.52 | 17/22 |
| sonnet home plain | 1539 | 1529 | 451 | 85 | 18.8% | 67 (4.4%) | 50.0% | 2.65 | 0.08 | 1/7 |
| sonnet home recall | 1795 | 1791 | 478 | 91 | 19.0% | 95 (5.3%) | 35.5% | 1.86 | 0.12 | 3/11 |
| **sonnet home all** | 3334 | 3320 | 929 | 176 | 18.9% | 162 (4.9%) | 40.0% | 2.11 | 0.10 | 4/18 |

Threshold sweep, all loops of a model and scene pooled:

| model | scene | rule | flagged | precision | recall |
| --- | --- | --- | --- | --- | --- |
| haiku | car | alt > 0.5 | 40 (8.4%) | –* | –* |
| haiku | car | alt > 0.6 | 34 (7.1%) | –* | –* |
| haiku | car | alt > 0.7 | 31 (6.5%) | –* | –* |
| haiku | car | alt > 0.8 | 26 (5.5%) | –* | –* |
| haiku | car | alt > 0.9 | 19 (4.0%) | –* | –* |
| haiku | car | ref_p < 0.1 | 31 (6.5%) | –* | –* |
| haiku | car | ref_p < 0.2 | 34 (7.1%) | –* | –* |
| haiku | car | ref_p < 0.3 | 39 (8.2%) | –* | –* |
| haiku | car | ref_p < 0.5 | 53 (11.1%) | –* | –* |
| haiku | home | alt > 0.5 | 11 (3.7%) | 100.0%* | 0.50* |
| haiku | home | alt > 0.6 | 7 (2.4%) | –* | 0.00* |
| haiku | home | alt > 0.7 | 5 (1.7%) | –* | 0.00* |
| haiku | home | alt > 0.8 | 4 (1.4%) | –* | 0.00* |
| haiku | home | alt > 0.9 | 1 (0.3%) | –* | 0.00* |
| haiku | home | ref_p < 0.1 | 14 (4.8%) | –* | 0.00* |
| haiku | home | ref_p < 0.2 | 18 (6.1%) | –* | 0.00* |
| haiku | home | ref_p < 0.3 | 24 (8.2%) | –* | 0.00* |
| haiku | home | ref_p < 0.5 | 31 (10.5%) | 100.0%* | 0.50* |
| sonnet | car | alt > 0.5 | 65 (7.5%) | 44.9% | 0.52 |
| sonnet | car | alt > 0.6 | 36 (4.2%) | 53.6% | 0.36 |
| sonnet | car | alt > 0.7 | 20 (2.3%) | 60.0% | 0.21 |
| sonnet | car | alt > 0.8 | 3 (0.3%) | 50.0% | 0.02 |
| sonnet | car | alt > 0.9 | 1 (0.1%) | 100.0% | 0.02 |
| sonnet | car | ref_p < 0.1 | 22 (2.5%) | 75.0% | 0.29 |
| sonnet | car | ref_p < 0.2 | 37 (4.3%) | 63.3% | 0.45 |
| sonnet | car | ref_p < 0.3 | 78 (9.0%) | 37.9% | 0.52 |
| sonnet | car | ref_p < 0.5 | 162 (18.7%) | 31.3% | 0.74 |
| sonnet | home | alt > 0.5 | 162 (4.9%) | 31.2% | 0.10 |
| sonnet | home | alt > 0.6 | 89 (2.7%) | 20.0% | 0.02 |
| sonnet | home | alt > 0.7 | 62 (1.9%) | 33.3% | 0.01 |
| sonnet | home | alt > 0.8 | 34 (1.0%) | 50.0% | 0.01 |
| sonnet | home | alt > 0.9 | 24 (0.7%) | 50.0% | 0.01 |
| sonnet | home | ref_p < 0.1 | 84 (2.5%) | 57.1% | 0.04 |
| sonnet | home | ref_p < 0.2 | 113 (3.4%) | 70.0% | 0.07 |
| sonnet | home | ref_p < 0.3 | 151 (4.5%) | 66.7% | 0.10 |
| sonnet | home | ref_p < 0.5 | 262 (7.9%) | 56.1% | 0.23 |

## 2. The vocabulary before the write (drift)

Gate (item 2): the digest holds the earlier word for >= 60.0% of sonnet home drift events (words line or `here` handle), with the words line <= 45 tokens at the median. Measured: 65.0% of 123 events (words line alone 46.3%, `here` handles alone 42.3%; the same top 12 with ties alphabetical, alone 32.5%, with `here` 60.2%), words line median 44.00 tokens: **PASS**.

| cell | matched with earlier words | drift events | of them new to the store | in the words line (top 12 by things, ties latest seen) | in a `here` handle | either | either, 20 words | top 12, ties alphabetical | that or `here` | words line tokens (median) | ties-alphabetical line tokens (median) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| haiku car plain | 51 | 1 | 0 | 100.0% | 0.0% | 100.0% | 100.0% | 100.0% | 100.0% | 9.00 | 9.00 |
| haiku car recall | 21 | 0 | 0 | – | – | – | – | – | – | 8.00 | 8.00 |
| **haiku car all** | 72 | 1 | 0 | 100.0% | 0.0% | 100.0% | 100.0% | 100.0% | 100.0% | 9.00 | 9.00 |
| haiku home plain | 61 | 19 | 2 | 78.9% | 52.6% | 84.2% | 89.5% | 47.4% | 68.4% | 37.00 | 37.00 |
| haiku home recall | 26 | 10 | 1 | 50.0% | 40.0% | 70.0% | 80.0% | 50.0% | 80.0% | 37.00 | 37.00 |
| **haiku home all** | 87 | 29 | 3 | 69.0% | 48.3% | 79.3% | 86.2% | 48.3% | 72.4% | 37.00 | 37.00 |
| sonnet car plain | 355 | 4 | 3 | 100.0% | 75.0% | 100.0% | 100.0% | 100.0% | 100.0% | 14.00 | 14.00 |
| sonnet car recall | 363 | 8 | 7 | 100.0% | 62.5% | 100.0% | 100.0% | 100.0% | 100.0% | 16.00 | 16.00 |
| **sonnet car all** | 718 | 12 | 10 | 100.0% | 66.7% | 100.0% | 100.0% | 100.0% | 100.0% | 15.00 | 15.00 |
| sonnet home plain | 445 | 59 | 31 | 47.5% | 45.8% | 67.8% | 79.7% | 30.5% | 64.4% | 43.00 | 43.00 |
| sonnet home recall | 461 | 64 | 38 | 45.3% | 39.1% | 62.5% | 76.6% | 34.4% | 56.2% | 44.00 | 44.00 |
| **sonnet home all** | 906 | 123 | 69 | 46.3% | 42.3% | 65.0% | 78.0% | 32.5% | 60.2% | 44.00 | 43.00 |

Words-line variants (a: the digest's own; b: top 12 by things carrying, singletons too, ties alphabetical; c: top 12 by things carrying, ties by latest sighting (the digest's own line); d: the 12 words of the most recently seen things; e: top 8 by things carrying, ties by latest sighting):

| cell | variant | drift events | words line | + `here` | line tokens median | line p90 | digest median (cell) | digest median (pooled) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| sonnet home | a | 123 | 46.3% | 65.0% | 44.0 | 47 | 122.0 | 83.0 |
| sonnet home | b | 123 | 32.5% | 60.2% | 43.0 | 47 | 121.0 | 83.0 |
| sonnet home | c | 123 | 46.3% | 65.0% | 44.0 | 47 | 122.0 | 83.0 |
| sonnet home | d | 123 | 50.4% | 69.9% | 45.0 | 51 | 123.0 | 83.0 |
| sonnet home | e | 123 | 30.9% | 54.5% | 30.0 | 33 | 108.0 | 78.0 |
| sonnet home recall | a | 64 | 45.3% | 62.5% | 44.0 | 48 | 122.5 | 83.0 |
| sonnet home recall | b | 64 | 34.4% | 56.2% | 44.0 | 47 | 122.5 | 83.0 |
| sonnet home recall | c | 64 | 45.3% | 62.5% | 44.0 | 48 | 122.5 | 83.0 |
| sonnet home recall | d | 64 | 46.9% | 65.6% | 45.0 | 51 | 124.0 | 83.0 |
| sonnet home recall | e | 64 | 28.1% | 48.4% | 31.0 | 33 | 108.0 | 78.0 |
| haiku home | a | 29 | 69.0% | 79.3% | 37.0 | 48 | 101.0 | 83.0 |
| haiku home | b | 29 | 48.3% | 72.4% | 37.0 | 45 | 101.0 | 83.0 |
| haiku home | c | 29 | 69.0% | 79.3% | 37.0 | 48 | 101.0 | 83.0 |
| haiku home | d | 29 | 75.9% | 82.8% | 37.5 | 49 | 102.0 | 83.0 |
| haiku home | e | 29 | 58.6% | 79.3% | 26.0 | 33 | 90.0 | 78.0 |
| sonnet car | a | 12 | 100.0% | 100.0% | 15.0 | 23 | 66.0 | 83.0 |
| sonnet car | b | 12 | 100.0% | 100.0% | 15.0 | 23 | 66.0 | 83.0 |
| sonnet car | c | 12 | 100.0% | 100.0% | 15.0 | 23 | 66.0 | 83.0 |
| sonnet car | d | 12 | 100.0% | 100.0% | 15.0 | 23 | 66.0 | 83.0 |
| sonnet car | e | 12 | 100.0% | 100.0% | 15.0 | 23 | 66.0 | 78.0 |
| haiku car | a | 1 | 100.0% | 100.0% | 9.0 | 19 | 53.0 | 83.0 |
| haiku car | b | 1 | 100.0% | 100.0% | 9.0 | 19 | 53.0 | 83.0 |
| haiku car | c | 1 | 100.0% | 100.0% | 9.0 | 19 | 53.0 | 83.0 |
| haiku car | d | 1 | 100.0% | 100.0% | 9.0 | 19 | 53.0 | 83.0 |
| haiku car | e | 1 | 100.0% | 100.0% | 9.0 | 19 | 53.0 | 78.0 |

## 3. What each arm adds to a packet

Tokens are characters over 4, and a crop is w*h/750; both are estimates.

| cell | photos | digest median | digest max | over 150 | words line median | recall text+crops median | digest / recall median | digest <= recall/3 (recall holds things) | header max | target on elsewhere |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| haiku car plain | 400 | 53.0 | 95 | 0 | 9.0 | 26.0 | 0.36 | 38/83 | 61 | 111/120 |
| haiku car recall | 400 | 56.0 | 98 | 0 | 8.0 | 26.0 | 0.42 | 30/99 | 61 | 47/66 |
| **haiku car all** | 800 | 53.0 | 98 | 0 | 9.0 | 26.0 | 0.38 | 68/182 | 61 | 158/186 |
| haiku home plain | 440 | 103.0 | 139 | 0 | 37.0 | 431.5 | 0.24 | 405/414 | 69 | – |
| haiku home recall | 440 | 100.0 | 142 | 0 | 37.0 | 373.0 | 0.28 | 325/400 | 69 | – |
| **haiku home all** | 880 | 101.0 | 142 | 0 | 37.0 | 399.0 | 0.25 | 730/814 | 69 | – |
| sonnet car plain | 400 | 66.0 | 101 | 0 | 14.0 | 132.0 | 0.34 | 131/279 | 61 | 77/138 |
| sonnet car recall | 400 | 66.0 | 112 | 0 | 16.0 | 141.0 | 0.34 | 136/286 | 61 | 84/138 |
| **sonnet car all** | 800 | 66.0 | 112 | 0 | 15.0 | 137.5 | 0.34 | 267/565 | 61 | 161/276 |
| sonnet home plain | 440 | 121.0 | 143 | 0 | 43.0 | 537.0 | 0.21 | 427/428 | 69 | – |
| sonnet home recall | 440 | 122.5 | 143 | 0 | 44.0 | 559.5 | 0.2 | 428/429 | 69 | – |
| **sonnet home all** | 880 | 122.0 | 143 | 0 | 44.0 | 547.5 | 0.21 | 855/857 | 69 | – |

Gate (item 3): digest <= 150 tokens on every photo (worst 143: **PASS**); median <= 110 (pooled 83.0; in every cell: highest 122.5, sonnet home recall: **FAIL**); header <= 70 tokens (worst 69: **PASS**); the digest at most a third of recall (text and crops) on sonnet home photos where recall holds a thing: 855/857 (**FAIL**: every photo must).

