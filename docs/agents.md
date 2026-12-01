# Using loci

For an agent with loci attached as an MCP server. Terse contracts, no narrative. Every field, limit and error is generated
in [reference.md](reference.md) (`loci describe --markdown`); the design is [LEDGER-AND-MENTAL-MAP.md](../LEDGER-AND-MENTAL-MAP.md)
(§3.1 is the exact contract) and the older belief rules are [BUILD-PLAN.md](../BUILD-PLAN.md) §2.

loci is your long-term memory of what your robot senses. It outlasts your context.

**Two roles (stage 1b).** When your robot's loop records every sensor dump into loci itself (its files, time and pose, through its own
`loci serve PLACE --files DIR --producer loop`), your server is `loci serve PLACE --recorded`: its `remember` annotates a look you name
(`look` is required: a frame label such as `k12`, a file name or an `r-` id) and refuses the recording fields (`files`, `sensor`, `time`,
`setup`, `mounts`, `pose`, `context`: the loop's); `recall` and `view` are the same; `forget` withdraws only your own annotations (never the loop's
`pose`, `mounts`, `setup` or `context`, nor another server's claims) and says how many it `kept`; the remember reply starts with the look's name and
names no things in the cones. Call
remember when a look shows something new or changed worth remembering, not every look. Everything below describes the default role, in
which you write the looks yourself; in the recorded role the annotation fields and their rules are the same.
- **You** perceive, judge what a thing is and whether it is the one you saw before, decide what matters to your task, estimate
  where things are and where the robot is, and plan.
- **loci** keeps every sensor file you give it byte for byte (a **look**: the files, their time, the robot's pose), keeps every
  judgement you write about a look, fuses your estimates into beliefs with honest doubt, and answers what, where, how far, which
  looks covered a place, what changed and what to recheck. `view` gives a look's files back so you can look again.
- loci never reads sensor data, plans or acts. What you do not tell it, it does not know. It never calls a place clear unless you
  said so (`free`).

## When

- **remember** once after each sensor dump: its files and the robot's pose, then only what you judge worth remembering: new
  things, things that moved or changed. Unchanged things need nothing: the files keep them. Say what you looked for and did not
  find (absences are evidence) and which way is clear (`free`). Once, give `setup`: the body and the sensors.
- **recall** before acting on anything out of view, when your context was summarized or lost, after a long gap, and when unsure.
  `brief=true` first: it re-orients you.
- **view** a look when detail or precision matters: you see its files as they were stored, then `remember` with `look` to judge
  it again. `view` with `map=true` draws your map (from above and two sides) when you need to see where things lie around you or
  beyond your view.
- **forget** what you now believe was wrong.

## Install and serve

One line per host (`contract.INSTALL`; the same two lines are in the README). `loci serve PLACE` creates PLACE when it is missing.

```
loci serve PLACE [--files DIR] [--model M] [--producer P]
```

`--files DIR` is the folder `remember`'s `files` read, and the only one: a path outside it is refused (`outside_files`). The four
tools, `remember`, `recall`, `view` and `forget`, are the same with or without `--files`; without it a call that names a file is
refused at that file (`no_files_folder`).

`loci describe --hooks [SERVER]` prints the optional compaction hooks as JSON, for Claude Code's settings (or `--settings FILE`) or Codex's
`~/.codex/hooks.json` (trust them in `/hooks`; `--dangerously-bypass-hook-trust` for an unattended run). SERVER is what the host calls
loci, `loci` by default. They are `mcp_tool` hooks on that server, so they act only in a session with it attached, and they call `hook`,
a tool `tools/list` never sends. After a compaction the brief goes into the context. Before one, Claude Code's summary is told what to
leave to the memory; Codex's `PreCompact` cannot shape the summary, so on Codex only the brief carries.

## remember

One call, one run, all or nothing. Everything is validated before anything is written.

- **A call without `look` is a new look** (its run id `r-…` is the look's id). It holds at least one of `files`, `pose`, `setup`,
  `seen`, `free`, `not_seen`, `same`, `different`, `note`, `region` (`empty_observation` otherwise). A call that holds only
  `setup` is a declaration, not a look.
- **A call with `look`** annotates that earlier look again (`look`: its `r-` id, or a file name a reply printed, `k12.jpg`). It
  holds at least one of `pose`, `mounts`, `seen`, `free`, `not_seen`, `still`, `same`, `different`, `note`, `region`, and never `files`,
  `sensor` or `time`: its claims carry that look's time. A `pose` or `mounts` with `look` corrects that look.

| Field | What | Example |
| --- | --- | --- |
| `files` | 1-8 paths in the files folder, or `e-` ids of files the place holds; copied by content, 64 MiB each. A name without its extension, or the header's label (`k12`), is read as the one file with that stem | `["k12.jpg"]` |
| `sensor` | which sensor made the files: one name, or `{name: [files]}` for several; omitted: the one sensor `setup` names | `"front"` |
| `time` | when the robot sensed it: ISO 8601 (a time with no zone is read as UTC) or Unix seconds; omitted: the record's own clock (the latest stated time plus the real time since), and the reply says `Time stamped …` | `"2026-12-14T09:40:05Z"` |
| `pose` | the robot's body: as the robot reports it (copy x, y, z and the heading as `yaw_deg`, on every look, the first too), else estimated from where it started (omit the first look's: the origin); absolute, geo, relative or `"same"` (below) | `{"x": 1.2, "y": 0.4, "yaw_deg": 90, "sigma_m": 0.1}` |
| `mounts` | this look's override of a sensor's mount, key by key (a gimbal, a wrist) | `{"gimbal": {"pitch_deg": -60}}` |
| `setup` | `{body: {r} or {w, d, h?}, sensors: {name: {hfov_deg, vfov_deg?, range_m?, mount?}}}`: stated once; stating it again replaces the body and each sensor it names | below |
| `seen[]` | things you judge worth remembering, one item per thing (at most 50; a thing at most once) | below |
| `free[]` | level corridors you judge clear at this look: `{ahead_m, width_m, bearing_deg?}` (bearing left positive from the body's facing) | `{"ahead_m": 0.7, "width_m": 0.5}` |
| `not_seen[]` | where you looked and did not find: `{id}`, `{in, kinds?}` or `{near, radius_m, kinds?}` | `{"in": "kitchen", "kinds": ["cat"]}` |
| `still` | only with `look`: everything in view within `within_m` matched your memory, at that look or over the looks from `from` through it (at most 50) | `{"within_m": 6, "from": "k12"}` |
| `same`, `different` | pairs of handles that are one thing, or are not | `[["mug-1a2b", "mug-9f00"]]` |
| `region` | the space the robot is in: a handle or a name | `"kitchen"` |
| `note` | your goal, plan and open questions, when they change; `recall {brief: true}` quotes the note written last, up to 600 characters | `"kitchen checked. next: bedroom"` |
| `context` | `"began"`: your context began anew (a session start or a summary) before this look; the loop says it after each restart, never loci. Kept as a `loci.context` claim on `self` whose record time marks where your new context began; alone it makes no look; it cannot go with `look` (`invalid_field`); the recorded role refuses it (`unknown_field`: the loop's). A host that knows its agent's context restarted (a compaction hook) can write it alone: `echo '{"context":"began"}' | loci remember PLACE - --producer host` | `"began"` |
| `look` | an earlier look to annotate again (above): its `r-` id, a file name it holds, or that name's stem | `"r-1m58893fypt5kwbv9"` |

A `seen` item: `id` (`"new"` with a `kind`, or a handle or name loci gave), `kind`, `name`, `dynamics`, `description`, `attributes`,
`at`, `size_m` (`{r}` or any of `{w, d, h}`, with an optional `sigma_m`), `yaw_deg` (which way its w side points, anticlockwise from
the robot's facing at this look) and `yaw_sigma_deg`, `in`, `on`, `connects[]`, `blocks[]`, `state`, `confidence` (0-1).

```json
remember {"files": ["k0.jpg"], "setup": {"body": {"r": 0.18, "h": 0.1},
          "sensors": {"front": {"hfov_deg": 90, "vfov_deg": 67, "range_m": 6, "mount": {"x": 0.15, "z": 0.08, "pitch_deg": -10}}}},
          "seen": [{"id": "new", "kind": "sofa", "at": {"ahead_m": 3.0, "left_m": 0.5, "sigma_m": 0.3}, "size_m": {"w": 2, "d": 0.9, "h": 0.8}}]}
remember {"files": ["k12.jpg"], "pose": {"x": 1.2, "y": 0.4, "yaw_deg": 90, "sigma_m": 0.1, "yaw_sigma_deg": 5},
          "seen": [{"id": "new", "kind": "sock", "attributes": {"colour": "blue"}, "at": {"ahead_m": 0.8, "left_m": -0.2, "sigma_m": 0.1}},
                   {"id": "chair-1a2b", "at": {"ahead_m": 1.5, "left_m": 0.6, "sigma_m": 0.15}}],
          "free": [{"ahead_m": 0.7, "width_m": 0.5}], "not_seen": [{"id": "cat-3c4d"}]}
```

The reply is one line when nothing else applies, and with `detail=true` a second block of JSON (`observation`, `look`, `time`,
`recorded_at`, `files`, `handles`, `created`, `changes`, `hints`, `conflicts`, `in_cone`; `normalized` and `view_frame` when they
apply; `look` is null for a `setup` declaration):

```
k12.jpg. New: seen[0] sock-7e21. chair-1a2b moved 0.9 m. In the cone, not mentioned (occlusion unknown): lamp-4b10.
```

It starts with the look's name: its files (`Re-annotates k12.jpg.` for a look annotated again), or `r-1m58893fypt5kwbv9 (k12.jpg).` when it has
no file or another look holds the name. Then new handles only (with their `seen` index), the changes the call caused, and up to 3 believed things inside the look's
cones that the call did not mention, and `Time stamped …` when the call gave no time. Then, only when they apply: the look note
(below), things made from names, `Normalized:`, a view-frame note (`No pose: …` or `No yaw in pose: …`), `Left without a usable pose: …` (looks a pose
correction left without a pose), hints (once per pair, in the reply of the call that made one of the two) and open conflicts.

- **The look note** (default role, a new look, after a `context: "began"` marker; never before one, never on a re-annotation or in the
  recorded role). The reply's second line names what memory holds in the look's cones that nothing has touched since the marker:
  `Memory here, not seen since your context began: mug-1a2b mug in sink-4f20, seen 2 d ago; keys-2b1c keys "car keys" in bowl-6c7d,
  seen 3 h ago; and 2 more.` Believed things in the look's cones, nearest first, minus any thing a claim of any attribute was recorded
  about at or after the marker, minus any this server already listed since it: at most 3 are named (`handle kind "name" in|on target,
  seen AGE`) and the rest counted, each thing once per context. It says what memory held and when it was last seen, never that the
  thing is still there, never that it is absent, and gives no position or distance: you range what you see. A look that cannot be
  placed (no pose or no sensor stated) says `Memory here: unknown (...)` once per context. `data.memory_here` is `{items: [{id, kind,
  name?, in?, on?, last_seen, age_s}], more}` or `{unknown: "no pose" | "no sensor"}`; absent when the note says nothing. The list is
  the server's session memory, never written: a newer marker starts it again, and a restarted server lists the same things once more.
  The headline's `In the cone, not mentioned` clause (and `data.in_cone`) leaves out what the note names, so each thing is said once.
- **What a `still` held.** The reply has its own line: `Still over 7 looks: chair-1a2b, table-9f2c, shelf-0a1b and 4 more.`, nearest first, at most 3 named. `nothing
  remembered was in view within that range` when nothing was held, `unknown (...)` when no look of the stretch could be placed. If it names a thing you did not mean, answer with
  `not_seen`. `data.still` is `{looks, held (at most 50), count, no_view}`. A thing's own answer gives `still_at`, the last still that restarted it.
- **Handles and names.** A handle is `slug(kind)-<hex>` (`mug-9f0d`), and its hex part holds a letter from a to f, so `bay-0012` is a
  name, not a handle. Every id is casefolded. A handle-shaped id that names nothing is `unknown_thing`; any other unknown name
  in `seen[].id`, `region`, `in`, `on`, `connects`, `blocks` or `not_seen.in` becomes a new thing with that name (listed in
  `created`). A name used twice in one call is one thing. In `not_seen.id`, `same` and `different` an unknown name is
  `unknown_thing`.
- **Names that look like handles.** Words, a dash, then 4 to 6 hex digits (`0-9`, `a-f`, one of them a letter) are a handle's shape:
  `north-face`, `food-court-cafe` and `aisle-00a1` are read as handles, and as none exists they are `unknown_thing`. The error says so,
  and `allowed` ends with the same words with spaces (`north face`), which are a name.
- **Kinds.** `id: "new"` needs a `kind`. A thing made from a name has no kind claim: its kind is its name.
- **Values are stored as said.** Relative positions and poses stay relative, a missing `sigma_m` stays missing, lat/lon stay lat/lon.
  loci resolves them when it answers, so a corrected pose moves every look and position chained to it.
- **One estimate per (look, thing).** Annotating a thing again from the same look (`look`) replaces that look's earlier claim of the
  same attribute in the beliefs; it is never fused as a second estimate. A note, a `not_seen.near` area and a `same`/`different`
  pair add rather than replace. `known_at` keeps the history.

### Where: the robot, its sensors and one world frame

- **The world frame is `map`, the robot's own.** When the robot reports its pose (odometry, GPS, joint angles), copy it on every
  look, the first included: `map` is then the frame it reports in. When it does not, estimate the pose from where it started: omit
  the first look's pose (or give only lat/lon) and that look puts the body at (0, 0, 0), yaw 0, exactly: +x its first facing, +y left,
  +z up, metres. Never mix the two. A later look with no pose has none: its relative positions stay in its own view frame,
  `view-<look id>`.
- **Angles** are degrees: `yaw_deg` anticlockwise from +x seen from above (90 is left); `pitch_deg` above the horizontal, looking up
  positive; `roll_deg` right side down positive; they apply yaw, then pitch, then roll. Each has its own doubt (`yaw_sigma_deg`,
  `pitch_sigma_deg`, `roll_sigma_deg`).
- **A pose** is exactly one of:
  - absolute: `{x, y, z?, frame?, yaw_deg?}` (it may also carry `lat`, `lon`, `alt?`, `compass_deg?`: the look then links `map` and
    `wgs84`);
  - geo: `{lat, lon, alt?, compass_deg?}` (`compass_deg` clockwise from north; `yaw_deg` and `frame` are refused with lat/lon);
  - relative: `{from: a look, ahead_m?, left_m?, up_m?, turn_deg?}`: in the level body frame of the `from` look, `turn_deg`
    anticlockwise; its `sigma_m` and `yaw_sigma_deg` are the doubt this step adds;
  - `"same"`: the previous look's pose, doubt unchanged.
  A pose whose `from` (or `"same"`) chains back to its own look is refused (`invalid_field` at `pose.from` or `pose`).
  `pitch_deg`, `roll_deg` and `sigma_m` go with any form. A pose with a position and no `yaw_deg` (or geo with no compass) places
  the body but not its facing: its relative positions stay in the look's view frame.
- **North.** `map` and `wgs84` are joined by the looks that hold both: the rotation from compass readings, else from two or more
  links spread wider than their doubt. Without a join, lat/lon stays in `wgs84` and is compared with nothing in `map`; with one,
  answers print `map` x/y and lat/lon beside them.
- **A position** (`at`, and `near` in `not_seen`) is exactly one of `{x, y, z?, frame?}` (default `map`), `{lat, lon, alt?}`, or
  `{ahead_m?, left_m?, up_m?}` of the body's base in the level body frame (at least `ahead_m` or `left_m`). `sigma_m` is your 1-sigma
  doubt in metres; without it loci uses 1 m (relative: 1 m plus 10% of the distance). With a range r and a bearing b (left positive),
  write `ahead_m = r cos b`, `left_m = r sin b` yourself. A drone camera looking down 60 degrees still writes "3 m ahead, 15 m
  down": relative axes turn with the yaw only.
- **Sensors.** `setup` states each sensor once: `hfov_deg` (required), `vfov_deg`, `range_m` (how far you judge it sees; omitted:
  unbounded) and its `mount` on the body (`{x, y, z, yaw_deg, pitch_deg, roll_deg}`, from the body's base). `mounts` overrides a
  mount for one look. A sensor's view at a look is a **cone**: it says a place was in a camera's cone, never that it was seen.
- **Frames are names.** Estimates in different frames are never fused or compared. `wgs84` is reserved for lat/lon.
- **Limits.** Every coordinate, offset, size, radius and `sigma_m` is within 10,000,000 m; angles within 3,600,000 degrees either
  way; angle doubts from 0 to 360. A number past a limit is `invalid_field` at its field, and nothing is written.

### Variants loci accepts (`normalized`)

A few slips have one reading, so loci rewrites them into the canonical form before it checks the call, and the reply says what it
did (`Normalized: …`, each kind of rewrite once a session; with `detail=true`, `normalized: [notes]`, every one). The claims hold the canonical form; the call as sent is kept nowhere.
A call already in the canonical form is never touched. `recall`, `view` and `forget` drop a `request_id` and say so the same way.

| You sent | loci stores |
| --- | --- |
| `self` (the old pose field) | `pose`, with `heading_deg` as `yaw_deg` and `heading_sigma_deg` as `yaw_sigma_deg` |
| `evidence` (the old file citations) | `files` |
| a time with no zone (`2026-12-14T09:41:05.3`), anywhere a time is taken | the same time in UTC |
| a file name without its extension, or a header label (`k12`), when exactly one file has that stem | that file's name |
| `pose` or `sensor` sent as JSON text of an object | the object |
| `request_id`, at the top of any tool | dropped |
| `seen`, `not_seen` or `free` as one object, `files` as one string | a list of one |
| `same` or `different` as one pair of two strings | `[[a, b]]` |
| `seen[i].sigma_m` beside an `at` without one | `at.sigma_m` |
| `seen[i].frame` beside an `at` of the `{x, y}` form without a frame | `at.frame` |
| a relative `at` (or `near`) that also names a frame equal to the pose's | the frame dropped; another frame is refused |
| `seen[i].note` | its `description`; joined as `description; note` when it has one, cut at a word boundary to 500 characters ending `…` |
| `seen[i].state` over 80 characters | cut at a word boundary to 80 characters ending `…`; its full text joined to the `description` |
| `not_seen[i].near.radius_m` or `near.kinds` | beside `near`: `not_seen[i].radius_m`, `not_seen[i].kinds` |
| `seen[i].size_m` of `{r, h}` (with its `sigma_m`; no `w` or `d`) | the cylinder's box: `{w: 2r, d: 2r, h}` |
| recall `looks.near.radius_m` | beside `near`: `looks.radius_m`, unless it has one |
| recall `brief=true` beside another form key | `brief` dropped (alone it is the brief) |
| recall `self=true` with `what` or `radius_m`, and no `near` | `near={id: "self"}` with the same `what` and `radius_m` |
| another key on a `seen` item, with a string, number or boolean value | `attributes[key]`, unless `attributes` has that key; a near-miss of a field (`dynamic`), a position key (`x`, `ahead_m`) and a full `attributes` are refused |

Everything else is refused: a size given as `r` beside `w` or `d`, two position forms, an unknown handle, a duplicate in `seen`,
`files` with `look`. A `same` pair that names one thing twice (already joined, or the same handle twice) writes nothing and is
noted `same[0]: already one thing`.

### Dynamics: your call

| `dynamics` | Use for | A disagreeing estimate means |
| --- | --- | --- |
| `fixed` | walls, doors, roads, shelves, traffic lights (their state still changes) | noise: refine |
| `movable` (default) | furniture, mugs, pallets, parked cars | it moved, if beyond the combined doubt |
| `mobile` | people, animals, moving vehicles, robots | it moved; loci tracks velocity |
| `transient` | spills, weather, roadworks | the condition came and went |

### Spaces, passages, state

- **Spaces** are things you name as a `region`, an `in` target or a `not_seen.in` target. Looking over a space covers every space
  inside it. `on` targets (a counter) are not spaces.
- **Passages** (a door, an aisle, a road segment, a junction) are things with `connects: [handle-or-name, ...]`. Routes run over
  them. A passage with a `state` of `closed`, `blocked`, `locked`, `impassable` or `jammed`, or one that a present thing `blocks`,
  closes the route through it.
- **State** is a short phrase (`open`, `closed`, `half full`). loci keeps when it changed and when you last checked it.

### Identity

- Write `id: "new"` when you judge a thing is not one you have a handle for. Write its handle when you judge it is.
- Say `same: [[a, b]]` when two handles are one thing (loci joins them under the earlier handle; both handles and every name you gave
  either still resolve, a name two things share going to the one that took it last), and
  `different: [[a, b]]` when they are not (it undoes a join and blocks the hint). The latest of the two wins per pair. A handle in
  `different` stands for itself, even when it was joined to another, so `different` after `same` splits them again; while a third
  handle still joins both by `same`, they stay one thing.
- A reply may hint `mug-1a2b possible same as mug-9f00 (both of kind mug, 0.3 m apart (within 0.6 m), never seen together)`, or, for two different words at one spot, `couch-4b1e possible same as sofa-2bb8 (couch and sofa, 0.3 m apart, each inside the other's footprint, never seen together)`. Use it or
  ignore it. A `remember` reply judges its hints and changes at the look's own `time`.
- **Kinds are matched by word, in any script.** `what=` and the duplicate hints compare casefolded words, a plural and its singular as
  one; a run of Chinese or Japanese characters is one word.

## recall

The form is the first key present, in this order: `id`, `brief`, `route`, `self`, `distance`, `looks`, `changes_since`, `stale`,
`coverage`, `near`, `what`, `in`. The other present keys filter it where the table allows; a key that cannot is refused
(`invalid_recall`, naming the form and its filters). `as_of`, `known_at` and `limit` go with every form. With no form key, the
answer is the brief. Whenever `near` is present, items sort nearest first. Any other fault in a recall is `invalid_recall` too: an
unknown key (`colour`), a value of the wrong type or range (`limit: 0`, `what: 5`), a bad duration, limit or `looks` window time;
a recall never answers `unknown_field` or `invalid_field` (an unreadable `as_of`, `known_at` or `changes_since` is `invalid_time`).

| Form | Filtered by | Answer |
| --- | --- | --- |
| `id` | | one thing in full: where, doubt, size and yaw (a `Body:` line, with `Described:` and `Attributes:` when stated), present, state since, where it is usually, timeline, events, hints, evidence. An `id` that names no thing but a look (its r- id or file name) answers that look's legend as `view` gives it (time, files, pose, annotations, believed things in its cones), with no images; with `known_at` it is refused, since a legend is what is known now. A thing's answer goes on with the notes of the looks that named it or had it in view, latest look first, 3 unless `limit` says (each by its look, cut at 600 characters; whole in `notes`, with `notes_more`) |
| `brief=true` | | where you are, what is around, recent changes, your last note, what to recheck, what memory holds, and, when the map has something to draw (a look posed in a world frame, or a thing placed in `map`), a last line `Map: view map=true draws it from above and two sides.` (`data.map` true) |
| `route={from, to}` | | a path through known connections, each link's last-known state, `open` or not |
| `self=true` | | where the robot is and has been: pose, distance travelled, regions, and its path: at most `limit` points evenly over the whole track, the latest always among them, oldest first, each with time, x, y and yaw (`data.track` holds up to 50) |
| `distance=[a, b]` | | at `as_of`: centre to centre and box to box (when both have a size), each with its doubt; 3D when both have a height, else horizontal (it says so), and always the horizontal centre to centre too (`horizontal_m`); when each was last seen. Different frames or an unplaced thing: unknown, with what would settle it |
| `looks={near?, radius_m?, since?, until?}` | | without `near`: the looks in the window, newest first. With `near` (a thing as a handle, name or `{id}`, `self` for the robot's latest pose, or a point `{x, y, z?, frame?}` / `{lat, lon, alt?}`): every look that annotated the thing, then the looks whose cones held it (any point within `radius_m`; default the thing's 95% radius at its last sighting), each group newest first, with time, files, sensors and distance; then the place's state |
| `changes_since` | `in`, `near`+`radius_m`, `what` | events after that time, newest first: appeared, moved, state_changed, gone, reappeared |
| `stale="2h"` | `in`, `near`+`radius_m`, `what` | spaces not looked at, and non-fixed things not seen, for that long; never-looked spaces first, then oldest |
| `coverage=true` | `in` | each space: when last looked, how many times; then never-looked spaces |
| `near={x, y, frame}` / `{lat, lon}` / `{id}` | `what`, `in`, `radius_m` (default 5) | things within the radius, nearest first, with `distance_m`; `{id: "self"}` is the robot's latest pose. When `what` leaves none it says how many things are there and that none matches |
| `what="mug"` | `in` | matching things (every word must match a kind, name, description, attribute or handle; when no thing holds every word, the things that hold the most of them in their kinds, names, handles and attributes, never a description, and the reply says `N thing(s) match K of M words`), among the things the form can return (inside `in` and the radius), then up to 3 notes holding every word; a search that finds nothing, or only part of its words, ends with `Only these N thing(s) are remembered: handle kind "name"; ...` (the question's own candidates, those closest to the query and nearest the robot first; past the reply's size the kinds with counts): the agent reads it, picks the thing or stops looking |
| `in="kitchen"` | | the space's contents now |

- **The three states of a place** (in `looks`): **clear** when it lies inside a `free` corridor of the latest look at or before
  `as_of` and no believed thing's 95% shell holds it; **no recorded thing** when some look's cone held it, nothing believed holds it
  and it is not clear (occlusion unknown: the answer lists the looks to open); **unknown** when no look's cone ever held it. A place a
  believed thing's shell holds answers with that thing.
- **`as_of`**: answer as the world was at that time (any time, also after your last look: presence decays). **`known_at`**: answer
  from only what had been recorded by that time (a `recorded_at` from a `remember` reply): "what did I believe then". Without
  `as_of`, now is your latest look's time plus the real time since you wrote it.
- **`limit`**: 10 by default, 50 at most. The text says `and N more (raise limit to 50, or narrow with in= / near=)`.
- **`detail=true`** adds the answer's data as compact JSON, at most 24,000 characters. A longer answer loses entries from its longest lists
  (the latest stay in a thing's `segments`, `events` and `claims`), and `trimmed` says how many each list lost; `handles`, `observation`,
  `recorded_at` and a recall's `form` and `now` are never cut. Times are UTC to the second, ages are seconds, positions are
  millimetres, probabilities three decimals, and no number is `Infinity` or `NaN`.
- **Every answer says** where (with `sigma_m` and a 95% radius `within_m`), how sure, how fresh, how likely it is still there
  (`p_present`), or says unknown.

```
mug-9f0d: mug (movable).
Where: map (1.40, 7.10), doubt 0.30 m (95% within 0.73 m), since 10:05:00, 1 estimate(s).
Present: 0.95; last seen 60 s ago; seen in 2 observation(s); lasts 12 h.
State: half full since 09:40:05 (checked 26 min ago); still 0.65.
Usually in kitchen-b340 (1 of 1 stays).
```

## view

`{look, files?}`: `look` is an `r-` id or a file name a reply printed (`k12.jpg`: the latest look holding it); `files` picks at most 2
of its files. The reply is a text legend, then at most 2 image blocks (`image/jpeg`, `image/png`, `image/webp`, `image/gif`, each at
most 5 MiB; by default the look's first two images), each the file exactly as stored. An image whose bytes no longer match the hash recorded when it was stored is not shown: it is listed as damaged or missing. Any other file, or one over the cap, is listed
with its name, media type, size and why it was not shown. The legend gives the look's time, files and sensors, its pose with doubt,
what its annotations say (re-annotated and superseded ones marked), and the believed things inside its cones that it did not
annotate (occlusion unknown), judged as the world was believed at the look's own time. `detail=true` adds `{look, time, files, pose, views, annotations, in_cone}`. To judge the look again,
`remember` with `look`.

Or `{map: true, near?, radius_m?, as_of?}` (`map: false` holds no form): your map as one `image/png`, 480 px wide, of three panels at
one scale, one under the other: **from above** (along z, a square), then **from behind** (along x) and **from the right** (along y), strips
as tall as the heights drawn need (a title and two ticks at least, the radius' two sides at most). `near` is `self`
(the default: the robot at its latest look posed in a world frame), a thing (handle, alias or name: tried first) or a look (an `r-` id or a file
name); `radius_m` is the half-width of each panel (default: all of it, the smallest holding everything drawn, the track and the
centre); `as_of` is a world time, read as recall's: the map as the world was then. The axes are those of the centre. On you, or on a
look that states a yaw, they are the robot's own, heading up: from above `ahead` is up the page and `left` is left, from behind `left`
is left, from the right `ahead` is right; heights are `up` from the body base. On a thing, or a look with no yaw, they are the map's:
from above +x is right and +y is up, from behind +y is left, from the right +x is right. The reply says which. The picture draws the
world frame its centre is placed in: `map`, or the frame the robot's poses name (a loop's odometry `pose`, say); the text names any
frame but `map` (`Map in frame pose as of ...`), `data.frame` holds it, and what is placed only in another frame is `unplaced`.

Drawn, later over earlier: from above, grey where no look's cone at or before the time reached (unknown, only when some look states a
sensor), white where one did (occlusion unknown), green where you said `free` at the latest look; the grid (every 1, 2 or 5 times a power
of ten metres, at least 15 px apart, labelled with what the named axes read there); your track, light grey for the oldest leg to black for the
newest; the setup's body at the latest pose (a body of `w` only is a square); the latest pose, from above a black triangle pointing along its
yaw (a disc when no yaw was stated), whether or not a body was stated; the latest look's views in blue; things believed gone (placed,
presence below `P_GONE`) as light dashed outlines at their last box with a grey label; spaces that have a box, as dashed outlines; then things
with a place in that frame that are believed present, nearest the centre last: a box turned by its yaw, a disc for `r`, a dot with no size,
outlined in its dynamics colour, with its 95% doubt circle from above; from the sides, its height by its horizontal extent (a turned box
by its projected half-extent `|a cos t| + |b sin t|`, a disc by `r`; a thing with no height: hollow, on the floor, 3 px tall). Each carries
its handle on a white box where the label fits (beside its mark, at least a glyph's width from any other mark or label), else it is
`unlabelled`.

What is not drawn is counted and named in the text, never dropped: `beyond` (placed in the frame, outside `radius_m`), `unplaced` (no place
in it: no position, lat/lon without a join, a view frame, another frame), `spaces` (no box), `z_unknown` (drawn, but no height: on the floor from the
sides) and `unlabelled`; a thing believed gone is drawn faint inside the radius and named under "Believed gone", outside it under "Not drawn".
When no look states a sensor there is no fog, and a line says so. With no look posed in a world frame and nothing placed in `map` at that time the reply is one line and no image.
`detail=true` adds `{form, time, frame, centre: {of, look, axes, map, z_mid} (`map` the centre's place in `frame`; `axes` `map` its own x, y, z), radius_m, metres_per_px, image: {media_type, width, height},
panels: [{axis, title, box, right, up}], drawn: [{id, at, px, labelled}], beyond, unplaced, gone: [{id, at, px, labelled}], z_unknown,
spaces, unlabelled}`: `at` is a thing's centre in the centre's axes (`null` height when unknown), `px` its pixel in each panel (image
coordinates, y down; `null` for a gone thing outside the radius), `box` a panel's pixels `[x0, y0, x1, y1]`. The same call gives the same
bytes. The picture shows; `recall` measures.

A call with both `look` and `map`, or neither, is `one_target`; a key that does not go with its form (`files` with `map`, `near` with
`look`) is `invalid_field` at that key; a `near` that names no thing or look is `unknown_thing`; a `near` with no place in a world frame (`self`
before a posed look, a look with no pose, a thing with no position there) is `unplaced`. `loci view PLACE JSON --out DIR` writes the same
bytes to `DIR/map.png`.

## forget

**forget** needs a `reason` and exactly one of `observation` (a run's `r-` id, in the `detail` of `remember` or `view`: everything it said, a look's annotations, never its files), `id`
(everything said about that thing, aliases included) or `claim` (one `c-...` from a recall's detail). The record is never edited:
each withdrawal is a new claim, so "what did I believe at 10:00?" stays answerable. Forgetting a forget (its own observation id, in
the reply) restores what it withdrew. With `--recorded`, `observation` is a look first (a frame label, a file name or its r- id): every claim
in force that cites it, of which your own annotations are withdrawn in one run, and the reply names the look (the loop's recording and the files stay; a name several looks hold is refused, listing them; a look you never annotated is refused, and one already withdrawn is `already_forgotten`, naming the forgets that did it). Any other id is a run: a forget's r- id undoes it. `one_target`, `unknown_observation`, `unknown_claim` and `already_forgotten` say what is wrong.

## What loci believes (the rules, one line each)

Constants live in the module named; `contract` holds the limits. Nothing else is tuned.

- **Poses** (`poses`, `wgs84`): the origin, relative chains (doubts add in quadrature), `"same"`, mounts over the setup, the
  `map`-`wgs84` join. A pose with no yaw keeps its look's relative positions in the view frame.
- **Fusion** (`placement`): estimates in one frame fuse by inverse variance. A *movable* thing's estimate more than `MOVE_K` = 3 combined
  sigmas from its place starts a new place (a `moved` event), unless the next estimate returns. *Fixed* and *transient* things always
  fuse and flag outliers. *Mobile* things are never fused over time: each estimate is a track point, the place stays at the last
  point with a doubt that grows (`MOBILE_DRIFT_MPS` = 1 m/s at least), and velocity comes from the last `VELOCITY_POINTS` = 5 points.
  `within_m` is `R95` = 2.4477 sigmas. Without a sigma: `DEFAULT_SIGMA_M` = 1.0, plus `DEFAULT_SIGMA_SHARE` = 10% of the distance for
  relative positions. Sizes fuse per dimension by inverse variance when `sigma_m` is given, else the latest; a box's yaw fuses modulo
  180 degrees.
- **Presence** (`persistence`): a sighting sets `p_present` to `P_SEEN` = 0.95 times your confidence; it decays as exp(-t/tau) with
  tau from the thing's own history, starting at `TAU_S`: fixed never, movable 1 day, mobile 10 minutes, transient 1 hour. Each
  absence (`not_seen`) multiplies the odds by `P_MISS` = 0.2. The first absence that leaves it under `P_GONE` = 0.2 is a `gone` event;
  a later sighting is `reappeared`. Decay alone is never `gone`, and a camera's cone is never an absence: not seen is not gone.
  A `still` restarts the decay from the level the last event left, for what was believed then (at least `P_GONE`), stays put (fixed or movable, not a space), lay
  in the look's cones cut to `within_m`, and neither the look nor the call named. It adds no sighting, so it never raises presence and teaches no persistence; a
  place, a doubt, a size or free space do not change. A cone says a place was in view: a thing behind a shelf can be held by mistake, until a look by name corrects it.
- **State**: the latest value, since when it has held, when you last checked (a `still` that restarted the thing counts), and `p_still` decaying from `TAU_STATE_S` = 1 hour.
- **Identity** (`identities`): `same`/`different` per pair, the latest wins; the earliest handle is canonical. A `possible_same` hint
  needs the same kind noun, no `different`, never seen together, within the 95% gate (or, when their distance is unknown, in one
  container), neither mobile, both over `P_GONE`.
- **Measures and cones** (`measure`, `cones`, `geometry`): centre-to-centre doubt from both places' sigmas; box-to-box doubt from a
  fixed-seed sample of the doubts (`SAMPLES` = 400). A cone is a pinhole pyramid below 180 degrees of field; a place with no height is
  tried on the floor and at the sensor's height. A believed thing is placed, not a space, and present at least `P_GONE`; a mobile
  thing's shell keeps the doubt of its last sighting. Clear only from `free`.
- **The clock** (`worldtime`): the record's world time comes from the looks whose time the agent stated; a stamped time never moves
  it while a stated one exists.
- **History, space, brief, conflicts** as before: segments and events; `in` and `on` chains, a space holding what lies inside its box
  turned by its yaw (`geometry`); routes by hops over `connects`; brief
  sections of at most 8, 5 and 10 items; one conflict kind, `position_outlier`.

## Errors

Every error is `{"error", "message", "where", "allowed"}`; over MCP a tool result with `is_error`. `where` names the field,
`allowed` what would be accepted. Nothing is written when a call fails, even an unexpected failure (`tool_failed`).

| Code | Meaning |
| --- | --- |
| `invalid_field` | wrong type, range, enum or length |
| `unknown_field` | a key not in the schema |
| `missing_field` | a required key is missing (`sensor` when setup names several sensors) |
| `empty_observation` | nothing to remember |
| `invalid_time` | unparseable, or a time no calendar holds (a time with no zone is read as UTC, not refused) |
| `unknown_thing` | a handle-shaped id, or a name in a place that needs a known thing, that names nothing; a new name shaped like a handle (`north-face`): write it with spaces |
| `same_thing` | a `different` pair that names one thing twice |
| `duplicate_in_seen` | one thing listed twice in `seen` |
| `no_files_folder` | a file, but the server has no `--files` |
| `outside_files` | the path resolves outside the files folder |
| `not_found` | the file is missing (`allowed` lists the nearest names in the folder) |
| `too_large` | over 64 MiB |
| `unknown_evidence` | an `e-` id this memory does not hold |
| `unknown_sensor` | a sensor (in `sensor` or `mounts`) that no setup names |
| `unknown_look` | a look (`view`, `remember`'s `look`, a pose's `from`) that names no look; `allowed` lists the 5 latest as `r-… (k12.jpg)` |
| `one_target` | `forget` without exactly one of `observation`, `id`, `claim`; `view` without exactly one of `look`, `map=true` |
| `unplaced` | a map centred (`near`) on what has no place in a world frame (`map`, or the frame your poses name): `self` before a posed look, a look with no pose, a thing with no position there |
| `unknown_observation`, `unknown_claim` | no such run or claim |
| `already_forgotten` | nothing left in force to withdraw |
| `invalid_recall` | any recall that cannot be answered: an unknown key, a wrong type or range, a key that cannot filter the chosen form, a bad duration, limit or `looks` window time |
| `not_a_place`, `old_place`, `already_a_place` | opening a folder: not a place; made before 19 October 2026 (open it with loci at commit `6832db6`; before 18 October, with the `pre-plug-and-play` tag); or exists |
| `unsupported_schema` | opening a place whose ledger was made by a newer loci (or is not a loci ledger): upgrade loci |
| `read_only` | a write (`remember`, `forget`) through a place opened read-only (`Memory.open_readonly`, as `loci explore` does) |
| `unknown_tool`, `tool_failed`, `missing_extra` | the server: no such tool (`attach` is gone); an unexpected failure (report it; the call is rolled back, nothing was written); `python -m pip install ".[mcp]"` from a source checkout |

## One place per robot

A place is a folder (`place.json`, `ledger.sqlite`, `evidence/`): one robot's, on its own computer. Nothing is central. Robots that
should share something tell each other, and each remembers it as a look of its own. The agent that drives a robot gets its own
`loci serve` and no other.

Several `loci serve` processes on one robot's place are safe, as when a host's global `mcp add` or several sessions each start one:
every call first checks whether another process wrote to the place and, if so, reads it again; a write takes the place's lock, so
two of them never mint one handle twice.

## For people: the mental map in 3D

`loci explore PLACE [--port 8765] [--no-open]` serves a read-only 3D page of the place on 127.0.0.1: every look where it was taken
(a camera frustum), every annotation, the fused things with their doubt, the track, stated free space and never-covered space, at
any world time and as believed at any record time. It can run beside a live `loci serve`. The agent never needs it.

`loci check PLACE [--json]` re-hashes every stored file against the record, read-only, and names each one damaged or missing (exit code 1
when there is one). A damaged copy is put right when the same bytes arrive again.
