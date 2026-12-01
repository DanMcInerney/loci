# R5 explicit join policies

Status: completed. Product default: force.
Started 2026-09-28T02:08:25.802585+00:00; 349.6 seconds; plan SHA-256 a13c42a49fdecba5672fef1d8e27c300803fea9a532d792be72016f9d361a531.
Candidate for R8: none.
Primary comparisons retain R0 final20 assignments; label-gated metrics are secondary.
AUROC and conditional confidence samples stay separate by model. No model calls ran.

- stated confidence AUROC is unavailable or below 0.6 for at least one model

Raw per-trial coverage, fixed populations, policy metrics, failures and counts: results.json.
R8 cannot pass without both decent-model R0/R1b baseline pairs.

| Model / trial | Policy | Fixed objects / photo pairs | Assigned / all regions | Fragmentation | CFJ things |
| --- | --- | ---: | ---: | ---: | ---: |
| gpt-6-luna / A-cheap-repeat-1 | force | 2 / 16 | 20 / 130 | 4.0 | 0 |
| gpt-6-luna / A-cheap-repeat-1 | threshold:0.8 | 2 / 16 | 20 / 130 | 4.5 | 0 |
| gpt-6-luna / A-cheap-repeat-1 | threshold:0.9 | 2 / 16 | 20 / 130 | 5.5 | 0 |
| gpt-6-luna / A-cheap-repeat-1 | threshold:0.95 | 2 / 16 | 20 / 130 | 6.0 | 0 |
| gpt-6-luna / A-cheap-repeat-1 | shrink | 2 / 16 | 20 / 130 | 4.0 | 0 |
| gpt-6-luna / A-cheap-repeat-2 | force | 3 / 17 | 16 / 97 | 2.6666666666666665 | 0 |
| gpt-6-luna / A-cheap-repeat-2 | threshold:0.8 | 3 / 17 | 16 / 97 | 2.6666666666666665 | 0 |
| gpt-6-luna / A-cheap-repeat-2 | threshold:0.9 | 3 / 17 | 16 / 97 | 2.6666666666666665 | 0 |
| gpt-6-luna / A-cheap-repeat-2 | threshold:0.95 | 3 / 17 | 16 / 97 | 3.3333333333333335 | 0 |
| gpt-6-luna / A-cheap-repeat-2 | shrink | 3 / 17 | 16 / 97 | 3.0 | 0 |
| gpt-6-sol / A-decent-repeat-1 | force | 4 / 20 | 19 / 93 | 2.0 | 0 |
| gpt-6-sol / A-decent-repeat-1 | threshold:0.8 | 4 / 20 | 19 / 93 | 2.0 | 0 |
| gpt-6-sol / A-decent-repeat-1 | threshold:0.9 | 4 / 20 | 19 / 93 | 2.25 | 0 |
| gpt-6-sol / A-decent-repeat-1 | threshold:0.95 | 4 / 20 | 19 / 93 | 2.75 | 0 |
| gpt-6-sol / A-decent-repeat-1 | shrink | 4 / 20 | 19 / 93 | 2.25 | 0 |
| gpt-6-luna / B-cheap-repeat-1 | force | 3 / 10 | 18 / 96 | 2.6666666666666665 | 0 |
| gpt-6-luna / B-cheap-repeat-1 | threshold:0.8 | 3 / 10 | 18 / 96 | 3.0 | 1 |
| gpt-6-luna / B-cheap-repeat-1 | threshold:0.9 | 3 / 10 | 18 / 96 | 4.0 | 0 |
| gpt-6-luna / B-cheap-repeat-1 | threshold:0.95 | 3 / 10 | 18 / 96 | 4.333333333333333 | 0 |
| gpt-6-luna / B-cheap-repeat-1 | shrink | 3 / 10 | 18 / 96 | 2.6666666666666665 | 0 |
| gpt-6-luna / B-cheap-repeat-2 | force | 1 / 10 | 14 / 105 | 2.0 | 0 |
| gpt-6-luna / B-cheap-repeat-2 | threshold:0.8 | 1 / 10 | 14 / 105 | 3.0 | 0 |
| gpt-6-luna / B-cheap-repeat-2 | threshold:0.9 | 1 / 10 | 14 / 105 | 6.0 | 0 |
| gpt-6-luna / B-cheap-repeat-2 | threshold:0.95 | 1 / 10 | 14 / 105 | 6.0 | 0 |
| gpt-6-luna / B-cheap-repeat-2 | shrink | 1 / 10 | 14 / 105 | 2.0 | 0 |
| gpt-6-sol / B-decent-repeat-1 | force | 4 / 8 | 16 / 87 | 1.75 | 0 |
| gpt-6-sol / B-decent-repeat-1 | threshold:0.8 | 4 / 8 | 16 / 87 | 2.0 | 0 |
| gpt-6-sol / B-decent-repeat-1 | threshold:0.9 | 4 / 8 | 16 / 87 | 2.5 | 0 |
| gpt-6-sol / B-decent-repeat-1 | threshold:0.95 | 4 / 8 | 16 / 87 | 2.75 | 0 |
| gpt-6-sol / B-decent-repeat-1 | shrink | 4 / 8 | 16 / 87 | 1.75 | 0 |
| gpt-6-sol / B-decent-repeat-2 | force | 5 / 9 | 15 / 70 | 1.4 | 0 |
| gpt-6-sol / B-decent-repeat-2 | threshold:0.8 | 5 / 9 | 15 / 70 | 1.8 | 0 |
| gpt-6-sol / B-decent-repeat-2 | threshold:0.9 | 5 / 9 | 15 / 70 | 1.8 | 0 |
| gpt-6-sol / B-decent-repeat-2 | threshold:0.95 | 5 / 9 | 15 / 70 | 2.0 | 0 |
| gpt-6-sol / B-decent-repeat-2 | shrink | 5 / 9 | 15 / 70 | 1.4 | 0 |
| gpt-6-luna / C-cheap-repeat-1 | force | 3 / 12 | 22 / 109 | 3.6666666666666665 | 0 |
| gpt-6-luna / C-cheap-repeat-1 | threshold:0.8 | 3 / 12 | 22 / 109 | 3.6666666666666665 | 0 |
| gpt-6-luna / C-cheap-repeat-1 | threshold:0.9 | 3 / 12 | 22 / 109 | 3.6666666666666665 | 0 |
| gpt-6-luna / C-cheap-repeat-1 | threshold:0.95 | 3 / 12 | 22 / 109 | 4.0 | 0 |
| gpt-6-luna / C-cheap-repeat-1 | shrink | 3 / 12 | 22 / 109 | 4.0 | 0 |
| gpt-6-luna / C-cheap-repeat-2 | force | 4 / 13 | 22 / 94 | 3.5 | 0 |
| gpt-6-luna / C-cheap-repeat-2 | threshold:0.8 | 4 / 13 | 22 / 94 | 3.5 | 0 |
| gpt-6-luna / C-cheap-repeat-2 | threshold:0.9 | 4 / 13 | 22 / 94 | 4.0 | 0 |
| gpt-6-luna / C-cheap-repeat-2 | threshold:0.95 | 4 / 13 | 22 / 94 | 4.0 | 0 |
| gpt-6-luna / C-cheap-repeat-2 | shrink | 4 / 13 | 22 / 94 | 3.5 | 0 |
| gpt-6-sol / C-decent-repeat-1 | force | 3 / 12 | 16 / 71 | 1.6666666666666667 | 0 |
| gpt-6-sol / C-decent-repeat-1 | threshold:0.8 | 3 / 12 | 16 / 71 | 2.0 | 0 |
| gpt-6-sol / C-decent-repeat-1 | threshold:0.9 | 3 / 12 | 16 / 71 | 3.0 | 0 |
| gpt-6-sol / C-decent-repeat-1 | threshold:0.95 | 3 / 12 | 16 / 71 | 3.0 | 0 |
| gpt-6-sol / C-decent-repeat-1 | shrink | 3 / 12 | 16 / 71 | 2.3333333333333335 | 0 |
| gpt-6-sol / C-decent-repeat-2 | force | 4 / 9 | 16 / 72 | 1.25 | 0 |
| gpt-6-sol / C-decent-repeat-2 | threshold:0.8 | 4 / 9 | 16 / 72 | 1.5 | 0 |
| gpt-6-sol / C-decent-repeat-2 | threshold:0.9 | 4 / 9 | 16 / 72 | 1.5 | 0 |
| gpt-6-sol / C-decent-repeat-2 | threshold:0.95 | 4 / 9 | 16 / 72 | 1.75 | 0 |
| gpt-6-sol / C-decent-repeat-2 | shrink | 4 / 9 | 16 / 72 | 1.5 | 0 |

Summed counts are descriptive within model only; ratios retain denominators.

| Model | Policy | Trials | Sum things / matched objects | CFJ things |
| --- | --- | ---: | ---: | ---: |
| gpt-6-luna | force | 6 | 51 / 16 | 0 |
| gpt-6-luna | shrink | 6 | 53 / 16 | 0 |
| gpt-6-luna | threshold:0.8 | 6 | 54 / 16 | 1 |
| gpt-6-luna | threshold:0.9 | 6 | 64 / 16 | 0 |
| gpt-6-luna | threshold:0.95 | 6 | 69 / 16 | 0 |
| gpt-6-sol | force | 5 | 32 / 20 | 0 |
| gpt-6-sol | shrink | 5 | 36 / 20 | 0 |
| gpt-6-sol | threshold:0.8 | 5 | 37 / 20 | 0 |
| gpt-6-sol | threshold:0.9 | 5 | 43 / 20 | 0 |
| gpt-6-sol | threshold:0.95 | 5 | 48 / 20 | 0 |

Supplementary twins keep their original pair diagnostics, separately by control/model/policy/seed.
Their original diagnostic pass/fail results are separate; every defined CFJ/fragmentation pair must not regress against force.

| Control | Model | Policy | Seed | Status | Original diagnostic passes |
| --- | --- | --- | ---: | --- | --- |
| swap | constant-p-0.9 | force | 11 | completed | False |
| swap | constant-p-0.9 | threshold:0.8 | 11 | completed | False |
| swap | constant-p-0.9 | threshold:0.9 | 11 | completed | False |
| swap | constant-p-0.9 | threshold:0.95 | 11 | completed | True |
| swap | constant-p-0.9 | shrink | 11 | completed | True |
| swap | constant-p-0.9 | force | 29 | completed | False |
| swap | constant-p-0.9 | threshold:0.8 | 29 | completed | False |
| swap | constant-p-0.9 | threshold:0.9 | 29 | completed | False |
| swap | constant-p-0.9 | threshold:0.95 | 29 | completed | True |
| swap | constant-p-0.9 | shrink | 29 | completed | True |
| ambiguity | constant-p-0.9 | force | 11 | completed | True |
| ambiguity | constant-p-0.9 | threshold:0.8 | 11 | completed | True |
| ambiguity | constant-p-0.9 | threshold:0.9 | 11 | completed | True |
| ambiguity | constant-p-0.9 | threshold:0.95 | 11 | completed | True |
| ambiguity | constant-p-0.9 | shrink | 11 | completed | True |
| ambiguity | constant-p-0.9 | force | 29 | completed | True |
| ambiguity | constant-p-0.9 | threshold:0.8 | 29 | completed | True |
| ambiguity | constant-p-0.9 | threshold:0.9 | 29 | completed | True |
| ambiguity | constant-p-0.9 | threshold:0.95 | 29 | completed | True |
| ambiguity | constant-p-0.9 | shrink | 29 | completed | True |
| contradiction | constant-p-0.9 | force | 11 | completed | True |
| contradiction | constant-p-0.9 | threshold:0.8 | 11 | completed | True |
| contradiction | constant-p-0.9 | threshold:0.9 | 11 | completed | True |
| contradiction | constant-p-0.9 | threshold:0.95 | 11 | completed | True |
| contradiction | constant-p-0.9 | shrink | 11 | completed | True |
| contradiction | constant-p-0.9 | force | 29 | completed | True |
| contradiction | constant-p-0.9 | threshold:0.8 | 29 | completed | True |
| contradiction | constant-p-0.9 | threshold:0.9 | 29 | completed | True |
| contradiction | constant-p-0.9 | threshold:0.95 | 29 | completed | True |
| contradiction | constant-p-0.9 | shrink | 29 | completed | True |
| swap | gpt-6-luna | force | 11 | calibration_unavailable | unavailable |
| swap | gpt-6-luna | threshold:0.8 | 11 | calibration_unavailable | unavailable |
| swap | gpt-6-luna | threshold:0.9 | 11 | calibration_unavailable | unavailable |
| swap | gpt-6-luna | threshold:0.95 | 11 | calibration_unavailable | unavailable |
| swap | gpt-6-luna | shrink | 11 | calibration_unavailable | unavailable |
| swap | gpt-6-luna | force | 29 | calibration_unavailable | unavailable |
| swap | gpt-6-luna | threshold:0.8 | 29 | calibration_unavailable | unavailable |
| swap | gpt-6-luna | threshold:0.9 | 29 | calibration_unavailable | unavailable |
| swap | gpt-6-luna | threshold:0.95 | 29 | calibration_unavailable | unavailable |
| swap | gpt-6-luna | shrink | 29 | calibration_unavailable | unavailable |
| ambiguity | gpt-6-luna | force | 11 | calibration_unavailable | unavailable |
| ambiguity | gpt-6-luna | threshold:0.8 | 11 | calibration_unavailable | unavailable |
| ambiguity | gpt-6-luna | threshold:0.9 | 11 | calibration_unavailable | unavailable |
| ambiguity | gpt-6-luna | threshold:0.95 | 11 | calibration_unavailable | unavailable |
| ambiguity | gpt-6-luna | shrink | 11 | calibration_unavailable | unavailable |
| ambiguity | gpt-6-luna | force | 29 | calibration_unavailable | unavailable |
| ambiguity | gpt-6-luna | threshold:0.8 | 29 | calibration_unavailable | unavailable |
| ambiguity | gpt-6-luna | threshold:0.9 | 29 | calibration_unavailable | unavailable |
| ambiguity | gpt-6-luna | threshold:0.95 | 29 | calibration_unavailable | unavailable |
| ambiguity | gpt-6-luna | shrink | 29 | calibration_unavailable | unavailable |
| contradiction | gpt-6-luna | force | 11 | calibration_unavailable | unavailable |
| contradiction | gpt-6-luna | threshold:0.8 | 11 | calibration_unavailable | unavailable |
| contradiction | gpt-6-luna | threshold:0.9 | 11 | calibration_unavailable | unavailable |
| contradiction | gpt-6-luna | threshold:0.95 | 11 | calibration_unavailable | unavailable |
| contradiction | gpt-6-luna | shrink | 11 | calibration_unavailable | unavailable |
| contradiction | gpt-6-luna | force | 29 | calibration_unavailable | unavailable |
| contradiction | gpt-6-luna | threshold:0.8 | 29 | calibration_unavailable | unavailable |
| contradiction | gpt-6-luna | threshold:0.9 | 29 | calibration_unavailable | unavailable |
| contradiction | gpt-6-luna | threshold:0.95 | 29 | calibration_unavailable | unavailable |
| contradiction | gpt-6-luna | shrink | 29 | calibration_unavailable | unavailable |
| swap | gpt-6-sol | force | 11 | completed | False |
| swap | gpt-6-sol | threshold:0.8 | 11 | completed | False |
| swap | gpt-6-sol | threshold:0.9 | 11 | completed | False |
| swap | gpt-6-sol | threshold:0.95 | 11 | completed | True |
| swap | gpt-6-sol | shrink | 11 | completed | True |
| swap | gpt-6-sol | force | 29 | completed | False |
| swap | gpt-6-sol | threshold:0.8 | 29 | completed | False |
| swap | gpt-6-sol | threshold:0.9 | 29 | completed | False |
| swap | gpt-6-sol | threshold:0.95 | 29 | completed | True |
| swap | gpt-6-sol | shrink | 29 | completed | True |
| ambiguity | gpt-6-sol | force | 11 | completed | True |
| ambiguity | gpt-6-sol | threshold:0.8 | 11 | completed | True |
| ambiguity | gpt-6-sol | threshold:0.9 | 11 | completed | True |
| ambiguity | gpt-6-sol | threshold:0.95 | 11 | completed | True |
| ambiguity | gpt-6-sol | shrink | 11 | completed | True |
| ambiguity | gpt-6-sol | force | 29 | completed | True |
| ambiguity | gpt-6-sol | threshold:0.8 | 29 | completed | True |
| ambiguity | gpt-6-sol | threshold:0.9 | 29 | completed | True |
| ambiguity | gpt-6-sol | threshold:0.95 | 29 | completed | True |
| ambiguity | gpt-6-sol | shrink | 29 | completed | True |
| contradiction | gpt-6-sol | force | 11 | completed | True |
| contradiction | gpt-6-sol | threshold:0.8 | 11 | completed | True |
| contradiction | gpt-6-sol | threshold:0.9 | 11 | completed | True |
| contradiction | gpt-6-sol | threshold:0.95 | 11 | completed | True |
| contradiction | gpt-6-sol | shrink | 11 | completed | True |
| contradiction | gpt-6-sol | force | 29 | completed | True |
| contradiction | gpt-6-sol | threshold:0.8 | 29 | completed | True |
| contradiction | gpt-6-sol | threshold:0.9 | 29 | completed | True |
| contradiction | gpt-6-sol | threshold:0.95 | 29 | completed | True |
| contradiction | gpt-6-sol | shrink | 29 | completed | True |
