"""T3 field missions' shared contracts (FIELD-MISSIONS.md §6): the simulator's observation, the simulator protocol,
the scenario a template builds, and the journal file names. Data only; every behaviour lives in its own module.

Frames: the pose frame starts at the robot's start, x along its initial heading, y to its left, z up, metres; angles in
degrees, anticlockwise (left) positive. Agent-facing values and every truth row use it. Camera axes follow loci (x right,
y down, z forward). `truth` fields are grader-only and never reach an agent.
"""
from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Protocol

# journals in a run folder: append-only JSONL, one writer each (FIELD-MISSIONS.md §6)
STEPS, TRUTH, ASKS, REPORTS, COMPACTIONS = ("steps.jsonl", "truth.jsonl", "asks.jsonl", "reports.jsonl", "compactions.jsonl")
SCENARIO, ARM, RUN, TRANSCRIPT = "scenario.json", "arm.json", "run.json", "transcript.jsonl"

ACTIONS = ("go", "turn", "look", "wait")                 # one key per action dict
POSE_FRAME = "pose"                                      # the name of the pose frame in loci: the loop's poses are in it, and the agent's `near` says it
OK, WAITING, END, PAUSE = STATUSES = ("ok", "waiting", "end", "pause")   # a step packet's status ("pause": a forced loss, end the turn)
REFUSED, REPLAY, MEMORY_FAILED = "refused", "replay", "memory_failed"    # a steps.jsonl row's status besides those: never a packet's

# the benchmark (FIELD-MISSIONS.md; benchmarks/field/): where a task's world comes from, how context is lost, the profiles
SOURCES = ("sim", "recorded")                            # a closed-loop simulator, or a recorded route replayed (ARKit, botyard)
LOSS_MODES = ("forced", "auto", "off")                   # forced: pause at listed steps, the driver sends /compact
PROFILES = ("smoke", "scripted", "quick", "full")
PAUSE_TEXT = "Operator: pause here. End your turn now; you will be told to continue."
CONTINUE_TEXT = "Continue the mission."                  # the driver's one user message after a forced loss, every arm
# plan.json per run (beside harness, model, effort, steps, chatter):
#   "source": SOURCES, "loss": {"mode": LOSS_MODES, "after": [steps], "compact_tokens": int}, "profile": PROFILES,
#   "code": {"rev": git sha, "dirty_sha256": sha of `git diff HEAD` or ""}
# a recorded task's Scenario.world: {"source": "recorded", "package": <package id>}
# benchmarks/field/tasks.json, one row per candidate task:
#   {"id", "source", "template" | "package", "seed", "split": "dev" | "held-out", "admitted": bool,
#    "evidence": {"reference", "context", "loci_no_loss", "thin_families", "loci_forced", "none_forced", "constant", "memory_questions"}, "reasons": [...]}
FAMILIES = ("start_distance", "start_side", "path_length", "target_last_seen", "target_distance", "target_side",
            "target_heading", "goal_distance", "goal_side", "blocked", "change", "count", "heard", "task", "plan")
SIDES = ("ahead", "behind", "left", "right")
INSTRUCTIONS_LIMIT = 2048                                # hosts cut MCP instructions and tool descriptions here


@dataclass
class Observation:
    step: int                                            # 0 at start
    t_s: float                                           # mission seconds since start
    time: str                                            # ISO 8601 UTC capture time
    pose: dict | None                                    # agent-facing odometry {"x","y","z","heading_deg","sigma_m"}; None: a pose-free source
    camera: dict | None                                  # {"width","height","fx","fy","cx","cy"}; None or {}: unknown (loci assumes its default)
    position_m: list[float] | None                       # camera centre in the pose frame, as odometry says; None: unknown
    rotation: list[list[float]] | None                   # camera-to-pose-frame 3x3; None: unknown
    png: bytes                                           # the rendered photo; distinct bytes every step
    seen: list[dict]                                     # the detector's output, for truth.jsonl only (the scripted agent's eyes):
                                                         # [{"id":"d1","kind","looks","box","bearing_deg","range_m","range_sigma_m"}]
    moved: str                                           # what the last action did, in words
    truth: dict = field(default_factory=dict)            # grader-only {"pose","things","det","shown","identified","known","walked_m"}


class Sim(Protocol):
    scenario: Scenario

    def start(self) -> Observation: ...

    def act(self, action: dict) -> Observation: ...      # a bad action raises BenchError(code, message, where="action", allowed)


@dataclass
class Scenario:
    template: str
    seed: int
    steps: int
    mission: str                                         # agent-facing
    body: str                                            # agent-facing description of the robot
    robot: dict                                          # {"start","heading_deg","camera_height_m","speed_mps","stride_m","drone"}
    world: dict                                          # what field_sim needs to build the world; JSON-able
    radio: list[dict] = field(default_factory=list)      # [{"step","from","text","fact"?,"mission"?}]
    asks: dict = field(default_factory=dict)             # {"fixed": [{"step","families"}], "after_loss": {"k","families","max"}}
    subjects: dict = field(default_factory=dict)         # grader-only: target, goal, count, facts, changes, blockers

    def to_json(self) -> str:
        return json.dumps(asdict(self), indent=1, sort_keys=True)

    @classmethod
    def from_json(cls, text: str) -> Scenario:
        return cls(**json.loads(text))

    @classmethod
    def load(cls, path: str | Path) -> Scenario:
        return cls.from_json(Path(path).read_text(encoding="utf-8"))


def append(path: str | Path, row: dict[str, Any]) -> None:
    """Append one row to a journal and flush it (one writer per journal; readers never replace the file)."""
    with Path(path).open("a", encoding="utf-8") as stream:
        stream.write(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n")
        stream.flush()


def rows(path: str | Path) -> list[dict[str, Any]]:
    """Every complete row of a journal; a missing file is empty and a torn last line is skipped."""
    path = Path(path)
    if not path.is_file():
        return []
    out = []
    for line in path.read_text(encoding="utf-8").splitlines():
        try:
            value = json.loads(line)
        except ValueError:
            continue
        if isinstance(value, dict):
            out.append(value)
    return out
