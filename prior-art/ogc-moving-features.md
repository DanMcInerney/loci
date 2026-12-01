# OGC Moving Features (ISO 19141, MF-JSON, MF Access, OGC API - MF) for loci

Researcher: OGC Moving Features family. Read 2026-09-24. loci read in the loci repository (commit on disk that day);
line numbers below are from that tree.

---

## 1. The system in brief

- **ISO 19141:2008** (*Schema for moving features*) is the conceptual model: a feature whose geometry moves as a rigid body
  (trajectory, prism, foliation, leaf). Its abstract says it does **not** address deformation, the succession of
  features, or the change of non-spatial attributes ([ISO 41445](https://www.iso.org/standard/41445.html); abstract text
  as quoted in retailer listings, the ISO page refused a fetch: **abstract wording unverified by hand**).
- The OGC family builds on it ([OGC Moving Features](https://www.ogc.org/publications/standard/movingfeatures/)):
  XML Core (14-083r2, 1.0.2 as 18-075), **Simple CSV** (14-084r2), **MF-JSON** (19-045r3, 1.0, Implementation Standard),
  **MF Access** (16-120r3, 1.0, 2017: the operations), and **OGC API - Moving Features - Part 1: Core** (22-003r3, 1.0,
  approved 2024-06-10, published 2024-10-24: REST resources).
- The OGC encodings add what ISO left out: *dynamic (non-spatial) attributes*, per-attribute interpolation, 3D models with
  orientation, engineering CRSs.
- Licence: OGC standards are free to implement (royalty-free policy; MF Access front matter). No reference implementation.
- Who uses it: MobilityDB/MEOS (`asMFJSON`, `tgeompointFromMFJSON`), MovingPandas (`read_mf_json`, `to_mf_json`;
  its docs show MovingPoint only), the STINUUM viewer, OGC Testbeds 16-18 (detections from motion imagery), and research prototypes such
  as HFT Stuttgart's Munakata buses ([ISPRS Annals X-4/W4-2024, 209](https://isprs-annals.copernicus.org/articles/X-4-W4-2024/209/2024/)),
  which notes the API "lacks readily available open-source implementations". Mature on paper, thin in practice.
- No newer "MF-JSON for sensors" work item or OGC API - MF Part 2 is public: the SWG repository
  ([mf-swg](https://github.com/opengeospatial/mf-swg)) and the API repository
  ([ogcapi-movingfeatures](https://github.com/opengeospatial/ogcapi-movingfeatures)) list only Part 1. Sensor
  links exist only as Testbed engineering reports (T17 MF and sensor integration, T18
  [22-016r3](https://docs.ogc.org/per/22-016r3.html), both over 10 MB and not fetchable here: **contents unverified**)
  and the SensorThings comparison in the ISPRS paper above.

---

## 2. Patterns and techniques

### P1. Static and dynamic attributes are separate members

MF-JSON gives a feature two attribute members: `properties`, "static attributes whose value is fixed for the life span of
a moving feature", and `temporalProperties`, "a set of dynamic non-spatial attributes and their time-dependent values"
([clause 7.2 mfeature](https://github.com/opengeospatial/mf-json/blob/master/standard/clause_7_2_mfeature.adoc)). The
term *dynamic attribute* is defined as a "characteristic of a feature in which its value … varies with time"
([terms](https://github.com/opengeospatial/mf-json/blob/master/standard/clause_4_terms_and_definitions.adoc)).
`temporalGeometry` is mandatory; `geometry` is the optional static footprint. The split means a reader knows, per
attribute, whether "the value" is one thing or a function of time.

### P2. A dynamic attribute is a timed series with its own clock and its own interpolation

- **MF-JSON `TemporalProperties`** is an array of **ParametricValues** objects: one mandatory `datetimes` array plus one
  or more named properties "ascertained at the same times". Each property has `type` (mandatory: `Measure` numbers,
  `Text` strings, `Image` Base64 or URL), `values` (same length as `datetimes`, one-to-one; elements are numbers or
  strings "including null, true, and false", so a missing reading is `null`), `interpolation` (default `Discrete`),
  optional `form` (a 3-character UN/CEFACT Rec 20 unit code or a URL; Measure only) and `description`
  ([clause 7.2 tproperties](https://github.com/opengeospatial/mf-json/blob/master/standard/clause_7_2_tproperties.adoc)).
- **Allowed interpolation by type**: Measure: Discrete, Step, Linear, Regression; Text and Image: Discrete, Step only.
  Discrete: "there is no interpolated value if t is not an element in datetimes"; Regression: a value "extrapolated from a
  simple linear regression model" (same clause).
- **Geometry and attributes keep separate clocks.** Each ParametricValues group has its own `datetimes`, independent of the
  temporal geometry's. The ISPRS comparison ranks this as MF-JSON's main advantage over the XML encoding, which "requires
  synchronization between temporal geometry and attributes" and "applies the same interpolation for geometry and all
  attributes"; Simple CSV holds attributes constant over each linear segment
  ([14-084r2](https://docs.ogc.org/is/14-084r2/14-084r2.html)).
- **OGC API - MF re-types it** ([temporalProperty.yaml](https://github.com/opengeospatial/ogcapi-movingfeatures/blob/master/openapi/schemas/temporalProperty.yaml),
  [temporalPrimitiveValue.yaml](https://github.com/opengeospatial/ogcapi-movingfeatures/blob/master/openapi/schemas/temporalPrimitiveValue.yaml)):
  a TemporalProperty has `name`, `type` ∈ {`TBoolean`, `TText`, `TInteger`, `TReal`, `TImage`}, `form`, and a
  `valueSequence` of TemporalPrimitiveValue objects, each with `datetimes` (≥2, unique), `values` and a required
  `interpolation` ∈ {Discrete, Step, Linear, Regression}. A property with gaps is several primitive values, each an
  interpolation domain. (The schema types `values` as a scalar, apparently an erratum.)
- **Trajectory encoding shortcut** ([clause 7.1](https://github.com/opengeospatial/mf-json/blob/master/standard/clause_7_1_trajectory.adoc)):
  in a plain GeoJSON LineString feature, any `properties` member whose value is an array is a temporal attribute; a
  Step-interpolated one has *n-1* values (one per segment), a Linear one *n*, a fixed one a single element.

### P3. Interpolation is declared semantics for "the value at time t", with gaps and edges defined

([clause 7.2 interpolation](https://github.com/opengeospatial/mf-json/blob/master/standard/clause_7_2_interpolation.adoc))

| Method | Value at t | Needs |
| --- | --- | --- |
| Discrete | only at the listed instants; nothing between | 1 |
| Step | the previous value until the next instant, then a jump | 2 |
| Linear (geometry default) | straight line between neighbours, C0 | 2 |
| Quadratic | piecewise quadratic spline, C1 | 3 |
| Cubic | Catmull-Rom spline, C1 | 4 |
| custom URL | parametric polynomials over disjoint periods; nothing outside them | – |

Edge cases the standards pin down:
- Geometry `datetimes` are "monotonic increasing instants"
  ([clause 7.2 tgeometry](https://github.com/opengeospatial/mf-json/blob/master/standard/clause_7_2_tgeometry.adoc)).
  The API's `leaf` list must be ascending with no repeats, and a `leaf` answer's interpolation "shall be 'Discrete'"
  ([temporalGeometrySequence](https://github.com/opengeospatial/ogcapi-movingfeatures/blob/master/standard/clause_9_requirements_resource_temporalGeometrySequence.adoc)).
- **Outside the domain there is no value.** MF Access §10(a) raises an "invalid operation" exception when `pointAtTime`'s
  time is outside the trajectory's interval, and when a Type C `nearestApproach` is asked of two trajectories whose
  intervals do not overlap ([16-120r3](https://docs.ogc.org/is/16-120r3/16-120r3.html), read from its
  [PDF](https://docs.ogc.org/is/16-120r3/16-120r3.pdf)).
- **Gaps.** One MF-JSON temporal geometry is one interpolation domain. The ISPRS paper states MF-JSON "does not support
  temporal gaps in observations". Gaps are expressed by a `MovingGeometryCollection` of `prisms` (the leaf at t is the
  union of the members' leaves), by the API's sequence of TemporalPrimitiveGeometry / TemporalPrimitiveValue objects, or
  by CSV records whose times do not touch.
- **Out-of-order data** is the writer's problem: the encodings require sorted instants and say nothing about late
  arrivals.

### P4. Changing geometry (Prism) and orientation

- Temporal geometry types: `MovingPoint` (a trajectory), `MovingLineString`, `MovingPolygon` (prisms: every point of
  the shape has its own trajectory), `MovingPointCloud`, and `MovingGeometryCollection` (tgeometry clause). ISO 19141's
  `MF_RigidTemporalGeometry` covers shapes that only translate and rotate
  ([prism clause](https://github.com/opengeospatial/mf-json/blob/master/standard/clause_7_2_prism.adoc)).
- **Base + orientations**: `base` = {`type` (e.g. glTF, OBJ, STL, PLY), `href`} is a 3D model normalised into a local
  right-handed box from -0.5 to 0.5. "The X axis points forward … the Y axis points to the left-hand side … the Z axis
  points up", the same axes as loci's robot body. `orientations` is one {`scales`: [Sx, Sy, Sz], `angles`: Euler degrees
  about X, Y, Z} per datetime. A positive angle is clockwise "when looking in the positive direction of the axis" (right-hand
  rule). The OGC example is a car: a glTF, a MovingPoint with Linear interpolation and yaw 0→90°, plus Measure and Text
  temporal properties on their own datetimes
  ([mf_prism_example.json](https://github.com/opengeospatial/mf-json/blob/master/json-schema/mf_prism_example.json)).

### P5. The operation set the standards treat as essential

**MF Access 16-120r3**: every implementation SHALL support all three types (Req 1-3). They are defined as methods of
`TemporalTrajectory`:

| Type | Operations (signature) |
| --- | --- |
| A: retrieval | `pointAtTime(t): DirectPosition`; `timeAtPoint(p): Set<TemporalGeometricPrimitive>`; `velocityAtTime(t): Velocity`; `accelerationAtTime(t): Acceleration`; `timeToDistance(): Curve[1..*]` (time vs distance travelled); `timeAtDistance(d)`; `cumulativeDistanceAtTime(t): Distance`; `timeAtCumulativeDistance(d)`; `subTrajectory(start, end): TemporalTrajectory`; `positionAtTime(t): LinearReferencePositionExpression`; `snapToGrid(origin, cellSize[])` |
| B: trajectory vs geometry, within a `timeInterval` | `equals`, `disjoint`, `intersects`, `distanceWithin(geometry, period, d): Boolean`, `intersection(...): TemporalTrajectory`, `difference`, `nearestApproach(geometry, period): Distance, TemporalGeometricPrimitive[1..*]`, `nearestApproachPoint(...)` |
| C: two trajectories, within a `timeInterval` | `equals`, `disjoint`, `intersects`, `distanceWithin(other, period, d)`, `durationWithin(other, period, duration)` (both passed the crossing point within a time), `intersection(...): Set<DirectPosition>`, `nearestApproach(other, period): Distance, TemporalGeometricPrimitive[1..*]`, `nearestApproachPoint(...)` |

Type C `nearestApproach` is "a distance between the closest pairs of points from two TemporalTrajectory objects **at the
same time**": it returns the minimum and *when*. It is a scalar, not a distance-over-time function. Exceptions have
four classes (invalid operation, wrong parameter, performance, not implemented). The informative Annex C shows them as
OData `$select`/`$filter` calls modelled on SensorThings.

**OGC API - MF Part 1** keeps a much smaller set:
([22-003r3](https://docs.ogc.org/is/22-003r3/22-003r3.html),
[temporalGeometryQuery](https://github.com/opengeospatial/ogcapi-movingfeatures/blob/master/standard/clause_9_requirements_resource_temporalGeometryQuery.adoc)):
- `bbox`/`datetime` filters;
- `leaf` (sample at given instants);
- `subTrajectory` / `subTemporalValue` (clip to a window);
- three derived curves on one temporal geometry: `/distance`, `/velocity`, `/acceleration`. Each "return[s] a graph of the
  time to … function as a form of the TemporalProperty", so a derived quantity comes back in the same series shape as a
  stored one.

Distances *between* features are not in Part 1.

### P6. Identifiers and lifespans

A MovingFeature has `id` (string or number, optional in MF-JSON, the path key `mFeatureId` in the API) and `time`, a
LifeSpan `[start, end]` with start ≤ end ([others clause](https://github.com/opengeospatial/mf-json/blob/master/standard/clause_7_2_others.adoc)).
In the API every temporal geometry sequence member and every temporal value has its own id (`tGeometryId`, `tValueId`)
and can be POSTed or DELETEd. Identity is **asserted by the writer**. There is no model for "these two tracks may be one
feature", and none for merges and splits (ISO 19141 excludes "succession of features").

### P7. Every coordinate carries its reference system

`crs` and `trs` are `{"type": "Name"|"Link", "properties": {name|href, type}}`, defaulting to OGC CRS84 and ISO 8601.
Linked CRSs can be Proj4/OGCWKT/ESRIWKT files, and the clause notes features "may be described by engineering or
parametric coordinates in certain applications, such as robot or vessel navigation"
([crs clause](https://github.com/opengeospatial/mf-json/blob/master/standard/clause_7_2_crs.adoc)).

### P8. Uncertainty: absent

ISO 19141, MF-JSON, MF Access and the API have no member for positional or attribute uncertainty, confidence, or quality
(checked in the clauses above; the fetch of 19-045r3 found no such member). Within the OGC family, quality lives in
SensorThings: an `Observation` has `phenomenonTime`, `resultTime`, `validTime` and `resultQuality` (a `DQ_Element`)
([SensorThings 1.1, 18-088](https://docs.ogc.org/is/18-088/18-088.html); multiplicities **unverified**). A producer can
only smuggle doubt in as another temporal property (for example `"sigma_m": {"type": "Measure", "form": "MTR", ...}`) or
as a GeoJSON foreign member ([RFC 7946 §6.1](https://datatracker.ietf.org/doc/html/rfc7946#section-6.1)), and no consumer
understands either.

**Dialects.** MEOS/MobilityDB write `"interpolations": [...]`, `"Stepwise"`, `"lower_inc"/"upper_inc"`, `"sequences"` and
`"stBoundedBy"` ([MEOS MF-JSON](https://libmeos.org/movingfeaturesformats/mfjson/),
[MobilityDB asMFJSON](https://docs.mobilitydb.com/MobilityDB/develop/ch05s12.html)). 19-045r3 says `interpolation`,
`Step`, `time`, `bbox`, and the API renames the property types. A loci export would pick one dialect and say so.

---

## 3. Gap analysis against loci

| Pattern | loci today | Verdict |
| --- | --- | --- |
| P1 static vs dynamic attributes | A thing has one `label` (unweighted majority vote, `things.py:314-318`, although STORE.md:156 promises a "reliability-weighted vote"), one `motion`, a `name`. Per-sighting `label`, `score` and `embedding` exist (`things.py:44-53`), but `trajectory` points omit them (`entities.py:149-157`). There is no notion of an attribute that changes. | **Partly** (the static half only) |
| P2 dynamic attribute series | Extension attributes are accepted with any JSON (`vocabulary.py:289-307`) and "used once a resolver understands it" (`docs/robots.md:68`). **No resolver reads any non-core attribute.** They are visible only through `claims()`/`history()` (`queries.py:144-160`), so the agent must do the time logic. Claims carry `valid_from`/`valid_to`, but these are only parsed and stored (`place.py:262-265`, `ledger.py:32`) and never read by `frames`, `things`, `entities` or `measure` (grep). A resolver that tried would hit `trust.usable`, which keeps only the latest claim per (family, subject, attribute, relates) (`trust.py:40-49`, `docs/conventions.md:43`): a door-state series written on one subject collapses to its last value. | **No** |
| P3 value at time t, with interpolation, edges and gaps | STORE.md:217-218 says trajectories "record how to fill between samples (step, linear or a motion model) and allow gaps". In code, `trajectory` returns points and legs with no interpolation rule and no gap notion. A leg across a two-hour gap gets an `average_mps` as if the thing drove continuously (`entities.py:158-165`). `at(subject)` has no time argument (`queries.py:31`, `176-178`). For a moving thing, `locate` returns the **latest** sighting (`things.py:374-377`); for a still one, all sightings combined (`things.py:378-383`). `velocity(thing, at=)` picks the bracketing pair, else the nearest pair (`entities.py:80-90`), which is Linear semantics for speed. `camera_path` gives the robot only at photo instants (`path.py:33-50`). Out-of-order arrival is handled better than MF: beliefs are re-derived and sightings sorted by world time (`things.py:262`, `312`). | **Partly** |
| P4 prism, orientation | Cameras have full rotations (`loci.pose`, `loci.mount`). Things have no orientation. Size comes from depth, once, not over time (`shapes.py`). Heading exists only as the direction of motion (`entities.py:134-143`). | **No** (and not needed yet; §5) |
| P5 operations: pointAtTime / leaf | Only at sighting instants (`trajectory`) or "now" (`at`). | Partly |
| P5 subTrajectory | Yes for the robot (`camera_path(since, until, last_s)`, `path.py:22-29`); no for things (`trajectory(thing)` has no window, `queries.py:185-186`). | Partly |
| P5 velocityAtTime | `velocity(thing, at=)` with a 95% interval, heading, identity p (`entities.py:101-144`). | **Yes** (better than MF: has intervals) |
| P5 timeToDistance / cumulativeDistance | The robot has `camera_path` legs + `total_m` with intervals (`path.py:120-149`). A thing's legs have no intervals and no total (`entities.py:158-165`). | Partly |
| P5 timeAtPoint / Type B distanceWithin | The robot has `near(subject, radius_m)` ("have I been here before", `path.py:68-97`). Nothing covers "when was thing X within r of Y". | Partly |
| P5 Type C nearestApproach / distance between two moving things | **No.** `measure(a, b)` locates each subject once (`measure.py:326-339`). For moving things that is each one's own latest sighting (`things.py:374-377`), **possibly minutes apart**, and the answer does not give the times (`how` names the photo only). MF Access defines Type C "at the same time" and refuses when the intervals do not overlap. | **No, and a correctness gap** |
| P6 identifiers | Handles are derived: `entity:<label>-<crc16 of first sighting>` (`things.py:70-71`, `319`). Aliases keep old handles resolvable after joins and label flips (`things.py:160-163`). STORE.md:245-247 promises a permanent ID and merge/split lineage "with an explanation": not implemented. `diff` compares handle sets only (`queries.py:281-288`). MF offers nothing better (identity is asserted). | Partly; MF adds nothing |
| P6 lifespan | `summary` has `last_seen` but not `first_seen` (`entities.py:25-31`). `changes` judges appeared and gone from evidence (`entities.py:200-240`), which is better than MF's bare `[start, end]`. The "persistence probability" of STORE.md:158 and 228-229 is not in code (grep `persist`: none). | Partly |
| P7 reference systems | Every position answer names its frame and axes (`at_m`, `axes`, `from`: `measure.py:399-410`). Times are UTC with device clock offsets (`frames.py:110-123`). | **Yes** |
| P8 uncertainty | loci carries sigma, interval, cov and p on every claim (`vocabulary.py:20-23`, `310-339`) and in answers. MF carries none. The current JSON export already drops it for things: one position per thing, sightings reduced to `{region, time}` (`export.py:28-35`). | loci is ahead; its export loses it |
| Label as an identity gate | Two sightings whose labels differ can never be one thing, either in one photo (`_same`, `things.py:121`) or across photos (`_likelihood` returns 0, `things.py:221-223`). In MF terms the label as seen is a Discrete Text observation, not the feature's identity. | **Gap** (bites with real detectors) |

---

## 4. Recommendations, ranked

### R1. `at(subject, time=)`: position at any time, with interpolation by motion class and explicit gaps (MF `pointAtTime` / `leaf`)

**What.** Add an optional world-time argument to `at`. The same function serves things (sightings) and the robot (photo
centres, `device:<handle>`; for a store with no devices, the robot's photos as `camera_path(device=None)` reads them).
One helper, `position_at(subject, t)` in `entities.py`, applies P3's rules, chosen by the motion class loci already
computes (`things.py:325-351`):
- **static**: the combined place. The answer says `seen_from`..`seen_to`; outside that span it adds what `changes` knows
  (appeared, gone, or "no photo could tell").
- **moved** (between visits): Step. At t between the last sighting of place A and the first of place B, the answer is
  **unknown**, with both places and the interval in which the move happened.
- **moving**: Linear between the two bracketing sightings, when they are within `MOVING_WINDOW_S` and in one island.
  - Covariance: `(1-u)² Σa + u² Σb + (MANOEUVRE_MPS · τ)² I`, where `u = (t-ta)/(tb-ta)` and `τ = (t-ta)(tb-t)/(tb-ta)`
    (zero at both sightings, Δt/4 mid-gap).
  - This is the same manoeuvre constant the tracker used to join the two sightings (`things.py:34`, `243-244`), so one
    motion model both links and fills.
  - Across a longer gap: unknown, with `last_seen`, `next_seen` and the reach (typical speed × gap).
  - Outside the seen span: "predicted", constant velocity with the same growing radius, up to a few seconds; beyond
    that, unknown. MF Access §10(a) refuses outside the domain; loci says why and what would fix it.
- Identity: as `velocity` does, add `identity_p` and a `condition` when the bracketing sightings were joined with p < 0.95.

**Fit.** Query layer only (`entities.py`, `queries.py` wiring, the `CATALOGUE` text). No claim, no stored derivation.
**Size.** Medium: about 80-120 lines plus tests (a car crossing the frame, a parked car, a gap, the robot between two
photos).

**Questions improved.** Where the robot was over time; how objects moved; "where was the car at 10:04"; the basis of R2.

**Rules.** Future-proof: denser sightings or better trackers only tighten it. Simple: no new concept, a time argument on
an existing op. Elegant: interpolation is chosen by the motion class the resolver already has, and uncertainty comes from
the tracker's own model. MF's declared interpolation becomes something loci derives.

```
at("car-a91c", time="2026-09-24T10:04:12Z")
{"subject": "car-a91c", "time": "2026-09-24T10:04:12Z", "at_m": [41.2, -3.0, 0.1], "within_m": 2.4,
 "axes": "forward, left, up of the robot at the first photo (m)", "from": "e-3f0c…",
 "how": "between sightings 10:04:09 (e-81a2…) and 10:04:15 (e-9c04…), 6.0 s apart, straight line; radius includes 3 m/s of possible manoeuvre",
 "identity_p": 0.93}

at("car-a91c", time="2026-09-24T10:07:00Z")
{"subject": "car-a91c", "unknown": "not seen between 10:05:30 and 10:09:10 (220 s); it moves by itself, so it could be up to ~2.6 km away",
 "last_seen": {"time": "10:05:30Z", "at_m": [...]}, "next_seen": {"time": "10:09:10Z", "at_m": [...]},
 "fix": ["a photo of it nearer 10:07"]}
```

### R2. Distance between two subjects at a time and over a window, with the closest approach (MF Access Type C `nearestApproach`, API distance curve)

**What.**
1. **Fix first (small, high value).** For moving or moved subjects, `measure(a, b)` should measure both at one time: the
   later of the two last sightings, via R1. At minimum, until R1 lands, it must print each position's time and warn when
   the two positions are more than a few seconds apart. Today it silently measures between each one's own latest
   sighting (`measure.py:326-339` with `things.py:374-377`).
2. `measure(a, b, at=)`: both positions at t (R1), then the existing Monte Carlo (`sample_points`).
3. `measure(a, b, since=, until=)`:
   - **Instants**: the distance at the union of both subjects' own observation instants in the window where both have a
     position (interpolated for the other; this is MobilityDB's synchronisation), plus the analytic closest instant inside
     each pair of linear pieces (the minimum of a quadratic in t).
   - **Answer**: `closest` {distance, 95% interval, time, photos}, `farthest`, `first`, `last`, the count, and
     `not_compared` windows where either is unknown (Type C's non-overlap rule, stated instead of raised).
   - **Series**: only when it has ≤ 12 rows or `detail="full"`.
   - The closest interval is the minimum over the series **within each Monte Carlo sample**, so it also covers not knowing
     which instant was closest.
4. A still thing is a trajectory with a constant position, so thing-to-landmark (Type B) and thing-to-robot use the same
   path.
5. Optional later: `within_m=` returning the time intervals when the 95% upper bound is under d (Type B/C
   `distanceWithin`).

**Fit.** Query layer (`measure.py`, `entities.py`). Nothing stored. **Size.** Medium: about 100 lines on top of R1.

**Questions improved.** "The distance between objects over time" directly. "How close did the drone get to the car"
(robot as a subject). "What changed" (closing or separating). Numbers arrive finished (FINDINGS: agents do arithmetic
wrong).

**Rules.** Simple (time arguments on `measure`, no new op); elegant (one position-at-time function under `at` and
`measure`); future-proof. It fixes a correctness gap MF's "at the same time" rule makes obvious.

```
measure("car-a91c", "car-77e0", since="2026-09-24T10:00:00Z", until="2026-09-24T10:10:00Z")
{"a": "car-a91c", "b": "car-77e0", "window": ["10:00:00Z", "10:10:00Z"], "compared_at": 9, "level": 0.95,
 "closest": {"distance_m": 3.2, "interval_m": [2.1, 4.6], "time": "10:04:12Z",
             "how": "car-a91c seen (e-81a2…); car-77e0 between sightings 10:04:09 and 10:04:15"},
 "farthest": {"distance_m": 58.0, "interval_m": [55.1, 61.3], "time": "10:00:04Z"},
 "first": {"time": "10:00:04Z", "distance_m": 58.0}, "last": {"time": "10:05:30Z", "distance_m": 21.7},
 "not_compared": [{"from": "10:05:30Z", "to": "10:09:10Z", "why": "car-a91c not seen for 220 s"}],
 "condition": "if car-77e0's sightings are one car (joined with p as low as 0.62)"}
```

### R3. Dynamic properties of things: any observation on a sighting is a timed property of its thing (MF `temporalProperties`, Step/Discrete)

**What.**
1. In the things resolver (`things.py:_sightings`/`_entities`), collect for each sighting every observation claim in
   force on its region subject whose attribute is an extension (for example `acme.door_state` "open", `acme.colour`
   "red", `acme.plate` "KX12ABC"), plus `loci.label` and the sighting's `score`.
   - A sighting's time is its photo's (the store's one world clock for evidence, `frames.py:110-123`).
   - A claim on an entity or name with no evidence takes `valid_from`/`valid_to` as its time. This is the first reader
     of those fields.
   - Give `trust.usable`'s dedupe key `valid_from` (`trust.py:47-48`), so a timed series on one subject is not collapsed
     to its latest value. Core attributes, whose `valid_from` is None, behave exactly as now.
2. Answers use the **Step semantics with brackets** that MF's Text/Boolean properties allow:
   - `at(thing, time=)` returns each property's last value seen before t with its time, the next value seen after t, and,
     when they differ, `changed_between`.
   - `trajectory(thing)` gains `properties`: per attribute, runs of equal value `{value, from, to, seen}`, with the change
     interval between runs. Numbers are listed as Discrete readings (first, last, min, max; all with `detail="full"`).
   - `changes(since, until)` gains a `changed` list beside appeared/moved/missing (`entities.py:206`).
   - Where trusted producers disagree at one instant, the answer says `disputed` and gives both.
3. Keep MF's static/dynamic split in the answer, not in the vocabulary. `loci.label` is what the thing *is* (a
   trust- and score-weighted vote over sightings, as STORE.md:156 already promises), shown with `labels_seen` counts.
   Everything else on sightings is a dynamic property. No new attribute and no interpolation declarations.

**Fit.** Resolver (things) plus answers of existing queries. It keeps the extension promise (`vocabulary.py:1-4`: "kept
and queryable before loci understands it") by *understanding* every extension on a sighting generically.

**Size.** Medium: about 120 lines plus tests (a door closed then open; a car's colour read in two lights; two producers
disagreeing).

**Questions improved.** "How objects have changed over time" (door open or closed, lights, colour as seen, what a sign
says), "what changed", "what was believed when" (with `as_known_at`). It also feeds "same car?" (R4) with plate and colour
evidence.

**Rules.** Future-proof: new detectors and VLM producers add properties with no migration. Simple: no new claim kind;
the region already carries the time. Elegant: one rule (an observation on a sighting is a property of its thing at that
photo's time) replaces per-property schemas. MF's `interpolation` enum is reduced to what honest sparse observations
support, "last seen / next seen".

```
at("front-door", time="2026-09-24T10:06:00Z")
{..., "properties": {"acme.door_state": {"value": "open", "seen_at": "10:05:40Z", "p": 0.9, "by": "vlm-doors",
   "before": {"value": "closed", "last_seen": "10:02:01Z"}, "changed_between": ["10:02:01Z", "10:05:40Z"],
   "next": null}}}

changes(since="2026-09-24T10:00:00Z")
{"changed": [{"entity": "front-door", "property": "acme.door_state", "from": "closed", "to": "open",
              "between": ["10:02:01Z", "10:05:40Z"], "evidence": ["e-77d1…#box=…", "e-90aa…#box=…"]}], "appeared": [], ...}
```

### R4. The label as seen is an observation, not an identity gate (MF: Text dynamic attribute with Discrete interpolation vs static class)

**What.**
- Replace the hard label gates with a confusion factor:
  - `_same` (`things.py:121`) for boxes in one photo that agree in place and depth;
  - `_likelihood` (`things.py:221-223`) across photos, multiplied by `LABEL_AGREE` (1.0), `LABEL_CONFUSABLE` (for
    example 0.2 within a small group: car/van/truck/bus; person/cyclist) or `LABEL_OTHER` (for example 0.02), weighted by
    the sighting scores.
- Open-vocabulary detectors (Grounding DINO/OWLv2, loci's planned add-ons) emit free text ("sedan", "car"), so exact slug
  equality will split real tracks.
- The entity label becomes the weighted vote of R3, reported with `labels_seen`.

**Fit.** Resolver constants and two functions. **Size.** Small: about 30 lines. The e2e and recall suites must be re-run,
because tracking changes.

**Questions improved.** "Is the car we saw 10 minutes ago the same car we saw now". Today a detector that says "truck"
once makes a second entity with no open identity question at all, since `pairs` never gets a p (`things.py:280-286`
only records weights > 0).

**Rules.** Future-proof (vocabulary drift across detectors), simple (constants, no concept), elegant (the label counts
as evidence like position and embedding already do).

```
entities()  →  "open_identity_questions": [{"same_thing": ["e-81a2…#box=…", "e-c510…#box=…"], "p": 0.58,
                 "entities": ["entity:car-4b1e"], "decided": "joined", "labels_seen": {"car": 6, "truck": 1}}]
```

### R5. Trajectories as segments with explicit gaps, a time window, and a lifespan (MF sequences, `subTrajectory`, `time`)

**What.**
- `trajectory(thing, since=, until=)` (MF `subTrajectory`, the robot already has it in `camera_path`) returns `segments`
  split where Δt > `MOVING_WINDOW_S` or the island changes. Each segment has `interpolation` ("linear" or "still", the
  rule R1 uses), `distance_m` with a 95% interval and `seconds`. Between segments comes a `gap` {`seconds`, `moved_m`
  interval}.
- Points carry per-sighting `label`, `score`, `sigma_m` and R3 properties.
- `entities()` gets `first_seen` beside `last_seen` (`entities.py:30`), making the lifespan one field.
- This stops `average_mps` being reported across hours-long gaps (`entities.py:158-165`).

**Fit.** Query answers. **Size.** Small: about 40 lines.

**Questions improved.** How objects moved; speeds; presence over time ("when did we first see it").

**Rules.** Passes all three. It implements what STORE.md:217-218 already says.

### R6 (low). Exports: carry the time series in loci's JSON, and add MF-JSON as an optional second format

**What.** Today `scene()` exports one position per thing and reduces sightings to `{region, time}` (`export.py:28-35`),
so an export cannot show how anything moved. Two changes:
1. **Fix loci's JSON.** Add each sighting's position, sigma and properties.
2. **Add `export(kind="mf-json")`**, a FeatureCollection in strict 19-045r3 (not the MEOS dialect):
   - **One feature per thing**:
     - `id` = handle; `time` = [first_seen, last_seen];
     - `properties` = {label, name, motion, identity};
     - `temporalGeometry` = a `MovingGeometryCollection` with one `MovingPoint` prism per R5 segment (interpolation
       `Linear` for moving segments, `Discrete` otherwise), so gaps are real gaps;
     - `temporalProperties` = one ParametricValues on the sighting times: `label` (Text, Discrete), `score` (Measure,
       Discrete), `sigma_m` (Measure, form `MTR`, Discrete), `photo` (Text, Discrete: provenance), and R3 properties
       (Step for text).
   - **One feature for the robot**: a MovingPoint of body positions with `orientations` (roll, pitch, yaw in degrees
     from the body rotation, sign-checked against the right-hand rule; the lossy quaternion-to-Euler conversion stated).
   - **Coordinate systems**: `crs` = `Link` to a WKT2 `ENGCRS` describing the island (forward, left, up in metres from
     the first photo). CRS84h only for GPS-anchored islands.
   - **Constraints**: combine same-instant sightings first (datetimes must be strictly increasing). Say in the file that
     sigma is a loci convention MF readers will ignore.

**Fit.** `export.py`. **Size.** Small: about 60-80 lines. Standard library only.

**Questions improved.** None for agents directly. It lets people check loci's beliefs in MovingPandas (`read_mf_json`)
or a Cesium/STINUUM viewer, and gives Dan an interchange path to MobilityDB (through its dialect) without a dependency.

**Rules.** Future-proof (text format, an ISO/OGC lineage), simple (one function), but it is a second representation to
keep correct. Low priority.

---

## 5. What not to adopt

- **MF-JSON (or any MF encoding) as the record or as the agent-facing answer.** It has no uncertainty member (P8), no
  record time or provenance, asserts identity instead of weighing it, uses Euler angles, requires sorted unique instants
  (late arrivals are the writer's problem) and comes in drifting dialects. Parallel arrays cost tokens and invite
  agent-side arithmetic. loci's claims and answers are strictly richer; MF stays an export (R6).
- **The OGC API - MF resource model** (collections/items/tgsequence/tproperties with PUT/DELETE). It contradicts the
  append-only ledger (DELETE of a temporal value), the five-tool MCP surface and "one store per robot, nothing central".
  Borrow its query ideas (`leaf`, window, derived series), not its REST shape.
- **Declared per-property interpolation** (Quadratic, Cubic/Catmull-Rom, Regression, custom parametric URLs). With
  sightings seconds to minutes apart, splines invent smoothness and Regression extrapolates beyond the data. Both are
  false precision against loci's honest-interval rule. loci chooses the rule from the motion class (R1) and gives "last
  seen / next seen" for properties (R3); producers never declare interpolation.
- **Prism, MovingPolygon, MovingPointCloud, and base model + orientations for things.** No producer supplies per-time
  object shape or pose today, and no question in Dan's list needs it. A producer that estimates object yaw can write an
  extension attribute on its sightings now (R3 makes it a timed property). Add a resolver only when a question needs it.
- **Most of MF Access.** Not worth the concepts: `snapToGrid`, `positionAtTime` (linear referencing), `timeAtDistance`,
  `timeAtCumulativeDistance`, `accelerationAtTime` and the `/acceleration` curve (differentiating positions seconds apart
  and metres uncertain is noise), the geometric predicates `equals`/`disjoint`/`intersects`/`intersection`/`difference`
  on trajectories, and `durationWithin`. The subset that answers agent questions is pointAtTime (R1), nearestApproach and
  distanceWithin (R2), subTrajectory (R5), velocityAtTime (built) and cumulative distance (built for the robot, R5 for
  things).
- **MF's identity model.** A writer-asserted `id` with a lifespan, and no model of merges, splits or "maybe the same".
  loci's identity hypotheses with p (`things.py:255-297`, `entities.py:57-65`) are already ahead; keep them.
- **WGS84 as the default frame.** loci is local-first; ENU/CRS84 only through the GPS anchor.
- **A vocabulary-level split into `properties` and `temporalProperties`.** In loci everything is a claim with evidence
  and time. The static/dynamic distinction belongs in how the resolver answers (vote vs series), not in two storage
  forms.

---

## 6. Open questions and uncertainties

- **Gap threshold for Linear.** `MOVING_WINDOW_S` (600 s) separates "moving" from "moved" in `_motion`. For
  interpolation, a car could be kilometres away mid-gap. The manoeuvre radius keeps it honest, but a cap at `typical
  speed × gap` beyond which the answer is unknown may read better. Needs a botyard check against truth.
- **The robot as a subject** for R1 and R2: `device:<handle>` exists only when the feed writes `loci.taken_by`. A
  reserved word (`robot`) is simpler for agents but adds a subject form. Design choice for Dan.
- **Numeric dynamic properties** (battery, temperature, a gauge reading): Discrete readings seem enough for perception
  producers; Linear might matter for telemetry. Wait for a question that needs it.
- **Claims on entity handles with `valid_from`.** Handles are derived and can change when tracking changes (aliases
  mostly cover this, `things.py:160-163`). Should timed properties prefer region subjects (stable evidence) and treat
  entity-handle claims as secondary?
- **Budget for R2 series**: are 12 rows plus closest/farthest/first/last right for agent tokens? Measure in the e2e
  suite.
- **Unverified.** The ISO 19141 abstract wording (the ISO page refused the fetch; the text comes from retailer listings
  via search). The Testbed-17/18 MF engineering reports (pages over 10 MB). SensorThings `resultQuality`/`validTime`
  multiplicities. Whether ParametricValues `datetimes` must be increasing (the tproperties clause does not say; geometry
  and `leaf` do). The OGC API schema's scalar `values` (looks like an erratum). No public OGC API - MF Part 2 or "MF-JSON
  for sensors" work item was found as of 2026-09-24.
