"""Write the memory SPEC that runs an arm on SpatiotemporalBench (`stbench eval claude:<model>|codex:<model> --memory SPEC`).

    uv run python benchmarks/stbench/spec.py OUT.json [--arm loci|loci-s1|tape]

The arms (LEDGER-AND-MENTAL-MAP §7; AFTER-THE-KILL-RULE.md §10.2) differ only in the memory attached; `none` is the reference agent with no SPEC.
- `loci` (stage 1b): the loop records and the agent annotates. This checkout's interpreter running `loci serve {store} --recorded`, the
  agent's server (the lean tools and core), and the frames feed started with `--record {store}`, which keeps the frames the agent has been
  served in `{store}-frames` and records each as a look through its own `loci serve --producer loop` on the same place. `{model}` is the
  model id for the runs table. The agent's server has no files folder: the place holds every look's frames.
- `loci-s1` (stage 1, kept to rerun it): the agent writes every look. `loci serve {store} --files {store}-frames --model {model}`, over
  the frames the plain feed copies.
- `tape`: the same interpreter running `loci_bench.tape`, the two-tool baseline (frames and notes), over the same frames folder.
All have the frames feed as `sense` (frames_feed.py: it copies each frame as the benchmark serves it, records it in the loci arm, and answers
`{}`), and none has a `prompt` or a `carry`: what the server's own instructions say is all the agent is told of its memory, and nothing the
feed does reaches the model. `{store}-frames` is a sibling of the store in the case's state folder; it holds only frames already served,
so the rule that a memory server reads nothing beyond its store holds in spirit (the held-out truth is not there). The benchmark starts the
feed (`start`, before anything is sent to the model) before it starts the agent's server, so in the loci arm the loop's server makes the
store and the agent's opens it; the place is safe to create from two processes at once all the same. It needs a benchmark checkout whose
`--memory` takes a SPEC without a `prompt` (branch `claude/memory-prompt-optional` of SpatiotemporalBench, or main once that is merged)."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

FEED = Path(__file__).resolve().with_name("frames_feed.py")
ARMS = ("loci", "loci-s1", "tape")


def spec(python: Path, arm: str = "loci") -> dict:
    """The SPEC of ARM run by the interpreter PYTHON. Both loci arms are named `loci`: that is the server's name, which the model's tools
    carry (`mcp__loci__remember`)."""
    py = str(python)
    sense = [py, str(FEED), "{store}-frames"]
    if arm == "loci":
        return {"name": "loci", "serve": [py, "-m", "loci.cli", "serve", "{store}", "--recorded", "--model", "{model}"],
                "sense": [*sense, "--record", "{store}"]}
    if arm == "loci-s1":
        return {"name": "loci", "serve": [py, "-m", "loci.cli", "serve", "{store}", "--files", "{store}-frames", "--model", "{model}"],
                "sense": sense}
    if arm == "tape":
        return {"name": "tape", "serve": [py, "-m", "loci_bench.tape", "serve", "{store}", "--frames", "{store}-frames"], "sense": sense}
    raise ValueError(f"no arm {arm!r}: the arms with a SPEC are {list(ARMS)} (none is the reference agent, with no SPEC)")


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(prog="spec.py", description=__doc__.splitlines()[0])
    parser.add_argument("out", type=Path)
    parser.add_argument("--arm", choices=ARMS, default="loci")
    args = parser.parse_args(argv)
    args.out.write_text(json.dumps(spec(Path(sys.executable), args.arm), indent=1) + "\n", encoding="utf-8")
    print(args.out)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
