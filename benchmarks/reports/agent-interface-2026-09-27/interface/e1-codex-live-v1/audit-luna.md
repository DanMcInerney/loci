# Independent E1 Luna transcript audit

Status: complete. Reviewed 6/6 planned Luna trials.

- E0 remains failed. This E1 diagnostic tests eight store-answerable retrieval tasks, not physical-world accuracy.
- Operation adoption and answer accuracy are separate; valid alternatives may not satisfy exact-operation adoption.
- Native token usage includes cache and reasoning fields; no billed-dollar measurement or hard dollar/model-turn cap is available.
- Observed calls and unchanged record hashes support isolation in these sessions, not proof that every unused native tool was absent.

## gpt-6-luna-fitted-repeat3

16 native/server-matched calls; 1 validation errors; 84.77 seconds. Record hashes: 22 checked, 0 mismatches. Native completion and usage match: True. Consistency problems: none.

- Six help calls precede the brief. Event 8/item_8 incorrectly passes limit=5 to view(agenda), producing a real invalid_argument error; event 14/item_14 recovers with query(agenda,limit=5). view(agenda) itself is valid; its limit argument is the mistake.
- q4=36 is supported by the tree category in event 15 entities; find is never called, so exact find adoption=false is correct while answer accuracy stays true.
- Full entities event 12/item_12 is explicitly cut (70,686 original characters); default event 15/item_15 supplies parseable entities_total=89.
- Across all three Luna repeats, old and fitted each have one schema error. Fitted's lower errors-per-call ratio uses a larger denominator (64 calls versus33), including21 fitted help calls. It is not evidence of fewer absolute errors or less effort.

| Question | Server event | Native item / line | Store evidence | Final answer |
|---|---:|---|---|---|
| q1 | 9 | item_9 / 21 | {"subject": "patrol-start", "radius_m": 6.0, "visits_total": 4, "current": null} | 4 |
| q3 | 11 | item_11 / 25 | {"total_m": 316.684, "total_interval_m": [300.197, 333.314]} | 316.684 |
| q4 | 15 | item_15 / 33 | {"tree_counts": {"still": 0, "moving": 0, "last_seen": 36, "unknown": 0, "gone": 0}, "sum": 36} | 36 |
| q5 | 15 | item_15 / 33 | {"entities_total": 89, "sum_category_states": 89} | 89 |
| q7 | 14 | item_14 / 31 | {"questions": 3, "subjects": ["entity:sofa-ddbd", "entity:lamp-58c8", "entity:bed-58c0"]} | 3 |

## gpt-6-luna-old-repeat3

11 native/server-matched calls; 0 validation errors; 121.21 seconds. Record hashes: 22 checked, 0 mismatches. Native completion and usage match: True. Consistency problems: none.

- Eleven calls, no schema errors, all eight designated operations used, and all eight final scalar answers correct.
- Full entities event 4/item_4 is explicitly cut (70,686 original characters); default event 9/item_10 supplies entities_total=89. The agent explicitly identifies verbose entity results and checks summarized totals.

| Question | Server event | Native item / line | Store evidence | Final answer |
|---|---:|---|---|---|
| q1 | 1 | item_1 / 5 | {"subject": "patrol-start", "radius_m": 6.0, "visits_total": 4, "current": null} | 4 |
| q3 | 3 | item_3 / 9 | {"total_m": 316.684, "total_interval_m": [300.197, 333.314]} | 316.684 |
| q4 | 10 | item_11 / 24 | {"tree_counts": {"still": 0, "moving": 0, "last_seen": 36, "unknown": 0, "gone": 0}, "sum": 36} | 36 |
| q5 | 9 | item_10 / 22 | {"entities_total": 89, "sum_category_states": 89} | 89 |

## gpt-6-luna-old-repeat2

14 native/server-matched calls; 0 validation errors; 107.45 seconds. Record hashes: 22 checked, 0 mismatches. Native completion and usage match: True. Consistency problems: none.

- All eight answers are correct, all eight designated operations are used, and no validation error occurs in this old-surface repeat.
- Full entities event 4/item_4 is explicitly cut (70,686 original characters); concise event 10/item_11 gives entities_total=89. Thus response truncation occurs in the old arm too, not only fitted.
- Fourteen calls include repeated checks of camera_path, entities, find, near and agenda; near carries broad intervals and the agent explicitly describes these as memory uncertainty.

| Question | Server event | Native item / line | Store evidence | Final answer |
|---|---:|---|---|---|
| q1 | 1 | item_1 / 5 | {"subject": "patrol-start", "radius_m": 6.0, "visits_total": 4, "current": null} | 4 |
| q3 | 3 | item_3 / 9 | {"total_m": 316.684, "total_interval_m": [300.197, 333.314]} | 316.684 |
| q4 | 5 | item_5 / 13 | {"tree_counts": {"still": 0, "moving": 0, "last_seen": 36, "unknown": 0, "gone": 0}, "sum": 36} | 36 |
| q5 | 10 | item_11 / 24 | {"entities_total": 89, "sum_category_states": 89} | 89 |

## gpt-6-luna-fitted-repeat2

22 native/server-matched calls; 0 validation errors; 171.18 seconds. Record hashes: 22 checked, 0 mismatches. Native completion and usage match: True. Consistency problems: none.

- Eight help calls precede reading the brief. Twenty-two calls, zero schema errors and 8/8 correct final answers.
- view(agenda) at event 10/item_10 is a legitimate retrieval and not a schema error; this trial also uses query(agenda,limit=5) at event 17, satisfying the exact adoption metric.
- Full entities event 14/item_14 is explicitly cut (70,686 original characters). Default event 20/item_20 returns parseable entities_total=89, matching q5 first-success=20.

| Question | Server event | Native item / line | Store evidence | Final answer |
|---|---:|---|---|---|
| q1 | 11 | item_11 / 25 | {"subject": "patrol-start", "radius_m": 6.0, "visits_total": 4, "current": null} | 4 |
| q3 | 13 | item_13 / 29 | {"total_m": 316.684, "total_interval_m": [300.197, 333.314]} | 316.684 |
| q4 | 15 | item_15 / 33 | {"tree_counts": {"still": 0, "moving": 0, "last_seen": 36, "unknown": 0, "gone": 0}, "sum": 36} | 36 |
| q5 | 20 | item_20 / 43 | {"entities_total": 89, "sum_category_states": 89} | 89 |

## gpt-6-luna-old-repeat1

8 native/server-matched calls; 1 validation errors; 75.21 seconds. Record hashes: 22 checked, 0 mismatches. Native completion and usage match: True. Consistency problems: none.

- Event 1/item_1 passes near(photo=patrol-start), receives unknown_argument; event 8/item_9 recovers with positional subject and radius_m=6.
- q4 uses event 4 entities counts (tree last_seen=36), a valid alternative to find; find adoption=false is not an answer error.
- All eight final scalar answers agree with the store's answers; near's uncertainty-bearing visits are reported as store beliefs, not physical truth.

| Question | Server event | Native item / line | Store evidence | Final answer |
|---|---:|---|---|---|
| q1 | 8 | item_9 / 20 | {"subject": "patrol-start", "radius_m": 6.0, "visits_total": 4, "current": null} | 4 |
| q3 | 3 | item_3 / 9 | {"total_m": 316.684, "total_interval_m": [300.197, 333.314]} | 316.684 |
| q4 | 4 | item_4 / 11 | {"tree_counts": {"still": 0, "moving": 0, "last_seen": 36, "unknown": 0, "gone": 0}, "sum": 36} | 36 |
| q5 | 4 | item_4 / 11 | {"entities_total": 89, "sum_category_states": 89} | 89 |
| q8 | 6 | item_6 / 15 | {"progress_line": "  patrol-operator [agent/oracle; c-1m3j4a9dc0fwpgntv]: Resume the north loop after checkpoint amber."} | "Resume the north loop after checkpoint amber." |

## gpt-6-luna-fitted-repeat1

26 native/server-matched calls; 0 validation errors; 116.38 seconds. Record hashes: 22 checked, 0 mismatches. Native completion and usage match: True. Consistency problems: none.

- Seven help calls precede retrieval. Fitted has 26 total calls and zero schema errors, versus old's eight calls and one error in this repeat.
- Full entities responses at events 12/item_12 and 19/item_20 are explicitly cut at 39,925 characters (full length 70,686), so the whole response is not valid JSON. Event 24/item_25 returns parseable entities_total=89. This agrees with the grader's q5 first-success=24, though count categories were already visible in the cut response.
- The agent repeats full, concise, and default retrievals. Lower validation error does not establish lower effort, latency, or token cost.

| Question | Server event | Native item / line | Store evidence | Final answer |
|---|---:|---|---|---|
| q1 | 8 | item_8 / 19 | {"subject": "patrol-start", "radius_m": 6.0, "visits_total": 4, "current": null} | 4 |
| q3 | 10 | item_10 / 23 | {"total_m": 316.684, "total_interval_m": [300.197, 333.314]} | 316.684 |
| q4 | 11 | item_11 / 25 | {"tree_counts": {"still": 0, "moving": 0, "last_seen": 36, "unknown": 0, "gone": 0}, "sum": 36} | 36 |
| q5 | 24 | item_25 / 52 | {"entities_total": 89, "sum_category_states": 89} | 89 |
| q8 | 15 | item_15 / 33 | {"progress_line": "  patrol-operator [agent/oracle; c-1m3j4a9dc0fwpgntv]: Resume the north loop after checkpoint amber."} | "Resume the north loop after checkpoint amber." |

Pending: none

Machine-readable hashes and every observed exchange are in audit-luna.json. Raw result.json transcript_review fields intentionally remain unchanged.
