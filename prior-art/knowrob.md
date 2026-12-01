# KnowRob, NEEMs and openEASE: what loci should learn

Researcher: KnowRob track. Date: 2026-09-24. Everything about KnowRob below was read online from primary sources (papers,
the NEEM Handbook, and source files fetched raw from GitHub on the `dev`, `master` and `kinetic` branches). Every claim
about loci was checked in `src/loci` and is cited as `file.py:line`.

Short version: KnowRob's lasting idea for loci is not its machinery (Prolog, OWL, MongoDB) but its **time model for
questions**: every statement and every answer has a time scope; a question can be asked "at t", "during [t1, t2]",
"sometime in" (P) or "always in" (H); and relations computed on demand ("computables") take that time as an argument.
loci computes relations on demand already and does it better (95% intervals), but **none of its spatial queries take a
world time**: `at`, `measure` and `between` answer only "now" (latest sighting) or "as known at" a record time. That is
the gap that blocks Dan's "distance between objects over time", "was the car ever between the tree and the gate, and
when?" and "when did we lose sight of the car?".

---

## 1. The system in brief

- **What it is.** KnowRob is a knowledge base for robots from IAI Bremen (Beetz, Tenorth, Beßler et al.). v1 (2013) was
  Prolog + OWL over ROS; "KnowRob 2.0" (ICRA 2018) added narrative-enabled episodic memories (NEEMs), an "inner world"
  game-engine model and a MongoDB-backed "virtual knowledge base"
  ([Beetz et al. 2018](https://ai.uni-bremen.de/papers/beetz18knowrob.pdf)). The current `dev` line is a C++ rewrite
  with Python bindings, a small query language with modal operators, pluggable reasoners (Prolog, OWL, SWRL, Python) and
  pluggable triple stores (MongoDB, Redland, Prolog `rdf_db`) ([README](https://github.com/knowrob/knowrob)).
- **Maturity.** Release `v2.0.0` on 2024-09-20; last push to `dev` 2025-06-04; 161 stars (GitHub API, read 2026-09-24).
  Research software: the `dev` query engine has TODO/FIXME notes throughout, and the NEEM Handbook still has
  placeholder (lorem ipsum) text in §4.1.2 and §4.2.1
  ([NEEM Handbook](https://ease-crc.github.io/soma/owl/1.1.0/NEEM-Handbook.pdf)).
- **Licence.** KnowRob BSD-3-Clause. The SOMA ontology it ships is **LGPL-3.0**
  ([ease-crc/soma](https://github.com/ease-crc/soma), release 2.1.0, 2023-11-08).
- **Dependencies.** SWI-Prolog ≥ 8.2.4, a MongoDB server ≥ 4.4, Redland/Raptor2, Boost.Python, Eigen, spdlog; pre-built
  packages are Debian only ([README](https://github.com/knowrob/knowrob)). None of this fits loci's core rules.
- **Who uses it.** The EASE collaborative research centre (CRC 1320) and CRAM robot plans record NEEMs through it;
  [openEASE](https://www.open-ease.org/) (site up, HTTP 200 on 2026-09-24; repo
  [ease-crc/openease](https://github.com/ease-crc/openease) last pushed 2023-08) serves NEEMs for browsing and querying.

---

## 2. Patterns and techniques

Ordered by relevance to loci's goal. Each gives the exact mechanism and a source.

### 2.1 Every statement has a time scope; queries are scoped; conjunctions intersect scopes

- **Statements.** In the KnowRob 2.0 Prolog line, every stored fact carries a *fact scope* `dict{time: dict{since:,
  until:}}` ([scope.pl](https://github.com/knowrob/knowrob/blob/master/src/lang/scope.pl) L26-44). `universal_scope` is
  `[0, +inf]`; `current_scope` is `since ≤ now ≤ until`.
- **Scoping operators** ([temporal.pl](https://github.com/knowrob/knowrob/blob/master/src/lang/terms/temporal.pl)):
  - `Statement during [Since, Until]` (L40-68). Asked with both bounds ground: true iff the statement holds during the
    *whole* interval (fact.since ≤ Since and fact.until ≥ Until). Asked with both bounds unbound: returns the interval
    the fact holds (L46-64). Mixing one ground bound and one unbound is refused.
  - `Statement since Instant` (L84-116): holds from at least Instant until at least now.
  - `Statement until Instant` (L132-161): holds at Instant (asked); when written, closes an open record.
  - Unit tests at L173-243 show the semantics: a fact asserted for [10, 34] is true `during [14,24]`, false
    `during [5,20]`, and `during X` returns `[10.0, 34.0]`.
- **Answers carry a scope, and a conjunction's scope is the intersection** of its parts' scopes, if non-empty
  ([lang README](https://github.com/knowrob/knowrob/blob/master/src/lang/README.md), "Scoped questions and statements";
  `scope_intersect` in scope.pl L82-107). So `holds(A) , holds(B) during [S,U]` with S, U unbound answers *when A and B
  were both true*.
- **Edge case they admit.** Writing `since T` stores until = +inf; a FIXME notes that the intended meaning is "end not
  yet known" and that such records cannot be told apart from ones that hold forever (temporal.pl L107-110; the mirror
  case for `until`, with since = 0, at L154-157). Open-ended is conflated with forever.

### 2.2 Temporal and epistemic modal operators in the new query language (`dev`)

- **Operators** ([formulas README](https://github.com/knowrob/knowrob/blob/dev/src/formulas/README.md);
  [ModalOperator.h](https://github.com/knowrob/knowrob/blob/dev/include/knowrob/formulas/ModalOperator.h) L20-36):
  `K` knowledge, `B` belief, `P` "sometimes" (occasionally true), `H` "always". Parameters in brackets: `agent`
  (perspective), `confidence`, `begin`, `end`. Parser tests show the syntax
  ([QueryParserTest.cpp](https://github.com/knowrob/knowrob/blob/dev/tests/QueryParserTest.cpp) L254-290):
  `B[fred,confidence=0.8] p(x)`, `P[begin=10,end=20] p(x)`, `P[10,20] p(x)`, `P[_,10.0] p(x)`, nesting `P(Bp & Bq)`.
- **Semantics as implemented.** Each operator only changes the *selector* the sub-query runs under
  ([ModalStage.cpp](https://github.com/knowrob/knowrob/blob/dev/src/queries/ModalStage.cpp) L33-65): `K` = certain facts
  only; `B` = certain or uncertain facts, optionally above a confidence; `P` sets `occasional=true`; `H` leaves it false;
  both pass `begin`/`end`. In the MongoDB store
  ([MongoTriplePattern.cpp](https://github.com/knowrob/knowrob/blob/dev/src/storage/mongo/MongoTriplePattern.cpp)
  `appendTimeSelector`, L147-185): for `H[b,e]` a fact matches iff `fact.since ≤ b` and `fact.until ≥ e`
  (**containment**); for `P[b,e]` the bounds are swapped, so a fact matches iff `fact.since ≤ e` and `fact.until ≥ b`
  (**overlap**). Missing since/until count as unbounded.
- **Every stored triple is "framed"** with `graph`, `perspective` (default ego), `uncertain`, `occasional`,
  `confidence`, `begin`, `end` ([semweb README](https://github.com/knowrob/knowrob/blob/dev/src/semweb/README.md),
  "Context Parameters of Triples"); stores without such columns get them by reification.
- **Answers are three-valued and framed.** `AnswerYes` / `AnswerNo` / `AnswerDontKnow`; an answer can be marked
  uncertain (so a certain answer overrules it) and a negative can be *well-founded* (proven) or not
  ([queries README](https://github.com/knowrob/knowrob/blob/dev/src/queries/README.md) L8-47). Each answer carries a
  frame: the time interval, confidence and perspective it holds under, and which reasoner produced it
  ([Answer.h](https://github.com/knowrob/knowrob/blob/dev/include/knowrob/queries/Answer.h)).
- **Critical notes.** The temporal operators *filter stored facts by their stored scope*; I found no built-in reasoner
  that evaluates a computed (geometric) relation over an interval (**unverified** beyond the files read). In
  `GraphSelector::mergeWith` the comment says "earlier end time is more restrictive" but the code keeps the later end
  ([GraphSelector.cpp](https://github.com/knowrob/knowrob/blob/dev/src/semweb/GraphSelector.cpp) L41-43); my reading is
  that this is a bug. KnowRob has **no record-time axis**: `B`/`K` are about certainty and whose belief, not about when
  the store learned something.

### 2.3 Computables: relations computed on demand from data, at a time

- **Mechanism.** A predicate or property is registered as computable (`add_computable_predicate(Indicator, Goal)`,
  [computable.pl](https://github.com/knowrob/knowrob/blob/master/src/lang/computable.pl) L31-66); whenever a query
  mentions it, the goal runs instead of a store lookup. This is the "virtual knowledge base": the paper says much of the
  knowledge base exists only virtually, computed from control-program data, robotics algorithms and logged data
  ([Beetz 2018](https://ai.uni-bremen.de/papers/beetz18knowrob.pdf) Abstract, §III, §V). `is_at/2` (the pose of an
  object in any frame) is a computable over the tf log (`add_computable_predicate(is_at/2, tf:tf_get_pose)`,
  [tf.pl](https://github.com/knowrob/knowrob/blob/master/src/ros/tf/tf.pl) L157; `tf_get_pose` L176-196 intersects the
  scopes of every transform it chains).
- **Spatial computables take a time.** In v1, each relation has an `_at_time(A, B, Instant)` body and a wrapper
  `rel(A, B, Interval)` ([comp_spatial.pl](https://github.com/knowrob/knowrob/blob/kinetic/comp_spatial/prolog/knowrob/comp_spatial.pl)
  L99-131 `on_Physical`, L186-220 `comp_toTheLeftOf`).
- **Their interval evaluation is an approximation they flag themselves.** `spatially_holds_interval(S, P, O, Begin, End)`
  checks the relation only at `Begin` and at `End`; the comment says this can be wrong if poses change inside the
  interval (comp_spatial.pl L475-482).
- **The relations are crude.** Fixed thresholds, no uncertainty, a hard-coded `map` frame: "on top" is 0-5 cm height
  difference ([directional.pl](https://github.com/knowrob/knowrob/blob/master/src/reasoning/spatial/directional.pl)
  L27-37), "centred at" is within 20 cm per axis (L85-92), "left of" within 30 cm (comp_spatial.pl L204-218);
  containment is axis-aligned boxes with 5 cm slack, ignoring orientation
  ([topological.pl](https://github.com/knowrob/knowrob/blob/master/src/reasoning/spatial/topological.pl) L28-45);
  `left_of`, `right_of`, `in_front_of`, `next_to` are commented out in the maintained branch (directional.pl L94-161).
  `object_distance` is a plain Euclidean distance with no interval
  ([distance.pl](https://github.com/knowrob/knowrob/blob/master/src/reasoning/spatial/distance.pl)).

### 2.4 Fluents and the pose log: latest-at values, sampled trajectories, validity until the next observation

- **Fluents.** A fluent is a time-indexed functional predicate whose value at a time point is the latest stored
  document stamped before that point; key arguments pick the series, value arguments are the value, one value at a time
  ([fluents.pl](https://github.com/knowrob/knowrob/blob/master/src/lang/mongolog/fluents.pl) L6-22). That is step
  interpolation (latest-at), with no uncertainty and no notion of "unobserved since".
- **The pose log.** NEEM experiences store tf messages in a MongoDB collection `tf` with `header.stamp`,
  `header.frame_id`, `child_frame_id`, translation and rotation, about 10 Hz while moving and about every 2 s for static
  frames ([NEEM Handbook](https://ease-crc.github.io/soma/owl/1.1.0/NEEM-Handbook.pdf) §4.1.1). The logger writes a
  transform only when it moved more than 1 mm or turned more than 0.001 rad (or a time threshold passed)
  ([logger.cpp](https://github.com/knowrob/knowrob/blob/master/src/ros/tf/logger.cpp) L11-13, L87-112). The Handbook's
  competency questions for this data are of the form "where was frame A relative to frame B, n seconds ago?" (§4.1.1).
- **Reading it.** `is_at(Obj, [Frame, Pos, Rot]) during TI` (Handbook §2.3.3); `tf_mng_lookup(Frame, QSince, QUntil,
  Pose, FSince, FUntil)` returns each pose with the interval it is valid for
  ([tf_mongo.pl](https://github.com/knowrob/knowrob/blob/master/src/ros/tf/tf_mongo.pl) L80-95); v1's
  `object_pose(Obj, Pose, Instant)` is `holds(Obj, knowrob:pose, Pose, [Instant, Instant])` and
  `object_trajectory(Obj, Interval, dt(Dt) | num_samples(N), Traj)` samples it at a fixed step
  ([objects.pl](https://github.com/knowrob/knowrob/blob/kinetic/knowrob_objects/prolog/knowrob/objects.pl) L209-240).
- **Validity of a detection (v1).** A detection holds from its start until an asserted end, else until the next
  detection of the same object, else until a destruction event, else until *now + 1 s*
  ([perception.pl](https://github.com/knowrob/knowrob/blob/kinetic/knowrob_objects/prolog/knowrob/perception.pl)
  L306-349). So "not seen since" silently becomes "still there".

### 2.5 NEEMs: an episode is a narrative of intervals linked to a time series

- **Structure** ([Handbook](https://ease-crc.github.io/soma/owl/1.1.0/NEEM-Handbook.pdf) §1.3, §3, §4): a NEEM is a
  *background* (environment and agents), a *narrative* (events with time intervals, participants and roles, phases,
  outcomes) and an *experience* (time series: poses, joint states, forces, images). The narrative's intervals are the
  labels that slice the time series.
- **Event views** (Handbook §3.3): *occurrence* (`has_time_interval(E, TI)`, `occurs(E) during [B, E]`), *participation*
  (`has_participant(E, O)`), *composition* (`has_phase(E, P)`, transitive), *conceptualisation* (`has_role(O, R) during
  E`), *contextualisation* (an episode `is_setting_for` its entities; `satisfies(Episode, Description)`).
- **Evidence links.** The 2018 paper's Fig. 3 shows a detection event linked to the perception task, the perceived
  object, the captured image and the object's image region; Fig. 4 and §VI show the typical question, "where was X when
  action A began": `occurs(Act, [Begin, _]), holds(pose(Robot, RP), Begin), holds(pose(Obj, OP), Begin),
  transform_relative(RP, OP, Rel)` ([Beetz 2018](https://ai.uni-bremen.de/papers/beetz18knowrob.pdf) §IV-A, §VI). The
  paper lists what NEEMs answer: which actions ran, when, how, why, whether they succeeded, what the robot saw and what it
  believed at the time.
- **Who writes the narrative.** The robot's executive, not a model (the Handbook's §6.2 records robot NEEMs from CRAM
  plans). The recording interface has `mem_event_begin(E)` (records `occurs(E) since Now`) and `mem_event_end(E)`, which
  *removes* the open end (+inf) and writes the real end
  ([neem-interface.pl](https://github.com/code-iai/neem-interface/blob/master/neem-interface.pl) L69-78). Poses go in
  with `mem_tf_set(Obj, Ref, Pos, Rot, Stamp)` (L96-98).

### 2.6 SOMA's event kinds (only what helps queries)

SOMA splits events into three kinds that do not depend on interpretation
([Handbook](https://ease-crc.github.io/soma/owl/1.1.0/NEEM-Handbook.pdf) §3.1): an **action** (an agent executes a task),
a **process** (change without a driving agent, e.g. a motion) and a **state** (an object keeps a stable configuration,
typically a property value, over an interval: contact, containment, support). Events have phases (§3.3.3). An object
whose kind changes (dough to bread) becomes a *Transient* between the two (§3.3.4). For loci's questions only the
state/process/action split matters: "stopped" and "inside the car park" are states, "drove from A to B" a process,
"followed the car" an action of the robot.

### 2.7 Allen interval relations

The 13 relations are exported as `interval_before/after/meets/met_by/starts/started_by/finishes/finished_by/overlaps/
overlapped_by/during/equals`, mapped to SOMA properties
([interval.pl](https://github.com/knowrob/knowrob/blob/master/src/reasoning/temporal/interval.pl) L1-95). With numeric
endpoints they are plain comparisons, with exact float equality for `meets` (`E0 is B1`, L163-170); without numbers they
fall back to an *endpoint sequence graph* (ESG) of ordering constraints, which also powers a plan-grammar parser that
detects actions from streams of event-endpoint tokens such as the start of "Touching"
([reasoning README](https://github.com/knowrob/knowrob/blob/master/src/reasoning/README.md), "Action detection").

### 2.8 Perception and identity: belief state versus hypotheses

- **v1 belief state** ([beliefstate.pl](https://github.com/knowrob/knowrob/blob/kinetic/knowrob_memory/prolog/knowrob/beliefstate.pl)):
  `belief_perceived_at(Type, Pose, Threshold, Obj)` returns the first known object within `Threshold` metres of the
  pose, else creates a new one (L152-192). The type argument is unused in the match (`_ObjType`, L166), the match is
  first-found and greedy, there is no probability, and a new class overwrites the old one, which is kept only as a
  temporal part (`belief_class_of`, L121-136).
- **RoboSherlock** (the perception side): each scene is a set of object hypotheses (a region plus key-value
  annotations); the belief state is a set of objects, each "a time-indexed list of hypotheses"; a new hypothesis joins
  the most similar object when a weighted, normalised sum of per-key distances clears a threshold (pose distance
  `min(1, 4·|p1 − p2|)`), else becomes a new object; task filters (only task-relevant regions, skip frames while the
  camera moves fast or is blurred) cut duplicate objects in the belief state, e.g. from 49 to 28 in one episode
  ([Bálint-Benczédi & Beetz 2019](https://arxiv.org/abs/1903.12302) §III, §IV-A, Table II;
  [RoboSherlock](https://arxiv.org/abs/1911.10079) §5.3.2). Queries that arrive later are also run over *logged*
  images when the robot is idle ("amortised perception").
- **"Mental" versus "world" objects.** The distinction is hypotheses (per-scene, raw) versus belief-state objects
  (tracked); the inner-world KB mirrors the belief state, and hypothetical inner worlds are created for "what if"
  ([Beetz 2018](https://ai.uni-bremen.de/papers/beetz18knowrob.pdf) §IV-B). Uncertainty is either a flag plus confidence
  on a triple (`dev`) or, in v1, the argmax of a filter's distribution asserted as `holds(pose(r, x, y, o), t)` (§III).

### 2.9 Data-driven versus goal-driven reasoners

`dev` distinguishes reasoners that *materialise* inferences and emit `Assertion`, `Retraction` or `Replacement` events,
from goal-driven reasoners that declare which relations they define and are called only when a query needs them
([reasoner README](https://github.com/knowrob/knowrob/blob/dev/src/reasoner/README.md)). loci's "nothing derived is
written" is the goal-driven choice throughout.

---

## 3. Gap analysis against loci

| # | KnowRob pattern | loci today (checked in code) | Verdict |
| --- | --- | --- | --- |
| 1 | Point queries at a world time (`holds(P, T)`, `is_at … during`, `object_pose(O, P, T)`) | **Missing.** `at(subject)` takes no time (queries.py:176-178); `measure(a, b)` takes none (queries.py:161-169); `between(a, b)` takes none (queries.py:187-188, entities.py:262). A thing that is "moving" or "moved" is placed at its *latest* sighting and a static one at all sightings combined (things.py:374-383). The only time argument is `as_known_at`, a *record* time (queries.py:69, 103). STORE.md §7 (L203-205) says the store answers "where was the car at 10:02:03?"; no query takes that time | Gap |
| 2 | Filling between samples (fluent latest-at, sampled trajectory) | **Missing.** No interpolation anywhere (search for "interpol" in `src/loci` finds none); `trajectory(thing)` lists raw sightings and legs, no window (entities.py:147-166). STORE.md §7 (L217-218) says trajectories record step/linear/motion-model fill; not in code | Gap (doc ahead of code) |
| 3 | Relation over an interval, answer = the interval(s) it held (`during` with unbound bounds, scope intersection, `P`/`H`) | **Missing.** No `when`, no `ever`/`always`, no answer intervals. Windows exist only on `changes(since, until)` (entities.py:200-240), `camera_path(since, until, last_s)` (path.py:22-29) and `velocity(at=)`, which picks the sighting pair around `at` (entities.py:80-90) | Gap |
| 4 | Three-valued answers; a well-founded "no" | **Partly.** Queries answer `{"unknown": why, "fix": [...]}` (e.g. measure.py:322-330); `changes` only says "gone" when a later photo saw past the spot (`_seen_absent`, entities.py:169-197, 234-239). No yes/no/unknown over time | Partly |
| 5 | Scoped statements: facts true during an interval (`valid_from`/`valid_to`) | **Stored, never read.** Validated (place.py:262-265), stored (ledger.py:30-33), carried on `Claim` (beliefs.py:24-25), but no resolver or query reads them; `Known.select` has no time filter (beliefs.py:73-75); world time for sightings comes only from the photo's `loci.clock` (frames.py:110-123, things.py:181, 188) | Gap |
| 6 | Open end vs forever (KnowRob's FIXME) | Not yet an issue, because nothing reads `valid_to`; must be decided before it is read | Open |
| 7 | Episodes / events: intervals with participants, linked to evidence (NEEM narrative) | **Missing.** No event concept. `runs` are producer runs (ledger.py:24-26), not episodes. Motion is one label per thing: static / moved / moving (things.py:325-351); no "stopped from … to …", no "seen from … to …" | Gap |
| 8 | Robot's executive writes its own actions (CRAM → NEEM) | **Partly.** The robot writes frames, time, moves, sightings through `pipe` (pipe.py:1-15; docs/robots.md "Each step"); an extension attribute can carry a task, but its interval would be ignored (row 5) | Partly |
| 9 | Computables (relations computed on demand) | **Have, and better.** "Everything else is a query" (STORE.md §5 L161-163; §12 "Store relations and distances? No"); `measure` gives 95% intervals, surfaces, bearing (measure.py:326-348, queries.py:161-169); `between` has an explicit rule (entities.py:262-300). KnowRob's are fixed-threshold and uncertainty-free (§2.3) | loci ahead, except the time argument (row 1) |
| 10 | Record time (what was believed when) | **Have; KnowRob lacks it.** `as_known_at` on every query (queries.py:69-82), `diff(since)` (queries.py:271-289) | loci ahead |
| 11 | Epistemic `K`/`B[agent, confidence]` | **Covered differently.** Trust per producer family (trust.py), claim `p`/`sigma`, identity `p` and conditional answers ("if the same thing", entities.py:124-129); one store per robot, other robots' messages as claims (docs/robots.md) | No gap worth closing |
| 12 | Identity resolution | **loci ahead.** Multi-target tracker with still / moving / constant-velocity hypotheses, embeddings, trusted `same_as`, kept probabilities (things.py:203-306) versus KnowRob v1's nearest-within-threshold, type ignored (beliefstate.pl L166) | loci ahead |
| 13 | Label changes over time (temporal parts) | **Missing, minor.** A thing's label is a majority vote over all its sightings (things.py:314-318) | Minor |
| 14 | Allen relations | **Missing.** No interval-to-interval comparisons | Minor (see §5) |
| 15 | Query-driven reprocessing of logged evidence (amortised perception) | **Missing.** STORE.md §4 (L117-118) describes `loci reprocess`; no such command in `src/loci` | Out of this report's scope |

---

## 4. Recommendations (ranked)

The common thread: give every spatial query a **world time**, and answer "over an interval" by evaluating the same
query at the times the evidence was taken, returning **intervals that are true, false or unknown**. That is KnowRob's
`holds … during` / `P` / `H` with loci's honesty rules added, and it uses no new stored concept.

### R1. World time on point queries: `at(subject, at=)`, `measure(a, b, at=)`, `between(a, b, at=)` (high priority, medium size)

- **What.** A thing's position *at world time t*, from its sightings, instead of "latest" or "all combined".
  - `t` within a sighting's time sigma: that sighting (combined with same-photo duplicates).
  - Between two sightings (the pair bracketing `t`, as `_pair` already finds, entities.py:80-90):
    - "moving": linear between the two, with a sigma that grows toward the middle of the gap by the tracker's own
      manoeuvre allowance (`MANOEUVRE_MPS`, things.py:35, used at things.py:244), so the interval is consistent with
      how identity was decided;
    - "moved" (relocated between visits): **step** semantics. Before the move, the earlier group's combined place;
      after it, the later one's; between the last sighting before and the first after, `unknown: moved sometime
      between T1 and T2`;
    - "static": the combined place (as now), plus `seen_span: [first, last]`.
  - Outside the sighted span: never extrapolate silently (KnowRob's "valid until now + 1 s" is the mistake to avoid).
    Answer `unknown` with `last_seen`, `seconds_since`, and the fix ("a photo that looks at its last place").
- **Where it fits.** Resolver helper `Things.locate_at(handle, t)` next to `Things.locate` (things.py:366-383);
  `measure.locate(frames, subject, at=None)` (measure.py:63-81) passes it through, so `measure`, `position`, `bearing`,
  `from_camera` and `between` all gain it with one change. `queries.run` already parses times with `when(name)`
  (queries.py:141-143). The robot itself: `at("robot", at=t)` interpolates between the two photos around t in the
  fitted path (path.py `_relative`, L100-113).
- **Bitemporal for free.** `at(car-3, at="10:02:03Z", as_known_at="10:05:00Z")`: "where did I think the car was at
  10:02:03, when I decided at 10:05". This separates world time from record time, which today are conflated whenever
  an agent uses `as_known_at` to mean "back then" (wrong once evidence arrives late or add-ons reprocess old frames).
- **Questions improved.** Distance between objects at a past time; "where was the car at 10:02"; the e2e birdhouse
  question "how far *was* it from the oak" after the move (e2e/scenarios.py L270-280); NEEM's canonical "where was X when
  A began".
- **Example.**
  `query("measure", ["blue-birdhouse", "old-oak"], {"at": "2026-09-19T18:00:00Z"})` →
  `{"a": "blue-birdhouse", "b": "old-oak", "at": "2026-09-19T18:00:00Z", "distance_m": 2.9, "interval_m": [2.6, 3.3],
  "horizontal_m": 2.8, "how": ["blue-birdhouse: 4 sightings before it moved (IMG_0001-0004, 2026-09-19 10:00-10:00:30), step until next seen 2026-09-20 08:00", "old-oak: static, 8 sightings combined"]}`
  (numbers illustrative).
- **Rules.** Future-proof: a better tracker or producer upgrades every past answer. Simple: no new concept, the
  `at=` argument already exists on `velocity`. Elegant: one locate function, every query.

### R2. Measures over a window: `measure(a, b, since=, until=)` returns a series and its summary (high, small once R1 exists)

- **What.** Evaluate R1's `measure` at every *breakpoint* in the window: the union of both participants' sighting times
  (and the robot's photo times when a photo is a participant). Return the finished numbers agents ask for (FINDINGS.md
  "answers that already hold the number"): `closest` (distance, interval, time, photos), `farthest`, `at_start`,
  `at_end`, and a `series` capped by a budget. Between breakpoints the answer is the interpolation of R1, never a
  guessed curve.
- **Why breakpoints, not endpoints.** KnowRob's `spatially_holds_interval` evaluates only the two ends of the interval
  and says itself that this is wrong when poses change inside (comp_spatial.pl L475-482). Between sightings loci knows
  nothing new, so the sighting times are exactly the points where an answer can change.
- **Where.** `measure.measure` loops over R1's located pairs; sampling cost (4,000 Monte Carlo draws, entities.py:17) ×
  breakpoints needs a cap or fewer draws per point.
- **Questions improved.** "The distance between objects over time"; "how close did the car come to the drone?".
- **Example.** `query("measure", ["car-3", "drone"], {"since": "10:00:00Z", "until": "10:05:00Z"})` →
  `{"closest": {"distance_m": 6.2, "interval_m": [5.1, 7.4], "at": "10:02:14Z", "photos": ["f-0079"]}, "at_start":
  {"unknown": "car-3 first seen 10:01:12"}, "at_end": {"unknown": "car-3 last seen 10:02:41 (f-0081)"}, "series":
  [...12 points...]}` (illustrative).
- **Rules.** Future-proof, simple (a window form of an existing query, same `since`/`until` names as `changes` and
  `camera_path`), elegant (the same computable evaluated at the evidence's own times).

### R3. `when(relation, *args, since=, until=)`: when a relation held, with `ever` and `always` (high, medium)

- **What.** One new query op: evaluate a boolean relation over a window and answer with **intervals that are true,
  false or unknown**, plus `ever` (P) and `always` (H), each three-valued. This is KnowRob's `during`-with-unbound-
  bounds, `P[b,e]` (overlap) and `H[b,e]` (containment), with a well-founded "no" (§2.2).
  - Relations reuse existing query rules, not new geometry: `near` (distance ≤ `radius_m`: true when the 95% upper
    bound is under it, false when the lower bound is over it, else unsure), `between` (the rule of entities.py:262-300,
    true when ≥ 95% of samples satisfy it), `inside` (a named region or a room from `rooms`), plus the unary relations
    of R4.
  - Per breakpoint the state is true / false / unsure / unknown (a participant not placed at that time, per R1).
    Consecutive equal states merge into intervals. A transition is reported as bounds, not a point: "began between
    10:01:58 and 10:02:03" (the last breakpoint in one state and the first in the next, widened by time sigma).
  - `ever`: yes if any interval is true; **no only if the whole window is covered by false**; otherwise unknown, with the
    unknown intervals and what would settle them. `always`: yes only if the whole window is true; no if any interval is
    false; otherwise unknown. Agents get the finished verdict, not arithmetic.
- **Where.** A new module (e.g. `timeline.py`, well under 500 lines), called from `queries.run`, one catalogue entry
  (queries.py:21-57; the generated reference picks it up). No claim attribute, no stored result.
- **Questions improved.** "Was the car ever between the tree and the gate, and when?"; "was the gate path always clear
  while I was away?"; "how long was the car parked by the entrance?"; entering and leaving regions ("entered the car
  park" = start of a true `inside` interval).
- **Example.** `query("when", ["between", "car-3", "oak", "gate"], {"since": "10:00:00Z", "until": "10:10:00Z"})` →
  ```json
  {"relation": "car-3 between oak and gate (top-down, 0.05 < along < 0.95, within 3.1 m of the line)",
   "ever": "yes", "always": "no",
   "intervals": [
     {"state": "unknown", "from": "10:00:00Z", "to": "10:01:12Z", "why": "car-3 first seen 10:01:12 (f-0072)"},
     {"state": "false", "from": "10:01:12Z", "to": "10:01:58Z", "photos": ["f-0072", "f-0074"]},
     {"state": "true", "from": "10:02:03Z", "to": "10:02:41Z", "began_between": ["10:01:58Z", "10:02:03Z"],
      "ended_between": ["10:02:41Z", "10:02:46Z"], "photos": ["f-0075", "f-0081"]},
     {"state": "unknown", "from": "10:02:46Z", "to": "10:10:00Z", "why": "car-3 not seen after 10:02:41",
      "fix": ["a photo toward the gate"]}],
   "true_for_s": [38, 48]}
  ```
  (illustrative).
- **Rules.** Future-proof: relations stay queries, so better geometry or tracking improves every past `when`. Simple:
  one op; windows reuse `since`/`until`; no new stored concept. Elegant: `when` is the point query evaluated over the
  evidence's times, and `ever`/`always` are summaries of the same intervals. It keeps STORE.md §10 "writes are data,
  never code": a relation name from a fixed list, not a query language.

### R4. Episodes as unary relations inside `when`: `seen`, `stopped`, `moving` (medium, small once R3 exists)

- **What.** The NEEM narrative's event layer, derived rather than written: segments are just `when` of unary relations.
  - `when("seen", "car-3")`: true while consecutive sightings are no further apart than the gap a moving thing of its
    kind can be tracked across (the tracker's window, things.py:36); false only where a photo **looked** at where it
    was, or would be, and saw past it (`_seen_absent`, entities.py:169-197); otherwise unknown. "When did we lose sight
    of the car?" is the end of the last true interval: "last seen 10:02:41 (f-0081); lost between 10:02:41 and
    10:02:46; 3 later photos looked at its last place and saw past it".
  - `when("stopped", "car-3")` / `when("moving", ...)`: per consecutive sighting pair, displacement against noise with
    the same test `_motion` uses (things.py:337-345), so "stopped from 10:03 to 10:07" and the motion class never
    disagree.
- **Identity answers gain continuity.** For "is the car we saw 10 minutes ago the same car?", `entities` (entities.py:57-65)
  can say which part of the track is continuous (seen intervals with short gaps) and where it rests on
  re-identification across a gap: "seen continuously 10:00-10:04; unseen 6 min; joined at p 0.62 by position and
  appearance". The p stays the tracker's; the timeline shows where the doubt sits.
- **Rules.** Future-proof and simple (no new stored concept, the tracker's own tests); elegant (episodes and relations
  are one mechanism). KnowRob writes these as facts; loci must not (derived).

### R5. Make `valid_from`/`valid_to` mean something: `claims(..., at=/since=/until=)` and robot-written activities (medium, small)

- **What.** Two small steps.
  1. `claims(attribute=, subject=, at=, since=, until=)` returns claims whose world interval overlaps the window (P
     semantics), each with its interval; `at=` is a zero-length window. This is `holds(S, P, O) during [T1, T2]` for
     *written* facts, and the first reader of the two stored fields (beliefs.py:73-75 gains a filter).
  2. Decide KnowRob's open question now: a missing `valid_to` means **not known to have ended**, never "forever";
     answers say `"to": null, "open": "no end recorded"`.
- **The narrative, written by the robot.** Following CRAM/NEEM (neem-interface.pl L69-78), the robot's software, which
  already feeds loci, records what it was doing as an extension claim with an interval, e.g.
  `{"attribute": "botyard.task", "subject": "place", "value": {"task": "follow", "target": "car-3"}, "valid_from":
  "10:01:10Z"}`, and at the end a closed claim that retracts the open one (loci's "a correction is a new claim that
  retracts an old one", STORE.md §2). Then "where was the car when the drone started following it?" is two queries:
  `claims("botyard.task", at=...)` gives 10:01:10; `at("car-3", at="10:01:10Z")` (R1) gives the place. Commands are
  observations from a trusted producer, so this respects "nothing derived is written".
- **Rules.** Future-proof (any producer's extension attribute becomes time-queryable without migration). Simple (reads
  two fields that already exist). Elegant (world time works the same for written and computed facts).

### Not ranked: Allen relations in answers (low)

When an answer compares two intervals (a `when` interval against a task interval), stating "before / overlaps / during"
with a tolerance from time sigma saves agents a comparison. Do not add an Allen operator language, and never use exact
float equality as KnowRob's `meets` does (interval.pl L170): loci's times carry sigma (frames.py:116).

---

## 5. What not to adopt

- **The machinery.** Prolog, OWL/DL reasoning, mongolog, MongoDB, Redland, Boost.Python: every one breaks loci's
  core rules (standard library plus NumPy/SciPy; Windows, macOS, Linux; one SQLite file on the robot). KnowRob ships
  Debian packages only.
- **SOMA/DUL as a vocabulary.** LGPL-3.0, thousands of concepts, and an agent does not ask better questions with them.
  loci's namespaced attributes plus a handful of relation names cover the queries. Borrow only the action / process /
  state split as a way to name `when` relations.
- **A query language, including `K`, `B`, `P`, `H` as syntax.** STORE.md §10 forbids executing agent text as a query
  language (Graphiti's injection CVE). Offer the *semantics* as parameters (`since`, `until`, `ever`, `always`), not a
  parser.
- **Epistemic operators and perspectives.** loci's trust per producer family, claim `p`, conditional answers and
  record time already say what KnowRob's `B[agent, confidence]` says, and more (KnowRob has no record time).
- **Fixed-threshold spatial computables** (5 cm "on top", 20 cm "centred", 30 cm "left of", axis-aligned boxes, a
  hard-coded `map` frame, no uncertainty; §2.3). loci's measured relations with 95% intervals are the better design.
- **Checking a relation only at an interval's ends** (comp_spatial.pl L475-482). Evaluate at every breakpoint (R2,
  R3).
- **Persistence by default** ("valid until the next detection or now + 1 s", perception.pl L306-349; fluents as
  latest-at with no end). It makes "not seen since" into "still there"; loci's rule (gone only when a later photo saw
  past it) is right.
- **KnowRob v1 identity** (nearest known object within a threshold, type ignored, first match wins, irreversible;
  beliefstate.pl L152-192). loci's tracker with kept hypotheses is better.
- **Materialising inferences** (data-driven reasoners that assert, retract and replace; §2.9) and **mutating an event's
  end** (neem-interface.pl L74-75 deletes the open end). loci stays append-only and derives.
- **Endpoint sequence graphs and plan-grammar action detection** (§2.7). They solve partially ordered timestamps and
  intention recognition; loci's times are known with sigma and its agents do not need plans parsed.
- **Inner-world simulation and "what if" worlds.** Outside a memory store's job.
- **Change-threshold pose logging** (1 mm / 0.001 rad). Useful for a 10 Hz tf stream; loci records per frame, and each
  frame is evidence anyway. A robot adapter can throttle itself if a store grows too large.

---

## 6. Open questions and uncertainties

1. **Interpolation model between sparse sightings.** Linear with manoeuvre-grown sigma (R1) versus step with a "moved
   between" unknown. Which keeps 95% intervals honest on botyard's patrol and recall scenes needs measuring against
   MuJoCo truth before it ships (TESTING.md style oracle).
2. **How often `when` says "unknown".** With frames seconds apart, many intervals will be unknown or unsure. That is
   honest; whether agents still get a usable answer (the true intervals plus bounds) needs an e2e run.
3. **Cost.** `resolve` runs on every query (queries.py:106); R2/R3 add Monte Carlo per breakpoint. Probably fine for
   hundreds of sightings; needs a budget (fewer draws per point, or a closed-form test for `near`).
4. **Named windows.** Would agents benefit from `during="patrol-3"` (a task claim's interval) in place of explicit
   `since`/`until`? Not needed for R1-R5; add only if e2e transcripts show agents fumbling times.
5. **Unverified.** Whether any `dev` reasoner evaluates computed relations under `P`/`H` scopes (I found only stored-fact
   filtering); the full text of the KnowRob 1.0 IJRR paper (Tenorth & Beetz 2013) could not be retrieved, so v1
   statements rest on its source code; the `GraphSelector::mergeWith` end-time line is my reading of a probable bug.
6. **Overlap with other reports.** R1's interpolation overlaps MobilityDB/MEOS (instant/sequence, step/linear) and
   possibly MF-JSON; R3's absence logic overlaps Khronos. KnowRob's distinct contributions are the *question forms*
   (scoped queries returning intervals, P/H, computables with a time) and the NEEM pattern of a robot-written narrative
   over a time series.
