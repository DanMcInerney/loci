# Free interface twins

Status: **hypothesis_failed**. 20 observations per trial; two repeats; USD 0.

- Model-free scripted policy: truth controls identity-choice noise; no LLM or image perception ran; USD 0.
- All arms use identical fidelity fixture bytes. These schematic inventory tags are not unmarked-object recognition.
- q is a Bernoulli correctness probability when correct and wrong candidates are available, not realized accuracy.
- The policy ignores list position. Memory/perception order can alter available candidates, not a model's anchoring bias.
- The label-afresh arm writes the same supplied labels without identity assertions; it is not a live files-and-Python baseline.
- The floor supplies no metric poses or object positions; placement unknowns are legitimate and retained.
- Claim partitions include only asserted same_as p>0.5 edges; negative/neutral/conflicting claims are reported apart.
- Confident false joins use resolved same-query confidence, with asserted probabilities preserved for comparison.
- Perception-first settles the preceding frame; at-write and delayed identification are reported separately.
- Checkpoint grades precede terminal settlement. Final grades include a terminal packet and optional final association batch.
- Slice text sizes are chars/4 estimates, not tokenizer or provider usage. Model tokens are unavailable in scripted transcripts.
- Swap probe uses two visually identical schematic chairs with held-out identities exchanged; the script intentionally chooses wrong.
- Original v2 H15, fragmentation and false-join gates remain unchanged; supplementary identity diagnostics cannot replace them.
- Strict superiority is impossible when claim agreement already equals one; such observed ceilings stay failed, not passed.
- Five- and twenty-frame checkpoints contain different item populations; increasing agreement is a prespecified diagnostic, not causal proof.

| Order | q | Repeat | Fragmentation | Unmatched things | Confident false joins | At-write re-ID | Delayed re-ID | Calls/obs |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| label_afresh | None | 11 | 15.5 | 0 | 0 | 0 | unavailable | 1 |
| label_afresh | None | 29 | 15.5 | 0 | 0 | 0 | unavailable | 1 |
| memory_first | 1.0 | 11 | 1 | 0 | 0 | 1 | unavailable | 2.05 |
| memory_first | 1.0 | 29 | 1 | 0 | 0 | 1 | unavailable | 2.05 |
| memory_first | 0.9 | 11 | 3.5 | 0 | 3 | 0.862 | unavailable | 2.05 |
| memory_first | 0.9 | 29 | 2.75 | 0 | 1 | 0.897 | unavailable | 2.05 |
| memory_first | 0.7 | 11 | 6.25 | 0 | 6 | 0.707 | unavailable | 2.05 |
| memory_first | 0.7 | 29 | 5.25 | 0 | 5 | 0.724 | unavailable | 2.05 |
| perception_first | 1.0 | 11 | 1 | 0 | 0 | 0 | 1 | 2.1 |
| perception_first | 1.0 | 29 | 1 | 0 | 0 | 0 | 1 | 2.1 |
| perception_first | 0.9 | 11 | 3 | 0 | 4 | 0 | 0.862 | 2.1 |
| perception_first | 0.9 | 29 | 2.75 | 0 | 2 | 0 | 0.897 | 2.1 |
| perception_first | 0.7 | 11 | 4.75 | 0 | 5 | 0 | 0.724 | 2.1 |
| perception_first | 0.7 | 29 | 4.5 | 0 | 4 | 0 | 0.741 | 2.1 |

| Order | q | Frame | Claim B³ F1 | Belief B³ F1 |
|---|---:|---:|---:|---:|
| memory_first | 1.0 | 5 | 1.0000 | 1.0000 |
| memory_first | 1.0 | 20 | 1.0000 | 1.0000 |
| memory_first | 0.9 | 5 | 0.7910 | 0.7165 |
| memory_first | 0.9 | 20 | 0.5853 | 0.7223 |
| memory_first | 0.7 | 5 | 0.7844 | 0.7967 |
| memory_first | 0.7 | 20 | 0.5290 | 0.6070 |
| perception_first | 1.0 | 5 | 1.0000 | 1.0000 |
| perception_first | 1.0 | 20 | 1.0000 | 1.0000 |
| perception_first | 0.9 | 5 | 0.8279 | 0.8221 |
| perception_first | 0.9 | 20 | 0.6360 | 0.7249 |
| perception_first | 0.7 | 5 | 1.0000 | 0.8582 |
| perception_first | 0.7 | 20 | 0.6748 | 0.6433 |

memory_first q=1.0: failed gates: none.

Claim-agreement ceiling at frames 5, 20: strict superiority is impossible; no pass inferred.


memory_first q=0.9: failed gates: false_joins, belief_above_claim.


memory_first q=0.7: failed gates: false_joins, agreement_rises.


perception_first q=1.0: failed gates: none.

Claim-agreement ceiling at frames 5, 20: strict superiority is impossible; no pass inferred.


perception_first q=0.9: failed gates: false_joins, belief_above_claim, agreement_rises.


perception_first q=0.7: failed gates: false_joins, belief_above_claim, agreement_rises.

Claim-agreement ceiling at frames 5: strict superiority is impossible; no pass inferred.


Swap gate: False; confident false joins: 2; open/refused: 0.

Raw stores, receipts, claims, slices and transcripts are retained per trial. Checkpoints are in result.json; config.json was written before execution. Failures were not retuned away.

Supplementary identity probes (version 1, separate from original gates):

- ambiguity: True; 2/2 pairs meet that diagnostic.
- contradiction: True; 2/2 pairs meet that diagnostic.