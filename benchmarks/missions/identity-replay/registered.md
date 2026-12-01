# Lane ID: the gates, registered before any measurement

Written into the plan (next-steps §4.4) and committed here before the first counterfactual or T0 row of this lane was
made. A rule X in {`words`, `agent`} replaces `loci` as the default only if all four hold. The decisive data are the
held-out v3 stores (Haiku and Sonnet high; plain and recall) and T0 on the 40-keyframe packages; the Sonnet medium stores
are the confirmation cell. Each cell is paired by question and clustered by home or flight (90% interval).

| Gate | Measure | Pass |
| --- | --- | --- |
| G-ID1 no harm | Words resolve, as_written, pooled over loops. Per scene (car, home) x store set (Haiku v3, Sonnet-high v3, Sonnet medium): six cells | Every cell's mean at least -0.005 and its lower 90% bound at least -0.03 |
| G-ID2 no new confident errors | Pooled per scene over the three store sets | X's confidently-wrong rate <= `loci`'s + 0.01 |
| G-ID3 the capture | car-seed4 header C2 and C2b last_seen (medium); the pooled car last_seen + looked_back + ground distance | Both questions right under X; the pooled family at least `loci`'s |
| G-ID4 T0 sanity | 40-keyframe T0, settings `ideal`, `miss`, `drift`, `all`, per scene | X - `loci` at least -0.02 per setting; no family below -0.05 |

Decision rule: if both rules pass, the one with the higher pooled score; if neither, the default stays `loci`, the option
stays available, and the failed gate is recorded.

Measured with the oracle of lane C's commit fe90601 (the count's bounds when `find` gives them, and "other colours"
leaving out the mission's colour rows), identities `loci`, `words` and `agent`, the one-call counterfactual
(`mission_counterfactual run --variants as_written --resolves words,truth --identity X`). T0 as `mission_t0 --identity X
--settings ideal,miss,drift,all` on the 21 forty-keyframe packages. Stores and packages are read-only copies; nothing
paid.
