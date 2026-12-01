# Mission tests: T2

547 graded calls; 90% intervals resample packages (10000 samples); margin 0.03.

| scenario | model | arm | family | calls | score | covered | confidently_wrong | unknown | schema_valid | loci_calls | dollars |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| car | claude-haiku-4-5 | floor | count | 5 | 0.000 [0.000, 0.000] | – | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 1.000 [1.000, 1.000] | – | 0.005 [0.004, 0.005] |
| car | claude-haiku-4-5 | floor | ground_distance_now | 1 | 0.000 | – | 0.000 | 1.000 | 1.000 | – | 0.006 |
| car | claude-haiku-4-5 | floor | heading | 4 | 0.000 [0.000, 0.000] | – | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 1.000 [1.000, 1.000] | – | 0.006 [0.005, 0.006] |
| car | claude-haiku-4-5 | floor | last_seen | 2 | 0.000 [0.000, 0.000] | – | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 1.000 [1.000, 1.000] | – | 0.005 [0.005, 0.006] |
| car | claude-haiku-4-5 | floor | looked_back | 2 | 0.000 [0.000, 0.000] | – | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 1.000 [1.000, 1.000] | – | 0.006 [0.005, 0.006] |
| car | claude-haiku-4-5 | floor | speed | 6 | 0.000 [0.000, 0.000] | – | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 1.000 [1.000, 1.000] | – | 0.005 [0.005, 0.005] |
| car | claude-haiku-4-5 | frames | count | 11 | 0.491 [0.250, 0.780] | 0.455 [0.200, 0.727] | 0.455 [0.200, 0.727] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | – | 0.036 [0.023, 0.049] |
| car | claude-haiku-4-5 | frames | ground_distance_now | 10 | 0.190 [0.040, 0.380] | 0.200 [0.000, 0.400] | 0.300 [0.100, 0.500] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | – | 0.082 [0.070, 0.094] |
| car | claude-haiku-4-5 | frames | heading | 9 | 0.333 [0.111, 0.556] | – | 0.222 [0.000, 0.444] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | – | 0.036 [0.030, 0.043] |
| car | claude-haiku-4-5 | frames | last_seen | 10 | 0.800 [0.600, 1.000] | 0.800 [0.600, 1.000] | 0.200 [0.000, 0.400] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | – | 0.026 [0.021, 0.032] |
| car | claude-haiku-4-5 | frames | looked_back | 10 | 0.700 [0.500, 0.900] | – | 0.200 [0.000, 0.400] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | – | 0.035 [0.029, 0.042] |
| car | claude-haiku-4-5 | frames | speed | 10 | 0.480 [0.260, 0.700] | 0.500 [0.200, 0.800] | 0.200 [0.000, 0.400] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | – | 0.074 [0.062, 0.086] |
| car | claude-haiku-4-5 | loci:plain | count | 11 | 0.409 [0.182, 0.682] | 0.400 [0.167, 0.667] | 0.545 [0.273, 0.800] | 0.000 [0.000, 0.000] | 0.909 [0.727, 1.000] | 15.545 [10.749, 19.818] | 0.089 [0.068, 0.110] |
| car | claude-haiku-4-5 | loci:plain | ground_distance_now | 10 | 0.120 [0.000, 0.300] | 0.000 [0.000, 0.000] | 0.800 [0.600, 1.000] | 0.000 [0.000, 0.000] | 0.900 [0.700, 1.000] | 6.300 [3.900, 9.000] | 0.042 [0.032, 0.053] |
| car | claude-haiku-4-5 | loci:plain | heading | 9 | 0.556 [0.333, 0.778] | – | 0.444 [0.222, 0.667] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 7.556 [6.333, 8.778] | 0.061 [0.042, 0.088] |
| car | claude-haiku-4-5 | loci:plain | last_seen | 10 | 0.900 [0.700, 1.000] | 0.900 [0.700, 1.000] | 0.100 [0.000, 0.300] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 4.000 [3.600, 4.500] | 0.028 [0.024, 0.031] |
| car | claude-haiku-4-5 | loci:plain | looked_back | 10 | 0.900 [0.700, 1.000] | – | 0.100 [0.000, 0.300] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 7.700 [6.200, 9.500] | 0.042 [0.036, 0.048] |
| car | claude-haiku-4-5 | loci:plain | speed | 10 | 0.480 [0.270, 0.690] | 0.700 [0.500, 0.900] | 0.200 [0.000, 0.400] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 5.100 [3.500, 7.000] | 0.033 [0.026, 0.040] |
| car | claude-haiku-4-5 | loci:recall | count | 11 | 0.455 [0.200, 0.727] | 0.500 [0.222, 0.778] | 0.455 [0.200, 0.727] | 0.000 [0.000, 0.000] | 0.909 [0.727, 1.000] | 13.818 [9.909, 18.545] | 0.074 [0.055, 0.091] |
| car | claude-haiku-4-5 | loci:recall | ground_distance_now | 10 | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 0.900 [0.700, 1.000] | 0.000 [0.000, 0.000] | 0.900 [0.700, 1.000] | 6.800 [4.000, 11.000] | 0.047 [0.036, 0.060] |
| car | claude-haiku-4-5 | loci:recall | heading | 9 | 0.778 [0.556, 1.000] | – | 0.111 [0.000, 0.333] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 7.222 [6.111, 8.556] | 0.052 [0.035, 0.072] |
| car | claude-haiku-4-5 | loci:recall | last_seen | 10 | 0.800 [0.600, 1.000] | 0.800 [0.600, 1.000] | 0.200 [0.000, 0.400] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 4.900 [3.300, 7.300] | 0.029 [0.024, 0.034] |
| car | claude-haiku-4-5 | loci:recall | looked_back | 10 | 0.900 [0.700, 1.000] | – | 0.100 [0.000, 0.300] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 7.400 [6.000, 8.800] | 0.040 [0.032, 0.049] |
| car | claude-haiku-4-5 | loci:recall | speed | 10 | 0.390 [0.200, 0.590] | 0.700 [0.500, 0.900] | 0.300 [0.100, 0.500] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 6.500 [4.100, 9.500] | 0.037 [0.027, 0.050] |
| car | claude-haiku-4-5 | log:plain | count | 11 | 0.364 [0.143, 0.636] | 0.364 [0.143, 0.636] | 0.636 [0.364, 0.857] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | – | 0.028 [0.017, 0.041] |
| car | claude-haiku-4-5 | log:plain | ground_distance_now | 10 | 0.130 [0.010, 0.320] | 0.000 [0.000, 0.000] | 0.700 [0.500, 0.900] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | – | 0.099 [0.083, 0.116] |
| car | claude-haiku-4-5 | log:plain | heading | 9 | 0.333 [0.111, 0.556] | – | 0.333 [0.111, 0.556] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | – | 0.041 [0.032, 0.050] |
| car | claude-haiku-4-5 | log:plain | last_seen | 10 | 0.900 [0.700, 1.000] | 0.900 [0.700, 1.000] | 0.100 [0.000, 0.300] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | – | 0.017 [0.013, 0.021] |
| car | claude-haiku-4-5 | log:plain | looked_back | 10 | 0.700 [0.500, 0.900] | – | 0.100 [0.000, 0.300] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | – | 0.063 [0.052, 0.074] |
| car | claude-haiku-4-5 | log:plain | speed | 10 | 0.400 [0.210, 0.600] | 0.333 [0.111, 0.556] | 0.500 [0.200, 0.800] | 0.100 [0.000, 0.300] | 1.000 [1.000, 1.000] | – | 0.108 [0.097, 0.120] |
| home | claude-haiku-4-5 | floor | count | 4 | 0.000 [0.000, 0.000] | – | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 1.000 [1.000, 1.000] | – | 0.005 [0.004, 0.005] |
| home | claude-haiku-4-5 | floor | distance_now | 7 | 0.000 [0.000, 0.000] | – | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 1.000 [1.000, 1.000] | – | 0.005 [0.005, 0.006] |
| home | claude-haiku-4-5 | floor | last_seen | 5 | 0.000 [0.000, 0.000] | – | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 1.000 [1.000, 1.000] | – | 0.005 [0.004, 0.005] |
| home | claude-haiku-4-5 | floor | vsi:object_abs_distance | 2 | 0.000 [0.000, 0.000] | – | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 1.000 [1.000, 1.000] | – | 0.005 [0.005, 0.005] |
| home | claude-haiku-4-5 | floor | vsi:object_counting | 3 | 0.000 [0.000, 0.000] | – | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 1.000 [1.000, 1.000] | – | 0.005 [0.005, 0.005] |
| home | claude-haiku-4-5 | floor | vsi:object_rel_direction_easy | 3 | 0.000 [0.000, 0.000] | – | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 1.000 [1.000, 1.000] | – | 0.006 [0.005, 0.006] |
| home | claude-haiku-4-5 | floor | vsi:object_rel_direction_hard | 1 | 0.000 | – | 0.000 | 1.000 | 1.000 | – | 0.006 |
| home | claude-haiku-4-5 | floor | vsi:object_rel_direction_medium | 1 | 0.000 | – | 0.000 | 1.000 | 1.000 | – | 0.006 |
| home | claude-haiku-4-5 | frames | count | 11 | 0.255 [0.077, 0.571] | 0.364 [0.182, 0.714] | 0.273 [0.000, 0.462] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | – | 0.035 [0.031, 0.037] |
| home | claude-haiku-4-5 | frames | distance_now | 14 | 0.514 [0.314, 0.675] | 0.357 [0.100, 0.500] | 0.571 [0.429, 0.800] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | – | 0.045 [0.039, 0.050] |
| home | claude-haiku-4-5 | frames | last_seen | 13 | 0.562 [0.392, 0.729] | 0.385 [0.222, 0.538] | 0.615 [0.462, 0.778] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | – | 0.034 [0.030, 0.039] |
| home | claude-haiku-4-5 | frames | vsi:object_abs_distance | 8 | 0.412 [0.225, 0.600] | 0.375 [0.125, 0.625] | 0.500 [0.250, 0.750] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | – | 0.054 [0.046, 0.061] |
| home | claude-haiku-4-5 | frames | vsi:object_counting | 4 | 0.300 [0.000, 0.600] | 0.250 [0.000, 0.500] | 0.500 [0.000, 1.000] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | – | 0.033 [0.029, 0.037] |
| home | claude-haiku-4-5 | frames | vsi:object_rel_direction_easy | 7 | 0.429 [0.143, 0.714] | – | 0.429 [0.143, 0.714] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | – | 0.040 [0.037, 0.045] |
| home | claude-haiku-4-5 | frames | vsi:object_rel_direction_hard | 4 | 0.000 [0.000, 0.000] | – | 0.250 [0.000, 0.500] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | – | 0.055 [0.041, 0.068] |
| home | claude-haiku-4-5 | frames | vsi:object_rel_direction_medium | 3 | 0.667 [0.333, 1.000] | – | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | – | 0.088 [0.065, 0.110] |
| home | claude-haiku-4-5 | frames | vsi:object_size_estimation | 1 | 0.800 | 1.000 | 0.000 | 0.000 | 1.000 | – | 0.028 |
| home | claude-haiku-4-5 | loci:plain | count | 11 | 0.145 [0.036, 0.273] | 0.091 [0.000, 0.222] | 0.909 [0.778, 1.000] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 1.818 [1.692, 2.000] | 0.026 [0.023, 0.029] |
| home | claude-haiku-4-5 | loci:plain | distance_now | 14 | 0.343 [0.167, 0.531] | 0.571 [0.286, 0.833] | 0.214 [0.071, 0.357] | 0.429 [0.200, 0.571] | 0.929 [0.750, 1.000] | 8.643 [6.000, 10.833] | 0.063 [0.050, 0.073] |
| home | claude-haiku-4-5 | loci:plain | last_seen | 13 | 0.615 [0.473, 0.856] | 0.417 [0.250, 0.667] | 0.538 [0.333, 0.667] | 0.077 [0.000, 0.182] | 1.000 [1.000, 1.000] | 3.385 [2.000, 4.947] | 0.031 [0.025, 0.037] |
| home | claude-haiku-4-5 | loci:plain | vsi:object_abs_distance | 8 | 0.087 [0.000, 0.262] | 0.000 [0.000, 0.000] | 0.250 [0.000, 0.500] | 0.625 [0.375, 0.875] | 0.875 [0.625, 1.000] | 18.500 [13.375, 24.250] | 0.129 [0.094, 0.167] |
| home | claude-haiku-4-5 | loci:plain | vsi:object_counting | 4 | 0.250 [0.000, 0.500] | 0.250 [0.000, 0.500] | 0.750 [0.500, 1.000] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 13.000 [9.500, 16.500] | 0.070 [0.063, 0.078] |
| home | claude-haiku-4-5 | loci:plain | vsi:object_rel_direction_easy | 7 | 0.000 [0.000, 0.000] | – | 0.286 [0.000, 0.571] | 0.286 [0.000, 0.571] | 0.714 [0.429, 1.000] | 18.857 [11.714, 27.429] | 0.117 [0.094, 0.141] |
| home | claude-haiku-4-5 | loci:plain | vsi:object_rel_direction_hard | 5 | 0.000 [0.000, 0.000] | – | 0.200 [0.000, 0.600] | 0.000 [0.000, 0.000] | 0.800 [0.400, 1.000] | 19.600 [11.000, 27.600] | 0.141 [0.115, 0.169] |
| home | claude-haiku-4-5 | loci:plain | vsi:object_rel_direction_medium | 3 | 0.333 [0.000, 0.667] | – | 0.333 [0.000, 0.667] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 11.667 [7.667, 15.667] | 0.143 [0.108, 0.178] |
| home | claude-haiku-4-5 | loci:plain | vsi:object_size_estimation | 1 | 0.400 | 1.000 | 0.000 | 0.000 | 1.000 | 13.000 | 0.059 |
| home | claude-haiku-4-5 | loci:recall | count | 11 | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 2.545 [1.714, 3.444] | 0.027 [0.023, 0.031] |
| home | claude-haiku-4-5 | loci:recall | distance_now | 14 | 0.007 [0.000, 0.025] | 0.000 | 0.071 [0.000, 0.250] | 0.571 [0.333, 0.786] | 0.643 [0.417, 0.857] | 15.143 [11.333, 18.947] | 0.087 [0.073, 0.099] |
| home | claude-haiku-4-5 | loci:recall | last_seen | 13 | 0.562 [0.408, 0.769] | 0.364 [0.111, 0.562] | 0.538 [0.385, 0.727] | 0.154 [0.000, 0.267] | 1.000 [1.000, 1.000] | 3.923 [2.556, 5.078] | 0.041 [0.028, 0.052] |
| home | claude-haiku-4-5 | loci:recall | vsi:object_abs_distance | 8 | 0.062 [0.000, 0.188] | 1.000 [1.000, 1.000] | 0.000 [0.000, 0.000] | 0.625 [0.375, 0.875] | 0.875 [0.625, 1.000] | 13.375 [10.375, 17.125] | 0.110 [0.086, 0.136] |
| home | claude-haiku-4-5 | loci:recall | vsi:object_counting | 4 | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 10.500 [6.500, 14.500] | 0.055 [0.037, 0.073] |
| home | claude-haiku-4-5 | loci:recall | vsi:object_rel_direction_easy | 7 | 0.286 [0.000, 0.571] | – | 0.143 [0.000, 0.429] | 0.000 [0.000, 0.000] | 0.857 [0.571, 1.000] | 22.571 [16.143, 28.286] | 0.156 [0.135, 0.177] |
| home | claude-haiku-4-5 | loci:recall | vsi:object_rel_direction_hard | 4 | 0.000 [0.000, 0.000] | – | 0.250 [0.000, 0.500] | 0.500 [0.000, 1.000] | 0.750 [0.500, 1.000] | 18.250 [9.250, 27.000] | 0.114 [0.075, 0.152] |
| home | claude-haiku-4-5 | loci:recall | vsi:object_rel_direction_medium | 3 | 0.000 [0.000, 0.000] | – | 0.333 [0.000, 0.667] | 0.000 [0.000, 0.000] | 0.667 [0.333, 1.000] | 21.000 [12.333, 29.667] | 0.128 [0.106, 0.151] |
| home | claude-haiku-4-5 | loci:recall | vsi:object_size_estimation | 1 | 0.000 | – | 0.000 | 0.000 | 0.000 | 23.000 | 0.132 |
| home | claude-haiku-4-5 | log:plain | count | 11 | 0.145 [0.036, 0.273] | 0.091 [0.000, 0.222] | 0.909 [0.778, 1.000] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | – | 0.030 [0.028, 0.033] |
| home | claude-haiku-4-5 | log:plain | distance_now | 14 | 0.336 [0.183, 0.467] | 0.333 [0.000, 0.667] | 0.357 [0.100, 0.571] | 0.357 [0.214, 0.500] | 1.000 [1.000, 1.000] | – | 0.073 [0.058, 0.084] |
| home | claude-haiku-4-5 | log:plain | last_seen | 13 | 0.615 [0.473, 0.856] | 0.417 [0.250, 0.667] | 0.538 [0.333, 0.667] | 0.077 [0.000, 0.182] | 1.000 [1.000, 1.000] | – | 0.031 [0.027, 0.035] |
| home | claude-haiku-4-5 | log:plain | vsi:object_abs_distance | 8 | 0.150 [0.000, 0.325] | 0.250 [0.000, 0.500] | 0.250 [0.000, 0.500] | 0.500 [0.250, 0.750] | 1.000 [1.000, 1.000] | – | 0.067 [0.051, 0.084] |
| home | claude-haiku-4-5 | log:plain | vsi:object_counting | 4 | 0.375 [0.000, 0.750] | 0.250 [0.000, 0.500] | 0.750 [0.500, 1.000] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | – | 0.041 [0.035, 0.046] |
| home | claude-haiku-4-5 | log:plain | vsi:object_rel_direction_easy | 7 | 0.286 [0.000, 0.571] | – | 0.000 [0.000, 0.000] | 0.571 [0.286, 0.857] | 1.000 [1.000, 1.000] | – | 0.062 [0.047, 0.078] |
| home | claude-haiku-4-5 | log:plain | vsi:object_rel_direction_hard | 4 | 0.000 [0.000, 0.000] | – | 0.000 [0.000, 0.000] | 0.500 [0.000, 1.000] | 1.000 [1.000, 1.000] | – | 0.076 [0.038, 0.113] |
| home | claude-haiku-4-5 | log:plain | vsi:object_rel_direction_medium | 3 | 0.000 [0.000, 0.000] | – | 0.333 [0.000, 0.667] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | – | 0.094 [0.077, 0.111] |
| home | claude-haiku-4-5 | log:plain | vsi:object_size_estimation | 1 | 0.000 | – | 0.000 | 1.000 | 1.000 | – | 0.051 |

## Paired

| comparison | scenario | model | b − a | b better / worse / tied | unpaired | verdict |
| --- | --- | --- | --- | --- | --- | --- |
| loci:plain − log:plain | car | claude-haiku-4-5 | +0.087 [+0.028, +0.152] | 10 / 4 / 46 | 0 | inconclusive |
| loci:plain − log:plain | home | claude-haiku-4-5 | -0.023 [-0.061, +0.033] | 6 / 6 / 53 | 1 | inconclusive |
| recall − plain | car | claude-haiku-4-5 | -0.010 [-0.082, +0.060] | 10 / 12 / 38 | 0 | inconclusive |
| recall − plain | home | claude-haiku-4-5 | -0.117 [-0.182, -0.066] | 5 / 15 / 45 | 1 | b worse |
| loci:plain − frames | car | claude-haiku-4-5 | +0.057 [-0.035, +0.157] | 14 / 14 / 32 | 0 | inconclusive |
| loci:plain − frames | home | claude-haiku-4-5 | -0.155 [-0.286, -0.052] | 9 / 25 / 31 | 1 | b worse |
| loci:recall − frames | car | claude-haiku-4-5 | +0.047 [-0.033, +0.127] | 11 / 11 / 38 | 0 | inconclusive |
| loci:recall − frames | home | claude-haiku-4-5 | -0.272 [-0.398, -0.165] | 5 / 30 / 30 | 0 | b worse |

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
| car | claude-haiku-4-5 | floor | 20 | 16.0 | 1911 | 0-99: 1911 (20) | -0.3 | 1918 | -0.26 |
| car | claude-haiku-4-5 | frames | 60 | 22.0 | 9635 | 0-99: 9518 (59), 100-199: 16490 (1) | 126.4 | 5852 | 0.64 |
| car | claude-haiku-4-5 | loci:plain | 60 | 22.0 | 57991 | 0-99: 53467 (59), 100-199: 324901 (1) | 847.7 | 32632 | 0.29 |
| car | claude-haiku-4-5 | loci:recall | 60 | 22.0 | 52045 | 0-99: 53904 (57), 100-199: 16710 (3) | 320.5 | 42008 | 0.13 |
| car | claude-haiku-4-5 | log:plain | 60 | 22.0 | 5838 | 0-99: 5722 (59), 100-199: 12677 (1) | 82.8 | 3359 | 0.84 |
| home | claude-haiku-4-5 | floor | 26 | 114.0 | 1910 | 0-99: 1903 (9), 100-199: 1914 (14), 200-299: 1907 (3) | 0.1 | 1902 | 0.17 |
| home | claude-haiku-4-5 | frames | 65 | 136 | 7954 | 0-99: 6126 (17), 100-199: 8564 (38), 200-299: 8747 (10) | 18.0 | 5554 | 0.63 |
| home | claude-haiku-4-5 | loci:plain | 66 | 129.0 | 113602 | 0-99: 47472 (17), 100-199: 153582 (39), 200-299: 70102 (10) | 118.1 | 97893 | 0.04 |
| home | claude-haiku-4-5 | loci:recall | 65 | 128 | 139368 | 0-99: 82784 (18), 100-199: 163502 (42), 300+: 140337 (5) | 120.6 | 121780 | 0.09 |
| home | claude-haiku-4-5 | log:plain | 65 | 136 | 12188 | 0-99: 8384 (17), 100-199: 12665 (38), 200-299: 16844 (10) | 56.4 | 4678 | 0.93 |

## Gates

- all pass: False
- floor near chance: True {"count": {"floor": 0.0, "chance": 0.423, "n": 9, "near_chance": true}, "distance_now": {"floor": 0.0, "chance": 0.384, "n": 7, "near_chance": true}, "ground_distance_now": {"floor": 0.0, "chance": 0.485, "n": 1, "near_chance": true}, "heading": {"floor": 0.0, "chance": 0.25, "majority": 0.688, "n": 4, "near_chance": true}, "last_seen": {"floor": 0.0, "chance": 0.195, "n": 7, "near_chance": true}, "looked_back": {"floor": 0.0, "chance": 0.5, "majority": 0.65, "n": 2, "near_chance": true}, "speed": {"floor": 0.0, "chance": 0.603, "n": 6, "near_chance": true}, "vsi:object_abs_distance": {"floor": 0.0, "chance": 0.371, "n": 2, "near_chance": true}, "vsi:object_counting": {"floor": 0.0, "chance": 0.386, "n": 3, "near_chance": true}, "vsi:object_rel_direction_easy": {"floor": 0.0, "chance": 0.5, "majority": 0.5, "n": 3, "near_chance": true}, "vsi:object_rel_direction_hard": {"floor": 0.0, "chance": 0.25, "majority": 0.346, "n": 1, "near_chance": true}, "vsi:object_rel_direction_medium": {"floor": 0.0, "chance": 0.333, "majority": 0.4, "n": 1, "near_chance": true}}
- loci answers scoring above 0 without a loci call: 0
- schema failures: 3.5% (under 5%: True)
- leaks in messages: 0
- T0 families with code never answered: ['vsi:object_size_estimation', 'vsi:room_size_estimation']

## Tapes

| package | tape | bcubed_f1 | labels_per_object | things_per_frame | range_share | recall |
| --- | --- | --- | --- | --- | --- | --- |
| car-seed1 | claude-haiku-4-5-default-metadata | 1.0 | 1.0 | 0.725 | 1.0 | 0.032 |
| car-seed1 | claude-haiku-4-5-default-metadata-recall | 1.0 | 1.0 | 2.25 | 0.289 | 0.027 |
| car-seed10 | claude-haiku-4-5-default-metadata | 1.0 | 1.0 | 2.2 | 0.364 | 0.022 |
| car-seed10 | claude-haiku-4-5-default-metadata-recall | 1.0 | 1.0 | 2.85 | 0.263 | 0.027 |
| car-seed11 | claude-haiku-4-5-default-metadata | None | None | 1.8 | 1.0 | 0.0 |
| car-seed11 | claude-haiku-4-5-default-metadata-recall | None | None | 0.575 | 0.957 | 0.0 |
| car-seed2 | claude-haiku-4-5-default-metadata | 1.0 | 1.0 | 0.8 | 0.875 | 0.042 |
| car-seed2 | claude-haiku-4-5-default-metadata-recall | 1.0 | 1.0 | 0.7 | 0.0 | 0.042 |
| car-seed3 | claude-haiku-4-5-default-metadata | 1.0 | 1.0 | 1.225 | 0.041 | 0.011 |
| car-seed3 | claude-haiku-4-5-default-metadata-recall | 1.0 | 1.0 | 1.8 | 0.667 | 0.005 |
| car-seed4 | claude-haiku-4-5-default-metadata | 0.408 | 1.1 | 3.85 | 0.461 | 0.181 |
| car-seed4 | claude-haiku-4-5-default-metadata-recall | None | None | 0.725 | 0.828 | 0.0 |
| car-seed6 | claude-haiku-4-5-default-metadata | 0.769 | 1.0 | 0.6 | 0.0 | 0.02 |
| car-seed6 | claude-haiku-4-5-default-metadata-recall | None | None | 1.2 | 1.0 | 0.0 |
| car-seed7 | claude-haiku-4-5-default-metadata | 1.0 | 1.0 | 0.95 | 0.711 | 0.029 |
| car-seed7 | claude-haiku-4-5-default-metadata-recall | 1.0 | 1.0 | 1.0 | 0.725 | 0.046 |
| car-seed8 | claude-haiku-4-5-default-metadata | 1.0 | 1.0 | 1.225 | 0.571 | 0.03 |
| car-seed8 | claude-haiku-4-5-default-metadata-recall | 1.0 | 1.0 | 1.275 | 0.745 | 0.03 |
| car-seed9 | claude-haiku-4-5-default-metadata | 1.0 | 1.0 | 0.675 | 0.889 | 0.043 |
| car-seed9 | claude-haiku-4-5-default-metadata-recall | 1.0 | 1.0 | 1.225 | 1.0 | 0.021 |
| home-42446103 | claude-haiku-4-5-default-metadata | 0.833 | 1.111 | 4.05 | 0.253 | 0.076 |
| home-42446103 | claude-haiku-4-5-default-metadata-recall | 1.0 | 1.0 | 3.2 | 0.0 | 0.045 |
| home-42897538 | claude-haiku-4-5-default-metadata | 0.829 | 1.0 | 2.85 | 0.518 | 0.317 |
| home-42897538 | claude-haiku-4-5-default-metadata-recall | 0.92 | 1.0 | 2.95 | 0.0 | 0.143 |
| home-42897541 | claude-haiku-4-5-default-metadata | 0.746 | 1.4 | 3.75 | 0.0 | 0.214 |
| home-42897541 | claude-haiku-4-5-default-metadata-recall | 0.786 | 1.25 | 4.25 | 0.0 | 0.125 |
| home-42899461 | claude-haiku-4-5-default-metadata | 0.727 | 1.5 | 5.875 | 0.6 | 0.074 |
| home-42899461 | claude-haiku-4-5-default-metadata-recall | 1.0 | 1.0 | 2.85 | 0.491 | 0.021 |
| home-45662924 | claude-haiku-4-5-default-metadata | 0.732 | 1.571 | 5.1 | 0.0 | 0.073 |
| home-45662924 | claude-haiku-4-5-default-metadata-recall | 0.833 | 1.2 | 3.25 | 0.0 | 0.039 |
| home-47204552 | claude-haiku-4-5-default-metadata | 0.78 | 1.25 | 3.425 | 0.942 | 0.066 |
| home-47204552 | claude-haiku-4-5-default-metadata-recall | 0.795 | 1.25 | 3.875 | 0.0 | 0.066 |
| home-47333452 | claude-haiku-4-5-default-metadata | 0.803 | 1.5 | 4.55 | 0.0 | 0.102 |
| home-47333452 | claude-haiku-4-5-default-metadata-recall | 1.0 | 1.0 | 3.25 | 0.0 | 0.048 |
| home-47333457 | claude-haiku-4-5-default-metadata | 0.829 | 1.0 | 2.55 | 0.922 | 0.083 |
| home-47333457 | claude-haiku-4-5-default-metadata-recall | 0.714 | 1.235 | 11.525 | 0.0 | 0.159 |
| home-47333898 | claude-haiku-4-5-default-metadata | 0.923 | 1.2 | 2.3 | 0.87 | 0.067 |
| home-47333898 | claude-haiku-4-5-default-metadata-recall | 0.889 | 1.25 | 3.4 | 0.0 | 0.048 |
| home-47333899 | claude-haiku-4-5-default-metadata | 0.707 | 1.25 | 3.4 | 0.0 | 0.113 |
| home-47333899 | claude-haiku-4-5-default-metadata-recall | 0.963 | 1.0 | 3.55 | 0.042 | 0.113 |
| home-47334103 | claude-haiku-4-5-default-metadata | 0.92 | 1.2 | 3.05 | 0.016 | 0.125 |
| home-47334103 | claude-haiku-4-5-default-metadata-recall | 0.889 | 1.25 | 2.075 | 1.0 | 0.069 |
