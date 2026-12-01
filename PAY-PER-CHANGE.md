# Pay per change: a summary with no facts, and `still`

**Status: built 8 November 2026, free checks pass, nothing paid was run (G1 in §7 needs Dan's go). The text below is updated where the build and its review changed the design: §3.4, §3.5, §4, §5.** Items A and B of the token brainstorm. Every number is from the
SpatiotemporalBench run of 8 November (Haiku 5.5, compaction at 25k, 9 finished `loci` cases), read only. The labels are **measured** (read from
that run), **checked** (a script over its stores), **proposal** and **projection** (arithmetic that assumes the agent obeys).

The rule behind both: nothing in the agent's context may grow with mission length, and a step should get cheaper as the place becomes known.

## 0. The design in short

- **A.** The core text tells whoever writes a summary that it needs only the goal, the plan, the open questions and the line "recall brief=true
  first". `note` is re-taught as that working state, and the brief quotes up to 600 characters of the note written last.
- **B.** `remember` is for what differs from memory. A look with nothing new needs no call. A new field, `still`, says in a few words that what the
  agent could see over a stretch of looks matched its memory.

Four things changed from the brainstorm when the code and the data were read:

1. `still` needs **no new confidence constant**. It restarts the decay clock and never raises presence (§3.4).
2. `still` must say **how far the agent could see** (`within_m`). The benchmark's sensors state no range, so a cone is unbounded and passes through
   walls (§3.3).
3. "One call covers several looks" is **only the range of `still`**. A `look` on each `seen` item is deferred: the data put its value at about 60 tokens
   a frame, against a real cost in complexity (§3.6).
4. "Unchanged needs nothing" gets an exception, **a thing now seen far closer**. Without it, the fused positions drift (§3.1).

## 1. What the numbers say

| Fact | Value | Label |
| --- | --- | --- |
| The summary at a reset | 5,566 tokens on average; on case 0893 it grew from 7,103 to 23,729 characters | measured |
| What the last summary of 0893 was | Claude Code's fixed section template ("Files and Code Sections", and so on), 227 frame labels, 103 coordinate pairs, and a restatement of loci's tool arguments | measured |
| First loci call in the 4 turns after each of 117 resets | `remember` 71, `recall` 23 (only 3 with `brief`), `view` 5, none 18 | measured |
| `remember` calls | 544 over 1,154 looks (0.47 a look); 278 name no object, 258 are a note alone (mean 334 characters, mostly pose and heading the loop already records) | measured |
| Re-sightings of known things that caused no change event | 82% (191 of 232 calls) | measured |
| Those re-sightings inside the look's cones | 205 of 245 in the stores (84%), so `still` would have covered most of them | checked |
| What an unbounded cone holds | mean 2.4 things a look, at most 20; distance p50 3.3 m, p90 10.2 m, largest 73 m; 85% within 8 m | checked |
| Re-sighted things, distance from the robot | p50 2.3 m, p90 10.0 m, largest 17 m | checked |
| Dropping all 197 unchanged re-sightings, against the full run | of 139 things, 15.8% move over 0.45 m and 10.1% over 1 m | checked |
| Keeping only the 55 seen at under 0.7x the closest range so far | 6.5% move over 0.45 m and 4.3% over 1 m | checked |
| Calls left under "no change, no call" | 148 (one per 7.8 looks); 49% within 2 frames of the one before | checked |
| Position forms in `seen` | 358 relative to the robot, 44 x/y, 3 none | checked |
| Longest case in world time | 6,518 s (1.8 h); a movable thing needs 4.12 h to fall below `P_SURE`, so decay cannot show on this benchmark | checked |
| Recorded role's fixed texts | 7,057 characters, exactly its ceiling (`contract.py:298` still says 6,851: stale) | measured |

The position rows compare two derivations with each other, not with truth. `gold.jsonl` holds per-question offsets, and handles do not map onto its
entities without a matching step that would add its own error.

## 2. A: the summary holds no facts

### 2.1 The core text (proposal)

The recorded role's first two paragraphs become (the third is unchanged):

> loci is your long-term memory of what your robot senses: every look is kept with its time and pose. Your context may be summarized or cut; loci
> outlasts it, so a summary needs only your goal, plan, open questions and "recall brief=true first" (places and handles are one call away). When your
> context begins with a summary, or before you answer about anything out of view, call recall or view first.
>
> remember only what differs from memory: the look's label, then new things (kind, where ahead/left/up of the robot with sigma_m, size) and, by handle,
> what moved or changed or is now seen far closer; unchanged things need nothing. A look with nothing new needs no call; still says a stretch matched.
> free: which way is clear; not_seen: what you looked for and did not find; note: your goal, plan and open questions when they change, not what you see.

The quoted line "recall brief=true first" is there because today's instruction reaches the agent too rarely: 3 of 117 resets were followed by a brief.
A summary is the one text an agent always reads at the start of a context, so the summary is where that instruction has to travel.

### 2.2 `note` becomes the working state (proposal)

- The field stays. Its text changes to "note: goal, plan, open questions", and old notes stay in the record as they were.
- `brief.NOTE_CHARS` goes from 200 to 600. `BRIEF_MAX` stays at 1,500, and `_fit` already shrinks the lists first.
- The brief quotes the note **written last** (largest `recorded_at`), not the one at the latest world time. A note written while annotating an older look
  is still the agent's current thinking.
- **Added after G1's first case (8 November).** The agent still writes what it sees into notes, so `recall` by `id` lists the notes of the looks that named the thing or had it in view (STORE §12).

### 2.3 What can go wrong

- **The summarizer may ignore it.** It follows a fixed template that asks for detail, and it is not confirmed that it even receives MCP instructions.
  The one hint in its favour is that the last 0893 summary lists loci's tool arguments, including some the agent rarely used, which suggests it sees tool definitions. Loci cannot enforce this, and
  AGENTS.md forbids a hook that adds guidance. §7 tests it first.
- **An agent with fewer facts may re-create things it knows.** §7 counts new handles and duplicate hints.
- **If A fails under Claude Code, the second half still stands.** The note and the brief are what a loop that owns its context would use (item D), with no
  summarizer in the way.

## 3. B: pay per change

### 3.1 No change, no call (proposal)

The text in §2.1 says it. Loci refuses nothing: it does not read a note's words (VISION §2), and the agent judges what matters. `still` gives an agent
that wants to log "I looked, nothing changed" a way to do it in about 30 characters instead of a 334-character diary.

The exception "or is now seen far closer" is deliberate, and the agent judges what "far" means, so it adds no constant. The checked numbers: 28% of the
unchanged re-sightings keep most of the position value.

### 3.2 The call (proposal)

```json
{"look": "k18", "still": {"within_m": 6}}
{"look": "k18", "still": {"within_m": 6, "from": "k12"}}
{"look": "k18", "seen": [{"id": "door-1a2b", "state": "open"}], "still": {"within_m": 6, "from": "k12"}}
```

The third says the door changed and the rest matched. Line for `_REMEMBER_RECORDED_TEXT`:

> still {within_m, from?}: all in view that near, from look \`from\` through this one, matched memory.

Schema, in `REMEMBER` (both roles): `still` is an object with required `within_m` (above 0, at most `MAX_M`) and optional `from` (a look reference, by the
same rule as `look`). `REMEMBER_FIELDS["still"] = Field("again")`: it goes with `look`, and it alone makes a call non-empty.

| Refused | Code, where | Allowed |
| --- | --- | --- |
| `still` with no `look` (default role) | `invalid_field`, `still` | `still` on a call with `look` |
| no `within_m` | the schema's refusal, `still.within_m` | a number above 0 |
| `from` names no look | `unknown_look`, `still.from` | the latest five looks |
| `from` later than `look` | `invalid_field`, `still.from` | a look at or before `look` |
| over `STILL_LOOKS_MAX` (50) looks | `invalid_field`, `still.from` | a later `from` |

### 3.3 The claims (proposal)

One `loci.still` claim per look of the stretch, all in the call's one run: subject `place` (as `loci.looked` over an area is), value `{"within_m": m}`,
`valid_from` that look's time, `look` that look, evidence that look's files. `capture.py` writes them, because it owns the looks. A later `still` on the
same look replaces the earlier one (`claims.standing`; `loci.still` is not `BY_VALUE`), and `forget` withdraws it like any claim.

`within_m` is required because the agent is the only one who knows how far it could see: a wall 3 m away is not in the record. The sensor's `range_m`
still applies when the setup states one, and the smaller of the two wins.

### 3.4 The law (proposal)

Derived in `persistence.py`, in order of world time. A look holds a thing when all of these are true:

- the look has a facing and a sensor (one with no facing is in its own view frame, so nothing else is placed there);
- the thing is not a space, and its dynamics are `fixed` or `movable` (a person or a passing car is where it was last seen only by luck);
- its place just before the look (`Track.place_before`) is in the look's frame and inside a cone cut to `within_m`, by the rule `cones.reaches` uses for an
  unknown height;
- neither the look nor the call names it: no `loci.seen` citing the look (`seen_by_look`), none in the call's run (`Thing.runs`), and no absence at the look's time.

Then `_replay` gets a third event, after sightings (0) and absences (1):

```python
before = out.p                                              # the level the last event left, before this gap's decay
... the existing decay ...
elif rank == 2:                                             # still: the decay since the last event did not happen
    if out.p is not None and out.p >= P_GONE:               # only for what was believed then
        out.p = before
        out.held.append((t, run))                           # the one record of what a still held: state, `still_at` and the reply read it
```

| A `still`... | | Why |
| --- | --- | --- |
| restarts the decay clock at the level of the last sighting or absence | yes | "As remembered" means the time since then did not count |
| raises presence | never | It adds no sighting. A wrong `still` can delay decay, and it can never make a doubtful thing surer than it was |
| revives what was believed gone | never | The `P_GONE` gate, the same line `cones.believed` draws |
| moves `t_seen`, or lengthens the learned persistence time | no | It is not a sighting, and repeating it must not teach loci that things stay |
| changes a position, a doubt, a size, or free space | no | The agent stated none of these |
| advances the state's `checked` | yes | The state in force held at that look (`persistence.states`) |
| makes a thing "checked" for `recall stale`, and drops it from the brief's recheck list | yes | `_stale` reads the later of the sighting and the last hold (`Presence.checked`); recheck reads presence |

Occlusion stays unknown, as it does for every cone in loci. Inside `within_m`, a thing behind a shelf can be held by mistake. The harm is bounded by the
"never raises" row: it keeps the belief it already had a little longer, until a look by name corrects it.

### 3.5 The reply (proposal)

Its own line after the first, as the look note has, nearest things first, `cones.CONE_MAX` names and a count:

```text
Still over 7 looks: chair-1a2b, table-9f2c, shelf-0a1b and 4 more.
Still over 7 looks: nothing remembered in those views.
Still over 1 look: unknown (no pose or no sensor, so memory cannot place those views).
```

The names do two jobs. After a compaction they hand the agent the local handles for about 25 tokens, and they show what the agent just vouched for, so
it can answer with `not_seen`. "Nothing remembered" tells it that what it sees is new. `data.still` holds the names (up to 50), their count and the count of looks with no pose or
sensor. An agent that says `still` straight after a summary cannot know what memory holds, and these names are its check.

### 3.6 Several looks in one call (proposal: only the range)

`still.from` is the whole of it for now. A `look` on each `seen` and `not_seen` item is deferred, because:

- Under "no change, no call", 148 calls remain, one per 7.8 looks, so few are left to merge. If every pair within 2 frames merged and all their thinking
  vanished, the saving would be about 125 tokens a frame; about 60 is likelier.
- 89% of positions are relative to the robot, so each item would be resolved against a pose the agent saw several frames ago.
- The write path would carry a time per item, for every field that has a position.

It reopens if a run under this design shows calls still clustering within 2 frames at more than 0.2 calls a look. The shape is ready when it does: an
optional `look` on the item, a per-row `look` in the draft (`_insert` already reads one), and a `_Things.time` per item.

## 4. Footprint (measured on the patched contract, in memory)

| Role | Now | After | Change |
| --- | --- | --- | --- |
| Recorded | 7,057 (5,970 + 1,087) | 7,465 (6,230 + 1,235) | +408 |
| Default | 11,385 (9,748 + 1,637) | 11,643 (10,006 + 1,637) | +258 |

That is 75 to 180 tokens on the fixed part of each window, depending on the characters-per-token used, against a projected 3,500 saved from the summary.
Both are at their ceilings today, so `RECORDED_FOOTPRINT_MAX` and `FOOTPRINT_MAX` must rise, which `tests/test_contract_roles.py` allows only with a decision
in STORE §12. **This one is Dan's.** Item E (drop `detail` from the agent's role, about 1,270 tokens) would more than pay for it, and is a separate
change. `DEFAULT_ROLE_DIGEST` moves on purpose in the same commit.

## 5. Where it goes

| File | Change |
| --- | --- |
| `claims.py` | the `loci.still` row in `ATTRIBUTES` |
| `contract.py` | the `still` node, its `REMEMBER_FIELDS` row, `STILL_LOOKS_MAX`, both roles' texts, `empty_observation`'s list, the stale 6,851 comment |
| `canonical.py` | nothing yet: `still: true` has no reading without a distance, so the schema refuses it (`invalid_field`, expected an object) |
| `capture.py`, `looks.py` | the rows of a stretch; `Looks.between(first, last)` |
| `memory.py` | `_insert`: a row with its own `look` takes that look's files as evidence |
| `geometry.py`, `cones.py`, `measure.py`, `scene.py` | `reaches` moves down to `geometry`, because `persistence` cannot import `cones` |
| `persistence.py`, `derive.py` | `stills(...)`, rank 2 in `_replay`, `Presence.held`, `states(ident, presence)`; `derive` passes `absences` and `stills` along |
| `questions.py`, `replies.py` | `_stale` reads `Presence.checked`; `still_at` in `thing_dict` |
| `remembered.py` | the `Still over N looks` line and `data.still` |
| `brief.py` | `NOTE_CHARS` 600, the note written last |
| docs | regenerate `docs/reference.md`; the §6 rows into STORE §12; TESTING.md; AGENTS.md's `remember` bullet |

Every module stays well under 500 lines (`contract.py` is the largest here, at 425).

## 6. Decisions, for STORE §12 when built

| Question | Decision | Rule |
| --- | --- | --- |
| What does a `still` do to presence? | Restarts the decay clock from the last event's level, and never raises it. No new constant | Simple |
| Who says how far it reaches? | The agent, `within_m`, required; no default range | Future-proof: any sensor, any setting |
| One claim for a stretch, or one per look? | One per look: `standing`, `as_of`, `forget` and citations work unchanged, and item C can read which looks were reviewed | Simple, future-proof |
| The subject of the claim | `place`, as `loci.looked` over an area | Elegant: the mirror of `not_seen` |
| Mobile and transient things | Never held | Simple: no way to attest them without naming them |
| Several looks in one call | Only `still.from`; `look` per item deferred, with what reopens it (§3.6) | Simple |
| A new field for working state? | No: `note`, re-taught | Simple |
| Which note the brief quotes | The one written last | Future-proof: annotation of old looks |
| Refuse a note that only states a pose? | No: loci does not read a note's words | VISION §2 |
| The fixed footprint rises | Recorded role: Dan, 8 November. Default role (+258): to confirm (STORE §12) | Paid for by a smaller summary, if §7 shows one |

## 7. How to check it

### Free, in this order

1. **Units**, through `tests/beliefs_kit.py`: the restart law with exact numbers; never raises; no restart below `P_GONE`; a thing named at the same look is
   exempt, as is one absent there; mobile and transient are never held; `within_m` cuts the cone, and the smaller of it and `range_m` wins; state `checked`
   advances, the learned persistence time does not; `as_of` before a `still` ignores it; `forget` removes it; a second `still` on a look replaces the
   first; a look with no pose holds nothing. Brief: the note written last, cut at 600.
2. **Contract**: the field rows, every refusal in §3.2, the wire view, the footprint at its new value.
3. **`e2e/test_still.py`** (new; `test_worlds.py` is already 505 lines), a scripted agent against a real `loci serve` over 30 simulated hours:
   - a movable thing under `still` stays at or above `P_SURE`, and the same thing with no `still` falls below it;
   - a thing the agent reports by `not_seen` goes `gone`, whatever `still` said before it;
   - a thing beyond `within_m` is not refreshed;
   - a stretch writes one claim per look in one run, and a bad `from` writes nothing.
4. **Cost**: the stop rule is 100 ms added to a derive at 2,000 stilled looks and 200 things. The prototype took 0.08 s there, and 1.76 s at a full day
   (17,280 x 500, every look stilled), about what today's derive would itself cost at a day's claims, extrapolating its 14 ms for 754 claims. No cache
   unless the rule is broken. Built: +59 to +70 ms at the density the data shows, over the rule in denser scenes (FINDINGS, 8 November; STORE §12).
5. `uv run pytest -q`, then `uv run --group e2e --group dev pytest e2e -q` at the usual worker limit, then `field_bench run smoke`.

### Paid, each step needing Dan's go

**G1: three cases on Haiku 5.5, same settings as 8 November (about an hour).** Cases 0893 (warehouse, the worst summary growth), 0b3d (a home) and 1381 (a
drone), so that a pass does not rest on one kind of robot. Run 0893 first and read its first three summaries before starting the other two, since that alone
answers whether the summarizer obeys.

| Measure | Today | Pass | If it fails |
| --- | --- | --- | --- |
| Summary at a reset (`post_tokens`) | 5,566 | at most 3,000, and the last third at most 1.25x the first | A does not work under this summarizer: keep the note and brief, move to D |
| First loci call after a reset is a brief | 3 of 117 | at least half | The line does not travel: A's premise fails |
| `remember` calls per look | 0.47 | at most 0.2 | The teaching failed |
| Context per frame | 1,528 | at most 1,146 (the existing 1.35x `none` line) | B is not enough |
| Frames per window | 6 | at least 10 | B is not enough |
| `still` used | none | in every case | B's `still` is unmeasured |
| New handles and duplicate hints | today's on these cases | at most 1.2x | Facts left out of the summary are costing identity |
| Lost-evidence score | today's on these cases | not more than 0.05 below it, and `none` still below `loci` | No claim stands, whatever the tokens |

**G1's result (8 November, one run of each case; FINDINGS' log).** It failed every line but new handles. By this table: keep the note and brief and move to D. G2 was not run.

**G2: only if G1 passes.** All 19 dev cases, `loci` and `none`.

Staleness cannot be seen on this benchmark, whose longest case is 1.8 h, so that half of `still`'s value rests on the free test in step 3 until a longer
mission exists.

## 8. What this does not solve

- Frames still arrive at the sensor's rate. Thinking on a plain frame (265 tokens) and the images (about 6 frames a window) remain, and a day is still 17,280
  frames. That is item C.
- **Projection, if the agent obeys:** at a 25k limit, context after a reset goes from 12.6k to about 7.7k, and frames per window from 6 to about 12 (`none` has
  16). Neither has been measured.
