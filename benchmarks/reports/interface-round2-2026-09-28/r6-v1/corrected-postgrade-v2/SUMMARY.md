# Corrected R6 postgrade v2

The original grade remains 0/8. Ignoring one optional exact `entity:` prefix yields 6/8 correct among observed answers. The two null answers remain wrong.

The planned population is 72: 8 observed and 64 missing. Status remains **incomplete**; no hypothesis decision or default adoption is supported.

This is a retrospectively corrected evaluator, not a claim that the original plan validates new code. All original files, raw answers and truth are unchanged. The frozen evaluator supplies every module except the separately retained `probe_stats_scoring.py` replacement. No paid session ran.

`grade-changes.json` retains all 72 item grades before and after correction. `provenance.json` records raw input hashes, both scorer hashes, and the complete original-file verification. Run `python -B reproduce.py --check` in this directory to verify the retained corrected outputs.
