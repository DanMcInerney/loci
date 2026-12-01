"""Identity (BUILD-PLAN §2.1): which handles are one thing, what a thing is called and what kind it is.

A thing exists when any claim in force has its handle as subject. `same_as` and `different` claims decide, pair by pair, the
latest one winning; the same-pairs join by union-find into groups, and a group reads as one thing whose claims are its members'
claims together. Nothing here is stored: it is derived from the claims again each time."""
from __future__ import annotations

import re
import unicodedata
from collections.abc import Callable, Collection, Sequence
from dataclasses import dataclass, field

from . import claims as record
from .claims import Claim
from .errors import LociError

IDENTITY = ("loci.same_as", "loci.different")        # claims about identity, not data about a thing
SUGGEST = 10                                         # handles offered in an unknown_thing error
_WORDS = re.compile(r"[^\W_]+")                      # letters and digits of any script: a CJK run is one word
# Plurals the suffix rules below would get wrong, and irregular ones: plural -> singular.
_PLURALS = {"people": "person", "men": "man", "women": "woman", "children": "child", "feet": "foot", "teeth": "tooth",
            "mice": "mouse", "geese": "goose", "shelves": "shelf", "knives": "knife", "leaves": "leaf",
            "tomatoes": "tomato", "potatoes": "potato", "buses": "bus", "gases": "gas", "lenses": "lens"}
_ES = (("ches", "ch"), ("shes", "sh"), ("sses", "ss"), ("xes", "x"))     # benches, dishes, glasses, boxes


def normalise(name: str) -> str:
    """A name as compared: stripped, casefolded, runs of whitespace collapsed."""
    return " ".join(name.split()).casefold()


def _singular(word: str) -> str:
    """The singular of a common English plural, so `benches` and `bench` are one token; any other word is unchanged."""
    word = _PLURALS.get(word, word)
    if len(word) < 4:
        return word
    if len(word) > 4:
        if word.endswith("ies"):
            return word[:-3] + "y"                                  # berries -> berry
        for ending, singular in _ES:
            if word.endswith(ending):
                return word[:-len(ending)] + singular
    return word[:-1] if word.endswith("s") and not word.endswith("ss") else word


def tokens(text: str) -> list[str]:
    """The words of a text, casefolded, in any script (a letter or digit run is a word), each in its singular. Stored text and
    queries go through here alike, so a plural in one matches the singular in the other."""
    return [_singular(word) for word in _WORDS.findall(unicodedata.normalize("NFKC", text).casefold())]


def noun(kind: str) -> str:
    """The last word of a kind, casefolded, singular: `Red mugs` -> `mug`."""
    words = tokens(kind)
    return words[-1] if words else ""


def unknown_thing(ref: str, where: str, handles: Collection[str], latest: Callable[[], Sequence[str]] | None = None) -> LociError:
    """The error for a reference that names no thing: up to 10 known handles sharing its kind slug, else the 10 latest."""
    stem = ref.casefold().rsplit("-", 1)[0] if record.is_handle(ref) else record.slug(ref)
    near = sorted(handle for handle in handles if handle.rsplit("-", 1)[0] == stem)[:SUGGEST]
    offered = near or list((latest() if latest else sorted(handles))[:SUGGEST])
    return LociError("unknown_thing", f"nothing is remembered as {ref!r}", where=where, allowed=offered)


def handle_shaped(ref: str, where: str, handles: Collection[str], latest: Callable[[], Sequence[str]] | None = None) -> LociError:
    """The error for a name that has the shape of a handle (words, a dash, 4 to 6 hex digits with a letter among them, as in
    `north-face` or `aisle-00a1`) in a place that would make a new thing from a name: such a name is read as a handle, and no thing
    has it. The same words with a space are a name."""
    error = unknown_thing(ref, where, handles, latest)
    return LociError("unknown_thing", f"{ref!r} has the shape of a handle (words, a dash, then 4 to 6 hex digits), so it is read as one, "
                     "and no thing has it; the same name with spaces is a name", where=where,
                     allowed=[*error.allowed, " ".join(ref.replace("-", " ").split())])


@dataclass
class Thing:
    """One thing: a group of handles, read as one. `claims` holds every claim of every member (identity claims left out), in
    claim order; `attrs` holds them by attribute."""
    handle: str                                        # the canonical handle
    members: tuple[str, ...]                           # canonical first, then the aliases by first claim
    claims: list[Claim]
    attrs: dict[str, list[Claim]]
    kinds: list[str]                                   # every kind string ever claimed, in order of first claim
    kind: str                                          # the latest kind, else the name, else "thing" (edge rule E6)
    name: str | None
    dynamics: str
    seen: list[Claim] = field(default_factory=list)    # the `loci.seen` claims
    runs: frozenset[str] = frozenset()                 # the runs with a `loci.seen`

    @property
    def aliases(self) -> list[str]:
        return list(self.members[1:])

    @property
    def names(self) -> list[str]:
        """Every name the agent gave this thing or any member of its group, in claim order (`name` is the latest)."""
        return [claim.value for claim in self.attrs.get("loci.name", ()) if isinstance(claim.value, str) and claim.value.strip()]

    @property
    def label(self) -> str:
        """How a reply names the thing: its handle, its kind and, when it differs from the kind, its name in quotes."""
        return f"{self.handle} {self.kind}" + (f' "{self.name}"' if self.name and self.name != self.kind else "")

    def latest(self, attribute: str) -> Claim | None:
        found = self.attrs.get(attribute)
        return found[-1] if found else None


@dataclass
class Identity:
    things: dict[str, Thing]                           # canonical handle -> thing
    alias: dict[str, str]                              # every member handle -> its canonical handle
    names: dict[str, str]                              # every normalised name the agent gave a thing -> canonical handle
    self_claims: list[Claim]                           # claims about the agent's body, in order
    place_claims: list[Claim]                          # claims about an area in view (`loci.looked` with `near`, `loci.still`)
    seen_by_look: dict[str, set[str]]                  # look (else run) -> canonical handles with a `loci.seen` in it
    different: set[frozenset[str]]                     # canonical pairs the agent judged to be two things
    handles: frozenset[str]

    def notes(self) -> list[Claim]:
        """The agent's notes, in the order of their looks' times."""
        return [claim for claim in self.self_claims if claim.attribute == "loci.note" and isinstance(claim.value, str)]

    def latest(self) -> list[str]:
        """The canonical handles of the things most recently claimed about, newest first: the owner of what an error offers for a
        reference that names no thing. A thing is as new as its last claim at its world time, its record time breaking a tie; one
        with only identity claims is last. Aliases count as their thing, so a thing is offered once, by the handle that names it."""
        def last(thing: Thing) -> tuple[float, str, str]:
            return (thing.claims[-1].t, thing.claims[-1].recorded_at, thing.claims[-1].id) if thing.claims else (0.0, "", "")
        return sorted(self.things, key=lambda handle: last(self.things[handle]), reverse=True)

    def resolve(self, ref: object) -> str | None:
        """A handle (any case, any member of a group) -> the canonical handle; else a name (normalised) -> canonical; else None."""
        if not isinstance(ref, str):
            return None
        folded = ref.casefold().strip()
        found = self.alias.get(folded)
        return found if found is not None else self.names.get(normalise(ref))


def build(ordered: list[Claim]) -> Identity:
    """The groups and names of the claims in force, which must be in `(t, recorded_at, id)` order."""
    subjects: dict[str, list[Claim]] = {}
    self_claims: list[Claim] = []
    place_claims: list[Claim] = []
    pairs: dict[frozenset[str], tuple[tuple[str, str], bool, str, str]] = {}
    is_thing: dict[str, bool] = {}
    for claim in ordered:
        subject = claim.subject
        if subject == record.SELF:
            self_claims.append(claim)
            continue
        if subject == record.PLACE:
            place_claims.append(claim)
            continue
        found = is_thing.get(subject)
        if found is None:
            found = is_thing[subject] = record.is_handle(subject)
        if not found:
            continue
        subjects.setdefault(subject, []).append(claim)
        if claim.attribute in IDENTITY and isinstance(claim.value, dict):
            other = claim.value.get("other")
            if isinstance(other, str) and other != subject:
                key = (claim.recorded_at, claim.id)
                pair = frozenset((subject, other))
                if pair not in pairs or key > pairs[pair][0]:
                    pairs[pair] = (key, claim.attribute == "loci.same_as", subject, other)
    handles = frozenset(subjects)
    parent = {handle: handle for handle in handles}

    def find(handle: str) -> str:
        while parent[handle] != handle:
            parent[handle] = parent[parent[handle]]
            handle = parent[handle]
        return handle

    for _, same, a, b in pairs.values():
        if same and a in handles and b in handles:               # a pair that names a forgotten thing is ignored (edge rule E4)
            parent[find(a)] = find(b)
    groups: dict[str, list[str]] = {}
    for handle in subjects:
        groups.setdefault(find(handle), []).append(handle)
    first = {handle: min((claim.recorded_at, claim.id) for claim in claims) for handle, claims in subjects.items()}
    things: dict[str, Thing] = {}
    alias: dict[str, str] = {}
    for members in groups.values():
        members.sort(key=first.__getitem__)
        thing = _thing(members, subjects)
        things[thing.handle] = thing
        for member in members:
            alias[member] = thing.handle
    names, named = {}, {}
    for thing in things.values():
        for claim in thing.attrs.get("loci.name", ()):             # every name given, not the latest only: `same` joins things, and a
            if isinstance(claim.value, str) and claim.value.strip():   # name the agent gave one of them must still find the group
                key = normalise(claim.value)
                stamp = (claim.recorded_at, claim.id)
                if key not in named or stamp > named[key]:
                    names[key], named[key] = thing.handle, stamp
    seen_by_look: dict[str, set[str]] = {}
    for thing in things.values():
        for claim in thing.seen:
            seen_by_look.setdefault(claim.look or claim.run, set()).add(thing.handle)
    different = {frozenset((alias[a], alias[b])) for _, same, a, b in pairs.values()
                 if not same and a in alias and b in alias and alias[a] != alias[b]}
    return Identity(things=things, alias=alias, names=names, self_claims=self_claims, place_claims=place_claims,
                    seen_by_look=seen_by_look, different=different, handles=handles)


def _thing(members: list[str], subjects: dict[str, list[Claim]]) -> Thing:
    if len(members) == 1:
        merged = subjects[members[0]]
    else:
        merged = sorted((claim for member in members for claim in subjects[member]),
                        key=lambda claim: (claim.t, claim.recorded_at, claim.id))
    attrs: dict[str, list[Claim]] = {}
    for claim in merged:
        if claim.attribute not in IDENTITY:
            attrs.setdefault(claim.attribute, []).append(claim)
    kinds: list[str] = []
    for claim in attrs.get("loci.kind", ()):
        if isinstance(claim.value, str) and claim.value not in kinds:
            kinds.append(claim.value)
    named = attrs.get("loci.name")
    name = named[-1].value if named and isinstance(named[-1].value, str) else None
    kind_claims = attrs.get("loci.kind")
    kind = kind_claims[-1].value if kind_claims and isinstance(kind_claims[-1].value, str) else (name or "thing")
    dynamics_claims = attrs.get("loci.dynamics")
    dynamics = dynamics_claims[-1].value if dynamics_claims and dynamics_claims[-1].value in record.DYNAMICS else "movable"
    seen = attrs.get("loci.seen", [])
    return Thing(handle=members[0], members=tuple(members), claims=[c for c in merged if c.attribute not in IDENTITY],
                 attrs=attrs, kinds=kinds, kind=kind, name=name, dynamics=dynamics, seen=seen,
                 runs=frozenset(claim.run for claim in seen))
