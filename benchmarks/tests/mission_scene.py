"""A tiny synthetic mission package in MISSION-TESTS.md §3's format, for the mission tests: a room seen by a walking camera
(`home`).
Boxes come from projecting each object's box, images are drawn rectangles on a per-frame noise background (so every
frame's bytes differ), and every question's truth is computed from the same geometry. No simulator, no dataset."""
from __future__ import annotations

import itertools
import json
import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

WIDTH, HEIGHT, FOCAL = 128, 96, 90.0
CAMERA = {"w": WIDTH, "h": HEIGHT, "fx": FOCAL, "fy": FOCAL, "cx": WIDTH / 2, "cy": HEIGHT / 2}
START = "2026-09-29T10:00:00Z"
COLOURS = {"sofa": (90, 90, 160), "tv": (20, 20, 20), "table": (150, 100, 50), "chair": (200, 80, 40), "car": (40, 60, 220)}


def quaternion(r: np.ndarray) -> list[float]:
    """[x, y, z, w] for a rotation matrix (Shepperd's method)."""
    m = np.asarray(r, dtype=float)
    trace = m[0, 0] + m[1, 1] + m[2, 2]
    if trace > 0:
        s = math.sqrt(trace + 1.0) * 2
        q = [(m[2, 1] - m[1, 2]) / s, (m[0, 2] - m[2, 0]) / s, (m[1, 0] - m[0, 1]) / s, 0.25 * s]
    elif m[0, 0] > m[1, 1] and m[0, 0] > m[2, 2]:
        s = math.sqrt(1.0 + m[0, 0] - m[1, 1] - m[2, 2]) * 2
        q = [0.25 * s, (m[0, 1] + m[1, 0]) / s, (m[0, 2] + m[2, 0]) / s, (m[2, 1] - m[1, 2]) / s]
    elif m[1, 1] > m[2, 2]:
        s = math.sqrt(1.0 + m[1, 1] - m[0, 0] - m[2, 2]) * 2
        q = [(m[0, 1] + m[1, 0]) / s, 0.25 * s, (m[1, 2] + m[2, 1]) / s, (m[0, 2] - m[2, 0]) / s]
    else:
        s = math.sqrt(1.0 + m[2, 2] - m[0, 0] - m[1, 1]) * 2
        q = [(m[0, 2] + m[2, 0]) / s, (m[1, 2] + m[2, 1]) / s, 0.25 * s, (m[1, 0] - m[0, 1]) / s]
    return [float(c) for c in q]


def rotation(yaw_deg: float, pitch_deg: float) -> np.ndarray:
    """Camera-to-world (camera x right, y down, z forward) in a +z-up world: heading yaw from +x, pitched down."""
    yaw, pitch = math.radians(yaw_deg), math.radians(pitch_deg)
    z = np.array([math.cos(yaw) * math.cos(pitch), math.sin(yaw) * math.cos(pitch), -math.sin(pitch)])
    x = np.array([math.sin(yaw), -math.cos(yaw), 0.0])
    return np.column_stack([x, np.cross(z, x), z])


def looking(position, target, pitch_deg=10.0) -> np.ndarray:
    d = np.asarray(target, float) - np.asarray(position, float)
    return rotation(math.degrees(math.atan2(d[1], d[0])), pitch_deg)


def box(centre, size, position, rot) -> list[float] | None:
    half = np.asarray(size, float) / 2
    corners = np.array([[sx, sy, sz] for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]) * half + np.asarray(centre, float)
    local = (corners - np.asarray(position, float)) @ rot
    if (local[:, 2] <= 0.2).any():
        return None
    u, v = FOCAL * local[:, 0] / local[:, 2] + WIDTH / 2, FOCAL * local[:, 1] / local[:, 2] + HEIGHT / 2
    clipped = [max(0.0, u.min()), max(0.0, v.min()), min(float(WIDTH), u.max()), min(float(HEIGHT), v.max())]
    return [round(c, 2) for c in clipped] if clipped[2] - clipped[0] > 2 and clipped[3] - clipped[1] > 2 else None


def _time(t: float) -> str:
    return f"2026-09-29T10:{int(t // 60):02d}:{t % 60:06.3f}Z"


def write(folder: Path, pid: str, mission: str, objects: list[dict], cameras: list[tuple], questions: list[dict],
          hidden: dict | None = None, extra: dict | None = None) -> Path:
    """A package: objects {id, kind, names, size_m, track (t_s -> centre)}; cameras [(t_s, position, rotation)]."""
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "images").mkdir(exist_ok=True)
    frames, visibility = [], []
    for index, (t, position, rot) in enumerate(cameras):
        rng = np.random.default_rng(index)
        image = Image.fromarray(rng.integers(150, 200, (HEIGHT, WIDTH, 3), dtype=np.uint8))
        draw, seen = ImageDraw.Draw(image), []
        where = [(o, o["at"](t)) for o in objects]
        for item, centre in sorted(where, key=lambda pair: -np.linalg.norm(pair[1] - position)):
            b = box(centre, item["size_m"], position, rot)
            if b is None or index in (hidden or {}).get(item["id"], ()):
                continue
            draw.rectangle(b, fill=COLOURS.get(item["kind"], (0, 0, 0)))
            seen.append({"id": item["id"], "box": b, "pixels": int((b[2] - b[0]) * (b[3] - b[1])),
                         "range_m": round(float(np.linalg.norm(centre - position)), 3)})
        image.save(folder / "images" / f"{index:04d}.png")
        frames.append({"index": index, "time": _time(t), "t_s": t, "image": f"images/{index:04d}.png",
                       "pose": {"position_m": [round(float(c), 4) for c in position],
                                "rotation_xyzw": [round(float(c), 6) for c in quaternion(rot)]}, "camera": CAMERA})
        visibility.append({"index": index, "visible": seen})
    truth = {"objects": [{k: o[k] for k in ("id", "kind", "names", "size_m")} |
                         {"track": [{"t_s": t, "position_m": [round(float(c), 4) for c in o["at"](t)]} for t, _, _ in cameras]}
                         for o in objects],
             "camera_path": [{"t_s": t, "position_m": list(map(float, p)),
                              "yaw_deg": math.degrees(math.atan2(r[1, 2], r[0, 2]))} for t, p, r in cameras], "extra": extra or {}}
    scenario = {"id": pid, "source": "synthetic", "mission": mission, "pose_frame": f"{pid}-world", "frames": len(cameras),
                "camera": CAMERA, "up": "+z"}
    (folder / "scenario.json").write_text(json.dumps(scenario), encoding="utf-8")
    (folder / "truth.json").write_text(json.dumps(truth), encoding="utf-8")
    for name, rows in (("frames", frames), ("visibility", visibility), ("questions", questions)):
        (folder / f"{name}.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
    return folder


def _still(centre):
    return lambda t: np.asarray(centre, float)


def _last_seen(folder: Path, oid: str, upto: int) -> float:
    rows = [json.loads(line) for line in (folder / "visibility.jsonl").read_text(encoding="utf-8").splitlines()]
    frames = [json.loads(line) for line in (folder / "frames.jsonl").read_text(encoding="utf-8").splitlines()]
    return max(frames[r["index"]]["t_s"] for r in rows[:upto + 1] if any(v["id"] == oid for v in r["visible"]))


def home(folder: Path) -> Path:
    """A 5 x 5 m room: a sofa, a tv, a table and two chairs, ten keyframes 2 s apart around the room."""
    things = [("sofa-1", "sofa", ["sofa", "grey sofa"], [2.0, 0.9, 0.8], (1.0, 4.2, 0.4)),
              ("tv-1", "tv", ["tv", "television"], [1.0, 0.1, 0.6], (4.0, 4.9, 1.1)),
              ("table-1", "table", ["table"], [1.2, 0.8, 0.75], (2.5, 2.5, 0.375)),
              ("chair-1", "chair", ["chair"], [0.5, 0.5, 0.9], (1.5, 1.0, 0.45)),
              ("chair-2", "chair", ["chair"], [0.5, 0.5, 0.9], (3.5, 1.2, 0.45))]
    objects = [{"id": i, "kind": k, "names": n, "size_m": s, "at": _still(c)} for i, k, n, s, c in things]
    centres = {i: np.asarray(c, float) for i, _, _, _, c in things}
    size = {i: np.asarray(s, float) for i, _, _, s, _ in things}
    closest = lambda a, b: float(np.linalg.norm(np.maximum(0.0, np.abs(centres[a] - centres[b]) - (size[a] + size[b]) / 2)))
    route = [((0.3, 0.3), (1.5, 3.0)), ((0.8, 0.4), (2.0, 3.5)), ((1.5, 0.4), (3.0, 4.0)), ((2.5, 0.5), (4.0, 4.5)),
             ((3.5, 0.6), (4.5, 3.5)), ((4.5, 1.5), (2.0, 2.0)), ((4.8, 2.5), (1.0, 1.0)), ((4.0, 3.5), (1.0, 4.0)),
             ((3.0, 3.8), (1.5, 1.0)), ((2.0, 3.5), (4.0, 1.0))]
    cameras = [(2.0 * i, np.array([p[0], p[1], 1.3]), looking((*p, 1.3), (*q, 0.6))) for i, (p, q) in enumerate(route)]
    table, sofa, tv = centres["table-1"], centres["sofa-1"], centres["tv-1"]
    facing, to_sofa = (tv - table)[:2], (sofa - table)[:2]
    side = "left" if facing[0] * to_sofa[1] - facing[1] * to_sofa[0] > 0 else "right"
    near = min(("tv", "table", "chair"), key=lambda k: min(np.linalg.norm(centres[i] - sofa) for i in centres if i.startswith(k)))
    order = ["sofa", "table", "tv", "chair"]
    options = [", ".join(p) for p in itertools.permutations(order)][:3] + [", ".join(order)]
    questions = [
        {"id": "q-dist-table", "family": "distance_now", "after_frame": 6, "kind": "number", "unit": "m", "source": "generated",
         "text": "How far is the table from where the camera is now?", "subject": "table",
         "truth": round(float(np.linalg.norm(table - cameras[6][1])), 3)},
        {"id": "q-count-chair", "family": "count", "after_frame": 9, "kind": "number", "source": "generated",
         "text": "How many chairs have you seen?", "truth": 2},
        {"id": "v-count", "family": "vsi:object_counting", "after_frame": 9, "kind": "number", "source": "vsi",
         "text": "How many chair(s) are in this room?", "truth": 2},
        {"id": "v-abs", "family": "vsi:object_abs_distance", "after_frame": 9, "kind": "number", "unit": "m", "source": "vsi",
         "text": "Measuring from the closest point of each object, what is the direct distance between the sofa and the tv (in meters)?",
         "truth": round(closest("sofa-1", "tv-1"), 3)},                           # as VSI: closest points
        {"id": "v-rel-dist", "family": "vsi:object_rel_distance", "after_frame": 9, "kind": "choice", "source": "vsi",
         "text": "Measuring from the closest point of each object, which of these objects (tv, table, chair) is the closest to the sofa?",
         "options": ["A. tv", "B. table", "C. chair"], "truth": {"tv": "A. tv", "table": "B. table", "chair": "C. chair"}[near]},
        {"id": "v-rel-dir", "family": "vsi:object_rel_direction_easy", "after_frame": 9, "kind": "choice", "source": "vsi",
         "text": "If I am standing by the table and facing the tv, is the sofa to my left or right?", "options": ["left", "right"],
         "truth": side},
        {"id": "v-size", "family": "vsi:object_size_estimation", "after_frame": 9, "kind": "number", "unit": "cm", "source": "vsi",
         "text": "What is the length of the longest dimension (length, width, or height) of the table, measured in centimeters?",
         "truth": 120},
        {"id": "v-room", "family": "vsi:room_size_estimation", "after_frame": 9, "kind": "number", "unit": "m2", "source": "vsi",
         "text": "What is the size of this room (in square meters)? If multiple rooms are shown, estimate the size of the combined space.",
         "truth": 25.0},
        {"id": "v-route", "family": "vsi:route_planning", "after_frame": 9, "kind": "choice", "source": "vsi",
         "text": "You are a robot beginning at the sofa facing the tv. You want to navigate to the table. Turn: [please fill in]",
         "options": ["A. turn left", "B. turn right", "C. turn back"], "truth": "C. turn back"},
        {"id": "v-order", "family": "vsi:obj_appearance_order", "after_frame": 9, "kind": "choice", "source": "vsi",
         "text": "What will be the first-time appearance order of the following categories in the video: chair, sofa, table, tv?",
         "options": [f"{'ABCD'[i]}. {o}" for i, o in enumerate(options)], "truth": None}]
    folder = write(folder, "home-test", "Clean this house. Remember what you need to plan cleaning.", objects, cameras, questions)
    first = {}
    for row in (json.loads(line) for line in (folder / "visibility.jsonl").read_text(encoding="utf-8").splitlines()):
        for seen in row["visible"]:
            kind = seen["id"].split("-")[0]
            first.setdefault(kind, row["index"])
    order = [", ".join(sorted(first, key=lambda k: (first[k], k)))]
    options = [o for o in (f"{o}" for o in questions[-1]["options"])]
    questions[-1]["options"] = [f"{'ABCD'[i]}. {text}" for i, text in enumerate(
        [o.split(". ", 1)[1] for o in options if o.split(". ", 1)[1] != order[0]][:3] + order)]
    questions[-1]["truth"] = questions[-1]["options"][-1]
    sofa_last = _last_seen(folder, "sofa-1", 9)
    questions.insert(0, {"id": "q-last-sofa", "family": "last_seen", "after_frame": 9, "kind": "number", "unit": "s",
                         "source": "generated", "text": "When did you last see the sofa?", "truth": sofa_last})
    (folder / "questions.jsonl").write_text("".join(json.dumps(q) + "\n" for q in questions), encoding="utf-8")
    return folder
