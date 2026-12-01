# loci end to end

`e2e/` is the acceptance bar of the plug-and-play loci (BUILD-PLAN §7): free, model-free checks of the real `loci serve` over
stdio, played by scripted agents. Nothing here calls a model or the network. A free check guards a contract; a statistic swept
over seeds is a measurement, so it runs as a script or in the benchmark.

```sh
uv run --group e2e --group dev pytest e2e -q -n 12      # about a minute (never --dist loadscope)
uv run --group e2e --group dev pytest e2e/test_worlds.py e2e/test_plug.py -q -n 4    # the memory itself
uv run --group e2e --group dev pytest e2e -q -m truth -n 4                           # pure checks of the worlds, no server
```

pyproject sets `-n auto --dist loadgroup`. A group of tests that share an expensive fixture carries
`@pytest.mark.xdist_group(...)` and runs on one worker; `-n 0` runs serially.

## What is here

| File | What | Budget |
| --- | --- | --- |
| `loci_stdio.py` | the one way to talk to `loci serve`: `serve_argv` (`recorded=True` for the agent's server of stage 1b), `connect`, `Session.call`, `run` | |
| `worlds.py` | four synthetic worlds, deterministic per `(world, seed)`: house, warehouse, airspace, roads | |
| `world_agent.py` | the scripted noisy agent: `play(world, place)` drives a real server and returns a `Run` | |
| `world_questions.py`, `world_run.py`, `world_schema.py`, `world_stub.py`, `world_judge.py` | what the agent asks and when; what a run keeps; the JSON Schema checker; a stand-in server for the `truth` tests; how the tests read a run | |
| `test_worlds.py` | 13 acceptance tests (A to M) over 8 runs, plus the `truth` tests | 20 s a run |
| `test_plug.py` | the plug-and-play contract: place creation, the four tools (no `attach`), core text, every recall form, errors, a look's files by content and `view` byte for byte, re-annotation, forget | 6 s |
| `test_plug_paths.py` | the paths units alone guarded before: a yawed and a moved space, `forget` by id, the recorded role's forget beside a loop server (`serve_argv(..., producer="loop")`), the CLI round trip, the explorer read-only | 10 s |
| `test_pictures.py` | 23 tests of the map picture (`view {map: true}`) through a real `loci serve`, one scenario played once per worker: one `image/png` of three panels (the top square, the side strips under it cropped to what they draw) whose header equals `data.image`; a yawed bench's projected width in both side strips; the pose drawn with no body, with no yaw and when centred on a thing; the track shaded by time; the view fan and the free space; labels on a white box clear of every mark; no fog when no sensor is stated; a thing believed gone drawn dashed and faint; a tiny `radius_m` drawn quickly; every mark's pixel computed from the planted positions and the reply's scale, panels and centre, read by a PNG decoder written in the test; the robot's own axes, a thing's and a look's map axes; the side panels' heights and the floor for a thing with no height; fog; all of it without `radius_m`; `as_of`; a space as an outline; what is left out counted and named; every handle in the text round-trips as `recall {id}`; the same bytes twice and from the recorded server; refusals (`one_target`, `invalid_field`, `unknown_thing`, `unplaced`) and an empty place (one line, no image) | about 13 s of worker time, in the `pictures` group | about 13 s |
| `test_look_note.py` | 8 tests of the look note: the loop's server (`--producer loop`) and the agent's (`--recorded`) on one place, tiny PNG frames; no line before a marker; the line after one names what memory placed in the cones, nearest first, not what lies outside; a thing never re-annotated is listed once per context; a new marker lists again what was not annotated since it; a restarted loop server lists once more; the recorded role never shows it and `context` with `look` or in the recorded role is refused; more than three things are three and a count, then the rest; a look with no pose says `unknown` once; the headline's cone clause leaves out what the note names | about 8 s of worker time, in the `look-note` group | about 8 s |
| `test_recorded_calls.py` | 8 tests of the calls the logs of real runs show the agent making, through the loop's server and the agent's (`--recorded`) on one place: no `detail` offered and one still answered; `forget` by a look's file name, naming the look, then saying how to undo; `recall id` of a look (legend, no image); `near` self and `self` with `what`; a list of alternatives answered in part; `brief` beside an id; the path in `self`; a handle from the kind, the name searchable, a search in another word listing what is remembered; a host's compaction hooks answered by an unlisted tool | about 5 s of worker time, in the `recorded-calls` group | about 5 s |
| `test_view_cli.py` | 6 tests of `loci view` and the brief's map line through real processes: the look's file written as stored with the text MCP prints; `--json` leaves stdout as the data; without `--out` nothing is written and it says so; errors as JSON on stderr, exit 2; the map's PNG byte-equal to MCP's with the same text; the brief ends with the `Map:` line exactly when something is placed in `map` | about 15 s of worker time, in the `view-cli` group | 7-15 s |
| `test_field_loop.py`, `test_field_sim.py`, `test_field_scenes.py` | the field loop and its MuJoCo simulator (the simulator is `benchmarks/loci_bench/field_*.py`; the arms `benchmarks/arms/`); `test_field_loop.py` also plays the `loci-notes` arm in the `fetch_return` group (a fifth run beside the four; its added time was not measured alone) and checks one `loci.context` claim from producer `loop` per forced loss and that only that arm's packets carry `memory` | 25 s a group |
| `test_vsi_loop.py`, `test_vsi_official_scoring.py` | the VSI loop (lane C2: the loci and tape arms), skipped without VSI-Bench | 30 s |
| `test_stbench_plug.py`, `test_stbench_feed_record.py`, `test_host_config.py` | SpatiotemporalBench plumbing for the loci (1b), `loci-s1` and tape arms (skipped only without the checkout or its data), the feed's record mode against the real server (every look recorded by the loop before the reply, with its pose and the camera once) and the host install lines (lane D) | 25 s, 10 s, 10 s |
| `test_stbench_families.py`, `test_vsi_frames.py` | every question's evidence frames found again by time through loci (`recall looks`, `view`) and tape (`frames`), byte for byte: `stb_replay.py`, `vsi_frames.py` and `frames_check.py` print the per-family counts (lane D) | 60 s, 10 s |

The paid benchmark that measures an agent with and without loci is `loci_bench.field_bench`, documented in
[../benchmarks/field/README.md](../benchmarks/field/README.md) (what it measures: [../FIELD-MISSIONS.md](../FIELD-MISSIONS.md)).

## The worlds

Time starts at 2026-12-14T06:00:00Z. Truth is in local metres; the airspace's `origin` turns it into lat/lon. Each world has one
never-visited space, which the agent learns only because it sees a thing inside it and writes `in: <that space>`.

| World | Frame, span | Nodes | Moves and changes | Remembers |
| --- | --- | --- | --- | --- |
| house | map, 3 days | hall, four rooms, four doors (the bedroom door is closed all of day 3) | a mug on a daily round, keys that go missing and come back, a chair moved, a laptop that appears, a spill, a cat; `attic` unseen | 90 |
| warehouse | map, 2 days | dock, main, aisle-1 to aisle-6 (aisle-4 blocked on day 2 from 08:00 to 16:00) | 12 pallets arrive, move and leave (two are re-slotted into another aisle on day 2), two forklifts, a spill; `mezzanine` unseen | 144 (two looks at main) |
| airspace | wgs84, 12 h | waypoints W1-W6, corridors C1-C6 (C3 closed by fog until 09:00) | three drones, a balloon moved once (on day 2, inside W5), a landing pad (inside W1); `range-b` unseen | 144 |
| roads | map, 2 days | junctions J1-J6, segments S1-S7 (S3 closed by roadworks) | parked cars, moving cars, a traffic light, debris on S1; `depot` unseen | 138 |

`World.at(t)` is the truth the agent reads for what is in view; `World.changes()` lists the truth events. Fields of view, misses
(10%) and noise (range 0.05 r + 0.1 m, bearing 2 degrees, heading 1 degree, a pose sigma by world) are stated honestly: the agent
writes the sigmas it drew from.

## What the scripted agent does

`play()` stands at each stop and writes one `remember` per look: `time`, `self`, `region`, what it `seen` (a handle or `new`,
`kind`, `dynamics`, a relative `at` with `sigma_m`, `state`, `in` only for true containment, `connects` and `size_m` on first
sight), `not_seen` over its space (or a circle in the airspace), and a note. It forces 4 duplicates per run and answers loci's
`possible_same` hints with `same` or `different` from its own truth names. It asks loci about a thing after its 1st, 4th and
8th sighting in a stay, a route after each round, and the brief, coverage, stale and changes at the end of each day. Every
recall passes `as_of` = the time of its latest look, so answers are deterministic. At the end of day 1 it restarts the server
over the same place. A `Run` keeps every reply and its own log.

## The acceptance tests

Expected values come from the rule text (BUILD-PLAN §2): where a test compares loci with its own rules (spaces, coverage,
absences for `gone`, velocity points, usual places), it applies the rule to the agent's observation log. It never re-implements
fusion. Thresholds were set once on seed 1 and are frozen; seed 2 confirms.

Test C's check of `p_present` uses a persistence time worked out from the agent's own log (`world_judge.rule_tau`: the stays and
ends it saw, the gone events its absences give, repeated to the rule's fixed point), never loci's `persistence_s`. Test K asserts
that every world has observable changes on day 2 inside a space (house, warehouse, airspace and roads all do), so its per-space
part cannot be empty.

A fidelity rises, B moves are flagged, C persistence follows absences, D coverage and staleness, E `as_of` and `known_at`,
F routes respect closures, G duplicate hints fire, H restart keeps memory, I mobile velocity and growing doubt, J state since,
K changes since, L GPS answers (airspace), M usual places (house).

The `truth` tests need no server: determinism, consistent schedules, and observations that validate against
`contract.TOOLS["remember"]`. The rest play a real `loci serve`. Nothing in the worlds, plug, host-config or stbench-plug
tests skips for a missing or broken loci; only missing external data (the SpatiotemporalBench checkout and its release) skips.

## The benchmark (paid, opt-in)

`uv run --group e2e python -m loci_bench.field_bench admit | run PROFILE | report OUT` (profiles `smoke`, `scripted`, `quick`,
`full`: [../benchmarks/field/README.md](../benchmarks/field/README.md)). `smoke` and `scripted` are free; `quick` is about 15 minutes and $9 on
Haiku. Run the free checks first; a scenario the scripted agent cannot answer through loci is a loci finding, not an agent's.

## History

Before the plug-and-play rebuild (18 October 2026) this folder held the photo and pixel-geometry pipeline: the MuJoCo scenes
`rooms`, `house`, `patrol` and the time scenarios, simulated sensors and a scripted agent that fed loci photos, the ladder of
rungs, the oracle, the graders, and the interval, presence and timing scripts. They were deleted with that pipeline (git tag
`pre-plug-and-play`); their results stay in [RESULTS.md](RESULTS.md) and `../benchmarks/*.md`, and describe code that no longer exists.
