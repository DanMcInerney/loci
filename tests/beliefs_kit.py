"""A kit for the belief tests: builds `Claim` lists and look rows run by run, with the rows `observation.compile` writes (BUILD-PLAN §1.6).

Values hold what the agent said (relative positions stay relative, a missing sigma stays missing). References are handles: the kit
does no resolving, so a test names its things with handles and its spaces with `name`. Record times are one microsecond apart, in
the order the rows were added, so `recorded_at` order is the order of the calls. Each `run` is one `remember`: a look (its id is the
run's) and the claims that cite it; `again` annotates an earlier look, as a `remember` with `look` does."""
from __future__ import annotations

from datetime import UTC, datetime, timedelta

from loci import claims, derive, questions, stamps
from loci.claims import Claim

T0 = stamps.seconds("2026-03-02T08:00:00.000000Z")      # a world time well before the wall clock
BASE = datetime(2026, 3, 2, 9, tzinfo=UTC)
MINUTE, HOUR, DAY = 60.0, 3_600.0, 86_400.0
DOUBTS = ("sigma_m", "yaw_sigma_deg", "pitch_sigma_deg", "roll_sigma_deg")


class World:
    """Rows added in order. `see`/`miss`/`pose` are single-purpose shortcuts for the common runs; `run` writes any observation."""

    def __init__(self) -> None:
        self.claims: list[Claim] = []
        self.looks: list[dict] = []
        self.evidence: dict[str, dict] = {}
        self.runs = 0
        self.ticks = 0
        self.times: dict[str, float] = {}                       # look id -> its world time

    def stamp(self) -> str:
        self.ticks += 1
        return stamps.fmt(BASE + timedelta(microseconds=self.ticks))

    def row(self, run: str, t: float, subject: str, attribute: str, value, uncertainty=None, evidence=(), look: str | None = "") -> Claim:
        """One claim of `run`; it cites the run's own look unless `look` names another (None: no look, as a setup)."""
        number = len(self.claims) + 1
        self.claims.append(Claim(f"c-{number:05d}", subject, attribute, value, uncertainty, t, self.stamp(), run, tuple(evidence),
                                 run if look == "" else look))
        return self.claims[-1]

    def name(self, handle: str, name: str, t: float = T0) -> None:
        """A thing made from a name: one `loci.name` claim and nothing else (edge rule E6)."""
        run = self.next_run()
        self.make_look(run, t)
        self.row(run, t, handle, "loci.name", name)

    def next_run(self) -> str:
        self.runs += 1
        return f"r-{self.runs:03d}"

    def make_look(self, run: str, t: float, files=()) -> None:
        self.times[run] = t
        self.looks.append({"id": run, "t": stamps.fmt(datetime.fromtimestamp(t, UTC)), "recorded_at": self.stamp(), "files": list(files)})

    def run(self, t: float | None, *, pose=None, mounts=None, setup=None, free=(), region=None, seen=(), not_seen=(), same=(), different=(),
            note=None, evidence=(), files=(), look: str | None = None) -> str:
        """One observation, a look of its own or (with `look`) an annotation of an earlier one. `pose` is `{x, y, yaw_deg?, frame?,
        sigma_m?, yaw_sigma_deg?, z?}`, `{lat, lon, alt?, compass_deg?, sigma_m?}`, `{from, ahead_m?, ..}` or `"same"`; `setup` is a
        SETUP, stated with no look; each `free` is `{ahead_m, width_m, bearing_deg?}`; each `seen` item is `{id, kind?, name?,
        description?, attributes?, dynamics?, at?, size_m?, yaw_deg?, yaw_sigma_deg?, in?, on?, connects?, blocks?, state?,
        confidence?}`; each `not_seen` is `{id}`, `{in, kinds?}` or `{near, radius_m, kinds?}`."""
        run = self.next_run()
        if look is None:
            if t is None:
                raise ValueError("a look needs a time")
            self.make_look(run, t, files)
        else:
            t = self.times[look]
        cited = run if look is None else look
        add = lambda subject, attribute, value, doubt=None: self.row(run, t, subject, attribute, value, doubt, evidence, cited)
        if setup is not None:
            self.row(run, t, claims.SELF, "loci.setup", setup, None, (), None)
        if pose is not None:
            if isinstance(pose, str):
                add(claims.SELF, "loci.pose", pose)
            else:
                value = {key: item for key, item in pose.items() if key not in DOUBTS}
                if "x" in pose and "frame" not in pose:
                    value["frame"] = "map"
                add(claims.SELF, "loci.pose", value, {key: pose[key] for key in DOUBTS if key in pose} or None)
        if mounts is not None:
            add(claims.SELF, "loci.mounts", mounts)
        if region is not None:
            add(claims.SELF, "loci.in", {"in": region})
        for item in seen:
            self._seen(add, item)
        if free:
            add(claims.SELF, "loci.free", list(free))
        for item in not_seen:
            if "id" in item:
                add(item["id"], "loci.absent", {})
            elif "in" in item:
                add(item["in"], "loci.looked", {"kinds": item["kinds"]} if "kinds" in item else {})
            else:
                near = {key: value for key, value in item["near"].items() if key != "sigma_m"}
                value = {"near": near, "radius_m": item["radius_m"]}
                if "kinds" in item:
                    value["kinds"] = item["kinds"]
                doubt = {"sigma_m": item["near"]["sigma_m"]} if "sigma_m" in item["near"] else None
                add(claims.PLACE, "loci.looked", value, doubt)
        for a, b in same:
            add(b, "loci.same_as", {"other": a})
        for a, b in different:
            add(b, "loci.different", {"other": a})
        if note is not None:
            add(claims.SELF, "loci.note", note)
        return run

    def still(self, *looks: str, within_m: float = 100.0) -> str:
        """One `remember` with `still`: one `loci.still` claim per look, in one run."""
        run = self.next_run()
        for look in looks:
            self.row(run, self.times[look], claims.PLACE, "loci.still", {"within_m": within_m}, None, (), look)
        return run

    def again(self, look: str, **fields) -> str:
        """Annotate an earlier look again: the claims cite it and carry its world time."""
        return self.run(None, look=look, **fields)

    @staticmethod
    def _seen(add, item: dict) -> None:
        handle, confidence = item["id"], item.get("confidence")
        doubt = {"p": confidence} if confidence is not None else None
        add(handle, "loci.seen", {}, doubt)
        if "kind" in item:
            add(handle, "loci.kind", item["kind"], doubt)
        if "name" in item:
            add(handle, "loci.name", item["name"])
        for key, attribute in (("description", "loci.description"), ("attributes", "loci.attributes"), ("dynamics", "loci.dynamics")):
            if key in item:
                add(handle, attribute, item[key])
        if "at" in item:
            value = {key: v for key, v in item["at"].items() if key != "sigma_m"}
            add(handle, "loci.position", value, {"sigma_m": item["at"]["sigma_m"]} if "sigma_m" in item["at"] else None)
        if "size_m" in item:
            add(handle, "loci.size", {k: v for k, v in item["size_m"].items() if k != "sigma_m"},
                {"sigma_m": item["size_m"]["sigma_m"]} if "sigma_m" in item["size_m"] else None)
        if "yaw_deg" in item:
            add(handle, "loci.yaw", item["yaw_deg"], {"yaw_sigma_deg": item["yaw_sigma_deg"]} if "yaw_sigma_deg" in item else None)
        for key, attribute in (("in", "loci.in"), ("on", "loci.on")):
            if key in item:
                add(handle, attribute, {key: item[key]})
        for key in ("connects", "blocks"):
            if key in item:
                add(handle, f"loci.{key}", {"to": item[key]})
        if "state" in item:
            add(handle, "loci.state", item["state"])

    def without(self, predicate) -> World:
        """The world left when `forget` has withdrawn the claims matching `predicate` (the looks stay: a forget never removes a look)."""
        kept = World()
        kept.claims, kept.looks, kept.evidence, kept.times = [c for c in self.claims if not predicate(c)], self.looks, self.evidence, self.times
        kept.runs, kept.ticks = self.runs, self.ticks
        return kept

    # --- shortcuts --------------------------------------------------------------------------------------------------------

    def see(self, t: float, handle: str, kind: str | None = None, x: float | None = None, y: float = 0.0, sigma: float = 0.1,
            **fields) -> str:
        """One sighting of one thing at an absolute place (omit `x` for no place)."""
        item = {"id": handle, **fields}
        if kind is not None:
            item["kind"] = kind
        if x is not None:
            item["at"] = {"x": x, "y": y, "sigma_m": sigma}
        return self.run(t, seen=[item])

    def miss(self, t: float, handle: str) -> str:
        """The agent looked where the thing should be and it was not there."""
        return self.run(t, not_seen=[{"id": handle}])

    def pose(self, t: float, x: float = 0.0, y: float = 0.0, yaw_deg: float | None = 0.0, **fields) -> str:
        return self.run(t, pose={"x": x, "y": y, **({"yaw_deg": yaw_deg} if yaw_deg is not None else {}), **fields})


def beliefs(world: World, now: float, **options) -> derive.Beliefs:
    """Beliefs at `now` (an `as_of`-style cut when `cut=True` is passed)."""
    return derive.derive(world.claims, now, looks=world.looks, evidence=world.evidence, **options)


def ask(b: derive.Beliefs, **question) -> tuple[str, dict]:
    return questions.answer(b, question)


def detail(b: derive.Beliefs, ref: str) -> dict:
    """The THING_DETAIL of one thing."""
    return questions.answer(b, {"id": ref})[1]["items"][0]


def without(world: World, predicate) -> World:
    """The world left when `forget` has withdrawn those claims matching `predicate`."""
    return world.without(predicate)


def synthetic_world(runs: int = 150, things: int = 60, spaces: int = 10, per_run: int = 14, seed: int = 7) -> World:
    """A world-shaped record for speed tests: `runs` observations of about 65 claims each, `things` things in `spaces` rooms, a fifth
    fixed, a few mobile, doors with states, moves now and then, and a look over the room in every run."""
    import random
    rng = random.Random(seed)
    rooms = [f"room-{index:x}a{index:x}c" for index in range(spaces)]
    world = World()
    for index, room in enumerate(rooms):
        world.name(room, f"room {index}")
    kinds = ("mug", "chair", "box", "door", "pallet", "lamp")
    where = {f"{kinds[index % len(kinds)]}-{index:x}f{index % 16:x}c": rng.randrange(spaces) for index in range(things)}
    dynamics = {handle: ("fixed" if index % 5 == 0 else "mobile" if index % 9 == 0 else "movable") for index, handle in enumerate(where)}
    spot = {handle: (rng.uniform(0, 30), rng.uniform(0, 30)) for handle in where}
    for step in range(runs):
        room = rng.randrange(spaces)
        here = [h for h, r in where.items() if r in (room, (room + 1) % spaces)] or list(where)[:per_run]
        seen = []
        for handle in rng.sample(here, min(per_run, len(here))):
            if dynamics[handle] == "mobile" or rng.random() < 0.03:
                spot[handle] = (rng.uniform(0, 30), rng.uniform(0, 30))
            x, y = spot[handle]
            item = {"id": handle, "kind": handle.split("-")[0], "dynamics": dynamics[handle], "size_m": {"w": 0.5, "d": 0.5, "h": 1.0},
                    "at": {"x": x + rng.gauss(0, 0.1), "y": y + rng.gauss(0, 0.1), "sigma_m": 0.1}, "in": rooms[where[handle]]}
            if handle.startswith("door"):
                item["state"] = rng.choice(("open", "closed"))
                item["connects"] = [rooms[where[handle]], rooms[(where[handle] + 1) % spaces]]
            seen.append(item)
        world.run(T0 + step * 300.0, pose={"x": rng.uniform(0, 30), "y": rng.uniform(0, 30), "yaw_deg": rng.uniform(0, 360), "sigma_m": 0.1},
                  region=rooms[room], seen=seen, not_seen=[{"in": rooms[room], "kinds": ["cat"]}], note=f"step {step}")
    return world
