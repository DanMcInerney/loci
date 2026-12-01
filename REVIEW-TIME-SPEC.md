# Review of TIME-SPEC.md

An independent review of the time spec (T0–T5), 24 September 2026. The yardstick is the owner's: loci is a
**best-effort** spatial-temporal store. At rung 0 the inputs are fuzzy and the writer (an LLM) is nondeterministic. Answers
should carry a confidence, and they should get better as data is added, not by trying to be perfect.

How this review was done:
- Read in order: AGENTS.md, README.md, STORE.md, FINDINGS.md, TESTING.md, PRIOR-ART.md, TIME-SPEC.md.
- Checked the spec's claims against `src/loci/` at HEAD `2816fa7`: `things.py`, `trust.py`, `entities.py`, `measure.py`,
  `queries.py` and `vocabulary.py`.
- Recomputed §7.4's worked checks by hand from the spec's own formulas.
- Nothing was built, run or edited. Numbers marked *estimate* are my arithmetic from the spec's formulas, not runs.

---

## 1. Verdict

1. **No.** The spine is right: one `state(subject, t)` over kept sightings, "last seen" instead of "present",
   `loci.searched` for absence, claims on handles that take effect, and nothing derived written. T0 should be built as
   written.
2. On that spine the spec builds a second system that chases precision:
   - per-sample series maths, and a relation language (`when`);
   - nine states and nine look verdicts;
   - a two-pass confirm coupling between looks and episodes;
   - a lookalike-density identity model with six tuned constants;
   - `assume=` and an MF-JSON export;
   - about 37 tunable scalars in §11, plus about a dozen more in the text.
3. **Its identity gate cannot tell the model from a constant.**
   - A constant p = 0.5 for every long-gap pair passes every identity gate in the spec (details in §4).
   - By the spec's own worked numbers, the model puts true returns in 5- and 12-car lots at p 0.04–0.09, which should
     fail the ≤ 2% confidently-wrong gate.
4. **The simplest design that works at the floor and improves with data:**
   - T0 as written;
   - four states, each with a `how`;
   - windows evaluated at the subjects' own sighting times;
   - looks with three outcomes;
   - identity where the store settles only the easy cases and hands the rest to the agent at a neutral p, with a fix.
5. **It misses a gap at the floor.** Claude's sightings at rung 0 have times but no places. The timeline drops them, and
   the tracker never joins them. So at rung 0 each sighting is its own thing unless Claude places it or joins it.

---

## 2. Concepts and constants: what the spec adds, against what best effort needs

| Concept | TIME-SPEC adds | A best-effort design needs |
| --- | --- | --- |
| States (§4.3) | 9: `seen`, `held`, `between sightings`, `predicted`, `last seen`, `unknown`, `not yet`, `gone`, `timeless` | 4: `placed` (its `how` says seen, held, between sightings or untimed), `last seen`, `gone`, `unknown` (its `why` says not yet, a gap, or too doubtful) |
| Look verdicts (§6.2) | 9: `seen`, `surface`, `saw past`, `searched, not found`, `hidden`, `not searched`, `out of range`, `not in view`, `cannot tell`. Also depth sub-verdicts (match, saw past, hidden, mixed) | 3: present; absent with its `p_miss`; no evidence, with why |
| Other lists of words | episode kinds 3; `when` states 4, with 3-valued `ever` and `always`; change classes 7 plus `maybe`; 4 wordings for presence `now`; Reach's 3-valued `possible` | episode kinds 3; change classes 5 (gone, arrived, moved, unchanged as a count, not checked) |
| New query names | 2: `when`, `same` | 1: `same` (`within_m=` on `measure` covers `when`'s one core relation) |
| New arguments | about 23 on existing queries, plus `assume` on every query and on `view`, plus the two new queries' own | about 15: `at=` on five placing queries; `since`/`until` on `measure`, `trajectory` and `claims`; `within_m`; `near`/`radius_m` on `changes`; `detail` |
| Record vocabulary | `loci.searched` (4 fields), `loci.kind`, the `robot` subject, a reserved family `assumed`, conventions for `<software>.task` and colour and state extensions | `loci.searched` (`labels`, `range_m`, `p_miss`), `loci.kind` (rung 3's data path), `robot` |
| New modules | 8: `answers`, `kinds`, `upkeep`, `identity`, `timeline`, `properties`, `series`, `looks` | 7: drop `properties` (a claim's world time belongs beside `Known.in_force`). The saving is in lines and concepts, not files |
| Tunable scalars | about 37 in §11, plus about 12 in the text (7.81, `max(2 s, σ)`, the 3 px clamp, the 0.5 m nearer margin, the 2 s thinning window, LRU 4, the 0.2–0.8 `maybe` band, …) | about 10: `R95_MAX`, `STILL_GAP_S`, `P_MISS_DEFAULT`, `P_MISS_DEPTH`, `VACATED_P`, `NEW_THING_DENSITY` (exists today), `P_PLACE_ONLY`, `COS_OTHER`, `LABEL_FACTOR`, and the list caps |
| Kind tables | 6 tables and sets (`TYPICAL_SPEED_MPS`, `MAX_SPEED_MPS`, `STAYS_PUT`, `MOVABLE`, `FLYERS`, `CONFUSABLE`), about 80 entries | 1 table: kind → (moves, typical speed, max speed), with `loci.kind` overriding it |

The author's count holds: nine states, and about 40 constants. Two of them, `R95_MAX` (50 m, which ends a fill) and
`R_TRACK` (25 m σ, which ends the tracker's continuous regime, about 61 m at 95% top-down), express one idea: "beyond
this doubt, place is no longer evidence". `MOVING_WINDOW_S` is a third form of it, and it is the cause of W9's flip at
600 s. One constant should do all three jobs.

---

## 3. Part by part

| Part | Verdict | Reason (best effort) |
| --- | --- | --- |
| **§0 ground rules** | Keep, and add one step | Nothing derived written; one owner per concept; loci stands alone. Add step **L** before T1: layer A's ladder feeds and the scripted agent (TESTING.md plan 0). Every gate from T1 on needs it, and the spec does not size it |
| **§2 conventions** | Keep | Photos as times (§2.1), the placement block (§2.2), unknown shapes with a fix (§2.3), summary first and caps (§2.4, W12), `SIGNATURES` (§2.5, W1) and identity conditions (§2.6) are what make any answer honest and cheap. Only change: §2.2's `state` takes the four values of §2 above |
| **T0 (§3)** | Keep as written | Every item fixes a wrong answer. §3.3 (claims on handles) matters most: at rung 0 the agent's `same_as` is the *only* way identity gets settled (§5.3). Its write-time check resolves beliefs on every handle claim. That is fine once the cache lands; until then, listing orphans in the agenda is enough |
| **T1 §4.1 instants** | Simplify | Add timed **unplaced** sightings as instants that are "seen at t, place unknown". Today the spec keeps only placed ones: "entity with no timed, placed sighting → **timeless**". At rung 0 that turns "I saw it at 10:05" into no answer |
| **T1 §4.2 episodes** | Simplify | Keep the move-or-stay step test, which exists today. One gap rule: a fill ends where its 95% radius passes `R95_MAX`. Treat the robot like any mover, so `ROBOT_GAP_S` goes. Still things get `STILL_GAP_S` without `confirm`. **Defer** step 5 (the change-point split for slow drift) and the `confirm` argument |
| **T1 §4.3 states** | Simplify, 9 → 4 | `predicted` lasts "about 6 s after a moving thing's last sighting" (§4.3's own "Horizons"). Fold it into `last seen` with the speed and heading when last seen. `not yet` and `timeless` become a `why` and a `how` |
| **T1 §4.4 queries** | Keep, one deferral | Keep `at=` on the placing queries, episodes in `trajectory`, visits in `near`, `claims(at/since/until)`, and counts by state in `entities(at=)`. **Defer** time-synchronised Douglas-Peucker and tolerance doubling in `camera_path`. T0's evenly spaced photos, plus stays, are enough |
| **T1 §4.5 robot, W11** | Keep | The `robot` subject is one line for agents. The trust key with `valid_from`, and step series in place of averages, fix a place where the thing never was (W11) |
| **Cache (§4.6)** | Simplify | Cache one resolve, for the latest record time. Live questions are "now"; `as_known_at` can recompute. **Defer** the 4-entry LRU and the depth LRU until memory is measured |
| **T2 §5.1 `measure` over a window** | Simplify | Evaluate `state` at the union of both subjects' instants, plus each straight segment's closest point on the **mean** path (one line, so a pass between frames is not missed). Give each time its own 95% interval. `closest.at` is bracketed by the neighbouring times. **Cut** per-sample minima, percentile `at_interval`, `farthest`, the `minima` list, the Douglas-Peucker series and the "within 2 s of another participant" thinning. At 10 s frames (the ladder's replay) a car moves 100 m between sightings, and a closest time per sample is precision the fill cannot support |
| **T2 §5.2 `when`** | Cut | `within` becomes `measure(a, b, since, until, within_m=d)`, which returns periods (true, false or unsure) with bracketing times. `moving` is already `trajectory`'s episodes, and `present` is T3's presence. `between` and `in_view` over time were rated low priority by the audit (H1, E4). This also removes `P_SURE`, per-sample crossing roots, `p_range`, `true_for_interval_s`, the varargs signature and a relation list |
| **T3 §6.1 `loci.searched`** | Keep, drop `min_box_px` | It is the one new idea that makes absence possible without depth, at every rung. `min_box_px` needs a projected box size (§6.2 step 5) just for itself. A producer can state a conservative `range_m` instead |
| **T3 §6.2 looks** | Simplify to 3 outcomes | Present, absent with `p_miss`, or no evidence with why. Take depth as the median over a small fixed patch, not "60% of at least 3 of 9 pixels" over a projected box. **Keep** the two rules that stop a false confirmation: a surface inside **another** thing's box is not the first thing, and a nearer box hides it |
| **T3 §6.3 vacated** | Simplify | Keep the product rule (∏ p_miss ≤ `VACATED_P`). Replace "at least `LOOK_SPACING_S` after the last counted look from the same device" with **at most one absence look per robot visit** (the visit of §4.4.3); a depth see-through alone is enough. The 5 s spacing was set for 2 s frames. At the ladder's 10 s replay, "the detector misses a car that is still there, three frames in a row" gives 0.3³ = 0.027, and the present car is called `gone` (*estimate*). §9.0 relies on the spacing for exactly this planted error. A false `gone` then cascades: the vacated override makes the car's next sighting a new thing at p 0.5 |
| **T3 §6.4 presence** | Simplify | Per thing: `last_seen`, `confirmed_until`, `left_between` or `gone_since`, and `p_gone = 1 − ∏ p_miss`. **Defer** per-visit lists and the backward product walk for `arrived_between`. An arrival is `first_seen`, plus the latest earlier look at that place and what it showed |
| **T3 §6.5 confirmed pauses** | Defer | This only matters at rung 2 with depth and missed detections. Without it a still thing's long unwatched pause is `unknown` with "same place both sides": less precise, still honest. It is also the source of the looks → episodes coupling and the double episode build |
| **T3 §6.6 `present`, `in_view`** | Cut | These go with `when` |
| **T3 §6.7 `changes`** | Simplify | Use **one** visit concept. The spec has two: §4.4.3's "photos … whose cameras are within `radius_m`" and §6.7's "photos in which the area's centre is `in view` … merged under `VISIT_GAP_S`". Keep the first. Classes: gone, arrived, moved, unchanged (a count), not checked (with the turn and distance to look). **Defer** `returned` and `maybe` |
| **T3 §6.8 feeds** | Keep | loci's own e2e feed gates; botyard changes are botyard's pull requests |
| **T4 §7.1–7.2 kinds, labels** | Simplify | One kind table, with `loci.kind {label, moves, max_speed_mps?, typical_speed_mps?}` over it; that is rung 3's data path, so keep it. Replace the three-level label factor and the four `CONFUSABLE` groups with **one** factor for a different kind (W4 needs "soft", not a taxonomy) |
| **T4 §7.3 prism** | Simplify | Keep the analytic form (`d − 1.96σ_d ≤ limit·(|dt| + 1.96σ_t)`) for both the tracker and `same_as`. **Cut** the Monte Carlo `reach` and its 11-field `Reach`: "impossible" only needs to be safe, not precise |
| **T4 §7.4 gap model** | Cut; replace with the rule in §5.1 | See §4. The areas cancel; what is left is a count of lookalikes that the spec's own gate would call confidently wrong; and it needs the tracker to call `looks.look` "for each photo … at each still track's last place". Replace it with: across a gap, place can only say "same spot" (and only if the spot was not vacated), never "different". Do the vacated override as cannot-links in T0 §3.3's second tracking pass, not inside the tracker loop. **Defer** 2D per-m² densities until `fast_car` is run and fails |
| **T4 §7.5 `same_as` check** | Keep | It is a planted error in TESTING.md, and it is STORE §3's promised plausibility check |
| **T4 §7.6 long-gap questions** | Keep | This is the honesty rule that matters most in T4: a join made on place alone is surfaced, whatever its p |
| **T4 §7.7 `same`** | Keep, lean | Answer with `p`, `decided`, `possible`, `gap_s`, `distance_m`, `rests_on` in words, and `fix`. `same(a)` lists candidates of the same kind by p, marking the impossible ones. **Cut** `needs_interval_mps`, `interval_m` and `limit_from` |
| **T4 §7.8 `assume=`** | Defer | §13.7 says its value is unmeasured. It costs a reserved family, `Known.assuming`, a cache bypass, and schema changes in the CLI, MCP and `view` |
| **T5 (§8)** | Simplify | **Keep** a claim's world time and `claims(at/since/until)` (in T1: W11, and "what was I doing at T"). A thing's properties become latest-at: each extension attribute's value at or before t, with `seen_at`, and the next *different* value (so `changed_between` comes free). **Defer** `disputed`, numeric `readings` and property runs in `trajectory`. The robot's narrative is a docs convention on top of `claims(at=)` |
| **§9 tests and calibration** | Simplify | See §8 below. Keep the ladder, the planted errors and the oracle-first rule. Make coverage one-sided as a gate, and turn calibration, presence over the triangle and speed into tracked metrics. **Cut** §9.3's 200-pair synthetic calibration as a gate. §7.10's regression gate should read the oracle, not `e2e/RESULTS.md`'s Claude scores, which are paid and nondeterministic |
| **§10 docs, exports** | Keep docs; defer exports | MF-JSON and the JSON export over time have no consumer. The world view's time slider is worth keeping as a debugging aid |
| **§11 constants** | Simplify, about 37 → about 10 | See §2. Most of the removed constants belong to cut or deferred mechanisms; the others fold into `R95_MAX` |
| **§12 migration, §13 open items** | Keep | §13.2's fallback ("keep today's likelihoods, add only the prism, the vacated override and the long-gap questions") is close to the recommendation here. It should be the plan, not the fallback |

What the spec gets right, briefly: time as a function defined only where evidence supports it; latest-at with an age;
"last seen" rather than "present"; an open end means "not known to have ended"; absence only from a look that could
have seen the spot; claims on handles expanded at resolve time, never rewritten; photos as times; no dependency on any
of the seven systems; summary-first answers.

---

## 4. The author's suspicions, checked

1. **"T4's gap model and its calibration gate chase perfect identity." Confirmed, and it is worse than suspected.**
   - **The areas cancel.** In the gap regime `A_reach = min(π(max_speed·dt)², A_obs)`. For a car the gap regime starts
     2–8 s into a gap, when the reach is already π·(140–560 m)². So in any scene the robot covers that is under a few
     hundred metres across, `A_reach = A_obs`. The far term is then `P_went/A_obs`, against `E_new/A_obs`, and p
     reduces to **`P_went / (P_went + E_new)` = 0.5 / (0.5 + n)**. `A_obs`, `OBS_PAD_M`, `A_MIN` and `R_TRACK` do not
     change the answer. The spec's own table shows this: "30 m away after 10 min, the only car ≈ 0.5"; "12 other cars
     … ≈ 0.04".
   - **The count makes true returns confidently wrong.** `E_new` counts lookalikes nearby "excluding the one track with
     the highest `L_same`", *even when they are accounted for by their own sightings*. So the true car back 30 m away
     in a lot of 5 gets p ≈ 0.09, and in a lot of 12 p ≈ 0.04. With a good embedding (cos 0.9 gives R ≈ 5.1) the
     12-car case is still ≈ 0.19. §9.3's data is "half … true returns … displaced 0–60 m", in "car parks [holding] 1, 5
     or 12 cars", half without embeddings. That makes roughly 30 of 200 pairs true returns at p ≤ 0.2: about 15%
     confidently wrong against a 2% gate (*estimate*). The same number breaks §9.2's `return` criterion ("never
     p ≤ 0.2") in any lot with more than one car.
   - **The gate cannot tell a model from a constant.** "Confidently wrong ≤ 2%, and a Brier score better than today's at
     every density". Today's Brier is about 1 on these scenarios (PRIOR-ART §9: "about 100%" confidently wrong).
     p = 0.5 for every long-gap pair scores 0% confidently wrong and Brier 0.25. It also passes `lookalike` (p ≤ 0.6)
     and `return` (0.2–0.8). Tuning `R_BASE` towards 0 is the only way the model passes, and that turns it into the
     reduced rule.
   - **The appearance tuning is circular.** "synthetic embeddings drawn so that … lookalike cosines [centre] near
     `COS_OTHER`", then "`COS_OTHER` [is] tuned". The gate would measure the generator, not loci.
   - **Unwatched swaps.** PRIOR-ART §6 says "position alone rarely reaches p > 0.9 across ten unwatched minutes", yet
     §7.4's first row is "same spot, 10 min unwatched ≈ 0.9999". The spec relies on §7.6 to surface it. A cap on p from
     place alone is simpler, and it makes the number itself honest (§5.1, item 5).
2. **"T3's depth-pixel votes, per-camera spacing and backward arrival bounds are more than best effort needs."**
   Confirmed for all three, with a correction on spacing: it is not only extra, it is wrong at the ladder's frame rate
   (the §6.3 row above). Keep the "occupied by another thing" rule, since it is W8's depth half.
3. **"T2's per-sample closest points and crossing roots could be plain evaluation at sighting times."** Confirmed, with
   one exception. Also add each segment's closest point on the mean path, otherwise §5.3's own case ("frames at :12 and
   :14 both over 5 m", closest 3 m at :13) is missed. That is one clamp formula, not per-sample machinery.
4. **"Nine states and about 40 constants are too many."** Confirmed: four states and about ten constants (§2).
5. **"`assume=` and the MF-JSON export can wait."** Confirmed: neither has a measured need or a consumer.

**Found here, not suspected by the author:**
- **The floor gap** (§1, item 5; §5.3).
- **Two visit concepts** (§4.4.3 and §6.7).
- **Three constants for one bound** (`R95_MAX`, `R_TRACK`, `MOVING_WINDOW_S`).
- **The two-sided coverage gate penalises honest caution.** §4.7 asks that "`within_m` holds the truth in 93–97%" on a
  scripted car. If the script drives straight at a steady speed, the 3 m/s manoeuvre allowance gives about 100% and
  fails. The spec could then pass only by tuning `MANOEUVRE_MPS` to the script. TESTING.md's goal 2 itself says an
  over-cautious memory "only slows it down".
- **T4 needs looks inside the tracker loop.** §7.4 ("for each photo it processes … one look at each still track's last
  place") couples T3 into the tracker's inner loop. The second pass that T0 §3.3 already needs does the same job with
  cannot-links.

---

## 5. A minimal alternative

### 5.1 Seven mechanisms

1. **Honest answers (T0 as written).**
   - Refuse unknown arguments and attributes.
   - Take the kind from the label's head noun.
   - Expand claims on handles at resolve time.
   - Use best-estimate speeds and displacements.
   - Put the summary first.
   - Give every placed answer `seen_at`, `age_s` and `time_gap_s`.
2. **One timeline per subject.**
   - Its instants are its timed sightings (placed or not), its timed `loci.position` claims (as a step series) and, for
     `robot`, its poses.
   - Episodes are still, moving or unseen, using today's move test.
   - A moving fill ends where its 95% radius passes `R95_MAX`. A still thing's pause longer than `STILL_GAP_S` with no
     sighting is unseen.
   - `state(s, t)` is `placed` (with `how`), `last seen` (place, age, and the speed when last seen), `gone` (since, with
     p), or `unknown` (with `why`, the last and next sightings, and a `fix`).
3. **Windows by evaluation.**
   - A windowed answer evaluates `state` at the participants' own instants, plus each segment's closest point on the
     mean path, with a 95% interval at each time.
   - `measure(a, b, since, until, within_m=)` returns `closest` (with the times either side), `first`, `last`, the
     periods within the threshold, and the unknown spans.
4. **One look rule.**
   - A photo's look at a place is present, absent with `p_miss` (a depth see-through: `P_MISS_DEPTH`; a `loci.searched`
     claim: its own `p_miss`), or no evidence with why.
   - A place is vacated when ∏ p_miss ≤ `VACATED_P`, counting at most one absence per robot visit.
   - Presence is `last_seen`, `confirmed_until`, `left_between` and `p_gone`.
5. **Identity where the store settles only the easy cases.**
   - **Continuous tracking as today**, but its regime ends at the same `R95_MAX` bound, not at `MOVING_WINDOW_S`.
   - **The prism**, in its analytic form, vetoes impossible joins and impossible `same_as` claims.
   - **Across a gap**, "it went somewhere" is scored as `max(its velocity's prediction, the new-thing density)`. So place
     can raise p (the same spot) but never push it below neutral.
   - **Place alone across a gap** gives at most `P_PLACE_ONLY` (for example 0.75) for kinds that move by themselves, and
     every such join is an open question.
   - **A place vacated in between** gives a cannot-link in the second pass, unless appearance or a `same_as` supports
     the join.
   - **Appearance** (rung 2) moves p by a likelihood ratio `(cos/COS_OTHER)⁴`.
   - **The agent's `same_as`** settles the question, checked by the prism.
   - **`same(a, b)`** reports all of this in one call.

   This is §13.2's fallback, made coherent. It fixes W8 and W9 without the area model: the neutral p keeps a far
   re-sighting as an open question, not p 10⁻⁶, and the joint assignment already shares p among visible lookalikes
   (`things.py:277-293`).
6. **Time on claims.** A claim's world time, `claims(at/since/until)`, the W11 trust key, and latest-at properties with
   the next different value.
7. **A cache** of the latest resolve.

### 5.2 The five questions

| Question | Call | Answer, with its confidence | What would help (`fix`) |
| --- | --- | --- | --- |
| Where was X at T? | `at(X, at=T)` | `placed`: `at_m` ± `within_m`, `seen_at`, `how`. Or `last seen`: place, `age_s` and a `condition`. Or `unknown`: last and next seen | a photo of X near T; a range on its sighting |
| How close did X come, and when? | `measure("robot", X, since=, until=)` | `closest {distance_m, interval_m, at, between: [t1, t2]}`, plus the unknown spans; `within_m=d` adds periods | more frequent frames; depth or ranged detections |
| Is X still there? When was it last seen? | `at(X)`, or `entities()` | "last seen 10:12 (577 s ago), confirmed until 10:14", or "gone since 10:15 at the latest (p 0.97)", or "not looked at since 10:14" | look at its place (turn and distance given) |
| Is this the same X as before? | `same(a, b)` | `p`, `possible`, `gap_s`, what it rests on; an open question when the place cannot tell | compare the crops, then claim `same_as`; the appearance add-on |
| What changed since I was last here? | `changes(near=Z)` | `since` = the end of the last visit; gone, arrived, moved, unchanged, not checked, each with times | look at the not-checked things |

### 5.3 What each rung adds, as data (the same code at every rung)

| Rung | Data added | What the same code then answers |
| --- | --- | --- |
| 0. Agent alone | Capture times (evidence). Claude's `loci.sighting`s (label = a kind noun). **A rough range as `loci.position` in the photo's camera axes with a wide sigma** (existing vocabulary: `measure.py:143-150`). `loci.motion` guesses. `loci.searched` with its own `p_miss` when it looked and did not find. `loci.same_as` on handles | When X was last seen, the order of events, "seen between T1 and T2", Claude's own identity judgements with p, "gone" from Claude's searched claims, and metres only as wide as its guesses. Without the range guesses, sightings stay unplaced: `seen at T, place unknown`, and identity comes only from `same_as` |
| 1. The robot knows itself | `loci.motion` from commands with stated error, `loci.up`, compass, `loci.clock`, `loci.camera`, `loci.mount` | Metric fills and closest approach; the prism starts to veto, because speeds are now checkable; stays and visits |
| 2. Perception producers | Boxes, scores and embeddings every frame; `loci.depth` or ranged positions; `loci.searched` every frame; vision moves and place links | Dense instants give episodes and stays; bounded departures; appearance decides identity across gaps |
| 3. Known place | Seeded landmarks (`loci.name`, `loci.position`, `loci.distance`, declared); `loci.kind` for the place's movers; a mission brief (prompt) | Answers tied to named places over time; drift pinned; prism limits right for the local movers |

**To add to TESTING.md's scripted agent:** a range guess with its own error, beside its move-estimate error. Otherwise
layer A at rung 0 tests only the unplaced path.

---

## 6. What must stay

Each W fix, and what in §5.1 keeps it:

| # | Wrong answer | Must stay |
| --- | --- | --- |
| W1 | `at=` silently ignored; mistyped attributes return `[]` | `SIGNATURES`; unknown attributes refused with what is present |
| W2 | distances between sightings 599 s apart, with no times | `seen_at`, `age_s`, `time_gap_s`, then `measure(at=)` through `state` |
| W3 | "red car" split into 10 things | kind from the head noun |
| W4 | one "truck" label splits a car | the label as a soft factor, not a veto |
| W5 | the agent's claims on handles ignored | expanding them at resolve time (the floor's identity path) |
| W6, W7 | a parked car at 1.14 m/s; a 50 m move reported as 92 m | best estimates; "before" = the last still place |
| W8 | a same-spot lookalike at p 0.99999 after the spot was seen empty | looks, vacated, and a cannot-link unless appearance or `same_as` supports the join; "occupied by another thing" |
| W9 | re-sightings decided confidently by place across long gaps; a flip at 600 s | the neutral far term; `P_PLACE_ONLY`; long-gap joins surfaced; one bound instead of `MOVING_WINDOW_S` |
| W10 | no absence without depth | `loci.searched` |
| W11 | timed series collapse or are averaged | the trust key with `valid_from`; step series |
| W12 | totals cut from long answers | summary first; capped lists with `_total` and `_cut` |
| W13 | `velocity` outside the sightings, silently | states: outside the sightings it is `last seen` or `unknown`, never a silent pair |

Also, rules whose removal would make answers **dishonest** rather than just less precise:
- `unknown` inside unseen gaps, never a straight line across them;
- `last seen` with its age, never "present";
- an open end means "not known to have ended";
- absence only from a look that could have seen the spot;
- the prism on `same_as`;
- a strict `JOIN_P` (p 0.5 must not join);
- every placed answer says when its data is from;
- identity conditions on answers that rest on a doubtful join;
- "unknown, and here is what would help" in place of a guess.

---

## 7. Optional later, each with the measured failure that would call for it

| Deferred | Build it when |
| --- | --- |
| `when` (`between`, `in_view`, `present` over time) | e2e transcripts show agents needing periods for something other than a distance threshold |
| Per-sample closest times and crossing roots | the one-sided coverage of closest-approach intervals falls below 90% at rungs 1–3 |
| `predicted` | the reacquire mission shows agents extrapolating badly from `last seen` and its velocity |
| The drift change-point split | a scenario shows a creeping thing reported wrongly, in a way that costs an answer |
| Confirmed pauses (§6.5) | at rung 2, still things break into unknown gaps that cost answers |
| `arrived_between` walk, `returned`, `maybe` | `changes` scores low on arrivals and returns |
| A lookalike or area model for identity | open questions at p 0.5 measurably swamp agents (calls per mission), with no appearance producer available |
| 2D per-m² densities | `fast_car` fragments at 2 s frames. PRIOR-ART §2 computes p 0.22 but it has not been run: run it first |
| Monte Carlo `reach` | the analytic prism is shown wrong near its boundary |
| `assume=` | agents are seen writing and retracting hypothetical claims, or taking many calls to settle "same car?" |
| Property disputes, numeric readings, property runs | a mission asks |
| Douglas-Peucker path simplification | evenly spaced photo lists lose corners or stays that agents need |
| A depth LRU; a multi-entry cache | memory, or the cache's hit rate under a live feed, is measured bad |
| Per-device look spacing | multi-camera robots produce false `gone` |
| MF-JSON; the JSON export over time | a consumer exists |

---

## 8. A test plan that fits

| Check | Gate or tracked | Rungs |
| --- | --- | --- |
| W-probes rebuilt as tests | **Gate** (unit) | – |
| Oracle green on every existing and new scenario | **Gate** (layer A). Replaces §7.10's "score no lower than `e2e/RESULTS.md`", which are paid Claude runs | all |
| **Planted honesty checks**, pass or fail: (1) a lookalike is never "same" at p ≥ 0.8, watched **or unwatched**; (2) an impossible `same_as` is flagged and not forced; (3) a detector missing a present car for several frames within one visit does not make it `gone`; (4) a true return is never p ≤ 0.2 without evidence against it; (5) a timed series is never averaged; (6) no placed answer inside an unseen gap | **Gate** | 0 (the scripted agent writes the errors), 2, 3 |
| Interval coverage (positions between sightings, closest approach, periods within a threshold) | **Gate, one-sided**: at least 90% (never overconfident). **Tracked**: the 93–97% band and the median width | 1–3. At rung 0, tracked only: the doubt there is Claude's own |
| Stays and still durations within `[seconds, at_most_s]` | Unit test (a bracket, deterministic) | – |
| Presence bounds hold the true departure on `lookalike` and `pass_and_park` | **Gate** (planted, pass or fail) | 0 (scripted `loci.searched`), 2, 3 |
| Presence precision and recall over the (belief time, world time) triangle | Tracked | 2, 3 |
| Identity: Brier, a reliability table, the confidently-wrong rate, the share surfaced | Tracked, on the planted scenarios and on the scripted agent's `same_as` | 0–1 (the agent's judgements), 2–3 once a real appearance producer exists |
| §9.3's 200-pair synthetic calibration | **Cut** as a gate. It is circular (cosines drawn around the constant being tuned), and a constant passes it | – |
| Over-caution (unknown where the answer was knowable) | Tracked; alarm on a rise | all |
| loci's seconds per question on an hour's store | Tracked (goal 7); alarm on a regression | all |
| Live Claude runs (§9.6) | Evidence, paid, with Dan's go-ahead | 0 and 3, as TESTING.md sets out |

The planted checks carry the honesty. The metrics show whether precision is rising as rungs are added, which is the
claim loci has to prove. No gate depends on botyard.

---

## 9. Suggested order

1. **T0**, as written.
2. **L**: layer A's rung feeds and the scripted agent (with range guesses); run `fast_car` and an unwatched
   `lookalike` against today's code, to measure before changing the tracker.
3. **T1′**: instants (unplaced included), episodes, the four states, `robot`, `claims(at/since/until)`, the W11 key, and
   the one-entry cache.
4. **T2′**: `measure` over a window with `within_m`.
5. **T3′**: `loci.searched`, three-outcome looks, vacated per visit, presence, and `changes(near=)` on `near`'s visits.
6. **T4′**: the prism, the neutral far term with `P_PLACE_ONLY`, vacated cannot-links in the second pass, the soft
   label, appearance as a ratio, `same`, and `loci.kind`.
7. **T5′**: latest-at properties.

Each step keeps the spec's per-step checklist (§0.3), the oracle first, and FINDINGS and STORE §12 entries.

---

## 10. Applied, and where the application departs from this review

TIME-SPEC.md, PRIOR-ART.md, TESTING.md, FINDINGS.md and README.md were revised along these lines on 24 September 2026.
Writing the contracts exactly showed eight places where the recommendations above were wrong or incomplete. The spec
follows the corrections below, not the text above.

1. **Absence spacing and visits.** §3 above says "at most one absence look per robot visit (the visit of §4.4.3)". That
   visit means "the camera within `radius_m` of the subject", which is wrong for a ranged detector looking from 30 m
   away. One absence per visit would also stop a hovering robot from ever calling a spot empty.
   - Applied: absences count only when at least `LOOK_AGAIN_S` (60 s) apart, from any camera.
   - `changes(near=)` takes its default `since` from **watches**: runs of photos with the area in view, broken by pauses
     longer than the same 60 s.
   - So two concepts remain, for two questions. A visit is where the robot was ("have I been here?"); a watch is what it
     looked at ("what changed since I looked?"). They share one constant.
2. **`predicted` folds into `unknown`, not `last seen`.** A thing moving when last seen gets `unknown`, with its last
   place, speed and heading. Its old place is not a place to measure from.
3. **The floor in the gap regime applies only when the kinds match.** Otherwise every free track of another kind (a
   bench, say) would share a car's p.
4. **Vacated places give place-blind pairs, not cannot-links.** In the second pass the pair is scored without place, so
   p = R/(1+R). Appearance still counts: a cosine of 0.95 gives 0.86, as the spec intended.
5. **`MOVING_WINDOW_S` stays, for movable kinds only (furniture).** Changing furniture's regime risked the house and
   rooms results. `R95_MAX` replaces it only for kinds that move by themselves, which is where W9's flip was.
6. **With per-m³ densities kept, a car re-sighted where its velocity predicts, 8 s later, is p 0.5.** It becomes an open
   question rather than a join. The top-down switch that step L may call for fixes this and `fast_car` together. The
   arithmetic suggests L will call for it: it is one constant, `NEW_THING_DENSITY_M2`, not the area model.
7. **`p_gone = 1/(1 + ∏ p_miss)`**: the odds from the counted misses alone, starting from even. At `VACATED_P` it is
   0.95.
8. **Honesty check 4 ("the true return is never p ≤ 0.2") is scoped to the one-car `return` scenario.** With k other
   cars of the kind unseen in that photo, p is 1/(k+2). That is the tracker's own count of hypotheses, and it is
   calibrated if each is equally likely.

The count also came out at about 12 tunable numbers plus 4 list and evaluation caps, not "about 10". `things._same` (one
photo) no longer compares labels, so a detector's car and truck boxes on one vehicle are one thing.
