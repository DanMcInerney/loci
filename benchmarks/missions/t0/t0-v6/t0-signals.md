# T0: the signals loci gave the writer

| scene | setting | refs | wrong | comparable | flagged | flag_rate | precision | recall | false_per_100 | candidate_right | corrected | followed | drift_attempts | drift_shown | drift_reused |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| car | all | 592 | 41 | 592 | 137 | 0.231 | 0.153 | 0.512 | 19.59 | 0.571 | 0 | 0 | 0 | 0 | 0 |
| car | all_recheck | 592 | 33 | 592 | 122 | 0.206 | 0.156 | 0.576 | 17.4 | 0.632 | 15 | 17 | 0 | 0 | 0 |
| car | all_signals | 592 | 35 | 592 | 99 | 0.167 | 0.182 | 0.514 | 13.68 | 0.667 | 15 | 14 | 78 | 76 | 58 |
| car | drift | 725 | 5 | 725 | 60 | 0.083 | 0.067 | 0.8 | 7.72 | 0.0 | 0 | 0 | 0 | 0 | 0 |
| car | drift_reuse | 725 | 5 | 725 | 33 | 0.046 | 0.121 | 0.8 | 4.0 | 0.0 | 0 | 0 | 86 | 83 | 67 |
| car | ideal | 725 | 5 | 725 | 14 | 0.019 | 0.214 | 0.6 | 1.52 | 0.0 | 0 | 0 | 0 | 0 | 0 |
| car | ref_error | 693 | 52 | 693 | 60 | 0.087 | 0.667 | 0.769 | 2.89 | 0.75 | 0 | 0 | 0 | 0 | 0 |
| car | ref_error_credulous | 693 | 38 | 693 | 44 | 0.063 | 0.75 | 0.868 | 1.59 | 0.879 | 0 | 44 | 0 | 0 | 0 |
| car | ref_error_recheck | 693 | 40 | 693 | 45 | 0.065 | 0.756 | 0.85 | 1.59 | 0.853 | 30 | 7 | 0 | 0 | 0 |
| home | all | 896 | 139 | 896 | 170 | 0.19 | 0.276 | 0.338 | 13.73 | 0.319 | 0 | 0 | 0 | 0 | 0 |
| home | all_recheck | 897 | 136 | 897 | 187 | 0.208 | 0.251 | 0.346 | 15.61 | 0.319 | 34 | 45 | 0 | 0 | 0 |
| home | all_signals | 897 | 135 | 897 | 133 | 0.148 | 0.444 | 0.437 | 8.25 | 0.237 | 47 | 27 | 228 | 217 | 167 |
| home | drift | 1095 | 72 | 1095 | 150 | 0.137 | 0.14 | 0.292 | 11.78 | 0.0 | 0 | 0 | 0 | 0 | 0 |
| home | drift_reuse | 1095 | 78 | 1095 | 64 | 0.058 | 0.297 | 0.244 | 4.11 | 0.0 | 0 | 0 | 276 | 261 | 208 |
| home | ideal | 1095 | 78 | 1095 | 23 | 0.021 | 0.652 | 0.192 | 0.73 | 0.0 | 0 | 0 | 0 | 0 | 0 |
| home | ref_error | 1024 | 127 | 1024 | 65 | 0.063 | 0.708 | 0.362 | 1.86 | 0.5 | 0 | 0 | 0 | 0 | 0 |
| home | ref_error_credulous | 1024 | 96 | 1024 | 42 | 0.041 | 0.786 | 0.344 | 0.88 | 0.576 | 0 | 42 | 0 | 0 | 0 |
| home | ref_error_recheck | 1024 | 109 | 1024 | 47 | 0.046 | 0.809 | 0.349 | 0.88 | 0.5 | 27 | 11 | 0 | 0 | 0 |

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
| car | all_signals | alt | 0.5 | 100 | 0.169 | 0.19 | 0.543 |
| car | all_signals | alt | 0.6 | 58 | 0.098 | 0.207 | 0.343 |
| car | all_signals | alt | 0.7 | 35 | 0.059 | 0.286 | 0.286 |
| car | all_signals | alt | 0.8 | 17 | 0.029 | 0.353 | 0.171 |
| car | all_signals | alt | 0.9 | 9 | 0.015 | 0.556 | 0.143 |
| car | all_signals | ref_p | 0.5 | 317 | 0.535 | 0.101 | 0.914 |
| car | all_signals | ref_p | 0.6 | 368 | 0.622 | 0.09 | 0.943 |
| car | all_signals | ref_p | 0.7 | 403 | 0.681 | 0.082 | 0.943 |
| car | all_signals | ref_p | 0.8 | 450 | 0.76 | 0.076 | 0.971 |
| car | all_signals | ref_p | 0.9 | 496 | 0.838 | 0.069 | 0.971 |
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
| car | drift_reuse | alt | 0.5 | 33 | 0.046 | 0.121 | 0.8 |
| car | drift_reuse | alt | 0.6 | 28 | 0.039 | 0.107 | 0.6 |
| car | drift_reuse | alt | 0.7 | 23 | 0.032 | 0.087 | 0.4 |
| car | drift_reuse | alt | 0.8 | 15 | 0.021 | 0.133 | 0.4 |
| car | drift_reuse | alt | 0.9 | 5 | 0.007 | 0.2 | 0.2 |
| car | drift_reuse | ref_p | 0.5 | 62 | 0.086 | 0.081 | 1.0 |
| car | drift_reuse | ref_p | 0.6 | 77 | 0.106 | 0.065 | 1.0 |
| car | drift_reuse | ref_p | 0.7 | 98 | 0.135 | 0.051 | 1.0 |
| car | drift_reuse | ref_p | 0.8 | 199 | 0.274 | 0.025 | 1.0 |
| car | drift_reuse | ref_p | 0.9 | 339 | 0.468 | 0.015 | 1.0 |
| car | ideal | alt | 0.5 | 14 | 0.019 | 0.214 | 0.6 |
| car | ideal | alt | 0.6 | 9 | 0.012 | 0.222 | 0.4 |
| car | ideal | alt | 0.7 | 4 | 0.006 | 0.25 | 0.2 |
| car | ideal | alt | 0.8 | 1 | 0.001 | 1.0 | 0.2 |
| car | ideal | alt | 0.9 | 0 | 0.0 | – | 0.0 |
| car | ideal | ref_p | 0.5 | 47 | 0.065 | 0.106 | 1.0 |
| car | ideal | ref_p | 0.6 | 61 | 0.084 | 0.082 | 1.0 |
| car | ideal | ref_p | 0.7 | 83 | 0.114 | 0.06 | 1.0 |
| car | ideal | ref_p | 0.8 | 186 | 0.257 | 0.027 | 1.0 |
| car | ideal | ref_p | 0.9 | 324 | 0.447 | 0.015 | 1.0 |
| car | ref_error | alt | 0.5 | 64 | 0.092 | 0.672 | 0.827 |
| car | ref_error | alt | 0.6 | 55 | 0.079 | 0.764 | 0.808 |
| car | ref_error | alt | 0.7 | 45 | 0.065 | 0.844 | 0.731 |
| car | ref_error | alt | 0.8 | 33 | 0.048 | 0.909 | 0.577 |
| car | ref_error | alt | 0.9 | 19 | 0.027 | 0.947 | 0.346 |
| car | ref_error | ref_p | 0.5 | 112 | 0.162 | 0.464 | 1.0 |
| car | ref_error | ref_p | 0.6 | 128 | 0.185 | 0.406 | 1.0 |
| car | ref_error | ref_p | 0.7 | 156 | 0.225 | 0.333 | 1.0 |
| car | ref_error | ref_p | 0.8 | 251 | 0.362 | 0.207 | 1.0 |
| car | ref_error | ref_p | 0.9 | 361 | 0.521 | 0.144 | 1.0 |
| car | ref_error_credulous | alt | 0.5 | 48 | 0.069 | 0.75 | 0.947 |
| car | ref_error_credulous | alt | 0.6 | 42 | 0.061 | 0.81 | 0.895 |
| car | ref_error_credulous | alt | 0.7 | 38 | 0.055 | 0.868 | 0.868 |
| car | ref_error_credulous | alt | 0.8 | 26 | 0.038 | 0.962 | 0.658 |
| car | ref_error_credulous | alt | 0.9 | 19 | 0.027 | 1.0 | 0.5 |
| car | ref_error_credulous | ref_p | 0.5 | 81 | 0.117 | 0.469 | 1.0 |
| car | ref_error_credulous | ref_p | 0.6 | 96 | 0.139 | 0.396 | 1.0 |
| car | ref_error_credulous | ref_p | 0.7 | 121 | 0.175 | 0.314 | 1.0 |
| car | ref_error_credulous | ref_p | 0.8 | 217 | 0.313 | 0.175 | 1.0 |
| car | ref_error_credulous | ref_p | 0.9 | 342 | 0.494 | 0.111 | 1.0 |
| car | ref_error_recheck | alt | 0.5 | 49 | 0.071 | 0.755 | 0.925 |
| car | ref_error_recheck | alt | 0.6 | 43 | 0.062 | 0.814 | 0.875 |
| car | ref_error_recheck | alt | 0.7 | 38 | 0.055 | 0.868 | 0.825 |
| car | ref_error_recheck | alt | 0.8 | 26 | 0.038 | 0.962 | 0.625 |
| car | ref_error_recheck | alt | 0.9 | 19 | 0.027 | 1.0 | 0.475 |
| car | ref_error_recheck | ref_p | 0.5 | 83 | 0.12 | 0.482 | 1.0 |
| car | ref_error_recheck | ref_p | 0.6 | 97 | 0.14 | 0.412 | 1.0 |
| car | ref_error_recheck | ref_p | 0.7 | 117 | 0.169 | 0.342 | 1.0 |
| car | ref_error_recheck | ref_p | 0.8 | 217 | 0.313 | 0.184 | 1.0 |
| car | ref_error_recheck | ref_p | 0.9 | 339 | 0.489 | 0.118 | 1.0 |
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
| home | all_signals | alt | 0.5 | 143 | 0.159 | 0.469 | 0.496 |
| home | all_signals | alt | 0.6 | 91 | 0.101 | 0.484 | 0.326 |
| home | all_signals | alt | 0.7 | 50 | 0.056 | 0.5 | 0.185 |
| home | all_signals | alt | 0.8 | 23 | 0.026 | 0.609 | 0.104 |
| home | all_signals | alt | 0.9 | 11 | 0.012 | 0.545 | 0.044 |
| home | all_signals | ref_p | 0.5 | 247 | 0.275 | 0.393 | 0.719 |
| home | all_signals | ref_p | 0.6 | 311 | 0.347 | 0.341 | 0.785 |
| home | all_signals | ref_p | 0.7 | 353 | 0.394 | 0.309 | 0.807 |
| home | all_signals | ref_p | 0.8 | 401 | 0.447 | 0.294 | 0.874 |
| home | all_signals | ref_p | 0.9 | 471 | 0.525 | 0.272 | 0.948 |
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
| home | drift_reuse | alt | 0.5 | 67 | 0.061 | 0.328 | 0.282 |
| home | drift_reuse | alt | 0.6 | 46 | 0.042 | 0.413 | 0.244 |
| home | drift_reuse | alt | 0.7 | 32 | 0.029 | 0.5 | 0.205 |
| home | drift_reuse | alt | 0.8 | 17 | 0.016 | 0.412 | 0.09 |
| home | drift_reuse | alt | 0.9 | 7 | 0.006 | 0.429 | 0.038 |
| home | drift_reuse | ref_p | 0.5 | 120 | 0.11 | 0.317 | 0.487 |
| home | drift_reuse | ref_p | 0.6 | 179 | 0.163 | 0.251 | 0.577 |
| home | drift_reuse | ref_p | 0.7 | 245 | 0.224 | 0.233 | 0.731 |
| home | drift_reuse | ref_p | 0.8 | 311 | 0.284 | 0.219 | 0.872 |
| home | drift_reuse | ref_p | 0.9 | 391 | 0.357 | 0.187 | 0.936 |
| home | ideal | alt | 0.5 | 27 | 0.025 | 0.704 | 0.244 |
| home | ideal | alt | 0.6 | 18 | 0.016 | 0.889 | 0.205 |
| home | ideal | alt | 0.7 | 16 | 0.015 | 0.938 | 0.192 |
| home | ideal | alt | 0.8 | 8 | 0.007 | 0.875 | 0.09 |
| home | ideal | alt | 0.9 | 4 | 0.004 | 0.75 | 0.038 |
| home | ideal | ref_p | 0.5 | 65 | 0.059 | 0.538 | 0.449 |
| home | ideal | ref_p | 0.6 | 133 | 0.121 | 0.331 | 0.564 |
| home | ideal | ref_p | 0.7 | 200 | 0.183 | 0.285 | 0.731 |
| home | ideal | ref_p | 0.8 | 282 | 0.258 | 0.241 | 0.872 |
| home | ideal | ref_p | 0.9 | 360 | 0.329 | 0.203 | 0.936 |
| home | ref_error | alt | 0.5 | 77 | 0.075 | 0.753 | 0.457 |
| home | ref_error | alt | 0.6 | 55 | 0.054 | 0.836 | 0.362 |
| home | ref_error | alt | 0.7 | 42 | 0.041 | 0.833 | 0.276 |
| home | ref_error | alt | 0.8 | 29 | 0.028 | 0.793 | 0.181 |
| home | ref_error | alt | 0.9 | 21 | 0.021 | 0.762 | 0.126 |
| home | ref_error | ref_p | 0.5 | 148 | 0.145 | 0.595 | 0.693 |
| home | ref_error | ref_p | 0.6 | 218 | 0.213 | 0.431 | 0.74 |
| home | ref_error | ref_p | 0.7 | 297 | 0.29 | 0.36 | 0.843 |
| home | ref_error | ref_p | 0.8 | 385 | 0.376 | 0.301 | 0.913 |
| home | ref_error | ref_p | 0.9 | 462 | 0.451 | 0.266 | 0.969 |
| home | ref_error_credulous | alt | 0.5 | 54 | 0.053 | 0.833 | 0.469 |
| home | ref_error_credulous | alt | 0.6 | 38 | 0.037 | 0.947 | 0.375 |
| home | ref_error_credulous | alt | 0.7 | 31 | 0.03 | 0.968 | 0.312 |
| home | ref_error_credulous | alt | 0.8 | 23 | 0.022 | 0.957 | 0.229 |
| home | ref_error_credulous | alt | 0.9 | 15 | 0.015 | 1.0 | 0.156 |
| home | ref_error_credulous | ref_p | 0.5 | 102 | 0.1 | 0.667 | 0.708 |
| home | ref_error_credulous | ref_p | 0.6 | 163 | 0.159 | 0.442 | 0.75 |
| home | ref_error_credulous | ref_p | 0.7 | 243 | 0.237 | 0.321 | 0.812 |
| home | ref_error_credulous | ref_p | 0.8 | 319 | 0.312 | 0.266 | 0.885 |
| home | ref_error_credulous | ref_p | 0.9 | 394 | 0.385 | 0.226 | 0.927 |
| home | ref_error_recheck | alt | 0.5 | 59 | 0.058 | 0.847 | 0.459 |
| home | ref_error_recheck | alt | 0.6 | 40 | 0.039 | 0.975 | 0.358 |
| home | ref_error_recheck | alt | 0.7 | 32 | 0.031 | 0.969 | 0.284 |
| home | ref_error_recheck | alt | 0.8 | 23 | 0.022 | 0.957 | 0.202 |
| home | ref_error_recheck | alt | 0.9 | 15 | 0.015 | 1.0 | 0.138 |
| home | ref_error_recheck | ref_p | 0.5 | 105 | 0.103 | 0.667 | 0.642 |
| home | ref_error_recheck | ref_p | 0.6 | 168 | 0.164 | 0.452 | 0.697 |
| home | ref_error_recheck | ref_p | 0.7 | 253 | 0.247 | 0.348 | 0.807 |
| home | ref_error_recheck | ref_p | 0.8 | 333 | 0.325 | 0.288 | 0.881 |
| home | ref_error_recheck | ref_p | 0.9 | 406 | 0.396 | 0.251 | 0.936 |
