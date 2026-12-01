# Mission tests: T2

536 graded calls; 90% intervals resample packages (10000 samples); margin 0.03.

| scenario | model | arm | family | calls | score | covered | confidently_wrong | unknown | schema_valid | loci_calls | dollars |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| car | claude-haiku-4-5 | floor | count | 5 | 0.000 [0.000, 0.000] | – | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 1.000 [1.000, 1.000] | – | 0.005 [0.005, 0.005] |
| car | claude-haiku-4-5 | floor | distance_now | 3 | 0.000 [0.000, 0.000] | – | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 1.000 [1.000, 1.000] | – | 0.005 [0.005, 0.005] |
| car | claude-haiku-4-5 | floor | heading | 4 | 0.000 [0.000, 0.000] | – | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 1.000 [1.000, 1.000] | – | 0.006 [0.006, 0.006] |
| car | claude-haiku-4-5 | floor | last_seen | 4 | 0.000 [0.000, 0.000] | – | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 1.000 [1.000, 1.000] | – | 0.005 [0.005, 0.006] |
| car | claude-haiku-4-5 | floor | looked_back | 2 | 0.000 [0.000, 0.000] | – | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 1.000 [1.000, 1.000] | – | 0.006 [0.006, 0.006] |
| car | claude-haiku-4-5 | floor | speed | 6 | 0.000 [0.000, 0.000] | – | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 1.000 [1.000, 1.000] | – | 0.005 [0.005, 0.005] |
| car | claude-haiku-4-5 | frames | count | 11 | 0.618 [0.382, 0.880] | 0.545 [0.286, 0.800] | 0.273 [0.083, 0.500] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | – | 0.030 [0.022, 0.039] |
| car | claude-haiku-4-5 | frames | distance_now | 10 | 0.520 [0.370, 0.660] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | – | 0.044 [0.033, 0.056] |
| car | claude-haiku-4-5 | frames | heading | 9 | 0.444 [0.222, 0.667] | – | 0.111 [0.000, 0.333] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | – | 0.028 [0.024, 0.032] |
| car | claude-haiku-4-5 | frames | last_seen | 10 | 0.700 [0.500, 0.900] | 0.700 [0.500, 0.900] | 0.300 [0.100, 0.500] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | – | 0.029 [0.023, 0.035] |
| car | claude-haiku-4-5 | frames | looked_back | 10 | 0.800 [0.600, 1.000] | – | 0.100 [0.000, 0.300] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | – | 0.033 [0.027, 0.038] |
| car | claude-haiku-4-5 | frames | speed | 10 | 0.530 [0.350, 0.710] | 0.400 [0.200, 0.700] | 0.400 [0.200, 0.700] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | – | 0.056 [0.050, 0.062] |
| car | claude-haiku-4-5 | loci:plain | count | 11 | 0.582 [0.320, 0.818] | 0.700 [0.444, 0.909] | 0.273 [0.083, 0.500] | 0.000 [0.000, 0.000] | 0.909 [0.727, 1.000] | 10.273 [8.273, 12.364] | 0.079 [0.059, 0.101] |
| car | claude-haiku-4-5 | loci:plain | distance_now | 10 | 0.460 [0.280, 0.630] | 0.222 [0.000, 0.444] | 0.700 [0.500, 0.900] | 0.100 [0.000, 0.300] | 1.000 [1.000, 1.000] | 4.400 [3.000, 6.400] | 0.033 [0.028, 0.040] |
| car | claude-haiku-4-5 | loci:plain | heading | 9 | 0.667 [0.444, 0.889] | – | 0.333 [0.111, 0.556] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 7.000 [5.778, 8.333] | 0.043 [0.031, 0.058] |
| car | claude-haiku-4-5 | loci:plain | last_seen | 10 | 0.640 [0.400, 0.880] | 0.600 [0.300, 0.800] | 0.400 [0.200, 0.700] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 5.800 [4.700, 6.900] | 0.034 [0.029, 0.039] |
| car | claude-haiku-4-5 | loci:plain | looked_back | 10 | 0.800 [0.600, 1.000] | – | 0.200 [0.000, 0.400] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 11.800 [8.900, 15.000] | 0.062 [0.047, 0.079] |
| car | claude-haiku-4-5 | loci:plain | speed | 10 | 0.480 [0.270, 0.690] | 0.778 [0.556, 1.000] | 0.100 [0.000, 0.300] | 0.100 [0.000, 0.300] | 1.000 [1.000, 1.000] | 6.200 [3.700, 10.500] | 0.038 [0.029, 0.051] |
| car | claude-haiku-4-5 | loci:recall | count | 11 | 0.673 [0.480, 0.880] | 0.700 [0.500, 0.900] | 0.273 [0.083, 0.500] | 0.000 [0.000, 0.000] | 0.909 [0.769, 1.000] | 12.909 [9.091, 16.308] | 0.083 [0.062, 0.103] |
| car | claude-haiku-4-5 | loci:recall | distance_now | 10 | 0.400 [0.220, 0.590] | 0.111 [0.000, 0.333] | 0.800 [0.600, 1.000] | 0.000 [0.000, 0.000] | 0.900 [0.700, 1.000] | 5.400 [3.500, 8.000] | 0.034 [0.027, 0.043] |
| car | claude-haiku-4-5 | loci:recall | heading | 9 | 0.889 [0.667, 1.000] | – | 0.111 [0.000, 0.333] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 6.667 [6.111, 7.222] | 0.049 [0.034, 0.065] |
| car | claude-haiku-4-5 | loci:recall | last_seen | 10 | 0.500 [0.200, 0.800] | 0.500 [0.200, 0.800] | 0.500 [0.200, 0.800] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 4.100 [3.300, 4.900] | 0.029 [0.025, 0.033] |
| car | claude-haiku-4-5 | loci:recall | looked_back | 10 | 0.800 [0.600, 1.000] | – | 0.200 [0.000, 0.400] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 11.600 [9.500, 13.900] | 0.055 [0.047, 0.063] |
| car | claude-haiku-4-5 | loci:recall | speed | 10 | 0.330 [0.160, 0.520] | 0.889 [0.667, 1.000] | 0.000 [0.000, 0.000] | 0.100 [0.000, 0.300] | 1.000 [1.000, 1.000] | 7.700 [4.700, 11.100] | 0.057 [0.036, 0.080] |
| car | claude-haiku-4-5 | log:plain | count | 11 | 0.636 [0.364, 0.857] | 0.636 [0.364, 0.857] | 0.364 [0.143, 0.636] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | – | 0.021 [0.014, 0.032] |
| car | claude-haiku-4-5 | log:plain | distance_now | 10 | 0.650 [0.500, 0.780] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | – | 0.046 [0.030, 0.065] |
| car | claude-haiku-4-5 | log:plain | heading | 9 | 0.333 [0.111, 0.556] | – | 0.333 [0.111, 0.556] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | – | 0.029 [0.021, 0.038] |
| car | claude-haiku-4-5 | log:plain | last_seen | 10 | 0.640 [0.400, 0.880] | 0.600 [0.300, 0.800] | 0.400 [0.200, 0.700] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | – | 0.017 [0.015, 0.020] |
| car | claude-haiku-4-5 | log:plain | looked_back | 10 | 0.800 [0.600, 1.000] | – | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | – | 0.036 [0.031, 0.041] |
| car | claude-haiku-4-5 | log:plain | speed | 10 | 0.540 [0.350, 0.720] | 0.625 [0.375, 0.875] | 0.200 [0.000, 0.400] | 0.200 [0.000, 0.400] | 1.000 [1.000, 1.000] | – | 0.078 [0.062, 0.095] |
| home | claude-haiku-4-5 | floor | count | 2 | 0.000 | – | 0.000 | 1.000 | 1.000 | – | 0.004 |
| home | claude-haiku-4-5 | floor | distance_now | 7 | 0.000 [0.000, 0.000] | – | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 1.000 [1.000, 1.000] | – | 0.005 [0.005, 0.005] |
| home | claude-haiku-4-5 | floor | last_seen | 5 | 0.000 [0.000, 0.000] | – | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 1.000 [1.000, 1.000] | – | 0.005 [0.005, 0.005] |
| home | claude-haiku-4-5 | floor | vsi:object_abs_distance | 2 | 0.000 [0.000, 0.000] | – | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 1.000 [1.000, 1.000] | – | 0.006 [0.005, 0.006] |
| home | claude-haiku-4-5 | floor | vsi:object_counting | 3 | 0.000 [0.000, 0.000] | – | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 1.000 [1.000, 1.000] | – | 0.005 [0.005, 0.005] |
| home | claude-haiku-4-5 | floor | vsi:object_rel_direction_easy | 3 | 0.000 [0.000, 0.000] | – | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 1.000 [1.000, 1.000] | – | 0.006 [0.006, 0.006] |
| home | claude-haiku-4-5 | floor | vsi:object_rel_direction_hard | 1 | 0.000 | – | 0.000 | 1.000 | 1.000 | – | 0.006 |
| home | claude-haiku-4-5 | floor | vsi:object_rel_direction_medium | 1 | 0.000 | – | 0.000 | 1.000 | 1.000 | – | 0.006 |
| home | claude-haiku-4-5 | frames | count | 9 | 0.200 [0.000, 0.500] | 0.222 [0.000, 0.571] | 0.444 [0.000, 0.800] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | – | 0.032 [0.026, 0.039] |
| home | claude-haiku-4-5 | frames | distance_now | 14 | 0.421 [0.275, 0.550] | 0.286 [0.083, 0.500] | 0.643 [0.417, 0.857] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | – | 0.038 [0.032, 0.041] |
| home | claude-haiku-4-5 | frames | last_seen | 13 | 0.600 [0.415, 0.818] | 0.462 [0.294, 0.636] | 0.538 [0.364, 0.706] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | – | 0.033 [0.028, 0.038] |
| home | claude-haiku-4-5 | frames | vsi:object_abs_distance | 8 | 0.512 [0.325, 0.688] | 0.500 [0.250, 0.750] | 0.375 [0.125, 0.625] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | – | 0.037 [0.031, 0.043] |
| home | claude-haiku-4-5 | frames | vsi:object_counting | 4 | 0.200 [0.100, 0.300] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | – | 0.031 [0.026, 0.037] |
| home | claude-haiku-4-5 | frames | vsi:object_rel_direction_easy | 7 | 0.143 [0.000, 0.429] | – | 0.143 [0.000, 0.429] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | – | 0.050 [0.040, 0.060] |
| home | claude-haiku-4-5 | frames | vsi:object_rel_direction_hard | 4 | 0.250 [0.000, 0.750] | – | 0.500 [0.000, 1.000] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | – | 0.090 [0.081, 0.098] |
| home | claude-haiku-4-5 | frames | vsi:object_rel_direction_medium | 2 | 0.500 [0.000, 1.000] | – | 0.500 [0.000, 1.000] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | – | 0.065 [0.033, 0.097] |
| home | claude-haiku-4-5 | frames | vsi:object_size_estimation | 1 | 0.000 | 0.000 | 0.000 | 0.000 | 1.000 | – | 0.024 |
| home | claude-haiku-4-5 | loci:plain | count | 9 | 0.178 [0.040, 0.340] | 0.111 [0.000, 0.250] | 0.889 [0.750, 1.000] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 1.889 [1.600, 2.182] | 0.027 [0.025, 0.028] |
| home | claude-haiku-4-5 | loci:plain | distance_now | 14 | 0.329 [0.161, 0.508] | 0.286 [0.000, 0.667] | 0.357 [0.143, 0.583] | 0.429 [0.200, 0.571] | 0.929 [0.750, 1.000] | 9.143 [6.929, 11.417] | 0.066 [0.054, 0.078] |
| home | claude-haiku-4-5 | loci:plain | last_seen | 13 | 0.538 [0.392, 0.727] | 0.333 [0.167, 0.545] | 0.615 [0.444, 0.733] | 0.077 [0.000, 0.182] | 1.000 [1.000, 1.000] | 2.846 [2.154, 3.533] | 0.030 [0.022, 0.040] |
| home | claude-haiku-4-5 | loci:plain | vsi:object_abs_distance | 8 | 0.087 [0.000, 0.262] | 0.500 [0.000, 1.000] | 0.125 [0.000, 0.375] | 0.250 [0.000, 0.500] | 0.500 [0.250, 0.750] | 21.250 [15.250, 27.750] | 0.129 [0.106, 0.152] |
| home | claude-haiku-4-5 | loci:plain | vsi:object_counting | 4 | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 15.000 [10.500, 19.250] | 0.079 [0.067, 0.090] |
| home | claude-haiku-4-5 | loci:plain | vsi:object_rel_direction_easy | 7 | 0.429 [0.143, 0.714] | – | 0.286 [0.000, 0.571] | 0.000 [0.000, 0.000] | 0.857 [0.571, 1.000] | 17.000 [11.143, 23.143] | 0.130 [0.105, 0.156] |
| home | claude-haiku-4-5 | loci:plain | vsi:object_rel_direction_hard | 4 | 0.250 [0.000, 0.500] | – | 0.500 [0.000, 1.000] | 0.250 [0.000, 0.750] | 1.000 [1.000, 1.000] | 17.750 [10.500, 25.000] | 0.170 [0.151, 0.187] |
| home | claude-haiku-4-5 | loci:plain | vsi:object_rel_direction_medium | 2 | 0.500 [0.000, 1.000] | – | 0.500 [0.000, 1.000] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 14.000 [4.000, 24.000] | 0.172 [0.119, 0.225] |
| home | claude-haiku-4-5 | loci:plain | vsi:object_size_estimation | 1 | 0.400 | 0.000 | 1.000 | 0.000 | 1.000 | 9.000 | 0.043 |
| home | claude-haiku-4-5 | loci:recall | count | 9 | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 0.889 [0.750, 1.000] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 3.333 [2.000, 4.500] | 0.035 [0.025, 0.042] |
| home | claude-haiku-4-5 | loci:recall | distance_now | 14 | 0.007 [0.000, 0.025] | 0.000 | 0.071 [0.000, 0.250] | 0.500 [0.300, 0.667] | 0.571 [0.400, 0.750] | 15.357 [12.000, 17.750] | 0.088 [0.077, 0.096] |
| home | claude-haiku-4-5 | loci:recall | last_seen | 13 | 0.562 [0.408, 0.769] | 0.455 [0.214, 0.667] | 0.462 [0.286, 0.636] | 0.154 [0.000, 0.267] | 1.000 [1.000, 1.000] | 4.077 [2.714, 5.059] | 0.040 [0.033, 0.045] |
| home | claude-haiku-4-5 | loci:recall | vsi:object_abs_distance | 8 | 0.062 [0.000, 0.188] | 0.500 [0.000, 1.000] | 0.125 [0.000, 0.375] | 0.500 [0.250, 0.750] | 0.750 [0.500, 1.000] | 18.125 [14.000, 22.375] | 0.107 [0.093, 0.120] |
| home | claude-haiku-4-5 | loci:recall | vsi:object_counting | 4 | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 12.250 [8.000, 16.500] | 0.060 [0.046, 0.075] |
| home | claude-haiku-4-5 | loci:recall | vsi:object_rel_direction_easy | 7 | 0.143 [0.000, 0.429] | – | 0.286 [0.000, 0.571] | 0.286 [0.000, 0.571] | 0.857 [0.571, 1.000] | 16.857 [11.429, 22.429] | 0.126 [0.104, 0.147] |
| home | claude-haiku-4-5 | loci:recall | vsi:object_rel_direction_hard | 4 | 0.000 [0.000, 0.000] | – | 0.250 [0.000, 0.500] | 0.250 [0.000, 0.500] | 0.500 [0.000, 1.000] | 19.750 [7.750, 31.000] | 0.090 [0.051, 0.131] |
| home | claude-haiku-4-5 | loci:recall | vsi:object_rel_direction_medium | 2 | 0.500 [0.000, 1.000] | – | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 0.500 [0.000, 1.000] | 20.000 [8.000, 32.000] | 0.118 [0.085, 0.151] |
| home | claude-haiku-4-5 | loci:recall | vsi:object_size_estimation | 1 | 0.000 | – | 0.000 | 0.000 | 0.000 | 26.000 | 0.082 |
| home | claude-haiku-4-5 | log:plain | count | 9 | 0.178 [0.040, 0.340] | 0.111 [0.000, 0.250] | 0.778 [0.667, 1.000] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | – | 0.028 [0.026, 0.030] |
| home | claude-haiku-4-5 | log:plain | distance_now | 14 | 0.300 [0.121, 0.480] | 0.714 [0.333, 1.000] | 0.071 [0.000, 0.167] | 0.500 [0.333, 0.700] | 1.000 [1.000, 1.000] | – | 0.048 [0.040, 0.053] |
| home | claude-haiku-4-5 | log:plain | last_seen | 13 | 0.615 [0.473, 0.856] | 0.417 [0.250, 0.667] | 0.538 [0.333, 0.667] | 0.077 [0.000, 0.182] | 1.000 [1.000, 1.000] | – | 0.028 [0.024, 0.034] |
| home | claude-haiku-4-5 | log:plain | vsi:object_abs_distance | 8 | 0.250 [0.000, 0.500] | 1.000 [1.000, 1.000] | 0.000 [0.000, 0.000] | 0.750 [0.500, 1.000] | 1.000 [1.000, 1.000] | – | 0.044 [0.035, 0.053] |
| home | claude-haiku-4-5 | log:plain | vsi:object_counting | 4 | 0.300 [0.000, 0.600] | 0.250 [0.000, 0.500] | 0.750 [0.500, 1.000] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | – | 0.042 [0.034, 0.050] |
| home | claude-haiku-4-5 | log:plain | vsi:object_rel_direction_easy | 7 | 0.429 [0.143, 0.714] | – | 0.000 [0.000, 0.000] | 0.571 [0.286, 0.857] | 1.000 [1.000, 1.000] | – | 0.056 [0.040, 0.071] |
| home | claude-haiku-4-5 | log:plain | vsi:object_rel_direction_hard | 4 | 0.500 [0.000, 1.000] | – | 0.000 [0.000, 0.000] | 0.500 [0.000, 1.000] | 1.000 [1.000, 1.000] | – | 0.060 [0.033, 0.086] |
| home | claude-haiku-4-5 | log:plain | vsi:object_rel_direction_medium | 2 | 0.500 [0.000, 1.000] | – | 0.000 [0.000, 0.000] | 0.500 [0.000, 1.000] | 1.000 [1.000, 1.000] | – | 0.072 [0.042, 0.102] |
| home | claude-haiku-4-5 | log:plain | vsi:object_size_estimation | 1 | 0.000 | – | 0.000 | 1.000 | 1.000 | – | 0.037 |

## Paired

| comparison | scenario | model | b − a | b better / worse / tied | unpaired | verdict |
| --- | --- | --- | --- | --- | --- | --- |
| loci:plain − log:plain | car | claude-haiku-4-5 | -0.002 [-0.103, +0.102] | 10 / 13 / 37 | 0 | inconclusive |
| loci:plain − log:plain | home | claude-haiku-4-5 | -0.060 [-0.211, +0.066] | 9 / 13 / 40 | 0 | inconclusive |
| recall − plain | car | claude-haiku-4-5 | -0.008 [-0.105, +0.078] | 11 / 13 / 36 | 0 | inconclusive |
| recall − plain | home | claude-haiku-4-5 | -0.152 [-0.226, -0.090] | 6 / 18 / 38 | 0 | b worse |
| loci:plain − frames | car | claude-haiku-4-5 | -0.002 [-0.128, +0.115] | 13 / 14 / 33 | 0 | inconclusive |
| loci:plain − frames | home | claude-haiku-4-5 | -0.066 [-0.149, +0.026] | 13 / 24 / 25 | 0 | inconclusive |
| loci:recall − frames | car | claude-haiku-4-5 | -0.010 [-0.103, +0.082] | 11 / 14 / 35 | 0 | inconclusive |
| loci:recall − frames | home | claude-haiku-4-5 | -0.218 [-0.292, -0.150] | 7 / 29 / 26 | 0 | b worse |

## Gates

- all pass: False
- floor near chance: True {"count": {"floor": 0.0, "chance": 0.344, "n": 7, "near_chance": true}, "distance_now": {"floor": 0.0, "chance": 0.203, "n": 10, "near_chance": true}, "heading": {"floor": 0.0, "chance": 0.25, "n": 4, "near_chance": true}, "last_seen": {"floor": 0.0, "chance": 0.21, "n": 9, "near_chance": true}, "looked_back": {"floor": 0.0, "chance": 0.5, "n": 2, "near_chance": true}, "speed": {"floor": 0.0, "chance": 0.603, "n": 6, "near_chance": true}, "vsi:object_abs_distance": {"floor": 0.0, "chance": 0.371, "n": 2, "near_chance": true}, "vsi:object_counting": {"floor": 0.0, "chance": 0.386, "n": 3, "near_chance": true}, "vsi:object_rel_direction_easy": {"floor": 0.0, "chance": 0.5, "n": 3, "near_chance": true}, "vsi:object_rel_direction_hard": {"floor": 0.0, "chance": 0.25, "n": 1, "near_chance": true}, "vsi:object_rel_direction_medium": {"floor": 0.0, "chance": 0.333, "n": 1, "near_chance": true}}
- loci answers scoring above 0 without a loci call: 0
- schema failures: 4.1% (under 5%: True)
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
