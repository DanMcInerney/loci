# Tape cost by arm, turn batching controlled

84 tapes from `e2e/results/missions/t1-sonnet-medium`.
combined = more than half the photos' write and acknowledgement in one assistant message; split = the rest; contaminated = a claim refused for its cursor and then 10 or more observation views (overall only). Intervals: 90%, resampling whole packages; `+x%` is against plain's combined tapes.

## all

### Dollars per tape

| arm | overall | combined only | split only |
| --- | --- | --- | --- |
| plain | n=21 1.03 [0.98, 1.08] | n=17 0.98 [0.94, 1.01] | n=4 1.28 [1.27, 1.29] |
| header | n=21 1.09 [1.02, 1.17] | n=16 0.99 [0.95, 1.04]; +2% [-2%, +5%] | n=5 1.41 [1.30, 1.53] |
| digest | n=21 1.25 [1.09, 1.43] | n=15 1.02 [0.98, 1.07]; +5% [+1%, +8%] | n=4 1.47 [1.36, 1.58] |
| header+digest | n=21 1.22 [1.13, 1.31] | n=15 1.08 [1.03, 1.15]; +11% [+6%, +16%] | n=6 1.57 [1.48, 1.66] |

### API messages per tape

| arm | overall | combined only | split only |
| --- | --- | --- | --- |
| plain | n=21 51.8 [46.7, 57.6] | n=17 44.8 [43.4, 46.4] | n=4 81.8 [81.5, 82.0] |
| header | n=21 52.0 [47.2, 57.2] | n=16 44.8 [43.6, 46.2]; +0% [-4%, +4%] | n=5 75.0 [68.4, 81.6] |
| digest | n=21 56.8 [49.4, 65.0] | n=15 44.2 [43.5, 45.0]; -1% [-6%, +3%] | n=4 82.0 [82.0, 82.0] |
| header+digest | n=21 55.2 [49.5, 61.1] | n=15 45.3 [44.1, 46.7]; +1% [-4%, +6%] | n=6 80.0 [74.5, 83.0] |

### Tool calls per photo

| arm | overall | combined only | split only |
| --- | --- | --- | --- |
| plain | n=21 2.03 [2.03, 2.04] | n=17 2.03 [2.03, 2.03] | n=4 2.04 [2.02, 2.05] |
| header | n=21 2.03 [2.03, 2.04] | n=16 2.03 [2.03, 2.04] | n=5 2.04 [2.02, 2.06] |
| digest | n=21 2.13 [2.03, 2.24] | n=15 2.03 [2.03, 2.04] | n=4 2.02 [2.02, 2.02] |
| header+digest | n=21 2.05 [2.04, 2.07] | n=15 2.05 [2.03, 2.07] | n=6 2.06 [2.04, 2.08] |

### Input tokens per tape (millions)

| arm | overall | combined only | split only |
| --- | --- | --- | --- |
| plain | n=21 2.64 [2.38, 2.93] | n=17 2.29 [2.21, 2.40] | n=4 4.12 [4.09, 4.15] |
| header | n=21 2.79 [2.51, 3.12] | n=16 2.37 [2.29, 2.47]; +3% [-1%, +8%] | n=5 4.14 [3.57, 4.65] |
| digest | n=21 3.38 [2.78, 4.05] | n=15 2.43 [2.37, 2.51]; +6% [+0%, +11%] | n=4 4.66 [4.39, 4.91] |
| header+digest | n=21 3.24 [2.86, 3.64] | n=15 2.59 [2.48, 2.72]; +13% [+7%, +19%] | n=6 4.86 [4.57, 5.16] |

### Dollars, threshold-free fit (contaminated tapes out)

| term | estimate |
| --- | --- |
| header, against plain with no split photos | +6.2% [+3.4%, +8.4%] |
| digest, against plain with no split photos | +9.4% [+7.2%, +11.2%] |
| header+digest, against plain with no split photos | +17.2% [+14.2%, +20.0%] |
| every photo split, dollars per tape | +0.47 [+0.41, +0.54] |

## car

### Dollars per tape

| arm | overall | combined only | split only |
| --- | --- | --- | --- |
| plain | n=10 1.04 [0.94, 1.14] | n=6 0.88 [0.86, 0.90] | n=4 1.28 [1.27, 1.29] |
| header | n=10 0.92 [0.91, 0.94] | n=10 0.92 [0.91, 0.94]; +4% [+2%, +6%] | - |
| digest | n=10 1.02 [0.93, 1.10] | n=8 0.93 [0.92, 0.95]; +6% [+3%, +8%] | n=2 1.35 [1.33, 1.37] |
| header+digest | n=10 1.05 [0.96, 1.15] | n=8 0.96 [0.95, 0.97]; +9% [+7%, +11%] | n=2 1.40 [1.37, 1.44] |

### API messages per tape

| arm | overall | combined only | split only |
| --- | --- | --- | --- |
| plain | n=10 60.0 [51.4, 70.0] | n=6 45.5 [43.7, 48.3] | n=4 81.8 [81.5, 82.0] |
| header | n=10 44.4 [43.3, 45.6] | n=10 44.4 [43.3, 45.6]; -2% [-7%, +2%] | - |
| digest | n=10 51.6 [43.9, 59.4] | n=8 44.0 [43.2, 44.8]; -3% [-9%, +2%] | n=2 82.0 [82.0, 82.0] |
| header+digest | n=10 51.8 [43.9, 60.0] | n=8 44.0 [42.9, 45.4]; -3% [-9%, +2%] | n=2 83.0 [83.0, 83.0] |

### Tool calls per photo

| arm | overall | combined only | split only |
| --- | --- | --- | --- |
| plain | n=10 2.03 [2.02, 2.04] | n=6 2.03 [2.02, 2.04] | n=4 2.04 [2.02, 2.05] |
| header | n=10 2.03 [2.02, 2.03] | n=10 2.03 [2.02, 2.03] | - |
| digest | n=10 2.03 [2.03, 2.04] | n=8 2.03 [2.03, 2.04] | n=2 2.02 [2.02, 2.02] |
| header+digest | n=10 2.03 [2.02, 2.03] | n=8 2.02 [2.02, 2.02] | n=2 2.05 [2.05, 2.05] |

### Input tokens per tape (millions)

| arm | overall | combined only | split only |
| --- | --- | --- | --- |
| plain | n=10 2.95 [2.52, 3.50] | n=6 2.16 [2.11, 2.23] | n=4 4.12 [4.09, 4.15] |
| header | n=10 2.26 [2.23, 2.28] | n=10 2.26 [2.23, 2.28]; +4% [+1%, +7%] | - |
| digest | n=10 2.71 [2.29, 3.13] | n=8 2.30 [2.26, 2.34]; +6% [+2%, +10%] | n=2 4.36 [4.31, 4.41] |
| header+digest | n=10 2.80 [2.36, 3.25] | n=8 2.36 [2.34, 2.38]; +9% [+5%, +12%] | n=2 4.56 [4.45, 4.67] |

### Dollars, threshold-free fit (contaminated tapes out)

| term | estimate |
| --- | --- |
| header, against plain with no split photos | +6.1% [+4.1%, +8.5%] |
| digest, against plain with no split photos | +8.6% [+6.6%, +11.2%] |
| header+digest, against plain with no split photos | +12.1% [+10.0%, +14.6%] |
| every photo split, dollars per tape | +0.43 [+0.41, +0.46] |

## home

### Dollars per tape

| arm | overall | combined only | split only |
| --- | --- | --- | --- |
| plain | n=11 1.03 [0.99, 1.06] | n=11 1.03 [0.99, 1.06] | - |
| header | n=11 1.25 [1.15, 1.35] | n=6 1.11 [1.06, 1.16]; +8% [+4%, +12%] | n=5 1.41 [1.30, 1.53] |
| digest | n=11 1.46 [1.22, 1.73] | n=7 1.12 [1.10, 1.14]; +9% [+6%, +13%] | n=2 1.59 [1.54, 1.65] |
| header+digest | n=11 1.38 [1.27, 1.48] | n=7 1.22 [1.17, 1.27]; +19% [+13%, +25%] | n=4 1.65 [1.57, 1.73] |

### API messages per tape

| arm | overall | combined only | split only |
| --- | --- | --- | --- |
| plain | n=11 44.4 [42.8, 46.5] | n=11 44.4 [42.8, 46.5] | - |
| header | n=11 58.9 [51.3, 67.3] | n=6 45.5 [43.0, 48.5]; +3% [-5%, +10%] | n=5 75.0 [68.4, 81.6] |
| digest | n=11 61.5 [50.5, 73.7] | n=7 44.4 [43.1, 45.9]; +0% [-6%, +5%] | n=2 82.0 [82.0, 82.0] |
| header+digest | n=11 58.4 [50.9, 66.1] | n=7 46.9 [44.9, 48.7]; +6% [-2%, +13%] | n=4 78.5 [70.2, 83.0] |

### Tool calls per photo

| arm | overall | combined only | split only |
| --- | --- | --- | --- |
| plain | n=11 2.03 [2.02, 2.03] | n=11 2.03 [2.02, 2.03] | - |
| header | n=11 2.04 [2.03, 2.05] | n=6 2.03 [2.02, 2.04] | n=5 2.04 [2.02, 2.06] |
| digest | n=11 2.22 [2.03, 2.43] | n=7 2.03 [2.02, 2.04] | n=2 2.02 [2.02, 2.02] |
| header+digest | n=11 2.07 [2.05, 2.10] | n=7 2.07 [2.05, 2.11] | n=4 2.06 [2.04, 2.10] |

### Input tokens per tape (millions)

| arm | overall | combined only | split only |
| --- | --- | --- | --- |
| plain | n=11 2.37 [2.26, 2.51] | n=11 2.37 [2.26, 2.51] | - |
| header | n=11 3.28 [2.84, 3.78] | n=6 2.57 [2.42, 2.74]; +9% [+1%, +16%] | n=5 4.14 [3.57, 4.65] |
| digest | n=11 3.99 [3.03, 5.01] | n=7 2.59 [2.54, 2.65]; +10% [+3%, +15%] | n=2 4.96 [4.86, 5.06] |
| header+digest | n=11 3.65 [3.13, 4.18] | n=7 2.86 [2.76, 2.97]; +21% [+12%, +30%] | n=4 5.02 [4.56, 5.37] |

### Dollars, threshold-free fit (contaminated tapes out)

| term | estimate |
| --- | --- |
| header, against plain with no split photos | +4.7% [+0.8%, +8.1%] |
| digest, against plain with no split photos | +10.9% [+8.4%, +13.3%] |
| header+digest, against plain with no split photos | +19.8% [+15.5%, +24.6%] |
| every photo split, dollars per tape | +0.48 [+0.42, +0.54] |

## Tapes

| package | arm | API messages | tool calls | photos in one turn | batching | dollars | input tokens (M) | note |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| car-seed1 | plain | 43 | 81 | 39/40 | combined | 0.910 | 2.16 |  |
| car-seed1 | header | 44 | 81 | 38/40 | combined | 0.973 | 2.29 |  |
| car-seed1 | digest | 45 | 82 | 38/40 | combined | 0.971 | 2.31 |  |
| car-seed1 | header+digest | 42 | 81 | 40/40 | combined | 0.988 | 2.35 |  |
| car-seed10 | plain | 81 | 83 | 1/40 | split | 1.273 | 4.10 |  |
| car-seed10 | header | 46 | 82 | 37/40 | combined | 0.939 | 2.34 |  |
| car-seed10 | digest | 44 | 81 | 38/40 | combined | 0.910 | 2.23 |  |
| car-seed10 | header+digest | 42 | 81 | 40/40 | combined | 0.959 | 2.33 |  |
| car-seed11 | plain | 45 | 81 | 37/40 | combined | 0.865 | 2.13 |  |
| car-seed11 | header | 42 | 81 | 40/40 | combined | 0.879 | 2.17 |  |
| car-seed11 | digest | 82 | 81 | 0/40 | split | 1.331 | 4.31 |  |
| car-seed11 | header+digest | 83 | 82 | 0/40 | split | 1.371 | 4.45 |  |
| car-seed2 | plain | 82 | 81 | 0/40 | split | 1.257 | 4.09 |  |
| car-seed2 | header | 45 | 81 | 37/40 | combined | 0.906 | 2.24 |  |
| car-seed2 | digest | 45 | 82 | 38/40 | combined | 0.918 | 2.26 |  |
| car-seed2 | header+digest | 49 | 81 | 33/40 | combined | 0.971 | 2.44 |  |
| car-seed3 | plain | 82 | 81 | 0/40 | split | 1.277 | 4.13 |  |
| car-seed3 | header | 42 | 81 | 40/40 | combined | 0.920 | 2.25 |  |
| car-seed3 | digest | 44 | 82 | 40/40 | combined | 0.976 | 2.43 |  |
| car-seed3 | header+digest | 83 | 82 | 0/40 | split | 1.436 | 4.67 |  |
| car-seed4 | plain | 44 | 82 | 39/40 | combined | 0.839 | 2.08 |  |
| car-seed4 | header | 44 | 82 | 39/40 | combined | 0.886 | 2.19 |  |
| car-seed4 | digest | 42 | 81 | 40/40 | combined | 0.905 | 2.22 |  |
| car-seed4 | header+digest | 45 | 81 | 37/40 | combined | 0.937 | 2.33 |  |
| car-seed6 | plain | 44 | 81 | 38/40 | combined | 0.871 | 2.11 |  |
| car-seed6 | header | 48 | 81 | 34/40 | combined | 0.913 | 2.27 |  |
| car-seed6 | digest | 45 | 81 | 38/40 | combined | 0.936 | 2.34 |  |
| car-seed6 | header+digest | 42 | 81 | 40/40 | combined | 0.984 | 2.36 |  |
| car-seed7 | plain | 82 | 81 | 0/40 | split | 1.297 | 4.17 |  |
| car-seed7 | header | 43 | 81 | 39/40 | combined | 0.965 | 2.32 |  |
| car-seed7 | digest | 82 | 81 | 0/40 | split | 1.367 | 4.41 |  |
| car-seed7 | header+digest | 44 | 81 | 38/40 | combined | 0.938 | 2.31 |  |
| car-seed8 | plain | 44 | 81 | 38/40 | combined | 0.881 | 2.15 |  |
| car-seed8 | header | 42 | 81 | 40/40 | combined | 0.911 | 2.22 |  |
| car-seed8 | digest | 45 | 81 | 38/40 | combined | 0.939 | 2.36 |  |
| car-seed8 | header+digest | 44 | 81 | 38/40 | combined | 0.971 | 2.37 |  |
| car-seed9 | plain | 53 | 81 | 29/40 | combined | 0.926 | 2.36 |  |
| car-seed9 | header | 48 | 81 | 34/40 | combined | 0.914 | 2.29 |  |
| car-seed9 | digest | 42 | 81 | 40/40 | combined | 0.903 | 2.22 |  |
| car-seed9 | header+digest | 44 | 81 | 38/40 | combined | 0.966 | 2.37 |  |
| home-42446103 | plain | 43 | 81 | 39/40 | combined | 1.051 | 2.33 |  |
| home-42446103 | header | 81 | 81 | 1/40 | split | 1.623 | 4.94 |  |
| home-42446103 | digest | 88 | 125 | 39/40 | combined | 2.566 | 7.88 | contaminated: cursor defect |
| home-42446103 | header+digest | 44 | 82 | 39/40 | combined | 1.193 | 2.74 |  |
| home-42897538 | plain | 56 | 82 | 25/40 | combined | 1.128 | 3.11 |  |
| home-42897538 | header | 66 | 81 | 16/40 | split | 1.193 | 3.26 |  |
| home-42897538 | digest | 82 | 81 | 0/40 | split | 1.544 | 4.86 |  |
| home-42897538 | header+digest | 43 | 81 | 40/40 | combined | 1.134 | 2.72 |  |
| home-42897541 | plain | 42 | 81 | 40/40 | combined | 0.890 | 2.08 |  |
| home-42897541 | header | 42 | 81 | 40/40 | combined | 0.987 | 2.29 |  |
| home-42897541 | digest | 113 | 123 | 11/40 | split | 2.405 | 7.96 | contaminated: cursor defect |
| home-42897541 | header+digest | 43 | 82 | 38/40 | combined | 1.130 | 2.66 |  |
| home-42899461 | plain | 44 | 81 | 38/40 | combined | 1.090 | 2.40 |  |
| home-42899461 | header | 54 | 81 | 28/40 | combined | 1.117 | 2.66 |  |
| home-42899461 | digest | 43 | 81 | 39/40 | combined | 1.124 | 2.54 |  |
| home-42899461 | header+digest | 51 | 82 | 32/40 | combined | 1.253 | 2.92 |  |
| home-45662924 | plain | 43 | 81 | 39/40 | combined | 1.032 | 2.32 |  |
| home-45662924 | header | 45 | 82 | 38/40 | combined | 1.142 | 2.55 |  |
| home-45662924 | digest | 82 | 81 | 0/40 | split | 1.646 | 5.06 |  |
| home-45662924 | header+digest | 83 | 82 | 0/40 | split | 1.771 | 5.47 |  |
| home-47204552 | plain | 43 | 81 | 39/40 | combined | 0.966 | 2.23 |  |
| home-47204552 | header | 82 | 83 | 0/40 | split | 1.475 | 4.60 |  |
| home-47204552 | digest | 45 | 82 | 39/40 | combined | 1.110 | 2.67 |  |
| home-47204552 | header+digest | 49 | 84 | 34/40 | combined | 1.182 | 2.88 |  |
| home-47333452 | plain | 43 | 81 | 39/40 | combined | 1.063 | 2.34 |  |
| home-47333452 | header | 42 | 81 | 40/40 | combined | 1.123 | 2.49 |  |
| home-47333452 | digest | 42 | 81 | 40/40 | combined | 1.168 | 2.62 |  |
| home-47333452 | header+digest | 48 | 82 | 34/40 | combined | 1.271 | 2.90 |  |
| home-47333457 | plain | 44 | 81 | 38/40 | combined | 1.068 | 2.36 |  |
| home-47333457 | header | 64 | 81 | 18/40 | split | 1.293 | 3.34 |  |
| home-47333457 | digest | 49 | 82 | 35/40 | combined | 1.172 | 2.75 |  |
| home-47333457 | header+digest | 82 | 81 | 0/40 | split | 1.721 | 5.33 |  |
| home-47333898 | plain | 42 | 81 | 40/40 | combined | 0.960 | 2.17 |  |
| home-47333898 | header | 42 | 81 | 40/40 | combined | 1.048 | 2.37 |  |
| home-47333898 | digest | 43 | 81 | 39/40 | combined | 1.070 | 2.47 |  |
| home-47333898 | header+digest | 50 | 88 | 39/40 | combined | 1.370 | 3.21 |  |
| home-47333899 | plain | 46 | 82 | 36/40 | combined | 1.071 | 2.47 |  |
| home-47333899 | header | 48 | 82 | 33/40 | combined | 1.235 | 3.05 |  |
| home-47333899 | digest | 43 | 81 | 39/40 | combined | 1.122 | 2.52 |  |
| home-47333899 | header+digest | 66 | 85 | 18/40 | split | 1.520 | 4.25 |  |
| home-47334103 | plain | 42 | 81 | 40/40 | combined | 0.970 | 2.21 |  |
| home-47334103 | header | 82 | 82 | 0/40 | split | 1.467 | 4.56 |  |
| home-47334103 | digest | 46 | 81 | 37/40 | combined | 1.096 | 2.59 |  |
| home-47334103 | header+digest | 83 | 82 | 0/40 | split | 1.583 | 5.02 |  |

## Notes added by hand (the sections above are `tape_cost` output and are regenerated by the command in its docstring)

### Gate G-T1a: the review's figures are reproduced (home, 11 packages, combined-only against plain's combined tapes)

This is a calibration of the threshold, not a validation: the review did not define "combined", and the rule that reproduces
its figures (more than half the photos written with their acknowledgement in one message) was chosen because it does. It
shows the report's numbers are the review's, not that the threshold is right. The threshold-free fit below needs no
threshold and is the figure to trust.

| arm | tapes combined | mean $ | change from plain | the review |
| --- | --- | --- | --- | --- |
| plain | 11 of 11 | 1.026 | - | $1.03 |
| header | 6 of 11 | 1.109 | +8.0% [+4%, +12%] | +8% |
| digest | 7 of 11 (2 contaminated, 2 split) | 1.123 | +9.4% [+6%, +13%] | +9% |
| header+digest | 7 of 11 | 1.219 | +18.8% [+13%, +25%] | +19% |

Plain is within $0.01 of $1.03 and each change is within one point of the review: pass. Raw (all 11 digest tapes, batching
ignored) the home digest arm costs $1.457, +41.9%, the review's "+42%": the +9% above is what is left when the batching
and the two contaminated tapes are controlled. The review did not define "combined"; the rule that reproduces it is
"more than half the 40 photos' write and acknowledgement in one assistant message" (home-42897538 plain is combined at
26 of 40 photos; header's 16 and 18 of 40 are split). Over all 21 packages the combined-only changes are +2% (header), +5%
(digest) and +11% (header+digest); on the 10 car packages +4%, +6% and +9%.

Batching is not an arm effect, it is the session's habit: of 21 tapes per arm, split are plain 4 (all car), header 5 (all
home), digest 4 (2 car, 2 home) and header+digest 6 (2 car, 4 home). Split tapes cost $1.28 to $1.57
(all packages) against $0.98 to $1.08 combined: the same 40 photos, about 82 API messages instead of 44.

### Threshold-free fit (home, contaminated tapes out; the table "Dollars, threshold-free fit" above)

Least squares of dollars on the arm and the tape's fraction of photos not written in one turn, over the 42 home tapes that
are not contaminated:

| term | this fit (90% interval, whole packages resampled) | the reviewer's |
| --- | --- | --- |
| header against plain, no split photos | +4.7% [+0.8%, +8.1%] | +4.9% |
| digest | +10.9% [+8.4%, +13.3%] | +11.0% |
| header+digest | +19.8% [+15.5%, +24.6%] | +20.6% |
| every photo split, dollars per tape | +0.48 [+0.42, +0.54] | |

Within a point of the reviewer's (the header's interval reaches nearly zero): the arm costs hold without any threshold. The
header's +8% in combined-only against +4.7% here is batching the threshold leaves in. A photo's split is now counted by a
stricter rule than the table's first version: a message counts as combined only when it holds that photo's own successful
write (a claim for another photo, or a refused one, does not). No tape changed group, and the photo counts of 20 tapes fell
by at most 2, which is the remaining difference to the reviewer's figures.

### Contaminated: cursor defect (left out of combined-only and split-only; in overall)

| tape | API messages | observation views | dollars |
| --- | --- | --- | --- |
| t1/home-42446103/digest | 88 | 41 | 2.566 |
| t1/home-42897541/digest | 113 | 40 | 2.405 |

Each had its first claim refused for `cursor={}` ("cursor must pin the observation record, photo and menu seed") and then
fetched `view(kind='observation')` on every photo: effectively the recall arm's memory-first read, at 3 times the input
tokens (7.9 M against about 2.4 M). Re-recording them is paid (about $3 on Sonnet medium, after this lane's fix) and is
documented only, not run (plan §11).

### Dry run (§8.3, free): the scripted T0 writer through the real MCP loop, one call per photo

Every arm, on car-seed1 and home-42446103 (40 photos each), through an in-process MCP client of `mapping_server.build_server`,
each photo's record written in `next_photo(completed_photo, record, request_id)`: 10 of 10 trials complete with a tape,
41 `next_photo` calls and 0 other calls per 40 photos (one call per photo, plus the first), the bare instructions served.
Median text tokens per photo (characters over 4; images counted, not costed; the earlier dry run in parentheses, which wrote
with claim then acknowledged):

| arm | car-seed1 | home-42446103 |
| --- | --- | --- |
| plain | 741 (654) | 808 (657) |
| recall | 865 (778) | 1158 (1006) |
| header | 807 (720) | 875 (730) |
| digest | 827 (743) | 914 (799) |
| header+digest | 892 (809) | 981 (872) |

Each packet is 87 to 152 tokens larger because it now carries the previous record's receipt (`last_receipt`), which the
separate claim reply carried before (median claim reply on the real tapes: 56 tokens car, 166 home): the agent reads the
same text once, in the packet. The header is 61 tokens on the car (the package declares a ground: `on:"ground"` asked) and
62.75 on the home (none declared: not asked; 68.25 before); the digest is at most 108 tokens on the home, 104 on the car.
