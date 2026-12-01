# Independent final aggregation verification

Passed: 931 checks with no discrepancies. The verification independently parsed native Codex transcripts, raw session results and ACK logs, re-evaluated question answers against frozen rules, recomputed paired thresholds and checked all 1,944 reported artifact byte hashes. It did not import the aggregation helper or changed live source. The pinned transcript audit remains unchanged.

- Population: 12 trials, 11 complete/gradeable, 4 complete controls, 39 distinct native sessions; 234 ACKs and 235 delivered raw photos.
- Failure handling: A-decent-repeat-2 stopped after 14 ACKs; its question session is unasked and unscored. Interrupted mapping usage is unknown. Both unavailable paired comparisons remain unavailable.
- All six available B/C-versus-A comparisons fail at least one frozen criterion. Conditional ABC preference is null; strict original E2 acceptance is null.
- Question proxy totals and per-question decisions match native final answers. All four controls return unknown for every question, scoring 1/12 only for the required unknown present-location answer.
- Native known token subtotal: 23,241,456 input, including 20,740,608 cached; 2,500,848 uncached input; 497,062 output, including reasoning. These cover 38 usage events across 39 executed sessions. Full experiment token cost and dollars remain unknown.
- Recorded executed-session time: 11,844.13 seconds. The planned 40-session complete-population total remains unavailable because one session timed out without usage and one was unasked.

The original limitations are preserved: failed E0, no competent files baseline, unestablished exact human answerability, raw-image rereading during questions, geometric rather than semantic matching, missingness-sensitive agreement, and native image-preview logging overflow rather than proven model image loss. Geometric checkpoint values were verified for faithful transcription from the frozen postgrade, not reclassified as physical truth.

Details: [FINAL-AGGREGATION-VERIFICATION.json](FINAL-AGGREGATION-VERIFICATION.json). Aggregate SHA256: `5d58da6c765103958b1203e5e4030198b87c8ee8971fb491743d455dfe176529`.
