# How loci is tested

What the tests must show, which command answers which question, how long it takes, and what each test file checks. Results go in
[FINDINGS.md](FINDINGS.md) (the running record) and the result files it links to. The suites below are the ones after the plug-and-play
rebuild (18 October 2026). The tests of the store before it (the ladder, the oracle, the graders, the interval and timing scripts, 140 unit
test files) were deleted with it, and so were the memory-interface, fidelity and round-two sections of this file: they are in git at the tag
`pre-plug-and-play` (`git show pre-plug-and-play:TESTING.md`).

## Historical image access and compaction

Pair the v0.11.0 six-question apartment replay with the official long warehouse case `111dbbbcc8808289` (script `f26d84f23b684cf1`, four tasks, case frames 0–343). Build the public RGB/pose packets using the release’s camera geometry, task clocks, briefs, statuses and question schedule. Deliver up to four new frames once per pull, stopping at every question. Present the two warehouse end questions in sequence at frame 343. Grade all 15 questions, including the unanswerable one, with the official per-question reported score. Do not pool the two layouts.

Run Luna, Sol and Astra at xhigh with fresh state. In strict Loci the trusted loop creates a timestamped pose-only look, without a file, for each frame. Permit only annotations of delivered looks, recall and forget; hide view and all tape tools. The combined arm uses the identical image-free Loci setup plus a fresh real tape archive with frames and notes tools. Keep the live camera feed, shell/file tool restrictions and one-way frame cursor identical. Run tape and the read-only metric depth/YOLO arm as controls, with detections and depth computed before grading using the predicted-depth procedure below and the warehouse camera/pose. Carry over the matching short tape/detector controls from the prior experiment.

Verify each session’s native tool inventory, model and effort. Audit frame indices, image counts in successful tool returns, empty evidence tables in strict/combined Loci, and sensor-only evidence hashes in detector places. Require all question IDs exactly once. For the long comparison use the same 25,000-token auto-compaction limit in all arms. Run an additional Sol strict warehouse control with no explicit compaction trigger. Read native `compacted` events from only the matching thread. Align timestamps with frame delivery and question presentation, excluding intervals before the evidence and after the question. Request token totals and long input sequences are insufficient to establish compaction. A summary can preserve information and old RGB can remain in live context until condensed.

For the separate default-window probe, use case `8474c35587a65c70` (vacuum/2, five tasks, 1,055 frames, 82 questions), Astra xhigh and the strict feed. Use case-local frame numbers, starting at source frame 95. Stop feeding on the first request after a native compaction once any outstanding question has been answered, or at the end of the route. Verify the tool inventory, image counts, pose-only ledger, unique questions and actual native compaction event. Report the observed prefix and omit a score.

## Three models with three memory setups

Use v0.11.0 grey-remote case `0adaf8feb10a192b`, script `c9ab24472925efe6`, first 60 JPEGs. Carry over the original mission, chronologically served telemetry including the current subgoal, and six questions. Start fresh Codex sessions for `gpt-6-luna`, `gpt-6.2-sol`, and `gpt-6.2-astra`, each at `xhigh`. In this local packet replay allow up to four frames per pull, stop for each question, accept one successful answer per question and run to the end. Restrict agent tools to the replay and the assigned memory. Keep the grader and gold outside the agent-facing server. No forced compaction.

For RGB with Loci, create a fresh place, let the robot loop store each delivered image with pose, clock and camera mount, and offer the recorded-role Loci tools. For RGB with tape, deliver the same images and offer only the tape frame and note tools. For detector-only, progressively write the same-frame outputs of the local YOLO and depth procedure below, robot pose, raw JSON box records and full 16-bit millimetre depth PNGs into a new Loci store. Reuse the 0.60 m tracker. The model gets read-only recall and measurements from committed records: each box, confidence, centre depth, estimated map XYZ, an 8×6 sampled depth grid and optional exact pixel probes. Disable RGB and visual feedback, tape and agent writes. Verify the frames served are exactly 0–59, all six question IDs match in order, detector tools return zero images, the detector evidence hashes match the inputs, and only the sensor producer writes those stores.

Check the scorer against archived v0.11.0 answers, including harmful-error penalties. Report the arithmetic mean of all six official reported scores with each case’s six scores and abstentions. All six questions have answerable gold. Time from a question being served to its accepted submission. Each model–setup cell is a single session with concurrent service load. This replay is separate from the dev-19 scorecard.

## Question and frame latency

For questions use the frozen stage 1b Sol dev-19 scorecard. Join the memory question IDs to the Loci and tape call journals by case and question ID. Keep single-question `served.ask.labels` turns with a successful `submit_answer` in both arms. Subtract the monotonic event times, including the model, lookups and any work before submission. Include every answer outcome. Report the median per arm and the inclusive 25th and 75th percentiles over the paired questions.

For frames use the grey-remote apartment case and procedure below. Verify the original JPEG hashes against the served images in the stage 1 Sol journal. Select frames whose initial successful image write includes a note, object or region while that frame is current. Measure frame served to the logged write. For local vision, warm both models with five frames and then replay all 60 JPEGs sequentially three times. Include JPEG decoding, box postprocessing, inference, GPU synchronization, the return to CPU and depth patch sampling. Exclude saving diagnostic maps and tracking. For bare storage, start an initialized stdio MCP server on a fresh place for each pass, warm it with a note and time each successful image, time and pose write through its reply. Pool the local timings on the same selected frames. Model and server startup are outside the local clocks.

## Apartment detector and depth replay

An optional single-case diagnostic on the public SpatiotemporalBench v0.11.0 apartment script `c9ab24472925efe6`, case `0adaf8feb10a192b`, frames 0–59. Feed RGB to the [YOLO26s FP32 ONNX export](https://huggingface.co/onnx-community/yolo26s-ONNX) (640-square bilinear resize, RGB divided by 255, sigmoid class confidence ≥ 0.25, same-class NMS at 0.70 IoU) and [Depth Anything V2 Metric Indoor Small](https://huggingface.co/depth-anything/Depth-Anything-V2-Metric-Indoor-Small-hf) (standard image processor, bicubic upsampling, native metres).

Take the median of the 5 × 5 depth patch at each box centre and unproject it with the benchmark camera geometry and reported pose. Append the image, timestamp, pose, detected class, confidence and map position to a fresh place. For association, process by confidence descending and reuse the nearest same-class handle whose last position is within 0.60 m, once per handle per frame. Use 0.30 m as the assumed positional sigma. Keep the simulator data off this write path.

Grade using the visibility box of the scripted grey remote (`E0051`) at IoU ≥ 0.50. Count every frame with visible target pixels in the denominator. Compare each predicted depth image with valid planar simulator depths (millimetres converted to metres, zero masked, no rescaling). Report the median of per-frame median absolute errors. At the last case timestamp query both this place and the public Sol replay for `remote`. Compare the latest match in each to the scripted final placement in 3D metres. This procedure measures capture, geometry and the chosen association rule together. [Recorded result](FINDINGS.md#1-december-2026--yolo-and-indoor-depth-on-the-apartment-replay).

## What loci has to prove

[VISION.md](VISION.md) §8: an agent on a mission, using loci, gets correct, calibrated spatio-temporal answers faster and more cheaply than
without it, and its memory grows from uncertain to certain as data arrives. Three kinds of test serve it:

| Kind | Question | Model in the loop | Where | Cost |
| --- | --- | --- | --- | --- |
| Unit | Does each rule do what it says? | none | `tests/`, `benchmarks/tests/` | free, seconds |
| Acceptance (e2e) | Does loci, through its own MCP interface, behave as the contract and the belief rules say, over long synthetic horizons? Does the plumbing of every benchmark hold? | none: a scripted noisy agent | `e2e/` | free, about a minute |
| Measurement | Does an agent with loci answer a mission's questions better than the same agent without it, after losing its context? | Claude Code or Codex | `benchmarks/` (`field_bench`, `vsi_bench`, SpatiotemporalBench) | paid, on explicit request |

## Distribution checks

Build with `uv build --no-sources`. The distribution job installs the wheel into an empty environment, exercises the CLI and checks the bundled browser modules. It installs the source archive with the MCP extra in a second environment, starts the installed server over stdio and writes and recalls a mug. The Linux and Windows jobs use the supported minimum Python and a newer interpreter. [CI workflow](.github/workflows/checks.yml).

The benchmark tests also move a registry into a temporary directory and read its relative run paths there. They also verify a missing archive preserves the published table and a complete registry writes beside itself. For the public apartment replay, compare the final things, their states and their positions to the archived run, and check the complete track and the remote’s sighting times. The example deliberately omits source images.

## Principles

- **loci stands alone.** Its gates run on its own tests and synthetic worlds, with no benchmark installed. The benchmarks talk to loci only
  through `loci serve` (`benchmarks/tests/test_boundary.py`).
- **Test one thing at a time.** Keep loci's measurement, the agent's use of it, and the realism of the simulator apart.
- **Truth only in the graders.** Nothing the robot, loci or the agent sees reads the truth. The scripted agents read what the simulator
  would show a detector, with noise, and never question truths, things or trails.
- **Free before paid.** Check the infrastructure and run the scripted baseline first. Input and execution failures are fixed before any model
  result is interpreted.
- **Every number with its doubt.** Report error and interval coverage together.
- **Report results as they are.** Tolerances are fixed before a run (the worlds' thresholds were set once, on seed 1, and frozen). A baseline
  that wins is a finding. Record failures in FINDINGS.md too.
- **Do not test** loci's own identification, the agent's control skill, or recall against a dataset's label list (VISION §8).

## The fast loop (18 October 2026)

| Question | Command | Wall | Cost | What it can conclude |
| --- | --- | --- | --- | --- |
| Do the contracts and belief rules hold? | `uv run pytest -q` (parallel by default) | about 35 s | free | 1,667 tests: record, contract, edge rules, observation, memory, server, CLI, every belief rule, the raster and the view forms, the docs, and the benchmark glue. Not accuracy |
| Does loci behave through MCP over long horizons, and is every benchmark's plumbing wired? | `uv run --group e2e --group dev pytest e2e -q -n 12` (never `--dist loadscope`) | about 1 min at `-n 12` | free | 364 tests: four worlds on two seeds, the plug and its paths (a yawed and a moved space, `forget` by id, the recorded role's forget, the CLI, the explorer), the map picture, the look note, `loci view`, the field loop (with the `loci-notes` arm), the simulator, VSI and SpatiotemporalBench plumbing, the host install lines |
| Do the worlds still pass after a rule change? | `uv run --group e2e --group dev pytest e2e/test_worlds.py e2e/test_plug.py -q -n 12` | about 15 s | free | the acceptance bar for the belief rules |
| Is the field benchmark pipeline wired? | `uv run --group e2e python -m loci_bench.field_bench run smoke --arms loci` (and `--arms tape`, `--arms loci-notes`) | about 20 s | free | plumbing only: forced losses, compactions logged, the scripted agent re-reads loci; `loci-notes` marks each loss and carries the `Memory here` line in packets (the scripted agent ignores it). Not a measurement |
| Which tasks may be measured? | `... field_bench admit` | about 8 min | free | which tasks are solvable, unearned by inaction and discriminating. Re-admitted under the new loop on 18 October: 30 of 60 |
| Does a store or code change help a noisy writer? | `... field_bench run scripted --arms loci,VARIANT.toml` | about 2 min | free | a filter, not uplift |
| Does a variant help a live agent after it loses context? | `... field_bench run quick --arms loci,VARIANT --allow-paid --budget-usd 15` | about 15 min | about $9 | a difference of about 0.2 post-loss memory at the first look; `none` must rank below `loci` |
| Is the VSI tier wired? | `uv run --group e2e --group vsi python -m loci_bench.vsi_bench run vsi-smoke --arms loci,none,context` | about 40 s | free | plumbing only (a blind scripted agent). `e2e/test_vsi_loop.py` plays it and checks the subset against the local VSI-Bench |
| Does loci score VSI rows as VSI-Bench does? | `uv run --group e2e --group dev pytest e2e/test_vsi_official_scoring.py -q` | about 20 s | free | `vsi_score` against the official functions, taken verbatim from the read-only clone (`$LOCI_VSI_EVAL`); skipped without it |
| Does loci's server run under SpatiotemporalBench's runner? | `uv run --group e2e --group dev pytest e2e/test_stbench_plug.py -q` | about 12 s | free | the benchmark's fake Claude drives a real `loci serve` on two cases; skipped without the checkout and release data |
| What did every benchmark run score, and at what tokens, time and cost? | `uv run --group e2e --group vsi python -m loci_bench.scoreboard --write` | seconds | free | `benchmarks/scoreboard.md`, from `benchmarks/runs.toml` |
| Does a paid run answer anything? | `field_bench` / `vsi_bench` with `--allow-paid --budget-usd N` | minutes to hours | dollars | the measurement; benchmarks/README.md |

Measured on 18 October 2026 after the write-path fix (Windows, 12 workers): units 1,087 passed in 36-42 s; e2e 227 passed in 64-68 s,
none skipped (after the whole-build review's repair: units 972 in 23-24 s, e2e 225 in 51-54 s); `smoke` 4 of 4 runs complete (post-loss memory 0.851). Before the repair: units 907, e2e 216. The
long tests (400 keyframes) run only when Dan invokes them (`--long`).

## The e2e speed change (7 November 2026)

The free e2e suite had grown to 294 tests and 414 worker-seconds, 80-117 s at `-n 6` on the test host (the 3-minute ceiling was never at risk, but
a contract check should answer in a minute). The same 294 checks now run as 297 tests in 51-65 s at `-n 6`. Every check is kept; what moved is where
the time went. Each change, and why the faster form checks what the slow one did:

| Change | Before | After | Why the check is the same |
| --- | --- | --- | --- |
| `test_field_loop.py`: a template's four arms play at once (`run_all(workers=4)`) | 47-59 s a template group at `-n 6` | 20-24 s | the runs share nothing (their own folders, servers and places) and every test reads the same folders; this is how the benchmark plays them |
| `test_field_loop.py`: the four arms' field servers are opened together in one task group | about 5 s a template (not timed alone) | not timed alone | the same four sessions, listed and compared one by one afterwards; each run's neutral folder is still removed in a `finally` |
| `test_field_loop.py`: the "scripted loci beats scripted none on post-loss memory" check reads each template's own play instead of replaying all 16 runs in its own worker | 31 s, one test | no extra play, four tests | per template strictly above implies the old claim (at least 3 of 4 strictly, and on the mean); it is the stronger check, and the margins are wide (loci 0.91-1.00, none 0.00-0.07) |
| `vsi_video`: FFmpeg frame threads | package build 16.1 s | 3.7 s (scratch timings, unloaded) | the same frames in the same order; `benchmarks/tests/test_vsi_video_threads.py` builds a floor package with and without the threads from a real VSI-Bench video and compares every file byte for byte (skipped without PyAV or the dataset) |
| `vsi_bench.ensure`: stale packages build at once | 3.7 s | 2.4 s (scratch timings) | each task writes its own folder; it also speeds the paid `vsi-run`'s first build |
| `e2e/vsi_played.py`: the smoke plays at `workers=12` (the CLI's default for `vsi-smoke` stays 4) | 13.9 s | 10.5 s (scratch timings) | the nine runs of the loop plan play in one wave; nothing they read changed |
| `test_vsi_frames.py`: the smoke's three videos are checked at once, one server each | 12.5 s | 4.3 s (alone, `-n 0`) | the same lookups on the same run folders, the needs joined in task order |
| `test_stbench_plug.py`: the four evals (loci, loci-s1, tape, reference) run in a thread pool | 39-56 s setup | 17-22 s setup | each eval has its own folder, plan, fake home and out; the checkout is only read |
| `conftest.py`: the long xdist groups (`vsi`, `stbench`, `field-*`, `stb-families-*`) are collected first | median 95 s over three runs | median 80 s | three interleaved runs with and without it at `-n 6` (off 101, 79, 95 s; on 81, 80, 76 s) on a machine other suites shared: kept because the median improved, but the noise is as large as the gain |

Measured at `-n 6` (Windows, 24 cores, other lanes' suites running on the same machine, so the wall times vary by 20 s from run to run): before 117.6, 93.6
and 112.6 s (294 tests); after 65.4 and 51.0 s (297 tests; 81, 80, 76 and 82 s in the four earlier runs, taken while the machine was busiest). The
slowest groups after: the VSI group (about 25 s, the smoke plus its frame checks), the four field templates (20-24 s each), the stbench plug setup
(about 21 s), then the four stbench families (7-11 s) and the eight worlds (7-8 s). Units: 1,598 passed at `-n 4` (the new byte-equality test costs 8 s).

On the joined architecture branch (Step 0 and lanes A-E, 7 November): e2e 297 passed in 61 and 64 s at `-n 12` (before: 68 s), units
1,620 passed in 41 s at the default `-n auto`, both while another project's simulator held the 24 cores at 100%. The slowest tests at
`-n 12` were the four field-server checks (29-34 s each, one per template), the VSI frame check (33 s) and the stbench plug setup (31 s):
the suite's floor is now its longest single test, not its sum. `field_bench run smoke` gave the same scripted loci row as at Step 0
(post-loss memory 0.931, every column equal but seconds), and the tape arm completed.

After the review's repair pass and the extent memo (the delivered `arch/simplify`): units 1,635 passed in 32 s; e2e 304 passed in 53
and 61 s at `-n 12`. Under heavy load (other sessions' suites, about 70-90% CPU) one e2e run had one failure that passed on rerun, and
`test_run_fits_its_budget` (a 20 s wall-clock budget a world run) went over once at 21.2 s: a load-sensitive check by design.

## Stage 1: the ledger of looks and the mental map (19 October 2026)

The checks added with LEDGER-AND-MENTAL-MAP.md's stage 1, and what each concludes. Measured on 19 October 2026 after the review's repair
(Windows): units 1,461 passed in about 60 s at `-n 6`; e2e 246 passed in about 80 s at `-n 12`, none skipped; ruff clean;
`loci describe --markdown` equal to docs/reference.md.

| Question | Command or file | Wall | What it can conclude |
| --- | --- | --- | --- |
| Does a look write as §3.1 says? | `tests/test_look_write.py`, `test_looks.py`, `test_read_as.py`, `test_clock.py`, `test_box.py`, `test_write_path.py` | seconds | the ledger of looks, poses in every form, the origin, the map-wgs84 join, setup and mounts, one estimate per (look, thing), the record's clock from stated times only, zone-less times as UTC, names by stem, refused pose cycles, size and yaw fusion |
| Do the frame conventions hold? | `tests/test_geometry.py` | under 1 s | yaw anticlockwise, pitch up positive, roll right side down, Z-Y-X, mounts, pinhole cones |
| Do `distance`, `looks` and the three states answer? | `tests/test_measure.py`, `test_bodies.py`, `test_cones.py` | seconds | at the `Memory.recall` boundary: each form, clear only from `free`, no recorded thing with the looks to open, unknown, a mobile thing's doubt at its last sighting; one owner of "believed, in a cone" |
| Does `view` return a look's files as stored? | `tests/test_view.py`, `test_server.py` | seconds | bytes identical, at most 2 images, ImageContent and no structuredContent over MCP, a legend judged at the look's time |
| Are stored files held to their hash? | `tests/test_evidence.py`, `test_view.py`, `test_cli.py` | seconds | the bytes synced before the rename; a damaged or missing copy put right when the same bytes arrive again and an intact one left alone; `view` withholds a damaged image and says so; `loci check` names each damaged or missing file and exits 1 |
| Is the remember reply lean and the core within its budget? | `tests/test_remembered.py`, `test_look_reply.py`, `test_contract.py` | seconds | one line, the look by its files unless they do not name it alone, new handles only, up to 3 cone items; the core at most 2,048 characters with both triggers in the first 512; the pose taught as the robot reports it; the fixed footprint under its ceiling of 10,925 characters (10,923 now; measured in the paid smoke as 2,076 tokens over `none`'s prefix, within §4's 2.5k) |
| Does the explorer serve the map read-only? | `tests/test_explore.py`, `test_scene.py` | about 25 s serially | the §5 API over real places: a moved thing at each place, `known_at` hiding later annotations, forgotten and superseded marks, a file byte for byte, 127.0.0.1 and the Host check, no write and no file created, following a live writer |
| Can every SpatiotemporalBench question family be answered through `looks` and `view`, and through `tape`? | `uv run --group e2e python e2e/stb_replay.py` (and `e2e/test_stbench_families.py`) | about 1 min | on four dev cases holding all 11 families, every question's evidence frames come back byte for byte by time (47 of 47 questions, 162 frames, both arms). The scripted agent is told which frames a question rests on: plumbing, not an agent's search |
| The same for VSI | `uv run --group e2e --group vsi python e2e/vsi_frames.py` (and `e2e/test_vsi_frames.py`) | about 1 min | 29 of 29 questions, 643 frames, both arms |
| Is the `tape` arm wired? | `field_bench run smoke --arms tape`; `benchmarks/tests/test_tape.py`, `test_frames_feed.py`, `test_stbench_spec.py` | about 20 s | the tape server (frames and notes), the SpatiotemporalBench frames feed (no frame on disk before it is served), the SPECs of both arms |
| Does the new write path refuse what the old one accepted? | `uv run python benchmarks/analysis/replay_r1.py` | about 2 min | round 1's 9,840 sol remembers replayed: no new refusal; 31 of the old 32 zone-less `invalid_time` refusals now land |
| Is the decisive run scored as §7 says? | `uv run --group e2e python -I benchmarks/analysis/stb_stage1.py --data RELEASE --cases CASES NAME=RUN ...`; `benchmarks/tests/test_stbench_stage1.py` | about 30 s | the fixed lost-evidence set and the guard, paired per case; compactions placed by served frames only; second looks that showed an evidence frame; refusals; context added a frame; one verdict line per rule, the kill rule included. Reproduces round 2's `context - none` (+0.334) on round 1's runs |
| Does the explorer show the map where the world put it? | `loci explore PLACE --no-open` in the browser pane on a synthetic world's place (e2e `world_agent.play`) and on a place of pinhole-rendered frames | minutes, by hand | things within their 95% radius of the world's truth, the time slider, a look's frame, the view-from-this-look overlay lining up; screenshots in docs/explorer/. With `fetch` delayed or failed from the page's console: closing the inspector while a thing loads keeps it closed, a manual scrub or Play turns Live off, quick play/pause toggles keep 1x speed, a failed refresh still draws the latest time, a failed first load recovers on the next poll |

## Stage 1b: the loop records, the agent annotates; the stage 2 family admission (20 October 2026)

| Question | Command or file | Wall | What it can conclude |
| --- | --- | --- | --- |
| Does the recorded role offer only the agent's job? | `tests/test_recorded.py`, `test_contract_roles.py` | seconds | `--recorded` refuses recording fields, requires `look`, sends the gate's texts (footprint ceiling 6,851 characters); a place recorded by a `loop` Memory and annotated by a recorded one answers `recall` and `view` |
| Is a rewrite said once a session? | `tests/test_normalized_once.py` | seconds | each kind of `Normalized:` note once per `Memory`, every rewrite still in `data.normalized` |
| Can two processes create one place at once? | `tests/test_place_creation.py` (real processes, and a listing interleaved with the other creator) | about 10 s | neither fails, neither litters, the folder judged from one listing; a foreign `ledger.sqlite` (with or without `place.json`) refused as `unsupported_schema` and left byte for byte, no WAL, no leaked connection; fails on the code before the repair |
| Does the recorded role's `forget` keep the loop's record? | `tests/test_recorded.py` | seconds | `forget` by `observation`, `id` or `claim` withdraws only this server's annotations, never `loci.pose`, `loci.mounts`, `loci.setup` or another producer's claims, says what it `kept`; a refused forget writes no run |
| Does every name resolve after `same`, and is a distance given along the ground? | `tests/test_write_path.py`, `tests/test_measure.py` | seconds | `recall id` and `what` find a joined thing by any name the agent gave a member; `recall distance` gives `horizontal_m` beside the 3D number |
| Does the loop record every served frame before the model acts? | `e2e/test_stbench_feed_record.py`, `e2e/test_stbench_plug.py` (1b arm), `benchmarks/tests/test_loop_record.py` | about 30 s | the feed's record mode against a real `loci serve`; every served frame a look by `loop` before the next call; `view` byte for byte; the setup from the case's camera |
| Can every question family still be answered through `view`? | `e2e/stb_replay.py`, `e2e/vsi_frames.py` (1b arm) | about 2 min | 47 of 47 SpatiotemporalBench questions (162 frames) and 29 of 29 VSI (643 frames), through the loop-recorded looks |
| Which families does the claims layer answer that a tape cannot? | `uv run --group e2e python -I benchmarks/analysis/families_table.py [--dense K] [--jobs 4]`; plumbing in `e2e/test_families.py` | about 40 s | five families in the synthetic worlds, shared perception, the same budget (4 calls, 2 looks a call); loci against each of four scribes side by side (`tape`, `tape-daily`, `tape-daily-3k`, `tape-file`), intervals clustered by world-seed, characters read beside accuracy, each record in read windows; `stood_in` and `identity` tie by construction. A measurement, not a pass/fail |
| Is 1b's paid check scored by the rule fixed before it? | `stb_stage1.py ... --rule 1b`; `benchmarks/tests/test_stbench_stage1.py` | about 30 s | PASS when loci - `tape` is at least -0.05 on the fixed lost-evidence set and on all memory questions, compactions at most 1.1x `tape`'s and input tokens at most 1.2x; each failing part named |
| Does the scorer place a Claude Code run's compactions? | `benchmarks/tests/test_stbench_stage1.py` (the Claude cases) | seconds | a `compact_boundary` in the exec streams is a compaction, placed by the `next_frame` images before it (not a memory tool's); the context growth counts each streamed assistant message once |
| How did the agent name the frames it looked at again? | `uv run python -I benchmarks/analysis/stb_lookup_source.py RUN_DIR [ARM ...]` | seconds | each `view` or `frames` call by form (label, range, latest) and each label by where the agent could have had it (its own memory's replies, the last 12 frames, neither). A reading of finished Codex runs |
| Where did a SpatiotemporalBench arm's tokens and score go? | `uv run python -I benchmarks/analysis/stb_stage1b_anatomy.py CASES NAME=RUN[,RUN] ...` | about 1 min | requests and input tokens a case from the Codex sessions, context growth a frame by the tool that caused it, memory calls by tool, the annotation rate, refused calls by code, memory scores by family, and the questions where `loci` and `tape` differ most. A reading of finished runs, not a pass/fail |
| Does a memory server that did not connect end a field run? | `benchmarks/tests/test_field_driver.py` | seconds | an `mcp_failed` init ends the run, never a silent `none`; a pose-free source gets the default role (`field_arms.loci_role`) |

## Long-mission memory, first slice: the free checks (7-8 November 2026)

What checks the map picture, the context marker, the look note, `loci view` and the `loci-notes` arm (LONG-MISSION-MEMORY.md; STORE §12, 7-8
November), as they stand. Everything here is free. What no free check can show is whether a live agent uses the map or the note, or
answers better with them: the scripted agents never look at images and ignore the note. That is the paid runs below, written and not run.

| # | Check | Command | Result (joined branch `lmm/int`, 2950db5) |
| --- | --- | --- | --- |
| F1 | the new e2e files and the whole suite | `uv run --group e2e --group dev pytest e2e -q -n 12` | 333 passed in 56 s (base 304 in 53-61 s); new groups: `pictures` (14 tests, about 8-11 s), `look-note` (8, about 8 s), `view-cli` (6, 7-15 s), the `loci-notes` check inside `field-fetch_return` |
| F2 | the plumbing of the new arm | `field_bench run smoke --arms loci,tape,loci-notes` | loci's row equals its row before the build in every score column (post-loss memory 0.931); `loci-notes` ties it (the scripted agent ignores the note: plumbing, not a measurement); `tape` unchanged (0.070) |
| F3 | the note does not break the scripted loop; its cost in packet characters | `field_bench run scripted --arms loci,loci-notes` | not run |
| F4 | look at the pictures | `loci view PLACE '{"map": true}' --out DIR` on the scenario of `test_pictures.py` and on the house world | a person's judgement, FINDINGS 7-8 November: panels and labels as specified; the house world's top panel is all fog (its looks state no sensors, so no cone reached anything); side-panel labels crowd at the floor |
| F5 | timing | a script outside the repository: scenario, house world and a synthetic place of 100 looks with 30 things | `view map`: 0.2-0.4 s on the scenario and the house world, 1.57 s worst on the 100-look place at `radius_m` 10 (finer coverage cells); the loop's `remember` reply time with and without a marker was not measured |
| F6 | the footprints, in characters of tool entries plus core (`tests/test_contract.py`, `tests/test_contract_roles.py`) | `uv run pytest tests/test_contract.py tests/test_contract_roles.py -q` | recorded role 6,851 to 7,057 (+206 characters, about +38 tokens at 5.49 characters a token); default role 10,925 to 11,385 (+460, about +84); cores 1,087 and 1,637 against `CORE_CAP` 2,048 |
| F7 | how often agents write `region` and `in` per annotation (an existing reader over stage 1b transcripts, if one exists) | | not run: the input to the deferred places and route decisions stays open |

Units on the joined branch: 1,667 passed in 35 s (base 1,635 in 32 s); `ruff` clean; `loci describe --markdown` equals `docs/reference.md`.
One flake was found and fixed at integration: a side-panel pixel check of `test_pictures.py` sampled under a label whose glyphs depend on the
random handle hex (it passed about a third of runs); the sample moved 6 m up, and it then passed 8 of 8 runs.

After the review's repair pass (8 November 2026, `lmm/int` with the repairs merged at 03a6d60):
- **e2e:** 342 passed in 61 s at `-n 12`, including 23 picture tests and 8 look-note tests.
- **Repeats:** the picture and note files passed 12 runs in a row, as well as the fixer's 15 of the picture file alone.
- **Units:** 1,669 passed in 34 s.
- **F2:** identical to the run before the repairs in every column.
- **F4:** pictures in `<archive-dir>/lmm-fix-picture-out/`; FINDINGS 8 November says what still reads poorly.
- **F5:** at most 1.12 s, and a `radius_m` of 1e-5 draws in 0.21 s (it took 4.4 s).

The picture tests now also guard what the review's mutation copy showed unguarded. Removing any of these turns a test red:
- the pose marker;
- the track;
- the view fan;
- the free space;
- the fog;
- a label's background.

Written, not run (each needs Dan's go, `--allow-paid` and `--budget-usd`, and the code frozen while it runs; Haiku 4.5, `quick`, 24 steps with
forced losses after 7, 14 and 21; the resolution is about 0.17-0.22 post-loss memory at 12 pairs, so `quick` settles large effects only):

| Run | Piece | Command | Decides on | Budget |
| --- | --- | --- | --- | --- |
| P1 | the look note, alone | `field_bench run quick --arms loci,loci-notes,none --allow-paid --budget-usd 30` | post-loss memory, `loci-notes` minus `loci` (better only with the confident-error guardrail; "not better" when the one-sided 90% upper bound is below +0.05); packet characters and input tokens at most 1.10x; `none` must rank below `loci` with its 95% interval below 0 | about $14 (36 runs), about $25 with the extension |
| P2 | the map, alone | the base (`9588a21`) `run quick --arms loci --allow-paid --budget-usd 12` then this branch the same, `report NEW --against BASE --baseline loci` | first a use gate: `map_calls` above 0 in at least 6 of 12 runs, else report "not used" and stop; then post-loss memory, no loss beyond -0.05 (one-sided 90%) and the guardrail | about $11 (24 runs); measured: one-arm quick plays 20 tasks, so about $8 a half. **Branch half run 8 November ($8.23): void.** 9 of 20 runs asked for the map, and every call got `Nothing is placed in map` because field_bench's poses are in frame `pose`. **After the frame fix (a44c7a5), run again ($8.84):** the gate passes (17 of 20 runs asked, 30 calls, every one drew). **The base half with `none` ($8.36, 12 pairs): not better,** post-loss memory -0.068 [-0.151, +0.015]; the guardrail holds; `none` is below `loci` (-0.285). $25.43 in all. FINDINGS 8 November |

Not planned: SpatiotemporalBench (19 cases cannot separate arms on score) and the 400-keyframe tests (Dan only).

## Unit tests (`tests/`)

| File | Tests | What it checks |
| --- | --- | --- |
| `test_architecture.py` | 7 | the layers (record, contract, beliefs, write, interface) import only downward; no import cycle in the beliefs layer; standard library only at module level; every module of `src/loci` and `benchmarks/loci_bench` under 500 lines |
| `test_contract.py` | 33 | every schema is valid JSON Schema shape with typed properties; every number has a floor and a ceiling; every error code loci raises is documented; the size caps; the words the core must not hold; the install lines; the core with and without the attach paragraph; `VIEW_FORMS` and the view schema name the same keys; the footprint ceilings (the default role 11,385 characters, the recorded role 7,057 in `test_contract_roles.py`, whose digest of the default role's tools moved on 7 November) |
| `test_raster.py` | 12 | the map picture's pixels (LMM-PLAN §2.2; since 8 November also the 5x9 font's descenders, no handle character another shifted, and a circle clipped to the canvas drawing a 1e-5 m radius in well under a second): a canvas with planted pixels encodes to a PNG that a decoder written in the test from the PNG specification reads back (every chunk's CRC, IHDR, filter-0 rows), the same drawing gives the same bytes, every printable ASCII character has a glyph and the characters a handle is made of are pairwise distinct, text lights exactly its glyphs' pixels, a filled convex polygon covers its shoelace area within its perimeter (seeded), circles and rects cover their areas, lines and dashes, nothing outside the clip box changes a pixel, nested clips |
| `test_claims_read.py` | 46 | claims in force, a retraction and a retraction of a retraction, `known_at` at full precision, `is_handle` and `new_handle` |
| `test_edge_rules.py` | 26 | BUILD-PLAN §1.8, one test per rule E1 to E12, through the public interface |
| `test_observation.py` | 31 | every validation rule with its `where` and `allowed`, a `same` of one thing written as nothing, a `different` that undoes a join, the numeric limits, a handle-shaped name refused with its reason; the example observation compiles to the exact claim list |
| `test_memory.py` | 46 | opening rules, atomicity (a remember whose reply fails rolls back), forget forms and restoring, attach (inside, outside, too large, a symlink, twice), the claim list in memory and the cache, two processes on one place (each sees the other's writes; no handle twice), hints judged at the observation's time, huge numbers refused, an unwrapped yaw |
| `test_server.py` | 15 | the tool list with and without files, description caps, `detail` and its trim (ids and handles kept), the error JSON, `tool_failed`, a stdio smoke |
| `test_cli.py` | 18 | every command, `describe --core [--files]`, `describe --hooks [SERVER]`, `serve` creating a place |
| `test_hooks.py` | 5 | a host's compaction hooks: the summary text before, the brief as JSON after, an unknown event refused, `hook` listed in neither role, the settings naming the server |
| `test_record.py`, `test_errors.py`, `test_stamps.py` | 9, 1, 9 | append-only refusals and record times through `Memory`; `LociError` pickles; the time format |
| `test_identities.py` | 51 | duplicate hints across frames by the shared container; handles, aliases, names, merges, `different`, duplicate hints; search tokens: singular and plural, any language, accents and full-width forms |
| `test_placement.py` | 30 | relative offsets, a position without a heading in its own view frame (never fused across views), GPS, fusion (finite at any allowed doubt), moves, the one-look-back rule, mobile tracks and velocity |
| `test_persistence.py` | 30 | presence, decay, absences, `gone` and `reappeared`, learned persistence time, state since, the recheck list |
| `test_still_laws.py` | 37 | a still restarts the decay at the level the last event left and never raises it; no restart below `P_GONE`, also for the state; each way a look does not hold a thing leaves it exactly as if never stilled, and the near side of each limit holds it; it teaches no persistence; `as_of`, withdrawal, replacement on a look; `recall stale`; the brief quotes the note written last, cut at 600 |
| `test_notes_of_laws.py` | 20 | a thing's own answer lists the notes of the looks that named it or had it in view, by where it was then; no word of a note is read; a look with no view, a place in another frame, a thing not yet placed, and a space (unless named) add nothing; latest look first, 3 unless `limit` says, and the reply says what it left out; cut in the text, whole in the data; `forget` and `as_of` |
| `test_history.py`, `test_space.py` | 12, 27 | segments, events, usual places; containment, coverage, staleness, routes, self |
| `test_derive.py` | 11 | beliefs from claims, `as_of` equals the cut claims, and a 10,000-claim derive under a time bound |
| `test_questions.py` | 61 | every recall form, its filters and refusals, the brief, search, `limit`, `more` |
| `test_canonical.py` | 89 | the canonical form of what an agent sends: every unambiguous variant rewritten and named, a canonical call left as it came, every ambiguous one and every near-miss of a field left to be refused |
| `test_write_path.py` | 18 | the rewrites, the no-op `same`, `different` undoing a join and view frames through `Memory`: the reply lines, the record holding only the canonical form |
| `test_docs.py` | 9 | the README holds the install lines and the cache warm-up; `docs/reference.md` is the generated reference; `docs/agents.md` names every recall form and error code; the docs' commands and links exist |

## Benchmark unit tests (`benchmarks/tests/`)

Model-free tests of the glue (513 tests, the boundary test among them). A fake loci (`fake_loci.py`, `vsi_fake_loci.py`) stands in for `loci serve`
where a test needs a stdio MCP server without the real core.

| Files | What they check |
| --- | --- |
| `test_boundary.py` | no module of `loci_bench` imports `loci`, `src/loci` never imports `loci_bench`, and `loci-bench` declares no dependency on `loci` |
| `test_field_arms.py`, `test_field_mcp.py` | the arms (`look_notes` refused without loci, false by default, the four older arms' fingerprints unchanged; `loci-notes`); the field server offers `step` and `report` with one instruction text and no word about loci |
| `test_field_session.py`, `test_field_driver.py`, `test_field_run.py` | the packet shape (`memory` only in a `look_notes` arm), forced losses and compactions, `context: "began"` written once after each compaction row, asks; the paid session's command line, neutral folders (one per run folder, however `resolve()` spells it) and no hooks; plan, run and grade |
| `test_field_scripted.py`, `test_field_scripted_writer.py` | the scripted harness over two MCP servers (the field server and a fake loci), its writer noise |
| `test_field_questions.py`, `test_field_grade.py`, `test_field_report.py`, `test_mission_score.py`, `test_question_score.py` | the questions, their grading against truth, the writes from the transcript (`view_calls`, `map_calls`), the paired report and statistics |
| `test_field_bench.py`, `test_field_code.py` | admission, the profiles and the stop rule; the identity of the code a paid run measures |
| `test_field_replay.py`, `test_mission_package.py` | recorded missions as packages, replayed through the same session |
| `test_vsi_*.py` | VSI data, packages, pose-free replay, scoring, report, the frozen subset, the blind scripted agent |
| `test_stbench_readers.py`, `test_stbench_spec.py` | the readers of a finished SpatiotemporalBench run; the serve-only SPEC |
| `test_stb_round.py` (+ `tests/test_stb_round_store.py`) | `benchmarks/analysis/stb_round.py`: intervals, scene clustering, kind matching, ask windows, `what=` replies (a `Normalized:` first line, a note-only match, JSON detail), compaction sequences of both providers, the live-run guard, a whole run over synthetic arms; the second opens a real place (a copy, the things at a time, the asked kind and its instances at ask time against the oracle) |
| `test_harness.py`, `test_scoreboard.py` | the Claude Code and Codex command lines; the scoreboard |

## Acceptance tests (`e2e/`)

Free, model-free, no network. `-n 12` with `--dist loadgroup` (set in `pyproject.toml`): a test that shares an expensive fixture carries
`@pytest.mark.xdist_group`.

| File | Tests | What it proves | Budget | Measured |
| --- | --- | --- | --- | --- |
| `test_worlds.py` | 121 | four synthetic worlds (house, warehouse, airspace, roads) on two seeds, each played once by a scripted noisy agent against a real `loci serve`: fidelity rises with sightings; moves are flagged and false moves are rare; persistence follows absences (τ computed from the agent's own log by §2.3, never read back from loci); coverage and staleness equal the rule's; `as_of` and `known_at` answer the past; routes respect closures; duplicate hints fire; memory survives a restart; mobile velocity and growing doubt; state since; changes since (every world has day-2 changes inside its spaces); GPS answers; usual places | 20 s a run | 7 to 9.4 s a run |
| `test_plug.py` | 11 | a remember with `sigma_m` beside `at` and a `request_id` is accepted and its reply names both rewrites; a position without a pose lands in its view frame; `loci serve` on an empty folder creates the place; the tools and the core; every recall form; errors write nothing; attach refuses outside paths; forget and restore; a schema-1 place is refused | 6 s | 4 s |
| `test_plug_paths.py` | 7 | a road's yaw decides what `recall {in}` holds; what arrives in a trailer that moved is judged where the trailer was then; `forget {id}` withdraws a thing everywhere; the recorded role (`--recorded` beside `--producer loop`) forgets its own annotations by observation and by thing and is refused the loop's look and note (`invalid_field`), the look left whole; the CLI's remember, recall and forget round trip with JSON errors; `loci explore --port 0` answers its JSON read-only (404, 405) and leaves the place byte for byte | about 10 s of worker time, in the `plug` group | 0.5-4 s a test |
| `test_pictures.py` | 14 | `view {map: true}` through a real `loci serve`: one `image/png` of three panels (its header equals `data.image`); each mark's pixel computed from the planted map positions and the reply's own scale, panels and centre; the robot's axes and a thing's or a look's map axes; heights from behind and the floor for a thing with no height; fog; all of it without a radius; `as_of`; spaces as outlines; what is left out counted and named; handles round-trip; identical bytes twice and from the recorded server; refusals; an empty place | about 10 s of worker time, in the `pictures` group | 8-11 s |
| `test_look_note.py` | 8 | the `Memory here` line through the loop's and the agent's servers on one place: none before a marker; the cones' things nearest first and not what lies outside; each once per context (a thing never re-annotated is listed once); a new marker lists again what was not annotated since; a restarted server lists once more; never in the recorded role, `context` refused with `look` and in the recorded role; three named and a count; `unknown` once for a look with no pose | about 8 s of worker time, in the `look-note` group | about 8 s |
| `test_recorded_calls.py` | 8 | the agent's `loci serve --recorded` beside the loop's, on one place: no `detail` offered on any tool and one still answered; `forget` by a look's file name (the reply names the look, the loop's pose stays, a second one says how to undo); `recall id` of a look by file or r- id (the legend, no image); `near` the robot (`{id: self}`, and `self` with `what` and `radius_m`); a `what` of alternatives answered in part; `brief` beside an id dropped and the path in `self`'s text; a handle from the kind, the agent's name searchable, and a search in another word listing what is remembered; a host's two compaction hooks answered by a tool the agent is not listed | about 5 s of worker time, in the `recorded-calls` group | about 5 s |
| `test_still.py` | 24 | `still` through the loop's and the agent's servers on one place over 30 simulated hours: what is watched stays believed, what is behind or too far decays, a mobile thing is never held, a `not_seen` outweighs the stills before it; one claim per look in one run, each at its look's time with its files; the reply's line; every refusal; `forget` undoes a still; the brief through MCP; a sighting written only in a note comes back with its thing, and `forget` takes it out |
| `test_view_cli.py` | 6 | `loci view`: a look's file written as stored, the map's PNG byte-equal to MCP's, the same text, `--json`, no `--out`, errors as JSON on stderr with exit 2; the brief ends with the `Map:` line exactly when something is placed in `map` | about 15 s of worker time, in the `view-cli` group | 7-15 s |
| `test_field_loop.py` | 44 | the scripted agent on two MCP servers through a MuJoCo mission with forced losses: the field server offers only `step` and `report`; no loci text or hooks; no truth in packets; packet times are anchored to the run's wall clock, so a recall without `as_of` after the last step finds what was last seen present and around; only the field server is `alwaysLoad`; loci beats none on post-loss memory; the `loci-notes` arm (fetch_return group only) holds one `loci.context` claim from producer `loop` per forced loss and carries `memory` in post-loss packets, and no packet of the `loci` arm does | 45 s a group | 23 to 25 s a template; comparison 18 s |
| `test_field_sim.py`, `test_field_scenes.py` | 25, 26 | the simulator's contracts (pose frame, planner clearances, occlusion, odometry) and the scenario templates | | about 30 s together |
| `test_vsi_loop.py` | 5 | the frozen subset against the local VSI-Bench, a floor package decoded from a video, and the VSI smoke through the field loop and a real `loci serve`; skipped without the data | 30 s | 20 s |
| `test_vsi_official_scoring.py` | 2 | loci's VSI scorer equals the official functions; skipped without the clone | | seconds |
| `test_stbench_plug.py` | 3 | SpatiotemporalBench's own fake Claude drives a real `loci serve`; no loci call is refused, the instructions are the core, the system prompt is the reference's; skipped without the checkout and data | 25 s | 17 s setup (the four evals play at once) |
| `test_host_config.py` | 2 | the documented `claude mcp add` and `codex mcp add` lines start a server that creates its place and serves the core | 10 s | 3 s |

The worlds' expected values come from the rule text, applied to the agent's own observation log; the test code never re-implements fusion.
Thresholds were set once, on seed 1 of each world, against the rule text, and are frozen; seed 2 confirms (FINDINGS, 18 October).

## Removed

The pre-18-October unit tests (the 140 files of `tests/` for photos, pixel geometry, the tracker, producers, the feed, the old queries
and views, the memory guide, the host adapters), `tests/eval/test_config`, `test_datasets`, the mission tests T0 to T2 and the round-three
tests, and in `e2e`: the ladder, the oracle, the graders, the golden and interval and presence scripts, the timing tests, the field dry run,
`test_vsi_free`, and `bench/hosts`. All are in git at the tag `pre-plug-and-play` (the earlier `legacy-eval-2026-10-01` holds the
runners deleted on 1 October).
