"""The tape agent's notes: how it words what it perceived, and how it reads its own notes back (one owner of the format).

A note is plain text, a header and one fact a line, with numbers. The agent's words, not a schema loci or `tape` knows:

    k12 12-14T07:10:00 kitchen                      a look (label, time, where the robot stood), then what is notable in it:
    FIRST kitchen                                     the first look in a place
    NEW mug mug movable 3.2 7.4 0.9 s0.17 st=open in=kitchen     a thing seen for the first time: ident, kind, dynamics, place x y z, doubt s
    MOVED mug 2.6 3.5 0.9 s0.18 in=living             a thing now somewhere else (past three combined doubts)
    STATE door-bath open>closed in=-                  a thing in another state
    GONE keys in=hall                                 a thing three looks over its place in a row missed
    BACK keys 10.6 8.0 0.7 s0.20 in=bedroom           a thing seen again after GONE
    SAME chair-1#2 chair-1                            two idents the agent judged to be one thing
    DIGEST r5 k24 12-14T09:40:00 1/2                  the state of everything it knows at the end of a pass, in parts of at most 2,000
    VISITED hall@12-14T07:00:00 kitchen@...             characters, each part a note of its own:
    D mug mug movable 2.6 3.5 0.9 s0.10 n3 k22 12-14T09:20:00 st=open in=living    ident, kind, dynamics, mean place since it last moved,
                                                      doubt of the mean, estimates, label and time last seen, state, in, `gone`

`parse` turns the text `tape`'s `notes` returns back into `Rec`s; `snapshot` folds records up to a time into what the agent believes
then. `view_recs` makes records of a viewed look (its own perceptions), by arithmetic on the numbers in the dump."""
from __future__ import annotations

import math
import re
from dataclasses import dataclass
from datetime import UTC, datetime

from families_perception import sight_xyz, total_sigma
from worlds import World

YEAR = 2026
NOTE_MAX = 2_000                                  # characters in a note (`tape`'s limit)
Place = tuple[float, float, float]


def stamp(t: float) -> str:
    return datetime.fromtimestamp(t, UTC).strftime("%m-%dT%H:%M:%S")


def unstamp(text: str) -> float:
    return datetime(YEAR, int(text[0:2]), int(text[3:5]), int(text[6:8]), int(text[9:11]), int(text[12:14]), tzinfo=UTC).timestamp()


def where(xyz: Place, sigma: float) -> str:
    return f"{xyz[0]:.1f} {xyz[1]:.1f} {xyz[2]:.1f} s{sigma:.2f}"


def extras(state: str | None, inside: str | None, gone: bool = False) -> str:
    out = ([f"st={state.replace(' ', '_')}"] if state else []) + ([f"in={inside}"] if inside else []) + (["gone"] if gone else [])
    return (" " + " ".join(out)) if out else ""


@dataclass(frozen=True)
class Rec:
    """One fact the agent holds: from a note it read (tag NEW MOVED STATE GONE BACK SAME FIRST D) or a look it viewed (tag V)."""
    tag: str
    t: float
    ident: str                                    # SAME: the duplicate; FIRST: the place
    kind: str | None = None
    dyn: str | None = None
    xyz: Place | None = None
    sigma: float = 0.0
    state: str | None = None
    inside: str | None = None
    other: str | None = None                      # SAME: the original
    gone: bool = False
    label: str | None = None


@dataclass
class Held:
    kind: str | None
    dyn: str | None
    xyz: Place | None
    sigma: float
    state: str | None
    inside: str | None
    present: bool


@dataclass
class Notes:
    recs: list[Rec]
    cut: bool                                     # older notes were not shown
    digests: dict[float, set[int]]                # digest time -> the parts read
    parts: dict[float, int]                       # digest time -> how many parts there are

    @property
    def baseline(self) -> float:
        """The earliest time a snapshot of everything is complete from: the very beginning when nothing was cut, else the first digest read in full."""
        if not self.cut:
            return -math.inf
        whole = [t for t, got in self.digests.items() if len(got) == self.parts[t]]
        return min(whole, default=math.inf)

    def visited(self) -> dict[str, float]:
        """Each place and when it was first looked in, from FIRST notes and VISITED lines."""
        out: dict[str, float] = {}
        for r in self.recs:
            if r.tag == "FIRST":
                out[r.ident] = min(r.t, out.get(r.ident, math.inf))
        return out


def _fields(parts: list[str]) -> dict:
    out: dict = {"gone": False}
    for part in parts:
        if part.startswith("st="):
            out["state"] = part[3:].replace("_", " ")
        elif part.startswith("in="):
            out["inside"] = None if part[3:] == "-" else part[3:]
        elif part == "gone":
            out["gone"] = True
    return out


def parse(text: str) -> Notes:
    """The notes `tape` returned (numbered, oldest first, with a header when it cut the oldest) as records."""
    blocks = [b for b in re.split(r"\n\s*\n", text.strip()) if b.strip()]
    cut = bool(blocks) and bool(re.match(r"\(\d+ older notes not shown\)", blocks[0]))
    recs: list[Rec] = []
    digests: dict[float, set[int]] = {}
    parts_of: dict[float, int] = {}
    for block in blocks[1 if cut else 0:]:
        lines = [re.sub(r"^\d+\.\s+", "", block.splitlines()[0]), *block.splitlines()[1:]]
        head = lines[0].split()
        if head[0] == "DIGEST":
            t = unstamp(head[3])
            part, total = (int(x) for x in head[4].split("/"))
            digests.setdefault(t, set()).add(part)
            parts_of[t] = total
            label = head[2]
        else:
            t, label = unstamp(head[1]), head[0]
        for line in lines[1:]:
            f = line.split()
            tag = f[0]
            if tag == "VISITED":
                recs += [Rec("FIRST", unstamp(item.split("@")[1]), item.split("@")[0], label=label) for item in f[1:]]
            elif tag == "FIRST":
                recs.append(Rec("FIRST", t, f[1], label=label))
            elif tag == "NEW":
                recs.append(Rec("NEW", t, f[1], f[2].replace("_", " "), f[3], tuple(float(v) for v in f[4:7]), float(f[7][1:]), label=label,
                                **{k: v for k, v in _fields(f[8:]).items() if k != "gone"}))
            elif tag in ("MOVED", "BACK"):
                recs.append(Rec(tag, t, f[1], xyz=tuple(float(v) for v in f[2:5]), sigma=float(f[5][1:]), label=label,
                                **{k: v for k, v in _fields(f[6:]).items() if k != "gone"}))
            elif tag == "STATE":
                recs.append(Rec("STATE", t, f[1], state=f[2].split(">")[1].replace("_", " "), label=label,
                                **{k: v for k, v in _fields(f[3:]).items() if k not in ("gone", "state")}))
            elif tag == "GONE":
                recs.append(Rec("GONE", t, f[1], label=label, **{k: v for k, v in _fields(f[2:]).items() if k not in ("gone", "state")}))
            elif tag == "SAME":
                recs.append(Rec("SAME", t, f[1], other=f[2], label=label))
            elif tag == "D":
                recs.append(Rec("D", t, f[1], f[2].replace("_", " "), f[3], tuple(float(v) for v in f[4:7]), float(f[7][1:]), label=f[9],
                                **_fields(f[11:])))
    return Notes(recs, cut, digests, parts_of)


def snapshot(recs: list[Rec], t: float) -> dict[str, Held]:
    """What the agent believes at `t` from the records at or before it: the latest place, state and where of each thing, whether it is
    gone, and its duplicates joined to the originals."""
    held: dict[str, Held] = {}
    alias: dict[str, str] = {}
    for r in sorted((r for r in recs if r.t <= t and r.tag != "FIRST"), key=lambda r: r.t):
        ident = alias.get(r.ident, r.ident)
        if r.tag == "SAME":
            alias[r.ident] = r.other or r.ident
            held.pop(r.ident, None)
            continue
        h = held.setdefault(ident, Held(r.kind, r.dyn, None, 0.0, None, None, True))
        if r.kind:
            h.kind, h.dyn = r.kind, r.dyn or h.dyn
        if r.tag == "GONE":
            h.present = False
        elif r.tag == "STATE":
            h.state = r.state
        else:                                     # a record with a place says where it is, and in which space (none: in none)
            h.xyz, h.sigma, h.state, h.present = r.xyz or h.xyz, r.sigma, r.state if r.state is not None else h.state, not r.gone
            h.inside = r.inside
    return held


def view_recs(world: World, dump: dict) -> list[Rec]:
    """The records of one look the agent viewed: each thing it perceived there, placed by arithmetic on the dump's own numbers."""
    t = unstamp(dump["time"][5:19])
    return [Rec("V", t, s["ident"], s["kind"], s.get("dynamics"), sight_xyz(world, dump["pose"], s["at"]), total_sigma(dump["pose"], s["at"]),
                s.get("state"), s.get("in"), label=dump["label"]) for s in dump["seen"] if not s.get("space")]
