# What the agent is told, where, and when (Opus, 1 Oct 2026)

## 0. Facts this rests on

- **The car-seed1 header+digest tape:**
  - 83 turns, $0.99; the context reached about 102k tokens by photo 40.
  - 40 `claim` and 41 `next_photo` calls, with **no `view` or `query`**. In T1, loci is write-only.
  - A packet is about 3,200 characters of JSON with the pose three times (`metadata`, `already_recorded`, a
    400-character `pose_reading` paragraph). The digest is about 300 characters, the image about 260 tokens.
  - The brief: absolute coordinates, "Progress: none recorded", region-id questions, none of the 40 notes. `find`
    already says "61.9 m, 6° right".
- **Harnesses (the research report):**
  - The system prompt or AGENTS.md/CLAUDE.md and the MCP instructions survive compaction everywhere. Claude Code also
    honours a CLAUDE.md "Compact Instructions" section.
  - Tool descriptions can be deferred behind tool search. Descriptions and instructions are cut at 2,048 characters.
    pi's codemode shows only the instructions' **first line**.
  - User messages are kept nearly verbatim; tool outputs are summarized or dropped.
  - Claude Code and Codex both have a SessionStart `compact` hook.
  - Auto-compaction can be made to fire at 24–40k tokens, mid-turn and without warning.
- **Guidance:** Anthropic's memory tool says "ASSUME INTERRUPTION"; long-running harnesses use a progress file plus a
  get-your-bearings routine. StructMemEval: agents organize memory well only when told how. MemCompiler: memory
  injected once goes stale.

## A. Critique of HANDOFF §2–§4

**I agree with** the census (per-step text works; text sent once fades), one call per question, honest doubt, §4.1's
diagnosis, the generality rules, and grading only the facts a plan cites.

**I push back on these:**

1. **A 12-piece plan before the cheap variables are measured.** T1 runs under a coding system prompt (§2.2: untested).
   No test has compacted, and no agent in the loop has read loci. If a compacted agent never asks, read-side pieces
   (`between`, path legs, areas) earn nothing. Measure pull and push first.
2. **Record fields are the wrong first lever.**
   - The note is written on nearly every photo (13,373 times), and agents write what the header asks. "note: what
     matters here; next: your next step" changes no schema.
   - Each new field costs output tokens every photo, adds a way to refuse the whole record, and adds documentation.
   - `area` duplicates what notes say. A 0–1 `interest` per thing asks for calibration agents lack.

   Make the resume show the notes first. One risk: `find` searches photo notes (`retrieval.search_text`), so "next:
   find the blue car" matches every thing in that photo.
3. **The brief is the right place but the wrong content.** It was written for a coding session's start. A compacted
   robot needs, in about 200 plain tokens: its last plan; where it is relative to its start; where the things it cares
   about are relative to *it*; what changed and what is open. All of that exists today (`from_camera`/`side`,
   `velocity`, `looked_since`, `changes`, the digest's words, notes), with no need to wait for §4.2's other items.
4. **Fix the surface's order and words, not its size.** The MCP instructions' first line is the one loci-owned text
   that reaches the model in every harness after compaction. Today it says nothing about resetting. Both instruction
   texts (1,944 and 1,985 characters) sit just under the cut, so any addition must replace something. `query` lists its
   29 ops plumbing first; lead with the six mission questions instead.
5. **§4.3:** the `note` arm is "its own summary", and there is no notes-file baseline (VISION §8). Chatter carrying
   facts as operator messages tests nothing, because user messages survive compaction; facts must arrive in packets.
   Cheap auto-compaction replaces the chatter trigger.
6. **§3:** re-observing rather than revising is right for an append-only memory. The post-compaction risk is
   fragmentation (lost handles rewritten as `new`) and word drift; the resume and the digest's `here:` handles address
   both. Put nothing more into recheck wording yet.
7. **Missing from HANDOFF:** the packet bloat; the untested SessionStart recipe in docs/session-hook.md; and that a
   one-shot resume goes stale, so the per-step digest must give directions too.

## B. Interventions, ranked

**Prompt and document only:**

1. **The rule in the MCP instructions' first line** (D-v). It reaches the model in Claude Code (even with deferred
   tools), Codex and pi codemode, after every compaction. Costs 0 a step. Arm: part of `rule`.
2. **A robot system prompt** (D-i) replacing the coding prompt, via `--system-prompt` or AGENTS.md/CLAUDE.md. It is
   deployer-owned and survives everywhere. "Assume interruption" plus a concrete trigger ("a conversation that begins
   with a summary") pre-empts "as if the break never happened". About 400 cached tokens; it removes about 6k
   coding-prompt tokens a turn (about 18% of cache reads). Used in every arm, with the loci paragraphs only in loci arms.
3. **Header v2** (D-ii). Per-step text is the only proven write lever (ranges 19% → 83–90%). Costs +15 input and
   +20–40 output tokens a step. Arm: `header=v2`.
4. **Robot-shaped compaction instructions** (D-iv), in CLAUDE.md "Compact Instructions" or pi's `/compact` (Codex's
   server path ignores `compact_prompt`). In-context judgement survives only in the summary, and the default summary
   keeps files and code. Costs 0 a step. Arm: `compact=robot`.
5. **The pushed resume:** bearings from the SessionStart `compact` hook, or, in another host, in the first packet after
   a `compact_boundary`. It needs no compliance, but it is one-shot, so it complements items 1 and 3 rather than
   replacing them. About 250 tokens per compaction. Arm: `push=hook`.

**Every arm: lean packets** (photo id, time, one pose line, header, digest, receipt). That saves about 700 tokens of
context growth a photo (30–40% of a tape's cost).

**Minimal product changes:**

6. **The brief's text becomes bearings** (D-iii). Plain words, directions from the robot, the last notes verbatim.
   Things are ranked by declared interest, then by handles or words in the last notes, then movers, then nearest. The
   cursor moves into `data`. This replaces a view rather than adding a 14th (`continuity.py` is 171 lines).
7. **The digest's `elsewhere:` items gain a side word** ("blue-car-eb1f moving, 6 s ago, 22 m ahead-left"). This is
   the per-step grounding that a one-shot resume cannot give. About +2 tokens an item.
8. **Only if note-word ranking misfires:** one optional `focus` record field (handles or words, latest wins), compiled
   to `loci.interest`.

**Do not build yet:** `area`, `name`, `progress` and `goal` fields; `absent` with a range; the confidence and settle
lines; `camera_path` legs; the 3D `between`; "not looked"; the interest-rule unification; pins.

**Never build:** a separate resume tool, or bearings in every packet.

## C. The first screening experiment (6 arms)

**Fixed for every arm:** the robot system prompt, lean packets, the same photos; Sonnet 5.5 medium, after a 2-package
Haiku pilot (about $5). Auto-compaction is set to fire about twice per 40-photo tape, and the driver logs where.

**Checkpoints** are fixed photos, so arms pair: for the car, where the target has been out of view for 2 or more photos
(from `visibility.jsonl`), and photo 40; at home, where the robot is more than 3 m from things it recorded. A
checkpoint counts only if a compaction fired since the previous one; forced `/compact` is the fallback.

| Arm | Memory | Re-grounding | Hypothesis |
|---|---|---|---|
| 1 `context` | photos and context | none | the floor |
| 2 `notes` | an append/read `notes` tool (about 40 lines) | none | does a scratchpad suffice? |
| 3 `loci` | loci writes, header v2, digest | none | does a compacted agent read loci unprompted? |
| 4 `loci+rule` | as arm 3 | D-v, the system prompt rule, the header cue | does a durable rule make it pull? |
| 5 `loci+rule+push` | as arm 4 | plus the hook's bearings | does a push add beyond the rule? |
| 6 `context+summary` | as arm 1, with D-iv in CLAUDE.md (keeping positions and times) | none | is a good summary enough at this length? |

**Questions.** At each checkpoint, three questions in a fork (`--resume --fork-session`), answered in
`mission_score.ANSWER_SCHEMA`.
- car: the target's place relative to you and its age (`last_seen`, `ground_distance_now`, side); your distance and
  direction from your start; `looked_back`;
- home: your distance from a thing recorded before the compaction; your distance from your start; the count.

**Measures:**
1. MRA or accuracy, coverage and confidently wrong, paired by package × checkpoint × question.
2. Re-grounding: whether and how the agent read loci before its first post-compaction record, and the tokens spent.
3. Writes across the boundary: fragmentation (truth objects rewritten as `new`), labels per object, the share with a
   range, and the share of notes with `next:`.
4. Compactions, tokens, calls and seconds.

**Decision rules:**
- If arm 4 pulls at least 90% of the time and is within 0.03 of arm 5, ship the rule and make the hook optional.
- If arm 6 is within 0.03 of arm 5, loci's value at 40 photos is unproven: run longer before building more.
- If arm 3 equals arm 2, the loop texts are broken, not the store.

**Cost:** about $0.5 a tape; 16 packages (10 car, 6 home) × 6 arms plus about 860 forks is **about $60–70**, about
1.5 h with 4 workers.

## D. Drafts

### (i) The system prompt (about 270 words)

> You are the mind of a robot: {body}. You see through its camera, one photo per step. Your mission: {mission}
>
> You have two memories. Your context is short-term: assume it will be summarized without warning, at any time, and
> details lost. loci is your long-term memory of what is where and how it changes: it keeps every photo and everything
> you record, and survives every reset. Anything you will need later must be in loci.
>
> Each photo:
> 1. Look. Decide what matters to the mission; ignore the rest.
> 2. Write one record for the photo (in the call that acknowledges it). For each thing that matters: ref (its handle if
>    you have seen it before, else "new"), kind (reuse a word already in use), box, range_m and range_sigma_m (your
>    best guess and its doubt; guess rather than omit).
> 3. In the record's note, say what matters here and why, then "next:" what you will do or watch for next. After a
>    reset, these notes are your plan.
>
> Seeing the same thing again, with a range and the same handle, is how memory gets surer. loci fuses your sightings;
> never copy its numbers back as if you saw them.
>
> Get your bearings with view(kind='brief') before anything else:
> - when the conversation begins with a summary of earlier work: your context was reset, the summary is lossy and its
>   places and times are stale (calling brief is not a recap; it is how you resume);
> - whenever you are unsure where you are, where your target is, or what to do next.
>
> It gives your last notes, where you are and have been, where the things you noted are from you now, what changed
> and what is open. Trust it over your summary for places and times. Then ask one question per call:
> find (where is X), at (still there?), velocity (how fast, which way), changes (what changed), camera_path (where
> have I been).
>
> loci's numbers carry doubt: report it. "Unknown" is a valid answer; say what would settle it.

### (ii) The per-step header (about 55 tokens after the mission line)

> Mission: {mission}
> Each thing that matters: ref (its handle, else "new"), kind (a word in use), box, range_m, range_sigma_m{, on:"ground"
> if on it}. note: what matters here; next: your next step. Unsure where things are? view(kind='brief').

### (iii) Bearings: a drone that scouts for a person, then follows him (about 230 tokens)

```
BEARINGS at photo 212, 14:22:05. From loci; where your summary disagrees, trust this.
Mission: find the man in the red jacket, then follow him.
Your last notes:
  photo 211, 5 s ago: "following him east on the canal path. next: keep him in view past the footbridge"
  photo 196, 1 min ago: "lost him behind the boathouse; he was walking east"
You: 1.9 km in 22 min, heading east; your start is 640 m behind you, to the left.
What your notes name, by mission:
  red-jacket-man-3c1f: last seen 41 s ago (photo 207), 85 m ahead-left ±12 m, walking east 1.3 m/s ±0.4.
    Not seen in the 4 photos since; 2 of them looked where he was.
  footbridge-a1: 25 m behind you ±4 m.   boathouse-7e: 210 m behind-right ±15 m.
Changed since photo 196: van-91 new, parked 40 m ahead ±6 m (photo 211).
Open: man-9d2e (photo 150) same as red-jacket-man-3c1f? p 0.5. Look at both: view(kind='photo', photos=[...]).
Words in use: bench 9, man 6, woman 4, bicycle 3, van 2, footbridge 1.
Ask: find('word') · at('handle') · velocity('handle') · changes(since='photo-196') · camera_path
```

All from data loci has today; only the format and the note-word ranking are new.

### (iv) Compaction instructions (CLAUDE.md "Compact Instructions", `/compact`, pi)

> This summary is all a robot agent will keep of its conversation. Its long-term memory (loci) holds photos, places
> and times, so do not copy positions, distances, poses or claim IDs: they go stale. In under 300 words keep:
> 1. The mission and every operator instruction, verbatim, with when each arrived.
> 2. The plan: phase, target (its handle and how to recognize it), what I was doing, my next step.
> 3. The things that matter, by handle, one line each: what it is and why it matters.
> 4. The kind words I have been using.
> 5. What I meant to check or settle.
> 6. The last photo ID I processed, and whether its record was written.
>
> End with: "Before your next record, call view(kind='brief'), and trust it over this summary for where things are."

### (v) The first line of loci's MCP instructions

> loci is your long-term memory and outlasts your context, which may be reset at any time: after a summary of earlier
> work, or whenever unsure, call view(kind='brief') first; write one record per photo, with ranges, handles and a note
> ending "next: …".

## E. Product changes: before the experiment, and after evidence

**Eval layer (no change to the record or the verbs):**
1. `harness.py`: `--system-prompt <file>`, the auto-compaction setting, a stream-json driver, session persistence for
   forks, and per arm the SessionStart hook or a CLAUDE.md.
2. Lean packets in `mapping_feed`.
3. A `notes` server and a no-loci photo server.
4. Checkpoints from `visibility.jsonl`; forks graded by `mission_score`.

**loci:** the brief re-rendered as bearings (text only, under 250 tokens); the digest's side word; D-v as the
instructions' first line, cutting elsewhere to stay under 2,048 characters; `query`'s description reordered; HANDOFF's
two small text fixes.

**After evidence:** B's "do not build yet" list. Nothing adds an attribute, verb or environment word.
