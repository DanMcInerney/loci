# loci: design

A place stores the robot’s evidence and the claims an agent makes about it. This guide follows a look from disk to a derived belief and lists the module that owns each step. [MCP tool reference](docs/reference.md)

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

`loci serve PLACE` makes PLACE when it is missing or empty. A folder with other content returns `not_a_place`. An unsupported older schema returns `old_place`. Every `remember` and `forget` call is one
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
things.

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

### The beliefs cache

`Memory` holds a `cache.Cache`: the in-force claims read once at open, with each committed run's claims appended, re-read only after a
`forget` and for a `known_at` question. It keeps the last four derived beliefs, keyed by the claims and the question's times; a question
without `as_of` re-evaluates the cached beliefs at the current time, so an idle robot's memory still decays. A write by another process
moves the ledger's tip, and the next call reads the record again.

## 4. Perception and benchmarks

The agent or a sensor model supplies each observation. Loci stores the evidence and derives beliefs from the recorded claims.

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

The [README](README.md) includes the tested installation commands for Claude Code and Codex.
