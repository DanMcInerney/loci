"""loci: a plug-and-play spatio-temporal memory for agents, over MCP.

    import loci
    mem = loci.open("~/.loci/home", create=True)
    mem.remember({"seen": [{"id": "new", "kind": "mug", "at": {"x": 1.0, "y": 2.0, "sigma_m": 0.2}}]})
    print(mem.recall({"what": "mug"}).text)

The agent says what it perceives and gives the sensor files and the robot's pose (`remember`: a look and what the agent judges about
it), asks (`recall`) and withdraws (`forget`). Every statement is kept with its time; what loci believes is derived from them and
never stored. See STORE.md and LEDGER-AND-MENTAL-MAP.md."""
from __future__ import annotations

from pathlib import Path

from .errors import LociError
from .memory import Memory, Reply

__version__ = "0.1.0"
__all__ = ["LociError", "Memory", "Reply", "create", "open"]


def open(path: str | Path, create: bool = True, files: str | Path | None = None, producer: str = "agent",
         model: str | None = None, recorded: bool = False) -> Memory:
    """Open the place at `path` (made when missing and `create` is true). `files` is the folder remember's file paths may read;
    `producer` and `model` say who writes; `recorded` opens it as the agent's side of a loop that records the looks (`remember`
    annotates a look the loop made)."""
    return Memory.open(path, create=create, files=files, producer=producer, model=model, recorded=recorded)


def create(path: str | Path, files: str | Path | None = None, producer: str = "agent", model: str | None = None,
           recorded: bool = False) -> Memory:
    """Make a new place; an existing one is refused."""
    return Memory.create(path, files=files, producer=producer, model=model, recorded=recorded)
