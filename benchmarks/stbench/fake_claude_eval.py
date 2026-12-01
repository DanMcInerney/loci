"""Run `stbench eval claude:<model> ARGS...` with the benchmark's own fake Claude command in place of `claude` (free: no model).

    uv run python fake_claude_eval.py FAKE_CLAUDE_CLI FAKE_DIR PLAN.json ARGS...      (in a SpatiotemporalBench checkout)

`FAKE_CLAUDE_CLI` is the checkout's `tests/claude_cli_fake.py`; `FAKE_DIR` is the folder it keeps its record in and `PLAN.json` its
per-turn plan (`FAKE_CLAUDE_DIR` and `FAKE_CLAUDE_PLAN`). It replaces the benchmark's one seam for the transport
(`cmd_claude.make_claude`) as the benchmark's own tests do, because the real seam, a `claude` on PATH, cannot be a `.cmd` shim on
Windows (`claude_exec.Claude.prepare` refuses one). Used by e2e/test_stbench_plug.py, which runs it inside the checkout."""
from __future__ import annotations

import sys

from stbench import cli, cmd_claude
from stbench.claude_exec import Claude


def main(argv: list[str]) -> int:
    fake, home, plan, *rest = argv
    env = {"FAKE_CLAUDE_DIR": home, "FAKE_CLAUDE_PLAN": plan}
    cmd_claude.make_claude = lambda model, reasoning, **given: Claude(
        model, reasoning=reasoning, command=[sys.executable, fake], env=env, **given)
    return cli.main(["eval", *rest])


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
