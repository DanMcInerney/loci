# Handoff (21 October 2026; branch table updated 7-8 November; all three lines merged into `master` on 8 November)

**For:** the next agent working on loci. Read VISION.md, then this file, AGENTS.md, FINDINGS.md ("Where things stand" and the 19-21
October entries) and AFTER-THE-KILL-RULE.md. The previous handoff (16 October) is in git history: `git show e7df853:HANDOFF.md`.

## Where the work is

| Branch | What | State |
| --- | --- | --- |
| `stage1b/int` | Stage 1 and stage 1b built, reviewed, repaired; every paid result recorded; since 7 November also the architecture simplification (fast-forwarded to `arch/simplify`). `claude/claude-code-baseline-runs-8d2d1e` stays at 75c28d1, stage 1b before it | On `master` (PR #19, merge commit 1c15712, 8 November) |
| `arch/simplify` (= `stage1b/int`) | The architecture simplified (7 November): one owner per concept, e2e the contract; FINDINGS' second log entry | On `master` (PR #19, merge commit 1c15712, 8 November). Lane and fix branches `arch/lane-*`, `arch/fix-*` are merged into it |
| `lmm/int` (on `arch/simplify`'s 9588a21; reviewed at f2837f6, repaired once on 8 November) | Long-mission memory, first slice (7-8 November): `view map=true` (three panels, one PNG), `remember.context` and the `Memory here` look note, `loci view`, the brief's `Map:` line, the field arm `loci-notes`; LONG-MISSION-MEMORY.md and STORE §12 say what was built, deferred and dropped. The review's repair pass fixed the picture's side widths, pose marker, labels, strips and fog and added a time-shaded track and faint gone things (FINDINGS' top entry). Units 1,669 and e2e 343 pass; P2 (the map alone, paid) ran on 8 November; the host writes the context marker beside `--recorded` (Dan, 8 November) | On `master` (PR #19, merge commit 1c15712, 8 November). Lane and step branches `lmm/step0`, `lmm/b`-`lmm/e` are merged into it; the plan is `<archive-dir>/LMM-PLAN.md` (outside the repository). `lmm/docs` holds its documents |
| `claude/stoic-heyrovsky-f00dd7` (18677aa) | The fair `tape`: `frames` returns each frame beside the header it was served with | Not merged. Until it is, score fair-`tape` runs with its `loci_bench` first on `PYTHONPATH` (the `stage1b/int` parser cannot read the headers) |
| `claude/unruffled-almeida-262e4e` (573b0fc) | The family admission extended: searchable notes, write cost, a fusion family | Not merged. Both branches add a top FINDINGS entry: a small conflict |
| `claude/project-status-a7aaf4` (b9e57fa) | LONG-MISSION-MEMORY.md: the design for weeks-long missions (look notes, wake-up, areas as things, agent views), written against `master` | Reconciled with `space.py` and built in part on `lmm/int` (above); its copy there carries a status section and the 14 findings' resolutions. This branch's copy stays as written |

## What we found

1. **The agent writing every frame into loci (stage 1) costs twice `tape`'s tokens:** killed.
2. **The robot's loop recording every frame, with the agent only annotating (stage 1b), fixes that cost.** On sol high it compacts 1.03x as often as `tape`.
   It narrowly failed its non-inferiority rule: all memory questions −0.067 (limit −0.05), tokens 1.21x (limit 1.2x).
   An independent review found the score failure rests on one noisy case, and that `tape` itself moves 0.05 between runs.
3. **Across three models, loci never beats `tape` on score, and it costs more.** Models: sol high, luna xhigh, Sonnet medium.
   - Tokens: 1.08x to 1.38x `tape`'s.
   - How agents use loci's notes and beliefs depends on the model: sol annotates 20% of frames; luna 30%, plus 34 recalls a case; Sonnet almost never.
   - loci's tool text alone (1,247 tokens against `tape`'s 447) costs Sonnet 1.18x `tape`'s compactions.
4. **What works is the record of frames, each with its time and pose, looked at again by label.**
   - The agent finds a frame's label in three ways:
     - from its own notes or loci's replies: about a third;
     - from recent context: a fifth;
     - from Codex's encrypted compaction summary, or by time and order: the rest.
   - It then checks by looking. loci's lookup by place or time (`recall looks`) was never used.
5. **The free synthetic tests agree.**
   - Notes the agent can search tie loci on every question family, at about half the characters.
   - loci's fused positions are no better than a plain average of the sightings.
   - By a rule fixed beforehand, every family reads D.
6. **SpatiotemporalBench at 19 cases cannot separate arms on score.** The per-case SD is about 0.25; ±0.05 needs about 100 cases. Use it to check cost and plumbing.

## The decision pending (Dan's)

**D:** loci becomes the loop-recorded ledger:
- frames with their time, pose and camera;
- `view`;
- notes the agent can search, plus lookup by time and place;
- the 3D explorer.

The claims layer (beliefs about things, fusion) moves behind a serve option, and nothing is deleted. This changes VISION's promise of fusion, so it needs Dan's yes and a STORE §12 entry.

## Next, ranked

1. **The paid runs for the long-mission-memory slice, on Dan's go** (written in TESTING.md; `--allow-paid` and `--budget-usd`, the code frozen while one runs):
   - **P1**, the look note alone: `field_bench run quick --arms loci,loci-notes,none`, about $14 for 12 tasks (36 runs), about $25 with the extension;
   - **P2**, the map alone: **done on 8 November** ($25.43; FINDINGS' top entries). The map is used (17 of 20 runs) but not better than no map form (-0.068 [-0.151, +0.015] over 12 pairs); `none` ranks below `loci`. A one-arm quick plays 20 tasks, about $8-9 a run;
   - optionally P0 first, the stage 1b gate probe on the recorded role, to measure the footprint rise (+206 characters) the plan only projected.
2. **Dan decides D;** then merge the two branches above.
3. **Build D** on `arch/simplify` (DESIGN.md §3 says where each piece plugs in):
   - contract first, Sonnet lanes, one Opus review, one repair;
   - a free footprint probe (target: `tape`'s 447 tokens plus at most 200) and a 2-case smoke;
   - optionally, a SpatiotemporalBench cost check: tokens and compactions at most 1.05x `tape`'s.
4. **Where an index would matter:** long missions, with thousands of frames, restarts and days between visits. There a compaction summary cannot hold the labels. Test lookup by time, place and the agent's words there. The 400-keyframe tests run only when Dan invokes them.
5. **If any of `recall` survives, fix what agents trip on:**
   - `brief` beside another form;
   - `size_m {r, h}`, which has one reading;
   - `what` falling back to any word;
   - an annotation's `r-` id accepted as a look.

## Operating notes

- **Codex luna:** HTTP 429 at 18 concurrent sessions; 8 worked. The weekly quota reset on 20 October at 13:42 UTC.
- **Claude Code runs:** they bill the CLI's stored login; check `claude auth status` reports the intended billing organization first. Sonnet medium costs about $0.85 a case at API prices.
- **Run data:** benchmarks/results/stbench/{20261019-s1-codex, 20261020-s1b-codex, 20261020-xm}.
- **Frozen snapshots:** the worktrees `s1b-snap` (9be2111) and `s1b-xm-snap` (18677aa).
- **Readers:**
  - `benchmarks/analysis/stb_stage1.py --rule 1b` (the verdict; it reads Claude runs too);
  - `stb_stage1b_anatomy.py` (cost and use);
  - `stb_lookup_source.py` (how frames were found);
  - `families_table.py [--dense 3]` (the free admission).
