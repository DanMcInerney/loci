# loci audit: what a robot's agent can ask about time today

Auditor's report (not a prior-art survey). Read against loci in the loci repository (commit on disk 2026-09-24;
`uv run pytest -q` → 113 passed in 31 s). Every "cannot" below is confirmed in code (`file.py:line`, paths under
`src/loci/` unless named) and, where marked **[run]**, by a scratch scene built with loci's public API (scripts and
stores in `scratchpad/audit/`: `scene.py`, `ask.py`, `gap.py`, `scale.py`). External patterns are cited where a
recommendation borrows one; the other seven reports cover those systems in depth.

## 0. Summary

loci's time model is **photos with times, and things as sets of sightings in those photos**. That is a sound base: every
thing already has a discrete, timestamped series of positions with covariances, and the robot has a discrete series of
camera poses. What is missing is almost entirely on the *question* side:

1. **No query takes a world time except `velocity(at=)`**, and unknown keyword arguments are silently ignored, so
   `at(car, at=…)` and `measure(car, gate, at=…)` return *today's* answer with no warning **[run]**.
2. **Nothing between sightings**: no interpolation, no still/moving episodes, one motion class per thing for its whole
   life (`things.py:325-351`). "When did it start moving / where did it park / how long" are unanswerable.
3. **Identity across a gap is a binary position test**: after 10 minutes a car 3 m away is "the same" at p 0.996, one 8 m
   away is "different" at p 0.0005, and neither is surfaced as a question **[run]**. `same_as` written on entity handles
   (what `entities()` hands the agent) is silently ignored **[run]**.
4. **Several time answers are wrong, not just missing**: a parked car's speed is 1.14 m/s (0.34–2.31) **[run]**;
   `changes(since=)` reports a parked car "moved 59 m" **[run]**; a colour in the label ("red car", as botyard feeds it)
   switches off the car's motion model and shreds one car into 10 things **[run]**.
5. **Answers are lists, not intervals**, and on a 20-minute mission the MCP cut removes the finished numbers
   (`total_m`, `from_start_m`, `open_identity_questions`) because they come after the lists **[run]**.

The fix is mostly one resolver function, **a thing's state at a time** (`state(subject, t)`, with explicit
interpolation per still/moving episode, as MF-JSON and MEOS define it), plus a time or window argument on the queries
that today answer only "now". No new store concepts, nothing derived written down.

---

## 1. Question bank (40 questions)

Legend: **Yes** = one or two calls and the answer holds the finished number; **Partly** = answerable only by joining
calls or doing arithmetic, or right only in some cases; **No** = no query answers it. "Fix" names the smallest change;
R1–R7 and QW1–QW12 are defined in §4 and §5.

### A. The robot's own path

| # | Question | Today | How today (calls; finished number?) | Why not (code) | Fix |
|---|---|---|---|---|---|
| A1 | Where was I at 10:05? | Partly | `camera_path(since≈10:04:58, until≈10:05:02)` to find the photo, then `at(<photo>)` for `at_m`: 2 calls. No position between photos; inside a gap (no photos 10:01–10:11) nothing, and nothing says why. | `camera_path` has no `at` (`queries.py:207-208`, `path.py:22`); its `at_m` is from the *window's* first photo (`path.py:41-43`), so a narrow window answers `[0,0,0]`; times exist only on photos (`frames.py:110-123`). | R1: `at("self", at=T)` |
| A2 | How far have I gone in the last 15 minutes (and my average speed)? | Yes (short missions) / Partly | `camera_path(last_s=900)` → `total_m` with interval: 1 call. No `seconds`/`average_mps`; on a 20-min feed without `last_s` the answer is 142 KB and the MCP cut drops `total_m` **[run]**. | Key order puts `photos` and `legs` before totals (`path.py:51-54`); `_fit` keeps the head (`mcp_server.py:91-95`). | QW8 |
| A3 | How far am I from where I started, and which side is it? | Yes / Partly | `camera_path()` → `from_start_m` (straight, along ground, `start_from_camera`). Same truncation at scale **[run]**. | as A2 | QW8 |
| A4 | When did I last pass here, and for how long was I here then? | Partly | `near(<latest photo>, radius_m=5)`: 1 call, but 28 rows for two visits on a 600-photo loop, including the current pass's own photos **[run]**; the agent picks and sums. | `near` returns photos, not visits (`path.py:78-97`). | QW11 (visits) |
| A5 | Where was I when I first saw the red car? | Partly | `trajectory(car)` → first point's photo, then `at(photo)`: 2 calls. `entities`/`find` give `last_seen` only. | `summary` has no `first_seen` (`entities.py:28-30`). | QW7 + R1 |

### B. Objects' motion and change

| # | Question | Today | How today | Why not (code) | Fix |
|---|---|---|---|---|---|
| B1 | Where was the red car at 10:05? | No | `trajectory(car)` lists sightings; the agent picks the nearest and must know that a parked car stays put. `at(car, at=…)` silently returns the latest position **[run]**. Trajectory positions are `position_m` in the island's raw frame, not `at_m` (`entities.py:153`): the exact misreading FINDINGS records ("flew 35 m short"). | `at` ignores time (`queries.py:176-178`); no interpolation anywhere; unknown kwargs unchecked (`queries.py:103-143`). | R1, QW1, QW6 |
| B2 | Where is the car now, and how old is that? | Partly | `at(car)`: for a moving thing, its latest sighting (`things.py:374-377`), but the answer carries no time of that sighting **[run]**; `find` gives `last_seen`: 2 calls. | `measure.position` has no sighting time (`measure.py:413-430`). | QW5 |
| B3 | When did it start moving? | No | Scan `trajectory` legs for the first non-zero leg; legs carry photo IDs but no times (`entities.py:164`), so a second join with `points` is needed. | one lifetime motion class (`things.py:325-351`); no episodes. | R2 |
| B4 | Where did it park? | Partly | `at(car)` if it is still parked (latest sighting); if it parked and left again, no. | `things.py:366-383` gives latest or all-combined only. | R2 |
| B5 | How long was it parked? | No | – | no episodes (`things.py:325-351`) | R2 |
| B6 | How fast was it going at 10:00:30 (now; top speed over the chase)? | Partly | `velocity(car, at=…)`: 1 call, interval and `identity_p`: good when moving. **Wrong when still**: a parked car with identical sighting positions reports 1.14 m/s (0.34–2.31) **[run]**. No times on `between`. Top speed: scan legs (point estimates, no intervals). | median of sampled norms (`entities.py:122-123`), the bug fixed for `measure` (`measure.py:334-338`) but not here. | QW3, R2 |
| B7 | How far did the car move since 10:00? | Partly (often wrong) | `changes(since=)` → `moved_m`. Wrong for anything that moved before the window: "before" is *all* pre-window sightings combined, i.e. the average of its drive. **[run]**: a car parked since 10:00:40 is "moved 59.2 m" since 10:10; a 50 m move since 10:00:30 is reported as 92 m. | `combine(...)` of pre-window sightings (`entities.py:246-252`) | QW4, R1 |
| B8 | Is the red car moving? (with a colour in the label) | No (for coloured labels) | With label "car" one car is one `moving` thing (37 sightings). With label "red car" (botyard feeds `color + class`, `botyard/src/botyard/memory.py:192`) the same drive becomes **10 things**, 7 of them single sightings, none `moving`, and a second red car is falsely joined to a fragment and reported "moved 10.6 m" **[run]**. | kind by exact slug (`things.py:78-85`): `red-car` is not in `TYPICAL_SPEED_MPS`, so it is furniture (`moving=0`), and the still-jitter model splits every 10 m step. | QW2 |

### C. Distances over time

| # | Question | Today | How today | Why not (code) | Fix |
|---|---|---|---|---|---|
| C1 | How far apart were the car and the gate at 10:05? | No | `measure(car, gate, at=…)` silently answers for now **[run]**; otherwise the agent subtracts trajectory positions itself (the arithmetic FINDINGS says agents get wrong). | `measure` has no time (`queries.py:161-169`) | R1, QW1 |
| C2 | When were they closest, and how close? | No | – | no window measure | R3 |
| C3 | When was the car within 5 m of me? | No | `near(car, 5)` compares my photos with the car's *latest* position (`path.py:71` → `things.py:374-377`): wrong for a moving car. | the robot is not a subject; no window measure | R1 (`self`) + R3 |
| C4 | How far was I from the car when I last saw it? | Partly | `find`/`trajectory` → last photo, then `measure(<photo>, car)`: 2 calls; right only because the car's location is its latest sighting. | – | R1 |

### D. Identity across gaps

| # | Question | Today | How today | Why not (code) | Fix |
|---|---|---|---|---|---|
| D1 | Is the car I see now the one I saw 10 minutes ago? | Partly | `entities()`: same handle or not. The decision is by position alone with a 5 m "someone moved it" spread for every kind and a constant new-thing density. **[run]**, 10 min apart, one car in the scene: 0.5 m → joined p 0.999; 3 m → 0.996; 8 m → two things, p 0.0005; 30 m → p 1e-6. | `RELOCATED_M = 5.0` for all kinds (`things.py:38`, used `239-240`); `NEW_THING_DENSITY` constant (`things.py:39`, `281`). A car can drive kilometres in 10 minutes. | R4 |
| D2 | How sure is that? | Partly | Only when a join's p < 0.8 (`entities.py:44-46`) or a pair sits in 0.2–0.8 (`entities.py:60`). None of the D1 cases surface. No query takes two things and returns p. | band filter; no `same(a, b)` op | R4 |
| D3 | What would settle it? | Partly | `agenda` says "look at both regions, then claim `loci.same_as`" for 0.2–0.8 pairs only (`queries.py:298-303`). | as D2 | R4 |
| D4 | How many different red cars have I seen? | Partly | `find("red car")` and count: 1 call, but inflated by fragmentation (B8) and deflated/inflated by D1. | `things.py:78-85`, `38-39` | QW2, R4 |
| D5 | I compared the crops: tell loci they are the same car. | Partly (trap) | `claim loci.same_as` works only on the exact sighting pair the tracker weighs. **[run]**: on the two entity handles → no effect, no error; on (old last, new last) sighting → no effect; on (old last, new **first**) → merged. | `_weight` matches claims only against (track sighting, incoming sighting) pairs (`things.py:299-306`); `loci.same_as` accepts any subject (`vocabulary.py:217-218`). | QW9 |

### E. Visibility

| # | Question | Today | How today | Why not (code) | Fix |
|---|---|---|---|---|---|
| E1 | When did I last see the gate? | Yes | `find("gate")` → `last_seen`: 1 call. | – | – |
| E2 | When did I lose sight of the car, and where was it going then? | Partly | `last_seen` + `velocity(car)` (last pair): 2 calls. | – | R2 (`unseen` episodes) |
| E3 | How long was the car out of view? | No | agent diffs point times | no gaps reported (`entities.py:147-166`) | R2 |
| E4 | Was the gate ever in view from the east? | No | per-sighting camera positions and bearings by hand | no per-sighting bearing/range | R2 (`seen_from` per seen episode, low priority) |

### F. Presence and absence

| # | Question | Today | How today | Why not (code) | Fix |
|---|---|---|---|---|---|
| F1 | Is the bike still there? | Partly | `changes()` → `missing` with "gone" only if a later **depth map** saw past the spot. A robot whose detector ranges objects (botyard; most drones) has no depth maps, so every answer is "not seen again, but no later photo could tell" **[run]**. | `_seen_absent` needs `loci.depth` (`entities.py:182-188`); no record that a detector looked and saw nothing. | R5 |
| F2 | When did it leave, between which times? | No | `last_seen` only; no "first looked and absent" time. | `changes` has no bracketing interval (`entities.py:225-239`) | R5 |
| F3 | What appeared since 10:00? | Partly | `changes(since=)`: fragments count as appearances; each lists every earlier photo as `{"saw": "no depth"}` (7 KB for one minute of flight **[run]**). | `entities.py:211-218` | QW7, R5 |
| F4 | Was the car there at 10:05, while I was away? | No | – | no state between sightings | R1 (answer: "not watched 10:00:58–10:11:00; seen in the same place on both sides") |

### G. Properties that change

| # | Question | Today | How today | Why not (code) | Fix |
|---|---|---|---|---|---|
| G1 | Was the door open at 10:05? When did it close? | No | An extension claim per sighting (`robot.state` on each box) is stored, but `claims(attribute=)` returns it with `valid_from: null` and no photo time **[run]**; nothing orders it by world time. `valid_from/valid_to` are carried (`beliefs.py:24-25`) and read by no resolver or query (grep). A producer's repeated claims on one subject collapse to its latest regardless of valid time (`trust.py:40-49`). | no property series; `usable` key ignores valid time | R6, QW10 |
| G2 | When did the lights come on? | No | as G1 | as G1 | R6 |
| G3 | What colour is the car / did the sign's text change? | Partly (trap) | Colour lives in the label, which breaks kinds (B8); a label that changes ("open door" → "closed door") splits the thing, since differing labels never join (`things.py:221-223`) and the entity's label is a vote (`things.py:314-318`). | – | QW2, R6 |

### H–I. Relations and events

| # | Question | Today | How today | Why not (code) | Fix |
|---|---|---|---|---|---|
| H1 | Was the car ever between the tree and the gate? | No | `between(tree, gate)` uses current positions only (`entities.py:262-300`); **[run]** with "red car" it listed four drive fragments as "between". | locate is "now" | R1 + R3 (`between(…, since, until)` → intervals; low priority) |
| I1 | Did the car enter the car park and leave again? | No | – | no containment over time | R3: `measure(car, car-park, since, until, within_m=30)` → intervals = entered/left |
| I2 | What happened between 10:00 and 10:10, in order? | Partly | `changes(since, until)` → appeared / moved / missing, unordered, no start/stop events. | `entities.py:200-240` | R2 (episodes are the events) |

### J. Belief over record time

| # | Question | Today | How today | Why not (code) | Fix |
|---|---|---|---|---|---|
| J1 | What did I believe at 10:05 about where the car was? | Yes | `at(car, as_known_at=10:05)`: 1 call (holds when the feed records live, so record time ≈ world time). | – | – |
| J2 | What did I believe at 10:05 about where it was at 10:02? | No | – | needs a world-time argument | R1 (composes with `as_known_at`) |
| J3 | What changed in what I believe since 10:05? | Yes | `diff(since)` (`queries.py:271-289`). | – | – |

### K. Counting over time

| # | Question | Today | How today | Why not (code) | Fix |
|---|---|---|---|---|---|
| K1 | How many cars were parked at 10:00, and how many now? | No | `find("car")` counts every car ever seen; motion is lifetime; fragments inflate. | no presence at a time | R1 + R2: `find("car", at=T)` → counts by `still`/`moving`/`unknown` |

**Tally:** Yes 5 (A2 and A3 on short missions, E1, J1, J3), Partly 18, No 17. Of the 11 categories in the brief, only belief over
record time is well served; distances over time, events, properties and counting have no working question.

---

## 2. Capability matrix

| Capability | In code today | Where | What STORE/DESIGN say |
|---|---|---|---|
| World time on evidence | Yes: photos only (`loci.clock` on evidence, less device offset) | `frames.py:110-123`, `vocabulary.py:230-231` | same |
| World time on claims (`valid_from/valid_to`) | Stored, validated (`place.py:262-265`), **never read** | `beliefs.py:24-25`; no other reader | STORE §7: "answers 'where was the car at 10:02:03?'" (`STORE.md:204`) |
| Thing positions indexed by world time | Discrete only: each sighting has its photo's time | `things.py:188-189` | – |
| Position at an arbitrary time (interpolation) | **No** | – | "Trajectories record how to fill between samples (step, linear or a motion model)" (`STORE.md:217`) |
| Robot pose at an arbitrary time | **No**: photos only; the robot is not a subject | `path.py:22-65` | – |
| Any query with a world time | `velocity(at=)` only (picks the bracketing pair, else the nearest pair without saying so) | `entities.py:80-90` | DESIGN example `velocity("car-3", at="10:02:03")` (`DESIGN.md:139`) would be refused: no zone (`stamps.py:43-44`) |
| Any query with a window | `camera_path(since, until, last_s)`, `changes(since, until)` | `queries.py:189-190, 207-208` | – |
| Unknown arguments refused | **No**: silently ignored | `queries.py:103-143` | "answers 'unknown' with what would fix it rather than guessing" (`queries.py:1-4`) |
| Distance at a time / over a window | **No** | `measure.py:326-348` uses `locate` = now | STORE §5: "velocity at a time … changes in a window" as queries |
| Motion class | One per thing for life: static / moved / moving; depends on observation span (a slow car watched 20 min is `moved`, 5 min `moving` **[run]**) | `things.py:325-351` (span rule `348-350`) | "static, semi-static (a parked car), dynamic" (`STORE.md:157, 214`) |
| Motion model | Tracker predicts from the last two sightings; nothing exposed | `things.py:210-215, 241-247` | "With three or more sightings, fit and test a motion model" (`STORE.md:224`) |
| Identity hypotheses | p per considered pair; shown only in 0.2–0.8 | `things.py:285`, `entities.py:57-65` | "Hypotheses are first-class" (`STORE.md` §8) |
| Identity across long gaps | Position-only, 5 m relocation spread for every kind | `things.py:38, 239-240` | "motion plausibility (could it have got there in that time, given its class's plausible speed)" (§8) |
| `same_as` from agents | Only on the tracker's exact sighting pair | `things.py:203-208, 299-306` | "Trusted `loci.same_as` claims … outweigh geometry either way" (`things.py:8`) |
| Handle lineage | Aliases via `setdefault`, no explanation | `things.py:160-163` | "old handles redirect with an explanation" (`STORE.md:247`) |
| Presence / absence | Absence only through a depth map seeing past the spot | `entities.py:169-197` | "persistence probability … updated by sightings and by evidence of absence" (`STORE.md:228`): **not built** |
| Non-position properties over time | Stored as claims; no series, no world time for per-sighting claims | `trust.py:40-49` collapses | "change events" (`STORE.md:158`): not built |
| Events / intervals as answers | **No** answer type is an interval; everything is a list of photos, legs or sightings | `path.py:78-97`, `entities.py:147-166` | – |
| Bitemporal (as-known-at × at-time) | Record axis only | `queries.py:69-82` | "Two clocks on every claim" (`STORE.md:203`) |
| Beliefs cached | **No**: every query re-resolves the whole store; 0.23 s at 150 photos, 2.0 s at 600 **[run]** | `queries.py:106` | "cached and updated incrementally" (`STORE.md:165`) |

---

## 3. Representation limits (why the gaps exist)

1. **Time lives only on photos.** `loci.clock` and `loci.pose` are about evidence only (`vocabulary.py:230-237`); a thing's
   time is its photo's. `valid_from/valid_to` exist on every claim but nothing reads them, and `Trust.usable` keeps one
   claim per (producer family, subject, attribute, related subject) (`trust.py:47`), so a producer that states a series
   about one subject (a `loci.position` per frame on a named thing, a door state on an entity handle) keeps only its
   latest. Any world-time feature must first make valid time part of that key.
2. **A thing is a bag of sightings with one lifetime label.** `locate` answers "latest sighting" for anything not static
   and "all combined" otherwise (`things.py:366-383`); `motion` is one word for the thing's whole history
   (`things.py:325-351`). There is no representation of *when* it was still or moving, so every query that goes through
   `locate` (`at`, `measure`, `between`, `near`, `shapes.gap`) is implicitly "now". `shapes.surface` fuses depth from
   every sighting regardless of time (`shapes.py:137-157`): a moving thing's size and closest points smear along its
   path wherever depth did not see through the old positions.
3. **The label is both the kind and the association key.** Kind is an exact slug lookup (`things.py:78-85`) and different
   labels never join (`things.py:221-223`). Any adjective ("red car", "parked car", "open door") silently turns a car into
   furniture or splits a thing. botyard's feed writes `"<colour> <class>"` (`memory.py:192`), so the live robot path is
   exposed today; loci's tests and e2e detector use bare nouns, which is why this is untested.
4. **Identity is a hard assignment with two fixed densities.** A sighting joins a track at p ≥ 0.5 against a constant
   `NEW_THING_DENSITY = 5e-6 /m³` (`things.py:39, 281, 287`), with a kind-independent 5 m relocation spread after 10
   minutes (`things.py:38-40, 239-240`). Result: p near 1 or near 0 across gaps, so the "hypotheses are first-class"
   promise is kept only for crossings seconds apart (the street test). `same_as` is keyed on sighting pairs the tracker
   happens to weigh (`things.py:301`).
5. **Absence needs depth.** `_seen_absent` projects the spot into the photo and then requires a depth reading
   (`entities.py:182-188`). There is no claim that says "a detector examined this photo for cars and reported none here",
   so a ranging-only robot can never learn that something left.
6. **The robot is not a subject.** Its path is the set of photo cameras; there is no handle for "me" to measure a thing
   against over time (C3).
7. **Answers are unbounded lists, finished numbers last.** `entities` lists every photo per thing (`entities.py:29`),
   `trajectory` every sighting and leg, `near` every photo, `changes` every looked photo, and `camera_path` puts totals
   after the lists (`path.py:51-54`). At 600 photos (20 minutes at 2 s): `entities` 52 KB (the MCP cut removes
   `open_identity_questions`), `camera_path` 142 KB (cut removes `total_m` and `from_start_m`), `changes` 70 KB
   **[run]**; the cut is at 40,000 characters and keeps the head (`mcp_server.py:26, 91-95`). This violates the
   "answers hold the finished number" lesson on exactly the long missions loci is for.
8. **Norms of noisy vectors are reported by their sampled median** in `velocity` (`entities.py:122-123`), `changes`'
   displacement (`entities.py:258`) and unjoined path legs (`path.py:137-138`); `measure` already fixed this
   (`measure.py:334-338`). Zero speed is never inside the interval.
9. **Queries accept anything.** `run` reads the kwargs each op needs and ignores the rest (`queries.py:103-143`); once
   some ops take `at=`, agents will pass it to others and get silent "now" answers (already true today, **[run]**).

---

## 4. The gaps that matter most, ranked

Ranking: how many bank questions it unlocks × how wrong today's answer is × how much it follows from what loci already
has. Each is checked against loci's rules (future-proof, simple, elegant; nothing derived written; token-cheap answers
holding the finished number).

### R1. A thing's state at a time, and a time argument on the "now" queries (unlocks A1, A5, B1, B7, C1, C4, F4, J2, K1)

**What.** One resolver function in `things.py`/`entities.py`, `state(subject, t) -> Location | Unknown`, used by
`at`, `measure`, `between`, `find`/`entities` when they are given `at=`:

- Between two sightings of one **still** episode (R2): the episode's combined position (step interpolation, MF-JSON
  "Step", OpenUSD "held"). Between two sightings of one **moving** episode no further apart than a gap limit: linear
  interpolation (MF-JSON/MEOS "Linear"), with a covariance that grows in the middle of the gap (the manoeuvre term the
  tracker already uses, `MANOEUVRE_MPS × dt`, `things.py:34, 244`).
- Before the first sighting, after the last, or across an `unseen` episode: **unknown**, with the bracketing sightings
  ("last seen 10:00:58 at …, next seen 10:11:00 at …; not watched in between"). This is MF-JSON's "Discrete" and
  MobilityDB's `valueAtTimestamp` returning NULL outside the definition time, not Rerun's latest-at (which holds the last
  value forever, [Rerun latest-at](https://rerun.io/docs/concepts/latest-at)); latest-at is right only inside a still
  episode.
- Every answer says which rule it used (`"how": "moving, linear between sightings at 10:00:28 and 10:00:30"`).
- The robot: a reserved subject `self` (the store is one robot's, `docs/robots.md`) whose state at `t` is the body
  path interpolated the same way from photo poses (`frames.body`), with heading when the island is oriented. `self`
  then works everywhere a thing does: `measure("self", car, at=…)`.

Queries: `at(subject, at=)`, `measure(a, b, at=)`, `between(a, b, at=)`, `find(text, at=)`. `at=` composes with
`as_known_at` (J2: bitemporal, XTDB-style). Size: medium (≈150 lines; `locate` gains a time parameter).

Example after the change (numbers from the audit scene with label "car"):

```
query("measure", "car-522e", "gate-743b", at="2026-09-24T10:00:30Z")
→ {"a": "car-522e", "b": "gate-743b", "at": "2026-09-24T10:00:30Z", "distance_m": 20.6, "interval_m": [18.9, 22.4],
   "how": ["car-522e: moving; sighted at 10:00:30", "gate-743b: still; 37 sightings combined"]}
query("at", "car-522e", at="2026-09-24T10:05:00Z")
→ {"subject": "car-522e", "unknown": "not watched between 10:00:58 and 10:11:00",
   "last_seen": {"time": "10:00:58Z", "at_m": [120.0, 5.0, -10.0]}, "next_seen": {"time": "10:11:00Z", "at_m": [120.3, 5.1, -10.0]},
   "note": "seen in the same place on both sides (0.3 m apart)", "fix": ["a photo of it in that window"]}
```

Rules: future-proof (pure function of claims; better trackers improve it), simple (one function, one argument name
already used by `velocity`), elegant (every "now" query becomes "at t" with the same code). Nothing stored.

### R2. Episodes: still / moving / unseen intervals per thing (unlocks B3, B4, B5, B6 top speed, E2, E3, I2, K1)

**What.** Segment each thing's time-ordered sightings into episodes, using the tests loci already has: consecutive
sightings whose displacement clears noise and `MOVED_MIN_M` are moving (`things.py:337-345`, Khronos's rule); runs that
are one place by the chi-square test are still (`things.py:130-137`); a gap longer than a few frame periods, or than
`MOVING_WINDOW_S`, is `unseen`. This is stop detection with a diameter and a minimum duration
([MovingPandas `TrajectoryStopDetector.get_stop_time_ranges(max_diameter, min_duration)`](https://movingpandas.readthedocs.io/en/main/api/trajectorystopdetector.html)).
`trajectory(thing)` returns the episodes instead of every leg, each with `from`, `to` (times, with the bracketing
uncertainty of the frame period), `at_m` (still), `distance_m`, `average_mps` with interval and `max_leg_mps` (moving).
`motion` becomes the current episode's kind (fixes the "moved" vs "moving" span artefact, `things.py:348-350`), and
`locate` uses the latest still episode's combined position (fixes the parked-after-driving average without the
chi-square fallback). `changes` becomes these episodes' boundaries inside the window, time-ordered: started moving,
stopped, first seen, last seen, gone. Size: medium.

```
query("trajectory", "car-522e")
→ {"thing": "car-522e", "episodes": [
    {"still",  "from": "10:00:00", "to": "10:00:20±2s", "at_m": [20.0, 5.0, -10.0], "seconds": 20},
    {"moving", "from": "10:00:20±2s", "to": "10:00:40±2s", "distance_m": 100.0, "interval_m": [97, 103], "average_mps": 5.0, "max_leg_mps": 5.0},
    {"still",  "from": "10:00:40±2s", "to": "10:00:58", "at_m": [120.0, 5.0, -10.0]},
    {"unseen", "from": "10:00:58", "to": "10:11:00"},
    {"still",  "from": "10:11:00", "to": "10:11:10", "at_m": [120.3, 5.1, -10.0], "same_thing_p": 0.9}]}
```

Rules: pass. It replaces a concept (lifetime motion class) rather than adding one, and it shrinks answers.

### R3. Window answers as intervals: closest approach and "within" (unlocks C2, C3, H1, I1, A4)

**What.** `measure(a, b, since=, until=, within_m=)`: evaluated at the union of both subjects' sample times (sightings
and, for `self`, photos) through R1's `state`, answering `start`, `end`, `closest {distance_m, interval_m, at}` and,
with `within_m`, the intervals when the 95% interval says within / maybe / not. This is MobilityDB's
`nearestApproachDistance`/`nearestApproachInstant` and `getTime(tdwithin(a, b, d))` returning a set of periods
([BerlinMOD queries](https://docs.mobilitydb.com/MobilityDB-BerlinMOD/master/ch01s05.html)); SECONDO has the same idea as
a distance that is itself a moving real. "Entered the car park and left" is `within_m` against a named point or thing,
so zones need no new subject kind. `near` gets the same interval treatment: consecutive photos within the radius become
one visit `{from, to, closest_m, at}`, the current visit reported apart (A4). Size: small once R1 exists.

```
query("measure", "self", "car-522e", since="10:00:00Z", until="10:01:00Z", within_m=15)
→ {"closest": {"distance_m": 10.2, "interval_m": [8.9, 11.6], "at": "10:00:52Z"},
   "within": [{"from": "10:00:46Z", "to": "10:00:58Z", "sure": true}],
   "sampled": "at every photo (2 s); linear between"}
```

Rules: pass (a window is the argument `camera_path` and `changes` already take; the answer is a handful of intervals,
cheaper than today's lists).

### R4. Identity across gaps that says how sure it is and what would settle it (unlocks D1-D5, F4, K1)

Three changes, all in `things.py`, plus one query:

- **Kind-aware reach.** After a gap, a thing that moves itself could be anywhere within `speed × dt` of where it was;
  use that (capped at the store's extent) for the "went elsewhere" spread instead of `RELOCATED_M = 5` for every kind
  (`things.py:38, 239-240`). Then an 8 m or 30 m re-sighting is neither p 0.0005 nor p 1, but a real hypothesis.
- **A lookalike base rate from the store itself.** Replace the constant `NEW_THING_DENSITY` for a kind with one scaled by
  how many distinct things of that kind the store has seen near there (a car park with 12 cars makes "a different car
  in the same bay" likely). Position alone should then rarely give p > 0.9 across a 10-minute gap for a car; an
  embedding (`loci.sighting.embedding`, `things.py:250-252`) is what should.
- **Surface every geometry-only long-gap join** as an open identity question, whatever its p, and add
  `same(a, b)` (two things or sightings) → `{"p": 0.62, "for": ["same place 0.3 m", "same label"], "against": ["10 min
  unwatched", "12 cars seen within 50 m"], "settle": ["view(kind='photo') of both crops", "an embedding add-on",
  "claim loci.same_as <a> {'other': <b>}"]}`. This is §8's "hypotheses are first-class" made queryable.

Size: medium. Rules: pass; it answers Dan's own example ("is the car we saw 10 minutes ago the same car") honestly for
the first time. The swap/base-rate model is a proposal: test it on botyard's recall trial with a second car of the
same colour before adopting.

### R5. Absence without depth: "a detector looked here" (unlocks F1, F2, F3, K1 honesty)

**What.** One observation attribute on a photo, e.g. `loci.looked {for: ["car", …] | "*", within_m?}` with `p` = the
detector's recall: "this detector examined this photo for these kinds out to this range; what it did not sight, it did
not see". `_seen_absent` (`entities.py:169-197`) then returns `"not detected"` (weight 1 − p) when the spot projects
inside the frame, within range, and no sighting of that kind is near it, without a depth map; depth, when present,
still decides hidden vs absent. `changes` and R2's episodes gain a departure window: last seen present at t1, first
looked-and-absent at t2 ("left between 10:01:02 and 10:11:00"). This is the persistence-filter update STORE §7 promises
(`STORE.md:228`), fed by absence evidence that ranging robots can actually produce. The robot's software writes it with
each frame (botyard's feed knows its detector ran). Size: small-medium.

Rules: future-proof (any detector, any sensor), simple (one attribute, as a sighting is one), elegant (absence is an
observation, stated by whoever looked).

### R6. Properties over time (unlocks G1-G3)

**What.** Treat any attribute claimed on a thing's sightings (or on its handle with `valid_from/valid_to`) as a
step-interpolated series (MF-JSON `temporalProperties`, "Step"; Rerun's latest-at is exactly right here, inside the
sampled span): `trajectory(thing)` adds `properties: {"robot.state": [{"value": {"open": true}, "from": "10:00:00", "to":
"10:00:28"}, {"value": {"open": false}, "from": "10:00:30", "to": "10:01:00", "changed_between": ["10:00:28", "10:00:30"]}]}`
and `state(thing, t)` returns the values in force at t. Two enabling fixes: `Trust.usable` keys on `valid_from` too, so a
series is not collapsed to its latest (`trust.py:47`, QW10); `robots.md` says the label is the kind noun and states or
colours are attributes on the sighting. Size: small-medium. Rules: pass; it finally gives `valid_from/valid_to` a reader.

### R7. Answers that survive long missions (protects A2, A3, D2, F3 and every list above)

Summary-first key order, caps on per-photo lists (count, first, last, and "narrow with since/until"), and evidence as
counts. See QW7, QW8. Size: small. Without it, R1-R6's finished numbers get cut on the missions loci exists for.

---

## 5. Quick wins (each well under a day; most a few lines)

| # | Change | Where | Fixes |
|---|---|---|---|
| QW1 | Refuse unknown keyword arguments per op, `allowed` = the op's signature from `CATALOGUE`. | `queries.py:103-143` | silent "now" answers to `at(…, at=)`, `measure(…, at=)` **[run]** |
| QW2 | Kind from the label's words, rightmost known noun first ("red car" → car); docs: labels are kind nouns. Add a botyard-style label to `test_things.py`. | `things.py:78-85`; `docs/robots.md` | one car shredded into 10 things; motion model off (B8) **[run]** |
| QW3 | Speed and displacement as `measure` reports distance: the norm of the best estimates, interval widened to contain it, and 0 as the lower bound when the displacement is within noise. | `entities.py:122-125, 258`; `path.py:137-141` | parked car at 1.14 m/s (0.34–2.31) **[run]** |
| QW4 | `changes`' displacement from the last sighting before `since` (or the latest still episode), not all pre-window sightings combined. | `entities.py:246-252` | "moved 59 m" for a parked car; 92 m for a 50 m move **[run]** |
| QW5 | `at` on a thing placed by its latest sighting adds `seen_at` and `age_s`; `velocity.between` adds the two times; trajectory legs add `from_time`/`to_time`. | `measure.py:413-430`, `things.py:374-377`, `entities.py:125-126, 164` | stale positions presented as current (B2) |
| QW6 | Trajectory points in `at_m` (camera_path's axes), not the island's raw `position_m`. | `entities.py:153` | the "one frame for every position" lesson (FINDINGS) |
| QW7 | `summary`: add `first_seen`, drop the per-thing `photos` list (keep a count); `changes` evidence as counts `{looked, absent, hidden, no_depth}` plus the deciding photo. | `entities.py:28-30, 212, 233-239` | 52 KB `entities`, 70 KB `changes` at 600 photos **[run]** |
| QW8 | `camera_path`: totals, `from_start_m`, `seconds`, `average_mps` first; list at most N photos unless the window is narrowed. | `path.py:51-65` | `total_m` cut off at 600 photos **[run]** |
| QW9 | `loci.same_as` on entity handles or names: expand to the two things' sightings from a first tracking pass (as `landmarks` does a second pass), so it applies to the pair the tracker weighs; refuse subjects that are neither sightings nor things. | `things.py:203-208, 299-306`, `vocabulary.py:217-218` | agent's same/different judgement silently ignored (D5) **[run]** |
| QW10 | `Trust.usable` key includes `valid_from`: claims about different world times are not alternatives. | `trust.py:47` | series collapsed to latest (G1) |
| QW11 | `near`: consecutive photos within the radius become one visit `{from, to, closest_m, at}`; the current visit separate. | `path.py:78-97` | 28 rows for two visits **[run]** |
| QW12 | `velocity(at=)` says when `at` is outside the sighted span and which pair it used instead. | `entities.py:89` | silent substitution |

---

## 6. Things not to do (from this audit's angle)

- **Do not store** episodes, interpolated tracks, distances or visits; all are cheap to recompute from claims, and
  STORE §12 already decided this. Cache resolved beliefs by last `recorded_at` instead if latency matters (2 s per query at
  600 photos today, `queries.py:106`).
- **Do not make latest-at the default** for things. It is right for still episodes and step properties, and dishonest
  for a car across an unwatched gap.
- **Do not add polynomial or spline interpolation** (MF-JSON "Quadratic"/"Cubic"): sightings seconds apart with metre
  noise cannot support it; linear within a moving episode plus a growing interval is the honest limit.
- **Do not add zones, regions or an event store as new concepts**: `within_m` against a named thing or point gives
  entered/left intervals; episodes give start/stop events.
- **Do not expose a query language** (SQL, Prolog, Cypher) to agents; parameterised ops only (STORE §10).
- **Do not import MobilityDB/MEOS/SECONDO** into the core: PyMEOS is Linux-only (RESEARCH §8), and loci needs only a
  handful of their operators over short NumPy series.

## 7. Open questions

1. `self`: is a reserved subject the right handle for the robot, or should `device:<handle>` (already a subject form)
   stand for the body when mounts are known? `self` is simpler for agents; `device:` avoids a new reserved word.
2. Relative times: agents think "10 minutes ago". `camera_path` already takes `last_s`; should `at=` accept a negative
   number of seconds before the latest photo? Zone-less clock times stay refused (`stamps.py:43-44`).
3. Pose streams faster than photos (IMU/odometry at 10 Hz, frames at 0.5 Hz): today each pose needs evidence of its own
   (`vocabulary.py:230-237`). Is photo-rate enough for "where was I at 10:05"? Probably, with R1's interpolation.
4. The swap/base-rate identity model (R4) is untested; its constants need botyard runs with lookalike cars.
5. The robot's own tracker (track IDs from a real MOT) could feed identity directly as `same_as` between consecutive
   sightings; worth documenting in `robots.md` once QW9 lands.
6. Every query re-resolves everything (0.23 s at 150 photos, 2.0 s at 600 **[run]**): acceptable now; an hour-long
   mission will need the cache STORE §5 describes.

## Appendix: runs behind the **[run]** marks

- `scene.py` + `ask.py`: drone on navigation poses (metric `nav` frame), a photo every 2 s; a car parked at x=20 until
  10:00:20, drives east at 5 m/s to x=120 by 10:00:40, parks; a gate; a 10-minute gap; back at 10:11 with the car in the
  same bay and a second car of the same label at (60, −5). Ranged detections (`loci.position` in `nav`), no depth.
  Label "car": one moving car (37 sightings), second car separate, `velocity` at 10:00:05 (parked) 1.141 m/s
  (0.342–2.306), `changes(since=10:10)` moved 59.2 m, `changes(since=10:00:30)` moved 92.0 m (truth 50). Label "red car":
  10 red-car things, second red car joined to a drive fragment and "moved 10.6 m". `at(…, at=)` and `measure(…, at=)`
  returned the current answer.
- `gap.py`: one car, three sightings, then three more 10 minutes later d metres away: d = 0.5 → one thing, gap-join p
  0.999; 3 → 0.996; 8 → two things, p 0.0005; 30 → p 1e-6; open identity questions 0 in every case. `same_as` on entity
  handles: no effect; on (old last, new last) sightings: no effect; on (old last, new first): merged.
- `scale.py`: 150 and 600 photos (5 and 20 minutes at 2 s), four things. 600 photos: `entities` 51.8 KB (MCP cut drops
  `open_identity_questions`), `camera_path` 142 KB (cut drops `total_m`, `from_start_m`), `changes` 70 KB; query 2.0 s;
  the circling car is `moved`, not `moving`. `near(<latest photo>, 5)`: 28 rows for two visits.
- Properties: 37 per-sighting `robot.state` claims come back from `claims(attribute=)` with `valid_from: null` and no
  photo time.
