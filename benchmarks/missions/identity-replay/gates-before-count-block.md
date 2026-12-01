# Lane ID: the gates applied

Gates registered in the plan (§4.4) before measuring; applied verbatim.

## Verdict

| rule | G-ID1 | G-ID2 | G-ID3 | G-ID4 | passes |
|---|---|---|---|---|---|
| words | FAIL | pass | pass | pass | no |
| agent | FAIL | FAIL | pass | FAIL | no |

## G-ID1 no harm (words resolve, as_written, pooled over loops, X - loci; pass: mean >= -0.005, lower >= -0.03)

| rule | store set | scene | difference [90%] |
|---|---|---|---|
| words | Sonnet medium | car | +0.001 [-0.044, +0.041] w17/l13 n568 |
| words | Sonnet medium | home | +0.003 [+0.001, +0.005] w8/l2 n784 |
| words | Haiku v3 | car | +0.000 [+0.000, +0.000] w0/l0 n284 |
| words | Haiku v3 | home | -0.002 [-0.007, +0.001] w1/l1 n392 |
| words | Sonnet-high v3 | car | -0.000 [-0.030, +0.024] w9/l9 n284 |
| words | Sonnet-high v3 | home | +0.013 [-0.005, +0.028] w11/l6 n392 |
| agent | Sonnet medium | car | -0.038 [-0.075, -0.012] w12/l36 n568 |
| agent | Sonnet medium | home | -0.001 [-0.009, +0.013] w14/l22 n784 |
| agent | Haiku v3 | car | -0.022 [-0.064, +0.000] w2/l10 n284 |
| agent | Haiku v3 | home | -0.022 [-0.061, +0.004] w8/l16 n392 |
| agent | Sonnet-high v3 | car | -0.062 [-0.113, -0.018] w5/l24 n284 |
| agent | Sonnet-high v3 | home | -0.018 [-0.030, -0.005] w6/l20 n392 |

## G-ID2 confidently wrong (pooled per scene over the three store sets; pass: X <= loci + 0.01)

| rule | scene | n | loci cw | X cw | loci score | X score |
|---|---|---|---|---|---|---|
| words | car | 1136 | 0.090 | 0.093 | 0.784 | 0.785 |
| words | home | 1568 | 0.098 | 0.098 | 0.289 | 0.293 |
| agent | car | 1136 | 0.090 | 0.130 | 0.784 | 0.744 |
| agent | home | 1568 | 0.098 | 0.103 | 0.289 | 0.279 |

## G-ID3 the capture (car-seed4 header, medium: C2 and C2b last_seen right under X; car last_seen + looked_back + ground distance pooled >= loci)

| rule | C2 last_seen | C2b last_seen | pooled car family X - loci |
|---|---|---|---|
| words | 1.0 (loci 0.0) | 1.0 (loci 0.0) | +0.011 [+0.000, +0.032] w6/l0 n480 |
| agent | 1.0 (loci 0.0) | 1.0 (loci 0.0) | +0.011 [+0.000, +0.032] w6/l0 n480 |

## G-ID4 T0 sanity (40-keyframe packages; pass: X - loci >= -0.02 per setting, no family below -0.05)

| rule | scene | setting | n | loci | X | difference | worst family |
|---|---|---|---|---|---|---|---|
| words | car | ideal | 142 | 0.966 | 0.976 | +0.010 | ground_distance_now +0.000 (n 20) |
| words | car | miss | 142 | 0.908 | 0.925 | +0.017 | ground_distance_now +0.000 (n 20) |
| words | car | drift | 142 | 0.948 | 0.948 | +0.000 | count +0.000 (n 34) |
| words | car | all | 142 | 0.769 | 0.804 | +0.035 | speed -0.003 (n 34) |
| words | home | ideal | 321 | 0.800 | 0.800 | +0.000 | count +0.000 (n 18) |
| words | home | miss | 321 | 0.736 | 0.736 | +0.000 | count +0.000 (n 18) |
| words | home | drift | 321 | 0.800 | 0.800 | +0.000 | count +0.000 (n 18) |
| words | home | all | 321 | 0.674 | 0.675 | +0.001 | count +0.000 (n 18) |
| agent | car | ideal | 142 | 0.966 | 0.976 | +0.010 | ground_distance_now +0.000 (n 20) |
| agent | car | miss | 142 | 0.908 | 0.925 | +0.017 | ground_distance_now +0.000 (n 20) |
| agent | car | drift | 142 | 0.948 | 0.948 | +0.000 | count +0.000 (n 34) |
| agent | car | all | 142 | 0.769 | 0.780 | +0.011 | heading -0.071 (n 14) |
| agent | home | ideal | 321 | 0.800 | 0.802 | +0.002 | distance_now +0.000 (n 44) |
| agent | home | miss | 321 | 0.736 | 0.739 | +0.003 | distance_now +0.000 (n 44) |
| agent | home | drift | 321 | 0.800 | 0.802 | +0.002 | distance_now +0.000 (n 44) |
| agent | home | all | 321 | 0.674 | 0.648 | -0.026 | count -0.267 (n 18) |
