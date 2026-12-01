"""The loci agent of the stage 2 admission (AFTER-THE-KILL-RULE §10.3): it writes the shared perceptions into a real `loci serve` over MCP
(stage 1's full `remember`: the look's file and pose, every thing it saw with its place and doubt, its state and where it is, what it
searched and did not find, its identity judgements) and answers each question through `recall`, in at most four calls.

**An upper bound for 1b live.** This agent writes every perception of every look (stage 1's full `remember`), the loop's recording and the
agent's annotation in one call. 1b's live agent annotates when it judges something worth remembering (w, annotation calls a look, about
0.02 to 0.1), so what this agent answers is the most loci can answer from these perceptions, not what 1b's agent will have written.

**Policy.** One `remember` a look, exactly what the e2e world agent writes: a thing it knows by the handle loci's reply gave it (the
agent keeps those handles, as the e2e agent does), a new thing as `new` with its kind, dynamics and size and, here, its own name; a
forced duplicate is written as new and joined by `same` a look later. The agent keeps no notes and no map of the world beyond those
handles; it reads loci. Per family:

- `distance`: `recall distance=[a, b] as_of=T`; loci answers in 3D when both things have a height, so a 3D answer is replaced by the two
  places (`recall id` as of T, two more calls) and the horizontal distance between them.
- `where_then`: `recall id=X as_of=T`: the fused place as it was believed at T.
- `changes`: `recall in=S as_of=t1` and `as_of=t2`: the two snapshots of the things loci says are in S (the `in` the agent wrote, not a
  thing loci finds inside S's walls), each there while loci holds it at least `P_THERE` likely present, so one miss is not "gone"; the
  `diff_beliefs` of the two is the answer.
- `stood_in`: `recall coverage as_of=T`: the places never stood in are those the question names that loci lists no look in (a tie by
  construction with a notes file's FIRST lines: see `families`).
- `identity`: `recall what=<kind>`: the distinct things of that kind.

`view` is part of the toolbox (a look's legend, with its annotations) and no family needs it: loci already holds every perception of every
look as an annotation. A name stops resolving after `same` joins two things (only the latest name of a joined thing does), which is
why the agent writes handles."""
from __future__ import annotations

import copy
import json
import math
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

from families import Question
from families_agents import Belief, Toolbox, diff_beliefs, to_metres
from families_perception import Feed
from loci_stdio import Result, Session, connect, serve_argv

P_THERE = 0.2                                       # loci's own P_GONE: below it loci says a thing is gone, so above it a thing is still there


class LociAgent:
    name = "loci"

    def __init__(self, feed: Feed, session: Session):
        self.feed, self.session = feed, session
        self.handles: dict[str, str] = {}                # ident (or space name) -> the handle loci's reply gave it
        self.idents: dict[str, str] = {}                 # handle -> ident
        self.writes = self.written_chars = self.reply_chars = 0      # remembers, the characters of their arguments, and of their replies

    @classmethod
    @asynccontextmanager
    async def open(cls, feed: Feed, folder: Path) -> AsyncIterator[LociAgent]:
        """Serve a fresh place under `folder`, write every look into it, and hand back the agent."""
        feed.write_dumps(folder / "files")
        async with connect(serve_argv(folder / "place", files=folder / "files")) as session:
            agent = cls(feed, session)
            await agent.write()
            yield agent

    async def write(self) -> None:
        """One `remember` a look, in order. A refusal is a defect of this lane or of loci, never noise."""
        for p in self.feed.perceptions:
            observation = copy.deepcopy(p.observation)
            for item in observation["seen"]:
                item["id"] = self.handles.get(item["id"], item["id"])
            if "same" in observation:
                observation["same"] = [[self.handles[a], self.handles[b]] for a, b in observation["same"]]
            call = {**observation, "files": [p.file], "detail": True}
            result = await self.session.call("remember", call)
            if result.error:
                raise AssertionError(f"remember refused at {p.label}: {result.error}")
            data = result.data or {}
            self.writes += 1
            self.written_chars += len(json.dumps(call, separators=(",", ":")))
            self.reply_chars += len(result.text) + len(json.dumps(data, separators=(",", ":")))
            for made in data.get("created", []):
                self.handles.setdefault(made["name"], made["handle"])
            for sight, handle in zip(p.seen, data["handles"], strict=True):
                self.handles.setdefault(sight.ident, handle)
                self.idents.setdefault(handle, sight.ident)

    def ref(self, ident: str) -> str:
        """The handle the agent holds for a thing; for one it never wrote, its name, which loci will say it does not know."""
        return self.handles.get(ident, ident)

    def toolbox(self) -> Toolbox:
        return Toolbox({"recall": lambda args: self.session.call("recall", args), "view": lambda args: self.session.call("view", args)},
                       lambda tool, args: 1 if tool == "view" else 0)

    async def answer(self, q: Question, tb: Toolbox) -> Any:
        return await getattr(self, q.family)(q, tb)

    # -- the families ------------------------------------------------------------------------------------------------------
    async def distance(self, q: Question, tb: Toolbox) -> Any:
        a, b, time = q.args["a"], q.args["b"], q.args["time"]
        reply = await tb.call("recall", {"distance": [self.ref(a), self.ref(b)], "as_of": time, "detail": True})
        data = reply.data or {}
        if reply.error or "centre_m" not in data:
            return None
        if data.get("horizontal"):
            return {"metres": data["centre_m"]}
        places = [await self.place(tb, ident, time) for ident in (a, b)]
        return None if None in places else {"metres": math.dist(*places)}

    async def place(self, tb: Toolbox, ident: str, time: str) -> tuple[float, float] | None:
        reply = await tb.call("recall", {"id": self.ref(ident), "as_of": time, "detail": True})
        items = (reply.data or {}).get("items") or []
        position = items[0].get("position") if items and not reply.error else None
        return to_metres(self.feed.frame, position) if position else None

    async def where_then(self, q: Question, tb: Toolbox) -> Any:
        place = await self.place(tb, q.args["thing"], q.args["time"])
        return None if place is None else {"x": place[0], "y": place[1]}

    async def changes(self, q: Question, tb: Toolbox) -> Any:
        snaps = []
        for time in (q.args["t1"], q.args["t2"]):
            reply = await tb.call("recall", {"in": self.ref(q.args["space"]), "as_of": time, "limit": 50, "detail": True})
            snaps.append({} if reply.error else self.snapshot(reply, self.ref(q.args["space"])))     # an error: not known yet
        return {"events": diff_beliefs(*snaps)}

    def snapshot(self, reply: Result, space: str) -> dict[str, Belief]:
        held = {}
        for item in (reply.data or {}).get("items", []):
            position = item.get("position")
            if item.get("in") != space or item.get("dynamics") == "mobile" or not position:
                continue
            state = (item.get("state") or {}).get("value")
            held[self.idents.get(item["id"], item["id"])] = Belief(to_metres(self.feed.frame, position), position.get("sigma_m", 1.0),
                                                                    state, (item.get("p_present") or 0.0) >= P_THERE,
                                                                    item.get("dynamics") == "fixed")
        return held

    async def stood_in(self, q: Question, tb: Toolbox) -> Any:
        reply = await tb.call("recall", {"coverage": True, "as_of": q.args["time"], "limit": 50, "detail": True})
        if reply.error:
            return None
        looked = {item.get("name", item["id"]) for item in (reply.data or {}).get("items", []) if item.get("last_looked")}
        return {"never": [place for place in q.args["places"] if place not in looked]}

    async def identity(self, q: Question, tb: Toolbox) -> Any:
        reply = await tb.call("recall", {"what": q.args["kind"], "limit": 50, "detail": True})
        if reply.error:
            return None
        return {"count": len({item["id"] for item in (reply.data or {}).get("items", []) if item.get("kind") == q.args["kind"]})}
