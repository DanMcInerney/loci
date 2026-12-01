**Status (7-8 November 2026): the first slice is built on `lmm/int`, reviewed (f2837f6) and repaired once (8 November: the picture's side widths, pose marker, labels, side strips, fog, a time-shaded track and faint gone things; FINDINGS' top entry), and on `master` since 8 November (PR #19, 1c15712). Read this before the proposal below.**

The proposal below, from 7 November, was written against `master` (2d7da6f): its digest, bearings, feed, hooks and `render.py` do not exist on
`arch/simplify`, where `lmm/int` (2950db5) builds, and most of its map model (§4-§6) already does there, in `space.py` (`loci.in`, `on`,
`connects`, `blocks`, spaces as things, coverage, region runs). The body is unchanged, so its code references describe the old `master` (2d7da6f); its line
"Nothing here is built or measured" is superseded by this section. The plan that built it is `LMM-PLAN.md` (outside the repository); every decision, with its rule, is STORE.md §12 (7-8 November 2026); what was found is FINDINGS.md's log, 7-8 November.

| The proposal's piece | On `lmm/int` | Why |
| --- | --- | --- |
| §3.2 and §5.3 the map from above, and the three axis views (Dan's minimum) | **Built:** `view map=true`, one PNG of three orthographic panels (from above, behind, the right), centred on the robot (its own axes, heading up) or on a thing or a look; `near`, `radius_m` (default all of it), `as_of`; fog, free space, the track, doubt circles, spaces as outlines; everything not drawn counted and named | Dan's goal; models read images better each year, from the same beliefs. Haiku mixed frames (FINDINGS, 29 September), so the picture draws in the agent's frame |
| §5.3 the image library | **Built:** `raster.py`, a standard-library PNG writer and a 5x9 font with descenders (5x7 until the 8 November repairs); no dependency | Future-proof, simple |
| §2 the look note | **Built:** after a context marker, the reply to a new look names believed things in its cones that no claim has touched since, each once per context (at most 3 and a count); `unknown` once for a look that cannot be placed | VISION §4's cued recall, on the call the loop already makes |
| §2.3 "when the context began: one claim" | **Built:** `remember.context: "began"`, a `loci.context` claim on `self`; its `recorded_at` is the cursor | Written only by the party that saw the restart (the loop), never inferred |
| §3.2 the wake-up: the brief names the map | **Built:** the brief ends with `Map: view map=true draws it from above and two sides.` | The brief is the pulled re-orientation; text only, recall answers stay image-free |
| §3.2 "changed since your context began" in the brief | **Dropped** | It needs the previous marker, and then differs from "Changed lately" only when the lost context was short; pushing the bearings after a compaction added nothing measurable (FINDINGS, 16 October) |
| the CLI | **Built:** `loci view PLACE [JSON\|-] [--out DIR] [--json]` | Parity: the same tools in Python, the CLI and MCP |
| §7 measurement | **Plumbing built, runs not run:** the field arm `loci-notes`, `map_calls`; P1 (the note, about $14-25) and P2 (the map, about $11) are written in TESTING.md and wait for Dan's go | One piece an arm; the scripted agents never look at images |
| §4 areas, boundaries and passages as things; membership; nesting | **Exists, no code:** `space.py` and `annotate.name_or_make` already do it (a name makes a thing; the robot's `in` holds from its `region` claim until the next; absence only from `not_seen`) | The review's finding 4 and 5: the design repeated `space.py` without saying so |
| §4.3 `form` (line, area) and `joins`; area extents and room sizes read from members; the explorer's five roles | **Dropped** (`joins` is `connects`) | No reader; room size is not read from things (MEMORY-INTERFACE §10); new geometry needs a win in the agent's loop first |
| §5.1 the places hierarchy | **Deferred** | Overlaps `recall coverage`, `in` and `self`; agents rarely write `region` and `in`. Reopens when a run shows `region` on most annotations |
| §5.2 the way I went before | **Deferred;** `recall route` unchanged | Today's `route` is a fewest-hops search the owner has not decided to replace (it rewrites the worlds' test F); the recalled trip needs region runs agents rarely write |
| §5.3 two times (`as_of` pair); §5.4 memory drawn into a stored frame | **Deferred** | Two times: `recall changes_since` answers it in text; reopens when the map is used in the loop. Drawing into a frame needs a JPEG decoder (an optional dependency) and ends "loci never reads pixels" |
| §7 a multi-session field template | **Deferred** | It needs admission first; reopens when P1 or P2 show an effect worth confirming |

**The review's 14 findings** (`LMM-review.md`, outside the repository) are resolved as the plan's §1.1 says: 1 each handle at most once per context, and
only if no claim about it was recorded since the marker; 2 `began` is the marker claim's `recorded_at`, written by the party that compacted;
3 "changed since began" dropped; 4 `space.py` reused unchanged, `route` unchanged, the absence rule stated; 5 `name_or_make`, the robot's `in`
carries until the next `region`, crossings not built; 6 one server per loop, the note filters what the reply already derives; 7 no hooks, the writer
is an MCP client attributed as `loop`; 8 room sizes and area extents dropped, the default radius is "all of it", no new constant; 9 one piece
per arm, sized from the field SDs, 24-step runs; 10 the evidence corrected and cited; 11 this branch's modules cited; 12 the note is capped by
count (`cones.CONE_MAX`) and an unplaceable look says "unknown"; 13 the footprint counted (recorded +206 characters, default +460) and the brief
names the map; 14 the writing: `self`, no `places` kind, `near` a string only.

---

# A weeks-long mission: memory with each look, a wake-up with a map, and a map made of places

Status: **proposal, 7 November 2026.** Revised the same day to add the map model (§4-§6). Nothing here is built or
measured.

It builds on `master` (2d7da6f): the digest, recall, the bearings, the world and plan pictures, and `loci feed`. It
does not fit `stage1b/int` as that branch stands: there `render.py` and `world.py` are deleted, and its VISION.md says
agents "get no render of the map".

Labels:
- **measured:** FINDINGS.md, with the entry named;
- **checked:** read in the code or rendered on 7 November;
- **published:** a paper's or a project's own documentation;
- **proposal:** ours, untested;
- **projection:** arithmetic, not run.

Every choice below is settled by STORE.md's three rules, in order: future-proof, simple, elegant.

---

## 0. The short answer

An agent that runs a robot for weeks, through many compactions, meets its memory at three moments:
1. **A look.** A new frame arrives. The agent sees pixels, but not what they mean against its past.
2. **A wake-up.** After a compaction, its context is a summary. It has lost where it is, what it was doing and what
   it promised.
3. **A question about space beyond its view.** "Where are the keys?", "Clean the kitchen", "What changed since
   Monday?", "The car turned onto Elm Street: where now?"

loci answers all three today, but only when asked, mostly in text, and over a map that holds only things. A house's
rooms, a forest's trails and a city's streets are missing.

**Design the map first; every picture is a view of it.** The model is a mental map, not a simulation: it holds what
matters to the mission, with doubt, and shows what is unknown. People fly through the model in 3D. Agents read it as a
hierarchy of places, recalled routes, a map from above centred on them, and memory drawn into their own camera.

| Moment | Today (checked) | Proposed |
| --- | --- | --- |
| A look | `digest` and `recall` give what memory places in a view, when the agent calls for them | **A look note** rides the feed's reply to each frame. It is empty unless memory holds something about this view that the context has not seen (§2). On request, memory is drawn into the frame itself (§5.4) |
| A wake-up | The bearings (about 250 tokens of text) are pushed by the `SessionStart` hook on both hosts | The bearings and the look note share one "context began" time. The bearings say which area the robot is in and name a map one call away (§3) |
| Beyond view | Things as points with doubt; `world` and `plan` draw the whole island; `rooms` finds rooms from depth maps, indoors only | **The map model:** things, boundaries, passages, areas and stuff, written by the agent as cheap membership claims (§4). It is read as places, routes and a map from above (§5), and drawn for people in 3D (§6) |

---

## 1. What the evidence and the rules allow

Each constraint below comes from a measurement or a rule already in force.

- **Calls are the cost.** Every tool call is a model request that re-reads the context; records were 63% of loci's
  calls (measured; MEMORY-INTERFACE §0). So memory should arrive with a call the loop already makes.
- **Memory pushed with every photo bought nothing when the context held the mission.** Measured: FINDINGS, 30
  September, Sonnet 5.5 medium round. T1 tapes of 40 photos showed the digest beside each photo:
  - the digest arm was within ±0.01 of plain;
  - header plus digest at home was +0.103 [−0.045, +0.207], inconclusive;
  - the digest cost +10.9% [+8.4, +13.3].

  The writing agent's context held every photo, so the digest told it what it already knew. So the look note must be
  empty whenever the context already holds what memory would say (§2.2).
- **loci's distances suppress the agent's own.** Recall with distances cut ranges by three quarters (measured;
  MEMORY-INTERFACE §10). So the look note gives no distance for a thing in view.
- **Models combine frames badly.** In the 29 September Haiku round, Haiku subtracted a camera pose given in the robot's
  frame from a position in loci's island frame: 17 of 20 car distance answers were 47–92 m against 18–32 m (measured).
  So pictures are drawn, and words said, in the agent's own frame.
- **Agents re-orient with several calls.** After the 1,055-frame vacuum case compacted, sol called `find` 4 times and the
  digest twice (measured; FINDINGS, 15 October morning).
- **loci never detects a compaction** (MEMORY-INTERFACE §10). Whoever sees one, the host's hook or the loop, says so.
- **The core is full.** It is 2,044 characters against `CORE_CAP` 2,048 (checked). Anything new is named in the
  bearings or taught in a reply, not added to the core.
- **No environment vocabulary in loci** (HANDOFF §4): no rooms, no streets in the code. Structure comes in three
  general forms, and "kitchen" or "Elm Street" is only the agent's label (§4.3).
- **Free space is not answered from things** (MEMORY-INTERFACE §10: corridors read from loci's things overstated the
  room). The map shows where the robot went, where it looked and where it never looked. "Clear" is shown only where the
  agent said so.
- **loci never plans** (VISION §2). A route is the way the robot went before, recalled, never a path loci plans.
- **Geometry over claims is frozen** (AGENTS.md). Any new derivation, such as an area's extent, is built as simple as it
  can be, names its constants, and is adopted only after a win in the agent's loop.
- **Nothing derived goes into the record.** Pictures, notes and area extents are recomputed; caches are deleted at
  will.

---

## 2. The look: memory arrives with the frame

### 2.1 What

When the robot's loop sends frames through `loci feed`, the reply to a `frames` message carries a look note for the
newest frame. The loop shows the note beside the frame. The agent reads it with no call of its own.

```
memory here (k4812, Tue 14:02, in kitchen-3f2a; not seen since your context began):
  keys-2b1c "keys", in bowl-6c7d: lower left; last seen Mon 19:10, 2 d ago
  red-mug-77e1 "red mug": centre; last seen 3 h ago
  near, out of view: charger-0a4e (behind, 30° right)
```

### 2.2 The rule: only what the context lacks

A thing is in the note when recall places it in or near this view (`recall.rows`, checked) and its last sighting came
before the context began. Then:
- **On a first pass through new ground, the note is empty.** It costs nothing.
- **After a wake-up, or on a return after days, the note lists what memory placed here before.** The agent's eyes then
  judge whether each thing is still there. If one is gone, the agent says so in its record (`absent: [handle]`), as
  presence-as-evidence already asks.
- **A thing the agent has seen since the context began is not repeated:** its context holds it.

This is the difference from T1's digest, which repeated what the context held.

### 2.3 When the context began: one claim

The agent's context restarts when the session starts and after each compaction. The record learns this as a claim
(proposal): `loci.context`, `{"began": T}`, about the agent's session, written by whoever sees the restart. Its subject
(the place, or the agent itself) is settled when it is built.
- **Claude Code and Codex** run the `SessionStart` hook after a compaction (checked: the host checks of 15 October). The
  hook writes the claim before it prints the bearings.
- **A loop that runs the agent** sends `{"context": {"began": T}}` on the feed.
- **With no claim yet**, the context began at the place's first frame. Every past sighting is then in context, and the
  note stays empty: the safe default.

Decided by future-proof first:
- a claim survives a feed restart;
- it serves the feed, MCP and the CLI alike;
- it is attributed (who said the context restarted);
- it is a fact about the agent at a time, not a derivation.

Rejected: keeping the time in the feed's memory. That is simpler, but it is lost on a restart and invisible to a host
without a feed.

### 2.4 What a line holds, and what it does not

- **Each line holds:**
  - the handle (accepted back as a ref) and the label;
  - what it is `in` (an area or a container, §4.4), when the agent said so;
  - where in the image recall projects it (`at_px`), said in thirds ("lower left", "centre");
  - when it was last seen, as a time and an age;
  - "moving" if it was last seen moving.
- **No distance for a thing in view:** the agent ranges what it sees (§1). A thing near but out of view gets its side
  (`sides.where_text`, as the digest says it).
- **Crops:** none by default. A `start` with `"look_crops": K` adds recall's crops of the first K things, for identity
  judgements the agent owns. Whether crops pay for their tokens is an open question (§9).
- **The cap is 60 tokens.** Lines are cut with a count, never silently ("(+3 more: view(kind='recall', photo='k4812'))").

### 2.5 Where it lives

- **`digest.look(beliefs, photo, began)`:** a function beside `digest.view`, over `recall.rows`. If `digest.py` (240
  lines, checked) would pass about 400 lines, it gets its own module, `look_note.py`.
- **`feed.py`:**
  - a `start` with `"look_notes": true` turns the note on;
  - the `frames` reply gains `"memory": TEXT` for the newest frame;
  - the `context` message writes the claim.

  It is off by default, so SpatiotemporalBench's arms are unchanged.
- **MCP:** `view(kind='digest', photo=..., look=true)` gives the same note to a host with no feed.
- **The attribute** `loci.context` goes in the vocabulary, and `docs/reference.md` is regenerated.

### 2.6 The free checks

- **A scripted scene:**
  1. the robot sees a mug;
  2. a `context` message;
  3. the robot returns to the mug.

  The note names the mug with the right third. On the first pass the note is empty. A thing seen after the `context`
  message is not listed.
- **Every handle in the note round-trips** as a subject.
- **The cap holds,** and a cut line keeps its count.

---

## 3. The wake-up: one `began`, and a map one call away

### 3.1 Today (checked)

`bearings.py` writes about 250 tokens:
- the mission;
- the agent's last 3 notes;
- where it is and has been;
- 5 things that matter, with distance and side from the robot now;
- what changed since a given time;
- what is open;
- the words in use;
- the one-call questions.

The `SessionStart` hook pushes the bearings on both hosts.

### 3.2 Proposed

- **"Changed since" reads the same `began`.** The bearings already take `since`. Given no `since`, they read the latest
  `loci.context` claim: "Changed since your context began (3 h ago): moved red-mug-77e1; new van-91". One time serves
  both the look note and the bearings.
- **"You" names the area the robot is in,** when the agent has said: "You: in kitchen-3f2a (ground floor), 1.9 km
  travelled". The area is the robot's latest `in` (§4.4).
- **The bearings name the map.** The last line gains "places: view(kind='places') · map: view(kind='world',
  near='me')". The hook pushes text, so the map is one call away. Its cost:
  - projection: about 790 tokens for a 768-pixel square on Claude (published: width × height / 750);
  - set against the `find` and digest calls an agent makes after a compaction (sol: 6 in the vacuum case, §1).
- **A pulled brief can carry the map.** `view(kind='brief', map=true)` returns the text and the picture in one reply.
  The core's first trigger ("after a summary, call view(kind='brief') first") then needs no second call. The default
  stays text, so the hooked path costs nothing new.

### 3.3 The free checks

- **`brief` with `map=true` returns one image** centred on the robot's latest pose, its heading up the page. The
  bearings' things are drawn in it with the same handles.
- **Given no `since`,** "Changed since" uses the latest `loci.context` claim.
- **With no claim,** "Changed since" is as today.
- **"You" names the area** of the robot's latest `in`, and says nothing of areas when there is none.

---

## 4. The map model: what the world is made of

### 4.1 Today (checked)

- **Things are points with a 95% radius.** `loci world`'s 3D page draws them as spheres, with lines for the path
  (`world.html`). The agent's pictures draw them as dots with doubt discs.
- **The only structure is `rooms`** (`layout.py`). It finds walls in depth maps, between 1.5 m above the floor and the
  ceiling. Outdoors, or where photos never see a ceiling, it finds nothing, and says so.
- **The record's only relation is `on: "ground"`.** `loci.distance` joins two subjects. Properties change over time
  through extension attributes (`properties.py`, e.g. `acme.door_state`).
- **`stage1b/int`'s explorer** (unmerged) draws things as boxes, each look's sensor cone, a grid of where cameras looked,
  and corridors clear only where the agent said `free`.

So today a house has no rooms unless depth maps show its walls, and a forest or a city has no structure at all.

### 4.2 A mental map, not a simulation

A digital twin aims for complete, accurate geometry. A person's mental map of their home has no wall thicknesses. But it
knows the rooms, which doors join them, where the keys usually are, and which drawer was never opened. So the model
follows three principles:
- **What matters, by the mission's filter** (VISION §2). A tree is recorded when it is a landmark or an obstacle; the
  rest of the wood is an area with a label.
- **Doubt everywhere, shown.** A vague edge is drawn vague and never crisp.
- **Unknown is shown, not left blank.** Space no look covered is fog; it is never drawn as empty.

### 4.3 Five roles, three forms

The useful split is not "object or not". It is the role a piece of the world plays in space, and the same five roles
serve a house, a forest, a city and the air above it:

| Role | What it does | House | Forest | City (drone) | Form |
| --- | --- | --- | --- | --- | --- |
| **Thing** | countable, has an identity, may move | chair, keys | a landmark oak, a fallen log, a deer | a car, a person | point, with a box's extent (today's core) |
| **Boundary** | divides space, blocks movement or sight | wall | tree line, stream bank, cliff | façade, fence | line, with a height |
| **Passage** | joins two areas, opens and closes | doorway, stairs | trail, ford, gap in a fence | street segment, intersection | point or line that `joins` two areas, with a state over time |
| **Area** | where things are, and what people name in missions | kitchen, ground floor | clearing, dense stand, north slope | a street, a block, a no-fly zone | area: an extent with soft edges, nested |
| **Stuff** | what space is like everywhere | clutter, floor type | canopy height, undergrowth, slope | building heights | a coarse grid, from producers only |

A few forms are enough (published): OpenStreetMap maps the planet with three primitives. A node is a point; a way is a
line, or a closed line as an area; a relation groups them. Every road, building, forest, river and indoor room is one of
those, with free-form tags and a full edit history.

**Decision (proposal): a boundary, a passage and an area are things.** Each gets everything a thing has:
- a handle;
- labels and names;
- `find`;
- the words in use;
- a timeline.

What differs is the form: point (today's default), line or area. Decided by the rules in order:
- **future-proof:** any setting's structure is one of three forms, and new kinds of structure add labels, not schema;
- **simple:** no second kind of subject to learn;
- **elegant:** one identity mechanism. "kitchen" is found, named and corrected the way a mug is.

### 4.4 How the agent writes structure: membership, not drawing

An agent cannot draw a kitchen's outline from one photo. It can say what it knows: where the robot is, what something
is in, and what a doorway joins. Three record fields, all proposals:

| Field | On | Says | Example |
| --- | --- | --- | --- |
| `in` | the record | the area the robot is in at this frame (a handle, or a new name) | `"in": "kitchen"` |
| `in` | a thing | the area or the container it is in | `{"ref": "new", "kind": "keys", "in": "bowl-6c7d"}` |
| `form`, `joins` | a new thing | its form (`"line"`, `"area"`; point when left out), and for a passage the two areas it joins | `{"ref": "new", "kind": "doorway", "joins": ["hall", "kitchen"]}` |

- **Area membership and containment are one relation.** "In the kitchen" and "in the bowl" are both `in`, so a thing in
  a drawer stays believed although no camera sees it.
- **Nesting is the same relation.** `kitchen in ground floor in house`, `Elm Street in downtown`.
- **A passage's state** (open, closed) is a property over time, through the existing extension attributes.
- **The cost is one word a record:** `in` on the record, and `joins` when the robot meets a passage.
- **`observation_record.py` is 482 lines (checked).** The new fields go in their own module, `structure.py`, which the
  record calls.

### 4.5 How loci derives structure (beliefs, recomputed)

- **An area's extent** comes from its members: the robot's poses `in` it, and the places of the things `in` it. It is
  their hull, padded by their doubt, so its edges are soft. A boundary claimed between members and non-members can cut
  it later. This is new geometry, so the frozen rule holds (§1).
- **The area graph.** Two areas are joined:
  - where a passage `joins` them;
  - or where the robot's path went from one to the other between consecutive frames (a crossing).

  Each join keeps its passage if one is known, when it was last crossed and how long the crossing took.
- **A boundary's line** comes from its sightings, fused as places are. It needs a ground to meet, so it waits for §8's
  later steps.
- **Where the robot looked.** Today `master` answers "where did I look for X" from records' `absent` lists. The grid
  of where cameras looked exists only on `stage1b/int` (`cones.py`), and it would be carried over for the fog.
- **Stuff** comes only from producers: an occupancy or terrain grid, written as a claim with doubt. There is none in
  the core.

### 4.6 Who writes what

| Writer | Writes |
| --- | --- |
| **The agent** (works with one camera and nothing else) | areas, by `in`; passages, by `joins`; boundaries it cares about; hazards and no-go zones (areas with its own labels); passage states |
| **The robot's software** (`loci feed`) | poses, so the path and its crossings; nothing structural |
| **Producers** (optional, in their own processes) | depth or SLAM: boundaries and occupancy grids; a map import (OpenStreetMap, a building plan): areas, lines and passages with a trust weight; GPS: the geographic frame |
| **People** | names and corrections ("this is the nursery", "no-go here"), attributed to the person |

With one camera and nothing else, the agent's cheap writes plus the path give a usable map: named areas, how they join,
and what is in each. Better sensors only sharpen it, on one code path. `rooms` stays as it is (frozen). If the area
model wins in the loop, `rooms` becomes a producer of area claims from depth maps (a STORE §12 decision then).

---

## 5. What the agent reads

Thinking as the agent: I cannot fly a camera. Each view costs a call and about 1,000 tokens. I reason well over graphs
in text, I'm decent at a labelled map from above, and I'm poor at reading distances off a perspective render. So the
agent's views are these, best first.

### 5.1 The places, as a hierarchy to open

`view(kind='places', open=[...])` (proposal) gives the area hierarchy with everything collapsed except the robot's own
area and the areas named in `open`:

```
places (Tue 14:02; you are in kitchen-3f2a):
house-01aa "house"
  ground-floor-7c2e "ground floor"
    kitchen-3f2a "kitchen" about 4 x 5 m (edges ±0.8 m); you are here
      joins: hall-9b10 by door-2c4d (behind you), dining-5d4e (left; no passage recorded)
      in it: fridge-8a03, counter-2e11, sink-4f20 (red-mug-77e1), bowl-6c7d (keys-2b1c) (+7: open=['kitchen-3f2a'])
    hall-9b10 "hall": 4 things; joins front-door-0d3e (closed Mon 19:00); last here 3 h ago
  garden-2a8f "garden": 6 things; last here 2 d ago (+1 area)
```

- **For an agent, exploring means opening and closing this hierarchy, not flying.** Published: SayPlan (2023) had an
  LLM plan building-scale tasks by expanding and collapsing a 3D scene graph's nodes, which kept its prompt small.
  Robot scene graphs build such layers from sensors: Hydra has objects, places, rooms and buildings; HOV-SG has floors,
  rooms and objects.
- **Each line is capped like every text view.** Every handle round-trips, and cut lists keep their counts.
- **A new kind, not an extension of `text`:** the hierarchy is a different shape from `text`'s flat pages. This is open
  (§9).

### 5.2 The way I went before

`query(op='route', args=['me', 'shed-91c0'])` (proposal) gives the last time the robot's path went between the two
areas: the areas and passages it crossed, the distance, how long it took, and when.

```
route kitchen-3f2a -> shed-91c0: last driven Sat 10:12, 46 m, 3 min
  kitchen -> back-door-3e2f (open then) -> garden-2a8f -> trail-55b1 (30 m) -> shed-91c0
```

With no such trip, it answers with the area graph around both ends, and the agent plans from that. loci recalls; it
never plans (§1).

### 5.3 The map from above, steered and with structure

`view(kind='world')` gains five arguments, and `at` takes two times. With none of them it draws exactly as today: one
view kind, one scene, one set of renderers.

| Argument | Values | Default | Draws |
| --- | --- | --- | --- |
| `near` | `'me'` (the latest camera), a handle (an area too), a named point | none: the whole island | a square around it, or the area's extent |
| `radius_m` | metres | 10 with a point, the area's extent with an area | what lies inside; what lies beyond is counted in the legend ("+3 beyond 10 m"), never dropped silently |
| `up` | `'heading'` (the robot's forward up the page, the robot at the centre), `'island'` | `'heading'` when `near='me'`, else `'island'` | heading-up is the robot's own view from above: ahead is up the page, left is left |
| `views` | `'above'`, `'three'` | `'above'` with `near`, else `'three'` | one panel, or today's three; a drone, a shelf or a stairwell asks for three |
| `at` | one time, or two `[t1, t2]` | the latest photo | with two times: things at t2, and for each thing that moved a faint mark and an arrow from its t1 place; new since t1 ringed, gone crossed |
| `crops` | `true` | `false` | each thing as a small crop of its last sighting instead of a dot, for at most recall's K = 6 things; the rest as labelled outlines |

Drawn on every map:

| Role | Drawn as |
| --- | --- |
| Thing | outline to scale (from `extent`), labelled with its handle; a 95% doubt disc |
| Boundary | a thick line |
| Passage | a gap or an arrow, named, open or closed |
| Area | a tint with its name; a soft edge from its doubt; nested areas inside their parents |
| The robot | its path since the context began, coloured by time; range rings at a round step when `up='heading'` |
| Where it looked | plain where a look covered the ground; fog (grey hatching) where no look ever did; "clear" only where the agent said so |

- **`changes` decides** which things moved, appeared or went between t1 and t2 (one owner), so the picture and
  `query(op='changes')` always agree.
- **Where it lives:** `map_view.py`, new; `render.py` is 338 lines and would pass 500. It takes `world.scene(beliefs,
  at)`, the area beliefs and, for two times, `changes`' answer. It moves everything into the frame `near` and `up`
  choose, using `ego`'s forward-left-up axes. It draws one panel with `render`'s grid, legend and save helpers;
  `render.world` keeps the three views. Crops come from recall's crop code, already cached under `cache/recall`.
- **MCP:** the `view` schema gains the arguments; one sentence is added to the `world` kind's description, and the
  terse server gets the same.

### 5.4 Memory drawn into my own camera

`view(kind='photo', photo='k4812', memory=true)` (proposal) draws on the frame what memory places in its view:
- each believed thing's outline at its projected place (recall's `at_px` and extent), labelled with its handle and age;
- each area's edge and each passage, projected.

It shows what I should see from here, which helps me:
- **work out where I am** after getting lost: does the view match?
- **spot changes:** the chair should be there;
- **choose where to look.**

It is not a prediction (VISION §6): every mark says when it was last seen, never "is here". It costs one image. This is
the one 3D render of memory that serves the agent well, because it lines up with what the agent's own camera shows.

### 5.5 What the agent does not get

- **No free-flight 3D camera.** It takes many calls, and perspective renders of a schematic world are hard to read.
- **No renders from arbitrary poses,** except a side view for drones and stairwells (`views='three'`) and one map per
  level (`near` an area such as `ground-floor-7c2e`).
- **No "free space" from things** (§1).

### 5.6 The free checks

- **`places`:**
  - the robot's area is open, and others are collapsed with counts;
  - `open` expands the areas named;
  - nesting follows `in`;
  - every handle round-trips.
- **`route`:**
  - over a scripted path kitchen → hall → garden, it lists the crossings in order, with distances from `camera_path`;
  - with no trip, it gives the graph.
- **The map from above:**
  - heading-up: with `near='me'` and `up='heading'`, the robot is at the centre; a thing 3 m ahead is drawn above it,
    and one 2 m to the left is drawn to its left (pixel checks);
  - two times: with `at=[t1, t2]`, the moved, new and gone sets equal `changes`' answer for the same window;
  - an area's tint covers its members' places;
  - fog covers no cell that a look's view held;
  - with `radius_m`, a thing outside is counted in the legend, not drawn;
  - with no new arguments, the picture is pixel-identical to today's.
- **`photo` with `memory=true`:**
  - a thing placed 2 m ahead of the camera is drawn at recall's `at_px`;
  - a thing behind the camera is not drawn;
  - each mark carries its age.

---

## 6. What people get: the 3D explorer

**Worth having, and not just cool.** A person supervising a robot for weeks needs to see what the agent believes:
- where it thinks the keys are;
- which rooms it has explored;
- what it's unsure of;
- why it went where it went.

That is oversight and debugging. The 3D explorer is the best tool for it, because a person can fly, scrub time and
look from anywhere at once.

What it draws, from the same model:

| Role | In 3D |
| --- | --- |
| Thing | a box at its extent, with its label; blurred by its doubt; past places as ghosts |
| Boundary | a translucent panel up to its height; dashed where only inferred |
| Passage | a gap in its boundary, marked open or closed; a road or trail as a ribbon |
| Area | a tinted floor with its name on it; soft edges where vague; levels stacked |
| Stuff | a terrain mesh; canopy as a translucent layer |
| Unknown | fog where no look reached |
| Time | the slider, with changes highlighted |

- **Which page carries forward is decided with plan D.** `master`'s `loci world` draws spheres. `stage1b/int`'s `loci
  explore` already draws boxes, cones and the grid of where cameras looked.
- **The page stays read-only.** A person's corrections go through the CLI or MCP as claims attributed to that person.

---

## 7. How to measure it in the loop

These follow VISION §8: the loop, beyond the agent's context, with and without the feature. No grading of loci's own
identification, and no recall against a label list.

- **The mission runs over several sessions on one store.**
  - Session 1 maps a place: a home, a yard with a trail, or a city block for a drone.
  - Between sessions the agent's context is reset, and people move some things and shut some doors.
  - The questions in later sessions are the mission's:
    - Where is X now?
    - Is X still where it was?
    - What changed here since Monday?
    - Which way is Y from me?
    - Where have I already looked?
    - Questions where structure is the point: "clean the kitchen", "go back to the shed by the trail", "the car
      turned onto Elm Street: where is it now?"
- **Where to run it:**
  - **`field_bench`:** a new multi-session task. Each session stays at or under 100 keyframes, since the long tests are
    Dan's alone. It is measured only once admission shows the scripted agent solves it, and `none` and `loci-noread`
    must rank below `loci-rule`.
  - **Or SpatiotemporalBench:** with `--compact-at` forced on cases that revisit.
- **Arms**, each adding one piece:
  1. today's default arm, C;
  2. C plus look notes;
  3. plus the map from above, named in the bearings;
  4. plus the structure fields (`in`, `joins`) and `places`.
- **Measures:**
  - the score on later-session memory questions, with the structure questions reported apart;
  - calls and tokens per question;
  - calls in the 10 frames after each wake-up;
  - ranges per record, so the recall-with-distances failure (§1) cannot return unseen;
  - `in` per record, to see whether the agent writes structure at all.
- **Gates.** Each gate is a number to fix before the paid run:
  - look notes are not worse than C on later-session questions, at no more than a set token ratio;
  - ranges per record stay within a set share of C's;
  - the map cuts calls after a wake-up without a score loss;
  - structure raises the structure questions without lowering the rest.
- **Paid runs** need Dan's go, `--allow-paid` and `--budget-usd`.

---

## 8. Build order (each step measured on its own)

1. **The `loci.context` claim and its two writers,** the hook and the feed message. The bearings' "Changed since"
   reads it. Free checks (§3.3).
2. **The look note:** `digest.look`, the feed's opt-in, and `view(kind='digest', look=true)`. Free checks (§2.6).
3. **The map from above:** `world`'s `near`, `up` and `radius_m` (the heading-up panel); then the two times; then
   crops. Free checks (§5.6).
4. **The bearings name the map,** and `brief` takes `map=true`.
5. **The structure fields:**
   - `in` on the record and on things, and `form` and `joins`, in `structure.py`;
   - areas as things, nesting, and the area graph from passages and crossings;
   - `places` and `route`.

   Free checks (§5.6). The record's new fields are taught by the receipt, because the core is full (§9).
6. **Structure drawn:** areas, passages and fog on the map from above, and `photo` with `memory=true`.
7. **The multi-session task:** admission, smoke, then the paid arms on Dan's go.

Later, each only after the loop shows a need:
- boundaries' lines from sightings;
- producers for grids and for map imports;
- the 3D explorer's drawing of the five roles.

Every step adds:
- a STORE §12 row with the rule that decided it;
- a FINDINGS entry;
- a TESTING.md row for its checks;
- a regenerated `docs/reference.md` where the vocabulary changes.

---

## 9. Open questions

- **Where `in`, `form` and `joins` are taught.** The core has 4 characters left, and these fields need about 150. Can a
  receipt teach them ("say which area you are in: in='kitchen'"), or must something leave the core?
- **Membership in an open-plan home.** The kitchen and the living room share a floor. Can an agent say `in` reliably
  there, and do soft edges hold up when two agents' words differ?
- **Does the agent write structure at all,** unasked by the mission? `in` per record (§7) answers it.
- **An area's extent is new geometry.** How simple can it be (a hull of members padded by doubt) and still help?
- **`places` as a new view kind or an extension of `text`.** The hierarchy is a different shape; a new kind is one more
  word to learn.
- **Crops in the look note.** Do they help the agent judge identity enough to pay for their tokens? Or do they steer
  that judgement, which is the agent's (VISION §2)? Measured as an arm only if the note without crops passes.
- **A look note or a drawn photo that is wrong.** A thing loci places in view may have moved. Every mark says when it was
  last seen and never says "is here". Does an agent still trust it over its eyes? Round 2's step 0 found the agent does
  not trust loci over its context (FINDINGS on `stage1b/int`, 20 October). Here, though, the context holds nothing about
  the thing, so the question is open.
- **`up='heading'` for a camera looking down or an arm.** "Forward" is the body's forward from the latest pose. With no
  pose, the call is refused with `allowed: ["up='island'"]`.
- **Image cost on Codex.** Its tile formula differs from Claude's. The projection in §3.2 is Claude's.
- **The default radius.** 10 m suits a home and is too small for a drone. A radius from the things that matter (the
  smallest square holding the bearings' five) would be general, at the cost of a moving default.

---

## 10. Later: the rest of the same brainstorm, not designed here

- **Reminders by time, by place or by thing**, stored as the agent's own claims, which loci only surfaces when a
  trigger matches. VISION §2 says loci never plans or acts, and a reminder that only surfaces is consistent with that.
  It needs Dan's read of VISION first.
- **"Where should I look for X?"** The last place, the areas where things of that kind usually were, and how recently and
  how well each was looked at.
- **More relations:** `on` for any thing (not only the ground), under, next to, part of.
- **How fast things go stale, per kind and per thing,** derived from the record's own history of moves between looks.
- **A review pass while the robot is idle:** the agenda as a worklist, and a day summary the agent writes as a note.
- **The best stored photo of a thing or an area,** across time.
