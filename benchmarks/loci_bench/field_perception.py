"""What the robot's text perception says about one photo (FIELD-MISSIONS.md §6, Appendix A): the detector's list, each
detection with its words, box, bearing and range, and the truth behind each id (the thing it shows, None for a ghost).
Words fade with the horizontal range (a drone's slant range is longer), and some are wrong, by a near colour; `range_m` is
the slant range a depth sensor reports, noisy as it states, and `bearing_deg` the horizontal azimuth of the box centre's
ray. Walls are never detections. A detection identifies its thing when its words are the right words for its range band
(a person's top at 8-20 m, a crate's colour; none, or a wrong colour, identifies nothing; a thing with no colour has no
words to give, so any sighting identifies it); it makes it `known` when they are the thing's full close-range words (a
person's top, trousers and cap within 8 m: the words that tell the target from its lookalike). The photo as PNG bytes is
here too, one concept: what the robot's sensors hand over."""
from __future__ import annotations

import io
import math
from dataclasses import dataclass, field

import numpy as np
from PIL import Image
from PIL.PngImagePlugin import PngInfo
from scipy import ndimage

from .field_kinds import NEAR_COLOUR
from .field_world import CAMERA, Shot

DETECTOR_WORDS = ("tree", "bench", "car", "van", "shed", "bin", "potted plant", "lamp post", "well",
                  "chair", "sofa", "table", "tv", "bed", "lamp", "cabinet", "refrigerator", "bookshelf")
MIN_PIXELS = 150


@dataclass
class Flaws:
    """How a real detector goes wrong: it misses things, sees things that are not there (with low scores), calls one
    thing by another's word, and boxes one thing twice."""
    miss: float = 0.0                            # chance a visible thing is not reported
    ghost: float = 0.0                           # expected false boxes per photo
    confuse: dict[str, str] = field(default_factory=dict)   # word -> the word it is sometimes mistaken for
    confuse_rate: float = 0.0
    duplicate: float = 0.0                       # chance a reported thing gets a second, shifted box


CLEAN = Flaws()


def _seen(shot: Shot) -> dict:
    """Truth about each thing in view, for the scripted agent and the graders (never given to an agent): its tight box,
    its pixel count, its word, its centre (world, and in the camera's axes) and what it looks like. Draws nothing at
    random."""
    boxes, pixels, labels, centres, camera, looks = {}, {}, {}, {}, {}, {}
    slices = ndimage.find_objects(shot.owner + 1)
    for index, found in enumerate(slices):
        if found is None or index >= len(shot.names):
            continue
        vs, us = found
        name = shot.names[index]
        boxes[name] = [float(us.start), float(vs.start), float(us.stop), float(vs.stop)]
        labels[name] = shot.labels[index]
        pixels[name] = int(np.count_nonzero(shot.owner[found] == index))
        if index < len(shot.centres) and shot.centres[index] is not None:
            centres[name] = shot.centres[index].tolist()
            camera[name] = (shot.rotation.T @ (shot.centres[index] - shot.position)).tolist()
        if index < len(shot.looks):
            looks[name] = shot.looks[index]
    return {"boxes": boxes, "pixels": pixels, "labels": labels, "centres": centres, "camera_points": camera, "looks": looks}


def _detect(shot: Shot, rng: np.random.Generator, flaws: Flaws, words: tuple[str, ...] = DETECTOR_WORDS) -> list[tuple[dict, str]]:
    """Boxes, labels and scores, and (for grading only) which thing each box shows: None for a ghost. The image's size is
    the shot's: the minimum pixels, the score's pixel scale and the boxes' noise scale with it (what they are at 800 x 600)."""
    found = []
    height, width = shot.owner.shape
    limits = [width, height, width, height]
    area = width * height / (CAMERA["width"] * CAMERA["height"])
    line = math.sqrt(area)
    for index in sorted(set(np.unique(shot.owner).tolist()) - {-1}):
        label = shot.labels[index]
        if label not in words:
            continue
        vs, us = np.nonzero(shot.owner == index)
        if us.size < MIN_PIXELS * area or rng.random() < flaws.miss:
            continue
        if label in flaws.confuse and rng.random() < flaws.confuse_rate:
            label = flaws.confuse[label]
        tight = np.array([us.min(), vs.min(), us.max() + 1, vs.max() + 1], float)
        box = np.clip(tight + rng.normal(0.0, 2.0 * line, 4) * [-1, -1, 1, 1], 0, limits)
        score = min(0.97, 0.55 + 0.4 * min(1.0, us.size / (6000 * area)) + rng.normal(0.0, 0.03))
        found.append(({"box": np.round(box, 1).tolist(), "label": label, "score": round(float(score), 2)}, shot.names[index]))
        if rng.random() < flaws.duplicate:
            shift = (tight[2:] - tight[:2]) * rng.uniform(-0.25, 0.25, 2)
            again = np.clip(tight + np.concatenate([shift, shift]), 0, limits)
            found.append(({"box": np.round(again, 1).tolist(), "label": label, "score": round(float(score) - 0.2, 2)}, shot.names[index]))
    for _ in range(rng.poisson(flaws.ghost)):
        w, h = rng.uniform(30, 120) * line, rng.uniform(30, 120) * line
        u, v = rng.uniform(0, width - w), rng.uniform(height * 0.45, height - h)
        ghost = {"box": [round(u, 1), round(v, 1), round(u + w, 1), round(v + h, 1)], "label": str(rng.choice(DETECTOR_WORDS)),
                 "score": round(float(rng.uniform(0.3, 0.5)), 2)}
        found.append((ghost, None))
    return found


# the field's detector looks for the shared words and the field's kinds; its flaws are mild (a robot's detector, tuned):
# it misses 5% of what it sees, calls a car a van or a van a car 2% of the time, and sees no ghosts
FIELD_WORDS = (*DETECTOR_WORDS, "person", "building", "log", "crate", "fence")
FLAWS = Flaws(miss=0.05, confuse={"car": "van", "van": "car"}, confuse_rate=0.02)
OUTFIT_M, COLOUR_M = 8.0, 20.0                       # a person's outfit shows within 8 m, any colour within 20 m
WRONG_COLOUR = 0.05                                  # the share of words beyond OUTFIT_M with a wrong colour
RANGE_REL, RANGE_ABS = 0.05, 0.2                     # a range's sigma: 5% of it plus 0.2 m


def words(kind: str, colour: str | None, outfit: bool = True, wrong: bool = False) -> str:
    """The words for a thing: its colour and kind, or for a person the top (and, with `outfit`, trousers and cap); empty
    for a thing with no colour. `wrong`: the colour of the top or the thing is the one a detector mistakes it for."""
    if not colour:
        return ""
    if kind != "person":
        return f"{NEAR_COLOUR.get(colour, colour) if wrong else colour} {kind}"
    top, trousers, cap = [*colour.split("/"), "", ""][:3]
    top = NEAR_COLOUR.get(top, top) if wrong else top
    return f"{top} top, {trousers} trousers, " + (f"{cap} cap" if cap else "no cap") if outfit else f"{top} top"


def looks(kind: str, colour: str | None, range_m: float, rng: np.random.Generator) -> str:
    """The words a detector adds to a box: a person's top, trousers and cap within 8 m, the top to 20 m; any other kind's
    colour and kind to 20 m; nothing beyond, or for a thing with no colour. Beyond 8 m a colour is wrong 5% of the time."""
    if not colour or range_m >= COLOUR_M:
        return ""
    return words(kind, colour, range_m < OUTFIT_M, range_m >= OUTFIT_M and rng.random() < WRONG_COLOUR)


def _pixels(box, camera: dict) -> tuple[int, int, int, int]:
    """A detector box in whole pixels that a record accepts: inside the image, at least one pixel wide and tall (rounding a
    sliver's edges together would make u0 == u1, which the record refuses)."""
    width, height = int(camera["width"]), int(camera["height"])
    u0, v0 = (max(0, min(math.floor(c), limit - 1)) for c, limit in ((box[0], width), (box[1], height)))
    u1, v1 = (max(low + 1, min(math.ceil(c), limit)) for c, low, limit in ((box[2], u0, width), (box[3], v0, height)))
    return u0, v0, u1, v1


def observe(shot: Shot, rng: np.random.Generator, flaws: Flaws, camera: dict,
            colours: dict[str, str | None]) -> tuple[list[dict], dict, list[str], list[str]]:
    """The detector's list for a photo, truth's, the identified and the known: ({"id","kind","looks","box","bearing_deg",
    "range_m","range_sigma_m"}..., {id: the thing's name, or None for a ghost}, the names of the things a detection's words
    identify, the names its words make known (the full close-range words)). `colours`: each thing's colour by name."""
    seen, det, identified, known = [], {}, [], []
    forward = shot.rotation[:, 2]
    heading = math.atan2(forward[1], forward[0])
    for number, (found, name) in enumerate(_detect(shot, rng, flaws, FIELD_WORDS), start=1):
        u0, v0, u1, v1 = _pixels(found["box"], camera)
        if name:
            offset = shot.centres[shot.names.index(name)] - shot.position
            true_range, level = float(np.linalg.norm(offset)), float(np.hypot(offset[0], offset[1]))
        else:
            true_range = level = float(rng.uniform(5.0, 40.0))
        sigma = RANGE_REL * true_range + RANGE_ABS
        ray = shot.rotation @ [((u0 + u1) / 2 - camera["cx"]) / camera["fx"], ((v0 + v1) / 2 - camera["cy"]) / camera["fy"], 1.0]
        bearing = (math.degrees(math.atan2(ray[1], ray[0]) - heading) + 180.0) % 360.0 - 180.0   # left of the heading is positive
        said = looks(found["label"], colours.get(name), level, rng)
        seen.append({"id": f"d{number}", "kind": found["label"], "looks": said, "box": [u0, v0, u1, v1], "bearing_deg": round(bearing, 1),
                     "range_m": round(max(0.1, true_range + float(rng.normal(0.0, sigma))), 1), "range_sigma_m": round(sigma, 1)})
        det[f"d{number}"] = name
        if name:
            kind, colour = shot.labels[shot.names.index(name)], colours.get(name)
            right = words(kind, colour, level < OUTFIT_M) if level < COLOUR_M else ""
            if name not in identified and said == right and (said or not colour):
                identified.append(name)
            if name not in known and name in identified and said == words(kind, colour):
                known.append(name)
    return seen, det, identified, known


def png(rgb: np.ndarray, step: int) -> bytes:
    """The photo as PNG bytes with the step in a text chunk: two photos of a still scene still differ (distinct bytes)."""
    meta = PngInfo()
    meta.add_text("step", str(step))
    out = io.BytesIO()
    Image.fromarray(rgb).save(out, format="PNG", pnginfo=meta, compress_level=6)
    return out.getvalue()
