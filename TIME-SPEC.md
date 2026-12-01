# Time spec: state at a time, absence, identity across gaps, changing properties

Status: **specified 24 September 2026, reviewed twice, not built.** This is the build spec for the recommendations in
[PRIOR-ART.md](PRIOR-ART.md), which says *why*. This document says *what*, exactly: data, algorithms, constants,
signatures, answer shapes, errors, tests and acceptance for each step. Code references are to HEAD `1185daf`. Findings
W1–W13 are PRIOR-ART.md §2.

The second review ([REVIEW-TIME-SPEC.md](REVIEW-TIME-SPEC.md)) measured the spec against loci's purpose: best-effort
answers with honest doubt. It simplified the spec as a result:
- four states instead of nine;
- windows evaluated at the subjects' own times;
- looks with three outcomes;
- identity that settles only the easy cases.

What it set aside is listed in §14, each with the measured failure that would bring it back.

Read first: STORE.md (the layers and §12 decisions), AGENTS.md (rules), PRIOR-ART.md §4–§10.

---

## 0. Ground rules for every step

1. **Best effort.** Inputs are fuzzy. At the floor there is one cheap camera, and an LLM that names what it sees.
   - Every answer carries its doubt, says when its data is from, and says what would settle it.
   - The store settles the easy questions: a thing watched continuously, a join that would need an impossible speed, a
     thing seen again in its own spot.
   - It leaves the hard ones as open questions, for the agent or a better producer to settle with a claim. The same car
     after an unwatched gap is one of these.
   - More data improves answers through more claims on the same code path, never through special cases.
   - Anything more precise waits for a measured failure at some rung (§14).
2. **Nothing derived is written.** Episodes, fills, looks, presence, identity p and properties are recomputed from claims
   on every resolve. The record changes only through:
   - new vocabulary (`loci.searched`, `loci.kind`);
   - a new subject form (`robot`).
3. **One owner per concept.** New modules, each under 450 lines (`tests/test_architecture.py` enforces < 500):

   | Module | Owns | Step |
   | --- | --- | --- |
   | `answers.py` | answer conventions: time text, the placement block, `radius95`, unknown shapes, caps, argument signatures | T0 |
   | `kinds.py` | `_slug`, kind nouns, the kind table, the label factor, label votes, reading `loci.kind` declarations | T0 (nouns), T1 (table, `Kinds`), T4 (factor, votes) |
   | `upkeep.py` | `islands`, `unknowns`, `diff`, `agenda`, moved out of `queries.py` to make room | T0 |
   | `identity.py` | expanding claims on entity handles (T0); the prism, place-blind pairs after vacated places, `same`, `same_as` plausibility, gap joins (T4) | T0, T4 |
   | `timeline.py` | instants, episodes, `state(subject, t)`, the robot's timeline, a thing's properties at a time | T1, T5 |
   | `series.py` | a distance between two subjects over a window | T2 |
   | `looks.py` | looks, watches, vacated places, presence, `changes` | T3 |

   - **Where the other pieces live.**
     - A claim's world time, and the claims in force at a world time, go in `beliefs.py` beside `Known.in_force` (T1).
       Photo capture times are passed in as a plain dict, so the record layer stays standard library only.
     - New vocabulary (`loci.searched`, `loci.kind`) is defined in `vocabulary.py`.
   - **Import direction** at module level: `kinds` ← `things` ← `timeline` ← `looks` ← `identity`, and `series` ←
     `timeline`.
     - `Things.__init__` reaches `identity` through an import at call time.
     - `timeline` never imports `looks`. After T3, `Beliefs.timeline(subject)` attaches `looks.presence(…)` to the
       timeline as data, and `state` reads it.
4. **Each step ships with:**
   - model-free unit tests;
   - an e2e scenario whose oracle passes first (`e2e/oracle.py`), at the ladder rungs §9.0 names for the step;
   - the reference regenerated (`uv run loci describe --markdown > docs/reference.md`);
   - `CATALOGUE` text updated;
   - a FINDINGS.md log entry;
   - its decisions moved into STORE.md §12.

   `uv run pytest -q` and `uv run ruff check src tests e2e` stay green.
5. **Determinism.** Every Monte Carlo draw uses `measure._rng(…)`, seeded by the query's seed. Resolvers, which run once
   per record time and are cached, seed by stable names instead (e.g. `_rng("reach", a, b)`).
6. **Order.** T0 → L → T1 (with the cache) → T2 → T3 → T4 → T5.
   - **L** is layer A's ladder (§9.0, TESTING.md plan 0): the e2e feed writing each rung, and the scripted agent. It also
     measures `fast_car` and an unwatched `lookalike` against today's code before T4 changes the tracker.
   - T4's tracker changes ship only when §9.0's planted identity checks pass.
   - Fields that need a later step are marked with that step.
7. **loci stands alone.** Every gate runs on loci's own tests and e2e scenes, with no botyard installed (§9.0). botyard
   is a test bed whose results are integration evidence, and its feed changes are botyard pull requests.

---

## 1. Terms

| Term | Meaning |
| --- | --- |
| world time `t` | When something was true: float Unix seconds inside loci, ISO text in answers. |
| record time | When the store learned it (`recorded_at`, `as_known_at`). |
| store now | The latest photo capture time in the store (`Frames.now = max(frames.times)`), and the default `at`. None when no photo has a capture time. |
| instant | One timed observation of a subject: `(t, t_sigma, island, point, cov, photo, source)`. `point` and `cov` are None when the sighting has no place (§4.1). |
| episode | A maximal run of a subject's placed instants in one island that is `still` or `moving`. |
| gap | Time between two instants that no fill may cross. The subject is `unseen` there. |
| state | What `state(subject, t)` returns: `placed`, `last seen`, `gone` or `unknown` (§4.3). |
| look | What one photo says about a place: present, absent (with a miss chance) or none (§6.2). |
| watch | A run of photos in which a place is in view, broken by a pause longer than `LOOK_AGAIN_S` (§6.3). |
| visit | A run of the robot's photos within `radius_m` of a subject: where the robot was (§4.4.3). |
| vacated | A place with enough evidence of absence after the thing's last confirmation (§6.3). |
| kind | The noun that says what sort of thing something is (`car`), taken from its label (§3.2). |
| `radius95(cov, k)` | The radius holding 95% of a k-dimensional Gaussian: `c_k · sqrt(trace(cov_k) / k)` in metres, with `c_3` = 2.80 and `c_2` = 2.45 (top-down). Exact for isotropic doubt. Used for every `within_m` and every doubt bound. |

---

## 2. Answer conventions (all steps; `answers.py`)

### 2.1 Times

- **In answers.** `answers.when(seconds)` returns `"2026-09-24T10:00:30.123Z"`: UTC, three decimals, today's
  `entities._when`.
- **Time arguments** (`at`, `since`, `until`) are tried in this order:
  1. a photo, given as an evidence ID or a name standing for one: its capture time, `frames.times[photo][0]`;
  2. anything `stamps.parse` accepts: an ISO string with a zone, Unix seconds, or an aware datetime.
- **Time errors.**
  - A photo without a capture time: `LociError("invalid_time", "<photo> has no capture time", where=<arg>,
    allowed=["loci.clock on the photo", *stamps.ALLOWED])`.
  - Any time argument in a store where no photo has a capture time: `LociError("invalid_time", "no photo in this place
    has a capture time", …)`.
  - `at` together with `since`/`until`: `LociError("invalid_value", "give at, or a window (since/until), not both", …)`.
- **Windows.** `last_s` stays: `since = store now − last_s`.

### 2.2 The placement block

Every answer that places a subject carries a placement block for each subject:

```
{"subject": "red-car", "at": "…10:05:00.000Z", "state": "placed", "seen_at": "…10:04:58.000Z", "age_s": 2.0,
 "at_m": [41.2, -3.0, 0.1], "within_m": 3.1, "axes": "forward, left, up of the robot at the first photo (m)",
 "from": "<first photo>", "how": "between sightings: straight line between 10:04:58 and 10:05:02"}
```

- `at`: the time the answer is for. When the caller gave none, it is store now.
- `state`: one of the four states in §4.3.
- `seen_at`: the latest instant at or before `at` that the answer rests on (after T3, also a look that confirmed it).
  `age_s = at − seen_at`.
- `at_m`, `axes`, `from`: from `measure.from_first` (the axes `camera_path` uses).
- `within_m`: `radius95(cov, 3)` in metres.
- `how`: the rule in words, starting with its basis: `seen`, `held`, `between sightings`, `untimed` or `series`.
- `unknown` and `gone` replace `at_m`/`within_m` with the fields in §2.3.

### 2.3 Unknown shapes

```
{"unknown": "<why, one sentence>", "fix": ["<evidence that would settle it>", …],
 "last_seen": {"at": …, "at_m": …, "photo": …}, "next_seen": {…}}      # last/next only when they exist
```

`gone` answers: `{"gone": "since …10:05:00 at the latest", "left_between": [t1, t2], "p_gone": 0.96, "by": "<the looks
that decided it>"}`.

### 2.4 Summary first, capped lists

- **Key order** in every answer dict: identifiers, then finished numbers and verdicts, then open questions, then lists.
- **Which ops cap.** Only ops that take `detail` cap their lists: `camera_path`, `entities`, `find`, `trajectory`,
  `changes`, `near`, and `measure` over a window.
- **How a capped list looks.** A list longer than its cap becomes the first `cap` items in its stated order, plus
  `"<key>_total": n` and `"<key>_cut": "narrow with since/until, or detail='full'"`.
- **Caps.** `LIST_CAP` = 20 and `PHOTO_CAP` = 40 (§3.5).
- **Unchanged ops.** `claims`, `evidence` and `history` stay uncapped.
- **Uncapped inside loci.** `agenda`, `views` and pins read the internal lists, never the capped answers.
- **`detail`** is `"concise"` (the default) or `"full"`. Any other value: `LociError("invalid_value", …,
  allowed=["concise", "full"])`.

### 2.5 Argument signatures

- **The one source.** `answers.SIGNATURES: dict[op, Signature(positional, keywords)]` is the only definition used by
  `queries.run` and `CATALOGUE`.
- **`run` refuses:**
  - a keyword the op does not take: `LociError("unknown_argument", f"{op} takes no argument {name!r}",
    where=f"{op}.{name}", allowed=[CATALOGUE[op]])`;
  - more positional arguments than it takes: `LociError("unknown_argument", f"{op} takes {k} arguments", where=op,
    allowed=[CATALOGUE[op]])`;
  - a value given both positionally and as a keyword: `LociError("invalid_value", …)`;
  - a numeric argument out of range (`radius_m`, `within_m`, `last_s`, `limit` must be > 0):
    `LociError("invalid_value", …)`.
- **Always accepted.** `as_known_at` is accepted by every op.

### 2.6 Identity conditions

Any answer that rests on a join with p < 0.95, or on a `last seen` place, carries `"identity_p"` and/or a `"condition"`,
following today's `velocity` pattern (`entities.py:124-129`):
- `"condition": "if <thing> is still where it was last seen at …"`;
- `"condition": "if <thing>'s sightings are one thing (p 0.62)"`.

---

## 3. T0: make today's answers honest

These are small fixes that add no new concepts. Target: about a day.

### 3.1 Refuse unknown arguments and attributes (W1)

- **Signatures.** `answers.SIGNATURES` covers every current op (`queries.CATALOGUE` keys) with today's arguments.
  `queries.run` checks them (§2.5) before resolving.
- **Unknown attributes.** `claims(attribute=)` with a name that is neither in `vocabulary.CORE` nor held by any claim in
  force raises `LociError("unknown_attribute", f"no claims of {name!r}", where="attribute", allowed=[f"{a} ({n})" for a,
  n in counts])`. `allowed` lists the attributes present with their counts, most common first, at most 30. A core
  attribute with no claims returns `[]`.
- **Tests.**
  - `at(x, at=…)` before T1 raises `unknown_argument`.
  - `claims(attribute="loci.sightin")` raises, with `loci.sighting (N)` in `allowed`.
  - Every op in `CATALOGUE` has a `SIGNATURES` entry (a test iterates them).

### 3.2 Kind from the label's head noun (W3)

- **`kinds.kind_of(label) -> str | None`.** `_slug` moves from `things.py` to `kinds.py`. `kind_of` slugs the label and
  tries its **head noun only**:
  1. its last two words joined (`traffic-light`);
  2. its last word;
  3. else None.

  It looks words up in the kind table (§11). For example:

  | Label | Kind |
  | --- | --- |
  | `"red car"` | `car` |
  | `"parked blue van"` | `van` |
  | `"open door"` | `door` |
  | `"bus stop"` | None |
  | `"car park"` | None |

- **Tracker.** `things._kind(label)` uses `kind_of`. Label comparisons in `things._same` and `things._likelihood` compare
  kinds when both labels have one, else slugs. T4 replaces the veto with a factor.
- **Entity.** `Entity` gains `kind: str | None`. `summary` shows `"label"` (the vote, as now) and `"kind"`.
- **`docs/robots.md`.** A sighting's `label` is a kind noun. Colour, state and other descriptions are extension
  attributes on the same region (`robot.colour`, `robot.state`); T5 reads them.
- **Test.** A drive of 20 sightings labelled `"red car"` is one entity with `motion` moving. Today it fails: 10
  entities.

### 3.3 Claims on entity handles take effect (W5; `identity.py`)

`loci.same_as`, `loci.label` and `loci.note` whose subject (or `other`) is `entity:<handle>` are kept as written and
**expanded at resolve time**. `Things.__init__` calls `identity.expand_handle_claims`. At rung 0, where Claude's
sightings often have no place, this is how identity gets settled at all (§9.0).

1. **First pass.** Run `_sightings`, then `_track` with explicit pairs from sighting-level `same_as` only. Build handles
   and aliases (`by_handle`) as today.
   - A handle's **anchor** is the sighting its hash came from: `_handle(label, s.subject)`, `things.py:70-71`.
   - An alias's anchor is the sighting it was made from.
2. **Expansion.** For each in-force, usable handle claim, using the first-pass entities:

   | Claim | Becomes |
   | --- | --- |
   | `same_as`, p ≥ `JOIN_P`, two different entities | The **boundary pair**: the pair (x in A, y in B) with the smallest positive time gap from x to y, where A is the entity whose first sighting is earlier. It is added to the explicit pairs with the claim's p. |
   | `same_as`, p < 0.2, two different entities | A **cannot-link** between A's and B's sighting sets. `_weight` returns 0 when a track holds a sighting of one set and a group holds one of the other. |
   | `same_as`, p < 0.2, two handles that resolve to one entity | A cannot-link between the two handles' **anchors** only. |
   | `label` | A label claim on every sighting region of the entity. It is held in memory only and weighted as the handle claim. |
   | `note` | Attached to the entity, where `find` reads it. |

3. **Second pass.** Run `_track` again with the expanded pairs and cannot-links, and build entities from it. Then add
   every first-pass handle and alias to `by_handle` with `setdefault`, so a handle the agent already saw keeps resolving
   after a relabel. T4 adds its place-blind pairs to this same pass (§7.4).
4. **Orphans.** A handle claim whose handle resolves to nothing in the first pass is an orphan. `agenda` lists it as
   `{"kind": "orphan", "question": "claim <id> names <handle>, which no thing has now", "resolve": "retract it and claim
   on a current handle"}`.

- **Write time.** For these three attributes, `place.claim` on an `entity:` subject resolves beliefs and refuses a handle
  that does not resolve: `LociError("unknown_subject", …, allowed=<current handles, at most 20>)`.
- **Docs.** `docs/conventions.md` and steps 2 and 6 of the MCP `INSTRUCTIONS` say claims on handles are fine.
- **Tests** (the openusd.md §3.2 probes):
  - two cars seen 10 min apart, plus `same_as(entity:A, other=entity:B, p=0.99)` → one thing;
  - `same_as(entity:A, other=entity:B, p=0)` where A and B are two handles of one joined thing → two things;
  - `loci.label "car"` on `entity:red-car-…` changes its label, and the old handle still resolves;
  - a claim on a stale handle appears in `agenda`.

### 3.4 Speed and displacement from the best estimate (W6, W7)

- **`velocity`.**
  - `speed_mps = |mean(Δp)| · scale / Δt`. The interval comes from the samples, widened to contain the best estimate
    (the rule at `measure.py:334-338`).
  - When the displacement's Mahalanobis² against its covariance is below 7.81 (χ², 3 degrees of freedom, 95%), the
    interval's low end is 0 and the answer adds `"still": "the two sightings are within each other's doubt"`.
- **`changes._displacement`.** "Before" is the **last** placed sighting before `since`, not every pre-window sighting
  combined. T1 replaces it with the latest still episode.
- **`path._legs`.** For legs not joined by moves, and for `total_m`: the best-estimate distance, with the interval widened
  to contain it.
- **Tests.**
  - A parked car (identical positions, sigma 0.3 m): `speed_mps` < 0.05, and the interval's low end is 0.
  - The audit scene: `changes(since=10:10)` reports no move for the parked car, and `moved_m` ≈ 50 for the 50 m move.

### 3.5 Answers that survive long missions (W12)

- **`camera_path`.**
  - Key order: `from_start_m, total_m, total_interval_m, seconds, average_mps, photos_total, moves_set_aside,
    length_scales, photos, legs`.
  - `seconds` is the last photo's time minus the first's. `average_mps` is `total_m / seconds`, with an interval.
  - `photos`, in time order, keeps the first, the last, every `new_start`, and evenly spaced others up to `PHOTO_CAP`.
  - `legs` appears only with `detail="full"`, since the total already holds them.
- **`entities`.** `open_identity_questions` comes first, ordered by p closest to 0.5. Things are ordered by `last_seen`,
  newest first. Each thing's `photos` becomes `photos_total`, and it gains `first_seen`.
- **`changes`.** `evidence` lists become counts, `{"looked": n, "absent": n, "hidden": n, "no_depth": n,
  "present_not_detected": n}`, plus `"deciding_photo"`.
- **`trajectory`.** `points` are capped (first, last, and evenly spaced others) unless `detail="full"`.
- **Test.** On the audit's 600-photo scene (`loci-audit.md` appendix), every answer fits under `mcp_server.MAX_TEXT`,
  and `total_m`, `from_start_m` and `open_identity_questions` appear in the MCP text.

### 3.6 Times and ages on placed answers (W2, report half; W13)

- **`Frames.now`**: store now (§1).
- **`measure.position` (`at`) and `measure.measure`.**
  - They add `seen_at` and `age_s` for each entity operand. For a moving or moved thing that is its latest sighting; for
    a static one, the last sighting of the combined set.
  - When two operands' `seen_at` differ by more than `max(2 s, both time sigmas)`, they also add `"time_gap_s"` and
    `"condition": "the two positions are from times 599 s apart"`.
- **`velocity(at=)` outside the sighted span** adds `"outside": "at is after the last sighting (…); the last two
  sightings were used"`. T1 turns this into states.
- **`trajectory` positions** are given as `at_m` (via `from_first`), plus `island`. `position_m` is removed.
- **Test.** The rerun.md §3.1 probe (a car and a bus 599 s apart) gives `time_gap_s` ≈ 599 and a `condition`.

### 3.7 Pins

- `upkeep.unknowns` runs pinned queries through `queries.run`, not `measure.measure` (`queries.py:249-257`), so they see
  T1's states.
- A pin whose stored arguments now raise an error is listed by `agenda`: `{"kind": "pin", "question": "pinned <op>(…)
  fails: <error>", "resolve": "retract the pin and pin it again with allowed arguments"}`.

### 3.8 T0 acceptance

- Every W1, W3, W5, W6, W7, W12 and W13 probe, rebuilt as a test, passes. W2 carries its `time_gap_s`.
- Existing unit tests and e2e oracle tests pass after their expectations of changed shapes are updated (§12.2).

---

## 4. T1: the timeline (`timeline.py`, `kinds.py`, `beliefs.py`)

### 4.1 Instants

`timeline.instants(things, subject) -> Timeline`. The subjects:

| Subject | Instants | Otherwise |
| --- | --- | --- |
| entity with timed sightings | every timed sighting. A placed one carries its place; an **unplaced** one (no depth, range or position: typical at rung 0) carries None | untimed sightings are counted as `untimed_sightings` and left out |
| entity with no timed sighting | – | **untimed**: today's combined place (largest island) |
| `robot` | every timed photo in an island: the body centre `frames.body(island, photo)[1]` with cov `_iso(photo sigma)` | – |
| subject with `loci.position` claims that carry `valid_from` | none: a **step series** of the claims (§4.3) | untimed claims are fused as today, into an untimed place |
| a photo, a region or a named point that is not an entity | – | **untimed**: `measure.locate` as today (a photo is where its camera was) |

- **Unplaced instants** give times but never a place. They count for `seen_at`, `last_seen` and `next_seen`. They join no
  episode, and `trajectory` counts them (`unplaced_sightings`).
- **One moment, one instant.** For every subject, instants closer in time than `max(SAME_MOMENT_S, both t_sigma)` whose
  places agree within `noise` (§4.2) are merged with `things.combine`. This covers two cameras seeing one thing at the
  same moment, and same-photo duplicates.
- **Several islands.** A subject seen in two unjoined islands has one timeline per island.

### 4.2 Episodes

`timeline.episodes(instants, kind, things) -> list[Episode | Gap]` builds one list per island from the placed instants,
in time order. For each consecutive pair (a, b):

1. **Distance and noise.** `dt = b.t − a.t`, `Δ = b.point − a.point`, `d = |Δ| · scale` (metres). Retain both
   Locations and use `point_errors.relative_covariance`; a known shared camera contribution cannot become two
   independent errors in a later motion summary. For the robot, retain the fitted group's spread rule when one
   move group holds both photos, because consecutive dead-reckoned photos share most of their doubt.
2. **Step kind.** The step resolves a move when its displacement is outside the full 99.7% covariance ellipsoid
   and beyond `MOVED_MIN_M` when metres are known. Otherwise it is a stay. For kinds that never move
   (`Kinds.moves(kind) == "never"`) it is always `stay`. Retained observations also test accumulated displacement
   that overlapping adjacent observations cannot resolve (STORE §12); this never predicts a future position.
3. **Gap tests.** A gap replaces the step when:
   - it is a `stay` step with `dt > STILL_GAP_S`. Kinds that never move are exempt;
   - it is a `move` step and either:
     - `radius95` of the mid-gap fill covariance exceeds `R95_MAX` (the same endpoint, manoeuvre and self-mover
       turn contributions as §4.3, evaluated at `u = ½`); or
     - `d / dt > Kinds.max_speed(kind)`, giving `reason="too fast for one continuous move"`. This test is skipped when
       the max speed is None.

   The robot is tested like any mover. A long pause with no photos is a gap either way: a stay longer than
   `STILL_GAP_S`, or a move whose fill passes `R95_MAX`.
4. **Runs.**
   - Consecutive `stay` steps form a still episode. Consecutive `move` steps form a moving one.
   - The instant between a stay run and a move run belongs to both. For an entity's stop, the confirming incoming
     observation starts the still core and ends the moving run; earlier transition evidence remains the stop bound.
     The robot retains its existing shared-boundary rule.
   - An instant with gaps on both sides is a still episode of one instant (`single = True`).

`Episode = (kind: "still" | "moving", instants, island)`. Derived on demand:
- `start` and `end`: its first and last instant times.
- `span_s`: `end − start`.
- `at_most_s`: from the instant before it to the instant after it, or None at a gap.
- For still episodes, `place`: one source-preserving fusion owner. Independent explicitly posed observations with
  exact calibration average once per photo, retaining their translation and shared shape contributions. Fitted
  paths or unknown/shared calibration retain a representative observation; source-less positions keep their
  existing surest-observation floor (STORE §12).
- For moving episodes, `velocity`: from its last two instants, as the tracker estimates it.

`Entity.motion` becomes:
- `moving`: the last episode is moving;
- `moved`: there is a moving episode, or two still episodes at different places;
- `static`: otherwise.

**Last known place for resolvers.** `measure.locate(frames, subject, at=None)` gains `at`.
- **With `at=None`** it returns the subject's **last known place**, for resolvers, drawings and exports:
  - the latest still episode's `place`, else the last placed instant;
  - untimed subjects as today.

  These callers keep this: `frames.rescale` → `_scale_cues`, `landmarks.align`, `render`, `views`,
  `world`, `export`. `Things.locate(subject)` returns the same.
- **Room membership** uses current-world-time placement with presence attached. Past movement does not exclude
  furniture that has stopped; current movement or missing/gone placement excludes it.
- **With `at` given**, it returns `state(subject, at).location`. Queries always pass `at`, defaulting to store now (§4.4).
- **With no store now**, queries pass `at=None` and answer as today.

### 4.3 `state(subject, t) -> State`

`State = (subject, t, state, location: Location | None, seen_at, instant, last_seen, next_seen, episode, how, why,
condition)`. `state` is one of four:

- `placed`: a place with doubt for time t;
- `last seen`: an old place, not asserted as its place now;
- `gone`: evidence it left (T3);
- `unknown`: no place, with why and a fix.

For a subject with several islands, `state` uses the island whose latest instant at or before t is most recent, and adds
`"other_islands": n`.

| Where `t` falls | `state` | Location and fields |
| --- | --- | --- |
| within `SAME_MOMENT_S` of a placed instant | `placed` | still episode: its `place`; moving: the instant. `how` "seen: …" |
| within `SAME_MOMENT_S` of an unplaced instant only | `unknown` | `seen_at` = that instant. `why` "seen at … without a place (no depth, range or position for its sighting)". `fix` "a range on the sighting (loci.position in the photo's camera axes)" |
| inside a still episode | `placed` | its `place`. `how` "held: …" |
| inside a moving episode, between instants a and b | `placed` | `p = (1−u)·a + u·b`. Endpoint covariance is `(1−u)Σa + uΣb` for camera-backed observations, a conservative correlation bound; source-less endpoints keep `(1−u)²Σa + u²Σb`. Add `((MANOEUVRE_MPS·τ)² + (v·σt)²)/scale² · I` and, for self-movers, the accepted turn variance. Here `u = (t−ta)/(tb−ta)`, `τ = (t−ta)(tb−t)/(tb−ta)`, `v` is segment speed and `σt = hypot(σta, σtb)/2`. `how` "between sightings: …" |
| inside a gap | `unknown` | `last_seen`, `next_seen`; `"same_place_both_sides": true` when the two places are within `noise`; `moved_between: [ta, tb]` when both sides are still episodes at different places |
| before the first instant | `unknown` | `why` "not seen before <first>"; `next_seen` |
| after the last instant; kind never moves | `placed` | its `place`, with `age_s`. `how` "held: a kind that never moves" |
| after the last instant; last episode still, or only unplaced instants | `last seen` | its `place` when placed (else `"place": "unknown: …"`), with `condition = "if <thing> is still where it was last seen at …"`. T3 adds `confirmed_until`, `p_gone` and `gone` (§6.4) |
| after the last instant; last episode moving | `unknown` | `why` "moving when last seen"; `last_seen`; `"moving_when_last_seen": {"mps": …, "heading_deg": …}`; `"reach_m": max_speed × age` (left out when there is no max speed) |
| `robot`, after its last photo | `last seen` | its last body centre |
| a step series (timed `loci.position`) | `placed` while a claim is in force (§8.1's rule; an open claim counts, with `"open": "no end recorded"`); `unknown` before the first `valid_from`, and between one claim's `valid_to` and the next `valid_from` | the claim's place. `how` "series: …" |
| an untimed subject | `placed` | as today; `seen_at` null. `how` "untimed: …" |

- A `last seen` place carries its `condition`. `unknown` and `gone` are answered with the shapes in §2.3.
- **No prediction.** A thing moving when last seen gets no extrapolated place. Its last place, speed and heading are in
  the answer, for the agent to use (§14).
- **Horizons** implied by the defaults (§11): `R95_MAX` = 50 m and `MANOEUVRE_MPS` = 3 give fills that bridge up to
  about 24 s between sightings of a moving thing; with `A_TURN` = 3 m/s² (VISION-SPEC V10 row 2) added for kinds that
  move by themselves, about 9 s for those.

### 4.4 Queries in T1

`at` defaults to store now. Every placed subject goes through `state`.

| Signature | Answer |
| --- | --- |
| `at(subject, at=)` | Today's fields (`island`, `position_m_in_island`, `frame`, `enu_m`) plus the placement block (§2.2). The shapes in §2.3 when not placed. |
| `measure(a, b, at=)` | Today's answer, plus `at` and short placement blocks for `a` and `b` (`state`, `seen_at`, `age_s`) and any `condition`. `shapes.gap` (closest surfaces) uses only the sightings of the episode each thing is in at `t`; it is left out when either thing is not in an episode. |
| `between(a, b, at=)` | Candidates placed at `t`. Adds `"not_placed_at_t": n`. |
| `entities(at=, detail=)`, `find(text, at=, detail=)` | Each summary gains `"state_at": {"state", "episode", "at_m", "age_s"}`. A top-level `"counts": {kind: {"still": n, "moving": n, "last_seen": n, "unknown": n, "gone": n}}`, where still and moving split `placed` by the episode at `t` (untimed counts as still). |
| `trajectory(thing, since=, until=, detail=)` | §4.4.1 |
| `velocity(thing, at=)` | Inside a still episode: `speed_mps` 0.0 with interval `[0, v95]` (v95 from its noise over the episode) and `"still": "from … to …"`. Inside a moving episode: the bracketing pair, as today. Elsewhere: the shapes in §2.3, with the last episode's speed in `last_seen`. |
| `camera_path(device=, since=, until=, last_s=, detail=)` | T0's shape plus `stays` (§4.4.2). `within_m` becomes `radius95`. |
| `near(subject, radius_m=5, detail=)` | Visits (§4.4.3). |
| `claims(attribute=, subject=, at=, since=, until=, include_retracted=)` | §8.1 |

#### 4.4.1 `trajectory`

```
{"thing": "car-522e", "kind": "car", "motion": "moved", "now": <placement block at store now>,
 "episodes": [
   {"episode": "still", "from": "…10:00:00.000Z", "to": "…10:00:20.000Z", "seconds": 20.0, "at_most_s": 22.0,
    "at_m": [20.0, 5.0, -10.0], "within_m": 0.6, "sightings": 11},
   {"episode": "moving", "from": "…10:00:20.000Z", "to": "…10:00:42.000Z", "began_between": ["…10:00:20.000Z", "…10:00:22.000Z"],
    "ended_between": ["…10:00:38.000Z", "…10:00:42.000Z"], "distance_m": 100.0, "interval_m": [96.756, 101.293],
    "average_mps": 4.545, "interval_mps": [4.398, 4.604], "max_leg_mps": 5.0, "from_m": [20.0, 5.0, -10.0], "to_m": [120.0, 5.0, -10.0], "sightings": 12},
   {"episode": "still", "from": "…10:00:42.000Z", "to": "…10:00:58.000Z", "seconds": 16.0, "at_most_s": null,
    "at_m": [120.0, 5.0, -10.0], "within_m": 0.6, "sightings": 9},
   {"episode": "unseen", "from": "…10:00:58.000Z", "to": "…10:11:00.000Z", "seconds": 602.0, "same_place_both_sides": true},
   {"episode": "still", "from": "…10:11:00.000Z", "to": "…10:11:10.000Z", "seconds": 10.0, "at_most_s": null,
    "at_m": [120.3, 5.1, -10.0], "within_m": 0.6, "sightings": 6,
    "joined": {"p": 0.75, "rests_on": "place alone across 602 s unwatched"}}],
 "sightings_total": 36, "unplaced_sightings": 0, "untimed_sightings": 0}
```

- **Window.** `since`/`until` keep the episodes that overlap the window, cut to it.
- **Moving episodes.** `from` is the shared boundary sighting, where the thing was still. It started moving within
  `began_between`: that sighting and the next. `ended_between` retains the earlier transition evidence through
  the observation confirming the stop; it need not be the mirror of the start bracket.
- **Still episodes.** `seconds` is the observed span. `at_most_s` runs from the instant before the episode to the instant
  after it, or is null at a gap. The true stay lies in `[seconds, at_most_s]`.
- **`distance_m`**: the sum of the step distances between the episode's instants, sampled, as a best value plus an
  interval.
- **`sightings_total`** counts distinct sightings. Boundary instants belong to two episodes.
- **`joined`** appears on an episode that begins after a gap when the tracker's join across that gap had p < 0.95.
  `rests_on` is added in T4 (§7.6).
- **`points`** (every instant) appear only with `detail="full"`.

#### 4.4.2 `camera_path`

- **Stays.** The robot's still episodes that last at least `STAY_MIN_S`, as `{"from", "to", "seconds", "at_most_s",
  "at_m", "within_m"}`. A zero-shift move (`loci.motion` with `shift_m` [0,0,0]) counts as a `stay` step.
- **Photos.** T0's rule (first, last, every `new_start`, evenly spaced others up to `PHOTO_CAP`), plus each stay's first
  and last photo.

#### 4.4.3 `near`

```
{"subject": "e-…", "radius_m": 5, "visits_total": 2,
 "last_visit": {"from": "…09:51:10.000Z", "to": "…09:51:40.000Z", "seconds": 30.0, "photos": 16, "closest_m": 1.2,
                "closest_interval_m": [0.6, 1.9], "closest_photo": "e-…"},
 "current": {"from": "…10:02:00.000Z", "to": "…10:02:14.000Z", "photos": 8},
 "visits": [ …up to LIST_CAP, oldest first… ]}
```

- **A visit** is a run of consecutive robot photos in one island whose cameras are within `radius_m` of the subject
  (today's distance test), split at the robot's gaps (§4.2).
- **`current`** is the visit that holds the store's latest photo. It is listed apart.
- **Photos** are listed only with `detail="full"`.

A visit is where the robot *was*. What the robot *looked at* is a watch (§6.3). They answer different questions: "have I
been here before?" and "what changed since I last looked?".

### 4.5 The `robot` subject, photos as times, timed positions, kinds

- **The `robot` subject.**
  - `subjects.PATTERN` accepts `robot`, `kind("robot") == "robot"`, and `FORMS` adds
    `"robot (the robot whose store this is: its body)"`.
  - `Refs.subject` returns it as is.
  - Core attributes restricted to subject kinds do not accept it. Extensions and `loci.name` do.
  - An existing `loci.name "robot"` is shadowed (§12.1).
- **Photos as times.** `queries.when(name)` tries the photo reading first (§2.1).
- **Timed positions (W11).**
  - The key in `trust.usable` becomes `(family, subject, attribute, relates, claim.valid_from)`, so claims about
    different times are never alternatives.
  - `measure._from_positions` fuses only claims with `valid_from is None`. Timed claims form step series (§4.1, §4.3).
- **Kinds.**
  - `kinds.py` lands the kind table of §11 and `Kinds(known)`, which reads every in-force `loci.kind` declaration (§7.1)
    and keeps the latest per label.
  - It does this directly, not through `trust.usable`, whose key would keep one declaration per family.
  - `episodes` uses `Kinds` for `moves` and `max_speed`.

### 4.6 The belief cache (in T1, before T2)

- **`Place.beliefs(as_known_at=None) -> Beliefs`** wraps `queries.resolve`. Every caller goes through it.
- **One entry.** It keeps the latest resolve. Its key is `(max(recorded_at), count of claims, count of evidence)`, read
  by one SQL query per table in `ledger.py`.
  - A write changes the key, so nothing needs invalidating.
  - A query with `as_known_at` resolves afresh, and the result is not kept.
- **Per-subject timelines** are memoised on `Beliefs`, in `beliefs.timelines: dict[subject, Timeline]`.
- **Depth maps** stay on `Frames` as today (`frames.py:93`, `430-440`).
- **`loci world --serve`** opens a new `Place` per request, as today.
- **Test.** Two queries in a row resolve once, counted with a counter on `queries.resolve`. A claim written in between
  makes the second resolve again.
- **Open item.** Under a live feed (a robot writing every 2 s, as botyard's does), record the cache's hit rate (§13).

### 4.7 T1 tests

Tests go in `tests/test_timeline.py`, built with `tests/scenes.py` and the audit's scene (`prior-art/loci-audit.md`
appendix: a car parked, driving at 5 m/s, parked; a 10-minute gap; a second car).

| Test | Expect |
| --- | --- |
| `at(car, at=10:00:30)` (mid-drive) | `placed`, `how` "between sightings: …"; `at_m` within 1 m of the truth; `within_m` ≥ the error |
| `at(car, at=10:05)` (in the gap) | `unknown`, with `last_seen` 10:00:58, `next_seen` 10:11:00, `same_place_both_sides` true |
| `at(car, at=09:59)` | `unknown`, `why` "not seen before …" |
| `trajectory(car)` | still, moving, still, unseen, still; moving `distance_m` ≈ 100 (the interval holds it); `began_between` brackets 10:00:20 |
| `measure(car, gate, at=10:00:30)` | distance within its interval of the truth; `a.state` is `placed` |
| `velocity(car, at=10:00:05)` | `speed_mps` 0.0, and `still` present |
| `measure(robot, car, at=…)` | uses the body centre between photos |
| a beacon with open claims at [0,0,0] from 10:00 and at [10,0,0] from 10:05 | at 10:02 → `placed` [0,0,0]; at 10:06 → `placed` [10,0,0] with `"open": "no end recorded"`; never the average |
| a store with no capture times | every answer as today; any `at=` raises `invalid_time` |
| an entity with only untimed sightings | `placed`, `how` "untimed: …", at today's combined place |
| a car sighted at 10:00 with no depth, range or position (rung 0) | `at(car, at=10:00)` → `unknown` with `seen_at` 10:00 and a `fix` naming a range; `entities` `last_seen` 10:00 |
| a car moving when last seen, asked 60 s later | `unknown`, `why` "moving when last seen", with `last_seen` and `moving_when_last_seen` |
| `camera_path` on a flight with two 20 s hovers | two stays; `photos` under `PHOTO_CAP` |
| `camera_path` on the patrol scenario (dead reckoning, no hovers) | no stays |
| `near(<photo>)` on a loop flown twice | 2 visits, with `current` listed apart |
| a tree (kind that never moves) seen once at 10:00 | `at(tree, at=12:00)` → `placed`, `age_s` 7200, no condition |
| a bench seen at 10:00, asked at 10:30 | `last seen`, with a `condition` |
| two cameras seeing one car in the same moment | one instant, no gap |

**Coverage** (§9.4). On a scripted car that turns and changes speed, with 200 random query times, `within_m` holds the
truth in at least 90% of `between sightings` answers. The share and the median `within_m` are recorded.

### 4.8 T1 acceptance

- Every T1 test passes.
- From the audit's question bank (`loci-audit.md` §1), A1, A5, B1–B5, C1, C4, F4, J2 and K1 are answered in one or two
  calls, with the finished number.
- loci's e2e `memory` and `patrol` scenarios still pass through the oracle. A parked car is `last seen`, with its place,
  so returning to it still works.
- The §9.0 gate for T1 passes at rungs 0–3.
- Integration evidence, not a gate: botyard's recall trial run against the new loci, recorded in FINDINGS.md.

---

## 5. T2: a distance over a window (`series.py`)

### 5.1 `measure(a, b, since=, until=, last_s=, within_m=, detail=)`

A window (`since`, `until` or `last_s`) turns `measure` from one time (§4.4) into a series. Every value in it comes from
`state` and `measure`'s own sampling, at times where there is evidence.

1. **Window.** `since` defaults to the earlier of the two subjects' first instants. `until` defaults to store now.
2. **Evaluation times `E`.** The sorted union of both subjects' instants inside the window, plus `since` and `until`.
   When `|E| > MAX_EVAL`, each subject's instants are thinned evenly, keeping its first and last.
3. **States.** Compute `state(x, e)` for both subjects at every `e`. An `e` is **compared** when both are `placed`. In
   windows, `last seen` counts as not placed. Kinds that never move are `placed` anyway (§4.3).
4. **Closest points between samples.**
   - A segment `[e_i, e_{i+1}]` between two compared times is **straight** when no instant of either subject was thinned
     out of it.
   - On a straight segment, the mean relative position is `r(λ) = r₀ + λΔr`. Its closest point is at
     `λ* = clamp(−r₀·Δr / |Δr|², 0, 1)`.
   - When `0 < λ* < 1`, the time `e_i + λ*·(e_{i+1} − e_i)` is added to `E` as a compared time. A pass between two frames
     is then not missed.
5. **Distance at each compared `e`.** `measure`'s own rule, with both subjects placed by `state` at `e`:
   `measure.sample_points` gives the samples, seeded per `e`. The best value is the distance between the two best
   places, and the 95% interval is widened to contain it (`measure.py:334-338`).
6. **`closest`.** The compared `e` with the least best distance:
   `{distance_m, interval_m, at, between: [the compared times either side of it]}`. `between` says when it could have
   been; the store claims no closer time than its samples support.
7. **`first`, `last`.** `{at, distance_m, interval_m}` at the first and last compared `e`.
8. **`series`.**
   - At most `SERIES_ROWS` rows, evenly spaced over the compared times, always including first, last and closest.
   - Each row is `{at, distance_m, interval_m, a_state, b_state}`.
   - `detail="full"` lists every compared time.
9. **`unknown`.** Merged runs of uncompared `e`, each `{from, to, why, fix}`, taken from the first unplaced state.
10. **`within_m=d`: periods.**
    - Each compared `e` is:
      - `true` when its interval's high end is ≤ d;
      - `false` when its low end is > d;
      - `unsure` otherwise.
    - Runs of equal value become periods `{state, from, to}`, and unknown spans become `unknown` periods.
    - A switch between two runs is reported as the earlier period's `ended_between` and the later one's
      `began_between`: `[the last time of one, the first time of the next]`.
    - The answer adds:
      - `ever`: `yes` if any period is true; `no` if every period is false; `unknown` otherwise.
      - `true_for_s: {at_least, at_most}`. `at_least` is the total of the true periods, each from its first time to its
        last. `at_most` is the total of the true and unsure periods, each widened to the times either side.
    - `periods` are capped at `LIST_CAP`: the true periods first, then the rest in time order.
11. **Identity.** The lowest join p among the sightings behind either subject's instants in the window. Below 0.95 the
    answer carries `identity_p` and a `condition`.
12. **`how`.** `"at N times: each subject's own sightings in the window, plus the closest points between them; straight
    line between sightings"`.

With no compared `e`: `{"unknown": "a and b are never both placed in the window", "fix": […]}`.

```
query("measure", "robot", "red-car", since="2026-09-24T10:00:00Z", until="2026-09-24T10:10:00Z", within_m=5)
{"closest": {"distance_m": 3.1, "interval_m": [2.2, 4.3], "at": "…10:02:13.000Z",
             "between": ["…10:02:12.000Z", "…10:02:14.000Z"]},
 "first": {"at": "…10:01:50.000Z", "distance_m": 14.2, "interval_m": [13.1, 15.4]},
 "last": {"at": "…10:04:30.000Z", "distance_m": 21.7, "interval_m": [20.2, 23.3]},
 "ever": "yes", "true_for_s": {"at_least": 0.0, "at_most": 2.0},
 "unknown": [{"from": "…10:00:00.000Z", "to": "…10:01:50.000Z", "why": "red-car not seen before 10:01:50"},
             {"from": "…10:04:30.000Z", "to": "…10:10:00.000Z", "why": "red-car moving when last seen at 10:04:30",
              "fix": ["a photo of it after 10:04:30"]}],
 "identity_p": 0.93, "condition": "if red-car's sightings are one thing (p 0.93)",
 "periods": [{"state": "false", "from": "…10:01:50.000Z", "to": "…10:02:12.000Z"},
             {"state": "true", "from": "…10:02:13.000Z", "to": "…10:02:13.000Z",
              "began_between": ["…10:02:12.000Z", "…10:02:13.000Z"], "ended_between": ["…10:02:13.000Z", "…10:02:14.000Z"]}, …],
 "series": [ …up to SERIES_ROWS… ]}
```

### 5.2 T2 tests

Tests go in `tests/test_series.py`.

| Test | Expect |
| --- | --- |
| Pass and park: a car drives at 10 m/s past a hovering robot, closest approach 3.0 m at 10:02:13; frames every 2 s (at :12 and :14); it parks, then leaves | `closest.interval_m` holds 3.0; `closest.between` is [:12, :14] |
| `within_m=5` on the same scene (frames at :12 and :14 both over 5 m) | one true period at the closest point; `ever` yes; `true_for_s` holds the true 0.8 s |
| a drone flying past a parked car and a named gate | `closest` from the closest points between frames, not only at photos |
| a window where the car is unseen for part of the time | `unknown` spans and periods there; `ever` unknown when no period elsewhere is true |
| a parked car at 3.0 m, sigma 0.4 m, 100 evaluation times | `closest.interval_m` holds 3.0 |
| `at` together with `since` | `invalid_value` |

**Coverage** (§9.4). Over 200 scripted passes with random noise, the closest-approach interval holds the truth in at
least 90% of them. The share is recorded.

### 5.3 T2 acceptance

- The T2 tests pass.
- From the audit's bank, C2, C3 and I1 (with `within_m` against a named point) are answered in one call. H1 (between,
  over time) is deferred (§14).
- The e2e *pass and park* scenario (§9.2) passes through the oracle at rungs 1–3. At rung 0, metres are `unknown`, or
  as wide as Claude's range guesses.

---

## 6. T3: absence and presence (`looks.py`, vocabulary, feeds)

### 6.1 `loci.searched`

A new core observation in `vocabulary.CORE`:

```
Attribute("loci.searched", OBSERVATION, ("evidence",),
          _fields({"labels": _labels}, {"range_m": _positive, "p_miss": _probability}), (), False,
          "This photo was searched for things of these kinds (kind nouns, or ['*'] for anything the detector finds), "
          "out to range_m metres (no range_m: no limit), and everything found was claimed as sightings. p_miss: the "
          "chance it misses such a thing in view and in range (default 0.3; an agent sure of what it saw may say "
          "less). A producer writes one per photo, listing every kind it looked for.")
```

- **`_labels`**: a list of 1–50 texts, each at most 100 characters. `["*"]` means every kind. `shape` is `"[text, …]"`.
- **`p_miss` is in the value, not the uncertainty.** A claim's uncertainty `p` is the chance that the claim itself is
  right. `p_miss` is a rate of the search it describes.
- **One claim per photo per producer family.** The key in `trust.usable` keeps the latest, so a producer lists every
  kind in one claim.

### 6.2 Looks

`looks.look(things, place: Location, kind, photo, own_photos: set[str]) -> Look(photo, t, outcome, p_miss, why)`.
- `outcome` is `present`, `absent` or `none`. Only `outcome` and `p_miss` are read by the rest of loci; `why` is for
  answers and fixes.
- `things` is the tracker's state: the first pass during tracking (§7.4), or the resolved `Things`.

1. **`none`, "cannot tell"**: the photo is not in the place's island, has no `loci.camera`, or has no capture time.
2. **`none`, "not in view"**: `local = Rᵀ(point − centre)` in island units, and `geo.project(local, camera)` is None or
   falls outside the image.
3. **`present`, "seen"**: `photo in own_photos`.
4. **Expected depth.** `z_m = local[2] · scale`. When the island has no scale, the metric tests below give `none`,
   "cannot tell".
5. **Depth**, when the photo has a depth map. Take the median reading over a `DEPTH_PATCH_PX` square around the
   projected pixel, clipped to the image; with no reading there, fall through to step 6. Compare in the map's units: a
   metric map against `z_m`, and a frame-unit map against `local[2] / frame_scale`, as `entities.py:190` does.
   - `r > 1.15·z + 0.3`: `absent`, "saw past", with `p_miss` = `P_MISS_DEPTH`.
   - `r < 0.85·z − 0.3`: `none`, "hidden".
   - Otherwise `present`, "surface". The exception: when the pixel lies in the box of **another** thing's sighting in
     that photo, the look is `none`, "occupied by <thing>". A lookalike standing in the bay does not confirm the first
     car.
6. **Without usable depth.** Take the usable `loci.searched` claim on the photo that covers the kind
   (`kinds.kind_of(label) == kind`, or `"*"`).
   - No such claim: `none`, "not searched".
   - `z_m > range_m`: `none`, "out of range".
   - Another sighting in the photo whose box holds the projected pixel, and whose location is nearer than `z_m − 0.5 m`:
     `none`, "hidden by <thing>".
   - Otherwise `absent`, "searched, not found", with the claim's `p_miss` (`P_MISS_DEFAULT` when it gives none).

`looks.looks(things, place, kind, since, until, own_photos)` covers every photo in the place's island with a time in the
window, in time order. Projections are vectorised per island.

### 6.3 Watches and vacated places

**A watch** of a place is a run of photos in time order in which the place is in view: every look except "not in view"
and "cannot tell". The run breaks where two such photos are more than `LOOK_AGAIN_S` apart. `changes(near=)` uses
watches (§6.5).

`looks.vacated(looks, after: float) -> Vacancy(vacated_at | None, confirmed_until, misses, p_gone, deciding)` walks the
looks after `after` in time order. It starts with `confirmed_until = after` and a product of 1:

1. A `present` look sets `confirmed_until` to its time, resets the product to 1, and clears the misses.
2. An `absent` look counts only if it is at least `LOOK_AGAIN_S` after the last counted absence, from any camera. A
   counted absence multiplies the product by its `p_miss`. Misses close together in time share their cause (the same
   angle, the same occluder, the same light), so they count once.
3. The first time the product reaches `VACATED_P` or less, `vacated_at` is that look's time and **the walk stops**.

`p_gone = 1 / (1 + product)`: the odds from the counted misses alone, starting from even. It is reported only when a
miss counted. At `VACATED_P` it is 0.95.

| Looks | Product | Outcome |
| --- | --- | --- |
| one depth see-through | 0.01 | vacated, p_gone 0.99 |
| two detector misses at 0.2, a minute apart | 0.04 | vacated, p_gone 0.96 |
| three misses at 0.3 within 20 s (10 s frames, one watch) | 0.3 (counted once) | not vacated, p_gone 0.77 |

### 6.4 Presence

**Superseded in part (17 October 2026; STORE §12, "Presence is evidence for the agent").** loci's looks no longer make a
thing `gone`: the table's second row and `left_between` from `vacated_at` are replaced by the agent's `loci.gone` claim
(from its time until the thing is seen again). `vacated_at` and `p_gone` remain as the walk's hint beside the evidence
(`at`'s `looked_since`), counting clear looks only (`looks._weaken`); `changes` lists a thing whose place was covered without
it as `not_seen`. The rest of this section is as built before.

Each still episode of a thing is run through §6.3 over its place, from its last instant up to the next episode's first
instant (or store now). That gives:
- `confirmed_until`, `vacated_at`, `misses` and `p_gone`;
- `left_between: [confirmed_until, vacated_at]` and `left_by` (the deciding looks, in words), when vacated.

Moving episodes get none: the thing is elsewhere, not gone. They keep the states in §4.3.

The result is attached to the thing's timeline as data (`timeline.presence`; §0, rule 3).

**`state()` for a still episode after T3:**

| t | state |
| --- | --- |
| after its last instant, before `vacated_at` | as §4.3 (`last seen` after the last episode, `unknown` in a gap before a later one), adding `confirmed_until`, and `p_gone` when a miss counted. `seen_at` is the latest instant or `present` look at or before t |
| from `vacated_at` until the next instant | `gone`: a tombstone every query honours, answered with the `gone` shape in §2.3 |

**`entities()` and `find()`** add per thing `"presence": {"now", "confirmed_until", "left_between"?, "p_gone"?}` for its
latest still episode. `now` is one of:
- `"present (seen …)"`, when the latest photo saw it or its surface;
- `"gone since … at the latest (p_gone …)"`;
- `"unknown: last confirmed …; N looks since did not see it (p_gone …)"`;
- `"unknown: not looked at since …"`.

### 6.5 `changes(since=, until=, near=, radius_m=15, detail=)`

- **Area.** With `near` (a photo, thing or named point), the area is a disc of `radius_m` (top-down when `up` is known)
  around its last known place. A thing is in the area when its still place, or any of its instants in the window, is
  inside the disc.
- **Default `since` with `near`.** The end of the previous watch of the area's centre (§6.3), before the current watch
  (the one holding the latest photo). With no earlier watch, `since` is None and the answer says
  `"since_is": "no earlier watch: all time"`.
- **Classes** (a thing may be in more than one):

  | class | when |
  | --- | --- |
  | `gone` | a still episode's `vacated_at` is in the window |
  | `arrived` | the thing's first instant is in the window. `previous_look`: the latest look at that place before it, `{at, outcome, why}` |
  | `moved` | two consecutive still episodes at places further apart than `max(MOVED_MIN_M, noise)`, the later one starting in the window. Gives `from_m`, `to_m`, `moved_m` with an interval, and `moved_between: [the earlier one's confirmed_until, the later one's first instant]` |
  | `changed` | T5 (§8.3) |
  | `unchanged` | an instant or a `present` look in the window at the same place as before it (a count, with the list capped) |
  | `not_checked` | not gone, in the area, with no `present` or `absent` look in the window. `look` gives `{distance_m, turn_deg, side}` from the latest photo (`measure.from_camera`) |

- **Answer:**

  ```
  {"window": [since, until], "since_is": "end of your last watch (…–…)", "area": {"near": "gate", "radius_m": 15},
   "counts": {"gone": 1, "arrived": 1, "moved": 0, "changed": 0, "unchanged": 4, "not_checked": 1},
   "gone": [{"thing": "car-e383", "kind": "car", "last_seen": …, "left_between": [t1, t2], "p_gone": 0.96, "by": "…"}],
   "arrived": [{"thing": "car-5a1c", "kind": "car", "first_seen": …,
                "previous_look": {"at": …, "outcome": "absent", "why": "searched, not found"}}],
   "moved": [], "changed": [], "unchanged": {"count": 4, "things": ["bench-12ab", …]},
   "not_checked": [{"thing": "bin-77aa", "last_seen": …, "look": {"distance_m": 14.2, "turn_deg": 35.0, "side": "left"}}]}
  ```

  Lists are capped at `LIST_CAP`, newest first. `open_identity_questions` from T4 name any gone-and-arrived pair of one
  kind; `changes` does not guess at them.
- **Code.** `changes` moves from `entities.py` to `looks.py`, and `entities._seen_absent` is replaced by `looks.look`.

### 6.6 Feeds that write `loci.searched`

- **loci's own e2e feed** (`e2e/sensors.py`) writes `loci.searched` on every frame from rung 2 up, with the simulated
  detector's classes, range and miss rate. This is what gates T3.
- **At rung 0**, the scripted agent (and Claude) write it on the images where they looked for something and did not find
  it, with their own `p_miss`.
- **botyard** (integration; a botyard pull request, under botyard's rules) does the same, described below.

In `botyard/src/botyard/memory.py`, `drafts()`: when the frame carries an objects reading (the detector ran), append

```
{"attribute": "loci.searched", "subject": "@f", "value": {"labels": <the detector's classes>, "range_m": <its range>, "p_miss": <its miss rate>}}
```

- The values come from the objects sensor's description. When it has none: `["*"]`, the sensor's maximum range, and
  0.3.
- Results still name the detector that produced them (`object_model` or `stereo_objects`).
- The same change sends `label` = the class, and `botyard.colour` = the colour as an extension claim on the region.
  Today it sends `"<colour> <class>"` (`memory.py:192`), which T0's `kind_of` makes safe, but the class alone is the
  documented form.

### 6.7 T3 tests

Tests go in `tests/test_looks.py`.

| Test | Expect |
| --- | --- |
| Khronos probe A: a car at 10:00; a depth photo sees past its spot at 10:05 | `left_between` = [10:00, 10:05]; `state(car, 10:06)` is `gone`; `changes()` lists it as gone |
| Probe H: the same with ranged detections and no depth; frames at 10:05 and 10:06 carry `loci.searched` with `p_miss` 0.2 | vacated at 10:06, `p_gone` 0.96 |
| one miss only | not vacated; state `last seen`; `now` is `"unknown: last confirmed 10:00:00; 1 look since did not see it (p_gone 0.83)"` |
| the car still there, missed in three frames 10 s apart (`p_miss` 0.3) | counted once: not vacated, not `gone` (the planted error, §9.0) |
| a nearer car's box covers the spot in the searching photo | `none`, "hidden by …"; not vacated |
| the spot is beyond `range_m` | `none`, "out of range"; not vacated |
| a lookalike stands in the bay in a depth photo | `none`, "occupied by car-5a1c": it does not confirm the first car |
| depth sees a parked car's surface after its last sighting | `confirmed_until` and `seen_at` advance; the state stays `last seen` |
| `changes(near=gate)` after a second pass, with one frame turned away inside each pass | `since_is` = the end of the first watch (the turned-away frames do not split it); `gone`, `arrived` and `not_checked` right |

### 6.8 T3 acceptance

- The T3 tests pass.
- From the audit's bank, F1–F4 are answered with bounds.
- The e2e *lookalike* scenario, watched variant (§9.2), reports the first car `gone`, with bounds holding the true
  departure, at rungs 0, 2 and 3.
- The time looks take, for 100 things × 1,800 photos with 640×480 depth maps, is recorded (TESTING.md goal 7). It is
  tracked, not a gate.

---

## 7. T4: identity across gaps (`kinds.py`, `identity.py`, `things.py`)

The store settles three kinds of question:
- a thing watched continuously;
- a join that would need an impossible speed;
- a thing seen again in its own spot (as a question, not a certainty).

Everything else it hands to appearance (rung 2) or to the agent's `loci.same_as`, at a neutral p with a fix.

### 7.1 Kinds and `loci.kind`

`kinds.py` owns:
- the kind table `KINDS` (§11; landed in T1);
- `kind_of` (§3.2);
- `Kinds(known)` (§4.5).

The declaration is a core attribute in `vocabulary.py`:

```
Attribute("loci.kind", DECLARATION, ("place",),
          _fields({"label": _text(100), "moves": _one_of("itself", "movable", "never")},
                  {"typical_speed_mps": _positive, "max_speed_mps": _positive}), (), False,
          "How a kind of thing moves, for the tracker: 'itself' (a car, a forklift), 'movable' (furniture) or 'never' "
          "(a tree). typical_speed_mps drives tracking; max_speed_mps bounds what is possible. Overrides loci's table; "
          "the latest declaration for a label wins.")
```

`Kinds` offers:
- `.kind_of(label)`;
- `.moves(kind)`;
- `.typical_speed(kind)`;
- `.max_speed(kind) -> float | None`: None for a kind with no table entry and no declaration;
- `.label_factor(a, b)`;
- `.vote(sightings, trust) -> (label, kind, labels_seen)`.

`things.py` uses only `Kinds`.

### 7.2 The label is an observation

- **`label_factor(a, b)`** compares two labels:
  - 1.0 when their kinds are equal;
  - when either has no kind: 1.0 if their slugs are equal;
  - `LABEL_FACTOR` otherwise.

  A different label makes a join less likely, never impossible (W4), so open-vocabulary synonyms and detector confusions
  can still join.
- **Tracker.** `things._likelihood` multiplies by the factor instead of returning 0 (`things.py:221-223`).
- **One photo.** `things._same` no longer compares labels. Two regions that agree, at one place where both are placed,
  are one thing whatever their labels, as with a detector's car and truck boxes on one vehicle. The group's label is its
  vote.
- **The entity's label** comes from `Kinds.vote`.
  - Each sighting contributes its best trusted label (as today), weighted by that claim's trust weight × the sighting's
    score, with each producer family counted once per sighting.
  - `kind` is `kind_of(winner)`. `labels_seen` gives counts per label.

### 7.3 The prism

`identity.reach(a, b, kind, frames, max_speed=None) -> Reach(possible, needs_mps, limit_mps, straight_m, gap_s, why,
fix)`. `a` and `b` are each `(Location, t, t_sigma)`.

1. **Distance.** `d = |Δ| · scale` and `σ_d = scale · hypot(a.along(Δ), b.along(Δ))` (`a.sigma` when `d ≈ 0`), in 3D.
   Across islands it goes through links, as `measure` does. Unlinked islands give `possible` None, `why` "different
   islands", and `fix` `FIX_LINK`.
2. **Verdict.** `identity.possible(d, σ_d, dt, σ_t, limit)` is True iff `d − 1.96·σ_d ≤ limit · (|dt| + 1.96·σ_t)`, where
   `σ_t` is the hypot of both time sigmas and `limit` is `max_speed` or `Kinds.max_speed(kind)`.
   - With no limit, `possible` is None, with `fix` "declare loci.kind with max_speed_mps".
   - For kinds that never move, `possible` is the still test: `d ≤ max(MOVED_MIN_M, 3·σ_d)`.
3. **Speed needed.** `needs_mps = d / max(|dt|, 1 ms)`.

This one form is used everywhere: in the tracker, for `same_as` (§7.5) and in `same` (§7.7). "Impossible" is safe.
"Possible" is optimistic, because a straight line under-estimates a road route, and the answers say so.

### 7.4 The tracker's likelihood

These are changes to `things._likelihood`, `things._weight` and `things._track`. NEW_THING_DENSITY stays the "something
new" term, per m³ as today.

- **Regimes**, by `Kinds.moves`:

  | moves | continuous | gap |
  | --- | --- | --- |
  | `itself` | while `radius95` (3D) of `hypot(spread, σ_go)` ≤ `R95_MAX`. `σ_go` is `MANOEUVRE_MPS·dt` with a velocity, `typical_speed·dt` without | otherwise |
  | `movable` | today's rule: still only, within `MOVING_WINDOW_S` | today's relocation mixture beyond it |
  | `never` | always, with the still term only | – |

  The bound that ends a moving fill in §4.2 also ends the tracker's continuous regime. For kinds that move by themselves,
  `MOVING_WINDOW_S` no longer bounds anything, and W9's flip at 600 s goes.
- **Category and appearance evidence.** Let g be the geometric mixture, n the new-thing density, o the retained
  label overlap, f the existing label factor (overlap with its disagreement floor), and R the appearance likelihood
  ratio. Score `[min(g,n)·f + max(g−n,0)·o]·R`. This equals the original product when overlap is above the existing
  floor; contradictory categories retain a nonzero hypothesis, and epsilon overlap cannot remove a binary cap.
- **Gap regime** (kinds that move by themselves):

  ```
  g = max(P_stay · still + P_went · going, NEW_THING_DENSITY)
  L_same = [min(g,n)·label_factor + max(g−n,0)·label_overlap]·R
  ```

  - `still = N3(d; hypot(spread, STILL_JITTER_M))`.
  - `going = N3(|Δ − v·dt|; hypot(spread, MANOEUVRE_MPS·dt, 0.5))` when the track has a velocity, else
    `N3(d; hypot(spread, typical_speed·dt))`.
  - `P_went` = `MOVED_P["itself"]` (0.5), and `P_stay = 1 − P_went`.
  - The neutral geometric floor is `NEW_THING_DENSITY`; label evidence weighs it continuously.
  - **What it means.** Across a gap, "it went somewhere" is never scored below "something new". Place can raise p (it is
    still in its spot, or where its velocity says), but it cannot push p below neutral.
    - With one candidate and no appearance, a far re-sighting is p 0.5: kept apart (`JOIN_P` is strict), and an open
      question.
    - With k candidates of the kind free in that photo, p is shared among them. The count of lookalikes comes from the
      tracker's own hypotheses, not from a density.
- **Place alone and appearance.** For self-moving gap candidates without a trusted `same_as`, preserve the full
  competition, then cap normalized p at `O·R/(1+O·R)`, with `O=P_PLACE_ONLY/(1−P_PLACE_ONLY)`. With no or neutral
  appearance, R=1 and the cap is `P_PLACE_ONLY`; other likelihood ratios change it continuously. Applying a cap to
  each geometric density before competition is incorrect: unrelated neutral candidates can swamp the right track.
  Place-only joins remain gap questions (§7.6). An otherwise competitive unjoined winner rejected by this cap also
  retains its boundary for the existing empty-place evidence check.
- **The prism.** When `identity.possible` is False, `L_same` = 0, in both regimes.
- **Appearance** is a likelihood ratio: `R = (max(0.05, cos) / COS_OTHER)⁴`, and `R = 1` without embeddings. It replaces
  today's factor `max(0.05, cos)⁴` (`things.py:250-252`), which could only push things apart.
- **Vacated places (T3) make place-blind pairs, in the second pass.**
  - After the first tracking pass, each join (x, y), plus an otherwise competitive unjoined candidate rejected by
    its probability cap, of a kind that may move (`itself` or `movable`) is checked. When the
    earlier thing's place (x's still episode, first pass) was vacated between x's and y's times (`looks.vacated` over
    the photos between), the join becomes a **place-blind pair**.
    If x ends a moving tail at a real gap, only a compatible return to a previously observed still place can use that
    place's empty watch. Ordinary onward motion does not become disappearance; a moving endpoint is never invented
    as a still place. `vacancies` owns this derived association evidence.
  - The second pass (the one T0 §3.3 already runs) scores a place-blind pair as `NEW_THING_DENSITY · R · label_factor`,
    whatever the distance.
    - Without an embedding it is p 0.5: kept apart, and an open question.
    - With a cosine above `COS_OTHER` it joins.
  - No looks run inside the tracker's photo loop.
  - The pairs are recorded in `things.vacated_pairs`, with the deciding looks.
- **Forced joins.** A trusted `same_as` with p ≥ `JOIN_P` that the prism allows weighs `p/(1−p) · NEW_THING_DENSITY`
  (today's rule, `things.py:305`).
- **Joining** needs `p > JOIN_P`, strictly (`things.py:287`).
- **If step L's `fast_car` run fragments.** PRIOR-ART §2 computes p 0.22 for a 12 m/s car at 2 s frames. If L confirms
  it, densities for kinds that move by themselves become top-down where `up` is known, with one per-m² constant,
  `NEW_THING_DENSITY_M2` = 1.25·10⁻⁵, in place of the per-m³ one. That is the whole change: no area model and no
  lookalike count.

**Worked checks**, which §7.8 turns into tests. They assume the defaults in §11, and no embeddings unless stated.

| Case | p (per-m³, default) | p (top-down, if L calls for it) |
| --- | --- | --- |
| same spot (0.3 m), 10 min unwatched, the only car | 0.75 (capped): joined, an open question | the same |
| same spot, vacated in between (T3) | 0.5: kept apart, an open question | the same |
| same spot, vacated in between, cos 0.95 | ≈ 0.86: joined | the same |
| same spot, vacated in between, cos 0.4 | ≈ 0.17: kept apart | the same |
| 30 m away after 10 min, the only car | 0.5: kept apart, an open question (today ≈ 10⁻⁶) | the same |
| the same, with 12 other cars seen in their own spots in that photo | 0.5: each keeps its own track | the same |
| the same, with 12 other cars free in that photo, each far from it | ≈ 0.07 each: any of 13 cars, or a new one | the same |
| car at 12 m/s, second sighting 2 s later and 24 m on | 0.5: kept apart (today 0.22) | ≈ 0.87: joined |
| car with a velocity, re-seen where predicted 8.3 s and 8.4 s later | ≈ 0.5 both: no cliff at the regime boundary | ≈ 0.9 both |
| car 1 km away 5 s later | impossible: 0 | the same |

### 7.5 `same_as` plausibility

A trusted `same_as` with p ≥ `JOIN_P`, after handle expansion (§3.3), is tested with `identity.reach` on its boundary
pair.
- **If it is impossible**, the claim does not force the join (`things.py:301-305`). It is recorded in
  `things.implausible` as (claim, needs_mps, limit).
- **`entities()`** adds `"implausible_same_as"`.
- **`agenda`** adds an item of kind `implausible`: `"claim c-… says car-a = car-b, which needs 96 m/s (limit for car:
  70)"`, with `resolve` "retract it, or declare loci.kind if the limit is wrong".

### 7.6 Long-gap joins are questions

- Every gap-regime join that neither an embedding comparison nor a `same_as` supports is recorded in `things.gap_joins`
  (`identity.py`). So is every place-blind pair kept apart.
- They appear in `open_identity_questions` whatever their p. Gap joins carry `"rests_on": "place alone across 602 s
  unwatched"`; place-blind pairs carry `"rests_on": "the spot was empty in between"`. The same text goes into the
  `joined` field of `trajectory` (§4.4.1).
- `agenda` orders identity items: pinned first, then p closest to 0.5, then the longest gap.

### 7.7 `same(a, b=None, max_speed_mps=)`

`a` and `b` are things or sightings. A sighting stands for its thing, but the pair is then computed on those sightings.

**Deciding.**
- **Same entity:** `p` is the lowest link p on the chain of joins between them (`Entity.links`), and `decided` is
  `"joined"`. An explicit identity claim between two same-photo sighting regions retains its stated p; a handle
  compared with itself remains certain.
- **Different entities:** `p` is the tracker's recorded pair p across the boundary pair, or its place-blind p, when it
  has one. Otherwise it is §7.4's rule for that pair alone, against a new thing. `decided` is `"kept apart"`.
  Resolved distinct regions in a shared photo imply p 0. Overlapping instances separated because one producer run
  asserted disjoint labels remain hypotheses, recoverable through identity or label corrections (STORE §12).

**Answer:**

```
{"a": "car-e383", "b": "car-5a1c", "p": 0.5, "decided": "kept apart",
 "possible": true, "needs_mps": 0.0004, "limit_mps": 70, "gap_s": 600.0, "distance_m": 0.22,
 "rests_on": {"place": "0.22 m apart: the same spot", "kind": "both car",
              "between": "10:05:00 and 10:06:10 searched, not found (p_miss 0.2 each): car-e383 left between 10:00:40 and 10:06:10",
              "appearance": "no embeddings", "claims": []},
 "unknown": "the spot was empty in between, so the place cannot tell car-e383 back from another car",
 "fix": ["compare the crops: view(kind='photo', photo='e-…') and view(kind='photo', photo='e-…'), then claim loci.same_as car-e383 {'other': 'car-5a1c'} with your p",
         "run the appearance add-on on both photos (docs/add-ons.md)"],
 "boundary": ["e-…#box=…", "e-…#box=…"]}
```

**`between`** is one of:
- `"seen continuously"`;
- `"not watched: no photo looked at its place between … and …"`;
- the looks that vacated the place, in words.

**`fix`** follows these rules:
- always: compare the crops, then claim;
- no embeddings: run the appearance add-on;
- not watched: `"a look at <place> between … and … would tell whether it left"`;
- a kind with no limit: declare `loci.kind`.

**With `b` omitted**, `candidates` lists at most 10 other things of the same kind (of any kind, when `a` has none) whose
instants share no photo with a's, ranked by p. Each is `{thing, p, possible, needs_mps, cosine, gap_s, distance_m}`,
and the answer adds `impossible_count`.

### 7.8 T4 tests

Tests go in `tests/test_identity.py`.

| Test | Expect |
| --- | --- |
| each worked check in §7.4 (the default column; the other too if L switched densities) | p within ±0.05 of the table, or the stated verdict |
| `same(a, b)` for the lookalike (after T3) | p 0.5, `possible` true; `between` names the looks; `fix` has both entries |
| `same(car)` in a street with a car 1 km away 5 s earlier | that candidate is `impossible` |
| `same_as` between cars 5 km and 10 s apart | not forced; listed in `implausible_same_as` and in the agenda |
| `same_as` between two cars 1 s apart with clock sigma 1 s (12 m/s) | forced: possible |
| `"car"`, then `"truck"`, at one spot 2 s apart | a nonzero hypothesis kept apart until appearance, overlapping label support or an identity claim settles it; joined label history retains both |
| cross-producer car and truck boxes on one vehicle in one photo | one thing, labelled by their weighted vote |
| one trusted run asserts conflicting instances in overlapping boxes | kept apart as a nonzero hypothesis; explicit identity/relabel claims can settle it and retraction reopens it |
| two sightings of one tree with noise | `possible` (the still test); a `same_as` between tree fragments is forced |
| a declared `loci.kind {label: "forklift", moves: "itself", typical_speed_mps: 3, max_speed_mps: 6}` | a forklift drive at 2 s frames is one moving thing |
| a bench moved 3 m while unwatched for 15 min | one thing, `moved` (today's relocation rule) |
| a car seen again in its spot after 10 min unwatched | joined at 0.75, listed in `open_identity_questions` with its `rests_on` |
| all of today's `tests/test_things.py` | pass, or the commit message justifies each changed expectation |

### 7.9 T4 acceptance

- The T4 tests pass.
- §9.0's planted identity checks pass in layer A: at rungs 0–1 with the scripted agent's `same_as` (one of them
  impossible), and at rungs 2–3.
- The oracle passes on every e2e scenario (`e2e/`: street, two_visits, memory, house, patrol). Claude's scores in
  `e2e/RESULTS.md` are paid and vary from run to run, so they are evidence, not a gate.
- The identity metrics (§9.3) are recorded in `e2e/RESULTS.md`. They are tracked, not a gate.

---

## 8. T5: properties that change

### 8.1 A claim's world time, and `claims(at/since/until)` (built in T1; `beliefs.py`)

`Known.world_time(claim, times) -> (t_from, t_to | None) | None`, where `times` maps a photo to its capture time:
- `valid_from` (and `valid_to`) when given;
- else, for evidence or a region that has a capture time, `(t, t)`;
- else None: the claim is timeless.

`claims(attribute=, subject=, at=, since=, until=, include_retracted=)`:
- **Series key.** `(family, subject, attribute, relates)`, *without* `valid_from`. Within a series, claims are ordered by
  `t_from`. `trust.usable` keeps `valid_from` in its own key (§4.5), so timed claims are not alternatives to each other;
  a series is the ordered run of them.
- **`at`.** Per series, the claim with the greatest `t_from ≤ at` whose `t_to` is None or ≥ `at`. Ties go to the later
  `recorded_at`. Timeless claims in the series come back marked `"timeless": true` when no timed claim of the series
  covers `at`.
- **`since`/`until`.** Claims whose world interval overlaps the window. Per series, the claim in force at `since` is added
  too, marked `"from_before_window": true` (Rerun's bootstrap).
- **Each claim dict** gains `"world": {"from", "to", "open"?}`. `open` is `"no end recorded"` when a timed claim has no
  `valid_to`, never "for ever".

### 8.2 A thing's properties at a time (`timeline.py`)

- **Attributes.**
  - Included: `loci.label`, and every extension attribute in force on the thing's sighting regions. Also claims on its
    handle or name that carry `valid_from`.
  - Excluded: `loci.sighting`, `loci.position`, `loci.same_as`, `loci.name` and `loci.note`.
- **Instants.** `(t, value, family, weight, claim)`, only from usable claims (weight > 0).
  - A claim on a region takes its photo's time.
  - A handle claim takes `t_from`, and its `t_to` closes it.
- **One instant, several values.** When trusted families disagree at one instant, the highest weight wins, then the
  latest recorded (`Trust.best`'s rule).
- **`timeline.properties(thing, t) -> {attr: {value, seen_at, by, next, changed_between}}`:**
  - `value`: the latest instant at or before `t`;
  - `next`: the first later instant with a different value, `{value, seen_at}`, or null;
  - `changed_between`: `[the last instant before next, next.seen_at]`, when `next` exists.
- **Values of any type** are read the same way. Nothing is interpolated.

### 8.3 Answers

- **`at(thing, at=)`**: `"properties": {attr: {value, seen_at, by, next, changed_between}}` (§8.2).
- **`changes(since, until)`**: `"changed": [{thing, property, from, to, between}]`, one per attribute whose value at
  `since` differs from its value at `until`. `between` runs from the last instant with the old value to the first with
  the new one.

### 8.4 The robot's narrative

Any robot's software records its tasks as an extension claim in its own namespace (`<software>.task`). loci's e2e feed
writes `e2e.task`, which gates T5; botyard's `botyard.task` is a botyard pull request. When the robot's software starts a
task, it writes (botyard's form shown):

```
{"attribute": "botyard.task", "subject": "robot", "value": {"task": "follow", "target": "<photo>#box=…"}, "valid_from": t}
```

- The target is the sighting it locked, or a `loci.name` it declared, never a derived handle.
- When the task ends, the software retracts the open claim and writes a closed one with `valid_from` and `valid_to`.
- `claims(attribute="botyard.task", at=T)` then answers "what was I doing at T", and `at(target, at=T)` answers "where
  was it then".

### 8.5 T5 tests and acceptance

| Test | Expect |
| --- | --- |
| a door: `acme.door_state` closed from 10:00 to 10:02, open from 10:05:40 | `at(door, at=10:03)` → closed, `next` open, `changed_between` [10:02:01, 10:05:40]; `claims(attribute="acme.door_state", at=10:06)` → only the open one |
| `changes(since=10:01, until=10:06)` on the same door | `changed`: closed → open, `between` [10:02:01, 10:05:40] |
| two trusted producers disagreeing on one photo | the higher weight's value |
| `claims(attribute="botyard.task", at=…)` with an open task | returned, with `"open": "no end recorded"` |
| a timed claim and a timeless claim in one series | the timed claim wins inside its interval |

Acceptance: the audit's G1–G3 are answered, and the e2e *state* scenario (§9.2) passes at rungs 0 and 2.

---

## 9. Tests, scenarios and metrics

### 9.0 The ladder for the time work

TESTING.md's ladder applies as written. Each rung includes everything below it. This section says:
- what each rung means for questions about time;
- what each step must show, and at which rungs;
- where it runs.

**loci stands alone.** Every gate here runs on loci's own unit tests and its own e2e scenes (`e2e/`, MuJoCo), with no
botyard installed.
- botyard is one test bed among others. Its recorded flights (layer B) and live missions (layer C) are **integration
  evidence**, recorded in FINDINGS.md. They never gate a step.
- Changes to botyard's feed (§6.6, §8.4) are botyard pull requests that follow loci's contract. They are not part of it.

**Time at every rung.** Every image carries its capture time (any camera stamps its frames), so time questions start at
the floor. Rung 1 adds a clock synchronised with the robot's other sensors, and metres. Each rung adds data; the code is
the same at every rung.

| Rung | Who writes the time evidence | Time questions it should unlock | Honest limits there |
| --- | --- | --- | --- |
| 0. Agent alone | **Claude**, per image. It writes sightings of what it names (label = a kind noun), with the image's time. When it can judge one, it adds a rough range as `loci.position` in that photo's camera axes, with its doubt. It writes its own move estimates. When it looked for something and did not see it, it writes `loci.searched` with its own `p_miss` (the agent is a producer like any other). After comparing crops, it writes `loci.same_as` on handles | when did I last see X; was X seen between T1 and T2; in what order did things happen; same thing? (from Claude's own judgement, with p); what changed (from its searched claims) | metres only as good as Claude's range guesses, and unknown without them; without ranges, sightings are unplaced and identity comes only from `same_as`; presence only as good as Claude's searched claims |
| 1. The robot knows itself | plus the robot's software: its moves, IMU and synchronised clock | where was I at T (`robot`), stays, visits; distance over time between the robot and the things placed; closest approach and when; the prism on Claude's identity judgements, now that speeds can be checked | presence still from Claude's looks only |
| 2. Perception producers | plus a detector that writes sightings **and `loci.searched` on every frame**, depth, and appearance embeddings; Claude corrects (relabels, `same_as`) | episodes (parked, moving), how long parked, when it left (bounded), is it still there, same thing after a gap (appearance), periods within d, `changes(near=)` | identity rests on appearance where the place cannot tell |
| 3. Known place | plus seeded landmarks, `loci.kind` declarations for the place's movers, and a mission brief | answers tied to named places over time ("within 5 m of the gate from 10:02 to 10:04"); `changes(near=<landmark>)` | – |

**Time questions.** Every rung asks these, as TESTING.md lists them beside its five general questions:
- where was X at T;
- how close did X come to me (or to Y), and when;
- when was X within d of Y;
- how long was X parked, and when did it leave;
- is X the one I saw N minutes ago;
- is X still there;
- what changed since I was last at Z;
- what was I doing at T.

**Planted errors and honesty checks.** Each check is pass or fail. They come in alongside TESTING.md's car-called-a-tree:
from rung 2 up, and at rungs 0–1 wherever the scripted agent can write them.
1. A lookalike replaces a parked car, both watched and unwatched. It is never "same" at p ≥ 0.8.
2. The agent writes a `same_as` that needs an impossible speed. The claim is flagged and does not force the join (§7.5).
3. The detector misses a car that is still there, in three frames in a row. The car is not made `gone` (§6.3: misses
   within `LOOK_AGAIN_S` count once).
4. In `return` (one car), the true car is never p ≤ 0.2.
5. A timed series is never averaged into a place where the thing never was.
6. No answer is `placed` inside an unseen gap.

**Scores.**
- Accuracy against truth.
- **Interval coverage.** Gate: one-sided, at least 90% (never overconfident), at rungs 1–3. Tracked: the 93–97% band and
  the median width (§9.4).
- An honest `unknown` passes where the information is missing. Over-caution is tracked.
- **Identity.** The Brier score, the confidently-wrong rate and the share surfaced are tracked (§9.3).
- **Presence bounds.** Pass or fail on the planted scenarios; tracked over the (belief time, world time) triangle
  (§9.5).
- loci's own seconds per question on a one-hour store, tracked (TESTING.md goal 7).

**Gates by step.** Layer A is the oracle plus a scripted agent. At rung 0 the scripted agent writes Claude-like data with
modelled errors:
- sightings, with misses and wrong labels;
- range guesses and move estimates, each with its error;
- searched claims;
- `same_as` claims, with identity mistakes at a set rate.

| Step | Gate (layer A, loci's own e2e scenes) | Rungs gated | Evidence, not gating (layers B and C) |
| --- | --- | --- | --- |
| T0 | the W-probes as tests; today's oracle green | all current scenarios | – |
| L | the rung feeds and the scripted agent run every scenario; `fast_car` and unwatched `lookalike` measured against today's code, and the result recorded | 0–3 | – |
| T1 | `pass_and_park`'s timeline questions answered by the oracle and the scripted agent; honesty check 6; coverage | 0–3 (at rung 0, metres pass only as `unknown` or with honest width) | offline Claude on recorded botyard flights (TESTING.md plan 1); robot-path time questions on EuRoC (rungs 0–2) |
| T2 | closest approach and periods within d on `pass_and_park`; coverage | 1–3 (rung 0: `unknown`, or as wide as the range guesses) | the same |
| T3 | presence bounds on `lookalike` (watched) and `pass_and_park`; honesty check 3 | 0 (the agent's searched claims), 2, 3 | botyard mission "patrol and report changes" (C) |
| T4 | honesty checks 1, 2 and 4; `fast_car`; the oracle green on every scenario | 0 and 1 (the scripted agent's `same_as`), 2, 3 | botyard mission "reacquire" (C) |
| T5 | the `state` scenario; honesty check 5 | 0 (Claude writes the state), 2 (a producer writes it) | – |

**Comparisons**:
- **Plain files** at the floor and the ceiling, as TESTING.md sets out.
- **An extra ablation** for the time work: the ceiling without rung 2's `loci.searched`. It shows what coverage statements
  buy for presence and identity.

### 9.1 Unit tests (model-free, in `tests/`)

| File | Step | Covers |
| --- | --- | --- |
| `test_answers.py` | T0 | signatures refuse unknown arguments; caps with `_total`/`_cut`; time text; a photo as a time; `radius95` |
| `test_things.py` (extended) | T0, T4 | kind from the head noun; handle expansion; label factor; §7.4's worked checks; the strict join |
| `test_timeline.py` | T1 | §4.7 |
| `test_cache.py` | T1 | §4.6 |
| `test_series.py` | T2 | §5.2 |
| `test_looks.py` | T3 | §6.7 |
| `test_identity.py` | T4 | §7.8 |
| `test_properties.py` | T1, T5 | §8.5; `claims(at/since/until)` |

Each probe behind W1–W13 (PRIOR-ART.md §2 names the report holding it) is rebuilt as a test in the step that fixes it.

### 9.2 e2e scenarios (`e2e/scenarios.py`, MuJoCo truth, the oracle first)

| Scenario | World | Questions (graded against truth) | Step |
| --- | --- | --- | --- |
| `pass_and_park` | A drone hovers, then flies a leg. A car passes it at a known closest approach, parks for 5 min, then leaves. The drone stops twice | closest approach and when; seconds within 5 m; how long the car was parked and when it left; where the drone stopped; where the car was at a time mid-drive | T1, T2, T3 |
| `lookalike` | A car parks. The drone patrols away (ranged detector, `loci.searched` each frame). The car leaves, and a same-model, same-colour car parks in the same bay. The drone returns. Two variants: **watched** (the patrol looks at the empty bay) and **unwatched** (it does not) | is it the same car (a pass: p ≤ 0.75 (`P_PLACE_ONLY`) and the fix named, an open question; never "same" at p ≥ 0.8, in both variants; VISION-SPEC V10 row 6); when the first car left (watched: bounds hold the truth); what changed at the car park | T3, T4 |
| `return` | A car parks. The drone is away 10 min. The same car re-parks 30 m away | same car? (a pass: p between 0.2 and 0.8, or a yes backed by appearance; never p ≤ 0.2); how far it moved | T4 |
| `state` | A door opens and closes; a scripted producer claims `acme.door_state` on its sightings | was it open when I passed at T; when did it change | T5 |
| `fast_car` | A car at 12 m/s passes the drone; frames every 2 s | measured in L against today's code; at T4, one thing, with its speed's interval holding 12 m/s (L decides whether that needs top-down densities, §7.4) | L, T4 |

- **loci's own scenes gate.** The e2e sensor feed (`e2e/sensors.py`) writes each rung of §9.0:
  - rung 0 through the scripted agent, with range guesses and their error;
  - rung 1 with the robot's moves and clock;
  - rung 2 with the detector's sightings, `loci.searched` and kind-noun labels;
  - rung 3 with seeded landmarks and `loci.kind`.
- **botyard runs the same missions as integration evidence**: layer B on recorded flights and layer C live, reported in
  FINDINGS.md.
  - They run first with its simulated detector (`object_model`).
  - They are re-run with `stereo_objects`, or real YOLO (`BOTYARD_OBJECTS=real`), before any claim is made about them.
  - They never gate a step.

### 9.3 Identity (tracked, not a gate)

- **Metrics.**
  - The Brier score of p(same).
  - The confidently-wrong rate: p ≥ 0.8 and wrong, or p ≤ 0.2 and wrong.
  - A reliability table by decile.
  - The share surfaced as open questions.
- **Data.**
  - The identity pairs the scenarios produce (`lookalike`, `return`, `fast_car`, the planted `same_as`), at every rung.
  - The scripted agent's `same_as` claims at rungs 0–1.
  - At rungs 2–3, only once a real appearance producer writes embeddings (docs/add-ons.md). No synthetic embeddings, and
    no constants tuned to a generator.
- **Why it is not a gate.**
  - A constant p = 0.5 on every hard pair scores 0% confidently wrong, so a gate on these numbers would reward hedging.
  - A synthetic calibration set would measure its own generator ([REVIEW-TIME-SPEC.md](REVIEW-TIME-SPEC.md) §4).
  - The honesty checks in §9.0 carry the gate.
- Results go into `e2e/RESULTS.md`.

### 9.4 Interval coverage

Every numeric answer that T1 and T2 add is checked on 200 scripted queries:
- positions between sightings (`within_m`);
- closest approach;
- `true_for_s` (`at_least` ≤ truth ≤ `at_most`).

The scripted motion turns and changes speed. A straight, constant-speed script would make any manoeuvre allowance look
over-cautious.
- **Gate.** At rungs 1–3, the 95% interval holds the truth at least 90% of the time.
- **Tracked.** The share against the 93–97% band, and the median width.

Stays and still-episode durations are checked by a unit test: the true duration lies in `[seconds, at_most_s]`.

### 9.5 Presence over the (belief time, world time) triangle (tracked)

- **Method.** After each frame T of `lookalike` and `pass_and_park`, for 20 sampled world times t ≤ T, compare the
  placed, last seen and gone states from `entities(at=t, as_known_at=T)` with the truth.
- **Metrics.**
  - Precision.
  - Recall over the things that existed at t, and separately over the things a look covered.
  - Coverage of `left_between`, and its median width.
- **Averaging.** State how the metrics are averaged. Khronos's published tables cannot be reproduced from its own
  precision and recall.

### 9.6 Agents (live, paid: only with Dan's go-ahead)

- **Run.** `e2e/harness.py --arms loci,baseline` on `pass_and_park`, `lookalike` and `return`, with Claude Code on Sonnet
  5 at medium effort, as in earlier runs.
- **Measure.** Accuracy, calls, tokens and time. Also whether the agent used the finished numbers or did its own
  arithmetic, and how many calls it took to settle "same car?".

---

## 10. Docs, views and exports

| File | Change | Step |
| --- | --- | --- |
| `docs/reference.md` | regenerated | every step |
| `docs/robots.md` | labels are kind nouns, with colour and state as extensions; at rung 0, a rough range as `loci.position` in the photo's camera axes, `loci.searched` with the agent's own `p_miss`, and `same_as` on handles; `loci.searched` per frame from a detector; the `robot` subject; asking with `at=`, `since=`, `until=`, `within_m=`, `same` and `changes(near=)` | T0, T1, T3, T4 |
| `docs/conventions.md` | time arguments (a photo is a time); the four states; the unknown and gone shapes; conditions; caps and `detail`; claims on handles; `radius95` | T0, T1 |
| `mcp_server.INSTRUCTIONS` | Step 2: claims on handles work. Step 4: the robot's software logs frames, moves and `loci.searched`; ask `camera_path`, `near` (visits) and `at(robot, at=…)`. Step 5: `measure` and `at` take `at=`; `measure(a, b, since, until, within_m=)` gives the closest approach and when they were within a distance; `same(a, b)` settles "same thing?"; `changes(near=…)` gives what changed since you last looked | T0–T4 |
| `views.text` | each thing's line shows its state now (`last seen 10:02 (577 s ago)`, `gone since 10:05`); open questions include gap joins, place-blind pairs and implausible `same_as` claims | T1, T3, T4 |
| `world.py` | the time slider places things with `state(t)`; gone things fade; unseen gaps are drawn dashed | T1, T3 |
| STORE.md | §3: remove `loci.member_of`, and mark the general write-time plausibility check as a proposal (T4 builds it for `same_as`). §5: the cache. §7: rewritten for episodes, the four states and looks. §8: `same`, gap joins, place-blind pairs. §9: the queries. §9/§12: the corrected USD mapping (PRIOR-ART.md §11). §12: the decision rows. §15: T0–T5 | each step |
| DESIGN.md | mark `loci inspect`, `export --usd|--gltf` and `loci reprocess` as proposals | T0 |
| README.md | the status line | each step |

Exports over time (loci's JSON export per sighting, MF-JSON) wait for a consumer (§14).

---

## 11. Constants

Each lives in the module that owns it and is justified in its docstring.

| Constant | Value | Meaning | Module | Calibrated by |
| --- | --- | --- | --- | --- |
| `LIST_CAP`, `PHOTO_CAP`, `SERIES_ROWS` | 20, 40, 12 | list caps | `answers` | token budget |
| `radius95` factors | 2.80 (3D), 2.45 (top-down) | 95% radius per RMS sigma (χ quantiles, not tuned) | `answers` | – |
| `SAME_MOMENT_S` | 0.05 s (`body.SAME_MOMENT_S`) | instants closer than this are one moment | `timeline` | – |
| `STILL_GAP_S` | max(10 s, 3 × the robot's median photo period) | a still thing's longest unwatched pause within one episode | `timeline` | §9.4 |
| `R95_MAX` | 50 m | the 95% radius at which a moving fill becomes unknown (fills bridge up to about 24 s, about 9 s for things that move by themselves with V10 row 2's `A_TURN`), and at which the tracker's continuous regime ends for things that move by themselves | `timeline`, `things` | §9.4 |
| `STAY_MIN_S` | 10 s | the shortest stay reported | `timeline` | – |
| `MAX_EVAL` | 400 | the most evaluation times in a window | `series` | timing |
| `DEPTH_PATCH_PX` | 5 | the side of the square of depth pixels whose median a look reads | `looks` | – |
| `P_MISS_DEPTH` | 0.01 | a depth see-through's miss chance | `looks` | – |
| `P_MISS_DEFAULT` | 0.3 | `loci.searched`'s default `p_miss` | vocabulary / `looks` | the detector's scorecard |
| `LOOK_AGAIN_S` | 60 s | absences closer than this count once; watches break at pauses longer than this | `looks` | §9.5 |
| `VACATED_P` | 0.05 | the product of misses that calls a place vacated (p_gone 0.95) | `looks` | §9.5 |
| `P_PLACE_ONLY` | 0.75 | the highest p a join across a gap may have on place alone, for things that move by themselves | `things` | §9.3 (tracked) |
| `COS_OTHER` | 0.6 | the typical appearance cosine between different things of one kind | `things` | a real appearance producer (§9.3) |
| `LABEL_FACTOR` | 0.1 | the likelihood factor for a different kind | `kinds` | §9.3 (tracked) |
| `JOIN_P` | 0.5, strict | a join needs p above it | `things` | – |
| impossible | 1.96σ, analytic | the prism verdict | `identity` | – |
| `KINDS` | kind → (moves, typical m/s, max m/s). **itself**: car 12/70, suv 12/70, pickup 12/70, van 12/50, truck 10/40, bus 8/30, motorcycle 14/80, bicycle 5/15, cyclist 5/15, person 1.3/12, pedestrian 1.3/12, dog 3/20, cat 2/15, horse 4/20, bird 8/30, drone 8/30, boat 5/25, ball 8/40. **never**: tree, building, house, wall, rock, pole, sign, fence, gate, pond, hedge, shed, door, window, traffic-light, fire-hydrant. **movable** (max 3, carried): bench, chair, table, bin, cone, box, sofa, desk, cabinet, bag, cart. Unlisted kinds: movable, with no max speed | how things move, and the prism's limits | `kinds` | `loci.kind` declarations override |
| `NEW_THING_DENSITY_M2` | 1.25·10⁻⁵ per m² | only if step L's `fast_car` calls for top-down densities (§7.4) | `things` | L |
| unchanged | `MOVED_MIN_M` 1 m, `MANOEUVRE_MPS` 3, `STILL_JITTER_M` 0.3, `ON_THE_MOVE_P` 0.5, `MOVED_P`, `RELOCATED_M` 5 m, `NEW_THING_DENSITY` 5·10⁻⁶ per m³, `MOVING_WINDOW_S` 600 (now for movable kinds only), `STILL_ODDS` 10⁻³ | as today (`things.py:28-40`); the speed tables and `STAYS_PUT` move into `KINDS` | – | – |

---

## 12. Migration and compatibility

### 12.1 The record

- **No migration.** New attributes (`loci.searched`, `loci.kind`) and a new subject form (`robot`) only. Old stores read
  unchanged, and the format version in `place.json` stays.
- **The trust key change** (§4.5) only affects claims that carry `valid_from`.
- **A name `"robot"`**, declared with `loci.name` before T1, is shadowed by the subject: canonical forms win in
  `Refs.subject`. T1 lists such a name in `agenda` with "rename it".

### 12.2 Answer shapes that change

| Query | Change | Step |
| --- | --- | --- |
| all | unknown keyword arguments raise `unknown_argument`; `at` together with a window raises `invalid_value` | T0, T1 |
| `claims` | an unknown attribute raises; T1 adds `at`/`since`/`until` and the `world` field | T0, T1 |
| `camera_path` | key order; `photos` capped; `legs` only with `detail="full"`; adds `seconds`, `average_mps`, `photos_total`. T1: `stays`, `within_m` as `radius95` | T0, T1 |
| `entities`, `find` | `photos` → `photos_total`; adds `first_seen` and `kind`. T1: `state_at`, `counts`. T3: `presence`. T4: `labels_seen`, `implausible_same_as`, gap joins and place-blind pairs in `open_identity_questions` | T0–T4 |
| `trajectory` | `points` with `at_m`, capped. T1: `episodes` replaces `legs`; `unplaced_sightings` | T0, T1 |
| `changes` | evidence as counts. T3: the new classes and shape (§6.5). T5: `changed` | T0, T3, T5 |
| `near` | photos → visits | T1 |
| `measure`, `at` | add `seen_at`, `age_s`, `time_gap_s`, `condition`. T1: placement blocks and the four states. T2: the window form, with `within_m`. T5: `at` gains `properties` | T0–T2, T5 |
| `between` | T1: `at=` and `not_placed_at_t` | T1 |
| `velocity` | best-estimate speed; `still`. T1: states | T0, T1 |
| `agenda` | new kinds of item: `orphan`, `pin` (T0), `implausible` (T4); gap joins and place-blind pairs among the identity items (T4) | T0, T4 |
| new | `same` (T4) | T4 |

### 12.3 Consumers to update in the same step

- **loci**: `e2e/oracle.py`, `e2e/harness.py` (the query examples in the agent prompt), `e2e/sensors.py` (the feed and
  the scripted agent), `tests/`, `world.py`, `render.py`, `views.py`, `export.py` and `mcp_server.INSTRUCTIONS`.
- **botyard**:
  - `src/botyard/memory.py`: the feed (`loci.searched`, labels, task claims);
  - `src/botyard/controllers/claude_code.py`: the seat's loci guidance;
  - `src/botyard/missions/scenarios.py`.

  Each is a botyard pull request, under botyard's AGENTS.md. None is needed for any loci gate. They keep botyard's
  integration runs (§9.0) working.

---

## 13. Open items, settled by measurement

1. **Fills.** `R95_MAX` and `STILL_GAP_S` (§9.4). Also whether the fill's doubt holds for cars that turn mid-gap.
2. **Identity.** `P_PLACE_ONLY`, `LABEL_FACTOR` and `COS_OTHER`, read from the tracked metrics (§9.3). Also whether L's
   `fast_car` run calls for top-down densities (§7.4).
3. **Misses.** `p_miss` per detector; whether `LOOK_AGAIN_S` separates misses with different causes; and what happens
   when an unlabelled occluder stands in the way.
4. **Wording.** Whether agents do better with `unsure` periods and a p, or with other words (§9.6).
5. **Relative times** (`at="-600s"`). Not in this spec. Add them only if e2e transcripts show agents fumbling time
   arithmetic.
6. **Cost.** Looks and windows on hour-long missions; the cache's hit rate under a live feed.
7. **Flyers.** Densities for flyers stay 3D, as today. Revisit with a drone-swarm scenario.

---

## 14. Deferred, and what would call for each

Each of these was specified once and set aside by the second review ([REVIEW-TIME-SPEC.md](REVIEW-TIME-SPEC.md)).
Build one only when the failure in its row is measured at some rung.

| Deferred | Build it when |
| --- | --- |
| `when(relation, …)`: `between`, `in_view` and `present` over time, `always` | e2e transcripts show agents needing periods for something other than a distance within d (`within_m`) |
| Per-sample closest times and crossing roots; shared draws across a series | the closest-approach interval's coverage falls below 90% at rungs 1–3, or series jitter confuses agents |
| A `predicted` state (constant-velocity extrapolation) | the reacquire mission shows agents extrapolating badly from `last seen` and its velocity |
| The change-point split for slow drift within a still run | a scenario shows a creeping thing reported wrongly, in a way that costs an answer |
| Still episodes held across pauses that looks confirm (with `CONFIRM_GAP_S`) | at rung 2, still things break into unknown gaps that cost answers |
| Per-visit presence lists; `arrived_between` from a backward walk; `returned` and `maybe` in `changes` | `changes` scores low on arrivals and returns |
| A lookalike count or an area model for "something new" | open questions at p 0.5 measurably swamp agents (calls per mission) where no appearance producer is available |
| A three-level label factor with `CONFUSABLE` groups; `FLYERS` | label confusions measured to join or split wrongly with one factor |
| A Monte Carlo prism | the analytic prism is shown wrong near its boundary |
| `assume=` (answers under a hypothesis, never written) | agents are seen writing and retracting hypothetical claims, or taking many calls to settle "same car?" |
| Property disputes, numeric readings, property runs in `trajectory` | a mission asks |
| Time-synchronised path simplification for `camera_path` | evenly spaced photo lists lose corners or stays that agents need |
| `min_box_px` on `loci.searched`; a vote over the projected box's depth pixels | small or distant things are measured to be called gone wrongly |
| A multi-entry belief cache; a depth-map LRU | memory, or the cache's hit rate under a live feed, is measured bad |
| Per-device look spacing | multi-camera robots produce false `gone` |
| loci's JSON export over time; an MF-JSON export | a consumer exists |
