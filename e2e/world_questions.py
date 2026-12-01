"""What the scripted agent asks loci, and when (BUILD-PLAN §7.3): a thing after its 1st, 4th and 8th sighting, a route after each
round, the brief, coverage, stale and changes at the end of each day, a restart probe, and the past questions after the run.
Every recall passes `as_of` = the time of the latest look, so answers are deterministic. A mixin of `Agent`: it uses its
`run`, `world`, `pick` and `ref`."""
from __future__ import annotations

import json
import time
from typing import Any

from loci_stdio import Result
from world_run import CHECKPOINTS, MOBILE_CHECKS, STALE, TRACK_GAP_S, AgentError, EndOfDay, Look, Query, iso
from world_schema import check

from loci import contract


class Questions:
    async def ask(self, session: Any, label: str, args: dict, t: float) -> Query:
        errors = check(args, contract.TOOLS["recall"]["input_schema"])
        if errors:
            raise AgentError(f"recall {label}: {errors}")
        result = await self._call(session, "recall", args)
        return Query(label, args, t, result)

    async def _call(self, session: Any, tool: str, args: dict) -> Result:
        started = time.perf_counter()
        result = await session.call(tool, args)
        self.run.calls.append((tool, time.perf_counter() - started))
        if result.error:
            raise AgentError(f"{tool} refused: {result.error} for {json.dumps(args)[:1500]}")
        return result

    async def checkpoint(self, session: Any, look: Look, t: float) -> None:
        """After a thing's 1st, 4th and 8th sighting in a stay (and every sighting of a mobile thing within a track), ask loci
        about it as of now: the fidelity (A) and velocity (I) tests judge these answers."""
        for seen in look.seen:
            if seen.dup:
                continue
            thing = self.world.things.get(seen.name)
            sighting = self.run.sightings[seen.name][-1]
            if thing is not None and thing.dynamics == "mobile":
                before = self.run.sightings[seen.name][:-1]
                self.mobile_count[seen.name] += 1
                due = bool(before) and t - before[-1].t <= TRACK_GAP_S and self.mobile_count[seen.name] <= MOBILE_CHECKS
                n = len([s for s in before if t - s.t <= TRACK_GAP_S]) + 1
            else:
                n = self.stay_count[(seen.name, sighting.stay)]
                due = n in CHECKPOINTS
            if due:
                query = await self.ask(session, "checkpoint", {"id": seen.handle, "as_of": iso(t), "detail": True}, t)
                self.run.checkpoints.append({"name": seen.name, "handle": seen.handle, "stay": sighting.stay, "n": n, "t": t,
                                             "look": look.index, "result": query.result})

    # -- the questions the agent asks at fixed moments ---------------------------------------------------------------------
    async def end_of_round(self, session: Any, round_no: int, t: float) -> None:
        start, goal = self.world.route
        if start in self.run.handles and goal in self.run.handles:
            args = {"route": {"from": self.ref(start), "to": self.ref(goal)}, "as_of": iso(t), "detail": True}
            query = await self.ask(session, f"route-{round_no}", args, t)
            self.run.routes.append(query)

    async def end_of_day(self, session: Any, day: int, t: float) -> None:
        base = {"as_of": iso(t), "detail": True}
        brief = await self.ask(session, "brief", {"brief": True, **base}, t)
        coverage = await self.ask(session, "coverage", {"coverage": True, "limit": 50, **base}, t)
        stale = await self.ask(session, "stale", {"stale": STALE, "limit": 50, **base}, t)
        changes = {}
        for space in self.run.spaces_used:
            if space in self.run.handles:
                args = {"changes_since": iso(self.world.days[day - 1]), "in": self.ref(space), "limit": 50, **base}
                changes[space] = await self.ask(session, f"changes-{space}", args, t)
        everything = await self.ask(session, "changes-all", {"changes_since": iso(self.world.days[day - 1]), "limit": 50, **base}, t)
        self.run.eod[day] = EndOfDay(t, day, brief, coverage, stale, changes, everything)

    async def probe(self, session: Any, label: str, t: float, things: list[str]) -> None:
        """Brief and recall(id) of some things at one explicit `as_of`: the restart test compares them before and after."""
        base = {"as_of": iso(t), "detail": True}
        brief = await self.ask(session, "restart-brief", {"brief": True, **base}, t)
        found = {name: await self.ask(session, f"restart-{name}", {"id": self.run.handles[name], **base}, t) for name in things}
        self.run.restart[label] = {"as_of": t, "brief": brief, "things": found}

    async def finish(self, session: Any) -> None:
        """After the last look: every thing as of the end, the forced duplicates, past `as_of` questions, mobile doubt, and
        the first day's brief as it was known when the day ended."""
        run, world = self.run, self.world
        t_end = run.looks[-1].t
        base = {"as_of": iso(t_end), "detail": True, "limit": 50}
        for name, handle in sorted(run.handles.items()):
            run.final[name] = await self.ask(session, f"final-{name}", {"id": handle, **base}, t_end)
        for dup in run.dups:
            run.duplicate_recalls[dup["name"]] = await self.ask(session, "duplicate", {"id": dup["duplicate"], **base}, t_end)
        indexes = sorted(self.pick.sample(range(int(len(run.looks) * 0.3), int(len(run.looks) * 0.9)), 3))
        for index in indexes:
            t = run.looks[index].t
            truth, things, contents = world.at(t), {}, {}
            for name in sorted(run.handles):
                thing = world.things.get(name)
                if thing is None or thing.dynamics == "mobile" or truth[name][0] is None:
                    continue
                stay = world.stay_index(name, t)
                if any(s.stay == stay and s.t <= t and not s.dup for s in run.sightings[name]):
                    things[name] = await self.ask(session, f"past-{name}", {"id": run.handles[name], "as_of": iso(t), "detail": True}, t)
            for space in run.spaces_used:
                if space in run.handles:
                    contents[space] = await self.ask(session, f"contents-{space}", {"in": run.handles[space], "limit": 50,
                                                                                   "as_of": iso(t), "detail": True}, t)
            run.past[t] = {"things": things, "contents": contents}
        mobile = [n for n in sorted(run.handles) if n in world.things and world.things[n].dynamics == "mobile"]
        for name in self.pick.sample(mobile, min(5, len(mobile))):
            last = run.sightings[name][-1].t
            args = {"id": run.handles[name], "detail": True}
            early = await self.ask(session, f"mobile-{name}-early", {**args, "as_of": iso(last + 60)}, last + 60)
            late = await self.ask(session, f"mobile-{name}-late", {**args, "as_of": iso(last + 600)}, last + 600)
            run.mobile[name] = {"last": last, "early": early, "late": late}
        if 1 in run.eod:
            last_of_day = [look for look in run.looks if look.day == 1][-1]
            args = {"brief": True, "as_of": iso(run.eod[1].t), "known_at": last_of_day.recorded_at, "detail": True}
            run.brief_known_at = await self.ask(session, "brief-known-at", args, run.eod[1].t)
