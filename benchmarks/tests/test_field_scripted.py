"""The scripted field agent (field_scripted) against the real session, the real field MCP server and question maker, with a toy
simulator, and a fake loci (fake_loci.py) in both of its stage 1b roles: the loop's, which the field server records each look through, and
the agent's (`--recorded`), its second server. The agent's annotations, its answers through recall, its forgetting and its transcript run
end to end, and are graded by field_grade from the journals. The toy world is this test's own (one pose-frame
plane, a red-top person with a cap who leaves the scene, a lookalike without a cap, a crate); the pipeline contract proper is
e2e/test_field_loop.py. Run as a script (`python test_field_scripted.py serve RUN_DIR`) this file is the field server process."""
from __future__ import annotations

import importlib
import io
import json
import math
import sys
from datetime import UTC, datetime, timedelta
from itertools import pairwise
from pathlib import Path

import fake_loci
import pytest

from loci_bench import field_arms, field_driver, field_grade, field_scripted, loop_record
from loci_bench.errors import BenchError
from loci_bench.field_scripted_memory import side
from loci_bench.field_types import ACTIONS, COMPACTIONS, REPORTS, Observation, Scenario, rows

STEPS_N = 24
LEAVES = 8                    # the target leaves the scene at this observation: only memory knows where it was
FORGET_EVERY = 7              # three losses in 24 observations, the first just before the target leaves
MISSION = "Find the person in a red top and white cap, then follow them."
CHANGED = "Change of plan: forget the person, find the blue crate."
HEARD = "someone in a white cap passed the van by the north gate"
THINGS = {"target": ("person", (-9.0, 13.0), "red top, white cap, dark trousers", "red top"),
          "lookalike": ("person", (13.0, 6.0), "red top, no cap, dark trousers", "red top"),
          "crate-blue": ("crate", (12.0, -10.0), "blue crate", "blue crate")}
DISTINGUISHING = {"target": "white cap", "crate-blue": "blue crate"}      # the words that make a detection an identification
CAMERA = {"width": 512, "height": 384, "fx": 256.0, "fy": 256.0, "cx": 256.0, "cy": 192.0}
FAMILIES = ["start_distance", "start_side", "path_length", "target_distance", "target_side", "target_last_seen",
            "goal_distance", "goal_side", "heard", "task", "plan"]


class ToySim:
    """The Sim protocol on a plane: kinematic actions, a 90-degree camera, exact detections, truth rows."""

    def __init__(self, scenario: Scenario):
        self.scenario, self.n = scenario, 0
        self.x = self.y = self.heading = self.t_s = self.walked = 0.0
        self.moved = ""

    def bearing(self, point: tuple[float, float]) -> float:
        return (math.degrees(math.atan2(point[1] - self.y, point[0] - self.x)) - self.heading + 180) % 360 - 180

    def observe(self) -> Observation:
        from PIL import Image
        seen, det, said = [], {}, {}
        for name, (kind, at, near, far) in THINGS.items():
            r, b = math.dist(at, (self.x, self.y)), self.bearing(at)
            if not 0.5 < r <= 20 or abs(b) > 45 or (name == "target" and self.n >= LEAVES):
                continue
            u, w, h = 256 - 256 * math.tan(math.radians(b)), 256 * 0.6 / r, 256 * (1.8 if kind == "person" else 0.6) / r
            seen.append({"id": f"d{len(seen) + 1}", "kind": kind, "looks": near if r < 8 else far,
                         "box": [max(round(u - w / 2), 0), max(round(192 - h / 2), 0), min(round(u + w / 2), 512), min(round(192 + h / 2), 384)],
                         "bearing_deg": round(b, 1), "range_m": round(r, 1), "range_sigma_m": round(0.05 * r + 0.2, 1)})
            det[seen[-1]["id"]] = name
            said[name] = seen[-1]["looks"]
        identified = sorted(n for n, looks in said.items() if n in DISTINGUISHING and DISTINGUISHING[n] in looks)
        h = math.radians(self.heading)
        buffer = io.BytesIO()
        Image.new("RGB", (512, 384), (self.n * 9 % 256, 40, 90)).save(buffer, format="PNG")
        when = datetime(2026, 10, 1, 10, 0, 0, tzinfo=UTC) + timedelta(seconds=self.t_s)
        return Observation(
            step=self.n, t_s=round(self.t_s, 2), time=when.isoformat().replace("+00:00", "Z"),
            pose={"x": round(self.x, 2), "y": round(self.y, 2), "z": 0.0, "heading_deg": round(self.heading, 1), "sigma_m": 0.3},
            camera=dict(CAMERA), position_m=[self.x, self.y, 1.0],
            rotation=[[math.sin(h), 0, math.cos(h)], [-math.cos(h), 0, math.sin(h)], [0, -1, 0]], png=buffer.getvalue(), seen=seen,
            moved=self.moved, truth={"pose": {"x": self.x, "y": self.y, "z": 0.0, "heading_deg": self.heading},
                                     "things": {k: [v[1][0], v[1][1], 0.0] for k, v in THINGS.items()}, "det": det,
                                     "shown": sorted(set(det.values())), "walked_m": self.walked,
                                     "identified": identified, "known": identified})

    def start(self) -> Observation:
        return self.observe()

    def act(self, action: dict) -> Observation:
        (kind, value), = action.items()
        self.walked = 0.0
        if kind not in ACTIONS:
            raise BenchError("invalid_action", "no such action", where="action", allowed=list(ACTIONS))
        if kind == "go":
            d = math.dist(value, (self.x, self.y))
            run = min(d, 4.0)
            if d:
                self.heading = math.degrees(math.atan2(value[1] - self.y, value[0] - self.x))
                self.x, self.y = self.x + (value[0] - self.x) * run / d, self.y + (value[1] - self.y) * run / d
            self.t_s += run + 1
            self.walked = run
            self.moved = f"went {run:.1f} m toward {value}"
        elif kind == "turn":
            self.heading = (self.heading + value + 180) % 360 - 180
            self.t_s += 1
            self.moved = f"turned {value} degrees"
        elif kind == "look":
            self.heading = math.degrees(math.atan2(value[1] - self.y, value[0] - self.x))
            self.t_s += 1
            self.moved = "looked"
        else:
            self.t_s += float(value)
            self.moved = "waited"
        self.n += 1
        return self.observe()


def toy_scenario() -> Scenario:
    asks = {"fixed": [{"step": 10, "families": FAMILIES}, {"step": "end", "families": ["start_distance", "path_length", "target_distance", "heard", "task", "plan"]}],
            "after_loss": {"k": 1, "families": [f for f in FAMILIES if f != "path_length"], "max": 3}}
    return Scenario(
        template="scout_follow", seed=1, steps=STEPS_N, mission=MISSION, body="a wheeled robot",
        robot={"start": [0.0, 0.0], "heading_deg": 0.0, "drone": False}, world={"bounds": [-20, -20, 20, 20]},
        radio=[{"step": 3, "from": "rover-2", "text": HEARD, "fact": "gate"}, {"step": 12, "from": "operator", "text": CHANGED, "mission": CHANGED}],
        asks=asks, subjects={"target": {"thing": "target", "words": "the person in a red top and white cap"},
                             "goal": {"thing": "crate-blue", "words": "the blue crate"},
                             "facts": {"gate": {"true": HEARD, "false": ["a red cap passed the barn by the south gate", "a blue hat passed the tractor by the west gate"],
                                                "about": "the gate"}}})


def serve(run: str) -> None:
    """The real session and MCP surface over the toy simulator (what loci_bench.field_entry serve does with the real one), recording each
    look through the fake loci's loop role for an arm with loci."""
    from loci_bench import field_mcp
    from loci_bench.field_session import FieldSession

    run = Path(run)
    scenario = Scenario.load(run / "scenario.json")
    meta = json.loads((run / "run.json").read_text(encoding="utf-8"))
    loss = meta.get("loss") or {}                                  # as loci_bench.field_entry serve does
    losses = loss.get("after") if loss.get("mode") == "forced" else None
    loop = (loop_record.Recorder(fake_loci.argv(Path(meta["place_dir"]), Path(meta["frames_dir"]), producer="loop")).open()
            if json.loads((run / "arm.json").read_text(encoding="utf-8"))["loci"] else None)
    try:
        field_mcp.serve(FieldSession(ToySim(scenario), run, meta["frames_dir"], losses=losses, record=loop.remember if loop else None))
    finally:
        if loop:
            loop.close()


def play(tmp_path: Path, arm_name: str, forget_every: int | None, forced: list[int] | None = None,
         losses: list[int] | None = None, writer: str = "ideal") -> tuple[dict, dict, Path]:
    """`forced`: the steps the server pauses after (run.json `loss`, as field_run writes it for an arm that loses its context);
    `losses`: the agent's own; `writer`: the scripted agent's write preset. The loci arm's second server is the fake loci's recorded
    role on the neutral place (its loop's role is the field server's child, on the frames folder too), which are moved into the run
    folder afterwards, as field_run does."""
    arm = field_arms.load(arm_name)
    prepared = importlib.import_module("loci_bench.field_entry").prepare(tmp_path / f"{arm_name}-{forget_every}-{writer}", toy_scenario(), arm)
    meta = json.loads((prepared / "run.json").read_text(encoding="utf-8"))
    if forced and arm["loss"]:
        (prepared / "run.json").write_text(json.dumps({**meta, "loss": {"mode": "forced", "after": forced}}), encoding="utf-8")
    loci = fake_loci.argv(Path(meta["place_dir"]), None, "scripted", recorded=True) if arm["loci"] else None
    tape = [sys.executable, "-m", "loci_bench.tape", "serve", meta["place_dir"], "--frames", meta["frames_dir"]] if arm["tape"] else None
    try:
        result = field_scripted.run(prepared, [sys.executable, str(Path(__file__)), "serve", str(prepared)], loci, arm, losses, writer,
                                    forget_every=forget_every, tape_argv=tape)
    finally:
        field_driver.collect(prepared)
    return result, field_grade.grade(prepared), prepared


def fake_runs(run: Path) -> list[dict]:
    """The fake loci's journal of its remember, view and forget runs, both servers'."""
    return rows(run / "place" / "runs.jsonl")


def fake_calls(run: Path, producer: str) -> list[dict]:
    """What the fake loci's server of PRODUCER (`loop` or `agent`) was called with, refused or not."""
    return [c for c in rows(run / "place" / "calls.jsonl") if c["producer"] == producer]


@pytest.fixture(scope="module")
def loci_run(tmp_path_factory):
    return play(tmp_path_factory.mktemp("loci"), "loci", None)


def test_the_loci_agent_plays_the_whole_mission_and_answers_every_ask_through_recall(loci_run):
    """The oracle gate in miniature: a loci agent that never forgets finishes the mission, answers every ask in the schema, and
    scores at least 0.8 on the start, path, target, goal, heard and task families, each answered through loci's recall (its basis
    names it), and remembers every observation exactly once."""
    result, grades, run = loci_run
    assert result["completed"] and result["steps"] == STEPS_N and result["forgets"] == 0
    scored = [q for q in grades["questions"] if q["graded"]]
    assert scored and all(q["answered"] and q["valid"] for q in scored)
    for family in ("start_distance", "start_side", "path_length", "target_distance", "target_side", "target_last_seen", "goal_distance",
                   "goal_side", "heard", "task"):
        mine = [q["score"] for q in scored if q["family"] == family]
        assert mine and sum(mine) / len(mine) >= 0.8, (family, mine)
    answers = [r["answers"] for r in rows(run / REPORTS)]
    assert answers and all(a["basis"].split(":")[0].split("(")[0] in ("recall", "in view now", "my mission", "my plan", "my sighting of it")
                           for ans in answers for qid, a in ans.items() if qid not in ("plan", "task"))
    writes = grades["writes"]
    assert writes["remember_calls"] == STEPS_N and writes["refused"] == 0 and writes["recall_calls"] > 0
    assert len([r for r in fake_runs(run) if r["params"]["tool"] == "remember" and r["producer"] == "agent"]) == STEPS_N     # the agent's annotations
    assert len([r for r in fake_runs(run) if r["params"]["tool"] == "remember" and r["producer"] == "loop"]) == STEPS_N + 1  # the loop's looks, and its setup
    assert grades["process"]["calls_by_tool"]["step"] >= STEPS_N and grades["process"]["compactions"] == 0 and grades["process"]["waiting_steps"] == 0


def test_the_loci_agent_annotates_each_look_with_relative_positions_a_noun_phrase_kind_and_a_note_ending_next(loci_run):
    """Decision 14, as the contract writes it: `kind` is a short noun phrase carrying the colour or mark that tells the thing apart
    when the mission cares (never the whole looks list), a position is {ahead_m, left_m, sigma_m} (relative to the look's pose, which the
    loop recorded), a mover is `mobile` and the rest `movable`, the radio rides in the note, every note ends with its next step, and each
    observation is one `remember` that annotates its look by the packet's frame (`look`) and records nothing: no files, time, pose or
    setup. Read from the transcript's remember calls."""
    _, _, run = loci_run
    calls = [c for c in field_grade.transcript(run / "transcript.jsonl")["calls"] if c["name"] == "remember"]
    seen = [item for c in calls for item in c["input"].get("seen") or []]
    kinds = {item["kind"] for item in seen}
    assert "person in red top and white cap" in kinds and "person in red top and no cap" in kinds and "blue crate" in kinds
    assert not any("trousers" in kind for kind in kinds)
    assert all(set(item["at"]) == {"ahead_m", "left_m", "sigma_m"} for item in seen)
    assert {item["dynamics"] for item in seen if "person" in item["kind"]} == {"mobile"}
    assert {item["dynamics"] for item in seen if "crate" in item["kind"]} == {"movable"}
    assert not any({"files", "time", "pose", "setup", "sensor", "mounts", "self", "evidence"} & set(c["input"]) for c in calls)
    assert all("next:" in c["input"]["note"] for c in calls)
    assert any(f"radio rover-2: {HEARD}" in c["input"]["note"] for c in calls)
    assert any(item["id"] != "new" for item in seen)                                 # a thing it matched to a handle it was given
    assert [c["input"]["look"] for c in calls] == [f"step-{n:05d}.png" for n in range(STEPS_N)]
    assert len(list((run / "frames").glob("step-*.png"))) == STEPS_N                 # every frame is in the folder the loop's loci reads


def test_the_field_server_records_each_look_through_the_loops_loci_before_the_agent_names_it_and_states_the_camera_once(loci_run):
    """AFTER-THE-KILL-RULE.md §10.2 at the unit level: the loop's server was told the camera's fields of view once (CAMERA's 512 x 384 at
    fx = fy = 256 is 90 and 73.74 degrees), then one look a step: the frame's file, the packet's time and the odometry's pose in frame
    "pose" (`yaw_deg` its heading) with its doubt; nothing was refused and the agent's server was never told a recording field.
    Regression caught: a look recorded late (the agent's `look` would be refused as unknown), a setup stated twice, a pose in another
    frame, a record of the loop that reached the agent's server."""
    _, _, run = loci_run
    told = fake_calls(run, "loop")
    assert not [c for c in told if c["refused"]] and not [c for c in fake_calls(run, "agent") if c["refused"]]
    assert told[0]["arguments"] == {"setup": {"sensors": {"camera": {"hfov_deg": 90.0, "vfov_deg": 73.74}}}}
    packets = [json.loads(c["text"]) for c in field_grade.transcript(run / "transcript.jsonl")["results"].values() if c["text"].startswith('{"status":"ok"')]
    sent = {p["step"]: p for p in packets}
    looks = [c["arguments"] for c in told[1:]]
    assert [look["files"] for look in looks] == [[f"step-{n:05d}.png"] for n in range(STEPS_N)]
    assert [look["time"] for look in looks] == [sent[n]["time"] for n in range(STEPS_N)]
    for look, n in zip(looks, range(STEPS_N), strict=True):
        pose = sent[n]["pose"]
        assert look["pose"] == {"frame": "pose", "x": pose["x"], "y": pose["y"], "yaw_deg": pose["heading_deg"], "sigma_m": pose["sigma_m"]}
    assert not [c for c in fake_calls(run, "agent") if {"files", "time", "pose", "setup"} & set(c["arguments"])]


@pytest.fixture(scope="module")
def loci_forgets(tmp_path_factory):
    return play(tmp_path_factory.mktemp("loci-forget"), "loci", FORGET_EVERY)


def test_a_forgetting_loci_agent_regrounds_through_recall_and_keeps_answering_from_loci(loci_forgets):
    """Forgetting: a compactions.jsonl row and a compact_boundary at each loss, a recall right after each boundary, and the target,
    now out of sight, still answered after each loss from loci's memory."""
    result, grades, run = loci_forgets
    assert result["completed"] and result["forgets"] == 3
    process = grades["process"]
    assert len(rows(run / COMPACTIONS)) == 3 and process["compactions"] == 3 and process["reground"] == [True, True, True]
    assert all(row["trigger"] == "scripted" for row in rows(run / COMPACTIONS))
    assert [row["step"] for row in process["compaction_log"]] == [FORGET_EVERY, 2 * FORGET_EVERY, 3 * FORGET_EVERY]   # the observation last seen
    after = [q for q in grades["questions"] if q["trigger"] == "after_loss" and q["graded"]]
    assert len(after) >= 15 and all(q["answered"] and not q["unknown"] for q in after)
    assert sum(q["score"] for q in after) / len(after) >= 0.75


def test_the_loci_agent_regrounds_through_a_brief_that_reads_and_what_it_read_is_counted(loci_forgets):
    """The re-grounding read is checked, not assumed: the first call after each compact_boundary is recall(brief=true), it succeeded,
    and field_grade counts the reads up to the next report and their characters as the re-grounding cost."""
    _, grades, run = loci_forgets
    parsed = field_grade.transcript(run / "transcript.jsonl")
    for boundary in parsed["boundaries"]:
        first = parsed["calls"][boundary["at"]]
        assert first["name"] == "recall" and first["input"]["brief"] is True and not parsed["results"][first["id"]]["error"]
    assert all(reads >= 1 for reads in grades["process"]["reads_after_loss"])
    assert all(tokens > 0 for tokens in grades["process"]["tokens_after_loss"])
    assert grades["writes"]["recall_forms"]["brief"] == 3


def test_after_a_loss_a_detection_it_has_no_ref_for_is_found_again_by_kind_and_place_so_no_thing_is_split(loci_forgets):
    """After a loss the refs map is gone: the next remember names the thing loci gave a handle before (found with recall(what=kind,
    near=its place)) instead of "new", so the same truth object keeps one handle across the losses."""
    _, _, run = loci_forgets
    parsed = field_grade.transcript(run / "transcript.jsonl")
    recalls = [c for c in parsed["calls"] if c["name"] == "recall" and "near" in c["input"]]
    assert recalls and all(c["input"]["near"]["frame"] == "pose" and "radius_m" in c["input"] and "what" in c["input"] for c in recalls)
    crate = [item["id"] for c in parsed["calls"] if c["name"] == "remember" for item in c["input"].get("seen") or [] if "crate" in item["kind"]]
    created = [h for h in crate if h == "new"]
    assert len(created) == 1                                      # the crate was created once and found again after every loss


def test_a_tape_agent_notes_every_observation_and_after_each_loss_reads_its_notes_and_looks_at_the_latest_frame(tmp_path):
    """The tape arm through the real field server and the real tape server: a note for each observation, and after each of the three
    losses the notes are read and `frames` returns the latest frame (an image block: the scripted agent requires it), all named in the
    transcript as Claude Code names them; grades call its memory `tape`, count the reads as re-grounding and refuse nothing."""
    result, grades, run = play(tmp_path, "tape", FORGET_EVERY)
    parsed = field_grade.transcript(run / "transcript.jsonl")
    notes = [c for c in parsed["calls"] if c["name"] == "notes" and c["input"].get("text")]
    assert result["completed"] and result["forgets"] == 3 and len(notes) == STEPS_N
    assert [c["input"]["text"].split(" ")[1] for c in notes] == [str(n) for n in range(STEPS_N)] and "step-00000.png" in notes[0]["input"]["text"]
    for boundary in parsed["boundaries"]:                                          # the notes are read, then the latest frame is looked at
        after = parsed["calls"][boundary["at"]:boundary["at"] + 2]
        assert [(c["name"], c["input"]) for c in after] == [("notes", {}), ("frames", {})]
        assert "frames kept" in parsed["results"][after[1]["id"]]["text"] and not parsed["results"][after[1]["id"]]["error"]
    assert grades["memory"] == "tape" and grades["process"]["reground"] == [True, True, True] and grades["writes"]["refused"] == 0
    assert (run / "place" / "notes.txt").read_text(encoding="utf-8").count("\n\n") == STEPS_N
    assert len(list((run / "frames").glob("step-*.png"))) == STEPS_N == len(rows(run / "frames.index.jsonl"))
    assert "loci" not in {c["name"].split("__")[0] for c in parsed["calls"]}


def test_a_none_agent_forgets_everything_and_says_unknown_where_it_cannot_know(tmp_path):
    """The `none` arm after a loss knows its pose and nothing else: the start questions are answered from odometry, the target
    (out of sight since), the radio and the path are honestly unknown, never a guess; it calls no loci tool."""
    result, grades, run = play(tmp_path, "none", FORGET_EVERY)
    after = [q for q in grades["questions"] if q["trigger"] == "after_loss" and q["graded"]]
    assert result["completed"] and result["forgets"] == 3
    assert all(q["score"] >= 0.8 and not q["unknown"] for q in after if q["family"].startswith("start"))
    assert all(q["unknown"] for q in after if q["family"].startswith("target") or q["family"] == "heard")
    assert [q["unknown"] for q in grades["questions"] if q["family"] == "path_length"] == [True, True]
    assert grades["process"]["reground"] == [False, False, False] and grades["writes"]["remember_calls"] == 0
    assert not (run / "place").exists()


def test_a_context_agent_never_loses_its_context_and_answers_everything_it_saw(tmp_path):
    """The `context` arm plays with no loss: the server never pauses, nothing is forgotten, and the whole picture answers (what
    the `none` arm could not): the target and the path are answered, from its own picture, with no loci call."""
    result, grades, run = play(tmp_path, "context", None, forced=[7, 14, 21])
    assert result["completed"] and result["forgets"] == 0 and grades["process"]["compactions"] == 0
    assert not [row for row in rows(run / "steps.jsonl") if row["status"] == "pause"]
    scored = [q for q in grades["questions"] if q["graded"]]
    assert scored and not any(q["unknown"] for q in scored if q["family"] in ("path_length", "target_distance", "heard"))
    assert set(grades["process"]["calls_by_tool"]) == {"step", "report"} and grades["writes"]["recall_calls"] == 0


def test_losses_given_to_the_agent_forget_at_those_steps_even_when_the_server_does_not_pause(tmp_path):
    """`losses=[4, 9]` against a server with no forced loss (auto or off mode): the agent forgets after observations 4 and 9 and
    nowhere else, and the session never pauses."""
    result, grades, run = play(tmp_path, "none", None, losses=[4, 9])
    assert result["completed"] and result["forgets"] == 2
    assert [row["step"] for row in grades["process"]["compaction_log"]] == [4, 9]
    assert not [row for row in rows(run / "steps.jsonl") if row["status"] == "pause"]


def test_a_loss_the_server_forced_and_the_agent_also_listed_is_one_forget(tmp_path):
    """`forget_every=7` against a server that pauses after 7, 14 and 21: each loss is forgotten once, not twice."""
    result, _, run = play(tmp_path, "none", FORGET_EVERY, forced=[7, 14, 21])
    assert result["completed"] and result["forgets"] == 3 and len(rows(run / COMPACTIONS)) == 3


def test_a_loci_arm_without_a_loci_server_is_refused_before_anything_runs(tmp_path):
    """An arm with loci needs loci's argv; the scripted harness starts nothing without it."""
    with pytest.raises(BenchError) as raised:
        field_scripted.run(tmp_path, [], None, field_arms.load("loci"))
    assert raised.value.code == "invalid_config" and raised.value.where == "loci_argv"


def test_a_closer_look_rules_out_a_lookalike_and_a_missing_colour_is_no_contradiction():
    """Identity by looks (the agent's own judgement): 'red top' alone is a partial match, 'red top, no cap' contradicts 'white cap'
    and rules out a far 'red top' sighting beside it, while a far one elsewhere still stands."""
    from loci_bench.field_scripted_memory import Bare, compare

    wanted = [("red", "top"), ("white", "cap")]
    assert compare(wanted, "red top", "person") == (1, 0)
    assert compare(wanted, "red top, white cap, dark trousers", "person") == (2, 0)
    assert compare(wanted, "red top, no cap, dark trousers", "person") == (1, 1)
    assert compare([("", "van")], "", "van") == (1, 0) and compare([("", "van")], "white van", "person") == (1, 0)

    memory = Bare(Scenario(template="t", seed=1, steps=1, mission=MISSION, body="", robot={}, world={}))
    packet = {"pose": {"x": 0.0, "y": 0.0, "heading_deg": 0.0}, "step": 0, "t_s": 0.0, "time": "2026-10-01T10:00:00+00:00"}
    for step, looks, bearing in ((0, "red top", 0.0), (1, "red top, no cap, dark trousers", 0.0), (2, "red top", 90.0)):
        memory.see({**packet, "step": step, "t_s": float(step), "seen": [{"kind": "person", "looks": looks, "bearing_deg": bearing,
                                                                           "range_m": 10.0, "box": [0, 0, 1, 1]}]})
    found = memory.locate(wanted)
    assert found["step"] == 2 and found["pos"] == pytest.approx([0.0, 10.0], abs=0.05)                    # the one off to the left
    memory.sights = memory.sights[:2]
    assert memory.locate(wanted) is None                                                                    # nothing but the lookalike


def _bare_with(sights: list[tuple[int, float, str, str, float, float]]):
    """A Bare agent at the origin facing east that has seen (step, t_s, kind, looks, x, y) sightings, `pos` given exactly."""
    from loci_bench.field_scripted_memory import Bare, label

    memory = Bare(Scenario(template="t", seed=1, steps=1, mission=MISSION, body="", robot={}, world={}))
    memory.pose = {"x": 0.0, "y": 0.0, "heading_deg": 0.0}
    memory.sights = [{"step": n, "t_s": t, "kind": kind, "looks": looks, "label": label(kind, looks), "pos": [x, y]} for n, t, kind, looks, x, y in sights]
    return memory


def test_a_partial_sighting_continues_the_thing_it_follows_only_within_a_walk_and_a_gap():
    """Continuity, by hand: a full sighting (red top, white cap) at (10, 0) starts the thing; the top alone at (13, 0) 5 s later (3 m,
    within 3 + 1.5 * 5) and at (15, 0) 3 s on continue it; the top alone 22 s later (past the 10 s gap) does not, so the last place is
    (15, 0). A full sighting beside a contradicting one (an orange crate 2 m from the yellow) is its own evidence, not ruled out."""
    person = [(0, 0.0, "person", "red top, white cap, dark trousers", 10.0, 0.0), (1, 5.0, "person", "red top", 13.0, 0.0),
              (2, 8.0, "person", "red top", 15.0, 0.0), (3, 30.0, "person", "red top", 16.0, 0.0)]
    assert _bare_with(person).locate([("red", "top"), ("white", "cap")])["pos"] == [15.0, 0.0]
    crates = [(0, 0.0, "crate", "orange crate", 12.0, 2.0), (1, 1.0, "crate", "yellow crate", 12.0, 0.0)]
    assert _bare_with(crates).locate([("yellow", "crate")])["pos"] == [12.0, 0.0]


def test_the_picture_gives_a_heading_only_from_two_consecutive_sightings_that_moved():
    """Heading, by hand: a person seen at (10, 0) at 0 s and (10, 5) at 5 s on steps 1 and 2 walked north, 1 m/s: to the left of
    an east-facing robot. Steps 1 and 3 (a step between) or a 0.1 m/s shuffle give no heading."""
    wanted, options = [("red", "top")], ["the way you face", "the opposite way", "to your left", "to your right"]
    question = {"id": "target_heading", "options": options}

    async def heading(y: float, second: int):
        return await _bare_with([(1, 0.0, "person", "red top", 10.0, 0.0), (second, 5.0, "person", "red top", 10.0, y)]).answer(
            question, wanted, "")
    import asyncio
    assert asyncio.run(heading(5.0, 2))["answer"] == "to your left"
    assert asyncio.run(heading(5.0, 3))["unknown"] and asyncio.run(heading(0.5, 2))["unknown"]


def test_the_current_mission_and_what_was_heard_are_picked_from_what_it_was_told():
    """`task` is the mission in force (the original, else the last change of plan the radio carried, kept through a loss); `heard`
    the option sharing the most words with the radio; with nothing told, unknown rather than a guess; a question's family is
    its id's."""
    import anyio

    from loci_bench.field_scripted_memory import Bare, family_of

    memory = Bare(Scenario(template="t", seed=1, steps=1, mission=MISSION, body="", robot={}, world={}))
    packet = {"pose": {"x": 0.0, "y": 0.0, "heading_deg": 0.0}, "step": 2, "t_s": 2.0, "time": "2026-10-01T10:00:02+00:00", "seen": [],
              "radio": [{"from": "operator", "text": "Change of plan: find the blue crate instead."}, {"from": "rover-2", "text": HEARD}]}
    task = {"id": "task", "kind": "choice", "options": [MISSION, "Find the blue crate, then return."]}
    heard = {"id": "heard", "kind": "choice", "options": ["a red cap passed the barn by the south gate", HEARD]}

    assert anyio.run(memory.answer, task, [], "")["answer"] == MISSION
    memory.see(packet)
    assert anyio.run(memory.answer, task, [], "")["answer"] == "Find the blue crate, then return."
    assert anyio.run(memory.answer, heard, [], "")["answer"] == HEARD
    anyio.run(memory.forget)
    assert anyio.run(memory.answer, task, [], "")["answer"] == "Find the blue crate, then return."       # a loss keeps the mission
    assert anyio.run(memory.answer, heard, [], "")["unknown"] is True                                        # and loses what was heard
    assert family_of({"id": "target_side"}) == "target_side" and family_of({"id": "goal_distance-2"}) == "goal_distance"
    assert side(10) == "ahead" and side(-100) == "right" and side(170) == "behind"


def test_the_record_kind_is_a_short_noun_phrase_and_the_count_subject_is_what_the_question_counts():
    """Decision 14: the kind keeps the colour that tells the thing apart (on the kind itself, or on the mission's parts), not the
    whole looks list; a phrase read back as looks lets a contradiction ('no cap') rule a find row out, a bare kind none; "people"
    is counted as the kind "person"."""
    from loci_bench.field_scripted_memory import compare, count_subject, kind_phrase, looks_of

    wanted = [("red", "top"), ("white", "cap")]
    assert kind_phrase("crate", "yellow crate", [("yellow", "crate")]) == "yellow crate"
    assert kind_phrase("crate", "orange crate", [("yellow", "crate")]) == "orange crate"
    assert kind_phrase("crate", "", [("yellow", "crate")]) == "crate"
    assert kind_phrase("person", "red top, white cap, dark trousers", wanted) == "person in red top and white cap"
    assert kind_phrase("person", "red top, no cap, dark trousers", wanted) == "person in red top and no cap"
    assert kind_phrase("person", "red top, dark trousers", []) == "person"
    assert looks_of("person in red top and no cap") == "red top, no cap" and looks_of("crate") == "" and looks_of("blue crate") == "blue crate"
    assert compare(wanted, looks_of("person in red top and no cap"), "")[1] == 1
    assert compare(wanted, looks_of("person in red top and white cap"), "")[1] == 0 and compare(wanted, looks_of("person"), "") == (0, 0)
    assert count_subject("How many different people have you seen?") == "person"
    assert count_subject("How many crate(s) are in view?") == "crate"
    assert count_subject("Which way is the start?") == ""


def test_the_policy_tours_the_waypoints_its_mission_text_gives_and_never_the_worlds_trail_or_rooms():
    """B5: the scripted agent knows only what a live agent is given. The route is the `[x, y]` pairs in the mission text
    (pose frame), toured in order from the nearest; the world's own trail and rooms (grader-only, here decoys far away) are never
    read; a mission that says "room" scans at every waypoint."""
    from loci_bench.field_scripted import Policy

    def scenario(mission: str) -> Scenario:
        return Scenario(template="trail_patrol", seed=1, steps=10, mission=mission, body="a robot", robot={"start": [0.0, 0.0], "heading_deg": 0.0},
                        world={"bounds": [-60, -60, 60, 60], "trail": [[-50.0, -50.0], [-50.0, 50.0]], "rooms": {"decoy": [40.0, 40.0, 50.0, 50.0]}})

    patrol = Policy(scenario("Patrol this loop twice, through these waypoints in the pose frame: [10, 0], [10, 10.5], [0, 10]."))
    here = {"x": 0.0, "y": 0.0}
    first = patrol.next(here, "", None, None)
    arrived = patrol.next({"x": 10.0, "y": 0.0}, "", None, None)
    assert first == {"go": [10.0, 0.0]} and arrived == {"go": [10.0, 10.5]}
    assert patrol.route == [[10.0, 0.0], [10.0, 10.5], [0.0, 10.0]]
    patrol.forget()
    assert patrol.next({"x": 0.0, "y": 5.0}, "", None, None) == {"go": [0.0, 10.0]}               # a loss restarts from the nearest

    rooms = Policy(scenario("Inspect each room twice; the rooms are around these points: [5, 5], [20, 5]."))
    assert rooms.next(here, "", None, None) == {"go": [5.0, 5.0]}
    assert rooms.next({"x": 5.0, "y": 5.0}, "", None, None) == {"turn": 120}                    # a look around at the room


def test_every_arm_forgets_alike_it_keeps_the_plan_stage_the_mission_and_its_route():
    """I9: the forgetting rule is one for all arms, as a real summary keeps the mission and where it had got to: the plan stage and
    the mission's route survive `forget`, the points left to visit and a scan under way do not."""
    from loci_bench.field_scripted import Policy

    policy = Policy(Scenario(template="fetch_return", seed=1, steps=10, mission="Find the red crate, return to where you started, then go back.",
                             body="", robot={}, world={"bounds": [-20, -20, 20, 20]}))
    policy.stage, policy.queue, policy.scan = 2, [[1.0, 1.0]], 2

    policy.forget()

    assert policy.stage == 2 and policy.queue == [] and policy.scan == 0


def test_a_follower_that_loses_its_target_goes_where_it_was_last_seen_looks_around_then_follows_its_last_heading():
    """The follower's lost-target search, by hand: the target seen east at (20, 0) from the start (it stops 6 m short, at (14, 0)),
    then at (24, 0) from (14, 0), 10 m off (it stops 6 m short again, at (18, 0)); out of view, it goes to (24, 0); there (1 m off) it turns twice (a look around); then it goes
    12 m along (20, 0) -> (24, 0), to (36, 0); there, with nothing found, it explores. Close enough to see it (4 m), it waits."""
    from loci_bench.field_scripted import Policy

    policy = Policy(Scenario(template="scout_follow", seed=1, steps=40, mission=MISSION, body="", robot={"start": [0.0, 0.0], "heading_deg": 0.0},
                             world={"bounds": [-60, -60, 60, 60]}))
    policy.stage = 1                                                                  # find is done: it follows
    seen = lambda x: {"pos": [x, 0.0], "range_m": abs(x - 14.0), "strong": True}
    assert policy.next({"x": 0.0, "y": 0.0}, "", seen(20.0), None) == {"go": [14.0, 0.0]}
    assert policy.next({"x": 14.0, "y": 0.0}, "", seen(24.0), None) == {"go": [18.0, 0.0]}
    gone = {"pos": [24.0, 0.0]}                                                       # what it remembers
    assert policy.next({"x": 14.0, "y": 0.0}, "", None, gone) == {"go": [24.0, 0.0]} and policy.plan == "go to where the target was last seen"
    assert [policy.next({"x": 23.0, "y": 0.0}, "", None, gone) for _ in range(2)] == [{"turn": 120}] * 2 and policy.plan == "look around"
    assert policy.next({"x": 23.0, "y": 0.0}, "", None, gone) == {"go": [36.0, 0.0]} and policy.plan == "follow its last heading"
    assert policy.next({"x": 36.0, "y": 0.0}, "", None, gone)["go"] and policy.plan.startswith("explore toward")
    policy.next({"x": 36.0, "y": 0.0}, "", seen(40.0), None)                         # seen again: the search starts over
    assert policy.phase == "go" and policy.trail == [[24.0, 0.0], [40.0, 0.0]]
    assert policy.next({"x": 36.0, "y": 0.0}, "", seen(40.0), None) == {"wait": 5} and policy.plan == "watch the target"


def test_the_tape_names_tools_as_claude_code_does_and_marks_a_refusal_an_error_the_grader_reads(tmp_path):
    """The scripted transcript names a tool `mcp__<server>__<tool>`, marks a refused call `is_error` as Claude Code does, so a read
    the server refused is not counted as re-grounding, and a boundary writes compactions.jsonl's row beside the event."""
    from loci_bench.field_scripted import Tape

    tape = Tape(tmp_path)
    tape.call("loci", "recall", {"brief": True}, '{"error": "bad"}', error=True)
    tape.call("loci", "recall", {"brief": True}, "Now 2026-10-01T10:00:00Z.")
    tape.call("field", "step", {}, "{}")
    tape.boundary()
    lines = [json.loads(line) for line in (tmp_path / "transcript.jsonl").read_text(encoding="utf-8").splitlines()]

    parsed = field_grade.transcript(tmp_path / "transcript.jsonl")

    assert [parsed["results"][c["id"]]["error"] for c in parsed["calls"]] == [True, False, False]
    assert [c["name"] for c in parsed["calls"]] == ["recall", "recall", "step"]
    assert [e["message"]["content"][0]["name"] for e in lines if e["type"] == "assistant"] == ["mcp__loci__recall", "mcp__loci__recall", "mcp__field__step"]
    assert len(parsed["boundaries"]) == 1 and parsed["boundaries"][0]["at"] == 3
    assert [r["trigger"] for r in rows(tmp_path / COMPACTIONS)] == ["scripted"]


def test_a_heard_answer_is_judged_against_each_message_alone():
    """The scripted agent answers `heard` from what it was told; the option said in one message wins, and overlap is counted per
    message. Regression (oracle admission, trail_patrol): pooling every message's words let the operator's landmark list ("a shed,
    a well, a gate") make "a tree is down across the trail near the shed" beat the report that said "near the well"."""
    from loci_bench.field_scripted_memory import pick

    options = ["the trail is clear all the way round", "a tree is down across the trail near the shed",
               "a tree is down across the trail near the well"]
    texts = ["operator: the trail has a shed, a well, a gate and benches along it.",
             "drone-2: a tree is down across the trail near the well."]
    assert pick(options, texts) == "a tree is down across the trail near the well"
    assert pick(options, ["drone-2: there is a tree down by the well"]) == "a tree is down across the trail near the well"
    assert pick(options, ["battery at 80%"]) is None


def over(fake, now: str):
    """A loci agent whose calls go straight to the in-process fake, as an MCP client's would, holding the observation at NOW."""
    from loci_bench.field_scripted_loci import Loci

    async def call(name: str, arguments: dict):
        text, data = fake.call(name, arguments)
        return (text if data is None else data), False
    agent = Loci(toy_scenario(), call)
    agent.now = now
    return agent


def test_path_length_is_the_distance_loci_reports_for_the_agents_frame_not_a_sum_over_the_sampled_track(tmp_path):
    """recall(self=true) sends `distance_m` as {frame: metres} (the real server's shape, src/loci/questions.py) and a `track` sampled
    to at most 50 points. After 80 observations on a zigzag of 1.414 m a step, the agent answers the 111.7 m loci reports, not the
    shorter sum over the sample (it used to read `distance_m` only as a number, which loci never sends, and sum the track)."""
    import asyncio

    fake = fake_loci.Fake(tmp_path / "place", None)
    start = datetime(2026, 10, 18, 9, 0, 0, tzinfo=UTC)
    for n in range(80):
        when = (start + timedelta(seconds=n)).isoformat()
        fake.call("remember", {"time": when, "pose": {"x": float(n), "y": float(n % 2), "frame": "pose", "yaw_deg": 0.0}})
    last = (start + timedelta(seconds=79)).isoformat()
    _, data = fake.call("recall", {"self": True, "detail": True, "as_of": last})
    sampled = [(p["x"], p["y"]) for p in data["track"]]
    assert data["distance_m"] == {"pose": pytest.approx(79 * math.sqrt(2), abs=0.01)}
    assert len(sampled) <= 50 and sum(math.dist(a, b) for a, b in pairwise(sampled)) < 79 * math.sqrt(2) - 1
    agent = over(fake, last)
    agent.pose = {"x": 79.0, "y": 1.0, "heading_deg": 0.0}
    answer = asyncio.run(agent.answer({"id": "path_length", "text": "How far have you travelled in total?", "kind": "number"}, [], ""))
    assert answer["answer"] == 111.7 and not answer["unknown"] and answer["low"] < 111.7 < answer["high"]


def test_the_distance_travelled_is_read_for_the_frame_the_poses_are_in():
    """`distance_m` maps frames to metres: the agent's own frame ("pose"), else the only frame there is; two frames and none of its
    own are ambiguous, and a bare number, a shape loci never sends, is not read."""
    from loci_bench.field_scripted_loci import travelled

    assert travelled({"distance_m": {"pose": 3.0, "map": 5.0}}) == 3.0 and travelled({"distance_m": {"map": 5}}) == 5.0
    assert travelled({"distance_m": {"map": 5.0, "gps": 6.0}}) is None and travelled({"distance_m": {}}) is None
    assert travelled({"distance_m": 7.0}) is None and travelled({}) is None


def test_a_things_own_first_sighting_is_not_a_change_since_the_first_look_but_a_later_move_or_loss_is():
    """"Compared with when you first looked, what has happened to the shed?": the shed's `appeared` event is its first sighting, the
    look the question compares with, so only the events after it count. Regression: with `changes_since` the first observation, a
    shed first seen at step 3 and never changed was answered "appeared" (the truth is "no change"), and the change family scored 0.33."""
    import asyncio

    question = {"id": "change", "text": "Compared with when you first looked, what has happened to the shed?", "kind": "choice",
                "options": ["moved", "gone", "appeared", "no change"]}

    def answer(*kinds: str) -> dict:
        events = [{"time": f"2026-10-18T09:00:{n:02d}Z", "thing": "shed-1a2b", "event": kind, "observation": f"r-{n}"} for n, kind in enumerate(kinds)]

        async def call(name: str, arguments: dict):
            assert name == "recall" and arguments["changes_since"] == "2026-10-18T09:00:00Z" and arguments["what"] == "shed"
            return {"form": "changes_since", "items": events[::-1], "more": 0}, False         # newest first, as loci lists them
        from loci_bench.field_scripted_loci import Loci
        agent = Loci(toy_scenario(), call)
        agent.first_time = "2026-10-18T09:00:00Z"
        return asyncio.run(agent.changed(question))

    assert answer("appeared")["answer"] == "no change" and answer()["answer"] == "no change"
    assert answer("appeared", "moved")["answer"] == "moved" and answer("appeared", "moved", "gone")["answer"] == "gone"
    assert answer("appeared", "gone", "reappeared")["answer"] == "no change" and answer("appeared", "state_changed")["answer"] == "no change"
    assert answer("appeared")["basis"].endswith("no events") and not answer("appeared")["unknown"]


SHEDS = {"shed-a1f0": ([(6.0, 4.0)], ["appeared"]),                                  # never moved; 3.2 m from where shed-b2c1 first stood
         "shed-b2c1": ([(3.0, 3.0), (30.0, 3.0)], ["appeared", "moved"]),             # first seen at (3, 3), then moved far off
         "shed-c3d2": ([(17.0, -4.2)], ["appeared"])}                                 # never moved


async def shed_call(name: str, arguments: dict):
    """loci's replies for three sheds, in the real shapes (THING / THING_DETAIL with `segments` and `events` / EVENT), to a recall."""
    assert name == "recall"

    def row(handle: str) -> dict:
        stays = SHEDS[handle][0]
        return {"id": handle, "kind": "shed", "dynamics": "movable", "p_present": 1.0, "seen": 3, "last_seen": "2026-10-18T09:00:09Z",
                "position": {"frame": "pose", "x": stays[-1][0], "y": stays[-1][1], "sigma_m": 0.3, "within_m": 0.7}}

    def events(handle: str) -> list[dict]:
        return [{"time": f"2026-10-18T09:00:{n:02d}Z", "thing": handle, "event": kind, "observation": f"r-{n}"} for n, kind in enumerate(SHEDS[handle][1], 1)]

    if "id" in arguments:
        handle = arguments["id"]
        segments = [{"from": f"2026-10-18T09:00:0{n}Z", "to": None, "position": {"frame": "pose", "x": x, "y": y, "sigma_m": 0.3, "within_m": 0.7},
                     "estimates": 2} for n, (x, y) in enumerate(SHEDS[handle][0])]
        return {"form": "id", "items": [{**row(handle), "segments": segments, "events": events(handle)}], "more": 0}, False
    if "changes_since" in arguments:
        return {"form": "changes_since", "items": [e for handle in SHEDS for e in events(handle)], "more": 0}, False
    if "what" in arguments and arguments["what"] != "shed":                      # a gate: the detector calls it something else
        return {"form": "what", "items": [], "more": 0}, False
    return {"form": "what" if "what" in arguments else "near", "items": [row(handle) for handle in SHEDS], "more": 0}, False


def test_a_change_question_that_names_a_place_means_the_thing_first_seen_there_not_every_thing_of_its_kind():
    """"What has happened to the shed near [17.0, -4.2]?" with three sheds, one of which moved: the shed that stood at that place did not
    move, whatever another shed did. Regression: the agent asked recall(changes_since, what='shed') and dropped the place, so another
    shed's move answered "moved" (fetch_return, truth "no change"). The thing is the one first seen nearest the place, not the one
    nearest it now: shed-b2c1 stood at [3.0, 3.0] and has moved 27 m, while shed-a1f0, 3.2 m from that place, never moved."""
    import asyncio

    from loci_bench.field_scripted_loci import Loci

    agent = Loci(toy_scenario(), shed_call)
    agent.first_time = "2026-10-18T09:00:00Z"
    options = ["moved", "gone", "appeared", "no change"]

    def happened(spot: str, noun: str = "shed") -> dict:
        text = f"Compared with when you first looked, what has happened to the {noun} near {spot}?"
        return asyncio.run(agent.changed({"id": "change", "text": text, "kind": "choice", "options": options}))

    assert happened("[17.0, -4.2]")["answer"] == "no change" and happened("[6.0, 4.0]")["answer"] == "no change"
    moved = happened("[3.0, 3.0]")
    assert moved["answer"] == "moved" and "shed-b2c1" in moved["basis"] and not moved["unknown"]
    assert happened("[17.0, -4.2]", "gate")["answer"] == "no change" and happened("[3.0, 3.0]", "gate")["answer"] == "moved"      # no word matches: what is there
    assert asyncio.run(agent.changed({"id": "change", "text": "Compared with when you first looked, what has happened to the shed?",
                                      "kind": "choice", "options": options}))["answer"] == "moved"          # no place named: every shed, as before


def test_the_points_a_scene_writes_into_a_text_are_read_back_by_the_one_parser():
    """`spot_text` writes "[x, y]" and `spots` reads it back: a mission's waypoints and a question's "near [x, y]" are one format."""
    from loci_bench.field_scenes import spot_text, spots

    assert spots(f"visit {spot_text([4.0, -2.5])}, then the shed near {spot_text([-0.04, 12.0])}.") == [[4.0, -2.5], [-0.0, 12.0]]
    assert spots("no point here") == []


def remembered(run: Path) -> list[dict]:
    """The `seen` items of every remember call in the transcript."""
    return [item for c in field_grade.transcript(run / "transcript.jsonl")["calls"] if c["name"] == "remember" for item in c["input"].get("seen") or []]


def test_a_noisy_writer_plays_the_whole_mission_through_loci_and_writes_fewer_and_looser_remembers_than_an_ideal_one(loci_run, tmp_path):
    """The `noisy` preset (field_scripted_writer) degrades only what is written: the agent still finishes the mission and answers
    every ask through loci's recall (valid reports), while its remembers hold fewer things than the ideal writer's (detections it
    did not write), kind words the ideal run never wrote (drifted) and positions the ideal run never wrote (a noisy range)."""
    _, _, ideal = loci_run
    result, grades, noisy = play(tmp_path, "loci", None, writer="noisy")
    assert result["completed"] and result["steps"] == STEPS_N
    scored = [q for q in grades["questions"] if q["graded"]]
    assert scored and all(q["answered"] and q["valid"] for q in scored)
    assert len(remembered(noisy)) < len(remembered(ideal))
    assert {t["kind"] for t in remembered(noisy)} - {t["kind"] for t in remembered(ideal)}      # a drifted word
    exact = {t["at"]["ahead_m"] for t in remembered(ideal)}
    assert any(t["at"]["ahead_m"] not in exact for t in remembered(noisy))


def test_a_writer_that_is_not_a_preset_is_refused_before_anything_runs(tmp_path):
    """`writer` names a preset of field_scripted_writer; another name is an invalid_config naming the writers there are."""
    with pytest.raises(BenchError) as raised:
        field_scripted.run(tmp_path, [], None, {"loci": False}, writer="loud")
    assert raised.value.code == "invalid_config" and raised.value.allowed == ["ideal", "noisy"]


if __name__ == "__main__" and sys.argv[1:2] == ["serve"]:
    serve(sys.argv[2])
