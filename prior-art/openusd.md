# OpenUSD: what loci should learn, and whether to export to it

Researcher: OpenUSD (Pixar; AOUSD Core Specification 1.0; `usd-core` 26.8). Date: 2026-09-24.
Everything about loci below was checked in its code (`src/loci\`), and five behaviours were
confirmed by running a throwaway store in the scratchpad (probe script:
`scratchpad/usd_probe/probe.py`, results in §3.2). Nothing in the loci repository was edited.

**Headline.** USD's most useful lesson for loci is not composition. It is USD's single rule for *the value of any
attribute at any time*: timed samples beat an untimed default, each value type is either interpolated or held, an
explicit block marks "no value from here", and a pre-time gives the value just before a change. loci stores world
time on every claim (`valid_from`, `valid_to`) but no resolver reads it, so it cannot answer "where was the car at
10:02", "how far apart were A and B over the last ten minutes" or "was the door open when I passed". A second lesson
comes from USD's session layer and variant selection: an agent should be able to ask *what if* without writing to the
append-only record. The probe also found a bug that breaks "is this the same car?": a `loci.same_as` written on the
entity handles the agent sees is silently ignored.

---

## 1. The system in brief

- **What it is.** Universal Scene Description: a data model, composition engine and file formats (`.usda` text, `.usdc`
  binary crate, `.usdz` package) for 3D scenes. Many *layers* hold sparse *opinions* about *prims* (named, typed nodes)
  and their *properties* (attributes that can vary over time, and relationships). A *stage* composes the layers into
  one scene, and value resolution picks the strongest opinion.
- **Maturity.** Pixar used it in production for many years and open-sourced it in 2016. The Alliance for OpenUSD (AOUSD)
  published **Core Specification 1.0** on 17 Dec 2025. It covers grammar and data types, the document data model, the
  composition algorithm, stage population and value resolution, the USDA/USDC/USDZ formats, and a compliance framework.
  It defers "Animation Spline parity with OpenUSD v25.08+" and "Variable & Path Expressions" to 1.1 in 2026
  ([AOUSD blog](https://aousd.org/blog/foundations-of-open-3d-development-introducing-aousd-core-specification-1-0/),
  [announcement](https://aousd.org/news/core-spec-announcement/)). I read the announcement and blog, not the spec text.
- **Release.** `usd-core` 26.8 on PyPI, 20 Jul 2026. Wheels exist for CPython 3.9–3.14 on win_amd64,
  manylinux x86_64 and macOS universal2. There is **no Linux aarch64 wheel and no sdist**
  ([PyPI files](https://pypi.org/project/usd-core/#files)).
- **Licence.** TOST-1.0, the "Tomorrow Open Source Technology License". It is Apache 2.0 with a different §6
  (trademarks), renamed in 24.08 with no change of terms
  ([LICENSE](https://github.com/PixarAnimationStudios/OpenUSD/blob/release/LICENSE.txt),
  [forum](https://forum.aousd.org/t/upcoming-openusd-license-update/1561)). It is not GPL.
- **Users.** Film and VFX pipelines. NVIDIA Omniverse and Isaac Sim, where Isaac Sim 5.0 moved its semantic labels to
  `UsdSemantics.LabelsAPI` ([Isaac Lab utils](https://isaac-sim.github.io/IsaacLab/main/source/api/lab/isaaclab.sim.utils.html)).
  Apple (USDZ). Industrial digital twins: Siemens, Hexagon, PTC, Rockwell and others are named in the AOUSD announcement.

---

## 2. Patterns and techniques

### P1. Value resolution through time: default, time samples, interpolation by type, blocks, pre-time

This mechanism matters most for loci.

- **Two kinds of opinion per attribute.** An attribute has a *default* (untimed) field and an *animated* value
  (time samples, or a spline). "USD addresses this problem by providing a completely separate field for each attribute,
  called its *default*", read with the sentinel `UsdTimeCode::Default()`
  ([glossary](https://openusd.org/release/glossary.html#usdglossary-defaultvalue)).
- **Order of sources.** "There are four possible sources for an attribute value, listed as follows in strong-to-weak
  order: TimeSamples, Splines, Default Value, Value Clips", followed by the schema's fallback
  ([Time and Animated Values](https://openusd.org/dev/user_guides/time_and_animated_values.html)).
- **Across layers the strongest wins whole.** "all values for any given attribute will be fetched from the strongest
  PrimSpec that provides either a default value or an animated value"
  ([glossary](https://openusd.org/release/glossary.html)). Also: "You can't 'compose' partial animated values, or
  'sparsely' override animated values" (user guide). Two producers' samples for one attribute are **never merged**:
  the stronger layer's series replaces the weaker one entirely.
- **Interpolation is decided by the value type, and stage-wide.** "if the value-type supports linear interpolation,
  the returned value will be linearly interpolated between the timeSamples that bracket the requested sample time"
  ([glossary](https://raw.githubusercontent.com/PixarAnimationStudios/OpenUSD/release/docs/glossary.rst)). Values that
  cannot be interpolated ("bools, strings/tokens") are "held at the last authored TimeSample value" (user guide).
  `UsdStage::SetInterpolationType(Held)` forces held interpolation "for all attributes on this stage"
  ([UsdStage](https://openusd.org/dev/api/class_usd_stage.html)). It is a runtime setting: **a file cannot declare
  interpolation for one attribute**. Arrays whose sizes differ fall back to held
  ([UsdAttribute](https://openusd.org/dev/api/class_usd_attribute.html)).
- **Extrapolation is held in both directions.** In held mode, "If there is no preceding authored value, the value will
  be equal to the nearest subsequent value" (UsdAttribute). Before the first sample you get the first value; after the
  last sample you get the last value, for ever.
- **Value blocks at a time sample mark gaps.** `attr.Set(Sdf.ValueBlock(), t)`: "A value block marks that the attribute
  has no value over a specific time range". In the guide's example, samples at 100 and 120 with a block at 110 mean
  "Queries for radius at time codes [110, 120) return no value … the None time sample covering that range causes the
  Attribute to report that it cannot resolve any value for that range" (user guide). "Interpolation only succeeds when
  the bracketing lower sample is not a value block" (UsdAttribute). A whole-attribute `Block()` hides weaker layers.
  `BlockAnimation()` (new) blocks only animated values, "but you still want the default value from weaker layers to come
  through" (glossary).
- **Pre-time: the value just before a change.** `UsdTimeCode::PreTime(t)` is "the limit … as time approaches the given
  time from the left". With samples `{1: "foo", 2: "bar"}`, `Get(2)` gives "bar" and `Get(PreTime(2))` gives "foo"
  ([UsdTimeCode](https://openusd.org/dev/api/class_usd_time_code.html), user guide).
- **Queries over samples.** `GetTimeSamples()`, `GetTimeSamplesInInterval(GfInterval)` (which "potentially open[s] only
  relevant value clips"), `GetBracketingTimeSamples(t, &lower, &upper, &hasTimeSamples)` (lower and upper equal when a
  sample is at t; clamped to the nearest sample outside the range), `ValueMightBeTimeVarying()`
  ([UsdAttribute](https://openusd.org/dev/api/class_usd_attribute.html)).
- **Resolve info.** `GetResolveInfo(t)` returns the source (default, time samples, spline, clips, fallback, none) and the
  prim-index node that supplied it. `GetNextWeakerInfo()` walks to the next weaker source when several contribute
  ([UsdResolveInfo](https://openusd.org/dev/api/class_usd_resolve_info.html)).
- **Time model.** Time codes are doubles, and `timeCodesPerSecond` (default 24) maps them to seconds. `startTimeCode`
  and `endTimeCode` "are not used by OpenUSD to set an actual value resolution evaluation range" (user guide). Samples
  are a map keyed by time, so the order they were authored in is irrelevant. A re-authored sample **replaces** the old
  one, with no history.
- **Metadata and relationships cannot vary over time.** "metadata values cannot be animated" (user guide);
  "UsdRelationship is **always uniform**" ([UsdRelationship](https://openusd.org/dev/api/class_usd_relationship.html)).
  Prims exist for all time. Presence over time is expressed by animating `visibility`, which is "animatable, allowing a
  sub-tree of geometry to be present for some segment of a shot, and absent from others"
  ([UsdGeomImageable](https://openusd.org/release/api/class_usd_geom_imageable.html)).

### P2. Splines (USD Anim / Ts, 25.05–25.08): interpolation per segment and "none" extrapolation

- **Types.** Scalars only: "`double`, `float`, and `half`". Vectors and quaternions are excluded for now
  ([spline proposal](https://github.com/PixarAnimationStudios/OpenUSD-proposals/blob/main/proposals/spline-animation/README.md)).
- **Interpolation per segment.** Each segment is *held* ("the same as the value at the preceding knot"), *linear*, or
  *curve* (Bezier; Hermite was targeted for 25.08, which I did not confirm). Value blocks act as held segments.
- **Extrapolation per spline.** Held, linear, sloped, looping (repeat, reset, oscillate), or **None**: "Outside of the
  authored knots, no values are returned".
- **Discontinuities.** Dual-valued knots carry a *pre-value* at the knot time, read through `PreTime`.
- **Strength.** "Time samples, Splines, Default values, Fallback values", in that priority order. Splines in value
  clips are deferred.
- **Status.** Wired into `UsdAttribute::Get` in 25.05; feature-complete target 25.08
  ([AOUSD forum](https://forum.aousd.org/t/spline-animation-usability-and-timeline/2366),
  [status](https://openusd.org/dev/api/page_ts_status.html)). Spline parity is outside Core Spec 1.0.

### P3. Composition: layers, LIVERPS, session layer, muting, non-destructive overrides

- **LIVERPS.** The current acronym adds R**E**locates to the older LIVRPS. It stands for "**L**ocal, **I**nherits,
  **V**ariantSets, r**E**locates, **R**eferences, **P**ayload, **S**pecializes … the strength ordering in which the
  various composition arcs combine, within each LayerStack". Also "Ancestral arcs are weaker than direct arcs"
  ([glossary source](https://raw.githubusercontent.com/PixarAnimationStudios/OpenUSD/release/docs/glossary.rst)).
  Inside a layer stack, strength is the order of the sublayers.
- **Session layer.** It is the strongest layer in the root layer stack, "typically used for interactive, runtime edits
  … which should not be saved to the stage's root layer"
  ([glossary](https://openusd.org/release/glossary.html#usdglossary-sessionlayer)). UsdStage describes it as holding
  "ephemeral edits that … should not be considered as permanent mutations to be recorded upon export"
  ([UsdStage](https://openusd.org/dev/api/class_usd_stage.html)).
- **Muting.** `UsdStage::MuteLayer(id)` removes a layer's opinions from composition without editing anything.
- **Deletion without destruction.** A prim is deactivated with `active = false`, "non destructive and reversible prim
  deletion" (glossary). `over` specifiers author sparse overrides. Relationships and `apiSchemas` use list-ops
  (prepend, append, delete, explicit), so a stronger layer can "add, remove, or reorder targets … _without_ stomping
  the weaker opinions" (UsdRelationship).
- **Specializes** is inherits made weaker: "opinions authored directly on a prim, or acquired through inherits or
  references, will override opinions acquired through specializes"
  ([glossary](https://openusd.org/release/glossary.html)). It is the pattern for class-wide defaults that any direct
  opinion overrides.
- **Relocates** is a metadata dictionary that lets a layer "remap prim paths so that opinions authored at one location
  follow their prim to a new location in namespace" (glossary). Opinions are anchored to paths, so renames need an
  explicit mapping.
- **Layer offsets.** A reference or sublayer can carry `(offset, scale)`, applied as `(LayerTimeCode × scale) + offset`.
  Offsets compose multiplicatively along arcs (glossary; user guide). One layer's clock is mapped into the stage's.

### P4. Variant sets: named, mutually exclusive alternatives, one selected

"VariantSets … compactly encode a modest number of 'related' options or 'named alternatives' that a prim or subtree
can take on … each VariantSet on a given prim is a list of mutually-exclusive Variants"
([glossary](https://openusd.org/release/glossary.html#usdglossary-variantset)).

- A variant can hold different prims or opinions.
- The selection is metadata, stored in a layer. It is one discrete choice per set, not a probability.
- Variant sets can nest.

### P5. Value clips: long time series split across files, opened lazily

([Value clips](https://openusd.org/release/api/_usd__page__value_clips.html))

- **Metadata.**
  - `assetPaths`: the clip layers.
  - `active = [(stageTime, clipIndex)]`: which clip applies from when.
  - `times = [(stageTime, clipTime)]`: "a timing curve made up of linear segments". Two entries at the same stage time
    make a jump.
  - `primPath`, `manifestAssetPath`, and templated forms (`templateAssetPath` such as `path/basename.###.usd`, with
    start, end, stride and active offset).
  - `clipSets`: a list-op.
- **Manifest.** It "declares the attributes that have time samples in the value clips". If a clip lacks samples for a
  manifest attribute, its default is used or a value block is inserted.
  `interpolateMissingClipValues` searches neighbouring clips, and "may wind up opening and querying all clips".
- **Strength.** Clips are "just weaker than the 'Local' … data of the anchoring layer".
- **Limits.** Clips hold only attribute time samples. "metadata, relationships, and … default values" are ignored, and
  "composition arcs are ignored within clip files".
- **Why they exist.** "Clip layers are opened lazily, _only_ when value resolution must interrogate a particular clip",
  for stages with "thousands to tens of thousands" of clips.

### P6. Schemas as the extension model: typed, applied API (single and multiple), codeless, versioned

([Generating schemas](https://openusd.org/release/api/_usd__page__generating_schemas.html),
[versioning](https://openusd.org/dev/wp_schema_versioning.html))

- **IsA (typed) schemas** give a prim its type. **Applied API schemas** attach a capability, and the prim lists them in
  its `apiSchemas` list-op.
- **Multiple-apply** schemas are applied several times with *instance names*. Properties are named
  `prefix:<instance>:<name>`, e.g. `collection:<name>:includes`.
- **Codeless schemas** (`skipCodeGeneration = true`) ship only `generatedSchema.usda` and `plugInfo.json`, so a schema
  can be registered at runtime without compiling code. A reader without the schema still reads the properties
  generically. **Auto-apply** (`apiSchemaAutoApplyTo`) extends existing schemas without editing them. Schemas supply
  **fallback values**.
- **Versioning.** A breaking change gets a new identifier with a suffix: `FooAPI_1` is family `FooAPI`, version 1,
  from `ParseSchemaFamilyAndVersionFromIdentifier`. Versions coexist, and readers match a family with a version policy
  (`IsInFamily<…>(GreaterThanOrEqual)`). The motivation: "write future software that can robustly consume USD assets
  authored ten or more years ago".

### P7. UsdSemantics: labels per taxonomy, varying over time, with interval queries

([UsdSemantics overview](https://openusd.org/dev/api/usd_semantics_overview.html),
[labelsQuery.h](https://github.com/PixarAnimationStudios/OpenUSD/blob/release/pxr/usd/usdSemantics/labelsQuery.h))

- **Taxonomies are instances.** `SemanticsLabelsAPI` is multiple-apply, and the instance name is the taxonomy, e.g.
  `apiSchemas = ["SemanticsLabelsAPI:category", "SemanticsLabelsAPI:style"]`. Each has
  `token[] semantics:labels:<taxonomy>`. "There is also no registry of taxonomies".
- **Hierarchy goes in one array.** For example `["sedan", "car", "vehicle", "machine"]`, where "All labels are weighted
  equally".
- **Labels vary over time.** "Labels may be used to describe actions or states and may vary over time" (time samples).
- **Labels inherit** down the prim tree, like primvars.
- **Query.** `UsdSemanticsLabelsQuery(taxonomy, UsdTimeCode)` or `(taxonomy, GfInterval)`, with
  `ComputeUniqueDirectLabels(prim)`, `ComputeUniqueInheritedLabels(prim)`, `HasDirectLabel(prim, label)` and
  `HasInheritedLabel(prim, label)`.
  - Over an interval it returns "the union of values for the interval". "Queries over a range [Start, Stop] will merge
    any time samples explicitly authored in the range with the resolved value for Start".
  - "Finite minimum values of the interval will return the same result regardless of closed or open state due to held
    interpolation semantics".
- **Adoption.** Isaac Sim 5.0 and Isaac Lab use `add_labels(prim, labels=["sphere"], instance_name="class")`, with an
  upgrade path from NVIDIA's older `SemanticsAPI`
  ([Isaac Lab](https://isaac-sim.github.io/IsaacLab/main/source/api/lab/isaaclab.sim.utils.html)).

### P8. Collections, relationships, kind

- **Collections** (`CollectionAPI`, multiple-apply) have two modes. Relationship mode uses `includes`/`excludes` with
  `expansionRule` (explicitOnly, expandPrims, expandPrimsAndProperties) and `includeRoot`. Expression mode uses a
  `membershipExpression` path expression.
- Membership is computed through `ComputeMembershipQuery()` / `IsPathIncluded()`. The attributes are `uniform`, so
  membership does not vary over time ([CollectionAPI](https://openusd.org/dev/api/class_usd_collection_a_p_i.html)).
- **Kind and model hierarchy** (component, group, assembly, subcomponent) mark which prims are meaningful "models"
  (glossary).

### P9. What USD lacks as a database, and what the ecosystem does about it

- **No record time.** A layer has one time axis. Re-authoring replaces; nothing keeps what was believed before.
- **No queries or spatial joins.** There are path expressions, traversals and `UsdGeomBBoxCache`, but no query language
  and no spatial index (path expressions are themselves 1.1 material for the spec).
- **No transactions.** `SdfChangeBlock` only groups changes "to process them more efficiently", and "It is _not_ safe
  to use Usd or other downstream API while a changeblock is open"; it says nothing about atomicity or rollback
  ([SdfChangeBlock](https://openusd.org/dev/api/class_sdf_change_block.html)).
- **Ecosystem answers, all outside USD:**
  - Nucleus **checkpoints**: "the contents of a file at a certain point in time … immutable", created on
    save/copy/export ([Nucleus](https://docs.omniverse.nvidia.com/nucleus/latest/config-and-info/version_control.html)).
  - **Live sessions**: "Live Session deltas are now targeted to a special .live layer"
    ([Live FAQ](https://docs.omniverse.nvidia.com/extensions/latest/ext_core/ext_live/faq.html)). That checkpoints are
    not taken during live sync is **unverified** (secondary source only).
  - The **Stage Recorder** captures "the motion and USD property changes within a USD stage" as a time-sampled layer of
    overrides ([Stage Recorder](https://docs.omniverse.nvidia.com/extensions/latest/ext_animation_stage-recorder.html)).
  - IoT digital twins keep telemetry history in a time-series service (Azure Data Explorer) and use USD for the 3D
    scene ([NVIDIA blog](https://developer.nvidia.com/blog/connect-real-time-iot-data-to-digital-twins-for-3d-remote-monitoring/)).
  - The industry's answer is therefore the same as loci's STORE §12: USD is the *scene*; history and queries live
    elsewhere.

---

## 3. Gap analysis against loci

### 3.1 Pattern by pattern

| USD pattern | loci today | Verdict |
| --- | --- | --- |
| **P1** Value of an attribute *at a time* | World time is stored (`ledger.py:30-33`, `beliefs.py:24-25`) and validated (`place.py:262-265`), but **no resolver reads `valid_from`/`valid_to`**: a grep of `src/loci` finds them only in the ledger, `beliefs.Claim` and the write paths. `at(subject)` takes no time (`queries.py:176-178`). `measure(a, b)` takes no time (`queries.py:161-169`). A moving or moved thing is placed at its **latest sighting** whatever time is asked (`things.py:374-377`). `loci.position` claims are fused across all times (`measure.py:136-169`). STORE §7 promises "where was the car at 10:02:03?" | **Missing** |
| P1 Held vs linear by type | No interpolation notion. `Attribute` has no such field (`vocabulary.py:36-44`). `trajectory` gives sightings plus average legs (`entities.py:147-166`), never a value between them | **Missing** |
| P1 Default vs time samples | Partly, for mounts only: `loci.mount` on a device applies to every photo, and on a photo it overrides (`vocabulary.py:250-256`). Nothing generic | **Partial** |
| P1 Value blocks (gaps) and "no extrapolation" | `changes` judges "gone" from depth (`entities.py:200-240`). A claim's `valid_to` is ignored, and nothing says "no value between these sightings" | **Missing** |
| P1 Pre-time (before and after a change) | `changes` reports `moved_m` between a window's start and its last sighting (`entities.py:243-259`), not the value either side of the change | **Partial** |
| P1 Bracketing samples | `velocity(at=)` picks the bracketing pair (`entities.py:80-90`) | **Has** (velocity only) |
| P1 Out-of-order data, late arrivals | The tracker sorts by photo time (`things.py:262`). Record time keeps what was believed before late data (`beliefs.py:41-45`); USD cannot | **Has; better than USD** |
| P1/P3 Same-family claims about different times | `Trust.usable` keeps **one claim per (family, subject, attribute, relates)**, the latest recorded, whatever its world time (`trust.py:40-49`). Two timed positions or states from one producer collapse into one (probe 3) | **Bug for time-varying data** |
| P2 Per-segment interpolation, "none" extrapolation | No | **Missing** (see R1) |
| P3 Strongest opinion wins | `Trust.best`: highest weight, then latest (`trust.py:51-54`), used for single-valued facts such as clocks, cameras, headings, GPS and poses (`frames.py:127-131`, `139-146`). Measurements are **fused** instead (`measure.py:163-169`, `things.py:140-148`) | **Has, and deliberately richer** |
| P3 Non-destructive delete and restore | Retraction, and retracting a retraction restores (`beliefs.py:46-52`) | **Has** |
| P3 Session layer (unsaved overrides) | None. Every claim is permanent; retracting leaves a trace. The only conditional answer is `velocity`'s `condition` text (`entities.py:128-129`) | **Missing** |
| P3 Layer muting | Only by *writing* `loci.trust {weight: 0}` (`trust.py:25-38`) | **Partial** (a permanent write) |
| P3 Opinions anchored to stable paths (relocates) | Entity handles are derived from a label and a CRC of the first sighting (`things.py:70-71`, `319`), and aliased by sighting (`things.py:160-163`). Claims may be written on `entity:<handle>` (`refs.py:33-34`, `mcp_server.py:59`), but the resolver reads `same_as` pairs only against **sighting** subjects (`things.py:203-208`, `301`), labels only on regions (`things.py:173-185`), and notes only on sightings (`entities.py:73`) | **Bug: identity claims on entity handles are ignored** (probe 1) |
| P3 Specializes (class-wide defaults) | Motion priors per label are hard-coded (`things.py:28-39`). An unlisted label ("forklift", "robot", "cart") never moves while watched (`things.py:83-85`) | **Missing** (not declarable) |
| P3 Layer offset (offset and scale) | `loci.clock_offset {s}` is offset only (`vocabulary.py:277-278`, `frames.py:110-123`). STORE §7 promises drift | **Partial** |
| P4 Variant selection | Identity hypotheses are kept as pairs with p and a decision (`entities.py:57-65`), but nothing can be answered *under the other choice* | **Partial** |
| P5 Value clips (chunked, lazy) | One SQLite ledger with indexes (`ledger.py:34-37`). Every query re-resolves **everything** (`queries.py:69-82`, `106`), although STORE §5 says beliefs are "cached and updated incrementally" (STORE.md:165) | **Not needed as storage**; the resolve cost is a real open issue |
| P6 Codeless schemas and declared extensions | Extensions take "any JSON" with any uncertainty (`vocabulary.py:289-307`). A producer cannot declare the shape, unit, interpolation or allowed values of its attribute; extensions are absent from `describe()` (`vocabulary.py:342-350`) | **Missing** |
| P6 Multiple-apply instances | Claims of one attribute are told apart by what they relate to (`trust.py:16`, `RELATES` = frame, from, to, other) | **Has** (equivalent) |
| P6 Schema versioning | The ledger has a schema version (`ledger.py:18`). The vocabulary has none; STORE §3 states Datomic's never-reuse rule, which the code does not enforce | **Partial** |
| P7 Labels per taxonomy, over time, with hierarchy | `loci.label` is one text (`vocabulary.py:216`). An entity's label is an unweighted vote over its sightings (`things.py:314-318`). A label mismatch forbids joining (`things.py:121`, `221-223`), so a thing whose detector flips car→truck **splits** (probe 2). There is no label history or interval query | **Missing** |
| P8 Collections | None. `loci.member_of` is listed in STORE §3 (STORE.md:66) but is not in `CORE` (`vocabulary.py:210-286`). Pins are named standing queries (`vocabulary.py:214-215`) | **Not needed** (see §5) |
| P9 Record time, queries, transactions | Bitemporal claims, an as-of resolve, SQLite transactions (`ledger.py:89-98`), append-only triggers (`ledger.py:39-42`) | **Has; better than USD** |
| Export (STORE §9 "raw … OpenUSD with one layer per producer plus a layer of beliefs") | JSON and PLY only (`export.py:41-60`, `cli.py:107-110`). DESIGN.md:146 still lists `loci export --usd` | **Not built**; the planned mapping is also semantically wrong (R7) |

### 3.2 Confirmed by running loci (probe, scratchpad store)

`scratchpad/usd_probe/probe.py` uses loci's own test helpers (`tests/scenes.py`) against a store under the scratchpad.

1. **`loci.same_as` on entity handles is ignored.**
   - A bench on day 1 and day 2 (moved 3 m) is one thing, `bench-684b`, with motion "moved". After
     `same_as(entity:bench-684b, entity:bench-684b, p=0)` nothing changes.
   - Two cars seen 10 min apart are two things, `car-5bac` and `car-c52f`. After
     `same_as(entity:car-5bac, other=entity:car-c52f, p=0.99)` they are **still two things**. The same claim written on
     the two sighting regions joins them at once (`car-c52f`, 2 sightings).
   - The MCP guide tells agents "'these two are the same car' -> loci.same_as with p" (`mcp_server.py:49`), and
     `entities()` shows only entity handles (`entities.py:28-30`), so an agent following the docs gets silently ignored.
2. **A label that changes splits the thing.** A car sighting at 10:00 and a "truck" sighting at the same spot at 10:05
   become `car-3f00` and `truck-4ef9`.
3. **Timed positions collapse, and a time argument is silently ignored.** Two `loci.position` claims on `beacon`, at
   [0, 0, 0] valid 10:00–10:01 and at [10, 0, 0] valid from 10:05, give `at("beacon")` = [10, 0, 0]. So does
   `at("beacon", at="10:00:30Z")`: the unknown `at=` kwarg is accepted and ignored (`queries.py:103-208` never checks
   kwargs), and the earlier claim was dropped by `Trust.usable`.
4. **An extension state that changes has no time-aware read.** `acme.door_state` "open" from 10:00 and "closed" from
   10:05 can only be listed raw with `claims(attribute=…)`.

---

## 4. Recommendations, ranked

The three rules: **F** future-proof, **S** simple, **E** elegant.

### R1 (high, medium). One rule for "the value at time t", with interpolation declared per attribute

This takes USD's time samples and default, interpolation by type, value blocks, pre-time, and spline-style per-segment
interpolation with "none" extrapolation. USD falls short in two places, and loci should do better:

- USD's interpolation is stage-wide, so loci should declare it **per attribute**.
- USD holds values forever outside the samples, so loci should report **unknown** outside the evidence, except for
  things that stay put.

**Claim layer: no new concept.** A claim's *time* is:
- its `valid_from`/`valid_to`, when given;
- otherwise, for a claim about evidence or a region, its photo's time (`frames.times`);
- otherwise, none: the claim is untimed, like a USD default.

`valid_to` acts as a value block from that instant. Timed claims win over untimed ones at the times they cover, as
USD's time samples beat the default.

**Vocabulary.** Add `interpolation: "held" | "linear" | "none"` to `Attribute` (`vocabulary.py:36-44`).
- Core values: `loci.label` held; `loci.position` linear; `loci.sighting`, `loci.clock` and `loci.motion` none, since
  they are events.
- Extensions default to held; R4 lets producers declare otherwise.
- The generated `docs/reference.md` gains the column for free.

**Trust fix.** Add the claim's time to the key in `Trust.usable` (`trust.py:47-48`). Then claims about different times
never replace each other, and among claims about the *same* time the latest recorded still wins.

**Things resolver.** Add `Things.at(entity, t)`. Its interpolation follows the motion class the resolver already
computes (`things.py:325-351`):

| Class | Between samples | Before the first sighting | After the last sighting |
| --- | --- | --- | --- |
| static | held (combined place) | unknown, unless an earlier photo saw the spot empty (then "absent", from `changes`' ray test) | held, with `age_s` since last seen |
| moved (between visits) | held from each sighting to the next; inside a change window the answer gives both `before` and `after` (pre-time) and `changed_between: [t1, t2]` | unknown | held, with `age_s` |
| moving | linear between the bracketing sightings when the gap is at most a horizon (for example 30 s); the interval widens by `MANOEUVRE_MPS × min(Δt to either sample)` (`things.py:34` already has the constant) | unknown | unknown after a short horizon (spline "None" extrapolation) |

**Robot over time.** A `device:<handle>` subject located at time t is the robot's body interpolated along
`camera_path`. The fitted positions and 95% radii already exist.

**Queries.** All use the existing `when()` (`queries.py:141-143`):
- `at(subject, at=t, attribute=None)`: a position by default, or any attribute's value at t.
- `measure(a, b, at=t)`: the distance at one time.
- `measure(a, b, since=, until=)`: a series at the union of both subjects' sample times, the closest approach, and the
  windows where either is unknown.
- Every query **refuses unknown kwargs**, listing the allowed ones (a `LociError` like the existing ones), so `at=` is
  never silently ignored again.

**Questions it answers.**
- Distance between objects over time.
- How objects moved and changed.
- Where the robot was at t.
- Was X there when I passed.
- It also makes STORE §7's example true.

**Size.** About 250 lines plus tests: things, measure, queries, vocabulary, trust.

**Rules.**
- F: generic over any attribute, today's and future producers'.
- S: no new noun; it finally reads two fields already stored.
- E: one resolution rule for every attribute, and `at`/`measure` mirror it.

Example 1:

```
query("measure", "car-5bac", "device:drone", since="2026-09-24T10:00:00Z", until="2026-09-24T10:10:00Z")
→ {"a": "car-5bac", "b": "drone",
   "series": [{"t": "10:02:01", "distance_m": 18.4, "interval_m": [17.1, 19.8], "a_is": "seen", "b_is": "photo"},
              {"t": "10:02:05", "distance_m": 6.2,  "interval_m": [5.1, 7.4],   "a_is": "seen", "b_is": "photo"},
              {"t": "10:02:09", "distance_m": 21.7, "interval_m": [19.0, 24.5], "a_is": "between sightings 4 s apart (linear)", "b_is": "photo"}],
   "closest": {"t": "10:02:05", "distance_m": 6.2, "interval_m": [5.1, 7.4]},
   "unknown": [{"from": "10:02:13", "to": "10:09:40", "why": "car-5bac not seen for 447 s; a moving thing is not interpolated over more than 30 s",
                "fix": ["a sighting of car-5bac in that window"]}]}
```

Example 2:

```
query("at", "front-door", attribute="acme.door_state", at="2026-09-24T10:03:00Z")
→ {"subject": "front-door", "attribute": "acme.door_state", "value": "open", "interpolation": "held",
   "from": "10:00:00 (c-…, robot)", "next": {"t": "10:05:00", "value": "closed"}}
```

### R2 (high, small). Anchor identity claims written on entity handles to their sightings

This is a bug fix, motivated by USD's rule that opinions are authored at stable paths and a rename needs an explicit
mapping (relocates). Entity handles are *beliefs*: they are recomputed, and derived from a label and the first
sighting (`things.py:70-71`). Sightings are evidence-anchored and permanent.

- **When writing.** If `loci.same_as`, `loci.label` or `loci.note` names an `entity:` handle (as subject or as
  `other`), `place.claim` records it against sighting regions as believed at that record time, and the answer echoes
  them. For `same_as` between two entities, use the boundary pair: the last sighting of the earlier entity and the first
  sighting of the later one. That is exactly the pair `_weight` tests (`things.py:301`). For a label or note, use every
  sighting of the entity.
- **Refusal.** A claim on a handle that no longer resolves is refused with the current handles listed. That uses the
  existing aliasing (`things.py:160-163`).
- **Label vote.** Make the entity label vote trust-weighted, counting each family once (STORE §4's own rule). A person's
  "truck" should not lose to five sightings from one detector (`things.py:314-318`).
- **Docs.** Update `mcp_server.py:49`, `docs/conventions.md` and the agenda text to match.

**Questions it answers.** "Is the car we saw 10 min ago the same car?": the agent's answer finally changes the belief.

**Size.** About 60 lines plus a test that reproduces probe 1.

**Rules.**
- F: records stay evidence-anchored, so better trackers keep their meaning.
- S: no new concept.
- E: every identity claim ends up on the same kind of subject.

### R3 (medium-high, small). `assume=`: hypothetical claims at query time (session layer, variant selection, muting)

Every query, and `view`, takes `assume=[draft claims]`. The drafts are validated like any claim and appended after the
as-of filter in `Known` (`beliefs.py:41-56`), attributed to a pseudo-producer `assumed` with weight 1. They are
**never written**. The answer carries `"assuming": [...]`, so a hypothetical answer is never mistaken for a belief.

One mechanism covers what USD does with three:

| USD | `assume=` |
| --- | --- |
| Session layer | Any unsaved claims |
| Variant selection | `loci.same_as` p=1 or p=0 flips an identity hypothesis; `loci.retract` of a disputed link shows the islands un-merged |
| `MuteLayer` | `loci.trust {weight: 0}` on `producer:<family>` |

**Questions it answers.**
- "If they are the same car, how fast and far did it go?"
- "Without the new detector, is the truck still there?"
- "If that place match is wrong, where have I been?"

**Size.** About 80 lines. `queries.resolve` gains `assume`, and `Known` accepts extra rows.

**Rules.**
- F: works for any claim type, now and later.
- S: no new noun; the record stays untouched (STORE's append-only rule stays literal).
- E: the interface mirrors the claim layer.

Example:

```
query("velocity", "car-c52f", assume=[{"attribute": "loci.same_as", "subject": "car-5bac", "value": {"other": "car-c52f"}, "uncertainty": {"p": 1}}])
→ {"entity": "car-c52f", "speed_mps": 0.047, "interval_mps": [0.031, 0.063], "seconds": 600.0,
   "average_over": "600 s between two sightings", "identity_p": 1.0,
   "assuming": ["loci.same_as car-5bac = car-c52f (p 1), not recorded"]}
```

This tells the agent that motion cannot settle the question: 28 m in 10 min is plausible for a parked-then-moved car.
It should compare the crops and then write a real `same_as` (made effective by R2).

### R4 (medium, small-medium). Declared extension attributes (codeless schemas plus versioned names)

Add a declaration `loci.attribute` about `place`. Its value is
`{attribute: "acme.door_state", interpolation: "held"|"linear"|"none", unit?, values?: [...], about?: [subject kinds], describe}`,
and the latest declaration for each attribute wins.

- **Validation.** Later claims of that attribute are checked against the declaration (`vocabulary.attribute`,
  `vocabulary.py:289-307`).
- **Discovery.** Declared attributes appear in `view(kind='guide')` and `describe()`, so an agent discovers
  `acme.door_state` exists and what it means.
- **Versioning.** Changing `unit` or `values` incompatibly is refused with "declare `acme.door_state_2`". That is USD's
  `FooAPI_1` family and version rule, and it makes STORE §3's "a retired name is never reused" enforceable.
  Interpolation may change, since it is interpretation rather than data.
- **Not borrowed.** USD's grouping of properties into applied API schemas: loci's one-attribute-per-name, with the
  `RELATES` instance keys, already covers multiple instances, and agents gain nothing from bundles.

**Questions it answers.** "How objects changed over time" beyond position (states, battery, door, lights), through R1's
`at(attribute=)`.

**Size.** About 100 lines.

**Rules.**
- F: new sensors describe themselves; no loci release is needed.
- S: one declaration attribute, and declarations are already a concept.
- E: the vocabulary becomes data, like codeless schemas.

### R5 (medium, medium). Labels: taxonomy, time, hierarchy (UsdSemantics)

- **Class and state.** Keep `loci.label` as the *class* taxonomy, the only one that gates identity. Anything that
  describes a state or action ("open", "parked", "carrying a box") is a declared held attribute (R4), not a label. It
  then no longer splits things, and USD's "actions or states … may vary over time" is served by R1.
- **Hierarchy-aware gate.** Replace the hard label gate (`things.py:121`, `221-223`) with one that knows the
  hierarchy, as UsdSemantics authors `["sedan", "car", "vehicle"]`.
  - Labels that share a parent in a small built-in table (car, truck, van, bus → vehicle; person, cyclist → person)
    multiply the likelihood by a confusion factor (for example 0.2) instead of zero.
  - Labels with no shared parent stay forbidden.
- **Label history.** `entities()` reports `label` plus `label_history` when sightings disagree over time, using held
  samples.
- **Interval semantics** for `find(text, since=, until=)`: the value at `since` plus the samples inside, exactly
  `UsdSemanticsLabelsQuery`'s interval rule.

**Questions it answers.**
- "Same car?" when detectors flip car/truck (probe 2).
- "Was there a truck in the yard between 10:00 and 10:10?"

**Size.** About 120 lines plus tests.

**Rules.**
- F: the parent table is data and can later be a declaration.
- S: one gate change and one query option.
- E: identity uses class; everything else is an attribute over time.

### R6 (low-medium, small). Kind defaults as declarations (specializes: the weakest opinion)

Add a declaration `loci.kind {label, moves: "itself"|"movable"|"never", typical_speed_mps?}` on `place`. It overrides
the built-in tables (`things.py:28-39`), which become the fallback, as USD's specializes and schema fallbacks are the
weakest opinions. It fixes robots whose world holds unlisted movers (forklift, robot, cart, scooter). Those are
currently treated as furniture that never moves while watched (`things.py:83-85`), so a moving forklift re-appears as a
new thing every few seconds.

**Questions it answers.** "Same X as before?" and "how fast did X go?" for any kind.

**Size.** About 40 lines.

**Rules.** F and S yes; E yes, since the vocabulary for kinds becomes data like R4.

### R7 (low, small-medium, defer until a consumer exists). The raw USD export: what is correct, if built

**Worth building now?** No.
- No agent question is answered better through USD.
- loci already has JSON, PLY and a three.js world page (`world.py`).
- botyard simulates in MuJoCo, not Isaac Sim.

Build it when a concrete consumer appears: replaying a robot's believed world in Isaac Sim or Omniverse, or a person in
usdview or Blender. The Stage Recorder and IoT-twin practice (P9) shows this is how the ecosystem uses USD:
time-sampled *overrides* for display, with history kept elsewhere.

**How.** Write `.usda` text with the **standard library** (about 200 lines).
- The grammar is part of Core Spec 1.0.
- `usd-core` stays a dev extra used only by a test that opens the file.
- `usd-core` must not be a runtime dependency: it has no Linux aarch64 wheel, so it will not install on a Jetson or
  Raspberry Pi, and loci runs on the robot.

**Fix the docs first.** STORE §9 ("one layer per producer plus a layer of beliefs") and STORE §12 describe a mapping
that USD composition would get wrong. Samples from different layers are never merged, and the strongest layer's whole
series wins (P1). The composed stage would show one producer's track, not the belief, which loci computes by fusion.

**Minimal correct mapping** (one file per `as_known_at`, as Nucleus checkpoints are one immutable file per version):

| loci | USD |
| --- | --- |
| Export record time, store, epoch | `customLayerData = {"loci:asKnownAt": …, "loci:epoch": <ISO time of time code 0>, "loci:format": "loci-usd", "loci:version": 1}` |
| Units, axes | `metersPerUnit = 1`, `upAxis = "Z"` (body axes x forward, y left, z up); `timeCodesPerSecond = 1`, time code = seconds from the island's first photo (as `world.py:62-71` already does) |
| Island | one `def Xform "island_<h>"` per island. Islands with **no** relation get no relative transform and `bool loci:related = false`, since USD cannot express "unknown" |
| Thing (entity) | `def Xform "<handle>" (kind = "component", prepend apiSchemas = ["SemanticsLabelsAPI:class"])`; `double3 xformOp:translate.timeSamples` at sighting times; `token visibility.timeSamples` for presence ("invisible" before first seen, between far-apart sightings of a moving thing, and after "gone"); `token[] semantics:labels:class` (time-sampled only if it changes); `double loci:sigmaM.timeSamples`; `token loci:motion`; `string loci:handle` |
| Held motion (moved things) | an extra sample at `t − 0.001` repeating the old place, since USD cannot declare held interpolation per attribute and splines are scalar-only |
| Robot path | `def Xform "robot"` with time-sampled `xformOp:translate` and `xformOp:orient` at photo times, and `double loci:radiusM.timeSamples` (95% radius) |
| Identity hypotheses | custom properties `double loci:sameAs:<other_handle> = 0.62` on the thing. **Not variants**: they are pairwise, overlapping and carry p (see §5) |
| Producers (optional) | one sublayer per producer family with its raw sightings under **disjoint** paths `/World/sightings/<family>/<region-hash>`, so composition unions rather than overrides; muting a sublayer in usdview hides that producer. Never opinions on the belief prims |
| Uncertainty beyond sigma, record time, retractions | not representable; stays in loci (`why`, `history`, `as_known_at`) |

**Questions it answers.** None for agents; this serves people and simulators.

**Rules.**
- F: a spec'd text format, no binary dependency.
- S: only if a consumer exists.
- E: an export, never a second model.

### R8 (low, small). Clock drift as a layer offset

Extend `loci.clock_offset` from `{s}` to `{s, at?, ppm?}`, so that `true = reading − s − ppm·1e-6·(reading − at)`. That
is USD's `(offset, scale)` layer offset, written with an anchor time because device readings are absolute. STORE §7
promises drift, but `frames.py:110-123` handles an offset only. It matters for long missions and for sightings shared
between robots, where timing drives speed plausibility and so identity. It is estimable in the existing frames fit.

**Size.** About 30 lines.

---

## 5. What not to adopt

- **USD as the record.** This confirms STORE §12, for three reasons:
  - There is no record time (re-authoring replaces).
  - There is no query language or spatial index.
  - `SdfChangeBlock` batches notifications but is not a transaction.

  Omniverse itself keeps history in Nucleus checkpoints and time-series databases outside USD (P9).
- **LIVERPS-style strength ordering as the trust model for observations.** Strength is decided by arc type and layer
  order, and the strongest layer's *whole time series* replaces weaker ones. Sensor evidence needs precision-weighted
  fusion, and "the same family counts once" (`trust.py:40-49`). loci already applies strongest-wins exactly where it
  fits: single-valued facts (`Trust.best`, `trust.py:51-54`) and declarations (latest wins, `beliefs.py:63-71`). A
  strength *order* also cannot be learned from outcomes the way `scorecard` adjusts weights.
- **Variant sets as the store of identity hypotheses.**
  - Variants are discrete, mutually exclusive and selected, with no probability.
  - loci's hypotheses are pairwise and overlapping ("car-3 = car-5", "car-5 = car-7"), so encoding them as variants
    explodes combinatorially.
  - What is worth having from variants is *answering under a selection*, which `assume=` (R3) gives without a new noun.
- **Value clips as a storage scheme.** loci's record is one SQLite file with indexes, and chunked files would break
  "truth in one boring format". The real lesson (open only the time window you need; a manifest of what varies there)
  belongs in `cache/`, if and when full re-resolution per query (`queries.py:106`) becomes too slow on long missions.
- **Splines (Bezier or Hermite).** They are artist-authored smooth curves for scalar types. A tracker's motion model
  with covariance is the right tool for a sensed trajectory.
- **Held extrapolation as USD does it.** Returning the first value before the first sample, and the last for ever
  after, would make loci assert where a moving car was an hour after it left. The spline "None" extrapolation is right
  for moving things (R1).
- **Stage-wide interpolation.** USD's own weakness: loci should declare interpolation per attribute (R1, R4).
- **Collections, relationships and kind hierarchies as stored structure.** Relationships and collection rules are
  uniform (they cannot vary over time), and loci's rule is that relations are computed by queries, not stored. Named
  groups are pins or `find` filters. The `loci.member_of` promised in STORE §3 should be dropped or defined as a
  declaration; today it does not exist in code.
- **Applied API schemas as bundles of attributes.** loci's per-attribute namespaces plus `RELATES` instance keys already
  do the job. Only the *codeless declaration* is worth taking (R4).
- **`usd-core` in the core or at runtime.** It has no Linux aarch64 wheel, so it will not install on typical robot
  computers. It is a large binary; TOST is fine, but the dependency buys nothing the text format does not.
- **Omniverse live layers and Nucleus.** They need a central server; loci is "one store per robot, nothing central".
- **Primvars** (spatial interpolation over geometry). Not relevant.

---

## 6. Open questions and uncertainties

1. **Interpolation horizon for moving things.** At what gap does linear interpolation between sightings stop being
   honest (30 s? speed-dependent?). This needs a botyard sweep with truth; the constant should be justified the way
   Khronos's 1 m threshold is.
2. **Timed versus untimed claims.** Should an untimed claim hold at all times when timed claims also exist (USD: the
   time samples win outright), or only where no timed claim covers t? I propose the latter, but it needs one test
   scenario each way.
3. **Will agents use `assume=`?** It should be measured in the e2e suite: does an agent with `assume` settle "same
   car?" more often, or with fewer calls, than one without?
4. **Resolve cost.** Every query rebuilds all beliefs (`queries.py:69-82`), and R1's series queries will multiply the
   calls to `locate`. A patrol of a few thousand frames should be timed before choosing between an incremental cache
   (STORE §5) and a windowed resolve (the value-clips idea).
5. **The R2 anchor choice.** Is the boundary pair of sightings the right anchor when the tracker later re-splits an
   entity the agent named? A retraction and rewrite covers it, but the claim echo should show the anchors.
6. **Unverified.** The full text of Core Spec 1.0 (I read the announcement and blog, not the spec); whether Nucleus
   skips checkpoints during live sync; the exact version where `BlockAnimation` and `PreTime` landed (documented in the
   26.x dev docs; the version was not checked).
7. **Export consumer.** Is there a concrete reader (an Isaac Sim replay of the believed world, or a person's usdview)?
   Without one, R7 should stay unbuilt.
