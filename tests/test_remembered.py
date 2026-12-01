"""remembered.remembered (LEDGER-AND-MENTAL-MAP §3.1): the reply to a remember is one line when nothing else applies, names only new
handles, the changes the run caused and up to three believed things in the look's cones the call did not mention, and says each
other thing (made from names, rewrites, the view frame, hints, conflicts) on a line of its own only when it applies. The beliefs
come from a hand-worked world; the look is a real `Look` at a chosen pose. What a `Memory` makes of a call is tested with `Memory`."""
from __future__ import annotations

from beliefs_kit import HOUR, MINUTE, T0, World, beliefs
from looks_kit import look, with_looks

from loci import stamps
from loci.remembered import Remembered, remembered

CHAIR, LAMP, SOCK, DOOR, MUG, MUG_2 = "chair-1a2b", "lamp-4b10", "sock-7e21", "door-3f2a", "mug-5c5c", "mug-9f00"
AT = T0 + 10 * MINUTE


def room() -> World:
    """An earlier look found a chair and a lamp ahead of the robot, and a sofa behind it."""
    world = World()
    world.see(T0, CHAIR, "chair", 2.0, 0.0)
    world.see(T0 + 1, LAMP, "lamp", 3.0, 1.0)
    world.see(T0 + 2, "sofa-9f00", "sofa", -3.0, 0.0)
    return world


def made(at: float = AT, **fields) -> Remembered:
    """What one remember wrote at `at`: the look it made, holding k12.jpg, unless the test says otherwise."""
    given = {"look": fields.get("run", "r-004"), "run": "r-004", "time": stamps.parse(at, "t"), "recorded_at": "2026-03-02T08:10:00.123456Z",
             "files": ({"name": "k12.jpg", "evidence": "e-aa11"},), **fields}
    return Remembered(**given)


def reply(world: World, wrote: Remembered, at: float = AT, looks=None) -> tuple[str, dict]:
    """The reply, with the robot at the origin facing +x (a 90 degree view reaching 6 m) at the look the call cites."""
    held = (look(wrote.look, at),) if looks is None else looks
    return remembered(with_looks(beliefs(world, at + 1), *held), wrote)


def test_a_look_that_found_nothing_new_is_one_short_line_that_names_it_by_its_files():
    world = room()
    run = world.run(AT, seen=[{"id": CHAIR, "at": {"x": 2.0, "y": 0.0, "sigma_m": 0.1}}])
    text, data = reply(world, made(run=run, handles=(CHAIR,), touched=(CHAIR,)))
    assert text == f"k12.jpg. In the cone, not mentioned (occlusion unknown): {LAMP}."
    assert (data["observation"], data["look"], data["files"], data["handles"]) == (run, run, [{"name": "k12.jpg", "evidence": "e-aa11"}], [CHAIR])
    assert data["changes"] == data["hints"] == data["conflicts"] == data["created"] == [] and "normalized" not in data
    assert data["time"] == "2026-03-02T08:10:00Z" and data["recorded_at"] == "2026-03-02T08:10:00.123456Z"
    assert data["in_cone"] == [{"id": LAMP, "distance_m": 3.162}]


def test_the_line_names_the_new_handles_with_their_index_then_the_changes_then_the_cone():
    world = room()
    run = world.run(AT, seen=[{"id": CHAIR, "at": {"x": 2.9, "y": 0.0, "sigma_m": 0.1}},
                              {"id": SOCK, "kind": "sock", "at": {"x": 0.8, "y": -0.2, "sigma_m": 0.1}}])
    text, data = reply(world, made(run=run, handles=(CHAIR, SOCK), fresh=frozenset({SOCK}), touched=(CHAIR, SOCK)))
    assert text == (f"k12.jpg. New: seen[1] {SOCK}. {CHAIR} moved 0.9 m. "
                    f"In the cone, not mentioned (occlusion unknown): {LAMP}.")
    assert [(change["thing"], change["event"], change["distance_m"]) for change in data["changes"]] == [(CHAIR, "moved", 0.9)]
    assert data["handles"] == [CHAIR, SOCK]                       # every seen item's handle stays in the data, in order


def test_at_most_three_things_from_the_cone_are_named_the_nearest_first_and_never_what_the_call_mentioned():
    world = World()
    for index, x in enumerate((5.0, 1.0, 4.0, 2.0, 3.0)):
        world.see(T0 + index, f"box-{index}a{index}b", "box", x, 0.0)
    run = world.run(AT, seen=[{"id": "box-1a1b", "at": {"x": 1.0, "y": 0.0, "sigma_m": 0.1}}])
    text, data = reply(world, made(run=run, handles=("box-1a1b",), touched=("box-1a1b",)))
    assert text.endswith("(occlusion unknown): box-3a3b, box-4a4b, box-2a2b.")            # 2 m, 3 m, 4 m; the 1 m box was mentioned, the 5 m one is fourth
    assert [item["id"] for item in data["in_cone"]] == ["box-3a3b", "box-4a4b", "box-2a2b"]


def test_a_name_in_touched_counts_as_mentioned_through_the_thing_it_stands_for():
    world = room()
    world.name(DOOR, "front door")
    world.see(T0 + 3, DOOR, "door", 4.0, 0.0)
    run = world.run(AT, seen=[{"id": CHAIR, "at": {"x": 2.0, "y": 0.0, "sigma_m": 0.1}}])
    text, _ = reply(world, made(run=run, handles=(CHAIR,), touched=(CHAIR, "front door", "no such name")))
    assert DOOR not in text and LAMP in text


def test_a_state_restated_with_other_case_or_spacing_is_no_change_and_no_line():
    world = room()
    world.see(T0 + 3, DOOR, "door", 4.0, 0.0, state="open", dynamics="fixed")
    run = world.run(AT, seen=[{"id": DOOR, "state": "  Open "}])
    text, data = reply(world, made(run=run, handles=(DOOR,), touched=(DOOR,)))
    assert data["changes"] == [] and "->" not in text
    run = world.run(AT + MINUTE, seen=[{"id": DOOR, "state": "closed"}])
    text, data = reply(world, made(AT + MINUTE, run=run, handles=(DOOR,), touched=(DOOR,)), at=AT + MINUTE)
    assert f"{DOOR} open -> closed." in text and [change["event"] for change in data["changes"]] == ["state_changed"]


def test_a_duplicate_hint_is_offered_once_in_the_reply_of_the_call_that_made_one_of_the_pair():
    world = room()
    world.see(T0 + 3, MUG, "mug", 5.0, 5.0)
    first = world.run(AT, seen=[{"id": MUG_2, "kind": "mug", "at": {"x": 5.1, "y": 5.0, "sigma_m": 0.1}}])
    text, data = reply(world, made(run=first, handles=(MUG_2,), fresh=frozenset({MUG_2}), touched=(MUG_2,)))
    hint = [line for line in text.splitlines() if line.startswith("Hints: ")]
    assert len(hint) == 1 and MUG in hint[0] and MUG_2 in hint[0] and len(data["hints"]) == 1
    later = world.run(AT + MINUTE, seen=[{"id": MUG_2, "at": {"x": 5.1, "y": 5.0, "sigma_m": 0.1}}])
    text, data = reply(world, made(AT + MINUTE, run=later, handles=(MUG_2,), touched=(MUG_2,)), at=AT + MINUTE)
    assert "Hints" not in text and data["hints"] == []             # the pair still stands; the agent was told once


def test_a_conflict_still_open_on_a_touched_thing_is_said_and_one_on_another_thing_is_not():
    world = room()
    for step in range(10):
        world.see(T0 + (3 + step) * MINUTE, DOOR, "door", 0.0, dynamics="fixed")
    run = world.run(AT + 10 * MINUTE, seen=[{"id": DOOR, "at": {"x": 0.5, "y": 0, "sigma_m": 0.1}}])         # a fixed thing 0.5 m from its place
    quiet, _ = reply(world, made(AT + 10 * MINUTE, run=run, handles=(CHAIR,), touched=(CHAIR,)), at=AT + 10 * MINUTE)
    loud, data = reply(world, made(AT + 10 * MINUTE, run=run, handles=(DOOR,), touched=(DOOR,)), at=AT + 10 * MINUTE)
    assert "Conflicts" not in quiet and f"Conflicts: {DOOR} position outlier" in loud and [c["thing"] for c in data["conflicts"]] == [DOOR]


def test_things_made_from_names_what_was_rewritten_and_the_view_frame_each_get_a_line_only_when_they_apply():
    world = room()
    run = world.run(AT, seen=[{"id": CHAIR, "at": {"x": 2.0, "y": 0.0, "sigma_m": 0.1}}])
    plain, _ = reply(world, made(run=run, handles=(CHAIR,), touched=(CHAIR,)))
    assert len(plain.splitlines()) == 1
    text, data = reply(world, made(
        run=run, handles=(CHAIR,), touched=(CHAIR,), notes=("request_id dropped", "seen[0].sigma_m moved into seen[0].at"),
        created=({"handle": "kitchen-b340", "name": "kitchen", "from": "in"},), view_frame="view-r-004"))
    assert text.splitlines()[1:] == ['Made from names: kitchen-b340 for "kitchen".',
                                     "Normalized: request_id dropped; seen[0].sigma_m moved into seen[0].at.",
                                     "No yaw in pose: positions kept in view frame view-r-004, compared with nothing else."]
    assert data["normalized"] == ["request_id dropped", "seen[0].sigma_m moved into seen[0].at"] and data["view_frame"] == "view-r-004"
    assert data["created"] == [{"handle": "kitchen-b340", "name": "kitchen", "from": "in"}]


def test_a_reannotation_says_which_look_it_annotates_and_names_that_looks_files():
    world = room()
    run = world.run(AT + HOUR, seen=[{"id": CHAIR, "at": {"x": 2.0, "y": 0.0, "sigma_m": 0.1}}])
    text, data = reply(world, made(AT + HOUR, run=run, look="r-004", files=(), handles=(CHAIR,), touched=(CHAIR,), reannotation=True),
                       at=AT + HOUR, looks=(look("r-004", AT),))
    assert text.startswith("Re-annotates k12.jpg.") and data["look"] == "r-004" and data["observation"] == run


def test_a_declaration_that_made_no_look_has_no_cone_and_no_files_to_name():
    world = room()
    run = world.run(AT, note="the robot is a small wheeled base")
    text, data = reply(world, made(run=run, look="", files=()), looks=())
    assert text == f"{run}." and data["in_cone"] == [] and data["files"] == [] and data["look"] is None and data["observation"] == run


def test_more_than_ten_changes_are_cut_with_a_count_and_the_data_keeps_every_one():
    world = World()
    handles = [f"cup-{n:x}a{n:x}b" for n in range(1, 13)]
    for index, handle in enumerate(handles):
        world.see(T0 + index, handle, "cup", float(index), 10.0, dynamics="movable")
    run = world.run(AT, seen=[{"id": handle, "at": {"x": float(index) + 3.0, "y": 10.0, "sigma_m": 0.1}} for index, handle in enumerate(handles)])
    text, data = reply(world, made(run=run, handles=tuple(handles), touched=tuple(handles)))
    assert len(data["changes"]) == 12 and text.count(" moved 3.0 m.") == 10 and "And 2 more changes." in text


def test_the_view_frame_note_says_whether_there_was_no_pose_or_only_no_yaw():
    world = room()
    run = world.run(AT, seen=[{"id": CHAIR, "at": {"x": 2.0, "y": 0.0, "sigma_m": 0.1}}])
    posed, _ = reply(world, made(run=run, handles=(CHAIR,), touched=(CHAIR,), view_frame="view-r-004"))
    bare, _ = reply(world, made(run=run, handles=(CHAIR,), touched=(CHAIR,), view_frame="view-r-004"), looks=(look("r-004", AT, posed=False),))
    assert posed.splitlines()[1].startswith("No yaw in pose: ") and bare.splitlines()[1].startswith("No pose: ")
