"""The scripted field agent's write noise (field_scripted_writer, used by field_scripted_loci's `record`): the ideal writer copies
every detection, each dial of the noisy one has its own observable effect on the remember it sends, and the noise is a function of
the task (template, seed) and the detection alone, so every arm of a task is hit alike. Remembers are made by hand from three
detections (a yellow crate, the mission's person and a van) at known ranges, sent to a stand-in for loci's server."""
from __future__ import annotations

import asyncio
import math

import pytest

from loci_bench import field_scripted_writer
from loci_bench.field_scripted_loci import Loci
from loci_bench.field_scripted_writer import WRITERS, Dials, Draw, Writer, drift_kind
from loci_bench.field_types import Scenario

MISSION = "Find the person in a red top and white cap, then follow them."
POSE = {"x": 0.0, "y": 0.0, "heading_deg": 0.0}
CRATE = {"id": "d1", "kind": "crate", "looks": "yellow crate", "box": [100, 100, 140, 140], "bearing_deg": 0.0, "range_m": 10.0, "range_sigma_m": 0.7}
PERSON = {"id": "d2", "kind": "person", "looks": "red top, white cap, dark trousers", "box": [200, 50, 230, 150], "bearing_deg": 90.0,
          "range_m": 6.0, "range_sigma_m": 0.5}
VAN = {"id": "d3", "kind": "van", "looks": "", "box": [300, 90, 380, 150], "bearing_deg": -90.0, "range_m": 15.0, "range_sigma_m": 0.9}


def scenario(seed: int = 1) -> Scenario:
    return Scenario(template="scout_follow", seed=seed, steps=24, mission=MISSION, body="a robot", robot={}, world={})


def packet(step: int, *seen: dict) -> dict:
    return {"pose": POSE, "step": step, "t_s": float(step), "time": "2026-10-01T10:00:00Z", "frame": f"step-{step:05d}.png", "seen": list(seen),
            "radio": []}


class Server:
    """A stand-in for loci's server: it keeps the calls and answers a remember with the handles in `handles` (in the order of `seen`)."""

    def __init__(self):
        self.calls: list[tuple[str, dict]] = []
        self.handles: list[str] = []

    async def __call__(self, name: str, arguments: dict):
        self.calls.append((name, arguments))
        return ({"handles": self.handles} if name == "remember" else "ok"), False


def record(memory: Loci, step: int, *seen: dict) -> tuple[dict, list]:
    """The `seen` and `note` of the remember the agent sent for these detections, and the (detection, place) of each thing in it."""
    server = memory.call
    before = len(server.calls)
    dets = asyncio.run(memory.record(packet(step, *seen), "explore"))
    sent = next(arguments for name, arguments in server.calls[before:] if name == "remember")
    return {"seen": sent.get("seen", []), "note": sent["note"]}, dets


def loci(writer: str = "ideal", seed: int = 1) -> Loci:
    return Loci(scenario(seed), Server(), writer)


def dial(monkeypatch, **dials) -> str:
    """A writer preset with just these dials on."""
    monkeypatch.setitem(WRITERS, "probe", Dials(**dials))
    return "probe"


def test_the_ideal_writer_copies_every_detection_exactly():
    """`ideal` copies every detection: one seen item per detection with its position relative to the pose (ahead r cos b, left r sin b,
    the detector's stated sigma), the mission's colour-and-noun kind words, the dynamics of its kind and `new` ids."""
    written, dets = record(loci(), 0, CRATE, PERSON, VAN)
    assert written["seen"] == [
        {"id": "new", "kind": "yellow crate", "dynamics": "movable", "at": {"ahead_m": 10.0, "left_m": 0.0, "sigma_m": 0.7}},
        {"id": "new", "kind": "person in red top and white cap", "dynamics": "mobile", "at": {"ahead_m": 0.0, "left_m": 6.0, "sigma_m": 0.5}},
        {"id": "new", "kind": "van", "dynamics": "mobile", "at": {"ahead_m": 0.0, "left_m": -15.0, "sigma_m": 0.9}}]
    assert [det["id"] for det, _ in dets] == ["d1", "d2", "d3"]


def test_miss_leaves_a_detection_out_and_what_it_writes_still_lines_up_with_its_detections(monkeypatch):
    """miss 1: nothing is written but the note. miss 0.5 over 20 observations: some detections are written and some are not, and each
    thing written is the detection `learn` will read its handle against (same place), so a missed one never shifts the handles onto
    its neighbours."""
    assert record(loci(dial(monkeypatch, miss=1.0)), 0, CRATE, PERSON, VAN) == ({"seen": [], "note": "next: explore"}, [])
    memory, written = loci(dial(monkeypatch, miss=0.5)), 0
    for step in range(20):
        made, dets = record(memory, step, CRATE, PERSON, VAN)
        assert [(t["at"]["ahead_m"], t["at"]["left_m"]) for t in made["seen"]] == [
            (round(det["range_m"] * math.cos(math.radians(det["bearing_deg"])), 2),
             round(det["range_m"] * math.sin(math.radians(det["bearing_deg"])), 2)) for det, _ in dets]
        written += len(made["seen"])
    assert 0 < written < 60


def test_range_noise_moves_each_written_range_and_leaves_the_stated_doubt_and_the_rest_alone(monkeypatch):
    """range_noise 0.3: every written range differs from the detector's yet stays within five sigma of it (at least 0.1 m), the stated
    sigma is still the detector's (so the doubt is understated), and kind, dynamics and id are as the ideal writer's."""
    ideal, _ = record(loci(), 0, CRATE, PERSON, VAN)
    noisy, _ = record(loci(dial(monkeypatch, range_noise=0.3)), 0, CRATE, PERSON, VAN)
    for mine, theirs in zip(noisy["seen"], ideal["seen"], strict=True):
        r_mine, r_theirs = math.hypot(mine["at"]["ahead_m"], mine["at"]["left_m"]), math.hypot(theirs["at"]["ahead_m"], theirs["at"]["left_m"])
        assert r_mine != pytest.approx(r_theirs) and abs(r_mine - r_theirs) <= 5 * 0.3 * r_theirs and r_mine >= 0.1
        assert mine["at"]["sigma_m"] == theirs["at"]["sigma_m"]
        assert {k: v for k, v in mine.items() if k != "at"} == {k: v for k, v in theirs.items() if k != "at"}


def test_word_drift_writes_a_synonym_or_drops_the_colour_of_every_kind_when_it_is_on_for_all(monkeypatch):
    """word_drift 1: the crate is a 'yellow box' or a bare 'crate', the person a 'pedestrian in red top and white cap' or a bare
    'person', the van (nothing to drop) a 'truck'; ranges and ids are untouched."""
    written, _ = record(loci(dial(monkeypatch, word_drift=1.0)), 0, CRATE, PERSON, VAN)
    crate, person, van = written["seen"]
    assert crate["kind"] in ("yellow box", "crate") and person["kind"] in ("pedestrian in red top and white cap", "person")
    assert van["kind"] == "truck"
    assert [round(math.hypot(t["at"]["ahead_m"], t["at"]["left_m"]), 1) for t in written["seen"]] == [10.0, 6.0, 15.0]
    assert {t["id"] for t in written["seen"]} == {"new"}


def test_ref_error_names_a_near_things_handle_for_a_new_one_and_never_the_same_handle_twice_in_a_remember(monkeypatch):
    """ref_error 1: after the crate is written and its handle learnt (the remember's reply), a van seen 3 m from it (new, by its
    kind) is written as the crate's handle, a near thing's; the crate seen again, judged the same, cannot take that handle too (a
    remember names a handle once) so it is written `new`."""
    memory = loci(dial(monkeypatch, ref_error=1.0))
    memory.call.handles = ["crate-ab12"]
    record(memory, 0, CRATE)
    near_van = {**VAN, "bearing_deg": 0.0, "range_m": 13.0}
    written, _ = record(memory, 1, near_van, CRATE)
    assert [(t["kind"], t["id"]) for t in written["seen"]] == [("van", "crate-ab12"), ("yellow crate", "new")]


@pytest.mark.parametrize(("draw", "ref", "near", "written"), [
    (Draw(0.5, 0.0, 0.5, 0.5, 0.5, 0.2), "crate-1", "van-2", "crate-1"),          # 0.5 is above the 0.2 dial: no slip
    (Draw(0.5, 0.0, 0.5, 0.5, 0.1, 0.2), "crate-1", "van-2", "new"),              # a slip, first kind: "new" for a seen thing
    (Draw(0.5, 0.0, 0.5, 0.5, 0.1, 0.7), "crate-1", "van-2", "van-2"),            # a slip, second kind: the near thing's handle
    (Draw(0.5, 0.0, 0.5, 0.5, 0.1, 0.7), "crate-1", None, "new"),                 # ... and none near: "new"
    (Draw(0.5, 0.0, 0.5, 0.5, 0.1, 0.2), "new", "van-2", "van-2"),                # a new thing is taken for the near one
    (Draw(0.5, 0.0, 0.5, 0.5, 0.1, 0.2), "new", None, "new")])                    # ... when there is one
def test_a_slipped_ref_is_new_or_a_near_things_handle(monkeypatch, draw, ref, near, written):
    """Writer.ref with a 20% dial, by hand: no slip above it, below it a seen thing is written `new` or as the near thing, and a
    new one as the near thing when there is one."""
    assert Writer(dial(monkeypatch, ref_error=0.2), "t", 1).ref(draw, ref, near) == written


@pytest.mark.parametrize(("kind", "how", "drifted"), [
    ("yellow crate", 0.2, "yellow box"), ("yellow crate", 0.7, "crate"),
    ("person in red top and white cap", 0.2, "pedestrian in red top and white cap"), ("person in red top and white cap", 0.7, "person"),
    ("van", 0.2, "truck"), ("van", 0.7, "truck"),                                  # a bare noun has no colour to drop: the synonym
    ("red sofa", 0.2, "sofa"), ("sofa", 0.7, "sofa")])                             # no synonym known: the colour, else unchanged
def test_a_drifted_kind_is_a_synonym_or_the_bare_noun(kind, how, drifted):
    """drift_kind by hand: the first choice is the synonym below 0.5, the bare noun above; whichever differs is used."""
    assert drift_kind(kind, how) == drifted


def test_the_noise_is_the_same_in_every_arm_of_a_task_and_another_task_gets_other_noise():
    """Pairing: the same (template, seed) draws the same noise however often it is asked, a detection's draw does not depend on what
    was drawn before it, and another seed's task is hit differently. A noisy record differs from the ideal one over the same
    observations."""
    steps = [(CRATE, PERSON, VAN), (VAN, CRATE), (PERSON,), (CRATE, PERSON, VAN), (PERSON, VAN)]

    def records(memory: Loci) -> list:
        return [record(memory, step, *seen)[0] for step, seen in enumerate(steps)]

    full, again, other, ideal = (records(loci(w, seed)) for w, seed in (("noisy", 1), ("noisy", 1), ("noisy", 2), ("ideal", 1)))
    assert full == again and full != other and full != ideal
    writer = Writer("noisy", "scout_follow", 1)
    first = writer.draw(3, 1)
    writer.draw(0, 0), writer.draw(3, 0)
    assert writer.draw(3, 1) == first == Writer("noisy", "scout_follow", 1).draw(3, 1)
    assert Writer("noisy", "fetch_return", 1).draw(3, 1) != first


def test_every_draw_is_taken_whether_or_not_its_dial_is_on_so_one_dial_leaves_the_others_choices_alone(monkeypatch):
    """Turning miss on does not change which kinds drift among the detections it keeps: the draw of each detection is keyed by its
    step and index, not by how many dials ask before it."""
    both = Dials(word_drift=0.5, miss=0.5)
    monkeypatch.setitem(WRITERS, "both", both)
    monkeypatch.setitem(WRITERS, "drift", Dials(word_drift=0.5))
    steps = range(12)
    kept = {}
    for name in ("both", "drift"):
        memory = loci(name)
        kept[name] = {(s, t["at"]["ahead_m"], t["at"]["left_m"]): t["kind"] for s in steps for t in record(memory, s, CRATE, PERSON, VAN)[0]["seen"]}
    assert kept["both"] and set(kept["both"]) < set(kept["drift"])
    assert all(kept["drift"][key] == kind for key, kind in kept["both"].items())


def test_the_presets_are_ideal_and_noisy_and_the_noisy_one_turns_every_dial_on():
    """The two presets a plan can name: ideal has every dial off, noisy every one on."""
    assert list(WRITERS) == ["ideal", "noisy"] and field_scripted_writer.WRITERS["ideal"] == Dials()
    assert all(value > 0 for value in vars(WRITERS["noisy"]).values())


@pytest.mark.parametrize(("heading", "choice"), [(0.0, "the way you face"), (180.0, "the opposite way"), (90.0, "to your left"),
                                                 (-90.0, "to your right")])
def test_the_heading_answer_translates_velocitys_heading_into_the_questions_options(heading, choice):
    """loci's velocity gives a heading in the pose frame; the question's options say 'the way you face', 'the opposite way', 'to your
    left' and 'to your right' relative to the robot's heading (0 here), so passing the number through would make the server refuse
    the report. Ahead is the way it faces, behind the opposite."""
    options = ["the way you face", "the opposite way", "to your left", "to your right"]
    row = {"id": "person-1234", "kind": "person in red top and white cap", "seen": 3, "last_seen": "2026-10-01T10:00:05Z",
           "position": {"frame": "pose", "x": 3.0, "y": 1.0, "sigma_m": 0.3, "within_m": 0.7}}

    async def call(name: str, arguments: dict):
        assert name == "recall"
        return {"items": [row if "what" in arguments else {**row, "velocity": {"speed_mps": 1.0, "heading_deg": heading}}]}, False

    memory = Loci(scenario(), call)
    memory.pose = POSE
    wanted = [("red", "top"), ("white", "cap")]
    answered = asyncio.run(memory.answer({"id": "target_heading", "text": "which way", "options": options}, wanted, "explore"))
    assert answered["answer"] == choice and not answered["unknown"]
