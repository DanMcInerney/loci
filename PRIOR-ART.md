# What loci can learn about time from moving-object databases, scene logs and robot knowledge bases

Research of 24 September 2026. Seven systems were studied: MobilityDB/MEOS, SECONDO, OGC Moving Features (MF-JSON),
Rerun, Khronos, OpenUSD and KnowRob. Alongside them, loci's own code was audited against the questions an agent driving
a robot asks. The eight reports, with sources and code references, are in [prior-art/](prior-art/). Everything below is a
**proposal** (STORE.md's label: ours, untested) unless marked **run**, meaning it was confirmed by running loci on a
scratch store.

The goal the recommendations serve: a coding agent (Claude Code, Codex) asks loci how objects moved and changed, where
the robot has been, how far apart things were over time, and whether the car it sees now is the car it saw ten minutes
ago. The robot's own software feeds loci.

The recommendations (§4–§10) were simplified by a second review ([REVIEW-TIME-SPEC.md](REVIEW-TIME-SPEC.md)), which held
them to loci's purpose: best-effort answers with honest doubt, from inputs as fuzzy as one cheap camera and an LLM. The
changes:
- four states instead of seven;
- windows evaluated at the subjects' own times, with no per-sample maths and no `when` query;
- looks with three outcomes;
- identity that settles only the easy cases and hands the rest to appearance or the agent.

[TIME-SPEC.md](TIME-SPEC.md) is the build spec, and its §14 lists what was set aside. The research (§1–§3, §11) stands
as written.

---

## 1. The finding

All seven systems rest on the same idea, in different words:

> A value that changes is a function of time. It is defined only where evidence supports it, and every question is
> that function asked at a time, or over a window.

MobilityDB calls it lifting, SECONDO temporal lifting, OGC `pointAtTime`, Rerun latest-at, Khronos presence
intervals, USD value resolution, and KnowRob time-scoped queries.

loci stores world time on every claim (`valid_from`, `valid_to`), but **no resolver reads it** (grep: only the ledger,
`beliefs.Claim` and the write paths). There is no function for "where was X at time t". Every position query answers
for an unstated "now":
- a moving thing sits at its latest sighting, however old (`things.py:374-377`);
- a still thing sits at all its sightings combined (`things.py:378-383`).

STORE.md §7 promises interpolation, gaps and a persistence filter; none is in the code.

The audit asked 40 questions a drone or rover agent would ask ([loci-audit.md](prior-art/loci-audit.md) §1):
- **5 answered** with one or two calls and the finished number;
- **18 partly**;
- **17 not at all**.

Only belief over record time (`as_known_at`, `diff`) is well served. Distance over time, events, changing properties and
counting over time have no working question. Some of today's answers are wrong rather than missing (§2).

The fix is mostly one resolver function, a subject's state at a time, plus time arguments on the queries loci already
has. No new layer and no stored derivations are needed, and none of these systems becomes a dependency.

---

## 2. What loci gets wrong today

Each row was confirmed by running loci on a scratch store with its public API, except where the row says **code**
(read in the code, not run). Several were found independently by two or three reports; the source column names the
report whose run is behind the numbers.

| # | Wrong answer | Cause | Source | Fix size |
| --- | --- | --- | --- | --- |
| W1 | `at(car, at=…)` and `measure(car, gate, at=…)` return today's answer, with no warning. `claims(attribute="loci.sightin")` returns `[]` | Unknown keyword arguments are ignored (`queries.py:103-143`), and attribute names are not checked (`queries.py:144-147`) | audit; rerun §3.1 | small |
| W2 | `measure(car, bus)` = 12.2 m (11.8–12.7), from sightings **599 s apart**, while `changes()` in the same store says the car is gone | Each operand is placed at its own latest sighting, and the answer carries no times (`measure.py:326-348`, `things.py:374-377`) | rerun §3.1 | small to report the times; medium to fix (§4) |
| W3 | Botyard labels detections `"red car"`, which splits one drive into **10 things**, none of them moving. A second red car is joined to a fragment and "moved 10.6 m" | A thing's kind is looked up by the whole label (`things.py:78-85`); `red-car` is not a kind, so it is treated as furniture. Botyard sends `color + class` (`botyard/src/botyard/memory.py:192`) | audit | small |
| W4 | A detector that says `truck` once turns one car into two things, with no open identity question. By the same rule (**code**), a door labelled `open` then `closed` would split | Differing labels can never join (`things.py:121`, `221-223`) | openusd §3.2 | small |
| W5 | Claims written on the entity handles `entities()` shows the agent (`loci.same_as`, `loci.label`, `loci.note`) have **no effect** and raise no error. An agent following the MCP guide ("relabel … loci.label on the thing", `mcp_server.py:32`) cannot repair W3 | Identity claims are matched only against the sighting pairs the tracker weighs (`things.py:203-208`, `299-306`). Labels and notes are read per sighting (`things.py:173-185`, `entities.py:73`) | audit; openusd §3.2 | small |
| W6 | A parked car's speed is 1.14 m/s (0.34–2.31) | The sampled median of vector norms (`entities.py:122-123`); `measure` already fixed this (`measure.py:334-338`) | audit | small |
| W7 | `changes(since=10:10)` says a car parked since 10:00:40 "moved 59.2 m"; a 50 m move is reported as 92 m | The "before" place is every pre-window sighting combined, i.e. the average of its drive (`entities.py:246-252`) | audit | small |
| W8 | A car leaves (a depth photo sees its empty spot at 10:05) and a same-model car parks there at 10:10. loci: **one car, static, identity p 0.99999**, "0.001 m/s", `changes()` = nothing | Position alone decides identity. A same-spot lookalike beats the new-thing density by 10⁴, and absence evidence never reaches the tracker (`things.py:39`, `217-253`) | khronos §3 (A) | medium (§6) |
| W9 | The same car seen again 596 s later: 3 m away is "same" (p 0.996), 8 m away "different" (p 0.0005). Neither shows as a question. Past 600 s the answer flips: the same 8 m re-sighting joins at p 0.93 | Inside `MOVING_WINDOW_S` (600 s), a car's "went on" hypothesis is spread over `MANOEUVRE_MPS`·Δt (1.8 km at 596 s), about 5·10⁻¹² per m³, so it never beats `NEW_THING_DENSITY` (5·10⁻⁶ per m³). Anything beyond the 0.3 m still jitter becomes new. Past 600 s a fixed 5 m "someone moved it" spread takes over (`things.py:36-39`, `239-247`, `281`). Open questions are listed only for 0.2 ≤ p < 0.8 (`entities.py:60`) | audit; re-run by the reviewer | medium (§6) |
| W10 | A robot with ranged detections and no depth maps (botyard) can never learn that something left: "not seen again, but no later photo could tell" | Absence needs a depth reading (`entities.py:182-188`), and no claim says "the detector looked here and saw nothing" | audit; khronos §3 (H) | small to medium (§5) |
| W11 | Two timed `loci.position` claims on a named beacon from one producer (at [0,0,0] from 10:00, at [10,0,0] from 10:05): `at("beacon")` gives only the later one, at any time. A door-state series on one subject would collapse the same way once any resolver reads it (**code**) | `Trust.usable` keeps one claim per (family, subject, attribute, relates) whatever its `valid_from` (`trust.py:40-49`). Keeping both is not enough: `_from_positions` would then average them to [5,0,0], where it never was (`measure.py:136-169`) | openusd §3.2 | small, with §4.1 |
| W12 | On a 20-minute mission (600 photos), `camera_path` is 142 KB and `entities` 52 KB. The MCP cut drops `total_m`, `from_start_m` and `open_identity_questions` | The cut keeps the head (`mcp_server.py:26`, `91-95`), and the finished numbers come after the lists (`path.py:51-54`) | audit | small |
| W13 | `velocity(car, at=10:30)` reports 11.4 m/s "between" sightings 28 minutes earlier, without saying so | Outside the sightings, the nearest pair is used silently (`entities.py:89`) | rerun §3.1 | small |

One further risk is computed from the tracker's constants but not yet run end to end ([secondo.md](prior-art/secondo.md)
§3). On its second sighting, a car at 12 m/s joins its track with p 0.69 after 1 s and p 0.22 after 2 s. Botyard feeds
loci every 2 s, so a fast car passing the robot may split into several things. An e2e run should check this.

**Docs ahead of code**:
- STORE §3: the plausibility check on writes; `loci.member_of` (remove it, §10).
- STORE §5: an incremental belief cache.
- STORE §7: interpolation, gaps, the persistence filter, fitted clock offsets.
- STORE §8: handles that "redirect with an explanation".
- STORE §9 and §12: the USD layer mapping, which is also wrong (§11).
- DESIGN: `loci inspect` (Rerun), `export --usd|--gltf`, `loci reprocess`.

Each should be built or marked as a proposal.

---

## 3. What each system teaches

| System | The idea to take | What to leave |
| --- | --- | --- |
| [MobilityDB / MEOS](prior-art/mobilitydb.md) | A changing value is a set of pieces with gaps between them, and the value in a gap is **unknown**. Relations between two values are evaluated at their shared instants, adding each segment's closest point (a turning point in closed form) and the exact times a threshold is crossed. PR #2765 (merged 2026-09-17) made "unknown" the answer where values share no time. Also: `stops` (dwell) and time-synchronised simplification | The library (no Windows wheels, GPL dependencies, no uncertainty), its box indexes and tiling, and linear fill across long gaps |
| [SECONDO](prior-art/secondo.md) | Define the function first, including where it is undefined, then derive every query from it. A lifted predicate's natural answer is **a list of periods**, and "entered, then left" is a sequence of states. **Space-time prisms**: a thing could only have got from A to B if the gap is under its top speed × the time; this is the missing motion gate for "same car?". Possibly/definitely × sometime/always as answer words | GPL C++ server, query languages, pattern-matching regexes, moving-region geometry, road networks |
| [OGC Moving Features](prior-art/ogc-moving-features.md) | Static and changing properties are separate, and each changing property is its own timed series. The value at t is defined only inside its series. A closest approach is between positions **at the same time**, and MF Access refuses it when the time spans do not overlap. The minimal operation set: `pointAtTime`, `nearestApproach`, `distanceWithin`, `subTrajectory`. MF-JSON works as an export | MF-JSON as the record or the answer shape (no uncertainty, identity asserted, sorted input only), the REST resource model, splines and regression |
| [Rerun](prior-art/rerun.md) | **Latest-at and range** as named primitives. Every result carries the time of its data. Tombstones (Clear) are honoured by every query, not one. A range is bootstrapped with the value in force at its start. A table over time for agents to compute on. Rerun's own agent tooling sends data questions to code, and it added a schema tool because wrong guesses returned empty silently | Entity paths as identity, several unrelated timelines, Arrow/DataFusion/`.rrd` as the store, `rerun-sdk` (145–168 MB, API breaks most releases), and holding the last value for ever |
| [Khronos](prior-art/khronos.md) | **Presence is intervals bounded by evidence on both sides**: last seen absent, first seen, last seen, first seen absent. The change happened in the window between, with the midpoint as the best single guess. Absence only from a look that could have seen the spot. A track ends where consistency breaks. Evaluation over the (belief time, world time) triangle | Geometry-only merging, which joins a same-label lookalike in the same spot. "Present for ever unless contradicted". Dense ray libraries. ROS/C++ |
| [OpenUSD](prior-art/openusd.md) | **One rule for the value at t**: timed samples beat an untimed default; values are held or interpolated; a block marks "no value from here"; the "pre-time" gives the value just before a change. Outside the samples USD holds the nearest value; loci takes the spline option "none" instead. Also a **session layer**: ask *what if* without writing (→ `assume=`, deferred), and opinions anchored to stable paths (→ identity claims on evidence, not on derived handles). Versioned names for extensions | USD as the record, strength order as trust (loci fuses), variant sets for hypotheses, value clips as storage, `usd-core` at runtime (no Linux aarch64 wheel) |
| [KnowRob](prior-art/knowrob.md) | **Time-scoped questions**: at t, during a window, ever (P), always (H), with three-valued answers and a well-founded "no". Relations computed on demand, *at a time*. The robot's executive writes the narrative of what it was doing (NEEMs). An open end means "not known to have ended", never "for ever" | Prolog, OWL, MongoDB and SOMA, epistemic operators (loci's trust and record time already cover them), fixed-threshold relations, checking a relation only at a window's two ends |

---

## 4. One timeline, asked through the queries loci already has

### 4.1 `state(subject, t)`: the one function

A new resolver module (`timeline.py`, NumPy) gives any subject's state at a world time. Every query that places
something calls it instead of `locate`, and nothing it computes is written.

A thing's sightings, in time order, are split into **episodes** using tests loci already has:
- **moving**: consecutive sightings whose displacement clears both noise and `MOVED_MIN_M` (Khronos's rule, `things.py:337-345`);
- **still**: a run of sightings that is one place by the chi-square test (`things.py:130-137`);
- **unseen**: a gap. For a moving thing, a gap is where the fill below becomes too doubtful. For a still thing, a gap is
  sightings further apart than a few of the robot's frame periods. Holding it across pauses that looks confirm is
  deferred (TIME-SPEC §14).

The motion class then describes the current episode, not the thing's whole life. A car that parked, drove and parked
is still, moving, still, instead of one word that depends on how long it was watched.

| When t falls | still episode | moving episode |
| --- | --- | --- |
| At a sighting | that sighting (combined with same-photo duplicates) | that sighting |
| Between two sightings of one episode | held: the episode's combined place | a straight line between the two. Its doubt grows towards mid-gap: σ = `MANOEUVRE_MPS` · (t−t₀)(t₁−t)/(t₁−t₀), the same allowance the tracker used to join them (`things.py:34`, `244`) |
| After the last sighting | **last seen**: its place and `age_s`, refreshed by any later look that confirmed it (`confirmed_until`), not asserted as present | **unknown**: moving when last seen, with its last place, speed and heading. No extrapolation |
| In an unseen gap, or before the first sighting | **unknown**, with the sightings either side (`last_seen`, `next_seen`), what they show ("seen in the same place on both sides, 0.3 m apart"), and the fix | same |
| After evidence it left (§5) | **gone since** a time, a tombstone | same |

**One bound ends every moving fill**: when the 95% radius passes a set limit, the answer becomes unknown. That one number
replaces separate choices from the reports: a maximum gap and a cap of speed × gap. The same bound ends the tracker's
continuous regime (§6). It is checked against simulator truth in loci's own e2e scenes (§9). Still things have no
growing doubt; for them, a pause longer than a few frame periods is a gap.

Between two places of a thing that was *moved* between visits, the answer is unknown for that window and reports
`moved_between: [t1, t2]` with both places. This is USD's pre-time: the value on each side of the change.

**Without `at=`, a query uses each subject's latest known state and says how old it is.** This is Rerun's latest-at,
with the age and doubt Rerun lacks. A parked car last seen ten minutes ago is answered as **last seen** at its place,
with `age_s` 600, so the botyard recall mission (`measure(<latest photo>, car)`, then fly there) keeps working. A thing
that is gone says so. With `at=`, the rules in the table apply strictly.

Why not rerun.md R1's "hold a still thing with its age for ever"? That answer says "present" where nobody has looked.
Khronos, KnowRob and the audit all return unknown instead. "Last seen" keeps both: the place for the agent to use, and no
claim that the thing is still there. Check it against the recall trial before adopting it.

**Timed positions of other subjects.** `loci.position` claims that carry `valid_from` (a beacon, another robot by
radio) become that subject's instants in `state()`, filled by the same rules. Untimed claims keep today's fusion
(`measure.py:136-169`) (mobilitydb.md R6). Together with W11's trust fix, this puts the beacon at [0,0,0] at 10:02 and at
[10,0,0] at 10:06, never at their average.

**The robot is a subject.** `robot` is its body. Its state at t comes from `camera_path` (poses at photos, straight
line between them, the fit's own 95% radius). So `measure("robot", car, …)` works like any other pair.

**Every answer that places something says when its data is from.** It carries `at`, and per subject `seen_at`,
`age_s`, a state (`placed` | `last seen` | `gone` | `unknown`) and `how` (for a place: seen, held, between sightings,
untimed or series; for unknown, why). This is Rerun's rule that every result carries its own time. On its own it would
have exposed W2.

**Sightings without a place.** At the floor, Claude names things in images with no depth or range. Such a sighting still
gives a time: "seen at 10:05, place unknown", never dropped.

### 4.2 Time on the queries that exist

One query name is new: `same` (§6). Everything else gains arguments.

| Query | New arguments | Answers |
| --- | --- | --- |
| `at(subject, at=)` | world time | §4.1's state |
| `measure(a, b, at=)` | world time | the distance at one time, both placed by `state` |
| `measure(a, b, since=, until=, within_m=)` | window, threshold | the distance over the window (§4.3); with `within_m`, the periods within it (§4.4) |
| `between(a, b, at=)`, `entities(at=)`, `find(text, at=)` | world time | computed from states at t; `entities(at=)` counts things still, moving, gone and unknown (for "how many cars were parked at 10:00") |
| `trajectory(thing, since=, until=)` | window | episodes instead of every sighting: `still` {from, to, at_m, seconds}, `moving` {from, to, distance_m, mps with interval}, `unseen` {from, to}; properties over time (§7); positions as `at_m` in `camera_path`'s axes |
| `camera_path(…)` | – | totals first; **stays** (MEOS `stops`: at_m, from, to, seconds); photos evenly spaced, keeping stays and island ends (time-synchronised simplification is deferred) |
| `near(subject, radius_m=)` | – | **visits** {from, to, seconds, closest_m}, the current visit apart, instead of every photo |
| `claims(attribute=, subject=, at=, since=, until=)` | world time, window | claims in force at t; in a window, plus the one in force at its start (Rerun's bootstrap) |
| `changes(since=, until=, near=, radius_m=)` | area | §5 |

Every query **refuses arguments it does not know** and lists the ones it takes (W1). `claims(attribute=)` with an
attribute the store does not hold is refused too, listing the attributes present with counts and first and last world
times (rerun.md R3, after Rerun's schema tool). Any time argument accepts an ISO
time with a zone, or **a photo**, standing for its capture time (Rerun's frame index, without a second timeline).
Agents already think "since the photo where I first saw it".

Every answer is **summary first**: totals, finished numbers and open questions come before any list, and lists are capped
with a count and "narrow with since/until" (W12).

### 4.3 The lifted distance: `measure(a, b, since=, until=)`

This combines MobilityDB's `<->`, nearest approach and synchronisation, and OGC's Type C `nearestApproach`, with loci's
intervals added, at the precision the inputs support.
- The distance is evaluated at the union of both subjects' own times in the window where both have a state. Elsewhere
  the span is reported as `unknown`, with why and the fix.
- Between two such times, the closest point of the straight segment is found in closed form on the best path, as MEOS
  does, and evaluated too. A pass between two frames is then not missed.
- Each evaluated time gets `measure`'s own 95% interval.
- `closest` is `{distance_m, interval_m, at, between}`, where `between` gives the evaluated times either side. The store
  claims no closer time than its samples support. At 10 s frames a car moves 100 m between sightings, so a closest time
  per Monte Carlo sample would be precision the fill cannot support.
- The answer is `closest`, `first`, `last`, `unknown` spans, `identity_p` with a `condition` when a doubtful join carries
  the track (as `velocity` does), and a `series` capped at about 12 rows unless `detail="full"`.

```
query("measure", "robot", "red-car", since="2026-09-24T10:00:00Z", until="2026-09-24T10:10:00Z")
{"closest": {"distance_m": 3.1, "interval_m": [2.2, 4.3], "at": "10:02:13Z", "between": ["10:02:12Z", "10:02:14Z"]},
 "first": {"at": "10:01:50Z", "distance_m": 14.2}, "last": {"at": "10:04:30Z", "distance_m": 21.7},
 "unknown": [{"from": "10:00:00Z", "to": "10:01:50Z", "why": "red-car not seen yet"},
             {"from": "10:04:30Z", "to": "10:10:00Z", "why": "red-car moving when last seen at 10:04:30", "fix": ["a photo of it after 10:04:30"]}],
 "identity_p": 0.93, "condition": "if red-car's sightings are one car (p 0.93)"}
```

### 4.4 Periods: `measure(a, b, since=, until=, within_m=)`

SECONDO's lesson is that a relation over time answers with **periods**. KnowRob's is that "ever" is a summary of those
periods, with three values. loci takes both for the relation agents ask about most, a distance within d, and puts it on
`measure`, which already owns the distance.
- **Periods.** Each evaluated time is `true` (its interval lies under d), `false` (over d) or `unsure` (the interval
  straddles d); a participant with no state gives `unknown`. A switch is reported as bounds (`began_between`,
  `ended_between`), the evaluated times either side, not a point.
- **`ever`**: yes if any period is true; **no only if the whole window is false**; otherwise unknown.
- **`true_for_s`**: `{at_least, at_most}`.
- **Named points.** "Entered the car park" is `within_m` of a named point.

The other relations wait for a need:
- `moving` is already `trajectory`'s episodes, and `present` is §5's presence.
- `between`, `in_view` and `always` over time are deferred until agents need them (TIME-SPEC §14).

KnowRob checks a relation only at a window's two ends, and says in its own code that this is wrong. loci checks it at
every evaluated time.

```
query("measure", "red-car", "robot", since="2026-09-24T10:00:00Z", until="2026-09-24T10:10:00Z", within_m=5)
{"closest": {…}, "ever": "yes", "true_for_s": {"at_least": 0.0, "at_most": 2.0},
 "periods": [{"state": "unknown", "from": "10:00:00Z", "to": "10:01:50Z", "why": "red-car not seen yet"},
             {"state": "false", "from": "10:01:50Z", "to": "10:02:12Z"},
             {"state": "true", "from": "10:02:13Z", "to": "10:02:13Z", "began_between": ["10:02:12Z", "10:02:13Z"],
              "ended_between": ["10:02:13Z", "10:02:14Z"]},
             {"state": "false", "from": "10:02:14Z", "to": "10:04:30Z"},
             {"state": "unknown", "from": "10:04:30Z", "to": "10:10:00Z", "why": "red-car moving when last seen at 10:04:30"}]}
```

There is no query language, only parameters on existing queries (STORE §10).

---

## 5. Absence and presence

**The claim** (Khronos's principle, generalised past depth maps). The robot's software writes one observation per frame
it ran a detector on:

```
loci.searched   subject: <photo>   value: {"labels": ["car", "person"] | ["*"], "range_m": 60, "p_miss": 0.2}
```

It means "this photo was searched for these kinds out to this range, and everything found was claimed as sightings".
The robot's software knows its detector ran. loci knows what should have been seen. A frame with no detections is
today indistinguishable from a frame nobody searched; this makes the difference explicit, as Rerun says absence must
be. `p_miss` is the persistence filter's missed-detection rate, and the scorecard can check it against outcomes. At
the floor, Claude writes it too, when it looked for something and did not see it, with its own `p_miss`.

**Looks.** One resolver function, generalising `_seen_absent` and moved next to the tracker, computes every photo's
look at a thing's place. A look has one of three outcomes, and keeps its reason for answers and fixes:

| outcome | when | evidence |
| --- | --- | --- |
| present | a sighting in that photo joined the thing; or depth at its place matches (Khronos's "persistent"), unless the pixel lies in another thing's box (a lookalike in the bay does not confirm the first car) | presence |
| absent | depth reads beyond it (the median of a small patch, not one pixel); or a `loci.searched` covers its kind and range, and no sighting joined | its `p_miss` (depth: 0.01) |
| none | hidden (depth or a nearer sighting's box in front), not in view, not searched, out of range, or cannot tell (no pose or intrinsics) | none; the reason is kept, so "out of frame" and "cannot tell" are no longer mixed |

A place counts as **vacated** when ∏ p_miss ≤ 0.05 over absences at least 60 s apart, or one depth see-through, or two
detector misses at 0.2 a minute apart. Misses close together share their cause (the angle, an occluder, the light), so
they count once. Khronos's 5 s spacing suits 2 s frames, but not the ladder's 10 s replay: there, three misses in a row
would call a car that is still there gone. `p_gone = 1/(1 + ∏ p_miss)` gives the odds from the counted misses alone.

**Presence.** From sightings and looks, each still episode of a thing gets Khronos's bounds on leaving:

```
"presence": {"confirmed_until": "10:02:10Z", "left_between": ["10:02:10Z", "10:06:10Z"], "p_gone": 0.96,
             "left_by": "10:05:00 and 10:06:10 searched, not found (p_miss 0.2 each)"},
"now": "gone since 10:06:10 at the latest (p_gone 0.96)"   // or "present (seen 10:10:00)" or "unknown: not looked at since 10:00:40"
```

- With no look that could tell, loci says unknown, never Khronos's "for ever".
- A vacated place is a **tombstone** in `state()`, so every query honours it, not only `changes`.
- Arrival bounds, `left_about` and per-visit lists are deferred (TIME-SPEC §14). An arrival is reported as its first
  sighting plus the latest earlier look at that place.

**`changes(since=, until=, near=, radius_m=)`** is "what changed since I was last here".
- With `near` and no `since`, the window starts at the end of the previous **watch** of that area: photos that had it in
  view, not photos taken nearby.
- The classes are `gone`, `arrived`, `moved`, `changed` (properties, §7) and `unchanged`, each with its between bounds
  and evidence as counts, not lists. `returned` is deferred.
- `not_checked` lists the things no photo has looked at since, with the turn and distance to go and look. Khronos
  measures recall over everything that exists, not only what was re-observed.

The persistence filter's survival priors are not adopted now. They would present an assumed dwell time as a
probability. They can come later, only if agents ask for a number rather than "last confirmed 10:02, not looked at
since".

---

## 6. Identity across gaps: `same(a, b=None)`

This is Dan's example: "is the car we saw 10 minutes ago the car we see now?". Today the tracker decides it by position
alone and seldom shows its doubt (W8, W9). The recommendations come from [khronos.md](prior-art/khronos.md),
[secondo.md](prior-art/secondo.md) and [loci-audit.md](prior-art/loci-audit.md).

Their principle, after the second review: **the store settles only the easy cases.** Those are a thing watched
continuously, a join that needs an impossible speed, and a thing seen again in its own spot (as a question). Everything
else goes to appearance or to the agent, at a neutral p, with a fix.

1. **A reachability gate from space-time prisms.** Given the two sightings, the time between them (with both clocks'
   sigma) and a *maximum* speed per kind (a small table, distinct from the typical speeds; overridable per query), the
   answer is `impossible` when even the fastest allowed speed cannot cover the distance in time. The test is in closed
   form, at 1.96σ on both distance and time. The straight line underestimates a road route, so "impossible" is safe
   and "possible" is optimistic, and the answer says so.
   - **The same gate checks every `loci.same_as`.** One that needs more than the kind's maximum speed is listed in
     `entities` and the agenda as "impossible: needs N m/s", instead of silently forcing the join (`things.py:301-305`
     forces it today).
   - This is the plausibility check STORE §3 promises.
2. **After a vacated place, place is no longer evidence.**
   - If looks between the two sightings vacated the old place (§5), then "the same car came back" and "another car took
     the spot" predict the same position.
   - The link then rests on appearance (embeddings) or a `loci.same_as`. With neither, it stays apart at p 0.5, as an
     open question.
   - The tracker does this in the second pass that claims on handles already need (6. below), not with looks inside its
     photo loop.
   - `JOIN_P` must become a strict threshold (`things.py:287` joins at exactly 0.5).
3. **Across a gap, place can raise p, never lower it below neutral.** Today's per-m³ new-thing density, set against a car's
   reach after ten minutes, sends every p to about 0 at any distance (p 1.7·10⁻⁸ for σ = 12 m/s × 600 s).
   - **The first version, and why it was dropped.** It scored "something new" over the observed area, scaled by the
     lookalikes nearby. The second review showed that the areas cancel in any scene a robot covers. That leaves
     p = 0.5/(0.5 + n), which puts the true car, back 30 m away in a lot of 12, at p 0.04: confidently wrong.
   - **Instead**, "it went somewhere" is never scored below "something new":
     - one candidate and no appearance give p 0.5, an open question;
     - candidates of the kind that are free in the same photo share p, so the count comes from the tracker's own
       hypotheses;
     - place alone gives at most 0.75 across an unwatched gap, since a lookalike could have taken the spot.
   - The regime ends where the fill of §4.1 ends, so W9's flip at 600 s goes.
4. **Every long-gap join made on geometry alone appears as an open question**, whatever its p.
5. **The label is an observation, not a gate.** The kind is the label's noun ("red car" → car, W3). Colours and states
   are attributes on the sighting (§7).
   - A different noun multiplies the likelihood by one factor, 0.1, instead of forbidding the join (W4). It is not 0
     (openusd.md R5), so open-vocabulary synonyms and detector confusions can still join.
   - A three-level taxonomy of confusable kinds is deferred until one factor is measured to fail.
   - In one photo, two boxes on one spot are one thing whatever their labels (a detector's car and truck on one vehicle).
   - Unlisted movers (forklift, cart) can be declared with `loci.kind {label, moves, typical_speed_mps, max_speed_mps}`
     on the place. The tracker uses the typical speed, the prism the maximum. This is USD's weakest opinion: the built-in
     table becomes the fallback.
6. **Claims on entity handles are expanded at resolve time.** `loci.same_as`, `loci.label` and `loci.note` written on
   entity handles (W5) are kept as written. When beliefs are resolved, the things resolver expands them after a first
   tracking pass:
   - `same_as` → the boundary pair of sightings (the last of the earlier thing, the first of the later one), the pair
     `_weight` tests;
   - `label` and `note` → every sighting of the thing.

   The answer echoes the anchors, and a handle that no longer resolves is refused with the current handles. Expanding at
   resolve time rather than rewriting at write time (openusd.md R2) keeps what the agent said in the record and writes
   nothing derived (loci-audit.md QW9). This is USD's lesson of stable paths: handles are beliefs; sightings are
   permanent. At the floor, where Claude's sightings often have no place, this is how identity gets settled at all.

**The query** puts it in one call:

```
query("same", "car-e383", "car-5a1c")
{"p": 0.5, "decided": "kept apart", "possible": true,
 "needs_mps": 0.0004, "limit_mps": 70, "gap_s": 600.0, "distance_m": 0.22,
 "rests_on": {"place": "0.22 m apart: the same spot",
              "between": "10:05:00 and 10:06:10 searched, not found: car-e383 left between 10:00:40 and 10:06:10",
              "appearance": "no embeddings on either sighting"},
 "unknown": "the spot was empty in between, so the place cannot tell car-e383 back from another car",
 "fix": ["compare the crops (view kind=photo on e-…#box=… and e-…#box=…), then claim loci.same_as with your p",
         "run the appearance add-on on both photos"]}
```

With `b` omitted, `same(a)` lists earlier things of the same kind as candidates, split into possible and impossible,
with the tracker's p and the appearance cosine.

**Deferred: answers under a hypothesis (`assume=`).** USD's session layer would let an agent ask *what if* without
writing: `velocity(car-c52f, assume=[same_as car-5bac])`. Its value is unmeasured, and it costs a reserved producer
family, a cache bypass and schema changes on every tool. It waits until agents are seen needing it (TIME-SPEC §14).

---

## 7. Properties that change

This comes from OGC's `temporalProperties`, USD's held values and pre-time, SECONDO's `const` units and KnowRob's
scopes.
- **A claim's world time** is its `valid_from`/`valid_to` when given. Otherwise, on a photo or region, it is the photo's
  capture time. Otherwise it has none: untimed, like USD's default. Timed claims win over untimed ones at the times they
  cover.
- **`Trust.usable` adds `valid_from` to its key** (None for untimed claims), so claims about different times are never
  alternatives (W11). The capture-time rule above is for reading a claim's time, not for this key. Keying on capture
  time would be circular for `loci.clock`, which decides that time.
- **Any observation on a sighting is a property of its thing at that photo's time**: `loci.label`, the score, and any
  extension such as `acme.door_state`, `acme.colour` or `acme.plate`. `at(thing, at=)` returns each property's value
  at or before t, the next different value seen, and `changed_between` when they differ. `changes` lists `changed`.
  Trusted producers that disagree at one instant resolve as elsewhere: the highest weight, then the latest.
  Property runs in `trajectory`, `disputed` values and numeric readings wait for a mission that asks (TIME-SPEC §14).
- **Properties are never interpolated.** Values of any type are step values with "last seen / next seen". OGC and USD
  let producers declare interpolation; loci does not need it.
- **An open end means "not known to have ended"**, never "for ever". This is KnowRob's FIXME, settled before anything
  reads `valid_to`.
- **The robot writes its narrative.** This is the NEEM pattern. The robot's executive records what it was doing as an
  extension claim with a start time, e.g. `botyard.task {task: "follow", target: "<photo>#box=…"}` with `valid_from`.
  The target is the sighting the robot locked, or a `loci.name` it declared, never a derived handle. The robot closes the
  task with a new claim that retracts the open one. "Where was the car when I started following it?" is then two calls.

---

## 8. Dan's questions, before and after

| Question | Today | After |
| --- | --- | --- |
| Where was the red car at 10:05? | `at(car, at=…)` silently answers for now (W1) | `at("red-car", at=…)`: its place with doubt and `how`, or "not watched 10:00:58–10:11:00; seen in the same place on both sides" |
| Where is the car now? | Its latest sighting, with no time (W2) | "last seen 10:12:03 at …, 577 s ago", or "gone since 10:15 at the latest" |
| Where have I been in the last 15 minutes? | `camera_path(last_s=900)`, but totals are cut on long missions (W12) | Totals first, stays, capped photo list |
| When was I here before, and for how long? | 28 photo rows for two visits | `near`: 2 visits with from, to, seconds |
| How far apart were the car and the gate at 10:05? | Not answerable (the agent does the arithmetic) | `measure(car, gate, at=…)` |
| How close did the car come to me, and when? | Not answerable | `measure("robot", car, since, until)` → `closest`, with the sample times either side |
| When was the car within 5 m of me? | Not answerable | `measure("robot", car, since, until, within_m=5)` → periods, `ever` |
| Is the car I see now the one from 10 minutes ago? | Decided silently by position; p near 0 or 1 (W8, W9); the agent's `same_as` ignored (W5) | `same(a, b)`: p, whether it was possible at all, what it rests on, what would settle it; `same_as` takes effect, and an impossible one is flagged |
| How long was the car parked? When did it leave? | Not answerable | `trajectory`: still episodes; presence `left_between` |
| Is the bike still there? | "No later photo could tell" without depth (W10) | "gone since 10:06 at the latest (p_gone 0.96)" / "not looked at since 10:00:40", with where to look |
| What changed since I was last here? | Not answerable | `changes(near=…)`: gone, arrived, moved, changed, not checked |
| Was the door open when I passed? | Only raw `claims`, and the series collapses (W11) | `at(door, at=…)` → properties: value, `changed_between` |
| Was the car ever between the tree and the gate? | Current positions only | `between(tree, gate, at=…)` at chosen times; periods of it are deferred until agents need them (TIME-SPEC §14) |
| How many cars were parked at 10:00, and now? | Counts every car ever seen | `entities(at=…)` counts by state |
| What did I believe at 10:05 about where it was at 10:02? | Record time only | `at(car, at="2026-09-24T10:02:00Z", as_known_at="2026-09-24T10:05:00Z")`: both clocks |

---

## 9. Order of work

The build spec, with exact contracts, is [TIME-SPEC.md](TIME-SPEC.md). Each step ships with its tests and e2e
scenario, and runs the oracle first (TESTING.md). Each step is tested up TESTING.md's ladder: the floor (Claude alone with
one camera), the robot's own record, perception producers, and a known place. TIME-SPEC.md §9.0 says what each rung
unlocks for time questions, and which rungs gate each step.

| Step | Delivers | Size |
| --- | --- | --- |
| **T0 Make today's answers honest** | W1 refuse unknown arguments and unknown attributes. W3 kind from the label's noun (and `robots.md`: labels are kind nouns; colours and states are attributes). W5 claims on handles expanded at resolve time (`same_as`, `label`, `note`). W6/W7 speed and displacement fixes. W12 summary-first, capped answers. W13 `velocity` says when `at` is outside. Every placed answer states `seen_at`/`age_s`; `measure` states `time_gap_s` (W2's report half). `first_seen`; `trajectory` in `at_m` | about a day |
| **L The ladder in layer A** | The e2e feed writes each rung, and a scripted agent writes the floor (sightings, range guesses, moves, searched and `same_as` claims, each with a set error). `fast_car` and an unwatched `lookalike` are measured against today's code before T4 changes the tracker (TESTING.md plan 0) | small to medium |
| **T1 The timeline** | `timeline.py`: episodes, `state(subject, t)` with four states, latest-known state by default, `robot`, photos as times, sightings without a place kept as times. Timed `loci.position` claims as instants, together with the W11 trust key. `at=` on `at`, `measure`, `between`, `entities`, `find`; `trajectory` episodes; `camera_path` stays; `near` visits; `claims(at/since/until)`. The cache of the latest resolve (STORE §5's promise). Today every query re-resolves everything: 0.23 s at 150 photos, 2.0 s at 600 (**run**) | medium |
| **T2 A distance over a window** | `measure(since, until, within_m=)`: the distance at the subjects' own times and the closest points between them; periods within a distance, `ever` | small to medium |
| **T3 Absence and presence** | `loci.searched` (written by loci's e2e feed, the agent at the floor, and botyard's feed for integration); looks with three outcomes; vacated places, with misses a minute apart; presence bounds and `p_gone`; tombstones in `state`; `changes` with bounds, `near=` (by watches) and `not_checked` | medium |
| **T4 Identity across gaps** | `same`; the prism in closed form, also on `same_as`; place-blind pairs after vacated places; across a gap, place never below neutral, and capped at 0.75 alone; one label factor; long-gap questions; `loci.kind`. Top-down densities only if L's `fast_car` run fragments | medium; ships when the planted identity checks pass |
| **T5 Properties** | timed properties on sightings, read latest-at with the next different value and `changed_between`; the robot's narrative (`<software>.task`) | small |
| **Docs** | Correct the docs listed in §2. Exports over time (loci's JSON per sighting, MF-JSON) wait for a consumer | small |

**Tests to add** (from [khronos.md](prior-art/khronos.md) §4 R5 and [mobilitydb.md](prior-art/mobilitydb.md) R7):
- **Scenarios** in loci's own e2e scenes (MuJoCo truth, no botyard needed), at the rungs TIME-SPEC.md §9.0 names.
  botyard runs the same missions as integration evidence: first with its simulated detector (`object_model`), then with
  `stereo_objects` or real YOLO before any claim. The scenarios:
  - *pass and park*: a car passes the robot at a known closest approach, parks for N minutes and leaves; the robot stops
    twice;
  - *lookalike*: a car leaves while the drone patrols, and a same-model car parks in its spot; watched (the patrol sees
    the empty bay) and unwatched;
  - *return*: the true car comes back 30 m away after ten minutes;
  - *state*: a door changes state;
  - *fast car at 2 s frames*: the split risk in §2.
- **Gates** are pass-or-fail honesty checks. The six:
  - a lookalike is never "same" at p ≥ 0.8;
  - an impossible `same_as` is flagged and not forced;
  - misses in a row do not make a present car gone;
  - the true return (one car) is never p ≤ 0.2;
  - a timed series is never averaged;
  - no answer is placed inside an unseen gap.

  Plus one-sided interval coverage (at least 90%, never overconfident) at rungs 1–3.
- **Tracked metrics**, not gates:
  - interval coverage against the 93–97% band, and interval width;
  - presence accuracy over the (belief time, world time) triangle, which `as_known_at` makes cheap;
  - change precision and recall per class;
  - coverage and width of the between bounds;
  - identity Brier score and the **confidently wrong rate** (p ≥ 0.8 or ≤ 0.2 and wrong). Today it would be about 100%
    on both identity scenarios: a same-spot lookalike is joined at p 0.99999 (W8), and the true car back 30 m away is
    split at p ~10⁻⁶ (W9). It is tracked rather than gated because a constant p = 0.5 would score 0% on it;
  - whether agents use the finished numbers (calls, tokens).

---

## 10. Decisions

| Question | Decision | Rule that decided it |
| --- | --- | --- |
| Use any of these systems as a dependency? | No. MEOS has no Windows wheels and GPL dependencies. SECONDO is GPL. KnowRob needs Prolog and MongoDB. Khronos needs ROS 2. Rerun is heavy and unstable. `usd-core` has no Linux aarch64 wheel. None carries per-value covariances (SECONDO has a fixed-radius uncertain point; KnowRob and Khronos a confidence). The maths loci needs is small NumPy | Future-proof, simple |
| Where does time live? | One resolver function, `state(subject, t)`, that every placing query calls. Episodes, fills and presence are recomputed, never stored | Elegant: one mechanism; nothing derived written |
| How precise should time answers be? | Best effort: four states (`placed`, `last seen`, `gone`, `unknown`), windows evaluated at the subjects' own times, looks with three outcomes. Anything more precise waits for a measured failure at some rung (TIME-SPEC §14) | Simple: precision beyond what fuzzy inputs support is a cost, not a feature |
| How to fill between sightings? | Still: held within an episode; a pause longer than a few frame periods is unknown. Moving: a straight line, doubt growing mid-gap. After the last sighting: "last seen" with place and age (still); unknown with its last place, speed and heading (moving). Otherwise unknown with the sightings either side | Future-proof and honest: denser evidence only tightens it |
| The gap limit? | For moving things, a bound on the 95% radius, not a fixed time; the same bound ends the tracker's continuous regime. For still things, a few frame periods | Simple: one number, checked on truth |
| No `at=`? | Each subject's latest known state, with its time and age (latest-at with age); gone things say so | Simple: today's calls keep working, now labelled |
| Declare interpolation per attribute (USD, OGC)? | No. Position fill comes from the motion class; properties are step values with last seen / next seen | Simple |
| New query names? | One: `same`. Everything else gets `at=`, `since=`, `until=`, `within_m=` on existing queries | Simple; the interface mirrors the model |
| Distances over a window versus periods? | `measure` owns both: the distance over a window (closest, first, last, series) and, with `within_m`, the periods within it (true, false, unsure, unknown; `ever`). Other relations over time wait for a need | One owner per concept: a distance, over time or not |
| The robot as a subject? | `robot`, its body, located along `camera_path` | Simple for agents; positions are already the body's |
| Time formats? | ISO time with a zone, or a photo (its capture time) | Elegant: a photo is already the frame index |
| Absence without depth? | `loci.searched` (coverage), written by the robot's software; loci decides what should have been seen. Not a direct `loci.absent` | Future-proof (any detector); one mechanism with depth looks |
| A persistence probability now? | No. Evidence-bounded windows first | Honest; simple |
| How sure is "gone"? | `p_gone = 1/(1 + ∏ p_miss)` over absences at least 60 s apart; vacated at ∏ ≤ 0.05 | Honest: misses close together share a cause and count once |
| Identity after a vacated place? | Place is not evidence; appearance or `same_as` decides; otherwise kept apart at p 0.5 as an open question. Done in the tracker's second pass, not with looks inside its loop | Honest: never confidently wrong; simple |
| Motion gate for identity? | A space-time prism with maximum speeds, in closed form: "impossible" is safe, "possible" is not "same". It also checks every `same_as` | Future-proof: physics plus stored positions |
| Reach after a gap? | Across a gap, place can raise p but never lower it below neutral; candidates free in the same photo share p; place alone is capped at 0.75. An area-scored density with a lookalike count was dropped: its areas cancel, and it made true returns confidently wrong | Best effort: hard cases go to appearance or the agent |
| Claims on entity handles? | Kept as written; expanded to sightings at resolve time | Future-proof: the record keeps what was said; nothing derived written |
| Labels and identity? | The kind noun gates softly (one factor, 0.1); colours and states are attributes | Future-proof: detector vocabularies drift; simple |
| Hypotheticals? | `assume=` is deferred until agents are seen needing it | Simple: no mechanism without a measured need |
| Gates for time and identity? | Pass-or-fail honesty checks, and one-sided interval coverage (at least 90%). Brier, calibration, coverage bands and presence accuracy are tracked | Honest: a constant p = 0.5 passes any calibration gate, so hedging must not be what wins |
| Areas (`loci.member_of`)? | Deferred. "Entered the car park" is `within_m` of a named point. Remove `member_of` from STORE §3 until a mission needs a real area | Simple |
| Exports? | Deferred until a consumer exists: loci's JSON over time, MF-JSON, USD and Rerun, each written with the standard library | Simple; no runtime dependency |
| A query language (SQL, Prolog, patterns)? | No. Parameterised operations from fixed lists | STORE §10: writes and queries are data, never code |
| Performance? | Cache the latest resolve, in T1 | Future-proof; simple |

Once built, these rows move to STORE.md §12.

---

## 11. What not to adopt

- **Any of the systems as the record or a dependency** (§10).
- **Storing derived time structures**: sequences, units, episodes, presence intervals, event logs, materialised
  inferences. They are recomputed, so better resolvers upgrade past answers.
- **Linear fill across long gaps** (MobilityDB), **holding the last value for ever** (Rerun, USD), and **"present
  unless contradicted"** (Khronos, KnowRob's "valid until now + 1 s"). Each turns "not seen since" into a confident
  answer.
- **Splines, quadratic and regression interpolation** (OGC, USD). Sightings seconds apart with metres of noise cannot
  support them.
- **Moving regions and region interpolation** (SECONDO), **Prism/MovingPolygon** and orientations of things (OGC).
  No producer supplies them and no question needs them. Per-visit size (`size(thing, since, until)`) answers "how did
  it change shape" if that becomes a question.
- **Trajectory similarity** (Fréchet, DTW, LCSS) for identity: meaningless on sparse sightings.
- **Network-constrained positions** (SECONDO, MobilityDB `tnpoint`): no road data. The straight-line prism is a safe
  bound.
- **Entity paths as identity** (Rerun) and **identity asserted by the writer** (OGC). In loci identity is a revisable
  belief.
- **Several unrelated timelines** (Rerun). loci puts device clocks on one world time (clocks as frames), and record time
  is the second axis.
- **USD strength order as trust** and **variant sets for hypotheses**. loci fuses observations, and hypotheses are
  pairwise with p.
- **The STORE §9/§12 USD mapping as written** ("one layer per producer plus a layer of beliefs"). USD never merges time
  samples across layers; the strongest layer's whole series wins. A composed stage would show one producer's track, not
  the belief. If an export is ever built, the mapping in [openusd.md](prior-art/openusd.md) R7 is the correct one.
- **Epistemic and modal syntax** (KnowRob `K`, `B`, `P`, `H`), **Allen operator languages** and **fixed-threshold
  spatial relations**. loci keeps their semantics as parameters and measured relations.
- **Survival priors and emergence filters** (persistence filter, Perpetua) now, and **an LLM judge inside the core**
  (LT-Mem). The agent is already the judge, through `same_as` with trust.

---

## 12. Open questions, to settle by measurement

1. The 95% radius bound that ends a fill, and whether the bridge doubt (`MANOEUVRE_MPS`) holds for cars that turn
   mid-gap or needs truncating to the prism. Calibrate on the pass-and-park scenario.
2. Maximum speeds per kind, and how to treat label confusion (car, van, truck) in the prism: the maximum over plausible
   kinds is safe but looser.
3. `p_miss` per detector, and whether misses 60 s apart are independent enough to call a place vacated when an
   unlabelled occluder (a truck) may stand in the way. Looks from two viewpoints would be stronger.
4. Whether open questions at p 0.5 swamp agents where no appearance producer is available. If they do, a lookalike
   model comes back (TIME-SPEC §14), tested with same-model cars in loci's e2e scenes, then in botyard.
5. Whether agents use `unsure` periods and a p, or possibly/definitely, better. Add wording only where it measurably
   helps (STORE §4).
6. Relative times ("10 minutes ago") for `at=`. `last_s` exists for windows; is `at="-600s"` worth a form?
7. The cost of windows and looks on hour-long missions, and the cache's hit rate under a live feed.
8. Whether agents need `assume=` (deferred) to settle "same car?" in fewer calls. Measure the calls first.

---

## Sources

The eight reports hold every citation: primary docs, specs, papers and source files. Each also has a gap table against
loci's code and its own "what not to adopt".

| Report | Covers |
| --- | --- |
| [prior-art/loci-audit.md](prior-art/loci-audit.md) | 40 agent questions, the capability matrix, representation limits, quick wins, the runs behind W1, W3, W5–W7, W9, W10, W12 (the other W rows name their report in §2) |
| [prior-art/mobilitydb.md](prior-art/mobilitydb.md) | Temporal types, lifting and synchronisation, nearest approach, `tDwithin`, stops, simplification, uncertainty literature |
| [prior-art/secondo.md](prior-art/secondo.md) | Abstract and discrete models, sliced units, developments, symbolic trajectories, uncertain trajectories, space-time prisms |
| [prior-art/ogc-moving-features.md](prior-art/ogc-moving-features.md) | ISO 19141, MF-JSON temporal properties and interpolation, MF Access operations, OGC API - MF, export mapping |
| [prior-art/rerun.md](prior-art/rerun.md) | Latest-at, range and bootstrap, Clear, timelines, the dataframe query, transforms, agent tooling |
| [prior-art/khronos.md](prior-art/khronos.md) | Fragments, presence intervals, ray-based absence, identity limits, change metrics, the persistence filter, DAAAM, LT-Mem |
| [prior-art/openusd.md](prior-art/openusd.md) | Value resolution through time, composition, the session layer, value clips, schemas, UsdSemantics, a correct USD export |
| [prior-art/knowrob.md](prior-art/knowrob.md) | Scoped statements and queries, modal operators, computables, fluents and the pose log, NEEMs, belief state |

The probe scripts behind the **run** marks were throwaway files outside the repository. Each report states its
scenario, so the probes can be rebuilt as tests.
