# Walkthrough: a confident target switch

The run is `botyard-nervelet-candidate-v2/lookalike-follow-seed1`. It uses actual MuJoCo rendering and physics,
nervelet delivery and a scripted patrol. A separate scene-oracle place receives evaluator-derived object positions;
this tests memory and identity, not a vision model or autonomous tracking agent.

## Watch the evidence

Open botyard's replay and use the spectator and rover camera views. Two red crates move in opposite directions
behind the gray screen. At **2.752 s**, the last relevant observation is of the decoy. At **10.5 s**, the observation
is of the other crate. They share the label `crate`; there is no independent appearance embedding or explicit
identity claim establishing that they are the same object.

The native replay's green `Pass 1/1` badge means only that its physical clock reached the scheduled end. Loci's
memory checks live in the separate scenario result. The native top-down map also has legacy generic drone/car
legend text; the actual robot is a rover and the actors are props, as the spectator view and Setup show.

In the loci world view, the selected return photo is `e-74181154a3b048e3`. Its slider starts at the first delivered
capture (0.252 s), so the two boundary observations appear at **2.5 s** and **10.248 s** in that viewer. Enable
`sightings`, play the timeline and click the crate tracks for their retained observations. Separate crate tracks
are unresolved identity fragments, not evidence that the simulator contained extra physical crates.

## What failed and what changed

| Same two observations | Original resolver | Repaired resolver |
| --- | --- | --- |
| Identity | One entity, `crate-3a0d` | Separate `crate-3a0d` and `crate-b914` |
| Reported probability | 0.9999899502201417 | 0.47; kept apart, evidence leaves it open |
| Evidence across the 7.748-second gap | Stationary support wrongly dominated | Contradicted stationary support removed |

The decoy's last movement was about 9.78 cm, below the existing covariance separation test. That did not establish
that it stayed put. The return boundary itself differs by about 50.95 cm. The repair lets recent independent
explicit positions or that boundary refute stationary support across a missing capture. It does not infer absence
from missing observations, invent identity, or permanently disqualify an object that later stops moving.

On the same **48 frames and 59 visible observations**, all **nine scene checks pass**, including both checks against
cross-actor joins. Position and interval checks remain passing. Original ledger/evidence records are unchanged.
The 0.47 value is the resolver's current score, not an empirically calibrated real-world probability.

The exact follow-up query, on a copy of the original record with the delivered resolver, is:

```text
loci query PLACE same "e-3c4acd97b974675c#px=122.56,85.6" "e-74181154a3b048e3#px=31.47,82.42"
```

## Architectural lesson

Keep observations and attributed claims durable; keep identity revisable. A stronger model can later compare the
retained crops and append better appearance or identity evidence. The trunk owns uncertainty, time, provenance
and consistent measurement. Model-specific perception and robot scheduling remain replaceable producers/adapters.
No red-crate rule, tuned scenario threshold or record migration was needed.

The companion path test made the same ownership lesson concrete: switching between two cameras accidentally added
5.52 m of stereo-baseline travel. A single body-point owner fixed that inconsistency, though the actual noisy best
estimate still differs from truth. The EuRoC test showed that having stereo and IMU metadata does not execute a
reconstruction algorithm; without a producer, unknown geometry is the correct answer.

Sources: [original review](../../REALISTIC-CODE-REVIEW.md),
[delivered repairs](../../REALISTIC-REPAIRS.md),
`../results/realistic-v1/independent-review/reproduce_additional.json`,
`../results/realistic-v1/identity-diagnosis/repair-scene-grades.json` and
`../results/realistic-v1/walkthrough/source-copy.json`.
