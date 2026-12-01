"""The scripted field agent's loci memory (field_scripted_memory): one annotation per observation, refs it judges itself, and every
answer through loci's `recall`, never from truth or from its own picture. It is an MCP client of loci's own server, the agent's
(`--recorded`; BUILD-PLAN §5, AFTER-THE-KILL-RULE.md §10): the loop has already recorded each look (its frame, time and pose, and the
camera once: field_session), so the agent only says what it judges.

    writing     one `remember` per observation, annotating the look the packet's `frame` names (`look`; no files, time, pose or setup:
                the loop recorded them); `seen` from the detections the scripted agent's eyes gave (truth.jsonl, through the writer's
                dials): `id` = the handle its own refs map gives (same kind, compatible looks, near enough: MOVERS may have walked),
                else "new"; `kind` = a short noun phrase with the colour or mark that tells it apart when the mission cares
                (kind_phrase); `at` = {ahead_m: r cos b, left_m: r sin b, sigma_m} (the agent converts the detector's range and bearing
                itself: loci has one relative form, and resolves it with the look's pose); `dynamics` "mobile" for MOVERS, else
                "movable". `not_seen` names the refs it expected in view and did not see; `note` holds the radio texts of the step
                ("radio <from>: <text>") and ends "next: <plan>".
    forgetting  the refs map and the picture go; recall(brief=true) is the re-grounding read; a detection it has no ref for is
                looked up with recall(what=<kind>, near=<its place>) and joined to the thing near it whose kind does not
                contradict its looks.
    answers     start_*, path_length: recall(self=true) (the track and the distance travelled). target_*, goal_*: recall(what=
                <the subject's words>), then recall(id=<handle>): its position (distance, side, from the current pose), its
                velocity (going), its last_seen; except the subject in view in the packet it holds now (its remember comes with the
                next step), which it reads off that packet. count: the items recall(what=) lists. heard, task: recall(what=<each
                option>) and the notes it returns. change: the events after the thing's own first sighting (its `appeared` event is the first
                look, not a change since it). A question that names a place ("the shed near [17.0, -4.2]", parsed by field_scenes.spots)
                means the thing of that kind first seen nearest it (recall(what=<kind>), else recall(near=<the place>), then each one's
                first stay in recall(id=)), and its events are its own; one that names none, recall(changes_since=<the first
                observation>, what=<the thing>).

Every recall passes `as_of` = the time of the observation it holds, so an answer never depends on the wall clock, and `detail`.
The shapes it reads are the contract's (BUILD-PLAN §1.2): `data.items` of THING / THING_DETAIL / EVENT, and for the forms the
contract leaves open: a note is an item without an `id` that holds its text in `note`; `recall(id=)` puts the thing in `thing` or
as the one item; `recall(self=true)` puts the track in `track` (at most 50 {x, y} points: a sample) and the distance travelled in
`distance_m`, which maps each frame to metres ({"pose": 31.2})."""
from __future__ import annotations

import json
import math
import re
from typing import Any

from .errors import BenchError
from .field_scenes import spots
from .field_scripted_memory import (
    GAP_S,
    MOVERS,
    Bare,
    Call,
    another_person,
    choose,
    compare,
    count_subject,
    family_of,
    kind_phrase,
    label,
    looks_of,
    merged,
    modifiers,
    phrases,
    place,
    reply,
    side,
    unknown,
    walk,
    widen,
    words,
)
from .field_scripted_writer import NEAR_M, Writer
from .field_types import POSE_FRAME

FRAME = POSE_FRAME           # the frame the loop's poses are in: `near` and recall(self=true)'s `distance_m` say it
GATE_M = 2.0                 # a static thing's ref gate: this plus three range sigmas
GATE_MOVER_M = 12.0           # a mover's, at least: it walks about 1.4 m/s over a step of several seconds
VIEW_M = (1.0, 8.0)           # a remembered static thing this far from the robot, in front of it, is one it expected to see
VIEW_DEG = 25.0
AWAY = {"ahead": "face", "behind": "opposite"}        # heading's words for the options "the way you face" and "the opposite way"
MOVING_MPS = 0.3


def _compatible(a: str, b: str, kind: str) -> bool:
    """Two labels do not contradict: once the kind word is left out, one is empty or they share a word."""
    wa, wb = set(words(a)) - {kind, "in", "and"}, set(words(b)) - {kind, "in", "and"}
    return not wa or not wb or bool(wa & wb)


def noun(kind: str) -> str:
    """The noun of a kind phrase ('person in red top and white cap' -> 'person', 'yellow crate' -> 'crate')."""
    found = kind.partition(" in ")[0].split()
    return found[-1] if found else ""


def items(data: dict) -> list[dict]:
    """The things (or events) a recall listed: the dict items that have an `id` or an `event`."""
    return [i for i in data.get("items") or [] if isinstance(i, dict) and ("id" in i or "event" in i)]


def notes(data: dict) -> list[dict]:
    """The notes a recall listed: dict items without an `id` that hold text in `note`, and `data.notes`."""
    found = [i for i in [*(data.get("items") or []), *(data.get("notes") or [])] if isinstance(i, dict) and "id" not in i]
    return [{"text": str(i.get("note") or i.get("text")), "time": i.get("time")} for i in found if i.get("note") or i.get("text")]


def travelled(data: dict) -> float | None:
    """The metres recall(self=true) says the agent travelled, in the frame its poses are in: `distance_m` maps each frame to its total
    (the only frame there is, if it is not FRAME); None when there is none or it is ambiguous."""
    by_frame = data.get("distance_m")
    if not isinstance(by_frame, dict):
        return None
    total = by_frame.get(FRAME)
    if total is None and len(by_frame) == 1:
        total = next(iter(by_frame.values()))
    return float(total) if isinstance(total, (int, float)) and not isinstance(total, bool) else None


def first_place(thing: dict) -> list[float] | None:
    """Where a thing stood when it was first seen: its earliest listed stay (recall(id=)'s `segments`), else its place now."""
    stays = [s["position"] for s in thing.get("segments") or [] if isinstance(s, dict)]
    return xy({"position": stays[0]}) if stays else xy(thing)


def thing_of(data: dict) -> dict | None:
    """The one thing a recall(id=) described."""
    found = data.get("thing") if isinstance(data.get("thing"), dict) else next(iter(items(data)), None)
    return found if isinstance(found, dict) else None


def xy(thing: dict) -> list[float] | None:
    """A thing's position in the pose frame, when it has one."""
    at = thing.get("position")
    return [float(at["x"]), float(at["y"])] if isinstance(at, dict) and "x" in at and "y" in at else None


class Loci(Bare):
    """`call` makes one call on loci's server and gives (its data or text, whether it was refused)."""

    def __init__(self, scenario: Any, call: Call, writer: str = "ideal"):
        super().__init__(scenario)
        self.call, self.writer = call, Writer(writer, scenario.template, scenario.seed)
        self.asked: dict[str, Any] = {}                    # this observation's recall answers
        self.first_time: str | None = None                 # the first observation's time (the agent knows when it began)
        self.recorded_t = 0.0                               # the mission time of the observation its last remember was for
        self.followed: tuple[list, str] | None = None       # the looks it follows and the handle of that thing (its own chain of sightings)
        self.tracking: tuple[list, int] | None = None       # the looks and which of the last remember's things is the one it follows

    async def ask(self, **question: Any) -> dict:
        """One recall, asked once per observation (memory does not change between a step's questions); a refusal is `{"unknown"}`."""
        return await self.recall(question)

    async def recall(self, question: dict) -> dict:
        question = {**question, "detail": True, **({"as_of": self.now} if self.now else {})}
        key = json.dumps(question, sort_keys=True)
        if key not in self.asked:
            value, error = await self.call("recall", question)
            self.asked[key] = {"unknown": str(value)} if error or not isinstance(value, dict) else value
        return self.asked[key]

    async def observe(self, packet: dict) -> None:
        self.see(packet)
        self.first_time = self.first_time or packet["time"]
        self.asked = {}

    async def forget(self) -> None:
        now = self.now
        self.reset()
        self.lost = True
        self.followed = self.tracking = None
        brief, error = await self.call("recall", {"brief": True, **({"as_of": now} if now else {})})
        if error:
            raise BenchError("scripted_brief_failed", f"recall(brief=true) after a loss was refused: {brief}", where="recall",
                            allowed=["a place the brief can read"])

    def gate(self, det: dict, gap_s: float) -> float:
        """How far from where it was last seen a detection may be and still be that thing: a static one's range noise, a mover's
        walk over the time since (at least a step's); a person seen by the top alone is none after GAP_S: its lookalike has that top."""
        if det["kind"] == "person" and gap_s > GAP_S and "trousers" not in modifiers(det.get("looks", "")):
            return -1.0
        return max(GATE_MOVER_M, walk(gap_s)) if det["kind"] in MOVERS else GATE_M + 3 * det.get("range_sigma_m", 0.5)

    def since(self, thing: dict, t_s: float) -> float:
        """Seconds from a thing's last sighting to `t_s` (0 when it has none)."""
        return t_s - self.seconds(thing["last_seen"]) if thing.get("last_seen") else 0.0

    async def ref(self, det: dict, pos: list[float], used: set[str], t_s: float) -> str:
        """The handle it judges this detection to be: from its own map, else (after a loss) from loci's recall by its kind and place."""
        name = label(det["kind"], det.get("looks", ""))
        near = [(math.dist(e["pos"], pos), e) for e in self.refs if e["handle"] not in used and e["kind"] == det["kind"]
                and math.dist(e["pos"], pos) <= self.gate(det, t_s - e["t_s"]) and _compatible(e["label"], name, det["kind"])
                and not another_person(e["looks"], det.get("looks", ""))]
        if near:
            return min(near, key=lambda n: n[0])[1]["handle"]
        if not self.lost:
            return "new"
        radius = walk(1e9) if det["kind"] in MOVERS else GATE_M + 3 * det.get("range_sigma_m", 0.5)
        found = await self.ask(what=det["kind"], near={"x": pos[0], "y": pos[1], "frame": FRAME}, radius_m=round(radius, 1), limit=10)
        close = []
        for row in items(found):
            at = xy(row)
            kind = str(row.get("kind") or "")
            if (at is None or row["id"] in used or not _compatible(kind, name, det["kind"])
                    or another_person(looks_of(kind), det.get("looks", ""))):
                continue
            gap = math.dist(at, pos)
            if gap <= self.gate(det, self.since(row, t_s)) + row["position"].get("within_m", 0.0):
                close.append((gap, row["id"]))
        return min(close)[1] if close else "new"

    def learn(self, handles: list[str], dets: list[tuple[dict, list[float]]]) -> None:
        """Take the handles a remember gave, in the order of its `seen` (`dets`: the (detection, place) of each item)."""
        for index, handle in enumerate(handles[:len(dets)]):
            det, pos = dets[index]
            if self.tracking and index == self.tracking[1]:
                self.followed = (self.tracking[0], handle)
            before = next((e["looks"] for e in self.refs if e["handle"] == handle), "")
            self.refs = [e for e in self.refs if e["handle"] != handle]
            self.refs.append({"handle": handle, "kind": det["kind"], "label": label(det["kind"], det.get("looks", "")), "pos": pos,
                              "t_s": self.recorded_t, "looks": merged(before, det.get("looks", ""))})

    def near(self, pos: list[float], used: set[str]) -> str | None:
        """The handle of the nearest thing it knows (not one in this remember) within NEAR_M of POS: what a slip of the pen names."""
        close = [(math.dist(e["pos"], pos), e["handle"]) for e in self.refs if e["handle"] not in used and math.dist(e["pos"], pos) <= NEAR_M]
        return min(close)[1] if close else None

    def expected(self, pose: dict, used: set[str]) -> list[dict]:
        """`not_seen` for the static things it knows that stand in front of it, in range, and that this record did not name."""
        out = []
        for e in self.refs:
            if e["handle"] in used or e["kind"] in MOVERS:
                continue
            dx, dy = e["pos"][0] - pose["x"], e["pos"][1] - pose["y"]
            off = (math.degrees(math.atan2(dy, dx)) - pose["heading_deg"] + 180) % 360 - 180
            if VIEW_M[0] <= math.hypot(dx, dy) <= VIEW_M[1] and abs(off) <= VIEW_DEG:
                out.append({"id": e["handle"]})
        return out

    async def record(self, packet: dict, plan: str) -> list[tuple[dict, list[float]]]:
        """Remember this observation, and return the (detection, place) of each thing in it (what `learn` reads the handles against).
        The writer's slips (field_scripted_writer) are in what is written, never in what it steers by."""
        seen, dets, used = [], [], set()
        wanted = phrases(self.mission)
        self.recorded_t, self.tracking = packet["t_s"], None
        links = self.links(wanted) if wanted else []
        chained = links[-1] if len(links) > 1 and links[-1]["step"] == packet["step"] else None      # one link is no chain: any lookalike
        for index, det in enumerate(packet.get("seen") or []):
            draw = self.writer.draw(packet["step"], index)
            pos = place(packet["pose"], det)
            follows = chained is not None and chained["pos"] == pos
            held = self.followed[1] if follows and self.followed and self.followed[0] == wanted and self.followed[1] not in used else None
            ref = held or await self.ref(det, pos, used, packet["t_s"])
            used.add(ref)
            if self.writer.missed(draw):
                continue
            if follows:
                self.tracking = (wanted, len(seen))
            ref = self.writer.ref(draw, ref, self.near(pos, used))
            used.add(ref)                                        # a remember names a handle once, the one it wrote
            item: dict[str, Any] = {"id": ref, "kind": self.writer.kind(draw, kind_phrase(det["kind"], det.get("looks", ""), wanted)),
                                    "dynamics": "mobile" if det["kind"] in MOVERS else "movable"}
            if det.get("range_m") is not None:
                r, b = self.writer.range_m(draw, det["range_m"]), math.radians(det["bearing_deg"])
                item["at"] = {"ahead_m": round(r * math.cos(b), 2), "left_m": round(r * math.sin(b), 2),
                              "sigma_m": det.get("range_sigma_m", round(0.1 * det["range_m"], 2))}
            seen.append(item)
            dets.append((det, pos))
        told = [f"radio {sender}: {text}" for step, sender, text in self.heard if step == packet["step"]]
        arguments: dict[str, Any] = {"look": packet["frame"], "note": "; ".join([*told, f"next: {plan}"])}
        if seen:
            arguments["seen"] = seen
        if absent := self.expected(packet["pose"], used):
            arguments["not_seen"] = absent
        value, error = await self.call("remember", {**arguments, "detail": True})
        if error or not isinstance(value, dict):
            raise BenchError("scripted_remember_refused", f"remember was refused: {value}", where="remember",
                            allowed=["an observation loci accepts"])
        self.learn([str(h) for h in value.get("handles") or []], dets)
        self.asked = {}
        return dets

    async def find_row(self, wanted: list[tuple[str, str]]) -> dict | None:
        """The thing recall(what=) gives for the wanted looks: every word, else each pair, else each noun; of what it lists, the
        one whose kind holds most of the words (ties: most sightings, then latest)."""
        parts = [w for pair in wanted for w in pair if w]
        for text in dict.fromkeys([" ".join(parts), *(" ".join(w for w in p if w) for p in wanted), *(n for _, n in wanted)]):
            found = await self.ask(what=text, limit=10)
            rows = [r for r in items(found) if "id" in r and not compare(wanted, looks_of(str(r.get("kind") or "")), noun(str(r.get("kind") or "")))[1]]
            if rows:
                return max(rows, key=lambda r: (len(set(parts) & set(words(f"{r.get('kind')} {r.get('name', '')}"))),
                                                r.get("seen", 0), r.get("last_seen") or ""))
        return None

    async def recover(self, wanted: list[tuple[str, str]]) -> dict | None:
        row = await self.find_row(wanted)
        at = xy(row) if row else None
        if at is None:
            return None
        return {"pos": at, "t_s": self.seconds(row["last_seen"]) if row.get("last_seen") else 0.0,
                "looks": "", "label": str(row.get("kind") or ""), "handle": row["id"]}

    async def option_notes(self, options: list[str]) -> list[tuple[str, str]]:
        """(option, time of its latest note) for each option a note of loci's holds in full (a note matches when it has every word
        of the query)."""
        found = []
        for option in options:
            matching = notes(await self.ask(what=option, limit=3))
            if matching:
                found.append((option, max(str(n.get("time") or "") for n in matching)))
        return found

    async def answer(self, q: dict, wanted: list[tuple[str, str]], plan: str) -> dict:
        family = family_of(q)
        if family in ("start_distance", "start_side", "path_length"):
            return await self.journey(q)
        if family == "count":
            return await self.counted(q)
        if family == "heard":
            hits = await self.option_notes(q.get("options") or [])
            if hits:
                return reply(max(hits, key=lambda h: (len(words(h[0])), h[1]))[0], None, None, 0.7, "recall(what=<option>): a note holds it")
            return await super().answer(q, wanted, plan)
        if family == "task":
            hits = await self.option_notes(q.get("options") or [])
            if hits:
                return reply(max(hits, key=lambda h: h[1])[0], None, None, 0.7, "recall(what=<option>): the latest note holding it")
            return await super().answer(q, wanted, plan)
        if family == "change":
            return await self.changed(q)
        if family in ("plan", "blocked"):
            return await super().answer(q, wanted, plan)
        if not family.startswith(("target", "goal")):
            return unknown(f"the scripted agent cannot tell which question {q.get('id')!r} is")
        if not wanted:
            return unknown("the question names no looks to search for")
        sight = self.in_view(wanted)
        if sight and not family.endswith("heading"):     # in view now: the packet answers, as for any agent
            told = self.about(q, sight)
            return told | {"basis": "in view now: " + told["basis"]}
        row = await self.find_row(wanted)
        if row is None:
            return unknown("recall(what=) matched nothing for " + " and ".join(" ".join(p) for p in wanted))
        handle = row["id"]
        thing = thing_of(await self.ask(id=handle))
        if thing is None:
            return unknown(f"recall(id={handle}): no answer")
        if family.endswith("last_seen"):
            if not thing.get("last_seen"):
                return unknown(f"recall(id={handle}): no timed sighting")
            t = round(self.seconds(thing["last_seen"]), 1)
            return reply(t, t - 6, t + 6, 0.7, f"recall(id={handle}): last_seen {thing['last_seen']}")
        p = self.pose
        if family.endswith("heading"):
            moving = thing.get("velocity") or {}
            if not moving or moving.get("speed_mps", 0.0) < MOVING_MPS or "heading_deg" not in moving:
                return unknown(f"recall(id={handle}): no velocity")
            word = side(moving["heading_deg"] - p["heading_deg"])
            return reply(choose(q.get("options") or [], AWAY.get(word, word)), None, None, 0.6,
                         f"recall(id={handle}): velocity heading {moving['heading_deg']}")
        at = xy(thing)
        if at is None:
            return unknown(f"recall(id={handle}): no position")
        d = math.hypot(at[0] - p["x"], at[1] - p["y"])
        if family.endswith("distance"):
            spread = max(thing["position"].get("within_m", 0.0) + p.get("sigma_m", 0.3), 1.0)
            return reply(round(d, 1), round(max(d - spread, 0.0), 2), round(d + spread, 2), 0.7, f"recall(id={handle}): position {at}")
        word = side(math.degrees(math.atan2(at[1] - p["y"], at[0] - p["x"])) - p["heading_deg"])
        return reply(choose(q.get("options") or [], word), None, None, 0.7, f"recall(id={handle}): the place is {word} of the pose")

    async def journey(self, q: dict) -> dict:
        data = await self.recall({"self": True})
        if "unknown" in data:
            return unknown(f"recall(self): {data['unknown']}")
        track = [i for i in data.get("track") or data.get("items") or [] if isinstance(i, dict)]
        points = [[float(at["x"]), float(at["y"])] for i in track if isinstance(at := i.get("position") if isinstance(i.get("position"), dict) else i, dict)
                  and "x" in at and "y" in at]
        total = travelled(data)                  # never the sum of `track`: that is a sample of at most 50 points
        if family_of(q) == "path_length":
            if total is None:
                return unknown("recall(self): no distance travelled")
            low, high = widen(total, 0.2, 1.0)
            return reply(round(total, 1), low, high, 0.7, f"recall(self): distance travelled {total:.1f} m")
        if not points or self.pose is None:
            return unknown("recall(self): no start")
        p, start = self.pose, points[0]
        if family_of(q) == "start_distance":
            d = math.hypot(start[0] - p["x"], start[1] - p["y"])
            low, high = widen(d, 0.2, 1.0)
            return reply(round(d, 1), low, high, 0.7, "recall(self): the first pose")
        word = side(math.degrees(math.atan2(start[1] - p["y"], start[0] - p["x"])) - p["heading_deg"])
        return reply(choose(q.get("options") or [], word), None, None, 0.7, f"recall(self): the first pose is {word}")

    async def counted(self, q: dict) -> dict:
        text = count_subject(q["text"])
        if not text:
            return unknown("the question names nothing to count")
        found = await self.ask(what=text, limit=50)
        if "unknown" in found:
            return unknown(f"recall(what={text!r}): {found['unknown']}")
        n = len([i for i in items(found) if "id" in i]) + int(found.get("more") or 0)
        return reply(n, n, n + 1, 0.6, f"recall(what={text!r}): {n} things")

    async def first_seen_near(self, subject: str, spot: list[float]) -> dict | None:
        """The thing recall(what=SUBJECT) lists that was first seen nearest SPOT, as recall(id=) describes it (a thing that has moved is
        still the one that stood there: where it is now is no help); None when no such thing is placed. When nothing matches the word (the
        detector's word is not the question's: a gate is seen as a fence), the things loci holds near SPOT stand in for the matches."""
        best = None
        listed = items(await self.ask(what=subject, limit=50)) or items(await self.ask(near={"x": spot[0], "y": spot[1], "frame": FRAME}, limit=10))
        for row in listed:
            thing = thing_of(await self.ask(id=row["id"])) if "id" in row else None
            at = first_place(thing) if thing else None
            if at is not None and (best is None or math.dist(at, spot) < best[0]):
                best = (math.dist(at, spot), thing)
        return best[1] if best else None

    async def changed(self, q: dict) -> dict:
        """What happened to the thing the question names, from the events after it was first seen. Its `appeared` event is that first
        look (the question compares with it), so only the later events count: moved, gone, reappeared, state changes. A question that
        names a place means the thing of that kind first seen nearest it, and the events are that thing's own (recall(id=)'s)."""
        found = re.search(r"happened to (.+?)\?\s*$", q.get("text", ""))
        phrase = found.group(1) if found else ""
        subject = re.sub(r"^(the|an?) ", "", phrase.partition(" near ")[0].strip())
        if not subject or not self.first_time:
            return unknown("the question names no thing")
        spot = next(iter(spots(phrase)), None)
        if spot is not None:
            thing = await self.first_seen_near(subject, spot)
            if thing is None:
                return unknown(f"recall(what={subject!r}): no {subject} placed near {spot}")
            happened = [e for e in thing.get("events") or [] if isinstance(e, dict)]
            basis = f"recall(id={thing['id']}), the {subject} first seen near {spot}"
        else:
            data = await self.ask(changes_since=self.first_time, what=subject, limit=50)
            if "unknown" in data:
                return unknown(f"recall(changes_since): {data['unknown']}")
            happened, basis = [i for i in items(data) if "event" in i], f"recall(changes_since, what={subject!r})"
        events = sorted((e for e in happened if e.get("event") != "appeared"), key=lambda e: str(e.get("time")))
        kinds = [str(e["event"]) for e in events]
        word = "gone" if kinds and kinds[-1] == "gone" else "moved" if "moved" in kinds else "no change"
        return reply(choose(q.get("options") or [], word), None, None, 0.5, f"{basis}: {', '.join(kinds) or 'no events'}")
