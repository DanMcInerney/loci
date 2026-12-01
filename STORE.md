# The loci store: a spatial memory that improves as models improve

> **Status (19 October 2026).** The current design is [LEDGER-AND-MENTAL-MAP.md](LEDGER-AND-MENTAL-MAP.md) (stage 1 built on 19 October; its decisions head §12). **Earlier status (18 October 2026).** §2-§11 and §13-§15 describe the store before the plug-and-play rebuild (git tag `pre-plug-and-play`): photos, pixel geometry, producers, the five tools `add`, `claim`, `retract`, `view` and `query`. The current design is [PLUG-AND-PLAY.md](PLUG-AND-PLAY.md) and [BUILD-PLAN.md](BUILD-PLAN.md), and its modules are in [DESIGN.md](DESIGN.md). §1 (what a store must do) and the three rules below still hold; §12 holds every decision, the newest first, with the rebuild's at the top.

Status: S0 to S6 and the e2e suite built, the time work (T0 to T5, L), and VISION-SPEC's trunk in part (stages 1 and
2), 25 September 2026 (§12, §15). This is the core of loci; [DESIGN.md](DESIGN.md) describes the library around it.
Evidence labels: **published**, **checked** (re-verified by hand), **proposal** (ours, untested). Sources are in
[RESEARCH.md](RESEARCH.md) §8–11.

**Three rules settle every design question, in this order:**

1. **Future-proof**: does it survive better models, new sensors and dependencies that change or die?
2. **Simple**: is it the fewest concepts and moving parts that do the job?
3. **Elegant**: is it one mechanism rather than several, with an interface that mirrors the model?

The decisions made this way are listed in §12.

---

## 1. What the store must do

1. **Stay valuable as models improve.** Today specialist models and hand-written code fill gaps in what frontier models
   can do spatially. Those producers will be replaced, and increasingly the agent itself will write what it sees. The
   store must absorb better producers without migrations, and get better when they arrive.
2. **Hold places, not just scenes.** A place (a forest, a house, a city block) can contain photos that do not overlap.
   They still belong together, and snap into one map as bridging evidence arrives.
3. **Know about time.** Things move. A car in two photos a few seconds apart is (probably) the same car; the store
   knows where it was when and how fast it went, with honest uncertainty.
4. **Serve agents first.** Agents are the main readers and writers. Answers are cheap in tokens, cite evidence and say
   how sure they are; writes are validated, attributed and reversible.

---

## 2. Three layers, four nouns

```
   EVIDENCE (kept forever)          CLAIMS (append-only)                BELIEFS (derived, disposable)
   photos, sensor readings,   ──►   who said what, about what,    ──►   the best current picture,
   words from people,               true when, recorded when,           each belief citing its claims
   agent notes                      how sure, based on what
                                            ▲
                                    PRODUCERS: sensors, models, tools, people, the agent
```

- **Evidence**: what was observed. Original bytes plus metadata, content-addressed, never changed. Because it is kept,
  any future model can reprocess the whole history. This is the single most important future-proofing decision.
- **Claim**: a statement a producer makes, with two times, its evidence and its uncertainty. Claims are only added; a
  correction is a new claim that retracts an old one.
- **Belief**: what the store currently thinks, computed from claims. Beliefs can be thrown away and recomputed at any
  time: after new claims, a retraction, or a better resolver.
- **Producer**: anything that writes claims.

A **place** is the scope all four live in. Everything else in this document (islands, links, sightings, entities,
tracks, clock offsets, the agenda) is a kind of claim or a kind of belief, not a new concept.

This layering is well proven in data systems (**published/checked**). XTDB keeps world and system time on every row;
Datomic appends facts with the transaction that made them; Graphiti keeps raw episodes and invalidates rather than
overwrites; Wikidata keeps deprecated statements. None of them combine it with 3D geometry, identity and motion.

---

## 3. Claims: the one way to write

| Field | Meaning |
| --- | --- |
| `id` | time-ordered unique ID |
| `place` | the scope |
| `subject` | what it is about: evidence, a region of evidence, an entity, an island, a device, the place |
| `attribute` | namespaced, e.g. `loci.pose`, `loci.sighting`, `loci.same_as`, `loci.link`, `loci.size`, `loci.label`, `loci.clock`, `loci.name`, `loci.pin`, `loci.note`, or an extension such as `acme.tree_species` |
| `value` | typed: scalar with unit, vector or pose in a named frame, box, mask reference, identity, text |
| `uncertainty` | covariance, interval or probability, with its meaning |
| `valid_from`, `valid_to` | world time (open-ended allowed) |
| `recorded_at` | record time, set by the store |
| `run` | the producer run: producer name and version, model identifier, parameters, inputs, session, and whether it acted on outside content |
| `evidence` | the evidence IDs and regions it rests on |
| `retracts` | the claim it withdraws, if any |

**Two kinds of claim.**
- **Observations** are about the world and can be wrong: poses, sightings, same/different, sizes, labels, links, clock
  readings. Resolvers weigh them by their producer's reliability (§4).
- **Declarations** define the user's own vocabulary: which place a photo belongs to, names, pinned questions, notes.
  They are authoritative from their author (the latest wins) because they define terms rather than report facts, and
  they are still reversible.

**Extensible without migrations** (proposal, after glTF and Protobuf, **published**): a new attribute starts in its
producer's namespace, survives round trips, is queryable generically before loci understands it, and can be promoted to
the core vocabulary later. A retired name is never reused with a new meaning (Datomic's rule).

**Validated on write**: schema, units, frames and existing evidence; a claim on a thing's handle must name a thing now.
A plausibility check against current beliefs is a proposal in general. For `same_as` it is built (TIME-SPEC T4), at
resolve time: a claim that needs an impossible speed is kept but does not force the join, and the agenda asks about it.
A conflicting claim is accepted and flagged, never silently dropped and never silently winning.

---

## 4. Producers and reliability

A **producer** is anything that turns evidence, and optionally current beliefs, into claims: a Python callable, or a
process speaking JSON lines. Examples are the EXIF reader, MapAnything, pycolmap, a segmenter, a person (through the
agent or the CLI), and the agent itself, identified by model and version. One protocol, whatever the producer is.

**One reliability rule** covers trust, shadow mode and the path for models to take over. Each producer family has a
reliability per attribute, starting from a **prior** and updated by outcomes:
- checks against ground truth (measured anchors, benchmark scenes, botyard's simulator truth, which stays with
  evaluators);
- confirmations and refutations by people and agents;
- agreement with other producers (Dawid-Skene-style, **published**).

The priors:
- **People start high.**
- **The agent starts moderate.**
- **New automatic producers start at zero.** Zero weight *is* shadow mode: their claims are recorded and scored but
  change nothing until they have earned weight.

As the agent's reliability for, say, judging "same object" rises above the detector's, its claims dominate those
beliefs. Nothing in the store changes shape.

**Claims from the same producer family about the same subject count once.** Models from one family, or everything
downstream of one detector, make correlated errors (**published**, 2026). Counting them once is the simplest honest
treatment.

**Reprocessing**: `loci reprocess --producer mapanything@2` re-runs a newer producer over all kept evidence, adds its
claims, resolves, and reports which beliefs and pinned answers moved.

**Helper views are producers too, measured per client model.** Top-down maps and structured scene text help today's
models, but such aids fade as models improve. World2Mind reports 5–18% gains for frontier models (**checked**); its
per-model tables show the gain shrinking for stronger models and turning negative on one metric (**unverified by
hand**). loci records which views help which client model and offers only those.

### What will and will not be replaced (our view)

**Perception will move to models.** Recognising, segmenting, estimating depth, judging identity and reading relations
are producers, and they should be swapped as soon as reliability says so.

**Bookkeeping will not.** Kept evidence, identity across sessions, time sync, global consistency and exact arithmetic
over stored coordinates are *state*, not intelligence:
- Even a perfect model has nowhere to keep what it saw.
- Models still fail exactly here: counting collapses when a room is revisited, and models cannot pin objects to a world
  frame across views (**published**).
- A model that can estimate a distance should still ask the store for it, as a mathematician still uses a calculator:
  exact, cheap and auditable.

The store is the part that lasts.

---

## 5. Beliefs: two resolvers, everything else is a query

**Frames: where and when.** One robust factor graph (GTSAM, BSD).
- **Variables**: each island's placement (a similarity transform, which includes its scale; SL(4) where an
  uncalibrated feed-forward island needs it) and each device's clock offset.
- **Factors**: observation claims such as registrations, verified place-recognition links, GPS, gravity, word links,
  known sizes and anchors (scale cues), and timing constraints.
- **Output**: islands and their merges, scale with σ, and clock offsets, all with covariance. An unconstrained pair is
  reported as `unrelated`.

Space, scale and time offsets are one estimation problem, so they share one solver.

**Things: what, and how it moves.** Sightings are grouped into entities, and hypotheses are kept when evidence is not
decisive. Each entity gets:
- a label (reliability-weighted vote) and its observed extent;
- a motion class (static, semi-static, dynamic) and a trajectory with a motion model;
- a persistence probability and change events;
- lineage when it is merged or split.

**Everything else is a query** computed on demand from these beliefs: distances, relations, velocity at a time,
changes in a window, trajectories drawn on a map. Nothing derived is stored twice, and better query code upgrades every
past answer.

**Beliefs as of any record time**: `beliefs(r) = resolve(claims recorded ≤ r)`. There is no separate snapshot concept; a
record time *is* the snapshot, so any past answer can be reproduced.

**The belief cache** (TIME-SPEC §4.6). A place keeps its latest resolve (`Place.beliefs`), keyed by the record's tip:
the latest record time across claims, evidence and runs, the number of claims and the number of evidence rows.
An empty producer run advances the time too: its committed receipt must remain visible after a cached read.
- A write changes the key, so nothing is ever invalidated.
- The tip and the resolve are read in one read transaction, so the key names exactly what was resolved. A resolve made
  while a write is open is answered and not kept.
- A question about a past record time (`as_known_at`) resolves afresh and is not kept.
- Each subject's timeline (§7) is built once per resolve and kept with it.
- Answers are copies, so editing one never changes the next.

Against a feed writing every 2 s, the hit rate is about 1 − (call period / 2 s). The cache helps calls between writes,
never calls a write apart (FINDINGS, T1).

---

## 6. Places, islands and links

A **place** is a named scope ("grandpa's forest", "our house"). Places can nest. A photo's place is a declaration.

**Islands** are groups of photos registered strongly enough to share one frame. **Links** are observation claims that
relate islands, each with a covariance:

| Link | Typical source | Strength |
| --- | --- | --- |
| Registration (shared features) | pycolmap, MapAnything | strong |
| Place recognition, verified by matching | MegaLoc (MIT), AnyLoc (BSD-3, better in forests) | strong once verified |
| GPS | EXIF, phone | metres |
| Compass, gravity | EXIF, phone | orientation only |
| Words ("about 100 feet north of the first photo") | a person; the agent turns the sentence into a typed link | weak, wide covariance |

Belonging to the same place needs no link at all: that is the declaration.

Two consequences:

- **Merges are beliefs, never writes.** When links grow strong enough, the frames resolver shows the islands in one
  frame. Retracting a bad link (a false place-recognition match) splits them again on the next resolve. Existing systems
  (ORB-SLAM3's Atlas, COLMAP) commit merges permanently; maplab's per-mission base frame that starts "unknown" is the
  closest precedent (**published**).
- **Answers across islands are honest.** Linked only by "about 100 feet north", two trees are 31 m apart (21–41 m).
  After a bridging photo, 31.4 m (31.0–31.8 m). With no link at all the answer is `unrelated`, plus what would connect
  them.

An optional earth anchor (local ENU from GPS) places islands coarsely and lets places be found on a map.

---

## 7. Time

**Two clocks on every claim.** World time says when something was true; record time says when the store learned it. So
the store answers both "where was the car at 10:02:03?" and "what did you believe yesterday at noon?". A claim's world
time is its `valid_from` and `valid_to`, else the capture time of the photo it is about. A timed claim runs over its
interval, or, with no end recorded, up to the next claim in its series; `claims(at=)` gives the one in force then
(TIME-SPEC §8.1).

**Clocks are frames too** (proposal):
- Photo timestamps are not truth. EXIF `DateTimeOriginal` has one-second resolution; sub-seconds and time zone live in
  other tags; and every device's clock is off by its own amount.
- Each device's clock is therefore a variable in the frames resolver: an unknown offset, and drift over long spans.
- It is estimated from evidence: GPS time, two phones photographing the same moving car, a person saying two photos were
  taken at the same moment.
- We found no system that does this for sparse photos.

**A timeline per subject** (TIME-SPEC §4). A changing place is a function of time, defined only where evidence supports
it, and a gap is part of it, as in the MEOS moving-object types (**published**).
- **Instants.** A thing's instants are its timed sightings; one without depth, range or position gives a time but no
  place. The robot's are its body at each timed photo. A subject placed by timed `loci.position` claims has a step
  series instead. Instants of one moment whose places agree are one instant.
- **Episodes.** Consecutive placed instants in one island are compared. Following Khronos (**published**), a step is a
  move only if its displacement clears both its uncertainty (3σ along it) and a minimum distance (`MOVED_MIN_M`).
  - Stays make still episodes, and moves make moving ones.
  - A gap replaces a step that no fill may cross: a still pause longer than `STILL_GAP_S`, a move whose fill doubt
    passes `R95_MAX` (about 24 s between sightings), or a move too fast for the kind.
  - A step whose join loci flags as implausible (§8's prism, or a watched move of a thing that stays put) is a split, a
    gap of its own: the join stands as claimed, but no place is fused, held or filled across it (§12, 15 October).
  - A thing's motion (`moving`, `moved` or `static`) comes from its episodes.
- **The state at a time is one of four.**
  - **placed**: seen then; held in a still episode; between two sightings of a moving one, on the straight line with a
    manoeuvre allowance; an untimed place; or a series' claim in force.
  - **last seen**: an old place, with the condition it holds under ("if the car is still where it was last seen");
    after a still episode, until when a look confirmed it there (`confirmed_until`); beside it, in `at`, the looks since
    (`looked_since`, Presence below).
  - **gone**: the agent said it left (`loci.gone`), from the claim's time until it is seen again. loci's own looks
    never make it (§12, 17 October 2026).
  - **unknown**: in a gap, before the first sighting, moving when last seen, or seen without a place. It carries why, a
    fix, and the last and next sightings.

  Nothing is extrapolated: a thing moving when last seen is unknown, with its last place, speed and heading.

Two sightings give an average velocity with an honest interval:

```
v = Δp / Δt        Σv = (Σ1 + Σ2) / Δt²  +  v vᵀ σt² / Δt²        (σt: timestamp uncertainty)
```

Inside a still episode the speed is 0, with an interval up to the fastest its sightings allow. Photos minutes apart
give only an average, and the answer says so.

**A distance over a window** (TIME-SPEC §5). `measure(a, b, since=, until=)` evaluates both states and `measure`'s own
distance at every instant either subject has in the window, and at the closest point between each straight pair of
them, so a pass between two frames is not missed. It gives the closest approach with its interval and the compared
times either side (the store claims no closer time than its samples support). With `within_m` it also gives the
periods that were true, false or unsure against the distance, `ever`, and `true_for_s` as a lower and an upper bound.
Where either subject is not placed, the window has unknown spans with why and a fix, never a guessed distance.

**Presence** (TIME-SPEC §6). "Not seen" is not "gone". loci gives the evidence; the agent judges (§12, 17 October 2026).
- **Looks** (`looks.py`). A photo after a still episode that could have seen the thing's place is a look. It is present
  (the thing itself, or a depth reading on the surface there), absent (depth read over the middle of the thing's own
  extent saw past the place, or a search for its kind or label found nothing there, each with its miss rate `p_miss`),
  or cannot tell (not in view, hidden, occupied, out of range, no distance to compare). That is Khronos's rule for
  evidence of absence (**published**), read from depth maps and searches. A photo with no record of the thing or its
  kind and no depth is silence ("not searched"), not a look: the agent records what its mission needs.
- **How clearly** (`looks._weaken`). An absent look is weak, and says why, when the place's own 95% doubt runs off the
  image, or (for depth) when the same reading went past the thing in at least half the photos it was seen in standing
  there: a thin or open thing. Both test the look against the thing's own evidence, with no constant of their own. How
  far a search can see is its own `range_m`.
- **The walk** (`looks.vacated`). The looks after each still episode are walked in time order. A present look confirms
  the place (`confirmed_until`). Each clear absence at least `LOOK_AGAIN_S` after the last one counted multiplies the
  odds that it stayed by its `p_miss`: misses close in time share a cause, so they count once; weak ones do not count.
  The odds give `p_gone`, a hint beside the evidence, and identity's place-blind pairs (§8). They never change a state.
- **The agent's word.** `loci.gone` on a thing (its handle, a sighting or a name; from its `valid_from`, else the
  capture time of the photo it cites; a record's `absent: [handle]` writes it) is the one source of `gone`. A later
  sighting ends it; a retraction undoes it.
- **The evidence** (`presence.py`). `at` gives, for a thing not seen at the time asked, `looked_since`: the photos
  since whose view held its place and the latest, how many looks saw it, how many missed it and how many of those were
  clear, each look in words, the `p_gone` hint, and what would settle it. `find`'s rows say it in a few words, and the
  brief's Changed line names the things not seen where last seen.
- **Data, not writes.** Presence is attached to each timeline where the beliefs build it. Nothing derived is written.
- **What changed.** `changes(since, until, near=)` sorts the things in an area into gone (the agent's claims), arrived
  (with the look there before), moved (two still places apart), changed (a property), unchanged, not seen where last
  seen (`not_seen`: looks in the window missed it and none saw it since) and not checked. With `near` and no `since`,
  the window starts at the end of the last watch of that place.

**Properties that change** (TIME-SPEC §8). A thing's label and extension attributes are read latest-at, from its
sightings' photos and from timed claims on its handle: the value at or before t, the next different value, and
`changed_between`. Nothing is interpolated. `at(thing)` gives them, and `changes` lists each attribute whose value at
`since` differs from its value at `until`. A robot's own narrative is an extension claim with `valid_from` and
`valid_to` (`<software>.task`), read with `claims(at=)`.

---

## 8. Identity

- **Sightings.** A sighting is an observation claim that a region of evidence shows something. It carries a mask or box,
  a label, an embedding, and a lifted 3D position with covariance.
- **Where same/different evidence comes from.** Entities are formed from same/different claims. Those claims come from:
  - 3D overlap;
  - appearance similarity;
  - motion plausibility (could it have got there in that time, given its class's plausible speed);
  - the agent;
  - people.
- **Hypotheses are first-class.** "car-3 and car-5 are the same car, p = 0.62". Answers that depend on a hypothesis say
  so: "if the same car, 11.1 m/s (9.2–13.0)". This is multiple-hypothesis tracking kept queryable (**published**).
- **Across gaps** (TIME-SPEC §7). The store settles three kinds of question itself: a thing watched continuously, a
  join that would need an impossible speed, and a thing seen again in its own spot (as a question, not a certainty).
  Everything else it hands to appearance or to the agent, at a neutral p with a fix.
  - **Kinds.** A label's head noun gives its kind and how it moves: by itself (a car), movable (furniture) or never (a
    tree), with a typical and a top speed, from loci's table or a `loci.kind` declaration. A different label makes a
    join less likely (`LABEL_FACTOR`), never impossible. A thing's label is a trust-weighted vote, with `labels_seen`.
  - **The prism.** A join that needs more than the kind's top speed, allowing for the places' and the clocks' doubt, is
    impossible: the tracker never makes it, and a `same_as` that needs it does not force the join (it is listed in
    `implausible_same_as` and on the agenda). "Possible" is optimistic: a straight line is shorter than any route.
  - **Two regimes.** While a mover's fill between sightings stays within `R95_MAX`, the tracker follows it as before.
    Across a longer gap, "it went somewhere" is never scored below "something new", so place can raise p but never push
    it below even. A join across a gap on place alone is capped at `P_PLACE_ONLY` (0.75) and kept as a **gap join**.
    Where up is known, densities for movers that do not fly are top-down, per m², since per-m³ ones split a 12 m/s
    car into a thing per photo (step L).
  - **Place-blind pairs.** When a clear look saw a thing's place empty between two sightings (Presence, §7), the pair is
    scored on appearance and label alone: without an embedding, p 0.5, kept apart.
  - **Questions, not certainties.** Gap joins and place-blind pairs kept apart are open identity questions whatever
    their p, each with what its p rests on. `same(a, b)` answers one pair: p, how it was decided, what the prism allows,
    what p rests on (place, kind, what was watched between, appearance, claims) and a fix; `same(a)` lists the
    likeliest others. The agenda asks them pinned first, then closest to even odds, then the longest gap.
- **IDs are stable and readable.** Each entity has a permanent identifier and a readable handle such as `oak-by-fence`
  or `car-3` (readable names reduce agent errors, **published**). Merges and splits record lineage, and old handles
  redirect with an explanation.

---

## 9. The interface mirrors the layers

| Layer | Python | MCP tool |
| --- | --- | --- |
| Evidence | `p.add(files, note=...)` | `add` |
| Claims | `p.claim(attribute, subject, value, ...)`, `p.observe(photo, record)`, `p.retract(id)` | `claim` (including `claim(photo=, record=)`), `retract` |
| Beliefs | `p.view(kind, detail, budget)`, `p.query(op, ...)` | `view`, `query` |

That is the whole surface: five MCP tools, plus resources.

**Views** show the same stable handles in every form:
- **`text`** is the default: compact, metric, and explicit about frames and uncertainty.
  ```
  place garden · as of 2026-09-22 14:05 · island-1 (metric, scale ±3%) · 12 photos, 2026-09-20..22
  oak-by-fence   tree  (3.1, -8.4, 0.0) ±0.2 m  height 11 m  in 5 photos, last seen 09-22 14:03
  car-3          car   moving 10:02:01 (12.0, 4.1) → 10:02:05 (56.3, 4.4)  11.1 ±1.9 m/s  identity p 0.62
  island-2       2 photos, "about 100 ft north" of island-1 (±10 m), not merged
  open questions 3: car-3/car-5 same?  phone-B clock offset unknown  island-2 unmerged
  ```
  Text-only models reason about 3D nearly as well as multimodal ones when given structured scene text (World2Mind,
  **checked**), so this view also serves fast text-only models such as Jev.
- **`rendered`**: a top-down plan and annotated photos.
- **`raw`**: PLY, glTF, or OpenUSD with one layer per producer plus a layer of beliefs, for future 3D-native models and
  human tools.
- **`card`**: a few lines to keep in native agent memory.
- **`agenda`**: see §10.

**Queries**:
- **Measuring**: `measure` (at a time, or over a window: the closest approach and when the two were within a
  distance), `at` (with a thing's properties then), `velocity`, `trajectory`, `between`, `unknowns`.
- **What changed**: `changes` (gone, arrived, moved, changed, unchanged and not checked, anywhere or near a place since
  the last watch there).
- **Identity**: `same` (are these one thing, and what does that rest on?), and the open identity questions in
  `entities` and the agenda.
- **The robot's own path**: `camera_path` (with its stays) and `near`, its visits to a place ("have I been here
  before?").
- **Finding**: `find`, `entities` (each thing's state and presence).
- **Explaining**: `why`, which shows the claims behind an answer, and `what_would_change`, which names the evidence that
  matters most and the cheapest way to get it.

Every query about where something is takes a world time (`at`, default store now: the latest photo) and answers in
one of §7's four states, gone included (gone only by the agent's claim). Each answer carries its doubt, when its data is from (`seen_at`, `age_s`), the
condition it holds under, and a fix when unknown. `trajectory` gives episodes, and `claims` the claims in force at a
time or over a window. Every query accepts `as_known_at`, a detail level and a token budget.

**Live updates.** Views are MCP resources with stable URIs (`loci://garden/view/text`), and pinned questions are
declarations. Subscribers get `notifications/resources/updated` when a pinned answer leaves its interval (MCP
2026-07-28, **published**).

Coding agents run Python themselves, so there is no code-execution tool.

---

## 10. Keeping the store tidy

- **The agenda is a view**, not a subsystem. It lists the beliefs whose uncertainty or conflict most affects pinned
  questions, each with an evidence card (crops side by side, positions, candidate resolutions). Resolving an item means
  writing claims.
- **Curators are ordinary agents.** A subagent or a scheduled job works the agenda through the same five tools, as a
  producer with its own reliability. Nothing needs a review step for safety: the log is append-only, every claim is
  reversible, and weight follows reliability. Agent-written memory without this discipline fails measurably: most
  systems capture under 60% of facts and apply under 50% of updates correctly (HaluMem, **published**).
- **Writes are data, never code.** Queries are parameterised and no agent text is executed as a query language
  (Graphiti's 2026 injection CVE is the warning). Claims from runs that acted on outside content (a web page, an email)
  carry lower weight, because memory can be poisoned through ordinary inputs (MINJA, **published**).

---

## 11. On disk: truth in boring formats, speed in replaceable caches

```
garden/
  place.json                   marks the folder as a place (format and schema version)
  evidence/ab/cd/<sha256>.jpg  original bytes, never modified
  ledger.sqlite                the record: evidence index, claims, runs, reliability (SQLite triggers refuse edits)
  cache/                       rebuildable: beliefs, geometry, embeddings, renders
```

- **The record** is evidence files plus one SQLite database. It gives transactional appends, a file format decades old
  and readable everywhere, and one recommended for archiving by the Library of Congress. It must outlive every other
  dependency.
- **Everything in `cache/` can be deleted and rebuilt.** The core uses NumPy, Open3D and GTSAM in memory, plus SQLite
  tables for resolved beliefs. A heavier engine (LanceDB, DuckDB) is added only if a place outgrows that, and it stays a
  cache.
- **One writer at a time** (a lock); readers pin a record time.

---

## 12. Decisions

**Distributing the memory (1 December 2026).** The core wheel includes the explorer’s pinned browser modules and their license. A local map can open offline. MCP is the optional runtime extra. Test and benchmark dependencies live in development groups in the source checkout. The deciding rules were future-proof (saved places stay viewable without a CDN) and simple (install only what the caller uses).

**Implicit state machines (9 November 2026; FINDINGS).** An audit of every flag, status string and order of checks.

| Question | Decision | Rule |
| --- | --- | --- |
| When does a state machine get made explicit? | When its states can collide, or its readers are in several modules. One already named in one place stays as it is: an enum over a short, documented ladder adds a name and no guarantee | simple |
| What moves the explorer's time? | One value, `state.clock` (`still`, `play`, `live`), changed in one function, so Live and Play cannot both run. Moving the time yourself or pressing Play turns Live off | future-proof: a new driver is one more value |
| How does the page avoid overlapping or lost requests? | One helper, `coalesced` (one run at a time, a call during it asks for exactly one more), for the scene and the poll | elegant |
| Who owns a field step's status words? | `field_types`, beside the journals they go in; every reader uses the names | simple |
| Which run.json statuses may never run again? | `STARTED`: a session began and may have spent, a killed one (`running`) included. `prepare_failed` spent nothing, is tried again, and makes `field_run run` exit 1 | future-proof |

**What a host's compaction hears from loci (9 November 2026; FINDINGS).** Two compaction hooks cut a summary from 7,000-12,000 characters to about 1,000 and the time spent compacting to a fraction (8 November), but they lived in a benchmark, and a command hook in a person's settings runs in every session, with loci or without it.

| Question | Decision | Rule |
| --- | --- | --- |
| Does loci supply hooks? | Yes, one optional pair: `PreCompact` (what the summary should hold) and `SessionStart` matched on `compact` (the brief). AGENTS.md's rule changes with it: the core alone teaches loci, these words are loci's own, and no benchmark or harness writes a hook's text | Future-proof: any mission on any store gets the same words, from the store attached to it |
| How do they act only with loci attached? | An `mcp_tool` hook names loci's server. No plugin, marker file or environment check. Without that server Claude Code logs a non-blocking failed hook and injects nothing; Codex shows no trace | Simple: being attached is the gate, and no code decides it |
| Who owns the words? | `hooks.py`: the two answers and the settings that ask for them. The server routes `hook` to it | Simple: one owner |
| What do they call? | `hook`, a tool `tools/list` never sends, answered as `detail` is. Both hosts called it unlisted, so the recorded role's text footprint is unchanged | Elegant: the agent pays nothing for what only its host calls |
| In which form is the brief? | The `hookSpecificOutput.additionalContext` JSON, for both hosts. Claude Code drops an `mcp_tool` hook's plain text at `SessionStart`; Codex takes either | Simple: one answer both read |
| Which summary text? | The one measured in the 8 November F arm, with "its label and answer format" made general. Its gaps (whether an answer was already given, an earlier task, conclusions in progress) wait for a paid run that can judge a rewrite | Future-proof: change only what can be measured |
| Who writes a host's settings? | Its owner. `loci describe --hooks [SERVER]` prints them and loci never edits a host's files. SERVER is an argument because a host may call loci something else | Simple |

**What a handle says and what an imperfect search shows (9 November 2026; FINDINGS).** 82% of new things took their handle from an invented name (`packing-table-right-ahea-acb2`), and a search in another word (`couch` for a stored sofa) told the agent nothing about what was there.

| Question | Decision | Rule |
| --- | --- | --- |
| Where does a handle's slug come from? | The item's `kind` whenever one was said; a thing made with no kind takes its name as its kind (edge rule E6). The `loci.name` claim still holds what the agent wrote, so every word stays searchable, and old handles keep working | Future-proof: a handle is permanent, "right ahead" was true for one moment. Simple: it is the rule the docs already gave |
| How does `couch` find a sofa? | It does not; the agent does. A search that finds nothing, or only part of its words, ends with `Only these N thing(s) are remembered: handle kind "name"; ...`, which also says there is nothing more to look for. No synonym table, no class list, no embeddings (later, if ever, an optional rebuildable cache behind `asking.matching`). Refines 17 October's "a miss shows the words in use" | VISION §2 and §5: meaning is the agent's job. Simple: one list instead of a guess at the word |
| What is listed? | The question's own candidates (`in`, the radius), not the whole place. An empty scope says `Nothing is in X.` | Elegant: the reply answers the question that was asked |
| How much? | Every thing while they fit `TEXT_MAX` less what the reply has used; then the kinds with counts; then the first kinds and how many are left. `WORDS_MAX` is gone and no constant replaces it | Future-proof: the same reply at 10 things and 100,000. Simple |
| In what order? | The most words shared with the query, then one word inside another or spelled close (`difflib`'s own default cutoff), then nearest the robot or the `near` centre, then the usual order of things. Nearest-first is what stands for "the room it is in": there is no strict room filter | Simple: the order alone decides what survives the cut |
| One thing written under two words? | A duplicate hint for different kind nouns: both with a stated footprint, each centre inside the other's (`d <= min(reach)`), not one above the other by more than half the taller, one frame, not mobile, never seen together, neither on or in the other | No new tuned constant (AGENTS.md): the test scales with the smaller thing, so a book near a table's middle is left out. Conservative because a hint once led an agent to forget a correct record (FINDINGS) |
| Comparing every pair of sized things? | A sweep along x per frame, stopped at the first thing out of reach | Future-proof: no n² over a big memory |

**A thing's own notes (8 November 2026; FINDINGS).** In the first paid case of G1 the agent wrote the closest sighting of a person only in a `note`, against the text, and `recall` by `id` never showed it.

| Question | Decision | Rule |
| --- | --- | --- |
| Teach it harder, or fix the read? | The read. The text already said "now seen far closer" and "not what you see", and the recorded role has 4 characters left | Simple |
| How does a note reach a thing? | By its look: the look named the thing, or the place the thing had just before the look lay in one of its cones. No word of a note is read (VISION §2) | Elegant |
| Where it was then, or where it is now? | Then (`place_before`): a person who has since walked off was still in that view | Future-proof |
| How many? | The latest 3 (`NOTES_MAX`, as `what`), cut at `NOTE_CHARS` in the text and whole in the data; the reply says how many it left out and `limit` shows them. No new constant | Simple |

**Fewer refused and wasted memory calls (8 November 2026; from nine logged runs of Claude Haiku 5.5 on a robot benchmark, where 11% of memory calls were refused and `recall` with `detail` made 70-83% of what memory returned).** Eleven small changes; neither fixed footprint ceiling rises.

| Question | Decision | Rule that decided it |
| --- | --- | --- |
| Does the recorded role offer `detail`? | No, on any tool (and no `claim` on `forget`). The server still honours both, so programs and tests are unchanged; the default role is as it was | Simple: it repeated the text as JSON, and the agent almost never said why it asked |
| What does `recall self=true` say of the path? | A `Track` line: at most `limit` points evenly over the whole track, the latest always, oldest first, with time, x, y and yaw. The JSON is as it was | Elegant: the text holds what the agent asks for |
| What does `near` take where it names a thing? | A thing by handle, name or `{id}`, in `looks.near` as in `near`; and `self` for the robot's latest pose (`asking.target`: one owner). No pose yet: the existing `Unplaced` | Elegant: one reading of `near` everywhere, as `view` already reads `self` |
| Which slips have one reading? | In a recall: `brief` beside another form is dropped, `self` with `what` or `radius_m` is `near` the robot, `looks.near.radius_m` goes up to `looks.radius_m`. A size of `{r, h}` is `{w: 2r, d: 2r, h}`. Each is a named rewrite (`canonical`) | Simple: the schema stays strict, the rewrite is told once a session |
| Does `what` answer with nothing when no thing holds every word? | No: the candidates the form can return that hold the most words answer, and the reply says how many words (`N thing(s) match K of M words`). The partial tier scores kinds, names, handles and attributes, never a description (free text, whose "a", "on" and "the" would match anything); the all-words rule counts every word, a description's included. Notes still need every word. No word list, no constant | Future-proof: an agent's list of alternatives finds the best of them, and an empty answer is no longer read as an empty memory |
| What does a `near` with `what` say when `what` empties it? | How many things are there and that none matches | Simple: silence about what is there reads as a wrong frame |
| Does `recall id` take a look? | Yes, when no thing carries the name (a thing wins): the legend `view` gives (`view.show`, no images). `as_of` decides whether the look exists and the legend judges its cones as of the look, as `view` does; `known_at` is refused (`invalid_recall`), because the legend is what is known now and a past question is never answered with later knowledge | Elegant: what a reply prints to name something is accepted back as an id |
| What does a `what` on a form that takes none say? | Where it works (`what`; `near` with `what` and `radius_m`) and that `recall id` lists the looks that saw a thing | Simple |
| What does a `still` that held nothing say? | `nothing remembered was in view within that range`; `within_m` stays required | Simple: it said nothing of range |
| How does the recorded agent withdraw what it said at a look, without `detail`? | `forget observation` is a look first, in the recorded role only: a frame label, a file name or the look's r- id. It withdraws every annotation this producer made citing the look, in one run, and keeps the loop's recording and the files. A name several looks hold is refused, listing them. A second forget of a look already withdrawn is `already_forgotten`, naming the forgets that did it. Any other id is a run, as before, so a forget's r- id still undoes it. The reply names the look. The recorded role's refusals name neither `detail` nor `claim`. `withdraw.targets` owns it | Elegant: the agent names the look as `remember look` does; simple: one owner, the existing refusals |

**Pay per change, A and B (8 November 2026; PAY-PER-CHANGE.md, FINDINGS).** Dan asked to "build a and b" and approved raising the recorded role's text by 408 characters.

| Question | Decision | Rule |
| --- | --- | --- |
| What does a `still` do to presence? | Restarts the decay clock from the last event's level, for what was believed then, and never raises it. No new constant | Simple |
| Who says how far it reaches? | The agent, `within_m`, required; no default range. The smaller of it and a stated `range_m` wins | Future-proof: any sensor, any setting |
| One claim for a stretch, or one per look? | One per look: `standing`, `as_of`, `forget` and citations work unchanged, and each claim holds its own look's time and files | Simple, future-proof |
| The subject of the claim | `place`, as `loci.looked` over an area | Elegant: the mirror of `not_seen` |
| What a still does not vouch for | Mobile and transient things, spaces, and what the look or the call names. `seen` beside `still` means that thing changed and the rest matched | Simple |
| Who owns what a still held? | `Presence.held`, written by `_replay` when the gate passes. The state's `checked`, `still_at` and the reply all read it, so a thing believed gone is vouched for nowhere | Simple: one owner |
| What the reply says of a look it cannot place | `unknown`, as the look note does, not "nothing remembered" (VISION §2) | Elegant |
| Several looks in one call | Only `still.from`, at most 50 looks; `look` per item deferred, with what reopens it (PAY-PER-CHANGE §3.6) | Simple |
| A new field for working state? | No: `note`, re-taught. The brief quotes the note written last, up to 600 characters | Simple, future-proof |
| Refuse a note that only states a pose? | No: loci does not read a note's words | VISION §2 |
| The fixed footprint rises | Recorded role 7,057 to 7,465, by Dan's go on 8 November. Default role 11,385 to 11,643: the same field and one clause, not named in that go, so it stands for Dan to confirm. Neither has a paid gate yet | Paid for by a smaller summary, if G1 shows one |
| The cost of a still | The stop rule (100 ms added at 2,000 stilled looks and 200 things) holds at the density the data shows (+59 to +70 ms, a mean of 2.4 things a look) and is broken in denser scenes (+139 ms over 30x30 m, +281 ms in a 16x16 m room, +656 ms with three sensors there). No cache is added: open for Dan | Simple, until a real mission needs it |

**Holding files to their hash, and naming looks by their files (8 November 2026; FINDINGS).** Two small changes from comparing loci with EMem (Vortx AI), asked for by Dan.

| Question | Decision | Rule that decided it |
| --- | --- | --- |
| Does a read trust a stored file? | No. `view` holds an image's bytes to the hash recorded when it was stored, and a file that fails is withheld and said to be damaged or missing. `loci check PLACE` does the same for every file. The bytes are synced to disk before the file takes its name, because the record that names the file is committed durably after it | Future-proof: "kept forever" has to survive disks and power cuts. Simple: one hash, already in the record, and no schema change |
| May a stored file ever change? | Only back to what its name says: a damaged or missing copy is replaced when the same bytes arrive again | Elegant: a file's name is its hash, so restoring it edits nothing the record says |
| What does a reply call a look? | Its files, when they name it and no other look. `remember`'s first line and `recall`'s `looks` rows; the id stays for a look with no file or a name another look holds, in `view`'s legend, in errors and in the map's caption, and always in `detail`. `forget observation=` takes the run's id from the `detail` of `remember` or `view` | Simple: one name, already accepted back. An id costs 16 tokens and a file name 3 (measured with cl100k and o200k), on every annotation for the rest of the context |
| Sign claims, issue receipts, keep a transparency log (EMem's core)? | No | Simple: one agent, one robot and one store have no second party to distrust, and the standard library has no ed25519 or BLAKE3 |

**Long-mission memory, first slice (7-8 November 2026; LONG-MISSION-MEMORY.md, built from LMM-PLAN.md, outside the repository).** Dan asked to "implement the plan
you built earlier": a plan that reconciled LONG-MISSION-MEMORY.md (written against `master`) with this branch, where most of its map model
already stands in `space.py`. A Step 0 landed the contract (the `view` forms, `remember.context`, the errors, the footprint gates), then four
lanes built to it (B the picture, C `loci view` and the brief's map line, D the context marker's reader and the look note, E the
field_bench plumbing), merged one at a time into `lmm/int`. The rows below are the plan's §7 as decided, taken because Dan asked for the
build and not one by one: every one of them can be reversed by his word. Nothing paid was run.

| Question | Decision | Rule that decided it |
| --- | --- | --- |
| Does the agent get a picture of its map? (revises AGENTS.md, VISION §4, LEDGER-AND-MENTAL-MAP §3.1: each carries a dated note) | Yes, on request: `view map=true` draws three orthographic panels of the same beliefs (from above along z, from behind along x, from the right along y) in one PNG; never a render from an arbitrary pose, never from pixels; numbers stay `recall`'s | Future-proof: models read images better each year, from the same beliefs. Elegant: `view` shows, `recall` measures |
| The fixed footprint rises | Accepted on the plan's projection as the gate: measured, the recorded role 6,851 to 7,057 characters (5,794 + 1,057 became 5,970 + 1,087: +206, about +38 tokens at the gate's 5.49 characters a token) and the default role 10,925 to 11,385 (9,748 + 1,637: +460, about +84); the cores stay under `CORE_CAP` 2,048. `FOOTPRINT_MAX` and `RECORDED_FOOTPRINT_MAX` moved to the measured totals and `DEFAULT_ROLE_DIGEST` was recomputed, in Step 0's commit. The paid probe P0 (the stage 1b gate probe, a few `codex exec` calls) was not run: the projection was the gate, and a live measurement of the footprint's cost is still open | Simple: one boolean form with three filters, the fewest words that teach it; the recorded text lost one sentence the recorded core already says |
| `view.look` stops being required; `one_target` widens to `view` | `contract.VIEW_FORMS` (form to the keys that go with it, like `RECALL_FORMS`) and `view.form_of`: a form is present when its key is present and not false; none or two is `one_target`, a key that does not go with the form is `invalid_field` at that key | Elegant: one table of forms per tool, and a contract test says the table and the schema name the same keys |
| What does the picture centre on, and in whose axes? | `near` is `self` (the default: the robot at its latest posed look in `map`), a thing (tried first) or a look; the robot's, and a look's that states a yaw, are the robot's own axes (`ahead`, `left`, `up`, heading up the page), a thing's and a yawless look's are the map's. The default radius is "all of it": the smallest holding everything drawn, the track and the centre, plus `scene.PAD_M`, at least `scene.MIN_SPAN_M / 2`. A centre with no place in `map` is `unplaced` (new); a name that is neither is `unknown_thing` | Future-proof and simple: draw in the agent's frame (Haiku mixed frames, FINDINGS 29 September) with one rule, "the axes of the centre", and no `up` field; no new tuned constant, only `scene`'s |
| Everything the picture leaves out | Counted and named in the text and `data`, never dropped: `beyond`, `unplaced`, `gone`, `spaces` (no box), `z_unknown`, `unlabelled`. One past time (`as_of`, recall's meaning) is in; two times are not | Future-proof: nothing silently missing; simple: one time, as recall has |
| What is the image library? | The standard library: `raster.py`, a PNG writer (`zlib`, `struct`) and a 5x7 bitmap font, a leaf that imports nothing from loci; deterministic bytes (the same call gives the same PNG); no dependency | Future-proof (no dependency to break), simple (CI without extras). JPEG decoding is needed only by the deferred drawn-frame piece |
| Does the picture get a cache? | No. 0.2-0.4 s on the scenario and the house world, 1.57 s worst on a synthetic 100-look place with `radius_m` 10 (finer coverage cells); the plan's stop rule was 3 s | Simple: no cache without a slow case |
| The loop records a new fact: the agent's context restarted | `remember.context: "began"` (default role only; the recorded role refuses it as `unknown_field`, "the loop's"): a `loci.context` claim on `self`, value `began`, citing no look; its `recorded_at` is the cursor, so a replay's dataset clocks cannot empty the note. Written by whoever saw the restart (the loop after a compaction, or a default-role agent of itself), never inferred; alone it makes no look; with `look` it is `invalid_field` at `context`; the recorded role's `forget` never withdraws it (`claims.RECORDED`) | Future-proof: a claim survives restarts and is attributed, any host; simple: loci never guesses at a compaction |
| The default role's `remember` reply gains a line after a marker | `Memory here, not seen since your context began: ...`: the believed things in the new look's cones (`cones.held`, nearest first) that no claim has touched since the marker, each at most once per context (the server's session memory, reset by a newer marker, never written: a restarted server lists again once), at most 3 and a count; `Memory here: unknown (...)` once per context for a look with no pose or no sensor; `data.memory_here`. No position, no distance, never "is here" or "absent". Never in the recorded role | Simple: nothing until a marker, and no new call; elegant: it rides the call the loop already makes and only filters what the reply derived |
| The wake-up brief | It ends with `Map: view map=true draws it from above and two sides.` when anything is placed in `map` (`data.map`); "changed since your context began" is dropped | Simple: the brief is the pulled re-orientation, where a lesson survives a summary; FINDINGS (16 October, the core on Claude): pushing the bearings after a compaction "adds nothing measurable here", as on calibration-2, and the section would differ from "Changed lately" only when the lost context was short |
| `loci view` returns as a CLI command | `loci view PLACE [JSON\|-] [--out DIR] [--json]`: the text, and each image written to `--out` (`map.png`, or a look's file under its base name) with `Wrote DIR/NAME (N bytes).`; without `--out`, `N image(s) not written: give --out DIR.`; the bytes equal the MCP server's | Elegant: the same tools in Python, the CLI and MCP |
| Today's `recall route` (a fewest-hops search over `connects`; VISION: loci never plans) | Unchanged. The recalled trip (region runs and the track) is deferred; replacing the answer rewrites the worlds' test F (`test_routes_respect_closures`). Still the owner's decision | Simple: an existing form does not change in a slice that does not need it |
| Areas without sightings, the robot's `in` between records, absence and containment | As built, now stated: a name makes a thing (`name_or_make`, one `loci.name` claim); the robot's `in` holds from its `region` claim until the next; absence only from the agent's own `not_seen`; a space the agent sized is drawn as its box. `form` for lines and areas, area extents and room sizes read from members, and the explorer's drawing of five roles are dropped | Simple: one identity mechanism, no field without a reader; MEMORY-INTERFACE §10 and STORE §12 (17 October): free space and room size are not read from things, and new geometry needs a win in the agent's loop first |
| Deferred, each with what reopens it (LMM-PLAN §6.3) | Two-time map (a run shows the map used in most runs); memory drawn into a stored frame (the same, and an optional decoding dependency); the recalled route and the places hierarchy (`region` and `in` on most annotations); a multi-session field template (the paid runs show an effect worth confirming; admission first); containment-aware absence (a loop run shows a wrong `gone` from a look over a room) | Simple: each waits for the evidence that would make it earn its words |
| How is it measured? | Free checks F1-F7 (FINDINGS, 7-8 November; TESTING.md); paid, written and not run: P1 the look note alone (`run quick --arms loci,loci-notes,none`, about $14-25) and P2 the map alone (the base against this branch, `loci`, about $11), each on Dan's go with `--allow-paid` and `--budget-usd`. field_bench gets the arm `loci-notes` (`look_notes = true`: the loop writes `context: "began"` on the first look after each compaction and carries the `Memory here` line in that look's packet as `memory`) and `map_calls` and `view_calls` in `writes` | Simple: one piece an arm, `none` in the run; the scripted agents never look at images, so free checks cannot show use |

Contradictions the lanes met against the plan, resolved:

| Question | Decision | Rule that decided it |
| --- | --- | --- |
| Does a place holding only a note have the brief's map line? | Yes. Its first look is the origin, placed in `map` at (0, 0, 0) (STORE §12, 19 October), and "anything is placed in `map`" reads as `around` does (a look's body in `map`, or a thing's place there); the plan's test expected no line on such a place | Simple: one reading of "placed in `map`" for the brief and the picture |
| What does `z_unknown` list? | Every drawn thing with no stated height (the scenario's sofa, mug and stool; the plan expected the sofa), each on the floor from the sides | Simple: the text and the data say what the image shows |

**The review of the first slice and its repair pass (8 November 2026; FINDINGS' top entry).** An Opus review of `lmm/int` at f2837f6 found
two drawing bugs, a flake and legibility defects in the picture, plus three smaller issues. One repair pass decided the following.

| Question | Decision | Rule that decided it |
| --- | --- | --- |
| Who owns a box's footprint in the picture? | `geometry`: `body` and `corners` are public, and the picture takes each panel's half-extent and corners from them and its turn from `level`. `picture_frame` no longer re-derives them, and a w-only robot body is a square, as the explorer draws it | Simple: one owner; the copy drew every box as a square from the sides |
| The image's layout | One PNG 480 px wide. The top panel is square; the two side panels are strips under it at the same scale, each cropped to the heights it draws plus padding (64-480 px). This replaces the plan's three square panels side by side | Simple: the same content in about a third of the pixels; the 2R side windows were two thirds of the image and carried a 40 px strip |
| Labels | A 5x9 font with descenders. Each label sits on a white box at least 6 px from every mark, tick label and other label, at the first free spot of eight around its mark; one that fits nowhere is listed in `unlabelled` | Future-proof: whatever a reply prints is accepted back as an id, so a printed handle must read back unambiguously |
| Grid and ticks | Steps of 1, 2 or 5 x 10^k with lines at least 15 px apart, chosen by the picture (a rendering rule, not a belief constant); `scene.grid_for` stays the explorer's | Simple: a reader counts round steps |
| Fog with no sensor stated | None is drawn, and the text says `No look states a sensor, so what was seen is unknown: no fog drawn.` | Simple: a layer that is grey everywhere carries nothing; the text says unknown as unknown |
| Where it has been and what is gone (Dan: "where it's been, what's changed over time") | The track is shaded from light grey (oldest) to black (latest). Things believed gone (presence under `P_GONE`) are drawn as dashed light outlines at their last box, labelled in grey and named under "Believed gone". `data.gone` lists `{id, at, px, labelled}` (it listed handles). No new belief constant | Future-proof: the same beliefs, drawn; two-time maps stay deferred |
| Drawing time | Every loop bounded by the canvas (a circle is clipped); no schema minimum for `radius_m` | Simple: no contract change; time is bounded by the image size |
| The note and the headline | When the look note names a thing, the headline's `In the cone, not mentioned` clause and `data.in_cone` leave it out | Simple: each thing said once |
| A look's printed form | `Look.label` (`r-... (k12.jpg)`), used by `Looks.recent`, the remember reply and the picture | Simple: one owner |
| Who writes the context marker when the loop records and the agent annotates? | Dan's decision, 8 November: the host. Whatever runs the agent and sees its context restart (a compaction or session-start hook) writes it through the CLI's default role, attributed to itself (`echo '{"context":"began"}' \| loci remember PLACE - --producer host`, documented in docs/agents.md); the loop's server still may. The agent's `--recorded` server keeps refusing it (`unknown_field`): no contract change, no footprint rise | Future-proof: attributed to the party that saw the restart, nothing inferred. Simple: no new field in the recorded role, whose text every request carries |
| Which frame does the map picture draw? (P2, 8 November: field_bench's loop poses in a frame named `pose`, and all 11 live map calls answered `Nothing is placed in map`) | The world frame of its centre: the frame of the robot's latest look posed in a world frame (`claims.is_world`: `map` or any frame a writer named, not a view frame nor `wgs84`), a thing's, or a look's. With no `near` and no posed look, `map`. The text names any frame but `map` (`Map in frame pose as of ...`); `data.frame` holds it; what lies only in another frame is `unplaced`. The brief's map line appears when a look is posed in a world frame or a thing is placed in `map`; `unplaced` says "a world frame" | Future-proof: loci keeps any frame a robot names, so the picture must not assume one name. Simple: one rule, "the frame of the centre", the one the axes already follow |

**The architecture simplified (7 November 2026; one owner per concept, from ARCH-PLAN.md).** Five lanes moved shared names to their
owners and split three modules that had grown by accretion; the tool texts, replies, error codes, CLI and the record on disk did not change
except where a row says so.

| Question | Decision | Rule that decided it |
| --- | --- | --- |
| Who owns the vocabulary of what a claim may say (frames `map`, `wgs84`, `view`; the name words; the position forms)? | `claims.py`; `looks` and `placement` stop defining or re-exporting it, and the canonical, annotate, capture and locate readers ask `claims.forms_in` | Simple: one owner, and the write layer no longer imports a beliefs module for its own vocabulary |
| What is the one owner of a body's shape, and does containment honor a space's yaw? | `geometry` (`geometry.contains` turns a rect by its yaw, a disc by its radius); `space` asks it, and `placement.extent` and `placement.inside` are deleted, so a yawed corridor holds what lies along its axis | Future-proof: areas and passages are new bodies in one place. This changes the answers of `in` for a yawed space, which were wrong |
| Where does "names no thing" live, and what does it offer? | `identities.unknown_thing`: handles sharing the reference's kind slug (a handle's stem is cut at its last dash, so 4 to 6 hex digits work), else the latest ten; the wording is the remember path's, "nothing is remembered as X", in recall, forget and the explorer | Simple: three copies with three messages and two suggestion rules become one |
| What does "the latest" mean when a reference names no thing, and who owns it? | `Beliefs.latest_things` (`Identity.latest`): the canonical handles by their last claim's `(t, recorded_at, id)`, newest first, each thing once (an alias is its thing); `remember`, `forget`, `recall` and the explorer all offer from it, and the explorer cuts the offer at its own five | Simple: the record-order scan in `Cache`, the claim-time lambda in `asking` and its copy in the explorer were three readings of one question |
| What does `near` mean when it holds two position forms (x/y with lat/lon, `id` with a point)? | `asking.target` refuses it (`invalid_recall` at the near, naming the forms) in `recall` and `looks.near` alike; it used to read one and ignore the other, and the two readings differed | Simple: one reading; loci never picks between two places the agent gave |
| What body does a space have when it is asked what it holds, and where is a space that moved? | `Spaces.extent_of` builds the space's body as `Beliefs.box` builds any thing's (its fused size and its yaw, not its latest size claim), at the place it had just before the time asked; `in` and `contents` use its latest place. A space is never in itself, nor a change inside itself | Simple: one body for a thing, whether it is drawn, measured or asked what it holds. This changed answers in two cases the reply snapshot did not hold (the review found them): a space stated at two sizes holds what lies in the fused one, and `changes_since` with `in` a space that moved counts what arrived where the space was then |
| Where are `remember`'s fields described, and who checks a call's types? | `contract.REMEMBER_FIELDS` beside the `REMEMBER` schema, one `Field(holds, look, loop)` a field: whether it makes a call non-empty (with and without `look`), whether its content makes a look, and where the loop records it; `NEW_LOOK`, `AGAIN`, `MAKES_LOOK` and `RECORDING` are derived from it. The schema checker is `validation.py` in the contract layer, and a tool's refusal code is data (`contract.SCHEMA_REFUSAL`); `observation` only compiles a remember | Simple: a new field touches its schema node, one table row, its text and its compile; a contract test says the table and the schema agree |
| Where is the table of recall forms, and who checks a question's types? | `contract.RECALL_FORMS` (form to the filters it takes, in precedence order) sits beside the `contract.RECALL` schema; `questions.ANSWERS` has one entry per form; the schema is the one type check, and what is left in `asking` are the checks it cannot make (a filter the form cannot take, `radius_m` without `near`) | Simple: a new form touches the schema, one table row and one answer, and a contract test says the three agree |
| How are the modules that grew by accretion split? | `memory` into the facade, `cache` (the record as last read and its beliefs) and `withdraw` (what a `forget` withdraws); `looks` into the types and index and `poses` (building them from the record); the remember reply into `remembered` | Simple: one concept per module, each well under 500 lines; behavior is unchanged |
| Does the explorer read the ledger itself? | No: `explore_data` asks `Ledger.first_started` and `Ledger.latest_recorded` and imports `identities.IDENTITY`; the record's queries are the ledger's | Simple: raw SQL and copied constants outside their owner went stale in turn |
| What is the contract the tests keep? | The e2e suite: a change is done when `pytest e2e` is green. Units guard laws and boundaries e2e reaches poorly (schemas, triggers, fusion and geometry laws, the explorer's JSON, the wiring); a unit that pins an internal a refactor removes is deleted with it, and belief laws reach beliefs only through `tests/beliefs_kit.py` (`derive.derive` + `questions.answer`) | Elegant: one bar for "done", and a refactor does not fight tests of its own internals |
| Does the `recorded` bool become a role table? | No; it stays a bool until a third role exists (decision D would add one), when a `contract.Role` table replaces it | Simple: today a table would replace one bool with three booleans that are always equal; revisit at decision D |

**Stage 1b repaired (20 October 2026, after the one Opus review of the whole of 1b).**

| Question | Decision | Rule that decided it |
| --- | --- | --- |
| How is a folder judged when two servers make one place? | From one listing taken once: is there a `place.json`, is anything else in the way; `place.json` is published by an atomic rename; stale drafts are removed only after the place stands; a failed publish closes its ledger | Simple: one look at the folder, one decision |
| A `ledger.sqlite` that is not loci's? | Read before anything is written: a non-database or a database without loci's tables is `unsupported_schema` and the file is left untouched (no WAL switch, the connection closed) | Future-proof: nothing is written to a file until it is known to be empty or loci's |
| What may the recorded role's `forget` withdraw? | Only its own annotations: never `loci.pose`, `loci.mounts` or `loci.setup`, never a claim another producer wrote; the reply says how many it `kept`; when nothing named is its own, a teaching `invalid_field` | Future-proof: the loop's record survives the agent's corrections |
| A name after `same`? | Every name the agent gave any member resolves to the joined thing (`recall id`, `what`); a name two things share goes to the latest | Simple: VISION §5, every word the agent used finds the thing |
| A distance between two things with heights? | The 3D number stays, and the horizontal centre to centre distance is always given too (`horizontal_m`; equal to `centre_m` without heights) | Simple: a ground robot's question is horizontal; one extra number, no form |
| A source with no pose? | Keeps the default role: the agent writes its looks (`field_arms.loci_role`, the one owner) | Future-proof: the loop never invents a pose it does not have |
| A memory server that did not connect? | Ends the run (`mcp_failed` at init), never a silent `none` | Future-proof: an arm is what its name says |
| 1b's verdict? | Fixed before the run (`stb_stage1.py --rule 1b`): loci - `tape` at least -0.05 on the fixed lost-evidence set and on all memory questions, compactions at most 1.1x `tape`'s, input tokens at most 1.2x | Simple: non-inferiority, as §5.5 set it |
| The family admission's verdict? | Against each `tape` variant side by side, with world-seed cluster intervals and characters read beside accuracy; ties by construction stated | Simple: the strongest scribe decides, not the weakest |

**Stage 1b built (19-20 October 2026; AFTER-THE-KILL-RULE.md §10).** Three lanes built the recording fix from one contract: loci's recorded
role (lane A), the glue in which the loop records (lane D) and the stage 2 family admission (lane F).

| Question | Decision | Rule that decided it |
| --- | --- | --- |
| What is the agent's server? | `loci serve PLACE --recorded`: stage 1's tools with `remember` cut to annotations (`look` required; a recording field is `unknown_field`), the gate's texts exactly (6,851 characters, 1,247 tokens over `none`), `not_seen.near` sent as a plain object; `--files` accepted and ignored | Elegant: the agent's tools carry only the agent's job |
| How often is a rewrite said? | Each kind once a `Memory` session (a kind is the rewrite and the field, positions and values removed), across all four tools; `data.normalized` lists every one; a kind counts as said once its reply lands | Simple: no change to the note producers |
| The recorded reply? | No things in the cones (`data.in_cone` an empty list, so the shape holds) | Simple: `view` and `recall looks` give cone information on request |
| Two servers create one place? | Race-safe: the ledger made in one transaction under SQLite's lock, WAL set with a bounded retry (`BUSY_S` 30 s, `RETRY_S` 0.01 s), `place.json` written last by rename; a folder holding only a place being made is joined, a `place.json` with anything else still refused | Future-proof: two processes of one robot start together; a half-made place completes |
| What does the SpatiotemporalBench loop record? | Each served frame through `frames_feed.py --record`: `setup` once (body, camera fields of view from its intrinsics, mount), then `remember {files, time, pose}` from the header before answering, a `mounts` pitch only when the camera's pitch changes; a refused record ends the case. The feed starts before the agent's server | Simple: recording is mechanical; a look exists when the model has its frame and never before |
| The field and VSI loops? | The session records each look before delivering the packet (pose with the odometry's doubt, camera from its intrinsics); a refused record is journaled and stops the run | Future-proof: no silent hole in the record |
| Benchmark arms? | `loci` is 1b; stage 1's agent-writes arm stays as `loci-s1`; `tape` unchanged | Simple: one arm per memory design |

**Stage 1b approved (19 October 2026, late night; AFTER-THE-KILL-RULE.md).** Stage 1's kill rule fired: the agent writing every look cost
twice `tape`'s tokens (the per-look call and the footprint's lost room) while a second look at stored frames recovered most of the lost
evidence. Dan approved the recording fix and its rule changes, to take effect when it is built; the claims layer's fate waits for stage 2's
families.

| Question | Decision | Rule that decided it |
| --- | --- | --- |
| Who writes a look? | The loop, through loci's existing `remember` in its own `loci serve` (the files, the time and the pose it reports, attributed to it); the agent annotates looks it judges worth it, citing them. This reverses the 19 October rule that the agent writes the files and the pose after every dump, and "the agent is the one writer" | Simple: recording is mechanical (the agent copied the header's pose in 2,437 of 2,437 looks) and costs the agent a call a look; one write path, one place, two attributed producers |
| What does the agent's server offer? | A `remember` without the recording fields (a serve option), with `look` required; replies that say a rewrite once a session and name cone items only on request | Elegant: the agent's tools carry only the agent's job; the footprint sets the room before every compaction |
| Is the claims layer kept? | Whole for now (B); stage 2's families, admitted by scripted agents and compared live, decide between B, §7's pre-registered shrink (C) and retiring it (D) | Future-proof: decide where structure can show itself, not on a benchmark answered by naming a frame |
| Does 1b reopen "one agent, MCP only"? | No: one agent, reaching loci only over MCP; the loop is not an agent and writes through its own `loci serve` | The decision as made |

**Stage 1 of the ledger and the mental map (19 October 2026; LEDGER-AND-MENTAL-MAP.md).** After round 1 showed that agent-written
annotations alone do not beat no memory (per-look writes inflate the context and cost extra compactions; stored positions are rougher
than a second look at the frame), Dan chose a redesign: one MCP server, one agent; every sensor dump written as a look (the files kept
byte for byte, with time and the robot's pose) with the agent's lean annotations; beliefs derived from them; a 3D mental map derived
from the beliefs, for people in the browser; numbers and stored files for the agent, never renders. Five lanes built it from one shared
contract (§3.1, §5); one independent review of the whole build and one repair pass followed (FINDINGS, 19 October).

| Question | Decision | Rule that decided it |
| --- | --- | --- |
| What is the record? | Looks (one sensor dump: its files by content, its world time, its sensors), immutable, in an append-only `looks` table; and annotations that cite them (a `look` column on claims). The pose is a claim on the look, so it can be corrected | Future-proof: a better model re-reads every look |
| Who writes a look? | The agent, in the `remember` that annotates it; `attach` is removed, not aliased. A call with `look` annotates an earlier look again (its claims carry that look's time); a call holding only `setup` is a declaration, not a look | Simple: one writer, one call per dump |
| Does loci read pixels? | Never: it stores files, indexes them by the agent's numbers, and returns them as stored (`view`, at most 2 images a call, MCP ImageContent and no structuredContent) | Dan, 19 October; VISION §2 |
| Where is the world frame? | `map`, the robot's own. The first look (by world time) whose pose is omitted or only lat/lon puts the body at (0, 0, 0), yaw 0, exactly: +x its first facing. Poses the loop reports are taken as given in `map`. A later look with no pose, or a pose with a position and no yaw, keeps its relative positions in its own view frame | Simple: one frame for every robot (Dan: "the robot starts at 0,0,0"); future-proof: no guessed geometry |
| Which way do angles turn? | Yaw anticlockwise (90 is left); pitch up positive (the negative of REP 103's); roll right side down positive; applied yaw, then pitch, then roll | Delegated by Dan: the robotics convention, so agents and robot software agree with no conversion |
| Does a compass align +x with north? | No: +x is always the first facing; `map` and `wgs84` are joined by the looks that hold both (the rotation from compass readings, else from two or more links spread wider than their doubt); north is never re-anchored | Delegated by Dan: one rule for every robot; a frame that never moves when a compass appears |
| How are sensors stated? | Once, by `setup` (field of view, an optional range, a mount on the body); the latest statement of each sensor wins and the body is replaced when given; `mounts` overrides a mount for one look | Simple: a car's several cameras, a gimbal and a wrist with one mechanism |
| What range has a sensor that states none? | Unbounded: its cone reaches as far as the agent's numbers do; occlusion is unknown either way | Simple: no tuned constant |
| What is "clear"? | Only space the agent stated `free` at the latest look at or before the time asked, with no believed thing's 95% shell in it. Inside a look's cone with nothing recorded is "no recorded thing" (occlusion unknown, the looks to open listed); in no cone is "unknown" | Future-proof and safe: silence is not a look (17 October) |
| What does the agent write each dump? | The files and the pose; then only what it judges worth remembering: new things and changes. Unchanged things need nothing: the files keep them | Dan's rule; round 1's measured cost of re-listing |
| Two estimates of a thing from one look? | One estimate per (look, thing): a re-annotation replaces the earlier claim of each attribute in the beliefs (the latest recorded per look, canonical subject and attribute; notes, `not_seen.near` areas and identity pairs are keyed by value and add); `known_at` keeps the history | Elegant: a second look corrects, never double-counts |
| What are a thing's size and yaw? | Stated with doubt; sizes fuse per dimension by inverse variance (else the latest), a box's yaw fuses modulo 180 and is resolved through the look's yaw like a relative position | Elegant: the same fusion as positions |
| What does `recall` measure? | `distance` (centre to centre and box to box with doubt: hypot of the two sigmas; box doubt from a fixed-seed sample of the doubts, `SAMPLES` = 400, a stated limit) and `looks` (the looks whose cones held a place or that annotated a thing, and the place's three states). `path` and `closest` are stage 2 | Simple: stage 1 is "find the frame, look again" |
| What is a believed thing? | Placed, not a space, and present at least `P_GONE`; a mobile thing's shell uses its doubt at its last sighting, not its growing doubt now | Simple: the existing threshold; a person unseen for minutes must not swallow the map |
| What is "in a camera's cone"? | A pinhole pyramid for a field of view under 180 degrees (an angular wedge at 180 and above), tried on the floor and at the sensor's height for a place with no height; one owner (`cones.py`) for every reply. It is a place to look again, never a sighting or an absence | Elegant: one cone test; future-proof: the cone matches the frame |
| What time does a look without `time` get? | The record's own clock (the latest stated world time plus the real time since it was written; the wall clock only on an empty record), and the reply says it stamped it. The record's clock comes from stated look times and look-citing claims only, never from `setup` or a stamped time | Future-proof: a replayed or dated world keeps its clock (the review found one stamped call decays a past-dated case's whole memory) |
| A time without a zone? | Read as UTC, said in `Normalized:` (it replaces the 18 October refusal) | Simple: one reading under the record's UTC clock; fair: the `tape` arm reads them so too |
| A file named by its stem or label? | Accepted when exactly one file has that stem (`k12` for `k12.jpg`), in `files` and wherever a look is named, said in `Normalized:`; `not_found` lists the nearest names | Elegant: what the loop's header shows is accepted back |
| How many tools? | The same four, `remember`, `recall`, `view` and `forget`, with or without `--files` | Elegant: `view` reads the place's own files, so a server never names a tool it would refuse |
| How does a person see the map? | `loci explore PLACE`: a read-only page on 127.0.0.1 (standard library `http.server`, `Memory.open_readonly`, a `read_only` error for any write, no file created in the place), three.js from a pinned CDN, the scene JSON of §5, at any world time and any knowledge time | Dan, 19 October: "I want to explore the 3d mental map the agent is creating"; simple: no build step |
| Does the agent get renders? | No: numbers from `recall`, stored files from `view` | Dan: "we don't need the agent to use it"; no measured gain from rendered maps; images cost context |
| What happens to old places? | `place.json` moves to schema 3 and the ledger to schema 2; a schema-2 place is refused (`old_place`: open it with loci at commit 6832db6), a schema-1 place as before | Future-proof: no silent misreads |
| What are a benchmark's arms? | `loci`, `tape` (the frames the agent was served on disk, `frames` and `notes` tools, general instructions with loci's two triggers), `none` and `context`; they differ only in which memory is attached. SpatiotemporalBench's frames feed copies each served frame into `{store}-frames`, a sibling of the store holding only frames already served | Delegated by Dan: the fair "frames on disk plus notes" baseline (VISION §8); without it a loci gain could be the frames alone |
| The fixed footprint? | The four tool definitions as sent plus the core measure 10,923 characters; measured in the paid smoke they add 2,076 tokens to the first request over `none`'s, within §4's 2.5k target. No field was dropped | Simple: every field earns its place, measured on the wire, not estimated |
| A pose correction that would loop? | A `from` (or `"same"`) that chains back to its own look is refused at write time; a call that leaves any look without a usable pose says so in its reply | Elegant: refuse the cause, report the effect |
| What says a pose faces a known way? | A fact of the pose (it stated a yaw or a compass), never the size of its doubt: a chain whose yaw doubt grows large still faces | Simple: one meaning per value |
| A remember that names a pose as JSON text? | The object it spells (a slip with one reading), said in `Normalized:`; `object` is listed first in the `pose`, `sensor` and `looks.near` unions, for hosts that keep only a union's first type | Future-proof: any host's dialect lands |

**Plug-and-play rebuild (18 October 2026; PLUG-AND-PLAY.md, BUILD-PLAN.md).** loci became a memory any agent plugs into with one `mcp add`
line. The agent is the only writer, over four tools, and the old photo-and-pixel machinery is gone. Dan approved the design the same
day: the tool names, dynamics as the agent's call, deleting the pixel geometry and the tracker, and leaving patterns by time of day
out of this build. Measured at the build: the acceptance suite of synthetic worlds passes on seeds 1 and 2 (FINDINGS, 18 October).

| Question | Decision | Rule that decided it |
| --- | --- | --- |
| What are the tools called? | `remember`, `recall`, `forget` and `attach` (Dan, 18 October) | Elegant: named for what an agent wants, so it reaches for them when its task needs memory |
| Who says how a thing changes? | The agent: each thing has a dynamics class (`fixed`, `movable`, `mobile`, `transient`), `movable` by default. A door or a traffic light is `fixed` with a changing state; `transient` is for conditions that come and go (spills, weather, roadworks) | Simple: one judgement the agent already makes, and a default |
| What is deleted? | The pixel geometry (cameras, projection, ground, floor, extent), the tracker, the digest, presence by looks, trust, producers, the toolbox, the feed, the pipe, the hooks, and the old server | Simple. Future-proof: the agent is the one writer, so nothing that turns pixels into places belongs in the memory (the 17 October rule below, carried through) |
| Patterns by time of day? | Deferred. Usual places by share of stays are kept | Simple, until the core works |
| What happens to old places? | `place.json` has `schema` 2. A schema-1 place is refused (`old_place`); the tag `pre-plug-and-play` opens it | Future-proof: no silent misreads |
| What does the record hold? | Values as the agent said them. Relative positions (`ahead_m`, `left_m`), lat/lon and default doubts are resolved when beliefs are derived | The three-layer rule: nothing derived is ever written into the record. A withdrawn pose takes its relative positions with it |
| Two time axes? | `as_of` (world time, any time, also after the last observation) beside `known_at` (record time); `recorded_at` in a reply keeps full precision so it can be passed back | Future-proof: "what did I believe then" stays answerable |
| How is identity corrected? | `same` and `different` pairs; the latest of the two wins per pair, `different` undoes a join and blocks the duplicate hint. The agent judges identity; loci hints | Simple: one identity mechanism, and VISION §2's split |
| What is accepted as an id? | Handles and names. An unknown name makes a new thing; an unknown handle-shaped id is refused. A handle's hex part holds a letter, so `bay-0012` is a name | Elegant: what loci prints is accepted back |
| What is `self`? | The agent's body, not a thing: it has poses, regions and notes, never `seen` | Simple |
| Are attached files duplicated? | No: evidence is deduplicated by content, so the same bytes keep one id and attach and citation never fail | The ledger's append-only rule (a second row with the same hash is refused) |
| What is a space? | A target of a region, an `in` or a `not_seen.in`. A look covers a space and every space inside it | Simple: coverage needs no list of kinds |
| How are routes measured? | In hops over `connects`; a node is blocked by a state word or a present thing that `blocks` it. Metres are open | Simple, for now |
| Where do benchmarks live, and what are the arms? | `benchmarks/loci_bench`, a separate uv workspace member that talks to loci only through `loci serve` (checked by AST). The arms are `loci`, `none` and `context`; `loci-noread` and `loci-rule` are dropped. No benchmark adds loci text: the core alone teaches loci | Future-proof: the boundary is the product's own interface, and a benchmark's glue never shapes the memory. Simple: arms differ in one thing, whether loci is attached |
| What do the tests prove? | An acceptance suite (`e2e`) of four synthetic long-horizon worlds (house, warehouse, airspace, roads) with a scripted noisy agent against a real `loci serve`: fidelity rises, moves are flagged, persistence follows absences, coverage and routes are right, duplicates are hinted, memory survives a restart. Thresholds were set once from seed 1 against the rule text and frozen; seed 2 confirms | Future-proof: the contract is tested through its own interface. Simple: free, fast and parallel |
| What does the build give up? | Places are only as good as the agent's estimates: the pixel geometry's measured sharpening (about 0.27 m at one sighting to about 0.11 m at six to nine, FINDINGS 15 October) is gone, and precision-weighted fusion of the agent's stated doubts keeps part of it. Identity, counts and "gone" rest on the agent's judgement, helped by hints | VISION §2: the agent perceives and judges; loci remembers and fuses |

**loci's clock follows its record (19 October 2026).** SpatiotemporalBench dates each case on a random day of 2026, in local time; 13 of
the 16 cases chosen for the 25k-compaction test lay 17 to 288 days before the wall clock. Under the default now of
`max(latest t, wall clock)`, an agent that stamps what it sees with the frame's clock reads its whole memory as months old. Shifting
the benchmark's dates would change its graded clock answers. Dan approved the loci-side rule.

| Question | Decision | Rule that decided it |
| --- | --- | --- |
| What is "now" when a recall gives no `as_of`? | The latest world time in the record plus the real time since the observation holding it was written (it replaces `max(latest t, wall clock)`). For a robot that stamps what it sees as it sees it, that is the wall clock; for a replay, a simulation or a dated log, that world's own clock. A backfill (an older world time written later) does not move it | Future-proof: any world's clock works, and benchmarks need no anchoring (VSI and the field keep theirs, harmlessly). Simple: one sum over the two time axes the record already holds; no constant |

**The write path after the first paid runs (18 October 2026).** A live agent sent loci forms the schema did not take: loci refused
22% of its remembers in the field and 9% on VSI, and the agent abandoned 18-38% of those, so 57 observations were lost (FINDINGS, 18
October). Dan decided: rewrite what has one reading, make a redundant `same` a no-op, keep positions without a pose in their own
view frame, and add no pose guidance to the core.

| Question | Decision | Rule that decided it |
| --- | --- | --- |
| Does loci refuse a call it could rewrite? | No. A form with one reading is rewritten into the canonical one before validation (`canonical.py`): a copied `request_id` dropped, one object where a list is meant wrapped, `sigma_m` or `frame` beside `at` moved in, a thing's `note` made its description, a `state` over 80 characters cut with its full text kept in the description, `radius_m` inside `near` moved beside it, a plain scalar under no field's name made an attribute. The reply names every rewrite (`Normalized: …`, data `normalized`); the record holds only the canonical form; a remember is still all or nothing | Future-proof: any agent's dialect lands. Simple: one module in front of the schema. A near-miss of a field (`dynamic`, `notes`) is still refused, so a typo is never filed away |
| A `same` of a pair that is already one thing? | Nothing is written for it, and the reply says "already one thing" | Elegant: saying a true thing twice is not an error |
| A `different` of a joined pair? | A known handle stands for itself, so `different` undoes the join (the 18 October decision above; the code had refused it) | The decision as made |
| A relative position with no pose (or no heading)? | Kept in that observation's own view frame, `view-<run>`, the viewer at its origin facing +x. Frames are never fused, so nothing seen from two views is placed as one; duplicate hints between frames fall back to the shared container; a view frame's first estimate is not an arrival, so a thing's `in` and `on` survive. The core gets no pose guidance: an agent that wants one frame names its own | Future-proof: a robot without odometry still remembers what it sees. Simple: no guessed geometry, so no confident wrong places |

**After the whole-build review (18 October 2026).** An independent review of the whole rebuild found it met the plug-and-play
goal and found twelve defects; one repair pass fixed them (FINDINGS, 18 October). These are the decisions it settled.

| Question | Decision | Rule that decided it |
| --- | --- | --- |
| What is "now" in a simulated or replayed world? | The benchmark anchors its clock to the wall clock when a run is prepared (`run.json` `anchor`); packet times are anchor plus mission seconds, and replays shift their keyframes to start there. loci's default now stays `max(latest t, wall clock)` | Future-proof: a real robot's clock is the wall clock, so the benchmark matches the product, and loci keeps one rule. A world stamped in the past made a live agent's memory look days old |
| When are a remember reply's hints judged? | At the observation's own time, not the wall clock | Future-proof: replays and backfilled observations get the same hints as live ones |
| How are words matched in `what=` and in hints? | Casefolded Unicode words (any language), with singular and plural mapped to one token by a short suffix table | Future-proof: any language and the common English plurals. Simple: no stemming library |
| How large may a number be? | Metres within 10,000 km, headings within 10,000 turns either way (an unwrapped yaw needs no wrapping), a heading doubt within 360 degrees. Fusion clamps the variance, and a remember whose reply fails rolls back, so `tool_failed` means nothing was written | Future-proof: no value an agent can send poisons a place |
| Two `loci serve` processes on one place? | The claim list follows the record: each call compares the ledger's tip and re-reads after another process wrote; a write takes SQLite's write lock and mints handles under it | The cache rule: anything faster than the record is a cache that follows it. Future-proof: Codex's `mcp add` is global, so two sessions on one place is the normal case |
| What does a too-long detail reply drop? | Lists, halved longest first, with the counts in `trimmed`; histories keep their newest entries. Ids, handles and times are never cut | Simple: the agent always learns its refs |
| How is τ computed? | In one pass: the `gone` events come from a replay at the τ of a history without `gone`. In the worlds that moves p by at most 0.011 | Simple, until a mission shows the difference matters |
| What does a benchmark's MCP config give loci? | Nothing beyond its install line: only the field server is marked `alwaysLoad`; loci relies on its own tool `_meta` | Dan's rule: the loop that feeds the agent never helps loci, so the benchmark measures loci as it ships |
| A thing with one stay in a space: is that its usual place? | Yes, shown with its count (`1 of 1 stays`) | Elegant: the count says how much the share rests on |

**loci stays a memory store; sensor processing is another tool's job (17 October 2026).** Over two days the work drifted
into sensor processing: a MapAnything depth producer, a per-photo floor calibration, a guard tuned to that model's bias, and
real-photo scripts to measure them. Each step was careful, but none of it is memory. Its value to the agent's mission
answers was never measured, and the producer was rebuilt three times. Dan: loci should stay "a spatiotemporal memory store
first and foremost, not a sensor data processing library".

| Question | Decision | Rule that decided it |
| --- | --- | --- |
| What is loci's lane? | Evidence, claims and beliefs: keeping what was observed, fusing it with honest doubt, answering spatio-temporal questions fast, and the agent-facing interface | VISION §1-2. Future-proof: sensors and models change, but claims with doubt do not |
| What may loci compute? | Geometry over claims, which is needed to turn them into places: a box with its camera's pose and a declared ground gives a place, and a depth claim is read at a box. Frozen as it stands: no new tuned constants without a win in the agent's loop | VISION §2: loci fuses. Simple: what is there earned its keep (FINDINGS, 16-17 October) |
| What may it not do? | Run models on pixels, calibrate a model, or decide a model's trust from its pixels. Those are a producer's job, in a separate tool, which writes claims with stated doubt through `claim`, `add` or `feed` | VISION §3: processing modules are optional producers; swapping one changes no schema or caller |
| What happens to the existing add-ons? | They moved out of loci's repository on 17 October to their own folder, `loci-perception` (`vision/`, MapAnything motion and depth and MegaLoc; `toolbox/`, the `loci.tools` workers), frozen. The floor-calibrated depth producer was taken out first. loci keeps the producer contract (`loci.tools`, `loci produce`) Whether they move out of loci's repo is Dan's decision | Simple: stop growing them before deciding |
| What is kept from the depth research? | The knowledge (FINDINGS): perfect depth halves loci's place error, and a calibrated real model keeps about two thirds of that. Also loci's own handling of depth claims: covariance intersection with the ground, honest doubt, and the push share, which survived a real model. Any depth tool states its doubt, and loci fuses it | Evidence; and it is how a memory consumes claims, not processing |

**Presence is evidence for the agent, not loci's verdict (17 October 2026; built 17 October, branch
`claude/presence-evidence-ede2af`; FINDINGS, 17 October).**

*The problem.* loci decides that a thing is "gone" from looks at its place, and then hides the place: every query honours
the tombstone. That verdict has been wrong far more often than right:
- on the T3 field missions, things that never moved were called gone at `p_gone` 0.96-0.99, with gone precision 0.00-0.24
  (FINDINGS, "What did not work");
- in e2e `rooms`, one depth reading through a floor lamp's pole vacated it (FINDINGS, 16 October, evening);
- over `rooms` seeds 1-8, 9 of 24 measurement questions got no answer because a thing was called gone or moving.

Whether a thing is gone depends on what it is, how long it has been, and the mission:
- a sofa missed in a dark photo is still there;
- a car missing from its spot two minutes later has probably moved;
- a person absent for ten minutes has left.

*The principle.* Those judgements are the agent's knowledge (VISION §2: loci never forces an answer; §6: hypotheses, not
verdicts, and not seen is not gone). loci keeps the part it can do fast and exactly: the geometry of whether a look could
have seen the place.

| Question | Decision | Rule that decided it |
| --- | --- | --- |
| Who decides that a thing is gone? | The agent, by a claim: that it left, a search that found nothing there, or a retraction. loci records it like any other claim | VISION §2: the agent judges, loci remembers. Future-proof: any robot, kind and mission, with no table in loci of which kinds move |
| What does loci say about a thing not seen since? | Its last place, with its doubt and time. Then the looks since that covered it: how many, how many saw it, how long ago, and how clearly. A clear look has the place within its doubt in view, is near enough to resolve the thing's size, is not blocked, and reads the thing's own extent, not a square around it. Last, what would settle it (for example, "a look from within 4 m"). The place comes first | VISION §4: answers short, the number first; §6: unknown comes with what would settle it. Simple: one block on `at`, `find` and the brief, from looks loci already computes |
| May loci hide a place on its own reading? | No. No tombstone comes from loci's looks: `at`, `measure`, `find` and `changes` keep answering with the last place and its evidence. Only the agent's claim, or a later sighting elsewhere, takes a thing out of place answers | VISION §2: never force an answer. Evidence: gone precision 0.00-0.24; 9 of 24 `rooms` questions lost |
| What is not evidence of absence? | A photo without a record of the thing. The agent records only what its mission needs, so a missing record is silence, not a look. A look that cannot tell the thing from what is behind it (a thin or open thing whose box its depth does not fill) is a weak look, and is said to be one | VISION §2: the mission decides what gets stored; §6: not seen is not gone |
| Does `p_gone` stay? | Only as an attributed hint beside the evidence, which the agent can overrule, and never as a state that changes answers. Drop it if the loop shows agents ignore or misuse it | VISION §2: helpers help, the agent decides. Simple: kept or dropped by evidence |
| What is the agent told? | One line in the core: loci gives a thing's last place and the looks since, and the agent decides whether it is gone and says so when it matters. The brief names the things whose places were covered since without seeing them | Agents rarely re-read memory unprompted: none without a re-grounding rule, 43% of losses with one (FINDINGS, 1 October). The evidence has to be put in front of them |
| How is it tested? | In the loop (VISION §8), the current verdict against evidence only. Free first: the presence metrics (`presence_metrics.py`), and e2e `rooms` (every seed), `courtyard` and `house`, counting the questions answered. Then missions that mix still and moving things with deliberate misses: thin things, occlusion, selective records, movers. Grade the agent's "is X still there?" and "where is X?" on correctness and calibration | VISION §8: the loop, not the parts; with and without |
| What does it replace, once built? | §7's `gone` state (a tombstone every query honours) and the verdict of TIME-SPEC §6.2 steps 5-6. `changes()` lists a thing whose place was covered without it as "not seen where last seen", not "gone", unless the agent claimed it | Elegant: one source of "gone", the agent |

*As built*, with the questions building it raised:

| Question | Decision | Rule that decided it |
| --- | --- | --- |
| How does the agent say a thing left? | A core observation, `loci.gone`, on the thing (handle, sighting or name), `{reason?}`, timed by `valid_from` or the photo it cites; refused with neither, or on no thing. A record's `absent` naming a remembered thing (its handle or name) writes it, cited to that photo; a kind in `absent` stays a search | Simple: one claim, timed like every other. Future-proof: any robot, kind or mission. Elegant: the record's own "absent" says it |
| Is a kind the record lists a search for it? | No longer. `loci.searched` from a record holds only the kinds said absent; a kind recorded is no search of the things of that kind the record left out | VISION §2: the mission decides what is recorded, so what is left out is silence (a selective record is not a miss) |
| Which doubt decides "in view"? | The place's own covariance (as `within_m`), projected; not the photo's pose doubt, which the in-view test never used. With the pose doubt a drone's drift after a 200 s trip put every return look in doubt (sd 280 px of a 600 px image) | Simple: one in-view rule for the centre and its doubt |
| "Near enough to resolve its size": a rule of its own? | No (simplified the same day). A search already says how far it sees (`range_m`; beyond it a look is "out of range"), and a depth reading too wide for the thing is caught where it stood (read-through). A size rule first labelled a 110 px car weak (a per-kind floor), then needed a store-wide floor and two caches | Simple: one fact, one owner |
| Does a see-through of a thin thing count? | Only if depth reads the thing where it stood: the same footprint, in the photos whose box of it holds the place, read past it in fewer than half. Otherwise it is weak ("depth reads through it") | VISION §6: a look counts only if it could have seen the thing. No constant: the median is the footprint's own rule |
| What does a depth look read? | The middle half (`geometry.BOX_CORE`) of the thing's own extent (`extent.size`) at the look's range; the old square from `shape` only where no extent is known. Tried back without it: the square from position doubt is wider than the scenes' things, so it read past them where they stood and every see-through came out weak (a bin and a car that did leave lost their clear misses) | Simple: the core placement reads. Elegant: one extent; the read-through test needs it |
| Do weak looks count in the walk? | No: neither in the `p_gone` hint nor in identity's place-blind pairs (the walk is shared). A floor lamp's see-through no longer splits the lamp | Elegant: one walk, one meaning of a miss |
| How many fields does the evidence carry? | Eight: photos, last_look, saw_it, missed, clear, by, p_gone, settle (missed and clear only when a look missed). Not the last sighting's time (the placement block has seen_at and confirmed_until), nor counts of looks that could not tell or of silent photos (`by` and `photos` hold them). The brief names them once, in Changed, not again on each thing's line | Simple: nothing said twice |
| Where is the line in the core? | "Gone? op='at', args=['<handle>'] gives its last place and the looks since; you judge, and say so (absent: [handle])." It takes over the ask line's "still there" clause; the core is 2,044 of 2,048 characters | Agents rarely re-read unprompted (FINDINGS, 1 October) |
| How do the scripted agents (e2e oracles) judge? | One rule of their own, `time_oracle.GONE_P`: say it left (loci.gone, as of the time asked) once loci's `p_gone` hint reaches 0.95 and no look saw it since. A model agent weighs the thing, the time and the mission instead | VISION §2: the agent judges; the oracles' rule is an agent's, attributed to it |

**The vision add-on's depth: scaled to the declared floor where that can be trusted; raw maps state their doubt (16 October
2026).** *Reverted 17 October 2026 (the block above: sensor processing is another tool's job). What stays is
the honest raw sigma (0.25) and the believed-claims fix; the floor factor, its guard and `loci-vision depth` are gone, kept in
git history (branch `hyp/real-depth`, `claude/vigorous-goldwasser-00df9f`).* MapAnything's single-photo depth is off by one scale per photo (+9% on rendered scenes, +14% to +26% on real
ones); raw it does not help places and hurts camera-relative answers, and `loci-vision motion --depth` stated 0.05 for it
under a producer trusted at 0.9, which doubled place error on the rendered stores. One factor per photo from the pose, the
intrinsics and the declared ground removes the scale where the floor shows and is wrong where it does not; a guard held out
on 3 unseen captures (FINDINGS, 16 October, the depth entries). `addons/vision` (`floor.py`, `loci-vision depth`); nothing
in loci's core.

| Question | Decision | Rule that decided it |
| --- | --- | --- |
| Where do the floor factor and the guard live? | In the vision add-on (`loci_vision.floor`), on the producer's side: the producer writes a scaled `loci.depth`, which loci reads as any depth. The e2e measurement scripts import them from there | The three layers: nothing derived enters loci's core, whose record layer stays standard-library only. Future-proof: a metric sensor or a better model needs no factor, and loci never knows one was applied. Simple: one owner |
| Which photos does `loci-vision depth` write? | Those with a pinhole `loci.camera`, a `loci.pose` in a metric frame with an up axis (or a ground `normal`), that frame's `loci.ground`, and a floor factor inside 0.75-2 (`floor.GUARD`), each as loci believes it (`place.beliefs().frames`: the best trusted claim, not the latest written; a shadow producer's claims, and a camera loci only assumes, count for nothing). The map is the model's divided by the factor, at relative sigma 0.10. Every other photo gets no depth, and the command's report says why | VISION §6, unknown is an answer: a map whose scale cannot be trusted is worse than none (21 of 34 real photos with no floor in view got a wrong factor, +28% -> +89%). Evidence: held out, 0 of 35 such photos pass; written boxes 8.0% -> 3.6% median error. 0.10 is what the rendered stores measured (place error flat from 0.06 to 0.15) |
| Which claims does the add-on scale against: the latest written, or the believed? | The believed ones: `loci.ground.declared(frames)`, `frames.poses` and `frames.intrinsics` | One owner, simple: the map must be scaled against the geometry loci itself answers from. With the latest claim, a person's floor at 0.0 overruled by an agent's later 0.3 gave a factor of 1.50 (inside the guard) and a map a third short at relative sigma 0.10; a floor only a shadow producer declared still wrote depth. Future-proof: a trust change moves the add-on with the place |
| From one photo, or with the photos before it and their poses? | One photo and its intrinsics | Evidence: the guard was tuned and held out on single-photo maps; three photos with poses halve the raw bias on rendered scenes but are not checked on real ones |
| What does the raw path (`motion --depth`) do? | States relative sigma 0.25 (`model.RAW_SIGMA`) instead of 0.05; it is not refused. A later `depth` replaces a raw map where its factor is trusted (of one producer's claims the later holds) | Simple, of the two allowed: one constant, no new flag and no refusal path, callers unchanged; refusing unless asked needs a second flag, since `--depth` already is the ask. Calibrated: 68% of raw boxes fall within 26% (484 real boxes) and 22% (1,521 rendered). Honest limit: raw at 0.22 was neutral on the rendered stores' places but cost `ego_now` -0.25, so docs/add-ons.md points to `depth` |
| What does the record keep of the factor? | The run's params: the guard and each written photo's factor, rounded to 4 places; the written map is the model's divided by exactly that, so the model's own reading is recoverable | Future-proof: a better calibrator starts from the model's reading without running the model again |
| What it does not do | A camera near the floor (a vacuum) sees its floor in a few rows; the guard cuts real factors above 2 (4 of 52 in-view floors held out, the worst-scaled photos); the floor is declared once per frame and taken as flat; a photo with no floor in view, about half of real ones, gets no depth | Honest limits, recorded where the decision is |

**SpatiotemporalBench's memory arm: the core with records carried (15 October 2026).** The arms of MEMORY-INTERFACE §8 were
measured on two compaction slices (64 fixed memory questions, three replicates of the first), and uncompacted on 12 cases
(FINDINGS, 15 October, free writes checked).

| Question | Decision | Rule that decided it |
| --- | --- | --- |
| Which arm does `spec.py` write when none is named? | C: loci's core as the server's instructions, `conventions.md` as the prompt, and the agent's record carried in `next_frame` (SPEC key `carry`). It needs a benchmark checkout whose `--memory` takes `carry` | Evidence: C remembers as well as the guide (+0.008 on the fixed set) and is never shown worse elsewhere, at 1.17x sol alone's tokens against the guide's 1.41x. Simple: one text for loci, the benchmark's conventions in its own file, no extra request per record |
| What runs where a loop cannot carry a record? | B: C without `carry`; the agent writes with `claim`. It is shown not worse than the guide on memory (+0.056 [-0.073, +0.185]) at 1.28x | Future-proof: carrying needs the loop's cooperation; the core alone needs none |
| What happens to the guide? | Arm A stays in `spec.py` (`--arm A`) with `guide.md` and `instructions.txt` unchanged, to reproduce the runs before the core. Nothing else serves it | Simple: no second way to teach loci; the record of earlier runs stays reproducible |

The B and A rows were superseded on 17 October (the next block).

**loci teaches an agent through its core alone (18 October 2026).** Dan: loci is general to any task, robot and agent harness;
the instructions an agent gets about loci are the same on every run, and what is important to record is the agent's to judge from
its task. The log review behind it: SpatiotemporalBench's `conventions.md` said "Record a person or vehicle", and Sonnet medium
then recorded almost only people (92% of its things), carried no record in 5,666 frame pulls, and lost on `clear_path` from that
file's answer rules while never reading loci (FINDINGS, 18 October).

| Question | Decision | Rule that decided it |
| --- | --- | --- |
| What does an agent read about loci? | The core (`memory_guide.core`), as the server's instructions, on every host and benchmark. Nothing else from loci says what to record or how to answer | Future-proof: any task, robot or harness gets the same memory; a rule for one benchmark's questions is tuning to that benchmark. Simple: one text. VISION: the agent decides what matters |
| What may a harness add? | Only how its loop carries a record and serves frames, in its own words: SpatiotemporalBench's `next_frame` `memory` argument, the field loop's `step(record=...)` sentence and step header. And the task, from the task itself (the case's messages, the mission) | Simple: plumbing belongs to the loop; the task to the task |
| SpatiotemporalBench's SPEC must name a prompt file. What is it? | `memory.md`, one line: "Your long-term memory is loci; its server's instructions say how to use it." `conventions.md` (the map frame, "record a person or vehicle", the answer rules for offsets, lists, closest approach, corridors and times) is retired | Elegant: the slot the benchmark requires carries nothing loci-specific. Its gains (headings, corridors) were rules for this benchmark's answers, not memory |

**One memory arm everywhere: arm C (17 October 2026).** Dan's decision, after the arms in docs/arms-tested.md were measured.

| Question | Decision | Rule that decided it |
| --- | --- | --- |
| How do the benchmarks teach loci to an agent? | One way. loci's core is the server's instructions, and the agent's record of what it just saw rides its next loop call. On SpatiotemporalBench that is arm C (`spec.py`, no `--arm`); in the field and VSI benchmarks, the arm `loci` (the former `loci-core`) | Simple: one text and one write path on every host and benchmark. The other arms differed in their texts and pushes, and none measured better on memory (docs/arms-tested.md). Future-proof: a loop that cannot carry a record still gets the core, which teaches `claim` |
| What goes? | SpatiotemporalBench's arms A (`guide.md`, `instructions.txt`) and B; the field arms `loci-rule`, `loci-noread`, `loci-push`, `loci-core-push` and the first `loci`. The arms without loci stay: `none`, `context`, `notes`, `none-summary` | Simple. The removed arms stay reproducible from git history (2d7da6f), and recorded runs keep their names |
| What is the known order now? | `none` must rank below `loci`, or no loci claim stands | `loci-noread` answered one question, whether reading helps beyond writing alone, and both calibrations answered it (−0.25 and −0.14 against `loci-rule`). Elegant: one control |
| What of arm options no arm uses (`push_bearings`, `loci_tools = []`)? | They stay supported, so a retired arm can return as a TOML variant for one experiment | Future-proof, at little cost: the live loop's push and a toolless arm are tested (`test_field_hook`, `test_field_dryrun`); the scripted harness's push branch is not |
| What does the decision cost? | Two measured costs, recorded and open. On Haiku 4.5 field missions, `loci-core` (now `loci`) re-grounded after a loss far less than `loci-rule` (−0.267 [−0.386, −0.147]; re-reads 2% against 28%), at level memory; by FIELD-MISSIONS §3's rule `loci-rule` would have stayed. On SpatiotemporalBench with Claude, arm C ranked below `none` on downtown for Sonnet and Opus medium (intervals below 0): the known order fails there, so no loci claim stands | Dan's call, against those two measures: one arm everywhere first, then its weak points measured as variants of it (the re-grounding paragraph back in the system prompt; the core's frame names on the field loop) |

**`images` means one thing in every view (15 October 2026).** Agents under the core drew 8-15 refused image-view calls a
run: one argument meant three things (FINDINGS, 15 October, `images`).

| Question | Decision | Rule that decided it |
| --- | --- | --- |
| What does `images` mean? | Send the pixels or not, in every view: true or `'always'`, false or `'on_request'`; an observation also takes `'when_candidates'`. A photo view is its image: yes is accepted as its default, and no is refused with a working call. A view without pixels refuses a yes, naming the three that send them. One owner, `views.images_for` | Simple: one meaning, no new prose in the terse tools; the call an agent reaches for works. Measured: all 58 refused calls of six runs work on replay |

**The host checks, and how a Codex loop gets the brief (15 October 2026).** Live, one short session per host (FINDINGS,
15 October, host checks): on Claude Code 2.1.284 and Codex 0.159.3 the core and the brief came back after every
compaction, and the server saw both variables.

| Question | Decision | Rule that decided it |
| --- | --- | --- |
| How does a loop running `codex exec` get the post-compaction brief? | It passes the adapter's hook as an override, `-c hooks.SessionStart=[{hooks=[{type='command',command='loci view --kind brief'}]}]`, with `--dangerously-bypass-hook-trust` for that run. An interactive Codex user copies `hooks.json` into a trusted project and trusts it with `/hooks`. loci's files stay the same; only the loop adds the flag | Simple: the same hook command on both hosts. Future-proof: Codex gates hooks on trust (a project's `hooks.json` loads only in a trusted project), and its flag exists for automation with vetted hooks; this one only reads |
| Does anything change for Codex's `exec` tool, which lists MCP tools before the first call? | Nothing in loci. The model used the core's call forms through it correctly. The extra call is Codex's default tools' cost, and SpatiotemporalBench's settings remove it | Simple: loci serves MCP; how a host exposes MCP is the host's |

**The memory interface, built (15 October 2026).** MEMORY-INTERFACE.md §9 steps 1-6, built free in seven parallel lanes
and reviewed once as a whole. FINDINGS (15 October, the build) has the checks. The host checks and the paid arms wait for
Dan. Decisions the design left open, and those the review changed:

| Question | Decision | Rule that decided it |
| --- | --- | --- |
| How is the core held and cut? | `memory_guide.core(tools)` holds the text as segments, and a segment is kept only when every tool it names is offered. A server offers every op and view kind of its tools, so a cut by tool is enough (the review removed the unused cuts by op and view). `mcp_server.INSTRUCTIONS`, the seven-step text, is deleted. `--instructions FILE` still replaces the core. docs/reference.md prints it | Simple: one text, one owner, nothing unused |
| What do `LOCI_PLACE` and `LOCI_MODEL` fill? | `LOCI_PLACE` fills PLACE for `serve`, `view` and `feed`; `LOCI_MODEL` fills `--model` for `serve` and `feed`; an empty variable is unset. Only `view --kind brief` is silent with no place; every other command refuses (`missing_argument` at PLACE), and a set but missing place fails | Simple: no positional ambiguity, and the variables configure an agent's session, not a person's commands. VISION §4: errors teach, and a missing place is never taken for an empty memory |
| Which tools load up front? | Every tool of every server, terse or not, carries `_meta["anthropic/alwaysLoad"]` | Simple: one list |
| What is around the camera? | `find(near='camera', radius_m=R)`: `near` takes `'camera'` only and needs `radius_m` (no default radius); text is optional. A row is `inside: yes` when its nearest point's unrounded distance plus its doubt is within R, and `maybe` when the interval straddles R. The distance is top-down when up is known, else the range. `area` counts yes, maybe, outside, unmeasured and not placed; candidates are listed but not counted. With no camera now, nothing is listed and `area` says unknown, with its fix | Future-proof: no robot-scale default. VISION §4: never silently capped, and an answer loci cannot give is not invited. VISION §2: which maybes count is the agent's call |
| What do the bearings add? | One memory line after the Mission line: "Memory: N things in M frames over T". Ranking by the mission's words was built and dropped: replayed on 10 cases it moved the asked-about things out of the top 5 (16.2% → 14.4%), and ranking by overlap with the operator's words is loci guessing what matters | Evidence first; VISION §2 |
| What is the sense port? | `loci feed` (`feed.py`): `start` (camera, body as one of three named axis conventions, frame, up, scale, ground, the sensors' producer, the agent's producer and model), `mission`, `frames` (1-8, one run, as `loci-<producer>`), `record` (claim's record arguments, written as the agent's model). Every failure, a `LociError` or any other, is that line's reply, and the feed reads on. An agent producer with the `loci-` prefix is refused | VISION §2: the agent is not the ingestion path. Simple: one error shape across loci's JSON-lines ports. VISION §7: sources weighed by who they are, so an agent never borrows the robot software's trust |
| What stays of SpatiotemporalBench's feed? | It is a translation onto `feed.py`, with its shapes, replies, `where` strings and exit at the first sensor error kept for the hook; its new `record` replies with errors and reads on; the sensors' run params became `{"names": [...]}`, read by nothing (the 168 kept stores hold `k`) | Future-proof: arm A reruns byte for byte |
| Do two identical frames keep both names? | Yes: every name a subject took resolves, and `name_of` stays the latest for labels. Two frames with byte-identical images are one evidence, which keeps the latest clock: last seen is right, first seen is late | VISION §4: every name loci prints is accepted back |
| How far may a range be? | An observation record's `range_m` and `range_sigma_m` are finite, above 0 and at most `MAX_RANGE_M` (100 km): no camera on a ground or low-flying robot ranges a thing beyond its horizon, and a larger number is a slip (mm for m) that overflowed the geometry, after which one record broke every read until retracted. A time out of range (1e30, inf, year 10000) is `invalid_time` from `stamps.parse`, on every surface. A raw `loci.position` claim is not yet bounded | VISION §4: errors teach, at the write. Future-proof: a bound far beyond any robot's reach, a named constant |
| How does a host get loci? | Hand-written files under `addons/hosts/` with one agreement test, no generator: `loci --producer agent serve --terse` on PATH (`agent`, because the agent's trust and doubt depend on it), the variables as `${NAME:-}` for Claude Code and `env_vars` for Codex (checked with Codex 0.159.3 against a scratch `CODEX_HOME`), and one `hooks.json` | Simple |
| How do the arms differ? | A: candidate 4's guide (rerun on this build's code). B: the core as the server instructions, and conventions.md (guide.md's answer conventions, byte-identical) as the prompt. C: B with `carry`: `next_frame` takes the record, the benchmark writes it to the sense feed before the pull is counted, under a lock on the one sense pipe, and loci's reply is the last text block of the next item | One factor per arm (FIELD-MISSIONS §3). Elegant: the item's own blocks unchanged and in order, one request and its reply at a time on the pipe |

**The memory interface for long missions, on Claude Code and Codex alike (15 October 2026; designed, not built).** An agent that controls a
robot through many compactions keeps only what its host keeps. Every tool call is a request that re-reads the whole
context, and candidate 4's excess matched its 726 loci calls, 459 of them records, times the context each re-read. So one
short text goes where hosts keep text, every other instruction rides on the reply that needs it, and writes ride the
loop's own call where a loop allows it. [MEMORY-INTERFACE.md](MEMORY-INTERFACE.md) has the design, the host facts, the
budget and the tests.

| Question | Decision | Rule that decided it |
| --- | --- | --- |
| What is always in the agent's context? | One core, at most 2,048 characters (about 490 tokens). Its first line stands alone, with the three triggers: orient with the brief after a summary, record what the mission needs, ask before answering about what is not in view. The rest gives the record's form, the call forms, and the guardrails: look-alikes are different things; never loci's numbers in a record; loci for where and when, the eyes for what is in view and for free space; an aid, not a gate. It is robot-, host- and mission-agnostic. Its one owner, `memory_guide.py`, cuts it to the offered calls and renders it for MCP or the CLI. It is served as the MCP instructions and printed by `loci describe --core` for a host that keeps text elsewhere | Simple: one text, one owner. Future-proof: every host checked has a durable channel, and pi shows only the first line. Measured: short specific triggers are followed, and a guide in Codex's base instructions survived compaction |
| Where does every other instruction go? | In the reply that needs it: the receipt (handles, joins, second opinions), a miss (the words in use), a refusal (the form), an unknown (what would settle it); `help` and the digest one call away. A cue on the receipt is deferred: it would save at most the 18 digest calls, it arrives after the frame's own record, and recall with distances cut the agent's ranges by three quarters | Elegant: an instruction arrives at its moment, once. VISION §4: answers short; the agent measures |
| Terse by default? | No: terse stays opt-in (the entry below). Every adapter that delivers the core passes `--terse`, and each tool carries `_meta["anthropic/alwaysLoad"]` | Future-proof: a host not yet researched keeps the long descriptions, which teach |
| Who re-orients the agent after a compaction? | Whoever can see the compaction pushes `view(kind='brief')`: the one `SessionStart` hook both Claude Code and Codex run after a compaction, or the loop running the host. Otherwise the core's first line pulls it. loci never guesses that a compaction happened; the mission is evidence, so the brief carries it even when a host drops the first message | Future-proof: a gap in calls does not follow a compaction. The three layers: loci never calls the loop or the host |
| How do writes stop costing a request each? | A loop may carry the agent's record in its own step call and send loci's reply back in its next message (`record` on the feed, or `Place.observe`). loci does not require it; a host-only deployment writes directly | Measured: calls are the cost, and 92% of records were about the frame just served. Simple: one feed message, not a mode |
| How do sensors reach loci? | `loci feed PLACE`, JSON lines, generalized from SpatiotemporalBench's feed: `start` (camera, body axes, frame, the ground if any, and who the sensors and the agent's model are), `mission`, `frames`, `record`. An error is that message's reply, and the feed reads on | VISION §2 and AGENT-INTERFACE §4: the agent is not the ingestion path. Simple: one port for any robot |
| What is around the robot? | `find(..., near='camera', radius_m=R)`, the keywords `changes` already takes, each row marked `inside: yes` or `maybe` as `measure` marks a threshold. Counting the maybes is the agent's call, or the mission's | Simple: no new name, and `within_m` is already the 95% radius. VISION §2: loci does not decide what counts |
| Whose are answer conventions? | The mission's. SpatiotemporalBench's offsets, lists within a distance and corridor rules leave loci's text for the benchmark's memory arm | Future-proof: loci serves missions it has never seen |
| Which hosts, and how alike? | Claude Code and Codex for now, with one interface. Both get the same server command (`loci serve --terse`), the same core as the server instructions (both send them on every request), the same tools and replies, and one `hooks.json`: `SessionStart`, no matcher, `type` and `command` only, running `loci view --kind brief`. The place and the model come from `LOCI_PLACE` and `LOCI_MODEL`, so the files need no shell expansion on either OS; a brief with no place is silent. Only the configuration syntax differs: a plugin's `.mcp.json` against Codex's `[mcp_servers.loci]`. A test keeps the two in step. Packaging lives under `addons/hosts/`, which the user installs, and loci never edits a host's configuration. Later hosts (pi, Antigravity, stateless minds) keep the server and the core and differ in packaging only | Simple: one interface to learn, test and measure; no host code path in loci. Future-proof: the core's first line stands alone for hosts that show only that line |

**A host that teaches loci gets it terse (15 October 2026).** Every model request re-reads the whole context and Codex
compacts when it fills, so what loci puts in the context is paid for again and again: on SpatiotemporalBench the loci
arm started each request 4.3k tokens heavier (the tool list, about 2.7k, and the guide, 2k) and grew faster (replies,
about 430 characters a frame), so it compacted about twice as often (FINDINGS, 15 October, forced compaction). The agent's
host already gives it a guide; the tools' prose and the replies' provenance are for an agent that has none. `terse.py`;
`loci serve --terse`; nothing written to the record.

| Question | Decision | Rule that decided it |
| --- | --- | --- |
| What does `--terse` change? | The MCP layer's tool list (each tool one line, its input schema bare: names, types, enums and required fields, no descriptions, defaults or ranges) and the replies to a record, `find`, `measure`, `at`, `entities`, `camera_path` and `history`. The instructions, the other queries and views, the Python interface and the CLI are as they were; the server's refusals too (an error keeps its code, message, where and allowed) | Simple: one flag, one module, called only where a reply becomes text; every terse reply is made from the concise reply alone and adds only the counts of what it left out. Future-proof: a host that teaches usage drops the prose; a host that does not keeps the long list. The three layers: nothing is derived into the record, and nothing it holds is hidden (`detail='full'`) |
| How is the long reply asked for? | `detail='full'` on any call: a query's keyword (as every query takes it), `claim`'s argument (terse servers list it). The reply is then exactly the one the Python interface and the CLI give | Simple: the one switch every query already has, no second vocabulary. Future-proof: provenance (`how`, `triangulation`, `topology`) is never lost to an agent that wants it |
| What does a terse reply keep? | Every number with its doubt (`within_m`, `interval_m`, `horizontal_interval_m`, `nearest`, `p_exists`, `identity_p`, `split`), every state, age and condition, the count of a `find` (`n`, `at_least`, `at_most`, `why`), the frame and the camera the numbers are in and from, the handle of every thing, and any `unknown` with its fix. A row of a list: handle, label, state, `last_seen`, place with its radius, `from_camera` {m, within_m, left_deg, nearest}. It drops provenance (`how`, `triangulation`, `topology`, the island an `at` is in), boilerplate (`more`, `*_cut`, `level`, the per-kind `counts` of a `find`), and what an agent never uses (a receipt's claim ids and the evidence region a join went to, an identity question's regions, a history claim's run and producer) | VISION §4: answers short, the number first and its doubt with it. VISION §6: unknown is an answer, with what would settle it. Measured: 448 characters of reply a frame became 289 (340 became 169 where the agent had not asked for `detail='full'`) |
| What does a list say of what it left out? | A first page, and `<list>_total` and `<list>_left_out` before it when there is more: 20 things, 5 closest things on a miss, 50 words in use, 5 identity questions, 16 photos of a path from its first to its last, 10 claims from the offset asked (`claims_next`). A page that is as long as the long reply's (20 things) means listing the store never needs `detail='full'`: six calls of the pilot's agents did, 40 kB each cut at 40,000 characters, 31% of all reply characters | VISION §4: offered lists are ranked and never silently capped; say what was left out. Evidence: the agents asked for `detail='full'` only to list everything |
| What does a receipt say? | `{run, things: [{handle, ...}]}`: a thing the agent said was new, or joined with its own ref, is its handle alone; one loci joined says `joined`, `joined_by: "loci"` and `p`; a kept-apart or implausible join and a second opinion (`recheck`, with the claim to retract) stay whole, as does the one `recheck_note`. `query('receipt', run)` lists the claims | The three layers: the agent said what it said; the receipt is what loci decided besides. Simple: the claim ids were 45% of a receipt's characters and no call took them back |
| What does a terse `find` miss say? | The message, the five closest things with the query words they share, the words in use as a list (no counts), and the photos whose notes hold a query word. Not the kinds, nor the categories table | VISION §4 and §6: a miss exposes the vocabulary so the agent can ask again in the store's words, never inferring synonyms |
| What did it not drop, and why? | A row's label odds (`labels`), loci's joins in words (`identity`, kept in `count.why`), `first_seen`, `last_photo` and the sightings count: the long reply's. `condition` stays: a last-seen number holds only if the thing is still there | Honest limits, recorded where the decision is: the guide's questions need place, offset, count and when |

**A range is the distance to a thing's near surface; the floor's bottom edge places what its ray refuses (15 October 2026).**
On the SpatiotemporalBench pilot, sol's final places erred a median 0.177 m, almost all along the line of sight (sideways
0.02 m; 0.204 m toward the camera on the mean): bias, not scatter (FINDINGS, 15 October, the analysis). The bias is the
range: an agent gives the distance to the surface it sees (0.93 of the true visible depth, 0.81 of the distance to the
centre), and beliefs put the centre there. Places rest on ranges because the floor refuses a low camera's ray (a vacuum
0.08 m up: 80% of its floor sightings; an AMR 0.5 m: 75%; a helper 1.3 m: 4%). `positions.py`, `ground.py`, `extent.py`,
`measure.Location.beyond`; nothing written to the record, identity reads ranges as stated.

| Question | Decision | Rule that decided it |
| --- | --- | --- |
| What does a range along a box measure? | The thing's near surface. Where places are believed (`positions.location(calibrated=True)`, as the family's calibration), its centre lies `pointing.thickness_px` (the box's smaller side) / 2 at the range's depth farther along the line of sight, and the push is doubted by half the box's width along it (a thing may be as deep as it is wide). A claim says `measures`: `"surface"` (the default for a range along a box in its own photo) or `"centre"` (not moved); a pixel, or a range in another photo's axes, is never moved. The record and the agent's wording are unchanged | Future-proof: a forest drone's range to a trunk, a depth reading and an agent's eye all meet a surface, and a sensor that reports centres says so in one optional field. Simple: one reading beside the calibration it already gets, no new claim. Elegant: the depth lift already puts a box's centre half a thickness behind its depth |
| By which side of the box? | The smaller (never pushed further than the thing is high or wide), cut by the image's edge or not; the width for the doubt. The width for the push gave a drone's mean +0.18 m in the 8 held-out runs (+0.03 with the smaller side); the larger side for a box the image cuts, as the depth lift has it, put buildings tens of metres behind their walls. On sol's 486 things the choices agree within noise | Evidence over a rule that read well: the held-out set decided, the smaller side being also the one with no parameter |
| What does the floor do where its centre ray is refused? | The box's bottom edge, which does meet the floor: the ray through its middle meets the floor at the near edge (0.06 m from the true one on the median) and the centre is half the box's width beyond along the floor, `CENTRE_HEIGHT` of half its smaller side high. Doubt: the pointing pixels along the floor, (d² + H²) / H per radian (metres, from a low camera), and all of the half width as the shape's; fused with a range by covariance intersection as the centre ray's place is. Not for a box the image's bottom edge cuts or an edge that does not descend past its doubt | Evidence: the true centre lies 1.00 half widths beyond the contact at the median (844 floor sightings; the smaller side's half, 1.40). Simple: used only where the centre ray is refused, because the edge everywhere broke the drone (0.22 → 1.37 m) where the ray is sharp. Future-proof: any robot whose floor ray is shallow |
| Who reads the push? | `Location.beyond` (island units) says how far past the measured surface a centre was taken; `extent.views` reads a box at that surface, so `size` is what it was and `from_camera.nearest` (the centre less the footprint's reach) lands at the surface instead of pulling in the half width twice: the median distance less the gold's −0.025 → −0.014 m (`ego_mem`), −0.094 → −0.002 m (`ego_now`). The depth lift's own push (`measure._lift`) keeps its numbers | Simple: one number carried on the place, read where a box becomes metres. Honest limit: a wide low thing's nearest point reads half a width in front of its face (the push is the smaller side's, the reach the width's) |
| What does it cost? | A store with box ranges is resolved afresh on each write (its places are derived, as an agent's already were). The 95% radius holds the truth for 96% of sol's things (99% before; the vacuum's 91%): big flat things seen from 8 cm lie further beyond the edge than half their width. A hidden foot (a bookcase, a lamp, a washer/dryer behind another thing) puts the edge 1-3 m too far; the doubt does not say so | Honest limits, recorded where the decision is |

**Where the floor and a range both place a thing, the floor places a tall box by its edge (16 October 2026).** On the
SpatiotemporalBench kept stores (training: three C and three B runs, 60 cases, 893 things), places made by the floor ray and a
range together ("ground+range") were 0.31 m off at the median and 0.42 m on the mean, against 0.06 and 0.12 m for the floor ray
alone (FINDINGS, 16 October). The range was not dragging a good floor place: the two sets are not the same things. Covariance
intersection gives the floor alone wherever it is sharp, so "ground+range" holds exactly the sightings whose floor ray was not
(its stated doubt a median 1.7 m): the floor ray alone was 0.41 m off at the median there (mean 0.73) and the range alone
0.42 m (mean 0.52). `ground.py`; nothing written to the record, identity reads sightings as stated.

| Question | Decision | Rule that decided it |
| --- | --- | --- |
| Which things were the floor ray's misses? | Tall thin ones, and big ones. A box taller than 1.5 times its width (floor lamps, chairs, bookshelves, a space heater): the centre ray assumes the centre stands half the box's smaller side high (its width), the thing's stands half its height, and the ray meets the floor far behind it (89 sightings: 0.39 m median, 0.76 m mean; the lamps 2 m). Big deep things (sofas, rugs) are an ambiguity of one view, not a bias: the centre ray's signed error along the line of sight is within 0.12 m of 0 at every box width, so no push from the foot was added | Evidence, tried before building |
| What places a tall box? | Its bottom edge (`ground._contact`: the near edge and half the width beyond), whenever it is more than `TALL` = 1.5 times as tall as wide, the camera is under `CAMERA_M` = 3 m above the ground (16 October, later: the row below) and the image does not cut its bottom; the centre ray's meet for every other box, the edge where that is refused, as before. Thresholds 1.0, 1.25, 1.5 and 2.0 on the training stores: place error -0.011, -0.014, -0.015 and -0.010 m; `ego_now`'s nearest point lost 0.03 at 1.0 and 1.25, nothing at 1.5 and 2.0. 1.5 kept | Simple: one more branch in the estimator that already existed. Future-proof: any camera, a ratio of the box's own sides; a drone's cars are mostly wide boxes and keep the centre ray, but a car lying along the image's vertical is a tall one, and the edge places it 1.8 m off (the next row) |
| What was tried and dropped? | A range's doubt 1.5 or 2 times as wide in the intersection with the floor (a range is a near surface and ran 0.43 m short of it by a bias a stated sigma of 0.30 m does not hold): place error -0.010 m more on the training stores (-0.025 and -0.020 with the edge), -0.010 m more held out, but `ego_now`'s centre answer -0.036 [-0.098, -0.001] and -0.011 [-0.021, -0.001] and its nearest -0.020: the range is the better witness of what is in view now, and 0.01 m of place does not pay for it. The edge joining the centre ray by covariance intersection for every box (place error -0.007 [-0.031, +0.020]; `ego_mem` +0.177 but `ego_now` unsure); the range as a one-sided bound on the floor's (floor ahead of the range: the floor alone; offline -0.008 m against the edge's -0.010); the range alone where it disagrees with the edge by 1.5-3 stated doubts (offline -0.008 to -0.012 m: three sightings, not a rule); an extra doubt of 0.2-1.5 m along the range's line of sight (-0.010 to -0.013 offline); a push from the foot of half a big thing's width (the centre ray is not short there) | Fail fast: what did not move places, or moved them for a few things only, or cost a question family, is not kept |
| What does it cost? | A tall box the agent calls "on the ground" which stands on a shelf puts a confident edge metres off (an ornament and a speaker: about 2 m, where the range had them within 0.5 m): the judgement is the agent's. Held out, `ego_now`'s nearest point moves -0.024 [-0.079, 0.000]: one floor lamp's place 0.1 m worse in two cases (training: -0.002) | Honest limits, recorded where the decision is |
| Is the view angle a better switch than the box's shape? | No (16 October 2026). The edge when the centre ray is below a threshold (10-25 degrees), alone or with the tall rule: training place error +0.001 to +0.018 m against the tall rule's -0.015, `ego_mem` nearest down to -0.12 for the angle alone. The angle is real for wide boxes (under 10 degrees the edge is 0.2-0.4 m nearer, over 40 the centre ray 2-4 times) but not a stand-in for the aspect, which holds at every angle to 40 degrees; one threshold on the ray's angle cannot hold a hand-held camera, a low AMR and a drone at 15 m. Tall or under 10 degrees was the nearest (held out -0.026 [-0.052, -0.006], the drone set -0.019 [-0.039, -0.004], the drone unchanged; training +0.001 [-0.021, +0.024], one laptop on a table 7.5 m off, and one AMR case) and is not kept | Simple: the working rule stays when a second one does not beat it on the acceptance. Fail fast |
| Does the tall rule cost the drone? | Yes: 0.073 m [0.041, 0.118] on the drone's places (155 things in the benchmark's downtown cases), 42 of its 381 sightings being cars and vans seen end-on from 15 m up, where a box's height is the car's ground depth. Tried: tall and a ray under 30 degrees below the horizon removed 63% of it (-0.046 [-0.077, -0.034]) but cost training `ego_mem` nearest -0.017 [-0.033, -0.004] (nine tall things seen from 30 degrees or more, placed by the edge to 0.01-0.07 m, go 0.19-0.58 m off): dropped | Fail fast |
| What stops the tall rule on a drone? | The camera's height over the declared ground: the edge for a tall box only from under `CAMERA_M` = 3 m (`ground._floor`). The drone's cost is removed whole (-0.073 [-0.118, -0.041]), and no helper, AMR or vacuum place moves on the training (893 things) or held-out (602) stores: their cameras are all under 3 m. The 2 m check was not needed | Simple: one named constant beside `TALL`, from the photo's pose and the ground loci already holds. Future-proof: a camera's height, not a robot's name, so any drone, mast or ceiling camera. Honest limit: 3 m is the gap between the benchmark's robots (vacuum 0.08 m, AMR 0.5 m, helper about 1.4 m, against the drone at 15 m), not a measured switch-over. Nothing between 1.6 and 15 m was tested, apart from a few hand-held ARKitScenes frames up to 4.4 m. A mast at 2.5 m or a drone at 4 m sits on whichever side the guess puts it. A tall thing seen from a camera over 3 m (a lamp from a ceiling camera) keeps the centre ray's old overshoot (17 October 2026) |
| Does it hold on real photos? | Yes, where the whole box is in view (16 October 2026, `e2e/bench/real_tallbox.py`). The test used ARKitScenes: 11 hand-held captures, cameras 0.6-4.4 m up (median 1.4), and 831 on-ground sightings of the 3D annotations projected into the photos, one sighting each. Results: tall boxes in full view 0.60 → 0.09 m median, none worse by 10 cm; all on-ground sightings 0.47 → 0.37 m. All 28 sightings made worse are boxes the image cuts at a side or the top. A cut box understates the width the edge pushes by, and sofas and tables are deeper than they are wide. Keeping the centre ray for side-cut boxes would also lose that class's net gain (0.48 → 0.27 m), so it was not added | Evidence: the rule stays as it is. Honest limit: deep furniture cut at the image's side |
| Do the depth fixes' wider core and push share keep their gains once `courtyard` and `rooms` must pass? (16 October 2026, evening) | Partly. The core returns to the middle half (`geometry.BOX_CORE` 0.5): a wider one reads what stands in front of a thing, at the box's foot above all (a bench before a well: the well placed 6 m short, split and called gone; a lamp's pole before a bin: 1.2 m short, called moved). The push share stays except for a tall box (`geometry.TALL`, 1.5 times as tall as wide, one constant for `near_face_share` and `ground._floor`): a ray to its middle meets its near face. Costs on the kept stores, true depth: place 0.062 / 0.173 m to 0.070 / 0.185, `ego_mem` nearest -0.06 [-0.12, -0.01] against the merged fixes, still +0.10 over pre-merge | Evidence, then simple: a fix that places a thing worse against the scenario's truth is narrowed to what the truth supports, and when the narrow form is still the sole difference between a contract passing and failing, it is dropped, not the contract relaxed. Honest limit: a floor lamp placed well is vacated by one depth see-through (b), unsettled in TIME-SPEC §6.2; the window of the middle half widened to the sides and the top is bench-neutral and waits for that |
| What does the ground keep of a depth or range it is combined with? (16 October 2026, review of the depth branch) | Its own place only where the covariance intersection puts all its weight on it. Where all the weight is on the reading, the reading's own location is returned (`shape`, `beyond`, camera source, `how`: "the ground adds nothing"); between, the ground's place with the intersection's point and covariance, `shape` and `beyond` weighted by its weights, and `how` naming "depth" or "range" (`ground.locate`'s `reading`). Before, every outcome kept the ground's `shape`, `beyond`, camera and `how`: a crate 0.5 m across, 6 m from a camera 1.4 m up, depth stated 0.10, on a declared floor had `at` within_m 4.21 m (0.235 m with the depth alone) and "with its range", and the presence look's footprint grew with `shape`. Now 0.235 m. Kept stores, true depth (40 cases, 585 handles): 34 handles' 95% radius narrower, median 0.58 to 0.17 m (held 100% to 97.1%), all handles' median / mean radius 0.304 / 0.495 to 0.284 / 0.460 m, held 95.0% to 94.9% (helper 96.8% and amr 88.8% unchanged, vacuum 14 of 16 to 13); place median / mean 0.070 / 0.185 to 0.069 / 0.186 m, mean change +0.001 [-0.000, +0.004] (amr 0.432 to 0.439, helper and vacuum unchanged to the mm); `ego_mem` nearest +0.470 to +0.475, `ego_now` nearest +0.675 to +0.679, centres -0.006 and -0.002. Twelve handles' places moved over 5 mm (the sightings now fuse as the independent photos they are): 4 nearer by over 1 cm, 5 farther (a packing table 0.14 to 0.66 m and a shelving unit 1.13 to 1.43 m among them). No depth (ranges and the ground only, the same stores): all 586 places and radii identical to the mm; of 1,178 range-plus-ground sightings, 155 share the weight and their mean `shape` falls from 1.79 to 0.64 m, 1 is the range's alone | Simple, then evidence: the intersection already says which estimate stands, so what the place keeps (its `shape`, which sizes a look's footprint) follows it. Honest limit: a thing's places now fuse by a camera source where the depth stands alone, so an amr table and shelf lost 0.5 and 0.3 m; the mean is within noise, and the radius is the gain |
| Is the near-face push exact geometry? (16 October 2026) | No: an empirical form (`THING_ASPECT` 0.15 over the tangent). Moving h/2 down along the ray would be `THING_ASPECT / sin(angle)`, not `/ tan(angle)`. Re-measured on the kept stores with true depth against the tangent: place mean 0.185 to 0.183 m [-0.002, -0.001], median 0.070 to 0.069, `ego_mem` nearest -0.002 [-0.009, +0.003], `ego_now` nearest -0.006 [-0.026, +0.004], `ego_now` centre -0.010 [-0.017, -0.004] (28 of 64 worse, none better) | Evidence, then simple: not better, so the form stays and `geometry.near_face_share`'s docstring says it is empirical and tuned |
| Does the push share survive a real depth model? (17 October 2026) | Yes. The test used MapAnything single-photo depth, floor-calibrated and stated at 0.10, on the kept C stores, against no share (v0.10's half-thickness push). The rule was set before the run: keep it only if training `ego_mem` (nearest) rises with its interval above 0, mean place error is no more than 5 mm worse, no robot is 1 cm worse, and held-out `ego_mem` does not fall. Training `ego_mem` +0.109 [+0.058, +0.175]; place mean -0.002 [-0.009, +0.005]; the along-the-line-of-sight bias +0.065 -> -0.011 m. Held out `ego_mem` +0.081 [+0.014, +0.145]; place -0.014 [-0.025, -0.005]. No robot worse | Evidence: the share removes a systematic overshoot along the ray, which a real model's scale error does not hide. Kept with its tall exemption. `THING_ASPECT` stays a fitted constant |
| Who owns the tall test? | `geometry.tall(box)` (`TALL` = 1.5 times as tall as wide): `measure._lift`'s push share and `ground._floor` both ask it | One owner per concept |
| Do depth-plus-ground sightings take part in a linked fit? | Yes, as grounded sightings beside the ranges, which is what `triangulation._ranges` makes them since the depth branch: a fit is tried where every linked box has depth, and `_fit` no longer refuses a fit for contradicting them (it still refuses a fit that a placed sighting outside the estimates contradicts). The intersection decides: on the kept stores' true-depth copies, in 120 groups the sightings kept their own places in 105, mixed with the fit in 11, and took the fit in 4. Excluding them (a depth owns its sighting, as before the branch) was tried: place mean +0.000, one handle 0.123 to 0.148 m, nothing else | Simple: one rule for every grounded sighting. Honest limit: intersection does not test agreement, so a wrong link whose fit is sharper than the sightings would replace them; the fit's own support test is all that stops it |

**A join loci flags as implausible splits the place, not the identity (15 October 2026).** On the SpatiotemporalBench
pilot, one handle spanning look-alikes ended metres off, and loci had flagged some such joins (FINDINGS, 15 October,
both entries). The replay showed what a flag can and cannot fix: of luna's 79 m of excess over fusing only the right
thing's sightings, flagged joins hold 2.2 m. Self-movers (44.5 m) and handles that ended on another look-alike after a
plausible move (18.9 m) raise no flag, and loci's own averaging (8.2 m) was within the places' doubt.

| Question | Decision | Rule that decided it |
| --- | --- | --- |
| What does a flagged join do to the thing's place? | The join stands as claimed (VISION §2; 30 September). The thing's timeline splits at the flagged step (`episodes.split`): a gap of its own, so no place is fused, held or filled across it, and the place after rests on its own sightings. Between the two sides the thing is unknown, and the claim to retract comes first in its fix. Supersedes two readings. A kind that never moves held its sightings as one stay whatever their distance: a tree claimed across 20 m sat at the mean, 10 m from either. A thing that stays put while watched took a flagged step as a move: a chair the refs bounced 8 m was "moving when last seen", with no place | Simple: one mechanism (a gap), one owner of implausibility (the flags), no new constant. Future-proof: sharper places flag more or fewer joins and the split follows; nothing is written, and a retraction undoes it. Elegant: identity judges, the timeline reads its verdict |
| Which side answers? | The latest, the sightings since the split, as after any gap. Not the side with more sightings | VISION §2: the agent's latest ref is its latest judgement, and geometry cannot tell a look-alike from a carry. Choosing the larger side would overrule the agent on a count |
| Which flags split? | Those judged on a step: the tracker's (`identity.flag`, from the thing's sighting just before) and the prism's on claimed pairs (`identity.plausible`). A claim restating a join between two handles of one thing is flagged but splits nothing: the join it restates was made at other steps | Simple: a split needs a step to sit on |
| What does an answer say? | `split` {since, apart_m (between the two sides' places), claim, why, fix} in `at`'s and `measure`'s blocks and in `entities`' state_at; {since, apart_m, claim} in `entities` and `find` rows. `implausible_same_as`, `same` and the agenda are unchanged | VISION §6: loci flags, the agent decides. One owner (`placed.split`) for every answer |
| A consensus place (the largest agreeing group of a stay), or splitting disagreements loci did not flag? | Not adopted | Future-proof needs evidence: the averaging measured was within doubt, where geometry cannot tell two look-alikes from one thing, and a consensus would decide identity on a count |
**A thing's near edge (15 October 2026).** SpatiotemporalBench's most asked memory question (`ego_mem`, `ego_now`: about
30% of its questions) is "where is the point of the X nearest your camera, along the floor?", and `measure` from the
camera gave the thing's centre: the guide told agents to bring it "about half the thing's size nearer", which they did
unevenly (FINDINGS, 15 October). `footprint.py`, `ego.py`; nothing written to the record.

| Question | Decision | Rule that decided it |
| --- | --- | --- |
| What does a camera-relative answer say of a thing's near edge? | `from_camera.nearest` = {ahead_m, left_m, within_m, reach_m}: the point of its footprint closest to the floor point under the camera, along the camera's level heading (left positive), its 95% radius, and how much nearer than the centre it is. In `measure` from a photo (and `to_last_seen`), `at` and `find` rows; the centre's fields are unchanged beside it. Not in `entities` rows (an inventory to scan: its concise listing stays under a third of full) | Simple: the question agents are asked is the answer, not a conversion from the centre; one function behind three surfaces. The three layers: a belief, derived on every ask, never stored |
| Where does the footprint come from? | From the boxes the agent recorded, at their ranges (`extent.views`): a box is a width across its line of sight. The footprint is an ellipse (a symmetric 2 x 2 matrix) fitted to the widths its views showed by one linear Gaussian fit, round until views disagree; the reach toward the camera now is the ellipse's, and the nearest point lies along the line from the camera to the centre, that far short of it. A thing seen from its side and its end gets its length and width. No shape table, no size per kind | Future-proof: more views sharpen it with no change of interface (`measure`'s shape stays), and a depth source's hull (`shapes.surface`) plugs in at `footprint.nearest`; loci does not decide what a thing is. Simple: one mechanism for a disc, a sofa and a car |
| What does its doubt say? | The centre's doubt (pose, range, scale) plus the reach's, along the line to the camera. Views across that line fix the reach (about 10%); views along it leave the round prior's `SHAPE` (50%); `FIT` (10%) for a rectangle not being an ellipse. Held the gold for 98% of simulated rectangles (aspect 1-3, any turn, 1-3 views) and for 68 of 73 replayed pilot questions (60 of 60 whose centre was within 1 m of it) | VISION §6: every value carries its doubt |
| With no size (a point, a position claim, no box with a range)? | The centre, `basis` says so, and `UNKNOWN_M` (1 m, one sigma) more doubt along the line to the camera; never a guessed size | VISION §6: unknown is an answer, and loci invents nothing |
| What it does not know | A centre the agent's range already put on the near face (the pilot's pallet stacks and barrels) was pulled in twice (fixed the same night: a range is read as the near surface, this section's first decision); a flat wide thing seen from the front reads round; a face seen at an angle has its nearest point beside the line to the centre, by up to its half-width. All inside `within_m` there, and the reason to read depth where it exists | Honest limits, recorded where the decision is |

**loci on SpatiotemporalBench (14 October 2026).** The benchmark's reference agent gets loci as a second MCP server
(FINDINGS, 14 October).

| Question | Decision | Rule that decided it |
| --- | --- | --- |
| Which tools may a host offer? | `loci serve --tools a,b,...` offers only those; a call to another is refused as an unknown tool before anything runs. `--instructions FILE` replaces the server instructions. Without them, nothing changes | Future-proof: a host whose truth is on disk (a benchmark, a robot with private logs) must be able to leave out `add`, which reads any path. Simple: one allowlist in `tools` and `call` |
| Who writes the benchmark robot's frames? | The robot's sensors, as a producer (`loci.eval.stbench_feed`, `loci-stbench-sensors`), before the agent sees a batch: the photo named `k<n>`, `loci.pose` in the map frame (`R_body_to_map @ M`, M the cv-in-body axes), `loci.camera` from the pinhole intrinsics, `loci.clock` as UTC; `loci.ground` at z = 0 and the mission, from the person who set the robot up | The three layers: evidence and the robot's own knowledge come from the robot, judgement from the agent (VISION). The `loci-` prefix gives it the trust of the robot's own software (`trust.py`); another name would change no belief |
| What is the agent told? | The guide (`e2e/bench/stbench/guide.md`) closes its system prompt: the frames are photos `k<n>`; after each batch a digest and up to four records with box, `on: ground` and a range; at an ask one loci call per question, with how loci's fields become each answer type. The server's instructions say only where that guide is | Simple: one text, in the place the agent already reads. The benchmark measures the agent and loci together, as a robot integrator would ship them |
| Where does the guide go when a case is one long thread (0.10.0, 14 October night)? | In the exec's base instructions, after the benchmark's one line, never in a message. It asks for a record about one frame in three, a digest at each later task, one loci call per question | Future-proof: the instructions go with every request and survive compaction, where the thread's first message may not; every message stays the reference agent's, so the arms differ in the memory alone. Simple: each tool call is a model request that re-reads the context, so the guide asks for the fewest calls that keep the things that matter |
| How do the robot's frames reach loci when they come one at a time? | One feed process a case (`loci.eval.stbench_feed`), one JSON message a line, each answered before the next | Simple: the same messages and `apply`; a line protocol is the whole change. Fast: 20 ms a frame in the process against 0.8 s for a new process on Windows, once a frame |

**A person's velocity comes from the agent's own sightings (15 October 2026).** SpatiotemporalBench 0.10.0's Codex agent boxed a
person in two frames 2 s apart (`on: "ground"`, a range, the same ref) and asked `velocity`; loci answered "one triangulation
assumes a stationary object; it does not measure velocity" (score 0; the agent without loci, +0.81). The two sightings were
independent positions at two times. The label "person in blue" had no kind (its head noun was taken to be its last word, a
colour; "person by building" was a building, which never moves), so the thing was movable, which stays put while watched:
`triangulation.apply` fitted its boxes as one stationary place and gave both sightings that one place, and `velocity` refuses
a place that assumes the thing stood still. Every mover in the 26 kept stores was labelled so ("person in ..."): of 177
records, none read as a person, and 9 read as a door or a building.

| Question | Decision | Rule that decided it |
| --- | --- | --- |
| What is a label's head noun? | The whole label first (a declared label); then the last word before the first word that opens a description (`kinds.DESCRIBES`: in, on, at, by, with, near, wearing, carrying ...), so "person in blue" and "person by building" are people; then, as before, the last two words and the last word of the whole label, so a label whose words before a description name no kind keeps its last word's ("built in cabinet" is a cabinet). A declaration still wins | Simple: one closed list in the one function that reads a label. Future-proof: a label that had a kind keeps it unless a description after its noun had named another, and nothing is learned from a model |
| Which nouns move as a person? | man, woman, child, boy, girl and worker join person and pedestrian, at their speeds | Simple: table rows; `loci.kind` still declares any other. A bare "worker" was movable and stayed put |
| Is a person's identity read differently now? | Yes, as for a car: a person is a mover, so a sighting no claim links may join a person seen elsewhere earlier (place alone, across a gap, capped at p 0.75), and a description is not a kind, so "red top and white cap" no longer keeps two lookalikes apart. The agent's refs and `cannot` stand. Measured on the free scripted profile (18 of 20 dev tasks paired): fetch_return and inspect_rounds unchanged, scout_follow +0.39 on 2 pairs, confidently wrong -0.003 | Honest (VISION §6): a person walks. The toy forgetting test now sets `identity: "agent"`: its two people stand 23 m apart and are one walker for loci |
| What does `velocity` say where one triangulation is all there is? | The same unknown, and for a kind that stays put while watched its `fix` adds `declare loci.kind with {"label": ..., "moves": "itself"}` (not for a kind that never moves or already moves by itself) | VISION §6: an unknown says what would settle it. The agent had the sightings and could have said what the thing was |
| Does the sightings' own ground place refute standing still? | Not built. `triangulation._moved` (two of a group's own places clear their joint doubt: that group is not fitted) fired 5 times in the 24 pilot stores, on a speaker, a container, a helipad, a pallet rack and a tote, never on a mover; the people were already answered by their kind. A thing of no known kind seen moving beyond its places' doubt is already kept apart by identity (the join is flagged, so no fit is made) | Simple: no code without a case it changes. Identity is another lane's |
| How is it measured? | `e2e/bench/stbench/velocity_check.py` (TESTING.md): the agent's own `same_as` chain says which boxes are one mover, the truth timeline says how it moved, loci is asked as of each record | Evidence: 177 records of 49 movers, answered 30 (17%) → 151 (85%); FINDINGS.md, 15 October |

**Synonyms in find (17 October 2026).** The VSI capture-or-use probe found that the oracle's find missed things the agent had
written under another word (FINDINGS, 17 October). A synonym-aware find was built as an optional resolver, measured by the probe
on the same stores, then removed (the row below).

| Question | Decision | Rule that decided it |
| --- | --- | --- |
| Who scores a question? | The benchmark it comes from. A VSI-Bench row (`vsi:` family) gets VSI-Bench's official rule (`vsi_score.mra`, inclusive), through `question_score`. Every other row, loci's own missions included, gets `mission_score.mra`: strict, `\|e − y\|·100 < (100 − p)·\|y\|` over p = 50…95, SpatiotemporalBench's exact rule. The calibration flags are mission_score's for every row. **Supersedes** the VSI build's change of `mission_score.mra` to VSI's rule (16 October) | Future-proof: a new benchmark adds its own rule without moving loci's. Simple: one rule per benchmark, one dispatcher. VISION §8: the measure is the benchmark's, and SpatiotemporalBench is the one loci is measured by. Evidence: 0 of 504 VSI rows changed; loci's mission grades return to the pre-16 October rule, except 80 of 80,601 integer pairs exactly on a bound |
| Which words of a thing does find search? | Its label, name, handle and notes, as before, and every label its sightings carry: a thing is found when the labels that hold every query word (whole words, simple plurals) together hold at least `MINORITY_LABEL_P` (0.2) of its label distribution, ranked by that share. Before, a minority label counted only when it was the whole one-word query, so 'drawer' missed a thing labelled 'desk' that the agent had also called 'light wood drawer pedestal'. **Extends** "A thing below even odds it exists (V2 candidates)?" | VISION §5: any word the agent used for a thing finds it. The threshold is kept from V2 (a faint label is not counted). Evidence: on the VSI stores, find now returns every category the agent wrote in 75 of 78 complete questions, up from 68 (32 keyframes). At 96 keyframes it stays at 97 of 111: a thing seen often leaves a rarely used name below 0.2 |
| Should find match synonyms? | No. An optional WordNet source (`resolver.synonyms`, extra `synonyms`) was built and measured on 17 October: on the VSI stores' probe, 0.120 → 0.140 and 0.148 → 0.156, 14 answers recovered and 2 lost of 799. It was removed the same day. A miss already shows the words in use, so the agent can retry in its own words | VISION §2 and §5: meaning is the agent's job. The lane rule: loci is a memory store, not a perception library. Simple: no optional dependency for a gain this small |

**The brief is the agent's bearings (1 October 2026).** A compacted agent never read loci (0 `view` or `query` calls in
81 on the car tape), and the brief it would have read was written for a coding session's start: absolute coordinates,
region ids, a cursor, and none of its own 40 notes (FIELD-MISSIONS.md §7; `e2e/bench/missions/field-interface-notes.md`
A.3, D.iii). Text and derived views only: no attribute, verb, query op or record field.

| Question | Decision | Rule that decided it |
| --- | --- | --- |
| What does `view(kind='brief')` say now? | Bearings (`bearings.py`), plain words, 250 tokens by default (four characters a token; `budget_tokens` up to 800): the header (latest photo and its time, "trust this"), the mission, the agent's last notes (`loci.note` on photos, written through the interface: agent, person, api, cli; newest photo first, at most 3, verbatim, cut visibly with a `next:` plan kept), where the robot is and has been (`camera_path`'s length and duration, and the side of its start from its latest camera), the things that matter, what changed since the oldest note shown (`changes`), at most 2 open items with the call that would settle each, the words in use (the digest's), and the questions to ask. When the text is too long the notes shrink first, then things, open items and words go (`LADDER`); the first line and the last never do | Simple: one short text, in the agent's own words and directions, read once after a reset. Future-proof: every line is derived from the claims; nothing is stored |
| Which things matter, in which order? | The remembered things (`recall.remembered`), by a declared `loci.interest` of `digest.LIFT` or more (the higher first); then a thing the notes shown name, by handle or name, then by label; then a mover; then the nearest; a lower declaration last. At most 5, then `(+N more: query(op='find', args=['word']))`. Each: state, metres with doubt, side from the camera now (to where it was last seen when it is not placed), age, motion | The digest's interest rule, unchanged (one rule for what an agent declared). loci still infers no interest: a note's words only rank, they declare nothing. Simple: reuse `ego.from_camera`, `changes`, `digest`; compute nothing new |
| Where did the old brief's cursor, counts, calibrations, categories and robot place go? | Into `.data` of the returned string (`bearings.Bearings`, a `str` subclass), not into the text. `since=` still adds the claims written after a cursor; `owner=`'s `loci.progress` is still a note line, with its claim id | Future-proof: no caller loses a field, and every caller that reads the text still gets a string. A dict return (as the digest's) would break the MCP dispatcher and the callers that search the text |
| What is a side? (superseded by the next row) | Eight words from the degrees left of the camera's level heading: ahead, ahead-left, left, behind-left, behind and the right ones, 45-degree sectors (`digest.side_word`). The digest's `elsewhere` items gain it ("blue-car-eb1f moving, 6 s ago, 22 m ahead-left"), and `data.elsewhere[].side`; the 150-token cap and its trimming are unchanged | Simple: one word an agent can act on, one owner. `measure`'s four-way `side` is left as it is |
| Who says the side word, and what when it is unsure? | One owner, `sides.py`: `side_word` gives ahead, behind, left or right (45-degree split: the words `measure.from_camera` and the field questions use), and bearings and the digest print it with the degrees ("22 m behind, 140° left"). When the doubt (`within_m`) is as large as the distance, or the bearing is unknown (straight above or below: `ego.from_camera` then has no `left_deg`, never 0), they say "side unsure" and no word. The digest tells a mover where it was last seen ("last seen 36 s ago, 86 m left, 114° left"). A note names a thing by whole words, not part of a word ("car" is not in "card") | Honest: a direction is not given where it is not known, and a diagonal word was a coin flip against the four-way questions. Simple: one owner function, one word |
| The MCP instructions' first line? | "loci is your long-term memory and outlasts your context, which may be reset at any time: after a summary of earlier work, or whenever unsure, call view(kind='brief') first; write one record per photo, with ranges, handles and a note ending 'next: …'." It is the one loci-owned line that reaches the model after a compaction (and the only one some hosts show). Cut to fit the 2,048 characters: the record-cursor explanation, `query(op='evidence')`, "Robot software retains captures", the review sentence (2,005 characters). The `query` description now leads with the six mission questions (find, at, velocity, measure, changes, camera_path) and lists the plumbing after (1,705) | Future-proof: the host cap decides what stays. Simple: a rule an agent follows without a document |
| Small text fixes (HANDOFF §8)? | A ref stands above `p_same` 0.5 (`things.JOIN_P`: a join needs more than it; at 0.5 loci keeps the two apart and asks), in the help topics and docs/agents.md. The memory guide gives `measure` photo first, `args=['camera', '<a>']` (the order that gives `from_camera`), and reads `from_camera.side`, not `closest_points_m` | Honest (VISION §6): the text says what the code does. The code's own `>=` for a trusted `same_as` (`identity.py`) is left as it is and listed as open |
| What was not built? | No new view (the brief is re-worded, not joined by a 14th); no record field (`area`, `name`, `progress`, `goal`, `focus`); no `absent` with a range, no 3D `between`, no path legs, no "where I have not looked", no pins; no bearings in every packet and no separate resume tool; no inference of interest from notes | Simple, until T3 shows the need (FIELD-MISSIONS.md §7). Only if note-word ranking misfires: one optional `focus` field compiled to `loci.interest` |

**The review's next steps (1 October 2026).** The medium round's transcript review ranked free next steps (FINDINGS,
1 October). Gates were registered before each measurement and applied as written. Rows of older blocks these change say
so where they stand.

| Question | Decision | Rule that decided it |
| --- | --- | --- |
| Who joins an agent's `new` writes? | Unchanged: loci, attributed (`joined_by: "loci"`), by default. `place.json` `resolver.identity` accepts `loci` (default), `words` and `agent`. `words`: the tracker joins a sighting no claim links only into a thing whose words hold the sighting's own label, compared as the tracker compares labels (`kind_declarations.key`: case, punctuation, spelling); the agent's refs are never blocked; a join it did not make shows as `recheck: {loci, p}` when loci's geometry gives that thing p above 0.5. `agent`: claims alone (as before). **Extends** "Who joins unlinked sightings?" (The agent judges identity) | Evidence, by gates registered first. `words` fails G-ID1 (no harm) on two Sonnet car cells, medium +0.001 [−0.044, +0.041] and Sonnet-high v3 −0.000 [−0.0301, +0.024]; it passes G-ID2 to G-ID4 (T0: car +0.010 to +0.035, home ≥ 0). `agent` fails G-ID1 on five cells (e.g. Sonnet-high car −0.062) and G-ID4 (home `all` −0.026, count family −0.267). A rule right only because a wrong join cancelled it is not adopted on a wide interval. Future-proof: the optional, attributed helper stays the default, and both rules stay selectable. Simple: no per-kind or per-scene identity |
| Why do the chair undercounts not decide the identity default? | They are a counting problem: with the count block, the count families' confidently-wrong rate and coverage are the same under all three identities (car 0.132 / 0.868 covered, home count 0.132 / 0.787) | VISION §6: report the doubt, do not hide it by merging or splitting. Evidence: identity replay. loci's joins of `new` do cause the capture (car-seed4 C2 and C2b last_seen 0.0 → 1.0 under `words` or `agent`) |
| How is an identity option replayed on a copied store? | In the reader's process: `mission_counterfactual run --identity`, `mission_t0 --identity`. Only `resolver` merges key by key; `doubt` (and every other what-if) is replaced whole, so no exact family entry shadows it. `join_signals` judges loci's joins of the agent's `new` writes by the truth of both sightings: a diagnostic, never a gate | Simple, and the record rule (AGENTS.md): a what-if is a reading, never written. Evidence: a review found `--doubt` silently shadowed by an exact family entry |
| Box support: all boxes, or a majority? | All boxes: every linked box must support the fit (unchanged). Majority support (a strict majority of at least 3; all of 2–3) was measured and its code removed; the evidence is `e2e/bench/missions/triangulation-support/` (commit `d489a4a`) | Evidence, by gates registered first. G-TRI1 fails: home plain, medium +0.025 [+0.002, +0.061] but held-out Haiku v3 −0.009 [−0.021, +0.000] and Sonnet-high v3 −0.004; G-TRI4 fails (T0 home distance families −0.025 to −0.077). Passes: G-TRI2, G-TRI3, G-TRI5. The gain held on the stores that motivated it and not on held-out ones. Simple: a process-global option reachable only by patching is removed |
| What does an unknown say for a thing whose box fit refused? | The refusal recorded on the asked moment's own sightings ("box triangulation: …"), in an unknown, a last-seen, a gap and a trajectory point. Where none was recorded, the old text ("no depth, range or position") stands. A re-derived fallback was deleted | VISION §6: say what is known. Evidence: a 9-sighting refused sofa was told "no depth, range or position"; the first version gave the thing's first refusal, not the moment's own (88 of 742 unplaced moments) |
| What does a find say about how many? | `count: {n, at_least, at_most, why}` as of the time asked: `n` the things seen by then; `at_least` the most seen together in one photo (the agent's boxes show them distinct); `at_most` `n` plus the joins loci itself made among them (not the ones made on a trusted claim: the agent judged those). `why` names the photo and the join count, and any faint candidates left out. A miss and the plain list given with no store now have none | VISION §6: an answer never carries more certainty than its evidence. Simple: one function (`counts.count`) over the roster's own list. Evidence (168 stores): confidently wrong counts fall 89 → 36 (car) and 101 → 33 (home); G-C1, G-C3 (home coverage 0.741) and G-C4 miss (pooled medians pass: car 104, home 114; medians above 120 in 1 of 6 scene × store-set rows and 6 of 16 loop cells), G-C2 fails inside the Haiku car set (41 → 36); adopted because calibration improves in every cell but Haiku car plain (unchanged) and nothing regresses beyond one tape of fragments. The first count ignored the time asked (`counts.count`); fixed |
| What does a row say of its joins? | loci's own joins: "loci made k joins here (p as low as P): may be k+1 things". The agent's own: "your refs joined with p as low as P", only when below `DOUBTFUL_JOIN` | The same: the agent judged its own refs, so only loci's joins are a doubt loci made. Honest (VISION §6) |
| How does the oracle read the count? | It takes the bounds as its interval. "Other colours" leaves out the mission's colour rows (colour words only), so a "blue car" fragment of the target is not another colour | VISION §8: the oracle reads what a find gives an agent. Evidence: the oracle discarded the block past the 20-row cap (one confident overcount); fixed |
| What does the record's range help ask? | A best-guess range with its sigma: `range_m` "best-guess metres from the camera to its centre (omit only with no guess)", `range_sigma_m` "one sigma: how far off your guess typically is (default 30%)"; the example's every thing has both (+80 characters; mapping `INSTRUCTIONS` 2,029 of 2,048). **Supersedes** "omit if unsure" | Evidence: 7 of 11 home plain sessions wrote no range (home range share 19%), and the "omit if unsure" help invited it; the header restored 83–90%. The effect of the new help on writing needs a paid T1 (about $12–15) |
| What does the receipt say of a ref kept apart? | `kept_apart_why` beside `kept_apart_from`: the tracker's own recorded p for the pair (`Things.pairs`), with the fragment/twins discount named when its track counted below weight 1; a hedged ref (combined explicit p at most 0.5), a place threshold, or a contested ref names that instead. And one line `unplaced: "N of M: add range_m and range_sigma_m"` when some things have no range and no placed sighting (a ranged thing no pose places is not counted). **Extends** "What does the acknowledgement say?" (The write loop) | Simple: the tracker's own p, no re-derived cause (the first "too weak" text was a fallback that named none). Honest (VISION §6). Evidence (3,012 record runs): G-R1 home plain median 51 passes, p95 207 misses 200; 608 of 608 kept-apart rows get a string, 6 of them unexplained (hedged 486, twins discount 114) |
| Where does a record go in the bare loop? | In the acknowledgement: `next_photo(completed_photo, record, request_id)`, one call per photo (`INSTRUCTIONS_BARE`; no cursor or claims; a bad record writes nothing and does not advance). Each arm's packet names its own acknowledgement form, and the reply fingerprint hashes what each arm is served | Simple: one call is one photo. Evidence: the review found the claim tool asking for a cursor the bare packets never carry, and 17 of 84 tapes hit the refusal of the advertised `next_photo(record=…)` once. Dry run: 10 of 10 trials at one call per photo |
| Is the cursor required? | No: "a view gave, if any". Omit it only when no view gave one; refs then bind at write time (the latest record time). A malformed cursor on a record write is refused with the shape and "omit cursor: the record then resolves at the latest record time"; reference drafts and queries still need it and never get the hint. **Supersedes** the cursor in "A sixth MCP tool, or a mode of `claim`?" as required | Simple: no state a bare loop does not have. Evidence: two digest tapes had their first claim refused for a cursor and then fetched the observation view on every photo (7.9 M input tokens against about 2.4 M) |
| Where does the header ask for `on: "ground"`? | Only where the package declares a ground (`mapping_feed.header(mission, *, ground)`). **Supersedes** "Who writes the header, and what do the arms hold?" as to `on: "ground"` | Honest (VISION §6): a home package declares none, and nothing places a thing on a ground that is not declared. Evidence: the medium round's review |
| How is last_seen coverage judged? | The answer's interval is widened by `dt` each side and tested in floored elapsed time: `dt` is the larger of the actual gaps from the truth's keyframe to its neighbours (`keyframe_gap_s`), not the package's median gap. Scores are untouched | Honest doubt: a time known only to a keyframe's gap is not confidently wrong inside it. Evidence: 6 answers scoring at least 0.8 were flagged; flagged, before → after: Haiku v3 35 → 25, Sonnet v3 7 → 5, Sonnet medium 15 → 9, Haiku v2 44 → 31, Sonnet v2 15 → 12, with zero score changes. The floor alone cleared only 2 |
| Can `grade` grade a question that changed? | No: it refuses (`question_changed`) when a call's frozen question text, options, checkpoint or truth differ from the package's. Re-grades go to a new `--into` folder and leave the round's files | Evidence: 28 medium calls asked a question `packages-v5` no longer holds; grading by id alone silently moved 26 scores. Future-proof: a round is read only against its own questions |
| When is a choice family's floor a leak? | When it beats max(chance, majority) by 0.10 and a one-sided binomial test gives p < 0.05 | Evidence: the majority-only rule flagged heading (4 of 4 at 0.786, p 0.38: no leak); 14 of 14 would be p 0.034. Simple: one test, with the margin kept |
| When is a home object "seen"? | More than 20 depth points and a box of at least 1.5% of the image, calibrated so that 95% of the entries a Sonnet agent recorded reach it (795 of 1,327 visible entries; 1.5% for the union, 1.75% for the medium stores alone: in-sample for them). New package version `packages-v5` for new rounds (frames, images and boxes byte-identical; questions 321 → 319; ids never reused); `packages` stays v4 for re-grading old rounds, `packages-v4` is a copy | Evidence, as the car's rule was calibrated. Future-proof: a changed truth is a new version, never an edit. G-G2 fails: the bed (home-47333452) is not fixed, its last sightings cover 3.2–3.7% |

**Long tests by hand only (30 September 2026).** The 400-keyframe flights (long-flight T0, the paid length sweep) were
pointed at by routine work: a long T0 job takes 2-3 hours, and 12 of them with parallel suites exhausted the machine's
memory.

| Question | Decision | Rule that decided it |
| --- | --- | --- |
| When do the 400-keyframe tests run? | Only when Dan invokes them by hand: never as a routine check, a follow-up or a measurement of a change. A package over `mission_package.LONG_FRAMES` (100) keyframes, by the larger of scenario.json's `frames` and the rows of frames.jsonl, is a long test. `refuse_long` raises `manual_only` naming each long package, its count and `--long`, unless `--long` is given. It guards the three entry points that start runs: `mission_t0` (`main` checks every package and `run` its own, before anything is staged), `mapping_run --package` (T1, dry run too) and `mission_probe plan` (T2, which records `long: true` in plan.json; `run` proceeds on a plan of long packages only when plan.json says so). Reading existing results and building packages (`mission_car --long`) are not guarded | Simple: one flag at the entry points that start runs, one owner of what "long" means, no environment variable or config. Future-proof: the limit and the check live in one module, so a new entry point adds one line. Evidence: 12 long T0 jobs with parallel suites exhausted the machine's memory, and a long T0 job takes 2-3 hours |

**The write loop: a second opinion, the vocabulary, a digest, a header (30 September 2026).** Once the agent judged
identity, nothing told it when loci's geometry disagreed with a ref, its words drifted, and each photo's packet carried
data only (FINDINGS, 30 September). Four pieces, all free and measured on copies of the real tapes: a `recheck` on the
acknowledgement, a digest shown before each photo, a header the control loop sends, and the loop arms that test them.

| Question | Decision | Rule that decided it |
| --- | --- | --- |
| What does "loci's geometry disagrees with a ref" mean? | loci's tracker, scoring the sighting alone, gives another thing, or something new, p > `DISAGREE_P` (= `JOIN_P`, 0.5). Alone: every track is free except the things other claims in the photo hold, no trusted judgement, twins counted once, its caps. "Something new" includes the mass the caps leave to no thing (max(p_new, 1 − Σp)). An alternative is never a thing another ref's claim in the same photo holds. A twin is left out of the alternatives only when its share is 0.5 or more, either way. It applies only where place can compare (a placed sighting; the claimed thing placed in its island). With `identity: "agent"` a placed sighting no claim links also gets an opinion, a `recheck` of `{loci, p}` with no `ref_p` or `claim`. It is computed in the tracker's photo loop (`second_opinion.note`), kept as derived `Things.opinions`, never written, never a join | Simple: the tracker's own odds, threshold and precedence, one owner. VISION §2 and §6: loci flags, the agent decides. Evidence: before the precedence rule, 14 of 27 home flags and 6 of 7 car flags on the reviewer's stores named a thing another ref held, a candidate certainly wrong |
| What does the acknowledgement say? | A row the geometry disputes has `recheck: {loci: handle or "new", p, ref_p?, claim?}`. `claim` is the weightiest, then latest, trusted `same_as` (p ≥ `JOIN_P`, never a p-0 differ claim): the one to retract. A non-finite p never flags. The receipt has one `recheck_note`: look again, and if a join is wrong, retract its claim, or (a row with no claim) ref the thing loci names. Your joins stand. *Extended (The review's next steps, above): a row also carries `kept_apart_why`, and the receipt one `unplaced` line* | VISION §6. Evidence: loci's candidate was right in 17 of 22 flagged-wrong car refs (11 before a "new" candidate counted as right for an object with no earlier sighting) and 3 of 10 home ones, so the note says "look again", never "use this" |
| Which p flags? | `DISAGREE_P` = `JOIN_P`: one threshold, not two | Evidence: on 84 tapes `alt > 0.5` flags 227 (5.4%) at precision 39.5% (3.80 × base) and recall 0.23; > 0.6 and > 0.7 keep their precision lift and fail the recall gate (0.12, 0.07). Simple: no new constant |
| Where does the vocabulary at write time go? | Before the write, in the digest: its `words` line, and its `here` handles, which carry their things' words. Not in the acknowledgement. One owner: `retrieval.words_in_use`, which the find miss reads too. No synonym table | Evidence: a cue on a new word after the write reaches at most 55% of drift and fires on 55–65% of home records at 65–100 tokens; a cue after a write cannot stop it. VISION §5: meaning is the agent's job |
| Which words does the digest show? | The 12 words in use, by how many remembered things carry each, singletons included, ties by the latest sighting (variant c) | Evidence: how often a digest holds the earlier word of a drifted object (Sonnet home, 123 drift events, words line with `here`): ≥ 2 things 55.3% (gate 60%: fails), top 12 with ties alphabetical 60.2%, **c 65.0%**, the 12 words of the most recently seen things 69.9%, top 8 54.5%; `here` alone 42.3%. Recency alone clears the gate too (69.9%, heavy cell 65.6%) but was not chosen. Simple: the find miss's own order (things carrying each word), one tie-break, no meaning. Elegant: a count-ordered line holds still from photo to photo, where a recency list churns every look. Cost accepted: the heaviest cell's digest median rises to 122.5 tokens (soft target 110 missed; hard cap 150 holds) |
| What is the digest? | `view(kind='digest', photo=?)`: memory before the look, at most 150 tokens (600 characters, hard), no images, nothing written. Lines, each left out when empty: the head (`N things`); `words`; `here`, recall's ranking (`recall.rows`) grouped in view · near · seen from here, at most 6 handles with metres; `elsewhere`, at most 2 remembered things not here: a declared interest of 0.5 or more first, then one loci saw moving, then the latest seen (a declaration below 0.5 ranks after the undeclared, as the agenda's default is full interest); `open`, at most 1 implausible claim or identity question on a shown handle. Without a photo it is a resume summary (`latest:`, up to 4, no distances). loci infers no interest | Simple: it reuses recall's ranking and the find miss's vocabulary, and is one view usable at a restart. VISION §4: cued recall, compact. Evidence: on 84 stores with the final words rule the worst photo is 143 tokens (cap 150), the pooled median 83 and the heaviest cell's 122.5, and the digest is at most a third of recall on 855 of 857 Sonnet home photos |
| What does it know of the past, and how is it cut? | Memory is cut at the photo: sightings no later than it, moving episodes that ended by it. That is exact for a past photo only with `as_known_at` (distances from `Placer` interpolate with later sightings otherwise). The longest line gives up items, each counted in its `(+N)`; no section's count is ever dropped (`open: (+N)`). A word or photo id is never shortened. `budget_tokens` is ignored, and documented so | Honest (VISION §6): a digest that read later sightings would leak the answer. Simple: one budget, no knob. Evidence: review found later words and moves leaking into a past photo's digest and a section trimmed to nothing losing its count; both fixed |
| Who writes the header, and what do the arms hold? | The control loop. `mapping_feed.header(mission)` is the first key of every packet in the header arms: two lines, at most 70 tokens, replayed byte for byte (a header over 300 characters is refused, not cut; a resumed trial must use the loop arm it started with). It gives the mission and what to write (kind, with a word in use if one fits; box; range with its sigma; `on: "ground"`; ref = its handle or "new"). `mapping_feed.LOOPS` = plain, recall, header, digest, header+digest; the digest arms add `view("digest", photo)`. *Superseded in part (The review's next steps, above): the header asks for `on: "ground"` only where the package declares a ground, as `header(mission, *, ground)`* | VISION §2: loci remembers, it does not instruct. MISSION-TESTS §7b: the header belongs to the control loop. Simple: one text, one view |

**The read side: a guide, the floor, one-call counterfactuals (30 September 2026).** Haiku spiralled on misses, a home
robot's floor went unused while cars gained from the ground, and agent-comparable one-call scores had no home
(FINDINGS, 30 September). One row of the ground block below is superseded, and says so.

| Question | Decision | Rule that decided it |
| --- | --- | --- |
| Where does "how to use your memory" live, and how is it served? | One owner, `memory_guide.py`: each common question, its one call, the fields to read, and the frame. In full as the T2 read-only server's MCP instructions, cut to the calls that server offers (`--no-guide` serves none, and neither lists nor serves the `questions` help topic: the `bare` arm cannot reach the guide). As a one-line pointer where instructions teach writing (`loci serve`, the mapping server). As help topic `questions` everywhere, and in docs/reference.md | Simple: one text, one owner. A server never names a call it refuses (`world` was refused 74 times). Future-proof: when write guidance moves into packets, the full guide moves into `loci serve`'s instructions with no new rule |
| How long is it, and which calls does it name? | At most 1,600 characters (1,579). Twelve asks: find, at, velocity, measure (to `camera`), size, space, camera_path, near, changes(near=), agenda, the photo view, and the digest ("What I remember, in brief: view(kind='digest')."). Instruction sizes: read-only full offer about 1,634, X2B 898, `mcp_server.INSTRUCTIONS` 1,938 (was 2,036), mapping server 1,949 (was 1,884), each under the host's 2,048 | The host's cap. VISION §4's questions plus distances, counts and sizes: each ask is a call T0's oracle and the counterfactual make, so the guide describes the measured path. Evidence: 1,176 guide calls on 84 stores, 0 refusals, 0 crashes; `agenda` and `camera_path` answers run 5–10k characters, a cost for weak agents (open) |
| How is a home robot's floor declared? | By its integration, as `loci.ground`: a cleaning robot by construction (mount height, or odometry on the floor). The ARKit home packages take it from a plane fit to the capture's own lowres depth at the 40 delivered keyframes, standing in for ARKit's floor plane, with its robust spread as sigma (at least 0.02 m). Never from the annotations; none where no floor peak shows, and none when a second qualifying peak lies more than 1.5 m above the lowest and below the highest camera (a second level; split levels under 1.5 m are not detected). Built as a copy (`packages-floor`); the frozen `packages` are untouched. `build_package` declares a floor only with `floor=True` (`--floor`), so a rebuild cannot carry it into a paid run by accident; `--check` exits 1 only for a declared floor off by more than `GATE_M`, and a home with no floor gives `ground: null` and exits 0 | Future-proof: every sensor supplies the same `loci.ground`. Honest: device data only. Evidence: within 0.0001–0.067 m of the annotated floor on all 11 homes (10 within 0.04 m), checked by the grader (`mission_home_floor --check`). The second-level gap is 1.5 m because a 0.3 m gap would have dropped 6 of the 11 homes, whose tables and counters form a second peak 0.44–0.9 m up; all 11 floors are unchanged |
| Where does a ground-bound sighting sit? | Where its box-centre ray meets its own centre height over the declared ground: `ground.CENTRE_HEIGHT` (0.5) times half the box's smaller side at that distance. Its doubt is unchanged. A ray that does not face the ground places nothing, and neither does one that descends no more steeply than its own doubt: the range answers instead. The plane is oriented toward the camera, whichever way its normal points. One path for a drone and a hand-held or ground robot. **Supersedes the ground block's row "Where does a ground-bound sighting sit?"** ("where the box-centre ray meets the ground") | Evidence: met at the ground itself, the ray overshoots furniture. Horizontal error, median / mean, F = 0 → 0.5: home Sonnet 0.87 / 2.30 → 0.55 / 0.96 m; home Haiku 0.73 / 2.14 → 0.61 / 1.18; car Sonnet 1.00 / 1.30 → 0.87 / 1.01; car Haiku 1.13 / 1.31 → 1.00 / 1.18. The stated 95% doubt holds for 97.8% or more in every cell. The guards: a level camera with a box on the horizon row had raised `ZeroDivisionError` in the acknowledgement and then broken every find and digest on the store; a ray 2° above the horizon had been placed at 50.7 m ± 339 m; a ray 0.01° below it met a 100 px box's centre height 22 m out ± 30 km; a floor declared with normal −z had placed a sofa below it. They changed 41 of 2,704 counterfactual rows, all home. Future-proof: scale-free |
| Why 0.5 and not 1? | `CENTRE_HEIGHT` stays 0.5, by the maximin rule registered before measuring: the worst scene-and-model change against F = 0 is +0.002 at 0.5 and −0.009 at 1. F = 1 also fails the car gate (Sonnet ground distance −0.052) | Evidence, with the rule fixed before the run. Identity is untouched: 696 count, last_seen and object_counting answers are identical at every F |
| The box's bottom edge as the contact point? | Rejected | Worse on cars (1.6–2.0 m), and boxes cut by the image's edge need a second path. Simple |
| Does the home floor help every agent? | No. It helps Haiku (home gate against `as_written`, after the ray guards: +0.041; before them +0.033 [+0.014, +0.055], from distance_now 0.140 → 0.291). It costs Sonnet at the default doubt prior 3 (−0.027 after the guards, −0.028 [−0.056, +0.001] before: the gate fails) and not at its measured 1.5 (−0.001 [−0.012, +0.011], measured before the guards and not re-run). Room size collapses under the floor (Haiku 0.450 → 0.231, Sonnet 0.481 → 0.169; ungated, 16 questions per cell) because `space` treats places as certain. So home packages carry the floor into a paid round only if Sonnet's range doubt is set near 1.5 | Evidence. The calibration (`doubt`) is the existing mechanism, measured per family, so there is no new rule. A doubt-aware `space` was rejected earlier. Open: one doubt setting for every paid arm (Dan's choice) |
| How is a one-call counterfactual scored? | T0's oracle answers on a copied store through the T2 read-only server's own code, pinned at each checkpoint's cursor. The question's thing is found by its own words (`resolve: words`: agent-comparable). The agent's own handle for the truth object is a grader-only ceiling (`resolve: truth`), labelled, never set beside an agent arm: `compare` refuses to pair the ceiling with agent-arm rows, and the report's column reads "ceiling (grader-only)". The words resolve hands the oracle only a question's agent-facing keys (id, family, after_frame, text, kind, options, unit), from a package with no truth, visibility or `scenario.notes`. A tool failure inside the harness is an unknown row (`tool_failed`), as in T2. `mission_score` scores it | VISION §8: nothing an agent could not choose enters an agent-comparable score. Simple: the oracle, the server and the scorer, and nothing new answers. Evidence: it reproduces the planning car counterfactual exactly (142 of 142 rows per model) |
| Where do what-ifs live? | In the reader's process: a declared ground, `on` from fixed word lists, place-config overrides such as `doubt`. Never written, always labelled | Simple. The record rule (AGENTS.md: never edited): a what-if is a reading |

**The agent judges identity (30 September 2026).** On a 600 s flight loci overruled a correct ref and a parked car
captured the followed one (FINDINGS, 30 September).

| Question | Decision | Rule that decided it |
| --- | --- | --- |
| What does a ref join to? | The thing's latest timed sighting before the photo; untimed, its first as before (`referents.latest`). Supersedes the first-sighting anchor | Simple: the join is judged against the step the tracker scores. Future-proof: it rests on evidence |
| Can loci's geometry override a trusted same_as? | No. A claimed sighting (p ≥ 0.5) joins only the thing its claim names, and no unlinked sighting takes that thing in its photo; its p is at least the claim's. When two claims in one photo name one thing, the better-supported holds and loci places the other. Supersedes round 3's "p 0.6 loses to strong geometry" | VISION §2. Simple: claims decide; geometry scores only what no claim decides |
| A claim needing an impossible move? | It joins and is flagged in `implausible_same_as`, the acknowledgement, `same` and the agenda. loci's own joins never make one. Supersedes TIME-SPEC §7.5's "does not force", and reverses honesty check 2 | VISION §6: loci flags, the agent decides |
| Who joins unlinked sightings? | loci by default, attributed as `joined_by: "loci"` with `to` and `p`. `place.json` `{"resolver": {"identity": "agent"}}` turns it off. *Extended (The review's next steps, above): `"words"` joins only into a thing with the sighting's own words; the default stays `loci`* | VISION §2: an optional, attributed helper. The default is kept by X0 and T0: agent mode splits missed links (things per object 1.54 → 2.28 at 50% missed) |

**The ground, the vocabulary, and handles that last (30 September 2026).** Ranges from a drone read 20–30% short,
where agents that met the ground with the pixel's ray were right. A find miss hid the words in use. A handle stopped
resolving when its thing's vote turned (FINDINGS, 30 September).

| Question | Decision | Rule that decided it |
| --- | --- | --- |
| Who declares the ground? | A `loci.ground` observation on the place, `{frame, height_m, normal?}` with an optional sigma, from a person or robot integration. It is never inferred | Future-proof: terrain maps replace a plane without a new rule |
| Where does a ground-bound sighting sit? | The agent's `on: "ground"` places it where the box-centre ray meets the ground. Its doubt comes from the pixel, the box spread, the pose, the ground, and the thing's height above it; a range combines by covariance intersection. *Superseded (The read side, above): the ray meets the thing's centre height, not the ground* | Honest doubt: the box centre was off 1.0 m, against 1.9 m for the bottom edge, and its 95% doubt held 98% of the time. The agent judges and loci does the geometry |
| Does the ground place feed identity? | No. It is final geometry for places, speeds and last-seen places; the tracker reads the sighting as the agent wrote it | Evidence: fed to the tracker, the car split at corners (heading 0.96 → 0.86) |
| What does a find miss show? | Every word in use, with counts; kinds; things sharing a query word; photos whose notes hold it. No unrelated example rows | Simple: an agent retries with its own words when it sees them |
| When is a label a subject? | When exactly one thing carries it (its voted label first). `history` of a thing is its sightings' claims, paged | Simple: whatever an agent names unambiguously resolves |
| Which handles resolve? | A thing's handle under every label its sightings gave, so a turned vote does not orphan an acknowledged handle | The interface's promise that every printed name is accepted back |

**A followed car is not a stay (30 September 2026).** Sonnet's car round showed loci placing the followed car at the mean
of a falsely still run: median error 27 m, against 2.8 m for the last sighting (FINDINGS, 30 September).

| Question | Decision | Rule that decided it |
| --- | --- | --- |
| Where is a self-mover last seen when its still run was never confirmed? | A still run of a thing that moves by itself, seen again but never confirmed there, is no stay. Its places are its sightings' own, and it is last seen at its last sighting, with that sighting's doubt. Speed and heading come from its latest places (at most 4 within 5 s), with the fit's own 95% interval. Presence is walked at its last place from then on, and it stays confirmed only at its first sighting. Confirmed stays are unchanged | Honest doubt (VISION §6): the mean of a 30 m cloud put the car 27 m from where it was. Simple: it reuses `confirmed_until` |
| Have I looked there since? | For a thing not seen then, `at` gives `looked_since`: `{photos, saw_it, last_look}`, from presence's own looks at its last place, with intrinsics and pose, skipping hidden spots | Simple: one call answers the search question. Future-proof: depth and searches sharpen it with no change |
| Range doubt along the ray (`ray_cov`) by default? | Not adopted. It changes which sightings the tracker joins. Car heading fell 0.84 → 0.72, speed 0.68 → 0.56, and T0's car mean 0.866 → 0.843. It stays an option | Future-proof needs evidence, and this evidence is a regression |

**The read interface, v2 (30 September 2026).** The mission tests' Haiku round lost to the agent's own log for fixable
interface reasons (FINDINGS, 29 September).

| Question | Decision | Rule that decided it |
| --- | --- | --- |
| Which frame are positions in? | The pose frame the photos were posed in (a metric `loci.pose` frame, not one fitted from moves). `position_m` is in that frame's own coordinates, and `frame` is named once per answer (`poseframe`). With no pose frame, positions are metres from the first photo, and `frame` says so. Island coordinates and first-photo metres move to `detail='full'`. This supersedes the terse listing's "at_m from the island's first photo" row below: given two frames in one answer, Haiku subtracted one from the other (47–92 m for 18–32 m) | Simple: one frame, the agent's own. Future-proof: better poses change the numbers, not the frame. Elegant: one owner of every printed position |
| How far and which way from me now? | `from_camera`, measured from the latest posed photo at the answer's time: `m`, `within_m`, `left_deg`, `up_deg`, and `to: where last seen` when the thing is not placed then. It is in `at` and in every row, with `camera` said once. `measure` accepts `camera`; a thing not placed now gets `to_last_seen` | Simple: the question agents ask, in one call. Elegant: the ego numbers, with self-describing signs |
| When is a thing still? | 0.0 only when its evidence holds it under `STILL_MPS` (1 m/s), or its kind stays put while watched. Otherwise the answer is `still_or_moving`, with [0, the fastest its places allow], the speed its track fits, its velocity in the frame, `from_camera.going`, and `last_moving` | Honest doubt (VISION §6): "0.0 within [0, 22.6]" asserted what the evidence did not. Simple: one threshold, under walking pace and above what a 1.5 s photo step can hide |
| A size with no depth? | A ranged box spans its angle times its range, with doubt from the range and from a box 10% loose (`extent`). `longest_m` is the most any view showed (`at_least` when the box is cut by the edge). `closest_points_m` is the centre distance less half widths. `space` is a lower bound from the camera path and the things' places and widths. Depth still wins when present | Future-proof: it works at the floor, and better ranges tighten it with no change. Simple: one estimator over what the record holds |
| What does a read-only server offer, and how long is a default answer? | Every view, with descriptions built from what is offered. `claims` and `evidence` return 20 rows a page (`offset`; `detail='full'` for all). The text view's default is 2,000 tokens. The photo view takes up to 8 `photos` | Simple: what is offered matches what is described (`world` was refused 74 times), and the terse listing's rule applies to every long list |
| Recall and ranges | Recall says once that its distances are memory's, and that a new range tightens a place | With recall, Haiku gave ranges for 8% of home things against 33% |
| Home counts of split objects (tests) | Skipped when two instances' boxes touch within 0.02 m. A skipped question's id is not reused | Split parts abut to within 1 mm; separate chairs stand 0.12–0.20 m apart. Stable ids keep paid results comparable |

**An unlinked lookalike's identity (29 September 2026).** A sighting its producer did not link was misjudged in both
directions (FINDINGS, 29 September):
- Splits: a re-seen chair's odds were shared among every fragment of that chair, so each fragment made the next split
  likelier.
- Merges: "something new" was priced so low that a remembered lookalike 3–5 sigmas away still won.

| Question | Decision | Rule that decided it |
| --- | --- | --- |
| How do fragments of one thing weigh in a sighting's odds? | Once. A track started only because the odds were shared keeps its first odds (`twins.py`): `distinct`, its odds of being new, and `twins`, its odds of being each older track's own thing (shares of 1% or more). A total counts a track by `distinct`; its p is its thing's (itself by `distinct`, or a free twin by that twin's share and weight). Tracks one photo takes or starts stop being twins. Without twins, every p is unchanged to the bit | Elegant: odds become shares of distinct things; JOIN_P is unchanged. Simple: two numbers per track, updated by the photos. Future-proof: better places make fewer fragments, and each counts less |
| How sure can place make a join of furniture watched in place? | At most its odds against another thing of its kind, unseen until now, at the sighting's spot (`likelihood.spot_cap`): the pair's still density over NEW_THING_ODDS (0.01) times a thing exactly at the sighting in its own doubt with STILL_JITTER_M. That is even odds about 3 sigmas out and 0.97–0.99 at the spot. Matching appearance raises the bound; a mismatch weighs only in the weight. Unchanged: movers, never-moving kinds, furniture across visits, interrupted gaps, trusted joins, NEW_THING_DENSITY. Rejected: odds 0.03, which rebuilt X2b's stores better but put ordinary re-sightings below JOIN_SURE (14 tests); a group-wide new-thing density at the spot, which made a bench moved 3 m between visits a new thing | Future-proof: scale-free in doubt, so better positions sharpen it with no new constant. Simple: the gap cap's odds form, one mechanism in both regimes |
| What does `same` say its p rests on? | Also the place's doubt, and `others`: how many other things of the kind could have been it (each counted once), their share, and something new's | Simple: an answer truthful about its numbers ("1.43 m apart (doubt 1.63 m): the same spot") |
| Which sightings confirm a stay (`confirmed_until`)? | Its first instant places it. A later instant of the still episode confirms it only when its place, against the last one that confirmed it, is known within `RELOCATED_M` at 95% (`episodes._confirmed`). A vaguer one is still a sighting (the trajectory's `seen_until`) but not a confirmation: presence walks from the last confirmation, and a look in its photo says "seen too vaguely to tell it stayed". The robot, kinds that never move and islands without metres keep their last instant | Future-proof: at a range guess's doubt, a car pulling out of its bay and one still in it look alike, so confirming either would claim presence after it left; sharper sightings confirm again as soon as they arrive |

**A terse listing of things; `find` matches words (29 September 2026).** X2b's pull agents read `entities`' default
answer once per frame, and it was their whole extra cost (FINDINGS, X2b pilot); `find('bin')` listed cabinets.

| Question | Decision | Rule that decided it |
| --- | --- | --- |
| What do `entities` and `find` give by default? | One row per thing (`roster.row`). Each row has: handle; name when it differs; label; kind when it differs; labels when unsure; p_exists below 1; motion when not static; a join below p 0.8; state at the answer's time; at_m with within_m when placed or last seen in metres; sightings; first and last seen; last_photo. What rows share is said once: `islands` (axes and first photo per island; a row names its island only when there are several) and `more` (at, why, history, same, the photo view). Concise counts leave out zeros. Provenance (how, condition, triangulation, ego, presence, the island frame's position) stays in detail='full', unchanged, and in the per-thing queries | Simple: an agent's first read is a screenful it can act on, and one owner (`placed.position`) gives at_m and within_m to rows and placement blocks alike. Elegant: nothing is said twice, and the answer names where the rest is. Future-proof: full keeps everything for graders and better readers |
| Which position does a row give? | at_m from its island's first photo, as `at`, `measure` and `camera_path` give it, with its 95% radius; none for a thing unknown or gone at the time asked, or with no metres. Not position_m_in_island | Simple: one position per row, the one every other answer uses. Open: an agent given its pose in the island's pose frame (X2b's meta rung) now needs `at` or full to compare the two; whether pull keeps its X2b gain on the terse answer is to be measured |
| How does `find` match? | Each query word must match a whole word of the label, name, handle or notes (split on non-word characters, case-folded), itself or a simple plural either way (+s, +es, less s or es); every word is needed. The one-word minority label and the miss ranking read the same forms (`retrieval.matched`) | Simple: one rule, owned once, keeping find's own promise of "every word". Future-proof: no synonym table; a model says a word and loci matches that word |

**A thing's ranges meet its multi-view fit; a producer's stated doubt is calibrated (29 September 2026).** Round 3's X1
replays found a fourth store gap (FINDINGS, X1): a single photo's range pre-empted the fit of explicitly linked boxes,
however doubtful the range. It is closed here (the gap the observation record's entry below lists as open), and the
"Depth-free boxes across posed photos?" row below is superseded for positions: a depth reading still keeps precedence.

| Question | Decision | Rule that decided it |
| --- | --- | --- |
| How does a sighting's own range meet the fit of its linked boxes? | By covariance intersection (Julier and Uhlmann; `point_errors.intersect`): the simplex weights that minimise the combined local doubt, which then holds whatever the correlation between the fit's box-centre error and the ranges, and among one producer's ranges of one thing (measured on X1: 52% of Sonnet 5.5's and 76% of Haiku 4.5's simulator log-range variance is shared per object). Camera translations stay shared recipes that add exactly. The fit alone where the ranges add nothing to it, each range alone where the fit adds nothing to them. Ranges no longer veto a fit. Every linked box, and every other ranged sighting of the thing in the fit's watched window, takes the combined place, conditional on the linked boxes' identity and on stationarity over the whole window; a range no fit reaches still places its thing | Future-proof: it holds for any correlation, so a better model's ranges earn weight by stating less doubt, without a new rule. Simple: one estimator, with no gate; copies of one estimate stay one, as §4 counts one family once. Elegant: `representative`'s "keep the surest" is its corner case |
| How wrong may a producer's stated doubt be? | A family's calibration per attribute (`Trust.doubt`): how many times wider than stated its doubt truly is, a quantity separate from its weight. Measured by evaluations and passed in as a place's config (`place.json` `doubt`, keyed as `priors` are); else a prior: 3 for an agent's `loci.position` (X1's 95% intervals needed 1.3–1.6 times Sonnet 5.5's stated range doubt and 2.7–13 times Haiku 4.5's), 1 for everyone else. Read where places are believed (`triangulation.apply`: the combination, every range's own answer, and so a thing's timeline); identity (the tracker, `same`) reads positions as stated. A producer known to state honest doubt is declared at 1: the e2e ladder's scripted agent and round 3's scripted agents draw their errors at the stated size (left at the prior, 15 rendered checks failed, their cars' moves read as stays) | Future-proof: a measured factor falls toward 1 as models improve, and their ranges count more with no change here. Simple: reliability and physical error stay distinct (the fidelity decisions below). Identity stays on raw inputs, as the triangulation review decided: read by the tracker, the prior raised Sonnet's simulator fragmentation from 1.38 to 2.61 things per object (1.90 at its measured 1.5), since a claim's odds are shared among every place-plausible alternative |
| What is furniture's watched window for a fit? | No pause between its sightings longer than `STILL_GAP_S`, the timeline's own definition of watched. Before, the whole support had to lie within `STILL_GAP_S` of the first sighting, so the last box of a slow pass stood alone and its range answered for the thing | Elegant: one definition of watched. Simple: the fit's box-support check still refuses a thing moved while watched |

**The observation record enters the product (29 September 2026).** Round 3's X1 adopted one record per photo as the
agent's reply (FINDINGS; INTERFACE-ROUND-3.md §4). It has one owner, `observation_record.py` (schema, check, compile,
write), which the round-3 evaluation now imports instead of its own copies. Its ranges no longer pre-empt the
multi-view fit (the range-fusion entry above closes X1's store gap); the record writes them as decided.

| Question | Decision | Rule that decided it |
| --- | --- | --- |
| A sixth MCP tool, or a mode of `claim`? | A mode of `claim`: `claim(photo=, record=, cursor=, request_id=)` beside one claim and `claims=[...]` (*the cursor is optional now: The review's next steps, above*). Python `observe(photo, record)` and CLI `loci observe` name it, as `claim_batch` and `--batch` name the batch mode. The surface stays five tools (§9) | Elegant: the record is a compact form of claims, so it belongs to the claims layer's verb; a sixth tool would split one layer across two verbs. Simple: nothing new for a host to list; the description (1,357 characters) fits the 2,048 cap |
| Does the record change what is stored? | No. It compiles to `loci.sighting`, `loci.same_as`, `loci.position`, `loci.searched` and `loci.note` in one run, all or nothing. The record as sent is kept in the run's parameters (`observation_request`), as reference drafts' requests are, so the receipt can flag a defaulted `p_same` | Future-proof: claims stay the record, and the agent's own statement is kept for a better compiler |
| What does `ref` join to? | Whatever names a thing where the agent read it (a packet ref, a handle, `entity:<handle>`, a sighting region, a declared name), resolved at the packet's cursor when one is given, else now, to that thing's retained anchor sighting: the rule reference drafts use, now one function (`referent_claims.anchor`). Never to a derived handle | Future-proof: identity claims rest on evidence, not on disposable handles (the round-two decisions below) |
| Strict or lenient on the product surface? | Strict: a bad field refuses the whole record, with `where` and an example sized to the photo. Lenient checking (drop the bad thing, report it) stays for graders | Simple: one write rule for every batch. Future-proof: a stronger model needs no partial writes; a weak one gets an example to copy (Haiku abandoned a run after errors without one) |
| A second record of the same photo? | Its `loci.searched` keeps the kinds of the family's latest search of that photo, read at the latest record even under a cursor (`referent_claims.searched`, shared with reference drafts) | Elegant: a search that supersedes another must not forget what that one covered |
| What does the observation packet teach? | The record example and its field line, in place of the reference-draft examples and the verbal-confidence line; reference drafts stay accepted | Simple: one reply form at the point of use, the one X1 adopted |

**The store gaps round 3's ceiling found (28 September 2026).** Perfect records replayed into loci (FINDINGS, Round 3
X0) failed on three rules of the store itself. Each is decided here; the lines of older decisions and of TIME-SPEC named
below are superseded.

| Question | Decision | Rule that decided it |
| --- | --- | --- |
| How does a trusted `same_as` at p < 1 weigh against a sighting's other candidates? | As a likelihood ratio p/(1−p) for its hypothesis against each alternative (every other track, and something new): it multiplies the pair's own evidence as the tracker scores it (place, label, appearance; place alone across a gap held to its cap's odds, 3 to 1 at `P_PLACE_ONLY` times appearance), floored at the new-thing density, so only the prism overrules it. Raising one hypothesis by the odds is scaling all its alternatives down by them. Before, the claim *replaced* its pair's evidence with p/(1−p)·`NEW_THING_DENSITY` while every other track kept its geometric density, so at p 0.99 a lookalike's 0.002–0.2 per m³ (in the X0 records) beat the claimed thing's 5·10⁻⁴. Now p 0.99 wins a geometric near-tie, p 0.6 still loses to strong geometry, the prism still refuses, p 1 and p < `DIFFERENT_P` act as before, and trust, `shrink` and `threshold:` act on p as before. A join's p is the claim's odds times its pair's evidence: at least p alone against something new, and near 1 where place agrees (a p 0.62 claim on a car parked in one spot 2 s apart joins near-certainly, not at 0.62). Supersedes TIME-SPEC §7.4's "Forced joins" line | Elegant: the same odds form every other likelihood in the tracker has, one rule for every p; a judgement that could lower the probability of what it asserts, as the old rule did wherever place agreed, is incoherent. Simple: one pair-local change in `Things._weight` |
| Do two overlapping sightings that one run lists in a photo name one thing? | No, whatever their labels and overlap, when the run stated them as things: its selected, weighted claims on both carry no detector `score` (a record's sightings). A detector's scored boxes are candidates, and detectors box one thing twice (the e2e sensor's `duplicate` flaw; tried without this exception, `big_park` counted 5 benches for 3), so two of them stay apart only when their labels are disjoint, as before. An identity claim can still join them, and a label correction still replaces a claim's attribution, as before. Boxes from different runs (a detector's and an agent's on one object) still group by place. `same` scores such a pair place-blind, since their shared place cannot tell them apart (p 0.5 without embeddings for one label; the disjoint-label p unchanged). A run is the store's own unit: one batch, one producer invocation, or one handle's session of single claims. Supersedes "Conflicting instances from one producer run?" below for unscored sightings, and TIME-SPEC §7.7's "asserted disjoint labels" | Simple: the existing run owns what one producer asserted, and the vocabulary's own `score` marks a detector's candidates. Future-proof: a producer's count of what it saw survives, while a detector's double boxes and independent producers' duplicates still merge |
| Which searches count against a thing's place? | A usable `loci.searched` listing `*`, the thing's kind (read through the place's `Kinds`, declarations included) or the thing's own label, at the search's own `p_miss`. Before, only loci's kind table matched, so lamps, TVs, beds, bookshelves and most ARKit labels were never searched for, and a kind given only by a `loci.kind` declaration never matched. A search for another label still does not cover a thing of no kind. Supersedes TIME-SPEC §6.2 step 6's `kinds.kind_of(label) == kind` | Future-proof: an open-vocabulary label counts without a table entry, as models name more things than the table. Simple: a search lists the labels its sightings use |

**28 September 2026: errors show the subject to send; a core attribute sets its own kind.** Haiku 4.5 abandoned a
20-photo mapping run after a sighting on a whole photo was refused with "allowed: a region". A subject error now names
the concrete form, on the evidence already in hand (`e-…#box=U0,V0,U1,V1`). A `kind` given on a core attribute is
ignored rather than refused: the attribute fixes it, so the value carries nothing. Simple decides: an agent should not
have to learn which core attributes are declarations. Extensions still choose their kind.

**Round-two interface options (28 September 2026).** Experimental defaults remain
`force`, memory-first, numeric confidence and `images="always"` until the
prospectively defined comparisons and confirmation permit adoption.

| Question | Decision | Rule that decided it |
| --- | --- | --- |
| Can an omitted identity confidence be distinguished from an explicit .8 later? | Retain the original observation request in existing run parameters, alongside its unchanged retry digest/cursor. Derive receipt source/omission flags from it; legacy/raw provenance is unknown when intent was not kept | Future-proof: preserve the actual submitted evidence of intent, never reconstruct it from a numeric coincidence; no ledger schema or derived-record changes |
| Who owns verbal confidence? | One five-word mapping produces reference probabilities and shared probe scoring. Numeric and verbal forms may coexist only when equal; original claims retain the submitted probability | Simple: one mapping and one validator across interfaces |
| How can explicit identity policies be compared safely? | Resolver-only force/threshold/shrink options retain original claims and evidence. One probability contribution owner applies symmetric trust shrink before aggregation; zero-trust claims stay excluded. Weak thresholded judgments remain agenda questions; explanations retain raw/effective p and trust | Future-proof: better interpretation can replace today's policy without rewriting the record; elegant: reuse existing questions and attribution |
| Can changing a policy reuse an incompatible cache? | Latest beliefs and incremental tracking account for resolver policy and trust/label settings. Read-only evaluator opens preserve the same configuration | Simple: cache keys describe all interpretation inputs |
| What do packet image options omit? | Always retain the clean current image. Ruler and earlier outlined images follow always/when_candidates/on_request; metadata offers the pinned request for omitted images. Memory content and cursor meaning do not change | Elegant: one observation interface with explicit rendering options rather than a second record or API |
| Can an evaluation control change retrieval defaults? | Loud misses remain the default. loud=false restores silent automatic misses while explicit alternatives remain available | Simple: one opt-in comparison switch; no synonym dictionary or hidden behavior change |

**R5 decision (28 September 2026): retain `resolver.explicit_join="force"`.**
On eleven fixed E2 populations, none of threshold 0.8/0.9/0.95 or shrink meets
all per-trial Pareto criteria. Each increases fragmentation somewhere; measured
confidence fails or cannot identify the AUROC prerequisite. **Future-proof**
decides: retain all claims and keep optional policies available without adopting
an unsupported default. See the round-two result report and its denominators.

**Printed evidence names (28 September 2026).** Exact retained filenames resolve
through one record-reference owner, including raw photo, observation and review
views. Canonical IDs and declared names take precedence. Duplicate filenames
require an explicit evidence ID, and historical reads use only the pinned
snapshot. **Simple** decides: accept the names the interface prints without
fuzzy guessing, suffix stripping or a separate alias record.

**Agent interface implementation (27 September 2026).** Experiment acceptance is
reported separately in `e2e/bench/INTERFACE-RESULTS.md`.

| Question | Decision | Rule that decided it |
| --- | --- | --- |
| What does an observation reference mean after a concurrent write? | Its cursor pins record time, photo and order seed. Translate the retained referent to an evidence-region anchor before the atomic claim batch; store the original request/cursor fingerprint for retry identity | Future-proof: derived handles may split; their meaning at the question must remain recoverable |
| Does a write depend on a successful resolve? | Commit once; include the separately derived receipt in a subsequent bounded observation packet. A delivery/resolve retry must recover the same committed batch | Simple: preserve existing durable commit versus disposable interpretation boundary |
| Does a memory packet become evidence? | No. Menus, cells, rows, ego blocks, suggestions and ranked diffs are derived views. The caller writes only its attributed judgments | Future-proof: better views must not require record migrations or reinforce their own guesses |
| How are image cells precise? | Eight columns and six rows; scalar pixel sigma is the larger half-cell dimension. Typed boxes may state sigma_px; no extra precision is gained by repeating a view | Simple: one explicit pointing uncertainty reaches the existing geometry consumers |
| How does a model learn the vocabulary? | A find miss exposes bounded words/candidates; unique exact labels resolve, ambiguous labels list choices. Declared kind membership and flight physics remain agent-authored; no synonym dictionary is introduced | Elegant: reuse the existing declaration and subject interfaces |
| Should unknown words remove label penalties by default? | No. An explicit resolver flag enables neutral unknown-label scoring for experiments. Known different categories retain penalties; negative geometry and identity constraints remain. Strong colocated geometry can still dominate a soft appearance penalty | Future-proof: expose the assumption and measure false joins before changing the default |
| How does a host discover the API? | Five verbs with descriptions/instructions within 2,048 characters; query help returns exact signatures, typed input schemas and examples without resolving beliefs | Simple: progressive disclosure preserves one interface without a second query language |
| Who owns attribute shapes in live help? | The existing vocabulary shape renderer supplies both the live guide and generated reference. Claims help explains exact subject filtering rather than silently expanding photos or entities to regions | Future-proof: one owner keeps validation and help aligned. Simple: fulfill the advertised contract without a new API or changed query semantics |
| Where are event wakes and one-call observation exchanges owned? | Mapping/mission adapters use public loci reads/writes. Core slices and ranked diffs have no scheduling, controller or nervelet dependency | Future-proof: the memory works with replaceable loops and offline analysis |
| Can a same-view judgment establish metres? | No. Its motion claim explicitly marks relative scale; an ordinary measured zero displacement keeps its stated metre uncertainty | Future-proof: preserve semantic units rather than infer scale from numerical magnitude |
| Can invisible truth settle an ambiguous identity? | No. Expose the claim's conditional support; only independent contradictory evidence can refute it. Retain failed indistinguishable-swap experiments | Simple: identical records must derive identical answers |


**Realistic mission boundaries (27 September 2026).** Executable coverage and its limits are recorded in
[the mission scenarios](e2e/bench/REALISTIC-SCENARIOS.md).

| Question | Decision | Rule that decided it |
| --- | --- | --- |
| How can a restricted agent read sensor text? | `view(kind="evidence")` pages original retained UTF-8 text/JSON by character offset, with explicit omissions and historical visibility; binary items return metadata and the existing photo route | Elegant: another view over evidence, shared by Python, CLI and MCP; no evaluator-only file-reading tool |
| Where do robot and agent runtime integrations belong? | Optional evaluation adapters own botyard physics, nervelet action scheduling, sensor conversion and harness sessions; the place still owns record writes | Future-proof: replace simulators and model runtimes without changing the record or core vocabulary |
| Does a committed progress claim prove delivery or physical execution? | No. Record report IDs, acknowledgments and actual receiver receipts distinctly; unknown action effects cannot justify an automatic repeat | Future-proof: append-only memory cannot manufacture an external exactly-once guarantee |
| How long may a vacancy observation describe a still episode? | Until the next episode starts, including a shared boundary; current summaries cannot promote an older vacant location into current absence after observed movement | Simple: use the existing timeline and retain historical vacancy without a competing current-state mechanism |
| Can simultaneous mounted cameras imply one robot? | `loci.taken_by` carries optional capture `body`, defaulting to legacy `robot`. Ownership applies without mount geometry; reusable device/rig calibration does not own a body. Automatic mount relations stay within the declared body; cross-body body-axis motion is retained but ignored with diagnostics. Singular robot/path/visit queries return unknown for multiple bodies | Future-proof: physical ownership is capture evidence, not an inference from timestamps or device names. Simple: one owner for body identity, independent of whether calibration is known |
| Can a still place identify a movable object across a capture gap? | Recent explicit object positions must not contradict the stationary hypothesis, either before or across the missing capture. Later consistent observations can restore stationary support after a stop. Depth-lifted surface points and identity-conditioned triangulation do not provide independent object-position evidence. A shared disposable frontier owns the scalar and batch rule; explicit identity and dynamic-model branches keep their existing rules | Simple: remove contradicted support without feeding derived motion back into identity. Future-proof: distinguish what a position claim means from a model-dependent surface proxy |
| Is a frame registration an exact transform? | Supported metric registrations retain their primitive pivot poses and reuse their errors in joint draws and point covariance, including paths and body stays. An uncertain scale fit or multiple uncertain pivot rotations keep separate islands with an explicit unsupported-registration diagnostic; exact scale fits and original same-frame geometry remain usable | Future-proof: one derived registration owner preserves shared source uncertainty. Simple: abstain on unsupported uncertainty instead of presenting a fitted transform as exact |
| Which point travels in a robot path? | One retained body point owns rows, legs, endpoints, ground distance, stays and calibrated samples. Mounted/registered path bounds apply the triangle inequality to joint displacement errors; unretained cross-island dependence uses a union bound. A camera-to-camera measurement still measures cameras | Elegant: every consumer measures the same physical quantity. Simple: preserve source dependence rather than subtracting a special-case stereo baseline or tuning interval padding |
| Can an admitted operation survive a mission session transition? | Admission captures immutable generation, segment and model. An execution gate drains in-flight effects before a transition returns and refuses stale queued effects; delayed observations validate before retention | Future-proof: session/model replacements cannot relabel old judgments or issue stale robot commands. Simple: one authority lifetime for all effects in the optional adapter |
| Do native calibration numbers establish sensor accuracy? | Preserve native readings and separately attribute explicit replay error assumptions, including omitted distortion or rotation uncertainty | Future-proof: new sensor error models can replace assumptions without rewriting evidence |

**Fidelity foundations (27 September 2026).** [FIDELITY-REVIEW.md](FIDELITY-REVIEW.md) records the scenario review.

| Question | Decision | Rule that decided it |
| --- | --- | --- |
| What survives compaction or a model swap? | Progress declarations keyed by mission evidence and stable owner; brief derives current state with an explicit record cursor and observation time. Reads acknowledge nothing | Future-proof: models and harnesses can change without losing ownership or consuming another reader's updates |
| How does an agent revisit evidence? | Bounded snapshot-pinned review pages, exact raw-photo references, optional labeled derived contact sheets; no record writes | Elegant: another view over the same evidence, not a consolidation subsystem |
| What if a write commits but its response is lost? | Each claim batch owns a run. Optional place-wide request ID and exact JSON digest live in run metadata; equal retries return its original IDs, changed payloads conflict, failed batches roll back the key | Future-proof: crash recovery needs durable identity; simple: reuse append-only runs without another database |
| Should a write resolve geometry before returning? | No. Existing write receipts stay durable and small; query('receipt', run) separately explains current associations and unknowns | Simple: a slow or failed derived read cannot make a successful write appear to fail |
| Which unknown calibrations are fitted now? | Positive translation scale per device/actuator/unit, using the existing shared log-scale solver. Unsupported or time-varying priors stay explicitly unfitted; disconnected fits are not pooled as independent observations | Future-proof: preserve raw commands and error models without claiming an unimplemented joint solver |
| When may actuator fits supply metres? | One actuator scale per connected component, posterior log-sigma at most 0.1, with a conservative covariance guard shared by spatial consumers. Broad or multiple actuator fits retain relative geometry and explicit metric unknowns; their calibration intervals remain inspectable | Future-proof: refuse unsupported nonlinear propagation instead of reporting a falsely precise Gaussian radius |
| Is an actuator command a measured displacement? | Record intended versus executed status. Only executed commands enter geometry, with repeatability and optional independent-slip assumptions; shared systematic scale error belongs to calibration | Future-proof: intended actions cannot manufacture sensor evidence |
| Can a raw actuator command carry absolute metre noise? | Not in the supported model. Reject it before commit; retain separately measured displacement as another motion claim with its own metre sigma | Simple: distinct physical measurements must not have their noise silently multiplied by actuator scale |
| May numerical stabilization identify calibration? | Anchor only origins of translation-disconnected subgraphs; a dangling metric edge cannot supply missing scale information | Future-proof: a solver's numerical convenience is never observation evidence |
| Which numerical calibration inputs are supported? | Translation value 1e-12–1e12 and relative uncertainty 1e-6–10; command magnitude zero or 1e-12–1e9, repeatability 1e-6–10 and independent slip 0–10. Reject unsupported new inputs before commit; retain older out-of-domain priors as explicitly unfitted | Simple: a finite JSON number is not necessarily usable numerical evidence; one bad prior must not poison unrelated reads |
| Can numeric similarity identify a copied belief? | No heuristic suppression. Label derived views, preserve provenance, and prohibit feedback of derived numbers as independent observations; general dependence accounting remains open | Simple: do not add a misleading guard that suppresses real measurements and misses transformed copies |
| Does a failed semantic lookup invent synonyms? | No. Opt-in find alternatives return bounded recorded categories and nonmatching suggestions, separate from matches; descriptions remain notes | Simple: reuse stored language and let the agent judge meaning |
| Must accuracy and uncertainty always improve? | No. Grade availability and conditional coverage separately; compare common populations and preserve legitimate widening after contrary evidence. Stronger-model rankings are outcomes | Future-proof: evidence may overturn a confident mistake |

| Question | Decision | Rule that decided it |
| --- | --- | --- |
| What is the continuous mapping e2e? | One native agent session pulls one photo at a time, acknowledges finishing with it, and writes its evolving uncertain map to an independent place. Trials use the same fixed prefix (default 20), without a default deadline; elapsed time and usage are outcomes. An explicit emergency timeout yields an incomplete trial. The original five-minute batch is retained as history | Simple: compare the same observations without making throughput choose the evaluation population |
| How is processing compared fairly in that replay? | Prepare actual causal image processing before the agent clock, reveal only the current frame's results, and retain producer/version/input provenance and uncalibrated uncertainty. Report preparation time separately; never substitute annotations or future observations | Future-proof: interchangeable producers share the evidence/claim contract, and replay isolates reasoning from processor startup without claiming real-time latency |
| What if native camera metadata gives a pose without its accuracy? | Keep the raw reading and its unknown source accuracy. The replay device automatically records an attributed pose with an explicit configurable assumed translation sigma (default 0.35 m), and shows its claim IDs and assumption. This replaces manual transcription. Direct-pose rotation uncertainty remains unsupported and is disclosed | Simple: the robot records its readings once; assumed precision must never masquerade as measured calibration |
| A tool has useful depth but no independent calibration? | Its manifest may declare a provisional prior with a weight and source, below the existing strict agent cap. Measured calibrated reliability takes precedence; explicit trust overrides remain available. The replay declares 0.5 reliability separately from exploratory relative depth sigma 0.3. Undeclared tools remain shadowed | Future-proof: the same attributed producer contract accepts improving error models. Simple: reliability and physical error remain distinct quantities |
| Depth without a stated sigma? | Use a visible conservative relative sigma 0.5 assumption instead of silently treating missing uncertainty as 2%. Explicit depth uncertainty always wins; original claims remain unchanged | Simple: old records stay readable without silently claiming precision they never supplied |
| Categories versus descriptions? | Sightings use short category labels and alternative category probabilities; descriptions use existing notes. Evaluation canonicalizes known head categories. Explicit plural group observations receive separate supported coverage accounting, not fabricated instance identities | Elegant: reuse the vocabulary, keep instance and group denominators honest |
| Depth-free boxes across posed photos? | After identity resolves, accepted explicit same-thing claims authorize conditional rough triangulation in a metric reference frame with supplied exact intrinsics. A selected pair supplies the estimate; every linked box in the stationary interval checks its support. Depth and explicit positions keep precedence. Nothing is written or fed back into identity | Simple: one derived geometry owner uses existing claims and queries; the agent still judges what is the same thing |
| Doubt and time in box triangulation? | Retain one shared estimate, camera translation contributions and assumed box-centre/shape error. Repeated sightings cannot average that error away. Static kinds may be untimed; furniture needs capture times within the existing watched window. Self-movers, fitted/registered cameras and uncertain/default intrinsics remain unsupported. Expose identity/stationary conditions and unsupported direct-pose rotation uncertainty; no measured zero velocity from copied estimates | Future-proof: retain provenance and dependence for improving geometry; Simple: narrow explicit support rather than a new covariance framework or motion model |
| Who identifies and interprets objects? | The agent reasons from original photos and fallible tool observations, chooses what matters and writes uncertain labels, positions and identity judgments. The store derives revisable associations and geometry from attributed claims; it does not recognize objects from pixels | Future-proof: better reasoning models replace perception decisions without changing the record; tools remain optional producers |
| What does a no-LLM replay establish? | A synthetic-observation run is an inference baseline. Real processing-tool accuracy requires executing those tools; agent-led product evaluation requires the LLM. Baseline quality failures are retained beside live grades, not used to block an authorized LLM trial; invalid inputs, broken execution and resource guards still block | Simple: keep baseline and agent results separate, using the same evidence and claim/query interfaces |
| Can an agent inspect a photo independently of current beliefs? | `view('photo', photo=..., annotated=False)` returns the original retained image, at original resolution and MIME type, without resolving beliefs. The existing annotated view remains the default; CLI uses `view --kind photo --raw` | Elegant: one photo view with an explicit presentation choice, so a bad derived belief cannot hide the evidence needed to correct it |
| How does trust work? | One reliability per producer family and attribute, a prior updated by outcomes. Priors: people high, agent moderate, new automatic producers zero (that is shadow mode) | Elegant: one mechanism gives trust, shadow mode and the path for models to take over |
| Is the agent trusted from day one? | For declarations (names, place membership, pins), yes: they define vocabulary. For observations, it starts moderate and earns more | Simple and future-proof: the agent's weight grows with its measured ability |
| Correlated producers? | Same family, same subject: count once | Simple; avoids modelling correlation structure |
| How many resolvers? | Two: frames (where and when, one factor graph) and things (identity, motion, presence, labels) | Elegant: space, scale and clock offsets are one estimation problem |
| Store relations and distances? | No: queries computed on demand | Simple; better query code upgrades past answers |
| Snapshots? | None: beliefs are resolved as of a record time | Simple: the bitemporal record already is the snapshot |
| Agenda and curators? | The agenda is a view; curators are ordinary agents using the same tools | Simple: no new subsystem, and append-only claims make review unnecessary for safety |
| Storage? | SQLite plus files as the record; everything else a rebuildable cache; no LanceDB or DuckDB in the core | Future-proof and simple: the most durable format as truth, the fewest dependencies |
| MCP surface? | Five tools mirroring the layers (`add`, `claim`, `retract`, `view`, `query`) plus resources and subscriptions | Elegant: the interface mirrors the model |
| Code-execution tool? | No: coding agents run Python themselves | Simple |
| Default segmentation? | Licence-clean and ungated (Grounding DINO or OWLv2 + SAM 2.1); SAM 3.1 as an opt-in producer | Future-proof and simple: frictionless install; producers are swappable anyway |
| How are producers packaged? | As plugins, each with its own worker environment; `loci setup default` installs the licence-clean set | Future-proof: a new producer needs no new profile or release |
| USD as the record? | No: an export, one layer per producer plus beliefs | Simple: USD has no record time, queries or transactions |
| Benchmarks? | botyard's synthetic scenes first (exact truth for geometry, time and motion; ours); public datasets for evaluation only, never redistributed | Simple and future-proof: no licence dependency for our own numbers |
| Name and home? | `loci`, in its own repository when building starts | – |
| How does a camera with no pose, GPS or IMU get placed? | Relative moves (`loci.motion`): one claim for commands, odometry, a model's two-photo estimate, a stereo baseline and "the same place"; photos joined by moves are one metric frame anchored at the earliest photo, fitted by least squares | Elegant and future-proof: every source of motion, today's and tomorrow's, is the same measurement, and more of them only tightens the fit |
| Which solver? | SciPy's sparse least squares, imported only when there are moves; not GTSAM (no Windows wheels) | Simple: one widely available dependency, hidden behind the claim, so it can be swapped |
| A move that disagrees? | Set aside the worst by its deletion residual (odds under 1 in 10,000 given the others), refit, repeat; then let back any set-aside move the clean fit accepts; list what stays aside | Simple and honest: deterministic, explainable per move; a robust loss alone let one confident wrong move win |
| Docs for whom? | Agents: terse contracts in `docs/`, the reference generated from the code and checked by a test | Future-proof: the reference cannot drift from the code |

**The time work** ([TIME-SPEC.md](TIME-SPEC.md)), T0 and L:

| Question | Decision | Rule that decided it |
| --- | --- | --- |
| Where are a query's arguments defined? | Once, in `answers.SIGNATURES`; `queries.run` checks every call against it before resolving, and `CATALOGUE` prints it | Elegant: one definition for the check and the text |
| Which arguments are refused? | Unknown or repeated ones, lists, dicts and sets, numbers too large for a float, and radii, windows and limits that are not positive: `unknown_argument` or `invalid_value` with where, never a crash | Simple: one check for every field |
| The Monte Carlo seed? | The question as resolved (subjects as IDs, times as seconds, numbers as floats, no `detail`) plus the latest claim's `recorded_at`, so every writing of one question gets one answer. The wall-clock part is still open (FINDINGS, step L) | Future-proof |
| Where do caps put totals? | `<key>_total` and `<key>_cut` go before the first list that is not all numbers; intervals and coordinates count as finished numbers | Simple |
| How is a pin answered? | Through `queries.run`, on beliefs already resolved: in `diff` each column uses its own beliefs, and a pin's own `as_known_at` overrides both; uncapped unless the pin sets `detail` | Future-proof: pins see what every query sees, later states included |
| Pins of `agenda`, `unknowns` and `diff`? | Listed as not answered, never run: answering them recurses. One rule in `upkeep.ask` | Simple |
| A pin that fails for a reason other than its arguments? | `query_failed`, and the agenda says to keep the pin and fix what failed. Only argument errors get "retract and pin again" | Elegant: the advice matches the cause |
| `claims(attribute=)` and retracted claims? | With `include_retracted=True` they count as holding the attribute; without it, the error points there | Simple |
| What is a thing's kind? | Its label's head noun (the last two words, then the last word) in the kind table, read without cutting a long label short | Future-proof: long labels keep their noun |
| Conflicting `same_as` claims on handles? | Claims on one pair of things are combined by trust weight. A "differ" on two handles of one thing is a pair of their anchors, weighed with claims on those sightings | Future-proof: one reliability rule (§4), whatever level a claim names |
| The anchor of a named thing's handle? | The sighting that carries the name | Simple: notes and splits land on the thing the name resolves to |
| The boundary pair when nothing is timed? | The later thing's first sighting in the tracker's order, and the earlier thing's latest sighting before it | Elegant: the join lands where the tracker would start a second track |
| Where are claims on handles checked? | At write time, in `place.claim` and in every `place.produce` batch (all or nothing) | Simple: one rule for every write |
| Notes on handles? | Every note in force from a producer with weight above 0, as `find` keeps them on sightings | Simple |
| When does the second pass run? | Only when the expansion has pairs, cannot-links or labels | Simple: the same result, one retrack fewer |
| Distances in answers (legs, totals, `from_start_m`, speeds)? | Within an island, the distance between the two best places, with the sampled 95% interval widened to hold it; across islands, the mean of the sampled difference | Simple: one rule; the norm of a sample mean adds noise that accumulates |
| A path total over legs that cannot be measured? | Unknown, with a fix; the measured legs are given apart (`measured_m`, `measured_s`, `unmeasured_s`) | Future-proof: no closed interval that can exclude the truth; T1 can fill the gaps |
| When does `changes` call a thing moved? | When a sighting in the window is at least `MOVED_MIN_M` from its last sighting before `since`, and outside their joint doubt (Mahalanobis² at least 7.81), until T1's episodes | Simple |
| Where does an answer get a position's time? | From `Location.seen`, the sighting a place rests on, set where the place is chosen (`Things.locate`); `at` and `measure` report `at`, `seen_at` and `age_s` from it | Elegant: one owner |
| The subject `robot`? | One canonical subject, resolved before any name. An old name 'robot' is shadowed on every read path but kept in the record, and its thing keeps its derived handle | Future-proof: the record is never edited; names stay claims |
| Reference fields (`loci.depth.map`, `loci.taken_by.device`, `loci.link.to`)? | They refuse subjects of the wrong kind: they must be evidence, a device, and evidence or an island | Simple: the validator checks what the readers use |
| Which moves does the scripted agent write? | Only between photos that share something in view; no producer writes one across sessions | Future-proof: no picture supports such a move, so an honest floor breaks into islands |
| What do the time graders grade? | loci's own state, unchanged; the oracle never reads a truth to choose what to ask | Simple: an oracle-made unknown would let a wrong answer pass |
| What is a thing's label, once it may be a distribution (V2)? | `Kinds.vote` averages each contributing sighting's own `labels` (or `{label: 1.0}` alone), weighted by trust × score × p, into one distribution; `label` is its argmax; `p_exists` is 1 − the product of (1 − p) over producer families, so several sightings from one family count once | Elegant: one vote produces the label, the distribution and p_exists together, from the same weighted evidence |
| How does `label_factor` compare two distributions (V10 row 7)? | Bucket each by kind (or by word, without one) and sum the overlap (min per bucket), floored at `LABEL_FACTOR`, so a bare label is still `{label: 1.0}` underneath and the old single-label rule is its special case | Simple: one rule for a crisp label and a hedged one |
| A thing below even odds it exists (V2 candidates)? | `p_exists < 0.5` makes it a candidate: listed apart in `entities`/`find` and never in their counts; `find` also matches a minority label at p ≥ 0.2, ranked by that p | Honest: a faint hypothesis is not hidden, but it is not counted as a thing either |
| Box-centre doubt widened by half the box's extent (V10 row 5, tried as worded)? | Left at the old value: a wider sigma let two distinct nearby movable things merge, since the tracker's still match is a smooth Gaussian with no hard bound. Built instead: a movable kind steps past `RELOCATED_M` while watched scores 0, which does not have that problem. The widened sigma is an open question | Honest: a fix that trades one wrong answer for another (undercounted doubt for a false merge) is not a fix; kept the one that only removes a wrong join |
| Does `P_PLACE_ONLY` (0.75) cap a join made while watched continuously (V10 row 6)? | No: the cap applies only to a join that rests on place alone across an unwatched gap, exactly as §7.4 already read it; TIME-SPEC §9.2's acceptance text still says a flat 0.75 and needs its own amendment to p ≤ 0.75 with an open question (cross-lane) | Simple: the code already had one rule; only the spec's own wording was behind it |
| Resolving a handle claim the second pass's own joins first make answerable (V10 row 8)? | Expand, track, re-expand once against the second pass's handles, and track a third time only if that finds something new — on the union of both expansions, never the third pass's alone, or a pair, cannot-link or label the second pass already resolved is lost the moment the third pass's fresh scan, taken from the state the second pass left, has no reason to rediscover it | Future-proof and honest: a fixed point that forgets what an earlier pass already knew is not a fixed point; a caught regression (a car's own sightings, fragmented from 14 into 2, once a `same_as` claim's boundary pair fell out of the third pass) |
| Clock slack in grading? | Truths on a photo's instant get 1.96 × the stamps' sigma, and no more | Simple |
| What doubt does a feed state? | The doubt it draws, in the form loci reads: range guesses as an isotropic sigma until `measure` reads a `cov`, depth at 1% | Future-proof: coverage then measures loci, not the feed |
| The planted impossible `same_as`? | The only identity claim between its pair | Elegant: what keeps them apart is loci's own test |
| 1D bounds on 3D distances (V10 row 1)? | The prism's still test and `identity.possible`/`verdict` compare a 3D distance's combined place-and-time doubt against a chi-square radius over 3 degrees of freedom (`chi2.py`: `SIGMA_95[3]`=2.80, `SIGMA_997[3]`=3.73), not a 1.96-sigma buffer applied per axis; "moved" gates at `chi2_3(0.997)`=13.9, "impossible" at `chi2_3(0.95)`=7.81 on the shortfall past the kind's limit. `scores._verdict`'s array mirror uses the same formulas (stage 3's integration; it had drifted to the old per-axis one, breaking `test_tracking`'s parity) | Future-proof and elegant: a 1D bound understates a 3D distance's spread |
| Fill doubt beyond 6 s (V10 row 2)? | The fill's kinematic bound adds `A_TURN`=3 m/s² of lateral acceleration between fixes (TIME-SPEC 4.3's tau), for kinds that move by themselves; `R95_MAX` stays 50 m. This cuts a self-mover's fill horizon from ~24 s to ~9.4 s, which TIME-SPEC §4, §11 and `episodes.py`'s own comment now say; it also breaks a `closest` share and an overconfident lower bound at e2e seed 2 rung 1 (open, below) | Simple and future-proof, as accepted; the horizon shrink is a consequence disclosed here, not silently absorbed |
| Hover photos combined as independent (V10 row 3)? | A still episode's own doubt floors at its least instant's, not an average that a long span with one sharp fix pulls down | Honest and future-proof: the shared drift across a still episode's photos does not average out |
| Gone after one see-through at a box centre (V10 row 4)? | A depth look reads the median over the thing's projected-box footprint reprojected at range (`MAX_FOOTPRINT_PX`=60px cap), not a small fixed patch at the centre; a kind declared never to move needs `NEVER_MOVES_MISSES`=2 counted absences, spaced by `LOOK_AGAIN_S`, before its place is called vacated, not 1 | Simple and honest: one see-through of a static thing's own extent should not read as "it left". Caused a still-open regression in `test_oracle.py`'s rooms/furniture-size check at this stage's `MAX_FOOTPRINT_PX`, not resolved (FINDINGS, 26 September) |

**The time work, T1**, with the T3 and T4 pieces built early. Rows marked *as built* are readings of the spec that its
owner has yet to rule on (FINDINGS, 25 September):

| Question | Decision | Rule that decided it |
| --- | --- | --- |
| When are two instants one moment? | When they are closer than `SAME_MOMENT_S` (or the clocks' doubt, for two different recorded devices) and their places agree within the step test's noise. An instant joins a moment only within the window of every instant already in it. Disagreeing ones stay separate instants, never one instant with their spread added | Simple: one rule, "apart", decides agreement; an added spread turned moves into stays. Future-proof: bursts from many devices never chain into one moment |
| A merged moment's time? | Weighted by 1/t_sigma², with the most precise clock's sigma; its photos keep their own times for "seen" | Elegant: a precise clock is never moved by a loose one |
| The robot's kind? | None: movable, with no maximum speed. `loci.kind` declarations are about things in photos | Simple: the robot is tested like any mover |
| Which island answers `state`? | The one with the latest placed instant at or before t. Unplaced instants of every island count only as times | Simple: a place comes from where the thing was placed |
| Where do episodes and timed positions live? | `episodes.py` (instants, the step rule, episodes) and `positions.py` (step series), beside `timeline.py`. `STILL_GAP_S` is derived per store, `still_gap_s(frames)` | Simple: one concept per module, each under 450 lines |
| The claim in force at a world time? | Each timed claim has a run: a closed one over [valid_from, valid_to], an open one up to the next start in its series ("no end recorded", never "for ever"). Per series, the greatest start among covering runs wins; a later record with the same start replaces an earlier one | Future-proof: nested intervals and gaps both read as recorded |
| Claims over a window? | Those whose run overlaps it, marked `from_before_window` when they began before `since` | Simple: the same runs as at a time |
| What does a series key relate a subject to? | `frame`, `from`, `to` and `other`, for core `loci.*` attributes only; in extensions they are plain fields (*as built*) | Simple |
| How much does the belief cache keep? | One entry, the latest resolve, keyed by the record's tip: latest record time across claims/evidence/runs, claim count, evidence count. Empty runs advance the time too | Simple: reuse the snapshot key so successful empty-run receipts remain visible without a separate cache |
| How are the tip and the resolve read? | In one read transaction (`Ledger.snapshot`) | Future-proof: the key names exactly what was resolved |
| A resolve made while a write is open? | Answered, never kept | Future-proof: rows that may roll back are never served under a key a later write can reproduce |
| `INSERT OR REPLACE` on the record? | Refused. BEFORE INSERT triggers refuse a colliding id (and for evidence a colliding sha256); they are added to older ledgers on open, with no schema bump | Future-proof: the append-only rule holds for every connection, and the cache key cannot miss an edit |
| Answers built from the kept resolve? | Copies, never references into it (`Known.why`, `Island.summary`) | Future-proof: an edited answer never reaches the next |
| Which of the robot's still runs are stays? | Only those with no photo apart from their combined place (max(`MOVED_MIN_M`, 3σ)) and ends not apart; the others are counted in `not_stays` (*as built*, against §14's drift split) | Future-proof: a stay's place must be a place the robot was, and a loop passes an ends-only check |
| `measure`'s closest surfaces for a moving thing? | Those of the instant seen at t; none during a fill | Future-proof: the gap at the time asked, not the closest over a drive |
| A distance near 0? | A 3D distance: within R95 σ of 0, its interval is [0, d + R95 σ] | Simple: one closed form that holds 95% at the spot, with no sampling |
| An answer about two subjects when one is not placed then? | Unknown, with the time asked, both short blocks and the unplaced one's last and next sightings; one shape for `measure` and `between` | Elegant |
| The prism across islands? | measure's best distance (\|mean Δ\|) and the samples' doubt along the line between the best places, the same σ_d as inside one island | Simple: one rule, and one distance shared with `measure`. Future-proof: percentiles of sampled norms gave false "impossible" |
| A typical speed a `loci.kind` declaration inherits from the table? | Capped at the declared maximum | Simple: it invents no number and keeps typical ≤ max |
| A `loci.kind` declaration with no word to key it by? | Kept in `Kinds.ignored` | Future-proof: the agenda can say why a declaration changed nothing |
| Looks within one moment? | An absence within `SAME_MOMENT_S` of a confirmation (the walk's start, or a present look on either side) is not a miss (*as built*) | Elegant: §4.1's one moment applied to looks. The answer does not depend on the order of the looks, and one more sighting never vacates a place |
| Looks at one exact time? | Present ones first, then absences with the lowest `p_miss`, then by photo | Simple: decided by the evidence, not by content hashes |
| A depth map that is not a 2-D numeric array of the camera's size? | Not usable depth: the look goes on to the search | Future-proof: one bad map neither raises nor is misread |
| Several searches covering one photo? | The one `Trust.best` picks | Simple |
| A search covering a thing of no kind? | Only `*` covers it (*as built*) | Future-proof: an unknown label gives no absence evidence for things it did not look for |
| An honest unknown in the time graders? | Passes above rung 0 only where the store holds no metres for the thing then (no ranged or depth-mapped boxes of it bracket the time within a fill's 24 s reach) | Future-proof: loci is graded on the information it had |
| Honesty check 6 (nothing placed in an unseen gap)? | Swept over every gap loci declares, the robot's too, at a quarter, half and three quarters of each | Simple |
| A landed e2e question that fails for a named loci reason? | A strict xfail in `test_ladder.KNOWN` | Simple: a fix shows as an XPASS |

**The time work, T2 to T5.** Rows marked *as built* are readings of the spec, or departures from it, that its owner has
yet to rule on (FINDINGS, 25 September):

| Question | Decision | Rule that decided it |
| --- | --- | --- |
| A window's distance at each time (T2)? | `measure.measure`'s own, at the states' places, seeded per time. The exact relative position between the best places in one island only locates the closest point between two times | Simple: one owner, so two answers for one pair and time cannot disagree |
| A window with no compared time? | Unknown, with the distinct fixes of every evaluation time (at most `LIST_CAP`) | Future-proof: where `since` falls cannot hide the fix that would settle it |
| A window's `unknown` (*as built*)? | A list of spans, left out when every time is compared; a consumer reads an answer as unknown only when `unknown` is text (`upkeep.unknowns`, the e2e oracles) | Simple: an answer with nothing unknown carries no unknown key. The spans' key name is an open question |
| `within_m` without a window? | Refused: `invalid_value` at `measure.within_m` | Simple: an argument that would be ignored is refused, as T0's W1 refuses unknown ones |
| `at` with `last_s`? | Refused, as with `since` and `until`: a window is any of the three | Simple |
| `last_s` in a window? | Folded into `since` (the later of `since` and store now − `last_s`), for `measure` and `camera_path` alike | Simple: one seed however a window is written |
| Periods over `LIST_CAP` (*as built*)? | Time order; the true periods first only when the list is cut | Simple: the order the spec's example gives |
| Where does `changes` live (T3)? | `changes.py`, after `looks` in the import direction | Simple: one concept per module; `looks.py` with it would pass 450 lines |
| A box over the place at no known distance, in a search without depth? | Cannot tell, never "searched, not found" | Future-proof: no gone without a real absence, and nearer cannot be decided without a distance |
| The thing's own box with no place? | Never "seen" at its place | Future-proof: a sighting with no range gives no place (§4.3) |
| Where does a stay's presence end? | At the thing's next episode in any island | Simple: "the next episode" is the thing's next in time |
| Where is presence attached? | `looks.with_presence` returns a copy with presence, and `Beliefs.timeline` keeps it: every timeline the beliefs build carries it | Simple: one owner of the shared timeline |
| A gone row's `last_seen`? | The thing's latest sighting by the window's end | Future-proof: one `last_seen` across answers |
| `changes` with no capture times? | Unknown, with the fix `loci.clock` on the photos | Simple: §2.3's unknown shape; nothing can be dated |
| The moved interval's low end? | The lowest of the sampled low end, its reflection about the best estimate, and the low end given the apart threshold (a truncated normal) | Future-proof: a stated 95% interval must hold over the answers actually given (63–86% before, 97–99% after) |
| `unchanged` (*as built*)? | Also needs the thing still at that place at the window's end, with no counted miss after its last confirmation | Future-proof: a car that drove off or was missed since is not called unchanged |
| Presence texts beyond §6.4's four (*as built*)? | "unknown: left by … (p_gone …); seen since, last at …" and "unknown: last confirmed …; N looks since could not tell (why)"; `by` names at most 3 looks (`BY_CAP`) | Future-proof: the spec's four would be false in these cases |
| `confirmed_until` and `p_gone` on `at`'s placed and last seen blocks? | A time string (as in the unknown rows and `entities`' presence) and p to 2 places | Simple: one format for a time across answers |
| Trusted `same_as` against geometry in the tracker (T4)? | A join on geometry that would put a trusted claim's later sighting out of the prism's reach is not made (`likelihood.blocks`); only two trusted claims that conflict make one implausible | Future-proof: trusted claims outweigh geometry either way |
| A `same_as` between two things that interleave in time? | Tested at both boundaries, the step forward and the step back (`identity.back_pair`); one that fails at either forces neither | Simple: the same prism test at both ends of the join |
| Whose kind sets the regime and the prism? | The freer of the track's kind and the sighting's (`Kinds.freer`: itself, then movable, then never; the track's on a tie), in plausibility and `same` too | Simple: a different label never escapes the rules the freer kind is held to |
| "Seen continuously" in `same`? | Every join on the chain was made in the continuous regime (`Things.continuous`) | Simple: the photo period's `STILL_GAP_S` called unwatched gaps continuous |
| The joint assignment and the cap? | Ordered by the uncapped odds; the capped p is recorded and used for the join | Future-proof: capping first makes nearby tracks tie at 0.75 |
| Two things seen at once in one photo? | Resolved distinct regions imply p 0 in `same`. Overlapping instances kept separate by conflicting labels in one producer run remain probabilistic hypotheses; a trusted identity claim or correction can settle them. A pair place cannot compare is scored place-blind | Future-proof: preserve what the producer asserted without turning ambiguous overlap into certainty in either direction |
| Place-blind pairs listed? | x's kept-apart pair with the first sighting of each thing the first pass joined to x, once per thing | Simple: one question per thing, not one per later sighting |
| Where do the tracker's likelihood and `same` live? | `likelihood.py` and `sameness.py`, beside `things.py` and `identity.py` | Simple: one concept per module, each under the size limit |
| Densities for kinds that move by themselves? | Top-down, per m² (`NEW_THING_DENSITY_M2`), where up is known; flyers stay 3D | §7.4's own condition, met by step L's fast car |
| An identity question from a gap join? | Carries `rests_on` and `gap_s`; when a tracker pair names the same pair, the gap join's entry is listed and the pair once | Simple: the question carries the number it is ordered by |
| An implausible `same_as` on the agenda? | "needs N m/s (limit for kind: L)"; the prism's why instead for a kind that never moves, a refused step from another claim's sighting, or missing numbers | Future-proof: the item never cites a speed from a different step |
| `implausible_same_as` (*as built*)? | On `entities` only, not on `find` | Simple |
| A name for a sighting in `same`? | That sighting, not its thing | Simple: §7.7 computes the pair on the sightings given |
| Where do a thing's properties live (T5)? | `properties.py`, not `timeline.py`; `placed` and `changes` import it | Simple: one concept per module |
| A `valid_to`? | Closes its claim's run and never says the value again. It stands only when its claim's start won its moment and no other value starts inside the interval; a start beats a close at one moment | Elegant: one reading for properties and `claims(at=)` at every boundary, whatever the recording order |
| Two devices' instants within clock sigma? | One instant only when they say the same value; a disagreeing value is its own instant | Future-proof: nothing said is averaged away (§4.1 read for values) |
| Comparing property values? | As JSON values: numbers by value, booleans apart from numbers | Simple: the record's JSON has one number type |
| A property claimed on a handle, for identity? | Said on the sighting the handle was minted from | Simple: no new rule; a handle already names that sighting |
| `changes`' changed class? | Over the window the answer states (`until`, else store now); with `near`, the things `changes` already counts in the area, else every thing; capped like the other classes | Simple: one window and one area rule per answer |
| e2e known failures? | Named check by check, each with the shape it was measured at (a regex on the detail) | Future-proof: a regression cannot hide behind a known name |
| A tracker's series about a thing no photo shows? | Claimed on `entity:<name>`, never on a pixel of a photo | Simple: the feed writes no observation that did not happen |
| Honesty check 5's tolerance? | `within_m` plus a named allowance for the island's up doubt (1.96·√2 × `UP_DEG` per metre), fixed before the run, with the 15% step share | Elegant: it grades the stated doubt, not a free threshold |
| An honesty check that probes nothing? | A failure: checks gate on being exercised where the scene holds what they test | Future-proof: a check that probes nothing cannot pass |
| Seeds in the e2e gate? | §5.3, §6.8 and the §9.4 interval gate run at seeds 2 and 1 | Simple: a pass at one seed does not show a fault absent |

**VISION-SPEC's trunk, stages 1 to 3** ([VISION-SPEC.md](VISION-SPEC.md), [E2E-SPEC.md](E2E-SPEC.md); FINDINGS, 25
and 26 September). Rows marked *as built* are readings of the spec that its owner has yet to rule on; they are listed
again under "Open, for Dan" below.

| Question | Decision | Rule that decided it |
| --- | --- | --- |
| VISION-SPEC V10's eight recommended answers? | Accepted as written (Dan, 25 September); built stage 3 (rows above and in the T0-T5 tables: row 1 identity/prism, row 2 episodes, row 3 episodes, row 4 looks, row 5 `RELOCATED_M` (the box-centre widening itself reverted), row 6 `P_PLACE_ONLY`, row 7 `label_factor`, row 8 the handle-expansion fixed point) | Future-proof: each answer was decided by the rules in V10 itself |
| A claim that gives both `label` and `labels`? | `label` must equal the most likely entry of `labels` (a tie: any of the tied entries), else `invalid_value`; `labels` without `label` stays refused. Checked at claim time, for `loci.label` and `loci.sighting` alike (Dan, 25 September) | Simple: an old consumer reading `label` reads the most likely kind, never one the distribution disagrees with |
| Where does the tracker's speed live (V8 step 1)? | `tracking.py` (the loop; each track keeps its latest placed sighting, embedding and time-sorted sightings per island), `scores.py` (a photo's pairs as arrays), `assignment.py` (the joint assignment), split out of `things.py` and owned with it | Simple: one concept per module; `things.py` was at 447 lines |
| `Things.pairs`? | A lazy Mapping (`assignment.Odds`) in the recorded order that works out each p when asked | Simple: the same interface, without the 7M frozensets (about 700 MB at 540 photos) that nothing reads during a resolve |
| Array code that replaces scalar code? | It repeats the scalar code's operations in its order (`math.hypot` and `pow` as Python calls them; `np.hypot` only for yes/no tests, retaken exactly near a boundary); the assignment falls back to the exact Neumaier sum at near ties; a box's depth percentiles come from a direct partial sort | Future-proof: a speed change never moves an answer, and the golden diff proves it bit for bit |
| How is "no answer changed" shown? | `e2e/golden.py` dumps every answer on the e2e scenes (rungs 0–3) and the timing stores; before and after share one private render cache, and the diff must be empty | Future-proof: MuJoCo renders differ in their last bits and a photo's id is its bytes' hash, so fresh renders show false differences |
| The mission (V1)? | Text evidence declared by `loci.mission` on `place` `{evidence, from, to?}`; the latest in force at a world time is the mission then | Future-proof: missions change, and the record says which one each claim served |
| A run's mission? | `Known.mission_at()` with no time, the latest open mission, as the run starts; kept on the run (`runs.mission`, an additive column: older ledgers read None). A session run begun before any mission keeps None (*as built*) | Simple: deterministic in tests and replays, and a run is never edited |
| Interest (V1)? | `loci.interest {level 0..1, why}` on a thing, handle, region or named point, written by the agent; loci never computes it and uses it only to rank | Future-proof: what matters stays in prompts and the agent's reasoning (VISION.md) |
| Label distributions (V2)? | An optional `labels {text: p}` on `loci.label` and `loci.sighting`: 1 to 10 entries, p in (0, 1], summing to at most 1; a sighting's uncertainty `p` is the chance it is real | Simple: one shape for the two attributes V2 names together |
| An agent's trust family (V7)? | `agent/<model>`, from `--model`; `Trust` takes its priors as data (an exact family, else its base before the slash). Defaults: people 0.9, loci's own producers 0.9, api and cli 0.7, agents 0.6, new families 0 | Future-proof: a new model is a new family with no code change |
| A place's own priors? | `place.json`'s `"priors"`, a family or base to a weight from 0 to 1, checked when the place opens (`invalid_config`); the exact family beats its base. No second `tool_priors` key is read (*as built*) | Future-proof: new models and tools need no code |
| A retracted claim in the scorecard? | A check its family failed, counted against the withdrawn claim's own family only | Simple: a correction is the plainest check there is |
| What is a tool (V6)? | A producer with a manifest (name, version, inputs, outputs, cost, error model), recorded in each run's params | Simple: one protocol, the producers' own; the error model is data, not code |
| How do tools register? | Entry points in the group `loci.tools` (`LOCI_TOOLS` for tests and child processes); the core imports none | Future-proof: swapping a detector is a new package and a new family, never a schema change |
| When does a tool load? | When first needed (an add with auto tools, `process`, the MCP server's start); modes are checked when the place opens | Future-proof: a place stays readable where its tools are not installed |
| Where does an auto tool's run go? | Inside `add`'s write, one run per tool, all or nothing with the add | Simple: its claims are in the store when `add` returns |
| A tool's `p_miss` on a search over several labels? | The highest miss rate among them, per class where known (*as built*) | Elegant: a search never claims more than its weakest class earns |
| A tool's prior reliability? | 1 − its false positive rate; none stated means shadow (*as built*). Not yet passed to trust: tools stay in shadow until trusted by declaration or a `priors` entry, pending V6's cap | Simple: the error model's own number |
| Where does a claim batch go (V11)? | The handle's session run, in one write, all or nothing, at most 200 (`too_many` above) (*as built*) | Simple: the same run as the agent's single claims, with `produce`'s atomicity |
| How is `loci.eval` built? | Pure metric functions over plain types; only `adapter.py` touches a Place | Simple: the metrics are tested without a store |
| `speed_coverage`'s gate? | None: tracked, not gated (E2E-SPEC §7 item 7 states no threshold) | Simple: no invented threshold |
| Interest in the adapter? | The latest claimed, by `recorded_at` when timeless declarations tie; from any family (*as built*) | Simple: V1's "the latest wins" |
| `measure(a, b, relative_to=c)` (V4)? | ratio = \|a − b\| / \|a − c\|; the answer's `ratio_to` names c (*as built*) | Simple: a is shared by both distances, so no extra argument is needed |
| A photo with no camera, at lift time? | V4's stated default (70°, σ 25°), with width and height from the depth map's own shape, named in `how` | Simple: the only pixel size there is at lift time |
| V4's heading and tilt doubt on lifted sightings? | Not built. Reusing `loci.heading`'s and `loci.up`'s own sigma was tried and reverted (29 of loci's e2e checks broke); only the camera's field-of-view doubt is carried | Future-proof: an unsound doubt is worse than a named gap; the doubt belongs to the fitted pose's rotation (`posegraph.py`) |
| A rig (V5)? | `loci.rig` on a device: `{cameras: [{name, camera, mount}], clock_sync_sigma_s?, imu?: {heading_sigma_deg?}}`, 1 to 8 uniquely named cameras; `loci.taken_by` gains an optional `camera`, else the rig's first (*as built*). It expands to a photo's camera and mount only at resolve time | Future-proof: nothing derived is written. Elegant: every reader of a photo's camera or mount gets the rig with no change |
| Where does a photo's camera come from? | `Frames.intrinsics(photo)`, for every reader (`measure`, `looks`, `shapes`, `layout`): pinhole, field of view or a rig's camera | Elegant: one owner. Field-of-view cameras made `changes`, `entities`, `rooms`, `space` and `size` fail with a KeyError until the stage 2 merge fixed it |
| Claim checks shared by attributes? | `checks.py`, `camera_vocabulary.py` and `rig_vocabulary.py`, out of `vocabulary.py`, standard library only and in `test_architecture.py`'s record set | Simple: one concept per module, under the size limit |
| The agenda's order (V3)? | Interest times how unsettled (identity 1 − \|2p − 1\|; a place unknown in metres 1), then age. An item with no `loci.interest` ranks as before; a pair takes the highest level declared on either side, and full weight only when neither has one | Elegant: strictly additive, no change for stores without interest |
| Where does the e2e bench live (E2E-SPEC §3, §5, §6, §9)? | Scenario and tier files in `e2e/bench/` (TOML); the run config, dataset readers, edits, harnesses, scripted agent and runner in `loci.eval` | Simple: data apart from code |
| What does a harness do? | Builds what a live call would run (command line, folder, isolated config) and parses a transcript; it never starts a process | Future-proof: tested without a paid call; live runs go behind the same interface |
| A scenario's tolerances and question wording? | Left out, with `open_questions` in each file saying what a person must fix; nothing invented | Future-proof: E2E-SPEC gives no number |
| Which config fields are matrix axes? | A list on `[run]`'s fields or on `[sensors]`' `images`, `time`, `gps`, `rig`; `keep` is never expanded; a list as a `[toolbox]` mode is an axis (*as built*) | Simple |
| The full tier's model and effort pairs? | Explicit files retain custom profiles; `--harness` with `--compare-models` replaces only model/effort/provider with the selected exact pair | Simple: no general linked-axis syntax is needed |

**Handoff completion decisions** (26 September 2026; review and verification results in FINDINGS.md):

| Question | Decision | Rule that decided it |
| --- | --- | --- |
| A tool's calibrated prior (V6)? | Only a recorded manifest with `error_model.calibration {source, samples}` and a measured fraction of emitted claims that were wrong supplies `1 - false_positive_rate`. No calibration means shadow. Cap at the representable float immediately below the smallest base/configured agent prior; explicit place priors and `loci.trust` override it. Never infer search recall from precision or bootstrap `loci.interest` from tool error rates | Future-proof: historical claims retain the calibration they were made under, without importing installed tools. Simple: no arbitrary cap margin or automatic trust promotion |
| How do tool checks change trust? | The scorecard reports checks and recommends a visible `loci.trust` declaration; it does not silently update the record or weights. Report the latest active claim's weight | Elegant: the same append-only correction mechanism |
| Candidates on the agenda (V3)? | Candidate, identity and geometry-gap items share interest times unsettledness, then oldest relevant evidence; pins and maintenance keep their priority. Candidate items cease at `p_exists >= 0.5` or after refutation, and carry handles, evidence and a camera look when measurable | Elegant: one ranking rule; what matters stays the agent's claim |
| World time in the world view (V9)? | `view('world', at=)` uses timeline state and its 95% radius, cuts the robot path at that time, draws candidates faint and gone things crossed, and keeps three projections per island in that island's units. The companion HTML keeps full history for its slider | Simple: the same timeline every query reads; unrelated islands never imply a shared metric frame |
| The handoff's between-sighting sample shortfall? | Draw a fixed quota from actual fill support and report its duration, alongside independently sampled unconditional placements. Keep the 200-per-subject sample count and 90% coverage gate | Future-proof: a stricter motion test cannot fail merely by exhausting a rejection loop, and missing support remains visible |
| Labels remembered by a track? | Compare a new sighting with the track's accumulated trust-weighted label distribution, using the existing overlap floor. A single association no longer replaces all earlier label evidence; latest-kind motion policy remains separate | Future-proof: observations accumulate rather than being forgotten after one erroneous join. This supersedes the latest-photo distribution used in stages 1–3 |
| Supplemental tool sightings? | Resolve detection/label, embedding and mask fields independently from the claims that supply them, before producer-family deduplication; label and its distribution stay together. Supplements do not create implicit certainty or inherit another tool's label | Future-proof: optional producers compose without erasing provenance or unrelated evidence |
| Unknown recall and worker upgrades? | Omitted, uncalibrated recall becomes `p_miss=1`, including under explicit trust. Reject a worker whose reported name/version conflicts with its bound manifest before recording any drafts | Future-proof: confidence never comes from an unmeasured rate or another version's calibration |
| Incremental tracking scope? | Reuse only a strict chronological photo extension with unchanged old claims, geometry and trust; incompatible fits, sizes, joins and identity judgements rebuild. Rebuild rather than lose derived impossible-join diagnostics | Simple: conservative admission keeps a disposable cache equivalent to a fresh resolve |
| Bench truth and visibility? | ARKit object truth comes from official oriented boxes, room extent from the official mesh, and frame visibility from more than 20 measured depth points inside the box. Missing support is unknown. EuRoC camera truth is bounded and converted from body pose through sensor calibration | Future-proof: independently specified evidence and explicit unavailable channels, never an empty-scene assumption |
| Free simulated perception? | A seeded evaluator-side error model may turn held-out truth into noisy observations; the store receives only the run's allowed sensor channels and never truth IDs or evaluator paths. Paid agents see staged replay data only | Simple: one replay and grading contract with truth isolated from consumers |
| Benchmark failures? | Freeze question wording and tolerances before runs. Save failed accuracy, honesty and improvement gates; unsupported taxonomy or surface truth blocks a scenario. Do not make an oracle answer from truth to clear a gate | Future-proof: tests measure the vision instead of defining success after seeing results |
| Shared fitted camera doubt? | Keep camera-local measurement uncertainty and the camera's pose source separately. Relative draws share pose perturbations and use exact rotations; a common rigid pose cancels from same-photo distances. Marginals retain curvature for consumers that do not sample | Future-proof: uncertainty keeps its dependence structure instead of pretending correlated readings are independent |
| Combining camera-backed observations? | Distinct explicit camera poses with exact calibration average with their precision weights, one observation per photo, retaining each photo's shared translation contribution. Fitted-path or unknown dependence, including uncertain/default lens calibration in lifted points, keeps the actual observation with least covariance trace. Timelines, still places and multi-position claims use the same owner; independent frame-only claims keep their existing fusion | Simple: use independent information when supplied, retain shared uncertainty, and avoid a general covariance framework; explicit poses do not make a repeated lens assumption independent |
| Shape error in an explicit-camera mean? | Carry the same physical half-thickness error through each observation's viewing ray and mean weight, then count it once. Keep local measurement noise and independent camera translations separate | Elegant: propagate the uncertainty already supplied; an isotropic floor invents doubt perpendicular to the rays and hides resolved movement |
| Conflicting instances from one producer run? | Separate overlapping regions only when current effective, positive-weight evidence from the same run actually supplies disjoint labels, unless an identity claim joins them. Unused or obsolete claims cannot supply that distinction. Cross-producer duplicate votes and overlapping distributions retain grouping; explicit same-photo identity claims retain their p | Simple: the same attribution and identity vocabulary owns the decision; geometry must not erase distinct instances and raw unrelated claims must not invent them |
| Gravity transported through fitted cameras? | Choose the gravity reading with least sensor-plus-pose angular uncertainty. Explicit frame axes remain authoritative; readings without fitted pose error retain their existing average | Simple: the same representative-source principle prevents correlated camera drift from tilting the world axes |
| A slow departure hidden by overlapping adjacent observations? | Use the full 99.7% relative covariance ellipsoid and existing movement minimum. An older representative detects accumulated displacement; continued motion uses an advancing observation span derived from the first resolved move. Confirming evidence starts an entity's still core, while the earlier transition and actual trailing witness bound its stop. The robot keeps its existing boundary rule | Simple: retain the observed evidence and its uncertainty without a tuned time window, sticky movement or predicted positions |
| Shared uncertainty between interpolation endpoints? | Camera-backed endpoints use a convex covariance blend; source-less independent endpoints retain squared weights. Gap admission and returned fills use one helper and the existing motion allowance | Simple: a conservative correlation bound without retaining a new covariance graph |
| Room membership after furniture moves? | Use its place at the store's current world time and exclude current movement or missing placement. Earlier movement does not exclude furniture that has stopped; a gone thing's historical place does not put it in the room | Simple: reuse the existing state resolver instead of treating whole-history motion as current state |
| A found box near an uncertain place? | Compare its label with retained label support, including unlisted words. Compatible ranged positions or an unplaced box overlapping projected 95% uncertainty leave occupancy undecided; they prove neither absence nor identity. An occupied previous look does not establish arrival | Future-proof: observations and their uncertainty cannot disappear merely because identity remains unresolved. Simple: reuse label overlap and shared covariance, with no object-specific synonyms |
| Contradictory categories at the same place? | For geometric likelihood g, new-thing density n, existing label factor f and continuous overlap o, use `[min(g,n)·f + max(g−n,0)·o]·R`, with appearance likelihood ratio R. Negative geometry remains evidence; overlapping category mass admits positive geometry, and the existing floor preserves a nonzero conflict hypothesis. Discover candidates regardless of their winning kind | Future-proof: a tiny label change or contrary appearance cannot bypass the evidence rule. Simple: existing overlap, floor and likelihood ratio, with no new threshold |
| Appearance and the place-only gap cap? | Preserve competition, then cap normalized p at `O·R/(1+O·R)`, where `O=P_PLACE_ONLY/(1−P_PLACE_ONLY)`. R is 1 with no/neutral appearance. Retain an otherwise competitive unjoined winner rejected by its cap as a boundary candidate for existing vacancy checks | Elegant: one continuous odds rule preserves ambiguity and candidate competition; negative evidence cannot remove a cap and increase confidence |
| A moving tail before an observed empty-place return? | Inspect an earlier observed still place only when a real gap separates a later observation compatible with that same place. Its actual empty watch removes place evidence for identity; it does not invent a still endpoint or assert that a thing last seen moving is now gone | Simple: reuse retained places, gaps and vacancy evidence; ordinary onward movement does not become disappearance |
| Assumed-camera absence? | If lens uncertainty can shift the projected place outside the confirmed patch, report cannot tell; a stated default never justifies a 99% absence by itself | Future-proof: unknown remains an answer when calibration cannot support the conclusion |
| Label uncertainty across an unwatched gap? | Preserve the neutral new-thing likelihood before multiplying by label overlap, continuously even below overlap 1. The existing disagreement floor still penalizes different kinds | Elegant: probability distributions must not trigger a discontinuous policy intended for exact label equality |
| Reproducible evaluator resume? | Verify ledger, evidence and place configuration, excluding disposable caches. Disable reuse/regrade with active opaque producers whose full implementation/assets cannot be identified; explicitly block unsupported auto reconstruction before ingestion | Simple: honest limits instead of stale success or silently skipped processing |
| Paid attempt accounting? | Persist pending cost before each call and completed cost immediately afterward, independently of canonical cached results. Unknown interrupted cost blocks retry; known prior spend reduces the remaining budget | Future-proof: cache invalidation and process interruption do not reset authorization |
| Improvement across image counts? | Compare aggregate metrics only on identical per-seed truth populations. Changed or missing population IDs give an unavailable comparison with separate denominators, not a pass or failure | Simple: no causal conclusion from changing the thing being measured |
| Interchangeable controlling agents? | Shared adapters and paired profiles serve rendered and real-data runners. Select a provider and its exact weaker/stronger pair; retain the same evidence, seeds, questions and grading. Model-order comparisons are diagnostic, with unmatched populations unavailable | Future-proof: model improvements change observations, not the record or test definitions. Simple: no provider/model cartesian product |
| A CLI without dollar accounting? | Explicit `budget.mode="usage"` bounds replay turns and wall time, with paid opt-in, no dollar ceiling and unknown cost reported as unknown. Dollar mode retains durable spend accounting and is rejected by Codex | Simple: expose the limit directly instead of estimating a misleading financial guarantee |
| Haiku's unsupported effort setting? | `effort="default"` omits the CLI effort flag. Haiku 4.5 uses default; Sonnet 5, GPT-6 Luna and GPT-6 Sol use xhigh in the paired profiles | Future-proof: record actual supported controls, not an effort setting the model cannot honor |

**Open at handoff, for Dan** (historical readings; the completion decisions above supersede resolved items):
- **V6's tool-prior cap.** "Capped below the agent's until checked": which agent prior (the base or an `agent/<model>`),
  how far below (min() would tie), and what "checked" means. Until then a tool's error-model prior is not passed to
  trust.
- **V6's error model.** prior = 1 − false_positive_rate; over several labels, `p_miss` is the highest miss rate among
  them; `labels: []` is read as no labels (untested).
- **V11: a claim batch's run.** The handle's session run, not a run of its own.
- **E2E-SPEC §7.** Label ECE over top-1 (confidence, correct) pairs, not whole distributions; `speed_coverage` has no
  gate.
- **Interest across families in the grader.** The adapter takes the latest interest from any family; V1 says the
  latest per family. Whose interest counts when a person and an agent disagree?
- **The tracker's modules.** `tracking.py`, `scores.py` and `assignment.py` are recorded here as the tracker's, with
  `things.py`, for whichever stage owns identity next.
- **V4's orientation doubt.** The photo's own `loci.heading`/`loci.up` doubt, or the fitted pose's rotation doubt
  (which `posegraph.py` does not carry yet)?
- **V4 and V5 names.** `relative_to`'s ratio \|a − b\| / \|a − c\|; `loci.rig`'s shape; `loci.taken_by`'s `camera`.
- **The default camera beyond `measure`.** A photo with neither `loci.camera` nor a rig camera is skipped by presence,
  `size`, `space` and `rooms`, while `measure`'s lift uses V4's 70° default.
- **V8 step 1's target.** 540 photos under 5 s is missed; the tracker dominates what is left (FINDINGS).
- **E2E-SPEC's bench.** How a list is told from a matrix axis; the model and effort pairing; "all frames" (read as a
  large `images` clamped to the capture); the name `scripted` for layer A's harness; ARKitScenes truth (the downloaded
  slice has no 3D boxes or mesh); every scenario's tolerances and question wording; the smoke tier's floor and ceiling
  read as `rig` false and true, with `edges` off in both.
- **Row 2's fill horizon (stage 3).** `A_TURN`=3 cuts a self-mover's fill horizon from ~24 s to ~9.4 s before
  `R95_MAX` (50 m); e2e seed 2 rung 1's `closest` share (0.538, under 0.90) and `pass_and_park` rung 1 `closest`'s
  lower bound (0.2-0.4 m over the 4.39 m truth, observed to vary between runs) both fail from it. `A_TURN`=0 clears
  both, but row 2 was accepted as written; not changed here (FINDINGS, 26 September).
- **An unisolated stage-3 regression.** e2e seed 2 rung 1 `between` (400 truth, gets 367) and `car: between` (200,
  gets 167); reproduces on lane S1 alone; not `A_TURN`; rows 1, 3, 4 not bisected against it (FINDINGS, 26 September).
- **Row 4's footprint and `test_oracle.py`'s rooms check.** Fails at this stage's HEAD (`abs_distance` 1.368 vs. 2.15,
  `object_size` 125 vs. 180); passes at d3ec63b and with `MAX_FOOTPRINT_PX` reverted to its old value. How a
  projected-box median should read furniture is undecided (FINDINGS, 26 September).
- **Row 5's box-centre widening** (half the box's extent along the ray): tried and reverted (a wider sigma let
  distinct nearby movable things merge); `RELOCATED_M` built instead, now chi-square-aware (stage 3's integration),
  which changes row 5's semantics from what lane S2 shipped -- worth confirming.
- **Not built, by plan:** V6's heavy tools; V8 step 2; V9; `docs/agents.md` (V11); layer C; any live run.

---

## 13. The two examples, end to end

**Two forest photos 100 feet apart.**
1. Each photo registers into its own island, since nothing overlaps.
2. You say they're the same forest and "the second is about 100 feet north". The agent writes a place declaration and a
   word-link claim (30 m north, ±10 m).
3. `measure(tree-A, tree-B)` answers about 31 m (21–41 m), "linked only by your description". The agenda suggests a
   photo from between them.
4. Later photos bridge the islands and the frames resolver merges them. The pinned question re-answers 31.4 m
   (31.0–31.8 m) and notifies the agent. The old answer stays reproducible as of its record time.

**A car in two city photos.**
1. Photos at 10:02:01 and 10:02:05 register to one island on the buildings, with movable classes masked out.
2. Each photo has a car sighting. The appearance match is high, and a 44 m move in 4 s is plausible for a car. A
   same-model car parked nearby holds the identity at p = 0.62.
3. The answer: 11.1 m/s (9.2–13.0) *if* it is the same car, and `trajectory(car-3)` draws the path with times.
4. The agenda asks the agent to compare the two crops. Its "same car: same roof rack" is a claim that raises the
   probability and tightens the answer.

---

## 14. What is new here

1. **Evidence, claims and beliefs with two time axes, applied to 3D space, identity and motion.**
2. **One factor graph for where and when**, including device clocks treated as frames.
3. **Islands joined by typed links**, including links stated in words, with merges that can be undone.
4. **One reliability rule** that gives trust, shadow mode and a handover to better models, including the agent itself.
5. **Identity hypotheses as queryable objects**, and answers conditioned on them.
6. **Helper views offered per client model**, only where measured to help.
7. **An interface that mirrors the data model**: five tools, three views of the same handles.
8. **The record in SQLite and files**; everything else is a rebuildable cache.

---

## 15. Building the store

| Step | Delivers |
| --- | --- |
| S0 (**built** 2026-09-23) | Evidence, the ledger (claims, runs), `add`/`claim`/`retract`/`produce` with validation, retraction and restoring, as-of reads, names, the text and card views, `CommandProducer`, the CLI; standard library only |
| S1 (**built** 2026-09-23) | Frames resolver: islands from poses (join on two shared photos or two metric frames, pivot links otherwise), scale from metric frames, distances, sizes and GPS baselines (fused in log space, outliers rejected), up and compass, word links, GPS anchors, device clocks; `measure`, `at`, `islands`, `unknowns`, `camera_path` by Monte Carlo over every uncertainty, with honest unknowns and fixes |
| S2 (**built** 2026-09-23) | Things resolver: a multi-target tracker over sightings and named regions (still, moving and constant-velocity hypotheses, explicit `same_as` first, identity probabilities kept); `entities`, `find`, `velocity`, `trajectory`, `between`, `changes` (gone only when a later depth map saw past the spot) |
| S3 (**built** 2026-09-23) | Trust from declarations, producer scorecards, `what_would_change`, `diff`, the agenda, pins, producers that add evidence (`{"add": path, "as": key}`) |
| S4 (**built** 2026-09-23) | The plan and photo views (PNG), JSON and PLY exports, the EXIF producer, the MCP server (five tools, three resources, images for pictures, results kept under the client's limit), `loci serve`/`produce`/`export` |
| S5 (**built** 2026-09-24) | What the e2e suite showed missing: a thing's size and the gap between two things from its surface (depth inside its boxes, pruned to the boxes' visual hull; `size`, `measure` closest points), the space and its rooms from depth alone (walls above 1.5 m, doorways split at their lintels or narrow necks; `space`, `rooms` with areas and the things in each), islands joined through things both saw (landmarks: a turn about up and a shift fitted to three or more matches, checked against the compass), and compass bearings in `measure` |
| S6 (**built** 2026-09-24) | A moving camera with nothing but commands: `loci.motion` (relative moves, "the same place") fitted with outlier rejection into a metric frame; `loci.up`; `camera_path` with positions from the window's first photo (forward, left, up), 95% radii and legs from the fit's own covariance, `last_s`; `near` (have I been here before); `docs/` for agents with a generated reference |
| E2E (**built** 2026-09-24) | `e2e/`: MuJoCo scenes with exact truth, simulated sensors with real flaws, seven scenarios, a model-free oracle, and a live harness comparing Claude Code with loci against the same readings as files plus Python. Results and the loci fixes they drove: `e2e/RESULTS.md` |
| T0 (**built** 2026-09-24) | Today's answers made honest (TIME-SPEC §3): `answers.py` (time text, photos as times, `radius95`, placement and unknown shapes, caps, argument signatures) and `upkeep.py`; unknown arguments and attributes refused; kinds from the label's head noun (`kinds.py`); `same_as`, `label` and `note` on thing handles expanded at resolve time, and refused at write time when the handle names nothing (`identity.py`); best-estimate speeds and path lengths, and unknown totals where legs cannot be measured; long answers with totals first and capped lists; `seen_at`, `age_s` and `time_gap_s` on placed answers; the vocabulary `loci.searched`, `loci.kind` and the subject `robot` |
| L (**built** 2026-09-24) | The ladder in loci's own scenes (`e2e/`): rung feeds 0–3, the scripted agent, five time scenarios, graders, planted errors and ablations; the fast car and the lookalikes measured against today's tracker (`e2e/RESULTS.md`) |
| T1 (**built** 2026-09-25) | Answers at a time (TIME-SPEC §4, §8.1): each subject's timeline (`timeline.py`, `episodes.py`, `positions.py`: instants, one moment one instant, still and moving episodes, gaps, step series of timed positions) and `state(subject, t)` in four states (gone waits for T3); `Entity.motion` from episodes; claims over world time (`claims(at=, since=, until=)`, `world` on every claim) and `valid_from` in the trust key; the belief cache (`Place.beliefs`, keyed by the record's tip, read from one snapshot; colliding inserts refused); `at`, `measure`, `between`, `entities`, `find` and `velocity` at a time with placement blocks, `trajectory` as episodes, `camera_path` stays, `near` visits (`placed.py`, `journeys.py`, `visits.py`); T1's questions in e2e. Its §9.0 gate is still open (FINDINGS) |
| T3, T4 in part (**built early** 2026-09-25) | As pure functions, used from T3 and T4 on: looks, watches and vacated places (`looks.py`, TIME-SPEC §6.2–6.3); `Kinds` over the kind table and `loci.kind`, the label factor and vote, and the prism (`identity.reach`, `possible`; §7.1–7.3) |
| T2 (**built** 2026-09-25) | A distance over a window (TIME-SPEC §5, `series.py`): `measure(a, b, since=, until=, last_s=, within_m=, detail=)` over both subjects' instants and the closest points between them, with the closest approach, first and last, unknown spans, a capped series, and with `within_m` periods, `ever` and `true_for_s` |
| T3 (**built** 2026-09-25; presence as evidence **built** 2026-10-17) | Absence and presence (§6): presence on every timeline the beliefs build, `confirmed_until` on placed and last seen answers, each thing's presence in `entities` and `find`; `changes(since=, until=, near=, radius_m=15, detail=)` in `changes.py` with gone, arrived, moved, changed, unchanged, not_seen and not_checked. Since 17 October the `gone` state comes only from the agent's `loci.gone`; loci's looks are evidence (`at`'s `looked_since`, the `p_gone` hint, weak looks labelled; §12) |
| T4 (**built** 2026-09-25) | Identity across gaps (§7): the tracker's continuous and gap regimes, the prism in every join, top-down densities for movers, the label factor instead of a veto, appearance as a likelihood ratio, joins on place alone capped at 0.75 and kept as questions, place-blind pairs from vacated places (`likelihood.py`, `things.py`, `identity.py`); `same_as` plausibility (`implausible_same_as`, on the agenda); `same(a, b=None, max_speed_mps=)` (`sameness.py`); gap joins as open identity questions with `rests_on`, on the agenda by even odds, then the longest gap |
| T5 (**built** 2026-09-25) | Properties that change (§8.2–8.3, `properties.py`): a thing's labels and extensions at a time, latest-at from photos and timed handle claims, in `at`, and the changed class of `changes` |
| T2–T5 in e2e (**built** 2026-09-25) | Every time question landed at rungs 0–3 and seeds 1 and 2, known failures named check by check with their shapes; interval coverage (§9.4), identity (§9.3) and presence (§9.5) tracked; loci's own seconds on a synthetic store (`e2e/RESULTS.md`). The §9.0 gates of T1–T5 do not all pass yet (FINDINGS) |
| Next | A patrol benchmark (a drone over a scene, frames seconds apart, commands, revisits) in `e2e/`; model add-ons as `CommandProducer` workers (docs/add-ons.md: MapAnything-Apache or DA3-Base for moves and depth, MegaLoc for revisits, Grounding DINO/OWLv2 + SAM 2.1 for masks, which fix occluded boxes and counting, SigLIP 2/DINOv2 for identity); resource subscriptions |
