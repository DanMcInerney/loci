# Mission tests: T2

550 graded calls; 90% intervals resample packages (10000 samples); margin 0.03.

| scenario | model | arm | family | calls | score | covered | confidently_wrong | unknown | schema_valid | loci_calls | dollars |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| car | claude-sonnet-5-5 | floor | count | 5 | 0.000 [0.000, 0.000] | – | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 1.000 [1.000, 1.000] | – | 0.007 [0.007, 0.009] |
| car | claude-sonnet-5-5 | floor | ground_distance_now | 1 | 0.000 | – | 0.000 | 1.000 | 1.000 | – | 0.007 |
| car | claude-sonnet-5-5 | floor | heading | 4 | 0.500 [0.000, 1.000] | – | 0.000 [0.000, 0.000] | 0.500 [0.000, 1.000] | 1.000 [1.000, 1.000] | – | 0.008 [0.007, 0.008] |
| car | claude-sonnet-5-5 | floor | last_seen | 2 | 0.000 [0.000, 0.000] | – | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 1.000 [1.000, 1.000] | – | 0.007 [0.006, 0.007] |
| car | claude-sonnet-5-5 | floor | looked_back | 2 | 0.000 [0.000, 0.000] | – | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 1.000 [1.000, 1.000] | – | 0.008 [0.007, 0.008] |
| car | claude-sonnet-5-5 | floor | speed | 6 | 0.000 [0.000, 0.000] | – | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 1.000 [1.000, 1.000] | – | 0.007 [0.006, 0.007] |
| car | claude-sonnet-5-5 | frames | count | 11 | 0.945 [0.862, 1.000] | 1.000 [1.000, 1.000] | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | – | 0.045 [0.031, 0.056] |
| car | claude-sonnet-5-5 | frames | ground_distance_now | 10 | 0.870 [0.810, 0.930] | 1.000 [1.000, 1.000] | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | – | 0.048 [0.039, 0.056] |
| car | claude-sonnet-5-5 | frames | heading | 9 | 0.889 [0.667, 1.000] | – | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | – | 0.032 [0.026, 0.039] |
| car | claude-sonnet-5-5 | frames | last_seen | 10 | 1.000 [1.000, 1.000] | 1.000 [1.000, 1.000] | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | – | 0.042 [0.032, 0.053] |
| car | claude-sonnet-5-5 | frames | looked_back | 10 | 1.000 [1.000, 1.000] | – | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | – | 0.054 [0.045, 0.064] |
| car | claude-sonnet-5-5 | frames | speed | 10 | 0.580 [0.379, 0.780] | 0.700 [0.500, 0.900] | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | – | 0.070 [0.060, 0.080] |
| car | claude-sonnet-5-5 | loci:plain | count | 11 | 0.836 [0.677, 1.000] | 1.000 [1.000, 1.000] | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 2.455 [1.917, 3.100] | 0.043 [0.037, 0.050] |
| car | claude-sonnet-5-5 | loci:plain | ground_distance_now | 10 | 0.580 [0.390, 0.760] | 0.800 [0.600, 1.000] | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 2.300 [2.100, 2.500] | 0.029 [0.024, 0.035] |
| car | claude-sonnet-5-5 | loci:plain | heading | 9 | 0.889 [0.667, 1.000] | – | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 4.000 [4.000, 4.000] | 0.028 [0.025, 0.031] |
| car | claude-sonnet-5-5 | loci:plain | last_seen | 10 | 1.000 [1.000, 1.000] | 1.000 [1.000, 1.000] | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 2.700 [2.000, 4.100] | 0.032 [0.022, 0.047] |
| car | claude-sonnet-5-5 | loci:plain | looked_back | 10 | 0.900 [0.700, 1.000] | – | 0.100 [0.000, 0.300] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 4.800 [4.100, 5.500] | 0.041 [0.034, 0.049] |
| car | claude-sonnet-5-5 | loci:plain | speed | 10 | 0.620 [0.420, 0.810] | 0.900 [0.700, 1.000] | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 4.600 [4.000, 5.400] | 0.045 [0.036, 0.055] |
| car | claude-sonnet-5-5 | loci:recall | count | 11 | 0.836 [0.677, 1.000] | 1.000 [1.000, 1.000] | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 3.091 [2.700, 3.500] | 0.048 [0.043, 0.053] |
| car | claude-sonnet-5-5 | loci:recall | ground_distance_now | 10 | 0.630 [0.450, 0.800] | 1.000 [1.000, 1.000] | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 3.100 [2.700, 3.500] | 0.032 [0.028, 0.036] |
| car | claude-sonnet-5-5 | loci:recall | heading | 9 | 0.889 [0.667, 1.000] | – | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 4.222 [4.000, 4.444] | 0.030 [0.027, 0.034] |
| car | claude-sonnet-5-5 | loci:recall | last_seen | 10 | 1.000 [1.000, 1.000] | 1.000 [1.000, 1.000] | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 2.600 [2.100, 3.300] | 0.031 [0.024, 0.041] |
| car | claude-sonnet-5-5 | loci:recall | looked_back | 10 | 0.900 [0.700, 1.000] | – | 0.100 [0.000, 0.300] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 3.900 [3.600, 4.200] | 0.036 [0.030, 0.042] |
| car | claude-sonnet-5-5 | loci:recall | speed | 10 | 0.610 [0.420, 0.780] | 1.000 [1.000, 1.000] | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 4.100 [3.800, 4.400] | 0.042 [0.036, 0.048] |
| car | claude-sonnet-5-5 | log:plain | count | 11 | 0.773 [0.550, 0.955] | 1.000 [1.000, 1.000] | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | – | 0.038 [0.027, 0.048] |
| car | claude-sonnet-5-5 | log:plain | ground_distance_now | 10 | 0.860 [0.790, 0.930] | 1.000 [1.000, 1.000] | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | – | 0.044 [0.037, 0.051] |
| car | claude-sonnet-5-5 | log:plain | heading | 9 | 0.667 [0.444, 0.889] | – | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | – | 0.029 [0.024, 0.035] |
| car | claude-sonnet-5-5 | log:plain | last_seen | 10 | 0.900 [0.700, 1.000] | 1.000 [1.000, 1.000] | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | – | 0.036 [0.027, 0.046] |
| car | claude-sonnet-5-5 | log:plain | looked_back | 10 | 0.800 [0.600, 1.000] | – | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | – | 0.053 [0.046, 0.061] |
| car | claude-sonnet-5-5 | log:plain | speed | 10 | 0.770 [0.610, 0.890] | 0.900 [0.700, 1.000] | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | – | 0.063 [0.053, 0.072] |
| home | claude-sonnet-5-5 | floor | count | 4 | 0.000 [0.000, 0.000] | – | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 1.000 [1.000, 1.000] | – | 0.007 [0.007, 0.007] |
| home | claude-sonnet-5-5 | floor | distance_now | 7 | 0.000 [0.000, 0.000] | – | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 1.000 [1.000, 1.000] | – | 0.007 [0.007, 0.007] |
| home | claude-sonnet-5-5 | floor | last_seen | 5 | 0.000 [0.000, 0.000] | – | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 1.000 [1.000, 1.000] | – | 0.007 [0.006, 0.007] |
| home | claude-sonnet-5-5 | floor | vsi:object_abs_distance | 2 | 0.000 [0.000, 0.000] | – | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 1.000 [1.000, 1.000] | – | 0.007 [0.006, 0.007] |
| home | claude-sonnet-5-5 | floor | vsi:object_counting | 3 | 0.000 [0.000, 0.000] | – | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 1.000 [1.000, 1.000] | – | 0.007 [0.007, 0.007] |
| home | claude-sonnet-5-5 | floor | vsi:object_rel_direction_easy | 3 | 0.000 [0.000, 0.000] | – | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 1.000 [1.000, 1.000] | – | 0.007 [0.007, 0.007] |
| home | claude-sonnet-5-5 | floor | vsi:object_rel_direction_hard | 1 | 0.000 | – | 0.000 | 1.000 | 1.000 | – | 0.007 |
| home | claude-sonnet-5-5 | floor | vsi:object_rel_direction_medium | 1 | 0.000 | – | 0.000 | 1.000 | 1.000 | – | 0.007 |
| home | claude-sonnet-5-5 | frames | count | 11 | 0.755 [0.522, 0.957] | 1.000 [1.000, 1.000] | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | – | 0.035 [0.032, 0.039] |
| home | claude-sonnet-5-5 | frames | distance_now | 14 | 0.729 [0.542, 0.844] | 0.923 [0.727, 1.000] | 0.071 [0.000, 0.250] | 0.071 [0.000, 0.250] | 1.000 [1.000, 1.000] | – | 0.043 [0.038, 0.046] |
| home | claude-sonnet-5-5 | frames | last_seen | 13 | 0.838 [0.712, 1.000] | 0.846 [0.733, 1.000] | 0.154 [0.000, 0.267] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | – | 0.035 [0.031, 0.039] |
| home | claude-sonnet-5-5 | frames | vsi:object_abs_distance | 8 | 0.638 [0.450, 0.812] | 1.000 [1.000, 1.000] | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | – | 0.047 [0.043, 0.052] |
| home | claude-sonnet-5-5 | frames | vsi:object_counting | 4 | 0.500 [0.200, 0.800] | 0.500 [0.000, 1.000] | 0.500 [0.000, 1.000] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | – | 0.041 [0.040, 0.042] |
| home | claude-sonnet-5-5 | frames | vsi:object_rel_direction_easy | 7 | 0.857 [0.571, 1.000] | – | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | – | 0.058 [0.053, 0.064] |
| home | claude-sonnet-5-5 | frames | vsi:object_rel_direction_hard | 5 | 0.600 [0.200, 1.000] | – | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | – | 0.051 [0.047, 0.055] |
| home | claude-sonnet-5-5 | frames | vsi:object_rel_direction_medium | 3 | 1.000 [1.000, 1.000] | – | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | – | 0.059 [0.050, 0.069] |
| home | claude-sonnet-5-5 | frames | vsi:object_size_estimation | 1 | 1.000 | 1.000 | 0.000 | 0.000 | 1.000 | – | 0.039 |
| home | claude-sonnet-5-5 | loci:plain | count | 11 | 0.545 [0.182, 0.889] | 0.636 [0.222, 1.000] | 0.273 [0.000, 0.571] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 2.273 [2.000, 2.462] | 0.039 [0.038, 0.040] |
| home | claude-sonnet-5-5 | loci:plain | distance_now | 14 | 0.664 [0.583, 0.750] | 1.000 [1.000, 1.000] | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 3.500 [2.750, 4.167] | 0.059 [0.037, 0.087] |
| home | claude-sonnet-5-5 | loci:plain | last_seen | 13 | 0.677 [0.547, 0.818] | 0.692 [0.462, 0.909] | 0.154 [0.000, 0.364] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 2.308 [1.545, 3.000] | 0.028 [0.020, 0.033] |
| home | claude-sonnet-5-5 | loci:plain | vsi:object_abs_distance | 8 | 0.463 [0.275, 0.650] | 0.750 [0.500, 1.000] | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 5.375 [4.625, 6.000] | 0.053 [0.031, 0.078] |
| home | claude-sonnet-5-5 | loci:plain | vsi:object_counting | 4 | 0.450 [0.000, 0.850] | 0.250 [0.000, 0.500] | 0.500 [0.000, 1.000] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 3.000 [2.500, 3.500] | 0.031 [0.017, 0.044] |
| home | claude-sonnet-5-5 | loci:plain | vsi:object_rel_direction_easy | 7 | 0.857 [0.571, 1.000] | – | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 5.429 [4.429, 6.429] | 0.078 [0.055, 0.107] |
| home | claude-sonnet-5-5 | loci:plain | vsi:object_rel_direction_hard | 5 | 0.800 [0.400, 1.000] | – | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 5.000 [3.600, 6.400] | 0.091 [0.047, 0.136] |
| home | claude-sonnet-5-5 | loci:plain | vsi:object_rel_direction_medium | 3 | 1.000 [1.000, 1.000] | – | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 6.333 [4.333, 8.333] | 0.068 [0.044, 0.093] |
| home | claude-sonnet-5-5 | loci:plain | vsi:object_size_estimation | 1 | 0.700 | 1.000 | 0.000 | 0.000 | 1.000 | 2.000 | 0.014 |
| home | claude-sonnet-5-5 | loci:recall | count | 11 | 0.255 [0.073, 0.544] | 0.909 [0.778, 1.000] | 0.091 [0.000, 0.222] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 2.000 [2.000, 2.000] | 0.038 [0.036, 0.040] |
| home | claude-sonnet-5-5 | loci:recall | distance_now | 14 | 0.671 [0.500, 0.775] | 0.846 [0.556, 1.000] | 0.143 [0.000, 0.400] | 0.071 [0.000, 0.250] | 1.000 [1.000, 1.000] | 3.571 [2.900, 4.250] | 0.065 [0.047, 0.082] |
| home | claude-sonnet-5-5 | loci:recall | last_seen | 13 | 0.762 [0.577, 0.933] | 0.846 [0.667, 1.000] | 0.077 [0.000, 0.182] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 2.231 [1.364, 2.846] | 0.032 [0.018, 0.047] |
| home | claude-sonnet-5-5 | loci:recall | vsi:object_abs_distance | 8 | 0.438 [0.238, 0.650] | 1.000 [1.000, 1.000] | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 6.000 [5.000, 7.006] | 0.039 [0.029, 0.050] |
| home | claude-sonnet-5-5 | loci:recall | vsi:object_counting | 4 | 0.475 [0.150, 0.800] | 0.500 [0.000, 1.000] | 0.500 [0.000, 1.000] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 4.000 [3.000, 5.000] | 0.038 [0.025, 0.049] |
| home | claude-sonnet-5-5 | loci:recall | vsi:object_rel_direction_easy | 7 | 0.714 [0.429, 1.000] | – | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 6.000 [4.714, 7.429] | 0.082 [0.059, 0.111] |
| home | claude-sonnet-5-5 | loci:recall | vsi:object_rel_direction_hard | 5 | 0.800 [0.400, 1.000] | – | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 6.200 [4.600, 8.000] | 0.098 [0.060, 0.137] |
| home | claude-sonnet-5-5 | loci:recall | vsi:object_rel_direction_medium | 3 | 0.667 [0.333, 1.000] | – | 0.333 [0.000, 0.667] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 5.667 [5.333, 6.000] | 0.099 [0.071, 0.127] |
| home | claude-sonnet-5-5 | loci:recall | vsi:object_size_estimation | 1 | 0.600 | 1.000 | 0.000 | 0.000 | 1.000 | 2.000 | 0.013 |
| home | claude-sonnet-5-5 | log:plain | count | 11 | 0.573 [0.286, 0.792] | 1.000 [1.000, 1.000] | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | – | 0.088 [0.073, 0.105] |
| home | claude-sonnet-5-5 | log:plain | distance_now | 14 | 0.607 [0.475, 0.707] | 0.833 [0.636, 1.000] | 0.143 [0.000, 0.312] | 0.143 [0.000, 0.300] | 1.000 [1.000, 1.000] | – | 0.097 [0.080, 0.110] |
| home | claude-sonnet-5-5 | log:plain | last_seen | 13 | 0.785 [0.631, 0.927] | 0.833 [0.625, 1.000] | 0.154 [0.000, 0.364] | 0.077 [0.000, 0.182] | 1.000 [1.000, 1.000] | – | 0.089 [0.071, 0.109] |
| home | claude-sonnet-5-5 | log:plain | vsi:object_abs_distance | 8 | 0.387 [0.163, 0.625] | 0.625 [0.375, 0.875] | 0.250 [0.000, 0.500] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | – | 0.118 [0.109, 0.129] |
| home | claude-sonnet-5-5 | log:plain | vsi:object_counting | 4 | 0.300 [0.000, 0.600] | 0.250 [0.000, 0.500] | 0.500 [0.000, 1.000] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | – | 0.107 [0.098, 0.118] |
| home | claude-sonnet-5-5 | log:plain | vsi:object_rel_direction_easy | 7 | 0.714 [0.429, 1.000] | – | 0.000 [0.000, 0.000] | 0.143 [0.000, 0.429] | 1.000 [1.000, 1.000] | – | 0.123 [0.113, 0.134] |
| home | claude-sonnet-5-5 | log:plain | vsi:object_rel_direction_hard | 5 | 0.800 [0.400, 1.000] | – | 0.000 [0.000, 0.000] | 0.200 [0.000, 0.600] | 1.000 [1.000, 1.000] | – | 0.117 [0.103, 0.132] |
| home | claude-sonnet-5-5 | log:plain | vsi:object_rel_direction_medium | 3 | 0.667 [0.333, 1.000] | – | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | – | 0.139 [0.132, 0.145] |
| home | claude-sonnet-5-5 | log:plain | vsi:object_size_estimation | 1 | 0.700 | 1.000 | 0.000 | 0.000 | 1.000 | – | 0.116 |

## Paired

| comparison | scenario | model | b − a | b better / worse / tied | unpaired | verdict |
| --- | --- | --- | --- | --- | --- | --- |
| loci:plain − log:plain | car | claude-sonnet-5-5 | +0.007 [-0.093, +0.105] | 10 / 13 / 37 | 0 | inconclusive |
| loci:plain − log:plain | home | claude-sonnet-5-5 | +0.035 [-0.027, +0.120] | 13 / 10 / 43 | 0 | inconclusive |
| recall − plain | car | claude-sonnet-5-5 | +0.007 [-0.053, +0.068] | 9 / 7 / 44 | 0 | inconclusive |
| recall − plain | home | claude-sonnet-5-5 | -0.064 [-0.172, +0.036] | 14 / 15 / 37 | 0 | inconclusive |
| loci:plain − frames | car | claude-sonnet-5-5 | -0.078 [-0.157, +0.002] | 3 / 13 / 44 | 0 | inconclusive |
| loci:plain − frames | home | claude-sonnet-5-5 | -0.094 [-0.217, +0.037] | 12 / 24 / 30 | 0 | inconclusive |
| loci:recall − frames | car | claude-sonnet-5-5 | -0.072 [-0.127, -0.015] | 5 / 14 / 41 | 0 | inconclusive |
| loci:recall − frames | home | claude-sonnet-5-5 | -0.158 [-0.258, -0.056] | 7 / 26 / 33 | 0 | b worse |

## Baselines

| family | chance | majority |
| --- | --- | --- |
| count | 0.423 | – |
| distance_now | 0.384 | – |
| ground_distance_now | 0.485 | – |
| heading | 0.25 | 0.688 |
| last_seen | 0.195 | – |
| looked_back | 0.5 | 0.65 |
| speed | 0.603 | – |
| vsi:object_abs_distance | 0.371 | – |
| vsi:object_counting | 0.386 | – |
| vsi:object_rel_direction_easy | 0.5 | 0.5 |
| vsi:object_rel_direction_hard | 0.25 | 0.346 |
| vsi:object_rel_direction_medium | 0.333 | 0.4 |
| vsi:object_rel_distance | 0.25 | 0.279 |
| vsi:object_size_estimation | 0.367 | – |
| vsi:room_size_estimation | 0.637 | – |
| vsi:route_planning | 0.281 | 0.375 |

## Cost against tape size

Input tokens per question by things on the tape at the checkpoint (0, 100, 200, 300...).

| scenario | model | arm | n | things (median) | tokens (mean) | by things: tokens (n) | tokens per thing | base | r |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| car | claude-sonnet-5-5 | floor | 20 | 25.0 | 1817 | 0-99: 1817 (20) | -0.3 | 1828 | -0.3 |
| car | claude-sonnet-5-5 | frames | 60 | 28.0 | 9894 | 0-99: 9894 (60) | 215.0 | 2217 | 0.95 |
| car | claude-sonnet-5-5 | loci:plain | 60 | 28.0 | 22247 | 0-99: 22247 (60) | 259.8 | 12972 | 0.38 |
| car | claude-sonnet-5-5 | loci:recall | 60 | 28.5 | 22522 | 0-99: 22636 (55), 100-199: 21264 (5) | 121.8 | 17107 | 0.42 |
| car | claude-sonnet-5-5 | log:plain | 60 | 28.0 | 8580 | 0-99: 8580 (60) | 189.6 | 1812 | 0.97 |
| home | claude-sonnet-5-5 | floor | 26 | 215.0 | 1823 | 0-99: 1821 (3), 100-199: 1820 (8), 200-299: 1822 (9), 300+: 1828 (6) | 0.0 | 1813 | 0.16 |
| home | claude-sonnet-5-5 | frames | 66 | 210.0 | 8453 | 0-99: 5558 (6), 100-199: 7778 (22), 200-299: 9296 (27), 300+: 9315 (11) | 17.1 | 4745 | 0.78 |
| home | claude-sonnet-5-5 | loci:plain | 66 | 210.0 | 30036 | 0-99: 46908 (6), 100-199: 30561 (22), 200-299: 29413 (27), 300+: 21310 (11) | -68.3 | 44835 | -0.16 |
| home | claude-sonnet-5-5 | loci:recall | 66 | 223.0 | 31125 | 0-99: 45353 (6), 100-199: 29118 (21), 200-299: 40078 (20), 300+: 19424 (19) | -56.5 | 44695 | -0.16 |
| home | claude-sonnet-5-5 | log:plain | 66 | 210.0 | 23139 | 0-99: 11427 (6), 100-199: 18397 (22), 200-299: 26439 (27), 300+: 30910 (11) | 88.0 | 4068 | 0.99 |

## Gates

- all pass: False
- floor near chance: False {"count": {"floor": 0.0, "chance": 0.423, "n": 9, "near_chance": true}, "distance_now": {"floor": 0.0, "chance": 0.384, "n": 7, "near_chance": true}, "ground_distance_now": {"floor": 0.0, "chance": 0.485, "n": 1, "near_chance": true}, "heading": {"floor": 0.5, "chance": 0.25, "majority": 0.688, "n": 4, "near_chance": false}, "last_seen": {"floor": 0.0, "chance": 0.195, "n": 7, "near_chance": true}, "looked_back": {"floor": 0.0, "chance": 0.5, "majority": 0.65, "n": 2, "near_chance": true}, "speed": {"floor": 0.0, "chance": 0.603, "n": 6, "near_chance": true}, "vsi:object_abs_distance": {"floor": 0.0, "chance": 0.371, "n": 2, "near_chance": true}, "vsi:object_counting": {"floor": 0.0, "chance": 0.386, "n": 3, "near_chance": true}, "vsi:object_rel_direction_easy": {"floor": 0.0, "chance": 0.5, "majority": 0.5, "n": 3, "near_chance": true}, "vsi:object_rel_direction_hard": {"floor": 0.0, "chance": 0.25, "majority": 0.346, "n": 1, "near_chance": true}, "vsi:object_rel_direction_medium": {"floor": 0.0, "chance": 0.333, "majority": 0.4, "n": 1, "near_chance": true}}
- loci answers scoring above 0 without a loci call: 0
- schema failures: 0.0% (under 5%: True)
- leaks in messages: 0
- T0 families with code never answered: ['vsi:object_size_estimation', 'vsi:room_size_estimation']

## Tapes

| package | tape | bcubed_f1 | labels_per_object | things_per_frame | range_share | recall |
| --- | --- | --- | --- | --- | --- | --- |
| car-seed1 | claude-sonnet-5-5-high-metadata | 0.958 | 1.143 | 1.85 | 0.986 | 0.245 |
| car-seed1 | claude-sonnet-5-5-high-metadata-recall | 0.792 | 1.0 | 2.075 | 0.964 | 0.245 |
| car-seed10 | claude-sonnet-5-5-high-metadata | 0.939 | 1.083 | 2.0 | 1.0 | 0.263 |
| car-seed10 | claude-sonnet-5-5-high-metadata-recall | 0.927 | 1.091 | 2.825 | 0.929 | 0.269 |
| car-seed11 | claude-sonnet-5-5-high-metadata | 0.889 | 1.0 | 1.6 | 1.0 | 0.196 |
| car-seed11 | claude-sonnet-5-5-high-metadata-recall | 0.941 | 1.091 | 2.45 | 1.0 | 0.288 |
| car-seed2 | claude-sonnet-5-5-high-metadata | 0.933 | 1.0 | 1.2 | 0.833 | 0.24 |
| car-seed2 | claude-sonnet-5-5-high-metadata-recall | 0.912 | 1.0 | 2.8 | 0.929 | 0.293 |
| car-seed3 | claude-sonnet-5-5-high-metadata | 0.835 | 1.4 | 1.5 | 1.0 | 0.267 |
| car-seed3 | claude-sonnet-5-5-high-metadata-recall | 0.767 | 1.8 | 1.675 | 1.0 | 0.267 |
| car-seed4 | claude-sonnet-5-5-high-metadata | 0.764 | 1.0 | 2.25 | 0.4 | 0.236 |
| car-seed4 | claude-sonnet-5-5-high-metadata-recall | 0.87 | 1.333 | 1.5 | 0.817 | 0.139 |
| car-seed6 | claude-sonnet-5-5-high-metadata | 0.762 | 1.0 | 2.0 | 1.0 | 0.203 |
| car-seed6 | claude-sonnet-5-5-high-metadata-recall | 0.98 | 1.0 | 2.25 | 1.0 | 0.244 |
| car-seed7 | claude-sonnet-5-5-high-metadata | 0.878 | 1.0 | 1.975 | 0.962 | 0.274 |
| car-seed7 | claude-sonnet-5-5-high-metadata-recall | 0.634 | 1.25 | 2.0 | 1.0 | 0.234 |
| car-seed8 | claude-sonnet-5-5-high-metadata | 0.924 | 1.0 | 1.575 | 0.984 | 0.323 |
| car-seed8 | claude-sonnet-5-5-high-metadata-recall | 0.946 | 1.0 | 1.55 | 1.0 | 0.316 |
| car-seed9 | claude-sonnet-5-5-high-metadata | 0.873 | 1.0 | 1.525 | 1.0 | 0.243 |
| car-seed9 | claude-sonnet-5-5-high-metadata-recall | 0.903 | 1.0 | 1.5 | 0.883 | 0.236 |
| home-42446103 | claude-sonnet-5-5-high-metadata | 0.809 | 1.25 | 7.95 | 1.0 | 0.35 |
| home-42446103 | claude-sonnet-5-5-high-metadata-recall | 0.797 | 1.28 | 10.025 | 1.0 | 0.42 |
| home-42897538 | claude-sonnet-5-5-high-metadata | 0.809 | 1.222 | 4.4 | 1.0 | 0.73 |
| home-42897538 | claude-sonnet-5-5-high-metadata-recall | 0.862 | 1.2 | 4.275 | 1.0 | 0.698 |
| home-42897541 | claude-sonnet-5-5-high-metadata | 0.836 | 1.571 | 4.725 | 1.0 | 0.661 |
| home-42897541 | claude-sonnet-5-5-high-metadata-recall | 0.87 | 1.625 | 4.775 | 1.0 | 0.661 |
| home-42899461 | claude-sonnet-5-5-high-metadata | 0.838 | 1.5 | 7.9 | 1.0 | 0.543 |
| home-42899461 | claude-sonnet-5-5-high-metadata-recall | 0.804 | 1.533 | 8.675 | 1.0 | 0.532 |
| home-45662924 | claude-sonnet-5-5-high-metadata | 0.877 | 1.067 | 6.9 | 0.975 | 0.324 |
| home-45662924 | claude-sonnet-5-5-high-metadata-recall | 0.841 | 1.375 | 8.975 | 1.0 | 0.363 |
| home-47204552 | claude-sonnet-5-5-high-metadata | 0.693 | 1.167 | 4.85 | 1.0 | 0.434 |
| home-47204552 | claude-sonnet-5-5-high-metadata-recall | 0.644 | 1.278 | 4.875 | 1.0 | 0.428 |
| home-47333452 | claude-sonnet-5-5-high-metadata | 0.745 | 1.545 | 6.975 | 1.0 | 0.473 |
| home-47333452 | claude-sonnet-5-5-high-metadata-recall | 0.794 | 1.391 | 8.05 | 1.0 | 0.509 |
| home-47333457 | claude-sonnet-5-5-high-metadata | 0.783 | 1.346 | 6.625 | 0.985 | 0.49 |
| home-47333457 | claude-sonnet-5-5-high-metadata-recall | 0.8 | 1.318 | 7.325 | 1.0 | 0.469 |
| home-47333898 | claude-sonnet-5-5-high-metadata | 0.773 | 1.294 | 5.375 | 1.0 | 0.548 |
| home-47333898 | claude-sonnet-5-5-high-metadata-recall | 0.756 | 1.353 | 5.35 | 1.0 | 0.558 |
| home-47333899 | claude-sonnet-5-5-high-metadata | 0.662 | 1.471 | 6.25 | 1.0 | 0.532 |
| home-47333899 | claude-sonnet-5-5-high-metadata-recall | 0.799 | 1.4 | 6.475 | 1.0 | 0.492 |
| home-47334103 | claude-sonnet-5-5-high-metadata | 0.914 | 1.083 | 5.125 | 0.98 | 0.431 |
| home-47334103 | claude-sonnet-5-5-high-metadata-recall | 0.922 | 1.154 | 5.575 | 1.0 | 0.486 |
