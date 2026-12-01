# T0: the signals loci gave the writer

| scene | setting | refs | wrong | comparable | flagged | flag_rate | precision | recall | false_per_100 | candidate_right | corrected | followed | drift_attempts | drift_shown | drift_reused |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| car | all | 3034 | 405 | 3034 | 380 | 0.125 | 0.226 | 0.212 | 9.69 | 0.488 | 0 | 0 | 0 | 0 | 0 |
| car | all_recheck | 3034 | 342 | 3034 | 276 | 0.091 | 0.214 | 0.173 | 7.15 | 0.644 | 51 | 51 | 0 | 0 | 0 |
| car | ref_error | 3434 | 496 | 3434 | 597 | 0.174 | 0.484 | 0.583 | 8.97 | 0.799 | 0 | 0 | 0 | 0 | 0 |
| car | ref_error_recheck | 3434 | 199 | 3434 | 240 | 0.07 | 0.562 | 0.678 | 3.06 | 0.978 | 108 | 39 | 0 | 0 | 0 |

Threshold sweep (rule: `alt` = loci's alternative has p above; `ref_p` = the ref's own p below):

| scene | setting | rule | p | flagged | flag_rate | precision | recall |
| --- | --- | --- | --- | --- | --- | --- | --- |
| car | all | alt | 0.5 | 385 | 0.127 | 0.234 | 0.222 |
| car | all | alt | 0.6 | 174 | 0.057 | 0.241 | 0.104 |
| car | all | alt | 0.7 | 85 | 0.028 | 0.188 | 0.04 |
| car | all | alt | 0.8 | 14 | 0.005 | 0.286 | 0.01 |
| car | all | alt | 0.9 | 3 | 0.001 | 0.333 | 0.002 |
| car | all | ref_p | 0.5 | 2653 | 0.874 | 0.151 | 0.988 |
| car | all | ref_p | 0.6 | 2779 | 0.916 | 0.145 | 0.993 |
| car | all | ref_p | 0.7 | 2875 | 0.948 | 0.14 | 0.995 |
| car | all | ref_p | 0.8 | 2932 | 0.966 | 0.138 | 0.998 |
| car | all | ref_p | 0.9 | 2996 | 0.987 | 0.135 | 1.0 |
| car | all_recheck | alt | 0.5 | 282 | 0.093 | 0.23 | 0.19 |
| car | all_recheck | alt | 0.6 | 117 | 0.039 | 0.299 | 0.102 |
| car | all_recheck | alt | 0.7 | 63 | 0.021 | 0.333 | 0.061 |
| car | all_recheck | alt | 0.8 | 16 | 0.005 | 0.5 | 0.023 |
| car | all_recheck | alt | 0.9 | 2 | 0.001 | 0.5 | 0.003 |
| car | all_recheck | ref_p | 0.5 | 2573 | 0.848 | 0.131 | 0.985 |
| car | all_recheck | ref_p | 0.6 | 2719 | 0.896 | 0.125 | 0.991 |
| car | all_recheck | ref_p | 0.7 | 2821 | 0.93 | 0.12 | 0.991 |
| car | all_recheck | ref_p | 0.8 | 2909 | 0.959 | 0.118 | 1.0 |
| car | all_recheck | ref_p | 0.9 | 2982 | 0.983 | 0.115 | 1.0 |
| car | ref_error | alt | 0.5 | 631 | 0.184 | 0.51 | 0.649 |
| car | ref_error | alt | 0.6 | 433 | 0.126 | 0.61 | 0.532 |
| car | ref_error | alt | 0.7 | 327 | 0.095 | 0.636 | 0.419 |
| car | ref_error | alt | 0.8 | 131 | 0.038 | 0.908 | 0.24 |
| car | ref_error | alt | 0.9 | 56 | 0.016 | 0.929 | 0.105 |
| car | ref_error | ref_p | 0.5 | 1350 | 0.393 | 0.365 | 0.994 |
| car | ref_error | ref_p | 0.6 | 1558 | 0.454 | 0.317 | 0.996 |
| car | ref_error | ref_p | 0.7 | 1757 | 0.512 | 0.281 | 0.996 |
| car | ref_error | ref_p | 0.8 | 2143 | 0.624 | 0.231 | 0.998 |
| car | ref_error | ref_p | 0.9 | 2683 | 0.781 | 0.184 | 0.998 |
| car | ref_error_recheck | alt | 0.5 | 264 | 0.077 | 0.598 | 0.794 |
| car | ref_error_recheck | alt | 0.6 | 229 | 0.067 | 0.655 | 0.754 |
| car | ref_error_recheck | alt | 0.7 | 205 | 0.06 | 0.688 | 0.709 |
| car | ref_error_recheck | alt | 0.8 | 118 | 0.034 | 0.924 | 0.548 |
| car | ref_error_recheck | alt | 0.9 | 76 | 0.022 | 0.934 | 0.357 |
| car | ref_error_recheck | ref_p | 0.5 | 542 | 0.158 | 0.362 | 0.985 |
| car | ref_error_recheck | ref_p | 0.6 | 621 | 0.181 | 0.319 | 0.995 |
| car | ref_error_recheck | ref_p | 0.7 | 782 | 0.228 | 0.253 | 0.995 |
| car | ref_error_recheck | ref_p | 0.8 | 1301 | 0.379 | 0.152 | 0.995 |
| car | ref_error_recheck | ref_p | 0.9 | 2068 | 0.602 | 0.096 | 0.995 |
