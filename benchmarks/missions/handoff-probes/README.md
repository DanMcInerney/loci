# Handoff probes (1 October 2026, free)

`probe.py` reproduces the three measurements in HANDOFF.md §2.3, §3.2 and §4.1 (FINDINGS, 1 October, "What agents
write, what a resuming agent would read, and whether memory grows surer"), on copied T1 stores. It only reads.

| Measurement | Stores | Result |
| --- | --- | --- |
| `census`: claims by attribute | all 168 real tapes (84 Sonnet 5.5 medium, 84 Haiku 4.5 and Sonnet 5.5 high v3) | sighting 22,272 · position 13,867 · same_as 13,840 · note 13,373 · searched 6,704 · retract 8 · interest, label, progress, pin, size, distance 0 |
| `resume`: what a resuming agent reads | sonnetmed home-42446103 header+digest, at mission end | brief 2,921 chars · digest 377 · rooms unknown (no depth) · camera_path 5,741 · agenda 7,634 · entities 11,783 · between robot and the doorway: a wall light (top-down, height ignored), 57 of 65 things not candidates |
| `doubt`: median 95% radius by sightings | the 44 Sonnet medium home stores | header+digest 4.53 m (seen once) → 3.42 → 2.82 → 2.15 → 1.95 (11+); plain has no clear trend, with 21 of 177 single sightings placed |

Copies come from `mission_counterfactual copy` (SQLite's backup API). Never point a probe at a store a run is using.
