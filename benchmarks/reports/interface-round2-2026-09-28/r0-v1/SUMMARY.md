# R0 truth identity

complete

Primary population: final20 ungated assignable truth objects in at least two photos per trial.
The same truth-photo pairs are retained at 5/10/15/20 ACKs and for label-gated grading.
Precision grades positive same_as decisions; recall grades fixed truth-photo pairs.

| Trial | Objects | Photo pairs | Assigned regions | Graded decisions | Precision | Recall | AUROC (n) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| A-cheap-repeat-1 | 2 | 16 | 20/130 | 5/46 | 1.000 | 0.375 | unknown (5) |
| A-cheap-repeat-2 | 3 | 17 | 16/97 | 6/49 | 1.000 | 0.235 | unknown (6) |
| A-decent-repeat-1 | 4 | 20 | 19/93 | 8/63 | 0.875 | 0.450 | 0.429 (8) |
| A-decent-repeat-2 | excluded_incomplete | | | | | | |
| B-cheap-repeat-1 | 3 | 10 | 18/96 | 7/61 | 0.571 | 0.700 | unknown (0) |
| B-cheap-repeat-2 | 1 | 10 | 14/105 | 4/40 | 1.000 | 1.000 | unknown (0) |
| B-decent-repeat-1 | 4 | 8 | 16/87 | 5/51 | 0.800 | 0.625 | unknown (0) |
| B-decent-repeat-2 | 5 | 9 | 15/70 | 7/38 | 0.571 | 0.778 | unknown (0) |
| C-cheap-repeat-1 | 3 | 12 | 22/109 | 6/45 | 0.833 | 0.083 | unknown (0) |
| C-cheap-repeat-2 | 4 | 13 | 22/94 | 6/51 | 0.667 | 0.154 | unknown (0) |
| C-decent-repeat-1 | 3 | 12 | 16/71 | 6/32 | 1.000 | 1.000 | unknown (0) |
| C-decent-repeat-2 | 4 | 9 | 16/72 | 6/32 | 1.000 | 0.667 | unknown (0) |

Every checkpoint, secondary population and denominator is retained in metrics.json.
decisions.jsonl retains every claim at each checkpoint and population; assignments.jsonl retains final20 regions.

- Native annotation boxes are a depth-supported proxy, not independently human-validated identity truth.
- Populations differ by trial; pairwise precision and assignment coverage are shown together.
- Legacy translated references without retained original drafts have unknown stated-confidence provenance.
- Handle grading uses offered or pre-write witnesses; unmarked runs with an already-existing handle use a conservative run-start cutoff, counted separately.
- Confident false joins use resolved same-query probabilities; recorded/default-p attempts are reported separately.
- AUROC is unavailable with no stated probabilities or only one correctness class; this does not mean AUROC < 0.6.
- Post-reset reuse is evaluated at each analysis cutoff; later corrections can link the first post-reset sighting.
- Original stores and caches are hash-checked before/after grading; only disposable clones are resolved.
