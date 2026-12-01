"""Test doubles for the T3 field-mission session: a simulator returning fixed observations, and a question source. Both carry
sentinel strings in every grader-only field so a test can prove none of them reaches an agent."""
from __future__ import annotations

import io

from PIL import Image

from loci_bench.errors import BenchError
from loci_bench.field_types import ACTIONS, Observation, Scenario

SECRET = "TRUTH-SENTINEL"                  # in every grader-only field the fakes hold
TRUTH_NUMBER = 4242.5
CAMERA = {"width": 64, "height": 48, "fx": 50.0, "fy": 50.0, "cx": 32.0, "cy": 24.0}
ROTATION = [[0, 0, 1], [-1, 0, 0], [0, -1, 0]]       # camera x right, y down, z forward, in a pose frame with x ahead, y left, z up


def scenario(steps: int = 4, **fields) -> Scenario:
    values = {"template": "scout_follow", "seed": 1, "steps": steps, "mission": "Find the person in the red top",
              "body": "a wheeled robot", "robot": {"drone": False}, "world": {"scene": SECRET},
              "subjects": {"target": {"thing": SECRET, "words": SECRET}}}
    return Scenario(**{**values, **fields})


class FakeSim:
    """Observation n: pose x = 2n, mission time 10n s, one detection, distinct PNG bytes; `act` refuses a malformed go."""

    def __init__(self, scenario: Scenario):
        self.scenario, self.acted, self.step = scenario, [], 0

    def _obs(self) -> Observation:
        buffer = io.BytesIO()
        Image.new("RGB", (64, 48), (self.step * 20 % 256, 60, 90)).save(buffer, format="PNG")
        n = self.step
        seen = [{"id": "d1", "kind": "person", "looks": "red top", "box": [10, 10, 30, 40], "bearing_deg": 1.5, "range_m": 8.0,
                 "range_sigma_m": 0.5, "name": SECRET}]
        return Observation(step=n, t_s=10.0 * n, time=f"2026-10-01T10:00:{n:02d}Z",
                           pose={"x": 2.0 * n, "y": 0.0, "z": 0.0, "heading_deg": 0.0, "sigma_m": 0.3, "world": SECRET},
                           camera=dict(CAMERA), position_m=[2.0 * n, 0.0, 1.0], rotation=ROTATION, png=buffer.getvalue(), seen=seen,
                           moved="started" if n == 0 else f"went 2.0 m toward {self.acted[-1]}",
                           truth={"pose": {"x": 2.0 * n}, "things": {SECRET: [1, 2, 0]}, "det": {"d1": SECRET}, "shown": [SECRET]})

    def start(self) -> Observation:
        return self._obs()

    def act(self, action: dict) -> Observation:
        (kind, value), = action.items()
        if kind not in ACTIONS or (kind == "go" and not (isinstance(value, list) and len(value) == 2)):
            raise BenchError("invalid_action", "cannot do that", where="action", allowed=['{"go": [x, y]}'])
        self.acted.append(action)
        self.step += 1
        return self._obs()


def questions_source():
    """A fresh `instantiate`: one question per family at the step; start_side is a choice, plan a text, the rest numbers. Its
    `calls` list records what it was asked."""
    calls = []

    def instantiate(scenario: Scenario, families: list[str], truth_rows: list[dict], radio_shown: list[dict], step: int):
        calls.append({"families": list(families), "step": step, "truth_rows": len(truth_rows), "radio": list(radio_shown)})
        questions = []
        for family in families:
            row = {"id": f"q-{family}-{step}", "family": family, "text": f"{family}?", "kind": "number", "unit": "m", "truth": TRUTH_NUMBER}
            if family == "start_side":
                row |= {"kind": "choice", "options": ["ahead", "behind", "left", "right"], "truth": "left"}
                row.pop("unit")
            if family == "plan":
                row |= {"kind": "text", "truth": SECRET}
                row.pop("unit")
            questions.append(row)
        return questions, []

    instantiate.calls = calls
    return instantiate


def answer(question: dict) -> dict:
    """A valid answer to a question the agent was shown."""
    if question["kind"] == "choice":
        return {"answer": question["options"][0], "low": None, "high": None, "confidence": 0.6, "unknown": False, "basis": "test"}
    return {"answer": 5.0, "low": 3.0, "high": 8.0, "confidence": 0.6, "unknown": False, "basis": "test"}
