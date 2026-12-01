"""A stand-in for `loci serve` for the truth tests: no loci memory needed."""
from __future__ import annotations

from collections.abc import AsyncIterator, Callable
from contextlib import AbstractAsyncContextManager, asynccontextmanager

from loci_stdio import Result

from loci import claims

SessionFactory = Callable[[], AbstractAsyncContextManager]


class StubSession:
    """Answers `remember` like a server would at the contract's edges, with none of loci's beliefs: handles for what was seen,
    spaces made from unknown names, `unknown_thing` for a handle-shaped id it never gave, and a `possible_same` hint whenever a
    thing is written "new" with the kind of one it already has. Every other call returns an empty answer."""

    def __init__(self) -> None:
        self.things: dict[str, str] = {}          # handle -> kind
        self.by_name: dict[str, str] = {}
        self.requests: list[dict] = []

    def _resolve(self, ref: str, where: str, created: list[dict], kind: str | None = None) -> str:
        key = " ".join(ref.split()).casefold()
        if key in self.things:
            return key
        if claims.is_handle(key):
            raise AssertionError(f"unknown_thing at {where}: {ref}")
        if key not in self.by_name:
            handle = claims.new_handle(key, set(self.things))
            self.things[handle], self.by_name[key] = kind or key, handle
            created.append({"handle": handle, "name": ref, "from": where})
        return self.by_name[key]

    async def call(self, tool: str, arguments: dict) -> Result:
        if tool != "remember":
            return Result("stub", {"form": "stub", "items": [], "more": 0, "now": "", "path": [], "open": True}, None)
        self.requests.append(arguments)
        created: list[dict] = []
        self._resolve(arguments["region"], "region", created)
        handles, hints, ids = [], [], set()
        for i, item in enumerate(arguments.get("seen", ())):
            for key in ("in", "on"):
                if key in item:
                    self._resolve(item[key], f"seen[{i}].{key}", created)
            for ref in item.get("connects", ()):
                self._resolve(ref, f"seen[{i}].connects", created)
            if item["id"] == "new":
                same_kind = [h for h, k in self.things.items() if k == item["kind"]]
                handle = claims.new_handle(item["kind"], set(self.things))
                self.things[handle] = item["kind"]
                if same_kind:
                    hints.append({"hint": "possible_same", "a": handle, "b": same_kind[0], "why": "stub"})
            else:
                handle = self._resolve(item["id"], f"seen[{i}].id", created, item.get("kind"))
            assert handle not in ids, f"duplicate_in_seen {item['id']}"
            ids.add(handle)
            handles.append(handle)
        for entry in arguments.get("not_seen", ()):
            if "in" in entry:
                self._resolve(entry["in"], "not_seen.in", created)
        for key in ("same", "different"):
            for a, b in arguments.get(key, ()):
                assert self._resolve(a, key, created) != self._resolve(b, key, created), f"same_thing {a}"
        data = {"observation": f"r-{len(self.requests):04d}", "time": arguments["time"], "recorded_at": f"{arguments['time'][:-1]}.000001Z",
                "handles": handles, "created": created, "changes": [], "hints": hints, "conflicts": []}
        return Result("stub", data, None)


def stub_factory() -> tuple[StubSession, SessionFactory]:
    """One stub session shared by every `async with`, so a restart keeps what the stub learned."""
    stub = StubSession()

    @asynccontextmanager
    async def factory() -> AsyncIterator[StubSession]:
        yield stub

    return stub, factory
