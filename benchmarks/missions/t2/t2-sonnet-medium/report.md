# Mission tests: T2

928 graded calls; 90% intervals resample packages (10000 samples); margin 0.03.

| scenario | model | arm | family | calls | score | covered | confidently_wrong | unknown | schema_valid | loci_calls | dollars |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| car | claude-sonnet-5-5 | bare:plain | count | 12 | 0.917 [0.786, 1.000] | 1.000 [1.000, 1.000] | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 1.083 [1.000, 1.214] | 0.018 [0.015, 0.021] |
| car | claude-sonnet-5-5 | bare:plain | ground_distance_now | 10 | 0.910 [0.850, 0.960] | 1.000 [1.000, 1.000] | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 2.900 [2.500, 3.300] | 0.023 [0.020, 0.025] |
| car | claude-sonnet-5-5 | bare:plain | heading | 8 | 1.000 [1.000, 1.000] | – | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 3.500 [3.000, 4.000] | 0.023 [0.019, 0.026] |
| car | claude-sonnet-5-5 | bare:plain | last_seen | 10 | 1.000 [1.000, 1.000] | 1.000 [1.000, 1.000] | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 1.800 [1.600, 2.000] | 0.018 [0.015, 0.021] |
| car | claude-sonnet-5-5 | bare:plain | looked_back | 10 | 0.900 [0.700, 1.000] | – | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 4.300 [3.600, 5.000] | 0.032 [0.027, 0.038] |
| car | claude-sonnet-5-5 | bare:plain | speed | 10 | 0.930 [0.880, 0.970] | 1.000 [1.000, 1.000] | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 2.800 [2.600, 3.000] | 0.023 [0.020, 0.027] |
| car | claude-sonnet-5-5 | floor | count | 5 | 0.000 [0.000, 0.000] | – | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 1.000 [1.000, 1.000] | – | 0.006 [0.006, 0.007] |
| car | claude-sonnet-5-5 | floor | ground_distance_now | 1 | 0.000 | – | 0.000 | 1.000 | 1.000 | – | 0.007 |
| car | claude-sonnet-5-5 | floor | heading | 4 | 1.000 [1.000, 1.000] | – | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | – | 0.007 [0.007, 0.007] |
| car | claude-sonnet-5-5 | floor | last_seen | 2 | 0.000 [0.000, 0.000] | – | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 1.000 [1.000, 1.000] | – | 0.006 [0.006, 0.006] |
| car | claude-sonnet-5-5 | floor | looked_back | 2 | 0.500 [0.000, 1.000] | – | 0.000 [0.000, 0.000] | 0.500 [0.000, 1.000] | 1.000 [1.000, 1.000] | – | 0.007 [0.007, 0.007] |
| car | claude-sonnet-5-5 | floor | speed | 6 | 0.000 [0.000, 0.000] | – | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 1.000 [1.000, 1.000] | – | 0.006 [0.006, 0.007] |
| car | claude-sonnet-5-5 | frames | count | 12 | 0.950 [0.871, 1.000] | 1.000 [1.000, 1.000] | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | – | 0.042 [0.029, 0.054] |
| car | claude-sonnet-5-5 | frames | ground_distance_now | 10 | 0.900 [0.820, 0.970] | 1.000 [1.000, 1.000] | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | – | 0.045 [0.036, 0.054] |
| car | claude-sonnet-5-5 | frames | heading | 8 | 0.875 [0.625, 1.000] | – | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | – | 0.030 [0.023, 0.037] |
| car | claude-sonnet-5-5 | frames | last_seen | 10 | 1.000 [1.000, 1.000] | 1.000 [1.000, 1.000] | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | – | 0.042 [0.031, 0.052] |
| car | claude-sonnet-5-5 | frames | looked_back | 10 | 0.500 [0.200, 0.800] | – | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | – | 0.046 [0.037, 0.056] |
| car | claude-sonnet-5-5 | frames | speed | 10 | 0.560 [0.380, 0.730] | 0.900 [0.700, 1.000] | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | – | 0.061 [0.049, 0.071] |
| car | claude-sonnet-5-5 | loci:digest | count | 12 | 0.917 [0.818, 1.000] | 1.000 [1.000, 1.000] | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 1.500 [1.182, 1.833] | 0.021 [0.018, 0.024] |
| car | claude-sonnet-5-5 | loci:digest | ground_distance_now | 10 | 0.910 [0.850, 0.960] | 1.000 [1.000, 1.000] | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 1.900 [1.700, 2.000] | 0.017 [0.017, 0.018] |
| car | claude-sonnet-5-5 | loci:digest | heading | 8 | 1.000 [1.000, 1.000] | – | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 2.000 [2.000, 2.000] | 0.017 [0.017, 0.017] |
| car | claude-sonnet-5-5 | loci:digest | last_seen | 10 | 1.000 [1.000, 1.000] | 1.000 [1.000, 1.000] | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 1.100 [1.000, 1.300] | 0.014 [0.014, 0.016] |
| car | claude-sonnet-5-5 | loci:digest | looked_back | 10 | 1.000 [1.000, 1.000] | – | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 2.100 [2.000, 2.300] | 0.018 [0.018, 0.019] |
| car | claude-sonnet-5-5 | loci:digest | speed | 10 | 0.940 [0.890, 0.980] | 1.000 [1.000, 1.000] | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 2.100 [2.000, 2.300] | 0.017 [0.017, 0.018] |
| car | claude-sonnet-5-5 | loci:header | count | 12 | 0.875 [0.700, 1.000] | 0.917 [0.750, 1.000] | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 1.417 [1.182, 1.700] | 0.020 [0.017, 0.023] |
| car | claude-sonnet-5-5 | loci:header | ground_distance_now | 10 | 0.840 [0.660, 0.960] | 0.900 [0.700, 1.000] | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 1.900 [1.700, 2.000] | 0.019 [0.018, 0.019] |
| car | claude-sonnet-5-5 | loci:header | heading | 8 | 1.000 [1.000, 1.000] | – | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 2.000 [2.000, 2.000] | 0.017 [0.017, 0.017] |
| car | claude-sonnet-5-5 | loci:header | last_seen | 10 | 0.900 [0.700, 1.000] | 0.900 [0.700, 1.000] | 0.100 [0.000, 0.300] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 1.000 [1.000, 1.000] | 0.014 [0.013, 0.014] |
| car | claude-sonnet-5-5 | loci:header | looked_back | 10 | 0.900 [0.700, 1.000] | – | 0.100 [0.000, 0.300] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 2.100 [2.000, 2.300] | 0.019 [0.018, 0.020] |
| car | claude-sonnet-5-5 | loci:header | speed | 10 | 0.930 [0.870, 0.980] | 1.000 [1.000, 1.000] | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 2.100 [2.000, 2.300] | 0.017 [0.017, 0.018] |
| car | claude-sonnet-5-5 | loci:header+digest | count | 12 | 0.833 [0.636, 1.000] | 0.833 [0.636, 1.000] | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 1.750 [1.500, 2.000] | 0.021 [0.019, 0.024] |
| car | claude-sonnet-5-5 | loci:header+digest | ground_distance_now | 10 | 0.910 [0.850, 0.960] | 1.000 [1.000, 1.000] | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 1.700 [1.500, 1.900] | 0.017 [0.016, 0.018] |
| car | claude-sonnet-5-5 | loci:header+digest | heading | 8 | 1.000 [1.000, 1.000] | – | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 2.000 [2.000, 2.000] | 0.017 [0.017, 0.017] |
| car | claude-sonnet-5-5 | loci:header+digest | last_seen | 10 | 1.000 [1.000, 1.000] | 1.000 [1.000, 1.000] | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 1.100 [1.000, 1.300] | 0.014 [0.014, 0.015] |
| car | claude-sonnet-5-5 | loci:header+digest | looked_back | 10 | 1.000 [1.000, 1.000] | – | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 2.100 [2.000, 2.300] | 0.018 [0.018, 0.019] |
| car | claude-sonnet-5-5 | loci:header+digest | speed | 10 | 0.940 [0.890, 0.980] | 1.000 [1.000, 1.000] | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 2.100 [2.000, 2.300] | 0.017 [0.017, 0.018] |
| car | claude-sonnet-5-5 | loci:plain | count | 12 | 0.917 [0.750, 1.000] | 0.917 [0.750, 1.000] | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 1.583 [1.167, 2.067] | 0.022 [0.019, 0.026] |
| car | claude-sonnet-5-5 | loci:plain | ground_distance_now | 10 | 0.910 [0.850, 0.960] | 1.000 [1.000, 1.000] | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 1.700 [1.500, 1.900] | 0.018 [0.017, 0.019] |
| car | claude-sonnet-5-5 | loci:plain | heading | 8 | 1.000 [1.000, 1.000] | – | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 2.000 [2.000, 2.000] | 0.017 [0.017, 0.017] |
| car | claude-sonnet-5-5 | loci:plain | last_seen | 10 | 1.000 [1.000, 1.000] | 1.000 [1.000, 1.000] | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 1.000 [1.000, 1.000] | 0.014 [0.014, 0.014] |
| car | claude-sonnet-5-5 | loci:plain | looked_back | 10 | 1.000 [1.000, 1.000] | – | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 2.000 [2.000, 2.000] | 0.018 [0.018, 0.018] |
| car | claude-sonnet-5-5 | loci:plain | speed | 10 | 0.930 [0.880, 0.970] | 1.000 [1.000, 1.000] | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 2.000 [2.000, 2.000] | 0.017 [0.017, 0.017] |
| car | claude-sonnet-5-5 | log:plain | count | 12 | 0.792 [0.615, 0.955] | 0.917 [0.750, 1.000] | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | – | 0.030 [0.022, 0.038] |
| car | claude-sonnet-5-5 | log:plain | ground_distance_now | 10 | 0.570 [0.300, 0.780] | 0.600 [0.300, 0.800] | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | – | 0.033 [0.028, 0.039] |
| car | claude-sonnet-5-5 | log:plain | heading | 8 | 0.875 [0.625, 1.000] | – | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | – | 0.023 [0.018, 0.029] |
| car | claude-sonnet-5-5 | log:plain | last_seen | 10 | 0.900 [0.700, 1.000] | 1.000 [1.000, 1.000] | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | – | 0.030 [0.022, 0.037] |
| car | claude-sonnet-5-5 | log:plain | looked_back | 10 | 0.900 [0.700, 1.000] | – | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | – | 0.041 [0.035, 0.047] |
| car | claude-sonnet-5-5 | log:plain | speed | 10 | 0.610 [0.480, 0.740] | 0.900 [0.700, 1.000] | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | – | 0.045 [0.038, 0.052] |
| home | claude-sonnet-5-5 | bare:plain | count | 11 | 0.427 [0.154, 0.669] | 0.727 [0.333, 1.000] | 0.091 [0.000, 0.222] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 1.636 [1.364, 1.889] | 0.035 [0.031, 0.038] |
| home | claude-sonnet-5-5 | bare:plain | distance_now | 14 | 0.329 [0.156, 0.525] | 1.000 [1.000, 1.000] | 0.000 [0.000, 0.000] | 0.429 [0.200, 0.571] | 1.000 [1.000, 1.000] | 4.214 [3.357, 4.889] | 0.024 [0.020, 0.027] |
| home | claude-sonnet-5-5 | bare:plain | last_seen | 13 | 0.754 [0.571, 0.927] | 0.769 [0.533, 1.000] | 0.154 [0.000, 0.364] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 1.769 [1.000, 2.529] | 0.017 [0.011, 0.022] |
| home | claude-sonnet-5-5 | bare:plain | vsi:object_abs_distance | 8 | 0.125 [0.000, 0.338] | 1.000 [1.000, 1.000] | 0.000 [0.000, 0.000] | 0.500 [0.250, 0.750] | 1.000 [1.000, 1.000] | 4.500 [3.994, 5.125] | 0.025 [0.023, 0.028] |
| home | claude-sonnet-5-5 | bare:plain | vsi:object_counting | 4 | 0.400 [0.100, 0.700] | 0.750 [0.500, 1.000] | 0.250 [0.000, 0.500] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 2.750 [2.500, 3.000] | 0.026 [0.018, 0.034] |
| home | claude-sonnet-5-5 | bare:plain | vsi:object_rel_direction_easy | 7 | 1.000 [1.000, 1.000] | – | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 7.429 [5.571, 9.286] | 0.048 [0.036, 0.061] |
| home | claude-sonnet-5-5 | bare:plain | vsi:object_rel_direction_hard | 5 | 0.800 [0.400, 1.000] | – | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 6.600 [5.000, 8.200] | 0.048 [0.039, 0.058] |
| home | claude-sonnet-5-5 | bare:plain | vsi:object_rel_direction_medium | 3 | 1.000 [1.000, 1.000] | – | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 5.333 [5.000, 5.667] | 0.036 [0.035, 0.036] |
| home | claude-sonnet-5-5 | bare:plain | vsi:object_size_estimation | 1 | 0.500 | 1.000 | 0.000 | 0.000 | 1.000 | 2.000 | 0.012 |
| home | claude-sonnet-5-5 | floor | count | 4 | 0.000 [0.000, 0.000] | 1.000 | 0.000 [0.000, 0.000] | 0.750 [0.600, 1.000] | 1.000 [1.000, 1.000] | – | 0.007 [0.007, 0.007] |
| home | claude-sonnet-5-5 | floor | distance_now | 7 | 0.000 [0.000, 0.000] | – | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 1.000 [1.000, 1.000] | – | 0.007 [0.007, 0.007] |
| home | claude-sonnet-5-5 | floor | last_seen | 5 | 0.000 [0.000, 0.000] | – | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 1.000 [1.000, 1.000] | – | 0.006 [0.006, 0.007] |
| home | claude-sonnet-5-5 | floor | vsi:object_abs_distance | 2 | 0.000 [0.000, 0.000] | – | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 1.000 [1.000, 1.000] | – | 0.007 [0.006, 0.007] |
| home | claude-sonnet-5-5 | floor | vsi:object_counting | 3 | 0.133 [0.000, 0.267] | 1.000 | 0.000 [0.000, 0.000] | 0.667 [0.333, 1.000] | 1.000 [1.000, 1.000] | – | 0.006 [0.006, 0.007] |
| home | claude-sonnet-5-5 | floor | vsi:object_rel_direction_easy | 3 | 0.000 [0.000, 0.000] | – | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 1.000 [1.000, 1.000] | – | 0.007 [0.006, 0.007] |
| home | claude-sonnet-5-5 | floor | vsi:object_rel_direction_hard | 1 | 0.000 | – | 0.000 | 0.000 | 1.000 | – | 0.007 |
| home | claude-sonnet-5-5 | floor | vsi:object_rel_direction_medium | 1 | 0.000 | – | 0.000 | 1.000 | 1.000 | – | 0.007 |
| home | claude-sonnet-5-5 | frames | count | 11 | 0.755 [0.522, 0.957] | 1.000 [1.000, 1.000] | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | – | 0.034 [0.030, 0.036] |
| home | claude-sonnet-5-5 | frames | distance_now | 14 | 0.707 [0.550, 0.810] | 0.846 [0.667, 1.000] | 0.143 [0.000, 0.300] | 0.071 [0.000, 0.250] | 1.000 [1.000, 1.000] | – | 0.037 [0.032, 0.040] |
| home | claude-sonnet-5-5 | frames | last_seen | 13 | 0.762 [0.577, 0.933] | 0.923 [0.818, 1.000] | 0.077 [0.000, 0.182] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | – | 0.033 [0.030, 0.038] |
| home | claude-sonnet-5-5 | frames | vsi:object_abs_distance | 8 | 0.413 [0.200, 0.637] | 0.875 [0.625, 1.000] | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | – | 0.041 [0.040, 0.042] |
| home | claude-sonnet-5-5 | frames | vsi:object_counting | 4 | 0.550 [0.150, 1.000] | 0.500 [0.000, 1.000] | 0.500 [0.000, 1.000] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | – | 0.040 [0.038, 0.041] |
| home | claude-sonnet-5-5 | frames | vsi:object_rel_direction_easy | 7 | 0.857 [0.571, 1.000] | – | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | – | 0.045 [0.044, 0.047] |
| home | claude-sonnet-5-5 | frames | vsi:object_rel_direction_hard | 5 | 0.600 [0.200, 1.000] | – | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | – | 0.045 [0.042, 0.046] |
| home | claude-sonnet-5-5 | frames | vsi:object_rel_direction_medium | 3 | 0.667 [0.333, 1.000] | – | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | – | 0.049 [0.044, 0.053] |
| home | claude-sonnet-5-5 | frames | vsi:object_size_estimation | 1 | 0.900 | 1.000 | 0.000 | 0.000 | 1.000 | – | 0.037 |
| home | claude-sonnet-5-5 | loci:digest | count | 11 | 0.382 [0.307, 0.543] | 0.818 [0.571, 1.000] | 0.091 [0.000, 0.333] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 1.091 [1.000, 1.222] | 0.015 [0.014, 0.016] |
| home | claude-sonnet-5-5 | loci:digest | distance_now | 14 | 0.414 [0.260, 0.536] | 1.000 [1.000, 1.000] | 0.000 [0.000, 0.000] | 0.429 [0.250, 0.600] | 1.000 [1.000, 1.000] | 3.143 [2.583, 3.562] | 0.024 [0.021, 0.028] |
| home | claude-sonnet-5-5 | loci:digest | last_seen | 13 | 0.754 [0.571, 0.927] | 0.769 [0.533, 1.000] | 0.154 [0.000, 0.364] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 1.154 [1.000, 1.267] | 0.015 [0.014, 0.015] |
| home | claude-sonnet-5-5 | loci:digest | vsi:object_abs_distance | 8 | 0.300 [0.113, 0.512] | 1.000 [1.000, 1.000] | 0.000 [0.000, 0.000] | 0.375 [0.125, 0.625] | 1.000 [1.000, 1.000] | 3.750 [2.500, 5.000] | 0.028 [0.022, 0.036] |
| home | claude-sonnet-5-5 | loci:digest | vsi:object_counting | 4 | 0.300 [0.000, 0.750] | 0.500 [0.000, 1.000] | 0.500 [0.000, 1.000] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 1.500 [1.000, 2.000] | 0.017 [0.015, 0.019] |
| home | claude-sonnet-5-5 | loci:digest | vsi:object_rel_direction_easy | 7 | 0.429 [0.143, 0.714] | – | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 7.571 [5.429, 9.857] | 0.056 [0.041, 0.072] |
| home | claude-sonnet-5-5 | loci:digest | vsi:object_rel_direction_hard | 5 | 0.600 [0.200, 1.000] | – | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 5.000 [4.000, 6.400] | 0.037 [0.029, 0.048] |
| home | claude-sonnet-5-5 | loci:digest | vsi:object_rel_direction_medium | 3 | 1.000 [1.000, 1.000] | – | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 8.000 [4.333, 11.667] | 0.063 [0.033, 0.094] |
| home | claude-sonnet-5-5 | loci:digest | vsi:object_size_estimation | 1 | 0.900 | 1.000 | 0.000 | 0.000 | 1.000 | 3.000 | 0.020 |
| home | claude-sonnet-5-5 | loci:header | count | 11 | 0.455 [0.000, 0.769] | 0.818 [0.571, 1.000] | 0.182 [0.000, 0.429] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 1.182 [1.000, 1.444] | 0.015 [0.014, 0.016] |
| home | claude-sonnet-5-5 | loci:header | distance_now | 14 | 0.607 [0.475, 0.717] | 1.000 [1.000, 1.000] | 0.000 [0.000, 0.000] | 0.071 [0.000, 0.167] | 1.000 [1.000, 1.000] | 1.429 [1.188, 1.650] | 0.015 [0.014, 0.016] |
| home | claude-sonnet-5-5 | loci:header | last_seen | 13 | 0.808 [0.655, 0.931] | 0.769 [0.533, 1.000] | 0.154 [0.000, 0.364] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 1.231 [1.000, 1.412] | 0.015 [0.014, 0.016] |
| home | claude-sonnet-5-5 | loci:header | vsi:object_abs_distance | 8 | 0.388 [0.213, 0.562] | 1.000 [1.000, 1.000] | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 2.625 [2.000, 3.250] | 0.022 [0.019, 0.025] |
| home | claude-sonnet-5-5 | loci:header | vsi:object_counting | 4 | 0.250 [0.000, 0.500] | 0.250 [0.000, 0.500] | 0.750 [0.500, 1.000] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 2.000 [2.000, 2.000] | 0.017 [0.015, 0.018] |
| home | claude-sonnet-5-5 | loci:header | vsi:object_rel_direction_easy | 7 | 0.714 [0.429, 1.000] | – | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 4.429 [3.857, 5.000] | 0.033 [0.030, 0.036] |
| home | claude-sonnet-5-5 | loci:header | vsi:object_rel_direction_hard | 5 | 0.600 [0.200, 1.000] | – | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 4.200 [3.600, 4.800] | 0.030 [0.027, 0.033] |
| home | claude-sonnet-5-5 | loci:header | vsi:object_rel_direction_medium | 3 | 0.667 [0.333, 1.000] | – | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 4.333 [3.667, 5.000] | 0.033 [0.029, 0.036] |
| home | claude-sonnet-5-5 | loci:header | vsi:object_size_estimation | 1 | 0.700 | 1.000 | 0.000 | 0.000 | 1.000 | 2.000 | 0.016 |
| home | claude-sonnet-5-5 | loci:header+digest | count | 11 | 0.336 [0.108, 0.609] | 0.727 [0.429, 1.000] | 0.273 [0.000, 0.571] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 1.091 [1.000, 1.222] | 0.015 [0.014, 0.015] |
| home | claude-sonnet-5-5 | loci:header+digest | distance_now | 14 | 0.621 [0.475, 0.714] | 1.000 [1.000, 1.000] | 0.000 [0.000, 0.000] | 0.071 [0.000, 0.250] | 1.000 [1.000, 1.000] | 1.929 [1.500, 2.500] | 0.018 [0.016, 0.021] |
| home | claude-sonnet-5-5 | loci:header+digest | last_seen | 13 | 0.754 [0.571, 0.927] | 0.769 [0.533, 1.000] | 0.154 [0.000, 0.364] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 1.154 [1.000, 1.267] | 0.015 [0.014, 0.015] |
| home | claude-sonnet-5-5 | loci:header+digest | vsi:object_abs_distance | 8 | 0.525 [0.300, 0.750] | 1.000 [1.000, 1.000] | 0.000 [0.000, 0.000] | 0.125 [0.000, 0.375] | 1.000 [1.000, 1.000] | 1.875 [1.500, 2.250] | 0.018 [0.017, 0.020] |
| home | claude-sonnet-5-5 | loci:header+digest | vsi:object_counting | 4 | 0.100 [0.000, 0.200] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 2.000 [2.000, 2.000] | 0.016 [0.015, 0.016] |
| home | claude-sonnet-5-5 | loci:header+digest | vsi:object_rel_direction_easy | 7 | 0.857 [0.571, 1.000] | – | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 4.429 [4.143, 4.714] | 0.034 [0.032, 0.036] |
| home | claude-sonnet-5-5 | loci:header+digest | vsi:object_rel_direction_hard | 5 | 0.800 [0.400, 1.000] | – | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 4.400 [4.000, 4.800] | 0.032 [0.029, 0.036] |
| home | claude-sonnet-5-5 | loci:header+digest | vsi:object_rel_direction_medium | 3 | 1.000 [1.000, 1.000] | – | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 5.000 [5.000, 5.000] | 0.036 [0.036, 0.036] |
| home | claude-sonnet-5-5 | loci:header+digest | vsi:object_size_estimation | 1 | 0.800 | 1.000 | 0.000 | 0.000 | 1.000 | 2.000 | 0.016 |
| home | claude-sonnet-5-5 | loci:plain | count | 11 | 0.427 [0.154, 0.669] | 0.727 [0.333, 1.000] | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 1.091 [1.000, 1.222] | 0.015 [0.014, 0.016] |
| home | claude-sonnet-5-5 | loci:plain | distance_now | 14 | 0.400 [0.267, 0.550] | 1.000 [1.000, 1.000] | 0.000 [0.000, 0.000] | 0.500 [0.300, 0.667] | 1.000 [1.000, 1.000] | 3.643 [2.750, 4.429] | 0.026 [0.022, 0.031] |
| home | claude-sonnet-5-5 | loci:plain | last_seen | 13 | 0.754 [0.571, 0.927] | 0.692 [0.462, 0.909] | 0.231 [0.000, 0.412] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 1.154 [1.000, 1.267] | 0.015 [0.014, 0.015] |
| home | claude-sonnet-5-5 | loci:plain | vsi:object_abs_distance | 8 | 0.125 [0.000, 0.338] | 1.000 [1.000, 1.000] | 0.000 [0.000, 0.000] | 0.625 [0.375, 0.875] | 1.000 [1.000, 1.000] | 4.125 [3.375, 5.000] | 0.026 [0.022, 0.029] |
| home | claude-sonnet-5-5 | loci:plain | vsi:object_counting | 4 | 0.300 [0.000, 0.600] | 0.500 [0.000, 1.000] | 0.250 [0.000, 0.500] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 2.000 [2.000, 2.000] | 0.019 [0.019, 0.020] |
| home | claude-sonnet-5-5 | loci:plain | vsi:object_rel_direction_easy | 7 | 0.714 [0.429, 1.000] | – | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 7.000 [5.429, 8.571] | 0.049 [0.039, 0.061] |
| home | claude-sonnet-5-5 | loci:plain | vsi:object_rel_direction_hard | 5 | 0.600 [0.200, 1.000] | – | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 6.000 [4.800, 7.400] | 0.040 [0.035, 0.045] |
| home | claude-sonnet-5-5 | loci:plain | vsi:object_rel_direction_medium | 3 | 1.000 [1.000, 1.000] | – | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 5.333 [5.000, 5.667] | 0.038 [0.036, 0.040] |
| home | claude-sonnet-5-5 | loci:plain | vsi:object_size_estimation | 1 | 0.500 | 1.000 | 0.000 | 0.000 | 1.000 | 2.000 | 0.016 |
| home | claude-sonnet-5-5 | log:plain | count | 11 | 0.500 [0.309, 0.636] | 1.000 [1.000, 1.000] | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | – | 0.068 [0.056, 0.081] |
| home | claude-sonnet-5-5 | log:plain | distance_now | 14 | 0.629 [0.457, 0.769] | 0.917 [0.812, 1.000] | 0.071 [0.000, 0.167] | 0.143 [0.000, 0.300] | 1.000 [1.000, 1.000] | – | 0.073 [0.061, 0.083] |
| home | claude-sonnet-5-5 | log:plain | last_seen | 13 | 0.846 [0.733, 1.000] | 0.833 [0.625, 1.000] | 0.154 [0.000, 0.364] | 0.077 [0.000, 0.182] | 1.000 [1.000, 1.000] | – | 0.071 [0.056, 0.086] |
| home | claude-sonnet-5-5 | log:plain | vsi:object_abs_distance | 8 | 0.338 [0.112, 0.587] | 0.625 [0.375, 0.875] | 0.250 [0.000, 0.500] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | – | 0.091 [0.083, 0.098] |
| home | claude-sonnet-5-5 | log:plain | vsi:object_counting | 4 | 0.600 [0.400, 0.800] | 0.750 [0.500, 1.000] | 0.250 [0.000, 0.500] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | – | 0.086 [0.077, 0.095] |
| home | claude-sonnet-5-5 | log:plain | vsi:object_rel_direction_easy | 7 | 0.714 [0.429, 1.000] | – | 0.000 [0.000, 0.000] | 0.143 [0.000, 0.429] | 1.000 [1.000, 1.000] | – | 0.094 [0.086, 0.102] |
| home | claude-sonnet-5-5 | log:plain | vsi:object_rel_direction_hard | 5 | 0.400 [0.000, 0.800] | – | 0.000 [0.000, 0.000] | 0.200 [0.000, 0.600] | 1.000 [1.000, 1.000] | – | 0.088 [0.079, 0.098] |
| home | claude-sonnet-5-5 | log:plain | vsi:object_rel_direction_medium | 3 | 0.667 [0.333, 1.000] | – | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | – | 0.102 [0.096, 0.108] |
| home | claude-sonnet-5-5 | log:plain | vsi:object_size_estimation | 1 | 0.900 | 1.000 | 0.000 | 0.000 | 1.000 | – | 0.088 |

## Paired

| comparison | scenario | model | b − a | b better / worse / tied | unpaired | verdict |
| --- | --- | --- | --- | --- | --- | --- |
| loci:plain − log:plain | car | claude-sonnet-5-5 | +0.185 [+0.128, +0.240] | 18 / 3 / 39 | 0 | b better |
| loci:plain − log:plain | home | claude-sonnet-5-5 | -0.098 [-0.215, +0.059] | 13 / 20 / 33 | 0 | inconclusive |
| loci:digest − frames | car | claude-sonnet-5-5 | +0.158 [+0.115, +0.202] | 19 / 4 / 37 | 0 | b better |
| loci:digest − frames | home | claude-sonnet-5-5 | -0.185 [-0.269, -0.085] | 13 / 27 / 26 | 0 | b worse |
| loci:header − frames | car | claude-sonnet-5-5 | +0.103 [-0.010, +0.192] | 18 / 7 / 35 | 0 | inconclusive |
| loci:header − frames | home | claude-sonnet-5-5 | -0.102 [-0.212, -0.026] | 19 / 23 / 24 | 0 | inconclusive |
| loci:header+digest − frames | car | claude-sonnet-5-5 | +0.142 [+0.088, +0.193] | 19 / 4 / 37 | 0 | b better |
| loci:header+digest − frames | home | claude-sonnet-5-5 | -0.074 [-0.171, +0.033] | 15 / 21 / 30 | 0 | inconclusive |
| loci:plain − frames | car | claude-sonnet-5-5 | +0.157 [+0.090, +0.212] | 19 / 3 / 38 | 0 | b better |
| loci:plain − frames | home | claude-sonnet-5-5 | -0.177 [-0.277, -0.055] | 12 / 26 / 28 | 0 | b worse |

## Baselines

| family | chance | majority |
| --- | --- | --- |
| count | 0.423 | – |
| distance_now | 0.384 | – |
| ground_distance_now | 0.495 | – |
| heading | 0.25 | 0.786 |
| last_seen | 0.195 | – |
| looked_back | 0.5 | 0.65 |
| speed | 0.665 | – |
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
| car | claude-sonnet-5-5 | bare:plain | 60 | 23.5 | 15422 | 0-99: 15422 (60) | 108.4 | 12574 | 0.27 |
| car | claude-sonnet-5-5 | floor | 20 | 21.0 | 1820 | 0-99: 1820 (20) | -0.4 | 1829 | -0.27 |
| car | claude-sonnet-5-5 | frames | 60 | 23.5 | 9896 | 0-99: 9896 (60) | 295.8 | 2122 | 0.95 |
| car | claude-sonnet-5-5 | loci:digest | 60 | 22.0 | 14146 | 0-99: 14146 (60) | 25.8 | 13485 | 0.13 |
| car | claude-sonnet-5-5 | loci:header | 60 | 21.5 | 13805 | 0-99: 13805 (60) | 14.9 | 13424 | 0.08 |
| car | claude-sonnet-5-5 | loci:header+digest | 60 | 20.5 | 14180 | 0-99: 14180 (60) | 6.0 | 14028 | 0.04 |
| car | claude-sonnet-5-5 | loci:plain | 60 | 23.5 | 13977 | 0-99: 13977 (60) | -6.3 | 14142 | -0.03 |
| car | claude-sonnet-5-5 | log:plain | 60 | 23.5 | 7218 | 0-99: 7218 (60) | 204.7 | 1838 | 0.97 |
| home | claude-sonnet-5-5 | bare:plain | 66 | 170.0 | 20514 | 0-99: 18868 (9), 100-199: 19821 (28), 200-299: 21693 (29) | 22.4 | 16398 | 0.13 |
| home | claude-sonnet-5-5 | floor | 26 | 181.0 | 1826 | 0-99: 1821 (5), 100-199: 1820 (9), 200-299: 1833 (12) | 0.1 | 1816 | 0.18 |
| home | claude-sonnet-5-5 | frames | 66 | 170.0 | 8457 | 0-99: 5561 (9), 100-199: 8508 (28), 200-299: 9305 (29) | 17.0 | 5331 | 0.72 |
| home | claude-sonnet-5-5 | loci:digest | 66 | 186.5 | 20901 | 0-99: 13784 (9), 100-199: 16940 (28), 200-299: 21804 (24), 300+: 51555 (5) | 105.1 | 1528 | 0.35 |
| home | claude-sonnet-5-5 | loci:header | 66 | 163.5 | 13448 | 0-99: 12678 (9), 100-199: 13725 (28), 200-299: 13419 (29) | 1.1 | 13263 | 0.01 |
| home | claude-sonnet-5-5 | loci:header+digest | 66 | 167.0 | 14110 | 0-99: 12965 (10), 100-199: 14341 (37), 200-299: 14263 (19) | 16.6 | 11401 | 0.19 |
| home | claude-sonnet-5-5 | loci:plain | 66 | 170.0 | 19411 | 0-99: 14570 (9), 100-199: 19018 (28), 200-299: 21291 (29) | 35.4 | 12905 | 0.2 |
| home | claude-sonnet-5-5 | log:plain | 66 | 170.0 | 18790 | 0-99: 9468 (9), 100-199: 16752 (28), 200-299: 23651 (29) | 76.5 | 4725 | 0.97 |

## Gates

- all pass: False
- floor near chance: False {"count": {"floor": 0.0, "chance": 0.423, "n": 9, "near_chance": true}, "distance_now": {"floor": 0.0, "chance": 0.384, "n": 7, "near_chance": true}, "ground_distance_now": {"floor": 0.0, "chance": 0.495, "n": 1, "near_chance": true}, "heading": {"floor": 1.0, "chance": 0.25, "majority": 0.786, "n": 4, "near_chance": false}, "last_seen": {"floor": 0.0, "chance": 0.195, "n": 7, "near_chance": true}, "looked_back": {"floor": 0.5, "chance": 0.5, "majority": 0.65, "n": 2, "near_chance": true}, "speed": {"floor": 0.0, "chance": 0.665, "n": 6, "near_chance": true}, "vsi:object_abs_distance": {"floor": 0.0, "chance": 0.371, "n": 2, "near_chance": true}, "vsi:object_counting": {"floor": 0.133, "chance": 0.386, "n": 3, "near_chance": true}, "vsi:object_rel_direction_easy": {"floor": 0.0, "chance": 0.5, "majority": 0.5, "n": 3, "near_chance": true}, "vsi:object_rel_direction_hard": {"floor": 0.0, "chance": 0.25, "majority": 0.346, "n": 1, "near_chance": true}, "vsi:object_rel_direction_medium": {"floor": 0.0, "chance": 0.333, "majority": 0.4, "n": 1, "near_chance": true}}
- loci answers scoring above 0 without a loci call: 0
- schema failures: 0.0% (under 5%: True)
- leaks in messages: 0
- T0 families with code never answered: []

## Tapes

| package | tape | bcubed_f1 | labels_per_object | things_per_frame | range_share | recall |
| --- | --- | --- | --- | --- | --- | --- |
| car-seed1 | claude-sonnet-5-5-medium-metadata | 0.897 | 1.0 | 1.475 | 0.661 | 0.239 |
| car-seed1 | claude-sonnet-5-5-medium-metadata-digest | 1.0 | 1.0 | 1.1 | 0.909 | 0.234 |
| car-seed1 | claude-sonnet-5-5-medium-metadata-header | 0.938 | 1.0 | 1.625 | 0.6 | 0.229 |
| car-seed1 | claude-sonnet-5-5-medium-metadata-header+digest | 0.965 | 1.167 | 1.1 | 0.977 | 0.234 |
| car-seed10 | claude-sonnet-5-5-medium-metadata | 0.598 | 1.0 | 1.225 | 0.612 | 0.204 |
| car-seed10 | claude-sonnet-5-5-medium-metadata-digest | 0.701 | 1.0 | 1.05 | 0.714 | 0.21 |
| car-seed10 | claude-sonnet-5-5-medium-metadata-header | 0.671 | 1.0 | 1.175 | 1.0 | 0.199 |
| car-seed10 | claude-sonnet-5-5-medium-metadata-header+digest | 0.949 | 1.0 | 1.175 | 1.0 | 0.199 |
| car-seed11 | claude-sonnet-5-5-medium-metadata | 0.973 | 1.0 | 1.225 | 0.02 | 0.158 |
| car-seed11 | claude-sonnet-5-5-medium-metadata-digest | 0.97 | 1.0 | 0.85 | 0.706 | 0.141 |
| car-seed11 | claude-sonnet-5-5-medium-metadata-header | 0.97 | 1.0 | 0.8 | 0.812 | 0.141 |
| car-seed11 | claude-sonnet-5-5-medium-metadata-header+digest | 0.97 | 1.0 | 0.65 | 1.0 | 0.141 |
| car-seed2 | claude-sonnet-5-5-medium-metadata | 0.957 | 1.0 | 0.925 | 0.757 | 0.216 |
| car-seed2 | claude-sonnet-5-5-medium-metadata-digest | 0.964 | 1.0 | 0.925 | 0.757 | 0.216 |
| car-seed2 | claude-sonnet-5-5-medium-metadata-header | 0.955 | 1.0 | 0.9 | 1.0 | 0.21 |
| car-seed2 | claude-sonnet-5-5-medium-metadata-header+digest | 0.965 | 1.0 | 0.975 | 1.0 | 0.222 |
| car-seed3 | claude-sonnet-5-5-medium-metadata | 1.0 | 1.0 | 1.225 | 0.0 | 0.257 |
| car-seed3 | claude-sonnet-5-5-medium-metadata-digest | 0.91 | 1.0 | 1.375 | 0.709 | 0.267 |
| car-seed3 | claude-sonnet-5-5-medium-metadata-header | 0.883 | 1.0 | 1.25 | 1.0 | 0.262 |
| car-seed3 | claude-sonnet-5-5-medium-metadata-header+digest | 0.887 | 1.0 | 1.375 | 1.0 | 0.257 |
| car-seed4 | claude-sonnet-5-5-medium-metadata | 0.746 | 1.0 | 0.75 | 0.167 | 0.13 |
| car-seed4 | claude-sonnet-5-5-medium-metadata-digest | 0.956 | 1.0 | 0.95 | 0.684 | 0.153 |
| car-seed4 | claude-sonnet-5-5-medium-metadata-header | 0.591 | 1.0 | 0.75 | 1.0 | 0.13 |
| car-seed4 | claude-sonnet-5-5-medium-metadata-header+digest | 0.65 | 1.0 | 0.775 | 0.935 | 0.13 |
| car-seed6 | claude-sonnet-5-5-medium-metadata | 0.95 | 1.0 | 1.275 | 0.157 | 0.142 |
| car-seed6 | claude-sonnet-5-5-medium-metadata-digest | 0.95 | 1.0 | 1.6 | 0.297 | 0.142 |
| car-seed6 | claude-sonnet-5-5-medium-metadata-header | 0.868 | 1.0 | 0.9 | 1.0 | 0.142 |
| car-seed6 | claude-sonnet-5-5-medium-metadata-header+digest | 0.804 | 1.0 | 1.5 | 0.683 | 0.178 |
| car-seed7 | claude-sonnet-5-5-medium-metadata | 0.928 | 1.0 | 1.475 | 0.458 | 0.251 |
| car-seed7 | claude-sonnet-5-5-medium-metadata-digest | 0.809 | 1.0 | 1.4 | 0.5 | 0.234 |
| car-seed7 | claude-sonnet-5-5-medium-metadata-header | 0.902 | 1.111 | 1.825 | 1.0 | 0.269 |
| car-seed7 | claude-sonnet-5-5-medium-metadata-header+digest | 0.847 | 1.0 | 0.975 | 0.718 | 0.223 |
| car-seed8 | claude-sonnet-5-5-medium-metadata | 0.97 | 1.0 | 1.275 | 0.471 | 0.256 |
| car-seed8 | claude-sonnet-5-5-medium-metadata-digest | 1.0 | 1.0 | 1.175 | 0.511 | 0.233 |
| car-seed8 | claude-sonnet-5-5-medium-metadata-header | 0.97 | 1.0 | 1.3 | 0.981 | 0.256 |
| car-seed8 | claude-sonnet-5-5-medium-metadata-header+digest | 1.0 | 1.0 | 1.225 | 0.98 | 0.233 |
| car-seed9 | claude-sonnet-5-5-medium-metadata | 0.92 | 1.2 | 1.2 | 1.0 | 0.229 |
| car-seed9 | claude-sonnet-5-5-medium-metadata-digest | 0.883 | 1.0 | 1.075 | 0.698 | 0.214 |
| car-seed9 | claude-sonnet-5-5-medium-metadata-header | 0.911 | 1.2 | 1.0 | 1.0 | 0.229 |
| car-seed9 | claude-sonnet-5-5-medium-metadata-header+digest | 0.942 | 1.25 | 1.1 | 1.0 | 0.221 |
| home-42446103 | claude-sonnet-5-5-medium-metadata | 0.83 | 1.25 | 6.225 | 0.149 | 0.344 |
| home-42446103 | claude-sonnet-5-5-medium-metadata-digest | 0.906 | 1.043 | 7.55 | 0.02 | 0.395 |
| home-42446103 | claude-sonnet-5-5-medium-metadata-header | 0.842 | 1.053 | 5.7 | 1.0 | 0.338 |
| home-42446103 | claude-sonnet-5-5-medium-metadata-header+digest | 0.842 | 1.1 | 4.7 | 1.0 | 0.35 |
| home-42897538 | claude-sonnet-5-5-medium-metadata | 0.883 | 1.1 | 3.85 | 0.0 | 0.746 |
| home-42897538 | claude-sonnet-5-5-medium-metadata-digest | 0.848 | 1.1 | 3.975 | 0.333 | 0.73 |
| home-42897538 | claude-sonnet-5-5-medium-metadata-header | 0.861 | 1.1 | 3.75 | 1.0 | 0.746 |
| home-42897538 | claude-sonnet-5-5-medium-metadata-header+digest | 0.812 | 1.5 | 3.85 | 1.0 | 0.73 |
| home-42897541 | claude-sonnet-5-5-medium-metadata | 0.89 | 1.5 | 3.525 | 0.0 | 0.625 |
| home-42897541 | claude-sonnet-5-5-medium-metadata-digest | 0.788 | 1.556 | 4.55 | 0.033 | 0.661 |
| home-42897541 | claude-sonnet-5-5-medium-metadata-header | 0.853 | 1.429 | 3.725 | 0.638 | 0.607 |
| home-42897541 | claude-sonnet-5-5-medium-metadata-header+digest | 0.871 | 1.5 | 3.525 | 1.0 | 0.607 |
| home-42899461 | claude-sonnet-5-5-medium-metadata | 0.87 | 1.4 | 6.875 | 0.0 | 0.5 |
| home-42899461 | claude-sonnet-5-5-medium-metadata-digest | 0.9 | 1.067 | 5.675 | 0.0 | 0.447 |
| home-42899461 | claude-sonnet-5-5-medium-metadata-header | 0.888 | 1.4 | 5.6 | 0.004 | 0.457 |
| home-42899461 | claude-sonnet-5-5-medium-metadata-header+digest | 0.908 | 1.2 | 6.325 | 0.0 | 0.5 |
| home-45662924 | claude-sonnet-5-5-medium-metadata | 0.913 | 1.083 | 5.475 | 0.068 | 0.307 |
| home-45662924 | claude-sonnet-5-5-medium-metadata-digest | 0.872 | 1.071 | 5.6 | 0.0 | 0.324 |
| home-45662924 | claude-sonnet-5-5-medium-metadata-header | 0.905 | 1.0 | 5.35 | 0.925 | 0.302 |
| home-45662924 | claude-sonnet-5-5-medium-metadata-header+digest | 0.845 | 1.0 | 5.2 | 0.952 | 0.324 |
| home-47204552 | claude-sonnet-5-5-medium-metadata | 0.654 | 1.25 | 3.625 | 0.993 | 0.361 |
| home-47204552 | claude-sonnet-5-5-medium-metadata-digest | 0.716 | 1.294 | 3.6 | 0.986 | 0.38 |
| home-47204552 | claude-sonnet-5-5-medium-metadata-header | 0.719 | 1.062 | 3.6 | 0.993 | 0.404 |
| home-47204552 | claude-sonnet-5-5-medium-metadata-header+digest | 0.666 | 1.312 | 3.425 | 1.0 | 0.38 |
| home-47333452 | claude-sonnet-5-5-medium-metadata | 0.866 | 1.348 | 6.575 | 0.0 | 0.491 |
| home-47333452 | claude-sonnet-5-5-medium-metadata-digest | 0.841 | 1.381 | 6.6 | 0.0 | 0.485 |
| home-47333452 | claude-sonnet-5-5-medium-metadata-header | 0.814 | 1.409 | 5.925 | 0.561 | 0.449 |
| home-47333452 | claude-sonnet-5-5-medium-metadata-header+digest | 0.829 | 1.333 | 5.75 | 0.961 | 0.449 |
| home-47333457 | claude-sonnet-5-5-medium-metadata | 0.845 | 1.304 | 6.75 | 0.0 | 0.469 |
| home-47333457 | claude-sonnet-5-5-medium-metadata-digest | 0.809 | 1.429 | 5.8 | 0.0 | 0.49 |
| home-47333457 | claude-sonnet-5-5-medium-metadata-header | 0.786 | 1.286 | 5.625 | 1.0 | 0.434 |
| home-47333457 | claude-sonnet-5-5-medium-metadata-header+digest | 0.812 | 1.261 | 5.125 | 1.0 | 0.455 |
| home-47333898 | claude-sonnet-5-5-medium-metadata | 0.826 | 1.176 | 4.525 | 0.0 | 0.558 |
| home-47333898 | claude-sonnet-5-5-medium-metadata-digest | 0.787 | 1.235 | 4.775 | 0.0 | 0.548 |
| home-47333898 | claude-sonnet-5-5-medium-metadata-header | 0.725 | 1.188 | 4.4 | 1.0 | 0.51 |
| home-47333898 | claude-sonnet-5-5-medium-metadata-header+digest | 0.795 | 1.188 | 4.5 | 1.0 | 0.519 |
| home-47333899 | claude-sonnet-5-5-medium-metadata | 0.834 | 1.312 | 5.525 | 0.0 | 0.508 |
| home-47333899 | claude-sonnet-5-5-medium-metadata-digest | 0.748 | 1.4 | 5.55 | 0.0 | 0.476 |
| home-47333899 | claude-sonnet-5-5-medium-metadata-header | 0.752 | 1.267 | 5.1 | 1.0 | 0.46 |
| home-47333899 | claude-sonnet-5-5-medium-metadata-header+digest | 0.719 | 1.2 | 4.8 | 1.0 | 0.492 |
| home-47334103 | claude-sonnet-5-5-medium-metadata | 0.927 | 1.0 | 3.975 | 0.925 | 0.444 |
| home-47334103 | claude-sonnet-5-5-medium-metadata-digest | 0.914 | 1.167 | 3.8 | 0.974 | 0.431 |
| home-47334103 | claude-sonnet-5-5-medium-metadata-header | 0.862 | 1.077 | 3.775 | 1.0 | 0.431 |
| home-47334103 | claude-sonnet-5-5-medium-metadata-header+digest | 0.928 | 1.077 | 3.35 | 0.985 | 0.458 |
