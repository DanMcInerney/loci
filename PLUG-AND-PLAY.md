# loci: a plug-and-play spatio-temporal memory for any agent (design, 18 October 2026; built 18 October 2026, contracts in BUILD-PLAN.md)

**Goal (Dan).** loci is a cross-agent MCP server for spatio-temporal memory. You connect it to Claude Code or Codex. A robot's
agent then uses it for any long-running task in any environment: a drone, a household robot, a warehouse AMR, a car.

**The agent:**
- receives raw sensor data from its own control loop;
- judges which things and places matter to its task, and estimates where they are, how big, in what state and when;
- remembers those judgements in loci, and updates them as it learns more.

**loci:**
- keeps every judgement with its time;
- consolidates them into an understanding of the environment that grows more precise, more complete and more current with every
  observation;
- answers the questions a long-running task raises: what, where, when, since when, how often, what changed, what is likely.

**What loci never does:** sensor processing, perception, planning or control. Those are the agent's, or another tool's.
Control loops, robots and benchmark plumbing are separate tools. A benchmark helper only moves sensor data to the agent and its
actions and answers back. Hooks and prompts come later, as measured experiments.

---

## 1. How loci works today

```
 benchmark loop / sense feed ──writes──▶ loci: image file (evidence), camera pose + lens + clock (trusted sensor claims)
          │ serves frame                       ▲
          ▼                                    │ record about that photo: pixel box, guessed range, ref
       agent ──────────────────────────────────┘ (riding the loop's own tool, or claim(photo=…))
          ▲
          └─ loci's answers: find / measure / at / brief / digest (pushed into packets, or after compaction by hooks)
```

**Who writes:**
- The loop or a sense feed writes each frame's image and its camera pose, lens and clock, as a sensor trusted at 0.9.
- The agent writes only about a photo that already exists: a pixel box, a range guess, a kind and a ref.

**What loci computes:**
- it projects each box through the photo's camera into the world (with near-face, ground-ray and tall-box corrections);
- a geometric tracker joins sightings into things;
- it fuses each thing's sightings into a place.

**How the agent learns to use it:** a mix of the core (the MCP server's instructions), per-benchmark texts, step headers,
records riding the loop's own tool, and hooks. The field loop even proxies loci's tools through its own server.

**Why it is not plug-and-play:**
- An agent alone cannot create a photo, because it sees images inline and cannot pass pixels through a tool call. With no feed,
  every record is refused.
- Setup takes many steps.
- Memory is organised around photos and pixel geometry, not around what a task needs to know.

---

## 2. What an agent needs to ask

Before choosing a structure, here are the questions robots ask themselves on long tasks in changing environments:

| Family | Questions | Drone | Household | Warehouse | Car |
| --- | --- | --- | --- | --- | --- |
| **Identity** | What is this? Have I seen it before? How many distinct ones? | the same truck again? | the same mug or a second one? | how many pallets in bay 3? | the same cyclist? |
| **Where now** | Where is X, how sure, how fresh is that? What is at, in, on or near here? | where is the landing pad? | where are the keys? | where is SKU-114? | is a car still parked there? |
| **History** | Where was X at time t? When did I last see it? How long ago? | when did I last see the target? | where was the cat this morning? | when was aisle 4 last checked? | where was the stalled truck? |
| **Change** | Did X move or change state, when, and how often? What changed here since t, or since my last visit? | new obstacle on the route? | was the door closed? | which slots changed today? | new roadworks since yesterday? |
| **Persistence** | Is X probably still there? | is the hiker still at the ridge? | is the spill still on the floor? | is the forklift still blocking? | is the lane still closed? |
| **Space and routes** | What is inside what? How do places connect? Is the way passable, as last known? Where is it clear, where hazardous or forbidden? | no-fly zones, corridors | which rooms connect, stairs | aisle graph, blocked aisles | roads, lanes, closures |
| **Coverage and search** | Where have I looked, and when? Where did I look for X and not find it? Where haven't I been lately? | search grid coverage | rooms not yet cleaned | slots not counted | — |
| **Patterns** | Where is X usually? When is this place busy? What usually happens here? | daily traffic on a road | the mug's usual places | dock busy at 08:00 | rush hour, school zone |
| **Motion** | Who moves here, how fast, along which paths? | vehicles and people | people and pets | forklifts, people | road users |
| **Self and task** | Where have I been? What have I done? What is pending? | waypoints flown | rooms done | picks done | route driven |

Benchmark question sets fall into these families: OpenEQA's attributes, spatial understanding, object state and functional
reasoning; ReMEmbR's spatial, temporal and descriptive questions; SpatiotemporalBench's places, task lists, approaches and
clearance; VSI's counts, order and distances.

**What this demands of a memory:**
1. **Things with identities over time**, not a pile of observations. ReMEmbR's own limitation is that raw captions pile up and
   dilute.
2. **Space at several levels at once:**
   - metric positions in frames;
   - containment (inside, on);
   - connectivity (doors, aisles, roads);
   - partial knowledge, such as "in the kitchen" before "at (3.1, 4.0)", as in Kuipers' Spatial Semantic Hierarchy and 3D scene
     graphs.
3. **Time as a first-class axis:**
   - when something was true, and when the agent learned it;
   - lifetimes (appeared, moved, gone);
   - change events and history ("as of").
4. **Different rates of change for different things.** The driving world's Local Dynamic Map layers range from permanent static
   to highly dynamic. They decide how fast a belief grows stale, and whether a disagreeing estimate is noise or a move.
5. **Negative evidence:** "I looked here and it was not there" drives persistence, change and search.
6. **Retrieval by what, where and when, and by thing.** These are ReMEmbR's three retrieval functions, plus timelines.

---

## 3. The structure

### 3.1 The record: what the agent stated (append-only, kept forever)

Every write is an **observation**: one moment of the agent's perception and judgement. It holds:
- **when** it was perceived (world time; the record time is added automatically);
- **where the agent was:** its pose, its region, or both, each optional;
- **what it judged present:** statements about things, each new or an update by id;
- **what it judged absent:** a place it looked at, and what was not there;
- **identity decisions:** two ids are the same thing, or one id is really two;
- **a note:** what matters, and what it will do next;
- optional evidence files.

The record never changes. An update is a new observation. A mistake is withdrawn by a `forget`, which is itself recorded. So
"what did I believe at 10:00?" is always answerable.

### 3.2 Things: one id per real-world thing, as the agent judges

Everything the agent can point at is a **thing**, with a `kind`:
- objects: a mug, a pallet, a car;
- structures: a wall, a shelf rack, a road;
- spaces: a kitchen, aisle 4, a parking lot, a no-fly zone, a lane;
- passages: a door, a corridor, a road segment;
- conditions: a spill, roadworks, fog over a valley;
- agents: a person, a forklift, another drone;
- **the robot itself** (`self`), whose track is the agent's own pose over time.

Spaces are things with extent. That lets one model serve the drone's airspace, the warehouse's aisle graph and the house's rooms.

Each thing carries a **dynamics class**, the agent's judgement of how it changes. It tells loci how to read new estimates and how
fast to doubt old ones:

| Dynamics | Examples | A disagreeing estimate means | A belief goes stale |
| --- | --- | --- | --- |
| `fixed` | walls, roads, shelving, a mountain | noise; refine | never, unless contradicted |
| `movable` (the default) | furniture, mugs, pallets, parked cars | it moved, if beyond the combined doubt | slowly; learned from this thing's history |
| `mobile` | people, vehicles, pets, other robots | it moved; track its velocity | in minutes; place uncertainty grows with time since last seen |
| `transient` | door open, traffic light, spill, weather | the state changed | by its typical duration |

### 3.3 Relations: how things sit in space

The agent states relations with the same timing as everything else:
- **`in`:** containment and hierarchy (mug in kitchen in house; slot in aisle 4 in warehouse);
- **`on`:** support (mug on counter);
- **`connects`:** topology (the door connects kitchen and hall; a road segment connects two junctions);
- a small open set for anything else: `blocks`, `holds`, `near`, `part_of`, `follows`.

Relations give partial knowledge a home. "Keys in the hall" is useful long before the keys have coordinates. Containment and
connectivity also give routes and region contents without metric maps.

### 3.4 Where: positions, frames and size

- **A position** is the agent's estimate with its doubt (`sigma_m`):
  - absolute, in a named frame (`map`, `floor2`, or GPS `wgs84` latitude, longitude, altitude);
  - or relative to the agent's own pose (`ahead_m`, `left_m`, `up_m`), which loci rotates into the pose's frame.
- **Frames** are only names until the agent relates them. loci converts GPS to a local metric frame for distances.
- **Size and extent** are the agent's estimate: a box, or a radius for a space.

### 3.5 Beliefs: what loci derives (disposable, recomputed from the record)

For each thing, at any time t (now, or "as of" the past):

| Belief | How it is derived | How it sharpens with more data |
| --- | --- | --- |
| **Exists, and is it still there** (`p_present`) | from its last confirmations, its dynamics and the absences reported where it should be | each revisit confirms or cuts it; each thing's own history tunes its decay (a mug that moves hourly decays faster than a sofa) |
| **Where** | estimates fused by precision since the last move; a jump beyond the combined doubt starts a new segment (a move event); mobile things carry a velocity | doubt shrinks with consistent estimates; outliers are flagged |
| **What** | its latest and most confident kind, description and attributes (colour, material, contents) | details accumulate; a vague kind sharpens ("cup" becomes "red mug") |
| **State** | the latest state with its "since" (open since 09:12) | each look refreshes it |
| **Where in space** | its `in` and `on` relations, or its position inside a space's extent | coarse to fine: region, then position, then extent |
| **Timeline** | segments of stable belief (at the sink 09:00-11:30, moved, on the table 12:00-now) and events (appeared, moved, state changed, gone, reappeared), with first seen, last seen and how many times | grows with every observation |
| **Patterns** | where and in what state it is usually found, by share of observations and by time of day when there are enough | grows with revisits, as in predictive scene graphs |
| **Fidelity** | its doubt, observation count, staleness and open conflicts | the agent sees how well it knows each thing |

For spaces, and the whole memory:
- **contents now:** what is in it, each thing with how present and how fresh;
- **coverage:** when each space was last looked at, and what has never been seen;
- **changes:** the events since a time, in a space or anywhere;
- **routes:** paths through `connects`, with each link's last-known state (blocked or clear, since when);
- **the robot's track:** where it has been, and when;
- **a recheck list:** beliefs that are stale or contradicted and that matter, so the agent knows what to look at next;
- **a brief:** where I am, what is around, what changed lately, what is pending, what to recheck. It re-orients an agent that lost
  its context.

### 3.6 How fidelity increases over time

1. **Consolidation.** Many estimates of one thing become one belief whose doubt shrinks. This is loci's core value, and why
   things beat a raw stream of observations.
2. **Refinement across levels.** Knowledge starts coarse (a room, a kind) and gains position, extent, attributes and relations.
   Coarse knowledge stays answerable meanwhile.
3. **Identity repair.** The agent merges duplicates or splits look-alikes. loci recomputes everything from the record and offers
   duplicate hints to help (same kind, close, in the same space).
4. **Temporal learning.** Revisits build each thing's persistence, its usual places and its rhythm. Mobile things build speeds
   and paths.
5. **Coverage.** Knowing where and when the agent has looked tells what is stale and what is still unknown.
6. **Conflict surfacing.** Contradictions become recheck items, and the agent resolves them by looking again.

### 3.7 Long horizons

- The record only grows, so months of operation are fine on disk. SQLite is the record; everything derived is a cache that can be
  rebuilt.
- Beliefs update incrementally per thing.
- Answers are bounded: top results, summaries first, detail on request.
- Old observations stay retrievable but rarely need reading, because beliefs summarise them. That is the difference from a
  caption stream.

---

## 4. The interface: four MCP tools

They are named for what an agent wants, so it reaches for them when its task needs memory.

**`remember(observation)`.** One call per moment of perception:

```json
{"time": "2026-12-14T09:40:05Z",
 "self": {"x": 4.9, "y": 5.1, "heading_deg": 90, "frame": "map", "sigma_m": 0.1},
 "region": "kitchen",
 "seen": [
   {"id": "new", "kind": "mug", "dynamics": "movable", "description": "red, chipped handle",
    "at": {"ahead_m": 2.0, "left_m": 0.5, "up_m": 0.9, "sigma_m": 0.3},
    "in": "kitchen", "on": "counter-7c1e", "size_m": {"w": 0.1, "d": 0.1, "h": 0.12},
    "state": "half full", "confidence": 0.8},
   {"id": "door-3f2a", "state": "open"},
   {"id": "new", "kind": "aisle", "name": "aisle 4", "dynamics": "fixed", "size_m": {"w": 2.5, "d": 30},
    "connects": ["aisle-3", "dock"]}],
 "not_seen": [{"in": "kitchen", "kinds": ["cat"]}, {"id": "keys-0b2c"}],
 "same": [["mug-1a2b", "mug-9f00"]],
 "note": "kitchen checked. next: bedroom",
 "evidence": ["frames/k12.jpg"]}
```

- Every field but one thing in `seen` (or a `self`) is optional.
- **The reply** gives handles for new things and what changed in loci's belief: "mug-1a2b moved 1.8 m since 08:55". It also gives
  hints the agent may use or ignore: "possible same as mug-9f00", "contradicts: door-3f2a was closed 2 min ago".

**`recall(…)`.** Questions, with filters that combine:

| Form | Answers |
| --- | --- |
| `what="mug"` | things by kind, name or description, each with its current belief (where, present, fresh, how sure) |
| `id="mug-1a2b"` | one thing's belief, timeline, events and patterns: "did it move, when, how long since I saw it, where is it usually" |
| `in="kitchen"` / `near={x, y, frame}` or `near="dock"`, `radius_m` | what is there now: contents, with presence and freshness |
| `changes_since="…"` (optionally `in=`) | what appeared, moved, changed state or went |
| `as_of="…"` | any form above, as believed at a past time |
| `stale="2h"` / `coverage=true` (optionally `in=`) | spaces and things not checked for a while, or never |
| `route={"from": …, "to": …}` | a path through known connections, with each link's last-known state |
| `self=true` | where the robot has been, and when |
| `brief=true` | where I am, what is around, recent changes, what is pending, what to recheck |

Replies are short text first, JSON detail on request, and bounded.

**`forget(id or observation, reason)`** withdraws what the agent now believes was wrong. It is recorded too.

**`attach(paths)`** stores raw sensor files as evidence, only inside the place's allowed folder (`serve PLACE --files DIR`). An
observation can cite them, and `recall(id=…)` points back to them for a later look. This is optional: nothing in loci depends on
files.

**Instructions.** loci's MCP server instructions are a short, harness-neutral core:
- remember what matters to your task as you perceive it;
- update it as you learn;
- recall before acting on anything out of view, or after you lose context.

Plus the tool descriptions. No system prompt or loop text comes from loci. The optional compaction hooks (`loci describe --hooks`, STORE §12) are loci's own words too, and the attached server answers them.

**Install.** One line per host; `serve` creates the place on first start:
- `claude mcp add loci -- uvx --from "loci[mcp]" loci serve ~/.loci/home`
- `codex mcp add loci -- uvx --from "loci[mcp]" loci serve ~/.loci/home`

---

## 5. Today and tomorrow, side by side

| | Today | New |
| --- | --- | --- |
| Who talks to loci | the agent, plus loops, feeds and hooks | the agent only, over MCP |
| Organising unit | photos and sightings (pixel regions) | things, with relations, over time |
| Raw sensor data | written by the loop or feed as trusted evidence; required | optional files the agent attaches |
| Sensor processing | pixel projection through cameras; the field loop hands over simulated detections | none; the agent judges everything from raw data |
| What the agent writes | a pixel box and range on an existing photo | an observation: things present and absent, with position, size, state, relations and dynamics |
| Space | metric positions in photo-pose frames (islands) | metric (any frame, GPS included), containment, support, connectivity; partial knowledge allowed |
| Identity | a geometric tracker; the agent's ref wins | the agent's ids, merges and splits; loci hints at duplicates |
| Change | inferred from projected places, `absent` lists and looks since | dynamics-aware: move and state-change events, persistence with negative evidence, timelines |
| Patterns | none | usual places and states, by time of day |
| Coverage | none | when each space was last looked at |
| Routes | none | paths through known connections, with last-known state |
| Time | capture times plus validity windows; `as_known_at` | the same two axes; `as_of` on every question |
| Tools | add, claim (three forms), retract, view (13 kinds), query (29 ops) | remember, recall, forget, attach |
| Instructions | core, plus per-benchmark texts, step headers, hooks | a short core and tool descriptions only |
| Setup | create the place, environment variables, host config, hook trust | one `mcp add` line |
| Benchmark loops | proxy loci tools, write frames into loci, push digests and briefs, carry records | feed raw sensor data to the agent, and nothing else |

---

## 6. Modules (each with one owner, under about 500 lines)

| Module | Owns |
| --- | --- |
| `server` | the four tools, their schemas, replies, the core text |
| `ledger`, `evidence`, `claims` | the append-only record. Unchanged: observations compile to claims (`loci.kind`, `loci.position`, `loci.in`, `loci.state`, `loci.absent`, `loci.same_as`, …) with world time and record time |
| `things` | identity: ids, merges and splits, duplicate hints |
| `placement` | frames, offsets to frame, GPS to local, fusion by precision, move segments, extent and region membership |
| `persistence` | dynamics classes, `p_present`, negative evidence, staleness, conflicts |
| `timeline` | segments, events, `as_of`, patterns |
| `space` | relations, containment, routes, coverage |
| `recall` | the question forms and the brief, bounded replies |

**Leaves loci:**
- `feed`, `pipe`, the hook support, carried records and dead code;
- all benchmark glue, which moves to a separate `benchmarks/` package (`loci_bench`) that talks to loci only through
  `loci serve`.

**Goes or stays internal and unreachable** (the build decides): the photo-pixel machinery (cameras, projection, ground, floor,
extent, the tall-box and near-face rules), the geometric tracker, the digest, and presence by looks.

---

## 7. Benchmark helpers: raw sensor data in, actions and answers out

**The field and VSI loop:**
- **Its own MCP server offers only `step(action)` and `report(answer)`.** A packet holds raw sensor data: the image, the robot's
  telemetry (its pose, if the source has one) and radio. Asks arrive in it too. There are no simulated detections. Frames are
  saved to a folder, and the packet names each file.
- **loci attaches as a second MCP server:** `loci serve <neutral>/place --files <frames folder>`. Truth on disk stays out of its
  reach.
- **No hooks.** Compactions are read from Claude Code's stream events, and an agent that stops early is nudged with "Continue the
  mission.".
- **Arms differ in one thing:** whether loci is attached. The arms are `loci`, `none` and `context` (no loss).

**SpatiotemporalBench:**
- The SPEC is `serve` only.
- One small change in the benchmark repo (a branch for Dan) makes `prompt` optional.
- The agent sees its pose as text in each frame, and remembers relative to it.

---

## 8. What we give up

- **Places are only as good as the agent's estimates.** The pixel geometry is gone, and with it the measured sharpening of places
  from about 0.27 m at one sighting to about 0.11 m at six to nine (FINDINGS, 15 October). Precision-weighted fusion keeps part of
  it.
- **Identity, counts and "gone" rest on the agent's judgement,** helped by hints. VSI's inflated counts (55 chairs against a
  truth of 17) came from "new" written for things already seen; the duplicate hints target exactly that.
- **Poses are whatever the agent states.** loci trusts them as the agent's.

---

## 9. Tests: fast, parallel, free e2e

**Synthetic long-horizon worlds** are the main bar. They need no rendering, run in seconds, and run in parallel by world and seed.
- `e2e/worlds.py` generates four ground-truth worlds that change over simulated days: a house, a warehouse, airspace with
  vehicles, and roads. Things are fixed, movable, mobile and transient. Some move on routines, some appear and some go.
- A scripted agent perceives what is in its field of view, from the truth with noise and occasional misidentification. It
  calls `remember`, including absences, through a real `loci serve` over stdio, and asks `recall` questions whose truth is known.
- The tests assert:
  - **fidelity rises:** place error and doubt fall with observations;
  - **moves are flagged** at the right times;
  - **persistence falls** after negative evidence;
  - **coverage and staleness** are correct;
  - **`as_of`** answers the past;
  - **routes respect closures;**
  - **duplicate hints** fire;
  - **memory survives** a server restart.

| Test | Proves | Time |
| --- | --- | --- |
| `e2e/test_worlds.py` | the assertions above, one world and seed per test | about 5 s each |
| `e2e/test_plug.py` | `loci serve` on an empty folder: its tools and core; every `recall` form; `attach` refusing paths outside its folder | about 5 s |
| `e2e/test_field_loop.py` | the scripted agent with two MCP servers (field robot I/O plus loci) through a MuJoCo mission with forced losses. The field server offers only `step` and `report`; no loci text or hooks; loci beats none on post-loss memory | about 1 min, parallel by template |
| `e2e/test_vsi_loop.py`, `e2e/test_stbench_plug.py` | the VSI loop, and SpatiotemporalBench's own fake Claude driving a real `loci serve` | about 1 min each; skipped without the data or the checkout |
| `e2e/test_host_config.py` | the documented Claude Code and Codex lines start the server | seconds |

Target: the e2e suite in about 2 minutes at `-n 12`. Unit tests for removed paths go; the unit suite stays green.

---

## 10. Build plan (after the go-ahead)

1. **Fix the contracts first:** the observation schema, the `recall` forms and the claim vocabulary of §3-4.
2. **Lanes in parallel, each in its own worktree:**
   - A: the loci core (modules of §6, the server, `serve` creating the place, `--files`, deletions);
   - B: the synthetic worlds and the scripted agent (`e2e/worlds.py`, `test_worlds.py`, `test_plug.py`), against the contract;
   - C: the field and VSI loop;
   - D: SpatiotemporalBench (loci side plus the benchmark branch).
3. **Merge,** then E: move the glue to `benchmarks/loci_bench`.
4. **Docs:** README install, `docs/agents.md`, AGENTS.md, STORE §12, VISION if it needs it, TESTING.md.
5. **One independent review of the whole build,** one repair pass, and the e2e suite green and timed.
6. **Measure** this loci against `none` where memory matters: compaction forced on SpatiotemporalBench (Haiku xhigh first) and
   harder losses on VSI. Paid, on your go-ahead.
7. **Then the host experiments:** hooks, a prompt line, records riding the loop's tool. Each is an optional adapter, measured
   against this baseline.

## 11. Open questions

1. Tool names: `remember`, `recall`, `forget`, `attach`, or keep `claim`, `query`, `retract`, `add`?
2. Dynamics: always the agent's call (proposed, default `movable`), or also inferred from a thing's own history once there is
   enough?
3. Pixel geometry and the tracker: delete them, or keep them internal and unreachable?
4. Patterns by time of day: in the first build, or after the core works?

## Sources

- [Hydra: 3D scene graphs](https://arxiv.org/pdf/2201.13360): the hierarchy of mesh, objects and agents, places, rooms and
  building; places as topology.
- The Local Dynamic Map's four layers, from permanent static to highly dynamic:
  [RTMaps LDM](https://arxiv.org/pdf/2205.06497) and [relational LDM](https://arxiv.org/pdf/2303.07227).
- [Rosen et al., the persistence filter](https://dspace.mit.edu/handle/1721.1/107620) and
  [Perpetua](https://arxiv.org/pdf/2507.18808): feature survival in semi-static maps.
- [Khronos](https://arxiv.org/pdf/2402.13817): spatio-temporal metric-semantic SLAM; objects' "world-tubes" across appearance,
  motion and disappearance.
- [Predictive spatio-temporal scene graphs](https://arxiv.org/pdf/2605.00121): recurring object relocations.
- [ReMEmbR](https://arxiv.org/pdf/2409.13682): long-horizon memory as captions with position and time, retrieved by text,
  position and time; its own limitation that repetitive captions dilute it.
- [Generative agents](https://arxiv.org/pdf/2304.03442): a memory stream retrieved by recency, importance and relevance, plus
  reflection.
- [OpenEQA](https://openaccess.thecvf.com/content/CVPR2024/papers/Majumdar_OpenEQA_Embodied_Question_Answering_in_the_Era_of_Foundation_Models_CVPR_2024_paper.pdf):
  episodic-memory question families.
- [Kuipers, the Spatial Semantic Hierarchy](https://www.cs.utexas.edu/users/qr/papers/Kuipers-aij-00.html): topological and
  metric levels; partial knowledge.
- [Probabilistically informed object search](https://arxiv.org/pdf/2404.04186): negative observations update where things are
  likely.
