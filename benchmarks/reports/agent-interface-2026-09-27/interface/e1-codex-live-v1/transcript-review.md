# E1 independent transcript review

Complete: 12/12 planned Codex trials reviewed. At least three distinct question/tool exchanges were inspected per trial, alongside consistency checks of every native/server tool exchange, final answers, token usage, and record hashes. No consistency mismatch was found.

| Model / arm | Correct | Calls | Validation errors | Help calls | Summed session seconds |
|---|---:|---:|---:|---:|---:|
| gpt-6-luna / old | 24/24 | 33 | 1 | 0 | 303.86 |
| gpt-6-luna / fitted | 24/24 | 64 | 1 | 21 | 372.33 |
| gpt-6-sol / old | 24/24 | 31 | 2 | 0 | 87.73 |
| gpt-6-sol / fitted | 24/24 | 52 | 0 | 21 | 116.94 |

- E0 remains failed. Explicit user authorization allowed this diagnostic E1 run; it does not satisfy or rewrite the original E0 gate.
- All 96 scalar answers match the store oracle, across 12 sessions. This is one rendered scene and three repeats per model/arm; no physical-world truth or broad model generalization is established.
- For Luna, absolute validation errors are 1 in each arm. The fitted rate falls from 1/33 to 1/64 because it makes more calls, including 21 help calls. Lower error-per-call is not fewer absolute errors, lower latency, or lower cost.
- For Sol, fitted has 0 validation errors in 52 calls versus old 2 in 31; fitted also adds help calls. Report this separately from Luna.
- Successful full entities responses are explicitly cut at 39,925 characters from 70,686 in both arms. Whole-response JSON is invalid after the cut; agents recover with concise/default responses. This is a shared delivery limitation, not a tool validation error. The q5 first-success metric requires parseable output although category counts are visible earlier.
- Exact operation adoption is separate from answer accuracy: Luna old repeat 1 and fitted repeat 3 use entities counts to answer q4 correctly without calling find. Both arms still use find in 2/3 Luna repeats.
- Codex exposes the full archived old surface. This run cannot establish the original H13 claim about Claude tool-description truncation.
- Native cached input and reasoning/output usage match every result; billed dollars and model-turn limits are unavailable. No lower-dollar-cost claim follows from these transcripts.
- All native completed tool events match server events, all 264 initial record-file hashes remain unchanged, and all 12 SQLite WAL files are empty. Observed completed items are loci query/view and agent messages only; this is behavioral evidence, not proof that every unused native tool was absent.
- Raw result.json transcript_review fields intentionally remain pending and untouched. This derived sidecar, with raw artifacts identified by SHA256 hashes, supplies the completed independent review.

Detailed event IDs, native item IDs, transcript lines, sampled values, and raw-file SHA256 hashes are preserved in [Luna audit](audit-luna.md), [Sol audit](audit-sol.md), and [combined JSON](transcript-review.json).

## Coverage

| Trial | Distinct questions sampled | Review |
|---|---:|---|
| gpt-6-luna-old-repeat1 | 5 | audit-luna.json |
| gpt-6-luna-fitted-repeat1 | 5 | audit-luna.json |
| gpt-6-luna-fitted-repeat2 | 4 | audit-luna.json |
| gpt-6-luna-old-repeat2 | 4 | audit-luna.json |
| gpt-6-luna-old-repeat3 | 4 | audit-luna.json |
| gpt-6-luna-fitted-repeat3 | 5 | audit-luna.json |
| gpt-6-sol-old-repeat1 | 3 | audit-sol.json |
| gpt-6-sol-fitted-repeat1 | 3 | audit-sol.json |
| gpt-6-sol-fitted-repeat2 | 3 | audit-sol.json |
| gpt-6-sol-old-repeat2 | 3 | audit-sol.json |
| gpt-6-sol-old-repeat3 | 3 | audit-sol.json |
| gpt-6-sol-fitted-repeat3 | 3 | audit-sol.json |
