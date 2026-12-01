"""BUILD-PLAN §1.6: the claims in force read back from the ledger, and the shape of thing handles (edge rule E5)."""
from __future__ import annotations

import dataclasses
import itertools
from pathlib import Path

import pytest

from loci import claims, stamps
from loci.ledger import Ledger

T0 = stamps.seconds("2026-12-14T06:00:00.000000Z")


class Record:
    """A ledger with one run in it, and a way to write claims the way an observation would."""

    def __init__(self, path: Path):
        self.ledger = Ledger.create_or_open(path / "ledger.sqlite")
        self.ids = itertools.count(1)
        with self.ledger.write() as writer:
            writer.run({"id": "r-1", "producer": "agent", "params": {"tool": "remember"}})

    def claim(self, subject: str, attribute: str, value, *, t: float = T0, retracts: str | None = None,
              evidence: tuple[str, ...] = (), uncertainty: dict | None = None) -> tuple[str, str]:
        """Write one claim; returns its id and record time."""
        claim_id = f"c-{next(self.ids):04d}"
        kind = "declaration" if attribute in (claims.RETRACT, "loci.name") else "observation"
        with self.ledger.write() as writer:
            recorded = writer.claim({"id": claim_id, "subject": subject, "attribute": attribute, "kind": kind, "value": value,
                                     "uncertainty": uncertainty, "valid_from": stamps.parse(t, "t"), "run": "r-1",
                                     "evidence": list(evidence), "retracts": retracts})
        return claim_id, recorded

    def retract(self, target: str) -> str:
        return self.claim(target, claims.RETRACT, {"reason": "wrong"}, retracts=target)[0]


@pytest.fixture
def record(tmp_path):
    made = Record(tmp_path)
    yield made
    made.ledger.close()


def ids(claim_list) -> list[str]:
    return [claim.id for claim in claim_list]


def test_read_returns_the_claims_in_force_with_world_time_in_unix_seconds(record):
    claim_id, recorded = record.claim("mug-1a2b", "loci.position", {"frame": "map", "x": 1, "y": 2}, t=T0 + 5,
                                      uncertainty={"sigma_m": 0.2}, evidence=("e-0123456789abcdef",))
    (claim,) = claims.read(record.ledger)
    assert claim == claims.Claim(id=claim_id, subject="mug-1a2b", attribute="loci.position", value={"frame": "map", "x": 1, "y": 2},
                                 uncertainty={"sigma_m": 0.2}, t=T0 + 5, recorded_at=recorded, run="r-1",
                                 evidence=("e-0123456789abcdef",))
    assert isinstance(claim.evidence, tuple)
    with pytest.raises(dataclasses.FrozenInstanceError):
        claim.t = 0.0


def test_read_orders_by_world_time_then_record_time_then_id(record):
    late, _ = record.claim("a-1a2b", "loci.seen", {}, t=T0 + 10)
    early, _ = record.claim("a-1a2b", "loci.seen", {}, t=T0)
    tie_one, _ = record.claim("a-1a2b", "loci.seen", {}, t=T0 + 5)
    tie_two, _ = record.claim("b-1a2b", "loci.seen", {}, t=T0 + 5)
    assert ids(claims.read(record.ledger)) == [early, tie_one, tie_two, late]


def test_a_retraction_withdraws_its_claim_and_is_not_itself_returned(record):
    kept, _ = record.claim("mug-1a2b", "loci.state", "full")
    wrong, _ = record.claim("mug-1a2b", "loci.state", "empty")
    record.retract(wrong)
    assert ids(claims.read(record.ledger)) == [kept]


def test_retracting_a_retraction_restores_the_claim(record):
    wrong, _ = record.claim("mug-1a2b", "loci.state", "empty")
    first = record.retract(wrong)
    assert claims.read(record.ledger) == []
    second = record.retract(first)
    assert ids(claims.read(record.ledger)) == [wrong]
    record.retract(second)                                   # withdrawing the restoring forget withdraws the claim again
    assert claims.read(record.ledger) == []


def test_in_force_of_names_every_claim_including_retractions(record):
    wrong, _ = record.claim("mug-1a2b", "loci.state", "empty")
    kept, _ = record.claim("mug-1a2b", "loci.state", "full")
    first = record.retract(wrong)
    assert claims.in_force_of(record.ledger.claims()) == {wrong: False, kept: True, first: True}
    second = record.retract(first)
    assert claims.in_force_of(record.ledger.claims()) == {wrong: True, kept: True, first: False, second: True}


def test_known_at_is_compared_at_full_precision(record, monkeypatch):
    monkeypatch.setattr(stamps, "now", lambda: "2026-10-18T14:05:03.123456Z")      # a stopped clock: stamps step by one microsecond
    first, first_at = record.claim("mug-1a2b", "loci.seen", {})
    second, second_at = record.claim("mug-1a2b", "loci.seen", {})
    assert first_at < second_at and first_at[:19] == second_at[:19]
    assert ids(claims.read(record.ledger, known_at=first_at)) == [first]
    assert ids(claims.read(record.ledger, known_at=second_at)) == [first, second]
    assert claims.read(record.ledger, known_at="2000-01-01T00:00:00.000000Z") == []


def test_known_at_shows_a_claim_as_it_stood_before_a_later_retraction(record):
    wrong, wrong_at = record.claim("mug-1a2b", "loci.state", "empty")
    record.retract(wrong)
    assert claims.read(record.ledger) == []
    assert ids(claims.read(record.ledger, known_at=wrong_at)) == [wrong]
    assert claims.in_force_of(record.ledger.claims(wrong_at)) == {wrong: True}


def test_a_claim_without_a_world_time_takes_its_record_time(record):
    with record.ledger.write() as writer:
        recorded = writer.claim({"id": "c-9999", "subject": "self", "attribute": "loci.note", "kind": "observation", "value": "x",
                                 "valid_from": None, "run": "r-1"})
    (claim,) = claims.read(record.ledger)
    assert claim.t == stamps.seconds(recorded)


def test_one_claim_of_a_row_whoever_reads_it():
    """`Claim.of` is the one reading of a row: a row as the ledger decodes it and a row as a write was given it (a tuple of evidence,
    no `retracts`, its `recorded_at` added) make the same claim; no `valid_from` means the record time."""
    row = {"id": "c-1", "subject": "mug-1a2b", "attribute": "loci.state", "value": "full", "uncertainty": None,
           "valid_from": stamps.parse(T0, "t"), "recorded_at": "2026-12-14T06:00:01.000000Z", "run": "r-1", "evidence": ["e-1"], "look": "r-1"}
    assert claims.Claim.of(row) == claims.Claim.of({**row, "evidence": ("e-1",)}) == claims.Claim(
        "c-1", "mug-1a2b", "loci.state", "full", None, T0, "2026-12-14T06:00:01.000000Z", "r-1", ("e-1",), "r-1")
    undated = claims.Claim.of({**row, "valid_from": None})
    assert undated.t == stamps.seconds(row["recorded_at"])
    assert claims.Claim.of({key: value for key, value in row.items() if key not in ("uncertainty", "look")}).look is None


def test_the_vocabulary_table_is_complete():
    assert claims.RELATIONS == ("in", "on", "connects", "blocks")
    assert claims.DYNAMICS == ("fixed", "movable", "mobile", "transient")
    assert set(claims.ATTRIBUTES) == {f"loci.{name}" for name in (
        "pose", "setup", "context", "mounts", "free", "in", "on", "kind", "name", "description", "attributes", "dynamics", "seen", "position",
        "size", "yaw", "state", "connects", "blocks", "absent", "looked", "still", "same_as", "different", "note", "retract")}
    declarations = {name for name, row in claims.ATTRIBUTES.items() if row["kind"] == "declaration"}
    assert declarations == {"loci.name", "loci.setup", "loci.context", claims.RETRACT}
    assert (claims.SELF, claims.PLACE) == ("self", "place")


# E5: handles hold a hex letter, so a label such as bay-0012 is a name, not an unknown handle ---------------------------

@pytest.mark.parametrize("text", ["mug-1a2b", "door-3f2a", "aisle-4-77c1", "kitchen-4c1d", "thing-abcdef", "x-000a", "MUG-1A2B",
                                  "Door-3F2A"])
def test_is_handle_accepts_slug_and_hex_with_a_letter_after_casefolding(text):
    assert claims.is_handle(text)


@pytest.mark.parametrize("text", ["bay-0012", "aisle-2024", "mug", "mug-", "mug-1a2", "mug-1a2b3c4", "mug-ghij", "-1a2b", "mug--1a2b",
                                  "mug 1a2b", "mug-1a2b\n", "", "c-01jd", "e-0123456789abcdef", "self", "place"])
def test_is_handle_refuses_labels_ids_and_wrong_shapes(text):
    assert not claims.is_handle(text)


def test_is_handle_refuses_what_is_not_text():
    assert not claims.is_handle(None)
    assert not claims.is_handle(12)


@pytest.mark.parametrize("kind, expected", [
    ("mug", "mug"), ("Red Mug", "red-mug"), ("  aisle 4 ", "aisle-4"), ("traffic_light!!", "traffic-light"), ("", "thing"),
    ("***", "thing"), ("x" * 40, "x" * 24), ("ab" * 11 + " cd", "ab" * 11 + "-c"), ("y" * 23 + " zz", "y" * 23),
    ("café", "caf")])
def test_slug_is_lower_case_runs_become_dashes_trimmed_and_cut_at_24(kind, expected):
    assert claims.slug(kind) == expected
    assert len(claims.slug(kind)) <= 24


def test_new_handle_is_a_slug_and_four_hex_digits_with_a_letter():
    for _ in range(300):
        handle = claims.new_handle("Red Mug", set())
        assert handle.startswith("red-mug-") and len(handle) == len("red-mug-") + 4
        assert claims.is_handle(handle)
        assert any(char in "abcdef" for char in handle[-4:])


def test_new_handle_draws_again_on_a_collision_and_widens_after_a_hundred():
    taken = {f"mug-{a}{b}{c}{d}" for a in "0123456789abcdef" for b in "0123456789abcdef" for c in "0123456789abcdef"
             for d in "0123456789abcdef" if any(x in "abcdef" for x in (a, b, c, d))}
    handle = claims.new_handle("mug", taken)                  # every 4-hex handle with a letter is taken: 6 digits are used
    assert claims.is_handle(handle) and len(handle) == len("mug-") + 6 and handle not in taken
    small = {"mug-1a2b"}
    assert all(claims.new_handle("mug", small) != "mug-1a2b" for _ in range(200))
    assert small == {"mug-1a2b"}                              # the set of taken handles is not changed


def test_forms_in_names_the_position_forms_whose_keys_appear_in_the_order_of_the_table_and_frame_is_no_form():
    assert list(claims.POSITION_FORMS) == ["x/y", "lat/lon", "relative"]
    assert claims.forms_in({"x": 1, "y": 2, "z": 0, "frame": "map", "sigma_m": 0.1}) == ["x/y"]
    assert claims.forms_in({"lat": 51.5, "lon": -0.1, "alt": 3}) == ["lat/lon"]
    assert claims.forms_in({"up_m": 1}) == ["relative"] and claims.forms_in({"ahead_m": 1, "left_m": 2}) == ["relative"]
    assert claims.forms_in({"frame": "map", "sigma_m": 0.1, "yaw_deg": 5}) == [] and claims.forms_in({}) == []
    assert claims.forms_in({"left_m": 1, "lat": 2, "y": 3}) == ["x/y", "lat/lon", "relative"]
