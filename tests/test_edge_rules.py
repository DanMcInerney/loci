"""BUILD-PLAN §1.8: one test per edge rule, E1 to E12. Lane 0 writes this file and nobody edits it afterwards: the owner of a rule
makes its test pass.

A test skips while its owner's code is absent: `loci.memory` (lane A1) is missing, or `derive` and `questions` (lane A2) are
still lane 0's stubs (`STUB = True`). From the phase-2 merge on nothing skips.

The beliefs rules (A2) are driven through `derive.derive` and `questions.answer` with claims written as `observation.compile`
would write them (BUILD-PLAN §1.6), so lane A2 can run them alone. The record rules (A1) are driven through `loci.open` and the
four `Memory` methods; where a rule needs both, there is one test of each half. Two things the plan leaves open are fixed here:
`Memory.claims` is the in-force claim list `Memory` keeps (E9), and `recall`'s `data["items"]` holds the answer's things, a single
THING_DETAIL for the `id` form."""
from __future__ import annotations

import importlib
import json
import re
import sqlite3
import subprocess
import sys
import time
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from loci import claims, contract, derive, questions, stamps
from loci.errors import LociError
from loci.ledger import Ledger

E2E = Path(__file__).resolve().parents[1] / "e2e"
T0 = stamps.seconds("2026-01-05T08:00:00.000000Z")                      # a world time well before the wall clock
KITCHEN, HALL, BEDROOM, GARAGE = "kitchen-4c1d", "hall-77c1", "bedroom-9f00", "garage-5e6f"
MUG, MUG_2, MUG_3, CHAIR = "mug-1a2b", "mug-2b3c", "mug-3c4d", "chair-4d5e"
DOOR, DOOR_2, SIGN = "door-3f2a", "door-9f01", "sign-6a7b"


# --- skips and helpers --------------------------------------------------------------------------------------------------

def need_memory():
    """Lane A1's `loci.open` and `Memory` (the old core has no `loci.memory`)."""
    pytest.importorskip("loci.memory")


def need_beliefs():
    if getattr(derive, "STUB", False) or getattr(questions, "STUB", False):
        pytest.skip("A2 not merged")


def import_e2e(name: str):
    if str(E2E) not in sys.path:
        sys.path.insert(0, str(E2E))
    return importlib.import_module(name)


@pytest.fixture
def make_memory(tmp_path):
    """`make_memory(files=None)` opens (and creates) a place under tmp_path; every one is closed at the end."""
    need_memory()
    import loci
    opened = []

    def make(files: Path | None = None, name: str = "home"):
        memory = loci.open(tmp_path / name, create=True, files=files, producer="agent")
        opened.append(memory)
        return memory
    yield make
    for memory in opened:
        memory.close()


@pytest.fixture
def files(tmp_path) -> Path:
    folder = tmp_path / "files"
    (folder / "sub").mkdir(parents=True)
    (folder / "k1.jpg").write_bytes(b"\xff\xd8\xff" + b"one" * 40)
    (folder / "b.jpg").write_bytes(b"\xff\xd8\xff" + b"twin" * 40)
    (folder / "c.jpg").write_bytes(b"\xff\xd8\xff" + b"twin" * 40)                 # the same bytes as b.jpg
    (folder / "sub" / "k2.jpg").write_bytes(b"\xff\xd8\xff" + b"two" * 40)
    return folder


def sql(place: Path, query: str, *args):
    """A read-only look at the record, as a test or a person with sqlite3 would take it."""
    connection = sqlite3.connect(f"{(place / 'ledger.sqlite').as_uri()}?mode=ro", uri=True)
    try:
        return connection.execute(query, args).fetchall()
    finally:
        connection.close()


def evidence_rows(place: Path) -> list[tuple]:
    return sql(place, "SELECT id, name FROM evidence ORDER BY recorded_at")


class Rows:
    """Claims as `observation.compile` writes them: values as said, record times one microsecond apart."""

    def __init__(self):
        self.claims: list[claims.Claim] = []
        self.looks: list[dict] = []                      # one look for each run, made with its first claim
        self.evidence: dict[str, dict] = {}

    def add(self, run: str, t: float, subject: str, attribute: str, value, uncertainty=None, evidence=()) -> claims.Claim:
        number = len(self.claims) + 1
        recorded = stamps.fmt(datetime(2026, 1, 5, 9, tzinfo=UTC) + timedelta(microseconds=number))
        if all(look["id"] != run for look in self.looks):
            self.looks.append({"id": run, "t": stamps.fmt(datetime.fromtimestamp(t, UTC)), "recorded_at": recorded, "files": []})
        self.claims.append(claims.Claim(f"c-{number:05d}", subject, attribute, value, uncertainty, t, recorded, run, tuple(evidence), run))
        return self.claims[-1]

    def without(self, predicate) -> Rows:
        """The rows left when `forget` has withdrawn the claims matching `predicate` (the looks stay)."""
        kept = Rows()
        kept.claims, kept.looks, kept.evidence = [claim for claim in self.claims if not predicate(claim)], self.looks, self.evidence
        return kept

    def pose(self, run: str, t: float, x: float = 0.0, y: float = 0.0, yaw_deg: float = 0.0) -> None:
        self.add(run, t, claims.SELF, "loci.pose", {"frame": "map", "x": x, "y": y, "yaw_deg": yaw_deg}, {"sigma_m": 0.1})

    def name(self, run: str, t: float, handle: str, name: str) -> None:
        """A thing made from a name: one `loci.name` claim and nothing else (E6)."""
        self.add(run, t, handle, "loci.name", name)

    def see(self, run: str, t: float, handle: str, kind: str, *, at=None, dynamics=None, inside=None, state=None, connects=None,
            evidence=()) -> None:
        self.add(run, t, handle, "loci.seen", {}, evidence=evidence)
        self.add(run, t, handle, "loci.kind", kind)
        if dynamics:
            self.add(run, t, handle, "loci.dynamics", dynamics)
        if at:
            self.add(run, t, handle, "loci.position", at, {"sigma_m": 0.1})
        if inside:
            self.add(run, t, handle, "loci.in", {"in": inside})
        if state:
            self.add(run, t, handle, "loci.state", state)
        if connects:
            self.add(run, t, handle, "loci.connects", {"to": connects})


def beliefs(rows: Rows, now: float, **options) -> derive.Beliefs:
    return derive.derive(rows.claims, now, looks=rows.looks, evidence=rows.evidence, **options)


def ask(b: derive.Beliefs, **question) -> tuple[str, dict]:
    return questions.answer(b, question)


def detail(data: dict) -> dict:
    """The one THING_DETAIL of an `id` answer."""
    return data["items"][0] if "items" in data else data


def item_ids(data: dict) -> list[str]:
    return [item["id"] for item in data["items"] if "id" in item]


def epoch(text: str) -> float:
    return datetime.fromisoformat(text).timestamp()


def mug_house() -> Rows:
    """Two rooms, three mugs and a chair: the kitchen holds mugs 1 and 2 and the chair, the garage mug 3."""
    rows = Rows()
    rows.pose("r-1", T0)
    rows.name("r-1", T0, KITCHEN, "kitchen")
    rows.name("r-1", T0, GARAGE, "garage")
    for handle, kind, x, room in ((MUG, "mug", 1.0, KITCHEN), (MUG_2, "mug", 3.0, KITCHEN), (MUG_3, "mug", 2.0, GARAGE),
                                  (CHAIR, "chair", 0.5, KITCHEN)):
        rows.see("r-1", T0, handle, kind, at={"frame": "map", "x": x, "y": 0.0}, inside=room)
    return rows


# --- E1: a stored file is never stored twice ---------------------------------------------------------------------------------

def test_e1_a_look_with_the_same_content_resolves_to_the_existing_evidence_id(make_memory, files, tmp_path):
    memory = make_memory(files)
    first = memory.remember({"files": ["k1.jpg"]}).data["files"][0]
    again = memory.remember({"files": ["k1.jpg"]}).data["files"][0]
    assert again["evidence"] == first["evidence"] and first["evidence"].startswith("e-")
    assert len(evidence_rows(tmp_path / "home")) == 1
    twins = memory.remember({"files": ["b.jpg", "c.jpg"]}).data["files"]
    assert twins[0]["evidence"] == twins[1]["evidence"] != first["evidence"]
    assert len(evidence_rows(tmp_path / "home")) == 2


def test_e1_remember_citing_a_stored_path_or_id_never_fails(make_memory, files, tmp_path):
    memory = make_memory(files)
    stored = memory.remember({"files": ["k1.jpg"]}).data["files"][0]["evidence"]
    memory.remember({"note": "the shelf", "files": ["k1.jpg"]})
    memory.remember({"note": "the shelf again", "files": ["k1.jpg", stored]})
    assert len(evidence_rows(tmp_path / "home")) == 1
    memory.remember({"note": "a new frame", "files": ["sub/k2.jpg"]})                      # a new path is copied in the same write
    assert len(evidence_rows(tmp_path / "home")) == 2


# --- E2: recorded_at is exact, and known_at = recorded_at shows that run and what came before -------------------------------

def test_e2_recorded_at_is_the_last_row_stamp_of_the_run_at_full_precision(make_memory, files, tmp_path):
    memory = make_memory(files)
    reply = memory.remember({"time": T0, "seen": [{"id": "new", "kind": "mug"}], "files": ["k1.jpg"]})
    recorded = reply.data["recorded_at"]
    assert re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d\.\d{6}Z", recorded)
    run = reply.data["observation"]
    rows = sql(tmp_path / "home", "SELECT max(t) FROM (SELECT recorded_at t FROM claims WHERE run = ? UNION ALL "
                                  "SELECT recorded_at FROM evidence WHERE run = ? UNION ALL SELECT recorded_at FROM looks WHERE id = ? "
                                  "UNION ALL SELECT started_at FROM runs WHERE id = ?)", run, run, run, run)
    assert rows == [(recorded,)]
    assert memory.remember({"time": T0 + 1, "note": "later"}).data["recorded_at"] > recorded


def test_e2_known_at_a_recorded_at_shows_that_run_and_not_the_next(make_memory):
    need_beliefs()
    memory = make_memory()
    first = memory.remember({"time": T0, "seen": [{"id": "new", "kind": "mug"}]}).data
    second = memory.remember({"time": T0 + 60, "seen": [{"id": "new", "kind": "pen"}]}).data
    assert first["recorded_at"] < second["recorded_at"]
    now = {"as_of": T0 + 120}
    assert item_ids(memory.recall({"what": "mug", "known_at": first["recorded_at"], **now}).data) == first["handles"]
    assert item_ids(memory.recall({"what": "pen", "known_at": first["recorded_at"], **now}).data) == []
    assert item_ids(memory.recall({"what": "pen", "known_at": second["recorded_at"], **now}).data) == second["handles"]
    assert item_ids(memory.recall({"what": "mug", "known_at": second["recorded_at"], **now}).data) == first["handles"]


# --- E3: a relative position is turned by its look's pose; without a yaw it stays in the look's view frame -----------------------

def relative_mug() -> Rows:
    rows = Rows()
    rows.add("r-0", T0 - 10, claims.SELF, "loci.note", "start")                     # the first look: the origin, so r-1 is a later look
    rows.pose("r-1", T0, 0.0, 0.0, 0.0)
    rows.see("r-1", T0, MUG, "mug", at={"ahead_m": 2.0, "left_m": 0.0})
    return rows


def test_e3_a_relative_position_is_resolved_against_the_pose_of_its_own_run():
    need_beliefs()
    _, data = ask(beliefs(relative_mug(), T0 + 1), id=MUG)
    assert detail(data)["position"]["x"] == pytest.approx(2.0, abs=0.01)
    assert detail(data)["position"]["y"] == pytest.approx(0.0, abs=0.01)


def test_e3_with_the_pose_withdrawn_the_thing_stays_in_its_runs_view_frame_never_placed_in_the_world():
    need_beliefs()
    rows = relative_mug()
    without = rows.without(lambda claim: claim.attribute == "loci.pose")
    _, data = ask(beliefs(without, T0 + 1), id=MUG)
    assert detail(data)["position"]["frame"] == "view-r-1" and detail(data)["position"]["x"] == pytest.approx(2.0, abs=0.01)
    assert detail(data)["seen"] == 1


def test_e3_forgetting_a_pose_claim_moves_the_position_of_its_run_into_the_view_frame(make_memory, tmp_path):
    need_beliefs()
    memory = make_memory()
    memory.remember({"time": T0 - 10, "note": "start"})                              # the first look is the origin: the one below is a later look
    reply = memory.remember({"time": T0, "pose": {"x": 0, "y": 0, "yaw_deg": 90, "sigma_m": 0.1},
                             "seen": [{"id": "new", "kind": "mug", "at": {"ahead_m": 2, "left_m": 0, "sigma_m": 0.1}}]})
    mug = reply.data["handles"][0]
    placed = detail(memory.recall({"id": mug, "as_of": T0 + 1}).data)["position"]
    assert (placed["frame"], placed["x"], placed["y"]) == ("map", pytest.approx(0.0, abs=0.01), pytest.approx(2.0, abs=0.01))
    (pose,) = sql(tmp_path / "home", "SELECT id FROM claims WHERE attribute = 'loci.pose'")
    memory.forget({"claim": pose[0], "reason": "the pose was wrong"})
    viewed = detail(memory.recall({"id": mug, "as_of": T0 + 1}).data)["position"]
    assert viewed["frame"] == f"view-{reply.data['observation']}" and (viewed["x"], viewed["y"]) == pytest.approx((2.0, 0.0), abs=0.01)


# --- E4: references to things that no longer exist count as absent ----------------------------------------------------------

def rooms_and_doors() -> Rows:
    rows = Rows()
    rows.pose("r-1", T0)
    for handle, name in ((HALL, "hall"), (KITCHEN, "kitchen"), (BEDROOM, "bedroom")):
        rows.name("r-1", T0, handle, name)
    rows.see("r-1", T0, DOOR, "door", dynamics="fixed", connects=[HALL, KITCHEN], at={"frame": "map", "x": 1.0, "y": 0.0})
    rows.see("r-1", T0, DOOR_2, "door", dynamics="fixed", connects=[KITCHEN, BEDROOM], at={"frame": "map", "x": 2.0, "y": 0.0})
    rows.see("r-1", T0, MUG, "mug", at={"frame": "map", "x": 1.5, "y": 0.5}, inside=KITCHEN)
    return rows


def test_e4_forgetting_a_space_leaves_its_former_contents_without_a_container():
    need_beliefs()
    rows = rooms_and_doors()
    assert KITCHEN in json.dumps(detail(ask(beliefs(rows, T0 + 1), id=MUG)[1]).get("in"))
    without = rows.without(lambda claim: claim.subject == KITCHEN)
    assert not detail(ask(beliefs(without, T0 + 1), id=MUG)[1]).get("in")


def test_e4_routes_do_not_pass_through_a_forgotten_space():
    need_beliefs()
    rows = rooms_and_doors()
    _, data = ask(beliefs(rows, T0 + 1), route={"from": HALL, "to": BEDROOM})
    assert data["open"] and KITCHEN in json.dumps(data["path"])
    without = rows.without(lambda claim: claim.subject == KITCHEN)
    _, data = ask(beliefs(without, T0 + 1), route={"from": HALL, "to": BEDROOM})
    assert not data.get("open") and KITCHEN not in json.dumps(data["path"])


def test_e4_the_forget_of_a_space_through_memory_orphans_its_contents(make_memory):
    need_beliefs()
    memory = make_memory()
    reply = memory.remember({"time": T0, "seen": [{"id": "new", "kind": "mug", "in": "kitchen"}]})
    mug, kitchen = reply.data["handles"][0], reply.data["created"][0]["handle"]
    assert kitchen in json.dumps(detail(memory.recall({"id": mug, "as_of": T0 + 1}).data).get("in"))
    memory.forget({"id": kitchen, "reason": "no such room"})
    assert not detail(memory.recall({"id": mug, "as_of": T0 + 1}).data).get("in")


# --- E5: handles hold a hex letter; ids are casefolded ---------------------------------------------------------------------

def test_e5_a_label_with_digits_only_is_a_name_and_ids_are_casefolded():
    assert not claims.is_handle("bay-0012") and not claims.is_handle("aisle-2024")
    assert claims.is_handle("MUG-1A2B") and claims.is_handle(claims.new_handle("bay", set()))
    rows = Rows()
    rows.see("r-1", T0, MUG, "mug")
    b = beliefs(rows, T0)
    assert b.resolve("MUG-1A2B") == MUG and b.resolve("mug-1a2b") == MUG
    assert b.resolve("bay-0012") is None and b.resolve("mug-ffff") is None


def test_e5_remembering_bay_0012_creates_a_thing_named_that(make_memory, tmp_path):
    memory = make_memory()
    reply = memory.remember({"time": T0, "seen": [{"id": "Bay-0012", "kind": "bay"}]})
    bay = reply.data["handles"][0]
    assert claims.is_handle(bay) and bay.startswith("bay-")
    assert [row[0] for row in sql(tmp_path / "home", "SELECT value FROM claims WHERE subject = ? AND attribute = 'loci.name'", bay)] \
        == ['"Bay-0012"']
    assert memory.remember({"time": T0 + 1, "seen": [{"id": "bay-0012"}]}).data["handles"] == [bay]       # the name, casefolded
    mug = memory.remember({"time": T0 + 2, "seen": [{"id": "new", "kind": "mug"}]}).data["handles"][0]
    assert memory.remember({"time": T0 + 3, "seen": [{"id": mug.upper()}]}).data["handles"] == [mug]
    with pytest.raises(LociError) as unknown:
        memory.remember({"time": T0 + 4, "seen": [{"id": "mug-ffff"}]})                                   # handle-shaped, no such thing
    assert unknown.value.code == "unknown_thing"


# --- E6: a name-made thing has no kind claim; its kind is its name ------------------------------------------------------------

def test_e6_a_thing_made_from_a_name_shows_its_name_as_its_kind():
    need_beliefs()
    rows = mug_house()
    kitchen = detail(ask(beliefs(rows, T0 + 1), id=KITCHEN)[1])
    assert kitchen["kind"] == "kitchen" and [claim for claim in rows.claims if claim.subject == KITCHEN and claim.attribute == "loci.kind"] == []
    assert beliefs(rows, T0 + 1).resolve("Kitchen") == KITCHEN


def test_e6_remembering_in_kitchen_writes_only_a_name_claim_for_the_kitchen(make_memory, tmp_path):
    memory = make_memory()
    reply = memory.remember({"time": T0, "seen": [{"id": "new", "kind": "mug", "in": "kitchen"}]})
    kitchen = reply.data["created"][0]["handle"]
    assert [row[0] for row in sql(tmp_path / "home", "SELECT DISTINCT attribute FROM claims WHERE subject = ?", kitchen)] == ["loci.name"]
    assert sql(tmp_path / "home", "SELECT value FROM claims WHERE attribute = 'loci.in'") == [(json.dumps({"in": kitchen}),)]
    if not (getattr(derive, "STUB", False) or getattr(questions, "STUB", False)):
        assert detail(memory.recall({"id": "kitchen", "as_of": T0 + 1}).data)["kind"] == "kitchen"


# --- E7: serve, with or without --files, serves the one core and the same four tools; describe --core prints the core ----------

def test_e7_the_server_instructions_are_the_core_text_and_describe_prints_the_same(tmp_path, files):
    need_memory()
    stdio = import_e2e("loci_stdio")

    async def listed(argv):
        async with stdio.connect(argv) as session:
            return session.instructions, [tool["name"] for tool in session.tools]

    plain, plain_tools = stdio.run(listed(stdio.serve_argv(tmp_path / "plain")))
    attached, attached_tools = stdio.run(listed(stdio.serve_argv(tmp_path / "with-files", files=files)))
    assert plain == attached == contract.core()
    assert plain_tools == attached_tools == ["remember", "recall", "view", "forget"]
    shown = subprocess.run([sys.executable, "-m", "loci.cli", "describe", "--core"], capture_output=True, text=True,
                           encoding="utf-8", check=True).stdout
    assert shown.strip() == contract.core()


# --- E8: the recall form is the first present key; the others filter or are refused -------------------------------------------

def test_e8_what_filtered_by_in_is_the_what_form():
    need_beliefs()
    _, data = ask(beliefs(mug_house(), T0 + 1), what="mug", **{"in": "kitchen"})
    assert data["form"] == "what" and sorted(item_ids(data)) == sorted([MUG, MUG_2])


def test_e8_what_with_near_is_the_near_form_sorted_nearest_first():
    need_beliefs()
    _, data = ask(beliefs(mug_house(), T0 + 1), what="mug", near={"x": 0.0, "y": 0.0, "frame": "map"})
    assert data["form"] == "near" and item_ids(data) == [MUG, MUG_3, MUG_2]
    distances = [item["distance_m"] for item in data["items"]]
    assert distances == sorted(distances) and distances[0] == pytest.approx(1.0, abs=0.01)
    _, data = ask(beliefs(mug_house(), T0 + 1), near={"x": 0.0, "y": 0.0, "frame": "map"}, **{"in": "kitchen"})
    assert item_ids(data) == [CHAIR, MUG, MUG_2]


def test_e8_a_key_that_cannot_filter_the_form_is_refused_naming_the_form():
    need_beliefs()
    b = beliefs(mug_house(), T0 + 1)
    for form, question in (("coverage", {"coverage": True, "what": "mug"}), ("id", {"id": MUG, "what": "mug"}),
                           ("brief", {"brief": True, "in": "kitchen"}), ("self", {"self": True, "what": "mug"}),
                           ("route", {"route": {"from": KITCHEN, "to": GARAGE}, "what": "mug"}),
                           ("coverage", {"coverage": True, "near": {"x": 0, "y": 0}})):
        with pytest.raises(LociError) as refused:
            questions.answer(b, question)
        assert refused.value.code == "invalid_recall" and form in str(refused.value), question
    for question in ({"coverage": True, "in": "kitchen"}, {"stale": "1h", "what": "mug"}, {"changes_since": T0 - 1, "what": "mug"},
                     {"what": "mug", "limit": 2}, {"brief": True, "limit": 3}):
        questions.answer(b, question)                                                     # filters the table allows


def test_e8_with_no_form_key_the_answer_is_the_brief():
    need_beliefs()
    assert ask(beliefs(mug_house(), T0 + 1))[1]["form"] == "brief"
    assert ask(beliefs(mug_house(), T0 + 1), limit=3)[1]["form"] == "brief"


# --- E9: Memory keeps the in-force claims and re-reads only after a forget or for known_at ------------------------------------

def test_e9_the_claim_list_in_memory_equals_a_fresh_read_and_is_re_read_only_when_it_must_be(make_memory, tmp_path, monkeypatch):
    memory = make_memory()
    reads = []
    real = claims.read

    def counted(ledger, known_at=None):
        reads.append(known_at)
        return real(ledger, known_at)
    monkeypatch.setattr(claims, "read", counted)

    def fresh():
        ledger = Ledger.open(tmp_path / "home" / "ledger.sqlite")
        try:
            return real(ledger)
        finally:
            ledger.close()

    def same():
        assert {claim.id: claim for claim in memory.claims} == {claim.id: claim for claim in fresh()}
        assert len(memory.claims) == len(fresh())

    baseline = len(reads)
    for index in range(20):
        when = T0 + (7 - index if index == 10 else index) * 10                        # one remember out of world-time order
        memory.remember({"time": when, "seen": [{"id": "new", "kind": "mug", "at": {"x": index, "y": 0}}], "note": f"mug {index}"})
    same()
    assert len(reads) == baseline, "remember re-read the record"
    first = memory.remember({"time": T0 + 1000, "seen": [{"id": "new", "kind": "pen"}]}).data
    memory.forget({"observation": first["observation"], "reason": "not a pen"})
    same()
    assert len(reads) == baseline + 1, "forget must re-read the record once"
    memory.recall({"brief": True, "known_at": first["recorded_at"]})
    assert len(reads) == baseline + 2 and reads[-1] == first["recorded_at"]
    same()                                                                              # a known_at read is not kept


# --- E10: any as_of is allowed; the default now is max(latest t, wall clock) -------------------------------------------------------

def test_e10_an_as_of_beyond_the_last_observation_decays_presence():
    need_beliefs()
    rows = Rows()
    rows.see("r-1", T0, MUG, "mug", at={"frame": "map", "x": 1.0, "y": 1.0})
    last = ask(beliefs(rows, T0, cut=True), id=MUG)[1]
    later = ask(beliefs(rows, T0 + 3600, cut=True), id=MUG)[1]
    assert detail(later)["p_present"] < detail(last)["p_present"]
    assert detail(later)["p_present"] > 0.8                                         # a day-long prior, one hour on
    assert detail(later)["age_s"] == pytest.approx(3600, abs=1)


def test_e10_without_as_of_now_is_the_records_clock_so_a_replay_stamped_in_the_past_is_not_stale(make_memory, monkeypatch):
    """A world stamped months before the wall clock (a replay, a simulation, SpatiotemporalBench's dated cases) once read as
    months old: every thing gone, nothing around. Now the default now is the latest world time plus the real time since it was
    written: the wall clock for a robot that stamps what it sees as it sees it, that world's own clock for any other."""
    need_beliefs()
    memory = make_memory()
    mug = memory.remember({"time": T0, "seen": [{"id": "new", "kind": "mug", "at": {"x": 1, "y": 1}}]}).data["handles"][0]
    data = memory.recall({"id": mug}).data
    assert T0 <= epoch(data["now"]) <= T0 + 5 and detail(data)["p_present"] > 0.9 and detail(data)["age_s"] <= 5
    real = time.time
    monkeypatch.setattr(time, "time", lambda: real() + 3600)                     # an hour of real time passes
    data = memory.recall({"id": mug}).data
    assert detail(data)["age_s"] == pytest.approx(3600, abs=5) and detail(data)["p_present"] < 0.95
    monkeypatch.setattr(time, "time", real)
    memory.remember({"time": T0 - 7200, "seen": [{"id": "new", "kind": "cup"}]})  # a backfill does not move the clock back
    assert T0 <= epoch(memory.recall({"id": mug}).data["now"]) <= T0 + 5
    ahead = real() + 86_400                                                       # a world stamped a day ahead
    memory.remember({"time": ahead, "seen": [{"id": mug}]})
    data = memory.recall({"id": mug}).data
    assert epoch(data["now"]) >= int(ahead) and detail(data)["age_s"] >= 0
    assert detail(memory.recall({"id": mug, "as_of": T0 + 3600}).data)["p_present"] < 0.95         # as_of still decays


def test_e10_a_robot_that_stamps_at_the_wall_clock_has_the_wall_clock_for_now(make_memory):
    need_beliefs()
    memory = make_memory()
    mug = memory.remember({"seen": [{"id": "new", "kind": "mug"}]}).data["handles"][0]   # no time: stamped now
    assert abs(epoch(memory.recall({"id": mug}).data["now"]) - time.time()) <= 5


# --- E11: THING_DETAIL names each evidence file by the path it was given under -------------------------------------------------

def test_e11_evidence_is_named_by_the_path_it_was_given_under():
    need_beliefs()
    rows = Rows()
    rows.see("r-1", T0, MUG, "mug", evidence=("e-0123456789abcdef",))
    rows.evidence["e-0123456789abcdef"] = {"id": "e-0123456789abcdef", "name": "k1.jpg"}
    named = beliefs(rows, T0 + 1)
    assert detail(ask(named, id=MUG)[1])["evidence"] == [{"id": "e-0123456789abcdef", "name": "k1.jpg"}]


def test_e11_a_look_stores_the_relative_posix_path_as_the_name(make_memory, files, tmp_path):
    memory = make_memory(files)
    memory.remember({"files": ["k1.jpg", str(files / "sub" / "k2.jpg")]})             # a relative and an absolute path
    assert sorted(name for _, name in evidence_rows(tmp_path / "home")) == ["k1.jpg", "sub/k2.jpg"]
    if not (getattr(derive, "STUB", False) or getattr(questions, "STUB", False)):
        mug = memory.remember({"time": T0, "seen": [{"id": "new", "kind": "mug"}], "files": ["k1.jpg", "sub/k2.jpg"]}).data["handles"][0]
        names = {entry["name"] for entry in detail(memory.recall({"id": mug, "as_of": T0 + 1}).data)["evidence"]}
        assert names == {"k1.jpg", "sub/k2.jpg"}


# --- E12: no reply holds Infinity or NaN; a fixed thing's persistence_s is null ----------------------------------------------------

def test_e12_a_fixed_things_persistence_is_null_and_no_answer_holds_infinity_or_nan():
    need_beliefs()
    rows = rooms_and_doors()
    rows.see("r-2", T0 + 60, SIGN, "sign", dynamics="fixed", at={"frame": "map", "x": 5.0, "y": 5.0}, state="lit")
    b = beliefs(rows, T0 + 7200)
    assert "persistence_s" in detail(ask(b, id=DOOR)[1]) and detail(ask(b, id=DOOR)[1])["persistence_s"] is None
    for question in ({"id": DOOR}, {"id": MUG}, {"id": SIGN}, {}, {"brief": True}, {"stale": "1h"}, {"coverage": True}, {"self": True},
                     {"what": "door"}, {"in": "kitchen"}, {"changes_since": T0 - 10}, {"near": {"x": 0, "y": 0}, "radius_m": 20},
                     {"route": {"from": HALL, "to": BEDROOM}}):
        text, data = questions.answer(b, question)
        json.dumps(data, allow_nan=False)                                            # raises on Infinity and NaN
        assert not re.search(r"\b(inf|infinity|nan)\b", text, re.IGNORECASE), question


def test_e12_a_served_detail_reply_parses_without_infinity_or_nan(tmp_path):
    need_memory()
    need_beliefs()
    stdio = import_e2e("loci_stdio")

    async def play():
        async with stdio.connect(stdio.serve_argv(tmp_path / "home")) as session:
            reply = await session.call("remember", {"time": T0, "seen": [{"id": "new", "kind": "door", "dynamics": "fixed", "state": "open",
                                                                          "at": {"x": 1, "y": 2}}], "detail": True})
            door = reply.data["handles"][0]
            return await session.call("recall", {"id": door, "detail": True, "as_of": T0 + 86_400})

    result = stdio.run(play())                                                          # Result.data is parsed with parse_constant that raises
    assert result.error is None and detail(result.data)["persistence_s"] is None
