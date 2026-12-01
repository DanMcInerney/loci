# Independent implementation review

27 September 2026. A fresh reviewer inspected the joined working-tree candidate against `71cd444`, after its
full unit suite passed 1,769 tests with 11 existing expected failures. The reviewer made no code changes.
This is the original **changes required** judgment; the delivered repair and its checks are recorded separately
in FINDINGS.md. No second independent review is claimed.

| Priority | Finding | Reproduction |
| --- | --- | --- |
| P1 | Spatial Gaussian radii lost broad log-scale uncertainty | A person prior of 0.2 m/rotation, relative sigma 0.5, and five rotations gave a 1 m point with radius95 0.85 m: only 87.8% of the declared lognormal prior was covered. Relative sigma 1 gave 82.7%. |
| P1 | Absolute metre noise was scaled with actuator calibration | Calibrating 0.2 nominal to 0.1 m/rotation turned a later independent sigma 1 m into 0.5 m; calibrating to 0.4 made it 2 m. |
| P2 | Numerical pose anchors could appear to calibrate a dangling move | A calibrated A-to-B displacement followed by a fixed one-metre B-to-C displacement does not identify scale. At 10 km nominal, regularization narrowed log sigma from 0.5270 to 0.4663 and reported fitted. |
| P2 | Finite accepted priors could poison every resolve | Relative sigma 1e-200 divided by zero; 1e200 overflowed. The invalid numerics occurred after commit, inside Frames, affecting unrelated reads too. |
| P2 | Empty producer runs disappeared behind cached beliefs | Resolve names, run a producer returning no claims, then request its receipt: unknown_run despite a committed run. The cache tip excluded runs. |
| P2 | Suggested notes were not bounded | Fifty valid notes of roughly 4,000 characters produced a 200,291-character concise search result for one suggested entity. |
| P2 | Path scale summaries overwrote disconnected fits | Two components with 0.1 and 0.4 m/rotation retained both in calibrations, but camera_path exposed only the latter under their common parameter key. |
| P3 | Search alternative controls accepted truthy non-booleans | alternatives="false" enabled the new envelope; 0, 1 and None also passed without an actionable error. |

The reviewer ran 92 focused model-free tests successfully in 10.55 seconds. Those tests did not detect these
reproductions. This is why passing tests and independent review are reported separately.

Coverage gaps: the scripted fidelity fixture supplies simulated positions and tagged identity, not actuator
commands or an actual reasoning agent. Its curves cannot validate calibration numerics, raw recognition, or
live compaction recovery. Distribution-coverage and boundary reproductions are required for the repairs.
