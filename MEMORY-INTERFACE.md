# The memory interface: loci for an agent that controls a robot, through compaction, on Claude Code and Codex alike

Status: **§9 steps 1-6 built, free, 15 October 2026.** FINDINGS has the build and its free checks, and STORE §12 its
decisions. §8's host checks passed on both hosts (15 October). The paid arms ran three times each on `compact10` (FINDINGS,
15 October, three replicates, then free writes checked):
- **Tokens:** 1.41x (A), 1.28x (B), 1.17x (C) against sol alone.
- **The fixed memory set,** pooled over two compaction slices (64 questions):
  - B is not worse than A, +0.056 [-0.073, +0.185]: the gate is met.
  - C equals A (+0.008) and is B -0.048 within noise.
- **Uncompacted:** C is at or above B on two of three maps.
- **Adopted (STORE §12, 15 October):** `spec.py` writes C by default; B is the fallback where a loop cannot carry a
  record; A is kept only to reproduce earlier runs.
- **Retired (17 October):** C is the arm; A and B are gone from `spec.py` and `plumbing.py` (docs/arms-tested.md). The
  A, B and C below are the arms as measured.

Settled by STORE's rules, in order: future-proof, simple, elegant. Reviewed once, independently; §12 lists what the review changed.

**Scope.** Claude Code and Codex now, with one interface for both wherever the hosts allow (§5). Other hosts come later:
their facts are kept in §2, and nothing here closes them off.

It builds on:
- [AGENT-INTERFACE.md](AGENT-INTERFACE.md) (27 September: situated observations, egocentric answers, design for the
  hosts);
- [FIELD-MISSIONS.md](FIELD-MISSIONS.md) §7 (the bearings).

The three layers and the five verbs stay as they are. Labels as elsewhere:
- **measured:** FINDINGS;
- **checked:** host documentation or source, cited;
- **projection:** arithmetic on measurements, not yet run.

---

## 0. The short answer

An agent on a long mission forgets on a schedule it does not control. Its host compacts the conversation when it
fills, keeps a few texts and summarizes the rest. loci must be usable from the texts that survive, at the lowest cost a
request, on any host.

1. **One durable core of about 490 tokens.** loci owns it, and on both hosts it is the MCP server instructions, which
   both send on every request, through compaction. Its first line stands alone, carrying three triggers:
   - orient after a summary;
   - record what the mission needs;
   - ask before answering about what is not in view.

   The rest carries the record's form and the guardrails the evidence earned:
   - look-alikes are different things;
   - never copy loci's numbers into a record;
   - loci for where and when, your eyes for what is in view and for free space;
   - an aid, not a gate.
2. **Every other instruction arrives with the reply that needs it.** A receipt names the handles and what loci joined;
   a miss shows the words in use; a refusal shows the form; an unknown says what would settle it. `help` holds the long
   form, and the digest is one call away when the agent is unsure what memory holds in view.
3. **The bearings at every re-entry.** Whoever can see a compaction pushes them. Claude Code and Codex both run a
   `SessionStart` hook after one, and so can a loop that runs the agent. Where nobody can, the core's first rule pulls
   them. loci never guesses that a compaction happened.
4. **Calls are the cost, so a write rides the loop's own call wherever the loop allows it.** Every tool call is a model
   request that re-reads the context, and records were 63% of loci's calls. 92% of records were about the frame just
   served. A loop that carries the record in its step call, and loci's reply in its next message, removes those
   requests (about 1.2-1.3x sol alone's tokens against 1.45x; projection).
5. **The robot's software writes the sensors into loci, never the agent.** One sense port, `loci feed` (JSON lines),
   serves any robot; the same port lets a loop carry records.
6. **Claude Code and Codex get the same interface.** The same:
   - server command;
   - core, sent as the server instructions;
   - tools and replies;
   - `SessionStart` hook file, with the same command;
   - record.

   Only the configuration syntax differs, and a test keeps the two in step (§5). Later hosts differ only in packaging.

What sits in the agent's context at any moment, and who put it there:

```
host's system prompt ............................................ the host
loci core (~490 tokens) .......................................... loci, through the host's durable channel
five tools (~850 tokens terse) ................................... loci (MCP; loaded up front where the host allows)
the mission .................................................... the loop or operator (and in loci, so the bearings carry it)
the summary of what was compacted ............................... the host (opaque; loci never relies on it)
bearings (~250 tokens, after a re-entry) ........................ loci, pushed by a hook or the loop, or pulled
recent turns: frames, receipts, answers ......................... the loop and loci, at the moment each is needed
```

---

## 1. Three parties, one boundary

| | Robot software and its control loop | The agent's host (harness and model) | loci |
| --- | --- | --- | --- |
| Owns | sensors, actuators, fast control; when the agent is woken and what each message carries; the frames' names; a benchmark's arms | perception, identity, what matters, plans, answers; its own context and its compaction | evidence, claims and beliefs; answers with doubt; the core and the bearings, as text |
| Touches loci through | the sense port: frames, poses, the mission. Optionally it carries the agent's records and pushes the bearings | the five verbs (MCP, CLI or Python) | nothing: it is called |
| Never | judges what a frame shows | writes the sensors | calls the loop or the host, detects a compaction, plans or acts |

loci depends on neither. A loop or a host adapter depends on loci's public interface (AGENT-INTERFACE §4.1). The
control loop is the agent's problem, or its integrator's: nervelet, SpatiotemporalBench's `codex_exec`, `field_bench`
or a script. loci makes no assumption about its shape.

It meets a loop in three places only:
- the frames it is fed;
- the records a loop may carry;
- the bearings a loop may push.

For benchmarking it also meets the arms a loop compares (§6).

---

## 2. What the design rests on

**Measured** (FINDINGS, 1-15 October):
- **Each call is a request that re-reads the context.**
  - Candidate 4's excess over sol alone was 70.7M against 48.8M input tokens (10 cases, 50k compaction limit). It
    matches its 726 loci calls times the context each re-read.
  - The calls were 459 records (92% about the frame just served) and about 267 reads:

    | `find` | `measure` | `camera_path` | `digest` | `view:photo` | other |
    | --- | --- | --- | --- | --- | --- |
    | 102 | 70 | 55 | 18 | 11 | 11 |

- **Text is a lever too, but a smaller one.**
  - `--terse` cut loci's fixed text by 53% (tools by 69%) and compactions by a third, and it removed the loss between
    compactions.
  - Total tokens held only because the agent wrote 30% more records under the shorter guide. By the call model, the
    text cut saved about 3.6M.
  - Asking for one record in four moved the rate from 0.31 to 0.27 a frame. Agents follow a stated cadence, a little.
- **A text in Codex's base instructions survives compaction.** Sol kept recording and reading after it.
- **A rule alone re-grounds part of the time.** In T3 (Claude Code, Haiku), `loci-rule` read loci after 43% of losses at
  calibration. Live, it read after 31% of losses and after 17% of the times it was unsure. Under-reading is the measured
  failure, not over-reading.
- **Rules work when they are specific to the decision.**
  - "Record first" applied to a free-space question anchored corridors on a range the agent had just recorded.
  - A specific rule fixed it: answer from the frames, then record (guide v6).
- **In context, loci wins places and loses offsets.**
  - Places: `object_where` +0.17 over eight runs of 8 cases.
  - Remembered offsets: astra's own memory placed them to 0.10 m against loci's 0.21 m.
  - In-view offsets: `ego_now`, about -0.18 for sol. That is the current frame, not memory.
- **Beyond context, loci wins places and task lists.**
  - Candidate 2's lost-in-both means: places +0.564 (12 questions), task lists +0.418 (10).
  - Paired means over the whole families, candidates 3 and 4: `object_where` +0.19 and +0.12, `task_things` +0.22 and
    +0.24.
- **But each shorter guide kept less.**
  - The lost-in-both gain fell over candidates 2 → 3 → 4: +0.46, +0.32, +0.23. That is one run each, within the noise.
  - Candidate 4's `now` column lost -0.094 [-0.150, -0.040].
  - The apartment headline stayed flat.

  A 2k core in place of a 5.7k guide risks the same slide; §8 tests it.
- **Distances in recall suppress the agent's own ranges.** With recall showing distances, Haiku gave a range for 8% of
  home things against 33% without, and merged more. Memory held less.

**Checked: Claude Code** (code.claude.com/docs: mcp, hooks, context-window, skills, plugins; October 2026):
- Server instructions are cut at 4,096 characters, and `CLAUDE_CODE_MAX_MCP_DESCRIPTION_LENGTH` changes the cap. It was
  2,048 in 2.1.283 (AGENT-INTERFACE §0).
- MCP tool schemas are deferred by default: the model sees tool names and server instructions. A tool with
  `_meta["anthropic/alwaysLoad"]: true` loads up front.
- The system prompt survives compaction. This session's MCP server instructions were still in its system prompt after a
  compaction (observed; the docs do not say so).
- `SessionStart` with matcher `compact` runs after a compaction, and its output joins the new context, at most 10,000
  characters.
- The skill listing is not re-injected after a compaction.
- A plugin bundles an MCP server, hooks and skills.
- Results over 25,000 tokens go to a file. Images reach the model.

**Checked: Codex** (openai/codex `codex-rs` at `rust-v0.159.3`, the installed version; learn.chatgpt.com docs):
- **Server instructions:** sent as the MCP namespace description on every request, so they survive compaction
  (`codex-mcp/src/rmcp_client.rs`, `core/src/tools/handlers/mcp.rs`).
  - With tool search, MCP tools stay hidden until searched, and the `tool_search` description lists each server's
    instructions (`core/src/mcp_tool_exposure.rs`).
  - The docs ask that the first 512 characters stand alone.
  - In SpatiotemporalBench's runs, sol called loci's tools with no search first (candidate 4's journals).
- **Hooks are stable**, and `SessionStart` fires with source `compact` after a compaction. Its stdout or
  `additionalContext` becomes developer context (`core/src/session/mod.rs`; 0.114.0 and later).
  - A hook must be trusted (`/hooks`) before it runs. Whether `codex exec` runs an untrusted one is untested.
- **What survives compaction:**
  - Base instructions (`model_instructions_file`) and tool specs prefix every request.
  - AGENTS.md and the skill list are reinjected.
  - User messages are kept newest first, up to 64k tokens, so a long session can lose its first message.
- **`compact_prompt` is ignored on OpenAI providers,** which compact remotely.
- **MCP results** are cut at about 10,000 tokens by default. Images reach the model.

**Checked, for later: pi** (earendil-works/pi, formerly badlogic/pi-mono; `@earendil-works/pi-coding-agent` 1.2.0):
- MCP has been built in since 0.99.0 (29 September 2026): codemode by default, deferred or direct. Only the first line of
  a server's instructions reaches the system prompt.
- AGENTS.md, `SYSTEM.md` and `APPEND_SYSTEM.md` shape the system prompt, which is rebuilt each request.
- Agent Skills are supported.
- TypeScript extensions see `session_compact` and `before_agent_start`.

**Checked, for later: Antigravity** (antigravity.google/docs):
- MCP is supported. Whether it shows server instructions is unknown.
- Rules: `AGENTS.md`, `GEMINI.md` and `.agents/rules/*.md`, the last with `trigger: always_on`.
- Hooks exist (`SessionStart`, `PreToolUse`, `PostToolUse`, ...), but **none runs after a compaction**.
- Skills are supported.

**Checked, for later: skills across hosts.** Codex, pi and Antigravity all read the Agent Skills standard's `.agents/skills/`.
Claude Code reads `.claude/skills/` and drops the listing at compaction.

---

## 3. The mission from the agent's side

If I were the agent flying a drone or driving a vacuum through a mission that outlives my context several times, these
are the moments that matter, and what should meet me at each.

| Moment | What I need | What gives it | Calls |
| --- | --- | --- | --- |
| A session starts, new or resumed | the mission, how much memory holds, where I am, what matters around me, the handles | the bearings: pushed by a hook or the loop, or pulled by the core's first line | 0 if pushed, else 1 |
| A frame arrives | whether anything new, moved or gone is in it | my own eyes; the core's write trigger | 0 when nothing changed |
| I am unsure what memory holds in this view | its handles, so I do not write "new" for a known thing | `view(kind='digest', photo=)` | 1 |
| I record a frame | each thing's handle, what loci joined, a second opinion when loci's geometry disagrees | the receipt | 1, or 0 if the loop carries it |
| A question about now, in view | the frame | my own eyes | 0 |
| A question about the past, out of view, or before a summary | a finished answer from me now, with its doubt and age | one query | 1 |
| A miss | the words memory uses, the closest things | the miss itself | 1 more |
| After a compaction | the same as at the start, plus my own plan | the bearings: my last notes end "next: ..." | 0 or 1 |
| Days later, a new mission in a known place | what memory holds that this mission names | the bearings (how much memory holds), then `find` with the mission's words | 1 or 2 |
| Unsure what an op takes | its signature and an example | `op='help'`, or the refusal's `allowed` and example | 1 |

None of these needs a manual in the context. Each needs:
- a trigger that says when;
- the call's form;
- a reply that carries the next step.

---

## 4. The pieces

### 4.1 The core

The one text that is always present, in full (1,967 characters, about 490 tokens; its first line is 284 characters):

```text
loci is this robot's long-term spatial memory and outlasts this conversation, which may be summarized at any time: after a summary, or when unsure, call view(kind='brief') first; record what your mission needs (claim); ask loci (query) before answering about anything not in view now.
Your sensors write each frame into loci under the name your frames carry (k12); with no feed, add(paths=[...]) it first.
Record a frame when it shows what your mission needs and memory lacks (a new thing, one moved or gone, one that moves by itself, an obstacle near your way); none while nothing changes: claim(photo='k12', record={"things": [...], "absent": [...], "note": "..."}, request_id='k12'). A thing: ref, a handle only when it is the same thing (look-alikes are different things unless you are sure), else "new"; kind, a short noun and what tells it apart ("red mug"); box [u0, v0, u1, v1] pixels; range_m to the near face you see, with range_sigma_m; on: "ground" if it rests on the ground (floor, street, table). absent: kinds this view should show and does not. note: what matters, then "next: <your next step>"; after a summary your notes are your plan. Write your own judgement, never loci's numbers. Unsure what loci holds in view: view(kind='digest', photo='k12').
Ask one call a question: query(op='find', args=['mug']) where and when last seen, how sure, how many, one kind a call; op='at', args=['<handle>'] still there; op='velocity', args=['<handle>']; op='measure', args=['camera', '<handle>'] how far from you (from_camera.nearest is its nearest point); op='changes', kwargs={'near': '<handle>'}; op='camera_path' where you have been; op='help', args=['<op>'] for any other.
loci for where and when things were; your eyes for what is in view now and where the robot can move (loci holds only what was recorded; a range is not free space). loci is an aid, not a gate: when it cannot tell, answer from what you see and remember; unknown only when neither can.
```

**Rules for the core:**
- **At most 2,048 characters,** the smallest cap Claude Code has shown (Codex's is far larger).
- **The first 512 characters stand alone,** as Codex's docs ask. The first line does too, carrying all three triggers
  and the one call that re-orients: a later host may show only that line (pi does).
- **Robot-, host- and mission-agnostic.**
  - "One that moves by itself", not "a person or vehicle".
  - "The ground (floor, street, table)" names any surface the robot declared.
  - No answer formats.
- **It names only what the server offers, with the argument names its schemas use.** It is cut to the offered tools, as
  `memory_guide.text()` cuts the questions guide. A server offers every op and view kind of the tools it offers, so a
  cut by tool is enough. A unit test checks every call form against the input schemas.
- **One text for both hosts:** MCP calls, rendered by `memory_guide.call()` as it renders a call today. A CLI rendering
  from the same source waits for a host without MCP.
- **One owner: `memory_guide.py`.**
  - `loci serve` sends it as the server instructions. It replaces today's seven-step observation-loop text: that text's
    first line carried the same rule (FIELD-MISSIONS §7), and its observation view stays one call away.
  - `loci describe --core [--cli]` prints it for a host that keeps text elsewhere.

**What each line holds:**
1. The rule, in full: what loci is, and when to orient, record and ask.
2. Where frames come from.
3. When and what to record, its form, the look-alike and never-copy guardrails, and where handles come from before a
   record.
4. How to ask, each call with its arguments.
5. Whom to believe for what, and that loci is an aid, not a gate.

**It leaves out, on purpose:**
- **Answer conventions.** They are the mission's (§4.6).
- **The full op list.** It is in `help`.
- **The fine print of a record** (`on` beyond ground, `p_same`, cursors). Receipts and refusals teach it when it
  matters.
- **The forms of a time.** The tool schemas keep them: terse schemas without them drew 4 time refusals in one run, and
  with them none.
- **A cost sentence** ("each call re-reads the whole conversation"). The measured failure is under-reading, and reads
  after a compaction are where loci wins.

### 4.2 The tools

- **The five verbs** (and `process` when on-call tools exist), unchanged.
- **Terse stays opt-in** (STORE §12, 15 October). Every adapter that delivers the core also passes `--terse`. A host
  that gets neither the instructions nor a core (one not researched yet) keeps the long descriptions, which teach.
- **Loaded up front where the host allows it.** Each tool carries `_meta: {"anthropic/alwaysLoad": true}`.
  - Five small schemas cost about 850 tokens terse: less than a tool-search round trip and the failed first call it
    invites.
  - Hosts that do not know the key ignore it.
- **Fixed for the session.** The list never changes to carry state: a change re-sends it, breaks the host's prompt
  cache and starts no turn.

### 4.3 Replies that teach

The rule: **an instruction rides on the reply that needs it, and is not repeated in the context's durable part.**

- **A record's receipt:** handles, loci's joins with their p, kept-apart and implausible joins, the second opinion
  (`recheck`), as today, terse.
- **A miss:** the words in use and the closest things. **A refusal:** code, where, allowed and an example. **An
  unknown:** why, and what would settle it. All as today.
- **Answers are egocentric first:** `from_camera` with `nearest` and the side words, then the world frame, as today.
- **"What is around me": `find(..., near='camera', radius_m=R)`.** These are the keywords `changes` already takes, not
  a new name; `within_m` is already every row's 95% radius.
  - It lists every remembered thing whose nearest point may lie within R of the camera now, in view or not, each row
    marked `inside: yes` or `maybe` as `measure` marks a threshold. The distance is top-down when up is known, as for
    `changes`.
  - An `area` block counts how many were inside (yes, maybe), outside, not measurable, and not placed now, so the
    list is never silently short. Text is optional: with none, every remembered thing is a candidate.
  - With no camera now, nothing is listed: `area` says unknown, with its fix and how many matched.
  - Which of the maybes to count is the agent's call, or the mission's. SpatiotemporalBench's floor-hazard lists
    needed it (+0.6 to +0.7 once the guide spelt out "out of view counts").
- **No predictions** (VISION §6): no future-approach op. `velocity` and the last place are for the agent to reason from.

**Deferred: a cue on the receipt.** The draft added `here`, up to 3 remembered things in or near the view that the
record did not name. The review found three problems:
- It would replace at most the 18 digest calls.
- It arrives after the frame's own record, so it cannot inform that record's `absent`.
- Recall with distances measurably suppresses ranges.

If tested at all, it carries handles, labels and ages only, never distances, and it gets an arm of its own.
`recall.NEAR_M` (3 m) also needs to scale with the robot before any cue serves a drone or an arm.

### 4.4 The bearings

`view(kind='brief')` exists (`bearings.py`, about 250 tokens):
- the mission;
- the agent's last notes, verbatim;
- where it is and has been;
- the things that matter, from the robot now, with handles;
- what changed;
- what is open;
- the words in use;
- the one-call questions.

The mission is evidence in loci, so the bearings carry it even when a host drops the first message (Codex keeps 64k
tokens of user messages, newest first).

One addition, for a mission that outlives several contexts:
- **One memory line:** "Memory: 312 things in 1,204 frames over 3 days." An agent that knows memory holds a lot asks it.

**Built and dropped: ranking by the mission's words.**
- It ranked things whose labels share a word in use with the mission, after the agent's own notes.
- Replayed on candidate 4's 10 cases (`brief_replay.py`), it moved the things the agent later asked about out of the
  brief's top 5, not into it: 16.2% before, 14.4% after, 2 of 111.
- SpatiotemporalBench's missions name places, and its questions ask about other things.
- Ranking by overlap with the operator's words is also loci guessing what matters (VISION §2). The agent ranks with its
  own declared interest, notes and `find`.

The text is a pure function of the record and a cursor. Any loop can compute it off its own thread and push it
(AGENT-INTERFACE §4.1).

### 4.5 The sense port

`loci feed PLACE` reads one JSON message a line on stdin and writes one JSON reply a line, flushed before the next is
read. It generalizes `eval/stbench_feed.py`: 20 ms a message in a running process, against 0.8 s for a new process on
Windows. One feed runs per mission.

| Message | Does | Attributed to |
| --- | --- | --- |
| `{"start": {"camera": {...intrinsics}, "body": "x forward, y left, z up", "frame": "map", "ground": {"height_m": 0.0}, "producer": "sensors", "agent": {"producer": "agent", "model": "gpt-6.1-sol"}}}` | makes or finds the place; declares the camera, the body axes, the map frame and, where the robot has one, the ground; names who the sensors are and which model a carried record comes from | the person who set the robot up |
| `{"mission": {"clock": T, "text": "..."}}` | keeps the mission as evidence, in force from T | the operator |
| `{"frames": [{"name": "k12", "clock": T, "file": "/abs.jpg", "pose": {"position": [...], "rotation": [w, x, y, z], "sigma_m": 0.01}}]}` | 1-8 frames, one run, all or nothing; replies with each photo's evidence id | the sensors |
| `{"record": {"photo": "k12", "record": {...}, "request_id": "..."}}` | a record the loop carried from the agent; replies with its receipt | the agent's model, named at `start` |

- **An error is a reply, not an exit.** A `LociError` (code, where, allowed, example) comes back as that message's JSON
  reply, and the feed reads on; so does any other failure, as a `LociError` naming the message. The old feed exited at
  the first error, which a live loop cannot afford: a run draws 6-7 refusals.
- **An agent is never the robot's software.** A `start` that names the agent's producer with the `loci-` prefix, which
  carries the sensors' built-in trust, is refused.
- **The fields are general.**
  - A drone declares no ground and gives its full rotation.
  - A ground robot declares its floor; an arm declares its table.
  - Depth or detectors add producers, not fields.
- **The bearings have no feed message.** A loop asks `loci view PLACE --kind brief` or `Place.view` once per compaction,
  and a new process there costs nothing that matters.
- **SpatiotemporalBench's feed becomes a translation** of the benchmark's files into these messages.
- **With no feed, the agent `add`s its own frames,** and everything else holds (VISION §3, the floor).

### 4.6 The mission's own text

Answer conventions belong to the mission, not to loci. SpatiotemporalBench's:
- an offset is the nearest point's `ahead_m` and `left_m`;
- "within N m" counts things out of view, and a thing left out costs more than one listed in error;
- corridors are judged from the frames, answered before recording;
- times are given without the zone.

These go in the benchmark's memory arm, after the core, written in loci's terms. In the SpatiotemporalBench guide
(5.7k characters) about 2k is such conventions. The rest is loci's own usage, which the core now carries (projection:
1.9k core plus about 2k conventions).

---

## 5. Claude Code and Codex: one interface

An adapter is packaging: it is never a code path in loci. loci ships the files, and the user installs them. loci never
edits a host's configuration (docs/session-hook.md).

For now there are two hosts, and they get the same interface wherever the hosts allow. Both show a server's
instructions on every request, both run a `SessionStart` hook after a compaction, and both take MCP tools and images.
What a loci agent meets is the same on both:

| Piece | Claude Code | Codex |
| --- | --- | --- |
| The server | `loci serve --terse` over stdio | the same command |
| The core | the server instructions, in the system prompt | the same text, as the server's namespace description on every request |
| Tools | five terse tools; `_meta["anthropic/alwaysLoad"]` loads them up front | the same list; the key is ignored, and in SpatiotemporalBench sol called the tools with no search first |
| Replies, receipts, errors | loci's JSON | the same |
| The bearings at re-entry | the `SessionStart` hook: `loci view --kind brief`, plain text on stdout | the same file and command |
| Records | `claim(photo=, record=)` direct, or carried by a loop | the same |
| The mission's conventions | the loop's or the operator's own prompt | the same text, in the loop's own channel |

**What still differs, and why:**
- **Configuration syntax.**
  - Claude Code takes the server as JSON: a plugin's `.mcp.json`. Codex takes it as TOML: `[mcp_servers.loci]`.
  - The values are the same: command, arguments and environment. A unit test checks that the two files agree.
- **One hook file, two places.** One `hooks.json` serves both: `{"hooks": {"SessionStart": [{"hooks": [{"type":
  "command", "command": "loci view --kind brief"}]}]}}`.
  - It has no matcher, so it fires on startup, resume and compact on both hosts.
  - It holds only `type` and `command`, the fields both document.
  - Claude Code reads it as the plugin's `hooks/hooks.json`; Codex reads it as `.codex/hooks.json`.
- **Trust.** Claude Code runs a plugin's hooks once the plugin is enabled, under `claude -p` too (checked).
  - Codex runs a hook once the user trusts it (`/hooks`), and reads a project's `.codex/hooks.json` only in a project it
    trusts.
  - A loop running `codex exec` passes the same hook as a `-c hooks.SessionStart=...` override, with
    `--dangerously-bypass-hook-trust` (checked: it fires after every compaction). That flag is the one host-specific
    switch, and it is the loop's.
- **`alwaysLoad`** is Claude Code's key, and it works: the tools are listed with their schemas at the start (checked).
  - Codex has no counterpart. With its default tools, the model reaches MCP tools through Codex's JavaScript `exec`
    tool, and spent one call listing them first.
  - SpatiotemporalBench's settings remove that tool, and there sol calls loci's tools directly.

**Two small changes in loci make the files the same:**
- **Defaults from the environment.**
  - The place comes from `LOCI_PLACE`, and the model from `LOCI_MODEL`, when the command does not give them.
  - The server entry and the hook then carry one command with no shell expansion, on Windows and POSIX alike.
  - The launcher sets both variables before it starts the host. A hook inherits the host's environment.
  - Codex passes a server only the variables its entry names, so its entry names these two (to check on the installed
    version).
- **A brief with no place is silent.** `loci view --kind brief` with no `LOCI_PLACE` prints nothing and exits 0: a
  session that is not a mission. A place that is set but missing prints the error, so read failures are surfaced.

**The files** (`addons/hosts/`):
- `claude-code/`, a plugin: `.claude-plugin/plugin.json`, `.mcp.json`, `hooks/hooks.json`;
- `codex/`: a `config.toml` fragment, and the same `hooks.json`;
- for a loop that drives either host (SpatiotemporalBench's `codex_exec`, `field_bench`, nervelet's `agents.claude`):
  the same server command and core, with the mission's conventions in the loop's own prompt.

No skill: Claude Code drops the listing at compaction, and the core already carries what the two hosts need.

**Later hosts** keep the same server and core and differ in packaging only:
- pi shows only the first line of the instructions, and has a `session_compact` extension event;
- Antigravity has always-on rules and no post-compaction hook;
- a stateless mind takes the core and the bearings in every request.

§2 keeps their facts.

---

## 6. The control loop, and benchmarking

What loci asks of a loop. Only the first is needed, and only for a sensor-fed mission:
1. **Write each frame before the agent sees it, and name it in the message.** The name is the join key between what
   the agent saw and what loci holds.
2. **Carry records.** Accept the agent's record in the loop's step call, send it to loci (`record` on the feed, or
   `Place.observe`), and put loci's reply in the next message: the receipt, or the `LociError` verbatim.
   - SpatiotemporalBench's `next_frame` would take an optional `memory` argument in memory arms.
   - T3's `step(action, record?)` already does this.
   - Records about an earlier frame (8%) stay direct calls.
3. **Push the bearings** after a compaction the loop can see. Either the host says so in its event stream, or the input
   tokens it reports for a turn drop sharply from the turn before. This is the loop's choice, and in a benchmark it is
   an arm.

For benchmarking, the loop is the harness. On SpatiotemporalBench C (the core, records carried) is the one memory arm; A and B
were retired on 17 October (docs/arms-tested.md), and the text below names them as they were measured:
- **Arms differ only in the memory lever,** and every other byte of every message is the same.
- **One factor per arm** (FIELD-MISSIONS §3).
- **Compaction is forced at a fixed limit** to test beyond context (`--compact-at`; T3's forced losses).
- **Reports give, per arm,** calls, tokens, compactions, the range share of records, handles per object and refusals,
  beside the mission's grades.

The two loops this project runs:
- **SpatiotemporalBench (Codex):** `--memory SPEC`, `--compact-at`, each frame written before it is served.
- **`field_bench` T3 (Claude Code):** forced losses, records carried in `step`, and the push arm (`loci-push`, retired 17 October;
  the push stays an arm option).

---

## 7. The token budget (projection)

| Per request | Today (candidate 4) | This design, direct | This design, carried |
| --- | --- | --- | --- |
| Fixed text | tools 3.4k + guide 5.7k characters, about 2.3k tokens | tools 3.4k + core 2.0k + conventions about 2k, about 1.9k tokens | the same |
| loci calls on the 10 cases | 726 | about 726 | about 300 (the 267 reads, and the 33 records about an earlier frame) |
| Excess input tokens at a 50k limit | 22M (measured), 1.45x sol alone | about 21M, about 1.43x | 9-16M, about 1.2-1.3x |

**Measured (15 October, three runs of the 10 cases at 50k):** direct (B) 1.28x and carried (C) 1.20x sol alone's input
tokens, against 1.42x for the guide rerun (A).
- The direct design saved far more than projected, because the core's agent wrote half as many records (0.12 against
  0.26 a frame).
- Carrying saved a further 0.39M a case.

The carried row subtracts the 426 carried records' calls from the measured 22M, at one of two per-call costs:
- **15k tokens a call,** the paired evidence: candidates 3 → 4 had about 75 fewer records and spent 1.1M fewer tokens.
  It leaves 16M (1.32x): the rest of the excess is the fixed text and the replies, on every request.
- **30k a call,** the average context at a 50k limit. It leaves 9M (1.19x).

Either way:
- **The direct design saves almost nothing on calls.** What it buys is a smaller fixed text (later compactions) and one
  text for every host.
- **The carried design is where the cost goes,** and it needs a loop that opts in.
- **A host-only deployment pays the direct rate.** That is the price of a memory that outlives the context, until a
  host lets a tool call ride another.

---

## 8. Tests

**Free (no model):**
- **Unit contracts:**
  - The core is at most 2,048 characters, and its first line and first 512 characters each name the brief, `claim`
    and `query`.
  - Every call form in it validates against the offered tools' input schemas.
  - It renders for MCP and for the CLI.
  - Every tool carries `alwaysLoad`, and the tool list is the same across calls.
  - `find(near='camera', radius_m=R)` marks a thing whose interval straddles R as `maybe`.
  - The feed replies to an error and reads on, and a carried record is attributed to the model named at `start`.
  - The bearings rank the mission's words after the notes' things, and only words in use.
  - The arm's fixed text is no longer than candidate 4's.
  - The Claude Code and Codex files name the same command, arguments, environment variables and hook.
  - With `LOCI_PLACE` unset, `loci view --kind brief` prints nothing and exits 0; with it set to a missing place, it
    fails.
- **Replays on the kept SpatiotemporalBench stores and journals:**
  - how many of each case's records a carrying loop would take: about the frame just served, and before the next
    `next_frame`;
  - the bearings' mission ranking against the things the agent later asked about.

**Host checks: done 15 October 2026** (`e2e/bench/hosts/hostcheck.py`; results in docs/session-hook.md and FINDINGS).
Both hosts pass all four, as worded below, with the differences §5 now records:
- Claude Code sends the server instructions as a system message, re-sent after each compaction.
- Codex reaches MCP tools through its `exec` tool, and its hook needs trust or the bypass flag.

One short session per host, with Dan's go-ahead; subscription usage, no arms. These run before any arm.
On each host, with a compaction forced early:
- the server instructions reach every request, before the compaction and after it. Claude Code shows this through
  `OTEL_LOG_RAW_API_BODIES`, Codex through its session log;
- the hook's brief arrives after the compaction, including under `claude -p` and `codex exec`;
- loci's tools are called without a search first;
- the server sees `LOCI_PLACE` and `LOCI_MODEL`.

A check that fails on one host changes that host's row in §5, and only that row.

**Paid (only with Dan's go-ahead, within the Codex quota rules).** Each arm changes one thing. Memory is read on a fixed
question set: the memory questions whose evidence sol alone's compactions removed. The set is the same for every arm,
paired per question.
- **SpatiotemporalBench, sol medium, `--compact-at 50000`** (run on 15 October; C is the arm now, A and B were retired on
  17 October, docs/arms-tested.md): the same 10 cases (`compact10`), plus a second set of 10 to
  reach about 50 fixed questions, or 3 replicates of the 10.
  - **A:** candidate 4's guide and SPEC (`spec.py --arm A`), rerun on this build's code, not the old run. The build
    changed every arm's brief (the memory line), `find`'s help and the tools' `_meta`. Without a rerun, B minus A would
    measure the core together with those changes.
  - **B:** A with the guide's loci usage replaced by the core. The core goes where both hosts get it, the server
    instructions, in place of today's one-line pointer; the base instructions keep the conventions, byte-identical.
    Everything else is the same (terse, the server). The host checks have already shown that the channel reaches every
    request, so the arm tests the text.
  - **C:** B with records carried in `next_frame`.

  What is read:
  - the fixed memory set;
  - the families;
  - calls a frame;
  - input tokens against sol alone;
  - compactions a case;
  - the range share, handles per object and refusals.

  The gates:
  - **B against A:** not worse on the fixed set, with the paired interval's lower bound above -0.1.
  - **C against B:** input tokens lower, paired by case, interval below 0; memory not worse, as for B.
- **Claude Code, `field_bench`, forced losses:**
  - `loci-rule` with the core against today's texts, then `loci-push` (the hook) against `loci-rule`.
  - Quick detects only about 0.2 at 12 pairs, so the core comparison runs `full`, or reports only "not worse by more
    than 0.2".
  - T3's known order applies: `none` and `loci-noread` below `loci-rule`, or no claim stands. (Since 17 October: `none` below
    `loci`; docs/arms-tested.md.)

---

## 9. Build order (each step measured on its own)

1. **The core** in `memory_guide.py`; served as the instructions (`loci serve` without `--instructions`);
   `loci describe --core`; `alwaysLoad`; `LOCI_PLACE` and `LOCI_MODEL` as defaults; a silent brief with no place. Free
   tests. (The CLI rendering waits for a host that has no MCP.)
2. **`find(near=, radius_m=)`** with `inside`. Free tests.
3. **The bearings:** the mission's words and the memory line. Free tests and the replay.
4. **`loci feed` generalized:** `record`; errors as replies; SpatiotemporalBench's feed as a translation. Free plumbing
   on real cases.
5. **The two host adapters, from one set of values:** the Claude Code plugin, and the Codex fragment with the same
   `hooks.json`, plus the test that they agree. Then §8's host checks, one short session each.
6. **SpatiotemporalBench's hook,** on the benchmark's branch: arm B's guide (the core plus the conventions), then
   `next_frame(memory=...)` for arm C. Free plumbing.
7. **The paid arms in §8,** when Dan says go: B before C. (Run on 15 October; A and B retired on 17 October, C is the arm.)

---

## 10. What not to do

- **Detect compaction inside loci.** A gap in an agent's calls does not follow a compaction (sol kept pulling frames
  through one), and a wrong guess pushes 250 tokens at the wrong time.
- **Change tool descriptions mid-session to carry state.**
- **Rely on a skill, a compaction prompt or resource notifications as the durable channel.**
  - Claude Code drops the skill listing.
  - Codex ignores `compact_prompt` on OpenAI providers.
  - Notifications reach no model.
- **Put a mission's answer conventions in the core, or field legends in every reply.**
- **Show loci's distances where the agent should measure.** Recall with distances cut ranges by three quarters.
- **Answer free space, or predict** (VISION §6). Corridors read from loci's things overstate the room.
- **Add verbs, or parse natural-language questions in loci.** Meaning is the agent's.
- **Tell the agent to call less.** Under-reading is the measured failure.

## 11. Open questions

- **Does a 2k core hold memory as well as the 5.7k guide?** The lost-in-both gain fell with each shorter guide (§2):
  arm B answers it.
- **Does carrying records change what agents write,** and do places improve if they write more?
- **Is "loci for where and when; your eyes for what is in view" enough** to recover `ego_now` without losing
  `object_where` in context?
- **Answered by the host checks:**
  - Both run the `SessionStart` hook after a compaction: Claude Code as the plugin, Codex with trust or the bypass flag.
  - Codex passes the server the two variables its entry names.
- **Still open:** can a Codex config expose MCP tools directly, without the `exec` tool, as SpatiotemporalBench's
  settings do?

## 12. What the review changed

An independent review (Opus, read-only, 15 October) of the first draft. Kept, changed or dropped:
- **Guardrails back in the core:** never copy loci's numbers into a record; look-alikes are different things; loci for
  where and when, the eyes for in-view offsets and free space; an aid, not a gate.
- **Two lines dropped.** The draft's "prefer the frames you still have" stretched an offsets result to places, which
  loci wins in context. Its cost sentence pushed against reads.
- **Calls corrected:** `add(paths=)`, `measure` with `['camera', handle]`, and every op with its arguments. The first
  line stands alone.
- **The receipt cue is deferred** (§4.3). The radius filter is renamed to `changes`' existing `near=`/`radius_m=` and
  marks maybes instead of counting them.
- **Terse stays opt-in,** passed by the adapters.
- **The feed:** its `brief` message dropped; `record` kept, attributed through `start`; errors become replies.
- **§2 corrected:** text is a smaller lever, not none; specific rules fixed anchoring; in context loci wins places and
  loses offsets; the lost-in-both slide is stated as the risk.
- **§7's carried estimate is a range,** and the 8% of records about an earlier frame stay calls.
- **§8's gates** read a fixed question set across arms, change one thing per arm, and add replicates.
