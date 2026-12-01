# SECONDO and the moving-objects lineage: what loci should learn

Researcher report for loci (spatial memory for coding agents). Scope: SECONDO (FernUniversität Hagen) and the theory
behind it: abstract vs discrete model, sliced representation, temporal lifting, moving regions, spatio-temporal
predicates and developments, symbolic trajectories, uncertain trajectories and space-time prisms, network-constrained
movement, and the extensible algebra architecture. Written 2026-09-24. Everything about loci is checked against
`src/loci` (file:line), not only the docs.

Source key (every external claim below cites one of these; "read" means I read the primary text):

| Key | Source | Status |
| --- | --- | --- |
| FGNS00 | Forlizzi, Güting, Nardelli, Schneider, "A Data Model and Data Structures for Moving Objects Databases", SIGMOD 2000, [PDF](https://sigmodrecord.org/?smd_process_download=1&download_id=6650) | read in full |
| GBE+00 | Güting, Böhlen, Erwig, Jensen, Lorentzos, Schneider, Vazirgiannis, "A Foundation for Representing and Querying Moving Objects", TODS 25(1) 2000, [abstract page](http://dna.fernuni-hagen.de/gueting/abstracts/Foundation.html) | **not read directly** (server refused); its abstract model is taken from FGNS00 §2, which reviews it |
| DEMO | de Almeida, Güting, Behr, "Querying Moving Objects in SECONDO", [PDF](https://secondo-database.github.io/files/papers/DemoMovingObjects.pdf) | read |
| SEC04 | Güting et al., "SECONDO: An Extensible DBMS Architecture and Prototype", Informatik-Report 313, [PDF](https://www.fernuni-hagen.de/pi4pp/papers/Secondo04.pdf) | read (text) |
| REPO | [github.com/secondo-database/secondo](https://github.com/secondo-database/secondo) | read (README, algebra list) |
| TEX | SECONDO [`Algebras/Temporal/Temporal.examples`](https://github.com/secondo-database/secondo/blob/main/Algebras/Temporal/Temporal.examples) (operator signatures and examples, from source) | read |
| HGEO | SECONDO [`Algebras/HierarchicalGeo/HierarchicalGeo.examples`](https://github.com/secondo-database/secondo/blob/main/Algebras/HierarchicalGeo/HierarchicalGeo.examples) | read |
| STX | SECONDO [`SymbolicTrajectory.examples`](https://github.com/secondo-database/secondo/blob/main/Algebras/SymbolicTrajectory/SymbolicTrajectory.examples), [`SymbolicTrajectoryBasic.examples`](https://github.com/secondo-database/secondo/blob/main/Algebras/SymbolicTrajectoryBasic/SymbolicTrajectoryBasic.examples) | read |
| ES99 | Erwig & Schneider, "Developments in Spatio-Temporal Query Languages", 1999, [PDF](https://web.engr.oregonstate.edu/~erwig/papers/Developments_STDML99.pdf) | read |
| ES02 | Erwig & Schneider, "Spatio-Temporal Predicates", IEEE TKDE 14(4) 2002, [PDF](https://web.engr.oregonstate.edu/~erwig/papers/STPredicates_TKDE02.pdf) | **text layer unreadable**; definitions taken from ES99, which states the same framework |
| SG11 | Sakr & Güting, "Spatiotemporal Pattern Queries" (GeoInformatica 15, 2011), [PDF](https://secondo-database.github.io/files/papers/STPQ.pdf) | read |
| VG14 | Valdés & Güting, "Index-supported Pattern Matching on Symbolic Trajectories", SIGSPATIAL 2014, [PDF](https://ad-research.cs.uni-freiburg.de/proceedings/SIGSPATIAL%202014/paper_full_vald+%C2%ACs.pdf) | read (§1–3). The VLDB J. 2019 version and Güting/Valdés/Damiani TSAS 2015 **not read directly** |
| TWHC04 | Trajcevski, Wolfson, Hinrichs, Chamberlain, "Managing Uncertainty in Moving Objects Databases", TODS 29(3) 2004, [PDF](http://www.cs.uic.edu/~wolfson/mobile_ps/todsp11.pdf) | read |
| KGO11 | Kuijpers, Grimson, Othman, "An analytic solution to the alibi query in the space–time prisms model", IJGIS 25(2) 2011, [preprint](https://ri.conicet.gov.ar/bitstream/handle/11336/68097/CONICET_Digital_Nro.8c46b11a-1b46-43c2-beac-da6753264651_B.pdf?sequence=5&isAllowed=y) | read §1–3 |
| PJ99, HE02, M05 | Pfoser & Jensen 1999 (SSD); Hornsby & Egenhofer 2002; Miller 2005 | **not read directly**; cited through TWHC04 §3 and KGO11 §1–2 |
| GAD06 | Güting, de Almeida, Ding, "Modeling and Querying Moving Objects in Networks", VLDB J. 2006, [PDF](https://www.fernuni-hagen.de/pi4pp/papers/PaperMon.pdf) | read §1–3 |
| TG01, HG16 | Tøssebro & Güting SSTD 2001 [link](https://link.springer.com/chapter/10.1007/3-540-47724-1_17); Heinz & Güting GeoInformatica 2016 [link](https://link.springer.com/article/10.1007/s10707-015-0240-z) | **not read**; only abstracts/search summaries |

---

## 1. The system in brief

- SECONDO is an extensible DBMS research platform from Güting's group at FernUniversität Hagen: a C++ kernel filled with
  "algebra modules" (types + operators), a Prolog optimizer and a Java GUI (SEC04, DEMO §3). Around 190 algebras ship,
  including Temporal, TemporalLifted, MovingRegion, SymbolicTrajectory, STPattern, HierarchicalGeo (uncertain points),
  Network (REPO).
- It is the reference implementation of the moving-objects data model: moving point/region/real/bool as attribute
  types, a sliced (unit-based) representation and a large lifted operator set (GBE+00 via FGNS00; DEMO).
- Maturity: research prototype in continuous development since 1995 (SEC04 §1), about 21k commits, CI on Ubuntu and
  macOS (REPO). Windows support was claimed in 2004 (SEC04) but the current README lists only Ubuntu/macOS
  (**unverified** for Windows today).
- Licence: **GPL-2.0** (REPO). Users: FernUni teaching and research, moving-objects researchers (BerlinMOD benchmark
  data is used throughout, VG14 §1). Not a library one can embed from Python.
- Relevance to loci: not as a dependency (GPL, C++/Prolog, a server), but as the most complete *theory* of "values that
  change over time" and "questions about how things moved relative to each other". Its uncertainty work comes from the
  neighbouring lineage (Trajcevski/Wolfson; Pfoser/Jensen; space-time prisms), partly implemented in SECONDO's
  HierarchicalGeo algebra (HGEO).

## 2. Patterns and techniques

### P1. Abstract model first, discrete model second; partial functions and `deftime`

- **Mechanism.** The abstract model defines `moving(α)` as a *function* from time into α (point, region, real, bool…),
  which **may be partial** and must have finitely many continuous components; every base type's domain includes
  "undefined" (FGNS00 §2, Table 1). A discrete model then chooses finite representations that implement a *subset* of
  the abstract values (FGNS00 §1, §3.1). Authors argue both levels are needed and the abstract one must come first so
  operations are defined once, consistently, and closed (FGNS00 §1).
- **Edge cases.** Undefined periods are represented by the *absence* of units (a unit never holds an undefined
  value, FGNS00 §3.2.5). `deftime: moving(x) -> periods` gives where the function is defined; `present` tests an
  instant or periods; `atinstant` returns `iT` (instant, value) and is undefined outside `deftime` (TEX).
- **Why it matters for loci.** loci has three different, unstated answers to "where was thing X at time t" (see §3,
  gap G1): the latest sighting, the nearest pair of sightings, or a list. SECONDO's discipline is: state the function
  (including where it is undefined), then derive every query from it.

### P2. Sliced representation (units) with a *minimal* form

- **Mechanism.** A moving value is `mapping(unit)`: a set of units `(interval, simple function)`; intervals carry
  closed/open flags `(s, e, lc, rc)`; unit intervals are pairwise disjoint, and **two adjacent units must have
  different values** so the representation is unique and minimal (FGNS00 §3.2.3–3.2.4). Unit types: `const(α)` for
  values that change in steps (int, string, bool: "moving labels"), `upoint` = `(x0, x1, y0, y1)` moving linearly,
  `ureal` = `a·t² + b·t + c` or its square root (chosen so lifted `distance`, `size`, `perimeter` stay inside the
  representation; `derivative` does not), `uregion` = moving segments (FGNS00 §3.2.5–3.2.6).
- **Operators over units** (TEX): `units: mT -> stream(uT)`; `atperiods: (mT periods) -> mT`; `deftime`;
  `fillGaps: periods x duration -> periods` (closes gaps shorter than a duration); `samplempoint: mpoint x duration ->
  mpoint` and `gps: mpoint x duration -> stream(tuple(Time, Position))` (resample); `simplify: mpoint x real ->
  mpoint`; `removeNoise`. For symbolic values, `fillgaps` merges two equal labels across a short gap (STX: two
  `"at_home"` units 58 s apart become one).
- **Algorithms.** `atinstant` is a binary search over the ordered unit array, then evaluation of one unit
  (FGNS00 §5.1). Binary operations walk both unit lists in parallel over the **refinement partition** of the time axis
  (the union of both sets of breakpoints), apply a per-unit-pair algorithm, and `concat` the results, merging equal
  adjacent units (FGNS00 §5.2, Fig. 8).
- **Out-of-order data.** The mapping requires ordered, disjoint units; SECONDO builds values in time order
  (`approximate` over a stream of (instant, value) tuples, TEX). Late data means rebuilding the value. (loci does not
  have this problem: it re-derives beliefs from claims on every query.)

### P3. Temporal lifting

- **Mechanism.** Define operations on static types first (e.g. `inside: point × region -> bool`,
  `distance: point × point -> real`); then *every* such operation is also available when any argument is moving, and
  the result becomes moving (`inside: mpoint × region -> mbool`, `point × mregion -> mbool`,
  `mpoint × mregion -> mbool`; `distance: mpoint × mpoint -> mreal`) (FGNS00 §2; DEMO §2).
- Plus operations specific to moving values: projection to domain/range (`deftime`, `trajectory: mpoint -> line`,
  `inst`, `val`), restriction (`atinstant`, `atperiods`, `at: (mT T) -> mT`, `when: (mT mbool) -> mT`, `atmin`),
  existence (`passes: (mT T) -> bool`, `present`), `initial`/`final`, and rate of change (`speed`) (DEMO §2; TEX).
- **The canonical composed query** is "pairs of planes that came closer than 500 m":
  `val(initial(atmin(distance(p.flight, q.flight)))) < 0.5` (FGNS00 §2). One lifted `distance` produces a moving
  real; `atmin` + `initial` + `val` reduce it to the finished number.
- **Important caveat.** At the discrete level lifting is *not* automatic: FGNS00 §3.1 states that no discrete type
  constructor can turn types into temporal types mechanically; each lifted operator needs its own unit-pair algorithm
  inside the generic refinement-partition walk (FGNS00 §5.2). Lifting is a design rule, not free code.

### P4. Spatio-temporal predicates and developments (Erwig & Schneider)

- **Basic predicates** are spatial predicates aggregated over time, e.g. `Inside` holds if `inside` holds at every
  instant of the moving point's lifetime (ES99 §3.1, Def. 1). For a point and a region there are exactly three basic
  ones: `Disjoint`, `Meet`, `Inside` (ES99 §3.1).
- **Instant vs period predicates.** `equal, meet, covers, coveredBy` can hold at an instant; `disjoint, overlap,
  inside, contains` only over intervals; in satisfiable developments they alternate (you cannot go from `Inside`
  directly to `Disjoint`; you must pass `meet`) (ES99 §3.2).
- **Temporal composition** (`from`, `until`, `then`) and associativity give **developments** as sequences:
  `Enters := Disjoint ▷ meet ▷ Inside`, `Crosses := Disjoint ▷ meet ▷ Inside ▷ meet ▷ Disjoint` (ES99 §3.2, Def. 3).
  Also a temporal **alternative** (`Disjoint | Inside` for "leaves the border"), a wildcard `True`, and a reverse
  combinator (ES99 Defs. 4–5). There are 28 canonical point/region developments and 2198 region/region ones, which is
  why they propose composition rather than naming them all (ES99 §1.3).
- **Evaluation** is the part that matters for loci: compute the sequence of topological relationship intervals
  between the two objects (one interval per change), then match the development against that sequence, which "amounts
  to substring matching" (ES99 §5).
- Named developments used in the literature include enter, leave, cross, bypass/touch (ES02; **names beyond Enters and
  Crosses not verified in a readable primary text**).

### P5. Spatio-temporal pattern queries (SECONDO STPattern)

- **Mechanism.** Each lifted predicate yields an `mbool`; its *true periods* become the domain of a variable; binary
  temporal constraints between variables are sets of interval relations written as letter strings (`aabb` = a ends
  before b begins; `abab` = overlap; `.` = equality), 26 relations in all; the pattern is solved as a CSP whose domains
  are evaluated lazily (SG11 §4–6).
- **Example** (SG11 §3, bank robbers): `pattern([c.trip inside l.region as gas, distance(c.trip, bank) < 50.0 as bnk,
  speed(c.trip) > 80000 as leaving], [stconstraint(gas, bnk, vec(aabb)), stconstraint(bnk, leaving, vec(abab, aa.bb,
  aabb))])`.
- The lesson for loci is the *interface*, not the solver: a lifted predicate's natural answer is **a list of periods
  when it was true**, and "A then B" is then an interval comparison anyone (including an agent in Python) can do.

### P6. Symbolic trajectories (`mlabel`, `mlabels`, `mplace`, `mplaces`)

- **Data model.** A symbolic trajectory is a time-dependent symbolic value: a sequence of units `(interval, label)` or
  `(interval, set of labels)`; `place` = label + integer reference to a database object (VG14 §2.2). Examples: roads
  traversed, transport mode, behaviour, "at home range" vs "at feeding station". They are much shorter than the
  geometric trajectory (VG14 §1).
- **Operators** (STX): `atinstant: mlabel x instant -> ilabel`, `at: mlabel x label -> mlabel`, `passes: mlabel x label
  -> bool`, `deftime`, `units`, `fillgaps`, `matches: mlabel x text -> bool`, `rewrite: mlabel x text -> stream(mlabel)`,
  `filtermatches`, `classify`.
- **Pattern language.** A pattern is a regular expression over atoms `(T L)` (time spec, label set; `_` = any),
  wildcards `*` `+`, alternatives `|`, groups `[…]+`, variables bound to unit sequences, and conditions after `//`;
  set relations `disjoint | superset | equal | intersect` on label sets (VG14 §2.3–2.4). Example (STX):
  `mlabel1 matches '(_ "Eving") * (_ "Innenstadt-Ost") +'`; rewriting: `'X * Y [(_ "Scharnhorst") | (_ "Brackel")]+
  Z * => Y'`. Matching compiles the pattern to an NFA over units; the index is a trie over labels plus a 1-D R-tree
  over unit intervals (VG14 §2.5, §3).

### P7. Moving regions and changing shapes

- `uregion` = a set of moving segments (trapezia in 3D) forming moving cycles/faces; segments may translate but not
  rotate within a unit; degeneracies are allowed at unit end points and "cleaned" there (FGNS00 §3.2.6).
- `inside(mpoint, mregion) -> mbool`: over the refinement partition, intersect the 3D segment of the point unit with
  the region unit's trapezia; intersections alternate enter/leave; zero intersections → one plumb-line test
  (FGNS00 §5.2). Cost O(n + m + S) in practice.
- Creating an `mregion` from observed snapshots is a separate research problem (region interpolation: TG01's
  rotating-plane algorithm; HG16's robust interpolation), implemented in SECONDO's RegionInterpolation algebras (REPO;
  details **not verified**).

### P8. Uncertain trajectories with modal predicates (Trajcevski et al.; SECONDO `cupoint`)

- **Model.** An uncertain trajectory is `(T, r)`: a polyline in (x, y, t) plus a radius; at each t the object is in a
  disk of radius r around the expected position; a *possible motion curve* is any continuous function staying in those
  disks; the *trajectory volume* is the union of sheared cylinders (TWHC04 Defs. 3.1–3.3). (PJ99, a finer model:
  between two samples the position lies in an ellipse with foci at the samples, TWHC04 §3.)
- **Point queries**: `Where_At(T, t)` (expected location, binary search) and `When_At(T, l)` (times at location l, or
  at the closest route points when l is off-route) (TWHC04 §4.1).
- **Range predicates**: two quantifier domains (possibly/definitely over motion curves, sometime/always over the query
  interval) give 8 operators, 6 distinct: `Possibly_Sometime_Inside`, `Possibly_Always_Inside`,
  `Always_Possibly_Inside`, `Definitely_Always_Inside`, `Definitely_Sometime_Inside`, `Sometime_Definitely_Inside`
  (TWHC04 §4.2), with an implication lattice (Fig. 8); for convex regions `Possibly_Always ⇔ Always_Possibly`
  (Thm 4.1). Algorithms reduce to geometry: `Possibly_Sometime_Inside` iff the route meets `R ⊕ disk(r)` (Minkowski
  sum); `Definitely_Always_Inside` iff every route segment lies in `R ⊖ disk(r)` (TWHC04 §5). **Within_Distance**
  variants (region = disk of radius r_d around O) only change the radius to `r_d ± r` (TWHC04 §5.3).
- **In SECONDO** (HGEO): `touncertain: (mpoint real) -> cmpoint`, `cupoint` with `epsilon`, `trajectory: cupoint ->
  region`, `atinstant: cmpoint -> intimeregion`, `d_passes`/`p_passes: (cupoint point) -> bool` (definitely/possibly
  passes), `d_at`/`p_at` (definitely/possibly at a point or region).

### P9. Space-time prisms (beads) and the alibi query

- **Definition** (KGO11 Def. 2.3): for anchor points p = (t_p, x_p, y_p), q = (t_q, x_q, y_q) and a maximal speed
  v_max, the prism is every (t, x, y) with `|x − x_p| ≤ v_max·(t − t_p)`, `|x − x_q| ≤ v_max·(t_q − t)` and
  `t_p ≤ t ≤ t_q`. It is empty exactly when `|q − p| > v_max·(t_q − t_p)`: *the object could not have made that trip*.
  Its cross-section at time t is the lens where two disks overlap; a chain of prisms is a "lifeline necklace"
  (KGO11 §1–2, after HE02; M05).
- **Alibi query**: could two objects have met? = do their necklaces intersect; KGO11 gives a closed-form constant-time
  test per prism pair. Prisms occupy about one third of the cylinder model's volume, so they are tighter than
  Trajcevski-style cylinders (KGO11 §1).
- **Use for identity** ("could the car at A at 10:02 be the car at B at 10:12?") is the degenerate case: is B's
  (t, x) inside the cone from A's (t, x)? That is `|B − A| ≤ v_max·Δt`, with measurement error widening both anchors
  (PJ99 via KGO11). A road network makes the cone smaller (network distance ≥ straight line), so the Euclidean test
  never wrongly rules out a true match.

### P10. Network-constrained moving objects

- A network is routes (paths, not edges) plus junctions with connectivity codes; a `gpoint` is (network, route id,
  distance along route, side ∈ {up, down, none}); a `gline` is a set of route intervals; `moving(gpoint)` and
  `moving(gline)` are lifted like everything else (GAD06 §2–3). Positions relative to routes make movements compact
  (the description changes only when the vehicle changes road) and make "is it on road R" an identifier check rather
  than geometry (GAD06 §1–2).

### P11. The extensible algebra architecture

- **Second-order signature**: kinds (DATA, SPATIAL, TEMPORAL, UNIT, MAPPING…) are the sorts of a first signature
  whose operations are type constructors; the available types are exactly its terms (e.g. `moving(point)`); a second
  signature defines operators over those types (SEC04 §2; FGNS00 Tables 1–2).
- An **algebra module** registers type constructors (with In/Out to nested lists, kind checking, persistence) and
  operators (type-mapping function that checks argument types and computes the result type, value-mapping functions,
  a selection function for overloading, a syntax spec) (SEC04 §2). The kernel never changes when an algebra is added;
  the optimizer estimates selectivity by sampling, so new types need no hand-written statistics (DEMO §3.2).

---

## 3. Gap analysis against loci

Legend: **has** / **partly** / **no**. "Docs say" marks places where STORE.md or RESEARCH.md claim more than the code does.

| # | Pattern | loci today | Evidence |
| --- | --- | --- | --- |
| G1 | P1: one stated function "position of X at t", undefined outside its evidence | **no**. Three inconsistent answers: `at` has no time argument and `locate` returns the *latest sighting* for anything that moved; `velocity(at=)` silently takes the *nearest* pair when `at` lies outside the sightings; `trajectory` lists raw sightings with no interpolation or gaps. **Docs say** trajectories "record how to fill between samples (step, linear or a motion model) and allow gaps": not implemented. | `things.py:374-377`, `queries.py:176-178`, `measure.py:413-430`, `entities.py:80-90`, `entities.py:147-166`; STORE.md:217-218 |
| G2 | P2: units with minimal representation; explicit gaps | **no**. `trajectory` returns every sighting and every leg (hundreds of entries for a car seen at 1 Hz); `camera_path` returns every photo (bounded only by `last_s`). No merge of still stretches, no "unobserved" periods. | `entities.py:148-165`, `path.py:33-50` |
| G3 | P3: lifted `distance` (mpoint × mpoint → mreal), `atmin`, "first time within X" | **no**. `measure(a, b)` has no time argument; for moving things it measures latest-to-latest. "Distance between objects over time" requires the agent to do arithmetic over `trajectory` output, which FINDINGS.md says agents get wrong. | `queries.py:161-169`, `measure.py:326-348`, `things.py:374-377`; FINDINGS.md "Answers that already hold the number" |
| G4 | P2/P3 for attributes: `const` units for step-changing values (door open/closed, a pile's state) | **no**. Claims carry `valid_from`/`valid_to` but **no resolver reads them**: world time comes only from `loci.clock` on photos. A thing's label is a single majority vote; per-sighting labels are dropped from answers; worse, sightings of one door labelled `door-open` and `door-closed` are refused as the same track (label mismatch → likelihood 0). Extension attributes on sightings are stored but never surfaced by time. | `beliefs.py:24-25`, `place.py:262-265`, `frames.py:110-123`, `things.py:314-318`, `things.py:221-223` |
| G5 | P4/P5: enter/leave/cross developments; periods when a predicate held | **no**. There is no area/region subject and no `inside` query. `changes` reports appeared/moved/missing only. Rooms exist but are derived indoors from depth, named by area rank (`room-1`…, unstable across resolves) and skip moving things. `loci.member_of` is **named in STORE.md §3 but absent from the vocabulary**. | `entities.py:200-240`, `layout.py:167`, `layout.py:173`, `vocabulary.py:210-286`; STORE.md:66 |
| G6 | P6: symbolic trajectory (state/area/room per period) | **no** (follows from G2/G4/G5). | as above |
| G7 | P7 (field of view as a moving region): "when was X in view" | **partly**. `_seen_absent` already projects a point into one photo's camera and classifies absent/hidden/no depth/present; it is only used inside `changes`. It returns `None` both when the point is out of frame and when the photo has no pose in that island or no intrinsics, so "not in view" and "cannot tell" are conflated. `near` is camera-distance-based, not view-based. | `entities.py:169-197` (esp. 175-176, 180-181), `path.py:68-97` |
| G8 | P7 changing shape of a thing | **no**. `surface` merges depth points from *all* sightings regardless of time, so a pile that grew reports the union. | `shapes.py:133-182`, `shapes.py:191-208` |
| G9 | P8: possibly/definitely × sometime/always | **partly**. loci carries p and 95% intervals everywhere (a strength SECONDO mostly lacks) but has no window predicates to apply them to. | `measure.py:326-348`, `entities.py:101-144` |
| G10 | P9: space-time prism gate for re-identification | **no**. **Docs say** a motion gate by class maximum speed × Δt (RESEARCH.md:252-253) and "could it have got there in that time" (STORE.md:240); the code uses a Gaussian with the *typical* speed, a 3-D isotropic density against a per-m³ new-thing density, and for gaps over 600 s assumes things were moved about 5 m. There is no query that answers "could these be the same". An agent's `loci.same_as` is accepted even if it implies an impossible speed; **docs say** writes get "a plausibility check against current beliefs" (STORE.md:86-87) but `_row` checks only schema/subject/value/time/evidence. | `things.py:28-40`, `things.py:88-91`, `things.py:239-247`, `things.py:299-306`, `place.py:249-277` |
| G11 | P10 network positions | **no** (and no road data in loci). | – |
| G12 | P11 extensible algebra | **partly, in loci's own terms**: extension attributes are stored and queryable before loci understands them; all queries are owned in one `CATALOGUE`. | `vocabulary.py:289-307`, `queries.py:21-57` |

**G10 measured.** I reproduced the tracker's join odds with loci's own functions and constants (`things._density`,
`TYPICAL_SPEED_MPS['car']=12`, `ON_THE_MOVE_P`, `MANOEUVRE_MPS`, `NEW_THING_DENSITY`, `RELOCATED_M`), one track, no
competing tracks, 0.5 m position spread, following `things.py:239-247` (run with the repo's `.venv` Python, `-B`, no
writes):

| Car at 12 m/s, seen again after | p(join), 2nd sighting (no velocity yet) | p(join), on constant velocity |
| --- | --- | --- |
| 0.5 s (6 m) | 0.95 | 1.00 |
| 1 s (12 m) | 0.69 | 1.00 |
| 2 s (24 m) | **0.22** | 0.97 |
| 5 s (60 m) | 0.02 | 0.65 |
| 10 s (120 m) | 0.002 | **0.19** |
| 60 s or more | 0.000 | 0.001 |

After more than 600 s: joined only if within about 5 m of where it was (p 0.97 at 5 m, 0.018 at 20 m, 0 at 50 m).
Joining needs p ≥ 0.5 (`things.py:40`), and a pair is listed as an open identity question only if 0.2 ≤ p < 0.8
(`entities.py:60`). So for a robot taking frames seconds apart, a passing car can split into several entities, and a
car seen again 10 minutes later somewhere else is a new entity with **no hypothesis the agent can see**. That is the
tracker's business (other reports may address the motion model); the SECONDO lineage contributes the missing
*physical feasibility test* and the vocabulary for answering it (R1).

What loci already does better than SECONDO (keep): bitemporal record with `as_known_at` (SECONDO has valid time only);
provenance, trust and retraction; honest intervals on every number (SECONDO's uncertainty is an add-on algebra with a
fixed epsilon); re-deriving beliefs on each query, so late or out-of-order data and re-fitted paths just work.

---

## 4. Recommendations (ranked)

The single idea behind R1–R5: **define once, in code, what a thing's position and state are as a function of time
(including where they are unknown), then answer every time question by evaluating ordinary queries on that function
and returning periods and finished numbers.** No new layer, no stored units, no query language.

### R1 (high, small–medium). `could_be_same`: a space-time prism gate for re-identification

- **What.** A new query in the things layer (a ~150-line module plus tests), no new claim attribute:
  `could_be_same(thing, other=None, max_speed_mps=None)`.
  - For a pair: merge both things' placed, timed sightings in time order; for each consecutive pair that crosses from
    one thing to the other, sample the straight-line (top-down for ground kinds, 3-D for drones/birds) distance with
    `measure.sample_points` (which already carries position covariances, island scale and inter-island links) and
    divide by Δt drawn with both clock sigmas; the required speed's samples give `p_possible = P(required ≤ v_max)`.
    Two sightings in the same photo that the tracker kept apart, or simultaneous sightings far apart, make it
    impossible.
  - `v_max` from a small per-label table of *maximum* speeds (distinct from `TYPICAL_SPEED_MPS`), overridable per
    query; unknown label and no override → `unknown` with the fix.
  - Different, unlinked islands → `unknown` with `FIX_LINK`, as `measure` does.
  - With `other` omitted: list earlier things of the same label as candidates, split into possible / impossible, with
    appearance cosine when both have embeddings and the tracker's own p.
  - Also use the same test to flag, in `agenda` and `entities`, any `loci.same_as` whose join is physically impossible
    (G10, STORE §3's promised plausibility check), rather than letting it silently force a join (`things.py:301-305`).
- **Improves.** "Is the car we saw 10 minutes ago the same car we saw just now?"; "which earlier car could this be?";
  guards agent-written `same_as`.
- **Rules.** Future-proof: physics plus stored positions; any future re-ID model's embeddings slot into the
  `appearance` field. Simple: one query, no stored state, reuses the Monte Carlo in `measure.py`. Elegant: the answer
  states the exact number an agent would otherwise compute badly (required average speed). Straight line
  under-estimates road distance, so "possible" is optimistic and "impossible" is safe; the answer says so. A road
  network could later tighten it (P10).
- **Example.**
  ```
  query("could_be_same", "car-1a2b", "car-7f3e")
  {"a": "car-1a2b", "b": "car-7f3e", "verdict": "possible", "p_possible": 1.0,
   "gap_s": 612.4, "straight_line_m": 840.2, "interval_m": [812.0, 869.5],
   "needs_mps": 1.37, "needs_interval_mps": [1.32, 1.42], "limit_mps": 50, "limit_from": "label car (max_speed_mps overrides)",
   "appearance": {"cosine": 0.91, "sightings": [3, 2]}, "tracker_p": 0.0,
   "note": "possible is not the same: location allows it; identity rests on appearance",
   "caveat": "straight line; a road route is longer", "between": ["e-…#box=…", "e-…#box=…"]}

  query("could_be_same", "car-7f3e")
  {"candidates": [{"thing": "car-1a2b", "verdict": "possible", "needs_mps": 1.37, "cosine": 0.91},
                  {"thing": "car-90cd", "verdict": "impossible", "needs_mps": 96.0, "needs_interval_mps": [88.1, 103.0]}],
   "limit_mps": 50}
  ```

### R2 (high, medium–large). Time-lifted positions: one `where_at` semantics and `at=` / `since=` / `until=` on existing queries

- **What.** One internal function in the things resolver, `where_at(subject, t) -> Location | unknown(reason)`,
  written first as a stated semantics (P1), then used by every query:
  - `static`: the combined location, for all t (labelled "assumed still").
  - `moved` (relocated between visits): **step**: the cluster before the move until its last sighting, the cluster
    after from its first sighting; in between `unknown: "moved between 10:05 and 14:00"`. (Today `locate` answers
    the post-move place even for times before the move, `things.py:374-377`.)
  - `moving`: **linear** between consecutive sightings no more than a gap threshold apart (defaulting to the
    tracker's window), with the uncertainty widened to the prism cross-section of R1's `v_max` ("anywhere in this
    lens" as the honest bound); `unknown: "unobserved"` across longer gaps and outside first/last sighting.
  - photos and devices: the camera pose at that photo / the device's nearest photo within the gap threshold.
  - Then add `at=` to `at` and `measure`, and `since=`/`until=` to `measure`, evaluated over the **refinement
    partition** of both subjects' sighting/photo times (P2/P3). A lifted `measure` returns a compact summary: closest
    distance with interval and when, first/last distance, periods within an optional `within_m`, and unobserved
    periods, rather than every sample. `velocity(at=)` must say `unknown` outside the observed interval instead of
    silently using the nearest pair (`entities.py:84-89`).
  - Evaluate "possibly/definitely" (P8) from the same Monte Carlo draws: for `within_m`, report per period whether the
    samples say within in ≥ 97.5% (definitely), ≤ 2.5% (no) or between (possibly).
- **Improves.** "Distance between objects over time", "how close did the car come to the robot and when", "where was
  the car at 10:02", "where was the bench before it was moved"; makes STORE.md:217-218 true.
- **Rules.** Future-proof: semantics independent of producers; better motion models only change `where_at`.
  Simple: no new query names, just time arguments on existing ones. Elegant: one function behind every time answer,
  exactly SECONDO's lifting rule. Nothing is stored (units are recomputed, so re-fitted paths stay consistent).
- **Example.**
  ```
  query("measure", "robot", "car-7f3e", since="2026-09-24T10:00:00Z", until="2026-09-24T10:10:00Z", within_m=5)
  {"a": "robot", "b": "car-7f3e", "closest_m": 3.2, "closest_interval_m": [2.4, 4.1], "closest_at": "10:03:12Z",
   "photo": "e-…", "first_m": 41.0, "last_m": 12.5,
   "within_5m": [{"from": "10:03:05Z", "to": "10:03:20Z", "verdict": "definitely"}],
   "unobserved": [["10:05:40Z", "10:09:10Z"]],
   "how": "car linear between sightings ≤ 10 s apart; robot at each photo"}
  ```

### R3 (high, medium). Answers as units: sliced `trajectory` and `camera_path`, and state over time from valid times

- **What.** Change the answer shape, not the data: `trajectory(thing)` returns **units**: runs of `still` (one entry,
  combined position, count of sightings), `moving` (from/to position, mean speed with interval), and explicit
  `unobserved` periods, merging adjacent equal units (FGNS00's minimal representation; `fillgaps` for short gaps).
  Raw points only with a `detail` flag. The same for `camera_path(units=True)`: hover/straight/turn legs.
  - **State as `const` units**: for each attribute seen on a thing's sightings (per-sighting `loci.label`, any
    extension like `acme.door_state`), and for claims about the entity itself that carry `valid_from`/`valid_to`,
    return `[{from, to, value, sightings}]` runs, i.e. a symbolic trajectory (P6). This is the first use of the
    world-time fields that loci stores but no resolver reads (G4). Separately, a state label (`door-open`) should not
    break identity: the tracker's label-mismatch veto (`things.py:221-223`) needs a rule for states, or states belong
    in an extension attribute; this is an **open question**.
- **Improves.** "How have objects moved and changed over time", "where has the robot been over time", "was the door
  open when we passed", and token cost (a car tracked for 10 minutes at 1 Hz becomes a handful of units instead of
  600 points).
- **Rules.** Future-proof: any new attribute from any producer becomes a timeline for free. Simple: no new concepts;
  the valid-time fields already exist. Elegant: one merge rule for positions and for states.
- **Example.**
  ```
  query("trajectory", "car-7f3e")
  {"entity": "car-7f3e", "motion": "moving",
   "units": [{"from": "10:00:01Z", "to": "10:02:10Z", "state": "still", "at_m": [12.1, -3.0, 0.0], "within_m": 0.4, "sightings": 22},
             {"from": "10:02:10Z", "to": "10:02:31Z", "state": "moving", "mps": 7.9, "mps_interval": [7.1, 8.8], "sightings": 18},
             {"from": "10:02:31Z", "to": "10:14:02Z", "state": "unobserved"},
             {"from": "10:14:02Z", "to": "10:15:00Z", "state": "still", "at_m": [140.2, 22.7, 0.0], "within_m": 0.6, "sightings": 9}],
   "acme.door_state": [{"from": "10:00:01Z", "to": "10:05:00Z", "value": "closed"}, {"from": "10:07:12Z", "to": "10:20:40Z", "value": "open"}]}
  ```

### R4 (medium, small). `in_view`: the camera's field of view as a moving region

- **What.** `in_view(subject, since=, until=, device=)`: for each photo in the window, project the subject's
  location (sampled over its covariance) into that photo's camera (reusing `_seen_absent`), then merge consecutive
  photos into periods (P2): `in view` with counts of `seen` (a sighting of it in that photo), `hidden`, `no depth`,
  `absent` (looked past it); `not in view`; and `cannot tell` (no intrinsics or pose), which must be separated from
  "out of frame" (fix G7's conflation). Per period, p(in frame) from the samples, so a point on the frame edge reads
  "possibly in view".
- **Improves.** "When was the robot's field of view covering the gate?", "when did I last look at where the car was
  parked?", and it gives the absence evidence a lost-target search needs.
- **Rules.** Future-proof: pure geometry of stored poses and intrinsics. Simple: a query over an existing helper.
  Elegant: SECONDO's lifted `inside(point, mregion)` with the frustum as the region, without building any moving
  polyhedron.
- **Example.**
  ```
  query("in_view", "gate", since="2026-09-24T10:00:00Z")
  {"subject": "gate", "periods": [{"from": "10:01:10Z", "to": "10:01:52Z", "photos": 38, "seen": 35, "hidden": 2, "no_depth": 1},
                                  {"from": "10:09:05Z", "to": "10:09:20Z", "photos": 12, "seen": 0, "absent": 4, "verdict": "possibly in view"}],
   "last_in_view": "10:09:20Z", "cannot_tell": {"photos": 4, "why": "no loci.camera", "fix": ["loci.camera on those photos"]}}
  ```

### R5 (medium, medium–large). Areas and `inside` developments (enter / leave / cross)

- **What.**
  - Areas: implement `loci.member_of` (a declaration already listed in STORE.md §3, G5): points, named pixels, photos
    or things declared members of `entity:<area>`. An area's footprint is the top-down convex hull of its members'
    located positions (sampled with their uncertainty), or the union of member things' surfaces; `valid_from`/
    `valid_to` on membership gives an area that changes in steps (`mapping(const(region))`, no interpolation). Named
    rooms could be accepted as areas too once their handles are stable.
  - `inside(subject, area, since=, until=)` for a thing, a named point or the robot (device/photos): per sighting,
    p(inside) from Monte Carlo over position and island scale → `outside` / `border (possibly)` / `inside`; merged
    into units with `unobserved` gaps; the transitions become events with honest brackets ("entered between the last
    sighting outside and the first inside"). Return the development string and the periods (P4, P5); let the agent
    match "outside > inside > outside" in Python (ES99 §5: it is substring matching).
  - With R1's `v_max`, `could_have_entered(thing, area, since, until)` is possible later: does the prism between two
    sightings touch the area (`Possibly_Sometime_Inside` against a necklace, P8/P9). Listed as an extension, not part
    of R5.
- **Improves.** "Did the car enter the car park and leave again?", "when was the robot in the yard?", "which rooms did
  the robot pass through" (a symbolic trajectory of places, P6).
- **Rules.** Future-proof: a segmentation add-on can later write the members (or an area thing) with no change to the
  query. Simple: one attribute that STORE.md already names, one query. Elegant: the same units/periods answer shape
  as R2–R4; distances stay queries. Risk: the agent must declare areas (FINDINGS: agents do not log), but declaring a
  place is a one-off action on request, unlike per-step logging.
- **Example.**
  ```
  query("inside", "car-7f3e", "car-park", since="2026-09-24T10:00:00Z")
  {"thing": "car-7f3e", "area": "car-park", "development": "outside > inside > outside",
   "entered": {"between": ["10:03:02Z", "10:03:09Z"], "verdict": "definitely", "photos": ["e-…", "e-…"]},
   "left": {"between": ["10:09:40Z", "10:12:05Z"], "verdict": "definitely"},
   "units": [{"from": "10:00:01Z", "to": "10:03:02Z", "state": "outside"}, {"from": "10:03:09Z", "to": "10:09:40Z", "state": "inside"},
             {"from": "10:12:05Z", "to": "10:15:00Z", "state": "outside"}],
   "area_from": "top-down hull of 4 members (corner-1…corner-4), ±0.6 m"}
  ```

### R6 (low–medium, medium). Shape per visit instead of one merged shape

- **What.** `size(thing, since=, until=)`, and by default report per-visit extents when a thing's surface differs
  between visits (visits = its sightings grouped by the tracker's time window): length/width/height and footprint
  area per visit with the change and its interval. Restrict `shapes.surface` to the window's sightings (G8). No
  moving-segment interpolation (P7).
- **Improves.** "How did the pile/door/region change shape?"
- **Rules.** Future-proof and simple (a time argument, reuses surface code); elegant (same `since`/`until` as R2).
- **Example.** `{"thing": "pile", "visits": [{"at": "09:10Z", "length_m": 2.1, "height_m": 0.9, "photos": 4}, {"at": "14:05Z",
  "length_m": 2.9, "height_m": 1.2, "photos": 3}], "change": {"length_m": 0.8, "interval_m": [0.5, 1.1]}, "note": "sides no
  photo saw are not counted"}`

**Order of work.** R1 first (independent, answers a named question, exposes the tracker's blind spot); then R2's
`where_at` (the foundation), with R3 and R4 riding on it; R5 once `where_at` exists; R6 opportunistically. Each should
get an e2e scenario with MuJoCo truth (a car leaving and re-entering view after minutes; a car entering and leaving a
marked car park; a gate passing in and out of view).

---

## 5. What not to adopt, and why

- **SECONDO itself** as a store or dependency: GPL-2.0, a C++/Prolog/Java server with its own storage manager, current
  CI Linux/macOS only, no record time, no provenance or retraction (REPO, SEC04). Violates loci's core rules (standard
  library record, Windows, no GPL).
- **Stored sliced units** (`mapping` values written to the record): loci's frames resolver re-fits past positions when
  moves, links or loop closures arrive, so units must be recomputed; storing them breaks "nothing derived is written".
- **The symbolic-trajectory pattern language, `rewrite`, NFA matching and its trie/R-tree index** (P6), **STPattern's
  26-relation `vec()` language and CSP solver** (P5), and **STQL/SQL extensions** (ES99 §4): agents write Python; loci
  deliberately executes no agent text as a query language (STORE.md §10). Return the periods and let the agent compare
  intervals. Indexes are unnecessary at one store per robot.
- **Named catalogues of developments** (28 point/region, 2198 region/region, ES99 §1.3): return the state sequence; do
  not add a predicate per name.
- **`uregion` moving segments and region interpolation from snapshots** (P7; TG01, HG16): heavy computational
  geometry, rotations forbidden within a unit, degeneracy clean-up; no agent question here needs a shape *between*
  observations. Per-visit snapshots (R6) and step areas (R5) answer "how did it change".
- **`ureal` quadratic/square-root closure and exact 3-D intersection algorithms** (FGNS00 §3.2.5, §5.2): loci's Monte
  Carlo over uncertain positions already gives intervals; exact geometry on uncertain inputs adds precision loci does
  not have.
- **Trajcevski's fixed-radius cylinder and the six Minkowski-sum algorithms** (TWHC04 §5): loci has per-sighting
  covariances and sampling; keep only the *vocabulary* (possibly/definitely, sometime/always) for window answers.
  Prisms are tighter than cylinders anyway (KGO11 §1).
- **Network-constrained types** (`gpoint`, `gline`, connectivity codes; GAD06): loci has no road graph, and the
  Euclidean prism is a safe upper bound. Revisit only if a road-network producer (map add-on) appears; it would tighten
  R1's "possible" and give "on which road" answers.
- **Second-order signature, kinds, algebra modules, nested-list IO, sampling-based optimizer** (P11): loci's
  vocabulary registry and single `CATALOGUE` already provide extension without core changes; kinds and type
  constructors would add concepts without helping an agent answer anything. Keep only the lesson that lifting is a
  per-operator algorithm over a shared refinement walk (FGNS00 §3.1, §5.2), which R2 adopts.

## 6. Open questions and uncertainties

1. **Maximum speeds.** Who sets the per-label `v_max` table, and how to treat detector label confusion (car vs truck
   vs van)? Taking the maximum over plausible labels is safe but loosens the gate.
2. **Gap threshold for interpolation** (R2). SECONDO leaves it to the caller (`fillGaps`, `samplempoint` take a
   duration, TEX); loci needs a default per kind or derived from the robot's frame rate. Too long invents motion; too
   short hides it.
3. **2-D vs 3-D.** Top-down predicates need `island.up` (as `between` does, `entities.py:273-275`); without it,
   answer unknown or fall back to 3-D? Drones need 3-D prisms.
4. **State labels and identity** (R3). Should `loci.label` carry states (`door-open`), or should states always be
   extension attributes so the tracker's label veto (`things.py:221-223`) keeps working?
5. **Concave areas** (R5). A convex hull of members overstates an L-shaped car park; ordered members (a polygon) or
   member things' surfaces are the alternatives. Test on a real scene first.
6. **Joint probabilities over time** (R2/R5 "definitely/possibly"): positions of different sightings are drawn
   independently apart from shared scale/links; "sometime" and "always" probabilities from per-time draws are
   approximate. Measure coverage against MuJoCo truth before trusting the wording.
7. **Does the vocabulary help Claude?** Whether "possibly / definitely" beats a bare p for agents is unmeasured;
   loci's own rule is to add helper wording only where it measurably helps.
8. **The tracker's short-gap behaviour** (G10 table). A car at typical speed is linked only across gaps of about 1.5 s
   (second sighting) or 6 s (on constant velocity). This is outside SECONDO's scope but directly affects "is it the
   same car"; a prism-bounded, 2-D reachable-area likelihood compared against a per-m² new-thing density is one
   option, to be tested in e2e rather than decided here.
9. **Unverified items**: GBE+00's full operator list (read only through FGNS00/DEMO); ES02's named developments beyond
   Enters/Crosses; details of SECONDO's region-interpolation algebras; current Windows support.
