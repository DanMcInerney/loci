# Proposed nervelet observation exchange

Handoff for the nervelet repository, corresponding to AGENT-INTERFACE §10 step
6. This is a proposal, not a change to nervelet's public protocol. The current
implementation exercises the mapping adapter and optional mission evaluation
bridge. No sibling repository has been edited.

## Ownership

Nervelet owns capture retention, action scheduling, context resets and when to
wake a model. Loci owns atomic attributed memory writes and pure reads at an
explicit record cursor. A memory commit is not proof that an action executed.

## Exchange

An answer may carry an optional `remember` envelope: observation cursor, stable
request ID and claim drafts. The adapter commits it through `Place.claim_batch`,
then acknowledges the observation. Its next sample carries the clean frame, a
bounded loci observation slice and the previous write's interpretation. Context
and feedback no longer require separate calls from the model.

- A committed memory write replays by request ID even if later interpretation
  or delivery fails. Changed content under that ID fails.
- An action has separate freshness constraints and execution receipts. Replaying
  memory or a packet never repeats an action implicitly.
- An initial delivery needs a durable retry identity or unambiguous outstanding
  packet replay. A context reset reads the brief; it creates no new evidence.
- Perception-first delays association by one observation and needs a terminal
  settlement packet. Filter eligible previous-frame candidates before bounding.

## Wake delivery

Expose bounded observation slices as samples and ranked diffs as events. Both
derive from retained records and explicit cursors. The loop chooses per-frame,
timed, event-only or event-plus-heartbeat policies. A read or MCP resource
notification alone does not acknowledge an event or start a model turn.
Retention continues independently of wake policy.

Preserve sensor rungs: no evaluator truth, unavailable timestamps, poses or
metric estimates enter a lower-rung packet. Run controller/identity ceilings
and fault-injection checks before model comparisons. E0 currently fails, so
this proposal carries no live performance or token-saving claim.
