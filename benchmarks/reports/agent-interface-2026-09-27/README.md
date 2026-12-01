# Agent interface evidence, 27 September 2026

The [implementation report](../../INTERFACE-RESULTS.md) gives the results and limits.
This bundle publishes selected original artifacts with byte hashes; packaging made
no new model calls and changed no experiment outcomes. Claude's source proposal
is commit `856224e5`. Paid diagnostics used Codex 0.156.0 with Luna/xhigh and Sol/high.

| Evidence | Result |
| --- | --- |
| [Final default suite](interface/delivered-schema-guide-units.xml) | 2,243 passed, 11 optional skips, 11 expected failures; Ruff passed separately |
| [Rendered comparison](interface/rendered-comparison.json) | All 251 outcomes match baseline, including three existing failures |
| [Actual runtime checks](interface/delivered-actual-runtime.xml) | 111 passed, no skips |
| [E0 scripted trials](interface/e0-twins-repaired-v3/results.md) | Original scientific gates fail; supplemental probes do not replace them |
| [E0d neutral labels](interface/neutral-20260927-e0d-v2/run/SUMMARY.md) | 18 paired cases support keeping neutral scoring off |
| [E1 final report](interface/e1-codex-final-summary-v1.md) and [JSON](interface/e1-codex-final-summary-v1.json) | 12 complete sessions, 96/96 answers; fitted requires more calls |
| [E1 independent audit](interface/e1-codex-live-v1/transcript-review.md) | 180 calls, 96 answers, native usage and record integrity checked |
| [E2 final report](interface/e2-codex-final-summary-v1.md) and [JSON](interface/e2-codex-final-summary-v1.json) | 11 complete trials, one baseline timeout, four controls; no qualifying winner |
| [E2 transcript audit](interface/e2-codex-live-v1/TRANSCRIPT-AUDIT.md) | 39 sessions and 235 delivered raw-photo hashes inspected |
| [E2 aggregation verification](interface/e2-codex-live-v1/FINAL-AGGREGATION-VERIFICATION.md) | 931 checks, zero discrepancies; 1,944 raw-artifact hashes verified locally |
| [E5/E6 physical oracles](interface-mission-v3/REPORT.md) | 8 runs, 52/52 checks; privileged controls, not live model perception |
| [Guide repair provenance](interface/schema-guide-repair/applied-hashes.json) | Applied after the paid source was frozen; no paid retest claimed |

The original E0 failure and E2 proxy/answerability/control limitations remain.
E3/E4/live E5/E6/E7/E8 are not reported as completed experiments. Known E2 usage
is a retained subtotal, not a full bill: interrupted usage and dollars are unknown.

## Integrity and archive boundary

The [publication checks](PUBLICATION-CHECKS.json) and [independent review](PUBLICATION-REVIEW.md)
record the original September publication. [MANIFEST.json](MANIFEST.json) gives each original
artifact's path, byte count and SHA-256, alongside the size and SHA-256 of its distributed copy.
Paths use the original run layout with portable roots. XML test hostnames have been generalized.
The manifest identifies nine source excerpts available in Git history.

The [E0 JSON](interface/e0-twins-repaired-v3/results.json.gz) and
[E2 postgrade JSON](interface/e2-codex-live-v1/postgrade.json.gz) open with any gzip reader.
The E0 uncompressed digest is its source digest. E2 has separate digests for its original,
distributed and decompressed copies. Earlier candidate failures appear in `candidate-core-units.xml`
and the guide repair's initial check XML files.

The [E1](interface/aggregate_e1_codex.py.txt) and
[E2](interface/aggregate_e2_codex.py.txt) aggregation helpers are preserved verbatim
as archival text. Their complete inputs include omitted native transcripts,
SQLite stores, raw photos, source snapshots and dataset paths. This package lets
readers inspect reported values, plans, audits and provenance; it cannot rerun the
full raw verification by itself. Those inputs remain in the ignored local
`e2e/results/` archive. No raw photos, image base64 payloads, database files,
virtual environments or caches are published here. The redacted E2 mechanical
transcript inventory is included. Its schema audit links to the nine frozen source excerpts in Git history.

Raw-artifact paths use the run's original directory layout. The guide's [REPAIR-NOTES.md](interface/schema-guide-repair/REPAIR-NOTES.md)
records the preapplication checkpoint and says "not applied"; it is superseded
by `applied-hashes.json`, the final unit XML, and the application entry in
[FINDINGS.md](../../../FINDINGS.md). The paid results always describe the earlier
frozen source, not the subsequently repaired guide.
