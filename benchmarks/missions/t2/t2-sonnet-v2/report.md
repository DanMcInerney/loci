# Mission tests: T2

536 graded calls; 90% intervals resample packages (10000 samples); margin 0.03.

| scenario | model | arm | family | calls | score | covered | confidently_wrong | unknown | schema_valid | loci_calls | dollars |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| car | claude-sonnet-5-5 | floor | count | 5 | 0.000 [0.000, 0.000] | – | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 1.000 [1.000, 1.000] | – | 0.007 [0.007, 0.008] |
| car | claude-sonnet-5-5 | floor | distance_now | 3 | 0.000 [0.000, 0.000] | – | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 1.000 [1.000, 1.000] | – | 0.007 [0.006, 0.007] |
| car | claude-sonnet-5-5 | floor | heading | 4 | 0.500 [0.000, 1.000] | – | 0.000 [0.000, 0.000] | 0.500 [0.000, 1.000] | 1.000 [1.000, 1.000] | – | 0.007 [0.007, 0.008] |
| car | claude-sonnet-5-5 | floor | last_seen | 4 | 0.000 [0.000, 0.000] | – | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 1.000 [1.000, 1.000] | – | 0.006 [0.006, 0.007] |
| car | claude-sonnet-5-5 | floor | looked_back | 2 | 0.000 [0.000, 0.000] | – | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 1.000 [1.000, 1.000] | – | 0.008 [0.008, 0.008] |
| car | claude-sonnet-5-5 | floor | speed | 6 | 0.000 [0.000, 0.000] | – | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 1.000 [1.000, 1.000] | – | 0.007 [0.007, 0.008] |
| car | claude-sonnet-5-5 | frames | count | 11 | 0.618 [0.382, 0.880] | 0.818 [0.538, 1.000] | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | – | 0.040 [0.029, 0.051] |
| car | claude-sonnet-5-5 | frames | distance_now | 10 | 0.980 [0.960, 1.000] | 1.000 [1.000, 1.000] | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | – | 0.047 [0.039, 0.055] |
| car | claude-sonnet-5-5 | frames | heading | 9 | 1.000 [1.000, 1.000] | – | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | – | 0.028 [0.023, 0.034] |
| car | claude-sonnet-5-5 | frames | last_seen | 10 | 0.640 [0.400, 0.880] | 0.700 [0.500, 0.900] | 0.200 [0.000, 0.400] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | – | 0.039 [0.030, 0.048] |
| car | claude-sonnet-5-5 | frames | looked_back | 10 | 0.700 [0.400, 0.900] | – | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | – | 0.056 [0.047, 0.065] |
| car | claude-sonnet-5-5 | frames | speed | 10 | 0.540 [0.320, 0.750] | 0.900 [0.700, 1.000] | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | – | 0.063 [0.055, 0.070] |
| car | claude-sonnet-5-5 | loci:plain | count | 11 | 0.564 [0.338, 0.820] | 0.818 [0.538, 1.000] | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 2.727 [2.083, 3.500] | 0.042 [0.035, 0.049] |
| car | claude-sonnet-5-5 | loci:plain | distance_now | 10 | 0.300 [0.140, 0.470] | 0.600 [0.300, 0.800] | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 2.100 [2.000, 2.300] | 0.026 [0.022, 0.032] |
| car | claude-sonnet-5-5 | loci:plain | heading | 9 | 0.778 [0.556, 1.000] | – | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 4.556 [4.222, 4.889] | 0.031 [0.028, 0.034] |
| car | claude-sonnet-5-5 | loci:plain | last_seen | 10 | 0.640 [0.400, 0.880] | 0.800 [0.600, 1.000] | 0.200 [0.000, 0.400] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 3.200 [2.400, 4.100] | 0.036 [0.026, 0.050] |
| car | claude-sonnet-5-5 | loci:plain | looked_back | 10 | 0.900 [0.700, 1.000] | – | 0.100 [0.000, 0.300] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 6.300 [5.200, 7.400] | 0.053 [0.043, 0.066] |
| car | claude-sonnet-5-5 | loci:plain | speed | 10 | 0.470 [0.310, 0.630] | 0.900 [0.700, 1.000] | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 4.300 [4.000, 4.700] | 0.043 [0.037, 0.049] |
| car | claude-sonnet-5-5 | loci:recall | count | 11 | 0.564 [0.338, 0.820] | 0.818 [0.538, 1.000] | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 2.636 [2.364, 3.000] | 0.048 [0.044, 0.052] |
| car | claude-sonnet-5-5 | loci:recall | distance_now | 10 | 0.170 [0.020, 0.350] | 0.400 [0.200, 0.700] | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 2.200 [2.000, 2.400] | 0.027 [0.023, 0.031] |
| car | claude-sonnet-5-5 | loci:recall | heading | 9 | 0.667 [0.444, 0.889] | – | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 4.556 [4.111, 5.000] | 0.032 [0.028, 0.036] |
| car | claude-sonnet-5-5 | loci:recall | last_seen | 10 | 0.640 [0.400, 0.880] | 0.800 [0.600, 1.000] | 0.200 [0.000, 0.400] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 2.800 [2.300, 3.400] | 0.034 [0.026, 0.044] |
| car | claude-sonnet-5-5 | loci:recall | looked_back | 10 | 0.400 [0.200, 0.700] | – | 0.200 [0.000, 0.400] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 6.400 [5.300, 7.600] | 0.058 [0.044, 0.073] |
| car | claude-sonnet-5-5 | loci:recall | speed | 10 | 0.540 [0.390, 0.690] | 1.000 [1.000, 1.000] | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 5.000 [4.500, 5.500] | 0.053 [0.048, 0.057] |
| car | claude-sonnet-5-5 | log:plain | count | 11 | 0.673 [0.417, 0.940] | 0.818 [0.538, 1.000] | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | – | 0.034 [0.025, 0.042] |
| car | claude-sonnet-5-5 | log:plain | distance_now | 10 | 0.790 [0.710, 0.870] | 1.000 [1.000, 1.000] | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | – | 0.038 [0.031, 0.044] |
| car | claude-sonnet-5-5 | log:plain | heading | 9 | 0.889 [0.667, 1.000] | – | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | – | 0.023 [0.019, 0.029] |
| car | claude-sonnet-5-5 | log:plain | last_seen | 10 | 0.700 [0.500, 0.900] | 0.800 [0.600, 1.000] | 0.200 [0.000, 0.400] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | – | 0.033 [0.025, 0.041] |
| car | claude-sonnet-5-5 | log:plain | looked_back | 10 | 0.700 [0.500, 0.900] | – | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | – | 0.044 [0.037, 0.052] |
| car | claude-sonnet-5-5 | log:plain | speed | 10 | 0.680 [0.480, 0.860] | 1.000 [1.000, 1.000] | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | – | 0.049 [0.039, 0.057] |
| home | claude-sonnet-5-5 | floor | count | 2 | 0.000 | – | 0.000 | 1.000 | 1.000 | – | 0.007 |
| home | claude-sonnet-5-5 | floor | distance_now | 7 | 0.000 [0.000, 0.000] | – | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 1.000 [1.000, 1.000] | – | 0.007 [0.007, 0.007] |
| home | claude-sonnet-5-5 | floor | last_seen | 5 | 0.000 [0.000, 0.000] | – | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 1.000 [1.000, 1.000] | – | 0.006 [0.006, 0.007] |
| home | claude-sonnet-5-5 | floor | vsi:object_abs_distance | 2 | 0.000 [0.000, 0.000] | – | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 1.000 [1.000, 1.000] | – | 0.007 [0.007, 0.007] |
| home | claude-sonnet-5-5 | floor | vsi:object_counting | 3 | 0.000 [0.000, 0.000] | – | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 1.000 [1.000, 1.000] | – | 0.008 [0.007, 0.008] |
| home | claude-sonnet-5-5 | floor | vsi:object_rel_direction_easy | 3 | 0.000 [0.000, 0.000] | – | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 1.000 [1.000, 1.000] | – | 0.007 [0.006, 0.007] |
| home | claude-sonnet-5-5 | floor | vsi:object_rel_direction_hard | 1 | 0.000 | – | 0.000 | 1.000 | 1.000 | – | 0.007 |
| home | claude-sonnet-5-5 | floor | vsi:object_rel_direction_medium | 1 | 0.000 | – | 0.000 | 1.000 | 1.000 | – | 0.007 |
| home | claude-sonnet-5-5 | frames | count | 9 | 0.700 [0.425, 0.925] | 1.000 [1.000, 1.000] | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | – | 0.031 [0.026, 0.035] |
| home | claude-sonnet-5-5 | frames | distance_now | 14 | 0.729 [0.557, 0.833] | 0.923 [0.727, 1.000] | 0.071 [0.000, 0.250] | 0.071 [0.000, 0.250] | 1.000 [1.000, 1.000] | – | 0.035 [0.031, 0.037] |
| home | claude-sonnet-5-5 | frames | last_seen | 13 | 0.946 [0.873, 1.000] | 0.923 [0.818, 1.000] | 0.077 [0.000, 0.182] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | – | 0.029 [0.026, 0.032] |
| home | claude-sonnet-5-5 | frames | vsi:object_abs_distance | 8 | 0.550 [0.388, 0.725] | 0.875 [0.625, 1.000] | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | – | 0.038 [0.036, 0.040] |
| home | claude-sonnet-5-5 | frames | vsi:object_counting | 4 | 0.650 [0.400, 0.900] | 0.750 [0.250, 1.000] | 0.250 [0.000, 0.750] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | – | 0.033 [0.033, 0.034] |
| home | claude-sonnet-5-5 | frames | vsi:object_rel_direction_easy | 7 | 0.571 [0.286, 0.857] | – | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | – | 0.050 [0.044, 0.056] |
| home | claude-sonnet-5-5 | frames | vsi:object_rel_direction_hard | 4 | 1.000 [1.000, 1.000] | – | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | – | 0.048 [0.044, 0.053] |
| home | claude-sonnet-5-5 | frames | vsi:object_rel_direction_medium | 2 | 1.000 [1.000, 1.000] | – | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | – | 0.058 [0.037, 0.078] |
| home | claude-sonnet-5-5 | frames | vsi:object_size_estimation | 1 | 0.700 | 1.000 | 0.000 | 0.000 | 1.000 | – | 0.031 |
| home | claude-sonnet-5-5 | loci:plain | count | 9 | 0.556 [0.000, 0.833] | 0.667 [0.000, 1.000] | 0.333 [0.000, 1.000] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 2.222 [2.000, 2.500] | 0.039 [0.038, 0.040] |
| home | claude-sonnet-5-5 | loci:plain | distance_now | 14 | 0.593 [0.467, 0.688] | 0.786 [0.583, 0.938] | 0.071 [0.000, 0.250] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 3.429 [2.833, 4.000] | 0.055 [0.038, 0.076] |
| home | claude-sonnet-5-5 | loci:plain | last_seen | 13 | 0.754 [0.571, 0.927] | 0.769 [0.533, 1.000] | 0.154 [0.000, 0.364] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 2.462 [1.385, 3.529] | 0.032 [0.017, 0.046] |
| home | claude-sonnet-5-5 | loci:plain | vsi:object_abs_distance | 8 | 0.450 [0.263, 0.650] | 0.750 [0.500, 1.000] | 0.125 [0.000, 0.375] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 6.000 [5.250, 6.750] | 0.051 [0.029, 0.079] |
| home | claude-sonnet-5-5 | loci:plain | vsi:object_counting | 4 | 0.200 [0.000, 0.400] | 0.250 [0.000, 0.500] | 0.500 [0.000, 1.000] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 3.750 [3.000, 4.500] | 0.035 [0.023, 0.046] |
| home | claude-sonnet-5-5 | loci:plain | vsi:object_rel_direction_easy | 7 | 0.857 [0.571, 1.000] | – | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 6.000 [4.429, 7.571] | 0.073 [0.050, 0.098] |
| home | claude-sonnet-5-5 | loci:plain | vsi:object_rel_direction_hard | 4 | 1.000 [1.000, 1.000] | – | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 4.750 [3.500, 6.000] | 0.074 [0.038, 0.112] |
| home | claude-sonnet-5-5 | loci:plain | vsi:object_rel_direction_medium | 2 | 1.000 [1.000, 1.000] | – | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 4.000 [3.000, 5.000] | 0.056 [0.025, 0.087] |
| home | claude-sonnet-5-5 | loci:plain | vsi:object_size_estimation | 1 | 0.700 | 1.000 | 0.000 | 0.000 | 1.000 | 2.000 | 0.013 |
| home | claude-sonnet-5-5 | loci:recall | count | 9 | 0.144 [0.000, 0.357] | 0.889 [0.667, 1.000] | 0.111 [0.000, 0.333] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 2.111 [2.000, 2.250] | 0.037 [0.036, 0.040] |
| home | claude-sonnet-5-5 | loci:recall | distance_now | 14 | 0.686 [0.490, 0.819] | 1.000 [1.000, 1.000] | 0.000 [0.000, 0.000] | 0.071 [0.000, 0.250] | 1.000 [1.000, 1.000] | 3.571 [3.083, 4.000] | 0.053 [0.036, 0.070] |
| home | claude-sonnet-5-5 | loci:recall | last_seen | 13 | 0.685 [0.547, 0.838] | 0.846 [0.667, 1.000] | 0.077 [0.000, 0.182] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 2.077 [1.364, 2.667] | 0.030 [0.018, 0.044] |
| home | claude-sonnet-5-5 | loci:recall | vsi:object_abs_distance | 8 | 0.388 [0.175, 0.613] | 0.625 [0.375, 0.875] | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 6.000 [5.125, 6.875] | 0.040 [0.029, 0.052] |
| home | claude-sonnet-5-5 | loci:recall | vsi:object_counting | 4 | 0.475 [0.150, 0.800] | 0.500 [0.000, 1.000] | 0.500 [0.000, 1.000] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 4.000 [2.500, 5.500] | 0.035 [0.017, 0.052] |
| home | claude-sonnet-5-5 | loci:recall | vsi:object_rel_direction_easy | 7 | 0.714 [0.429, 1.000] | – | 0.143 [0.000, 0.429] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 5.571 [4.714, 6.286] | 0.081 [0.062, 0.105] |
| home | claude-sonnet-5-5 | loci:recall | vsi:object_rel_direction_hard | 4 | 1.000 [1.000, 1.000] | – | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 5.250 [4.000, 6.500] | 0.087 [0.050, 0.123] |
| home | claude-sonnet-5-5 | loci:recall | vsi:object_rel_direction_medium | 2 | 0.500 [0.000, 1.000] | – | 0.500 [0.000, 1.000] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 5.500 [5.000, 6.000] | 0.072 [0.069, 0.074] |
| home | claude-sonnet-5-5 | loci:recall | vsi:object_size_estimation | 1 | 0.600 | 1.000 | 0.000 | 0.000 | 1.000 | 2.000 | 0.013 |
| home | claude-sonnet-5-5 | log:plain | count | 9 | 0.756 [0.343, 1.000] | 1.000 [1.000, 1.000] | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | – | 0.076 [0.062, 0.095] |
| home | claude-sonnet-5-5 | log:plain | distance_now | 14 | 0.479 [0.350, 0.617] | 0.667 [0.538, 0.818] | 0.143 [0.000, 0.300] | 0.143 [0.000, 0.300] | 1.000 [1.000, 1.000] | – | 0.088 [0.072, 0.101] |
| home | claude-sonnet-5-5 | log:plain | last_seen | 13 | 0.785 [0.631, 0.927] | 0.750 [0.500, 1.000] | 0.231 [0.000, 0.467] | 0.077 [0.000, 0.182] | 1.000 [1.000, 1.000] | – | 0.082 [0.066, 0.101] |
| home | claude-sonnet-5-5 | log:plain | vsi:object_abs_distance | 8 | 0.425 [0.200, 0.650] | 0.750 [0.500, 1.000] | 0.125 [0.000, 0.375] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | – | 0.108 [0.098, 0.119] |
| home | claude-sonnet-5-5 | log:plain | vsi:object_counting | 4 | 0.450 [0.200, 0.700] | 0.500 [0.000, 1.000] | 0.500 [0.000, 1.000] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | – | 0.099 [0.091, 0.108] |
| home | claude-sonnet-5-5 | log:plain | vsi:object_rel_direction_easy | 7 | 0.714 [0.429, 1.000] | – | 0.000 [0.000, 0.000] | 0.143 [0.000, 0.429] | 1.000 [1.000, 1.000] | – | 0.116 [0.104, 0.129] |
| home | claude-sonnet-5-5 | log:plain | vsi:object_rel_direction_hard | 4 | 0.750 [0.500, 1.000] | – | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | – | 0.111 [0.097, 0.124] |
| home | claude-sonnet-5-5 | log:plain | vsi:object_rel_direction_medium | 2 | 1.000 [1.000, 1.000] | – | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | – | 0.129 [0.123, 0.136] |
| home | claude-sonnet-5-5 | log:plain | vsi:object_size_estimation | 1 | 0.800 | 1.000 | 0.000 | 0.000 | 1.000 | – | 0.107 |

## Paired

| comparison | scenario | model | b − a | b better / worse / tied | unpaired | verdict |
| --- | --- | --- | --- | --- | --- | --- |
| loci:plain − log:plain | car | claude-sonnet-5-5 | -0.130 [-0.238, -0.028] | 7 / 21 / 32 | 0 | inconclusive |
| loci:plain − log:plain | home | claude-sonnet-5-5 | +0.008 [-0.051, +0.075] | 11 / 13 / 38 | 0 | inconclusive |
| recall − plain | car | claude-sonnet-5-5 | -0.110 [-0.167, -0.055] | 6 / 12 / 42 | 0 | b worse |
| recall − plain | home | claude-sonnet-5-5 | -0.077 [-0.220, +0.067] | 13 / 14 / 35 | 0 | inconclusive |
| loci:plain − frames | car | claude-sonnet-5-5 | -0.135 [-0.248, -0.037] | 6 / 19 / 35 | 0 | b worse |
| loci:plain − frames | home | claude-sonnet-5-5 | -0.102 [-0.209, +0.015] | 12 / 21 / 29 | 0 | inconclusive |
| loci:recall − frames | car | claude-sonnet-5-5 | -0.245 [-0.343, -0.148] | 6 / 22 / 32 | 0 | b worse |
| loci:recall − frames | home | claude-sonnet-5-5 | -0.179 [-0.252, -0.093] | 9 / 27 / 26 | 0 | b worse |

## Gates

- all pass: False
- floor near chance: False {"count": {"floor": 0.0, "chance": 0.344, "n": 7, "near_chance": true}, "distance_now": {"floor": 0.0, "chance": 0.203, "n": 10, "near_chance": true}, "heading": {"floor": 0.5, "chance": 0.25, "n": 4, "near_chance": false}, "last_seen": {"floor": 0.0, "chance": 0.21, "n": 9, "near_chance": true}, "looked_back": {"floor": 0.0, "chance": 0.5, "n": 2, "near_chance": true}, "speed": {"floor": 0.0, "chance": 0.603, "n": 6, "near_chance": true}, "vsi:object_abs_distance": {"floor": 0.0, "chance": 0.371, "n": 2, "near_chance": true}, "vsi:object_counting": {"floor": 0.0, "chance": 0.386, "n": 3, "near_chance": true}, "vsi:object_rel_direction_easy": {"floor": 0.0, "chance": 0.5, "n": 3, "near_chance": true}, "vsi:object_rel_direction_hard": {"floor": 0.0, "chance": 0.25, "n": 1, "near_chance": true}, "vsi:object_rel_direction_medium": {"floor": 0.0, "chance": 0.333, "n": 1, "near_chance": true}}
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
