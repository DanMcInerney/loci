# loci for one agent: a ledger of what the robot sensed, the agent's annotations on it, and a mental map to enter (design, 19 October 2026)

**The point.** loci becomes four things on one record, served by one MCP server to one agent:

1. **A ledger** of every sensor dump, kept byte for byte and never changed, indexed by its time and the robot pose the agent states.
2. **Annotations**: what the agent judges worth remembering about each dump (new things, things that moved or changed, what is
   missing, which way is clear). They are append-only and attributed, and they cite the dump they came from. The agent can adjust them
   later, by looking at an old dump again.
3. **Beliefs** derived from the annotations: things over time, fused with honest doubt; the robot's track; which dumps covered which
   places.
4. **A 3D mental map** derived from the three. Two kinds of user enter it:
   - **The agent** through `recall` and `view`: it sees an old dump again, measures distances and lines, replays near misses, and
     tries a path before driving it. It never needs a picture of the map.
   - **A person** through `loci explore PLACE`, a 3D map in the browser. It shows the agent's mental map as the agent built it: every
     look where it was taken, every annotation, the fused beliefs with their doubt, at any time and as believed at any time (§5).

The agent does all perceiving and estimating. loci never interprets a sensor file. It stores files, indexes them by the agent's numbers,
does arithmetic on those numbers, and shows the agent's beliefs. The control loop stays a separate tool; for benchmarks it is glue code.
The agent makes one write call per sensor dump; there is no subagent.

**It is built in two stages.**
- **Stage 1** is the cheap core plus the explorer: the ledger, a second look at old dumps, lean writes, the looks index, `distance`,
  and `loci explore`. It runs against `none`, `context` and a plain `tape` with notes, on round 2's development cases.
- **Stage 2** adds the path and closest-approach measures, and new question families that need them.

§7 gives the decisive experiment and its kill rule. **A build session starts at "Start here"**, below.

**Why this design.** The evidence is in FINDINGS (18-19 October), TROUBLESHOOT-ROUND-1.md, TROUBLESHOOT-ROUND-2.md §1 and
FIRST-PRINCIPLES-INFORMED.md.
- **Keep the dumps.** Questions arrive about things nobody annotated: the VSI stores held 340 of 827 counted objects. And an agent
  answering with the frame in view erred 0.10 m on SpatiotemporalBench, against 0.20-0.33 m from positions it wrote down earlier.
  Whether a *second look at a stored frame* recovers that precision has not been tested; stage 1 tests it.
- **Write little each dump.** loci's per-look calls grew the context 1.37-1.93 times as fast as no memory, and the extra compactions
  cost more than loci recovered. 93% of the broad rule's items re-listed things loci already held.
- **Let the store do the geometry.** Lines through a room, the distance between two things at a past time, closest approaches and
  clearances are arithmetic. A model does them badly in its head (a guess, from VSI-Bench's spatial errors).
- **The map is for people first.** Dan wants to explore the mental map the agent builds, to see what it believed and where it went
  wrong. An agent gets no proven gain from a rendered map: having a model *write* a cognitive map helped strong models and hurt a 7B one
  on VSI-Bench (levers-literature 2.4). So the agent gets numbers (`recall`), and the person gets the 3D view (§5). Robots that
  reason by simulating an inner world have precedent: KnowRob (PRIOR-ART.md), and SayPlan and Mind's Eye (from memory, not in the
  repo's sources).

---

## Start here (for the session that builds stage 1)

**Read, in order:**
1. AGENTS.md and VISION.md (the rules; VISION changes on build: §11);
2. this document;
3. FINDINGS.md "Where things stand" and its top five log entries;
4. TROUBLESHOOT-ROUND-2.md §1 (why loci lost: per-look cost and extra compactions);
5. FIRST-PRINCIPLES-INFORMED.md §5;
6. docs/agents.md (today's interface; most of it carries over).

**Branch.** Start from `claude/claude-code-baseline-runs-8d2d1e` (this design's commit or later). The variant branches `r1/inventory-fix`,
`r1/lean-fix`, `r1/words` and `r1/stack2` are not merged. Take ideas from them, never merge them whole:
- `r1/lean-fix`: the lean tool definitions (half the characters, structural limits kept);
- `r1/words`: the nearest-words miss.

**Decided; do not reopen** (§11, Dan delegated these on 19 October):
- yaw anticlockwise, 90 is left;
- +x is the first facing, and north is fitted from compass readings, never re-anchored;
- the `tape` arm (frames plus notes) joins `none`, `context` and `loci`;
- one agent, MCP only, no subagent;
- no processing of sensor data;
- the map is for people, in the browser; the agent uses `recall` and `view` of stored files.

**Build stage 1:**
- lanes A-E in §8, all at once, in worktrees cut from one commit;
- then integrate, run every free check, one Opus review of the whole build, and one repair pass;
- then update AGENTS.md (the tools, the arms rule), VISION.md §2 and §4, README.md, docs/agents.md, docs/reference.md and STORE §12;
- then the smoke and the decisive run (§7).

**Free checks that must pass:**
- `uv run pytest -q`;
- `uv run ruff check src tests e2e benchmarks`;
- `uv run --extra e2e --extra dev pytest e2e -q -n 12`;
- `uv run loci describe --markdown` equal to docs/reference.md;
- the scripted agent answering every SpatiotemporalBench and VSI question family through `looks` and `view`;
- `loci explore` opening a synthetic world's place in the browser pane, showing its things where the world put them (§5's checks).

**Paid runs.** Dan approved paid tests on Codex (`gpt-6-luna` xhigh, `gpt-6.1-sol` high) on 19 October.
- Check the weekly quota before each step: `cd ~/.loci/benchmarks/SpatiotemporalBench/dev/research/m6 && uv run --project ../../.. python
  codex_batches.py quota`. It read 25% after round 1; it resets on 25 October.
- The round 1 run script, SPECs and case lists are in `benchmarks/results/stbench/20261019-r1-codex/` (`arm.sh`, `cases32.txt`) and
  `benchmarks/stbench/heldout-16.txt`. Round 2's 19 development cases are listed in TROUBLESHOOT-ROUND-2.md §4.2.
- Never relaunch a started case. Never read a live run's files on Windows. At most about 18 Codex processes at once.

---

## 1. What changes from today's loci

| Today (4bada7e) | This design | Why |
| --- | --- | --- |
| Sensor files are kept only through `attach`, a separate call the agent rarely makes | Every dump's files enter the ledger in the `remember` call that annotates it: a **look** | a second look, re-annotation later, an honest record |
| "Whenever you perceive something that matters" | After **every** dump: the files and the pose, then only what the agent judges worth remembering, and changes | Dan's rule; round 1's cost of re-listing |
| `self` is the robot's position and heading | A **body pose** (x, y, z, yaw, pitch, roll with doubt). Each sensor is stated once with its mount on the body, and a gimbal or wrist can override the mount per look | cars with several cameras, gimbals and arms; Dan's "the robot starts at 0,0,0" |
| A thing has a position and a size | A thing has a position, a size and an optional yaw, each with doubt | boxes that can be measured and drawn |
| Nothing says which way is clear | **`free`**: the agent's own judgement that a corridor ahead is clear | "clear" must come from a judgement, never from silence |
| No way to find or see an old dump | `recall` lists the **looks** that covered a place; `view` returns a look's files as stored | find the frame; look again |
| Answers are text | Text and numbers, plus **measures**: distance (stage 1), path and line, closest approach (stage 2) | Dan's questions: a line north at 10:00, the closest call in two hours |
| A map viewer for people is not part of this version (VISION §4) | **`loci explore PLACE`**: the agent's mental map in 3D in the browser, at any time and as believed at any time, every look and annotation one click away | Dan wants to see what the agent built and where it went wrong |
| A reply echoes every handle written | One line: new handles, changes, and up to 3 believed things in the camera's cone that the call did not mention ("occlusion unknown") | identity across looks at a few tokens |

**Kept:**
- the three layers, append-only claims with two time axes, and attribution;
- doubt on every value, "unknown" with what would settle it, and fusion of repeated estimates;
- moves by the 3-sigma rule, and presence only from the agent's stated absences;
- names and handles that round-trip, errors that teach, rewrites of slips with one reading, and a standard-library core.

**Dropped:** `attach` as a separate tool, the importance gate's wording, replies that echo every handle, and any inference of absence
or clearance from a camera's cone.

---

## 2. The model

### 2.1 The robot, its sensors and one world frame

- **The robot starts at the origin.** The first look puts the robot's body at (0, 0, 0) in metres, facing yaw 0. Its base is z = 0, so
  a ground robot's floor is z = 0. +x is the body's first facing, levelled. +y is left and +z is up: a right-handed frame, as in ROS
  REP 103.
- **Angles:**
  - **yaw** is degrees anticlockwise from +x seen from above: 90 is left, 180 directly behind, 270 right;
  - **pitch** is degrees above the horizontal, looking up positive. That is the *negative* of REP 103's pitch, chosen because agents
    say "looking down 30 degrees";
  - **roll** is degrees, right side down positive;
  - rotations apply in the order yaw, then pitch, then roll (Z-Y-X);
  - each angle carries its own doubt: `yaw_sigma_deg`, `pitch_sigma_deg`, `roll_sigma_deg`.
- **Up comes from the robot when it knows it** (an IMU, wheels on a floor). If nothing says where up is, the first look's body "up" is
  +z, and the pitch and roll doubt say so.
- **Sensors are stated once.** Each has a name, a field of view (horizontal and vertical degrees) and a mount on the body (an offset and
  angles). An optional range in metres marks how far the agent judges that sensor's view. A look may override a sensor's mount for that
  moment, for a gimbal or an arm's wrist. One dump can hold files from several sensors.
- **Relative positions** (`ahead_m`, `left_m`, `up_m`) are in the **level body frame** at that look: rotated by the body's yaw, never by
  its pitch or roll. A drone's camera looking down 60 degrees still writes "3 m ahead, 1 m left, 15 m down". Path steps use the same
  axes.
- **The agent gives the pose.** It copies it from the loop's header when the robot reports odometry, GPS or joint angles, and otherwise
  estimates it from its own commands. It may give the pose **relative to an earlier look** (`{"from": "r-…", "ahead_m": 2,
  "turn_deg": 90}`), or `"same"` for a robot that did not move. loci resolves relative poses when it answers. So a correction to one
  look ("this is the door I passed at 09:12") moves every look and every position chained to it.
- **A look with no pose** keeps its positions in its own view frame, as today's 18 October rule does. Nothing in it is fused with the
  world until the agent states a pose for it.
- **Frames are joined one way.** A look stated in two frames links them (for example the world and `wgs84` when a look gives lat/lon
  and a compass bearing, or an old odometry frame and a restarted one). loci fits the rotation and offset with doubt. One look with
  lat/lon and a compass fixes the world to `wgs84`. GPS fixes without a compass need several, spread wider than their doubt. Once
  fitted, "north" works in queries.

**Decided (§11):** yaw turns anticlockwise ("90 is left"), and +x stays the first facing even when a compass appears; north is fitted
from compass readings.

### 2.2 The ledger: looks

A **look** is one sensor dump: the files the loop handed the agent at one moment.

| Part | Holds |
| --- | --- |
| Files | images, depth maps, scans, audio, a text header: copied into the place by content hash, never changed or decoded, returned as stored |
| Time | world time (when the robot sensed it; omitted, loci stamps receipt) and record time (automatic) |
| Pose | the body pose, with doubt (2.1); per-file sensor names; any mount overrides |
| Verbatim | anything else the agent passes through, such as the loop's raw header |

A look's id is its observation id (`r-…`, as printed today), never a thing's handle. A look is immutable: everything said about it
later is an annotation that cites it. Files come only from the folder `loci serve PLACE --files DIR` names.

### 2.3 Annotations

Claims, each citing its look and carrying that look's world time:

| Annotation | Holds |
| --- | --- |
| **A thing** | `id` (`"new"` or a handle); `kind` (its plainest name); `name`; `attributes` (colour, material, text on it); `description`; where (`at`: ahead/left/up of the body, world x/y/z, or lat/lon, with `sigma_m`; or `on`/`in` a handle); `size_m` (w, d, h, or r) and `yaw_deg`, with doubt (a box's yaw is fused modulo 180°); `state`; `dynamics`; relations (`in`, `on`, `connects`, `blocks`); `confidence` |
| **Free space** | `free`: a level corridor the agent judges clear at this look (`{"bearing_deg": 0, "ahead_m": 2.5, "width_m": 0.8}`, bearing left-positive from the body's yaw) |
| **An absence** | `not_seen`: a handle the agent looked for here and did not find, or kinds looked for in a region |
| **Identity** | `same` / `different` pairs of handles |
| **The pose** | the look's body pose; a correction is a new pose claim on the same look |
| **A note** | what matters, a hazard, the plan, the task's state |
| **The region** | the space the robot is in, as today |

**What to write each dump.** First the files and the pose. Then whatever the agent judges worth remembering for the task and for later:
new things, one item per instance of what it records, and things that moved or changed, by their handle. A known thing that is unchanged
needs nothing. Its sighting is in the look's files, and a later question finds it through the looks index and a second look.

**Re-annotation.** The agent opens an old look with `view`, judges it again, and writes annotations that cite that look. There is one
estimate per (look, thing): a new annotation of the same thing from the same look replaces the earlier one in the beliefs. It does not
fuse as a second, independent estimate, and `known_at` keeps the history. The current belief orders sightings by world time, so a
re-annotation of a 09:12 look written at 11:00 does not override a 10:00 sighting.

**Corrections.** `forget` withdraws an annotation, a look's annotations or a thing. Forgetting a forget restores it.

### 2.4 Beliefs (derived, disposable)

- **Things over time**, as today: fused position, extent and yaw, presence (from stated absences only), identity (handles, `same`,
  `different`, duplicate hints), state history, and velocity for mobile things.
- **The robot's track:** each look's body pose, over time, with the body's stated footprint (§3).
- **Coverage:** each look's sensor cones (pose, mount, field of view, the stated range or a default). A cone records that a place was
  *in a camera's cone*, not that it was seen: walls and occlusion are unknown to loci. Coverage answers only "which looks to open", and
  "never in any cone" (truly unknown).
- **Clear space:** only what the agent stated with `free`, at the time it stated it.

### 2.5 The mental map

The map at time t holds:
- things as boxes (or spheres) at their believed places, with doubt shells;
- the robot's track and its pose at t;
- every look as a camera marker;
- stated free space;
- space no cone ever covered.

It is derived from the beliefs on demand and never stored. Two clocks move it: world time (`as_of`) and knowledge time (`known_at`).

**Every answer about space has three states:**

| State | Means |
| --- | --- |
| **clear** | inside free space the agent stated near that time, and no believed thing within the doubt |
| **no recorded thing** | inside some look's cone, but nothing annotated there and no free space stated. Occlusion is unknown, so this is not "clear"; the looks to open are listed |
| **unknown** | in no look's cone |

| Act | Tool | Example |
| --- | --- | --- |
| **See it again** | `view` | a look's files as stored, with a legend of what that look's annotations and the believed things in its cone say |
| **Measure** | `recall` | the distance between two things at a time; a path or a line from a point or thing, in a direction (a yaw, or north once fitted) or by steps, with a width: what it crosses, with probabilities from the doubt, and its stretches in each of the three states |
| **Replay** | `recall` | the closest approach of the robot's footprint to each thing over a window: the near misses of the last two hours |
| **Try before acting** | `recall` | the same path query from the robot's current pose with its footprint: the first likely contact, the minimum clearance with doubt, and where the path leaves "clear" |

**What it is not:**
- **Not a physics engine.** Sweeps are kinematic. Mobile things stay at their last belief, with their velocity shown.
- **Not a photoreal rebuild.** Nothing comes from pixels.
- **Not surer than it is.** Every answer uses the three states, and the explorer draws doubt and the uncovered.

**For a person,** the same map in 3D in the browser: `loci explore PLACE` (§5).

---

## 3. The interface: four tools

| Tool | Does | Replaces |
| --- | --- | --- |
| `remember` | a look and its annotations in one call; or annotations on an earlier look (`look`); `setup` once (the body's footprint and the sensors) | `remember` and `attach` |
| `recall` | today's forms (`brief`, `id`, `what`, `in`, `near`, `changes_since`, `stale`, `coverage`, `route`, `self`), plus `distance`, `path`, `closest` and `looks`; `as_of` and `known_at` on all | `recall` |
| `view` | a look's files as stored, with a legend | — |
| `forget` | as today | `forget` |

**`remember`'s fields:**

| Field | Shape |
| --- | --- |
| `files` | `[path, …]` in the files folder; each path's sensor is the one named in `sensor` or the single sensor `setup` named |
| `sensor` | a sensor name, or `{name: path-list}` when one dump holds several sensors |
| `time` | ISO 8601 with a zone, or Unix seconds |
| `pose` | `{x, y, z, yaw_deg, pitch_deg, roll_deg, sigma_m, yaw_sigma_deg, …}`, or `{from: r-…, ahead_m, left_m, up_m, turn_deg}`, or `"same"`, or lat/lon with `compass_deg`; omitted on the first look (the origin) |
| `mounts` | per-look overrides `{sensor: {pitch_deg, yaw_deg, …}}` for a gimbal or a wrist |
| `seen`, `free`, `not_seen`, `same`, `different`, `note`, `region` | as in 2.3 |
| `still` | `{within_m, from?}`, with `look`: all in view that near matched memory, one `loci.still` claim per look of the stretch (PAY-PER-CHANGE.md §3) |
| `look` | an earlier look's id, instead of `files`: the annotations cite that look |
| `setup` | `{body: {r} or {w, d, h}, sensors: {name: {hfov_deg, vfov_deg, range_m?, mount: {x, y, z, yaw_deg, pitch_deg, roll_deg}}}}`, stated once and changed by stating it again |

**The new `recall` forms** (with `as_of` and `known_at`; `at` stays a position, as today):

| Form | Shape | Answer |
| --- | --- | --- |
| `distance` | `[thing, thing]` | centre to centre and box to box, with doubt; when each was last seen |
| `path` | `{from: "self" or a thing or a point, steps: [{ahead_m}, {turn_deg}, {up_m}], or toward: {yaw_deg} or "north", length_m; body: footprint, default the robot's}` | what it crosses (p from doubt), the first likely contact, the minimum clearance, and its stretches by state. A line is a path with `toward` and a width |
| `closest` | `{since, until, body?}` | each thing the robot's footprint came nearest, with the distance, its doubt and the time |
| `looks` | `{near: thing or point, radius_m?, since?, until?}` | the looks whose cones covered it (occlusion unknown), newest first, with ids, times and distances |

**`view`:** `{look: r-…}` returns the look's files as stored, each image as an image block. A file that is not an image a host can show,
or that is over the size cap, comes back as its path, media type and size. A legend says what the look's annotations and the beliefs in
its cone hold. At most 2 images a call. The agent gets no render of the map: it gets numbers from `recall`, and the person gets the
explorer.

*Revised 7 November 2026 (LONG-MISSION-MEMORY.md, STORE §12):* `view` now has a second form, `{map: true, near?, radius_m?, as_of?}`:
one PNG of three orthographic panels of the same beliefs (from above along z, from behind along x, from the right along y), centred
on the robot in its own axes or on a thing or a look, with fog where no look's cone reached, the track and doubt circles. It
revises "The agent gets no render of the map" above, and the "no renders" rows below, for this form only: it is drawn on request,
from the beliefs, never from an arbitrary pose and never from pixels, and `recall` still answers in numbers. `look` stays the
form described here; neither form is required, and a call holding both or neither is `one_target`.

**A first look and a later one, from a vacuum robot:**

```json
remember {"files": ["k0.jpg"], "setup": {"body": {"r": 0.18, "h": 0.1},
          "sensors": {"front": {"hfov_deg": 90, "vfov_deg": 67, "range_m": 6, "mount": {"x": 0.15, "z": 0.08, "pitch_deg": -10}}}},
          "seen": [{"id": "new", "kind": "sofa", "at": {"ahead_m": 3.0, "left_m": 0.5, "sigma_m": 0.3}, "size_m": {"w": 2, "d": 0.9, "h": 0.8}}]}
remember {"files": ["k12.jpg"], "pose": {"x": 1.2, "y": 0.4, "yaw_deg": 90, "sigma_m": 0.1, "yaw_sigma_deg": 5},
          "seen": [{"id": "new", "kind": "sock", "attributes": {"colour": "blue"}, "at": {"ahead_m": 0.8, "left_m": -0.2, "sigma_m": 0.1}},
                   {"id": "chair-1a2b", "at": {"ahead_m": 1.5, "left_m": 0.6, "sigma_m": 0.15}}],
          "free": [{"ahead_m": 0.7, "width_m": 0.5}], "not_seen": [{"id": "cat-3c4d"}]}
-> r-1m58893fypt5kwbv9 (k12.jpg). New: sock-7e21. chair-1a2b moved 0.9 m. In the cone, not mentioned (occlusion unknown): lamp-4b10.
```

**A drone:** `"pose": {"x": 40, "y": -18, "z": 15, "yaw_deg": 270, "sigma_m": 2}`, `"mounts": {"gimbal": {"pitch_deg": -60}}`, with
`"lat"`, `"lon"` and `"compass_deg"` when it has them. **An arm:** the body is the arm's base and never moves (`"pose": "same"`);
`"mounts": {"wrist": {"x": 0.42, "y": 0.10, "z": 0.30, "yaw_deg": 10, "pitch_deg": -75}}` per look; `sigma_m` in millimetres.

**How far was the lamp from the couch ten minutes ago?**

```json
recall {"distance": ["lamp-4b10", "sofa-9f00"], "as_of": "2026-12-14T09:50:00Z"}
-> At 09:50, lamp-4b10 was 2.3 m (±0.3) from sofa-9f00, centre to centre; 1.7 m box to box. Last seen 09:48 and 09:41.
```

**A line north from the sofa at 10:00:**

```json
recall {"path": {"from": "sofa-9f00", "toward": "north", "length_m": 15, "body": {"r": 0.15}}, "as_of": "2026-12-14T10:00:00Z"}
-> crosses hall-table-2c3d at 3.1 m (p 0.9); may cross lamp-4b10 at 5.0 m (p 0.4). 0-2 m clear (free, 09:58);
   2-7.5 m no recorded thing (in the cones of r-…7, r-…9; occlusion unknown); 7.5-15 m unknown.
```

**Try a move before making it:**

```json
recall {"path": {"from": "self", "steps": [{"ahead_m": 2}, {"turn_deg": 90}, {"ahead_m": 1.5}]}}
-> First likely contact: chair-1a2b after 1.6 m (p 0.7; clearance 0.02 ± 0.15 m). Clear to 0.7 m; no recorded thing to 3.0 m;
   unknown after.
```

**The core text** (a draft; the build fits it to 2,048 characters, with both triggers inside the first 512):

> loci is your long-term memory of the world your robot senses: every sensor file you give it, what you judge worth remembering about
> it, and a 3D map built from those judgements that you can look into at any place and time. Your context will be summarized or cut;
> loci keeps what you give it. After each sensor dump, call remember once. When your context begins with a summary, or before you
> answer about anything out of view, call recall or view first.
>
> remember: the files and the robot's pose (metres and degrees from where it started: x its first facing, y left, z up; yaw
> anticlockwise; with doubt; "same" if it has not moved). Then what you judge worth remembering for your task and later: new things
> (each one: its kind, where it is ahead/left/up of the robot with sigma_m, its size), and things that moved or changed, by the handle
> loci gave. Say which way is clear (free) and what you looked for and did not find (not_seen). Unchanged things need nothing: the files
> keep them.
>
> recall: where things are and were (as_of), the distance between two things, a path or line through your map (clear, no recorded thing,
> or unknown), your closest approaches, and the looks that covered a place. view shows an old look's files again: look and annotate
> that look when you need detail or precision.

### 3.1 The exact contract (written before the lanes start, 19 October; every lane builds to it)

The schemas are plain JSON Schema in `contract.py`, inlined, `additionalProperties: false` everywhere; `observation.check` reads only
`type`, `enum`, the numeric and length bounds, `properties`, `required` and `items`, so every rule below that a schema cannot say is
checked in code, before anything is written. Units are metres and degrees; `MAX_M` and `MAX_TURN_DEG` bound every number as today.

**`remember`** (one call, one run, all or nothing):

| Field | Schema | Rule |
| --- | --- | --- |
| `files` | array of string, 1-8 | paths inside the files folder (relative to it, or absolute inside it), or `e-` ids of files the place holds; copied by content (`evidence.store_file`), 64 MiB each; `no_files_folder`, `outside_files`, `not_found`, `too_large`, `unknown_evidence` as today, at `files[i]` |
| `sensor` | string, or object {name: array of string 1-8}, at most 8 names | needs `files`. A string: every file is that sensor's. An object: each file of `files` listed under exactly one name (a file missing or listed twice: `invalid_field`). Omitted: the single sensor the setup in force (or this call's) names; with no sensor named, files have no sensor (no cone); with several, `missing_field` at `sensor` listing them |
| `time` | string or number | ISO 8601 with a zone, or Unix seconds (`invalid_time`); omitted: loci stamps receipt. Refused with `look` |
| `pose` | string `"same"`, or POSE | see POSE. Omitted: the first look is the origin; a later look has no pose |
| `mounts` | object {sensor: MOUNT}, at most 8 | this look's override of each named sensor's mount, key by key over the setup's mount (a gimbal, a wrist) |
| `look` | string | an earlier look: its `r-` id, or a file name it holds as a reply printed it (`k12.jpg`; the latest look holding it). Excludes `files`, `sensor`, `time`. The call's claims cite that look and carry its world time; a `pose` or `mounts` with `look` corrects that look |
| `setup` | object {body?: FOOTPRINT, sensors?: {name: SENSOR}, at most 16} | the robot, stated once and changed by stating it again: a later setup's `body` replaces the body, and each sensor it names replaces that sensor; sensors it does not name stay |
| `seen` | array of SEEN, at most 50 | today's items, plus `yaw_deg`, `yaw_sigma_deg` and `size_m.sigma_m` |
| `free` | array of FREE, at most 8 | level corridors the agent judges clear at this look |
| `not_seen`, `same`, `different`, `note`, `region` | as today | |
| `detail` | boolean | the server's, as today |

- **A call without `look` is a new look** (its run id is the look's id), with whatever files it holds, possibly none. It holds at least
  one of `files`, `pose`, `setup`, `seen`, `free`, `not_seen`, `same`, `different`, `note`, `region` (`empty_observation`). A call that
  holds only `setup` is a declaration, not a look: it makes no look and never becomes the origin.
- **A call with `look`** holds at least one of `pose`, `mounts`, `seen`, `free`, `not_seen`, `same`, `different`, `note`, `region`.
- **Names:** a sensor name is 1-40 letters, digits, `_ . -`. A name in `sensor` or `mounts` that no setup names is `unknown_sensor`
  (`allowed`: the names). A `look` or `pose.from` naming no look is `unknown_look` (`allowed`: the 5 latest looks as `r-… (k12.jpg)`).

**POSE** (one object schema; the combination is checked in code). Keys: `x`, `y`, `z`, `frame`, `lat`, `lon`, `alt`, `from`, `ahead_m`,
`left_m`, `up_m`, `turn_deg`, `yaw_deg`, `pitch_deg`, `roll_deg`, `compass_deg`, `sigma_m`, `yaw_sigma_deg`, `pitch_sigma_deg`,
`roll_sigma_deg`. Exactly one of these forms:

| Form | Keys | Means |
| --- | --- | --- |
| absolute | `x`, `y` required; `z`, `frame` (default `map`), `yaw_deg` | the body's base in that frame, as given (a robot whose loop reports odometry copies it). May also carry `lat`, `lon`, `alt`, `compass_deg`: the look is then stated in both frames and links `map` and `wgs84` |
| geo | `lat`, `lon` required; `alt`, `compass_deg` (clockwise from north) | `yaw_deg` and `frame` are refused (`invalid_field`: with lat/lon give `compass_deg`) |
| relative | `from` (a look) required; `ahead_m`, `left_m`, `up_m` (in the level body frame of the `from` look), `turn_deg` (anticlockwise, added to its yaw) | no `x`, `y`, `lat`, `lon`, `frame`, `yaw_deg`, `compass_deg`. `sigma_m` and `yaw_sigma_deg` are the doubt this step adds |

`pitch_deg`, `roll_deg` and their doubts may go with any form (the body's attitude at this look; omitted: level). `sigma_m` and
`yaw_sigma_deg` are 1-sigma doubts (`yaw_sigma_deg` is the compass's doubt in the geo form). `"same"` is the previous look's resolved
pose (world-time order), doubt unchanged. The first look whose pose is omitted or geo is the origin of `map`: (0, 0, 0), yaw 0, exact,
and a geo first look links `map` and `wgs84` there (so +x is its first facing, and north is fitted, never re-anchored). Values are
stored as said; loci resolves them when it answers, so a corrected pose moves every look and position chained to it.

**The `map`-`wgs84` join** is fitted from every look that holds a pose in both frames (an absolute pose with lat/lon, or a geo origin):
the rotation from those with a yaw and a compass (circular mean; its doubt from the compass doubts), else, with two or more links spread
wider than three times their doubt, from their displacements; the offset as the mean residual. Without a join, lat/lon poses and
positions stay in `wgs84`, compared with nothing in `map`. With one, every lat/lon converts into `map`, and answers print `map` x/y
and, beside them, lat/lon.

**MOUNT:** `{x, y, z, yaw_deg, pitch_deg, roll_deg}`, all optional, default 0: an offset from the body's base (x ahead, y left, z up)
and an attitude relative to the body. **SENSOR:** `{hfov_deg, vfov_deg?, range_m?, mount?}`: `hfov_deg` in (0, 360] required,
`vfov_deg` in (0, 180], `range_m` above 0 (omitted: the cone is unbounded; occlusion is unknown either way). **FOOTPRINT:** `{r}` or any
of `{w, d}`, each with an optional `h`; `r` with `w` or `d` is refused.

**SEEN:** today's item (`id`, `kind`, `name`, `dynamics`, `description`, `attributes`, `at`, `size_m`, `in`, `on`, `connects`,
`blocks`, `state`, `confidence`) plus `yaw_deg` (which way the thing's w side points, anticlockwise from the robot's facing at this
look; resolved through the look's yaw like a relative position; a box's yaw is fused modulo 180), `yaw_sigma_deg`, and `sigma_m`
inside `size_m` (one doubt for its dimensions). A relative `at` is ahead/left/up of the body's base, in the level body frame.

**FREE:** `{ahead_m, width_m, bearing_deg?}`: a level corridor from the body's base, `ahead_m` long (above 0) and `width_m` wide
(above 0), along `bearing_deg` (default 0, left positive from the body's facing).

**One estimate per (look, thing).** A re-annotation of a thing from the same look replaces the earlier claim of each attribute in the
beliefs (the latest recorded wins per look, subject and attribute; a `not_seen.near` area and `same`/`different` pairs are keyed by
their value too); it is never fused as a second estimate. `known_at` keeps the history.

**Old shapes** (`canonical`, said in the reply's `Normalized:` line): `self` becomes `pose` (`heading_deg` → `yaw_deg`,
`heading_sigma_deg` → `yaw_sigma_deg`, the rest as is); `evidence` becomes `files`. `attach` is gone (`unknown_tool`).

**The reply** (lane C words it; one line when nothing else applies):

```
r-1m58893fypt5kwbv9 (k12.jpg). New: seen[0] sock-7e21. chair-1a2b moved 0.9 m. In the cone, not mentioned (occlusion unknown): lamp-4b10.
```

New handles only (with their `seen` index), changes, up to 3 believed things inside the look's cones that the call did not mention
(present, nearest first), then only when they apply: things made from names, `Normalized:`, a view-frame note, hints (once per pair),
open conflicts. `detail=true` adds `{observation (the run), look, time, recorded_at, files: [{name, evidence}], handles, created,
changes, hints, conflicts, in_cone, normalized?, view_frame?}`.

*Revised 8 November 2026 (STORE §12):* the reply now starts with the look's name: its files when they name it alone (`k12.jpg.`; in the
default role `Re-annotates k12.jpg.` for a look annotated again), with the id as above only for a look with no file or a name another look
holds. The ids are in `detail`. `view` withholds an image whose bytes no longer match their hash and lists it as damaged or missing.

**`view`:** `{look: string (an r- id or a file name a reply printed), files?: array of string 1-2 (which of its files), detail?}`.
The reply is a text legend, then at most `VIEW_IMAGES` = 2 image blocks (`image/jpeg`, `image/png`, `image/webp`, `image/gif` up to
`VIEW_MAX_BYTES` = 5 MiB; default: the look's first two images). Any other file, or one over the cap, is listed as its name, media type
and size. The legend: the look's time, files and sensors; its pose with doubt; what its annotations say (each thing with its estimate,
re-annotations marked); and the believed things inside its cones that it did not annotate ("occlusion unknown"). `detail=true` adds
`{look, time, files: [{name, evidence, media_type, bytes, shown}], pose, views, annotations, in_cone}`. Over MCP: a TextContent, then
ImageContent blocks, and no `structuredContent`.

**`recall`'s new forms** (the form order becomes `id`, `brief`, `route`, `self`, `distance`, `looks`, `changes_since`, `stale`,
`coverage`, `near`, `what`, `in`; `as_of`, `known_at`, `limit` go with every form):

| Form | Schema | Answer |
| --- | --- | --- |
| `distance` | array of 2 strings (handles or names) | at `as_of`: centre to centre, and box to box when both have a size, each with its doubt; 3D when both have a height, else horizontal (and it says so); when each was last seen. Different frames, or a thing unplaced: unknown, with what would settle it. `detail`: `{form, a, b, frame, centre_m, centre_sigma_m, box_m, box_sigma_m, horizontal, last_seen}` |
| `looks` | object `{near?: string (a thing) or object ({x, y, z?, frame?} or {lat, lon, alt?}), radius_m?, since?, until?}`, at least one key | without `near`: the looks in [`since`, `until`], newest first. With `near`: the looks whose cones held the target (any point within `radius_m` of it; default the thing's 95% radius, 0 for a point), and for a thing every look that annotated it, newest first, each with its time, files, sensors and distance from the body; then the target's state at `as_of` (below). `detail`: `{form, target, state, looks: [{id, time, files, sensors, distance_m, how: "cone" or "annotated" or "time"}]}` |

**The three states** of a point at `as_of`: **clear** when it lies inside a `free` corridor of the latest look at or before `as_of`
and no believed thing's 95% shell holds it; **no recorded thing** when some look at or before `as_of` held it in a cone, nothing
believed holds it, and it is not clear (occlusion unknown: the answer lists the looks to open); **unknown** when no look's cone ever
held it. A point a believed thing's shell holds answers with that thing instead.

**`forget`** is as today; `observation` withdraws everything that run said (a look's annotations, never its files).

**New error codes:** `unknown_look`, `unknown_sensor`. `old_place` also covers a schema-2 place ("made before 19 October 2026: open it
with loci at commit 6832db6"); `place.json` moves to schema 3 and the ledger to schema 2 (a `looks` table and a `look` column on
claims). Over MCP the tools are always the same four, `remember`, `recall`, `view`, `forget`, with or without `--files`.

---

## 4. Budgets, honestly

On SpatiotemporalBench (sol high, 25k), one frame adds about 539 tokens of context with no memory. A look with nothing new costs:
- a call wrapper of 58-91 tokens;
- arguments of about 60 tokens (a file name, a short or relative pose);
- a one-line reply of about 25 tokens;
- a little reasoning.

That is roughly 170-200 tokens, or about 1.3x `none`, before any annotation. Round 1's V0 ran at 1.37x and V1 at 1.93x.

| What | Target | Kill (stage 1) |
| --- | --- | --- |
| Context added a look, against `none` | ≤ 1.35x | — (diagnostic) |
| Compactions a case, against `none` | ≤ 1.5x | > 1.6x |
| Typical `remember` reply | one line, ≤ 3 cone items | — |
| Fixed footprint (tool definitions and core) | ≤ 2.5k tokens (today about 11k characters of definitions plus a 1.5k-character core: 4-5k tokens) | — |
| Images | only on `view`; ≤ 2 a call | — |

**Break-even** (TROUBLESHOOT-ROUND-2.md §1.4): an arm that compacts r times as often as `none` loses evidence on about (r − 1) times as
many questions. It pays only if the answers it recovers approach in-context quality. That is what the second look is for. Stage 1
measures both, and keeps the design only if the recovery outweighs the cost.

---

## 5. The map explorer, for people

**What it is.** `loci explore PLACE [--port 8765]` starts a local, read-only web server and opens the agent's mental map in the
browser. Everything it shows comes from the ledger, the annotations and the beliefs; it adds nothing and writes nothing. It can run
beside a live `loci serve` on the same place, so a person can watch the map grow while the agent works. The agent never needs it.

**What a person sees and does:**

| Part | Shows and does |
| --- | --- |
| **The 3D view** | The world frame: the origin, the axes, and a ground grid scaled to the scene (0.1, 1 or 10 m). Things are boxes (size and yaw) at their believed places, coloured by kind and labelled by handle, with doubt as a translucent shell at the 95% radius; a mobile thing has a velocity arrow. The robot's track is a line, with the body's footprint at the selected time. Each look is a small camera frustum at its sensor's pose (body pose with the mount, the field of view, the range). Stated free space is a translucent corridor. Orbit, pan and zoom; fly with WASD and the mouse; click to select. |
| **The timeline** | A world-time slider over the whole record, with a tick at each look, and play or pause. At time t the map shows the beliefs as of t: places then, the track up to t, the looks up to t. A second control, "as believed at" (knowledge time, latest by default), shows what the agent believed at an earlier moment, so a person sees what later annotations changed. |
| **A look** | Click a frustum or a tick: the look's files as stored (images inline; other files as links with type and size), its time, the pose with its doubt, the sensor and mount, and every annotation that cites it, re-annotations and forgotten ones marked. **View from this look** moves the 3D camera to that sensor's pose and field of view, with the frame beside the view. An optional overlay puts the frame behind the boxes at the same projection, in the browser only; the stored file is unchanged. A box where nothing is, or a thing with no box, shows a wrong or missing annotation at a glance. |
| **A thing** | Click a box: handle, kind, names, attributes, description, state and its history, dynamics, fused place with doubt, size and yaw; every sighting (time, look, the estimate and its own doubt); every annotation about it, superseded and forgotten ones included; identity links (`same`, `different`, duplicate hints). **Show sightings** draws each sighting's estimate as a point with its doubt, so a smeared or doubled thing is visible. |
| **Search and filters** | The same search as `recall(what=)`, nearest words on a miss. Filters by kind, by dynamics, by doubt above a threshold, and by "last seen before". Layer switches: things, doubt, track, looks, free space, never-covered space, labels, grid. |
| **Live** | While the agent runs, the page asks for new looks every few seconds and, with "live" on, follows the latest time. |

**How it is built:**
- **Server:** the standard library's `http.server` (a threading server), in `explore.py`, bound to 127.0.0.1 only. It opens the place
  read-only (SQLite `mode=ro`) and derives beliefs per request, cached by (`as_of`, `known_at`, record count).
- **JSON API**, all read-only:

  | Endpoint | Returns |
  | --- | --- |
  | `GET /api/summary` | the place, the time span, counts, the latest record time (for live polling), the frames and the `wgs84` fit |
  | `GET /api/scene?as_of=…&known_at=…` | things (handle, kind, name, centre, size, yaw, `sigma_m`, dynamics, velocity, state, last seen); the track up to `as_of`, at most 2,000 poses; the looks up to `as_of` (id, time, sensor poses, fields of view, ranges); free corridors near `as_of` |
  | `GET /api/looks?since=…&until=…&limit=…&after=…` | the timeline, paged |
  | `GET /api/look/<id>` | its files (hash, media type, size, url), pose, sensors and mounts, and the annotations that cite it |
  | `GET /api/thing/<handle>?known_at=…` | its whole history |
  | `GET /api/file/<sha256>` | the stored bytes, with their media type, unaltered |
  | `GET /api/search?what=…` | `recall(what=)`'s answer, with the nearest words |

- **The scene JSON (exact; written before the lanes start).** Times are ISO 8601 UTC to the millisecond; positions are metres in
  `frame`; angles degrees by §2.1; `null` where a value is unknown; no `NaN` or `Infinity`. `as_of` and `known_at` are optional query
  parameters (ISO, or Unix seconds for `as_of`; `known_at` a record time); an error is `{"error", "message", "where", "allowed"}` with
  HTTP 400 (a bad parameter) or 404 (no such look, thing or file).

  ```
  GET /api/summary -> {"place": "<folder name>", "loci": "<version>", "span": {"first": T, "last": T} | null,
    "counts": {"looks", "things", "claims", "files"}, "recorded": "<latest record time>", "tip": [runs, evidence, claims],
    "frames": ["map", ...], "join": {"lat0", "lon0", "alt0", "rotation_deg", "sigma_deg", "offset": [x, y], "links"} | null,
    "body": FOOTPRINT | null, "sensors": {name: {"hfov_deg", "vfov_deg", "range_m", "mount": MOUNT}}}

  GET /api/scene -> {"as_of": T, "known_at": "<record time>" | null, "frame": "map",
    "bounds": {"min": [x, y, z], "max": [x, y, z]}, "grid_m": 0.1 | 1 | 10,
    "things": [{"handle", "kind", "name", "dynamics", "frame", "centre": [x, y, z], "z_known", "size": {"w","d","h"} | {"r","h"} | null,
                "yaw_deg", "yaw_sigma_deg", "sigma_m", "within_m", "p_present", "state", "last_seen": T, "estimates",
                "velocity": {"vx", "vy", "speed_mps", "heading_deg"} | null}],
    "track": [{"look", "t": T, "x", "y", "z", "yaw_deg", "pitch_deg", "roll_deg", "sigma_m"}], "track_total": n,
    "looks": [{"id", "t": T, "files": ["k12.jpg"], "frame", "body": {"x","y","z","yaw_deg","pitch_deg","roll_deg","sigma_m"} | null,
               "views": [{"sensor", "apex": [x, y, z], "yaw_deg", "pitch_deg", "roll_deg", "hfov_deg", "vfov_deg", "range_m"}]}],
    "looks_total": n,
    "free": [{"look", "t": T, "start": [x, y, z], "yaw_deg", "length_m", "width_m"}],
    "coverage": {"cell_m", "origin": [x0, y0], "cols", "rows", "covered": "<base64 bitmask, row-major from origin, bit set when a
                 cone at or before as_of holds the cell's centre at z = 0 or at the sensor's height>"}}
  ```

  - `frame` is `map`. Things in another frame (a view frame, an unjoined `wgs84`) are listed with their own `frame`; the page draws
    only `map`'s and lists the rest as unplaced.
  - `things` are the beliefs at `as_of` as known at `known_at`, one per canonical handle, present or not (`p_present` says).
  - `track` and `looks` run up to `as_of` in world-time order, thinned evenly to at most 2,000 each with the first and the latest kept;
    `track_total` and `looks_total` give the counts before thinning.
  - `free` holds the corridors of the latest look at or before `as_of` (the only free space that counts as clear then, §3.1).
  - `coverage` has at most 256 columns and 256 rows over `bounds`; `grid_m` is 0.1, 1 or 10, whichever gives 10 to 100 lines across.

  `/api/looks` returns `{"looks": [{"id", "t", "files", "annotations"}], "next": "<after>" | null}`; `/api/look/<id>` returns
  `{"id", "t", "recorded_at", "files": [{"name", "evidence", "sha256", "media_type", "bytes", "url"}], "pose" (as stated and as
  resolved), "views", "mounts", "annotations": [{"claim", "subject", "attribute", "value", "uncertainty", "recorded_at", "run",
  "state": "in force" | "superseded" | "forgotten"}]}`; `/api/thing/<handle>` returns the thing's identity (aliases, `same`,
  `different`, hints), kind, names, attributes, description, state history, dynamics, fused place, box, every sighting
  (`{"look", "t", "estimate": [x, y, z], "sigma_m"}`) and every annotation about it with its state.

- **Page:** static files shipped in the package (`src/loci/explorer/index.html`, `app.js`, `style.css`), with no build step. three.js
  and its OrbitControls load from a pinned CDN version (`three@0.160.0` on jsdelivr) through an import map. Each JavaScript file stays
  under 500 lines, like the Python modules.
- **Rules kept:** the standard library at module level (the page is static data to Python); read-only; no processing of sensor data,
  with images shown as stored and the overlay a display in the browser.

**Free checks:**
- **API tests on a small place:** the scene before and after a move puts the thing at each place; `known_at` hides later annotations;
  a forgotten annotation shows as forgotten; a file comes back byte for byte.
- **A synthetic world's place in the browser pane** (`e2e/test_worlds.py`'s worlds have ground truth):
  - things sit where the world put them, within their doubt;
  - the time slider moves a moved thing;
  - clicking a look shows its frame;
  - "view from this look" lines the boxes up with the frame.
  Screenshots go in the build's FINDINGS entry.
- **A real run's place** (a copy) opens and stays responsive at about 1,000 looks.

**Images and hosts** (the agent's `view`): on Claude a 640 x 480 image is about 414 tokens, resent with every request until a compaction
(levers-hosts), so `view` returns at most 2 files a call. Claude Code shows MCP image content (documented). Codex passes it when
`structuredContent` is absent (read in source, never run): stage 1's smoke checks it.

---

## 6. The same design on every robot

| Robot | Body and pose | Sensors | Scale | Footprint |
| --- | --- | --- | --- | --- |
| Vacuum | base on the floor, z = 0; yaw from wheel odometry | one front camera, mounted | cm to m | `{r: 0.18}` |
| Drone | starts at take-off; lat/lon and compass when it has them | a gimbal camera; pitch per look as a mount override | m to tens of m | `{r: 0.5}`; never-covered sky is unknown |
| Car | starts at the first pose; lat/lon usual | several named cameras, each mounted | m | `{w: 4.5, d: 1.8, h: 1.5}` |
| Arm | the base, fixed: `"pose": "same"` | a wrist camera; its pose per look as a mount override | mm to cm | the tool point's radius; a full-link sweep is out of scope |
| Fixed camera | one pose | one camera | any | — |

Nothing in loci names a setting; the agent chooses the words, the poses and the doubts.

---

## 7. Stages, arms and the decisive experiment

**Relation to round 2.** This design supersedes round 2's stack S (TROUBLESHOOT-ROUND-2.md). Its two levers, a second look and lean writes,
are stage 1 here. Round 2's regime (sol high at 25k), its development cases, its speed-ups and its process rules carry over. Round 2 does
not run separately.

**The glue changes nothing any arm sees.** Each frame is written to the files folder under the label its header already shows (`k12.jpg`
for `[k12 …]`). The packets stay byte for byte the reference's. Only arms with a tool can open the folder. SpatiotemporalBench needs round 2's
frames feed; the field and VSI glue already write frames.

**The arms** (`tape` joins them, and AGENTS.md's arms rule changes on build: §11):
- `none`;
- `context` (no loss; reused where it already exists);
- `tape`: a small server with two tools, `frames` (frames by label or time range, as stored) and `notes` (append to and read one text
  file). This is the fair "frames on disk plus notes" baseline (VISION §8);
- `loci`.

**Stage 1** builds the ledger, the poses and setup, `free` and the three states, the `looks` index, `view` of a look's files, `distance`,
lean replies, the core text and `loci explore`. That is enough to answer "find the frame, look again", and for a person to see the map
the agent built on every run. The explorer is how to read stage 1's runs, beside the numbers.
- **Free checks first:** the units; e2e; a scripted agent answering every SpatiotemporalBench and VSI question family through the
  `looks` index and `view`; a replay of round 1's calls into the new write path, which must show no refusal it should not.
- **Smoke:** 2 cases on sol, which must show a stored frame reaching the model through `view`.
- **The decisive experiment:** round 2's 19 development cases, sol high at 25k, arms `tape` and `loci`, paired with the existing `none`,
  V0 and `context`. About 4-6 Codex quota points and about 2 hours.
  - **Primary measure:** the fixed lost-evidence set.
  - **Guard:** all memory questions.
  - **Process rules:** compactions ≤ 1.5x `none` (kill above 1.6x); a second look before at least 30% of the answers whose evidence the
    arm lost; refusals within 2 points of V0.
  - **Kill:** if `loci` does not beat `tape` on the fixed set (point estimate) at no more cost, the annotation layer does not earn its
    keep at this scale. The ledger and the second look stay, and the claims layer shrinks to identity, absences and notes before stage 2.
- **Confirmation:** about 30 fresh cases chosen by a `none` screen, as round 2 planned, only if stage 1 passes.
- **Result (built and run 19 October; FINDINGS):** the kill rule fired. On the fixed set `tape` +0.736 and `loci` +0.654 against `none`
  +0.459 (`loci` - `tape` -0.082 [-0.183, +0.019]); `loci` cost 4.84M input tokens a case against `tape`'s 2.42M and compacted 1.98x
  `none` (`tape` 1.26x). A second look recovers in-context quality (+0.61-0.63 after it, +0.66 in context); both arms beat `none` on all
  memory questions. So the ledger and `view` stay; the claims layer shrinks to identity, absences and notes, or the loop writes the look,
  before stage 2 (Dan's choice). The confirmation does not run.

**Stage 2** builds `path` and `closest`, and draws paths and near misses in the explorer. Its question families come into the synthetic
worlds first, scripted and free:
- what a line crosses at a time;
- the distance between two things at a time;
- the closest approach over a window;
- the clearance of a commanded path;
- what a pose would see.

A scripted agent must answer each through loci before any paid run. Then the same paid arms run on those families.

---

## 8. The build

| Module | Owns | Note |
| --- | --- | --- |
| `looks.py` (new) | a look: files by content, sensors, mounts, setup, the first-look origin, poses relative to looks, frame joins | split out of `observation.py` (446 lines today) |
| `annotate.py` (new) | validation and canonical rewrites of `seen`, `free`, `not_seen`, identity and notes | the rest of `observation.py` |
| `geometry.py` (new) | rotations (Z-Y-X), level body axes, cones, boxes, segments and sweeps, distances with doubt (sampling the doubt) | stage 1: cones and distances; stage 2: sweeps |
| `scene.py` (new) | the map at a time, as JSON: boxes and shells, the track, looks with their sensor poses, free space, coverage | used by `explore.py`; stage 2's measures read it too |
| `measure.py` (new) | `distance`, `looks` (stage 1); `path`, `closest` (stage 2) | keeps `questions.py` under 500 lines |
| `explore.py` (new) | `loci explore PLACE`: the read-only HTTP server and JSON API of §5 | standard library (`http.server`, `sqlite3` read-only) |
| `explorer/` (new, static) | `index.html`, `app.js`, `style.css`: the 3D page (three.js from a pinned CDN) | each file under 500 lines; no build step |
| `placement.py` (423 lines) | fusion with yaw, and one estimate per (look, thing) | split if it passes 500 |
| `server.py`, `contract.py` | four tools, lean definitions (round 1's V2), the core text | |

**Lanes** (Sonnet 5.5 xhigh, worktrees, cut from one commit, all at once):
- **A:** looks, setup, poses and the write path;
- **B:** `looks`, `distance`, coverage and the three states;
- **C:** `view` of stored files, lean replies, the core and the definitions;
- **D:** the glue: frames named by their labels, SpatiotemporalBench's frames feed, the `tape` arm, and the callers of `attach`
  (`field_scripted_loci.py:271`, `field_scripted_blind.py:85`, `field_grade.py:68`) and the e2e world agent's `self`;
- **E:** the explorer: `scene.py`, `explore.py`, the page, the `loci explore` command, its API tests, and its check in the browser
  pane on a synthetic world's place. It builds against lane A's look and pose schema, written down before the lanes start. It merges
  A's branch before its last checks.

**Before the lanes start,** the integrator writes the exact `remember` schema (`setup`, `files`, `sensor`, `pose`, `mounts`, `seen`,
`free`, `not_seen`, `look`) and the scene JSON into this document's §3 and §5. That is every lane's shared contract. Nothing else
crosses lanes.

**The interface the lanes share** (committed before they start, in the commit every lane is cut from):
- `geometry.py`: the conventions of §2.1 as code (`rotation`, `attitude`, `level`, `compose`, `Cone.contains`) and `Box`; lane B adds
  boxes, distances with doubt and coverage helpers.
- `looks.py`: the data shapes `BodyPose`, `Mount`, `Sensor`, `Setup`, `View`, `Corridor`, `LookFile`, `Look`, `Join` and the `Looks`
  reader (`all`, `get`, `latest`, `citing`, `setup`, `join`); lane A fills it in. Lane A adds `Beliefs.looks` (a `Looks`),
  `Beliefs.box(handle) -> Box | None`, and `Claim.look` (the look a claim cites; None for `setup` and retractions).
- `replies.Remembered`: what one `remember` wrote. Lane A builds it in `Memory.remember` and calls
  `questions.remembered(beliefs, remembered) -> (text, data)`; lane C owns that function and the reply's wording (lane A writes a
  plain stand-in that lane C replaces).
- `Memory.view(arguments) -> Reply` (lane C), with `Reply.images`: a tuple of `(media_type, bytes)`, empty for every other tool.

**Who owns what** (a lane edits only its own files; a test file belongs to the lane whose code it tests):

| Lane | Files |
| --- | --- |
| A | `looks.py`, `annotate.py` (new), `observation.py`, `canonical.py`, `claims.py`, `ledger.py`, `evidence.py`, `memory.py` (except `view`), `placement.py`, `derive.py`, `identities.py`, `persistence.py`, `history.py`, `space.py`; in `contract.py` the `remember` schema, the write errors and the removal of `attach`; `cli.py`'s `attach` removal; `e2e/test_worlds.py`'s frame assertions; the replay of round 1's calls |
| B | `measure.py` (new), `geometry.py` (additions), `questions.py`'s dispatch and `asking.py`'s form order; in `contract.py` the `recall` schema's `distance` and `looks` |
| C | `view.py` (new), `Memory.view`, `Reply.images`, `server.py`, `replies.py`, `brief.py`, `words.py` (new, from `r1/words`), `questions.remembered` and the `what` miss; in `contract.py` the `view` schema, every tool description (lean, from `r1/lean-fix`), the core text and `tools()`; `reference.py` |
| D | `benchmarks/` (the frames feed, the SPECs, the `tape` server and arm, the callers of `attach`, the scripted checks through `looks` and `view`); `e2e/` except `test_worlds.py`'s frame assertions |
| E | `scene.py`, `explore.py`, `explorer/` (new); `cli.py`'s `explore` command; their tests; the browser check |

The integrator resolves the overlaps in `contract.py`, `memory.py`, `questions.py` and `cli.py` when merging, regenerates
`docs/reference.md`, and owns the documents.

The integrator merges them and runs every free check. One Opus review of the whole build follows, then one repair pass, then the smoke.
Stage 2 is a second build with the same shape.

**Old places:** `place.json` moves to schema 3. A schema-2 place is refused with `old_place`, naming the commit that opens it, as the 18
October precedent did. `attach` is removed, not aliased (AGENTS.md).

---

## 9. Not in this design, and why

- **A separate annotator agent:** Dan chose one agent for now. Annotations are attributed by producer, so one can be added later.
- **Any processing of sensor data** (depth, detection, segmentation, SLAM, reconstruction, embeddings): these are separate tools, whose
  results reach loci only as the agent's annotations or stated poses.
- **Inferring clearance or absence from a camera's cone:** silence is not a look (STORE §12, 17 October). Look-based "gone" verdicts had a
  precision of 0.00-0.24.
- **Physics, robot dynamics, a full arm's link sweep:** these belong to the robot's own planner or simulator.
- **Photoreal views:** these are pixel processing.
- **Renders of the map for the agent:** Dan, 19 October: the agent need not use the map. It gets numbers from `recall` and stored
  files from `view`; the 3D map is for people, in the explorer.
- **A Rerun export:** the explorer covers what a person needs, with no extra install.
- **The loop writing the look itself:** the next decision if stage 1's budgets fail.

---

## 10. Risks

| Risk | What would show it | Fallback |
| --- | --- | --- |
| One call per dump still costs more than it recovers | compactions above 1.6x `none`; `loci` at or below `tape` | the loop writes the look and the agent annotates only what is new; or several dumps a call |
| The agent never takes a second look | few `view` calls before answers whose evidence was lost | a nearer trigger: `recall`'s "no recorded thing" answers name the looks to open |
| Dead-reckoned poses drift, so the map smears | fixed things move between visits | corrections relative to a recognised look; poses from the loop when the robot has them |
| The map looks surer than it is | an action taken on "no recorded thing"; a person reading a box as fact | three states everywhere; never "clear" without `free`; the explorer always draws doubt, and never-covered space by default |
| The explorer needs the network for three.js, or slows on long runs | the page fails offline; it stalls at thousands of looks | vendor the pinned three.js file into the package; a paged timeline, a downsampled track, and beliefs cached per time |
| Duplicates of one thing | more things than the truth | cone items in replies; duplicate hints; `same` |
| Codex drops image content | no image reaches the model in the smoke | `view` returns paths, and the agent's harness opens them where it can; else a host gap, reported |
| A tape with notes is as good as loci | stage 1's kill rule fires | the annotation layer shrinks; the ledger, the second look and the geometry stay |

---

## 11. Decisions

**Recorded on build** (STORE §12):

| Question | Decision | Rule that decided it |
| --- | --- | --- |
| What is the record? | Looks (sensor files with time, sensors and pose), immutable, plus annotations that cite them | future-proof: a better model re-reads every look |
| Who writes a look? | The agent, in the call that annotates it | simple: one writer, one call per dump |
| Does loci read pixels? | Never; it returns files as stored | Dan, 19 October; VISION §2 |
| Where is the origin? | The robot's body at the first look, z = 0 at its base; sensors mounted on the body | simple: one frame for every robot (Dan: "the robot at 0,0,0") |
| What is "clear"? | Only space the agent stated `free`; otherwise "no recorded thing" or "unknown" | future-proof and safe: silence is not a look |
| What does the agent write each dump? | Files and pose; what it judges worth remembering; changes | Dan's rule; round 1's measured costs |
| What is the map? | Derived on demand, three states, two clocks; numbers for the agent, the 3D explorer for people | elegant: one belief layer, two readers |

| How does a person see the map? | `loci explore PLACE`: a read-only 3D page in the browser, built from the ledger, annotations and beliefs, at any world time and any knowledge time | Dan, 19 October: "I want to explore the 3d mental map the agent is creating"; simple: the standard library serves it, the page needs no build |
| Does the agent get renders? | No: numbers from `recall`, stored files from `view`. *Revised 7 November 2026: on request, `view map=true` draws the beliefs (§3.1 note)* | Dan: "we don't need the agent to use it"; no measured gain from rendered maps; images cost context |

**Decided by delegation** (Dan, 19 October: "use your best judgement"):

| Question | Decision | Why |
| --- | --- | --- |
| Which way does yaw turn? | Anticlockwise: 90 is left | the robotics convention (ROS REP 103) and today's `heading_deg`, so agents and robot software agree with no conversion |
| Does a compass at the first look align +x with north? | No. +x is always the first facing; north is fitted from compass readings | one rule for every robot; a frame that never re-anchors when a compass appears mid-run; north still answers queries once fitted |
| Does `tape` join the arms? | Yes: `tape` (frames plus notes) joins `none`, `context` and `loci`, and AGENTS.md's arms rule changes on build | the fair "frames on disk plus notes" baseline (VISION §8); without it, a loci gain could be the frames alone |

---

## 12. The review, the repair and Dan's answers (19 October)

**After the repair, Dan answered:** use best judgement on the three choices (§11); the map is for him to explore in the browser, and
the agent need not use it. So `loci explore` (§5) joined stage 1, the agent-facing renderer was dropped, and "Start here" was added for
the build session. This revision was not reviewed again; the build's one Opus review covers it.

One independent Opus 5.5 xhigh review of the first draft found three blocking problems and seven others. One repair pass made these
changes:

| Finding | Severity | Change |
| --- | --- | --- |
| The budgets could not hold; "each instance, small things too" and `confirm` brought back round 1's cost and overrode "what the agent thinks is important" | blocking | per-dump: files, pose, what the agent judges worth remembering, changes; `confirm` dropped; one-line replies; honest ~1.3x with the break-even condition (§4) |
| A cone without range or occlusion would call an unseen room "clear", and an expected list would revive cone-based absence | blocking | three states; "clear" only from the agent's `free`; cone items labelled "occlusion unknown"; no inferred absence (§2.4, §2.5) |
| The camera's pose stood in for the robot; there were no mounts, so cars, gimbals and arms were undefined; relative axes were unspecified | blocking | body pose at the origin, sensors with mounts, per-look overrides, level body axes (§2.1) |
| Pitch's sign was the opposite of REP 103's; the rotation order was not given; one angle doubt | should fix | pitch defined as REP 103's negative, Z-Y-X order, a doubt per angle, two of Dan's choices named (§2.1, §11) |
| Re-annotation fused as an independent estimate; "later supersedes" was ambiguous | should fix | one estimate per (look, thing); beliefs order by world time (§2.3) |
| Corrections did not propagate; no join for restarts; the lat/lon fit was wrong | should fix | poses relative to looks; one join mechanism; one look with a compass fixes `wgs84` (§2.1) |
| Undefined shapes, `at` reused for time, ids that read as names, yaw fused naively | should fix | field and form tables, `as_of`, `r-…` ids, yaw modulo 180, merged forms (§3) |
| Two images by default; "640 x 480" against "never decoded"; non-image files | should fix | files by default, renders on request, non-images as path and size (§3, §5) |
| Overstated sources; no decisive experiment; `tape` without notes; glue changing packets; missing `attach` callers | should fix | sources restated; stage 1 with a kill rule; `tape` with notes; frames named by labels; lane D lists the callers (§0, §7, §8) |
| Module sizes, the footprint baseline, an optional extra, a fixed grid, the old-place precedent | minor | splits planned; footprint measured; a standard-library PNG; a scaled grid; `old_place` (§4, §5, §8) |
