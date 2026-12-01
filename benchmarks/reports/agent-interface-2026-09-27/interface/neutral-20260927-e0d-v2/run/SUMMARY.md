# E0d neutral-label experiment, protocol 2

18 paired cases, seeds 1 and 2, actual rendered pixels, simulated observations, no model calls ($0). Each pair clones one closed record; only resolver.neutral_unknown_labels differs. All source hashes stayed fixed and all evidence/ledger hashes stayed equal and unchanged.

Neutral scoring increased confident false joins in native rendered scenes. Keep the default False. This measures an inference policy, not agent or neural perception accuracy.

| Scene | Seed | Rung | Attributed regions | Truth objects | Mixed entities C→N | Confident false joins C→N | Fragmentation C→N | B³ F1 C→N | Raw query checks C→N |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| rooms | 1 | sensors | 127 | 12 | 3→12 | 3→11 | 1.750→3.833 | 0.776→0.370 | 6/7→2/7 |
| lookalike | 1 | 0 | 107 | 7 | 0→5 | 0→3 | 8.857→10.714 | 0.304→0.230 | 4/9→4/9 |
| lookalike | 1 | 1 | 107 | 7 | 0→2 | 0→2 | 9.571→12.429 | 0.401→0.185 | 2/2→2/2 |
| lookalike | 1 | 2 | 202 | 7 | 0→2 | 0→0 | 9.143→9.857 | 0.488→0.474 | 3/9→3/9 |
| lookalike | 1 | 3 | 202 | 7 | 0→2 | 0→0 | 9.143→9.857 | 0.488→0.474 | 3/9→3/9 |
| lookalike_unwatched | 1 | 0 | 107 | 7 | 0→3 | 0→3 | 10.714→12.000 | 0.288→0.207 | 5/5→5/5 |
| lookalike_unwatched | 1 | 1 | 107 | 7 | 1→2 | 0→2 | 10.000→12.571 | 0.418→0.178 | 2/2→2/2 |
| lookalike_unwatched | 1 | 2 | 202 | 7 | 1→2 | 0→0 | 7.857→8.286 | 0.613→0.495 | 5/5→5/5 |
| lookalike_unwatched | 1 | 3 | 202 | 7 | 1→2 | 0→0 | 7.857→8.286 | 0.613→0.495 | 5/5→5/5 |
| rooms | 2 | sensors | 117 | 13 | 4→11 | 4→7 | 1.846→2.846 | 0.803→0.560 | 4/7→3/7 |
| lookalike | 2 | 0 | 111 | 6 | 0→5 | 0→1 | 10.500→11.333 | 0.320→0.253 | 5/10→5/10 |
| lookalike | 2 | 1 | 111 | 6 | 0→0 | 0→0 | 11.167→16.333 | 0.383→0.182 | 2/2→2/2 |
| lookalike | 2 | 2 | 206 | 6 | 0→3 | 0→2 | 8.500→12.667 | 0.607→0.403 | 10/10→5/9 * |
| lookalike | 2 | 3 | 206 | 6 | 0→3 | 0→2 | 8.500→12.667 | 0.607→0.403 | 10/10→5/9 * |
| lookalike_unwatched | 2 | 0 | 111 | 6 | 0→4 | 0→1 | 13.167→13.333 | 0.294→0.249 | 6/6→6/6 |
| lookalike_unwatched | 2 | 1 | 111 | 6 | 1→1 | 0→0 | 13.833→16.167 | 0.279→0.178 | 2/2→2/2 |
| lookalike_unwatched | 2 | 2 | 206 | 6 | 1→4 | 0→2 | 7.333→10.500 | 0.668→0.435 | 5/5→5/5 |
| lookalike_unwatched | 2 | 3 | 206 | 6 | 1→4 | 0→2 | 7.333→10.500 | 0.668→0.435 | 5/5→5/5 |

C = conservative, N = neutral. Confident false joins count mixed entities with an accepted cross-truth link at p ≥ 0.8. Fragmentation is resolved entities per matched truth object; mixed entities count for each object they contain. B³ uses every attributed recorded region, singletonizing unresolved regions. Ghosts are counted separately; missed detections are outside this population. Duplicate boxes remain separate items. Each row has its own population; rows are not pooled.

* Conditional oracle graders emitted different check sets. These raw passed/total counts are disclosed, not directly compared. The JSON preserves every answer, raw check and changed or missing check. Existing tolerances and failures were kept.

Lookalike uses tracker-only same_as=False. Rung 3 uses the existing landmark ablation to omit simulator-named survey handles; motion-kind declarations remain. It is not an adaptive-agent ladder result. Native labels were retained; no synonym or pass labels were planted. Two seeds establish this measured failure, not general safety or statistical superiority.

The first attempt remains at ../neutral-20260927-e0d. Its native rung3 survey violates the no-truth-ID constraint; the run also stopped after 12 paired cases on an overly strict check-population assertion. Protocol 2 repairs the experiment without changing core code or grader tolerances. No original record was edited.

Independent audit recomputed mixed entities, confident false joins, fragmentation and B³ from saved partitions/owners, rechecked every record file hash, and read all ledger claims (including retracted) through read-only SQLite. All 18 cases agree; none of the 54 saved stores contains a held-out object ID as a name or entity handle.
