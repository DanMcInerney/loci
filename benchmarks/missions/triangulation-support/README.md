# Box triangulation support: majority against all boxes (lane TRI)

Free, read-only, on copied stores. Gates were registered in `gates.md` before measuring. Tool: `measure.py`. Raw rows
live in the session scratchpad (not kept). Code under test: commit `d489a4a` (`triangulation.support_needed`); `measure.py` needs a checkout of it to rerun.

## Decision: not adopted, and the majority code was removed (simple: a process-global option reachable only by patching). The evidence stays here.

| Gate | Result | Numbers |
| --- | --- | --- |
| G-TRI1 | **FAIL** | Plain-loop home, words, majority - all: medium **+0.025 [+0.002, +0.061]**; Haiku v3 **-0.009 [-0.021, +0.000]**; Sonnet-high v3 **-0.004 [-0.014, +0.003]**. Mean >= +0.01 in 1 of 3 sets (needed 2). Lower bound >= -0.01 in 1 of 3 (Haiku -0.021, Sonnet -0.014 fail). Other loops' pooled lower bounds pass: medium digest -0.005, header -0.014, h+d -0.002; v3 recall Haiku +0.001, Sonnet -0.017 (all >= -0.02) |
| G-TRI2 | pass | Confidently wrong, pooled over loops: medium home 69 -> 69, car 49 -> 49; Haiku v3 home 54 -> 54; Sonnet-high v3 home 31 -> 31 |
| G-TRI3 | pass | Partly supported fits matched to truth, 95% radius covers: medium n 105, 1.000; v3 n 99, **0.949**; pooled n 204, 0.975 (median error 0.61 m and 0.69 m) |
| G-TRI4 | **FAIL** | T0 home 40-frame, `ideal` and `all`, per family majority - all: distance_now -0.025 / -0.030; vsi:object_abs_distance -0.018 / -0.059; vsi:object_rel_direction_hard 0 / -0.077 (n 26); room_size -0.012 / -0.050 (n 8). Worst -0.077 (limit -0.020). Gains: object_size +0.006 / +0.018 |
| G-TRI5 | pass | Rendered e2e with the majority rule on: 247 passed, 2 failed (the two known seed-1 lookalike failures: `lookalike-2-left`, `lookalike-3-left`), 2 skipped, 7 xfailed. Medium car rows identical in all four loops: 568 pairs, 0 differ, 0 wins or losses |

The medium gain (+0.025 plain) replicates the planning prototype, but it came from the stores that motivated the rule.
The held-out v3 stores (Haiku and Sonnet-high agents, plain and recall loops) show no gain and a small loss on plain: Haiku plain w1/l9. So the gain is not shown to generalise, and the
T0 ideal-setting loss on distance families shows a placement cost even with honest ranges.

## Tables

- `gates-result.md`: G-TRI1 and G-TRI2, words resolve, per store set x scene x loop.
- `gates-result-truth.md`: the same on the truth resolve (a grader-only ceiling; reported, never gated). Medium plain
  +0.118 [+0.038, +0.216]; Haiku v3 plain -0.029 [-0.058, -0.006]; Sonnet-high v3 plain -0.006.
- `placement.md`: placement and G-TRI3 (home stores: 44 medium, 44 v3). Refused for the support rule, all -> majority:
  medium 266 -> 199, v3 300 -> 271. Matched fits' coverage of the 95% radius: all-boxes 0.979 / 0.990, majority 0.988 / 0.975.
- `t0-result.md`: G-TRI4.

## Method notes

- The "all" arm replaced `support_needed` by `lambda n: n` in the worker process only (code of d489a4a).
- v3 stores are the 44 home stores of `scratchpad/stores` (Haiku and Sonnet-high; loops plain and recall); the v3 car
  stores were not run (self-moving kinds are never box-triangulated; medium car rows are identical).
- T0 runs inline (one worker per rule, the patch is process-global) on copies of the 11 home 40-frame packages.
- Unit tests at d489a4a with the majority rule on: 3301 passed. After removing the majority code and fixing the messages: 3387 passed (one failure, `test_docs.py::test_the_reference_is_generated_from_the_code`, is lane R's merged help text: docs/reference.md needs regenerating), rendered e2e 247 passed with the same 2 known failures.
