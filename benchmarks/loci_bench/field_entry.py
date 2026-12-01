"""T3 field missions' run-folder preparation and the server process (FIELD-MISSIONS.md §6, BUILD-PLAN §5, Module boundaries).

    python -m loci_bench.field_entry prepare RUN_DIR --scenario scenario.json --arm arm.json [--packages DIR]
    python -m loci_bench.field_entry serve RUN_DIR [--packages DIR]

`prepare` writes the run folder: scenario.json, arm.json and a run.json skeleton. run.json names the two neutral folders the
session uses (field_driver.neutral_dir): `frames_dir`, where the server saves each observation's frame (and where the loop's
`loci serve --files` and tape's `--frames` point), and `place_dir`, where `loci serve` creates the place (or tape keeps its notes). `prepare`
creates the frames folder (the loop's loci server checks it at start) and no place; after the session field_run moves both folders into
RUN_DIR. `serve` is the MCP server `claude -p` starts: the simulator (MuJoCo, or for `world.source == "recorded"` the package's route)
behind the session and its two tools, over stdio, the same in every arm; for an arm with loci it also starts the loop's own `loci serve
--producer loop` on the place and frames folders, and the session records each look through it (field_session, loop_record) while the
agent's own server (`--recorded`, field_driver.loci_argv) annotates on the same place (a pose-free source, field_arms.loci_role, has no loop: the
agent writes its looks; an arm with `look_notes` is refused over one at `prepare`, since no reply line would exist to carry). A recorded task's package is found under `--packages DIR`, else $LOCI_PACKAGES, else
field_replay.packages_root(); prepare writes the folder it used into run.json (`package_dir`), where serve reads it. It also writes
the run's `anchor`, the wall clock at preparation to the second: serve starts the simulator's world clock there (packet `time` is
the anchor plus `t_s`; a package's times are shifted so keyframe 0 is at the anchor), so the agent sees a world happening now.
A simulated task's odometry drifts by run.json's `drift` (metres per metre travelled; field_run writes it). A forced loss (run.json `loss`:
{"mode": "forced", "after": [steps]}) pauses the session after those observations; a recorded task with no steps listed pauses at
field_replay.loss_steps(package). Its imports are lazy, so field_run can import `prepare` without MuJoCo or the MCP SDK.
"""
from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path


def _recorded(scenario, packages: str | Path | None):
    """The package of a recorded task, None for a simulated one."""
    from . import field_replay, mission_package
    if scenario.world.get("source") != "recorded":
        return None
    return mission_package.load(field_replay.find(scenario.world["package"], packages))


def prepare(run_dir: str | Path, scenario, arm: dict, packages: str | Path | None = None, anchor: str | None = None) -> Path:
    """Write RUN_DIR (new: never an existing run) for one scenario and arm; returns RUN_DIR. ANCHOR: the world time of the run's
    start (default the wall clock now, to the second); tests pass one to keep the packets' `time` reproducible."""
    from . import field_arms, frame_log, stamps
    from .errors import BenchError
    from .field_driver import neutral_dir, posix
    from .field_types import ARM, RUN, SCENARIO

    if arm.get("look_notes") and field_arms.loci_role(arm, scenario) != field_arms.RECORDED:       # no loop records, so no reply line to carry
        raise BenchError("invalid_arm", "look_notes needs a source that reports a pose", where=f"{arm['name']}.look_notes",
                         allowed=["a source with a pose (the loop records each look)", "an arm without look_notes"])
    anchor = anchor or stamps.wall_clock()
    stamps.parse(anchor, "anchor")                              # a time the sims cannot read is refused before any folder is made
    package = _recorded(scenario, packages)
    run_dir = Path(run_dir).resolve()
    run_dir.mkdir(parents=True, exist_ok=False)
    neutral = neutral_dir(run_dir)
    shutil.rmtree(neutral / "place", ignore_errors=True)       # a leftover of a crashed run of this same path: the run folder is new
    shutil.rmtree(neutral / "frames", ignore_errors=True)
    frame_log.index_path(neutral / "frames").unlink(missing_ok=True)
    (neutral / "frames").mkdir(parents=True)
    (run_dir / SCENARIO).write_text(scenario.to_json() + "\n", encoding="utf-8")
    (run_dir / ARM).write_text(json.dumps(arm, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    (run_dir / RUN).write_text(json.dumps(
        {"template": scenario.template, "seed": scenario.seed, "arm": arm["name"], "steps": scenario.steps, "status": "prepared",
         "frames_dir": posix(neutral / "frames"), "place_dir": posix(neutral / "place"),
         "anchor": anchor,
         **({"package_dir": package.root.parent.as_posix()} if package else {})}, indent=1) + "\n", encoding="utf-8")
    return run_dir


def losses(meta: dict, package=None) -> list[int] | None:
    """The steps a forced loss follows, from run.json's `loss` (field_run writes it at prepare); None unless the mode is forced.
    A recorded task that lists none falls where its package's checkpoints are (field_replay.loss_steps)."""
    from . import field_replay
    loss = meta.get("loss") or {}
    if loss.get("mode") != "forced":
        return None
    return list(loss.get("after") or []) or (field_replay.loss_steps(package) if package else [])


def loop(arm: dict, meta: dict, scenario):
    """The loop's connection to loci, opened: a `loci serve --producer loop` on the run's neutral place and frames folders (loop_record), where
    the loop records the looks (field_arms.loci_role is `recorded`: an arm with loci over a source that reports a pose); None for any other
    run, a pose-free source included, where the agent writes its own looks. The place is made there, or found if the agent's server made it
    first."""
    from . import field_arms, loop_record

    if field_arms.loci_role(arm, scenario) != field_arms.RECORDED:
        return None
    return loop_record.Recorder(loop_record.serve_argv(meta["place_dir"], meta["frames_dir"])).open()


def serve(run_dir: str | Path, packages: str | Path | None = None) -> None:
    """Run the MCP server for RUN_DIR over stdio until the client closes it. In an arm with loci the session is the loop that records each
    look (field_session), through the connection `loop` opens before the first call."""
    from . import field_mcp, field_replay
    from .field_session import FieldSession
    from .field_types import ARM, RUN, SCENARIO, Scenario

    run_dir = Path(run_dir).resolve()
    scenario = Scenario.load(run_dir / SCENARIO)
    arm = json.loads((run_dir / ARM).read_text(encoding="utf-8"))
    meta = json.loads((run_dir / RUN).read_text(encoding="utf-8"))
    frames, anchor = meta.get("frames_dir"), meta.get("anchor")
    notes = bool(arm.get("look_notes"))
    recorder = loop(arm, meta, scenario)
    try:
        record = recorder.remember if recorder else None
        if scenario.world.get("source") == "recorded":
            package = _recorded(scenario, packages or meta.get("package_dir"))
            session = FieldSession(field_replay.ReplaySim(package, anchor=anchor), run_dir, frames, instantiate=field_replay.instantiate(package),
                                   losses=losses(meta, package), record=record, look_notes=notes)
        else:
            from .field_sim import FieldSim
            session = FieldSession(FieldSim(scenario, drift=meta.get("drift", 0.0), anchor=anchor), run_dir, frames, losses=losses(meta),
                                   record=record, look_notes=notes)
        field_mcp.serve(session)
    finally:
        if recorder:
            recorder.close()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("prepare", "serve"):
        command = commands.add_parser(name)
        command.add_argument("run_dir", type=Path)
        command.add_argument("--packages", type=Path, help="a recorded task's folder of packages ($LOCI_PACKAGES, else the default)")
        if name == "prepare":
            command.add_argument("--scenario", type=Path, required=True, help="a scenario.json")
            command.add_argument("--arm", type=Path, required=True, help="an arm.json")
    args = parser.parse_args(argv)
    if args.command == "serve":
        serve(args.run_dir, args.packages)
        return 0
    from .field_types import Scenario
    prepare(args.run_dir, Scenario.load(args.scenario), json.loads(args.arm.read_text(encoding="utf-8")), args.packages)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
