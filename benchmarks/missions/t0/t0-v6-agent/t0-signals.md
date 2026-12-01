# T0: the signals loci gave the writer

| scene | setting | refs | wrong | comparable | flagged | flag_rate | precision | recall | false_per_100 | candidate_right | corrected | followed | drift_attempts | drift_shown | drift_reused |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| car | ref_error | 725 | 80 | 725 | 93 | 0.128 | 0.731 | 0.85 | 3.45 | 0.868 | 0 | 0 | 0 | 0 | 0 |
| car | ref_error_recheck | 725 | 69 | 725 | 77 | 0.106 | 0.844 | 0.942 | 1.66 | 0.938 | 54 | 14 | 0 | 0 | 0 |
| home | ref_error | 1095 | 128 | 1095 | 153 | 0.14 | 0.627 | 0.75 | 5.21 | 0.927 | 0 | 0 | 0 | 0 | 0 |
| home | ref_error_recheck | 1095 | 114 | 1095 | 102 | 0.093 | 0.961 | 0.86 | 0.37 | 0.98 | 77 | 22 | 0 | 0 | 0 |

Threshold sweep (rule: `alt` = loci's alternative has p above; `ref_p` = the ref's own p below):

| scene | setting | rule | p | flagged | flag_rate | precision | recall |
| --- | --- | --- | --- | --- | --- | --- | --- |
| car | ref_error | alt | 0.5 | 93 | 0.128 | 0.731 | 0.85 |
| car | ref_error | alt | 0.6 | 67 | 0.092 | 0.821 | 0.688 |
| car | ref_error | alt | 0.7 | 62 | 0.086 | 0.839 | 0.65 |
| car | ref_error | alt | 0.8 | 46 | 0.063 | 0.935 | 0.537 |
| car | ref_error | alt | 0.9 | 31 | 0.043 | 0.968 | 0.375 |
| car | ref_error | ref_p | 0.5 | 121 | 0.167 | 0.397 | 0.6 |
| car | ref_error | ref_p | 0.6 | 151 | 0.208 | 0.318 | 0.6 |
| car | ref_error | ref_p | 0.7 | 195 | 0.269 | 0.246 | 0.6 |
| car | ref_error | ref_p | 0.8 | 301 | 0.415 | 0.159 | 0.6 |
| car | ref_error | ref_p | 0.9 | 405 | 0.559 | 0.119 | 0.6 |
| car | ref_error_recheck | alt | 0.5 | 77 | 0.106 | 0.844 | 0.942 |
| car | ref_error_recheck | alt | 0.6 | 69 | 0.095 | 0.899 | 0.899 |
| car | ref_error_recheck | alt | 0.7 | 63 | 0.087 | 0.952 | 0.87 |
| car | ref_error_recheck | alt | 0.8 | 49 | 0.068 | 0.98 | 0.696 |
| car | ref_error_recheck | alt | 0.9 | 38 | 0.052 | 1.0 | 0.551 |
| car | ref_error_recheck | ref_p | 0.5 | 81 | 0.112 | 0.457 | 0.536 |
| car | ref_error_recheck | ref_p | 0.6 | 96 | 0.132 | 0.385 | 0.536 |
| car | ref_error_recheck | ref_p | 0.7 | 123 | 0.17 | 0.301 | 0.536 |
| car | ref_error_recheck | ref_p | 0.8 | 218 | 0.301 | 0.17 | 0.536 |
| car | ref_error_recheck | ref_p | 0.9 | 335 | 0.462 | 0.11 | 0.536 |
| home | ref_error | alt | 0.5 | 153 | 0.14 | 0.627 | 0.75 |
| home | ref_error | alt | 0.6 | 93 | 0.085 | 0.828 | 0.602 |
| home | ref_error | alt | 0.7 | 72 | 0.066 | 0.889 | 0.5 |
| home | ref_error | alt | 0.8 | 65 | 0.059 | 0.908 | 0.461 |
| home | ref_error | alt | 0.9 | 51 | 0.047 | 0.941 | 0.375 |
| home | ref_error | ref_p | 0.5 | 279 | 0.255 | 0.211 | 0.461 |
| home | ref_error | ref_p | 0.6 | 394 | 0.36 | 0.15 | 0.461 |
| home | ref_error | ref_p | 0.7 | 460 | 0.42 | 0.128 | 0.461 |
| home | ref_error | ref_p | 0.8 | 544 | 0.497 | 0.108 | 0.461 |
| home | ref_error | ref_p | 0.9 | 611 | 0.558 | 0.097 | 0.461 |
| home | ref_error_recheck | alt | 0.5 | 102 | 0.093 | 0.961 | 0.86 |
| home | ref_error_recheck | alt | 0.6 | 92 | 0.084 | 0.989 | 0.798 |
| home | ref_error_recheck | alt | 0.7 | 83 | 0.076 | 0.988 | 0.719 |
| home | ref_error_recheck | alt | 0.8 | 78 | 0.071 | 0.987 | 0.675 |
| home | ref_error_recheck | alt | 0.9 | 62 | 0.057 | 1.0 | 0.544 |
| home | ref_error_recheck | ref_p | 0.5 | 118 | 0.108 | 0.373 | 0.386 |
| home | ref_error_recheck | ref_p | 0.6 | 197 | 0.18 | 0.223 | 0.386 |
| home | ref_error_recheck | ref_p | 0.7 | 267 | 0.244 | 0.165 | 0.386 |
| home | ref_error_recheck | ref_p | 0.8 | 355 | 0.324 | 0.124 | 0.386 |
| home | ref_error_recheck | ref_p | 0.9 | 432 | 0.395 | 0.104 | 0.395 |
