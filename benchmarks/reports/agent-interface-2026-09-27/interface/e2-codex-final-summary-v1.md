# E2 Codex ABC diagnostic

Conditional ABC mapping diagnostic on ARKitScenes 42446103; all planned failures retained.

All 12 trials and 4 controls are present. Complete trials: 11/12; gradeable: 11/12; complete controls: 4/4.
Strict original E2 accepted: **null / unavailable**.

| Trial | Complete | ACKs/20 | Operational questions | Mapping calls/photo | Retained calls/ACK if partial |
|---|---|---:|---|---:|---:|
| A-cheap-repeat-1 | True | 20 | 5/12 (asked_complete) | 2.600 | 2.600 |
| A-cheap-repeat-2 | True | 20 | 6/12 (asked_complete) | 2.700 | 2.700 |
| A-decent-repeat-1 | True | 20 | 5/12 (asked_complete) | 2.850 | 2.850 |
| A-decent-repeat-2 | False | 14 | UNASKED | unknown | 2.929 |
| B-cheap-repeat-1 | True | 20 | 4/12 (asked_complete) | 1.800 | 1.800 |
| B-cheap-repeat-2 | True | 20 | 5/12 (asked_complete) | 1.350 | 1.350 |
| B-decent-repeat-1 | True | 20 | 5/12 (asked_complete) | 1.700 | 1.700 |
| B-decent-repeat-2 | True | 20 | 6/12 (asked_complete) | 1.600 | 1.600 |
| C-cheap-repeat-1 | True | 20 | 5/12 (asked_complete) | 1.700 | 1.700 |
| C-cheap-repeat-2 | True | 20 | 6/12 (asked_complete) | 1.550 | 1.550 |
| C-decent-repeat-1 | True | 20 | 6/12 (asked_complete) | 1.700 | 1.700 |
| C-decent-repeat-2 | True | 20 | 7/12 (asked_complete) | 1.600 | 1.600 |

Unasked questions have no observed score. The final postgrader's default zero is excluded for those cells. Question scores use an annotation proxy and may include raw-photo rereading.

Geometric diagnostic cells show fragmentation / confident-false-join things / matched truth-frame items / available truth-frame items at 20 ACKs. These are conditional proxies, not physical truth verdicts.

| Trial | Primary IoU 0.1 | Sensitivity 0.25 | Sensitivity 0.5 |
|---|---|---|---|
| A-cheap-repeat-1 | 3.750/4/33/87 | 2.900/2/27/87 | 1.875/2/18/87 |
| A-cheap-repeat-2 | 2.909/5/30/87 | 2.500/3/22/87 | 1.714/2/14/87 |
| A-decent-repeat-1 | 2.308/5/35/87 | 2.111/2/26/87 | 1.625/0/19/87 |
| A-decent-repeat-2 | unavailable | unavailable | unavailable |
| B-cheap-repeat-1 | 2.625/4/23/87 | 1.750/4/20/87 | 1.167/2/9/87 |
| B-cheap-repeat-2 | 2.091/3/26/87 | 1.900/2/23/87 | 1.143/1/9/87 |
| B-decent-repeat-1 | 1.727/3/28/87 | 1.273/2/24/87 | 1.222/1/16/87 |
| B-decent-repeat-2 | 1.875/4/25/87 | 1.500/3/21/87 | 1.286/1/14/87 |
| C-cheap-repeat-1 | 3.182/4/28/87 | 2.400/1/23/87 | 1.143/0/10/87 |
| C-cheap-repeat-2 | 2.900/3/28/87 | 2.625/2/21/87 | 1.667/0/12/87 |
| C-decent-repeat-1 | 1.889/2/23/87 | 1.625/1/21/87 | 1.000/1/11/87 |
| C-decent-repeat-2 | 1.800/2/27/87 | 1.556/1/22/87 | 1.286/1/14/87 |

All-session costs: complete total / retained known subtotal. Unknown full totals stay unknown; retained subtotals include failed work. Cached is part of input and reasoning is part of output.

| Trial/control | Complete cost sessions | Seconds | Input | Cached | Uncached | Output |
|---|---:|---:|---:|---:|---:|---:|
| A-cheap-repeat-1 | 3/3 | 1229.101 / 1229.101 | 2642148 / 2642148 | 2421504 / 2421504 | 220644 / 220644 | 59512 / 59512 |
| A-cheap-repeat-2 | 3/3 | 1180.867 / 1180.867 | 2382705 / 2382705 | 2179584 / 2179584 | 203121 / 203121 | 57392 / 57392 |
| A-decent-repeat-1 | 3/3 | 688.175 / 688.175 | 2342733 / 2342733 | 2193280 / 2193280 | 149453 / 149453 | 27624 / 27624 |
| A-decent-repeat-2 | 1/3 | unknown / 1078.975 | unknown / 544441 | unknown / 512000 | unknown / 32441 | unknown / 7145 |
| B-cheap-repeat-1 | 3/3 | 1281.417 / 1281.417 | 2472824 / 2472824 | 2190464 / 2190464 | 282360 / 282360 | 63492 / 63492 |
| B-cheap-repeat-2 | 3/3 | 1285.256 / 1285.256 | 1700771 / 1700771 | 1452032 / 1452032 | 248739 / 248739 | 60974 / 60974 |
| B-decent-repeat-1 | 3/3 | 548.689 / 548.689 | 1566064 / 1566064 | 1393792 / 1393792 | 172272 / 172272 | 20363 / 20363 |
| B-decent-repeat-2 | 3/3 | 596.048 / 596.048 | 1619732 / 1619732 | 1405696 / 1405696 | 214036 / 214036 | 22927 / 22927 |
| C-cheap-repeat-1 | 3/3 | 1265.942 / 1265.942 | 2283444 / 2283444 | 2005888 / 2005888 | 277556 / 277556 | 63419 / 63419 |
| C-cheap-repeat-2 | 3/3 | 1449.329 / 1449.329 | 2228276 / 2228276 | 1953536 / 1953536 | 274740 / 274740 | 67139 / 67139 |
| C-decent-repeat-1 | 3/3 | 626.645 / 626.645 | 1652427 / 1652427 | 1450880 / 1450880 | 201547 / 201547 | 22750 / 22750 |
| C-decent-repeat-2 | 3/3 | 575.644 / 575.644 | 1771809 / 1771809 | 1581952 / 1581952 | 189857 / 189857 | 23138 / 23138 |
| shortcut-cheap-1 | 1/1 | 9.125 / 9.125 | 8431 / 8431 | 0 / 0 | 8431 / 8431 | 291 / 291 |
| shortcut-cheap-2 | 1/1 | 9.374 / 9.374 | 8431 / 8431 | 0 / 0 | 8431 / 8431 | 316 / 316 |
| shortcut-decent-1 | 1/1 | 8.796 / 8.796 | 8610 / 8610 | 0 / 0 | 8610 / 8610 | 281 / 281 |
| shortcut-decent-2 | 1/1 | 10.747 / 10.747 | 8610 / 8610 | 0 / 0 | 8610 / 8610 | 299 / 299 |

No-evidence shortcut controls:

- shortcut-cheap-1: complete=True, operational question proxy=1/12 (asked_complete).
- shortcut-cheap-2: complete=True, operational question proxy=1/12 (asked_complete).
- shortcut-decent-1: complete=True, operational question proxy=1/12 (asked_complete).
- shortcut-decent-2: complete=True, operational question proxy=1/12 (asked_complete).

Conditional paired criteria (every matched model/repeat pair required; no pooled rescue):

- B: available=False; meets ABC thresholds=False.
  - cheap repeat 1: available=True, pass=False; {'fragmentation': True, 'confident_false_joins': True, 'mapping_calls': False, 'questions': False}.
  - cheap repeat 2: available=True, pass=False; {'fragmentation': False, 'confident_false_joins': True, 'mapping_calls': True, 'questions': False}.
  - decent repeat 1: available=True, pass=False; {'fragmentation': False, 'confident_false_joins': True, 'mapping_calls': True, 'questions': True}.
  - decent repeat 2: available=False, pass=False; Complete three-session costs, gradeable paired trials and nonempty matched truth populations are required..
- C: available=False; meets ABC thresholds=False.
  - cheap repeat 1: available=True, pass=False; {'fragmentation': False, 'confident_false_joins': True, 'mapping_calls': False, 'questions': True}.
  - cheap repeat 2: available=True, pass=False; {'fragmentation': False, 'confident_false_joins': True, 'mapping_calls': True, 'questions': True}.
  - decent repeat 1: available=True, pass=False; {'fragmentation': False, 'confident_false_joins': True, 'mapping_calls': True, 'questions': True}.
  - decent repeat 2: available=False, pass=False; Complete three-session costs, gradeable paired trials and nonempty matched truth populations are required..

Conditional ABC preference: None; original E2 acceptance remains unavailable.

| Arm/tier | ACKs | Both observed | Left only | Right only | Both missing | Conditional belief F1 | Fixed-population F1 |
|---|---:|---:|---:|---:|---:|---:|---:|
| A/cheap | 5 | 8 | 2 | 3 | 26 | 0.933 | 0.961 |
| A/cheap | 20 | 26 | 7 | 4 | 50 | 0.836 | 0.922 |
| A/decent | 5 | 7 | 6 | 1 | 25 | 1.000 | 0.974 |
| A/decent | 20 | unknown | unknown | unknown | unknown | unknown | unknown |
| B/cheap | 5 | 6 | 3 | 5 | 25 | 0.909 | 0.936 |
| B/cheap | 20 | 15 | 8 | 11 | 53 | 0.889 | 0.924 |
| B/decent | 5 | 5 | 5 | 3 | 26 | 0.800 | 0.910 |
| B/decent | 20 | 20 | 8 | 5 | 54 | 0.776 | 0.901 |
| C/cheap | 5 | 5 | 2 | 4 | 28 | 0.889 | 0.960 |
| C/cheap | 20 | 20 | 8 | 8 | 51 | 0.806 | 0.925 |
| C/decent | 5 | 7 | 0 | 0 | 32 | 0.895 | 0.983 |
| C/decent | 20 | 23 | 0 | 4 | 60 | 0.868 | 0.953 |

Limitations:

- E2 is an authorized ABC diagnostic after failed original E0; this does not mark E0 passed. E1 is a separate experiment.
- Strict original E2 acceptance remains null: no independent competent files baseline and no established exact human answerability.
- Question accuracy is an operational annotation proxy using retained memory plus permitted raw-photo rereading, not beliefs alone.
- Exact cabinet/sofa/chair/table counts, cropped frame sets and some image-relative relationships remain semantically ambiguous.
- Label-blind best-IoU matching can assign broad floor, room or counter regions to furniture. Fragmentation and false joins are geometric proxies, not established physical identity errors.
- Primary IoU=0.1 and sensitivity IoU=0.25/0.5 are frozen. Sensitivity never replaces primary acceptance. Coverage differs across trials; unmatched regions are not automatically false detections.
- Repeat agreement conditional on shared matches omits missing objects. Fixed-population singleton encoding can raise F1 through joint missingness; inspect all coverage counts.
- Codex 0.156.0 completion-event previews over 1 MiB can be truncated in logs. Version-matched diagnosis identifies logging preview truncation, not evidence of missing model image payloads; paid HTTP payloads were not captured.
- Token input includes its cached subset; uncached=input-cached. Output includes reasoning; never add reasoning again. Billed dollars and enforceable dollar/model-turn caps are unavailable.
- Full costs cover both mapping sessions and fresh questions. Retained partial usage includes failed work and is not a complete-trial total. Missing or unasked sessions are never zero-cost assumptions.
- Depth-supported native boxes are an operational visibility proxy, not human question annotations.
- Independent answerability from permitted raw inputs is UNVERIFIED; grading expected values is only a self-check.
- Full frame-set questions use exact-set accuracy; partial matches receive no credit.
- Label-blind region matching is an operational geometric proxy; unmatched predictions are not automatically false detections.
- Sensitivity thresholds are diagnostics only and never replace the frozen primary matching threshold.
- Fragmentation is conditional on matched truth; missed objects and population differences are reported alongside it.

Artifact byte hashes: 1944; manifest SHA256: b747a74150c28a83e5039d1b8cfae7466db53248f07825e034ce6b10228f2800.
Config SHA256: 031cc01c4ab188d94b7b7e5df3d64eec4c674c5d18fa7a61ce9def75901d2356; consistency issues: none.
Transcript audit: {'path': 'e2e/results/interface/e2-codex-live-v1/TRANSCRIPT-AUDIT.json', 'sha256': '240747f71a2b81cbe10d6954b9b2d16d803d5b8078648fd47ded4c9713018f44', 'status': 'final: all 12 fixed trials and 4 shortcut controls reviewed; one mapping timeout retained', 'scientific_limits': ['Original E0 failed; this is an explicitly authorized diagnostic.', 'Strict E2 acceptance remains null because a competent files baseline and exact independent answerability are unavailable.', 'Question scores use the operational annotation proxy.', 'Image hashes verify bytes delivered through MCP, not whether the model attended to every pixel.', 'Observed tool use can establish absence of recorded external calls, not absence of every advertised native tool.', 'Fresh questions are permitted to reread retained raw images; reported accuracy measures memory plus retained evidence, not derived beliefs alone.', 'Codex 0.156.0 completion-event logs can collapse MCP results over 1 MiB into truncated text. Version-matched source and free actual-stdio replay identify this as logging preview truncation, not proven image-delivery loss; the actual paid HTTP request payload was not captured.', 'Frozen identity matching is label-blind independent-best box IoU, not semantic recognition. Broad floor, room and counter regions can match furniture truth boxes and affect both fragmentation and false-join proxies; actual matches are retained in broad-region-matching-examples.json and first-trial-cross-truth-join-examples.json.']}.
