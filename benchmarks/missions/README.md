# Mission test results

Compact, reproducible outputs of the mission tests (MISSION-TESTS.md). The findings behind each run are in
FINDINGS.md's log (29–30 September 2026).

| Folder | What it holds |
| --- | --- |
| `t2/t2-haiku-s` | Haiku 4.5, first round, read interface v1: a paired subset of 126 questions × loci:plain, loci:recall, log:plain, frames, floor |
| `t2/t2-haiku-v2` | The same questions, loci arms re-asked on the read interface v2 (other arms copied) |
| `t2/t2-sonnet-v2` | Sonnet 5.5 high, the same questions and arms on the v2 interface |
| `t2/t2-haiku-v3`, `t2/t2-sonnet-v3` | Both models after the moving-target fix and the test repairs: fresh plans, all arms |
| `t0/t0-v1` … | The free scripted-agent rehearsal per loci version: scores by family and flaw dial (`-long`: 600 s flights) |
| `t0/t0-v5-long`, `t0/t0-v5-long-agent` | T0 on the three 600 s flights after the agent-identity fix (`--identity loci` and `agent`), settings ideal and all |
| `t0/t0-v6`, `t0/t0-v6-agent` | T0 with the second opinion: the writer rechecks flagged refs (`recheck`) and reuses words the digest shows (`reuse`); `t0-signals.md` has the flags' precision, recall and threshold sweep |
| `t0/t0-v6b`, `t0/t0-v6b-agent` | The same after the review's fixes (every flag the writer acts on recorded; one test for "shown") |
| `t0/t0-v6-long` | The recheck settings on the 600 s flights |
| `cf/base` | The one-call counterfactual (`mission_counterfactual`) on the 84 copied T1 stores: as written and with a declared ground, words and truth (ceiling) resolves, beside the paid v3 agents |
| `cf/F0`, `cf/F0.5`, `cf/F1` (`-d15`: Sonnet at range doubt 1.5; `F0.5-fixed`: after the ray guards) | The ground's centre-height sweep that chose CENTRE_HEIGHT 0.5 |
| `write-signals/summary.md` | The second opinion, the digest's vocabulary and each loop arm's packet cost, measured on the 84 copied T1 stores (`write_signals`) |
| `guide-check/summary.json` | Every memory-guide call run on the 84 copied stores: refusals and answer sizes |
| `t1/t1-sonnet-medium*`, `t2/t2-sonnet-medium` | The paid Sonnet 5.5 medium round: car tapes, every tape's usage and quality, T2 grades, report, the paired arm table (`arms.md`) and the transcript review (`review.md`) |
| `t1/t1-sonnet-medium/cost.md` | Cost per T1 arm with turn batching controlled (`tape_cost`) |
| `identity-replay/` | `loci`, `words` and `agent` identity measured on held-out stores and T0 under registered gates; the join diagnostic (`join_signals`) |
| `triangulation-support/` | Majority box support measured against all boxes under registered gates (not adopted; `measure.py` measured commit d489a4a) |
| `count-doubt/` | `find`'s count with honest doubt: confidently wrong, coverage and growth on 168 stores, master against the branch |
| `record-help/` | Receipt growth from `kept_apart_why` and `unplaced` on the Sonnet-medium stores |
| `grader-v5/` | last_seen coverage at the evidence's time resolution re-graded on five rounds; the home `seen` calibration and the `packages-v5` diff |
| `integrated-next-steps/` | The free next steps integrated: the one-call counterfactual and T0, master against the branch, and the final suites |
| `handoff-probes/` | What agents write (claims by attribute, 168 stores), what a resuming agent would read, and doubt by sightings (HANDOFF.md §2–4) |
| `t1/t1-*/car-*` | Car tapes: the agent's own records per photo (`tape.json`), its usage (`result.json`) and prompt |
| `t1/t1-*-usage.json` | Every tape's completion, cost, time and tool calls, both missions |

In each `t2` run: `report.md` has the tables, paired comparisons, validity gates and tape quality; `grades.jsonl`
has one row per call (score, coverage, confidently wrong, tool calls, tokens, dollars); `plan.json` is the frozen plan.

Not kept here:
- **Photos, stores and transcripts.** They are large, and transcripts embed images.
- **ARKitScenes-derived records** (the home tapes' poses and packages). The dataset's licence keeps its data out of
  repositories.

Everything is rebuilt from the dataset and botyard with the commands in MISSION-TESTS.md; the raw outputs live
under `e2e/results/missions` (git-ignored).
