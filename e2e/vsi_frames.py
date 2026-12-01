"""The VSI tier's frames found again through an arm's tools (LEDGER-AND-MENTAL-MAP §7, free checks; e2e/frames_check.py has the lookups).

    uv run --group e2e --group vsi python e2e/vsi_frames.py        plays the vsi-smoke and prints, per question family, how many questions' frames were found

After the vsi-smoke (the scripted pose-free agent through the field server, `vsi_bench.run`), each run's folder holds what the arm kept
(`place/` with the notes or the ledger, `frames/` with the frames and their index). The scripted agent then opens the arm's real server over
a copy of it (the loci arm's agent's server in its role: `--recorded` with no files folder for a posed home, where the loop put every frame in the
place; the default role over the run's frames for a pose-free video, whose agent wrote its looks) and looks up every frame a question rests on by
the time its packet showed it: `recall looks` then `view` in the loci arm,
`frames` in the tape arm, each frame back byte for byte as the field server served it. The frames a question rests on are the video's own:
for a posed home, the frames where the objects its text names are `seen` in the package's visibility rows (the grader's, standing in for
the judgement no pixel-free script can make); for a floor video, and for a question that names none, every keyframe."""
from __future__ import annotations

import re
import shutil
import sys
import tempfile
from pathlib import Path

from frames_check import Need, table, tally, through_loci, through_tape
from loci_stdio import connect, run, serve_argv

from loci_bench import field_arms, field_grade, field_replay, mission_package

ARM_DIR = "{plan}/runs/{task}-s0/{arm}"


def served(run_dir: Path) -> list[tuple[str, str, bytes]]:
    """The frames the field server delivered in a run, in step order: (the packet's `frame`, its `time`, the file's bytes)."""
    delivered = field_grade.delivered(field_grade.transcript(run_dir / "transcript.jsonl"))
    packets = [packet for _, (_, packet) in sorted(delivered.items()) if packet.get("frame")]
    return [(p["frame"], p["time"], (run_dir / "frames" / p["frame"]).read_bytes()) for p in packets]


def evidence(package: mission_package.Package, text: str) -> list[int]:
    """The keyframes a question rests on: where a posed home's objects named in TEXT are `seen`, else every keyframe."""
    every = list(range(len(package.frames)))
    names = {name.lower(): obj["id"] for obj in package.truth.get("objects", []) for name in obj.get("names", [])}
    wanted = {obj_id for name, obj_id in names.items() if re.search(rf"\b{re.escape(name)}s?\b", text.lower())}
    seen = [row["index"] for row in package.visibility if any(v["id"] in wanted and v.get("seen", True) for v in row.get("visible", []))]
    return seen or every


async def lookups(run_dir: Path, package: mission_package.Package, arm: str, work: Path) -> list[Need]:
    """Open ARM's real server over what RUN_DIR kept and look up every question's frames."""
    shown = served(run_dir)
    needs = [Need(q["id"], q["family"], [shown[k][:2] for k in evidence(package, q["text"])]) for q in package.questions]
    bytes_of = {label: data for label, _, data in shown}
    if arm == "loci":
        place = work / "place"
        shutil.copytree(run_dir / "place", place)
        recorded = field_arms.loci_role({"loci": True}, field_replay.scenario(package)) == field_arms.RECORDED
        argv, finder = (serve_argv(place, recorded=True) if recorded else serve_argv(place, run_dir / "frames")), through_loci
    else:
        argv, finder = [sys.executable, "-m", "loci_bench.tape", "serve", str(work / "place"), "--frames", str(run_dir / "frames")], through_tape
    cache: dict[str, bool] = {}
    async with connect(argv) as session:
        for need in needs:
            for label, time in need.frames:
                need.found[label] = await finder(session, label, time, bytes_of, cache)
    return needs


def check(out: Path, packages: Path, task: str, arm: str) -> list[Need]:
    """The needs of one smoke task's questions in one arm's run, found or not."""
    package = mission_package.load(packages / task)
    with tempfile.TemporaryDirectory(prefix="vsi-frames-") as work:
        plan = "loop" if arm != "context" else "context"
        return run(lookups(out / ARM_DIR.format(plan=plan, task=task, arm=arm), package, arm, Path(work)))


def main() -> int:
    import vsi_played

    from loci_bench import vsi_bench
    played = vsi_played.smoke()
    found: dict[str, list[Need]] = {"loci": [], "tape": []}
    for task in vsi_bench.choose(vsi_played.SUBSET, "vsi-smoke"):
        for arm in found:
            found[arm] += check(played.out, played.packages, task["id"], arm)
    for arm, needs in found.items():
        print(table(f"vsi-smoke, {arm} ({'recall looks, then view' if arm == 'loci' else 'frames'})", tally(needs)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
