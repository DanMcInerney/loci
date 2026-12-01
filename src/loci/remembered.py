"""The reply to one `remember`: `Remembered`, what the call wrote, and `remembered`, which words it from the beliefs the call left
(LEDGER-AND-MENTAL-MAP.md §3.1)."""
from __future__ import annotations

import math
from collections.abc import Iterable
from dataclasses import dataclass, replace

from . import cones, replies, stamps
from .contract import LIMIT, LIMIT_MAX
from .derive import Beliefs
from .looks import Look, faces
from .replies import conflict_dict, conflict_text, event_dict, event_phrase, hint_dict, hint_text, iso, num


@dataclass(frozen=True)
class Context:
    """The look note's session state (LMM-PLAN §2.4), derived and never written: the `began` it is for (the record time of the
    latest `loci.context` marker), the things the note has listed since, and whether it has said "unknown" since. A marker newer
    than `began`, from this process or another, starts it again; a restarted server starts empty and lists once more."""
    began: str | None = None
    listed: frozenset[str] = frozenset()
    unknown_said: bool = False

    def since(self, marked: str | None) -> Context:
        """This state for the latest marker `marked`: itself while that is the marker it is for, else started again."""
        return self if self.began == marked else Context(marked)


@dataclass(frozen=True)
class Remembered:
    """What one `remember` call wrote, for its reply (`remembered(beliefs, remembered) -> (text, data)`), built by `Memory` after the
    run is written and the beliefs it leaves are derived.
    `look` is the look the call's annotations cite (its own run for a new look, the cited look for a re-annotation); `run` is the
    call's own run; `time` the look's world time and `recorded_at` the run's record time (stamps text); `files` the files a new
    look holds, as {"name", "evidence"}; `handles` one per seen item in order; `fresh` the handles the call made; `created` the
    things made from names ({"handle", "name", "from"}); `touched` every thing the call said something about; `notes` what loci
    rewrote or left out; `view_frame` set when relative positions stayed in the look's own view frame; `stamped` when the call gave
    no time and loci took the record's clock for it; `unposed` the looks that had a pose with a facing before the call and have
    none after it (a correction through a pose); `recorded` the recorded role's reply (every call annotates a look the loop made, so
    it says "annotates", not "re-annotates", and it names no things in the look's cones); `told` the kinds of note (`kind`) that an
    earlier reply of this session said: the reply's text leaves those out, `data` still holds every note; `context` the look note's
    session state before the call; `still` the looks the call's `still` covers."""
    look: str
    run: str
    time: str
    recorded_at: str
    files: tuple[dict[str, str], ...] = ()
    handles: tuple[str, ...] = ()
    fresh: frozenset[str] = frozenset()
    created: tuple[dict[str, str], ...] = ()
    touched: tuple[str, ...] = ()
    notes: tuple[str, ...] = ()
    view_frame: str | None = None
    reannotation: bool = False
    stamped: bool = False
    unposed: tuple[str, ...] = ()
    recorded: bool = False
    told: frozenset[str] = frozenset()
    context: Context = Context()
    still: tuple[str, ...] = ()


def began(b: Beliefs) -> str | None:
    """When the agent's context last began anew: the largest record time of the `loci.context` claims on `self`, None when none."""
    return max((claim.recorded_at for claim in b.core.ident.self_claims if claim.attribute == "loci.context"), default=None)


def next_context(state: Context, b: Beliefs, data: dict) -> Context:
    """The session state after a reply with `data`: started again when a newer marker is in `b`, then holding what the reply listed."""
    state = state.since(began(b))
    said = data.get("memory_here", {})
    return replace(state, listed=state.listed | {item["id"] for item in said.get("items", ())},
                   unknown_said=state.unknown_said or "unknown" in said)


def _things(b: Beliefs, refs: Iterable[str]) -> set[str]:
    """The canonical handles of the things the references (handles or names) stand for; a reference that is none is left out."""
    return {handle for handle in (b.resolve(ref) for ref in refs) if handle is not None}


def _headline(b: Beliefs, r: Remembered, look: Look | None, changes: list, near: list[tuple[str, float]]) -> str:
    """The first line: the look as a reply calls it (`Looks.called`; the run's id for a setup, which makes no look), the new handles
    with their `seen` index, the changes, the things in the cone. The recorded role's every call annotates a look the loop made, so only
    the default role's says it annotates again. The run's id is in `data`, as `observation`, for a `forget`."""
    called = b.looks.called(look) if look is not None else r.run
    parts = [("Re-annotates " if r.reannotation and not r.recorded else "") + called + "."]
    new = [f"seen[{index}] {handle}" for index, handle in enumerate(r.handles) if handle in r.fresh]
    if new:
        parts.append("New: " + ", ".join(new) + ".")
    parts.extend(event_phrase(b, e) + "." for e in changes[:LIMIT])
    if len(changes) > LIMIT:
        parts.append(f"And {len(changes) - LIMIT} more changes.")
    if near:
        parts.append("In the cone, not mentioned (occlusion unknown): " + ", ".join(handle for handle, _ in near) + ".")
    return " ".join(parts)


def _labelled(b: Beliefs, look_id: str) -> str:
    """A look as `r-... (k12.jpg)`: its id and the names of its files."""
    look = b.looks.look(look_id)
    return look_id if look is None else look.label


def _memory_item(b: Beliefs, handle: str) -> tuple[str, dict]:
    """One thing of the look note as (its words, its data): `mug-1a2b mug "red mug" in sink-4f20, seen 2 d ago`. No place or
    distance: the agent ranges what it sees."""
    thing = b.things[handle]
    item: dict = {"id": handle, "kind": thing.kind}
    if thing.name and thing.name.casefold() != thing.kind.casefold():
        item["name"] = thing.name
    relations = b.core.spaces.relations(handle)
    item.update({kind: relations[kind] for kind in ("in", "on") if kind in relations})
    words = f"{handle} {thing.kind}" + (f' "{item["name"]}"' if "name" in item else "")
    words += "".join(f" {kind} {relations[kind]}" for kind in ("in", "on") if kind in relations)
    if thing.seen:
        age = max(0.0, b.now - thing.seen[-1].t)
        item.update(last_seen=iso(thing.seen[-1].t), age_s=round(age))
        words += f", seen {replies.ago(age)}"
    return words, item


def _memory_here(b: Beliefs, r: Remembered, look: Look | None, inside: list[tuple[str, float]]) -> tuple[str, dict] | None:
    """The look note (LMM-PLAN §2.4): after a context marker, the reply to a new look names believed things in the look's cones
    (`inside`, `cones.held`: nearest first) that no claim has touched since the marker and this session has not listed, up to
    `CONE_MAX` of them and a count of the rest; a look that cannot be placed says so once. None when there is nothing to say."""
    marked = began(b)
    if marked is None or look is None or r.reannotation or r.recorded:
        return None
    state = r.context.since(marked)
    if look.body is None or not look.views:
        if state.unknown_said:
            return None
        return ("Memory here: unknown (this look has no pose or no sensor, so memory cannot place its view).",
                {"unknown": "no pose" if look.body is None else "no sensor"})
    alias = b.core.ident.alias
    touched = {alias[claim.subject] for claim in b.core.claims if claim.recorded_at >= marked and claim.subject in alias}
    fresh = [handle for handle, _ in inside if handle not in touched and handle not in state.listed]
    if not fresh:
        return None
    shown, more = [_memory_item(b, handle) for handle in fresh[:cones.CONE_MAX]], len(fresh) - cones.CONE_MAX
    text = "Memory here, not seen since your context began: " + "; ".join(words for words, _ in shown)
    return text + (f"; and {more} more." if more > 0 else "."), {"items": [item for _, item in shown], "more": max(0, more)}


def _still(b: Beliefs, r: Remembered, look: Look) -> tuple[str, dict]:
    """What the call's `still` held, nearest first, as (its words, its data): the agent gets the handles around it, and can answer with
    `not_seen` for one it did not mean."""
    near = (lambda handle: math.dist(b.box(handle).centre, look.body.position)) if look.body is not None else (lambda handle: 0.0)
    held = sorted((handle for handle, presence in b.core.presence.items() if any(run == r.run for _, run in presence.held)), key=lambda handle: (near(handle), handle))
    more = len(held) - cones.CONE_MAX
    names = ", ".join(held[:cones.CONE_MAX]) + (f" and {more} more" if more > 0 else "")
    blind = sum(1 for stated in map(b.looks.look, r.still) if not faces(stated.body) or not stated.views)
    nothing = "unknown (no pose or no sensor, so memory cannot place those views)" if blind == len(r.still) else "nothing remembered was in view within that range"
    text = f"Still over {len(r.still)} look{'' if len(r.still) == 1 else 's'}: {names or nothing}."
    return text, {"looks": len(r.still), "held": held[:LIMIT_MAX], "count": len(held), "no_view": blind}


def remembered(b: Beliefs, r: Remembered) -> tuple[str, dict]:
    """The reply to a `remember`, as lean as it can be (LEDGER-AND-MENTAL-MAP.md §3.1): one line that names the look, then
    the new handles with their `seen` index, the changes the run caused and up to `CONE_MAX` believed things in the
    look's cones that the call did not mention and the look note does not name (occlusion unknown; none in the recorded role,
    `r.recorded`), and, when the call gave
    no time, the time loci stamped. Then, after a context marker and for a new look, the look note (`_memory_here`; `memory_here` in
    `data`). Then, each on its own line and only when it applies: what a `still` held (`_still`), things made from names, what loci rewrote
    (a kind of rewrite once a session: `replies.unsaid`; `data` holds every one), the looks the call left without a usable
    pose, the view-frame note, hints and open conflicts of what the call touched. A duplicate
    hint is offered once per pair, in the reply of the call that made one of its two things; `brief` and `recall(id=)` keep
    offering it. `b` is judged at the look's own time."""
    look = b.looks.look(r.look)
    touched, fresh = _things(b, r.touched), _things(b, r.fresh)
    changes = [e for e in b.core.events if e.run == r.run and e.kind != "appeared"]
    hints = [h for h in b.hints() if h.a in fresh or h.b in fresh]
    conflicts = [c for c in b.core.conflicts if c.open and c.thing in touched]
    inside = cones.held(b, look) if look is not None and not r.recorded else []
    note = _memory_here(b, r, look, inside)
    still = _still(b, r, look) if r.still else None
    noted = ({item["id"] for item in note[1].get("items", ())} if note else set()) | set(still[1]["held"] if still else ())
    near = [(handle, distance) for handle, distance in inside if handle not in touched and handle not in noted][:cones.CONE_MAX]
    lines = [_headline(b, r, look, changes, near) + (f" Time stamped {iso(stamps.seconds(r.time))}." if r.stamped else "")]
    lines.extend(said[0] for said in (note, still) if said)
    if r.created:
        lines.append("Made from names: " + ", ".join(f'{made["handle"]} for "{made["name"]}"' for made in r.created[:LIMIT]) + ".")
    if said := replies.unsaid(r.notes, r.told):
        lines.append(replies.normalized(said))
    if r.unposed:
        lines.append("Left without a usable pose: " + ", ".join(_labelled(b, look_id) for look_id in r.unposed[:LIMIT])
                     + (f", and {len(r.unposed) - LIMIT} more" if len(r.unposed) > LIMIT else "") + ".")
    if r.view_frame:
        why = "No yaw in pose" if look is not None and look.body is not None else "No pose"
        lines.append(f"{why}: positions kept in view frame {r.view_frame}, compared with nothing else.")
    for label, items in (("Hints", [hint_text(h) for h in hints]), ("Conflicts", [conflict_text(b, c) for c in conflicts])):
        if items:
            lines.append(f"{label}: " + ". ".join(items[:LIMIT]) + "." + (f" And {len(items) - LIMIT} more." if len(items) > LIMIT else ""))
    data = {"observation": r.run, "look": r.look or None, "time": iso(stamps.seconds(r.time)), "recorded_at": r.recorded_at,
            "files": [dict(file) for file in r.files], "handles": list(r.handles), "created": [dict(made) for made in r.created],
            "changes": [event_dict(e) for e in changes[:LIMIT_MAX]], "hints": [hint_dict(h) for h in hints[:LIMIT_MAX]],
            "conflicts": [conflict_dict(c) for c in conflicts[:LIMIT_MAX]],
            "in_cone": [{"id": handle, "distance_m": num(distance)} for handle, distance in near],
            **({"normalized": list(r.notes)} if r.notes else {}), **({"view_frame": r.view_frame} if r.view_frame else {}),
            **({"memory_here": note[1]} if note else {}), **({"still": still[1]} if still else {})}
    return "\n".join(lines), data
