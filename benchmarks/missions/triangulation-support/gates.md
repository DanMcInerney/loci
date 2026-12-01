# Gates for the majority box-support rule (registered before measuring)

From the plan, section 5.4. Operational choices are fixed here, before any held-out number was computed.

Rule under test: `triangulation.support_needed(n)` = n when n <= 3, else max(3, n // 2 + 1). The "all boxes" arm (today's
rule, master 35ed9b1) is the same code with `support_needed = lambda n: n`, patched in the worker process only
(`measure.py`). Both arms read the same copied stores read-only. Variant `as_written`; the words resolve is the honest
agent-comparable one, the truth resolve is a grader-only ceiling and is reported, never gated.

Store sets: Sonnet-medium (`stores-medium`, loops plain, header, digest, header+digest), Haiku v3 and Sonnet-high v3
(`stores`, loops plain, recall), held out. T0 data: the home 40-frame packages only.

| Gate | Pass |
| --- | --- |
| G-TRI1 | Home, words resolve, plain-loop stores, pooled per store set (medium, Haiku v3, Sonnet-high v3), majority minus all, paired by (model, package, loop, question), 90% interval clustered by home: mean >= +0.01 in at least two of three sets, and lower bound >= -0.01 in all three. Every other loop's pooled lower bound (per set) >= -0.02 |
| G-TRI2 | Confidently wrong (count of rows) does not rise in any scene x store set (pooled over loops) |
| G-TRI3 | Partially supported fits matched to a truth object, pooled over all home stores measured (n >= 15): the thing's 95% radius covers the centre error in >= 0.90 of them |
| G-TRI4 | T0 home, settings `ideal` and `all`: no family's mean score drops by more than 0.02 (majority minus all) |
| G-TRI5 | Rendered e2e: 247 passed with only the 2 known seed-1 lookalike failures; car counterfactual rows identical (medium stores) |

Decision: adopt only if all five pass; otherwise the code stays behind `support_needed` (default restored to all boxes),
TRI1's message fix stays, and the reason is recorded.
