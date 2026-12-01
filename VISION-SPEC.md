# Vision spec: changes that make loci fit VISION.md

The LLM is the main interpreter of observations and fallible tool output. The store's provisional associations,
labels and geometry help that reasoning and remain revisable. Synthetic-observation baselines measure inference;
actual tool accuracy and agent-led product quality require their own evaluations. A poor baseline does not bar
the agent from inspecting original evidence and improving the record.

Status: **one repair pass checked, 26 September 2026; not merge-ready**. V1–V7, V9 and V11 are implemented, including
candidate agenda ranking, shared default-camera assumptions, fitted pose uncertainty, calibrated tool priors,
optional toolbox workers, world views at a time and agent documentation. V8 has conservative incremental reuse
and an exact-output label-factor optimization; the five-second cold target remains unmet. V10 retains the
accepted turn allowance and chi-square bound, accounts for unknown spans, and corrects near-zero distance
intervals. The original independent review requested six structural repairs in shared calibration, motion and
identity evidence. The single repair pass addressed all six reproductions with passing checks; the delivered
state has not had a second review. Units pass: 1,365 passed, 11 existing xfails in 137.28 s. Rendered validation
returned 239 passed, seven existing xfails and three hard failures in 438.69 s across 249 tests: rooms relative
direction and two watched-car final-state checks. The house bedroom failure is fixed; truth and tolerances are
unchanged. Thirty fresh repaired replays retain the
16 pass/14 fail outcome with unchanged question grades. Same-time 100 seed 1 position error improves on matching
objects and recovers the lost interval hold (43/50 to 44/50); some label-calibration errors worsen. One 10-frame
position population changes, so its error comparison is unavailable. Final acceptance remains incomplete.
[FINDINGS.md](FINDINGS.md) records checks and [HANDOFF.md](HANDOFF.md) records readiness and remaining work.

The requirements below describe the intended behavior; implementation does not imply every acceptance gate
passes. VISION.md says what loci is for. This document names the changes from `time-build` (d67ef62), their data,
interfaces, tests and acceptance. End-to-end acceptance is in E2E-SPEC.md. The §0 table is the original gap analysis.

Rules that decide every question here are STORE.md's, in order: future-proof, simple, elegant. Nothing in this spec
adds policy about what matters: that stays in prompts and in the agent's reasoning.

---

## 0. Where loci stands against the vision

| Vision (VISION.md) | loci today | Change |
| --- | --- | --- |
| The agent decides what matters, from its mission | The agent writes what it likes; the mission is nowhere in the store | V1: the mission is evidence, and the agent can mark interest |
| Hypotheses: "bird, plane or drone?" | `label` is one text; a sighting is certain to exist | V2: a label distribution, and a probability that the sighting is real |
| Unknown says what would settle it | Built (T0–T5); `agenda` lists open questions | V3: the agenda becomes "where to look next", ranked by the agent's interest |
| The floor: one photo, no metadata | Photos without pose or scale give unknown metres | V4: relative answers without scale, the agent's own guesses of the camera and ranges |
| The ceiling: the agent knows its robot | Mounts, cameras, commanded moves exist as separate claims | V5: a rig declaration, and moves the agent commands |
| Tools are fallible leaves, configurable | One vision add-on (relative moves), run by hand | V6: the toolbox: several tools, three modes, one protocol, error models |
| Sources weighed by how often they are right, per model | Trust per producer family; the agent is one family | V7: reliability per model, learned from checks |
| Fast enough for a live loop | A resolve takes 1,132 s at 540 photos | V8: speed, then an incremental resolve |
| `view()` shows the whole world in three images | Built (above, front, side, one scale) | V9: at a time, with doubt and candidates drawn |
| Honest doubt at every rung | Eight open spec questions make intervals too narrow | V10: settle them (recommended answers below) |
| Easy for an agent to write | One claim per call; many calls per photo | V11: one call per observation, batched |

---

## V1. The mission is evidence; interest is the agent's claim

**Why.** Importance is decided by the prompt. To judge a record later, or to hand a store to a fresh session, the
store must say what mission it served and what the agent thought mattered.

- **Mission as evidence.** The harness (or the agent) adds the mission prompt as text evidence (`text/markdown`) and
  declares it: `loci.mission` on `place`, value `{"evidence": "e-…", "from": t, "to": t?}`. Missions can change;
  the latest in force at a world time is the mission then.
- **Every run names its mission.** A producer run gains `mission: "e-…"` (the one in force when it ran), so every
  claim traces to the mission that made it.
- **Interest.** A new declaration `loci.interest` on a thing, handle, region or named point: `{"level": 0..1,
  "why": text}`. The agent writes it; the latest per subject per family wins. loci never computes interest. It uses it
  only to rank (V3) and to decide what the views draw first.
- **Tests.** A mission in force at a time; `claims(attribute="loci.interest")` round trip; the run carries its
  mission.
- **Acceptance.** E2E-SPEC's "the prompt decides" check reads missions and interest from the store.

## V2. Hypotheses: label distributions and sightings that may be noise

**Why.** At the floor the agent cannot tell a bird from a drone, or a red speck from a pixel defect. It must be able
to say so, and revisit the thing when better data comes.

- **Label distribution.** `loci.sighting` and `loci.label` gain an optional `labels: {text: p}` (1 to 10 entries,
  p in (0, 1], sum at most 1; the rest is "something else"). `label` stays as the most likely one, for old
  consumers. A single label means p 1 for it, as today.
- **A sighting may be noise.** The claim's uncertainty `p` on `loci.sighting` is the chance something is really there
  (default 1). "Three red pixels that might be the drone" is `labels {"drone": 0.3, "bird": 0.3}`, p 0.4, with
  `loci.interest` 0.9.
- **Things carry distributions.** `Kinds.vote` combines the sightings' distributions (a weighted sum per label,
  each sighting's weight its trust weight times its p), giving the thing's `labels`, its `label` (the argmax) and its
  `p_exists` (1 − the product of (1 − p) over its sightings, one per producer family).
- **The tracker.** `label_factor` becomes the overlap of two distributions (the sum over labels of min(pa, pb), with
  `LABEL_FACTOR` as its floor), so "bird 0.5, drone 0.5" can join a later "drone 0.9". A thing with `p_exists` below
  0.5 is a **candidate**: listed apart in `entities`, never counted in `counts`, and drawn faint.
- **Queries.** `entities` and `find` show `labels` and `p_exists`; `find("drone")` matches any thing whose
  distribution gives "drone" p ≥ 0.2, ranked by that p.
- **Tests.** A distribution round trip; the vote of three sightings; a candidate kept apart; a later sure sighting
  raising `p_exists` above 0.5 on the same thing; `find` by a minority label.

The grouping contract preserves overlapping, conflicting instances only when current effective, positive-weight
evidence from one run supplies disjoint labels. Unused and obsolete claims do not supply that distinction.
Identity remains a discoverable nonzero hypothesis; `same_as` can join instances and retraction can reopen it.
Cross-producer duplicates and overlapping label distributions retain grouping. An identity question about two
observations uses their sighting regions; a merged handle queried against itself remains reflexive (STORE §12).

## V3. The agenda is where to look next

**Why.** "Unknown, and what would settle it" is most useful as a list the robot can act on.

- `agenda` ranks items by `interest` (V1) times how far the item's p is from settled (for identity, 1 − |2p − 1|; for
  a candidate, 1 − |2·p_exists − 1|; for a place unknown in metres, 1), then by age.
- Each item gains `look`: where to point the camera (a bearing and distance from the latest photo, from
  `measure.from_camera`) when the fix is a photo.
- **Tests.** An interesting candidate outranks a dull certain thing; a settled join leaves the agenda.

## V4. The floor: one photo, no metadata

**Why.** One cheap photo must still give the agent something true to reason with.

- **Relative answers without scale.** When an island has no scale, `measure` answers
  `{"unknown": "no scale …", "relative": {"ratio_to": "<c>", "ratio": 2.1, "interval": [1.7, 2.6]}}` when the
  caller names a third subject (`measure(a, b, relative_to=c)`), and bearings between things in one photo as angles.
  No metres are invented.
- **The agent's own camera guess.** `loci.camera` accepts a field of view with doubt (`{"hfov_deg": 70, "sigma_deg":
  15}`); lifting a sighting then carries that doubt. Photos with no `loci.camera` use a stated default (70°, σ 25°),
  and answers name the assumption in `how`.
- **Ranges by eye.** Documented pattern (exists as `loci.position` in camera axes): "about 20 m ahead, a little left",
  with a relative sigma the agent picks (0.5 is typical at the floor).

Camera-backed fusion averages distinct explicit camera poses with exact calibration using precision weights,
once per photo, retaining shared translation and directional physical-shape uncertainty. Fitted-path or unknown
dependence, including uncertain/default lens calibration in lifted points, retains the actual observation with
least covariance trace. The rules and their scope are recorded in STORE §12.
- **Orientation doubt on lifted sightings.** A sighting lifted from a photo carries the photo's heading and tilt doubt
  times its range, not only the photo's position doubt (the wave 3 diagnosis: far sightings were 6–8 m off with a
  1.4 m radius).
- **Untimed photos.** A photo with no capture time stays untimed. The agent may state an order or a rough time
  (`loci.clock` with a sigma, exists). Record time is never used as world time.
- **Tests.** A single-photo store: relative distance holds the true ratio; lifted sightings' radii hold the truth at
  90% with a 15° heading doubt; no answer has metres.

## V5. The ceiling: the agent knows its robot

**Why.** "Move 10 m forward and look again", a known field of view, a rear camera 1 m behind: this is what turns
guesses into measurements.

- **A rig declaration.** `loci.rig` on a device family (the robot): its cameras (name, intrinsics or field of view,
  mount pose on the body, each with doubt), its clock sync, its IMU. It expands to today's `loci.camera` and
  `loci.mount` per photo taken by that device. One declaration, instead of repeating per photo.
- **Commanded moves.** The agent (or the robot's software) writes `loci.motion` for a move it commanded with the
  controller's stated accuracy (exists). Documented as the main way a floor robot gets metres.
- **Tests.** A two-camera rig relates things seen by both; a commanded 10 m move gives scale to a monocular island.

## V6. The toolbox

**Why.** The vision asks for a swiss army knife of processing, built for churn, fallible, and configurable to run
automatically, on the agent's request, or not at all.

- **One protocol.** A tool is a producer (STORE §4): it reads evidence (and optionally beliefs) and returns claim
  drafts, plus optional derived images as new evidence (an edge map, a colourised depth map) the agent can look at.
  Each tool declares: name, version, inputs (media types, needed claims such as a stereo partner), outputs
  (attributes), cost (seconds per image on CPU and GPU), and an **error model**: its documented miss rate, false
  positive rate, depth relative error, per class where known. The error model becomes its prior reliability and its
  `p_miss` in `loci.searched`.
- **Tools for the proof of concept.**

  | Tool | Writes | Default implementation |
  | --- | --- | --- |
  | detect | `loci.sighting` boxes with label distributions, `loci.searched` | an open-vocabulary detector (YOLO-World or Grounding DINO), with the mission's nouns as its vocabulary |
  | segment | masks for sightings | SAM 2 small |
  | edges | an edge image (evidence) | OpenCV Canny |
  | depth-mono | `loci.depth` (relative, or metric with doubt) | Depth Anything V2 small |
  | depth-stereo | `loci.depth` (metric) | OpenCV SGBM on a rectified pair from the rig |
  | moves | `loci.motion` between photos | today's vision add-on |
  | place | `loci.link` loop closures | MegaLoc or AnyLoc |
  | embed | appearance embeddings on sightings | DINOv2 small |

- **Three modes, per tool, in the place's config** (`place.json`, `"toolbox": {"detect": "auto", "depth-mono":
  "on-call", "edges": "off"}`):
  - **auto:** runs on every photo as it is added, before the agent sees the photo; its claims are in the store when
    the agent looks.
  - **on-call:** the agent calls it, through a new MCP tool `process(tool, photos, options)`, which returns a short
    summary and the new claim IDs.
  - **off:** not offered.

  The harness sets the modes per run (E2E-SPEC §3).
- **Tools are leaves.** Tools live in `addons/` as separate packages with their own heavy dependencies, registered
  through entry points (`loci.tools`). The core imports none of them. Swapping YOLO for its successor is a new
  package version and a new producer family, never a schema change.
- **Tools are fallible.** New tools start at their error model's reliability, capped below the agent's until checked.
  The agent corrects them with claims (relabel, "ghost", same_as), and the scorecard counts those corrections against
  the tool.
- **Tests.** A fake tool through the protocol in each mode; `process` over MCP; a tool's `p_miss` reaching
  `loci.searched`; a relabel lowering a tool's scorecard.

## V7. Reliability per model

**Why.** Haiku's labels deserve less weight than Sonnet's, and the store should learn by how much.

- The trust family of an agent run is `agent/<model>` (from `--model`), not `agent`.
- Priors per family are set in the place's config and default to: people 0.9, the robot's own software 0.9, agents
  0.6, tools their error model, new families 0.
- The scorecard updates reliability from checks: a person's confirmation or refutation, agreement between families
  (Dawid–Skene, STORE §4), and ground truth where a test provides it (E2E-SPEC writes truth checks only in grading
  stores, never in the agent's).
- **Tests.** Two agent models disagreeing, weighed by their families; a refuted claim lowering its family.

## V8. Speed

**Why.** An agent in a loop asks after every photo. A resolve must take well under a second at a few hundred photos.

1. **Profile and fix without changing answers:** golden comparison of every answer on
   the e2e scenes before and after. Target: 540 photos under 5 s.
2. **Incremental resolve:** keep the last resolve's tracks and extend them with the new photos' sightings when a write
   only adds photos after the last one; resolve fully otherwise. The belief cache (STORE §5) stays the only cache.
3. **Tracked:** seconds per question on a one-hour store (TESTING goal 7).

Checkpoint `717c137` measured a 31.604 s cold resolve for 540 photos and an 8.096 s incremental 539→540 resolve
against a 27.583 s same-record rebuild, with checked state/query parity. These historical measurements miss the
five-second target and do not establish performance for the continuing correctness repairs.

## V9. Seeing the world

- `view(kind="world", at=)` draws the world as it was at a time, with each thing's 95% doubt as a disc, candidates
  (V2) faint, gone things crossed, and the robot's path to that time.
- `view(kind="world")` stays three images (above, front, side, one scale, metre grid; relative units when unscaled).
- `loci world --serve` (people) keeps the time slider (wave 4).

## V10. Settle the open spec questions

Recommended answers, each decided by the rules (future-proof, simple, elegant). FINDINGS holds the evidence.

| Question | Recommendation |
| --- | --- |
| 1D bounds on 3D distances (step test, prism) | Use the χ² bound in the dimension measured: move if d²/σ² > χ²₃(0.997) = 13.9 (with `MOVED_MIN_M`); impossible if (d − limit·Δt)₊²/σ² > χ²₃(0.95) = 7.81 |
| Fill doubt beyond 6 s | Add a turn allowance: σ_fill² += (A_TURN · τ · Δt / 4)², A_TURN 3 m/s² for kinds that move by themselves; keep `R95_MAX` 50 m |
| Hover photos combined as independent | A still episode's doubt is at least the least doubt of its instants, not the combined one (the shared drift does not average out) |
| Gone after one see-through at a box centre | Depth absence needs the median over the projected box, not a centre patch, and never kinds need two counted absences |
| Furniture "moved" by box-centre bias | Box-centre sightings carry a doubt of half the box's extent along the ray; movable kinds need a step over `RELOCATED_M` while watched |
| `P_PLACE_ONLY` against §7.4 and §9.2 | Keep 0.75 for joins across unwatched gaps; do not cap continuous-regime joins; amend §9.2's pass to p ≤ 0.75 with an open question |
| Labels compared by kind | Superseded by V2's distribution overlap; colour lives in extension properties that T5 reads, and a differing colour property is a factor like `LABEL_FACTOR` |
| Handles made in the second pass | Resolve handle claims to a fixed point: expand, track, re-expand once against second-pass handles |

## V11. Easy to write

- `claim` over MCP accepts a list (up to 200 drafts, one run, all or nothing, as `produce` does).
- A documented one-call pattern per photo for the floor: the photo's sightings with distributions and ranges, its
  searched claim, and any same_as, in one batch.
- `docs/agents.md`: how an agent uses loci under a mission (what to record, how to state doubt, when to ask `agenda`),
  written as guidance, not policy.

---

## Order

1. V8 step 1 (speed, no answer changes) and V10 (settle the questions): they make everything after testable.
2. V2 and V1 (hypotheses, missions, interest), then V3.
3. V6 (toolbox protocol and modes, with detect, edges and depth-mono first), then V7.
4. V4 and V5 (floor and ceiling), V11, V9.
5. V8 step 2 (incremental resolve).

Each step ships with model-free unit tests at the test bar (TESTING.md), its E2E-SPEC scenarios passing in the free
tier, a FINDINGS entry, and its decisions in STORE §12.

## Deferred

- Learned interest (loci ranking by what agents usually care about): interest stays the agent's.
- Multi-robot stores and sharing between places.
- Tools that run on the robot rather than beside the store.
- Prediction of where a moving thing is now (TIME-SPEC §14 still holds).
