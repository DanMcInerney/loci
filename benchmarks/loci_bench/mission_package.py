"""A mission scenario package (MISSION-TESTS.md §3): what every scenario compiles to, and its checker.

    <pkg>/scenario.json    {"id", "source", "mission", "pose_frame", "frames": N, "camera": {w,h,fx,fy,cx,cy}}
    <pkg>/frames.jsonl     agent-facing, one per keyframe: {"index", "time", "t_s", "image", "pose", "camera"}
    <pkg>/truth.json       grader-only: {"objects": [{"id","kind","names","size_m","track"}], "camera_path", "extra"}
    <pkg>/visibility.jsonl grader-only, one per keyframe: {"index", "visible": [{"id","box","pixels","range_m"}]}
    <pkg>/questions.jsonl  {"id","family","after_frame","text","kind","options"?,"truth","unit"?,"source"}

A frame's `pose` and `camera` may be null (the floor of a pose-free source such as a plain video, benchmarks/missions/vsi-tier-plan.md
§3; scenario.json's `camera` may then be null too), and scenario.json may declare `losses`: the keyframes whose view is followed by a
forced loss of the agent's context (field_replay.loss_steps takes them before its one-before-each-checkpoint rule).

`load` reads a package and gives each question its checkpoint's time (`checkpoint_t_s`, frames[after_frame].t_s) and
the package's keyframe interval (`keyframe_interval_s`, the median t_s gap: last_seen's floor) when the row does not;
a last_seen row also gets `keyframe_gap_s`, the larger gap from its truth's keyframe to a neighbour (its coverage tolerance);
`validate` lists what breaks the contract, never raising for content: truth never enters frames.jsonl (its keys, or an
object's id or name in its text), each question's after_frame is a keyframe, every image exists. Grader-only, never in
an agent-facing message: truth.json, visibility.jsonl, and every scenario.json key but `mission` (`notes` holds truth).
A visibility entry's `seen` (false: under 300 px or cut by the image edge) is read as true when absent. Optional fields
the runners read: a question's `subject` (the words naming its thing, which the T0 oracle otherwise reads from its
text); scenario.json's `up` ("+z"), the pose frame's up axis, which the feed writes on each pose.

A package with more than LONG_FRAMES keyframes is a long test (the 400-keyframe flights): it runs only by hand, and
`refuse_long` is the one check the tools that start runs (T0, T1, T2's plan) make before they stage or write anything."""
from __future__ import annotations

import json
import math
import re
from collections.abc import Iterable
from dataclasses import dataclass
from itertools import pairwise
from pathlib import Path
from typing import Any

from . import mission_score, stamps
from .errors import BenchError

FILES = ("scenario.json", "frames.jsonl", "truth.json", "visibility.jsonl", "questions.jsonl")
FRAME_KEYS = {"index", "time", "t_s", "image", "pose", "camera"}
POSE_KEYS = {"position_m", "rotation_xyzw"}
CAMERA_KEYS = {"w", "h", "width", "height", "fx", "fy", "cx", "cy"}
KINDS = ("number", "choice")
SOURCES = ("vsi", "generated")
LONG_FRAMES = 100                    # a package with more keyframes than this is a long test, run only by hand


@dataclass
class Package:
    id: str
    source: str
    mission: str
    pose_frame: str
    camera: dict
    frames: list[dict]
    truth: dict
    visibility: list[dict]
    questions: list[dict]
    root: Path
    scenario: dict

    def image(self, index: int) -> Path:
        return self.root / self.frames[index]["image"]

    @property
    def start(self) -> float:
        """Unix seconds of keyframe 0: t_s counts from here."""
        return stamps.seconds(stamps.parse(self.frames[0]["time"], "frames[0].time")) - float(self.frames[0]["t_s"])

    @property
    def up(self) -> str | None:
        return self.scenario.get("up")

    @property
    def losses(self) -> list[int]:
        """The forced-loss steps scenario.json declares (empty: none)."""
        found = self.scenario.get("losses")
        return sorted({int(v) for v in found}) if isinstance(found, list) else []

    def question(self, qid: str) -> dict:
        return next(q for q in self.questions if q["id"] == qid)


def camera(value: dict | None) -> dict:
    """A camera as loci writes it: width, height, fx, fy, cx, cy (the contract's w and h are accepted); {} for none."""
    if not value:
        return {}
    out = {"width": value.get("width", value.get("w")), "height": value.get("height", value.get("h"))}
    return out | {k: value[k] for k in ("fx", "fy", "cx", "cy") if k in value}


def _json(path: Path) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise BenchError("invalid_package", f"unreadable: {error}", where=str(path),
                        allowed=["a package in MISSION-TESTS.md §3's format"]) from None


def _lines(path: Path) -> list[dict]:
    try:
        text = path.read_text(encoding="utf-8")
        return [json.loads(line) for line in text.splitlines() if line.strip()]
    except (OSError, ValueError) as error:
        raise BenchError("invalid_package", f"unreadable: {error}", where=str(path),
                        allowed=["one JSON object per line"]) from None


def _gap_at(frames: list[dict], t_s: float) -> float | None:
    """The larger of the gaps from the keyframe nearest `t_s` to its neighbours (last_seen's coverage tolerance: the truth is
    known only to a keyframe, and keyframes are not evenly spaced); None when the package has fewer than two keyframes."""
    times = [f["t_s"] for f in frames if _finite(f.get("t_s"))]
    if len(times) < 2:
        return None
    i = min(range(len(times)), key=lambda k: abs(times[k] - t_s))
    gaps = [abs(times[j] - times[i]) for j in (i - 1, i + 1) if 0 <= j < len(times)]
    return round(max(gaps), 6)


def load(pkg_dir: str | Path) -> Package:
    """The package in `pkg_dir`, read as it is (validate says whether it keeps the contract)."""
    root = Path(pkg_dir).resolve()
    missing = [name for name in FILES if not (root / name).is_file()]
    if missing:
        raise BenchError("invalid_package", f"missing {missing}", where=str(root), allowed=list(FILES))
    scenario = _json(root / "scenario.json")
    frames = sorted(_lines(root / "frames.jsonl"), key=lambda f: f.get("index", 0))
    questions = _lines(root / "questions.jsonl")
    gaps = sorted(b["t_s"] - a["t_s"] for a, b in pairwise(frames) if _finite(a.get("t_s")) and _finite(b.get("t_s")))
    for question in questions:
        after = question.get("after_frame")
        if "checkpoint_t_s" not in question and isinstance(after, int) and 0 <= after < len(frames):
            question["checkpoint_t_s"] = float(frames[after]["t_s"])
        if "keyframe_interval_s" not in question and gaps:
            question["keyframe_interval_s"] = round(gaps[len(gaps) // 2], 6)
        if question.get("family") == "last_seen" and "keyframe_gap_s" not in question and _finite(question.get("truth")):
            question["keyframe_gap_s"] = _gap_at(frames, float(question["truth"]))
    return Package(str(scenario.get("id", root.name)), str(scenario.get("source", "")), str(scenario.get("mission", "")),
                   str(scenario.get("pose_frame", "")), camera(scenario.get("camera") or {}), frames,
                   _json(root / "truth.json"), sorted(_lines(root / "visibility.jsonl"), key=lambda v: v.get("index", 0)),
                   questions, root, scenario)


def packages(folder: str | Path) -> list[Path]:
    """The package folders under `folder` (itself, when it is one), in name order."""
    folder = Path(folder)
    if (folder / "scenario.json").is_file():
        return [folder]
    return sorted(p.parent for p in folder.glob("*/scenario.json"))


def keyframes(pkg_dir: str | Path) -> int:
    """A package's keyframe count, without loading it: the larger of scenario.json's `frames` and the rows of frames.jsonl,
    so a mislabelled scenario cannot slip a long package past the check."""
    root = Path(pkg_dir)
    try:
        n = json.loads((root / "scenario.json").read_text(encoding="utf-8")).get("frames")
    except (OSError, ValueError, AttributeError):
        n = None
    try:
        rows = sum(1 for line in (root / "frames.jsonl").read_text(encoding="utf-8").splitlines() if line.strip())
    except OSError:
        rows = 0
    return max(n if isinstance(n, int) and not isinstance(n, bool) else 0, rows)


def refuse_long(packages: Iterable[str | Path], allowed: bool, where: str, how: list[str] | None = None) -> None:
    """Raise manual_only when any of `packages` is long (over LONG_FRAMES keyframes) and `allowed` (--long) is not set.
    `how` replaces the default `allowed` for a caller with no --long of its own (a T2 run)."""
    long = [f"{Path(p).name} ({n} keyframes)" for p in packages if (n := keyframes(p)) > LONG_FRAMES]
    if long and not allowed:
        raise BenchError("manual_only", f"{', '.join(long)}: over {LONG_FRAMES} keyframes, a long test, which runs only by hand "
                        "(never as a routine check, a follow-up or a measurement of a change)", where=where,
                        allowed=how or ["--long, when asked to run the long tests by hand", f"packages of at most {LONG_FRAMES} keyframes"])


def _finite(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def _vector(value: Any, n: int) -> bool:
    return isinstance(value, list) and len(value) == n and all(_finite(v) for v in value)


def mentions(text: str, word: str) -> bool:
    """Whether `text` holds `word` whole (case-folded; not inside a longer name such as chair-1b3c for chair-1)."""
    return re.search(rf"(?<![\w-]){re.escape(word.lower())}(?![\w-])", text.lower()) is not None


def _words(truth: dict) -> set[str]:
    """Truth's object ids and names that could leak through agent-facing text: four characters or more, with a letter."""
    words = set()
    for item in truth.get("objects") or []:
        for word in [item.get("id"), *(item.get("names") or [])]:
            if isinstance(word, str) and len(word) >= 4 and re.search("[A-Za-z]", word):
                words.add(word.lower())
    return words


def _frames(package: Package, problems: list[str]) -> None:
    n = package.scenario.get("frames")
    if n != len(package.frames):
        problems.append(f"scenario.frames is {n!r} but frames.jsonl has {len(package.frames)} rows")
    times = []
    for i, frame in enumerate(package.frames):
        where = f"frames.jsonl[{i}]"
        if extra := set(frame) - FRAME_KEYS:
            problems.append(f"{where}: keys {sorted(extra)} are not agent-facing (allowed {sorted(FRAME_KEYS)})")
        if frame.get("index") != i:
            problems.append(f"{where}: index {frame.get('index')!r}, expected {i}")
        try:
            stamps.parse(frame.get("time"), f"{where}.time")
        except BenchError:
            problems.append(f"{where}: time {frame.get('time')!r} is not an ISO 8601 time with a zone")
        if not _finite(frame.get("t_s")):
            problems.append(f"{where}: t_s is not a number")
        else:
            times.append(frame["t_s"])
        pose = frame.get("pose")
        if pose is not None and (not isinstance(pose, dict) or set(pose) != POSE_KEYS or not _vector(pose.get("position_m"), 3)
                                 or not _vector(pose.get("rotation_xyzw"), 4)):
            problems.append(f"{where}: pose needs position_m [3] and rotation_xyzw [4], nothing else (or null)")
        cam = frame.get("camera")
        if cam is not None and (not isinstance(cam, dict) or set(cam) - CAMERA_KEYS or not all(_finite(v) for v in camera(cam).values())
                                or len(camera(cam)) != 6):
            problems.append(f"{where}: camera needs w (or width), h (or height), fx, fy, cx, cy (or null)")
        image = frame.get("image")
        if not isinstance(image, str) or Path(image).is_absolute() or not image.lower().endswith(".png"):
            problems.append(f"{where}: image is a relative .png path")
        elif not (package.root / image).is_file():
            problems.append(f"{where}: image {image} does not exist")
    if any(b <= a for a, b in pairwise(times)):
        problems.append("frames.jsonl: t_s must increase from keyframe to keyframe")
    text = (package.root / "frames.jsonl").read_text(encoding="utf-8")
    leaked = sorted(word for word in _words(package.truth) if mentions(text, word))
    if leaked:
        problems.append(f"frames.jsonl: truth's object ids or names appear in agent-facing text: {leaked[:10]}")


def _truth(package: Package, problems: list[str]) -> set[str]:
    objects = package.truth.get("objects")
    if not isinstance(objects, list):
        problems.append("truth.json: objects is a list")
        return set()
    ids = [o.get("id") for o in objects if isinstance(o, dict)]
    if len(set(ids)) != len(objects):
        problems.append("truth.json: every object has a unique id")
    for i, item in enumerate(o for o in objects if isinstance(o, dict)):
        track = item.get("track")
        if not isinstance(item.get("kind"), str) or not item["kind"]:
            problems.append(f"truth.objects[{i}]: kind is a word")
        if not isinstance(track, list) or not track or not all(
                isinstance(p, dict) and _finite(p.get("t_s")) and _vector(p.get("position_m"), 3) for p in track):
            problems.append(f"truth.objects[{i}]: track is a non-empty list of {{t_s, position_m}}")
    return set(ids)


def _visibility(package: Package, ids: set[str], problems: list[str]) -> None:
    if [v.get("index") for v in package.visibility] != list(range(len(package.frames))):
        problems.append("visibility.jsonl: one row per keyframe, index 0..N-1")
    width, height = package.camera.get("width") or 0, package.camera.get("height") or 0
    for row in package.visibility:
        for j, seen in enumerate(row.get("visible") or []):
            where = f"visibility[{row.get('index')}].visible[{j}]"
            if seen.get("id") not in ids:
                problems.append(f"{where}: id {seen.get('id')!r} is no truth object")
            box = seen.get("box")
            if not _vector(box, 4) or not (box[0] < box[2] and box[1] < box[3]) or box[2] <= 0 or box[3] <= 0 \
                    or (width and box[0] >= width) or (height and box[1] >= height):
                problems.append(f"{where}: box is [u0, v0, u1, v1] inside the image")
            if seen.get("range_m") is not None and (not _finite(seen["range_m"]) or seen["range_m"] <= 0):
                problems.append(f"{where}: range_m is a positive number or null")
            if "seen" in seen and not isinstance(seen["seen"], bool):
                problems.append(f"{where}: seen is a boolean")


def _questions(package: Package, problems: list[str]) -> None:
    ids = [q.get("id") for q in package.questions]
    if len(set(ids)) != len(ids):
        problems.append("questions.jsonl: ids are unique")
    for q in package.questions:
        where = f"question {q.get('id')!r}"
        after = q.get("after_frame")
        if not isinstance(after, int) or isinstance(after, bool) or not 0 <= after < len(package.frames):
            problems.append(f"{where}: after_frame {after!r} is not a keyframe index 0..{len(package.frames) - 1}")
        if not isinstance(q.get("family"), str) or not q["family"] or not isinstance(q.get("text"), str) or not q["text"].strip():
            problems.append(f"{where}: family and text are non-empty")
        if q.get("source") not in SOURCES:
            problems.append(f"{where}: source is one of {list(SOURCES)}")
        if q.get("kind") == "choice":
            options = q.get("options")
            if not isinstance(options, list) or len(options) < 2 or mission_score.option(q.get("truth"), options) is None:
                problems.append(f"{where}: a choice has two or more options and its truth names one of them (its text or letter)")
        elif q.get("kind") == "number":
            if not _finite(q.get("truth")):
                problems.append(f"{where}: a number's truth is a finite number")
        else:
            problems.append(f"{where}: kind is one of {list(KINDS)}")


def validate(pkg_dir: str | Path) -> list[str]:
    """What breaks the package contract, in words; an empty list when nothing does."""
    try:
        package = load(pkg_dir)
    except BenchError as error:
        return [f"{error.where}: {error.message}"]
    problems: list[str] = []
    posed = any(f.get("pose") is not None for f in package.frames)
    for key in ("id", "source", "mission", *(("pose_frame",) if posed else ())):
        if not isinstance(package.scenario.get(key), str) or not package.scenario[key]:
            problems.append(f"scenario.json: {key} is non-empty text")
    if package.camera and (len(package.camera) != 6 or not all(_finite(v) for v in package.camera.values())):
        problems.append("scenario.json: camera is null or has w, h, fx, fy, cx, cy")
    if not package.camera and any(f.get("camera") is None and f.get("pose") is not None for f in package.frames):
        problems.append("scenario.json: a posed frame with no camera needs the scenario's camera")
    losses = package.scenario.get("losses")
    if losses is not None and (not isinstance(losses, list) or not all(type(v) is int and 0 <= v < len(package.frames) - 1 for v in losses)):
        problems.append(f"scenario.json: losses are keyframe indices 0..{len(package.frames) - 2}")
    _frames(package, problems)
    _visibility(package, _truth(package, problems), problems)
    _questions(package, problems)
    return problems


def main(argv: list[str] | None = None) -> int:
    import argparse
    parser = argparse.ArgumentParser(description="Check mission packages against MISSION-TESTS.md §3")
    parser.add_argument("packages", type=Path, help="a package folder, or a folder of them")
    args = parser.parse_args(argv)
    failed = 0
    for folder in packages(args.packages):
        problems = validate(folder)
        failed += bool(problems)
        print(json.dumps({"package": folder.name, "ok": not problems, "problems": problems}))
    return int(failed > 0)


if __name__ == "__main__":
    raise SystemExit(main())
