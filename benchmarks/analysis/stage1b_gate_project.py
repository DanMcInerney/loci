"""Stage 1b's free gate, part 2: project compactions a case and input tokens a case for each variant against `tape`, with the relation stage 1's
19 cases support (benchmarks/analysis/stb_stage1_growth.py and stb_stage1_room.py): compactions follow growth a frame over room (room =
the prompt that triggers a compaction less the floor after one); input tokens follow requests times the mean prompt.

    python gate_project.py FOOTPRINT_TAPE FOOTPRINT_STAGE1 NAME=FOOTPRINT ...      (footprints in tokens over `none`, from gate_probe.py)

Calibration from stage 1 (measured): `tape` growth 647 a frame, floor 6,143, top 23,894, 177 requests a case, mean prompt 14,237;
stage 1 `loci` growth 863, floor 8,360, top 24,000, 319 requests (140 of them remembers), mean prompt 15,674; 137 frames a case.
A variant: frame 513 + reads and answers (loci's 113, or `tape`'s 134) + w x 231 (an annotation call: stage 1's remember); its floor is
`tape`'s plus its footprint difference plus a summary term s (0 to loci's unexplained 588); requests 179 + 137 w; mean prompt from the
floor and top with stage 1's own ratio of measured mean to the midpoint.
"""
import sys

T = {"growth": 647, "floor": 6143, "top": 23894, "requests": 177, "mean": 14237}
L = {"growth": 863, "floor": 8360, "top": 24000, "requests": 319, "mean": 15674}
FRAMES, CALL = 137, 231
MID_RATIO = (T["mean"] / ((T["floor"] + T["top"]) / 2) + L["mean"] / ((L["floor"] + L["top"]) / 2)) / 2


def project(footprint: float, tape_footprint: float, stage1_footprint: float, w: float, reads: float, s: float) -> tuple[float, float]:
    growth = 513 + reads + w * CALL
    floor = T["floor"] + (footprint - tape_footprint) + s
    room = 23950 - floor
    compactions = (growth / room) / (T["growth"] / (T["top"] - T["floor"]))
    requests = 179 + FRAMES * w
    mean = MID_RATIO * (floor + 23950) / 2
    tokens = requests * mean / (T["requests"] * T["mean"])
    return compactions, tokens


def main() -> None:
    tape_fp, stage1_fp = float(sys.argv[1]), float(sys.argv[2])
    unexplained = (L["floor"] - T["floor"]) - (stage1_fp - tape_fp)
    print(f"calibration: stage 1's floor exceeds tape's by {L['floor'] - T['floor']} tokens, its footprint by {stage1_fp - tape_fp:.0f}: "
          f"a summary term up to {unexplained:.0f}")
    check = project(stage1_fp, tape_fp, stage1_fp, 140 / 137, 113, unexplained)
    print(f"check, stage 1 itself (w 1.02, reads 113, s {unexplained:.0f}): compactions {check[0]:.2f}x tape (observed 1.58), tokens {check[1]:.2f}x "
          f"(observed {5.00 / 2.52:.2f} by the session logs)")
    print("variant      w     compactions x tape (s 0 .. s max; reads 113 / 134)      input tokens x tape")
    for spec in sys.argv[3:]:
        name, fp = spec.split("=")
        for w in (0.02, 0.05, 0.10):
            cells = [project(float(fp), tape_fp, stage1_fp, w, reads, s) for reads in (113, 134) for s in (0, unexplained)]
            comps = [c for c, _ in cells]
            toks = [t for _, t in cells]
            print(f"{name:10s} {w:4.2f}   {min(comps):.2f} .. {max(comps):.2f}                                        {min(toks):.2f} .. {max(toks):.2f}")


if __name__ == "__main__":
    main()
