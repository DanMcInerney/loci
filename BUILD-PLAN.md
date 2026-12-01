# BUILD-PLAN: the plug-and-play rebuild of loci (18 October 2026)

This plan builds [PLUG-AND-PLAY.md](PLUG-AND-PLAY.md) as Dan approved it:
- the tools are `remember`, `recall`, `forget` and `attach`;
- dynamics are the agent's call, with `movable` as the default;
- the pixel geometry and the tracker are deleted;
- patterns by time of day are left out of this build.

Lanes run in separate worktrees, at the same time, without talking to each other. Each lane owns its files (§8), builds
against the contracts in §1-§2, and runs its own checks. Where this plan and older documents disagree, this plan wins.
Where this plan is silent, the three rules decide, in order: future-proof, simple, elegant (STORE.md, top).

**Rules for every lane:**
- Edit only the files your lane owns (§8). If you need a change in another lane's file, say so in your final report.
  Never make the change yourself.
- The contracts (§1, the constants of §2) are frozen once lane 0 has merged. If a contract is wrong, report it; do not
  work around it.
- §7's thresholds are set once, by lane B, on seed 1 of each world, against the rule text (§7.4, "Calibration"). After
  that they are frozen: nobody loosens one. A miss is a finding: report it with the numbers.
- The edge rules of §1.8 are tested by lane 0's `tests/test_edge_rules.py`. The lane that implements a rule makes its
  test pass; nobody edits that file after lane 0.
- No paid runs and no 400-keyframe runs. Do not push, and do not touch other repositories, except lane D's one new
  benchmark worktree.
- Modules stay under 500 lines, with one concept per module and one owner per concept. Errors are
  `LociError(code, message, where, allowed)`.
- End each lane with a report: the files changed, the checks run with their timings, and anything that blocks
  another lane.

---

## 0. Phases and branches

| Phase | What | Branch | Runs |
| --- | --- | --- | --- |
| 0 | Contracts: `claims.py`, `contract.py`, the `derive`/`questions` stubs, `e2e/loci_stdio.py`, `tests/test_architecture.py`, `tests/test_edge_rules.py` and the other contract tests; commit this file | `rebuild/integration` (directly) | alone, first (about 45 min) |
| 1 | Lanes A1, A2, B, C, C2 and D | `rebuild/a1-record`, `rebuild/a2-beliefs`, `rebuild/b-worlds`, `rebuild/c-field`, `rebuild/c2-vsi`, `rebuild/d-stbench`, each from `rebuild/integration` after phase 0 | all six at once |
| 2 | Integration: merge A2; then A1, C, C2 and D back to back; then B. Run units and e2e; repairs go back to the lane that owns the file | `rebuild/integration` | orchestrator |
| 3 | Lane E: move `src/loci/eval` to `benchmarks/loci_bench`; docs | `rebuild/e-move-docs` | alone |
| 4 | One independent review of the whole build (Opus), one repair pass (Sonnet), e2e green and timed, FINDINGS entry | `rebuild/integration` | sequential |
| 5 | Free measurements (field admission, worlds timings); paid runs only on Dan's go-ahead | — | after merge |

**Base.** `rebuild/integration` starts at the HEAD of `claude/claude-code-baseline-runs-8d2d1e` (ac1edbe, which already
holds PLUG-AND-PLAY.md). Lane 0 commits BUILD-PLAN.md.

**Tag for old stores.** Before A1 merges, tag that base `pre-plug-and-play`. Old stores (`place.json` schema 1) open only
with that tag (§1.1).

**Merge order in phase 2:** A2; then A1, C, C2 and D back to back; then B.
- A2 only adds files.
- A1 deletes the old core.
- C, C2 and D remove the last importers of the old core from `src/loci/eval` and `tests/eval`: C the field modules, C2
  the VSI modules, D `stbench_feed` and its tests (which import `loci.feed` and `loci.memory_guide`). `tests/eval` is red
  from the A1 merge until the D merge. Merge the four back to back, and declare the branch green only after D.
- At every merge, run `uv run pytest --collect-only -q tests e2e`: a collection error is a dangling import. This
  replaces searching with `rg`.
- B touches only e2e files.
- E runs after all six.

---

## 1. Contracts

### 1.1 The place folder

```
PLACE/
  place.json      {"format": "loci-place", "schema": 2}
  ledger.sqlite   the record; ledger.py unchanged (append-only triggers, schema 1 of the ledger)
  evidence/ab/cd/<sha256>.<ext>    attached files, by content (evidence.py unchanged)
```

**Opening rules** (`Memory.open(path, create=True)`; `~` is expanded):

| Case | Result |
| --- | --- |
| The path is missing | Create it (parents included), write `place.json` and an empty ledger |
| An empty folder | Create the place in it |
| `place.json` with schema 2 | Open it |
| `place.json` with schema 1 | `old_place`: "made by loci before 18 October 2026; open it with the `pre-plug-and-play` tag" |
| A non-empty folder without `place.json` | `not_a_place`. loci never litters a folder |
| `create=False` and the path is missing | `not_a_place` |

`Memory.create(path)` refuses an existing place with `already_a_place`.

### 1.2 The four MCP tools

**The server.**
- Its name is always `loci` (never the folder's name), and its version is `loci.__version__`.
- Every tool carries `_meta: {"anthropic/alwaysLoad": true}`.
- There are no resources.
- `attach` is listed only when `serve` got `--files`. A server never names a tool it would refuse.

**Every reply** is one text block: short text, at most `TEXT_MAX` = 4,000 characters.
- With `"detail": true` a second text block follows: compact JSON (`data`), at most `JSON_MAX` = 24,000 characters.
- The server takes `detail` out of the arguments before calling `Memory`.
- If the JSON would be larger, the server halves its longest list until it fits and names what it dropped in
  `trimmed` (histories keep their newest entries; ids, `handles`, `observation`, `recorded_at`, `form` and `now` are
  never cut). Only a reply no list can shorten becomes `{"cut": true, "chars": N, "hint": "narrow with limit, in= or
  id="}` (changed after review: the old cut dropped a remember's handles).
- An error is a tool result with `is_error: true`, whose text is `LociError.as_dict()` as JSON:
  `{"error", "message", "where", "allowed"}`.
- Any other exception becomes `tool_failed` (`where: "tool <name>"`), never a crash.

**Schemas.** JSON Schema as below, inlined: no `$ref` and no `$defs`, because hosts differ on them. `POSITION`, wherever
it appears, is this object (inline it each time):

```json
{"type": "object", "additionalProperties": false,
 "description": "exactly one form: {x, y, z?, frame?} | {lat, lon, alt?} | {ahead_m?, left_m?, up_m?} relative to self (needs self with a heading); sigma_m is your 1-sigma doubt in metres",
 "properties": {
   "x": {"type": "number"}, "y": {"type": "number"}, "z": {"type": "number"},
   "frame": {"type": "string", "description": "a frame name; default map"},
   "lat": {"type": "number", "minimum": -90, "maximum": 90}, "lon": {"type": "number", "minimum": -180, "maximum": 180},
   "alt": {"type": "number"},
   "ahead_m": {"type": "number"}, "left_m": {"type": "number", "description": "left positive"}, "up_m": {"type": "number"},
   "sigma_m": {"type": "number", "minimum": 0}}}
```

There is one relative form. An agent with a range and a bearing writes `ahead_m = r·cos b` and `left_m = r·sin b` itself;
both scripted agents (§5, §7.3) do.

#### `remember`

```json
{"type": "object", "additionalProperties": false,
 "properties": {
  "time": {"type": ["string", "number"], "description": "when you perceived this: ISO 8601 with a zone, or Unix seconds; default now"},
  "self": {"type": "object", "additionalProperties": false, "description": "your pose",
           "properties": {"x": {"type": "number"}, "y": {"type": "number"}, "z": {"type": "number"},
                          "frame": {"type": "string"},
                          "lat": {"type": "number", "minimum": -90, "maximum": 90},
                          "lon": {"type": "number", "minimum": -180, "maximum": 180}, "alt": {"type": "number"},
                          "heading_deg": {"type": "number", "description": "anticlockwise from the frame's +x (east for lat/lon)"},
                          "compass_deg": {"type": "number", "description": "clockwise from north; lat/lon poses only"},
                          "sigma_m": {"type": "number", "minimum": 0},
                          "heading_sigma_deg": {"type": "number", "minimum": 0}}},
  "region": {"type": "string", "description": "the space you are in: a handle or a name"},
  "seen": {"type": "array", "maxItems": 50, "items": {
     "type": "object", "additionalProperties": false, "required": ["id"],
     "properties": {
       "id": {"type": "string", "description": "\"new\", or a handle or name loci gave"},
       "kind": {"type": "string", "maxLength": 80}, "name": {"type": "string", "maxLength": 80},
       "dynamics": {"type": "string", "enum": ["fixed", "movable", "mobile", "transient"]},
       "description": {"type": "string", "maxLength": 500},
       "attributes": {"type": "object", "maxProperties": 16, "additionalProperties": {"type": ["string", "number", "boolean"]}},
       "at": POSITION,
       "size_m": {"type": "object", "additionalProperties": false, "minProperties": 1,
                  "properties": {"w": {"type": "number", "exclusiveMinimum": 0}, "d": {"type": "number", "exclusiveMinimum": 0},
                                 "h": {"type": "number", "exclusiveMinimum": 0}, "r": {"type": "number", "exclusiveMinimum": 0}}},
       "in": {"type": "string"}, "on": {"type": "string"},
       "connects": {"type": "array", "minItems": 1, "maxItems": 8, "items": {"type": "string"}},
       "state": {"type": "string", "maxLength": 80},
       "blocks": {"type": "array", "minItems": 1, "maxItems": 8, "items": {"type": "string"},
                  "description": "spaces or passages this thing blocks"},
       "confidence": {"type": "number", "minimum": 0, "maximum": 1}}}},
  "not_seen": {"type": "array", "maxItems": 50, "items": {
     "type": "object", "additionalProperties": false,
     "description": "exactly one of: {id} | {in, kinds?} | {near, radius_m, kinds?}",
     "properties": {"id": {"type": "string"}, "in": {"type": "string"}, "near": POSITION,
                    "radius_m": {"type": "number", "exclusiveMinimum": 0},
                    "kinds": {"type": "array", "minItems": 1, "maxItems": 20, "items": {"type": "string", "maxLength": 80}}}}},
  "same": {"type": "array", "maxItems": 20, "items": {"type": "array", "minItems": 2, "maxItems": 2, "items": {"type": "string"}}},
  "different": {"type": "array", "maxItems": 20, "items": {"type": "array", "minItems": 2, "maxItems": 2, "items": {"type": "string"}}},
  "note": {"type": "string", "maxLength": 2000},
  "evidence": {"type": "array", "maxItems": 8, "items": {"type": "string", "description": "a path in your files folder, or an evidence id e-..."}},
  "detail": {"type": "boolean"}}}
```

**Validation beyond the schema**, all in `observation.py`. Every check runs before anything is written:
- An observation holds at least one of: `self`, `region`, `seen`, `not_seen`, `same`, `different`, `note`. Otherwise
  `empty_observation`.
- **`self`:**
  - it is either `{x, y}` (with an optional `frame`; `wgs84` is refused there) or `{lat, lon}`;
  - `compass_deg` is allowed only with `lat`/`lon`;
  - `heading_deg` and `compass_deg` are exclusive.
- **`at` and `near`:**
  - exactly one position form;
  - the relative form needs at least one of `ahead_m` and `left_m` (else `missing_field`). Without a `self` heading it is
    kept in the observation's own view frame `view-<run>`, the viewer at its origin facing +x (changed 18 October after
    the paid runs: `needs_self` refused every position in a world with no pose);
  - frame names match `^[A-Za-z0-9_.-]{1,40}$`, and `wgs84` is reserved for `lat`/`lon`.
- **`seen[i]`:**
  - `id: "new"` needs `kind`;
  - an `id` that matches the handle pattern (§1.6) after casefolding, and names no thing, is `unknown_thing`;
  - a non-handle `id` that is an unknown name creates a thing with that name (its kind defaults at derive time,
    §2.1);
  - one thing may appear at most once in `seen` (`duplicate_in_seen`);
  - `size_m` is either `r`, or any of `w`, `d`, `h`, never both.
- **`not_seen[j]`:**
  - exactly one of `id`, `in`, `near`;
  - `near` needs `radius_m`;
  - `id` must resolve; otherwise `unknown_thing`.
- **`same` and `different`:** both handles must resolve (`unknown_thing`), and they must differ (`same_thing`).
- **`evidence`:**
  - an `e-` id must exist (`unknown_evidence`);
  - a path is attached in the same write under `attach`'s rules (`no_files_folder`, `outside_files`, `not_found`,
    `too_large`). A file whose content is already stored resolves to its existing evidence id, with no new row
    (edge rule E1, §1.8). Citing a path attached earlier is therefore free and never fails.
- **Names** are compared after strip, casefold and collapsing of whitespace. One unknown name used several times in one
  observation creates one thing.

**`data` of the reply:**

```json
{"observation": "r-…", "time": "2026-12-14T09:40:05Z", "recorded_at": "2026-10-18T14:05:03.123456Z",
 "handles": ["mug-1a2b", "door-3f2a", "aisle-77c1"],
 "created": [{"handle": "kitchen-4c1d", "name": "kitchen", "from": "region"}],
 "changes": [EVENT, …], "hints": [HINT, …], "conflicts": [CONFLICT, …]}
```

- `handles` follows the order of `seen`. `created` lists the spaces and things made from unknown names.
- `recorded_at` is the stamp of the last row the run wrote, at full precision (microseconds). Passed back as `known_at`,
  it shows exactly this run and what came before (edge rule E2). It is the one time exempt from the to-the-second
  rule.
- `changes`, `hints` and `conflicts` come from `questions.after_remember` (§1.4). They cover only the things this
  observation touched.

**Text of the reply** (A1 writes the first line, A2 writes the rest):

```
Remembered r-01jd… at 2026-12-14T09:40:05Z: seen[0] mug-1a2b (new), seen[1] door-3f2a, seen[2] aisle-77c1 (new); created kitchen-4c1d for "kitchen".
Changes: door-3f2a closed -> open (was closed since 09:12:00, checked 2 min ago). mug-77aa moved 1.8 m (last at the old place 08:55:00).
Hints: mug-1a2b possible same as mug-9f00 (0.3 m apart, within 0.6 m, never seen together).
```

#### `recall`

```json
{"type": "object", "additionalProperties": false,
 "properties": {
  "what": {"type": "string", "maxLength": 200, "description": "words of a kind, name, description or note"},
  "id": {"type": "string", "description": "a handle or name"},
  "in": {"type": "string", "description": "a space: handle or name"},
  "near": {"type": "object", "additionalProperties": false,
           "description": "{x, y, z?, frame?} | {lat, lon} | {id}: a point, or a thing's current place",
           "properties": {"x": {"type": "number"}, "y": {"type": "number"}, "z": {"type": "number"}, "frame": {"type": "string"},
                          "lat": {"type": "number"}, "lon": {"type": "number"}, "id": {"type": "string"}}},
  "radius_m": {"type": "number", "exclusiveMinimum": 0},
  "changes_since": {"type": ["string", "number"]},
  "stale": {"type": ["string", "number"], "description": "\"30m\", \"2h\", \"1d\" or seconds"},
  "coverage": {"type": "boolean"},
  "route": {"type": "object", "additionalProperties": false, "required": ["from", "to"],
            "properties": {"from": {"type": "string"}, "to": {"type": "string"}}},
  "self": {"type": "boolean"}, "brief": {"type": "boolean"},
  "as_of": {"type": ["string", "number"], "description": "the world time to answer at (any time, also after the last observation)"},
  "known_at": {"type": "string", "description": "a past record time, as remember's recorded_at"},
  "limit": {"type": "integer", "minimum": 1, "maximum": 50},
  "detail": {"type": "boolean"}}}
```

**Forms** (validation in `questions.py`, error `invalid_recall`). **Precedence** (edge rule E8): the form is the first
key present in this order: `id`, `brief`, `route`, `self`, `changes_since`, `stale`, `coverage`, `near`, `what`, `in`.
- The other present keys filter it, where the table allows.
- A key that cannot filter that form is refused with `invalid_recall`, naming the form and its filters.
- `as_of`, `known_at` and `limit` go with every form.
- With no form key, the answer is the brief.
- Whenever `near` is present, as the form or as a filter, items sort by distance, nearest first.

| Form (in precedence order) | Filtered by | Answer |
| --- | --- | --- |
| `id` | — | one thing in full (THING_DETAIL) |
| `brief` | — | the brief (§2.13) |
| `route` | — | a path with each node's last-known state (§2.10) |
| `self` | — | where you are and have been (§2.12) |
| `changes_since` | `in`, `near`+`radius_m`, `what` (on the event's thing) | EVENTs after that time, newest first |
| `stale` | `in`, `near`+`radius_m`, `what` | spaces not looked at, and non-fixed things not seen, for that long (never-looked spaces first, then oldest first) |
| `coverage` | `in` | each space: last looked, times looked; then never-looked spaces |
| `near` | `what`, `in`, `radius_m` (default 5) | things within the radius, nearest first (THING with `distance_m`) |
| `what` | `in` | matching things (THING), then up to 3 matching notes |
| `in` | — | the space's contents now (THING) |

Lists show at most `limit` items (default 10). The text then says `and N more (raise limit to 50, or narrow with in= /
near=)`, and `data.more = N`.

**Shapes of `data`.**
- Times are ISO strings in UTC to the second, with a `Z`. The exception is `recorded_at`, which keeps full precision.
- Ages are seconds. Positions are rounded to millimetres, degrees to 7 decimals and probabilities to 3.
- No number is ever `Infinity` or `NaN`: an infinite persistence (fixed things) is `null`.
- **"Now"** (edge rule E10) is `as_of` when it is given: any world time, also one after the last observation. Otherwise
  it is the later of the latest world time in the record and the wall clock. A deterministic answer (tests, replays)
  passes `as_of`.

```
POS    {"frame": "map", "x", "y", "z"?, "sigma_m", "within_m"}        (frame "wgs84": "lat", "lon", "alt"? replace x, y, z)
THING  {"id", "aliases": [], "kind", "name"?, "dynamics", "p_present" (null: never seen), "seen": n, "last_seen"?, "age_s"?,
        "position"?: POS + {"since", "estimates"}, "in"?, "on"?, "state"?: {"value", "since", "checked", "p_still"},
        "size_m"?, "velocity"?: {"vx", "vy", "speed_mps", "heading_deg", "sigma_now_m"}, "distance_m"? (near only)}
THING_DETAIL  THING + {"kinds": [all kind words used], "description"?, "attributes"?, "persistence_s" (null: never decays),
        "usual": [{"space", "share"}] (§2.4), "segments": [SEGMENT], "events": [EVENT], "hints": [HINT], "conflicts": [CONFLICT],
        "evidence": [{"id", "name"}] (latest 5), "claims": [{"id", "attribute", "value", "time"}] (latest 20)}
SEGMENT {"from", "to" (null: open), "position": POS, "estimates": n}
EVENT  {"time", "thing", "event": "appeared"|"moved"|"state_changed"|"gone"|"reappeared", "observation": "r-…",
        "distance_m"? and "from"? (moved), "from"?/"to"? (state_changed), "p_present"? (gone)}
HINT   {"hint": "possible_same", "a", "b", "distance_m"?, "within_m"?, "why"}
CONFLICT {"conflict": "position_outlier", "thing", "time", "why", "open": bool}
```

The recall `data` is `{"form": "...", "now", "as_of"?, "known_at"?, "items": [...], "more": n}`. The route form returns
`{"form": "route", "now", "path": [...], "blocked": [...], "open": bool}`, and the brief returns its sections (§2.13).

#### `forget`

```json
{"type": "object", "additionalProperties": false, "required": ["reason"],
 "properties": {
  "observation": {"type": "string", "description": "r-… from remember's reply: everything it said"},
  "id": {"type": "string", "description": "a handle or name: everything said about that thing"},
  "claim": {"type": "string", "description": "one claim c-… from recall's detail"},
  "reason": {"type": "string", "minLength": 1, "maxLength": 500},
  "detail": {"type": "boolean"}}}
```

A forget needs exactly one of `observation`, `id` and `claim`; otherwise `one_target`. Each forget is one run (its own
observation id), and every withdrawal is a `loci.retract` claim.

| Target | What it withdraws | Errors |
| --- | --- | --- |
| `observation` | every claim of that run that is in force. This includes retractions, so forgetting a forget restores what it withdrew | `unknown_observation`; `already_forgotten` when nothing of it is in force |
| `id` | every in-force claim whose subject is in the thing's group (aliases too), plus `same_as` and `different` claims that name it | `unknown_thing` |
| `claim` | that claim; forgetting a retraction restores its target | `unknown_claim`; `already_forgotten` |

`data`: `{"observation": "r-…", "forgot": n, "claims": ["c-…"]}`. The text is one line, for example
`Forgot 7 claims (observation r-…); forget observation=r-… to undo.`

#### `attach`

```json
{"type": "object", "additionalProperties": false, "required": ["paths"],
 "properties": {"paths": {"type": "array", "minItems": 1, "maxItems": 32, "items": {"type": "string"}},
                "detail": {"type": "boolean"}}}
```

- A relative path resolves against the `--files` folder. Each path is resolved (symlinks and `..` included) and must lie
  inside the resolved folder (`Path.is_relative_to`); otherwise `outside_files`.
- The target must be a file (`not_found`) of at most `ATTACH_MAX_BYTES` = 64 MiB (`too_large`).
- Files are stored by content (`evidence.store_file`), all paths in one run. The evidence row's `name` is the path
  relative to the folder, in posix form.
- **Deduplication by content (edge rule E1).** The ledger refuses a second row with the same sha256 (`evidence.sha256
  UNIQUE` and `ledger._NO_REPLACE`), so `Memory` checks before inserting:
  - a sha256 already in the ledger resolves to its existing evidence id, and no row is written;
  - two identical files in one call get one row;
  - identical frames from a robot standing still share one id.

  This is what the old `place.py` did by hand (its `add`). An attach whose files are all already stored still writes its
  run, and returns the existing ids.
- `data`: `{"observation": "r-…", "evidence": [{"path", "id", "bytes"}]}`.
- The reply never prints the folder's absolute path.

#### Error codes (`contract.ERRORS`, documented in docs/reference.md)

| Code | Meaning | `where` example | `allowed` example |
| --- | --- | --- | --- |
| `invalid_field` | wrong type, range, enum or length | `seen[2].at.sigma_m` | `["a number of at least 0"]` |
| `unknown_field` | a key not in the schema | `seen[0].colour` | the keys allowed there |
| `missing_field` | a required key is missing | `seen[1].kind` | `['{"id": "new", "kind": "mug"}']` |
| `empty_observation` | nothing to remember | `observation` | the seven fields |
| `invalid_time` | unparseable, or without a zone | `time` | `stamps.ALLOWED` |
| `unknown_thing` | a handle-shaped id, or a name, that names no thing | `not_seen[0].id` | up to 10 known handles sharing its kind slug, else the 10 latest |
| `same_thing` | a pair that names one thing twice | `same[0]` | `["two different handles"]` |
| `duplicate_in_seen` | one thing listed twice in `seen` | `seen[3].id` | `["one item per thing"]` |
| `no_files_folder` | a path, but serve has no `--files` | `paths[0]` | `["an evidence id e-...", "serve with --files DIR"]` |
| `outside_files` | the path resolves outside the files folder | `paths[0]` | `["a path relative to your files folder"]` |
| `not_found` | the file is missing | `paths[1]` | `["an existing file in your files folder"]` |
| `too_large` | over `ATTACH_MAX_BYTES` | `paths[0]` | `["a file of at most 64 MiB"]` |
| `unknown_evidence` | an `e-` id not in this memory | `evidence[0]` | the latest 5 evidence ids |
| `one_target` | forget without exactly one target | `forget` | `["observation", "id", "claim"]` |
| `unknown_observation` / `unknown_claim` | no such run or claim | `observation` | its form |
| `already_forgotten` | nothing left in force to withdraw | `claim` | `["forget the forget's observation to restore"]` |
| `invalid_recall` | a key that cannot filter the chosen form, a bad duration, or a bad limit | `recall.what` | the form's filters, from the forms table |
| `not_a_place`, `old_place`, `already_a_place` | §1.1 | the path | what to do |
| `unknown_tool`, `tool_failed`, `missing_extra` | server | `tool` | the tools offered; `pip install "loci[mcp]"` |

### 1.3 The core text (the server instructions)

`contract.core(files: bool) -> str`:
- It is at most `CORE_CAP` = 2,048 characters.
- It is harness-neutral. `tests/test_contract.py` refuses these words, case-insensitive: "this robot", "photo", "claude",
  "codex", "hook", "step(", "frame k".
- The attach paragraph is present only when `files` is true. Draft (lane 0 may trim, but must keep the substance):

```
loci is your long-term memory of things and places over time. It outlasts this conversation, which may be summarized or cut at any time.

remember: whenever you perceive something that matters to your task, call remember once for that moment: the things you see (id "new" with a kind, or the handle loci gave you), where each is (ahead and left of your pose, in a named frame, or lat/lon, with your doubt sigma_m), its size, state and dynamics, what it is in or on, what it connects or blocks, and what you looked for and did not see (not_seen). Add your pose (self) and the space you are in (region) when you know them, and a short note: what matters and what you will do next. Update a thing by its handle as you learn more; say same when two handles are one thing, different when they are not.

recall: before acting on anything out of view, after your context was summarized or lost, or when unsure, ask: brief=true for your bearings; what=, id=, in=, near=, changes_since=, stale=, coverage=true, route=, self=true; as_of= for the past. Each answer says where, how sure, how fresh and how likely it is still there, or says unknown.

forget: withdraw an observation, a thing or a claim you now believe was wrong, with a reason; forgetting a forget restores it.

attach: keep a sensor file from your files folder as evidence, then cite its path in remember.

You judge what a thing is and whether it is the same as one before; loci fuses your estimates, flags moves, state changes and contradictions, and hints at duplicates. Handles and names loci prints are accepted back.
```

**Tool descriptions** (each at most `MAX_DESCRIPTION` = 2,048 characters). Lane 0 writes them from these drafts:
- **remember:**
  - Store one moment of perception as one observation, all or nothing. Give at least one of seen, not_seen, same,
    different, self, region or note.
  - time: ISO 8601 with a zone or Unix seconds; default now.
  - self: `{x, y, z?, frame?, heading_deg?, sigma_m?}` or `{lat, lon, alt?, compass_deg?}`. heading_deg is
    anticlockwise from the frame's +x; compass_deg is clockwise from north.
  - seen: id "new" (with kind), or a handle or name.
  - at: `{ahead_m, left_m (left +), up_m?}` relative to self (needs a heading); or `{x, y, z?, frame}`; or
    `{lat, lon, alt?}`. sigma_m is your 1-sigma doubt.
  - dynamics:
    - fixed: walls, doors, roads, shelves, traffic lights; their state still changes;
    - movable (the default): furniture, mugs, pallets, parked cars;
    - mobile: people, animals, moving vehicles, robots;
    - transient: spills, weather, roadworks.
  - in, on, connects and blocks name things or spaces; an unknown name becomes a new thing with that name.
  - state: open, closed, blocked, and so on. confidence: 0-1.
  - not_seen:
    - `{id}`: looked where it should be;
    - `{in, kinds?}`: looked over a space; every remembered thing there that you did not list in seen, or only those
      kinds;
    - `{near, radius_m, kinds?}`: an area.
  - same / different: pairs of handles.
  - note: what matters and your next step. evidence: attached paths or e- ids.
  - The reply: the observation id, a handle per seen item in order, changes in loci's beliefs, and hints. detail=true
    adds JSON.
- **recall:**
  - Ask your memory. The forms:
    - id (one thing: where, how sure, present, state since, where it usually is, timeline, events, hints, evidence);
    - brief=true (where you are, what is around, recent changes, your last note, what to recheck);
    - route={from, to} (a path through known connections, each link's last-known state);
    - self=true (where you have been);
    - changes_since;
    - stale ("2h": spaces and things not checked for that long);
    - coverage=true (when each space was last looked at; never-looked spaces);
    - near ({x, y, frame} | {lat, lon} | {id}) with radius_m, default 5;
    - what (words of kind, name, description or note);
    - in (a space's contents).
  - The first of these present is the form; in, near and what may narrow it. near always sorts nearest first.
  - as_of= any world time; known_at= a past record time (a recorded_at). limit is 10 by default, 50 at most. With no
    form you get the brief.
  - Positions carry sigma_m and a 95% radius. p_present is the chance a thing is still where believed. detail=true adds
    JSON.
- **forget:** as in the `forget` table, in two sentences.
- **attach:** "Keep sensor files as evidence: paths inside your files folder (relative to it, or absolute). Each file is
  copied by content; the reply gives its evidence id. Cite the path or id in remember's evidence. Paths outside the
  folder are refused."

**`contract.INSTALL`** (the single source; README and the host test read it):

```python
INSTALL = {
  "claude": 'claude mcp add loci -- uvx --from "loci[mcp] @ git+https://github.com/DanMcInerney/loci" loci serve ~/.loci/home',
  "codex":  'codex mcp add loci -- uvx --from "loci[mcp] @ git+https://github.com/DanMcInerney/loci" loci serve ~/.loci/home',
}
```

These lines use a git URL rather than the bare `"loci[mcp]"` of PLUG-AND-PLAY §4. The PyPI name is open (§9).

### 1.4 The Python API

```python
import loci
mem = loci.open("~/.loci/home", create=True, files=None, producer="agent", model=None)   # -> loci.Memory
mem.remember({"seen": [...], ...})  -> loci.Reply
mem.recall({"what": "mug"})         -> loci.Reply      # also mem.recall(what="mug")
mem.forget({"observation": "r-…", "reason": "..."}) -> loci.Reply
mem.attach({"paths": ["k12.jpg"]})  -> loci.Reply
mem.beliefs(as_of=None, known_at=None) -> derive.Beliefs    # for tests
mem.close()                          # also a context manager
loci.Memory.create(path) -> Memory   # refuses an existing place
```

- `Reply` is a frozen dataclass `(text: str, data: dict)`.
- Each method takes the MCP arguments as a dict, without `detail`. The interface mirrors MCP byte for byte.
- **Runs.** Every `remember`, `forget` and `attach` call is one ledger run:
  `{"id": "r-…", "producer", "model", "session": <one per Memory>, "params": {"tool": "remember"}}`.
  The run id is the observation id.
- **The claim list in memory (edge rule E9).** `Memory` reads the in-force claims once, at open, and keeps them as a
  list. After each committed `remember` or `attach` it appends that run's claims (they are new, and none is a
  retraction), so nothing is re-read. It re-reads with `claims.read` only:
  - after a `forget`, since a retraction changes what is in force;
  - for a `known_at` question, as a one-off read that is not kept.

  The evidence names (`{e-id: name}`) are kept the same way.
- **Cache.** `Memory` keeps the last 4 derived `Beliefs`, keyed by `(revision, as_of, known_at)`, where the revision
  changes at each commit and forget (the code's simpler key, adopted after review); the key holds `None` for a
  question without `as_of`.
  - Such a question takes the cached beliefs and calls `beliefs.at(default_now)`. This is a cheap re-evaluation of what
    depends on the time (presence decay, ages, a mobile thing's doubt, staleness), without deriving again.
  - So a wall-clock now never defeats the cache, and an idle robot's memory still decays.
- **Steps of a `remember` call:**
  1. derive the current beliefs (cached);
  2. validate and compile, using `beliefs.resolve` (`observation.compile`);
  3. write one transaction: the run, the evidence rows (deduplicated, E1), the claims;
  4. append the claims to the list, and derive again;
  5. call `questions.after_remember(after, run, touched)`.
- **Speed.** At the worlds' scale (about 150 remembers and 10,000 claims a run, §7.2), a derive must take at most
  100 ms (A2 measures it, §7.5). Deriving from scratch at that cost fits the budgets. Per-thing incremental derivation is
  the next step, if a measurement needs it (§9).

**What A1 may rely on from A2.** These signatures are fixed; lane 0 writes working stubs of them, and A2 replaces the
bodies:

```python
# derive.py
@dataclass
class Beliefs:
    now: float                           # the time the beliefs are for (Unix seconds): as_of, or the default now (§1.2)
    handles: frozenset[str]              # every thing handle with an in-force claim, aliases included
    def resolve(self, ref: str) -> str | None   # casefolded; handle or alias -> canonical handle; else a name (normalised) -> canonical
    def group(self, handle: str) -> frozenset[str]   # the canonical handle and all its aliases
    def at(self, now: float) -> "Beliefs"            # the same beliefs evaluated at a later now (>= self.now): decay, ages,
                                                     # mobile doubt, staleness; O(things), no re-derive. The stub replaces now only
def derive(claims: list[claims.Claim], now: float, *, cut: bool = False,
           evidence_names: dict[str, str] | None = None) -> Beliefs
    # claims are already cut at known_at. cut=True (an as_of question): only claims with t <= now count.
    # cut=False (the default now): every claim counts, now included. evidence_names name files for THING_DETAIL.evidence.

# questions.py
def answer(b: Beliefs, question: dict) -> tuple[str, dict]                         # raises LociError(invalid_recall, ...)
def after_remember(b: Beliefs, observation: str, touched: list[str]) -> tuple[str, dict]   # text lines, {"changes","hints","conflicts"}
```

- `question` never holds `as_of` or `known_at` as strings. `Memory` parses them (`stamps.parse`), applies `known_at` when
  it reads the claims, and sets `now` and `cut` for `derive`. It passes the parsed values in `question` for display only.
- `Memory` computes the default now as `max(latest claim t, wall clock)`. A claim timed in the future (a world ahead of
  the wall clock) therefore still counts, and ages are never negative.

### 1.5 The CLI

```
loci serve PLACE [--files DIR] [--model M] [--producer P]   MCP over stdio; creates PLACE when missing (§1.1)
loci create PLACE
loci remember PLACE [FILE|-] [--model M] [--producer P] [--json]   the observation as JSON (default: stdin)
loci recall PLACE [JSON|-] [--json]                         a recall object, inline or on stdin; none: the brief
loci forget PLACE (--observation R | --id H | --claim C) --reason TEXT [--json]
loci attach PLACE PATH... --files DIR [--json]
loci describe [--core [--files] | --markdown]               the tools and the core | the core a server serves (with or
                                                            without --files; edge rule E7) | docs/reference.md
```

There is no `export`: a test that needs the record reads `ledger.sqlite` read-only (`sqlite3` with
`file:...?mode=ro`).

- The CLI prints the reply's text; `--json` prints `data` instead.
- Errors print as JSON on stderr, with exit code 2.
- `--producer` defaults to `agent`.
- There are no environment variables: `LOCI_PLACE` and `LOCI_MODEL` served the hooks, which are gone.
- **Removed** (no mirrors are kept): `add`, `claim`, `observe`, `retract`, `view`, `query`, `changes`, `process`,
  `produce`, `feed`, `pipe`, `world`, and the options `--tools`, `--instructions` and `--terse`.

### 1.6 The claim vocabulary (`claims.py`, record layer, standard library only)

- **Subjects:**
  - `self`, the agent's body;
  - `place`;
  - thing handles, matching `HANDLE = ^[a-z0-9]+(?:-[a-z0-9]+)*-(?=[0-9a-f]*[a-f])[0-9a-f]{4,6}$`: the hex part holds at
    least one letter;
  - claim ids `c-…` (for retractions).
- **Handles** (edge rule E5):
  - a handle is `slug(kind)-<4 hex>`;
  - the slug is the kind in lower case, with each run of characters outside `[a-z0-9]` turned into `-`, trimmed, cut to
    24 characters, and `thing` when it comes out empty;
  - the hex is random (`secrets`) and is drawn again until it holds a letter (`a`-`f`). So a label such as `bay-0012`
    or `aisle-2024` is never handle-shaped, and is read as a name;
  - when a handle collides, draw again, and after 100 tries use 6 hex digits;
  - every id and reference is casefolded before it is matched against `HANDLE` and the handles.
- **Claim fields** (ledger columns):
  - `kind` is `declaration` for `loci.name` and `loci.retract`, and `observation` otherwise;
  - `valid_from` is the observation's time;
  - `valid_to` is null;
  - `evidence` is the observation's evidence ids, on every claim of that run.
- **Values hold what the agent said.** Nothing derived is written:
  - relative positions stay relative;
  - a missing sigma stays missing;
  - lat/lon stay lat/lon.

| Attribute | Subject | Value | Uncertainty | Written from |
| --- | --- | --- | --- | --- |
| `loci.pose` | `self` | `{"frame", "x", "y", "z"?, "heading_deg"?}` or `{"frame": "wgs84", "lat", "lon", "alt"?, "heading_deg"? \| "compass_deg"?}` | `{"sigma_m"?, "heading_sigma_deg"?}` or null | `self` |
| `loci.in` | thing or `self` | `{"in": handle}` | null | `seen[i].in`; `region` (on `self`) |
| `loci.on` | thing | `{"on": handle}` | null | `seen[i].on` |
| `loci.kind` | thing | `"red mug"` | `{"p": c}` when confidence given | `seen[i].kind` only (at most one per thing per run). A thing made from a name gets no kind claim; its kind defaults at derive time (§2.1) |
| `loci.name` | thing | `"aisle 4"` | null | `seen[i].name`; a thing made from a name (the name as written) |
| `loci.description` | thing | text | null | `seen[i].description` |
| `loci.attributes` | thing | `{key: str\|number\|bool}` | null | `seen[i].attributes` |
| `loci.dynamics` | thing | one of `DYNAMICS` | null | `seen[i].dynamics` |
| `loci.seen` | thing | `{}` | `{"p": c}` when confidence given | every `seen[i]` |
| `loci.position` | thing | POSITION as given, minus `sigma_m` | `{"sigma_m"}` when given | `seen[i].at` |
| `loci.size` | thing | `{"w"?, "d"?, "h"?}` or `{"r"}` | null | `seen[i].size_m` |
| `loci.state` | thing | text | null | `seen[i].state` |
| `loci.connects` | thing | `{"to": [handle, …]}` | null | `seen[i].connects` |
| `loci.blocks` | thing | `{"to": [handle, …]}` | null | `seen[i].blocks` |
| `loci.absent` | thing | `{}` | null | `not_seen[j] = {id}` |
| `loci.looked` | space handle | `{"kinds"?: [...]}` | null | `not_seen[j] = {in, kinds?}` |
| `loci.looked` | `place` | `{"near": POSITION minus sigma, "radius_m", "kinds"?}` | `{"sigma_m"}` when given | `not_seen[j] = {near, radius_m, kinds?}` |
| `loci.same_as` | handle b | `{"other": handle a}` | null | `same[k] = [a, b]` |
| `loci.different` | handle b | `{"other": handle a}` | null | `different[k] = [a, b]` |
| `loci.note` | `self` | text | null | `note` |
| `loci.retract` | claim id | `{"reason"}` | null | `forget` (ledger column `retracts` set) |

**`claims.py` exports:**
- `ATTRIBUTES` (the table as data), `DYNAMICS`, `HANDLE`, `SELF`, `PLACE`, `RETRACT`, `is_handle(s)` (casefolds
  first), `slug(kind)`, `new_handle(kind, taken: set[str]) -> str`.
- The only relations are `in`, `on`, `connects` and `blocks`.
- `Claim`:
  ```python
  @dataclass(frozen=True)
  class Claim:
      id: str; subject: str; attribute: str; value: Any; uncertainty: dict | None
      t: float          # world time: valid_from in Unix seconds
      recorded_at: str  # record time (stamps format)
      run: str          # the observation
      evidence: tuple[str, ...]
  ```
- `read(ledger, known_at: str | None = None) -> list[Claim]`:
  - the claims in force, retractions excluded, ordered by `(t, recorded_at, id)`;
  - the in-force rule is `beliefs.Known`'s: a claim is withdrawn by an in-force retraction, so retracting a retraction
    restores it;
  - this is one backward pass.
- `in_force(ledger, known_at=None) -> dict[str, bool]`: every claim id, retractions included. `forget` uses it.
- `known_at` compares with `recorded_at` as text, at full precision: a claim counts when `recorded_at <= known_at`.

### 1.7 How an observation compiles (`observation.compile`)

```python
def compile(observation: dict, *, resolve: Callable[[str], str | None], handles: frozenset[str],
            evidence_exists: Callable[[str], bool], files: Path | None) -> Compiled
# Compiled: rows (claim drafts without run id/recorded_at), handles (per seen item), created, attach (paths to store), time (stamps text)
```

The compile, step by step:
1. **Validate** (§1.2), and parse `time` (`stamps.parse`; default `stamps.now()`).
2. **Resolve every reference** in this order: `region`; `seen[i].id`; `seen[i].in`, `.on`, `.connects[]` and
   `.blocks[]`; `not_seen[j].in`; `not_seen[j].id`; `same` and `different`.
   - A known reference resolves to its canonical handle.
   - An unknown handle-shaped reference (after casefolding) is `unknown_thing`.
   - An unknown name in `seen[i].id`, `region`, `in`, `on`, `connects`, `blocks` or `not_seen.in` creates one new thing
     per normalised name. Its handle is `slug(name)-<hex>`, and its only creating claim is `loci.name` = the name. When
     that thing is a `seen[i]` that gives a `kind`, it also gets that one `loci.kind`.
   - An unknown name in `not_seen.id`, `same` or `different` is `unknown_thing`.
3. **Write the rows:**
   - for `self`: `loci.pose`; for `region`: `loci.in` on `self`; for `note`: `loci.note`;
   - for each `seen[i]`: `loci.seen`, then each given field's claim (table above);
   - for each `not_seen[j]`: `loci.absent` or `loci.looked`;
   - for each pair in `same` and `different`: `loci.same_as` and `loci.different`.
4. **Collect evidence:** e- ids, plus the paths to attach in the same transaction.

No math happens here. A relative position is stored as said, and `placement.py` resolves it against the same run's
`loci.pose` claim (§2.2).

### 1.8 Edge rules (one line each; lane 0 tests each in `tests/test_edge_rules.py`)

These rules are where the review found the plan ambiguous. Lane 0 writes one test per rule.
- A test that needs a module still missing or still a stub (`STUB = True` at the top of lane 0's `derive.py` and
  `questions.py`; A2 removes it) skips, using `pytest.importorskip("loci.memory")` or a check of `derive.STUB`.
- From the phase-2 merge on, nothing skips, and every test must pass.
- The owner of the rule makes its test pass.

| # | Rule | Owner | Test |
| --- | --- | --- | --- |
| E1 | A file whose sha256 is already stored resolves to its existing evidence id with no new row. Identical files in one call make one row. `remember` citing a path already attached never fails | A1 | attach the same file twice; attach two identical files in one call; remember citing an attached path. All succeed; one evidence row; one id |
| E2 | `recorded_at` in a reply is the run's last row stamp at full precision. `known_at = recorded_at` shows exactly that run and everything before it | A1 | two remembers; recall with `known_at` = the first reply's `recorded_at` sees the first and not the second |
| E3 | A relative position resolves against the same run's `loci.pose`; withdrawing that pose (`forget` of its claim) leaves the position unresolved (not placed), never wrong | A2 | forget a pose claim; `recall(id)` has no position from that run |
| E4 | `derive` ignores references to things that no longer exist: `in`, `on`, `connects` and `blocks` naming a forgotten thing count as absent | A2 | forget a space; its former contents have no container, and routes do not pass through it |
| E5 | Handles hold a hex letter, so `bay-0012` is a name, not an unknown handle. Ids are casefolded before matching | lane 0 (`claims`), A1 | `is_handle("bay-0012")` is false; remember `{"id": "Bay-0012", "kind": "bay"}` creates a thing named Bay-0012; `MUG-1A2B` resolves to `mug-1a2b` |
| E6 | A name-made thing has no kind claim; its kind is its latest kind claim, else its name | A1, A2 | `in: "kitchen"` writes only `loci.name`; `recall(id="kitchen")` shows kind "kitchen" |
| E7 | `loci serve` without `--files` serves `contract.core(False)`, and with it `contract.core(True)`. `loci describe --core [--files]` prints the same text | A1 | both servers' instructions equal the two describe outputs |
| E8 | The recall form is the first present key of `id, brief, route, self, changes_since, stale, coverage, near, what, in`. Others filter, or are refused. `near` always sorts by distance | A2 | `{what, in}` is form what filtered by in; `{what, near}` is form near, sorted by distance; `{coverage, what}` is refused |
| E9 | `Memory`'s claim list is a cache that follows the record. It is read at open; a committed remember or attach updates it; a forget re-reads it. Every call first compares `Ledger.tip` (the highest row number of runs, evidence and claims) with the tip the list was read at, and re-reads when another process wrote. A write takes SQLite's write lock first, follows the record under it, derives its reply before commit and rolls back if that fails. The list equals a fresh `claims.read` | A1 | after 20 remembers, the list equals `claims.read(ledger)`; after a forget, too |
| E10 | Any `as_of` is allowed, also beyond the last observation. The default now is the latest world time plus the real time since the observation holding it was written (changed 19 October: `max(latest t, wall clock)` made a world stamped in the past read as long gone). A benchmark that simulates or replays a world anchors its clock to the wall clock at run start (STORE §12), as a real robot's clock is; a `remember` reply's hints are judged at the observation's time | A1, A2 | `recall(id, as_of=last+3600)` decays p; without `as_of`, `data.now` ≥ the wall clock at the call |
| E11 | THING_DETAIL's `evidence` names each file by the path it was attached under | A1, A2 | attach `k1.jpg`, cite it; `recall(id).evidence[0].name == "k1.jpg"` |
| E12 | No reply holds `Infinity` or `NaN`; a fixed thing's `persistence_s` is `null` | A2 | `recall(id=<fixed>, detail)` parses with `json.loads(..., parse_constant=raise)` |

---

## 2. Belief rules (A2: `identities`, `placement`, `persistence`, `history`, `space`, `derive`, `replies`, `questions`)

Every rule reads only in-force claims: with an `as_of`, those with `t <= now`. `Memory` has already applied `known_at`
when it read them. Every rule evaluates at `Beliefs.now`. Claims are processed in `(t, recorded_at, id)` order. All math
uses the standard library (`math`).

### 2.0 Constants (the whole list; each is named in its module and explained in one line there)

| Constant | Value | Module | Why |
| --- | --- | --- | --- |
| `R95` | 2.4477 | placement | √(−2 ln 0.05): the 95% radius of a 2-D Gaussian, in σ. Gives `within_m` and the duplicate gate |
| `MOVE_K` | 3.0 | placement | a 2-D disagreement past 3 combined σ happens by chance about 1% of the time (e^−4.5): beyond it, a movable thing moved |
| `DEFAULT_SIGMA_M` | 1.0 | placement | doubt of a position given without `sigma_m` |
| `DEFAULT_SIGMA_SHARE` | 0.1 | placement | plus this share of the distance from `self`, for relative positions without `sigma_m` |
| `EARTH_RADIUS_M` | 6,371,008.8 | placement | mean Earth radius for the local tangent plane (error under 0.1% within 10 km) |
| `MOBILE_DRIFT_MPS` | 1.0 | placement | the least rate at which a mobile thing's place doubt grows when unseen (walking pace) |
| `VELOCITY_POINTS` | 5 | placement | a mobile thing's velocity comes from at most its last 5 estimates in one track |
| `TAU_S` | fixed ∞, movable 86,400, mobile 600, transient 3,600 | persistence | the prior persistence time per dynamics class: never, a day, ten minutes, an hour |
| `TAU_STATE_S` | 3,600 | persistence | the prior persistence time of any thing's state |
| `P_SEEN` | 0.95 | persistence | presence right after a sighting at confidence 1 (5%: the agent's own misidentifications) |
| `P_MISS` | 0.2 | persistence | the chance an agent looking where a thing is fails to see it (occlusion, angle, light) |
| `P_GONE` | 0.2 | persistence | the first absence after the last sighting that leaves presence below this makes a `gone` event; a later sighting makes `reappeared`. Below it, a thing gets no duplicate hints |
| `P_SURE` | 0.8 | persistence | presence between `P_GONE` and this is unsure: such things go on the recheck list |
| `BLOCKED_WORDS` | closed, blocked, locked, impassable, jammed | space | a node whose state holds one of these words blocks a route |
| `P_BLOCKS` | 0.5 | space | a thing blocks a node only while its presence is at least this: as likely there as not |
| `IN_DEPTH_MAX` | 16 | space | the deepest containment chain followed (cycles are cut) |
| `NEAR_RADIUS_M` | 5.0 | questions | `near`'s default radius, and the brief's "around you" |
| `LIMIT`, `LIMIT_MAX` | 10, 50 | contract | list sizes |
| `TEXT_MAX`, `JSON_MAX` | 4,000, 24,000 | contract | reply bounds (characters) |
| `RECHECK_MAX`, `BRIEF_AROUND`, `BRIEF_CHANGES` | 10, 8, 5 | replies | brief section sizes |
| `TRACK_POINTS` | 50 | replies | at most this many self-track points in `self`'s detail (even subsample plus the latest) |
| `ATTACH_MAX_BYTES` | 64 MiB | contract | the largest attachable file |

Nothing else is tuned. A new constant needs a STORE §12 entry and a win in the worlds (§7).

### 2.1 Identity (`identities.py`)

- **Things.** A thing exists when any in-force claim has its handle as subject. Its kind (edge rule E6) is its latest
  `loci.kind`; with none, it is its name, and with no name `"thing"`. `kinds` lists every kind string ever claimed.
- **Merges.** Unordered pairs `{a, b}` come from `loci.same_as` and `loci.different`. For each pair, the latest claim
  wins by `(recorded_at, id)`. The same-pairs join with union-find.
  - The **canonical** handle of a group is the member whose first claim is the earliest by `(recorded_at, id)`.
  - Every member resolves to the canonical handle, and the others are its `aliases`.
  - All claims of the members are read as the group's claims.
- **Names.** A thing's name is the latest `loci.name` in its group.
  - `resolve(ref)`: an exact handle (member or canonical) gives the canonical handle. Otherwise the normalised ref is
    matched against current names; when several things hold one name, the most recently named wins. Otherwise `None`.
- **Duplicate hints.** Two canonical things A and B get a `possible_same` hint when all of these hold:
  1. Their kind nouns match. The noun is the last word of the latest kind in lower case, with a plural `s` dropped when
     the word is longer than 3 letters and does not end in `ss`.
  2. No in-force `different` claim links them.
  3. No single run has a `loci.seen` of both. Two things seen together are two things.
  4. They are close:
     - with current positions in the same frame, the horizontal distance d ≤ `R95`·√(σA² + σB²), where σ is the
       current segment's fused σ;
     - or both have no position, and the same current `in` container.
  5. Neither is mobile.
  6. Both have `p_present` ≥ `P_GONE`. A thing believed gone is not offered as a duplicate.
  - A hint's `why` names the noun, d and the gate, and says "never seen together".
  - Hints are computed among things that share a noun only.

### 2.2 Placement (`placement.py`)

**Turning estimates into absolute positions,** at derive time:
- The pose for a relative estimate is the `loci.pose` claim of the same run (validation guarantees one exists).
- **The heading** h, in degrees anticlockwise from the frame's +x, is `heading_deg`; or 90 − `compass_deg` for a
  lat/lon pose.
- **The offset:** a missing `ahead_m` or `left_m` is 0. Then `x = sx + ahead·cos h − left·sin h` and
  `y = sy + ahead·sin h + left·cos h`.
- **A missing pose.** If the run's pose claim was withdrawn by `forget`, the relative estimate is dropped: it is not
  placed, and never placed wrong (edge rule E3).
- **Height:** `z = sz + up_m` when `up_m` is given, where `sz` is 0 when the pose has no z. With no `up_m`, z is
  unknown.
- **The frame** is the pose's frame. For a lat/lon pose the pose goes to local ENU first (x east, y north), and the
  result is in frame `wgs84`, held in local metres.
- **The doubt:** σ² = σ_said² + σ_self² + (dist·sin(heading_sigma))².
  - σ_said is `sigma_m`, or `DEFAULT_SIGMA_M + DEFAULT_SIGMA_SHARE·dist` when missing, where dist is the horizontal
    offset length.
  - σ_self defaults to 0, and `heading_sigma_deg` to 0. A pose is the agent's own claim (PLUG-AND-PLAY §8).
- **An absolute estimate** uses `sigma_m`, or `DEFAULT_SIGMA_M`. A missing frame is `map`.
- **Lat/lon** go to local ENU about an origin: the first lat/lon value by `(recorded_at, id)` among the in-force
  claims, poses included.
  - east = R·cos(lat0)·Δlon, north = R·Δlat (radians), up = alt − alt0 (alt0 is 0 when missing).
  - Replies convert back to lat/lon for frame `wgs84`.
- **Frames** are only names. Estimates in different frames are never fused or compared. A thing's current frame is the
  frame of its latest estimate, and each frame keeps its own segments.

**Fusion and move detection,** per thing and frame, in time order. A segment holds a mean μ (x, y and, where known, z),
a variance v, a count n, and first and last times. For a new estimate e at (p, σe):
- the horizontal distance is d = |p − μ| (x and y);
- the combined doubt is c = √(v + σe²).

Then, by dynamics:
- **fixed** and **transient:** always fuse. If d > `MOVE_K`·c, the estimate also gets a `position_outlier` conflict.
- **movable:**
  - If d > `MOVE_K`·c, close the segment and open a new one at e (a `moved` event).
  - Otherwise fuse.
  - **One look back:** if the new segment holds exactly one estimate, and the next estimate is within `MOVE_K`·c of the
    previous segment's μ, the lone estimate becomes a `position_outlier`. The previous segment resumes and the move is
    withdrawn. A real move and return seen only once in between is lost; that is accepted.
- **mobile:** never fused across time.
  - Each estimate is a track point. A track breaks where the gap exceeds `TAU_S["mobile"]`.
  - The position at T is the latest point: σ(T) = √(σk² + (g·(T − tk))²), with g = max(speed, `MOBILE_DRIFT_MPS`).
  - The velocity is (p_last − p_first)/(t_last − t_first) over the last ≤ `VELOCITY_POINTS` points of the current track,
    when the track holds at least 2 points. Speed and heading (degrees anticlockwise from +x) come from it.
  - Nothing is predicted: the position stays where the thing was last seen.
- **The fuse step** (inverse variance): v' = 1/(1/v + 1/σe²) and μ' = v'·(μ/v + p/σe²). z fuses the same way, over only
  the estimates that have a z.
- **Reported values:** `sigma_m` = √v, and `within_m` = `R95`·√v. `since` is the segment's first time, and `estimates`
  is n.

**Extent.** A space with a position has an extent from its latest `loci.size`: `r` is a circle; `w` and `d` make a box
of w along x by d along y, axis-aligned and centred. `inside(point, space)` tests horizontally.

### 2.3 Presence (`persistence.py`)

Presence `p` is the chance a thing is still where believed. It is computed over the thing's event sequence: sightings
(`loci.seen`) and absences.

**What counts as an absence of thing X at time t:**
1. a `loci.absent` on X;
2. a `loci.looked` on space S at t, when X is believed in S just before t (§2.9, through its container chain or its
   extent), X is not in that run's sightings, and X's kind noun is in `kinds` (when kinds are given);
3. a `loci.looked` on `place` with `near` and `radius_m`, when X's current position (same frame, after resolving a
   relative `near`) lies within the radius, under the same sightings and kinds conditions.

**The rules:**
- **Sighting** at confidence c (default 1): p = `P_SEEN`·c. Presence is a property of the present, so sightings reset p
  rather than accumulate.
- **Decay** between events: p(t) = p(t0)·exp(−(t − t0)/τ).
- **Absence:** odds(p) ← odds(p)·`P_MISS`.
- **gone:** the first absence after the last sighting after which p < `P_GONE`. It fires even when decay alone had
  already taken p below `P_GONE` (a spill unseen for hours is gone at the first look that misses it), and only once per
  sighting. Decay alone never makes `gone`: not seen is not gone (VISION §6).
- **reappeared:** a sighting after a `gone` event with no sighting in between.
- **Absences needed.** Decay only lowers p, so after k absences following a fresh sighting p ≤ odds⁻¹(odds(`P_SEEN`)·
  `P_MISS`^k). The smallest k with that below `P_GONE` is k_gone = ⌈ln(odds(`P_GONE`)/odds(`P_SEEN`))/ln(`P_MISS`)⌉ = 3.
  Test C (§7.4) uses this.
- A thing with no sightings (a space made from a name) has `p_present = null`.

**τ, learned from the thing's own history** (movable and transient things; fixed is ∞, and mobile keeps
`TAU_S["mobile"]`):

    τ = (TAU_S[class] + Σ stays) / (1 + ends)

- A **stay** runs from a segment's first estimate to its end (the next segment's start, or a `gone`), or to the last
  sighting while the segment is open.
- **ends** counts closed segments plus `gone` events.
- This is the exponential estimate with one pseudo-observation of the prior. It needs no threshold: a thing that never
  moves has a τ that grows with the time it has stayed, and one that moves often has a τ that shrinks.
- **One pass** (as built; recorded after review): the `gone` events that cut stays and count as ends come from a replay
  at the τ of a history with no `gone`; presence is then replayed at the resulting τ. A reported `gone` can therefore
  sit one absence away from the one τ used. In the worlds that moves τ by up to 28% and p by at most 0.011. Simple wins
  over a fixed-point loop until a mission shows the difference matters.
- Recall reports τ as `persistence_s`. For fixed things it is `null`: never `Infinity` (edge rule E12).

**State** (any dynamics):
- The value at T is the latest `loci.state` at or before T, normalised (strip, casefold).
- `since` is the time of the first claim in the latest run of equal values. `checked` is the latest state claim's time.
- p_still = exp(−(T − checked)/τ_state), with τ_state = (`TAU_STATE_S` + Σ run durations)/(1 + changes).
- A change of value is a `state_changed` event at the new claim's time.

**Conflicts.** There is one kind, `position_outlier` (§2.2). It stays `open` until a later estimate of the thing agrees
with its segment, within `MOVE_K`·c. A state that changes quickly is a run of `state_changed` events, not a conflict.

**The recheck list:**
1. open conflicts, newest first;
2. then non-fixed things with `P_GONE` ≤ p < `P_SURE` and at least 2 sightings, by sightings (descending), then by
   oldest last seen.

The list holds at most `RECHECK_MAX` items.

### 2.4 History (`history.py`)

- **Segments:** a thing's placement segments per frame, as `[{from, to, position, estimates}]`.
- **Events:**
  - `appeared` at the first sighting;
  - `moved`, for movable things only, with the distance between the segments' means and `from` (the previous segment's
    last time);
  - `state_changed`;
  - `gone`;
  - `reappeared`.
  - Each event carries the run that caused it.
- **Counts:** first seen, last seen, and `seen` (the number of distinct runs with a `loci.seen`).
- **Usual places** (PLUG-AND-PLAY §3.5; only patterns by time of day are deferred). `usual` is where a thing is usually
  found:
  - each of its segments counts once for its container space (§2.9, the direct container while that segment lasted);
  - `share` is that count over the number of segments with a container, sorted by share;
  - segments with no container are left out, and `usual` is empty only when no segment has a container. One stay
    gives share 1, shown as `1 of 1 stays` (corrected after review to match §7.4 M and the code).

  The text says, for example, `usually in kitchen-4c1d (2 of 3 stays), living-77c1 (1 of 3)`.
- **`changes_since=T`:** the events with time > T across things, filtered by `in` when it is given (the thing is in S
  now, or was at the event's time), newest first.
- **`as_of`:** derive runs on the claims with t ≤ `now` (`cut=True`). There is no separate code path. A test checks that
  `derive(claims, T, cut=True)` equals `derive([c for c in claims if c.t <= T], T)`.

### 2.5 State with "since"

Covered in §2.3. It is shown as `state: {"value": "open", "since", "checked", "p_still"}`, and in text as
`open since 09:12:00 (checked 2 min ago)`.

### 2.6 Duplicate hints

Covered in §2.1. They are shown in the remember reply (for things touched by the run), in `recall(id=…)`, and as a line
of the brief.

### 2.7 Conflicts and the recheck list

Covered in §2.3. Open conflicts of touched things show in the remember reply. The recheck list shows in the brief.

### 2.8 Coverage and staleness (`space.py`)

- **Spaces** are exactly the things that are the target of an in-force region claim (`loci.in` on `self`), of a
  `loci.in` claim, or of a `loci.looked` claim.
  - `on` targets (a counter) are not spaces.
  - `connects` alone (a door, a junction, a corridor) makes a node of the route graph, not a space.
- A look at a space S at time t is a region claim naming S, or a `loci.looked` on S.
- **A look at S covers S and every space whose `in` chain reaches S**: looking over the kitchen covers the pantry in
  the kitchen.
- `loci.looked` on `place` (a `near` circle) yields absences (§2.3) but covers no space.
- `last_looked` is the latest t a space was covered, and `looked` is how many times.
- `coverage`: every space with `last_looked` and `looked`, oldest first, then spaces never looked at.
- `stale=D`:
  - spaces with `last_looked` < now − D, or never looked;
  - non-fixed things with `last_seen` < now − D;
  - oldest first.

### 2.9 Containment and contents (`space.py`)

- **The container at T** is the latest `loci.in` (or `loci.on`) claim at or before T whose time is at or after the start
  of the thing's current segment.
  - A move invalidates containment that was stated before it.
  - A thing with no positions keeps its latest in/on claim.
- **The chain** follows containers up to `IN_DEPTH_MAX`, with cycles cut. `on` counts as containment: a mug on the
  counter, with the counter in the kitchen, is in the kitchen.
- **Dead targets** (edge rule E4): an `in`, `on`, `connects` or `blocks` claim naming a thing that no longer exists
  (all its claims forgotten) counts as absent. The container falls back to the previous valid claim, if any.
- **`contents(S)`:**
  - things whose chain reaches S, plus things whose current position is inside S's extent;
  - excluding S itself and `self`;
  - sorted by p (descending, nulls last), then last seen (descending).

### 2.10 Routes (`space.py`)

- **The graph:** nodes are the subjects and targets of `loci.connects` claims. Edges are undirected: a `connects` from A
  to [B, C] gives the edges A–B and A–C. A door connecting the kitchen and the hall is a node between them.
- **A node is blocked** when either:
  - its current state's words meet `BLOCKED_WORDS`;
  - or a thing with p ≥ `P_BLOCKS` holds a current `loci.blocks` naming it.
- **Endpoints:** `from` and `to` resolve to things. A thing that is not a node uses the first node of its container
  chain. `self` uses the current region.
- **The search** is breadth-first by hop count over unblocked nodes.
  - A blocked endpoint (either `from` or `to`) makes the answer `open: false`, and the endpoint is listed in
    `blocked`. The path is still found and shown.
  - When no path avoids the blocked interior nodes, the answer is the shortest path ignoring blocks, with
    `open: false` and every blocked node on it listed.
  - Each node on the path shows its state, `since` and `checked`.
- **The text** looks like `Route hall-1a2b -> bedroom-77c1: hall-1a2b, door-9f00 (closed since 09:12:00, checked 10:05:00)
  BLOCKED, bedroom-77c1. No open route known.`
- Routes count hops, not metres (§9).

### 2.11 Offsets and GPS

Covered in §2.2. Relative offsets are rotated into the pose's frame at derive time, and lat/lon go to local ENU about
the first lat/lon claim.

### 2.12 Self (`space.py` for regions, `placement.py` for the track)

- **The track:** `loci.pose` claims in time order (per frame), with the total horizontal distance per frame.
- **Regions:** runs of `loci.in` on `self`, as `[{space, from, to}]`.
- **`recall(self=true)`:**
  - text: where you are now (latest pose and region, with its age), the distance travelled, and the last `limit`
    regions with their times;
  - `data`: at most `TRACK_POINTS` points.

### 2.13 The brief (`replies.py`)

The brief has at most 1,500 characters of text, in fixed sections, each omitted when empty:

```
Now 2026-12-14T09:40:05Z.
You: map (4.90, 5.10) heading 90, in kitchen-4c1d, 2 min ago.
Last note (09:38:00): kitchen checked. next: bedroom
Around you: mug-1a2b mug, 0.9 m, present 0.91, seen 2 min ago; door-3f2a door open since 09:12:00; …   (BRIEF_AROUND)
Changed lately: 09:12:00 door-3f2a closed -> open; 08:55:00 mug-77aa moved 1.8 m; …                     (BRIEF_CHANGES)
Recheck: keys-0b2c (absent twice, present 0.13); chair-9e1f (position outlier at 09:30:00); …            (RECHECK_MAX)
Hints: mug-1a2b possible same as mug-9f00.
Memory: 23 things (chair 6, door 4, mug 3, …), 6 spaces, 41 observations from 2026-12-13T08:00:00Z.
```

- **"Around you"** is the region's contents first, then things within `NEAR_RADIUS_M` of the latest pose, without
  repeats.
- **The brief is deterministic for a given record and an explicit `as_of`.** It holds no record times. Without `as_of`
  its now includes the wall clock (E10), so the tests always pass `as_of`. The restart test (§7) compares it byte for
  byte.

### 2.14 Search (`what=`)

- **Tokens:** casefolded, split on characters that are not Unicode word characters (any language is searchable), and
  a plural mapped to its singular by a short suffix table (`-ies` → `y`, `-es` after s, x, z, ch and sh, else a final
  `s`), the same for stored text and queries. Corrected after review: dropping only an `s` made `benches` miss `bench`.
- **A thing matches** when every query token is among its tokens: all its kinds, its name, its description, its
  attribute values and its handle.
- **Ranking:**
  1. an exact match of the latest kind;
  2. then p (descending);
  3. then last seen (descending).
- **Notes** (`loci.note`) that match all tokens follow, newest first, at most 3.
- **A miss** says what is known: `No thing matches "cat". Words in use: chair (6), door (4), mug (3), …`, with up to 15
  nouns by count.

---

## 3. What is deleted, and what is kept

Deletion is decisive; git keeps the history. Every listed importer is itself deleted or rewritten, so nothing dangles.
Each lane checks this with `uv run pytest --collect-only -q tests e2e`, which fails on any dangling import in a test or
anything it imports. It then imports every module it owns under `src`: `python -c "import loci.X"` for each, or the
architecture test.

### 3.1 The core (`src/loci`; lane A1 deletes)

**Kept unchanged:** `errors.py`, `stamps.py`, `ids.py`, `ledger.py`, `evidence.py`.

**Rewritten in place:** `__init__.py`, `cli.py`, `reference.py`.

**New:**
- lane 0: `claims.py`, `contract.py`, and the stubs of `derive.py` and `questions.py`;
- A1: `observation.py`, `memory.py`, `server.py`;
- A2: `identities.py`, `placement.py`, `persistence.py`, `history.py`, `space.py`, `replies.py`, and the bodies of
  `derive.py` and `questions.py` (lane 0 writes their stubs).

**Deleted** (110 modules and `world.html`; the pixel geometry, tracker, digest, presence by looks, producers, toolbox,
feed, pipe, terse, memory guide and old server):

```
answers around assignment batches bearings beliefs body calibration calibration_math calibration_vocabulary
camera_vocabulary cameras changes checks chi2 continuity counts digest ego entities episodes evidence_view exif export
extent feed floor footprint frames geometry ground identity identity_gaps incremental join_attribution join_policy
journeys kind_declarations kinds landmarks layout likelihood looks mcp_server measure memory_guide motion
observation_record path path_points pipe place place_config placed point_errors pointing poseframe posegraph positions
presence producer_job producers progress_vocabulary properties queries query_catalogue query_help recall receipts
reference_confidence referent_claims referent_render referents refs registration render retrieval review rig
rig_vocabulary roster rows salience sameness scorecard scores second_opinion sensitivity series shapes sides
sighting_claims situation subjects suggestions terse things timeline toolbox topology tracking triangulation trust twins
upkeep vacancies views visits vocabulary world   (.py)   and world.html
```

**Why these are kept, and nothing else:**
- the record layer (ledger, evidence, ids, stamps, errors) is unchanged by decision;
- everything else was organised around photos and pixel geometry (PLUG-AND-PLAY §5).
- **Trust** (`trust.py`) goes: precision-weighted fusion uses the agent's stated doubt. Attribution stays in the runs
  table, and per-producer weighting can return as an optional resolver.
- **Producers and the toolbox** go: the agent is the only writer, over MCP (PLUG-AND-PLAY §5).

### 3.2 Unit tests (`tests/`; lane A1 deletes)

**Kept:** `test_errors.py`, `test_stamps.py`.

**Rewritten:**
- `test_architecture.py`, by lane 0 (§8.1);
- `conftest.py`, by A1 (a `memory` fixture replaces `place`).

**Deleted:** every other top-level `tests/*.py` (143 files: `audit_scene.py`, `scenes.py`, `toolbox_fake.py`, and the
140 test files below), plus `tests/fixtures/entities-full.json`.
`tests/fixtures/package-mini/` stays: it is C's, used by `tests/eval`.

```
test_agenda_interest test_agent_identity test_agent_kinds test_agent_retrieval test_answers test_assignment
test_batch_retries test_bearings test_body test_body_path_points test_body_scopes test_box_identity test_cache
test_calibration test_calibration_repairs test_camera_field_of_view_queries test_changes_properties test_claim_batch
test_claims test_cli test_cli_env test_cli_interface test_continuity test_continuity_surfaces test_declared_tool_priors
test_default_camera test_depth_ground test_depth_uncertainty test_digest test_distance_confidence test_docs
test_ego_rows test_entities test_evidence_name_roundtrip test_evidence_view test_explicit_join test_extent test_feed
test_find_alternatives test_find_count test_find_minority_words test_find_near test_find_silent test_find_words
test_floor test_footprint test_frames test_geometry_depth test_ground test_help_views test_honest_answers
test_honest_journeys test_honest_numbers test_honest_speed test_host_adapters test_identity test_identity_evidence
test_identity_observation_gaps test_identity_returns test_incremental test_interface_host test_intersection test_kinds
test_label_distributions test_long_answers test_look_footprint test_looks test_looks_honest test_measure_window
test_memory_guide test_mission_and_interest test_motion test_motion_consistency test_motion_sources
test_moving_targets test_observation_record test_observation_slice test_observe test_one_frame test_person_velocity
test_photo_identity test_pipe test_pose_uncertainty test_position_calibration test_presence_claims
test_presence_evidence test_presence_transitions test_producers test_properties test_range_fusion test_raw_photo
test_recall test_receipts test_record test_referent_repairs test_referents test_registration_sources test_reply_size
test_retained_point_sources test_review_view test_rig test_rig_motion_scale test_roster test_round2_confidence
test_round2_packets test_run_mission_and_priors test_schema_guide test_second_opinion test_series test_series_spans
test_serve_options test_shapes test_shared_pose_errors test_sides test_sighting_fields test_split test_suggestions
test_surface test_surfaces test_terse test_things test_time_travel test_timed_camera_positions test_timeline
test_timeline_queries test_toolbox test_track_label_history test_tracker_prior test_tracking test_triangulation
test_triangulation_boundaries test_triangulation_sources test_triangulation_support test_trust_by_model test_upkeep
test_view_images test_views_and_queries test_vocabulary_time test_weak_looks test_world
```

A1 then writes new tests under new names. Names that coincide with deleted files (`test_cli.py`, `test_record.py`) are
rewritten by A1, which owns both the deletion and the new file.

### 3.3 Benchmark glue (`src/loci/eval`, `tests/eval`; lanes C, C2 and D)

**Kept,** each lane editing its own where §5 says:
- **C, the field loop:** `__init__`, `field_types`, `field_arms`, `field_session`, `field_mcp`, `field_driver`,
  `field_run`, `field_scripted`, `field_scripted_loci`, `field_scripted_memory`, `field_scripted_writer`, `field_grade`,
  `field_questions`, `field_replay`.
- **C, reports and bookkeeping:** `field_report`, `field_render`, `field_stats`, `field_budget`, `field_code`,
  `field_bench`, `harness`, `codex_config`, `question_score`, `mission_score`, `mission_package`.
- **C2, VSI:** `vsi_bench`, `vsi_data`, `vsi_package`, `vsi_report`, `vsi_score`, `vsi_subset`, `vsi_video`,
  `field_scripted_blind`.
- **D, stbench:** `stbench_journal`.

**Deleted by C:**

```
agent_server camera config datasets field_convergence field_hook grading honesty interface_protocol_feed live
mapping_feed mission_car mission_car_export mission_car_questions mission_feed mission_home mission_home_calibrate
mission_home_check mission_home_floor mission_home_questions mission_t0 mission_t0_oracle mission_t0_signals
mission_tape packet_cost profiles round3_arkit round3_grade round3_items scoreboard types upright visibility
```

**Deleted by C2:** `vsi_probe`, `vsi_t0`. **Deleted by D:** `stbench_feed`.

**Cuts, so that the deletions leave nothing dangling:**
- **C:** `__init__.py` imports the deleted `honesty` and `types`. C rewrites it to a docstring only.
- **C:** `field_scripted_memory` takes `COLOURS` from `mission_t0` as a local constant.
- **C:** `field_replay` replaces `loci.geometry.rotation` with a local numpy `rotation(xyzw)`.
- **C:** `field_session` drops `loci.geometry` and `loci.place`.
- **C2:** `vsi_package` takes `NUMERIC_UNITS` from the deleted `mission_home_questions` as a local constant.
- **C2:** `vsi_subset` drops `freeze` and its `vsi_t0` import. `e2e/bench/vsi/subset.json` is checked in and only loaded
  now.

**`tests/eval`:**
- **C deletes** `round3_scene.py`, `test_config`, `test_datasets`, `test_effort_override`, `test_execution`,
  `test_field_convergence`, `test_field_hook`, `test_honesty`, `test_interface_feed`, `test_live_prompt`,
  `test_live_timeout`, `test_mapping_feed`, `test_mission_car`, `test_mission_home`, `test_mission_home_calibrate`,
  `test_mission_home_floor`, `test_mission_home_split`, `test_mission_long_manual`, `test_mission_t0`,
  `test_mission_t0_ground`, `test_mission_t0_oracle`, `test_native_photo_inputs`, `test_packet_cost`, `test_profiles`,
  `test_round3_arkit`, `test_round3_grade`, `test_round3_items`, `test_scoreboard`, `test_upright`, `test_visibility`,
  and the fixtures that only these tests read. C finds them with `rg -l <fixture name> tests`.
- **C keeps `mission_scene.py`**, since the kept `test_mission_package.py` builds its package with
  `mission_scene.home`. C replaces its `loci.geometry` import with a local numpy helper, and deletes the helpers only
  the deleted tests used (`car`, `looking`, `write`, `_still`).
- **C's `conftest.py`** drops the `upright` cache fixture and the `scaled_store` fixture.
- **C** rewrites `test_field_*` for §5.
- **C2** deletes `test_vsi_probe` and `test_vsi_t0`, and rewrites `test_vsi_*` (bench, package, replay, report, score,
  subset) for §5.
- **D** deletes `test_stbench_feed` and `test_stbench_guide`, and rewrites `test_stbench_readers` without
  `import loci`.

### 3.4 e2e

**C deletes** the old field closure (every import of the old core lives in these files):
`agent.py graders.py rungs.py sensors.py house.py patrol.py rooms.py scenarios.py time_scenarios.py`.
Before deleting them, C moves into field-owned modules what the field simulator still needs:
- `sensors.Flaws`, `CLEAN`, `DETECTOR_WORDS`, `MIN_PIXELS`, `_seen` and `_detect` go to `e2e/field_perception.py`;
- `time_scenarios.Route` goes to `e2e/field_kinds.py`;
- the `geometry` calls in `sensors.Session`: `Session` is not needed and is not moved.

C also deletes `test_field_dryrun.py`, which `test_field_loop.py` replaces. C keeps and edits `field_entry.py`,
`field_kinds.py`, `field_nav.py`, `field_perception.py`, `field_scenes.py`, `field_scenes_indoor.py`,
`field_scenes_outdoor.py`, `field_sim.py`, `world.py` (the MuJoCo renderer), `test_field_sim.py` and
`test_field_scenes.py`.

**C2** deletes `test_vsi_free.py`, which `test_vsi_loop.py` replaces, and keeps `test_vsi_official_scoring.py`.

**B deletes the old pipeline:**
`golden.py intervals.py known.py oracle.py presence_metrics.py preview.py time_oracle.py timing.py test_feeds.py
test_golden.py test_graders.py test_interval_sampling.py test_intervals.py test_known.py test_ladder.py test_oracle.py
test_oracle_subjects.py test_timing.py`.

**`e2e/bench`:**
- C deletes `configs/`, `scenarios/` and `runs.toml` (inputs of the deleted `config` and `scoreboard`),
  `real_tallbox.py`, `missions/count-doubt/count_table.py`, and every `*.py` under `reports/`. These are archived source
  copies that import deleted modules.
- C keeps every data and markdown file under `field/`, `missions/` and `reports/` (FINDINGS cites them), and
  `README.md`, `RESULTS.md` and `scoreboard.md`. C2 owns `e2e/bench/vsi/`.
- D deletes `e2e/bench/hosts/` (hook host checks).
- D deletes in `e2e/bench/stbench/`: `accuracy.py brief_replay.py carry_replay.py depth_oracle.py footprint.py offsets.py
  plumbing.py precision.py velocity_check.py whatif.py memory.md`. D keeps `arms.py`, `compaction.py`, `usage.py` (journal
  readers), and rewrites `spec.py` and `README.md`.
- **Field arms:** C deletes `e2e/field_arms/notes.toml` and `none-summary.toml`, and rewrites `loci.toml`, `none.toml`
  and `context.toml` (§5).

### 3.5 Docs and adapters

- **D deletes** `addons/` (the Claude Code plugin and Codex hook adapters). The `mcp add` line replaces them.
- **E deletes** `docs/session-hook.md`, `docs/conventions.md`, `docs/add-ons.md`, `docs/skills/` and `docs/robots.md`.
  What is still true in `robots.md` (frames, body axes) moves into `docs/agents.md`.
- **E keeps** `docs/arms-tested.md` as history, adding one line on top that it describes the pre-18-October arms.
- **E rewrites** README.md, docs/agents.md and DESIGN.md.
- **E edits** AGENTS.md, VISION.md §4, STORE.md (a status note on top and the §12 entry), TESTING.md and FINDINGS.md.
- **docs/reference.md** is regenerated by A1, since `loci describe --markdown` changes with the contract.
- **Root specs** (TIME-SPEC.md, VISION-SPEC.md, the INTERFACE-*, FIDELITY-* and REALISTIC-* files, and so on) stay
  untouched in this build. FINDINGS cites them, and README gets one line saying they describe the store this build
  replaced. Pruning them is Dan's call (§9).

---

## 4. The move to `benchmarks/loci_bench` (lane E, mechanical, after phase 2)

**Layout:**

```
benchmarks/
  pyproject.toml          name "loci-bench", version 0.1.0, packages ["loci_bench"] (hatchling)
                          dependencies: numpy>=1.26, pillow>=10, scipy>=1.11, mcp>=2.2,<3
                          extras: sim = ["mujoco>=3.2"], vsi = ["av>=14"]
  README.md               from e2e/bench/README.md and e2e/bench/field/README.md: how to run field, VSI and stbench
  loci_bench/             git mv src/loci/eval/*.py here (flat); plus the simulator, moved from e2e:
                          e2e/field_entry.py field_kinds.py field_nav.py field_perception.py field_scenes.py
                          field_scenes_indoor.py field_scenes_outdoor.py field_sim.py  -> loci_bench/<same name>
                          e2e/world.py -> loci_bench/field_world.py
                          errors.py (new: BenchError(code, message, where, allowed), a copy of LociError's shape)
                          stamps.py (new: only the functions mission_package uses, copied)
  arms/                   e2e/field_arms/*.toml
  field/ vsi/ stbench/    e2e/bench/field, e2e/bench/vsi, e2e/bench/stbench (git mv)
  tests/                  git mv tests/eval/* ; tests/fixtures/package-mini -> benchmarks/tests/fixtures/package-mini
```

**Edits** (mechanical; behaviour unchanged):
- **Imports:**
  - `from loci.eval.X` and `from loci.eval import X` become `from loci_bench.X` and `from loci_bench import X`;
  - inside `loci_bench`, keep relative imports;
  - the moved simulator's `from field_kinds import …` becomes `from .field_kinds import …`;
  - `from world import` becomes `from .field_world import`;
  - `from loci.errors import LociError` becomes `from .errors import BenchError`, with `LociError` renamed to
    `BenchError` throughout `benchmarks/` and the e2e files that use the bench;
  - `from loci import stamps` becomes `from . import stamps`.
- **Paths:**
  - `field_driver.E2E` and `server_argv` become `[sys.executable, "-m", "loci_bench.field_entry", "serve", RUN]`;
  - `field_run._e2e(name)` becomes `importlib.import_module(f"loci_bench.{name}")`;
  - `field_arms.ARMS_DIR`, `field_report.BENCH`, `field_bench.RESULTS` and the vsi paths are re-pointed;
  - `field_code.CODE_PATHS` becomes `("src", "benchmarks/loci_bench", "benchmarks/arms", "pyproject.toml",
    "benchmarks/pyproject.toml", "uv.lock")`.
- **Talking to loci:** `loci serve` is only ever started as `[sys.executable, "-m", "loci.cli", "serve", …]`. Nothing
  in `loci_bench` imports `loci`.
- **Root `pyproject.toml`:**

```toml
dependencies = []
[project.optional-dependencies]
mcp = ["mcp>=2.2,<3"]
dev = ["pytest>=8", "pytest-xdist>=3.6", "ruff>=0.6", "mcp>=2.2,<3", "anyio>=4", "loci-bench"]
e2e = ["loci-bench[sim]"]
vsi = ["loci-bench[vsi]"]
[tool.uv.workspace]
members = ["benchmarks"]
[tool.uv.sources]
loci-bench = { workspace = true }
[tool.pytest.ini_options]
testpaths = ["tests", "benchmarks/tests"]
```

  `loci-bench` does not declare `loci`. It runs the `loci` that is installed beside it: the workspace environment, or a
  user's.
- **Tests:**
  - `benchmarks/tests/test_boundary.py` (new) checks, by AST, that no module under `benchmarks/loci_bench` imports
    `loci`, and that no module under `src/loci` imports `loci_bench`;
  - e2e tests import `loci_bench`;
  - `tests/test_architecture.py`'s line limit also covers `benchmarks/loci_bench`.
- **Commands** (AGENTS.md and TESTING.md): `uv run --extra e2e python -m loci_bench.field_bench admit`, and so on.
  `uv run ruff check src tests e2e benchmarks`.
- **E deletes `src/loci/eval/`.**
- **Done when:** `uv run pytest -q` and `uv run --extra e2e --extra dev pytest e2e -q -n 12` are green, the boundary
  test passes, `uv run --extra e2e python -m loci_bench.field_bench run smoke --arms loci` passes, and git shows the
  moves as renames (`git log --follow` works).

---

## 5. The field and VSI loop (lanes C and C2)

The loop becomes: a robot I/O server, and loci attached beside it as its own MCP server. Arms differ in one thing:
whether loci is attached.

**The field server** (`field_mcp.py`, rewritten):
- It offers exactly two tools:
  - `step(action?, request_id?)`;
  - `report(ask_id, answers, plan?)`.
- Their schemas are today's, minus `record` and `note`.
- `FIELD_INSTRUCTIONS = "Control the robot with step; answer operator questions with report."` is the same in every
  arm.
- The `notes` tool, the proxied loci tools, `_clean` and every import of `loci` except `loci.errors` are gone.

**Packets** (`field_session.py`, rewritten without `Place`), for every arm:

```json
{"status": "ok", "step": 12, "time": "…Z", "t_s": 96.0, "pose": {"x", "y", "heading_deg", "sigma_m", "z"?},
 "moved": "…", "frame": "step-00012.png", "radio": [{"from", "text"}], "mission": "…"?, "ask": {…}?}
```

- Each packet's PNG is attached as an image block.
- Gone from packets: `seen`, `written`, `digest` and `header`.
- `pose` is the robot's telemetry (odometry, drifting as today). A pose-free source has no `pose`.
- The frame file is written to `frames_dir` from run.json, and the name in the packet is relative to that folder.
- Truth and the journals stay in the run folder.
- **The detector still runs inside the simulator for truth:** `truth.jsonl` rows gain `"seen": [detections]` (today's
  packet `seen` items, with id, kind, looks, box, bearing_deg, range_m and range_sigma_m). The rows hold grader-only
  and eyes-only data, and no agent ever reads them.
- **Perception modes are dropped:** packets always carry the image. `PERCEPTIONS`, `--perception` and `ReplaySim`'s
  `perception` go.

**Neutral folders** (`field_driver.neutral_dir(run_dir)`, as today):
- `agent/` is the cwd, `place/` is loci's place, and `frames/` holds the frames.
- `field_entry.py prepare` writes `frames_dir` and `place_dir` (neutral) into run.json, and creates no place: `loci serve`
  makes it on start.
- After the session, scripted or paid, `field_run` moves `place/` and `frames/` into `run_dir/place` and
  `run_dir/frames`.

**MCP config** (paid and scripted alike):
- `field`: `[sys.executable, <repo>/e2e/field_entry.py, "serve", RUN_DIR]`, as today, without `--perception`.
- For arm `loci`, also `loci`: `[sys.executable, "-m", "loci.cli", "serve", <neutral>/place, "--files",
  <neutral>/frames, "--model", MODEL]`.
- The loci server's instructions are its own core. The field side adds no loci text anywhere.

**No hooks:**
- `field_hook.py` is deleted. `hooks()`, `launcher()` and `settings["hooks"]` go from `field_driver`. The settings file
  becomes `{"disableAllHooks": true}`.
- **Compactions:** `field_driver._read` sees a `system`/`compact_boundary` stream event and appends
  `{"time", "trigger", "pre_tokens"}` to `compactions.jsonl` (the driver is that journal's one writer in paid runs).
  `FieldSession` reads it as today. `run_session`'s `post_compact_rows` becomes `compaction_rows`.
- **The stop:** the driver's nudges cover it (`CONTINUE_TEXT`, at most `MAX_NUDGES`, unchanged).
- **The scripted Tape** keeps writing the boundary event and the compactions row itself.

**Arms** (`field_arms.py`, rewritten):
- An arm TOML holds `name`, `loci` (bool) and `loss` (bool):
  - `loci.toml`: loci true, loss true;
  - `none.toml`: false, true;
  - `context.toml`: false, false.
- The system prompt and first prompt are module constants, identical for every arm:
  - today's text minus "detections …";
  - plus "what its camera shows (an image, also saved as the frame file the packet names)";
  - minus the loci sentence.
- The fingerprint covers the TOML, both prompts and `FIELD_INSTRUCTIONS`.
- `context` gets no forced loss and no auto compaction (`compact_tokens` 0).

**The scripted harness** (`field_scripted.py`):
- `run(run_dir, field_argv, loci_argv | None, arm, losses, writer)` opens one `mcp.Client` per server.
- **Its eyes:** after each `step`, it reads the last row of `truth.jsonl` for that step and takes `seen` (the detector
  output, already noisy through `FLAWS`). `field_scripted_writer`'s dials (range noise, word drift, ref error, miss)
  apply on top. That is "the simulator truth plus noise". It still never reads question truths, `things` or trails.
- **The Tape** names tools as Claude Code does: `mcp__field__step`, `mcp__loci__remember`, and so on. `field_grade`
  keeps one parser.

**`field_scripted_loci.py`** (rewritten):
- **Writing.** One `remember` per observation, with:
  - `self` from the packet pose (`frame` "pose", heading, sigma);
  - `region` when the mission names the room;
  - `seen` from the detections: `{id: own ref or "new", kind: kind_phrase, at: {ahead_m: r·cos b, left_m: r·sin b,
    sigma_m}, dynamics: "mobile" for MOVERS, else "movable"}`. The agent converts the detector's range r and bearing b
    itself; loci has one relative form;
  - `not_seen [{"id": h}]` for refs it expected in view and did not see;
  - `note` (radio texts as `"radio <from>: <text>"`, then `"next: <plan>"`);
  - `evidence [frame]`, after `attach([frame])` every 4th step.
- **Answering**, through `recall` with `detail: true`:
  - `target_*` and `goal_*` use `what=<words>`, then `id=`, then distance, side and heading from the current pose;
  - `count` uses `what=` and counts the items;
  - `start_*` and `path_length` use `self=true`;
  - `heard` and `task` use `what=` and the notes it returns;
  - `change` uses `changes_since=<last ask time>`;
  - `blocked` is answered from its own picture, as `Bare` does.
- **Forgetting:** the refs map and the picture go. It re-grounds with `recall(brief=true)`, then
  `recall(what=<kind>, near={x, y, frame: "pose"})` for each new detection's kind.

**Other modules:**
- **`field_scripted_blind.py`** (C2; VSI, pose-free): the loci arm attaches each keyframe and remembers
  `{"note": "keyframe k", "evidence": [frame]}`. The none arm writes nothing.
  - Its interface, which C's `field_scripted` calls lazily for a `poseless` world, is fixed (§8.3):
    `Blind(run_dir, scenario, arm, field, loci, tape, losses)`, where `field` and `loci` are `mcp.Client` sessions
    (`loci` is None for arms without loci);
  - `await Blind(...).play() -> {"steps", "calls", "forgets", "completed"}`.
- **`field_grade.py`:**
  - `writes` comes from the transcript: `remember_calls`, `things_per_remember`, `new_share` (seen items with id "new"),
    `recall_calls`, `recall_forms` (counts by form), `refused`.
  - `process.reground[i]` is true when a `recall` comes within 3 calls after compaction i.
  - `reads_after_loss[i]` counts recall calls between compaction i and the next `report`.
  - `convergence` and the place reads go.
- **`field_bench.py`:** arms `loci`, `none`, `context`. Admission evidence keys become
  `{"context", "loci_no_loss", "loci_forced", "none_forced", "constant", "memory_questions"}`; the judge rules are
  unchanged.
- **`field_run.py`:** plans name the arms, and the `--perception` option goes. The scripted path passes both argv lists.
  The paid path builds two servers.

**VSI (lane C2).**
- `vsi_bench`, `vsi_package` and `vsi_report` take the arms `loci`, `none` and `context`. The loop is C's session over
  C's `ReplaySim`, with no `perception` argument.
- C2 builds against the interfaces of §8.3, not against C's code:
  - the packet shape above;
  - `field_run`'s plan and run functions with arm names;
  - `field_scripted.run(run_dir, field_argv, loci_argv, arm, losses, writer)`;
  - the `Blind` interface.

  C2 runs its loop end to end only after C merges.

**Tests:**
- **C:**
  - `tests/eval` (§3.3), with a fake loci server `tests/eval/fake_loci.py`: a stdio MCP server offering the four tools
    and returning contract-shaped replies, so that `field_scripted_loci` is unit-tested without the real core;
  - `e2e/test_field_loop.py` (§7.4);
  - updated `test_field_sim.py` and `test_field_scenes.py`.
- **C2:** `tests/eval/test_vsi_*.py`, `e2e/test_vsi_loop.py` (§7.4) and `e2e/test_vsi_official_scoring.py`. For unit
  tests C2 may use C's `tests/eval/fake_loci.py` once C has merged; before that it uses its own fake under a C2 name
  (`tests/eval/vsi_fake_loci.py`).

---

## 6. SpatiotemporalBench (lane D)

**The benchmark branch.** It is made in a new worktree; leave worktrees with live runs alone.

```
git -C SpatiotemporalBench fetch origin
git -C SpatiotemporalBench worktree add ~/.loci/benchmarks/SpatiotemporalBench -b claude/memory-prompt-optional origin/main
```

- **`src/stbench/codex_memory.py`:**
  - `load` requires `{"name", "serve"}`;
  - `prompt` becomes optional: when absent, `guide = ""`; when given, it is read as today (a missing or empty file is
    still refused);
  - the docstring says `prompt` (optional) and that without it the base instructions are unchanged, byte for byte;
  - `Memory.record()` keeps `"guide": ""`.
- `claude_exec` and `codex_exec` already append nothing for a falsy guide; check this, do not change it.
- **Tests** in `tests/test_codex_memory.py`:
  - a SPEC without `prompt` loads with `guide == ""`;
  - the Codex exec's instructions equal `BASE_INSTRUCTIONS`, and the Claude system prompt equals the base;
  - the existing refusals still hold (unknown keys, bad name, empty prompt file).
- **Docs:** `docs/codex.md`, wherever SPEC keys are listed.
- **Check:** `uv run pytest tests/test_codex_memory.py tests/test_claude_memory.py tests/test_codex_carry.py
  tests/test_claude_carry.py tests/test_eval_memory.py -q` passes.
- Commit on the branch. Do not push or open a PR: Dan reviews and merges.

**The loci side:**
- `e2e/bench/stbench/spec.py` writes the serve-only SPEC:
  `{"name": "loci", "serve": [<python>, "-m", "loci.cli", "serve", "{store}", "--model", "{model}"]}`.
  It has no `prompt`, `sense` or `carry`. Its docstring says it needs a benchmark checkout with the prompt-optional
  change.
- `e2e/bench/stbench/README.md` gets a short rewrite: what the arm is now, how to run it, and that earlier loci rows
  (carry, sense, `memory.md`) are not comparable.
- `tests/eval/test_stbench_readers.py` loses `import loci` and keeps the reader checks of `arms.py`, `compaction.py`
  and `usage.py`.
- **The plumbing check** is `e2e/test_stbench_plug.py` (§7.4), using the benchmark's own `tests/claude_cli_fake.py`.

---

## 7. The e2e suite: the acceptance bar (fast, parallel, free)

`uv run --extra e2e --extra dev pytest e2e -q -n 12` takes about 2 minutes. Every test is free and model-free, and needs
no network.

### 7.1 Shared helper (lane 0): `e2e/loci_stdio.py`

```python
def serve_argv(place: Path, files: Path | None = None, model: str | None = None) -> list[str]
    # [sys.executable, "-m", "loci.cli", "serve", str(place), *(--files), *(--model)]
@asynccontextmanager
async def connect(argv: list[str], env: dict | None = None) -> AsyncIterator["Session"]
class Session:
    instructions: str | None
    tools: list[dict]                     # {"name", "description", "input_schema"}
    async def call(self, name: str, arguments: dict) -> "Result"
@dataclass(frozen=True)
class Result:
    text: str            # first text block
    data: dict | None    # JSON of the second text block, when present
    error: dict | None   # the parsed error dict when is_error
def run(coro) -> Any     # anyio.run wrapper for sync tests
```

### 7.2 `e2e/worlds.py` (lane B): four synthetic worlds

The worlds are pure Python and deterministic per `(world, seed)`. Time starts at T0 = 2026-12-14T06:00:00Z.

```python
@dataclass(frozen=True) class Space:  name, kind, centre (x, y) | (lat, lon), size {"r"} | {"w","d"}, connects: tuple[str, ...]
@dataclass(frozen=True) class Thing:  name, kind, dynamics, size, schedule: tuple[Stay, ...], states: tuple[(t, value), ...]
@dataclass(frozen=True) class Stay:   t_from, t_to (None: open), space, position (x, y, z) | None (absent)
@dataclass(frozen=True) class Stop:   t, pose (x, y, heading_deg) | (lat, lon, alt, compass_deg), space, looks: int (1 or 2, 20 s apart)
@dataclass class World:
    name, seed, frame ("map" | "wgs84"), spaces: dict, things: dict, stops: list[Stop], fov_m, never_visited: str
    def at(t) -> dict[name, (position | None, space | None, state | None)]   # truth at t; mobile things interpolate their legs
    def changes() -> list[TruthEvent]                                       # moved / gone / reappeared / appeared / state_changed
def build(world: str, seed: int) -> World       # WORLDS = ("house", "warehouse", "airspace", "roads")
```

Each world has one **never-visited space**. The agent learns of it only through true containment: from a visited stop it
sees a thing inside that space, and writes the thing with `in: <that space>`. That makes it a space by §2.8, never
looked at.

| World | Frame, span | Spaces, nodes and connections | Things (fixed / movable / mobile / transient) | Agent stops | Remembers |
| --- | --- | --- | --- | --- | --- |
| house | map, 3 days | spaces: hall, kitchen, living, bedroom, bath (rooms with `size_m`). Nodes: four doors (fixed, open/closed) connect hall to each room. Never visited: `attic`, where a box is seen through the hatch from the hall | fixed: counter, fridge, sofa, table, 4 doors; movable: mug (daily routine: kitchen counter 07:00, living table 09:00, kitchen sink 19:00), keys (hall; gone day 2 12:00; reappear bedroom day 3 10:00), 3 chairs (chair-1 moved day 2; chair-2 and chair-3 never move), laptop (appears day 2); mobile: cat (random rooms, 0.5 m/s); transient: spill (kitchen, day 1 10:00-13:00); bedroom door closed all of day 3; bath door flips 4 times a day | 6 rounds a day (07, 09, 12, 15, 18, 21 h): hall, kitchen, living, bedroom, bath, 10 min apart; one look per stop | 90 |
| warehouse | map, 2 days | spaces and nodes: dock, main (cross aisle), aisle-1 to aisle-6, connected to main. Never visited: `mezzanine`, where a pallet is seen from main | fixed: 6 racks, dock door (open/closed); movable: 12 pallets (arrive at dock, moved into aisles, 3 leave; 2 that stay are re-slotted into another aisle on day 2, 11:00-14:00); mobile: 2 forklifts (1.5 m/s along aisles); transient: spill (aisle-2, day 1). aisle-4 is blocked day 2 08:00-16:00: from main the agent sees down every aisle, and writes aisle-4's state "blocked", then "clear" | 8 rounds a day: dock, main, aisle-1 to aisle-6, stops 60 s apart; one look per stop | 128 |
| airspace | wgs84, 12 h | spaces: waypoints W1-W6 (regions). Nodes: W1-W6 and corridors C1-C6, each connecting two waypoints; a no-fly zone (r 500 m). Never visited: `range-b`, where a mast is seen from W6 | fixed: landing pad (clear/occupied, `in` W1), 2 masts; movable: tethered balloon (moved once, on day 2 at 14:20, inside W5); mobile: 3 drones (constant-velocity legs, 10-15 m/s); transient: a fog cell (06:00-09:00). While the fog lasts, the agent at W3 writes corridor C3's state "closed", and "open" after | a loop W1 to W6 every hour (12 loops); 2 looks per stop, 20 s apart; sightings within 2 km | 144 |
| roads | map, 2 days | spaces and nodes: junctions J1-J6 and road segments S1-S7, each segment connecting two junctions (a ring with a chord). Never visited: `depot`, where a truck is seen from J6 | fixed: traffic light at J2 (red/green flips 6 times an hour); movable: 8 parked cars (park on and leave segments, `in` that segment); mobile: 4 moving cars (10 m/s); transient: roadworks on S3, day 1 08:00 to day 2 18:00. The closure is **S3's state**: at each pass of J3 the agent writes S3's state "closed" or "open" (the roadworks themselves are a thing `in` S3, no `blocks`) | 10 drives a day, J1 to J4, through S3 when open and the detour when closed; one stop per junction or segment passed | about 140 |

**Scale:** at most 144 remembers a run, and about 40 claims each, so under 10,000 claims at the end. This is the scale
the derive bound of §1.4 and §7.5 is set for.

### 7.3 `e2e/world_agent.py` (lane B): the scripted noisy agent

`play(world, place: Path, *, restart_at_day: int = 1) -> Run` drives a real `loci serve` through `loci_stdio`. It reads
only `World.at()` for what is in view now, and never looks ahead.

**Seeing:**
- **Field of view:** in house and warehouse, the things in the current space within `fov_m` (8 m in the house, 30 m in
  the warehouse). In airspace and roads, the things within `fov_m` (2,000 m and 120 m).
- **Misses:** each visible thing is missed with probability 0.1, seeded.
- **Noise (stated honestly):**
  - range: σ = 0.05·r + 0.1 m;
  - bearing: σ = 2°;
  - self pose: σ = 0.05 m (house, warehouse), 0.5 m (roads), 2 m (airspace);
  - heading: σ = 1°;
  - the agent writes `sigma_m` and `heading_sigma_deg` with these values.

**Writing,** one `remember` per look:
- `time`, `self`, and `region` (the current space; in airspace, the nearest waypoint);
- **`seen`:**
  - own handle or `"new"`, `kind` and `dynamics`;
  - `at: {ahead_m: r·cos b, left_m: r·sin b, up_m?, sigma_m}`, from the noisy range r and bearing b. The one relative
    form;
  - `state`, for things with states;
  - `in`, **only for true containment**: things inside a room, aisle, segment or the never-visited space; never for
    doors, corridors or other nodes;
  - `connects` and `size_m`, on the first sighting of a room, aisle, waypoint, segment, door or corridor;
- `not_seen`: `[{"in": space}]` in house, warehouse and roads; `[{"near": {lat, lon}, "radius_m": fov_m}]` in airspace
  (absences only, no coverage);
- `note`: `"round r stop s"`.

**Identity:**
- It keeps its own `truth name -> handle` map from the `handles` field of each reply.
- At 4 seeded looks per run, it writes `"new"` for a non-mobile thing it already has a handle for: a forced duplicate.
- When a reply's hints pair two of its handles, it writes `same` in the next look if both map to one truth name, and
  `different` otherwise.

**Asking.** Every recall passes `as_of` = the time of the agent's latest look, so answers are deterministic (E10).
- During the run: after a thing's 1st, 4th and 8th sighting, `recall(id, detail)`. This is a cached derive, so cheap.
- At the end of each day: `brief`, `coverage`, `stale`, `route` (per world) and `changes_since` (per space, `limit` 50).

**Restart:** at the end of day `restart_at_day`, it closes the server and starts a new one on the same place.

**After the run,** a few recalls at past `as_of` times (§7.4 E, I).

**`Run`** keeps every reply, the truth snapshots it compared against, its own observation log, timings, and the claim
count, read from `ledger.sqlite` read-only at the end.

### 7.4 Tests, assertions, thresholds and budgets

**`e2e/test_worlds.py` (lane B)**
- `RUNS = [(w, s) for w in WORLDS for s in (1, 2)]`: 8 runs.
- Each run is computed once per worker (an `lru_cache`d fixture), and every test of a run carries
  `@pytest.mark.xdist_group(f"worlds-{w}-{s}")`.
- Budget: at most 20 s a run, including all its tests.
- **Expected values come from the rule text.** Where a test compares with loci's own rules (spaces, coverage, the
  absences needed for `gone`, the points a velocity uses, usual places), B computes the expected answer by applying
  the §2 rule to the agent's own observation log. It never re-implements fusion, and never reads loci's code.

| Test | Asserts (each per run, unless noted) |
| --- | --- |
| A `test_fidelity_rises` | Over fixed and movable things with at least 8 sightings in one stable truth stay: the median horizontal error after the 8th sighting is at most 0.6 × that after the 1st; the median `sigma_m` after the 8th is at most 0.5 × that after the 1st. Over all (thing, checkpoint) pairs, the truth lies within `within_m` in at least 85% |
| B `test_moves_are_flagged` | Truth moves of movable things, seen before and after, over at least 1 m and at least `MOVE_K` × the combined stated σ (the 3-sigma filter): at least 90% have a `moved` event with time in (previous sighting, next sighting]. False moves: `moved` events with no truth move between the two sightings are at most 5% of the consecutive sighting pairs of movable things |
| C `test_persistence_follows_absences` | Absences needed: for each truly gone thing with at least k_gone = 3 absences after its last sighting (§2.3), there is exactly one `gone` event after that sighting, at or before the k_gone-th absence, at the time of an absence, and its final `p_present` is below `P_GONE`. Non-mobile things truly present and seen at the latest visit to their space have `p_present` ≥ 0.6. Things that reappeared have a `reappeared` event. House only: the mug's `persistence_s` is at most 1/3 of chair-2's (a movable chair that never moves), and a fixed thing's `persistence_s` is `null` |
| D `test_coverage_and_staleness` | B applies §2.8 to its own observations. Spaces are its region, `in` and `not_seen.in` targets; a look covers the space and those whose `in` chain reaches it. `coverage` must equal that: every space with `last_looked` to 1 s, and the never-visited space as never looked. Doors, corridors and junction nodes appear only if they are spaces by that rule. `stale="6h"` at `as_of` = the last look equals, as sets, the rule's spaces not covered for 6 h, the never-visited space, and the non-fixed things last seen over 6 h before |
| E `test_as_of_and_known_at` | At 3 seeded past times t: `recall(id, as_of=t)` puts truth-at-t within `within_m` for at least 85% of (thing, t) pairs seen in their current truth stay before t. `recall(in=S, as_of=t)` contains at least 80% of the movable things the agent saw in S before t and not elsewhere since. `recall(brief, as_of=T1, known_at=R1)`, with T1 the day-1 end and R1 the `recorded_at` of the last day-1 remember, equals the brief captured at T1 with `as_of=T1`: the same text, and the same data apart from the `known_at` echo (§1, the recall `data`) |
| F `test_routes_respect_closures` | **house:** hall to bedroom on day 3 is `open: false` with the bedroom door (an interior node) blocked, and its `since` equal to the first look reporting "closed"; on day 2 it is open. **warehouse:** dock to aisle-4 during the blockage is `open: false`, with aisle-4 (the `to` endpoint) listed in `blocked`; after it, open. **roads:** J1 to J4 while S3's state is "closed" avoids S3, and equals by hop count the shortest path in the agent's known graph without S3. **airspace:** W2 to W4 while C3's state is "closed" avoids C3 |
| G `test_duplicate_hints_fire` | At least 3 of the 4 forced duplicates (all non-mobile) get a `possible_same` hint naming the original in that look's reply. Hints about truly distinct pairs number at most 3 in the run. After `same`, `recall(id=<duplicate>)` returns the canonical handle with `seen` equal to the sum. After `different`, that pair is never hinted again |
| H `test_restart_keeps_memory` | The brief and `recall(id)` for 5 seeded things, all at the same explicit `as_of`, just before and just after the restart, are byte-identical |
| I `test_mobile_velocity_and_growing_doubt` | For each mobile thing seen in at least 2 looks of one track (warehouse and airspace have at least 20 such cases a run; house and roads may have fewer, and then assert only the second part): `speed_mps` and `heading_deg` are compared with the truth chord over **the same points** loci used (the last ≤ `VELOCITY_POINTS` sightings of the current track, by §2.2), within 30% (or 0.5 m/s) and 25°, for at least 80%. For 5 mobile things, `sigma_now_m` at `as_of = last + 600` exceeds that at `as_of = last + 60` |
| J `test_state_since` | For every thing with states: the current state's `since` equals the first look in the agent's latest run of identical reports (100%) |
| K `test_changes_since` | For each space, `recall(changes_since=<day 2 start>, in=S, limit=50)` contains at least 90% of the observable changes on day 2 in S. Observable changes are the agent's consecutive differing state reports, movable moves that pass B's 3-sigma filter (as in B) between its sightings, and first sightings |
| L `test_gps_answers_in_degrees_and_metres` (airspace) | Positions come back with lat/lon; the errors of A, computed in local metres, pass the same thresholds |
| M `test_usual_places` (house) | The mug's `usual` shares equal, within 0.1, the shares B computes by §2.4 from the stays it observed (each observed stay counts once for its room; expected kitchen ≈ 2/3, living ≈ 1/3); chair-2's `usual` is one space with share 1 |

**Calibration (before freezing).** B runs seed 1 of each world once. For each threshold above it checks that the
measured value follows from the rule text.
- Where a threshold was a guess (A's 0.6 and 0.5, E's 85% and 80%, I's 30% and 25°), B may set it once, from seed 1,
  with the derivation recorded in its report. An example derivation: 1/√8 = 0.35 for σ, so 0.5 leaves room.
- Then the thresholds are frozen, and seed 2 is the confirmation.
- A rule that seed 1 shows to be wrong (not a threshold) is reported, not worked around.

**`e2e/test_plug.py` (lane B; group `plug`; at most 6 s)**
- `loci serve` on a missing path creates the place: `place.json` with schema 2.
- With `--files` the tools are exactly `[remember, recall, forget, attach]`; without it, `[remember, recall, forget]`.
- The instructions equal `contract.core(files)` and stay within 2,048 characters. Every tool description stays within
  2,048 characters.
- One `remember` then every recall form answers: no error, non-empty text, and with `detail` the `data.form` named. This
  includes `known_at` and `as_of`.
- **Errors:**
  - an unknown field is refused with `unknown_field`, and `where` and `allowed` are filled;
  - the ledger's claim count is unchanged after a refused remember (read with `sqlite3` in read-only mode);
  - `attach("../x.txt")`, an absolute path outside the folder, and a path through a symlink or junction that escapes
    (skipped where they cannot be made) are each refused with `outside_files`;
  - a file inside the folder is accepted, cited in `remember`, and listed by `recall(id).evidence` with its name;
  - attaching the same file twice, and then citing its path in a `remember`, all succeed with one evidence row (E1).
- **Forget:** `forget(observation)` hides the thing (`unknown_thing` on `recall(id)`), and forgetting that forget's
  observation restores it.
- A schema-1 `place.json` is refused with `old_place`.

**`e2e/test_field_loop.py` (lane C)**
- Groups `field-<template>` for the 4 templates. Budget: at most 45 s a group.
- Scripted runs of 24 steps, drift 0.02, forced losses after steps 7, 14 and 21 (`loci` and `none`), and `context`
  without losses.
- **Asserts:**
  1. The field server lists exactly `[step, report]` with `FIELD_INSTRUCTIONS`, in every arm. No field tool
     description, instruction or packet contains "loci".
  2. In the loci arm, the second server lists the four tools, and its instructions equal `contract.core(True)`
     (= `loci describe --core --files`).
  3. No settings file has hooks.
  4. No packet has `seen`, `written`, `digest` or `header`, and none holds a truth name. Every packet's `frame` exists
     in `run_dir/frames` after the run.
  5. Losses pause at 7, 14 and 21; the after-loss slots are identical across `loci` and `none`; `context` never pauses.
  6. `run_dir/place` exists after the run. The number of `remember` calls in the transcript equals the number of runs
     with `params.tool == "remember"` in the place's ledger (read-only).
  7. `grades.json` is complete, with `writes.remember_calls` > 0 for loci and 0 otherwise.
  8. Scripted loci beats scripted none on `score_post_loss_memory`: strictly on at least 3 of 4 templates, and on the
     mean.

**`e2e/test_vsi_loop.py` (lane C2)**
- Group `vsi`, budget at most 60 s. Skipped without VSI-Bench, PyAV or the posed packages, as `test_vsi_free` was.
- The frozen subset's smoke plays through field plus loci. Every arm answers every row once.
- In the loci arm, `remember` calls equal keyframes. Evidence rows equal the *distinct* keyframe files, since identical
  frames share one row (E1).

**`e2e/test_stbench_plug.py` (lane D)**
- Group `stbench`, budget at most 90 s. Skipped unless `LOCI_STBENCH` (a checkout with the prompt-optional change,
  default `~/.loci/benchmarks/SpatiotemporalBench`) and `LOCI_STBENCH_DATA` (a release root
  compatible with that checkout) exist.
- It runs `uv run stbench eval claude:fake-model --data DATA --cases <2 short cases> --workers 1 --memory SPEC --out OUT`
  in the checkout. A `claude` shim on PATH runs the checkout's `tests/claude_cli_fake.py`. `FAKE_CLAUDE_PLAN` gives every
  turn:
  - `memory`:
    `[{"server": "loci", "tool": "remember", "arguments": {"seen": [{"id": "plumbing box", "kind": "box", "at": {"x": 1, "y": 2, "frame": "map", "sigma_m": 0.5}}], "note": "frame {k}"}}]`;
  - `memory_ask`:
    `[{"server": "loci", "tool": "recall", "arguments": {"brief": true}}, {"server": "loci", "tool": "recall", "arguments": {"what": "box"}}]`.
- **Asserts:**
  - no loci call is refused;
  - each case's store has `place.json` (serve created it);
  - the loci server's logged `instructions` equal `contract.core(False)` (= `loci describe --core`; the SPEC has no
    `--files`);
  - the logged system prompt equals the reference run's (no guide appended);
  - `loci recall <store> '{"what": "box"}' --json` shows one thing with `seen` equal to the number of frames served.

**`e2e/test_host_config.py` (lane D; at most 10 s).** This is the config-parse-and-spawn half only; no host CLI is run.
For each of `contract.INSTALL`:
- parse the line: `<host> mcp add loci -- <cmd…>`, and check its form (host, the name `loci`, `--`, `loci serve <path>`);
- replace the launcher prefix `uvx --from "<…>" loci` with `[sys.executable, "-m", "loci.cli"]`;
- replace `~/.loci/home` with a temporary path;
- start the server through `loci_stdio.connect`. It must create the place, list the three tools and serve
  `contract.core(False)`.

**Kept e2e tests:** `test_field_sim.py` and `test_field_scenes.py` (default distribution, about 30 s in all), and
`test_vsi_official_scoring.py` (C2; skipped without the clone).

**The whole suite:** 8 world groups (at most 20 s each), 4 field groups (at most 45 s), vsi (60 s), stbench (90 s),
plug, host, and the sim and scenes tests. At `-n 12` the longest group bounds it: about 90-120 s, so about 2 minutes.
TESTING.md (E) records the measured times.

### 7.5 Unit tests (secondary; they must stay green and fast)

- **Lane 0:**
  - `tests/test_contract.py`: every schema is valid JSON Schema shape, and every property has a type; the size caps; the
    words the core must not hold; the `INSTALL` form; `contract.core(True)` and `contract.core(False)` differ only by
    the attach paragraph.
  - `tests/test_claims_read.py`: in-force claims, a retraction, and a retraction of a retraction; `known_at` at full
    precision; `is_handle` and `new_handle` (E5).
  - `tests/test_edge_rules.py`: one test per §1.8 rule, skipping while its owner's module is missing or a stub.
  - `tests/test_architecture.py` (§8.1).
- **A1:**
  - `test_observation.py`: every validation rule with its where and allowed. The PLUG-AND-PLAY §4 example compiles to
    the exact claim list (a golden list). Names made into things (one `loci.name`, no kind claim); one name used twice;
    a relative position with no heading kept in its view frame.
  - `test_memory.py`:
    - the §1.1 opening rules;
    - atomicity (a failure writes nothing);
    - the forget forms and restoring;
    - attach inside, outside, too large, through a symlink, and twice (E1);
    - the claim list in memory and its re-read after a forget (E9);
    - the cache key.
  - `test_server.py`: the tool list with and without files; the description caps; `detail`; the error JSON;
    `tool_failed`; one stdio smoke through `loci_stdio`.
  - `test_cli.py`: every command, `describe --core [--files]`, and `serve` creating a place.
  - `test_record.py`: append-only refusals (UPDATE and DELETE) and record times through `Memory`.
- **A2:**
  - `test_identities.py`, `test_placement.py`, `test_persistence.py`, `test_history.py`, `test_space.py`,
    `test_derive.py`, `test_questions.py`;
  - a kit, `tests/beliefs_kit.py`, that builds `Claim` lists as `observation.compile` would. Its rows follow §1.6
    exactly;
  - `test_derive.py` also bounds speed at the worlds' scale: one derive over 10,000 synthetic claims shaped like a world
    run (150 runs of about 65 claims, 60 things, 10 spaces). It asserts under 0.5 s, to catch blowups on a loaded
    machine. The target is at most 100 ms, and the measured time goes in A2's report. Missing the target means the
    worlds' budgets are at risk: report it.

The unit suite after phase 2 is `tests` plus `tests/eval`, at most 60 s with `-n auto`.

---

## 8. Lanes

### 8.1 `tests/test_architecture.py` (written by lane 0; edited only by E, in phase 3)

**Layers,** in order:

| Layer | Modules |
| --- | --- |
| record | `errors, stamps, ids, ledger, evidence, claims`, in that order |
| contract | `contract` |
| beliefs (open) | `identities, placement, persistence, history, space, derive, replies, questions`, **and any top-level module not named in another layer**. A2 may add modules here to stay under 500 lines |
| write | `observation, memory` |
| interface | `server, reference, cli, __init__` |

**What it asserts:**
- **Imports:**
  - a module imports, at module level, only modules of its own layer or an earlier one;
  - inside the record layer, only earlier modules of that layer;
  - inside the beliefs layer, the module-level import graph has no cycle.
- **Dependencies:**
  - the record layer uses only the standard library;
  - every top-level module uses only the standard library at module level;
  - `mcp` and `anyio` are imported inside `server` functions.
- **Size:** every module under `src/loci` (with `rglob`, which covers `eval` until E moves it) has fewer than 500
  lines.
- **The old core** is excluded by name through `OLD = frozenset({...})`, the §3.1 deletion list. Lane 0 needs this
  because the old core is still present when it lands. After A1's deletions the set excludes nothing, and E deletes
  it in phase 3.

#### Edge rules test (`tests/test_edge_rules.py`, lane 0)

- One test per §1.8 row, named `test_e1_...` to `test_e12_...`.
- Each test drives the public interface: `loci.open` and `Memory` methods, `loci_stdio` for E7, and
  `derive`/`questions` for the A2 rules.
- Each skips while its owner's code is absent:
  - `pytest.importorskip("loci.memory")`;
  - or `if getattr(loci.derive, "STUB", False): pytest.skip("A2 not merged")`.

### 8.2 The lanes

#### Lane 0: contracts (`rebuild/integration`, before the others, about 45 min)

- **Owns** (then they are frozen):
  - `src/loci/claims.py`, `src/loci/contract.py`;
  - `src/loci/derive.py` and `src/loci/questions.py` (stubs, handed to A2);
  - `e2e/loci_stdio.py`;
  - `tests/test_contract.py`, `tests/test_claims_read.py`, `tests/test_edge_rules.py`, and `tests/test_architecture.py`
    (rewritten; E edits it in phase 3).

  It also commits BUILD-PLAN.md.
- **Builds:** §1.2 to §1.4, §1.6, §1.8 (as tests) and §8.1, as code.
  - `contract.py`: `TOOLS` (name → description and schema), `tools(files)`, `core(files)`, `INSTALL`, `ERRORS`, and the
    constants `TEXT_MAX`, `JSON_MAX`, `LIMIT`, `LIMIT_MAX`, `MAX_DESCRIPTION`, `CORE_CAP`, `ATTACH_MAX_BYTES`.
  - `claims.py`: §1.6, with `new_handle` (E5).
  - The stubs, each with `STUB = True` at the top:
    - `derive.derive(claims, now, *, cut=False, evidence_names=None)` builds `Beliefs` with `handles` (subjects that
      are handles), names (the latest `loci.name`), casefolded `resolve`, singleton `group`s, `now`, and an `at(now)`
      that only replaces `now`;
    - `questions.answer` returns `("loci: beliefs are not built yet", {"form": "stub"})`;
    - `after_remember` returns `("", {"changes": [], "hints": [], "conflicts": []})`.
- **Checks:**
  - `uv run pytest tests/test_contract.py tests/test_claims_read.py tests/test_edge_rules.py tests/test_architecture.py -q`
    (the edge rules skip here, except E5's `claims` part);
  - the full unit suite (the old one is still present, and must stay green);
  - `uv run ruff check src tests e2e`.
- **Done when:** the checks are green and the commit is on `rebuild/integration`.

#### Lane A1: record, server, CLI and deletions (`rebuild/a1-record`)

- **Owns:**
  - `src/loci/{__init__,observation,memory,server,cli,reference}.py`;
  - the deletion of every file in §3.1;
  - `tests/{conftest,test_observation,test_memory,test_server,test_cli,test_record}.py`;
  - the deletion of the files in §3.2;
  - `pyproject.toml` and `uv.lock`;
  - `docs/reference.md` (regenerated).
- **Builds:** §1.1, §1.2 (validation, replies, server, attach with E1), §1.4 (the claim list in memory, E9), §1.5,
  §1.7, and its §1.8 rules (E1, E2, E5, E6, E7, E9, E10, E11).
- **`pyproject.toml`** (version 0.1.0; description "A plug-and-play spatio-temporal memory for agents, over MCP"):
  `dependencies = []`;
  `mcp = ["mcp>=2.2,<3"]`;
  `dev = [pytest, pytest-xdist, ruff, mcp, anyio, "numpy>=1.26", "pillow>=10", "scipy>=1.11"]` (numpy, pillow and scipy
  stay for `tests/eval` until E);
  `e2e = ["mujoco>=3.2", "mcp>=2.2,<3", "numpy>=1.26", "pillow>=10", "scipy>=1.11"]`;
  `vsi = ["av>=14"]`;
  `eval` is dropped. Then run `uv lock`.
- **Relies on:** lane 0's `claims`, `contract` and the stub signatures of `derive` and `questions` (§1.4). It never
  edits them.
- **Checks:**
  - `uv run pytest tests -q --ignore=tests/eval`. `tests/eval` is red on this branch until C, C2 and D merge; that is
    expected. The A1 rules of `test_edge_rules.py` must pass, and the A2 ones skip;
  - `uv run ruff check src tests`;
  - a manual smoke: `uv run loci serve <tmp>/p --files <tmp>/f` through `e2e/loci_stdio.py`: list the tools, remember,
    recall the brief.
- **Done when:**
  - the checks are green;
  - `uv run pytest --collect-only -q tests --ignore=tests/eval` collects with no error;
  - `loci describe --markdown` regenerates `docs/reference.md` with no diff.

#### Lane A2: beliefs (`rebuild/a2-beliefs`)

- **Owns:**
  - `src/loci/{identities,placement,persistence,history,space,replies}.py`;
  - the bodies of `src/loci/derive.py` and `src/loci/questions.py`;
  - `tests/{beliefs_kit,test_identities,test_placement,test_persistence,test_history,test_space,test_derive,test_questions}.py`.
- **Builds:** §2, all of it, the constants of §2.0 by name, and the recall forms, `data` shapes and text of §1.2.
- **Relies on:** `claims.Claim` and the §1.6 table (value shapes), and `contract` limits. It keeps the `Beliefs`
  interface of §1.4 exactly. It imports nothing outside the standard library, `claims`, `contract`, `stamps` and
  `errors`.
- **Checks:** `uv run pytest tests/test_identities.py tests/test_placement.py tests/test_persistence.py
  tests/test_history.py tests/test_space.py tests/test_derive.py tests/test_questions.py -q` and
  `uv run ruff check src tests`. The old core is still present on this branch, so the full unit suite also stays green:
  run it once at the end.
- **Done when:**
  - the checks are green, and every module is under 500 lines (A2 may split modules within the open beliefs layer,
    §8.1);
  - the A2 rules of `test_edge_rules.py` (E3, E4, E8, E12, and A2's part of E6, E10 and E11) pass once `STUB` is gone.
    Before A1 merges they skip where they need `Memory`;
  - the report gives derive's time on the 10,000-claim world-shaped set.

#### Lane B: worlds, scripted agent and plug test (`rebuild/b-worlds`)

- **Owns:**
  - `e2e/{worlds,world_agent,test_worlds,test_plug,conftest}.py`;
  - `e2e/README.md`, rewritten for the new suite;
  - the deletion of the files in §3.4's B list.
- **Keeps** `e2e/conftest.py`'s `sys.path` insertion of `e2e/`: C's field modules and tests import their siblings by
  bare name until E moves them.
- **Builds:** §7.2, §7.3, and §7.4's `test_worlds` and `test_plug`.
- **Relies on:** the contract (§1). It reads `contract` for the schemas, and `e2e/loci_stdio.py`.
- **Checks on its own branch** (the old core is still present):
  - pure tests marked `@pytest.mark.truth`: determinism of `build(w, s)`; schedules consistent (no thing in two places;
    every truth move has a stop before and after it); every observation the agent would write passes a structural check
    against `contract.TOOLS["remember"]` (a small validator for types, required keys and enums, written in
    `world_agent.py`; no new dependency);
  - `uv run ruff check e2e`.
- **Done when:**
  - after the phase-2 merges of A1 and A2, B rebases onto `rebuild/integration`;
  - B runs seed 1 of every world, calibrates the thresholds against the rule text, and freezes them (§7.4,
    "Calibration");
  - `uv run --extra e2e --extra dev pytest e2e/test_worlds.py e2e/test_plug.py -q -n 12` is green within the §7.4
    budgets.

  B reports the calibration, each run's remember and claim counts and time, and any miss on seed 2 with its numbers.

#### Lane C: the field loop (`rebuild/c-field`)

- **Owns:**
  - every file under `src/loci/eval/` and `tests/eval/` except C2's and D's (below);
  - `tests/fixtures/package-mini/`;
  - `e2e/field_*.py`, `e2e/world.py`, `e2e/field_arms/`;
  - `e2e/test_field_*.py`;
  - the deletions of §3.3 (C's lists) and §3.4 (C's lists);
  - `e2e/bench/`, except `stbench/` and `hosts/` (D) and `vsi/` (C2).
- **Builds:** §5 (all but the VSI paragraph), `test_field_loop.py` and `tests/eval/fake_loci.py`.
- **Relies on:** the contract (§1). It starts loci only as `[sys.executable, "-m", "loci.cli", "serve", …]` and imports
  nothing from `loci` except `loci.errors` and `loci.stamps`. It calls `field_scripted_blind.Blind` (C2) by the §8.3
  interface, lazily.
- **Checks on its own branch:**
  - `uv run pytest tests/eval -q --ignore-glob="*test_vsi_*" --ignore-glob="*test_stbench_*"` green;
  - `uv run --extra e2e --extra dev pytest e2e/test_field_sim.py e2e/test_field_scenes.py -q -n 12`;
  - the `none` and `context` parts of `test_field_loop.py` (marked to run without loci);
  - `uv run ruff check src tests e2e`.
- **Done when:**
  - after the merge, rebased, `test_field_loop.py` is green, and so is
    `uv run --extra e2e python -m loci.eval.field_bench run smoke --arms loci`;
  - `uv run pytest --collect-only -q tests e2e` collects with no error.

#### Lane C2: the VSI loop (`rebuild/c2-vsi`)

- **Owns:**
  - `src/loci/eval/{vsi_bench,vsi_data,vsi_package,vsi_report,vsi_score,vsi_subset,vsi_video,field_scripted_blind}.py`;
  - the deletion of `vsi_probe.py` and `vsi_t0.py`;
  - `tests/eval/test_vsi_*.py` (rewritten), with the deletion of `test_vsi_probe.py` and `test_vsi_t0.py`;
  - `tests/eval/vsi_fake_loci.py` (its own fake, until C's merges);
  - `e2e/test_vsi_loop.py` (new), `e2e/test_vsi_official_scoring.py`, and the deletion of `e2e/test_vsi_free.py`;
  - `e2e/bench/vsi/`.
- **Builds:** §5's VSI paragraph and `Blind`, and §7.4's `test_vsi_loop`.
- **Relies on:** §8.3's field interfaces (packet shape, `field_run` with arm names, `field_scripted.run`, `Blind`'s
  signature, `ReplaySim` without `perception`), and the contract.
- **Checks on its own branch:** `uv run pytest tests/eval/ -q -k vsi` for the modules that do not need C's new session.
  Tests that do are marked and run after the merge. Plus `uv run ruff check src tests e2e`.
- **Done when:** after C merges, rebased, `tests/eval/test_vsi_*.py` and `e2e/test_vsi_loop.py` are green (the latter
  where VSI data exists, and it must run once, not skip, on the test host), and `uv run pytest --collect-only -q tests
  e2e` collects with no error.

#### Lane D: SpatiotemporalBench and host config (`rebuild/d-stbench`)

- **Owns:**
  - `e2e/bench/stbench/**`;
  - `src/loci/eval/stbench_feed.py` (to delete) and `src/loci/eval/stbench_journal.py`;
  - `tests/eval/test_stbench_*.py`;
  - `e2e/test_stbench_plug.py`, `e2e/test_host_config.py`;
  - the deletions of `addons/` and `e2e/bench/hosts/`;
  - the benchmark worktree and branch of §6.
- **Builds:** §6, and §7.4's `test_stbench_plug` and `test_host_config`.
- **Relies on:** `contract.INSTALL` and `contract.core`, and `e2e/loci_stdio.py`.
- **Checks:** the benchmark tests of §6; `uv run pytest tests/eval/test_stbench_readers.py -q`; `uv run ruff check e2e`.
- **Done when:**
  - the benchmark branch is committed (not pushed);
  - after the merge, `test_host_config.py` is green, and `test_stbench_plug.py` has run for real, not skipped, at
    least once on the test host against the new benchmark worktree and a compatible release root, and passed;
  - the report names the data path used. If no compatible data exists, D says so; the lane is then not done, and the
    orchestrator decides.

#### Lane E: benchmarks move and docs (`rebuild/e-move-docs`, after phase 2)

- **Owns:** everything §4 moves, root `pyproject.toml` and `uv.lock` (§4), `benchmarks/**`, README.md, AGENTS.md,
  DESIGN.md, VISION.md, STORE.md, TESTING.md, FINDINGS.md, `docs/**` (except `reference.md`, which it only checks), and
  `tests/test_docs.py` (new).
- **Builds:** §4, plus these docs:
  - **README.md**, rewritten in about 80 lines:
    - what loci is (VISION §1, one paragraph);
    - install (`contract.INSTALL`, both lines);
    - the four tools, with a remember and recall example;
    - Python in 6 lines;
    - tests and benchmarks;
    - links: PLUG-AND-PLAY.md, docs/agents.md, docs/reference.md, benchmarks/README.md;
    - one line on the pre-18-October specs.
  - **docs/agents.md**, terse contracts:
    - when to remember and recall;
    - the observation fields with one example each;
    - frames, poses and headings (from `robots.md`);
    - the recall forms with their answers;
    - the dynamics guidance;
    - the belief rules in one line each, with the §2.0 constants;
    - error codes.
  - **AGENTS.md:**
    - commands: `loci serve PLACE`, `loci describe --markdown`, `loci_bench` modules, `ruff … benchmarks`;
    - the interface rule becomes "`attach` (evidence), `remember`/`forget` (claims), `recall` (beliefs), the same in
      Python, the CLI and MCP";
    - the producer rule is removed;
    - add "benchmarks talk to loci only through `loci serve`";
    - arms are `loci`, `none` and `context`, and "`none` must rank below `loci` or no claim stands". `loci-noread` and
      `loci-rule` are gone;
    - `e2e` is the acceptance bar.
  - **STORE.md:**
    - a status note under the title: §2-§11 describe the pre-18-October store; the current design is PLUG-AND-PLAY.md
      and BUILD-PLAN.md;
    - a §12 entry, "Plug-and-play rebuild (18 October 2026)", with one row for each decision in §9's "For STORE §12"
      list. Each row names the rule that decided it.
  - **VISION.md §4:** "Four tools mirror the layers: attach (evidence), remember and forget (claims), recall
    (beliefs)". The "Recall is cued" bullet is restated for `recall` and the brief.
  - **DESIGN.md:** the module map (§8.1's layers, one line per module) and the place folder.
  - **`tests/test_architecture.py`:** delete the `OLD` set, and extend the line limit to `benchmarks/loci_bench` (§4).
  - **TESTING.md:** the new unit and e2e lists with measured times, with removed tests listed as removed (one line,
    pointing to git).
  - **FINDINGS.md:** a log entry (the rebuild, the suite times, the given-up pixel sharpening, the threshold misses if
    any) and "Where things stand".
  - **`tests/test_docs.py`:** README holds both `contract.INSTALL` lines; `docs/reference.md` equals
    `reference.markdown()`; `docs/agents.md` names every recall form and every error code.
- **Checks:** §4's "done when", plus `uv run pytest tests/test_docs.py -q`.
- **Done when:** both suites are green, and `rg -n "loci\.eval|field_hook|memory_guide|mcp_server|loci\.place\b"` finds
  nothing outside FINDINGS.md, history docs and `e2e/bench/reports`.

### 8.3 Cross-lane contracts at a glance

| Contract | Defined in | Written by | Read by |
| --- | --- | --- | --- |
| Tool schemas, core, limits, `INSTALL`, `ERRORS` | §1.2, §1.3 | lane 0 (`contract.py`) | A1, A2 (limits), B, C and C2 (fake loci), D, E |
| Claim vocabulary, `Claim`, `read`, handles | §1.6 | lane 0 (`claims.py`) | A1 (compile), A2 (derive) |
| Edge rules and their tests | §1.8 | lane 0 (`test_edge_rules.py`) | A1, A2 (make them pass) |
| `Beliefs` and the `derive`, `answer` and `after_remember` signatures | §1.4 | lane 0 stubs, then A2 | A1 |
| `loci serve` argv and behaviour, `describe --core [--files]` | §1.5 | A1 | B, C, C2, D, E |
| `e2e/loci_stdio.py` | §7.1 | lane 0 | B, D, A1 (smoke) |
| Field packet shape; `field_run` plan and run with arm names; `field_scripted.run(run_dir, field_argv, loci_argv, arm, losses, writer)`; `ReplaySim(package)` without `perception` | §5 | C | C2 |
| `Blind(run_dir, scenario, arm, field, loci, tape, losses)` and `await play() -> {"steps", "calls", "forgets", "completed"}` | §5 | C2 | C (`field_scripted`, lazily, for `poseless` worlds) |
| `truth.jsonl` `seen` | §5 | C | C only |
| Benchmark SPEC with `prompt` optional | §6 | D (benchmark repo) | D |

### 8.4 Phase 2: integration steps (orchestrator)

1. Merge `rebuild/a2-beliefs`. Run `uv run pytest --collect-only -q tests e2e`, then `uv run pytest -q`.
2. Merge `rebuild/a1-record`, `rebuild/c-field`, `rebuild/c2-vsi` and `rebuild/d-stbench` back to back, running
   `uv run pytest --collect-only -q tests e2e` after each. Collection errors are expected only in `tests/eval`, and
   only before D.
3. After D, run `uv run pytest -q` (every §1.8 edge test must now pass, none skipped) and
   `uv run ruff check src tests e2e`. When they are red, send each failure to the owning lane as a repair message. Do
   not fix in place.
4. B rebases, calibrates on seed 1 (§7.4) and merges `rebuild/b-worlds`.
5. Run `uv run --extra e2e --extra dev pytest e2e -q -n 12 --durations=30`. Send failures to their owners, and repeat
   until green.
6. Lane E.
7. One independent Opus review of the whole diff since `pre-plug-and-play`: verified defects with file and line,
   against this plan and PLUG-AND-PLAY. Then one Sonnet repair pass, and the final timed e2e run. E's FINDINGS entry
   gets the final numbers; if the repair changes them, the orchestrator updates the entry.

---

## 9. Risks and open points

**Decided here:**

| Risk or open point | Decision |
| --- | --- |
| Name collisions between new and old modules (`things`, `timeline`, `recall`, `beliefs`) would make a lane's branch break the old suite and cause modify/delete conflicts | New names (`identities`, `history`, `questions`, `derive`). Every lane's branch stays green on its own, except A1's `tests/eval` until C, C2 and D merge |
| The ledger refuses a second evidence row with the same sha256, so re-attaching or citing an attached file would abort the write | Edge rule E1: a stored sha256 resolves to its existing id, with no new row |
| Deriving from scratch per call at the worlds' scale | `Memory` keeps the claim list in memory (E9); the worlds are sized to at most 144 remembers and under 10,000 claims; A2's bound is set at that scale. Per-thing incremental derivation is next if a measurement needs it |
| Old stores and the 168 copied T1 stores | Unreadable by the new core (`old_place`); the tag `pre-plug-and-play` reads them |
| Storing derived values (relative-to-absolute conversion, default sigma) would break "nothing derived is written" | Values are stored as said; placement resolves at derive time. A pose withdrawn by `forget` moves its relative positions with it |
| Doors and traffic lights listed as `transient` in PLUG-AND-PLAY's table | A door is `fixed`; its state has its own learned staleness (`TAU_STATE_S`). `transient` is for conditions that come and go (spills, weather, roadworks). In the tool description and in STORE §12 |
| A single `P_MISS` for point and area absences | Kept single (minimal); area looks may be weaker evidence. Revisit only with a worlds or field result |
| One-estimate excursions read as two moves | A one-look-back rule makes them outliers; a move and return seen once in between is lost (accepted) |
| Months of operation | Will need per-thing incremental derivation: a later task, measured by the worlds' claim count and derive time |
| Routes by hops, not metres | Accepted for this build; roads may want lengths later (open) |
| Union types in schemas | Kept only for times (`["string", "number"]`), which worked on both hosts before; `near` is always an object |
| Hooks and prompts | None in this build. They are host experiments after it (PLUG-AND-PLAY §10.7) |
| `tests/eval` red from the A1 merge until the D merge | Merge A1, C, C2 and D back to back; green is judged after D; `pytest --collect-only` at every merge |
| e2e thresholds that were guesses | B calibrates them once on seed 1 against the rule text, then freezes them; seed 2 confirms. After that, a miss goes to the orchestrator, who decides whether to fix a rule or change a threshold, with a FINDINGS entry. Never silently |
| Fewer moving parts (the review's simplifications, adopted) | No `export`; only the `position_outlier` conflict; only the relations `in`, `on`, `connects` and `blocks`; one relative position form; `test_host_config` parses and spawns, and runs no host CLI |
| The field benchmark's `tasks.json` was admitted under the old scripted agent | It must be re-admitted after the build (`field_bench admit`, free, about 8 min, phase 5) before any paid field run |
| Earlier SpatiotemporalBench loci rows (carry, sense, `memory.md`) | Not comparable with the serve-only arm; the README says so |

**For STORE §12** (lane E writes one row each, with the rule that decided it):

| Decision | Rule |
| --- | --- |
| The tool names are `remember`, `recall`, `forget` and `attach` (Dan, 18 October) | elegant: named for what an agent wants |
| Dynamics are the agent's call; `movable` is the default; doors and traffic lights are `fixed` with a changing state | simple |
| The pixel geometry, tracker, digest, presence by looks, trust, producers, toolbox, feed, pipe and hooks are deleted | simple; future-proof (the agent is the one writer) |
| Patterns by time of day are deferred; usual places by share are kept | simple, until the core works |
| `place.json` schema 2; schema-1 places refused | future-proof: no silent misreads |
| Values are stored as said; relative positions and lat/lon are resolved at derive time | the three-layer rule: nothing derived is written |
| `known_at` (record time) beside `as_of` (world time); `recorded_at` at full precision | future-proof: "what did I believe then" stays answerable |
| `different` undoes a merge or blocks a duplicate hint; the latest of same or different wins per pair | simple: one identity mechanism |
| Names are accepted as ids; an unknown name makes a new thing, and an unknown handle is refused | elegant: what loci prints is accepted back |
| `self` is the agent's body, not a thing: it has poses, regions and notes, never `seen` | simple |
| Evidence is deduplicated by content (E1) | the ledger's append-only rule |
| Spaces are region, `in` and `looked` targets; looks cover the `in` chain | simple: coverage needs no kind lists |
| Routes count hops | simple, for now |
| Benchmarks live in `loci_bench`, talk to loci only through `loci serve`, and have the arms `loci`, `none` and `context`. The `loci-noread` and `loci-rule` arms are dropped | future-proof: the boundary is the product's own interface |

**Open, for Dan:**
1. **The PyPI name.** "loci" is likely taken on PyPI, and the repository may be private. The install lines use the git
   URL; they need a public repository or a published name to work for others.
2. **Old root specs** (TIME-SPEC, VISION-SPEC, the INTERFACE-* files, and so on): prune them or move them to
   `docs/history/`, and the STORE §2-§11 rewrite. Both are left for Dan to decide.
3. **Routes by metres.**
4. **Patterns by time of day:** the next build, once the core works.
5. **Paid measurements** (PLUG-AND-PLAY §10.6): forced compaction on SpatiotemporalBench (Haiku xhigh first) and harder
   losses on VSI. They need Dan's go-ahead and the re-admitted field tasks.
