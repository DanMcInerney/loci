"""How well the scripted field agent writes what it saw (field_scripted_loci's records): a preset of four dials, after T0's
(mission_t0: range noise, word drift, ref error, miss). `ideal` copies every detection exactly (today's writer); `noisy` is the
imperfect writer a store setting has to be robust to:

    range_noise  each written range is off by N(0, range_noise * range); the stated range_sigma_m stays the detector's (5% of the
                 range and 0.2 m), so with 0.2 the doubt is understated about 3 times
    word_drift   the share of kind words written with a synonym of the noun, or without the colour or outfit that tells it apart
    ref_error    the share of refs written wrong: "new" for a thing it judged seen before, or a near thing's handle
    miss         the share of detections not written at all

The `noisy` values were tuned on 24-step tasks with forced losses at 7, 14 and 21 and drift 0.02 (24 tasks, seeds 1-6; checked on
seeds 7-12): the scripted loci agent's post-loss memory falls from 0.92 to 0.79 (0.94 to 0.81 on the second set), and 10% on each
dial (the T0 values) moved it only 0.06.

Every draw is keyed by (template, seed, step, detection index), not by the order the agent happens to ask in: the same noise hits
the same detection in every arm of a task (arms pair), and each dial's draw is taken whether or not the dial is on, so changing one
dial leaves the others' choices as they were. The writer still judges identity itself and answers only through loci; this only
degrades what it writes."""
from __future__ import annotations

import random
import re
from dataclasses import dataclass


@dataclass(frozen=True)
class Dials:
    range_noise: float = 0.0
    word_drift: float = 0.0
    ref_error: float = 0.0
    miss: float = 0.0


WRITERS = {"ideal": Dials(),
           "noisy": Dials(range_noise=0.3, word_drift=0.2, ref_error=0.2, miss=0.2)}
SYNONYMS = {"person": "pedestrian", "car": "vehicle", "van": "truck", "crate": "box", "log": "timber", "building": "house",
            "fence": "railing", "tree": "plant", "bench": "seat", "shed": "hut", "bin": "bucket"}
NEAR_M = 6.0                       # a wrong ref names a thing at most this far from the detection
MIN_RANGE_M = 0.1


@dataclass(frozen=True)
class Draw:
    """One detection's draws, each in [0, 1) (the range's is a standard normal)."""
    miss: float
    range_z: float
    drift: float
    drift_how: float
    ref: float
    ref_how: float


def drift_kind(kind: str, how: float) -> str:
    """KIND with its noun replaced by a synonym (`how` < 0.5, else tried second) or reduced to the bare noun ('yellow crate' ->
    'crate', 'person in red top and white cap' -> 'person'); unchanged when neither differs."""
    noun = kind.partition(" in ")[0].split()[-1]
    synonym = re.sub(rf"\b{re.escape(noun)}\b", SYNONYMS.get(noun, noun), kind, count=1)
    options = [synonym, noun] if how < 0.5 else [noun, synonym]
    return next((o for o in options if o != kind), kind)


class Writer:
    """The dials of PRESET, drawn for one task (TEMPLATE, SEED)."""

    def __init__(self, preset: str, template: str, seed: int):
        self.dials, self.key = WRITERS[preset], f"{template}:{seed}"

    def draw(self, step: int, index: int) -> Draw:
        rng = random.Random(f"{self.key}:{step}:{index}")
        return Draw(rng.random(), rng.gauss(0.0, 1.0), rng.random(), rng.random(), rng.random(), rng.random())

    def missed(self, draw: Draw) -> bool:
        return draw.miss < self.dials.miss

    def range_m(self, draw: Draw, range_m: float) -> float:
        return round(max(MIN_RANGE_M, range_m * (1 + self.dials.range_noise * draw.range_z)), 2) if self.dials.range_noise else range_m

    def kind(self, draw: Draw, kind: str) -> str:
        return drift_kind(kind, draw.drift_how) if draw.drift < self.dials.word_drift else kind

    def ref(self, draw: Draw, ref: str, near: str | None) -> str:
        """The ref written for a detection judged to be REF ("new" or a handle); NEAR is the handle of the nearest other thing it
        knows (None: none close)."""
        if draw.ref >= self.dials.ref_error:
            return ref
        if ref == "new":
            return near or ref
        return "new" if draw.ref_how < 0.5 or near is None else near
