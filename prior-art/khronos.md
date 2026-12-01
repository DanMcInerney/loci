# Khronos and the MIT-SPARK spatio-temporal lineage: what loci should learn

Researcher report for loci (2026-09-24). Scope: Khronos (RSS 2024) and its source, Spark-DSG, Hydra, and the
long-term-mapping work around it (Panoptic Multi-TSDFs, POCD, the persistence filter, Perpetua, DAAAM, LT-Mem).
The focus is Dan's two questions: **"is the car we saw 10 minutes ago the same car we see now?"** and **"what changed
since I was last here?"**

loci code was read in the loci repository (HEAD `1185daf`). Every loci gap below was also **run**: a probe
script (`scratchpad/khronos/probe.py`
and `pairs.py` beside it, run with loci's own venv and `PYTHONDONTWRITEBYTECODE=1` against throwaway places in the scratchpad, nothing
written to the loci repo) builds the scenarios with loci's own test helpers (`tests/scenes.py`). Results are quoted in
§3.

---

## 1. The system in brief

- **Khronos** ([paper, arXiv 2402.13817](https://arxiv.org/abs/2402.13817); [code](https://github.com/MIT-SPARK/Khronos),
  BSD-3) is MIT SPARK's real-time "spatio-temporal metric-semantic SLAM": from RGB-D + odometry + semantic masks it
  builds a dense map whose objects and background carry *when they were present*, and it re-estimates that history
  after loop closures. RSS 2024 Outstanding Systems Paper. C++; ROS 2 Jazzy since Oct 2025 (README: "in active
  development"); depends on Hydra, GTSAM, Spark-DSG. Linux only in practice.
- **Spark-DSG** ([repo](https://github.com/MIT-SPARK/Spark-DSG)) is the scene-graph data structure (C++ with Python
  bindings) that holds Khronos's objects; its `KhronosObjectAttributes` carry the presence intervals.
- **Hydra** ([repo](https://github.com/MIT-SPARK/Hydra)) is the static 3D scene-graph builder Khronos extends (active
  window frontend, pose-graph backend).
- **Follow-ups:** DAAAM ([arXiv 2512.00565](https://arxiv.org/abs/2512.00565), [code](https://github.com/MIT-SPARK/DAAAM),
  BSD-3; README says CVPR 2026) builds 4D scene graphs on the Khronos frontend and answers spatio-temporal questions
  through LLM tool calls; UQ-DAAAM ([2606.08277](https://arxiv.org/abs/2606.08277)) adds caption uncertainty. LT-Mem
  ([2608.19059](https://arxiv.org/abs/2608.19059), DGIST, Aug 2026) explicitly critiques Khronos for not keeping "an
  identity-preserving event log".
- Users: research labs (MIT SPARK, ARL DCIST, Amazon-funded). No production users found.

---

## 2. Patterns and techniques

### P1. Fragments: a track ends where local consistency breaks

Khronos factorises the map into **object fragments** `Y_k`: observations of one object grouped only while "the time
between consecutive observations is < τ" and the object has not changed (paper §IV, eqs. 8-9, Fig. 2). A fragment is
built in the **active window** and frozen when it leaves it. Everything across fragments (same object again? moved?
gone?) is decided later, globally.

- Active-window tracker ([`max_iou_tracker.h`](https://github.com/MIT-SPARK/Khronos/blob/main/khronos/include/khronos/active_window/tracking/max_iou_tracker.h),
  [`track.h`](https://github.com/MIT-SPARK/Khronos/blob/main/khronos/include/khronos/active_window/data/track.h)):
  greedy max-IoU association, same label; a track deactivates after `temporal_window` (3 s in the deployed
  [`uHumans2.yaml`](https://github.com/MIT-SPARK/Khronos/blob/main/khronos_ros/config/mapper/uHumans2.yaml)); it must
  be seen `min_num_observations` = 15 times to exist; a `Track` has `first_seen`, `last_seen`, `is_dynamic`,
  `confidence` ("Probability estimate [0-1] the object exists").
- A dynamic object must move at least `min_dynamic_displacement` = 1 m (config; paper "D = 1 m"), else it is noise.
- Dynamic objects keep `trajectory_timestamps` + `trajectory_positions` and are **excluded from change detection**
  ([`ray_object_change_detector.cpp`](https://github.com/MIT-SPARK/Khronos/blob/main/khronos/src/backend/change_detection/objects/ray_object_change_detector.cpp):
  `if (!attrs.trajectory_positions.empty()) continue;`).

### P2. Presence is a list of intervals bounded by evidence on both sides

Per object, Spark-DSG stores
([`node_attributes.h`](https://github.com/MIT-SPARK/Spark-DSG/blob/main/include/spark_dsg/node_attributes.h)):

```cpp
// Sequence of observation starts and ends.
std::vector<uint64_t> first_observed_ns;
std::vector<uint64_t> last_observed_ns;
```

The change detector fills, per fragment
([`change_state.h`](https://github.com/MIT-SPARK/Khronos/blob/main/khronos/include/khronos/backend/change_state.h)):

```cpp
struct ObjectChange { NodeId node_id; NodeId merged_id = 0ul;
  uint64_t first_absent = 0ul;  uint64_t last_absent = 0ul;
  uint64_t first_persistent = 0ul; uint64_t last_persistent = 0ul; };
```

(Fields as in the header, compacted. From `ray_object_change_detector.cpp`: `first_absent` is the nearest confident
absence before the object's observed window, `last_absent` the nearest after it; `first_persistent`/`last_persistent`
the furthest presence evidence before/after.)

Four kinds of time per visit: last seen **absent** before, first **evidence** of presence (a detection, or geometry
matching the object's surface while undetected: "persistent"), last evidence, first seen absent after. The reconciler
([`reconciler.cpp`](https://github.com/MIT-SPARK/Khronos/blob/main/khronos/src/backend/reconciliation/reconciler.cpp),
`estimatePresenceTimes`) then sets:

- `first_evidence = min(first_persistent, first_seen)`, `last_evidence = max(last_persistent, last_seen)`;
- appeared at `(first_absent + first_evidence) / 2`, disappeared at `(last_evidence + last_absent) / 2`: "Assuming that
  objects have a uniform probability of appearing or disappearing, the minimum expected error estimate ... [is] the
  middle of that window" (paper §V-C);
- no absence evidence: `time_estimates_conservative ? first_evidence : 0` and `... ? last_evidence : UINT64_MAX`
  (deployed: `false`, i.e. **present since forever and until forever unless contradicted**).

Presence at a query time
([`khronos_attribute_utils.cpp`](https://github.com/MIT-SPARK/Khronos/blob/main/khronos/src/utils/khronos_attribute_utils.cpp)):
`isPresent(attrs, t)` is true when the latest `first_observed_ns ≤ t` is later than the latest `last_observed_ns ≤ t`;
`hasAppeared` / `hasDisappeared` are the same walk. Multiple intervals are native: an object can leave and come back.

### P3. Evidence of absence is geometric, never "not detected"

"Fragments only contain positive observations ... To resolve this evidence-of-absence vs. absence-of-evidence problem,
we perform an additional geometric verification step" (paper §V-C). Mechanism:

- A **library of rays**: each background mesh vertex leaving the active window gets one ray from the robot position at
  the middle of its observation window to the vertex (`ray_policy: Middle`), hashed coarsely (`block_size` 0.5 m) so
  loop-closure deformations only need a rehash.
- For each object, every 100th surface vertex (`query_subsampling`) is tested against rays near it
  ([`ray_verificator`](https://github.com/MIT-SPARK/Khronos/blob/main/khronos/include/khronos/backend/change_detection/ray_verificator.h)):
  radial distance > `radial_tolerance` (0.08 m) → no overlap; the ray ends > `depth_tolerance` (0.3 m) **beyond** the
  point → the ray passed through it: **absent**; ends > 0.3 m **before** it → **occluded** (no information); else
  **match** (present, even if undetected).
- Votes are binned by time (`temporal_resolution` 5 s, `window_size` 5, config) and a bin counts as absent when ≥
  `absence_confidence` = 0.6 of its rays say so (paper: "at least c_ray = 60% ... within τ_ray = 5 s"). The nearest
  confident absence before and after the object's own observed window (± `time_filtering_threshold` 3 s) becomes
  `first_absent` / `last_absent`.
- Stated failure: "change detection in large open spaces with sparse surfaces would perform poorly" (§VII), because a
  ray needs a background surface behind the object.

### P4. Identity across fragments: candidate edges decided globally, geometry only

On revisits, candidate edges `E_YY` join fragments "that have identical labels ... and whose bounding boxes overlap",
modelled as a pure-translation constraint between centroids, solved with the robot pose graph under a truncated
least-squares loss with Graduated Non-Convexity, which classifies each candidate as inlier (merge) or outlier (paper
§V-B, eq. 17). Presence is estimated per fragment **before** merging and the merged object **appends** the intervals
(`addPresenceDuration`), so "present 10:00-10:02, absent, present 10:08-" is representable.

Stated limits (§VII): "we currently only associate fragments geometrically, meaning that fragments that have moved are
not associated. Incorporating fragment descriptors would allow reasoning about the history of moving objects". So in
Khronos a **moved object is a disappearance plus a new object**, and a **same-label object in the same spot is merged**,
whether or not it is the same one. Khronos has no identity probability.

### P5. Two clocks: belief time T and world time t

`SpatioTemporalMap::getDsg(robot_time)` returns "the scene graph containing all information available up to the given
robot time" ([`spatio_temporal_map.h`](https://github.com/MIT-SPARK/Khronos/blob/main/khronos/include/khronos/spatio_temporal_map/spatio_temporal_map.h));
inside it, presence intervals answer world time t. Fig. 7 of the paper plots change recall over the (T, t) triangle and
shows loop closures propagating back and improving beliefs about earlier times.

### P6. Change-detection evaluation over the (T, t) triangle

Paper §VI-A and [`object_evaluator`](https://github.com/MIT-SPARK/Khronos/blob/main/khronos_eval/include/khronos_eval/object_evaluator.h):

- predicted objects matched to truth by centroid within `max_matching_distance` 0.5 m, same class required
  (`match_require_semantics`), with over/under-segmentation compensated;
- per query time t: an object "appeared"/"disappeared" per `hasAppeared`/`hasDisappeared`; TP when the matched truth
  object has the same change label; unmatched predictions are "hallucinated", unmatched truth "missed";
- **recall is over all entities existing at t, not only those the robot observed**;
- `L_4D = 2/T² ∫₀ᵀ ∫₀^T' L(M_T'(t)) dt dT'`: each metric averaged over the belief-time/world-time triangle.

Critical note: the reported F1 values are not the harmonic mean of the reported P and R (Table II: P 31.3, R 69.1,
F1 64.6; Table III changes: P 87.0, R 66.7, F1 93.9, which is impossible for one F1), presumably because each metric is
averaged over the triangle separately. Change F1 in simulation sits well below object-detection F1 (Table I).

### P7. Related long-term mapping mechanisms

- **Panoptic Multi-TSDFs** ([arXiv 2109.10165](https://arxiv.org/abs/2109.10165)): each object is a submap with state
  `{persistent, unobserved, absent}`; a re-observed inactive submap is compared point-by-point with active ones; it is
  conflicting or matching when a weighted count exceeds 20 points or 2% of its surface points. "Erroneous matches or
  rejections ... are corrected for later on. Far back in time submaps are unknown, and can become absent or persistent
  again when observed." Same-class matches are fused.
- **POCD** ([arXiv 2205.01202](https://arxiv.org/abs/2205.01202), RSS 2022): per object a Gaussian over geometric change
  × Beta over "stationarity" (inlier/outlier counts); objects with ≥ θ_vis of their points in the frustum but no
  associated observation are "unobserved" and get a large pseudo-change; objects whose E[stationarity] falls below a
  threshold are erased. Association: Hungarian on pose change + ICP dissimilarity + class mismatch; "for objects
  displaced by a large distance, we believe it is not necessary to find the actual correspondence".
- **Persistence filter** (Rosen, Mason, Leonard, [ICRA 2016](https://research.google/pubs/pub43966/); code
  [GPL-3](https://github.com/david-m-rosen/Persistence-Filter)): each look is a binary detection with missed-detection
  `P_M` and false-alarm `P_F`; survival time `T` has a prior; `p(X_t=1 | Y_1:N) = p(Y_1:N | T ≥ t) S_T(t) / p(Y_1:N)`,
  computed recursively in constant time. The survival prior sets how belief decays with no looks; the authors recommend
  an exponential (constant hazard) and a "general-purpose" log-uniform prior on its rate when nothing is known.
- **Perpetua** ([arXiv 2507.18808](https://arxiv.org/abs/2507.18808), IROS 2025): chains persistence and **emergence**
  filters (a feature may reappear), mixtures of priors selected by posterior, switching at p < 0.05 / > 0.95; learns
  priors by EM from many observations; on a real parking-lot dataset (UFPR04) balanced accuracy 0.823.
- **DAAAM** ([arXiv 2512.00565](https://arxiv.org/abs/2512.00565)): merges fragments on revisit by geometry plus CLIP and
  sentence-embedding features; each fragment keeps an "observation_timeline (list of start- and end-observations)";
  the agent gets tools (`get_objects_in_radius`, `get_region_information` with "entry/exit positions and times",
  `get_agent_trajectory_information`, semantic search) returning `first_observed`/`last_observed` per object
  ([tools](https://github.com/MIT-SPARK/DAAAM/tree/main/src/daaam/scene_understanding/tools)). Metrics on OC-NaVQA:
  question accuracy 0.711, position error 41.75 m, **temporal error 1.79 min**.
- **LT-Mem** ([arXiv 2608.19059](https://arxiv.org/abs/2608.19059)): events `{appear, disappear, move, re-appear, none}`
  logged per session; cross-session identity is a weighted sum of five evidence scores with **spatial proximity weighted
  0.05 and feature similarity 0.45**; ambiguous cases go to a constrained LLM judge. (Its thresholds are not published;
  **unverified** beyond the paper text.)

---

## 3. Gap analysis against loci

What loci runs today, confirmed in code and by the probe:

| Pattern | loci today | Evidence |
| --- | --- | --- |
| P1 fragments end when consistency breaks | **Partly.** One tracker over all time; `MOVING_WINDOW_S = 600` separates "moments apart" from "a later visit" (`things.py:36`, `:239-247`), but nothing ends a track when the thing was seen absent | `things.py:217-253` never reads any absence evidence |
| P2 presence intervals with bounds | **No.** An entity has sightings and `last_seen` (`entities.py:25-47`); no first-absent / last-absent, no intervals, no "present at t". STORE.md §7 promises "Each entity's persistence probability is updated by sightings and by evidence of absence" (`STORE.md:227-229`) and §5 "a persistence probability and change events" (`STORE.md:158`); `grep persist src/loci` finds nothing | `entities.py`, `things.py` |
| P2 "present but undetected" extends presence | **No.** `_seen_absent` computes `"present but not detected"` (`entities.py:197`) but `changes` files it under "not seen again, but no later photo could tell" (`entities.py:235-238`) | probe, code |
| P3 absence only from geometry, occlusion aware | **Yes for depth maps, single pixel.** `_seen_absent` projects the thing's centre, reads one depth pixel (`entities.py:186`), absent if reading > expected·1.15 + 0.3 m, hidden if < expected·0.85 − 0.3 m (`:193-196`). **No evidence at all without a depth map** (`:182-184`, `:187-192`: "no depth") | probe F, H |
| P3 applied between sightings | **No.** `changes` checks photos before the first sighting (`entities.py:209-218`) and after the last (`:228`), never the gaps between sightings | probe A |
| P4 identity across a gap is a hypothesis | **No, and worse than Khronos in one way.** Geometry at the same spot gives p ≈ 1: the "still" density (~0.1-0.3 per m³) is set against `NEW_THING_DENSITY = 5e-6` (`things.py:39`, `:281`), so a lookalike in the same spot is joined with p 0.99999 and never reaches `open_identity_questions` (listed only for 0.2 ≤ p < 0.8, `entities.py:60`) or the agenda (`queries.py:298-303`). Embeddings help only when present (`things.py:250-252`); the botyard feed sends none | probe A, G, I |
| P5 belief time × world time | **Half.** Record time is first-class (`as_known_at`, `queries.py:69-82`); world time is a filter only on `changes(since, until)` and `velocity(at=)`. No `entities(at=)`, no `at(thing, at=)` (`queries.py:176-180`) | code |
| "What changed since I was last here" | **No.** `near()` lists photos whose **camera** was within a radius (`path.py:68-97`), not photos that looked at the place; `changes` has no spatial filter (`queries.py:52`, `:189-190`) | code |
| P6 change metrics | **No** change-detection test beyond unit tests (`tests/test_things.py:86-175`); FINDINGS lists "noticing what changed" as an open mission (`FINDINGS.md:85`) | docs, tests |
| Robot feed can express "I looked and saw nothing" | **No.** botyard writes a frame, clock, camera, pose and one `loci.sighting` (+ `loci.position`) per detection, no depth and no statement that the detector ran (`botyard/src/botyard/memory.py:170-201`); `runs` rows do not record their input evidence (`ledger.py:24-26`). A frame with no detections is indistinguishable from a frame nobody ran a detector on | code |

**Probe results** (loci's own resolver; timings are world time; "saw past" = a depth map that reads 40 m where the car
was 10 m away):

| Scenario | loci says | Truth |
| --- | --- | --- |
| A. Car at 10:00; 10:05 depth photo sees past its spot; a same-label car at 10:10, 0.2 m off | one entity `car-e383`, `static`, 2 sightings; identity p **0.999993**; no open question; `changes()` → `{"appeared": [], "moved": [], "missing": []}` | the car left; another (or the same) car arrived |
| C. Same at 9 minutes (inside `MOVING_WINDOW_S`) | identical to A | same |
| D. Car at 10:00; 10:05 empty; a car 4 m away at 10:11 | one entity, `moved`, `moved_m` 4.09 (3.89-4.28), p 0.973 | cannot tell "moved" from "another car" |
| G/I. As the botyard feed (ranged detections, no depth): car 10:00, frame at 10:10 looking at the spot with no detection, car at 10:20 | one static entity; `velocity` → `speed_mps 0.001 [0.0, 0.003]`, **`identity_p 1.0`**, over 1200 s | the car was not there at 10:10 |
| E. Car 10:00, depth photo 10:05 sees past | `missing: gone: a later photo looked where it was and saw past it` | correct |
| H. As E but ranged, no depth | `missing: not seen again, but no later photo could tell (hidden or no depth)` | the detector looked and did not see it |

So today, for Dan's exact question, loci answers "same car, never moved, 0.001 m/s, p 1.0", and for "what changed"
it answers "nothing". Khronos would get the *presence* right (A: disappeared between 10:00 and 10:05, a presence
interval from ~10:07) but would still merge the two cars by label and overlap (P4).

---

## 4. Recommendations (ranked)

### R1. Evidence of absence for any sensor: a `loci.searched` claim and per-thing looks — **high priority, medium**

**What.** One new observation attribute, written by whoever ran the detector on a photo (the robot's software, a
detector add-on):

```
loci.searched  subject: <photo>  value: {"labels": ["car", "person"] | ["*"], "range_m": 60}
               uncertainty: {"p_miss": 0.2}          # the chance the detector misses a thing it should see (default 0.3)
```

meaning "this photo was searched for these kinds out to this range; everything found is claimed as sightings". It is
an observation about evidence (not derived), trust-weighted like any claim, retractable. `p_miss` is the persistence
filter's `P_M`; the scorecard can later check it against outcomes.

Then one resolver function (generalising `entities._seen_absent`, moved next to the tracker in `things.py`) computes a
thing's **looks**: for every photo in its island, is its place in view (projects inside the image; within `range_m`),
and what did the photo say:

| look | when | weight as evidence of absence |
| --- | --- | --- |
| `seen` | a sighting in that photo joined the thing | presence |
| `surface, not detected` | depth at its place matches (Khronos "persistent") | presence |
| `saw past` | depth reads beyond it (Khronos "absent") | strong: p_miss ≈ 0.01 |
| `searched, not found` | a `loci.searched` covers its label and range, no sighting joined | weak: the claim's `p_miss` |
| `hidden` | depth, or a nearer sighting's box covering its pixel, is in front | none |
| `not in view` / `not searched` | – | none (absence of evidence) |

Two details from Khronos that matter: test several pixels of the thing's old box and vote (≥ 60% "saw past", as
`absence_confidence` 0.6) instead of one centre pixel (`entities.py:186`); and count at most one look per 5 s per
camera (Khronos bins votes at 5 s), because consecutive frames miss together. A place is **confidently vacated** when
the chance that it was there and every look missed it, `∏ p_miss`, is ≤ 0.05: one depth see-through, or two detector
misses at 0.2.

**Fit.** Vocabulary (+1 attribute), things resolver (+1 function), botyard feed (+1 draft per frame, one line in
`memory.py`), docs/robots.md step 5. Nothing stored that is derived.

**Questions improved.** "Is it still there?", "what changed?", "when did it leave?", and it is the input R2 and R3 need.
Without it, a robot without depth maps (botyard today) can never say "gone".

**Rules.** Future-proof: any detector, any range sensor, depth optional; a better detector just states a lower
`p_miss`. Simple: one attribute; looks are computed like every other belief. Elegant: absence becomes evidence the same
way presence is, with its source and trust.

### R2. Presence as visits with bounded change times, and "at a time" — **high, medium**

**What.** From sightings + looks (R1), the things resolver derives for each entity a list of **visits** (Khronos's
`first_observed_ns`/`last_observed_ns` vectors with the four bounds of `ObjectChange`):

```json
"presence": [
  {"arrived_between": [null, "10:00:00"], "seen": ["10:00:00", "10:00:40"], "confirmed_until": "10:02:10",
   "left_between": ["10:02:10", "10:05:00"], "left_by": "10:05:00 depth saw past its place (photo p1)"},
  ...],
"now": "gone since 10:05:00 at the latest"            // or "present (seen 10:10:00)" or "unknown: not looked at since 10:00:40"
```

`confirmed_until` uses "surface, not detected" looks (Khronos's `last_persistent`); `null` bounds mean no look could
tell (Khronos's non-conservative default is "forever"; loci should say "unknown" instead, per its contract). Report the
window, plus its midpoint as `left_about` with the window as the 95% interval (Khronos's midpoint is the minimum
expected-error estimate under a uniform prior), because agents need the finished number.

Expose it: a compact `presence` line in `entities()`/`find()` summaries, visits in `trajectory` (legs never span a
confident absence), `changes` bounds (`arrived_between`, `left_between`, and a `returned` class, LT-Mem's "re-appear"),
and a world-time filter `entities(at=<time>)` / `at(thing, at=<time>)` that answers present / absent / unknown with the
look that decided it (Khronos `isPresent`; combined with `as_known_at` this is the full (T, t) pair).

**Fit.** Resolver + `entities.py` answers; `queries.py` gains `at=` on two existing ops. No new stored concept.

**Questions improved.** "When did the car leave?", "was the gate open at 10:05?", "how long was it parked?", "where was
everything when I passed at 10:05?", distances over time (`measure` between two things only means something while both
are present).

**Rules.** Simple: presence is sightings plus looks, nothing else; elegant: one derivation feeds `entities`,
`trajectory`, `changes` and `at`; future-proof: better looks (R1) sharpen every bound without new code.

### R3. A confident absence ends the track; identity across it rests on appearance, never on place — **high, small-medium**

**What.** This is P1 + P4 with Khronos's limitation fixed. In `Things._likelihood` (`things.py:217-253`): if the looks
between the track's last sighting and the new one include a confident vacancy of the track's place (R1), geometry is no
longer identity evidence, because "the same car came back to its spot" and "another car took the spot" put the new
sighting in the same place. The link weight becomes `NEW_THING_DENSITY × appearance_odds` (1 when there is no
embedding or name), so the pair is **kept apart at p ≈ 0.5** unless appearance or a `loci.same_as` claim says
otherwise (`_weight`, `things.py:299-306`, already lets same_as win). The join test must then be strict: today
`things.py:287` joins at exactly `p = JOIN_P = 0.5`, which would join the even-odds pair. Two consequences, both already
built:

- the pair appears in `open_identity_questions` and the `agenda` as "are X and Y the same thing?" with the crops to
  compare (`queries.py:298-303`);
- `velocity`/`trajectory` across the pair answer conditionally ("if the same car, p 0.50"), and `velocity` across a
  confident absence answers `unknown: it was away between 10:05 and 10:10`, not "0.001 m/s".

`_motion` (`things.py:325-351`) then never calls "static" a thing whose visits have a gap it was seen absent in.

Also add a direct query, since Dan asks exactly this and the listing is keyed by sighting IDs:

```
same(a, b): whether two things (or sightings) are one: p, what it rests on (place, kind, time, looks between,
            appearance, claims) and what would settle it
```

For an unobserved gap (no looks between), keep today's behaviour (Khronos also assumes continuity when nothing
contradicts it) but say so: `"continuity": "not watched 10:00:40-10:20:00"`.

**Rules.** Simple: no new prior, no new state; it removes a false certainty. Elegant: the existing hypothesis machinery
(`pairs`, `open_identity_questions`, agenda, same_as) does the rest. Future-proof: an appearance add-on or a better
re-ID model plugs in through `embedding` without touching the rule. LT-Mem's weights (place 0.05, appearance 0.45) and
the vehicle lookalike failures loci's RESEARCH.md already cites point the same way.

**Example (after R1-R3), scenario A:**

> Agent: `query("same", "car-e383", "car-5a1c")`
>
> ```json
> {"same": ["car-e383", "car-5a1c"], "p": 0.5, "decided": "kept apart",
>  "rests_on": {"place": "0.22 m apart (0.0-0.9): the same spot", "kind": "both car",
>               "between": "10:05:00 photo p1 looked at the spot and saw past it (car-e383 left between 10:00:00 and 10:05:00)",
>               "appearance": "no embeddings on either sighting"},
>  "unknown": "the spot was empty in between, so its place cannot tell car-e383 back from another car",
>  "fix": ["look at both crops (p0#box=264,216,284,236 and p2#box=274,216,294,236), then claim loci.same_as with your p",
>          "run the appearance add-on on both photos"]}
> ```

### R4. `changes` around a place: "what changed since I was last here" — **medium, small once R1-R2 exist**

**What.** `changes(since=, until=, near=, radius_m=)`. With `near` (a photo, thing or named point) and no `since`,
`since` is the end of the previous visit to that area. A visit is a run of photos that **looked at** the area (R1 looks),
not photos whose camera was nearby (`path.py:79-85`). Classes follow Khronos/Panoptic Multi-TSDFs (persistent /
absent / unobserved) and LT-Mem (re-appear):

```json
{"area": "within 15 m of camera p42", "since": "2026-09-20T10:00:40Z (your last visit: 10:00:00-10:00:40)",
 "gone":     [{"entity": "car-e383", "left_between": ["10:00:40", "10:05:00"], "by": "10:05:00 saw past its place"}],
 "arrived":  [{"entity": "car-5a1c", "arrived_between": ["10:05:00", "10:10:00"],
               "maybe": {"entity": "car-e383", "p": 0.5, "resolve": "same(car-e383, car-5a1c)"}}],
 "moved":    [],
 "still":    [{"entity": "bench-12ab", "confirmed": "10:10:00"}],
 "not_checked": [{"entity": "bin-77aa", "last_seen": "10:00:10", "why": "no photo since looked at its place",
                  "look": "from here: 14.2 m, turn 35 left"}]}
```

`not_checked` is the Khronos lesson that recall is over everything that exists, not what was re-observed: the agent
must see what it did not verify, with how to go and look (loci's `measure(photo, thing)` already gives the turn).

**Rules.** No new concept (a filter on an existing query plus the visit definition); answers the question as asked, in
one call, with finished numbers.

### R5. Adopt Khronos's change metrics in loci's tests — **medium, small (tests only)**

- **Presence accuracy over the (T, t) triangle** (P6): after each frame T of a botyard or synthetic run, for world
  times t ≤ T, compare `entities(at=t)` as known at T with truth; report precision and recall, with recall over things
  that existed at t **and** over things a look covered (to separate coverage from memory). loci's `as_known_at` makes
  this cheap. State how metrics are averaged (Khronos's are not reproducible from its own P/R).
- **Change P/R/F1** per label (arrived, gone, moved, returned), matched to truth by class and centroid ≤ 0.5 m.
- **Bound coverage**: the share of true change times inside `arrived_between`/`left_between` (should be ≥ 95%) and the
  median window width; DAAAM's "temporal error" in minutes as a secondary number.
- **Identity calibration** on revisit pairs, half true returns and half lookalike replacements: Brier score, and the
  "confidently wrong" rate (p ≥ 0.8 or ≤ 0.2 and wrong), which must be ~0; today it would be 50% of the lookalike pairs.
- One new botyard trial for Dan's question: a car leaves while the drone patrols, a same-model car parks in its spot;
  the agent is asked "is it the same car?" and "what changed at the car park?". Run it on the simulated detector and,
  per AGENTS.md, re-run the claim on `stereo_objects`.

### R6. (Optional, later) a persistence probability for "is it still there now?" — **low, small**

Only after R1-R2, and only if agents ask for a number rather than "last confirmed 10:02, not looked at since": the
persistence filter's posterior with a per-kind survival half-life (a table like `TYPICAL_SPEED_MPS`, labelled as a
prior in the answer). Reimplement from the paper (the code is GPL-3). See §5 for why not now.

---

## 5. What not to adopt

- **Khronos's geometric-only merging (label + box overlap) of fragments.** It is exactly the lookalike failure; loci
  should keep the hypothesis open (R3).
- **"Present forever unless contradicted" as an answer** (`time_estimates_conservative: false`). loci's contract is
  "unknown with what would settle it"; the visit list says "not looked at since".
- **The midpoint alone as a change time.** Give the window and the midpoint together.
- **Dense TSDF / mesh background change detection and the ray library.** It needs dense depth everywhere and a surface
  behind every object (fails in open spaces, §VII), plus GTSAM and a mesh pipeline; loci's photos are sparse. R1 keeps
  the principle (absence only from a look that could have seen it) at photo granularity.
- **Majority-vote thresholds on ray counts** (`absence_confidence` 0.6 over 5-s bins) as the decision rule. Keep only
  the pixel vote inside one depth test; combine looks with `∏ p_miss`, which is interpretable in the answer.
- **Survival priors, emergence filters and learned mixtures (persistence filter, Perpetua), or per-object volatility
  (LT-Mem), now.** They answer "is it still there?" from assumed dwell times; Perpetua needs many observations per
  feature to learn them, and loci would present a prior as a probability. Revisit only as R6.
- **Storing presence intervals or an event log** (Khronos writes change fields into the DSG; LT-Mem keeps a Delta
  Memory). loci's rule is that derived things are recomputed; the bitemporal record already reproduces "what was
  believed when" and a better resolver upgrades past answers.
- **An LLM judge inside the core for identity** (LT-Mem). The agent is already the judge through `loci.same_as`, with
  trust.
- **Spark-DSG / Hydra / Khronos as dependencies.** C++ and ROS 2, built for Linux; nothing loci needs is in them that
  NumPy cannot do.
- **Free-space motion detection** (Dynablox cue in Khronos's active window). It needs dense depth at frame rate; loci's
  tracker already separates moving from moved.

---

## 6. Open questions and uncertainties

- **Occlusion without depth.** R1 can only treat other *sightings* as occluders; an unlabelled truck between the drone
  and the spot turns a miss into a false "vacated". Requiring `∏ p_miss ≤ 0.05` across looks at least 5 s apart helps;
  whether two misses are enough on the real detector is unmeasured. Looks from two different viewpoints would be
  stronger.
- **Where `p_miss` comes from.** The producer's statement, defaulted, then checked by the scorecard? It depends on range
  and box size; a single number per producer may be too crude. botyard's simulated detector has a known miss model to
  calibrate against.
- **p for "returned or replaced" with no appearance evidence.** R3 uses 0.5 (even odds, kept apart). A parked car in a
  private driveway returns far more often than one in a public car park; loci has no way to know which, which is why
  the answer must say "unknown" and name the fix rather than lean on a prior.
- **Cost.** Looks are thing × photo projections on every resolve (loci re-resolves per query, `queries.py:106`). An
  hour at 0.5 Hz (1,800 photos) × 100 things is ~180k projections: fine in NumPy, but should be measured.
- **Khronos details not verified in full.** The reconciler's merge code was read through summaries of the source (the
  fetch tool would not reproduce whole functions); `addPresenceDuration`'s exact behaviour and the per-merge gap
  handling ("This loses information about any gaps in between") are **partly unverified**. LT-Mem's thresholds and
  DAAAM's time units in tool output are **unverified**. Khronos's Table III numbers are internally inconsistent (§P6).
- **Unobserved gaps.** R3 keeps "same spot, nobody looked, 20 minutes later → same thing, p ≈ 1". That is Khronos's
  choice too, and honest only if the answer shows the unwatched gap; whether agents read that field is untested.

---

### Sources

Khronos: [paper](https://arxiv.org/abs/2402.13817) · [repo](https://github.com/MIT-SPARK/Khronos) ·
[change_state.h](https://github.com/MIT-SPARK/Khronos/blob/main/khronos/include/khronos/backend/change_state.h) ·
[ray_verificator.h](https://github.com/MIT-SPARK/Khronos/blob/main/khronos/include/khronos/backend/change_detection/ray_verificator.h) ·
[ray_change_detector.h](https://github.com/MIT-SPARK/Khronos/blob/main/khronos/include/khronos/backend/change_detection/ray_change_detector.h) ·
[ray_object_change_detector.h](https://github.com/MIT-SPARK/Khronos/blob/main/khronos/include/khronos/backend/change_detection/objects/ray_object_change_detector.h) ·
[reconciler.h](https://github.com/MIT-SPARK/Khronos/blob/main/khronos/include/khronos/backend/reconciliation/reconciler.h) ·
[reconciler.cpp](https://github.com/MIT-SPARK/Khronos/blob/main/khronos/src/backend/reconciliation/reconciler.cpp) ·
[khronos_attribute_utils.cpp](https://github.com/MIT-SPARK/Khronos/blob/main/khronos/src/utils/khronos_attribute_utils.cpp) ·
[max_iou_tracker.h](https://github.com/MIT-SPARK/Khronos/blob/main/khronos/include/khronos/active_window/tracking/max_iou_tracker.h) ·
[mesh_object_extractor.h](https://github.com/MIT-SPARK/Khronos/blob/main/khronos/include/khronos/active_window/object_extraction/mesh_object_extractor.h) ·
[uHumans2.yaml](https://github.com/MIT-SPARK/Khronos/blob/main/khronos_ros/config/mapper/uHumans2.yaml) ·
[object_evaluator.h](https://github.com/MIT-SPARK/Khronos/blob/main/khronos_eval/include/khronos_eval/object_evaluator.h) ·
[spatio_temporal_map.h](https://github.com/MIT-SPARK/Khronos/blob/main/khronos/include/khronos/spatio_temporal_map/spatio_temporal_map.h).
Spark-DSG: [node_attributes.h](https://github.com/MIT-SPARK/Spark-DSG/blob/main/include/spark_dsg/node_attributes.h).
Related: [Panoptic Multi-TSDFs](https://arxiv.org/abs/2109.10165) · [POCD](https://arxiv.org/abs/2205.01202) ·
[Persistence filter paper](https://research.google/pubs/pub43966/) and [code](https://github.com/david-m-rosen/Persistence-Filter) ·
[Perpetua](https://arxiv.org/abs/2507.18808) · [DAAAM](https://arxiv.org/abs/2512.00565) and [code](https://github.com/MIT-SPARK/DAAAM) ·
[UQ-DAAAM](https://arxiv.org/abs/2606.08277) · [LT-Mem](https://arxiv.org/abs/2608.19059) · [Hydra](https://github.com/MIT-SPARK/Hydra).
