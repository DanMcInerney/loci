"""The law of a thing's notes (FINDINGS, 8 November: a sighting written only in a note never came back), reached through the kit. A thing's own
answer lists the notes written at looks that named it or had it in view, by where it was then. The join reads no word of a note."""
from __future__ import annotations

from beliefs_kit import HOUR, T0, World, ask, beliefs

MUG, ALSO, KITCHEN = "mug-1a2b", "mug-9f00", "kitchen-4c1d"
SETUP = {"sensors": {"camera": {"hfov_deg": 90}}}
FACING, AWAY = {"x": 0.0, "y": 0.0, "yaw_deg": 0.0}, {"x": 0.0, "y": 0.0, "yaw_deg": 180.0}
HEADER = "Notes from looks that had it in view:"


def frame(world: World) -> list[dict]:
    """The files of one look: a name no other look holds, so a reply calls the look by it."""
    return [{"evidence": "e-0123456789abcdef", "name": f"k{world.runs}.jpg", "sensor": "camera"}]


def look(world: World, hours: float, pose: dict | None = FACING, **fields) -> str:
    return world.run(T0 + hours * HOUR, pose=pose, files=frame(world), **fields)


def mug(x: float = 3.0) -> dict:
    return {"id": MUG, "kind": "mug", "dynamics": "movable", "at": {"x": x, "y": 0.0, "sigma_m": 0.1}}


def watched() -> World:
    """The robot at the origin facing +x, a mug seen 3 m ahead at T0, with no note yet."""
    world = World()
    world.run(T0, setup=SETUP, pose=FACING, files=frame(world), seen=[mug()])
    return world


def answered(world: World, hours: float = 9.0, ref: str = MUG, **question) -> tuple[str, dict]:
    text, data = ask(beliefs(world, T0 + hours * HOUR), id=ref, **question)
    return text, data["items"][0]


def notes(world: World, hours: float = 9.0, ref: str = MUG, **question) -> list[str]:
    return [note["note"] for note in answered(world, hours, ref, **question)[1].get("notes", ())]


def test_a_note_at_a_look_with_the_thing_in_view_comes_back_with_its_look():
    world = watched()
    k1 = look(world, 1.0, note="the mug is 0.9 m from the edge")
    text, item = answered(world)
    assert item["notes"] == [{"note": "the mug is 0.9 m from the edge", "time": "2026-03-02T09:00:00Z", "look": k1}] and item["notes_more"] == 0
    assert text.splitlines()[-2] == HEADER and text.splitlines()[-1].endswith("the mug is 0.9 m from the edge") and "k1.jpg" in text.splitlines()[-1]


def test_a_thing_with_no_such_note_adds_nothing():
    text, item = answered(watched())
    assert HEADER not in text and "notes" not in item and "notes_more" not in item


def test_a_note_at_a_look_facing_away_stays_out_even_if_it_names_the_thing():
    world = watched()
    look(world, 1.0, pose=AWAY, note=f"{MUG} is a mug behind me")
    assert notes(world) == []
    assert f"{MUG} is a mug behind me" in ask(beliefs(world, T0 + 9 * HOUR), what="mug")[0], "`what` still searches the words of notes"


def test_a_look_that_names_the_thing_needs_no_view():
    world = watched()
    look(world, 1.0, pose=None, seen=[{"id": MUG, "state": "chipped"}], note="chipped on the shelf")
    assert notes(world) == ["chipped on the shelf"]


def test_a_look_with_no_pose_and_no_name_holds_nothing():
    world = watched()
    look(world, 1.0, pose=None, note="somewhere")
    assert notes(world) == []


def test_a_look_with_no_file_of_a_sensor_has_no_view():
    world = watched()
    world.run(T0 + HOUR, pose=FACING, note="no frame kept")
    assert notes(world) == []


def test_in_view_means_where_it_was_at_that_look():
    world = watched()
    look(world, 1.0, note="before: facing where it was")
    look(world, 1.5, pose=AWAY, note="before: facing where it will be")
    look(world, 2.0, pose=AWAY, seen=[mug(-3.0)])
    look(world, 3.0, pose=AWAY, note="after: facing where it is")
    look(world, 3.5, note="after: facing where it was")
    assert notes(world, limit=5) == ["after: facing where it is", "before: facing where it was"]


def test_a_note_before_the_thing_had_a_place_stays_out():
    world = World()
    world.run(T0, setup=SETUP, pose=FACING, files=frame(world), note="nothing known yet")
    look(world, 1.0, seen=[mug()])
    assert notes(world) == []


def test_a_place_in_another_frame_is_not_in_view():
    world = World()
    world.run(T0, setup=SETUP, pose=AWAY, files=frame(world))
    world.run(T0 + HOUR, files=frame(world), seen=[{"id": MUG, "kind": "mug", "dynamics": "movable", "at": {"ahead_m": 3.0, "left_m": 0.0, "sigma_m": 0.1}}])
    look(world, 2.0, note="3 m ahead in map coordinates, but it is placed in another frame")
    assert notes(world) == []


def high_level_camera() -> World:
    """A camera 2 m up, level, seeing 10 degrees above and below: the floor 3 m ahead is below its view, 2 m up is inside it."""
    world = World()
    world.run(T0, setup={"sensors": {"camera": {"hfov_deg": 90, "vfov_deg": 20, "mount": {"z": 2.0}}}}, pose=FACING, files=frame(world))
    return world


def test_a_thing_of_unknown_height_is_also_tried_at_the_cameras_height():
    world = high_level_camera()
    look(world, 1.0, seen=[mug()])
    look(world, 2.0, note="ahead")
    assert notes(world) == ["ahead"]


def test_a_thing_known_to_be_on_the_floor_is_below_that_view():
    world = high_level_camera()
    look(world, 1.0, seen=[{**mug(), "at": {"x": 3.0, "y": 0.0, "z": 0.0, "sigma_m": 0.1}}])
    look(world, 2.0, note="ahead")
    assert notes(world) == []


def test_a_mobile_thing_counts_from_its_last_point():
    world = World()
    world.run(T0, setup=SETUP, pose=FACING, files=frame(world), seen=[{**mug(), "kind": "person", "dynamics": "mobile"}])
    look(world, 0.001, note="about 0.9 m ahead now")
    assert notes(world) == ["about 0.9 m ahead now"]


def test_the_latest_looks_come_first_and_the_reply_says_what_it_left_out():
    world = watched()
    for step in range(5):
        look(world, 1.0 + step, note=f"note {step}")
    text, item = answered(world, 9.0)
    assert [note["note"] for note in item["notes"]] == ["note 4", "note 3", "note 2"] and item["notes_more"] == 2
    assert "and 2 more" in text.splitlines()[-1] and "as_of=" in text.splitlines()[-1]


def test_limit_shows_more_and_then_nothing_is_left_out():
    world = watched()
    for step in range(5):
        look(world, 1.0 + step, note=f"note {step}")
    assert notes(world, limit=1) == ["note 4"]
    text, item = answered(world, limit=5)
    assert len(item["notes"]) == 5 and item["notes_more"] == 0 and "more" not in text.splitlines()[-1]


def test_a_note_written_later_about_an_older_look_stays_at_that_looks_time():
    world = watched()
    k1 = look(world, 1.0)
    look(world, 2.0, note="the later look")
    world.again(k1, note="written last, about the earlier look")
    assert notes(world) == ["the later look", "written last, about the earlier look"]


def test_a_long_note_is_cut_in_the_text_and_whole_in_the_data():
    world = watched()
    look(world, 1.0, note="x" * 900)
    text, item = answered(world)
    assert text.splitlines()[-1].count("x") == 600 and item["notes"][0]["note"] == "x" * 900


def test_a_forgotten_note_does_not_come_back():
    world = watched()
    look(world, 1.0, note="blurred")
    assert notes(world.without(lambda claim: claim.value == "blurred")) == []


def test_as_of_sees_only_the_notes_of_its_time():
    world = watched()
    look(world, 1.0, note="early")
    look(world, 5.0, note="late")
    text, data = ask(beliefs(world, T0 + 3 * HOUR, cut=True), id=MUG)
    assert [note["note"] for note in data["items"][0]["notes"]] == ["early"] and "late" not in text


def test_a_space_gathers_only_the_notes_of_looks_that_named_it():
    world = World()
    world.run(T0, setup=SETUP, pose=FACING, files=frame(world),
              seen=[{"id": KITCHEN, "kind": "kitchen", "dynamics": "fixed", "at": {"x": 3.0, "y": 0.0, "sigma_m": 0.1}}, {"id": MUG, "kind": "mug", "in": KITCHEN}])
    look(world, 1.0, note="facing the kitchen")
    look(world, 2.0, seen=[{"id": KITCHEN, "state": "lit"}], note="the kitchen is lit")
    assert notes(world, ref=KITCHEN) == ["the kitchen is lit"]


def test_a_note_of_either_name_comes_back_with_the_one_thing():
    world = watched()
    look(world, 1.0, seen=[{"id": ALSO, "kind": "mug", "dynamics": "movable", "at": {"x": 9.0, "y": 9.0, "sigma_m": 0.1}}], note="seen as the other")
    look(world, 2.0, same=[(MUG, ALSO)])
    assert notes(world) == notes(world, ref=ALSO) == ["seen as the other"]
