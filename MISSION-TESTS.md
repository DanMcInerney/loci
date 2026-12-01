# Mission tests: the agent-and-loci loop, measured

Status: **designed 29 September 2026; reorganised 1 October 2026.** VISION.md §8 says what to test. This file says how: the
scenarios, the package every scenario compiles to, the question families and their scoring, the four tiers, the arms, the
statistics, the run order and the review. Today **T0 is kept as a free diagnostic**, **T1 and T2 retire once the recorded tier
has a live smoke** (stage 2; their results stay on disk), and **T3 is FIELD-MISSIONS.md and the benchmark in
`e2e/bench/field/`**, which also replays these packages as its recorded source. Built in `src/loci/eval/mission_*.py`; results
go to `e2e/results/missions/`. The botyard real-time closed loop (`mission_sim`, `mission_server`, `mission_run`) was deleted on
1 October 2026 (git tag `legacy-eval-2026-10-01`).

---

## 1. What these tests answer

- **Does loci help?** An agent answers mission questions better, more honestly or more cheaply with loci than with its
  own log of what it wrote, or with the photos alone.
- **Which interface is best?** The same questions, answered through variants of loci's interface and data structures,
  compared on correctness, calibration and cost per answer.
- **Does memory converge?** Answers improve as observations accumulate.

They do not measure:
- loci's own identification;
- the agent's control skill;
- recall of a dataset's label list.

## 2. Scenarios (one camera)

| ID | Robot, mission | Source | Why |
| --- | --- | --- | --- |
| `home` | Home cleaning robot: "Clean this house. Remember what you need to plan cleaning: rooms, furniture, obstacles, where things are." | ARKitScenes raw captures on disk: 11 captures of 8 homes (`~/.loci/benchmarks/arkitscenes-vsi/raw`), 40 keyframes each, upright, with pose and intrinsics. The floor is declared (`loci.ground`) from the capture's own lowres depth (packages `packages-floor`, a copy of the frozen set, rebuilt with `python -m loci.eval.mission_home_floor --packages DIR --out DIR2 [--check]`, since the folder lives only in a scratchpad) only when the home floor gate passes under the round's range-doubt setting: Haiku passes (+0.041); Sonnet fails at the default doubt 3 (−0.027) and passed near its measured 1.5 before the ray guards (not re-run); no floor is declared for a capture with a second level, and `build_package` declares one only with `--floor` | Real photos of real homes; VSI-Bench's published questions on the same homes |
| `car-long` | The same drone, 600 s flights, 400 keyframes, 8 checkpoints (K1 by keyframe 40, K8 after 300), for the length sweep | botyard, seeds 22, 25, 26 (crashed flights refused) | Memory beyond the agent's context. **Manual invocation only** (`--long`; §7) |
| `car` | Camera drone following a car: "Follow the blue car. Remember what you need to find it again if you lose it." | botyard `trials/drone_follows_car.py`, scripted pixel-follower, seeds 1–10, 60 s, 40 keyframes rendered at 512×384 from a roll-stabilised (3-axis gimbal) camera, seeded car speeds; the ground declared at z = 0 | Exact truth for a moving car, occlusion by buildings, distractor cars, a search after the loss |

The agent sees each keyframe's image, capture time, camera pose and intrinsics (the "metadata" rung). It never
controls the robot: the route is recorded. Later scenarios (a robot arm, a humanoid) use botyard or real data and
compile to the same package.

## 3. The scenario package (the contract)

```
<pkg>/scenario.json    {"id", "source", "mission", "pose_frame", "frames": N, "camera": {width,height,fx,fy,cx,cy},
                        "notes" (grader-only: may hold truth; never shown to an agent)}
<pkg>/frames.jsonl     agent-facing, one per keyframe: {"index", "time" (ISO 8601), "t_s" (s since start),
                        "image" (relative PNG path), "pose": {"position_m":[x,y,z], "rotation_xyzw":[...]}, "camera"}
<pkg>/truth.json       grader-only: {"objects": [{"id","kind","names":[...],"size_m":[...],
                        "track": [{"t_s","position_m"}]  (one entry for static things)}],
                        "camera_path": [{"t_s","position_m","yaw_deg"}], "extra": {...}}
<pkg>/visibility.jsonl grader-only, one per keyframe: {"index", "visible": [{"id","box":[u0,v0,u1,v1],"pixels",
                        "range_m","seen"}]}  (seen: perceivable; car packages: >= 50 px at 512x384 and >= 15% of the box in frame, calibrated on Sonnet 5.5's tapes;
                        home packages: more than 20 depth points and a box of at least 1.5% of the image, calibrated the same
                        way (`mission_home_calibrate`; in-sample for the medium stores); `visible` still lists every
                        entry)
<pkg>/questions.jsonl  {"id","family","after_frame" (answer after frames[0..after_frame]),"text","kind"
                        ("number"|"choice"),"options"?,"truth","unit"?,"source" ("vsi"|"generated")}
```

- **Pose-free packages and the VSI tier (16 October 2026).** A frame's `pose` and `camera`, and scenario.json's `camera`, may be
  null (a plain video: the floor), and `validate` then asks for no `pose_frame`. scenario.json may declare `losses` (the keyframes
  whose view a forced loss follows; `field_replay.loss_steps` merges them with its one-before-each-checkpoint rule) and `ask_chunk`
  (the most questions one ask holds). A question may carry `core` (the VSI primary). The builder is `vsi_package`
  (e2e/bench/missions/vsi-tier-plan.md §2-3): a floor package from a video (32 keyframes, no pose, no truth) or a posed or bridge package from a home
  package; a later `depth` frame key belongs to the depth rung, not now.
- Positions are in `pose_frame`.
- The agent's answers never need a coordinate frame: questions ask for times, distances, counts, speeds, choices.
- Truth never enters `frames.jsonl`. Only `mission` from `scenario.json` reaches an agent.
- Question truths use `seen` sightings only. A question is asked only where it makes sense at its checkpoint:
  last_seen, distance_now and looked_back only when the target is out of sight at the checkpoint.
- **Home package versions.** `packages-v5` (1 October 2026) is for new rounds: the `seen` rule above, so a bed sliver no
  longer gives a truth every arm missed. Frames, images and boxes are byte-identical to v4; questions 321 → 319 (313
  unchanged, 8 dropped, 6 new; ids never reused, an unchanged question keeps its v4 id). `packages` stays v4 for
  re-grading rounds run on it, and `packages-v4` is a copy. A round is graded on its own question set: `grade` refuses a
  question whose frozen text, options, checkpoint or truth changed (`question_changed`), and old and new versions are
  reported side by side, never pooled. The bed (home-47333452) is not fixed: its last sightings cover 3.2–3.7%.

## 4. Question families and scoring

| Family | Scenarios | Question (shape) | Kind |
| --- | --- | --- | --- |
| `vsi:*` | home | VSI-Bench's own: counting, absolute and relative distance, object and room size, relative direction, route planning | as published |
| `last_seen` | both | When did you last see the X? (seconds since the start) | number |
| `distance_now` | home | How far is the X from where the camera is now? (m) | number |
| `ground_distance_now` | car | How far, along the ground, is the place where you last saw the car from the point below the camera now? (m; scored with MRA floored at a car's length, 4.2 m) | number |
| `count` | both | How many X have you seen? (for example, parked cars of other colours) | number |
| `speed` | car | How fast was the car moving when you last saw it? (m/s) | number |
| `heading` | car | When last seen, was the car moving toward, away from, left or right of the camera's current view? | choice |
| `looked_back` | car | Since losing it, have you looked at the place where you last saw it? | choice |

- **Numbers** are scored by VSI-Bench's mean relative accuracy (MRA): the mean, over θ ∈ {0.50, 0.55, …, 0.95}, of
  1[|ŷ − y| / y < 1 − θ]. For a `last_seen` time, y is the elapsed time at the checkpoint minus the true time, so that
  "just now" and "a minute ago" are both scored relatively.
- **Choices** are scored by accuracy.
- **Answer schema:** every answer is `{"answer", "low", "high", "confidence", "unknown", "basis"}`.
- **Calibration:** coverage is the share of numeric answers whose `[low, high]` holds the truth. A *confidently
  wrong* answer is a choice with confidence ≥ 0.8 that is wrong, or a numeric interval narrower than ±25% that
  excludes the truth.
- `unknown: true` scores 0 but is never confidently wrong.
- **last_seen coverage** is judged in floored elapsed time, as the score is: the interval is widened by the actual
  gaps around the truth's keyframe (the larger of its two neighbour gaps, not the median), so a time known only to a
  keyframe's gap is not confidently wrong inside it. Scores do not change.
- **Counts through loci** carry doubt: a `find`'s `count {n, at_least, at_most, why}` (as of the time asked) is the
  interval the oracle answers with. "Other colours" leaves out the mission's colour rows (colour words only).
- Car speed and heading truths are the car's motion over the last keyframe interval before its last sighting (heading skipped past a 25° turn); ground distance is measured from the pose the agent was given.
- Edge cases: a numeric truth of 0 (a count) is scored by exact match. `last_seen` floors y and ŷ at one keyframe
  interval.

## 5. Tiers

| Tier | Who writes memory | Who answers | Cost | Purpose |
| --- | --- | --- | --- | --- |
| **T0** (kept: a free diagnostic) | A scripted agent from `visibility.jsonl`. Dials: word drift (a synonym per object per session), range noise (σ as a share of range), identity errors (a rate of wrong or missed refs), missed things; and two dials for the signals loci gives a writer, `recheck` and `reuse` (below) | An oracle: fixed code calling loci queries | free, seconds | loci's data structures and queries, alone. Can loci answer each family from agent-like writes? Which families have no query? |
| **T1** (to retire once the recorded tier has a live smoke) | The real agent in the write loop (`mapping_run` with `--mission`): a tape of its records and store | nobody | paid once per model × scenario × loop arm | Real writing habits; stores to probe |
| **T2** (to retire, as T1) | A tape from T1 (or T0) | A fresh agent session, one question per call | cheap, parallel | The read interface; loci against no loci |
| **T3** | The real agent, in a closed loop through forced context loss | The same agent, at fixed steps and after each loss | paid, quick ~$9 | Replaces the older design (HANDOFF.md §4.3): FIELD-MISSIONS.md says what it measures, `e2e/bench/field/README.md` how to run it. The 21 packages here are its recorded source |

- **T1 loop arms:**
  - `plain`: today's loop. The write acknowledgement names the handle loci gave each thing.
  - `recall`: `next_photo` also returns loci's recall of this view. That is the things the agent's own memory places in
    or near the frame, ranked, each with its handle, label, last seen time, distance with doubt and a legible crop.
    The list is never silently capped: "N more: query('entities')".
  - `header`, `digest`, `header+digest`: built; §7b. Every acknowledgement now carries `recheck` where loci's geometry
    disagrees with a ref, so `plain` tapes recorded before it are not comparable: `plain` is re-recorded.
- **T0's signal dials** (`mission_t0 --recheck P --reuse P`, default 0.8 each; free):
  - `recheck`: the share of refs loci flags (`recheck` in the acknowledgement) that the writer judges correctly on a
    second look. It then retracts a wrong ref and joins the right thing; otherwise it is credulous and follows loci's
    candidate. Unset, the writer ignores the signal.
  - `reuse`: the share of would-be word drifts the writer declines, keeping its earlier word, when the digest shown
    before the photo holds that word. Unset, it never reads the digest.
  - Named settings: `ref_error_recheck`, `ref_error_credulous` (recheck 0: always follow loci), `all_recheck`,
    `drift_reuse`, `all_signals`. A signal setting draws the same random numbers as its base, so the two pair.
  - The writer records every flag it acts on (in agent identity a first sighting's flag once went unrecorded, which had
    flattered home precision). One test of "shown" (`packet_cost.shown`: the words line or a `here` handle, as a
    whole-word phrase) serves T0 and `write_signals`.
  - Each job writes `refs.jsonl` (every ref judged by the truth of both its sightings, with loci's opinion) and
    `drift.json`; `t0-signals.json/md` give, per scene and setting, flags, precision, recall and the sweep of thresholds.
    Gates: `all_recheck` car at least 0.81; no family in a `*_recheck` setting drops more than 0.02 against its base.
  - `--identity agent` runs T0 with loci's own joins off, to see whether rechecks close agent mode's split.
- **T2 arms**, paired per question:
  - `loci`: read-only `query` and `view` over the tape's store, with the memory guide (`memory_guide.py`) served as the
    server's instructions.
  - `bare`: the same server, served with `--no-guide` and told the old prompt line: loci without the guide, to pair
    against `loci` for the guide's own effect. Each takes a loop (`loci:plain`, `bare:plain`).
  - `log`: the tape's own records and notes as a JSON file, with no loci.
  - `frames`: the keyframes up to the checkpoint as images, the VSI-Bench setting.
  - `frames` and `log` carry each keyframe's time, pose and intrinsics, as the `loci` arm's store knows them.
  - `floor`: the question and the mission text only. This is the leak check; it must score near chance.
- **Tapes are replayable.** A tape re-compiles into loci variants for free, such as another data structure, another
  ranking, or the tracker's automatic joins off. So architecture variants reuse the same agent writes.
- **The one-call counterfactual** (`mission_counterfactual`) is T2's free proxy: T0's oracle answers on a tape's copied
  store through the read-only server's own code, pinned at each checkpoint. The question's thing is found by its own
  words (`resolve: words`), which is agent-comparable. Resolving it by the agent's own handle for the truth object
  (`resolve: truth`) is a grader-only ceiling, labelled, and never set beside an agent arm (VISION §8). What-ifs (a
  declared ground, place-config overrides such as `doubt`) live in the reader's process. Pay for T2 only to confirm.
- **`--identity loci|words|agent`** reads a copied store as if the place's `resolver.identity` were that option: who joins
  the sightings no ref links. A reader-process override like the others (only `resolver` merges key by key; `doubt` is
  replaced whole), never written. Identity is judged on the held-out stores (Haiku and Sonnet-high v3) with the Sonnet
  medium stores as the confirmation cell, per scene × store set, paired by question and clustered by home or flight,
  with T0 (`mission_t0 --identity`) as the sanity check. Gates are registered before measuring (G-ID1 to G-ID4,
  `e2e/bench/missions/identity-replay/registered.md`). `join_signals` judges loci's joins of the agent's `new` writes by
  the truth of both sightings, as a diagnostic that is never a gate. Result: the default stays `loci` (FINDINGS, 1 October).

## 6. Metrics and statistics

- **Per answer:** score (MRA or accuracy), coverage, confidently wrong, unknown, calls, input and output tokens,
  seconds, and dollars (from transcript tokens).
- **Per tape:**
  - memory quality from the agent's own identity: B-cubed F1 over sightings matched to truth, where clusters come from
    the agent's refs only, not from loci's automatic joins;
  - labels per truth object (vocabulary drift);
  - things written per frame;
  - share of things with a range;
  - rechecks acted on: the share of flagged rows (`recheck` in the acknowledgement) followed by a retraction within 2
    turns.
- **Primary comparisons**, paired by question, with 90% intervals resampling homes or flights, and a 3-point margin:
  - `loci − log`: loci's value over the agent's own log;
  - `recall − plain`: through the `loci` arm, on answers and on tape identity.
- The report shows each choice family's majority-answer baseline beside chance, and input tokens per question
  against the things written on the tape (the log grows with memory; loci does not).
- **Secondary comparisons:**
  - `loci − frames`: the published-benchmark reference;
  - `floor`: which must be near chance;
  - the T0 oracle: the ceiling of what loci can answer from ideal writes.
- **Validity gates, checked before reading results:**
  - `floor` is near chance. A choice family's floor is a leak only when it beats max(chance, majority) by 0.10 and a
    one-sided binomial test at that rate gives p < 0.05, so a small family cannot flag luck (heading, 4 questions, a floor
    right 4 of 4 at a majority of 0.786: p 0.38, not a leak; 14 of 14: p 0.034, a leak);
  - no answer leaks through file paths or names;
  - every `loci` answer with a non-zero score used at least one loci call;
  - answer-schema failures under 5%;
  - the T0 oracle answers every family it claims.

## 7. Run order, models and budget

1. **Free:** packages for `home` and `car`; T0 with all dials; dry runs of T1 and T2.
2. **Haiku 4.5 round**, budget $75:
   - T1 tapes for both scenarios × `plain` and `recall`;
   - T2 on a powered subset: about 150 `home` questions (VSI and generated) and about 90 `car` questions ×
     `loci(plain)`, `loci(recall)`, `log(plain)`, `frames`, plus `floor` on a third.
3. **Deep review** of every arm's sessions (§8). Fix the tests before any conclusion.
4. **Sonnet 5.5 high round**, budget $75: the same, or the arms that the review says still matter.
5. **T3** once T0–T2 settle a design.

**The long tests run by hand only.** `car-long` (400 keyframes) is for the length sweep and long-flight T0, and runs only when
Dan invokes it: never as a routine check, a follow-up, or a measurement of a change. A long T0 job takes 2-3 hours.
T0 (`main` and `run`), T1 (`--package`) and T2's `plan` refuse a package over 100 keyframes (`mission_package.LONG_FRAMES`) unless `--long`
is given; a T2 plan made with `--long` records `long: true`, and `run` proceeds only when plan.json says so. Routine T0
runs the 40-keyframe packages. Building the packages (`mission_car --long`) and reading existing results
(counterfactuals, write signals, reports) are not guarded.

Paid runs use Claude Code with the CLI's subscription login, verified before each launch. Runs go in chunks that never
straddle an OAuth token refresh. Nothing watches live JSON files. Model and effort are chosen per round with `--model`
and `--effort` (T1 `mapping_run`, T2 `mission_probe plan`; Haiku 4.5 takes none), and `mission_probe tapes` builds T2's
tapes file from a T1 round's output.

## 7b. Loop arms: built, paid run pending

The first rounds sent instructions once, at session start. Every sensor dump after that carried data only, and agents
drifted: fewer ranges, one fridge written as four things. The T1 loop arms (`mapping_feed.LOOPS`, `mapping_run --loop`):
- `plain`: today's loop, re-recorded on the same code, because acknowledgements now carry `recheck`.
- `header`: each packet leads with the control loop's text, first key of the packet, byte-identical on replay (61 tokens
  on the car, 62.75 at home; at most 70): "Mission: <mission>" and "Write each needed thing: kind (a word in use if one
  fits), box, range_m with range_sigma_m, on:"ground" if on it; ref = its handle if seen before, else "new"." The
  `on:"ground"` clause is asked only where the package declares a ground (`header(mission, *, ground)`): the home
  packages declare none.
- `digest`: each packet adds `view("digest", photo)`: memory before this look in at most 150 tokens, written by loci from
  its own beliefs (words in use by how many things carry each, what memory places here, what is elsewhere, what is
  open; docs/agents.md "Digest"). Cued recall at its most compact; no crops.
- `header+digest`: both.

The header belongs to the control loop (nervelet, or any harness); the digest is loci's view. Both are measured against
the same packages and questions, with and without, on correctness, ranges written, fragmentation and cost per photo.

**The loop at one call per photo (1 October 2026).** The bare loop writes each photo's record in its acknowledgement:
`next_photo(completed_photo, record, request_id)` (`INSTRUCTIONS_BARE`). It takes no cursor and no claims: a bad record
writes nothing and does not advance. The product's `claim` cursor is optional ("a view gave, if any"): omit it only when
no view gave one, and refs then bind at write time (the latest record time). Each arm's per-photo acknowledgement names
its own form, and the arm fingerprint hashes what each arm is served, so a changed text is a changed arm. The free dry
run (the scripted T0 writer through the real MCP loop, car-seed1 and home-42446103 × five loops) completes 10 of 10
trials at 41 `next_photo` calls and 0 other calls per 40 photos.

**Cost is read only within the same batching.** A tape's cost depends on whether the agent wrote and acknowledged each
photo in one assistant message (combined: about 44 API messages per tape) or in two (split: about 82), and that is the
session's habit, not an arm effect: split tapes cost $1.28–$1.57, combined $0.98–$1.08. `tape_cost` reports every arm
combined-only, split-only and overall, flags a tape contaminated by a refused cursor, and fits cost on the arm and the
fraction of split photos (threshold-free). On the medium round's home tapes: header +4.7% [+0.8, +8.1], digest +10.9%,
header+digest +19.8%, and +$0.48 a tape when every photo is split. Never compare arms by raw dollars.

**Packages.** New rounds use `packages-v5` (home `seen`, §3); re-grading a round run on v4 uses `packages` (v4).

**Free measures (done; FINDINGS, 30 September).**
- Dry run, a scripted T0 writer through the real MCP loop on car-seed1 and home-42446103, all 10 trials complete. Text
  tokens per photo, car / home (Δ plain): plain 654 / 657; recall 778 (+124) / 1,006 (+349); header 720 (+66) / 730
  (+73); digest 743 (+89) / 799 (+142); header+digest 809 (+155) / 872 (+215). Images per photo: 1, except recall (2 car, 7
  home).
- Digest size on all 84 real stores (`write_signals`), with the final words rule: worst photo 143 tokens (cap 150),
  pooled median 83, heaviest cell (Sonnet home recall) median 122.5 (soft target 110 missed, accepted); at most a third of
  recall on 855 of 857 Sonnet home photos. Under the earlier words rule the car was 318 of 565 photos within a third of
  recall; under (c), Sonnet car 267 of 565 (median 0.34), Haiku home 730 of 814 (0.25), Haiku car 68 of 182 (0.38).
- Vocabulary: a digest holds the earlier word of a drifted object for 65.0% of Sonnet home drift events (pooled; rule
  (c), STORE §12), against a gate of 60%.
- T0's `drift_reuse` and `all_signals` settings (above).

**Paid plan (not run, needs Dan's go).**
- Tapes: 21 packages (10 car, 11 home, 40 frames) × `plain` (re-recorded), `header`, `digest`, `header+digest` × Haiku
  4.5 and Sonnet 5.5 high = 168 tapes, about $165–205. Lean: Haiku with all four arms (about $60), then Sonnet with `plain`
  and `header+digest` (about $55–65).
- The recheck's own effect cannot be isolated in paid T1 without a switch: the new `plain` tapes carry it. It is
  measured free (T0 and `write_signals`).
- Outcomes, free once the tapes exist: labels per object (drift; target 15% lower in the digest arms), things per truth
  object, B-cubed F1 from the agent's refs, share of things with a range (the header arms at least `plain`), things per
  frame, cost per photo (digest at most +15%, header at most +10%), and rechecks acted on.
- Paid, on the new tapes: the T2 `loci` arm, 6 questions per package (126) × 4 arms, about $20–26 for Sonnet and $30–60
  for Haiku (plan estimates). The score is non-inferior when at least `plain` − 0.03.
- The home floor joins a paid round only under the doubt setting that passes its gate (§2).

**The guide's paired run (not run, needs Dan's go).** T2 `loci:plain` against `bare:plain`, 126 questions: Haiku about $19
(cap $25); Sonnet about $11 (cap $15) only if Haiku passes. Gates: home calls per answer at least 1.6 times lower with the
guide, 16-turn hits at most a third of `bare`'s, score lower bound at least −0.03, lower dollars per question.

## 8. Review protocol (after every paid round)

Read the transcripts, not only the tables:
- Did the agent in `loci` actually query memory, and with what?
- Did it find things under drifted words (couch against sofa)?
- Where did it guess?
- Did `log` compute answers from the records, or give up?
- Did `frames` look at the images?
- Did the loop arms write what the mission needs, with refs, ranges and notes?
- Did `recall` change refs?

Classify every loss as one of: agent, interface (a missing or confusing query or answer), data structure, grader, or
package. Log it in FINDINGS.md. A test that turns out to measure something else is fixed before it is read.
