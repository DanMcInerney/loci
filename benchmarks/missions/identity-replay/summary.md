# Identity replay: loci, words and agent on the held-out stores

The one-call counterfactual (as_written, words resolve, the integrated code: lane C's count block merged), each store read under `resolver.identity` loci, words and agent (a what-if in the reader's process; nothing written). Paired by question and pooled over loops; the difference is X - loci with its 90% interval clustered by home or flight, wins/losses by question. `cw` is the confidently-wrong rate. Scores do not depend on the count block (the point count is unchanged); `cw` does.

## By scene and store set

| scene | store set | n | loci score | words - loci | agent - loci | cw loci / words / agent |
|---|---|---|---|---|---|---|
| car | Haiku v3 | 284 | 0.542 | +0.000 [+0.000, +0.000] w0/l0 n284 | -0.022 [-0.064, +0.000] w2/l10 n284 | 0.141 / 0.141 / 0.141 |
| home | Haiku v3 | 392 | 0.185 | -0.002 [-0.007, +0.001] w1/l1 n392 | -0.022 [-0.061, +0.004] w8/l16 n392 | 0.079 / 0.079 / 0.077 |
| car | Sonnet-high v3 | 284 | 0.818 | -0.000 [-0.030, +0.024] w9/l9 n284 | -0.062 [-0.113, -0.018] w5/l24 n284 | 0.007 / 0.007 / 0.007 |
| home | Sonnet-high v3 | 392 | 0.347 | +0.013 [-0.005, +0.028] w11/l6 n392 | -0.018 [-0.030, -0.005] w6/l20 n392 | 0.028 / 0.026 / 0.023 |
| car | Sonnet medium | 568 | 0.888 | +0.001 [-0.044, +0.041] w17/l13 n568 | -0.038 [-0.075, -0.012] w12/l36 n568 | 0.012 / 0.011 / 0.011 |
| home | Sonnet medium | 784 | 0.312 | +0.003 [+0.001, +0.005] w8/l2 n784 | -0.001 [-0.009, +0.013] w14/l22 n784 | 0.031 / 0.031 / 0.031 |

## By family, pooled over the three store sets (families where any difference appears)

| scene | family | n | loci score | words - loci (w/l) | agent - loci (w/l) | cw loci / words / agent |
|---|---|---|---|---|---|---|
| car | count | 272 | 0.701 | -0.023 (w17/l22) | -0.183 (w10/l66) | 0.132 / 0.132 / 0.132 |
| car | ground_distance_now | 160 | 0.642 | +0.009 (w2/l0) | +0.009 (w2/l0) | 0.025 / 0.025 / 0.025 |
| car | heading | 112 | 0.946 | +0.000 (w0/l0) | -0.009 (w0/l1) | 0.000 / 0.000 / 0.000 |
| car | last_seen | 160 | 0.919 | +0.013 (w2/l0) | +0.013 (w2/l0) | 0.056 / 0.050 / 0.050 |
| car | looked_back | 160 | 0.881 | +0.013 (w2/l0) | +0.013 (w2/l0) | 0.000 / 0.000 / 0.000 |
| car | speed | 272 | 0.749 | +0.004 (w3/l0) | -0.000 (w3/l3) | 0.000 / 0.000 / 0.000 |
| home | count | 144 | 0.332 | +0.017 (w7/l4) | -0.048 (w9/l14) | 0.132 / 0.132 / 0.132 |
| home | distance_now | 352 | 0.336 | +0.000 (w1/l1) | -0.001 (w3/l4) | 0.000 / 0.000 / 0.000 |
| home | last_seen | 312 | 0.560 | +0.003 (w1/l0) | +0.005 (w4/l1) | 0.106 / 0.103 / 0.096 |
| home | vsi:object_abs_distance | 152 | 0.119 | +0.000 (w0/l0) | +0.001 (w2/l2) | 0.000 / 0.000 / 0.000 |
| home | vsi:object_counting | 40 | 0.210 | +0.072 (w7/l1) | +0.040 (w8/l5) | 0.350 / 0.350 / 0.350 |
| home | vsi:object_rel_direction_easy | 152 | 0.099 | +0.000 (w0/l0) | -0.020 (w0/l3) | 0.000 / 0.000 / 0.000 |
| home | vsi:object_rel_direction_hard | 72 | 0.097 | +0.000 (w0/l0) | -0.014 (w0/l1) | 0.000 / 0.000 / 0.000 |
| home | vsi:object_rel_direction_medium | 56 | 0.054 | +0.000 (w0/l0) | -0.018 (w0/l1) | 0.000 / 0.000 / 0.000 |
| home | vsi:object_rel_distance | 152 | 0.086 | +0.000 (w0/l0) | -0.020 (w0/l3) | 0.000 / 0.000 / 0.000 |
| home | vsi:room_size_estimation | 64 | 0.542 | +0.002 (w4/l3) | -0.069 (w2/l24) | 0.000 / 0.000 / 0.000 |
