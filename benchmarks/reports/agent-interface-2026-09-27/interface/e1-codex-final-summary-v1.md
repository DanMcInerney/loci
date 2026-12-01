# E1 Codex host comparison

Eight fixed retrieval questions about recorded beliefs on one rendered patrol; not physical truth accuracy.

Codex exposes the full old surface. This adaptation cannot establish H13's original Claude-specific truncation claim.

Population: 12/12 sessions; all complete: True; all records intact: True.

| Model | Arm | Complete | Correct | Calls | Validation errors | Runtime errors | Mean seconds | Input | Cached | Uncached | Output |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| gpt-6-luna | old | 3/3 | 24/24 | 33 | 1 | 0 | 101.29 | 443815 | 310016 | 133799 | 13107 |
| gpt-6-luna | fitted | 3/3 | 24/24 | 64 | 1 | 0 | 124.11 | 451977 | 312576 | 139401 | 16572 |
| gpt-6-sol | old | 3/3 | 24/24 | 31 | 2 | 0 | 29.24 | 310401 | 203264 | 107137 | 2892 |
| gpt-6-sol | fitted | 3/3 | 24/24 | 52 | 0 | 0 | 38.98 | 341420 | 248704 | 92716 | 3188 |

Each session contributes its last native cumulative usage once. Cached input is a subset of input; uncached=input-cached. Reasoning is a subset of output, never added to it. No billed dollars or enforceable dollar/model-turn cap.

Operation adoption counts successful calls in distinct sessions; alternative correct retrieval can pass the question without adopting its named operation.

- gpt-6-luna old: near 3/3, changes 3/3, camera_path 3/3, find 2/3, entities 3/3, at 3/3, agenda 3/3, brief 3/3
- gpt-6-luna fitted: near 3/3, changes 3/3, camera_path 3/3, find 2/3, entities 3/3, at 3/3, agenda 3/3, brief 3/3
- gpt-6-sol old: near 3/3, changes 3/3, camera_path 3/3, find 3/3, entities 3/3, at 3/3, agenda 3/3, brief 3/3
- gpt-6-sol fitted: near 3/3, changes 3/3, camera_path 3/3, find 3/3, entities 3/3, at 3/3, agenda 3/3, brief 3/3

Prespecified criteria (all required, within each model):

- gpt-6-luna: accepted=True; accuracy_nondecreasing=True, validation_error_rate_strictly_lower=True, all_operations_at_least_two_repeats=True
- gpt-6-sol: accepted=True; accuracy_nondecreasing=True, validation_error_rate_strictly_lower=True, all_operations_at_least_two_repeats=True

Consistency issues: none.
Transcript review sidecar: e2e/results/interface/e1-codex-live-v1/transcript-review.json.

This small diagnostic run does not establish statistical significance, physical mapping accuracy, or E0 acceptance. Failed cells remain in the denominator.
