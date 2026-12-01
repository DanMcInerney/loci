# T0: the signals loci gave the writer

| scene | setting | refs | wrong | comparable | flagged | flag_rate | precision | recall | false_per_100 | candidate_right | corrected | followed | drift_attempts | drift_shown | drift_reused | things_per_object |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| car | ref_error | 883 | 80 | 883 | 102 | 0.116 | 0.667 | 0.85 | 3.85 | 0.868 | 0 | 0 | 0 | 0 | 0 | 1.16 |
| car | ref_error_credulous | 883 | 71 | 883 | 85 | 0.096 | 0.765 | 0.915 | 2.27 | 0.938 | 0 | 85 | 0 | 0 | 0 | 1.042 |
| car | ref_error_recheck | 883 | 69 | 883 | 86 | 0.097 | 0.756 | 0.942 | 2.38 | 0.938 | 54 | 16 | 0 | 0 | 0 | 1.017 |
| home | ref_error | 1272 | 128 | 1272 | 189 | 0.149 | 0.508 | 0.75 | 7.31 | 0.927 | 0 | 0 | 0 | 0 | 0 | 1.379 |
| home | ref_error_credulous | 1272 | 152 | 1272 | 142 | 0.112 | 0.761 | 0.711 | 2.67 | 0.861 | 0 | 142 | 0 | 0 | 0 | 1.009 |
| home | ref_error_recheck | 1272 | 114 | 1272 | 136 | 0.107 | 0.721 | 0.86 | 2.99 | 0.98 | 77 | 25 | 0 | 0 | 0 | 1.047 |

Threshold sweep (rule: `alt` = loci's alternative has p above; `ref_p` = the ref's own p below):

| scene | setting | rule | p | flagged | flag_rate | precision | recall |
| --- | --- | --- | --- | --- | --- | --- | --- |
| car | ref_error | alt | 0.5 | 102 | 0.116 | 0.667 | 0.85 |
| car | ref_error | alt | 0.6 | 70 | 0.079 | 0.786 | 0.688 |
| car | ref_error | alt | 0.7 | 64 | 0.072 | 0.812 | 0.65 |
| car | ref_error | alt | 0.8 | 46 | 0.052 | 0.935 | 0.537 |
| car | ref_error | alt | 0.9 | 31 | 0.035 | 0.968 | 0.375 |
| car | ref_error | ref_p | 0.5 | 121 | 0.137 | 0.397 | 0.6 |
| car | ref_error | ref_p | 0.6 | 151 | 0.171 | 0.318 | 0.6 |
| car | ref_error | ref_p | 0.7 | 195 | 0.221 | 0.246 | 0.6 |
| car | ref_error | ref_p | 0.8 | 301 | 0.341 | 0.159 | 0.6 |
| car | ref_error | ref_p | 0.9 | 405 | 0.459 | 0.119 | 0.6 |
| car | ref_error_credulous | alt | 0.5 | 85 | 0.096 | 0.765 | 0.915 |
| car | ref_error_credulous | alt | 0.6 | 73 | 0.083 | 0.849 | 0.873 |
| car | ref_error_credulous | alt | 0.7 | 64 | 0.072 | 0.938 | 0.845 |
| car | ref_error_credulous | alt | 0.8 | 49 | 0.055 | 0.98 | 0.676 |
| car | ref_error_credulous | alt | 0.9 | 37 | 0.042 | 1.0 | 0.521 |
| car | ref_error_credulous | ref_p | 0.5 | 83 | 0.094 | 0.47 | 0.549 |
| car | ref_error_credulous | ref_p | 0.6 | 98 | 0.111 | 0.398 | 0.549 |
| car | ref_error_credulous | ref_p | 0.7 | 126 | 0.143 | 0.31 | 0.549 |
| car | ref_error_credulous | ref_p | 0.8 | 224 | 0.254 | 0.174 | 0.549 |
| car | ref_error_credulous | ref_p | 0.9 | 343 | 0.388 | 0.114 | 0.549 |
| car | ref_error_recheck | alt | 0.5 | 86 | 0.097 | 0.756 | 0.942 |
| car | ref_error_recheck | alt | 0.6 | 73 | 0.083 | 0.849 | 0.899 |
| car | ref_error_recheck | alt | 0.7 | 65 | 0.074 | 0.923 | 0.87 |
| car | ref_error_recheck | alt | 0.8 | 49 | 0.055 | 0.98 | 0.696 |
| car | ref_error_recheck | alt | 0.9 | 38 | 0.043 | 1.0 | 0.551 |
| car | ref_error_recheck | ref_p | 0.5 | 81 | 0.092 | 0.457 | 0.536 |
| car | ref_error_recheck | ref_p | 0.6 | 96 | 0.109 | 0.385 | 0.536 |
| car | ref_error_recheck | ref_p | 0.7 | 123 | 0.139 | 0.301 | 0.536 |
| car | ref_error_recheck | ref_p | 0.8 | 218 | 0.247 | 0.17 | 0.536 |
| car | ref_error_recheck | ref_p | 0.9 | 335 | 0.379 | 0.11 | 0.536 |
| home | ref_error | alt | 0.5 | 189 | 0.149 | 0.508 | 0.75 |
| home | ref_error | alt | 0.6 | 120 | 0.094 | 0.642 | 0.602 |
| home | ref_error | alt | 0.7 | 89 | 0.07 | 0.719 | 0.5 |
| home | ref_error | alt | 0.8 | 75 | 0.059 | 0.787 | 0.461 |
| home | ref_error | alt | 0.9 | 58 | 0.046 | 0.828 | 0.375 |
| home | ref_error | ref_p | 0.5 | 279 | 0.219 | 0.211 | 0.461 |
| home | ref_error | ref_p | 0.6 | 394 | 0.31 | 0.15 | 0.461 |
| home | ref_error | ref_p | 0.7 | 460 | 0.362 | 0.128 | 0.461 |
| home | ref_error | ref_p | 0.8 | 544 | 0.428 | 0.108 | 0.461 |
| home | ref_error | ref_p | 0.9 | 611 | 0.48 | 0.097 | 0.461 |
| home | ref_error_credulous | alt | 0.5 | 142 | 0.112 | 0.761 | 0.711 |
| home | ref_error_credulous | alt | 0.6 | 122 | 0.096 | 0.811 | 0.651 |
| home | ref_error_credulous | alt | 0.7 | 107 | 0.084 | 0.832 | 0.586 |
| home | ref_error_credulous | alt | 0.8 | 92 | 0.072 | 0.859 | 0.52 |
| home | ref_error_credulous | alt | 0.9 | 72 | 0.057 | 0.903 | 0.428 |
| home | ref_error_credulous | ref_p | 0.5 | 119 | 0.094 | 0.513 | 0.401 |
| home | ref_error_credulous | ref_p | 0.6 | 182 | 0.143 | 0.346 | 0.414 |
| home | ref_error_credulous | ref_p | 0.7 | 253 | 0.199 | 0.269 | 0.447 |
| home | ref_error_credulous | ref_p | 0.8 | 334 | 0.263 | 0.216 | 0.474 |
| home | ref_error_credulous | ref_p | 0.9 | 410 | 0.322 | 0.183 | 0.493 |
| home | ref_error_recheck | alt | 0.5 | 136 | 0.107 | 0.721 | 0.86 |
| home | ref_error_recheck | alt | 0.6 | 118 | 0.093 | 0.771 | 0.798 |
| home | ref_error_recheck | alt | 0.7 | 100 | 0.079 | 0.82 | 0.719 |
| home | ref_error_recheck | alt | 0.8 | 89 | 0.07 | 0.865 | 0.675 |
| home | ref_error_recheck | alt | 0.9 | 68 | 0.053 | 0.912 | 0.544 |
| home | ref_error_recheck | ref_p | 0.5 | 118 | 0.093 | 0.373 | 0.386 |
| home | ref_error_recheck | ref_p | 0.6 | 197 | 0.155 | 0.223 | 0.386 |
| home | ref_error_recheck | ref_p | 0.7 | 267 | 0.21 | 0.165 | 0.386 |
| home | ref_error_recheck | ref_p | 0.8 | 355 | 0.279 | 0.124 | 0.386 |
| home | ref_error_recheck | ref_p | 0.9 | 432 | 0.34 | 0.104 | 0.395 |
