"""The `tape` agent of the stage 2 admission (AFTER-THE-KILL-RULE §10.3): frames and notes, no beliefs. It writes what it perceives into a real
`tape` server over MCP (`python -m loci_bench.tape serve`, its `notes` tool; `notes` returns the newest 6,000 characters) and answers from
its notes plus second looks, in at most four calls of at most two looks: the viewer below does what `frames` does (a look by label, a
range of times listed with the first two shown, at most two a call) and gives back exactly that look's perceptions, the sensor file.

**Note-writing policy** (what a careful agent does that knows `notes` reads back 6,000 characters of the newest; `families_notes` has the
format). The agent keeps what it is working with while it walks (its own context: each thing's kind, dynamics, the mean of its estimates
since it last moved, its state, where it is, how many looks over its place missed it), and writes, per look, only what is notable:
- the first look in a place (FIRST); a thing seen for the first time (NEW); a thing now more than the larger of 1 m or three combined
  doubts from the mean of its earlier estimates (MOVED; then its mean starts again); a state that differs (STATE); a thing that three
  looks over its place in a row missed (GONE), and its return (BACK); two idents it judged one thing (SAME). A mobile thing is noted
  once (NEW) and then only in digests, at its latest place. A look with nothing notable earns no note.
- at the end of each pass (`digest="round"`, the comparator) or each day (`digest="day"`, a sensitivity variant), a DIGEST: every place
  visited with the time of its first look, and every thing it knows with its kind, dynamics, mean place and the doubt of the mean, the
  label and time it was last seen, its state, where it is and whether it is gone.
It does not write a note per look (a hundred looks of notes do not read back in 6,000 characters) and it does not copy a look's
numbers it will not need; it reads no truth. It is a diligent scribe: its arithmetic and its parsing of its own notes never slip, so
what it gets wrong, it gets wrong for want of a record it can read back or a look it can afford, not of care. It also knows what a
mission like this asks (where things are, what changed, where it has been, how many): its notes hold exactly that. A live agent that
does not foresee its questions writes less, so this scribe is an upper bound for notes, as the loci agent is for loci.

**Reading** (per family, within four calls): `notes` first, always; then, where the notes do not reach, second looks:
- `distance`, `where_then`: each thing's place at T from the notes' records at or before T (a fixed thing's from any); else the look at
  T (one call) and the looks just before it by label, two a call, until the thing is found or the calls are spent.
- `changes`: the two snapshots of the space (the notes', where they reach back before the time, else the viewed look at that visit);
  `diff_beliefs` of them.
- `stood_in`: the places the notes' FIRST and VISITED lines say were first stood in after T, or never (by construction: the scribe
  writes exactly this).
- `identity`: the distinct things of the kind the notes name, duplicates joined by SAME (by construction: the `same` pairs are in the
  perception the scribe is given).
`read="file"` is the sensitivity variant: the same notes read from the notes file directly, whole (`window=None`) or the newest `window`
characters, instead of through `notes`' 6,000-character window (not a thing `tape` offers: it shows how much of an answer is the window)."""
from __future__ import annotations

import json
import math
import re
import sys
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from families import GONE_LOOKS, MOVE_MIN_M, Question
from families_agents import Belief, Toolbox, diff_beliefs, moment
from families_notes import NOTE_MAX, Notes, Rec, extras, parse, snapshot, stamp, view_recs, where
from families_perception import Feed, Perception
from loci_stdio import Result, Session, connect
from world_run import iso
from worlds import World

VIEW = re.compile(r"^(k\d+) at (\S+): (\{.*\})$", re.MULTILINE)


@dataclass
class Known:
    """What the agent holds while it walks about one thing."""
    kind: str
    dyn: str
    n: int                                   # estimates since it last moved
    total: list[float]                       # their sum
    sigma: float                             # the doubt of one estimate
    state: str | None
    inside: str | None
    label: str
    t: float
    gone: bool = False
    miss: int = 0

    @property
    def mean(self) -> tuple[float, float, float]:
        return (self.total[0] / self.n, self.total[1] / self.n, self.total[2] / self.n)

    @property
    def doubt(self) -> float:
        return self.sigma / math.sqrt(self.n)


class NoteWriter:
    """The events-and-digests policy: what a look earns, and the digest at the end of a pass."""

    def __init__(self, world: World):
        self.world = world
        self.known: dict[str, Known] = {}
        self.visited: dict[str, float] = {}

    def centre(self, place: dict) -> tuple[float, float]:
        return self.world.from_wgs84(place["lat"], place["lon"]) if "lat" in place else (place["x"], place["y"])

    def covered(self, k: Known, p: Perception) -> bool:
        """A look over the place a thing is in: one the agent said it searched (its `not_seen`) that holds the thing."""
        for area in p.not_seen:
            if "in" in area and k.inside == area["in"]:
                return True
            if "near" in area and math.dist(k.mean[:2], self.centre(area["near"])) <= area["radius_m"]:
                return True
        return False

    def look(self, p: Perception) -> str | None:
        lines: list[str] = []
        if p.region not in self.visited:
            self.visited[p.region] = p.t
            lines.append(f"FIRST {p.region}")
        for original, duplicate in p.same:
            lines.append(f"SAME {duplicate} {original}")
            self.known.pop(duplicate, None)
        seen = set()
        for s in (s for s in p.seen if not s.space):
            seen.add(s.ident)
            k = self.known.get(s.ident)
            if k is None:
                self.known[s.ident] = Known(s.kind, s.dynamics or "movable", 1, list(s.xyz), s.sigma, s.state, s.inside, p.label, p.t)
                lines.append(f"NEW {s.ident} {s.kind.replace(' ', '_')} {s.dynamics} {where(s.xyz, s.sigma)}{extras(s.state, s.inside)}")
                continue
            k.miss, k.label, k.t = 0, p.label, p.t
            moved = math.dist(s.xyz[:2], k.mean[:2]) >= max(MOVE_MIN_M, 3 * math.hypot(s.sigma, k.doubt))
            if k.gone or (moved and k.dyn != "mobile"):
                lines.append(f"{'BACK' if k.gone else 'MOVED'} {s.ident} {where(s.xyz, s.sigma)}{extras(None, s.inside)}")
            if k.gone or moved or k.dyn == "mobile":      # a mobile thing is wherever it was last seen: no note, no mean
                k.gone, k.n, k.total, k.sigma, k.inside = False, 1, list(s.xyz), s.sigma, s.inside
            else:
                k.n, k.total, k.sigma = k.n + 1, [a + b for a, b in zip(k.total, s.xyz, strict=True)], s.sigma
            if s.state is not None and k.state is not None and s.state != k.state:
                lines.append(f"STATE {s.ident} {k.state.replace(' ', '_')}>{s.state.replace(' ', '_')}{extras(None, s.inside)}")
            k.state = s.state if s.state is not None else k.state
        for ident, k in self.known.items():
            if ident not in seen and not k.gone and k.dyn != "mobile" and self.covered(k, p):
                k.miss += 1
                if k.miss == GONE_LOOKS:
                    k.gone = True
                    lines.append(f"GONE {ident}{extras(None, k.inside)}")
        return f"{p.label} {stamp(p.t)} {p.region}\n" + "\n".join(lines) if lines else None

    def digest(self, p: Perception) -> list[str]:
        """The state of everything known at the end of a pass, in notes of at most `NOTE_MAX` characters."""
        head = f"DIGEST r{p.round} {p.label} {stamp(p.t)}"
        body = ["VISITED " + " ".join(f"{place}@{stamp(t)}" for place, t in self.visited.items())]
        body += [f"D {ident} {k.kind.replace(' ', '_')} {k.dyn} {where(k.mean, k.doubt)} n{k.n} {k.label} {stamp(k.t)}"
                 f"{extras(k.state, k.inside, k.gone)}" for ident, k in sorted(self.known.items())]
        parts, part, size = [], [], 0
        for line in body:
            if part and size + len(line) + 1 > NOTE_MAX - len(head) - 8:
                parts, part, size = [*parts, part], [], 0
            part, size = [*part, line], size + len(line) + 1
        parts.append(part)
        return [f"{head} {i + 1}/{len(parts)}\n" + "\n".join(lines) for i, lines in enumerate(parts)]


class LookViewer:
    """`frames` for the synthetic world: a look by label (one or two), or the looks in a range of times (listed, up to 40, the first two
    shown), or the latest two. A shown look is exactly its sensor file."""
    LISTED, SHOWN = 40, 2

    def __init__(self, feed: Feed):
        self.looks = {p.label: p for p in feed.perceptions}
        self.ordered = list(feed.perceptions)

    @staticmethod
    def error(code: str, message: str) -> Result:
        return Result(message, None, {"error": code, "message": message, "where": "frames", "allowed": []})

    async def frames(self, args: dict) -> Result:
        extra = sorted(set(args) - {"label", "since", "until"})
        if extra:
            return self.error("unknown_field", f"{extra[0]!r} is not a field of frames")
        if "label" in args:
            labels = args["label"] if isinstance(args["label"], list) else [args["label"]]
            if not 1 <= len(labels) <= self.SHOWN or any(label not in self.looks for label in labels):
                return self.error("unknown_frame", f"no frame among {labels} has been delivered (one or two labels)")
            return Result(self.show([self.looks[label] for label in labels], ""), None, None)
        since = moment(args["since"]) if "since" in args else -math.inf
        until = moment(args["until"]) if "until" in args else math.inf
        inside = [p for p in self.ordered if since <= p.t <= until] if args else self.ordered[-self.SHOWN:]
        if not inside:
            return Result("No frames in that range.", None, None)
        listed = "\n".join(f"- {p.label} at {p.time}" for p in inside[:self.LISTED])
        return Result(f"{len(inside)} frames in that range:\n{listed}\nShown:\n" + self.show(inside[:self.SHOWN], ""), None, None)

    @staticmethod
    def show(looks: list[Perception], lead: str) -> str:
        return lead + "\n".join(f"{p.label} at {p.time}: {json.dumps(p.dump(), separators=(',', ':'))}" for p in looks)


def parse_dumps(text: str) -> list[dict]:
    """The looks a `frames` reply showed, as the dicts of their sensor files."""
    return [json.loads(match.group(3)) for match in VIEW.finditer(text)]


class TapeAgent:
    def __init__(self, feed: Feed, session: Session, place: Path, name: str = "tape", read: str = "tool", digest: str = "round",
                 window: int | None = None):
        self.feed, self.session, self.place, self.name = feed, session, place, name
        self.read, self.digest, self.window = read, digest, window
        self.viewer = LookViewer(feed)
        self.writes = self.written_chars = self.reply_chars = 0      # notes written, their characters, and the characters of the replies

    @classmethod
    @asynccontextmanager
    async def open(cls, feed: Feed, folder: Path, *, name: str = "tape", read: str = "tool", digest: str = "round",
                   window: int | None = None) -> AsyncIterator[TapeAgent]:
        """Serve a fresh `tape` place under `folder`, write the notes of every look into it, and hand back the agent. `digest` is the
        span of a digest, "round" (a pass) or "day"; `read` is "tool" (`notes`, which reads back 6,000 characters) or "file" (the notes
        file read directly, whole, or its newest `window` characters)."""
        place, frames = folder / "place", folder / "frames"
        frames.mkdir(parents=True, exist_ok=True)
        async with connect([sys.executable, "-m", "loci_bench.tape", "serve", str(place), "--frames", str(frames)]) as session:
            agent = cls(feed, session, place, name, read, digest, window)
            await agent.write()
            yield agent

    def ends_span(self, i: int) -> bool:
        """Whether the look `i` ends a digest's span: the last look, or the last of its pass (or its day)."""
        looks, world = self.feed.perceptions, self.feed.frame
        if i + 1 == len(looks):
            return True
        return looks[i + 1].round != looks[i].round if self.digest == "round" else world.day_of(looks[i + 1].t) != world.day_of(looks[i].t)

    async def write(self) -> None:
        writer = NoteWriter(self.feed.frame)
        for i, p in enumerate(self.feed.perceptions):
            notes = [n for n in [writer.look(p)] if n]
            if self.ends_span(i):
                notes += writer.digest(p)
            for note in notes:
                result = await self.session.call("notes", {"text": note})
                if result.error:
                    raise AssertionError(f"notes refused at {p.label}: {result.error}")
                self.writes, self.written_chars, self.reply_chars = self.writes + 1, self.written_chars + len(note), self.reply_chars + len(result.text)

    # -- the tools ---------------------------------------------------------------------------------------------------------
    def toolbox(self) -> Toolbox:
        async def notes(args: dict) -> Result:
            if self.read == "tool":
                return await self.session.call("notes", args)
            blocks = [b for b in (self.place / "notes.txt").read_text(encoding="utf-8").split("\n\n") if b.strip()]
            shown, used = [], 0                       # the newest notes that fit, as `tape` reads them back (no limit when `window` is None)
            for number in range(len(blocks), 0, -1):
                line = f"{number}. {blocks[number - 1]}"
                if shown and self.window is not None and used + len(line) > self.window:
                    break
                shown.append(line)
                used += len(line) + 2
            cut = len(blocks) - len(shown)
            return Result((f"({cut} older notes not shown)\n\n" if cut else "") + "\n\n".join(reversed(shown)) or "No notes yet.", None, None)

        return Toolbox({"notes": notes, "frames": self.viewer.frames},
                       lambda tool, args: (len(args["label"]) if "label" in args else LookViewer.SHOWN) if tool == "frames" else 0)

    async def answer(self, q: Question, tb: Toolbox) -> Any:
        return await getattr(self, q.family)(q, tb)

    async def read_notes(self, tb: Toolbox) -> Notes:
        text = (await tb.call("notes", {})).text
        return Notes([], False, {}, {}) if text.startswith("No notes") else parse(text)

    # -- second looks ------------------------------------------------------------------------------------------------------
    async def look_at(self, tb: Toolbox, t: float) -> dict | None:
        """The look made at exactly `t`, viewed."""
        dumps = parse_dumps((await tb.call("frames", {"since": iso(t), "until": iso(t)})).text)
        return dumps[0] if dumps else None

    async def hunt(self, tb: Toolbox, want: list[str], t: float) -> dict[str, Rec]:
        """Where `want` were at `t` from the look at `t` and the looks just before it (by label, two a call) while calls last."""
        dump = await self.look_at(tb, t)
        if dump is None:
            return {}
        recs, n, back = view_recs(self.feed.frame, dump), int(dump["label"][1:]), 1
        while True:
            found = {r.ident: r for r in sorted(recs, key=lambda r: r.t) if r.ident in want and r.t <= t}
            if len(found) == len(want) or tb.left == 0 or n - back < 0:
                return found
            labels = [f"k{i}" for i in (n - back, n - back - 1) if i >= 0]
            recs += [r for d in parse_dumps((await tb.call("frames", {"label": labels})).text) for r in view_recs(self.feed.frame, d)]
            back += 2

    @staticmethod
    def place_in(notes: Notes, ident: str, t: float) -> tuple[float, float, float] | None:
        """Where the notes put a thing at `t`: the latest record at or before `t`; a fixed thing is where it always was."""
        held = snapshot(notes.recs, t).get(ident)
        if held is not None and held.xyz:
            return held.xyz
        held = snapshot(notes.recs, math.inf).get(ident)
        return held.xyz if held is not None and held.dyn == "fixed" and held.xyz else None

    async def places(self, tb: Toolbox, idents: list[str], time: str) -> dict[str, tuple[float, float, float]] | None:
        t = moment(time)
        notes = await self.read_notes(tb)
        found = {i: self.place_in(notes, i, t) for i in idents}
        missing = [i for i, xyz in found.items() if xyz is None]
        if missing:
            found |= {ident: rec.xyz for ident, rec in (await self.hunt(tb, missing, t)).items()}
        return None if any(xyz is None for xyz in found.values()) else found

    # -- the families ------------------------------------------------------------------------------------------------------
    async def distance(self, q: Question, tb: Toolbox) -> Any:
        found = await self.places(tb, [q.args["a"], q.args["b"]], q.args["time"])
        return None if found is None else {"metres": math.dist(found[q.args["a"]][:2], found[q.args["b"]][:2])}

    async def where_then(self, q: Question, tb: Toolbox) -> Any:
        found = await self.places(tb, [q.args["thing"]], q.args["time"])
        return None if found is None else {"x": found[q.args["thing"]][0], "y": found[q.args["thing"]][1]}

    async def changes(self, q: Question, tb: Toolbox) -> Any:
        space, notes = q.args["space"], await self.read_notes(tb)
        snaps = []
        for time in (q.args["t1"], q.args["t2"]):
            t = moment(time)
            if notes.baseline <= t:                  # the notes reach back before the visit: a snapshot of everything
                snaps.append({i: Belief(h.xyz[:2], h.sigma, h.state, h.present, h.dyn == "fixed") for i, h in snapshot(notes.recs, t).items()
                              if h.inside == space and h.dyn != "mobile" and h.xyz})
                continue
            dump = await self.look_at(tb, t)
            snaps.append({r.ident: Belief(r.xyz[:2], r.sigma, r.state, True, r.dyn == "fixed")
                          for r in (view_recs(self.feed.frame, dump) if dump else []) if r.inside == space and r.dyn != "mobile"})
        return {"events": diff_beliefs(*snaps)}

    async def stood_in(self, q: Question, tb: Toolbox) -> Any:
        notes = await self.read_notes(tb)
        visited = notes.visited()
        if not visited:
            return None
        t = moment(q.args["time"])
        return {"never": [place for place in q.args["places"] if visited.get(place, math.inf) > t]}

    async def identity(self, q: Question, tb: Toolbox) -> Any:
        notes = await self.read_notes(tb)
        joined = {r.ident: r.other for r in notes.recs if r.tag == "SAME"}
        things = {joined.get(r.ident, r.ident) for r in notes.recs if r.tag in ("NEW", "D") and r.kind == q.args["kind"]}
        return {"count": len(things)} if things else None
