# T0: the signals loci gave the writer

| scene | setting | refs | wrong | comparable | flagged | flag_rate | precision | recall | false_per_100 | candidate_right | corrected | followed | drift_attempts | drift_shown | drift_reused | things_per_object |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| car | all | 592 | 41 | 592 | 137 | 0.231 | 0.153 | 0.512 | 19.59 | 0.571 | 0 | 0 | 0 | 0 | 0 | 1.078 |
| car | all_recheck | 592 | 33 | 592 | 122 | 0.206 | 0.156 | 0.576 | 17.4 | 0.632 | 15 | 17 | 0 | 0 | 0 | 1.121 |
| car | all_signals | 592 | 35 | 592 | 97 | 0.164 | 0.186 | 0.514 | 13.34 | 0.667 | 15 | 14 | 78 | 78 | 60 | 1.095 |
| car | drift | 725 | 5 | 725 | 60 | 0.083 | 0.067 | 0.8 | 7.72 | 0.0 | 0 | 0 | 0 | 0 | 0 | 0.992 |
| car | drift_reuse | 725 | 5 | 725 | 30 | 0.041 | 0.1 | 0.6 | 3.72 | 0.0 | 0 | 0 | 87 | 87 | 71 | 0.987 |
| home | all | 896 | 139 | 896 | 170 | 0.19 | 0.276 | 0.338 | 13.73 | 0.319 | 0 | 0 | 0 | 0 | 0 | 0.913 |
| home | all_recheck | 897 | 136 | 897 | 187 | 0.208 | 0.251 | 0.346 | 15.61 | 0.319 | 34 | 45 | 0 | 0 | 0 | 0.961 |
| home | all_signals | 897 | 135 | 897 | 124 | 0.138 | 0.476 | 0.437 | 7.25 | 0.237 | 47 | 25 | 230 | 230 | 175 | 0.904 |
| home | drift | 1095 | 72 | 1095 | 150 | 0.137 | 0.14 | 0.292 | 11.78 | 0.0 | 0 | 0 | 0 | 0 | 0 | 0.948 |
| home | drift_reuse | 1095 | 78 | 1095 | 61 | 0.056 | 0.311 | 0.244 | 3.84 | 0.0 | 0 | 0 | 282 | 282 | 226 | 0.927 |

Threshold sweep (rule: `alt` = loci's alternative has p above; `ref_p` = the ref's own p below):

| scene | setting | rule | p | flagged | flag_rate | precision | recall |
| --- | --- | --- | --- | --- | --- | --- | --- |
| car | all | alt | 0.5 | 137 | 0.231 | 0.153 | 0.512 |
| car | all | alt | 0.6 | 83 | 0.14 | 0.145 | 0.293 |
| car | all | alt | 0.7 | 54 | 0.091 | 0.167 | 0.22 |
| car | all | alt | 0.8 | 22 | 0.037 | 0.273 | 0.146 |
| car | all | alt | 0.9 | 12 | 0.02 | 0.417 | 0.122 |
| car | all | ref_p | 0.5 | 348 | 0.588 | 0.112 | 0.951 |
| car | all | ref_p | 0.6 | 398 | 0.672 | 0.101 | 0.976 |
| car | all | ref_p | 0.7 | 439 | 0.742 | 0.091 | 0.976 |
| car | all | ref_p | 0.8 | 483 | 0.816 | 0.085 | 1.0 |
| car | all | ref_p | 0.9 | 524 | 0.885 | 0.078 | 1.0 |
| car | all_recheck | alt | 0.5 | 122 | 0.206 | 0.156 | 0.576 |
| car | all_recheck | alt | 0.6 | 77 | 0.13 | 0.143 | 0.333 |
| car | all_recheck | alt | 0.7 | 51 | 0.086 | 0.176 | 0.273 |
| car | all_recheck | alt | 0.8 | 18 | 0.03 | 0.278 | 0.152 |
| car | all_recheck | alt | 0.9 | 10 | 0.017 | 0.5 | 0.152 |
| car | all_recheck | ref_p | 0.5 | 339 | 0.573 | 0.088 | 0.909 |
| car | all_recheck | ref_p | 0.6 | 393 | 0.664 | 0.079 | 0.939 |
| car | all_recheck | ref_p | 0.7 | 429 | 0.725 | 0.072 | 0.939 |
| car | all_recheck | ref_p | 0.8 | 477 | 0.806 | 0.067 | 0.97 |
| car | all_recheck | ref_p | 0.9 | 528 | 0.892 | 0.061 | 0.97 |
| car | all_signals | alt | 0.5 | 98 | 0.166 | 0.194 | 0.543 |
| car | all_signals | alt | 0.6 | 57 | 0.096 | 0.211 | 0.343 |
| car | all_signals | alt | 0.7 | 33 | 0.056 | 0.303 | 0.286 |
| car | all_signals | alt | 0.8 | 15 | 0.025 | 0.4 | 0.171 |
| car | all_signals | alt | 0.9 | 9 | 0.015 | 0.556 | 0.143 |
| car | all_signals | ref_p | 0.5 | 314 | 0.53 | 0.102 | 0.914 |
| car | all_signals | ref_p | 0.6 | 364 | 0.615 | 0.091 | 0.943 |
| car | all_signals | ref_p | 0.7 | 400 | 0.676 | 0.083 | 0.943 |
| car | all_signals | ref_p | 0.8 | 448 | 0.757 | 0.076 | 0.971 |
| car | all_signals | ref_p | 0.9 | 493 | 0.833 | 0.069 | 0.971 |
| car | drift | alt | 0.5 | 60 | 0.083 | 0.067 | 0.8 |
| car | drift | alt | 0.6 | 54 | 0.074 | 0.056 | 0.6 |
| car | drift | alt | 0.7 | 47 | 0.065 | 0.043 | 0.4 |
| car | drift | alt | 0.8 | 41 | 0.057 | 0.049 | 0.4 |
| car | drift | alt | 0.9 | 20 | 0.028 | 0.05 | 0.2 |
| car | drift | ref_p | 0.5 | 86 | 0.119 | 0.058 | 1.0 |
| car | drift | ref_p | 0.6 | 104 | 0.143 | 0.048 | 1.0 |
| car | drift | ref_p | 0.7 | 124 | 0.171 | 0.04 | 1.0 |
| car | drift | ref_p | 0.8 | 224 | 0.309 | 0.022 | 1.0 |
| car | drift | ref_p | 0.9 | 375 | 0.517 | 0.013 | 1.0 |
| car | drift_reuse | alt | 0.5 | 30 | 0.041 | 0.1 | 0.6 |
| car | drift_reuse | alt | 0.6 | 25 | 0.034 | 0.08 | 0.4 |
| car | drift_reuse | alt | 0.7 | 20 | 0.028 | 0.05 | 0.2 |
| car | drift_reuse | alt | 0.8 | 12 | 0.017 | 0.083 | 0.2 |
| car | drift_reuse | alt | 0.9 | 4 | 0.006 | 0.0 | 0.0 |
| car | drift_reuse | ref_p | 0.5 | 60 | 0.083 | 0.083 | 1.0 |
| car | drift_reuse | ref_p | 0.6 | 75 | 0.103 | 0.067 | 1.0 |
| car | drift_reuse | ref_p | 0.7 | 96 | 0.132 | 0.052 | 1.0 |
| car | drift_reuse | ref_p | 0.8 | 199 | 0.274 | 0.025 | 1.0 |
| car | drift_reuse | ref_p | 0.9 | 337 | 0.465 | 0.015 | 1.0 |
| home | all | alt | 0.5 | 179 | 0.2 | 0.302 | 0.388 |
| home | all | alt | 0.6 | 97 | 0.108 | 0.33 | 0.23 |
| home | all | alt | 0.7 | 55 | 0.061 | 0.382 | 0.151 |
| home | all | alt | 0.8 | 32 | 0.036 | 0.406 | 0.094 |
| home | all | alt | 0.9 | 16 | 0.018 | 0.438 | 0.05 |
| home | all | ref_p | 0.5 | 309 | 0.345 | 0.275 | 0.612 |
| home | all | ref_p | 0.6 | 364 | 0.406 | 0.269 | 0.705 |
| home | all | ref_p | 0.7 | 398 | 0.444 | 0.261 | 0.748 |
| home | all | ref_p | 0.8 | 446 | 0.498 | 0.256 | 0.82 |
| home | all | ref_p | 0.9 | 514 | 0.574 | 0.251 | 0.928 |
| home | all_recheck | alt | 0.5 | 200 | 0.223 | 0.29 | 0.426 |
| home | all_recheck | alt | 0.6 | 128 | 0.143 | 0.328 | 0.309 |
| home | all_recheck | alt | 0.7 | 78 | 0.087 | 0.372 | 0.213 |
| home | all_recheck | alt | 0.8 | 50 | 0.056 | 0.42 | 0.154 |
| home | all_recheck | alt | 0.9 | 22 | 0.025 | 0.364 | 0.059 |
| home | all_recheck | ref_p | 0.5 | 315 | 0.351 | 0.267 | 0.618 |
| home | all_recheck | ref_p | 0.6 | 364 | 0.406 | 0.261 | 0.699 |
| home | all_recheck | ref_p | 0.7 | 410 | 0.457 | 0.249 | 0.75 |
| home | all_recheck | ref_p | 0.8 | 455 | 0.507 | 0.246 | 0.824 |
| home | all_recheck | ref_p | 0.9 | 518 | 0.577 | 0.239 | 0.912 |
| home | all_signals | alt | 0.5 | 134 | 0.149 | 0.5 | 0.496 |
| home | all_signals | alt | 0.6 | 84 | 0.094 | 0.524 | 0.326 |
| home | all_signals | alt | 0.7 | 44 | 0.049 | 0.568 | 0.185 |
| home | all_signals | alt | 0.8 | 19 | 0.021 | 0.737 | 0.104 |
| home | all_signals | alt | 0.9 | 8 | 0.009 | 0.75 | 0.044 |
| home | all_signals | ref_p | 0.5 | 239 | 0.266 | 0.406 | 0.719 |
| home | all_signals | ref_p | 0.6 | 303 | 0.338 | 0.35 | 0.785 |
| home | all_signals | ref_p | 0.7 | 345 | 0.385 | 0.316 | 0.807 |
| home | all_signals | ref_p | 0.8 | 393 | 0.438 | 0.3 | 0.874 |
| home | all_signals | ref_p | 0.9 | 463 | 0.516 | 0.276 | 0.948 |
| home | drift | alt | 0.5 | 152 | 0.139 | 0.151 | 0.319 |
| home | drift | alt | 0.6 | 112 | 0.102 | 0.152 | 0.236 |
| home | drift | alt | 0.7 | 72 | 0.066 | 0.194 | 0.194 |
| home | drift | alt | 0.8 | 34 | 0.031 | 0.176 | 0.083 |
| home | drift | alt | 0.9 | 15 | 0.014 | 0.267 | 0.056 |
| home | drift | ref_p | 0.5 | 218 | 0.199 | 0.188 | 0.569 |
| home | drift | ref_p | 0.6 | 266 | 0.243 | 0.188 | 0.694 |
| home | drift | ref_p | 0.7 | 320 | 0.292 | 0.184 | 0.819 |
| home | drift | ref_p | 0.8 | 374 | 0.342 | 0.174 | 0.903 |
| home | drift | ref_p | 0.9 | 442 | 0.404 | 0.156 | 0.958 |
| home | drift_reuse | alt | 0.5 | 64 | 0.058 | 0.344 | 0.282 |
| home | drift_reuse | alt | 0.6 | 44 | 0.04 | 0.432 | 0.244 |
| home | drift_reuse | alt | 0.7 | 31 | 0.028 | 0.516 | 0.205 |
| home | drift_reuse | alt | 0.8 | 16 | 0.015 | 0.438 | 0.09 |
| home | drift_reuse | alt | 0.9 | 7 | 0.006 | 0.429 | 0.038 |
| home | drift_reuse | ref_p | 0.5 | 114 | 0.104 | 0.333 | 0.487 |
| home | drift_reuse | ref_p | 0.6 | 173 | 0.158 | 0.26 | 0.577 |
| home | drift_reuse | ref_p | 0.7 | 239 | 0.218 | 0.238 | 0.731 |
| home | drift_reuse | ref_p | 0.8 | 306 | 0.279 | 0.222 | 0.872 |
| home | drift_reuse | ref_p | 0.9 | 387 | 0.353 | 0.189 | 0.936 |
