# Rerun: what loci should learn from it

Researched 2026-09-24 against Rerun **0.38.1** (released 2026-09-17) and Rerun's `main` at commit
[`cd8bfad`](https://github.com/rerun-io/rerun/tree/cd8bfad0249822d6394b179020c4bf5259c18448) (2026-09-24). Source links
below are permalinks to that commit.
loci was read in the loci repository (clean tree). Every loci gap below was confirmed in code, and the key ones in a
live probe (§3.1).

**Bottom line.** Rerun's data model is two named query primitives over one index: **latest-at** (the value in force at a
time, per component, ties broken by write order, cleared by tombstones) and **range** (everything in a window, plus a
separate latest-at "bootstrap" for the state at the window's start). It has a **table-over-time** query that samples
many streams at chosen index values and forward-fills them. loci has range-shaped queries but **no world-time latest-at**:
`at` and `measure` take no time, and for a moving thing they silently use its latest sighting. In a probe, `measure`
reported a car and a bus as 12.2 m apart (95% 11.8–12.7) from sightings **599 s apart**. It did this even though `changes()`
in the same store says the car is **gone**, and it silently accepted an `at=` argument it does not support. Adopt
latest-at and a sampled `series` query, with loci's own additions: the age of each value, doubt that grows with age,
and absence acting as a tombstone. Do not adopt entity paths, multiple unrelated timelines, Arrow/DataFusion, or Rerun as a
dependency.

---

## 1. The system in brief

- **What**: an SDK (Python, Rust, C++) that logs multimodal robot data as typed components on entity paths over one or
  more timelines. Also a native and web viewer holding an in-memory **chunk store**, an open-source **catalog server**
  (datasets → segments → layers) queried from Python through DataFusion, and the commercial **Rerun Hub**
  ([how Rerun works](https://rerun.io/docs/concepts/how-does-rerun-work)).
- **Maturity**: still 0.x after four years (repo created 2022-04; 0.38.1 on 2026-09-17; ~11.5k stars). The APIs churn
  with nearly every minor release. 0.28 removed the pose components and made `Transform3D` transactional. 0.29 removed
  `rerun.dataframe` (`RecordingView`, `QueryExpression` in Python). 0.32 deprecated `rerun.recording` and renamed
  `rrd compact`→`optimize`. 0.38 moved the chunk API out of `experimental`
  ([migration guides](https://github.com/rerun-io/rerun/tree/cd8bfad0249822d6394b179020c4bf5259c18448/docs/content/reference/migration)).
- **Licence**: MIT OR Apache-2.0 (`LICENSE-MIT`, `LICENSE-APACHE` in the repo root).
- **Weight**: the `rerun-sdk` 0.38.1 wheels are 145–168 MB. They require `pyarrow>=18`, `numpy>=2` and `psutil`, and
  queries need the `catalog` extra (`datafusion==54.0.0`, pandas) ([PyPI JSON](https://pypi.org/pypi/rerun-sdk/json)).
  There have been no Intel-macOS wheels since 0.27
  ([migration 0.27](https://github.com/rerun-io/rerun/blob/cd8bfad0249822d6394b179020c4bf5259c18448/docs/content/reference/migration/migration-0-27.md)).
- **Users**: robotics teams for logging and debugging. LeRobot conversion is a first-class importer (`skills/rerun-lerobot`).
  It is aimed at human viewing and dataset/ML pipelines. Since September 2026 it has had an agent-facing MCP server that
  **drives the viewer UI and deliberately does not read data** ([viewer MCP](https://rerun.io/docs/reference/viewer/mcp)).
---

## 2. Patterns and techniques

### 2.1 One index: (time on a timeline, RowId)

- Every row carries a **RowId**, a 128-bit TUID: 64-bit approximate nanoseconds since the epoch plus a per-thread
  counter that starts random and increments. It sorts in creation order
  ([`re_tuid`](https://github.com/rerun-io/rerun/blob/cd8bfad0249822d6394b179020c4bf5259c18448/crates/utils/re_tuid/src/lib.rs)).
- The data index of a row on a timeline is the pair `(TimeInt, RowId)`. Ties at the same time are broken by RowId:
  "Queries (both latest-at & range semantics) will defer to `RowId` order as a tie-breaker when looking at several rows
  worth of data that rest at the exact same timestamp"
  ([`row_id.rs` L26-L41](https://github.com/rerun-io/rerun/blob/cd8bfad0249822d6394b179020c4bf5259c18448/crates/store/re_types_core/src/row_id.rs#L26-L41)).
  Re-logging a value at the same time is therefore Rerun's only way to correct one: the later write wins in latest-at,
  and a range query returns both.
- **Out-of-order ingestion** is normal. Chunks may overlap in time. The store answers at the chunk level ("oblivious to
  the data therein") and returns every chunk that might hold the answer, and the query layer picks the maximum
  `(time, RowId)` ([`query.rs` L892-L905](https://github.com/rerun-io/rerun/blob/cd8bfad0249822d6394b179020c4bf5259c18448/crates/store/re_chunk_store/src/query.rs#L892-L905)).
  Range caches sort unsorted chunks by the timeline on first use
  ([`re_query/range.rs`](https://github.com/rerun-io/rerun/blob/cd8bfad0249822d6394b179020c4bf5259c18448/crates/store_app/re_query/src/range.rs)).
  Garbage collection drops chunks in RowId order (the logger's wall-clock order), so "inserting data far into the past or
  into the future" needs care (`row_id.rs` L43-L49).
- **Static** rows have `TimeInt::STATIC`. They "belong to all timelines (existing ones, and ones not yet created)" and
  **shadow** temporal data of the same component on the same entity
  ([timelines](https://rerun.io/docs/concepts/logging-and-ingestion/timelines),
  [static](https://rerun.io/docs/concepts/logging-and-ingestion/static)). In code, static always compares greater than
  temporal, and between two statics the RowId decides
  ([`latest_at.rs` L26-L35](https://github.com/rerun-io/rerun/blob/cd8bfad0249822d6394b179020c4bf5259c18448/crates/store_app/re_query/src/latest_at.rs#L26-L35)).
  The viewer keeps only the last static value. The `.rrd` keeps every write until `rerun rrd optimize`.

### 2.2 Latest-at

- **Semantics**: for one entity and each requested component, return the row with the greatest `(time, RowId)` whose
  time is ≤ the query time on the query's timeline. The bound is inclusive: the query layer takes the max over
  `chunk.latest_at(query)`
  ([`latest_at.rs` L744-L753](https://github.com/rerun-io/rerun/blob/cd8bfad0249822d6394b179020c4bf5259c18448/crates/store_app/re_query/src/latest_at.rs#L744-L753)).
  Components are resolved **independently**, so an entity's state is assembled from components logged at different
  times ("partial updates": [latest-at](https://rerun.io/docs/concepts/logging-and-ingestion/latest-at)).
  `Transform3D` is the exception: since 0.28, logging it "fully reset[s]" the relation
  ([Transform3D](https://rerun.io/docs/reference/types/archetypes/transform3d)).
- **Results carry their own index**. `LatestAtResults` has `min_index`/`max_index` ("the index of the most recent row in
  all the results"), and each component's row keeps its `(time, RowId)` (`latest_at.rs` L264-L272). A caller always
  knows *when* each value it got is from.
- **Latest-all**: every row at exactly the latest time, for when many values share one timestamp
  ([`latest_all.rs` L222-L231](https://github.com/rerun-io/rerun/blob/cd8bfad0249822d6394b179020c4bf5259c18448/crates/store_app/re_query/src/latest_all.rs#L222-L231)).
- **No staleness bound and no interpolation.** Rerun's own agent skill states: "Latest-at reconciles multi-rate streams at
  query time by holding each component's last sample (no interpolation)"
  ([`skills/rerun-data-model`](https://github.com/rerun-io/rerun/blob/cd8bfad0249822d6394b179020c4bf5259c18448/skills/rerun-data-model/SKILL.md)).
  The other skill warns agents that fill-latest-at means "ever emitted before T, not emitted in [start, T]"
  ([`skills/rerun-catalog-queries`](https://github.com/rerun-io/rerun/blob/cd8bfad0249822d6394b179020c4bf5259c18448/skills/rerun-catalog-queries/SKILL.md)).
  Interpolation exists only as plot styling (`InterpolationMode` on `SeriesLines`: linear or step;
  [PR #12657](https://github.com/rerun-io/rerun/pull/12657)).

### 2.3 Range, and bootstrapping

- **Semantics**: `RangeQuery(timeline, [min, max])` returns, per component, the rows with `min ≤ time ≤ max`, sorted by
  time then RowId ([`re_chunk/range.rs` L211-L290](https://github.com/rerun-io/rerun/blob/cd8bfad0249822d6394b179020c4bf5259c18448/crates/store/re_chunk/src/range.rs#L211-L290)).
  Static data in a range acts as a latest-at: it "overrides everything". The type's doc comment still says "plus the
  latest one before the start of the interval… all data is considered alive until the next logging to the same component
  path" (L9-L14), but the implementation does **not** add that row.
- **Bootstrapping is the caller's job**. A view that needs the state already in force when the window opens runs a
  separate latest-at at `range.min` and merges it ("A state active at the left edge is part of the lane, so we have to
  bootstrap the state with a latest-at query":
  [`re_view_state_timeline/visualizer.rs` L500-L524](https://github.com/rerun-io/rerun/blob/cd8bfad0249822d6394b179020c4bf5259c18448/crates/views/re_view_state_timeline/src/visualizer.rs#L500-L524)).
  Clears are collected the same way
  ([`re_view/clears.rs` L1-L49](https://github.com/rerun-io/rerun/blob/cd8bfad0249822d6394b179020c4bf5259c18448/crates/viewer_support/re_view/src/clears.rs#L1-L49)).
- **Extended bounds**: `include_extended_bounds=true` adds one sample on each side of the window, even across
  non-contiguous times and chunks, "so the last phase knows where it ends" (`re_chunk/range.rs` L35-L59).

### 2.4 Clear: how "gone" is represented

- **Mechanism**: `rr.Clear(recursive=False|True)` logs a `ClearIsRecursive` component, a tombstone, at a time on a path.
  At **query time**, latest-at walks from the entity up through its ancestors. It takes the greatest index of a clear on
  the entity itself (any clear) or on an ancestor (only if recursive). It drops every component whose index is not
  strictly greater than that clear's index
  ([`latest_at.rs` L67-L200](https://github.com/rerun-io/rerun/blob/cd8bfad0249822d6394b179020c4bf5259c18448/crates/store_app/re_query/src/latest_at.rs#L67-L200)).
  At the same time, the RowId decides: data logged after the clear survives.
- **What "gone" looks like**: the component is simply absent from the latest-at result. Range queries "still return all
  components" from before the clear. Only scalar plots use clears to draw gaps
  ([Clear](https://rerun.io/docs/reference/types/archetypes/clear)). The dataframe API applies clears but "do[es] not
  expose the actual tombstones to end-users, only their _effect_"
  ([`re_dataframe/query.rs` L978](https://github.com/rerun-io/rerun/blob/cd8bfad0249822d6394b179020c4bf5259c18448/crates/store_app/re_dataframe/src/query.rs#L978)).
  A clear carries no reason, no evidence and no probability.
- **No spans**: "Rerun does **not yet support** associating logged data with spans like `(from_timepoint, to_timepoint)`";
  the workaround is to log a Clear at the end time
  ([clears how-to](https://rerun.io/docs/howto/logging-and-ingestion/clears)). Spans have been an open issue since January 2024
  ([#4631](https://github.com/rerun-io/rerun/issues/4631)).

### 2.5 Timelines

- A row may carry many timelines at once. `log_time` (a timestamp of the log call) is automatic by default, and
  `log_tick` (a sequence) is opt-in. User timelines are set with `rr.set_time(...)`. There are three index kinds, all
  `i64`: sequence, timestamp (ns since epoch) and duration (ns)
  ([timelines](https://rerun.io/docs/concepts/logging-and-ingestion/timelines)). `send_columns`/`send_chunks` add no
  automatic timelines.
- **Timelines are unrelated to each other.** There is no clock-offset model. When the dataframe stitches cells from
  different rows into one output row, it reports for each non-queried timeline "the maximum value… within the returned
  set of cells" and admits the cells may disagree
  ([`re_dataframe/query.rs` L1625-L1695](https://github.com/rerun-io/rerun/blob/cd8bfad0249822d6394b179020c4bf5259c18448/crates/store_app/re_dataframe/src/query.rs#L1625-L1695)).
- **Record time**: `log_time` resembles loci's `recorded_at`, but no query combines "as logged by R" with "latest-at
  sensor time t". The reader has one `index` for row generation and fill. Filtering on a second index column happens in
  DataFusion *after* the fill. So Rerun is not bitemporal (**inferred from the API's shape; not stated in the docs**).

### 2.6 The dataframe query: a table over time

- **Engine contract** (`QueryExpression`,
  [`re_chunk_store/dataframe.rs` L136-L244](https://github.com/rerun-io/rerun/blob/cd8bfad0249822d6394b179020c4bf5259c18448/crates/store/re_chunk_store/src/dataframe.rs#L136-L244)):
  - `view_contents`: which entities and components.
  - `filtered_index`: the timeline that generates rows. `None` means static only, giving one row.
  - `filtered_index_range` or `filtered_index_values`.
  - `using_index_values`: "one row per sampled index value, regardless of whether data existed". It overrides the other
    two.
  - `filtered_is_not_null`: keep only rows where one column has data.
  - `sparse_fill_strategy`: `None` or `LatestAtGlobal`.
  - `include_semantically_empty_columns`, `include_tombstone_columns`, `include_static_columns`, `selection`.
- **Row rule**: "A row is produced for each distinct index (or timeline) value for which there is at least one value in
  the filtered content". For example, `/camera` at [1,2,3] and `/lidar` at [2,4] give rows [1,2,3,4], with nulls unless
  filled. Static data "cannot, by itself, generate rows" and appears in every generated row. Latest-at never crosses a
  segment boundary ([dataframe queries](https://rerun.io/docs/concepts/query-and-transform/dataframe-queries)).
  Repeated timestamps in one column are "latest-deduped" (highest RowId).
- **Fill**: `LatestAtGlobal` runs a plain latest-at for every null cell. It deliberately does not bootstrap once at the
  range start, because that "would effectively close the door to efficient pagination forever"
  (`re_dataframe/query.rs` L1571-L1622).
- **Python today (0.29+)**: `rr.server.Server(datasets={...})` → `client().get_dataset(...)` →
  `.filter_contents("/points/**")` / `.filter_segments(...)` →
  `.reader(index=, using_index_values=, fill_latest_at=, include_semantically_empty_columns=, include_tombstone_columns=)`.
  This returns a lazy DataFusion DataFrame
  ([catalog API](https://ref.rerun.io/docs/python/stable/catalog/),
  [snippet](https://github.com/rerun-io/rerun/blob/cd8bfad0249822d6394b179020c4bf5259c18448/docs/snippets/all/concepts/query-and-transform/dataframe_query_example.py)).
  Columns are named `entity:Archetype:field`, for example `/data:Scalars:scalars`. Values come back as list arrays and
  must be indexed `[0]`.
- **Rerun's own warnings to agents** (`skills/rerun-catalog-queries`):
  - fill-latest-at is "great for resampling, not for presence".
  - "Field access on a null struct returns `0.0`, not null".
  - Entities are columns, not rows, and "there is **no** `rerun_entity_path` row attribute".

### 2.7 Entity paths, archetypes and component descriptors

- **Paths**: `/`-separated, "each entity is a folder, and a component is a file". The hierarchy drives transforms,
  annotation-context lookup, blueprint inclusion and recursive clears. `__` prefixes are reserved
  ([entity path](https://rerun.io/docs/concepts/logging-and-ingestion/entity-path)). Filters are globs with exclusions:
  `"/points/**"`, `"-/points/debug/**"`. An entity with no components "exists as pure identity through its entity path"
  ([entity-component](https://rerun.io/docs/concepts/logging-and-ingestion/entity-component)). **Identity is the path the
  logger chose.** Nothing in Rerun decides that two paths are one thing.
- **Descriptors**: every column is described by `ComponentDescriptor{archetype: Option, component: "Points3D:positions",
  component_type: Option}`. The `component` identifier is unique per entity
  ([`component_descriptor.rs` L5-L39](https://github.com/rerun-io/rerun/blob/cd8bfad0249822d6394b179020c4bf5259c18448/crates/store/re_types_core/src/component_descriptor.rs#L5-L39)).
  Custom data goes in `AnyValues`/`DynamicArchetype`, and schema-on-read unions everything
  ([catalog model](https://rerun.io/docs/concepts/query-and-transform/catalog-object-model)).
- **Rerun's modelling rule**: "New entity if it has its own spatial frame…, its own annotation context, or should be
  shown/cleared/shared independently". "Base = faithful conversion of the raw streams, nothing computed. Layer = anything
  derived… Keep them separate" (`skills/rerun-data-model`).

### 2.8 Transforms and frames

- **Implicit frames**: every entity has a frame, `tf#/<path>` by default, with an identity relation to its parent unless
  a `Transform3D` says otherwise. The graph must form a **forest**
  ([`re_tf/lib.rs` L18-L30](https://github.com/rerun-io/rerun/blob/cd8bfad0249822d6394b179020c4bf5259c18448/crates/store_app/re_tf/src/lib.rs#L18-L30)).
- **Named frames** (the `CoordinateFrame` archetype; `Transform3D(child_frame=, parent_frame=, relation=)`) decouple
  frames from paths, allow topology to change over time, and follow tf2's rule of one parent per frame at any moment.
  "Once a Transform3D (or Pinhole) relating two frames has been logged to an entity, this particular relation may no
  longer be logged on any other entity"
  ([transforms](https://rerun.io/docs/concepts/logging-and-ingestion/transforms)).
- **Over time**: each edge is resolved by latest-at on the view's timeline, which is a step function with no
  interpolation. Frames in different trees have no relation (`TransformFromToError`).
- **Other archetypes**:
  - `Pinhole` holds intrinsics and an image plane. Its default `camera_xyz` is RDF (x right, y down, z forward).
  - `ViewCoordinates` declares axis conventions: RFU by default for 3D views; FLU and others exist.
  - `InstancePoses3D` gives per-instance poses that are not propagated.
  - `Ellipsoids3D` has a documented "covariance ellipsoid" example.
- **Only the viewer resolves transforms.** The Rust `re_tf` crate does it. The dataframe returns raw components in each
  entity's local frame, and the Python SDK has no transform resolution (checked the `rerun_py/rerun_sdk/rerun` modules).
  This is why Dan's table notes "spatial calculations require additional expressions/code".

### 2.9 Recordings, blueprints, catalog, `.rrd`

- **IDs**: an *application ID* groups recordings, and blueprints are stored per application ID. A *recording ID* names
  one logical recording. Files or streams with the same pair **merge** into one logical recording, and "recordings are
  never 'completed'" ([recordings](https://rerun.io/docs/concepts/logging-and-ingestion/recordings)).
- **Blueprints**: stored separately (`.rbl`), and they are recordings of layout.
- **Catalog**: dataset → segment (a recording ID) → layer (an extra `.rrd` on that recording ID). Registering to the same
  layer overwrites it, and a different layer adds to the segment.
- **`.rrd`**: the framing (`RRF2`, protobuf-framed Arrow IPC messages, an optional footer index) is **stable**. Files
  older than 0.23 are rejected. The Sorbet schema layer is "subject to change" but migrated in memory on load
  ([rrd format](https://rerun.io/docs/concepts/logging-and-ingestion/rrd-format)). A file written today should keep
  opening.

### 2.10 Rerun and agents

- `rerun viewer-mcp` drives the UI (`rerun_*` tools, low-level egui tools, screenshots). It was given
  `rerun_get_recording_schema` because "a query built on a wrong guess comes back empty rather than complaining — so the
  agent ends up describing data it never read". Values are deliberately left to code: "the MCP tools drive the UI, and
  deliberately do not read data… query that server with the Python `rerun.catalog` API"
  ([viewer MCP](https://rerun.io/docs/reference/viewer/mcp)).
- The repo ships agent skills (`skills/rerun-data-model`, `rerun-catalog-queries`, …) that teach modelling decisions and
  query pitfalls. This independently confirms RESEARCH.md §5 (SpatialClaw: code beats tool calls): Rerun's answer for
  agents who need numbers is Python over a dataframe, not tools.

### 2.11 What Rerun's query engine does not do

It has:
- no spatial predicates or spatial index (no "within r of", "nearest", "between");
- no distances or relations between entities;
- no transform composition in queries;
- no interpolation;
- no uncertainty (covariance is only something to draw);
- no provenance per value, and no retraction (only shadowing by a later RowId or a clear);
- no bitemporal "as known at";
- no identity across paths;
- no spans.

The dataframe can be joined with other tables in DataFusion, but Rerun offers no spatial join. All of this is what loci
exists to do. **What Rerun does better than loci is the time axis**: explicit latest-at and range primitives, results that
state their own index, tombstones honoured by every query, and a sampled table over time.

---

## 3. Gap analysis against loci

| # | Rerun pattern | loci today | Status |
| --- | --- | --- | --- |
| G1 | **Latest-at on world time**, per subject | `at(subject)` and `measure(a, b)` take no time (`queries.py:161-169`, `176-178`; `measure.py:326-348`, `413-430`). `Things.locate` returns a moving thing's **latest sighting** (`things.py:374-377`) and a still thing's combined sightings (`things.py:378-383`), whatever the time. The only world-time argument is `velocity(thing, at=)`, and outside the sightings it silently uses the nearest pair (`entities.py:80-90`, L89). | **Missing** |
| G2 | **Results carry their data index** (`LatestAtResults.min/max_index`) | `measure`/`at` answers hold a `how` string ("latest sighting (e-…)") but no time or age for each operand (`measure.py:338-339`, `418-419`). `entities` gives `last_seen` (`entities.py:30`). | **Missing** where it matters |
| G3 | **Unknown query arguments are refused** (Rerun added a schema tool because wrong guesses return empty) | `queries.run` reads only the kwargs each op knows and ignores the rest (`queries.py:103-143`). `measure(..., at=…)` returns the untimed answer as if the time were honoured (probe §3.1). `claims(attribute="loci.sightin")` returns `[]` silently (`queries.py:144-147`). | **Missing** |
| G4 | **Range** queries | `camera_path(since, until, last_s)` (`path.py:22-29`), `changes(since, until)` (`entities.py:200-240`), `trajectory(thing)` with no window (`entities.py:147-166`), `diff(since)` over record time (`queries.py:271-289`). | **Have** |
| G5 | **Bootstrap** (the value in force at the window's start) | `camera_path` starts at the first photo inside the window, and positions are relative to it (`path.py:28-50`). `trajectory` has no window. `claims()` has no time at all. | **Missing** (only matters for R2/R3) |
| G6 | **Clear / tombstone** shadows later latest-at | "Gone" is judged from evidence: a later depth map saw past the spot (`entities.py:169-197`, `228-239`). **Only `changes()` uses it.** `at`/`measure` still place a gone thing at its last sighting (probe). The verdict needs `loci.depth` (`entities.py:182-188`), and **botyard's robot feed sends no depth maps**, only boxes plus ranged `loci.position` (`botyard/src/botyard/memory.py:171-205`), so "gone" is unreachable in loci's main robot integration. No claim form states absence (`vocabulary.py:210-286`). `retract` works on record time, not world time (`beliefs.py:1-5`). | **Partial**, and inconsistent across queries |
| G7 | **Spans** (valid from/to) | `valid_from`/`valid_to` are validated and stored (`place.py:262-265`, `ledger.py:32`) and carried on `Claim` (`beliefs.py:24-25`), but **no resolver or query reads them** (grep: only write paths). loci has the fields Rerun lacks, but they mean nothing. | **Stored, unused** |
| G8 | **Several timelines** | One world time per photo: its clock minus its device's claimed offset (`frames.py:110-123`). Plus record time (`recorded_at`, `Known(as_of)`, `beliefs.py:41-55`). Offsets are only *claimed* (`loci.clock_offset`), not estimated, although STORE.md §7 (L206-212) says they are fitted. No sequence index; photos play that role. | **Have** (one fused world time plus record time); estimation missing |
| G9 | **Bitemporal as-of** | Every query takes `as_known_at` (`queries.py:69-72`, `mcp_server.py:76-82`). | **loci ahead** |
| G10 | **Table over time** (dataframe: union-of-times rows, `using_index_values`, forward fill) | Nothing samples subjects on a time grid or gives a distance series between two subjects. The nearest things are `camera_path.photos[]` and `trajectory.points[]` (one subject, at its own sightings). | **Missing** |
| G11 | **Entity-path hierarchy / parts** | Subjects are flat (`subjects.py:1-14`). Camera-to-robot is handled by `loci.mount` (`vocabulary.py:250-256`, `frames.py:165-176`). STORE.md §3 (L66) lists `loci.member_of`, which is not in the vocabulary. | **Absent** (not needed today; see §5) |
| G12 | **Self-describing columns / schema** | Namespaced attributes, extension attributes with any JSON (`vocabulary.py:289-307`), and `describe()`. There is no listing of *what this store holds* per attribute (counts, time span). | **Partial** |
| G13 | **Frames/transforms** | Islands, named pose frames, fitted moves with outlier rejection, mounts, up, heading, and axes named in every answer (`path.py:100-113`, `measure.py:386-410`). Disconnected islands are "not related" with a fix (`queries.py:234-244`). There is no pose at an arbitrary time between photos. | **loci ahead**, except latest-at between photos |
| G14 | **Viewer / streaming / export** | `loci world --serve` re-resolves per request (`world.py:142-192`), with a world-time slider (`world.html:47`) and no record-time slider. Exports are JSON and PLY only (`export.py:18-60`, `cli.py:107-109`). DESIGN.md L145 promises `loci inspect` (Rerun viewer) and `export --usd\|--gltf`: **neither exists** in `cli.py:56-126`. | Partial; docs overstate |
| G15 | **Query caching** (latest-at cache per entity, component and time, with invalidation: `latest_at.rs` L760-L790) | Every query rebuilds Frames and Things (`queries.py:69-82,106`). STORE.md §5 (L165) says "cached and updated incrementally". | Not built (a performance risk only for R2 on long missions) |

### 3.1 Probe (live, in a scratch store; loci untouched)

Script: `scratchpad/rerun_probe/probe.py` (imports `loci/tests/scenes.py` and runs loci's own `.venv` Python). A camera
watches a street. A **car** drives east and is seen at 10:00:00.0, 10:00:00.9 and 10:00:01.8 (x = 12 → 32 m). A **bus** is
seen at 10:10:00.0 and 10:10:00.9 (x = 28 → 20 m). Every photo has a depth map. Output, trimmed:

```text
measure(car, bus)            -> distance_m 12.247, interval_m [11.798, 12.734]
                                how: "car: latest sighting (…), the thing moving", "bus: latest sighting (…)"   # no times; 599 s apart
measure(car, bus, at=10:00:01Z) -> distance_m 12.237 (same answer: `at` silently ignored)
at(car)                      -> at_m [20.39, -10.2, -0.71], how "latest sighting …"                          # no time, no age
changes()                    -> car: "gone: a later photo looked where it was and saw past it" (10:10:00, 10:10:00.9)
claims(attribute="loci.sightin") -> []                                                                      # typo, no error
velocity(car, at=10:30:00Z)  -> 11.36 m/s "between" the last two sightings (28 min earlier), no flag
```

So one store gives four mutually inconsistent readings of "now". Rerun's model rules this out: a query states its time,
each value states its time, and a tombstone shadows every later latest-at.

---

## 4. Recommendations (ranked)

### R1. World-time latest-at as a named, reported primitive (high priority, medium size)

**What.** Add `at=` (a world time, or a photo standing for its capture time; see R4) to `at`, `measure`, `between` and
`entities`. Every answer that places a subject says when that place is from.

- **Resolver** (`things.py`): add `Things.locate(subject, at=None)`, which considers only sightings with time ≤ `at`.
  - A thing classed `static` or `moved` combines its sightings up to `at` in its latest island (after its last move, for
    `moved`). This is the current rule, cut at `at`.
  - A thing classed `moving` is **held** at its latest sighting ≤ `at`. Its covariance grows with age: `(MANOEUVRE_MPS·age)²`
    around `p + v·age` when the track has a velocity, which is the prediction the tracker already uses for association
    (`things.py:241-247`); otherwise `(typical speed·age)²`. Past a bound (95% radius > 25 m, say), the answer is
    `unknown` with a fix. This is Rerun's hold-last-value with the age and doubt that Rerun's own skill says are missing.
  - **Absence is a tombstone.** If a photo taken in (last sighting, `at`] gives the `_seen_absent` verdict "absent"
    (`entities.py:169-197`), or a `loci.absent` claim (R5) applies, the thing is `gone since t` and is not placed. This is
    Rerun's query-time Clear, but judged from evidence.
  - Before its first sighting a thing is `not seen yet`.
- **Default `at`**: the store's "now", meaning the latest photo time. Stated in every answer. A parked (`static`) car from
  ten minutes ago is still held with its age, so the botyard recall mission keeps working. A `moving` car seen ten minutes
  ago becomes `unknown` rather than a confident wrong number.
- **Answers** gain `"at"`, and per operand `"seen_at"`, `"age_s"` and `"state"` (`seen` | `held` | `predicted` | `gone`
  | `not_yet`). `measure` also gains `"time_gap_s"` when the operands' data times differ by more than their time sigmas.
  This mirrors Rerun's `LatestAtResults` indices.
- **Refuse what is not understood** (G3): `queries.run` validates kwargs against each op's signature and raises
  `LociError("unknown_argument", allowed=[signature])`.

**Improves**: "how objects moved", "distance between objects [at a time]", "is the car still there", and it stops the
false 12.2 m. **Size**: about 120–180 lines in `things.py`, `measure.py`, `queries.py` and `entities.py`, plus tests (the
probe scenario is a ready test). **Rules**:
1. Future-proof: yes. Any tracker or detector benefits, and the prediction model is swappable.
2. Simple: no new concept. It adds an argument and four answer fields, and reuses the motion class and `_seen_absent`.
3. Elegant: one latest-at rule serves every query, and absence works like a clear in all of them, not only in `changes()`.

**Example.** Q: *"How far was the car from the bus at 10:10?"*
`query(op="measure", args=["car-fa8e", "bus-6a61"], kwargs={"at": "2026-09-20T10:10:00Z"})`
```json
{"a": "car-fa8e", "b": "bus-6a61", "at": "2026-09-20T10:10:00.000Z",
 "unknown": "car-fa8e is gone since 10:10:00.000: photo e-6168… looked where it was last seen (10:00:01.8) and saw past it",
 "fix": ["a sighting of car-fa8e at or after 10:10:00", "measure at a time when both were seen, e.g. at='10:00:01Z' (bus not seen yet then)"]}
```
Q: *"Where is the bench now?"* → `at("bench-6c52")`
```json
{"subject": "bench-6c52", "at": "2026-09-24T10:21:40Z", "state": "held", "seen_at": "2026-09-24T10:12:03Z", "age_s": 577,
 "at_m": [4.1, -2.3, 0.4], "within_m": 0.6, "how": "3 sightings combined; still: not seen to move"}
```

### R2. `series`: a table over time with loci's intervals and the finished answers (high priority, medium size)

**What.** A new query, `series(a, b=None, since=, until=, last_s=, every_s=, limit=200)`. It is Rerun's dataframe query
cut down to what an agent asks about space over time.

- **Rows**: one per observation time of `a` or `b` in the window (Rerun's row rule: the union of index values where any
  selected column has data), or a fixed grid with `every_s` (Rerun's `using_index_values` + `fill_latest_at`). Each cell
  is R1's latest-at at that row's time: `a_at_m`, `a_within_m`, `a_age_s`, `a_state`, and the same for `b`, all in
  `camera_path`'s axes (FINDINGS: one frame for every position).
- **Pair columns**: with `b`, each row adds `distance_m` and `interval_m`, sampled **jointly** by loci. Positions in one
  island share pose and scale doubt, so an agent cannot rebuild honest intervals from per-position sigmas. This is the
  part Rerun leaves to user code, and the part loci must not.
- **Reductions**, from all rows even when rows are cut: `closest {t, distance_m, interval_m}`, `farthest`, and
  `change_m` (first to last, joint interval). They hold the finished number the agent asks for (FINDINGS: answers must
  hold it). The rows serve everything else in Python (RESEARCH §5; Rerun MCP: numbers via code).
- **Subjects**: things, named points, photos, and the robot (its body at its latest photo ≤ t; exact name open, §6).
- **Mechanics**: resolve once and sample many times, never a resolve per row (G15). `rows_cut` says when `limit`
  thinned the rows. A bootstrap row (the state in force at `since`) is included and flagged `"from_before_window": true`.

**Improves**: "distance between objects over time", "how objects have moved", "where the robot has been relative to X".
**Size**: about 150 lines in a new `series.py` (keeps `entities.py` well under 500 lines), a CATALOGUE entry and tests.
**Rules**:
1. Future-proof: yes.
2. Simple: one query over R1's primitive.
3. Elegant: rows are latest-at answers, and reductions are what the rows already say.

**Example.** Q: *"When in the last five minutes was the drone closest to the red car, and how close?"*
`query(op="series", args=["robot", "red-car-3f2a"], kwargs={"last_s": 300, "every_s": 10})`
```json
{"axes": "forward, left, up of the robot at the first photo (m)", "since": "10:15:00Z", "until": "10:20:00Z",
 "rows": [{"t": "10:15:00Z", "robot_at_m": [0, 0, 12], "red-car-3f2a_at_m": [44.0, 6.1, 0.8], "red-car-3f2a_age_s": 0,
           "distance_m": 45.8, "interval_m": [44.9, 46.9]}, "…29 more…"],
 "closest": {"t": "10:17:40Z", "distance_m": 6.2, "interval_m": [5.1, 7.5]},
 "change_m": {"first_to_last": -21.4, "interval_m": [-22.9, -19.8]}, "rows_cut": false}
```

### R3. Latest-at and range over *claims* by world time, reading `valid_from`/`valid_to` (medium priority, small size)

**What.** Extend `claims(attribute=, subject=)` with `at=` and `since=/until=`.

- **World time of a claim**: `valid_from` when set; else its subject's capture time (claims on photos or regions); else
  the latest capture time among its evidence; else *timeless* (like Rerun's static, returned by every latest-at and
  marked `"timeless": true`).
- **`at`**: per (family, subject, attribute, what it relates to), the claim with the greatest world time ≤ `at`, skipping
  claims whose `valid_to` < `at`. That skip is the span semantics Rerun lacks
  ([#4631](https://github.com/rerun-io/rerun/issues/4631)). Ties go to the later `recorded_at`, Rerun's RowId rule.
- **`since/until`**: every claim in the window, plus the one in force at `since`, flagged `"from_before_window": true`
  (Rerun's bootstrap).
- **Schema**: an attribute absent from the store raises `LociError` with `allowed` = the attributes present, each with
  its count and first and last world time (Rerun's `rerun_get_recording_schema` lesson).

**Improves**: "how things changed" for non-spatial properties (labels, extension sensors such as `acme.door_state` or
`acme.battery_pct`), and "what was believed when" together with `as_known_at`. **Size**: about 50 lines
(`queries.py`, `beliefs.py`) plus the regenerated `docs/reference.md`. **Rules**:
1. Future-proof: strongly. Any new sensor attribute becomes time-queryable with no resolver.
2. Simple: no new concept, and it gives meaning to fields already stored.
3. Elegant: the same two primitives at the claim layer as R1 gives the belief layer.

**Example.** Q: *"Was the shed door open when the drone passed at 10:05?"*
`claims(attribute="acme.door_state", subject="shed-door", at="…10:05:00Z")` →
`[{"value": "open", "world_time": "10:04:51Z", "age_s": 9, "producer": "robot", "claim": "c-…"}]`.

### R4. A photo stands for its time (medium-low priority, tiny size)

**What.** Wherever a time is accepted (`since`, `until`, `at`), accept a photo ID or name and use its capture time
(`frames.times`). The change is in `queries.py:141-143`, `when()`.

This is Rerun's frame-index timeline without adding a second timeline: agents already think in photos ("since the photo
where I first saw the car"), and today they must look up and copy a timestamp. **Rules**: simple and elegant (a subject
is an index). No downside.

### R5. `loci.absent`: absence as an observation, like Rerun's Clear but with evidence and a probability (medium priority, small size)

**What.** A core observation attribute on an entity or a named region: "not at its last place at `valid_from`".
- `evidence` holds the photos or words, and `p` goes in the uncertainty.
- Trust weighs it like any claim, and retracting it restores the thing.
- R1's latest-at and `changes()` treat it as a tombstone ("gone since t, per robot's detector, p 0.9") until a later
  sighting.

**Why.** In the robot integration, "gone" cannot be reached today (G6: no depth maps from botyard). The parties that know
the thing is absent are:
- the robot's detector, which knows its field of view and range and saw nothing where the car was;
- another robot, by radio;
- a person;
- the agent after looking at a photo.

Rerun's lesson is that absence must be **written**, not inferred from missing rows. A photo with no sightings may simply
not have been processed.

**Size**: about 40 lines (`vocabulary.py`, `entities.py`, `things.py`). **Rules**:
1. Future-proof: yes. A mask-based change detector is just another producer of it.
2. Simple: one attribute.
3. Elegant: evidence-derived and claimed absence feed one tombstone rule.

The alternative, a per-photo "looked for these labels" coverage claim from which loci infers absence, is left as an open
question (§6).

### R6. Viewer and export: no Rerun in the core; fix the docs (low priority, small size now)

- **Do not log live to Rerun or depend on `rerun-sdk`**:
  - the wheel is 145–168 MB;
  - there are no Intel-macOS wheels;
  - the API broke in 0.28, 0.29, 0.32 and 0.38;
  - agents gain nothing, since Rerun's MCP reads no data.

  loci's world view already shows the path, sightings, tracks, doubt and a world-time slider, and measures with loci's
  own intervals (`world.py`).
- **If Dan wants Rerun for debugging image and depth-heavy missions**, write `addons/rerun` as an export-only producer
  process pinned to one Rerun version. The mapping:

  | loci | Rerun |
  | --- | --- |
  | the store | one recording (`application_id="loci"`, `recording_id` = the place) |
  | photo capture times | a `world_time` timestamp timeline |
  | robot body per photo | `/robot` `Transform3D`, plus `ViewCoordinates.FLU` at the root |
  | camera | `/robot/<camera>` `Pinhole` (RDF) with `EncodedImage`/`DepthImage` |
  | each thing | `/things/<handle>` `Points3D`, with `Ellipsoids3D` for the 95% doubt |
  | gone | a `Clear` at gone time |

  The stable `RRF2` framing means exported files keep opening.
- **Now**: correct DESIGN.md L145, which lists `loci inspect` (Rerun) and `export --usd|--gltf`; neither exists. Optionally
  add a record-time (`as_known_at`) slider to `world.html` next to the world-time one. Rerun's time panel switches
  between timelines, and loci's second axis is the one Rerun cannot show.

---

## 5. What not to adopt

1. **Entity paths as identity or hierarchy.**
   - In Rerun, identity is the path the logger picked. In loci, identity is a belief the tracker revises (merges, splits,
     `same_as`, handles that redirect), and a path grammar would freeze it at write time.
   - No example question of Dan's needs parts of things. If one does (a car's door), use a relation claim, STORE.md's
     unbuilt `loci.member_of`, not paths.
2. **Several unrelated timelines.**
   - Rerun's timelines have no offset model, and its own dataframe reports "the maximum value" per extra timeline across
     stitched cells.
   - loci's "clocks are frames" puts every device clock on one world time, and record time is a second axis with real
     semantics (`as_known_at`) that Rerun lacks.
   - Photos already serve as the sequence index (R4).
3. **Static shadows temporal.** A static value overriding all history is surprising. loci's rule that the more specific
   claim wins (a photo's mount over its device's, `frames.py:165-176`) is safer.
4. **Hold-last-value without age or doubt.** Rerun's own skill warns about it. Adopt latest-at only with `age_s`, grown
   doubt and tombstones (R1).
5. **Arrow, DataFusion, the chunk store or `.rrd` as the record or the query engine.**
   - They are heavy (pyarrow; `datafusion==54.0.0` pinned) and churn.
   - They have no provenance, retraction or bitemporal reads, and no spatial predicates.
   - One robot's store is small; SQLite plus NumPy is enough (RESEARCH §6 already says "`.rrd`… not the store of record").
6. **Rerun's MCP pattern (tools that drive a UI).** Rerun itself routes data questions to code. loci's `query` tool and
   Python library already return data.
7. **Recording merge by ID, catalog segments and layers, blueprints.** loci keeps one store per robot with nothing
   central. Producers and runs already separate raw input from derived results (evidence vs claims, like Rerun's
   base/layer). loci's views are code, not stored layouts.
8. **Transform resolution by latest-at.** loci's fitted frames with covariance and outlier rejection are ahead. The only
   borrow is latest-at between photos, which comes free with R1/R2.
9. **Streaming derived beliefs live.** Every resolve rebuilds all beliefs, so streaming would need diffs. The polling
   page is enough.

---

## 6. Open questions / uncertainties

- **Default `at` for `measure` when operands have different data times**: the store's "now" (proposed), the latest common
  time, or a refusal with a fix. This should be settled by an e2e scenario with a moving car and a parked one (the probe
  is a starting test).
- **How fast held doubt grows for `moving` things** (`MANOEUVRE_MPS·age` with a velocity vs typical speed·age without),
  and the bound at which a held place becomes `unknown`. Calibrate against botyard truth. Also decide whether
  constant-velocity prediction should be offered at all or step only (MEOS-style linear interpolation between bracketing
  sightings is the other option; one rule is better than two).
- **`series` size**: whether agents use the rows or only the reductions, and a sensible row cap under Claude Code's 10k
  token warning. Measure in e2e.
- **Absence**: `loci.absent` (claimed) versus a per-photo coverage claim ("looked for car/person within 40 m") from which
  loci infers absence the way it does from depth. The second is more automatic but adds a concept.
- **Rerun's bitemporality**: my statement that Rerun cannot answer "as logged by R, latest-at sensor time t" is
  **inferred** from the reader API (one `index` for rows and fill; DataFusion filters after), not stated in its docs.
  **Unverified.**
- **The stale range doc**: Rerun's `RangeQuery` doc comment says a range includes the latest row before the start, but
  the implementation reads `[min, max]` only (`re_chunk/range.rs` L211-L290). I report the code. The docs page does not
  say either way.
- **Rerun Hub** (commercial) features beyond the open catalog server are not public. Nothing here depends on them.
- **Performance**: R2 on a long mission (thousands of photos) needs a single resolve per query and may need the belief
  cache STORE.md §5 promises (G15). Rerun's per-(entity, component, time) latest-at cache with invalidation on newer data
  is the model if it comes to that.
