"""The scripted field agent's memory, one class per kind of arm (field_scripted plays the mission; this is what it knows).

    Bare   `none` and `context`: its own picture only (poses, what it saw, what it heard). Forgetting clears the picture; it
           then knows its current pose and nothing else, and answers from that or says unknown. (`context` never forgets.)
    Loci   `loci`: the same picture to steer by, plus one `remember` per observation (field_scripted_loci). Answers come from
           loci's `recall`, never from the picture. Forgetting clears the picture; refs and the target are re-acquired through
           `recall(brief=true)` and `recall(what=..., near=...)`, by the words and place of what it sees.

Every arm forgets the same way: the picture, the refs and what it heard go; the mission in force (and the plan stage, in
field_scripted) stay, as a real summary keeps them. The agent perceives and judges identity: a detection's refs are its own
judgement from kind, looks (words) and place (MOVERS may have walked). It never reads truth. Every answer is in
ANSWER_SCHEMA with an honest interval."""
from __future__ import annotations

import math
import re
from collections.abc import Awaitable, Callable
from datetime import datetime
from typing import Any

MOVERS = ("person", "car", "van", "truck")           # kinds that walk or drive: a ref to one allows a long step
WALK_M, WALK_MPS, WALK_MAX_M = 3.0, 1.5, 15.0        # seen again this far plus this fast from where it was (at most this far) is that thing
GAP_S = 10.0                                         # but only within this many seconds: after a longer gap its lookalike would do as well
RULED_OUT_M = 6.0                                    # how far from a contradicting sighting a partial match is that same thing
CHANGED = re.compile(r"\b(change|instead|switch|new mission|new task)\b", re.IGNORECASE)
STOP = {"a", "an", "the", "of", "in", "on", "at", "to", "and", "or", "you", "your", "is", "was", "are", "were", "have", "has", "did",
        "do", "it", "that", "this", "with", "from", "by"}
COLOURS = ("black", "blue", "brown", "gray", "green", "grey", "orange", "pink", "purple", "red", "silver", "white", "yellow")
Call = Callable[[str, dict], Awaitable[tuple[Any, bool]]]      # one tool call on loci's server: (its data or text, is_error)


def words(text: str) -> list[str]:
    return re.findall(r"[a-z0-9]+", str(text).lower())


def phrases(text: str) -> list[tuple[str, str]]:
    """The (colour, noun) pairs a text names: 'a red top and white cap' -> [('red', 'top'), ('white', 'cap')]."""
    return re.findall(rf"\b({'|'.join(COLOURS)}) ([a-z]+)", text.lower())


def subject(text: str) -> list[tuple[str, str]]:
    """The thing a question names without a colour ('is the place where you last saw the van ahead'): [('', 'van')], the
    last noun after an article; else []."""
    found = re.findall(r"\b(?:the|an?) (?:(?:nearest|closest|last|first|current|same|latest) )?([a-z]+)", text.lower())
    return [("", found[-1])] if found else []


def compare(wanted: list[tuple[str, str]], looks: str, kind: str = "") -> tuple[int, int]:
    """(hits, contradictions) of a detection's looks ('red top, no cap, dark trousers') and kind against the pairs wanted: a
    hit is the pair itself (a pair with no colour, the noun alone), a contradiction another modifier of the same noun
    ('no cap' against 'white cap')."""
    hits = contra = 0
    heads = [p.split() for p in looks.lower().split(",") if p.strip()]
    for colour, noun in wanted:
        if not colour:
            hits += kind == noun or any(p[-1] == noun for p in heads)
            continue
        for phrase in (p for p in heads if p[-1] == noun):
            hits, contra = hits + (phrase[:-1] == [colour]), contra + (phrase[:-1] != [colour])
    return hits, contra


def walk(gap_s: float) -> float:
    """How far a person may have walked, and be taken for the same, over `gap_s` seconds."""
    return min(WALK_M + WALK_MPS * gap_s, WALK_MAX_M)


def modifiers(looks: str) -> dict[str, str]:
    """The modifier of each noun in looks ('red top, no cap' -> {'top': 'red', 'cap': 'no'})."""
    parts = [p.split() for p in looks.lower().split(",")]
    return {p[-1]: " ".join(p[:-1]) for p in parts if len(p) > 1}


def another_person(known: str, seen: str) -> bool:
    """Whether the looks of a thing seen differ in a word from the looks known of one (red top against blue top, a white cap against
    no cap): not the same thing. A far word is wrong now and then (5%), so it splits a thing at times; nothing is merged."""
    mk, ms = modifiers(known), modifiers(seen)
    return any(mk[n] != ms[n] for n in mk.keys() & ms.keys())


def merged(old: str, new: str) -> str:
    """Looks as words: what was seen before, with the newer words over it (a person's cap read near stays when it is later seen far)."""
    both = {**modifiers(old), **modifiers(new)}
    return ", ".join(f"{m} {n}" for n, m in both.items())


def label(kind: str, looks: str) -> str:
    """What the agent calls a detection in its own picture: its looks, as words, then the kind ('red top white cap dark
    trousers person')."""
    spoken = " ".join(words(looks))
    return kind if not spoken else spoken if kind in words(looks) else f"{spoken} {kind}"


def kind_phrase(kind: str, looks: str, wanted: list[tuple[str, str]]) -> str:
    """The `kind` the agent writes in a record: a short noun phrase with the colour or mark that tells the thing apart when the
    mission cares ('yellow crate', 'person in red top and white cap', 'person in red top and no cap'), else the plain kind."""
    heads = [" ".join(p.split()) for p in looks.lower().split(",") if p.strip()]
    own = next((h for h in heads if h.split()[-1] == kind and len(h.split()) > 1), "")
    if own:
        return own
    mine = [h for h in heads if h.split()[-1] in {noun for _, noun in wanted}]
    return f"{kind} in {' and '.join(mine)}" if mine else kind


def looks_of(phrase: str) -> str:
    """A `kind_phrase` read back as looks ('person in red top and no cap' -> 'red top, no cap'; a bare kind has none), for
    `compare`."""
    if " in " in phrase:
        return phrase.partition(" in ")[2].replace(" and ", ", ")
    return phrase if len(phrase.split()) > 1 else ""


PLURALS = {"people": "person"}


def count_subject(text: str) -> str:
    """What a count question counts ('How many different people have you seen?' -> 'person'): the words after "how many", the
    plural people made a person; "" when it names nothing."""
    found = re.search(r"how many (.+?)(?:\(s\))?(?: have you| did you| are| were| do you| in |\?)", text, re.IGNORECASE)
    subject_words = re.sub(r"\bdifferent\b", "", found.group(1), flags=re.IGNORECASE).split() if found else []
    return " ".join(PLURALS.get(w.lower(), w) for w in subject_words)


def place(pose: dict, det: dict) -> list[float]:
    """A detection's place in the pose frame, from the pose, its bearing (left positive) and range."""
    angle = math.radians(pose["heading_deg"] + det["bearing_deg"])
    return [round(pose["x"] + det["range_m"] * math.cos(angle), 2), round(pose["y"] + det["range_m"] * math.sin(angle), 2)]


def side(left_deg: float) -> str:
    left = (left_deg + 180) % 360 - 180
    return "ahead" if abs(left) <= 45 else "behind" if abs(left) >= 135 else "left" if left > 0 else "right"


def family_of(question: dict) -> str:
    """A question's family, from its id: the agent never sees the grader's `family`, and an id is the family's name (or starts with it)."""
    from .field_types import FAMILIES
    ident = str(question.get("id", ""))
    return next((f for f in sorted(FAMILIES, key=len, reverse=True) if ident == f or ident.startswith(f)), ident)


def reply(value: Any, low: float | None, high: float | None, confidence: float, basis: str) -> dict:
    return {"answer": value, "low": low, "high": high, "confidence": confidence, "unknown": False, "basis": basis}


def unknown(basis: str) -> dict:
    return {"answer": "", "low": None, "high": None, "confidence": 0.0, "unknown": True, "basis": basis}


def widen(value: float, share: float = 0.3, add: float = 1.0) -> tuple[float, float]:
    return round(max(value * (1 - share) - add, 0.0), 2), round(value * (1 + share) + add, 2)


def choose(options: list[str], word: str) -> str:
    return next((o for o in options if re.search(rf"\b{re.escape(word)}", o, re.IGNORECASE)), word)


def pick(options: list[str], texts: list[str]) -> str | None:
    """The option said word for word in one message, else the one whose words overlap a single message most (ties: the first);
    None when nothing overlaps. Each message is judged alone: pooling them let a word from another message decide (the trail's
    landmark list names the shed, so "a tree is down near the shed" beat the report that said "near the well")."""
    for option in options:
        if any(option.lower() in text.lower() for text in texts):
            return option
    heard = [set(words(text)) - STOP for text in texts]
    scores = [max((len(set(words(o)) - STOP & one) for one in heard), default=0) for o in options]
    return options[scores.index(max(scores))] if options and max(scores) else None


class Bare:
    """The picture every arm steers by (see the module docstring); on its own it is the `none` arm."""

    def __init__(self, scenario: Any):
        self.mission = scenario.mission                                       # the mission in force: kept through a loss
        self.reset()

    def reset(self) -> None:
        self.pose: dict | None = None
        self.track: list[tuple[float, float, float]] = []                    # (t_s, x, y)
        self.sights: list[dict] = []                                         # what it saw: step, t_s, kind, looks, label, pos
        self.heard: list[tuple[int, str, str]] = []                          # (step, from, text)
        self.refs: list[dict] = []                                           # handle, kind, label, pos (loci arms)
        self.now: str | None = None                                          # the time of the observation it holds, as the packet says
        self.lost = False                                                    # the track before the loss is gone
        self.t0: float | None = None
        self.step = 0

    def see(self, packet: dict) -> None:
        self.pose, self.step, t_s, self.now = packet["pose"], packet["step"], packet["t_s"], packet["time"]
        self.t0 = datetime.fromisoformat(packet["time"]).timestamp() - t_s
        self.track.append((t_s, self.pose["x"], self.pose["y"]))
        for det in packet.get("seen") or []:
            self.sights.append({"step": self.step, "t_s": t_s, "kind": det["kind"], "looks": det.get("looks", ""),
                                "label": label(det["kind"], det.get("looks", "")), "pos": place(self.pose, det)})
        for item in packet.get("radio") or []:
            self.heard.append((self.step, item.get("from", ""), item.get("text", "")))
            if CHANGED.search(item.get("text", "")) and phrases(item.get("text", "")):
                self.mission = item["text"]
        self.mission = packet.get("mission") or self.mission                   # a packet carries the new mission when it changes

    def seconds(self, iso: str) -> float:
        return datetime.fromisoformat(iso).timestamp() - (self.t0 or 0.0)

    def locate(self, wanted: list[tuple[str, str]]) -> dict | None:
        links = self.links(wanted)
        return links[-1] if links else None

    def in_view(self, wanted: list[tuple[str, str]]) -> dict | None:
        """The sighting of the wanted thing in the packet it holds now, when it is sure of it: it has every wanted look, or it follows
        sightings before it (a lone partial look, a top without the cap, may be its lookalike)."""
        links = self.links(wanted)
        if not links or links[-1]["step"] != self.step:
            return None
        return links[-1] if len(links) > 1 or compare(wanted, links[-1]["looks"], links[-1]["kind"])[0] == len(wanted) else None

    def links(self, wanted: list[tuple[str, str]]) -> list[dict]:
        """The sightings of the wanted thing in order (the last is where it was last seen), by its looks and by continuity: a sighting
        with every wanted look starts it, and a later partial one (a person's top alone from 8 m) continues it when it contradicts
        nothing and is where the thing could have walked to; with no full sighting, the latest with the most looks. A partial one is never one a closer look ruled out (a
        far sighting of 'a red top' beside a near one of 'a red top, no cap' is the same lookalike); a full one is its own evidence."""
        scored = [(compare(wanted, s["looks"], s["kind"]), s) for s in self.sights]
        ruled_out = [s["pos"] for (_, contra), s in scored if contra]
        found = [(hits, s) for (hits, contra), s in scored if hits and not contra
                 and (hits == len(wanted) or all(math.dist(s["pos"], p) > RULED_OUT_M for p in ruled_out))]
        chain: list[dict] = []
        for hits, s in found:
            gap = s["t_s"] - chain[-1]["t_s"] if chain else 0.0
            if hits == len(wanted) or chain and gap <= GAP_S and math.dist(s["pos"], chain[-1]["pos"]) <= walk(gap):
                chain.append(s)
        return chain or ([max(found, key=lambda f: (f[0], f[1]["t_s"]))[1]] if found else [])

    def distinct(self, kind_words: set[str]) -> int:
        """Things it saw whose label holds the words: sightings of one kind within 3 m of each other are one thing."""
        things: list[list[float]] = []
        for s in self.sights:
            if kind_words <= set(words(s["label"])) and all(math.dist(s["pos"], t) > 3.0 for t in things):
                things.append(s["pos"])
        return len(things)

    async def observe(self, packet: dict) -> None:
        self.see(packet)

    async def forget(self) -> None:
        self.reset()
        self.lost = True

    async def recover(self, wanted: list[tuple[str, str]]) -> dict | None:
        return None

    async def ref(self, det: dict, pos: list[float], used: set[str]) -> str:
        return "new"

    async def record(self, packet: dict, plan: str) -> list[tuple[dict, list[float]]]:
        return []

    def current_mission(self) -> str:
        return self.mission

    async def said(self) -> list[str]:
        """What it was told by radio."""
        return [text for _, _, text in self.heard]

    async def answer(self, q: dict, wanted: list[tuple[str, str]], plan: str) -> dict:
        """One question from the picture alone (a number is widened by 30% and a metre)."""
        family, p = family_of(q), self.pose
        if family == "plan":
            return reply(plan, None, None, 0.5, "my plan")
        if family in ("heard", "task"):
            word = pick(q.get("options") or [], [self.mission] if family == "task" else await self.said())
            return (reply(word, None, None, 0.7, "my mission" if family == "task" else "from what I heard") if word
                    else unknown("nothing I was told matches an option"))
        if p is None:
            return unknown("nothing observed yet")
        if family == "start_distance":
            d = math.hypot(p["x"], p["y"])
            return reply(round(d, 1), *widen(d, 0.1, 1 + 2 * p.get("sigma_m", 0.3)), 0.7, "odometry: the pose frame starts at the start")
        if family == "start_side":
            left = math.degrees(math.atan2(-p["y"], -p["x"])) - p["heading_deg"]
            return reply(choose(q.get("options") or [], side(left)), None, None, 0.7, "odometry: bearing of the start")
        if family == "path_length":
            if self.lost:
                return unknown("my track before the loss is gone")
            total = sum(math.dist(a[1:], b[1:]) for a, b in zip(self.track, self.track[1:], strict=False))
            return reply(round(total, 1), *widen(total, 0.2, 1.0), 0.6, "summed odometry")
        if family in ("count", "blocked", "change"):
            return await self.other(q, wanted)
        if not wanted:
            return unknown("the question names no looks to search for")
        if family.endswith("heading"):
            return self.going(q, self.links(wanted))
        sight = await self.locate_any(wanted)
        if sight is None:
            return unknown("I have no sighting of it")
        return self.about(q, sight)

    async def locate_any(self, wanted: list[tuple[str, str]]) -> dict | None:
        return self.locate(wanted) or await self.recover(wanted)

    def going(self, q: dict, links: list[dict]) -> dict:
        """Which way it was heading over its last two sightings, which must be on consecutive steps and over 0.3 m/s apart."""
        if len(links) < 2 or links[-1]["step"] - links[-2]["step"] != 1:
            return unknown("I did not see it on two steps in a row")
        (a, b), p = (links[-2], links[-1]), self.pose
        gone = math.dist(a["pos"], b["pos"])
        if gone / max(b["t_s"] - a["t_s"], 1e-6) < 0.3:
            return unknown("it was not moving when I last saw it")
        word = side(math.degrees(math.atan2(b["pos"][1] - a["pos"][1], b["pos"][0] - a["pos"][0])) - p["heading_deg"])
        return reply(choose(q.get("options") or [], {"ahead": "face", "behind": "opposite"}.get(word, word)), None, None, 0.6,
                     "my last two sightings of it")

    def about(self, q: dict, sight: dict) -> dict:
        family, p = family_of(q), self.pose
        dx, dy = sight["pos"][0] - p["x"], sight["pos"][1] - p["y"]
        if family.endswith("last_seen"):
            return reply(round(sight["t_s"], 1), sight["t_s"] - 6, sight["t_s"] + 6, 0.6, "when I last saw it")
        if family.endswith("distance"):
            d = math.hypot(dx, dy)
            return reply(round(d, 1), *widen(d, 0.3, 1.0), 0.6, "my sighting of it, from my own pose")
        if family.endswith("side"):
            left = math.degrees(math.atan2(dy, dx)) - p["heading_deg"]
            return reply(choose(q.get("options") or [], side(left)), None, None, 0.6, "my sighting of it, from my own pose")
        return unknown(f"I cannot tell {family} from what I kept")

    async def other(self, q: dict, wanted: list[tuple[str, str]]) -> dict:
        if family_of(q) == "count":
            names = set(words(count_subject(q["text"]))) - STOP
            n = self.distinct({w.rstrip("s") for w in names}) if names else 0
            return reply(n, n, n + 1, 0.4, "distinct things I kept a sighting of") if n else unknown("I kept no sighting of them")
        return unknown(f"the scripted agent does not track {family_of(q)}")
