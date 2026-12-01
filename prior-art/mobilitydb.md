# MobilityDB / MEOS / PyMEOS: what loci should learn

Researcher: MobilityDB, MEOS and PyMEOS. Date: 2026-09-24. loci read in the loci repository (HEAD `1185daf`).
Every claim about MobilityDB links a source. Anything I could not confirm is marked **unverified**.

**Summary.** MobilityDB's lasting idea is **lifting with synchronization**. A value that changes over time is a
function of time: instants, sequences with an interpolation, and sets of sequences with gaps between them. Any operation
on two such values is evaluated only at the instants both hold, with turning points and threshold crossings added.
Outside those instants the answer is null. Since a pull request merged on 17 September 2026 it is explicitly *unknown*.
loci has none of this in code, although STORE.md §7 says it does. `at` and `measure` take no time. A moving thing is
placed at its latest sighting, however old. So "the distance between A and B over time", "when were they within 5 m",
"how close did the car come" and "where did the robot stop" cannot be answered today. The fix is not MEOS itself: its
wheels have no Windows build, it links GPL code and it carries no uncertainty. The fix is one small NumPy "timeline"
mechanism in loci's resolver layer, with Monte Carlo intervals, the "unknown" rule and possibly/definitely verdicts.
It surfaces as a time argument on existing queries, plus a stays (stops) section.

---

## 1. The system in brief

- **What it is.** [MobilityDB](https://github.com/MobilityDB/MobilityDB) is a PostgreSQL/PostGIS extension that adds
  temporal types (a value as a function of time) and about a thousand lifted operations on them
  ([TODS 2020 paper, Zimányi, Sakr, Lesuisse](https://doi.org/10.1145/3406534)). Since 1.1 (2022) its core is
  **MEOS**, a standalone C library ([libmeos.org](https://libmeos.org/)). MEOS has bindings for Python (PyMEOS), Java,
  Rust, Go, .NET and JS, plus DuckDB ([MobilityDuck](https://arxiv.org/pdf/2510.07963)).
- **Maturity.** 1.3.0 added `tgeometry`, `tcbuffer`, `tpose` and `trgeometry`; the latter three are marked
  experimental ([releases](https://github.com/MobilityDB/MobilityDB/releases)). The master manual is
  [1.4](https://mobilitydb.github.io/MobilityDB/master/) and adds pose chains, temporal point clouds and an Extended
  Kalman filter. Development is active (PR [#2765](https://github.com/MobilityDB/MobilityDB/pull/2765), merged
  2026-09-17). It is an OSGeo *community* project, developed at ULB Brussels
  ([OSGeo](https://www.osgeo.org/projects/mobilitydb/)).
- **Licence.** PostgreSQL licence for MobilityDB and MEOS
  ([LICENSE.txt](https://raw.githubusercontent.com/MobilityDB/MobilityDB/master/LICENSE.txt),
  [MEOS licence](https://libmeos.org/project/licence)). However:
  - MEOS requires GEOS, PROJ, JSON-C and **GSL** ([installation](https://libmeos.org/project/installation)). GSL is
    GPL ([gnu.org/software/gsl](https://www.gnu.org/software/gsl/)).
  - The repository vendors PostGIS's `liblwgeom` ([postgis/](https://github.com/MobilityDB/MobilityDB/tree/master/postgis)).
    PostGIS is GPL-2.0-or-later.
  - Whether a MEOS binary is GPL-encumbered is **unverified legally**, but it is a real risk for loci's "no GPL in the
    core" rule.
- **Platforms.** MEOS supports "Linux (other UNIX-like systems may work, but remain untested)"
  ([installation](https://libmeos.org/project/installation)). The latest `pymeos-cffi` (1.2.0, 2024-12-01) ships
  wheels only for manylinux x86_64 and macOS 14 arm64, with no Windows wheel
  ([PyPI](https://pypi.org/project/pymeos-cffi/#files)). `pymeos` itself is at 1.2.1
  ([PyPI JSON](https://pypi.org/pypi/pymeos/json)).
- **Users.** Fleet, AIS (ships), aviation and GTFS analytics
  ([example: aviation + Grafana](https://www.mdpi.com/2673-4591/28/1/17)).

---

## 2. Patterns and techniques

### P1. Temporal values: subtypes, interpolation, bounds, normalization, gaps

- **Subtypes** ([manual ch. 4](https://mobilitydb.github.io/MobilityDB/master/ch04.html)):
  - **instant**: "the value at a time instant";
  - **sequence**: "the evolution of the value during a sequence of time instants";
  - **sequence set**: "a set of sequences, where the values between these sequences are unknown".
  - The sequence set is how MobilityDB represents **gaps**.
- **Interpolation.** There are three kinds:
  - **discrete**: "value is unknown between successive instants";
  - **step**: constant until the next instant;
  - **linear**.
  - Which types allow which:
    - `tbool`, `tint` and `ttext` are step or discrete.
    - `tfloat`, `tgeompoint` and `tgeogpoint` allow step or linear.
    - `tgeometry` and `tgeography` (any shape) allow only discrete or step.
    - `tcbuffer`, `tpose` and `trgeometry` allow linear.
- **Bounds.** Inclusive `[` and exclusive `(`. Between consecutive instants a span is "lower inclusive and upper
  exclusive, unless they are the first or the last instants". Discrete and single-instant sequences must be inclusive
  at both ends.
- **Validity** ([ch04s03](https://mobilitydb.github.io/MobilityDB/master/ch04s03.html)):
  - "In a sequence value, the timestamps of the composing instants must be different and ordered."
  - "In a sequence set value, the composing sequence values must be non overlapping and ordered."
  - Anything else raises an error.
- **Normalization.** Consecutive instants merge when possible: three step instants with one value become two, and
  collinear linear instants merge "if the linear functions defining the evolution of values are the same". Adjacent
  sequences in a set merge too.
- **Gaps at construction** ([ch04s07](https://mobilitydb.github.io/MobilityDB/master/ch04s07.html)):
  - Signature: `ttypeSeqSetGaps(ttypeInst[], maxt interval=NULL, maxdist float=NULL, interp text='linear') → ttypeSeqSet`.
  - Rule: "a gap is introduced between sequences of the result whenever two consecutive input instants have a time gap
    or a distance greater than these values".
  - Example: `tbigintSeqSetGaps(ARRAY['1@01-01','3@01-02','4@01-03','5@01-05'], '1 day', 1)` returns
    `{[1@01-01], [3@01-02, 4@01-03], [5@01-05]}`.
- **Streaming append and out-of-order data** ([ch05](https://mobilitydb.github.io/MobilityDB/master/ch05.html),
  [temporal_modif.c](https://raw.githubusercontent.com/MobilityDB/MobilityDB/master/meos/src/temporal/temporal_modif.c)):
  - `appendInstant(ttype, ttypeInst, interp)` and the aggregate `appendInstantAgg(inst, interp, maxdist, maxt ORDER BY inst)`
    split into a sequence set when either threshold is exceeded.
  - An instant not after the last one fails with "Timestamps for temporal value must be increasing".
  - Out-of-order fragments go through `insert(t1, t2, connect=true)` and `update(t1, t2, connect)` (upsert), and are
    removed through `deleteTime(t, time, connect)`. `merge(t1, t2)` refuses two values that differ at a shared
    timestamp (an error), except for `tgeometry`, whose values are unioned.

### P2. Lifting with synchronization, and "unknown" where values share no time

- **Lifting.** Apply an ordinary operation "at each instant, which yields a temporal value as result".
- **Synchronization.** The result is defined "on the intersection of the temporal extents of the operands; if the
  temporal extents are disjoint, then the result is null"
  ([ch04s04](https://mobilitydb.github.io/MobilityDB/master/ch04s04.html)).
- **Implementation** ([lifting.c](https://raw.githubusercontent.com/MobilityDB/MobilityDB/master/meos/src/temporal/lifting.c)):
  - One generic engine, `tfunc_temporal_temporal`, takes a `LiftedFunctionInfo`.
  - It synchronizes both operands onto the union of their instants within the shared time.
  - It first runs a bounding-box test, which returns NULL when the periods do not overlap.
  - It optionally adds "intermediate points between synchronized instants … to take into account the crossings or the
    turning points (or local minimum/maximum)".
  - This single mechanism serves hundreds of operators.
- **New semantics, 2026-09-17** ([PR #2765](https://github.com/MobilityDB/MobilityDB/pull/2765), merged):
  - Verbatim: "A relationship between two temporal values is a question about the instants they share: each value
    states where it stands at the instants it holds, and nowhere else."
  - Ever/always relationships now return **-1 (unknown)** when the values share no instant.
  - Discrete sequences are evaluated at their actual instants, not their bounding spans. Two sightings series that
    interleave in time share no instants, so their relation is unknown.
  - The PR changed about 9,900 test answers from false to unknown.
  - This matches loci's own rule, "unknown, with what would settle it". MobilityDB reached it the hard way.

### P3. Temporal distance, nearest approach, shortest line

All from [ch08s04](https://mobilitydb.github.io/MobilityDB/master/ch08s04.html) and
[temporal_spatial_p2.xml](https://raw.githubusercontent.com/MobilityDB/MobilityDB/master/doc/temporal_spatial_p2.xml).

- **Temporal distance `{geo,tgeo} <-> {geo,tgeo} → tfloat`.** Example: two points crossing give
  `[1@01-01, 0@01-02, 1@01-03)`.
  - The minimum instant 01-02 is **added** although neither input has an instant there.
  - The manual notes that the true distance "is a root of a quadratic function". The result is therefore "a linear
    approximation", exact at the instants and at the turning point.
- **Turning point** ([tgeo_distance.c](https://raw.githubusercontent.com/MobilityDB/MobilityDB/master/meos/src/geo/tgeo_distance.c),
  `tgeompointsegm_distance_turnpt`):
  - For two linear segments, the time of minimum distance is a closed-form fraction of the segment.
  - The fraction is clamped to the open interval (0, 1).
  - Turning points are added only when either operand is linear.
- **Nearest approach distance `|=|`** returns "the smallest distance ever". It can drive nearest-neighbour search
  through GiST or SP-GiST. When one side is an `stbox` carrying a period, only that period counts, and the result is
  NULL if nothing falls in it.
- **`nearestApproachInstant(a, b) → tgeo`** is the instant of the first operand at the closest approach. It "will only
  return the first instant that it finds if there are more than one", and "the resulting instant may be at an exclusive
  bound".
- **`shortestLine(a, b) → geo`** returns the segment joining the two nearest points; again only the first.
- **Speed-up.** `nad_tgeo_tgeo` keeps a "time-synchronous running minimum" pruned by a per-segment bounding-box lower
  bound, so it never builds the whole distance series.

### P4. Temporal predicates: `tDwithin`, ever/always, `whenTrue`

- **`tDwithin({geo,tgeo},{geo,tgeo},float) → tbool`** ([temporal_spatial_p2.xml](https://raw.githubusercontent.com/MobilityDB/MobilityDB/master/doc/temporal_spatial_p2.xml)).
  - Example: a linear point against a step point gives `{[f@01-01, t@01-02, t@01-04], (f@01-04, t@01-05]}`.
  - The switches fall at the **exact** times the distance crosses 1.
  - In [tspatial_tempspatialrels.c](https://raw.githubusercontent.com/MobilityDB/MobilityDB/master/meos/src/geo/tspatial_tempspatialrels.c),
    `tdwithin_tgeo_tgeo` synchronizes with no crossings. Then, per segment, it solves "distance(seg1(t), seg2(t)) = d",
    a quadratic, and `tdwithin_add_solutions` emits 0, 1 or 2 switch points.
- **Ever/always forms** return a boolean ([ch08s05](https://mobilitydb.github.io/MobilityDB/master/ch08s05.html)):
  `eDwithin`, `aDwithin`, `eIntersects`/`aIntersects`, `eContains`/`aContains`, `eDisjoint`, `eTouches`, and so on.
- **`whenTrue(tbool) → tstzspanset`** ([temporal_alpha.xml](https://raw.githubusercontent.com/MobilityDB/MobilityDB/master/doc/temporal_alpha.xml)).
  - Example: `whenTrue(tfloat '[1@01-01, 4@01-04, 1@01-07]' #> 2)` returns `{(2001-01-02, 2001-01-06)}`.
  - The endpoints are exact crossing times, exclusive.
  - Temporal booleans combine with `&`, `|` and `~`.
  - Temporal comparisons are `#=`, `#<` and the like; ever/always comparisons are `?=`/`%=`
    ([temporal_types_p2.xml](https://raw.githubusercontent.com/MobilityDB/MobilityDB/master/doc/temporal_types_p2.xml)).

### P5. Restriction

All from [temporal_types_p2.xml](https://raw.githubusercontent.com/MobilityDB/MobilityDB/master/doc/temporal_types_p2.xml)
and [temporal_spatial_p2.xml](https://raw.githubusercontent.com/MobilityDB/MobilityDB/master/doc/temporal_spatial_p2.xml).

- By time: `atTime(ttype, times)`, `minusTime(ttype, times)`, and `beforeTimestamp`/`afterTimestamp(ttype, t, strict)`.
- By value: `atValues`/`minusValues`, and `atSpan`/`atSpanset` for numbers.
- By region: `atGeometry(tgeom, geometry)` and `minusGeometry`.
  - The region test is in 2D, keeping Z.
  - A trip is cut exactly where it enters and leaves the region. Example: a trip through a unit square returns
    `{[POINT(1 1)@01-02, POINT(2 2)@01-03]}`.
- Composition gives the agent-style questions: "when was it inside X" is `whenTrue(tIntersects(p, X))` or the time span
  of `atGeometry(p, X)`.

### P6. Derived motion

Accessors from [temporal_spatial_p1.xml](https://raw.githubusercontent.com/MobilityDB/MobilityDB/master/doc/temporal_spatial_p1.xml):

- `speed(tpoint) → tfloat`: a sequence set with **step** interpolation, one speed per segment; it requires linear
  interpolation.
- `cumulativeLength(tpoint)`: continues across gaps, so it stays flat over a gap.
- `length`.
- `azimuth(tpoint)`: radians, over time.
- `bearing(tpoint, point) → tfloat`.
- `angularDifference`.
- `direction(tpoint)`: start to end.
- `twCentroid`: the time-weighted centroid.
- `getX`/`getY`/`getZ`.
- `trajectory(tpoint)`: the geometry of the path.

### P7. Stops

- **Signature.** `stops(tpoint, maxdist float=0.0, minduration interval='0 minutes') → tpoint`.
- **Definition.** "Extract … the subsequences where the point stays within an area with a specified maximum size for at
  least the given duration". Stops come in time order, "each begins at the earliest instant from which the value stays
  within an area of the maximum size". The computation is 2D.
- **Implementation.**
  - In [temporal.c](https://raw.githubusercontent.com/MobilityDB/MobilityDB/master/meos/src/temporal/temporal.c),
    `tfloatseq_stops_iter` grows a window while its value range (`mrr_distance_scalar`, max minus min) is ≤ `maxdist`.
    It keeps the window if the last instant minus the first is ≥ `mintunits`.
  - For points, the geometric quantity compared with `maxdist` is **unverified**. I could not locate the point iterator
    in the current tree; my recollection is the diameter of a minimum rotated rectangle.
  - 1.3 RC1 notes an "enhanced stops function" ([releases](https://github.com/MobilityDB/MobilityDB/releases)).
- **Limit.** Stops assume dense sampling. They return only the observed extent of a stop, never the bound implied by
  the next observation.

### P8. Simplification

From [temporal_types_analytics.xml](https://raw.githubusercontent.com/MobilityDB/MobilityDB/master/doc/temporal_types_analytics.xml)
and [temporal_analytics.c](https://raw.githubusercontent.com/MobilityDB/MobilityDB/master/meos/src/temporal/temporal_analytics.c):

- `minDistSimplify(t, mindist)` and `minTimeDeltaSimplify(t, mint)` drop instants closer than a distance or time.
- `maxDistSimplify(t, maxdist, syncdist=true)` is single-pass. `douglasPeuckerSimplify(t, maxdist, syncdist=true)` is
  recursive.
- With `syncdist=true`, the error is the **synchronized Euclidean distance**: the observed position against the
  interpolated one at the same timestamp. This keeps a stop or a speed change that pure geometric Douglas-Peucker
  would erase.

### P9. Cleaning and similarity (analytics chapter)

- **`extendedKalmanFilter(tgeompoint, gate, q, variance, to_drop=true)`.** A constant-velocity EKF with a Mahalanobis
  gate. Outliers are dropped, or replaced by the prediction.
- **Similarity:** `frechetDistance`, `dynTimeWarpDistance`, `hausdorffDistance`, `lcssDistance`, plus `…Path` variants
  that return correspondence pairs.

### P10. Aggregates, tiling, boxes, indexes

- **Aggregates** ([temporal_types_aggregation.xml](https://raw.githubusercontent.com/MobilityDB/MobilityDB/master/doc/temporal_types_aggregation.xml)):
  - `tCount` (how many values exist at each instant);
  - `extent` (a `tstzspan`, `tbox` or `stbox`);
  - `tAnd`/`tOr`, `tMin`/`tMax`, `tSum`/`tAvg`;
  - windowed `wCount`/`wMin`/`wAvg` over `[t−w, t]`;
  - `tCentroid` (a moving group's centre).
- **Tiling:** `timeSplit`, `spaceSplit`, `spaceTimeSplit` and `spaceTimeTiles`.
- **Boxes** ([box_types.xml](https://raw.githubusercontent.com/MobilityDB/MobilityDB/master/doc/box_types.xml)):
  `tbox` holds a value span and a time span; `stbox` holds X/Y[/Z] and a time span, with an SRID and a geodetic flag.
  Topological (`&&`, `@>`, `<@`, `-|-`) and positional (`<<`, `<<#`, …) operators work on the boxes.
- **Indexes:** GiST is an R-tree and SP-GiST a quad-tree over those boxes. `|=|` gives k-nearest-neighbour search.

### P11. Richer moving types

- **`tgeometry`** (any shape): step or discrete only. A shape's change between samples is never interpolated.
- **`tcbuffer`** ([temporal_circular_buffers.xml](https://raw.githubusercontent.com/MobilityDB/MobilityDB/master/doc/temporal_circular_buffers.xml)):
  a moving disc whose radius also interpolates linearly. Two buffers are separated by "the distance between their
  points reduced by both radii, and is zero when the buffers overlap". The motivation is impact zones such as storm
  swaths, not measurement error.
- **`tpose`** ([temporal_pose_types.xml](https://raw.githubusercontent.com/MobilityDB/MobilityDB/master/doc/temporal_pose_types.xml)):
  - Position and orientation, interpolated "linearly in position and along the shortest arc in rotation" (SLERP).
  - `distance(tpose, tpose)` ignores orientation.
  - **`posechain`**: an ordered list of poses, each "expressed in the frame the link before it defines". The example
    is a camera on a gimbal on a vehicle.
- **`trgeometry`** (a rigid shape moving), **`tnpoint`** (a position along a road network) and temporal point clouds.
- **No uncertainty anywhere.** None of these types has a covariance, a confidence or a time uncertainty.

### P12. Uncertainty: none in MobilityDB, but a literature to borrow from

- **MobilityDB itself.** An instant is an exact value at an exact timestamp. There is no σ on either, and interpolation
  is taken as truth. A 2024 paper puts it this way: systems like SECONDO and MobilityDB "either model trajectories
  using cylinders and beads, or attempt to process queries by inferring the exact location … between two recorded
  locations", and "do not take the uncertain nature of trajectory data into account"
  ([Bornholdt, Chondrogiannis, Grossniklaus, arXiv 2407.03112](https://arxiv.org/html/2407.03112)).
  - That paper offers *strict* evaluation (only the recorded points) and *relaxed* evaluation (every point on the
    segments).
  - The same query can flip between them.
  - I did not verify that the TODS paper says nothing on uncertainty (its PDF host refused connections), so that point
    is **unverified**.
- **Cylinders and the six quantifiers.** Trajcevski, Wolfson, Hinrichs and Chamberlain,
  ["Managing uncertainty in moving objects databases", ACM TODS 29(3), 2004](https://doi.org/10.1145/1016028.1016030).
  - At each time the object is within radius *r* of its expected position.
  - Predicates combine {Possibly, Definitely} × {Sometime, Always}. For example, "POSSIBLY SOMETIME INSIDE(T,R,t₁,t₂):
    true iff there exists a possible motion curve … and there exists a time t in [t₁,t₂] such that … inside R"
    ([US 6968271, Wolfson](https://patents.google.com/patent/US6968271B1/en)).
  - There are also POSSIBLY-WITHIN distance *d* and DEFINITELY-CLOSEST-TO.
  - I did not read the TODS text itself (paywalled); the operator list comes from the patent and a secondary summary.
- **Beads (space-time prisms).** Between two fixes (t₁, p₁) and (t₂, p₂), with a maximum speed v, the object was inside
  {x : |x−p₁| ≤ v(t−t₁) and |p₂−x| ≤ v(t₂−t)}. A chain of beads is a "lifeline necklace".
  - The **alibi query** asks whether two such objects could have met
    ([Kuijpers, "Space-Time Prism Model"](https://link.springer.com/rwe/10.1007/978-3-319-17885-1_1599); alibi
    algorithms 2026: [AAECC](https://link.springer.com/article/10.1007/s00200-026-00725-w)).
  - I state the set formula from standard usage; I could not fetch the PDF, so it is **unverified** against the text.

### P13. MEOS without PostgreSQL

- The same types and operators work in C and in PyMEOS, where `TPoint.distance`, `nearest_approach_instant`,
  `within_distance` and the like wrap `tdistance_*`, `nai_*` and `tdwithin_*`
  ([pymeos/main/tpoint.py](https://raw.githubusercontent.com/MobilityDB/PyMEOS/master/pymeos/main/tpoint.py)).
- There are no GiST indexes outside PostgreSQL, but in-memory R-tree helpers exist (`temporal_rtree.c` in
  [meos/src/temporal](https://github.com/MobilityDB/MobilityDB/tree/master/meos/src/temporal)).
- Input and output cover WKT, WKB and **OGC MF-JSON** (`asMFJSON` / `tspatialFromMFJSON`).
- Platform and licence limits are in §1.

---

## 3. Gap analysis against loci (checked in code)

How time works in loci today:
- World time exists only as a **photo's capture time**: the `loci.clock` reading, less the device's clock offset, with
  a σ (`frames.py:110-123`).
- A sighting inherits its photo's time (`things.py:181,188`).
- Claims' `valid_from`/`valid_to` are stored (`ledger.py:32`) but **read by no resolver**: grep finds them only in
  ledger, beliefs and the write paths (`place.py:110-114`, `pipe.py:44-45`, `mcp_server.py:106`).
- The only time-parameterised thing query is `velocity(thing, at=)` (`queries.py:183-184`).

| MobilityDB pattern | loci today | Evidence in code |
| --- | --- | --- |
| P1 instant/sequence/sequence-set with interpolation | **Not implemented.** STORE.md:217 says trajectories "record how to fill between samples (step, linear or a motion model) and allow gaps, as the MEOS moving-object types do". The code has no interpolation or gap model: `trajectory()` lists sightings and legs between consecutive pairs (`entities.py:147-166`). No `interp`, `step` or `linear` exists anywhere in `src/loci`. STORE.md:224 ("With three or more sightings, fit and test a motion model") is also not in code: `velocity` uses two sightings (`entities.py:80-90,101-127`). | grep `interp` finds nothing |
| P1 gap threshold (`maxt`) | **Partly.** `MOVING_WINDOW_S = 600` (`things.py:36`) plays the `maxt` role in the tracker's likelihood (`things.py:239-247`) and the motion class (`things.py:342-350`). It never reaches an answer. | |
| P1 out-of-order input | **Better than MEOS.** Claims are append-only in any order; beliefs re-sort at every resolve (`things.py:262` sorts photos by time; `path.py:26`). Time has a σ (`frames.py:116-121`), sampled in `velocity` (`entities.py:120`). MEOS has neither. | |
| P2 synchronized lifting and unknown | **Missing, and wrong in one place.** For a moving or moved entity, `measure(a, b)` uses `things.locate`, which returns the **latest sighting** (`things.py:374-377`), whatever its time relative to the other operand. The answer carries no times (`measure.py:338-339`), only a `how` string naming the photo. robots.md:54 tells agents to call `measure(<latest photo>, thing)`, so a car last seen minutes ago is measured as if it were there now. | `things.py:366-383`, `measure.py:326-348` |
| P3/P4 distance over time, closest approach, within-*d* spans | **Not implemented.** There is no query in `CATALOGUE` (`queries.py:21-57`). `measure` and `at` take no time (`queries.py:161-169,176-178`). "Where was the car at 10:02:03?" (STORE.md:204) is answerable only by reading `trajectory` lists by hand. | |
| P5 restriction by time | **Partly.** `camera_path(since, until, last_s)` (`path.py:22-29`) and `changes(since, until)` (`entities.py:200-204`). `trajectory` takes no window (`queries.py:185-186`). | |
| P5 restriction by region / visits | **Partly.** `near(subject, radius_m)` returns a flat list of photos (`path.py:68-97`), not visits (time spans). | |
| P6 speed, length, cumulative length | **Mostly.** `camera_path` legs give distance with an interval, plus a total with an interval (`path.py:120-149`), but no speed (`path.py:139-141`); the agent must divide. `trajectory` legs give `average_mps` without an interval (`entities.py:163-165`). `velocity` gives speed and heading with intervals and `identity_p` (`entities.py:101-144`). There is no azimuth or bearing over time. | |
| P7 stops / dwell | **Not implemented.** There is nothing for the robot or for things. `changes()` gives "gone" or "appeared" evidence (`entities.py:169-240`) but no durations. | grep `stop`/`dwell` finds nothing |
| P8 simplification | **Not implemented.** `camera_path` emits one entry per photo in the window (`path.py:32-50`); at 2 fps, 10 minutes is 1,200 entries. | |
| P9 outlier filtering | **Different and adequate.** The tracker gates by motion likelihood (`things.py:217-253`); the pose graph sets aside disagreeing moves (`path.py:55-58`). | |
| P10 boxes and indexes | Not needed at loci's scale: one robot, beliefs re-derived per query. | |
| P11 pose and pose chain | **Has an equivalent.** `loci.pose`, `loci.mount` and `body.py` compose body → mount → camera (`vocabulary.py:232-256`). This is the same idea as `posechain`. | |
| P11 `tcbuffer`, moving disc | Subsumed. A `Location` carries a full covariance (`measure.py:32-52`); `camera_path` gives `within_m` 95% radii (`path.py:100-113`). | |
| P12 uncertainty semantics | **loci is ahead on values, behind on time relations.** Every distance has a Monte Carlo 95% interval (`measure.py:326-348`) and identity p is threaded through `velocity` (`entities.py:124-129`). There are no Possibly/Definitely verdicts over time. | |
| Persistence (STORE.md:229) | **Not implemented.** grep `persist` in `src/loci` is empty. Absence exists only as per-photo verdicts in `changes()` (`entities.py:169-197`). | |
| Timed subjects other than sightings | **Missing.** `loci.position` claims about a non-region subject (another robot, a beacon, a dock reported over radio) are **averaged over all time** (`measure.py:136-169`, weighted mean, no time). A robot (`device:<handle>`) is not a locatable subject at all: `locate` falls through to `_from_positions` (`measure.py:77-81`). | |
| Extrapolation | `velocity(at=)` outside the observed span silently uses the nearest pair (`entities.py:89`). | |

On Dan's questions:

| Dan's question | Can loci answer it today? |
| --- | --- |
| How objects moved | Partly: `trajectory`, `velocity`, `changes`. |
| Where the robot has been | Yes: `camera_path`, `near`. |
| Distance between objects over time | No. |
| Same car 10 minutes ago? | Yes, as tracker hypotheses with p (`entities.py:57-65`). MobilityDB has nothing here: identity is an input to it. |
| Within 5 m? Closest approach? Stopped? Parked how long? | No. |

---

## 4. Recommendations (ranked)

The organising idea is MobilityDB's: **one lifting mechanism, many answers**. In loci it becomes a resolver-level
"timeline" that says where any subject was at any time, as Monte Carlo samples or as "unknown". Existing queries gain
a time argument. No new store concept is added and nothing new is written to the record.

### R1. A timeline for every subject

The idea: sequences with interpolation, gaps as "unknown", and the robot as a subject. **High priority, medium size.**

**What.** A new module, `src/loci/timeline.py` (about 150 lines of NumPy), that the queries use. It works in four steps.

1. **Pieces (MEOS sequence sets).** Each subject's timed positions become *pieces*: runs of instants with one
   interpolation. A gap separates pieces when either condition holds:
   - consecutive instants are more than `MOVING_WINDOW_S` apart. This is exactly MEOS's `maxt` (`things.py:36`).
   - the island changes.

   Interpolation follows the thing's existing motion class (`things.py:325-351`):

   | Subject | Interpolation | Outside the observed span |
   | --- | --- | --- |
   | `static` thing | Step (constant) over its observed span | Extended with the flag `"assumed": "stays put; last seen <t>"` for `STAYS_PUT` kinds (`things.py:30`). Otherwise "unknown" unless a later photo saw it (Khronos-style presence). |
   | `moved` thing | Step within each visit | The span between visits is **unknown**, with a note: it moved between t₁ and t₂. |
   | `moving` thing | Linear within a piece | — |
   | Robot (`device:<handle>`, or the island's photos) | Linear between photos | Its positions are body positions from `frames.body` (`path.py:106-107`). |

2. **Time-synchronized samples.** `sample_at(subjects, times, seed) → (k, len(times), n, 3)` metres in one frame.
   - The island scale (and link offsets) are drawn **once per sample** and reused at every time, as `sample_points`
     does for one instant (`measure.py:238-307`). This keeps a distance series coherent rather than jittering.
   - Between two instants of a moving piece, the sample is interpolated per sample, plus a *bridge* deviation with
     σ = `MANOEUVRE_MPS` · (t−t₀)(t₁−t)/(t₁−t₀). That σ is zero at the sightings and largest mid-gap, and
     `MANOEUVRE_MPS` already exists at `things.py:34`.
   - A time outside a piece gets no samples, only a reason and a fix.
   - The instant's own time σ widens the per-sample time.
3. **Synchronization and unknown.** A relation between two subjects is computed only where both have pieces, on the
   union of their instants there. All other time is returned as `unknown` spans, each with why and a fix. This is
   MobilityDB's rule, in PR #2765's wording.
4. **Where it shows up.** No new query is needed for these:
   - `at(subject, at=)` answers STORE.md:204's "where was the car at 10:02:03?".
   - `measure(a, b, at=)` measures at one instant.
   - `trajectory(thing, since=, until=)` returns `pieces` (`from`, `to`, `fill`: "linear"/"step", `sightings`) and
     `gaps` (`from`, `to`, `seconds`, `why`), instead of a bare list.

**Also fixes G2 now.** Without `at=`, `measure` and `at` on a moving thing should report the time of the sighting used,
plus `seen_s_ago` relative to the other operand, and a `condition` string when that is over a few seconds. This is
about 15 lines in `measure.py`/`queries.py`, and could ship first.

**Questions improved:** where the robot has been over time (robot as a timed subject), how objects moved (pieces, gaps,
fill), and "what was X doing at T". It is the foundation for R2 and R3.

**Rules:**
- *Future-proof*: it is pure resolver math, and better detectors only add instants.
- *Simple*: the same subjects gain a time argument. "Piece" and "gap" appear only in answers, as plain words.
- *Elegant*: one mechanism behind every time question, as MEOS's `tfunc_temporal_temporal` is.
- *Constraints*: NumPy only, and nothing is written.

### R2. Lifted distance: `measure(a, b, since=, until=, within_m=)`

This bundles `<->`, `|=|`, `nearestApproachInstant` and `whenTrue(tDwithin)`, with intervals and possibly/definitely
verdicts. **High priority, medium size.**

**What.** When `measure` is given a window, it runs R1's timeline for both subjects and returns finished numbers.
There is one query name, as MobilityDB's `<->` serves both static and temporal operands.

- **Distance series.** At every synchronized instant, the best distance is between mean points (as today:
  `measure.py:334-338`), with a 95% interval from the samples. The series is simplified before output: points are kept
  where the distance changes by more than max(0.5 m, half the interval width) or the verdict changes (R5's rule). It is
  capped at about 20 points.
- **Closest approach, done per sample.** On each linear segment, solve MEOS's turning point for every sample's
  relative motion, r(λ) = r₀ + λΔr, λ* = clamp(−r₀·Δr / |Δr|², 0, 1). Take each sample's minimum over the window.
  - `closest_m` and its interval come from the per-sample minima.
  - `closest_at` and its interval come from the per-sample arg-minima.
  - Per-sample minima matter: the minimum of the mean path understates how close they may have come.
  - Unlike `nearestApproachInstant`, return **every** local minimum below `within_m` (or the two smallest), not only
    the first.
- **Within *d*.** Per sample and segment, solve the quadratic |Δr|²λ² + 2(r₀·Δr)λ + |r₀|² − d² = 0, as MEOS
  `tdwithin` does, for exact entry and exit times. From those:
  - `p_within(t)`: the fraction of samples within *d*;
  - spans labelled `definitely` (p ≥ 0.975), `possibly` (0.025 < p < 0.975, with p) and `no`. These are Trajcevski's
    Definitely/Possibly;
  - `p_ever`: the share of samples ever within. This is "possibly/definitely sometime";
  - `p_always`;
  - `within_s`: the per-sample total duration, as a median and an interval;
  - entry and exit time intervals, from per-sample crossing times.
- **Unknown spans** come from R1. **Identity**: if either subject's pieces rest on a join with p < 0.95, add
  `identity_p` and a `condition`, as `velocity` does (`entities.py:124-129`).

**Example.** The agent asks: "Did the red car come within 5 m of me in the last 10 minutes? How close, and for how
long?" It calls `query("measure", "red-car", "device:drone", since="2026-09-24T10:00:00Z", until="2026-09-24T10:10:00Z", within_m=5)`:

```json
{"a": "red-car", "b": "drone", "window": ["10:00:00Z", "10:10:00Z"],
 "closest_m": 3.1, "closest_interval_m": [2.2, 4.3], "closest_at": "10:02:13.4Z", "closest_at_interval": ["10:02:12.8Z", "10:02:14.1Z"],
 "within_5m": [{"from": "10:02:11.0Z", "to": "10:02:15.6Z", "from_interval": ["10:02:10.4Z", "10:02:11.7Z"],
                "to_interval": ["10:02:14.9Z", "10:02:16.3Z"], "verdict": "definitely", "p": 0.99}],
 "within_5m_s": 4.6, "within_5m_s_interval": [3.1, 5.9], "p_ever": 1.0,
 "unknown": [{"from": "10:04:30Z", "to": "10:10:00Z", "why": "red-car not seen after 10:04:30 (drone's photos continue)",
              "fix": ["a photo of red-car after 10:04:30", "changes(since=10:04:30) for evidence it left"]}],
 "series": [{"t": "10:01:50Z", "m": 14.2, "interval_m": [12.9, 15.6]}, {"t": "10:02:13Z", "m": 3.1, "interval_m": [2.2, 4.3]}, "..."],
 "identity_p": 0.93, "condition": "if red-car's sightings are one car (p 0.93)",
 "how": "at each photo of either, linear between sightings under 600 s apart; 4000 samples"}
```

**Questions improved:**
- the distance between objects over time;
- when A and B were within 5 m;
- the closest approach of a car to the robot;
- "have these two things ever been close". A static–static pair degenerates to today's answer.

**Size.** About 150 lines in `timeline.py` plus measure glue, and it is vectorised.

**Performance risk.** 10k photos × 4,000 samples × 3 floats is about 1 GB. Evaluate only at the instants of the *sparser*
subject plus the other's instants near crossings. For the robot's dense path, use the pose-graph σ (`group.spread`,
`path.py:111-112,152-177`) rather than full Monte Carlo, and draw fewer samples for series than for single numbers.

**Rules:**
- *Future-proof*: it composes over whatever sightings exist.
- *Simple*: it is the existing `measure` with a window.
- *Elegant*: the same Monte Carlo, the same "unknown with fix".
- *Agents*: every asked number is precomputed (`closest_m`, `within_5m_s`, `p_ever`), with no arithmetic left.

### R3. Stays (stops) with honest bounds, in `trajectory` and `camera_path`

**High priority, small to medium size.**

**What.** A `stays` list, not a new query.

- **Robot (dense).** MEOS `stops` over body positions: a maximal run whose positions all fit in a disc of diameter
  `max(stay_m, 2 × median within_m)` for at least `min_s`. The defaults would be 1 m and 10 s; the values are an open
  question.
  - Each stay gives `at_m`, `within_m`, `from`, `to`, `seconds`, the first and last photo, and (from R1) `seconds_interval`.
  - Robot moves with shift [0,0,0], "the same place" (`vocabulary.py:238-249`), are direct evidence of a stop and
    should count.
- **Things (sparse).** This is where loci must go beyond MEOS. A parked car's stay is **bounded, not observed**:
  - `seen_from`/`seen_to`: the first and last sighting at the spot. This gives `at_least_s`.
  - `at_most_s`: the time from the previous evidence it was elsewhere (a sighting elsewhere, or a `_seen_absent`
    "absent" verdict: `entities.py:169-197`) to the next such evidence.
  - `before` and `after` name those photos.
  - With no evidence on one side, `at_most_s` is `unknown`, with a fix ("an earlier photo of that spot").

**Example.** The agent asks: "How long was the blue car parked by the gate?" It calls
`query("trajectory", "blue-car")`, and the answer includes:

```json
"stays": [{"at_m": [41.2, -6.0, 0.0], "within_m": 0.6, "seen_from": "10:03:12Z", "seen_to": "10:12:40Z",
           "at_least_s": 568, "at_most_s": 1270, "stayed": "at least 9.5 min, at most 21.2 min",
           "before": {"photo": "f-0412", "time": "10:01:30Z", "saw": "moving 38 m away"},
           "after": {"photo": "f-1733", "time": "10:22:40Z", "saw": "absent: looked past where it was"},
           "sightings": 7}]
```

**Questions improved:** where the robot stopped, and how long the car was parked. It also feeds `changes` ("parked at
10:03, gone by 10:22").

**Rules:** simple (a list inside answers agents already call); future-proof (denser sightings tighten the bounds); it
reuses `_seen_absent`.

### R4. Visits in `near`

This is `whenTrue(tDwithin(robot, place, r))`. **Medium priority, small size.**

**What.** Group `near`'s photo list (`path.py:79-94`) into visits: consecutive photos within `radius_m`, split where R1
has a gap. Each visit gives `from`, `to`, `seconds`, `closest_m` with an interval, and its first and last photo. Add
`visits: n`. Keep the photo list behind a `detail` flag or cap it.

**Questions improved:** "have I been here before, how many times, when and for how long", in fewer tokens.
**Rules:** simple, with no new concept. It is a direct instance of MobilityDB's restriction pattern.

### R5. SED simplification and speeds in `camera_path`

**Medium priority, small size.**

**What.**
- `camera_path(..., tolerance_m=)`: Douglas-Peucker with **synchronized** distance (MEOS `douglasPeuckerSimplify(...,
  syncdist=true)`). Keep a photo when its position differs from the time-interpolated one by more than the tolerance.
  Always keep stays (R3), island starts and the ends. The default is the larger of 1 m and the path's median 95% radius.
- Report `photos_total` and `photos_listed`. Each kept point still names its photo, so evidence stays citable.
- Add `mps` with an interval to each leg (`path.py:139-141`), and an interval to `trajectory`'s `average_mps`
  (`entities.py:165`).

**Questions improved:** where the robot has been, in token-cheap form (FINDINGS: answers must hold the number, and
agents do arithmetic wrong). **Rules:** simple; SED is one well-known rule; nothing is stored.

### R6. Timed position claims become track instants

**Medium to low priority, small to medium size.**

**What.** Today `_from_positions` averages every `loci.position` about a subject (`measure.py:136-169`). When those
claims carry `valid_from`, they should instead become that subject's instants in R1. Examples: another robot's
reported position, a radio beacon, a dock measured by the robot's ranging. Untimed claims keep today's average. This
also finally gives `valid_from`/`valid_to` a reader: STORE.md's "two clocks on every claim".

**Questions improved:** distances over time to things that are not seen in photos, such as another robot in a swarm or
a car reported by radio. **Rules:** it uses an existing column rather than inventing one; the risk is two meanings of
time (the photo clock versus `valid_from`), which needs one precedence rule.

### R7. An e2e scenario for time relations (testing)

**Medium priority, medium size.**

**What.** A botyard/MuJoCo scenario with truth:
- a car passes the robot at a known closest approach;
- the car parks for N minutes, then leaves;
- the robot stops twice;
- the questions: "closest approach and when", "how long within 5 m", "how long parked", "where did you stop".

No current scenario asks any of these (`e2e/scenarios.py:117-331`). This is the check that R1–R3 answer honestly (95%
coverage), and that agents use the answers rather than raw lists.

### R8. MF-JSON export of pieces

**Low priority, small size.**

**What.** `export(kind="mfjson")` writes each entity and the robot path as OGC MF-JSON `MovingPoint`s, with
`interpolation` set to "Linear", "Step" or "Discrete" from R1. The 95% radius goes in as a temporal property. MEOS,
MobilityDB and MovingPandas can then analyse a loci store elsewhere, with no dependency in loci. This should be
coordinated with the MF-JSON researcher's report. The rules allow exports.

---

## 5. What not to adopt

- **MEOS or PyMEOS as a dependency, even as an extra.**
  - There is no Windows wheel, and Dan works on Windows. MEOS is "Linux (other UNIX-like systems may work, but remain
    untested)".
  - MEOS links GSL (GPL) and vendors PostGIS `liblwgeom` (GPL-2+).
  - Its instants have no covariance and no time σ, so loci would still have to wrap every call in its own Monte Carlo.
  - What loci needs is small: the turning point (one line), the quadratic crossing (three), sequences and gaps (a
    list-split), and SED Douglas-Peucker (about 30 lines). All of it is NumPy.
- **Storing temporal values, sequences or normalised forms in the record.** They are derived, and loci's rule is that
  nothing derived is written. The pieces are recomputed per query, like entities.
- **MEOS's strictness on input** (strictly increasing timestamps; `appendInstant` errors on late data; `merge` errors
  on conflicting values). loci's append-only claims, re-sorted at resolve and with conflicts kept as competing claims
  weighted by trust, handle late and contradictory producers better.
- **Linear interpolation as truth.** MobilityDB interpolates across any gap it is not told to break, and its
  temporal distance is exact on the interpolated line. For sightings minutes apart that invents a straight drive.
  Keep the `maxt` gap (reuse `MOVING_WINDOW_S`), the bridge uncertainty and "unknown".
- **"First instant only" nearest approach.** Silent tie-breaking hides a second pass. Report every local minimum below
  the threshold.
- **Boxes (`tbox`/`stbox`), GiST/SP-GiST, multi-entry indexes and tiling as concepts.** loci is one robot's store,
  re-derived per query. At most, keep a per-piece time span and box as an internal prefilter, as MEOS's
  `tfunc_temporal_temporal` does, if R2 gets slow.
- **`tgeometry`, `trgeometry`, `tcbuffer`, `tnpoint`, temporal point clouds and `posechain` as types.**
  - `Location` plus covariance, `shapes.py`, and `loci.mount` plus `body.py` already cover them.
  - `tcbuffer`'s "centre distance minus radii" is a worst-case bound that loci's samples make unnecessary.
  - `tnpoint` needs a road network loci does not have.
- **EKF smoothing in answers.** The tracker already gates. Smoothed positions would hide the evidence. If wanted, it
  belongs in a producer.
- **Trajectory similarity (Fréchet, DTW, Hausdorff, LCSS) for "is it the same car".** Sparse sightings make these
  meaningless. The tracker's motion gate plus embeddings (`things.py:217-253`) is the right tool, and MobilityDB has
  no identity model at all.
- **`tCount`, `tCentroid`, windowed aggregates and `twCentroid`.** No agent question in the brief needs them.
  `entities`, `changes` and `camera_path` cover counts and paths.

---

## 6. Open questions and uncertainties

1. **Bridge model.**
   - Is a Gaussian bridge σ = `MANOEUVRE_MPS`·(t−t₀)(t₁−t)/Δt honest for cars that turn corners mid-gap?
   - Or should samples be truncated to the bead (a hard reachability bound from the kind's top speed)?
   - Calibrate against MuJoCo truth (R7): 95% intervals should hold about 95% of the time.
2. **Correlation over time.** Sightings in one island share pose-graph error. Drawing each instant independently
   (as `velocity` does, `entities.py:118-119`) may widen distance series. Drawing the scale once per sample (R1) helps.
   Should the pose-graph covariance (`group.spread`) drive the robot's side exactly?
3. **Gap threshold.** Reuse `MOVING_WINDOW_S` (600 s) for every kind, or scale it by typical speed (a pedestrian can be
   interpolated over longer gaps than a car)? For the robot, what gap between photos counts as "not recorded"?
4. **Static things outside their observed span.** Extend them with "assumed stays put", or return unknown? This
   decides whether "distance from the oak to me at 09:00" answers or refuses. It overlaps the unimplemented
   persistence filter (STORE.md:229) and the Khronos report.
5. **One query or two.** Extending `measure` with a window keeps the interface small, but its answer shape changes.
   A separate `apart(a, b, …)` is clearer to read in the catalogue. Also, `measure.py` is at 430 lines, so the new
   logic must live in `timeline.py` whichever way this is decided.
6. **Stay defaults** (`stay_m`, `min_s`) for the robot and for things. Also: should a thing's stay need two or more
   sightings, or can one sighting plus absence evidence on both sides define it?
7. **Unverified details.** The geometric test MEOS uses for point `stops` (§P7). The exact text of Trajcevski 2004
   (paywalled; operators taken from the patent). The bead formula's wording in Kuijpers' entry (not fetched). Whether
   the TODS 2020 paper discusses uncertainty (host unreachable). The legal status of MEOS binaries given GSL and
   `liblwgeom`.
8. **Identity across a doubtful join.** Should a distance series be split at a join with p < 0.8 and reported per
   hypothesis, or conditioned as a whole ("if one car, p 0.62")? `velocity` does the latter.
