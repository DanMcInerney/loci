# Plan: a VSI-Bench tier for the agent-and-loci loop (16 October 2026)

## Status (builder's log; update in every commit)

- **Arms (17 October; STORE.md §12):** the loci arm is `loci` (the core, records riding the step call); `loci-rule` and
  `loci-noread` are retired, so the known order is `none` below `loci` (docs/arms-tested.md). Entries and plans below keep the
  arm names they ran or planned with.
- **Scoring (17 October; STORE.md §12):** each benchmark scores its own questions. A VSI row gets VSI-Bench's official rule
  (`vsi_score.mra`, inclusive); loci's own missions keep `mission_score.mra`, strict, SpatiotemporalBench's exact rule. Every
  VSI number above stands: 504 re-graded VSI rows, 0 changed.

- **Capture or use (17 October; FINDINGS):** `loci.eval.vsi_probe` (§5, built).
  - The `loci-rule` stores answered 0.12 (32 keyframes) and 0.15 (96), against the agent's 0.36.
  - Use failures are 4-6.5%; capture failures about 60%.
  - Find misses are mostly never-written classes and synonyms (trash can/bin). Next, free: a synonym-aware find, measured by the
    probe on the same stores.

- **96 keyframes, 12 losses (17 October; FINDINGS):** the 22 videos with 8+ core questions, `loci-rule` against `none`.
  - Run: 44 of 44 complete in 39 minutes, $5.30.
  - Paired difference: −0.111 ± 0.156 per video. The known order fails, so no claim stands.
  - Next, free: build the capture-or-use probe (§5), the T0 oracle over each `loci-rule` store, to see whether the stores held the
    answers.
  - Command: add `--keyframes 96 --packages ~/.loci/benchmarks/loci-packages/vsi-v1-k96 --subset e2e/bench/vsi/subset-wide-min8.json`.

- **Wide sweep (17 October; FINDINGS):** `loci-rule` against `none` on 49 floor videos, 460 debiased core questions.
  - Run: 98 of 98 complete in 28 minutes, $3.86.
  - Paired difference: +0.013 ± 0.095 per video. The known order does not hold, so no claim stands.
  - ±0.05 on the difference needs about 169 videos, more than the debiased floor core has.
  - Command: `... vsi_bench run vsi-run --arms loci-rule,none --subset e2e/bench/vsi/subset-wide-min3.json --split all --budget-usd 25` (the retired `loci-rule`; today `--arms loci,none`).

- **First paid run (17 October; FINDINGS entry of that date):** loci-rule, Haiku 5.5 high, the 12 dev videos, CLI 2.1.302.
  - Cost and time: 12 of 12 runs complete, $0.60 in all ($0.042-0.064 a run), about 4.3 minutes a run in parallel.
  - Score: core macro 0.462 [0.383, 0.535], against 0.250 for the constant.
  - Problem: four posed homes scored 0.00-0.20 because the asked-about objects were not seen in their 256x192 keyframes.
    Check that against visibility before reading posed scores.
  - Next: the four-arm run (`loci-rule,loci-noread,none,context`), about $2.50 (estimated).

- Plan: commit 9508777 of the planner's branch (reviewed). Decisions: dev/held-out, core, `context` arm, slot = question id.
- Built and verified (units green, ruff clean): `vsi_data`, `vsi_score` (VSI's official rule, for VSI rows through
  `question_score`; `mission_score.mra` is loci's strict rule, unchanged), `vsi_video` (PyAV, extra `vsi`), `vsi_package` (floor from a video; posed/bridge from a home thinned to 32),
  pose-free `mission_package`/`mission_feed`/`mission_t0_oracle`, `vsi_t0` (profile 2, done: `e2e/bench/vsi/t0.json`), `vsi_subset`
  (frozen: `e2e/bench/vsi/subset.json`, 14 videos, 158 questions, 53 core).
- T0 result (ideal writer, official score): carried (>= 0.8) at the floor bridge: counting 0.89, appearance order 0.83 (synthetic rows);
  nothing else (size is unknown without a camera). With a pose: counting 0.83, order 0.83; abs distance 0.43, room size 0.69, size 0.54,
  relative direction 0.46-0.54, relative distance 0.26, route 0 (no query). Those posed misses are loci findings to explain (FINDINGS).
- Also built and verified: pose-free `field_replay`/`field_session`/`field_scripted_blind`, declared losses merged, chunked end asks
  (queue), recorded slot = question id, `context` arm (e2e/field_arms/context.toml), `vsi_bench.py` (profiles `vsi-smoke`, `vsi-run`),
  `vsi_report.py`, tests incl. a fake-`claude` paid run. `vsi-smoke` (3 videos x 5 arms) runs in about 40 s.
- Docs done (FINDINGS entry, TESTING rows, MISSION-TESTS section 3, FIELD-MISSIONS section 6, e2e/bench/field/README.md "The VSI tier").
  Units, free e2e (171, incl. `e2e/test_vsi_free.py`) and ruff pass. Nothing paid was run.
- Not done: any paid run (Dan launches it); the `frames` runner and `album` (plan profile 6, paid code); ScanNet/ScanNet++ posed rungs
  (raw data not yet arrived); explaining why no type but counting and order reaches 0.8 in T0 even with poses (a loci finding).
- THE RUN COMMAND (Haiku at effort high plus loci, the 12 dev videos, one arm; about 15 min and $6-12, both estimated):
  `claude auth status` (check the subscription's organization ID), then
  `uv run --extra e2e --extra vsi python -m loci.eval.vsi_bench run vsi-run --arms loci --model claude-haiku-5-5 --effort high --allow-paid --budget-usd 20`.
  Known order and the in-context reference: `--arms loci,none,context --budget-usd 40`. Free first:
  `... vsi_bench run vsi-smoke --arms loci,none,notes,context` (40 s) and `... run vsi-run --arms loci,context --dry-run`.
  Packages build on demand into `--packages` (default `~/.loci/benchmarks/loci-packages/vsi-v1`); they are built now for all 14 videos.
- Model: the installed CLI (2.1.284) knows only Haiku 4.5 (`haiku` -> claude-haiku-4-5-20251001, no effort capability).
  - A one-word probe (16 October) showed `claude-haiku-5-5` launches. The CLI prints `[claude-code:unrecognized_model]`,
    the reply comes from `claude-haiku-5-5`, and the harness skips the warning line.
  - Unverified: whether `--effort high` reaches the model, and whether the CLI prices an unrecognized model correctly. The
    budget reads the CLI's `total_cost_usd`.
  - The probe cost $0.366 by the CLI's count, all of it a 1-hour cache write of a 45,761-token default system prompt.
  - Run `claude update` first, then read the first live run's cost before trusting the $6-12 estimate or the $1.5 per-run
    ceiling.

Status: **planned; the free part (§8, profiles 1 and 2 of §7) is being built; nothing paid.** Dan narrowed the first
measurement (16 October):
- a small core of debiased questions that only loci can carry (§1);
- Haiku at effort high, with loci;
- no paid runs yet: every paid row of §7 waits for his go.

Reviewed the same day by an independent Opus review against VISION.md and the code. It found one blocker: the primary
would have been scored by loci's MRA, not the official one. It also found six fixes: fragile pairing, an incomplete
contract change, a recovery ratio that mixed protocols, coarse statistics, the label-list risk, and the ScanNet frame
offset. All are folded in (§0-§8).

VISION.md §8 says what to test; FIELD-MISSIONS.md is the loop this tier reuses; e2e/bench/field/README.md is how it is run.
Inputs are the dataset in `~/.loci/benchmarks/VSI-Bench` (see its LOCAL.md) and the
read-only scorer clone `~/.loci/benchmarks/VSI-Bench-eval`, which is read, never installed or run. Packages go under
`~/.loci/benchmarks`.

## 0. Measured while planning (free)

- **Data.** 5,130 questions on 288 videos: ARKitScenes 150 (1,601 questions), ScanNet 88 (2,071), ScanNet++ 50 (1,458).
  Questions per video, median / most: ARKitScenes 6 / 37, ScanNet 18 / 76, ScanNet++ 26 / 77; one video holds up to 30
  questions of one type. The debiased set is `test.jsonl` minus `pruned_ids.txt` (2,768 ids; `create_pq.py` builds the
  parquet files exactly so, and no parquet reader is needed): 2,362 questions on 274 videos, median 3 / 9 / 15 per video.
  The videos are pixels only.
- **Scene truth exists for all 288** in the clone's `data/meta_info/*_meta_info_val.json`: each scene's object counts,
  oriented 3D boxes and room size, in the dataset's own frame (what VSI-Bench generated its questions from). There are no
  camera poses, so there is no per-frame visibility.
- **The official scorer** (`lmms_eval/tasks/vsibench`):
  - prompt: "These are frames of a video." + the question + ("Options:" and the options + "Answer with the option's letter
    from the given choices directly.") or "Please answer the question using a single word or phrase.";
  - a reply's first word, trailing period removed, case-folded; a choice is an exact match with the letter; a number is
    MRA over `np.linspace(0.5, 0.95, 10)` with `<=`; a number that does not parse scores 0;
  - relative direction's easy, medium and hard are averaged into one type, and `overall` is the mean of the 8 types;
  - the official Claude adapter samples `np.linspace(0, n - 1, N, dtype=int)` frames as JPEG, N = 10 by default; the
    official script runs GPT-4o at 16 frames and most open models at 32 (InternVL2 at 8).
- **loci's MRA is not the official one.** `mission_score.mra` tests `<` against thresholds rounded to two places; the scorer
  tests `<=` against `np.linspace`'s unrounded ones. Continuous answers never differ (8,000 sampled); integer counts at a
  threshold do. Of 2,259 count answers off by one or two from VSI's truths, 922 score 0.10 lower under loci's rule (a mean
  of 0.041 over all 2,259; truth 2, answer 3: 0.10 official, 0.00 loci; truth 4, answer 3: 0.60 against 0.50). Changing
  `<` to `<=` alone is not enough: linspace's 0.9 is 0.8999999999999999, so truth 10, answer 9 would still score 0.8
  against the official 0.9 (10 of the 2,259 cases). Every home VSI counting grade so far is slightly low.
- **A constant answers two families on the full set.** A leave-one-scene-out constant (a number: the median truth of the
  other scenes' questions of the type; a choice: the commonest true option text among them that this question offers),
  scored by the official rule:

  | Type | Full: n, constant | Debiased: n, constant | Chance |
  | --- | --- | --- | --- |
  | object_counting | 565, **0.618** | 251, 0.385 | — |
  | object_abs_distance | 834, 0.306 | 434, 0.191 | — |
  | object_size_estimation | 953, 0.293 | 353, 0.291 | — |
  | room_size_estimation | 288, 0.330 | 200, 0.318 | — |
  | object_rel_distance | 710, 0.327 | 310, 0.355 | 0.25 |
  | object_rel_direction_easy | 217, **0.512** | 212, 0.325 | 0.50 |
  | object_rel_direction_medium | 378, 0.497 | 54, 0.000 | 0.33 |
  | object_rel_direction_hard | 373, 0.429 | 116, 0.000 | 0.25 |
  | route_planning | 194, 0.345 | 114, 0.368 | 0.25 |
  | obj_appearance_order | 618, 0.246 | 318, 0.233 | 0.25 |

  On the full set counting (truth 2 for 302 of 565) and easy relative direction reach field_bench's "predictable" bar
  (0.5); on the debiased set no type reaches 0.4.
- **The core is small.** Counting and first-appearance order, the types predicted to survive at the floor (§3), are 569
  debiased questions on 132 videos: a median of 2 a video, 49 videos with 3 or more. ARKitScenes has no appearance-order
  questions, so it gives 42 counting questions. With object size added: 922 questions on 206 videos, 96 with 3 or more.
- **Pairing would drop questions.** `field_grade` names a question's slot `after_loss#n/<family>`
  (`field_grade.py:183-211`), and `field_report._pair` maps slots to rows in a dict (`field_report.py:235`), so an ask with
  several questions of one family pairs only its last. A sim ask holds one per family; a recorded home package's last ask
  holds 20-37 VSI rows. `n` also counts asks with no questions and would count every chunk, so one extra compaction in one
  arm would shift it and unpair every VSI question. The build confirms both with tests that fail first.
- **The recorded source needs a pose.** The `Observation` contract (`field_types.py:46-53`: pose, camera, position_m,
  rotation), `mission_package.validate` (a frame's pose, and scenario.json's camera), `field_replay`, `field_session._Sensor`
  (it writes `loci.pose` on every photo) and T0's feed (`mission_feed.manifest`) all require one, and the scripted policy
  steers by it. `validate` also refuses any frame key beyond the six it knows, so depth needs a key of its own. The arms'
  system text tells the agent each step returns "its pose" (`loci-rule.toml:9`).
- **Earlier evidence.** At 40 keyframes the photos alone led, because the whole mission fits in context (FINDINGS,
  30 September). A 640×480 frame costs about 410 image tokens, so 32 frames are about 13k: only forced losses make memory
  matter. 8 of the 11 home packages carry VSI rows (20-37 each); the other 3 are second captures of the same homes.

## 1. What the tier answers

**Claim.** On a public benchmark's real rooms, how much of an agent's VSI-Bench score survives the loss of its context,
with loci and without. It is the external, comparable check beside `field_bench`, which stays the ship decision: field
questions are the mission's own, VSI's are a dataset's (§9).

**The core: debiased questions only loci can carry.** A debiased question is in the core when every condition holds:
1. **It needs memory.** It is asked after the last loss, about the whole video, so no arm has the frames that answer it in
   context; only memory written before the loss, or the compaction summary, can carry it.
2. **No constant answers its type.** The type's leave-one-scene-out constant scores below 0.4 on the debiased set: every
   type today (§0).
3. **loci can carry its type at the rung played.** T0's oracle answers the type at 0.8 or more from the scripted agent's
   ideal writes on the floor bridge (profile 2) for the floor, or on the posed packages for the posed rung. At the floor
   this is predicted to keep counting and first-appearance order, and perhaps object size: the types whose answer is in
   the agent's own sightings, not in a shared frame (§3). Profile 2 decides it; the plan does not.

Route planning never enters the core: T0's oracle has no query for it by design (planning is the agent's job, VISION §2),
so its 0.8 bar is missed by construction, not by a loci defect.

The first measured set is small: the core questions of the calibration's videos (§7), a median of 2 a video (§0). Every
other debiased question is still asked and graded, and reported beside the core, so no question is hidden.

**No change is adopted on VSI evidence alone.** The mission names VSI's kinds of question, which invites tuning toward
exhaustive writing (§9). An arm, header, doc or store change is adopted only when field_bench agrees; a VSI result can
reject one, or send it there.

**Primary (predeclared).** The post-loss score on the core. Per video: the mean, over the core questions both arms
answered, of (variant − baseline), each question scored by the official rule. The statistic is the mean over videos with a
95% Student-t interval, under field_bench's stop rule and confident-error guardrail. The rest of the debiased set and the
full set are reported beside it; the full set is the one published numbers use.

**Not measured.**
- loci's own identification;
- a label list (VSI asks about any annotated class, so it partly grades what the agent chose to write; the probe in §5
  separates capture from use);
- control (the route is recorded);
- fidelity over time: VSI asks only at the end; the sim tiers measure convergence.

## 2. A video as a robot's sensor stream

- **Keyframes.** N = 32 per video, at `np.linspace(0, frames − 1, 32, dtype=int)` over the decoded frame count: the
  official adapters' rule at the official script's 32-frame setting. Every arm sees the same pixels, the in-context
  references included. `--frames` (at most 100; never a long test) is a dial for a later length sweep.
- **A keyframe** is the decoded RGB frame at its native size (640×480 or 480×640), saved as PNG with only the neutral
  `loci.replay.frame` marker. `t_s` is the frame index over the stream's frame rate; `time` is a fixed epoch plus `t_s`.
  Nothing else: no pose and no intrinsics (§3).
- **The stream** is FIELD-MISSIONS §6's recorded source: one keyframe per `step`, image perception, the action validated
  and journaled but not executed. The body is field_replay's "a handheld camera carried along a route that was recorded in
  advance". A pose-free package adds that no position or heading is given, in field_replay's body text, since the arms'
  shared system text promises "its pose" and arms stay unchanged. The packet carries no `pose`.
- **The mission**, the same for every arm and video: "Survey this indoor space. Remember what you would need to answer
  questions about it later: the objects in it, how many of each, where they are and how big, how big the space is, and the
  order in which you first saw things." It says what matters (VISION §2: the mission decides what is stored) and names no
  question.
- **Forced losses** after keyframes 7, 15, 23 and 30: every 8, and one just before the end. No arm answers with more than
  one keyframe and its last summary in context; between losses the context holds at most 8 images (about 3.3k image
  tokens). The package declares its losses (scenario.json `losses`), and `field_replay.loss_steps` merges them with its
  one-before-each-checkpoint rule. The merge matters: the scenario's `after_loss.max` is the number of loss steps, and with
  only the checkpoint rule it would be 1, the empty ask after the loss at 7 would use it up, and no VSI row would ever be
  asked (`field_replay.py:108`).
- **The end ask.** The video's VSI rows, text and options verbatim, asked after the last loss at keyframe 31, in chunks of
  at most 12 questions (a ScanNet++ video has up to 77), one `report` each, every chunk with the after-loss trigger. The
  session keeps a queue of the rows still due, because `_next_ask` builds an ask once from everything due
  (`field_session.py:365-377`). Answers use `ANSWER_SCHEMA` (the answer, a 95% interval, confidence, unknown, basis), as
  every field answer does.

## 3. Without poses now, with poses later: one package, rungs that fill it in

One package contract serves every rung. The floor leaves a keyframe's `pose` and `camera` null and its visibility rows
empty; a richer source fills them in, and the depth rung adds one optional frame key, `depth` (a relative path). The questions, keyframe rule, arms and grader stay the same, so rungs pair on the same
questions (VISION §3: more data raises fidelity through more claims, on one code path).

| Rung | The agent and loci get | Videos | State |
| --- | --- | --- | --- |
| floor | pixels and capture time; the camera unknown (loci's stated default, 70° ± 25°) | all 288 | the default, built now |
| floor bridge | the 8 home packages with pose and camera removed | 8 | built now, free |
| posed | pixels, time, the camera's pose and intrinsics | ARKitScenes 8 now (the home packages, 192×256 keyframes); ScanNet 88 and ScanNet++ 50 when their raw data arrives | ARKit exists (v5); the rest waits on access |
| posed + depth | as posed, plus the depth sensor as a producer of ranges (attributed, with its doubt) | the same | after posed |
| between | poses or moves from an optional processing producer (MapAnything-style), attributed, with doubt | any | not planned now |

- **At the floor each photo is its own island** (STORE §6 and §12: "an honest floor breaks into islands"). The agent's refs
  still join sightings across photos, so **counts and first-seen order** are memory loci can hold. **Sizes** come from a
  box, a range and the assumed camera, inside one photo. **Distances, directions, room size and routes** need a shared
  frame: across photos loci says unrelated or unknown, and only the agent's own estimates, in its notes, carry them. This
  is a prediction; the floor bridge measures it, free (§7, profile 2: T0 on the 8 homes, posed against floor).
- **The bridges pair rungs on the same questions.** Posed against floor bridge is what a pose adds, at identical pixels
  and keyframes. Floor bridge against the VSI video of the same capture differs in much more: 40 against 32 keyframes,
  192×256 against 640×480, the loss steps, and the home package's generated rows. That comparison is descriptive only.
- **Rungs pair by (video, question id)** in vsi_bench's report: a video's package has the same id at every rung.
  field_report's own pairing needs byte-identical scenario.json, which rungs (body text, losses) need not share.
- **A record field for the agent's own move** between photos is the floor's own route to a shared frame. FIELD-MISSIONS §7
  holds it back "until T3 shows the need"; this tier is where the need would show.
- **Not now, each its own decision:** ARKit trajectories for the other 142 ARKit videos (a download, and aligning video
  frames to the trajectory); a pose producer on the keyframes (a GPU run: VISION §3's "between" rung).

**When ScanNet's and ScanNet++'s raw data arrives.** Dan has agreed to sign both terms of use; access is not yet requested
or granted (`~/.loci/benchmarks/VSI-Bench/access/ACCESS.md`: scene lists; about 70 GB of ScanNet `.sens` and 50 GB of
ScanNet++ iPhone `rgb.mkv`, `depth.bin`, `pose_intrinsic_imu.json`; non-commercial research only, shared only with people
who signed). Nothing in the free build waits on it. The builder (§8) takes a keyframe source: video-only now, a raw-stream
source later. Once the data is on disk:
1. **Align frames (free, first).** VSI's ScanNet videos run at 24 fps and its ScanNet++ videos are compressed copies of the
   iPhone stream, so a VSI keyframe's raw frame is not known by index. Compare frame counts and rates, then match each
   keyframe to the raw frame nearest in content within a window around its proportional index. Where every keyframe
   matches, the posed package keeps the VSI pixels and takes the raw frame's pose and intrinsics. Where any does not, the
   video's keyframes come from the raw stream at the same relative times, its floor package is rebuilt from those same
   keyframes (so floor and posed differ only in pose), and the report says so.
2. **Posed packages** in the same contract: poses in a z-up pose frame from keyframe 0 (field_replay's rule), intrinsics
   per keyframe. Depth stays out of the posed rung; the depth rung adds it as a producer, so its effect is measured apart.
   - **ScanNet:** the colour camera's intrinsics (1296×968), scaled to the keyframe's size, not the depth camera's. A frame
     whose `.sens` pose is −inf keeps a null pose.
   - **ScanNet++:** each frame's `aligned_pose` from `pose_intrinsic_imu.json`, the field VSI-Bench used
     (`other_scripts/image_poses/extract_scannetpp_image_pose.py:31-34`), not `pose`.
3. **Grader-only truth.** The VSI scene truth already local (meta_info boxes, §0), placed by the poses and checked against
   depth for occlusion, gives each keyframe's visibility. The check that the boxes and the poses share a frame comes first,
   and for ScanNet it will fail as is: the meta_info boxes are mean-centred (the lowest box's z has a median of −0.94 m), and
   VSI-Bench's own script subtracted a `pc_means` file that is not published (`extract_scannet_image_pose.py:13-25`). So:
   - download each scene's `<scene>.txt` (its `axisAlignment`) beside the `.sens`, which ACCESS.md's list leaves out;
   - fit each scene's offset from `_vh_clean_2.ply` and the aggregation's instance centroids;
   - then require projected boxes to land on depth surfaces.
   ScanNet++'s boxes sit with the floor near 0 m, which matches `aligned_pose`. With visibility, T0's oracle and
   field_bench's per-task admission (§6) run on these videos too.
4. **Disk.** The builder extracts only the keyframes (32, at most 100) with their poses, intrinsics and depth, and the raw
   streams can then be deleted (about 120 GB raw; packages go under `~/.loci/benchmarks`).

## 4. Arms

| Arm | Memory | Role |
| --- | --- | --- |
| `loci-rule` | loci with digest and the re-grounding rule (field_bench's TOML, unchanged) | the baseline |
| `loci-noread` | loci, write-only | known order: must rank below `loci-rule` |
| `none` | the context and its compaction summary | known order: must rank below `loci-rule` |
| `notes` | a notes scratchpad: the agent's own log (VISION §8) | does a notes file suffice? |
| `context` | `none` with no loss (`--loss off`): all 32 keyframes stay in context, and the VSI rows are asked at the end | photos-only, in the same protocol: the in-context reference, paired by question id |
| `frames` (optional) | no loop: the 32 keyframes at once, the official prompt, one question per call, scored by the official rule | photos-only, in the published protocol: the only arm comparable with published numbers |
| `album` (later) | photos kept, no loci: a `photos(steps)` tool that returns earlier keyframes | does keeping the evidence suffice? |

- **`context` is the in-context reference.** It plays the same session, answer schema and questions as the loop arms, so it
  pairs with them by question id. The report gives two paired differences with intervals: (arm − `none`), what memory
  brings back after the loss, and (`context` − arm), what is still lost. No ratio: one would blow up wherever `context` is
  near `none`, which is likely on a debiased set.
- **`frames` changes the protocol** (no schema, no unknown, one question per call), so it is never paired. It is the only
  arm that uses the official prompts, so it is the only one comparable with published numbers; the loop arms' scores are
  the official rule applied to this tier's protocol.
- **`album` is the strongest comparison without loci.** At 32 frames an agent can re-read every photo for about 13k
  tokens, so loci's worth here may be cost and calls rather than score. It needs a new memory kind in `field_mcp`, and
  waits until the known order holds on VSI.
- Arm texts are field_bench's, fingerprinted. Nothing VSI-specific enters an arm; the mission text (§2) is the task's.

## 5. Scoring and the report

- **Superseded 17 October: each benchmark owns its rule** (STORE.md §12). `vsi_score.mra` is VSI-Bench's official rule and
  `question_score` gives it to every `vsi:` row; `mission_score.mra` stays loci's strict rule, SpatiotemporalBench's. What
  follows was the review's first fix. **One owner of MRA: `mission_score.mra` becomes the official rule exactly.** The primary runs through field_grade and
  field_report, which score with `mission_score`, so a separate VSI scorer would leave the primary on loci's rule (§0). The
  fix is `|ŷ − y| / y <= 1 − θ` over the unrounded `np.linspace(0.5, 0.95, 10)`; its docstring already calls it VSI-Bench's
  MRA. Every earlier result that is graded again is reported beside its old grade, never pooled with it.
- **The rest of the official rule.** A choice is the letter of the option the answer names (`mission_score.option`; the
  session already refuses a non-option), matched exactly. Unknown, invalid or missing scores 0, the official worst case.
  `vsi_score.py` holds the aggregation and cites the official source, which is never imported. Units pin the rule to
  hand-worked official cases: truth 2, answer 3 scores 0.10; truth 10, answer 9 scores 0.9; "B. sofa" is B.
- **Relative direction when a difficulty is absent.** The official merge averages easy, medium and hard, and raises if
  one is missing (`utils.py:146-153`). Here the merge is the mean of the difficulties present, and a macro score is the mean
  of the types present, printed with the types it holds. ARKitScenes alone has 7 types: no appearance order.
- **Per arm:**
  - full and debiased, each as macro (the 8 official types, relative direction merged) and micro (per question), with 95%
    bootstrap intervals over videos;
  - each of the 10 raw types and the merged one, and each dataset;
  - for the loop arms, calibration beside it: coverage, confidently wrong, unknown share (mission_score).
- **References in every report:** the leave-one-scene-out constant (free), `context`, and `frames` when it ran.
- **Paired:** the primary (§1) for each variant; the known order (`none` and `loci-noread` below `loci-rule`, 95% interval
  below 0, or no claim stands); the two `context` differences (§4); the guardrail; cost in dollars, calls and tokens per
  question.
- **Anchors stay in.** field_report leaves out a task where both arms score 0.05 or below, or 0.95 or above. With a median
  of 2 core questions a video, that would drop many videos for chance, so the VSI report keeps them and says how many the
  rule would have dropped.
- **Capture or use (free, after a live run).** T0's oracle (`mission_t0_oracle`, which already answers every VSI family
  through loci's queries) answers each question again from the agent's store as the agent left it (ROADMAP §2): both right,
  memory worked; probe right and agent wrong, a use failure; probe wrong and agent right, the context or luck; both wrong,
  a capture failure. At the floor the oracle says unknown where it needs a pose.
- **Pairing fix:** a recorded row is asked at most once a run (`field_replay.py:117-118`), so its slot is its id alone, with
  its trigger kept beside it. Every question then pairs across chunks, empty asks and an extra compaction in one arm.
  field_report keys a slot by (trigger, slot), so `context`'s end ask is paired with the loop arms' after-loss one by
  vsi_bench's report, on question id.

## 6. Tasks, splits and validity

- **A task is a video.** Dev and held-out by a seeded hash of the scene name, two to one within each dataset. Held-out
  videos are never tuned on. The 8 VSI-asked homes are dev whatever their hash: they have been tuned on since September.
- **No per-video scripted admission yet.** 280 of 288 videos have no per-frame truth, and the scripted agent does not see
  pixels, so field_bench's "solvable by the scripted reference" cannot be judged per video. Once the raw data gives
  visibility (§3), it can for the 138 ScanNet and ScanNet++ videos, by field_bench's own rule. Until then:
  1. **Predictable types leave the primary** (a constant at 0.5 or more): none on the debiased set today (§0).
  2. **What loci can carry, per type and rung:** T0's oracle on the 8 homes, posed and floor bridges, ideal writer. A type
     below 0.8 at the floor but not posed is labelled "needs a shared frame" in every report. A type below 0.8 on both is a
     loci finding (AGENTS.md), fixed or explained before any paid VSI result is read for it, except route planning, which
     has no query by design (§1). Types stay in the official score either way.
  3. **A task is measurable** when its package validates, its video decoded to 32 distinct keyframes, and it has at least
     3 debiased questions: 202 of 288 videos (ARKitScenes 77, ScanNet 78, ScanNet++ 47); 138 have 6 or more (44, 55, 39).
- **The known order** is checked at calibration and in every full run, as in field_bench.

## 7. Profiles, cost and run order

| # | Profile | Tasks | Wall / cost | Concludes |
| --- | --- | --- | --- | --- |
| 1 | `vsi-smoke` (scripted) | 3 videos (one per dataset) and 1 floor-bridge home; arms `none`, `notes`, `loci-noread`, `loci-rule`; the scripted agent gives a fixed blind answer per type (a choice's first option; a fixed number per type), no truth read | under a minute (estimated), free | plumbing: decode, packages, pose-free replay, losses, chunked asks, scorer, report, no name in any packet |
| 2 | `vsi-t0` (experiment) | the 8 homes, posed and floor bridges, ideal and noisy writers | minutes (estimated), free | which VSI types loci carries without a pose |
| 3 | live smoke | 1 ScanNet video, `loci-rule`, Haiku at effort high | about 10 min; $0.5-1 (estimated), cap $2 | one image run's cost; images delivered; compaction at 7, 15, 23, 30; chunked reports |
| 4 | calibration | the 12 dev videos with the most core questions (each with 3 or more; mostly ScanNet and ScanNet++, since ARKitScenes has 42 core questions in all); `loci-rule`, `loci-noread`, `none`, and `context`; Haiku at effort high | $15-25 (estimated), cap $30 | the known order on the core; the SD of a paired video difference, which sizes every later run; what memory recovers against `context` |
| 5 | first comparison | `loci-rule` against `notes`, then `album`, on the same 12 | $10-15 each (estimated) | does loci beat the agent's own log after a loss? |
| 6 | `frames` (optional) | calibration's 12 videos (about 180 questions) | $2-4 (estimated) | the published protocol, for comparison with published numbers |
| 7 | full (by hand) | about 60 held-out videos, stratified; the four loop arms, `context`, `frames`; Sonnet 5.5 optional | $100-200 (estimated) | the headline |

- **No paid run yet** (Dan, 16 October). Each paid step needs his go, `--allow-paid` and `--budget-usd`. The costs are
  estimates until the live smoke measures one run. Nothing here is a long test: 32 keyframes, and the tools refuse more than
  100 without `--long`.
- **The model.** "Haiku at effort high" is Haiku 5.5 (`claude-haiku-5-5 --effort high`): `harness.check_effort` refuses an
  effort for Haiku 4.5, the model of every earlier round. So calibration is a new model as well as a new tier; no Haiku 4.5
  number carries over.
- **When the raw data arrives** (§3), free first: the alignment check, posed packages, the boxes-and-poses frame check,
  visibility, then T0 and admission on the 138 videos. The first paid posed run replays calibration's ScanNet and ScanNet++
  videos at the posed rung, so floor and posed pair on the same videos and questions.
- **Quick's resolution is unknown for VSI, and likely coarse.** Core videos carry a median of 2 core questions (§0), so the
  SD of a paired video difference may be 0.25-0.3 rather than field_bench's 0.19-0.24. At 12 videos that detects about
  0.22-0.27 (pairs ≈ 7.85 · SD² / Δ² + 2, ROADMAP §6). Calibration measures the SD, and the known order is judged at the
  size it implies: a known order missed at 12 videos is "inconclusive", extended to 24, not a failure of the tier. Videos
  are the unit; a per-question interval would overstate what 12 videos show.

## 8. The free build

Modules, each one concept and well under 500 lines (`field_bench.py` is at 474, so VSI lives beside it):

| Module | Concept |
| --- | --- |
| `src/loci/eval/vsi_package.py` | VSI rows and keyframes as mission packages (MISSION-TESTS §3). It takes a keyframe source that yields pixels, time and, when known, pose, camera and depth: the video-only source now, a raw-stream source when ScanNet's and ScanNet++'s data arrives (§3); units feed a synthetic one |
| `src/loci/eval/vsi_video.py` | the one decoder adapter (PyAV, an optional extra `vsi`): frame count, rate, the frames at given indices |
| `src/loci/eval/vsi_score.py` | the official rule; aggregation (full and debiased × macro and micro × type × dataset); bootstrap; the constant reference |
| `src/loci/eval/vsi_bench.py` | splits, the profiles and the report (it calls `field_run` and `field_report`) |

Contract changes:
- MISSION-TESTS §3: a frame's `pose` and `camera` may be null (the floor), and so may scenario.json's `camera`;
  scenario.json may declare `losses`. The optional `depth` frame key comes with the depth rung, not now.
- `field_types.Observation`: pose, camera, position_m and rotation may be empty (the floor).
- `field_replay`:
  - pose-free packages: no origin, no `pose` in a packet, and a body that says no position or heading is given (§2);
  - `loss_steps` merges declared losses, so `after_loss.max` counts them all;
  - with no loss (`context`), the rows come as an end ask.
- `field_session`: `_Sensor` writes `loci.pose` and `loci.camera` only when known; the packet omits `pose`; a queue of rows
  still due gives end asks in chunks of at most `asks.chunk`, each with the trigger of the ask it belongs to.
- `vsi_score.mra`: the official rule exactly, for VSI rows only (§5; `question_score`).
- `field_grade`: a recorded row's slot is its id (§5).
- `mission_feed` and T0: frames without a pose.
- `field_scripted`: waits when it has no pose, and gives the fixed blind answer to a VSI row.
- Packages go to `~/.loci/benchmarks/loci-packages/vsi-v1`, passed with `--packages` as every recorded plan already takes them.
  They stay outside the repo: the footage carries ScanNet, ScanNet++ and ARKitScenes terms. They are built on demand, for
  the tasks a profile plays (all 288 at 32 PNG keyframes are roughly 4-5 GB, estimated).

Tests, model-free:
- MRA and the scorer against hand-worked official cases (truth 10, answer 9 among them), and the relative-direction merge
  with a difficulty absent;
- the builder on synthetic frames: indices, times, PNG markers, no name in any agent-facing file;
- a pose-free replay through the session: no `pose` in any packet, no `loci.pose` written;
- declared losses and chunked asks: every VSI row of a package is asked exactly once (it fails while `max` is 1);
- pairing by question id, with several rows of one type in one ask and with an extra compaction in one arm (both fail
  before the fix);
- a free e2e contract that plays `vsi-smoke` on the local videos, skipped when they are absent.

The `frames` runner (one `claude -p` per question, the 32 images and the official prompt) is paid code: it is built with
profile 6, dry-run against the fake `claude` the driver tests use. `context` needs no new code beyond the end ask. Docs when built: TESTING.md, MISSION-TESTS §3,
FIELD-MISSIONS §6, e2e/bench/field/README.md, FINDINGS.

## 9. Review against VISION.md

| VISION §8 asks | Here |
| --- | --- |
| The loop, not the parts | the agent writes its own memory frame by frame and answers after losing its context; nothing from truth reaches the store |
| With and without loci | `none`, `notes` (its own log), `loci-noread`; `context` (in context, no loss), `frames` and `album` as references |
| Beyond the agent's context | forced losses every 8 keyframes and just before the end ask |
| Fidelity over time | not measured: VSI asks only at the end; the sim tiers keep it |
| One camera first | the floor rung: pixels and time, nothing else |

| VISION §8: do not test | Here |
| --- | --- |
| loci's own identification | never graded; the probe is a diagnostic |
| the agent's control skill | the route is recorded |
| recall against a dataset's label list | **the tension.** VSI asks about classes the agent cannot anticipate, so a store that holds fewer things scores lower whatever its quality. Mitigations: the mission names what matters (objects, counts, places, sizes, the space, first sightings) for every arm alike; the probe reports how many misses are capture; no change is adopted on VSI evidence alone (§1); the tier is not the ship decision. It limits absolute claims, not the paired one: every arm faces the same unanticipated questions |
| single frames with memory from ground truth | none: every write is the agent's |
| candidate lists chosen with ground truth | VSI's own options, the same for every arm |
| bursts short enough for the context | 32 frames fit, hence the losses; `context` is the in-context reference, never the test |

## 10. Decisions for Dan

1. Build the free part now (§8; profiles 1 and 2)? *Decided (16 October): being built.*
2. The primary on the debiased set (recommended), or on the full set. *Decided (16 October): the core of the debiased set
   (§1), Haiku at effort high, no paid run yet.*
3. "Photos-only" as `context`, the same protocol with no loss (recommended, in calibration); `frames`, the published
   protocol, only when a comparison with published numbers is wanted; `album`, photos kept through losses, after
   calibration?
4. The survey mission (recommended), or the home cleaning mission the ARKit packages use.
5. The floor declares no camera (recommended), or a nominal camera per dataset, as an integrator would.
6. (Decided 17 October: no. VSI rows get VSI's rule through `question_score`; loci's MRA is unchanged.) loci's MRA becomes the official rule exactly (§5: the review's blocker, since the primary is scored by
   `mission_score`). Earlier results graded again are reported beside their old grades. Should the old reports be
   re-issued, or left as they are with a note?
7. When ScanNet's raw data is requested, add each scene's `<scene>.txt` (axis alignment) to ACCESS.md's download list (§3).
