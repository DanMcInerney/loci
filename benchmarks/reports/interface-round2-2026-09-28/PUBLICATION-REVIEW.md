# Round-two publication review v1

Verdict: **clear for publication within the requested documentation/artifact scope**. No actionable findings. Confidence: high for the checked counts, packaged integrity, and consistency of the stated limitations. This is one independent publication review pass, not another review of the source algorithms or a declaration that the full specification is complete.

## Scope

Reviewed `INTERFACE-ROUND-2-IMPLEMENTATION.md`, `e2e/bench/INTERFACE-ROUND-2-RESULTS.md`, current round-two FINDINGS/TESTING sections, STORE section 12, and `e2e/bench/reports/interface-round2-2026-09-28`. Read repository instructions and relevant README/STORE/DESIGN context; applied the supplied code and data-analysis review guidance. A fresh child performed a narrow independent bundle-integrity and sensitive-payload scan. No candidate files were edited, no models called, and no test suite or raw-data replay was run. This report is the sole saved review output.

## Checked claims and evidence

- The five retained session records sum to 1,561,550 input, 1,377,280 cached input, 184,270 uncached input, 28,388 output and 19,247 reasoning output tokens. Their durations sum to 761.628658 seconds, correctly described as summed session duration rather than elapsed wall time. Each step remains below its stated cap. The reports preserve the separate conservative R2 admission stop and do not infer a provider-enforced hard ceiling or zero dollar cost.
- The packaged decisions retain R1a `pilot_incomplete` with no selected bank, R2 8/280 observations, R3 16/240 and R6 8/72. Every probe decision is incomplete with adoption false. R3 has seven observed primary pairs, even though each form has six hits in eight answers. Missing controls and model/retest populations are unavailable rather than zero or equality evidence.
- Independent counting confirms the frozen bank's 37 questions and where/with/order/side/count/present counts 12/6/12/1/5/1. The repaired free bank has 40 and 12/8/8/4/7/1. The documents disclose the original infeasibility, the repaired bank's single-frame side cohort, and lack of paid validation.
- Recomputed the corrected R6 result from the retained 72 before/after rows using only an exact optional `entity:` prefix and the measured call bound. All eight observed classifications match the sidecar: six correct, two null misses, six changed grades, 64 missing. Original 0/8 and corrected 6/8 are separate and both remain incomplete. The scorer replacement, evaluator identities, and local reproduction requirement are explicit.
- R0 retained metrics support all six reported paired precision deltas and the descriptive two-of-three trigger for each arm. R4 retained metrics support 220 packets, the per-arm policy image counts, all 160 ruler blocks, and both quoted sensitivity ranges. These are explicitly not native model image-token or causal-usage conclusions.
- R5 retains 55 replays, 140 completed core scripted cells and 60 completed supplementary cells, plus 70/30 unavailable Luna cells. All displayed model/policy thing-object/CFJ totals match the artifact. The no-candidate decision is consistent with the recorded per-trial Pareto regressions and confidence limitations.
- The saved final log reports 2,720 passed, 11 skipped and 11 xfailed in 72.42 seconds. The XML contains 2,742 cases, zero failures/errors and 22 skips, of which 11 are expected failures, consistently yielding 2,720 passes. Its 72.240-second test-suite time is distinct from the displayed command duration. The successful Ruff log is retained beside the original four-finding archived-code failure; the narrative accurately describes the scoped archive exclusion.
- All checked relative Markdown destinations exist: 33 in the result report, 53 in FINDINGS, 16 in TESTING and seven in STORE. This was a local target-existence check, not a re-verification of historical external sources.

## Packaging

The manifest has 98 unique artifacts totaling 15,477,007 bytes. Every packaged file's byte count and SHA-256 matches its manifest entry. The four additional files are packaging metadata: README, MANIFEST, `.gitattributes`, and `ruff.toml`.

`paid-source.zip` has exactly 216 safe, unique entries: 215 Python files and `pyproject.toml`. Every entry matches the R2/R3/R6 plan source hashes; the 215 Python files also match the R1 source snapshot and implementation hashes. Current repaired source is clearly distinguished from these frozen paid sources.

The child scan inspected 101 public text files and 216 archive entries for obvious credential/private-key patterns, embedded image/base64 blobs and native transcript event records. None were found. This signature scan is not a guarantee against every possible secret.

## Limits and publication judgment

The reports explicitly state that the full specification definition of done is unmet, M2 is partial, and conditional R2 combined-population, R5 confidence-adapter and R8 launch work is still outstanding. No experimental default is claimed as adopted. Those statements support publishing the actual partial outcome without representing the entire requested implementation or science as complete.

The original native transcripts, images, stores and large runtime inputs were intentionally outside this review and are omitted from the public bundle. The 77-image/zero-forbidden-call statements agree with the retained independent audit; this review did not independently decode those original native events. Full native re-audit and corrected-postgrade reproduction require the local archive and dependencies, as the bundle README states. Software checks do not establish model validity or missing paid hypotheses. No new paid run is requested by this review.

A second pass over the candidate findings found no shared reporting defect requiring repair.

## Reviewed identities

| Artifact | SHA-256 |
| --- | --- |
| INTERFACE-ROUND-2-IMPLEMENTATION.md | e7f25044941bc5bcf8b2fcdc7d4c97158709c000815ba1e66a7331d946017aa1 |
| e2e/bench/INTERFACE-ROUND-2-RESULTS.md | 5e500930f775828f32033ab35514c8fb3e51b48bde1c79829682149f268c5300 |
| FINDINGS.md | cbd7123017fd892ff7f064504b9961c582b46cdd3c571c6d7393f34300f70add |
| TESTING.md | 2b03bb7da9ad86913aa95aed26df62d3c80ad6a09434c0ac4c50601c978f53cd |
| STORE.md | 34c077f493afc5018563c096984c05a58c37aab31f790158d59a5ef5647de1ab |
| Publication MANIFEST.json | f5b216534f0afd73e37bc14f4c377cf2cb8b635f772ad5f6b621b5d22cc62084 |