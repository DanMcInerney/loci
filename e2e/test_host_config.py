"""Model-free: the install lines a host is given (`contract.INSTALL`) parse, and the server they name starts. No host CLI is run
(BUILD-PLAN §7.4): the launcher `uvx --from "<package>" loci` is swapped for this interpreter running `loci.cli`, and the place
`~/.loci/home` for a temporary one, so what runs is the line's `serve <path>` against this checkout.

    uv run --group e2e --group dev pytest e2e/test_host_config.py -q"""
from __future__ import annotations

import shlex
import sys
from pathlib import Path

from loci_stdio import connect, run

from loci import contract

HOME = "~/.loci/home"


def parse(host: str, line: str) -> list[str]:
    """The command of `<host> mcp add loci -- <command...>`, after checking the line's form."""
    words = shlex.split(line)
    assert words[:5] == [host, "mcp", "add", "loci", "--"], line
    return words[5:]


async def start(argv: list[str], place: Path) -> tuple[set[str], str | None, bool]:
    """The tool names and the instructions the server at `argv` serves, and whether it had created `place`."""
    async with connect(argv) as session:
        return {tool["name"] for tool in session.tools}, session.instructions, (place / "place.json").exists()


def test_the_install_lines_name_the_host_the_server_and_the_place():
    # Contract: one line a host, `<host> mcp add loci -- uvx --from "<package>" loci serve <place>`, the same place for both.
    assert set(contract.INSTALL) == {"claude", "codex"}
    for host, line in contract.INSTALL.items():
        command = parse(host, line)
        assert command[:2] == ["uvx", "--from"] and "[mcp]" in command[2], command
        assert command[3:] == ["loci", "serve", HOME], command


def test_each_install_line_starts_a_server_that_creates_its_place_and_serves_the_core(tmp_path):
    # Contract: the line's server, started as written but for the launcher and the place, creates the place folder, lists the
    # four tools (remember, recall, view and forget: the same whether or not there is a --files) and serves exactly the core text.
    for host, line in contract.INSTALL.items():
        command = parse(host, line)
        place = tmp_path / host / "home"
        argv = [sys.executable, "-m", "loci.cli", *(str(place) if word == HOME else word for word in command[4:])]
        assert argv[3:5] == ["serve", str(place)]

        tools, instructions, created = run(start(argv, place))
        assert tools == {"remember", "recall", "view", "forget"}, host
        assert instructions == contract.core(), host
        assert created, host
