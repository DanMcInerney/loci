"""A fake loci: a stdio MCP server that offers loci's four tools (`loci.contract.tools`: remember, recall, view, forget, with or without
--files, in the full or the `--recorded` role) and answers with contract-shaped replies from a small in-memory store, so the scripted field
agent (field_scripted_loci) is tested without the real core.

    python fake_loci.py serve PLACE [--files DIR] [--recorded] [--producer P] [--model M]       (the argv of `loci serve`; `argv(...)` builds it)

Two servers on one place, as in stage 1b (AFTER-THE-KILL-RULE.md §10): the loop's (`--producer loop`, the full tools) records looks, and the
agent's (`--recorded`) annotates them by `look`. They are two processes, so the looks live in PLACE/looks.jsonl, which each follows before every
call, as loci's server follows writes from other processes. The recorded role's tools are `contract.tools(recorded=True)`: a recording field is
`unknown_field`, `look` is required, and a look no process recorded is `unknown_look`. An annotation takes its look's time and pose. Every call
is appended to PLACE/calls.jsonl with its producer and whether it was refused, so a test can say what each server was told.

It is not loci's beliefs: a thing's place is the precision-weighted mean of its estimates (the latest for a mobile one), `p_present` is 1
and `within_m` is 2.4477 sigma. It keeps what the contract's replies need: handles (`slug-<4 hex with a letter>`), `handles` in the
order of `seen`, text plus `detail` JSON, `as_of`, the forms `id`, `brief`, `self`, `changes_since`, `near`, `what` (things, then
matching notes) and `in`, and refusals as `unknown_field` / `unknown_thing` / `empty_observation` / `invalid_recall` /
`outside_files`. A remember takes its files (`files`: paths in the files folder, stored by content; a look's files ride on the call that
annotates it), its `pose` (absolute x, y, yaw_deg, or "same") and a `setup`, and `view` answers a look's legend as text (never an image).
It creates `place.json` ({"format": "loci-place", "schema": 3}) and appends each remember, view and forget run to
`runs.jsonl` in PLACE, so a test can count what the agent called. `recall(self=true)` answers as the real server does (src/loci/questions.py
`_self`): {"form": "self", "pose", "distance_m": {frame: metres}, "track": [{"frame", "time", "x", "y"}]}, the track an even sample of at most
TRACK_POINTS poses plus the latest, so a sum over it understates a long path; a note is an item without an `id` that holds its text in `note`."""
from __future__ import annotations

import hashlib
import json
import math
import re
import sys
from datetime import UTC, datetime
from itertools import pairwise
from pathlib import Path
from typing import Any

from loci import contract
from loci.errors import LociError

HERE = Path(__file__).resolve()
HANDLE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*-(?=[0-9a-f]*[a-f])[0-9a-f]{4,6}$")
R95 = 2.4477
TRACK_POINTS = 50                  # the most self-track points a reply holds (src/loci/replies.py)
FORMS = ("id", "brief", "route", "self", "changes_since", "stale", "coverage", "near", "what", "in")


def argv(place: Path, files: Path | None = None, model: str | None = None, recorded: bool = False, producer: str | None = None) -> list[str]:
    """The command that serves PLACE with this fake (what `field_driver.loci_argv` and `loop_record.serve_argv` build for the real one)."""
    return [sys.executable, str(HERE), "serve", str(place), *(["--files", str(files)] if files else []), *(["--recorded"] if recorded else []),
            *(["--producer", producer] if producer else []), *(["--model", model] if model else [])]


def _time(value: Any) -> float:
    if isinstance(value, (int, float)):
        return float(value)
    return datetime.fromisoformat(str(value)).timestamp()


def _iso(t: float) -> str:
    return datetime.fromtimestamp(t, UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def _words(text: str) -> list[str]:
    return [w[:-1] if len(w) > 3 and w.endswith("s") else w for w in re.findall(r"[a-z0-9]+", text.lower())]


class Fake:
    def __init__(self, place: Path, files: Path | None, recorded: bool = False, producer: str = "agent"):
        self.place, self.files, self.recorded, self.producer = place, files, recorded, producer
        place.mkdir(parents=True, exist_ok=True)
        (place / "place.json").write_text(json.dumps({"format": "loci-place", "schema": 3}), encoding="utf-8")
        self.offset = 0                             # how much of looks.jsonl this process has read
        self.things: dict[str, dict] = {}
        self.notes: list[dict] = []
        self.poses: list[dict] = []
        self.runs = 0
        self.stored: dict[str, str] = {}            # a file's name -> its evidence id
        self.looks: dict[str, dict] = {}            # a look's id -> {"id", "time", "t", "files": [{"name", "evidence"}], "pose"}, whichever process made it
        self.sensors: dict[str, dict] = {}          # the sensors a setup stated

    # tools ------------------------------------------------------------------------------------------------------------

    def call(self, name: str, arguments: dict) -> tuple[str, dict | None]:
        arguments = dict(arguments or {})
        refused = True
        try:
            self._follow()
            detail = bool(arguments.pop("detail", False))
            listed = {t["name"]: t for t in contract.tools(recorded=self.recorded)}
            if name not in listed:
                raise LociError("unknown_tool", f"no tool {name!r}", where="tool", allowed=sorted(listed))
            self._check(arguments, listed[name]["input_schema"], name)
            text, data = getattr(self, name)(arguments)
            refused = False
            return text, data if detail else None
        finally:
            with (self.place / "calls.jsonl").open("a", encoding="utf-8") as stream:
                stream.write(json.dumps({"producer": self.producer, "tool": name, "arguments": arguments, "refused": refused}) + "\n")

    @staticmethod
    def _check(arguments: dict, schema: dict, where: str) -> None:
        extra = sorted(set(arguments) - set(schema["properties"]))
        if extra:
            raise LociError("unknown_field", f"{extra[0]!r} is not a field", where=f"{where}.{extra[0]}", allowed=sorted(schema["properties"]))
        missing = [key for key in schema.get("required", []) if key not in arguments]
        if missing:
            raise LociError("missing_field", f"{missing[0]!r} is required", where=f"{where}.{missing[0]}", allowed=[missing[0]])

    def _run(self, tool: str, **row: Any) -> str:
        self.runs += 1
        run = f"r-{self.producer}-{self.runs:04d}"
        with (self.place / "runs.jsonl").open("a", encoding="utf-8") as stream:
            stream.write(json.dumps({"id": run, "producer": self.producer, "params": {"tool": tool}, **row}) + "\n")
        return run

    def _follow(self) -> None:
        """Take in the looks another process recorded since the last call (PLACE/looks.jsonl)."""
        path = self.place / "looks.jsonl"
        if not path.is_file():
            return
        data = path.read_bytes()[self.offset:]
        self.offset += len(data)
        for line in data.decode("utf-8").splitlines():
            look = json.loads(line)
            if look["id"] not in self.looks:
                self._add_look(look)

    def _add_look(self, look: dict) -> None:
        self.looks[look["id"]] = look
        if look["pose"]:
            self.poses.append({"t": look["t"], "frame": look["pose"].get("frame", "map"), "x": look["pose"]["x"], "y": look["pose"]["y"],
                               "yaw_deg": look["pose"].get("yaw_deg"), "sigma_m": look["pose"].get("sigma_m", 0.3)})

    def _record(self, look: dict) -> None:
        """Keep a look this process made, in memory and for the other processes."""
        self._add_look(look)
        with (self.place / "looks.jsonl").open("ab") as stream:
            stream.write((json.dumps(look) + "\n").encode("utf-8"))
        self.offset = (self.place / "looks.jsonl").stat().st_size

    def _look(self, named: str) -> dict:
        """The look NAMED names: its id, a file name or a file name without its extension (the header's label); else `unknown_look`."""
        found = named if named in self.looks else next(
            (r for r in reversed(self.looks) if any(f["name"] == named or Path(f["name"]).stem == named for f in self.looks[r]["files"])), None)
        if found is None:
            raise LociError("unknown_look", f"no look {named!r}", where="look", allowed=list(self.looks)[-5:])
        return self.looks[found]

    def _handle(self, kind: str) -> str:
        slug = re.sub(r"[^a-z0-9]+", "-", kind.lower()).strip("-")[:24] or "thing"
        n = len(self.things)
        while True:
            digest = hashlib.sha256(f"{slug}:{n}".encode()).hexdigest()[:4]
            if re.search("[a-f]", digest) and f"{slug}-{digest}" not in self.things:
                return f"{slug}-{digest}"
            n += 1000

    def resolve(self, ref: str, where: str) -> str:
        ref = ref.strip().casefold()
        if ref in self.things:
            return ref
        named = [h for h, t in self.things.items() if (t.get("name") or "").casefold() == ref]
        if named:
            return named[0]
        if HANDLE.match(ref):
            raise LociError("unknown_thing", f"no thing {ref!r}", where=where, allowed=sorted(self.things)[:10])
        raise LociError("unknown_thing", f"no thing named {ref!r}", where=where, allowed=sorted(self.things)[:10])

    def _store(self, paths: list[str]) -> list[dict]:
        """The files of a look, kept by content: [{"name", "evidence"}], or the refusal (the real server's codes and places)."""
        out = []
        for index, path in enumerate(paths):
            if self.files is None:
                raise LociError("no_files_folder", "serve has no --files", where=f"files[{index}]", allowed=["serve with --files DIR"])
            target = (self.files / path).resolve()
            if not target.is_relative_to(self.files.resolve()):
                raise LociError("outside_files", f"{path!r} is outside the files folder", where=f"files[{index}]",
                                allowed=["a path relative to your files folder"])
            if not target.is_file():
                raise LociError("not_found", f"{path!r} is not a file", where=f"files[{index}]", allowed=["an existing file in your files folder"])
            digest = hashlib.sha256(target.read_bytes()).hexdigest()
            self.stored.setdefault(path, f"e-{digest[:8]}")
            out.append({"name": Path(path).name, "evidence": self.stored[path]})
        return out

    def _pose(self, given: Any) -> dict | None:
        """The body pose a call states: absolute (x, y, yaw_deg, ...), or "same" as the previous look's; None when it states none."""
        if given == "same":
            return self.poses[-1] if self.poses else None
        return given if isinstance(given, dict) and "x" in given else None

    def remember(self, arguments: dict) -> tuple[str, dict]:
        fields = {"files", "pose", "setup", "seen", "free", "region", "not_seen", "same", "different", "note"}
        if not set(arguments) & fields:
            raise LociError("empty_observation", "nothing to remember", where="observation", allowed=sorted(fields))
        cite = self._look(arguments["look"]) if "look" in arguments else None            # an annotation: the look's own time and pose
        t = cite["t"] if cite else _time(arguments["time"]) if "time" in arguments else datetime.now(UTC).timestamp()
        files = self._store(arguments.get("files") or [])
        for name, sensor in ((arguments.get("setup") or {}).get("sensors") or {}).items():
            self.sensors[name] = sensor
        if not set(arguments) & (fields - {"setup"}):
            self._run("remember")
            return "Setup kept.", {"setup": sorted(self.sensors)}                  # a call that holds only setup is a declaration, not a look (but it is a run)
        pose = cite["pose"] if cite else self._pose(arguments.get("pose"))
        for index, item in enumerate(arguments.get("seen") or []):
            self._check(item, contract.REMEMBER["properties"]["seen"]["items"], f"seen[{index}]")
        plan = []
        for index, item in enumerate(arguments.get("seen") or []):
            if item["id"] == "new":
                if "kind" not in item:
                    raise LociError("missing_field", "id new needs a kind", where=f"seen[{index}].kind", allowed=['{"id": "new", "kind": "mug"}'])
                plan.append((item, None))
            else:
                plan.append((item, self.resolve(item["id"], f"seen[{index}].id")))
        for index, item in enumerate(arguments.get("not_seen") or []):
            if "id" in item:
                self.resolve(item["id"], f"not_seen[{index}].id")
        run = self._run("remember")
        handles = []
        for item, handle in plan:
            if handle is None:
                handle = self._handle(item["kind"])
                self.things[handle] = {"kind": item["kind"], "dynamics": "movable", "estimates": [], "absent": 0, "events": [], "stamps": []}
            thing = self.things[handle]
            thing["kind"] = item.get("kind", thing["kind"])
            thing["dynamics"] = item.get("dynamics", thing["dynamics"])
            thing["stamps"].append(t)
            if not thing["events"]:
                thing["events"].append({"time": _iso(t), "thing": handle, "event": "appeared", "observation": run})
            thing["absent"] = 0
            at = item.get("at")
            if at and ("ahead_m" in at or "left_m" in at) and not (pose and "yaw_deg" in pose):
                pass                                   # no heading: loci keeps it in the observation's own view frame, not on this map
            elif at and ("ahead_m" in at or "left_m" in at):
                h = math.radians(pose["yaw_deg"])
                a, left = at.get("ahead_m", 0.0), at.get("left_m", 0.0)
                x, y = pose["x"] + a * math.cos(h) - left * math.sin(h), pose["y"] + a * math.sin(h) + left * math.cos(h)
                self._estimate(thing, t, x, y, at.get("sigma_m", 1.0))
            elif at and "x" in at:
                self._estimate(thing, t, at["x"], at["y"], at.get("sigma_m", 1.0))
            handles.append(handle)
        for item in arguments.get("not_seen") or []:
            if "id" in item:
                thing = self.things[self.resolve(item["id"], "not_seen.id")]
                thing["absent"] += 1
                if thing["absent"] == 3:
                    thing["events"].append({"time": _iso(t), "thing": self.resolve(item["id"], ""), "event": "gone", "observation": run})
        if arguments.get("note"):
            self.notes.append({"time": _iso(t), "t": t, "note": arguments["note"], "observation": run})
        if not cite:
            self._record({"id": run, "time": _iso(t), "t": t, "files": files, "pose": pose})
        data = {"observation": run, "look": cite["id"] if cite else run, "time": _iso(t), "recorded_at": _iso(datetime.now(UTC).timestamp()), "files": files,
                "handles": handles, "created": [], "changes": [], "hints": [], "conflicts": [], "in_cone": []}
        return f"{run} ({', '.join(f['name'] for f in files) or 'no files'}): {len(handles)} things.", data

    def view(self, arguments: dict) -> tuple[str, dict]:
        """A look's legend as text: its time and files (the real server also returns the images; this fake never does)."""
        look = self._look(arguments["look"])
        self._run("view")
        return f"{look['id']} at {look['time']}: {', '.join(f['name'] for f in look['files'])}.", {"look": look["id"], **look}

    @staticmethod
    def _estimate(thing: dict, t: float, x: float, y: float, sigma: float) -> None:
        thing["estimates"].append({"t": t, "x": x, "y": y, "sigma": max(sigma, 0.05)})

    @staticmethod
    def _place(thing: dict, now: float) -> tuple[float, float, float] | None:
        points = [e for e in thing["estimates"] if e["t"] <= now]
        if not points:
            return None
        if thing["dynamics"] == "mobile":
            last = points[-1]
            return last["x"], last["y"], last["sigma"]
        weights = [1 / e["sigma"] ** 2 for e in points]
        total = sum(weights)
        return (sum(w * e["x"] for w, e in zip(weights, points, strict=True)) / total,
                sum(w * e["y"] for w, e in zip(weights, points, strict=True)) / total, math.sqrt(1 / total))

    # recall ------------------------------------------------------------------------------------------------------------

    def _thing(self, handle: str, now: float, origin: tuple[float, float] | None = None) -> dict | None:
        thing = self.things[handle]
        stamps = [s for s in thing["stamps"] if s <= now]
        if not stamps:
            return None
        out: dict[str, Any] = {"id": handle, "aliases": [], "kind": thing["kind"], "dynamics": thing["dynamics"], "p_present": 1.0,
                               "seen": len(stamps), "last_seen": _iso(stamps[-1]), "age_s": round(now - stamps[-1], 1)}
        place = self._place(thing, now)
        if place:
            x, y, sigma = place
            out["position"] = {"frame": "pose", "x": round(x, 3), "y": round(y, 3), "sigma_m": round(sigma, 3),
                               "within_m": round(R95 * sigma, 3), "since": _iso(thing["estimates"][0]["t"]), "estimates": len(thing["estimates"])}
            if origin:
                out["distance_m"] = round(math.dist(origin, (x, y)), 3)
        points = [e for e in thing["estimates"] if e["t"] <= now]
        if thing["dynamics"] == "mobile" and len(points) >= 2:
            a, b = points[-2], points[-1]
            dt = max(b["t"] - a["t"], 1e-6)
            vx, vy = (b["x"] - a["x"]) / dt, (b["y"] - a["y"]) / dt
            out["velocity"] = {"vx": round(vx, 3), "vy": round(vy, 3), "speed_mps": round(math.hypot(vx, vy), 3),
                               "heading_deg": round(math.degrees(math.atan2(vy, vx)), 1), "sigma_now_m": round(b["sigma"], 3)}
        return out

    def recall(self, arguments: dict) -> tuple[str, dict]:
        self._check(arguments, contract.RECALL, "recall")
        now = _time(arguments["as_of"]) if "as_of" in arguments else max([e["t"] for t in self.things.values() for e in t["estimates"]], default=0.0)
        form = next((k for k in FORMS if k in arguments), "brief")
        limit = int(arguments.get("limit", contract.LIMIT))
        data: dict[str, Any] = {"form": form, "now": _iso(now), "as_of": _iso(now) if "as_of" in arguments else None}
        if form == "id":
            handle = self.resolve(arguments["id"], "recall.id")
            thing = self._thing(handle, now)
            if thing is None:
                raise LociError("unknown_thing", f"{handle} was not seen by {_iso(now)}", where="recall.id", allowed=sorted(self.things)[:10])
            thing |= {"events": [e for e in self.things[handle]["events"] if _time(e["time"]) <= now]}
            return f"{handle} {thing['kind']}", data | {"items": [thing], "more": 0}
        if form == "self":
            track = [p for p in self.poses if p["t"] <= now]
            by_frame = {frame: round(sum(math.dist((a["x"], a["y"]), (b["x"], b["y"])) for a, b in pairwise([p for p in track if p["frame"] == frame])), 3)
                        for frame in dict.fromkeys(p["frame"] for p in track)}
            step = max(1, math.ceil(len(track) / TRACK_POINTS))
            sample = track[::step]
            if track and sample[-1] is not track[-1]:
                sample = [*sample[:TRACK_POINTS - 1], track[-1]] if len(sample) >= TRACK_POINTS else [*sample, track[-1]]
            data |= {"pose": track[-1] if track else None, "distance_m": by_frame, "more": 0,
                     "track": [{"frame": p["frame"], "time": _iso(p["t"]), "x": p["x"], "y": p["y"]} for p in sample]}
            return "Travelled " + ", ".join(f"{total:.1f} m in {frame}" for frame, total in by_frame.items()) + ".", data
        if form == "changes_since":
            since = _time(arguments["changes_since"])
            events = [e for h, t in self.things.items() for e in t["events"] if since < _time(e["time"]) <= now
                      and ("what" not in arguments or set(_words(arguments["what"])) <= set(_words(f"{t['kind']} {h}")))]
            events.sort(key=lambda e: e["time"], reverse=True)
            return f"{len(events)} changes.", data | {"items": events[:limit], "more": max(len(events) - limit, 0)}
        if form in ("brief", "route", "stale", "coverage"):
            return f"Now {_iso(now)}. {len(self.things)} things.", data | {"items": [], "more": 0}
        origin = None
        if "near" in arguments:
            near = arguments["near"]
            origin = (near["x"], near["y"]) if "x" in near else None
            if "id" in near:
                place = self._place(self.things[self.resolve(near["id"], "recall.near.id")], now)
                origin = place[:2] if place else None
        tokens = set(_words(arguments.get("what", "")))
        found = []
        for handle, thing in self.things.items():
            if tokens and not tokens <= set(_words(f"{thing['kind']} {handle}")):
                continue
            row = self._thing(handle, now, origin)
            if row is None or (origin and ("position" not in row or row["distance_m"] > arguments.get("radius_m", 5.0))):
                continue
            found.append(row)
        found.sort(key=lambda r: (r.get("distance_m", 0.0), -r["seen"]))
        notes = [{"note": n["note"], "time": n["time"]} for n in reversed(self.notes) if tokens and tokens <= set(_words(n["note"])) and n["t"] <= now][:3]
        return f"{len(found)} things.", data | {"items": found[:limit] + notes, "more": max(len(found) - limit, 0)}

    def forget(self, arguments: dict) -> tuple[str, dict]:
        if sum(k in arguments for k in ("observation", "id", "claim")) != 1:
            raise LociError("one_target", "forget needs exactly one target", where="forget", allowed=["observation", "id", "claim"])
        if "id" in arguments:
            del self.things[self.resolve(arguments["id"], "forget.id")]
        run = self._run("forget")
        return "Forgot 1 claims.", {"observation": run, "forgot": 1, "claims": []}


def serve(place: Path, files: Path | None, recorded: bool = False, producer: str = "agent") -> None:
    import anyio
    from mcp import types
    from mcp.server import Server
    from mcp.server.stdio import stdio_server

    fake = Fake(place, files, recorded, producer)

    async def list_tools(ctx: Any, params: Any) -> Any:
        return types.ListToolsResult(tools=[types.Tool(name=t["name"], description=t["description"], input_schema=t["input_schema"],
                                                       meta=t["meta"]) for t in contract.tools(recorded=recorded)])

    async def call_tool(ctx: Any, params: Any) -> Any:
        try:
            text, data = fake.call(params.name, params.arguments or {})
        except LociError as error:
            return types.CallToolResult(content=[types.TextContent(text=json.dumps(error.as_dict()))], is_error=True)
        content = [types.TextContent(text=text)] + ([types.TextContent(text=json.dumps(data, allow_nan=False))] if data is not None else [])
        return types.CallToolResult(content=content)

    server = Server("loci", version="0-fake", instructions=contract.core(recorded=recorded), on_list_tools=list_tools, on_call_tool=call_tool)

    async def main() -> None:
        async with stdio_server() as (reader, writer):
            await server.run(reader, writer, server.create_initialization_options())

    anyio.run(main)


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(prog="fake_loci.py")
    parser.add_argument("command", choices=["serve"])
    parser.add_argument("place", type=Path)
    parser.add_argument("--files", type=Path)
    parser.add_argument("--recorded", action="store_true")
    parser.add_argument("--producer", default="agent")
    parser.add_argument("--model")
    given = parser.parse_args()
    serve(given.place, given.files, given.recorded, given.producer)
