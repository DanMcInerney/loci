"""`recall`'s `distance` and `looks` forms (LEDGER-AND-MENTAL-MAP.md §3.1) at their strongest boundary: `Memory.recall` over places built
with `Memory.remember` (a setup with a sensor, poses, files from a folder, `free`).

The three states of a place are the contract an agent may act on: "clear" comes only from space the agent stated free at the latest
look, a cone is never a sighting, and a place no cone held is unknown. Numbers are worked by hand from the places below; the arithmetic
of bodies, corridors and cones is in test_bodies.py, so a test here names the answer it keeps from an agent, not the geometry."""
from __future__ import annotations

import math
from pathlib import Path
from types import SimpleNamespace

import pytest

import loci
from loci.errors import LociError

SETUP = {"body": {"r": 0.18, "h": 0.1}, "sensors": {"front": {"hfov_deg": 90, "vfov_deg": 60, "range_m": 6, "mount": {"z": 0.1}}}}
LAT, LON = 48.0, 11.0
M_PER_DEG_LAT = 6_371_008.8 * math.pi / 180.0


def at(minute: int) -> str:
    return f"2026-12-14T09:{minute:02d}:00Z"


def item(kind: str, ahead: float, left: float, sigma: float, up: float | None = None, **fields) -> dict:
    """A new thing `ahead` and `left` of the robot (and `up`), doubted by `sigma`."""
    return {"id": "new", "kind": kind, "at": {"ahead_m": ahead, "left_m": left, "sigma_m": sigma, **({} if up is None else {"up_m": up})}, **fields}


@pytest.fixture
def frames(tmp_path: Path) -> Path:
    folder = tmp_path / "frames"
    folder.mkdir()
    for index in range(8):
        (folder / f"k{index}.jpg").write_bytes(b"\xff\xd8\xff" + bytes([index]) * 40)
    return folder


@pytest.fixture
def room(tmp_path: Path, frames: Path):
    """A vacuum robot's morning in a living room, each look at its own minute past nine:
    0  at the origin facing +x, with a front camera (90 degrees, 6 m): a sofa (2 x 0.9, at (3, 0.5)), a cat at (3, -2), a cup with no
       place; it states the 2 m by 1 m corridor ahead free;
    10 at (2, 0) facing +x: a lamp at (5, 0.5), a shelf at (5, -1, 1.0) and a mug on it at (5, -1, 1.6); no free space;
    20 with no pose: a sock 0.8 m ahead of it, in that look's own view frame;
    30 at (4, 0): the lamp again, now at (7, 0.5), and the cat not found; 40 and 50 the same pose, the cat not found again."""
    with loci.open(tmp_path / "home", files=frames) as mem:
        l0 = mem.remember({"time": at(0), "files": ["k0.jpg"], "setup": SETUP, "free": [{"ahead_m": 2, "width_m": 1}],
                           "seen": [item("sofa", 3, 0.5, 0.3, dynamics="fixed", size_m={"w": 2, "d": 0.9, "h": 0.8}), item("cat", 3, -2, 0.1),
                                    {"id": "new", "kind": "cup"}]})
        sofa, cat, cup = l0.data["handles"]
        l1 = mem.remember({"time": at(10), "files": ["k1.jpg"], "pose": {"x": 2, "y": 0, "yaw_deg": 0},
                           "seen": [item("lamp", 3, 0.5, 0.3, size_m={"w": 0.4, "d": 0.4}),
                                    item("shelf", 3, -1, 0.05, 1.0, size_m={"w": 0.6, "d": 0.6, "h": 0.8}),
                                    item("mug", 3, -1, 0.05, 1.6, size_m={"r": 0.05})]})
        lamp, shelf, mug = l1.data["handles"]
        l2 = mem.remember({"time": at(20), "files": ["k2.jpg"], "seen": [item("sock", 0.8, -0.2, 0.1)]})
        (sock,) = l2.data["handles"]
        l3 = mem.remember({"time": at(30), "files": ["k3.jpg"], "pose": {"x": 4, "y": 0, "yaw_deg": 0}, "not_seen": [{"id": cat}],
                           "seen": [{"id": lamp, "at": {"ahead_m": 3, "left_m": 0.5, "sigma_m": 0.3}}]})
        later = [mem.remember({"time": at(minute), "files": [f"k{index}.jpg"], "pose": "same", "not_seen": [{"id": cat}]})
                 for index, minute in ((4, 40), (5, 50))]
        looks = [reply.data["observation"] for reply in (l0, l1, l2, l3, *later)]
        yield SimpleNamespace(mem=mem, looks=looks, sofa=sofa, cat=cat, cup=cup, lamp=lamp, shelf=shelf, mug=mug, sock=sock)


def refused(call, *args, **kwargs) -> LociError:
    with pytest.raises(LociError) as error:
        call(*args, **kwargs)
    return error.value


# --- distance ---------------------------------------------------------------------------------------------------------------------

def test_distance_is_centre_to_centre_and_box_to_box_each_with_its_doubt_and_says_it_is_horizontal_when_heights_are_missing(room):
    """Lamp (7, 0.5) and sofa (3, 0.5), each placed with sigma 0.3: 4 m apart, doubt hypot(0.3, 0.3) = 0.42; the sofa's far side is at
    x = 4 and the lamp's near side at 6.8, so the boxes are 2.8 m apart (their doubt is sampled, about the same 0.42)."""
    reply = room.mem.recall({"distance": [room.lamp, room.sofa]})
    assert reply.text.startswith(f"{room.lamp} is 4.0 m (+-0.4) from {room.sofa}, centre to centre, horizontal")
    assert f"no height for {room.lamp} and {room.sofa}" in reply.text and "2.8 m (+-0.4) box to box" in reply.text
    assert "Last seen 09:30:00 and 09:00:00." in reply.text
    data = reply.data
    assert (data["frame"], data["centre_m"], data["box_m"], data["horizontal"]) == ("map", 4.0, 2.8, True)
    assert data["centre_sigma_m"] == pytest.approx(math.hypot(0.3, 0.3), abs=1e-3) and data["box_sigma_m"] == pytest.approx(0.42, rel=0.15)
    assert data["last_seen"] == {"a": "2026-12-14T09:30:00Z", "b": "2026-12-14T09:00:00Z"}


def test_distance_as_of_is_between_the_places_believed_then(room):
    """At 09:25 the lamp had not yet been seen to move: it stood at (5, 0.5), 2 m from the sofa."""
    reply = room.mem.recall({"distance": [room.lamp, room.sofa], "as_of": at(25)})
    assert reply.text.startswith(f"At 09:25:00, {room.lamp} was 2.0 m (+-0.4) from {room.sofa}")
    assert (reply.data["centre_m"], reply.data["box_m"], reply.data["as_of"]) == (2.0, 0.8, "2026-12-14T09:25:00Z")
    assert refused(room.mem.recall, {"distance": [room.lamp, room.sofa], "as_of": at(5)}).code == "unknown_thing", "the lamp did not exist at 09:05"


def test_two_things_with_heights_are_measured_in_3d_and_the_answer_gives_the_horizontal_distance_too(room):
    """The mug is a ball of radius 0.05 at z 1.6 over a shelf (0.6 x 0.6 x 0.8) centred at z 1.0, so its top is at 1.4: the centres are
    0.6 apart (none of it horizontal: the mug stands over the shelf's centre), the bodies 1.6 - 1.4 - 0.05 = 0.15, each doubted by
    hypot(0.05, 0.05) = 0.07."""
    reply = room.mem.recall({"distance": [room.mug, room.shelf]})
    assert reply.text.startswith(f"{room.mug} is 0.60 m (+-0.07) from {room.shelf}, centre to centre (0.00 m horizontal); "
                                 "0.15 m (+-0.07) box to box.")
    assert "no height" not in reply.text and reply.data["horizontal"] is False and reply.data["box_m"] == 0.15
    assert (reply.data["centre_m"], reply.data["horizontal_m"]) == (0.6, 0.0)


def test_the_horizontal_distance_of_two_things_with_heights_is_given_beside_the_3d_one(tmp_path, frames):
    """A robot's maps and floor plans measure along the ground: a lamp 3 m ahead and 1 m up and a hook 4 m left and 3 m up are
    sqrt(3^2 + 4^2 + 2^2) = 5.39 m apart in 3D and hypot(3, 4) = 5 m horizontally. The 3D number alone hid the one a plan needs."""
    with loci.open(tmp_path / "home", files=frames) as mem:
        seen = mem.remember({"files": ["k0.jpg"], "setup": SETUP, "seen": [item("lamp", 3, 0, 0.1, 1.0), item("hook", 0, 4, 0.1, 3.0)]}).data["handles"]
        reply = mem.recall({"distance": seen})
    assert (reply.data["centre_m"], reply.data["horizontal_m"], reply.data["horizontal"]) == (5.385, 5.0, False)
    assert f"{seen[0]} is 5.4 m (+-0.1) from {seen[1]}, centre to centre (5.0 m horizontal)" in reply.text


def test_one_thing_without_a_height_makes_the_distance_horizontal_and_the_answer_names_it(room):
    """Mug (5, -1, 1.6) and sofa (3, 0.5): the 1.6 m of height is not compared with an unknown one, so 2.5 = hypot(2, 1.5)."""
    reply = room.mem.recall({"distance": [room.mug, room.sofa]})
    assert (reply.data["centre_m"], reply.data["horizontal"], reply.data["horizontal_m"]) == (2.5, True, 2.5)
    assert f"horizontal (no height for {room.sofa})" in reply.text and "m horizontal)" not in reply.text


def test_boxes_that_overlap_are_0_apart_and_the_answer_says_so(tmp_path, frames):
    with loci.open(tmp_path / "home", files=frames) as mem:
        seen = mem.remember({"files": ["k0.jpg"], "setup": SETUP, "seen": [item("crate", 3, 0, 0.1, size_m={"w": 1, "d": 1}),
                                                                         item("crate", 3.6, 0, 0.1, size_m={"w": 1, "d": 1})]}).data["handles"]
        reply = mem.recall({"distance": seen})
    assert reply.data["box_m"] == 0.0 and reply.data["centre_m"] == 0.6 and "box to box, overlapping" in reply.text


def test_a_thing_with_no_position_or_in_another_frame_is_unknown_and_the_answer_says_what_would_settle_it(room):
    nowhere = room.mem.recall({"distance": [room.cup, room.sofa]})
    assert nowhere.data["centre_m"] is None and nowhere.text.startswith("Unknown: the distance between")
    assert f"{room.cup} has no recorded position" in nowhere.text and "remember it with an at that has sigma_m" in nowhere.text
    view_frame = f"view-{room.looks[2]}"
    apart = room.mem.recall({"distance": [room.sock, room.sofa]})
    assert apart.data["centre_m"] is None and f"{room.sock} is in frame {view_frame} and {room.sofa} in frame map" in apart.text
    assert f"give look {room.looks[2]} a pose with yaw_deg" in apart.text, "the look that has no pose is the one to give one"


def test_a_thing_probably_gone_is_still_measured_but_the_answer_says_it_may_not_be_there(room):
    """Three absences in a row take the cat's presence under 0.2 (the first leaves 0.73): its last place is a belief, not a sighting."""
    before = room.mem.recall({"distance": [room.cat, room.sofa], "as_of": at(35)})
    assert "probably gone" not in before.text
    after = room.mem.recall({"distance": [room.cat, room.sofa]})
    assert after.data["centre_m"] == 2.5 and f"{room.cat} is probably gone (present" in after.text


def test_the_detail_of_each_form_has_the_keys_a_program_reads(room):
    distance = room.mem.recall({"distance": [room.lamp, room.sofa], "as_of": at(25)}).data
    assert {"form", "a", "b", "frame", "centre_m", "centre_sigma_m", "box_m", "box_sigma_m", "horizontal", "last_seen"} <= set(distance)
    assert (distance["form"], distance["a"], distance["b"]) == ("distance", room.lamp, room.sofa)
    looks = room.mem.recall({"looks": {"near": room.sofa}}).data
    assert {"form", "target", "state", "looks"} <= set(looks) and looks["form"] == "looks"
    assert set(looks["looks"][0]) == {"id", "time", "files", "sensors", "distance_m", "how"}


# --- looks: the looks of a thing, a place or a time ----------------------------------------------------------------------------------

def test_the_looks_of_a_thing_are_those_that_annotated_it_then_those_whose_cones_held_it_with_files_sensors_and_distance(room):
    """The sofa at (3, 0.5) was annotated at the first look (robot at the origin, 3.04 m) and was in the cone of the look at 10 (robot at (2, 0),
    1.12 m from it) without being mentioned; looks 20 and 30 and later did not hold it. The annotated look comes first though it is older."""
    reply = room.mem.recall({"looks": {"near": room.sofa}})
    first, second = room.looks[0], room.looks[1]
    assert [(entry["id"], entry["how"]) for entry in reply.data["looks"]] == [(first, "annotated"), (second, "cone")]
    assert reply.data["looks"][1] == {"id": second, "time": "2026-12-14T09:10:00Z", "files": ["k1.jpg"], "sensors": ["front"],
                                      "distance_m": 1.118, "how": "cone"}
    assert reply.data["looks"][0]["distance_m"] == 3.041
    assert "\n09:10:00: k1.jpg [front], 1.1 m away (cone)" in reply.text and "\n09:00:00: k0.jpg [front], 3.0 m away (annotated)" in reply.text
    assert "annotated looks first, each group newest first" in reply.text
    assert reply.data["target"] == {"id": room.sofa, "frame": "map", "x": 3.0, "y": 0.5, "radius_m": 0.734}


def test_a_look_that_only_said_a_thing_was_not_found_is_one_of_its_looks(room):
    """Looks 30, 40 and 50 each wrote the cat's absence: they annotated it, though none of their cones held (3, -2)."""
    ids = [entry["id"] for entry in room.mem.recall({"looks": {"near": room.cat}}).data["looks"]]
    assert ids == [room.looks[5], room.looks[4], room.looks[3], room.looks[0]]


def test_a_place_inside_a_corridor_stated_free_at_the_latest_look_is_clear_and_a_later_silence_renews_nothing(room):
    clear = room.mem.recall({"looks": {"near": {"x": 1, "y": 0}}, "as_of": at(5)})
    assert clear.data["state"] == "clear" and clear.text.startswith(f"Clear at map (1.00, 0.00): inside the corridor stated free at {room.looks[0]}")
    later = room.mem.recall({"looks": {"near": {"x": 1, "y": 0}}, "as_of": at(15)})
    assert later.data["state"] == "no_recorded_thing", "the look at 10 stated no free space, and the one at 0 is not the latest look any more"


def test_a_place_in_a_cone_but_outside_every_stated_corridor_is_no_recorded_thing_not_clear_and_lists_the_looks_to_open(room):
    """(1, 0.8) is 38.7 degrees off the first look's axis (inside its 90 degree cone) and 0.3 m beside its 1 m wide corridor."""
    reply = room.mem.recall({"looks": {"near": {"x": 1, "y": 0.8}}, "as_of": at(5)})
    assert reply.data["state"] == "no_recorded_thing" and reply.data["thing"] is None
    assert reply.text.startswith("No recorded thing at map (1.00, 0.80): nothing believed holds it and no free space was stated there.")
    assert "Occlusion is unknown, so this is not clear: open a look with view." in reply.text
    assert [(entry["id"], entry["how"]) for entry in reply.data["looks"]] == [(room.looks[0], "cone")]


def test_a_place_no_cone_ever_held_is_unknown_and_the_answer_says_what_would_settle_it(room):
    behind = room.mem.recall({"looks": {"near": {"x": -3, "y": 0}}})
    assert behind.data["state"] == "unknown" and behind.data["looks"] == []
    assert behind.text.startswith("Unknown at map (-3.00, 0.00): no look's camera cone ever held it.") and "To settle it: look there" in behind.text
    early = room.mem.recall({"looks": {"near": {"x": 1, "y": 0}}, "as_of": "2026-12-14T08:00:00Z"})
    assert early.data["state"] == "unknown", "a look made after the question's time held nothing then"


def test_a_believed_things_95_percent_shell_answers_instead_of_the_places_own_state(room):
    """(4.0, 0.5) is the sofa's far edge. The sofa is exact in nothing: its sigma 0.3 gives a shell of 0.73 m round its body."""
    reply = room.mem.recall({"looks": {"near": {"x": 4.0, "y": 0.5}}, "as_of": at(25)})
    assert (reply.data["state"], reply.data["thing"]) == ("thing", room.sofa) and reply.text.startswith(f"Held by a believed thing: {room.sofa} sofa")


def test_a_place_held_by_two_shells_answers_with_the_nearer_body(room):
    """At 09:25 the lamp (0.4 wide) stands at (5, 0.5) and the sofa's side is at x = 4: (4.5, 0.5) is 0.5 from the sofa and 0.3 from the lamp."""
    reply = room.mem.recall({"looks": {"near": {"x": 4.5, "y": 0.5}}, "as_of": at(25)})
    assert (reply.data["state"], reply.data["thing"]) == ("thing", room.lamp)


def test_a_thing_believed_gone_no_longer_holds_its_place_and_the_answer_says_so(room):
    held = room.mem.recall({"looks": {"near": room.cat}, "as_of": at(35)})
    assert (held.data["state"], held.data["thing"]) == ("thing", room.cat)
    gone = room.mem.recall({"looks": {"near": room.cat}})
    assert gone.data["state"] == "no_recorded_thing" and f"{room.cat} is probably gone (present" in gone.text
    assert [entry["how"] for entry in gone.data["looks"]] == ["annotated"] * 4, "the cone of the first look still held its place"


def test_a_mobile_thing_unseen_for_a_while_keeps_its_shell_so_its_looks_are_few_and_it_holds_no_place_far_away(tmp_path, frames):
    """A person seen at (3, 0.5) and not again for 10 minutes: its place doubt has grown to hundreds of metres, but it is still believed (presence
    0.35) where it was seen. Ten later looks from 100 m away, facing away, did not hold that place, and it does not hold a point 60 m from it."""
    with loci.open(tmp_path / "home", files=frames) as mem:
        first = mem.remember({"time": at(0), "files": ["k0.jpg"], "setup": SETUP, "seen": [item("person", 3, 0.5, 0.1, dynamics="mobile")]})
        person = first.data["handles"][0]
        for minute in range(1, 11):
            mem.remember({"time": at(minute), "files": [f"k{minute % 8}.jpg"], "pose": {"x": 100, "y": 0, "yaw_deg": 0}})
        reply = mem.recall({"looks": {"near": person}})
        far = mem.recall({"looks": {"near": {"x": 63, "y": 0.5}}})
    assert [(entry["id"], entry["how"]) for entry in reply.data["looks"]] == [(first.data["observation"], "annotated")]
    assert reply.data["target"]["radius_m"] == 0.245 and reply.data["state"] == "thing"
    assert far.data["state"] == "unknown" and far.data["thing"] is None


def test_the_remember_reply_the_view_legend_and_looks_agree_on_what_a_cone_held_for_a_thing_with_no_height(tmp_path, frames):
    """A camera 1.5 m up looking level (10 degrees): a cup 3 m ahead with no height is held at the camera's height, and every reader says so."""
    high = {"body": {"r": 0.2}, "sensors": {"front": {"hfov_deg": 90, "vfov_deg": 10, "range_m": 6, "mount": {"z": 1.5}}}}
    with loci.open(tmp_path / "home", files=frames) as mem:
        cup = mem.remember({"time": at(0), "files": ["k0.jpg"], "setup": high, "seen": [item("cup", 3, 0, 0.1)]}).data["handles"][0]
        second = mem.remember({"time": at(10), "files": ["k1.jpg"], "pose": "same", "note": "again"}, detail=True)
        listed = mem.recall({"looks": {"near": cup}})
        viewed = mem.view({"look": second.data["look"]})
    assert f"In the cone, not mentioned (occlusion unknown): {cup}" in second.text
    assert [entry["id"] for entry in second.data["in_cone"]] == [cup]
    assert cup in viewed.text and second.data["look"] in [entry["id"] for entry in listed.data["looks"]]


def test_a_thing_with_no_position_is_unknown_and_still_lists_the_looks_that_annotated_it(room):
    reply = room.mem.recall({"looks": {"near": room.cup}})
    assert reply.data["state"] == "unknown" and "target" in reply.data and "frame" not in reply.data["target"]
    assert reply.text.startswith(f"Unknown: {room.cup} has no recorded position, so no camera cone can be tested.")
    assert [entry["id"] for entry in reply.data["looks"]] == [room.looks[0]]


def test_looks_with_a_window_and_no_place_are_the_looks_in_it_newest_first_bounded_by_limit_saying_what_was_left_out(room):
    window = room.mem.recall({"looks": {"since": at(5), "until": at(25)}})
    assert [entry["id"] for entry in window.data["looks"]] == [room.looks[2], room.looks[1]] and window.data["state"] is None
    assert window.text.splitlines()[0] == "2 look(s) in that time window, newest first:"
    limited = room.mem.recall({"looks": {"since": at(5)}, "limit": 2})
    assert [entry["id"] for entry in limited.data["looks"]] == [room.looks[5], room.looks[4]] and limited.data["more"] == 3
    assert limited.text.splitlines()[-1] == "and 3 more (raise limit to 50, or narrow with since / until)"
    assert room.mem.recall({"looks": {"since": at(55)}}).text == "No look in that time window."


def test_a_look_with_no_pose_keeps_its_cones_in_its_own_view_frame_and_holds_nothing_on_the_map(room):
    """The sock was seen at the look with no pose, 0.8 m ahead of it: the look's camera held that place and no place on the map."""
    sock = room.mem.recall({"looks": {"near": room.sock}})
    view_frame = f"view-{room.looks[2]}"
    assert sock.data["target"]["frame"] == view_frame and sock.data["looks"][0]["distance_m"] is None, "no pose: no distance from the body"
    own = room.mem.recall({"looks": {"near": {"x": 0.5, "y": 0, "frame": view_frame}}})
    assert [entry["id"] for entry in own.data["looks"]] == [room.looks[2]] and own.data["state"] == "no_recorded_thing"
    assert room.looks[2] not in [entry["id"] for entry in room.mem.recall({"looks": {"near": {"x": 0.5, "y": 0}}}).data["looks"]]


def test_a_pose_with_a_position_but_no_yaw_leaves_the_look_without_a_facing_so_its_cones_hold_nothing_on_the_map(tmp_path, frames):
    with loci.open(tmp_path / "home", files=frames) as mem:
        mem.remember({"time": at(0), "setup": SETUP, "note": "start"})
        second = mem.remember({"time": at(10), "files": ["k0.jpg"], "pose": {"x": 1, "y": 0}}).data["observation"]
        on_the_map = mem.recall({"looks": {"near": {"x": 3, "y": 0}}})
        assert on_the_map.data["state"] == "unknown" and on_the_map.data["looks"] == []
        assert mem.recall({"looks": {"near": {"x": 0.5, "y": 0, "frame": f"view-{second}"}}}).data["looks"][0]["id"] == second


def test_a_robot_with_two_cameras_names_the_one_whose_cone_held_the_place(tmp_path, frames):
    car = {"body": {"w": 4.5, "d": 1.8, "h": 1.5}, "sensors": {"front": {"hfov_deg": 90, "range_m": 20},
                                                              "rear": {"hfov_deg": 90, "range_m": 20, "mount": {"yaw_deg": 180}}}}
    with loci.open(tmp_path / "home", files=frames) as mem:
        look = mem.remember({"files": ["k0.jpg", "k1.jpg"], "sensor": {"front": ["k0.jpg"], "rear": ["k1.jpg"]}, "setup": car}).data["observation"]
        ahead, behind = (mem.recall({"looks": {"near": {"x": x, "y": 0}}}).data for x in (8, -8))
        beside = mem.recall({"looks": {"near": {"x": 0, "y": 8}}}).data
    assert [(entry["id"], entry["sensors"], entry["files"]) for entry in ahead["looks"]] == [(look, ["front"], ["k0.jpg", "k1.jpg"])]
    assert [entry["sensors"] for entry in behind["looks"]] == [["rear"]] and beside["state"] == "unknown"


@pytest.mark.parametrize("sensor, near, radius, state", [
    ({"hfov_deg": 90, "vfov_deg": 10, "range_m": 6, "mount": {"z": 1.5}}, {"x": 3, "y": 0}, None, "no_recorded_thing"),            # no height: tried at the camera's
    ({"hfov_deg": 90, "vfov_deg": 10, "range_m": 6, "mount": {"z": 1.5}}, {"x": 3, "y": 0, "z": 0}, None, "unknown"),              # on the floor, 27 degrees below its axis
    ({"hfov_deg": 90, "vfov_deg": 10, "range_m": 6, "mount": {"z": 1.5}}, {"x": 3, "y": 0, "z": 1.5}, None, "no_recorded_thing"),
    ({"hfov_deg": 60, "range_m": 5}, {"x": 4, "y": 3}, None, "unknown"),                                                           # 36.9 degrees off a +-30 cone
    ({"hfov_deg": 60, "range_m": 5}, {"x": 4, "y": 3}, 1.0, "no_recorded_thing"),                                                  # (4, 2) is 26.6: inside
    ({"hfov_deg": 60, "range_m": 5}, {"x": 4, "y": 3}, 0.5, "unknown"),                                                            # nothing within 0.5 m is
])
def test_a_place_with_no_height_is_tried_at_the_cameras_height_and_a_radius_widens_what_a_cone_holds(tmp_path, frames, sensor, near, radius, state):
    with loci.open(tmp_path / "home", files=frames) as mem:
        mem.remember({"files": ["k0.jpg"], "setup": {"sensors": {"front": sensor}}})
        asked = {"near": near, **({} if radius is None else {"radius_m": radius})}
        assert mem.recall({"looks": asked}).data["state"] == state


# --- latitude and longitude -----------------------------------------------------------------------------------------------------------

def test_a_lat_lon_place_is_on_the_map_once_a_look_joins_the_frames_and_has_no_neighbours_before(tmp_path, frames):
    east_5m = LON + 5 / (M_PER_DEG_LAT * math.cos(math.radians(LAT)))
    with loci.open(tmp_path / "joined", files=frames) as mem:
        mem.remember({"files": ["k0.jpg"], "setup": SETUP, "pose": {"lat": LAT, "lon": LON, "compass_deg": 90}})      # facing east: +x is east
        joined = mem.recall({"looks": {"near": {"lat": LAT, "lon": east_5m}}})
    assert joined.data["target"]["frame"] == "map" and joined.data["target"]["x"] == pytest.approx(5.0, abs=0.01)
    assert joined.data["state"] == "no_recorded_thing"
    with loci.open(tmp_path / "unjoined", files=frames) as mem:
        both = mem.remember({"files": ["k0.jpg"], "setup": SETUP, "seen": [item("gate", 3, 0, 0.5), {"id": "new", "kind": "pole", "at": {
            "lat": LAT, "lon": LON, "sigma_m": 2}}]}).data["handles"]
        unjoined = mem.recall({"looks": {"near": {"lat": LAT + 50 / M_PER_DEG_LAT, "lon": LON}}})   # 50 m north of the pole
        apart = mem.recall({"distance": both})
    assert unjoined.data["target"]["frame"] == "wgs84" and unjoined.data["state"] == "unknown" and "no look is in frame wgs84" in unjoined.text
    assert "joins map and wgs84" in unjoined.text and apart.data["centre_m"] is None and "joins map and wgs84" in apart.text
    with loci.open(tmp_path / "bare") as mem:
        nothing = mem.recall({"looks": {"near": {"lat": LAT, "lon": LON}}})
    assert nothing.data["state"] == "unknown" and "nothing has a lat/lon yet" in nothing.text


# --- the question -----------------------------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("question, where", [
    ({"distance": ["lamp-4b10"]}, "recall.distance"),                                        # one thing is no distance
    ({"distance": ["a", "b", "c"]}, "recall.distance"),
    ({"distance": ["a", 3]}, "recall.distance[1]"),
    ({"looks": {}}, "recall.looks"),                                                          # a looks that asks for nothing
    ({"looks": {"colour": "red"}}, "recall.looks.colour"),
    ({"looks": {"near": {"id": "sofa-9f00", "x": 1, "y": 2}}}, "recall.looks.near"),           # one place only: a thing or a point
    ({"looks": {"near": "sofa-9f00", "radius_m": 0}}, "recall.looks.radius_m"),
    ({"looks": {"radius_m": 2}}, "recall.looks.radius_m"),                                    # a radius needs a place
    ({"looks": {"since": "yesterday"}}, "recall.looks.since"),
    ({"looks": {"since": 200, "until": 100}}, "recall.looks.since"),
    ({"looks": {"near": {"x": 1}}}, "recall.looks.near"),                                     # a point needs x and y, or lat and lon
    ({"looks": {"near": "sofa-9f00"}, "radius_m": 2}, "recall.radius_m"),                     # radius_m goes inside looks
    ({"looks": {"near": {"x": 1, "y": 2}}, "near": {"x": 1, "y": 2}}, "recall.near"),
    ({"distance": ["a", "b"], "what": "mug"}, "recall.what"),                                 # neither form takes a filter
])
def test_a_distance_or_looks_question_that_does_not_hold_together_is_invalid_recall_and_says_where(memory, question, where):
    error = refused(memory.recall, question)
    assert error.code == "invalid_recall" and error.where == where and error.allowed


@pytest.mark.parametrize("question, form", [
    ({"self": True, "distance": ["a", "b"]}, "self"), ({"id": "mug-1a2b", "looks": {"since": 1}}, "id"),
    ({"distance": ["a", "b"], "looks": {"since": 1}}, "distance"), ({"looks": {"since": 1}, "stale": "1h"}, "looks"),
    ({"looks": {"since": 1}, "in": "kitchen"}, "looks"),
])
def test_distance_and_looks_come_after_self_and_before_the_older_forms_so_a_second_form_key_is_refused_by_the_first(memory, question, form):
    """The form is the first key in the order id, brief, route, self, distance, looks, changes_since, ...; any other form key must filter it."""
    error = refused(memory.recall, question)
    assert error.code == "invalid_recall" and f"cannot filter the {form} form" in error.message


def test_looks_near_takes_a_thing_as_a_string_or_as_id_and_the_robot_as_self(room):
    """A thing is named the same way wherever `near` takes one: by its handle, as `{id}`, and the robot as `self`, its latest pose
    (the robot stands at (4, 0) from the look at minute 30 on)."""
    sofa = room.mem.recall({"looks": {"near": room.sofa}}).data
    assert room.mem.recall({"looks": {"near": {"id": room.sofa}}}).data == sofa and sofa["target"]["id"] == room.sofa
    here = room.mem.recall({"looks": {"near": {"x": 4, "y": 0}, "radius_m": 0.5}}).data
    assert here["target"]["x"] == 4 and here["target"]["y"] == 0
    for near in ("self", {"id": "self"}):
        assert room.mem.recall({"looks": {"near": near, "radius_m": 0.5}}).data == here


def test_looks_near_self_before_any_pose_says_there_is_no_place_to_measure_from(tmp_path):
    with loci.open(tmp_path / "empty") as mem:
        reply = mem.recall({"looks": {"near": "self"}})
    assert reply.data["state"] == "unknown" and reply.data["target"] == {} and "no recorded pose" in reply.text


def test_a_name_that_names_no_thing_is_unknown_thing_and_one_thing_twice_is_no_distance(room):
    assert refused(room.mem.recall, {"distance": ["nope-1a2b", room.sofa]}).where == "recall.distance[0]"
    assert refused(room.mem.recall, {"looks": {"near": "nope-1a2b"}}).where == "recall.looks.near"
    error = refused(room.mem.recall, {"distance": [room.sofa, room.sofa]})
    assert error.code == "invalid_recall" and error.where == "recall.distance"
