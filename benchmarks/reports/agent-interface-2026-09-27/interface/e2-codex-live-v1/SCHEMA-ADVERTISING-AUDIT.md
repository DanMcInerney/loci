# Frozen E2 schema advertising audit

The repeated `loci.searched.kinds` failures expose a real help omission. The inspected `claims(limit=500)` and positional-photo failures are unsupported model guesses; their focused signatures and runtime validation agree.

This is the final read-only snapshot at 2026-09-27T22:38:47.917484+00:00, covering all 39 native session transcripts across the fixed 12 trials and 4 controls, after postgrade. Skipped sessions have no native transcript. It is not an arm comparison. No paid calls, source changes or raw artifact changes were made.

## What the agent was told

The frozen `claim` description promises that `view(kind='guide')` lists every attribute and its value shape ([mcp_server.py](https://github.com/DanMcInerney/loci/blob/dbeff355/e2e/bench/reports/agent-interface-2026-09-27/interface/e2-codex-live-v1/source/loci/mcp_server.py#L58)). The guide actually calls `vocabulary.describe()` ([place.py](https://github.com/DanMcInerney/loci/blob/dbeff355/e2e/bench/reports/agent-interface-2026-09-27/interface/e2-codex-live-v1/source/loci/place.py#L314)), which prints prose without generated shapes ([vocabulary.py](https://github.com/DanMcInerney/loci/blob/dbeff355/e2e/bench/reports/agent-interface-2026-09-27/interface/e2-codex-live-v1/source/loci/vocabulary.py#L411)). Its `loci.searched` row says "things of these kinds" but does not name the required `labels` key. The validator requires `labels`, with optional `p_miss` and `range_m` ([vocabulary.py](https://github.com/DanMcInerney/loci/blob/dbeff355/e2e/bench/reports/agent-interface-2026-09-27/interface/e2-codex-live-v1/source/loci/vocabulary.py#L347)).

Both the ordinary `claim` schema and combined `next_photo` schema leave batch items as generic objects. The combined feed describes atomic writes and retry behavior but adds no per-attribute shape ([mapping_server.py](https://github.com/DanMcInerney/loci/blob/dbeff355/e2e/bench/reports/agent-interface-2026-09-27/interface/e2-codex-live-v1/source/loci/eval/mapping_server.py#L16)). The first memory packet in B-cheap-repeat-1 likewise does not supply a searched-claim example. Generated Markdown reference code does include shapes, but that is not what the actual live guide returns.

In A-cheap-repeat-1 mapping-1, native line 9 returns the full 25,997-character guide; line 12 rejects `kinds`; line 14 accepts `labels`. B-cheap-repeat-1 mapping-1 repeats the pattern: guide line 7, rejection line 17, successful corrected batch line 19. The final error inventory contains 12 such rejected calls; every one follows a successful full-guide read. This supports an advertising omission, without proving that it caused each model guess.

## Claims calls: two different issues

| Behavior | Evidence | Interpretation |
| --- | --- | --- |
| `claims(limit=500)` rejected | A-decent-repeat-1 questions lines 11, 13, 15 | No prior help in that fresh session; focused help correctly excludes `limit`, then the agent makes a valid attribute query. |
| Positional photo passed to `claims` rejected | B-cheap-repeat-2 questions lines 11, 16 | No prior help in that fresh session; help correctly says zero positional arguments and keyword filters. |
| Entity-filtered sighting query returns `[]` | B-cheap-repeat-2 questions help line 16, empty results lines 18, 20, 30, 32 | A valid exact-subject query, not an argument failure. The help example makes this behavior hard to anticipate. |
| Parent-photo sighting queries return `[]` | C-cheap-repeat-1 questions help line 17, 20 empty results at lines 54 through 92, exact region succeeds at line 108 | Exact matching does not expand a parent photo into its sighting regions. The prolonged recovery occurred despite reading claims help. |

The claims help schema has `args.maxItems=0` and only `attribute`, `subject`, `at`, `since`, `until` and `include_retracted` keyword fields ([answers.py](https://github.com/DanMcInerney/loci/blob/dbeff355/e2e/bench/reports/agent-interface-2026-09-27/interface/e2-codex-live-v1/source/loci/answers.py#L250), [query_help.py](https://github.com/DanMcInerney/loci/blob/dbeff355/e2e/bench/reports/agent-interface-2026-09-27/interface/e2-codex-live-v1/source/loci/query_help.py#L142)). No contradictory promise about `limit` or positional subjects was found.

The help example `claims(subject='sofa', attribute='loci.sighting')` is conditionally valid if `sofa` names a region. An ordinary unique thing label instead resolves to an entity ([refs.py](https://github.com/DanMcInerney/loci/blob/dbeff355/e2e/bench/reports/agent-interface-2026-09-27/interface/e2-codex-live-v1/source/loci/refs.py#L36)). Claims filtering matches the canonical subject exactly ([queries.py](https://github.com/DanMcInerney/loci/blob/dbeff355/e2e/bench/reports/agent-interface-2026-09-27/interface/e2-codex-live-v1/source/loci/queries.py#L348), [beliefs.py](https://github.com/DanMcInerney/loci/blob/dbeff355/e2e/bench/reports/agent-interface-2026-09-27/interface/e2-codex-live-v1/source/loci/beliefs.py#L138)); sightings belong to regions ([vocabulary.py](https://github.com/DanMcInerney/loci/blob/dbeff355/e2e/bench/reports/agent-interface-2026-09-27/interface/e2-codex-live-v1/source/loci/vocabulary.py#L341)). The help does not explain this distinction.

## Focused attribute help

`help('same_as')`, `help('loci.sighting')` and `help('sighting')` are rejected. The advertised scope is query names or conceptual topics, so these are not broken promised routes. They do reveal that an agent cannot retrieve an attribute shape through focused help; the full-guide omission remains unresolved until runtime rejection.

## Suggested follow-up

1. Generate attribute shapes in the live guide, or expose attribute-level focused help with valid examples. Keep `labels` canonical.
2. Explain exact subject matching and show a region-subject example plus an attribute-only claims query.
3. Keep the existing accurate query signatures. Pagination or entity/photo expansion would be separate API decisions.

Final failure inventory: 12 searched-key rejections, 4 claims-argument errors and 12 help-discovery errors. These are call counts, not distinct agents or accuracy outcomes.

The [JSON audit](SCHEMA-ADVERTISING-AUDIT.json) contains source hashes, schema excerpts, all inspected error references and each failure's preceding help exposure. Frozen source determines the offered schema here; the native transcript does not capture an independent `tools/list` handshake.
