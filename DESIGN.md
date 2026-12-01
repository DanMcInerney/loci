# loci: design

The module map (as simplified on 7 November 2026), where a new feature plugs in, and the folder a place lives in. What loci is and is
not: [VISION.md](VISION.md). The interface and every contract: [LEDGER-AND-MENTAL-MAP.md](LEDGER-AND-MENTAL-MAP.md) (§3.1),
[PLUG-AND-PLAY.md](PLUG-AND-PLAY.md) and [BUILD-PLAN.md](BUILD-PLAN.md) (§2 belief rules). The rules that settle a design question, and
every decision: [STORE.md](STORE.md) §1 and §12. The design before 18 October 2026 (photos, pixel geometry, producers) is in git at the
tag `pre-plug-and-play`; STORE.md §2-§11 and the other root specs describe it.

Three rules settle every design question here: **future-proof, simple, elegant** (STORE, top).

---

## 1. The idea

An agent perceives through a robot's sensors and judges what matters to its task. It tells loci, through four MCP tools:
- `remember`: one look (its sensor files, time and the robot's pose, kept as evidence) and what the agent judges about it: things seen
  (with place, doubt, size, state, dynamics, relations), places looked at and found empty, identity decisions, a note;
- `recall`: questions about what loci believes, now or in the past;
- `view`: a look's files back as stored, with what was said about it; or, with `map=true`, the map drawn (three panels, one image);
- `forget`: withdraw what was wrong.

Whoever writes (the agent, or the robot's loop through its own `loci serve`) is attributed per run; loci keeps every judgement with its
time (the record), derives beliefs from it on demand (disposable), and answers fast. Three layers: **evidence** (kept forever) → **claims** (append-only, two time axes, attributed) → **beliefs**
(derived from the claims in force at a time, never stored).

## 2. The place folder

```
PLACE/
  place.json      {"format": "loci-place", "schema": 2}
  ledger.sqlite   the record: evidence, runs, looks, claims. Triggers refuse every UPDATE and DELETE
  evidence/ab/cd/<sha256>.<ext>    sensor files, by content
```

`loci serve PLACE` makes PLACE when it is missing or empty. A folder with other content is `not_a_place`; a place made before 18 October
2026 (`schema` 1) is `old_place` and opens only with the `pre-plug-and-play` tag. Every `remember` and `forget` call is one
run (the observation id `r-...`): all of its rows commit together or none do. A file whose bytes are already stored keeps its evidence
id; the ledger refuses a second row for it.

## 3. Modules (`src/loci`)

One concept per module, one owner per concept, each under 500 lines. `tests/test_architecture.py` enforces the layers: a module imports,
at module level, only modules of its own layer or an earlier one; the record layer imports only earlier record modules; the beliefs
layer has no import cycle; everything uses only the standard library at module level (`mcp` and `anyio` are imported inside
`server`).

| Layer | Module | The one concept it owns |
| --- | --- | --- |
| record | `errors` | `LociError(code, message, where, allowed)` and `join(where, key)` |
| | `stamps` | one UTC time format; world times need a zone; record times only go forward |
| | `ids` | time-ordered ids (`c-`, `r-`), content ids for evidence (`e-`) |
| | `ledger` | the SQLite record: schema, append-only triggers, reads, the `Writer`, `latest_recorded` and `first_started` |
| | `evidence` | files stored by content under `evidence/`, and held to their hash (`read` for `view`, `check` for `loci check`) |
| | `claims` | the claim vocabulary: `ATTRIBUTES`, handles, `SELF`, `RECORDED`, `DYNAMICS`; the frame and name vocabulary (`MAP`, `WGS84`, `VIEW`, `NAME`); `POSITION_FORMS` and `forms_in`; the claims in force (with `known_at`); `standing` |
| contract | `contract` | tool schemas and texts, the core texts, limits, install lines, the error table; the tables beside the schemas: `RECALL_FORMS`, `VIEW_FORMS`, `REMEMBER_FIELDS` (with `NEW_LOOK`, `AGAIN`, `RECORDING` derived) and `SCHEMA_REFUSAL` |
| | `validation` | the one type check of every tool's arguments against its `contract` schema (`check`, `validate`, `describe`) |
| beliefs: frames | `looks` | the look data types (`Look`, `LookFile`, `BodyPose`, `Sensor`, `Setup`, `View`, `Join`) and the `Looks` index |
| | `poses` | building `Looks` from look rows and pose, mount and setup claims: pose chains, geo poses through the join, setup, views |
| | `wgs84`, `worldtime`, `locate` | the map to wgs84 fit; the record's world clock; `Geo`, a position claim as an estimate in a frame |
| beliefs: things | `identities` | which handles are one thing, names and kinds, `tokens`, `IDENTITY`, `unknown_thing` and `handle_shaped` |
| | `placement` | tracks: fusion by precision, moves, mobile tracks, sizes and yaw fusion (`box`) |
| | `geometry` | bodies and cones: rotation, `Box`, gaps, `contains`, `reaches` |
| | `persistence`, `history` | `p_present`, absences, stills, `gone`, state since, conflicts; segments, events, first and last seen, usual places |
| | `space`, `cones` | spaces, containment (through `geometry.contains`), coverage and staleness, routes, self; what a look's cones hold, and which notes belong to a thing (`notes_of`) |
| | `hints`, `words` | `possible_same` duplicate hints, by kind or by overlap; what memory holds, for a search that found nothing or only part of its words (`words.inventory`) |
| | `derive` | `derive(claims, now, *, cut, evidence, looks) -> Beliefs`; `Beliefs`, `Core`, `Beliefs.memo` |
| | `cache` | the record as last read and the `Beliefs` derived from it, keyed by the question's times; follows the tip; lands a write |
| beliefs: answers | `asking` | how a recall question is read once: its form, filters, durations, the `target` of `near` (a thing, a point or `self`, the robot's latest pose), `matching` the words of `what` (the best matches when none holds all) |
| | `questions` | `answer(b, question) -> (text, data)` and `ANSWERS`, the recall-form registry; the thing-list forms |
| | `measure` | the `distance` and `looks` forms |
| | `brief`, `replies` | the brief (it ends with the `Map:` line when anything is placed in `map`) and the recheck list; numbers, times, the `data` shapes and the lines of text (`listing`, `you`) |
| | `remembered` | `Remembered` and `remembered(b, r)`: the reply to one `remember`, with the look note after a context marker (`began`, `Context`: the note's session state, derived and never written) |
| | `view` | the view tool's forms: `form_of` reads which one a call asks for (`contract.VIEW_FORMS`); the look form, the files and the legend (also recall's answer to an `id` that names a look: `asked_look`, no images) |
| | `picture` | the map picture: `draw(b, near, radius_m)`, three orthographic panels in one PNG, its text and its data; what it leaves out is counted and named |
| | `picture_frame` | the map picture's centre and its axes, the three panels and where a point lands in each, things and spaces as shapes in those axes |
| | `picture_paint` | the map picture's painting: the layers on the canvas (ground, grid, track, pose, view, things, gone things) and the labels that keep clear of every mark |
| | `raster` | pixels and PNG for the picture: `Canvas` (rect, line, polygon, circle, text, clip), a 5x9 font, `png()`; standard library, imports nothing from loci |
| | `scene`, `explore_data` | the explorer's 3D scene (its coverage, free space and track thinning are also what `picture` draws; the grid spacing is the explorer's alone); the explorer's JSON |
| write | `canonical` | the canonical form of a call: the variants with one reading rewritten, each named in a note |
| | `annotate`, `capture` | what a call says about things (seen, free, not_seen, same, different, note, region) as claim rows; what it says about the look (files, sensor, time, pose, mounts, setup) as rows |
| | `observation` | compiling one `remember` into its look and claim rows (`compile`), no math: values are stored as said |
| | `withdraw` | which in-force claims a `forget` withdraws, and the recorded role's "only its own annotations" |
| | `place` | what makes a folder a place, and making one safely when two processes start at once |
| | `memory` | one place, opened: the four tools, one run per call, all or nothing |
| interface | `server` | the MCP server over stdio |
| | `hooks` | what loci answers a host's lifecycle hooks (the `hook` tool no client is listed) and the settings that ask it |
| | `reference` | `loci describe`: the generated reference (`docs/reference.md`) |
| | `cli` | `serve`, `create`, `remember`, `recall`, `view` (images to `--out DIR`), `forget`, `explore`, `describe` |
| | `explore` | the read-only 3D explorer over HTTP (`loci explore`; its page is `explorer/`) |
| | `__init__` | `loci.open`, `loci.create`, `Memory`, `Reply` |

The beliefs layer is open: a module named in no other layer joins it. Inside it the direction is **frames, then things, then
answers**: `looks`, `poses`, `wgs84` and `worldtime` do not import `identities`, `space`, `persistence` or any answer module, and the
things modules do not import answers. `geometry` is a leaf both sides use. One exception stands today: `locate` (a position claim as
an estimate in a frame) takes the types `Est` and `Pose` and the default sigmas from `placement`, so frames are not yet free of
things; moving those types to a leaf closes it. The architecture test does not enforce the direction; add that when a change breaks
it. What it keeps open is a recorded ledger with the claims layer behind a serve option (decision D in
[AFTER-THE-KILL-RULE.md](AFTER-THE-KILL-RULE.md) §6, pending in [HANDOFF.md](HANDOFF.md)): the frames (looks, poses, `view`,
`recall looks`) would stand without the things.

Time is not a layer: record time (when loci wrote a row) belongs to `stamps` and `ledger`; world time (when the agent says it was) to
`worldtime` and the looks.

### Narrow interfaces

These names and signatures are what the rest of the code, the tests and the benchmarks lean on:
- `derive.derive(claims, now, *, cut=False, evidence=None, looks=None) -> Beliefs` and `questions.answer(b, question) -> (text, data)`
  are the beliefs seam: `tests/beliefs_kit.py` drives them, and every belief-law unit test reaches beliefs through it, so an internal
  move changes at most the kit.
- `Memory.remember`, `recall`, `view`, `forget` (each takes an arguments dict or fields and returns a `Reply`), `Memory.open`,
  `create`, `open_readonly`, `Memory.beliefs`, and `loci.open` / `loci.create`.
- `contract.tools(recorded)`, `contract.core(recorded)`, `contract.wire`, `contract.META`, `contract.TOOLS`, `contract.RECALL`,
  `contract.REMEMBER` and `contract.LIMIT`: the benchmarks, the analysis scripts and e2e import them.
- `claims.is_handle`, `claims.new_handle`, `claims.DYNAMICS`; `identities.build`, `identities.tokens`.
- A recall question is checked once, by the schema (`contract.RECALL`); only `Memory.recall` calls `questions.answer` in production (the
  explorer's search goes through it), and any new caller validates first.

### Where a new feature plugs in

Each of these touches one or two files. Rows marked built are the 7-8 November 2026 first slice of LONG-MISSION-MEMORY.md (its status
section says what was built, deferred and dropped); the rest are directions, not settled design.

| A new... | Plugs into | Why that is all |
| --- | --- | --- |
| recall form | `contract.py` (a schema property, a `RECALL_FORMS` row, the recall text) and the module that answers it (one `questions.ANSWERS` row) | the schema is the one type check and the table beside it says which filters the form takes; a contract test checks that schema, table and registry name the same forms |
| remember field / claim kind | `claims.py` (`ATTRIBUTES`), `contract.py` (the schema node, a `REMEMBER_FIELDS` row and its line in the text), `annotate.py` (or `capture.py` for the look itself: its rows), and the module that reads it | one vocabulary, one compile path; `validation.py` checks any schema node, and the empty-call rule, the recorded role's schema and the loop's refusal all read the `REMEMBER_FIELDS` row |
| part of the reply to a `remember` (a memory note riding the loop's reply) | `remembered.py`; `contract.py` only if the documented reply shape changes | the reply's input and its wording are one module. **Built:** the look note (`_memory_here`, after a context marker); its session state is `Context`, held by `memory.py` beside `_told` |
| re-orientation after a context restart | `claims.py` (an attribute) and `contract.py`; read by `brief.py` | the brief is the one "re-orient me" answer. **Built:** the marker (`remember.context`, `loci.context` on `self`, its `recorded_at` the cursor), the look note that reads it, and the brief's `Map:` line; "changed since your context began" in the brief was dropped (FINDINGS: pushing the bearings after a compaction added nothing measurable) |
| picture of the map (top-down, heading up; two times; memory drawn into a stored frame) | **Built (top-down, heading up, the three axis views, one past time):** `picture.py` and `picture_frame.py` in the answers layer, `raster.py` (standard library only: a PNG writer and a 5x7 font, so no image dependency), `contract.VIEW_FORMS` with `Memory.view` dispatching on it (`view.form_of`), `scene.free` made public. **Next:** two times (`as_of` as a pair, moved/new/gone marks from `core.events`) in `picture.py`; memory drawn into a stored frame needs a JPEG decoder (an optional dependency, imported inside its function as `mcp` is in `server`) and ends `view.py`'s "loci never decodes, resizes or reads pixels", so it waits for a run that shows the map used (LMM-PLAN §6.3); `cones.py` for projecting boxes into a look's view | `Reply.images` already reached the MCP reply of any tool, so `server.py` did not change, and recall's `(text, data)` answers stay image-free. The AGENTS.md rule "the agent gets no render of the map" is revised (STORE.md §12, 7-8 November 2026) |
| area, boundary or passage (a room, a street, a tree line, a doorway) | `contract.py` and `annotate.py` only for a new field (`form`, `joins`); `space.py`'s `extent_of`, so that an area with no stated size takes its extent from its members (the things and poses `in` it); a non-box body in `geometry.py` (their hull padded by doubt) that `contains` accepts | an area is a thing (handle, names, timeline: no second kind of subject), and membership is the `loci.in` relation that already exists, on things and on the robot (LONG-MISSION-MEMORY §4.4-4.5: membership, not drawing). Containment asks only `geometry.contains`; `space.py` already owns spaces, routes and `connects`. `extent_of` and `contains` are typed to `Box` today: widen them to a body type when the first derived extent lands. **First slice (7-8 November 2026):** no code. Areas without a sighting, the robot's `in` between records and absence already stand in `space.py` and `annotate.py`; `form` and extents read from members were dropped (no reader; room size is not read from things, MEMORY-INTERFACE §10; LMM-PLAN §1); a space the agent sized (`seen` with `at` and `size_m`) is drawn as its box by `picture.py` |
| role (a third kind of writer) | a `contract.Role` table replacing the `recorded` bool, and `cli.py` and `server.py` for its option | the bool is threaded through `contract`, `observation`, `withdraw`, `remembered` and `reference`; it stays a bool until a third role exists |
| producer | nothing in loci: a producer is any MCP client of `loci serve --producer NAME`; the loop already is one | every run records its `producer` |
| host | `benchmarks/loci_bench/<host>.py` talking to `loci serve` over stdio | `benchmarks/tests/test_boundary.py` |
| explorer view | `explore_data.py` (JSON, from `Beliefs` and the ledger's methods, never raw SQL) and `explorer/*.js` | the explorer is read-only and derives per request |

### The beliefs cache

`Memory` holds a `cache.Cache`: the in-force claims read once at open, with each committed run's claims appended, re-read only after a
`forget` and for a `known_at` question. It keeps the last four derived beliefs, keyed by the claims and the question's times; a question
without `as_of` re-evaluates the cached beliefs at the current time, so an idle robot's memory still decays. A write by another process
moves the ledger's tip, and the next call reads the record again.

## 4. What is not in loci

Sensor processing, perception, planning and control. The pixel geometry (cameras, projection, ground, floor), the geometric tracker,
the digest, presence by looks, trust, producers, the toolbox, the feed and pipe, and the hooks were deleted on 18 October 2026 (STORE
§12). A depth, pose or detection model is a separate tool; the agent reads its output and writes its own estimate.

Benchmarks are a separate package, `benchmarks/loci_bench` (a uv workspace member), that talks to loci only through `loci serve`:

- the field loop: a robot I/O server with two tools (`step`, `report`) and, in the `loci` arm, loci attached beside it as a second MCP
  server; a MuJoCo simulator, a scripted agent and graders; arms `loci`, `none`, `context`;
- the VSI-Bench loop, which replays a video as a pose-free sensor stream through the same loop;
- SpatiotemporalBench's readers and its serve-only `--memory` SPEC.

`benchmarks/tests/test_boundary.py` checks that nothing in `loci_bench` imports `loci` and nothing in `src/loci` imports `loci_bench`.
See [benchmarks/README.md](benchmarks/README.md).

## 5. Dependencies and packaging

`loci` has no dependencies; `loci[mcp]` adds the MCP Python SDK for `serve`. The repository is a uv workspace: the root package `loci`
and `benchmarks` (`loci-bench`: numpy, pillow, scipy, mcp; extras `sim` for MuJoCo and `vsi` for PyAV). The root extras `dev`, `e2e`
and `vsi` pull them in for tests and benchmark runs.

Install lines for Claude Code and Codex are `contract.INSTALL`, repeated in the README and checked by `e2e/test_host_config.py`. The
PyPI name is open (BUILD-PLAN §9); the lines use the git URL until it is settled.
