"""Play a world with the agents of the stage 2 admission, through real servers: the one entry the table script and the e2e test share.

`play(world, folder, agents)` perceives the world once, draws its questions, and for each agent starts that agent's own real server (loci:
`loci serve`; tape: `loci_bench.tape serve`), hands it the shared perceptions (a `Feed`: the looks and the mission's frame, never the
truth) to write, and asks it every question with the budget. It returns `Played`: the log (with the truth, for grading), the questions
and each agent's outcomes with what it wrote.

The tape agents (no one of them is the comparator: how much a tape agent writes against the window decides what it can read back, so the
table gives the verdict against each): `tape` writes a digest every pass and reads `notes` back through the real tool's 6,000
characters; `tape-daily` writes a digest a day; `tape-daily-3k` is that agent reading half the window (a world whose record is twice as
large); `tape-file` reads its whole notes file (which `tape` does not offer)."""
from __future__ import annotations

from contextlib import AbstractAsyncContextManager
from dataclasses import dataclass
from pathlib import Path

from families import Question, generate
from families_agents import Outcome, run_questions
from families_loci import LociAgent
from families_perception import Log, perceive
from families_tape import TapeAgent
from loci_stdio import run
from worlds import World

TAPE = {"tape": {}, "tape-daily": {"digest": "day"}, "tape-daily-3k": {"digest": "day", "read": "file", "window": 3_000},
        "tape-file": {"read": "file"}}
AGENTS = ("loci", *TAPE)                               # the order the table prints them


def make(name: str, log: Log, folder: Path) -> AbstractAsyncContextManager:
    """The agent `name` over its own server in `folder`, having written the perceptions of `log`."""
    return LociAgent.open(log.feed(), folder) if name == "loci" else TapeAgent.open(log.feed(), folder, name=name, **TAPE[name])


@dataclass
class Played:
    log: Log
    questions: list[Question]
    outcomes: dict[str, list[Outcome]]
    wrote: dict[str, dict]                              # per agent: its writes while it perceived, their characters, and its replies' characters


async def _play(world: World, folder: Path, agents: tuple[str, ...]) -> Played:
    log = perceive(world)
    questions = generate(log)
    outcomes, wrote = {}, {}
    for name in agents:
        async with make(name, log, folder / name) as agent:
            wrote[name] = {"writes": agent.writes, "chars": agent.written_chars, "reply_chars": agent.reply_chars, "looks": len(log.perceptions)}
            outcomes[name] = await run_questions(agent, log, questions)
    return Played(log, questions, outcomes, wrote)


def play(world: World, folder: Path, agents: tuple[str, ...] = AGENTS) -> Played:
    """Every agent in `agents` plays `world` once, each in its own folder under `folder`."""
    return run(_play(world, folder, agents))
