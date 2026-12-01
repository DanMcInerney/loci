# benchmarks/vsi

The VSI tier's data. The code is `loci_bench.vsi_*` (runner `vsi_bench`); the plan is `../missions/vsi-tier-plan.md`.

| File | What |
| --- | --- |
| `subset.json` | The frozen subset: 14 videos (8 posed ARKitScenes homes, 6 floor videos of ScanNet and ScanNet++), 158 questions, 53 of them core. Only loaded now (`vsi_subset.load`). The rule that made it is in `vsi_subset`'s docstring |
| `subset-wide.json` | Every debiased core question on every video that has one, richest first. `python -m loci_bench.vsi_subset wide` rebuilds it from `subset.json` and the local dataset, byte for byte (`e2e/test_vsi_loop.py` checks it) |
| `subset-wide-min3.json`, `subset-wide-min8.json` | The wide sweep cut to videos with at least 3 or 8 core questions (`wide --min-core 3`, `--min-core 8`) |
| `t0.json` | The T0 evidence `subset.json` was frozen from: which question types an ideal writer's store carried, with a pose and without. Kept as the record of that choice. The code that produced it (`vsi_t0`) and the freezing code are gone with the pre-plug-and-play core |

Free checks: `uv run --group e2e --group vsi --group dev pytest e2e/test_vsi_loop.py e2e/test_vsi_official_scoring.py -q -n 0`.
The smoke: `uv run --group e2e --group vsi python -m loci_bench.vsi_bench run vsi-smoke --arms loci,none,context`.
